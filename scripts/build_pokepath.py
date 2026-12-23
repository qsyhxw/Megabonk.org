"""Build the source-reviewed PokéPath game section (SOP v3.26–v3.82：主题 pp-theme、首页按 F9、清单驱动导航/页脚、F4 同类游戏筛选数据库).

正文来自 pokepath_pages.py、data/pokepath-guides.json 与 data/pokepath-similar.json；
外壳只输出空的 nav/footer 占位，由最后一步 register_page.py 按 data/pokepath-pages.json 填充（02 §2.6、§5.2）。
仅使用 Python 标准库，确保纯净 CI 与只读沙盒零第三方依赖。
"""
import copy
import hashlib
import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

from pokepath_pages import PAGES
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = '/pokepath/'
A = '/assets/pokepath/'
MEDIA = {
    'route-1-1': ('/assets/pokepath/route-1-1.png', 480, 416, 'Route 1-1 terrain and enemy path', ''),
    'route-3-3': ('/assets/pokepath/route-3-3.png', 480, 416, 'Route 3-3 terrain and enemy path', ''),
    'route-5-1': ('/assets/pokepath/route-5-1.png', 480, 416, 'Route 5-1 terrain and enemy path', ''),
    'start': ('/assets/pokepath/start-800.webp', 1280, 720,
              'PokéPath TD profile creation with Charmander selected over Route 1-1',
              'Original 1.7.2 client, captured 9 November 2026 at profile creation.'),
    'route-1-3': ('/assets/pokepath/route-1-3-480.webp', 480, 416,
                  'PokéPath TD Route 1-3 graveyard path with water along the bottom',
                  'Original Route 1-3 terrain from the project wiki, checked 9 November 2026. Unit placements are not shown.'),
    'pumpkaboo': ('/assets/pokepath/pumpkaboo-original.png', 128, 128,
                  'Pumpkaboo artwork from the original PokéPath TD unlock guide',
                  'Pumpkaboo reward artwork from the original unlock guide, labelled 1.7.0. Checked 9 November 2026.'),
    'excadrill': ('/assets/pokepath/excadrill-original.png', 475, 475,
                  'Excadrill, the armor-focused pick in the PokéPath TD role shortlist',
                  'Excadrill artwork from the original PokéPath Pokédex, checked 9 November 2026.'),
    'card-similar': ('/assets/pokepath/card-similar-480.webp', 480, 270,
                     'Collage of four live Pokémon fan games like PokéPath TD',
                     ''),
}
PAGES.extend(json.loads((ROOT / 'data/pokepath-guides.json').read_text(encoding='utf8')))
HOME_PAGE = PAGES[0]


def asset_hash(rel_path):
    """LF-normalized 8-char SHA-256 hash for static text assets; raises FileNotFoundError if missing."""
    p = ROOT / rel_path
    if not p.is_file():
        raise FileNotFoundError(f'Missing static asset: {p}')
    raw = p.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def load_similar():
    return json.loads((ROOT / 'data/pokepath-similar.json').read_text(encoding='utf8'))


def similar_counts(sim):
    active = sim['active_games']
    caution = sim['caution_games']
    n_all = len(active)
    n_caution = len(caution)
    n_td = sum(1 for g in active if g.get('category') == 'tower-defense')
    n_guides = sum(1 for g in active if g.get('guide_href'))
    return n_all, n_caution, n_td, n_guides


def sync_manifest_counts(m, sim):
    """Derive dynamic counts in manifest cards/updates/groups/faq/pages from pokepath-similar.json."""
    n_all, n_caution, _n_td, n_guides = similar_counts(sim)
    for card in m.get('cards', []):
        if card.get('href') == 'games-like-pokepath/':
            card['blurb'] = (
                f'Filter {n_all} live Pokémon fan games across TD, roguelite, idle and survivors—plus {n_caution} warnings.'
            )
    for upd in m.get('updates', []):
        if upd.get('slug') == 'games-like-pokepath':
            upd['text'] = (
                f'Added a filterable directory of {n_all} live Pokémon fan games like PokéPath TD '
                f'(PokéDefense, PokeTD, PokéPlunder, PokéRogue and {n_guides} Megabonk hubs) '
                f'plus {n_caution} suspended/lookalike warnings.'
            )
    for grp in m.get('groups', []):
        for item in grp.get('items', []):
            if item[0] == 'games-like-pokepath/':
                item[2] = f'{n_all} live alternatives & {n_caution} warnings'
    for q in m.get('faq', []):
        if q.get('href') == 'games-like-pokepath/':
            q['a'] = (
                f'PokéDefense and PokeTD are the closest live browser tower defense games, Khydra\'s own PokéPlunder and '
                f'PokéRogue cover turn-based roguelites, and PokéClicker or Pokémon Survivors fit AFK and mobile play. '
                f'Our filterable directory compares {n_all} live titles and flags {n_caution} suspended or lookalike games.'
            )
    for p in m.get('pages', []):
        if p.get('slug') == 'games-like-pokepath':
            p['title'] = f'{n_all} Pokémon Fan Games Like PokéPath TD (2026 Live List)'
    return m


def manifest(sim=None):
    m = json.loads((ROOT / 'data/pokepath-pages.json').read_text(encoding='utf8'))
    if sim is not None:
        sync_manifest_counts(m, sim)
    m['by'] = {p['slug']: p for p in m['pages']}
    return m


def figure(name):
    source, width, height, alt, caption = MEDIA[name]
    variants = ''
    if name == 'start':
        variants = ' srcset="/assets/pokepath/start-480.webp 480w, /assets/pokepath/start-800.webp 800w, /assets/pokepath/start-1280.webp 1280w" sizes="(max-width:800px) calc(100vw - 40px),800px"'
    note = f'<figcaption>{caption}</figcaption>' if caption else ''
    return (f'<figure class="task-image {name}"><a href="{source}"><img src="{source}"{variants} width="{width}" height="{height}" '
            f'alt="{alt}" loading="lazy"></a>{note}</figure>')


def section_html(page):
    return {key: (title, body) for key, title, body in page['sections']}


def homepage(sim=None):
    from hub_components import Hub
    m = manifest(sim)
    h = Hub(m, BASE, 'pp', '/assets/pokepath', thumb_dir='')
    sec = section_html(HOME_PAGE)
    pv = m['preview']
    bg = ''
    hero = h.hero(
        kicker='Independent player guides · Route tower defense', title='PokéPath TD ', sub='game &amp; player guides',
        deck='Choose a starter, place your Pokémon along a route and fix the wave that keeps beating you: team roles, save transfer, Route 1-3 and reward codes.',
        status=['Browser · Free', 'Play page 1.8.2', 'Updated 23 Dec 2026', 'Unofficial fan guide'],
        actions=[('Pick a guide ↓', '#guides', False), ('Open the game', '#play', True)], bg_attr=bg)
    cards = h.cards(heading='Pick the job you have right now', bg_attr=bg).replace(
        '<section class="pp-tasks" id="guides"', '<section class="pp-tasks" id="guides" data-hub-entries', 1
    )
    cheat = h.cheat(pv['title'], pv['intro'], pv['rows'], bg_attr=bg)
    play_title, play_body = sec['play']
    start_title, start_body = sec['start']
    version_title, version_body = sec['version']
    play = (f'<section class="pp-band pp-start" id="play"><div class="pp-start-grid"><div><h2>{play_title}</h2>{play_body}</div>'
            f'<div>{figure(HOME_PAGE["image"])}</div></div></section>')
    start = f'<section class="pp-band" id="start"><h2>{start_title}</h2>{start_body}</section>'
    version = f'<section class="pp-band" id="version"><h2>{version_title}</h2>{version_body}</section>'
    body = hero + cards + cheat + play + start + h.updates(bg_attr=bg) + h.groups(bg_attr=bg) + version + h.faq(bg_attr=bg)
    return f'<main class="wrap" id="main">{body}</main>', h.faq_questions()


def shell(route, page, body_cls, extra_css, main, og_type='article', extra_js='', data_format=''):
    title = escape(page['title'], quote=True)
    description = escape(page['description'], quote=True)
    source = MEDIA[page.get('image', 'start')][0]
    theme_v = asset_hash('assets/pokepath/theme.css')
    fmt_attr = f' data-format="{escape(data_format, quote=True)}"' if data_format else ''
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{description}">
<link rel="canonical" href="https://megabonk.org{route}">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{title}">
<meta property="og:description" content="{description}"><meta property="og:url" content="https://megabonk.org{route}">
<meta property="og:image" content="https://megabonk.org{source}">
<link rel="icon" href="/favicon.ico">
<link rel="preload" href="/assets/fonts/pixelify-sans-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/guide-article-layout.css">
<link rel="stylesheet" href="{A}theme.css?v={theme_v}">{extra_css}{extra_js}
</head><body class="guide-layout pp-theme {body_cls}"{fmt_attr}>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="{BASE}" aria-label="PokéPath TD guide home"><span>Poké<b>Path</b> TD<small>Guides &amp; route help</small></span></a>
<nav class="desktop-nav" aria-label="PokéPath navigation"></nav>
<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="PokéPath mobile navigation"></nav></details></div></header>
{main}
<footer class="footer"></footer>
</body></html>'''


def ads(html):
    """普通内容页继承站点既有 NitroPay Site 2373 加载器与广告位脚本；信任页不放。"""
    tag = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
    return html.replace('</head>', tag + '</head>', 1)


def format_byline(updated):
    if updated == '2026-12-23':
        return 'Megabonk.org editors · Build 1.8.2 · Updated 23 December 2026'
    if updated == '2026-12-14':
        return 'Megabonk.org editors · Build 1.8.2 · Updated 14 December 2026'
    if updated == '2026-12-10':
        return 'Megabonk.org editors · Build 1.8.1 · Updated 10 December 2026'
    if updated == '2026-12-08':
        return 'Megabonk.org editors · Build 1.8.0 · Updated 8 December 2026'
    return 'Megabonk.org editors · Build 1.7.3 · Updated 25 November 2026'


def task_main(page, m):
    sections = []
    for position, (identifier, heading, body) in enumerate(page['sections']):
        media = figure(page['image']) if position == 0 else ''
        sections.append(f'<section id="{identifier}"><h2>{heading}</h2>{body}{media}</section>')
    toc = ''.join(f'<a href="#{identifier}">{heading}</a>' for identifier, heading, _ in page['sections'])
    byline = format_byline(m['by'].get(page['slug'], {}).get('updated', '2026-11-25'))
    return (f'<main class="wrap" id="main"><header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Route tower defense</p>'
            f'<h1>{page["heading"]}</h1><div class="answer"><p>{page["answer"]}</p></div>'
            f'<p class="byline">{byline}</p></header>'
            f'<div class="article-layout"><nav class="toc" aria-label="On this page">{toc}</nav><article class="prose">{"".join(sections)}'
            f'<p><a href="#guide">Back to top ↑</a></p></article></div></main>')


def render_similar_page(sim, tools_v):
    """Build F4 database page /pokepath/games-like-pokepath/ strictly derived from data/pokepath-similar.json."""
    active = sim['active_games']
    caution = sim['caution_games']
    picks = sim['quick_picks']
    cats = sim['categories']
    ref = sim['pokepath_ref']
    n_all, n_caution, n_td, n_guides = similar_counts(sim)
    by_slug = {g['slug']: g for g in active}

    tabs_html = []
    for idx, cat in enumerate(cats):
        key = cat['key']
        cnt = n_all if key == 'all' else sum(1 for g in active if key in g.get('tags', []))
        active_cls = ' is-active' if idx == 0 else ''
        pressed = 'true' if idx == 0 else 'false'
        tabs_html.append(
            f'<button type="button" class="pp-mode-tab{active_cls}" data-sim-mode="{escape(key, quote=True)}" '
            f'aria-pressed="{pressed}">{escape(cat["label"])} ({cnt})</button>'
        )

    rows_html = []
    for g in active:
        slug = g['slug']
        tags_csv = ','.join(g.get('tags', []))
        plats_csv = ','.join(g.get('platforms', []))
        has_guide = '1' if g.get('guide_href') else '0'
        status = g.get('status', 'Live')
        tag_cls = 'pp-tag-revival' if status.lower() == 'revival' else 'pp-tag-live'
        guide_link = (
            f'<a class="pp-sim-guide-link" href="{escape(g["guide_href"], quote=True)}">Open Megabonk guide →</a>'
            if g.get('guide_href') else ''
        )
        rows_html.append(
            f'<tr id="game-{escape(slug, quote=True)}" data-slug="{escape(slug, quote=True)}" '
            f'data-order="{int(g["rank_order"])}" data-category="{escape(g["category"], quote=True)}" '
            f'data-tags="{escape(tags_csv, quote=True)}" data-platforms="{escape(plats_csv, quote=True)}" '
            f'data-has-guide="{has_guide}" data-name="{escape(g["name"], quote=True)}">'
            f'<td><div class="pp-sim-cell">'
            f'<img class="pp-sim-icon" src="{escape(g["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(g["name"])} <span class="pp-tag {tag_cls}">{escape(status)}</span></span>'
            f'<span class="pp-sim-meta">{escape(g["creator"])} · {escape(g["host_label"])}</span>'
            f'{guide_link}</div></div></td>'
            f'<td><strong>{escape(g["genre_label"])}</strong><span class="pp-sim-meta">{escape(g["version_status"])}</span></td>'
            f'<td>{escape(g["platform_label"])}<span class="pp-sim-meta">{escape(g["price"])}</span></td>'
            f'<td><strong>{escape(g["best_for"])}</strong><span class="pp-sim-meta">{escape(g["vs_pokepath"])}</span></td>'
            f'</tr>'
        )

    pick_cards = []
    for pk in picks:
        g = by_slug.get(pk['slug'])
        if not g:
            continue
        pick_cards.append(
            f'<article class="pp-pick-card">'
            f'<div class="pp-pick-head">'
            f'<img class="pp-sim-icon" src="{escape(g["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-pick-need">{escape(pk["need"])}</span>'
            f'<a class="pp-pick-title" href="#game-{escape(g["slug"], quote=True)}">{escape(g["name"])}</a></div></div>'
            f'<p>{escape(pk["reason"])}</p></article>'
        )

    caution_rows = []
    for c in caution:
        rep_slug = c.get('try_instead_slug')
        rep_html = (
            f'<a href="#game-{escape(rep_slug, quote=True)}">{escape(c["try_instead_name"])}</a>'
            if rep_slug in by_slug else escape(c['try_instead_name'])
        )
        caution_rows.append(
            f'<tr><td><strong>{escape(c["name"])}</strong><span class="pp-sim-meta">{escape(c["creator"])}</span></td>'
            f'<td><span class="pp-tag pp-tag-warn">{escape(c["status_badge"])}</span></td>'
            f'<td>{escape(c["detail"])}</td>'
            f'<td>{rep_html}</td></tr>'
        )

    faq_pairs = []
    faq_items_html = []
    fmt_vars = {'n_all': n_all, 'n_caution': n_caution, 'n_td': n_td, 'n_guides': n_guides}
    for item in sim['faqs']:
        q_text = item['q'].format(**fmt_vars)
        a_text = item['a'].format(**fmt_vars)
        faq_pairs.append((q_text, a_text))
        faq_items_html.append(
            f'<details><summary>{escape(q_text)}</summary><p>{escape(a_text)}</p></details>'
        )

    title = f'{n_all} Pokémon Fan Games Like PokéPath TD (2026 Live List)'
    desc = (
        f'Filter {n_all} live Pokémon fan games like PokéPath TD across tower defense, roguelite, idle, '
        f'and survivors—plus {n_caution} suspended or lookalike titles to skip.'
    )
    answer_html = (
        f'Pick <strong>PokéDefense</strong> or <strong>PokeTD</strong> for live browser Pokémon tower defense, '
        f'<strong>PokéPlunder</strong> for another game by Khydra, <strong>PokéRogue</strong> for deep turn-based runs, '
        f'or <strong>PokéClicker</strong> / <strong>Pokémon Survivors</strong> for AFK and mobile play. '
        f'Filter all <strong>{n_all} live fan games</strong> below and skip <strong>{n_caution} suspended or lookalike titles</strong>.'
    )
    byline = f'Megabonk.org editors · PokéPath TD {escape(ref["version"])} · Updated {escape(sim["updated_display"])}'

    toc_html = (
        '<nav class="toc" aria-label="On this page">'
        '<strong>On this page</strong>'
        f'<a href="#active-database">All {n_all} Live Games</a>'
        '<a href="#quick-picks">Quick Picks</a>'
        f'<a href="#caution-tracker">{n_caution} Warnings &amp; Lookalikes</a>'
        '<a href="#pokepath-status">PokéPath 1.8.2 &amp; Backups</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
    )

    main_html = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide">'
        f'<p class="eyebrow">PokéPath TD · Live Alternatives Directory</p>'
        f'<h1>{n_all} Pokémon Fan Games Like PokéPath TD</h1>'
        f'<div class="answer"><p>{answer_html}</p></div>'
        f'<p class="byline">{byline}</p>'
        f'</header>'
        f'<div class="article-layout">'
        f'{toc_html}'
        f'<article class="prose">'
        f'<section id="active-database">'
        f'<h2>All {n_all} Live Pokémon Fan Games Like PokéPath TD</h2>'
        f'<p>Every title below returned a live page on {escape(sim["updated_display"])}. '
        f'Use the genre tabs, platform menu, or search box to narrow the {n_all} active options ({n_td} direct tower defense games and {n_guides} titles with full multi-page Megabonk.org guides).</p>'
        f'<div class="pp-sim-panel" data-similar-tool>'
        f'<div class="pp-mode-tabs" role="group" aria-label="Filter by genre">{"".join(tabs_html)}</div>'
        f'<div class="pp-filter-bar">'
        f'<label class="pp-filter-field">Search game, creator, or mechanic<input type="search" data-sim-search placeholder="e.g. Khydra, 151, co-op, idle, mobile, fusion"></label>'
        f'<label class="pp-filter-field">Platform / feature<select data-sim-platform>'
        f'<option value="">All platforms &amp; features</option>'
        f'<option value="browser">Browser (instant play)</option>'
        f'<option value="mobile">Mobile / PWA / Android</option>'
        f'<option value="desktop">Desktop download / SWF</option>'
        f'<option value="coop">Multiplayer / Co-op</option>'
        f'<option value="open-source">Open-source projects</option>'
        f'<option value="has-guide">Has Megabonk guide ({n_guides})</option>'
        f'</select></label>'
        f'<label class="pp-filter-field">Sort by<select data-sim-sort>'
        f'<option value="pick">Editors&#x27; Pick (closest first)</option>'
        f'<option value="td-first">Direct Tower Defense first</option>'
        f'<option value="guide-first">Megabonk Guide hubs first</option>'
        f'<option value="name">Name (A–Z)</option>'
        f'</select></label>'
        f'</div>'
        f'<div class="pp-filter-status">'
        f'<span data-sim-status aria-live="polite">Showing {n_all} of {n_all} active Pokémon fan games like PokéPath TD.</span>'
        f'<button type="button" class="pp-btn-reset" data-sim-reset>Reset filters</button>'
        f'</div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Live Pokémon fan games comparison table">'
        f'<table class="pp-sim-table"><thead><tr>'
        f'<th scope="col">Game &amp; Host</th>'
        f'<th scope="col">Genre &amp; Build Status</th>'
        f'<th scope="col">Platforms &amp; Price</th>'
        f'<th scope="col">Best For &amp; Difference vs. PokéPath TD</th>'
        f'</tr></thead><tbody data-sim-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="4">No active games matched those filters. Clear search or click Reset filters to view all {n_all} live titles.</td></tr>'
        f'</tbody></table></div>'
        f'</div>'
        f'</section>'
        f'<section id="quick-picks">'
        f'<h2>Quick Picks by What You Like in PokéPath TD</h2>'
        f'<p>Click any title below to highlight its full row in the live table above (active filters automatically reset if the row is hidden).</p>'
        f'<div class="pp-pick-grid">{"".join(pick_cards)}</div>'
        f'</section>'
        f'<section id="caution-tracker">'
        f'<h2>Suspended, Frozen &amp; Lookalike Games to Skip ({n_caution} Warnings)</h2>'
        f'<p>Fan-game links age fast. These {n_caution} names still appear on older recommendation lists or autocomplete results—check their verified {escape(sim["updated_display"])} status before wasting time or risking a corrupted save.</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Suspended and lookalike Pokémon games">'
        f'<table><thead><tr>'
        f'<th scope="col">Title &amp; Source</th>'
        f'<th scope="col">Status ({escape(sim["updated_display"])})</th>'
        f'<th scope="col">What to Know</th>'
        f'<th scope="col">Live Alternative</th>'
        f'</tr></thead><tbody>{"".join(caution_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="pokepath-status">'
        f'<h2>PokéPath TD {escape(ref["version"])} Status &amp; Save Backup Steps</h2>'
        f'<p>PokéPath TD ({escape(ref["developer"])} / {escape(ref["site_maintainer"])}) remains live at version <strong>{escape(ref["version"])}</strong> '
        f'(patched {escape(ref["patch_date"])}, rated {ref["itch_rating"]:.1f}/5 across {ref["itch_ratings_count"]} itch.io ratings on {escape(ref["platforms"])}). '
        f'Because Pokémon fan projects face sudden copyright takedowns—as happened to Pokémon TD: Reborn on itch.io—back up your browser progress via our '
        f'<a href="/pokepath/mobile/#transfer">export/import save checklist</a> and keep a desktop copy if you plan long sessions.</p>'
        f'<div class="pp-action-bar">'
        f'<a class="button" href="{escape(ref["play_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Play PokéPath TD on pokepath.gg ↗</a>'
        f'<a class="button secondary" href="{escape(ref["itch_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Download PokéPath TD desktop build on itch.io ↗</a>'
        f'</div>'
        f'<p>Still progressing through PokéPath TD? Check our <a href="/pokepath/best-pokemon/">team role picks</a>, '
        f'<a href="/pokepath/route-bosses/">wave-100 route bosses</a>, or <a href="/pokepath/codes/">listed reward codes</a> before switching games.</p>'
        f'</section>'
        f'<section id="faq">'
        f'<h2>Frequently Asked Questions</h2>'
        f'<div class="pp-faq-list">{"".join(faq_items_html)}</div>'
        f'</section>'
        f'<p><a href="#guide">Back to top ↑</a></p>'
        f'</article></div></main>'
    )

    page_meta = {
        'slug': 'games-like-pokepath',
        'title': title,
        'description': desc,
        'image': 'card-similar',
    }
    extra_js = f'<script defer src="{A}tools.js?v={tools_v}"></script>'
    html = shell(BASE + 'games-like-pokepath/', page_meta, 'pp-guide', '', main_html, 'article', extra_js=extra_js, data_format='database')
    html = strip_source_links(ads(html))
    return html, [q for q, _ in faq_pairs]


def strip_source_links(html):
    """00 §4：正文外链只保留行动入口（游玩/下载）；来源引用去掉链接、保留文字，不再逐条外跳。"""
    def fix_anchor(m):
        text = m.group(1)
        if re.search(r'(?i)\b(play|download)\b', re.sub(r'<[^>]+>', ' ', text)):
            return m.group(0)
        return text.replace('↗', '').strip()

    def fix_main(m):
        return re.sub(r'<a\b[^>]*\bhref="https?://[^"]+"[^>]*>(.*?)</a>', fix_anchor, m.group(0), flags=re.S)

    return re.sub(r'(?is)<main\b.*?</main>', fix_main, html)


def sync_integrations(tools_v):
    """In-place order-preserving update of config/integrations.json for NitroPay Site 2373 & pokepath-tools."""
    cfg_path = ROOT / 'config/integrations.json'
    raw = cfg_path.read_bytes()
    eol = '\r\n' if b'\r\n' in raw else '\n'
    cfg = json.loads(raw.decode('utf-8'))
    changed = False

    similar_rel = 'pokepath/games-like-pokepath/index.html'
    tools_src = f'/assets/pokepath/tools.js?v={tools_v}'
    tools_entry = {
        'id': 'pokepath-tools',
        'kind': 'functional',
        'enabled': True,
        'authorization': '2026-12-23 PokéPath TD (/buquan): local in-memory filter/sort script for /pokepath/games-like-pokepath/; zero network or storage.',
        'include': [similar_rel],
        'exclude': [],
        'checks': [
            {
                'tag': 'script',
                'attrs': {'src': tools_src},
                'boolean_attrs': ['defer'],
                'location': 'head',
                'count': 1,
            }
        ],
    }

    svcs = cfg.get('integrations', [])
    for sv in svcs:
        if sv.get('id') in ('nitropay-stub', 'nitropay-loader', 'nitropay-units'):
            inc = sv.setdefault('include', [])
            if similar_rel not in inc:
                last_pp = max((i for i, p in enumerate(inc) if p.startswith('pokepath/')), default=len(inc) - 1)
                inc.insert(last_pp + 1, similar_rel)
                changed = True

    replaced = False
    for i, sv in enumerate(svcs):
        if sv.get('id') == 'pokepath-tools':
            if sv != tools_entry:
                svcs[i] = tools_entry
                changed = True
            replaced = True
            break
    if not replaced:
        svcs.append(tools_entry)
        changed = True

    cur_ref = str(cfg.get('change_reference', ''))
    if changed and (not cur_ref or cur_ref[:10] < '2026-12-23'):
        cfg['change_reference'] = '2026-12-23 PokéPath TD (/buquan): add /pokepath/games-like-pokepath/ to NitroPay Site 2373 & local tools.js.'

    new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + '\n'
    new_bytes = new_text.replace('\n', eol).encode('utf-8')
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def build():
    sim = load_similar()
    m = manifest(sim)
    tools_v = asset_hash('assets/pokepath/tools.js')
    questions = []
    for page in PAGES:
        route = BASE + (page['slug'] + '/' if page['slug'] else '')
        if page['slug'] == '':
            main, questions = homepage(sim)
            html = shell(route, page, 'pp-hub', f'<link rel="stylesheet" href="{A}hub.css">', main, 'website', data_format='hub')
        else:
            html = shell(route, page, 'pp-guide', '', task_main(page, m))
        html = strip_source_links(ads(html))
        target = ROOT / route.strip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        write_html(target, html, encoding='utf8')

    sim_html, sim_questions = render_similar_page(sim, tools_v)
    sim_target = ROOT / 'pokepath/games-like-pokepath/index.html'
    sim_target.parent.mkdir(parents=True, exist_ok=True)
    write_html(sim_target, sim_html, encoding='utf8')

    from pokepath_trust import build as build_trust
    build_trust(shell)
    privacy()
    sync_integrations(tools_v)
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'pokepath', '--sync-dates'],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    register_seo(questions, sim_questions)
    # Run game_seo.edit in a fresh subprocess so freshly updated data/game-seo.json is never shadowed by cached module state.
    subprocess.run(
        [
            sys.executable,
            '-c',
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root / 'pokepath').rglob('index.html')) "
            "if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
        ],
        cwd=ROOT,
        check=True,
    )
    print(f'Built PokéPath home, {len(PAGES) - 1} task pages, games-like-pokepath ({len(sim["active_games"])} live) and About/Contact')


def register_seo(home_questions, sim_questions):
    """首页与同类游戏页 FAQ 登记到 data/game-seo.json（可见问答与 FAQPage 同源），保留原换行符，页表补齐缺失 URL。"""
    f = ROOT / 'data/game-seo.json'
    raw = f.read_bytes()
    eol = '\r\n' if b'\r\n' in raw else '\n'
    d = json.loads(raw.decode('utf-8'))
    d['pages']['pokepath/index.html'] = {
        'questions': list(home_questions),
        'faq_review': 'Hub FAQ from data/pokepath-pages.json (v3.26 F9); visible answers and FAQPage share one source (2026-12-23).',
        'language_review': 'English task; no equivalent language task established.',
        'reviewed_candidates': list(home_questions),
    }
    d['pages']['pokepath/games-like-pokepath/index.html'] = {
        'questions': list(sim_questions),
        'faq_review': 'Visible FAQ and FAQPage JSON-LD share one source in data/pokepath-similar.json (2026-12-23).',
        'language_review': 'English task; no equivalent language task established.',
        'reviewed_candidates': list(sim_questions),
    }
    new_text = json.dumps(d, ensure_ascii=False, indent=2) + '\n'
    new_bytes = new_text.replace('\n', eol).encode('utf-8')
    if new_bytes != raw:
        f.write_bytes(new_bytes)

    pl = ROOT / 'pages_list.txt'
    pl_raw = pl.read_bytes()
    pl_eol = b'\r\n' if b'\r\n' in pl_raw else b'\n'
    text = pl_raw.decode('utf-8')
    missing = [
        f'https://megabonk.org{BASE}{s}/'
        for s in [p['slug'] for p in manifest()['pages'] if p['slug']]
        if f'{BASE}{s}/' not in text
    ]
    if missing:
        prefix = b'' if pl_raw.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode('utf-8') for u in missing) + pl_eol
        pl.write_bytes(pl_raw + add_bytes)


def privacy():
    """站级隐私页为本专区保留并同步一节（02 §5.1），字节保留原换行符。"""
    f = ROOT / 'privacy-policy.html'
    raw = f.read_bytes()
    eol = '\r\n' if b'\r\n' in raw else '\n'
    s = raw.decode('utf-8')
    section = (
        '<h2 id="pokepath">PokéPath TD guides</h2>'
        '<p>Reviewed 23 December 2026. These pages host no game client, account or save and embed no third-party game window. '
        'The local filter and sort tool on the Games Like PokéPath TD page runs entirely in your browser in memory only, without sending input or storing personal data. '
        'Links to pokepath.gg, itch.io, its wiki and community threads open the destination site in a new tab only when you click them, and that site then applies its own privacy practices. '
        'Ordinary PokéPath TD guide pages inherit Megabonk.org’s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; About and Contact carry no advertising. '
        'Cloudflare hosting and possible performance measurement are described above.</p>'
    )
    pat = re.compile(r'<h2 id="pokepath">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s = pat.sub(section, s, count=1)
    else:
        marker = '<h2 id="revenant-survivors">'
        if marker not in s:
            raise RuntimeError('privacy-policy.html: marker section not found')
        new_s = s.replace(marker, section + marker, 1)
    new_bytes = new_s.replace('\r\n', '\n').replace('\n', eol).encode('utf-8')
    if new_bytes != raw:
        f.write_bytes(new_bytes)


def _require(cond, msg):
    if not cond:
        raise RuntimeError(f'SELF-TEST FAILED: {msg}')


def self_test():
    """In-memory mutation self-test (00 §0.2 #5): deleting 1 active & 1 caution game propagates across all blocks."""
    from register_page import apply_page
    sim = load_similar()
    tools_v = asset_hash('assets/pokepath/tools.js')
    n0, c0, _td0, _g0 = similar_counts(sim)
    _require(n0 >= 10 and c0 >= 2, f'unexpected baseline counts: active={n0}, caution={c0}')

    mut = copy.deepcopy(sim)
    mut['active_games'] = mut['active_games'][:-1]
    mut['caution_games'] = mut['caution_games'][:-1]
    n1, c1, _td1, _g1 = similar_counts(mut)
    _require(n1 == n0 - 1 and c1 == c0 - 1, 'mutation counts did not decrement')

    mut_html, mut_qs = render_similar_page(mut, tools_v)
    mut_manifest = manifest(mut)
    mut_applied = apply_page(mut_html, mut_manifest, 'games-like-pokepath')

    # Section-scoped assertions (no whole-page includes)
    m_title = re.search(r'<title>(.*?)</title>', mut_applied, re.S)
    m_desc = re.search(r'<meta name="description" content="([^"]+)"', mut_applied)
    m_ans = re.search(r'<div class="answer">(.*?)</div>', mut_applied, re.S)
    m_stat = re.search(r'<span data-sim-status[^>]*>(.*?)</span>', mut_applied, re.S)
    m_tbody = re.search(r'<tbody data-sim-body>(.*?)</tbody>', mut_applied, re.S)
    m_caut = re.search(r'<section id="caution-tracker"><h2>(.*?)</h2>', mut_applied, re.S)
    m_faq = re.search(r'<section id="faq">(.*?)</section>', mut_applied, re.S)
    m_foot = re.search(r'<footer class="site-footer"[^>]*>(.*?)</footer>', mut_applied, re.S)

    _require(m_title and f'{n1} Pokémon Fan Games' in m_title.group(1), f'title did not update to {n1}')
    _require(m_desc and f'Filter {n1} live' in m_desc.group(1) and f'plus {c1} suspended' in m_desc.group(1), 'meta description did not update')
    _require(m_ans and f'{n1} live fan games' in m_ans.group(1) and f'{c1} suspended' in m_ans.group(1), '.answer did not update')
    _require(m_stat and f'Showing {n1} of {n1}' in m_stat.group(1), 'filter status did not update')
    row_count = len(re.findall(r'<tr id="game-', m_tbody.group(1))) if m_tbody else -1
    _require(row_count == n1, f'expected {n1} table rows, got {row_count}')
    _require(m_caut and f'({c1} Warnings)' in m_caut.group(1), 'caution heading did not update')
    _require(m_faq and f'{n1} total active games' in m_faq.group(1) and f'{c1} caution entries' in m_faq.group(1), '#faq did not update')
    _require(m_foot and f'{n1} Pokémon Fan Games Like PokéPath TD' in m_foot.group(1), 'footer recently-updated title did not update')
    _require(len(mut_qs) == len(mut['faqs']), 'FAQ question count mismatch')

    mut_home_main, _ = homepage(mut)
    _require(f'Filter {n1} live Pokémon fan games' in mut_home_main and f'plus {c1} warnings' in mut_home_main, 'homepage card blurb did not update')
    _require(f'{n1} live alternatives &amp; {c1} warnings' in mut_home_main, 'homepage group subtitle did not update')

    print(f'SELF-TEST PASS: dynamic counts mutated cleanly ({n0}->{n1} active, {c0}->{c1} caution) across title, meta, .answer, table, caution, #faq, footer, and hub.')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    else:
        build()
