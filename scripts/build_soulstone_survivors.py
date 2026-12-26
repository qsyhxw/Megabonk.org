"""Rebuild the Soulstone Survivors section without editing old metadata."""
from site_analytics import write_html
from pathlib import Path
from html import escape
import json, re
from soulstone_survivors_content import P, PAGES, S, para, table
from soulstone_pages_data import CARD_NAMES, HOME_DATE, CHECKED, UPDATES, GROUPS, FAQ, FAQ_QUESTIONS
from soulstone_buquan_pages import NEW_PAGES

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://megabonk.org'
A = '/assets/soulstone-survivors/'
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
FILTER_JS = f'<script src="{A}filter.js" defer></script>'
NAV = [('Start here', P + 'beginners-guide/'), ('Builds', P + 'builds/'), ('Tier List', P + 'tier-list/'), ('Characters', P + 'characters/'), ('Titan Hunt', P + 'titan-hunt/'), ('More games', '/#more-games')]

FORMATS = {p['slug'] + '/': p.get('format', 'other') for p in PAGES}
for np in NEW_PAGES:
    FORMATS[np['slug'] + '/'] = np.get('format', 'other')


def ext(u, label):
    return f'<a href="{escape(u, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


MEDIA = json.loads((ROOT / 'data/soulstone-media.json').read_text(encoding='utf8'))


CAPTIONS = {
    'snow': 'Winter-map overview; the activated sigil is not shown.',
    'coop': 'Author demo: game 1.5d2 / co-op mod 0.9.2.',
}


def figure(key, ru=False):
    m = MEDIA[key]
    stem = m['stem']
    sizes = m['sizes']
    w = max(sizes)
    h = round(m['height'] * w / m['width'])
    alt = m['alt']
    cap = f'<figcaption>{CAPTIONS[key]}</figcaption>' if key in CAPTIONS else ''
    return (
        f'<figure class="game-image" data-game-image="ss-{key}">'
        f'<a href="{stem}-{w}.webp" target="_blank" rel="noopener" aria-label="Open full image">'
        f'<img src="{stem}-{min(sizes)}.webp" srcset="'
        + ', '.join(f'{stem}-{n}.webp {n}w' for n in sizes)
        + f'" sizes="(max-width:800px) calc(100vw - 40px), 900px" width="{w}" height="{h}" alt="{escape(alt, quote=True)}" loading="eager">'
        f'</a>{cap}</figure>'
    )


def shell(route, title, desc, body, image=None, lang='en', error=False, ordinary=True, filter_js=False):
    """全站外壳：theme.css 全部页面，hub.css 仅首页；导航/页脚由 register_page.py 按页面清单覆盖。"""
    nav = ''.join(f'<a href="{u}"' + (' aria-current="page"' if u == route else '') + f'>{t}</a>' for t, u in NAV)
    hub = route == P
    alts = ''
    if route in [P + 'builds/', P + 'ru/builds/']:
        alts = f'<link rel="alternate" hreflang="en" href="{BASE + P}builds/"><link rel="alternate" hreflang="ru" href="{BASE + P}ru/builds/">'
    og = f'<meta property="og:image" content="{BASE + MEDIA[image]["stem"]}-{max(MEDIA[image]["sizes"])}.webp">' if image else ''
    fmt = FORMATS.get(route[len(P):]) if route.startswith(P) else None
    if hub:
        fmt = 'hub'
    fmt = f' data-format="{fmt}"' if (fmt and ordinary and not error) else ''
    extra_js = FILTER_JS if filter_js else ''
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title><meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="{BASE + route}">{alts}'
        f'{"<meta name=\"robots\" content=\"noindex,follow\">" if error else (AD if ordinary else "")}'
        f'<meta property="og:type" content="{"website" if hub else "article"}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}"><meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{BASE + route}">{og}'
        f'<link rel="icon" href="{A}favicon.ico"><link rel="apple-touch-icon" href="{A}apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="{A}theme.css">'
        f'{f"<link rel=\"stylesheet\" href=\"{A}hub.css\">" if hub else ""}{extra_js}</head>'
        f'<body class="ss-theme guide-layout {"ss-hub" if hub else "ss-guide"}" data-v320="1"{fmt}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap"><a class="brand" href="{P}"><img src="{A}logo.svg" alt="" width="44" height="44">'
        f'<span>Soulstone Survivors<small>Builds · Tier List · Runes</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu ☰</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details></div></header>'
        f'<main class="wrap" id="main">{body}</main><footer class="site-footer"></footer></body></html>'
    )


def article(p):
    ru = p.get('lang') == 'ru'
    toc_html = ''
    if len(p['sections']) >= 4:
        toc_html = (
            '<aside class="toc" aria-label="On this page"><strong>'
            + ('На этой странице' if ru else 'On this page')
            + '</strong>'
            + ''.join(f'<a href="#{s[0]}">{s[1]}</a>' for s in p['sections'])
            + '</aside>'
        )
    upd_en = p.get('updated_label', '4 December 2026')
    meta_txt = 'Редакция Megabonk.org · Обновлено 4 декабря 2026 · Патч 1.0+' if ru else f'Megabonk.org · Updated {upd_en} · Patch 1.0+'
    lead_extra = p.get('lead_extra', '')
    body = (
        f'<header class="article-head" id="guide"><span class="tag">Soulstone Survivors guide</span>'
        f'<h1>{p["h1"]}</h1><p class="meta">{meta_txt}</p>'
        f'<div class="answer"><p>{p["answer"]}</p></div>{lead_extra}</header>'
        f'<div class="article-layout">{toc_html}<article class="prose">'
    )
    for i, s in enumerate(p['sections']):
        body += f'<section id="{s[0]}"><h2>{s[1]}</h2>' + ''.join(s[2:]) + '</section>'
        if i == 0:
            body += figure(p['image'], ru)
    if p['slug'] == 'ru/builds':
        body += f'<p class="lang-switch"><a href="{P}builds/" lang="en">English build guide →</a> · <a href="{P}" lang="en">Soulstone Survivors guide home →</a></p>'
    return shell(P + p['slug'] + '/', p['title'], p['desc'], body + '</article></div>', p['image'], p.get('lang', 'en'))


def home():
    """F9 专区首页：状态行 → 任务卡 → 数据预览 + 最新更新 → 分组入口 → 简介 → FAQ。任务卡读 data/soulstone-survivors-pages.json 的 card 排序。"""
    manifest = json.loads((ROOT / 'data/soulstone-survivors-pages.json').read_text(encoding='utf8'))
    cards = sorted((x for x in manifest['pages'] if x.get('card')), key=lambda x: x['card'])
    task_cards = ''.join(
        f'<li class="task-card"><img src="{A}images/{x["thumb"]}-480.webp" width="480" height="270" alt="" loading="lazy">'
        f'<div class="body"><h3><a href="{P}{x["slug"]}/"'
        + (' lang="ru"' if x['slug'].startswith('ru/') else '')
        + f'>{escape(CARD_NAMES[x["slug"]])}</a></h3><p'
        + (' lang="ru"' if x['slug'].startswith('ru/') else '')
        + f'>{escape(x["blurb"])}</p></div></li>'
        for x in cards
    )
    plus = '<span class="plus">+</span>'
    preview_rows = [
        ('S-Tier Picks', f'<a href="{P}tier-list/">Arcane Weaver {plus} Elementalist {plus} Pyromancer {plus} Death Knight</a>'),
        ('Necromancer 1.0+', f'<a href="{P}builds/necromancer/">Arcane Beam {plus} Magic Missiles {plus} Murder of Crows {plus} Chaos Golem</a>'),
        ('Monkey King 1.0+', f'<a href="{P}builds/monkey-king/">Gunpowder Strike {plus} Bomb Barrage {plus} Whirling Defense</a>'),
        ('Portals Timer', f'<a href="{P}portals/">Red Portal &lt;13 min (Overlord) · Yellow Portal &lt;15 min (Endless)</a>'),
    ]
    recipes = ''.join(f'<tr><th scope="row">{h}</th><td>{d}</td></tr>' for h, d in preview_rows)
    hero = (
        f'<header class="hero" id="guide"><div><span class="eyebrow">Unofficial player guide</span>'
        f'<h1>Soulstone Survivors Guide</h1><p class="subtitle">Builds, Tier List, Runes &amp; Titan Hunt</p>'
        f'<p class="lead">Rank all 23 Void Hunters, filter 83 runes and 72 Titan Hunt powers, copy 1.0+ builds, and check every portal and unlock condition.</p>'
        f'<div class="actions"><a class="button" href="{P}tier-list/">Open Tier List →</a>'
        f'<a class="button secondary" href="{P}builds/">Browse 1.0+ Builds</a></div>'
        f'<nav class="quick" aria-label="Most opened guides"><span>Most opened</span>'
        f'<a href="{P}tier-list/">Tier List</a><a href="{P}characters/">23 Characters</a>'
        f'<a href="{P}runes/">83 Runes</a><a href="{P}titan-hunt/">Titan Hunt</a><a href="{P}builds/">Builds</a></nav>'
        f'<ul class="status" aria-label="Game status"><li>Platforms<b>PC · PS5 · Xbox (Switch 2)</b></li>'
        f'<li>Players<b>Solo · Co-op H2 2027</b></li><li>Release<b>1.0+ · 23 Characters</b></li>'
        f'<li>Updated<b>{CHECKED}</b></li><li class="unofficial">Status<b>Unofficial fan guide</b></li></ul></div>'
        f'<div class="hero-visual">' + figure('combat') + '</div></header>'
    )
    tasks = f'<section class="section" id="guides"><div class="section-head"><h2>Pick your task</h2><p>Every card opens a full 1.0+ guide or searchable database.</p></div><ul class="task-grid">{task_cards}</ul></section>'
    upd = ''.join(f'<li><time>{d}</time><span>{escape(x)} <a href="{P}{u}">{escape(l)} →</a></span></li>' for d, x, u, l in UPDATES)
    duo = (
        f'<section class="section" id="updates"><div class="duo">'
        f'<div class="panel"><h2>Meta picks at a glance</h2><p>Quick answers from the 1.0+ tier list, builds, and portal timers.</p>'
        f'<table class="recipes"><tbody>{recipes}</tbody></table><a class="more" href="{P}builds/">Open all builds →</a></div>'
        f'<div class="panel"><h2>Latest updates</h2><ul class="updates">{upd}</ul></div></div></section>'
    )
    grp = ''.join(
        f'<div class="hub-group"><h3>{t}</h3><p>{d}</p>'
        + ''.join(
            f'<a class="row" href="{P}{s}/"' + (' lang="ru"' if s.startswith('ru/') else '') + f'>{escape(n)} <span>{escape(w)}</span></a>'
            for s, n, w in rows
        )
        + '</div>'
        for t, d, rows in GROUPS
    )
    allguides = f'<section class="section" id="all-guides"><div class="section-head"><h2>All guides by task</h2></div><div class="groups">{grp}</div></section>'
    about = (
        f'<section class="section" id="platforms"><div class="about-game"><div><h2>About the game</h2>'
        f'<p>Soulstone Survivors is a 3D horde-survival action roguelite by Game Smithing Limited. Steam App 2066020 left Early Access on 17 June 2025 with 23 playable Void Hunters, Titan Hunt, Unholy Cathedral, and Relic Artifact Powers across Windows, macOS, and Linux, alongside PS5 and Xbox Series releases. On 24 December 2026, the official 2027 roadmap outlined an Early 2027 QoL/balance update and Switch 2 version, a mid-2027 DLC plus free progression system overhaul, and official co-op multiplayer in the second half of 2027.</p>'
        f'<p>Official pages: ' + ext(S['store'][0], 'Steam') + ' · ' + ext(S['official'][0], 'Official site') + '.</p></div>'
        f'<div><h2>How to use this guide</h2><p>Start with the <a href="{P}characters/">23-character unlock database</a> and <a href="{P}runes/">83-rune filter</a> to plan your Runic Power, then pick a <a href="{P}tier-list/">tier-list</a> hero and follow a <a href="{P}builds/">1.0+ build</a> into Overlord or <a href="{P}titan-hunt/">Titan Hunt</a>.</p></div></div></section>'
    )
    faq_html = (
        '<section class="section" id="faq"><div class="section-head"><h2>Common questions</h2></div><div class="faq">'
        + ''.join(
            f'<details><summary>{escape(q)}</summary><p>{escape(a)} <a href="{P}{u}"'
            + (' lang="ru"' if u.startswith('ru/') else '')
            + f'>{escape(l)} →</a></p></details>'
            for q, a, u, l in FAQ
        )
        + '</div></section>'
    )
    body = hero + tasks + duo + allguides + about + faq_html
    return shell(
        P,
        'Soulstone Survivors Guides: Builds, Co-op & Progress',
        'Choose a Soulstone Survivors guide for builds, Barbarian routes, progression, co-op mods and the Bumble crystal order. Independent, source-based help.',
        body,
        'combat',
    )


def xl(u, label):
    return f'<a href="{escape(u, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def trust(slug, title, desc, paras_):
    return shell(
        P + slug + '/',
        title + ' | Soulstone Survivors',
        desc,
        f'<article class="legal" id="guide"><p class="crumbs"><a href="{P}">Soulstone Survivors guide</a></p><h1>{title}</h1><p class="meta">Reviewed {HOME_DATE}</p>{paras_}<p><a href="{P}">Back to the Soulstone Survivors guide →</a></p></article>',
        ordinary=False,
    )


def build():
    # 0. Sync home FAQPage JSON-LD list in data/game-seo.json before write_html runs edit_seo
    gseo_path = ROOT / 'data' / 'game-seo.json'
    if gseo_path.exists():
        raw_gseo = gseo_path.read_bytes().decode('utf-8')
        eol = '\r\n' if '\r\n' in raw_gseo else '\n'
        gseo = json.loads(raw_gseo)
        COOP_FAQS = [
            'Does Soulstone Survivors have official multiplayer or crossplay?',
            'Can you play Soulstone Survivors couch co-op or split-screen?',
            'Which co-op mod works on the current Steam version?',
        ]
        COOP_REVIEWED = ['Which route fits your group?'] + COOP_FAQS
        BEG_REVIEWED = ['Can You Beat the Tutorial Boss? (Corrupted Arcane Weaver)']
        changed_gseo = False
        home_entry = gseo.setdefault('pages', {}).setdefault('soulstone-survivors/index.html', {})
        if home_entry.get('questions') != FAQ_QUESTIONS or home_entry.get('reviewed_candidates') != FAQ_QUESTIONS:
            home_entry['questions'] = list(FAQ_QUESTIONS)
            home_entry['reviewed_candidates'] = list(FAQ_QUESTIONS)
            home_entry['faq_review'] = 'Updated 2026-12-26: 9 visible hub FAQs synced with Soulstone Survivors 1.0+ guides.'
            changed_gseo = True
        coop_entry = gseo.setdefault('pages', {}).setdefault('soulstone-survivors/co-op/index.html', {})
        if coop_entry.get('questions') != COOP_FAQS or coop_entry.get('reviewed_candidates') != COOP_REVIEWED:
            coop_entry['questions'] = list(COOP_FAQS)
            coop_entry['reviewed_candidates'] = list(COOP_REVIEWED)
            coop_entry['faq_review'] = 'Updated 2026-12-26: 3 visible #faq questions covering official H2 2027 multiplayer, crossplay, couch co-op, and v1.12.0.'
            changed_gseo = True
        beg_entry = gseo.setdefault('pages', {}).setdefault('soulstone-survivors/beginners-guide/index.html', {})
        if beg_entry.get('reviewed_candidates') != BEG_REVIEWED:
            beg_entry['questions'] = []
            beg_entry['reviewed_candidates'] = list(BEG_REVIEWED)
            beg_entry['faq_review'] = 'Updated 2026-12-26: reviewed #tutorial-boss H2 question; kept out of FAQPage schema (no #faq section).'
            changed_gseo = True
        if changed_gseo:
            gseo_path.write_bytes((json.dumps(gseo, ensure_ascii=False, indent=2) + '\n').replace('\n', eol).encode('utf-8'))
    # 1. Existing 7 pages
    for p in PAGES:
        f = ROOT / (P + p['slug']).lstrip('/') / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        write_html(f, article(p), encoding='utf8')
    # 2. New 8 pages
    for np in NEW_PAGES:
        f = ROOT / (P + np['slug']).lstrip('/') / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        html_out = shell(
            P + np['slug'] + '/',
            np['title'],
            np['desc'],
            np['builder'](),
            np['image'],
            filter_js=bool(np.get('filter_js')),
        )
        write_html(f, html_out, encoding='utf8')
    # 3. Hub home
    write_html(ROOT / P.lstrip('/') / 'index.html', home(), encoding='utf8')
    # 4. Trust pages & 404
    contact_mail = '<a href="mailto:contact@megabonk.org?subject=%5BMegabonk.org%5D%20Website%20feedback">contact@megabonk.org</a>'
    (ROOT / P.lstrip('/') / 'about').mkdir(exist_ok=True)
    write_html(
        ROOT / P.lstrip('/') / 'about' / 'index.html',
        trust(
            'about',
            'About the Soulstone Survivors guides',
            'Who writes the unofficial Soulstone Survivors guides, which sources they use and how to report a correction.',
            para('This is an unofficial guide section for players of Soulstone Survivors, written by the Megabonk.org editors. It is not made by Game Smithing Limited and it is not game support.')
            + para('Our databases and build guides cross-check the Steam release (App 2066020, 1.0+), the official Soulstone Survivors website, community wiki tables for characters, runes, portals and Titan Hunt powers, and mod author READMEs for Windows co-op plugins.')
            + para('Covered here: all 23 characters and unlocks, the 1.0+ character tier list, 83 searchable runes and 10 Runic Power achievements, 72 Titan Hunt powers, portals, Artifact Power, Barbarian/Necromancer/Monkey King builds, Windows co-op mods, and the Bumble winter crystal order. To report a correction, send the page URL and details through the <a href="/soulstone-survivors/contact/">contact page</a>. Game names and artwork belong to their respective owners.'),
        ),
        encoding='utf8',
    )
    (ROOT / P.lstrip('/') / 'contact').mkdir(exist_ok=True)
    write_html(
        ROOT / P.lstrip('/') / 'contact' / 'index.html',
        trust(
            'contact',
            'Contact the Soulstone Survivors guide editors',
            'How to report an outdated mod version, wrong skill name or broken link in the Soulstone Survivors guides.',
            para(f'Found an outdated rune value, a wrong unlock condition, a changed mod version, or a dead link? Email {contact_mail} with the page URL, your game version, and a short description of what changed.')
            + para('Please do not send passwords, purchase keys, or save files. For purchase or account problems use the support link on the store where you bought the game; for a mod bug, use that mod author’s issue tracker. ' + xl(S['store'][0], 'Steam · Soulstone Survivors store')),
        ),
        encoding='utf8',
    )
    write_html(
        ROOT / P.lstrip('/') / '404.html',
        shell(
            P + '404',
            'Page not found | Soulstone Survivors Guides',
            'Find an independent Soulstone Survivors task guide.',
            f'<article class="legal"><h1>That route ends here.</h1><p>This guide page was not found.</p><a class="button" href="{P}">Back to the Soulstone Survivors guide</a></article>',
            error=True,
            ordinary=False,
        ),
        encoding='utf8',
    )
    # 5. Sync manifest, nav, breadcrumbs, related, footer, sitemap, content-dates, game-seo, integrations
    import subprocess, sys
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'soulstone-survivors'], check=True)

    # 6. Keep home FAQPage JSON-LD synced with FAQ_QUESTIONS
    gseo_path = ROOT / 'data' / 'game-seo.json'
    if gseo_path.exists():
        raw_gseo_bytes = gseo_path.read_bytes()
        eol = '\r\n' if b'\r\n' in raw_gseo_bytes else '\n'
        gseo = json.loads(raw_gseo_bytes.decode('utf-8'))
        home_entry = gseo.setdefault('pages', {}).setdefault('soulstone-survivors/index.html', {})
        if home_entry.get('questions') != FAQ_QUESTIONS:
            home_entry['questions'] = list(FAQ_QUESTIONS)
            home_entry['reviewed_candidates'] = list(FAQ_QUESTIONS)
            home_entry['faq_review'] = 'Updated 2026-12-26: 9 visible hub FAQs synced with Soulstone Survivors 1.0+ guides.'
            gseo_path.write_text((json.dumps(gseo, ensure_ascii=False, indent=2) + '\n').replace('\n', eol), encoding='utf-8', newline='')

    # 7. Run game_seo edit so FAQ/Breadcrumb order is deterministic
    from game_seo import edit as edit_seo
    all_slugs = [p['slug'] for p in PAGES] + [np['slug'] for np in NEW_PAGES]
    files = [ROOT / (P + s).lstrip('/') / 'index.html' for s in all_slugs] + [
        ROOT / P.lstrip('/') / 'index.html',
        ROOT / P.lstrip('/') / 'about' / 'index.html',
        ROOT / P.lstrip('/') / 'contact' / 'index.html',
    ]
    for f in files:
        t0 = f.read_text(encoding='utf8')
        t1 = edit_seo(f, t0)
        if t1 != t0:
            f.write_text(t1, encoding='utf8', newline='\n')

    # 8. Sync 404 nav & footer
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import register_page as rp
    m = rp.load(ROOT, 'soulstone-survivors')
    f404 = ROOT / P.lstrip('/') / '404.html'
    t = f404.read_text(encoding='utf8')
    nav = rp.nav_html(m, '__404__')
    t = re.sub(r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)', lambda x: x[1] + nav + x[2], t, flags=re.S)
    t = re.sub(r'<footer class="site-footer"[^>]*>.*?</footer>', lambda x: rp.footer_html(m), t, count=1, flags=re.S)
    write_html(f404, t, encoding='utf8')
    print(f'Built {len(PAGES) + len(NEW_PAGES)} ordinary pages + home, 2 trust pages and scoped 404.')


if __name__ == '__main__':
    build()
