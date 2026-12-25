"""Gameplay, tier list, talents/mastery, hidden bosses, database and config guides for Hordes of Azeroth."""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/hordes-of-azeroth/'
REPO = 'https://github.com/jonhaldors/hordes-of-azeroth'
RELEASE = REPO + '/releases'
UPDATED_STR = '25 Dec 2026'
FILTER_JS = '/assets/hordes-of-azeroth/filter.js?v=20261225'


def _data():
    return json.loads((ROOT / 'data/hordes-of-azeroth-data.json').read_text(encoding='utf8'))


def _slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def _ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def _rarity_badge(name):
    cls = 'rarity-' + re.sub(r'[^a-z]+', '', (name or 'common').lower())
    return f'<span class="rarity-tag {cls}">{escape(name)}</span>'


def _table(headers, rows, row_attrs=None, empty_msg=None):
    th = ''.join(f'<th>{h}</th>' for h in headers)
    tr_html = []
    for idx, row in enumerate(rows):
        attrs = ''
        if row_attrs and idx < len(row_attrs) and row_attrs[idx]:
            attrs = ' ' + ' '.join(f'{k}="{escape(str(v), quote=True)}"' for k, v in row_attrs[idx].items())
        tds = ''.join(
            f'<td data-label="{escape(headers[i], quote=True)}">{cell}</td>'
            for i, cell in enumerate(row)
        )
        tr_html.append(f'<tr{attrs}>{tds}</tr>')
    if empty_msg:
        tr_html.append(
            f'<tr class="empty-row" hidden><td colspan="{len(headers)}">{escape(empty_msg)}</td></tr>'
        )
    return (
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(headers[0], quote=True)}">'
        f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(tr_html)}</tbody></table></div>'
    )


def _head(title, answer, toc, kicker, updated=UPDATED_STR):
    links = ''.join(f'<a href="#{ident}">{text}</a>' for ident, text in toc)
    return (
        f'<header class="article-head" id="guide">'
        f'<p>Hordes of Azeroth · {escape(kicker)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="meta">Megabonk.org · Updated {updated} · v0.6.4</p>'
        f'</header>'
        f'<div class="article-layout"><aside class="toc"><strong>On this page</strong>{links}</aside><article class="prose">'
    )


def tier_list(shell):
    d = _data()
    total_classes = len(d['classes'])
    total_spells = sum(c['spell_count'] for c in d['classes'])
    answer = (
        'In <strong>Hordes of Azeroth v0.6.4</strong>, <strong>Paladin</strong> and <strong>Warlock</strong> lead '
        '<strong>S-Tier</strong> for Mythic pushing and safe clears after the v0.6.4 Consecration (+67%) and Hellfire '
        '(+150%) buffs, with <strong>Warrior</strong> right behind as the strongest melee cleaver. '
        '<strong>Hunter</strong>, <strong>Druid</strong>, and <strong>Priest</strong> sit in A-Tier for reliable kiting '
        'and sustain.'
    )
    toc = [
        ('goals', 'Best by mode'),
        ('s-tier', 'S-Tier'),
        ('a-tier', 'A-Tier'),
        ('b-tier', 'B-Tier'),
        ('patch-notes', 'v0.6.4 shifts'),
    ]
    body = _head('Hordes of Azeroth Tier List: Best Classes (v0.6.4)', answer, toc, 'Tier List')

    body += (
        f'<section id="tier-grid"><h2>v0.6.4 Class Tier Grid</h2><p class="tier-sub">v0.6.4 · Community &amp; Source-Data Rankings · Ranked across all {total_classes} classes '
        f'and {total_spells} spells for Normal, Heroic, Mythic &amp; Hardcore clearing</p>'
    )
    body += (
        '<div class="tier-grid" role="region" aria-label="v0.6.4 class tier grid">'
        '<div class="tier-row"><div class="tier-badge tier-s">S</div><div class="tier-chips">'
        '<a class="tier-chip" href="#class-paladin"><span>Paladin</span><small>Best overall &amp; Hardcore</small></a>'
        '<a class="tier-chip" href="#class-warlock"><span>Warlock</span><small>Peak AoE &amp; Mythic DPS</small></a>'
        '<a class="tier-chip" href="#class-warrior"><span>Warrior</span><small>Top melee cleave &amp; boss burn</small></a>'
        '</div></div>'
        '<div class="tier-row"><div class="tier-badge tier-a">A</div><div class="tier-chips">'
        '<a class="tier-chip" href="#class-hunter"><span>Hunter</span><small>Safest kiting &amp; traps</small></a>'
        '<a class="tier-chip" href="#class-druid"><span>Druid</span><small>Hybrid bleed &amp; AoE</small></a>'
        '<a class="tier-chip" href="#class-priest"><span>Priest</span><small>DoT sustain &amp; co-op aura</small></a>'
        '</div></div>'
        '<div class="tier-row"><div class="tier-badge tier-b">B</div><div class="tier-chips">'
        '<a class="tier-chip" href="#class-mage"><span>Mage</span><small>High burst, Arcane Blink bug</small></a>'
        '<a class="tier-chip" href="#class-shaman"><span>Shaman</span><small>Strong Haste scaling, slow start</small></a>'
        '<a class="tier-chip" href="#class-rogue"><span>Rogue</span><small>Fast Poison burst, fragile</small></a>'
        '</div></div>'
        '</div></section>'
    )

    body += '<section id="goals"><h2>Best class by goal &amp; game mode</h2>'
    body += _table(
        ['Mode or goal', 'Best picks', 'Why they win in v0.6.4', 'Main trade-off'],
        [
            ['<strong>First Normal &amp; Heroic clears</strong>', 'Paladin, Warrior', 'Built-in healing from Blessed Ground / Consecration and Bloodthirst forgives early boss hits.', 'Short melee reach until you stack Area passives.'],
            ['<strong>High Mythic (20–40+) pushing</strong>', 'Warlock, Paladin, Warrior', 'Exponential DoT stacking (Burning / Bleed refresh all stacks) plus high-scaling AoE evolutions.', 'Warlock needs early defense cards or Soulstone before Hellfire scales.'],
            ['<strong>Hardcore / Ironman (one life)</strong>', 'Paladin, Hunter, Priest', 'Paladin has Divine Shield + Ardent Defender + Lay on Hands; Hunter lets pets tank elites; Priest heals off Decay.', 'Slightly slower stage 1 clears than full-glass Warlock or Mage.'],
            ['<strong>2–4 Player Co-op</strong>', 'Warlock, Paladin, Druid', 'Large overlapping ground zones (Consecration, Rain of Fire, Hurricane) melt scaled party waves.', 'Remember the v0.6.4 co-op bug: let the host loot boss Glyph drops.'],
        ],
    )
    body += '<p>Need ready-to-copy spell loadouts for every class below? Jump to <a href="' + P + 'classes-and-builds/#builds">all 9 v0.6.4 class builds</a>.</p></section>'

    body += '<section id="s-tier"><h2>S-Tier classes</h2><ul>'
    body += '<li id="class-paladin"><strong>Paladin (Protection / Retribution):</strong> The most consistent all-rounder in v0.6.4. Consecration gained +67% damage and heals 0.25%–0.75% max HP/sec while standing on it, Retribution Aura hits consecrated foes for double, and Divine Shield / Ardent Defender / Lay on Hands provide unmatched Hardcore insurance. Avoid relying on Exorcism crit resets until the v0.6.4 bug is patched.</li>'
    body += '<li id="class-warlock"><strong>Warlock (Demonology / Destruction):</strong> Highest raw AoE ceiling in v0.6.4. Hellfire jumped +150% damage with 2 Burning stacks, Shadow Bolt scales with whichever of Decay or Burning is higher, and Voidwalker / Infernal pets gained +50% damage to body-block swarms.</li>'
    body += '<li id="class-warrior"><strong>Warrior (Fury / Arms):</strong> Dominant melee brawler for bosses and dense waves. Bloodthirst (+38%, +50% while Enraged), Execute (+43%), and Thunder Clap (+43%) combine with 4-stack Rend and Shield Block / Blood Shield to facetank late Mythic stages.</li>'
    body += '</ul></section>'

    body += '<section id="a-tier"><h2>A-Tier classes</h2><ul>'
    body += '<li id="class-hunter"><strong>Hunter (Survival / Beast Mastery):</strong> Safest ranged starter. Call Pet plus 17 specialized pet families hold enemy attention while Serpent Spread (+83% damage, 3 Poison) supercharges Explosive Trap (+5% explosion damage per Poison stack).</li>'
    body += '<li id="class-druid"><strong>Druid (Feral / Balance):</strong> Strong scaling once evolved. Thrash (+75%) and Swipe (+30%, plus +10% per Bleed stack up to +100%) shred elites, while Hurricane and doubled Tranquility damage stabilize mid-run crowds.</li>'
    body += '<li id="class-priest"><strong>Priest (Shadow / Holy):</strong> Reliable sustain through DoTs. Mind Flay (+40%) heals 0.2% max HP on targets with 10+ Decay, while Halo and Divine Hymn (+50%) clear surrounds smoothly in both solo and co-op.</li>'
    body += '</ul></section>'

    body += '<section id="b-tier"><h2>B-Tier classes</h2><ul>'
    body += '<li id="class-mage"><strong>Mage (Frost / Fire / Arcane):</strong> High elite and boss burst—Arcane Missiles deals +50% to elites/bosses and Frozen targets in Deep Freeze take +30% Frost damage—but lower baseline sustain and a v0.6.4 Arcane Blink terrain-clipping bug hold it below S/A in Hardcore.</li>'
    body += '<li id="class-shaman"><strong>Shaman (Enhancement / Elemental):</strong> Scales sharply once Haste, Windfury Weapon (+33%), Earth Shock (+50%), and Glyph of Windfury come online, but feels slower during opening waves without early Area and survivability.</li>'
    body += '<li id="class-rogue"><strong>Rogue (Assassination / Combat):</strong> Envenom (+40%) and Fan of Knives (+50%) paired with Mutilate cooldown reduction melt stacked Poison elites, yet Rogue relies heavily on Evasion windows and dodge luck in high Mythic.</li>'
    body += '</ul></section>'

    body += '<section id="patch-notes"><h2>v0.6.4 balance shifts that shaped this list</h2>'
    body += _table(
        ['Class', 'Direction', 'Key v0.6.4 changelog buff / note'],
        [
            ['Warlock', 'Rising (S)', 'Hellfire +150% damage + 2 Burning stacks; Voidwalker &amp; Infernal +50% damage.'],
            ['Paladin', 'Rising (S)', 'Consecration +67% damage + max HP/sec heal; Retribution Aura deals 2× on consecrated targets.'],
            ['Warrior', 'Rising (S)', 'Bloodthirst +38% (+50% Enraged), Execute +43%, Thunder Clap +43%, Rend 4 Bleed stacks.'],
            ['Hunter', 'Rising (A)', 'Serpent Spread +83% damage &amp; 3 Poison stacks; Explosive Trap scales +5% per Poison stack.'],
            ['Druid', 'Rising (A)', 'Thrash +75%, Swipe +30% (+10% per Bleed stack up to 100%), Tranquility 2× damage.'],
            ['Priest', 'Rising (A)', 'Mind Flay +40% with Decay sustain; Halo &amp; Divine Hymn +50% damage.'],
            ['Rogue / Shaman', 'Steady (B)', 'Envenom +40%, Fan of Knives +50%; Earth Shock +50%, Windfury +33%, Flame Shock +33%.'],
            ['Mage', 'Watchlist (B)', 'Strong Arcane/Frost damage, but avoid Arcane Blink near map edges due to the v0.6.4 void-clip bug.'],
        ],
    )
    body += '<p>Next steps: <a href="' + P + 'classes-and-builds/">Copy all 9 class builds</a> · <a href="' + P + 'talents-and-mastery/">Plan your 27 Inn Upgrades &amp; 650 Mastery nodes</a> · <a href="' + P + 'darkmoon-cards-and-glyphs/">Pick matching Darkmoon Cards &amp; Glyphs</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'tier-list/',
        'Hordes of Azeroth Tier List: Best Classes (v0.6.4)',
        'Hordes of Azeroth v0.6.4 class tier list ranking all 9 classes for Solo, Mythic, Hardcore and Co-op, backed by v0.6.4 buffs and spell scaling.',
        body,
        fmt='entry',
    )


def classes_and_builds(shell):
    d = _data()
    total_spells = sum(c['spell_count'] for c in d['classes'])
    total_trees = sum(len(c['trees']) for c in d['classes'])
    answer = (
        'Pick <strong>Paladin</strong> (Consecration + Retribution Aura) or <strong>Warrior</strong> '
        '(Bloodthirst + Bleed) for the safest Normal and Heroic clears, <strong>Warlock</strong> '
        '(Hellfire + Demonology pets) for peak AoE scaling, or <strong>Hunter</strong> (Call Pet + Serpent Spread) '
        f'for low-risk kiting. Below are all {len(d["classes"])} ready-to-run v0.6.4 builds, {total_trees} mastery trees, '
        f'and a searchable database of all {total_spells} spells.'
    )
    toc = [
        ('picks', 'Best class picks'),
        ('builds', 'All 9 class builds'),
        ('trees', '27 mastery trees'),
        ('spells', f'All {total_spells} spells'),
        ('pets', 'Class summons & pets'),
    ]
    body = _head('Hordes of Azeroth Classes, Builds & Spell Evolutions', answer, toc, 'Classes & Builds')

    body += '<section id="picks"><h2>Best class by goal (v0.6.4)</h2>'
    body += '<p>Want full S/A/B mode rankings and patch buff breakdowns? See the dedicated <a href="' + P + 'tier-list/">Hordes of Azeroth Tier List</a>.</p>'
    body += _table(
        ['Goal', 'Recommended class', 'Core synergy', 'Why it works in v0.6.4'],
        [
            ['Safest first clears', '<strong>Paladin</strong>', 'Consecration + Blessed Ground + Retribution Aura', 'v0.6.4 buffed Consecration damage by +67%, added 0.25%–0.75% max HP/sec healing while standing in it, and doubled Retribution Aura damage on consecrated enemies.'],
            ['Melee cleave &amp; boss burn', '<strong>Warrior</strong>', 'Bloodthirst + Rend / Deep Wounds + Execute', 'v0.6.4 raised Bloodthirst (+38%, +50% while Enraged), Execute (+43%), and Thunder Clap (+43%), while Rend now applies 4 Bleed stacks.'],
            ['Highest crowd AoE', '<strong>Warlock</strong>', 'Hellfire + Shadow Bolt + Voidwalker / Infernal', 'Hellfire gained +150% damage and 2 Burning stacks; Shadow Bolt scales with whichever of Decay or Burning is higher; Voidwalker and Infernal gained +50% damage.'],
            ['Safest ranged kiting', '<strong>Hunter</strong>', 'Call Pet + Serpent Spread + Explosive Trap', 'Pets hold aggro while Serpent Spread (+83% damage, 3 Poison) feeds Explosive Trap (+5% explosion damage per Poison stack).'],
            ['High-burst caster', '<strong>Mage</strong>', 'Arcane Missiles + Blizzard / Deep Freeze or Fireball', 'Arcane Missiles deals +50% to elites and bosses; Frozen targets in Deep Freeze take +30% Frost damage. Watch the Arcane Blink terrain bug in v0.6.4.'],
            ['DoT &amp; self-sustain', '<strong>Priest</strong>', 'Mind Flay + Shadow Word: Pain + Halo', 'Mind Flay (+40% damage) heals 0.2% max HP on enemies with 10+ Decay; Halo and Divine Hymn gained +50% damage.'],
            ['Chain AoE / melee proc', '<strong>Shaman</strong>', 'Flame Shock + Earth Shock + Windfury / Stormstrike', 'Earth Shock (+50%), Flame Shock (+33%), and Windfury Weapon (+33%) scale strongly with Haste and Glyph of Windfury.'],
            ['Poison burst &amp; mobility', '<strong>Rogue</strong>', 'Mutilate + Envenom + Fan of Knives', 'Envenom (+40%) and Fan of Knives (+50%) pair with Mutilate cutting 0.5 sec off Envenom cooldown on targets with 10+ Poison.'],
            ['Hybrid bleed / AoE', '<strong>Druid</strong>', 'Swipe + Thrash + Hurricane / Tranquility', 'Thrash (+75%) and Swipe (+30%, plus +10% per Bleed stack up to 100%) shred stacked elites; Tranquility deals double damage.'],
        ],
    )
    body += '</section>'

    body += '<section id="builds"><h2>All 9 ready-to-run v0.6.4 class builds</h2>'
    body += (
        '<p>Pair every build below with early movement speed and <strong>Second Dash</strong> so you can outrun boss '
        'telegraphs, then stack Haste, Crit, and Area. Match each setup with <a href="' + P + 'talents-and-mastery/">'
        'Inn Upgrades &amp; 650 Mastery nodes</a> and the <a href="' + P + 'darkmoon-cards-and-glyphs/">'
        'Darkmoon Cards &amp; Glyphs database</a>.</p>'
    )
    body += _table(
        ['Build', 'Class &amp; mastery focus', 'Core spells &amp; evolutions', 'Priority cards &amp; glyphs'],
        [
            ['<strong>Consecration Fortress</strong>', 'Paladin · Protection / Retribution', 'Consecration (Blessed Ground / Hallowed Ground), Retribution Aura, Crusader Strike, Judgement, Divine Storm', 'Lifegiving Gem, Force Reactive Disk, Glyph of Divine Shield, Glyph of Second Wind'],
            ['<strong>Enraged Bleed Cleave</strong>', 'Warrior · Fury / Arms', 'Bloodthirst (Blood Shield), Rend (Blood Aura), Deep Wounds, Mortal Strike, Execute, Thunder Clap', 'Darkmoon Card: Heroism, Major Healthstone, Glyph of Bloodlust, Glyph of Vengeance'],
            ['<strong>Hellfire Demon Wall</strong>', 'Warlock · Demonology / Destruction', 'Hellfire, Shadow Bolt, Rain of Fire, Corruption, Summon Voidwalker, Summon Infernal', 'Soulstone, Lifegiving Gem, Glyph of Soul Harvest, Glyph of Windfury'],
            ['<strong>Poison Trap Kiter</strong>', 'Hunter · Survival / Beast Mastery', 'Serpent Spread, Viper Trap, Explosive Trap, Aimed Shot, Volley, Call Pet', 'Swiftness Potion, Darkmoon Card: Blue Dragon, Glyph of Blinding Speed, Glyph of the Packrat'],
            ['<strong>Shatter Frost Burst</strong>', 'Mage · Frost / Arcane', 'Blizzard, Frost Nova, Cone of Cold, Frostbolt, Arcane Missiles (avoid Arcane Blink near edges in v0.6.4)', 'Darkmoon Card: Blue Dragon, Neltharion\'s Tear, Glyph of Windfury, Glyph of Divine Shield'],
            ['<strong>Decay Vampire Shadow</strong>', 'Priest · Shadow / Holy', 'Shadow Word: Pain, Mind Flay, Vampiric Embrace, Halo, Divine Hymn, Power Word: Shield', 'Lifegiving Gem, Soulstone, Glyph of Soul Harvest, Glyph of Second Wind'],
            ['<strong>Windfury Storm Cleave</strong>', 'Shaman · Enhancement / Elemental', 'Windfury Weapon, Stormstrike, Flame Shock, Earth Shock, Chain Lightning, Magma Totem', 'Darkmoon Card: Blue Dragon, Hand of Justice, Glyph of Windfury, Glyph of Bloodlust'],
            ['<strong>Venom Cascade Assassin</strong>', 'Rogue · Assassination / Combat', 'Mutilate (Toxic Blade), Deadly Poison, Fan of Knives, Envenom, Blade Flurry, Evasion', 'Swiftness Potion, Darkmoon Card: Heroism, Glyph of Blinding Speed, Glyph of Divine Shield'],
            ['<strong>Feral Bleed Hurricane</strong>', 'Druid · Feral / Balance', 'Swipe, Thrash, Rake / Rip, Hurricane, Tranquility, Barkskin', 'Lifegiving Gem, Major Healthstone, Glyph of Bloodlust, Glyph of Second Wind'],
        ],
    )
    body += '</section>'

    body += '<section id="trees"><h2>All 9 classes &amp; 27 mastery trees</h2>'
    body += (
        '<p>In v0.6.4, mastery, talents, presets, and Mythic bests are stored per character, and you can create up to '
        '50 characters including multiple copies of the same class. Browse every single node effect in our '
        '<a href="' + P + 'talents-and-mastery/#mastery">650-node Class Mastery database</a>.</p>'
    )
    tree_rows = []
    for c in d['classes']:
        slug = c['name'].lower()
        tree_rows.append([
            f'<a href="#spells" data-pick-class="{escape(slug)}" data-pick-target="spell-db"><strong>{escape(c["name"])}</strong></a>',
            escape(' · '.join(c['trees'])),
            f'{c["base_count"]} base / {c["evo_count"]} evolutions ({c["spell_count"]} total)',
        ])
    body += _table(['Class', 'Mastery trees', 'Spell pool (v0.6.4)'], tree_rows)
    body += '</section>'

    body += f'<section id="spells"><h2>Complete v0.6.4 spell &amp; evolution database ({total_spells} entries)</h2>'
    body += '<p>Data: v0.6.4 server localization export (checked ' + UPDATED_STR + '). Search by spell name, keyword (Bleed, Poison, Burning, Shield), or filter by class and tier:</p>'
    body += '<div class="class-jump" aria-label="Filter spells by class">'
    for c in d['classes']:
        slug = c['name'].lower()
        body += f'<a href="#spell-db" data-pick-class="{slug}" data-pick-target="spell-db">{escape(c["name"])} ({c["spell_count"]})</a>'
    body += '</div>'

    class_opts = '<option value="all">All 9 classes</option>' + ''.join(
        f'<option value="{c["name"].lower()}">{escape(c["name"])} ({c["spell_count"]})</option>' for c in d['classes']
    )
    body += (
        f'<div id="spell-db" data-filter-widget data-unit="spells" data-query-search="q">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="spell-q">Search spell or effect</label>'
        f'<input id="spell-q" type="search" data-filter-search placeholder="e.g. Consecration, Bleed, Shield, Freeze..."></div>'
        f'<div class="filter-field"><label for="spell-cls">Class</label>'
        f'<select id="spell-cls" data-filter-key="class" data-query-param="class">{class_opts}</select></div>'
        f'<div class="filter-field"><label for="spell-tier">Tier</label>'
        f'<select id="spell-tier" data-filter-key="tier" data-query-param="tier">'
        f'<option value="all">Base &amp; Evolution</option><option value="base">Base only</option><option value="evolution">Evolution only</option></select></div>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-meta" data-filter-count aria-live="polite">Showing {total_spells} of {total_spells} spells</p>'
    )
    spell_rows = []
    spell_attrs = []
    for c in d['classes']:
        cslug = c['name'].lower()
        for s in c['spells']:
            spell_rows.append([
                f'<strong>{escape(s["name"])}</strong>',
                escape(c['name']),
                escape(s['tier']),
                escape(s['desc']),
            ])
            spell_attrs.append({
                'id': f'spell-{s["id"]}',
                'data-row': '1',
                'data-slug': _slug(s['name']),
                'data-class': cslug,
                'data-tier': s['tier'].lower(),
            })
    body += _table(
        ['Spell', 'Class', 'Type', 'Effect (v0.6.4)'],
        spell_rows,
        row_attrs=spell_attrs,
        empty_msg='No spells match that filter. Click Reset to view all 315 spells.',
    )
    body += '</div></section>'

    summon_notes = {
        'Cat': ('Hunter', 'Default Call Pet companion; applies Bleed with Claw and cleaves in front with Swipe.'),
        'Water Elemental': ('Mage', 'Casts Frostbolts that apply Chill, plus a small Frost Nova every 5 sec applying 2 Chill within 6 yards.'),
        'Fire Elemental': ('Mage', 'Casts Fireballs that leave enemies burning, plus a 5-yard aura every 2 sec applying 1 Burning.'),
        'Arcane Elemental': ('Mage', 'Casts Arcane Bolts and triggers a 6-yard Arcane Explosion every 3 sec.'),
        'Hydra': ('Hunter', 'Hunter pet family from the Beast Mastery / Call Pet companion roster.'),
        'Spirit Wolf': ('Hunter', 'Pack Leader spirit wolf that bites enemies, applies Hunter\'s Mark and howls every 15 sec to double pet damage.'),
        'Searing Totem': ('Shaman', 'Shaman Fire totem that fires single-target bolts at nearby enemies.'),
        'Magma Totem': ('Shaman', 'Shaman Fire totem that pulses AoE Fire damage around itself.'),
        'Healing Stream Totem': ('Shaman', 'Shaman Water totem that periodically restores player health nearby.'),
        'Elemental Spirit': ('Shaman', 'Shaman elemental summon tied to Shaman spell evolutions.'),
        'Shadowfiend': ('Priest', 'Priest Shadow companion that attacks nearby foes.'),
        'Imp': ('Warlock', 'Warlock ranged Demonology minion casting Firebolts.'),
        'Voidwalker': ('Warlock', 'Warlock frontline Demonology minion (+50% damage in v0.6.4) that absorbs aggro in packs.'),
        'Succubus': ('Warlock', 'Warlock melee Demonology minion attacking nearby targets.'),
        'Felhunter': ('Warlock', 'Warlock Demonology minion supporting Shadow / DoT builds.'),
        'Treant': ('Druid', 'Druid Force of Nature melee companion spawned to attack nearby enemies.'),
        'Ancient of War': ('Druid', 'Druid frontline tree summon providing heavy cleave presence.'),
    }
    body += f'<section id="pets"><h2>Class summons, pets &amp; totems ({len(d["pet_families"])} families)</h2>'
    body += '<p>All 17 companion, elemental, demon, and totem families registered in the v0.6.4 server roster:</p>'
    pet_rows = []
    for pf in d['pet_families']:
        cls_name, fallback = summon_notes.get(pf['name'], ('Multi-class', 'Companion summon from the v0.6.4 roster.'))
        desc_text = pf['desc'].strip() or fallback
        pet_rows.append([f'<strong>{escape(pf["name"])}</strong>', escape(cls_name), escape(desc_text)])
    body += _table(['Summon / family', 'Class', 'Role &amp; effect'], pet_rows)
    body += (
        '<p>Next steps: <a href="' + P + 'tier-list/">Compare classes on the v0.6.4 Tier List</a> · '
        '<a href="' + P + 'talents-and-mastery/">Explore all 650 Mastery nodes &amp; Inn Upgrades</a> · '
        '<a href="' + P + 'darkmoon-cards-and-glyphs/">Check Darkmoon Cards &amp; Glyphs</a>.</p></section>'
    )

    body += '</article></div>'
    return shell(
        P + 'classes-and-builds/',
        'Hordes of Azeroth Classes, Best Builds & All 315 Spells (v0.6.4)',
        'Best Hordes of Azeroth classes and builds for v0.6.4, plus all 9 classes, 27 mastery trees, 315 spells and evolutions, and 17 Hunter pet families.',
        body,
        fmt='entry',
        extra_js=[FILTER_JS],
    )


def darkmoon_cards_and_glyphs(shell):
    d = _data()
    n_cards = len(d['cards'])
    n_glyphs = len(d['glyphs'])
    n_passives = len(d['passives'])
    n_keywords = len(d['keywords'])
    n_drawbacks = sum(1 for g in d['glyphs'] if g.get('drawback'))
    n_starters = sum(1 for g in d['glyphs'] if g.get('starter'))
    answer = (
        f'Hordes of Azeroth v0.6.4 includes <strong>{n_cards} run cards &amp; Darkmoon Cards</strong>, '
        f'<strong>{n_glyphs} boss Glyphs</strong> ({n_starters} eligible as starter Glyphs, {n_drawbacks} with drawbacks), '
        f'<strong>{n_passives} passive upgrades</strong>, and <strong>{n_keywords} combat keywords</strong>. '
        'Prioritize <strong>Glyph of Windfury</strong> (30% double cast), <strong>Glyph of Divine Shield</strong> '
        '(fatal-damage save), and <strong>Darkmoon Card: Blue Dragon</strong> (30% Haste, Unique limit 1).'
    )
    toc = [
        ('priority', 'Rules & picks'),
        ('cards', f'All {n_cards} cards'),
        ('glyphs', f'All {n_glyphs} glyphs'),
        ('passives', f'All {n_passives} passives'),
        ('keywords', f'All {n_keywords} keywords'),
    ]
    body = _head('Hordes of Azeroth Darkmoon Cards, Glyphs & Passives Database', answer, toc, 'Database')

    body += '<section id="priority"><h2>How cards, glyphs, bans &amp; rerolls work in v0.6.4</h2><ul>'
    body += '<li><strong>Darkmoon Tickets &amp; Sayge:</strong> Darkmoon Tickets fly to you automatically inside Pickup Range. At Sayge in the Inn, unlock <strong>Rewritten Fate</strong> (2 ranks: 20 → 60 Tickets) to gain +1 Glyph reroll per run (press <code>R</code> on the Glyph choice screen). See all ticket costs on <a href="' + P + 'talents-and-mastery/#talents">Talents &amp; Mastery</a>.</li>'
    body += '<li><strong>Banning unwanted drops:</strong> Unlock <strong>Stacked Deck</strong> (up to 5 card bans) and <strong>Sealed Glyphs</strong> (up to 3 glyph bans) in the Spellbook / Deck tab so low-value cards or punishing drawback Glyphs stop diluting your chests.</li>'
    body += '<li><strong>Unique &amp; copy caps:</strong> Most chest cards stack freely (with diminishing weights), while 6 high-impact cards (including <strong>Soulstone</strong> and <strong>Darkmoon Card: Blue Dragon</strong>) are capped at <strong>Unique (1)</strong>.</li>'
    body += '<li><strong>Co-op Glyph drop note:</strong> Bosses drop Glyphs on the ground to pick up. In v0.6.4 co-op, a known bug prevents guest players from interacting with boss Glyph drops, so let the host pick them up until patched.</li>'
    body += '</ul></section>'

    body += f'<section id="cards"><h2>All {n_cards} Run Cards &amp; Darkmoon Cards</h2>'
    body += '<p>Data: v0.6.4 server SQL + localization export (checked ' + UPDATED_STR + '). Filter by rarity, drop source, or search by effect:</p>'
    body += (
        f'<div id="cards-db" data-filter-widget data-unit="cards" data-query-search="cq">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="card-q">Search card or stat</label>'
        f'<input id="card-q" type="search" data-filter-search placeholder="e.g. Haste, Shield, Soulstone, heal..."></div>'
        f'<div class="filter-field"><label for="card-rar">Rarity</label>'
        f'<select id="card-rar" data-filter-key="rarity" data-query-param="rarity">'
        f'<option value="all">All rarities</option><option value="common">Common</option><option value="uncommon">Uncommon</option>'
        f'<option value="rare">Rare</option><option value="epic">Epic</option><option value="legendary">Legendary</option></select></div>'
        f'<div class="filter-field"><label for="card-src">Source</label>'
        f'<select id="card-src" data-filter-key="source" data-query-param="source">'
        f'<option value="all">All sources</option><option value="run chest">Run Chest</option><option value="gear / special">Gear / Special</option></select></div>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-meta" data-filter-count aria-live="polite">Showing {n_cards} of {n_cards} cards</p>'
    )
    card_rows, card_attrs = [], []
    for c in d['cards']:
        rar = c.get('rarity', 'Common')
        src = c.get('source', 'Run Chest')
        lim = c.get('limit', 'Unlimited')
        card_rows.append([
            f'<strong>{escape(c["name"])}</strong>',
            _rarity_badge(rar),
            escape(src),
            escape(lim),
            escape(c['desc']),
        ])
        card_attrs.append({
            'id': f'card-{c["id"]}',
            'data-row': '1',
            'data-slug': _slug(c['name']),
            'data-rarity': rar.lower(),
            'data-source': src.lower(),
        })
    body += _table(
        ['Card', 'Rarity', 'Source', 'Stack limit', 'Effect'],
        card_rows,
        row_attrs=card_attrs,
        empty_msg='No cards match that filter. Click Reset to view all 46 cards.',
    )
    body += '</div></section>'

    body += f'<section id="glyphs"><h2>All {n_glyphs} Glyphs (with Starter &amp; Drawback tags)</h2>'
    body += '<p>Starter-tagged Glyphs can be offered at run start once you buy the <strong>Foresight</strong> upgrade (40g in Provisions). Watch for the 5 Glyphs with red drawbacks before picking them in Hardcore.</p>'
    body += (
        f'<div id="glyphs-db" data-filter-widget data-unit="glyphs" data-query-search="gq">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="glyph-q">Search glyph or effect</label>'
        f'<input id="glyph-q" type="search" data-filter-search placeholder="e.g. Windfury, Divine, fatal, meteor..."></div>'
        f'<div class="filter-field"><label for="glyph-rar">Rarity</label>'
        f'<select id="glyph-rar" data-filter-key="rarity" data-query-param="grarity">'
        f'<option value="all">All rarities</option><option value="common">Common</option><option value="uncommon">Uncommon</option>'
        f'<option value="rare">Rare</option><option value="epic">Epic</option><option value="legendary">Legendary</option></select></div>'
        f'<div class="filter-field"><label for="glyph-pool">Pool</label>'
        f'<select id="glyph-pool" data-filter-key="pool" data-query-param="pool">'
        f'<option value="all">All Glyphs</option><option value="starter">Starter-eligible</option><option value="boss only">Boss / Mini-boss only</option></select></div>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-meta" data-filter-count aria-live="polite">Showing {n_glyphs} of {n_glyphs} glyphs</p>'
    )
    glyph_rows, glyph_attrs = [], []
    for g in d['glyphs']:
        rar = g.get('rarity', 'Common')
        pool = 'Starter' if g.get('starter') else 'Boss only'
        db = g.get('drawback') or 'None'
        glyph_rows.append([
            f'<strong>{escape(g["name"])}</strong>',
            _rarity_badge(rar),
            escape(pool),
            escape(g['desc']),
            escape(db),
        ])
        glyph_attrs.append({
            'id': f'glyph-{g["id"]}',
            'data-row': '1',
            'data-slug': _slug(g['name']),
            'data-rarity': rar.lower(),
            'data-pool': pool.lower(),
        })
    body += _table(
        ['Glyph', 'Rarity', 'Pool', 'Effect', 'Drawback'],
        glyph_rows,
        row_attrs=glyph_attrs,
        empty_msg='No glyphs match that filter. Click Reset to view all 32 glyphs.',
    )
    body += '</div></section>'

    body += f'<section id="passives"><h2>All {n_passives} In-Run Passives</h2>'
    pass_rows = [[f'<strong>{escape(p["name"])}</strong>', escape(p['desc'])] for p in d['passives']]
    body += _table(['Passive', 'Effect'], pass_rows)
    body += '</section>'

    body += f'<section id="keywords"><h2>All {n_keywords} Combat Keywords (DoTs &amp; Debuffs)</h2>'
    body += '<p>Burning, Bleed, Poison, Decay, and Moonfire all refresh every existing stack to full duration whenever a new stack is applied—making fast-ticking multi-hit builds scale exponentially on bosses.</p>'
    kw_rows = [[f'<strong>{escape(k["name"])}</strong>', escape(k['desc'])] for k in d['keywords']]
    body += _table(['Keyword', 'Rule'], kw_rows)
    body += (
        '<p>Next steps: <a href="' + P + 'classes-and-builds/">Match cards &amp; glyphs to all 9 class builds</a> · '
        '<a href="' + P + 'talents-and-mastery/">Unlock Foresight, Rewritten Fate &amp; extra slots</a> · '
        '<a href="' + P + 'co-op-and-hardcore/">Read Hardcore &amp; Co-op rules</a>.</p></section>'
    )

    body += '</article></div>'
    return shell(
        P + 'darkmoon-cards-and-glyphs/',
        'Hordes of Azeroth Darkmoon Cards, Glyphs & Keywords List (v0.6.4)',
        'Complete v0.6.4 database of all 46 Darkmoon Cards and run cards, 32 Glyphs, 18 in-run passives, and 15 combat keywords in Hordes of Azeroth.',
        body,
        fmt='entry',
        extra_js=[FILTER_JS],
    )


def talents_and_mastery(shell):
    d = _data()
    upgrades = d['upgrades']
    talents = d['talents']
    mastery = d['mastery_nodes']
    dark_fortunes = [t for t in talents if t['tree'] == 'Dark Fortune']
    df_total = sum(t['gold_bonus'] for t in dark_fortunes)

    answer = (
        f'Spend early gold on <strong>Fleet Foot</strong>, <strong>Dash Cooldown → Second Dash</strong> (8g), and '
        f'<strong>Luck → Clarity</strong> (15g), and spend Darkmoon Tickets at Sayge on <strong>Spell Slot</strong> '
        f'(25 quests / Mythic 5) and <strong>Passive Slot</strong> (15 &amp; 35 quests / Mythic 10). '
        f'This v0.6.4 database covers all <strong>{len(upgrades)} Inn Upgrades</strong>, '
        f'<strong>{len(talents)} Sayge Talents &amp; Ban Slots</strong>, and <strong>{len(mastery)} Class Mastery nodes</strong>.'
    )
    toc = [
        ('priority', 'Best unlock order'),
        ('upgrades', f'{len(upgrades)} Inn Upgrades'),
        ('talents', f'{len(talents)} Sayge Talents'),
        ('dark-fortunes', f'Dark Fortunes (+{df_total}% Gold)'),
        ('mastery', f'{len(mastery)} Mastery Nodes'),
    ]
    body = _head('Hordes of Azeroth Upgrades, Sayge Talents & 650 Mastery Nodes', answer, toc, 'Progression Database')

    body += '<section id="priority"><h2>Recommended progression order (Gold &amp; Darkmoon Tickets)</h2>'
    body += _table(
        ['Stage', 'Upgrade Vendor (Gold)', 'Sayge / Deck (Darkmoon Tickets)', 'Why buy it first'],
        [
            ['<strong>Opening runs (Normal 1–4)</strong>', 'Fleet Foot, Pickup Range, Greed, Dash Cooldown (Rank 3)', 'Pocket Change, Second Thoughts (Reroll), Mystic Insight', 'Speed + Pickup Range speeds up early XP and lets you dodge boss rings cleanly.'],
            ['<strong>Entering Heroic</strong>', 'Second Dash (8g), Luck Rank 3 → Clarity (15g), Card Shark (10g)', 'Passive Slot Rank 1 (15 quests), Spell Slot Rank 1 (25 quests), Banishment', 'Extra level-up choices and Spell/Passive slots multiply every class build immediately.'],
            ['<strong>Mythic climb (M1–M15)</strong>', 'Training stat trees (Might/Swiftness/Fortitude), Foresight (40g), Pack Mule (250g @ M15)', 'Second Chance (revive), Second Sight, Premonition, Spell Slot R2 (@ M5), Passive Slot R3 (@ M10)', 'Foresight adds a starter Glyph; Second Sight lets you force exact spell evolutions every run.'],
            ['<strong>Gold farming</strong>', 'Greed Rank 5, Scrapper Rank 5, Haggle Rank 5', 'Toggle Dark Fortunes (+15% to +25% each, up to +' + str(df_total) + '% total) + Fortune Favor', 'Stacking 2–4 manageable Dark Fortunes pays off Training ranks and Pack Mule far faster.'],
        ],
    )
    body += '</section>'

    body += f'<section id="upgrades"><h2>All {len(upgrades)} Inn Upgrades (5 Gold Trees)</h2>'
    body += '<p>Data: v0.6.4 server SQL export (checked ' + UPDATED_STR + '). Costs scale per rank using <code>cost × growth^owned_ranks</code>; Pack Mule requires both Hearthstone Lore Rank 5 and a Mythic 15 clear.</p>'
    upg_trees = sorted({u['tree'] for u in upgrades})
    ut_opts = '<option value="all">All 5 gold trees</option>' + ''.join(
        f'<option value="{t.lower()}">{escape(t)}</option>' for t in upg_trees
    )
    body += (
        f'<div id="upgrades-db" data-filter-widget data-unit="upgrades" data-query-search="uq">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="upg-q">Search upgrade</label>'
        f'<input id="upg-q" type="search" data-filter-search placeholder="e.g. Dash, Luck, Vault, Haste, Clarity..."></div>'
        f'<div class="filter-field"><label for="upg-tree">Shop tree</label>'
        f'<select id="upg-tree" data-filter-key="tree" data-query-param="utree">{ut_opts}</select></div>'
        f'<div class="filter-field"><label for="upg-sort">Sort</label>'
        f'<select id="upg-sort" data-filter-sort><option value="default">Default order</option><option value="name-asc">Name A–Z</option><option value="rank-desc">Max rank</option></select></div>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-meta" data-filter-count aria-live="polite">Showing {len(upgrades)} of {len(upgrades)} upgrades</p>'
    )
    upg_rows, upg_attrs = [], []
    for u in upgrades:
        upg_rows.append([
            f'<strong>{escape(u["name"])}</strong>',
            escape(u['tree']),
            str(u['max_rank']),
            escape(u['cost']),
            escape(u['unlock']),
            escape(u['desc']),
        ])
        upg_attrs.append({
            'id': f'upgrade-{u["id"]}',
            'data-row': '1',
            'data-slug': _slug(u['name']),
            'data-tree': u['tree'].lower(),
            'data-sort-name': u['name'],
            'data-sort-rank': u['max_rank'],
        })
    body += _table(
        ['Upgrade', 'Tree', 'Max rank', 'Gold cost (R1 → Max)', 'Prerequisite', 'Effect per rank'],
        upg_rows,
        row_attrs=upg_attrs,
        empty_msg='No upgrades match that filter. Click Reset to view all 27 upgrades.',
    )
    body += '</div></section>'

    body += f'<section id="talents"><h2>All {len(talents)} Sayge Talents &amp; Spellbook Ban Slots (Darkmoon Tickets)</h2>'
    body += '<p>Spend Darkmoon Tickets at <strong>Sayge &lt;Darkmoon Faire&gt;</strong> (Fortune, Dark Fortune, and Darkmoon Favors trees) or inside the Spellbook / Deck tab (Stacked Deck and Sealed Glyphs). Need extra Tickets fast? Clear the two Westfall <a href="' + P + 'hidden-bosses-and-secrets/">hidden bosses (Hogger &amp; Old Murk-Eye)</a> for 5 Tickets each.</p>'
    tal_trees = ['Fortune', 'Dark Fortune', 'Darkmoon Favors', 'Spellbook / Deck (Ban Slots)']
    tt_opts = '<option value="all">All Ticket groups</option>' + ''.join(
        f'<option value="{t.lower()}">{escape(t)}</option>' for t in tal_trees
    )
    body += (
        f'<div id="talents-db" data-filter-widget data-unit="talents" data-query-search="tq">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="tal-q">Search talent</label>'
        f'<input id="tal-q" type="search" data-filter-search placeholder="e.g. Slot, Ban, Revive, Evolution, Tabard..."></div>'
        f'<div class="filter-field"><label for="tal-tree">Category</label>'
        f'<select id="tal-tree" data-filter-key="tree" data-query-param="ttree">{tt_opts}</select></div>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-meta" data-filter-count aria-live="polite">Showing {len(talents)} of {len(talents)} talents</p>'
    )
    tal_rows, tal_attrs = [], []
    for t in talents:
        tal_rows.append([
            f'<strong>{escape(t["name"])}</strong>',
            escape(t['tree']),
            str(t['max_rank']),
            escape(t['cost']),
            escape(t['unlock']),
            escape(t['desc']),
        ])
        tal_attrs.append({
            'id': f'talent-{t["id"]}',
            'data-row': '1',
            'data-slug': _slug(t['name']),
            'data-tree': t['tree'].lower(),
        })
    body += _table(
        ['Talent', 'Tree / location', 'Max rank', 'Ticket cost', 'Unlock gate', 'Effect'],
        tal_rows,
        row_attrs=tal_attrs,
        empty_msg='No talents match that filter. Click Reset to view all 24 talents.',
    )
    body += '</div></section>'

    body += f'<section id="dark-fortunes"><h2>Dark Fortunes modifier table (up to +{df_total}% Gold)</h2>'
    body += '<p>Once unlocked at Sayge, Dark Fortunes can be toggled on before starting a run to raise difficulty in exchange for stacking gold multipliers. Clearing a stage with at least 2 active also completes the Dark Fortunes quest.</p>'
    df_rows = [
        [f'<strong>{escape(t["name"])}</strong>', escape(t['cost']), f'+{t["gold_bonus"]}% Gold', escape(t['desc'])]
        for t in dark_fortunes
    ]
    body += _table(['Dark Fortune', 'Unlock cost', 'Gold bonus', 'Difficulty modifier'], df_rows)
    body += '</section>'

    body += f'<section id="mastery"><h2>All {len(mastery)} Class Mastery Nodes (9 Classes · 27 Trees)</h2>'
    body += '<p>Mastery XP is earned per character (+50% on Heroic, +100% on Mythic) and spent inside your class\'s 3 specialization trees. Filter by class, specialization tree, or search any spell or keyword below:</p>'
    class_names = [c['name'] for c in d['classes']]
    m_class_opts = '<option value="all">All 9 classes</option>' + ''.join(
        f'<option value="{cn.lower()}">{escape(cn)}</option>' for cn in class_names
    )
    seen_tree_pairs = []
    for c in d['classes']:
        for tr in c['trees']:
            seen_tree_pairs.append((c['name'], tr))
    m_tree_opts = '<option value="all">All 27 trees</option>' + ''.join(
        f'<option value="{tr.lower()}" data-owner="{cn.lower()}">{escape(cn)} · {escape(tr)}</option>'
        for cn, tr in seen_tree_pairs
    )
    body += (
        f'<div id="mastery-db" data-filter-widget data-unit="mastery nodes" data-query-search="mq">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="mas-q">Search mastery node</label>'
        f'<input id="mas-q" type="search" data-filter-search placeholder="e.g. Bleed, Consecration, Hellfire, Dodge..."></div>'
        f'<div class="filter-field"><label for="mas-cls">Class</label>'
        f'<select id="mas-cls" data-filter-key="class" data-query-param="class">{m_class_opts}</select></div>'
        f'<div class="filter-field"><label for="mas-tree">Mastery tree</label>'
        f'<select id="mas-tree" data-filter-key="tree" data-query-param="tree">{m_tree_opts}</select></div>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-meta" data-filter-count aria-live="polite">Showing {len(mastery)} of {len(mastery)} mastery nodes</p>'
    )
    m_rows, m_attrs = [], []
    for m in mastery:
        m_rows.append([
            f'<strong>{escape(m["name"])}</strong>',
            escape(m['class']),
            escape(m['tree']),
            escape(m['desc']),
        ])
        m_attrs.append({
            'id': f'mastery-{m["id"]}',
            'data-row': '1',
            'data-slug': _slug(m['name']),
            'data-class': m['class'].lower(),
            'data-tree': m['tree'].lower(),
        })
    body += _table(
        ['Mastery node', 'Class', 'Tree', 'Effect (v0.6.4)'],
        m_rows,
        row_attrs=m_attrs,
        empty_msg='No mastery nodes match that filter. Click Reset to view all 650 nodes.',
    )
    body += '</div>'
    body += (
        '<p>Next steps: <a href="' + P + 'tier-list/">See which class scales best on the Tier List</a> · '
        '<a href="' + P + 'classes-and-builds/">Copy all 9 class builds</a> · '
        '<a href="' + P + 'zones-and-transmog/">Check Heroic &amp; Mythic unlock rules</a>.</p></section>'
    )

    body += '</article></div>'
    return shell(
        P + 'talents-and-mastery/',
        'Hordes of Azeroth Talents, Upgrades & Mastery (v0.6.4)',
        'Complete v0.6.4 database of all 27 Inn Gold upgrades, 24 Sayge Darkmoon Ticket talents, 7 Dark Fortunes (+140% Gold), and 650 Class Mastery nodes.',
        body,
        fmt='database',
        extra_js=[FILTER_JS],
    )


def hidden_bosses_and_secrets(shell):
    d = _data()
    hb = d['hidden_bosses']
    answer = (
        'Hordes of Azeroth v0.6.4 features <strong>2 hidden boss encounters</strong>, both exclusive to '
        '<strong>Westfall</strong> with a <strong>15% spawn chance per run</strong>: click the <strong>Suspicious Bush</strong> '
        'to summon <strong>Hogger</strong>, or walk near the <strong>Campfire</strong> to trigger <strong>Old Murk-Eye</strong>. '
        'Each drops a <strong>4-choice reward chest</strong> and completes a quest paying <strong>5 Darkmoon Tickets</strong>.'
    )
    toc = [
        ('summary', 'Quick trigger table'),
        ('hogger', 'Find Hogger'),
        ('murk-eye', 'Find Old Murk-Eye'),
        ('farming', 'Fast farming route'),
        ('inn-secrets', 'Inn & cosmetic unlocks'),
    ]
    body = _head('Hordes of Azeroth Hidden Bosses: Hogger & Old Murk-Eye', answer, toc, 'Secrets & Bosses')

    body += '<section id="summary"><h2>All hidden bosses in v0.6.4</h2>'
    sum_rows = [
        [
            f'<strong>{escape(h["name"])}</strong>',
            escape(h['zone']),
            f'{h["chance_pct"]}% per run',
            escape(h['trigger']),
            escape(h['adds']),
            f'{h["chest_choices"]}-choice chest + <em>{escape(h["quest"])}</em> ({escape(h["quest_reward"])})',
        ]
        for h in hb
    ]
    body += _table(['Hidden boss', 'Zone', 'Spawn chance', 'Trigger', 'Backup adds', 'Rewards'], sum_rows)
    body += '</section>'

    body += '<section id="hogger"><h2>How to find and defeat Hogger</h2><ol>'
    body += '<li><strong>Queue into Westfall:</strong> Hogger only rolls on the <strong>Westfall</strong> map (map ID 1) with a <strong>15% chance</strong> per run—any difficulty tier that runs Westfall works.</li>'
    body += '<li><strong>Sweep for the Suspicious Bush:</strong> While leveling up in the open plains, look for an oversized interactive <strong>Suspicious Bush</strong> object on the ground. Unlike Old Murk-Eye, walking past it does not trigger the fight.</li>'
    body += '<li><strong>Click the bush when ready:</strong> Clicking the Suspicious Bush displays <em>"Something big was hiding in that bush... it\'s Hogger!"</em> and spawns <strong>Hogger (1.3× scale)</strong> plus <strong>4 gnoll adds</strong>.</li>'
    body += '<li><strong>Collect your reward:</strong> Defeating Hogger drops a <strong>4-choice bonus chest</strong> in the run and completes the account quest <strong>Hogger!</strong> for <strong>5 Darkmoon Tickets</strong>.</li>'
    body += '</ol></section>'

    body += '<section id="murk-eye"><h2>How to find and defeat Old Murk-Eye</h2><ol>'
    body += '<li><strong>Run Westfall again:</strong> Old Murk-Eye also rolls exclusively in <strong>Westfall</strong> with an independent <strong>15% spawn chance</strong> per run.</li>'
    body += '<li><strong>Watch for the Campfire:</strong> Scan the map perimeter and open ground for a <strong>Campfire</strong> prop. Because Old Murk-Eye uses a proximity trigger, simply approaching the campfire starts the ambush immediately.</li>'
    body += '<li><strong>Clear the murloc ambush:</strong> Approaching triggers <em>"A murloc camp! Old Murk-Eye and his band charge out of the surf!"</em> and spawns <strong>Old Murk-Eye (1.5× scale)</strong> alongside <strong>6 murloc adds</strong>.</li>'
    body += '<li><strong>Claim the quest Tickets:</strong> Killing Old Murk-Eye awards a <strong>4-choice chest</strong> and completes <strong>King of the Murlocs</strong> for <strong>5 Darkmoon Tickets</strong>.</li>'
    body += '</ol></section>'

    body += '<section id="farming"><h2>Fastest way to hunt both Westfall hidden bosses</h2><ul>'
    body += '<li><strong>Pick a fast mobility class:</strong> Run Normal Westfall with a movement-speed upgraded <strong>Hunter</strong>, <strong>Paladin</strong>, or <strong>Rogue</strong> plus <strong>Second Dash</strong> so you can sweep the arena quickly in the first 2 minutes.</li>'
    body += '<li><strong>Clear both quests early:</strong> The 10 combined Darkmoon Tickets from <em>Hogger!</em> and <em>King of the Murlocs</em> nearly pay for your first <strong>Passive Slot</strong> (12 Tickets) or <strong>Second Thoughts</strong> reroll rank (8 Tickets) at <a href="' + P + 'talents-and-mastery/#talents">Sayge</a>.</li>'
    body += '<li><strong>Wait until you have AoE before clicking the bush:</strong> Because Hogger is click-triggered, you can note the Suspicious Bush location and wait 60 seconds to pick up your first AoE evolution before activating him—especially helpful in <a href="' + P + 'co-op-and-hardcore/#hardcore">Hardcore Mode</a>.</li>'
    body += '</ul></section>'

    body += '<section id="inn-secrets"><h2>Other Inn unlocks &amp; easy-to-miss collectibles</h2><ul>'
    body += '<li><strong>Hidden helm, cloak &amp; shoulder transmogs:</strong> At <strong>Esmeralda Glimmerstitch</strong> in the Inn, every character can select the <em>Hidden</em> appearance slot for helm, shoulders, or cloak without losing gear stats.</li>'
    body += '<li><strong>All 7 collectible Tabards:</strong> Buy the base <strong>Blank Tabard</strong> from Durgan Ironbelly first so you can apply the Darkmoon, Stormwind, Flame, Frost, Scarlet Crusade, Argent Dawn, and Arathor looks—see the exact drop table on <a href="' + P + 'zones-and-transmog/#transmog">Zones &amp; Transmog</a>.</li>'
    body += '<li><strong>Quick boss summons for quests:</strong> On alts or speed quests (such as killing a stage boss before 5:00), interact with the <strong>Summoning Stone</strong> on the final stage to call the boss immediately.</li>'
    body += '</ul>'
    body += '<p>Next steps: <a href="' + P + 'zones-and-transmog/">See all 32 zones &amp; 7 Tabards</a> · <a href="' + P + 'talents-and-mastery/">Spend your Darkmoon Tickets at Sayge</a> · <a href="' + P + 'tier-list/">Pick a fast class from the Tier List</a>.</p></section>'

    body += '</article></div>'
    return shell(
        P + 'hidden-bosses-and-secrets/',
        'Hordes of Azeroth Hogger & Old Murk-Eye Guide (v0.6.4)',
        'Find Hogger (Suspicious Bush) and Old Murk-Eye (Campfire) in Westfall: 15% spawn rate, adds, 4-choice chest and 5 Darkmoon Ticket quests.',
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
    body = _head('Addons, HD Model Packs & Save Sync', answer, toc, 'Addons & Setup', updated='4 Dec 2026')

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
    body += '<p>HD packs are officially unsupported for bug reports, and packs built for heavily modified private-server clients may not render. Keep a backup of your clean <code>Data</code> folder before adding MPQ files.</p></section>'

    body += '<section id="controller"><h2>Controller support &amp; Dash keybinding</h2><ul>'
    body += '<li><strong>Automatic switching:</strong> Plug in an Xbox, PlayStation, or Steam Deck controller. Button prompts switch dynamically between controller and mouse/keyboard based on whichever input you used last.</li>'
    body += '<li><strong>Dash rebind:</strong> Dash gives brief invulnerability to dodge boss cones and rings. Rebind it under <strong>Key Bindings</strong>, and upgrade its range, cooldown, and <strong>Second Dash</strong> charge at the Inn.</li>'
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
    body = _head('Co-op, Hardcore Mode & Leaderboards', answer, toc, 'Modes & Co-op', updated='4 Dec 2026')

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
    body += '<p>Next steps: <a href="' + P + 'tier-list/">Pick a safe Hardcore or Co-op class</a> · <a href="' + P + 'zones-and-transmog/">Check Mythic unlocks &amp; raids</a>.</p></section>'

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
        'Clear <strong>Normal 4</strong> for Heroic and <strong>Heroic 5</strong> for uncapped <strong>Mythic</strong> '
        '(alts inherit up to Best − 10; Mythic 5, 10 and 15 unlock extra Spell, Passive and Vault slots). '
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
        ['Mode / Tier', 'Stages', 'Unlock &amp; scaling rules (v0.6.4)'],
        [
            ['<strong>Normal (1–4)</strong>', '1 stage', 'Wide-open starter zones. Clear <strong>Normal 4</strong> to unlock Heroic. Westfall also rolls <a href="' + P + 'hidden-bosses-and-secrets/">Hogger &amp; Old Murk-Eye</a> (15% each).'],
            ['<strong>Heroic (1–5)</strong>', '2 stages', 'Rougher zones, tougher bosses, +50% Mastery XP and more Darkmoon Tickets. Clear <strong>Heroic 5</strong> to open Mythic and earn Stormwind Tabard.'],
            ['<strong>Mythic (1+)</strong>', '3 stages + Endless', 'Uncapped scaling (+100% Mastery XP). Key progression gates: <strong>Mythic 5</strong> unlocks Spell Slot Rank 2, <strong>Mythic 10</strong> unlocks Passive Slot Rank 3, <strong>Mythic 15</strong> unlocks Pack Mule Vault slot (<a href="' + P + 'talents-and-mastery/">see all costs</a>).'],
            ['<strong>Alt Catch-Up</strong>', 'Up to Best − 10', 'Alts unlock Mythic levels up to 10 below your account\'s best clear (talent points included) and get a Summoning Stone on the final stage to spawn the boss. Ironman characters track progress separately.'],
            ['<strong>Challenge Raids</strong>', 'Raid maps', '<strong>Molten Core</strong>, <strong>Zul\'Gurub</strong>, and <strong>Ruins of Ahn\'Qiraj</strong> drop their own classic raid epic transmog looks.'],
        ],
    )
    body += '</section>'

    body += '<section id="vault"><h2>Durgan Ironbelly, Extraction Vault &amp; Hearthstone</h2><ul>'
    body += '<li><strong>Durgan Ironbelly (Inn):</strong> Sells and upgrades gear that scales up to match your best cleared level, plus sells the <strong>Blank Tabard</strong> under Accessories.</li>'
    body += '<li><strong>Extraction Vault:</strong> Brings found run gear home to your mailbox (expand with the <strong>Pack Mule</strong> upgrade in Expedition after Mythic 15). Vault compare shows your saved piece\'s item level alongside what you currently have equipped.</li>'
    body += '<li><strong>Hearthstone drop:</strong> Finding a Hearthstone mid-run lets you send one item directly to your mailbox—stand inside the ring until it fills or the Hearthstone fades.</li>'
    body += '<li><strong>Boss rework (v0.6.3+):</strong> Bosses cast one major telegraphed ability roughly every 16 sec and a minor ability every 6 sec (faster on Heroic/Mythic), and enemy hits are capped at a share of your max HP so you are not one-shot.</li>'
    body += '</ul></section>'

    body += '<section id="transmog"><h2>Transmog &amp; all 7 Tabard unlock locations</h2>'
    body += '<p>Talk to <strong>Esmeralda Glimmerstitch &lt;Transmogrifier&gt;</strong> at the Inn. Every piece of gear you equip, loot, or salvage is added to your account-wide collection (you can hide helm, shoulders, or cloak and save up to 5 outfits per character).</p>'
    body += _table(
        ['Tabard look', 'Exact source (v0.6.4)'],
        [
            ['<strong>Blank Tabard</strong> (base item)', 'Sold by <strong>Durgan Ironbelly</strong> at the Inn (Accessories tab).'],
            ['<strong>Darkmoon Tabard</strong>', 'Bought from <strong>Sayge</strong> (Darkmoon Favors tree) for <strong>30 Darkmoon Tickets</strong>.'],
            ['<strong>Stormwind Tabard</strong>', 'Complete <em>For the King</em> — clear <strong>Heroic 5</strong>.'],
            ['<strong>Flame Tabard</strong>', 'Complete <em>Heart of the Mountain</em> — clear <strong>Molten Core</strong>.'],
            ['<strong>Frost Tabard</strong>', 'Complete <em>Winter\'s Edge</em> — clear <strong>Mythic 20</strong>.'],
            ['<strong>Scarlet Crusade Tabard</strong>', 'Rare boss drop in <strong>Western Plaguelands</strong>.'],
            ['<strong>Argent Dawn Tabard</strong>', 'Rare boss drop in <strong>Eastern Plaguelands</strong>.'],
            ['<strong>Arathor Tabard</strong>', 'Rare boss drop in <strong>Arathi Highlands</strong>.'],
        ],
    )
    body += '</section>'

    body += f'<section id="zones"><h2>All {len(d["maps"])} Zones &amp; Raid Challenges (v0.6.4)</h2>'
    body += '<p>Data: v0.6.4 server export (checked ' + UPDATED_STR + '). Includes the 12 zones added in v0.6.3 and all 3 raid Challenge maps. Looking for secret bosses? Both <a href="' + P + 'hidden-bosses-and-secrets/">Hogger and Old Murk-Eye spawn in Westfall</a>.</p>'
    raid_names = {'Molten Core', "Zul'Gurub", "Ruins of Ahn'Qiraj"}
    map_rows = []
    for m in d['maps']:
        kind = 'Raid Challenge' if m['name'] in raid_names else 'Azeroth Zone'
        map_rows.append([f'<strong>{escape(m["name"])}</strong>', kind, escape(m['desc'])])
    body += _table(['Zone / Raid', 'Type', 'Enemies &amp; Bosses'], map_rows)
    body += (
        '<p>Next steps: <a href="' + P + 'hidden-bosses-and-secrets/">Find Hogger &amp; Old Murk-Eye in Westfall</a> · '
        '<a href="' + P + 'talents-and-mastery/">Check Mythic 5/10/15 slot unlocks</a> · '
        '<a href="' + P + 'classes-and-builds/">Choose a build for Mythic clears</a>.</p></section>'
    )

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
        (P + 'tier-list/', tier_list(shell)),
        (P + 'classes-and-builds/', classes_and_builds(shell)),
        (P + 'talents-and-mastery/', talents_and_mastery(shell)),
        (P + 'darkmoon-cards-and-glyphs/', darkmoon_cards_and_glyphs(shell)),
        (P + 'hidden-bosses-and-secrets/', hidden_bosses_and_secrets(shell)),
        (P + 'addons-and-hd-packs/', addons_and_hd_packs(shell)),
        (P + 'co-op-and-hardcore/', coop_and_hardcore(shell)),
        (P + 'zones-and-transmog/', zones_and_transmog(shell)),
    ]
