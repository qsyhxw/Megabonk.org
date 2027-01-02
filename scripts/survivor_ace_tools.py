"""Survivor: Ace interactive Build Planner, filterable databases, action strips & media helpers.

Generates 4 new English flagship pages from data/survivor-ace-data.json:
- /survivor-ace/build-planner/
- /survivor-ace/weapons-equipment/
- /survivor-ace/drones/
- /survivor-ace/pilots-fighters/
"""
from html import escape
import hashlib
import json
from pathlib import Path

from build_pokebonk import ext, section, table

ROOT = Path(__file__).resolve().parents[1]
P = '/survivor-ace/'
IMG = '/assets/survivor-ace/images/'
ENT = '/assets/survivor-ace/entities/'

DATA = json.loads((ROOT / 'data/survivor-ace-data.json').read_text(encoding='utf-8'))
UPDATED = DATA['updated']
PATCH = DATA['patch']

IMG_DIMS = {
    'sa-boss-dodge.webp': (760, 811),
    'sa-drones-combat.webp': (760, 794),
    'sa-talent-research.webp': (760, 828),
    'sa-weapon-draft-ja.webp': (760, 828),
    'sa-weapons-firepower.webp': (760, 811),
    'sa-winter-en.webp': (760, 811),
    'sa-winter-kr.webp': (760, 811),
    'sa-redeem-settings.webp': (289, 450),
    'sa-gear-chest-rates.webp': (411, 588),
    'sa-weapon-upgrade-ui.webp': (289, 569),
    'sa-blitz-drones-combat.webp': (289, 501),
    'sa-gear-sets-compare.webp': (960, 449),
    'sa-turbo-combat-panel.webp': (680, 588),
    'sa-vanguard-combat-panel.webp': (680, 588),
    'sa-multi-boss-stages.webp': (760, 991),
}

WEAPON_ICONS = {
    'rapid-autocannon': 'weapon-rapid-autocannon.webp',
    'energy-blade': 'weapon-energy-blade.webp',
    'magstorm-cannon': 'weapon-magstorm-cannon.webp',
}
FIGHTER_ICONS = {
    'nightmare': 'fighter-ace.webp',
    'phantom': 'fighter-phantom-style.webp',
    'black-knight': 'fighter-ace.webp',
    'scorpion': 'fighter-phantom-style.webp',
    'falcon': 'fighter-starter.webp',
    'angel': 'fighter-starter.webp',
    'night-blade': 'fighter-ace.webp',
    'guardian': 'fighter-starter.webp',
    'ranger': 'fighter-starter.webp',
    'vanguard': 'fighter-starter.webp',
}
PILOT_ICONS = {
    'meow': 'pilot-meow.webp',
    'adventurer-meow': 'pilot-meow.webp',
    'mummy-meow': 'pilot-meow.webp',
    'cowboy-meow': 'pilot-cowboy-meow.webp',
    'redtail': 'pilot-redtail.webp',
    'vampire-count': 'pilot-redtail.webp',
    'sparkle-bunny': 'pilot-sparkle-bunny.webp',
    'officer-bunny': 'pilot-sparkle-bunny.webp',
    'snow-cannon': 'pilot-snow-cannon.webp',
    'punk-snowcannon': 'pilot-snow-cannon.webp',
    'boss-croc': 'pilot-boss-croc.webp',
    'romantic-tycoon': 'pilot-boss-croc.webp',
}
DRONE_ICONS = {
    'thunderwing': 'drone-beam.webp',
    'cannon': 'drone-wingman.webp',
    'blastie': 'drone-wingman.webp',
    'boomlet': 'drone-beam.webp',
    'sentinel': 'drone-wingman.webp',
    'blazecrack': 'drone-wingman.webp',
    'quickfire': 'drone-beam.webp',
}


def asset_hash(rel_path):
    p = ROOT / rel_path.lstrip('/')
    if not p.exists():
        raise FileNotFoundError(f'Missing static asset: {rel_path}')
    raw = p.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def fig(filename, alt, eager=False):
    w, h = IMG_DIMS[filename]
    loading = 'eager' if eager else 'lazy'
    return (
        f'<figure class="sa-shot"><img src="{IMG}{filename}" '
        f'width="{w}" height="{h}" loading="{loading}" alt="{escape(alt, quote=True)}"></figure>'
    )


def media_gallery(items):
    return '<div class="sa-media-grid">' + ''.join(fig(fn, alt, eager) for fn, alt, eager in items) + '</div>'


def action_strip(items, aria_label='Quick next actions'):
    lis = []
    for href, title, sub, primary in items:
        cls = ' class="is-primary"' if primary else ''
        lis.append(f'<li><a href="{escape(href, quote=True)}"{cls}>{escape(title)}<span>{escape(sub)}</span></a></li>')
    return f'<ul class="sa-action-strip" aria-label="{escape(aria_label, quote=True)}">' + ''.join(lis) + '</ul>'


def elem_badge(elem_id, label=None):
    lbl = label or elem_id.capitalize()
    return f'<span class="sa-elem-badge sa-elem-{escape(elem_id)}">{escape(lbl)}</span>'


def tier_pill(t):
    return f'<span class="sa-tier-pill sa-tier-{escape(t)}">{escape(t)}</span>'


def entity_cell(name, icon_file=None, sub=''):
    icon_html = (
        f'<img class="sa-entity-thumb" src="{ENT}{icon_file}" width="44" height="44" loading="lazy" alt="">'
        if icon_file else ''
    )
    sub_html = f'<br><small class="meta">{escape(sub)}</small>' if sub else ''
    return f'<div class="sa-entity-cell">{icon_html}<div><strong>{escape(name)}</strong>{sub_html}</div></div>'


def faq_block(heading, items):
    return (
        f'<section id="faq"><h2>{escape(heading)}</h2>'
        + ''.join(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>' for q, a in items)
        + '</section>'
    )


def copy_code_table(headers, rows, copy_label='Copy', copied_label='Copied', fail_label='Copy manually'):
    th = ''.join(f'<th>{h}</th>' for h in headers) + f'<th>{escape(copy_label)}</th>'
    trs = []
    for code, cells in rows:
        tds = ''.join(f'<td>{c}</td>' for c in cells)
        btn = (
            f'<button type="button" class="sa-copy-btn" data-copy-code="{escape(code, quote=True)}" '
            f'data-copied-label="{escape(copied_label, quote=True)}" '
            f'data-fail-label="{escape(fail_label, quote=True)}">{escape(copy_label)}</button>'
        )
        trs.append(f'<tr>{tds}<td>{btn}</td></tr>')
    return f'<div class="table-wrap"><table><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def build_planner_page(shell):
    path = P + 'build-planner/'
    title = 'Survivor: Ace Build Planner & Synergy Calculator'
    desc = 'Compare 2-weapon core Survivor: Ace loadouts with live +30%/-60% element math, 5-star pilot synergy, 3 fighter passives, 150% drone inheritance and shareable URLs.'

    payload = {
        'weapons': DATA['weapons'],
        'fighters': DATA['fighters'],
        'pilots': DATA['pilots'],
        'drones': DATA['drones'],
        'gear_sets': DATA['gear_sets'],
        'presets': DATA['presets'],
    }
    json_script = (
        '<script type="application/json" id="sa-planner-data">'
        + json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c')
        + '</script>'
    )

    def opt_list(items, label_fn):
        return ''.join(f'<option value="{escape(x["slug"])}">{escape(label_fn(x))}</option>' for x in items)

    w_opts = opt_list(DATA['weapons'], lambda w: f"{w['name']} ({w['element'].capitalize()} · {w['tier']})")
    p_opts = opt_list(DATA['pilots'], lambda p: f"{p['name']} ({p['weapon']} · {p['element'].capitalize()})")
    f_opts = opt_list(DATA['fighters'], lambda f: f"{f['name']} ({f['skill']} · +{f['atk5']} ATK)")
    d_opts = opt_list(DATA['drones'], lambda d: f"{d['name']} ({d['rarity']} · {d['inherit10']}%)")
    g_opts = opt_list(DATA['gear_sets'], lambda g: f"{g['name']} ({g['max_rarity']})")
    e_opts = '<option value="none">None / Neutral (1.00x)</option>' + ''.join(
        f'<option value="{e["id"]}">{e["name"]} ({e["zh"]} / {e["ja"]})</option>' for e in DATA['elements']
    )

    preset_btns = ''.join(
        f'<button type="button" class="sa-preset-btn" data-sa-preset="{escape(k)}">{escape(v["label"])}</button>'
        for k, v in DATA['presets'].items()
    )

    planner_ui = f'''<section id="sa-build-planner" aria-label="Interactive Build Planner">
<div class="sa-preset-bar" role="group" aria-label="Loadout presets">{preset_btns}</div>
<div class="sa-planner-grid">
  <div class="sa-planner-panel">
    <h2>Configure Loadout</h2>
    <div class="sa-form-grid">
      <div class="sa-filter-field"><label for="bp-w1">Primary Weapon (Main Breakthrough)</label><select id="bp-w1">{w_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-w2">Secondary Weapon</label><select id="bp-w2">{w_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-weak">Stage Enemy Weakness (+30%)</label><select id="bp-weak">{e_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-res">Stage Enemy Resistance (-60%)</label><select id="bp-res">{e_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-pilot">Carry Pilot (Signature Synergy)</label><select id="bp-pilot">{p_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-pstars">Pilot Star Level</label><select id="bp-pstars"><option value="5">5★ (+50% Elem / +50% Crit DMG)</option><option value="4">4★ (+40%)</option><option value="3">3★ (+30%)</option><option value="2">2★ (+20%)</option><option value="1">1★ (+10%)</option></select></div>
      <div class="sa-filter-field"><label for="bp-f1">Active Fighter (Passive Slot 1)</label><select id="bp-f1">{f_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-f2">Fighter Passive Slot 2</label><select id="bp-f2">{f_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-f3">Fighter Passive Slot 3</label><select id="bp-f3">{f_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-d1">Drone Slot 1 (10★ Cap)</label><select id="bp-d1">{d_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-d2">Drone Slot 2 (10★ Cap)</label><select id="bp-d2">{d_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-gear-set">Quick-Fill All 5 Gear Chips</label><select id="bp-gear-set"><option value="custom">Custom Mix</option>{g_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-gh">Helmet Chip (HP)</label><select id="bp-gh">{g_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-gg">Gloves Chip (ATK)</label><select id="bp-gg">{g_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-gs">Suit Chip (HP)</label><select id="bp-gs">{g_opts}</select></div>
      <div class="sa-filter-field"><label for="bp-gn">Necklace Chip (ATK)</label><select id="bp-gn">{g_opts}</select></div>
      <div class="sa-filter-field sa-span-2"><label for="bp-gb">Boots Chip (HP)</label><select id="bp-gb">{g_opts}</select></div>
    </div>
  </div>
  <div class="sa-planner-panel is-sticky" aria-live="polite">
    <h2>Live Synergy &amp; Share Link</h2>
    <div class="sa-kpi-grid">
      <div class="sa-kpi"><span>Primary Stage Mult</span><strong class="bp-kpi-val" id="bp-kpi-mult">1.30x</strong></div>
      <div class="sa-kpi"><span>Pilot Synergy</span><strong class="bp-kpi-val" id="bp-kpi-pilot">+50%</strong></div>
      <div class="sa-kpi"><span>Drone 10★ Inheritance</span><strong class="bp-kpi-val" id="bp-kpi-drone">300%</strong></div>
      <div class="sa-kpi"><span>Loadout Grade</span><strong class="bp-kpi-val" id="bp-kpi-grade">S</strong></div>
    </div>
    <div class="sa-kv" id="bp-kv"></div>
    <ul class="sa-alerts" id="bp-alerts"></ul>
    <div class="sa-share-row">
      <label class="sr-only" for="bp-share-url">Shareable Build URL</label>
      <input id="bp-share-url" type="text" readonly value="https://megabonk.org/survivor-ace/build-planner/">
      <button type="button" class="sa-copy-btn" id="bp-copy-link">Copy Share Link</button>
      <button type="button" class="sa-btn-sm" id="bp-copy-text">Copy Text</button>
      <button type="button" class="sa-btn-sm" id="bp-reset">Reset</button>
    </div>
    <p class="sa-status-msg" id="bp-status" role="status"></p>
  </div>
</div>
{json_script}
</section>'''

    preset_rows = []
    w_by = {w['slug']: w for w in DATA['weapons']}
    p_by = {p['slug']: p for p in DATA['pilots']}
    f_by = {f['slug']: f for f in DATA['fighters']}
    d_by = {d['slug']: d for d in DATA['drones']}
    for k, pr in DATA['presets'].items():
        preset_rows.append([
            f'<strong>{escape(pr["label"])}</strong>',
            f'{escape(w_by[pr["w1"]]["name"])} + {escape(w_by[pr["w2"]]["name"])}',
            f'{escape(p_by[pr["pilot"]]["name"])} ({pr["pstars"]}★)',
            f'{escape(f_by[pr["f1"]]["name"])} / {escape(f_by[pr["f2"]]["name"])} / {escape(f_by[pr["f3"]]["name"])}',
            f'{escape(d_by[pr["d1"]]["name"])} + {escape(d_by[pr["d2"]]["name"])}',
            f'<a class="sa-inline-cta" href="{P}build-planner/?preset={escape(k)}">Load preset →</a>',
        ])

    presets_html = (
        '<p>All 6 presets use distinct fighter passives and distinct drones. The first 5 endgame presets match element and signature pilot scaling directly, while <strong>F2P Chapter 1–24 Starter</strong> intentionally mixes accessible early-game unlocks (Rapid Autocannon + Frost Sawblade with 3★ Alie) as a transition setup before late-game S-tier pilots unlock. Click any preset link to load it or copy its zero-storage shareable URL.</p>'
        + table(['Preset', 'Weapons', 'Pilot', '3 Fighter Passives', '2 Drones', 'Action'], preset_rows)
        + media_gallery([
            ('sa-weapon-upgrade-ui.webp', 'In-game Weapon Upgrade choice screen showing Rapid Autocannon (Physical), Energy Blade (Energy) and View Stage Enemies', True),
            ('sa-gear-chest-rates.webp', 'Survivor: Ace Gear Chest Rate Details showing all 5 chip sets across Helmet, Gloves, Suit, Necklace and Boots', False),
        ])
    )

    rules_html = (
        '<p>This planner models the four math checks that decide whether a Survivor: Ace run clears late chapters cleanly:</p>'
        '<ul>'
        '<li><strong>2-weapon core &amp; grading rules:</strong> In-game runs allow up to 3 weapon slots (per App Store v1.7.0 notes), while this calculator focuses on your Primary breakthrough + Secondary support core. Loadout Grade caps at <strong>C</strong> when duplicate slots or Primary weapon resistance (-60%) occur, whereas Secondary weapon resistance triggers a yellow warning.</li>'
        '<li><strong>Stage element swing (3.25x gap):</strong> Hitting enemy weakness deals <strong>1.30x (+30%)</strong> damage, while hitting resistance cuts output to <strong>0.40x (-60%)</strong>. Always check <em>View Stage Enemies</em> before drafting.</li>'
        '<li><strong>Pilot star alignment:</strong> Every starred pilot except Cowboy Meow grants <strong>+10% matching element damage and +10% Crit Damage per star</strong> (up to +50% each at 5★) plus an exclusive skill tied to one signature weapon.</li>'
        '<li><strong>3 distinct fighter passives:</strong> Unlocked planes let you fly one frame while slotting up to 3 distinct fighter passive skills simultaneously. Duplicate slots are blocked in this calculator.</li>'
        '<li><strong>Drone inheritance cap (300% vs. 200%):</strong> Deploying both Epic drones (Thunderwing + Cannon) at 10★ yields <strong>150% + 150% = 300%</strong> stat inheritance (+1,500 ATK / +9,000 HP) versus 200% for two Excellent drones.</li>'
        '</ul>'
    )

    faqs = [
        ('How do I share my Survivor: Ace build with friends or Discord?', 'Configure your Primary + Secondary weapon core, pilot, 3 fighter passives, 2 drones and 5 gear chips, then click Copy Share Link. All selections (including explicit neutral stage weakness) are encoded directly into the URL query parameters with zero account login or browser storage.'),
        ('Can I equip two copies of the same drone or fighter passive?', 'No. Both drone slots and all 3 fighter passive slots must be distinct units. The planner flags duplicates immediately and caps duplicate configurations below S-Tier.'),
        ('Why does the planner warn when my weapon hits stage resistance?', 'Enemy resistance cuts damage by 60% (0.40x), whereas weakness adds +30% (1.30x)—a 3.25x damage swing. Swapping to a non-resisted element is usually stronger than forcing an off-element S-tier weapon.'),
        ('Do I lose materials if I test different gear sets or drones in-game?', 'No. Gear chips support 100% lossless downgrading back to blueprints and fodder chips, and drones refund 100% of star and level materials on reset.'),
    ]

    strip = action_strip([
        (f'{P}weapons-equipment/', 'All 11 Weapons & 25 Chips', 'Filter breakthroughs & gear perks', False),
        (f'{P}tier-list/', 'Full Tier List (v1.7.0)', 'Visual S/A/B grid + filters', False),
        (f'{P}drones/', 'All 7 Drones (150% Cap)', 'Star skills & Ch. 24 unlock', False),
        (f'{P}pilots-fighters/', '10 Fighters & 24 Pilots', 'Filter by element or weapon', False),
        (f'{P}codes/', 'Active Gift Codes (Jan 2027)', 'Copy 13 codes (incl. ACE2027)', False),
    ])

    parts = [
        ('presets', 'Verified Meta & F2P Presets (6 Loadouts)', presets_html),
        ('math', 'How the Synergy & Element Math Works', rules_html),
    ]
    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong><a href="#sa-build-planner">Build Planner</a>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Build Planner</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Interactive Tool</span><h1>Survivor: Ace Build Planner &amp; Synergy Calculator</h1>'
        f'<p class="answer">Compare your Survivor: Ace Primary + Secondary 2-weapon core before spending blueprints (in-game runs allow up to 3 weapon slots; the 3rd slot is typically a low-level filler): test stage weaknesses (+30% / -60%), verify 5★ pilot element synergy (+50% DMG / +50% Crit DMG), mix 3 distinct fighter passives, compare 150% vs. 100% drone inheritance, and copy a zero-storage shareable build URL.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH} · Data: community-verified 11-weapon baseline / 10-fighter / 24-pilot / 7-drone / 5-set</p>'
        f'{strip}</header>'
        f'{planner_ui}'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('Build Planner FAQ', faqs)
        + f'<section class="related"><h2>Next guides</h2><a href="{P}weapons-equipment/">All 11 Weapons &amp; 5 Chip Sets →</a><a href="{P}tier-list/">Tier List: Weapons, Fighters &amp; Drones →</a><a href="{P}pilots-fighters/">10 Fighters &amp; 24 Pilots Database →</a><a href="{P}drones/">All 7 Drones &amp; 150% Inheritance →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='en', content=True, image=IMG + 'sa-weapon-upgrade-ui.webp', fmt='other', tools=True)


def en_weapons_equipment(shell):
    path = P + 'weapons-equipment/'
    title = 'Survivor: Ace Weapons & Gear — 11 Weapons & 5 Chip Sets'
    desc = 'Filter all 11 Survivor: Ace weapons, breakthrough upgrade pools, skins and all 25 gear chips across Ace Flight, Long-Range, Turbo, Vanguard and Overload.'

    w_rows_html = []
    for w in DATA['weapons']:
        icon = WEAPON_ICONS.get(w['slug'])
        pilot_names = ', '.join(
            next((p['name'] for p in DATA['pilots'] if p['slug'] == ps), ps)
            for ps in w['pilots'][:2]
        )
        b_list = ' · '.join(w['key_breakthroughs'])
        w_rows_html.append(
            f'<tr id="w-{escape(w["slug"])}" data-slug="{escape(w["slug"])}" '
            f'data-elem="{escape(w["element"])}" data-tier="{escape(w["tier"])}" '
            f'data-rank="{w["tier_rank"]}" data-name="{escape(w["name"])}" '
            f'data-extra="{escape(w["zh"] + " " + w["ja"] + " " + " ".join(w["skins"]))}">'
            f'<td>{tier_pill(w["tier"])}</td>'
            f'<td>{entity_cell(w["name"], icon, w["role"])}</td>'
            f'<td>{elem_badge(w["element"])}</td>'
            f'<td><strong>{escape(b_list)}</strong><br><small class="meta">Skins: {escape(" / ".join(w["skins"]))}</small></td>'
            f'<td>{escape(pilot_names)}</td>'
            f'<td><a class="sa-inline-cta" href="{P}build-planner/?weapon={escape(w["slug"])}">Build →</a></td>'
            f'</tr>'
        )
    w_rows_html.append('<tr data-empty-row hidden><td colspan="6">No weapons match this filter. Click Reset to view all 11 base weapons.</td></tr>')

    w_filter = (
        '<div data-sa-filter data-deep-params="weapon,entity" data-count-unit="weapons">'
        '<div class="sa-filter-bar">'
        '<div class="sa-filter-field"><label for="wf-q">Search weapon / breakthrough</label><input id="wf-q" type="search" data-filter-search placeholder="e.g. Nuke, Counterflow, Barrage..."></div>'
        '<div class="sa-filter-field"><label for="wf-elem">Element</label><select id="wf-elem" data-filter-key="elem"><option value="all">All 6 elements</option>'
        + ''.join(f'<option value="{e["id"]}">{e["name"]}</option>' for e in DATA['elements'])
        + '</select></div>'
        '<div class="sa-filter-field"><label for="wf-tier">Tier</label><select id="wf-tier" data-filter-key="tier"><option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>'
        '<div class="sa-filter-field"><label for="wf-sort">Sort by</label><select id="wf-sort" data-sort-select><option value="rank:asc">Meta Rank (S → B)</option><option value="name:asc">Name (A → Z)</option><option value="elem:asc">Element</option></select></div>'
        '<button type="button" class="sa-btn-sm" data-filter-reset>Reset</button>'
        '</div>'
        '<div class="sa-filter-meta"><span data-filter-count aria-live="polite">Showing 11 of 11 weapons</span>'
        f'<a class="sa-inline-cta" href="{P}build-planner/">Open Build Planner →</a></div>'
        '<div class="table-wrap"><table data-filter-table><thead><tr><th>Tier</th><th>Weapon</th><th>Element</th><th>Key Breakthroughs &amp; Skins</th><th>Top Pilots</th><th>Planner</th></tr></thead>'
        f'<tbody>{"".join(w_rows_html)}</tbody></table></div></div>'
    )

    upgrade_details = []
    for w in DATA['weapons']:
        u_rows = [[f'<strong>{escape(u[0])}</strong>', escape(u[1])] for u in w['upgrades']]
        upgrade_details.append(
            f'<details id="tree-{escape(w["slug"])}"><summary>{escape(w["name"])} ({w["element"].capitalize()} · {len(w["upgrades"])} Run Upgrades)</summary>'
            f'<p>{escape(w["summary"])} <a href="{P}build-planner/?weapon={escape(w["slug"])}">Load {escape(w["name"])} in Build Planner →</a></p>'
            + table(['Upgrade / Breakthrough', 'Effect'], u_rows)
            + '</details>'
        )

    weapons_sec = (
        '<p>Survivor: Ace triggers branching weapon breakthroughs when you pick the same weapon repeatedly—no separate passive pairing is needed. Each weapon also scales to 5★ on its base form and two skins (+10% matching element damage and +10% Crit Damage per star, up to +50% each). Three new weapons listed in v1.7.0 store notes have not had individual upgrade trees published yet, so this database tracks the verified 11-weapon baseline.</p>'
        + w_filter
        + media_gallery([
            ('sa-weapon-upgrade-ui.webp', 'In-game Weapon Upgrade selection cards for Rapid Autocannon and Energy Blade above the View Stage Enemies button', True),
            ('sa-weapons-firepower.webp', 'Survivor: Ace combat run showing vertical center laser beam and projectile volleys clearing waves', False),
        ])
        + '<h3>Complete Upgrade &amp; Breakthrough Pools (All 11 Weapons)</h3>'
        + ''.join(upgrade_details)
    )

    slot_labels = {'helmet': 'Helmet', 'gloves': 'Gloves', 'suit': 'Suit', 'necklace': 'Necklace', 'boots': 'Boots'}
    g_rows_html = []
    for gs in DATA['gear_sets']:
        set_icon = f'gear-{gs["slug"]}.webp'
        for sl_key, sl_data in gs['slots'].items():
            icon_use = f'slot-{sl_key}.webp' if gs['slug'] == 'ace-flight' else set_icon
            perks_summary = (
                (f'<strong>Great:</strong> {escape(sl_data["great"])} ' if 'great' in sl_data else '')
                + f'<strong>Outstanding:</strong> {escape(sl_data["outstanding"])} '
                + f'<strong>Epic:</strong> {escape(sl_data["epic"])} '
                + f'<strong>Legendary:</strong> {escape(sl_data["legendary"])}'
                + (f' <strong>Chaos:</strong> {escape(sl_data["chaos"])}' if 'chaos' in sl_data else '')
            )
            row_slug = f'{gs["slug"]}-{sl_key}'
            g_rows_html.append(
                f'<tr id="g-{escape(row_slug)}" data-slug="{escape(row_slug)}" '
                f'data-set="{escape(gs["slug"])}" data-slot="{escape(sl_key)}" '
                f'data-tier="{escape(gs["tier"])}" data-name="{escape(gs["name"] + " " + slot_labels[sl_key])}">'
                f'<td>{tier_pill(gs["tier"])}</td>'
                f'<td>{entity_cell(gs["name"] + " " + slot_labels[sl_key], icon_use, sl_data["stat"])}</td>'
                f'<td>{escape(slot_labels[sl_key])}</td>'
                f'<td>{perks_summary}</td>'
                f'<td><a class="sa-inline-cta" href="{P}build-planner/?gear={escape(gs["slug"])}">Equip set →</a></td>'
                f'</tr>'
            )
    g_rows_html.append('<tr data-empty-row hidden><td colspan="5">No gear chips match this filter. Click Reset to view all 25 chips across 5 sets.</td></tr>')

    g_filter = (
        '<div data-sa-filter data-deep-params="chip" data-count-unit="gear chips">'
        '<div class="sa-filter-bar">'
        '<div class="sa-filter-field"><label for="gf-q">Search perk / stat</label><input id="gf-q" type="search" data-filter-search placeholder="e.g. revive, shield, cooldown, berserk..."></div>'
        '<div class="sa-filter-field"><label for="gf-set">Chip Set</label><select id="gf-set" data-filter-key="set"><option value="all">All 5 chip sets</option>'
        + ''.join(f'<option value="{g["slug"]}">{g["name"]}</option>' for g in DATA['gear_sets'])
        + '</select></div>'
        '<div class="sa-filter-field"><label for="gf-slot">Slot</label><select id="gf-slot" data-filter-key="slot"><option value="all">All 5 slots</option><option value="helmet">Helmet (HP)</option><option value="gloves">Gloves (ATK)</option><option value="suit">Suit (HP)</option><option value="necklace">Necklace (ATK)</option><option value="boots">Boots (HP)</option></select></div>'
        '<button type="button" class="sa-btn-sm" data-filter-reset>Reset</button>'
        '</div>'
        '<div class="sa-filter-meta"><span data-filter-count aria-live="polite">Showing 25 of 25 gear chips</span>'
        f'<a class="sa-inline-cta" href="{P}build-planner/?gear=ace-flight">Load Ace Flight in Planner →</a></div>'
        '<div class="table-wrap"><table data-filter-table><thead><tr><th>Tier</th><th>Chip &amp; Max Stat</th><th>Slot</th><th>Rarity Perks (Great → Chaos)</th><th>Planner</th></tr></thead>'
        f'<tbody>{"".join(g_rows_html)}</tbody></table></div></div>'
    )

    gear_sec = (
        '<p>Permanent equipment uses 5 chip slots: <strong>Helmet, Suit and Boots</strong> grant Max HP (+12,000 at Chaos for Ace Flight; +4,200 at Legendary+3 for standard sets), while <strong>Gloves and Necklace</strong> grant ATK (+2,000 Chaos; +700 Legendary+3). Merge 5 identical-slot chips of the same rarity to promote, and downgrade any upgraded piece for a <strong>100% blueprint and fodder refund</strong>. There is no locked full-set bonus, so mix Ace Flight Helmet, Suit and Boots with your highest-rarity Gloves and Necklace.</p>'
        + g_filter
        + media_gallery([
            ('sa-gear-chest-rates.webp', 'In-game Gear Chest Rate Details displaying all 25 icons for Ace Flight, Long-Range Tactical, Vanguard, Overload Power and Turbo Charge', False),
            ('sa-gear-sets-compare.webp', 'Side-by-side editorial comparison graphic of Gloves and Suit perks across all 5 Survivor: Ace chip sets', False),
            ('sa-turbo-combat-panel.webp', 'Turbo Charge Helmet combat run with two support drones and live cooldown-reduction stat panel', False),
            ('sa-vanguard-combat-panel.webp', 'Vanguard Helmet combat run showing close-range shield airdrop perk values', False),
        ])
    )

    faqs = [
        ('How many base weapons are in Survivor: Ace?', 'Eleven base weapons form the verified core roster (each with 2 unlockable skins and 9–13 run upgrades). Three additional weapons announced in v1.7.0 store notes do not have published English upgrade pools yet.'),
        ('Do I need to wear all 5 pieces of the same gear set?', 'No. There is no 5-piece set bonus. Prioritize Ace Flight Helmet, Suit and Boots first for Berserk drops, bullet shields and lethal revive, and fill Gloves/Necklace with your highest-rarity pieces.'),
        ('How do I upgrade gear chips without wasting blueprints?', 'Merge 5 chips of the same slot and rarity to promote, and use the 100% lossless downgrade option whenever you swap from F2P standard sets (Long-Range Tactical or Turbo Charge) into Ace Flight.'),
    ]

    strip = action_strip([
        (f'{P}build-planner/?preset=autocannon-boss', 'Open Build Planner', 'Test weapon + gear synergy', True),
        (f'{P}weapons-equipment/?set=ace-flight#equipment', 'Filter Ace Flight (S)', '5 Chaos-tier slots', False),
        (f'{P}weapons-equipment/?elem=fire#weapons', 'Filter Fire Weapons', 'HE Missile & Scorch Ray', False),
        (f'{P}pilots-fighters/', '10 Fighters & 24 Pilots', 'Match pilot element +50%', False),
        (f'{P}drones/', 'All 7 Drones Guide', '150% Epic inheritance', False),
    ])

    parts = [
        ('weapons', 'All 11 Weapons Filter & Breakthrough Pools', weapons_sec),
        ('equipment', 'All 5 Gear Chip Sets (25 Pieces) Filter', gear_sec),
    ]
    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Weapons &amp; Equipment</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Database</span><h1>Survivor: Ace Weapons &amp; Gear Guide: All 11 Weapons &amp; 5 Chip Sets</h1>'
        f'<p class="answer">Rapid Autocannon, HE Missile and Arc Blaster lead the 11-weapon baseline, while Ace Flight Helmet, Suit and Boots form the best endgame gear core (scaling up to Chaos rarity with +12,000 HP per piece). Filter every weapon breakthrough and all 25 chip perks below, then click Build to load any item straight into the Build Planner.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁體中文：武器、裝備與商店 →</a> · <a href="{P}ja/weapons-equipment/" lang="ja">日本語：最強武器・最強装備 →</a></p>'
        f'{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('Weapons & Gear FAQ', faqs)
        + f'<section class="related"><h2>Next guides</h2><a href="{P}build-planner/">Interactive Build Planner →</a><a href="{P}tier-list/">Full Tier List →</a><a href="{P}pilots-fighters/">10 Fighters &amp; 24 Pilots →</a><a href="{P}drones/">All 7 Drones Guide →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='en', content=True, image=IMG + 'sa-gear-chest-rates.webp', fmt='database', tools=True)


def en_drones(shell):
    path = P + 'drones/'
    title = 'Survivor: Ace Drones Guide — All 7 Drones & 150% Cap'
    desc = 'Complete Survivor: Ace Drones guide: Chapter 24 Wave 10 unlock, all 7 drones 1-10 star skills, 150% vs 100% inheritance table and 100% free reset tips.'

    d_rows_html = []
    for d in DATA['drones']:
        s1 = d['stars'][0][1] + ': ' + d['stars'][0][2]
        s10 = d['stars'][4][1] + ': ' + d['stars'][4][2]
        d_rows_html.append(
            f'<tr id="d-{escape(d["slug"])}" data-slug="{escape(d["slug"])}" '
            f'data-tier="{escape(d["tier"])}" data-rarity="{escape(d["rarity"].lower())}" '
            f'data-inherit="{d["inherit10"]}" data-rank="{d["tier_rank"]}" data-name="{escape(d["name"])}" '
            f'data-extra="{escape(d["zh"] + " " + d["ja"])}">'
            f'<td>{tier_pill(d["tier"])}</td>'
            f'<td>{entity_cell(d["name"], DRONE_ICONS.get(d["slug"]), d["rarity"])}</td>'
            f'<td><strong>{d["inherit10"]}%</strong><br><small class="meta">ATK +{d["atk10"]} / HP +{d["hp10"]:,}</small></td>'
            f'<td>{escape(s1)}</td>'
            f'<td>{escape(s10)}</td>'
            f'<td><a class="sa-inline-cta" href="{P}build-planner/?drone={escape(d["slug"])}">Equip →</a></td>'
            f'</tr>'
        )
    d_rows_html.append('<tr data-empty-row hidden><td colspan="6">No drones match this filter. Click Reset to view all 7 drones.</td></tr>')

    d_filter = (
        '<div data-sa-filter data-deep-params="drone,entity" data-count-unit="drones">'
        '<div class="sa-filter-bar">'
        '<div class="sa-filter-field"><label for="df-q">Search drone / skill</label><input id="df-q" type="search" data-filter-search placeholder="e.g. Thunderwing, slow, pierce, ignite..."></div>'
        '<div class="sa-filter-field"><label for="df-rarity">Rarity</label><select id="df-rarity" data-filter-key="rarity"><option value="all">All rarities (7)</option><option value="epic">Epic (150% cap)</option><option value="excellent">Excellent (100% cap)</option></select></div>'
        '<div class="sa-filter-field"><label for="df-tier">Tier</label><select id="df-tier" data-filter-key="tier"><option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>'
        '<div class="sa-filter-field"><label for="df-sort">Sort by</label><select id="df-sort" data-sort-select><option value="rank:asc">Rank (Best first)</option><option value="inherit:desc">10★ Inheritance (High → Low)</option><option value="name:asc">Name (A → Z)</option></select></div>'
        '<button type="button" class="sa-btn-sm" data-filter-reset>Reset</button>'
        '</div>'
        '<div class="sa-filter-meta"><span data-filter-count aria-live="polite">Showing 7 of 7 drones</span>'
        f'<a class="sa-inline-cta" href="{P}build-planner/?d1=thunderwing&amp;d2=cannon">Load Thunderwing + Cannon (300%) →</a></div>'
        '<div class="table-wrap"><table data-filter-table><thead><tr><th>Tier</th><th>Drone</th><th>10★ Inheritance</th><th>1★ Ability</th><th>10★ Ability</th><th>Planner</th></tr></thead>'
        f'<tbody>{"".join(d_rows_html)}</tbody></table></div></div>'
    )

    star_scaling_rows = [
        [f'{s}★', f'+{s*50}', f'+{s*300:,}', f'+{s*10}%', f'+{s*75}', f'+{s*450:,}', f'+{s*15}%']
        for s in range(1, 11)
    ]
    scaling_html = (
        '<p>Drones unlock at <strong>Chapter 24 Wave 10</strong> (or upon clearing Chapter 24) inside <strong>Equipment → Drone (left tab)</strong>, and you can deploy <strong>2 drones</strong> simultaneously without using weapon slots. Because resetting any drone refunds <strong>100% of star and level materials</strong>, invest freely into your highest-star Excellent drones (Blastie, Boomlet or Sentinel) until Thunderwing and Cannon drop from event exchanges or Drone Supply Boxes.</p>'
        + table(['Star', 'Excellent ATK', 'Excellent HP', 'Excellent Inherit', 'Epic ATK', 'Epic HP', 'Epic Inherit'], star_scaling_rows)
        + media_gallery([
            ('sa-drones-combat.webp', 'Two support drones flanking the main fighter and firing vertical blue laser beams', True),
            ('sa-blitz-drones-combat.webp', 'Meteor Blitz gameplay showing dual wingman drones attacking alongside acid rounds and ice waves', False),
        ])
    )

    all_skills = []
    for d in DATA['drones']:
        rows = [[s, f'<strong>{escape(n)}</strong>', escape(eff)] for s, n, eff in d['stars']]
        all_skills.append(
            f'<details id="drone-{escape(d["slug"])}"><summary>{escape(d["name"])} ({d["rarity"]} · {d["inherit10"]}% Inheritance at 10★)</summary>'
            f'<p>{escape(d["role"])} <a href="{P}build-planner/?drone={escape(d["slug"])}">Test {escape(d["name"])} in Build Planner →</a></p>'
            + table(['Milestone', 'Skill', 'Effect'], rows)
            + '</details>'
        )

    faqs = [
        ('When do drones unlock in Survivor: Ace?', 'Drones unlock at Chapter 24 Wave 10 (or by clearing Chapter 24 if the tab does not open mid-run). You can equip up to 2 drones from the Equipment tab.'),
        ('Why are Thunderwing and Cannon ranked S-Tier?', 'Both Epic drones scale up to 150% fighter stat inheritance (+750 ATK / +4,500 HP at 10★) instead of 100%, and Thunderwing adds slow plus elite/boss auto-tracking while Cannon evolves into an igniting Flaming Fist.'),
        ('Does resetting a drone cost gems or lose materials?', 'No. Resetting a drone returns it to 1★ Lv. 1 and refunds 100% of all star and upgrade materials for free.'),
    ]

    strip = action_strip([
        (f'{P}build-planner/?d1=thunderwing&d2=cannon', 'Load 300% Epic Drones', 'Thunderwing + Cannon in Planner', True),
        (f'{P}drones/?rarity=epic#roster', 'Filter Epic Drones (150%)', 'Thunderwing & Cannon', False),
        (f'{P}drones/?rarity=excellent#roster', 'Filter F2P Drones (100%)', 'Blastie, Boomlet & Sentinel', False),
        (f'{P}tier-list/', 'Full Tier List', 'Weapons, fighters & gear', False),
        (f'{P}ja/drones/', '日本語ドローン攻略', '全7種比較（日文）', False),
    ])

    parts = [
        ('roster', 'All 7 Drones Filter & Comparison', d_filter),
        ('scaling', 'Unlock Milestone & 1–10 Star Inheritance Scaling', scaling_html),
        ('skills', 'Full Star Skill Trees (1★ / 2★ / 4★ / 7★ / 10★)', ''.join(all_skills)),
    ]
    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Drones</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Drones</span><h1>Survivor: Ace Drones Guide: All 7 Drones, Unlock &amp; 150% Inheritance</h1>'
        f'<p class="answer">Drones unlock at Chapter 24 Wave 10 with 2 active wingman slots. Thunderwing (#1, slow + boss tracking) and Cannon (#2, piercing Flaming Fist) are the clear top picks because Epic drones inherit 150% of your fighter stats at 10★ versus 100% for the 5 Excellent drones—and 100% free resets let you upgrade F2P placeholders with zero loss.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{P}ja/drones/" lang="ja">日本語：ドローン解放条件・最強ランキング →</a> · <a href="{P}zh-hant/pilots-fighters/#drones" lang="zh-Hant">繁中：全 7 台僚機攻略 →</a></p>'
        f'{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('Survivor: Ace Drones FAQ', faqs)
        + f'<section class="related"><h2>Next guides</h2><a href="{P}build-planner/?d1=thunderwing&amp;d2=cannon">Test Drones in Build Planner →</a><a href="{P}pilots-fighters/">10 Fighters &amp; 24 Pilots →</a><a href="{P}weapons-equipment/">All 11 Weapons &amp; 5 Chip Sets →</a><a href="{P}beginners-guide/">Beginner’s Guide (Ch. 1–24 Unlocks) →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='en', content=True, image=IMG + 'sa-drones-combat.webp', fmt='database', tools=True)


def en_pilots_fighters(shell):
    path = P + 'pilots-fighters/'
    title = 'Survivor: Ace Fighters & Pilots — 10 Planes & 24 Pilots'
    desc = 'Complete Survivor: Ace database for all 10 fighters (3-skill mixing) and 24 pilots (+50% element scaling), with element filters and Build Planner links.'

    f_rows_html = []
    for f in DATA['fighters']:
        f_rows_html.append(
            f'<tr id="f-{escape(f["slug"])}" data-slug="{escape(f["slug"])}" '
            f'data-tier="{escape(f["tier"])}" data-atk="{f["atk5"]}" data-rank="{f["tier_rank"]}" '
            f'data-name="{escape(f["name"])}" data-extra="{escape(f["zh"] + " " + f["ja"] + " " + f["skill"])}">'
            f'<td>{tier_pill(f["tier"])}</td>'
            f'<td>{entity_cell(f["name"], FIGHTER_ICONS.get(f["slug"]), f["obtain"])}</td>'
            f'<td><strong>{escape(f["skill"])}</strong></td>'
            f'<td>+{f["atk5"]}</td>'
            f'<td>{escape(f["role"])}</td>'
            f'<td><a class="sa-inline-cta" href="{P}build-planner/?fighter={escape(f["slug"])}">Test →</a></td>'
            f'</tr>'
        )
    f_rows_html.append('<tr data-empty-row hidden><td colspan="6">No fighters match this filter. Click Reset to view all 10 planes.</td></tr>')

    f_filter = (
        '<div data-sa-filter data-deep-params="fighter" data-count-unit="fighters">'
        '<div class="sa-filter-bar">'
        '<div class="sa-filter-field"><label for="ff-q">Search fighter / skill</label><input id="ff-q" type="search" data-filter-search placeholder="e.g. Nightmare, Phantom, Corrosion..."></div>'
        '<div class="sa-filter-field"><label for="ff-tier">Tier</label><select id="ff-tier" data-filter-key="tier"><option value="all">All tiers (10)</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option></select></div>'
        '<div class="sa-filter-field"><label for="ff-sort">Sort by</label><select id="ff-sort" data-sort-select><option value="rank:asc">Meta Rank (S → C)</option><option value="atk:desc">5★ ATK (High → Low)</option><option value="name:asc">Name (A → Z)</option></select></div>'
        '<button type="button" class="sa-btn-sm" data-filter-reset>Reset</button>'
        '</div>'
        '<div class="sa-filter-meta"><span data-filter-count aria-live="polite">Showing 10 of 10 fighters</span>'
        f'<a class="sa-inline-cta" href="{P}build-planner/?f1=nightmare&amp;f2=phantom&amp;f3=black-knight">Load Top 3 Passives →</a></div>'
        '<div class="table-wrap"><table data-filter-table><thead><tr><th>Tier</th><th>Fighter &amp; Unlock</th><th>Plane Skill</th><th>5★ ATK</th><th>Role &amp; Highlights</th><th>Planner</th></tr></thead>'
        f'<tbody>{"".join(f_rows_html)}</tbody></table></div></div>'
    )

    f_details = ''.join(
        f'<details><summary>{escape(f["name"])} — {escape(f["skill"])} (+{f["atk5"]} ATK at 5★)</summary><ul>'
        + ''.join(f'<li>{escape(s)}</li>' for s in f['stars'])
        + '</ul></details>'
        for f in DATA['fighters'] if f['has_skill']
    )

    fighters_sec = (
        '<p>Seven of the 10 fighters unlock an independent plane skill at 1★ that upgrades through 5★, while Guardian, Ranger and Vanguard only grant flat ATK. Once you unlock multiple planes, you can fly your preferred frame while <strong>mixing up to 3 distinct fighter passive skills simultaneously</strong>. F2P players should unlock <strong>Scorpion</strong> (Star Coin shop / 7-Day Sprint) and <strong>Falcon</strong> (free at Guild Lv. 7) before targeting <strong>Phantom</strong> (Cozy Winter Wish) and <strong>Nightmare</strong> (Snow Expedition).</p>'
        + f_filter
        + media_gallery([
            ('sa-boss-dodge.webp', 'Fighter maneuvering at bottom screen against red boss bullet patterns in Survivor: Ace', True),
            ('sa-multi-boss-stages.webp', 'Promotional collage of multi-chapter Survivor: Ace boss formations showing mech gunships and alien squadrons', False),
        ])
        + '<h3>1★–5★ Fighter Skill Breakdown (All 7 Skill Planes)</h3>'
        + f_details
    )

    p_rows_html = []
    tier_order = {'S': 1, 'A': 2, 'B': 3, 'C': 4}
    for idx, p in enumerate(DATA['pilots'], 1):
        p_rows_html.append(
            f'<tr id="p-{escape(p["slug"])}" data-slug="{escape(p["slug"])}" '
            f'data-elem="{escape(p["element"])}" data-tier="{escape(p["tier"])}" '
            f'data-rank="{tier_order.get(p["tier"], 9)}{idx:02d}" data-name="{escape(p["name"])}" '
            f'data-extra="{escape(p["zh"] + " " + p["ja"] + " " + p["weapon"] + " " + p["exclusive"])}">'
            f'<td>{tier_pill(p["tier"])}</td>'
            f'<td>{entity_cell(p["name"], PILOT_ICONS.get(p["slug"]), p["bonus5"])}</td>'
            f'<td><a href="{P}weapons-equipment/?weapon={escape(p["weapon_slug"])}">{escape(p["weapon"])}</a></td>'
            f'<td>{elem_badge(p["element"])}</td>'
            f'<td><strong>{escape(p["exclusive"])}:</strong> {escape(p["summary"])}</td>'
            f'<td><a class="sa-inline-cta" href="{P}build-planner/?pilot={escape(p["slug"])}">Pair →</a></td>'
            f'</tr>'
        )
    p_rows_html.append('<tr data-empty-row hidden><td colspan="6">No pilots match this filter. Click Reset to view all 24 pilots.</td></tr>')

    p_filter = (
        '<div data-sa-filter data-deep-params="pilot,entity" data-count-unit="pilots">'
        '<div class="sa-filter-bar">'
        '<div class="sa-filter-field"><label for="pf-q">Search pilot / weapon / skill</label><input id="pf-q" type="search" data-filter-search placeholder="e.g. Master Capy, Pharaoh, Solar Beam..."></div>'
        '<div class="sa-filter-field"><label for="pf-elem">Element</label><select id="pf-elem" data-filter-key="elem"><option value="all">All 6 elements (24)</option>'
        + ''.join(f'<option value="{e["id"]}">{e["name"]}</option>' for e in DATA['elements'])
        + '</select></div>'
        '<div class="sa-filter-field"><label for="pf-tier">Tier</label><select id="pf-tier" data-filter-key="tier"><option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option></select></div>'
        '<div class="sa-filter-field"><label for="pf-sort">Sort by</label><select id="pf-sort" data-sort-select><option value="rank:asc">Tier (S → C)</option><option value="name:asc">Name (A → Z)</option><option value="elem:asc">Element</option></select></div>'
        '<button type="button" class="sa-btn-sm" data-filter-reset>Reset</button>'
        '</div>'
        '<div class="sa-filter-meta"><span data-filter-count aria-live="polite">Showing 24 of 24 pilots</span>'
        f'<a class="sa-inline-cta" href="{P}build-planner/">Check Pilot Synergy in Planner →</a></div>'
        '<div class="table-wrap"><table data-filter-table><thead><tr><th>Tier</th><th>Pilot &amp; 5★ Bonus</th><th>Signature Weapon</th><th>Element</th><th>Exclusive Skill</th><th>Planner</th></tr></thead>'
        f'<tbody>{"".join(p_rows_html)}</tbody></table></div></div>'
    )

    pilots_sec = (
        '<p>Every starred pilot (except Cowboy Meow’s +500 flat ATK) grants <strong>+10% matching element damage and +10% Crit Damage per star</strong> (+50% each at 5★). Focus star upgrades on <strong>one carry pilot matching your main weapon</strong> rather than spreading shards across the roster; other unlocked pilots can still contribute through passive skill slots.</p>'
        + p_filter
    )

    faqs = [
        ('What are the best fighters to mix in the 3 passive slots?', 'Nightmare + Phantom + Black Knight (or Scorpion for Poison builds / Falcon for F2P) is the strongest 3-skill fighter passive combination.'),
        ('Which pilot should I star up first?', 'Invest all stars into the single pilot matching your primary weapon element—such as Adventurer/Mummy Meow (Rapid Autocannon), Pharaoh Blaze/Alie (HE Missile), Sparkle Bunny (Arc Blaster) or Master Capy (Energy Blade).'),
        ('Which fighters have no plane skill?', 'Guardian, Ranger and Vanguard only add flat ATK (+400 / +400 / +150 at 5★) and have no active plane skill. Replace them as soon as you unlock Falcon, Scorpion or Night Blade.'),
    ]

    strip = action_strip([
        (f'{P}build-planner/?f1=nightmare&f2=phantom&f3=black-knight', 'Test 3-Passive Mix', 'Open top fighters in Planner', True),
        (f'{P}pilots-fighters/?elem=fire#pilots', 'Filter Fire Pilots', 'Alie, Pharaoh Blaze, Vampire Count', False),
        (f'{P}pilots-fighters/?elem=energy#pilots', 'Filter Energy Pilots', 'Master Capy, Bounty Hunter', False),
        (f'{P}weapons-equipment/', 'All 11 Weapons & Gear', 'Check signature breakthroughs', False),
        (f'{P}drones/', 'All 7 Drones Guide', '150% Epic inheritance', False),
    ])

    parts = [
        ('fighters', 'All 10 Fighters Filter & 3-Skill Passive Mixing', fighters_sec),
        ('pilots', 'All 24 Pilots Filter & Signature Weapons', pilots_sec),
    ]
    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Pilots &amp; Fighters</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Roster</span><h1>Survivor: Ace Fighters &amp; Pilots Guide: All 10 Planes &amp; 24 Pilots</h1>'
        f'<p class="answer">Nightmare and Phantom lead the 10-fighter roster (mix up to 3 distinct fighter passives at once, using free Guild Falcon and Star Coin Scorpion as F2P bridges). Pair your main weapon with a same-element 5★ carry pilot (+50% element damage and +50% Crit Damage)—click any row below to load it directly into the Build Planner.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{P}zh-hant/pilots-fighters/" lang="zh-Hant">繁體中文：戰機、駕駛員與僚機 →</a> · <a href="{P}ja/pilots-fighters/" lang="ja">日本語：最強パイロット＆ファイター →</a></p>'
        f'{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('Fighters & Pilots FAQ', faqs)
        + f'<section class="related"><h2>Next guides</h2><a href="{P}build-planner/">Interactive Build Planner →</a><a href="{P}weapons-equipment/">All 11 Weapons &amp; 5 Chip Sets →</a><a href="{P}drones/">All 7 Drones Guide →</a><a href="{P}tier-list/">Full Tier List →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='en', content=True, image=IMG + 'sa-boss-dodge.webp', fmt='database', tools=True)


def make_tool_pages(shell):
    return [
        build_planner_page(shell),
        en_weapons_equipment(shell),
        en_drones(shell),
        en_pilots_fighters(shell),
    ]
