"""Midgard Survivors deep entity pages & zero-storage interactive tools (SOP v3.142).

Builds 4 new high-intent pages matching calamityroblox.org benchmark depth:
  1. /midgard-survivors/build-planner/     (F5 zero-storage URL-shareable planner & formula calculator)
  2. /midgard-survivors/high-wizard-build/ (F2 High Wizard & Mage elemental reaction build guide)
  3. /midgard-survivors/super-novice-build/(F2 Super Novice v0.3.7.3 Clone Blade build guide)
  4. /midgard-survivors/mvp-bosses/        (F4/F5 Satan Morroc & all 24 MVP bosses searchable sprite directory)

Also exports shared UI builders (action bars, media grids, filter tables) reused by build_midgard_survivors.py.
"""
import json
from html import escape
from pathlib import Path
from build_pokebonk import table

ROOT = Path(__file__).resolve().parents[1]
P = '/midgard-survivors/'
UPDATED = '31 December 2026'
PATCH = 'Closed 15 Dec 2026 · Archived at Patch 0.3.7.3'


def load_tools_data():
    return json.loads((ROOT / 'data/midgard-tools-data.json').read_text(encoding='utf8'))


def safe_jsonld(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    return raw.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def next_bar(items):
    """4-6 tile above-the-fold next-step action bar with ?param= deep links."""
    links = []
    for i, (href, label) in enumerate(items):
        cls = ' class="mg-next-primary"' if i == 0 else ''
        links.append(f'<a{cls} href="{escape(href, quote=True)}">{escape(label)}</a>')
    return '<nav class="mg-next-bar" aria-label="Quick next steps">' + ''.join(links) + '</nav>'


def frame_fig(path, w, h, alt, caption='', eager=False):
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    cap = f'<figcaption>{escape(caption)}</figcaption>' if caption else ''
    return (
        f'<figure class="game-image"><a href="{escape(path, quote=True)}">'
        f'<img src="{escape(path, quote=True)}" width="{w}" height="{h}" {load} alt="{escape(alt, quote=True)}">'
        f'</a>{cap}</figure>'
    )


def media_grid(figures):
    return '<div class="mg-media-grid">' + ''.join(figures) + '</div>'


def faq_block(faqs):
    items = []
    entities = []
    for q, a in faqs:
        items.append(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>')
        entities.append({'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}})
    sec = '<section id="faq"><h2>Frequently asked questions</h2>' + ''.join(items) + '</section>'
    ld = '<script type="application/ld+json">' + safe_jsonld({
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': entities,
    }) + '</script>'
    return sec, ld


def classes_filter_block(data):
    """Interactive 12-class table with sprites, ?class= / ?role= deep link filter and planner CTAs."""
    rows = []
    for c in data['classes']:
        slug = c['id']
        role = c['role']
        links = [f'<a href="{P}build-planner/?preset={escape(c["preset_id"])}">Planner -></a>']
        if c['guide_url'] and '?class=' not in c['guide_url']:
            links.insert(0, f'<a href="{escape(c["guide_url"])}">Full guide -></a>')
        links.append(f'<a href="{P}equipment/?set={escape(c["recommended_set"])}">Farm set -></a>')
        entity = (
            f'<div class="mg-entity-cell">'
            f'<img class="mg-sprite" src="{escape(c["sprite"])}" width="48" height="106" loading="lazy" decoding="async" alt="{escape(c["short"])} pixel class sprite">'
            f'<div><strong>{escape(c["name"])}</strong><br><small>{escape(c["jobs"])}</small>'
            f'<div class="mg-row-links">{"".join(links)}</div></div></div>'
        )
        rows.append(
            f'<tr id="class-{escape(slug)}" data-slug="{escape(slug)}" data-role="{escape(role)}">'
            f'<td data-label="Class &amp; job paths">{entity}</td>'
            f'<td data-label="Primary scaling">{escape(c["scaling"])}</td>'
            f'<td data-label="Class Rule &amp; Patch 0.3.7.3 identity"><strong>{escape(c["class_rule"])}</strong>. {escape(c["summary"])}</td>'
            f'</tr>'
        )
    rows.append('<tr data-empty-row hidden><td colspan="3">No classes match your filter. Click Reset to show all 12 classes.</td></tr>')
    return (
        '<div data-mg-filter data-exact-param="class">'
        '<div class="mg-filter-bar" role="search" aria-label="Filter classes">'
        '<input type="search" data-filter-search placeholder="Search class, job, skill or passive..." aria-label="Search classes">'
        '<select data-filter-select="role" aria-label="Filter by role">'
        '<option value="all">All roles (12)</option>'
        '<option value="caster">Caster / Magic</option>'
        '<option value="melee">Melee / Bruiser</option>'
        '<option value="ranged">Ranged / Bow / Gun</option>'
        '<option value="support-caster">Aura / Song / Support</option>'
        '<option value="summoner">Summoner / Doram</option>'
        '<option value="hybrid">Hybrid (Super Novice / Druid)</option>'
        '</select>'
        '<button type="button" data-filter-reset>Reset</button>'
        '<span class="mg-filter-count" data-filter-count>Showing 12 of 12 entries</span>'
        '</div>'
        '<p class="mg-filter-banner" data-filter-banner hidden></p>'
        '<div class="table-wrap"><table><thead><tr>'
        '<th>Class &amp; job paths</th><th>Primary scaling</th><th>Class Rule &amp; Patch 0.3.7.3 identity</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div></div>'
    )


def sets_filter_block(data):
    """Interactive 16 legendary sets table with ?set= / ?map= / ?role= filter and planner/boss links."""
    rows = []
    for s in data['sets']:
        slug = s['id']
        map_csv = ','.join(s['map_tags'])
        links = [f'<a href="{P}build-planner/?set={escape(slug)}">Test in Planner -></a>']
        if s['boss_slugs']:
            links.append(f'<a href="{P}mvp-bosses/?boss={escape(s["boss_slugs"][0])}">Map MVP -></a>')
        name_cell = f'<strong>{escape(s["name"])}</strong><div class="mg-row-links">{"".join(links)}</div>'
        synergy = f'<strong>2pc:</strong> {escape(s["two_pc"])} <strong>4pc:</strong> {escape(s["four_pc"])} {escape(s["note"])}'
        rows.append(
            f'<tr id="set-{escape(slug)}" data-slug="{escape(slug)}" data-map="{escape(map_csv)}" data-role="{escape(s["role"])}">'
            f'<td data-label="Legendary set">{name_cell}</td>'
            f'<td data-label="Maps where it drops">{escape(s["maps"])}</td>'
            f'<td data-label="Key synergy (v0.3.7.3)">{synergy}</td>'
            f'</tr>'
        )
    rows.append('<tr data-empty-row hidden><td colspan="3">No legendary sets match your filter. Click Reset to show all 16 sets.</td></tr>')
    return (
        '<div data-mg-filter data-exact-param="set">'
        '<div class="mg-filter-bar" role="search" aria-label="Filter legendary sets">'
        '<input type="search" data-filter-search placeholder="Search set name, map or effect (e.g. Edge of Tyr, Clock Tower)..." aria-label="Search legendary sets">'
        '<select data-filter-select="role" aria-label="Filter by build type">'
        '<option value="all">All build types (16)</option>'
        '<option value="basic-attack">Basic Attack</option>'
        '<option value="caster">Caster / Magic</option>'
        '<option value="poise-boss">Poise / Boss Burst</option>'
        '<option value="status-dot">Poison / Burn / Bleed</option>'
        '<option value="defense-counter">Defense / Counter / Sustain</option>'
        '<option value="proc-autocast">Proc / Autocast</option>'
        '<option value="summon-utility">Summon / Utility</option>'
        '<option value="all-round">All-round Tower</option>'
        '</select>'
        '<select data-filter-select="map" aria-label="Filter by drop map">'
        '<option value="all">All 23 maps</option>'
        '<option value="payon">Payon Forest</option>'
        '<option value="orc-village">Orc Village</option>'
        '<option value="prontera-field">Prontera Field</option>'
        '<option value="cursed-abbey">Cursed Abbey</option>'
        '<option value="clock-tower">Clock Tower</option>'
        '<option value="turtle-island">Turtle Island</option>'
        '<option value="niflheim">Niflheim</option>'
        '<option value="glast-heim">Glast Heim</option>'
        '<option value="orc-dungeon">Orc Dungeon</option>'
        '<option value="mjolnir-dead-pit">Mjolnir Dead Pit</option>'
        '<option value="thanatos-tower">Thanatos Tower</option>'
        '<option value="thor-volcano">Thor Volcano</option>'
        '<option value="nameless-island">Nameless Island</option>'
        '<option value="pyramid">Pyramid</option>'
        '<option value="byalan-island">Byalan Island</option>'
        '<option value="bio-laboratory">Bio Laboratory</option>'
        '<option value="toy-factory">Toy Factory</option>'
        '<option value="juperos">Juperos</option>'
        '</select>'
        '<button type="button" data-filter-reset>Reset</button>'
        '<span class="mg-filter-count" data-filter-count>Showing 16 of 16 entries</span>'
        '</div>'
        '<p class="mg-filter-banner" data-filter-banner hidden></p>'
        '<div class="table-wrap"><table><thead><tr>'
        '<th>Legendary set</th><th>Maps where it drops</th><th>Key synergy (v0.3.7.3)</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div></div>'
    )


def sprite_badge(src, w, h, alt, label):
    return (
        f'<span class="mg-entity-cell">'
        f'<img class="mg-sprite" src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{escape(alt, quote=True)}">'
        f'<strong>{escape(label)}</strong></span>'
    )


def mvps_filter_block(data):
    """Searchable & sortable 24-MVP boss directory with pixel sprites, ?boss= / ?mechanic= / ?map= filter."""
    rows = []
    for idx, m in enumerate(data['mvps'], start=1):
        slug = m['id']
        mech_csv = ','.join(m['mechanic_tags'])
        links = []
        if m['set_slugs']:
            links.append(f'<a href="{P}equipment/?set={escape(m["set_slugs"][0])}">Map set -></a>')
        links.append(f'<a href="{P}build-planner/?mode=mvp-rush">Plan MVP build -></a>')
        boss_cell = (
            f'<div class="mg-entity-cell">'
            f'<img class="mg-boss-sprite" src="{escape(m["sprite"])}" width="72" height="72" loading="lazy" decoding="async" alt="{escape(m["name"])} MVP boss sprite">'
            f'<div><strong>{escape(m["name"])}</strong><br><small>{escape(m["card"])}</small>'
            f'<div class="mg-row-links">{"".join(links)}</div></div></div>'
        )
        rows.append(
            f'<tr id="boss-{escape(slug)}" data-slug="{escape(slug)}" data-order="{idx}" data-name="{escape(m["name"])}" data-mapname="{escape(m["map"])}" data-mechanic="{escape(mech_csv)}" data-map="{escape(m["map_slug"])}">'
            f'<td data-label="MVP Boss &amp; Card">{boss_cell}</td>'
            f'<td data-label="Encounter Map">{escape(m["map"])}</td>'
            f'<td data-label="Key Attacks &amp; Counter">{escape(m["summary"])} <strong>Counter:</strong> {escape(m["counter"])}</td>'
            f'</tr>'
        )
    rows.append('<tr data-empty-row hidden><td colspan="3">No MVP bosses match your filter. Click Reset to view all 24 MVPs.</td></tr>')
    return (
        '<div data-mg-filter data-exact-param="boss">'
        '<div class="mg-filter-bar" role="search" aria-label="Filter MVP bosses">'
        '<input type="search" data-filter-search placeholder="Search boss, map, card or warning (e.g. Satan Morroc, Meteor Storm, Kyrie)..." aria-label="Search MVP bosses">'
        '<select data-filter-select="mechanic" aria-label="Filter by arena mechanic">'
        '<option value="all">All mechanics (24 MVPs)</option>'
        '<option value="cover-pillar">Hide Behind Cover Pillar</option>'
        '<option value="safe-zone">Blue Protection Circle / Kyrie</option>'
        '<option value="hells-judgment">Hell\'s Judgment (1 HP + Orb)</option>'
        '<option value="light-dark">Light / Dark Pillar Match</option>'
        '<option value="frontal-guard">Frontal Guard (Flank Behind)</option>'
        '<option value="stop-move">Stop / Keep Moving Ring</option>'
        '<option value="runes">Ordered Runes Sequence</option>'
        '<option value="bubbles">Pop Countdown Bubbles</option>'
        '<option value="chasing-orb">Kite Chasing Orb into Boss</option>'
        '<option value="bombs-eggs">Destroy Bombs / Eggs</option>'
        '<option value="incarnations">Airborne Incarnations (Morroc)</option>'
        '</select>'
        '<select data-filter-sort aria-label="Sort MVP bosses">'
        '<option value="order:asc">Sort: Featured order</option>'
        '<option value="name:asc">Sort: Boss A–Z</option>'
        '<option value="name:desc">Sort: Boss Z–A</option>'
        '<option value="mapname:asc">Sort: Map A–Z</option>'
        '</select>'
        '<button type="button" data-filter-reset>Reset</button>'
        '<span class="mg-filter-count" data-filter-count>Showing 24 of 24 entries</span>'
        '</div>'
        '<p class="mg-filter-banner" data-filter-banner hidden></p>'
        '<div class="table-wrap"><table><thead><tr>'
        '<th>MVP Boss &amp; Card</th><th>Encounter Map</th><th>Key Attacks &amp; Counter</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div></div>'
    )


def build_all(render_fn, closure_banner):
    data = load_tools_data()

    # ---------- 1. BUILD PLANNER (/midgard-survivors/build-planner/) ----------
    preset_opts = ''.join(
        f'<option value="{escape(p["id"])}">{escape(p["name"])}</option>' for p in data['presets']
    )
    class_opts = ''.join(
        f'<option value="{escape(c["id"])}">{escape(c["name"])}</option>' for c in data['classes']
    )
    set_opts = ''.join(
        f'<option value="{escape(s["id"])}">{escape(s["name"])}</option>' for s in data['sets']
    )
    pact_checks = ''.join(
        f'<label class="mg-pact-opt"><input type="checkbox" value="{escape(p["id"])}">'
        f'<span><strong>{escape(p["name"])}</strong> (D{p["unlock"]}) — {escape(p["summary"])}</span></label>'
        for p in data['pacts']
    )
    planner_widget = (
        '<div class="mg-planner-grid" id="planner-app">'
        '<div class="mg-planner-controls">'
        '<div class="mg-field-grid">'
        f'<div class="mg-field full"><label for="mg-preset">Meta Preset (Patch 0.3.7.3)</label><select id="mg-preset">{preset_opts}</select></div>'
        f'<div class="mg-field"><label for="mg-class">Base Class &amp; Job Line</label><select id="mg-class">{class_opts}</select></div>'
        f'<div class="mg-field"><label for="mg-set">Primary Legendary Set</label><select id="mg-set">{set_opts}</select></div>'
        '<div class="mg-field"><label for="mg-mode">Target Endgame Mode</label>'
        '<select id="mg-mode">'
        '<option value="endless-tower">Endless Tower / Tower of Hel</option>'
        '<option value="mvp-rush">MVP Rush (Hell 10+)</option>'
        '<option value="horde-mode">Horde Mode (Hell 15+)</option>'
        '<option value="endless-30">Endless 30:00 (Satan Morroc)</option>'
        '</select></div>'
        '<div class="mg-field"><label for="mg-normal-lv">Normal Skill Lv Before EX (5–25)</label><input id="mg-normal-lv" type="number" min="5" max="25" value="7"></div>'
        '<div class="mg-field"><label for="mg-card-pct">Owned-Skill Autocast Card % (0–50)</label><input id="mg-card-pct" type="number" min="0" max="50" step="0.5" value="6"></div>'
        '<div class="mg-field"><label for="mg-stacks">Wizard Reaction Boss Stacks (0–200)</label><input id="mg-stacks" type="number" min="0" max="200" value="120"></div>'
        '<div class="mg-field"><label for="mg-afflictions">Active Afflictions for Agony (0–3)</label><input id="mg-afflictions" type="number" min="0" max="3" value="2"></div>'
        '<div class="mg-field"><label for="mg-free-slots">Free Attack Slots (Devotion/Solitude)</label><input id="mg-free-slots" type="number" min="0" max="5" value="0"></div>'
        '<div class="mg-field"><label for="mg-star-pct">Star Potential +% All Stats (Cap 60%)</label><input id="mg-star-pct" type="number" min="0" max="120" value="55"></div>'
        '<div class="mg-field"><label for="mg-base-cd">Base Skill Cooldown (s)</label><input id="mg-base-cd" type="number" min="0.2" max="30" step="0.1" value="3.0"></div>'
        '<div class="mg-field"><label for="mg-haste">Total Haste Bonus (e.g. 0.45 = +45%)</label><input id="mg-haste" type="number" min="0" max="5" step="0.05" value="0.45"></div>'
        '</div>'
        '<p><strong>Gray’s Pacts (Select up to 3 across all tabs):</strong></p>'
        f'<div class="mg-pacts-grid" id="mg-pacts">{pact_checks}</div>'
        '<div class="mg-planner-btns">'
        '<button type="button" class="mg-btn-share" id="mg-btn-share">Copy Share Link</button>'
        '<button type="button" class="mg-btn-reset" id="mg-btn-reset">Reset Preset</button>'
        '</div>'
        '<p class="mg-share-status" id="mg-share-status" aria-live="polite"></p>'
        '</div>'
        '<aside class="mg-planner-out" aria-label="Live Patch 0.3.7.3 build calculation">'
        '<div class="mg-out-head">'
        '<img id="mg-out-sprite" class="mg-loadout-sprite" src="/assets/midgard-survivors/sprites/class-mage.webp" width="51" height="104" alt="Selected Midgard Survivors class sprite">'
        '<div><h3 id="mg-out-title">Mage (High Wizard / Professor)</h3><p id="mg-out-subtitle">Diabolus: Arcane · 3/3 Pacts</p></div>'
        '</div>'
        '<div class="mg-kpis" id="mg-out-kpis"></div>'
        '<ul class="mg-alerts" id="mg-out-alerts"></ul>'
        '<div class="mg-kv" id="mg-out-math"></div>'
        '<div class="mg-out-links" id="mg-out-links"></div>'
        '</aside>'
        '</div>'
        '<script id="mg-planner-data" type="application/json">' + safe_jsonld(data) + '</script>'
    )
    planner_presets_table = table(
        ['Preset build (Patch 0.3.7.3)', 'Class & Legendary Set', '3 Gray Pacts', 'Direct planner link'],
        [
            [
                p['name'],
                f'{next(c["short"] for c in data["classes"] if c["id"] == p["class_id"])} · {next(s["name"] for s in data["sets"] if s["id"] == p["set_id"])}',
                ', '.join(next(x['name'] for x in data['pacts'] if x['id'] == pid) for pid in p['pacts']),
                f'<a href="{P}build-planner/?preset={escape(p["id"])}">Load preset -></a>',
            ]
            for p in data['presets']
        ],
    )
    planner_formulas_table = table(
        ['Formula / Cap (Patch 0.3.7.3)', 'Exact math', 'Worked example'],
        [
            ['EX Evolution Level Inheritance (Standard Tier)', 'EX Lv = Normal Lv - 4 (+10% EX base for first 5 extra levels, +5% next 140, +2.5% after; skill-specific rows can vary)', 'Normal Lv 7 -> EX Lv 3 (+20%); Normal Lv 11 -> EX Lv 7 (+55%: 5x10% + 1x5%). Normal base is replaced, not added.'],
            ['Owned-Skill Autocast Card Multiplier', '×(1 + 6 × card proc chance)', 'Valkyrie Reginleif 6% card multiplies your own Magnus Exorcismus by ×1.36.'],
            ['Wizard Elemental Reaction Resonance', '+6% per reaction within 4s (20 mob cap / 200 boss cap)', '120 boss stacks = ×8.20 reaction damage; full 200 boss stacks = +1,200% (×13.00).'],
            ['Cooldown Haste Formula', 'Final CD = Base CD ÷ (1 + Total Haste)', '3.0s skill with 0.50 Haste (incl. Pact of Devotion) drops to 2.00s.'],
            ['Punish + Poise Break Multiplier (v0.3.5)', '×4.00 Punish × 1.30 Stagger Break = ×5.20', 'Applies to Shield Chain EX, Blitz Beat, Imperial Guard wave & Druid/Karnos skills.'],
            ['Star Potential +% All Stats Cap', 'Capped at +60% on Star Potential & 5-Star all-stat awakenings only', 'Einherjar bonuses, item-innate all-stats % (Pipe, Angel\'s Kiss) and single-stat % stack uncapped above 60%.'],
        ],
    )
    planner_faqs = [
        ('Does this Build Planner store data or require a game account?', 'No. All calculations run locally in your browser with zero accounts, zero cookies, zero localStorage and zero API calls (switching classes only loads same-origin static sprite images). Clicking Copy Share Link encodes your exact setup into URL query parameters so you can bookmark or share it directly.'),
        ('Why does selecting Pact of the Elements on High Wizard trigger a warning?', 'In Patch 0.3.6–0.3.7.3, Pact of the Elements enables reactions for non-Wizard classes, but its procs and Plagiarism copies cannot build Wizard\'s 20/200-stack Elemental Resonance bonus. High Wizard gets much higher output from Pact of Affinity, Glacial Pact and Pact of Agony.'),
        ('Can I link directly to a specific class or legendary set in the planner?', 'Yes. Pass ?preset=high-wizard-reaction, ?class=super-novice, ?set=edge-of-tyr or ?pacts=might,blood,agony in the URL and the planner loads that setup immediately.'),
        ('Why did the official midgardsurvivors.com/build/ link stop working?', 'nearQ closed Midgard Survivors on 15 December 2026 at the copyright holder\'s request, redirecting /build/ and /play/ to the closure notice. This local Patch 0.3.7.3 calculator preserves build planning and formula checks for archived reference.'),
    ]
    planner_faq_html, planner_faq_ld = faq_block(planner_faqs)
    render_fn(
        'build-planner/',
        'Midgard Survivors Build Planner & Calculator (v0.3.7.3)',
        'Zero-storage Midgard Survivors Patch 0.3.7.3 Build Planner: 12 classes, 16 sets, 21 Gray Pacts, EX levels, autocast multipliers & shareable URLs.',
        'Pick one of the 8 Patch 0.3.7.3 meta presets below or customize your class, legendary set and up to 3 Gray Pacts to calculate exact EX evolution levels, autocast card multipliers, Wizard reaction stacks and Star Potential +60% cap warnings — then copy a zero-storage shareable URL.',
        [
            ('planner', 'Interactive Patch 0.3.7.3 Build Planner',
             next_bar([
                 (f'{P}high-wizard-build/', 'High Wizard Deep Guide ->'),
                 (f'{P}super-novice-build/', 'Super Novice Clone Blade ->'),
                 (f'{P}equipment/', 'Filter 16 Legendary Sets ->'),
                 (f'{P}mvp-bosses/', '24 MVP Boss Counters ->'),
                 (f'{P}builds/', 'All 12 Classes Table ->'),
             ])
             + planner_widget),
            ('presets', '8 verified Patch 0.3.7.3 meta presets (one-click load)',
             '<p>Every preset below loads straight into the calculator via <code>?preset=</code> and links to its exact drop map and MVP counter:</p>'
             + planner_presets_table),
            ('formulas', 'Exact Patch 0.3.7.3 scaling formulas verified in this tool',
             '<p>The calculator evaluates the documented Patch 0.3.5–0.3.7.3 rules rather than guesswork DPS estimates. Use the table below to verify each formula against your in-game Training Ground report:</p>'
             + planner_formulas_table
             + media_grid([
                 frame_fig('/assets/midgard-survivors/frames/knight-skill-pick.webp', 880, 495,
                           'Midgard Survivors Knight skill selection UI showing Charge Attack, Spear Boomerang, Peco Peco Ride and Auto Counter',
                           'In-run job skill & passive selection screen (Charge Attack, Spear Boomerang, Peco Peco Ride, Auto Counter).'),
                 frame_fig('/assets/midgard-survivors/frames/high-mage-stagger.webp', 880, 495,
                           'Midgard Survivors reborn High Mage triggering Staggered Poise break on MVP Baphomet in Hell 6',
                           'High Mage Hell 6 MVP Stagger break showing Quagmire EX and Elemental Combo on the damage meter.'),
             ])),
            ('faq-wrap', 'Planner & formula FAQ', planner_faq_html.replace('<section id="faq"><h2>Frequently asked questions</h2>', '').replace('</section>', '')),
        ],
        fmt='other',
        og_stem='frames/wizard-aoe',
        load_tools=True,
        extra_ld='',
        faq_section_id='faq',
    )

    # ---------- 2. HIGH WIZARD BUILD (/midgard-survivors/high-wizard-build/) ----------
    hw_loadout = (
        '<div class="mg-loadout loadout">'
        '<div class="mg-loadout-head">'
        '<img class="mg-loadout-sprite" src="/assets/midgard-survivors/sprites/class-mage.webp" width="51" height="104" alt="Midgard Survivors Mage and High Wizard pixel character sprite">'
        '<div><h3>High Wizard Elemental Reaction Loadout (Patch 0.3.7.3)</h3>'
        '<p>Base stats: HP 100 · Speed 4.2 · Armor 0 · ASPD 136 · Starting skill: Fire Bolt · Class Rule: Boundless Magic (+500% area)</p></div>'
        '</div>'
        '<div class="mg-loadout-slots">'
        '<div class="mg-slot"><span>Core EX Skills</span><strong>Meteor Storm EX · Storm Gust EX · Lord of Vermilion EX · Quagmire EX</strong></div>'
        '<div class="mg-slot"><span>Primary Sets</span><strong>Diabolus: Arcane (4pc) or Tears of Freya / Flames of Ifrit</strong></div>'
        '<div class="mg-slot"><span>3 Gray Pacts</span><strong>Pact of Affinity · Glacial Pact · Pact of Agony</strong></div>'
        '<div class="mg-slot"><span>Key Stat Rules</span><strong>Uncapped Skill INT · Half-Crit Boss Burns · <=4s Reaction Loop</strong></div>'
        '</div>'
        '<div class="mg-loadout-cta">'
        f'<a class="mg-cta-gold" href="{P}build-planner/?preset=high-wizard-reaction">Edit this exact High Wizard build in Planner -></a>'
        f'<a href="{P}equipment/?set=diabolus-arcane">Farm Diabolus: Arcane -></a>'
        f'<a href="{P}mvp-bosses/?boss=baphomet">MVP Stagger Counters -></a>'
        '</div></div>'
    )
    hw_farm_targets = table(
        ['Gear / Target Entity', 'Drop Map & Boss', 'Why High Wizard Farms It'],
        [
            [sprite_badge('/assets/midgard-survivors/sprites/item-brisingamen.webp', 24, 24, 'Brisingamen accessory pixel icon', 'Diabolus: Arcane (4pc)'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-lord-of-death.webp', 72, 72, 'Lord of the Dead MVP sprite for Diabolus Arcane farm', 'Turtle Island & Niflheim'),
             f'Primary caster set for High Wizard reactions (<a href="{P}equipment/?set=diabolus-arcane">filter set -></a> · <a href="{P}mvp-bosses/?boss=lord-of-death">counter boss -></a>).'],
            [sprite_badge('/assets/midgard-survivors/sprites/item-ring.webp', 24, 24, 'Ring equipment pixel icon', 'Tears of Freya (4pc)'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-owl-baron.webp', 72, 72, 'Owl Baron MVP sprite for Clock Tower farm', 'Clock Tower & Rachel Sanctuary'),
             f'Smooth recharge uptime to keep reaction intervals under 4 seconds (<a href="{P}equipment/?set=tears-of-freya">filter set -></a> · <a href="{P}mvp-bosses/?boss=owl-baron">counter Owl Baron -></a>).'],
            [sprite_badge('/assets/midgard-survivors/sprites/item-osiris-ankh.webp', 24, 24, 'Osiris Ankh relic pixel icon', 'Flames of Ifrit (4pc)'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-orc-lord.webp', 72, 72, 'Orc Lord MVP sprite for Flames of Ifrit farm', 'Orc Dungeon & Thor Volcano'),
             f'Triggers 6s burn bursts every 10 Heat; scales with v0.3.5 half-crit boss burns (<a href="{P}equipment/?set=flames-of-ifrit">filter set -></a>).'],
            [sprite_badge('/assets/midgard-survivors/sprites/item-chain-mail.webp', 24, 24, 'Armor pixel icon for Alice Armor card slot', 'Alice Armor & Kiel D-01'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-dark-lord.webp', 72, 72, 'Dark Lord MVP sprite for Glast Heim boss fight', 'Map Album & Kiel Hyre'),
             'Alice Armor cuts boss/MVP damage by 15%; Kiel D-01 Headgear adds +15% skill damage and -12% cooldown.'],
        ],
    )
    hw_evo_table = table(
        ['Base Skill (Lv 5+)', 'Required Passive', 'Evolved EX Skill', 'Role in High Wizard Reaction Loop'],
        [
            ['Meteor Storm', 'Soul Drain', 'Meteor Storm EX', 'Primary Fire trigger & boss burn carrier (gains half your crit on elites/bosses/MVPs since v0.3.5).'],
            ['Storm Gust', 'Increase SP Recovery / Wizard pool', 'Storm Gust EX', 'Water/Freeze screen clear; pairs with Pact of Affinity (+50% Wind vs Frozen) & Glacial Pact.'],
            ['Lord of Vermilion', 'Soul Drain', 'Lord of Vermilion EX', 'Wide Wind detonation against frozen packs; refreshes the 4-second elemental reaction timer across the arena.'],
            ['Jupitel Thunder', 'Soul Drain', 'Jupitel Thunder EX', 'Fast single-target Wind hits to sustain boss reaction stacks during MVP dashes.'],
            ['Gravitation Field', 'Mystical Amplification', 'Gravitation Field EX', 'Sustained High Wizard AoE control boosted by Boundless Magic (+500% area cap).'],
            ['Cold Bolt / Fire Bolt', 'Increase SP Recovery', 'Cold Bolt EX / Fire Bolt EX', 'Early leveling triggers (Base Lv 1–19) that feed rapid elemental reactions before Lv 20 job change.'],
            ['Energy Coat', 'Increase SP Recovery', 'Energy Coat EX', 'Essential survival barrier (remember: 65% of MVP arena mechanics still bypass shields).'],
        ],
    )
    hw_progression_table = table(
        ['Run Stage', 'Skill & Upgrade Priority', 'Pacts / Gear Focus', 'Common Mistake to Avoid'],
        [
            ['Base Lv 1–19 (High Mage)', 'Fire Bolt + Cold Bolt + Thunder Storm + Increase SP Recovery + Energy Coat', 'Start with 2pc/4pc Diabolus: Arcane or Tears of Freya; equip Kiel D-01 Headgear (-12% CD) if owned.', 'Taking only one element early slows clearing and delays reaction stacks.'],
            ['Base Lv 20 Job Change', 'Reborn runs pick High Wizard directly (Meteor Storm start); pre-rebirth picks Wizard (Storm Gust start).', 'Evolve main spells past Normal Lv 5 (Lv 7 -> EX Lv 3) so extra levels carry into EX base.', 'Expecting a second promotion later in the run — Ymir Rebirth replaces Wizard with High Wizard at Lv 20.'],
            ['Mid-Run & 30:00 Endless', 'Lock in 3 elements (Fire + Water + Wind) + Soul Drain + Mystical Amplification; keep reaction gaps <=4s.', 'Keep Star Potential +% all stats <=60% and stack raw INT / Recharge / Area.', 'Equipping Pact of the Elements on High Wizard (wastes a pact slot and adds 0 resonance stacks).'],
            ['MVP Rush / Endless Tower', 'Layer Quagmire EX + Meteor Storm EX + Lord of Vermilion EX to build toward 200 boss stacks (+1,200%).', 'Swap to Flames of Ifrit 4pc for burn-focused MVP Rush or keep Diabolus: Arcane + Alice Armor (-15% boss dmg).', 'Face-tanking MVP arena warnings behind Energy Coat (65% pierces barriers).'],
        ],
    )
    hw_faqs = [
        ('How fast do I need to trigger elemental reactions on High Wizard?', 'Trigger a new elemental reaction on the same target within 4 seconds or less. Each reaction adds +6% to subsequent reactions on that enemy, capping at 20 stacks (+120%) on regular mobs and 200 stacks (+1,200% / x13.00) on bosses and MVPs.'),
        ('Should High Wizard use Pact of the Elements?', 'No. Patch 0.3.6–0.3.7.3 explicitly prevents Pact of the Elements and Plagiarism copies from building Wizard Elemental Resonance stacks. Pick Pact of Affinity (+50% elemental advantage), Glacial Pact (+20% vs controlled enemies) and Pact of Agony (up to x1.36) instead.'),
        ('High Wizard vs Professor — which Mage job is better in Patch 0.3.7.3?', 'Pick High Wizard for massive +500% Boundless Magic area coverage, Meteor Storm EX burns and 200-stack MVP Elemental Resonance. Pick Professor (Sage line) when you prefer faster layered ground zones (Heaven\'s Drive EX, Volcano, Spider Web) and multicast.'),
        ('Where do I farm High Wizard legendary sets?', 'Farm Turtle Island or Niflheim for Diabolus: Arcane, Clock Tower or Rachel Sanctuary for Tears of Freya, and Orc Dungeon or Thor Volcano for Flames of Ifrit. Surviving to 30:00 in Endless guarantees one missing piece from that map\'s set pool.'),
        ('Does INT still suffer a soft cap on High Wizard spells?', 'Not for your own skills. Since Patch 0.3.5, your own skills read 100% of INT past the attribute cap; only basic attacks, card procs, burns and bleeds take half value past the cap.'),
    ]
    hw_faq_html, hw_faq_ld = faq_block(hw_faqs)
    render_fn(
        'high-wizard-build/',
        'Midgard Survivors High Wizard & Mage Build (v0.3.7.3)',
        'Patch 0.3.7.3 High Wizard & Mage build guide: 4s elemental reactions (200 boss stacks / +1,200%), Boundless Magic +500% area, EX paths & sets.',
        'Build High Wizard around triggering Fire, Water and Wind elemental reactions on the same target at intervals of 4 seconds or less to ramp up to 200 stacks (+1,200%) on MVPs. Pair Diabolus: Arcane with Pact of Affinity, Glacial Pact and Pact of Agony — never Pact of the Elements.',
        [
            ('loadout', 'Best High Wizard Build at a Glance (Patch 0.3.7.3)',
             next_bar([
                 (f'{P}build-planner/?preset=high-wizard-reaction', 'Open in Build Planner ->'),
                 (f'{P}equipment/?set=diabolus-arcane', 'Farm Diabolus: Arcane ->'),
                 (f'{P}equipment/?set=tears-of-freya', 'Farm Tears of Freya ->'),
                 (f'{P}mvp-bosses/?boss=baphomet', 'Counter Baphomet & MVPs ->'),
                 (f'{P}builds/?class=mage', 'Compare All 12 Classes ->'),
             ])
             + hw_loadout
             + media_grid([
                 frame_fig('/assets/midgard-survivors/frames/wizard-aoe.webp', 960, 540,
                           'Midgard Survivors High Wizard casting overlapping Storm Gust and elemental AoE spells in Prontera Field',
                           'Boundless Magic (+500% area cap) covering Prontera Field with overlapping Storm Gust and fire/lightning AoE.', eager=True),
                 frame_fig('/assets/midgard-survivors/frames/high-mage-stagger.webp', 880, 495,
                           'Midgard Survivors reborn High Mage triggering Staggered Poise break on MVP Baphomet in Hell 6',
                           'Reborn High Mage (Hell 6 Baphomet) showing 196.5M/s DPS led by Quagmire EX (71.6B) and Elemental Combo (59.2B).'),
             ])),
            ('reactions', 'How the 4-second Elemental Resonance & Boundless Magic loop works',
             '<p>Two rules separate an average Mage run from a leaderboard High Wizard build in Patch 0.3.7.3:</p>'
             '<ul>'
             '<li><strong>Elemental Resonance stacking (<=4s interval):</strong> every reaction triggered on the same monster adds <strong>+6%</strong> to all subsequent reactions on that enemy. Regular monsters cap at <strong>20 stacks (+120% / x2.20)</strong> while bosses and MVPs cap at <strong>200 stacks (+1,200% / x13.00)</strong>.</li>'
             '<li><strong>Boundless Magic (+500% area):</strong> High Wizard\'s class rule lifts area scaling to +500%, letting Storm Gust EX, Meteor Storm EX and Lord of Vermilion EX overlap across entire boss arenas.</li>'
             '<li><strong>Uncapped skill INT &amp; half-crit boss burns (v0.3.5):</strong> your own spell hits take 100% of INT past the stat cap, and fire burns (Meteor Storm / Flames of Ifrit) now inherit half your critical chance and damage against elites, bosses and MVPs.</li>'
             '<li><strong>Critical Pact trap:</strong> <em>Pact of the Elements</em> and <em>Plagiarism</em> skill copies cannot generate Wizard Resonance stacks. Leave Pact of the Elements for non-Mage classes and equip <strong>Pact of Affinity</strong> (+50% Wind vs Frozen / Fire vs Petrified), <strong>Glacial Pact</strong> (+20% vs controlled targets) and <strong>Pact of Agony</strong> (up to x1.36).</li>'
             '</ul>'
             + hw_farm_targets),
            ('evolutions', 'High Wizard skill pool & EX evolution table',
             '<p>Evolving a skill requires Normal Lv 5+ plus owning its required passive (passive Lv 1 is enough). Any levels past Lv 5 carry straight into EX levels (<code>EX Lv = Normal Lv - 4</code>; test your numbers in the <a href="/midgard-survivors/build-planner/?preset=high-wizard-reaction">Build Planner</a>).</p>'
             + hw_evo_table),
            ('progression', 'Level 1 to Endless Tower progression & gear swaps',
             '<p>Complete your initial <strong>Ymir Rebirth</strong> (Class Lv 30 + 4 Ymir Fragments) as soon as possible so future runs start as High Mage with +2 all stats, an extra passive slot, an extra starting legendary slot, and direct Lv 20 promotion into <strong>High Wizard</strong> (Meteor Storm start) or <strong>Professor</strong> (Spider Web start).</p>'
             + hw_progression_table),
            ('faq-wrap', 'High Wizard FAQ', hw_faq_html.replace('<section id="faq"><h2>Frequently asked questions</h2>', '').replace('</section>', '')),
        ],
        fmt='build',
        og_stem='frames/wizard-aoe',
        load_tools=False,
        extra_ld='',
        faq_section_id='faq',
    )

    # ---------- 3. SUPER NOVICE BUILD (/midgard-survivors/super-novice-build/) ----------
    sn_loadout = (
        '<div class="mg-loadout loadout">'
        '<div class="mg-loadout-head">'
        '<img class="mg-loadout-sprite" src="/assets/midgard-survivors/sprites/class-super-novice.webp" width="48" height="107" alt="Midgard Survivors Super Novice pixel character sprite">'
        '<div><h3>Super Novice Clone Blade &amp; Crit-Bleed Loadout (Patch 0.3.7.3)</h3>'
        '<p>Base stats: HP 150 · Speed 4.6 · Armor 2 · ASPD 150 · Unlock: 25,000 Zeny · Skips initial Ymir Rebirth (built-in +2 stats &amp; Lv 50 cap)</p></div>'
        '</div>'
        '<div class="mg-loadout-slots">'
        '<div class="mg-slot"><span>Core Skills (6 Active)</span><strong>Bash EX · Mirror Image EX · Tornado Kick EX · Double Strafe / Magnum Break</strong></div>'
        '<div class="mg-slot"><span>0.3.7.3 Free Passives</span><strong>Blessing · Increase AGI · Improve Concentration · Ninja Aura</strong></div>'
        '<div class="mg-slot"><span>Primary Sets</span><strong>Edge of Tyr (2pc/4pc) or Bloody Oath (Bleed) + Clone Blade</strong></div>'
        '<div class="mg-slot"><span>3 Gray Pacts</span><strong>Pact of Might · Blood Pact · Pact of Agony (or Pact of Fury)</strong></div>'
        '</div>'
        '<div class="mg-loadout-cta">'
        f'<a class="mg-cta-gold" href="{P}build-planner/?preset=super-novice-clone">Edit Super Novice build in Planner -></a>'
        f'<a href="{P}equipment/?set=edge-of-tyr">Farm Edge of Tyr -></a>'
        f'<a href="{P}equipment/?set=bloody-oath">Farm Bloody Oath -></a>'
        '</div></div>'
    )
    sn_farm_targets = table(
        ['Equipment / Target Entity', 'Drop Map & MVP', 'Super Novice Synergy (Patch 0.3.7.3)'],
        [
            [sprite_badge('/assets/midgard-survivors/sprites/item-sword.webp', 24, 24, 'Sword weapon pixel icon for Edge of Tyr', 'Edge of Tyr (2pc/4pc)'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-eddga.webp', 72, 72, 'Eddga MVP sprite for Payon Edge of Tyr farm', 'Payon Forest & Orc Village'),
             f'2pc adds +50% basic dmg + spear every 6th hit; 4pc jumps to x2.8 basic dmg + 3 spear lines (<a href="{P}equipment/?set=edge-of-tyr">filter set -></a>).'],
            [sprite_badge('/assets/midgard-survivors/sprites/item-shield.webp', 24, 24, 'Shield equipment pixel icon for Bloody Oath', 'Bloody Oath (4pc)'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-dark-lord.webp', 72, 72, 'Dark Lord MVP sprite for Bloody Oath farm', 'Orc Dungeon, Glast Heim & Amatsu'),
             f'High bleed-burst scaling paired with Blood Pact and Bash EX (<a href="{P}equipment/?set=bloody-oath">filter set -></a>).'],
            [sprite_badge('/assets/midgard-survivors/sprites/item-oridecon.webp', 24, 24, 'Oridecon refining ore pixel icon', 'Flame Rings (4pc)'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-osiris.webp', 72, 72, 'Osiris MVP sprite for Pyramid Flame Rings farm', 'Pyramid & Nameless Island'),
             f'Separate x1.8 proc-damage multiplier for high-ASPD card autocast Super Novice runs (<a href="{P}equipment/?set=flame-rings">filter set -></a>).'],
            [sprite_badge('/assets/midgard-survivors/sprites/item-dish-rice-cake.webp', 24, 24, 'Chef dish pixel icon for Super Novice buffs', 'Clone Blade + Buff Dishes'),
             sprite_badge('/assets/midgard-survivors/sprites/mvp-baphomet.webp', 72, 72, 'Baphomet MVP sprite for Prontera Field', 'Prontera Field & Endless Tower'),
             'Clone Blade casts your equipped EX skills at full level; passive Blessing & Increase AGI keep all active slots open.'],
        ],
    )
    sn_pools_table = table(
        ['Source Base Class', 'Selectable Active Skills (Pick up to 6 total)', 'Selectable Passives (Pick up to 6 total)'],
        [
            ['Swordsman', 'Bash, Magnum Break, Endure, First Aid', 'Sword Mastery (evolves Bash EX), Shield Mastery (Magnum Break EX / Endure EX)'],
            ['Thief', 'Envenom, Throw Stone, Steal, First Aid', 'Double Attack (Envenom EX), Improve Dodge (50% Shadow Flee cap)'],
            ['Acolyte', 'Holy Light, Heal, Signum Crucis, Ruwach (Blessing & Increase AGI moved to passives in 0.3.7.3)', 'Judgment of Asgard (Holy Light EX) + passive Blessing / Increase AGI'],
            ['Archer', 'Double Strafe, Arrow Shower, Charge Arrow (Improve Concentration moved to passive in 0.3.7.3)', 'Owl\'s Eye, Vulture\'s Eye + passive Improve Concentration'],
            ['Ninja', 'Throw Shuriken, Throw Huuma Shuriken, Flaming Petals, Mirror Image (Ninja Aura passive in 0.3.7.3)', 'Shuriken Training, Ninja Mastery, Cicada Skin Shed (Mirror Image EX)'],
            ['Taekwon Kid', 'Tornado Kick, Heel Drop, Flying Side Kick, Mild Wind', 'Sprint, Kihop, Taekwon Mission (note: streak applies to kicks only on Super Novice)'],
            ['Mage', 'Fire Bolt, Cold Bolt, Soul Strike, Fire Wall, Thunder Storm, Energy Coat, Stone Curse', 'Increase SP Recovery (evolves Bolts/Energy Coat), Spell Breaker'],
            ['Merchant', 'Mammonite, Cart Revolution, Loud Exclamation', 'Discount, Overcharge (Mammonite EX), Pushcart (Cart Revolution EX)'],
            ['Gunslinger', 'Tracking, Desperado, Spread Attack, Gatling Fever', 'Adjustment (15–40% DR + 3.7m knockback), Single Action, Snake Eye, Chain Action, Coin Flip'],
        ],
    )
    sn_variants_table = table(
        ['Super Novice Archetype', 'Core Active + Passive Pairings', 'Target Legendary Set', 'Best Mode & Why'],
        [
            ['Clone Blade Hybrid (0.3.7.3)', 'Bash EX + Mirror Image EX + Magnum Break EX + Sword Mastery + Cicada Skin Shed + Adjustment', 'Edge of Tyr 4pc (Payon / Orc Village)', 'All-round Hell & Tower — Patch 0.3.7.3 Clone Blade casts your equipped skills at your full skill level.'],
            ['High Crit Bleed Bash (Hell 4–8)', 'Bash EX + Mirror Image EX + Tornado Kick EX + Blood Pact + Pact of Might + Pact of Agony', 'Bloody Oath 4pc (Orc Dungeon / Glast Heim / Amatsu) or Edge of Tyr 2pc', 'Fast MVP melt — stacks rapid crit bleeds while Mirror Image EX and Adjustment protect against chip hits.'],
            ['Autocast Proc / Card Carrier', 'Double Attack + High ASPD basics + Flame Rings 4pc + Pact of the Echo + Pact of Overload', 'Flame Rings 4pc (Pyramid / Nameless Island)', 'Dense wave clear — scales card autocasts by x1.8 (Flame Rings) plus +60% frequency and +90% proc power.'],
        ],
    )
    sn_faqs = [
        ('What changed for Super Novice in Patch 0.3.7.3?', 'Two major upgrades landed in Patch 0.3.7.3: first, Clone Blade now casts your own equipped active skills at your current skill level; second, Blessing, Increase AGI, Improve Concentration and Ninja Aura became passives that no longer consume active skill slots.'),
        ('Does Super Novice need to do the initial Ymir Rebirth?', 'No. Super Novice skips the initial Ymir Rebirth automatically, starting with the built-in +2 starting-stat bonus, Class Lv 50 cap and extra starting legendary allowance. At Class Lv 50 you enter numbered Rebirth ranks directly.'),
        ('Why didn\'t Taekwon Mission multiply my Bash damage on Super Novice?', 'By design, when selected in Super Novice\'s cross-class pool, Taekwon Mission\'s streak bonus applies only to Taekwon kick skills (such as Tornado Kick EX) and does not multiply swords, spells or guns.'),
        ('Can Super Novice stack unlimited Plagiarism damage buffs?', 'No. Super Novice shares the 2-copy damage-multiplier cap in Plagiarism 2.0, and Patch 0.3.7.3 confirmed that copied A Poem of Bragi or Assassin Cross of Sunset count toward that 2-multiplier limit.'),
        ('How do I unlock Super Novice?', 'Purchase Super Novice for 25,000 Zeny in character selection. Before launching a run, customize up to 6 active skills and 6 passives across the 9 base-class pools (avoid conflicting ammo types if mixing bow/gun/kunai skills).'),
    ]
    sn_faq_html, sn_faq_ld = faq_block(sn_faqs)
    render_fn(
        'super-novice-build/',
        'Midgard Survivors Super Novice Build Guide (v0.3.7.3)',
        'Patch 0.3.7.3 Super Novice build guide: reworked Clone Blade casts, passive Blessing/Ninja Aura slots, 9-class skill pool & Edge of Tyr sets.',
        'Build Patch 0.3.7.3 Super Novice around the upgraded Clone Blade (which now casts your own equipped active skills at your level) and Edge of Tyr or Bloody Oath. Because Blessing, Increase AGI, Improve Concentration and Ninja Aura are now passives, you keep all active slots for high-scaling EX attacks like Bash EX and Mirror Image EX.',
        [
            ('loadout', 'Best Super Novice Loadout (Patch 0.3.7.3)',
             next_bar([
                 (f'{P}build-planner/?preset=super-novice-clone', 'Open in Build Planner ->'),
                 (f'{P}equipment/?set=edge-of-tyr', 'Farm Edge of Tyr ->'),
                 (f'{P}equipment/?set=bloody-oath', 'Farm Bloody Oath ->'),
                 (f'{P}mvp-bosses/?boss=baphomet', 'Counter Baphomet ->'),
                 (f'{P}builds/?class=super-novice', 'All 12 Classes ->'),
             ])
             + sn_loadout
             + media_grid([
                 frame_fig('/assets/midgard-survivors/frames/super-novice-baphomet.webp', 880, 495,
                           'Midgard Survivors Super Novice Hell 8 fight against MVP Baphomet with Bash EX and Bleeding on the damage meter',
                           'Super Novice Hell 8 vs MVP Baphomet: 35.3M/s DPS led by Bash EX (9.0B), Bleeding (4.6B) and Mirror Image EX (1.8B).', eager=True),
                 frame_fig('/assets/midgard-survivors/frames/job-selection.webp', 794, 446,
                           'Midgard Survivors Base Lv 20 Job Change dialog comparing Priest and Monk class paths',
                           'Unlike standard classes that branch at Base Lv 20 (shown above), Super Novice skips 2nd-job branching and builds its 6+6 pool before the run.'),
             ])),
            ('rework', 'Patch 0.3.7.3 Clone Blade rework & freed active slots',
             '<ul>'
             '<li><strong>Clone Blade casts your equipped skills (v0.3.7.3):</strong> instead of firing weak filler hits, Super Novice\'s Clone Blade now casts the active skills you have equipped at your actual skill levels — rewarding concentrated investment into 2–3 evolved EX skills rather than diluting levels across 6 weak actives.</li>'
             '<li><strong>Four core buffs moved to passives (v0.3.7.3):</strong> <em>Blessing</em>, <em>Increase AGI</em>, <em>Improve Concentration</em> and <em>Ninja Aura</em> (+ EX) no longer occupy active skill slots, freeing room for Bash EX, Mirror Image EX, Tornado Kick EX or Magnum Break EX.</li>'
             '<li><strong>Built-in Rebirth perks:</strong> Super Novice skips initial Ymir Rebirth (25,000 Zeny unlock) and starts immediately with +2 starting stats, Class Lv 50 cap and an extra starting legendary slot.</li>'
             '<li><strong>Two strict restrictions to respect:</strong> (1) <em>Taekwon Mission</em> boosts only kicks on Super Novice; (2) <em>Plagiarism 2.0</em> caps damage multipliers at 2 copies (including copied Bragi or Sunset in v0.3.7.3).</li>'
             '</ul>'
             + sn_farm_targets),
            ('variants', 'Top 3 Super Novice build variants & farm targets',
             '<p>Choose between Clone Blade + Edge of Tyr for balanced clear/bossing, Bloody Oath Crit-Bleed for fast Hell MVP kills, or Flame Rings for card autocast procs:</p>'
             + sn_variants_table),
            ('pools', 'Complete 9-class Super Novice selection matrix (6 active + 6 passive)',
             '<p>Super Novice draws from the 9 classic starting-class pools below (excluding Doram/Summoner and 2nd-job exclusives). Avoid mixing conflicting ammo types (arrows, bullets, kunai) in the same selection set:</p>'
             + sn_pools_table),
            ('faq-wrap', 'Super Novice FAQ', sn_faq_html.replace('<section id="faq"><h2>Frequently asked questions</h2>', '').replace('</section>', '')),
        ],
        fmt='build',
        og_stem='frames/super-novice-baphomet',
        load_tools=False,
        extra_ld='',
        faq_section_id='faq',
    )

    # ---------- 4. SATAN MORROC & 24 MVP BOSSES (/midgard-survivors/mvp-bosses/) ----------
    morroc_loadout = (
        '<div class="mg-loadout loadout">'
        '<div class="mg-loadout-head">'
        '<img class="mg-loadout-sprite" src="/assets/midgard-survivors/sprites/mvp-satan-morroc.webp" width="96" height="96" alt="Midgard Survivors Satan Morroc MVP boss pixel sprite">'
        '<div><h3>Satan Morroc Counter Sheet (Endless 30:00 &amp; Danger 5+ Field Invasion)</h3>'
        '<p>65% of MVP damage bypasses barriers · Many warnings deal Max-HP damage ignoring armor/VIT · Death Sentence makes mechanic hits instantly lethal</p></div>'
        '</div>'
        '<div class="mg-loadout-slots">'
        '<div class="mg-slot"><span>Airborne Phase</span><strong>Kill all 4 Incarnations in 18s (homing &amp; summons miss him in air)</strong></div>'
        '<div class="mg-slot"><span>In / Out Swaps</span><strong>Infernal Judgment = run OUT · Embrace of the Abyss = move IN</strong></div>'
        '<div class="mg-slot"><span>Triple Charge</span><strong>Wings of the Apocalypse: sidestep all 3 lines — do not stop early</strong></div>'
        '<div class="mg-slot"><span>Rematch Scaling</span><strong>Morroc II: x1.5 HP / x1.2 dmg (+10 Ori/Elu, 2 Crumbs) · Defeat keeps loot</strong></div>'
        '</div>'
        '<div class="mg-loadout-cta">'
        f'<a class="mg-cta-gold" href="{P}build-planner/?mode=mvp-rush">Plan MVP Rush / Boss Build -></a>'
        f'<a href="{P}endless-tower/#morroc">Endless 30:00 &amp; Morroc II–III Rewards -></a>'
        f'<a href="{P}equipment/?set=thors-wrath">Farm Thor\'s Wrath Poise Set -></a>'
        '</div></div>'
    )
    morroc_moves = table(
        ['Satan Morroc Attack / Warning', 'What Happens', 'Exact Counter Action'],
        [
            ['Incarnations (Airborne Phase)', 'Morroc flies upward (invulnerable to homing shots & summons) and spawns 4 incarnations with falling circles.', 'Immediately switch targets and kill all 4 incarnations within 18 seconds, then step out of his landing circle. Surviving incarnations heal and buff him; clearing all 4 creates a burst window.'],
            ['Infernal Judgment (Run Out)', 'Large expanding arena ring with inward pull. Not the same as 1-HP Hell\'s Judgment.', 'Run outward against the pull until completely outside the large ring before detonation.'],
            ['Embrace of the Abyss (Move In)', 'Small green safe circle directly around Morroc. Alternates with Infernal Judgment after Phase 1.', 'Read the warning text every cast — step close inside the green ring instead of running away.'],
            ['Seal of Despair', 'Countdown mark placed on your hero that detonates into a lingering blood pool.', 'Carry the mark to the outer edge of the arena, then dash out right before detonation so the blood pool stays out of center play.'],
            ['Wings of the Apocalypse', 'Three consecutive high-speed dash lines across the arena.', 'Sidestep perpendicular to all three red lines in sequence — never pause after dodging only the first charge.'],
            ['Infernal Scythe / Abyssal Rifts', 'Frontal cone cleave followed by two shifted waves of radiating ground cracks.', 'Step out of the frontal cone, dodge the first crack pattern, then shift immediately into the first wave\'s old spots for wave two.'],
        ],
    )
    arena_rules = table(
        ['Shared MVP Arena Warning', 'Bosses Using It', 'Mandatory Response'],
        [
            ['Blue Safe Zone (Kyrie / Sister\'s Pneuma)', 'Baphomet, Dark Lord, Fallen Bishop Hibram, Lord of the Dead, Naght Sieger', 'Enter the blue protection circle before the cast finishes and stay inside until the blast clears.'],
            ['Solid Cover Pillar / Crystal', 'Apocalypse, Beelzebub, Eddga, Kraken, Maya, Orc Hero, Owl Baron, Stormy Knight, Turtle General, Valkyrie Reginleif', 'Stand in the green shadow with the pillar directly between you and the boss. Watch for crumbling pillars after repeated casts.'],
            ['Hell\'s Judgment (1 HP Check)', 'Beelzebub, Lord of the Dead, Naght Sieger', 'First hit drops you to 1 HP. Walk immediately into a green healing orb until your character ring turns green before the follow-up pulse.'],
            ['Light / Dark Colored Pillar', 'Dark Lord, Memory of Thanatos, Valkyrie Reginleif, Fallen Randgris', 'Match the LAST color shown (gold = Light, purple = Dark). Late phases can swap colors right before detonation.'],
            ['Frontal Guard Shield', 'Baphomet, Lord of the Dead, Stormy Knight', 'Move your character around to the boss\'s side or rear. Projectiles fired from the front are blocked even if aimed behind.'],
            ['Stop / Keep Moving Order', 'Eddga, Golden Thief Bug, Mistress, Orc Lord, Turtle General', 'Obey the order as the timer ends (green ring = safe, red ring = failing). Some effects check continuously until the warning fades.'],
            ['Ordered Runes', 'Apocalypse, Memory of Thanatos, Naght Sieger', 'Watch the numbered flash order first, then step onto each rune in sequence to stun the boss and boost damage taken.'],
        ],
    )
    mvp_faqs = [
        ('Why did an MVP one-shot me through a full 3x HP Energy Coat barrier?', 'In Midgard Survivors, 65% of MVP arena damage bypasses shield absorption, and many warning mechanics deal max-HP percentage damage that ignores armor and VIT. Always perform the arena mechanic instead of relying on barriers.'),
        ('How is Satan Morroc\'s Infernal Judgment different from Hell\'s Judgment?', 'Satan Morroc\'s Infernal Judgment asks you to run out of the giant circle (or run into the green ring for Embrace of the Abyss). Hell\'s Judgment (used by Beelzebub, Lord of the Dead and Naght Sieger) drops you to 1 HP and requires collecting a green healing orb before the second pulse.'),
        ('What happens if I die to Satan Morroc II or III after 30:00?', 'Beating Morroc I at 30:00 immediately saves your build (preserving your remaining lives) and locks in your guaranteed map set piece. Falling to Morroc II or III+ still counts as a victory and keeps all earlier rewards without reducing your saved build lives.'),
        ('How does Poise Stagger & Punish work against MVPs in Patch 0.3.7.3?', 'Breaking an MVP\'s yellow Poise bar briefly stuns it and adds +30% damage taken (x1.30). Patch 0.3.5 doubled Punish skills (Shield Chain EX, Blitz Beat, Druid/Karnos wind/earth/beast skills, Imperial Guard wave) to +300% (x4.00, or x5.20 total with break).'),
        ('Which MVP pets were buffed in Patch 0.3.5?', 'Patch 0.3.5 buffed six MVP pets: Lord Knight Seyren (+40% sweeps and Spiral Pierce), Gloom, Eddga, Owl Baron, Ifrit and Randgris.'),
    ]
    mvp_faq_html, mvp_faq_ld = faq_block(mvp_faqs)
    render_fn(
        'mvp-bosses/',
        'Midgard Survivors Satan Morroc & 24 MVP Bosses Guide',
        'Searchable 24-MVP boss directory for Midgard Survivors: Satan Morroc 4-incarnation counters, 65% barrier-pierce rules, cards & ?boss= filters.',
        'When Satan Morroc flies into the air, kill all four incarnations within 18 seconds before attacking him again — homing shots and summons miss him airborne. Across all 24 MVPs, 65% of boss damage bypasses barriers, so read every arena warning using the searchable 24-boss directory below.',
        [
            ('all-mvps', 'All 24 MVP Bosses — Searchable & Sortable Sprite Directory',
             next_bar([
                 (f'{P}build-planner/?mode=mvp-rush', 'Plan MVP Rush Build ->'),
                 (f'{P}endless-tower/#morroc', 'Morroc II–III Rewards ->'),
                 (f'{P}equipment/?set=thors-wrath', 'Thor\'s Wrath Poise Set ->'),
                 (f'{P}high-wizard-build/', 'High Wizard 200-Stack Loop ->'),
                 (f'{P}super-novice-build/', 'Super Novice Boss Build ->'),
             ])
             + '<p>Filter or sort all 24 MVP bosses by name, map, card or arena mechanic below (supports <code>?boss=</code> and <code>?mechanic=</code> deep links):</p>'
             + mvps_filter_block(data)),
            ('satan-morroc', 'Satan Morroc Boss Fight & Rematch Counters',
             morroc_loadout
             + morroc_moves
             + media_grid([
                 frame_fig('/assets/midgard-survivors/frames/dark-lord-mvp.webp', 794, 446,
                           'Midgard Survivors Dark Lord MVP Meteor Storm warning in Glast Heim Churchyard with Sister Pneuma safe zone',
                           'Real MVP arena cue: Dark Lord Meteor Storm warning directing players inside the blue Sister\'s Pneuma circle.'),
                 frame_fig('/assets/midgard-survivors/frames/high-mage-stagger.webp', 880, 495,
                           'Midgard Survivors Baphomet MVP Staggered Poise break in Hell 6',
                           'Poise bar broken (STAGGERED! BROKEN!) on MVP Baphomet — trigger Punish skills during this +30% / x5.2 burst window.'),
             ])),
            ('mechanics', 'Shared MVP arena rules (65% barrier pierce, Poise break & warnings)',
             '<p>Bosses reuse seven core arena tests under different skill names. Memorizing these seven cues lets you clear MVP Rush (8 back-to-back weekly MVPs) and Endless Tower without relying on raw HP:</p>'
             + arena_rules),
            ('faq-wrap', 'MVP Bosses FAQ', mvp_faq_html.replace('<section id="faq"><h2>Frequently asked questions</h2>', '').replace('</section>', '')),
        ],
        fmt='database',
        og_stem='frames/dark-lord-mvp',
        load_tools=True,
        extra_ld='',
        faq_section_id='faq',
    )
