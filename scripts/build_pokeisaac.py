"""Build the PokéIsaac playable hub, 6 source-checked guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (Python stdlib only — zero third-party dependencies):
- Core game mechanics & counts: data/poke-isaac-data.json (v1.2.0-29ea0a98)
- Dual-clock codes data: data/poke-isaac-codes.json
- Page manifest: data/poke-isaac-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
"""
import argparse
import copy
import datetime
import hashlib
import json
import re
import struct
import subprocess
import sys
from html import escape
from pathlib import Path

from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from register_page import apply_page
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/poke-isaac/'
SITE = 'https://megabonk.org'
GAME = 'https://pokeisaac.com/'
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)
TOOLS_PAGES = [
    'poke-isaac/codes/index.html',
    'poke-isaac/how-to-evolve/index.html',
    'poke-isaac/luck-guide/index.html',
    'poke-isaac/best-teams/index.html',
]


def _require(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def asset_hash(rel_path):
    """LF-normalized 8-char SHA-256 hash for static text assets; raises FileNotFoundError if missing."""
    fp = ROOT / rel_path.lstrip('/')
    if not fp.is_file():
        raise FileNotFoundError(f'Missing static asset: {rel_path}')
    raw = fp.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path):
    """Read real pixel dimensions from local WebP/PNG file using Python stdlib only."""
    fp = ROOT / rel_path.lstrip('/')
    if not fp.is_file():
        raise FileNotFoundError(f'Missing image asset: {rel_path}')
    b = fp.read_bytes()
    if b[:8] == b'\x89PNG\r\n\x1a\n' and len(b) >= 24:
        return struct.unpack('>II', b[16:24])
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        chunk = b[12:16]
        if chunk == b'VP8X' and len(b) >= 30:
            return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
        if chunk == b'VP8 ' and len(b) >= 30:
            return struct.unpack('<H', b[26:28])[0] & 0x3FFF, struct.unpack('<H', b[28:30])[0] & 0x3FFF
        if chunk == b'VP8L' and len(b) >= 25:
            bits = struct.unpack('<I', b[21:25])[0]
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    raise ValueError(f'Unsupported image format: {rel_path}')


def load_data():
    return json.loads((ROOT / 'data/poke-isaac-data.json').read_text(encoding='utf-8'))


def load_codes_data():
    return json.loads((ROOT / 'data/poke-isaac-codes.json').read_text(encoding='utf-8'))


def load_contact_email():
    cfg = json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf-8'))
    return cfg['email']


def clean_html(text):
    lines = [line.rstrip() for line in text.replace('\r\n', '\n').split('\n')]
    return '\n'.join(lines).rstrip('\n') + '\n'


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def shot_fig(stem, alt, eager=False):
    src1280 = f'/assets/poke-isaac/{stem}-1280.webp'
    src800 = f'/assets/poke-isaac/{stem}-800.webp'
    w, h = image_dims(src1280)
    ld = ' loading="eager"' if eager else ' loading="lazy"'
    return (
        f'<figure class="shot"><img src="{src1280}" srcset="{src800} 800w, {src1280} 1280w" '
        f'sizes="(max-width:800px) calc(100vw - 36px), 840px" width="{w}" height="{h}"{ld} '
        f'alt="{escape(alt, quote=True)}"></figure>'
    )


def faq_html(pairs):
    parts = [f'<h3>{escape(q)}</h3><p>{escape(a)}</p>' for q, a in pairs]
    return f'<section id="faq"><h2>Frequently asked questions</h2>{"".join(parts)}</section>'


def parse_utc_instant(raw_val, is_date_end=False):
    """Parse ISO date or timestamp into UTC datetime; 10-char YYYY-MM-DD uses UTC calendar day."""
    s = str(raw_val).strip()
    if len(s) == 10 and re.match(r'^\d{4}-\d{2}-\d{2}$', s):
        d = datetime.date.fromisoformat(s)
        t = datetime.time(23, 59, 59) if is_date_end else datetime.time(0, 0, 0)
        return datetime.datetime.combine(d, t, tzinfo=datetime.timezone.utc)
    norm = s.replace(' ', 'T').replace('t', 'T')
    if norm.endswith('Z') or norm.endswith('z'):
        norm = norm[:-1] + '+00:00'
    dt = datetime.datetime.fromisoformat(norm)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def parse_as_of(as_of_arg, use_updated, codes_data):
    if use_updated or not as_of_arg:
        base = codes_data['updated']
        return parse_utc_instant(base + 'T12:00:00Z')
    s = as_of_arg.strip()
    if len(s) == 10:
        return parse_utc_instant(s + 'T12:00:00Z')
    return parse_utc_instant(s)


def classify_codes(codes_data, as_of_dt):
    """Dual-clock code classifier (00 §0.2 #8): UTC instants, added lower-bound, expires_at<=as_of upper-bound, review_by."""
    as_of_date = as_of_dt.date()
    live = bool(codes_data.get('live', True))
    active = []
    expired = []
    overdue_any = False

    def is_visible_at(added_raw):
        s = str(added_raw or '').strip()
        if not s:
            return True
        if len(s) == 10 and re.match(r'^\d{4}-\d{2}-\d{2}$', s):
            return datetime.date.fromisoformat(s) <= as_of_date
        return parse_utc_instant(s) <= as_of_dt

    for entry in codes_data.get('codes', []):
        if not is_visible_at(entry.get('added')):
            continue
        is_exp = False
        if entry.get('expires_at'):
            if parse_utc_instant(entry['expires_at']) <= as_of_dt:
                is_exp = True
        elif entry.get('expired_on'):
            if datetime.date.fromisoformat(entry['expired_on']) <= as_of_date:
                is_exp = True
        if is_exp:
            expired.append(dict(entry))
            continue
        overdue = False
        if entry.get('review_by'):
            if as_of_date > datetime.date.fromisoformat(entry['review_by']):
                overdue = True
                overdue_any = True
        item = dict(entry)
        item['overdue_review'] = overdue
        active.append(item)

    for entry in codes_data.get('expired_codes', []):
        if not is_visible_at(entry.get('added')):
            continue
        if entry.get('expires_at') and parse_utc_instant(entry['expires_at']) > as_of_dt:
            continue
        if entry.get('expired_on') and datetime.date.fromisoformat(entry['expired_on']) > as_of_date:
            continue
        expired.append(dict(entry))

    return {
        'live': live,
        'as_of_date': as_of_date.isoformat(),
        'updated_date': codes_data['updated'],
        'is_replay': as_of_date.isoformat() != codes_data['updated'],
        'active': active if live else [],
        'expired': expired,
        'overdue_any': overdue_any,
        'total_tokens': sum(int(c.get('tokens', 0)) for c in (active if live else [])),
    }


def fmt_date_human(iso_date):
    d = datetime.date.fromisoformat(iso_date)
    return f'{d.day} {d.strftime("%B %Y")}'


def head_assets(include_hub=False, include_play=False, include_tools=False, include_ads=True):
    ga_v = asset_hash('assets/guide-article-layout.css')
    th_v = asset_hash('assets/poke-isaac/theme.css')
    parts = [
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={ga_v}">',
        f'<link rel="stylesheet" href="/assets/poke-isaac/theme.css?v={th_v}">',
    ]
    if include_hub:
        hb_v = asset_hash('assets/poke-isaac/hub.css')
        parts.append(f'<link rel="stylesheet" href="/assets/poke-isaac/hub.css?v={hb_v}">')
    if include_ads:
        parts.append(AD)
    if include_play:
        parts.append('<script defer src="/assets/poke-isaac/play.js"></script>')
    if include_tools:
        tl_v = asset_hash('assets/poke-isaac/tools.js')
        parts.append(f'<script defer src="/assets/poke-isaac/tools.js?v={tl_v}"></script>')
    return ''.join(parts)


def shell(title, desc, body, slug='', data_format='other', og_image='/assets/poke-isaac/mode-1280.webp',
          include_hub=False, include_play=False, include_tools=False, include_ads=True, noindex=False):
    canon = f'{SITE}{ROUTE}{slug}/' if slug else f'{SITE}{ROUTE}'
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ''
    body_cls = 'pkisaac-theme pkisaac-hub guide-layout' if include_hub else 'pkisaac-theme guide-layout'
    og_type = 'website' if not slug else 'article'
    css_js = head_assets(include_hub=include_hub, include_play=include_play,
                         include_tools=include_tools, include_ads=include_ads)
    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="{canon}">{robots}'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{canon}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'{css_js}</head>'
        f'<body data-v320="1" data-format="{data_format}" class="{body_cls}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{ROUTE}">Poké<b>Isaac</b><small>Play &amp; guide hub</small></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation"></nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main">{body}</main>'
        f'<footer class="site-footer"></footer>'
        f'</body></html>'
    )
    return stylesheet(html) if include_hub else html


def render_home(data, codes_state):
    """Protected TDK/H1/URL/canonical playable hub + links to all 6 new sub-guides."""
    wc = data['wiki_counts']
    wiki_url = data['official_urls']['wiki']
    disc_url = data['official_urls']['discord']
    w_m, h_m = image_dims('/assets/poke-isaac/mode-1280.webp')
    w_mu, h_mu = image_dims('/assets/poke-isaac/menu-1280.webp')
    n_active = len(codes_state['active'])
    code_blurb = (
        f'{n_active} active gift code{"s" if n_active != 1 else ""}, Creator Codes &amp; 270 Discord Tokens'
        if n_active > 0 else
        'Redeem path, Creator Codes &amp; 270 Discord Tokens'
    )

    faqs = [
        (
            'Is there a PokéIsaac wiki?',
            f'Yes. Click the built-in Wiki button at the bottom right of the main menu (413 item entries, 153 enemies, 165 bosses, 18 types, 24 rooms and 46 mechanics), or open the official online Centro PokéIsaac database at wiki.pokeisaac.com/en/ covering {wc["items"]} items, {wc["pokemon"]} playable Pokémon, {wc["bosses"]} bosses and live 30-day win-rate tier lists across {wc["languages"]} languages.'
        ),
        (
            'Is there an official PokéIsaac Windows download or Android APK?',
            'SrBatai hosts an official download page at pokeisaac.com/apps.html for a Windows installer and Android APK, but both builds remain locked to testers and administrators while in testing. Regular players should play in a desktop or mobile browser at pokeisaac.com and avoid third-party APK download portals.'
        ),
        (
            'Where is the official PokéIsaac Discord and how do you get free tokens?',
            'Join the official server at discord.gg/pokeisaac or click the Discord button at the bottom right of the main menu. Linking your account via My Account → Discord and typing /link in the server grants a one-time 270-Token bonus, while gift and creator codes are redeemed under the top-right Menu drawer → Redeem Code.'
        ),
        (
            'Is there a best team, build or cheat list in PokéIsaac?',
            'There are no single-player cheat codes, and tampering with runs triggers reward removal and escalating bans (1 hour, 5 hours, 24 hours, permanent). For teams, combine Pikachu with two distinct coverage types such as Fire and Water or Ground, switch with keys 1–3 (8-second combat cooldown), and match Type Plates to your active roster.'
        ),
    ]

    body = (
        f'<header class="pk-intro" id="guide" data-play-background><div>'
        f'<p class="eyebrow">Pokémon × Binding of Isaac · browser roguelike · unofficial guide</p>'
        f'<h1>PokéIsaac</h1>'
        f'<p>A free fan-made dungeon roguelike by SrBatai: carry a team of up to three Pokémon room by room, stack passive and active items, and fight through chapter bosses. Play the original below or jump into our source-checked guides for codes, downloads, teams, evolution, secret rooms and Luck.</p>'
        f'<p class="pk-version">Updated 25 December 2026 · Original client {data["version"]} ({data["build"]}). The landing page opens in Spanish, while the game client supports {wc["languages"]} languages and matches your browser automatically.</p>'
        f'</div><figure class="pk-hero"><img src="/assets/poke-isaac/mode-1280.webp" srcset="/assets/poke-isaac/mode-800.webp 800w, /assets/poke-isaac/mode-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 440px" width="{w_m}" height="{h_m}" alt="PokéIsaac v1.2.0 mode select showing Indigo League T6 Hoenn, Classic 7 chapters, Type Tower 18 towers and Co-op temporarily disabled"></figure></header>'
        f'<section class="game-panel" id="game-panel" aria-label="PokéIsaac game window" data-mode="normal">'
        f'<div class="game-screen" id="play"><div class="game-cover" id="game-cover">'
        f'<img src="/assets/poke-isaac/menu-1280.webp" srcset="/assets/poke-isaac/menu-800.webp 800w, /assets/poke-isaac/menu-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 620px" width="{w_mu}" height="{h_mu}" alt="" loading="lazy">'
        f'<div class="cover-content"><h2>PokéIsaac</h2>'
        f'<p>Rooms, items and chapter bosses — the Isaac loop with Pokémon shots.</p>'
        f'<button class="play-button" id="game-launch" type="button">Play PokéIsaac →</button>'
        f'<p class="cover-note">Click to load the original at pokeisaac.com.<br>Guest play needs no account; offline runs are not saved.</p></div></div>'
        f'<iframe id="game-frame" title="PokéIsaac original game hosted by pokeisaac.com" data-src="{GAME}" allow="autoplay; fullscreen; gamepad" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" hidden></iframe>'
        f'</div><div class="game-meta"><div class="game-tools">'
        f'<button id="game-expand" type="button" aria-pressed="false" disabled>Expand game</button>'
        f'<button id="game-minimize" type="button" aria-expanded="true" aria-controls="play" disabled>Hide game</button>'
        f'{ext(GAME, "pokeisaac.com · open original ↗")}</div>'
        f'<p id="game-status" role="status" aria-live="polite">Click Play to connect. Hiding keeps the session connected; it does not pause the game.</p>'
        f'<p>Keep this host and browser profile for your progress. A frame and a separate tab may receive different storage treatment. <a href="/privacy-policy#poke-isaac">Game-window privacy</a>.</p>'
        f'<noscript><p>{ext(GAME, "pokeisaac.com · play the original in its own tab")}</p></noscript></div></section>'
        f'<div class="game-dock" id="game-dock" hidden><span>PokéIsaac hidden</span><button id="game-restore" type="button">Return to game ↑</button></div>'
        f'<div class="pk-hub" id="routes" data-hub-entries>'
        f'<a href="{ROUTE}codes/">Codes &amp; Discord<span>{code_blurb}</span></a>'
        f'<a href="{ROUTE}download/">Download &amp; APK<span>Official apps.html beta status &amp; mobile play</span></a>'
        f'<a href="{ROUTE}best-teams/">Best Teams &amp; Types<span>3-slot coverage tool &amp; 18 type passives</span></a>'
        f'<a href="{ROUTE}how-to-evolve/">How to Evolve<span>Lv 14/20/32 rules, stones &amp; XP calculator</span></a>'
        f'<a href="{ROUTE}secret-rooms/">Secret Rooms<span>Map spawn weights, Voltorb &amp; Super Secret</span></a>'
        f'<a href="{ROUTE}luck-guide/">Luck &amp; Item Tiers<span>Tier 2–4 floor unlocks &amp; drop calculator</span></a>'
        f'</div>'
        f'{recommendations("poke-isaac")}'
        f'<article class="play-notes" data-play-background>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#about">Modes &amp; Wiki</a><a href="#start">First run</a><a href="#controls">Controls</a>'
        f'<a href="#save">Saves &amp; Co-op</a><a href="#faq">FAQ</a><a href="#which-game">Which game?</a></nav>'
        f'<section id="about"><h2>Modes, built-in Wiki and v1.2.0 updates</h2>'
        f'<p>PokéIsaac pairs The Binding of Isaac\'s room-and-items loop with Pokémon type matchups: your active Pokémon sets your shot element (with no type immunities — super effective hits deal 1.5× and resisted hits deal 0.67×), passive items stack across the whole team, and every chapter ends in a boss fight. The project is free and non-profit with no ads or real-money purchases.</p>'
        f'<p>In {data["version"]} ({data["build"]}), clicking <strong>Play</strong> opens four mode cards: <strong>Classic</strong> (7 chapters of 3 floors with Mega bosses, Mewtwo and Armored Mewtwo, followed by Endless mode and separate Challenges), <strong>Indigo League</strong> (monthly rotating regional league — currently <code>T6 · Hoenn</code> with 8 badges and 1.8× XP), <strong>Type Tower</strong> (18 single-type 30-floor towers using basic non-legendary Pokémon; first clear per type awards 2,000 Tokens and 5 Golden Tickets) and online <strong>Co-op</strong> (supports up to 4 players when active; marked temporarily disabled on the mode screen as of 25 December 2026). The top-right menu button opens <strong>Dynamax Raid</strong>, <strong>Community Tower</strong>, <strong>Creators</strong>, <strong>Redeem Code</strong>, <strong>Patches</strong> and <strong>Training</strong>, while the November 25 update added <strong>PokéAmigo</strong> companion gifts (bringing Oran, Sitrus, Pecha or Razz Berries into runs).</p>'
        f'<p>For mid-run lookups, click the bottom-right <strong>Wiki</strong> button inside the client, or open the official online {ext(wiki_url, "Centro PokéIsaac Wiki")} ({wc["items"]} items, {wc["pokemon"]} Pokémon, {wc["bosses"]} bosses and live 30-day win-rate tier lists) and join {ext(disc_url, "the official Discord")}.</p></section>'
        f'<section id="start"><h2>From login window to your first room</h2><ol>'
        f'<li>Click <strong>Play PokéIsaac</strong> above to load the welcome prompt. Choose <strong>Play offline</strong> for an instant guest run (nothing is saved), or sign in with Google, Discord or email to store unlocks and runs in the cloud.</li>'
        f'<li>Check your language: the client matches your browser language automatically even though the outer HTML shell is Spanish. Switch manually via the top-right gear icon → <strong>Options → Game → General → Language</strong>.</li>'
        f'<li>Build your starter trio: a fresh profile starts with Pikachu in Slot 1 plus two <strong>+ Add</strong> slots. Click <strong>Team</strong> next to Play to add up to three Pokémon that share health and passive items — see our <a href="{ROUTE}best-teams/">Best Teams &amp; Type Coverage guide</a> for starter trios and all 18 type passives.</li>'
        f'<li>Click <strong>PLAY</strong>. New profiles get a 6-room <strong>Training</strong> prompt (~3 minutes, awarding the <em>Rookie Trainer</em> title); click <strong>Start</strong> or <strong>Skip</strong> to reach mode select.</li>'
        f'<li>Pick <strong>Classic</strong> for a 7-chapter progression run, <strong>Indigo League</strong> for 1.8× XP badge runs, or <strong>Type Tower</strong> for monotype clears. Move with <strong>WASD</strong>, shoot with <strong>arrow keys or left mouse</strong>, and check our <a href="{ROUTE}how-to-evolve/">Evolution guide</a>, <a href="{ROUTE}secret-rooms/">Secret Rooms guide</a> and <a href="{ROUTE}luck-guide/">Luck guide</a> as you climb floors.</li>'
        f'<li>Before closing a signed-in run, press <strong>Esc</strong> (or <strong>P</strong>) and choose <strong>Save &amp; quit</strong> so you can resume later from any device.</li></ol></section>'
        f'<section id="controls"><h2>Default keyboard, mouse and controller bindings</h2>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéIsaac v1.2.0 controls summary">'
        f'<table class="pk-identity"><thead><tr><th>Action</th><th>Keyboard &amp; mouse (default)</th><th>Gamepad &amp; notes</th></tr></thead><tbody>'
        f'<tr><td>Move</td><td><code>W</code> / <code>A</code> / <code>S</code> / <code>D</code></td><td>Left stick · rebind under <strong>Options → Controls</strong></td></tr>'
        f'<tr><td>Shoot</td><td>Arrow keys or <strong>Left mouse button</strong></td><td><code>Y</code> / <code>A</code> / <code>X</code> / <code>B</code> or right stick (Free 360° or 4-way aim)</td></tr>'
        f'<tr><td>Active item / Voltorb / Side weapon</td><td><code>E</code> or <code>Space</code> (item) · <code>Q</code> (Voltorb) · <code>Shift</code>, <code>F</code> or <strong>Right mouse</strong> (side weapon)</td><td><code>RT</code>/<code>RB</code> item · <code>LT</code> Voltorb · <code>LB</code> side weapon</td></tr>'
        f'<tr><td>Switch team Pokémon</td><td><code>1</code> / <code>2</code> / <code>3</code></td><td><code>L</code> / <code>R</code> shoulder buttons · free out of combat, 8 s cooldown in combat</td></tr>'
        f'<tr><td>Inventory, stats &amp; type chart</td><td><code>I</code> (Inventory) · <code>Tab</code> (Stats) · <code>T</code> (Attack type)</td><td><code>View</code> opens Inventory; <code>M</code> mutes audio</td></tr>'
        f'<tr><td>Pause / window tools</td><td><code>Esc</code> or <code>P</code> (Pause → Save &amp; quit)</td><td><strong>Expand game</strong> enlarges the frame; <strong>Hide game</strong> does not pause</td></tr>'
        f'</tbody></table></div></section>'
        f'<section id="save"><h2>Saves, cloud accounts and Co-op network privacy</h2>'
        f'<p><strong>Guest play saves nothing</strong>: offline sessions keep no runs, tokens, tickets or medals. Signing in with email (Supabase), Google or Discord stores your profile and active saved run in the cloud so you can resume on another device, while your browser holds only the login token and local preferences.</p>'
        f'<p>When online <strong>Co-op</strong> is enabled, direct peer-to-peer connection is active by default and exposes your IP address to room teammates. Turn off <strong>Direct connection</strong> under <strong>Options → Data</strong> to route all traffic through the game\'s regional relay servers instead. Need free starter tokens or mobile access? Check our <a href="{ROUTE}codes/">Codes &amp; Discord Link guide</a> and <a href="{ROUTE}download/">Windows &amp; Android Download guide</a>.</p></section>'
        f'{faq_html(faqs)}'
        f'<section id="which-game"><h2>Check the name before following a guide</h2>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Identify similarly named games">'
        f'<table class="pk-identity"><thead><tr><th>Name you saw</th><th>What it actually is</th><th>Route</th></tr></thead><tbody>'
        f'<tr><td>PokéIsaac / Poke Isaac</td><td>SrBatai\'s free browser roguelike at pokeisaac.com ({data["version"]} beta), with Classic, Indigo League, Type Tower, built-in Wiki and Centro PokéIsaac.</td><td><a href="#play">Original window above</a></td></tr>'
        f'<tr><td>pokeisaac.org, pokeisaac.app and fan sites</td><td>Unofficial third-party fan guides or mirrors not operated by SrBatai. Official game, closed-beta downloads and legal notices live on pokeisaac.com.</td><td><a href="{ROUTE}download/">Check official download status</a></td></tr>'
        f'<tr><td>Third-party "PokeIsaac" APK portals</td><td>Unrelated or repackaged Android APKs (such as <code>com.hark.pokeisaaczh</code>). Official Windows/Android apps on pokeisaac.com/apps.html are currently closed to testers and admins.</td><td><a href="{ROUTE}download/">See safe mobile &amp; APK guide</a></td></tr>'
        f'<tr><td>PokeBonk / PokéSurvivor</td><td>Separate Pokémon-inspired horde-survival browser games with their own hosts and accounts.</td><td><a href="/pokebonk/play/">PokeBonk window</a> · <a href="/poke-survivor/play/">PokéSurvivor window</a></td></tr>'
        f'<tr><td>PokéVersus</td><td>A separate free 3v3 Pokémon browser battler by Fl3xix with ranked queues and clans.</td><td><a href="/pokeversus/">PokéVersus guide</a></td></tr>'
        f'<tr><td>The Binding of Isaac</td><td>Edmund McMillen and Nicalis\'s commercial roguelike whose twin-stick room loop inspired PokéIsaac.</td><td>Steam / console storefronts</td></tr>'
        f'</tbody></table></div><p>Shared names never mean shared accounts, saves or rosters — progress stays separate in each game.</p></section>'
        f'</article>'
    )
    html = shell(
        'PokéIsaac: Play Online & First-Run Guide | Megabonk',
        'Play the free Pokémon × Binding of Isaac browser roguelike in an original-host window, with first-run steps, save behaviour and same-name checks.',
        body, slug='', data_format='play', og_image='/assets/poke-isaac/combat-1280.webp',
        include_hub=True, include_play=True, include_tools=False, include_ads=True,
    )
    return decorate(ROUTE, html), [q for q, _ in faqs]


def render_codes(data, codes_state):
    """F1 codes page with 3-state zero-contradiction rendering (live=False, live+0, live+>=1)."""
    disc_url = data['official_urls']['discord']
    status_date_str = fmt_date_human(codes_state['as_of_date'])
    checked_date_str = fmt_date_human(codes_state['updated_date'])
    date_label = (
        f'Status as of {status_date_str} (data verified {checked_date_str})'
        if codes_state['is_replay'] else
        f'Updated {checked_date_str}'
    )

    active = codes_state['active']
    expired = codes_state['expired']
    live = codes_state['live']
    n_active = len(active)

    if not live:
        status_banner = f'Redeem system not yet live · {date_label} · Client {data["version"]}'
        first_table_rows = (
            '<tr><td colspan="4">The in-game code redemption panel is currently closed. '
            'Check back after the developer opens the Redeem Code menu or join the official Discord for launch notices.</td></tr>'
        )
        lead = (
            'The PokéIsaac code redemption box is currently disabled in the client. '
            'Below is the status table, Discord account linking reward (270 Tokens), and anti-cheat rules.'
        )
        faq_active_ans = (
            'The in-game Redeem Code box is currently unavailable in this client state. '
            'Watch the official Discord server for when redemption opens.'
        )
    elif n_active == 0:
        status_banner = f'0 active public gift codes · {date_label} · Client {data["version"]}'
        first_table_rows = (
            '<tr><td><code>/link</code> (Discord account link)</td>'
            '<td><strong>270 Tokens</strong> (one-time) + achievement Discord roles + trainer nickname sync</td>'
            '<td>Permanent account reward</td>'
            '<td><button class="copy-btn" type="button" data-copy-text="/link">Copy /link</button></td></tr>'
            '<tr><td>Any verified Creator Code</td>'
            '<td>One-time welcome gift (limit 1 creator code per account)</td>'
            '<td>Ongoing creator program</td>'
            '<td>Redeem under Menu → Redeem Code</td></tr>'
            '<tr><td>Public event gift codes</td>'
            '<td>No universal public event code is listed as active right now; event codes drop periodically on the official Discord and in-game announcements.</td>'
            f'<td>Checked {codes_state["as_of_date"]}</td>'
            '<td>Check official Discord</td></tr>'
        )
        lead = (
            'There are 0 universal public gift codes listed for PokéIsaac right now, but every signed-in account can claim '
            '270 free Tokens via Discord /link and redeem one Creator Code inside the top-right Menu drawer.'
        )
        faq_active_ans = (
            'There are 0 universal public event gift codes listed as active right now. '
            'You can still claim a guaranteed 270 Tokens once per account by linking Discord (/link) and redeem one verified Creator Code in Menu → Redeem Code.'
        )
    else:
        status_banner = f'{n_active} active code{"s" if n_active != 1 else ""} · {date_label} · Client {data["version"]}'
        rows = []
        for c in active:
            note = ' (due for re-check)' if c.get('overdue_review') else ''
            rows.append(
                f'<tr><td><code>{escape(c["code"])}</code></td>'
                f'<td>{escape(c["reward"])}{note}</td>'
                f'<td>{escape(str(c.get("added", ""))[:10])}</td>'
                f'<td><button class="copy-btn" type="button" data-copy-text="{escape(c["code"], quote=True)}">Copy</button></td></tr>'
            )
        first_table_rows = ''.join(rows)
        lead = (
            f'{n_active} active PokéIsaac gift code{"s are" if n_active != 1 else " is"} listed below '
            f'(redeemed under top-right Menu → Redeem Code), alongside the permanent 270-Token Discord /link reward and Creator Code rules.'
        )
        faq_active_ans = (
            f'{n_active} active gift code{"s are" if n_active != 1 else " is"} listed in the table at the top of this page. '
            'Sign in with a cloud account, open the top-right Menu drawer, choose Redeem Code and paste the code exactly as shown.'
        )

    expired_rows = ''.join(
        f'<tr><td><code>{escape(c["code"])}</code></td><td>{escape(c.get("reward", "Event gift"))}</td>'
        f'<td>{escape(str(c.get("expired_on") or c.get("expires_at") or "Expired")[:10])}</td></tr>'
        for c in expired
    ) if expired else '<tr><td colspan="3">No retired public gift codes are archived in this snapshot yet.</td></tr>'

    faqs = [
        ('Are there any active PokéIsaac codes right now?', faq_active_ans),
        (
            'Why does Redeem Code say I need an account?',
            'Guest runs do not store currencies, unlocks or redeemed rewards. Sign in with email, Google or Discord on the welcome screen so Tokens and Tickets save to your cloud profile.'
        ),
        (
            'Can I redeem more than one Creator Code or delete my account to re-claim gifts?',
            'No. Each account can redeem only one Creator Code, and the privacy notice states PokéIsaac keeps a 12-month minimal hash of redeemed gift codes and linked Discord IDs even after account deletion to stop repeat claims.'
        ),
        (
            'Are there cheat codes for PokéIsaac?',
            'No single-player cheat codes exist. Modifying the client, using bots or tampering with server traffic cancels run rewards and triggers warnings; three warnings escalate through 1-hour, 5-hour, 24-hour and permanent bans.'
        ),
    ]

    redeem_steps_html = (
        '<section id="how-to-redeem"><h2>How to redeem codes in PokéIsaac</h2>'
        '<ol><li>Launch the game on our <a href="/poke-isaac/#play">PokéIsaac play page</a> or on pokeisaac.com and <strong>sign in</strong> with Google, Discord or email (offline guest sessions cannot redeem codes).</li>'
        '<li>From the main menu, click the top-right <strong>Menu</strong> button next to the gear icon.</li>'
        '<li>Select <strong>Redeem Code</strong> from the drawer (older pre-v1.1 guides still point to Options → Data, which was moved into this top-right menu).</li>'
        '<li>Enter the gift code or a verified Creator Code and submit — Tokens and Tickets credit immediately to your cloud profile.</li></ol>'
        + shot_fig('menu-drawer', 'PokéIsaac v1.2.0 main menu with the top-right drawer open showing Dynamax Raid, Community Tower, Creators, Redeem Code and Patches', eager=True)
        + '</section>'
    ) if live else (
        '<section id="how-to-redeem"><h2>Redeem menu availability</h2>'
        '<p>When the code box is active, signed-in players open it from the top-right <strong>Menu</strong> drawer on the main menu. Because redemption is currently turned off in this client state, no codes can be submitted until it reopens.</p>'
        + shot_fig('menu-drawer', 'PokéIsaac v1.2.0 top-right menu drawer location on the main screen', eager=True)
        + '</section>'
    )

    creator_sec_html = (
        f'<section id="creator-codes"><h2>How Creator Codes and new drops work</h2>'
        f'<p>PokéIsaac runs a community <strong>Creators</strong> program accessible from the same top-right <strong>Menu</strong> drawer. Creators who post livestreams, videos or shorts can register a personal Creator Code; entering a creator\'s code in <strong>Redeem Code</strong> awards you a one-time welcome gift (limited to <strong>one creator code per account</strong>) and credits the creator with Tokens when new players complete real runs.</p>'
        f'<p>Official event gift codes are posted exclusively inside {ext(disc_url, "the official PokéIsaac Discord")} and in-game <strong>Patches</strong> announcements. For extra daily Tokens without waiting for codes, link <strong>PokéAmigo</strong> (30 Tokens per daily goal plus Golden Tickets at 7, 30, 60 and 100-day streaks) or clear a 30-floor <a href="{ROUTE}best-teams/#type-tower">Type Tower</a> for 2,000 Tokens and 5 Golden Tickets per type.</p></section>'
    ) if live else (
        f'<section id="creator-codes"><h2>Creator Codes &amp; upcoming drops</h2>'
        f'<p>Creator Codes and event gift codes both use the same in-game redemption box, so neither can be submitted while the Redeem Code panel is closed. Watch {ext(disc_url, "the official PokéIsaac Discord")} for notices when redemption reopens; once live, each account can redeem up to one Creator Code.</p>'
        f'<p>In the meantime, you can earn steady Tokens via <strong>PokéAmigo</strong> daily goals (30 Tokens per day plus streak Golden Tickets) or by clearing 30-floor <a href="{ROUTE}best-teams/#type-tower">Type Towers</a> (2,000 Tokens and 5 Golden Tickets per type).</p></section>'
    )

    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>PokéIsaac Codes, Creator Codes &amp; Discord Link</h1>'
        f'<p class="meta-line">Megabonk.org · {date_label} · Patch {data["version"]} ({data["build"]})</p>'
        f'<p class="lead">{lead}</p></header>'
        f'<article class="play-notes">'
        f'<div class="answer-box"><strong class="ans-kicker">{status_banner}</strong>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéIsaac codes and free token rewards">'
        f'<table><thead><tr><th>Code / Method</th><th>Reward</th><th>Added / Status</th><th>Action</th></tr></thead>'
        f'<tbody>{first_table_rows}</tbody></table></div></div>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#how-to-redeem">How to redeem</a><a href="#discord-link">Discord 270 Tokens</a>'
        f'<a href="#creator-codes">Creator Codes</a><a href="#expired">Expired codes</a>'
        f'<a href="#cheats">Cheats &amp; bans</a><a href="#faq">FAQ</a></nav>'
        f'{redeem_steps_html}'
        f'<section id="discord-link"><h2>Claim 270 free Tokens via Discord /link</h2>'
        f'<p>Even when no limited-time event code is live, every registered account can collect a one-time <strong>270-Token</strong> bonus by linking to the official Discord server:</p>'
        f'<ol><li>Sign in to PokéIsaac and open <strong>Profile → My Account → Discord</strong>.</li>'
        f'<li>Generate your temporary linking code (each code stays valid for <strong>10 minutes</strong>).</li>'
        f'<li>Join {ext(disc_url, "the official PokéIsaac Discord")} and run <code>/link</code> (or <code>/vincular</code> in Spanish) followed by your code.</li>'
        f'<li>Claim your 270 Tokens, automatic achievement roles and synced trainer nickname. You can unlink any time via My Account or <code>/unlink</code>.</li></ol>'
        f'{shot_fig("welcome", "PokéIsaac welcome sign-in screen showing Google, Discord, email login and the Play offline guest warning")}</section>'
        f'{creator_sec_html}'
        f'<section id="expired"><h2>Expired gift codes</h2>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Expired PokéIsaac codes">'
        f'<table><thead><tr><th>Code</th><th>Reward</th><th>Expired</th></tr></thead>'
        f'<tbody>{expired_rows}</tbody></table></div></section>'
        f'<section id="cheats"><h2>No cheat codes &amp; anti-cheat ban tiers</h2>'
        f'<p>PokéIsaac has <strong>no cheat codes, debug console or token generator</strong>. According to Section 6 of the official legal notice, modifying game files, running bots or tampering with server traffic triggers automatic fair-play checks: suspicious runs lose all rewards and add an account warning, and reaching three warnings results in escalating bans of <strong>1 hour → 5 hours → 24 hours → permanent suspension</strong>.</p>'
        f'<p>Avoid third-party "mod APK" or "unlimited tokens" sites — read our <a href="{ROUTE}download/">PokéIsaac Download &amp; APK safety guide</a> before installing any file.</p></section>'
        f'{faq_html(faqs)}'
        f'</article>'
    )
    return shell(
        'PokéIsaac Codes (December 2026): Creator Codes & Free Tokens',
        'Check PokéIsaac gift codes, exact Menu -> Redeem Code steps, the one-time 270-Token Discord /link reward, Creator Code rules and anti-cheat limits.',
        body, slug='codes', data_format='codes', og_image='/assets/poke-isaac/menu-drawer-1280.webp',
        include_hub=False, include_play=False, include_tools=True, include_ads=True,
    ), [q for q, _ in faqs]


def render_download(data):
    """F7 platform & download guide with verified apps.html closed-beta status."""
    apps_url = data['official_urls']['apps']
    amigo_url = data['official_urls']['pokeamigo']
    faqs = [
        (
            'Can anyone download the official PokéIsaac Windows installer or Android APK?',
            'Not yet. Official builds exist at pokeisaac.com/apps.html, but since 6 November 2026 the download page restricts access to accounts flagged as testers or administrators. Standard player accounts see a testing lock notice and should play in the browser.'
        ),
        (
            'Is PokéIsaac on Google Play or the Apple App Store?',
            'No. The developer states in the official legal notice that PokéIsaac is free, non-profit and never distributed on Google Play or the App Store.'
        ),
        (
            'Are third-party PokéIsaac APK websites safe?',
            'No. APK portals hosting files such as com.hark.pokeisaaczh are unrelated or repackaged third-party builds not signed or verified by SrBatai. Official test builds are served only from pokeisaac.com/apps.html with published SHA-256 fingerprints.'
        ),
        (
            'How do I play PokéIsaac fullscreen on Android or iPhone right now?',
            'Open pokeisaac.com in Chrome (Android) or Safari (iOS), rotate to landscape, and optionally use your browser\'s Add to Home Screen shortcut. Your cloud account syncs identically between mobile browser and desktop.'
        ),
    ]

    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>PokéIsaac Download: Windows, Android APK &amp; Mobile</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026 · Patch {data["version"]} ({data["build"]})</p>'
        f'<p class="lead">PokéIsaac runs instantly in desktop and mobile browsers at pokeisaac.com. SrBatai has built official Windows and Android APK installers at pokeisaac.com/apps.html, but they remain locked to testers and administrators while in testing.</p></header>'
        f'<article class="play-notes">'
        f'<div class="answer-box"><strong class="ans-kicker">Platform &amp; download status (checked 25 December 2026)</strong>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéIsaac platform availability table">'
        f'<table><thead><tr><th>Platform / Build</th><th>Status</th><th>Price</th><th>Cloud Save</th><th>Access Method</th></tr></thead><tbody>'
        f'<tr><td>Desktop browser (Windows / macOS / Linux)</td><td><strong>Available now</strong></td><td>Free (no ads)</td><td>Yes (signed-in account)</td><td><a href="{ROUTE}#play">Play on Megabonk</a> or {ext(GAME, "pokeisaac.com")}</td></tr>'
        f'<tr><td>Mobile browser (Android / iOS)</td><td><strong>Available now</strong></td><td>Free (no ads)</td><td>Yes (same account)</td><td>Chrome / Safari in landscape + Add to Home Screen</td></tr>'
        f'<tr><td>Official Windows installer</td><td><strong>Closed beta (testers/admins only)</strong></td><td>Free</td><td>Yes (online required)</td><td>{ext(apps_url, "pokeisaac.com/apps.html")} (signed URL for tester accounts)</td></tr>'
        f'<tr><td>Official Android APK</td><td><strong>Closed beta (testers/admins only)</strong></td><td>Free</td><td>Yes (online required)</td><td>{ext(apps_url, "pokeisaac.com/apps.html")} (landscape fullscreen; unsigned)</td></tr>'
        f'<tr><td>Google Play / Apple App Store</td><td><strong>Not available</strong></td><td>—</td><td>—</td><td>Never distributed on app stores per official legal notice</td></tr>'
        f'<tr><td>PokéAmigo companion (Android / iOS PWA)</td><td><strong>Available now</strong></td><td>Free</td><td>Syncs berries &amp; XP to PokéIsaac</td><td>{ext(amigo_url, "tamapoke.pokeisaac.com")} (Android app + iOS Add to Home Screen)</td></tr>'
        f'</tbody></table></div></div>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#apps-beta">Official apps.html beta</a><a href="#mobile-play">Play on Android &amp; iOS</a>'
        f'<a href="#pokeamigo">PokéAmigo mobile companion</a><a href="#fake-apks">Third-party APK warning</a><a href="#faq">FAQ</a></nav>'
        f'<section id="apps-beta"><h2>Why pokeisaac.com/apps.html shows a tester lock</h2>'
        f'<p>If you follow the Downloads link from the official Centro PokéIsaac wiki footer to {ext(apps_url, "pokeisaac.com/apps.html")}, you will see a dark screen saying <em>"The apps are in testing: for now only testers and administrators can download them."</em></p>'
        f'<p>That page checks your active <code>pokeisaac.com</code> login session against the developer\'s account server. Only tester and admin accounts unlock the 10-minute signed download links for the Windows installer and Android APK. Even when unlocked, both official apps are currently unsigned (triggering Windows SmartScreen or Android\'s "install unknown apps" prompt), publish a SHA-256 fingerprint for verification, and still require an internet connection for cloud saves, leaderboards and co-op.</p>'
        f'{shot_fig("apps-download", "Official pokeisaac.com/apps.html download page in English displaying the closed testing notice for testers and administrators", eager=True)}</section>'
        f'<section id="mobile-play"><h2>How to play PokéIsaac on Android, iPhone and PC today</h2>'
        f'<ol><li>Open {ext(GAME, "pokeisaac.com")} directly in Chrome (Android), Safari (iOS) or any desktop browser — or launch the click-loaded window on our <a href="{ROUTE}#play">PokéIsaac play page</a>.</li>'
        f'<li>Sign in with Google, Discord or email so your unlocks, Gacha pulls and saved runs sync automatically across phone and desktop. (Guest mode works offline but discards all progress when the run ends.)</li>'
        f'<li>On phones, rotate to <strong>landscape</strong> and tap the browser menu → <strong>Add to Home Screen</strong> for an app-like full-screen shortcut without sideloading an untrusted APK.</li>'
        f'<li>For smoother desktop play with a controller, plug in an Xbox or standard gamepad — PokéIsaac maps movement to the left stick, shooting to face buttons or right stick, active items to <code>RT/RB</code>, Voltorbs to <code>LT</code> and team switching to <code>L/R</code>.</li></ol>'
        f'{shot_fig("welcome", "PokéIsaac sign-in screen showing cross-device cloud sync with Google, Discord or email accounts")}</section>'
        f'<section id="pokeamigo"><h2>PokéAmigo mobile companion (berries &amp; +30% XP)</h2>'
        f'<p>Added in the 25 November 2026 update, <strong>PokéAmigo</strong> at {ext(amigo_url, "tamapoke.pokeisaac.com")} is an official companion pet site linked to your PokéIsaac account. It offers an Android app and mobile notifications (plus iPhone support via Add to Home Screen).</p>'
        f'<p>Caring for a Pokémon in PokéAmigo levels friendship up to <strong>Level 30</strong>, pays <strong>30 Tokens</strong> per daily goal (plus Golden Tickets at 7, 30, 60 and 100-day streaks), and lets you claim pre-run Berries from the bottom-right <strong>POKÉAMI.</strong> button inside PokéIsaac — including <strong>Pecha Berry (+1 Luck)</strong> for our <a href="{ROUTE}luck-guide/">Item Tier calculator</a> and up to <strong>+30% XP</strong> plus 2 fatal-hit saves when you play the same Pokémon (see our <a href="{ROUTE}how-to-evolve/">Evolution guide</a>).</p></section>'
        f'<section id="fake-apks"><h2>How to spot fake or unrelated PokéIsaac APKs</h2>'
        f'<p>Because "PokéIsaac APK" is frequently searched, third-party Android mirror sites list repackaged downloads (including unrelated packages such as <code>com.hark.pokeisaaczh</code>). Keep three checks in mind:</p>'
        f'<ul><li>Official downloads are never distributed on third-party APK portals, Google Play or the App Store.</li>'
        f'<li>Never enter your PokéIsaac email/password or Google/Discord credentials inside an unofficial Android wrapper.</li>'
        f'<li>If you want free starter Tokens safely, use the official <a href="{ROUTE}codes/">Discord /link 270-Token reward</a> instead of "modded APK" promises.</li></ul></section>'
        f'{faq_html(faqs)}'
        f'</article>'
    )
    return shell(
        'PokéIsaac Download: Windows, Android APK & Mobile Play',
        'Check official PokéIsaac Windows and Android APK availability on apps.html (closed tester beta), safe mobile browser setup, PokéAmigo and fake APK warnings.',
        body, slug='download', data_format='platform', og_image='/assets/poke-isaac/apps-download-1280.webp',
        include_hub=False, include_play=False, include_tools=False, include_ads=True,
    ), [q for q, _ in faqs]


def render_best_teams(data):
    """Best Teams & Type Synergies guide (beginner format + interactive 3-slot coverage checker, zero CC BY-NC sprites)."""
    types_list = data['types']
    tier_url = data['official_urls']['tierlist']
    opts_primary = ''.join(f'<option value="{t["id"]}">{t["name"]}</option>' for t in types_list)
    opts_secondary = '<option value="">None (Pure type · +50% passive)</option>' + opts_primary

    type_rows = ''.join(
        f'<tr><td><strong>{t["name"]}</strong></td>'
        f'<td>{escape(t["stat_mod"])}</td>'
        f'<td>{escape(t["passive"])}</td>'
        f'<td>{", ".join(x.title() for x in t["strong"]) if t["strong"] else "Neutral vs most (high Luck)"}</td>'
        f'<td>{", ".join(x.title() for x in t["weak"])}</td></tr>'
        for t in types_list
    )

    faqs = [
        (
            'Does PokéIsaac have type immunities like Ground vs Electric or Normal vs Ghost?',
            'No. PokéIsaac removes all 0× immunities: super effective hits deal 1.5× damage and resisted hits deal 0.67× damage. Dual-type defenders multiply both factors (clamped between 0.45× and 2.25×), while one weakness plus one resistance cancels to 1.0×.'
        ),
        (
            'Should I pick pure-type or dual-type Pokémon for my 3-slot team?',
            'Pure-type Pokémon gain a +50% boost to their type passive trigger rate, making pure Electric (chain lightning), Grass (piercing), Steel (stun) and Fairy (charm) very reliable. Dual-type Pokémon alternate shots between their two types, giving wider coverage per slot without waiting on the 8-second combat switch cooldown.'
        ),
        (
            'How often can you switch Pokémon during a fight?',
            'Switching with keys 1, 2 and 3 is instant out of combat, but triggers an 8-second cooldown while enemies are active in the room. Check the room\'s enemy types before stepping in and swap before combat starts.'
        ),
        (
            'What are the team rules for Type Tower?',
            'Type Tower has 18 towers of 30 floors (one per type). Every Pokémon on your team must match that tower\'s single type, must be a basic Pokémon, and cannot be a legendary. Clearing a tower for the first time awards 2,000 Tokens and 5 Golden Tickets.'
        ),
    ]

    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>Best Teams &amp; Type Synergies in PokéIsaac</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026 · Patch {data["version"]} ({data["build"]})</p>'
        f'<p class="lead">You bring up to 3 Pokémon into every PokéIsaac run with shared health and shared passive items. Use the three proven trio blueprints below, test your own roster in the 3-slot coverage checker, and review all 18 client-verified type passives.</p></header>'
        f'<article class="play-notes">'
        f'<div class="answer-box"><strong class="ans-kicker">Quick team-building rule (first 30 minutes)</strong>'
        f'<ol><li><strong>Fill all 3 slots immediately</strong> in the main-menu <strong>Team</strong> panel — leaving slots empty wastes free type coverage and backup matchups for zero penalty.</li>'
        f'<li><strong>Never stack three identical weaknesses</strong>: cover Early Kanto floors (Bug/Grass/Poison in Viridian Forest, Rock/Ground in Mt. Moon, Ghost/Psychic in Pokémon Tower) with three distinct attack types.</li>'
        f'<li><strong>Pair one high-crowd-control lead with one boss shredder and one Luck/utility slot</strong> — for example <strong>Electric + Fire/Ground + Water/Fairy</strong>.</li></ol></div>'
        f'<section class="wide-sec" id="blueprints"><h2>Three ready-to-copy 3-Pokémon team blueprints</h2>'
        f'<div class="blueprint-grid">'
        f'<div class="blueprint-card"><span class="tag-chip">Starter / Free</span><h3>1. Classic Early-Clear Trio</h3>'
        f'<p><strong>Slots:</strong> Electric (Pikachu) · Fire (Charmander) · Water (Squirtle) or Grass (Bulbasaur)</p>'
        f'<p><strong>Why it works:</strong> Pikachu\'s chain lightning clears swarm rooms fast, Fire burns tanky bosses and Grass/Bug floors, and Water knockback (or Grass piercing) handles Mt. Moon Rock/Ground enemies without shared weaknesses.</p></div>'
        f'<div class="blueprint-card"><span class="tag-chip">High-Tier Loot</span><h3>2. Luck Rush + Crowd-Control Trio</h3>'
        f'<p><strong>Slots:</strong> Fairy (+2 Luck) · Ground/Rock · Ghost or Electric</p>'
        f'<p><strong>Why it works:</strong> Starting with +2 innate Luck unlocks Tier 2–4 items 4 floors earlier (stack with a Pecha Berry for +3 Luck = 6 floors early). Fairy charm and Ghost rock-piercing shots keep fragile early rooms safe.</p></div>'
        f'<div class="blueprint-card"><span class="tag-chip">Boss Melt</span><h3>3. Crit &amp; Status Endgame Trio</h3>'
        f'<p><strong>Slots:</strong> Fighting or Dark (+10% innate crit) · Ice (slow) · Steel (stun) or Dragon</p>'
        f'<p><strong>Why it works:</strong> Fighting and Dark shots carry an automatic +10% crit bonus before items, while Ice slows bullet-hell chapter bosses and Steel stuns regular waves. Swap before entering boss rooms so your 8-second cooldown is ready.</p></div>'
        f'</div>'
        f'{shot_fig("team-panel", "PokéIsaac My Team screen showing 3 party slots, floor coverage multipliers for Viridian Forest through Cerulean Cave, and the 8-second combat switch rule", eager=True)}</section>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#blueprints">3 team blueprints</a><a href="#team-checker">Coverage checker</a>'
        f'<a href="#passives">All 18 type passives</a><a href="#mechanics">Team &amp; item caps</a>'
        f'<a href="#type-tower">Type Tower rules</a><a href="#faq">FAQ</a></nav>'
        f'<section class="wide-sec" id="team-checker"><h2>Interactive 3-Pokémon Type Coverage Checker</h2>'
        f'<p>Select up to three team slots (including optional dual types). Calculations use PokéIsaac\'s exact client multipliers (<strong>1.5×</strong> super effective, <strong>0.67×</strong> resisted, <strong>no immunities</strong>) and automatically deduplicate identical slots so duplicate picks never inflate coverage.</p>'
        f'<div class="tool-card">'
        f'<div class="preset-row">'
        f'<button class="tool-btn" type="button" data-team-preset="electric,fire,water">Preset: Starter Trio</button>'
        f'<button class="tool-btn" type="button" data-team-preset="fairy,ground,ghost">Preset: Luck + Control</button>'
        f'<button class="tool-btn" type="button" data-team-preset="fighting,ice,steel">Preset: Boss Crit Trio</button>'
        f'</div>'
        f'<div class="tool-grid">'
        f'<div class="filter-field"><label for="slot1-a">Slot 1 Primary</label><select id="slot1-a">{opts_primary.replace("value=\"electric\"", "value=\"electric\" selected")}</select></div>'
        f'<div class="filter-field"><label for="slot1-b">Slot 1 Secondary</label><select id="slot1-b">{opts_secondary}</select></div>'
        f'<div class="filter-field"><label for="slot2-a">Slot 2 Primary</label><select id="slot2-a">{opts_primary.replace("value=\"fire\"", "value=\"fire\" selected")}</select></div>'
        f'<div class="filter-field"><label for="slot2-b">Slot 2 Secondary</label><select id="slot2-b">{opts_secondary}</select></div>'
        f'<div class="filter-field"><label for="slot3-a">Slot 3 Primary</label><select id="slot3-a">{opts_primary.replace("value=\"water\"", "value=\"water\" selected")}</select></div>'
        f'<div class="filter-field"><label for="slot3-b">Slot 3 Secondary</label><select id="slot3-b">{opts_secondary}</select></div>'
        f'</div>'
        f'<div id="team-out-warn" class="warn-banner" role="alert" hidden></div>'
        f'<div class="tool-results">'
        f'<div class="stat-box"><span>Offensive coverage</span><strong id="team-out-summary">Calculating…</strong></div>'
        f'<div class="stat-box"><span>1.5× Super Effective vs</span><strong id="team-out-super">—</strong></div>'
        f'<div class="stat-box"><span>0.67× Blind spots (whole team resisted)</span><strong id="team-out-blind">—</strong></div>'
        f'<div class="stat-box"><span>Shared defensive threats (2+ slots weak)</span><strong id="team-out-weak">—</strong></div>'
        f'</div>'
        f'<h3>Active team passives</h3><ul id="team-out-passives"></ul>'
        f'</div></section>'
        f'<section id="passives"><h2>All 18 type passives and base stat modifiers</h2>'
        f'<p>In PokéIsaac {data["version"]}, every Pokémon inherits its type\'s stat modifiers and passive effect. <strong>Pure single-type Pokémon receive a +50% passive trigger rate bonus</strong>. For <strong>dual-type Pokémon</strong>, press <code>T</code> to switch attack-type mode: <strong>Auto</strong> prefers the type that hits your target best (alternating shots when neither type has an advantage), or you can lock onto a single type manually. Special exception: <strong>Shedinja (#0292)</strong> is locked to ½ heart and cannot gain Max HP.</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéIsaac 18 type passives and stat modifiers">'
        f'<table><thead><tr><th>Type</th><th>Base Stat Modifier</th><th>Type Passive</th><th>1.5× Strong vs</th><th>0.67× Resisted by</th></tr></thead>'
        f'<tbody>{type_rows}</tbody></table></div>'
        f'<p>Looking for live 30-day player win-rate rankings across all {data["wiki_counts"]["pokemon"]} playable Pokémon? Compare species stats directly on the official {ext(tier_url, "Centro PokéIsaac Live Tier List")}.</p></section>'
        f'<section id="mechanics"><h2>Team switching, Type Plates and late-game scaling</h2>'
        f'<ul><li><strong>Switch cooldown:</strong> Switching via keys <code>1</code>–<code>3</code> is free outside combat and locked to an <strong>8-second cooldown</strong> during active combat.</li>'
        f'<li><strong>Shared inventory &amp; Type Plates:</strong> All passive items apply to every Pokémon in your party. Type Plates grant +2 ranks to that type\'s passive and +15% damage for that type whenever it is present in your roster.</li>'
        f'<li><strong>XP sharing:</strong> Your active Pokémon gets 100% XP while benched teammates earn <strong>35% XP</strong> (70% with XP-share effects) — plan your evolution breakpoints with our <a href="{ROUTE}how-to-evolve/">Evolution XP calculator</a>.</li>'
        f'<li><strong>Luck synergy:</strong> Starting with Normal (+2 Luck), Fairy (+2 Luck) or Dark/Psychic/Poison (+1 Luck) accelerates high-tier item drops — check exact floors in our <a href="{ROUTE}luck-guide/">Luck &amp; Item Tiers guide</a>.</li></ul>'
        f'{shot_fig("combat", "PokéIsaac Chapter 1 room showing Pikachu in combat with the 8-row stat panel on the bottom left and minimap on the top right")}</section>'
        f'<section id="type-tower"><h2>Type Tower &amp; Indigo League team strategy</h2>'
        f'<p><strong>Type Tower</strong> comprises <strong>18 single-type towers of 30 floors</strong>. You may bring only single-type basic Pokémon of that tower\'s element with <strong>no legendaries</strong>, so pure-type passive procs (+50% trigger rate) matter far more than multi-type swapping. Clearing any tower for the first time rewards <strong>2,000 Tokens and 5 Golden Tickets</strong>.</p>'
        f'<p><strong>Indigo League</strong> rotates regions monthly (currently <code>T6 · Hoenn</code>) with 8 gym badges and grants <strong>1.8× XP</strong>, making three-stage evolving starters (Lv 14 → Lv 32) scale dramatically faster than in Classic.</p>'
        f'{shot_fig("mode", "PokéIsaac v1.2.0 mode select showing Indigo League T6 Hoenn, Classic, Type Tower and Co-op cards")}</section>'
        f'{faq_html(faqs)}'
        f'</article>'
    )
    return shell(
        'Best Teams in PokéIsaac: Type Passives & Coverage Tool',
        'Build stronger 3-Pokémon teams in PokéIsaac with 3 starter blueprints, all 18 client type passives (+50% pure-type bonus) and a 3-slot coverage checker.',
        body, slug='best-teams', data_format='beginner', og_image='/assets/poke-isaac/team-panel-1280.webp',
        include_hub=False, include_play=False, include_tools=True, include_ads=True,
    ), [q for q, _ in faqs]


def render_evolve(data):
    """How to Evolve guide (beginner format + exact integer Evolution XP calculator)."""
    lv = data['level']
    berries_rows = ''.join(
        f'<tr><td><strong>{escape(b["name"])}</strong></td><td>{escape(b["effect"])}</td></tr>'
        for b in data['pokeamigo_berries']
    )
    evo_rows = ''.join(
        f'<tr><td><strong>{escape(r["stage"])}</strong></td><td>{escape(r["hp"])}</td>'
        f'<td>{escape(r["dmg"])}</td><td>{escape(r["size"])}</td><td>{escape(r["speed"])}</td></tr>'
        for r in lv['evo_bonus']
    )
    faqs = [
        (
            'At what level do Pokémon evolve in PokéIsaac?',
            'In Classic and Indigo League, 3-stage evolution lines evolve automatically at Level 14 and Level 32, while 2-stage lines evolve at Level 20. Evolution Stones and Rare Candies can also trigger evolution immediately during a run.'
        ),
        (
            'Do Pokémon levels and evolutions carry over between runs?',
            'No. In-run levels (up to Level 60) and evolutions reset when a run ends. Each new Classic or Indigo League run starts from Level 1.'
        ),
        (
            'Do benched Pokémon earn XP toward evolution?',
            'Yes. Inactive teammates on your 3-Pokémon roster gain 35% of earned XP automatically (rising to 70% with experience-sharing effects). PokéAmigo companion matching adds up to +30% extra XP for that Pokémon.'
        ),
        (
            'What happens if I pick up an Everstone?',
            'Everstone blocks automatic level-up evolution (Lv 14, 20 and 32 are skipped silently). However, if you later pick up an evolution item such as an Evolution Stone or Rare Candy while holding Everstone, it triggers compensation immediately: +0.7 DMG, +2 Max HP (up to the HP cap) and +2 HP healing.'
        ),
    ]

    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>How to Evolve in PokéIsaac: Levels, Stones &amp; XP</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026 · Patch {data["version"]} ({data["build"]})</p>'
        f'<p class="lead">Pokémon evolve automatically inside Classic and Indigo League runs at Level 14 and Level 32 (for 3-stage lines) or Level 20 (for 2-stage lines), or instantly with Evolution Stones and Rare Candies.</p></header>'
        f'<article class="play-notes">'
        f'<div class="answer-box"><strong class="ans-kicker">How to evolve faster in every run</strong>'
        f'<ol><li><strong>Play Classic or Indigo League</strong> — leveling and automatic evolution are active in those two modes (Indigo League grants <strong>1.8× XP</strong>).</li>'
        f'<li><strong>Hit the exact breakpoints</strong>: <strong>Lv 14</strong> (1st stage) and <strong>Lv 32</strong> (final stage) for 3-stage lines, or <strong>Lv 20</strong> for 2-stage lines.</li>'
        f'<li><strong>Keep evolving Pokémon active during boss kills</strong>: regular enemies grant 1 base XP, bosses grant <strong>12×</strong> and Mega bosses grant <strong>25×</strong>, while benched slots only receive <strong>35%</strong> (70% with XP share).</li>'
        f'<li><strong>Grab Evolution Stones or Rare Candies</strong> from Treasure Rooms, Shops or Secret Rooms to evolve immediately without waiting for the level threshold.</li></ol></div>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#evo-calc">XP calculator</a><a href="#evo-bonuses">Evolution stat gains</a>'
        f'<a href="#stones">Stones &amp; Everstone</a><a href="#pokeamigo-xp">PokéAmigo XP &amp; berries</a><a href="#faq">FAQ</a></nav>'
        f'<section class="wide-sec" id="evo-calc"><h2>Interactive Evolution XP &amp; Kills Calculator</h2>'
        f'<p>Uses PokéIsaac\'s exact client XP curve: each level needs <code>4 + 2 × level</code> XP (max Level 60), enemy XP scales by <code>+8.5%</code> per zero-based <code>scaleFloor</code> (capped at 45, i.e. Classic effective floor 46; Indigo League maps Gyms 1–8 to <code>scaleFloor</code> 0–14, Elite Four to 16–19 and Champion to 20), and Indigo League multiplies XP by <code>1.8×</code>.</p>'
        f'<div class="tool-card">'
        f'<div class="tool-grid">'
        f'<div class="filter-field"><label for="evo-chain">Evolution target</label>'
        f'<select id="evo-chain"><option value="3stage-1">3-stage: 1st Evolution (Lv 14)</option><option value="2stage">2-stage Evolution (Lv 20)</option><option value="3stage-2">3-stage: Final Evolution (Lv 32)</option></select></div>'
        f'<div class="filter-field"><label for="evo-level">Current level (1–59)</label><input id="evo-level" type="number" min="1" max="59" value="1"></div>'
        f'<div class="filter-field"><label for="evo-mode">Game mode</label><select id="evo-mode"><option value="classic">Classic (1.0× XP)</option><option value="liga">Indigo League (1.8× XP)</option></select></div>'
        f'<div class="filter-field"><label for="evo-floor">Effective floor (Classic 1–46 / League stage 1–13)</label><input id="evo-floor" type="number" min="1" max="46" value="1"></div>'
        f'<div class="filter-field"><label for="evo-role">Party role</label><select id="evo-role"><option value="active">Active on field (100%)</option><option value="bench">Benched teammate (35%)</option><option value="share">Benched w/ XP share (70%)</option></select></div>'
        f'<div class="filter-field"><label for="evo-amigo">PokéAmigo XP bonus (0–30%)</label><input id="evo-amigo" type="number" min="0" max="30" value="0"></div>'
        f'</div>'
        f'<div class="tool-results">'
        f'<div class="stat-box"><span>Target level</span><strong id="evo-out-target">Lv 14</strong></div>'
        f'<div class="stat-box"><span>Total XP required</span><strong id="evo-out-xp">234 XP</strong></div>'
        f'<div class="stat-box"><span>XP per regular enemy</span><strong id="evo-out-rate">1.000 XP / enemy</strong></div>'
        f'<div class="stat-box"><span>Estimated kills needed</span><strong id="evo-out-kills">234 regular enemies</strong></div>'
        f'</div><p class="status-note" id="evo-calc-status" aria-live="polite"></p></div>'
        f'{shot_fig("combat", "PokéIsaac Chapter 1 room showing the top-left Lv. 1 level counter beside hearts and the stat panel on the bottom left", eager=True)}</section>'
        f'<section id="evo-bonuses"><h2>Exact level-up and evolution stat bonuses</h2>'
        f'<p>Every single level-up heals <strong>+1 HP</strong> and multiplies your base stats by <strong>+0.8% DMG</strong>, <strong>-0.4% fire-rate delay</strong> (faster shooting) and <strong>+0.2% Speed</strong> up to Level 60. Crossing an evolution stage adds flat permanent bonuses for the rest of the run:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéIsaac evolution stat bonuses">'
        f'<table><thead><tr><th>Milestone</th><th>Max HP</th><th>Damage</th><th>Hitbox / Size</th><th>Speed</th></tr></thead>'
        f'<tbody>{evo_rows}</tbody></table></div>'
        f'{shot_fig("team-panel", "PokéIsaac My Team screen showing Pikachu in Slot 1 Leader, two empty team slots, and the floor type-coverage panel below")}</section>'
        f'<section id="stones"><h2>Evolution Stones, Rare Candies and Everstone</h2>'
        f'<p>Stone-based Pokémon (such as Eevee, Pikachu or Gloom lines) can evolve immediately when you pick up their matching <strong>Evolution Stone</strong> (Fire, Water, Thunder, Leaf, Moon, Sun, Dusk, Shiny, Dawn or Ice Stone) or reach their evolution threshold. <strong>Rare Candy</strong> advances levels/evolution directly, and after evolving your level jumps to at least the milestone level so you never fall behind the curve.</p>'
        f'<p><strong>Everstone trade-off:</strong> Holding an Everstone makes <code>Level.canEvolve()</code> skip automatic level evolutions (Lv 14, 20 and 32) without granting a level-up bonus, keeping your smaller hitbox and base speed. Instead, the compensation triggers whenever you pick up an evolution item (such as an Evolution Stone or Rare Candy) that invokes evolution: Everstone blocks the evolution and grants <strong>{lv["everstone_bonus"]["dmg"]}</strong>, <strong>{lv["everstone_bonus"]["max_hp"]}</strong> and <strong>{lv["everstone_bonus"]["heal"]}</strong>.</p>'
        f'{shot_fig("wiki-panel", "PokéIsaac in-game Wiki menu showing 413 Items and 46 Mechanics entries where stone items and evolution rules can be checked mid-run")}</section>'
        f'<section id="pokeamigo-xp"><h2>PokéAmigo companion XP boost and starting berries</h2>'
        f'<p>If you care for the same Pokémon in <strong>PokéAmigo</strong> (<code>tamapoke.pokeisaac.com</code>), bringing it into a run grants up to <strong>+30% bonus XP</strong> and lets it survive up to <strong>2 fatal hits per run</strong>. You can also pack one Berry from your PokéAmigo bag before starting:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéAmigo starting berry bonuses">'
        f'<table><thead><tr><th>Berry</th><th>Pre-run bonus</th></tr></thead><tbody>{berries_rows}</tbody></table></div>'
        f'<p>Pair fast-evolving starters with balanced type coverage in our <a href="{ROUTE}best-teams/">Best Teams guide</a> or boost your item pool early with our <a href="{ROUTE}luck-guide/">Luck &amp; Item Tiers guide</a>.</p></section>'
        f'{faq_html(faqs)}'
        f'</article>'
    )
    return shell(
        'How to Evolve in PokéIsaac: Levels 14/20/32, Stones & XP',
        'Learn how Pokémon evolve in PokéIsaac: Lv 14/20/32 automatic rules, exact 4+2*lv XP calculator, Evolution Stones, Everstone bonus and PokéAmigo +30% XP.',
        body, slug='how-to-evolve', data_format='beginner', og_image='/assets/poke-isaac/combat-1280.webp',
        include_hub=False, include_play=False, include_tools=True, include_ads=True,
    ), [q for q, _ in faqs]


def render_secret_rooms(data):
    """F5 location/mechanics guide for Secret Rooms & Super Secret Rooms (img before first H2)."""
    sr = data['secret_rooms']
    faqs = [
        (
            'How do you open a Secret Room in PokéIsaac?',
            'Walk up to the center of a blank wall bordering the suspected empty grid cell and press Q (or LT on gamepad) to drop a Voltorb. When the Voltorb explodes against the right wall, a doorway opens permanently.'
        ),
        (
            'Can a Secret Room or Super Secret Room spawn next to the Boss room?',
            'No. PokéIsaac\'s floor generator strictly excludes any grid cell touching the Boss room for both Secret Rooms and Super Secret Rooms.'
        ),
        (
            'Why can\'t I see cracks for the Super Secret Room?',
            'Super Secret Rooms are attempted from Floor 2 onward in Classic mode (modern generator genVer >= 5) with no wall cracks at all, and are skipped if no valid slot exists. Look for an empty grid tile touching exactly one visible non-Boss, non-Secret, non-Super Secret room — preferably a normal room far from the start.'
        ),
        (
            'What items only appear in Super Secret Rooms?',
            'Six Halloween-pool relics drop from Super Secret altars, Pumpkaboo cauldrons or ghost minibosses: Ghost Candy, Candy Sack, Spectral Mask, Anima Stone, Cursed Talisman and Ragged Costume.'
        ),
    ]

    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>PokéIsaac Secret Rooms &amp; Super Secret Rooms</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026 · Patch {data["version"]} ({data["build"]})</p>'
        f'<p class="lead">Normal Secret Rooms pick the highest-scoring non-Boss gap from Floor 1; crackless Super Secret Rooms are attempted from Floor 2 in Classic mode next to a single visible room.</p></header>'
        f'<article class="play-notes">'
        f'<div class="answer-box"><strong class="ans-kicker">One-line spawn rule</strong>'
        f'<p><strong>Secret (F1+):</strong> Voltorb (<code>Q</code>) the highest-scoring non-Boss gap (Treasure/Shop/Heal count 1.75×, others 1.0×; usually 2–4 neighbors, occasionally 1). <strong>Super Secret (Classic F2+):</strong> bomb a crackless wall touching exactly 1 visible non-Boss/non-Secret room (skipped if none fits).</p></div>'
        f'{shot_fig("combat", "PokéIsaac Chapter 1 floor minimap in the top-right corner alongside the Voltorb counter on the top left used to bomb Secret Room walls", eager=True)}'
        f'<section id="comparison"><h2>Secret Room vs Super Secret Room rules</h2>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#comparison">Secret vs Super Secret</a><a href="#find-normal">Find Secret Rooms</a>'
        f'<a href="#find-super">Find Super Secret Rooms</a><a href="#inside">Inside loot &amp; Kecleon</a><a href="#faq">FAQ</a></nav>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Secret Room vs Super Secret Room comparison">'
        f'<table><thead><tr><th>Rule</th><th>Secret Room</th><th>Super Secret Room</th></tr></thead><tbody>'
        f'<tr><td>Where &amp; when it spawns</td><td><strong>Floor {sr["normal_start_floor"]}+</strong> (any floor with a valid non-Boss neighbor)</td><td><strong>Classic mode (genVer ≥ 5), Floor {sr["super_start_floor"]}+</strong> (attempted per floor; skipped if no valid tile exists)</td></tr>'
        f'<tr><td>Wall crack clue</td><td>Yes — cracked wall hint when present</td><td><strong>No cracks</strong> (pure minimap deduction)</td></tr>'
        f'<tr><td>Map placement rule</td><td>Highest non-zero neighbor score: Treasure / Shop / Heal = <strong>1.75</strong>, other rooms = <strong>1.0</strong> (usually 2–4 neighbors, can be 1)</td><td>Must touch <strong>exactly 1</strong> visible room (any non-Boss/Secret/Super Secret room); weighted by <code>1 + dist</code> plus <code>+1</code> bonus if that neighbor is a normal room</td></tr>'
        f'<tr><td>Forbidden neighbors</td><td>Never adjacent to <strong>Boss</strong> room</td><td>Never adjacent to <strong>Boss</strong>, <strong>Secret</strong> or <strong>Super Secret</strong> room</td></tr>'
        f'<tr><td>How to open</td><td>Drop a Voltorb (<code>Q</code> / <code>LT</code>) against the wall center</td><td>Drop a Voltorb (<code>Q</code> / <code>LT</code>) against the wall center</td></tr>'
        f'<tr><td>Typical contents</td><td>Loose loot, chests, slot machine, fainted Meowth or <strong>Kecleon\'s Black Market</strong> (base item price 20 PokéDollars)</td><td>Pumpkaboo Trick-or-Treat cauldron, Halloween relic altar, or a Ghost miniboss guarding a relic</td></tr>'
        f'</tbody></table></div></section>'
        f'<section id="find-normal"><h2>Step-by-step: finding the normal Secret Room without wasting Voltorbs</h2>'
        f'<ol><li><strong>Reveal the full floor layout first</strong> before spending Voltorbs so you can see every empty inner square on the top-right minimap.</li>'
        f'<li><strong>Ignore every cell touching the Boss room</strong> — the generator disqualifies Boss-adjacent tiles outright.</li>'
        f'<li><strong>Score remaining gaps</strong>: give <code>1.75</code> points for each adjacent Treasure, Shop or Heal room and <code>1.0</code> point for each other room. Any non-zero gap is eligible (even a single-neighbor tile on tight snake maps), though pockets touching 2–4 rooms or a Shop + Treasure pair (<code>3.5</code>) win most floors.</li>'
        f'<li>Stand in any adjacent room facing that gap, check for rocks blocking the wall center, and press <code>Q</code> to place a Voltorb.</li></ol></section>'
        f'<section id="find-super"><h2>Step-by-step: finding the Super Secret Room (Classic Floor 2+)</h2>'
        f'<ol><li>Skip searching on Floor 1 or outside Classic mode — Super Secret Rooms are only attempted starting on <strong>Classic Floor 2</strong> (and are skipped if no single-neighbor tile exists).</li>'
        f'<li>Look along the outer perimeter of the minimap for corridors and dead-end rooms <strong>furthest from the starting room</strong> (the generator weights candidates by <code>1 + distance</code>, plus an extra <code>+1</code> weight when the single neighbor is a normal room).</li>'
        f'<li>Verify that the empty outer tile touches <strong>only that single visible room</strong> (and is not next to the Boss, Secret or another Super Secret room) — if a second visible room borders the tile, it cannot be a Super Secret Room.</li>'
        f'<li>Place a Voltorb on that wall (no cracks are drawn for Super Secret doors) to reveal the hidden entrance.</li></ol></section>'
        f'<section id="inside"><h2>Kecleon\'s Black Market &amp; Super Secret Room rewards</h2>'
        f'<p>Inside a normal Secret Room, <strong>Kecleon\'s Black Market</strong> sells rare Secret-pool items (base price <strong>{sr["secret_item_price_base"]} PokéDollars</strong> before floor price scaling) alongside potential chest vaults, slot machines or coin drops. Save extra PokéDollars before bombing a suspected Secret Room so you can afford Kecleon\'s pedestals immediately.</p>'
        f'<p>Inside a Super Secret Room, stepping on Pumpkaboo\'s cauldron triggers <strong>Treat</strong> (a Soul Heart and 3 PokéDollars) or <strong>Trick</strong> (45% chance of a free Halloween relic, 35% chance of a Ghost ambush that pays a reward on clear, or other surprises). The six exclusive Super Secret relics are: <strong>{", ".join(sr["super_secret_halloween_items"])}</strong> — including <em>Ghost Candy</em> (+0.15 DMG per 12 kills, up to +1.5) and <em>Anima Stone</em> (chain-damages the nearest enemy for 10% max HP on kill).</p>'
        f'{shot_fig("wiki-panel", "PokéIsaac built-in Wiki category menu highlighting Items, Enemies, Bosses, Types, Rooms (24 entries), World and Mechanics")}'
        f'<p>Want higher-tier items inside Treasure Rooms, Shops and Boss drops on earlier floors? Use our <a href="{ROUTE}luck-guide/">Luck &amp; Item Tiers calculator</a>, or check <a href="{ROUTE}best-teams/">Best Teams</a> for high-Luck starting types (+2 Luck on Normal and Fairy).</p></section>'
        f'{faq_html(faqs)}'
        f'</article>'
    )
    return shell(
        'PokéIsaac Secret Rooms & Super Secret Rooms: Spawn Rules',
        'Find Secret Rooms (Floor 1+, 1.75x special-room weight) and crackless Super Secret Rooms (Floor 2+, single-neighbor) in PokéIsaac plus Kecleon loot.',
        body, slug='secret-rooms', data_format='location', og_image='/assets/poke-isaac/combat-1280.webp',
        include_hub=False, include_play=False, include_tools=False, include_ads=True,
    ), [q for q, _ in faqs]


def render_luck(data):
    """Luck & Item Tiers guide (other format + exact integer Tier/Drop calculator)."""
    lk = data['luck']
    tier_rows = ''.join(
        f'<tr><td><strong>Tier {t["tier"]}</strong></td>'
        f'<td>Floor {t["base_floor"]}</td>'
        f'<td>Floor {max(1, t["base_floor"] - 2)}</td>'
        f'<td>Floor {max(1, t["base_floor"] - 4)}</td>'
        f'<td>Floor {max(1, t["base_floor"] - 6)}</td></tr>'
        for t in lk['tier_floors']
    )
    faqs = [
        (
            'What is the biggest effect of Luck in PokéIsaac?',
            'Each +1 point of Luck advances the effective floor for Item Tier unlocks by 2 floors. At 0 Luck, Tier 2/3/4 items start appearing on Floors 4, 9 and 15; at +3 Luck, they unlock on Floors 1, 3 and 9.'
        ),
        (
            'Does Luck have a cap in PokéIsaac?',
            'Room-clear and enemy-kill pickup drop rates clamp Luck between -5 and +8 (capping kill drops at 10.0% and room-clear drops at 56.0%). Item Tier floor advancement and percentage-based shot procs continue scaling with your full Luck stat.'
        ),
        (
            'Which Pokémon types start with bonus Luck?',
            'Normal and Fairy Pokémon start with +2 innate Luck (advancing item tiers by 4 floors from Floor 1), while Psychic, Poison and Dark Pokémon start with +1 innate Luck.'
        ),
        (
            'How do I start a run with extra Luck right away?',
            'Bring a Normal or Fairy Pokémon on your team and equip a Pecha Berry from PokéAmigo before entering a run for an extra +1 starting Luck.'
        ),
    ]

    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>PokéIsaac Luck Guide: Item Tiers &amp; Drop Formulas</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026 · Patch {data["version"]} ({data["build"]})</p>'
        f'<p class="lead">Every +1 Luck unlocks Tier 2–4 items 2 floors earlier and scales pickup drops up to +8 Luck.</p></header>'
        f'<article class="play-notes">'
        f'<div class="answer-box"><strong class="ans-kicker">Exact Luck formulas (v1.2.0)</strong>'
        f'<p><strong>Item Tiers:</strong> <code>scaleFloor + 1 + 2 × Luck</code> vs Tier 1 (1), Tier 2 (4), Tier 3 (9), Tier 4 (15) — Indigo League maps Gym 1–8 to <code>scaleFloor</code> 0–14. <strong>Drops (-5…+8):</strong> Kill <code>6% + 0.5%×Luck</code> · Clear <code>40% + 2%×Luck</code>.</p></div>'
        f'<nav class="play-jump" aria-label="On this page">'
        f'<a href="#luck-calc">Luck calculator</a><a href="#tier-table">Item Tier table</a>'
        f'<a href="#sources">How to get Luck</a><a href="#procs">Combat proc scaling</a><a href="#faq">FAQ</a></nav>'
        f'<section class="wide-sec" id="luck-calc"><h2>Interactive Item Tier &amp; Luck Drop Calculator</h2>'
        f'<p>Select Classic (effective floor 1–46; special Classic maps can override via <code>floorDef.eff</code>) or Indigo League (Stage 1–13: Gyms 1–8, Elite Four 9–12, Champion 13) and enter your Luck stat next to the green clover HUD icon.</p>'
        f'<div class="tool-card">'
        f'<div class="tool-grid">'
        f'<div class="filter-field"><label for="luck-mode">Game mode</label><select id="luck-mode"><option value="classic">Classic (effective floor 1–46)</option><option value="liga">Indigo League (stage 1–13)</option></select></div>'
        f'<div class="filter-field"><label for="luck-floor">Floor / League stage</label><input id="luck-floor" type="number" min="1" max="46" value="1"></div>'
        f'<div class="filter-field"><label for="luck-stat">Character + item Luck (-5 to +15)</label><input id="luck-stat" type="number" min="-5" max="15" value="2"></div>'
        f'<div class="check-field"><input id="luck-pecha" type="checkbox"><label for="luck-pecha">Pecha Berry (+1 Luck from PokéAmigo)</label></div>'
        f'</div>'
        f'<div class="tool-results">'
        f'<div class="stat-box"><span>Max unlocked Item Tier</span><strong id="luck-out-tier">Tier 2 max</strong></div>'
        f'<div class="stat-box"><span>Effective floor</span><strong id="luck-out-eff">Effective floor 5</strong></div>'
        f'<div class="stat-box"><span>Earliest unlock floors</span><strong id="luck-out-unlock">Tier 2: F1 · Tier 3: F5 · Tier 4: F11</strong></div>'
        f'<div class="stat-box"><span>Drop rates (econ clamp -5..+8)</span><strong id="luck-out-drops">Kill drop: 7.0% · Room clear: 44.0%</strong></div>'
        f'</div><p class="status-note" id="luck-calc-status" aria-live="polite"></p></div>'
        f'{shot_fig("combat", "PokéIsaac combat HUD showing the bottom-left stat column with the green clover Luck counter set to 1 alongside Damage, Fire Rate, Speed and Range", eager=True)}</section>'
        f'<section id="tier-table"><h2>Item Tier unlock floors by Luck</h2>'
        f'<p>Because your active roster shares items and Luck checks use the highest positive Luck in your party (or lowest negative Luck if everyone is below zero), putting even one high-Luck Pokémon on your team lifts the entire run\'s item pool:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéIsaac Item Tier unlock floors by Luck">'
        f'<table><thead><tr><th>Item Tier</th><th>0 Luck</th><th>+1 Luck</th><th>+2 Luck</th><th>+3 Luck</th></tr></thead>'
        f'<tbody>{tier_rows}</tbody></table></div></section>'
        f'<section id="sources"><h2>Best ways to stack Luck from Floor 1</h2>'
        f'<ul><li><strong>Normal &amp; Fairy starters (+2 innate Luck):</strong> Immediately advance Tier 2 items to Floor 1 (with +2 Luck, Effective Floor = 5 on F1!) and Tier 4 items to Floor 11. Compare team synergies in our <a href="{ROUTE}best-teams/">Best Teams guide</a>.</li>'
        f'<li><strong>Psychic, Poison &amp; Dark starters (+1 innate Luck):</strong> Pull Tier 2 down to Floor 2 and Tier 4 down to Floor 13.</li>'
        f'<li><strong>PokéAmigo Pecha Berry (+1 Luck):</strong> Equip a Pecha Berry before launching a run (see our <a href="{ROUTE}download/#pokeamigo">PokéAmigo setup guide</a>) to stack +3 starting Luck on Normal/Fairy rosters.</li>'
        f'<li><strong>Luck passive items:</strong> Shop and Treasure Room items granting <code>+1 Luck</code> (such as 15-coin Luck items) pay back over long Classic and Endless runs via earlier Tier 3/4 pedestals and higher room-clear pickup rates.</li></ul>'
        f'{shot_fig("wiki-panel", "PokéIsaac in-game Wiki menu showing 413 Items and 46 Mechanics entries for checking item tiers and luck effects")}</section>'
        f'<section id="procs"><h2>How Luck affects drops and weapon procs</h2>'
        f'<p>Beyond Item Tiers, Luck scales two separate systems in the client:</p>'
        f'<ul><li><strong>Room &amp; enemy pickups (clamped -5 to +8):</strong> At 0 Luck, enemy kills have a <strong>6.0%</strong> pickup chance and room clears have a <strong>40.0%</strong> reward chance. At +8 Luck, those reach their economy caps of <strong>10.0%</strong> and <strong>56.0%</strong> (dropping to 3.5% and 30.0% at -5 Luck).</li>'
        f'<li><strong>On-hit item &amp; weapon procs:</strong> Multiple offensive modifiers add <code>+1%</code> (or <code>+2%</code>) trigger chance per Luck point, letting high-Luck builds trigger extra-shot and bonus-multiplier passives far more reliably. Combine high Luck with bombing every floor\'s <a href="{ROUTE}secret-rooms/">Secret Room</a> to turn extra coins and keys into Black Market relics.</li></ul></section>'
        f'{faq_html(faqs)}'
        f'</article>'
    )
    return shell(
        'PokéIsaac Luck Guide: Item Tier Floors & Drop Formulas',
        'Exact PokéIsaac Luck mechanics: every +1 Luck unlocks Tier 2–4 items 2 floors earlier, raises clear/kill drops up to +8 Luck, plus an interactive calculator.',
        body, slug='luck-guide', data_format='other', og_image='/assets/poke-isaac/combat-1280.webp',
        include_hub=False, include_play=False, include_tools=True, include_ads=True,
    ), [q for q, _ in faqs]


def render_about(data):
    email = load_contact_email()
    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>About PokéIsaac Guides</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026</p>'
        f'<p class="lead">Independent editorial guides and interactive calculators for PokéIsaac, maintained by Megabonk.org.</p></header>'
        f'<article class="play-notes">'
        f'<section id="identity"><h2>Unofficial fan guide</h2>'
        f'<p>This PokéIsaac section is published independently by Megabonk.org. It is not affiliated with, sponsored or endorsed by SrBatai, Nintendo, Creatures Inc., GAME FREAK inc., The Pokémon Company, Edmund McMillen or Nicalis.</p>'
        f'<p>Game play happens directly on the original project at {ext(GAME, "pokeisaac.com")}. All PokéIsaac accounts, cloud saves, leaderboards and Discord links belong solely to the original project.</p></section>'
        f'<section id="method"><h2>How we verify numbers and respect licenses</h2>'
        f'<p>Mechanics, formulas, mode rules and download statuses on these pages are checked directly against the live {data["version"]} ({data["build"]}) client, official legal notice and download page on pokeisaac.com. Because PokéIsaac\'s Pokémon sprites and item icons use non-commercial licenses (PMDCollab CC BY-NC 4.0 and non-commercial Pokémon sprite sets), our guides rely on verified formulas, text tables, original interactive calculators and contextual UI screenshots rather than redistributing non-commercial sprite packs.</p>'
        f'<p>Spotted a patch change or outdated number? Reach us via our <a href="{ROUTE}contact/">Contact page</a> or write to <a href="mailto:{email}">{email}</a>.</p></section>'
        f'</article>'
    )
    return shell(
        'About PokéIsaac Guides | Megabonk',
        'Editorial scope, unofficial status and source verification standards for Megabonk.org\'s PokéIsaac guide section.',
        body, slug='about', data_format='other', og_image='/assets/poke-isaac/mode-1280.webp',
        include_hub=False, include_play=False, include_tools=False, include_ads=False,
    )


def render_contact(data):
    email = load_contact_email()
    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>Contact PokéIsaac Guides</h1>'
        f'<p class="meta-line">Megabonk.org · Updated 25 December 2026</p>'
        f'<p class="lead">Report outdated patch numbers, broken links or calculator bugs in our PokéIsaac guides.</p></header>'
        f'<article class="play-notes">'
        f'<section id="editorial"><h2>Editorial corrections</h2>'
        f'<p>Email our guide team at <a href="mailto:{email}">{email}</a>. Please include the page URL, the game version shown at the bottom of the top-right <strong>Menu</strong> drawer (currently {data["version"]}) and what changed.</p></section>'
        f'<section id="game-support"><h2>Game accounts, bans and lost saves</h2>'
        f'<p>Megabonk.org cannot access PokéIsaac accounts, reset passwords, recover saves or review game moderation appeals. For game-side support, use the official Discord server or the contact details listed on {ext(data["official_urls"]["legal"], "pokeisaac.com/legal-en.html")}.</p></section>'
        f'</article>'
    )
    return shell(
        'Contact PokéIsaac Guides | Megabonk',
        'How to contact Megabonk.org for corrections to our PokéIsaac guides, plus where to reach official game support.',
        body, slug='contact', data_format='other', og_image='/assets/poke-isaac/mode-1280.webp',
        include_hub=False, include_play=False, include_tools=False, include_ads=False,
    )


def render_404(data):
    body = (
        f'<header class="article-head" id="guide">'
        f'<h1>Page Not Found in PokéIsaac Guides</h1>'
        f'<p class="lead">The PokéIsaac page you requested does not exist or has moved. Choose one of the live guides below.</p></header>'
        f'<article class="play-notes">'
        f'<section class="wide-sec" id="routes"><h2>Browse live PokéIsaac guides</h2>'
        f'<div class="blueprint-grid">'
        f'<div class="blueprint-card"><h3><a href="{ROUTE}">Play PokéIsaac &amp; Start Guide</a></h3><p>Launch the original browser window, controls, saves and quick answers.</p></div>'
        f'<div class="blueprint-card"><h3><a href="{ROUTE}codes/">Codes &amp; Discord 270 Tokens</a></h3><p>Redeem Code path, Creator Codes and official Discord /link steps.</p></div>'
        f'<div class="blueprint-card"><h3><a href="{ROUTE}download/">Windows, Android APK &amp; Mobile</a></h3><p>Official apps.html closed-beta status, browser play and fake APK checks.</p></div>'
        f'<div class="blueprint-card"><h3><a href="{ROUTE}best-teams/">Best Teams &amp; Type Coverage</a></h3><p>Starter trio blueprints, 18 type passives and the 3-slot coverage checker.</p></div>'
        f'<div class="blueprint-card"><h3><a href="{ROUTE}how-to-evolve/">How to Evolve &amp; XP Calculator</a></h3><p>Levels 14/20/32, Evolution Stones, Everstone and PokéAmigo +30% XP.</p></div>'
        f'<div class="blueprint-card"><h3><a href="{ROUTE}secret-rooms/">Secret Rooms</a> &amp; <a href="{ROUTE}luck-guide/">Luck Guide</a></h3><p>Floor spawn weights, Super Secret Rooms and Tier 2–4 Luck formulas.</p></div>'
        f'</div></section></article>'
    )
    return shell(
        'Page Not Found — PokéIsaac Guides | Megabonk',
        'The requested PokéIsaac guide page could not be found. Browse live guides for codes, downloads, teams, evolution, secret rooms and Luck.',
        body, slug='', data_format='other', og_image='/assets/poke-isaac/mode-1280.webp',
        include_hub=False, include_play=False, include_tools=False, include_ads=False, noindex=True,
    )


def write_bytes_if_changed(path, new_bytes):
    if path.exists() and path.read_bytes() == new_bytes:
        return False
    path.write_bytes(new_bytes)
    return True


def sync_in_place_list(items, prefix, desired):
    """Replace entries matching prefix in-place preserving first index (00 §0.2 #9)."""
    first_idx = next((i for i, x in enumerate(items) if x.startswith(prefix)), None)
    kept = [x for x in items if not x.startswith(prefix)]
    if first_idx is None:
        return kept + list(desired)
    return kept[:first_idx] + list(desired) + kept[first_idx:]


def sync_game_seo(faq_map):
    """Sync data/game-seo.json before write_html so site_analytics/game_seo matches new FAQ questions."""
    seo_path = ROOT / 'data/game-seo.json'
    seo_raw = seo_path.read_bytes()
    seo_eol = '\r\n' if b'\r\n' in seo_raw else '\n'
    seo = json.loads(seo_raw.decode('utf-8'))
    for rel, qs in faq_map.items():
        seo.setdefault('pages', {})[rel] = {
            'questions': list(qs),
            'faq_review': 'Reviewed visible FAQ in scripts/build_pokeisaac.py (2026-12-25).',
            'language_review': 'English task; no equivalent language task established.',
            'reviewed_candidates': list(qs),
        }
    seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + '\n').replace('\n', seo_eol).encode('utf-8')
    write_bytes_if_changed(seo_path, seo_bytes)


def sync_shared_registries(faq_map, manifest_data):
    """Sync game-seo.json, integrations.json, pages_list.txt and privacy-policy.html preserving EOL and order."""
    sync_game_seo(faq_map)

    # 2. config/integrations.json (in-place order preserved, strict < date guard on change_reference)
    int_path = ROOT / 'config/integrations.json'
    int_raw = int_path.read_bytes()
    int_eol = '\r\n' if b'\r\n' in int_raw else '\n'
    integ = json.loads(int_raw.decode('utf-8'))
    ordinary = [
        f'poke-isaac/{p["slug"]}/index.html' if p['slug'] else 'poke-isaac/index.html'
        for p in manifest_data['pages'] if not p.get('plain')
    ]
    tools_src = f'/assets/poke-isaac/tools.js?v={asset_hash("assets/poke-isaac/tools.js")}'
    found_tools = False
    for entry in integ['integrations']:
        if entry['id'] in ('nitropay-stub', 'nitropay-loader', 'nitropay-units'):
            entry['include'] = sync_in_place_list(entry['include'], 'poke-isaac/', ordinary)
        elif entry['id'] == 'pokeisaac-tools':
            entry['include'] = list(TOOLS_PAGES)
            entry['checks'][0]['attrs']['src'] = tools_src
            found_tools = True
    if not found_tools:
        new_block = {
            'id': 'pokeisaac-tools',
            'kind': 'functional',
            'enabled': True,
            'authorization': '2026-12-25 PI-BUQUAN: local in-memory calculators & copy helper on 4 PokéIsaac guide pages (codes, how-to-evolve, luck-guide, best-teams); zero network or storage.',
            'include': list(TOOLS_PAGES),
            'exclude': [],
            'checks': [{
                'tag': 'script',
                'attrs': {'src': tools_src},
                'boolean_attrs': ['defer'],
                'location': 'head',
                'count': 1,
            }],
        }
        play_idx = next((i for i, e in enumerate(integ['integrations']) if e['id'] == 'pokeisaac-play'), None)
        if play_idx is not None:
            integ['integrations'].insert(play_idx + 1, new_block)
        else:
            integ['integrations'].append(new_block)
    # Strict < date prefix guard on top-level change_reference (00 §0.2 #9)
    cur_ref = str(integ.get('change_reference', ''))
    if not cur_ref or cur_ref[:10] < '2026-12-25':
        integ['change_reference'] = '2026-12-25 PI-BUQUAN (+6 PokéIsaac guides inherit NitroPay & local tools.js)'
    int_bytes = (json.dumps(integ, ensure_ascii=False, indent=2) + '\n').replace('\n', int_eol).encode('utf-8')
    write_bytes_if_changed(int_path, int_bytes)

    # 3. pages_list.txt (in-place order preserved, EOL preserved)
    pl_path = ROOT / 'pages_list.txt'
    pl_raw = pl_path.read_bytes()
    pl_eol = '\r\n' if b'\r\n' in pl_raw else '\n'
    lines = [ln for ln in pl_raw.decode('utf-8').replace('\r\n', '\n').split('\n') if ln.strip()]
    want_urls = [
        f'{SITE}{ROUTE}{p["slug"]}/' if p['slug'] else f'{SITE}{ROUTE}'
        for p in manifest_data['pages']
    ]
    new_lines = sync_in_place_list(lines, f'{SITE}{ROUTE}', want_urls)
    pl_bytes = (pl_eol.join(new_lines) + pl_eol).encode('utf-8')
    write_bytes_if_changed(pl_path, pl_bytes)

    # 4. privacy-policy.html (#poke-isaac paragraph)
    pr_path = ROOT / 'privacy-policy.html'
    pr_raw = pr_path.read_bytes()
    pr_eol = '\r\n' if b'\r\n' in pr_raw else '\n'
    pr_text = pr_raw.decode('utf-8')
    new_sec = (
        '<h2 id="poke-isaac">PokéIsaac game window &amp; guides</h2>'
        '<p>Updated 25 December 2026. Clicking Play on /poke-isaac/ loads the original game from pokeisaac.com, '
        'including its resources and services (the project names Supabase, Railway, Google, Discord and Cloudflare in its own notice). '
        'Login, guest play and account choices happen inside that window and belong to the original project; hiding the window keeps the same frame connected and does not pause the game. '
        'Local interactive calculators and copy buttons on our PokéIsaac guide pages (/poke-isaac/codes/, /how-to-evolve/, /luck-guide/ and /best-teams/) run entirely in your browser in memory only, without sending input or storing personal data. '
        'Ordinary PokéIsaac pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami/GA4 analytics services described above; About, Contact and 404 carry no advertising.</p>'
    )
    pat = re.compile(r'<h2 id="poke-isaac">.*?</h2>\s*<p>.*?</p>', re.S)
    new_pr, count = pat.subn(new_sec, pr_text, count=1)
    if count != 1:
        raise RuntimeError('privacy-policy.html: failed to match existing #poke-isaac section')
    pr_bytes = new_pr.replace('\r\n', '\n').replace('\n', pr_eol).encode('utf-8')
    write_bytes_if_changed(pr_path, pr_bytes)


def build(as_of=None, as_of_updated=False):
    data = load_data()
    codes_data = load_codes_data()
    as_of_dt = parse_as_of(as_of, as_of_updated, codes_data)
    codes_state = classify_codes(codes_data, as_of_dt)
    manifest = json.loads((ROOT / 'data/poke-isaac-pages.json').read_text(encoding='utf-8'))
    manifest['by'] = {p['slug']: p for p in manifest['pages']}

    home_html, home_qs = render_home(data, codes_state)
    codes_html, codes_qs = render_codes(data, codes_state)
    dl_html, dl_qs = render_download(data)
    teams_html, teams_qs = render_best_teams(data)
    evo_html, evo_qs = render_evolve(data)
    sec_html, sec_qs = render_secret_rooms(data)
    luck_html, luck_qs = render_luck(data)
    about_html = render_about(data)
    contact_html = render_contact(data)
    err404_html = render_404(data)

    faq_map = {
        'poke-isaac/index.html': home_qs,
        'poke-isaac/codes/index.html': codes_qs,
        'poke-isaac/download/index.html': dl_qs,
        'poke-isaac/best-teams/index.html': teams_qs,
        'poke-isaac/how-to-evolve/index.html': evo_qs,
        'poke-isaac/secret-rooms/index.html': sec_qs,
        'poke-isaac/luck-guide/index.html': luck_qs,
        'poke-isaac/about/index.html': [],
        'poke-isaac/contact/index.html': [],
        'poke-isaac/404.html': [],
    }
    sync_game_seo(faq_map)

    pages_out = {
        '': home_html,
        'codes': codes_html,
        'download': dl_html,
        'best-teams': teams_html,
        'how-to-evolve': evo_html,
        'secret-rooms': sec_html,
        'luck-guide': luck_html,
        'about': about_html,
        'contact': contact_html,
    }
    for slug, html_str in pages_out.items():
        dst = ROOT / 'poke-isaac' / (slug + '/index.html' if slug else 'index.html')
        dst.parent.mkdir(parents=True, exist_ok=True)
        applied = apply_page(html_str, manifest, slug)
        write_html(dst, clean_html(applied), encoding='utf-8')

    # 404.html (apply nav + footer from manifest directly so it matches all section pages)
    err404_applied = apply_page(err404_html, manifest, '')
    write_html(ROOT / 'poke-isaac/404.html', clean_html(err404_applied), encoding='utf-8')

    # Root homepage entry check (preserve existing entry if already present)
    root_idx = ROOT / 'index.html'
    root_text = root_idx.read_text(encoding='utf-8')
    if 'id="pokeisaac-game-entry"' not in root_text and '<div class="route-grid">' in root_text:
        root_text = root_text.replace(
            '<div class="route-grid">',
            '<div class="route-grid"><a class="route-card" id="pokeisaac-game-entry" href="/poke-isaac/">'
            '<h3>PokéIsaac</h3><p>Free Pokémon × Binding of Isaac browser roguelike: play the original in a click-loaded window, take the first-run path and check same-name games.</p>'
            '<span class="route-link">Play &amp; start guide →</span></a>',
            1,
        )
        write_html(root_idx, root_text, encoding='utf-8')

    # Sync structure, sitemap, content-dates, game-seo, integrations, pages_list, privacy
    subprocess.run(
        [sys.executable, str(ROOT / 'scripts/register_page.py'), str(ROOT), 'poke-isaac', '--sync-dates'],
        check=True,
    )
    sync_shared_registries(faq_map, manifest)
    print(f'Built PokéIsaac hub + 6 guides + About/Contact/404 (as_of={codes_state["as_of_date"]}).')


def self_test():
    """Verify dual-clock UTC codes logic, 3-state zero-contradiction rendering, and manifest mutation (00 §0.2 #5/#8)."""
    data = load_data()
    base_codes = load_codes_data()
    manifest = json.loads((ROOT / 'data/poke-isaac-pages.json').read_text(encoding='utf-8'))
    manifest['by'] = {p['slug']: p for p in manifest['pages']}

    # 1. Dual-clock timezone equivalence, same-day timestamp added, exact expiry, overdue review_by, historical expired_codes fidelity
    fixture = {
        'game': 'PokéIsaac',
        'version': 'v1.2.0',
        'updated': '2026-12-25',
        'live': True,
        'codes': [
            {'code': 'EARLY100', 'reward': '100 Tokens', 'tokens': 100, 'added': '2026-12-10', 'expires_at': '2026-12-20T15:00:00Z', 'review_by': '2026-12-19'},
            {'code': 'SAMEDAY_T', 'reward': '200 Tokens', 'tokens': 200, 'added': '2026-12-20T18:00:00+02:00', 'expires_at': None, 'review_by': '2026-12-22'},
            {'code': 'SAMEDAY_SP', 'reward': '150 Tokens', 'tokens': 150, 'added': '2026-12-20 17:00:00Z', 'expires_at': None, 'review_by': '2026-12-30'},
        ],
        'expired_codes': [
            {'code': 'OLDNOV', 'reward': '50 Tokens', 'added': '2026-11-01', 'expired_on': '2026-11-15'},
            {'code': 'FUTUREEXP', 'reward': '99 Tokens', 'added': '2026-12-24', 'expired_on': '2026-12-25'},
            {'code': 'FUTUREEXP_AT', 'reward': '77 Tokens', 'added': '2026-12-10', 'expires_at': '2026-12-22T00:00:00Z'},
        ],
    }
    # Timezone equivalence: 2026-12-20T15:00:00Z == 2026-12-20T17:00:00+02:00 (exact expiry <= as_of -> EARLY100 expired, SAMEDAY_T at 16:00Z not yet added!)
    s_utc = classify_codes(fixture, parse_utc_instant('2026-12-20T15:00:00Z'))
    s_tz = classify_codes(fixture, parse_utc_instant('2026-12-20T17:00:00+02:00'))
    _require(s_utc['active'] == s_tz['active'] and s_utc['expired'] == s_tz['expired'], 'Timezone equivalence failed')
    _require(len(s_utc['active']) == 0, f'Expected 0 active at 15:00Z, got {s_utc["active"]}')
    exp_ids = {c['code'] for c in s_utc['expired']}
    _require('EARLY100' in exp_ids and 'OLDNOV' in exp_ids and 'FUTUREEXP' not in exp_ids and 'FUTUREEXP_AT' not in exp_ids, f'Historical expired_codes fidelity failed: {exp_ids}')

    # At 2026-12-20T16:30:00Z: SAMEDAY_T (16:00Z) visible, SAMEDAY_SP (17:00Z) still hidden
    s_mid = classify_codes(fixture, parse_utc_instant('2026-12-20T16:30:00Z'))
    _require([c['code'] for c in s_mid['active']] == ['SAMEDAY_T'], f'Same-day timestamp added filter failed: {s_mid["active"]}')

    # Overdue review_by check on 2026-12-25
    s_ov = classify_codes(fixture, parse_utc_instant('2026-12-25T12:00:00Z'))
    _require(s_ov['overdue_any'] is True and len(s_ov['active']) == 2, 'Overdue review_by check failed')
    _require('FUTUREEXP_AT' in {c['code'] for c in s_ov['expired']}, 'Past expires_at archive entry should appear on 2026-12-25')

    # 2. Three-state full-page contradiction scan (live=False, live=True+0, live=True+>=1 across body/steps/creator/table/FAQ)
    # State A: live=False
    st_off = classify_codes({**base_codes, 'live': False}, parse_utc_instant('2026-12-25T12:00:00Z'))
    html_off, _ = render_codes(data, st_off)
    for bad in ('0 active public gift codes', '1 active code', 'entering a creator\'s code in <strong>Redeem Code</strong> awards you', 'Select <strong>Redeem Code</strong> from the drawer'):
        _require(bad not in html_off, f'live=False leaked active-state wording: {bad}')
    _require('not yet live' in html_off and 'neither can be submitted while the Redeem Code panel is closed' in html_off, 'live=False missing disabled status')

    # State B: live=True + 0 active codes
    st_zero = classify_codes({**base_codes, 'live': True, 'codes': []}, parse_utc_instant('2026-12-25T12:00:00Z'))
    html_zero, _ = render_codes(data, st_zero)
    _require('0 active public gift codes' in html_zero, 'live+0 missing zero banner')
    for bad in ('not yet live', 'currently disabled', 'neither can be submitted while the Redeem Code panel is closed'):
        _require(bad not in html_zero, f'live+0 leaked live=False wording: {bad}')

    # State C: live=True + >=1 active codes
    st_one = classify_codes(fixture, parse_utc_instant('2026-12-25T12:00:00Z'))
    html_one, _ = render_codes(data, st_one)
    _require('2 active codes' in html_one and 'SAMEDAY_T' in html_one, 'live+>=1 missing active codes')
    for bad in ('0 active public gift codes', 'not yet live', 'currently disabled', 'no universal public gift codes', 'neither can be submitted while the Redeem Code panel is closed'):
        _require(bad not in html_one, f'live+>=1 leaked zero/disabled wording: {bad}')

    # 3. Single-source mutation test (delete 1 type & 1 page -> propagates through render + apply_page + 404 footer)
    mut_data = copy.deepcopy(data)
    mut_data['types'] = mut_data['types'][:-1]
    teams_html, _ = render_best_teams(mut_data)
    _require('<td><strong>Fairy</strong></td>' not in teams_html, 'Removing Fairy from types did not propagate to best-teams table')

    mut_manifest = copy.deepcopy(manifest)
    mut_manifest['pages'] = [p for p in mut_manifest['pages'] if p['slug'] != 'luck-guide']
    mut_manifest['by'] = {p['slug']: p for p in mut_manifest['pages']}
    applied_404 = apply_page(render_404(data), mut_manifest, '')
    m_foot = re.search(r'<footer class="site-footer"[^>]*>(.*?)</footer>', applied_404, re.S)
    _require(m_foot and '/poke-isaac/luck-guide/' not in m_foot.group(1), '404 footer failed to reflect manifest mutation')

    print('SELF-TEST PASS: dual-clock UTC, same-day timestamp, historical replay, 3-state zero-contradiction & manifest mutation all verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Build PokéIsaac section')
    parser.add_argument('--as-of', default=None, help='Override UTC date/timestamp for code filtering')
    parser.add_argument('--as-of-updated', action='store_true', help='Freeze code filtering to data updated date (CI)')
    parser.add_argument('--self-test', action='store_true', help='Run in-memory self-tests without writing files')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        build(as_of=args.as_of, as_of_updated=args.as_of_updated)
