"""New D2 Survivors content pages (2026-12-05 buquan): Builds, Quests, Ubers, Charsi's Forge, Runewords.

All mechanics and numbers follow the original D2 Survivors code reference (build 20261204.1, checked 2026-12-05)."""

P = '/d2-survivors/'


def render_new(p, shell, figure):
    toc = '<aside class="toc"><strong>On this page</strong>' + ''.join(
        f'<a href="#{i}">{t}</a>' for i, t, _ in p['sections']
    ) + '</aside>'
    body = (
        f'<header class="article-head" id="guide"><span class="tag">{p["tag"]}</span>'
        f'<h1>{p["h1"]}</h1>'
        f'<div class="answer"><p>{p["answer"]}</p></div>'
        f'<p class="meta">Megabonk.org · Updated {p.get("updated", "2026-12-05")} · Patch {p.get("patch", "20261204.1")}</p>'
        f'</header><div class="article-layout">{toc}<article class="prose">'
    )
    for n, (i, t, c) in enumerate(p['sections']):
        body += f'<section id="{i}"><h2>{t}</h2>{c}</section>'
        if n == 0:
            body += (
                f'<figure class="game-image" data-game-image="d2-{p["image"]}">'
                f'<a href="/assets/d2-survivors/{p["image"]}-1280.webp" target="_blank" rel="noopener">'
                f'<img src="/assets/d2-survivors/{p["image"]}-800.webp" '
                f'srcset="/assets/d2-survivors/{p["image"]}-800.webp 800w, /assets/d2-survivors/{p["image"]}-1280.webp 1280w" '
                f'sizes="(max-width:800px) calc(100vw - 36px), 1000px" width="1280" height="900" loading="lazy" alt="{p["alt"]}"></a>'
                f'</figure>'
            )
    body += '</article></div>'
    return shell(
        P + p['slug'] + '/',
        p['title'],
        p['desc'],
        body,
        fmt=p['fmt'],
    ).replace(
        'https://megabonk.org/assets/d2-survivors/original-menu-1280.webp',
        f'https://megabonk.org/assets/d2-survivors/{p["image"]}-1280.webp',
    )


NEW_PAGES = [
    dict(
        slug='builds',
        fmt='entry',
        updated='2026-12-25',
        patch='20261224.1',
        tag='Builds & classes · Patch 20261224.1',
        title='D2 Survivors Builds & Best Classes: All 7 Hero Guides',
        h1='D2 Survivors Builds & Best Classes',
        desc='Best D2 Survivors builds and class picks for Patch 20261214.1: all 7 classes compared with starting stats, life growth, evolutions, and Terror tier setups.',
        image='druid-select',
        alt='D2 Survivors class selection screen showing the seven Diablo II hero classes',
        answer='For the smoothest Normal-to-Hell climb in D2 Survivors (also searched as Diablo Survivors), start with Paladin (every drafted aura runs simultaneously), Assassin (Traps scale with weapon stats and clear off-screen), or Sorceress (Faster Cast Rate and Warmth shorten Blizzard, Meteor, Frozen Orb, and Hydra cooldowns). For server-verified Softcore (Druid Tier 2112, Necromancer Tier 2023, Paladin Tier 1890, Warlock Tier 1810) and Hardcore (Sorceress Tier 1285, Amazon Tier 1033, Necromancer Tier 1027) rankings across all 8 classes and 5 mercenaries, open our D2 Survivors Tier List.',
        sections=[
            ('best-picks', 'Best classes and builds at a glance', '''
<p>Looking for S/A/B class rankings backed by server-verified Softcore and Hardcore Terror tier clears? Open the <a href="/d2-survivors/tier-list/">D2 Survivors / Diablo Survivors Tier List (all 8 classes &amp; 5 mercenaries) →</a>.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Class</th><th>Top build path</th><th>Core evolutions</th><th>Primary stat</th><th>Why it works in D2 Survivors</th></tr></thead>
<tbody>
<tr><td><strong>Paladin</strong></td><td>Multi-Aura Combat / Fist of the Heavens</td><td>Herald of Zakarum, Exile, Fist of the Heavens</td><td>Strength / Vitality</td><td>Every drafted Offensive &amp; Defensive Aura stays active at once; Holy Shock/Freeze/Fire pulse every 2s.</td></tr>
<tr><td><strong>Barbarian</strong></td><td>Throw (Lacerator) or Berserk / Leap Attack</td><td>Lacerator, Concentrate → Berserk, Battle Orders</td><td>Strength / Vitality</td><td>Highest life per Vitality (+8 life/pt); Battle Orders + Shout give unmatched Terror durability.</td></tr>
<tr><td><strong>Assassin</strong></td><td>Lightning / Death Sentry Trapsin</td><td>Lightning Sentry, Death Sentry, Shadow Master</td><td>Energy / Weapon stats</td><td>Traps inherit weapon Strength &amp; Dexterity scaling; Death Sentry clears dense Terror waves fast.</td></tr>
<tr><td><strong>Sorceress</strong></td><td>Blizzard / Frozen Orb or Meteor / Hydra</td><td>Blizzard, Frozen Orb, Chain Lightning, Meteor</td><td>Energy / Vitality</td><td>Gains +4 life/level and +6/Vitality (same as Amazon/Paladin); FCR &amp; Warmth cut spell delays down to 40%.</td></tr>
<tr><td><strong>Amazon</strong></td><td>Lightning Fury Javazon or Strafe / Freezing Arrow</td><td>Lightning Fury, Charged Strike, Strafe, Widowmaker</td><td>Dexterity</td><td>Pierce + Lightning Fury shreds packs; Spears &amp; Javelins scale 80% Strength / 50% Dexterity.</td></tr>
<tr><td><strong>Druid</strong></td><td>Elemental Tornado/Hurricane or Summon Zoo</td><td>Summon Grizzly, Heart of Wolverine, Fury</td><td>Energy / Strength</td><td>Physical spells (Twister/Tornado) and summons scale with Strength; pair with Metamorphosis marks late game.</td></tr>
<tr><td><strong>Necromancer</strong></td><td>Poison Nova / Bone Spirit + Summons</td><td>Poison Nova, Bone Spirit, Decrepify, Iron Golem</td><td>Energy (+1.5% spell dmg/pt)</td><td>Highest Energy damage scaling (+1.5% elemental/poison/magic per point) plus Decrepify boss control.</td></tr>
<tr><td><strong>Warlock</strong> (D2R files)</td><td>Chaos (Abyss / Apocalypse) or Demon Summons</td><td>Abyss, Apocalypse, Bind Demon, Mirrored Blades</td><td>Energy / Strength</td><td>8th class added in Patch 20261216.2 (requires D2R install incl. Steam); equips off-hand Grimoires (15 bases) and 5 Warlock runewords.</td></tr>
</tbody>
</table></div>
<p>If you are still unlocking Nightmare and Hell, prioritize one clear primary tree first so you can also complete Deckard Cain’s <em>One Tree</em> quests for permanent <a href="/d2-survivors/quests/">Book of Skill and Potion of Life rewards</a>.</p>
'''),
            ('stats-table', 'All 8 classes: base stats and life growth', '''
<p>Life in D2 Survivors is double classic Diablo II across every class, and Sorceress/Necromancer gain the same life per level and Vitality as Amazon, Assassin, and Paladin:</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Class</th><th>STR / DEX / VIT / ENE</th><th>Life Lv1</th><th>Life / Lv</th><th>Life / VIT</th><th>Mana Lv1</th><th>AUTO STATS default</th></tr></thead>
<tbody>
<tr><td>Amazon</td><td>20 / 25 / 20 / 15</td><td>100</td><td>+4</td><td>+6</td><td>15</td><td>Dexterity</td></tr>
<tr><td>Assassin</td><td>20 / 20 / 20 / 25</td><td>100</td><td>+4</td><td>+6</td><td>25</td><td>Energy</td></tr>
<tr><td>Barbarian</td><td>30 / 20 / 25 / 10</td><td>110</td><td>+4</td><td>+8</td><td>10</td><td>Strength</td></tr>
<tr><td>Druid</td><td>15 / 20 / 25 / 20</td><td>110</td><td>+3</td><td>+4</td><td>20</td><td>Energy</td></tr>
<tr><td>Necromancer</td><td>15 / 25 / 15 / 25</td><td>90</td><td>+4</td><td>+6</td><td>25</td><td>Energy</td></tr>
<tr><td>Paladin</td><td>25 / 20 / 25 / 15</td><td>110</td><td>+4</td><td>+6</td><td>15</td><td>Strength</td></tr>
<tr><td>Sorceress</td><td>10 / 25 / 10 / 35</td><td>80</td><td>+4</td><td>+6</td><td>35</td><td>Energy</td></tr>
<tr><td>Warlock (D2R)</td><td>15 / 20 / 25 / 20</td><td>110</td><td>+4</td><td>+6</td><td>20</td><td>Energy</td></tr>
</tbody>
</table></div>
<p><strong>Attribute rules to plan around:</strong> Energy adds +1% fire, cold, lightning, poison, and magic damage (+1.5% for Necromancer). Strength raises melee damage, summon physical hits, and physical spells (like Druid’s Twister and Tornado). Remember that item Increased Attack Speed also feeds Faster Cast Rate at 0.5×—see <a href="/d2-survivors/attack-speed/">Attack Speed vs FCR</a> before choosing weapons.</p>
'''),
            ('class-setups', 'Recommended build setups for all 8 classes', '''
<h3 id="paladin">Paladin — Multi-Aura Zeal / Fist of the Heavens</h3>
<ul>
<li><strong>Core skills:</strong> Draft Offensive Auras (Might, Holy Shock, Fanaticism, Conviction) alongside Defensive Auras (Prayer, Defiance, Salvation). Unlike classic D2, every aura you draft runs together.</li>
<li><strong>Key evolutions:</strong> Herald of Zakarum (Lv 18), Passion (Lv 18), Exile (Lv 30), Fist of the Heavens (Lv 30).</li>
<li><strong>Gear &amp; Forge priority:</strong> +All Skills, Damage Reduced (Terror tiers raise the cap to 75%), and tempered <a href="/d2-survivors/runewords/">Exile, Enigma, or Dream</a> runewords. Since Patch 20261207.1, Blessed Hammer, Holy Bolt, and Fist of the Heavens scale with items’ +% Magic/Lightning Skill Damage, and Concentration multiplies hammers and Fist of the Heavens by +8% per level.</li>
</ul>
<h3 id="barbarian">Barbarian — Throw (Lacerator) &amp; Berserk</h3>
<ul>
<li><strong>Core skills:</strong> Double Throw → Lacerator (Lv 18) for screen-wide ranged clears, or Concentrate (Lv 18) → Berserk (Lv 30) for heavy single-target boss kills, backed by Battle Orders (Lv 24), Battle Command (Lv 30), Shout, and Natural Resistance.</li>
<li><strong>Gear &amp; Forge priority:</strong> High-damage elite throwing weapons or Grief/Fortitude, Life Leech, and Charsi-tempered Enhanced Damage lines.</li>
</ul>
<h3 id="assassin">Assassin — Lightning &amp; Death Sentry Trapsin</h3>
<ul>
<li><strong>Core skills:</strong> Charged Bolt Sentry → Lightning Sentry (Lv 24) + Death Sentry (Lv 30) for corpse-explosion chain clears, plus Burst of Speed or Fade and Shadow Master (Lv 30).</li>
<li><strong>Alternative:</strong> Martial Arts with Claws of Thunder / Phoenix Strike once you find the <strong>Mosaic</strong> runeword so finishers keep charges.</li>
</ul>
<h3 id="sorceress">Sorceress — Blizzard / Frozen Orb or Meteor / Hydra</h3>
<ul>
<li><strong>Core skills:</strong> Ice Blast → Glacial Spike (Lv 18) → Blizzard (Lv 24) + Frozen Orb (Lv 30) with Cold Mastery and Warmth; or Fire Ball (Lv 12) → Meteor (Lv 24) + Hydra (up to 6 active at once).</li>
<li><strong>Scaling edge:</strong> Warmth and Faster Cast Rate reduce cooldowns down to 50% at cap and down to 40% past cap (half scaling past cap). Masteries lower enemy resistances directly, and since Patch 20261207.1 Cold Mastery and Lightning Mastery also multiply your cold and lightning skills (as Enchant does for fire), while Chain Lightning jumps once more for every 5 levels items add to it.</li>
</ul>
<h3 id="amazon">Amazon — Lightning Fury Javazon / Strafe Bowazon</h3>
<ul>
<li><strong>Core skills:</strong> Charged Strike (Lv 18) + Lightning Fury (Lv 30) with Pierce, Critical Strike, and Valkyrie; or Multiple Shot → Strafe (Lv 24) + Freezing Arrow (Lv 30).</li>
<li><strong>Controller tip:</strong> In Tools of the Trade, move between cards with the stick and use the buttons to select, reroll or raise a card. The gem shrine after The Smith now gives a collectible jewel.</li>
<li><strong>Crafting tip:</strong> From Patch 20261203.1 onward, Charsi’s Tools of the Trade offers Arrow and Bolt quivers as craftable bases for Amazon.</li>
</ul>
<h3 id="druid">Druid — Summon Zoo or Elemental Caster</h3>
<ul>
<li><strong>Core skills:</strong> Summon Spirit Wolf (Lv 6) → Dire Wolf (Lv 18) → Summon Grizzly (Lv 30) + Heart of Wolverine (Lv 18); or Elemental Tornado/Hurricane. If an unwanted shapeshift or skill disrupts your rotation, right-click the slot to rest it—see <a href="/d2-survivors/druid-skills/">Druid rest vs Akara re-draft</a>.</li>
</ul>
<h3 id="necromancer">Necromancer — Poison Nova / Bone Spirit</h3>
<ul>
<li><strong>Core skills:</strong> Bone Spear (Lv 18) → Bone Spirit (Lv 30) or Poison Nova (Lv 30), paired with Decrepify (Lv 24) to slow act bosses and Iron/Fire Golem. Stack Energy and caster jewels (+% Skill Damage and -% Enemy Resistance). Since Patch 20261209.1, Bone Wall and Lower Resist multiply bone and poison spells by +20% per level (just as Skeleton Mastery multiplies summons).</li>
</ul>
<h3 id="warlock">Warlock (8th Class, Patch 20261216.2–20261224.1) — Chaos / Demon / Eldritch</h3>
<p><strong>Need all 30 Warlock skills, all 7 evolution recipes, and the SC #1810 / HC #181 ladder builds?</strong> Open our dedicated <a href="/d2-survivors/warlock/">D2 Survivors Warlock Guide →</a>.</p>
<ul>
<li><strong>How to unlock:</strong> Requires files extracted from a Diablo II: Resurrected install that includes the Warlock (including the Steam version, fixed in Patch 20261217.1). Classic 1.14 files keep the original 7 classes (from Patch 20261219.1, hero select on classic files explains that Warlock needs remaster files and how to switch). Note that starting your first online run with Warlock-enabled D2R files moves that online account to remaster files permanently (offline play remains open either way). In games with the Warlock, the camp Ladder also displays a dedicated <strong>Warlock</strong> tab (Patch 20261219.1).</li>
<li><strong>Three skill trees &amp; core evolutions:</strong> <strong>Chaos Skills</strong> (Miasma Bolt → Miasma Chain → Abyss Lv 30; Ring of Fire → Flame Wave → Apocalypse Lv 30; Sigil: Lethargy → Rancor → Death), <strong>Demon Skills</strong> (Summon Goatman → Tainted → Defiler; Death Mark → Blood Boil → Engorge → Bind Demon Lv 30), and <strong>Eldritch Skills</strong> (Cleave → Eldritch Blast; Echoing Strike → Blade Warp → Mirrored Blades Lv 30).</li>
<li><strong>Exclusive items &amp; Patch 20261217.2–20261219.1 rules:</strong> Equips off-hand <strong>Grimoires</strong> (15 bases, craftable with Warlock lines at Charsi’s Forge), 4 Grimoire uniques, the <strong>Horazon’s Splendor</strong> set, and 5 Warlock runewords (<em>Authority, Void, Coven, Vigilance, Ritual</em>), while <strong>Wraithstep</strong> rolls +1 to one of the Warlock’s skill trees when Warlock is in your game (Patch 20261219.1). Bind Demon cannot bind Uber Tristram’s Prime Evils, Diablo Clone, or Tools of the Trade smiths (Patch 20261217.2), gear that casts Lower Resist on strike curses both the target and nearby monsters, and Warlock sigils recast on the same pack by item skills no longer flicker on every cast (Patch 20261219.1).</li>
</ul>
<p><strong>Patch 20261219.1 combat &amp; passive fixes:</strong> The monster bar now displays each element’s exact resistance under its immunities after your curses and Lower Resist. Once a <a href="/d2-survivors/runewords/#charms">Sunder Charm</a> breaks a monster’s immunity, <strong>Amplify Damage</strong>, <strong>Decrepify</strong>, and your <strong>-% to Enemy Resistance</strong> take full effect (Conviction and Lower Resist still apply at one-fifth against sundered immunities). <strong>Evade</strong> granted by gear (such as Hysteria’s +6) now dodges hits while walking or running on <em>any</em> class, not only the Amazon, and passives raised by an item’s “+N to a skill” line now show at their real level in the skill tree rather than “Not learned”.</p>
<p><strong>Using a second set on 20261211.1:</strong> Turn on <strong>AUTO SWAP</strong> in GAME OPTIONS (off by default) to automatically swap to weapon set II to cast lasting buffs and summons such as Battle Orders and golems. Allow at least one second after returning to your first set before another automatic swap. Check the camp tree for a class skill granted by gear. It counts as learned for modifiers, including the five-second wait skip on Static Field. Compare golem damage by type in the meter.</p>
<p><strong>Patch 20261214.1 (14 December):</strong> Fire Blast, Wake of Fire and Wake of Inferno deal 20% more damage, and Blade Sentinel, Blade Fury and Blade Shield now grow with each other’s levels. The Necromancer’s Lure also draws uniques, as the Barbarian’s Grim Ward Lure does, and a class skill from an item’s +skill line no longer recharges faster than the same skill learned, so Grim Ward totems stop piling up. Claws of Thunder with Thunderclap no longer doubles its damage each time a finisher releases kept charges. The Act I Rogue can wear an Arrows quiver in her left hand, and she and the Iron Wolf now shoot while your hero moves. The damage meter also shows your hero’s peak damage per second for the run, and a click on weapon set I / II above the left skill button swaps weapons like W.</p>
'''),
            ('mercenaries', 'Mercenaries, all 5 hirelings & endgame tuning', '''
<p>Hire mercenaries from <strong>Kashya</strong> in camp (press <strong>O</strong> to open the mercenary panel). Each type unlocks account-wide the first time any hero reaches its act, scales to your hero’s level (up to 98), and keeps his name, skill picks, and gear when waiting with Kashya so switching back is free. Your class’s first Rogue Scout is free after defeating Blood Raven.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Mercenary</th><th>Unlocks / Hire cost</th><th>Joins Lv</th><th>Gear slots (all wear Helm, Armor, Amulet, 2 Rings)</th><th>Life / DR / Regen (Lv 90, NM+)</th><th>Core skill picks</th></tr></thead>
<tbody>
<tr><td><strong>Rogue Scout</strong> (Act I)</td><td>Start / 10g (1st free after Blood Raven)</td><td>3</td><td>Bows (incl. Amazon bows) + <strong>Arrows quiver</strong> in left hand (Patch 20261214.1)</td><td>3,180 / 21% / 2.4%/s</td><td>Inner Sight (100% Amazon strength), Fire/Exploding/Cold/Freezing Arrow; shoots while you move</td></tr>
<tr><td><strong>Desert Mercenary</strong> (Act II)</td><td>Act II / 35g</td><td>9</td><td>Polearms, spears, javelins (no left hand)</td><td>4,060 / 24% / 2.4%/s</td><td>Jab + 1 always-on aura (Prayer, Defiance, Blessed Aim, Thorns, Holy Freeze, Might)</td></tr>
<tr><td><strong>Iron Wolf</strong> (Act III)</td><td>Act III / 100g</td><td>15</td><td>1H swords + shield (no blocking; stats/res only)</td><td>2,606 / 15% / 2.4%/s</td><td>Static Field (full share on elites/bosses, stops at 50% in Hell/Terror), Enchant (100% on your attacks), Ice/Fire spells; shoots while you move</td></tr>
<tr><td><strong>Barbarian</strong> (Act V)</td><td>Act V / 900g</td><td>28</td><td>Swords + 2nd 1H sword in left hand (with Frenzy)</td><td>3,744 / 29% / 6.1%/s</td><td>Bash, Stun, Frenzy (up to 10 stacks), Battle Cry, Taunt, Iron Skin (passive DR)</td></tr>
<tr><td><strong>Frost Grump</strong> (Christmas)</td><td>6 Dec – 1 Jan / 100g (permanent once hired)</td><td>15</td><td>Axes, maces, clubs + <strong>2nd 1H weapon</strong> in left hand; wears Druid pelts (+25 innate Cold Res)</td><td>3,300 / 24% / 6.1%/s</td><td>Heart of Wolverine (+104% dmg at Lv 45, +181% at Lv 78), Maul + Shock Wave, Arctic Blast, Hurricane, Cyclone Armor</td></tr>
</tbody>
</table></div>
<ul>
<li><strong>Gear rules &amp; requirements:</strong> Unlike your hero, mercenaries must meet item Required Level, Strength, and Dexterity (ethereal gear lowers STR/DEX by 10 and boosts weapon damage by ~40%–50%). Only <code>+to All Skills</code> raises a mercenary’s skills; charms do not apply to mercenaries, and their resistances cap at 75% even in Terror tiers.</li>
<li><strong>Healing, death &amp; resurrection:</strong> Your healing potions heal your mercenary too (2× original points scaled to his life; Full Rejuvenation heals 100%). When a mercenary falls in a run, he stands back up automatically after <strong>30 seconds of play</strong> with full life and all gear intact—or pay Kashya / an act smith to revive him immediately (75g at Lv 10, 300g at Lv 20, 675g at Lv 30, 1,200g at Lv 40, 2,700g at Lv 60, capped at 5,000g from Lv 82+).</li>
<li><strong>Magic Find &amp; auras:</strong> A mercenary’s kills combine his MF with yours; your own kills use your MF only. Buff auras (Might, Prayer, Defiance, Fanaticism, Heart of Wolverine) lift you and nearby summons within radius, and since Patch 20261214.1 active mercenary auras, shrines, and warcries all display above your life globe with timers.</li>
</ul>
<h3>Christmas Event Mercenary: Frost Grump (Patch 20261205.1+)</h3>
<p>From <strong>6 December to 1 January</strong> (UTC day), Kashya offers the <strong>Frost Grump</strong> (100 gold, level 15), who stays permanently on your class’s roster after the event once hired and dual-wields one-handed axes, maces, or clubs (Patch 20261209.1).</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Frost Grump skill</th><th>Unlocks</th><th>Effect &amp; best pairing</th></tr></thead>
<tbody>
<tr><td><strong>Heart of Wolverine</strong></td><td>Lv 18 (Always on)</td><td>Adds <strong>+104%</strong> physical weapon/summon damage at Lv 45 and <strong>+181%</strong> at Lv 78, plus <strong>+8.7% / +14.9%</strong> critical strike chance for weapon attacks (does not boost spells). Top pick for Barbarian, Amazon, Summon Druid, and melee Paladin.</td></tr>
<tr><td><strong>Maul &amp; Shock Wave</strong></td><td>Lv 15 / Lv 24</td><td>Each Maul hit stacks +20% damage (up to 6) and freezes at max charges; with Shock Wave, every 3rd hit unleashes a freezing shock wave (150 radius).</td></tr>
<tr><td><strong>Arctic Blast &amp; Hurricane</strong></td><td>Lv 15 / Lv 30</td><td>Cold breath attack and an 8-second, 130-radius chilling storm around the mercenary.</td></tr>
<tr><td><strong>Cyclone Armor</strong></td><td>Lv 15 (Always on)</td><td>Adds up to +40% Fire, Cold, and Lightning resistance to keep him alive in Terror tiers.</td></tr>
</tbody>
</table></div>
<h3 id="training-ground">Testing gear at Larzuk’s Training Ground &amp; visual clarity (Patch 20261214.1)</h3>
<ul>
<li><strong>Larzuk’s Training Ground (Act V Waypoint, bottom row):</strong> Unlocks with Terror tiers and never risks your hero or saved run. Speak to Larzuk to spawn 1–50 dummies or a Baal-life boss dummy at any Terror tier (1–1,000), pick specific elemental/physical immunities, toggle <em>Unkillable: Yes</em>, and use <strong>Keep this result</strong> (added in Patch 20261214.1) to compare two weapons or rings over the exact same elapsed seconds with percent change shown directly under <em>Since reset</em>.</li>
<li><strong>Fading crowded screens:</strong> In <strong>VIDEO OPTIONS</strong>, Patch 20261214.1 added <strong>SUMMONS</strong> and <strong>MERCENARY</strong> opacity sliders alongside <em>SKILL EFFECTS</em> so Necromancer zoos, Druid packs, and mercenary effects no longer hide incoming enemy projectiles.</li>
</ul>
<p><strong>Event gear chain (12–48 presents):</strong> Collecting Stolen Presents during the Christmas event unlocks <strong>Krampus’s Horns</strong> (12 presents: +4 All Skills, Lv 12 Holy Freeze aura, +3 Blizzard), <strong>Krampus’s Mask</strong> (24), <strong>Krampus’s Lash</strong> (36: Lv 12 Conviction flail for Frost Grump), <strong>Krampus’s Hide</strong> (48: Lower Resist armor), and a final gift letter to Diablo—see <a href="/d2-survivors/quests/#christmas">Christmas: the Stolen Presents</a>. Once your class defeats Hell Baal, push <a href="/d2-survivors/the-siege/">Terror tiers, The Siege &amp; Tools of the Trade</a>, farm ilvl 86+ <a href="/d2-survivors/runewords/">endgame runewords</a>, temper your best gear at <a href="/d2-survivors/forge/">Charsi’s Forge</a>, and collect keys for <a href="/d2-survivors/ubers/">Hellfire Torch and Annihilus</a>.</p>
'''),
        ],
    ),
    dict(
        slug='quests',
        fmt='entry',
        updated='2026-12-25',
        patch='20261224.1',
        tag='Quests & secrets · Patch 20261224.1',
        title='D2 Survivors Quests, Cow Level & The Shattered Light (10 Shards)',
        h1='D2 Survivors Quests & The Shattered Light',
        desc='Complete guide to all 24 Deckard Cain quests, permanent rewards, Search for Cain, Secret Cow Level, and all 10 Worldstone Shards for The Shattered Light.',
        image='run',
        alt='D2 Survivors survival run showing active combat and monster waves',
        answer='Free Deckard Cain in Act I first (Treehead WoodFist → Scroll of Inifuss → Akara → Key to the Cairn Stones → Rakanishu’s stones → Tristram). Once Cain is in camp, all 24 permanent-reward quests open across Normal, Nightmare, Hell, and Terror tiers. For the hidden Shattered Light quest, collect 10 Worldstone Shards off the beaten path, then defeat Baal and speak to Tyrael to unlock Tyrael’s Wings across your entire save.',
        sections=[
            ('cain-unlock', 'Step 1: The Search for Cain (unlocking all quests)', '''
<p>Until Deckard Cain is rescued by at least one class, only <em>The Search for Cain</em> can be completed. Feats done before freeing Cain do not count retroactively. Rescuing him on a harder difficulty (or an Act I Terror tier, which counts as Hell) completes all easier difficulties at once and awards Akara’s ring for each.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Step</th><th>Where</th><th>Action</th></tr></thead>
<tbody>
<tr><td>1</td><td>Act I (Treehead WoodFist)</td><td>Kill Treehead WoodFist (marked with a yellow crowned skull on the automap) and pick up the <strong>Scroll of Inifuss</strong> before killing Andariel or leaving the act.</td></tr>
<tr><td>2</td><td>Camp (Akara)</td><td>Talk to Akara with the Scroll in your inventory or personal stash to receive the <strong>Key to the Cairn Stones</strong>.</td></tr>
<tr><td>3</td><td>Next Act I (Rakanishu)</td><td>Kill Rakanishu, walk into all 5 Cairn Stones (any order) to open the red portal to Tristram.</td></tr>
<tr><td>4</td><td>Tristram (2:00 timer)</td><td>Walk into or click Cain’s gibbet (marked on the automap). Cain steps out, the quest saves immediately, and the return portal opens.</td></tr>
<tr><td>5</td><td>Camp (Akara)</td><td>Talk to Akara to claim your class-affix ring (ilvl 7 Normal / 28 Nightmare / 49 Hell).</td></tr>
</tbody>
</table></div>
'''),
            ('all-24-quests', 'All 24 Deckard Cain quests and permanent rewards', '''
<p>Open the Quest Log with <strong>Q</strong>. Quests are tracked per class and apply permanently to every future run of that class (outside your build points). A quest can be completed on its listed difficulty or any higher difficulty/Terror tier.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Difficulty</th><th>Quest</th><th>Condition (in one run unless noted)</th><th>Permanent Reward</th></tr></thead>
<tbody>
<tr><td>Normal</td><td>The Search for Cain</td><td>Find and rescue Deckard Cain</td><td>Akara’s Ring (magic, ilvl 7)</td></tr>
<tr><td>Normal</td><td>Act I by Name</td><td>Slay all 10 named monsters in one Act I</td><td>Horadric Malus (free Charsi Imbue)</td></tr>
<tr><td>Normal</td><td>The Secret Cow Level</td><td>Slay the Cow King in the Moo Moo Farm</td><td>Lam Esen’s Tome (+5 chosen attribute)</td></tr>
<tr><td>Normal</td><td>Andariel at Full Strength</td><td>Slay Andariel before she weakens</td><td>Potion of Life (+40 Life)</td></tr>
<tr><td>Normal</td><td>Untouched by Duriel</td><td>Slay Duriel with no blows landing (Holy Freeze slow does not count)</td><td>Scroll of Resistance (+10 All Res)</td></tr>
<tr><td>Normal</td><td>One Tree</td><td>Slay Mephisto with ≥75% damage from one skill tree</td><td>Book of Skill (+1 to chosen tree)</td></tr>
<tr><td>Nightmare</td><td>The Search for Cain</td><td>Rescue Deckard Cain on Nightmare or higher</td><td>Akara’s Ring (rare, ilvl 28)</td></tr>
<tr><td>Nightmare</td><td>The High Council</td><td>Slay all 6 High Council members in one Act III</td><td>Token of Absolution (free full re-draft)</td></tr>
<tr><td>Nightmare</td><td>Duriel in Thirty</td><td>Slay Duriel within 30 seconds of spawning</td><td>Lam Esen’s Tome (+5 chosen attribute)</td></tr>
<tr><td>Nightmare</td><td>Untouched by Mephisto</td><td>Slay Mephisto with no blows or missiles landing</td><td>Potion of Life (+40 Life)</td></tr>
<tr><td>Nightmare</td><td>The Chaos Sanctuary</td><td>Slay all 3 seal bosses, then Diablo before he weakens</td><td>Scroll of Resistance (+10 All Res)</td></tr>
<tr><td>Nightmare</td><td>Six Evolutions</td><td>Hold 6 evolved skills as any act boss falls</td><td>Book of Skill (+1 to chosen tree)</td></tr>
<tr><td>Hell</td><td>The Search for Cain</td><td>Rescue Deckard Cain on Hell or Act I Terror</td><td>Akara’s Ring (rare, ilvl 49)</td></tr>
<tr><td>Hell</td><td>Pindleskin</td><td>Slay Pindleskin before Nihlathak spawns</td><td>Horadric Malus (free Charsi Imbue)</td></tr>
<tr><td>Hell</td><td>Rite of Passage</td><td>Slay Talic, Madawc, and Korlic within 30s of awakening</td><td>Lam Esen’s Tome (+5 chosen attribute)</td></tr>
<tr><td>Hell</td><td>One Tree in Hell</td><td>Slay Baal with ≥75% damage from one skill tree</td><td>Potion of Life (+40 Life)</td></tr>
<tr><td>Hell</td><td>Untouched by Diablo</td><td>Slay Diablo with no blows, missiles, or novas landing</td><td>Scroll of Resistance (+10 All Res)</td></tr>
<tr><td>Hell</td><td>Baal in a Minute</td><td>Slay Baal within 60 seconds of spawning</td><td>Book of Skill (+1 to chosen tree)</td></tr>
<tr><td>Terror</td><td>The Cow Tier</td><td>Clear the Cow tier behind one of The Siege’s red portals</td><td>Horadric Malus (free Charsi Imbue)</td></tr>
<tr><td>Terror</td><td>Every Act</td><td>Clear a Terror tier in each of the 5 acts (cumulative)</td><td>Token of Absolution (free full re-draft)</td></tr>
<tr><td>Terror</td><td>Terror 10</td><td>Clear Terror tier 10 or higher</td><td>Lam Esen’s Tome (+5 chosen attribute)</td></tr>
<tr><td>Terror</td><td>Three in a Row</td><td>Clear 3 Terror tiers in a row without losing one</td><td>Potion of Life (+40 Life)</td></tr>
<tr><td>Terror</td><td>No Potions</td><td>Clear a tier with the <em>No Potions in the Belt</em> affix (tier 7+)</td><td>Scroll of Resistance (+10 All Res)</td></tr>
<tr><td>Terror</td><td>Terror 15</td><td>Clear Terror tier 15 or higher</td><td>Horadric Scroll (+1 to All Skills)</td></tr>
</tbody>
</table></div>
<p><strong>Maximum permanent bonuses per class:</strong> 4 Potions of Life (+160 Life), 4 Scrolls of Resistance (+40 All Res), 3 Books of Skill (+1 to each of your 3 trees), 4 Lam Esen’s Tomes (+20 attributes), and 1 Horadric Scroll (+1 All Skills). Re-drafting via Akara or a Token of Absolution returns your Books and Tomes to Cain so you can reassign them.</p>
'''),
            ('cow-level', 'How to open the Secret Cow Level & Cow Tier (Wirt’s Leg)', '''
<p>Unlike classic Diablo II, you never cube Wirt’s Leg with a Tome of Town Portal. There are two ways into the Moo Moo Farm depending on whether you are in Act I or endgame:</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Mode</th><th>How to open</th><th>Timer &amp; rewards</th></tr></thead>
<tbody>
<tr><td><strong>Act I Secret Cow Level</strong> (Normal / Nightmare / Hell)</td><td>1. Kill <strong>Griswold</strong> in Act I (never drops a leg in Terror tiers) to pick up <strong>Wirt’s Leg</strong> into your inventory.<br>2. Keep Wirt’s Leg in your <strong>inventory</strong> (not stash or floor) on a later Act I run and kill Griswold again—his death opens a red portal to the Secret Cow Level.</td><td>Lasts up to <strong>3:00</strong> while Act I’s clock pauses. The <strong>Cow King</strong> spawns at <strong>1:00</strong> and opens the return portal on death (slaying him completes <em>The Secret Cow Level</em> quest for Lam Esen’s Tome). Gear left on Act I’s floor stays waiting when you return.</td></tr>
<tr><td><strong>The Cow Tier</strong> (Endgame, The Siege)</td><td>After defeating any act boss in <strong>The Siege</strong>, three red portals open: each portal has a <strong>1 in 12</strong> chance to roll <em>Act I · The Secret Cow Level</em>. If you carry <strong>Wirt’s Leg</strong> in your inventory and none rolled Cow Level, one of the three portals is guaranteed to become The Secret Cow Level (the leg is consumed when you enter).</td><td>Adds <strong>+100% Magic Find</strong> to drops inside and rolls <strong>The Stone of Jordan 4× as often</strong> among uniques. Clearing it completes Deckard Cain’s Terror quest <em>The Cow Tier</em> (Horadric Malus). Note: regular Terror tier waypoint offers no longer roll the Cow Level.</td></tr>
</tbody>
</table></div>
<ul>
<li><strong>Do not lose the leg by mistake:</strong> Wirt’s Leg cannot be equipped, sold, or placed in the Uniques tab, and dropping it between runs discards it permanently. Entering the portal consumes the leg; leaving an unused portal behind keeps the leg.</li>
<li><strong>What does not spawn inside:</strong> Worldstone Shards (<em>The Shattered Light</em>), Krampus, Diablo Clone, and act-boss quests never trigger in the Secret Cow Level or Cow Tier.</li>
</ul>
'''),
            ('shattered-light', 'The Shattered Light: all 10 Worldstone Shards & Tyrael’s Wings', '''
<p><em>The Shattered Light</em> (Quest Log Tab V) is a save-wide hidden quest that rewards exploring off the beaten path. Shards are shared across all heroes on your save (Softcore and Hardcore keep progress even after Hardcore death), take no inventory space, and save immediately on pickup.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Shard #</th><th>Where it spawns</th><th>Distance from you</th><th>Notes</th></tr></thead>
<tbody>
<tr><td>Shard 1</td><td>Act I (any difficulty) or any Terror tier</td><td>1.3–1.7 screens</td><td>Unlocks Quest Log Tab V</td></tr>
<tr><td>Shards 2–5</td><td>Acts II, III, IV, and V in order (any difficulty) or any Terror tier</td><td>3–5 screens</td><td>One shard per act/tier max</td></tr>
<tr><td>Shards 6–10</td><td>Any act on Nightmare or Hell, or any Terror tier</td><td>3–5 screens</td><td>Guarded by an area champion pack when approached</td></tr>
</tbody>
</table></div>
<ul>
<li><strong>How to spot a shard:</strong> Each shard spawns between 0:25 and 3:20 of the act (seeded per run, so CONTINUE preserves it). It has <strong>no automap icon</strong> and no glint off-screen, but emits a faint hum within 1 screen (getting louder as you approach) and a silver beam + twinkling star once on-screen.</li>
<li><strong>Where shards never spawn:</strong> Secret Cow Level, Cow Tier, and Tristram.</li>
<li><strong>Claiming Tyrael’s Wings (and if you left without speaking to him):</strong> With 10/10 shards, defeat Baal in Act V on any difficulty or an Act V Terror tier (the Cow Tier’s Cow King does not count). Tyrael appears beside Baal’s portal with a yellow “!”—walk up or click him to unlock <strong>Tyrael’s Wings</strong> (cosmetic toggle beside your body armor on the character screen; no stats, hidden in Druid wereforms). <strong>If you stepped through Baal’s portal without speaking to Tyrael, you did not miss the wings permanently:</strong> defeat Baal again on any Act V difficulty or Act V Terror tier and Tyrael will wait beside his portal again until claimed.</li>
<li><strong>When you cannot find the next shard:</strong> One “screen” is fixed to the original <strong>800×600 view</strong> regardless of monitor resolution, so explore 3–5 screens away from where you stood between 0:25 and 3:20. Only the <em>next</em> shard in sequence spawns (at most one per act or tier), Shards 6–10 spawn a champion guard pack only before the act boss dies, and runs using test URL settings (<code>?god</code>, <code>?t</code>) or automated browsers never count toward shards or quests.</li>
</ul>
'''),
            ('christmas', 'Christmas: the Stolen Presents (Krampus, Horns & Daily Gifts)', '''
<p>Added in Patch 20261205.1–20261205.3, the Christmas event runs from <strong>6 December to 1 January</strong>. Snow falls on the Rogue Encampment and a lit Christmas Tree stands by the waypoint (camp snow/tree follow your device date; daily presents and Kashya’s Frost Grump follow the server UTC day; Krampus spawns follow UTC online and device date offline).</p>
<ul>
<li><strong>Hunting Krampus (12 Stolen Presents):</strong> Krampus spawns at most once per run in one of the acts your run plays (he does <strong>not</strong> appear in Secret Cow Level, Tristram, The Siege, or Tools of the Trade). Defeating him drops unique-monster loot plus 1 Stolen Present that increments your save-wide Quest Log Tab V counter immediately.</li>
<li><strong>Krampus’s Horns (12/12 reward, once per save):</strong> Click the Christmas Tree with all 12 presents to claim <strong>Krampus’s Horns</strong>, a unique Grim Helm with <strong>+4 to All Skills</strong> (buffed from +3 in Patch 20261205.2), <strong>+20% Maximum Life</strong>, <strong>50% Magic Find</strong>, <strong>100% Extra Gold</strong>, <strong>Cold Resist +30%</strong>, <strong>Cannot Be Frozen</strong>, and <strong>a Level 12 Holy Freeze aura and +3 to Blizzard</strong> (Patch 20261207.1 replaced the old Level 20 Blizzard on kill, and Horns you already own change too). Unclaimed presents keep the tree active after 1 January; from 2 January 2027, Krampus’s Horns enters the global drop pool at Stone of Jordan rarity.</li>
<li><strong>Mercenary set after the Horns (Patch 20261207.1 &amp; 20261216.2):</strong> Bring 12 more presents from Krampus to the Christmas tree for <strong>Krampus’s Mask</strong>, a helm for your mercenary with life steal and two sockets. After the Mask, another 12 presents give <strong>Krampus’s Lash</strong>, a Frost Grump flail with a level 12 Conviction aura. After the Lash, another 12 give <strong>Krampus’s Hide</strong>, a Frost Grump armor that curses with Lower Resist. Lower Resist from gear on strike now curses every monster near the target hit with the curse mark shown (Patch 20261217.2). Once the Christmas Tree has given all four Krampus items, Patch 20261216.2 lets all four drop in any run (including event runs) at Stone of Jordan rarity.</li>
<li><strong>The final letter (all 48 presents):</strong> Once all 48 presents are back, the Christmas Tree offers <em>Write to Diablo</em> (once per save)—pick 1 of 6 rewards: <strong>99 Burning Essences of Terror</strong>; <strong>The Stone of Jordan</strong>; a <strong>+1 skill-tree Grand Charm</strong> for your chosen tree; all <strong>3 Pandemonium keys</strong>; <strong>15 Festering + 15 Charged Essences</strong> (Tools of the Trade); or <strong>1 guaranteed Temper</strong> on a chosen eligible line of an item you wear.</li>
<li><strong>Event Hireling:</strong> Hire the permanent <strong>Frost Grump</strong> mercenary from Kashya before 1 January—see <a href="/d2-survivors/builds/#mercenaries">Frost Grump skills and builds</a>.</li>
</ul>
<h3>Daily Christmas Tree Present (Midnight UTC, ilvl 85)</h3>
<p>Click the camp Christmas Tree once per UTC day (save-wide) for a free ilvl 85 roll. Keep at least a <strong>3-cell-tall space</strong> open in your inventory (Grand Charm size) before clicking, or the tree waits until you make room—even if your roll would have been Burning Essences:</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Daily Present Reward (ilvl 85)</th><th>Drop Chance</th></tr></thead>
<tbody>
<tr><td>10–99 Burning Essences of Terror</td><td>35%</td></tr>
<tr><td>Rare Jewel</td><td>25%</td></tr>
<tr><td>Grand Charm (+1 to one of your class’s skill trees)</td><td>20%</td></tr>
<tr><td>Unique Ring or Amulet</td><td>15%</td></tr>
<tr><td><strong>The Stone of Jordan</strong></td><td>5%</td></tr>
</tbody>
</table></div>
'''),
            ('tips', 'Tricky quest rules to avoid wasted runs', '''
<ul>
<li><strong>One Tree (75% rule):</strong> Mercenary damage, gear-triggered skills, plain attacks, Open Wounds, thorns, and shrines count <em>against</em> your tree share. Dismiss or strip damage procs if you are close to 75%.</li>
<li><strong>Untouched quests:</strong> Dodged, blocked, or Defense-missed attacks do not fail the quest, and hits on your mercenary do not count against you.</li>
<li><strong>Replays vs climb:</strong> Replaying an already-cleared Terror tier does not count for Terror 10, Terror 15, or Three in a Row, though losing a replay will not break your Three in a Row streak.</li>
<li><strong>Next step:</strong> Once your class beats Hell Baal and clears early Terror tiers, start farming keys for <a href="/d2-survivors/ubers/">Ubers &amp; Hellfire Torch</a>.</li>
</ul>
'''),
            ('faq', 'FAQ', '''
<div class="d2-faq">
<details class="d2-faq-item"><summary>What if I left Baal’s portal without speaking to Tyrael after collecting all 10 Worldstone Shards?</summary><p>You do not lose Tyrael’s Wings. Defeat Baal again in Act V on any difficulty (Normal, Nightmare, Hell) or an Act V Terror tier, and Tyrael will stand beside Baal’s portal with a yellow exclamation mark until you walk up to or click him.</p></details>
<details class="d2-faq-item"><summary>Why can I not find a Worldstone Shard in D2 Survivors?</summary><p>Only the next shard in order spawns (at most one per act or Terror tier) between 0:25 and 3:20 at 1.3–1.7 screens (Shard 1) or 3–5 screens (Shards 2–10) from your position, where one screen is fixed at 800×600. Shards have no automap icon, never spawn in Tristram or the Cow Level/Cow Tier, and never drop in test-flag runs.</p></details>
<details class="d2-faq-item"><summary>How do you open the Secret Cow Level in D2 Survivors?</summary><p>Do not cube Wirt’s Leg. Kill Griswold in Act I (Normal, Nightmare, or Hell—never Terror tiers) to pick up Wirt’s Leg into your inventory, then keep it in your inventory on a later Act I run and kill Griswold again to open the red portal. In The Siege, carrying Wirt’s Leg guarantees one of the three post-boss red portals rolls The Cow Tier.</p></details>
</div>
'''),
        ],
    ),
    dict(
        slug='ubers',
        fmt='entry',
        updated='2026-12-25',
        patch='20261224.1',
        tag='Endgame & Ubers · Patch 20261224.1',
        title='D2 Survivors Ubers & Keys Guide: Torch, Organs & Annihilus',
        h1='D2 Survivors Ubers, Keys & Annihilus Guide',
        desc='How to farm and use Key of Terror, Hate, and Destruction in D2 Survivors, open Pandemonium levels for organs, clear Uber Tristram for Hellfire Torch, and spawn Diablo Clone for Annihilus.',
        image='druid-card',
        alt='D2 Survivors skill choice screen during a run',
        answer='Keys drop only in Terror tiers and The Siege from The Countess (Act I, Wave 8/9 → Key of Terror), The Summoner (Act II, Wave 8/9 → Key of Hate), and Nihlathak (Act V, Wave 4/9 → Key of Destruction), scaling from 10%–13% at Tier 1 up to 29%–38% at Tier 100 (1.5× in The Infernal Siege). You do not cube keys: holding 1 of each adds a Pandemonium level beside your Terror offers for organs, and 3 organs open Uber Tristram (Hellfire Torch + Standard of Heroes). To spawn Diablo Clone for Annihilus, sell 1 Stone of Jordan to any merchant with Terror tiers unlocked.',
        sections=[
            ('key-loop', 'How to use Keys & exact key drop rates by Terror tier', '''
<p>Keys and organs are shared across all heroes on your save (Softcore and Hardcore separate), take no inventory slots, appear in red on the floor, and fly to you automatically when an act portal opens. Check your counts beside your gold in the inventory or on the waypoint’s Terror rows.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Step</th><th>Where</th><th>What you do</th><th>Reward</th></tr></thead>
<tbody>
<tr><td>1</td><td>Act I, II, or V Terror tier / The Siege</td><td>Stay until the key holder spawns: <strong>The Countess</strong> (Act I, Wave 8/9), <strong>The Summoner</strong> (Act II, Wave 8/9), <strong>Nihlathak</strong> (Act V, Wave 4/9)</td><td>Key of Terror, Key of Hate, Key of Destruction</td></tr>
<tr><td>2</td><td>Camp Waypoint</td><td>While holding 1 of each key, select the Pandemonium offer added beside your 3 Terror offers</td><td>Enters Matron’s Den, Forgotten Sands, or Furnace of Pain</td></tr>
<tr><td>3</td><td>Pandemonium Level</td><td>Clear 9 waves and slay the mini-uber (capped at Terror 100 difficulty max)</td><td>Diablo’s Horn (Lilith), Baal’s Eye (Duriel), Mephisto’s Brain (Izual)</td></tr>
<tr><td>4</td><td>Camp Waypoint (Act I tab)</td><td>While holding all 3 organs, select the Uber Tristram offer</td><td>Enters Uber Tristram (no waves)</td></tr>
<tr><td>5</td><td>Uber Tristram</td><td>Slay Uber Mephisto, Uber Diablo, and Uber Baal within 10:00</td><td><strong>Hellfire Torch</strong> + <strong>Standard of Heroes</strong></td></tr>
</tbody>
</table></div>
<h3>Official key drop rates by Terror tier (Patch 20261224.1)</h3>
<p>Key drop odds scale with your tier’s item pay. Whenever a kill drops a key, it drops 1 key normally, <strong>2 keys 16% of the time</strong>, and <strong>3 keys 4% of the time</strong>. <strong>The Infernal Siege</strong> multiplies every rate below by <strong>1.5×</strong> (overflowing past 100% into a chance at an extra key). Leaving an act before the holder’s wave gives zero chance:</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Terror tier</th><th>The Countess (Act I · Wave 8/9)</th><th>The Summoner (Act II · Wave 8/9)</th><th>Nihlathak (Act V · Wave 4/9)</th></tr></thead>
<tbody>
<tr><td><strong>Tier 1</strong></td><td>10%</td><td>13%</td><td>12%</td></tr>
<tr><td><strong>Tier 10</strong></td><td>12%</td><td>15%</td><td>14%</td></tr>
<tr><td><strong>Tier 30</strong></td><td>16%</td><td>20%</td><td>18%</td></tr>
<tr><td><strong>Tier 60</strong></td><td>22%</td><td>28%</td><td>25%</td></tr>
<tr><td><strong>Tier 100</strong></td><td>29%</td><td>38%</td><td>34%</td></tr>
</tbody>
</table></div>
<p><strong>Important save warning:</strong> Entering a Pandemonium level or Uber Tristram spends the keys or organs immediately. Leaving via Save &amp; Exit preserves it for Continue, but starting any other waypoint run abandons it and forfeits the spent keys or organs. A Pandemonium level only counts as completed once its uber dies, so failing it lets the next key set reopen that same boss.</p>
'''),
            ('pandemonium-ubers', 'Pandemonium levels & Uber Tristram: HP, immunities & kill order', '''
<p>Both Pandemonium levels and Uber Tristram run at your open Terror tier up to a <strong>Terror 100 cap</strong> (minimum monster level 110; ubers never weaken with time). In Pandemonium levels, any monster kind that neither you, your mercenary, nor your summons can damage stops spawning once you strike anything—so single-element heroes are never hard-locked out of organs:</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Encounter</th><th>Waypoint tab</th><th>Boss &amp; life multiplier</th><th>Immunities &amp; priority note</th></tr></thead>
<tbody>
<tr><td><strong>Matron’s Den</strong></td><td>Act I</td><td><strong>Lilith</strong> (5.5× Andariel)</td><td>Drops <strong>Diablo’s Horn</strong>; watch dense succubi, witches, and corrupt rogues.</td></tr>
<tr><td><strong>Forgotten Sands</strong></td><td>Act II</td><td><strong>Uber Duriel</strong> (5.1× Duriel)</td><td>Drops <strong>Baal’s Eye</strong>; swarms, sand maggots, spiders, and beetles.</td></tr>
<tr><td><strong>Furnace of Pain</strong></td><td>Act IV</td><td><strong>Uber Izual</strong> (4.2× Diablo)</td><td>Drops <strong>Mephisto’s Brain</strong>; cap Fire Resist for Pit Lords’ Inferno (immune to fire only, unlike classic D2).</td></tr>
<tr><td><strong>Uber Tristram</strong></td><td>Act I</td><td><strong>Uber Mephisto</strong> (4.5× Mephisto)</td><td><strong>Lightning &amp; Poison immune.</strong> Kill him <strong>first</strong>—he spawns far more skeletons right on top of you if left alone.</td></tr>
<tr><td><strong>Uber Tristram</strong></td><td>Act I</td><td><strong>Uber Diablo</strong> (4.2× Diablo)</td><td><strong>Fire immune.</strong> Opens demon holes spawning Pit Lords (no drops).</td></tr>
<tr><td><strong>Uber Tristram</strong></td><td>Act I</td><td><strong>Uber Baal</strong> (1.0× Baal)</td><td><strong>Cold immune.</strong> Summons wraiths and vampires at his feet. Bring a second element, physical damage, or a Sunder Charm.</td></tr>
</tbody>
</table></div>
<p><strong>Leaderboard note:</strong> Pandemonium and Uber Tristram clears never post to leaderboards themselves, though you keep every reward and drop (and online ranked runs replay the runs your Annihilus or Torch came from; online play closes December 31, 2026—copy heroes offline by January 31, 2027).</p>
'''),
            ('diablo-clone', 'Diablo Clone & Annihilus (Stone of Jordan & troubleshooting)', '''
<p>The Diablo Clone is completely separate from Pandemonium keys and guarantees an <strong>Annihilus</strong> small charm on every kill:</p>
<ol>
<li>Ensure the hero selling the ring has <strong>Terror tiers unlocked</strong> (beat Hell Baal first).</li>
<li>Sell <strong>1 Stone of Jordan</strong> to any merchant (Charsi, Gheed, an act smith, or via Auto Sell). When you close the vendor window, you see <em>“1 Stones of Jordan Sold to Merchants”</em> and <em>“Diablo Walks the Earth”</em>.</li>
<li>Enter that hero’s next ordinary <strong>Terror tier</strong>. The first super unique to spawn becomes Diablo Clone (4.1× Diablo’s life, minimum monster level 110, casts Armageddon, never weakens with time).</li>
<li>Defeat him for a guaranteed <strong>Annihilus</strong> charm drop.</li>
</ol>
<h3>Sold a Stone of Jordan but Diablo Clone did not appear?</h3>
<ul>
<li><strong>Terror tiers were not open on that hero:</strong> Selling an SoJ without Terror tiers unlocked counts for nothing (the game warns you explicitly) and stays in Charsi’s <strong>Buy Back</strong> tab so you can recover it. Once Terror tiers are open, a counted SoJ is consumed outright and cannot be bought back.</li>
<li><strong>Wrong game mode:</strong> Diablo Clone <strong>never</strong> spawns in the Secret Cow Level, Cow Tier, Pandemonium levels, Uber Tristram, The Siege, or Tools of the Trade—he waits until your next ordinary Terror tier.</li>
<li><strong>Wrong class hero:</strong> Each class’s hero tracks its own queued Diablo Clone separately—enter a Terror tier with the exact hero who sold the ring.</li>
<li><strong>One Clone queued at a time:</strong> Selling a second SoJ while a Clone is already waiting does not queue two Clones.</li>
<li><strong>Too strong right now?</strong> Diablo Clone blocks neither waves nor the tier boss. You can clear the tier past him, die, or Save &amp; Exit and he will wait in your next ordinary Terror tier with no second SoJ required.</li>
<li><strong>Fastest ways to farm a Stone of Jordan:</strong> Farm <strong>The Cow Tier</strong> in <a href="/d2-survivors/the-siege/">The Siege</a> (rolls SoJ <strong>4× as often</strong> among uniques with +100% MF), click the camp Christmas Tree once per UTC day during Dec 6–Jan 1 (<strong>5% SoJ chance</strong>), or pick SoJ from the 48-present <em>Write to Diablo</em> reward (<a href="/d2-survivors/quests/#christmas">Christmas event details</a>).</li>
</ul>
'''),
            ('standard-of-heroes', 'Hellfire Torch, Annihilus & Standard of Heroes rules', '''
<ul>
<li><strong>Equipping Annihilus &amp; Hellfire Torch (Key: H):</strong> Annihilus (1×1 small charm) and Hellfire Torch (1×2 large charm) only grant stats inside your <strong>8×4 Charm Window</strong> (press <strong>H</strong>). Like Gheed’s Fortune, you can equip at most <strong>one Annihilus and one Hellfire Torch</strong> at a time—drop a better roll directly onto the worn charm to swap them.</li>
<li><strong>Class roll &amp; Firestorm proc:</strong> Hellfire Torch rolls <strong>+3 to one class’s skills</strong> on drop (including <strong>+3 to Warlock Skill Levels</strong> when running with Diablo II: Resurrected files). A Torch for another class shows its +3 in red—move it into shared stash for that hero. Its 5% chance to cast Level 10 Firestorm fires Diablo’s flame trail scaled by your fire power.</li>
<li><strong>Acts III and IV key alternative:</strong> Because Acts III and IV have no key holders, their Terror tier bosses drop an extra <strong>Burning Essence of Terror</strong> for <a href="/d2-survivors/forge/">Charsi’s Forge</a> instead.</li>
<li><strong>Uber crowd-control immunities &amp; Terror notes (Patch 20261217.1–20261224.1):</strong> Warlock’s <em>Bind Demon</em> cannot bind Uber Tristram’s Prime Evils or Diablo Clone, and <strong>Terror, Dim Vision, Confuse, and Howl</strong> never affect them. Crushing Blow removes less life past Terror tier 266; gear-granted <strong>Evade</strong> (such as Hysteria’s +6) works while moving on every class; and the monster bar shows post-curse elemental resistance values under immunities.</li>
<li><strong>What does Standard of Heroes do?</strong> Dropped alongside Hellfire Torch in Uber Tristram, Standard of Heroes is a trophy item with no combat stat; store one in the Uniques tab or sell extras to Charsi at a unique’s gold value.</li>
</ul>
<p>Before entering Uber Tristram, cap your resistances and Damage Reduced (up to 75% in Terror tiers)—see <a href="/d2-survivors/builds/">Best Builds &amp; Classes</a> and <a href="/d2-survivors/runewords/">Runewords &amp; Loot Filter</a>.</p>
'''),
            ('faq', 'FAQ', '''
<div class="d2-faq">
<details class="d2-faq-item"><summary>What are the Uber Key drop rates in D2 Survivors?</summary><p>In ordinary Terror tiers, The Countess (Act I, Wave 8/9) scales from 10% at Tier 1 to 29% at Tier 100, The Summoner (Act II, Wave 8/9) scales from 13% to 38%, and Nihlathak (Act V, Wave 4/9) scales from 12% to 34%. Any key drop has a 16% chance to drop 2 keys and a 4% chance to drop 3, and The Infernal Siege multiplies all rates by 1.5×.</p></details>
<details class="d2-faq-item"><summary>Why did Diablo Clone not spawn after I sold a Stone of Jordan?</summary><p>Check three conditions: the hero who sold the ring must already have Terror tiers unlocked (otherwise the SoJ does not count and can be bought back at Charsi), you must enter an ordinary Terror tier with that same hero (he never spawns in Cow Level, Pandemonium, Uber Tristram, The Siege, or Tools of the Trade), and only one Clone can queue per hero at a time.</p></details>
<details class="d2-faq-item"><summary>Can you equip more than one Hellfire Torch or Annihilus?</summary><p>No. Both charms only grant bonuses inside the 8×4 Charm Window (press H), and you can hold at most one Annihilus and one Hellfire Torch at a time. Drop a better roll onto your equipped charm to swap them, and store off-class Torches in your shared stash.</p></details>
</div>
'''),
        ],
    ),
    dict(
        slug='forge',
        fmt='entry',
        updated='2026-12-23',
        patch='20261222.1',
        tag='Crafting & upgrades · Patch 20261222.1',
        title="D2 Survivors Charsi's Forge: Temper, Hellforge, Upgrade & Imbue",
        h1="Charsi's Forge: Temper, Hellforge & Imbue Guide",
        desc="Complete Charsi's Forge guide for D2 Survivors (Patch 20261214.1): Burning Essence of Terror drops, Temper chances & caps, Undo, Clean, Hellforge doubling, Upgrade, and Tools of the Trade Imbue.",
        image='character',
        alt='D2 Survivors character panel displaying equipped gear and stats',
        answer='Use Charsi’s Forge in camp to spend Burning Essence of Terror on Rare, Set, Unique, Runeword, and Crafted gear. Temper raises a random eligible stat by +40% of its rolled value (or +1 skill/aura level) up to 2× the item’s eligible lines (max 10). Once capped, run The Hellforge for a 70% chance to double every temper (up to 20)—and as of Patch 20261204.1, a 30% Hellforge brick no longer permanently locks the item; re-temper to cap and try again.',
        sections=[
            ('services', 'All 5 Charsi Forge services at a glance', '''
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Service</th><th>Cost</th><th>Eligible items</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><strong>Temper</strong></td><td>1 Essence</td><td>Rare, Set, Unique, Runeword, Crafted (no Magic, Charms, Jewels)</td><td>Raises 1 random blue/orange stat line (+1 skill/aura or +40% of rolled base value).</td></tr>
<tr><td><strong>Undo</strong></td><td>3 Essences</td><td>Immediately after a successful Temper</td><td>Reverts only the last temper landed (100% deterministic; instant click with no 0.5s wait from Patch 20261205.1; disabled after a fail or other action). Patch 20261222.1 also fixed rapid clicks on Undo, Confirm, or Temper going unanswered while the anvil updates.</td></tr>
<tr><td><strong>Clean</strong></td><td>1 Essence</td><td>Any tempered item</td><td>Removes all tempers and resets next Temper chance to 100% (no 0.5s delay from Patch 20261205.1); keeps base Upgrades.</td></tr>
<tr><td><strong>Hellforge</strong></td><td>1 Essence</td><td>Item at its full Temper cap (e.g. 6/6 or 10/10)</td><td><strong>70% God Tier:</strong> doubles the temper count on each line. Hover before confirming to preview each result. The base stat itself does not double. From Patch 20261209.1, even a doubled item can return to the Hellforge after you Clean it and temper back to cap (including items previously Cleaned after doubling). <strong>30% Fail:</strong> wipes tempers, no longer displays red “Hellforge Failed”, and can re-temper to cap and try again.</td></tr>
<tr><td><strong>Upgrade</strong></td><td>Essences</td><td>Magic, Rare, Runeword, Crafted weapons &amp; armor</td><td>Upgrades base tier (Normal → Exceptional → Elite), keeping all lines and tempers. Uniques/Sets keep their own base.</td></tr>
</tbody>
</table></div>
<p><strong>Patch 20261214.1 (14 December):</strong> the forge now counts a crafted item’s four single resistances as four lines, so tempers already on them raise Fire Resist only, and it tempers a runeword’s line summed with its base’s own magic as one line (Phoenix’s Enhanced Damage rises 40% of its total). Tools of the Trade can also put Knockback on crafted gloves.</p>
<p><strong>How to open:</strong> Click Charsi in camp → <strong>Forge</strong>, then Shift-click an item in your inventory to place it on the anvil. Hover the item to see color-coded lines: <strong>orange</strong> = already tempered, <strong>blue</strong> = eligible, <strong>white</strong> = last tempered, <strong>grey</strong> = ineligible (Cannot Be Frozen, sockets, set green bonuses, socketed jewel lines, base weapon/armor damage or defense). Patch 20261207.1 also fixed online tempering lag/dropped Undo and highlighted runeword base-added lines (such as Phoenix’s Enhanced Damage on a Paladin shield).</p>
'''),
            ('temper-odds', 'Temper caps, success rates, and average Essence cost', '''
<p>Each eligible line grants 2 tempers to the item’s total cap (maximum 10 tempers before Hellforge). On crafted items from <em>Tools of the Trade</em>, sockets and Cannot Be Frozen each count toward the cap line total (so 4 temperable lines + both reaches 10 tempers).</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Eligible lines</th><th>Max Tempers</th><th>After God-Tier Hellforge</th></tr></thead>
<tbody>
<tr><td>1</td><td>2</td><td>4</td></tr>
<tr><td>2</td><td>4</td><td>8</td></tr>
<tr><td>3</td><td>6</td><td>12</td></tr>
<tr><td>4</td><td>8</td><td>16</td></tr>
<tr><td>5 or more</td><td>10</td><td>20</td></tr>
</tbody>
</table></div>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Current Tempers</th><th>Next Temper chance</th><th>Avg. Essences to reach</th></tr></thead>
<tbody>
<tr><td>0</td><td>100%</td><td>0</td></tr>
<tr><td>1</td><td>80%</td><td>1</td></tr>
<tr><td>2</td><td>67%</td><td>2</td></tr>
<tr><td>4</td><td>50%</td><td>6</td></tr>
<tr><td>6</td><td>40%</td><td>10</td></tr>
<tr><td>8</td><td>33%</td><td>15</td></tr>
<tr><td>9</td><td>31%</td><td>18</td></tr>
<tr><td>10</td><td>Cap reached (use Hellforge)</td><td>21</td></tr>
</tbody>
</table></div>
<p><strong>Practical tip:</strong> Clean early (1 Essence) if your first 1–2 tempers land on dead stats; save Undo (3 Essences) for high-count items (6+ tempers) where resetting from zero would cost far more than 3 Essences.</p>
'''),
            ('essence-farming', 'How to farm Burning Essence of Terror', '''
<ul>
<li><strong>Terror tier bosses:</strong> Drop 1 Essence below tier 50, 2 from tier 50, 3 from tier 100 (+1 every 50 tiers), plus <strong>+1 bonus Essence in Acts III and IV</strong> (which drop no Pandemonium keys), plus a bonus roll (12% at 0% MF up to 28% at 300% MF).</li>
<li><strong>The Siege:</strong> Act bosses drop Essences using the same formula at the tier the Siege clock has reached.</li>
<li><strong>Treasure Thief:</strong> Drops a full boss stack for that tier (1 below tier 50, 7 at tier 300, 21 at tier 1,000; 1 in Normal/Nightmare/Hell).</li>
<li><strong>Random floor drops:</strong> Roughly 1 in 550 item drops in Terror tiers or The Siege drops with a bonus Essence beside it.</li>
</ul>
'''),
            ('imbue', 'Imbue, Horadric Malus & Tools of the Trade', '''
<p>Charsi’s classic <strong>Imbue</strong> costs gold—or consumes a <strong>Horadric Malus</strong> from your inventory for free without raising her future gold price. You can earn up to 3 Horadric Malus rewards per class from Deckard Cain’s <a href="/d2-survivors/quests/">Act I by Name (Normal), Pindleskin (Hell), and The Cow Tier (Terror)</a> quests.</p>
<p>Charsi also offers <strong>Tools of the Trade</strong>, a special 7-wave crafting run against The Smith where you build a custom crafted item (including Rings, Amulets, Amazon Arrow/Bolt quivers, and—with D2R files—<strong>Warlock Grimoires</strong> with Warlock skill/tree lines; no other class rolls Warlock grimoire lines, and Bind Demon cannot bind the Tools of the Trade smiths as of Patch 20261217.2). Manually using Save and Exit or closing the window forfeits the run, though an online-play update mid-run preserves both your item in progress and the Essences spent on it. Crafted helms cap at <strong>+3 to All Skills</strong>, and Patch 20261216.3 restored legitimacy for pre-Warlock crafted items under D2R files.</p>
'''),
        ],
    ),
    dict(
        slug='runewords', updated='2026-12-28', patch='20261224.1',
        fmt='entry',
        tag='Items & Runewords · Patch 20261224.1',
        title='D2 Survivors Runewords & Items: Drops, Sockets, Jewels & Loot Filter',
        h1='D2 Survivors Runewords, Sockets & Loot Filter',
        desc='How all 94 Runewords drop in D2 Survivors (no rune cubing required), ilvl 86 top-rune threshold, Larzuk Essence sockets, caster jewels, charms, and how to drop or filter items.',
        image='skill-tree',
        alt='D2 Survivors interface showing character progression and skill options',
        answer='In D2 Survivors, all 94 base Runewords (78 classic + 16 D2R)—plus 5 Warlock Runewords (Authority, Void, Coven, Vigilance, Ritual) when running with D2R files—drop already assembled; individual runes and white bases never drop. Runewords drop roughly once per 4.5 Uniques (about 1 per Hell run), and the six highest-rune Runewords (Lo, Sur, Ber, Jah, Cham, Zod—including Enigma, Grief, and Infinity) unlock starting at item level 86 (Terror Tier 1+ and The Siege).',
        sections=[
            ('how-runewords-drop', 'How Runewords drop and scale in D2 Survivors', '''
<ul>
<li><strong>Collection ties:</strong> With identical stats the ethereal Runeword replaces its plain counterpart in the collection. Check the translucent icon in Buy Back if you sold one by mistake.</li>
<li><strong>Pre-assembled drops:</strong> A Runeword rolls right after the Unique roll using 25% of the drop’s Unique bonus (Magic Find applies). You never collect loose runes or white bases, and you cannot put jewels or Larzuk’s Essence into a Runeword.</li>
<li><strong>Item level &amp; ilvl 86 gate:</strong> Each Runeword’s minimum ilvl equals its highest rune’s level (from 13 for Nadir/Steel). Top-tier Runewords using <strong>Lo, Sur, Ber, Jah, Cham, or Zod</strong> require <strong>ilvl 86</strong>, which every Terror tier (from Tier 1) and The Siege meets.</li>
<li><strong>Smart class bases:</strong> Rare Runewords roll on top-tier bases your class can equip, and 1 in 20 drops Ethereal (+50% base damage/defense, -10 STR/DEX requirement for mercenaries).</li>
<li><strong>Forge compatible:</strong> Unlike Uniques, you can both <strong>Temper</strong> and <strong>Upgrade</strong> a Runeword’s base (Normal → Exceptional → Elite) at <a href="/d2-survivors/forge/">Charsi’s Forge</a>.</li>
</ul>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Stage</th><th>Notable Runewords</th><th>Key rune / ilvl gate</th><th>Primary use</th></tr></thead>
<tbody>
<tr><td>Early / Leveling</td><td>Stealth, Leaf, Lore, Nadir, Steel, Spirit, Insight</td><td>ilvl 13–27 (Tal–Sol)</td><td>Fast cast rate, mana sustain (Insight on Merc), +Skills</td></tr>
<tr><td>Mid / Hell Climb</td><td>Smoke, Treachery, Lionheart, Smoke, Obedience, Crescent Moon</td><td>ilvl 35–45 (Io–Pul)</td><td>All Resistances, IAS/Fade procs, -Enemy Lightning Res</td></tr>
<tr><td>Endgame (Terror 1+)</td><td>Enigma, Grief, Infinity, Fortitude, Call to Arms, Chains of Honor, Heart of the Oak</td><td>ilvl 86 (Lo / Sur / Ber / Jah / Cham / Zod)</td><td>Teleport, Conviction aura, massive flat/ED damage, +All Skills</td></tr>
<tr><td>D2R Class Specials</td><td>Mosaic (Assassin), Metamorphosis (Druid), Flickering Flame, Cure, Hustle</td><td>Included among the 94 base Runewords</td><td>Charge retention for Martial Arts, Mark of the Bear/Wolf (temperable at Forge)</td></tr>
<tr><td>Warlock Specials (D2R files)</td><td>Authority, Void, Coven, Vigilance, Ritual</td><td>5 extra Runewords (Patch 20261216.2)</td><td>Drop only when running with Warlock-enabled D2R game files (<a href="/d2-survivors/warlock/">Warlock guide</a>)</td></tr>
</tbody>
</table></div>
<h3>All 33 rune item-level gates (Patch 20261224.1)</h3>
<p>A Runeword can drop once the monster’s item level reaches its highest rune’s level—except the six top runes (Lo through Zod), which all wait for <strong>ilvl 86</strong> (every Terror tier and The Siege). Each rune up the ladder is only 4% rarer than the one before (a Jah Runeword rolls once per 2.1 Sol ones):</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Tier</th><th>Runes &amp; minimum item level</th><th>Where they start dropping</th></tr></thead>
<tbody>
<tr><td>Low (11–25)</td><td>El 11, Eld 11, Tir 13, Nef 13, Eth 15, Ith 15, Tal 17, Ral 19, Ort 21, Thul 23, Amn 25</td><td>Normal Acts II–V (any fitting base)</td></tr>
<tr><td>Mid (27–45)</td><td>Sol 27, Shael 29, Dol 31, Hel 33, Io 35, Lum 37, Ko 39, Fal 41, Lem 43, Pul 45</td><td>Normal Baal &amp; Nightmare Acts I–III</td></tr>
<tr><td>High (47–57)</td><td>Um 47, Mal 49, Ist 51, Gul 53, Vex 55, Ohm 57</td><td>Nightmare Acts III–V &amp; Hell (top 75% class bases from Ohm)</td></tr>
<tr><td>Top 6 (ilvl 86 gate)</td><td>Lo (59), Sur (61), Ber (63), Jah (65), Cham (67), Zod (69) — all require <strong>ilvl 86</strong></td><td>Hell Act II–V bosses/deep areas, every <a href="/d2-survivors/the-siege/">Terror tier &amp; The Siege</a></td></tr>
</tbody>
</table></div>
'''),
            ('sockets-jewels', 'Sockets, Gems vs Jewels & Larzuk’s Essence', '''
<ul>
<li><strong>Are there Gems in D2 Survivors?</strong> No loose Gems or Runes drop as items. Touching a <strong>Gem Shrine</strong> awards bonus experience plus 1 collectible <strong>Jewel</strong> (Rare 1 in 4 times), and all item sockets take Jewels exclusively.</li>
<li><strong>Larzuk’s Essence (adding sockets):</strong> Drops from Terror tier and Siege act bosses (12% at 0% MF, ~28% at 300% MF) and in Tools of the Trade (3% per wave end, up to 25% from The Smith). Stored beside your keys—click it, then click a weapon, shield, helm, circlet, or body armor to add 1–2 sockets on Magic items or 1 socket on Rare, Set, Unique, or Crafted items.</li>
<li><strong>Caster Jewels:</strong> About 1 in 104 drops is a Magic or Rare Jewel (blue gem on automap). Unlike classic D2, jewels here can roll <strong>+% Elemental/Magic Skill Damage</strong> (20–25%, or 40–50% on ilvl 66+ Magic jewels) and <strong>-% Enemy Resistance</strong> (2–4%, or 5–8% on Magic). Drop a jewel directly onto an empty or occupied socket to insert or swap it (the old jewel returns to your hand).</li>
</ul>
'''),
            ('charms', 'Charms, Sunder Charms & the 8×4 Charm Window (Key: H)', '''
<p>Charms only grant bonuses while placed inside your dedicated <strong>8×4 Charm Window</strong> (expanded from 5×4 in Patch 20261216.2, adding room for three more Grand Charms)—press <strong>H</strong> (or click the Charm button on the inventory frame) to open it in place of the paper doll. Charms left in your regular 10×4 inventory or stash give zero stats (their tooltip warns in red), and mercenaries never benefit from charms. Hover the Charm Window title to view every active charm stat summed together.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Charm type</th><th>Grid size</th><th>Affix level vs ilvl</th><th>Key farming rule</th></tr></thead>
<tbody>
<tr><td><strong>Small Charm</strong></td><td>1×1</td><td>ilvl − 14 (closes from ilvl 86)</td><td>Best for filling single-cell gaps with Life, Resistances, and Magic Find.</td></tr>
<tr><td><strong>Large Charm</strong></td><td>1×2</td><td>ilvl − 7 (closes from ilvl 93)</td><td>Bridge slot; also the size of the unique <strong>Hellfire Torch</strong> (1×2).</td></tr>
<tr><td><strong>Grand Charm</strong></td><td>1×3</td><td>ilvl − 0 (full ilvl)</td><td>Rolls <strong>+1 Skill Tree (“Skiller”)</strong> from ilvl 50+ at <strong>26× classic frequency</strong> (~37% of ilvl 50+ Grand Charms roll a skiller, ~1 in 22 for your own class).</td></tr>
</tbody>
</table></div>
<ul>
<li><strong>Drop rate, rarity rule &amp; floor visibility:</strong> Official desktop-app charms roll <strong>Magic or Unique only—never Rare</strong>, and there is <strong>no Orb of Ascension</strong> charm crafting (ignore non-official clone lists that claim rare charms or crafting orbs). Roughly 1 in 139 drops is a charm (equal chance of Small, Large, or Grand; never sold or gambled). Magic charms show an <strong>orange name</strong> on the floor and an orange tablet icon on the automap so they never blend into blue gear.</li>
<li><strong>Sunder Charms (Patch 20261216.2–20261224.1):</strong> All six D2R Sunder Charms are ilvl 75 Grand Charms that drop in <strong>Hell and Terror tiers</strong> (in every game, no Warlock files required). While placed in your Charm Window, a Sunder Charm breaks its element’s immunity to <strong>95%</strong> (your mercenary and summons benefit too; duplicates do not stack). Once broken, <strong>Amplify Damage</strong>, <strong>Decrepify</strong>, and your <strong>-% to Enemy Resistance</strong> take full effect (Conviction and Lower Resist apply at one-fifth).</li>
</ul>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Sunder Charm (ilvl 75 Grand Charm)</th><th>Immunity broken to 95%</th><th>Best paired debuff / pierce</th></tr></thead>
<tbody>
<tr><td><strong>Cold Rupture</strong></td><td>Cold</td><td>Cold Mastery, -% Enemy Cold Res jewels, Lower Resist (1/5)</td></tr>
<tr><td><strong>Flame Rift</strong></td><td>Fire</td><td>Conviction / Lower Resist (1/5), -% Enemy Fire Res (Flickering Flame, Phoenix, jewels)</td></tr>
<tr><td><strong>Crack of the Heavens</strong></td><td>Lightning</td><td>Infinity Conviction (1/5), Crescent Moon, Griffon’s Eye, -% Enemy Lightning Res</td></tr>
<tr><td><strong>Rotting Fissure</strong></td><td>Poison</td><td>Lower Resist (1/5), Death’s Web, -% Enemy Poison Res jewels</td></tr>
<tr><td><strong>Bone Break</strong></td><td>Physical</td><td>Amplify Damage (−100% full value) or Decrepify (−50% full value)</td></tr>
<tr><td><strong>Black Cleft</strong></td><td>Magic</td><td>-% Enemy Magic Resistance on gear (e.g. Sling) &amp; caster jewels</td></tr>
</tbody>
</table></div>
<ul>
<li><strong>Unique Charms (limit 1 each):</strong> <strong>Gheed’s Fortune</strong> (Grand Charm, ilvl 70) drops from regular monsters; its <em>Reduces all Vendor Prices</em> stacks with worn gear (such as Edge) on gambles, Imbue, and Buy Back, though not on Charsi’s Ranks. <strong>Annihilus</strong> (1×1, Diablo Clone) and <strong>Hellfire Torch</strong> (1×2, Uber Tristram; rolls +3 Warlock with D2R files) drop exclusively from <a href="/d2-survivors/ubers/">endgame Ubers</a>.</li>
</ul>
'''),
            ('uniques-stash', 'Uniques, Sets, Stash Collection & 3 Gear Sets', '''
<ul>
<li><strong>Full drop pool &amp; smart class weighting (Patch 20261216.2–20261219.1):</strong> D2 Survivors includes <strong>393 Uniques</strong> (all 1.14 uniques except Rainbow Facet, plus D2R’s Wraithstep, Hellwarden’s Will, Gheed’s Wager, Sling, and the 6 Sunder Charms) and <strong>127 classic Set items</strong> across 32 sets plus D2R’s <strong>Bane’s Garments</strong>. With Warlock-enabled D2R files, off-hand Grimoires (15 bases + 4 uniques), the <strong>Horazon’s Splendor</strong> set, and 4 cross-class Warlock-skill uniques (Dreadfang, Bloodpact Shard, Opalvein, Entropy Locket) also join the pool, and <strong>Wraithstep</strong> rolls +1 to one of the Warlock’s skill trees as in the remaster (Patch 20261219.1). Gear-granted <strong>Evade</strong> (such as Hysteria’s +6) now works while walking or running on every class, and passives raised by an item’s “+N to a skill” line display at their real level in the skill tree instead of “Not learned” (Patch 20261219.1). Unlike classic D2, a Unique roll can land on any unique within your drop’s item level and treasure class, weighted <strong>75% toward your active class’s weapons/class gear plus universal armor &amp; jewelry</strong>. Hell multiplies Unique/Runeword/Set odds by 1.5×, and Terror tiers / The Siege by 1.9×.</li>
<li><strong>Uniques Tab (628 shared slots) &amp; Collect button:</strong> Alongside your 10×12 personal tab and 6 shared tabs, the <strong>Uniques tab</strong> holds one copy of every Unique, Set item, Runeword (tracked per base type: 1H, 2H, shield, helm, armor), and Standard of Heroes. Use <strong>Collect</strong> to stash missing items from your inventory in one click without pulling tempered items out of stash tabs.</li>
<li><strong>3 Gear Sets (stones 1, 2, 3):</strong> Left of <em>Collect</em> in the camp stash, click an empty stone to save your hero’s full worn gear, swap weapon set, and Charm Window; click it again to equip the set from anywhere in your stash or other heroes (right-click to overwrite).</li>
<li><strong>Per-item Keep / Sell flags (Patch 20261214.1):</strong> On any kept card in the Uniques tab, click the corner <em>Filter</em> badge to toggle <strong>Keep</strong> (always pick up extra copies to temper) or <strong>right-click for red Sell</strong> (automatically sells every future duplicate on pickup—including Ethereal copies—overriding broader filter lines; disabled on Annihilus, Torch, and Gheed’s Fortune).</li>
<li><strong>Magic Find diminishing returns:</strong> Magic Find counts 100% for Magic items, but diminishes on Rare (k=600), Set (k=500), and Unique/Runeword (k=250) rolls—for example, <strong>200% MF</strong> gives +150% Rare / +142% Set / +111% Unique, <strong>300% MF</strong> gives +200% / +187% / +136%, and <strong>500% MF</strong> gives +272% / +250% / +166%. Remember that Terror tiers and The Siege automatically add +3% MF per tier up to T40 (+1% per tier after), and a level-99 Experience Shrine grants +200% MF.</li>
<li id="quivers"><strong>Quivers (Arrows &amp; Bolts, official Patch 20261224.1 rules):</strong> About <strong>1 in 42</strong> drops is an Arrow (bow off-hand) or Bolt (crossbow off-hand) quiver worn in the shield slot. Unlike classic Diablo II’s plain quivers, D2 Survivors quivers roll <strong>Magic and Rare</strong> with bow or crossbow affixes (including <strong>+Bow and Crossbow Skills</strong>) and never run out of ammo. Anyone can equip one (and the <strong>Rogue Scout</strong> mercenary equips Arrows); Charsi sells none, Gheed’s gamble offers them to Amazons, and <a href="/d2-survivors/the-siege/#tools-of-trade">Tools of the Trade</a> can craft custom orange quivers. Quivers cannot block, cannot be socketed, have no elite Upgrade base, and there are no Unique quivers in the official desktop app.</li>
</ul>
'''),
            ('loot-filter', 'Loot Filter, How to Sell or Drop Items & “Not in your collection”', '''
<p><strong>How to drop or sell items:</strong> During a run, drag an item outside the inventory panel to drop it on the ground (between runs there is no floor, except Wirt’s Leg and Horadric Codex which discard permanently). To <strong>sell items instantly</strong>, <strong>Shift-click</strong> any sellable item in your inventory to sell it straight to Charsi for banked gold (or press <strong>Y / Triangle / X</strong> on a gamepad), or set the <strong>LOOT FILTER</strong> to <code>SELL</code> / <code>HIDE AND SELL</code> to auto-sell on pickup without using bag space. <strong>What does “Not in your collection” mean?</strong> Any Unique, Set item, or Runeword missing from your 628-slot Uniques tab shows purple <em>“Not in your collection”</em> text, a star after its floor name, and a pulsing purple glint on the automap—and the Loot Filter always picks it up automatically.</p>
<p>Open <strong>LOOT FILTER</strong> in GAME OPTIONS or the Esc menu to pick a preset—none of the presets touch Charms or Jewels:</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Preset</th><th>Behavior</th></tr></thead>
<tbody>
<tr><td><strong>HIDE MAGIC</strong></td><td>Leaves Magic gear (except Charms/Jewels) hidden on the floor</td></tr>
<tr><td><strong>SELL MAGIC</strong></td><td>Auto-sells Magic gear on pickup</td></tr>
<tr><td><strong>SELL MAGIC AND RARE</strong></td><td>Auto-sells Magic and Rare gear on pickup</td></tr>
<tr><td><strong>MY CLASS ONLY</strong></td><td>Auto-sells gear your class cannot use</td></tr>
<tr><td><strong>RARES FOR MY CLASS</strong></td><td>Keeps only Charms, Jewels, and usable Rares</td></tr>
</tbody>
</table></div>
<ul>
<li><strong>Patch 20261214.1 Loot Filter layout &amp; safety:</strong> Clicking any filter line now expands all its options (<code>PICK UP</code>, <code>KEEP</code>, <code>HIDDEN</code>, <code>SELL</code>, <code>HIDE AND SELL</code>) directly to click, displays a one-sentence summary underneath explaining what happens to those items (turning red if a broader rule conflicts with Charms or quivers), and moves per-slot lines (<code>WEAPONS</code> to <code>AMULETS</code>) to a second <strong>BY KIND</strong> page. Clicking a <code>HIDDEN</code> item on the floor no longer picks it up—use <code>HIDE AND SELL</code> if you still want the gold.</li>
<li><strong>Endgame filter switches:</strong> Keep <strong>CHASED JEWELS</strong> ON (auto-picks +% Skill Damage, -% Enemy Res, IAS, or ED jewels), set <strong>IN MY COLLECTION</strong> and <strong>RUNEWORDS</strong> to <em>BETTER ONLY</em> once your Uniques tab fills up, and use per-item <strong>Sell</strong> flags on the Uniques tab to auto-sell unwanted repeat uniques.</li>
</ul>
'''),
        ],
    ),
]
