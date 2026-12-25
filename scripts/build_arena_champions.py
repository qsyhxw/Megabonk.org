NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""Build all Arena of Champions section pages from data/arena-of-champions-data.json."""
import hashlib
from html import escape
import json
from pathlib import Path
import struct

from play_recommendations import recommendations, stylesheet
from register_page import apply_page, load
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
GAME_ID = 'arena-of-champions'
GAME = 'https://arenaofchampions.live/'
ASSETS = '/assets/arena-of-champions'


def asset_ver(rel_path: str) -> str:
    """Return 8-hex LF-normalized SHA-256 hash for a local text asset (00 §0.2)."""
    p = ROOT / rel_path.lstrip('/')
    if not p.is_file():
        raise FileNotFoundError(f'Missing required asset: {p}')
    raw = p.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def webp_size(rel_path: str) -> tuple[int, int]:
    """Read real pixel (width, height) from a WebP file using Python stdlib only."""
    p = ROOT / rel_path.lstrip('/')
    data = p.read_bytes()
    if len(data) < 30 or data[:4] != b'RIFF' or data[8:12] != b'WEBP':
        raise ValueError(f'Invalid WebP file: {p}')
    chunk = data[12:16]
    if chunk == b'VP8X':
        w = 1 + int.from_bytes(data[24:27], 'little')
        h = 1 + int.from_bytes(data[27:30], 'little')
        return w, h
    if chunk == b'VP8 ':
        w, h = struct.unpack('<HH', data[26:30])
        return w & 0x3FFF, h & 0x3FFF
    if chunk == b'VP8L':
        b0, b1, b2, b3 = data[21], data[22], data[23], data[24]
        bits = b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    raise ValueError(f'Unsupported WebP chunk {chunk!r}: {p}')


def load_data() -> dict:
    raw = json.loads((ROOT / 'data' / 'arena-of-champions-data.json').read_text(encoding='utf-8'))
    classes = raw['classes']
    derived = {
        'classes': len(classes),
        'specs': sum(len(cl['specs']) for cl in classes),
        'three_spec_classes': sum(1 for cl in classes if len(cl['specs']) == 3),
        'two_spec_classes': sum(1 for cl in classes if len(cl['specs']) == 2),
        'healer_classes': sum(1 for cl in classes if 'Healer' in cl['roles']),
        'utilities': len(raw['utilities']),
        'live_arenas': len(raw['arenas']),
        'action_bar_slots': raw['counts']['action_bar_slots'],
        'utility_slots': raw['counts']['utility_slots'],
        'talent_rows': raw['counts']['talent_rows'],
        'talents_per_row': raw['counts']['talents_per_row'],
    }
    if derived != raw['counts']:
        raise ValueError(f'Count mismatch in arena-of-champions-data.json: {derived} != {raw["counts"]}')
    raw['counts'] = derived
    return raw


def faq_section(items: list[tuple[str, str]]) -> str:
    cards = ''.join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq"><h2>Frequently asked questions</h2><div class="faq-list">{cards}</div></section>'


def shell_head(title: str, desc: str, canonical: str, og_title: str, og_desc: str,
               og_image: str, extra_css: list[str] | None = None,
               extra_scripts: list[str] | None = None, og_type: str = 'article') -> str:
    guide_v = asset_ver('/assets/guide-article-layout.css')
    theme_v = asset_ver(f'{ASSETS}/theme.css')
    links = [
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={guide_v}">',
        f'<link rel="stylesheet" href="{ASSETS}/theme.css?v={theme_v}">',
    ]
    for css in (extra_css or []):
        links.append(f'<link rel="stylesheet" href="{css}?v={asset_ver(css)}">')
    scripts = ''
    for js in (extra_scripts or []):
        scripts += f'\n<script defer src="{js}?v={asset_ver(js)}"></script>'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="/favicon.ico">
{chr(10).join(links)}
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{escape(og_title)}">
<meta property="og:description" content="{escape(og_desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image}">
{NITRO_ADS}{scripts}
</head>'''


def site_header(base_url: str) -> str:
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap">
    <a class="brand" href="{base_url}"><span class="brand-mark" aria-hidden="true">A</span> Arena of Champions</a>
    <nav class="desktop-nav" aria-label="Main navigation"></nav>
    <details class="mobile-nav">
      <summary>Menu</summary>
      <nav class="mobile-links" aria-label="Mobile navigation"></nav>
    </details>
  </div>
</header>'''


def site_footer(manifest: dict, include_more_games: bool = False) -> str:
    trust_links = ''.join(
        f'<a href="{link["href"]}">{escape(link["label"])}</a>'
        for link in manifest['trust_links']
    )
    extra = '<a href="#more-games">More games</a>' if include_more_games else f'<a href="{manifest["base"]}#more-games">More games</a>'
    return f'''<footer class="footer">
  <div class="wrap footer-grid">
    <div><strong>Arena of Champions</strong><p>Independent game guide by Megabonk.org.</p></div>
    <nav aria-label="Site information">{trust_links}{extra}</nav>
  </div>
</footer>'''


def figure_html(rel_img: str, alt: str, eager: bool = False) -> str:
    w, h = webp_size(rel_img)
    loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        f'<figure class="game-image">'
        f'<a href="{rel_img}" aria-label="Open full-size screenshot: {escape(alt)}">'
        f'<img src="{rel_img}" width="{w}" height="{h}" {loading} alt="{escape(alt)}">'
        f'</a></figure>'
    )


def build_home(manifest: dict, data: dict):
    url = manifest['base']
    canonical = manifest['site'] + url
    title = escape(manifest['pages'][0]['title'])
    c = data['counts']
    task_cards = ''.join(
        f'<a href="{escape(task["href"])}"><strong>{escape(task["label"].format(**c))} '
        f'<span aria-hidden="true">{"→" if task["href"].startswith("/") else "↘"}</span></strong>'
        f'<span>{escape(task["summary"].format(**c))}</span></a>'
        for task in manifest['tasks']
    )
    home_faq = [
        (
            'Is Arena of Champions safe to download, and is it on Steam or mobile?',
            'Arena of Champions is not on Steam, Google Play or the App Store. Play directly in a desktop browser or use only the Download for Windows button on the arenaofchampions.live sign-in screen. Chrome and Windows SmartScreen may warn on first download because the standalone client is not yet code-signed; avoid third-party EXE or APK mirrors.',
        ),
        (
            'How do I save guest progress and move to the Windows client?',
            'In town, click Save Progress in the bottom-right corner and create an account with an email, name and password. Then open the Windows app and sign in with that account. On the same device, signing out of a guest does not erase it, and Play as Guest brings it back.',
        ),
        (
            'Can I add more action bars, and how many classes are in the game?',
            f'The HUD uses {c["action_bar_slots"]} fixed main action bar slots plus {c["utility_slots"]} utility slots (default T and V since v0.25; holding G opens the match ping wheel), so you cannot add extra stacked bars. Press N to open Spells & Talents and drag spec or talent spells onto your bar. Through patch v{data["roster_version"]}, the roster includes {c["classes"]} playable classes and {c["specs"]} specializations.',
        ),
        (
            'Why is Arena of Champions not loading or lagging in my browser?',
            'Wait for any Cloudflare browser check to clear and give the first-time WebAssembly download a moment to finish. If you see a "Failed to start:" error, enable browser hardware acceleration and update GPU drivers. If matches feel laggy in the browser or show "The server is full", retry shortly or switch to the official Windows client.',
        ),
        (
            'Where can I find the Arena of Champions Discord and leaderboard?',
            'Once inside the town lobby, look for the in-town Discord NPC (Khan Thunderhoof) or the Join our Discord button for patch notes and matchmaking chat. The class-filtered leaderboard is inside the game client, and guest profiles appear on it after you use Save Progress.',
        ),
        (
            'Arena PvP or a survival run?',
            'Choose Arena of Champions for online PvP with manual abilities. Choose Azeroth Survivors for automatic spells and enemy waves. The two games use separate characters, builds and saves.',
        ),
    ]
    # Preserve exact protected TDK/H1/canonical (00 §5A)
    head = shell_head(
        title='Play Arena of Champions Online | Megabonk.org',
        desc='Open the original Arena of Champions browser game and find guest sign-in, Windows download, save progress and connection help.',
        canonical=canonical,
        og_title='Play Arena of Champions Online',
        og_desc='A WoW-style arena PvP game, hosted by its original project.',
        og_image=f'{manifest["site"]}{ASSETS}/town-1052.webp',
        extra_css=[f'{ASSETS}/hub.css'],
        og_type='website',
    )
    body = f'''{head}
<body class="arena-of-champions-theme arena-of-champions-hub guide-layout" data-format="play" data-v320="1">
{site_header(url)}
<main id="main">
  <header class="arena-hero" id="guide">
    <figure class="arena-backdrop"><img src="{ASSETS}/town-640.webp" srcset="{ASSETS}/town-640.webp 640w, {ASSETS}/town-1052.webp 1052w" sizes="100vw" width="1052" height="473" fetchpriority="high" alt="Heroes gather around torchlight in the original Arena of Champions town lobby"><figcaption>Town lobby, captured 1 Nov 2026</figcaption></figure>
    <div class="wrap arena-hero-in">
      <div class="arena-intro" id="play">
        <p class="arena-platform">Desktop browser <span aria-hidden="true">·</span> PvP <span aria-hidden="true">·</span> Guest play</p>
        <h1>{title}</h1>
        <p class="arena-lead">Pick a hero and queue for WoW-style arena fights. Start with a desktop browser and a keyboard and mouse.</p>
        <ul class="bracket-chips" aria-label="Match sizes"><li>1v1</li><li>2v2</li><li>3v3</li></ul>
        <div class="arena-cta">
          <a class="primary" href="{GAME}" target="_blank" rel="noopener noreferrer">Open original game <span aria-hidden="true">↗</span></a>
          <p class="arena-destination">arenaofchampions.live opens in a new tab.</p>
        </div>
      </div>
    </div>
  </header>
<div class="wrap">
  <nav class="task-grid" data-hub-entries aria-label="Arena of Champions guides">{task_cards}</nav>

  <article class="arena-notes prose" aria-label="Arena of Champions starting guide">
    <section id="start">
      <h2>From guest sign-in to the arena</h2>
      <ol class="start-steps">
        <li><strong>Enter as a guest.</strong> Wait for the sign-in screen on the original site, then choose <b>Play as Guest</b>. Your heroes, talents, settings and ratings stay tied to that session from your first match.</li>
        <li><strong>Set up controls and utility slots.</strong> Pick a hero, press <kbd>N</kbd> for <b>Spells &amp; Talents</b>, and open <b>Key Bindings</b> to verify targeting keys: defaults use <kbd>F1</kbd> for yourself, <kbd>F2</kbd>/<kbd>F3</kbd> for teammates, and <kbd>Shift</kbd>+<kbd>F1</kbd>–<kbd>F3</kbd> for arena enemies. The HUD holds {c["action_bar_slots"]} main bar slots plus {c["utility_slots"]} utility slots (default <kbd>T</kbd> and <kbd>V</kbd> since v0.25; holding <kbd>G</kbd> opens the in-match ping wheel)—use <b>Lock action bar</b> to avoid accidental drags (<kbd>Shift</kbd>-drag still moves spells). Click the gold arrow above the utility slots to swap between <b>Gladiator's Medallion</b>, <b>Bandage</b>, <b>Infuse</b>, <b>Hustle</b> and <b>Healing Tonic</b>.</li>
        <li><strong>Practice, duel or queue.</strong> Warm up against <b>Practice</b> bots, challenge players in town to a <b>Duel</b>, or enter the stands to <b>Watch</b> matches (<kbd>Tab</kbd> follows fighters). When ready, queue for <b>1v1</b>, <b>2v2</b>, <b>3v3</b> (rated or unrated), or rated <b>Solo Shuffle</b> (v{data["roster_version"]}+). Read the full <a href="/arena-of-champions/beginners-guide/">controls, action bar and {c["live_arenas"]}-arena beginner guide</a> for map line-of-sight and dampening rules.</li>
      </ol>

      <h3>All {c["classes"]} classes, {c["specs"]} specs and starter builds</h3>
      <p>Through patch v{data["roster_version"]}, the roster spans <strong>{c["classes"]} classes and {c["specs"]} specializations</strong>: <strong>Warrior</strong>, <strong>Mage</strong>, <strong>Priest</strong>, <strong>Rogue</strong>, <strong>Hunter</strong>, <strong>Paladin</strong>, <strong>Warlock</strong>, <strong>Druid</strong>, <strong>Shaman</strong>, and <strong>Death Knight</strong> (added in v0.34). Compare every role, resource and base health value in our <a href="/arena-of-champions/classes/">Arena of Champions classes and specs database</a>, or copy utility pairings, {c["talent_rows"]}-row talent picks and 2v2/3v3 team archetypes in the <a href="/arena-of-champions/builds/">builds, talents and utilities guide</a>.</p>
    </section>

    <section id="desktop">
      <h2>Windows download, safety and guest progress</h2>
      <p>You can play immediately in a desktop browser without installing anything, or switch to the standalone Windows app on the exact same server. There is no official Steam page, no macOS/Linux installer, and no official Android APK or iOS app.</p>
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Platform</th><th>How to play</th><th>Best for</th></tr>
          </thead>
          <tbody>
            <tr><td>Desktop browser (Win / Mac / Linux)</td><td>Open <strong>arenaofchampions.live</strong> in a WebGL/WebGPU-capable browser and click <strong>Play as Guest</strong>.</td><td>Instant sessions on Windows, macOS or Linux without installing files.</td></tr>
            <tr><td>Windows client (.exe)</td><td>Click <strong>Download for Windows</strong> on the original sign-in screen (auto-updates after install).</td><td>Lower latency and smoother frame pacing if the browser build feels laggy.</td></tr>
            <tr><td>Steam / Mobile</td><td>Not officially listed on Steam, Google Play or the App Store.</td><td>Avoid third-party APK or mirror EXE re-uploads; use a desktop keyboard and mouse.</td></tr>
          </tbody>
        </table>
      </div>
      <p><strong>Chrome and Windows SmartScreen notice:</strong> Because the standalone executable is not yet code-signed, Chrome may flag the download as uncommon and Windows may show a <em>"Windows protected your PC"</em> prompt on first launch. Only run a file downloaded directly from the <strong>Download for Windows</strong> button on <code>arenaofchampions.live</code> (never from mirror sites), then use <strong>More info</strong> if you choose to proceed.</p>
      <p><strong>Keeping guest progress and appearing on leaderboards:</strong> Signing out of a guest session on the same device does not erase it—clicking <strong>Play as Guest</strong> restores it. To move your progress to the Windows app, play on another device, or appear on the in-game leaderboard, click <strong>Save Progress</strong> in the bottom-right corner in town, register an email, name and password, and sign in with that account in the Windows client. Keep your browser data until you confirm the account loads your heroes.</p>
      <figure class="game-image" data-game-image="aoc-login">
        <a href="{ASSETS}/login-1280.webp" aria-label="Open full-size Arena of Champions sign-in screenshot">
          <img src="{ASSETS}/login-800.webp" srcset="{ASSETS}/login-800.webp 800w, {ASSETS}/login-1280.webp 1280w" sizes="(max-width:800px) calc(100vw - 56px), 700px" width="1400" height="900" loading="lazy" alt="The original Arena of Champions sign-in menu offers guest access and a Windows download">
        </a>
      </figure>
    </section>

    <section id="help">
      <h2>Connection, loading and lag fixes</h2>
      <p>Start at the <a href="#play">original game link</a> in an up-to-date desktop browser, then match your symptom below:</p>
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Symptom</th><th>Likely cause</th><th>What to do</th></tr>
          </thead>
          <tbody>
            <tr><td>Security verification screen</td><td>Cloudflare browser check before the game loads.</td><td>Wait for the verification step to finish instead of rapidly refreshing; disable aggressive script blockers on the game domain.</td></tr>
            <tr><td>Stuck on "Loading..."</td><td>First visit downloads the WebAssembly build (~11 MB transfer, ~50 MB unpacked).</td><td>Keep the tab active on a stable connection for a minute, or test in a clean Chrome/Edge window without extensions.</td></tr>
            <tr><td>"Failed to start:" or blank canvas</td><td>Browser WebGL/WebGPU or hardware acceleration issue.</td><td>Enable hardware acceleration in browser settings, update GPU drivers, and copy the full error suffix if asking for help in Discord.</td></tr>
            <tr><td>"The server is full" or server error</td><td>Peak player traffic, patch deploy, or brief server restart.</td><td>Wait a few minutes and reconnect; check the in-town Discord server (Khan Thunderhoof) for live maintenance or region notices.</td></tr>
            <tr><td>High ping, EU latency or choppy play</td><td>Browser WebAssembly/render overhead or regional routing.</td><td>Toggle FPS and latency in interface settings; switch to the official Windows client for smoother frame pacing. There is no public web player-count API—check the top-left online and queue counter inside town.</td></tr>
          </tbody>
        </table>
      </div>
      <p class="arena-check">Updated 25 December 2026: arenaofchampions.live currently displays a Cloudflare browser security verification screen before the sign-in menu. In-game screenshots on this section capture the original client interface from 1 November 2026.</p>
    </section>

    <section id="choose">
      <h2>Other games named Arena of Champions</h2>
      <p>Several unrelated games and modes share the same name. Use the table below to make sure you are in the right place:</p>
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Title</th><th>Genre &amp; platform</th><th>How it differs</th></tr>
          </thead>
          <tbody>
            <tr><td>Arena of Champions (this page)</td><td>Browser &amp; Windows PvP arena</td><td>Manual WoW-style abilities, 1v1/2v2/3v3 queues and town duels at arenaofchampions.live.</td></tr>
            <tr><td><a href="/azeroth-survivors/">Azeroth Survivors</a></td><td>Browser auto-attack survivors</td><td>PvE enemy waves and automatic spells with completely separate characters, builds and saves.</td></tr>
            <tr><td>Genshin Impact / Last Epoch / Immortals Fenyx Rising</td><td>In-game event or wave mode</td><td>Built-in modes inside those games (such as Genshin TCG), not a standalone browser arena.</td></tr>
            <tr><td>Arena Champions (Android / Roblox)</td><td>Mobile fighting / Roblox</td><td>Separate mobile and Roblox projects by different developers; not a mobile port of arenaofchampions.live.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {faq_section(home_faq)}
  </article>

  {recommendations(GAME_ID, limit=4)}
</div>
</main>
{site_footer(manifest, include_more_games=True)}
</body>
</html>
'''
    target = ROOT / GAME_ID / 'index.html'
    write_html(target, stylesheet(apply_page(body, manifest, '')), encoding='utf-8', newline='\n')


def build_classes(manifest: dict, data: dict):
    slug = 'classes'
    url = manifest['base'] + slug + '/'
    canonical = manifest['site'] + url
    c = data['counts']
    classes = data['classes']

    rows_html = []
    cards_html = []
    for idx, cls in enumerate(classes):
        roles_str = ', '.join(cls['roles'])
        specs_names = ', '.join(
            f"{sp['name']} (v{sp['added']}+)" if sp['added'] != '0.1' else sp['name']
            for sp in cls['specs']
        )
        hp_val = cls['health_v023']
        hp_disp = f'{hp_val:,}' if hp_val is not None else 'v0.34+ (check in game)'
        hp_sort = hp_val if hp_val is not None else 0
        if cls['icon']:
            icon_tag = f'<img src="{cls["icon"]}" width="40" height="40" alt="">'
        else:
            icon_tag = '<span class="dk-badge" aria-hidden="true">DK</span>'
        search_extra = ' '.join(cls['base_spells'] + [sp['name'] for sp in cls['specs']])
        rows_html.append(
            f'<tr data-slug="{cls["slug"]}" data-order="{idx}" data-name="{escape(cls["name"])}" '
            f'data-roles="{escape(roles_str)}" data-resource="{escape(cls["resource"])}" '
            f'data-hp="{hp_sort}" data-specs="{len(cls["specs"])}" data-search="{escape(search_extra)}">'
            f'<td><div class="class-cell">{icon_tag}<a href="#class-{cls["slug"]}">{escape(cls["name"])}</a></div></td>'
            f'<td>{escape(roles_str)}</td>'
            f'<td>{escape(cls["resource"])}</td>'
            f'<td>{escape(hp_disp)}</td>'
            f'<td>{escape(specs_names)}</td>'
            f'<td>{escape(cls["difficulty"])}</td>'
            f'</tr>'
        )

        spec_pills = ''.join(f'<span class="pill">{escape(sp["name"])} · {escape(sp["role"])}</span>' for sp in cls['specs'])
        spells_line = (
            f'<p><strong>Core base spells (v{data["snapshot_version"]} snapshot):</strong> {escape(", ".join(cls["base_spells"]))}.</p>'
            if cls['base_spells'] else
            '<p><strong>Patch note:</strong> Added in v0.34 with Unholy, Frost and Blood specs; open <b>Spells &amp; Talents (N)</b> in game to inspect current tooltip numbers.</p>'
        )
        cards_html.append(
            f'<article class="class-card" id="class-{cls["slug"]}">'
            f'<div class="card-head">{icon_tag}<div><h3>{escape(cls["name"])}</h3>'
            f'<p class="card-sub">{escape(roles_str)} · {escape(cls["resource"])} · Base HP: {escape(hp_disp)}</p></div></div>'
            f'<div class="pill-row">{spec_pills}</div>'
            f'<p>{escape(cls["summary"])}</p>'
            f'{spells_line}'
            f'<p><strong>Recommended starter setup:</strong> {escape(cls["starter_spec"])} with {escape(" + ".join(cls["starter_utilities"]))}.</p>'
            f'<a class="card-cta" href="/arena-of-champions/builds/#build-{cls["slug"]}">View {escape(cls["name"])} build &amp; talents →</a>'
            f'</article>'
        )

    cls_faq = [
        (
            'How many classes and specializations are in Arena of Champions?',
            f'Through patch v{data["roster_version"]}, Arena of Champions has {c["classes"]} playable classes and {c["specs"]} specializations. {c["three_spec_classes"]} classes (Mage, Rogue, Hunter, Warlock, Druid, Shaman and Death Knight) have three specs, while {c["two_spec_classes"]} classes (Warrior, Priest and Paladin) have two specs.',
        ),
        (
            'Which classes can play healer in 2v2 and 3v3?',
            f'{c["healer_classes"]} classes have a dedicated healing specialization: Discipline Priest, Holy Paladin, Restoration Druid, and Restoration Shaman. Priest does not have a Holy spec in Arena of Champions.',
        ),
        (
            'Which class is best for beginners in Arena of Champions?',
            'Arms Warrior (5,250 base HP) and Retribution Paladin (5,000 base HP) are the most forgiving starting melee picks thanks to high health pools and clear cooldowns. For ranged beginners, Fire Mage or Marksmanship Hunter offer direct burst and mobility, while Discipline Priest is the most straightforward healer to learn.',
        ),
        (
            'How do I check which class is strongest on the current patch?',
            'Because balance patches adjust specs frequently and there is no public web win-rate API, open the in-game Leaderboard and filter by class to see what top-rated players run in 1v1, 2v2, 3v3 and Solo Shuffle.',
        ),
    ]

    head = shell_head(
        title=f'Arena of Champions Classes & Specs (All {c["classes"]}) | Megabonk.org',
        desc=f'Compare all {c["classes"]} Arena of Champions classes and {c["specs"]} specs by role, resource, base health and core spells, with an interactive filter and starter pick guide.',
        canonical=canonical,
        og_title=f'Arena of Champions Classes & Specs (All {c["classes"]})',
        og_desc=f'Filter all {c["classes"]} classes and {c["specs"]} specializations by role, resource, HP and starter picks.',
        og_image=f'{manifest["site"]}{ASSETS}/heroes-panel.webp',
        extra_scripts=[f'{ASSETS}/classes-filter.js'],
    )
    body = f'''{head}
<body class="arena-of-champions-theme guide-layout" data-format="database" data-v320="1">
{site_header(manifest["base"])}
<main id="main" class="wrap page-wrap">
  <header class="article-head">
    <h1>Arena of Champions Classes and Specializations</h1>
    <p class="meta-line">Megabonk.org · Updated {data["updated"]} · Roster v{data["roster_version"]} (base stats v{data["snapshot_version"]})</p>
    <p class="answer-lead">Arena of Champions features <strong>{c["classes"]} classes and {c["specs"]} specializations</strong>: {c["three_spec_classes"]} three-spec classes (Mage, Rogue, Hunter, Warlock, Druid, Shaman, Death Knight) and {c["two_spec_classes"]} two-spec classes (Warrior, Priest, Paladin), including {c["healer_classes"]} healers. Filter by role, resource or spell below, then jump to each class card.</p>
  </header>

  <form class="filter-bar" id="class-filter-form" aria-label="Filter Arena of Champions classes">
    <div class="filter-field">
      <label for="filter-search">Search class, spec or spell</label>
      <input id="filter-search" type="search" placeholder="e.g. Frost, Polymorph, Rogue">
    </div>
    <div class="filter-field">
      <label for="filter-role">Role</label>
      <select id="filter-role">
        <option value="all">All roles ({c["classes"]})</option>
        <option value="healer">Healer ({c["healer_classes"]})</option>
        <option value="melee dps">Melee DPS</option>
        <option value="ranged dps">Ranged DPS</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="filter-resource">Resource</label>
      <select id="filter-resource">
        <option value="all">All resources</option>
        <option value="mana">Mana</option>
        <option value="rage">Rage</option>
        <option value="energy">Energy</option>
        <option value="focus">Focus</option>
        <option value="runes">Runes</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="filter-sort">Sort by</label>
      <select id="filter-sort" data-sort="classes">
        <option value="default">Client roster order</option>
        <option value="hp-desc">Base HP (high to low)</option>
        <option value="specs-desc">Most specs first</option>
        <option value="name-asc">Class name (A–Z)</option>
      </select>
    </div>
    <div class="filter-actions">
      <button type="button" class="filter-reset" id="filter-reset">Reset</button>
    </div>
  </form>
  <p class="filter-status" id="filter-status" aria-live="polite">Showing {c["classes"]} of {c["classes"]} classes</p>

  <div class="arena-table-wrap">
    <table class="arena-table wide-table" id="classes-table">
      <thead>
        <tr>
          <th>Class</th>
          <th>Roles</th>
          <th>Resource</th>
          <th>Base HP (v{data["snapshot_version"]})</th>
          <th>Specializations ({c["specs"]} total)</th>
          <th>Learning Curve</th>
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
        <tr id="classes-empty-row" class="empty-row" hidden><td colspan="6">No classes match your current filter. Click Reset to view all {c["classes"]} classes.</td></tr>
      </tbody>
    </table>
  </div>

  <nav class="toc-strip" aria-label="On this page">
    <a href="#roster-ui">In-game Heroes panel</a>
    <a href="#class-profiles">All {c["classes"]} class profiles</a>
    <a href="#pick-guide">Best starter pick by goal</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="guide-content">
    <section id="roster-ui">
      <h2>In-game Heroes panel and spec switching</h2>
      <p>Click any hero in the right-hand <strong>Heroes</strong> sidebar in town to swap classes instantly without recreating your guest session. Since patch v0.24, <strong>each specialization tracks its own rating per bracket</strong> (starting at 1,500—for example, Arms and Fury Warrior hold separate 2v2 ratings), and pressing <kbd>N</kbd> opens <strong>Spells &amp; Talents</strong> to switch specs or pick one talent across all {c["talent_rows"]} rows. The screenshot below captures the v0.23 client interface on 1 November 2026 (9 core classes and the earlier class-level rating view before Death Knight and per-spec ratings arrived).</p>
      {figure_html(f'{ASSETS}/heroes-panel.webp', 'Arena of Champions v0.23 Heroes sidebar captured 1 Nov 2026 listing 9 core classes beside the Arms Warrior stats, 1500 starting rating and Spells & Talents button', eager=True)}
    </section>

    <section id="class-profiles">
      <h2>All {c["classes"]} class profiles and core spell kits</h2>
      <p>Each specialization builds on a shared class toolkit of interrupts, crowd control and defensives, then adds spec spells and {c["talent_rows"]} talent rows ({c["talents_per_row"]} choices per row). Base HP and spell lists below reflect the v{data["snapshot_version"]} client data; Combat Rogue (v0.25), Arcane Mage (v0.28), Survival Hunter (v0.32) and Death Knight (v0.34) reflect the v{data["roster_version"]} roster.</p>
      <div class="class-grid">
        {''.join(cards_html)}
      </div>
    </section>

    <section id="pick-guide">
      <h2>Which class to pick first by goal</h2>
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Player goal</th><th>Best picks</th><th>Why it works</th></tr>
          </thead>
          <tbody>
            <tr><td>Easiest first 1v1 &amp; 2v2 melee</td><td>Arms Warrior, Retribution Paladin</td><td>Highest base health pools (5,250 and 5,000 HP), clear burst buttons and direct stun-interrupt loops.</td></tr>
            <tr><td>Ranged burst &amp; kiting</td><td>Fire Mage, Marksmanship Hunter</td><td>Strong instant pressure (Fire Blast / Aimed Shot) with Blink or Disengage escapes around pillars.</td></tr>
            <tr><td>High skill-ceiling control</td><td>Subtlety Rogue, Feral Druid</td><td>Stealth openers, stun-locks and Cyclone/Blind resets reward pillar awareness and Bandage windows.</td></tr>
            <tr><td>First healer for 2v2 / 3v3</td><td>Discipline Priest, Holy Paladin</td><td>Proactive shields (Power Word: Shield) or emergency saves (Divine Shield) cover early positioning errors.</td></tr>
            <tr><td>Multi-target rot &amp; disruption</td><td>Affliction Warlock, Elemental Shaman</td><td>Unstable Affliction punish windows or 6-second Wind Shear interrupts dismantle enemy casters.</td></tr>
          </tbody>
        </table>
      </div>
      <p>Ready to set up your {c["utility_slots"]} utility slots and {c["talent_rows"]} talent rows? Continue to the <a href="/arena-of-champions/builds/">Arena of Champions builds and utilities guide</a>, or review <a href="/arena-of-champions/beginners-guide/">controls, keybinds and the {c["live_arenas"]} arena maps</a> before queuing rated matches.</p>
    </section>

    {faq_section(cls_faq)}
  </article>

  <a class="back-top" href="#main">Back to top ↑</a>
</main>
{site_footer(manifest)}
</body>
</html>
'''
    target = ROOT / GAME_ID / slug / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, apply_page(body, manifest, slug), encoding='utf-8', newline='\n')


def build_builds(manifest: dict, data: dict):
    slug = 'builds'
    url = manifest['base'] + slug + '/'
    canonical = manifest['site'] + url
    c = data['counts']
    classes = data['classes']

    featured_slugs = ['warrior', 'mage', 'rogue', 'priest', 'paladin', 'druid']
    featured = [cl for cl in classes if cl['slug'] in featured_slugs]
    loadout_cards = []
    for cl in featured:
        icon_tag = f'<img src="{cl["icon"]}" width="40" height="40" loading="lazy" alt="">'
        utils_str = ' + '.join(cl['starter_utilities'])
        spec_name = cl['starter_spec']
        picks = [t['pick'] for t in cl['starter_talents'].get(spec_name, [])]
        tal_summary = ' → '.join(picks) if picks else 'Verify current patch row tooltips in game (N)'
        loadout_cards.append(
            f'<article class="loadout-card">'
            f'<div class="card-head">{icon_tag}<div><h3>{escape(spec_name)} {escape(cl["name"])}</h3>'
            f'<p class="card-sub">Utilities: {escape(utils_str)}</p></div></div>'
            f'<p><strong>5-row starter talents:</strong> {escape(tal_summary)}.</p>'
            f'<p>{escape(cl["gameplan"])}</p>'
            f'<a class="card-cta" href="#build-{cl["slug"]}">Full {escape(cl["name"])} row alternatives ↓</a>'
            f'</article>'
        )

    util_rows = ''.join(
        f'<tr><td>{escape(u["name"])}</td><td>{escape(u["cooldown"])}</td>'
        f'<td>{escape(u["gcd"])}</td><td>{escape(u["effect"])}</td>'
        f'<td>{escape(u["restrictions"])}</td><td>{escape(u["best_for"])}</td></tr>'
        for u in data['utilities']
    )

    class_build_cards = []
    for cl in classes:
        if cl['icon']:
            icon_tag = f'<img src="{cl["icon"]}" width="40" height="40" loading="lazy" alt="">'
        else:
            icon_tag = '<span class="dk-badge" aria-hidden="true">DK</span>'
        spec_name = cl['starter_spec']
        tal_rows = cl['starter_talents'].get(spec_name, [])
        if tal_rows:
            tal_html = '<ul class="talent-rows">' + ''.join(
                f'<li><strong>Row {t["row"]}: {escape(t["pick"])}</strong> — Alt: {escape(t["alt"])}</li>'
                for t in tal_rows
            ) + '</ul>'
        else:
            tal_html = (
                f'<p><strong>Talents (v{data["roster_version"]}+):</strong> Open <b>Spells &amp; Talents (N)</b> in game to select 1 talent per row across {c["talent_rows"]} rows for Unholy, Frost or Blood, and cross-check the in-game leaderboard class filter.</p>'
            )
        class_build_cards.append(
            f'<article class="class-card" id="build-{cl["slug"]}">'
            f'<div class="card-head">{icon_tag}<div><h3>{escape(cl["name"])} ({escape(spec_name)})</h3>'
            f'<p class="card-sub">Utilities: {escape(" + ".join(cl["starter_utilities"]))}</p></div></div>'
            f'{tal_html}'
            f'<p><strong>Utility swap:</strong> {escape(cl["starter_alt_utility"])}</p>'
            f'<p><strong>Common mistake:</strong> {escape(cl["mistake"])}</p>'
            f'<a class="card-cta" href="/arena-of-champions/classes/#class-{cl["slug"]}">See {escape(cl["name"])} stats &amp; base spells →</a>'
            f'</article>'
        )

    comp_rows = ''.join(
        f'<tr><td>{escape(cp["bracket"])} · {escape(cp["archetype"])}</td>'
        f'<td>{escape(cp["examples"])}</td><td>{escape(cp["win_condition"])}</td></tr>'
        for cp in data['comps']
    )

    builds_faq = [
        (
            'How do utility slots work in Arena of Champions?',
            f'Every hero gets {c["utility_slots"]} utility slots beside the main bar (bound to T and V by default since v0.25; holding G opens the match ping wheel). You start with Gladiator\'s Medallion and Bandage; click the gold arrow above either slot in town or before the arena gates open to swap between Medallion, Bandage, Infuse, Hustle and Healing Tonic.',
        ),
        (
            'Should I ever drop Gladiator\'s Medallion?',
            'Keep Gladiator\'s Medallion in Slot 1 for almost every bracket and matchup. Its 120-second off-GCD break clears Stun, Incapacitate and Fear effects—dropping it leaves you vulnerable to dying in a single Rogue, Mage or Paladin crowd-control chain.',
        ),
        (
            'When should I pick Bandage vs Healing Tonic vs Infuse?',
            'Take Bandage (2,200 HP over 8 sec) if your class can reliably peel or crowd-control behind a pillar (Rogue, Mage, Hunter). Take Healing Tonic (900 instant HP in combat) for fast 1v1 or double-DPS matches where channels get interrupted. Take Infuse (3,000 Mana out of combat) on healers and mana-heavy casters in longer 2v2/3v3 games.',
        ),
        (
            'Are these talent builds valid on the latest patch?',
            f'Talent row names and utility numbers come from the v{data["snapshot_version"]} client configuration and match the {c["talent_rows"]}-row, {c["talents_per_row"]}-choice structure used through v{data["roster_version"]}. Always verify balance tweaks in the in-game Spells & Talents (N) panel and the client leaderboard class filter.',
        ),
    ]

    head = shell_head(
        title='Arena of Champions Builds & Utilities Guide | Megabonk.org',
        desc=f'Copy starter builds, {c["utility_slots"]}-slot utility setups, {c["talent_rows"]}-row talent picks and 2v2 or 3v3 team comps for all {c["classes"]} Arena of Champions classes with exact client numbers.',
        canonical=canonical,
        og_title='Arena of Champions Builds, Talents & Utilities Guide',
        og_desc=f'Exact 5-utility stats, starter talent builds across all {c["classes"]} classes and 2v2/3v3 arena team archetypes.',
        og_image=f'{manifest["site"]}{ASSETS}/action-bar-utilities.webp',
    )
    body = f'''{head}
<body class="arena-of-champions-theme guide-layout" data-format="other" data-v320="1">
{site_header(manifest["base"])}
<main id="main" class="wrap page-wrap">
  <header class="article-head">
    <h1>Arena of Champions Builds, Talents and Utilities</h1>
    <p class="meta-line">Megabonk.org · Updated {data["updated"]} · Client stats v{data["snapshot_version"]} · Roster v{data["roster_version"]}</p>
    <p class="answer-lead">Every Arena of Champions build combines <strong>{c["talent_rows"]} talent rows</strong> ({c["talents_per_row"]} choices per row) with <strong>{c["utility_slots"]} utility slots</strong> beside your {c["action_bar_slots"]}-slot bar. Start with the 6 ready-to-copy loadouts below, then tune your utility pairing and team comp for 1v1, 2v2 or 3v3.</p>
  </header>

  <nav class="toc-strip" aria-label="On this page">
    <a href="#starter-loadouts">Starter loadouts</a>
    <a href="#utilities">{c["utilities"]} arena utilities &amp; stats</a>
    <a href="#class-builds">All {c["classes"]} class starter builds</a>
    <a href="#comps">2v2 &amp; 3v3 team comps</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="guide-content">
    <section id="starter-loadouts">
      <h2>Featured starter loadouts</h2>
      <div class="loadout" aria-label="Featured starter builds">
        {''.join(loadout_cards)}
      </div>
    </section>

    <section id="utilities">
      <h2>The {c["utilities"]} arena utilities and best pairings</h2>
      <p>Click the small gold arrow above your two utility slots beside the action bar in town—or during the 40-second preparation room before arena gates open—to customize both slots per spec. Since patch v0.25, the second utility slot defaults to <kbd>V</kbd> (under Key Bindings → Beside the Bar) while holding <kbd>G</kbd> opens the match ping wheel. The HUD screenshot below was captured on 1 November 2026 in v0.23, when Slot 2 still displayed its original <kbd>G</kbd> keybind.</p>
      {figure_html(f'{ASSETS}/action-bar-utilities.webp', 'Arena of Champions v0.23 action bar captured 1 Nov 2026 showing 8 main slots, Gladiator\'s Medallion on T, Bandage on legacy G bind (moved to V in v0.25) and gold swap arrows', eager=True)}
      <div class="arena-table-wrap">
        <table class="arena-table wide-table">
          <thead>
            <tr><th>Utility</th><th>Cooldown</th><th>Cast / GCD</th><th>Exact effect (v{data["snapshot_version"]})</th><th>Rules &amp; restrictions</th><th>Best for</th></tr>
          </thead>
          <tbody>
            {util_rows}
          </tbody>
        </table>
      </div>
      <h3>Default utility pairings to run first</h3>
      <ul>
        <li><strong>All-round default (Melee / Control DPS):</strong> <b>Gladiator's Medallion + Bandage</b>. Break a kill-window stun, then channel Bandage behind a pillar during Blind, Polymorph or Freezing Trap.</li>
        <li><strong>Healers &amp; long 2v2/3v3 matches:</strong> <b>Gladiator's Medallion + Infuse</b>. Drop combat behind a Nagrand pillar to recover 3,000 Mana once per match before 2-minute Dampening decides the round.</li>
        <li><strong>Anti-kiting melee (Ret Paladin / Warrior / Death Knight):</strong> <b>Gladiator's Medallion + Hustle</b>. The 90-second +45% speed burst bridges the gap after a Mage Blinks or a Hunter Disengages.</li>
        <li><strong>Fast 1v1 duels &amp; Double DPS:</strong> <b>Gladiator's Medallion + Healing Tonic</b>. Instant 900 HP off the global cooldown saves you mid-trade without needing an 8-second channel window.</li>
      </ul>
    </section>

    <section id="class-builds">
      <h2>Starter builds and {c["talent_rows"]}-row talent picks by class</h2>
      <p>Use these starter talent rows to get an effective bar running immediately in Practice, Duels, 1v1 and 2v2. Each row lists a primary pick plus a matchup-specific alternative. Need full base spell lists or HP comparisons first? Check the <a href="/arena-of-champions/classes/">{c["classes"]}-class database</a>.</p>
      <div class="class-grid">
        {''.join(class_build_cards)}
      </div>
    </section>

    <section id="comps">
      <h2>2v2 and 3v3 team comp archetypes</h2>
      <p>Rated matchmaking tries to place healers on opposite teams when possible (premade parties are exempt), Polymorph/Fear/Cyclone/Sap each hold only one target at a time, and <strong>Dampening starts at 2 minutes</strong>—cutting healing and shields by 5% initially and adding 1% every 10 seconds (6% per minute, with a 20-minute draw cap). Build your 2v2 or 3v3 composition around one of these proven roles:</p>
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Bracket &amp; archetype</th><th>Core class examples</th><th>Win condition</th></tr>
          </thead>
          <tbody>
            {comp_rows}
          </tbody>
        </table>
      </div>
      <p>Before queuing rated 2v2, 3v3 or Solo Shuffle, make sure your targeting keys (<kbd>F1</kbd>–<kbd>F3</kbd> and <kbd>Shift</kbd>+<kbd>F1</kbd>–<kbd>F3</kbd>) and pillar positioning are dialed in using our <a href="/arena-of-champions/beginners-guide/">controls, action bar and {c["live_arenas"]}-arena guide</a>, or launch directly from the <a href="/arena-of-champions/">Arena of Champions play page</a>.</p>
    </section>

    {faq_section(builds_faq)}
  </article>

  <a class="back-top" href="#main">Back to top ↑</a>
</main>
{site_footer(manifest)}
</body>
</html>
'''
    target = ROOT / GAME_ID / slug / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, apply_page(body, manifest, slug), encoding='utf-8', newline='\n')


def build_beginners_guide(manifest: dict, data: dict):
    slug = 'beginners-guide'
    url = manifest['base'] + slug + '/'
    canonical = manifest['site'] + url
    c = data['counts']

    kb_rows = ''.join(
        f'<tr><td><kbd>{escape(k["key"])}</kbd></td><td>{escape(k["action"])}</td><td>{escape(k["tip"])}</td></tr>'
        for k in data['keybinds']
    )
    arena_rows = ''.join(
        f'<tr><td>{escape(a["name"])} ({escape(a["added"])})</td><td>{escape(a["layout"])}</td><td>{escape(a["tactics"])}</td></tr>'
        for a in data['arenas']
    )

    bg_faq = [
        (
            'Can I add more action bars in Arena of Champions?',
            f'No. The HUD is fixed at {c["action_bar_slots"]} main action bar slots (1–8) plus {c["utility_slots"]} utility slots (default T and V since v0.25; holding G opens the match ping wheel). Press N to open Spells & Talents and drag your spec or talent abilities onto the {c["action_bar_slots"]} slots to replace skills you do not need.',
        ),
        (
            'How many arena maps are in live rotation, and can I choose one?',
            f'There are {c["live_arenas"]} live arena maps: Nagrand Ring, Ruins of Lordaeron, Blade\'s Edge, Dalaran Sewers and Ashamane\'s Fall. Matches pick a map at random; Proving Grounds is a separate test map outside normal queues.',
        ),
        (
            'When does Dampening start in arena matches?',
            'Dampening starts at the 2-minute mark under the match clock at 5% and adds 1% every 10 seconds (6% per minute), reducing healing and shields up to the 20-minute draw limit.',
        ),
        (
            'How do I duel friends or watch live matches in town?',
            'Right-click a player frame in town to add a friend or challenge them to an unrated Duel. To spectate live matches, enter the stands and walk with your movement keys—press Tab or click a fighter frame to lock your camera onto them.',
        ),
    ]

    head = shell_head(
        title='Arena of Champions Beginner Guide & Arenas | Megabonk.org',
        desc=f'Learn how to play Arena of Champions in 30 minutes: keybinds, the {c["action_bar_slots"]}-slot action bar limit, {c["live_arenas"]} arena maps, dampening, duels, Solo Shuffle and rating rules.',
        canonical=canonical,
        og_title='How to Play Arena of Champions: Controls, Action Bars & Arenas',
        og_desc=f'First-30-minute setup, keybinds, 8-slot bar rules, all {c["live_arenas"]} live arena maps and rated queue mechanics.',
        og_image=f'{manifest["site"]}{ASSETS}/town-lobby-npcs.webp',
    )
    body = f'''{head}
<body class="arena-of-champions-theme guide-layout" data-format="beginner" data-v320="1">
{site_header(manifest["base"])}
<main id="main" class="wrap page-wrap">
  <header class="article-head">
    <h1>How to Play Arena of Champions: Controls, Action Bars and Arenas</h1>
    <p class="meta-line">Megabonk.org · Updated {data["updated"]} · Mechanics v{data["snapshot_version"]}–v{data["roster_version"]}</p>
    <p class="answer-lead">Start with these 6 steps in your first 30 minutes so your targeting keys, {c["action_bar_slots"]}-slot bar, {c["utility_slots"]} utility slots and pillar movement are set before you enter rated matches.</p>
  </header>

  <ol class="start-steps" aria-label="First 30 minutes checklist">
    <li><strong>Launch as a guest in a desktop browser.</strong> Open the original game from our <a href="/arena-of-champions/">Arena of Champions play page</a> and click <b>Play as Guest</b>—your heroes, talents and settings save immediately on that device.</li>
    <li><strong>Pick a forgiving starting class.</strong> Select <b>Arms Warrior</b> or <b>Retribution Paladin</b> (melee), <b>Fire Mage</b> (ranged), or <b>Discipline Priest</b> (healer) from the right-hand Heroes panel, or compare all {c["classes"]} classes in the <a href="/arena-of-champions/classes/">classes database</a>.</li>
    <li><strong>Configure targeting keys and lock your bar.</strong> Open <b>Key Bindings</b> to verify <kbd>F1</kbd> (self), <kbd>F2</kbd>/<kbd>F3</kbd> (teammates) and <kbd>Shift</kbd>+<kbd>F1</kbd>–<kbd>F3</kbd> (arena enemies), bind mouse wheel modifiers if desired, and turn on <b>Lock action bar</b>.</li>
    <li><strong>Open Spells &amp; Talents (<kbd>N</kbd>) and pick {c["utility_slots"]} utilities.</strong> Choose 1 talent on each of the {c["talent_rows"]} rows, drag unlocked active spells onto your {c["action_bar_slots"]} main slots, and click the gold arrows above <kbd>T</kbd> and <kbd>V</kbd> (default since v0.25) to set your <a href="/arena-of-champions/builds/#utilities">{c["utility_slots"]} arena utilities</a>.</li>
    <li><strong>Warm up against Practice bots and town Duels.</strong> Fight Practice bots to test interrupts and pillar line-of-sight without losing rating, or challenge players around the town fires to unrated Duels.</li>
    <li><strong>Save your guest account before queuing rated or installing Windows.</strong> Click <b>Save Progress</b> in the bottom-right corner in town to register an email and password—this unlocks the in-game leaderboard and syncs progress to the Windows desktop client.</li>
  </ol>

  <p class="meta-line">Town lobby screenshot captured 1 November 2026 in client v0.23, showing the online/queue counter, Friends panel, Discord NPC and Windows App NPC:</p>
  {figure_html(f'{ASSETS}/town-lobby-npcs.webp', 'Arena of Champions v0.23 town lobby captured 1 Nov 2026 showing the top-left online and queue counter, Friends panel, Khan Thunderhoof Discord NPC and Town Messenger Windows App NPC', eager=True)}

  <nav class="toc-strip" aria-label="On this page">
    <a href="#keybinds">Keybinds &amp; {c["action_bar_slots"]}-slot bar</a>
    <a href="#arenas">All {c["live_arenas"]} arena maps</a>
    <a href="#modes">Modes, dampening &amp; rating</a>
    <a href="#mistakes">Common mistakes</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="guide-content">
    <section id="keybinds">
      <h2>Default keybinds and the {c["action_bar_slots"]}-slot action bar</h2>
      <p>Arena of Champions intentionally keeps its HUD compact: every character has <strong>{c["action_bar_slots"]} main action bar slots (<kbd>1</kbd>–<kbd>8</kbd>) plus {c["utility_slots"]} dedicated utility slots (default <kbd>T</kbd> and <kbd>V</kbd> since v0.25; holding <kbd>G</kbd> opens the match ping wheel)</strong>. You cannot add extra stacked action bars. When a specialization or talent row grants a new active ability, press <kbd>N</kbd> and drag it onto one of the {c["action_bar_slots"]} slots (hold <kbd>Shift</kbd> while dragging if <b>Lock action bar</b> is enabled). The HUD screenshot below was captured on 1 November 2026 in v0.23, when Slot 2 still showed its pre-v0.25 <kbd>G</kbd> keybind.</p>
      {figure_html(f'{ASSETS}/hud-action-bar.webp', 'Arena of Champions v0.23 HUD captured 1 Nov 2026 showing the 5250 health player unit frame above the fixed 8-slot action bar and legacy T/G utility binds')}
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Default key</th><th>Function</th><th>Practical setup tip</th></tr>
          </thead>
          <tbody>
            {kb_rows}
          </tbody>
        </table>
      </div>
      <p><strong>Interface toggles worth enabling early:</strong> In <b>Interface</b> settings, turn on <b>Cooldown numbers</b>, <b>Enemy plates</b>, <b>Offscreen arrows</b> (points toward enemies behind your camera), and <b>Show FPS / Show latency</b> so you can tell right away if browser ping justifies switching to the Windows app.</p>
    </section>

    <section id="arenas">
      <h2>All {c["live_arenas"]} live arena maps and line-of-sight tips</h2>
      <p>Every match selects randomly from <strong>{c["live_arenas"]} live arenas</strong> (Proving Grounds exists in client files as a test map only). Since patch v0.12, <strong>area-of-effect spells also respect pillars</strong>—meaning stepping behind stone cover blocks both targeted bolts and nearby AOE damage.</p>
      <div class="arena-table-wrap">
        <table class="arena-table stack-table">
          <thead>
            <tr><th>Arena map</th><th>Layout &amp; landmarks</th><th>Line-of-sight &amp; positioning tip</th></tr>
          </thead>
          <tbody>
            {arena_rows}
          </tbody>
        </table>
      </div>
    </section>

    <section id="modes">
      <h2>Match modes, dampening and rating rules</h2>
      <p>Talk to town NPCs or use the lobby UI to jump between practice, casual duels, spectating and rated ladders:</p>
      <ul>
        <li><strong>Practice &amp; Duels:</strong> Practice bots never tire and let you test keybinds and <a href="/arena-of-champions/builds/">starter builds</a> risk-free. Right-click players in town for 1v1 Duels or to add Friends.</li>
        <li><strong>Spectator Stands (Watch):</strong> Enter the stands around live arenas, move along the rim with movement keys, and press <kbd>Tab</kbd> or click a fighter frame to follow their perspective.</li>
        <li><strong>1v1, 2v2, 3v3 &amp; Solo Shuffle:</strong> Queue unrated or rated—since v0.24, <strong>each specialization keeps its own rating per bracket</strong> (starting at <strong>1,500 rating</strong>; preparation lasts 40 seconds before gates open). Rated matchmaking prioritizes opponents near your rating for up to 20 seconds and tries to separate healers onto opposite teams when possible (premade parties are exempt). Client builds from v{data["roster_version"]}+ also list a rated <b>Solo Shuffle</b> queue.</li>
        <li><strong>Dampening &amp; Crowd Control rules:</strong> <b>Dampening</b> begins at <b>2 minutes</b> under the match timer at <b>5%</b> and adds <b>1% every 10 seconds</b> (6% per minute), cutting healing and shields up to the 20-minute draw cap. Polymorph, Fear, Cyclone and Sap each hold only one target at a time—recasting on a second target breaks the first.</li>
      </ul>
      <p>The panel below captures the v0.23 client interface on 1 November 2026 (9 core classes and the earlier class-level 1,500 rating layout before v0.24 split ratings by specialization and v0.34 added Death Knight).</p>
      {figure_html(f'{ASSETS}/heroes-panel.webp', 'Arena of Champions v0.23 Heroes sidebar captured 1 Nov 2026 with legacy 1500 rating display across 1v1, 2v2 and 3v3 brackets and the Spells & Talents button')}
    </section>

    <section id="mistakes">
      <h2>Common beginner mistakes to avoid</h2>
      <ul>
        <li><strong>Clicking moving enemies instead of using arena target keys:</strong> Binding <kbd>Shift</kbd>+<kbd>F1</kbd>–<kbd>F3</kbd> (or mouse wheel modifiers) makes landing interrupts like Pummel, Kick, Counterspell and Wind Shear dramatically faster.</li>
        <li><strong>Leaving default Bandage equipped on healers:</strong> Click the gold arrow over <kbd>V</kbd> (Slot 2 since v0.25) to swap Bandage for <b>Infuse</b> on healers (3,000 Mana once per match) or <b>Healing Tonic</b> in fast 1v1 duels.</li>
        <li><strong>Fighting in the middle of the arena:</strong> Even melee classes should pull fights near a pillar on Nagrand Ring or the central tomb on Ruins of Lordaeron so you can step out of sight during enemy burst cooldowns.</li>
        <li><strong>Ignoring the 2-minute Dampening clock:</strong> Once Dampening starts climbing, switch from passive trading to forcing enemy defensive cooldowns before heals shrink too far to recover.</li>
        <li><strong>Switching to the Windows client before clicking Save Progress:</strong> Register your guest session in town first so your heroes and ratings carry over and appear on the leaderboard.</li>
      </ul>
    </section>

    {faq_section(bg_faq)}
  </article>

  <a class="back-top" href="#main">Back to top ↑</a>
</main>
{site_footer(manifest)}
</body>
</html>
'''
    target = ROOT / GAME_ID / slug / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_html(target, apply_page(body, manifest, slug), encoding='utf-8', newline='\n')


def build():
    manifest = load(ROOT, GAME_ID)
    data = load_data()
    build_home(manifest, data)
    build_classes(manifest, data)
    build_builds(manifest, data)
    build_beginners_guide(manifest, data)


if __name__ == '__main__':
    build()
