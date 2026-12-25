"""PokéSolaire 6-page generator (SOP v3.24–v3.106, LIGHT_CONTENT).

Generates all 6 PokéSolaire pages idempotently from data/poke-solaire-data.json
and data/poke-solaire-pages.json (zero third-party dependencies):
- /poke-solaire/          (hub + click-loaded original game; protected TDK/H1/canonical)
- /poke-solaire/runes/    (all 24 Runes searchable DB, 5-tier Ember costs, 3->6 slots, builds)
- /poke-solaire/bosses/   (all 6 Legendary Bosses, 4 color rings, weight classes, 165-entry Bestiary)
- /poke-solaire/pokemon/  (all 151 Gen-1 Pokémon / 79 families, 3 Gacha banners, Nest timers, missions)
- /poke-solaire/items/    (all 38 Blessings, 29 Held Items, 14 Bazar shop items & gear combos)
- /poke-solaire/controls/ (all 17 keyboard defaults, gamepad, mobile touch, GPU lag fixes, Daily score)

Usage:
  python scripts/build_poke_solaire.py
  python scripts/build_poke_solaire.py --self-test
"""
import copy
import json
import struct
import sys
from html import escape
from pathlib import Path

from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/poke-solaire/'
DATA_PATH = ROOT / 'data/poke-solaire-data.json'
MANIFEST_PATH = ROOT / 'data/poke-solaire-pages.json'
GAME_URL = 'https://pokesolaire.com/'
ITCH_POKESOULS = 'https://jab-lao.itch.io/pokesouls-episode-chamander'

AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{'
    'window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push('
    '["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)

# Protected hub TDK / H1 / canonical (00 §5A)
HUB_TITLE = 'PokéSolaire: Play the Original & Start Guide | Megabonk'
HUB_DESC = (
    'Play PokéSolaire in an original-host window, switch the client to English from Settings, '
    'keep guest saves safe, and tell it apart from same-name games.'
)
UPDATED_HUMAN = '25 December 2026'

ICON = {
    'play': '<path d="M8 5v14l11-7z"/>',
    'rune': '<path d="M12 3v18M12 6l5 4-5 4M12 12l-5 4"/>',
    'boss': '<path d="M12 3l8 4v5c0 5-3.5 7.5-8 9-4.5-1.5-8-4-8-9V7l8-4z"/>',
    'egg': '<path d="M12 3c-4 0-7 6-7 11a7 7 0 0014 0c0-5-3-11-7-11z"/>',
    'item': '<path d="M6 7h12l-1 13H7L6 7zM9 7V5a3 3 0 016 0v2"/>',
    'pad': '<rect x="3" y="8" width="18" height="10" rx="3"/><path d="M8 11v4M6 13h4M16 12h.01M18 14h.01"/>',
}


def webp_dimensions(rel_path):
    """Read real pixel (width, height) from a WebP file header using stdlib only."""
    p = ROOT / rel_path.lstrip('/')
    data = p.read_bytes()
    if len(data) < 30 or data[:4] != b'RIFF' or data[8:12] != b'WEBP':
        raise ValueError(f'Not a valid WebP file: {rel_path}')
    chunk = data[12:16]
    if chunk == b'VP8X':
        w = 1 + int.from_bytes(data[24:27], 'little')
        h = 1 + int.from_bytes(data[27:30], 'little')
        return w, h
    if chunk == b'VP8 ':
        w = struct.unpack('<H', data[26:28])[0] & 0x3FFF
        h = struct.unpack('<H', data[28:30])[0] & 0x3FFF
        return w, h
    if chunk == b'VP8L':
        bits = struct.unpack('<I', data[21:25])[0]
        w = (bits & 0x3FFF) + 1
        h = ((bits >> 14) & 0x3FFF) + 1
        return w, h
    raise ValueError(f'Unsupported WebP chunk {chunk!r} in {rel_path}')


def load_sources():
    data = json.loads(DATA_PATH.read_text(encoding='utf-8'))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding='utf-8'))
    return data, manifest


def clean_name(text):
    """Replace dingbat/symbol characters that trigger decorative-emoji warnings."""
    return (
        str(text)
        .replace('♀', ' (F)')
        .replace('♂', ' (M)')
    )


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def mhref(h):
    return h if h.startswith('/') else ROUTE + h


def nav_html(manifest, current_slug):
    by_slug = {p['slug']: p for p in manifest['pages']}
    sec_label = {s['id']: s['label'] for s in manifest['sections']}
    out = []
    for s in manifest['nav']:
        p = by_slug[s]
        href = ROUTE + (s + '/' if s else '')
        cur = ' aria-current="page"' if s == current_slug else ''
        label = sec_label.get(p.get('section'), p['title'])
        out.append(f'<a href="{href}"{cur}>{escape(label)}</a>')
    for x in manifest.get('nav_extra', []):
        out.append(f'<a href="{escape(x["href"], quote=True)}">{escape(x["label"])}</a>')
    return ''.join(out)


def figure_html(stem, alt, eager=False):
    src1280 = f'/assets/poke-solaire/{stem}-1280.webp'
    src800 = f'/assets/poke-solaire/{stem}-800.webp'
    w_hi, h_hi = webp_dimensions(src1280)
    load_attr = 'fetchpriority="high"' if eager else 'loading="lazy"'
    p800 = ROOT / src800.lstrip('/')
    srcset_attr = ''
    if p800.is_file():
        w_lo, _ = webp_dimensions(src800)
        if w_lo < w_hi:
            srcset_attr = (
                f' srcset="{src800} {w_lo}w, {src1280} {w_hi}w" '
                f'sizes="(max-width: 820px) calc(100vw - 28px), 780px"'
            )
    return (
        f'<figure class="game-image">'
        f'<img src="{src1280}"{srcset_attr} '
        f'width="{w_hi}" height="{h_hi}" alt="{escape(alt, quote=True)}" {load_attr}>'
        f'</figure>'
    )


def crumbs_html(manifest, slug):
    by_slug = {p['slug']: p for p in manifest['pages']}
    p = by_slug[slug]
    items = [(manifest['name'], ROUTE), (p['title'], None)]
    vis = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb">'
        + ' <span aria-hidden="true">›</span> '.join(
            f'<a href="{u}">{escape(n)}</a>' if u else f'<span aria-current="page">{escape(n)}</span>'
            for n, u in items
        )
        + '</nav>'
    )
    ld = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': manifest['site'] + (u or ROUTE + slug + '/')}
            for i, (n, u) in enumerate(items)
        ],
    }
    ld_json = json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c')
    return vis, f'<script type="application/ld+json" data-reg="crumbs">{ld_json}</script>'


def related_html(manifest, slug):
    by_slug = {p['slug']: p for p in manifest['pages']}
    p = by_slug[slug]
    picks = [s for s in p.get('related', []) if s in by_slug and s != slug][:4]
    links = ''.join(
        f'<a href="{ROUTE}{s}/">{escape(by_slug[s]["title"])} <span aria-hidden="true">→</span></a>'
        for s in picks
    )
    links += f'<a href="{ROUTE}">{escape(manifest["name"])} guide home <span aria-hidden="true">→</span></a>'
    return f'<section class="related-tasks" data-reg aria-label="Related guides"><h2>Related guides</h2><div class="related-links">{links}</div></section>'


def faq_block(items, heading='Quick answers'):
    rows = []
    for item in items:
        q = escape(item['q'])
        a = escape(item['a'])
        more = ''
        if item.get('href'):
            more = f'<a class="more" href="{escape(mhref(item["href"]), quote=True)}">Full details →</a>'
        rows.append(f'<details><summary>{q}</summary><p>{a}</p>{more}</details>')
    return f'<section class="psol-faq" id="faq" data-play-background><h2>{escape(heading)}</h2>{"".join(rows)}</section>'


def rarity_pill(r):
    low = r.lower()
    cls = 'pill-leg' if 'leg' in low else ('pill-epic' if 'epic' in low else ('pill-rare' if 'rare' in low else 'pill-com'))
    return f'<span class="pill {cls}">{escape(r)}</span>'


def page_shell(manifest, slug, title, desc, og_image, fmt, body_html, is_hub=False, use_tools=False, extra_head=''):
    route = ROUTE + (slug + '/' if slug else '')
    nav = nav_html(manifest, slug)
    css_links = (
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        '<link rel="stylesheet" href="/assets/poke-solaire/theme.css">'
    )
    if is_hub:
        css_links += (
            '<link rel="stylesheet" href="/assets/poke-solaire/hub.css">'
            '<link rel="stylesheet" href="/assets/poke-solaire/play.css">'
        )
    scripts = ''
    if is_hub:
        scripts += '<script defer src="/assets/poke-solaire/play.js"></script>'
    if use_tools:
        scripts += '<script defer src="/assets/poke-solaire/tools.js"></script>'
    body_cls = 'guide-layout psol-theme psol-hub psol-guide' if is_hub else 'guide-layout psol-theme psol-guide'
    og_type = 'website' if is_hub else 'article'
    # Preserve exact original hub <title> and og:title byte serialization (00 §5A)
    title_out = title if is_hub else escape(title)
    og_title_out = title if is_hub else escape(title, quote=True)
    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{title_out}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{og_title_out}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org{og_image}">'
        f'<link rel="preload" href="/assets/fonts/pixelify-sans-700.woff2" as="font" type="font/woff2" crossorigin>'
        f'{css_links}{AD}{scripts}{extra_head}</head>'
        f'<body data-v320="1" data-format="{fmt}" class="{body_cls}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/poke-solaire/" aria-label="PokéSolaire guide home"><span>Poké<b>Solaire</b><small>Unofficial guide</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'<main id="main">{body_html}</main>'
        f'<footer class="footer"><div class="wrap footer-grid">'
        f'<div><strong>Find your next game.</strong>'
        f'<p>Independent editorial by Megabonk.org. PokéSolaire is operated by Alonso y Roa; Pokémon names and artwork belong to their respective owners.</p>'
        f'<a href="/#more-games">More games &amp; guides →</a></div>'
        f'<nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy-policy#poke-solaire">Privacy</a></nav>'
        f'</div></footer></body></html>'
    )
    return stylesheet(html)


def build_hub(data, manifest):
    ver = data['meta']['client_version']
    c_runes = len(data['runes']['items'])
    c_bosses = len(data['bosses']['legendaries'])
    c_catalog = data['bosses']['enemy_catalog']['total_non_boss'] + c_bosses
    c_fams = len(data['pokemon']['families'])
    c_species = sum(f['species_count'] for f in data['pokemon']['families'])
    c_legs = sum(1 for f in data['pokemon']['families'] if f['rarity'] == 'Legendary')
    c_bless = len(data['items']['blessings'])
    c_held = len(data['items']['held_items'])
    c_shop = len(data['items']['shop_items'])
    c_banners = len(data['pokemon']['gacha_banners'])
    hw, hh = webp_dimensions('/assets/poke-solaire/menu-v211-1280.webp')

    cards_li = ''.join(
        f'<li><a class="psol-task" href="{escape(mhref(c["href"]), quote=True)}">'
        f'<span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true">{ICON[c["icon"]]}</svg></span>'
        f'<strong>{escape(c["label"])}</strong><span class="d">{escape(c["blurb"])}</span></a></li>'
        for c in manifest['cards']
    )

    quick_facts = (
        '<section class="psol-section" id="facts" data-play-background><div class="wrap">'
        f'<h2>Quick facts ({escape(ver)})</h2><div class="psol-preview">'
        '<div class="psol-card"><h3>Database snapshot</h3><dl class="psol-keys">'
        f'<div><dt>Runes</dt><dd>{c_runes} total (3 to 6 slots) · <a href="/poke-solaire/runes/?weight=1#runes-table">1-slot runes</a></dd></div>'
        f'<div><dt>Bosses &amp; Bestiary</dt><dd>{c_bosses} Legendaries / {c_catalog} entries · <a href="/poke-solaire/bosses/">Boss list</a></dd></div>'
        f'<div><dt>Gen-1 Roster</dt><dd>{c_species} Pokémon ({c_fams} families, {c_legs} Legendaries) · <a href="/poke-solaire/pokemon/?rarity=Legendary#roster-table">Filter {c_legs} Legendaries</a></dd></div>'
        f'<div><dt>Blessings &amp; Gear</dt><dd>{c_bless} Blessings · {c_held} Held Items · {c_shop} Bazar · <a href="/poke-solaire/items/">Open DB</a></dd></div>'
        f'<div><dt>Egg Banners</dt><dd>{c_banners} Gacha machines (Estelar 1.5% Leg / Brillo 8% Shiny)</dd></div>'
        '<div><dt>Promo Codes</dt><dd>None in client v2.1.1 · <a href="/poke-solaire/pokemon/#missions">Free egg missions</a></dd></div>'
        '</dl></div>'
        '<div class="psol-card"><h3>Latest client build</h3>'
        f'<b class="psol-ver">{escape(ver)}</b>'
        '<p>Redesigned 2.5D pixel-art campfire menu, 24 Runes replacing Sun Oaths, fixed-pattern Legendary bosses with color-coded rings, three Egg Gacha banners and a live two-tab Codex. '
        '<a href="/poke-solaire/controls/">Full 17-key controls &amp; Daily score →</a></p></div>'
        '</div></div></section>'
    )

    rows = sorted(manifest['updates'], key=lambda u: u['date'], reverse=True)
    upd_li = ''.join(
        f'<li><time datetime="{u["date"]}">{u["date"]}</time>'
        f'<span>{escape(u["text"])} <a href="{escape(mhref(u["href"]), quote=True)}">{escape(u["label"])} →</a></span></li>'
        for u in rows
    )

    body = (
        f'<section class="psol-hero" id="guide" data-play-background><div class="wrap psol-hero-in"><div>'
        f'<p class="eyebrow">Pokémon browser roguelike · soulslike · unofficial guide</p>'
        f'<h1>PokéSolaire</h1><p class="psol-sub">Play &amp; complete {escape(ver)} guide</p>'
        f'<ul class="psol-chips"><li>Free in browser</li><li>2.5D soulslike</li><li>{c_runes} Runes · {c_bosses} Bosses</li></ul>'
        f'<p class="psol-deck">A free fan-made 2.5D action roguelike by Alonso y Roa: dodge, parry and survive a labyrinth of rooms with mid-run evolutions, {c_runes} Runes and {c_species} Gen-1 Pokémon. Play the original below or jump straight into the data guides.</p>'
        f'<div class="psol-cta"><a class="psol-btn" href="#play">Play the original ↓</a><a class="psol-btn ghost" href="/poke-solaire/runes/">All {c_runes} Runes</a></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED_HUMAN} · Client {escape(ver)} (open beta at pokesolaire.com). Starts in Spanish; switch to English, Português or Français in Settings → Language.</p></div>'
        f'<figure><img src="/assets/poke-solaire/menu-v211-1280.webp" srcset="/assets/poke-solaire/menu-v211-800.webp 800w, /assets/poke-solaire/menu-v211-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 28px), 480px" width="{hw}" height="{hh}" alt="PokéSolaire v2.1.1 2.5D campfire main menu in English with Play, Diaria, Ranking, Bestiary, Gacha, Huevos and Runes buttons" fetchpriority="high"></figure></div></section>'
        f'<div class="psol-status" data-play-background><div class="wrap">'
        f'<span><b>Browser</b> · free</span><span><b>Client</b> {escape(ver)}</span>'
        f'<span><b>Guides</b> 6 pages</span><span><b>Host</b> pokesolaire.com HTTP 200</span></div></div>'
        f'<section class="psol-section" id="tasks" data-play-background data-hub-entries><div class="wrap">'
        f'<h2>Pick a guide or play</h2>'
        f'<p class="psol-lede">Direct tools and tables built from client {escape(ver)}.</p>'
        f'<ul class="psol-tasks">{cards_li}</ul></div></section>'
        f'<div class="wrap psol-play" id="play-area">'
        f'<section class="game-panel" id="game-panel" aria-label="PokéSolaire game window" data-mode="normal"><div class="game-screen" id="play">'
        f'<div class="game-cover" id="game-cover">'
        f'<img src="/assets/poke-solaire/menu-v211-1280.webp" srcset="/assets/poke-solaire/menu-v211-800.webp 800w, /assets/poke-solaire/menu-v211-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 620px" width="{hw}" height="{hh}" alt="" loading="lazy">'
        f'<div class="cover-content"><h2>PokéSolaire</h2>'
        f'<p>Dodge, parry and climb a soulslike Pokémon labyrinth in your browser.</p>'
        f'<button class="play-button" id="game-launch" type="button">Play PokéSolaire →</button>'
        f'<p class="cover-note">Click to load pokesolaire.com (client {escape(ver)}).<br>Guest play needs no account; progress stays in this browser unless you sign in inside the game.</p></div></div>'
        f'<iframe id="game-frame" title="PokéSolaire original game hosted by pokesolaire.com" data-src="{GAME_URL}" allow="autoplay; fullscreen; gamepad" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" hidden></iframe>'
        f'</div><div class="game-meta"><div class="game-tools">'
        f'<button id="game-expand" type="button" aria-pressed="false" disabled>Expand game</button>'
        f'<button id="game-minimize" type="button" aria-expanded="true" aria-controls="play" disabled>Hide game</button>'
        f'{ext(GAME_URL, "pokesolaire.com · open original")}</div>'
        f'<p id="game-status" role="status" aria-live="polite">Click Play to connect. Hiding keeps the session connected; it does not pause the game.</p>'
        f'<p>Keep this host and browser profile for guest progress. Framed and separate-tab storage can differ. <a href="/privacy-policy#poke-solaire">Game-window privacy</a>.</p>'
        f'<noscript><p>{ext(GAME_URL, "pokesolaire.com · play in a new tab")}</p></noscript></div></section>'
        f'<div class="game-dock" id="game-dock" hidden><span>PokéSolaire hidden</span><button id="game-restore" type="button">Return to game ↑</button></div></div>'
        f'{quick_facts}'
        f'<section class="psol-section" id="updates" data-play-background><div class="wrap"><h2>Latest updates</h2><ul class="psol-updates">{upd_li}</ul></div></section>'
        f'<div class="wrap"><h2 class="psol-guide-title" id="full-guide" data-play-background>Start guide &amp; quick setup</h2></div>'
        f'<article class="play-notes" data-play-background>'
        f'<nav class="play-jump" aria-label="On this page"><a href="#start">First session</a><a href="#language">Switch to English</a><a href="#controls">Controls</a><a href="#saves">Saves</a><a href="#which-game">Which game?</a></nav>'
        f'<section id="start"><h2>From the click gate to your first room</h2>'
        f'<ol>'
        f'<li>Click <strong>Play</strong> above and wait for the loading bar. Click once on <strong>CLIC PARA CONTINUAR</strong> to pass the audio gate (click again to skip the intro animation).</li>'
        f'<li>Choose <strong>CREAR CUENTA</strong> (cloud saves, global ranking and a bonus Rare Egg) or <strong>INVITADO</strong> (instant guest play stored only in this browser).</li>'
        f'<li>Wait for the short countdown on the first-run notice, press <strong>CONTINUAR</strong>, and tap your starter egg four times to hatch your first Pokémon.</li>'
        f'<li id="language">Switch the client to English via <strong>Ajustes → Idioma → English</strong> (Português and Français sit next to it). Menus, combat prompts, blessings, items, types and boss lines translate.</li>'
        f'<li>Equip your starting <a href="/poke-solaire/runes/">Ur and Cen runes</a>, review the <a href="/poke-solaire/bosses/#rings">four color rings</a>, and hit <strong>PLAY</strong> to enter the labyrinth.</li>'
        f'</ol>'
        f'<p id="controls">Default PC combat uses <strong>WASD</strong> to move, <strong>Space</strong> to roll, <strong>F</strong> to block/parry, <strong>J / K / E</strong> for Light, Heavy and Ultimate attacks, <strong>Tab</strong> to switch elemental type and <strong>V</strong> to evolve mid-run. See the <a href="/poke-solaire/controls/">full 17-key keyboard, gamepad, mobile touch and GPU optimization guide</a>.</p></section>'
        f'<section id="saves"><h2>Saves, cloud accounts &amp; Daily Runs</h2>'
        f'<p>Guest progress (unlocked Pokémon, eggs, Mastery, runes and gear) saves only in the current browser profile and does not submit to global leaderboards. An in-game account syncs progress to the cloud so you can recover it on another device and enter <a href="/poke-solaire/controls/#daily">Daily Runs</a> (one try per day for an Epic Gen-1 Egg).</p>'
        f'<p>If the framed window stalls, open {ext(GAME_URL, "pokesolaire.com")} in its own tab before clearing any site data.</p></section>'
        f'<section id="which-game"><h2>Check the name before following a guide</h2>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Identify similarly named games"><table class="psol-identity"><thead><tr><th>Name you saw</th><th>What it actually is</th><th>Route</th></tr></thead><tbody>'
        f'<tr><td>PokéSolaire / Pokésolaire</td><td>This game: a free 2.5D soulslike Pokémon browser roguelike by Alonso y Roa at pokesolaire.com ({escape(ver)}).</td><td><a href="#play">Play window above</a></td></tr>'
        f'<tr><td>Pokesolaire (French creator)</td><td>A French Pokémon TCG YouTuber sharing the name — a person, not this browser game.</td><td>Check the URL: only pokesolaire.com is this game.</td></tr>'
        f'<tr><td>PokéSouls: Episode Charmander</td><td>A different souls-like Pokémon fan game on itch.io (unrelated to Alonso y Roa despite shared TikTok branding).</td><td>{ext(ITCH_POKESOULS, "itch.io page")}</td></tr>'
        f'<tr><td>PokéRogue / PokéSurvivor / PokéBonk</td><td>Other Pokémon roguelike browser games with separate hosts, saves and rosters.</td><td><a href="/pokebonk/">PokéBonk</a> · <a href="/poke-survivor/">PokéSurvivor</a> · <a href="/pokerogue/">PokéRogue</a></td></tr>'
        f'<tr><td>PokéIsaac · PokéDive · PokéVersus</td><td>Other free Pokémon browser games covered on Megabonk.org.</td><td><a href="/poke-isaac/">PokéIsaac</a> · <a href="/pokedive/">PokéDive</a> · <a href="/pokeversus/">PokéVersus</a></td></tr>'
        f'</tbody></table></div></section></article>'
        f'<div class="wrap">{faq_block(manifest["faq"])}</div>'
        f'{recommendations("poke-solaire")}'
    )
    return page_shell(manifest, '', HUB_TITLE, HUB_DESC, '/assets/poke-solaire/menu-v211-1280.webp', 'hub', body, is_hub=True)


def build_runes(data, manifest):
    slug = 'runes'
    ver = data['meta']['client_version']
    runes = data['runes']['items']
    tiers = data['runes']['tiers']
    milestones = data['runes']['slot_milestones']
    start_slots = data['counts']['rune_slots_start']
    max_slots = data['counts']['rune_slots_max']
    unlocked_start = [r['name'] for r in runes if r['starts_unlocked']]
    cats = sorted({r['category'] for r in runes})
    weights = sorted({r['base_weight'] for r in runes})

    title = f'PokéSolaire Runes: All {len(runes)} Effects, Unlocks & Builds'
    desc = (
        f'All {len(runes)} PokéSolaire runes in {ver}: Common to Legendary scaling, '
        f'Solaire Ember upgrade costs, {start_slots} to {max_slots} slot milestones, unlock challenges and boss builds.'
    )

    crumbs_vis, crumbs_ld = crumbs_html(manifest, slug)

    rows_html = []
    for r in runes:
        status = 'Unlocked' if r['starts_unlocked'] else 'Challenge'
        rows_html.append(
            f'<tr id="rune-{r["id"]}" data-row data-slug="{r["id"]}" data-name="{escape(r["name"].lower())}" '
            f'data-category="{escape(r["category"])}" data-weight="{r["base_weight"]}" '
            f'data-status="{status}" data-cost="{r["total_upgrade_embers"]}">'
            f'<td><span class="rune-glyph" aria-hidden="true">{escape(r["glyph"])}</span><strong>{escape(r["name"])}</strong><br><small>{escape(r["meaning"])}</small></td>'
            f'<td>{escape(r["category"])}</td>'
            f'<td>{r["base_weight"]} (Leg: {r["legendary_weight"]})</td>'
            f'<td>{escape(r["common_effect"])}</td>'
            f'<td>{escape(r["legendary_effect"])}</td>'
            f'<td>{r["total_upgrade_embers"]:,} Embers</td>'
            f'<td>{escape(r["unlock_challenge"])}</td></tr>'
        )
    rows_html.append('<tr data-empty-row hidden><td colspan="7">No runes match your current filters. Click Reset to view all entries.</td></tr>')

    cat_opts = ''.join(f'<option value="{escape(c)}">{escape(c)}</option>' for c in cats)
    wt_opts = ''.join(f'<option value="{w}">Weight {w} (Leg: {w + 1})</option>' for w in weights)

    tier_rows = ''.join(
        f'<tr><td><strong>{escape(t["name"])}</strong></td><td>{t["multiplier"]}×</td>'
        f'<td>{"+" + str(t["extra_slot_cost"]) + " slot" if t["extra_slot_cost"] else "Base weight"}</td>'
        f'<td>{("Unlock" if i == 0 else str(data["runes"]["base_upgrade_costs"][i - 1]) + " Embers")}</td>'
        f'<td>{("Unlock" if i == 0 else str(round(data["runes"]["base_upgrade_costs"][i - 1] * 2.5)) + " Embers")}</td>'
        f'<td>{("Unlock" if i == 0 else str(round(data["runes"]["base_upgrade_costs"][i - 1] * 5)) + " Embers")}</td></tr>'
        for i, t in enumerate(tiers)
    )

    ms_rows = ''.join(
        f'<tr><td><strong>Slot {m["slot"]}</strong></td><td>{escape(m["unlock"])}</td></tr>'
        for m in milestones
    )

    faqs = [
        {
            'q': f'How many runes are in PokéSolaire {ver}?',
            'a': f'There are {len(runes)} runes arranged in two rings on the Rune Wheel. {", ".join(unlocked_start)} start unlocked immediately, and the remaining {len(runes) - len(unlocked_start)} unlock through combat and boss challenges.'
        },
        {
            'q': 'Why did my rune unequip after upgrading it to Legendary?',
            'a': 'Upgrading any rune to tier 5 (Legendary) increases its slot weight by +1 (for example, a 1-weight rune becomes 2 slots). If your equipped total exceeds your current slot cap, the game automatically unequips the upgraded rune until you free space.'
        },
        {
            'q': 'How do you expand from 3 Rune slots to 6 Rune slots?',
            'a': 'Clear three permanent milestones: beat your first boss (4 slots), beat the first boss in 5 runs (5 slots), and defeat 5 different Legendary bosses (6 slots).'
        }
    ]

    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#builds">Best Rune builds</a>'
        '<a href="#runes-table">All 24 Runes DB</a>'
        '<a href="#costs">5-tier Ember costs</a>'
        '<a href="#slots">Unlock 6 slots</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    body = (
        f'<div class="wrap">{crumbs_vis}'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉSOLAIRE DATABASE · {escape(ver)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p><strong>PokéSolaire {ver} has {len(runes)} runes (replacing Sun Oaths): {", ".join(unlocked_start)} start unlocked, and you expand from {start_slots} to {max_slots} slot weight by beating bosses.</strong> '
        f'Upgrading a rune to Legendary multiplies its base stat by <strong>2.6×</strong> (costing 2,370 to 11,850 Embers total) and adds <strong>+1 slot weight</strong>.</p></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED_HUMAN} · Client {escape(ver)}</p></header>'
        f'{toc}<article class="prose">'
        f'<section id="builds"><h2>Best Rune loadouts (3-slot &amp; 6-slot)</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3>Early 3-slot progression</h3>'
        f'<p>New saves start with 2 unlocked runes (2/3 slots used). Keep runes at Common–Epic tier so each stays 1 slot:</p>'
        f'<ul><li><a href="#rune-ur">Ur</a> (1 slot, starts unlocked): +8% Common / +17% Epic Max HP</li>'
        f'<li><a href="#rune-ken">Cen</a> (1 slot, starts unlocked): +6% Common / +13% Epic all damage</li>'
        f'<li>3rd slot: add <a href="#rune-ger">Ger</a> after beating your 1st boss, or <a href="#rune-thorn">Thorn</a> (-6% to -13% damage taken at Common–Epic) once unlocked at 10 runs</li></ul></div>'
        f'<div class="info-card"><h3>Late-game 6-slot parry boss killer</h3>'
        f'<p>Built around <a href="/poke-solaire/bosses/#rings">perfect parry rings</a> against Mewtwo, Darkrai and Rayquaza (keep 2-weight runes at Epic to stay at 6/6 slots):</p>'
        f'<ul><li><a href="#rune-sigel">Sigel</a> (2 slots at Common–Epic): +10% to +21% all damage</li>'
        f'<li><a href="#rune-haegl">Haegl</a> (2 slots at Common–Epic): 0.5s to 1.1s invulnerability after parry</li>'
        f'<li><a href="#rune-wynn">Wynn</a> (1 slot) + <a href="#rune-eolh">Eolh</a> (1 slot): Ultimate energy &amp; stamina per parry</li></ul></div>'
        f'<div class="info-card"><h3>6-slot Ember &amp; Egg farming</h3>'
        f'<p>Maximize Solaire Embers per clear for <a href="/poke-solaire/pokemon/#gacha">Estelar and Brillo Gacha pulls</a> (all kept at Common–Epic weight):</p>'
        f'<ul><li><a href="#rune-ethel">Ethel</a> (2 slots): +8% to +17% Embers per run</li>'
        f'<li><a href="#rune-beorc">Beorc</a> (1 slot) + <a href="#rune-gyfu">Gyfu</a> (1 slot): Room &amp; kill sustain</li>'
        f'<li><a href="#rune-ken">Cen</a> (1 slot) + <a href="#rune-rad">Rad</a> (1 slot): Faster room clears</li></ul></div>'
        f'</div>'
        f'{figure_html("runes-wheel", "PokéSolaire v2.1.1 Rune Wheel showing the two concentric rings of 24 runes, Cen selected at +6% damage, 0/3 slot bar and the five upgrade tiers from Common to Legendary", eager=True)}'
        f'</section>'
        f'<section id="runes-table" data-psol-table data-noun="runes"><h2>All {len(runes)} Runes searchable database</h2>'
        f'<p>Filter by role, slot weight, or unlock status. Keep high-weight runes at Epic tier if the Legendary +1 slot penalty breaks your 6-slot budget.</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="rune-q">Search rune or challenge</label><input id="rune-q" type="search" data-filter-search placeholder="e.g. parry, embers, Sigel, Ing..."></div>'
        f'<div class="filter-field"><label for="rune-cat">Role</label><select id="rune-cat" data-filter-key="category"><option value="">All roles</option>{cat_opts}</select></div>'
        f'<div class="filter-field"><label for="rune-wt">Base weight</label><select id="rune-wt" data-filter-key="weight"><option value="">All weights</option>{wt_opts}</select></div>'
        f'<div class="filter-field"><label for="rune-st">Unlock</label><select id="rune-st" data-filter-key="status"><option value="">All</option><option value="Unlocked">Starts unlocked</option><option value="Challenge">Challenge unlock</option></select></div>'
        f'<div class="filter-field"><label for="rune-sort">Sort by</label><select id="rune-sort" data-sort-select data-default-sort="weight:asc:num"><option value="weight:asc:num">Weight (low to high)</option><option value="weight:desc:num">Weight (high to low)</option><option value="cost:asc:num">Upgrade cost (low to high)</option><option value="name:asc:str">Name (A-Z)</option></select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button></div>'
        f'<p class="filter-count" data-filter-count aria-live="polite">Showing {len(runes)} of {len(runes)} runes</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All 24 PokéSolaire runes"><table data-sort="weight">'
        f'<thead><tr><th scope="col">Rune</th><th scope="col">Role</th><th scope="col">Weight</th><th scope="col">Common (1×)</th><th scope="col">Legendary (2.6×)</th><th scope="col">Full upgrade</th><th scope="col">Unlock challenge</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div></section>'
        f'<section id="costs"><h2>5-tier scaling &amp; Solaire Ember upgrade costs</h2>'
        f'<p>Every rune scales through 5 quality tiers using the exact multiplier sequence <strong>1.0× / 1.35× / 1.7× / 2.1× / 2.6×</strong> (except <strong>Ing</strong>, whose revive stays 1 per room). Upgrade costs multiply by <strong>1×</strong> (base weight 1), <strong>2.5×</strong> (weight 2) and <strong>5×</strong> (weight 3):</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Rune tier scaling and Ember costs"><table>'
        f'<thead><tr><th scope="col">Tier</th><th scope="col">Stat multiplier</th><th scope="col">Slot weight</th><th scope="col">Weight-1 cost</th><th scope="col">Weight-2 cost</th><th scope="col">Weight-3 cost (Ing)</th></tr></thead>'
        f'<tbody>{tier_rows}</tbody></table></div></section>'
        f'<section id="slots"><h2>How to unlock all 6 Rune slots</h2>'
        f'<p>Every new profile begins with <strong>{start_slots} Rune slots</strong>. Complete these three permanent milestones to reach the <strong>{max_slots}-slot cap</strong> (each milestone adds +1 slot permanently):</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Rune slot unlock milestones"><table>'
        f'<thead><tr><th scope="col">Slot unlocked</th><th scope="col">Milestone requirement</th></tr></thead>'
        f'<tbody>{ms_rows}</tbody></table></div>'
        f'<p>Pair your rune setup with two pre-run <a href="/poke-solaire/items/#held-table">Held Items</a> and test your build directly on {ext(GAME_URL, "pokesolaire.com")}.</p></section>'
        f'{faq_block(faqs)}'
        f'{related_html(manifest, slug)}</article></div>'
    )
    return page_shell(manifest, slug, title, desc, '/assets/poke-solaire/runes-wheel-1280.webp', 'database', body, use_tools=True, extra_head=crumbs_ld)


def build_bosses(data, manifest):
    slug = 'bosses'
    ver = data['meta']['client_version']
    bosses = data['bosses']['legendaries']
    cat_counts = data['bosses']['enemy_catalog']
    rings = data['bosses']['color_rings']
    weights = data['bosses']['weight_classes']
    rooms = data['bosses']['room_types']
    total_bestiary = cat_counts['total_non_boss'] + len(bosses)

    title = f'PokéSolaire Bosses: All {len(bosses)} Legendaries, Tells & Parry'
    desc = (
        f'Beat all {len(bosses)} PokéSolaire Legendary bosses in {ver}: Mewtwo, Darkrai, Giratina, '
        f'Rayquaza, Tyranitar & Garchomp stats, color rings, parry & weight rules.'
    )

    crumbs_vis, crumbs_ld = crumbs_html(manifest, slug)

    boss_rows = []
    for b in bosses:
        trait = 'Heavy poise' if b['heavy_poise'] else ('Levitates' if b['levitates'] else 'Grounded')
        boss_rows.append(
            f'<tr id="boss-{b["id"]}" data-row data-slug="{b["id"]}" data-name="{escape(b["name"].lower())}" '
            f'data-trait="{trait}" data-hp="{b["hp_mult"]}" data-speed="{b["speed"]}" data-combos="{b["total_combos"]}">'
            f'<td><strong>{escape(b["name"])}</strong> (#{escape(b["dex"])})</td>'
            f'<td>{escape(" / ".join(b["types"]))}</td>'
            f'<td>{b["hp_mult"]:.2f}× HP · {b["dmg_mult"]:.2f}× DMG</td>'
            f'<td>{b["speed"]:.1f}</td>'
            f'<td>{b["total_combos"]} ({b["phase2_combos"]} P2, {b["feint_combos"]} feints)</td>'
            f'<td>{escape(b["ultimate"])}</td>'
            f'<td>{escape(b["arena"])}</td></tr>'
        )
    boss_rows.append('<tr data-empty-row hidden><td colspan="7">No bosses match your current filter. Click Reset to view all 6 bosses.</td></tr>')

    boss_cards = []
    for b in bosses:
        extras = []
        if b['levitates']:
            extras.append('Levitates')
        if b['heavy_poise']:
            extras.append('Heavy poise')
        if b['sandstorm']:
            extras.append('Arena Sandstorm')
        extra_str = (' · ' + ', '.join(extras)) if extras else ''
        boss_cards.append(
            f'<div class="boss-card"><div class="boss-card-head"><h3>{escape(b["name"])}</h3><span class="pill pill-leg">{escape(" / ".join(b["types"]))}</span></div>'
            f'<div class="boss-stats"><span>HP {b["hp_mult"]:.2f}×</span><span>DMG {b["dmg_mult"]:.2f}×</span><span>Speed {b["speed"]:.1f}</span><span>{b["total_combos"]} combos</span></div>'
            f'<p><strong>Ultimate:</strong> {escape(b["ultimate"])}{escape(extra_str)}</p>'
            f'<p>{escape(b["counter_tip"])}</p></div>'
        )

    ring_classes = ['ring-red', 'ring-mag', 'ring-blue', 'ring-gold', 'ring-white', 'ring-green']
    ring_cards = ''.join(
        f'<div class="ring-card {ring_classes[i % len(ring_classes)]}"><h3>{escape(r["visual"])}</h3>'
        f'<p><strong>Meaning:</strong> {escape(r["meaning"])}</p>'
        f'<p><strong>Action:</strong> {escape(r["response"])}</p></div>'
        for i, r in enumerate(rings)
    )

    wt_rows = ''.join(
        f'<tr><td><strong>{escape(w["class"])}</strong></td><td>{escape(w["threshold"])}</td>'
        f'<td>{escape(w["dodge_speed"])}</td><td>{escape(w["dodge_stamina"])}</td>'
        f'<td>{escape(w["dodge_iframes"])}</td><td>{escape(w["perk"])}</td></tr>'
        for w in weights
    )

    room_rows = ''.join(
        f'<tr><td><strong>{escape(rm["room"])}</strong></td><td>{escape(rm["floor_themes"])}</td><td>{escape(rm["reward"])}</td></tr>'
        for rm in rooms
    )

    w_light, w_med, w_heavy = weights[0], weights[1], weights[2]
    faqs = [
        {
            'q': f'How many Legendary bosses are in PokéSolaire {ver}?',
            'a': f'There are {len(bosses)} Legendary/end-run bosses in the Bestiary (out of {total_bestiary} total entries): Mewtwo, Darkrai, Giratina, Rayquaza, Tyranitar and Garchomp. Each run selects a different final boss from your previous run.'
        },
        {
            'q': 'What does the magenta and white ring mean in boss fights?',
            'a': 'A magenta-and-white ring paired with the UNBLOCKABLE warning means neither blocking nor perfect parrying can stop the hit. You must dodge roll or sprint out of the marked zone.'
        },
        {
            'q': 'How do Light, Medium and Heavy weight classes change combat?',
            'a': f'Light Pokémon ({w_light["threshold"]}) gain {w_light["dodge_speed"]} dodge speed, {w_light["dodge_stamina"]} dodge stamina cost and {w_light["dodge_iframes"]} invulnerability frames. Medium Pokémon ({w_med["threshold"]}) use 1× baseline stats, while Heavy Pokémon ({w_heavy["threshold"]}) roll at {w_heavy["dodge_speed"]} speed, {w_heavy["dodge_stamina"]} stamina cost and {w_heavy["dodge_iframes"]} i-frames, but gain an uninterruptible golden poise aura while charging Heavy attacks.'
        }
    ]

    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#boss-table">All 6 Bosses</a>'
        '<a href="#counters">Boss counter tips</a>'
        f'<a href="#rings">{len(rings)} combat rings &amp; parry</a>'
        '<a href="#weight">Weight classes</a>'
        '<a href="#rooms">Rooms &amp; Bestiary</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    body = (
        f'<div class="wrap">{crumbs_vis}'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉSOLAIRE COMBAT &amp; BOSSES · {escape(ver)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p><strong>PokéSolaire {ver} features {len(bosses)} fixed-pattern Legendary bosses ({total_bestiary} Bestiary entries total): Tyranitar hits hardest with 1.30× HP and 1.15× damage, while Garchomp is fastest at 6.2 speed.</strong> '
        f'Parry flashing red rings with <strong>F</strong> (or RB/R1) right before impact, roll clear of magenta-and-white unblockables, and press <strong>Tab</strong> to swap elemental types mid-fight.</p></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED_HUMAN} · Client {escape(ver)}</p></header>'
        f'{toc}<article class="prose">'
        f'<section id="boss-table" data-psol-table data-noun="bosses"><h2>All {len(bosses)} Legendary Bosses stats table</h2>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="boss-q">Search boss or arena</label><input id="boss-q" type="search" data-filter-search placeholder="e.g. Darkrai, Dragon, Sand..."></div>'
        f'<div class="filter-field"><label for="boss-trait">Movement / poise</label><select id="boss-trait" data-filter-key="trait"><option value="">All traits</option><option value="Levitates">Levitates</option><option value="Heavy poise">Heavy poise</option><option value="Grounded">Grounded</option></select></div>'
        f'<div class="filter-field"><label for="boss-sort">Sort by</label><select id="boss-sort" data-sort-select data-default-sort="hp:desc:num"><option value="hp:desc:num">HP multiplier (high to low)</option><option value="speed:desc:num">Speed (fast to slow)</option><option value="combos:desc:num">Combo count (high to low)</option><option value="name:asc:str">Name (A-Z)</option></select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button></div>'
        f'<p class="filter-count" data-filter-count aria-live="polite">Showing {len(bosses)} of {len(bosses)} bosses</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All 6 PokéSolaire Legendary bosses"><table data-sort="hp">'
        f'<thead><tr><th scope="col">Boss</th><th scope="col">Types</th><th scope="col">HP &amp; DMG</th><th scope="col">Speed</th><th scope="col">Combos</th><th scope="col">Ultimate</th><th scope="col">Arena</th></tr></thead>'
        f'<tbody>{"".join(boss_rows)}</tbody></table></div>'
        f'{figure_html("bestiary-bosses", "PokéSolaire v2.1.1 Bestiary filtered to Bosses showing 0/165 defeated and all 6 Legendary boss cards: Mewtwo, Darkrai, Giratina, Rayquaza, Tyranitar and Garchomp", eager=True)}'
        f'</section>'
        f'<section id="counters"><h2>How to beat each Legendary Boss</h2>'
        f'<p>Every boss enters Phase 2 at lower health, unlocking additional feint chains (attacks that bait an early parry) and their signature Ultimate. Defeating 5 distinct bosses unlocks your 6th <a href="/poke-solaire/runes/#slots">Rune slot</a>.</p>'
        f'<div class="boss-grid">{"".join(boss_cards)}</div></section>'
        f'<section id="rings"><h2>{len(rings)} color-coded rings, blocking &amp; perfect parry</h2>'
        f'<p>Read all {len(rings)} visual indicators on the floor and around your Pokémon instead of guessing animations. Guard-broken enemies take a <strong>2.2× critical hit</strong> when punished:</p>'
        f'<div class="ring-list">{ring_cards}</div></section>'
        f'<section id="weight"><h2>Weight classes: Light, Medium &amp; Heavy dodge math</h2>'
        f'<p>PokéSolaire assigns every Pokémon a weight class based on its real Pokédex weight. Light Pokémon maximize dodge i-frames for hitless <a href="/poke-solaire/controls/#daily">Daily Ranking</a> runs, while Heavy Pokémon trade through trash mobs using golden-aura Heavy poise:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéSolaire weight class dodge modifiers"><table>'
        f'<thead><tr><th scope="col">Weight class</th><th scope="col">Weight range</th><th scope="col">Dodge speed</th><th scope="col">Dodge stamina</th><th scope="col">Dodge i-frames</th><th scope="col">Combat advantage</th></tr></thead>'
        f'<tbody>{wt_rows}</tbody></table></div></section>'
        f'<section id="rooms"><h2>Labyrinth room types &amp; {total_bestiary}-entry Bestiary</h2>'
        f'<p>The Bestiary tracks <strong>{total_bestiary} total entries</strong>: {cat_counts["minions"]} Minions (Esbirro), {cat_counts["elites"]} Elites (Élite), {cat_counts["rivals"]} Rivals and {len(bosses)} Legendary Bosses. Runs progress across Crypt, Ossuary and Cathedral themes with five room types:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Labyrinth room types and rewards"><table>'
        f'<thead><tr><th scope="col">Room type</th><th scope="col">Theme / label</th><th scope="col">Main reward</th></tr></thead>'
        f'<tbody>{room_rows}</tbody></table></div>'
        f'<p>Stack <a href="/poke-solaire/items/#blessings-table">parry and dodge Blessings</a> before entering the Throne room, or practice boss tells live at {ext(GAME_URL, "pokesolaire.com")}.</p></section>'
        f'{faq_block(faqs)}'
        f'{related_html(manifest, slug)}</article></div>'
    )
    return page_shell(manifest, slug, title, desc, '/assets/poke-solaire/bestiary-bosses-1280.webp', 'database', body, use_tools=True, extra_head=crumbs_ld)


def build_pokemon(data, manifest):
    slug = 'pokemon'
    ver = data['meta']['client_version']
    fams = data['pokemon']['families']
    banners = data['pokemon']['gacha_banners']
    timers = data['pokemon']['hatch_timers']
    perm_m = data['pokemon']['permanent_challenges']
    daily_m = data['pokemon']['daily_missions']
    total_species = sum(f['species_count'] for f in fams)
    c_leg = sum(1 for f in fams if f['rarity'] == 'Legendary')
    c_epic = sum(1 for f in fams if f['rarity'] == 'Epic')
    c_rare = sum(1 for f in fams if f['rarity'] == 'Rare')
    c_com = sum(1 for f in fams if f['rarity'] == 'Common')

    title = f'PokéSolaire Pokémon: All {len(fams)} Families ({total_species} Gen-1) & Eggs'
    desc = (
        f'All {len(fams)} Gen-1 PokéSolaire families ({total_species} Pokémon), Estelar/Brillo/Cobre gacha rates, '
        f'x10 Rare pity, Nest hatch timers, mid-run V-key evolutions and missions.'
    )

    crumbs_vis, crumbs_ld = crumbs_html(manifest, slug)

    banner_rows = ''.join(
        f'<tr><td><strong>{escape(b["name"])}</strong></td>'
        f'<td>{b["cost_1"]} Embers (×10: {b["cost_10"]:,})</td>'
        f'<td>{b["common_pct"]:.1f}%</td><td>{b["rare_pct"]:.1f}%</td>'
        f'<td>{b["epic_pct"]:.1f}%</td><td><strong>{b["legendary_pct"]:.1f}%</strong></td>'
        f'<td><strong>{b["shiny_pct"]:.1f}%</strong></td>'
        f'<td>{escape(b["note"])}</td></tr>'
        for b in banners
    )

    timer_rows = ''.join(
        f'<tr><td>{rarity_pill(t["rarity"])}</td><td>{t["minutes"]} min ({t["minutes"] / 60:.1f} h)</td>'
        f'<td>{t["room_drop_pct"]:.1f}%</td>'
        f'<td>{"Estelar Gacha only (1.5%)" if t["room_drop_pct"] == 0 else "Rooms, chests, sanctuaries, missions & Gacha"}</td></tr>'
        for t in timers
    )

    fam_rows = []
    for f in fams:
        bname = clean_name(f['base_name'])
        chain = clean_name(f['evolution_chain'])
        fam_rows.append(
            f'<tr id="mon-{f["slug"]}" data-row data-slug="{f["slug"]}" data-name="{escape(bname.lower())}" '
            f'data-dex="{f["dex_num"]}" data-rarity="{escape(f["rarity"])}" data-stages="{f["evo_stages"]}">'
            f'<td>#{escape(f["dex"])}</td>'
            f'<td><strong>{escape(bname)}</strong></td>'
            f'<td>{rarity_pill(f["rarity"])}</td>'
            f'<td>{escape(chain)} ({f["species_count"]})</td>'
            f'<td>{f["hatch_minutes"]} min</td>'
            f'<td>{escape(f["obtainable_via"])}</td></tr>'
        )
    fam_rows.append('<tr data-empty-row hidden><td colspan="6">No Pokémon families match your filters. Click Reset to view all entries.</td></tr>')

    perm_rows = ''.join(
        f'<tr><td>{escape(m["goal"])}</td><td>{escape(m["rewards"])}</td></tr>' for m in perm_m
    )
    daily_rows = ''.join(
        f'<tr><td>{escape(m["goal"])}</td><td>{escape(m["reward"])}</td></tr>' for m in daily_m
    )

    faqs = [
        {
            'q': 'Which Gacha machine should you pull first in PokéSolaire?',
            'a': 'Pull ×10 on ESTELAR (1,350 Embers, 10% cheaper than single pulls) if you want the 5 Gen-1 Legendaries (Articuno, Zapdos, Moltres, Mewtwo, Mew) because Estelar is the only banner with a 1.5% Legendary rate. Switch to BRILLO (1,080 Embers for ×10) only when hunting Shinies at 8.0%.'
        },
        {
            'q': 'How do you evolve your Pokémon during a run?',
            'a': 'Build Mastery on a Pokémon (or spend Rare Candies from eggs/missions) to unlock its evolution stages. Inside a run, defeat enemies to fill the Evolution bar, then press V when prompted to evolve mid-battle; fully evolved Pokémon upgrade their moves to stronger "Gran..." versions.'
        },
        {
            'q': 'How fast do eggs hatch in The Nest?',
            'a': 'Base hatch timers are 30 min (Common), 120 min (Rare), 360 min (Epic) and 720 min (Legendary). Every room cleared advances all incubating eggs by 4 minutes, chest Incense advances them by 30 minutes, and several Daily Missions cut another 30 minutes.'
        },
        {
            'q': 'Are there promo codes for free eggs or Embers?',
            'a': 'No. Client v2.1.1 has no promo or gift-code box. Earn free Common, Rare and Epic eggs plus Rare Candies and Embers from the 8 permanent challenge tracks, 3 daily missions, and Daily Runs.'
        }
    ]

    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#roster-table">All 79 Families (151 Gen-1)</a>'
        '<a href="#gacha">3 Egg Gacha banners</a>'
        '<a href="#evolutions">Mid-run evolution &amp; Nest</a>'
        '<a href="#picks">Starter &amp; weight picks</a>'
        '<a href="#missions">Free egg missions</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    body = (
        f'<div class="wrap">{crumbs_vis}'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉSOLAIRE ROSTER &amp; EGGS · {escape(ver)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p><strong>PokéSolaire {ver} includes all {total_species} Gen-1 Pokémon across {len(fams)} unlockable families: {c_com} Common, {c_rare} Rare, {c_epic} Epic and {c_leg} Legendary.</strong> '
        f'Room drops never yield Legendary eggs (0% rate) — pull <strong>×10 on ESTELAR</strong> (1,350 Embers, 1.5% Legendary) for Mewtwo/Mew/Birds, or <strong>BRILLO</strong> (8.0% Shiny) for Shiny hunting.</p></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED_HUMAN} · Client {escape(ver)}</p></header>'
        f'{toc}<article class="prose">'
        f'<section id="roster-table" data-psol-table data-noun="Pokémon families"><h2>All {len(fams)} Gen-1 families ({total_species} Pokémon)</h2>'
        f'<p>Unlocking a base form unlocks its entire evolution family for mid-run evolution. Search any Gen-1 name (base or evolved) or filter by egg rarity:</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="mon-q">Search any Gen-1 Pokémon</label><input id="mon-q" type="search" data-filter-search placeholder="e.g. Charizard, Eevee, Mewtwo, Gengar..."></div>'
        f'<div class="filter-field"><label for="mon-rar">Egg rarity</label><select id="mon-rar" data-filter-key="rarity"><option value="">All rarities ({len(fams)})</option><option value="Legendary">Legendary ({c_leg})</option><option value="Epic">Epic ({c_epic})</option><option value="Rare">Rare ({c_rare})</option><option value="Common">Common ({c_com})</option></select></div>'
        f'<div class="filter-field"><label for="mon-stg">Evolution stages</label><select id="mon-stg" data-filter-key="stages"><option value="">All stages</option><option value="3">3-stage lines</option><option value="2">2-stage lines</option><option value="1">Single-stage</option></select></div>'
        f'<div class="filter-field"><label for="mon-sort">Sort by</label><select id="mon-sort" data-sort-select data-default-sort="dex:asc:num"><option value="dex:asc:num">Pokédex # (001-151)</option><option value="name:asc:str">Name (A-Z)</option><option value="stages:desc:num">Evolution stages (3 to 1)</option></select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button></div>'
        f'<p class="filter-count" data-filter-count aria-live="polite">Showing {len(fams)} of {len(fams)} Pokémon families</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All 79 Gen-1 PokéSolaire Pokémon families"><table data-sort="dex">'
        f'<thead><tr><th scope="col">Dex #</th><th scope="col">Base Pokémon</th><th scope="col">Egg rarity</th><th scope="col">Evolution family (count)</th><th scope="col">Hatch time</th><th scope="col">How to unlock</th></tr></thead>'
        f'<tbody>{"".join(fam_rows)}</tbody></table></div></section>'
        f'<section id="gacha"><h2>3 Egg Gacha banners compared (×10 discount &amp; pity)</h2>'
        f'<p>Pulling <strong>×10</strong> on any machine costs <strong>9× the single-pull price</strong> (10% discount) and guarantees at least <strong>1 Rare</strong> if all 10 rolls land on Common. Duplicate unlocks convert into <strong>Rare Candies</strong> once a family is owned:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéSolaire Gacha banner rates"><table>'
        f'<thead><tr><th scope="col">Banner</th><th scope="col">Cost (×1 / ×10)</th><th scope="col">Common</th><th scope="col">Rare</th><th scope="col">Epic</th><th scope="col">Legendary</th><th scope="col">Shiny</th><th scope="col">Best use</th></tr></thead>'
        f'<tbody>{banner_rows}</tbody></table></div>'
        f'{figure_html("gacha-banners", "PokéSolaire v2.1.1 Gacha screen showing the three pixel egg machines Estelar, Brillo and Cobre with Estelar odds and x1/x10 pull buttons", eager=True)}'
        f'</section>'
        f'<section id="evolutions"><h2>The Nest hatch timers &amp; mid-run evolutions</h2>'
        f'<p>Eggs collected from rooms, chests, sanctuaries, missions and Daily Runs incubate inside <strong>The Nest</strong>. Every room you clear speeds up all incubating eggs by <strong>4 minutes</strong>, and Incense from chests speeds them up by <strong>30 minutes</strong>:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Egg hatch timers and room drop rates"><table>'
        f'<thead><tr><th scope="col">Egg rarity</th><th scope="col">Base hatch time</th><th scope="col">Room drop chance</th><th scope="col">Sources</th></tr></thead>'
        f'<tbody>{timer_rows}</tbody></table></div>'
        f'{figure_html("eggs-nest", "PokéSolaire v2.1.1 The Nest incubator screen noting that each cleared room advances egg timers by 4 minutes and chest Incense advances them by 30 minutes")}'
        f'<p><strong>Mid-run evolution:</strong> Raise a Pokémon&rsquo;s Mastery through runs (or feed Rare Candies) to unlock its next stage. During combat, defeat enemies to fill the Evolution bar (boosted by the <a href="/poke-solaire/runes/#rune-ger">Ger rune</a>) and press <strong>V</strong> when prompted. Reaching final evolution upgrades every equipped attack to its stronger <strong>Gran…</strong> tier.</p></section>'
        f'<section id="picks"><h2>Practical partner picks by weight class &amp; progression</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3>Best starter path (0 Embers)</h3><p>Start with <strong>Pikachu</strong> (Light class, 1.08× dodge speed and i-frames) plus your free starter egg. Use <strong>Tab</strong> to pivot types against early dungeon resistances, and invest early Embers into <a href="/poke-solaire/runes/#rune-ur">Ur</a> and <a href="/poke-solaire/runes/#rune-ken">Cen</a> before rolling Gacha.</p></div>'
        f'<div class="info-card"><h3>High-value Epic targets</h3><p>The 9 Epic families — especially <strong>Charmander (Charizard)</strong>, <strong>Bulbasaur (Venusaur)</strong>, <strong>Squirtle (Blastoise)</strong>, <strong>Dratini (Dragonite)</strong>, <strong>Eevee</strong> and <strong>Snorlax</strong> (Heavy poise) — cover all three <a href="/poke-solaire/bosses/#weight">weight classes</a> and come free from Epic Eggs in Daily Runs and permanent milestones.</p></div>'
        f'<div class="info-card"><h3>Endgame Legendary goals</h3><p>Save 1,350 Embers per ×10 pull on <strong>ESTELAR</strong> for <strong>Articuno, Zapdos, Moltres, Mewtwo</strong> and <strong>Mew</strong>. Do not spend Embers on COBRE once your Common/Rare roster fills up.</p></div>'
        f'</div></section>'
        f'<section id="missions"><h2>Free Eggs, Rare Candies &amp; Embers (Permanent &amp; Daily Missions)</h2>'
        f'<p>There are no promo codes in client {escape(ver)}. Instead, complete the permanent challenge tracks and the 3 rotating Daily Missions (drawn from the 8-mission pool below) alongside <a href="/poke-solaire/controls/#daily">Daily Runs</a> (1 Epic Gen-1 Egg per win):</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Permanent egg and candy challenges"><table>'
        f'<thead><tr><th scope="col">Permanent challenge track</th><th scope="col">Tier rewards</th></tr></thead>'
        f'<tbody>{perm_rows}</tbody></table></div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Daily mission pool"><table>'
        f'<thead><tr><th scope="col">Daily mission pool (3 active per day)</th><th scope="col">Reward</th></tr></thead>'
        f'<tbody>{daily_rows}</tbody></table></div>'
        f'<p>Pair your unlocked partner with two pre-run <a href="/poke-solaire/items/">Held Items</a> and launch a run at {ext(GAME_URL, "pokesolaire.com")}.</p></section>'
        f'{faq_block(faqs)}'
        f'{related_html(manifest, slug)}</article></div>'
    )
    return page_shell(manifest, slug, title, desc, '/assets/poke-solaire/gacha-banners-1280.webp', 'database', body, use_tools=True, extra_head=crumbs_ld)


def build_items(data, manifest):
    slug = 'items'
    ver = data['meta']['client_version']
    blessings = data['items']['blessings']
    held = data['items']['held_items']
    shop = data['items']['shop_items']
    c_gen = sum(1 for h in held if h['group'] == 'General Gear')
    c_typ = sum(1 for h in held if h['group'] != 'General Gear')

    title = 'PokéSolaire Blessings, Held Items & Shop Database'
    desc = (
        f'Every PokéSolaire {ver} Blessing ({len(blessings)}), two-slot Held Item ({len(held)}) '
        f'and Gimmighoul Bazar shop item ({len(shop)}) with Orb prices, scaling formulas and top gear combos.'
    )

    crumbs_vis, crumbs_ld = crumbs_html(manifest, slug)

    b_rows = []
    for b in blessings:
        uniq = ' (Unique)' if b['unique'] else ''
        b_rows.append(
            f'<tr id="blessing-{b["id"]}" data-row data-slug="{b["id"]}" data-name="{escape(b["name"].lower())}" '
            f'data-category="{escape(b["category"])}" data-rarity="{escape(b["rarity"])}">'
            f'<td><strong>{escape(b["name"])}</strong>{uniq}</td>'
            f'<td>{rarity_pill(b["rarity"])}</td>'
            f'<td>{escape(b["category"])}</td>'
            f'<td>{escape(b["effect"])}</td></tr>'
        )
    b_rows.append('<tr data-empty-row hidden><td colspan="4">No blessings match your filters. Click Reset to show all blessings.</td></tr>')

    h_rows = []
    for h in held:
        h_rows.append(
            f'<tr id="held-{h["id"]}" data-row data-slug="{h["id"]}" data-name="{escape(h["name"].lower())}" '
            f'data-group="{escape(h["group"])}" data-rarity="{escape(h["rarity"])}">'
            f'<td><strong>{escape(h["name"])}</strong></td>'
            f'<td>{rarity_pill(h["rarity"])}</td>'
            f'<td>{escape(h["group"])}</td>'
            f'<td>{escape(h["effect"])}</td></tr>'
        )
    h_rows.append('<tr data-empty-row hidden><td colspan="4">No held items match your filters. Click Reset to show all items.</td></tr>')

    s_rows = ''.join(
        f'<tr><td><strong>{escape(it["name"])}</strong></td><td>{escape(it["category"])}</td>'
        f'<td><strong>{it["price_orbs"]} Orbs</strong></td><td>{it["stock"]}</td>'
        f'<td>{escape(it["effect"])}</td></tr>'
        for it in shop
    )

    faqs = [
        {
            'q': 'How many Held Items can you equip before a run in PokéSolaire?',
            'a': f'Every Pokémon has 2 pre-run Held Item slots chosen from {len(held)} total items ({c_gen} general gear pieces and {c_typ} elemental +20% type boosters). Held Items stay equipped across rooms, while Bazar shop items apply only to the current run.'
        },
        {
            'q': 'What are the 3 Unique Legendary Blessings?',
            'a': 'Sacred Feather (revive once per run with 50% HP), Blood Pact (+60% all damage at the cost of -30% Max HP), and Arceus\'s Blessing (levels up every Blessing you already hold by +1).'
        },
        {
            'q': 'What should you buy first at the Gimmighoul Bazar shop?',
            'a': 'Focus Sash (110 Orbs) gives boss insurance, Leftovers (95 Orbs) sustains long rooms, and Golden Sitrus Berry (90 Orbs, stacks 3×) permanently upgrades every berry heal for the run. Grab Leppa Berry (75 Orbs) if you want an instant Ultimate charge for the Throne room.'
        }
    ]

    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#combos">Best 2-slot gear combos</a>'
        '<a href="#blessings-table">All 38 Blessings DB</a>'
        '<a href="#held-table">All 29 Held Items DB</a>'
        '<a href="#shop-table">All 14 Bazar Shop items</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    body = (
        f'<div class="wrap">{crumbs_vis}'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉSOLAIRE ITEMS &amp; BLESSINGS · {escape(ver)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p><strong>PokéSolaire {ver} splits power into three layers: {len(blessings)} in-run Blessings, {len(held)} pre-run Held Items (2 equipment slots: {c_gen} general + {c_typ} elemental +20% boosters), and {len(shop)} Gimmighoul Bazar shop items (40–110 Orbs).</strong> '
        f'For consistent boss clears, pair <strong>Focus Sash + Life Orb</strong> (or <strong>Shell Bell + Choice Band/Specs</strong>) and prioritize Sacred Feather or Arceus&rsquo;s Blessing in late rooms.</p></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED_HUMAN} · Client {escape(ver)}</p></header>'
        f'{toc}<article class="prose">'
        f'<section id="combos"><h2>Best 2-slot Held Item loadouts</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3>Boss burst (high DPS)</h3><p><a href="#held-vidasfera">Life Orb</a> (+25% damage, -15% HP) + <a href="#held-banda-focus">Focus Sash</a> (survive 1 lethal hit per room). Focus Sash cancels Life Orb&rsquo;s one-shot risk against <a href="/poke-solaire/bosses/">Phase 2 bosses</a>.</p></div>'
        f'<div class="info-card"><h3>Physical or Special specialist</h3><p><a href="#held-cinta-elegida">Choice Band</a> (+15% physical) or <a href="#held-gafas-elegidas">Choice Specs</a> (+15% special) + matching <strong>+20% Type Booster</strong> (such as Magnet, Charcoal or Dragon Fang).</p></div>'
        f'<div class="info-card"><h3>Safe sustain &amp; learning</h3><p><a href="#held-campana-concha">Shell Bell</a> (8% lifesteal) + <a href="#held-chaleco-asalto">Assault Vest</a> (-20% damage taken) or <a href="#held-restos">Leftovers</a> (+1 HP/s). Strong with <a href="/poke-solaire/runes/#rune-beorc">Beorc</a>.</p></div>'
        f'<div class="info-card"><h3>Shop &amp; Orb economy</h3><p><a href="#held-amuleto">Amulet Coin</a> (+30% Orbs) + <a href="#held-panuelo-elegido">Choice Scarf</a> (+12% speed) to buy out Focus Sash, Leftovers and Golden Sitrus Berries in every Bazar.</p></div>'
        f'</div>'
        f'{figure_html("companion-campfire", "PokéSolaire v2.1.1 campfire preparation screen before entering the labyrinth, where you change your companion, equipped moves and two Held Item slots", eager=True)}'
        f'</section>'
        f'<section id="blessings-table" data-psol-table data-noun="blessings"><h2>All {len(blessings)} in-run Blessings</h2>'
        f'<p>Offered after clearing Wild Lair and Executioner rooms. Stack multiple levels of the same Blessing to trigger <strong>Arceus&rsquo;s Blessing</strong> (+1 level to all current blessings) for massive value:</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="bl-q">Search blessing</label><input id="bl-q" type="search" data-filter-search placeholder="e.g. parry, heal, Arceus, berry..."></div>'
        f'<div class="filter-field"><label for="bl-cat">Category</label><select id="bl-cat" data-filter-key="category"><option value="">All categories</option><option value="Offense">Offense</option><option value="Defense">Defense</option><option value="Utility">Utility</option></select></div>'
        f'<div class="filter-field"><label for="bl-rar">Rarity</label><select id="bl-rar" data-filter-key="rarity"><option value="">All rarities</option><option value="Legendary">Legendary</option><option value="Epic">Epic</option><option value="Rare">Rare</option><option value="Common">Common</option></select></div>'
        f'<div class="filter-field"><label for="bl-sort">Sort by</label><select id="bl-sort" data-sort-select data-default-sort="name:asc:str"><option value="name:asc:str">Name (A-Z)</option><option value="rarity:asc:str">Rarity</option><option value="category:asc:str">Category</option></select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button></div>'
        f'<p class="filter-count" data-filter-count aria-live="polite">Showing {len(blessings)} of {len(blessings)} blessings</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All 38 PokéSolaire blessings"><table data-sort="name">'
        f'<thead><tr><th scope="col">Blessing</th><th scope="col">Rarity</th><th scope="col">Category</th><th scope="col">Effect &amp; level scaling</th></tr></thead>'
        f'<tbody>{"".join(b_rows)}</tbody></table></div></section>'
        f'<section id="held-table" data-psol-table data-noun="held items"><h2>All {len(held)} pre-run Held Items (2 slots)</h2>'
        f'<p>Equip up to two Held Items before starting a run. All {c_typ} elemental items give a clean <strong>+20% damage bonus</strong> to moves of their matching type:</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="hi-q">Search held item</label><input id="hi-q" type="search" data-filter-search placeholder="e.g. Focus Sash, Magnet, crit..."></div>'
        f'<div class="filter-field"><label for="hi-grp">Group</label><select id="hi-grp" data-filter-key="group"><option value="">All ({len(held)})</option><option value="General Gear">General Gear ({c_gen})</option><option value="Type Booster (+20%)">Type Booster (+20%) ({c_typ})</option></select></div>'
        f'<div class="filter-field"><label for="hi-rar">Rarity</label><select id="hi-rar" data-filter-key="rarity"><option value="">All rarities</option><option value="Epic">Epic</option><option value="Rare">Rare</option><option value="Common">Common</option></select></div>'
        f'<div class="filter-field"><label for="hi-sort">Sort by</label><select id="hi-sort" data-sort-select data-default-sort="group:asc:str"><option value="group:asc:str">Group (General first)</option><option value="name:asc:str">Name (A-Z)</option></select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button></div>'
        f'<p class="filter-count" data-filter-count aria-live="polite">Showing {len(held)} of {len(held)} held items</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All 29 PokéSolaire held items"><table data-sort="group">'
        f'<thead><tr><th scope="col">Held Item</th><th scope="col">Rarity</th><th scope="col">Group</th><th scope="col">Effect</th></tr></thead>'
        f'<tbody>{"".join(h_rows)}</tbody></table></div></section>'
        f'<section id="shop-table"><h2>All {len(shop)} Gimmighoul Bazar shop items</h2>'
        f'<p>Spend Orbs earned from combat rooms whenever a Bazar room appears. Belt consumables are cycled with <strong>C</strong> and triggered with <strong>R</strong> (see <a href="/poke-solaire/controls/">Controls</a>):</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All 14 Bazar shop items"><table>'
        f'<thead><tr><th scope="col">Shop item</th><th scope="col">Category</th><th scope="col">Price</th><th scope="col">Stock</th><th scope="col">Effect</th></tr></thead>'
        f'<tbody>{s_rows}</tbody></table></div>'
        f'<p>Combine your favorite gear with <a href="/poke-solaire/runes/">24 Runes</a> and test them live on {ext(GAME_URL, "pokesolaire.com")}.</p></section>'
        f'{faq_block(faqs)}'
        f'{related_html(manifest, slug)}</article></div>'
    )
    return page_shell(manifest, slug, title, desc, '/assets/poke-solaire/companion-campfire-1280.webp', 'database', body, use_tools=True, extra_head=crumbs_ld)


def build_controls(data, manifest):
    slug = 'controls'
    ver = data['meta']['client_version']
    kb = data['controls']['keyboard_defaults']
    fixed_v = data['controls']['fixed_evolution_key']
    gp = data['controls']['gamepad_defaults']
    sc = data['controls']['scoring']
    kb_count = data['counts']['keyboard_defaults']

    title = 'PokéSolaire Controls, Mobile, Lag Fixes & Daily Score'
    desc = (
        f'All {kb_count} remappable PokéSolaire keyboard binds plus fixed V evolve key, gamepad layout, '
        f'mobile touch, 6 GPU lag fixes and exact Daily Ranking formula.'
    )

    crumbs_vis, crumbs_ld = crumbs_html(manifest, slug)

    kb_rows = ''.join(
        f'<tr><td><strong>{escape(k["action"])}</strong></td><td><code>{escape(k["key"])}</code></td><td><code>{escape(k["code"])}</code></td></tr>'
        for k in kb
    )
    kb_rows += (
        f'<tr><td><strong>{escape(fixed_v["action"])}</strong></td>'
        f'<td><code>{escape(fixed_v["key"])}</code></td>'
        f'<td><code>{escape(fixed_v["code"])}</code></td></tr>'
    )
    gp_rows = ''.join(
        f'<tr><td><strong>{escape(g["action"])}</strong></td><td><code>{escape(g["button"].replace("✕", "Cross").replace("○", "Circle").replace("□", "Square").replace("△", "Triangle"))}</code></td></tr>'
        for g in gp
    )

    faqs = [
        {
            'q': 'How do you switch elemental types and attacks during combat?',
            'a': 'Press Tab on keyboard (View/Share on gamepad) to switch your active elemental type on the fly. Press Z to swap between your 2 equipped Normal attacks, X to swap between your 2 Heavy attacks, and C to cycle belt items.'
        },
        {
            'q': 'Can you play PokéSolaire on a phone or Android browser?',
            'a': 'Yes. Rotate your device into landscape orientation and tap for fullscreen. Drag on the left half to move (push to the outer edge to sprint), drag on the right half to turn the camera, tap dodge to roll, and hold block right before impact to parry.'
        },
        {
            'q': 'How is the PokéSolaire Daily Ranking score calculated?',
            'a': (
                f'Cleared rooms (up to {sc["max_rooms_counted"]:,}) give {sc["room_cleared"]:,} points each, '
                f'clean hitless rooms add {sc["clean_room_bonus"]} (capped at cleared rooms), '
                f'run-total perfect parries add {sc["perfect_parry"]} (capped at {sc["max_parries_per_room"]} × cleared rooms), '
                f'and run-total perfect dodges add {sc["perfect_dodge"]} (capped at {sc["max_dodges_per_room"]} × cleared rooms). '
                f'Defeated Mimics add +{sc["mimic_bonus_pct"]}% each up to min({sc["max_mimics_counted"]}, cleared rooms), and the final total floors to an integer.'
            )
        }
    ]

    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#keyboard">17 binds + V evolve</a>'
        '<a href="#gamepad">Gamepad buttons</a>'
        '<a href="#mobile">Mobile touch play</a>'
        '<a href="#lag-fixes">6 GPU &amp; FPS lag fixes</a>'
        '<a href="#daily">Daily Run &amp; score math</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    # First screen includes the keyboard defaults table before the first H2 (satisfies F7 platform gate)
    body = (
        f'<div class="wrap">{crumbs_vis}'
        f'<header class="article-head" id="guide"><p class="eyebrow">POKÉSOLAIRE CONTROLS &amp; PLATFORM · {escape(ver)}</p>'
        f'<h1>{escape(title)}</h1>'
        f'<div class="answer"><p><strong>PokéSolaire runs free in PC and mobile browsers with {kb_count} remappable keyboard binds (WASD move, Space roll, F block/parry, J/K/E attacks, Tab switch type) plus a fixed V key to evolve mid-run, full controller support, and landscape touch controls.</strong> '
        f'If the 3D scene lags, open <strong>Settings → Optimize</strong> to enable browser hardware acceleration and cap FPS at 60.</p></div>'
        f'<p class="byline">Megabonk.org · Updated {UPDATED_HUMAN} · Client {escape(ver)}</p></header>'
        f'{toc}<article class="prose">'
        f'<div id="keyboard" class="table-wrap" tabindex="0" role="region" aria-label="PokéSolaire default keyboard controls"><table>'
        f'<thead><tr><th scope="col">Action</th><th scope="col">Default key</th><th scope="col">Key code / binding</th></tr></thead>'
        f'<tbody>{kb_rows}</tbody></table></div>'
        f'<section id="keyboard-screen"><h2>Remapping keyboard &amp; camera sensitivity</h2>'
        f'<p>Open <strong>Settings → Keyboard</strong> to rebind any key, adjust camera sensitivity (default 100%) or invert the vertical axis. You can also view your live bindings mid-session inside the <strong>Codex</strong> Controls tab.</p>'
        f'{figure_html("settings-keyboard", "PokéSolaire v2.1.1 Settings Keyboard tab showing camera sensitivity and all remappable combat keys from W/S/A/D and Space to Tab and Q", eager=True)}'
        f'</section>'
        f'<section id="gamepad"><h2>Gamepad controller mapping (Xbox &amp; PlayStation)</h2>'
        f'<p>Connect any standard controller and press a button inside <strong>Settings → Gamepad</strong> to activate controller prompts. The live layout maps movement and camera to both sticks:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéSolaire gamepad buttons"><table>'
        f'<thead><tr><th scope="col">Action</th><th scope="col">Gamepad button</th></tr></thead>'
        f'<tbody>{gp_rows}</tbody></table></div></section>'
        f'<section id="mobile"><h2>Mobile &amp; Android touch controls</h2>'
        f'<p>No APK or emulator is needed — open {ext(GAME_URL, "pokesolaire.com")} directly in Chrome or Safari on your phone and rotate to <strong>landscape mode</strong>:</p>'
        f'<ul><li><strong>Move &amp; sprint:</strong> Drag your thumb on the left half of the screen; push to the outer edge to sprint.</li>'
        f'<li><strong>Camera:</strong> Drag across the right half of the screen to rotate the 3D camera.</li>'
        f'<li><strong>Dodge &amp; parry:</strong> Tap Dodge to roll; hold Block to raise your blue guard bubble, or press it right before impact for a golden perfect parry.</li>'
        f'<li><strong>Swap moves:</strong> Tap the attack-switch icons beside Light and Heavy to alternate between your two equipped moves.</li></ul></section>'
        f'<section id="lag-fixes"><h2>6 official GPU &amp; FPS lag fixes (Settings → Optimize)</h2>'
        f'<p>Because PokéSolaire renders a 2.5D Three.js scene in WebGL, integrated graphics or browser power saving can cap frame rate. Follow the six checks listed inside <strong>Settings → Optimize</strong>:</p>'
        f'<ol>'
        f'<li><strong>Laptop with two GPUs:</strong> Open Windows Settings → System → Display → Graphics, add your browser, set it to <strong>High performance</strong>, and restart the browser.</li>'
        f'<li><strong>Hardware acceleration:</strong> Turn it on in your browser System settings and confirm WebGL reports <em>Hardware accelerated</em> at <code>chrome://gpu</code> or <code>edge://gpu</code>.</li>'
        f'<li><strong>Graphics quality:</strong> Lower Quality to Balanced or Low in Settings → Graphics.</li>'
        f'<li><strong>FPS limit:</strong> Set the FPS cap to <strong>60</strong> instead of Unlimited for steadier frame pacing on laptops.</li>'
        f'<li><strong>Efficiency mode:</strong> Disable Efficiency mode in Microsoft Edge (Settings → System) and plug laptops into power.</li>'
        f'<li><strong>Tabs &amp; extensions:</strong> Close heavy background tabs and test in a private window to rule out extension overhead.</li>'
        f'</ol>'
        f'{figure_html("settings-optimize", "PokéSolaire v2.1.1 Settings Optimize tab displaying detected GPU status and the 6 official browser WebGL performance fixes")}'
        f'</section>'
        f'<section id="daily"><h2>Daily Run rules &amp; exact Ranking score formula</h2>'
        f'<p>The <strong>Daily Run (Diaria)</strong> gives every trainer the exact same seeded dungeon with 3 rotating modifiers (such as a target room floor, a loaned Pokémon for the day, or no special attacks) and <strong>one try per day</strong>. Clearing the goal awards an <strong>Epic First Generation Egg</strong> (cloud account required for global ranking submission):</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéSolaire ranking scoring formula"><table>'
        f'<thead><tr><th scope="col">Score component</th><th scope="col">Points</th><th scope="col">Run-total cap / rule</th></tr></thead>'
        f'<tbody>'
        f'<tr><td><strong>Room cleared</strong></td><td>+{sc["room_cleared"]:,}</td><td>Capped at {sc["max_rooms_counted"]:,} cleared rooms</td></tr>'
        f'<tr><td><strong>Clean room (hitless)</strong></td><td>+{sc["clean_room_bonus"]}</td><td>Run total capped at cleared rooms</td></tr>'
        f'<tr><td><strong>Perfect parry</strong></td><td>+{sc["perfect_parry"]}</td><td>Run total capped at {sc["max_parries_per_room"]} × cleared rooms</td></tr>'
        f'<tr><td><strong>Perfect dodge</strong></td><td>+{sc["perfect_dodge"]}</td><td>Run total capped at {sc["max_dodges_per_room"]} × cleared rooms</td></tr>'
        f'<tr><td><strong>Mimics defeated</strong></td><td>+{sc["mimic_bonus_pct"]}% each</td><td>Counted up to min({sc["max_mimics_counted"]}, cleared rooms); final score floors to integer</td></tr>'
        f'</tbody></table></div>'
        f'<p><strong>Worked example:</strong> {escape(sc["example_calc"])}.</p>'
        f'{figure_html("daily-run", "PokéSolaire v2.1.1 Daily Run modal showing the shared daily seed, three active run modifiers and the Epic First Generation Egg reward")}'
        f'<p>Master <a href="/poke-solaire/bosses/#rings">parry and unblockable rings</a> to farm hitless room bonuses, and unlock <a href="/poke-solaire/runes/">24 Runes</a> to push deeper floors.</p></section>'
        f'{faq_block(faqs)}'
        f'{related_html(manifest, slug)}</article></div>'
    )
    return page_shell(manifest, slug, title, desc, '/assets/poke-solaire/settings-keyboard-1280.webp', 'platform', body, extra_head=crumbs_ld)


BUILDERS = {
    '': build_hub,
    'runes': build_runes,
    'bosses': build_bosses,
    'pokemon': build_pokemon,
    'items': build_items,
    'controls': build_controls,
}


def build():
    data, manifest = load_sources()
    for slug, fn in BUILDERS.items():
        out_path = ROOT / ('poke-solaire/index.html' if not slug else f'poke-solaire/{slug}/index.html')
        out_path.parent.mkdir(parents=True, exist_ok=True)
        html = fn(data, manifest)
        if not slug:
            html = decorate(ROUTE, html)
            # Ensure default src matches declared 1280x889 dimensions for language capture
            html = html.replace(
                '<img src="/assets/poke-solaire/language-800.webp"',
                '<img src="/assets/poke-solaire/language-1280.webp"',
                1,
            )
        write_html(out_path, html, encoding='utf-8')
    # Preserve idempotent root entry / privacy checks (no-op when already present)
    idx_f = ROOT / 'index.html'
    if idx_f.exists():
        text = idx_f.read_text(encoding='utf-8')
        if 'id="poke-solaire-game-entry"' not in text:
            text = text.replace(
                '<div class="route-grid">',
                '<div class="route-grid"><a class="route-card" id="poke-solaire-game-entry" href="/poke-solaire/"><h3>PokéSolaire</h3><p>Free Pokémon soulslike browser roguelike: play the original in a click-loaded window, switch the client to English and check same-name games.</p><span class="route-link">Play &amp; start guide →</span></a>',
                1,
            )
            write_html(idx_f, text, encoding='utf-8')
    priv_f = ROOT / 'privacy-policy.html'
    if priv_f.exists():
        text = priv_f.read_text(encoding='utf-8')
        if 'id="poke-solaire"' not in text:
            text = text.replace(
                '</body>',
                '<h2 id="poke-solaire">PokéSolaire game window</h2><p>Updated 25 December 2026. Clicking Play loads the original game from pokesolaire.com, including its resources and services.</p></body>',
                1,
            )
            write_html(priv_f, text, encoding='utf-8')
    print(f'Built {len(BUILDERS)} PokéSolaire pages ({data["meta"]["client_version"]}); hub title={len(HUB_TITLE)} chars, desc={len(HUB_DESC)} chars.')


def self_test():
    """Verify single-source-of-truth counts via in-memory mutation assertions (00 §0.2 #5)."""
    data, manifest = load_sources()
    # 1. Baseline build assertions
    h_runes = build_runes(data, manifest)
    h_bosses = build_bosses(data, manifest)
    h_pokemon = build_pokemon(data, manifest)
    h_items = build_items(data, manifest)
    h_controls = build_controls(data, manifest)
    h_hub = build_hub(data, manifest)

    checks = [
        (h_runes, 'All 24 Runes', 'Showing 24 of 24 runes'),
        (h_bosses, 'All 6 Legendary Bosses', '0.94× i-frames'),
        (h_pokemon, 'All 79 Gen-1 families (151 Pokémon)', 'id="mon-nidoran-f"'),
        (h_pokemon, 'id="mon-nidoran-m"', 'Showing 79 of 79 Pokémon families'),
        (h_items, 'All 38 in-run Blessings', 'All 29 pre-run Held Items'),
        (h_controls, '17 remappable PokéSolaire keyboard binds', '2,750 pts'),
        (h_hub, f'<title>{HUB_TITLE}</title>', '24 Runes'),
    ]
    for html, s1, s2 in checks:
        if s1 not in html or s2 not in html:
            raise RuntimeError(f'Baseline self-test failed: missing {s1!r} or {s2!r}')

    # Verify unique Pokémon slugs and real srcset descriptors (no fake 1280w on smaller crops)
    slugs = [f['slug'] for f in data['pokemon']['families']]
    if len(slugs) != len(set(slugs)):
        raise RuntimeError('Duplicate pokemon family slugs detected')
    for bad in ('bestiary-bosses-1280.webp 1280w', 'gacha-banners-1280.webp 1280w', 'daily-run-1280.webp 1280w'):
        if bad in h_bosses or bad in h_pokemon or bad in h_controls:
            raise RuntimeError(f'Inaccurate srcset descriptor found: {bad}')

    # 2. Mutation assertions: drop 1 item from each array in memory and verify counts update
    m_data = copy.deepcopy(data)
    m_data['runes']['items'].pop()
    m_data['bosses']['legendaries'].pop()
    popped_fam = m_data['pokemon']['families'].pop()
    m_data['items']['blessings'].pop()
    m_data['items']['held_items'].pop()
    m_data['items']['shop_items'].pop()

    mh_runes = build_runes(m_data, manifest)
    mh_bosses = build_bosses(m_data, manifest)
    mh_pokemon = build_pokemon(m_data, manifest)
    mh_items = build_items(m_data, manifest)
    mh_hub = build_hub(m_data, manifest)

    want_species = 151 - popped_fam['species_count']
    mut_checks = [
        (mh_runes, 'All 23 Runes', 'Showing 23 of 23 runes'),
        (mh_bosses, 'All 5 Legendary Bosses', 'Showing 5 of 5 bosses'),
        (mh_pokemon, f'All 78 Gen-1 families ({want_species} Pokémon)', 'Showing 78 of 78 Pokémon families'),
        (mh_items, 'All 37 in-run Blessings', 'All 28 pre-run Held Items'),
        (mh_hub, '23 total (3 to 6 slots)', '37 Blessings'),
    ]
    for html, s1, s2 in mut_checks:
        if s1 not in html or s2 not in html:
            raise RuntimeError(f'Mutation self-test failed: missing {s1!r} or {s2!r}')

    print('self-test PASS: baseline + 5 in-memory single-source mutation assertions verified.')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    else:
        build()
