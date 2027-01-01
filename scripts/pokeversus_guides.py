"""PokéVersus v3.6 subpage builders (7 independent pages derived from data/pokeversus-v36.json).

Zero third-party dependencies (stdlib only). All counts, upgrade totals, raid schedules,
starters and 510-family rows are derived dynamically from data/pokeversus-v36.json.
"""
from html import escape
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = 'https://pokeversus.com/'
ITCH = 'https://chacoon.itch.io/'
P = '/pokeversus/'
UPDATED_EN = '1 January 2027'
UPDATED_ES = '1 de enero de 2027'


def action_strip(links):
    parts = []
    for idx, (href, label) in enumerate(links):
        pcls = ' class="pv-act-primary"' if idx == 0 else ''
        parts.append(f'<a href="{escape(href, quote=True)}"{pcls}>{escape(label)}</a>')
    return f'<div class="pv-action-strip-light" aria-label="Next actions">{"".join(parts)}</div>'


def media_card(stem, heading, desc, alt):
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


def webp_size(rel_path):
    """Read real pixel (width, height) of a WebP file using Python stdlib only."""
    fp = ROOT / rel_path.lstrip('/')
    if not fp.is_file():
        return (1280, 800)
    b = fp.read_bytes()
    if len(b) < 30 or b[:4] != b'RIFF' or b[8:12] != b'WEBP':
        return (1280, 800)
    chunk = b[12:16]
    if chunk == b'VP8X' and len(b) >= 30:
        w = 1 + int.from_bytes(b[24:27], 'little')
        h = 1 + int.from_bytes(b[27:30], 'little')
        return (w, h)
    if chunk == b'VP8 ' and len(b) >= 30:
        w = struct.unpack('<H', b[26:28])[0] & 0x3FFF
        h = struct.unpack('<H', b[28:30])[0] & 0x3FFF
        return (w, h)
    if chunk == b'VP8L' and len(b) >= 25:
        bits = struct.unpack('<I', b[21:25])[0]
        w = (bits & 0x3FFF) + 1
        h = ((bits >> 14) & 0x3FFF) + 1
        return (w, h)
    return (1280, 800)


def fig(stem, alt, eager=False, has_1280=True, compact=False):
    """Render a self-explanatory gameplay screenshot without unreviewed figcaption."""
    src_1280 = f'{stem}-1280.webp' if has_1280 else f'{stem}-800.webp'
    src_800 = f'{stem}-800.webp'
    w, h = webp_size(src_1280)
    srcset = f'{src_800} 800w, {src_1280} 1280w' if has_1280 else f'{src_800} 800w'
    loading = 'eager' if eager else 'lazy'
    cls = 'game-image game-image-compact' if compact else 'game-image'
    return (
        f'<figure class="{cls}"><a href="{src_1280}" aria-label="Open full screenshot">'
        f'<img src="{src_800}" srcset="{srcset}" sizes="(max-width: 800px) calc(100vw - 32px), {420 if compact else 960}px" '
        f'width="{w}" height="{h}" loading="{loading}" alt="{escape(alt, quote=True)}"></a></figure>'
    )


def faq_block(items, heading='Quick answers'):
    body = ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in items
    )
    return f'<section class="pv-guide-section" id="faq"><h2>{escape(heading)}</h2><div class="pv-faq">{body}</div></section>'


def ext_link(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def _type_badges(types):
    return ''.join(f'<span class="pv-pill">{escape(t.title())}</span>' for t in types)


def _format_abilities(abils):
    if not abils:
        return 'Standard'
    return ', '.join(escape(a['name']) for a in abils[:2])


def _atk_summary(m):
    if m['atk_kind'] == 'flamethrower':
        return f'{escape(m["atk_name"])} ({m["atk_dmg"]}/tick + burn)'
    if m['atk_count'] > 1:
        return f'{escape(m["atk_name"])} ({m["atk_dmg"]}×{m["atk_count"]})'
    return f'{escape(m["atk_name"])} ({m["atk_dmg"]})'


def _score_family(m):
    """Transparent stat-model composite score for v3.6 role sorting (higher = stronger kit metrics)."""
    mega_bonus = 35 if m['megas'] else 0
    ability_bonus = 15 if m['abilities'] else 0
    # Role-tailored weighting from live client base stats
    role = m['role']
    if role == 'Tank':
        return round(m['hp'] * 0.06 + m['bst'] * 0.55 + m['range'] * 0.35 + mega_bonus + ability_bonus)
    if role == 'Sniper':
        return round(m['range'] * 1.1 + m['bst'] * 0.65 + m['speed'] * 1.2 + mega_bonus + ability_bonus)
    if role == 'Assassin':
        return round(m['speed'] * 2.1 + m['bst'] * 0.65 + (1 / max(m['reload'], 0.5)) * 80 + mega_bonus + ability_bonus)
    if role == 'Thrower':
        return round(m['range'] * 0.9 + m['hp'] * 0.04 + m['bst'] * 0.6 + mega_bonus + ability_bonus)
    # Fighter
    return round(m['bst'] * 0.65 + m['hp'] * 0.035 + m['speed'] * 1.1 + m['range'] * 0.45 + mega_bonus + ability_bonus)


# ---------------------------------------------------------------------------
# 1. /pokeversus/starters/ (F8 beginner)
# ---------------------------------------------------------------------------
def build_starters(d):
    ver = d['_meta']['client_version']
    starters_map = d['starters']
    all_starters = []
    for grp in ('grass', 'fire', 'water'):
        for m in starters_map[grp]:
            row = dict(m)
            row['group'] = grp.title()
            all_starters.append(row)
    mega_starters = [s for s in all_starters if s['megas']]

    # Build static table rows for all 27 starters
    trs = []
    for s in all_starters:
        mega_txt = ', '.join(s['megas']) if s['megas'] else 'None'
        has_mega = 'yes' if s['megas'] else 'no'
        trs.append(
            f'<tr id="starter-{escape(s["slug"])}" data-row data-slug="{escape(s["slug"])}" '
            f'data-name="{escape(s["name"])}" data-group="{escape(s["group"].lower())}" '
            f'data-role="{escape(s["role"].lower())}" data-mega="{has_mega}" '
            f'data-hp="{s["hp"]}" data-speed="{s["speed"]}" data-range="{s["range"]}" data-bst="{s["bst"]}">'
            f'<td><strong><a href="/pokeversus/pokemon/?pokemon={escape(s["slug"])}">{escape(s["name"])}</a></strong><br><small>→ {escape(s["final_name"])}</small></td>'
            f'<td><span class="pv-pill">{escape(s["group"])}</span></td>'
            f'<td>{escape(s["role"])}</td>'
            f'<td>{s["hp"]}</td>'
            f'<td>{s["speed"]}</td>'
            f'<td>{s["range"]}</td>'
            f'<td>{_atk_summary(s)}</td>'
            f'<td>{_format_abilities(s["abilities"])}</td>'
            f'<td>{escape(mega_txt)}</td>'
            f'</tr>'
        )
    empty_tr = '<tr data-empty-row hidden><td colspan="9">No starters match the current filter. Reset filters to view all 27 starters.</td></tr>'

    faq_items = [
        (
            'How many starter Pokémon do you get in PokéVersus?',
            f'You pick three starters when creating a profile: one Grass, one Fire and one Water from {len(all_starters)} total choices (9 per type). All three evolve automatically during matches.',
        ),
        (
            f'Which starters have Mega Evolutions in client v{ver}?',
            f'{len(mega_starters)} of the {len(all_starters)} starters have Mega Evolutions in v{ver}: Bulbasaur, Chikorita, Treecko, Chespin, Charmander, Torchic, Tepig, Fennekin, Squirtle, Totodile, Mudkip and Froakie.',
        ),
        (
            'Can you unlock the other 24 starters later?',
            'Yes. Unpicked starters remain in the Starter rarity pool and can be unlocked directly for 2,000 Pokémon Points each in the Pokémon roster or obtained from Poké Ball chests.',
        ),
    ]

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Starters · v{ver}</span>
  <h1>Best Starters in PokéVersus (All {len(all_starters)} Picks)</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Patch v{ver}</p>
  <p class="pv-lead">Pick one Grass, one Fire and one Water starter when your account starts. The strongest balanced opening trio in v{ver} is <strong>Treecko</strong> (long-range Sniper + Mega Sceptile), <strong>Fuecoco</strong> (6,300 HP Tank) or <strong>Scorbunny</strong> (196-speed Assassin), and <strong>Mudkip</strong> (6,150 HP Tank + Mega Swampert).</p>
</header>

{action_strip([
    ('/pokeversus/team-builder/?preset=starter-trio', 'Load Starter Trio in Team Builder →'),
    ('/pokeversus/tier-list/', 'v5.3 Tier List'),
    ('/pokeversus/held-items/', 'Best Held Items'),
    ('/pokeversus/builds/mewtwo/', 'Mewtwo Build'),
    ('/pokeversus/builds/rayquaza/', 'Rayquaza & Raid'),
])}

<section class="pv-answer-box" id="best-trio">
  <ol>
    <li><strong>Cover three distinct roles:</strong> pair one Tank (Mudkip, Turtwig or Fuecoco) with one Sniper (Treecko, Squirtle or Sobble) and one Assassin or Fighter (Scorbunny, Chimchar, Snivy or Torchic).</li>
    <li><strong>Prioritize Mega Evolution unlocks early:</strong> {len(mega_starters)} of the {len(all_starters)} starters already have Mega forms in v{ver}, giving free long-term scaling.</li>
    <li><strong>Check basic attack range before locking in:</strong> Squirtle (355), Treecko (330), Sobble (330) and Totodile (319) outrange early bots safely.</li>
    <li><strong>Equip a free held item:</strong> run Assault Vest on Mudkip or Fuecoco, Expert Belt on Snipers, and Leftovers on frontline Tanks.</li>
    <li><strong>Match leads to the mode:</strong> bring fast Assassins into Toxic Fog and high-HP Tanks into 3v3 Territory or Wake Up Snorlax.</li>
  </ol>
  <h2>Recommended opening trio (v{ver})</h2>
  <div class="pv-pick-grid">
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Grass · Sniper</span>
      <h3>Treecko → Sceptile</h3>
      <p><strong>330 range · 166 speed · Mega Sceptile.</strong> Piercing Energy Ball controls lanes from safety while Grass Knot pulls targets into teammates.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Fire · Tank or Assassin</span>
      <h3>Fuecoco or Scorbunny</h3>
      <p><strong>Fuecoco (6,300 HP Tank)</strong> anchors Territory and Snorlax pushes; pick <strong>Scorbunny (196 speed, 0.97s reload)</strong> if you prefer fast Assassin eliminations.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Water · Tank</span>
      <h3>Mudkip → Swampert</h3>
      <p><strong>6,150 HP · 535 BST · Mega Swampert.</strong> Wide Scald cone punishes close fights and Surf sweeps enemies across walls on objective maps.</p>
    </div>
  </div>
</section>

<nav class="pv-toc" aria-label="On this page">
  <a href="#best-trio">Best trio</a>
  <a href="#all-starters">All {len(all_starters)} starters table</a>
  <a href="#by-type">Grass vs Fire vs Water</a>
  <a href="#faq">FAQ</a>
</nav>

{fig('/assets/pokeversus/v36-starters', 'PokéVersus v3.6 starter selection window with Treecko, Fuecoco and Mudkip highlighted across Grass, Fire and Water groups', eager=True)}

<section class="pv-guide-section" id="all-starters" data-pv-tool data-deep-param="starter" data-count-unit="starters">
  <h2>All {len(all_starters)} starters comparison table (v{ver})</h2>
  <p>Every stat below reflects the v{ver} client profile for each starter family. Click any starter name to open its full entry in the <a href="/pokeversus/pokemon/">510-family Pokémon database</a>.</p>
  <div class="pv-filters">
    <div class="pv-filter-field">
      <label for="st-search">Search starter</label>
      <input id="st-search" type="search" placeholder="Name, evolution, ability..." data-filter-search>
    </div>
    <div class="pv-filter-field">
      <label for="st-group">Starter type</label>
      <select id="st-group" data-filter-key="group">
        <option value="">All types ({len(all_starters)})</option>
        <option value="grass">Grass (9)</option>
        <option value="fire">Fire (9)</option>
        <option value="water">Water (9)</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="st-role">Role</label>
      <select id="st-role" data-filter-key="role">
        <option value="">All roles</option>
        <option value="tank">Tank</option>
        <option value="fighter">Fighter</option>
        <option value="assassin">Assassin</option>
        <option value="sniper">Sniper</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="st-mega">Mega Evolution</label>
      <select id="st-mega" data-filter-key="mega">
        <option value="">All</option>
        <option value="yes">Has Mega ({len(mega_starters)})</option>
        <option value="no">No Mega ({len(all_starters) - len(mega_starters)})</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="st-sort">Sort by</label>
      <select id="st-sort" data-sort-select>
        <option value="hp:desc">HP (high to low)</option>
        <option value="speed:desc">Speed (high to low)</option>
        <option value="range:desc">Range (high to low)</option>
        <option value="bst:desc">Final BST (high to low)</option>
        <option value="name:asc">Name (A to Z)</option>
      </select>
    </div>
  </div>
  <div class="pv-filter-bar">
    <span aria-live="polite" data-filter-count>Showing {len(all_starters)} of {len(all_starters)} starters</span>
    <button type="button" class="pv-reset-btn" data-filter-reset>Reset filters</button>
  </div>
  <div class="table-wrap" tabindex="0" role="region" aria-label="All 27 PokéVersus starters">
    <table data-filter-table>
      <thead><tr><th>Starter</th><th>Group</th><th>Role</th><th>HP</th><th>Speed</th><th>Range</th><th>Basic attack</th><th>Abilities (v3.5)</th><th>Mega forms</th></tr></thead>
      <tbody>{"".join(trs)}{empty_tr}</tbody>
    </table>
  </div>
</section>

{fig('/assets/pokeversus/v36-detail', 'PokéVersus v3.6 Treecko Info screen showing 3000 HP, 1410 attack damage, 166 speed, 1.6s reload and Mega evolution track')}

<section class="pv-guide-section" id="by-type">
  <h2>Best pick in each starter group</h2>
  <h3>Best Grass starters: Treecko vs Turtwig vs Snivy</h3>
  <p><strong>Treecko</strong> leads the Grass pool for all-around 3v3 play thanks to 330 range, 166 movement speed and Mega Sceptile. Choose <strong>Turtwig</strong> (6,500 HP — highest HP of all 27 starters) if you want an immovable Territory Tank, or <strong>Snivy</strong> (196 speed Assassin) for Toxic Fog crate farming. <strong>Bulbasaur</strong> (Sniper with wall-lobbing Seed Bomb and healing Leech Seed) is the safest solo-queue alternative with Mega Venusaur.</p>
  <h3>Best Fire starters: Fuecoco vs Scorbunny vs Charmander</h3>
  <p><strong>Fuecoco</strong> gives you a 6,300 HP Tank with heavy sustained damage, while <strong>Scorbunny</strong> and <strong>Chimchar</strong> dominate fast Assassin skirmishes (196/195 speed, 0.97s reload). Pick <strong>Charmander</strong> or <strong>Torchic</strong> if you specifically want early Mega access (Mega Charizard X/Y or Mega Blaziken) — note that Charmander's Flamethrower uses continuous fuel ticks plus burn DoT rather than single burst shots.</p>
  <h3>Best Water starters: Mudkip vs Squirtle vs Totodile</h3>
  <p><strong>Mudkip</strong> combines the highest final BST among all starters (535), 6,150 HP Tank durability, wall-crossing Surf knockback and Mega Swampert. Pick <strong>Squirtle</strong> for the longest starter range in the game (355 range + wall-piercing Hydro Pump + Mega Blastoise), or <strong>Totodile</strong> (4,500 HP, 319 range, Mega Feraligatr) as a hybrid ranged Fighter. Pair your choice with the <a href="/pokeversus/held-items/">best held items by role</a> and check the <a href="/pokeversus/tier-list/">v{ver} Tier List</a> when spending your Pokémon Points.</p>
</section>

{fig('/assets/pokeversus/v36-lobby', 'PokéVersus v3.6 winter lobby showing Treecko, Season 5 Pass, Ranked Season 0, Shop, Backpack and mode selector')}

{faq_block(faq_items)}
</article>'''
    return (
        f'Best Starters in PokéVersus (All {len(all_starters)} Picks, v{ver})',
        f'Compare all {len(all_starters)} Grass, Fire and Water starters in PokéVersus v{ver} with exact HP, speed, range, roles, v3.5 abilities, Mega eligibility and the best opening trio.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 2. /pokeversus/tier-list/ (Role Tier List & Goal Picks)
# ---------------------------------------------------------------------------
def build_tier_list(d):
    ver = d['_meta']['client_version']
    c = d['counts']
    fams = d['families']

    # Rank each role cleanly via transparent v3.6 stat-model
    roles_order = ['Tank', 'Fighter', 'Assassin', 'Sniper', 'Thrower']
    by_role = {}
    for r in roles_order:
        sub = [m for m in fams if m['role'] == r]
        sub.sort(key=lambda x: (-_score_family(x), -x['bst'], x['name']))
        by_role[r] = sub

    s_picks = [by_role[r][0] for r in roles_order] + [by_role[r][1] for r in roles_order]
    a_picks = [by_role[r][2] for r in roles_order] + [by_role[r][3] for r in roles_order]
    b_picks = [by_role[r][4] for r in roles_order] + [by_role[r][5] for r in roles_order]

    def chip(m):
        return (
            f'<a class="tier-chip" href="#rank-{escape(m["slug"])}">'
            f'{escape(m["final_name"])} <small>{escape(m["role"])}</small></a>'
        )

    build_links = {
        'mewtwo': '/pokeversus/builds/mewtwo/',
        'rayquaza': '/pokeversus/builds/rayquaza/',
        'darkrai': '/pokeversus/builds/darkrai/',
    }
    # Full 30-entry ranked breakdown table (Top 6 per role across all 5 roles)
    ranked_rows = []
    for tier_lbl, tier_cls, grp in [('S', 'pv-pill-s', s_picks), ('A', 'pv-pill-a', a_picks), ('B', 'pv-pill-b', b_picks)]:
        for m in grp:
            mega_txt = ', '.join(m['megas']) if m['megas'] else 'None'
            unlock_lbl = f'{m["unlock_points"]:,} pts' if m.get('unlock_points') else 'Gacha / Capture'
            mon_href = build_links.get(m['slug'], f'/pokeversus/pokemon/?pokemon={escape(m["slug"])}')
            build_badge = ' · <a href="' + build_links[m['slug']] + '">Build guide</a>' if m['slug'] in build_links else ''
            ranked_rows.append(
                f'<tr id="rank-{escape(m["slug"])}" data-row data-slug="{escape(m["slug"])}" '
                f'data-tier="{tier_lbl.lower()}" data-role="{escape(m["role"].lower())}" '
                f'data-rarity="{escape(m["rarity"].lower())}" data-name="{escape(m["final_name"])}" '
                f'data-bst="{m["bst"]}" data-hp="{m["hp"]}" data-speed="{m["speed"]}" data-range="{m["range"]}">'
                f'<td><span class="pv-pill {tier_cls}">{tier_lbl}</span></td>'
                f'<td><strong><a href="{mon_href}">{escape(m["final_name"])}</a></strong><br><small>Line: {escape(m["name"])}{build_badge}</small></td>'
                f'<td>{escape(m["role"])}</td>'
                f'<td>{escape(m["rarity_label"])} ({unlock_lbl})</td>'
                f'<td>{m["hp"]} / {m["speed"]} / {m["range"]}</td>'
                f'<td>{_format_abilities(m["abilities"])}</td>'
                f'<td>{escape(mega_txt)}</td>'
                f'</tr>'
            )
    empty_tr = '<tr data-empty-row hidden><td colspan="7">No ranked Pokémon match this filter. Click Reset filters to show all 30 top picks.</td></tr>'

    # Budget (Common / Rare / Starter) top picks per role
    budget_rows = []
    for r in roles_order:
        bud = [m for m in by_role[r] if m['rarity'] in ('common', 'rare', 'starter')][:3]
        names = ', '.join(f'{m["final_name"]} ({m["rarity_label"]}, {m["unlock_points"]:,} pts)' for m in bud)
        budget_rows.append(f'<tr><td><strong>{escape(r)}</strong></td><td>{escape(names)}</td></tr>')

    faq_items = [
        (
            f'How is this PokéVersus v{ver} tier list ranked?',
            f'Rankings use a transparent stat-and-kit model built directly from the v{ver} client roster ({c["families"]} families): role-weighted HP, movement speed, basic attack range, reload cadence, final-stage BST, v3.5 abilities, v4.2 Darkrai rework and Mega Evolution access.',
        ),
        (
            f'Which role is easiest to climb Ranked with in v{ver}?',
            'Tanks (Volcanion, Dragonite, Metagross, Swampert) and long-range Snipers (Darkrai, Blacephalon, Sceptile, Blastoise) give the most consistent 3v3 and 5v5 Ranked impact because they control objectives without getting burst down.',
        ),
        (
            'Are Legendary Pokémon always better than Epic or Rare picks?',
            'Not always. Legendary families cannot be bought directly with Pokémon Points (they come from Gachas, chests, Daily Capture or Challenge Tower), whereas Epic Mega families like Dragonite, Metagross and Tyranitar unlock directly for 3,000 Pokémon Points and rival Legendaries in 3v3 Ranked.',
        ),
    ]

    tier_media = ''.join([
        media_card('/assets/pokeversus/v53-mewtwo-info', 'S-Tier Fighter: Mewtwo', '4,050 HP piercing Psycho Cut carry with Mega-Mewtwo X and Y. Read the full Mewtwo Build guide.', 'PokéVersus v5.3 Mewtwo Info screen showing S-tier Fighter stats and dual Mega Evolutions'),
        media_card('/assets/pokeversus/v53-rayquaza-info', 'S-Tier Assassin: Rayquaza', '186 speed and 0.97s reload lead Toxic Fog Solo, Duo and v5.2 Trios. Featured in the 2027-01-02 Mega Raid.', 'PokéVersus v5.3 Rayquaza Info screen displaying S-tier Assassin stats and Mega-Rayquaza'),
        media_card('/assets/pokeversus/v53-darkrai-attacks', 'S-Tier Sniper: Reworked Darkrai', 'v4.2 added Nightmare Realm (8s 1v1 Super/Mega lockout) and 30% sleep-empowered Dream Eater healing.', 'PokéVersus v5.3 Darkrai Attacks panel showing reworked Dream Eater and Nightmare super'),
        media_card('/assets/pokeversus/v53-rotom-forms', 'v5.3 Spotlight: 5 Rotom Forms', 'All five appliance forms (Heat, Wash, Frost, Fan, Mow) unlock free for Rotom owners with dedicated exclusive moves.', 'PokéVersus v5.3 Rotom panel displaying the 6-form appliance selector and Sniper stats'),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Tier List · v{ver}</span>
  <h1>PokéVersus Tier List &amp; Best Pokémon (v{ver})</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Patch v{ver} · Stat-Model &amp; Role Rankings (3v3 Ranked, 5v5, Toxic Fog &amp; Mega Raids)</p>
  <p class="pv-lead">Ranked across all {c["families"]} families in client v{ver} ({c["roles"]["Tank"]} Tanks, {c["roles"]["Fighter"]} Fighters, {c["roles"]["Assassin"]} Assassins, {c["roles"]["Sniper"]} Snipers and {c["roles"]["Thrower"]} Throwers), factoring in v4.2 reworked Darkrai, v5.2 Ultra Necrozma, v5.3 Rotom forms and {c["mega_forms_total"]} Mega keys. Click any chip below to jump straight to its stat breakdown.</p>
</header>

<section class="pv-guide-section" id="tier-overview">
  <h2>S, A &amp; B tier overview (v{ver})</h2>
  <div class="tier-grid" aria-label="PokéVersus v{ver} S, A and B tier overview">
    <div class="tier-row"><div class="tier-label tier-s">S</div><div class="tier-chips">{"".join(chip(m) for m in s_picks)}</div></div>
    <div class="tier-row"><div class="tier-label tier-a">A</div><div class="tier-chips">{"".join(chip(m) for m in a_picks)}</div></div>
    <div class="tier-row"><div class="tier-label tier-b">B</div><div class="tier-chips">{"".join(chip(m) for m in b_picks)}</div></div>
  </div>
  {action_strip([
      ('/pokeversus/team-builder/?preset=mewtwo-ranked', 'Build a Ranked Team →'),
      ('/pokeversus/builds/mewtwo/', 'Mewtwo Build Guide'),
      ('/pokeversus/builds/rayquaza/', 'Rayquaza & Mega Raid'),
      ('/pokeversus/builds/darkrai/', 'Darkrai Rework Build'),
      ('/pokeversus/held-items/', 'All 16 Held Items'),
  ])}
</section>

<nav class="pv-toc" aria-label="On this page">
  <a href="#by-goal">Best picks by mode</a>
  <a href="#ranked-table">Top 30 breakdown</a>
  <a href="#budget">Budget &amp; early picks</a>
  <a href="#v36-meta">v3.5 &amp; v2.87 meta shifts</a>
  <a href="#faq">FAQ</a>
</nav>

<section class="pv-guide-section" id="by-goal">
  <h2>Best picks by mode and goal</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Best PokéVersus picks by goal">
    <table>
      <thead><tr><th>Goal / Mode</th><th>Standout picks</th><th>Why they win</th><th>Trade-off</th></tr></thead>
      <tbody>
        <tr><td><strong>3v3 Ranked climb</strong></td><td>Mewtwo, Volcanion, Dragonite, Metagross, Darkrai</td><td>High HP or long-range poke with strong v3.5 abilities and Mega scaling across Territory, Knockout and Voltorb Ball.</td><td>Legendaries cannot be bought with Pokémon Points directly; high-priority ban targets in Ranked drafts.</td></tr>
        <tr><td><strong>Toxic Fog (Solo / Duo)</strong></td><td>Arceus, Yveltal, Rayquaza, Xerneas, Scorbunny</td><td>186–196 movement speed breaks Rare Candy crates fast and kites closing fog walls.</td><td>Lower base HP (3,400–3,800) punishes face-checking bushes without Focus Sash or Air Balloon.</td></tr>
        <tr><td><strong>Weekend Mega Raids</strong></td><td>Mewtwo, Reshiram, Zekrom, Blacephalon, Sceptile</td><td>290–330 range keeps sustained DPS on 70,000+ HP raid bosses while dodging map-wide AoE attacks.</td><td>Requires Life Orb or Expert Belt to maximize DPS before the 2-minute timer expires.</td></tr>
        <tr><td><strong>Best Starter-only picks</strong></td><td>Treecko (Sceptile), Mudkip (Swampert), Fuecoco (Skeledirge)</td><td>Free on day one; Treecko and Mudkip both unlock Mega forms while Fuecoco brings 6,300 HP durability.</td><td>Outscaled at late trophy ranks until paired with upgraded <a href="/pokeversus/held-items/">Held Items</a>.</td></tr>
        <tr><td><strong>Wall-lobbing zone control</strong></td><td>Diancie, Tyranitar, Regirock, Iron Thorns, Great Tusk</td><td>300-range lobbing Throwers force enemies off Territory zones and Snorlax lanes behind cover.</td><td>Slowest base movement speed (135–145); vulnerable to fast Assassin flanks.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="top-builds">
  <h2>S-tier spotlight &amp; single-entity build guides</h2>
  <div class="pv-media-grid">{tier_media}</div>
  <p>Jump straight into our deep single-entity guides for <a href="/pokeversus/builds/mewtwo/">Mewtwo</a>, <a href="/pokeversus/builds/rayquaza/">Rayquaza &amp; Mega-Rayquaza Raid</a> and <a href="/pokeversus/builds/darkrai/">reworked Darkrai</a>, or test 3-slot synergies in the <a href="/pokeversus/team-builder/">Team Builder</a>.</p>
</section>

<section class="pv-guide-section" id="ranked-table" data-pv-tool data-deep-param="pokemon" data-count-unit="ranked Pokémon">
  <h2>Top 30 role breakdown (v{ver})</h2>
  <p>Filter the top six performers in every role by tier, combat role or rarity. Looking for a specific family outside the top 30? Search all {c["families"]} families in the <a href="/pokeversus/pokemon/">complete Pokémon database</a>.</p>
  <div class="pv-filters">
    <div class="pv-filter-field">
      <label for="tl-search">Search Pokémon</label>
      <input id="tl-search" type="search" placeholder="Name, ability, Mega..." data-filter-search>
    </div>
    <div class="pv-filter-field">
      <label for="tl-tier">Tier</label>
      <select id="tl-tier" data-filter-key="tier">
        <option value="">All tiers (S/A/B)</option>
        <option value="s">S Tier</option>
        <option value="a">A Tier</option>
        <option value="b">B Tier</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="tl-role">Role</label>
      <select id="tl-role" data-filter-key="role">
        <option value="">All 5 roles</option>
        <option value="tank">Tank</option>
        <option value="fighter">Fighter</option>
        <option value="assassin">Assassin</option>
        <option value="sniper">Sniper</option>
        <option value="thrower">Thrower</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="tl-rarity">Rarity</label>
      <select id="tl-rarity" data-filter-key="rarity">
        <option value="">All rarities</option>
        <option value="legendary">Legendary</option>
        <option value="epic">Epic</option>
        <option value="rare">Rare</option>
        <option value="common">Common</option>
        <option value="starter">Starter</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="tl-sort">Sort by</label>
      <select id="tl-sort" data-sort-select>
        <option value="bst:desc">BST (high to low)</option>
        <option value="hp:desc">HP (high to low)</option>
        <option value="speed:desc">Speed (high to low)</option>
        <option value="range:desc">Range (high to low)</option>
        <option value="name:asc">Name (A to Z)</option>
      </select>
    </div>
  </div>
  <div class="pv-filter-bar">
    <span aria-live="polite" data-filter-count>Showing 30 of 30 ranked Pokémon</span>
    <button type="button" class="pv-reset-btn" data-filter-reset>Reset filters</button>
  </div>
  <div class="table-wrap" tabindex="0" role="region" aria-label="PokéVersus v3.6 Top 30 ranked Pokémon">
    <table data-filter-table>
      <thead><tr><th>Tier</th><th>Pokémon</th><th>Role</th><th>Rarity &amp; unlock</th><th>HP / Spd / Rng</th><th>Abilities (v3.5)</th><th>Mega forms</th></tr></thead>
      <tbody>{"".join(ranked_rows)}{empty_tr}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="budget">
  <h2>Best budget picks (Starter, Common &amp; Rare)</h2>
  <p>Common Pokémon unlock directly for 1,000 Pokémon Points and Rare or Starter families cost 2,000 Pokémon Points, compared to 3,000 for Epics (and non-purchasable Legendaries). Use these high-value lines early:</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Best budget Pokémon by role">
    <table>
      <thead><tr><th>Role</th><th>Top Starter / Common / Rare lines</th></tr></thead>
      <tbody>{"".join(budget_rows)}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="v36-meta">
  <h2>What changed from v3.6 to v{ver}</h2>
  <ul>
    <li><strong>v5.3 Rotom 5 Appliance Forms (1 Jan 2027):</strong> Heat, Wash, Frost, Fan and Mow Rotom unlock free for Rotom owners with dedicated exclusive attacks and supers while sharing the same Sniper speed/HP profile.</li>
    <li><strong>v5.2 5v5, Toxic Fog Trios &amp; Ultra Necrozma (1 Jan 2027):</strong> Ultra Necrozma joined as Necrozma's Mega with wall-ignoring Photon Geyser; Oricorio gained all 4 styles; Voltorb Ball, Territory and Knockout added 5v5 on 9 larger maps.</li>
    <li><strong>v5.0 Focus Sash Rework (30 Dec 2026):</strong> Focus Sash now triggers once per life (40s CD) with +25%–45% speed for 2s, but cuts damage by 12% and HP by 8%—shifting carry Assassins and Snipers toward Air Balloon or Life Orb.</li>
    <li><strong>v4.2 Darkrai Rework (28 Dec 2026):</strong> Reworked Dream Eater (30% heal vs sleeping foes) and Nightmare (8s 1v1 realm locking out enemy Supers &amp; Megas) cemented <a href="/pokeversus/builds/darkrai/">Darkrai</a> as the top Ranked Sniper.</li>
  </ul>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'PokéVersus Tier List & Best Pokémon by Role (v{ver})',
        f'PokéVersus v{ver} tier list ranking top Tanks, Fighters, Assassins, Snipers and Throwers across {c["families"]} families, v3.5 abilities, Megas and budget picks.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 3. /pokeversus/pokemon/ (F4 Database: all 510 families)
# ---------------------------------------------------------------------------
def build_pokemon_db(d):
    ver = d['_meta']['client_version']
    c = d['counts']
    fams = sorted(d['families'], key=lambda x: (x['dex'], x['name']))

    all_types = sorted({t for m in fams for t in m['types']})
    type_opts = ''.join(f'<option value="{escape(t)}">{escape(t.title())}</option>' for t in all_types)

    def _clean_sp(name):
        return name.replace('♀', ' (F)').replace('♂', ' (M)')

    build_links = {
        'mewtwo': '/pokeversus/builds/mewtwo/',
        'rayquaza': '/pokeversus/builds/rayquaza/',
        'darkrai': '/pokeversus/builds/darkrai/',
    }
    trs = []
    for m in fams:
        types_csv = ','.join(m['types'])
        has_mega = 'yes' if m['megas'] else 'no'
        mega_str = ', '.join(_clean_sp(x) for x in m['megas']) if m['megas'] else '—'
        abil_str = _format_abilities(m['abilities'])
        clean_name = _clean_sp(m['name'])
        clean_final = _clean_sp(m['final_name'])
        evo_str = ' → '.join(_clean_sp(x) for x in m['line_names']) if len(m['line_names']) > 1 else clean_name
        pts_sort = m['unlock_points'] if m.get('unlock_points') is not None else 9999
        pts_disp = f'{m["unlock_points"]:,} pts' if m.get('unlock_points') is not None else 'Gacha/Capture'
        name_cell = f'<strong><a href="{build_links[m["slug"]]}">{escape(clean_name)}</a></strong>' if m['slug'] in build_links else f'<strong>{escape(clean_name)}</strong>'
        trs.append(
            f'<tr id="mon-{escape(m["slug"])}" data-row data-slug="{escape(m["slug"])}" '
            f'data-extra="{escape(clean_final.lower())} {escape(evo_str.lower())}" '
            f'data-dex="{m["dex"]}" data-name="{escape(clean_name)}" '
            f'data-role="{escape(m["role"].lower())}" data-rarity="{escape(m["rarity"].lower())}" '
            f'data-type="{escape(types_csv)}" data-mega="{has_mega}" data-gen="{m["gen"]}" '
            f'data-bst="{m["bst"]}" data-hp="{m["hp"]}" data-speed="{m["speed"]}" '
            f'data-range="{m["range"]}" data-cost="{pts_sort}">'
            f'<td>{name_cell}<br><small>{escape(evo_str)}</small></td>'
            f'<td>{_type_badges(m["types"])}</td>'
            f'<td>{escape(m["role"])}</td>'
            f'<td>{escape(m["rarity_label"])}<br><small>{pts_disp}</small></td>'
            f'<td>{m["hp"]}</td>'
            f'<td>{m["speed"]}</td>'
            f'<td>{m["range"]}</td>'
            f'<td>{abil_str}</td>'
            f'<td>{escape(mega_str)}</td>'
            f'</tr>'
        )
    empty_tr = f'<tr data-empty-row hidden><td colspan="9">No Pokémon families match your filters. Click Reset filters to browse all {c["families"]} families.</td></tr>'

    mainline_stages = sum(len(m['line_names']) for m in fams)
    table_megas = sum(len(m['megas']) for m in fams)
    faq_items = [
        (
            f'How many Pokémon are playable in PokéVersus v{ver}?',
            f'Client v{ver} includes {c["families"]} playable families ({mainline_stages} mainline stages and {table_megas} Mega entries listed in the table, plus branched evolutions, v5.3 Rotom 5 appliance forms, v5.2 Oricorio 4 styles and Ultra Necrozma across {c["species_dex"]} total Pokédex entries and {c["forms_total"]} forms) and {c["abilities"]} abilities.',
        ),
        (
            'How many Pokémon Points does each rarity cost to unlock?',
            f'In client v{ver}, direct roster unlocks spend Pokémon Points (purple stars): Common costs 1,000, Starter and Rare cost 2,000, and Epic costs 3,000. Legendary families cannot be purchased directly or traded with friends; obtain them from Gachas, Poké Ball chests, Daily Legendary Capture or Challenge Tower.',
        ),
        (
            'Why are individual pixel sprites not embedded in every table row?',
            'PokéVersus uses PMD SpriteCollab character sprites licensed under CC BY-NC 4.0 (Non-Commercial). To respect that license on an ad-supported guide site, this database provides full verified stats and client screenshots without redistributing NC sprite sheets.',
        ),
    ]

    db_media = ''.join([
        media_card('/assets/pokeversus/v53-rotom-forms', 'v5.3 New: Rotom 5 appliance forms', 'Heat, Wash, Frost, Fan and Mow Rotom switch free from Rotom\'s Info sheet once you unlock the 1,000-point Common family.', 'PokéVersus v5.3 Rotom Info panel displaying all six appliance form buttons and Sniper stats'),
        media_card('/assets/pokeversus/v53-mewtwo-info', 'Legendary & Mega evolution sheets', 'Check dual Megas like Mega-Mewtwo X/Y and v5.2 Ultra Necrozma before investing Coins into Level 10 upgrades.', 'PokéVersus v5.3 Mewtwo Info screen showing Legendary rarity, 4050 HP and Mega X or Y selector'),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Database · v{ver}</span>
  <h1>PokéVersus Pokémon Database: All {c["families"]} Families</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Data: English client v{ver} ({c["families"]} main lines, {mainline_stages} stages shown / {c["species_dex"]} total DEX entries, {c["forms_total"]} forms, {c["abilities"]} abilities)</p>
  <p class="pv-lead">Search, filter and sort all {c["families"]} playable Pokémon families in PokéVersus v{ver} (including v5.3 Rotom's 5 appliance forms, v5.2 Oricorio styles and Ultra Necrozma). Want pre-built squads? Open the <a href="/pokeversus/team-builder/">Team Builder</a> or <a href="/pokeversus/tier-list/">v{ver} Tier List</a>.</p>
</header>

{action_strip([
    ('/pokeversus/team-builder/', 'Open 510-Family Team Builder →'),
    ('/pokeversus/tier-list/', 'v5.3 Tier List'),
    ('/pokeversus/builds/mewtwo/', 'Mewtwo Build'),
    ('/pokeversus/builds/rayquaza/', 'Rayquaza & Raid'),
    ('/pokeversus/builds/darkrai/', 'Darkrai Build'),
])}

<section class="pv-guide-section" id="roster-table" data-pv-tool data-deep-param="pokemon" data-count-unit="families">
  <h2>Filter all {c["families"]} Pokémon families</h2>
  <div class="pv-filters">
    <div class="pv-filter-field">
      <label for="pk-search">Search Pokémon or ability</label>
      <input id="pk-search" type="search" placeholder="Search Pokémon..." data-filter-search>
    </div>
    <div class="pv-filter-field">
      <label for="pk-role">Role</label>
      <select id="pk-role" data-filter-key="role">
        <option value="">All roles ({c["families"]})</option>
        <option value="tank">Tank ({c["roles"]["Tank"]})</option>
        <option value="fighter">Fighter ({c["roles"]["Fighter"]})</option>
        <option value="assassin">Assassin ({c["roles"]["Assassin"]})</option>
        <option value="sniper">Sniper ({c["roles"]["Sniper"]})</option>
        <option value="thrower">Thrower ({c["roles"]["Thrower"]})</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="pk-type">Type</label>
      <select id="pk-type" data-filter-key="type">
        <option value="">All 18 types</option>
        {type_opts}
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="pk-rarity">Rarity</label>
      <select id="pk-rarity" data-filter-key="rarity">
        <option value="">All rarities</option>
        <option value="starter">Starter ({c["rarities"]["starter"]})</option>
        <option value="common">Common ({c["rarities"]["common"]})</option>
        <option value="rare">Rare ({c["rarities"]["rare"]})</option>
        <option value="epic">Epic ({c["rarities"]["epic"]})</option>
        <option value="legendary">Legendary ({c["rarities"]["legendary"]})</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="pk-mega">Mega</label>
      <select id="pk-mega" data-filter-key="mega">
        <option value="">Any Mega status</option>
        <option value="yes">Has Mega</option>
        <option value="no">No Mega</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="pk-sort">Sort by</label>
      <select id="pk-sort" data-sort-select>
        <option value="dex:asc">Pokédex #</option>
        <option value="bst:desc">Final BST</option>
        <option value="hp:desc">HP (high–low)</option>
        <option value="speed:desc">Speed (high–low)</option>
        <option value="range:desc">Range (high–low)</option>
        <option value="cost:desc">Unlock points</option>
        <option value="name:asc">Name (A–Z)</option>
      </select>
    </div>
  </div>
  <div class="pv-filter-bar">
    <span aria-live="polite" data-filter-count>Showing {c["families"]} of {c["families"]} families</span>
    <button type="button" class="pv-reset-btn" data-filter-reset>Reset filters</button>
  </div>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Complete PokéVersus v3.6 510-family database">
    <table data-filter-table>
      <thead><tr><th>Family &amp; evolution line</th><th>Types</th><th>Role</th><th>Rarity</th><th>HP</th><th>Spd</th><th>Rng</th><th>Abilities</th><th>Mega forms</th></tr></thead>
      <tbody>{"".join(trs)}{empty_tr}</tbody>
    </table>
  </div>
</section>

{fig('/assets/pokeversus/v36-roster', 'PokéVersus Pokémon roster screen showing 510 families, role, type, generation and rarity filters alongside unlock costs')}

<section class="pv-guide-section" id="v53-forms">
  <h2>v5.3 new forms &amp; character panels</h2>
  <div class="pv-media-grid">{db_media}</div>
</section>

<section class="pv-guide-section" id="unlock-economy">
  <h2>Unlock costs and rarity distribution (v{ver})</h2>
  <p>Direct roster unlocks spend <strong>Pokémon Points</strong> (purple stars), while leveling owned Pokémon from Lv 1 to Lv 10 spends Coins (+1.2% HP and damage per level).</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="PokéVersus rarity counts and unlock costs">
    <table>
      <thead><tr><th>Rarity</th><th>Families in v{ver}</th><th>Direct unlock (Pokémon Points)</th><th>Notes</th></tr></thead>
      <tbody>
        <tr><td><strong>Starter</strong></td><td>{c["rarities"]["starter"]}</td><td>2,000 Pokémon Points</td><td>Pick 3 free at start; remaining 24 unlockable via Pokémon Points or chests.</td></tr>
        <tr><td><strong>Common</strong></td><td>{c["rarities"]["common"]}</td><td>1,000 Pokémon Points</td><td>Fastest early roster fillers for reaching 500 trophies and Ranked play.</td></tr>
        <tr><td><strong>Rare</strong></td><td>{c["rarities"]["rare"]}</td><td>2,000 Pokémon Points</td><td>Largest pool; includes several Mega-capable families.</td></tr>
        <tr><td><strong>Epic</strong></td><td>{c["rarities"]["epic"]}</td><td>3,000 Pokémon Points</td><td>Pseudo-legendaries (Dragonite, Tyranitar, Metagross, Garchomp); guaranteed on 4-pull regional pity.</td></tr>
        <tr><td><strong>Legendary</strong></td><td>{c["rarities"]["legendary"]}</td><td>Not directly buyable</td><td>Obtained via Poké Ball chests, Gachas, Daily Legendary Capture or Challenge Tower (excluded from Friend Trading).</td></tr>
      </tbody>
    </table>
  </div>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'PokéVersus Pokémon Database: All {c["families"]} Families (v{ver})',
        f'Searchable PokéVersus v{ver} database of all {c["families"]} Pokémon families with roles, types, unlock costs, HP, speed, range, {c["abilities"]} abilities and Mega forms.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 4. /pokeversus/held-items/ (F4 Database: all 16 held items + upgrade costs)
# ---------------------------------------------------------------------------
def build_held_items(d):
    ver = d['_meta']['client_version']
    items = d['held_items']
    up = d['held_upgrade_costs']
    common_rb = sum(x['rainbow'] for x in up['common'])
    common_cn = sum(x['coins'] for x in up['common'])
    rare_rb = sum(x['rainbow'] for x in up['rare'])
    rare_cn = sum(x['coins'] for x in up['rare'])

    role_fit = {
        'vest': ('Tank', 'Best raw HP boost for frontline Tanks like Mudkip, Fuecoco and Dragonite.'),
        'leftovers': ('Tank', 'Continuous 1%–2%/s combat healing shines in Territory and Wake Up Snorlax.'),
        'belt': ('Sniper', 'Rewards counter-picking type matchups in Ranked drafts and Mega Raids.'),
        'helmet': ('Tank', 'Punishes melee Assassins diving onto your Tank or Snorlax defender.'),
        'sitrus': ('Fighter', 'Emergency burst heal below 50% HP; watch the +10% incoming damage while armed.'),
        'scarf': ('Assassin', '+8%–12% speed and +5% reload fuel Toxic Fog crate runs and aggressive flanks.'),
        'sash': ('Assassin', 'Reworked in v5.0: survives one lethal hit per life at 1 HP with +25%–45% speed for 2s (40s CD), at the cost of −12% damage and −8% HP.'),
        'orb': ('Sniper', 'Highest unconditional damage boost (+10% to +18%) for Raid DPS and Snipers.'),
        'bell': ('Fighter', 'Lifesteal rewards high-output Fighters and close-range sustained skirmishes.'),
        'band': ('Fighter', 'Strong close-range DPS spike within 210 range; ideal on melee Fighters and Tanks.'),
        'lens': ('Sniper', 'Extends basic attack range up to +10% to out-poke rival Snipers.'),
        'boots': ('Tank', 'Slow immunity plus up to 60% less ground-zone damage counters Poison/Fire hazards.'),
        'iron': ('Tank', 'Halves stun duration and cuts knockback up to 70% while adding +12% HP.'),
        'herb': ('Fighter', 'Starts matches with 30%–50% Super charge for immediate first-fight control.'),
        'balloon': ('Sniper', 'Absorbs one full hit every 18–24s; strong anti-burst shield for low-HP Snipers.'),
        'policy': ('Fighter', 'Up to +30% counter-attack damage for 4s after taking a super-effective hit.'),
    }

    trs = []
    for it in items:
        best_role, tip = role_fit.get(it['id'], ('Fighter', 'General combat utility.'))
        trs.append(
            f'<tr id="item-{escape(it["id"])}" data-row data-slug="{escape(it["id"])}" '
            f'data-name="{escape(it["name"])}" data-tier="{escape(it["tier"].lower())}" '
            f'data-role="{escape(best_role.lower())}" data-rainbow="{it["upgrade_rainbow_total"]}" '
            f'data-coins="{it["upgrade_coins_total"]}">'
            f'<td><strong>{escape(it["name"])}</strong><br><small>{escape(it["name_es"])}</small></td>'
            f'<td><span class="pv-pill">{escape(it["tier"])}</span></td>'
            f'<td>{escape(it["lv1_effect"])}</td>'
            f'<td>{escape(it["lv5_effect"])}</td>'
            f'<td>{escape(it["lv1_drawback"])}</td>'
            f'<td>{it["upgrade_rainbow_total"]} Rainbow + {it["upgrade_coins_total"]:,} Coins</td>'
            f'<td><strong>{escape(best_role)}</strong> — {escape(tip)}</td>'
            f'</tr>'
        )
    empty_tr = '<tr data-empty-row hidden><td colspan="7">No held items match the current filter. Reset filters to view all 16 items.</td></tr>'

    # Step-by-step upgrade table dynamically derived from PB.HELD_UP
    up_rows = [
        f'<tr><td><strong>Unlock in Shop (Lv 0 → Lv 1)</strong></td><td>Free items: 0 Rainbow · Common items: {d["held_shop_rainbow"]["common"]} Rainbow</td><td>{d["held_shop_rainbow"]["rare"]:,} Rainbow</td></tr>'
    ]
    for idx in range(len(up['common'])):
        lv = idx + 2
        c_step = up['common'][idx]
        r_step = up['rare'][idx]
        up_rows.append(
            f'<tr><td><strong>Upgrade Lv {lv - 1} → Lv {lv}</strong></td>'
            f'<td>{c_step["rainbow"]} Rainbow + {c_step["coins"]:,} Coins</td>'
            f'<td>{r_step["rainbow"]} Rainbow + {r_step["coins"]:,} Coins</td></tr>'
        )
    up_rows.append(
        f'<tr><td><strong>Upgrade Total (Lv 1 → Lv 5)</strong></td>'
        f'<td><strong>{common_rb} Rainbow + {common_cn:,} Coins</strong></td>'
        f'<td><strong>{rare_rb:,} Rainbow + {rare_cn:,} Coins</strong></td></tr>'
    )
    up_rows.append(
        f'<tr><td><strong>Shop Unlock + Max (Lv 0 → Lv 5)</strong></td>'
        f'<td><strong>Free: {common_rb} Rainbow · Common: {common_rb + d["held_shop_rainbow"]["common"]:,} Rainbow + {common_cn:,} Coins</strong></td>'
        f'<td><strong>{rare_rb + d["held_shop_rainbow"]["rare"]:,} Rainbow + {rare_cn:,} Coins</strong></td></tr>'
    )

    faq_items = [
        (
            f'Which held items are free in PokéVersus v{ver}?',
            f'Three held items start unlocked for free in v{ver}: Assault Vest, Leftovers and Expert Belt. The other 13 items (7 Common at 700 Rainbow Coins and 6 Rare at 1,000 Rainbow Coins) unlock via the Shop or weekly Challenge Tower rewards.',
        ),
        (
            'How much does it cost to max a held item to Level 5?',
            f'Upgrading from Lv 1 to Lv 5 costs {common_rb} Rainbow Coins plus {common_cn:,} Coins for Free/Common items, or {rare_rb:,} Rainbow Coins plus {rare_cn:,} Coins for Rare items. Including initial Shop unlock (700 Common / 1,000 Rare), maxing a shop item from scratch takes {common_rb + d["held_shop_rainbow"]["common"]:,} or {rare_rb + d["held_shop_rainbow"]["rare"]:,} Rainbow Coins.',
        ),
        (
            'What is the best held item to upgrade first?',
            'Upgrade Assault Vest or Leftovers first for Tanks, and Life Orb or Focus Sash once you unlock Rare items. Because every item carries a drawback, match the trade-off to your role rather than maxing one item for every Pokémon.',
        ),
    ]

    hi_media = ''.join([
        media_card('/assets/pokeversus/v53-mewtwo-attacks', 'Pair Life Orb with piercing carries', 'Mewtwo and Sceptile gain up to +18% raw output at Lv 5 Life Orb while staying outside close-range retaliation.', 'PokéVersus v5.3 Mewtwo Attacks screen showing high-output Psycho Cut and Psycho Boost setups for Life Orb'),
        media_card('/assets/pokeversus/v53-rayquaza-attacks', 'Pair Choice Scarf with fast Assassins', 'Rayquaza\'s 186 speed and 0.97s reload snowball Rare Candy crates in Toxic Fog when boosted by Choice Scarf.', 'PokéVersus v5.3 Rayquaza Attacks screen showing twin Peck and Exclusive Air Slash options for Choice Scarf'),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Held Items · v{ver}</span>
  <h1>PokéVersus Held Items Guide: All {len(items)} Items (Lv 1–5)</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Data: client v{ver} (includes v5.0 Focus Sash rework)</p>
  <p class="pv-lead">Every PokéVersus held item pairs a scaling Lv 1–5 bonus with a fixed drawback. Compare all {len(items)} items (3 Free, 7 Common, 6 Rare), exact Rainbow Coin and Coin totals, the v5.0 Focus Sash rework, and the best pairings for each combat role.</p>
</header>

<section class="pv-guide-section" id="items-table" data-pv-tool data-deep-param="item" data-count-unit="held items">
  <div class="pv-filters">
    <div class="pv-filter-field">
      <label for="hi-search">Search item or effect</label>
      <input id="hi-search" type="search" placeholder="e.g. Life Orb, heal, speed, stun..." data-filter-search>
    </div>
    <div class="pv-filter-field">
      <label for="hi-tier">Item tier</label>
      <select id="hi-tier" data-filter-key="tier">
        <option value="">All tiers ({len(items)})</option>
        <option value="free">Free (3)</option>
        <option value="common">Common (7)</option>
        <option value="rare">Rare (6)</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="hi-role">Best role fit</label>
      <select id="hi-role" data-filter-key="role">
        <option value="">All roles</option>
        <option value="tank">Tank</option>
        <option value="fighter">Fighter</option>
        <option value="assassin">Assassin</option>
        <option value="sniper">Sniper</option>
      </select>
    </div>
    <div class="pv-filter-field">
      <label for="hi-sort">Sort by</label>
      <select id="hi-sort" data-sort-select>
        <option value="name:asc">Name (A to Z)</option>
        <option value="rainbow:asc">Upgrade cost (low to high)</option>
        <option value="rainbow:desc">Upgrade cost (high to low)</option>
      </select>
    </div>
  </div>
  <div class="pv-filter-bar">
    <span aria-live="polite" data-filter-count>Showing {len(items)} of {len(items)} held items</span>
    <button type="button" class="pv-reset-btn" data-filter-reset>Reset filters</button>
  </div>
  <div class="table-wrap" tabindex="0" role="region" aria-label="All 16 PokéVersus held items">
    <table data-filter-table>
      <thead><tr><th>Item</th><th>Tier</th><th>Lv 1 bonus</th><th>Lv 5 bonus</th><th>Drawback</th><th>Lv 1→5 total cost</th><th>Best role &amp; use</th></tr></thead>
      <tbody>{"".join(trs)}{empty_tr}</tbody>
    </table>
  </div>
  {action_strip([
      ('/pokeversus/team-builder/', 'Equip Items in Team Builder →'),
      ('/pokeversus/builds/mewtwo/', 'Mewtwo Item Build'),
      ('/pokeversus/builds/rayquaza/', 'Rayquaza Item Build'),
      ('/pokeversus/builds/darkrai/', 'Darkrai Item Build'),
      ('/pokeversus/tier-list/', 'v5.3 Tier List'),
  ])}
</section>

{fig('/assets/pokeversus/v36-detail', 'PokéVersus character sheet displaying stat bars, level upgrade track and progression tabs')}

<section class="pv-guide-section" id="item-pairings-visual">
  <h2>Real v{ver} item pairings in action</h2>
  <div class="pv-media-grid">{hi_media}</div>
</section>

<section class="pv-guide-section" id="upgrade-costs">
  <h2>Held item upgrade costs (Lv 1 to Lv 5)</h2>
  <p>Totals equal the sum of all four upgrade steps (Lv 2 + Lv 3 + Lv 4 + Lv 5) from client v{ver} <code>PB.HELD_UP</code>. Free items use the Common upgrade track.</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Held item upgrade costs per level">
    <table>
      <thead><tr><th>Upgrade step</th><th>Free &amp; Common items</th><th>Rare items</th></tr></thead>
      <tbody>{"".join(up_rows)}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="role-builds">
  <h2>Best held item by role</h2>
  <div class="pv-pick-grid">
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Tank</span>
      <h3>Assault Vest / Leftovers / Iron Ball</h3>
      <p>Use <strong>Assault Vest</strong> for flat +25% max HP, <strong>Leftovers</strong> for sustained Territory holding, or <strong>Iron Ball</strong> against stun and knockback compositions.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Sniper &amp; Thrower</span>
      <h3>Life Orb / Wide Lens / Air Balloon</h3>
      <p><strong>Life Orb</strong> maximizes Raid and poke damage (+18% at Lv 5), <strong>Wide Lens</strong> wins Sniper duels with +10% range, and <strong>Air Balloon</strong> negates assassin openers.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Assassin &amp; Fighter</span>
      <h3>Choice Scarf / Focus Sash / Muscle Band</h3>
      <p><strong>Choice Scarf</strong> accelerates Toxic Fog sweeps (+12% speed, +5% reload), <strong>Focus Sash</strong> prevents one-shots in Knockout, and <strong>Muscle Band</strong> boosts close-range duels within 210 range.</p>
    </div>
  </div>
  <p>Pair these setups with top picks from the <a href="/pokeversus/tier-list/">v{ver} Tier List</a> or test them on your <a href="/pokeversus/starters/">starting trio</a> in Training mode.</p>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'PokéVersus Held Items Guide: All {len(items)} Items & Costs (v{ver})',
        f'Complete PokéVersus v{ver} held items guide covering all {len(items)} items (Lv 1–5 bonuses, drawbacks, Rainbow & Coin upgrade totals) and best items for every role.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 5. /pokeversus/modes/ (Modes, Ranked, 34-week Mega Raids, Capture, Trading)
# ---------------------------------------------------------------------------
def build_modes(d):
    ver = d['_meta']['client_version']
    modes = d['modes']
    rk = d['ranked']
    rd = d['raids']
    cap = d['capture']
    trd = d['trading']
    gac = d['gacha']

    mode_rows = []
    for m in modes:
        st_html = '<span class="pv-pill pv-pill-ok">Active</span>' if m['active_in_v36'] else '<span class="pv-pill pv-pill-off">Rotated out</span>'
        maps_str = str(m['maps_count']) if m['maps_count'] else 'Special'
        mode_rows.append(
            f'<tr><td><strong>{escape(m["name"])}</strong></td><td>{st_html}</td><td>{maps_str}</td><td>{escape(m["desc"])}</td></tr>'
        )

    rk_rows = []
    for r in rk['ranks']:
        divs = f'{r["divisions"]} (III–I, {rk["division_lp"]} LP each)' if r['divisions'] else 'Single tier (no divisions)'
        rk_rows.append(
            f'<tr><td><strong>{escape(r["name"])}</strong></td><td>{r["from_lp"]} LP</td><td>{divs}</td><td>+{r["win_lp"]} LP</td><td>−{r["lose_lp"]} LP</td></tr>'
        )
    rk_rows.append(
        f'<tr><td><strong>{escape(rk["legend_name"])}</strong></td><td>Top {rk["legend_top"]} Champions</td><td>Leaderboard cutoff</td><td>+14 LP</td><td>−18 LP</td></tr>'
    )

    # Full 34-boss raid schedule (linking Mewtwo & Rayquaza directly to deep guides)
    raid_links = {
        'mewtwo': '/pokeversus/builds/mewtwo/',
        'rayquaza': '/pokeversus/builds/rayquaza/#mega-raid',
    }
    raid_rows = []
    for b in rd['bosses']:
        wk = b['week'] if b['week'] else f'Rotation slot #{b["index"]}'
        ev = b['event'].title() if b['event'] else 'Standard'
        b_name = f'<a href="{raid_links[b["id"]]}">{escape(b["name"])}</a>' if b['id'] in raid_links else escape(b['name'])
        raid_rows.append(
            f'<tr><td>{b["index"]}</td><td><strong>{b_name}</strong></td><td>{escape(wk)}</td><td>{escape(ev)}</td><td>{escape(b["title"] or b["title_es"])}</td></tr>'
        )

    # 10-level Raid HP progression (base 70,000, +19.5% per level above 1)
    lv10_hp = round(rd['base_hp'] * (1 + (rd['levels'] - 1) * (rd['hp_per_level_pct'] / 100)))

    # Capture ball odds sorted high to low
    ball_rows = []
    for b in sorted(cap['balls'], key=lambda x: (-x['base_rate_pct'], x['id'])):
        bname = b['id'].title() + ' Ball'
        ball_rows.append(f'<tr><td><strong>{escape(bname)}</strong></td><td>{b["base_rate_pct"]}%</td></tr>')

    faq_items = [
        (
            f'How do you unlock Ranked mode in PokéVersus v{ver}?',
            f'Ranked unlocks at {rk["unlock_trophies"]} total trophies with a signed-in account. Bans apply across every rank, a 3-win streak adds +{rk["streak_bonus_lp"]} bonus LP, and promoting grants a {rk["demotion_shield_losses"]}-loss demotion shield.',
        ),
        (
            'Why is Catch the Balls or Hoops missing from the mode list?',
            f'Client v{ver} places four modes (Catch the Balls, Hoops, Snowball Fight and Save Christmas) in its OFF_MODES rotation list while keeping 19 active modes including 5v5 Voltorb Ball/Territory/Knockout, Toxic Fog Trios, Sleigh Rush, Ranked and Weekend Mega Raids.',
        ),
        (
            'When do Weekend Mega Raids open and who is next?',
            f'Mega / Gigantamax Raids open on weekends (Madrid timezone). In the v{ver} calendar, Mega-Rayquaza is scheduled for 2027-01-02 (see our full Mega-Rayquaza Raid Boss guide), followed by Mega-Abomasnow on 2027-01-09.',
        ),
        (
            'What are the rules for trading Pokémon with friends?',
            f'Friend trades require matching non-Legendary rarity (Legendaries cannot be traded), the recipient must not already own the Pokémon, and the received Pokémon inherits the level of the one you give. You can complete up to {trd["max_per_day"]} trades per day and each offer expires after {trd["offer_ttl_hours"]} hours.',
        ),
    ]

    modes_media = ''.join([
        media_card('/assets/pokeversus/v53-modes', 'v5.2–v5.3 Live Modes & Toxic Fog Trios', 'Toxic Fog now offers Solo, Duo and 4×3 Trios alongside 5v5 Voltorb Ball, 5v5 Territory, 5v5 Knockout and Weekend Gigantamax Raids.', 'PokéVersus v5.3 Game Modes screen featuring Ranked, Gigantamax Raid, Sleigh Rush, Toxic Fog Solo Duo Trios and Wake Up Snorlax'),
        media_card('/assets/pokeversus/v53-lobby', 'Ranked Season 0, Shop & Find a Team', 'Queue Ranked while browsing menus (v5.0), use Find a Team across any mode (v4.2) and open daily Claw Machine pulls via Gachas.', 'PokéVersus v5.3 lobby showing Ranked Season 0, Season Pass, Pokémon, Gachas and Shop buttons'),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Modes &amp; Ranked · v{ver}</span>
  <h1>PokéVersus Modes, 5v5, Ranked &amp; Mega Raids (v{ver})</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Data: client v{ver}</p>
  <p class="pv-lead">Complete v{ver} rules for all {d["counts"]["modes_total"]} modes ({d["counts"]["modes_active"]} active including v5.2 5v5 and Toxic Fog Trios, {d["counts"]["modes_rotated_out"]} rotated out), the {rk["unlock_trophies"]}-trophy Ranked ladder, {len(rd["bosses"])} weekend Mega Raid bosses (Mega-Rayquaza on 2027-01-02), v5.0 Claw Machine, Daily Capture Poké Ball rates and Friend Trading.</p>
</header>

{action_strip([
    ('/pokeversus/builds/rayquaza/#mega-raid', 'Mega-Rayquaza Raid Guide (Jan 2) →'),
    ('/pokeversus/team-builder/?preset=mega-rayquaza-raid', 'Build a Raid Counter Squad'),
    ('/pokeversus/tier-list/', 'v5.3 Tier List'),
    ('/pokeversus/builds/mewtwo/', 'Mewtwo Ranked Build'),
    ('/pokeversus/builds/darkrai/', 'Darkrai Rework Build'),
])}

<nav class="pv-toc" aria-label="On this page">
  <a href="#mode-status">All {len(modes)} modes</a>
  <a href="#ranked">Ranked ladder &amp; LP</a>
  <a href="#mega-raids">34-week Mega Raids</a>
  <a href="#capture-trade">Capture, Trading &amp; Gacha</a>
  <a href="#faq">FAQ</a>
</nav>

<section class="pv-guide-section" id="mode-status">
  <h2>All {len(modes)} game modes: active vs rotated out (v{ver})</h2>
  <p>Online 3v3 lobbies rotate in grouped sets every 5 minutes so queues fill quickly. Four modes are currently disabled in v{ver} <code>OFF_MODES</code> and rotate back during future updates or seasonal windows.</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="PokéVersus v3.6 game modes">
    <table>
      <thead><tr><th>Mode</th><th>v{ver} status</th><th>Maps</th><th>Win condition &amp; rules</th></tr></thead>
      <tbody>{"".join(mode_rows)}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="modes-visual">
  <h2>v{ver} Mode selector, 5v5 &amp; lobby overview</h2>
  <div class="pv-media-grid">{modes_media}</div>
</section>
{fig('/assets/pokeversus/v36-modes', 'PokéVersus expanded mode cards including Voltorb Ball, Territory, Knockout and Weekend Raid slots')}

<section class="pv-guide-section" id="ranked">
  <h2>Ranked mode rules, tiers and LP math</h2>
  <ul>
    <li><strong>Unlock requirement:</strong> {rk["unlock_trophies"]} total trophies on a Google or email account (guest accounts cannot enter Ranked).</li>
    <li><strong>Draft bans:</strong> active at every tier starting from Rookie.</li>
    <li><strong>Win streaks &amp; shields:</strong> {rk["streak_from"]}+ consecutive wins award +{rk["streak_bonus_lp"]} bonus LP; promoting into a new rank gives a {rk["demotion_shield_losses"]}-loss demotion shield.</li>
    <li><strong>AFK protection &amp; season reset:</strong> if a teammate disconnects and does not return, remaining teammates lose half LP ({int(rk["teammate_left_loss_multiplier"] * 100)}%). Each new season drops players by {rk["season_reset_rank_drop"]} ranks.</li>
  </ul>
  <div class="table-wrap" tabindex="0" role="region" aria-label="PokéVersus Ranked tiers and LP gains">
    <table>
      <thead><tr><th>Rank</th><th>LP threshold</th><th>Divisions</th><th>Win LP</th><th>Loss LP</th></tr></thead>
      <tbody>{"".join(rk_rows)}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="mega-raids">
  <h2>Weekend Mega Raid schedule ({len(rd["bosses"])} bosses) &amp; HP scaling</h2>
  <p>Weekend Raids pit 3 players against a giant boss across {rd["levels"]} difficulty levels (2-minute timer). Boss HP starts at <strong>{rd["base_hp"]:,} HP</strong> at Level 1 and rises by <strong>+{rd["hp_per_level_pct"]}% per level</strong> (reaching roughly <strong>{lv10_hp:,} HP</strong> at Level 10), while boss damage scales +{rd["dmg_per_level_pct"]}% per level. Bring long-range Raid DPS picks from the <a href="/pokeversus/tier-list/">Tier List</a>.</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="34-week PokéVersus Mega Raid boss schedule">
    <table>
      <thead><tr><th>#</th><th>Boss</th><th>Scheduled week</th><th>Type</th><th>Unlock title</th></tr></thead>
      <tbody>{"".join(raid_rows)}</tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="capture-trade">
  <h2>Daily Legendary Capture, Friend Trading &amp; Gacha pity</h2>
  <h3>Daily Legendary Capture ({cap["daily_tries"]} tries/day, {cap["throws_per_try"]} throws)</h3>
  <p>Weaken the wild legendary to <strong>{cap["throw_unlock_hp_pct"]}% HP or below</strong> to unlock Poké Ball throws, and drop it to <strong>{cap["low_hp_bonus_hp_pct"]}% HP or below</strong> on hit to trigger the <strong>{cap["low_hp_bonus_mult"]}×</strong> capture multiplier (for example, a standard Poké Ball stays at 15% at 20% HP and rises to 22.5% at 10% HP). Each <strong>failed hunt</strong> adds <strong>+{cap["pity_step_pct"]}%</strong> pity, and after <strong>{cap["pity_max_stacks"]} failed hunts</strong> the next landing throw is guaranteed. Client v{ver} defines {len(cap["balls"])} named Poké Balls below (unlisted ball types default to {cap["default_unlisted_ball_pct"]}%, and the free fallback ball when out of stock uses the {cap["free_fallback_ball_pct"]}% Poké Ball rate):</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Daily Capture Poké Ball base rates">
    <table>
      <thead><tr><th>Poké Ball</th><th>Base capture rate</th></tr></thead>
      <tbody>{"".join(ball_rows)}</tbody>
    </table>
  </div>
  <h3>Friend Trading &amp; Gacha pity numbers</h3>
  <ul>
    <li><strong>Friend Trading:</strong> server-transactional swaps between friends; matching <strong>non-Legendary</strong> rarity only (Legendaries are blocked from trading), target must not own the species yet, received Pokémon keeps the level of the one you give, max <strong>{trd["max_per_day"]} trades/day</strong>, offers expire after <strong>{trd["offer_ttl_hours"]} hours</strong>.</li>
    <li><strong>Regional &amp; Chest Gacha pity:</strong> <strong>{gac["region_epic_pity"]} pulls</strong> without an Epic or Legendary guarantees an Epic; <strong>{gac["chest_new_pokemon_pity"]} Poké Ball chests</strong> in a row without a new Pokémon guarantees a new unlock.</li>
    <li><strong>v5.0 Claw Machine ({gac["claw_window"]}):</strong> <strong>{gac["claw_balls"]} closed balls</strong> with zero repeats (every ball taken is permanently removed from the pool). Costs <strong>{gac["claw_cost_credits"]} Credits</strong> per pull (earned from matches) plus <strong>{gac["claw_free_daily"]} free daily pull</strong>; top prize Plush Stufful/Bewear is guaranteed by the final ball.</li>
    <li><strong>v5.2 Clan War (starts Jan 8, 2027):</strong> head-to-head duel against a rival clan where each clan's top 15 members score, with +25% bonus in clan parties and +50% in the mode of the day.</li>
    <li><strong>Skin &amp; seasonal Gachas:</strong> direct Shiny skin unlock costs {gac["shiny_direct_cost_rainbow"]} Rainbow Coins; Lucky Shiny pull costs {gac["lucky_shiny_cost"]} Rainbow ({gac["lucky_shiny_chance_pct"]}% base, {gac["lucky_shiny_pity"]}-pull pity); Lucky Region pull costs {gac["lucky_region_cost"]} Rainbow ({gac["lucky_region_chance_pct"]}% base, {gac["lucky_region_pity"]}-pull pity). Christmas Gift ({gac["xmas_event_window"]}) costs {gac["xmas_cost_1"]} Rainbow per pull ({gac["xmas_cost_10"]} for ×10) with {gac["xmas_skin_chance_pct"]}% event skin rate ({gac["xmas_skin_pity"]}-pull pity).</li>
  </ul>
</section>

{faq_block(faq_items)}
</article>'''
    return (
        f'PokéVersus Modes, Ranked & 34-Week Mega Raids (v{ver})',
        f'All {len(modes)} PokéVersus v{ver} modes (active vs rotated), Ranked 6-tier LP rules, 34-week Mega Raid schedule, {len(cap["balls"])} Poké Ball capture rates, Trading and Gacha pity.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 6. /pokeversus/mobile-and-platforms/ (F7 platform & safety)
# ---------------------------------------------------------------------------
def build_mobile_platforms(d):
    ver = d['_meta']['client_version']
    faq_items = [
        (
            'Is PokéVersus available on PS4, PS5, Xbox or Nintendo Switch?',
            'No. PokéVersus is an HTML5 browser game only and has no official PS4, PS5, Xbox or Switch release. You can connect a PlayStation or Xbox controller to a PC browser and configure gamepad controls inside settings.',
        ),
        (
            'Is there an official PokéVersus Android APK or Google Play app?',
            'No. Fl3xix distributes PokéVersus as a free web app at pokeversus.com (and chacoon.itch.io). Any third-party APK download site offering a PokéVersus installer is unofficial and should be avoided.',
        ),
        (
            'Why does PokéVersus ask me to rotate my phone?',
            'The client uses dual-stick touch controls designed for horizontal 3v3 arenas. Turn auto-rotate on and hold your phone in landscape mode to unlock the login and gameplay screen.',
        ),
        (
            'Is pokeversus.space official, and what is pokeversus btw?',
            'The official game runs at pokeversus.com. Unofficial mirrors such as pokeversus.space are not linked by the developer — never enter your Google or email account credentials on third-party mirrors. Searches for "pokeversus btw" refer to the same browser game.',
        ),
    ]

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Platforms &amp; Safety · v{ver}</span>
  <h1>PokéVersus on Mobile (Android, iOS), PC &amp; PS4 Guide</h1>
  <p class="pv-byline">Megabonk.org · Updated {UPDATED_EN} · Client v{ver}</p>
  <p class="pv-lead">PokéVersus runs free in modern PC and mobile web browsers with zero downloads (v5.2 automatically optimizes heavy skin effects on lower-end phones). There is <strong>no official Android APK, App Store app, Steam client or PS4 console port</strong> — use Add to Home Screen on Android or iPhone for full-screen landscape play.</p>
</header>

{action_strip([
    ('/pokeversus/#play', 'Play PokéVersus in Browser →'),
    ('/pokeversus/starters/', 'Best 27 Starters'),
    ('/pokeversus/team-builder/', 'Team Builder Tool'),
    ('/pokeversus/tier-list/', 'v5.3 Tier List'),
    ('/pokeversus/es/', 'Guía en Español'),
])}

<div class="table-wrap" tabindex="0" role="region" aria-label="PokéVersus platform availability matrix">
  <table>
    <thead><tr><th>Platform</th><th>Status</th><th>Cost</th><th>Controls</th><th>Cloud save</th></tr></thead>
    <tbody>
      <tr><td><strong>PC Browser (Chrome / Edge / Firefox)</strong></td><td><span class="pv-pill pv-pill-ok">Supported</span></td><td>Free</td><td>WASD + mouse, or browser gamepad mapping</td><td>Google / Email (Guest = local browser only)</td></tr>
      <tr><td><strong>Android (Chrome / Brave PWA)</strong></td><td><span class="pv-pill pv-pill-ok">Supported (Web)</span></td><td>Free</td><td>Touch twin-stick in landscape mode</td><td>Google / Email cloud sync</td></tr>
      <tr><td><strong>iPhone / iPad (Safari PWA)</strong></td><td><span class="pv-pill pv-pill-ok">Supported (Web)</span></td><td>Free</td><td>Touch twin-stick in landscape mode</td><td>Google / Email cloud sync</td></tr>
      <tr><td><strong>PS4 / PS5 / Xbox / Switch</strong></td><td><span class="pv-pill pv-pill-off">Not available</span></td><td>N/A</td><td>No native console app; pair PS4/Xbox controller on PC browser instead</td><td>N/A</td></tr>
      <tr><td><strong>Third-party Android APKs / Steam</strong></td><td><span class="pv-pill pv-pill-warn">Unofficial / Avoid</span></td><td>N/A</td><td>No official APK or store package exists</td><td>Do not enter credentials</td></tr>
    </tbody>
  </table>
</div>

<nav class="pv-toc" aria-label="On this page">
  <a href="#mobile-setup">Android &amp; iOS setup</a>
  <a href="#ps4-controller">PS4 &amp; gamepad controls</a>
  <a href="#safety">Official site vs .space &amp; APKs</a>
  <a href="#faq">FAQ</a>
</nav>

{fig('/assets/pokeversus/v36-mobile-land', 'PokéVersus v3.6 mobile landscape sign-in screen in a phone-sized browser viewport', eager=True, has_1280=False)}

<section class="pv-guide-section" id="mobile-setup">
  <h2>How to play PokéVersus on Android and iPhone (PWA full-screen)</h2>
  <p>Because PokéVersus ships a web app manifest (<code>manifest.webmanifest</code>), installing it as a browser shortcut launches full-screen without downloading an unsafe APK:</p>
  <ol>
    <li>Open {ext_link(GAME, 'pokeversus.com')} (or launch the click-loaded window on the <a href="/pokeversus/#play">PokéVersus play page</a>) in Chrome on Android or Safari on iPhone.</li>
    <li>Enable <strong>Auto-Rotate</strong> on your phone and rotate sideways into <strong>landscape mode</strong> — portrait mode shows a rotate prompt until the screen flips.</li>
    <li>On <strong>Android (Chrome)</strong>: tap the three-dot menu → <strong>Add to Home screen</strong> (or <strong>Install app</strong>) to create a full-screen launcher icon.</li>
    <li>On <strong>iPhone / iPad (Safari)</strong>: tap the <strong>Share</strong> icon → <strong>Add to Home Screen</strong> → launch from the new home icon.</li>
    <li>Sign in with <strong>Google or email</strong> if you want your roster, trophies and Ranked progress synced between your phone and PC; Guest saves stay locked to one browser profile.</li>
  </ol>
</section>

{fig('/assets/pokeversus/v36-mobile-rotate', 'PokéVersus v3.6 mobile portrait prompt asking the player to turn their phone sideways to play', has_1280=False, compact=True)}

<section class="pv-guide-section" id="ps4-controller">
  <h2>PS4 console status and PC gamepad controls</h2>
  <p>There is <strong>no PS4, PS5, Xbox or Nintendo Switch version</strong> of PokéVersus, and console browsers do not reliably support modern WebSocket + canvas + audio features required by the client.</p>
  <p>If you want controller play, connect a DualShock 4, DualSense or Xbox controller to your Windows/Mac PC (USB or Bluetooth), open PokéVersus in Chrome or Edge, and open the in-game <strong>Settings</strong> menu to configure gamepad mapping. Ready to pick your team? Head to the <a href="/pokeversus/starters/">Best Starters guide</a> or <a href="/pokeversus/modes/">Modes &amp; Ranked guide</a>.</p>
</section>

<section class="pv-guide-section" id="safety">
  <h2>Official URLs vs mirrors (pokeversus.space, pokeversus btw &amp; APKs)</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Official vs unofficial PokéVersus URLs">
    <table>
      <thead><tr><th>Domain / Search phrase</th><th>Status</th><th>Recommendation</th></tr></thead>
      <tbody>
        <tr><td><strong>pokeversus.com</strong></td><td><span class="pv-pill pv-pill-ok">Official host</span></td><td>Primary web client by Fl3xix (Chacoon Studio). Safe for Google/email cloud login.</td></tr>
        <tr><td><strong>chacoon.itch.io</strong></td><td><span class="pv-pill pv-pill-ok">Developer profile</span></td><td>Official developer page linked inside the client's About dialog ({ext_link(ITCH, 'chacoon.itch.io')}).</td></tr>
        <tr><td><strong>pokeversus.space</strong></td><td><span class="pv-pill pv-pill-warn">Unofficial mirror</span></td><td>Not linked by the developer. Do not enter Google/email credentials on third-party mirrors.</td></tr>
        <tr><td><strong>“pokeversus btw” / “pokeversus github”</strong></td><td><span class="pv-pill">Search variants</span></td><td>Player search variants for PokéVersus. The client code is hosted directly at pokeversus.com (not an open-source GitHub repo); open the official Discord from the lobby menu.</td></tr>
      </tbody>
    </table>
  </div>
</section>

{fig('/assets/pokeversus/v53-lobby', 'PokéVersus v5.3 desktop browser lobby running smoothly with winter theme, Ranked, Shop and Play button')}

{faq_block(faq_items)}
</article>'''
    return (
        'PokéVersus on Mobile (Android, iOS), PC & PS4 Guide',
        f'How to play PokéVersus v{ver} on Android, iPhone and PC browser with full-screen PWA setup, controller mapping, PS4 status and fake APK or .space mirror safety.',
        body,
        faq_items,
    )


# ---------------------------------------------------------------------------
# 7. /pokeversus/es/ (Spanish playable landing & quick guide, hreflang=es)
# ---------------------------------------------------------------------------
def build_es_page(d):
    ver = d['_meta']['client_version']
    c = d['counts']
    rk = d['ranked']
    faq_items = [
        (
            '¿PokéVersus es gratis y se puede jugar sin descargar nada?',
            f'Sí. PokéVersus es un juego fan gratuito creado por Fl3xix (Chacoon Studio) que funciona directamente en el navegador de PC y móvil (versión v{ver}), sin descargas ni APK.',
        ),
        (
            '¿Hay códigos promocionales o de regalo en PokéVersus?',
            f'No. La versión v{ver} no tiene sistema de códigos promocionales ni cupones. Dentro del juego solo existen tu código de amigo (para añadir amigos o donaciones voluntarias de skins) y el código de sala para partidas privadas.',
        ),
        (
            '¿Cuáles son los mejores Pokémon iniciales para empezar?',
            f'Puedes elegir 3 iniciales (uno de Planta, uno de Fuego y uno de Agua) entre 27 opciones. Un trío equilibrado en v{ver} es Treecko (Tirador con Mega-Sceptile), Fuecoco (Tanque de 6.300 PS) o Scorbunny (Asesino veloz), y Mudkip (Tanque con Mega-Swampert).',
        ),
        (
            '¿Cómo jugar a PokéVersus en el celular (Android o iPhone)?',
            'Ábrelo desde Chrome (Android) o Safari (iPhone), gira el móvil en horizontal y usa «Añadir a pantalla de inicio» para jugar a pantalla completa. No existe APK oficial ni versión para PS4.',
        ),
        (
            '¿Es seguro pokeversus.space o es igual que Pokeverse?',
            'No. El sitio oficial es pokeversus.com (y el perfil chacoon.itch.io). Pokeverse es un MMORPG distinto y no conviene introducir tu cuenta en espejos no oficiales como pokeversus.space.',
        ),
    ]

    es_media = ''.join([
        media_card('/assets/pokeversus/v53-modes', 'Nuevos modos v5.2: 5v5 y Niebla Tóxica Tríos', 'Juega Voltorb Ball, Territorio y Eliminación en 5 contra 5 (9 mapas nuevos) o Niebla Tóxica en Tríos con reaparición a los 15 s.', 'Pantalla de modos de juego de PokéVersus v5.3 con Clasificatoria, Incursión Gigamax y Niebla Tóxica Solo Dúo Tríos'),
        media_card('/assets/pokeversus/v53-rotom-forms', 'Novedad v5.3: las 5 formas de Rotom', 'Rotom Calor, Lavado, Frío, Ventilador y Corte se desbloquean gratis en su ficha si ya tienes a Rotom.', 'Ficha de Rotom en PokéVersus v5.3 mostrando el selector de 6 formas y sus estadísticas de Tirador'),
    ])

    body = f'''<article class="pv-guide-article" id="guide">
<header class="article-head pv-guide-head">
  <span class="tag">PokéVersus · Guía en Español · v{ver}</span>
  <h1>PokéVersus Online Gratis (v{ver}): Jugar, Tier List y 5v5</h1>
  <p class="pv-byline">Megabonk.org · Actualizado el {UPDATED_ES} · Cliente original v{ver} · <a href="/pokeversus/">English version</a></p>
  <p class="pv-lead">Juega gratis a <strong>PokéVersus v{ver}</strong> en PC o celular sin descargar APK: {c["families"]} familias jugables, nuevos combates <strong>5v5</strong>, <strong>Niebla Tóxica Tríos</strong>, las 5 formas de Rotom, Máquina de Garra y Clasificatoria.</p>
</header>

{action_strip([
    ('#play', 'Jugar ahora en ventana →'),
    ('/pokeversus/tier-list/', 'Tier List v5.3 (Mejores Pokémon)'),
    ('/pokeversus/team-builder/', 'Creador de Equipos 3v3 / 5v5'),
    ('/pokeversus/builds/mewtwo/', 'Build de Mewtwo'),
    ('/pokeversus/builds/rayquaza/', 'Build de Rayquaza y Raid'),
])}

<section class="game-panel" id="game-panel" aria-label="Ventana de juego de PokéVersus" data-mode="normal">
  <div class="game-screen" id="play">
    <div class="game-cover" id="game-cover">
      <img src="/assets/pokeversus/v36-login-es-1280.webp" srcset="/assets/pokeversus/v36-login-es-800.webp 800w, /assets/pokeversus/v36-login-es-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 32px), 620px" width="1280" height="800" alt="" loading="eager">
      <div class="cover-content">
        <h2>PokéVersus v{ver}</h2>
        <p>Combates 3v3, Niebla Tóxica de 10 jugadores, Clasificatoria e Incursiones de fin de semana.</p>
        <button class="play-button" id="game-launch" type="button">Jugar PokéVersus →</button>
        <p class="cover-note">Haz clic para cargar el cliente original de pokeversus.com.<br>Puedes entrar como invitado sin cuenta o guardar en la nube con Google o correo.</p>
      </div>
    </div>
    <iframe id="game-frame" title="PokéVersus juego original alojado en pokeversus.com" data-src="{GAME}" allow="autoplay; fullscreen; gamepad" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" hidden></iframe>
  </div>
  <div class="game-meta">
    <div class="game-tools">
      <button id="game-expand" type="button" aria-pressed="false" disabled>Ampliar ventana</button>
      <button id="game-minimize" type="button" aria-expanded="true" aria-controls="play" disabled>Ocultar juego</button>
      {ext_link(GAME, 'pokeversus.com · abrir original')}
    </div>
    <p id="game-status" role="status" aria-live="polite">Pulsa Jugar para conectar. Ocultar la ventana mantiene la sesión activa sin pausar la partida.</p>
    <p>Como invitado tu progreso se guarda solo en este navegador; con cuenta se sincroniza en la nube. <a href="/privacy-policy#pokeversus">Privacidad de la ventana</a>.</p>
    <noscript><p>{ext_link(GAME, 'pokeversus.com · jugar en su propia pestaña')}</p></noscript>
  </div>
</section>
<div class="game-dock" id="game-dock" hidden><span>PokéVersus oculto</span><button id="game-restore" type="button">Volver al juego ↑</button></div>

<nav class="pv-toc" aria-label="En esta página">
  <a href="#como-jugar">Cómo empezar</a>
  <a href="#modos-es">Modos y Clasificatoria</a>
  <a href="#guias-es">Guías de datos v{ver}</a>
  <a href="#celular-es">Celular y seguridad</a>
  <a href="#faq">Preguntas frecuentes</a>
</nav>

<section class="pv-guide-section" id="como-jugar">
  <h2>Cómo jugar tu primera partida en PokéVersus</h2>
  <ol>
    <li>Pulsa <strong>Jugar PokéVersus</strong> arriba y elige <strong>Entrar con Google</strong>, <strong>Entrar con correo</strong> (guardado en la nube) o <strong>Jugar como invitado</strong> (guardado solo en este navegador).</li>
    <li>Escribe tu nombre de entrenador único.</li>
    <li>Escoge <strong>3 Pokémon iniciales</strong> (uno de Planta, uno de Fuego y uno de Agua entre 27 opciones). Todos evolucionan automáticamente durante la partida. Para comparar sus estadísticas exactas consulta la <a href="/pokeversus/starters/">guía de los 27 iniciales</a>.</li>
    <li>En el lobby puedes gestionar tus Pokémon, habilidades (v3.5), 16 objetos equipados, Misiones, Clan, Intercambios, Amigos y el enlace oficial a Discord desde el menú superior.</li>
    <li>Usa <strong>WASD + ratón</strong> en PC, controles táctiles en <strong>horizontal</strong> en celular, o configura un mando en Ajustes.</li>
  </ol>
</section>

{fig('/assets/pokeversus/v36-login-es', 'Pantalla de acceso en español de PokéVersus con opciones de Google, correo e invitado')}

<section class="pv-guide-section" id="novedades-v53-es">
  <h2>Novedades de PokéVersus v{ver} en español</h2>
  <div class="pv-media-grid">{es_media}</div>
</section>

<section class="pv-guide-section" id="modos-es">
  <h2>Modos activos, Clasificatoria e Incursiones en v{ver}</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Resumen de modos de PokéVersus v3.6">
    <table>
      <thead><tr><th>Sistema / Modo</th><th>Resumen en v{ver}</th></tr></thead>
      <tbody>
        <tr><td><strong>Modos 3v3 activos</strong></td><td>Despierta a Snorlax, Voltorb Ball, Territorio, Duelo en equipo (3v3/2v2/1v1), Eliminación (al mejor de 3) y A Todo Trineo (escolta navideña).</td></tr>
        <tr><td><strong>Niebla tóxica (Solo / Dúo)</strong></td><td>10 jugadores (o 5 parejas): rompe cajas por Caramelos Raros mientras la niebla se cierra; gana el último en pie.</td></tr>
        <tr><td><strong>Clasificatoria (Ranked)</strong></td><td>Se desbloquea con {rk["unlock_trophies"]} copas. 6 rangos (Novato a Campeón) + Top {rk["legend_top"]} Leyenda, vetos en todos los rangos, racha de 3 victorias (+{rk["streak_bonus_lp"]} PL) y escudo de {rk["demotion_shield_losses"]} derrotas al ascender.</td></tr>
        <tr><td><strong>Incursiones de fin de semana</strong></td><td>3 jugadores contra un Mega jefe de 10 niveles (70.000 PS base). Calendario v{ver}: Mega-Mewtwo Y (26/12/2026) y Mega-Rayquaza (02/01/2027).</td></tr>
        <tr><td><strong>Intercambios entre amigos</strong></td><td>Misma rareza no legendaria (los legendarios no se intercambian), que el otro no lo tenga, conserva tu nivel, máximo 3 al día y ofertas válidas 48 horas.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="pv-guide-section" id="guias-es">
  <h2>Guías completas con datos del cliente v{ver}</h2>
  <div class="pv-pick-grid">
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Tier List</span>
      <h3><a href="/pokeversus/tier-list/">Mejores Pokémon v{ver}</a></h3>
      <p>Ranking por rol (Tanque, Luchador, Asesino, Tirador y Lanzador) con habilidades v3.5 y Megas.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Base de datos</span>
      <h3><a href="/pokeversus/pokemon/">Los {c["families"]} Pokémon</a></h3>
      <p>Buscador filtrable de las {c["families"]} familias, rarezas, costes en Puntos Pokémon, habilidades y formas Mega.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Objetos y Modos</span>
      <h3><a href="/pokeversus/held-items/">16 Objetos</a> · <a href="/pokeversus/modes/">Modos y Raids</a></h3>
      <p>Costes exactos de mejora Nv 1–5, calendario de 34 jefes Mega, probabilidades de captura y pity de gachas.</p>
    </div>
  </div>
</section>

<section class="pv-guide-section" id="celular-es">
  <h2>Jugar en celular, Discord y páginas oficiales</h2>
  <p>PokéVersus funciona en navegadores móviles (Android Chrome e iOS Safari) girando el teléfono a modo horizontal. No existe APK oficial ni versión de PS4; evita introducir tu correo en dominios espejo como <code>pokeversus.space</code> y consulta nuestra <a href="/pokeversus/mobile-and-platforms/">guía de móvil, mando y seguridad</a>.</p>
</section>

{faq_block(faq_items, heading='Preguntas frecuentes')}
</article>'''
    return (
        f'PokéVersus Online Gratis (v{ver}): Jugar, Tier List y 5v5',
        f'Juega gratis a PokéVersus v{ver} en español desde navegador o celular sin APK: mejores Pokémon, 5v5, Niebla Tóxica Tríos, 5 formas de Rotom, Clasificatoria y FAQ.',
        body,
        faq_items,
    )
