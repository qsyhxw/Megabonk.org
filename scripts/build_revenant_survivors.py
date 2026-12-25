"""Reviewed Revenant Survivors hub and 10 task pages (Patch 0.6.5, updated 25 December 2026).

Zero third-party dependencies (stdlib only).
- Manifest-driven navigation, breadcrumbs, related links, hub cards/groups/FAQ, footer,
  sitemap, SEO and NitroPay integrations via data/revenant-survivors-pages.json + register_page.py.
- Read-only Achievements DB script versioned by LF-normalized SHA-256 and registered in
  config/integrations.json in-place without touching unrelated sections.
"""
import hashlib
import json
import subprocess
import sys
from html import escape
from pathlib import Path

from live_versions import value, when
from revenant_pages_data import BASE, HUB, STORE, all_pages, ext_link, frame_img, load_achievements, load_media
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BUILT_DATE = '2026-12-25'


def lf_hash(rel_path):
    p = ROOT / rel_path
    if not p.exists():
        raise FileNotFoundError(f'Missing static asset: {p}')
    raw = p.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def button(url, label, secondary):
    cls = 'button secondary' if secondary else 'button'
    return f'<a class="{cls}" href="{url}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


HOME = {
    'slug': '', 'label': 'Overview', 'format': 'hub',
    'title': 'Revenant Survivors guide — start, progression and help',
    'description': 'Choose where to start in Revenant Survivors, move a Demo save into Early Access, plan retained upgrades and find version-specific help.',
    'image': 'boss',
    'alt': 'Revenant Survivors boss arena with red ground attack telegraphs',
}


def start_html():
    ach_total = len(load_achievements()['items'])
    return (
        '<p>Revenant Survivors is Mongma Studio’s single-player dark-fantasy horde-survival roguelite, released in Steam Early Access on November 9, 2026 ($11.99 USD base price) alongside a separate free Steam Demo.</p>'
        '<ul>'
        '<li><strong>New to the game?</strong> Follow the <a href="/revenant-survivors/beginners-guide/">beginners guide</a> for your first 30 minutes, 6 Specializations, Token Exchange, and Card Ban.</li>'
        '<li><strong>Checking platform or Steam Deck specs?</strong> See <a href="/revenant-survivors/platforms-steam-deck/">Platforms, Steam Deck FPS &amp; Editions</a> for PC hardware tables, the 0.2.9 Deck dev test (60 FPS typical / 38–49 crowded), 48 FPS default cap, and DLC bundles.</li>'
        f'<li><strong>Hunting bosses or achievements?</strong> Browse <a href="/revenant-survivors/worlds-bosses/">all 7 worlds &amp; bosses</a> and filter all <a href="/revenant-survivors/achievements/">{ach_total} Steam achievements</a>.</li>'
        '<li><strong>Returning from the Demo?</strong> Follow the <a href="/revenant-survivors/demo-save-transfer/">save-transfer sequence</a> on your Demo PC first so Steam Cloud syncs cleanly.</li>'
        '</ul>'
        '<p class="rv-start-links">' + button('https://store.steampowered.com/app/4693240/', 'Free Demo on Steam', False) + button(STORE, 'Full game on Steam', True) + '</p>'
    )


def versions_html():
    return (
        f'<p>The latest official Early Access update is Patch {value("revenant-steam")} ({when("revenant-steam")}; synced from Steam announcements). '
        'Patch 0.6.4 removed Tiers and made World 7 (Sanctum of the End) the gate to Hard 0 across all worlds; Patch 0.6.5 rebalanced Normal Mode Worlds 1–7, increased Hard Mode currency bonuses, and enabled Card Ban inside Journey of Evolution. '
        + ext_link(HUB, 'Official Steam announcements') + '</p>'
        '<p>Each page displays its patch label and last review date. Demo and Early Access builds carry separate version numbers, so match your installed edition before applying a troubleshooting step.</p>'
    )


def apply_dynamic_counts(m, ach_data):
    """Derive all achievement and hidden counts in the manifest from data/revenant-achievements.json."""
    total = len(ach_data['items'])
    hidden = sum(1 for x in ach_data['items'] if x['hidden'])
    m['footer']['tagline'] = (
        f'Beginners guide, characters, all 7 worlds, {total} Steam achievements, Mythic Forge progression, '
        'Steam Deck developer test notes and fixes for Mongma Studio’s dark-fantasy survivorslike.'
    )
    for c in m.get('cards', []):
        if c.get('href') == 'achievements/':
            c['label'] = f'{total} Achievements DB'
            c['blurb'] = f'Filterable list of all {total} Steam achievements and {hidden} hidden unlocks.'
    for u in m.get('updates', []):
        if u.get('slug') == 'achievements':
            u['text'] = (
                f'Added the filterable {total} Steam achievements database (including all {hidden} hidden unlocks), '
                'plus new guides for Beginners, Characters, 7 Worlds & Bosses, and Platforms & Steam Deck.'
            )
    for g in m.get('groups', []):
        if any(item[0] == 'achievements/' for item in g.get('items', [])):
            g['text'] = f'Full roster, 7-world boss progression and {total} Steam achievements.'
        for item in g.get('items', []):
            if item[0] == 'achievements/':
                item[1] = f'All {total} Steam achievements'
                item[2] = f'Search, filter by category & {hidden} hidden unlocks'
    for f in m.get('faq', []):
        if f.get('href') == 'characters/':
            f['a'] = (
                'Early Access includes 3 playable characters (Dark Knight, Banshee, and Witch of the West), '
                f'6 Specializations, 7 worlds (35 map terrains in the launch preview), and {total} Steam achievements.'
            )
    for p in m.get('pages', []):
        if p.get('slug') == 'achievements':
            p['title'] = f'Revenant Survivors Achievements: All {total} & Hidden'
    return m


def sync_manifest_file(ach_data):
    """Keep data/revenant-survivors-pages.json derived counts in sync and LF-normalized."""
    mp = ROOT / 'data/revenant-survivors-pages.json'
    raw = mp.read_bytes()
    m = json.loads(raw.decode('utf-8'))
    apply_dynamic_counts(m, ach_data)
    new_bytes = (json.dumps(m, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    if new_bytes != raw:
        mp.write_bytes(new_bytes)


def manifest(ach_data=None):
    m = json.loads((ROOT / 'data/revenant-survivors-pages.json').read_text(encoding='utf8'))
    if ach_data is not None:
        apply_dynamic_counts(m, ach_data)
    m['by'] = {p['slug']: p for p in m['pages']}
    return m


def hub(m):
    from hub_components import Hub
    return Hub(m, BASE, 'rv', '/assets/revenant-survivors', thumb_dir='')


def homepage():
    m = manifest()
    h = hub(m)
    media = load_media()
    bg = ''
    pv = m['preview']
    rows = [(a, b) for a, b in pv['rows']]
    figure = frame_img(media, HOME['image'], HOME['alt'])
    ach_total = len(load_achievements()['items'])
    hero = h.hero(
        kicker='Unofficial player guides · Patch 0.6.5',
        title='Revenant Survivors ',
        sub='guide — start, progression and help',
        deck=f'Beginners guide, all 3 characters, 7 worlds, {ach_total} Steam achievements, Mythic Forge progression, Hard Mode 0–10, and Steam Deck settings.',
        status=['PC Steam · Single-player', 'Early Access · Patch 0.6.5', f'{ach_total} Steam Achievements'],
        actions=[('Pick a guide ↓', '#guides', False), ('Start here', '/revenant-survivors/beginners-guide/', True)],
        bg_attr=bg,
    )
    cards = h.cards(heading='Pick the job you have right now', bg_attr=bg).replace(
        '<section class="rv-tasks"', '<section class="rv-tasks" data-hub-entries', 1
    )
    cheat = h.cheat(pv['title'], pv['intro'], rows, bg_attr=bg)
    start = (
        f'<section class="rv-band rv-start" id="start"><div class="rv-start-grid">'
        f'<div><h2>Choose your starting point</h2>{start_html()}</div>'
        f'<div>{figure}<div class="rv-start-note"><h3>Returning from the Demo</h3>'
        f'<p>Launch Early Access first on the PC that holds your Demo save, verify your imported progress, close the game, and let Steam Cloud finish syncing before switching PCs.</p>'
        f'<a href="{BASE}demo-save-transfer/">Follow the transfer steps →</a></div></div></div></section>'
    )
    versions = f'<section class="rv-band" id="versions"><h2>Current patch and edition checks</h2>{versions_html()}</section>'
    body = hero + cards + cheat + start + h.updates(bg_attr=bg) + h.groups(bg_attr=bg) + versions + h.faq(bg_attr=bg)
    return f'<main class="wrap" id="main">{body}</main>', h.faq_questions()


def og_image_for(page):
    key = page.get('image', 'boss')
    if key in ('boss', 'forge', 'tree', 'controls', 'battle'):
        return f'https://megabonk.org/assets/revenant-survivors/{key}-1920.webp'
    return f'https://megabonk.org/assets/revenant-survivors/frames/{key}.webp'


def shell(route, page, body_cls, extra_head, main, og_type='article', data_format=None):
    theme_v = lf_hash('assets/revenant-survivors/theme.css')
    og_img_tag = '' if route.endswith(('/about/', '/contact/')) else f'<meta property="og:image" content="{og_image_for(page)}">'
    fmt_attr = f' data-format="{escape(data_format)}"' if data_format else ''
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(page["title"])}</title>'
        f'<meta name="description" content="{escape(page["description"], quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:title" content="{escape(page["title"])}">'
        f'<meta property="og:description" content="{escape(page["description"], quote=True)}">'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'{og_img_tag}'
        f'<link rel="icon" href="/assets/revenant-survivors/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/revenant-survivors/favicon.svg">'
        f'<link rel="apple-touch-icon" href="/assets/revenant-survivors/icon-180.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/revenant-survivors/theme.css?v={theme_v}">'
        f'{extra_head}</head>'
        f'<body class="guide-layout rv-theme {body_cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}"><img src="/assets/revenant-survivors/logo.svg" width="36" height="36" alt="">Revenant Survivors</a>'
        f'<nav class="desktop-nav" aria-label="Revenant Survivors tasks"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Revenant Survivors tasks"></nav></details>'
        f'</div></header>{main}<footer class="footer"></footer></body></html>'
    )


def ads(html):
    """普通内容页继承站点 NitroPay 配置；信任页不放。"""
    tag = (
        '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
        'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
        'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
        '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
        '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
    )
    return html.replace('</head>', tag + '</head>', 1)


def sync_tools_integration():
    """Register the read-only Achievements DB script in config/integrations.json in-place, preserving EOL."""
    ip = ROOT / 'config/integrations.json'
    raw_bytes = ip.read_bytes()
    eol = '\r\n' if b'\r\n' in raw_bytes else '\n'
    data = json.loads(raw_bytes.decode('utf-8'))

    js_v = lf_hash('assets/revenant-survivors/achievements.js')
    entry = {
        'id': 'revenant-survivors-tools',
        'kind': 'local-script',
        'enabled': True,
        'authorization': '2026-12-25 RS-BUQUAN local read-only Steam achievements search, category filter, visibility filter and sort; zero network or storage.',
        'include': ['revenant-survivors/achievements/index.html'],
        'exclude': [],
        'checks': [
            {
                'tag': 'script',
                'attrs': {'src': f'/assets/revenant-survivors/achievements.js?v={js_v}'},
                'boolean_attrs': ['defer'],
                'location': 'head',
                'count': 1,
            }
        ],
    }

    # Update or append without perturbing existing order
    items = data['integrations']
    idx = next((i for i, x in enumerate(items) if x.get('id') == entry['id']), None)
    if idx is None:
        items.append(entry)
    else:
        items[idx] = entry

    new_text = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    new_bytes = new_text.replace('\n', eol).encode('utf-8')
    if new_bytes != raw_bytes:
        ip.write_bytes(new_bytes)


def sync_pages_list(slugs):
    """Append any missing Revenant Survivors URLs to pages_list.txt preserving original CRLF/LF."""
    pl = ROOT / 'pages_list.txt'
    raw = pl.read_bytes()
    eol = b'\r\n' if b'\r\n' in raw else b'\n'
    text = raw.decode('utf-8')
    add_lines = []
    for s in slugs:
        url = f'https://megabonk.org{BASE}{s}/' if s else f'https://megabonk.org{BASE}'
        if url not in text:
            add_lines.append(url)
    if add_lines:
        suffix = b'' if raw.endswith(eol) else eol
        chunk = suffix + eol.join(x.encode('utf-8') for x in add_lines) + eol
        pl.write_bytes(raw + chunk)


def register_seo(questions):
    """首页 FAQ 登记到 data/game-seo.json（可见问答与 FAQPage 同源），遵循仓库 .gitattributes LF 约定。"""
    f = ROOT / 'data/game-seo.json'
    raw = f.read_bytes()
    d = json.loads(raw.decode('utf-8'))
    d['pages']['revenant-survivors/index.html'] = {
        'questions': list(questions),
        'faq_review': 'Hub FAQ from data/revenant-survivors-pages.json (v3.108 F9); visible answers and FAQPage share one source (2026-12-25).',
        'language_review': 'No equivalent language page identified; do not map unrelated topics.',
        'reviewed_candidates': list(questions),
    }
    new_bytes = (json.dumps(d, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if new_bytes != raw:
        f.write_bytes(new_bytes)


def privacy():
    """站级隐私页保留并刷新 #revenant-survivors 一节（02 §5.1），保持原换行。"""
    f = ROOT / 'privacy-policy.html'
    raw = f.read_bytes()
    s = raw.decode('utf-8')
    new_section = (
        '<h2 id="revenant-survivors">Revenant Survivors guides</h2>'
        '<p>Reviewed 25 December 2026. These pages host no game client, account or save and embed no third-party game window. '
        'The Achievements filter runs locally in your browser without browser storage or its own network calls; typing in the search box stays in memory and does not modify the URL, '
        'while pre-filtered category, visibility, or achievement deep links use standard URL parameters covered by the site-wide analytics described above. '
        'Steam, Steam Community and developer links open the destination site in a new tab only when you click them, and that site applies its own privacy practices. '
        'Ordinary guide pages inherit this site’s existing NitroPay advertising and site-wide analytics described here; About and Contact carry no advertising. '
        'Cloudflare hosting and possible performance measurement are described above.</p>'
    )
    import re
    pat = re.compile(r'<h2 id="revenant-survivors">.*?</h2><p>.*?</p>', re.S)
    if pat.search(s):
        updated, n = pat.subn(new_section, s, count=1)
        if n != 1:
            raise RuntimeError('privacy-policy.html: failed to update #revenant-survivors section')
    else:
        marker = '<h2 id="midgard-survivors">'
        if marker not in s:
            raise RuntimeError('privacy-policy.html: marker section not found')
        updated = s.replace(marker, new_section + marker, 1)
    out_bytes = updated.encode('utf-8')
    if out_bytes != raw:
        f.write_bytes(out_bytes)


def build():
    ach_data = load_achievements()
    sync_manifest_file(ach_data)
    pages = all_pages(ach_data=ach_data)
    questions = {}
    hub_v = lf_hash('assets/revenant-survivors/hub.css')
    for page in [HOME] + pages:
        route = BASE + (page['slug'] + '/' if page['slug'] else '')
        fmt = page.get('format', 'other')
        if page is HOME:
            main, questions = homepage()
            register_seo(questions)
            extra_head = f'<link rel="stylesheet" href="/assets/revenant-survivors/hub.css?v={hub_v}">'
            html = shell(route, page, 'rv-hub', extra_head, main, og_type='website', data_format=fmt)
        else:
            extra_head = ''
            if page.get('extra_js'):
                js_rel = f'assets/revenant-survivors/{page["extra_js"]}'
                js_v = lf_hash(js_rel)
                extra_head = f'<script defer src="/{js_rel}?v={js_v}"></script>'
            show_toc = len(page['sections']) >= 4
            toc_html = (
                '<nav class="toc" aria-label="On this page">'
                + ''.join(f'<a href="#{key}">{escape(title)}</a>' for key, title, _ in page['sections'])
                + '</nav>'
            ) if show_toc else ''
            first_screen = page.get('first_screen_html', '')
            sections_html = ''.join(f'<section id="{key}"><h2>{escape(title)}</h2>{text}</section>' for key, title, text in page['sections'])
            patch_str = f' · Patch {page["patch"]}' if page.get('patch') else ''
            main = (
                f'<main class="wrap" id="main">'
                f'<header class="article-head" id="guide">'
                f'<p class="eyebrow">Revenant Survivors · {escape(page["label"])}</p>'
                f'<h1>{escape(page["title"])}</h1>'
                f'<p class="answer">{page["answer"]}</p>'
                f'<p class="byline">Megabonk.org · Updated {escape(page.get("checked", "25 December 2026"))}{escape(patch_str)}</p>'
                f'</header>'
                f'<div class="article-layout">{toc_html}'
                f'<article class="prose">{first_screen}{sections_html}'
                f'<p><a href="#guide">Back to top</a></p></article></div></main>'
            )
            html = shell(route, page, 'rv-guide', extra_head, main, data_format=fmt)
        html = ads(html)
        target = ROOT / route.strip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        write_html(target, html, encoding='utf8')

    from revenant_trust import build as build_trust
    build_trust(shell)
    privacy()

    # Sync navigation, breadcrumbs, related links, footer, sitemap, content-dates, game-seo, NitroPay integrations
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'revenant-survivors', '--sync-dates'],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    sync_tools_integration()
    register_seo(questions)
    sync_pages_list([''] + [p['slug'] for p in pages] + ['about', 'contact'])

    from game_seo import edit as seo_edit
    for fp in (ROOT / 'revenant-survivors').rglob('index.html'):
        t0 = fp.read_text(encoding='utf8')
        n0 = seo_edit(fp, t0)
        if n0 != t0:
            fp.write_text(n0, encoding='utf8', newline='\n')
    print(f'Built Revenant Survivors home, {len(pages)} task pages and About/Contact')


def self_test():
    """Verify dynamic counts, 4-axis mutations (drop, hidden, category, world pct) and zero empty cells without modifying disk."""
    import copy
    ach_data = load_achievements()
    media = load_media()
    pages = all_pages(ach_data=ach_data, media=media)
    ach_page = next(p for p in pages if p['slug'] == 'achievements')
    worlds_page = next(p for p in pages if p['slug'] == 'worlds-bosses')
    total = len(ach_data['items'])
    hidden = sum(1 for x in ach_data['items'] if x['hidden'])
    worlds_cnt = sum(1 for x in ach_data['items'] if x['category'] == 'worlds')

    if str(total) not in ach_page['title'] or str(total) not in ach_page['description']:
        raise RuntimeError(f'Achievement total {total} missing from title/description')
    if f'Showing {total} of {total} achievements' not in ach_page['first_screen_html']:
        raise RuntimeError('Achievement count header mismatch')
    if f'Hidden only ({hidden})' not in ach_page['first_screen_html']:
        raise RuntimeError('Hidden count option mismatch')
    if f'Worlds &amp; Hard Mode ({worlds_cnt})' not in ach_page['first_screen_html']:
        raise RuntimeError('Category count option mismatch')
    if '<td></td>' in ach_page['first_screen_html']:
        raise RuntimeError('Empty <td></td> found in achievements table')

    # Mutation 1: drop 1 achievement -> total adjusts across achievements page & manifest cards/FAQ
    m1_data = copy.deepcopy(ach_data)
    m1_data['items'].pop()
    m1_pages = all_pages(ach_data=m1_data, media=media)
    m1_ach = next(p for p in m1_pages if p['slug'] == 'achievements')
    m1_man = manifest(ach_data=m1_data)
    if f'All {total - 1}' not in m1_ach['title'] or f'Showing {total - 1} of {total - 1}' not in m1_ach['first_screen_html']:
        raise RuntimeError('Mutation 1 failed: achievements total did not adjust')
    if not any(c['label'] == f'{total - 1} Achievements DB' for c in m1_man['cards']):
        raise RuntimeError('Mutation 1 failed: hub card total did not adjust')
    if not any(f'{total - 1} Steam achievements' in g['text'] for g in m1_man['groups']):
        raise RuntimeError('Mutation 1 failed: hub group text total did not adjust')

    # Mutation 2: flip hidden flag on first non-hidden item -> hidden count +1 across page & manifest
    m2_data = copy.deepcopy(ach_data)
    target_vis = next(x for x in m2_data['items'] if not x['hidden'])
    target_vis['hidden'] = True
    m2_ach = next(p for p in all_pages(ach_data=m2_data, media=media) if p['slug'] == 'achievements')
    m2_man = manifest(ach_data=m2_data)
    if f'Hidden only ({hidden + 1})' not in m2_ach['first_screen_html']:
        raise RuntimeError('Mutation 2 failed: hidden count did not increment')
    if not any(f'{hidden + 1} hidden unlocks' in c['blurb'] for c in m2_man['cards']):
        raise RuntimeError('Mutation 2 failed: hub card hidden count did not increment')

    # Mutation 3: change category of one worlds item -> worlds category count -1
    m3_data = copy.deepcopy(ach_data)
    target_w = next(x for x in m3_data['items'] if x['category'] == 'worlds')
    target_w['category'] = 'combat'
    m3_ach = next(p for p in all_pages(ach_data=m3_data, media=media) if p['slug'] == 'achievements')
    if f'Worlds &amp; Hard Mode ({worlds_cnt - 1})' not in m3_ach['first_screen_html']:
        raise RuntimeError('Mutation 3 failed: worlds category count did not decrement')

    # Mutation 4: change ACH_FIRST_CLEAR percent -> worlds-bosses table updates dynamically
    m4_data = copy.deepcopy(ach_data)
    next(x for x in m4_data['items'] if x['api_name'] == 'ACH_FIRST_CLEAR')['percent'] = 77.7
    m4_worlds = next(p for p in all_pages(ach_data=m4_data, media=media) if p['slug'] == 'worlds-bosses')
    if '77.7%' not in m4_worlds['first_screen_html'] or '77.7%' in worlds_page['first_screen_html']:
        raise RuntimeError('Mutation 4 failed: world clear % did not derive dynamically')

    print(f'SELF_TEST PASS: {len(pages)} task pages, {total} achievements ({hidden} hidden), 4-axis mutations OK')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    else:
        build()
