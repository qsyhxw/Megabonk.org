"""PokéVersus v5.3 single-entity deep build guides & zero-storage Team Builder (SOP 08 F2/F4, v3.142).

Generates:
  - /pokeversus/builds/mewtwo/ (F2 Build: Fighter, Psycho Cut vs Psychic Sphere, Mega X/Y)
  - /pokeversus/builds/rayquaza/ (F2 Build + 2027-01-02 Mega-Rayquaza Weekend Raid Boss guide)
  - /pokeversus/builds/darkrai/ (F2 Build: v4.2 reworked Darkrai, Nightmare Realm 1v1 & Dream Eater)
  - /pokeversus/team-builder/ (F4 Zero-storage URL-shareable 3v3/5v5 Team & Loadout Builder)

Zero third-party dependencies (stdlib only). All base stats, move metrics, Mega buffs and
Raid Boss HP tables derive dynamically from data/pokeversus-v36.json (synced to client v5.3).
"""
from html import escape
import json

from pokeversus_guides import fig, faq_block, webp_size

UPDATED_EN = '1 January 2027'


def _fam(d, slug):
    for f in d['families']:
        if f['slug'] == slug:
            return f
    raise KeyError(f'Missing PokéVersus family: {slug}')


def _item(d, item_id):
    for it in d['held_items']:
        if it['id'] == item_id:
            return it
    raise KeyError(f'Missing PokéVersus held item: {item_id}')


def _slot_card(stem, kicker, val, note):
    src = f'{stem}-800.webp'
    w, h = webp_size(src)
    return (
        f'<div class="loadout-slot">'
        f'<img src="{src}" alt="" width="{w}" height="{h}" loading="eager" decoding="async">'
        f'<div class="loadout-slot-body">'
        f'<div class="slot-k">{escape(kicker)}</div>'
        f'<div class="slot-v">{escape(val)}</div>'
        f'<div class="slot-n">{escape(note)}</div>'
        f'</div></div>'
    )


def _media_card(stem, heading, desc, alt):
    src_800 = f'{stem}-800.webp'
    src_1280 = f'{stem}-1280.webp'
    w, h = webp_size(src_1280)
    return (
        f'<div class="pv-media-card">'
        f'<a href="{src_1280}" aria-label="Open full screenshot">'
        f'<img src="{src_800}" srcset="{src_800} 800w, {src_1280} 1280w" '
        f'sizes="(max-width:820px) calc(100vw - 36px), 520px" '
        f'width="{w}" height="{h}" loading="lazy" decoding="async" alt="{escape(alt, quote=True)}"></a>'
        f'<div class="pv-media-card-body"><h3>{escape(heading)}</h3><p>{escape(desc)}</p></div>'
        f'</div>'
    )


def _action_strip(links, dark=True):
    cls = 'pv-action-strip' if dark else 'pv-action-strip-light'
    parts = []
    for idx, (href, label) in enumerate(links):
        pcls = ' class="pv-act-primary"' if idx == 0 else ''
        parts.append(f'<a href="{escape(href, quote=True)}"{pcls}>{escape(label)}</a>')
    return f'<div class="{cls}" aria-label="Next actions">{"".join(parts)}</div>'


# ---------------------------------------------------------------------------
# 1. /pokeversus/builds/mewtwo/ (F2 Build)
# ---------------------------------------------------------------------------
def build_mewtwo(d):
    ver = d['_meta']['client_version']
    m = _fam(d, 'mewtwo')
    kit = d['entity_kits']['mewtwo']
    mg = d['mega_rules']
    orb = _item(d, 'orb')
    sash = _item(d, 'sash')
    vest = _item(d, 'vest')
    belt = _item(d, 'belt')
    mega_dmg_pct = round((mg['dmg_mult'] - 1) * 100)
    mega_def_pct = round((1 - mg['dmg_taken_mult']) * 100)
    mega_spd_pct = round((mg['speed_mult'] - 1) * 100)

    faq_items = [
        (
            'Should Mewtwo use Psycho Cut or Psychic Sphere in PokéVersus v5.3?',
            'Use Psycho Cut (1,416 displayed damage, piercing crescent) in 3v3 Ranked, 5v5 lane fights and Mega Raids where piercing multiple targets accelerates Super and Mega charge. Swap to Psychic Sphere (1,240 displayed damage, 330 range, curving with confusion) on open Toxic Fog maps against faster kiting Snipers.',
        ),
        (
            'Should Mewtwo use Psycho Boost or Psychic Storm in Weekend Mega Raids?',
            'Use Psychic Storm in Weekend Mega Raids and Psycho Boost in 3v3/5v5 PvP. Raid bosses take Psycho Boost\'s initial hit (725 shown / 620 base) but are immune to the lift and 2,300 slam explosion, whereas Psychic Storm\'s nine homing orbs and barrier deliver full damage and safety.',
        ),
        (
            'How do you unlock Mewtwo in PokéVersus?',
            'Mewtwo is a Legendary Fighter (680 BST) and cannot be purchased with Pokémon Points or obtained through Friend Trading. Unlock it via Daily Legendary Capture (10-hunt pity guarantee), the Legendary Shrine Gacha, Poké Ball chests or Challenge Tower rewards.',
        ),
        (
            'What is the best held item for Mewtwo after the v5.0 Focus Sash rework?',
            f'Life Orb ({orb["lv5_effect"]} at Lv 5) is Mewtwo\'s best all-around DPS item for 3v3 Ranked and Mega Raids. If enemy Assassins dive you in Knockout, switch to Air Balloon or Expert Belt rather than the reworked Focus Sash (which now cuts damage by 12% and HP by 8%).',
        ),
    ]

    loadout_slots = ''.join([
        _slot_card('/assets/pokeversus/v53-mewtwo-info', 'Role & Core Stats', f'{m["role"]} · {m["hp"]:,} HP', f'{m["speed"]} Spd · {m["reload"]}s Reload · {m["range"]} Rng'),
        _slot_card('/assets/pokeversus/v53-mewtwo-attacks', 'Recommended Kit', 'Psycho Cut + Psycho Boost', 'Piercing crescent + AoE lift & slam'),
        _slot_card('/assets/pokeversus/v36-detail', 'Best Held Item', f'{orb["name"]} (Lv 5)', f'{orb["lv5_effect"]} · alt: {belt["name"]}'),
        _slot_card('/assets/pokeversus/v53-modes', 'Ability & Mega', 'Unnerve · Mega X / Y', f'−9% foe Super · +{mega_dmg_pct}% Mega dmg ({mg["duration_sec"]}s)'),
    ])

    media_cards = ''.join([
        _media_card(
            '/assets/pokeversus/v53-mewtwo-info',
            'Base stats & Mega X / Y track',
            f'Mewtwo enters matches at {m["hp"]:,} HP, {m["speed"]} speed, {m["reload"]}s reload and 4.5-tile reach, evolving into Mega-Mewtwo X or Y for {mg["duration_sec"]} seconds.',
            'PokéVersus v5.3 Mewtwo Info screen showing 4050 Health, 1416 Damage, 725 Super, 163 Speed, 1.35 s Reload and Mega X or Y toggle',
        ),
        _media_card(
            '/assets/pokeversus/v53-mewtwo-attacks',
            'Psycho Cut vs Psychic Sphere',
            'Equip Psycho Cut (1,416 displayed damage) for piercing wave clear and Psycho Boost for high-impact area denial, or swap to Psychic Storm barrier against dive teams.',
            'PokéVersus v5.3 Mewtwo Attacks screen comparing Psycho Cut 1416, Psychic Sphere 1240, Psycho Boost 725 and Psychic Storm 328',
        ),
        _media_card(
            '/assets/pokeversus/v53-modes',
            'Best modes: Ranked, 5v5 & Mega Raids',
            'Piercing basic attacks shine in crowded 5v5 Territory/Voltorb Ball corridors and keep steady DPS on Weekend Mega Raid bosses.',
            'PokéVersus v5.3 Game Modes screen featuring Ranked, Gigantamax Raid, Sleigh Rush, Toxic Fog and Wake Up Snorlax',
        ),
        _media_card(
            '/assets/pokeversus/v53-lobby',
            'Pre-match ability & item check',
            'Before queuing Ranked or Find a Team, double-check that Unnerve and Life Orb are locked in so opposing Tanks charge Supers 9% slower.',
            'PokéVersus v5.3 winter lobby showing Pokémon roster access, Shop, Backpack, Ranked Season 0 and Play button',
        ),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Build Guide · v{ver}</span>
  <h1>Best Mewtwo Build in PokéVersus (v{ver} Moves, Items &amp; Mega)</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Patch v{ver}</p>
  <p class="pv-lead">Run <strong>Psycho Cut + Psycho Boost + Unnerve + Life Orb</strong> on Mewtwo for 3v3 Ranked and 5v5 Territory. For <strong>Weekend Mega Raids</strong>, swap your Super to <strong>Psychic Storm</strong> because raid bosses are immune to Psycho Boost's lift and slam explosion.</p>
</header>

<section class="loadout" aria-label="Recommended Mewtwo v5.3 loadout">
  <div class="loadout-head">
    <span class="loadout-title">Mewtwo Ranked &amp; Raid Carry (v{ver})</span>
    <span class="loadout-pill">Legendary Fighter · 680 BST · Dual Mega</span>
  </div>
  <div class="loadout-grid">{loadout_slots}</div>
  <p class="loadout-summary"><strong>PvP Ranked setup:</strong> Psycho Cut (1,416 shown / {kit["default_attack"]["dmg"]} base, piercing) + Psycho Boost ({kit["default_super"]["slam"]:,} slam vs players) + Unnerve (−9% nearby foe super charge) + Life Orb (+10%–18% dmg). <strong>Weekend Mega Raids &amp; dive counters:</strong> swap to <strong>Psychic Storm</strong> (raid bosses ignore Psycho Boost's lift/slam). <a href="/pokeversus/team-builder/?preset=mewtwo-ranked">Load this exact Mewtwo trio in the Team Builder →</a></p>
  {_action_strip([
      ('/pokeversus/team-builder/?preset=mewtwo-ranked', 'Open Mewtwo Preset in Team Builder →'),
      ('/pokeversus/tier-list/', 'v5.3 Tier List'),
      ('/pokeversus/builds/rayquaza/', 'Rayquaza & Mega Raid Guide'),
      ('/pokeversus/builds/darkrai/', 'Darkrai Rework Build'),
      ('/pokeversus/held-items/', 'All 16 Held Items'),
  ])}
</section>

<nav class="pv-toc" aria-label="On this page">
  <a href="#core-setup">Core setup</a>
  <a href="#moves-abilities">Moves &amp; abilities</a>
  <a href="#phases">Match rotation</a>
  <a href="#alternatives">Item &amp; move swaps</a>
  <a href="#mistakes">Common mistakes</a>
  <a href="#faq">FAQ</a>
</nav>

<section class="pv-guide-section" id="core-setup">
  <h2>Core setup and real v{ver} panels</h2>
  <p>Mewtwo combines <strong>{m["hp"]:,} base HP</strong>, <strong>{m["speed"]} speed</strong> and a piercing basic attack that hits every enemy stacked on an objective. Unlike fragile Snipers, Mewtwo survives a chip volley long enough to trigger its <strong>{mg["duration_sec"]}-second Mega Evolution</strong> (+{mega_dmg_pct}% damage, −{mega_def_pct}% incoming damage, +{mega_spd_pct}% speed).</p>
  <div class="pv-media-grid">{media_cards}</div>
</section>

<section class="pv-guide-section" id="moves-abilities">
  <h2>Moves, abilities and Mega priority</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Mewtwo v5.3 move and ability choices">
    <table>
      <thead><tr><th>Slot</th><th>Primary pick</th><th>Alternative</th><th>When to switch</th></tr></thead>
      <tbody>
        <tr><td><strong>Basic Attack</strong></td><td><strong>Psycho Cut</strong> (1,416 shown · 290 rng · piercing)</td><td><strong>Psychic Sphere</strong> (1,240 shown · 330 rng · curves + confuse)</td><td>Use Psychic Sphere in Solo Toxic Fog or against long-range Snipers where extra 40 range beats piercing.</td></tr>
        <tr><td><strong>Super ({kit["super_hits"]} hits)</strong></td><td><strong>Psycho Boost</strong> (PvP: 725 lift + {kit["default_super"]["slam"]:,} slam AoE, 300 rad)</td><td><strong>Psychic Storm</strong> (barrier + 9 homing orbs × 328 shown)</td><td><strong>Always switch to Psychic Storm in Mega Raids</strong> (raid bosses are immune to Psycho Boost's lift and slam) and against Knockout dive teams.</td></tr>
        <tr><td><strong>Ability</strong></td><td><strong>Unnerve</strong> (nearby foes −9% super charge)</td><td><strong>Pressure</strong> (nearby foes −5.2% reload)</td><td>Run Pressure in 5v5 Territory against fast-reloading Assassins; keep Unnerve in 3v3 Ranked to delay enemy Supers.</td></tr>
        <tr><td><strong>Mega Form</strong></td><td><strong>Mega-Mewtwo Y / X</strong> (+{mega_dmg_pct}% dmg, −{mega_def_pct}% taken, +{mega_spd_pct}% spd)</td><td>Same {mg["duration_sec"]}s combat multiplier</td><td>Trigger Mega immediately before casting Psycho Boost so both lift and slam scale by +{mega_dmg_pct}%.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="phases">
  <h2>Stage-by-stage match rotation</h2>
  <ol>
    <li><strong>Opening 30 seconds (Lane poke &amp; charge):</strong> Stay at the edge of Psycho Cut's 290 range and line up two enemies or an enemy plus the Wake Up Snorlax / Territory objective so each piercing crescent double-charges your {kit["super_hits"]}-hit Super bar.</li>
    <li><strong>Mid-match (Super &amp; Mega sync):</strong> Hold Psycho Boost until at least two foes commit to the zone or ball carrier. Pop Mega Evolution first for the −{mega_def_pct}% damage shield, then trap them with Psycho Boost while teammates follow up.</li>
    <li><strong>Late-game &amp; 5v5 overtime:</strong> In 5v5 Territory and Voltorb Ball, position diagonally behind your Tank (Swampert, Dragonite or Guzzlord) so Psycho Cut slices the entire enemy stack without letting Assassins flank you.</li>
    <li><strong>Weekend Mega Raids:</strong> Equip <strong>Life Orb + Psycho Cut + Psychic Storm</strong> (do not bring Psycho Boost, as bosses ignore its lift/slam), keep 4.5-tile spacing outside ring telegraphs, and use Psychic Storm's barrier during Phase 3 of <a href="/pokeversus/builds/rayquaza/#mega-raid">Mega-Rayquaza Raid</a>.</li>
  </ol>
</section>

<section class="pv-guide-section" id="alternatives">
  <h2>Alternatives when missing Rare items or facing dive teams</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Mewtwo item and team alternatives">
    <table>
      <thead><tr><th>Situation / Missing item</th><th>Swap to</th><th>Trade-off</th></tr></thead>
      <tbody>
        <tr><td><strong>No Life Orb (1,000 Rainbow)</strong></td><td><strong>{belt["name"]}</strong> (Free · {belt["lv5_effect"]} at Lv 5)</td><td>Zero recoil cost and free on day one; requires hitting super-effective Psychic matchups (Fighting / Poison).</td></tr>
        <tr><td><strong>Heavy Assassin dive (Knockout)</strong></td><td><strong>Air Balloon</strong> (1-hit shield every 18–24s) or <strong>{vest["name"]}</strong> (Free · {vest["lv5_effect"]} at Lv 5)</td><td>Trades Life Orb burst for survival against Rayquaza and Darkrai ambushes.</td></tr>
        <tr><td><strong>Why skip reworked {sash["name"]}?</strong></td><td>Use <strong>Air Balloon</strong> instead</td><td>v5.0 reworked Focus Sash to {sash["lv1_drawback"]}, which directly undermines Mewtwo's carry DPS.</td></tr>
        <tr><td><strong>Mewtwo banned in Ranked</strong></td><td><strong>Metagross</strong> or <strong>Dragonite</strong> (3,000 pts Epic)</td><td>Both unlock directly with Pokémon Points and keep Mega frontline pressure when Legendaries are banned.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="mistakes">
  <h2>Common Mewtwo mistakes to avoid</h2>
  <ul>
    <li><strong>Casting Psycho Boost at empty max range:</strong> Psycho Boost is centered around Mewtwo (300 radius). Stepping in without Mega or a Tank escort wastes the lift and exposes your {m["hp"]:,} HP pool.</li>
    <li><strong>Using v5.0 Focus Sash on a carry Fighter:</strong> The −12% damage penalty turns two-shot kills into three-shot kills; run Life Orb, Expert Belt or Air Balloon instead.</li>
    <li><strong>Ignoring Psychic Sphere on open maps:</strong> On wide Toxic Fog layouts with few choke points, Psychic Sphere's 330 range and curve out-duel Psycho Cut reliably.</li>
  </ul>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'Best Mewtwo Build in PokéVersus (v{ver} Moves, Items & Mega)',
        f'Complete PokéVersus v{ver} Mewtwo build: Psycho Cut vs Psychic Sphere, Psycho Boost vs Psychic Storm, Unnerve, Life Orb, Mega X/Y math and Team Builder preset.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 2. /pokeversus/builds/rayquaza/ (F2 Build + 2027-01-02 Mega-Rayquaza Raid Boss)
# ---------------------------------------------------------------------------
def build_rayquaza(d):
    ver = d['_meta']['client_version']
    m = _fam(d, 'rayquaza')
    kit = d['entity_kits']['rayquaza']
    mg = d['mega_rules']
    rd = d['raids']
    rb = d['raid_boss_phases']['rayquaza']
    scarf = _item(d, 'scarf')
    orb = _item(d, 'orb')
    balloon = _item(d, 'balloon')
    mega_dmg_pct = round((mg['dmg_mult'] - 1) * 100)
    mega_def_pct = round((1 - mg['dmg_taken_mult']) * 100)
    mega_spd_pct = round((mg['speed_mult'] - 1) * 100)

    # Exact 10-level Raid Boss HP & damage scaling from PB.RAID
    hp_rows = []
    for lv in range(1, rd['levels'] + 1):
        hp_val = round(rd['base_hp'] * (1 + (lv - 1) * (rd['hp_per_level_pct'] / 100)))
        dmg_mult = round(1 + (lv - 1) * (rd['dmg_per_level_pct'] / 100), 2)
        phase_note = 'Phase 1–2 pacing' if lv <= 4 else ('Fast Phase 2–3 transition' if lv <= 7 else 'High-damage Phase 3 bullet hell')
        hp_rows.append(f'<tr><td><strong>Level {lv}</strong></td><td>{hp_val:,} HP</td><td>{dmg_mult:.2f}× Boss DMG</td><td>{phase_note}</td></tr>')

    faq_items = [
        (
            'When does the Mega-Rayquaza Weekend Raid open in PokéVersus?',
            f'Mega-Rayquaza is scheduled as Raid Boss #9 for the weekend of {rb["week"]} (Saturday and Sunday, Madrid time). Defeating it unlocks the exclusive {rb["title"]} profile title alongside weekend raid rewards.',
        ),
        (
            'Should Rayquaza use Peck, Dragon Tail or Exclusive Air Slash in v5.3?',
            'Unlock and equip Exclusive Air Slash (456×2 displayed twin wind blades, 302 range) for Toxic Fog and Ranked kiting, or keep Peck (503×2 displayed, 285 range) for slightly higher raw close-mid burst. Only run Dragon Tail (1,275 melee, 150 range) on tight bush maps where you dive straight on top of foes.',
        ),
        (
            'Is Dragon Ascent or Exclusive Dragon Pulse better for Rayquaza?',
            'Dragon Ascent (1,498 displayed, 1.15s untargetable comet crash + 0.5s stun) is stronger in 3v3 Ranked and Toxic Fog because the invulnerability dodges enemy Supers. Exclusive Dragon Pulse (1,680 base piercing beam, 427 range) excels in 5v5 lanes and Raid boss DPS.',
        ),
        (
            'What are the best counters for the Mega-Rayquaza Raid Boss?',
            'Because Mega-Rayquaza is Dragon/Flying, Ice attacks reach PokéVersus\'s maximum softened type multiplier (1.35×) while Fairy attacks hit for 1.2×. Top ranged counters include Lapras, Glaceon, Articuno, Gardevoir, Xerneas and Life Orb Mewtwo (running Psychic Storm).',
        ),
    ]

    loadout_slots = ''.join([
        _slot_card('/assets/pokeversus/v53-rayquaza-info', 'Role & Core Stats', f'{m["role"]} · {m["speed"]} Spd', f'{m["hp"]:,} HP · {m["reload"]}s Reload · Dragon/Flying'),
        _slot_card('/assets/pokeversus/v53-rayquaza-attacks', 'Best Playable Kit', 'Air Slash + Dragon Ascent', '302-rng twin blades + invulnerable comet'),
        _slot_card('/assets/pokeversus/v36-detail', 'Best Held Item', f'{scarf["name"]} / {orb["name"]}', f'{scarf["lv5_effect"]} (Fog) · {orb["lv5_effect"]} (Raid)'),
        _slot_card('/assets/pokeversus/v53-modes', 'Raid Boss Window', f'Mega-Rayquaza ({rb["week"]})', f'Title: {rb["title"]} · Lv 1–10 (70k–192.8k HP)'),
    ])

    media_cards = ''.join([
        _media_card(
            '/assets/pokeversus/v53-rayquaza-info',
            'Rayquaza v5.3 stats & Mega-Rayquaza',
            f'{m["speed"]} base movement speed and {m["reload"]}s reload make Rayquaza one of the fastest crate farmers in Toxic Fog Solo, Duo and v5.2 Trios.',
            'PokéVersus v5.3 Rayquaza Info screen displaying 3550 Health, 503 Damage, 1498 Super, 186 Speed, 0.97 s Reload and Mega-Rayquaza',
        ),
        _media_card(
            '/assets/pokeversus/v53-rayquaza-attacks',
            'Peck vs Dragon Tail vs Exclusive Air Slash',
            'Compare default twin Peck (503), melee Dragon Tail (1,275) and Exclusive Air Slash (456) alongside untargetable Dragon Ascent (1,498).',
            'PokéVersus v5.3 Rayquaza Attacks screen showing Peck 503, Dragon Tail 1275, Exclusive Air Slash 456, Dragon Ascent 1498 and Dragon Rush 1158',
        ),
        _media_card(
            '/assets/pokeversus/v53-modes',
            'Weekend Gigantamax / Mega Raid card',
            'Weekend Raids unlock every Saturday and Sunday on the Modes screen. Team up with 2 allies (or Find a Team) to push from Level 1 to Level 10.',
            'PokéVersus v5.3 Game Modes screen showing Gigantamax Raid 3 vs the boss and Toxic Fog Solo Duo Trios selector',
        ),
        _media_card(
            '/assets/pokeversus/v53-mewtwo-info',
            'Top Raid DPS partner: Life Orb Mewtwo',
            'Pairing an Ice/Fairy attacker with long-range Life Orb Mewtwo or Sceptile keeps constant damage on Mega-Rayquaza through Phase 3 tornadoes.',
            'PokéVersus v5.3 Mewtwo stats panel as a top ranged DPS partner for Weekend Mega-Rayquaza Raids',
        ),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Build &amp; Boss Guide · v{ver}</span>
  <h1>Best Rayquaza Build &amp; Mega-Rayquaza Raid Guide (v{ver})</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Patch v{ver} · Raid Week: {rb["week"]}</p>
  <p class="pv-lead">Build playable Rayquaza with <strong>Air Slash (or Peck) + Dragon Ascent + Gale Wings + Choice Scarf</strong> for Toxic Fog and Ranked skirmishes. For the <strong>{rb["week"]} Mega-Rayquaza Weekend Raid Boss</strong> (Title: <code>{rb["title"]}</code>), run Ice/Fairy ranged DPS with Life Orb to clear all 10 levels (70,000 to 192,850 HP).</p>
</header>

<section class="loadout" aria-label="Recommended Rayquaza v5.3 loadout">
  <div class="loadout-head">
    <span class="loadout-title">Rayquaza Toxic Fog &amp; Ranked Assassin (v{ver})</span>
    <span class="loadout-pill">Legendary Assassin · 186 Speed · 0.97s Reload</span>
  </div>
  <div class="loadout-grid">{loadout_slots}</div>
  <p class="loadout-summary"><strong>Playable build:</strong> Exclusive Air Slash (302 rng twin blades) + Dragon Ascent (1.15s untargetable comet crash + 0.5s stun) + Gale Wings (+7.5% dmg at full HP) + Choice Scarf (+8%–12% speed, +5% reload). <strong>Raid counter team:</strong> Lapras + Mewtwo + Sceptile / Gardevoir. <a href="/pokeversus/team-builder/?preset=mega-rayquaza-raid">Open the Mega-Rayquaza Raid counter squad in Team Builder →</a></p>
  {_action_strip([
      ('/pokeversus/team-builder/?preset=rayquaza-fog', 'Open Rayquaza Fog Preset →'),
      ('/pokeversus/team-builder/?preset=mega-rayquaza-raid', 'Mega-Rayquaza Raid Counter Squad'),
      ('/pokeversus/modes/#mega-raids', 'Full 34-Week Raid Calendar'),
      ('/pokeversus/builds/mewtwo/', 'Mewtwo Build Guide'),
      ('/pokeversus/builds/darkrai/', 'Darkrai Rework Build'),
  ])}
</section>

<nav class="pv-toc" aria-label="On this page">
  <a href="#core-setup">Core setup</a>
  <a href="#moves-abilities">Playable moves &amp; abilities</a>
  <a href="#mega-raid">Mega-Rayquaza Raid Boss (Phases &amp; HP)</a>
  <a href="#alternatives">Alternatives &amp; counters</a>
  <a href="#mistakes">Common mistakes</a>
  <a href="#faq">FAQ</a>
</nav>

<section class="pv-guide-section" id="core-setup">
  <h2>Core setup and real v{ver} panels</h2>
  <p>Rayquaza's <strong>{m["speed"]} movement speed</strong> and <strong>{m["reload"]}s reload</strong> let it melt Rare Candy crates faster than almost any other Pokémon in Toxic Fog Solo, Duo and v5.2 Trios. Its <strong>{mg["duration_sec"]}-second Mega-Rayquaza form</strong> adds +{mega_dmg_pct}% damage, −{mega_def_pct}% incoming damage and +{mega_spd_pct}% speed.</p>
  <div class="pv-media-grid">{media_cards}</div>
</section>

<section class="pv-guide-section" id="moves-abilities">
  <h2>Playable Rayquaza moves &amp; abilities</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Rayquaza v5.3 move options">
    <table>
      <thead><tr><th>Slot</th><th>Recommended pick</th><th>Alternatives</th><th>Best use case</th></tr></thead>
      <tbody>
        <tr><td><strong>Basic Attack</strong></td><td><strong>Exclusive: Air Slash</strong> (456×2 shown · 302 rng)</td><td><strong>Peck</strong> (503×2 shown · 285 rng) · <strong>Dragon Tail</strong> (1,275 melee · 150 rng)</td><td>Air Slash wins kiting fights with +17 range; keep Peck until unlocked; use Dragon Tail only on bush-heavy ambush maps.</td></tr>
        <tr><td><strong>Super ({kit["super_hits"]} hits)</strong></td><td><strong>Dragon Ascent</strong> (1,498 shown · 1.15s untargetable + 0.5s stun)</td><td><strong>Exclusive: Dragon Pulse</strong> (1,680 base · 427-rng piercing beam) · <strong>Dragon Rush</strong> (1,158 dash + stun)</td><td>Dragon Ascent dodges lethal Supers in Toxic Fog &amp; Knockout; swap to Dragon Pulse for 5v5 lane poke and Raid DPS.</td></tr>
        <tr><td><strong>Ability</strong></td><td><strong>Gale Wings</strong> (at full HP: +7.5% damage)</td><td><strong>Air Lock</strong> (−30% slow duration, nearby foes −4.5% super charge)</td><td>Run Gale Wings for Toxic Fog crate speed and opener bursts; pick Air Lock into slow-heavy Ranked drafts (Shadow Tag Darkrai, Ice beams).</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="mega-raid">
  <h2>Mega-Rayquaza Weekend Raid Boss guide ({rb["week"]})</h2>
  <p>The Mega-Rayquaza Raid pits 3 players against a 10-level boss starting on a <strong>2-minute timer</strong> (entering Phase 3 at ≤33% HP adds <strong>+20 bonus seconds</strong> alongside a brief 2.5s boss shield and +5% boss damage per phase shift). Clearing the weekend track awards the <strong>{rb["title"]}</strong> title. Mega-Rayquaza escalates through three distinct attack phases:</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Mega-Rayquaza 3-phase raid attacks">
    <table>
      <thead><tr><th>Boss Phase</th><th>Active v{ver} Boss Patterns</th><th>How to dodge &amp; punish</th></tr></thead>
      <tbody>
        <tr><td><strong>Phase 1 (&gt;66% HP)</strong></td><td><strong>Outrage lines</strong> (Enfado) · <strong>Twister ring</strong> (Ciclón)</td><td>Strafe perpendicular to line telegraphs and step through the safe gaps in the expanding ring while keeping full-range attacks firing.</td></tr>
        <tr><td><strong>Phase 2 (≤66% to &gt;33% HP)</strong></td><td>Adds <strong>Draco Meteor</strong> (Cometa Draco) · <strong>Delta Stream spiral</strong> (Corriente Delta)</td><td>Spread around the arena at 120° angles so meteor impact circles never overlap escape paths and strafe smoothly with the spiral waves.</td></tr>
        <tr><td><strong>Phase 3 (≤33% HP, +20 s timer)</strong></td><td>Adds <strong>Dragon Ascent</strong> (Ascenso Draco) · <strong>Dragon Pulse rain</strong> · <strong>Eye of the Hurricane</strong> (Ojo del Huracán)</td><td>For <strong>Dragon Ascent</strong>, immediately move inside one of the <strong>three safe circles</strong> (everyone outside gets hit). For <strong>Eye of the Hurricane</strong>, follow its fixed sequence: <strong>move out</strong> to dodge the first inner blast, then <strong>step back in</strong> to dodge the outer ring.</td></tr>
      </tbody>
    </table>
  </div>
  <h3>Mega-Rayquaza HP &amp; damage scaling (Level 1 to Level 10)</h3>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Mega-Rayquaza Raid HP levels 1 to 10">
    <table>
      <thead><tr><th>Raid Level</th><th>Exact Boss HP</th><th>Boss Damage Scaling</th><th>Difficulty Note</th></tr></thead>
      <tbody>{"".join(hp_rows)}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="alternatives">
  <h2>Item swaps &amp; best Raid counter picks</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Rayquaza alternatives and raid counters">
    <table>
      <thead><tr><th>Need</th><th>Best pick</th><th>Why it works</th></tr></thead>
      <tbody>
        <tr><td><strong>Playable Rayquaza survival</strong></td><td><strong>{balloon["name"]}</strong> (negates 1 hit every 18–24s)</td><td>Preserves Gale Wings (+7.5% full-HP bonus) against Sniper openers without taking v5.0 Focus Sash's −12% damage penalty.</td></tr>
        <tr><td><strong>Budget Raid counter (Free/Common)</strong></td><td><strong>Lapras</strong> / <strong>Sceptile</strong> / <strong>Blastoise</strong> + <strong>Expert Belt</strong></td><td>Ice hits Dragon/Flying at PokéVersus's maximum 1.35× cap (softened from mainline 4×), while 330–355 range stays outside Phase 2–3 rings safely.</td></tr>
        <tr><td><strong>High-DPS Raid trio</strong></td><td><strong>Lapras + Mewtwo (Psychic Storm) + Gardevoir</strong> (Life Orb / Expert Belt)</td><td>Combines 1.35× Ice &amp; 1.2× Fairy multipliers with Mewtwo's piercing DPS and Psychic Storm to clear Level 10 (192,850 HP) inside the 2m20s window.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="mistakes">
  <h2>Common Rayquaza &amp; Raid mistakes to avoid</h2>
  <ul>
    <li><strong>Diving with Dragon Ascent into full-cooldown Tanks:</strong> With only {m["hp"]:,} base HP, landing in the middle of three enemies after your 0.5s stun ends gets you burst immediately—use Dragon Ascent as a finisher or dodge, not an opener.</li>
    <li><strong>Stacking three melee attackers in Level 8–10 Mega-Rayquaza Raids:</strong> Eye of the Hurricane and Delta Stream shred close-range fighters; bring at least two 290+ range attackers.</li>
    <li><strong>Quick-tapping beams after v4.8:</strong> If you run Exclusive Dragon Pulse, remember basic instant beams deal 60% damage when quick-tapped—aim manually for full damage (charged Supers like Dragon Pulse keep normal damage).</li>
  </ul>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'Best Rayquaza Build & Mega-Rayquaza Raid Guide (v{ver})',
        f'PokéVersus v{ver} Rayquaza build (Air Slash, Dragon Ascent, Choice Scarf) and {rb["week"]} Mega-Rayquaza Raid Boss guide with Lv 1–10 HP & 3-phase dodges.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 3. /pokeversus/builds/darkrai/ (F2 Build — v4.2 Rework Exclusive)
# ---------------------------------------------------------------------------
def build_darkrai(d):
    ver = d['_meta']['client_version']
    m = _fam(d, 'darkrai')
    kit = d['entity_kits']['darkrai']
    mg = d['mega_rules']
    orb = _item(d, 'orb')
    lens = _item(d, 'lens')
    balloon = _item(d, 'balloon')
    mega_dmg_pct = round((mg['dmg_mult'] - 1) * 100)
    mega_def_pct = round((1 - mg['dmg_taken_mult']) * 100)

    faq_items = [
        (
            'What changed in the PokéVersus v4.2 Darkrai rework?',
            'Patch v4.2 overhauled Darkrai with a high-velocity long-range Dark Pulse (1,568 displayed damage, 333 range), a boomerang Dream Eater that heals 15% of damage (30% plus bonus damage on sleeping foes), and a brand-new Nightmare super that pulls one target into an 8-second 1v1 Nightmare Realm where they move 20% slower and cannot use Supers or Megas.',
        ),
        (
            'Should Darkrai run Dark Void or Nightmare in v5.3?',
            'Run Nightmare in Knockout, Duel and Toxic Fog to isolate enemy carries inside the 8-second 1v1 realm where their Super and Mega are disabled. Run Dark Void (black hole pull + sleep AoE) in 3v3/5v5 Territory and Voltorb Ball to set up multi-target Dream Eater heals and team wipes.',
        ),
        (
            'Is Dark Pulse or Dream Eater better on reworked Darkrai?',
            'Dark Pulse (1,568 displayed damage) gives the highest immediate poke burst for Life Orb Sniper builds. Dream Eater (993 displayed boomerang) becomes stronger whenever you pair it with Dark Void or Nightmare sleep triggers to heal 30% of your damage.',
        ),
        (
            'Which ability is better on Darkrai: Bad Dreams or Shadow Tag?',
            'Pick Shadow Tag (15% slow chance on hit) for Sniper kiting and keeping targets inside Dark Pulse range; pick Bad Dreams (nearby foes lose 1% HP/s) if you play aggressive Nightmare 1v1 duels where you stay close inside the realm.',
        ),
    ]

    loadout_slots = ''.join([
        _slot_card('/assets/pokeversus/v53-darkrai-info', 'Role & Core Stats', f'{m["role"]} · {m["speed"]} Spd', f'{m["hp"]:,} HP · {m["reload"]}s Reload · 5.2 tiles'),
        _slot_card('/assets/pokeversus/v53-darkrai-attacks', 'v4.2 Reworked Kit', 'Dark Pulse + Nightmare', '1,568 poke + 8s 1v1 anti-Mega realm'),
        _slot_card('/assets/pokeversus/v36-detail', 'Best Held Item', f'{balloon["name"]} / {orb["name"]}', f'Anti-burst shield · alt: {lens["name"]} (+10% rng)'),
        _slot_card('/assets/pokeversus/v53-modes', 'Ability & Mega', 'Shadow Tag · Mega-Darkrai', f'15% slow on hit · +{mega_dmg_pct}% Mega dmg'),
    ])

    media_cards = ''.join([
        _media_card(
            '/assets/pokeversus/v53-darkrai-info',
            'Fastest S-Tier Sniper profile (190 Speed)',
            f'Darkrai combines {m["speed"]} movement speed (faster than most Assassins) with 5.2-tile sniper reach and Mega-Darkrai.',
            'PokéVersus v5.3 Darkrai Info screen showing 3159 Health, 1568 Damage, 293/s Super, 190 Speed, 1.25 s Reload and 5.2 tiles Range',
        ),
        _media_card(
            '/assets/pokeversus/v53-darkrai-attacks',
            'v4.2 Reworked Dream Eater & Nightmare Realm',
            'Dream Eater heals 15% normally and 30% on sleeping targets; Nightmare traps a rival in an 8-second 1v1 realm with Super and Mega locked out.',
            'PokéVersus v5.3 Darkrai Attacks screen comparing Dark Pulse 1568, Dream Eater 993, Dark Void 293/s and Nightmare 8 s Realm',
        ),
        _media_card(
            '/assets/pokeversus/v53-modes',
            'Dominating Knockout, Ranked & 5v5',
            'Use Nightmare to kidnap the enemy Tank or Mega carry off the Territory point or Knockout fight while your team cleans up the 2v2 or 4v4.',
            'PokéVersus v5.3 Game Modes panel showing Ranked, Toxic Fog Trios, Wake Up Snorlax and Team Duel',
        ),
        _media_card(
            '/assets/pokeversus/v53-rotom-forms',
            'Matchup check vs v5.3 Snipers (Rotom forms)',
            'With 190 speed vs Rotom\'s 151 speed, Darkrai out-strafes rival Snipers and shuts down Ghost/Psychic threats with super-effective Dark hits.',
            'PokéVersus v5.3 Rotom forms panel illustrating opposing Electric/Ghost Sniper stats at 3100 HP and 151 Speed',
        ),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Build Guide · v{ver}</span>
  <h1>Best Darkrai Build in PokéVersus (v{ver} Rework &amp; Nightmare Realm)</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Patch v{ver} (includes v4.2 Darkrai Rework)</p>
  <p class="pv-lead">Run <strong>Dark Pulse + Nightmare + Shadow Tag + Air Balloon (or Life Orb)</strong> on reworked Darkrai to isolate enemy Mega carries inside an 8-second 1v1 Nightmare Realm. In 5v5 Territory, swap to <strong>Dream Eater + Dark Void</strong> for 30% sleep-empowered healing and team-wide crowd control.</p>
</header>

<section class="loadout" aria-label="Recommended Darkrai v5.3 loadout">
  <div class="loadout-head">
    <span class="loadout-title">Darkrai Nightmare Sniper (v{ver} Rework)</span>
    <span class="loadout-pill">S-Tier Sniper · 190 Speed · 333 Range</span>
  </div>
  <div class="loadout-grid">{loadout_slots}</div>
  <p class="loadout-summary"><strong>Core setup:</strong> Dark Pulse (1,568 shown / {kit["default_attack"]["dmg"]} base, 333 range) + Nightmare (8s 1v1 realm, −20% foe speed, disables foe Super &amp; Mega, procs 2s sleep) + Shadow Tag (15% slow) + Air Balloon (or Life Orb). <a href="/pokeversus/team-builder/?preset=darkrai-sniper">Test this Darkrai Ranked squad in the Team Builder →</a></p>
  {_action_strip([
      ('/pokeversus/team-builder/?preset=darkrai-sniper', 'Open Darkrai Preset in Team Builder →'),
      ('/pokeversus/tier-list/', 'v5.3 Tier List'),
      ('/pokeversus/builds/mewtwo/', 'Mewtwo Build Guide'),
      ('/pokeversus/builds/rayquaza/', 'Rayquaza & Raid Guide'),
      ('/pokeversus/held-items/', 'All 16 Held Items'),
  ])}
</section>

<nav class="pv-toc" aria-label="On this page">
  <a href="#core-setup">Core setup</a>
  <a href="#rework-kits">Two reworked builds</a>
  <a href="#phases">Match rotation</a>
  <a href="#alternatives">Item swaps</a>
  <a href="#mistakes">Common mistakes</a>
  <a href="#faq">FAQ</a>
</nav>

<section class="pv-guide-section" id="core-setup">
  <h2>Core setup and real v{ver} panels</h2>
  <p>Darkrai only needs <strong>{kit["super_hits"]} hits</strong> to charge its Super while moving at <strong>{m["speed"]} speed</strong>—39 speed faster than Rotom and 27 speed faster than Mewtwo. Its low <strong>{m["hp"]:,} HP</strong> is the only true weakness, so spacing and Air Balloon protection matter on every peek.</p>
  <div class="pv-media-grid">{media_cards}</div>
</section>

<section class="pv-guide-section" id="rework-kits">
  <h2>Two reworked Darkrai loadouts (v4.2–v{ver})</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Darkrai reworked loadout comparison">
    <table>
      <thead><tr><th>Loadout</th><th>Attack + Super</th><th>Ability + Item</th><th>Best modes &amp; win condition</th></tr></thead>
      <tbody>
        <tr><td><strong>1. Nightmare Duelist (Primary)</strong></td><td><strong>Dark Pulse</strong> (1,568) + <strong>Nightmare</strong> (8s 1v1 realm)</td><td><strong>Shadow Tag</strong> + <strong>Air Balloon</strong> (or Wide Lens)</td><td>Ranked 3v3, Knockout &amp; Toxic Fog: pull the enemy carry into a 1v1 where their Mega and Super are disabled while you kite at 190 speed.</td></tr>
        <tr><td><strong>2. Sleep Sustain (5v5 Control)</strong></td><td><strong>Dream Eater</strong> (993 boomerang, 15%→30% heal) + <strong>Dark Void</strong> (360-rng sleep vortex)</td><td><strong>Bad Dreams</strong> (1% HP/s aura) + <strong>Life Orb</strong></td><td>5v5 Territory &amp; Voltorb Ball: pull multiple enemies into Dark Void sleep, then pass Dream Eater through them for double-efficiency healing.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="phases">
  <h2>Stage-by-stage combat rotation</h2>
  <ol>
    <li><strong>Opening 20 seconds (Fast 5-hit charge):</strong> Use your 333 range (5.2 tiles) and 190 speed to poke Tanks safely—five Dark Pulses charge Nightmare faster than almost any enemy can build Mega.</li>
    <li><strong>Target selection for Nightmare:</strong> Never waste Nightmare on a low-HP support. Pull the opposing Mega-charged Mewtwo, Dragonite or Guzzlord right as they step onto the objective so their Mega/Super sits locked out for 8 seconds.</li>
    <li><strong>Inside the Nightmare Realm:</strong> Keep kiting in a circle; the foe is 20% slower, and random 2-second sleep procs let you land free Dark Pulse bursts (or 30% Dream Eater heals) before returning to the main fight with Mega-Darkrai ready.</li>
  </ol>
</section>

<section class="pv-guide-section" id="alternatives">
  <h2>Item alternatives &amp; budget options</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Darkrai item alternatives">
    <table>
      <thead><tr><th>Missing item / Matchup</th><th>Swap to</th><th>Trade-off</th></tr></thead>
      <tbody>
        <tr><td><strong>No Air Balloon</strong></td><td><strong>{lens["name"]}</strong> (+10% basic attack range at Lv 5)</td><td>Extends Dark Pulse past rival Snipers; play strictly behind cover against Rayquaza dives.</td></tr>
        <tr><td><strong>Free starter budget</strong></td><td><strong>Expert Belt</strong> (Free · +10%–18% super-effective dmg)</td><td>Punishes Psychic (Mewtwo) and Ghost (Gengar, Rotom) matchups for zero Rainbow Coin cost.</td></tr>
        <tr><td><strong>Avoid v5.0 Focus Sash on Dark Pulse</strong></td><td>Use <strong>Air Balloon</strong> instead</td><td>v5.0 Focus Sash cuts your damage by 12% and HP by 8%, making it harder to finish foes inside the 8s Nightmare timer.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="mistakes">
  <h2>Common Darkrai mistakes to avoid</h2>
  <ul>
    <li><strong>Entering Nightmare at 30% HP without Dream Eater:</strong> Inside the 1v1 realm, your teammates cannot peel for you. Always enter above 65% HP or with Air Balloon ready.</li>
    <li><strong>Standing still while firing Dark Pulse:</strong> Darkrai's biggest advantage over other Snipers is its 190 movement speed; stutter-step between every {m["reload"]}s shot.</li>
    <li><strong>Forgetting Mega-Darkrai's defensive value:</strong> Popping Mega-Darkrai grants −{mega_def_pct}% incoming damage for {mg["duration_sec"]}s, letting you survive return fire inside Nightmare duels.</li>
  </ul>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'Best Darkrai Build in PokéVersus (v{ver} Rework & Nightmare)',
        f'PokéVersus v{ver} Darkrai build for the v4.2 rework: Dark Pulse vs Dream Eater (30% heal), Nightmare 8s 1v1 Realm, Shadow Tag, best items & Team preset.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 4. /pokeversus/team-builder/ (F4 Zero-Storage URL-Shareable Team Builder)
# ---------------------------------------------------------------------------
def build_team_builder(d):
    ver = d['_meta']['client_version']
    c = d['counts']
    fams = sorted(d['families'], key=lambda x: (x['final_name'], x['name']))

    # Compact read-only JSON payload embedded in page (zero network requests, zero storage)
    tb_data = {
        'families': [
            {
                's': f['slug'],
                'fn': f['final_name'].replace('♀', ' (F)').replace('♂', ' (M)'),
                'r': f['role'],
                't': f['types'],
                'hp': f['hp'],
                'sp': f['speed'],
                'rg': f['range'],
                'm': f['megas'][0] if f['megas'] else '',
                'pts': f['unlock_points'],
            }
            for f in fams
        ],
        'items': [
            {
                'id': it['id'],
                'n': it['name'],
                'tier': it['tier'],
                'lv5': it['lv5_effect'],
            }
            for it in d['held_items']
        ],
        'type_chart': d['type_chart'],
        'presets': {
            'mewtwo-ranked': {
                'label': 'Mewtwo 3v3 Ranked',
                'mode': 'ranked3v3',
                'slots': [['mewtwo', 'orb'], ['mudkip', 'vest'], ['darkrai', 'balloon']],
            },
            'rayquaza-fog': {
                'label': 'Rayquaza Toxic Fog Trio',
                'mode': 'fog_trio',
                'slots': [['rayquaza', 'scarf'], ['arceus', 'orb'], ['treecko', 'belt']],
            },
            'mega-rayquaza-raid': {
                'label': 'Mega-Rayquaza Raid Counters',
                'mode': 'raid',
                'slots': [['lapras', 'belt'], ['mewtwo', 'orb'], ['ralts', 'lens']],
            },
            'darkrai-sniper': {
                'label': 'Darkrai Nightmare Ranked',
                'mode': 'ranked3v3',
                'slots': [['darkrai', 'balloon'], ['dratini', 'leftovers'], ['beldum', 'vest']],
            },
            'starter-trio': {
                'label': 'Day-1 Free Starter Trio',
                'mode': 'ranked3v3',
                'slots': [['treecko', 'belt'], ['fuecoco', 'leftovers'], ['mudkip', 'vest']],
            },
            'budget-ranked': {
                'label': 'Budget 5v5 / Ranked (Zero Legendaries)',
                'mode': 'big5v5',
                'slots': [['dratini', 'vest'], ['beldum', 'leftovers'], ['squirtle', 'belt']],
            },
        },
    }
    safe_json = json.dumps(tb_data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')

    webapp_ld = json.dumps({
        '@context': 'https://schema.org',
        '@type': 'WebApplication',
        'name': f'PokéVersus Team & Loadout Builder (v{ver})',
        'applicationCategory': 'GameApplication',
        'operatingSystem': 'Any (Web Browser)',
        'url': 'https://megabonk.org/pokeversus/team-builder/',
        'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
    }, ensure_ascii=False).replace('<', '\\u003c')

    preset_buttons = ''.join(
        f'<button type="button" class="pv-tb-preset" data-tb-preset="{escape(k)}">{escape(v["label"])}</button>'
        for k, v in tb_data['presets'].items()
    )

    slot_cards = []
    for idx, label in enumerate(['Slot 1 · Lead / Carry', 'Slot 2 · Frontline / Control', 'Slot 3 · Flex / Counter'], 1):
        slot_cards.append(
            f'<div class="pv-tb-slot" data-tb-slot="{idx}">'
            f'<h3>{label}</h3>'
            f'<div class="pv-filter-field"><label for="tb-mon-{idx}">Pokémon ({c["families"]} families)</label>'
            f'<select id="tb-mon-{idx}" data-tb-mon></select></div>'
            f'<div class="pv-filter-field"><label for="tb-item-{idx}">Held Item ({c["held_items"]} items)</label>'
            f'<select id="tb-item-{idx}" data-tb-item></select></div>'
            f'<div class="pv-tb-slot-stats" data-tb-slot-stats>Select a Pokémon and Held Item to view v{ver} stats.</div>'
            f'</div>'
        )

    faq_items = [
        (
            'How does the PokéVersus Team Builder share link work?',
            'Every time you pick a preset, Pokémon or held item, the local builder script encodes your team into the URL query string (?mode=...&s1=...&i1=...) and updates the share box. Click Copy Share Link to send your exact 3-slot lineup to friends or Discord—the tool itself writes nothing to cookies or localStorage (site-wide ads and analytics still operate as disclosed on our Privacy page).',
        ),
        (
            'Why does the builder block duplicate Pokémon across slots?',
            'Standard Ranked drafts and balanced 3v3/5v5 teams rely on unique species to cover multiple roles and type matchups. Picking the same Pokémon twice triggers a duplicate-slot warning and caps your team rating until you choose distinct picks.',
        ),
        (
            'Does the builder include v5.3 stats and the v5.0 Focus Sash rework?',
            f'Yes. All {c["families"]} playable families, {c["held_items"]} held items (including the reworked Focus Sash) and the 18-type effectiveness chart derive directly from the live v{ver} client snapshot.',
        ),
    ]

    media_cards = ''.join([
        _media_card(
            '/assets/pokeversus/v53-mewtwo-info',
            'Verify Mega slots before queuing',
            'Aim for at least two Mega-capable families in Ranked drafts so your squad always has a 7-second +25% damage spike ready.',
            'PokéVersus v5.3 Mewtwo Info screen highlighting dual Mega Evolution availability for Team Builder planning',
        ),
        _media_card(
            '/assets/pokeversus/v53-modes',
            'Tune teams for 3v3, 5v5 & Mega Raids',
            'Use the mode selector above to compare balanced 3v3 Ranked cores, fast Toxic Fog Trios and ranged Ice/Fairy Mega Raid counters.',
            'PokéVersus v5.3 Game Modes screen showing Ranked, Toxic Fog Trios and Gigantamax Raid options',
        ),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<script type="application/ld+json">{webapp_ld}</script>
<script id="pv-tb-data" type="application/json">{safe_json}</script>
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Interactive Tool · v{ver}</span>
  <h1>PokéVersus Team &amp; Loadout Builder (v{ver})</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Data: client v{ver} ({c["families"]} families · {c["held_items"]} held items · local URL-share tool)</p>
  <p class="pv-lead">Plan your 3v3 Ranked core, 5v5 squad, Toxic Fog Trio or Weekend Mega Raid counter team across all {c["families"]} families and {c["held_items"]} held items. Check role diversity, base-type coverage and shared weaknesses instantly, then copy a shareable URL.</p>
</header>

{_action_strip([
    ('/pokeversus/builds/mewtwo/', 'Mewtwo Build Guide →'),
    ('/pokeversus/builds/rayquaza/', 'Rayquaza & Mega Raid Guide'),
    ('/pokeversus/builds/darkrai/', 'Darkrai Rework Build'),
    ('/pokeversus/tier-list/', 'v5.3 Tier List'),
    ('/pokeversus/held-items/', 'All 16 Held Items'),
], dark=False)}

<section class="pv-guide-section" id="builder" data-pv-team-builder>
  <h2>Build &amp; share your 3-Pokémon core</h2>
  <div class="pv-tb-presets" aria-label="Quick team presets">{preset_buttons}</div>
  <div class="pv-filters">
    <div class="pv-filter-field">
      <label for="tb-mode">Target Mode</label>
      <select id="tb-mode" data-tb-mode>
        <option value="ranked3v3">3v3 Ranked Draft</option>
        <option value="big5v5">5v5 Core Trio (v5.2)</option>
        <option value="fog_trio">Toxic Fog Trios (v5.2)</option>
        <option value="raid">Weekend Mega Raid (3vBoss)</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label>&nbsp;</label>
      <button type="button" class="pv-reset-btn" data-tb-reset>Reset to Mewtwo Ranked</button>
    </div>
  </div>

  <div class="pv-tb-warn" data-tb-warn hidden role="alert"></div>
  <div class="pv-tb-slots">{"".join(slot_cards)}</div>

  <div class="pv-tb-summary" aria-live="polite">
    <div class="pv-tb-kpis">
      <div class="pv-tb-kpi"><span>Team Rating</span><strong data-tb-grade>S</strong></div>
      <div class="pv-tb-kpi"><span>Role Diversity</span><strong data-tb-roles>3 / 3 distinct</strong></div>
      <div class="pv-tb-kpi"><span>Avg Base HP</span><strong data-tb-hp>—</strong></div>
      <div class="pv-tb-kpi"><span>Avg Speed</span><strong data-tb-spd>—</strong></div>
    </div>
    <p class="loadout-summary" data-tb-coverage>Select three distinct Pokémon to inspect type coverage, shared weaknesses and unlock point budget.</p>
    <div class="pv-tb-share">
      <label class="sr-only" for="tb-share-url">Shareable build URL</label>
      <input id="tb-share-url" type="url" readonly data-tb-share-url value="https://megabonk.org/pokeversus/team-builder/?preset=mewtwo-ranked">
      <button type="button" data-tb-copy>Copy Share Link</button>
      <span class="pv-tb-share-status" data-tb-status role="status" aria-live="polite"></span>
    </div>
  </div>
</section>

<section class="pv-guide-section" id="preset-reference">
  <h2>Recommended v{ver} team presets</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Recommended PokéVersus v5.3 team presets">
    <table>
      <thead><tr><th>Preset</th><th>Lineup &amp; Held Items</th><th>Target Mode</th><th>Deep Guide</th></tr></thead>
      <tbody>
        <tr><td><strong>Mewtwo Ranked Core</strong></td><td>Mewtwo (Life Orb) + Swampert (Assault Vest) + Darkrai (Air Balloon)</td><td>3v3 Ranked</td><td><a href="/pokeversus/builds/mewtwo/">Mewtwo Build</a></td></tr>
        <tr><td><strong>Rayquaza Toxic Fog Trio</strong></td><td>Rayquaza (Choice Scarf) + Arceus (Life Orb) + Sceptile (Expert Belt)</td><td>Toxic Fog Trios</td><td><a href="/pokeversus/builds/rayquaza/">Rayquaza Build</a></td></tr>
        <tr><td><strong>Mega-Rayquaza Raid Counters</strong></td><td>Lapras (Expert Belt) + Mewtwo (Life Orb) + Gardevoir (Wide Lens)</td><td>Weekend Mega Raid</td><td><a href="/pokeversus/builds/rayquaza/#mega-raid">Mega-Rayquaza Raid</a></td></tr>
        <tr><td><strong>Darkrai Nightmare Control</strong></td><td>Darkrai (Air Balloon) + Dragonite (Leftovers) + Metagross (Assault Vest)</td><td>3v3 Ranked / Knockout</td><td><a href="/pokeversus/builds/darkrai/">Darkrai Build</a></td></tr>
        <tr><td><strong>Day-1 Free Starter Trio</strong></td><td>Sceptile (Expert Belt) + Skeledirge (Leftovers) + Swampert (Assault Vest)</td><td>New Accounts</td><td><a href="/pokeversus/starters/">All 27 Starters</a></td></tr>
      </tbody>
    </table>
  </div>
  <div class="pv-media-grid">{media_cards}</div>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'PokéVersus Team & Loadout Builder (v{ver} Shareable Tool)',
        f'Build and share 3v3 Ranked, 5v5, Toxic Fog Trio and Mega Raid teams across all {c["families"]} PokéVersus v{ver} families and {c["held_items"]} held items with URL presets.',
        body,
        faq_items,
    )
