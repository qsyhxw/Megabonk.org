"""New PokéSurvivor guide pages added in the 2026-12-05 and 2026-12-23 /buquan batches (SOP 05A / 08).

All game mechanics, codes, abilities, Pokédex entries, move evolutions, held items, powers,
shinies, run events, weather, type multipliers, mastery milestones and upgrades are built from
versioned JSON files in data/ (sourced from pokesurvivor.com and multi-source code trackers).
Keep this module free of _private dependencies so CI and scheduled rule sync rebuilds remain deterministic.
"""
from datetime import date, datetime, timezone
from html import escape
import json
from pathlib import Path
from poke_survivor_rules import load as load_rules, fill, money, long_date
from poke_survivor_v320 import fig, tbl, ol, ul, a, GAME

ROOT = Path(__file__).resolve().parents[1]
ICONS = '/assets/poke-survivor/icons/'
UPDATED = 'December 23, 2026'


def _parse_utc_dt(raw, end_of_day=False):
    s = str(raw).strip()
    if len(s) == 10 and 'T' not in s and 't' not in s and ' ' not in s:
        d = date.fromisoformat(s)
        if end_of_day:
            return datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=timezone.utc)
        return datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=timezone.utc)
    iso = s.replace(' ', 'T').replace('t', 'T')
    if iso.endswith(('Z', 'z')):
        iso = iso[:-1] + '+00:00'
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_as_of(as_of, updated_iso):
    if as_of is None:
        return datetime.now(timezone.utc)
    if as_of == '__UPDATED__':
        return _parse_utc_dt(updated_iso, end_of_day=True)
    return _parse_utc_dt(as_of, end_of_day=True)


def _load_codes(as_of=None):
    data = json.loads((ROOT / 'data/poke-survivor-codes.json').read_text(encoding='utf-8'))
    ref_dt = _parse_as_of(as_of, data['updated'])
    ref_date = ref_dt.date()
    active, older, expired = [], [], []
    for row in data['codes']:
        added_raw = str(row['added']).strip()
        if len(added_raw) == 10 and 'T' not in added_raw and 't' not in added_raw and ' ' not in added_raw:
            if date.fromisoformat(added_raw) > ref_date:
                continue
        else:
            if _parse_utc_dt(added_raw) > ref_dt:
                continue

        exp = row.get('expires_at')
        if exp:
            is_exp = _parse_utc_dt(exp) <= ref_dt
        else:
            is_exp = row.get('status') == 'expired'

        entry = dict(row)
        entry['is_expired'] = is_exp
        review_by = row.get('review_by')
        needs_review = bool(not is_exp and review_by and date.fromisoformat(str(review_by)[:10]) < ref_date)
        entry['needs_review'] = needs_review

        if is_exp:
            expired.append(entry)
        elif row.get('status') == 'older':
            older.append(entry)
        else:
            active.append(entry)
    return data, active, older, expired, ref_date


def _codes_table(rows, lang='en'):
    rk = f'reward_{lang}'
    nk = f'note_{lang}'
    headers = {
        'en': ['Code', 'Listed reward', 'Status / notes'],
        'zh': ['兑换码 / 兌換碼', '公开奖励内容', '状态说明'],
        'es': ['Código', 'Recompensa listada', 'Estado / notas'],
    }[lang]
    def _note_text(r):
        if not r.get('is_expired') and r.get('expires_at') and r.get('status') == 'expired':
            exp_iso = str(r['expires_at'])
            txt = {
                'en': f'Time-limited code · expires {exp_iso}',
                'zh': f'限时兑换码 · 截止 {exp_iso}',
                'es': f'Código temporal · expira el {exp_iso}',
            }[lang]
        else:
            txt = r[nk]
        if r.get('needs_review') and r.get('review_by'):
            rb = str(r['review_by'])[:10]
            suffix = {
                'en': f' · Pending re-verification (past review date {rb})',
                'zh': f' · 待复核（已过复核日 {rb}）',
                'es': f' · Pendiente de verificación (fecha de revisión {rb})',
            }[lang]
            txt = f'{txt}{suffix}'
        return txt

    return tbl(headers, [
        [f'<code class="ps-code">{escape(r["code"])}</code>', escape(r[rk]), escape(_note_text(r))]
        for r in rows
    ])


def _abilities_table_html():
    data = json.loads((ROOT / 'data/poke-survivor-abilities.json').read_text(encoding='utf-8'))
    items = data['abilities']
    cats = []
    for x in items:
        if x['category'] not in cats:
            cats.append(x['category'])
    custom_n = sum(1 for x in items if x['custom'])
    cat_opts = ''.join(f'<option value="{escape(c, quote=True)}">{escape(c)}</option>' for c in cats)
    rows = []
    for ab in items:
        pokes = ', '.join(ab['pokemon'][:10])
        if len(ab['pokemon']) > 10:
            pokes += f' (+{len(ab["pokemon"]) - 10} more)'
        if not pokes:
            pokes = '—'
        search = f"{ab['name']} {ab['category']} {ab['effect']} {' '.join(ab['pokemon'])}".lower()
        rows.append(
            f'<tr data-idx="{len(rows)}" data-name="{escape(ab["name"].lower(), quote=True)}" data-pokes="{ab["pokemon_count"]}" '
            f'data-cat="{escape(ab["category"], quote=True)}" data-custom="{"1" if ab["custom"] else "0"}" '
            f'data-search="{escape(search, quote=True)}">'
            f'<td><strong>{escape(ab["name"])}</strong></td>'
            f'<td>{escape(ab["category"])}</td>'
            f'<td>{escape(ab["effect"])}</td>'
            f'<td>{escape(pokes)}</td></tr>'
        )
    controls = (
        '<div class="ps-filter-bar" role="search" aria-label="Filter PokéSurvivor abilities">'
        '<input id="ps-ab-q" type="search" placeholder="Search ability, effect or Pokémon…" aria-label="Search abilities">'
        f'<select id="ps-ab-cat" aria-label="Filter by category"><option value="">All {len(cats)} categories</option>{cat_opts}</select>'
        '<select id="ps-ab-sort" aria-label="Sort abilities">'
        '<option value="default">Sort: Official groups</option>'
        '<option value="name">Sort: Name (A–Z)</option>'
        '<option value="pokes">Sort: Most Pokémon</option>'
        '</select>'
        f'<label class="ps-check"><input id="ps-ab-custom" type="checkbox"> Unique effects only ({custom_n})</label>'
        '</div>'
        f'<p class="ps-filter-count" id="ps-ab-count">Showing {len(items)} of {len(items)} abilities</p>'
    )
    table = (
        '<div class="table-wrap"><table id="ps-abilities-table"><thead><tr>'
        '<th scope="col">Ability</th><th scope="col">Category</th>'
        '<th scope="col">In-run effect</th><th scope="col">Pokémon with it (H = hidden)</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
    )
    return data, controls + table + '<script defer src="/assets/poke-survivor/abilities.js"></script>'


def _pokedex_table_html():
    data = json.loads((ROOT / 'data/poke-survivor-pokedex.json').read_text(encoding='utf-8'))
    pokes = data['pokemon']
    regions = []
    types = set()
    for p in pokes:
        if p['region'] not in regions:
            regions.append(p['region'])
        for t in p['types']:
            types.add(t)
    reg_opts = ''.join(f'<option value="{escape(r, quote=True)}">{escape(r)}</option>' for r in regions)
    type_opts = ''.join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in sorted(types))
    starters_n = sum(1 for p in pokes if p['starter'])
    legs_n = sum(1 for p in pokes if p['legendary'])
    regs_n = sum(1 for p in pokes if p['regional'])
    rows = []
    for p in pokes:
        role_tags = []
        if p['starter']:
            role_tags.append('Starter')
        if p['legendary']:
            role_tags.append('Legendary')
        if p['regional']:
            role_tags.append('Regional')
        role_txt = ', '.join(role_tags) if role_tags else 'Standard'
        ab_txt = ', '.join(p['abilities']) if p['abilities'] else '—'
        arena_txt = ' / '.join(p['arenas']) if p['arenas'] else '—'
        pa = p.get('pa')
        sa = p.get('sa')
        hp = p.get('hp')
        spd = p.get('spd')
        bst = p.get('bst')
        rar = p.get('rarity')
        pa_sa_txt = f'{pa:.2f} / {sa:.2f}' if (pa is not None and sa is not None) else '—'
        hp_spd_txt = f'{hp} / {spd}' if (hp is not None and spd is not None) else '—'
        bst_txt = str(bst) if bst is not None else '—'
        rar_txt = f'{rar}★' if rar is not None else '—'
        search = f"{p['num']} {p['name']} {p['region']} {' '.join(p['types'])} {role_txt} {ab_txt} {arena_txt} {rar_txt}".lower()
        rows.append(
            f'<tr data-idx="{len(rows)}" data-name="{escape(p["name"].lower(), quote=True)}" '
            f'data-region="{escape(p["region"], quote=True)}" '
            f'data-types="{escape("|".join(p["types"]), quote=True)}" '
            f'data-starter="{"1" if p["starter"] else "0"}" '
            f'data-legendary="{"1" if p["legendary"] else "0"}" '
            f'data-regional="{"1" if p["regional"] else "0"}" '
            f'data-pa="{pa if pa is not None else 0}" '
            f'data-sa="{sa if sa is not None else 0}" '
            f'data-bst="{bst if bst is not None else 0}" '
            f'data-spd="{spd if spd is not None else 0}" '
            f'data-search="{escape(search, quote=True)}">'
            f'<td>{escape(p["num"])}</td>'
            f'<td><strong>{escape(p["name"])}</strong></td>'
            f'<td>{escape(p["region"])}</td>'
            f'<td>{escape(" / ".join(p["types"]))}</td>'
            f'<td>{escape(rar_txt)}</td>'
            f'<td>{escape(pa_sa_txt)}</td>'
            f'<td>{escape(hp_spd_txt)}</td>'
            f'<td>{escape(bst_txt)}</td>'
            f'<td>{escape(ab_txt)}</td>'
            f'<td>{escape(arena_txt)}</td></tr>'
        )
    rows.append('<tr data-empty-row hidden><td colspan="10">No Pokémon forms match your filter.</td></tr>')
    controls = (
        '<div class="ps-filter-bar" role="search" aria-label="Filter PokéSurvivor Pokédex">'
        '<input id="ps-dex-q" type="search" placeholder="Search Pokémon, #number, ability or arena…" aria-label="Search Pokédex">'
        f'<select id="ps-dex-gen" aria-label="Filter by region"><option value="">All {len(regions)} regions</option>{reg_opts}</select>'
        f'<select id="ps-dex-type" aria-label="Filter by type"><option value="">All {len(types)} types</option>{type_opts}</select>'
        '<select id="ps-dex-role" aria-label="Filter by category">'
        '<option value="">All Pokémon</option>'
        f'<option value="starter">Starters ({starters_n})</option>'
        f'<option value="legendary">Legendaries ({legs_n})</option>'
        f'<option value="regional">Regional forms ({regs_n})</option>'
        '</select>'
        '<select id="ps-dex-sort" aria-label="Sort Pokédex">'
        '<option value="default">Sort: Pokédex #</option>'
        '<option value="sa">Sort: Highest Sp.Atk (SA)</option>'
        '<option value="pa">Sort: Highest Phys.Atk (PA)</option>'
        '<option value="bst">Sort: Highest BST</option>'
        '<option value="spd">Sort: Fastest Speed</option>'
        '<option value="name">Sort: Name (A–Z)</option>'
        '</select>'
        '</div>'
        f'<p class="ps-filter-count" id="ps-dex-count" aria-live="polite">Showing {len(pokes)} of {len(pokes)} Pokémon forms</p>'
    )
    table = (
        '<div class="table-wrap"><table id="ps-pokedex-table"><thead><tr>'
        '<th scope="col">#</th><th scope="col">Pokémon</th><th scope="col">Region</th>'
        '<th scope="col">Type</th><th scope="col">Rarity</th><th scope="col">PA / SA</th>'
        '<th scope="col">HP / SPD</th><th scope="col">BST</th>'
        '<th scope="col">Abilities (H = hidden)</th><th scope="col">Rift arena</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
    )
    return data, controls + table + '<script defer src="/assets/poke-survivor/pokedex.js"></script>'


def _pk_icon(dex, size=32, eager=False):
    loading = '' if eager else ' loading="lazy"'
    return (f'<img class="ps-pk-icon" src="{ICONS}p-{int(dex)}.webp" '
            f'width="{size}" height="{size}"{loading} decoding="async" alt="">')


def _tier_pill(tier):
    t = str(tier).upper()
    return f'<span class="ps-tier-pill ps-tier-pill-{t.lower()}">{escape(t)}</span>'


def _load_tier_data():
    return json.loads((ROOT / 'data/poke-survivor-tier-list.json').read_text(encoding='utf-8'))


def _megas_comparison_table(tier_data, limit=None):
    rows = []
    megas = tier_data['megas'][:limit] if limit else tier_data['megas']
    for m in megas:
        rows.append([
            _tier_pill(m['tier']),
            f'<span class="ps-pk-cell">{_pk_icon(m["base_dex"], 28)}{escape(m["name"])}</span>',
            f'{m["pa"]:.2f} / {m["sa"]:.2f}',
            f'{m["hp"]} / {m["spd"]}',
            escape(m['note']),
        ])
    return tbl(['Tier', 'Mega / Primal', 'PA / SA', 'HP / SPD', 'In-run strength & trade-off'], rows)


def _tier_list_page(tier_data):
    roster = tier_data['pokemon_tiers']
    starters = tier_data['starters']
    megas = tier_data['megas']
    moves = tier_data['moves_tier']
    shifts = tier_data['patch_shifts']
    faqs = tier_data['faqs']

    tier_order = [('S', 'Meta peaks'), ('A', 'Top picks'), ('B', 'Strong clears'), ('C', 'Situational')]
    by_tier = {t: [p for p in roster if p['tier'] == t] for t, _ in tier_order}

    grid_rows = []
    for t, sub in tier_order:
        chips = []
        for p in by_tier[t]:
            chips.append(
                f'<a class="tier-chip" href="#mon-{escape(p["slug"], quote=True)}">'
                f'{_pk_icon(p["dex"], 32, eager=(t in ("S", "A")))}'
                f'<span>{escape(p["name"])}<small>{escape(p["attack_side"])} · {p["rarity"]}★</small></span></a>'
            )
        grid_rows.append(
            f'<div class="tier-row tier-{t.lower()}">'
            f'<div class="tier-label">{t}<small>{escape(sub)}</small></div>'
            f'<div class="tier-chips">{"".join(chips)}</div></div>'
        )
    tier_grid_html = (
        f'<p class="tier-meta-note">Community-Reported Rankings · Patch {escape(tier_data["patch"])} · '
        f'Live stats (<code>{escape(tier_data["client_version"])}</code>) · click any chip to jump to stats &amp; build.</p>'
        f'<div class="tier-grid" aria-label="PokéSurvivor S to C Tier List">{"".join(grid_rows)}</div>'
    )

    goals_tbl = tbl(['Goal', 'Best picks', 'Why they win', 'Trade-off'], [
        ['Arceus max damage', 'Mewtwo · Deoxys · Solgaleo · Dialga · Spectrier', '1.50+ live attack multipliers paired with homing Psychic moves, Shadow Ball (+25% debuff) or top signature moves', '5★ banner grind (70-pull regional pity); large sprites need tighter Hall of Origin movement'],
        ['Survival past 40:00', 'Mew · Tapu Fini · Tentacruel', 'Wide TM access for Quick Attack + U-Turn dashes plus Aqua Ring & Synthesis heal stacking (immune to Arceus item breaks)', 'Mew lost Mist Ball on Dec 11; survival builds trade raw DPS for dash/heal safety'],
        ['Best 4★ budget carries', 'Espeon · Kartana · Blacephalon · Xurkitree · Gengar', 'Easier 4★ gacha odds with compact hitboxes and 1.42–1.70 live multipliers that outscore many 5★ legendaries', 'Kartana (97 HP / 31 Sp.Def) and Blacephalon (94 HP) are glass cannons until upgraded'],
        ['Best starters (of 29)', 'Scorbunny · Litten · Froakie · Charmander', 'Fastest early-wave clears (107–108 Lv1 speed) or high-ceiling Mega Charizard X/Y & Ash-Greninja scaling', 'Starters start at ~310 BST and need Lv20/40 evolutions before matching 4★/5★ pulls'],
        ['Best Mega powers', 'Mega Mewtwo X/Y · Mega Alakazam · Mega Gengar · Mega Blastoise', '40 s of massive special multipliers (1.64–1.77 SA) and ranged kits that keep firing while kiting Arceus', 'Melee Megas (Metagross, Gyarados, Garchomp) struggle to stay close in Hall of Origin'],
    ])

    roster_rows = []
    for idx, p in enumerate(roster):
        t_str = ' / '.join(p['types'])
        search = f"{p['name']} {p['tier']} {p['category']} {p['attack_side']} {t_str} {p['best_for']} {p['power_pick']} {p['dec_build']} {p['reason']}".lower()
        roster_rows.append(
            f'<tr id="mon-{escape(p["slug"], quote=True)}" data-idx="{idx}" '
            f'data-slug="{escape(p["slug"], quote=True)}" '
            f'data-name="{escape(p["name"].lower(), quote=True)}" '
            f'data-tier="{escape(p["tier"], quote=True)}" '
            f'data-cat="{escape(p["category"], quote=True)}" '
            f'data-side="{escape(p["attack_side"], quote=True)}" '
            f'data-mega="{"1" if p["has_mega"] else "0"}" '
            f'data-pa="{p["pa"]}" data-sa="{p["sa"]}" data-bst="{p["bst"]}" data-spd="{p["spd"]}" '
            f'data-search="{escape(search, quote=True)}">'
            f'<td>{_tier_pill(p["tier"])}</td>'
            f'<td><span class="ps-pk-cell">{_pk_icon(p["dex"], 28)}{escape(p["name"])}</span><br><small>{escape(t_str)} · {p["rarity"]}★</small></td>'
            f'<td>{p["pa"]:.2f} / {p["sa"]:.2f}<br><small>HP {p["hp"]} · SPD {p["spd"]} · BST {p["bst"]}</small></td>'
            f'<td><strong>{escape(p["best_for"])}</strong><br><small>{escape(p["power_pick"])}</small></td>'
            f'<td>{escape(p["dec_build"])}</td>'
            f'<td>{escape(p["reason"])}</td></tr>'
        )
    roster_rows.append('<tr data-empty-row hidden><td colspan="6">No ranked Pokémon match your current filters.</td></tr>')
    leg_n = sum(1 for p in roster if p['category'] == 'legendary')
    nonleg_n = sum(1 for p in roster if p['category'] == 'non-legendary')
    mega_n = sum(1 for p in roster if p['has_mega'])
    roster_controls = (
        '<div class="ps-filter-bar" role="search" aria-label="Filter ranked PokéSurvivor Pokémon">'
        '<input id="ps-tier-q" type="search" placeholder="Search Pokémon, move, debuff or role…" aria-label="Search ranked Pokémon">'
        f'<select id="ps-tier-filter" aria-label="Filter by tier"><option value="">All tiers ({len(roster)})</option>'
        f'<option value="S">S-Tier ({len(by_tier["S"])})</option>'
        f'<option value="A">A-Tier ({len(by_tier["A"])})</option>'
        f'<option value="B">B-Tier ({len(by_tier["B"])})</option>'
        f'<option value="C">C-Tier ({len(by_tier["C"])})</option></select>'
        f'<select id="ps-tier-cat" aria-label="Filter by pool"><option value="">All pools</option>'
        f'<option value="legendary">5★ Legendaries ({leg_n})</option>'
        f'<option value="non-legendary">4★ / Non-Legendaries ({nonleg_n})</option>'
        f'<option value="mega">Has Mega / Primal ({mega_n})</option></select>'
        '<select id="ps-tier-side" aria-label="Filter by attack side"><option value="">All attack sides</option>'
        '<option value="Special">Special</option><option value="Physical">Physical</option><option value="Mixed">Mixed</option></select>'
        '<select id="ps-tier-sort" aria-label="Sort ranked roster">'
        '<option value="default">Sort: Tier order</option>'
        '<option value="sa">Sort: Highest Sp.Atk (SA)</option>'
        '<option value="pa">Sort: Highest Phys.Atk (PA)</option>'
        '<option value="bst">Sort: Highest BST</option>'
        '<option value="spd">Sort: Fastest Speed</option>'
        '<option value="name">Sort: Name (A–Z)</option></select>'
        '<button type="button" class="ps-reset-btn" id="ps-tier-reset">Reset</button>'
        '</div>'
        f'<p class="ps-filter-count" id="ps-tier-count" aria-live="polite">Showing {len(roster)} of {len(roster)} ranked Pokémon</p>'
    )
    roster_tbl = (
        '<div class="table-wrap"><table id="ps-tier-table"><thead><tr>'
        '<th scope="col">Tier</th><th scope="col">Pokémon</th><th scope="col">Live PA / SA &amp; Stats</th>'
        '<th scope="col">Role &amp; Power</th><th scope="col">Dec 2026 Build &amp; TMs</th><th scope="col">Why it ranks here</th>'
        '</tr></thead><tbody>' + ''.join(roster_rows) + '</tbody></table></div>'
        '<script defer src="/assets/poke-survivor/tier-list.js"></script>'
    )

    starter_rows = []
    for s in starters:
        mega_tag = 'Yes' if s['has_mega'] else 'No'
        starter_rows.append([
            _tier_pill(s['tier']),
            f'<span class="ps-pk-cell">{_pk_icon(s["dex"], 28)}{escape(s["name"])}</span><br><small>{escape(s["region"])} · {escape(" / ".join(s["types"]))}</small>',
            f'{s["lv1_pa"]:.2f} / {s["lv1_sa"]:.2f} · SPD {s["lv1_spd"]}',
            f'<strong>{escape(s["final_name"])}</strong><br><small>PA {s["final_pa"]:.2f} / SA {s["final_sa"]:.2f} · HP {s["final_hp"]} · SPD {s["final_spd"]}</small>',
            mega_tag,
            escape(s['note']),
        ])
    starters_tbl = tbl(['Tier', 'Starter', 'Lv 1 PA / SA & SPD', 'Lv 40 Final Form (Live Stats)', 'Mega?', 'Why pick it'], starter_rows)

    moves_tbl = tbl(['Tier', 'Move / Buff / Debuff', 'Category', 'Type', 'Post-Dec 14 role'], [
        [_tier_pill(m['tier']), f'<strong>{escape(m["name"])}</strong>', escape(m['category']), escape(m['type']), escape(m['why'])]
        for m in moves
    ])

    shifts_tbl = tbl(['Patch date', 'What changed', 'Tier list impact'], [
        [escape(s['date']), escape(s['change']), escape(s['impact'])] for s in shifts
    ])

    faq_html = ''.join(
        f'<details class="ps-faq-item" open><summary>{escape(item["q"])}</summary><p>{escape(item["a"])}</p></details>'
        for item in faqs
    )

    return dict(
        slug='tier-list/',
        format='tier',
        updated='December 28, 2026',
        title='PokéSurvivor Tier List (Dec 2026): Best Pokémon & Megas',
        desc=f'PokéSurvivor tier list updated for the Dec 2026 442-move rework: S to C rankings for {len(roster)} top Pokémon, all {len(starters)} starters, {len(megas)} Megas and best post-nerf moves.',
        h1='PokéSurvivor Tier List (December 2026): Best Pokémon, Starters & Megas',
        answer=(
            f'Mewtwo, Deoxys, Mew, Solgaleo, Dialga, Spectrier, Espeon and Tyranitar lead S-tier ({len(roster)} spotlight Pokémon, {len(starters)} starters, {len(megas)} Megas) after the December 442-move rework.'
        ),
        lead=tier_grid_html,
        parts=[
            ('goals', 'Best Pokémon by goal',
             '<p>Raw Base Stat Total does not decide Hall of Origin runs: smaller hitboxes, self-tracking attacks and post-Dec 11 Buff + Debuff stacking decide who out-damages and outlasts Arceus.</p>'
             + goals_tbl),
            ('rankings', f'Interactive Tier List & Live Client Stats ({len(roster)} Pokémon)',
             f'<p>Every PA (physical attack multiplier), SA (special attack multiplier), HP, Speed and BST below comes directly from the December 25 live client. Want stats for all 1,082 playable forms? Open the ' + a('pokedex/', 'full PokéSurvivor Pokédex') + '.</p>'
             + roster_controls + roster_tbl),
            ('starters', f'Best Starters Ranked (All {len(starters)} Starters)',
             f'<p>Your partner evolves at levels 20 and 40 during a run, so compare both Level 1 speed/attack and Level 40 final-stage multipliers plus minute-20 Mega access.</p>'
             + starters_tbl),
            ('megas', f'Mega &amp; Primal Evolution Tier List (Top {len(megas)})',
             '<p>Defeating Eternamax Eternatus at minute 20 unlocks one power for the rest of the run (see ' + a('powers/', 'all four powers compared') + '). Stats below come from the Dec 25 live client; Arceus benchmark scores come from Nov 22, 2026 community 35-Mega testing. Ranged special Megas dominate Hall of Origin, while pure melee Megas like Mega Metagross, Mega Gyarados and standard Mega Garchomp drop sharply against Arceus.</p>'
             + _megas_comparison_table(tier_data)),
            ('moves', f'Best Moves, Buffs &amp; Debuffs After the Dec 14 Patch ({len(moves)} Key Picks)',
             '<p>Since December 11, every Pokémon only learns moves and TMs from the official Pokémon games, and since December 14 solo Nasty Plot / Swords Dance max out at ×2.14. Live client checks confirm three stacking rules: (1) <strong>self-buffs multiply with vulnerability debuffs</strong>; (2) <strong>Shadow Ball</strong> and <strong>Smack Down</strong> share the same <code>shredUntil</code> ×1.25 (+25%) timer (carrying both refreshes uptime rather than stacking twice), while <strong>Taunt</strong> adds a separate +30% multiplier; and (3) Dec 14 community code testing reports that a single-stat buff (<strong>Nasty Plot / Swords Dance</strong>) stacks multiplicatively with a dual-stat <code>ATK+SP.ATK</code> buff (<strong>Growth / Charge</strong>). Browse all 442 recipes in the ' + a('moves/', 'moves database') + ' and full synergies in ' + a('builds/', 'physical, special and bond builds') + '.</p>'
             + moves_tbl),
            ('shifts', 'December 2026 Patch Shifts: Who Rose &amp; Who Dropped',
             '<p>Older October and November tier lists still rank Mew with Mist Ball, Xerneas with Nasty Plot and Thundurus with pre-nerf Wildbolt Storm. Check these four December patches before copying an old build:</p>'
             + shifts_tbl + '<p>For full minute-20 Eternatus phases and minute-40+ Arceus survival routing, continue to ' + a('arceus-judgment/', 'Eternatus &amp; Judgment of Arceus guide') + '.</p>'),
            ('faq', 'Frequently Asked Questions', faq_html),
        ],
        sources=[],
        related=[('builds/', 'Builds: physical, special and bonds'), ('pokedex/', 'Pokédex: 1,082 forms & stats'), ('powers/', 'Mega, Dynamax, Z-Ring & Terastal'), ('arceus-judgment/', 'Eternatus & Judgment of Arceus')],
        image='game/run-hud.webp',
    )


def _icon_label(icon, label):
    if not icon:
        return f'<strong>{escape(label)}</strong>'
    return (f'<span class="ps-item-cell"><img class="ps-inline-icon" src="{ICONS}{icon}" '
            f'width="24" height="24" decoding="async" alt="">{escape(label)}</span>')


def _moves_table_html():
    data = json.loads((ROOT / 'data/poke-survivor-moves.json').read_text(encoding='utf-8'))
    moves = data['moves']
    types = sorted({m['type'] for m in moves})
    cats = sorted({m['category'] for m in moves})
    type_opts = ''.join(f'<option value="{escape(t)}">{escape(t)}</option>' for t in types)
    cat_opts = ''.join(f'<option value="{escape(c)}">{escape(c)}</option>' for c in cats)
    rows = []
    for m in moves:
        evo = m['evolution']
        search = f"{m['name']} {m['type']} {m['category']} {m['pattern']} {m['desc']} {evo}".lower()
        rows.append(
            f'<tr data-type="{escape(m["type"], quote=True)}" data-cat="{escape(m["category"], quote=True)}" '
            f'data-evo="{"1" if evo else "0"}" data-search="{escape(search, quote=True)}">'
            f'<td><strong>{escape(m["name"])}</strong></td>'
            f'<td>{escape(m["type"])}</td>'
            f'<td>{escape(m["category"])}</td>'
            f'<td>{escape(m["pattern"])}</td>'
            f'<td>{escape(m["desc"])}</td>'
            f'<td>{escape(evo) if evo else "—"}</td></tr>'
        )
    controls = (
        '<div class="ps-filter-bar" role="search" aria-label="Filter PokéSurvivor moves">'
        '<input id="ps-move-q" type="search" placeholder="Search move, effect or stat card…" aria-label="Search moves">'
        f'<select id="ps-move-type" aria-label="Filter by type"><option value="">All 18 types</option>{type_opts}</select>'
        f'<select id="ps-move-cat" aria-label="Filter by category"><option value="">All categories</option>{cat_opts}</select>'
        '<label class="ps-check"><input id="ps-move-evo" type="checkbox"> Evolvable only (349)</label>'
        '</div>'
        f'<p class="ps-filter-count" id="ps-move-count">Showing {len(moves)} of {len(moves)} moves</p>'
    )
    table = (
        '<div class="table-wrap"><table id="ps-moves-table"><thead><tr>'
        '<th scope="col">Move</th><th scope="col">Type</th><th scope="col">Category</th>'
        '<th scope="col">Pattern</th><th scope="col">Effect</th><th scope="col">Evolution (Lv 5 + stat card)</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
    )
    return controls + table + '<script defer src="/assets/poke-survivor/moves.js"></script>'


def _items_tables():
    data = json.loads((ROOT / 'data/poke-survivor-items.json').read_text(encoding='utf-8'))
    held_rows = [[_icon_label(x['icon'], x['name']), escape(x['effect'])] for x in data['held']]
    single_rows = [[f'<strong>{escape(x["name"])}</strong>', escape(x['effect'])] for x in data['single_use']]
    orb_rows = [[f'<strong>{escape(x["name"])}</strong>', escape(x['effect'])] for x in data['orbs']]
    return (
        tbl(['Held item', 'Effect'], held_rows),
        tbl(['Single-use item', 'Effect'], single_rows),
        tbl(['Mystery Dungeon orb', 'Effect (keys 5–8)'], orb_rows),
    )


def _upgrades_full_table():
    r = load_rules()
    rows = []
    for name, info in r['upgrades'].items():
        price = money(info['first']) if info['first'] == info['last'] else f"{money(info['first'])} → {money(info['last'])}"
        rows.append([f'<strong>{escape(name)}</strong>', escape(info['effect']), str(info['max']), price, money(info['total'])])
    return tbl(['Upgrade', 'Effect per level', 'Max', 'Price per level', 'Total cost'], rows)


def extra_pages(as_of=None):
    r = load_rules()
    tier_data = _load_tier_data()
    held_tbl, single_tbl, orb_tbl = _items_tables()
    codes_data, active_codes, older_codes, expired_codes, ref_date = _load_codes(as_of=as_of)
    codes_date = long_date(codes_data['updated'])
    _cd = date.fromisoformat(codes_data['updated'])
    _es_months = ['', 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
    _es_short = ['', 'ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
    codes_date_iso = codes_data['updated']
    codes_date_zh = f'{_cd.year} 年 {_cd.month} 月 {_cd.day} 日'
    codes_date_zh_compact = f'{_cd.year}年{_cd.month}月{_cd.day}日'
    codes_date_es = f'{_cd.day} de {_es_months[_cd.month]} de {_cd.year}'
    codes_date_es_short = f'{_cd.day} {_es_short[_cd.month]} {_cd.year}'
    ref_iso = ref_date.isoformat()
    status_date_en = long_date(ref_iso) if ref_iso != codes_date_iso else codes_date
    status_date_zh = f'{ref_date.year} 年 {ref_date.month} 月 {ref_date.day} 日' if ref_iso != codes_date_iso else codes_date_zh
    status_date_es = f'{ref_date.day} de {_es_months[ref_date.month]} de {ref_date.year}' if ref_iso != codes_date_iso else codes_date_es
    status_date_es_short = f'{ref_date.day} {_es_short[ref_date.month]} {ref_date.year}' if ref_iso != codes_date_iso else codes_date_es_short
    en_lead_date = f'as of {status_date_en}, data checked {codes_date}' if ref_iso != codes_date_iso else f'checked {codes_date}'
    zh_lead_date = f'截至 {ref_iso}，数据核对 {codes_date_iso}' if ref_iso != codes_date_iso else f'{codes_date_iso} 核对'
    es_lead_date = f'al {status_date_es_short}, revisado {codes_date_es_short}' if ref_iso != codes_date_iso else codes_date_es_short
    ab_data, ab_table_html = _abilities_table_html()
    ab_total = len(ab_data['abilities'])
    ab_custom = sum(1 for x in ab_data['abilities'] if x['custom'])
    ab_rest = ab_total - ab_custom
    dex_data, dex_table_html = _pokedex_table_html()
    dex_total = len(dex_data['pokemon'])
    dex_base = sum(1 for x in dex_data['pokemon'] if not x['regional'])
    dex_reg = sum(1 for x in dex_data['pokemon'] if x['regional'])
    dex_starters = sum(1 for x in dex_data['pokemon'] if x['starter'])
    dex_legs = sum(1 for x in dex_data['pokemon'] if x['legendary'])
    gen_counts = {}
    for x in dex_data['pokemon']:
        g = x['region']
        gen_counts.setdefault(g, [0, 0, 0])
        if x['regional']:
            gen_counts[g][1] += 1
        else:
            gen_counts[g][0] += 1
        if x['legendary']:
            gen_counts[g][2] += 1
    gen_summary_tbl = tbl(['Region', 'Base Pokémon', 'Regional forms', 'Legendaries'], [
        [escape(g), str(c[0]), str(c[1]), str(c[2])] for g, c in gen_counts.items()
    ])
    pages = [
        # 1. Gift Codes & Advent Calendar (08 F1 codes) — TDK/H1/canonical protected (00 §5A)
        dict(
            slug='codes/',
            format='codes',
            updated=codes_date,
            title='PokéSurvivor Codes (December 2026) – Active Gift Codes & How to Redeem',
            desc='Active PokéSurvivor gift codes for coins, gacha tickets and TMs, how to redeem them in Settings → Codes, December Advent calendar gifts and why codes expire.',
            h1='PokéSurvivor codes: gift codes and Advent calendar',
            language=(
                '<p class="language-switch">Languages: '
                '<a href="/poke-survivor/zh/codes/" lang="zh-Hans">中文兑换码 / 兌換碼</a> · '
                '<a href="/poke-survivor/es/codes/" lang="es">Español: Códigos</a></p>'
            ),
            answer=(
                f'There are {len(active_codes)} recently listed PokéSurvivor gift codes for PokéCoins, gacha tickets, TMs, Ability Capsules and shiny Pokémon. '
                'Redeem them in Settings → Codes on pokesurvivor.com (online account required; once per account), or open the Communities menu button to claim weekly creator Codes of the week (and any extra creator code shown alongside them) with one tap.'
            ),
            lead=(
                f'<p class="ps-lead-heading"><strong>Active PokéSurvivor codes ({len(active_codes)} listed, {en_lead_date})</strong></p>'
                + _codes_table(active_codes, 'en')
                + '<p>Milestone and community drops often carry a global claim cap or short time window, so redeem newer codes first. '
                  'Gifts sent directly by the team arrive in <strong>Settings → Mailbox</strong> without needing a code.</p>'
            ),
            parts=[
                ('expired', f'Older &amp; expired codes ({len(older_codes) + len(expired_codes)})',
                 '<p>Check this table before retrying a code that returns an error.</p>'
                 + _codes_table(older_codes + expired_codes, 'en')),
                ('redeem', 'How to redeem a code in PokéSurvivor',
                 ol([
                     f'Open {GAME} in your browser and sign in to your account (guest accounts cannot redeem codes).',
                     'Press the <strong>Settings</strong> gear icon in the top-right corner.',
                     'Open the <strong>Codes</strong> tab.',
                     'Type or paste the code exactly with its hyphen and press <strong>Redeem</strong>.',
                 ]) + fig('account')),
                ('where', 'Where new codes come from (and why they expire)',
                 ul([
                     '<strong>Creator communities &amp; Codes of the week (added 18 December, updated 28 December 2026):</strong> open the new <strong>Communities</strong> button in the main menu to join up to <strong>3</strong> creator communities by creator code or name search (up to 10 community joins per week, resetting Monday; leaving is free). Creators release a weekly gift code for their community that you can redeem directly from the same window with one tap—and following the <strong>28 December 2026</strong> fix (after the feature arrived on 25 December), a creator’s <strong>extra code</strong> now displays in the game’s Communities window right next to the weekly one. Staying active in communities also sends Monday mailbox rewards: coins for playing 1 hour each week (per community) and joining their tournaments, streak rare boxes, the red frame with your creator’s code and picture, community goal boxes and occasional −20% off your next skin. Creators themselves can tap “Go to your creator page” at the top of Communities to open their dashboard at <code>pokesurvivor.com/creators</code> with the same account. Note that since <strong>19 December 2026</strong>, Tier 3 Creator tournaments can also be locked with a separate join code given out on the creator’s stream—enter that code when joining the tournament inside Communities rather than in Settings → Codes.',
                     '<strong>Code Saturdays (rewards changed December 12):</strong> On Saturdays (Spain time), for every 100 new subscribers on the creator’s YouTube channel, one code is posted on Discord and another on the in-game forum — each giving <strong>10,000 PokéCoins and 20 ×10 tickets</strong> (milestones hit overnight are posted when the creator wakes up).',
                     '<strong>Mailbox in Settings (added December 13):</strong> Direct gifts from the game team (prizes, compensations and messages) now arrive in <strong>Settings → Mailbox</strong> rather than needing a manual code. A red dot appears on Settings whenever something is waiting; claim it whenever you want, and claimed items remain visible for 30 days.',
                     '<strong>Prize wheel &amp; Prestige Skip (added 2 January 2027):</strong> whenever a gift code or a <strong>Settings → Mailbox</strong> reward includes something random, a prize wheel now spins until it lands on your prize. Codes can also drop a <strong>Prestige Skip</strong>, which completes whichever 1 of a prestige’s 3 challenges you choose (one per prestige; also earned from mission claims at 5% on daily missions and 20% on weekly ones—see ' + a('mastery/#december-update', 'Mastery &amp; Prestige') + ').',
                     '<strong>Party Psyduck (20k subscribers):</strong> Since 15 December 2026, the 20,000-subscriber Psyduck skin is granted automatically when you enter the menu if you do not already own it (no manual claim or code needed). Check the Wardrobe skin collection to view all owned and missing skins and where each one comes from. The next skin milestone is 30,000.',
                     '<strong>Live streams (added 9 December 2026):</strong> when the creator is live, a sign appears under the red “LIVE” button noting that gift codes are given out on stream.',
                     '<strong>YouTube videos &amp; official Discord:</strong> outside Saturdays and streams, the creator drops codes in YouTube videos and in the Discord linked from the top bar of pokesurvivor.com.',
                     '<strong>Strict claim caps:</strong> many gift codes stop working after 350–500 global redemptions, so a code can fail even on the same day it was posted.',
                     '<strong>One claim per account:</strong> redeeming the same code twice returns an error; check your ticket or coin balance if you are unsure whether it went through.',
                 ])),
                ('advent', 'December Advent calendar (1–24 December)',
                 '<p>From 1 to 24 December, open your daily Delibird box with an online account (since 15 December 2026 it no longer pops up automatically on launch; since <strong>18 December 2026</strong>, the Advent calendar moved to the <strong>gift icon in the top bar next to What’s new</strong>, where it wiggles and shows a red dot when a box is ready, making room for Communities in the menu). Boxes reward tickets, coins, Ice-type Pokémon, the Glacial Frame (epic boxes) and six Christmas skins.</p>'
                 + tbl(['Date', 'Box tier', 'Key rule'], [
                     ['1–2 December', 'Standard / catch-up', 'Remain openable on any day if you started late'],
                     ['3–14, 16–20, 22–23 Dec', 'Daily box', 'Must be opened on its own date or it freezes'],
                     ['15, 21 &amp; 24 December', 'Legendary box', 'Guaranteed shiny Ice-type Pokémon and a Christmas skin (duplicate protection applies)'],
                 ]) + '<p>If the calendar only shows day numbers with missing boxes, reload pokesurvivor.com or pause ad-blocking extensions on the site. See ' + a('troubleshooting/', 'loading and calendar fixes') + '.</p>'),
                ('doofcraft', 'PokéSurvivor Doofcraft codes and wrong sites',
                 '<p>Settings → Codes only works on the official game at pokesurvivor.com. Other addresses such as pokesurvivor.doofcraft.com or third-party mirrors are separate sites and do not share accounts or official code redemptions. See ' + a('about/#which-game', 'how to tell the official game apart') + ' and ' + a('gacha/', 'all other ways to earn gacha tickets') + '.</p>'),
            ],
            sources=[],
            related=[('gacha/', 'Tickets and gacha pulls'), ('shinies/', 'Shinies odds and farming'), ('save-and-sync/', 'Account and save checks')],
            image='game/account.webp',
        ),

        # 2. Moves & Evolutions Database (08 F4 database)
        dict(
            slug='moves/',
            format='database',
            updated='December 13, 2026',
            title='PokéSurvivor Moves List: All 442 Moves & 349 Evolutions',
            desc='Searchable database of all 442 PokéSurvivor moves with type, damage or support category, attack pattern, effect and all 349 golden evolution recipes.',
            h1='PokéSurvivor moves: all 442 moves and evolutions',
            answer=(
                'PokéSurvivor has 442 moves across all 18 types, and 349 of them evolve into a stronger “+” version. '
                'To evolve a move, level it to 5 and pick its matching passive stat card (Power, Vigor, Reflexes, Sprint, Armor, Magnet, Synthesis or Learning) so the golden evolution card appears.'
            ),
            lead='<h2>Search all 442 moves and 349 evolutions</h2><p>Data: pokesurvivor.com moves list (442 moves, 349 evolvable, checked 15 December 2026). Filter by name, type, Physical, Special or Support category or evolvable status below.</p>' + _moves_table_html(),
            parts=[
                ('december-update', 'Card or TM?', '<p>Check how your partner learns the move. Level-up and egg moves appear on cards. For a tutor or TM move, check Kecleon’s catalog of 247 TMs.</p><p><strong>Missing from today’s stock?</strong> Buy any TM you want from the current selection first. For 50,000 coins, Kecleon replaces the selection with eight other TMs for your account only. Three swaps cost 150,000 coins and exhaust the daily limit. A swap does not guarantee the move you want. A dash in the evolution column means there is no golden recipe. Search “with Sprint” to see recipes that share a card.</p>'),
                ('rules', 'How move evolutions work',
                 ul([
                     '<strong>Step 1 – Match your partner’s strong side:</strong> physical partners deal 100% with Physical moves and reduced damage with Special moves (and vice versa). See ' + a('builds/', 'physical and special builds') + '.',
                     '<strong>Step 2 – Reach level 5:</strong> upgrade your main damaging move to level 5 before chasing extra utility buffs.',
                     '<strong>Step 3 – Pick the matching stat card:</strong> once the move is level 5 and you hold the required upgrade (such as Vigor, Power, Reflexes, Sprint or Armor), a golden evolution card enters the level-up pool.',
                     '<strong>Legendary signature moves:</strong> since 19 November 2026, signature moves such as Psystrike, Aeroblast, Sacred Fire, Judgment and Roar of Time also evolve with their “+” card.',
                 ]) + fig('levelup-physical')),
                ('slots', 'Best stat cards to pair with your moves',
                 tbl(['Stat card', 'What it evolves', 'When to take it'], [
                     ['Power', 'Body Slam, Hyper Beam, Slash', 'Core pick on physical partners'],
                     ['Reflexes', 'Hyper Voice, Judgment, Flamethrower', 'Core pick on special partners; also cuts cooldowns'],
                     ['Vigor', 'Tackle, Flare Blitz, Double-Edge', 'Great when you want extra HP plus 360° melee coverage'],
                     ['Magnet', 'Psychic, Hidden Power, Focus Blast', 'Check before spending a reroll on Power'],
                     ['Synthesis', 'Uproar', 'Look for this card when building around Uproar'],
                     ['Learning', 'Stored Power', 'Only Stored Power requires this card'],
                     ['Sprint', 'Quick Attack, Surf, Flame Charge, Extreme Speed', 'High value before Judgment of Arceus'],
                     ['Armor', 'Substitute, Dive, Counter', 'Take after your first two damage moves are set'],
                 ]) + '<p>Pair two evolved moves on your strong side with ' + a('rifts/', 'rift bonds') + ' so both fire from a single slot, then add ' + a('items/', 'held items') + ' that fit your attack pattern.</p>'
                    '<p><strong>December 13 balance &amp; damage tracking:</strong> <em>Wildbolt Storm</em> now fires up to 9 bolts (was 10), and <em>Thunderbolt</em> and <em>Hex</em> deal 15% less damage. The pause menu and end-of-run summary now show a <strong>“To Arceus”</strong> column with each move’s real damage dealt to Arceus (including broken moves), and F3 / pause totals exclude overkill.</p>'
                    '<p><strong>December 14 buff nerf:</strong> the damage buffs now add less. With full stacks, <em>Nasty Plot</em> and <em>Swords Dance</em> give ×1.42 at level 1 (was ×1.65), ×1.70 from level 3 (was ×2.09) and ×2.14 at max level (was ×2.78). <em>Dragon Dance</em> was cut by the same proportion (×1.35, ×1.59 and ×1.97; was ×1.55, ×1.92 and ×2.51) and still charges faster than Swords Dance. <em>Wildbolt Storm</em> had been dealing about 20 times a Thunder bolt (about 40 times evolved); each bolt now hits like Thunder with a slightly bigger radius, and the evolved move no longer adds bolts (9 at most).</p>'),
            ],
            sources=[],
            related=[('builds/', 'Physical, special and bond builds'), ('items/', 'All 24 held items and orbs'), ('rifts/', 'Rifts and bonds')],
            image='game/levelup-physical.webp',
        ),

        # 3. Held Items, Berries, Mochis & Orbs (08 F4 database)
        dict(
            slug='items/',
            format='database',
            updated='January 1, 2027',
            title='PokéSurvivor Items Guide: All 24 Held Items, Berries & Orbs',
            desc='Complete list of all 24 PokéSurvivor held items, 8 single-use berries and mochis, and 6 Mystery Dungeon orbs, plus the best items for damage, coins, shinies and Arceus.',
            h1='PokéSurvivor items: all 24 held items, berries and orbs',
            answer=(
                'PokéSurvivor has 24 held items, 8 single-use rewards and 6 Mystery Dungeon orbs. '
                'Calendar bosses and rift legendaries always drop a held item; you carry 1 by default, 2 with Second item ([[up:Second item]]) and 3 with Third item ([[up:Third item]]).'
            ),
            lead='<h2>Best held items by goal</h2>' + tbl(['Goal', 'Best held items to carry', 'Why'], [
                ['Maximum damage', _icon_label('choiceband.svg', 'Choice Band') + ' · ' + _icon_label('lifeorb.svg', 'Life Orb') + ' · ' + _icon_label('loadeddice.svg', 'Loaded Dice'), '+40% damage (locks active move), +30% damage, or +1 projectile on multi-hit moves'],
                ['Arceus survival', _icon_label('leftovers.svg', 'Leftovers') + ' · ' + _icon_label('choicescarf.svg', 'Choice Scarf') + ' · ' + _icon_label('superpads.svg', 'Super Pads'), '1.5% HP/s regen, +35% speed to outrun Arceus, −30% ground-warning damage (Focus Sash does not work on Arceus)'],
                ['Farming PokéCoins &amp; XP', _icon_label('amuletcoin.svg', 'Amulet Coin') + ' · ' + _icon_label('luckincense.svg', 'Luck Incense') + ' · ' + _icon_label('luckyegg.svg', 'Lucky Egg'), '+50% / +60% coins and +30% XP; coin and XP items still pay out even if Arceus breaks them'],
                ['Hunting wild shinies', _icon_label('rareincense.svg', 'Rare Incense') + ' · ' + _icon_label('radargoggles.svg', 'Radar Goggles'), 'Doubles wild shiny rate (host carries in co-op) and shows nearby shinies on the minimap'],
            ]),
            parts=[
                ('december-update', 'December 31 item changes: Exp. Candy, Focus Orb &amp; healing scaling', '<p><strong>31 December 2026 update:</strong> <strong>Exp. Candy</strong> now grants <strong>half a level</strong> right away (down from a full level) and drops like any other item, triggering immediately on pickup without taking a held-item slot. Locked chests now grant <strong>25% of a level</strong> in every mode (15% if crushed while Dynamaxed). <strong>Focus Orb</strong> is now the only effect that can exceed the <strong>60% critical hit chance cap</strong>—raising capped 60% crit to <strong>85% for 15 seconds</strong> for you and nearby teammates.</p><p><strong>Prior December changes:</strong> choose up to 99 per purchase in the shop if your Bag has room, and in Christmas Chase you can keep the same starting item across attempts. Since <strong>16 December 2026</strong>, <strong>Leftovers</strong> (along with <strong>Regenerator</strong>, <strong>Natural Cure</strong> and <strong>Healer</strong>) scales with your <strong>current max HP</strong>—including max HP gained during the run from Vigor or Health Mochi—rather than staying fixed to starting HP.</p>'),
                ('held', 'All 24 held items',
                 '<p>Held items last for the whole run. With the <strong>Starting item</strong> upgrade ([[up:Starting item]]), you can begin a run with an item bought in the Kecleon Shop for 500 coins (experience items are excluded).</p>'
                 + held_tbl),
                ('single', 'Single-use items (berries, mochis and Exp. Candy)',
                 '<p>Single-use rewards take no held-item slot. Exp. Candy and Mochis apply immediately when picked up; you can hold one of each Berry and it triggers automatically when needed.</p>'
                 + single_tbl),
                ('orbs', 'Mystery Dungeon orbs (keys 5–8)',
                 '<p>Carry up to 4 orbs at once and activate them with keys 5–8 (or tap on mobile, X on a controller). Orbs last only for the current run.</p>'
                 + orb_tbl + fig('upgrades')),
                ('slots', 'Item slots and Arceus break rules',
                 ul([
                     '<strong>Swapping when full:</strong> picking up a new held item when your slots are full lets you choose which existing item to replace.',
                     '<strong>Arceus breaks items:</strong> during the ' + a('arceus-judgment/', 'Judgment of Arceus') + ', one held item breaks at [[brk]] minutes (and at 8 if you carry a fourth).',
                     '<strong>Economy items still count:</strong> Amulet Coin, Exp. Charm and Luck Incense still apply their end-of-run bonus even if Arceus breaks them.',
                     '<strong>Focus Sash limit:</strong> Focus Sash saves you every 60 seconds during the main run, but Arceus ignores Focus Sash, Protect and Sturdy.',
                     '<strong>Creator tournaments (updated 25 December 2026):</strong> item choices carry a <strong>5-second</strong> timer (down from 10); if you do not choose in time, one item is picked at random. See ' + a('events/#december-update', 'Creator tournament rules') + '.',
                 ])),
            ],
            sources=[],
            related=[('builds/', 'Builds: physical, special and bonds'), ('arceus-judgment/', 'Judgment of Arceus'), ('shinies/', 'Shinies odds and Rare Incense')],
            image='game/upgrades.webp',
        ),

        # 4. Powers & Pokémon Forms (Mega, Dynamax, Z-Ring, Terastal)
        dict(
            slug='powers/',
            format='other',
            updated='January 1, 2027',
            title='PokéSurvivor Powers: Mega Evolution, Dynamax, Z-Moves & Terastal',
            desc='How to unlock and choose Mega Evolution, Dynamax, Gigantamax, Z-Power Ring and Terastal after beating Eternatus at minute 20, plus all four Pokémon form types.',
            h1='PokéSurvivor powers: Mega Evolution, Dynamax, Z-Moves and Terastal',
            answer=(
                'Beat Eternamax Eternatus at minute [[et]] to pick one power for the rest of the run: Mega Evolution (or Fusion/Primal), Dynamax/Gigantamax, Z-Power Ring or Terastal. '
                'Activate it with F on keyboard, B/X on controller or the round button on mobile; it lasts 12–40 seconds and recharges automatically.'
            ),
            lead='<h2>All four powers compared</h2>' + tbl(['Power', 'Duration', 'Recharge', 'Best use'], [
                [_icon_label('pmega.svg', 'Mega Evolution / Fusion'), '40 s', '90 s', 'Longest uptime; grants Mega types, stats and ability (85 Pokémon have a Mega)'],
                [_icon_label('pdyna.svg', 'Dynamax / Gigantamax'), '12 s', '80 s', 'Emergency survival and burst: double HP and +40% damage while giant'],
                [_icon_label('pzring.svg', 'Z-Power Ring'), '15 s+ + Z-Move', 'Faster (≤60 s)', 'Buffed 31 Dec: longer uptime, faster recharge, bonus attack damage (esp. matching type) and a 3-hit stunning Z-Move uncapped vs bosses/Eternatus (up to 10% HP each)'],
                [_icon_label('ptera.svg', 'Terastal'), '30 s', '75 s', 'Pick any type to boost matching moves (or Stellar for ×1.3 on all moves)'],
            ]),
            parts=[
                ('december-update', 'Choosing a power in Christmas Chase', '<p>Use the earlier rifts to fuse moves. The last rift into the North Pole Workshop offers Mega, Z-Move, Terastal or Dynamax/Gigantamax before the three-phase Santa Snorlax fight. You do not need to wait for the normal run clock here.</p>'),
                ('unlock', 'How to get a power in a run',
                 ol([
                     'Survive to minute [[et]] and enter the Top of the Tower arena to fight <strong>Eternamax Eternatus</strong> (see ' + a('arceus-judgment/#eternatus', 'all 4 Eternatus boss phases') + ').',
                     'Defeat Eternatus (falling against it grants no power; in co-op, teammates can revive each other and everyone picks their own power on a win).',
                     'Pick 1 of the 3 or 4 power cards offered: Mega Evolution (only if your partner has a Mega, Primal or Fusion form), Gigantamax (or Dynamax), Z-Power Ring and Terastal.',
                     'Watch the power bar under your HP: once it glows, press <strong>F</strong> (or tap the button on mobile) to trigger it.',
                 ]) + '<p>You keep one power per run; it cannot be swapped mid-run or carried into the next run. In ' + a('events/#december-update', 'Creator tournaments') + ' (updated <strong>25 December 2026</strong>), power and form choices have a <strong>5-second</strong> timer (down from 10): if you do not choose in time, the power is lost and your form stays as it is.</p>' + fig('run-hud')),
                ('compare', 'Which power to pick before Judgment of Arceus',
                 ul([
                     '<strong>Pick Mega Evolution / Primal / Fusion</strong> if your partner has one and matches your build category: 40 seconds of upgraded stats and weather abilities (such as Mega Charizard Y sun, Primal Kyogre rain or Primal Groudon sun) carries hard into minute 30. Partners with two Megas (Charizard X/Y, Mewtwo X/Y) choose one when picking the card.',
                     '<strong>Pick Terastal</strong> when your partner has no Mega and all your bonded moves share one type, or choose <strong>Stellar</strong> for a flat ×1.3 boost to every move without changing your defensive typing.',
                     '<strong>Pick Z-Power Ring</strong> (buffed 31 December 2026) for longer uptime, faster recharge, extra attack damage while active (especially for moves of its type), faster and stronger rolling Zs, and a three-strike stunning Z-Move that is no longer held back against bosses, legendaries and Eternatus (each strike takes up to 10% of their HP).',
                     '<strong>Pick Dynamax / Gigantamax</strong> when you need an emergency double-HP shield plus +40% damage during dangerous waves or early Arceus phases.',
                 ]) + '<p>Since 23 November 2026, having Terastal or Mega active no longer pulls off-type moves into your level-up or Move Deleter pool.</p>'),
                ('top-megas', f'Top {len(tier_data["megas"])} Mega &amp; Primal Evolutions (Live Client Multipliers)',
                 '<p>Live client stats (Dec 25) paired with Nov 22, 2026 community 35-Mega Arceus benchmarks: ranged special Megas (Mega Mewtwo X/Y, Mega Alakazam, Mega Gengar) consistently outscore melee Megas (Mega Metagross, Mega Gyarados, standard Mega Garchomp). See the full rankings in our ' + a('tier-list/#megas', 'PokéSurvivor Tier List (Megas)') + '.</p>'
                 + _megas_comparison_table(tier_data)),
                ('forms', 'The four types of Pokémon forms',
                 tbl(['Form category', 'Examples', 'How it works'], [
                     ['Regional forms (57)', 'Alolan Vulpix, Galarian Meowth, Hisuian Growlithe', 'Separate Pokémon pulled from the gacha with their own types and stats'],
                     ['Type &amp; stat changes', 'Deoxys, Rotom, Arceus, Shaymin, Hoopa, Oricorio', 'After the 3rd rift (minute 12), choose a form once for the rest of the run'],
                     ['Battle forms', 'Aegislash, Wishiwashi, Darmanitan, Mimikyu, Eiscue, Palafin', 'Switch automatically during combat based on battle conditions'],
                     ['Cosmetic forms', 'Unown letters, Vivillon patterns, Alcremie, female forms', 'Free in the Dressing Room; change appearance only'],
                 ]) + '<p>Plan your minute-20 power together with ' + a('arceus-judgment/', 'Judgment of Arceus survival rules') + ', ' + a('tier-list/', 'the PokéSurvivor tier list') + ' and ' + a('builds/', 'physical/special builds') + '.</p>'),
            ],
            sources=[],
            related=[('tier-list/', 'PokéSurvivor Tier List'), ('arceus-judgment/', 'Judgment of Arceus'), ('builds/', 'Builds: physical, special and bonds'), ('items/', 'Held items and orbs')],
            image='game/run-hud.webp',
        ),

        # 5. Shinies Odds & Farming
        dict(
            slug='shinies/',
            format='other',
            updated='January 2, 2027',
            title='PokéSurvivor Shinies: Odds (1/4096 & 1/100) and How to Get Them',
            desc='Every way to get Shiny Pokémon in PokéSurvivor: 1/4096 wild spawns, Rare Incense double odds, 1/100 gacha pulls, duplicate triple coins, December Advent boxes and gift codes.',
            h1='PokéSurvivor shinies: odds and fastest ways to get them',
            answer=(
                'Almost all 1,025 playable Pokémon in PokéSurvivor have shiny sprites. '
                'Gacha pulls have the highest baseline rate at 1 in 100 (1%), while wild spawns are 1 in 4,096 (doubled to 1 in 2,048 with Rare Incense). '
                'Defeating a wild shiny unlocks it permanently; duplicate gacha shinies pay triple PokéCoins.'
            ),
            lead='<h2>Every way to get shiny Pokémon</h2>' + tbl(['Source', 'Shiny rate', 'Key rule'], [
                ['Gacha pulls', '1 in 100 (1%)', 'Fastest steady method; duplicate shinies give 3× PokéCoins'],
                ['Wild spawns (default)', '1 in 4,096', 'Sparkles with an alert; defeat it before it leaves to unlock it'],
                ['Wild spawns + ' + _icon_label('rareincense.svg', 'Rare Incense'), '1 in 2,048 (2×)', 'In co-op, the host must carry Rare Incense for the group'],
                ['Advent calendar (15, 21 &amp; 24 Dec)', 'Guaranteed Ice-type shiny', 'Online account required; open each legendary box on its date'],
                ['Gift codes (Settings → Codes)', 'Event / random drops', 'Since 4 December 2026, codes can grant an unowned shiny'],
            ]),
            parts=[
                ('december-update', 'Ice shiny hunting through January 6', '<p>Frozen Christmas triples shiny odds for its pool of 56 Ice Pokémon. This bonus applies to that banner. In normal runs the holiday increases Ice encounters. Dark Crystal Gardevoir and Crystal Gothitelle also gained shiny skin variants.</p>'),
                ('farming', 'Fastest shiny farming setup',
                 ol([
                     '<strong>Stack tickets first:</strong> run Hard (×1.5) or Nightmare (×2) when you can clear rifts cleanly, beat every calendar boss (1 in 3 drops a ×10 ticket) and finish the weekly challenge.',
                     '<strong>Pull in ×10 batches:</strong> every 100 tickets gives 100 rolls at 1% shiny odds plus Epic guarantees and progress toward the 70-pull regional Legendary pity. See ' + a('gacha/', 'gacha ticket costs and pity') + '.',
                     '<strong>Carry Rare Incense + Radar Goggles:</strong> if you farm wild spawns in long runs, buy Rare Incense as your starting item (500 coins in the Kecleon Shop with Starting item unlocked) and pair it with Radar Goggles so wild shinies appear on your minimap.',
                     '<strong>Claim December &amp; code drops:</strong> check ' + a('codes/', 'PokéSurvivor gift codes') + ' and open the 15, 21 and 24 December Advent calendar legendary boxes.',
                 ]) + fig('gacha')),
                ('equip', 'How to play with a shiny Pokémon',
                 ul([
                     'Once you unlock a Pokémon’s shiny form (from the wild, gacha, Advent calendar or a gift code), select that Pokémon in your collection and toggle its shiny look before starting a run.',
                     'Wild shinies only join your collection if you defeat them; if you lose the run right after killing one, log in with an account so your progress is saved.',
                     'In co-op, Rare Incense checks whether the <strong>host</strong> is carrying it, so let the player holding Rare Incense host the room. See ' + a('multiplayer/', 'co-op room rules') + '.',
                     '<strong>In-game Pokédex “Shiny” + “Missing” filter (fixed 2 January 2027):</strong> enabling both the <strong>“Shiny”</strong> and <strong>“Missing”</strong> filters together in the Pokédex now correctly lists the Pokémon you are still missing as shiny (previously returned no results).',
                 ])),
            ],
            sources=[],
            related=[('gacha/', 'Tickets and gacha pulls'), ('codes/', 'Gift codes and Advent calendar'), ('items/', 'Held items (Rare Incense & Radar Goggles)')],
            image='game/gacha.webp',
        ),

        # 6. Run Events, Weather, Map Objects & Type Chart
        dict(
            slug='events/',
            format='other',
            updated='January 1, 2027',
            title='PokéSurvivor Events, Weather, Map Objects & Type Chart',
            desc='Every PokéSurvivor run event (every 4–5 minutes), Hungry Munchlax, Coin Thieves, Team Rocket Casino, all 5 weather multipliers, map objects and the softened type chart.',
            h1='PokéSurvivor run events, weather and type chart',
            answer=(
                'A run event triggers between minutes 4 and 5 and then every 4–5 minutes after the previous one ends, never repeating twice in a row. '
                'Weather rolls from minute 3 for 55–75 seconds, and PokéSurvivor uses a softened type chart: ×1.6 super effective, ×0.6 not very effective and ×0.3 for classic immunities (dual types cap at ×2.4).'
            ),
            lead='<h2>Run events at a glance</h2>' + tbl(['Run event', 'Timing &amp; goal', 'Reward'], [
                [_icon_label('flag.svg', 'Type horde'), '30 s · every enemy shares one type', 'Fast XP and kills if you carry a super-effective move'],
                [_icon_label('star.svg', 'Golden hour'), '30 s · enemies turn golden', 'Double experience and occasional PokéCoins'],
                ['Lost Pokémon', 'Touch and escort to the green mark within 2 min without hits', 'Heals 50% HP, +60 coins, +1 ticket, and 1 in 5 chance to join your collection'],
                [_icon_label('leftovers.svg', 'Hungry Munchlax'), 'Walk over bushes to bring 3 matching berries (2 bushes hide Combee)', 'A held item for every player plus an Exp. Candy'],
                [_icon_label('coin.svg', 'Coin thieves'), 'Up to 2 per run (first at 2–4 min); 15 s chase', 'Meowth drops 100 coins; 1 in 4 is Gholdengo with a ×10 ticket'],
                [_icon_label('dice.svg', 'Team Rocket Casino'), 'Solo only · 1 in 3 runs reaching Arceus (clock pauses; auto-exits after 3 min in Creator tournaments)', 'Slots jackpot unlocks the exclusive Team Rocket trail; keep winnings when leaving'],
            ]),
            parts=[
                ('december-update', 'Christmas Chase, Creator tournaments &amp; candy canes', '<p>Select Christmas Chase in the menu. Keep Santa Snorlax in sight but leave room to dodge his swipe and rolling gifts. Break his sack and follow him through each rift to fuse a move. Choose your power at the final rift. Your first win unlocks the Great Sleigh Frame and Sleigh Tracks. Endless continues with your remaining lives. Since <strong>16 December 2026</strong>, if a Chase run is cut off (logout, page reload or connection drop), any candy canes you earned are paid when you return to the menu, and Carbink shields or enemy heals no longer affect Santa Snorlax.</p><p><strong>Creator tournaments (added 18 December, updated 25 December 2026):</strong> open <strong>Communities</strong> in the main menu to see open tournaments and live creators (you must join a creator’s community first, and you can only join one tournament at a time; Tier 3 tournaments can also require a join code given out on the creator’s stream). In the waiting room you pick your Pokémon and see other entrants’ avatars and frames; when the creator starts, everyone enters the same map at once in a <strong>Normal, solo</strong> run (any active run you were already playing ends and is saved). Challenges track either <strong>survive the longest</strong> or <strong>deal the most damage</strong>. Other players appear as cosmetic ghosts with nicknames—and since <strong>19 December 2026</strong>, you also see each other inside <strong>rifts, against Eternatus and in Arceus’s Hall of Origin</strong> (their arenas sit in the same place for everyone in the tournament run). The bottom right tracks how many are still alive (the last survivor’s run ends automatically as the winner), and when you fall you stay in the match watching the survivors—pick who to watch with <strong>◀ ▶</strong> or from the player list, and open your summary whenever you like. To keep tournament runs moving, level-up cards and item prompts pick one at random after <strong>5 seconds</strong>; since <strong>25 December 2026</strong>, fusions, powers, evolutions, forms and the Move Deleter also get <strong>5 seconds</strong> (down from 10) and give nothing if you do not choose—the <strong>fusion</strong> and <strong>power</strong> are lost, the <strong>evolution</strong> and <strong>form</strong> stay as they are, and the <strong>Move Deleter</strong> changes nothing. Pausing is capped at <strong>30 seconds</strong>, and Team Rocket’s Casino lets you go automatically after <strong>3 minutes</strong> (keeping what you won). Creators can play their own tournament, and if they cancel it mid-run everyone exits with their run saved and paid out normally. Since <strong>31 December 2026</strong>, Creator tournaments end automatically once nobody is left playing, and once you finish your run you can sign up for another tournament even while the previous one is still running.</p><p>Choose a partner whose Mastery or Prestige you want to advance. The chase now credits that Pokémon for time survived and enemies defeated. To hear the usual soundtrack during Christmas, set Settings → Sound → Event music to No.</p><p>In regular runs, race Sneasel to the six presents instead of attacking it. Three recoveries earn an item and six add an Exp. Candy. Each present also gives a cane and XP. Ice Pokémon drop more canes, and reaching Arceus adds 60. Old Halloween candy converts one for one. The December 16 patch also fixed Delibird’s banner counting extra ground gifts beyond the 3 required and stopped longer events from starting right before Eternatus with no time to claim their reward.</p><p>Open Kecleon → Christmas. Each of nine featured skins costs 200 canes. A Santa-hat starter costs 50 canes or 30,000 PokéCoins. Spend coins on hats if you are saving for a featured skin.</p><p><strong>Twitch Streamer mode (added 15 December 2026):</strong> requires a PokéSurvivor online account and a Twitch Affiliate or Partner channel for Bits actions (the extension still shows on non-Affiliate channels without Bits buttons). Viewers can trigger 4 categories of effects (Mess with, Help, Chaos and Legendary warps) plus free viewer votes every 3 minutes; streamer runs are solo-only, keep normal progression saves, and feed a monthly streamer leaderboard.</p><p><strong>Seeing a full-screen video prompt?</strong> The December 10 menu update shows a trailer alert on your next visit after a release. The watch button opens YouTube. To play the event, choose Christmas Chase in the game menu.</p>'),
                ('weather', 'All 5 weather effects (minute 3+, 55–75 s)',
                 '<p>Weather affects both your attacks and enemy attacks. Carry <strong>Safety Goggles</strong> if you want to ignore weather penalties while keeping its boosts.</p>'
                 + tbl(['Weather', 'Boosts', 'Weakens', 'Extra effect'], [
                     ['Harsh sun', 'Fire ×1.5', 'Water ×0.5', '—'],
                     ['Rain', 'Water ×1.5 · Electric ×1.2', 'Fire ×0.5', '—'],
                     ['Sandstorm', 'Rock, Ground, Steel ×1.3', '—', 'Chips all other types'],
                     ['Snow', 'Ice ×1.5', '—', 'Chips and slows non-Ice Pokémon'],
                     ['Fog', 'Ghost, Fairy, Psychic ×1.3', '—', 'Reduces visibility'],
                 ]) + fig('levelup-weather')),
                ('map', 'Map objects you should always use',
                 tbl(['Map object', 'How it works'], [
                     ['Power altar', 'Touch for a 25 s buff: ×2 damage, +45% speed, ×4 magnet or −40% cooldown (Mirror Herb doubles duration to 50 s)'],
                     ['Spring', 'Stand on it to heal 14% HP/s until it dries up; refills while you stay nearby'],
                     ['Locked chest', 'Stand beside it for 3.5 s for coins, tickets, orbs, held items and 25% of a level of XP in every mode (15% if crushed by walking over it while Dynamaxed; updated 31 Dec 2026)'],
                     ['Legendary statues (31 Dec)', '17 map Plate statues guided by a directional arrow: awakening triggers a clearing shockwave and stone colosseum; beat the scaled legendary to keep its Plate for Arceus (' + a('rifts/#statues', 'full statue rules') + ')'],
                     ['Traps &amp; magnet cap', 'Poison, sticky or explosive traps trigger on enemies too—kite hordes across them. Wild enemies drop at most one Magnet every 90 s (bosses and chests unchanged), and standing still for 20 s spawns 3× enemies with −85% damage'],
                 ])),
                ('types', 'Softened type chart rules',
                 ul([
                     '<strong>Super effective:</strong> ×1.6 damage (both ways).',
                     '<strong>Not very effective:</strong> ×0.6 damage.',
                     '<strong>Classic immunities (e.g., Normal vs Ghost, Electric vs Ground):</strong> softened to ×0.3 so a single active move never deals 0 damage.',
                     '<strong>Dual types:</strong> multipliers stack up to a <strong>×2.4 cap</strong> (for example, double weakness caps at ×2.4 instead of ×2.56).',
                     '<strong>31 December 2026 type effect buffs:</strong> <strong>Poison</strong> now drains a share of max HP (capped on bosses and working on Arceus up to a cap); <strong>Steel</strong> grants a brief shield, <strong>Dragon</strong> hits bosses harder, <strong>Flying</strong> slows enemies, <strong>Bug</strong> spreads, <strong>Fire</strong> burns twice as much and <strong>Psychic</strong> confusion increases damage taken.',
                     '<strong>Judgment of Arceus exception:</strong> Arceus’s attacks ignore type matchups; see ' + a('arceus-judgment/', 'Arceus Judgment rules') + '.',
                 ])),
            ],
            sources=[],
            related=[('rifts/', 'Rifts and 18 type arenas'), ('items/', 'Held items (Safety Goggles & Mirror Herb)'), ('builds/', 'Builds and move choices')],
            image='game/levelup-weather.webp',
        ),

        # 7. Mastery, All 19 Upgrades & 149 Achievements
        dict(
            slug='mastery/',
            format='other',
            updated='January 2, 2027',
            title='PokéSurvivor Mastery, All 19 Upgrades & 149 Achievements',
            desc='Complete PokéSurvivor progression guide: Mastery point formula and 10k–100k rewards, all 19 permanent upgrades with exact PokéCoin costs, 149 achievements and Forum ranks.',
            h1='PokéSurvivor mastery, upgrades and achievements',
            answer=(
                'Every Pokémon has its own Mastery track and its own 19 permanent upgrades (costing [[uptotal]] PokéCoins total to max one partner). '
                'You earn 1 Mastery point per 6 Pokémon defeated plus 25 points per minute survived (capped at 40 minutes per run, ~1,600 points for a full run), unlocking rewards at 10,000, 25,000, 50,000 and 100,000 points.'
            ),
            lead='<h2>Mastery milestones and rewards</h2>' + tbl(['Mastery points', 'Reward', 'Approx. full runs'], [
                ['10,000', 'Mastery photo (special portrait no longer sold in the Kecleon Shop)', '~6 full runs'],
                ['25,000', '“… Master” profile title', '~16 full runs'],
                ['50,000', 'Mastery golden frame with type gems and partner medallion', '~32 full runs'],
                ['100,000', 'Master golden aura and sparkles visible to your co-op group', '~63 full runs'],
            ]) + '<p>Mastery points always credit the partner you picked at the start (even if it evolves mid-run). Weekly challenges and tampered runs do not grant Mastery points. Since <strong>28 December 2026</strong>, you can pick in the <strong>Wardrobe</strong> whether each Pokémon shows the default aura, <strong>prestige only</strong> or <strong>mastery only</strong> (and your co-op group sees your choice too).</p>',
            parts=[
                ('december-update', 'When should you Prestige?', '<p>Short on defeats? Take that Pokémon into Christmas Chase. Since December 12, defeats and time there count toward Mastery and Prestige just as in regular runs.</p><p><strong>December 13 Prestige rework:</strong> Prestige <strong>no longer costs PokéCoins</strong> and now grants <strong>+0.2% per level</strong> (was +0.1%, up to <strong>+20% at Prestige 100</strong>) across <em>every</em> stat: HP, attack, speed, cooldown, regeneration, defense, critical hit chance and damage, magnet, experience and coins (existing levels updated automatically). Instead of paying coins, each Prestige asks for 3 rotating challenges that scale up—some with that Pokémon (rift bosses, fainting at an exact minute, reaching a minute, bosses in one run, defeated Pokémon, shinies) and one with another random Pokémon you own; every 5 prestiges asks you to reach Arceus (three times with the random Pokémon at 100). Maxing a Pokémon’s upgrades also dropped to <strong>57,970 PokéCoins</strong> (Second item 1,500, Third item 3,000), making it much cheaper to rebuild after resetting upgrades to zero.</p><p><strong>December 28 Wardrobe aura selector:</strong> open the <strong>Wardrobe</strong> to choose which aura each Pokémon shows—the <strong>default</strong>, <strong>prestige only</strong> or <strong>mastery only</strong>. Previously the golden 100,000-point Mastery aura covered Prestige colours; now you can display whichever aura you prefer per Pokémon, and teammates in co-op see the same choice.</p><p><strong>January 2, 2027 — Prestige Skip:</strong> a new <strong>Prestige Skip</strong> completes any 1 of a prestige’s 3 challenges, whichever you choose (limit <strong>1 per prestige</strong>). You can earn Prestige Skips from ' + a('codes/', 'gift codes') + ' and when claiming missions—<strong>5%</strong> chance on <strong>daily missions</strong> and <strong>20%</strong> chance on <strong>weekly missions</strong>.</p>'),
                ('upgrades', 'All 19 permanent upgrades and exact costs',
                 '<p>Permanent upgrades are bought per Pokémon with PokéCoins and do not apply in the Weekly Challenge (where the partner is on loan). Maxing all 19 upgrades costs <strong>[[uptotal]] PokéCoins</strong> per Pokémon and raises overall power and durability by roughly ×1.3.</p>'
                 + _upgrades_full_table()
                 + '<p><strong>Best early buy order:</strong> Magnet → Vitality → Stride → Strength → Repertoire ([[up:Repertoire]]) → Starting move ([[up:Starting move]]) → Ban/Veto ([[up:Ban]]) → Second item ([[up:Second item]]).</p>'
                 + fig('upgrades')),
                ('achievements', 'All 149 achievements and community Forum rewards',
                 tbl(['Category', 'Count', 'What it tracks'], [
                     ['Legendaries', '100', 'Defeating and collecting legendary bosses across the 18 type arenas'],
                     ['Collection', '16', 'Pokédex milestones, regions and shinies'],
                     ['Survival', '13', 'Run time milestones, Eternatus clears and Arceus survival'],
                     ['Combat', '12', 'Damage, move evolutions and combat feats'],
                     ['Missions &amp; more', '5', 'Missions, Mastery and special milestones'],
                     ['Rifts', '3', 'Rift clears and bond milestones'],
                 ]) + '<p><strong>Rifts, community &amp; team roles (updated 19 December 2026):</strong> rifts lean toward arenas of types you have not beaten yet to make the <strong>“Rift traveler”</strong> achievement easier to complete. On profiles, rankings and the forum, artists and content creators (Tier 1–3) display their role next to their title, and since 19 December 2026 official team members also carry a role tag: <strong>Admin</strong>, <strong>Head Mod</strong>, <strong>Moderator</strong> or <strong>Tester</strong> (tag only).</p><p><strong>Community Forum ranks (added 20 November 2026):</strong> opening <strong>Forum</strong> in the main menu uses the same PokéSurvivor account. Participating in builds, suggestions and wiki posts earns Exploration Points; every Forum rank and medal awards in-game gacha tickets, and reaching <strong>Master</strong> rank unlocks the exclusive <strong>Xenomorph Deoxys</strong> skin (no longer sold in the Kecleon Shop).</p>'),
            ],
            sources=[],
            related=[('beginners-guide/', 'Beginner guide: your first run'), ('items/', 'Held items (Second & Third item)'), ('gacha/', 'Tickets and gacha pulls')],
            image='game/upgrades.webp',
        ),

        # 8. All 293 Abilities & Capsules Database (08 F4 database, 2026-12-23 /buquan)
        dict(
            slug='abilities/',
            format='database',
            updated='December 23, 2026',
            title='PokéSurvivor Abilities: All 293 Effects & Capsules',
            desc=f'Search all {ab_total} PokéSurvivor abilities ({ab_custom} unique effects and {ab_rest} type passives), hidden ability odds and Kecleon Shop Capsule costs.',
            h1=f'PokéSurvivor abilities: all {ab_total} effects and how to change them',
            answer=(
                f'PokéSurvivor includes {ab_total} abilities across its playable roster: {ab_custom} have unique in-run effects '
                f'(damage, speed, weather, defense, counterattack, loot and utility) and {ab_rest} give a +8% main-type damage passive. '
                'Each Pokémon rolls one fixed account ability (1 in 20 for a hidden ability); swap it at the Kecleon Shop with an Ability Capsule (1,500 PokéCoins) or Hidden Ability Capsule (5,000 PokéCoins).'
            ),
            lead=(
                f'<h2>Search all {ab_total} PokéSurvivor abilities</h2>'
                f'<p>Data: pokesurvivor.com abilities guide ({ab_total} abilities: {ab_custom} unique effects, {ab_rest} standard passives; checked 23 December 2026). Filter by name, effect, category or Pokémon below.</p>'
                + ab_table_html
            ),
            parts=[
                ('best', 'Top abilities to look for before upgrading a partner',
                 tbl(['Goal', 'High-impact abilities', 'Why they stand out'], [
                     ['Maximum damage', _icon_label('upgrades.svg', 'Huge Power · Pure Power · Adaptability · Beast Boost'), 'Direct damage multipliers or +25% STAB on all same-type moves; Beast Boost stacks up to +15% after 30 KOs'],
                     ['Survival &amp; Arceus', _icon_label('leftovers.svg', 'Multiscale · Regenerator · Natural Cure · Healer'), 'Cuts incoming hits at full HP or heals based on your current max HP (including in-run Vigor and Health Mochi gains since 16 Dec)'],
                     ['Weather &amp; burst', _icon_label('star.svg', 'Drought · Drizzle · Sand Stream · Snow Warning'), 'Triggers weather multipliers automatically without spending a level-up card slot; pair with ' + a('events/#weather', 'weather rules')],
                     ['Farming loot &amp; XP', _icon_label('coin.svg', 'Pickup · Honey Gather'), 'Adds extra drops and economy value over long farming runs'],
                 ]) + fig('upgrades')),
                ('change', 'How abilities are rolled and changed (Kecleon Shop)',
                 ul([
                     '<strong>Fixed per account:</strong> when you unlock a Pokémon, the game picks one of its regular abilities or its hidden ability (<strong>1 in 20</strong> chance). That roll stays fixed for your account across all devices and appears on the Pokémon’s card in your Collection.',
                     '<strong>Ability Capsule (1,500 PokéCoins):</strong> buy in the Kecleon Shop and use it on the Pokémon’s card to swap to another of its regular abilities.',
                     '<strong>Hidden Ability Capsule (5,000 PokéCoins):</strong> swaps to any of the Pokémon’s abilities, including its hidden ability. Some milestone ' + a('codes/', 'gift codes') + ' also award free capsules.',
                     '<strong>Standard passives (“The rest”):</strong> the ' + str(ab_rest) + ' abilities without a bespoke combat effect still add <strong>+8% damage</strong> to moves matching the Pokémon’s main type, and “Small helps” abilities combine +8% main-type damage with a secondary bonus.',
                 ]) + fig('levelup-buffs') + '<p>Check which Pokémon can carry each ability in the ' + a('pokedex/', 'full PokéSurvivor Pokédex') + ', then match it with ' + a('builds/', 'physical and special builds') + ' and ' + a('moves/', 'all 442 moves') + '.</p>'),
            ],
            sources=[],
            related=[('pokedex/', 'Full Pokédex (1,025 Pokémon)'), ('builds/', 'Builds: physical, special and bonds'), ('moves/', 'All 442 moves and evolutions'), ('items/', 'All 24 held items and orbs')],
            image='game/upgrades.webp',
        ),

        # 9. Full Pokédex (1,025 Pokémon + 57 Regional Forms + Live Client Stats + Abilities + 97 Legendaries) (08 F4 database)
        dict(
            slug='pokedex/',
            format='database',
            updated='January 2, 2027',
            title='PokéSurvivor Pokédex: All 1,025 Pokémon & 97 Legendaries',
            desc=f'Search all {dex_total} playable PokéSurvivor forms ({dex_base} Pokémon + {dex_reg} regional forms) with types, {dex_starters} starters, {dex_legs} legendaries, abilities and rift arenas.',
            h1=f'PokéSurvivor Pokédex: all {dex_base:,} Pokémon, {dex_reg} regional forms and {dex_legs} legendaries',
            answer=(
                f'Search all {dex_total:,} playable forms across 9 regions ({dex_base:,} base + {dex_reg} regional, {dex_starters} starters, {dex_legs} legendaries) with Dec 25 live client PA/SA multipliers, HP, Speed, BST, abilities and rift arenas.'
            ),
            lead=(
                f'<h2>Search all {dex_total:,} forms</h2>'
                f'<p class="tier-meta-note">Dec 25 client stats · checked 28 Dec 2026 · want S–C rankings? Open the '
                + a('tier-list/', 'PokéSurvivor Tier List') + '.</p>'
                + dex_table_html
            ),
            parts=[
                ('regions', 'All 9 regions and form counts',
                 '<p>Each region has its own banner and its own 70-pull Legendary pity counter in the ' + a('gacha/', 'gacha') + '. Regional forms (Alolan, Galarian, Hisuian and Paldean) are listed right after their base species and carry their own live types and multipliers.</p>'
                 + gen_summary_tbl + fig('gacha')),
                ('unlock', 'How to get more Pokémon and legendaries',
                 ol([
                     '<strong>Pick a starter (29 options):</strong> answer the opening questions or press Change on the partner screen to pick any of the ' + str(dex_starters) + ' starters (compare all 29 in our ' + a('tier-list/#starters', 'starter tier list') + ').',
                     '<strong>Focus one regional banner:</strong> spend ×10 tickets on the region containing the Pokémon or legendary you want until its 70-pull legendary pity triggers.',
                     '<strong>Clear rifts for ×10 tickets and eggs:</strong> beat the ' + str(dex_legs) + ' rift legendaries across the 18 type arenas (see ' + a('rifts/', 'rifts and 18 arenas') + ') to earn ×10 tickets and rift eggs.',
                     '<strong>Watch events &amp; codes:</strong> Lost Pokémon run events have a 1 in 5 chance to join your collection, defeating a wild shiny unlocks it permanently, and milestone ' + a('codes/', 'gift codes') + ' often grant random Pokémon or shinies.',
                 ]) + fig('menu') + '<p>In the live game’s Pokédex (fixed <strong>2 January 2027</strong>), combining the <strong>“Shiny”</strong> and <strong>“Missing”</strong> filters now shows the Pokémon you are still missing as shiny (see ' + a('shinies/', 'shiny odds and farming') + '). Once you unlock a partner, see where it ranks in the ' + a('tier-list/', 'PokéSurvivor Tier List') + ', check its passive in ' + a('abilities/', 'all 293 abilities') + ' and plan its active slots with ' + a('builds/', 'physical and special builds') + '.</p>'),
            ],
            sources=[],
            related=[('tier-list/', 'PokéSurvivor Tier List'), ('abilities/', 'All 293 abilities and capsules'), ('rifts/', 'Rifts and 97 legendaries'), ('builds/', 'Builds: physical, special and bonds')],
            image='game/gacha.webp',
        ),

        # 10. Chinese Gift Codes (zh-Hans + Traditional 兌換碼 coverage, 08 F1 codes)
        dict(
            slug='zh/codes/',
            format='codes',
            lang='zh-Hans',
            updated=codes_date_zh_compact,
            title='PokéSurvivor 兑换码 / 兌換碼（12月最新）',
            desc=f'2026年12月最新 PokéSurvivor 兑换码与兌換碼汇总（共 {len(active_codes)} 个近期码），含 Settings → Codes 兑换步骤、社区每周码与圣诞日历。',
            h1='PokéSurvivor 兑换码（兌換碼）与 12 月圣诞日历奖励',
            language=(
                '<p class="language-switch">其他语言：'
                '<a href="/poke-survivor/codes/" lang="en">English codes</a> · '
                '<a href="/poke-survivor/es/codes/" lang="es">Español: Códigos</a> · '
                '<a href="/poke-survivor/zh/beginners-guide/">中文入门攻略</a></p>'
            ),
            answer=(
                f'截至 {status_date_zh}，PokéSurvivor 共有 {len(active_codes)} 个近期公开兑换码（兌換碼），可领金币、普通与 ×10 抽卡券、招式学习器（TM）、特性胶囊与闪光宝可梦。'
                '在 pokesurvivor.com 登录云端账号后，点右上角 Settings（设置）→ Codes 即可兑换（每个码每账号限用一次）；也可在主菜单 Communities 加入最多 3 个创作者社区一键领取每周礼包码及旁边显示的创作者额外码。'
            ),
            lead=(
                f'<p class="ps-lead-heading"><strong>最新 PokéSurvivor 兑换码 / 兌換碼（共 {len(active_codes)} 个，{zh_lead_date}）</strong></p>'
                + _codes_table(active_codes, 'zh')
                + '<p>提示：部分里程碑码和活动码设有全服限量或限时窗口，请优先兑换最新码并保留连字符。官方直接发放的补偿或奖励会进入 <strong>Settings → Mailbox（邮箱）</strong>，无需输入兑换码。</p>'
            ),
            parts=[
                ('expired', f'早期与已过期兑换码（共 {len(older_codes) + len(expired_codes)} 个）',
                 '<p>若输入下方代码提示无效，通常是因为已过限时窗口或达到全服领取上限。</p>'
                 + _codes_table(older_codes + expired_codes, 'zh')),
                ('redeem', 'PokéSurvivor 兑换码怎么用（4 步兑换）',
                 ol([
                     f'打开原站 {GAME} 并登录线上账号（<strong>访客 / Guest 模式无法兑换礼包码</strong>）。',
                     '如需中文界面，可先在右上角齿轮 Settings → Graphics → Language 切换简体中文或繁體中文。',
                     '点右上角 <strong>Settings（设置）</strong> 齿轮图标，打开 <strong>Codes（兑换码 / 兌換碼）</strong> 标签页。',
                     '完整输入或粘贴含连字符的代码，点击 <strong>Redeem（兑换）</strong>，奖励会直接写入云端存档。',
                 ]) + fig('account') + fig('graphics-language')),
                ('where', '新兑换码来源与创作者社区每周码',
                 ul([
                     '<strong>创作者社区（Communities，12 月 18 日新增、12 月 28 日修复）：</strong>在主菜单点击 Communities，输入创作者代码或搜索名称即可加入最多 3 个社区（每周最多加入 10 次、退出免费，周一重置），在同一窗口内可一键领取该创作者的每周礼包码——继 12 月 25 日新增后，<strong>12 月 28 日</strong>已修复创作者<strong>额外礼包码</strong>未在游戏内 Communities 窗口显示的问题，现在会与每周码并排显示；每周游玩满 1 小时或参加锦标赛还会于周一邮箱发放金币与稀有礼盒。',
                     '<strong>周六礼包日（Code Saturdays）：</strong>西班牙时间每周六，官方 YouTube 每新增 100 订阅，就会在官方 Discord 和游戏内论坛各发 1 个兑换码，每个奖励 <strong>10,000 金币 + 20 张 ×10 抽卡券</strong>。',
                     '<strong>20,000 订阅派对可达鸭皮肤：</strong>12 月 15 日起进入主菜单自动发放，无需输入兑换码。',
                     '<strong>随机奖励转盘与 Prestige Skip（2027 年 1 月 2 日新增）：</strong>当兑换码或 <strong>Settings → Mailbox（邮箱）</strong>礼物包含随机奖励时，会弹出转盘旋转直到停在你的奖品上；兑换码现在也可能包含 <strong>Prestige Skip</strong>，可直接任选完成当前声望 3 个挑战中的 1 个（每次声望限用 1 个，另可在领取每日任务时 5% 概率、每周任务时 20% 概率掉落）。',
                     '<strong>兑换失败常见原因：</strong>超过全服领取上限（常见 350–500 份）、同一账号重复兑换、误留空格或以访客模式登录。',
                 ])),
                ('advent', '12 月圣诞倒数日历（12 月 1–24 日）与原站辨认',
                 '<p>12 月 1 日至 24 日期间，登录账号点击顶部栏 What’s new 旁的<strong>礼物图标</strong>即可打开每日信使鸟礼盒（12 月 15、21、24 日为传说礼盒，必得闪光冰系宝可梦与圣诞皮肤；除 12 月 1–2 日外须当日领取）。</p>'
                 '<p>注意：官方兑换码仅在 <strong>pokesurvivor.com</strong> 生效，<code>pokesurvivor.doofcraft.com</code> 等镜像站或第三方移植版不共享账号与兑换码。新手起步与操作请看 '
                 + a('zh/beginners-guide/', 'PokéSurvivor 中文入门攻略') + '，抽卡与保底见 ' + a('gacha/', '抽卡券与 70 抽保底（英文）') + '。</p>'),
            ],
            sources=[],
            related=[('zh/beginners-guide/', '中文入门攻略'), ('codes/', 'English gift codes'), ('gacha/', 'Tickets & gacha pulls')],
            image='game/account.webp',
        ),

        # 11. Spanish Gift Codes (08 F1 codes, official ES UI terms)
        dict(
            slug='es/codes/',
            format='codes',
            lang='es',
            updated=codes_date_es,
            title='Códigos de PokéSurvivor (Diciembre 2026) – Cómo Canjear',
            desc=f'Lista actualizada con {len(active_codes)} códigos de regalo de PokéSurvivor (diciembre 2026), pasos para canjear en Ajustes → Códigos, Comunidades y Calendario de Adviento.',
            h1='Códigos de PokéSurvivor: regalos activos y cómo canjearlos',
            language=(
                '<p class="language-switch">Otros idiomas: '
                '<a href="/poke-survivor/codes/" lang="en">English codes</a> · '
                '<a href="/poke-survivor/zh/codes/" lang="zh-Hans">中文兑换码 / 兌換碼</a> · '
                '<a href="/poke-survivor/es/mobile/">Jugar y descargar en móvil</a></p>'
            ),
            answer=(
                f'Hay {len(active_codes)} códigos públicos listados para PokéSurvivor (revisados el {status_date_es}) con PokéCoins, boletos de gacha, MT, Cápsulas de Habilidad y Pokémon variocolor. '
                'Canjéalos en pokesurvivor.com dentro de Ajustes → Códigos con cuenta iniciada (un uso por cuenta) o reclama el código semanal (y el código extra del creador mostrado junto a él) en un toque desde el botón Comunidades.'
            ),
            lead=(
                f'<p class="ps-lead-heading"><strong>Códigos activos de PokéSurvivor ({len(active_codes)} listados, {es_lead_date})</strong></p>'
                + _codes_table(active_codes, 'es')
                + '<p>Muchos códigos de hitos y eventos tienen límite global de canjes o fecha de cierre, así que conviene probar primero los más recientes. '
                  'Los regalos enviados directamente por el equipo llegan a <strong>Ajustes → Buzón</strong> sin necesidad de código.</p>'
            ),
            parts=[
                ('expired', f'Códigos anteriores y expirados ({len(older_codes) + len(expired_codes)})',
                 '<p>Si un código devuelve error, comprueba si ya figura en esta lista de códigos antiguos o expirados.</p>'
                 + _codes_table(older_codes + expired_codes, 'es')),
                ('redeem', 'Cómo canjear un código paso a paso',
                 ol([
                     f'Abre la web oficial {GAME} e inicia sesión con tu cuenta (en <strong>modo invitado</strong> no se pueden canjear códigos).',
                     'Pulsa el icono de engranaje <strong>Ajustes</strong> en la esquina superior derecha.',
                     'Abre la pestaña <strong>Códigos</strong>.',
                     'Escribe o pega el código respetando los guiones y pulsa <strong>Canjear</strong>.',
                 ]) + fig('account')),
                ('where', 'Dónde salen nuevos códigos (Comunidades y Sábados de Códigos)',
                 ul([
                     '<strong>Comunidades de creadores (18 dic, corregido 28 dic 2026):</strong> abre <strong>Comunidades</strong> en el menú principal para unirte hasta a 3 comunidades (máximo 10 uniones por semana; salir es gratis) y canjear con un toque el código semanal de cada creador—tras el arreglo del <strong>28 dic 2026</strong>, el <strong>código extra</strong> del creador ya aparece en la ventana «Comunidades» del juego junto al semanal—además de recibir monedas y cajas cada lunes en el Buzón.',
                     '<strong>Sábados de Códigos:</strong> cada sábado (hora de España), por cada 100 nuevos suscriptores en el canal de YouTube del creador se publica un código en Discord y otro en el foro del juego (<strong>10.000 PokéCoins y 20 boletos ×10</strong> cada uno).',
                     '<strong>Directos y vídeos:</strong> cuando el creador está en directo aparece un aviso bajo el botón rojo LIVE indicando el reparto de códigos en stream.',
                     '<strong>Ruleta de premios y Prestige Skip (añadido el 2 de enero de 2027):</strong> si un código o un regalo de <strong>Ajustes → Buzón</strong> incluye algo aleatorio, gira una ruleta hasta caer en tu premio. Además, los códigos pueden otorgar un <strong>Prestige Skip</strong>, que completa 1 de los 3 desafíos de un prestigio a tu elección (uno por prestigio; también se consigue al reclamar misiones: 5% en diarias y 20% en semanales).',
                     '<strong>Límites habituales:</strong> muchos códigos se agotan tras 350–500 usos globales y cada cuenta solo puede canjear un código una vez.',
                 ])),
                ('advent', 'Calendario de Adviento (1–24 dic) y webs no oficiales',
                 '<p>Del 1 al 24 de diciembre, abre cada día tu caja de Delibird desde el <strong>icono de regalo en la barra superior</strong> junto a Novedades (requiere cuenta; los días 15, 21 y 24 garantizan un variocolor tipo Hielo y una skin navideña).</p>'
                 '<p>Los códigos solo funcionan en el juego oficial <strong>pokesurvivor.com</strong>; direcciones como <code>pokesurvivor.doofcraft.com</code> u otros mirrors no comparten cuentas ni canjes. Si juegas desde el teléfono, revisa nuestra guía de '
                 + a('es/mobile/', 'PokéSurvivor en móvil (Android e iPhone)') + ' y cómo conseguir más boletos en ' + a('gacha/', 'la guía de gacha (inglés)') + '.</p>'),
            ],
            sources=[],
            related=[('es/mobile/', 'Español: jugar y descargar'), ('codes/', 'English gift codes'), ('gacha/', 'Tickets & gacha pulls')],
            image='game/account.webp',
        ),

        # 12. Tier List (08 F3 tier, 2026-12-28 /buquan)
        _tier_list_page(tier_data),
    ]
    for p in pages:
        p['answer'] = fill(p['answer'], r)
        p['lead'] = fill(p['lead'], r)
        p['parts'] = [(i, fill(t, r), fill(b, r)) for i, t, b in p['parts']]
        p['desc'] = fill(p['desc'], r)
    return pages
