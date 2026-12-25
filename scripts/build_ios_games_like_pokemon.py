"""Build the iOS Games Like Pokémon GAME_HUB, 4 App Store databases, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Live US App Store catalog snapshot (23 Dec 2026): data/ios-games-like-pokemon-data.json
- Page manifest: data/ios-games-like-pokemon-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
Zero third-party dependencies (Python stdlib + local repo scripts only).
"""
from html import escape
from pathlib import Path
import copy
import hashlib
import json
import re
import struct
import subprocess
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from site_analytics import write_html
import game_seo

ROOT = Path(__file__).resolve().parents[1]
GAME = "ios-games-like-pokemon"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
CHANGE_DATE = "2026-12-23"


def read_with_eol(path: Path):
    raw = path.read_bytes()
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    return raw.decode("utf-8"), eol


def write_with_eol(path: Path, text: str, eol: bytes):
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n").encode("utf-8") if eol == b"\r\n" else norm.encode("utf-8")
    path.write_bytes(out)


def asset_hash(rel_path: str) -> str:
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path: str):
    """Read real pixel dimensions from local WebP/PNG using Python stdlib only."""
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required image: {rel_path}")
    b = fp.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
        return struct.unpack(">II", b[16:24])
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        chunk = b[12:16]
        if chunk == b"VP8X" and len(b) >= 30:
            w = 1 + int.from_bytes(b[24:27], "little")
            h = 1 + int.from_bytes(b[27:30], "little")
            return w, h
        if chunk == b"VP8 " and len(b) >= 30:
            w = struct.unpack("<H", b[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", b[28:30])[0] & 0x3FFF
            return w, h
        if chunk == b"VP8L" and len(b) >= 25:
            bits = struct.unpack("<I", b[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
            return w, h
    raise ValueError(f"Unsupported image format for {rel_path}")


def clean_html(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def safe_json_ld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def load_data():
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url: str, label: str) -> str:
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def fmt_votes(n: int) -> str:
    return f"{int(n):,}"


def fmt_mb(g) -> str:
    """Round directly from raw Apple fileSizeBytes to decimal MB to avoid double-rounding (B02)."""
    return f"{round(int(g['file_size_bytes']) / 1_000_000)} MB"


def fmt_rating(r: float, votes: int) -> str:
    return f"{r:.2f} / 5 ({fmt_votes(votes)})"


def offline_badge(mode: str) -> str:
    if mode == "full":
        return '<span class="badge badge-mint">Full Offline</span>'
    if mode == "story_only":
        return '<span class="badge badge-amber">Story Offline</span>'
    return '<span class="badge badge-coral">Online Only</span>'


def gacha_badge(level: str) -> str:
    if level == "none":
        return '<span class="badge badge-mint">Zero Gacha</span>'
    if level == "optional_iap":
        return '<span class="badge badge-blue">Optional IAP</span>'
    return '<span class="badge badge-coral">Gacha / Live</span>'


def icon_img(rel_path: str, cls: str = "game-icon", alt: str = "") -> str:
    w, h = image_dims(rel_path)
    return f'<img class="{cls}" src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="lazy" alt="{escape(alt, quote=True)}">'


def shot_figure(rel_path: str, alt: str, eager: bool = False) -> str:
    w, h = image_dims(rel_path)
    ld = "eager" if eager else "lazy"
    return f'<figure class="shot"><img src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def format_name_list(names) -> str:
    items = [str(x) for x in names if x]
    if not items:
        return "none currently listed"
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def faq_section(faqs):
    items = []
    for q, a in faqs:
        items.append(f'<details class="faq-item" open><summary>{escape(q)}</summary><p>{escape(a)}</p></details>')
    return '<section id="faq"><h2>Frequently Asked Questions</h2><div class="faq-list">' + "".join(items) + "</div></section>"


def compute_metrics(data):
    tamers = data["monster_tamers"]
    pogo = data["pokemon_go_likes"]
    emus = data["emulators"]
    official = data["official_pokemon_apps"]
    alerts = data["outdated_alerts"]
    offline_full = [g for g in tamers if g["offline_mode"] == "full"]
    no_gacha = [g for g in tamers if g["gacha_level"] == "none"]
    offline_no_gacha = [g for g in tamers if g["offline_mode"] == "full" and g["gacha_level"] == "none"]
    free_to_try = [g for g in tamers if g["pricing_tier"] == "free_to_try"]
    free_forever = [g for g in tamers if g["pricing_tier"] == "free_forever"]
    under_5 = [g for g in tamers if g["full_cost_usd"] <= 5.0]
    new_2526 = [g for g in tamers if g.get("is_new_2025_2026")]
    gps_live = [g for g in pogo if g["mode_type"] == "live_gps"]
    pedometer = [g for g in pogo if g["mode_type"] == "pedometer_step"]
    emu_3ds = [g for g in emus if g["supports_3ds"]]
    top_tamer = max(tamers, key=lambda x: (x["rating"], x["rating_count"])) if tamers else None
    return {
        "n_tamers": len(tamers),
        "n_pogo": len(pogo),
        "n_emus": len(emus),
        "n_official": len(official),
        "n_alerts": len(alerts),
        "n_total_catalog": len(tamers) + len(pogo) + len(emus),
        "n_offline_full": len(offline_full),
        "n_no_gacha": len(no_gacha),
        "n_offline_no_gacha": len(offline_no_gacha),
        "n_free_to_try": len(free_to_try),
        "n_free_forever": len(free_forever),
        "n_under_5": len(under_5),
        "n_new_2526": len(new_2526),
        "n_gps_live": len(gps_live),
        "n_pedometer": len(pedometer),
        "n_emu_3ds": len(emu_3ds),
        "offline_no_gacha_names": [g["name"] for g in offline_no_gacha],
        "pedometer_names": [g["name"] for g in pedometer],
        "emu_3ds_names": [g["name"] for g in emu_3ds],
        "new_2526_names": [g["name"] for g in new_2526],
        "top_tamer": top_tamer,
    }


def render_shell(*, title, description, canonical, body_class, data_format, og_image,
                 main_html, extra_css=None, extra_js=None, include_ad=True, noindex=False, is_hub=False):
    css_links = [
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">',
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css">',
    ]
    if extra_css:
        for c in extra_css:
            css_links.append(f'<link rel="stylesheet" href="{c}">')
    js_tags = []
    if extra_js:
        for j in extra_js:
            hv = asset_hash(j)
            js_tags.append(f'<script defer src="{j}?v={hv}"></script>')
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    ad_tag = AD if include_ad else ""
    fmt_attr = f' data-format="{data_format}"' if data_format else ""
    logo_tag = f'<img src="/assets/{GAME}/logo.svg" width="36" height="36" alt="">'
    main_cls = "hub-main" if is_hub else "wrap"
    return clean_html(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
{robots}<link rel="canonical" href="{escape(canonical, quote=True)}">
<meta property="og:type" content="{'website' if is_hub else 'article'}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{escape(canonical, quote=True)}">
<meta property="og:image" content="{SITE}{escape(og_image, quote=True)}">
<link rel="icon" href="/favicon.ico">
{''.join(css_links)}
{ad_tag}
{''.join(js_tags)}
</head>
<body class="{body_class}"{fmt_attr}>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap">
    <a class="brand" href="{BASE}">{logo_tag}<span>iOS Games Like Pokémon<small>US App Store Guide &amp; Databases</small></span></a>
    <nav class="desktop-nav" aria-label="Main navigation"></nav>
    <details class="mobile-nav">
      <summary>Menu</summary>
      <nav class="mobile-links" aria-label="Mobile navigation"></nav>
    </details>
  </div>
</header>
<main class="{main_cls}" id="main">
{main_html}
</main>
<footer class="site-footer" data-reg></footer>
</body>
</html>""")


def build_hub(data, m):
    tamers = data["monster_tamers"]
    featured_slugs = ["coromon", "evocreo-2", "cassette-beasts", "aniimo"]
    by_slug = {g["slug"]: g for g in tamers}
    carts = []
    for s in featured_slugs:
        g = by_slug.get(s)
        if not g:
            continue
        carts.append(
            f'<a class="igp-cart" href="{BASE}best-monster-tamers/?game={escape(g["slug"], quote=True)}#game-{escape(g["slug"], quote=True)}">'
            f'<div class="igp-cart-top">{icon_img(g["icon"], cls="game-icon", alt="")}'
            f'<div class="igp-cart-name"><strong>{escape(g["name"])}</strong><span>{g["rating"]:.2f} / 5 · {fmt_votes(g["rating_count"])} US ratings</span></div></div>'
            f'<div class="igp-cart-tags"><span class="badge badge-blue">{escape(g["full_cost_label"])}</span>{offline_badge(g["offline_mode"])}</div>'
            f'</a>'
        )

    # Top 6 preview table rows
    preview_rows = []
    for g in tamers[:6]:
        preview_rows.append(
            f'<tr>'
            f'<td><div class="game-cell">{icon_img(g["icon"], alt="")}'
            f'<div class="game-title-block"><strong><a href="{BASE}best-monster-tamers/?game={escape(g["slug"], quote=True)}#game-{escape(g["slug"], quote=True)}">{escape(g["name"])}</a></strong><span>{escape(g["subgenre"])}</span></div></div></td>'
            f'<td><strong>{escape(g["full_cost_label"])}</strong></td>'
            f'<td>{offline_badge(g["offline_mode"])}</td>'
            f'<td>{gacha_badge(g["gacha_level"])}</td>'
            f'<td>{g["rating"]:.2f} / 5 ({fmt_votes(g["rating_count"])})</td>'
            f'<td>{escape(g["best_for"])}</td>'
            f'</tr>'
        )

    alert_cards = []
    for a in data["outdated_alerts"]:
        alt_txt = a["alternative"]
        if "Siralim Ultimate" in alt_txt and "siralim-ultimate" not in by_slug:
            alt_txt = "Pick Cassette Beasts ($6.99 unlock) for deep team-fusion combat."
        alert_cards.append(
            f'<article class="alert-card"><h3>{escape(a["title"])}</h3>'
            f'<p><span class="badge badge-coral">{escape(a["status"])}</span></p>'
            f'<p>{escape(a["detail"])}</p>'
            f'<p><strong>Use instead:</strong> {escape(alt_txt)}</p></article>'
        )

    official_cards = []
    for app in data["official_pokemon_apps"]:
        guide_link = (
            f' · <a href="{escape(app["internal_guide"], quote=True)}">Read Megabonk.org guide →</a>'
            if app["internal_guide"] else ""
        )
        official_cards.append(
            f'<article class="igp-official-card">{icon_img(app["icon"], alt="")}'
            f'<div class="igp-official-body"><h3>{escape(app["name"])}</h3>'
            f'<p><span class="badge badge-slate">{escape(app["genre_tag"])}</span> <span class="badge badge-blue">{app["rating"]:.2f} / 5 ({fmt_votes(app["rating_count"])})</span></p>'
            f'<p>{escape(app["note"])}{guide_link}</p></div></article>'
        )

    hero_w, hero_h = image_dims("/assets/ios-games-like-pokemon/promo/hero-800.webp")
    faqs = [
        (
            "What is the best iOS game like Pokémon overall?",
            f"Coromon (4.85 / 5, $4.99 one-time unlock) is the closest classic GBA-era Pokémon RPG on iOS, while EvoCreo 2 ($0.99 upfront, 4.86 / 5) is the highest-value paid offline pick and Cassette Beasts ($6.99 unlock) offers the strongest open-world fusion combat across our {m['n_tamers']} verified App Store monster tamers."
        ),
        (
            "Which iOS games like Pokémon work completely offline with zero gacha?",
            f"Currently {m['n_offline_no_gacha']} of our {m['n_tamers']} tracked iOS monster tamers support full offline play with zero gacha: {format_name_list(m['offline_no_gacha_names'])}."
        ),
        (
            "Is Monster Hunter Stories+ still available on Apple Arcade?",
            "No. Direct US App Store lookup confirms Monster Hunter Stories+ (id1560260796) returns 0 results, and Capcom notes on the standalone paid listing that save data is not shared between the standalone paid app and the Apple Arcade edition. Both the standalone paid full version ($19.99) and the free opening demo (MHST: The Adventure Begins) remain listed on the US App Store."
        ),
        (
            "Are Temtem or Monster Sanctuary available natively on iOS?",
            f"No. Neither Temtem nor Monster Sanctuary has an official iOS App Store port as of December 23, 2026. For a 3D online creature-catching RPG on iPhone, try Aniimo (launched September 2026); for deep synergy teambuilding, use {'Siralim Ultimate ($9.99)' if 'siralim-ultimate' in by_slug else 'Cassette Beasts ($6.99 unlock)'}."
        ),
        (
            "What are the best iOS games like Pokémon GO?",
            f"We track {m['n_pogo']} verified walking alternatives: Monster Hunter Now (4.74 / 5) for real-time action hunts, Pikmin Bloom (4.81 / 5) for cozy step planting, Orna (4.74 / 5) for GPS turn-based RPG depth, and {format_name_list(m['pedometer_names'])} for pedometer or Apple Health step tracking."
        ),
        (
            "Can you legally play classic Pokémon games on iPhone via the App Store?",
            f"Yes, using official App Store emulators such as Delta (4.76 / 5, Gen 1–5) or Manic EMU (4.72 / 5, Gen 1–7) with legally obtained personal backups where permitted by applicable law and license terms. Listed App Store builds run without JIT, so GB/GBA/DS games run smoothly while 3DS frame pacing varies by game, core, and device."
        ),
        (
            "Where can I play browser Pokémon roguelites alongside iOS apps?",
            "Megabonk.org hosts dedicated guides for Pokémon-inspired browser and strategy games including PokeBonk, PokéSurvivor, PokéDive, Pokémon Platinum (for DS emulator runs), Pokémon GO, and Pokémon UNITE."
        ),
    ]

    title = f"iOS Games Like Pokémon: {m['n_tamers']} RPGs, Offline & Emulators"
    desc = (
        f"Compare {m['n_tamers']} iOS monster tamers, {m['n_offline_no_gacha']} offline no-gacha picks, "
        f"{m['n_pogo']} Pokémon GO alternatives, and {m['n_emus']} official App Store emulators verified Dec 2026."
    )

    main_html = f"""
<section class="igp-hero-band">
  <div class="igp-hero-inner">
    <div class="igp-hero-copy">
      <p class="igp-hero-status"><span>Unofficial iOS Guide</span> · <span>US App Store API</span> · <span class="igp-date">Updated 23 Dec 2026</span></p>
      <h1>iOS Games Like Pokémon Guide &amp; App Store Database</h1>
      <p class="igp-hero-lead">Skip outdated cross-platform lists and gacha traps. Every price, unlock IAP, iOS requirement, and rating across {m['n_total_catalog']} main catalog entries (plus {m['n_official']} official Pokémon apps) is checked directly against Apple's US storefront.</p>
      <div class="igp-hero-ctas">
        <a class="igp-btn-primary" href="{BASE}best-monster-tamers/">Browse {m['n_tamers']} Monster Tamers</a>
        <a class="igp-btn-secondary" href="{BASE}free-offline/?filter=offline-nogacha#catalog">Filter Offline &amp; No-Gacha</a>
      </div>
      <nav class="igp-quick-jump" aria-label="Quick routes">
        <a href="{BASE}best-monster-tamers/?filter=new-2526#catalog">2025–2026 New ({m['n_new_2526']})</a>
        <a href="{BASE}free-offline/?filter=under-5#catalog">Under $5 ({m['n_under_5']})</a>
        <a href="{BASE}games-like-pokemon-go/">Like Pokémon GO ({m['n_pogo']})</a>
        <a href="{BASE}pokemon-emulators/">iOS Emulators ({m['n_emus']})</a>
      </nav>
    </div>
    <div class="igp-cart-deck" data-hub-entries aria-label="Flagship iOS monster tamers">{''.join(carts)}</div>
  </div>
</section>

<div class="igp-wrap">
  <section class="igp-stat-strip" aria-label="Catalog overview">
    <div class="igp-stat-box"><strong>{m['n_tamers']} RPGs</strong><span>Verified native iOS monster tamers</span></div>
    <div class="igp-stat-box"><strong>{m['n_offline_no_gacha']} Offline</strong><span>Full offline + zero-gacha picks</span></div>
    <div class="igp-stat-box"><strong>{m['n_pogo']} GPS &amp; Step</strong><span>Live map &amp; Apple Health walkers</span></div>
    <div class="igp-stat-box"><strong>{m['n_emus']} Emulators</strong><span>Official App Store Gen 1–7 apps</span></div>
  </section>

  <section class="igp-section" id="guides" data-hub-entries>
    <div class="igp-section-head">
      <h2>Choose Your iOS Pokémon Route</h2>
      <p>Four dedicated App Store databases plus live 2026 delisting alerts.</p>
    </div>
    <div class="igp-routes-layout">
      <a class="igp-route-feature" href="{BASE}best-monster-tamers/">
        <img class="igp-route-feature-img" src="/assets/ios-games-like-pokemon/promo/hero-800.webp" srcset="/assets/ios-games-like-pokemon/promo/hero-800.webp 800w, /assets/ios-games-like-pokemon/promo/hero-1280.webp 1280w" sizes="(max-width: 960px) 100vw, 620px" width="{hero_w}" height="{hero_h}" loading="eager" alt="Monster Hunter Stories 3D town plaza on iOS with rider, Felyne companion, and top-right minimap">
        <div class="igp-route-feature-body">
          <h3>{m['n_tamers']} Best iOS Monster-Taming RPGs (Full Database)</h3>
          <p>Search and filter every verified native iPhone and iPad monster collector—including 2025–2026 launches Aniimo, EvoCreo 2, Cassette Beasts, ChronoMon, Miscrits, and DIGIMON ALYSION—by rating, unlock price, offline play, and minimum iOS.</p>
          <span class="igp-route-cta">Open the {m['n_tamers']}-game filterable catalog →</span>
        </div>
      </a>
      <div class="igp-route-stack">
        <a class="igp-route-row" href="{BASE}free-offline/">
          {icon_img('/assets/ios-games-like-pokemon/icons/evocreo-2.webp', alt='')}
          <div class="igp-route-row-text">
            <h3>Free &amp; Offline No-Gacha Filter ({m['n_offline_no_gacha']} Pure Picks)</h3>
            <p>Separates true free-to-play, free-to-try demo unlocks ($2.99–$6.99), and upfront paid apps under $5 with full offline play.</p>
          </div>
        </a>
        <a class="igp-route-row" href="{BASE}games-like-pokemon-go/">
          {icon_img('/assets/ios-games-like-pokemon/icons/monster-hunter-now.webp', alt='')}
          <div class="igp-route-row-text">
            <h3>{m['n_pogo']} iOS Games Like Pokémon GO (GPS &amp; Step RPGs)</h3>
            <p>Compare {m['n_gps_live']} live GPS map games against {m['n_pedometer']} battery-saving Apple Health pedometer RPGs for indoor or treadmill walking.</p>
          </div>
        </a>
        <a class="igp-route-row" href="{BASE}pokemon-emulators/">
          {icon_img('/assets/ios-games-like-pokemon/icons/delta.webp', alt='')}
          <div class="igp-route-row-text">
            <h3>Official iOS Pokémon Emulators (Delta vs Manic EMU vs RetroArch)</h3>
            <p>Gen 1–7 compatibility matrix, iOS version floors, cloud sync, and honest 3DS no-JIT performance expectations.</p>
          </div>
        </a>
      </div>
    </div>
    <div class="igp-subroutes">
      <a class="igp-route-row" href="#outdated-alerts">
        {icon_img('/assets/ios-games-like-pokemon/icons/monster-hunter-stories.webp', alt='')}
        <div class="igp-route-row-text">
          <h3>2026 Delisted &amp; Non-iOS Reality Check ({m['n_alerts']} Alerts)</h3>
          <p>Why Apple Arcade's Monster Hunter Stories+, Pocket Mortys, Temtem, and Monster Sanctuary fail iPhone searches today.</p>
        </div>
      </a>
      <a class="igp-route-row" href="#official-pokemon">
        {icon_img('/assets/ios-games-like-pokemon/icons/pokemon-tcg-pocket.webp', alt='')}
        <div class="igp-route-row-text">
          <h3>{m['n_official']} Official Pokémon iOS Apps &amp; Companion Guides</h3>
          <p>Current ratings for Pokémon TCG Pocket, Pokémon GO, UNITE, Masters EX, Sleep, and Quest with direct Megabonk.org guides.</p>
        </div>
      </a>
    </div>
  </section>

  <section class="igp-section" id="quick-table">
    <div class="igp-section-head">
      <h2>Top 6 Classic iOS Monster Tamers at a Glance</h2>
      <p>Live US App Store snapshot · <a href="{BASE}best-monster-tamers/">Filter all {m['n_tamers']} games →</a></p>
    </div>
    <div class="table-wrap" role="region" aria-label="Top 6 iOS monster tamers preview" tabindex="0">
      <table class="igp-table">
        <thead>
          <tr><th scope="col">Game</th><th scope="col">True Full Cost</th><th scope="col">Offline</th><th scope="col">Monetization</th><th scope="col">US App Store</th><th scope="col">Best For</th></tr>
        </thead>
        <tbody>{''.join(preview_rows)}</tbody>
      </table>
    </div>
  </section>

  <section class="igp-section" id="outdated-alerts">
    <div class="igp-section-head">
      <h2>2026 App Store Reality Check: {m['n_alerts']} Games Old Lists Still Get Wrong</h2>
      <p>Verified against the US App Store and Capcom notices on 23 Dec 2026.</p>
    </div>
    <div class="alert-grid">{''.join(alert_cards)}</div>
  </section>

  <section class="igp-section" id="official-pokemon">
    <div class="igp-section-head">
      <h2>{m['n_official']} Official Pokémon Apps on iOS (And How They Differ)</h2>
      <p>None of Nintendo's official iOS apps is a mainline catch-and-gym RPG—use them for cards, MOBA, or AR walking.</p>
    </div>
    <div class="igp-official-grid">{''.join(official_cards)}</div>
    <p style="margin-top:14px;">Looking for classic Sinnoh playthrough teams on Delta or DS? Use our <a href="/pokemon-platinum/">Pokémon Platinum guide</a>. Prefer instant browser Pokémon roguelites? Visit <a href="/pokebonk/">PokeBonk</a> or <a href="/poke-survivor/">PokéSurvivor</a>. You can also browse official App Store listings directly on the {ext('https://apps.apple.com/us/genre/ios-games/id6014', 'US Apple App Store Games directory')}.</p>
  </section>

  <div class="prose">{faq_section(faqs)}</div>
</div>
"""

    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}",
        body_class=f"guide-layout {GAME}-theme {GAME}-hub",
        data_format="hub",
        og_image="/assets/ios-games-like-pokemon/promo/hero-1280.webp",
        main_html=main_html,
        extra_css=[f"/assets/{GAME}/hub.css"],
        include_ad=True,
        is_hub=True,
    )


def build_monster_tamers(data, m):
    tamers = data["monster_tamers"]
    rows = []
    for g in tamers:
        tags = []
        if g["offline_mode"] == "full":
            tags.append("offline")
        if g["gacha_level"] == "none":
            tags.append("no-gacha")
        if g["pricing_tier"] in ("free_to_try", "free_forever"):
            tags.append("free-start")
        if g["full_cost_usd"] <= 5.0:
            tags.append("under-5")
        if g.get("is_new_2025_2026"):
            tags.append("new-2526")
        if g["offline_mode"] == "full" and g["gacha_level"] == "none":
            tags.append("offline-nogacha")
        rows.append(
            f'<tr id="game-{escape(g["slug"], quote=True)}" data-slug="{escape(g["slug"], quote=True)}" '
            f'data-name="{escape(g["name"], quote=True)}" data-rating="{g["rating"]:.2f}" '
            f'data-votes="{g["rating_count"]}" data-cost="{g["full_cost_usd"]:.2f}" '
            f'data-updated="{escape(g["updated_date"], quote=True)}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell">{icon_img(g["icon"], alt="")}'
            f'<div class="game-title-block"><strong><a href="#profile-{escape(g["slug"], quote=True)}">{escape(g["name"])}</a></strong>'
            f'<span>{escape(g["subgenre"])} · iOS {escape(g["min_ios"])}+ · {fmt_mb(g)}</span></div></div></td>'
            f'<td><strong>{escape(g["full_cost_label"])}</strong><br><span style="font-size:0.78rem;color:var(--igp-muted);">Store: {escape(g["store_price_label"])}</span></td>'
            f'<td>{offline_badge(g["offline_mode"])}</td>'
            f'<td>{gacha_badge(g["gacha_level"])}</td>'
            f'<td><strong>{g["rating"]:.2f} / 5</strong><br><span style="font-size:0.78rem;color:var(--igp-muted);">{fmt_votes(g["rating_count"])} ratings</span></td>'
            f'<td>v{escape(g["version"])}<br><span style="font-size:0.78rem;color:var(--igp-muted);">{escape(g["updated_date"])}</span></td>'
            f'<td>{escape(g["best_for"])}</td>'
            f'</tr>'
        )

    profiles = []
    for g in tamers:
        profiles.append(
            f'<article class="pick-card" id="profile-{escape(g["slug"], quote=True)}">'
            f'<div class="pick-head">{icon_img(g["icon"], alt="")}'
            f'<div><h3>{escape(g["name"])}</h3><span style="font-size:0.8rem;color:var(--igp-muted);">{escape(g["developer"])} · Released {escape(g["release_date"])}</span></div></div>'
            f'<p>{escape(g["verdict"])}</p>'
            f'<div class="pick-meta"><span class="badge badge-blue">{escape(g["full_cost_label"])}</span>{offline_badge(g["offline_mode"])}{gacha_badge(g["gacha_level"])}'
            f'<span class="badge badge-slate">{g["rating"]:.2f} / 5 · iOS {escape(g["min_ios"])}+</span></div>'
            f'</article>'
        )

    faqs = [
        (
            "Which iOS monster-taming game feels most like classic Game Boy Advance Pokémon?",
            "Coromon ($4.99 full unlock, 4.85 / 5) and EvoCreo 2 ($0.99 upfront, 4.86 / 5) deliver the closest classic 2D pixel-art gym, route, and elemental turn-battle loop on iPhone with full offline play."
        ),
        (
            "What are the biggest 2025–2026 new iOS games like Pokémon?",
            f"Our catalog tracks {m['n_new_2526']} verified 2025–2026 launches: Aniimo (Sept 2026 3D open-world action RPG), DIGIMON ALYSION (Nov 2026), EvoCreo 2 (Mar 2025), Cassette Beasts (Jan 2025), ChronoMon (2025/2026 v1.000 farm-tamer hybrid), and Miscrits (July 2025 revival)."
        ),
        (
            "Why does Cassette Beasts have a lower App Store score than Coromon?",
            "Cassette Beasts holds a 3.82 / 5 US App Store rating (467 ratings) compared to Coromon's 4.85 / 5 largely because its iOS port requires iOS 17.0+ and heavier mobile hardware, though patches through v1.5.16 (Oct 2026) improved stability while keeping its $6.99 full unlock ad-free."
        ),
    ]

    title = f"{m['n_tamers']} Best iOS Monster-Taming Games Like Pokémon (2026)"
    desc = (
        f"Filter all {m['n_tamers']} verified native iOS monster-taming RPGs by rating, true full cost, "
        f"offline support ({m['n_offline_full']}), zero gacha ({m['n_no_gacha']}), and 2025–2026 launches."
    )

    shots_html = (
        '<div class="shot-grid">'
        + shot_figure("/assets/ios-games-like-pokemon/screens/coromon.webp", "Coromon four-panel iOS gameplay showing a lava minecart dungeon, indoor tile puzzle, purple night forest, and green woodland village", eager=True)
        + shot_figure("/assets/ios-games-like-pokemon/screens/evocreo-2.webp", "EvoCreo 2 iOS showcase displaying multiple colorful Creo creatures grouped across a grassy valley")
        + shot_figure("/assets/ios-games-like-pokemon/screens/aniimo.webp", "Aniimo iOS 3D open-world scene with a glowing blue wolf-like creature leaping across water near coastal cliffs and touch controls")
        + shot_figure("/assets/ios-games-like-pokemon/screens/chronomon.webp", "ChronoMon top-down pixel farmstead with crops, barn, fenced pens, and tamed monsters wandering the yard")
        + '</div>'
    )

    main_html = f"""
<header class="article-head" id="guide">
  <h1>{m['n_tamers']} Best iOS Monster-Taming Games Like Pokémon</h1>
  <p class="byline">Megabonk.org · Updated 23 Dec 2026 · US App Store Live Data</p>
  <div class="answer">
    <p><strong>Pick Coromon ($4.99 unlock) for the sharpest classic GBA Pokémon loop, EvoCreo 2 ($0.99 upfront) for the best value offline campaign, Cassette Beasts ($6.99 unlock) for open-world monster fusion, or Aniimo (free, online) for a 2026 3D open-world catch RPG.</strong> All {m['n_tamers']} entries below are verified native iOS App Store releases—{m['n_offline_full']} run fully offline and {m['n_no_gacha']} have zero gacha.</p>
  </div>
</header>

<nav class="toc" aria-label="On this page">
  <strong>On this page</strong>
  <a href="#catalog">Filterable {m['n_tamers']}-Game Catalog</a>
  <a href="#flagships">Gameplay Snapshots</a>
  <a href="#profiles">All {m['n_tamers']} Verdicts</a>
  <a href="#faq">FAQ</a>
</nav>

<article class="prose">
  <section id="catalog" data-igp-catalog>
    <h2>Filterable iOS Monster-Taming Catalog ({m['n_tamers']} Verified Apps)</h2>
    <div class="filter-bar">
      <div class="filter-controls">
        <div class="filter-field">
          <label for="tamer-search">Search game, style, or developer</label>
          <input id="tamer-search" type="search" data-role="search" placeholder="e.g. Coromon, fusion, farm, 3D, offline...">
        </div>
        <div class="filter-field">
          <label for="tamer-sort">Sort by</label>
          <select id="tamer-sort" data-role="sort" data-default-sort="rating-desc">
            <option value="rating-desc">Highest App Store Rating</option>
            <option value="cost-asc">Lowest Full Unlock Cost</option>
            <option value="votes-desc">Most US Ratings</option>
            <option value="updated-desc">Most Recently Updated</option>
            <option value="name-asc">Name (A–Z)</option>
          </select>
        </div>
        <button type="button" class="filter-reset" data-role="reset">Reset</button>
      </div>
      <div class="chip-row" role="group" aria-label="Quick filters">
        <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m['n_tamers']})</button>
        <button type="button" class="filter-chip" data-filter="offline" aria-pressed="false">Full Offline ({m['n_offline_full']})</button>
        <button type="button" class="filter-chip" data-filter="no-gacha" aria-pressed="false">Zero Gacha ({m['n_no_gacha']})</button>
        <button type="button" class="filter-chip" data-filter="under-5" aria-pressed="false">Under $5 ({m['n_under_5']})</button>
        <button type="button" class="filter-chip" data-filter="new-2526" aria-pressed="false">2025–2026 New ({m['n_new_2526']})</button>
        <button type="button" class="filter-chip" data-filter="free-start" aria-pressed="false">Free to Download ({m['n_free_to_try'] + m['n_free_forever']})</button>
      </div>
      <p class="filter-status" data-role="status" aria-live="polite">Showing {m['n_tamers']} of {m['n_tamers']} verified App Store entries.</p>
    </div>
    <div class="table-wrap" role="region" aria-label="Filterable 18-game iOS monster tamer table" tabindex="0">
      <table class="igp-table">
        <thead>
          <tr><th scope="col">Game &amp; Specs</th><th scope="col">True Full Cost</th><th scope="col">Offline</th><th scope="col">Monetization</th><th scope="col">US Rating</th><th scope="col">Version / Updated</th><th scope="col">Best For</th></tr>
        </thead>
        <tbody>
          {''.join(rows)}
          <tr class="empty-row" hidden><td colspan="7">No iOS monster tamers match that filter combination. Click Reset to view all {m['n_tamers']} verified games.</td></tr>
        </tbody>
      </table>
    </div>
    <p>Need strict budget or airplane-mode filtering? Jump to the <a href="{BASE}free-offline/">Free &amp; Offline No-Gacha Breakdown</a>. Want real-world walking apps instead? Check <a href="{BASE}games-like-pokemon-go/">iOS Games Like Pokémon GO</a>, or browse direct US listings on the {ext('https://apps.apple.com/us/app/coromon/id6451449431', 'Coromon Apple App Store page')}.</p>
  </section>

  <section id="flagships">
    <h2>Gameplay Snapshots Across the 4 Main Styles</h2>
    <p>Monster tamers on iPhone now split cleanly into four distinct playstyles: GBA pixel classics (Coromon, EvoCreo 2), indie fusion and farm hybrids (Cassette Beasts, ChronoMon), deep dungeon teambuilders (Siralim Ultimate), and online 3D open worlds (Aniimo).</p>
    {shots_html}
  </section>

  <section id="profiles">
    <h2>All {m['n_tamers']} iOS Monster Tamers: Short Verdicts</h2>
    <div class="pick-grid">{''.join(profiles)}</div>
    <p>Looking for a quicker action-roguelite break between turn-based monster RPG runs? If you also enjoy Monster Survivors, our companion <a href="https://monstersurvivors.plus/">Monster Survivors Guide</a> covers beginner tips, unlock routes, and reference tables.</p>
  </section>

  {faq_section(faqs)}
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}best-monster-tamers/",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        og_image="/assets/ios-games-like-pokemon/screens/coromon.webp",
        main_html=main_html,
        extra_js=[f"/assets/{GAME}/catalog.js"],
        include_ad=True,
    )


def build_free_offline(data, m):
    tamers = data["monster_tamers"]
    rows = []
    for g in tamers:
        tags = [g["pricing_tier"]]
        if g["offline_mode"] == "full" and g["gacha_level"] == "none":
            tags.append("offline-nogacha")
        if g["offline_mode"] == "full":
            tags.append("full-offline")
        if g["full_cost_usd"] <= 5.0:
            tags.append("under-5")
        if g["gacha_level"] == "gacha":
            tags.append("has-gacha")
        net_note = {
            "full": "Full campaign playable offline (cloud saves/PvP optional).",
            "story_only": "Opening/story playable offline; live events & PvP need internet.",
            "online_only": "Continuous internet connection required.",
        }[g["offline_mode"]]
        rows.append(
            f'<tr id="cost-{escape(g["slug"], quote=True)}" data-slug="{escape(g["slug"], quote=True)}" '
            f'data-name="{escape(g["name"], quote=True)}" data-rating="{g["rating"]:.2f}" '
            f'data-votes="{g["rating_count"]}" data-cost="{g["full_cost_usd"]:.2f}" '
            f'data-updated="{escape(g["updated_date"], quote=True)}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell">{icon_img(g["icon"], alt="")}'
            f'<div class="game-title-block"><strong>{escape(g["name"])}</strong><span>{escape(g["subgenre"])}</span></div></div></td>'
            f'<td>{escape(g["store_price_label"])}</td>'
            f'<td><strong>${g["full_cost_usd"]:.2f}</strong><br><span style="font-size:0.78rem;color:var(--igp-muted);">{escape(g["full_cost_label"])}</span></td>'
            f'<td>{offline_badge(g["offline_mode"])}</td>'
            f'<td>{gacha_badge(g["gacha_level"])}</td>'
            f'<td>{escape(net_note)}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "Are there any 100% free, offline, zero-gacha iOS games like Pokémon?",
            "Native App Store monster RPGs almost always charge either an upfront fee ($0.99–$19.99) or a one-time full-game unlock ($2.99–$6.99) if they avoid gacha. For $0 upfront with zero gacha offline, recommended App Store options include free ad-free emulators such as Delta and RetroArch with legally obtained personal backups; for native iOS apps, EvoCreo 2 ($0.99) and Nexomon ($0.99) are the lowest-cost full offline games."
        ),
        (
            "Why do Coromon, Nexomon: Extinction, Cassette Beasts, and ChronoMon show as Free on the App Store?",
            f"All {m['n_free_to_try']} use the free-to-try demo model: you download the app for $0, test the opening hours, and pay a single unlock IAP ($2.99 for Nexomon: Extinction, $4.99 for Coromon or ChronoMon, $6.99 for Cassette Beasts) to unlock the full ad-free offline campaign."
        ),
        (
            "Which free-to-play iOS monster games require an internet connection?",
            "Aniimo, Miscrits, Neo Monsters, Palmon: Survival, and DIGIMON ALYSION are online-only live-service games. Evertale lets you play Act 1 offline before shifting to online gacha events, while EvoCreo and Bulu Monster allow full offline single-player with optional IAP."
        ),
    ]

    title = f"Free & Offline iOS Games Like Pokémon: {m['n_offline_no_gacha']} No-Gacha Picks"
    desc = (
        f"Audit true unlock cost, offline airplane-mode support, and gacha paywalls across {m['n_tamers']} iOS games like Pokémon. "
        f"{m['n_offline_no_gacha']} full offline zero-gacha picks verified Dec 2026."
    )

    shots_html = (
        '<div class="shot-grid">'
        + shot_figure("/assets/ios-games-like-pokemon/screens/nexomon-extinction.webp", "Nexomon Extinction iOS battle scene with cartoon monster tamer and elemental attack interface", eager=True)
        + shot_figure("/assets/ios-games-like-pokemon/screens/siralim-ultimate.webp", "Siralim Ultimate pixel dungeon battle with six allied monsters facing six enemy monsters above detailed stat bars")
        + shot_figure("/assets/ios-games-like-pokemon/screens/cassette-beasts.webp", "Cassette Beasts dual preview showing turn-based monster fusion combat on top and campsite party rest menu below")
        + '</div>'
    )

    main_html = f"""
<header class="article-head" id="guide">
  <h1>Free &amp; Offline iOS Games Like Pokémon (No-Gacha Cost Audit)</h1>
  <p class="byline">Megabonk.org · Updated 23 Dec 2026 · US App Store Pricing &amp; IAP Check</p>
  <div class="answer">
    <p><strong>Most "Free" App Store monster games fall into two traps: free-to-try demos with a $2.99–$6.99 unlock, or online-only gacha battlers.</strong> Out of {m['n_tamers']} verified iOS titles, <strong>{m['n_offline_no_gacha']}</strong> deliver full offline campaigns with zero gacha—led by <strong>EvoCreo 2 ($0.99)</strong>, <strong>Nexomon ($0.99)</strong>, <strong>Nexomon: Extinction ($2.99 unlock)</strong>, and <strong>Coromon ($4.99 unlock)</strong>.</p>
  </div>
</header>

<nav class="toc" aria-label="On this page">
  <strong>On this page</strong>
  <a href="#catalog">Cost &amp; Offline Filter</a>
  <a href="#cost-tiers">4 Budget Tiers</a>
  <a href="#screenshots">Offline Proof Shots</a>
  <a href="#faq">FAQ</a>
</nav>

<article class="prose">
  <section id="catalog" data-igp-catalog>
    <h2>True Full Cost, Offline &amp; Gacha Matrix ({m['n_tamers']} Games)</h2>
    <div class="filter-bar">
      <div class="filter-controls">
        <div class="filter-field">
          <label for="free-search">Search game or pricing note</label>
          <input id="free-search" type="search" data-role="search" placeholder="e.g. offline, $0.99, gacha, demo...">
        </div>
        <div class="filter-field">
          <label for="free-sort">Sort by</label>
          <select id="free-sort" data-role="sort" data-default-sort="cost-asc">
            <option value="cost-asc">Lowest True Full Cost</option>
            <option value="rating-desc">Highest App Store Rating</option>
            <option value="updated-desc">Most Recently Updated</option>
            <option value="name-asc">Name (A–Z)</option>
          </select>
        </div>
        <button type="button" class="filter-reset" data-role="reset">Reset</button>
      </div>
      <div class="chip-row" role="group" aria-label="Pricing and offline filters">
        <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m['n_tamers']})</button>
        <button type="button" class="filter-chip" data-filter="offline-nogacha" aria-pressed="false">Offline + Zero Gacha ({m['n_offline_no_gacha']})</button>
        <button type="button" class="filter-chip" data-filter="free_to_try" aria-pressed="false">Free-to-Try Unlock ({m['n_free_to_try']})</button>
        <button type="button" class="filter-chip" data-filter="free_forever" aria-pressed="false">Free Download ({m['n_free_forever']})</button>
        <button type="button" class="filter-chip" data-filter="under-5" aria-pressed="false">Total Cost ≤ $5 ({m['n_under_5']})</button>
        <button type="button" class="filter-chip" data-filter="full-offline" aria-pressed="false">Full Offline ({m['n_offline_full']})</button>
      </div>
      <p class="filter-status" data-role="status" aria-live="polite">Showing {m['n_tamers']} of {m['n_tamers']} verified App Store entries.</p>
    </div>
    <div class="table-wrap" role="region" aria-label="True cost and offline compatibility table" tabindex="0">
      <table class="igp-table">
        <thead>
          <tr><th scope="col">Game</th><th scope="col">Store Price</th><th scope="col">True Full Cost</th><th scope="col">Offline Scope</th><th scope="col">Gacha Check</th><th scope="col">Connection Behavior</th></tr>
        </thead>
        <tbody>
          {''.join(rows)}
          <tr class="empty-row" hidden><td colspan="6">No games match that pricing and offline filter. Click Reset to restore all {m['n_tamers']} games.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="cost-tiers">
    <h2>Four Budget Tiers Compared</h2>
    <div class="pick-grid">
      <article class="pick-card">
        <h3>Strictly $0 Offline (No Paywall)</h3>
        <p>Install free <strong>EvoCreo™</strong> (130 MB, optional IAP) or <strong>Bulu Monster</strong> (174 MB) for native offline play—or use our <a href="{BASE}pokemon-emulators/">App Store Pokémon emulator guide</a> with free, ad-free apps such as Delta or RetroArch using legally obtained classic backups.</p>
      </article>
      <article class="pick-card">
        <h3>Under $1 Best Value ($0.99)</h3>
        <p><strong>EvoCreo 2</strong> ($0.99 upfront, 4.86 / 5, updated Dec 2026) and original <strong>Nexomon</strong> ($0.99 upfront, 4.75 / 5) both give full offline campaigns for less than a dollar with no gacha banners. Check {ext('https://apps.apple.com/us/app/evocreo2-monster-trainer-rpg/id1499001662', 'EvoCreo 2 on the US App Store')} for current regional pricing.</p>
      </article>
      <article class="pick-card">
        <h3>Try Free, Unlock Once ($2.99–$6.99)</h3>
        <p>Test <strong>Nexomon: Extinction</strong> ($2.99), <strong>Coromon</strong> ($4.99), <strong>ChronoMon</strong> ($4.99), or <strong>Cassette Beasts</strong> ($6.99) for free before paying. Once unlocked, every single-player route runs offline.</p>
      </article>
      <article class="pick-card">
        <h3>Zero-Microtransaction Premium ($9.99–$22.99)</h3>
        <p><strong>Siralim Ultimate</strong> ($9.99) for 1,200+ creature dungeon theorycrafting, <strong>Monster Hunter Stories</strong> ($19.99) for a full 3D Capcom RPG, or <strong>Monster Rancher 2</strong> ($22.99) for pure raising-sim fans.</p>
      </article>
    </div>
  </section>

  <section id="screenshots">
    <h2>Inside the Top Offline No-Gacha Picks</h2>
    {shots_html}
  </section>

  {faq_section(faqs)}
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}free-offline/",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        og_image="/assets/ios-games-like-pokemon/screens/nexomon-extinction.webp",
        main_html=main_html,
        extra_js=[f"/assets/{GAME}/catalog.js"],
        include_ad=True,
    )


def build_pokemon_go_likes(data, m):
    games = data["pokemon_go_likes"]
    rows = []
    for g in games:
        tags = [g["mode_type"]]
        if g["indoor_friendly"]:
            tags.append("indoor")
        if g["battery_impact"] == "Low":
            tags.append("low-battery")
        mode_lbl = '<span class="badge badge-blue">Live GPS Map</span>' if g["mode_type"] == "live_gps" else '<span class="badge badge-mint">Pedometer / Step</span>'
        indoor_lbl = '<span class="badge badge-mint">Yes</span>' if g["indoor_friendly"] else '<span class="badge badge-amber">Outdoor GPS</span>'
        bat_cls = {"Low": "badge-mint", "Medium": "badge-amber", "High": "badge-coral"}[g["battery_impact"]]
        rows.append(
            f'<tr id="walk-{escape(g["slug"], quote=True)}" data-slug="{escape(g["slug"], quote=True)}" '
            f'data-name="{escape(g["name"], quote=True)}" data-rating="{g["rating"]:.2f}" '
            f'data-votes="{g["rating_count"]}" data-cost="0.00" '
            f'data-updated="{escape(g["updated_date"], quote=True)}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell">{icon_img(g["icon"], alt="")}'
            f'<div class="game-title-block"><strong><a href="#walk-profile-{escape(g["slug"], quote=True)}">{escape(g["name"])}</a></strong>'
            f'<span>{escape(g["gameplay_style"])} · iOS {escape(g["min_ios"])}+</span></div></div></td>'
            f'<td>{mode_lbl}</td>'
            f'<td>{indoor_lbl}</td>'
            f'<td><span class="badge {bat_cls}">{escape(g["battery_impact"])}</span></td>'
            f'<td><strong>{g["rating"]:.2f} / 5</strong><br><span style="font-size:0.78rem;color:var(--igp-muted);">{fmt_votes(g["rating_count"])} ratings</span></td>'
            f'<td>v{escape(g["version"])}<br><span style="font-size:0.78rem;color:var(--igp-muted);">{escape(g["updated_date"])}</span></td>'
            f'<td>{escape(g["best_for"])}</td>'
            f'</tr>'
        )

    cards = []
    for g in games:
        mode_txt = "Live GPS Map" if g["mode_type"] == "live_gps" else "Pedometer / Apple Health"
        cards.append(
            f'<article class="pick-card" id="walk-profile-{escape(g["slug"], quote=True)}">'
            f'<div class="pick-head">{icon_img(g["icon"], alt="")}'
            f'<div><h3>{escape(g["name"])}</h3><span style="font-size:0.8rem;color:var(--igp-muted);">{escape(g["developer"])} · {mode_txt}</span></div></div>'
            f'<p>{escape(g["verdict"])}</p>'
            f'<div class="pick-meta"><span class="badge badge-blue">{g["rating"]:.2f} / 5 ({fmt_votes(g["rating_count"])})</span>'
            f'<span class="badge badge-slate">Battery: {escape(g["battery_impact"])}</span>'
            f'<span class="badge badge-slate">{fmt_mb(g)}</span></div>'
            f'</article>'
        )

    faqs = [
        (
            "What is the closest iOS game to Pokémon GO for catching and battling?",
            "Monster Hunter Now (4.74 / 5, v133.0) offers the closest real-world map exploration with fast 75-second action hunts, while Jurassic World Alive (4.50 / 5, 129,620 US ratings) mirrors the creature-darting and hybrid-collection loop."
        ),
        (
            "Which iOS games like Pokémon GO work indoors or without draining GPS battery?",
            f"All {m['n_pedometer']} pedometer-driven titles in our table—{format_name_list(m['pedometer_names'])}—plus Pikmin Bloom's passive Apple Health step tracking let you earn progress on treadmills or daily errands with your screen off."
        ),
        (
            "What happened to Pokémon GO's publisher on the App Store?",
            "Following Scopely's acquisition of Niantic's game portfolio, Pokémon GO now lists Scopely Explore, Inc. as its App Store publisher (v0.441.2, Dec 2026). If you still play Pokémon GO alongside these alternatives, check Megabonk.org's Pokémon GO PvP tier lists."
        ),
    ]

    title = f"{m['n_pogo']} Best iOS Games Like Pokémon GO (GPS, AR & Step RPGs)"
    desc = (
        f"Compare {m['n_pogo']} free iOS games like Pokémon GO: {m['n_gps_live']} live GPS map games "
        f"(Monster Hunter Now, Pikmin Bloom, Orna) vs {m['n_pedometer']} indoor Apple Health pedometer RPGs."
    )

    shots_html = (
        '<div class="shot-grid">'
        + shot_figure("/assets/ios-games-like-pokemon/screens/monster-hunter-now.webp", "Monster Hunter Now iOS encounter card displaying a 5-star Zinogre with a red 9 timer badge", eager=True)
        + shot_figure("/assets/ios-games-like-pokemon/screens/pikmin-bloom.webp", "Pikmin Bloom iOS AR scene showing a light-blue Ice Pikmin blooming a white flower on a grassy path")
        + shot_figure("/assets/ios-games-like-pokemon/screens/orna.webp", "Orna retro pixel fantasy party classes standing together over sunlit hills")
        + shot_figure("/assets/ios-games-like-pokemon/screens/mistyway.webp", "MistyWay iOS screen showing an illustrated fantasy archway on an iPhone for step-based walking quests")
        + '</div>'
    )

    main_html = f"""
<header class="article-head" id="guide">
  <h1>{m['n_pogo']} Best iOS Games Like Pokémon GO (GPS &amp; Walking RPGs)</h1>
  <p class="byline">Megabonk.org · Updated 23 Dec 2026 · US App Store Live Data</p>
  <div class="answer">
    <p><strong>Choose by how you walk:</strong> pick <strong>Monster Hunter Now</strong> (4.74 / 5) or <strong>Jurassic World Alive</strong> (4.50 / 5) for active outdoor GPS battles, <strong>Orna</strong> (4.74 / 5) for classic turn-based GPS RPG depth, <strong>Pikmin Bloom</strong> (4.81 / 5) for cozy step tracking, or <strong>MistyWay / Mettle</strong> for battery-friendly indoor Apple Health step quests. All {m['n_pogo']} apps are free to download on iPhone.</p>
  </div>
</header>

<nav class="toc" aria-label="On this page">
  <strong>On this page</strong>
  <a href="#catalog">{m['n_pogo']} Walking Games Table</a>
  <a href="#visuals">GPS vs Step RPG Snapshots</a>
  <a href="#profiles">Detailed Picks</a>
  <a href="#faq">FAQ</a>
</nav>

<article class="prose">
  <section id="catalog" data-igp-catalog>
    <h2>Filterable iOS Pokémon GO Alternatives ({m['n_pogo']} Verified Free Apps)</h2>
    <div class="filter-bar">
      <div class="filter-controls">
        <div class="filter-field">
          <label for="pogo-search">Search game or walking style</label>
          <input id="pogo-search" type="search" data-role="search" placeholder="e.g. Monster Hunter, Pikmin, RPG, indoor, dinosaur...">
        </div>
        <div class="filter-field">
          <label for="pogo-sort">Sort by</label>
          <select id="pogo-sort" data-role="sort" data-default-sort="rating-desc">
            <option value="rating-desc">Highest App Store Rating</option>
            <option value="votes-desc">Most US Ratings</option>
            <option value="updated-desc">Most Recently Updated</option>
            <option value="name-asc">Name (A–Z)</option>
          </select>
        </div>
        <button type="button" class="filter-reset" data-role="reset">Reset</button>
      </div>
      <div class="chip-row" role="group" aria-label="Walking mode filters">
        <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m['n_pogo']})</button>
        <button type="button" class="filter-chip" data-filter="live_gps" aria-pressed="false">Live GPS Map ({m['n_gps_live']})</button>
        <button type="button" class="filter-chip" data-filter="pedometer_step" aria-pressed="false">Step / Pedometer Only ({m['n_pedometer']})</button>
        <button type="button" class="filter-chip" data-filter="indoor" aria-pressed="false">Indoor / Treadmill Friendly ({sum(1 for g in games if g['indoor_friendly'])})</button>
        <button type="button" class="filter-chip" data-filter="low-battery" aria-pressed="false">Low Battery Drain ({sum(1 for g in games if g['battery_impact'] == 'Low')})</button>
      </div>
      <p class="filter-status" data-role="status" aria-live="polite">Showing {m['n_pogo']} of {m['n_pogo']} verified App Store entries.</p>
    </div>
    <div class="table-wrap" role="region" aria-label="Filterable iOS games like Pokemon GO table" tabindex="0">
      <table class="igp-table">
        <thead>
          <tr><th scope="col">Game &amp; Style</th><th scope="col">Tracking Mode</th><th scope="col">Indoor Steps</th><th scope="col">Battery</th><th scope="col">US Rating</th><th scope="col">Version / Updated</th><th scope="col">Best For</th></tr>
        </thead>
        <tbody>
          {''.join(rows)}
          <tr class="empty-row" hidden><td colspan="7">No walking games match that filter. Click Reset to view all {m['n_pogo']} entries.</td></tr>
        </tbody>
      </table>
    </div>
    <p>Still playing Pokémon GO alongside a second walking app? Use our <a href="/pokemon-go/">Pokémon GO Great, Ultra &amp; Master League tier lists</a>, or grab {ext('https://apps.apple.com/us/app/monster-hunter-now/id6445906110', 'Monster Hunter Now on the US App Store')}.</p>
  </section>

  <section id="visuals">
    <h2>Live GPS Map vs. Apple Health Pedometer RPGs</h2>
    <p>Active GPS games (Monster Hunter Now, Jurassic World Alive, Ingress) give the classic street-map feeling but drain battery quickly and struggle indoors. Newer Apple Health pedometer RPGs (MistyWay, Mettle, Walkr) let you lock your screen, walk on a treadmill, and spend earned steps on quests later.</p>
    {shots_html}
  </section>

  <section id="profiles">
    <h2>All {m['n_pogo']} Walking Games: Short Verdicts</h2>
    <div class="pick-grid">{''.join(cards)}</div>
  </section>

  {faq_section(faqs)}
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}games-like-pokemon-go/",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        og_image="/assets/ios-games-like-pokemon/screens/monster-hunter-now.webp",
        main_html=main_html,
        extra_js=[f"/assets/{GAME}/catalog.js"],
        include_ad=True,
    )


def build_emulators(data, m):
    emus = data["emulators"]
    rows = []
    for g in emus:
        tags = ["free" if g["store_price_usd"] == 0 else "paid"]
        if g["supports_3ds"]:
            tags.append("supports-3ds")
        else:
            tags.append("gen-1-5")
        ds3_badge = '<span class="badge badge-amber">Yes (No-JIT)</span>' if g["supports_3ds"] else '<span class="badge badge-slate">Gen 1–5 Only</span>'
        rows.append(
            f'<tr id="emu-{escape(g["slug"], quote=True)}" data-slug="{escape(g["slug"], quote=True)}" '
            f'data-name="{escape(g["name"], quote=True)}" data-rating="{g["rating"]:.2f}" '
            f'data-votes="{g["rating_count"]}" data-cost="{g["store_price_usd"]:.2f}" '
            f'data-updated="{escape(g["updated_date"], quote=True)}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell">{icon_img(g["icon"], alt="")}'
            f'<div class="game-title-block"><strong>{escape(g["name"])}</strong><span>iOS {escape(g["min_ios"])}+ · {fmt_mb(g)}</span></div></div></td>'
            f'<td><strong>{escape(g["store_price_label"])}</strong></td>'
            f'<td>{escape(g["pokemon_gens"])}</td>'
            f'<td>{ds3_badge}</td>'
            f'<td><strong>{g["rating"]:.2f} / 5</strong><br><span style="font-size:0.78rem;color:var(--igp-muted);">{fmt_votes(g["rating_count"])} ratings</span></td>'
            f'<td>v{escape(g["version"])}<br><span style="font-size:0.78rem;color:var(--igp-muted);">{escape(g["updated_date"])}</span></td>'
            f'<td>{escape(g["best_for"])}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "What is the best Pokémon emulator on the iOS App Store in 2026?",
            "Delta (free, 4.76 / 5 across 28,514 US ratings, v2.0.2) is the best all-around App Store emulator for Gen 1–5 Pokémon games (GB, GBC, GBA, and DS). Choose Manic EMU (free, 4.72 / 5, v2.1.0) if you also want experimental 3DS support, or RetroArch (free, iOS 12.0+) for demanding GBA/DS ROM hacks."
        ),
        (
            "Can you run Nintendo 3DS Pokémon games on iOS without jailbreaking?",
            f"Yes, {m['n_emu_3ds']} listed App Store apps ({format_name_list(m['emu_3ds_names'])}) include 3DS cores. Because standard App Store builds run without Just-In-Time (JIT) compilation, 3DS frame pacing varies by title, core, and iPhone chip—test free Manic EMU on your own device before paying $2.99 for Folium (2.38 / 5)."
        ),
        (
            "Does Delta work on iOS 26 and older iPhones?",
            "Delta v2.0.2 (updated Nov 23, 2026) supports current iOS releases including iOS 26, but sets its minimum requirement at iOS 17.4+. If you are on an older iPhone running iOS 15–17.3, install Manic EMU (iOS 15.0+) or RetroArch (iOS 12.0+) instead."
        ),
    ]

    title = f"Best Pokémon Emulator for iOS (2026): {m['n_emus']} App Store Apps"
    desc = (
        f"Compare {m['n_emus']} official App Store Pokémon emulators for iOS: Delta, Manic EMU, "
        f"RetroArch, Provenance & Folium—Gen 1–7, iOS 26 & 3DS no-JIT limits."
    )

    shots_html = (
        '<div class="shot-grid">'
        + shot_figure("/assets/ios-games-like-pokemon/screens/delta.webp", "Delta iOS emulator running a Game Boy Advance title screen above purple on-screen L and R shoulder buttons", eager=True)
        + shot_figure("/assets/ios-games-like-pokemon/screens/manic-emu.webp", "Manic EMU iOS showcase displaying retro game streaming with controller, AirPlay, and iCloud sync features")
        + shot_figure("/assets/ios-games-like-pokemon/screens/retroarch.webp", "RetroArch on iOS displaying a 2048 puzzle grid flanked by translucent on-screen D-pad, face buttons, and L/R triggers")
        + '</div>'
    )

    main_html = f"""
<header class="article-head" id="guide">
  <h1>Best Pokémon Emulator for iOS (2026 App Store Comparison)</h1>
  <p class="byline">Megabonk.org · Updated 23 Dec 2026 · US App Store Live Data</p>
  <div class="answer">
    <p><strong>Install Delta (free, 4.76 / 5) for Gen 1–5 Pokémon games (Red through Black 2), Manic EMU (free, 4.72 / 5) if you want 3DS cores in the same app, or RetroArch (free, iOS 12.0+) for complex ROM hacks and older iPhones.</strong> All {m['n_emus']} apps below are official Apple App Store downloads requiring zero jailbreak or sideloading—use them only with legally obtained personal backups permitted under applicable law.</p>
  </div>
</header>

<nav class="toc" aria-label="On this page">
  <strong>On this page</strong>
  <a href="#catalog">{m['n_emus']} Official Emulators</a>
  <a href="#gen-matrix">Gen 1–7 &amp; 3DS No-JIT</a>
  <a href="#setup">Legal Setup Steps</a>
  <a href="#visuals">Interface Previews</a>
  <a href="#faq">FAQ</a>
</nav>

<article class="prose">
  <section id="catalog" data-igp-catalog>
    <h2>{m['n_emus']} Official App Store Emulators Compared</h2>
    <div class="filter-bar">
      <div class="filter-controls">
        <div class="filter-field">
          <label for="emu-search">Search emulator or system</label>
          <input id="emu-search" type="search" data-role="search" placeholder="e.g. Delta, 3DS, GBA, iOS 15, Manic...">
        </div>
        <div class="filter-field">
          <label for="emu-sort">Sort by</label>
          <select id="emu-sort" data-role="sort" data-default-sort="rating-desc">
            <option value="rating-desc">Highest App Store Rating</option>
            <option value="votes-desc">Most US Ratings</option>
            <option value="cost-asc">Lowest Price</option>
            <option value="updated-desc">Most Recently Updated</option>
          </select>
        </div>
        <button type="button" class="filter-reset" data-role="reset">Reset</button>
      </div>
      <div class="chip-row" role="group" aria-label="Emulator filters">
        <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m['n_emus']})</button>
        <button type="button" class="filter-chip" data-filter="free" aria-pressed="false">Free ({sum(1 for g in emus if g['store_price_usd'] == 0)})</button>
        <button type="button" class="filter-chip" data-filter="supports-3ds" aria-pressed="false">Includes 3DS ({m['n_emu_3ds']})</button>
        <button type="button" class="filter-chip" data-filter="gen-1-5" aria-pressed="false">Gen 1–5 Focused ({sum(1 for g in emus if not g['supports_3ds'])})</button>
      </div>
      <p class="filter-status" data-role="status" aria-live="polite">Showing {m['n_emus']} of {m['n_emus']} verified App Store entries.</p>
    </div>
    <div class="table-wrap" role="region" aria-label="Official App Store emulator comparison table" tabindex="0">
      <table class="igp-table">
        <thead>
          <tr><th scope="col">App &amp; Min iOS</th><th scope="col">Price</th><th scope="col">Pokémon Generations</th><th scope="col">3DS Core</th><th scope="col">US Rating</th><th scope="col">Version / Updated</th><th scope="col">Best For</th></tr>
        </thead>
        <tbody>
          {''.join(rows)}
          <tr class="empty-row" hidden><td colspan="7">No App Store emulators match that filter. Click Reset to show all {m['n_emus']} apps.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="gen-matrix">
    <h2>Pokémon Generation Support &amp; iOS No-JIT Reality</h2>
    <div class="table-wrap" role="region" aria-label="Pokemon generation compatibility on iOS" tabindex="0">
      <table class="igp-table">
        <thead>
          <tr><th scope="col">Generation &amp; Console</th><th scope="col">Recommended App</th><th scope="col">Backup Formats</th><th scope="col">iOS Performance &amp; Notes</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Gen 1–2 (GB / GBC)</strong></td><td>Delta or Manic EMU</td><td><code>.gb</code>, <code>.gbc</code></td><td>Full speed on every supported iPhone; fast-forward and save states work effortlessly.</td></tr>
          <tr><td><strong>Gen 3 (GBA)</strong></td><td>Delta (or RetroArch mGBA for hacks)</td><td><code>.gba</code></td><td>Full speed without JIT. Switch to RetroArch's mGBA core if a complex fan ROM hack freezes.</td></tr>
          <tr><td><strong>Gen 4–5 (Nintendo DS)</strong></td><td>Delta or Manic EMU</td><td><code>.nds</code></td><td>Full speed with customizable dual-screen skins. Planning a Sinnoh run? See our <a href="/pokemon-platinum/">Pokémon Platinum guide</a>.</td></tr>
          <tr><td><strong>Gen 6–7 (Nintendo 3DS)</strong></td><td>Manic EMU (test free before Folium)</td><td>Decrypted 3DS backups</td><td>Listed App Store builds run without JIT; frame pacing varies by title, core, and device chip, so test on your own hardware before paying for Folium.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="setup">
    <h2>How to Set Up an Official App Store Emulator Safely</h2>
    <ol>
      <li><strong>Install directly from the Apple App Store:</strong> Download {ext('https://apps.apple.com/us/app/delta-game-emulator/id1048524688', 'Delta - Game Emulator on the App Store')} (iOS 17.4+) or {ext('https://apps.apple.com/us/app/manic-emu-game-emulator/id6743335790', 'Manic EMU on the App Store')} (iOS 15.0+). No enterprise profiles or sideloading tools are needed.</li>
      <li><strong>Prepare legally obtained backups:</strong> Where permitted by applicable law and license terms, copy your own legally created cartridge backup files into the iOS <strong>Files</strong> app (iCloud Drive or On My iPhone). Megabonk.org does not host or link to copyrighted ROM or BIOS files.</li>
      <li><strong>Import and enable cloud save sync:</strong> Tap the <strong>+</strong> button inside Delta or Manic EMU, choose your backup file from Files, and turn on Google Drive, Dropbox, or iCloud sync before starting a long playthrough so saves survive phone upgrades.</li>
      <li><strong>Pair a controller (optional):</strong> Backbone One, Razer Kishi, Xbox, DualSense, and Nintendo Switch controllers connect automatically over Bluetooth or USB-C.</li>
    </ol>
    <p>Prefer zero file setup? Browse our <a href="{BASE}best-monster-tamers/">{m['n_tamers']} native iOS monster-taming RPGs</a> that install and play straight from the App Store.</p>
  </section>

  <section id="visuals">
    <h2>Official App Store Interface Previews</h2>
    {shots_html}
  </section>

  {faq_section(faqs)}
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}pokemon-emulators/",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        og_image="/assets/ios-games-like-pokemon/screens/delta.webp",
        main_html=main_html,
        extra_js=[f"/assets/{GAME}/catalog.js"],
        include_ad=True,
    )


def build_about(data, m, email):
    title = "About This iOS Games Like Pokémon Guide"
    desc = f"Editorial method, live US App Store verification across {m['n_total_catalog']} main catalog apps (plus {m['n_official']} official Pokémon apps), and independence notice for Megabonk.org."
    main_html = f"""
<header class="article-head" id="guide">
  <h1>About This iOS Games Like Pokémon Guide</h1>
  <p class="byline">Megabonk.org · Updated 23 Dec 2026</p>
</header>
<article class="prose">
  <section id="independence">
    <h2>Independent Player &amp; Buyer Resource</h2>
    <p>This section is an independent editorial catalog maintained by Megabonk.org. It is not affiliated with, endorsed by, or sponsored by Nintendo, The Pokémon Company, Apple Inc., Capcom, Raw Fury, TRAGsoft, Pawprint Studio, Scopely, or any listed developer.</p>
  </section>
  <section id="methodology">
    <h2>How App Store Listings Are Verified</h2>
    <p>Every game and emulator across our {m['n_total_catalog']} main catalog entries ({m['n_tamers']} monster-taming RPGs, {m['n_pogo']} walking games, and {m['n_emus']} official emulators) plus {m['n_official']} official Pokémon apps is checked against Apple's US iTunes lookup data as of 23 December 2026 for live price, rating, rating volume, version number, last update date, minimum iOS version, and App Store reported size (decimal MB derived from Apple's <code>fileSizeBytes</code> metadata). One-time unlock IAP prices, offline boundaries, and discontinuation notices are cross-checked against publisher notices and US App Store lookups.</p>
    <p>App Store prices, regional promotions, and compatibility can change at any time. Megabonk.org does not host, distribute, or link to copyrighted game ROMs or BIOS files.</p>
  </section>
  <section id="coverage">
    <h2>What This Section Covers</h2>
    <ul>
      <li><a href="{BASE}">Overview &amp; 2026 Discontinued Alerts</a></li>
      <li><a href="{BASE}best-monster-tamers/">Native iOS Monster-Taming RPG Database ({m['n_tamers']} games)</a></li>
      <li><a href="{BASE}free-offline/">Free, Offline &amp; Zero-Gacha Cost Audit</a></li>
      <li><a href="{BASE}games-like-pokemon-go/">iOS GPS &amp; Pedometer Games Like Pokémon GO ({m['n_pogo']} games)</a></li>
      <li><a href="{BASE}pokemon-emulators/">Official App Store Emulator Comparison ({m['n_emus']} apps)</a></li>
    </ul>
  </section>
  <section id="corrections">
    <h2>Corrections and Updates</h2>
    <p>Spot a price change, delisted app, or newly launched iOS monster tamer? Send details via our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>
  </section>
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}about/",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="other",
        og_image="/assets/ios-games-like-pokemon/promo/hero-1280.webp",
        main_html=main_html,
        include_ad=False,
    )


def build_contact(m, email):
    title = "Contact & Corrections for iOS Games Like Pokémon"
    desc = f"Report App Store price changes, delisted titles, or new iOS monster-taming releases for Megabonk.org's {m['n_total_catalog']}-app iOS Games Like Pokémon guide."
    main_html = f"""
<header class="article-head" id="guide">
  <h1>Contact &amp; Corrections</h1>
  <p class="byline">Megabonk.org · Updated 23 Dec 2026</p>
</header>
<article class="prose">
  <section id="email">
    <h2>Editorial Contact</h2>
    <p>Email our editorial desk directly at <strong><a href="mailto:{escape(email, quote=True)}">{escape(email)}</a></strong>.</p>
  </section>
  <section id="what-to-send">
    <h2>Helpful Reports to Include</h2>
    <ul>
      <li>App Store price drops, full-unlock IAP changes, or regional availability shifts.</li>
      <li>Apps delisted from the US App Store or Apple Arcade subscription changes.</li>
      <li>Newly released native iOS monster-taming RPGs, walking RPGs, or App Store emulators with their official App Store link.</li>
      <li>Broken filters, layout issues on iPhone/iPad, or iOS compatibility corrections.</li>
    </ul>
    <p>Please do not send personal Apple ID credentials, purchase receipts, or requests for copyrighted ROM downloads. For site-wide data and cookie practices, see our <a href="/privacy-policy#{GAME}">Privacy Policy section</a>.</p>
  </section>
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}contact/",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="other",
        og_image="/assets/ios-games-like-pokemon/promo/hero-1280.webp",
        main_html=main_html,
        include_ad=False,
    )


def build_404(m):
    title = "Page Not Found — iOS Games Like Pokémon"
    desc = "The requested page in the iOS Games Like Pokémon section could not be found."
    main_html = f"""
<header class="article-head" id="guide">
  <h1>Page Not Found (404)</h1>
  <div class="answer">
    <p>That page does not exist in our iOS Games Like Pokémon section. Jump directly to one of our {m['n_total_catalog']}-app live App Store databases below.</p>
  </div>
</header>
<article class="prose">
  <section id="routes">
    <h2>Available Guides in This Section</h2>
    <div class="pick-grid">
      <article class="pick-card"><h3><a href="{BASE}">Section Overview</a></h3><p>Top picks, 2026 delisted alerts, and official Pokémon iOS apps.</p></article>
      <article class="pick-card"><h3><a href="{BASE}best-monster-tamers/">{m['n_tamers']} Best Monster Tamers</a></h3><p>Filterable catalog of native iOS monster-catching RPGs.</p></article>
      <article class="pick-card"><h3><a href="{BASE}free-offline/">Free &amp; Offline Audit</a></h3><p>{m['n_offline_no_gacha']} full offline zero-gacha picks and true unlock costs.</p></article>
      <article class="pick-card"><h3><a href="{BASE}games-like-pokemon-go/">{m['n_pogo']} Games Like Pokémon GO</a></h3><p>Live GPS map games vs indoor Apple Health step RPGs.</p></article>
      <article class="pick-card"><h3><a href="{BASE}pokemon-emulators/">{m['n_emus']} Official iOS Emulators</a></h3><p>Delta vs Manic EMU vs RetroArch compatibility and setup.</p></article>
    </div>
  </section>
</article>
"""
    return render_shell(
        title=title,
        description=desc,
        canonical=f"{SITE}{BASE}404",
        body_class=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="other",
        og_image="/assets/ios-games-like-pokemon/promo/hero-1280.webp",
        main_html=main_html,
        include_ad=False,
        noindex=True,
    )


def sync_in_place_list(items, prefix_fn, new_entries):
    """Preserve original index of first existing entry (00 §0.2.9 in-place order)."""
    first_idx = None
    kept = []
    for idx, item in enumerate(items):
        if prefix_fn(item):
            if first_idx is None:
                first_idx = len(kept)
        else:
            kept.append(item)
    if first_idx is None:
        return kept + list(new_entries)
    return kept[:first_idx] + list(new_entries) + kept[first_idx:]


def build_discovery_card(data, m):
    w, h = image_dims(f"/assets/{GAME}/promo/hero-800.webp")
    return {
        "id": GAME,
        "name": "iOS Games Like Pokémon",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Monster Hunter Stories 3D town plaza on iOS with rider, Felyne companion, and top-right minimap",
        "summary": (
            f"Live US App Store databases: {m['n_tamers']} iOS monster tamers, {m['n_offline_no_gacha']} offline no-gacha picks, "
            f"{m['n_pogo']} GPS & step games like Pokémon GO, and {m['n_emus']} official emulators."
        ),
        "credit": "Official US App Store gameplay capture © Capcom / respective studios.",
        "action": "App Store guides",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": "https://apps.apple.com/us/app/monster-hunter-stories/id1339054344",
        "host": "iOS & iPadOS · US App Store",
        "original_image": f"/assets/{GAME}/promo/hero-800.webp",
    }


def patch_404_shell(h404: str, source_html: str) -> str:
    nav_d = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', source_html, re.S)
    nav_m = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', source_html, re.S)
    foot_m = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', source_html, re.S)
    if not (nav_d and nav_m and foot_m):
        raise RuntimeError("Could not extract shared nav/footer from about page for 404.html")
    h404, n1 = re.subn(r'<nav class="desktop-nav"[^>]*>.*?</nav>', nav_d.group(0).replace(' aria-current="page"', ""), h404, count=1, flags=re.S)
    h404, n2 = re.subn(r'<nav class="mobile-links"[^>]*>.*?</nav>', nav_m.group(0).replace(' aria-current="page"', ""), h404, count=1, flags=re.S)
    h404, n3 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', foot_m.group(0), h404, count=1, flags=re.S)
    if min(n1, n2, n3) < 1:
        raise RuntimeError("Failed to patch nav/footer into 404.html")
    return clean_html(h404)


def sync_shared_registries(rendered_pages, data):
    # 1. data/game-seo.json — register all 8 HTML files with exact visible FAQ questions
    seo_path = ROOT / "data/game-seo.json"
    seo_text, seo_eol = read_with_eol(seo_path)
    seo_cfg = json.loads(seo_text)
    section_entries = []
    for rel, html_text in rendered_pages:
        cands = list(game_seo.candidates(html_text))
        is_trust_or_404 = rel.endswith(("about/index.html", "contact/index.html", "404.html"))
        qs = [] if is_trust_or_404 else cands
        section_entries.append((rel, {"reviewed_candidates": cands, "questions": qs}))

    # Preserve key order in-place
    old_items = list(seo_cfg["pages"].items())
    new_items = sync_in_place_list(
        old_items,
        lambda kv: kv[0].startswith(f"{GAME}/"),
        section_entries,
    )
    seo_cfg["pages"] = dict(new_items)
    write_with_eol(seo_path, json.dumps(seo_cfg, indent=2, ensure_ascii=False) + "\n", seo_eol)

    # 2. pages_list.txt — 7 indexable URLs (exclude 404), in-place order
    pl_path = ROOT / "pages_list.txt"
    pl_text, pl_eol = read_with_eol(pl_path)
    pl_lines = [ln for ln in pl_text.splitlines() if ln.strip()]
    indexable_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}best-monster-tamers/",
        f"{SITE}{BASE}free-offline/",
        f"{SITE}{BASE}games-like-pokemon-go/",
        f"{SITE}{BASE}pokemon-emulators/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    pl_updated = sync_in_place_list(
        pl_lines,
        lambda ln: ln.startswith(f"{SITE}{BASE}"),
        indexable_urls,
    )
    write_with_eol(pl_path, "\n".join(pl_updated) + "\n", pl_eol)

    # 3. config/integrations.json — exact AdSense on 5 ordinary pages + local catalog.js on 4 interactive pages
    integ_path = ROOT / "config/integrations.json"
    integ_text, integ_eol = read_with_eol(integ_path)
    integ = json.loads(integ_text)
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/best-monster-tamers/index.html",
        f"{GAME}/free-offline/index.html",
        f"{GAME}/games-like-pokemon-go/index.html",
        f"{GAME}/pokemon-emulators/index.html",
    ]
    interactive_pages = [
        f"{GAME}/best-monster-tamers/index.html",
        f"{GAME}/free-offline/index.html",
        f"{GAME}/games-like-pokemon-go/index.html",
        f"{GAME}/pokemon-emulators/index.html",
    ]
    js_ver = asset_hash(f"/assets/{GAME}/catalog.js")
    rules = integ["integrations"]
    for rule in rules:
        if rule.get("id") in ("nitropay-stub", "nitropay-loader", "nitropay-units"):
            rule["include"] = sync_in_place_list(
                rule.get("include", []),
                lambda p: p.startswith(f"{GAME}/"),
                ordinary_pages,
            )
    catalog_rule = {
        "id": f"{GAME}-catalog",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-23 iOS Games Like Pokémon /yanjiu local App Store catalog search, filter, and sort script; no network or storage.",
        "include": list(interactive_pages),
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {"src": f"/assets/{GAME}/catalog.js?v={js_ver}"},
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    integ["integrations"] = sync_in_place_list(
        rules,
        lambda r: r.get("id") == f"{GAME}-catalog",
        [catalog_rule],
    )
    # Date-prefix guard on change_reference (00 §0.2.9 / v3.76 strict '<' AST guard)
    old_ref = str(integ.get("change_reference") or "")
    if not old_ref or old_ref[:10] < CHANGE_DATE:
        integ["change_reference"] = f"{CHANGE_DATE} iOS Games Like Pokémon GAME_HUB launch (5 ordinary AdSense + 4 local catalog.js)"
    write_with_eol(integ_path, json.dumps(integ, indent=2, ensure_ascii=False) + "\n", integ_eol)

    # 4. privacy-policy.html — add/update section anchor without touching protected TDK/H1/canonical
    priv_path = ROOT / "privacy-policy.html"
    priv_text, priv_eol = read_with_eol(priv_path)
    notice = (
        f'<h2 id="{GAME}">iOS Games Like Pokémon catalogs and local filters</h2>'
        f'<p>Updated 23 December 2026. The iOS Games Like Pokémon search boxes, offline and zero-gacha filters, '
        f'walking-game comparisons, and emulator tables run locally in your browser in memory only. Optional URL '
        f'parameters such as ?filter= or ?game= pre-select local table rows without storing personal data, writing '
        f'browser storage, or connecting to Apple ID or game accounts. Ordinary iOS Games Like Pokémon guide pages '
        f'inherit Megabonk.org\'s existing AdSense (<code>ca-pub-8830315294299920</code>) and site-wide Umami '
        f'services described above; section About, Contact, and 404 pages carry no advertising. External links to '
        f'apps.apple.com and pokemon.com open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(rf'<h2 id="{re.escape(GAME)}">.*?</h2><p>.*?</p>', re.S)
    if pat.search(priv_text):
        priv_new = pat.sub(notice, priv_text, count=1)
    else:
        if "</body>" not in priv_text:
            raise RuntimeError("privacy-policy.html missing </body> tag")
        priv_new = priv_text.replace("</body>", notice + "\n</body>", 1)
    write_with_eol(priv_path, priv_new, priv_eol)

    # 5. data/game-sections.json — one discovery card for the section
    gs_path = ROOT / "data/game-sections.json"
    gs_text, gs_eol = read_with_eol(gs_path)
    gs = json.loads(gs_text)
    m = compute_metrics(data)
    card = build_discovery_card(data, m)
    gs_new = sync_in_place_list(gs, lambda x: x.get("id") == GAME, [card])
    write_with_eol(gs_path, json.dumps(gs_new, indent=2, ensure_ascii=False) + "\n", gs_eol)


def render_all(data, email):
    m = compute_metrics(data)
    return [
        (f"{GAME}/index.html", build_hub(data, m)),
        (f"{GAME}/best-monster-tamers/index.html", build_monster_tamers(data, m)),
        (f"{GAME}/free-offline/index.html", build_free_offline(data, m)),
        (f"{GAME}/games-like-pokemon-go/index.html", build_pokemon_go_likes(data, m)),
        (f"{GAME}/pokemon-emulators/index.html", build_emulators(data, m)),
        (f"{GAME}/about/index.html", build_about(data, m, email)),
        (f"{GAME}/contact/index.html", build_contact(m, email)),
        (f"{GAME}/404.html", build_404(m)),
    ]


def build_manifest_dict(data, m):
    """Derive page manifest titles and footer labels dynamically from the single data source (B01)."""
    upd = data["updated"]
    return {
        "_note": "iOS Games Like Pokémon game-section page manifest (SOP v3.24-v3.72). Generated from data/ios-games-like-pokemon-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "iOS Games Like Pokémon",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "monster-tamers", "label": "Monster Tamers"},
            {"id": "free-offline", "label": "Free & Offline"},
            {"id": "pokemon-go-likes", "label": "Like Pokémon GO"},
            {"id": "emulators", "label": "iOS Emulators"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "best-monster-tamers",
            "free-offline",
            "games-like-pokemon-go",
            "pokemon-emulators",
        ],
        "integrations": {"all": ["nitropay-stub", "nitropay-loader", "nitropay-units"]},
        "footer": {
            "tagline": "Live-verified US App Store catalogs of iOS monster-taming RPGs, free offline no-gacha picks, GPS walking games like Pokémon GO, and App Store emulators.",
            "disclaimer": "Unofficial buyer and player guide by Megabonk.org. Not affiliated with Nintendo, The Pokémon Company, Apple, or any listed game studio.",
            "version": f"Updated {data['snapshot_label']} Live Check",
            "columns": [
                {
                    "label": "iOS Game Databases",
                    "sections": [],
                    "links": [
                        {"label": f"Best iOS Monster-Taming RPGs ({m['n_tamers']} Games)", "href": f"{BASE}best-monster-tamers/"},
                        {"label": f"Free & Offline No-Gacha ({m['n_offline_no_gacha']} Pure Picks)", "href": f"{BASE}free-offline/"},
                        {"label": f"iOS Games Like Pokémon GO ({m['n_pogo']} GPS & Step Picks)", "href": f"{BASE}games-like-pokemon-go/"},
                        {"label": f"Official App Store Pokémon Emulators ({m['n_emus']} Apps)", "href": f"{BASE}pokemon-emulators/"},
                    ],
                },
                {
                    "label": "Quick Checks & Alerts",
                    "sections": [],
                    "links": [
                        {"label": f"2026 Discontinued & Non-iOS Alerts ({m['n_alerts']})", "href": f"{BASE}#outdated-alerts"},
                        {"label": f"Official Pokémon iOS Apps Compared ({m['n_official']})", "href": f"{BASE}#official-pokemon"},
                        {"label": "Gen 1–7 & 3DS No-JIT Support Matrix", "href": f"{BASE}pokemon-emulators/#gen-matrix"},
                        {"label": "True Unlock Cost vs Free-to-Try Breakdown", "href": f"{BASE}free-offline/#cost-tiers"},
                    ],
                },
            ],
            "official": [
                {"label": "Apple App Store (US)", "href": "https://apps.apple.com/us/genre/ios-games/id6014"},
                {"label": "Pokémon Official Apps", "href": "https://www.pokemon.com/us/app"},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/#more-games"},
            ],
        },
        "pages": [
            {"slug": "", "title": f"iOS Games Like Pokémon: {m['n_tamers']} RPGs, Offline & Emulators", "section": "home", "updated": upd},
            {"slug": "best-monster-tamers", "title": f"{m['n_tamers']} Best iOS Monster-Taming Games Like Pokémon (2026 App Store)", "section": "monster-tamers", "footer": True, "updated": upd, "related": ["free-offline", "games-like-pokemon-go", "pokemon-emulators"]},
            {"slug": "free-offline", "title": f"Free & Offline iOS Games Like Pokémon: {m['n_offline_no_gacha']} No-Gacha Picks", "section": "free-offline", "footer": True, "updated": upd, "related": ["best-monster-tamers", "pokemon-emulators", "games-like-pokemon-go"]},
            {"slug": "games-like-pokemon-go", "title": f"{m['n_pogo']} Best iOS Games Like Pokémon GO: GPS, AR & Step RPGs", "section": "pokemon-go-likes", "footer": True, "updated": upd, "related": ["best-monster-tamers", "free-offline", "pokemon-emulators"]},
            {"slug": "pokemon-emulators", "title": f"Best Pokémon Emulator for iOS (2026): {m['n_emus']} App Store Apps", "section": "emulators", "footer": True, "updated": upd, "related": ["best-monster-tamers", "free-offline", "games-like-pokemon-go"]},
            {"slug": "about", "title": "About This iOS Games Like Pokémon Guide", "section": "about", "plain": True, "updated": upd},
            {"slug": "contact", "title": "Contact & Corrections for iOS Games Like Pokémon", "section": "about", "plain": True, "updated": upd},
        ],
    }


def build():
    data = load_data()
    email = load_contact_email()
    m = compute_metrics(data)
    # Write dynamically derived page manifest first (single source of truth, B01)
    manifest_path = ROOT / f"data/{GAME}-pages.json"
    manifest_path.write_bytes((json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    rendered = render_all(data, email)

    # Sync shared registries first so Pass 1 already has exact game-seo / integrations
    sync_shared_registries(rendered, data)

    # Pass 1: write pages so register_page.py can inject nav, crumbs, related tasks, footer
    for rel, html_text in rendered:
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        write_html(dst, html_text, encoding="utf-8")

    # Run register_page.py to inject manifest nav, crumbs, related tasks, footer, sitemap, content-dates
    rc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--sync-dates"],
        check=False,
    )
    if rc.returncode != 0:
        raise RuntimeError(f"register_page.py failed with exit code {rc.returncode}")

    # Inject manifest nav + footer into 404.html (not in manifest indexable pages)
    p404 = ROOT / f"{GAME}/404.html"
    about_html = (ROOT / f"{GAME}/about/index.html").read_text(encoding="utf-8")
    h404 = patch_404_shell(p404.read_text(encoding="utf-8"), about_html)
    p404.write_text(h404, encoding="utf-8", newline="\n")

    # Pass 2: re-run write_html on all 8 files so game_seo FAQPage JSON-LD aligns cleanly after crumbs
    for rel, _ in rendered:
        fp = ROOT / rel
        text = fp.read_text(encoding="utf-8")
        write_html(fp, text, encoding="utf-8")

    # Pass 3: refresh root index.html More games discovery section
    idx_path = ROOT / "index.html"
    write_html(idx_path, idx_path.read_text(encoding="utf-8"), encoding="utf-8")

    # Ensure register_page.py --check passes after final pass
    chk = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--check"],
        check=False,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"register_page.py --check failed with exit code {chk.returncode}")
    print(f"Built {GAME}: {len(rendered)} pages synced and verified.")


def self_test():
    """Verify dynamic counts under in-memory record deletion, JSON-LD safety, and anchor integrity."""
    data = load_data()
    email = load_contact_email()
    base_pages = dict(render_all(data, email))
    m0 = compute_metrics(data)

    # Check block-level dynamic counts on baseline
    def get_meta_desc(html_s):
        mo = re.search(r'<meta name="description" content="([^"]+)"', html_s)
        if not mo:
            raise RuntimeError("Missing meta description")
        return mo.group(1)

    def get_block(html_s, pattern, label):
        mo = re.search(pattern, html_s, re.S)
        if not mo:
            raise RuntimeError(f"Missing block: {label}")
        return mo.group(0)

    tamer_html = base_pages[f"{GAME}/best-monster-tamers/index.html"]
    if str(m0["n_tamers"]) not in get_meta_desc(tamer_html):
        raise RuntimeError("Meta description missing dynamic tamer count")
    if f"Showing {m0['n_tamers']} of {m0['n_tamers']}" not in get_block(tamer_html, r'data-role="status"[^>]*>.*?</p>', "status"):
        raise RuntimeError("Filter status missing dynamic tamer count")

    # In-memory mutation test: remove 1 full-offline zero-gacha tamer (coromon) & 1 pogo-like & 1 emulator
    mut = copy.deepcopy(data)
    mut["monster_tamers"] = [g for g in mut["monster_tamers"] if g["slug"] != "siralim-ultimate"]
    mut["pokemon_go_likes"] = [g for g in mut["pokemon_go_likes"] if g["slug"] != "walkr"]
    mut["emulators"] = [g for g in mut["emulators"] if g["slug"] != "provenance"]
    m1 = compute_metrics(mut)
    if m1["n_tamers"] != m0["n_tamers"] - 1 or m1["n_offline_no_gacha"] != m0["n_offline_no_gacha"] - 1:
        raise RuntimeError("Mutation setup invalid")
    mut_pages = dict(render_all(mut, email))

    # Block-level mutation assertions across Hub, Tamers, Free/Offline, PoGO, Emulators, About, 404
    mut_hub = mut_pages[f"{GAME}/index.html"]
    if f"{m1['n_tamers']} iOS monster tamers" not in get_meta_desc(mut_hub):
        raise RuntimeError("Hub meta description hardcoded tamer count")
    if f"{m1['n_offline_no_gacha']} offline no-gacha" not in get_meta_desc(mut_hub):
        raise RuntimeError("Hub meta description hardcoded offline-nogacha count")
    hub_faq = get_block(mut_hub, r'<section id="faq">.*?</section>', "hub faq")
    if f"Currently {m1['n_offline_no_gacha']} of our {m1['n_tamers']}" not in hub_faq:
        raise RuntimeError("Hub FAQ hardcoded dynamic counts")

    mut_tamers = mut_pages[f"{GAME}/best-monster-tamers/index.html"]
    if f"All ({m1['n_tamers']})" not in mut_tamers or f"All ({m0['n_tamers']})" in mut_tamers:
        raise RuntimeError("Tamers chip count did not update dynamically")
    if f"All {m1['n_tamers']} entries below" not in get_block(mut_tamers, r'<div class="answer">.*?</div>', "tamers answer"):
        raise RuntimeError("Tamers .answer hardcoded count")

    mut_free = mut_pages[f"{GAME}/free-offline/index.html"]
    if f"Offline + Zero Gacha ({m1['n_offline_no_gacha']})" not in mut_free:
        raise RuntimeError("Free/Offline chip did not update dynamically")
    if f"Out of {m1['n_tamers']} verified iOS titles" not in get_block(mut_free, r'<div class="answer">.*?</div>', "free answer"):
        raise RuntimeError("Free/Offline .answer hardcoded count")

    mut_pogo = mut_pages[f"{GAME}/games-like-pokemon-go/index.html"]
    if f"All ({m1['n_pogo']})" not in mut_pogo or f"All {m1['n_pogo']} apps are free" not in get_block(mut_pogo, r'<div class="answer">.*?</div>', "pogo answer"):
        raise RuntimeError("PoGO page hardcoded count")

    mut_emu = mut_pages[f"{GAME}/pokemon-emulators/index.html"]
    if f"All ({m1['n_emus']})" not in mut_emu or f"All {m1['n_emus']} apps below" not in get_block(mut_emu, r'<div class="answer">.*?</div>', "emu answer"):
        raise RuntimeError("Emulators page hardcoded count")

    mut_about = mut_pages[f"{GAME}/about/index.html"]
    if f"{m1['n_total_catalog']} main catalog entries ({m1['n_tamers']} monster-taming RPGs, {m1['n_pogo']} walking games, and {m1['n_emus']} official emulators)" not in mut_about:
        raise RuntimeError("About page hardcoded counts")

    mut_404 = mut_pages[f"{GAME}/404.html"]
    if f"{m1['n_total_catalog']}-app" not in mut_404 or f"{m1['n_tamers']} Best Monster Tamers" not in mut_404:
        raise RuntimeError("404 page hardcoded counts")

    # Verify FAQ name lists drop deleted entries dynamically (B01)
    if "Siralim Ultimate" in hub_faq:
        raise RuntimeError("Hub FAQ retained deleted game Siralim Ultimate")
    pogo_faq = get_block(mut_pogo, r'<section id="faq">.*?</section>', "pogo faq")
    if "Walkr" in pogo_faq:
        raise RuntimeError("PoGO FAQ retained deleted game Walkr")
    emu_faq = get_block(mut_emu, r'<section id="faq">.*?</section>', "emu faq")
    if "Provenance" in emu_faq:
        raise RuntimeError("Emulators FAQ retained deleted app Provenance")

    # Verify post-registration manifest, footer, breadcrumbs, and 404 inherited footer under mutation (B01)
    import register_page as reg_mod
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_tamers = reg_mod.apply_page(mut_tamers, mut_manifest, "best-monster-tamers")
    if f"({m1['n_tamers']} Games)" not in reg_tamers or f"({m0['n_tamers']} Games)" in reg_tamers:
        raise RuntimeError("Post-register footer retained stale monster-tamers count")
    if f"({m1['n_pogo']} GPS &amp; Step Picks)" not in reg_tamers or f"({m0['n_pogo']} GPS &amp; Step Picks)" in reg_tamers:
        raise RuntimeError("Post-register footer retained stale pogo count")
    if f"({m1['n_emus']} Apps)" not in reg_tamers or f"({m0['n_emus']} Apps)" in reg_tamers:
        raise RuntimeError("Post-register footer retained stale emulators count")
    if f"{m1['n_tamers']} Best iOS Monster-Taming Games" not in reg_tamers:
        raise RuntimeError("Post-register breadcrumb/title retained stale count")
    reg_about = reg_mod.apply_page(mut_about, mut_manifest, "about")
    patched_404 = patch_404_shell(mut_404, reg_about)
    foot_404 = get_block(patched_404, r'<footer class="site-footer"[^>]*>.*?</footer>', "404 footer")
    for want, stale in [
        (f"({m1['n_tamers']} Games)", f"({m0['n_tamers']} Games)"),
        (f"({m1['n_offline_no_gacha']} Pure Picks)", f"({m0['n_offline_no_gacha']} Pure Picks)"),
        (f"({m1['n_pogo']} GPS &amp; Step Picks)", f"({m0['n_pogo']} GPS &amp; Step Picks)"),
        (f"({m1['n_emus']} Apps)", f"({m0['n_emus']} Apps)"),
    ]:
        if want not in foot_404 or stale in foot_404:
            raise RuntimeError(f"404 inherited footer count mismatch: expected {want}, rejected {stale}")
    if "Siralim Ultimate" in mut_hub:
        raise RuntimeError("Hub retained deleted Siralim Ultimate in alerts/FAQ")
    disc_card = build_discovery_card(mut, m1)
    if (
        f"{m1['n_tamers']} iOS monster tamers, {m1['n_offline_no_gacha']} offline no-gacha picks, "
        f"{m1['n_pogo']} GPS & step games like Pokémon GO, and {m1['n_emus']} official emulators."
    ) not in disc_card["summary"]:
        raise RuntimeError("Actual build_discovery_card() summary failed mutation check")

    # Verify all in-page #fragment links target real IDs on baseline
    for rel, html_s in base_pages.items():
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            if frag not in ids:
                raise RuntimeError(f"Broken in-page fragment #{frag} in {rel}")

    print("SELF-TEST PASS: dynamic counts (incl. mutation + post-register footer/crumbs/FAQ names), block assertions, and fragment integrity verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
