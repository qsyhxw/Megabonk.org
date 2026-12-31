"""Build the Monster Games Like Pokémon GAME_HUB, 4 cross-platform databases, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Live Steam US API + Deck Compatibility + console verification snapshot (26 Dec 2026):
  data/monster-games-like-pokemon-data.json
- Page manifest: data/monster-games-like-pokemon-pages.json (derived & synced via scripts/register_page.py)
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
GAME = "monster-games-like-pokemon"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)
CHANGE_DATE = "2026-12-26"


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


def load_data():
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url: str, label: str) -> str:
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def sync_in_place_list(items, match_fn, replacements):
    out = []
    inserted = False
    for it in items:
        if match_fn(it):
            if not inserted:
                out.extend(replacements)
                inserted = True
        else:
            out.append(it)
    if not inserted:
        out.extend(replacements)
    return out


def compute_metrics(data: dict) -> dict:
    games = data["games"]
    browser = data["browser_games"]
    demos = [g for g in games if g["has_demo"]]
    free_steam = [g for g in games if g["is_free"]]
    new_2526 = [g for g in games if g["is_new_2526"]]
    deck_ver = [g for g in games if g["steam_deck"] == "Verified"]
    deck_play = [g for g in games if g["steam_deck"] == "Playable"]
    sw1 = [g for g in games if g["consoles"]["switch"]]
    sw2 = [g for g in games if g["consoles"]["switch2"]]
    ps5 = [g for g in games if g["consoles"]["ps5"]]
    xbox = [g for g in games if g["consoles"]["xbox"]]
    console_any = [g for g in games if any((g["consoles"]["switch"], g["consoles"]["switch2"], g["consoles"]["ps5"], g["consoles"]["xbox"]))]
    coop_any = [g for g in games if g["coop_mode"] in ("coop-campaign", "open-world-coop", "coop-dungeons", "local-coop")]
    coop_online = [g for g in games if g["steam_online_coop"]]
    pvp_only = [g for g in games if g["coop_mode"] == "pvp-only"]
    under_20 = [g for g in games if (not g["is_free"]) and g["base_price_usd"] <= 20.0]
    free_and_demo = free_steam + demos
    return {
        "n_steam": len(games),
        "n_browser": len(browser),
        "n_total": len(games) + len(browser),
        "n_demos": len(demos),
        "n_free_steam": len(free_steam),
        "n_free_demo": len(free_and_demo),
        "n_new_2526": len(new_2526),
        "n_deck_verified": len(deck_ver),
        "n_deck_playable": len(deck_play),
        "n_switch": len(sw1),
        "n_switch2": len(sw2),
        "n_console_any": len(console_any),
        "n_ps5": len(ps5),
        "n_xbox": len(xbox),
        "n_coop": len(coop_any),
        "n_coop_online": len(coop_online),
        "n_pvp_only": len(pvp_only),
        "n_under_20": len(under_20),
        "n_console_traps": len(data["console_traps"]),
        "n_mp_traps": len(data["multiplayer_traps"]),
        "top_rated": sorted(games, key=lambda g: (-(g["review_pct"] or 0), -g["review_count"], g["name"]))[:3],
        "free_steam_names": [g["name"] for g in free_steam],
        "coop_names": [g["name"] for g in coop_any],
    }


def render_head(
    *,
    title: str,
    desc: str,
    canonical: str,
    og_image: str,
    is_hub: bool = False,
    include_ads: bool = True,
    include_catalog_js: bool = False,
    robots: str = "",
) -> str:
    layout_v = asset_hash("/assets/guide-article-layout.css")
    theme_v = asset_hash(f"/assets/{GAME}/theme.css")
    css_links = (
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">'
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">'
    )
    if is_hub:
        hub_v = asset_hash(f"/assets/{GAME}/hub.css")
        css_links += f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">'
    js_tag = ""
    if include_catalog_js:
        js_v = asset_hash(f"/assets/{GAME}/catalog.js")
        js_tag = f'<script defer src="/assets/{GAME}/catalog.js?v={js_v}"></script>'
    robots_tag = f'<meta name="robots" content="{escape(robots)}">\n' if robots else ""
    ad_tag = AD + "\n" if include_ads else ""
    og_type = "website" if is_hub else "article"
    return (
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n"
        f'<meta name="description" content="{escape(desc, quote=True)}">\n'
        f"{robots_tag}"
        f'<link rel="canonical" href="{escape(canonical, quote=True)}">\n'
        f'<meta property="og:type" content="{og_type}">\n'
        f'<meta property="og:title" content="{escape(title, quote=True)}">\n'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">\n'
        f'<meta property="og:url" content="{escape(canonical, quote=True)}">\n'
        f'<meta property="og:image" content="{escape(og_image, quote=True)}">\n'
        '<link rel="icon" href="/favicon.ico">\n'
        f"{css_links}\n"
        f"{js_tag}\n"
        f"{ad_tag}"
        "</head>\n"
    )


def render_header() -> str:
    return (
        '<a class="skip" href="#main">Skip to content</a>\n'
        '<header class="top">\n'
        '  <div class="wrap">\n'
        f'    <a class="brand" href="{BASE}"><img src="/assets/{GAME}/logo.svg" width="36" height="36" alt="">'
        "<span>Monster Games Like Pokémon<small>Cross-Platform Tamer Atlas &amp; Databases</small></span></a>\n"
        '    <nav class="desktop-nav" aria-label="Main navigation"></nav>\n'
        '    <details class="mobile-nav">\n'
        "      <summary>Menu</summary>\n"
        '      <nav class="mobile-links" aria-label="Mobile navigation"></nav>\n'
        "    </details>\n"
        "  </div>\n"
        "</header>\n"
    )


def render_footer_placeholder() -> str:
    return '<footer class="site-footer" data-reg></footer>\n'


def render_faq_section(qa_list: list) -> str:
    items = []
    for q, a in qa_list:
        items.append(f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>')
    return (
        '<section class="atlas-section" id="faq">\n'
        "  <h2>Frequently Asked Questions</h2>\n"
        f'  <div class="faq-list">{"".join(items)}</div>\n'
        "</section>\n"
    )


def format_reviews(g: dict) -> str:
    pct = g.get("review_pct")
    cnt = g.get("review_count", 0)
    if pct is None:
        return "Unrated"
    return f"{int(round(pct))}% ({cnt:,})"


def deck_badge(deck: str) -> str:
    if deck == "Verified":
        return '<span class="badge badge-green">Deck Verified</span>'
    if deck == "Playable":
        return '<span class="badge badge-gold">Deck Playable</span>'
    if deck == "Unsupported":
        return '<span class="badge badge-terra">Deck Unsupported</span>'
    return '<span class="badge badge-slate">Deck Unknown</span>'


def platform_pills(g: dict) -> str:
    c = g["consoles"]
    out = ['<span class="badge badge-slate">PC</span>']
    if c["switch"]:
        out.append('<span class="badge badge-green">Switch</span>')
    elif c["switch2"]:
        out.append('<span class="badge badge-gold">Switch 2 Only</span>')
    if c["ps5"]:
        out.append('<span class="badge badge-slate">PS5</span>')
    if c["xbox"]:
        out.append('<span class="badge badge-slate">Xbox</span>')
    if c["mobile"]:
        out.append('<span class="badge badge-slate">Mobile</span>')
    return "".join(out)


def render_frame_figure(rel_800: str, rel_1280: str, alt_text: str) -> str:
    w, h = image_dims(rel_800)
    return (
        '<figure class="atlas-frame">'
        f'<img src="{rel_800}" srcset="{rel_800} 800w, {rel_1280} 1280w" '
        f'sizes="(max-width: 800px) calc(100vw - 28px), 800px" width="{w}" height="{h}" '
        f'loading="lazy" alt="{escape(alt_text, quote=True)}">'
        "</figure>\n"
    )


def build_hub(data: dict, m: dict) -> str:
    upd = data["meta"]["updated_human"]
    title = f"Monster Games Like Pokémon: {m['n_steam']} Steam & Console RPGs"
    desc = (
        f"Compare {m['n_steam']} Steam & console monster-taming games like Pokémon, "
        f"{m['n_demos']} official free demos, {m['n_coop']} co-op picks, and {m['n_browser']} free browser games."
    )
    by_slug = {g["slug"]: g for g in data["games"]}
    flagships = [
        ("cassette-beasts", "Best Overall Indie", f"{BASE}pc-steam/?game=cassette-beasts#game-cassette-beasts"),
        ("palworld", "Open-World Co-op", f"{BASE}multiplayer-coop/?game=palworld#game-palworld"),
        ("monster-hunter-stories-3", "2026 AAA Turn-Based", f"{BASE}nintendo-switch-consoles/?game=monster-hunter-stories-3#game-monster-hunter-stories-3"),
        ("aniimo", "2026 Free-to-Play", f"{BASE}free-browser/?game=aniimo#game-aniimo"),
    ]
    deck_cards = []
    for slug, role_lbl, href in flagships:
        g = by_slug.get(slug)
        if not g:
            continue
        deck_cards.append(
            f'<a class="mglp-flagship-card" href="{href}">'
            f'<img src="{g["icon"]}" width="280" height="131" loading="eager" alt="">'
            f'<strong>{escape(g["name"])}</strong>'
            f'<span class="mglp-flagship-sub">{escape(role_lbl)} · {escape(g["price_label"])} · {format_reviews(g)}</span>'
            "</a>"
        )

    # Preview top 6 verified games in a clean cross-platform comparison table
    preview_slugs = [
        "cassette-beasts",
        "palworld",
        "coromon",
        "digimon-story-time-stranger",
        "monster-hunter-stories-3",
        "temtem",
    ]
    preview_rows = []
    for slug in preview_slugs:
        g = by_slug.get(slug)
        if not g:
            continue
        demo_txt = "Free Demo" if g["has_demo"] else ("Free-to-Play" if g["is_free"] else "Paid Only")
        preview_rows.append(
            "<tr>"
            f'<td><div class="game-cell"><img class="game-thumb" src="{g["icon"]}" width="96" height="45" loading="lazy" alt="">'
            f'<div class="game-meta"><strong><a href="{BASE}pc-steam/?game={slug}#game-{slug}">{escape(g["name"])}</a></strong>'
            f'<span>{escape(g["style_label"])}</span></div></div></td>'
            f'<td>{platform_pills(g)}</td>'
            f'<td><strong>{escape(g["price_label"])}</strong><br><span class="badge badge-slate">{demo_txt}</span></td>'
            f'<td>{format_reviews(g)}<br>{deck_badge(g["steam_deck"])}</td>'
            f'<td>{escape(g["best_for"])}</td>'
            "</tr>"
        )

    hero_w, hero_h = image_dims(f"/assets/{GAME}/promo/hero-800.webp")
    free_list_str = ", ".join(m["free_steam_names"]) if m["free_steam_names"] else "listed free-to-play titles"
    qa_hub = [
        (
            "What are monster games like Pokémon called?",
            "Players and storefronts call this genre monster-taming or creature-collector RPGs. It spans classic turn-based 2D adventures like Coromon and Cassette Beasts, 3D JRPGs like Monster Hunter Stories 3 and Digimon Story Time Stranger, tactical roguelites like Aethermancer, and open-world survival games like Palworld.",
        ),
        (
            "What is the best monster game like Pokémon on PC and consoles right now?",
            f"Cassette Beasts ({format_reviews(by_slug['cassette-beasts']) if 'cassette-beasts' in by_slug else 'top-rated'}) is the best all-around indie turn-based alternative, Palworld leads open-world survival co-op, and Digimon Story Time Stranger plus Monster Hunter Stories 3 anchor the 2025-2026 high-budget JRPG tier across our {m['n_steam']} Steam-verified titles.",
        ),
        (
            "Which monster games like Pokémon are truly free to play?",
            f"On Steam, {m['n_free_steam']} tracked titles are free-to-play ({free_list_str}), while {m['n_demos']} paid games offer official Steam free demos. For instant browser play with zero downloads, our Free & Browser catalog links {m['n_browser']} dedicated Megabonk.org guides pointing to each browser game's official host or verified play page.",
        ),
        (
            "Are Palworld or Monster Hunter Stories 3 on the original Nintendo Switch?",
            "No. Palworld 1.0 runs on PC, PS5, and Xbox with no Nintendo Switch or Switch 2 release, and Monster Hunter Stories 3: Twisted Reflection launches on Nintendo Switch 2, PC, PS5, and Xbox Series X|S rather than Switch 1. Original Switch owners can play Monster Hunter Stories 2, Coromon, Cassette Beasts, and Digimon Story Time Stranger.",
        ),
        (
            "Which monster games like Pokémon support co-op multiplayer?",
            f"Across our {m['n_steam']} tracked Steam titles, {m['n_coop']} support cooperative play across distinct modes: Temtem offers a full 2-player online co-op story campaign; Palworld and Aniimo feature open-world online co-op; Monster Hunter Stories 2, Temtem: Swarm, and Chronomon offer online co-op quests or runs ({m['n_coop_online']} total carry Steam's Online Co-op tag); and Cassette Beasts pairs local split-screen co-op with online Rogue Fusion raid lobbies.",
        ),
        (
            "Where can I find iOS App Store games like Pokémon?",
            "Megabonk.org maintains a dedicated iOS Games Like Pokémon hub with US App Store pricing, offline no-gacha picks, walking alternatives to Pokémon GO, and official App Store emulators so mobile and PC/console recommendations never get mixed together.",
        ),
    ]

    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-hub" data-format="hub">\n'
        + render_header()
        + '<main class="hub-main" id="main">\n'
        + '<section class="mglp-hero-band">\n'
        + '  <div class="mglp-hero-inner">\n'
        + '    <div class="mglp-hero-copy">\n'
        + f'      <p class="mglp-hero-status"><span>Unofficial Cross-Platform Atlas</span> · <span>Steam &amp; Console Live Check</span> · <span class="mglp-date">Updated {upd}</span></p>\n'
        + "      <h1>Monster Games Like Pokémon Guide &amp; Cross-Platform Database</h1>\n"
        + f'      <p class="mglp-hero-lead">Skip recycled listicles with broken platform tags. Compare {m["n_steam"]} live-verified Steam &amp; console monster tamers, {m["n_demos"]} official free demos, {m["n_coop"]} real co-op games, and {m["n_browser"]} free browser picks in filterable tables.</p>\n'
        + '      <div class="mglp-hero-ctas">\n'
        + f'        <a class="mglp-btn-primary" href="{BASE}pc-steam/">Filter All {m["n_steam"]} PC &amp; Steam Games</a>\n'
        + f'        <a class="mglp-btn-secondary" href="{BASE}nintendo-switch-consoles/">Switch, Switch 2, PS5 &amp; Xbox</a>\n'
        + "      </div>\n"
        + '      <nav class="mglp-quick-jump" aria-label="Quick filters">\n'
        + f'        <a href="{BASE}pc-steam/?filter=new-2526#catalog">2025-26 Launches ({m["n_new_2526"]})</a>\n'
        + f'        <a href="{BASE}pc-steam/?filter=deck-verified#catalog">Deck Verified ({m["n_deck_verified"]})</a>\n'
        + f'        <a href="{BASE}free-browser/">Free &amp; Browser ({m["n_free_steam"] + m["n_browser"]})</a>\n'
        + f'        <a href="{BASE}multiplayer-coop/?filter=coop-online#catalog">Steam Online Co-op ({m["n_coop_online"]})</a>\n'
        + "      </nav>\n"
        + "    </div>\n"
        + f'    <div class="mglp-flagship-deck" data-hub-entries aria-label="Flagship monster games like Pokémon">{"".join(deck_cards)}</div>\n'
        + "  </div>\n"
        + "</section>\n"
        + '<div class="mglp-wrap">\n'
        + '  <div class="mglp-stat-strip" aria-label="Database coverage">\n'
        + f'    <div class="mglp-stat-box"><strong>{m["n_steam"]} Steam RPGs</strong><span>Live US prices, reviews &amp; Deck tiers</span></div>\n'
        + f'    <div class="mglp-stat-box"><strong>{m["n_console_any"]} Console RPGs</strong><span>{m["n_switch"]} Switch 1 · {m["n_switch2"]} Switch 2 · {m["n_ps5"]} PS5 · {m["n_xbox"]} Xbox</span></div>\n'
        + f'    <div class="mglp-stat-box"><strong>{m["n_demos"]} Free Demos</strong><span>Plus {m["n_free_steam"]} Steam F2P &amp; {m["n_browser"]} browser games</span></div>\n'
        + f'    <div class="mglp-stat-box"><strong>{m["n_coop"]} Co-op Picks</strong><span>Separated from {m["n_pvp_only"]} PvP-only titles</span></div>\n'
        + "  </div>\n"
        + '  <section class="atlas-section" id="guides" data-hub-entries>\n'
        + "    <h2>Choose Your Platform &amp; Play Style</h2>\n"
        + '    <div class="mglp-routes-layout">\n'
        + f'      <a class="mglp-route-feature" href="{BASE}pc-steam/">\n'
        + f'        <img class="mglp-route-feature-img" src="/assets/{GAME}/promo/hero-800.webp" srcset="/assets/{GAME}/promo/hero-800.webp 800w, /assets/{GAME}/promo/hero-1280.webp 1280w" sizes="(max-width: 960px) 100vw, 620px" width="{hero_w}" height="{hero_h}" loading="eager" alt="Cassette Beasts 2v2 turn-based battle showing transformed monster companions and the cassette recorder command deck">\n'
        + '        <div class="mglp-route-feature-body">\n'
        + f'          <h3>{m["n_steam"]} Best PC &amp; Steam Monster Games (Full Filterable Database)</h3>\n'
        + f'          <p>Search and sort all {m["n_steam"]} verified Steam creature collectors — including {m["n_new_2526"]} recent 2025-2026 launches like Monster Hunter Stories 3, Digimon Story Time Stranger, Aniimo, Aethermancer, and LumenTale — by rating, price, Deck compatibility, and free demo.</p>\n'
        + f'          <span class="mglp-route-cta">Open the {m["n_steam"]}-game Steam database →</span>\n'
        + "        </div>\n"
        + "      </a>\n"
        + '      <div class="mglp-route-stack">\n'
        + f'        <a class="mglp-route-row" href="{BASE}nintendo-switch-consoles/">\n'
        + f'          <img src="/assets/{GAME}/icons/coromon.webp" width="108" height="51" loading="lazy" alt="">\n'
        + '          <div class="mglp-route-row-text">\n'
        + f'            <h3>Nintendo Switch, Switch 2, PS5 &amp; Xbox Matrix ({m["n_console_any"]} Console Games)</h3>\n'
        + f'            <p>Exact console availability plus {m["n_console_traps"]} platform trap alerts (Palworld skipping Switch, MHS3 targeting Switch 2).</p>\n'
        + "          </div>\n"
        + "        </a>\n"
        + f'        <a class="mglp-route-row" href="{BASE}free-browser/">\n'
        + f'          <img src="/assets/{GAME}/icons/aniimo.webp" width="108" height="51" loading="lazy" alt="">\n'
        + '          <div class="mglp-route-row-text">\n'
        + f'            <h3>Free &amp; Browser Monster Games ({m["n_free_steam"]} F2P + {m["n_browser"]} Browser + {m["n_demos"]} Demos)</h3>\n'
        + "            <p>Separates true Steam free-to-play titles, zero-download browser games, and paid games with official free Steam demos.</p>\n"
        + "          </div>\n"
        + "        </a>\n"
        + f'        <a class="mglp-route-row" href="{BASE}multiplayer-coop/">\n'
        + f'          <img src="/assets/{GAME}/icons/temtem.webp" width="108" height="51" loading="lazy" alt="">\n'
        + '          <div class="mglp-route-row-text">\n'
        + f'            <h3>Multiplayer &amp; Co-op Monster Games ({m["n_coop"]} Co-op vs {m["n_pvp_only"]} PvP-Only)</h3>\n'
        + "            <p>Verified against official Steam multiplayer tags so you never buy a PvP-only or single-player game expecting story co-op.</p>\n"
        + "          </div>\n"
        + "        </a>\n"
        + "      </div>\n"
        + "    </div>\n"
        + '    <div class="mglp-subroutes">\n'
        + f'      <a class="mglp-route-row" href="{BASE}nintendo-switch-consoles/#console-traps">\n'
        + f'        <img src="/assets/{GAME}/icons/palworld.webp" width="108" height="51" loading="lazy" alt="">\n'
        + '        <div class="mglp-route-row-text">\n'
        + f'          <h3>2026 Console &amp; Co-op Trap Alerts ({m["n_console_traps"]} Platform Checks)</h3>\n'
        + "          <p>Why Palworld misses Switch, MHS3 is Switch 2 &amp; Single-player on Steam, and Siralim Ultimate skips PS5/Xbox.</p>\n"
        + "        </div>\n"
        + "      </a>\n"
        + '      <a class="mglp-route-row" href="/ios-games-like-pokemon/">\n'
        + f'        <img src="/assets/{GAME}/icons/evocreo-2.webp" width="108" height="51" loading="lazy" alt="">\n'
        + '        <div class="mglp-route-row-text">\n'
        + "          <h3>iPhone &amp; iPad Players: Open Our iOS App Store Hub</h3>\n"
        + "          <p>Dedicated App Store database covering 18 native iOS monster tamers, 9 offline no-gacha games, and 5 iOS emulators.</p>\n"
        + "        </div>\n"
        + "      </a>\n"
        + "    </div>\n"
        + "  </section>\n"
        + '  <section class="atlas-section" id="top-picks">\n'
        + "    <h2>Quick Cross-Platform Top Picks</h2>\n"
        + '    <div class="table-wrap" role="region" aria-label="Cross-platform top picks comparison" tabindex="0">\n'
        + '      <table class="atlas-table">\n'
        + "        <thead><tr><th>Game &amp; Style</th><th>Platforms</th><th>US Base Price</th><th>Steam Reviews (26 Dec EN) &amp; Deck</th><th>Best For</th></tr></thead>\n"
        + f'        <tbody>{"".join(preview_rows)}</tbody>\n'
        + "      </table>\n"
        + "    </div>\n"
        + "  </section>\n"
        + '  <section class="atlas-section" id="latest-updates">\n'
        + "    <h2>Latest Database Updates</h2>\n"
        + '    <div class="mglp-updates-list">\n'
        + f'      <div class="mglp-update-item"><time datetime="{data["meta"]["updated"]}">{upd}</time><a href="{BASE}pc-steam/">Steam API 2026 Full Snapshot</a><p>Synced US base prices, review scores, Deck tiers, and {m["n_demos"]} official demo AppIDs across {m["n_steam"]} games.</p></div>\n'
        + f'      <div class="mglp-update-item"><time datetime="{data["meta"]["updated"]}">{upd}</time><a href="{BASE}nintendo-switch-consoles/">Switch 2 &amp; Console Matrix</a><p>Added Monster Hunter Stories 3 (Switch 2), Digimon Story Time Stranger (Jul 2026 Switch), and MHS2 Xbox.</p></div>\n'
        + f'      <div class="mglp-update-item"><time datetime="{data["meta"]["updated"]}">{upd}</time><a href="{BASE}free-browser/">Free-to-Play &amp; Browser Hub</a><p>Split Aniimo &amp; Miscrits F2P Steam launches from {m["n_browser"]} browser games and {m["n_demos"]} paid game demos.</p></div>\n'
        + "    </div>\n"
        + "  </section>\n"
        + render_faq_section(qa_hub)
        + "</div>\n"
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}",
        og_image=f"{SITE}/assets/{GAME}/promo/hero-1280.webp",
        is_hub=True,
        include_ads=True,
        include_catalog_js=False,
    )
    return clean_html(head + body)


def build_pc_steam(data: dict, m: dict) -> str:
    upd = data["meta"]["updated_human"]
    title = f"{m['n_steam']} Best Monster Games Like Pokémon on PC & Steam (2026)"
    desc = (
        f"Filter {m['n_steam']} Steam monster-taming games by rating, US price, Steam Deck status "
        f"({m['n_deck_verified']} Verified), {m['n_new_2526']} 2025-2026 releases, and {m['n_demos']} official free demos."
    )
    rows = []
    for g in sorted(data["games"], key=lambda x: (-(x["review_pct"] or 0), -x["review_count"], x["name"])):
        tags = [g["style"]]
        if g["is_new_2526"]:
            tags.append("new-2526")
        if g["steam_deck"] == "Verified":
            tags.append("deck-verified")
        if g["has_demo"]:
            tags.append("has-demo")
        if g["is_free"] or g["base_price_usd"] <= 20.0:
            tags.append("under-20")
        demo_badge = '<span class="badge badge-gold">Free Demo</span>' if g["has_demo"] else ""
        new_badge = '<span class="badge badge-terra">2025-26</span>' if g["is_new_2526"] else ""
        os_txt = " / ".join(p.title() for p in g["os_platforms"]) or "Windows"
        rows.append(
            f'<tr id="game-{g["slug"]}" data-slug="{g["slug"]}" data-name="{escape(g["name"], quote=True)}" '
            f'data-rating="{g["review_pct"] or 0}" data-reviews="{g["review_count"]}" '
            f'data-price="{g["base_price_usd"]}" data-year="{g["year"]}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell"><img class="game-thumb" src="{g["icon"]}" width="96" height="45" loading="lazy" alt="">'
            f'<div class="game-meta"><strong>{escape(g["name"])}</strong>'
            f'<span>{escape(g["style_label"])} · {escape(g["release_date"])}</span>'
            f'<div>{new_badge}{demo_badge}</div></div></div></td>'
            f'<td><strong>{escape(g["price_label"])}</strong><br><span class="badge badge-slate">{escape(os_txt)}</span></td>'
            f'<td><strong>{format_reviews(g)}</strong></td>'
            f'<td>{deck_badge(g["steam_deck"])}</td>'
            f'<td>{escape(g["pitch"])}</td>'
            "</tr>"
        )

    qa = [
        (
            "Which Steam monster game like Pokémon has the highest user review score?",
            f"As of {upd}, Beastieball leads the Steam catalog at 97% positive reviews, followed closely by Palworld (95% across 192,404 reviews), Cassette Beasts (95%), Shin Megami Tensei V: Vengeance (94%), and Yaoling: Mythical Journey (94%).",
        ),
        (
            "Which Pokémon-like games on Steam are Steam Deck Verified?",
            f"{m['n_deck_verified']} of our {m['n_steam']} tracked Steam titles hold Valve's Steam Deck Verified badge — including Cassette Beasts, Palworld, Coromon, Monster Sanctuary, Monster Hunter Stories 3, Digimon Story Time Stranger, Aniimo, Aethermancer, and Beastieball. Digimon Story Cyber Sleuth is marked Unsupported on Deck.",
        ),
        (
            "Which paid Steam monster tamers let you try a free demo first?",
            f"Steam currently lists official free playable demos for {m['n_demos']} games in this catalog, including Monster Hunter Stories 3, Digimon Story Time Stranger, Shin Megami Tensei V: Vengeance, Aethermancer, Beastieball, Monster Sanctuary, EvoCreo 2, and Monster Crown: Sin Eater.",
        ),
        (
            "What are the best new monster-taming games released in 2025 and 2026?",
            f"All {m['n_new_2526']} Steam 2025-2026 release milestones (including 1.0 launches like Palworld 1.0 and Yaoling plus Early Access debuts like Aethermancer and Chronomon) are filterable above alongside Monster Hunter Stories 3, Digimon Story Time Stranger, Aniimo, LumenTale, EvoCreo 2, and Monster Crown: Sin Eater.",
        ),
    ]

    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide" data-format="database">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + f'  <h1>{m["n_steam"]} Best Monster Games Like Pokémon on PC &amp; Steam</h1>\n'
        + f'  <p class="meta-line">Megabonk.org · Updated {upd} · Steam US Storefront &amp; Deck API</p>\n'
        + '  <div class="answer-box"><p>'
        + f'Start with <strong>Cassette Beasts</strong> (95%, Deck Verified) for classic turn-based fusion, '
        + f'<strong>Palworld</strong> (95%, 1.0 Jul 2026) for 3D survival co-op, or <strong>Beastieball</strong> (97%, free demo) '
        + f'for tactical innovation. All {m["n_steam"]} PC monster tamers below carry live US base prices, review counts, '
        + f'{m["n_deck_verified"]} Steam Deck Verified badges, and {m["n_demos"]} official demo tags.'
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section" id="catalog" data-atlas-catalog data-noun="verified Steam monster games">\n'
        + "  <h2>Interactive PC &amp; Steam Monster-Taming Database</h2>\n"
        + '  <div class="filter-panel">\n'
        + '    <div class="filter-row">\n'
        + '      <div class="filter-field"><label for="pc-search">Search game, style, or mechanic</label><input id="pc-search" type="search" data-role="search" placeholder="e.g. fusion, demo, Deck, Digimon, survival"></div>\n'
        + '      <div class="filter-field"><label for="pc-sort">Sort catalog</label><select id="pc-sort" data-role="sort" data-default-sort="rating-desc">'
        + '<option value="rating-desc">Highest Steam Rating</option>'
        + '<option value="reviews-desc">Most Reviewed</option>'
        + '<option value="price-asc">Lowest US Base Price</option>'
        + '<option value="year-desc">Newest Release Year</option>'
        + '<option value="name-asc">Title (A-Z)</option>'
        + "</select></div>\n"
        + "    </div>\n"
        + '    <div class="filter-chips" role="group" aria-label="Filter Steam catalog">\n'
        + f'      <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m["n_steam"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="new-2526" aria-pressed="false">2025-26 Steam Releases ({m["n_new_2526"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="deck-verified" aria-pressed="false">Deck Verified ({m["n_deck_verified"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="has-demo" aria-pressed="false">Free Demo ({m["n_demos"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="under-20" aria-pressed="false">Free or Under $20 ({m["n_under_20"] + m["n_free_steam"]})</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="classic-rpg" aria-pressed="false">Classic RPG</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="roguelite-metroidvania" aria-pressed="false">Roguelite / Hybrid</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="tactical-jrpg" aria-pressed="false">Big-Budget &amp; Tactical JRPG</button>\n'
        + '      <button type="button" class="reset-btn" data-role="reset">Reset</button>\n'
        + "    </div>\n"
        + f'    <p class="filter-status" data-role="status" aria-live="polite">Showing {m["n_steam"]} of {m["n_steam"]} verified Steam monster games.</p>\n'
        + "  </div>\n"
        + '  <div class="table-wrap" role="region" aria-label="PC and Steam monster games table" tabindex="0">\n'
        + '    <table class="atlas-table">\n'
        + "      <thead><tr><th>Game &amp; Release</th><th>US Base Price &amp; OS</th><th>Steam Reviews (26 Dec EN)</th><th>Steam Deck</th><th>Why Play It</th></tr></thead>\n"
        + f'      <tbody>{"".join(rows)}<tr class="empty-row" hidden><td colspan="5">No games match your current search or filter. Click Reset to view all {m["n_steam"]} Steam entries.</td></tr></tbody>\n'
        + "    </table>\n"
        + "  </div>\n"
        + "</section>\n"
        + render_frame_figure(
            f"/assets/{GAME}/frames/pc-steam-800.webp",
            f"/assets/{GAME}/frames/pc-steam-1280.webp",
            "Monster Hunter Stories 3: Twisted Reflection gameplay showing a winged Rathalos flying above a lakeside castle city",
        )
        + '<section class="atlas-section" id="buying-guide">\n'
        + "  <h2>How to Pick Your Next PC Monster Tamer</h2>\n"
        + '  <div class="card-grid">\n'
        + '    <div class="info-card"><h3>Classic GBA/DS Turn-Based Feel</h3><p>Choose <strong>Coromon</strong> ($19.99), <strong>Nexomon: Extinction</strong> ($19.99), <strong>EvoCreo 2</strong> ($19.99, free demo), or <strong>LumenTale: Memories of Trey</strong> ($24.99) if you want structured routes, elemental weaknesses, and traditional party rosters.</p></div>\n'
        + '    <div class="info-card"><h3>Deep Buildcraft &amp; Replayability</h3><p>Pick <strong>Monster Sanctuary</strong> (3v3 skill trees, free demo), <strong>Aethermancer</strong> (roguelite reincarnation, free demo), or <strong>Siralim Ultimate</strong> (1,200+ fusable creatures) when theorycrafting matters more than story cutscenes.</p></div>\n'
        + '    <div class="info-card"><h3>2025-2026 AAA Presentation</h3><p>Try the official Steam demos for <strong>Digimon Story Time Stranger</strong> (93%, 8,436 reviews) and <strong>Monster Hunter Stories 3: Twisted Reflection</strong> before committing $69.99, or jump into <strong>Aniimo</strong> for free.</p></div>\n'
        + f'    <div class="info-card"><h3>Official Storefront &amp; Console Check</h3><p>Base prices reflect standard US Steam list prices (Steam seasonal sales frequently drop indie titles to $3-$10). Browse live discounts on the {ext("https://store.steampowered.com/tags/en/Creature%20Collector/", "Steam Creature Collector catalog")}, or check <a href="{BASE}nintendo-switch-consoles/">Switch &amp; Console availability</a>.</p></div>\n'
        + "  </div>\n"
        + '  <p>Looking for a cozy life-sim break alongside farming-hybrid monster tamers like Moonstone Island, Ooblets, and Chronomon? If you also enjoy Heartopia, our companion <a href="https://heartopia.life/">Heartopia Guide</a> covers beginner tips, unlock routes, and reference tables.</p>\n'
        + "</section>\n"
        + render_faq_section(qa)
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}pc-steam/",
        og_image=f"{SITE}/assets/{GAME}/frames/pc-steam-1280.webp",
        include_ads=True,
        include_catalog_js=True,
    )
    return clean_html(head + body)


def build_consoles(data: dict, m: dict) -> str:
    upd = data["meta"]["updated_human"]
    title = f"Switch, Switch 2, PS5 & Xbox Monster Games ({m['n_console_any']} Picks)"
    desc = (
        f"Verified console matrix for {m['n_steam']} monster games ({m['n_console_any']} on consoles): {m['n_switch']} Switch 1, "
        f"{m['n_switch2']} Switch 2, {m['n_ps5']} PS5, {m['n_xbox']} Xbox, plus {m['n_console_traps']} trap alerts."
    )
    rows = []
    for g in sorted(data["games"], key=lambda x: (-(int(x["consoles"]["switch2"]) + int(x["consoles"]["ps5"]) + int(x["consoles"]["xbox"])), -(x["review_pct"] or 0), x["name"])):
        c = g["consoles"]
        tags = []
        if c["switch"]:
            tags.append("switch")
        if c["switch2"]:
            tags.append("switch2")
        if c["ps5"]:
            tags.append("ps5")
        if c["xbox"]:
            tags.append("xbox")
        if not any((c["switch"], c["switch2"], c["ps5"], c["xbox"])):
            tags.append("pc-only")
        if g["has_demo"]:
            tags.append("has-demo")
        sw_cell = "Switch 1 &amp; 2" if c["switch"] else ("Switch 2 Only" if c["switch2"] else "No Switch")
        ps_cell = "Yes" if c["ps5"] else "No"
        xb_cell = "Yes" if c["xbox"] else "No"
        rows.append(
            f'<tr id="game-{g["slug"]}" data-slug="{g["slug"]}" data-name="{escape(g["name"], quote=True)}" '
            f'data-rating="{g["review_pct"] or 0}" data-reviews="{g["review_count"]}" '
            f'data-price="{g["base_price_usd"]}" data-year="{g["year"]}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell"><img class="game-thumb" src="{g["icon"]}" width="96" height="45" loading="lazy" alt="">'
            f'<div class="game-meta"><strong>{escape(g["name"])}</strong>'
            f'<span>{escape(g["style_label"])} · {escape(g["price_label"])}</span></div></div></td>'
            f'<td><span class="badge {"badge-green" if c["switch"] else ("badge-gold" if c["switch2"] else "badge-terra")}">{sw_cell}</span></td>'
            f'<td><span class="badge {"badge-green" if c["ps5"] else "badge-slate"}">{ps_cell}</span></td>'
            f'<td><span class="badge {"badge-green" if c["xbox"] else "badge-slate"}">{xb_cell}</span></td>'
            f'<td>{escape(g["console_note"])}</td>'
            "</tr>"
        )

    traps_html = "".join(
        f'<div class="info-card alert-card"><h3>{escape(t["title"])}</h3><p>{escape(t["detail"])}</p></div>'
        for t in data["console_traps"]
    )
    qa = [
        (
            "What are the best monster games like Pokémon on Nintendo Switch 1?",
            f"All {m['n_switch']} Switch 1 titles are filterable above, led by Cassette Beasts, Coromon, Monster Sanctuary, Monster Hunter Stories 2, Digimon Story Time Stranger (Jul 2026 Switch port), Shin Megami Tensei V: Vengeance, Nexomon: Extinction, Siralim Ultimate, and LumenTale (May 2026).",
        ),
        (
            "Which new monster-taming games target Nintendo Switch 2?",
            f"Nintendo Switch 2 runs all {m['n_switch']} Switch 1 catalog entries (including Digimon Story Time Stranger, which ships dedicated Switch 1 and Switch 2 editions counted once) plus Switch 2-only console entry Monster Hunter Stories 3: Twisted Reflection (Mar 2026), totaling {m['n_switch2']} playable Switch 2 titles.",
        ),
        (
            "What are the best monster-catching games on PS5 and Xbox Series X|S?",
            f"PS5 hosts {m['n_ps5']} verified entries and Xbox hosts {m['n_xbox']}, led by Palworld, Aniimo (Free-to-Play), Monster Hunter Stories 2 & 3, Digimon Story Time Stranger, Shin Megami Tensei V: Vengeance, Temtem, Monster Sanctuary, Nexomon: Extinction, and Monster Crown: Sin Eater. Cassette Beasts and Ooblets also run on Xbox (skipping PS5), while Digimon Story Cyber Sleuth: Complete Edition is Switch/PC only.",
        ),
        (
            "Is Temtem: Swarm available on Nintendo Switch yet?",
            "As of December 26, 2026, Temtem: Swarm is out on PC (Steam) and PlayStation 5, while its Nintendo Switch release is scheduled for January 21, 2027 (Crema has confirmed Switch cross-platform co-op support).",
        ),
    ]

    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide" data-format="database">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + f'  <h1>Monster Games Like Pokémon on Switch, Switch 2, PS5 &amp; Xbox</h1>\n'
        + f'  <p class="meta-line">Megabonk.org · Updated {upd} · Verified Console &amp; Publisher Matrix</p>\n'
        + '  <div class="answer-box"><p>'
        + f'Out of {m["n_steam"]} major monster-taming titles, <strong>{m["n_console_any"]} ship on consoles</strong>: '
        + f'<strong>{m["n_switch"]} on Nintendo Switch 1</strong>, <strong>{m["n_switch2"]} on Switch 2</strong> (adding Monster Hunter Stories 3), '
        + f'<strong>{m["n_ps5"]} on PS5</strong>, and <strong>{m["n_xbox"]} on Xbox</strong>. Use the hardware chips below to avoid PC-only or single-console traps.'
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section" id="catalog" data-atlas-catalog data-noun="tracked cross-platform games">\n'
        + "  <h2>Interactive Console Compatibility Matrix</h2>\n"
        + '  <div class="filter-panel">\n'
        + '    <div class="filter-row">\n'
        + '      <div class="filter-field"><label for="con-search">Search game or console note</label><input id="con-search" type="search" data-role="search" placeholder="e.g. Switch 2, PS5, Xbox, Coromon, Palworld"></div>\n'
        + '      <div class="filter-field"><label for="con-sort">Sort table</label><select id="con-sort" data-role="sort" data-default-sort="rating-desc">'
        + '<option value="rating-desc">Highest Steam Rating</option>'
        + '<option value="year-desc">Newest Release Year</option>'
        + '<option value="price-asc">Lowest Base Price</option>'
        + '<option value="name-asc">Title (A-Z)</option>'
        + "</select></div>\n"
        + "    </div>\n"
        + '    <div class="filter-chips" role="group" aria-label="Filter by console">\n'
        + f'      <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m["n_steam"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="switch" aria-pressed="false">Switch 1 ({m["n_switch"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="switch2" aria-pressed="false">Switch 2 ({m["n_switch2"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="ps5" aria-pressed="false">PS5 ({m["n_ps5"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="xbox" aria-pressed="false">Xbox ({m["n_xbox"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="has-demo" aria-pressed="false">Steam Demo ({m["n_demos"]})</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="pc-only" aria-pressed="false">PC / Mobile Only</button>\n'
        + '      <button type="button" class="reset-btn" data-role="reset">Reset</button>\n'
        + "    </div>\n"
        + f'    <p class="filter-status" data-role="status" aria-live="polite">Showing {m["n_steam"]} of {m["n_steam"]} tracked cross-platform games.</p>\n'
        + "  </div>\n"
        + '  <div class="table-wrap" role="region" aria-label="Console compatibility matrix" tabindex="0">\n'
        + '    <table class="atlas-table">\n'
        + "      <thead><tr><th>Game</th><th>Nintendo Switch</th><th>PS5</th><th>Xbox</th><th>Verified Platform Boundaries</th></tr></thead>\n"
        + f'      <tbody>{"".join(rows)}<tr class="empty-row" hidden><td colspan="5">No games match your console filter. Click Reset to restore all {m["n_steam"]} entries.</td></tr></tbody>\n'
        + "    </table>\n"
        + "  </div>\n"
        + "</section>\n"
        + render_frame_figure(
            f"/assets/{GAME}/frames/switch-consoles-800.webp",
            f"/assets/{GAME}/frames/switch-consoles-1280.webp",
            "Coromon classic pixel-art turn-based desert battle between Embaval and Sandril on console and PC",
        )
        + '<section class="atlas-section" id="console-traps">\n'
        + f'  <h2>{m["n_console_traps"]} Console Platform Traps to Avoid in 2026</h2>\n'
        + f'  <div class="card-grid">{traps_html}</div>\n'
        + "</section>\n"
        + render_faq_section(qa)
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}nintendo-switch-consoles/",
        og_image=f"{SITE}/assets/{GAME}/frames/switch-consoles-1280.webp",
        include_ads=True,
        include_catalog_js=True,
    )
    return clean_html(head + body)


def build_free_browser(data: dict, m: dict) -> str:
    upd = data["meta"]["updated_human"]
    title = f"Free & Browser Monster Games Like Pokémon ({m['n_free_steam'] + m['n_browser']} Free)"
    desc = (
        f"Compare {m['n_free_steam']} free-to-play Steam monster tamers, {m['n_browser']} zero-download browser games, "
        f"and {m['n_demos']} paid PC/console titles with official free Steam demos."
    )
    free_and_demo = [g for g in data["games"] if g["is_free"] or g["has_demo"]]
    steam_rows = []
    for g in sorted(free_and_demo, key=lambda x: (0 if x["is_free"] else 1, -(x["review_pct"] or 0), x["name"])):
        tier_tag = "free-full" if g["is_free"] else "paid-demo"
        tags = [tier_tag, g["style"]]
        if g["is_new_2526"]:
            tags.append("new-2526")
        if g["steam_deck"] == "Verified":
            tags.append("deck-verified")
        tier_badge = (
            '<span class="badge badge-green">Full Free-to-Play</span>'
            if g["is_free"]
            else f'<span class="badge badge-gold">Official Free Demo ({escape(g["price_label"])} full)</span>'
        )
        steam_rows.append(
            f'<tr id="game-{g["slug"]}" data-slug="{g["slug"]}" data-name="{escape(g["name"], quote=True)}" '
            f'data-rating="{g["review_pct"] or 0}" data-reviews="{g["review_count"]}" '
            f'data-price="{0 if g["is_free"] else g["base_price_usd"]}" data-year="{g["year"]}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell"><img class="game-thumb" src="{g["icon"]}" width="96" height="45" loading="lazy" alt="">'
            f'<div class="game-meta"><strong>{escape(g["name"])}</strong>'
            f'<span>{escape(g["style_label"])} · {escape(g["release_date"])}</span></div></div></td>'
            f'<td>{tier_badge}</td>'
            f'<td><strong>{format_reviews(g)}</strong><br>{deck_badge(g["steam_deck"])}</td>'
            f'<td>{escape(g["pitch"])}</td>'
            "</tr>"
        )

    browser_rows = []
    for b in data["browser_games"]:
        browser_rows.append(
            "<tr>"
            f'<td><strong><a href="{b["guide_url"]}">{escape(b["name"])}</a></strong></td>'
            f'<td>{escape(b["subgenre"])}</td>'
            f'<td><span class="badge badge-green">{escape(b["cost"])}</span></td>'
            f'<td>{escape(b["summary"])}</td>'
            "</tr>"
        )

    free_names = ", ".join(m["free_steam_names"]) if m["free_steam_names"] else "Aniimo and Miscrits"
    qa = [
        (
            "Which monster games like Pokémon are completely free on PC without paying to unlock?",
            f"On Steam, {m['n_free_steam']} tracked titles are full free-to-play releases ({free_names}). In your browser with zero download required, Megabonk.org covers {m['n_browser']} free Pokémon-inspired web games including PokéRogue, PokeBonk, PokéSurvivor, Pokelike, PokéLit, and PokéDive.",
        ),
        (
            "What is the difference between Free-to-Play and Free Demo entries on this page?",
            f"Free-to-Play games ({m['n_free_steam']} Steam titles + {m['n_browser']} browser games) let you play the full progression loop at $0 upfront (F2P titles may sell optional cosmetics or live-service items). Free Demo entries ({m['n_demos']} Steam titles) are official trial builds of buy-to-play RPGs like Monster Hunter Stories 3, Digimon Story Time Stranger, and Aethermancer.",
        ),
        (
            "What is the best no-download browser monster game like Pokémon?",
            "For traditional turn-based catching and endless waves, start with PokéRogue. For fast action survivors or dungeon crawlers directly in a browser tab, try PokeBonk (3D co-op survivor), Pokelike (Battle Tower traits & Mega Evolutions), or PokéDive (Mystery Dungeon rescues).",
        ),
        (
            "Where can I find free offline monster games for iPhone?",
            "Head to our dedicated iOS Free & Offline Pokémon-Like Guide, which verifies 9 completely offline, zero-gacha App Store titles alongside true free-to-try demo unlocks.",
        ),
    ]

    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide" data-format="database">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + "  <h1>Free &amp; Browser Monster Games Like Pokémon (No Download &amp; Steam F2P)</h1>\n"
        + f'  <p class="meta-line">Megabonk.org · Updated {upd} · Verified F2P, Browser &amp; Demo Tiers</p>\n'
        + '  <div class="answer-box"><p>'
        + f'Play <strong>Aniimo</strong> (3D open-world co-op) or <strong>Miscrits</strong> (classic turn-based battler) '
        + f'free on Steam, jump straight into <strong>{m["n_browser"]} zero-download browser games</strong> like PokéRogue and PokeBonk, '
        + f'or sample <strong>{m["n_demos"]} paid RPGs</strong> via their official Steam free demos below.'
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section" id="catalog" data-atlas-catalog data-noun="free-to-play and demo Steam games">\n'
        + f'  <h2>Steam Free-to-Play ({m["n_free_steam"]}) &amp; Official Free Demos ({m["n_demos"]})</h2>\n'
        + '  <div class="filter-panel">\n'
        + '    <div class="filter-row">\n'
        + '      <div class="filter-field"><label for="free-search">Search F2P or demo title</label><input id="free-search" type="search" data-role="search" placeholder="e.g. Aniimo, Miscrits, Digimon, demo"></div>\n'
        + '      <div class="filter-field"><label for="free-sort">Sort entries</label><select id="free-sort" data-role="sort" data-default-sort="rating-desc">'
        + '<option value="rating-desc">Highest Steam Rating</option>'
        + '<option value="price-asc">Free First, Then Lowest Full Price</option>'
        + '<option value="year-desc">Newest Release Year</option>'
        + '<option value="name-asc">Title (A-Z)</option>'
        + "</select></div>\n"
        + "    </div>\n"
        + '    <div class="filter-chips" role="group" aria-label="Filter free and demo games">\n'
        + f'      <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All Free &amp; Demo ({m["n_free_demo"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="free-full" aria-pressed="false">Full Free-to-Play ({m["n_free_steam"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="paid-demo" aria-pressed="false">Official Free Demo ({m["n_demos"]})</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="new-2526" aria-pressed="false">2025-2026 Releases</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="deck-verified" aria-pressed="false">Deck Verified</button>\n'
        + '      <button type="button" class="reset-btn" data-role="reset">Reset</button>\n'
        + "    </div>\n"
        + f'    <p class="filter-status" data-role="status" aria-live="polite">Showing {m["n_free_demo"]} of {m["n_free_demo"]} free-to-play and demo Steam games.</p>\n'
        + "  </div>\n"
        + '  <div class="table-wrap" role="region" aria-label="Steam F2P and official demo table" tabindex="0">\n'
        + '    <table class="atlas-table">\n'
        + "      <thead><tr><th>Game</th><th>Access Tier</th><th>Steam Reviews (26 Dec EN) &amp; Deck</th><th>What You Get</th></tr></thead>\n"
        + f'      <tbody>{"".join(steam_rows)}<tr class="empty-row" hidden><td colspan="4">No free or demo entries match your filter. Click Reset to view all {m["n_free_demo"]} entries.</td></tr></tbody>\n'
        + "    </table>\n"
        + "  </div>\n"
        + "</section>\n"
        + render_frame_figure(
            f"/assets/{GAME}/frames/free-browser-800.webp",
            f"/assets/{GAME}/frames/free-browser-1280.webp",
            "Aniimo free-to-play open-world gameplay showing a player lifting a cloud-shaped creature in a grassy meadow",
        )
        + '<section class="atlas-section" id="browser-no-download">\n'
        + f'  <h2>{m["n_browser"]} Free Browser Monster &amp; Pokémon-Style Games (No Download)</h2>\n'
        + '  <div class="table-wrap" role="region" aria-label="Browser no-download monster games" tabindex="0">\n'
        + '    <table class="atlas-table">\n'
        + "      <thead><tr><th>Browser Game Guide</th><th>Subgenre</th><th>Access</th><th>Core Loop</th></tr></thead>\n"
        + f'      <tbody>{"".join(browser_rows)}</tbody>\n'
        + "    </table>\n"
        + "  </div>\n"
        + '  <div class="card-grid">\n'
        + '    <div class="info-card"><h3>Native iPhone &amp; iPad Option</h3><p>Browser performance varies on mobile Safari. For native offline apps without gacha timers, use our dedicated <a href="/ios-games-like-pokemon/free-offline/">iOS Free &amp; Offline Monster Tamers Database</a>.</p></div>\n'
        + '    <div class="info-card"><h3>Browser Account &amp; Save Tip</h3><p>Fan-made browser games store progress per browser profile or per host domain. Always check the original host link inside each Megabonk.org guide before exporting or clearing cookies.</p></div>\n'
        + "  </div>\n"
        + "</section>\n"
        + render_faq_section(qa)
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}free-browser/",
        og_image=f"{SITE}/assets/{GAME}/frames/free-browser-1280.webp",
        include_ads=True,
        include_catalog_js=True,
    )
    return clean_html(head + body)


def build_multiplayer(data: dict, m: dict) -> str:
    upd = data["meta"]["updated_human"]
    title = f"Multiplayer & Co-op Monster Games Like Pokémon ({m['n_coop']} Co-op)"
    desc = (
        f"Compare {m['n_coop']} real co-op monster games like Pokémon against {m['n_pvp_only']} PvP-only "
        f"and single-player titles using verified Steam multiplayer categories."
    )
    order_rank = {
        "coop-campaign": 0,
        "open-world-coop": 1,
        "coop-dungeons": 2,
        "local-coop": 3,
        "pvp-only": 4,
        "single-player": 5,
    }
    rows = []
    for g in sorted(data["games"], key=lambda x: (order_rank.get(x["coop_mode"], 9), -(x["review_pct"] or 0), x["name"])):
        tags = [g["coop_mode"]]
        if g["steam_online_coop"]:
            tags.append("coop-online")
        if g["coop_mode"] in ("coop-campaign", "open-world-coop", "coop-dungeons", "local-coop"):
            tags.append("coop-any")
        if g["steam_crossplay"]:
            tags.append("crossplay")
        if g["coop_mode"] == "pvp-only":
            tags.append("pvp-only")
        if g["coop_mode"] == "single-player":
            tags.append("solo-only")

        mode_cls = (
            "badge-green"
            if g["coop_mode"] in ("coop-campaign", "open-world-coop", "coop-dungeons")
            else ("badge-gold" if g["coop_mode"] == "local-coop" else ("badge-slate" if g["coop_mode"] == "pvp-only" else "badge-terra"))
        )
        xp_badge = '<span class="badge badge-green">Cross-Play Tag</span>' if g["steam_crossplay"] else '<span class="badge badge-slate">No Cross-Play Tag</span>'
        rows.append(
            f'<tr id="game-{g["slug"]}" data-slug="{g["slug"]}" data-name="{escape(g["name"], quote=True)}" '
            f'data-rating="{g["review_pct"] or 0}" data-reviews="{g["review_count"]}" '
            f'data-price="{g["base_price_usd"]}" data-year="{g["year"]}" data-tags="{" ".join(tags)}">'
            f'<td><div class="game-cell"><img class="game-thumb" src="{g["icon"]}" width="96" height="45" loading="lazy" alt="">'
            f'<div class="game-meta"><strong>{escape(g["name"])}</strong>'
            f'<span>{escape(g["price_label"])} · {format_reviews(g)}</span></div></div></td>'
            f'<td><span class="badge {mode_cls}">{escape(g["coop_label"])}</span></td>'
            f'<td>{xp_badge}</td>'
            f'<td>{escape(g["coop_detail"])}</td>'
            "</tr>"
        )

    traps_html = "".join(
        f'<div class="info-card alert-card"><h3>{escape(t["title"])}</h3><p>{escape(t["detail"])}</p></div>'
        for t in data["multiplayer_traps"]
    )
    qa = [
        (
            "What is the closest game to a full co-op Pokémon campaign?",
            "Temtem is the closest match for a traditional turn-based story played end-to-end with a friend: its entire campaign supports 2-player online co-op with mandatory 2v2 battles and cross-platform play across PC, Switch, PS5, and Xbox.",
        ),
        (
            "What are the best open-world multiplayer monster games like Pokémon?",
            "Palworld (buy-to-play, 95% Steam rating) leads for survival crafting and dedicated co-op servers with friends, while Aniimo (Sep 2026) offers a free-to-play open-world co-op alternative with Steam Online Co-op and Cross-Platform Multiplayer support.",
        ),
        (
            "Does Monster Hunter Stories 3 have online co-op like Monster Hunter Stories 2?",
            "No. As of December 26, 2026, Steam's official store categories for Monster Hunter Stories 3: Twisted Reflection list Single-player only, whereas Monster Hunter Stories 2: Wings of Ruin explicitly carries Online Co-op and Online PvP categories.",
        ),
        (
            "Which monster games like Pokémon support local couch co-op?",
            "Cassette Beasts is the top couch co-op pick in this catalog, carrying Steam's official Shared/Split Screen Co-op tag so two players can explore New Wirral and fuse monsters together on one screen.",
        ),
    ]

    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide" data-format="database">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + "  <h1>Multiplayer &amp; Co-op Monster Games Like Pokémon</h1>\n"
        + f'  <p class="meta-line">Megabonk.org · Updated {upd} · Verified Against Steam Store Multiplayer Tags</p>\n'
        + '  <div class="answer-box"><p>'
        + f'Only <strong>{m["n_coop"]} of {m["n_steam"]} tracked games</strong> support true co-op: pick <strong>Temtem</strong> '
        + 'for a full 2-player co-op story MMO, <strong>Palworld</strong> or <strong>Aniimo</strong> (free) for open-world servers, '
        + '<strong>Temtem: Swarm</strong> for 3-player horde runs, or <strong>Cassette Beasts</strong> for local split-screen. '
        + f'Another {m["n_pvp_only"]} games are Online PvP only.'
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section" id="catalog" data-atlas-catalog data-noun="verified multiplayer records">\n'
        + "  <h2>Interactive Co-op, MMO &amp; PvP Verification Table</h2>\n"
        + '  <div class="filter-panel">\n'
        + '    <div class="filter-row">\n'
        + '      <div class="filter-field"><label for="mp-search">Search game or multiplayer feature</label><input id="mp-search" type="search" data-role="search" placeholder="e.g. MMO, split-screen, cross-play, Palworld, PvP"></div>\n'
        + '      <div class="filter-field"><label for="mp-sort">Sort table</label><select id="mp-sort" data-role="sort" data-default-sort="rating-desc">'
        + '<option value="rating-desc">Highest Steam Rating</option>'
        + '<option value="reviews-desc">Most Reviewed</option>'
        + '<option value="price-asc">Lowest Base Price</option>'
        + '<option value="year-desc">Newest Release Year</option>'
        + '<option value="name-asc">Title (A-Z)</option>'
        + "</select></div>\n"
        + "    </div>\n"
        + '    <div class="filter-chips" role="group" aria-label="Filter multiplayer mode">\n'
        + f'      <button type="button" class="filter-chip" data-filter="all" aria-pressed="true">All ({m["n_steam"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="coop-any" aria-pressed="false">Any Co-op ({m["n_coop"]})</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="coop-online" aria-pressed="false">Steam Online Co-op Tag ({m["n_coop_online"]})</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="local-coop" aria-pressed="false">Local Split-Screen + Online Lobbies (1)</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="crossplay" aria-pressed="false">Cross-Play Tagged</button>\n'
        + f'      <button type="button" class="filter-chip" data-filter="pvp-only" aria-pressed="false">PvP Only ({m["n_pvp_only"]})</button>\n'
        + '      <button type="button" class="filter-chip" data-filter="solo-only" aria-pressed="false">Single-Player Only</button>\n'
        + '      <button type="button" class="reset-btn" data-role="reset">Reset</button>\n'
        + "    </div>\n"
        + f'    <p class="filter-status" data-role="status" aria-live="polite">Showing {m["n_steam"]} of {m["n_steam"]} verified multiplayer records.</p>\n'
        + "  </div>\n"
        + '  <div class="table-wrap" role="region" aria-label="Multiplayer and co-op verification table" tabindex="0">\n'
        + '    <table class="atlas-table">\n'
        + "      <thead><tr><th>Game</th><th>Multiplayer Mode</th><th>Steam Cross-Play Tag</th><th>Verified Scope &amp; Limits</th></tr></thead>\n"
        + f'      <tbody>{"".join(rows)}<tr class="empty-row" hidden><td colspan="4">No titles match your multiplayer filter. Click Reset to view all {m["n_steam"]} records.</td></tr></tbody>\n'
        + "    </table>\n"
        + "  </div>\n"
        + "</section>\n"
        + render_frame_figure(
            f"/assets/{GAME}/frames/multiplayer-coop-800.webp",
            f"/assets/{GAME}/frames/multiplayer-coop-1280.webp",
            "Temtem online MMO multiplayer gameplay with multiple trainers and companion creatures gathered along a wooden pier",
        )
        + '<section class="atlas-section" id="multiplayer-traps">\n'
        + f'  <h2>{m["n_mp_traps"]} Multiplayer Misconceptions to Check Before Buying</h2>\n'
        + f'  <div class="card-grid">{traps_html}</div>\n'
        + "</section>\n"
        + render_faq_section(qa)
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}multiplayer-coop/",
        og_image=f"{SITE}/assets/{GAME}/frames/multiplayer-coop-1280.webp",
        include_ads=True,
        include_catalog_js=True,
    )
    return clean_html(head + body)


def build_about(data: dict, m: dict, email: str) -> str:
    upd = data["meta"]["updated_human"]
    title = "About This Monster Games Like Pokémon Guide"
    desc = (
        f"How Megabonk.org verifies {m['n_steam']} Steam & console monster-taming RPGs, {m['n_demos']} free demos, "
        f"{m['n_coop']} co-op picks, and {m['n_browser']} browser games against live storefront APIs."
    )
    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + "  <h1>About the Monster Games Like Pokémon Atlas</h1>\n"
        + f'  <p class="meta-line">Megabonk.org · Independent Editorial Resource · Updated {upd}</p>\n'
        + '  <div class="answer-box"><p>'
        + f'This section is an independent, unofficial cross-platform database maintained by Megabonk.org. '
        + f'It tracks {m["n_total"]} total entries ({m["n_steam"]} Steam &amp; console monster-taming games plus '
        + f'{m["n_browser"]} free browser titles) and is not affiliated with Nintendo, The Pokémon Company, Valve, Capcom, Bandai Namco, Pocketpair, or any listed developer.'
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section prose-block">\n'
        + "  <h2>Verification Methodology &amp; Data Scope</h2>\n"
        + f'  <p>Every PC/Steam entry in this section was verified on {upd} directly against Steam\'s public US storefront API (<code>appdetails</code> for base US pricing, release dates, OS platforms, official multiplayer categories, and playable demo AppIDs), Valve\'s Steam Deck Compatibility API, and Steam\'s English user review totals.</p>\n'
        + "  <p>Console availability (Nintendo Switch, Nintendo Switch 2, PS5, and Xbox Series X|S) is cross-checked against publisher announcements and official store listings to catch common cross-platform listicle errors, such as listing PC-only releases as Switch games or conflating PvP modes with story co-op.</p>\n"
        + "  <p>Game capsule thumbnails and gameplay screenshots belong to their respective developers and publishers and are hosted locally as compressed WebP files strictly for editorial game identification and comparison.</p>\n"
        + "  <h2>How This Section Relates to iOS Guides</h2>\n"
        + '  <p>To keep platform filters clean, native iPhone and iPad App Store lookups live in our separate <a href="/ios-games-like-pokemon/">iOS Games Like Pokémon</a> section. This hub focuses on PC/Steam, Steam Deck, Nintendo Switch / Switch 2, PlayStation 5, Xbox, and browser play.</p>\n'
        + "  <h2>Corrections &amp; Updates</h2>\n"
        + f'  <p>Storefront prices, Steam Deck verification tiers, and console port dates change frequently. Report outdated platform flags, missing demos, or new releases through our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>\n'
        + "</section>\n"
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}about/",
        og_image=f"{SITE}/assets/{GAME}/promo/hero-1280.webp",
        include_ads=False,
        include_catalog_js=False,
    )
    return clean_html(head + body)


def build_contact(m: dict, email: str) -> str:
    title = "Contact & Corrections — Monster Games Like Pokémon"
    desc = f"Send platform corrections, new demo alerts, or missing monster-taming game suggestions to Megabonk.org."
    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + "  <h1>Contact &amp; Catalog Corrections</h1>\n"
        + '  <p class="meta-line">Megabonk.org · Editorial Desk</p>\n'
        + '  <div class="answer-box"><p>'
        + f'Email editorial corrections for the Monster Games Like Pokémon section to <a href="mailto:{escape(email)}"><strong>{escape(email)}</strong></a>. '
        + "Include the game name, target platform (Steam, Switch, Switch 2, PS5, Xbox, or Browser), and an official store link so we can verify and update the database."
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section prose-block">\n'
        + "  <h2>What We Can Update Quickly</h2>\n"
        + f'  <ul><li>Console port launches or cancellations across our {m["n_steam"]} tracked games (for example, upcoming Switch ports such as Temtem: Swarm).</li>'
        + "<li>Newly added or retired official Steam playable demos and permanent base price changes.</li>"
        + "<li>Updated Steam Deck Verified/Playable status or newly patched co-op and cross-play modes.</li>"
        + "<li>Broken internal links, accessibility issues, or copyright attribution requests.</li></ul>\n"
        + "  <h2>Game Support &amp; Purchases</h2>\n"
        + "  <p>Megabonk.org does not develop, sell, or provide technical support for any game listed in this atlas. For refunds, save recovery, or bug reports, contact the game's developer or storefront directly (Steam, Nintendo eShop, PlayStation Store, or Xbox Store).</p>\n"
        + "</section>\n"
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}contact/",
        og_image=f"{SITE}/assets/{GAME}/promo/hero-1280.webp",
        include_ads=False,
        include_catalog_js=False,
    )
    return clean_html(head + body)


def build_404(m: dict) -> str:
    title = "Page Not Found — Monster Games Like Pokémon"
    desc = "The requested Monster Games Like Pokémon page could not be found on Megabonk.org."
    body = (
        f'<body data-v320="1" class="guide-layout {GAME}-theme {GAME}-guide" data-format="other">\n'
        + render_header()
        + '<main class="wrap" id="main">\n'
        + '<div class="page-head">\n'
        + "  <h1>Page Not Found (404)</h1>\n"
        + '  <div class="answer-box"><p>'
        + f'That URL does not exist inside our {m["n_total"]}-entry Monster Games Like Pokémon atlas. Choose one of the active databases below.'
        + "</p></div>\n"
        + "</div>\n"
        + '<section class="atlas-section">\n'
        + "  <h2>Active Monster-Taming Databases</h2>\n"
        + '  <div class="card-grid">\n'
        + f'    <div class="info-card"><h3>Cross-Platform Hub</h3><p>Compare top picks, platform alerts, and FAQs.</p><a class="card-link" href="{BASE}">Return to Hub →</a></div>\n'
        + f'    <div class="info-card"><h3>{m["n_steam"]} PC &amp; Steam Games</h3><p>Live prices, Steam reviews, Deck tiers, and {m["n_demos"]} demos.</p><a class="card-link" href="{BASE}pc-steam/">Open Steam Database →</a></div>\n'
        + f'    <div class="info-card"><h3>Switch, Switch 2, PS5 &amp; Xbox</h3><p>Hardware matrix plus {m["n_console_traps"]} console trap alerts.</p><a class="card-link" href="{BASE}nintendo-switch-consoles/">Open Console Matrix →</a></div>\n'
        + f'    <div class="info-card"><h3>Free, Browser &amp; Co-op</h3><p>{m["n_free_steam"]} F2P Steam titles, {m["n_browser"]} browser games, and {m["n_coop"]} co-op picks.</p><a class="card-link" href="{BASE}free-browser/">Open Free &amp; Browser →</a></div>\n'
        + "  </div>\n"
        + "</section>\n"
        + "</main>\n"
        + render_footer_placeholder()
        + "</body>\n</html>\n"
    )
    head = render_head(
        title=title,
        desc=desc,
        canonical=f"{SITE}{BASE}404",
        og_image=f"{SITE}/assets/{GAME}/promo/hero-1280.webp",
        include_ads=False,
        include_catalog_js=False,
        robots="noindex, follow",
    )
    return clean_html(head + body)


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    return [
        (f"{GAME}/index.html", build_hub(data, m)),
        (f"{GAME}/pc-steam/index.html", build_pc_steam(data, m)),
        (f"{GAME}/nintendo-switch-consoles/index.html", build_consoles(data, m)),
        (f"{GAME}/free-browser/index.html", build_free_browser(data, m)),
        (f"{GAME}/multiplayer-coop/index.html", build_multiplayer(data, m)),
        (f"{GAME}/about/index.html", build_about(data, m, email)),
        (f"{GAME}/contact/index.html", build_contact(m, email)),
        (f"{GAME}/404.html", build_404(m)),
    ]


def build_manifest_dict(data: dict, m: dict) -> dict:
    upd = data["meta"]["updated"]
    return {
        "_note": "Monster Games Like Pokémon game-section page manifest (SOP v3.24-v3.100). Derived from data/monster-games-like-pokemon-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Monster Games Like Pokémon",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "pc-steam", "label": "PC & Steam"},
            {"id": "consoles", "label": "Switch & Consoles"},
            {"id": "free-browser", "label": "Free & Browser"},
            {"id": "multiplayer", "label": "Multiplayer & Co-op"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "pc-steam",
            "nintendo-switch-consoles",
            "free-browser",
            "multiplayer-coop",
        ],
        "integrations": {"all": ["nitropay-stub", "nitropay-loader", "nitropay-units"]},
        "footer": {
            "tagline": f"Live-verified cross-platform atlas of {m['n_steam']} Steam & console monster-taming RPGs, {m['n_demos']} official free demos, {m['n_coop']} co-op games, and {m['n_browser']} free browser picks.",
            "disclaimer": "Unofficial cross-platform guide by Megabonk.org. Not affiliated with Nintendo, The Pokémon Company, Valve, or any listed game studio.",
            "version": f"Updated {data['meta']['updated_human']} · Steam & Console Check",
            "columns": [
                {
                    "label": "Monster-Tamer Databases",
                    "sections": [],
                    "links": [
                        {"label": f"PC & Steam Monster Games ({m['n_steam']} Games)", "href": f"{BASE}pc-steam/"},
                        {"label": f"Switch, Switch 2, PS5 & Xbox ({m['n_console_any']} Games)", "href": f"{BASE}nintendo-switch-consoles/"},
                        {"label": f"Free & Browser Picks ({m['n_free_steam'] + m['n_browser']} Free + {m['n_demos']} Demos)", "href": f"{BASE}free-browser/"},
                        {"label": f"Multiplayer & Co-op Matrix ({m['n_coop']} Co-op)", "href": f"{BASE}multiplayer-coop/"},
                    ],
                },
                {
                    "label": "Quick Filters & Alerts",
                    "sections": [],
                    "links": [
                        {"label": f"2025-2026 New Releases ({m['n_new_2526']} Games)", "href": f"{BASE}pc-steam/?filter=new-2526#catalog"},
                        {"label": f"Steam Deck Verified ({m['n_deck_verified']} Games)", "href": f"{BASE}pc-steam/?filter=deck-verified#catalog"},
                        {"label": f"Console Platform Traps ({m['n_console_traps']} Alerts)", "href": f"{BASE}nintendo-switch-consoles/#console-traps"},
                        {"label": f"Multiplayer Traps ({m['n_mp_traps']} Alerts)", "href": f"{BASE}multiplayer-coop/#multiplayer-traps"},
                    ],
                },
            ],
            "official": [
                {"label": "Steam Creature Collector Tag", "href": "https://store.steampowered.com/tags/en/Creature%20Collector/"},
                {"label": "Nintendo eShop Store", "href": "https://www.nintendo.com/us/store/games/"},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/#more-games"},
            ],
        },
        "pages": [
            {"slug": "", "title": f"Monster Games Like Pokémon: {m['n_steam']} Steam & Console RPGs", "section": "home", "updated": upd},
            {
                "slug": "pc-steam",
                "title": f"{m['n_steam']} Best Monster Games Like Pokémon on PC & Steam (2026)",
                "section": "pc-steam",
                "footer": True,
                "updated": upd,
                "related": ["nintendo-switch-consoles", "free-browser", "multiplayer-coop"],
            },
            {
                "slug": "nintendo-switch-consoles",
                "title": f"Switch, Switch 2, PS5 & Xbox Monster Games ({m['n_console_any']} Picks)",
                "section": "consoles",
                "footer": True,
                "updated": upd,
                "related": ["pc-steam", "multiplayer-coop", "free-browser"],
            },
            {
                "slug": "free-browser",
                "title": f"Free & Browser Monster Games Like Pokémon ({m['n_free_steam'] + m['n_browser']} Free + {m['n_demos']} Demos)",
                "section": "free-browser",
                "footer": True,
                "updated": upd,
                "related": ["pc-steam", "multiplayer-coop", "nintendo-switch-consoles"],
            },
            {
                "slug": "multiplayer-coop",
                "title": f"Multiplayer & Co-op Monster Games Like Pokémon ({m['n_coop']} Co-op vs PvP)",
                "section": "multiplayer",
                "footer": True,
                "updated": upd,
                "related": ["pc-steam", "nintendo-switch-consoles", "free-browser"],
            },
            {"slug": "about", "title": "About This Monster Games Like Pokémon Guide", "section": "about", "plain": True, "updated": upd},
            {"slug": "contact", "title": "Contact & Corrections — Monster Games Like Pokémon", "section": "about", "plain": True, "updated": upd},
        ],
    }


def build_discovery_card(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-800.webp")
    return {
        "id": GAME,
        "name": "Monster Games Like Pokémon",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Cassette Beasts 2v2 turn-based battle showing transformed monster companions and the cassette recorder command deck",
        "summary": (
            f"2026 cross-platform database: {m['n_steam']} Steam & console monster tamers ({m['n_console_any']} on consoles, "
            f"{m['n_switch2']} Switch/Switch 2), {m['n_demos']} free demos, {m['n_coop']} co-op titles & {m['n_browser']} browser guides."
        ),
        "credit": "Official Steam imagery © respective developers and publishers.",
        "action": f"{m['n_steam']}-game atlas",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": "https://store.steampowered.com/tags/en/Creature%20Collector/",
        "host": "Steam & Console Atlas · Megabonk.org",
        "original_image": f"/assets/{GAME}/promo/hero-800.webp",
    }


def extract_visible_faqs(html_s: str):
    sec = re.search(r'<section[^>]*id="faq"[^>]*>(.*?)</section>', html_s, re.S)
    if not sec:
        return []
    pairs = re.findall(r'<div class="faq-item"><h3>(.*?)</h3><p>(.*?)</p></div>', sec.group(1), re.S)
    out = []
    for q_raw, a_raw in pairs:
        q = re.sub(r"<[^>]+>", "", q_raw).strip()
        a = re.sub(r"<[^>]+>", "", a_raw).strip()
        for ent, ch in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#x27;", "'")):
            q = q.replace(ent, ch)
            a = a.replace(ent, ch)
        out.append({"q": q, "a": a})
    return out


def sync_shared_registries(rendered, data: dict, m: dict):
    # 1. data/game-seo.json
    seo_path = ROOT / "data/game-seo.json"
    seo_text, seo_eol = read_with_eol(seo_path)
    seo = json.loads(seo_text)
    pages_seo = seo.get("pages", {})
    for rel, html_s in rendered:
        faqs = extract_visible_faqs(html_s)
        q_list = [f["q"] for f in faqs]
        pages_seo[rel] = {
            "reviewed_candidates": q_list,
            "questions": q_list,
        }
    seo["pages"] = pages_seo
    write_with_eol(seo_path, json.dumps(seo, indent=2, ensure_ascii=False) + "\n", seo_eol)

    # 2. pages_list.txt
    pl_path = ROOT / "pages_list.txt"
    pl_text, pl_eol = read_with_eol(pl_path)
    pl_lines = [ln for ln in pl_text.splitlines() if ln.strip()]
    indexable_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}pc-steam/",
        f"{SITE}{BASE}nintendo-switch-consoles/",
        f"{SITE}{BASE}free-browser/",
        f"{SITE}{BASE}multiplayer-coop/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    pl_updated = sync_in_place_list(pl_lines, lambda ln: ln.startswith(f"{SITE}{BASE}"), indexable_urls)
    write_with_eol(pl_path, "\n".join(pl_updated) + "\n", pl_eol)

    # 3. config/integrations.json
    integ_path = ROOT / "config/integrations.json"
    integ_text, integ_eol = read_with_eol(integ_path)
    integ = json.loads(integ_text)
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/pc-steam/index.html",
        f"{GAME}/nintendo-switch-consoles/index.html",
        f"{GAME}/free-browser/index.html",
        f"{GAME}/multiplayer-coop/index.html",
    ]
    interactive_pages = [
        f"{GAME}/pc-steam/index.html",
        f"{GAME}/nintendo-switch-consoles/index.html",
        f"{GAME}/free-browser/index.html",
        f"{GAME}/multiplayer-coop/index.html",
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
        "authorization": "2026-12-26 Monster Games Like Pokémon /yanjiu local read-only catalog search, filter, and sort script; zero network and zero storage.",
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
    old_ref = str(integ.get("change_reference") or "")
    if not old_ref or old_ref[:10] < CHANGE_DATE:
        integ["change_reference"] = f"{CHANGE_DATE} Monster Games Like Pokémon GAME_HUB launch (5 ordinary NitroPay + 4 local catalog.js)"
    write_with_eol(integ_path, json.dumps(integ, indent=2, ensure_ascii=False) + "\n", integ_eol)

    # 4. privacy-policy.html
    priv_path = ROOT / "privacy-policy.html"
    priv_text, priv_eol = read_with_eol(priv_path)
    notice = (
        f'<h2 id="{GAME}">Monster Games Like Pokémon catalogs and local filters</h2>'
        f'<p>Updated 26 December 2026. The Monster Games Like Pokémon search boxes, platform filters, free/demo filters, '
        f'and multiplayer sorting tables run locally in your browser in memory only. Optional URL parameters such as '
        f'<code>?filter=</code>, <code>?sort=</code>, or <code>?game=</code> pre-select local rows without writing browser storage '
        f'or sending requests to Steam, Nintendo, PlayStation, Xbox, or game accounts. Ordinary Monster Games Like Pokémon '
        f'guide pages inherit Megabonk.org\'s existing NitroPay (Site 2373) and site-wide analytics services described above; '
        f'section About, Contact, and 404 pages carry no advertising. External links to store.steampowered.com open third-party '
        f'storefronts governed by their own privacy policies.</p>'
    )
    pat = re.compile(rf'<h2 id="{re.escape(GAME)}">.*?</h2><p>.*?</p>', re.S)
    if pat.search(priv_text):
        priv_new = pat.sub(notice, priv_text, count=1)
    else:
        if "</body>" not in priv_text:
            raise RuntimeError("privacy-policy.html missing </body> tag")
        priv_new = priv_text.replace("</body>", notice + "\n</body>", 1)
    write_with_eol(priv_path, priv_new, priv_eol)

    # 5. data/game-sections.json
    gs_path = ROOT / "data/game-sections.json"
    gs_text, gs_eol = read_with_eol(gs_path)
    gs = json.loads(gs_text)
    card = build_discovery_card(data, m)
    gs_new = sync_in_place_list(gs, lambda x: x.get("id") == GAME, [card])
    write_with_eol(gs_path, json.dumps(gs_new, indent=2, ensure_ascii=False) + "\n", gs_eol)

    # 6. data/games-index-groups.json (preserve existing order in place; only insert when absent)
    grp_path = ROOT / "data/games-index-groups.json"
    grp_text, grp_eol = read_with_eol(grp_path)
    grp = json.loads(grp_text)
    for g_obj in grp.get("groups", []):
        if g_obj.get("id") == "pokemon":
            raw_ids = list(g_obj.get("ids", []))
            if GAME not in raw_ids:
                if "ios-games-like-pokemon" in raw_ids:
                    idx_pos = raw_ids.index("ios-games-like-pokemon") + 1
                    raw_ids.insert(idx_pos, GAME)
                else:
                    raw_ids.append(GAME)
            else:
                seen_g = False
                deduped = []
                for x in raw_ids:
                    if x == GAME:
                        if not seen_g:
                            deduped.append(x)
                            seen_g = True
                    else:
                        deduped.append(x)
                raw_ids = deduped
            g_obj["ids"] = raw_ids
    write_with_eol(grp_path, json.dumps(grp, indent=2, ensure_ascii=False) + "\n", grp_eol)


def patch_404_shell(h404: str, about_html: str) -> str:
    d_nav = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', about_html, re.S)
    m_nav = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', about_html, re.S)
    foot = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', about_html, re.S)
    if not (d_nav and m_nav and foot):
        raise RuntimeError("Could not extract registered nav/footer from about page")
    out = re.sub(r'<nav class="desktop-nav"[^>]*>.*?</nav>', lambda _: d_nav.group(0), h404, count=1, flags=re.S)
    out = re.sub(r'<nav class="mobile-links"[^>]*>.*?</nav>', lambda _: m_nav.group(0), out, count=1, flags=re.S)
    out = re.sub(r'<footer class="site-footer"[^>]*>.*?</footer>', lambda _: foot.group(0), out, count=1, flags=re.S)
    # Remove any aria-current="page" carried over from About
    out = out.replace(' aria-current="page"', "")
    return clean_html(out)


def build():
    data = load_data()
    email = load_contact_email()
    m = compute_metrics(data)

    manifest_path = ROOT / f"data/{GAME}-pages.json"
    manifest_path.write_bytes((json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n").encode("utf-8"))

    rendered = render_all(data, email)
    sync_shared_registries(rendered, data, m)

    # Pass 1: write all 8 HTML files
    for rel, html_text in rendered:
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        write_html(dst, html_text, encoding="utf-8")

    # Sync nav, breadcrumbs, related tasks, footer, sitemap, content-dates
    rc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--sync-dates"],
        check=False,
    )
    if rc.returncode != 0:
        raise RuntimeError(f"register_page.py failed with exit code {rc.returncode}")

    # Patch 404.html with synced header/footer shell
    p404 = ROOT / f"{GAME}/404.html"
    about_html = (ROOT / f"{GAME}/about/index.html").read_text(encoding="utf-8")
    p404.write_text(patch_404_shell(p404.read_text(encoding="utf-8"), about_html), encoding="utf-8", newline="\n")

    # Pass 2: re-run write_html on all 8 files so FAQPage JSON-LD aligns cleanly
    for rel, _ in rendered:
        fp = ROOT / rel
        write_html(fp, fp.read_text(encoding="utf-8"), encoding="utf-8")

    # Refresh /games/ index and root index.html discovery section
    gi = subprocess.run([sys.executable, str(ROOT / "scripts/build_games_index.py")], check=False)
    if gi.returncode != 0:
        raise RuntimeError(f"build_games_index.py failed with exit code {gi.returncode}")
    idx_path = ROOT / "index.html"
    write_html(idx_path, idx_path.read_text(encoding="utf-8"), encoding="utf-8")

    # Verify register_page.py --check
    chk = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--check"],
        check=False,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"register_page.py --check failed with exit code {chk.returncode}")
    print(f"Built {GAME}: {len(rendered)} pages synced and verified.")


def self_test():
    """Verify dynamic counts under in-memory record deletion, post-register shell, and fragment integrity."""
    data = load_data()
    email = load_contact_email()
    base_pages = dict(render_all(data, email))
    m0 = compute_metrics(data)

    def get_meta_desc(html_s: str) -> str:
        mo = re.search(r'<meta name="description" content="([^"]+)"', html_s)
        if not mo:
            raise RuntimeError("Missing meta description")
        return mo.group(1)

    # In-memory mutation: delete 1 Steam game (monster-hunter-stories-2: Switch+PS5+Xbox+Demo+Co-op) & 1 browser game (poke-solaire)
    mut = copy.deepcopy(data)
    mut["games"] = [g for g in mut["games"] if g["slug"] != "monster-hunter-stories-2"]
    mut["browser_games"] = [b for b in mut["browser_games"] if b["slug"] != "poke-solaire"]
    m1 = compute_metrics(mut)
    if (
        m1["n_steam"] != m0["n_steam"] - 1
        or m1["n_demos"] != m0["n_demos"] - 1
        or m1["n_coop"] != m0["n_coop"] - 1
        or m1["n_browser"] != m0["n_browser"] - 1
    ):
        raise RuntimeError("Mutation metrics did not shift as expected")

    mut_pages = dict(render_all(mut, email))
    if f"{m1['n_steam']} Steam &amp; console" not in get_meta_desc(mut_pages[f"{GAME}/index.html"]):
        raise RuntimeError("Hub meta description hardcoded Steam count")
    if f"All ({m1['n_steam']})" not in mut_pages[f"{GAME}/pc-steam/index.html"]:
        raise RuntimeError("PC/Steam chip hardcoded count")
    if f"{m1['n_console_any']} on consoles" not in mut_pages[f"{GAME}/nintendo-switch-consoles/index.html"]:
        raise RuntimeError("Consoles page hardcoded console union count")
    if f"Switch 1 ({m1['n_switch']})" not in mut_pages[f"{GAME}/nintendo-switch-consoles/index.html"]:
        raise RuntimeError("Consoles Switch chip hardcoded count")
    if f"Official Free Demo ({m1['n_demos']})" not in mut_pages[f"{GAME}/free-browser/index.html"]:
        raise RuntimeError("Free/Browser demo chip hardcoded count")
    if f"Any Co-op ({m1['n_coop']})" not in mut_pages[f"{GAME}/multiplayer-coop/index.html"]:
        raise RuntimeError("Multiplayer co-op chip hardcoded count")
    if f"{m1['n_total']} total entries" not in mut_pages[f"{GAME}/about/index.html"]:
        raise RuntimeError("About page hardcoded total count")
    if f"{m1['n_total']}-entry" not in mut_pages[f"{GAME}/404.html"]:
        raise RuntimeError("404 page hardcoded total count")

    # Verify post-register manifest, footer, and 404 shell under mutation
    import register_page as reg_mod

    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_pc = reg_mod.apply_page(mut_pages[f"{GAME}/pc-steam/index.html"], mut_manifest, "pc-steam")
    if f"({m1['n_steam']} Games)" not in reg_pc or f"({m0['n_steam']} Games)" in reg_pc:
        raise RuntimeError("Registered footer retained stale Steam game count")
    reg_about = reg_mod.apply_page(mut_pages[f"{GAME}/about/index.html"], mut_manifest, "about")
    patched_404 = patch_404_shell(mut_pages[f"{GAME}/404.html"], reg_about)
    if f"({m1['n_coop']} Co-op)" not in patched_404 or f"({m0['n_coop']} Co-op)" in patched_404:
        raise RuntimeError("404 inherited footer retained stale co-op count")
    card = build_discovery_card(mut, m1)
    if f"{m1['n_steam']} Steam & console monster tamers" not in card["summary"]:
        raise RuntimeError("Discovery card summary hardcoded count")

    # Verify all in-page #fragment links target existing IDs on baseline
    for rel, html_s in base_pages.items():
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            if frag not in ids:
                raise RuntimeError(f"Broken in-page fragment #{frag} in {rel}")

    print("SELF-TEST PASS: dynamic counts, mutation assertions, post-register footer/404, and fragment integrity verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
