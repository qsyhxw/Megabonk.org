"""D2 Survivors hub home (SOP v3.25, 08 F9): status line, task cards, edition check, updates, grouped entries, FAQ.

Cards, groups, updates and FAQ come from data/d2-survivors-pages.json (02 §2.6); the nav, breadcrumbs,
footer and registries are filled afterwards by register_page.py. The H1 text, title and description of the
original home are kept (00 §5A: the page has stable clicks)."""
import json
import re
from html import escape
from pathlib import Path

P = '/d2-survivors/'
ROOT = Path(__file__).resolve().parents[1]


def manifest():
    m = json.loads((ROOT / 'data/d2-survivors-pages.json').read_text(encoding='utf8'))
    m['by'] = {p['slug']: p for p in m['pages']}
    return m


def href(slug):
    return P + (slug + '/' if slug else '')


def home(shell, ext, figure):
    m = manifest()
    cards = sorted((p for p in m['pages'] if p.get('card')), key=lambda p: p['card'])
    lang = lambda p: f' lang="{p["lang"]}"' if p.get('lang') else ''
    card_html = ''.join(
        f'<a class="d2-card" href="{href(p["slug"])}"{lang(p)}>'
        f'<img src="/assets/d2-survivors/{p["thumb"]}" width="320" height="225" alt="" loading="eager">'
        f'<span class="d2-card-body"><span class="d2-number">{p["card"]:02d}</span><strong>{escape(p["title"])}</strong>'
        f'<span class="d2-card-text">{escape(p["blurb"])}</span></span></a>' for p in cards)
    status = ['Desktop app + hosted web', 'Original build 20261224.1', 'Updated 2026-12-26', 'Unofficial fan guide']
    hero = (
        '<header class="d2-hero" id="guide"><p class="d2-kicker">Guide &amp; wiki · Framara’s Diablo II-inspired survivors game</p>'
        '<h1>D2 Survivors</h1>'
        '<p class="d2-deck">Pick the right edition, get it running and keep your saved run safe.</p>'
        '<ul class="d2-status" aria-label="Game status">' + ''.join(f'<li>{s}</li>' for s in status) + '</ul>'
        f'<div class="hero-actions"><a class="button" href="{P}play/">Play in a game window →</a>'
        f'<a class="button secondary" href="{P}beginners-guide/">Start here →</a></div>'
        f'<p class="d2-source">Want the current original? {ext("https://d2survivors.lol/", "D2 Survivors · original project")}</p></header>'
        '<div class="d2-hero-media">'
        + figure('druid-select', 'Druid selected among the original D2 Survivors heroes',
                 'Original hero-selector interface, captured 3 November 2026. Game art © Blizzard Entertainment / respective owners. Interface inspection, not a build ranking.', 2)
        + '</div>')
    tasks = ('<section class="d2-tasks" id="guides" data-hub-entries><h2>What are you trying to do?</h2>'
             f'<div class="d2-cards">{card_html}</div></section>')
    versions = '''<section class="d2-band" id="versions"><p class="d2-eyebrow">Edition check</p><h2>One name does not mean one version</h2><div class="table-wrap" tabindex="0" role="region" aria-label="D2 Survivors editions"><table><thead><tr><th>What you found</th><th>What this guide means</th><th>Where to go</th></tr></thead><tbody><tr><td>Framara’s original (D2 Survivors / Diablo Survivors / “D2R Survivors”)</td><td>Now a standalone desktop app (Windows 10/11 x64, macOS Apple Silicon &amp; Intel, Linux/Steam Deck) at d2survivors.lol (build 20261224.1). The old /play/ browser route now returns 404. Requires your own Diablo II 1.14 or D2R files (D2R files incl. Steam unlock the 8th class, Warlock). Online play closes December 31, 2026 (copy online heroes to offline play until January 31, 2027); offline play continues permanently.</td><td><a href="/d2-survivors/setup/">Download &amp; setup guide →</a></td></tr><tr><td>D2R Survivors — Fearless’s D2R Mod (d2rsurvivors.com)</td><td>A separate Windows 10/11 (x64) mod (v2026.1202.3 in testing, last patched Dec 2, 2026) that runs inside Diablo II: Resurrected via D2RLoader—featuring 33 stages across five acts, level-5 Boons, and endless Inferno tiers. Requires D2R (Battle.net or Steam) and does not share saves or rules with framara’s standalone app.</td><td><a href="/d2-survivors/setup/#d2r-mod-compare">Compare both projects →</a></td></tr><tr><td>Our Play window</td><td>A third-party browser edition from play.d2survivors.org. Its menu and run display older build labels (20261019.1 / 20261020.1) and separate saves.</td><td><a href="/d2-survivors/play/">Read the host notice and play →</a></td></tr><tr><td>non-npc/Diablo-Survivors (GitHub)</td><td>A separate open-source Windows x64 project (Godot/Python, v0.24 beta) that imports classic Diablo I (GOG 1.0.9.2), Diablo II Classic, or LoD 1.07 CD files and does not support Diablo II: Resurrected. Its saves and skill rules are unrelated to framara’s D2 Survivors.</td><td>Follow that GitHub repository’s README</td></tr><tr><td>zombodotcom’s Windows project</td><td>Another publisher’s D2 Survivors project, with its own launcher and mode descriptions. Do not mix its instructions or saves with framara’s app.</td><td>Follow that project’s own page</td></tr></tbody></table></div><p>Bring a backup, not an assumption of compatibility. A name match, familiar Diablo art or an identical button does not prove that two editions share progress.</p></section>'''
    recent = sorted((p for p in m['pages'] if p.get('card')), key=lambda p: (p['updated'], -p['card']), reverse=True)[:4]
    updates = ('<section class="d2-band" id="updates"><h2>Latest updates</h2><ul class="d2-updates">'
               + ''.join(f'<li><time datetime="{p["updated"]}">{p["updated"]}</time> <a href="{href(p["slug"])}"{lang(p)}>{escape(p["title"])}</a> <span>{escape(p["blurb"])}</span></li>' for p in recent)
               + '</ul><p>Read the build before following old advice: a new menu build does not automatically validate every guide, so each page keeps its own check date.</p></section>')
    groups = ''
    for g in m['groups']:
        links = ''.join(f'<li><a href="{href(p["slug"])}"{lang(p)}>{escape(p["title"])}</a></li>' for p in m['pages'] if p.get('group') == g['id'])
        groups += f'<div class="d2-group"><h3>{escape(g["label"])}</h3><p>{escape(g["text"])}</p><ul>{links}</ul></div>'
    grouped = f'<section class="d2-band" id="all-guides"><h2>All guides by task</h2><div class="d2-groups">{groups}</div></section>'
    about = '''<section class="d2-band" id="about-game"><h2>About D2 Survivors</h2><div class="d2-two"><div id="start"><p>D2 Survivors (often searched as <strong>Diablo Survivors</strong>, <em>Diablo 2 Survivors</em>, or <strong>D2R Survivors</strong> when using Diablo II: Resurrected files) is a fan-made single-player survival game: pick one of the 7 classic Diablo II classes—or the 8th class, <a href="/d2-survivors/warlock/">Warlock</a>, when extracting Diablo II: Resurrected files—move through monster waves while skills cast automatically, and unlock Nightmare, Hell, <a href="/d2-survivors/the-siege/">Terror tiers, The Siege, and Tools of the Trade</a>. Start with the <a href="/d2-survivors/tier-list/">Class &amp; Mercenary Tier List</a>, <a href="/d2-survivors/builds/">Builds &amp; Classes</a>, or the <a href="/d2-survivors/beginners-guide/">beginner guide</a>.</p></div><div id="platforms"><p>Framara’s original project (build 20261224.1) runs as an offline desktop app on Windows, macOS, and Linux/Steam Deck using your own Diablo II 1.14 or D2R files (online play closes December 31, 2026, with online-to-offline save copying open until January 31, 2027); it is not listed on Steam as a standalone store game, and there is no native Android or iOS app. Looking for Fearless’s Windows-only D2RLoader mod at <code>d2rsurvivors.com</code>? <a href="/d2-survivors/setup/#d2r-mod-compare">Compare both D2R Survivors projects</a>.</p></div></div></section>'''
    faq_items = ''.join(
        f'<details class="d2-faq-item"><summary>{escape(f["q"])}</summary><p>{escape(f["a"])}</p>'
        f'<a class="d2-faq-more" href="{href(f["link"])}">Full guide →</a></details>' for f in m['faq'])
    faq = f'<section class="d2-band" id="faq"><h2>FAQ</h2><p class="d2-lede">Quick answers; each links to the full guide.</p><div class="d2-faq">{faq_items}</div></section>'
    # v3.20：生成页不展示公开来源列表；来源与核对依据保留在数据/研究材料中
    body = f'<div class="d2-front">{hero}{tasks}</div>{versions}{updates}{grouped}{about}{faq}'
    return shell(P, 'D2 Survivors Guides: Play, Setup, Skills & Saves',
                 'Find the right D2 Survivors edition, play in a browser window, prepare your game files and follow guides for starting, saving, Druid skills and speed stats.',
                 body, home=True, fmt='hub').replace('original-menu-1280.webp', 'druid-select-1280.webp').replace('loading="lazy"', 'loading="eager"', 1)
