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
        updated='2026-12-15',
        patch='20261214.1',
        tag='Builds & classes · Patch 20261214.1',
        title='D2 Survivors Builds & Best Classes: All 7 Hero Guides',
        h1='D2 Survivors Builds & Best Classes',
        desc='Best D2 Survivors builds and class picks for Patch 20261214.1: all 7 classes compared with starting stats, life growth, evolutions, and Terror tier setups.',
        image='druid-select',
        alt='D2 Survivors class selection screen showing the seven Diablo II hero classes',
        answer='For the smoothest climb from Normal into Terror tiers, start with Paladin (every drafted aura runs simultaneously), Assassin (Traps scale with weapon stats and clear off-screen), or Sorceress (Faster Cast Rate and Warmth shorten Blizzard, Meteor, Frozen Orb, and Hydra cooldowns). For deep Terror pushing, Barbarian (Throw/Lacerator or Berserk) and Paladin aura-stacking remain top endgame performers.',
        sections=[
            ('best-picks', 'Best classes and builds at a glance', '''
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
</tbody>
</table></div>
<p>If you are still unlocking Nightmare and Hell, prioritize one clear primary tree first so you can also complete Deckard Cain’s <em>One Tree</em> quests for permanent <a href="/d2-survivors/quests/">Book of Skill and Potion of Life rewards</a>.</p>
'''),
            ('stats-table', 'All 7 classes: base stats and life growth', '''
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
</tbody>
</table></div>
<p><strong>Attribute rules to plan around:</strong> Energy adds +1% fire, cold, lightning, poison, and magic damage (+1.5% for Necromancer). Strength raises melee damage, summon physical hits, and physical spells (like Druid’s Twister and Tornado). Remember that item Increased Attack Speed also feeds Faster Cast Rate at 0.5×—see <a href="/d2-survivors/attack-speed/">Attack Speed vs FCR</a> before choosing weapons.</p>
'''),
            ('class-setups', 'Recommended build setups for all 7 classes', '''
<h3>Paladin — Multi-Aura Zeal / Fist of the Heavens</h3>
<ul>
<li><strong>Core skills:</strong> Draft Offensive Auras (Might, Holy Shock, Fanaticism, Conviction) alongside Defensive Auras (Prayer, Defiance, Salvation). Unlike classic D2, every aura you draft runs together.</li>
<li><strong>Key evolutions:</strong> Herald of Zakarum (Lv 18), Passion (Lv 18), Exile (Lv 30), Fist of the Heavens (Lv 30).</li>
<li><strong>Gear &amp; Forge priority:</strong> +All Skills, Damage Reduced (Terror tiers raise the cap to 75%), and tempered <a href="/d2-survivors/runewords/">Exile, Enigma, or Dream</a> runewords. Since Patch 20261207.1, Blessed Hammer, Holy Bolt, and Fist of the Heavens scale with items’ +% Magic/Lightning Skill Damage, and Concentration multiplies hammers and Fist of the Heavens by +8% per level.</li>
</ul>
<h3>Barbarian — Throw (Lacerator) &amp; Berserk</h3>
<ul>
<li><strong>Core skills:</strong> Double Throw → Lacerator (Lv 18) for screen-wide ranged clears, or Concentrate (Lv 18) → Berserk (Lv 30) for heavy single-target boss kills, backed by Battle Orders (Lv 24), Battle Command (Lv 30), Shout, and Natural Resistance.</li>
<li><strong>Gear &amp; Forge priority:</strong> High-damage elite throwing weapons or Grief/Fortitude, Life Leech, and Charsi-tempered Enhanced Damage lines.</li>
</ul>
<h3>Assassin — Lightning &amp; Death Sentry Trapsin</h3>
<ul>
<li><strong>Core skills:</strong> Charged Bolt Sentry → Lightning Sentry (Lv 24) + Death Sentry (Lv 30) for corpse-explosion chain clears, plus Burst of Speed or Fade and Shadow Master (Lv 30).</li>
<li><strong>Alternative:</strong> Martial Arts with Claws of Thunder / Phoenix Strike once you find the <strong>Mosaic</strong> runeword so finishers keep charges.</li>
</ul>
<h3>Sorceress — Blizzard / Frozen Orb or Meteor / Hydra</h3>
<ul>
<li><strong>Core skills:</strong> Ice Blast → Glacial Spike (Lv 18) → Blizzard (Lv 24) + Frozen Orb (Lv 30) with Cold Mastery and Warmth; or Fire Ball (Lv 12) → Meteor (Lv 24) + Hydra (up to 6 active at once).</li>
<li><strong>Scaling edge:</strong> Warmth and Faster Cast Rate reduce cooldowns down to 50% at cap and down to 40% past cap (half scaling past cap). Masteries lower enemy resistances directly, and since Patch 20261207.1 Cold Mastery and Lightning Mastery also multiply your cold and lightning skills (as Enchant does for fire), while Chain Lightning jumps once more for every 5 levels items add to it.</li>
</ul>
<h3>Amazon — Lightning Fury Javazon / Strafe Bowazon</h3>
<ul>
<li><strong>Core skills:</strong> Charged Strike (Lv 18) + Lightning Fury (Lv 30) with Pierce, Critical Strike, and Valkyrie; or Multiple Shot → Strafe (Lv 24) + Freezing Arrow (Lv 30).</li>
<li><strong>Controller tip:</strong> In Tools of the Trade, move between cards with the stick and use the buttons to select, reroll or raise a card. The gem shrine after The Smith now gives a collectible jewel.</li>
<li><strong>Crafting tip:</strong> From Patch 20261203.1 onward, Charsi’s Tools of the Trade offers Arrow and Bolt quivers as craftable bases for Amazon.</li>
</ul>
<h3>Druid — Summon Zoo or Elemental Caster</h3>
<ul>
<li><strong>Core skills:</strong> Summon Spirit Wolf (Lv 6) → Dire Wolf (Lv 18) → Summon Grizzly (Lv 30) + Heart of Wolverine (Lv 18); or Elemental Tornado/Hurricane. If an unwanted shapeshift or skill disrupts your rotation, right-click the slot to rest it—see <a href="/d2-survivors/druid-skills/">Druid rest vs Akara re-draft</a>.</li>
</ul>
<h3>Necromancer — Poison Nova / Bone Spirit</h3>
<ul>
<li><strong>Core skills:</strong> Bone Spear (Lv 18) → Bone Spirit (Lv 30) or Poison Nova (Lv 30), paired with Decrepify (Lv 24) to slow act bosses and Iron/Fire Golem. Stack Energy and caster jewels (+% Skill Damage and -% Enemy Resistance). Since Patch 20261209.1, Bone Wall and Lower Resist multiply bone and poison spells by +20% per level (just as Skeleton Mastery multiplies summons).</li>
</ul>
<p><strong>Using a second set on 20261211.1:</strong> Turn on <strong>AUTO SWAP</strong> in GAME OPTIONS (off by default) to automatically swap to weapon set II to cast lasting buffs and summons such as Battle Orders and golems. Allow at least one second after returning to your first set before another automatic swap. Check the camp tree for a class skill granted by gear. It counts as learned for modifiers, including the five-second wait skip on Static Field. Compare golem damage by type in the meter.</p>
<p><strong>Patch 20261214.1 (14 December):</strong> Fire Blast, Wake of Fire and Wake of Inferno deal 20% more damage, and Blade Sentinel, Blade Fury and Blade Shield now grow with each other’s levels. The Necromancer’s Lure also draws uniques, as the Barbarian’s Grim Ward Lure does, and a class skill from an item’s +skill line no longer recharges faster than the same skill learned, so Grim Ward totems stop piling up. Claws of Thunder with Thunderclap no longer doubles its damage each time a finisher releases kept charges. The Act I Rogue can wear an Arrows quiver in her left hand, and she and the Iron Wolf now shoot while your hero moves. The damage meter also shows your hero’s peak damage per second for the run, and a click on weapon set I / II above the left skill button swaps weapons like W.</p>
'''),
            ('mercenaries', 'Mercenaries and endgame tuning', '''
<p>Mercenaries inherit their own gear, auras, and skills, and their kills count for your quests. A Desert Mercenary’s aura (Prayer, Defiance, Thorns, Might, Holy Freeze) applies around him and boosts nearby summons, while a Rogue Scout casts Inner Sight on shots to drop enemy defense.</p>
<h3>Christmas Event Mercenary: Frost Grump (Patch 20261205.1+)</h3>
<p>From <strong>6 December to 1 January</strong> (UTC day), Kashya offers a fifth hireling—the <strong>Frost Grump</strong> (100 gold, level 15)—who stays permanently on your class’s roster after the event once hired. He fights in melee with axes, maces, or clubs (no shield), can wear any helm or Druid pelt, and has +25 higher innate Cold Resistance than other mercenaries. <strong>Patch 20261209.1 dual-wield:</strong> Frost Grump can now hold a second one-handed axe, mace, or club in his left hand and alternates attacks between both weapons.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Frost Grump skill</th><th>Unlocks</th><th>Effect &amp; best pairing</th></tr></thead>
<tbody>
<tr><td><strong>Heart of Wolverine</strong></td><td>Lv 18 (Always on)</td><td>Adds <strong>+104%</strong> physical weapon/summon damage at Lv 45 and <strong>+181%</strong> at Lv 78, plus <strong>+8.7% / +14.9%</strong> critical strike chance for weapon attacks (does not boost spells). Top pick for Barbarian, Amazon, Summon Druid, and melee Paladin.</td></tr>
<tr><td><strong>Maul &amp; Shock Wave</strong></td><td>Lv 15 / Lv 24</td><td>Each Maul hit stacks +20% damage (up to 6) and freezes at max charges; with Shock Wave, every 3rd hit unleashes a freezing shock wave (150 radius).</td></tr>
<tr><td><strong>Arctic Blast &amp; Hurricane</strong></td><td>Lv 15 / Lv 30</td><td>Cold breath attack and an 8-second, 130-radius chilling storm around the mercenary.</td></tr>
<tr><td><strong>Cyclone Armor</strong></td><td>Lv 15 (Always on)</td><td>Adds up to +40% Fire, Cold, and Lightning resistance to keep him alive in Terror tiers.</td></tr>
</tbody>
</table></div>
<p><strong>Event gear chain (12–48 presents):</strong> Collecting Stolen Presents during the Christmas event unlocks <strong>Krampus’s Horns</strong> (12 presents: +4 All Skills, Lv 12 Holy Freeze aura, +3 Blizzard), <strong>Krampus’s Mask</strong> (24), <strong>Krampus’s Lash</strong> (36: Lv 12 Conviction flail for Frost Grump), <strong>Krampus’s Hide</strong> (48: Lower Resist armor), and a final gift letter to Diablo—see <a href="/d2-survivors/quests/#christmas">Christmas: the Stolen Presents</a>. Once your class defeats Hell Baal, unlock Terror tiers to farm ilvl 86+ <a href="/d2-survivors/runewords/">endgame runewords</a>, temper your best gear at <a href="/d2-survivors/forge/">Charsi’s Forge</a>, and collect keys for <a href="/d2-survivors/ubers/">Hellfire Torch and Annihilus</a>.</p>
'''),
        ],
    ),
    dict(
        slug='quests',
        fmt='entry',
        updated='2026-12-12',
        patch='20261211.1',
        tag='Quests & secrets · Patch 20261211.1',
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
<li><strong>How to spot a shard:</strong> Each shard spawns between 0:25 and 3:20 of the act (seeded per run, so CONTINUE preserves it). It has <strong>no automap icon</strong>, but emits a faint hum within 1 screen and a silver beam + twinkling star once on-screen.</li>
<li><strong>Where shards never spawn:</strong> Secret Cow Level, Cow Tier, and Tristram.</li>
<li><strong>Claiming Tyrael’s Wings:</strong> With 10/10 shards, defeat Baal in Act V (any difficulty or Act V Terror tier—Patch 20261205.3 fixed Tyrael waiting after Baal in Terror tiers too). Tyrael appears by Baal’s portal with a yellow “!”—walk up or click him to unlock <strong>Tyrael’s Wings</strong> (cosmetic toggle beside your body armor on the character screen; no stats, hidden in Druid wereforms).</li>
</ul>
'''),
            ('christmas', 'Christmas: the Stolen Presents (Krampus, Horns & Daily Gifts)', '''
<p>Added in Patch 20261205.1–20261205.3, the Christmas event runs from <strong>6 December to 1 January</strong>. Snow falls on the Rogue Encampment and a lit Christmas Tree stands by the waypoint (camp snow/tree follow your device date; daily presents and Kashya’s Frost Grump follow the server UTC day; Krampus spawns follow UTC online and device date offline).</p>
<ul>
<li><strong>Hunting Krampus (12 Stolen Presents):</strong> Krampus spawns at most once per run in one of the acts your run plays (he does <strong>not</strong> appear in Secret Cow Level, Tristram, The Siege, or Tools of the Trade). Defeating him drops unique-monster loot plus 1 Stolen Present that increments your save-wide Quest Log Tab V counter immediately.</li>
<li><strong>Krampus’s Horns (12/12 reward, once per save):</strong> Click the Christmas Tree with all 12 presents to claim <strong>Krampus’s Horns</strong>, a unique Grim Helm with <strong>+4 to All Skills</strong> (buffed from +3 in Patch 20261205.2), <strong>+20% Maximum Life</strong>, <strong>50% Magic Find</strong>, <strong>100% Extra Gold</strong>, <strong>Cold Resist +30%</strong>, <strong>Cannot Be Frozen</strong>, and <strong>a Level 12 Holy Freeze aura and +3 to Blizzard</strong> (Patch 20261207.1 replaced the old Level 20 Blizzard on kill, and Horns you already own change too). Unclaimed presents keep the tree active after 1 January; from 2 January 2027, Krampus’s Horns enters the global drop pool at Stone of Jordan rarity.</li>
<li><strong>Mercenary set after the Horns (Patch 20261207.1):</strong> Bring 12 more presents from Krampus to the Christmas tree for <strong>Krampus’s Mask</strong>, a helm for your mercenary with life steal and two sockets. After the Mask, another 12 presents give <strong>Krampus’s Lash</strong>, a Frost Grump flail with a level 12 Conviction aura. After the Lash, another 12 give <strong>Krampus’s Hide</strong>, a Frost Grump armor that curses with Lower Resist. Lower Resist from a mercenary’s gear now curses every monster near the one he hits.</li>
<li><strong>The final letter (all 48 presents):</strong> Once all 48 presents are back, write one letter to Diablo at the Christmas tree and choose your gift.</li>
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
        ],
    ),
    dict(
        slug='ubers',
        fmt='entry',
        updated='2026-12-12',
        patch='20261211.1',
        tag='Endgame & Ubers · Patch 20261211.1',
        title='D2 Survivors Ubers & Keys Guide: Torch, Organs & Annihilus',
        h1='D2 Survivors Ubers, Keys & Annihilus Guide',
        desc='How to farm and use Key of Terror, Hate, and Destruction in D2 Survivors, open Pandemonium levels for organs, clear Uber Tristram for Hellfire Torch, and spawn Diablo Clone for Annihilus.',
        image='druid-card',
        alt='D2 Survivors skill choice screen during a run',
        answer='Keys drop only in Terror tiers and The Siege from The Countess (Key of Terror), The Summoner (Key of Hate), and Nihlathak (Key of Destruction). You do not cube keys manually: once you hold 1 of each key, the camp waypoint automatically converts a Terror offer into a Pandemonium level. Clear all 3 Pandemonium bosses for organs to auto-unlock Uber Tristram (Hellfire Torch + Standard of Heroes), or sell 1 Stone of Jordan to any merchant with Terror tiers open to spawn Diablo Clone (Annihilus).',
        sections=[
            ('key-loop', 'How to use Keys: the 5-step Uber Tristram loop', '''
<p>Keys and organs are shared across all heroes on your save (Softcore and Hardcore separate), take no inventory slots, appear in red on the floor, and fly to you automatically when an act portal opens. Check your counts beside your gold in the inventory or on the waypoint’s Terror rows.</p>
<div class="table-wrap" tabindex="0"><table>
<thead><tr><th>Step</th><th>Where</th><th>What you do</th><th>Reward</th></tr></thead>
<tbody>
<tr><td>1</td><td>Any Terror tier or The Siege</td><td>Slay The Countess, The Summoner, and Nihlathak (marked with yellow crowned skulls)</td><td>Key of Terror, Key of Hate, Key of Destruction</td></tr>
<tr><td>2</td><td>Camp Waypoint</td><td>While holding 1 of each key, select the Terror offer that turned into a Pandemonium level</td><td>Enters Matron’s Den, Forgotten Sands, or Furnace of Pain</td></tr>
<tr><td>3</td><td>Pandemonium Level</td><td>Clear 9 waves and slay the mini-uber (capped at Terror 100 difficulty max)</td><td>Diablo’s Horn (Lilith), Baal’s Eye (Duriel), Mephisto’s Brain (Izual)</td></tr>
<tr><td>4</td><td>Camp Waypoint</td><td>While holding all 3 organs, select the Uber Tristram offer</td><td>Enters Uber Tristram</td></tr>
<tr><td>5</td><td>Uber Tristram</td><td>Slay Uber Mephisto, Uber Diablo, and Uber Baal</td><td><strong>Hellfire Torch</strong> + <strong>Standard of Heroes</strong></td></tr>
</tbody>
</table></div>
<p><strong>Important save warning:</strong> Starting a different waypoint run while you have a saved Pandemonium or Uber Tristram run abandons it and forfeits the spent keys or organs. From Patch 20261204.1, a Pandemonium level only counts as done once its uber dies, so dying there no longer locks out future key sets.</p>
'''),
            ('diablo-clone', 'Diablo Clone & Annihilus (Stone of Jordan)', '''
<p>The Diablo Clone is completely separate from Pandemonium keys:</p>
<ol>
<li>Ensure your hero has <strong>Terror tiers unlocked</strong> (beat Hell Baal first).</li>
<li>Sell <strong>1 Stone of Jordan</strong> to any merchant (Charsi, Gheed, an act smith, or via Auto Sell). You will see <em>“1 Stones of Jordan Sold to Merchants”</em> and <em>“Diablo Walks the Earth”</em>.</li>
<li>Enter your hero’s next ordinary <strong>Terror tier</strong>. The first super unique to spawn becomes Diablo Clone (4.1× Diablo’s life, minimum monster level 110, never weakens with time).</li>
<li>Defeat him for a guaranteed <strong>Annihilus</strong> charm drop.</li>
</ol>
<ul>
<li><strong>Where he does NOT spawn:</strong> Secret Cow Level, Pandemonium levels, Uber Tristram, The Siege, or Tools of the Trade—he waits until your next ordinary Terror tier.</li>
<li><strong>If you die or fail:</strong> Diablo Clone stays queued for that hero’s next Terror tier until you slay him, with no second Stone of Jordan required. As of Patch 20261207.1, a Stone of Jordan sold with Terror tiers open is consumed outright and no longer appears in Charsi’s Buy Back tab.</li>
<li><strong>Christmas event SoJ chance (6 Dec – 1 Jan):</strong> Clicking the camp Christmas Tree once per UTC day has a <strong>5% chance</strong> to roll a free Stone of Jordan—see <a href="/d2-survivors/quests/#christmas">Christmas daily presents</a>.</li>
</ul>
'''),
            ('standard-of-heroes', 'Key drop scaling & Standard of Heroes', '''
<ul>
<li><strong>Faster key farming:</strong> Deeper Terror tiers raise key drop rates, and <strong>The Infernal Siege</strong> drops keys 1.5× as often at every depth (overflowing past 100% into a chance at a second key).</li>
<li><strong>Acts III and IV bonus:</strong> Because Acts III and IV do not have key droppers, their Terror tier bosses drop an extra <strong>Burning Essence of Terror</strong> for <a href="/d2-survivors/forge/">Charsi’s Forge</a> instead.</li>
<li><strong>Amazon in Terror:</strong> Check Dodge, Avoid and Evade in the character panel. The 11 December display fix shows the higher Terror values (82.5% or 87.5%). The old 65% and 75% readings understated them.</li>
<li><strong>Terror tier notes (Patch 20261207.1–20261209.1):</strong> Crushing Blow removes less life past Terror tier 266 the deeper you push; clearing a Terror tier now opens a named red portal for each of the waypoint’s offers so Acts IV and V can also be entered by portal.</li>
<li><strong>What does Standard of Heroes do?</strong> Dropped alongside Hellfire Torch in Uber Tristram, Standard of Heroes is a trophy item with no combat stat; it can be stored in shared stash or sold to Charsi at a unique’s gold value.</li>
</ul>
<p>Before taking on Uber Tristram, make sure your build caps resistances and Damage Reduced (up to 75% in Terror tiers)—see <a href="/d2-survivors/builds/">Best Builds &amp; Classes</a> and <a href="/d2-survivors/runewords/">Runewords &amp; Loot Filter</a>.</p>
'''),
        ],
    ),
    dict(
        slug='forge',
        fmt='entry',
        updated='2026-12-15',
        patch='20261214.1',
        tag='Crafting & upgrades · Patch 20261214.1',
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
<tr><td><strong>Undo</strong></td><td>3 Essences</td><td>Immediately after a successful Temper</td><td>Reverts only the last temper landed (100% deterministic; instant click with no 0.5s wait from Patch 20261205.1; disabled after a fail or other action).</td></tr>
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
<p>Charsi also offers <strong>Tools of the Trade</strong>, a special 7-wave crafting run against The Smith where you build a custom crafted item (including Rings, Amulets, and Amazon Arrow/Bolt quivers as of Patch 20261204.1). Manually using Save and Exit or closing the window forfeits the run, though Patch 20261205.3 ensures that an online-play update mid-run now preserves both your item in progress and the Essences spent on it. Crafted helms cap at <strong>+3 to All Skills</strong> (Patch 20261205.2 also fixed pre-Christmas crafted All-Skills helms falsely showing “Not legit”).</p>
'''),
        ],
    ),
    dict(
        slug='runewords', updated='2026-12-12', patch='20261211.1',
        fmt='entry',
        tag='Items & Runewords · Patch 20261211.1',
        title='D2 Survivors Runewords & Items: Drops, Sockets, Jewels & Loot Filter',
        h1='D2 Survivors Runewords, Sockets & Loot Filter',
        desc='How all 94 Runewords drop in D2 Survivors (no rune cubing required), ilvl 86 top-rune threshold, Larzuk Essence sockets, caster jewels, charms, and how to drop or filter items.',
        image='skill-tree',
        alt='D2 Survivors interface showing character progression and skill options',
        answer='In D2 Survivors, all 94 Runewords (78 classic + 16 D2R) drop already assembled—individual runes and white bases never drop. Runewords drop roughly once per 4.5 Uniques (about 1 per Hell run), and the six highest-rune Runewords (Lo, Sur, Ber, Jah, Cham, Zod—including Enigma, Grief, and Infinity) unlock starting at item level 86 (Terror Tier 1+ and The Siege).',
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
<tr><td>D2R Class Specials</td><td>Mosaic (Assassin), Metamorphosis (Druid), Flickering Flame, Cure, Hustle</td><td>Included among the 94 Runewords</td><td>Charge retention for Martial Arts, Mark of the Bear/Wolf (temperable at Forge)</td></tr>
</tbody>
</table></div>
'''),
            ('sockets-jewels', 'Sockets, Larzuk’s Essence, Jewels & Charms', '''
<ul>
<li><strong>Larzuk’s Essence (adding sockets):</strong> Drops from Terror tier and Siege act bosses (12% at 0% MF, ~28% at 300% MF) and is stored beside your keys. Click it, then click a weapon, shield, helm, circlet, or body armor to add 1–2 sockets on Magic items or 1 socket on Rare, Set, Unique, or Crafted items.</li>
<li><strong>Caster Jewels:</strong> About 1 in 104 drops is a Magic or Rare Jewel (blue gem on automap). Unlike classic D2, jewels here can roll <strong>+% Elemental/Magic Skill Damage</strong> (20–25%, or 40–50% on ilvl 66+ Magic jewels) and <strong>-% Enemy Resistance</strong>. Drop a jewel directly onto an empty socket to insert it.</li>
<li><strong>Charms &amp; Charm Window:</strong> Charms stay active in your dedicated Charm Window rather than clogging regular inventory space. The loot filter never hides or auto-sells Charms or Jewels unless you explicitly change their lines.</li>
</ul>
'''),
            ('loot-filter', 'Loot Filter presets & how to drop items', '''
<p>To drop an unwanted item from your inventory, drag it outside the inventory panel onto the ground (note: Deckard Cain’s active quest rewards are bound to your hero and cannot be dropped until redundant). For faster farming, use the built-in Loot Filter presets—none of them touch Charms or Jewels:</p>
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
<p><strong>Endgame filter switches (Patch 20261204.1):</strong> Keep <strong>CHASED JEWELS</strong> ON (auto-picks every jewel with Skill Damage, Enemy Resistance, Attack Speed, or Enhanced Damage), and set <strong>RUNEWORDS</strong> to <em>BETTER ONLY</em> once your Uniques tab collection fills up so stronger rolls still drop into your bag.</p>
'''),
        ],
    ),
]
