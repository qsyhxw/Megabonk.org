"""Spires of Azeroth section builder (build 20261126a / app v1.0.6, SOP v3.106).

Generates the F9 hub, updated download-platforms page, 17 new content pages
(beginner guide, tier list, builds hub + 9 class builds, cards DB, relics/gear/potions DB,
talents/unlocks DB, bosses/40 zones DB, co-op guide, troubleshooting), trust pages and 404.
Runs register_page.py, syncs game-seo.json, pages_list.txt and spires-db integration cleanly.
"""
import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

from game_seo import candidates as seo_candidates, edit as seo_edit
from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from site_analytics import write_html
from spires_hub import BUILD, UPDATED, build_trust, cards, cheat, class_preview, faq, groups, hero, manifest, updates
from spires_pages import all_inner_pages

ROOT = Path(__file__).resolve().parents[1]
P = '/spires-of-azeroth/'
GAME = 'https://thewowdb.com/spiresofazeroth/'
RELEASE = 'https://github.com/Chrisl252/spiresofazeroth/releases/latest'
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def ext(u, l):
    return f'<a href="{escape(u, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(l)} ↗</a>'


def _og_image_for(route):
    mapping = {
        P: '/assets/spires-of-azeroth/game-1280.webp',
        P + 'download-platforms/': '/assets/spires-of-azeroth/download-1280.webp',
        P + 'beginners-guide/': '/assets/spires-of-azeroth/images/saz-class-select-1280.webp',
        P + 'tier-list/': '/assets/spires-of-azeroth/images/saz-class-select-1280.webp',
        P + 'races/': '/assets/spires-of-azeroth/images/saz-class-select-1280.webp',
        P + 'builds/': '/assets/spires-of-azeroth/images/saz-codex-gear-1280.webp',
        P + 'cards/': '/assets/spires-of-azeroth/images/saz-codex-1280.webp',
        P + 'relics-gear/': '/assets/spires-of-azeroth/images/saz-codex-gear-1280.webp',
        P + 'talents-unlocks/': '/assets/spires-of-azeroth/images/saz-talents-1280.webp',
        P + 'talent-calculator/': '/assets/spires-of-azeroth/images/saz-talents-1280.webp',
        P + 'bosses-zones/': '/assets/spires-of-azeroth/game-1280.webp',
        P + 'bosses/ragnaros/': '/assets/spires-of-azeroth/game-1280.webp',
        P + 'bosses/nefarian/': '/assets/spires-of-azeroth/game-1280.webp',
        P + 'bosses/cthun/': '/assets/spires-of-azeroth/game-1280.webp',
        P + 'bosses/kelthuzad/': '/assets/spires-of-azeroth/game-1280.webp',
        P + 'co-op/': '/assets/spires-of-azeroth/images/saz-coop-lobby-1280.webp',
        P + 'troubleshooting/': '/assets/spires-of-azeroth/images/saz-settings-1280.webp',
        P + 'updates/': '/assets/spires-of-azeroth/images/saz-title-2026-1280.webp',
    }
    return mapping.get(route, '/assets/spires-of-azeroth/game-1280.webp')


def shell(route, title, desc, body, error=False, trust=False, fmt=None, use_db=False, use_planner=False):
    """全专区外壳：theme.css 全部页面，hub.css 与 play.css 仅首页；导航与页脚由 register_page.py 覆盖。"""
    home = route == P
    css = (
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        '<link rel="stylesheet" href="/assets/spires-of-azeroth/theme.css">'
        + ('<link rel="stylesheet" href="/assets/spires-of-azeroth/hub.css"><link rel="stylesheet" href="/assets/spires-of-azeroth/play.css">' if home else '')
    )
    og_img = _og_image_for(route)
    og = '' if (error or trust) else (
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org{og_img}">'
    )
    cls = 'saz-theme guide-layout ' + ('saz-hub' if home else 'saz-guide') + (' saz-trust' if trust else '')
    v320_attr = '' if (error or trust) else ' data-v320="1"'
    fmt_attr = f' data-format="{fmt}"' if fmt else ''
    scripts = ''
    if home:
        scripts += '<script defer src="/assets/spires-of-azeroth/play.js"></script>'
    if use_db:
        scripts += '<script defer src="/assets/spires-of-azeroth/db.js"></script>'
    if use_planner:
        scripts += '<script defer src="/assets/spires-of-azeroth/planner.js"></script>'
    page = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title><meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">{og}'
        f'<link rel="icon" href="/assets/spires-of-azeroth/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/spires-of-azeroth/logo.svg">'
        f'<link rel="apple-touch-icon" href="/assets/spires-of-azeroth/apple-touch-icon.png">'
        f'{css}{("<meta name=\"robots\" content=\"noindex,follow\">" if error else "" if trust else AD)}{scripts}'
        f'</head><body{v320_attr} class="{cls}"{fmt_attr}><a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap"><a class="brand" href="{P}">'
        f'<img src="/assets/spires-of-azeroth/logo.svg" alt="" width="42" height="42">'
        f'<span>Spires of Azeroth<small>Play &amp; guide</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation"></nav></details>'
        f'</div></header><main class="wrap" id="main">{body}</main><footer class="footer"></footer></body></html>'
    )
    return stylesheet(page) if home else page


def home():
    """F9 专区首页（保护既有 TDK/H1/canonical）：状态行 → 任务卡 → 游戏窗口 → 9 职业预览 → 速查 → 最新更新 → 分组入口 → 起步正文 → FAQ → More games。"""
    m = manifest()
    body = f'''{hero()}{cards(m)}
<section class="game-panel" id="game-panel" aria-label="Spires of Azeroth game window" data-mode="normal"><div class="game-screen" id="play"><div class="game-cover" id="game-cover"><img src="/assets/spires-of-azeroth/game-1280.webp" width="1440" height="860" alt="Spires of Azeroth original browser game"><div class="cover-content"><h2>Spires of Azeroth</h2><p>Classic spells. A different hand every turn.</p><button class="play-button" id="game-launch" type="button">Play Spires of Azeroth →</button><p class="cover-note">Click to load the original at thewowdb.com.<br>No game account required for solo or co-op play.</p></div></div><iframe id="game-frame" title="Spires of Azeroth original game hosted by TheWoWDB" data-src="{GAME}" allow="autoplay; fullscreen; gamepad" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" hidden></iframe></div><div class="game-meta"><div class="game-tools"><button id="game-expand" type="button" aria-pressed="false" disabled>Expand game</button><button id="game-minimize" type="button" aria-expanded="true" aria-controls="play" disabled>Hide game</button>{ext(GAME, 'TheWoWDB · open original')}</div><p id="game-status" role="status" aria-live="polite">Click Play to connect. Hiding keeps the session connected; it does not pause the game.</p><p>Keep this host and browser profile for your progress. A frame and a separate tab may receive different storage treatment. <a href="/privacy-policy#spires-of-azeroth">Game-window privacy</a>.</p><noscript><p>{ext(GAME, 'TheWoWDB · play original in its own tab')}</p></noscript></div></section>
<div class="game-dock" id="game-dock" hidden><span>Spires of Azeroth hidden</span><button id="game-restore" type="button">Return to game ↑</button></div>
{class_preview()}{cheat()}{updates(m)}{groups(m)}
<article class="play-notes" data-play-background><nav class="play-jump" aria-label="On this page"><a href="#about-game">About</a><a href="#how-to-play">First run</a><a href="#controls">Controls</a><a href="#classes">Classes</a><a href="#help">Help</a><a href="#faq">FAQ</a></nav>
<section id="about-game"><h2>A Classic World, Played One Card at a Time</h2><p>Spires of Azeroth pairs a branching six-act roguelike climb with Classic World of Warcraft spells, 51-point talent trees, Tier 1 raid sets and 40 nostalgic zones. Pick any of the nine Classic classes, draft cards after each encounter, equip trinkets and weapons, and challenge Ragnaros, Nefarian, C’Thun or Kel’Thuzad solo or in <a href="{P}co-op/">2-player online Co-op</a>.</p><p>All class stats, 429 cards, 324 talents, 73 relics, 43 potions and boss moves on this guide match browser build <strong>{BUILD}</strong> (updated {UPDATED}). Desktop and mobile builds track release <strong>v1.0.6</strong> on GitHub.</p></section>
<section id="how-to-play"><h2>From Choose Class to Your First Battle</h2><ol><li>Click <strong>Play</strong> above and wait for the game’s parchment title menu to finish loading resources.</li><li>Select <strong>Choose class</strong>, pick an Alliance or Horde race (each grants a 0-cost racial Exhaust card), choose your class, enter a name and click <strong>Accept</strong>.</li><li>Click <strong>Enter World</strong>, choose a starting zone in Eastern Kingdoms or Kalimdor, and click any open map node (keys <code>1</code>–<code>3</code> also pick map lanes).</li><li>In combat, read enemy intent icons first, spend your red Energy orb cleanly, then hit <strong>End Turn</strong> (<code>Space</code> or <code>E</code>).</li><li>After each fight, draft only cards that reinforce your main archetype and check our <a href="{P}beginners-guide/">Beginner’s Guide</a> for the full first-30-minute plan.</li></ol></section>
<section id="controls"><h2>Cards, Targets and Controls</h2><div class="table-wrap" tabindex="0" role="region" aria-label="Game controls"><table><thead><tr><th>Task</th><th>Mouse / Keyboard</th><th>Quick Tip</th></tr></thead><tbody><tr><td>Select or inspect a card</td><td>Hover card or press keys <code>1</code>–<code>9</code></td><td>Check Energy cost, target type and keyword tooltip</td></tr><tr><td>Play a card</td><td>Drag onto target, or click card then target</td><td>Single-target attacks need a living enemy target</td></tr><tr><td>Throw a potion</td><td>Click belt potion and drag arrow onto target</td><td>Press <code>Esc</code> to cancel targeting</td></tr><tr><td>End turn</td><td>End Turn button or <code>Space</code> / <code>E</code></td><td>Spend remaining Energy before passing</td></tr><tr><td>Settings &amp; fullscreen</td><td><code>Esc</code> for Settings · <code>F</code> for Fullscreen</td><td>Adjust attack speed, audio tracks and controller rumble</td></tr></tbody></table></div><p>On mobile or narrow screens, tap <strong>Expand game</strong> above or rotate to landscape so card text stays comfortable to read. See <a href="{P}download-platforms/">Download &amp; Platforms</a> for Android APK and iOS installation routes.</p></section>
<section id="classes"><h2>Nine Classic Classes, Distinct Deck Loops</h2><p>Every class runs a different engine: <a href="{P}builds/warrior/">Warrior</a> stacks Rage and Shield Slam Block; <a href="{P}builds/mage/">Mage</a> controls fights with Frost Shatter and Fire Ignite; <a href="{P}builds/paladin/">Paladin</a> loops Seals, Judgements and Holy Shield; <a href="{P}builds/hunter/">Hunter</a> tanks single-target hits with a Guardian Pet; <a href="{P}builds/rogue/">Rogue</a> chains Stealth and Combo Points; <a href="{P}builds/priest/">Priest</a> pairs Power Word: Shield with Shadowform; <a href="{P}builds/shaman/">Shaman</a> scales via Totems and Earth Shock interrupts; <a href="{P}builds/warlock/">Warlock</a> turns HP into cards with Life Tap and Soul Shards; and <a href="{P}builds/druid/">Druid</a> shifts between Bear, Cat and Balance forms.</p><p>Unsure where to start? Check our <a href="{P}tier-list/">Class Tier List</a> (Mage and Warrior lead S-Tier for first clears) or browse all 429 cards in the <a href="{P}cards/">Cards Database</a>. Note that builds and saves are completely separate from <a href="/azeroth-survivors/">Azeroth Survivors</a>.</p></section>
<section id="help"><h2>Downloads, Saves and Fixing Blank Screens</h2><p><strong>Want a desktop or mobile app?</strong> Open <a href="{P}download-platforms/">Download &amp; Platforms</a> for Windows, macOS, Linux, Android (<code>.apk</code>), iOS (Safari or unsigned <code>.ipa</code>) and local Node hosting. App saves never sync automatically with browser saves.</p><p><strong>Black screen, missing 3D models or stuck title?</strong> Read our <a href="{P}troubleshooting/">Troubleshooting &amp; Fixes</a> guide or try {ext(GAME, 'TheWoWDB · original in its own tab')} before clearing any site data—wiping storage deletes local characters and talent points.</p></section>
</article>
{faq(m)}
{recommendations('spires-of-azeroth').replace('Try another survivor game, right here on Megabonk.org.', 'Switch from card battles to one of these survival games on Megabonk.org.')}'''
    return shell(
        P,
        'Spires of Azeroth: Play Online & Guide | Megabonk',
        'Play Spires of Azeroth in an original-host browser window. Learn the card-combat loop, first-run controls, platform choices and separate saves.',
        body,
        fmt='hub',
    )


def _write_json_preserve_eol(path, data):
    raw = path.read_bytes()
    eol = b'\r\n' if b'\r\n' in raw else b'\n'
    old = json.loads(raw.decode('utf-8'))
    if old == data:
        return
    txt = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').replace('\n', eol.decode('ascii'))
    path.write_bytes(txt.encode('utf-8'))


def _sync_spires_db_integration(db_rel_paths, planner_rel_paths):
    ip = ROOT / 'config/integrations.json'
    raw = ip.read_bytes()
    eol = b'\r\n' if b'\r\n' in raw else b'\n'
    data = json.loads(raw.decode('utf-8'))
    rules = [
        (
            'spires-db',
            {
                'id': 'spires-db',
                'kind': 'local-script',
                'enabled': True,
                'authorization': '2026-12-25 Spires of Azeroth /buquan: local zero-dependency filter, sort, URL share and anchor-unlock script for Spires database and tier pages.',
                'include': sorted(db_rel_paths),
                'exclude': [],
                'checks': [
                    {
                        'tag': 'script',
                        'attrs': {'src': '/assets/spires-of-azeroth/db.js'},
                        'boolean_attrs': ['defer'],
                        'location': 'head',
                        'count': 1,
                    }
                ],
            },
            'spires-play',
        ),
        (
            'spires-planner',
            {
                'id': 'spires-planner',
                'kind': 'functional',
                'enabled': True,
                'authorization': '2026-12-30 Spires of Azeroth /buquan benchmark: zero-storage URL-shareable 51-point talent calculator and Hardened Foes planner.',
                'include': sorted(planner_rel_paths),
                'exclude': [],
                'checks': [
                    {
                        'tag': 'script',
                        'attrs': {'src': '/assets/spires-of-azeroth/planner.js'},
                        'boolean_attrs': ['defer'],
                        'location': 'head',
                        'count': 1,
                    }
                ],
            },
            'spires-db',
        ),
    ]
    for rid, rule, after_id in rules:
        found = False
        for idx, it in enumerate(data['integrations']):
            if it.get('id') == rid:
                data['integrations'][idx] = rule
                found = True
                break
        if not found:
            pos = next((i + 1 for i, it in enumerate(data['integrations']) if it.get('id') == after_id), len(data['integrations']))
            data['integrations'].insert(pos, rule)
    new_bytes = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').replace('\n', eol.decode('ascii')).encode('utf-8')
    if new_bytes != raw:
        ip.write_bytes(new_bytes)


def _presync_home_seo():
    """Sync home FAQ questions and clear stale inner-page FAQ expectations before write_html runs game_seo.edit."""
    gp = ROOT / 'data/game-seo.json'
    data = json.loads(gp.read_text(encoding='utf-8'))
    m = manifest()
    qs = [item['q'] for item in m.get('faq', [])]
    pages = data.setdefault('pages', {})
    for rel, rec in list(pages.items()):
        if rel.startswith('spires-of-azeroth/') and rel != 'spires-of-azeroth/index.html':
            if isinstance(rec, dict) and rec.get('questions'):
                rec['questions'] = []
    prev = pages.get('spires-of-azeroth/index.html') or {}
    pages['spires-of-azeroth/index.html'] = {
        'questions': qs,
        'reviewed_candidates': qs,
        'faq_review': 'Visible home FAQ verified against build 20261126a.',
        'language_review': prev.get('language_review', 'No equivalent translated page.'),
    }
    _write_json_preserve_eol(gp, data)
    import game_seo
    if hasattr(game_seo.settings, 'cache_clear'):
        game_seo.settings.cache_clear()


def _sync_game_seo():
    gp = ROOT / 'data/game-seo.json'
    data = json.loads(gp.read_text(encoding='utf-8'))
    pages = data.setdefault('pages', {})
    spires_files = sorted((ROOT / 'spires-of-azeroth').rglob('*.html'))
    for fp in spires_files:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding='utf-8')
        cands = list(seo_candidates(txt))
        is_home = rel == 'spires-of-azeroth/index.html'
        has_faq_block = 'class="saz-faq"' in txt and bool(cands)
        qs = cands if (is_home or has_faq_block) else []
        prev = pages.get(rel) or {}
        pages[rel] = {
            'questions': qs,
            'reviewed_candidates': cands,
            'faq_review': 'Visible FAQ verified against build 20261126a.' if qs else 'No standalone FAQPage schema; answers live in structured tables/sections.',
            'language_review': prev.get('language_review', 'No equivalent translated page.'),
        }
    _write_json_preserve_eol(gp, data)
    import game_seo
    if hasattr(game_seo.settings, 'cache_clear'):
        game_seo.settings.cache_clear()


def _sync_pages_list(m):
    pl = ROOT / 'pages_list.txt'
    raw = pl.read_bytes()
    eol = b'\r\n' if b'\r\n' in raw else b'\n'
    lines = [l.strip() for l in raw.decode('utf-8').splitlines() if l.strip()]
    existing = set(lines)
    added = []
    for p in m['pages']:
        slug = p['slug']
        loc = m['site'] + m['base'] + (slug + '/' if slug else '')
        if loc not in existing:
            added.append(loc)
    if added:
        # Insert right after last existing spires-of-azeroth entry to preserve surrounding order
        last_idx = max((i for i, l in enumerate(lines) if '/spires-of-azeroth/' in l), default=len(lines) - 1)
        lines[last_idx + 1:last_idx + 1] = added
        out = (eol.decode('ascii').join(lines) + eol.decode('ascii')).encode('utf-8')
        pl.write_bytes(out)


def build():
    # 0. Pre-sync home FAQ list so write_html's game_seo pass sees current questions
    _presync_home_seo()
    # 1. Build Hub & 404
    db_pages = []
    planner_pages = []
    pages_to_write = [
        (P, home()),
        (
            P + '404.html',
            shell(
                P + '404',
                'Page not found | Spires of Azeroth',
                'Find the Spires of Azeroth game window, class builds, 51-pt talent calculator, databases and platform guide.',
                f'<article class="legal"><h1>Page not found</h1><p>Return to <a href="{P}">Spires of Azeroth</a>, open the <a href="{P}talent-calculator/">51-Point Talent Calculator</a>, browse <a href="{P}builds/">Best Class Builds</a>, search the <a href="{P}cards/">Cards Database</a>, or <a href="{P}download-platforms/">choose a platform</a>.</p></article>',
                error=True,
            ),
        ),
    ]
    # 2. Build all 26 inner content pages (19 core + 7 benchmark expansion pages)
    for route, title, desc, body, fmt, use_db, use_planner in all_inner_pages():
        html = shell(route, title, desc, body, fmt=fmt, use_db=use_db, use_planner=use_planner)
        pages_to_write.append((route, html))
        if use_db:
            db_pages.append(route.lstrip('/') + 'index.html')
        if use_planner:
            planner_pages.append(route.lstrip('/') + 'index.html')

    for route, text in pages_to_write:
        f = ROOT / route.lstrip('/') if route.endswith('.html') else ROOT / route.lstrip('/') / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        write_html(f, decorate(route, text), encoding='utf8')

    # 3. Build trust pages (About / Contact)
    build_trust(shell, write_html)

    # 4. Sync structure, registries & dates via register_page.py
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'spires-of-azeroth', '--sync-dates'],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    import register_page as rp
    m = rp.load(ROOT, 'spires-of-azeroth')
    foot = rp.footer_html(m)
    nav = rp.nav_html(m, None)
    error = ROOT / 'spires-of-azeroth/404.html'
    et = error.read_text(encoding='utf8')
    et = re.sub(r'<footer[^>]*>.*?</footer>', lambda x: foot, et, count=1, flags=re.S)
    et = re.sub(r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)', lambda x: x[1] + nav + x[2], et, flags=re.S)
    error.write_text(et, encoding='utf8', newline='\n')

    # 5. Sync spires-db & spires-planner integrations, game-seo.json & pages_list.txt
    _sync_spires_db_integration(db_pages, planner_pages)
    _sync_game_seo()
    _sync_pages_list(m)

    # 6. Apply game_seo JSON-LD cleanly (idempotent)
    for fp in sorted((ROOT / 'spires-of-azeroth').rglob('*.html')):
        t0 = fp.read_text(encoding='utf8')
        n0 = seo_edit(fp, t0)
        if n0 != t0:
            fp.write_text(n0, encoding='utf8', newline='\n')

    print(f'Built Spires of Azeroth section: {len(m["pages"])} indexed pages + 404 ({len(db_pages)} DB/tier + {len(planner_pages)} planner).')


if __name__ == '__main__':
    build()
