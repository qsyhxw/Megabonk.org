"""PokéVersus hub & v3.6 guide builder (SOP v3.24-v3.107, stdlib only).

Generates:
  - /pokeversus/ (playable hub, protected TDK/H1/canonical per 00 §5A)
  - /pokeversus/starters/
  - /pokeversus/tier-list/
  - /pokeversus/pokemon/
  - /pokeversus/held-items/
  - /pokeversus/modes/
  - /pokeversus/mobile-and-platforms/
  - /pokeversus/es/ (Spanish playable hub, reciprocal hreflang with /pokeversus/)
  - /pokeversus/about/ & /pokeversus/contact/ (trust pages, 0 ads)
"""
import copy
import hashlib
import re
import subprocess
import sys
from html import escape
from pathlib import Path

from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from site_analytics import write_html
from pokeversus_hub import hero, cards, cheat, updates, faq, manifest, v36_data, build_trust
from pokeversus_guides import (
    build_starters,
    build_tier_list,
    build_pokemon_db,
    build_held_items,
    build_modes,
    build_mobile_platforms,
    build_es_page,
)
from pokeversus_builds import (
    build_mewtwo,
    build_rayquaza,
    build_darkrai,
    build_team_builder,
)

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/pokeversus/'
GAME = 'https://pokeversus.com/'
A = '/assets/pokeversus/'
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def asset_v(rel_path):
    """LF-normalized 8-hex SHA-256 cache token (00 §0.2 rule 9)."""
    fp = ROOT / rel_path.lstrip('/')
    if not fp.is_file():
        raise FileNotFoundError(f'Missing static asset: {fp}')
    raw = fp.read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()[:8]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def shell(route, title, desc, body, error=False, trust=False, lang='en', fmt='other', has_play=False, has_tools=False, og_img=None):
    """Unified PokéVersus section shell; nav, crumbs, related & footer synced by register_page.py."""
    home = route == ROUTE
    css_guide = f'/assets/guide-article-layout.css?v={asset_v("/assets/guide-article-layout.css")}'
    css_theme = f'{A}theme.css?v={asset_v(A + "theme.css")}'
    css_parts = [
        '<link rel="preload" href="/assets/fonts/jersey10-400-latin.woff2" as="font" type="font/woff2" crossorigin>',
        f'<link rel="stylesheet" href="{css_guide}">',
        f'<link rel="stylesheet" href="{css_theme}">',
    ]
    if home:
        css_parts.append(f'<link rel="stylesheet" href="{A}hub.css?v={asset_v(A + "hub.css")}">')
    if home or has_play:
        css_parts.append(f'<link rel="stylesheet" href="{A}play.css?v={asset_v(A + "play.css")}">')
    css = ''.join(css_parts)

    og_image_url = og_img or 'https://megabonk.org/assets/pokeversus/starters-1280.webp'
    og = '' if (error or trust) else (
        f'<meta property="og:type" content="website">'
        f'<meta property="og:title" content="{title}">'
        f'<meta property="og:description" content="{desc}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="{og_image_url}">'
    )
    cls = 'guide-layout pv-theme ' + ('pv-hub' if home else 'pv-guide') + (' pv-trust' if trust else '')
    extra = '<meta name="robots" content="noindex,follow">' if error else ('' if trust else AD)
    scripts = ''
    if home or has_play:
        scripts += f'<script defer src="{A}play.js"></script>'
    if has_tools:
        scripts += f'<script defer src="{A}tools.js?v={asset_v(A + "tools.js")}"></script>'
    fmt_attr = '' if (error or trust) else f' data-v320="1" data-format="{fmt}"'

    mark_url = f'{A}mark.svg?v={asset_v(A + "mark.svg")}'
    page = (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{title}</title>'
        f'<meta name="description" content="{desc}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">{og}{css}{extra}{scripts}</head>'
        f'<body class="{cls}"{fmt_attr}><a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{ROUTE}" aria-label="PokéVersus guide home"><img class="brand-mark" src="{mark_url}" alt="" width="36" height="36"><span>PokéVersus<small>Play &amp; guide</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation"></nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main">{body}</main>'
        f'<footer class="footer"></footer></body></html>'
    )
    return stylesheet(page) if home else page


def home_page(d=None):
    m = manifest()
    d = d or v36_data()
    ver = d['_meta']['client_version']
    c = d['counts']
    rk = d['ranked']
    active_modes = [x for x in d['modes'] if x['active_in_v36']]
    rotated_modes = [x for x in d['modes'] if not x['active_in_v36']]

    mode_rows = ''.join(
        f'<tr><td><strong>{escape(x["name"])}</strong></td><td>Active</td><td>{escape(x["desc"])}</td></tr>'
        for x in active_modes
    ) + ''.join(
        f'<tr><td><strong>{escape(x["name"])}</strong></td><td>Rotated out (v{ver})</td><td>{escape(x["desc"])}</td></tr>'
        for x in rotated_modes
    )

    body = f'''{hero()}{cards(m)}
<section class="pv-guide-section" id="featured-builds">
  <h2>Featured v{ver} single-entity builds &amp; interactive planner</h2>
  <div class="pv-pick-grid">
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">S-Tier Fighter · Dual Mega</span>
      <h3><a href="/pokeversus/builds/mewtwo/">Mewtwo Build Guide</a></h3>
      <p>Psycho Cut vs Psychic Sphere, Psycho Boost + Mega X/Y burst math, Unnerve and Life Orb Ranked setups.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">Assassin + Jan 2 Raid Boss</span>
      <h3><a href="/pokeversus/builds/rayquaza/">Rayquaza &amp; Mega Raid</a></h3>
      <p>Exclusive Air Slash / Dragon Pulse builds plus the 2027-01-02 Mega-Rayquaza Raid 3-phase &amp; Lv 1–10 HP guide.</p>
    </div>
    <div class="pv-pick-card">
      <span class="pv-pick-kicker">v4.2 Reworked S-Tier Sniper</span>
      <h3><a href="/pokeversus/builds/darkrai/">Darkrai Nightmare Build</a></h3>
      <p>Master the 8-second 1v1 Nightmare Realm, 30% sleep-empowered Dream Eater healing and Air Balloon kiting.</p>
    </div>
  </div>
  <div class="pv-action-strip-light" aria-label="Quick planner shortcuts">
    <a class="pv-act-primary" href="/pokeversus/team-builder/?preset=mewtwo-ranked">Open Shareable Team Builder →</a>
    <a href="/pokeversus/team-builder/?preset=mega-rayquaza-raid">Mega-Rayquaza Raid Counter Squad</a>
    <a href="/pokeversus/team-builder/?preset=starter-trio">Day-1 Free Starter Trio</a>
    <a href="/pokeversus/tier-list/">Full v{ver} Tier List</a>
    <a href="/pokeversus/held-items/">All 16 Held Items (v5.0 Sash)</a>
  </div>
</section>
<section class="game-panel" id="game-panel" aria-label="PokéVersus game window" data-mode="normal"><div class="game-screen" id="play"><div class="game-cover" id="game-cover"><img src="/assets/pokeversus/v53-lobby-1280.webp" srcset="/assets/pokeversus/v53-lobby-800.webp 800w, /assets/pokeversus/v53-lobby-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 620px" width="1280" height="800" alt="" loading="lazy"><div class="cover-content"><h2>PokéVersus v{ver}</h2><p>3v3 &amp; 5v5 brawls, Ranked tiers, weekend Mega Raids, Toxic Fog Trios and Rotom's 5 forms — in your browser.</p><button class="play-button" id="game-launch" type="button">Play PokéVersus →</button><p class="cover-note">Click to load the original at pokeversus.com.<br>Guest play needs no account; progress stays in this browser unless you sign in.</p></div></div><iframe id="game-frame" title="PokéVersus original game hosted by pokeversus.com" data-src="{GAME}" allow="autoplay; fullscreen; gamepad" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" hidden></iframe></div><div class="game-meta"><div class="game-tools"><button id="game-expand" type="button" aria-pressed="false" disabled>Expand game</button><button id="game-minimize" type="button" aria-expanded="true" aria-controls="play" disabled>Hide game</button>{ext(GAME, 'pokeversus.com · open original')}</div><p id="game-status" role="status" aria-live="polite">Click Play to connect. Hiding keeps the session connected; it does not pause the game.</p><p>Keep this host and browser profile for guest progress, or sign in with Google/email for cloud sync. <a href="/privacy-policy#pokeversus">Game-window privacy</a> · <a href="/pokeversus/es/">Ver en Español</a>.</p><noscript><p>{ext(GAME, 'pokeversus.com · play the original in its own tab')}</p></noscript></div></section>
<div class="game-dock" id="game-dock" hidden><span>PokéVersus hidden</span><button id="game-restore" type="button">Return to game ↑</button></div>
{cheat()}{updates(m)}
<article class="play-notes" data-play-background>
<section id="start"><h2>From login to your first match (v{ver})</h2><p>PokéVersus v{ver} (updated {escape(d["_meta"]["client_patch_date"])}) expands the roster to <strong>{c["families"]} playable families</strong> ({c["species_dex"]} Pokédex entries, {c["forms_total"]} forms including Rotom's 5 appliance forms and Ultra Necrozma), <strong>{c["abilities"]} abilities</strong>, <strong>{c["held_items"]} held items</strong>, 5v5 modes, Claw Machine and Friend Trading. Follow these steps to start immediately:</p><ol><li>Click <strong>Play PokéVersus</strong> above and choose <strong>Sign in with Google</strong>, <strong>Sign in with email</strong> (cloud sync on any device), or <strong>Play as guest</strong> (saved in this browser only).</li><li>Pick a unique trainer name.</li><li>Choose your <strong>3 starter Pokémon</strong> — one Grass, one Fire and one Water from {c["starters"]} total starters. All three evolve mid-match. Use our <a href="/pokeversus/starters/">Best Starters guide</a> or <a href="/pokeversus/team-builder/?preset=starter-trio">Team Builder</a> to compare roles and Mega access.</li><li>In the lobby, open <strong>Pokémon</strong> to equip one of the 3 free <a href="/pokeversus/held-items/">Held Items</a> (Assault Vest, Leftovers or Expert Belt) and inspect your Ability, or open <strong>Gachas</strong> for your daily free Claw Machine pull.</li><li>Tap the mode card to pick between <strong>Random</strong>, <strong>Toxic Fog (Solo / Duo / Trios)</strong>, <strong>5v5 Voltorb Ball / Territory / Knockout</strong>, <strong>Ranked</strong> (unlocks at {rk["unlock_trophies"]} trophies) or weekend <strong>Mega Raids</strong>.</li></ol>
<h3 id="modes">All {c["modes_total"]} game modes in client v{ver}</h3><p>Client v{ver} keeps <strong>{c["modes_active"]} modes active</strong> and places {c["modes_rotated_out"]} modes in its rotation reserve (<code>OFF_MODES</code>). For Ranked LP tables, the {c["raid_bosses"]}-week Mega Raid calendar, Daily Capture ball odds and Friend Trading limits, read the full <a href="/pokeversus/modes/">Modes, Ranked &amp; Mega Raids guide</a>.</p><div class="table-wrap" tabindex="0" role="region" aria-label="PokéVersus v3.6 mode list"><table class="pv-identity"><thead><tr><th>Mode</th><th>v{ver} status</th><th>Rules &amp; objective</th></tr></thead><tbody>{mode_rows}</tbody></table></div><p>Controls support WASD + mouse on desktop, landscape touch controls on Android and iOS browsers, and gamepad mapping in Settings. See our <a href="/pokeversus/mobile-and-platforms/">Mobile, Android, PC &amp; PS4 guide</a> for full-screen PWA installation and safety checks.</p></section>
<section id="account"><h2>Saves, accounts, trading and codes</h2><p><strong>Guest progress stays strictly in one browser profile</strong>; clearing site data removes it. Signing in with <strong>Google or email</strong> syncs your roster, trophies, Ranked tier, Club, Friends and Friend Trades across devices. If the embedded frame stalls, {ext(GAME, 'open pokeversus.com in its own tab')}.</p><p><strong>No promo codes system:</strong> client v{ver} has no coupon or gift code input. The only codes inside PokéVersus are <strong>Friend Codes</strong> (for adding friends and voluntary cosmetic donor skins) and <strong>Party Room Codes</strong> for private lobbies. Direct Pokémon unlocks spend <strong>Pokémon Points</strong> (1,000 Common · 2,000 Starter/Rare · 3,000 Epic; Legendaries cannot be bought directly or traded with friends and come from Gachas, Poké Ball chests, Daily Capture or Challenge Tower).</p></section>
<section id="which-game"><h2>Official site vs similarly named games &amp; mirrors</h2><div class="table-wrap" tabindex="0" role="region" aria-label="Identify similarly named games and domains"><table class="pv-identity"><thead><tr><th>Name or domain you saw</th><th>What it actually is</th><th>Route</th></tr></thead><tbody>
<tr><td><strong>PokéVersus / Poke Versus</strong></td><td>This game: a free 3v3 Pokémon browser brawler by Fl3xix (Chacoon Studio) at pokeversus.com ({c["families"]} families, client v{ver}).</td><td><a href="#play">Play window above</a></td></tr>
<tr><td><strong>pokeversus btw / pokeversus github</strong></td><td>Search variants pointing to this same browser game. PokéVersus is hosted at pokeversus.com rather than as an open-source GitHub repo; official Discord is linked in the lobby menu.</td><td><a href="#play">Play window above</a> · <a href="/pokeversus/mobile-and-platforms/#safety">Safety guide</a></td></tr>
<tr><td><strong>pokeversus.space / third-party APKs</strong></td><td>Unofficial mirror domains and APK sites not linked by Fl3xix. Never enter your Google or email login on mirrors or install third-party APKs.</td><td><a href="/pokeversus/mobile-and-platforms/#safety">Platform &amp; safety guide</a></td></tr>
<tr><td><strong>PokéVersus arena / pokeversusarena</strong></td><td>Usually refers to this 3v3 brawler; Poké Arena 2D is a separate Pokémon browser game on this site with its own host and controls.</td><td><a href="#play">Play window above</a> · <a href="/pokearena-2d/">Poké Arena 2D</a></td></tr>
<tr><td><strong>Pokeverse / Pokémon Pokeverse</strong></td><td>A separate Pokémon MMORPG project at pokeverse.quest with downloadable clients — unrelated to PokéVersus.</td><td>{ext('https://pokeverse.quest/', 'pokeverse.quest')}</td></tr>
<tr><td><strong>“PokeVersus!” on PokéCommunity</strong></td><td>An unrelated forum voting game running since January 2024.</td><td><a href="#faq">Quick answers</a></td></tr>
<tr><td><strong>“Pokémon Brawl Stars” / PokéVersus PS4</strong></td><td>Discovery phrases: PokéVersus is the closest playable browser Pokémon brawler, and there is no official PS4 or console port (use a controller on PC browser instead).</td><td><a href="/pokeversus/mobile-and-platforms/#ps4-controller">PS4 &amp; controller guide</a></td></tr>
<tr><td><strong>Poké Arena 2D · PokéIsaac · PokeBonk · PokéSurvivor</strong></td><td>Other free Pokémon browser games on Megabonk.org, each with its own host, roster and saves.</td><td><a href="/pokearena-2d/">Poké Arena 2D</a> · <a href="/poke-isaac/">PokéIsaac</a> · <a href="/pokebonk/play/">PokeBonk</a> · <a href="/poke-survivor/play/">PokéSurvivor</a></td></tr>
</tbody></table></div><p>Progress, accounts and rosters never transfer between different fan games.</p></section>
{faq(m)}
</article>
{recommendations('pokeversus')}'''

    # Protected TDK/H1/canonical per 00 §5A — do not alter existing title or meta description.
    return shell(
        ROUTE,
        'PokéVersus: Play Online &amp; First-Match Guide | Megabonk',
        'Play PokéVersus in an original-host window, pick one starter of each type, check guest and account saves, and tell apart similarly named Pokémon games.',
        body,
        fmt='play',
        has_play=True,
    )


def build(sync_dates=False):
    d = v36_data()
    # 1. Homepage (protected TDK)
    hp = ROOT / 'pokeversus/index.html'
    hp.parent.mkdir(exist_ok=True)
    write_html(hp, decorate(ROUTE, home_page(d)), encoding='utf-8')

    # 2. Eleven v5.3 guide, build & interactive tool pages
    specs = [
        ('starters', build_starters, 'beginner', 'en', False, True, 'https://megabonk.org/assets/pokeversus/v36-starters-1280.webp'),
        ('tier-list', build_tier_list, 'other', 'en', False, True, 'https://megabonk.org/assets/pokeversus/v53-mewtwo-info-1280.webp'),
        ('pokemon', build_pokemon_db, 'database', 'en', False, True, 'https://megabonk.org/assets/pokeversus/v53-rotom-forms-1280.webp'),
        ('held-items', build_held_items, 'database', 'en', False, True, 'https://megabonk.org/assets/pokeversus/v36-detail-1280.webp'),
        ('modes', build_modes, 'other', 'en', False, False, 'https://megabonk.org/assets/pokeversus/v53-modes-1280.webp'),
        ('mobile-and-platforms', build_mobile_platforms, 'platform', 'en', False, False, 'https://megabonk.org/assets/pokeversus/v36-mobile-land-800.webp'),
        ('es', build_es_page, 'play', 'es', True, False, 'https://megabonk.org/assets/pokeversus/v36-login-es-1280.webp'),
        ('team-builder', build_team_builder, 'other', 'en', False, True, 'https://megabonk.org/assets/pokeversus/v53-mewtwo-info-1280.webp'),
        ('builds/mewtwo', build_mewtwo, 'build', 'en', False, False, 'https://megabonk.org/assets/pokeversus/v53-mewtwo-info-1280.webp'),
        ('builds/rayquaza', build_rayquaza, 'build', 'en', False, False, 'https://megabonk.org/assets/pokeversus/v53-rayquaza-info-1280.webp'),
        ('builds/darkrai', build_darkrai, 'build', 'en', False, False, 'https://megabonk.org/assets/pokeversus/v53-darkrai-info-1280.webp'),
    ]
    for slug, fn, fmt, lang, has_play, has_tools, og_img in specs:
        title, desc, body, _ = fn(d)
        out_fp = ROOT / 'pokeversus' / slug / 'index.html'
        out_fp.parent.mkdir(parents=True, exist_ok=True)
        html_out = shell(
            f'{ROUTE}{slug}/',
            escape(title),
            escape(desc),
            body,
            lang=lang,
            fmt=fmt,
            has_play=has_play,
            has_tools=has_tools,
            og_img=og_img,
        )
        write_html(out_fp, html_out, encoding='utf-8')

    # 3. Trust pages (0 ads)
    build_trust(shell, write_html)

    # 4. Sync nav, breadcrumbs, related links & footer from manifest
    reg_cmd = [sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'pokeversus']
    if sync_dates:
        reg_cmd.append('--sync-dates')
    subprocess.run(reg_cmd, check=True, stdout=subprocess.DEVNULL)

    # 5. Apply FAQPage JSON-LD & reciprocal hreflang via game_seo.py
    from game_seo import edit as seo_edit
    for fp in sorted((ROOT / 'pokeversus').rglob('index.html')):
        t0 = fp.read_text(encoding='utf-8')
        n0 = seo_edit(fp, t0)
        if n0 != t0:
            fp.write_text(n0, encoding='utf-8', newline='\n')

    # 6. Keep privacy-policy #pokeversus anchor current (strictly scoped to #pokeversus only)
    priv = ROOT / 'privacy-policy.html'
    if priv.is_file():
        raw_b = priv.read_bytes()
        nl = '\r\n' if b'\r\n' in raw_b else '\n'
        ptxt = raw_b.decode('utf-8')
        old_ad = "Ordinary page integrations inherit this site's existing AdSense and site-wide Umami services described above."
        new_ad = "Ordinary page integrations inherit this site's existing NitroPay Site 2373 and site-wide analytics services described above; the local filter and Team Builder scripts themselves make zero extra network requests and write nothing to cookies or localStorage (presets are encoded in the URL query string only)."
        sec_re = re.compile(r'(<h2 id="pokeversus">.*?)(?=<h2\b|<section\b|</main|$)', re.S)
        m_sec = sec_re.search(ptxt)
        if m_sec:
            sec_old = m_sec.group(1)
            sec_new = sec_old.replace(old_ad, new_ad, 1).replace(
                '<h2 id="pokeversus">PokéVersus game window</h2><p>Updated 5 November 2026.',
                '<h2 id="pokeversus">PokéVersus game window</h2><p>Updated 1 January 2027.',
                1,
            ).replace(
                '<h2 id="pokeversus">PokéVersus game window</h2><p>Updated 25 December 2026.',
                '<h2 id="pokeversus">PokéVersus game window</h2><p>Updated 1 January 2027.',
                1,
            ).replace(
                'local filter tools on PokéVersus database pages make zero network requests and store nothing.',
                'the local filter and Team Builder scripts themselves make zero extra network requests and write nothing to cookies or localStorage (presets are encoded in the URL query string only).',
                1,
            ).replace(
                'local filter tools and URL-shareable Team Builder on PokéVersus pages make zero network requests and store nothing in cookies or localStorage.',
                'the local filter and Team Builder scripts themselves make zero extra network requests and write nothing to cookies or localStorage (presets are encoded in the URL query string only).',
                1,
            )
            if sec_new != sec_old:
                ptxt_new = ptxt[:m_sec.start(1)] + sec_new + ptxt[m_sec.end(1):]
                priv.write_bytes(ptxt_new.replace('\r\n', '\n').replace('\n', nl).encode('utf-8'))

    print(f'Built PokéVersus v{d["_meta"]["client_version"]} hub + {len(specs)} guides + 2 trust pages.')


def self_test():
    """In-memory mutation assertions verifying derived counts & totals (00 §0.2 rule 5)."""
    d0 = v36_data()
    t0, _, b0, _ = build_pokemon_db(d0)
    if f'All {len(d0["families"])} Families' not in t0:
        raise RuntimeError('Pokemon DB title did not derive family count')

    # Mutate: remove 1 family in memory and confirm title + table + counter all decrease by 1
    d1 = copy.deepcopy(d0)
    d1['families'].pop()
    d1['counts']['families'] = len(d1['families'])
    t1, _, b1, _ = build_pokemon_db(d1)
    want_n = len(d0['families']) - 1
    if f'All {want_n} Families' not in t1 or f'Showing {want_n} of {want_n} families' not in b1:
        raise RuntimeError('Pokemon DB mutation assertion failed: derived count did not update')

    # Mutate: remove 1 held item and confirm count updates
    d2 = copy.deepcopy(d0)
    d2['held_items'].pop()
    t2, _, b2, _ = build_held_items(d2)
    if f'All {len(d0["held_items"]) - 1} Items' not in t2:
        raise RuntimeError('Held items mutation assertion failed')

    # Verify v5.3 single-entity builds & Team Builder derived facts
    for fn, marker in [
        (build_mewtwo, 'Psycho Cut'),
        (build_rayquaza, '192,850 HP'),
        (build_darkrai, 'Nightmare Realm'),
        (build_team_builder, 'mewtwo-ranked'),
    ]:
        _, _, b_out, _ = fn(d0)
        if marker not in b_out:
            raise RuntimeError(f'Missing expected derived marker {marker!r} in {fn.__name__}')

    # Check home page has zero malformed closing fragments or banned phrases
    h0 = home_page(d0)
    for bad in ('</a>)</span>', 'Sources &amp; verification', 'source-based', 'We have not tested', '#sources'):
        if bad in h0:
            raise RuntimeError(f'Forbidden remnant found in home_page: {bad}')

    print('SELF-TEST PASS: derived counts, mutation assertions, v5.3 single-entity builds & clean home HTML verified.')


if __name__ == '__main__':
    if '--self-test' in sys.argv:
        self_test()
    else:
        build(sync_dates='--sync-dates' in sys.argv)
