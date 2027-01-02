"""Build the source-reviewed PokéPath game section (SOP v3.26–v3.102：主题 pp-theme、首页按 F9、清单驱动导航/页脚、全量 1.8.2 F4 交互数据库).

正文来自 pokepath_pages.py、pokepath_databases.py、data/pokepath-guides.json 及 7 份结构化 JSON；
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

from pokepath_databases import (
    boss_counts,
    chal_counts,
    evo_counts,
    items_counts,
    render_best_pokemon_tables,
    render_bosses_page,
    render_challenges_page,
    render_evolutions_page,
    render_items_page,
    render_secrets_page,
    secret_counts,
)
from pokepath_entities import (
    render_boss_entity_page,
    render_gold_farming_page,
    render_legacy_loadout_box,
    render_team_builder_page,
)
from pokepath_pages import PAGES
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = '/pokepath/'
A = '/assets/pokepath/'
MEDIA = {
    'route-1-1': ('/assets/pokepath/route-1-1.png', 480, 416, 'Route 1-1 terrain and enemy path', ''),
    'route-1-2': ('/assets/pokepath/route-1-2.webp', 480, 416, 'Route 1-2 forest terrain with 6 Mountain tiles and twin paths', ''),
    'route-1-4': ('/assets/pokepath/route-1-4.webp', 480, 416, 'Route 1-4 winding path with eastern Mountain ridge for Zapdos', ''),
    'route-2-1': ('/assets/pokepath/route-2-1.webp', 480, 416, 'Route 2-1 desert dual-path terrain for Moltres', ''),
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
                     'Collage of live Pokémon fan games like PokéPath TD', ''),
    'card-items': ('/assets/pokepath/card-items-480.webp', 480, 270,
                   'PokéPath TD key held items and Mega Stones grid', ''),
    'card-evo': ('/assets/pokepath/card-evo-480.webp', 480, 270,
                 'PokéPath TD Mega Evolutions and Primal Reversions grid', ''),
    'card-challenges': ('/assets/pokepath/card-challenges-480.webp', 480, 270,
                        'PokéPath TD Challenge Mode route reward Pokémon and Mega Stones', ''),
    'card-builder': ('/assets/pokepath/card-builder-480.webp', 480, 270,
                     'PokéPath TD 6-slot Team Builder and Lv100 DPS units grid', ''),
    'card-gold': ('/assets/pokepath/card-gold-480.webp', 480, 270,
                  'PokéPath TD Persian, Ditto, Thievul and Amulet Coin gold farming grid', ''),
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


def load_json(rel_path):
    return json.loads((ROOT / rel_path).read_text(encoding='utf8'))


def load_datasets():
    return {
        'sim': load_json('data/pokepath-similar.json'),
        'items': load_json('data/pokepath-items.json'),
        'evo': load_json('data/pokepath-evolutions.json'),
        'chal': load_json('data/pokepath-challenges.json'),
        'sec': load_json('data/pokepath-secrets.json'),
        'boss': load_json('data/pokepath-bosses.json'),
        'top': load_json('data/pokepath-top-units.json'),
        'builder': load_json('data/pokepath-builder.json'),
        'gold': load_json('data/pokepath-gold.json'),
        'boss_guides': load_json('data/pokepath-boss-guides.json'),
    }


def similar_counts(sim):
    active = sim['active_games']
    caution = sim['caution_games']
    n_all = len(active)
    n_caution = len(caution)
    n_td = sum(1 for g in active if g.get('category') == 'tower-defense')
    n_guides = sum(1 for g in active if g.get('guide_href'))
    return n_all, n_caution, n_td, n_guides


def sync_manifest_counts(m, ds):
    """Derive all dynamic counts in manifest cards/updates/groups/faq/pages from JSON arrays."""
    sim = ds['sim']
    n_all, n_caution, _n_td, n_guides = similar_counts(sim)
    n_items, n_shop, n_challenge, n_secret_it, n_mega_all, n_mega_stones, n_primal_orbs = items_counts(ds['items'])
    n_evo_tot, n_evo_mega, n_evo_primal, n_evo_item, n_evo_form = evo_counts(ds['evo'])
    n_routes, n_chal_mega, _w16, _w712 = chal_counts(ds['chal'])
    n_sec_tot, n_sec_maps, n_sec_hid, n_sec_par, n_sec_hit, n_sec_iun = secret_counts(ds['sec'])
    n_boss_tot, n_boss_main, n_boss_sec, _b1, _b2, _b3 = boss_counts(ds['boss'])
    n_tb_units = len(ds['builder']['units'])
    n_tb_presets = len(ds['builder']['presets'])
    n_gold_worlds = len(ds['gold']['challenge_treasures'])

    for card in m.get('cards', []):
        href = card.get('href')
        if href == 'team-builder/':
            card['blurb'] = f'Build 6-slot teams across {n_tb_units} Lv100 units with Sunflora/Comfey aura math, {n_tb_presets} presets and URL sharing.'
        elif href == 'gold-farming-build/':
            card['blurb'] = f'Slot-1 Persian + Ditto Greed, Amulet Coin scaling, {n_gold_worlds}-World 1-Ribbon treasures and Bicycle setup.'
        elif href == 'games-like-pokepath/':
            card['blurb'] = f'Filter {n_all} live Pokémon fan games across TD, roguelite, idle and survivors—plus {n_caution} warnings.'
        elif href == 'items/':
            card['label'] = f'All {n_items} Items & Mega Stones'
            card['blurb'] = f'Filter {n_items} Build 1.8.2 items across Shop, Challenge rewards, {n_mega_stones} Mega Stones, {n_primal_orbs} Primal Orbs and {n_sec_hit} hidden stones.'
        elif href == 'evolutions/':
            card['blurb'] = f'Compare {n_evo_mega} Mega Evolutions, {n_evo_primal} Primals, Inkay/Gholdengo unlocks and {n_evo_form} form switches by Lv100 DPS.'
        elif href == 'challenges/':
            card['blurb'] = f'Unlock prerequisites plus all {n_routes} Worlds 1–12 route Pokémon and {n_chal_mega} Mega Stone ribbon routes.'
        elif href == 'secret-pokemon/':
            card['label'] = f'All {n_sec_tot} Secrets & Puzzles'
            card['blurb'] = f'{n_sec_maps} secret maps, {n_sec_hid} hidden Pokémon, {n_sec_par} Paradox puzzles (Iron Bundle) and Smeargle shiny odds.'
        elif href == 'route-bosses/':
            card['blurb'] = f'Filter all {n_boss_main} main-route and {n_boss_sec} secret map bosses with HP, immunities and recruitment rules.'

    for upd in m.get('updates', []):
        if upd.get('slug') == 'items':
            upd['text'] = (
                f'Added Build 1.8.2 interactive databases for all {n_items} items, {n_evo_tot} Mega/Primal/special evolutions '
                f'and {n_routes} Challenge Mode routes; upgraded Secrets ({n_sec_tot}), Bosses ({n_boss_tot}), Best Pokémon Lv100 DPS and Codes (WELCOME_GIFT_25).'
            )
        elif upd.get('slug') == 'games-like-pokepath':
            upd['text'] = (
                f'Added a filterable directory of {n_all} live Pokémon fan games like PokéPath TD '
                f'(PokéDefense, PokeTD, PokéPlunder, PokéRogue and {n_guides} Megabonk hubs) '
                f'plus {n_caution} suspended/lookalike warnings.'
            )

    for grp in m.get('groups', []):
        for item in grp.get('items', []):
            if item[0] == 'games-like-pokepath/':
                item[2] = f'{n_all} live alternatives & {n_caution} warnings'
            elif item[0] == 'items/':
                item[1] = f'All {n_items} Items & Mega Stones'
                item[2] = f'{n_shop} Shop, {n_challenge} Challenge & {n_sec_hit} hidden stones'
            elif item[0] == 'evolutions/':
                item[2] = f'{n_evo_mega} Megas, {n_evo_primal} Primals & {n_evo_form} forms'
            elif item[0] == 'challenges/':
                item[2] = f'{n_routes} route Pokémon & {n_chal_mega} Mega Stone routes'
            elif item[0] == 'route-bosses/':
                item[2] = f'{n_boss_main} main + {n_boss_sec} secret bosses & recruitment'
            elif item[0] == 'secret-pokemon/':
                item[1] = f'All {n_sec_tot} Hidden Pokémon & Puzzles'
                item[2] = f'{n_sec_maps} secret maps, {n_sec_par} Paradox puzzles & shinies'

    for q in m.get('faq', []):
        if q.get('href') == 'games-like-pokepath/':
            q['a'] = (
                f"PokéDefense and PokeTD are the closest live browser tower defense games, Khydra's own PokéPlunder and "
                f'PokéRogue cover turn-based roguelites, and PokéClicker or Pokémon Survivors fit AFK and mobile play. '
                f'Our filterable directory compares {n_all} live titles and flags {n_caution} suspended or lookalike games.'
            )
        elif q.get('href') == 'challenges/':
            q['a'] = (
                f"Challenge Mode requires 540 total stars, at least 30 Pokémon in your box, and a wave-100 clear on the target route. "
                f"Earn 3 Ribbons for the route's Pokémon reward across all {n_routes} routes and 5 Ribbons for Mega Stones or Primal Orbs."
            )

    for p in m.get('pages', []):
        sl = p.get('slug')
        if sl == 'team-builder':
            p['title'] = f'PokéPath TD Team Builder & Lv100 DPS Calculator ({n_tb_units} Units)'
        elif sl == 'games-like-pokepath':
            p['title'] = f'{n_all} Pokémon Fan Games Like PokéPath TD (2026 Live List)'
        elif sl == 'items':
            p['title'] = f'PokéPath TD Items List — All {n_items} Items & Mega Stones'
        elif sl == 'evolutions':
            p['title'] = f'PokéPath TD Mega Evolutions & Special Forms ({n_evo_tot} List)'
        elif sl == 'challenges':
            p['title'] = f'PokéPath TD Challenge Mode — All {n_routes} Route Rewards'
    return m


def manifest(ds=None):
    m = json.loads((ROOT / 'data/pokepath-pages.json').read_text(encoding='utf8'))
    if ds is not None:
        sync_manifest_counts(m, ds)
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


def homepage(ds=None):
    from hub_components import Hub
    m = manifest(ds)
    h = Hub(m, BASE, 'pp', '/assets/pokepath', thumb_dir='')
    sec = section_html(HOME_PAGE)
    pv = m['preview']
    bg = ''
    hero = h.hero(
        kicker='Independent player guides · Route tower defense', title='PokéPath TD ', sub='game &amp; player guides',
        deck='Build 1.8.2 Team Builder (72 Lv100 units), Gold Farming, 207 items, Mega Evolutions, Challenge rewards, Worlds 1–12 bosses and 45 hidden unlocks.',
        status=['Browser · Free', 'Play page 1.8.2', 'Updated 2 Jan 2027', 'Unofficial fan guide'],
        actions=[('Open Team Builder →', '/pokepath/team-builder/', False), ('Pick a guide ↓', '#guides', True)], bg_attr=bg)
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
<header class="top"><div class="wrap"><a class="brand" href="{BASE}" aria-label="PokéPath TD guide home"><img src="{A}logo.svg" width="36" height="36" alt=""><span>Poké<b>Path</b> TD<small>Guides &amp; route help</small></span></a>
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
    if updated == '2027-01-02':
        return 'Megabonk.org editors · Build 1.8.2 · Updated 2 January 2027'
    if updated == '2026-12-25':
        return 'Megabonk.org editors · Build 1.8.2 · Updated 25 December 2026'
    if updated == '2026-12-23':
        return 'Megabonk.org editors · Build 1.8.2 · Updated 23 December 2026'
    if updated == '2026-12-14':
        return 'Megabonk.org editors · Build 1.8.2 · Updated 14 December 2026'
    if updated == '2026-12-10':
        return 'Megabonk.org editors · Build 1.8.1 · Updated 10 December 2026'
    if updated == '2026-12-08':
        return 'Megabonk.org editors · Build 1.8.0 · Updated 8 December 2026'
    return 'Megabonk.org editors · Build 1.7.3 · Updated 25 November 2026'


def task_main(page, m, top_doc=None, legacy_upgrades=None):
    role_table, dps_block = render_best_pokemon_tables(top_doc) if (page['slug'] == 'best-pokemon' and top_doc) else ('', '')
    strip_html, card_html = render_legacy_loadout_box((legacy_upgrades or {}).get(page['slug']), page['slug'])
    sections = []
    for position, (identifier, heading, body) in enumerate(page['sections']):
        if body == '__ROLE_TABLE__':
            body = (
                '<p>For a balanced starting lineup, pair Greninja for clustered waves with Excadrill for armor, '
                'add Xatu (or Silph Scope) when invisible enemies slip through, and place Sunflora or Comfey where their aura overlaps your primary carrier. '
                'Data below comes from the official Build 1.8.2 Pokédex (checked 25 December 2026):</p>' + role_table
            )
        elif body == '__DPS_BLOCK__':
            body = dps_block
        media = figure(page['image']) if position == 0 else ''
        lead_card = card_html if position == 0 else ''
        sections.append(f'<section id="{identifier}"><h2>{heading}</h2>{lead_card}{body}{media}</section>')
    toc = ''.join(f'<a href="#{identifier}">{heading}</a>' for identifier, heading, _ in page['sections'])
    byline = format_byline(m['by'].get(page['slug'], {}).get('updated', '2026-11-25'))
    return (f'<main class="wrap" id="main"><header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Route tower defense</p>'
            f'<h1>{page["heading"]}</h1><div class="answer"><p>{page["answer"]}</p></div>'
            f'<p class="byline">{byline}</p>{strip_html}</header>'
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
        f'<a href="/pokepath/items/">all 207 items</a>, <a href="/pokepath/route-bosses/">Worlds 1–12 route bosses</a>, or <a href="/pokepath/codes/">listed reward codes</a> before switching games.</p>'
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

    new_ordinary = [
        'pokepath/games-like-pokepath/index.html',
        'pokepath/items/index.html',
        'pokepath/evolutions/index.html',
        'pokepath/challenges/index.html',
        'pokepath/team-builder/index.html',
        'pokepath/gold-farming-build/index.html',
        'pokepath/bosses/moltres/index.html',
        'pokepath/bosses/celebi/index.html',
        'pokepath/bosses/zapdos/index.html',
    ]
    tool_pages = [
        'pokepath/games-like-pokepath/index.html',
        'pokepath/items/index.html',
        'pokepath/evolutions/index.html',
        'pokepath/challenges/index.html',
        'pokepath/secret-pokemon/index.html',
        'pokepath/route-bosses/index.html',
        'pokepath/team-builder/index.html',
    ]
    tools_src = f'/assets/pokepath/tools.js?v={tools_v}'
    tools_entry = {
        'id': 'pokepath-tools',
        'kind': 'functional',
        'enabled': True,
        'authorization': '2027-01-02 PokéPath TD (/buquan): local in-memory filter/sort & zero-storage URL-shareable Team Builder script for 7 PokéPath tool/database pages; zero network or browser storage.',
        'include': tool_pages,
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
            for rel in new_ordinary:
                if rel not in inc:
                    last_pp = max((i for i, p in enumerate(inc) if p.startswith('pokepath/')), default=len(inc) - 1)
                    inc.insert(last_pp + 1, rel)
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
    if changed and (not cur_ref or cur_ref[:10] < '2027-01-02'):
        cfg['change_reference'] = '2027-01-02 PokéPath TD (/buquan): add team-builder, gold-farming-build & 3 boss guides to NitroPay Site 2373 and expand zero-storage tools.js to 7 pages.'

    new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + '\n'
    new_bytes = new_text.replace('\n', eol).encode('utf-8')
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def build():
    import game_seo
    ds = load_datasets()
    m = manifest(ds)
    tools_v = asset_hash('assets/pokepath/tools.js')
    faq_map = {}
    outputs = []

    for page in PAGES:
        route = BASE + (page['slug'] + '/' if page['slug'] else '')
        if page['slug'] == '':
            main, questions = homepage(ds)
            faq_map['pokepath/index.html'] = (
                questions,
                'Hub FAQ from data/pokepath-pages.json (v3.26 F9); visible answers and FAQPage share one source (2026-12-25).',
            )
            html = shell(route, page, 'pp-hub', f'<link rel="stylesheet" href="{A}hub.css">', main, 'website', data_format='hub')
        else:
            fmt_by_slug = {'codes': 'codes', 'mobile': 'platform', 'best-pokemon': 'other'}
            html = shell(route, page, 'pp-guide', '', task_main(page, m, ds['top'], ds['boss_guides'].get('legacy_upgrades')), data_format=fmt_by_slug.get(page['slug'], 'build' if page['slug'].startswith('route-') else ''))
        html = strip_source_links(ads(html))
        target = ROOT / route.strip('/') / 'index.html'
        outputs.append((target, html))

    db_renders = [
        ('games-like-pokepath', render_similar_page(ds['sim'], tools_v), 'data/pokepath-similar.json (2026-12-23)'),
        ('items', render_items_page(ds['items'], tools_v, shell, ads, strip_source_links), 'data/pokepath-items.json (2026-12-25)'),
        ('evolutions', render_evolutions_page(ds['evo'], tools_v, shell, ads, strip_source_links), 'data/pokepath-evolutions.json (2026-12-25)'),
        ('challenges', render_challenges_page(ds['chal'], tools_v, shell, ads, strip_source_links), 'data/pokepath-challenges.json (2026-12-25)'),
        ('secret-pokemon', render_secrets_page(ds['sec'], tools_v, shell, ads, strip_source_links, figure), 'data/pokepath-secrets.json (2026-12-25)'),
        ('route-bosses', render_bosses_page(ds['boss'], tools_v, shell, ads, strip_source_links), 'data/pokepath-bosses.json (2026-12-25)'),
        ('team-builder', render_team_builder_page(ds['builder'], tools_v, shell, ads, strip_source_links), 'data/pokepath-builder.json (2027-01-02)'),
        ('gold-farming-build', render_gold_farming_page(ds['gold'], shell, ads, strip_source_links), 'data/pokepath-gold.json (2027-01-02)'),
    ]
    bg_doc = ds['boss_guides']
    for bp in bg_doc['boss_pages']:
        db_renders.append((
            bp['slug'],
            render_boss_entity_page(bp, bg_doc['version'], bg_doc['updated_display'], shell, ads, strip_source_links, figure),
            'data/pokepath-boss-guides.json (2027-01-02)',
        ))
    for slug, (html, qs), src_note in db_renders:
        target = ROOT / 'pokepath' / slug / 'index.html'
        outputs.append((target, html))
        faq_map[f'pokepath/{slug}/index.html'] = (
            qs,
            f'Visible FAQ and FAQPage JSON-LD share one source in {src_note}.',
        )

    # Sync data/game-seo.json & clear lru_cache BEFORE write_html invokes game_seo.edit()
    register_seo(faq_map)
    if hasattr(game_seo, 'config') and hasattr(game_seo.config, 'cache_clear'):
        game_seo.config.cache_clear()
    elif hasattr(game_seo, 'load') and hasattr(game_seo.load, 'cache_clear'):
        game_seo.load.cache_clear()

    for target, html in outputs:
        target.parent.mkdir(parents=True, exist_ok=True)
        write_html(target, html, encoding='utf8')

    from pokepath_trust import build as build_trust
    build_trust(shell)
    privacy()
    sync_integrations(tools_v)
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'pokepath', '--sync-dates'],
        check=True,
        stdout=subprocess.DEVNULL,
    )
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
    print(f'Built PokéPath home, {len(PAGES) - 1} task guides, {len(db_renders)} interactive F4 databases and About/Contact')


def register_seo(faq_map):
    """首页与全部 6 个带可见 FAQ 的数据库页同步登记到 data/game-seo.json，保留原换行符，页表补齐缺失 URL。"""
    f = ROOT / 'data/game-seo.json'
    raw = f.read_bytes()
    eol = '\r\n' if b'\r\n' in raw else '\n'
    d = json.loads(raw.decode('utf-8'))
    for rel, (qs, review_note) in faq_map.items():
        d['pages'][rel] = {
            'questions': list(qs),
            'faq_review': review_note,
            'language_review': 'English task; no equivalent language task established.',
            'reviewed_candidates': list(qs),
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
        '<p>Reviewed 2 January 2027. These pages host no game client, account or save and embed no third-party game window. '
        'The local filter, sort, and 6-slot Team Builder tools on the PokéPath TD pages (Team Builder, Items, Mega Evolutions, Challenge Rewards, Secrets, Route Bosses, and Games Like PokéPath TD) run locally in your browser with no cookies or localStorage; Team Builder sharing encodes slot selections into URL query parameters (?team=/&amp;terrain=), which may appear in standard page-view URLs logged by the site analytics and hosting services described above. '
        'Links to pokepath.gg, itch.io, its wiki and community threads open the destination site in a new tab only when you click them, and that site then applies its own privacy practices. '
        'Ordinary PokéPath TD guide pages inherit Megabonk.org’s site-wide NitroPay advertising (Site 2373) and Umami/GA4 analytics services described above; About and Contact carry no advertising. '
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
    """In-memory mutation self-test (00 §0.2 #5): deleting 1 entry propagates cleanly across every DB page, footer, and hub."""
    from register_page import apply_page
    ds = load_datasets()
    tools_v = asset_hash('assets/pokepath/tools.js')

    # 1) Mutate all 6 datasets by removing 1 record each
    mut = copy.deepcopy(ds)
    n_sim0, c_sim0, _, _ = similar_counts(ds['sim'])
    mut['sim']['active_games'] = mut['sim']['active_games'][:-1]
    mut['sim']['caution_games'] = mut['sim']['caution_games'][:-1]
    n_sim1, c_sim1, _, _ = similar_counts(mut['sim'])

    n_it0 = len(ds['items']['items'])
    mut['items']['items'] = mut['items']['items'][:-1]
    n_it1 = len(mut['items']['items'])

    n_ev0 = len(ds['evo']['entries'])
    mut['evo']['entries'] = mut['evo']['entries'][:-1]
    n_ev1 = len(mut['evo']['entries'])

    n_ch0 = len(ds['chal']['rows'])
    mut['chal']['rows'] = mut['chal']['rows'][:-1]
    n_ch1 = len(mut['chal']['rows'])

    n_sc0 = len(ds['sec']['entries'])
    mut['sec']['entries'] = mut['sec']['entries'][:-1]
    n_sc1 = len(mut['sec']['entries'])

    n_bs0 = len(ds['boss']['entries'])
    mut['boss']['entries'] = mut['boss']['entries'][:-1]
    n_bs1 = len(mut['boss']['entries'])

    mut_manifest = manifest(mut)

    # Check items page mutation
    it_html, it_qs = render_items_page(mut['items'], tools_v, shell, ads, strip_source_links)
    it_app = apply_page(it_html, mut_manifest, 'items')
    m_it_title = re.search(r'<title>(.*?)</title>', it_app, re.S)
    m_it_desc = re.search(r'<meta name="description" content="([^"]+)"', it_app)
    m_it_ans = re.search(r'<div class="answer">(.*?)</div>', it_app, re.S)
    m_it_stat = re.search(r'<span data-db-status[^>]*>(.*?)</span>', it_app, re.S)
    m_it_faq = re.search(r'<section id="faq">(.*?)</section>', it_app, re.S)
    m_it_foot = re.search(r'<footer class="site-footer"[^>]*>(.*?)</footer>', it_app, re.S)
    _require(m_it_title and f'All {n_it1} Items' in m_it_title.group(1), 'items title failed to mutate')
    _require(m_it_desc and f'all {n_it1} PokéPath' in m_it_desc.group(1), 'items meta desc failed to mutate')
    _require(m_it_ans and f'{n_it1} PokéPath TD 1.8.2 items' in m_it_ans.group(1), 'items .answer failed to mutate')
    _require(m_it_stat and f'Showing {n_it1} of {n_it1}' in m_it_stat.group(1), 'items status bar failed to mutate')
    _require(m_it_faq and f'{n_it1} total items' in m_it_faq.group(1), 'items #faq failed to mutate')
    _require(m_it_foot and f'All {n_it1} Items' in m_it_foot.group(1), 'items footer failed to mutate')
    _require(len(it_qs) == len(mut['items']['faqs']), 'items FAQ count mismatch')

    # Check evolutions page mutation
    ev_html, _ = render_evolutions_page(mut['evo'], tools_v, shell, ads, strip_source_links)
    ev_app = apply_page(ev_html, mut_manifest, 'evolutions')
    _require(f'({n_ev1} List)' in re.search(r'<title>(.*?)</title>', ev_app, re.S).group(1), 'evo title failed to mutate')
    _require(f'Showing {n_ev1} of {n_ev1}' in re.search(r'<span data-db-status[^>]*>(.*?)</span>', ev_app, re.S).group(1), 'evo status failed')

    # Check challenges page mutation + B01 multi-route 1-Ribbon reward completeness check
    ch_full_html, _ = render_challenges_page(ds['chal'], tools_v, shell, ads, strip_source_links)
    for rt_chk, expected_item in [('route-1-2', 'Tiny Mushroom'), ('route-11-4', 'Iceroot Carrot'), ('route-12-4', 'Obsidian')]:
        m_row = re.search(rf'<tr id="chal-{rt_chk}".*?</tr>', ch_full_html, re.S)
        _require(m_row and expected_item in m_row.group(0), f'challenge route {rt_chk} missing {expected_item}')
    _require(all(len(r.get('items', [])) >= 3 for r in ds['chal']['rows']), 'expected >=3 challenge item tiers on all 48 routes')

    ch_html, _ = render_challenges_page(mut['chal'], tools_v, shell, ads, strip_source_links)
    ch_app = apply_page(ch_html, mut_manifest, 'challenges')
    _require(f'All {n_ch1} Route Rewards' in re.search(r'<title>(.*?)</title>', ch_app, re.S).group(1), 'chal title failed to mutate')
    _require(f'Showing {n_ch1} of {n_ch1}' in re.search(r'<span data-db-status[^>]*>(.*?)</span>', ch_app, re.S).group(1), 'chal status failed')

    # Check secrets & bosses mutations (while verifying protected TDK stays unchanged!)
    sc_html, _ = render_secrets_page(mut['sec'], tools_v, shell, ads, strip_source_links)
    _require(f'Showing {n_sc1} of {n_sc1}' in re.search(r'<span data-db-status[^>]*>(.*?)</span>', sc_html, re.S).group(1), 'secrets status failed')
    _require('PokéPath TD Secret Pokémon — Hidden Triggers and Unlock Checks' in re.search(r'<title>(.*?)</title>', sc_html, re.S).group(1), 'secrets protected title mutated!')

    bs_html, _ = render_bosses_page(mut['boss'], tools_v, shell, ads, strip_source_links)
    _require(f'Showing {n_bs1} of {n_bs1}' in re.search(r'<span data-db-status[^>]*>(.*?)</span>', bs_html, re.S).group(1), 'bosses status failed')
    _require('PokéPath TD Route Bosses — Clear and Recruitment Conditions' in re.search(r'<title>(.*?)</title>', bs_html, re.S).group(1), 'bosses protected title mutated!')

    # Check similar page & homepage propagation
    sim_html, _ = render_similar_page(mut['sim'], tools_v)
    sim_app = apply_page(sim_html, mut_manifest, 'games-like-pokepath')
    _require(f'{n_sim1} Pokémon Fan Games' in re.search(r'<title>(.*?)</title>', sim_app, re.S).group(1), 'similar title failed')
    _require(f'({c_sim1} Warnings)' in re.search(r'<section id="caution-tracker"><h2>(.*?)</h2>', sim_app, re.S).group(1), 'similar caution failed')

    mut_home, _ = homepage(mut)
    _require(f'All {n_it1} Items' in mut_home and f'All {n_sc1} Secrets' in mut_home and f'all {n_ch1} Worlds' in mut_home, 'homepage cards failed to mutate')

    # Check team-builder, gold-farming-build & 3 single-entity boss pages
    n_tb0 = len(ds['builder']['units'])
    mut['builder']['units'] = mut['builder']['units'][:-1]
    n_tb1 = len(mut['builder']['units'])
    tb_html, tb_qs = render_team_builder_page(mut['builder'], tools_v, shell, ads, strip_source_links)
    _require(f'({n_tb1} Units)' in re.search(r'<title>(.*?)</title>', tb_html, re.S).group(1), 'team-builder title failed to mutate')
    _require(len(tb_qs) == len(mut['builder']['faqs']), 'team-builder FAQ count mismatch')
    gf_html, gf_qs = render_gold_farming_page(ds['gold'], shell, ads, strip_source_links)
    _require('Worlds 1–12' in gf_html and len(gf_qs) == len(ds['gold']['faqs']), 'gold-farming-build check failed')
    for bp in ds['boss_guides']['boss_pages']:
        bp_html, bp_qs = render_boss_entity_page(bp, ds['boss_guides']['version'], ds['boss_guides']['updated_display'], shell, ads, strip_source_links, figure)
        _require(bp['boss_name'] in bp_html and f'?preset={bp["preset_id"]}' in bp_html and len(bp_qs) == len(bp['faqs']), f'boss page {bp["slug"]} check failed')

    # Regression guards (2027-01-02 post-audit):
    # 1) Presets: no duplicate slugs, valid unit refs, and boss recruit presets never include the target boss itself
    u_slugs = {u['slug'] for u in ds['builder']['units']}
    boss_self_forbidden = {
        'route-2-1-moltres': 'moltres',
        'route-1-2-celebi': 'celebi',
        'route-1-4-zapdos': 'zapdos',
        'route-1-1-shaymin': 'shaymin',
        'route-1-3-lunala': 'lunala',
        'route-3-3-regigigas': 'regigigas',
        'route-5-1-tapu-koko': 'tapukoko',
    }
    for pr in ds['builder']['presets']:
        team = pr['team']
        _require(len(team) == len(set(team)), f'duplicate unit in preset {pr["id"]}')
        _require(all(s in u_slugs for s in team), f'unknown unit in preset {pr["id"]}')
        forb = boss_self_forbidden.get(pr['id'])
        if forb:
            _require(forb not in team, f'recruit preset {pr["id"]} must not include target boss {forb}')
    # 2) tools.js prototype safety, positional 6-slot share & explicit empty state markers
    tools_src = (ROOT / 'assets/pokepath/tools.js').read_text(encoding='utf-8')
    for tok in ('Object.create(null)', 'hasOwn(', '"empty"', 'return s || "-"'):
        _require(tok in tools_src, f'tools.js missing regression guard token: {tok}')
    # 3) All referenced icons exist on disk & all ?item= slugs exist in pokepath-items.json
    item_slugs = {x['slug'] for x in ds['items']['items']}
    def _scan_refs(obj, label):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ('icon', 'boss_icon') and isinstance(v, str):
                    _require((ROOT / v.lstrip('/')).is_file(), f'{label} missing icon {v}')
                elif k == 'href' and isinstance(v, str) and '/pokepath/items/?item=' in v:
                    isl = v.split('?item=', 1)[1].split('&', 1)[0].split('#', 1)[0]
                    _require(isl in item_slugs, f'{label} unknown ?item= slug: {isl}')
                else:
                    _scan_refs(v, label)
        elif isinstance(obj, list):
            for x in obj:
                _scan_refs(x, label)
    _scan_refs(ds['boss_guides'], 'boss_guides')
    _scan_refs(ds['gold'], 'gold')
    _scan_refs(ds['builder'], 'builder')

    print(
        f'SELF-TEST PASS: all datasets & regression guards passed '
        f'(items {n_it0}->{n_it1}, evo {n_ev0}->{n_ev1}, chal {n_ch0}->{n_ch1}, '
        f'sec {n_sc0}->{n_sc1}, boss {n_bs0}->{n_bs1}, sim {n_sim0}->{n_sim1}/{c_sim0}->{c_sim1}, '
        f'builder {n_tb0}->{n_tb1}, boss_pages={len(ds["boss_guides"]["boss_pages"])})'
    )


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    else:
        build()
