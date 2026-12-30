"""Midgard Survivors hub home (SOP v3.142, 08 F9): status line, quick ?param= action bar, task cards, download table, updates, grouped entries, FAQ.

Cards, groups, updates and FAQ come from data/midgard-survivors-pages.json (02 §2.6); nav, breadcrumbs and
footer are filled afterwards by register_page.py. H1, title and description of the original home are kept
(00 §5A: the page has stable clicks)."""
import json
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
P = '/midgard-survivors/'

ICONS = {
    'download': '<path d="M12 4v10m0 0-4-4m4 4 4-4M5 19h14"/>',
    'play': '<path d="M8 5.5v13l11-6.5z"/>',
    'phone': '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M11 18h2"/>',
    'laptop': '<rect x="5" y="5" width="14" height="10" rx="1.5"/><path d="M3 19h18"/>',
    'shield': '<path d="M12 3 5 6v5c0 4.5 3 7.7 7 10 4-2.3 7-5.5 7-10V6z"/>',
    'users': '<circle cx="9" cy="9" r="3"/><path d="M3.5 19c.5-3 2.8-5 5.5-5s5 2 5.5 5"/><circle cx="17" cy="10" r="2.3"/><path d="M16 14.2c2.6.2 4.2 1.9 4.6 4.3"/>',
    'search': '<circle cx="11" cy="11" r="6"/><path d="m16 16 4.5 4.5"/>',
    'sword': '<path d="M14.5 4.5 19.5 4.5 19.5 9.5 10 19 5 14 14.5 4.5z"/><path d="M4 20l3.5-3.5M8.5 10.5l5 5"/>',
    'tower': '<path d="M7 20V8l5-4 5 4v12"/><path d="M5 20h14M10 20v-5h4v5M10 10h4"/>',
    'sliders': '<path d="M4 7h16M4 12h16M4 17h16"/><circle cx="9" cy="7" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="11" cy="17" r="2"/>',
    'flame': '<path d="M12 3c2.5 3 5 5.4 5 9a5 5 0 1 1-10 0c0-2.1 1-3.8 2.2-5.1.3 1.4 1.1 2.2 2.1 2.5C11 7.2 11.4 5 12 3z"/>',
    'star': '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9z"/>',
    'skull': '<circle cx="12" cy="10" r="6.5"/><path d="M9.2 16v3h5.6v-3M9.5 10h.1M14.5 10h.1M12 12.5v1.5"/>',
}


def manifest():
    m = json.loads((ROOT / 'data/midgard-survivors-pages.json').read_text(encoding='utf8'))
    m['by'] = {p['slug']: p for p in m['pages']}
    return m


def href(slug):
    return P + (slug + '/' if slug else '')


def compose(main):
    """Rebuild the children of <main> from the article-style home; returns nothing (mutates the soup)."""
    m = manifest()
    figure = main.select_one('figure').extract()
    if figure.a:
        figure.a.unwrap()
    figure.img.attrs.pop('loading', None)
    figure.img['fetchpriority'] = 'high'
    figure['class'] = ['game-image']
    secs = {k: main.select_one('#' + k).extract() for k in ('download', 'safe', 'start', 'identity') if main.select_one('#' + k)}
    answer = main.select_one('.answer p').decode_contents()
    title = main.select_one('h1').decode_contents()

    cards = ''
    for c in m['hub_cards']:
        link = c.get('href') or href(c['slug'])
        cards += (f'<a class="mg-card{" wide" if c.get("wide") else ""}" href="{link}"><span class="mg-ico" aria-hidden="true">'
                  f'<svg viewBox="0 0 24 24">{ICONS[c["icon"]]}</svg></span><strong>{escape(c["title"])}</strong>'
                  f'<span class="mg-text">{escape(c["blurb"])}</span></a>')
    status = [
        ('status-closed', 'Closed 15 Dec 2026'),
        ('', 'Archived at Patch 0.3.7.3'),
        ('', '12 Classes · 16 Sets · 24 MVPs'),
        ('', 'Unofficial fan guide'),
    ]
    quick_presets = (
        '<nav class="mg-next-bar" aria-label="Direct planner and filter presets">'
        f'<a class="mg-next-primary" href="{P}build-planner/?preset=high-wizard-reaction">High Wizard Planner -></a>'
        f'<a href="{P}build-planner/?preset=super-novice-clone">Super Novice Clone Blade -></a>'
        f'<a href="{P}build-planner/?preset=paladin-shield-punish">Paladin Shield Punish -></a>'
        f'<a href="{P}equipment/?set=edge-of-tyr">Edge of Tyr Farm Map -></a>'
        f'<a href="{P}mvp-bosses/?boss=satan-morroc">Satan Morroc Counter -></a>'
        '</nav>'
    )
    hero = (f'<div class="mg-hero"><div class="mg-copy"><p class="mg-kicker">nearQ · Ragnarok fan game · Closure notice &amp; archived Patch 0.3.7.3 hub</p><h1>{title}</h1>'
            f'<p class="mg-deck">{answer}</p><ul class="mg-status" aria-label="Game status">'
            + ''.join(f'<li{" class=\"" + cls + "\"" if cls else ""}>{s}</li>' for cls, s in status) + '</ul>'
            f'<div class="mg-actions"><a class="mg-btn primary" href="{P}build-planner/">Open Build Planner -></a>'
            '<a class="mg-btn secondary" href="#download">Closure status &amp; platforms</a></div>'
            '</div>'
            f'<div class="mg-media">{figure}</div></div>{quick_presets}')
    tasks = f'<section class="mg-tasks" id="guides" data-hub-entries><h2>What are you trying to do?</h2><div class="mg-cards">{cards}</div></section>'

    gallery_items = [
        ('/assets/midgard-survivors/frames/wizard-aoe.webp', 960, 540,
         'Midgard Survivors High Wizard casting overlapping Storm Gust spells in Prontera Field',
         'High Wizard Boundless Magic AoE', f'{P}high-wizard-build/'),
        ('/assets/midgard-survivors/frames/super-novice-baphomet.webp', 880, 495,
         'Midgard Survivors Super Novice Hell 8 fight against MVP Baphomet with Bash EX DPS meter',
         'Super Novice Hell 8 vs Baphomet', f'{P}super-novice-build/'),
        ('/assets/midgard-survivors/frames/dark-lord-mvp.webp', 794, 446,
         'Midgard Survivors Dark Lord MVP Meteor Storm warning inside Glast Heim Churchyard',
         'Dark Lord MVP Meteor Storm cue', f'{P}mvp-bosses/?boss=dark-lord'),
        ('/assets/midgard-survivors/frames/high-mage-stagger.webp', 880, 495,
         'Midgard Survivors reborn High Mage triggering Staggered Poise break on MVP Baphomet',
         'Poise Break & Elemental Combo DPS', f'{P}build-planner/?preset=high-wizard-reaction'),
        ('/assets/midgard-survivors/frames/knight-skill-pick.webp', 880, 495,
         'Midgard Survivors Knight Base Lv 20 skill selection window',
         'Knight Lv 20 skill & passive pick', f'{P}builds/?class=swordsman'),
        ('/assets/midgard-survivors/frames/coop-party-room.webp', 880, 495,
         'Midgard Survivors 4-player co-op party room and Prontera town channel interface',
         'Co-op 4-player party & Prontera chat', f'{P}co-op/'),
    ]
    gal_figs = ''.join(
        f'<div class="mg-gal-card"><figure class="game-image"><a href="{link_u}">'
        f'<img src="{src}" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{escape(alt, quote=True)}">'
        f'</a></figure><p class="mg-gal-cap"><a href="{link_u}">{escape(cap)} -></a></p></div>'
        for src, w, h, alt, cap, link_u in gallery_items
    )
    gallery = (
        '<section class="mg-win" id="gameplay-gallery">'
        '<h2>Gameplay captures &amp; key systems</h2>'
        f'<div class="mg-media-grid">{gal_figs}</div>'
        '</section>'
    )

    updates = ''.join(
        f'<li><time datetime="{u["date"]}">{u["date"]}</time><a href="{href(u["slug"])}">{escape(m["by"][u["slug"]]["title"])}</a><span>{escape(u["text"])}</span></li>'
        for u in m['recent'])
    upd = f'<section class="mg-win" id="updates"><h2>Latest updates</h2><ul class="mg-updates">{updates}</ul></section>'
    groups = ''
    for g in m['groups']:
        links = ''.join(f'<li><a href="{href(s)}">{escape(m["by"][s]["title"])}</a></li>' for s in g['slugs'])
        links += ''.join(f'<li><a href="{x["href"]}">{escape(x["label"])}</a></li>' for x in g.get('extra', []))
        groups += f'<div class="mg-group"><h3>{escape(g["label"])}</h3><p>{escape(g["text"])}</p><ul>{links}</ul></div>'
    grouped = f'<section class="mg-win" id="all-guides"><h2>All guides by task</h2><div class="mg-groups">{groups}</div></section>'
    faq_items = ''.join(
        f'<details><summary>{escape(f["q"])}</summary><p>{escape(f["a"])}</p>'
        f'<a class="more" href="{f["link"] if f["link"].startswith("#") else href(f["link"])}">{"Jump to the answer" if f["link"].startswith("#") else "Full guide"} →</a></details>'
        for f in m['faq'])
    faq = f'<section class="mg-win" id="faq"><h2>FAQ</h2><div class="mg-faq">{faq_items}</div></section>'
    about = ('<section class="mg-win" id="about-game"><h2>About this guide</h2><p>Midgard Survivors was nearQ’s free Ragnarok Online-inspired survivors-like (12 classes with 2nd jobs and rebirth, '
             '23 maps, 24 MVPs, Endless Tower, Horde Mode, MVP Rush and 4-player co-op). The developer closed the project on 15 December 2026 at the copyright holder’s request; these guides remain archived at Patch 0.3.7.3. '
             f'Read <a href="{P}about/">how this section is maintained</a> or <a href="{P}contact/">report an outdated detail</a>.</p></section>')

    main.clear()
    for node in (hero, tasks, gallery):
        main.append(BeautifulSoup(node, 'html.parser'))
    for key in ('download', 'safe', 'start', 'identity'):
        sec = secs.get(key)
        if sec is None:
            continue
        sec['class'] = ['mg-win']
        main.append(sec)
    for node in (upd, grouped, faq, about):
        main.append(BeautifulSoup(node, 'html.parser'))
