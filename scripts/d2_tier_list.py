"""D2 Survivors / Diablo Survivors Tier List page generator (SOP v3.46, 08 F3).

Single source of truth: data/d2-survivors-tier-list.json (Patch 20261219.1,
server-verified Softcore & Hardcore ladder snapshot from api.d2survivors.lol/v1/lb).
Zero third-party dependencies (CI standard-library safe).
"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/d2-survivors/'
DATA_FILE = ROOT / 'data/d2-survivors-tier-list.json'
LADDER_URL = 'https://d2survivors.lol/leaderboards/'


def load_data():
    data = json.loads(DATA_FILE.read_text(encoding='utf-8'))
    classes = data.get('classes') or []
    mercs = data.get('mercenaries') or []
    if len(classes) != 8:
        raise ValueError(f'Expected 8 classes in {DATA_FILE}, got {len(classes)}')
    if len(mercs) != 5:
        raise ValueError(f'Expected 5 mercenaries in {DATA_FILE}, got {len(mercs)}')
    total_top1 = sum(int(m['top1_picks']) for m in mercs)
    expected_top1 = len(classes) * 2
    if total_top1 != expected_top1:
        raise ValueError(f'Mercenary #1 picks sum {total_top1} != {expected_top1}')
    return data


def _tier_grid_html(data):
    by_tier = {t['id']: [] for t in data['tiers']}
    for c in data['classes']:
        by_tier[c['tier']].append(c)
    rows = []
    for t in data['tiers']:
        tid = t['id']
        if not by_tier[tid]:
            continue
        chips = []
        for c in by_tier[tid]:
            chips.append(
                f'<a class="tier-chip" href="#class-{escape(c["id"])}">'
                f'<img src="{escape(c["icon"])}" width="128" height="128" alt="" loading="eager">'
                f'<span class="tier-chip-text"><strong>{escape(c["name"])}</strong>'
                f'<small>SC #{c["sc_top1"]} · HC #{c["hc_top1"]}</small></span></a>'
            )
        rows.append(
            f'<div class="tier-row tier-row-{tid.lower()}">'
            f'<div class="tier-badge tier-badge-{tid.lower()}" aria-label="{escape(t["label"])}">{escape(tid)}</div>'
            f'<div class="tier-chips">{"".join(chips)}</div>'
            f'</div>'
        )
    return (
        '<div class="tier-grid" role="region" aria-label="D2 Survivors class tier list">'
        + ''.join(rows)
        + '</div>'
    )


def faq_items(data):
    n_cls = len(data['classes'])
    s_names = ', '.join(c['name'] for c in data['classes'] if c['tier'] == 'S')
    pal = next(c for c in data['classes'] if c['id'] == 'paladin')
    war = next(c for c in data['classes'] if c['id'] == 'warlock')
    return [
        (
            'Is this tier list for D2 Survivors or Diablo Survivors?',
            f'Both names refer to framara’s Diablo II-inspired survivors game at d2survivors.lol (Patch {data["patch"]}). '
            f'Rankings cover all {n_cls} classes—including the 8th class Warlock—using server-verified Softcore and Hardcore Terror tier ladder data plus progression utility. '
            'The separate GitHub project non-npc/Diablo-Survivors uses different rules and classes.'
        ),
        (
            'Why does Paladin rank A Tier if it is recommended for beginners?',
            f'Paladin is the easiest class for Normal through Hell because every drafted aura stays active simultaneously, and its #1 Softcore clear reaches Tier {pal["sc_top1"]}. '
            f'However, its Softcore #20 floor drops to Tier {pal["sc_rank20"]} and Hardcore #1 sits at Tier {pal["hc_top1"]}, trailing S-Tier climbers ({s_names}) in overall consistency.'
        ),
        (
            'How do you unlock the Warlock in D2 Survivors?',
            f'Extract game files from a Diablo II: Resurrected installation that includes the Warlock (including the Steam edition) in the desktop app from d2survivors.lol. '
            f'Classic LoD 1.14 files keep the 7 original classes. Within days of Patch 20261216.2, Warlock reached Softcore Tier {war["sc_top1"]} on the verified ladder.'
        ),
    ]


def render(shell, figure):
    data = load_data()
    n_cls = len(data['classes'])
    n_mercs = len(data['mercenaries'])
    ls = data['ladder_summary']
    patch = data['patch']
    updated = data['updated']
    sc_top = max(data['classes'], key=lambda c: c['sc_top1'])
    hc_top = max(data['classes'], key=lambda c: c['hc_top1'])
    s_names = ', '.join(c['name'] for c in data['classes'] if c['tier'] == 'S')

    title = f'D2 Survivors Tier List (Patch {patch}): Best Classes'
    desc = (
        f'D2 Survivors (Diablo Survivors) tier list for Patch {patch}: all {n_cls} classes (incl. Warlock) '
        f'and {n_mercs} mercenaries ranked by Softcore and Hardcore ladder clears.'
    )

    sections_nav = [
        ('by-goal', 'Best by goal'),
        ('ladder-table', f'All {n_cls} classes ladder data'),
        ('class-breakdowns', f'All {n_cls} class breakdowns'),
        ('mercenaries', f'Mercenary tier list ({n_mercs})'),
        ('patch-shifts', 'Recent patch shifts'),
        ('faq', 'FAQ'),
    ]
    toc = '<aside class="toc"><strong>On this page</strong>' + ''.join(
        f'<a href="#{sid}">{escape(label)}</a>' for sid, label in sections_nav
    ) + '</aside>'

    # 08 F3: Patch + ranking basis directly under H1; keep header compact so .tier-grid lands above the mobile fold (<844px) and before first H2
    nec = next(c for c in data['classes'] if c['id'] == 'necromancer')
    head = (
        f'<header class="article-head" id="guide">'
        f'<span class="tag">Tier list · Patch {escape(patch)}</span>'
        f'<h1>D2 Survivors Tier List: All {n_cls} Classes</h1>'
        f'<p class="meta">Megabonk.org · Updated {escape(updated)} · Patch {escape(patch)} · '
        f'Ladder &amp; Community Rankings</p>'
        f'<div class="answer"><p><strong>S-Tier ({escape(s_names)}):</strong> '
        f'In D2 Survivors (<em>Diablo Survivors</em>), pick <strong>{escape(sc_top["name"])}</strong> (SC #{sc_top["sc_top1"]}) or <strong>Necromancer</strong> (SC #{nec["sc_top1"]}) for Softcore, '
        f'<strong>{escape(hc_top["name"])}</strong> (HC #{hc_top["hc_top1"]}) for Hardcore, and <strong>Paladin</strong> to start.</p></div>'
        '</header>'
        f'<section class="tier-board" aria-label="Class tier rankings">'
        + _tier_grid_html(data)
        + '</section>'
    )

    # H2 #1: By goal table + first real in-game screenshot
    goal_rows = ''.join(
        f'<tr><td><strong>{escape(g["goal"])}</strong></td>'
        f'<td>{escape(g["picks"])}</td>'
        f'<td>{escape(g["why"])}</td>'
        f'<td>{escape(g["tradeoff"])}</td></tr>'
        for g in data['goals']
    )
    sec_goal = (
        '<section id="by-goal"><h2>Best classes by goal</h2>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Goal</th><th>Best picks</th><th>Why it wins</th><th>Trade-off</th></tr></thead>'
        f'<tbody>{goal_rows}</tbody></table></div>'
        + figure(
            'druid-select',
            'D2 Survivors hero campfire selection screen displaying the seven classic Diablo II classes',
            '',
            1,
        )
        + '</section>'
    )

    # H2 #2: Full 8-class server-verified ladder snapshot table (only 1 external action link on the entire page)
    sc_sorted = sorted(data['classes'], key=lambda c: c['sc_top1'], reverse=True)
    ladder_rows = ''.join(
        f'<tr><td><a href="#class-{escape(c["id"])}"><strong>{escape(c["name"])}</strong></a></td>'
        f'<td><span class="tier-pill tier-pill-{c["tier"].lower()}">{escape(c["tier"])}</span></td>'
        f'<td>{c["sc_top1"]}</td>'
        f'<td>{c["sc_top5_med"]}</td>'
        f'<td>{c["sc_rank20"]}</td>'
        f'<td>{c["hc_top1"]}</td>'
        f'<td>{c["hc_top5_med"]}</td>'
        f'<td>{c["hc_rank20"]}{"*" if c["hc_entries"] < 20 else ""}</td>'
        f'<td>{escape(c["unlock"])}</td></tr>'
        for c in sc_sorted
    )
    hc_note = (
        '<p class="meta">*Classes with fewer than 20 verified Hardcore entries show their lowest verified entry in the HC #20 column.</p>'
        if any(c.get('hc_entries', 20) < 20 for c in data['classes'])
        else '<p class="meta">Note (Patch 20261224.1): Online play and live leaderboards close December 31, 2026; copy online heroes offline via PLAY ONLINE through January 31, 2027.</p>'
    )
    sec_ladder = (
        f'<section id="ladder-table"><h2>All {n_cls} classes: server-verified Terror tier ladder data</h2>'
        f'<p>Rankings combine {ls["sc_tier1_runs"]:,} Softcore Tier-1 runs ({ls["sc_tier1_players"]:,} players) and {ls["hc_tier1_runs"]:,} Hardcore Tier-1 runs ({ls["hc_tier1_players"]:,} players) '
        f'from server-replayed clears captured on {escape(updated)} ({escape(data["ladder_computed"])}) for Patch {escape(patch)}. '
        f'Softcore reaches Tier {ls["sc_highest_tier"]} and Hardcore reaches Tier {ls["hc_highest_tier"]}; check live standings on the '
        f'<a href="{LADDER_URL}" target="_blank" rel="noopener noreferrer">D2 Survivors official leaderboard ↗</a>.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Class</th><th>Tier</th><th>SC #1</th><th>SC Top-5 Med</th><th>SC #20</th><th>HC #1</th><th>HC Top-5 Med</th><th>HC #20</th><th>Files needed</th></tr></thead>'
        f'<tbody>{ladder_rows}</tbody></table></div>'
        + hc_note
        + '</section>'
    )

    # H2 #3: All 8 class breakdowns grouped by S / A / B + second real in-game screenshot
    breakdown_blocks = []
    for t in data['tiers']:
        tid = t['id']
        members = [x for x in data['classes'] if x['tier'] == tid]
        if not members:
            continue
        cards = []
        for c in members:
            detail_href = f'{P}warlock/' if c['id'] == 'warlock' else f'{P}builds/#{escape(c["id"])}'
            detail_lbl = f'Complete {escape(c["name"])} guide (30 skills, evolutions & gear) →' if c['id'] == 'warlock' else f'Full {escape(c["name"])} skill routes &amp; stat table →'
            cards.append(
                f'<div class="class-card" id="class-{escape(c["id"])}">'
                f'<div class="class-card-head">'
                f'<span class="tier-pill tier-pill-{tid.lower()}">{escape(tid)}</span>'
                f'<h3>{escape(c["name"])} <small>— {escape(c["role"])}</small></h3>'
                f'</div>'
                f'<p>{escape(c["verdict"])}</p>'
                f'<ul>'
                f'<li><strong>Verified ladder highs:</strong> Softcore #1 Tier {c["sc_top1"]} (Top-5 median {c["sc_top5_med"]}, #20 at {c["sc_rank20"]}) · '
                f'Hardcore #1 Tier {c["hc_top1"]} (Top-5 median {c["hc_top5_med"]}).</li>'
                f'<li><strong>Top SC #1 skill core:</strong> {escape(c["sc_top_build"])}.</li>'
                f'<li><strong>#1 Mercenary picks:</strong> Softcore — {escape(c["sc_top_merc"])}; Hardcore — {escape(c["hc_top_merc"])}.</li>'
                f'<li><strong>Watch out for:</strong> {escape(c["caution"])}</li>'
                f'</ul>'
                f'<p><a href="{detail_href}">{detail_lbl}</a></p>'
                f'</div>'
            )
        breakdown_blocks.append(
            f'<h3 class="tier-group-title">{escape(t["label"])} — {escape(t["summary"])}</h3>'
            + ''.join(cards)
        )
    sec_breakdowns = (
        f'<section id="class-breakdowns"><h2>All {n_cls} class breakdowns</h2>'
        + ''.join(breakdown_blocks)
        + figure(
            'run',
            'D2 Survivors active combat run showing monster horde density and automatic skill casts',
            '',
            1,
        )
        + '</section>'
    )

    # H2 #4: Mercenary tier list (all 5 hirelings)
    merc_rows = ''.join(
        f'<tr><td><strong>{escape(m["name"])}</strong></td>'
        f'<td><span class="tier-pill tier-pill-{m["tier"].lower()}">{escape(m["tier"])}</span></td>'
        f'<td>{m["top1_picks"]} / {m["top1_total"]}</td>'
        f'<td>{escape(m["best_for"])}</td>'
        f'<td>{escape(m["why"])}</td></tr>'
        for m in data['mercenaries']
    )
    sec_mercs = (
        f'<section id="mercenaries"><h2>Mercenary tier list (all {n_mercs} hirelings)</h2>'
        f'<p>Across all 16 class #1 runs (8 Softcore + 8 Hardcore), players split across four of the {n_mercs} mercenaries depending on whether they need Might, Inner Sight, Heart of Wolverine, or Static Field. '
        f'See full gear slots, Lv-90 stats, and revive costs in <a href="{P}builds/#mercenaries">All 5 Mercenaries &amp; Frost Grump</a>.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Mercenary</th><th>Tier</th><th>#1 Ladder share</th><th>Best paired with</th><th>Why it ranks here</th></tr></thead>'
        f'<tbody>{merc_rows}</tbody></table></div></section>'
    )

    # H2 #5: Patch changes
    patch_items = ''.join(
        f'<li><strong>Patch {escape(pc["patch"])}:</strong> {escape(pc["summary"])}</li>'
        for pc in data['patch_changes']
    )
    sec_patches = (
        '<section id="patch-shifts"><h2>Recent patch shifts affecting rankings</h2>'
        f'<ul>{patch_items}</ul>'
        f'<p>Ready to optimize your picked hero? Check the <a href="{P}warlock/">Warlock class guide</a>, '
        f'<a href="{P}the-siege/">The Siege &amp; Terror Tiers endgame guide</a>, '
        f'<a href="{P}runewords/">94+5 Runewords &amp; Sunder Charms</a>, '
        f'<a href="{P}forge/">Charsi’s Forge</a>, and <a href="{P}ko/builds/" lang="ko">한국어 티어표·빌드 가이드</a>.</p>'
        '</section>'
    )

    # H2 #6: Visible FAQ (same source as FAQPage JSON-LD in data/game-seo.json)
    fq_html = ''.join(
        f'<details class="d2-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faq_items(data)
    )
    sec_faq = f'<section id="faq"><h2>FAQ</h2><div class="d2-faq">{fq_html}</div></section>'

    body = (
        head
        + f'<div class="article-layout">{toc}<article class="prose">'
        + sec_goal
        + sec_ladder
        + sec_breakdowns
        + sec_mercs
        + sec_patches
        + sec_faq
        + '</article></div>'
    )
    return shell(
        P + 'tier-list/',
        title,
        desc,
        body,
        fmt='tier',
    ).replace(
        'https://megabonk.org/assets/d2-survivors/original-menu-1280.webp',
        'https://megabonk.org/assets/d2-survivors/druid-select-1280.webp',
    )
