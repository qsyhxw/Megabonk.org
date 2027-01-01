#!/usr/bin/env python3
"""Pokelike (pokelike.xyz) GAME_HUB generator — pure Python stdlib, single source of truth from data/pokelike-data.json."""
import copy
import hashlib
import html as H
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import game_seo
from site_analytics import write_html

GAME = "pokelike"
BASE = "/pokelike/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-26"
UPDATED_EN = "December 26, 2026"
UPDATED_ES = "26 de diciembre de 2026"

NITRO_ADS = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||'
    '{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)

ALL_TYPES = [
    "Normal", "Fire", "Water", "Grass", "Electric", "Ice",
    "Fighting", "Poison", "Ground", "Flying", "Psychic", "Bug",
    "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy",
]


def esc(s) -> str:
    return H.escape(str(s), quote=True)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def read_eol(path: Path) -> bytes:
    if path.exists():
        raw = path.read_bytes()
        if b"\r\n" in raw:
            return b"\r\n"
    return b"\n"


def write_preserving_eol(path: Path, text: str) -> None:
    eol = read_eol(path)
    clean = "\n".join(ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n"))
    out = clean.replace("\n", eol.decode("ascii"))
    path.write_bytes(out.encode("utf-8"))


def asset_hash(rel_path: str) -> str:
    p = ROOT / rel_path
    if not p.is_file():
        raise FileNotFoundError(f"Missing asset for hash: {rel_path}")
    raw = p.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(web_path: str) -> tuple:
    """Read WebP or PNG pixel dimensions using Python stdlib only (no PIL)."""
    p = ROOT / web_path.lstrip("/")
    if not p.is_file():
        raise FileNotFoundError(f"Missing image: {web_path}")
    b = p.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        chunk = b[12:16]
        if chunk == b"VP8X":
            w = 1 + int.from_bytes(b[24:27], "little")
            h = 1 + int.from_bytes(b[27:30], "little")
            return (w, h)
        if chunk == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            return (w & 0x3FFF, h & 0x3FFF)
        if chunk == b"VP8L":
            bits = struct.unpack("<I", b[21:25])[0]
            return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    raise ValueError(f"Unsupported image header for {web_path}")


def load_data() -> dict:
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    return json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))["email"]


MONTHS_EN = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
MONTHS_ES = [
    "", "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def format_date_en(iso_date: str) -> str:
    y, mo, d = (int(x) for x in iso_date.split("-"))
    return f"{MONTHS_EN[mo]} {d}, {y}"


def format_date_es(iso_date: str) -> str:
    y, mo, d = (int(x) for x in iso_date.split("-"))
    return f"{d} de {MONTHS_ES[mo]} de {y}"


def format_mega_tier(t_val) -> str:
    if isinstance(t_val, int) or (isinstance(t_val, str) and t_val.isdigit()):
        return f"Tier {t_val}"
    return str(t_val)


def mega_tier_sort_key(t_val):
    if isinstance(t_val, int) or (isinstance(t_val, str) and t_val.isdigit()):
        return (0, int(t_val), "")
    return (1, 0, str(t_val))


def compute_metrics(data: dict) -> dict:
    traits = data["traits"]
    megas = data["megas"]
    relics = data["relics"]
    held = data["held_items"]
    usable = data["usable_items"]
    regions = data["story_regions"]
    tower_hc = data["tower_hc_rewards"]
    max_trait_tiers = max((len(t.get("all_tiers") or []) for t in traits), default=12)
    mega_tier_counts = {}
    for mg in megas:
        raw_t = mg["tier"]
        t_key = int(raw_t) if (isinstance(raw_t, int) or (isinstance(raw_t, str) and raw_t.isdigit())) else str(raw_t)
        mega_tier_counts[t_key] = mega_tier_counts.get(t_key, 0) + 1
    starter_megas_count = sum(1 for mg in megas if mg.get("starter"))
    checked_date = data["meta"].get("checked_date", BUILD_DATE)
    return {
        "version": data["meta"]["version"],
        "patch_date": data["meta"]["patch_date"],
        "patch_date_en": format_date_en(data["meta"]["patch_date"]),
        "patch_date_es": format_date_es(data["meta"]["patch_date"]),
        "checked_date": checked_date,
        "checked_date_en": format_date_en(checked_date),
        "checked_date_es": format_date_es(checked_date),
        "bundle_hash": data["meta"]["bundle_hash"],
        "spiremon_route_rule_en": data["meta"]["spiremon_route_rule_en"],
        "spiremon_route_rule_es": data["meta"]["spiremon_route_rule_es"],
        "spiremon_l5_fallback_en": data["meta"]["spiremon_l5_fallback_en"],
        "spiremon_l5_fallback_es": data["meta"]["spiremon_l5_fallback_es"],
        "charx_event_en": data["meta"].get("charx_event_en", ""),
        "charx_event_es": data["meta"].get("charx_event_es", ""),
        "og_spiremon_en": data["meta"].get("og_spiremon_en", ""),
        "og_spiremon_es": data["meta"].get("og_spiremon_es", ""),
        "patch_title": data["meta"]["patch_title"],
        "traits_count": len(traits),
        "max_trait_tiers": max_trait_tiers,
        "megas_count": len(megas),
        "mega_tier_counts": dict(sorted(mega_tier_counts.items(), key=lambda kv: mega_tier_sort_key(kv[0]))),
        "starter_megas_count": starter_megas_count,
        "relics_count": len(relics),
        "retired_relics_count": int(data["meta"]["retired_relics_count"]),
        "held_count": len(held),
        "usable_count": len(usable),
        "active_items_total": len(relics) + len(held) + len(usable),
        "regions_count": len(regions),
        "tower_stages_count": len(tower_hc),
        "story_dex_total": sum(int(r["pokedex"]) for r in regions),
        "story_ach_total": sum(int(r["achievements"]) for r in regions),
        "sig_items_count": int(data["meta"]["sig_items_count"]),
        "patch_notes_total": int(data["meta"]["patch_notes_total"]),
    }


def type_pills(types) -> str:
    if not types:
        return '<span class="type-pill">General</span>'
    return "".join(f'<span class="type-pill">{esc(t)}</span>' for t in types)


def tier_badge(tier: str, *, prefix: str = "") -> str:
    cls = f"tier-{tier.lower()}" if tier.lower() in ("s", "a", "b", "c") else "tier-b"
    label = f"{prefix}{tier}" if prefix else tier
    return f'<span class="tier-tag {cls}">{esc(label)}</span>'


def img_fig(web_path: str, alt: str, *, eager: bool = False) -> str:
    w, h = image_dims(web_path)
    ld = ' loading="eager"' if eager else ' loading="lazy"'
    return f'<figure><img src="{esc(web_path)}" width="{w}" height="{h}" alt="{esc(alt)}"{ld}></figure>'


def faq_html(items) -> str:
    return '<div class="faq-list">' + "".join(
        f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>'
        for q, a in items
    ) + "</div>"


def external_btn(url: str, label: str, cls: str = "pk-btn") -> str:
    return f'<a class="{cls}" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)} ↗</a>'


def render_shell(
    *,
    rel_url: str,
    title: str,
    desc: str,
    body_html: str,
    version: str,
    format_name: str = "database",
    lang: str = "en",
    is_hub: bool = False,
    is_plain: bool = False,
    is_404: bool = False,
    with_tools: bool = False,
    og_image: str = "/assets/pokelike/promo/home-hero-1280.webp",
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={asset_hash(f"assets/{GAME}/hub.css")}">' if is_hub else ""
    tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={asset_hash(f"assets/{GAME}/tools.js")}"></script>' if with_tools else ""
    canonical = f"{SITE}{BASE}404" if is_404 else f"{SITE}{rel_url}"
    robots = '<meta name="robots" content="noindex, follow">' if is_404 else ""
    ads = "" if (is_plain or is_404) else NITRO_ADS
    body_cls = f"guide-layout {GAME}-theme {GAME}-hub" if is_hub else f"guide-layout {GAME}-theme {GAME}-guide"
    fmt_attr = f' data-format="{format_name}"' if format_name else ""
    return (
        f'<!doctype html><html lang="{esc(lang)}"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{esc(title)}</title>"
        f'<meta name="description" content="{esc(desc)}">'
        f"{robots}"
        f'<link rel="canonical" href="{canonical}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">'
        f"{hub_css}"
        f"{ads}"
        f"{tools_js}"
        f"</head><body class=\"{body_cls}\"{fmt_attr}>"
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}"><span>Pokelike<small>v{esc(version)} Guide &amp; Database</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Pokelike navigation"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Pokelike mobile navigation"></nav></details>'
        f"</div></header>"
        f"{body_html}"
        f'<footer class="site-footer"></footer>'
        f"</body></html>"
    )


def render_guide_main(
    *,
    eyebrow: str,
    h1: str,
    byline: str,
    answer_html: str,
    sections: list,
) -> str:
    toc = ""
    if len(sections) >= 4:
        toc = '<nav class="toc" aria-label="On this page">' + "".join(
            f'<a href="#{k}">{esc(hd)}</a>' for k, hd, _ in sections
        ) + "</nav>"
    sec_html = "".join(f'<section id="{k}"><h2>{esc(hd)}</h2>{b}</section>' for k, hd, b in sections)
    return (
        '<main id="main" class="wrap">'
        '<nav class="breadcrumbs" aria-label="Breadcrumb"></nav>'
        f'<header class="article-head"><p class="eyebrow">{esc(eyebrow)}</p><h1>{esc(h1)}</h1>'
        f'<p class="byline">{esc(byline)}</p><div class="answer">{answer_html}</div></header>'
        f"{toc}"
        f'<div class="article-layout"><article class="prose">{sec_html}</article></div>'
        "</main>"
    )


def build_home(data: dict, m: dict, email: str) -> tuple:
    ver = m["version"]
    max_t = m["max_trait_tiers"]
    hw, hh = image_dims("/assets/pokelike/promo/home-hero-800.webp")
    iw, ih = image_dims("/assets/pokelike/icons/story.webp")
    top_traits = [t for t in data["traits"] if t["tier"] in ("S", "A")][:6]
    trait_cards = "".join(
        f'<a class="pk-trait-chip" href="{BASE}traits/?trait={esc(slugify(t["name"]))}">'
        f'<strong><span>{esc(t["name"])}</span>{tier_badge(t["tier"], prefix="Community ")}</strong>'
        f'<span>T1: {esc((t.get("all_tiers") or [t["t1"]])[0])} · T6: {esc((t.get("all_tiers") or [t["t6"]]*6)[5])}</span></a>'
        for t in top_traits
    )
    patch_list = "".join(
        f'<li><strong>v{esc(p["version"])} ({esc(p["date"])}) — {esc(p["title"])}</strong></li>'
        for p in data["patch_notes"][:5]
    )

    faqs = [
        ("What is the official Pokelike website?", f"The official browser game runs at pokelike.xyz (v{ver} as of {m['patch_date_en']}). It is a separate project from pokelike2.xyz / the MiniGames Labs Android app (xyz.pokelike2.app), the independent domain pokelite.app, and the real-time horde game PokéLit (pokelit.0d4y.cc)."),
        ("Do I need to download an APK to play Pokelike?", "No. Open pokelike.xyz directly in a desktop or mobile browser. You can also install it as a Progressive Web App (PWA) from your browser menu using Add to Home Screen."),
        ("How do Traits work in Pokelike Battle Tower?", f"All {m['traits_count']} Pokémon types grant passive Trait bonuses in Battle Tower and Challenge modes, scaling up to Tier {max_t}. Dual-type Pokémon contribute points to both types, and Shiny or Mutant status increases point output."),
        (f"How many Mega Evolutions are in Pokelike v{ver}?", f"Pokelike v{ver} includes {m['megas_count']} Mega Evolutions with dedicated Mega Stones, 6-stat profiles, and unique Mega Abilities such as Verdant Heart, Double Barrel, and Solar Flare."),
        ("What is the difference between Classic and Nuzlocke Story mode?", "In Classic mode you can revive and keep fainted teammates. In Nuzlocke mode any fainted Pokémon is lost permanently—with one official exception: Rival (Silver) battles do not permanently faint your team if you win."),
        ("How many Relics and Items exist in Pokelike?", f"Pokelike v{ver} contains {m['active_items_total']} active items in the in-game Item Guide: {m['relics_count']} active Relics (passives), {m['held_count']} Held Items, and {m['usable_count']} Usable Items, plus {m['sig_items_count']} signature items."),
        ("What do you unlock by beating Battle Tower Hardcore?", f"Clearing Battle Tower Hardcore stages 1 through {m['tower_stages_count']} awards escalating milestones including 2,000–10,000 Pokédollars, Shards, a Mega Token at Stage 6, 3 Aurora Eggs at Stage 7, 10 Ultra Tickets at Stage 8, and an Aurora Charmander starter (or Aurora Egg if owned) in the Stage 9 Mega Charizard X event until January 15."),
        ("Is there a Spanish guide for Pokelike?", f"Yes. Open our dedicated Spanish guide at /pokelike/es/ for v{ver} beginner tips, Battle Tower Traits, 8 featured Mega Evolution priorities with official Spanish ability names, and links to the full English databases."),
    ]

    deck = (
        '<div class="pk-deck-wrap"><div data-hub-entries aria-label="Core Pokelike guides">'
        '<div class="pk-deck-grid">'
        f'<a class="pk-deck-card m-tower" href="{BASE}traits/"><img class="pk-icon" src="/assets/pokelike/icons/tower.webp" width="{iw}" height="{ih}" alt="" loading="eager"><div class="pk-deck-body"><strong>All {m["traits_count"]} Traits (Tier 1–{max_t})</strong><span>Exact Battle Tower synergies, all {max_t} tiers &amp; filterable table.</span></div></a>'
        f'<a class="pk-deck-card m-mega" href="{BASE}mega-evolutions/"><img class="pk-icon" src="/assets/pokelike/icons/challenges.webp" width="{iw}" height="{ih}" alt="" loading="eager"><div class="pk-deck-body"><strong>All {m["megas_count"]} Mega Evolutions</strong><span>Every Mega Stone, 6-stat BST profile &amp; unique Mega Ability.</span></div></a>'
        f'<a class="pk-deck-card m-items" href="{BASE}items-relics/"><img class="pk-icon" src="/assets/pokelike/icons/items.webp" width="{iw}" height="{ih}" alt="" loading="eager"><div class="pk-deck-body"><strong>{m["active_items_total"]} Items &amp; Relics</strong><span>Search all {m["relics_count"]} Relics, {m["held_count"]} Held Items &amp; {m["usable_count"]} Usables.</span></div></a>'
        f'<a class="pk-deck-card m-story" href="{BASE}regions-battle-tower/"><img class="pk-icon" src="/assets/pokelike/icons/story.webp" width="{iw}" height="{ih}" alt="" loading="eager"><div class="pk-deck-body"><strong>{m["regions_count"]} Regions &amp; Battle Tower</strong><span>Kanto–Kalos Story stats, Nuzlocke rules &amp; {m["tower_stages_count"]} Hardcore rewards.</span></div></a>'
        f'<a class="pk-deck-card m-es" href="{BASE}es/"><img class="pk-icon" src="/assets/pokelike/icons/ranked.webp" width="{iw}" height="{ih}" alt="" loading="eager"><div class="pk-deck-body"><strong>Guía en Español (ES)</strong><span>Consejos, Traits, Torre Batalla y 8 Megas en español oficial.</span></div></a>'
        f'<a class="pk-deck-card m-patch" href="{BASE}regions-battle-tower/#updates"><img class="pk-icon" src="/assets/pokelike/icons/pokesort.webp" width="{iw}" height="{ih}" alt="" loading="eager"><div class="pk-deck-body"><strong>v{esc(ver)} Patch &amp; Pokésort</strong><span>OG SpireMon Gen 2, Mega Charizard X &amp; offline play.</span></div></a>'
        "</div>"
        '<div class="pk-quick-grid">'
        f'<a href="{BASE}dragon-trait-build/">Dragon Trait Build</a>'
        f'<a href="{BASE}fire-trait-build/">Fire Trait Build</a>'
        f'<a href="{BASE}mega-rayquaza-build/">Mega Rayquaza Build</a>'
        f'<a href="{BASE}traits/?tier=S">S-Tier Traits</a>'
        f'<a href="{BASE}mega-evolutions/?starter=yes">Starter Megas ({m["starter_megas_count"]})</a>'
        f'<a href="{BASE}items-relics/?cat=Held">{m["held_count"]} Held Items</a>'
        f'<a href="{BASE}regions-battle-tower/#tower-rewards">Hardcore Rewards</a>'
        '<a href="#start">First-Run Route</a>'
        '<a href="#identity">Pokelike vs Pokelite</a>'
        "</div></div></div>"
    )

    body = (
        '<main id="main" class="wrap">'
        '<section class="pk-hero"><div class="pk-hero-grid"><div>'
        f'<p class="pk-kicker"><span class="pk-kicker-badge">UNOFFICIAL GUIDE</span><span>BROWSER &amp; PWA · FREE · PATCH v{esc(ver)} · UPDATED {esc(m["checked_date_en"]).upper()}</span></p>'
        f"<h1>Pokelike Guide &amp; Wiki (v{esc(ver)})</h1>"
        '<div class="pk-hero-lead"><p><strong>Pokelike</strong> is a free browser Pokémon roguelike hosted at <strong>pokelike.xyz</strong>. '
        f'Explore {m["regions_count"]} Story regions, climb staged Battle Towers with {m["traits_count"]} type Traits (up to Tier {max_t}), unlock {m["megas_count"]} Mega Evolutions, and combine {m["active_items_total"]} active Relics and items.</p></div>'
        f'<div class="pk-status-bar"><span>v{esc(ver)} ({esc(m["patch_date"])})</span><span>{m["traits_count"]} Traits · {m["megas_count"]} Megas</span><span>{m["active_items_total"]} Active Items</span><span>{m["regions_count"]} Story Regions</span></div>'
        '<div class="pk-hero-actions">'
        f'{external_btn(data["meta"]["official_site"], "Play Pokelike (pokelike.xyz)")}'
        f'<a class="pk-btn-sec" href="{BASE}traits/">Browse All {m["traits_count"]} Traits</a>'
        "</div></div>"
        '<div class="pk-hero-frame">'
        f'<div class="pk-frame-bar"><span>POKELIKE.XYZ // LIVE v{esc(ver)}</span><span>STORY · TOWER · POKÉSORT</span></div>'
        f'<img src="/assets/pokelike/promo/home-hero-800.webp" srcset="/assets/pokelike/promo/home-hero-800.webp 800w, /assets/pokelike/promo/home-hero-1280.webp 1280w" sizes="(max-width:960px) 100vw, 480px" width="{hw}" height="{hh}" loading="eager" alt="Pokelike v{esc(ver)} home screen showing Story, Battle Tower, Challenges, Multiplayer Ranked, Advent Calendar, and Pokésort">'
        "</div></div></section>"
        f"{deck}"
        '<div class="pk-wrap">'
        '<div class="pk-preview-band">'
        '<div class="pk-preview-head">'
        f'<h2>Top Battle Tower Traits &amp; Featured Deep Builds ({m["traits_count"]} Types)</h2>'
        f'<a href="{BASE}traits/">Open full {m["traits_count"]}-type Tier 1–{max_t} table →</a>'
        "</div>"
        f'<p class="pk-preview-note">S/A badges below are editorial <strong>Community Tier</strong> ratings; numeric tier effects come directly from the live Pokelike v{esc(ver)} client. Jump straight into a full synergy breakdown for <a href="{BASE}dragon-trait-build/">Dragon Trait Build</a>, <a href="{BASE}fire-trait-build/">Fire Trait Build</a>, or <a href="{BASE}mega-rayquaza-build/">Mega Rayquaza</a>.</p>'
        f'<div class="pk-trait-strip">{trait_cards}</div>'
        "</div>"
        '<div class="article-layout"><article class="prose">'
        '<section id="start"><h2>First-run route and winning fundamentals</h2>'
        "<ol>"
        '<li><strong>Start on Kanto Classic to unlock Battle Tower and regional pools.</strong> Prioritize trainer battles along your route so your party never falls behind Gym Leader and Elite Four levels. See our <a href="/pokelike/regions-battle-tower/">Story regions &amp; Battle Tower guide</a>.</li>'
        '<li><strong>Build a tight 4–6 Pokémon core early.</strong> Keep Fire, Water, Grass, or Ground coverage ready before adding late-game sweepers, and avoid diluting your Battle Tower upgrade pool with weak catches.</li>'
        f'<li><strong>Stack type synergies once you enter Battle Tower.</strong> Every type contributes toward {m["traits_count"]} passive Traits up to Tier {max_t}—start with high-impact offensive lines like Fire, Flying, Dragon, or Electric from our <a href="/pokelike/traits/">Pokelike Traits database</a>.</li>'
        f'<li><strong>Target high-value Relics, Held Items, and Mega Stones.</strong> Choice Band (+40% physical damage, −20% DEF), Choice Specs (+30% special damage), Leftovers, and Eviolite carry deep runs—filter all {m["active_items_total"]} entries in <a href="/pokelike/items-relics/">Items &amp; Relics</a> and all {m["megas_count"]} stones in <a href="/pokelike/mega-evolutions/">Mega Evolutions</a>.</li>'
        f'<li><strong>Claim daily Pokésort and seasonal rewards.</strong> Daily Pokésort awards 500 Pokédollars per puzzle, while v{esc(ver)} adds OG SpireMon Gen 2 (69 Johto cards), the Mega Charizard X Kalos Tower event (until January 15), and offline play from the menu.</li>'
        "</ol></section>"
        f'<section id="updates"><h2>Recent Pokelike updates (v{esc(ver)})</h2>'
        f"<p>Pokelike ships weekly updates—{m['patch_notes_total']} recorded patches from v1.1 (March 11, 2026) through <strong>v{esc(ver)} ({esc(m['patch_date'])})</strong>. Recent releases:</p>"
        f"<ul>{patch_list}</ul>"
        f'<p>Check the <a href="/pokelike/regions-battle-tower/#updates">full v{esc(ver)} patch notes breakdown</a> for {esc(m["og_spiremon_en"])}, the {esc(m["charx_event_en"])}, and ongoing SpireMon Gen 2 rules ({esc(m["spiremon_route_rule_en"])}; Level 5 shiny Ultra Beast—{esc(m["spiremon_l5_fallback_en"])}—and Level 10 shiny Celebi).</p>'
        "</section>"
        '<section id="identity"><h2>Pokelike vs Pokelite, Pokelike2 &amp; PokéLit</h2>'
        "<p><strong>Pokelike</strong> (hosted at <strong>pokelike.xyz</strong>, developed by Beezy and team) is a turn-based/route-drafting Pokémon roguelike. Do not confuse it with similarly named fan games:</p>"
        "<ul>"
        '<li><strong>pokelike2.xyz &amp; Google Play PokeLike (MiniGames Labs, xyz.pokelike2.app)</strong> — separate third-party Android/web branch unrelated to pokelike.xyz.</li>'
        '<li><strong>Pokelite (pokelite.app)</strong> — separate domain and independent project outside pokelike.xyz (not part of the official Beezy client).</li>'
        '<li><a href="/pokelit/">PokéLit (pokelit.0d4y.cc)</a> — real-time Vampire Survivors-style Pokémon horde action game with 4-player co-op rifts.</li>'
        '<li><a href="/pokerogue/">PokéRogue</a> — separate wave-based roguelite RPG with endless floors and egg gacha.</li>'
        '<li><a href="/pokepath/">PokéPath TD</a> — separate Pokémon tower defense browser game.</li>'
        "</ul></section>"
        f'<section id="faq"><h2>Frequently asked questions</h2>{faq_html(faqs)}'
        f'<p>Need to report a v{esc(ver)} stat change or missing interaction? Email <a href="mailto:{esc(email)}">{esc(email)}</a> or visit <a href="{BASE}contact/">Pokelike Contact</a>.</p>'
        "</section>"
        "</article></div></div></main>"
    )

    html_out = render_shell(
        rel_url=BASE,
        title=f"Pokelike Guide & Wiki (v{ver}): Traits, Megas, Items & Tower",
        desc=f"Official-data Pokelike v{ver} wiki for pokelike.xyz: all {m['traits_count']} type Traits (Tier 1–{max_t}), {m['megas_count']} Mega Evolutions, {m['active_items_total']} Relics & items, and Battle Tower rewards.",
        body_html=body,
        version=ver,
        format_name="hub",
        lang="en",
        is_hub=True,
    )
    return html_out, faqs


def build_traits(data: dict, m: dict) -> tuple:
    ver = m["version"]
    max_t = m["max_trait_tiers"]
    traits = data["traits"]
    tier_order = {"S": 4, "A": 3, "B": 2, "C": 1}
    rows = []
    for t in traits:
        sl = slugify(t["name"])
        tiers = t.get("all_tiers") or [t["t1"], t["t3"], t["t6"], t["t12"]]
        t1 = tiers[0]
        t3 = tiers[2] if len(tiers) > 2 else t["t3"]
        t6 = tiers[5] if len(tiers) > 5 else t["t6"]
        t12 = tiers[-1]
        steps_li = "".join(f"<li><strong>T{idx}:</strong> {esc(val)}</li>" for idx, val in enumerate(tiers, 1))
        details_html = (
            f'<details class="tier-all"><summary>All {len(tiers)} tiers (T1–T{len(tiers)})</summary>'
            f'<ol class="tier-steps">{steps_li}</ol></details>'
        )
        deep_links = []
        if sl == "dragon":
            deep_links.append(f'<a href="{BASE}dragon-trait-build/">Full Dragon Build</a>')
        elif sl == "fire":
            deep_links.append(f'<a href="{BASE}fire-trait-build/">Full Fire Build</a>')
        deep_links.append(f'<a href="{BASE}mega-evolutions/?type={esc(t["name"])}">Filter Megas</a>')
        deep_links.append(f'<a href="{BASE}items-relics/?type={esc(t["name"])}">Filter Relics</a>')
        deep_meta = f'<span class="sub-meta">{" · ".join(deep_links)}</span>'
        search = f"{t['name']} {t['tier']} {t['summary']} {' '.join(tiers)}"
        rows.append(
            f'<tr id="trait-{sl}" data-filter-item data-slug="{sl}" data-name="{esc(t["name"])}" '
            f'data-tier="{esc(t["tier"])}" data-rank="{tier_order.get(t["tier"], 1)}" data-search="{esc(search)}">'
            f'<td><strong>{esc(t["name"])}</strong><span class="sub-meta">{esc(t["summary"])}</span>{deep_meta}{details_html}</td>'
            f'<td>{tier_badge(t["tier"])}</td>'
            f'<td>{esc(t1)}</td>'
            f'<td>{esc(t3)}</td>'
            f'<td>{esc(t6)}</td>'
            f'<td>{esc(t12)}</td></tr>'
        )

    faqs = [
        ("Which Traits are strongest in Pokelike Battle Tower?", "Fire (+1 to +12 Attack and Sp.Attack stages at battle start), Flying (+1 to +12 party Speed stages), and Dragon (+1 to +12 Attack/Sp.Attack on KO) lead high-floor clears, while Steel (up to 90% damage reduction) and Ghost (up to 50% HP execute) anchor Hardcore survival."),
        (f"How high can a Trait scale in Pokelike v{ver}?", f"Every one of the {m['traits_count']} Traits scales from Tier 1 up to Tier {max_t} in v{ver}. Dual-type Pokémon contribute to both of their types, and Shiny, Mutant, or Star Piece bonuses amplify trait points."),
        ("Do Traits work in Story mode?", "Traits are the core team-synergy mechanic of Battle Tower and Challenge modes. In Story mode (Classic and Nuzlocke), focus on level pacing, type coverage, Held Items, and TMs instead."),
    ]

    answer = (
        f'<p>All <strong>{m["traits_count"]} Pokémon types</strong> grant passive Battle Tower &amp; Challenge Traits scaling from <strong>Tier 1 to Tier {max_t}</strong> in Pokelike v{esc(ver)}. '
        'Stack <strong>Fire</strong>, <strong>Flying</strong>, and <strong>Dragon</strong> for fast wave clears, or pair <strong>Steel</strong> (up to 90% DR) and <strong>Ghost</strong> (up to 50% HP execute) for Hardcore survival. Expand any row below to inspect all 12 tiers.</p>'
        f'<div class="answer-actions">{external_btn(data["meta"]["official_site"], "Play Pokelike (pokelike.xyz)")}'
        f'<a class="pk-btn-sec" href="{BASE}items-relics/">Browse {m["relics_count"]} Synergy Relics</a></div>'
    )

    filter_ui = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="tr-q">Search Trait or Any Tier Effect</label>'
        '<input id="tr-q" type="search" data-filter-q placeholder="e.g. crit, speed, execute, freeze…"></div>'
        '<div class="filter-field"><label for="tr-tier">Community Tier</label>'
        '<select id="tr-tier" data-filter-key="tier"><option value="">All tiers</option>'
        '<option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option></select></div>'
        '<div class="filter-field"><label for="tr-sort">Sort By</label>'
        '<select id="tr-sort" data-filter-sort><option value="rank">Community Tier (S → C)</option><option value="name">Type Name (A–Z)</option></select></div>'
        '<button type="button" data-filter-reset>Reset</button>'
        f'<span class="filter-count" data-filter-count aria-live="polite">{m["traits_count"]} / {m["traits_count"]}</span>'
        "</div>"
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All {m["traits_count"]} Pokelike Type Traits Tier 1 to {max_t}">'
        f'<table><thead><tr><th>Type, Role &amp; All {max_t} Tiers</th><th>Community Tier</th><th>Tier 1</th><th>Tier 3</th><th>Tier 6</th><th>Tier {max_t} (Max)</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div></div>'
    )

    sections = [
        ("all-traits", f"All {m['traits_count']} Type Traits (Tier 1 to Tier {max_t})", (
            f"<p>All {m['traits_count'] * max_t} tier values below are extracted directly from the live Pokelike v{esc(ver)} client (key breakpoints shown inline; expand <em>All {max_t} tiers</em> inside any row for T1–T{max_t}). Community Tier labels are editorial Battle Tower/Hardcore ratings.</p>"
            f"{filter_ui}"
        )),
        ("best-combos", "Top Trait combinations for Battle Tower & Hardcore", (
            '<div class="pk-card-grid">'
            f'<div class="pk-card"><h3>Fire + Flying + Dragon (Speed Sweep)</h3><p>Combine Flying turn-1 Speed stages with Fire turn-1 Attack/Sp.Attack stages and Dragon KO snowballing. Pairs cleanly with Charizard (Fire/Flying) and Dragonite (Dragon/Flying) to cover all three traits efficiently. See <a href="{BASE}dragon-trait-build/">Dragon Trait Build</a> and <a href="{BASE}fire-trait-build/">Fire Trait Build</a>.</p></div>'
            f'<div class="pk-card"><h3>Electric + Dark (Multi-Hit Crit Engine)</h3><p>Electric adds extra hits per attack (up to +2 extra hits +40% at Tier 12) while Dark stacks up to +300% crit chance, multiplying on-hit Relics and crit Mega Abilities like Winning Streak. <a href="{BASE}items-relics/?type=Electric">Inspect Electric Relics →</a></p></div>'
            f'<div class="pk-card"><h3>Steel + Ghost + Normal (Hardcore Wall)</h3><p>Steel reduces incoming damage up to 90% with damage reflect, Normal boosts max HP up to +300%, and Ghost executes stalled bosses below 50% HP while healing your active wall. <a href="{BASE}items-relics/?type=Steel">Inspect Steel Relics →</a></p></div>'
            "</div>"
            + img_fig("/assets/pokelike/frames/battle-tower-800.webp", "Pokelike Battle Tower Normal and Hardcore screen showing Kanto and Johto staged towers")
            + img_fig("/assets/pokelike/frames/story-regions-800.webp", "Pokelike Story regions selector where Kanto through Kalos unlock regional starter pools for Battle Tower")
        )),
        ("synergy-relics", "Boosting Trait points & pairing Relics", (
            f"<p>Dual-type Pokémon count toward both of their types simultaneously, making dual-type sweepers like Charizard, Gyarados, Kingdra, and Dragonite the fastest way to reach Tier 6+ thresholds. "
            f'Relics like <strong>Ability Capsule</strong> (Normal Pokémon mirror the most common enemy type for traits) and type-tagged passives in our <a href="{BASE}items-relics/">Pokelike Items &amp; Relics database</a> amplify Trait thresholds even further.</p>'
            + img_fig("/assets/pokelike/frames/item-guide-800.webp", "Pokelike in-game Item Guide listing Relics with type synergy tags such as Normal, Fire, Grass, and Flying")
        )),
        ("faq", "Frequently asked questions", faq_html(faqs)),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · PATCH v{ver} DATABASE",
        h1=f"Pokelike Traits Guide: All {m['traits_count']} Type Synergies (Tier 1–{max_t})",
        byline=f"Megabonk.org · Updated {UPDATED_EN} · Patch v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}traits/",
        title=f"Pokelike Traits Guide: All {m['traits_count']} Synergies & Tiers (v{ver})",
        desc=f"Filter all {m['traits_count']} Pokelike Battle Tower Traits from Tier 1 to Tier {max_t} with exact v{ver} numbers, S-tier combos, and Relic synergies.",
        body_html=main_html,
        version=ver,
        format_name="database",
        with_tools=True,
    )
    return html_out, faqs


def build_megas(data: dict, m: dict) -> tuple:
    ver = m["version"]
    megas = data["megas"]
    rows = []
    for mg in megas:
        sl = slugify(mg["mega_name"])
        st = mg["stats"]
        t_attr = "|".join(mg["types"])
        st_flag = "yes" if mg.get("starter") else "no"
        search = f"{mg['mega_name']} {mg['stone_name']} {' '.join(mg['types'])} {mg['ability_name_en']} {mg['ability_desc_en']} {'starter' if mg.get('starter') else ''}"
        name_extra = ""
        if sl == "mega-rayquaza":
            name_extra = f' · <a href="{BASE}mega-rayquaza-build/">Full Build Guide</a>'
        elif "Dragon" in mg["types"]:
            name_extra = f' · <a href="{BASE}traits/?trait=dragon">Dragon Trait</a>'
        elif "Fire" in mg["types"]:
            name_extra = f' · <a href="{BASE}traits/?trait=fire">Fire Trait</a>'
        rows.append(
            f'<tr id="mega-{sl}" data-filter-item data-slug="{sl}" data-name="{esc(mg["mega_name"])}" '
            f'data-type="{esc(t_attr)}" data-tier="{mg["tier"]}" data-starter="{st_flag}" '
            f'data-bst="{mg["bst"]}" data-spe="{st["spe"]}" data-atk="{max(st["atk"], st["spa"])}" data-search="{esc(search)}">'
            f'<td><strong>{esc(mg["mega_name"])}</strong><span class="sub-meta">{esc(mg["stone_name"])} · {esc(format_mega_tier(mg["tier"]))}{" · Starter" if mg.get("starter") else ""}{name_extra}</span></td>'
            f'<td>{type_pills(mg["types"])}</td>'
            f'<td><strong>{mg["bst"]}</strong><span class="sub-meta">HP {st["hp"]} / Atk {st["atk"]} / Def {st["def"]} / SpA {st["spa"]} / SpD {st["spd"]} / Spe {st["spe"]}</span></td>'
            f'<td><strong>{esc(mg["ability_name_en"])}:</strong> {esc(mg["ability_desc_en"])}</td></tr>'
        )

    faqs = [
        (f"How many Mega Evolutions are in Pokelike v{ver}?", f"Pokelike v{ver} contains {m['megas_count']} Mega Stones and {m['megas_count']} corresponding Mega Evolutions, each with updated 6-stat profiles and a dedicated Mega Ability."),
        ("How do you earn Mega Tokens and Mega Stones?", f"Clearing Stage 6 of Battle Tower Hardcore awards 1 Mega Token for standard Challenge MVP stones, while Charizardite X unlocks permanently by beating the Kalos Battle Tower Mega Charizard X event on Normal (until January 15, 2027). Check our Regions & Battle Tower page for the complete {m['tower_stages_count']}-stage Hardcore reward table."),
        ("Which Mega Evolutions are strongest for Battle Tower?", "Community clears favor Mega Blaziken (Attack scaling on ally KOs), Mega Charizard Y (Solar Flare burst), Mega Charizard X (Blue Flames Fire/Dragon +30% damage), Mega Blastoise (Double Barrel triggers on-hit effects twice), and Mega Kangaskhan (multi-hit synergy with Relics)."),
    ]

    top_bst = megas[0]
    answer = (
        f'<p>Pokelike v{esc(ver)} features <strong>{m["megas_count"]} Mega Evolutions</strong> ({m["starter_megas_count"]} Starter-eligible Megas), each granting a custom Mega Ability alongside upgraded stats (led in raw BST by <strong>{esc(top_bst["mega_name"])}</strong> at <strong>{top_bst["bst"]} BST</strong>). '
        'Filter all stones below by type, stone tier, starter eligibility, or sort by BST, Speed, and highest offensive stat.</p>'
        f'<div class="answer-actions">{external_btn(data["meta"]["official_site"], "Play Pokelike (pokelike.xyz)")}'
        f'<a class="pk-btn-sec" href="{BASE}regions-battle-tower/#tower-rewards">Stage 6 Mega Token Reward</a></div>'
    )

    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES)
    tier_opts = "".join(
        f'<option value="{esc(tv)}">{esc(format_mega_tier(tv))} ({cnt})</option>'
        for tv, cnt in m["mega_tier_counts"].items()
    )
    filter_ui = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="mg-q">Search Mega, Stone, or Ability</label>'
        '<input id="mg-q" type="search" data-filter-q placeholder="e.g. Charizard, Double Barrel, crit…"></div>'
        '<div class="filter-field"><label for="mg-type">Mega Type</label>'
        f'<select id="mg-type" data-filter-key="type"><option value="">All {len(ALL_TYPES)} types</option>{type_opts}</select></div>'
        '<div class="filter-field"><label for="mg-tier">Stone Tier</label>'
        f'<select id="mg-tier" data-filter-key="tier"><option value="">All tiers</option>{tier_opts}</select></div>'
        '<div class="filter-field"><label for="mg-starter">Starter Eligibility</label>'
        f'<select id="mg-starter" data-filter-key="starter"><option value="">All ({m["megas_count"]})</option>'
        f'<option value="yes">Starter Megas ({m["starter_megas_count"]})</option>'
        f'<option value="no">Non-Starter ({m["megas_count"] - m["starter_megas_count"]})</option></select></div>'
        '<div class="filter-field"><label for="mg-sort">Sort By</label>'
        '<select id="mg-sort" data-filter-sort><option value="bst">Highest BST</option><option value="atk">Highest Atk / SpA</option><option value="spe">Highest Speed</option><option value="name">Name (A–Z)</option></select></div>'
        '<button type="button" data-filter-reset>Reset</button>'
        f'<span class="filter-count" data-filter-count aria-live="polite">{m["megas_count"]} / {m["megas_count"]}</span>'
        "</div>"
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All {m["megas_count"]} Pokelike Mega Evolutions">'
        f'<table><thead><tr><th>Mega Form &amp; Stone</th><th>Type</th><th>BST &amp; Stats</th><th>Mega Ability (v{esc(ver)})</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div></div>'
    )

    sections = [
        ("all-megas", f"All {m['megas_count']} Mega Evolutions & Abilities", (
            img_fig("/assets/pokelike/frames/battle-tower-800.webp", "Pokelike Battle Tower Normal and Hardcore selector where Stage 6 Hardcore awards a Mega Token", eager=True)
            + f'<p>Every Mega Stone below replaces or adds a dedicated Mega Ability from Pokelike v{esc(ver)}. Pair Mega typing with matching <a href="{BASE}traits/">Battle Tower Traits</a> for compounded scaling, or jump to our deep breakdowns for <a href="{BASE}mega-rayquaza-build/">Mega Rayquaza</a>, <a href="{BASE}dragon-trait-build/">Dragon Trait Megas</a>, and <a href="{BASE}fire-trait-build/">Fire Trait Megas</a>.</p>'
            f"{filter_ui}"
        )),
        ("top-megas", "Standout Mega Evolutions by playstyle", (
            '<div class="pk-card-grid">'
            f'<div class="pk-card"><h3>Mega Rayquaza (Earth\'s Protector)</h3><p>Leads raw BST at 780 while canceling weaknesses/resistances and boosting Flying moves by +30%—fueling both <a href="{BASE}traits/?trait=dragon">Dragon</a> and <a href="{BASE}traits/?trait=flying">Flying</a> S-tier Traits. <a href="{BASE}mega-rayquaza-build/">Read Mega Rayquaza Build →</a></p></div>'
            f'<div class="pk-card"><h3>Mega Blastoise (Double Barrel)</h3><p>On-hit effects trigger twice—turning <a href="{BASE}traits/?trait=water">Water Trait</a> debuffs, Poison stacks, and proc-based Relics into double value every turn. <a href="{BASE}items-relics/?type=Water">Water Relics →</a></p></div>'
            f'<div class="pk-card"><h3>Mega Charizard X, Charizard Y &amp; Mega Blaziken</h3><p>High-BST Fire sweepers that pair naturally with <a href="{BASE}fire-trait-build/">Fire</a>, <a href="{BASE}dragon-trait-build/">Dragon</a>, and Flying S-tier Traits—Mega Charizard X (v{esc(ver)} Kalos event) adds Blue Flames (+30% Fire/Dragon adaptive hits), and owning both X and Y lets you choose at run start.</p></div>'
            "</div>"
            + img_fig("/assets/pokelike/frames/patch-notes-800.webp", f"Pokelike v{ver} Patch Notes screen detailing SpireMon Gen 2 and seasonal events")
            + img_fig("/assets/pokelike/frames/item-guide-800.webp", "Pokelike Item Guide listing Relics that pair with Mega Evolutions and type Traits")
        )),
        ("faq", "Frequently asked questions", faq_html(faqs)),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · PATCH v{ver} MEGA DATABASE",
        h1=f"Pokelike Mega Evolutions: All {m['megas_count']} Stones & Abilities",
        byline=f"Megabonk.org · Updated {m['checked_date_en']} · Patch v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}mega-evolutions/",
        title=f"Pokelike Mega Evolutions: All {m['megas_count']} Stones & Abilities (v{ver})",
        desc=f"Complete Pokelike v{ver} database of all {m['megas_count']} Mega Evolutions with 6-stat BST tables, Mega Stones, and exact Mega Ability descriptions.",
        body_html=main_html,
        version=ver,
        format_name="database",
        with_tools=True,
    )
    return html_out, faqs


def build_items(data: dict, m: dict) -> tuple:
    ver = m["version"]
    combined = []
    for it in data["held_items"]:
        combined.append({"cat": "Held", "name": it["name"], "desc": it["desc"], "types": [], "kit": "Held Item", "id": it["id"]})
    for it in data["usable_items"]:
        combined.append({"cat": "Usable", "name": it["name"], "desc": it["desc"], "types": [], "kit": "Usable Item", "id": it["id"]})
    for it in data["relics"]:
        combined.append({"cat": "Relic", "name": it["name"], "desc": it["desc"], "types": it["types"], "kit": it.get("kit") or "General", "id": it["id"]})

    cat_rank = {"Held": 3, "Usable": 2, "Relic": 1}
    rows = []
    for it in combined:
        sl = slugify(it["id"] or it["name"])
        t_attr = "|".join(it["types"]) if it["types"] else "General"
        search = f"{it['name']} {it['cat']} {it['desc']} {' '.join(it['types'])} {it['kit']}"
        rows.append(
            f'<tr id="item-{sl}" data-filter-item data-slug="{sl}" data-name="{esc(it["name"])}" '
            f'data-cat="{esc(it["cat"])}" data-catrank="{cat_rank.get(it["cat"], 0)}" data-type="{esc(t_attr)}" data-search="{esc(search)}">'
            f'<td><strong>{esc(it["name"])}</strong><span class="sub-meta">{esc(it["cat"])}</span></td>'
            f'<td>{type_pills(it["types"])}</td>'
            f'<td>{esc(it["desc"])}</td></tr>'
        )

    faqs = [
        (f"How many active items and Relics are in Pokelike v{ver}?", f"The v{ver} Item Guide contains {m['active_items_total']} active entries: {m['relics_count']} active Relics (excluding {m['retired_relics_count']} retired entries), {m['held_count']} Held Items, and {m['usable_count']} Usable Items (Sacred Ash, Rare Candy, Moon Stone, and TM)."),
        ("What are the best Held Items to prioritize in runs?", "Choice Band (+40% physical damage, −20% DEF), Choice Specs (+30% special damage), Metronome (lets dual-types attack with their other type plus +20% damage), Scope Lens (+30% crit chance), Lucky Egg (+1 extra level chance), and sustain staples like Leftovers or Eviolite lead most clears."),
        ("How do Relics differ from Held Items?", "Relics stay active in your bag for the rest of the run and often synergize with specific Pokémon types (such as Ability Capsule for Normal or Air Balloon for Flying), whereas Held Items equip onto an individual Pokémon."),
    ]

    answer = (
        f'<p>Search all <strong>{m["active_items_total"]} active Pokelike v{esc(ver)} items</strong>: '
        f'<strong>{m["relics_count"]} Relics (Passives)</strong>, <strong>{m["held_count"]} Held Items</strong>, and <strong>{m["usable_count"]} Usable Items</strong> (plus {m["retired_relics_count"]} retired relics excluded from active drops). '
        'Filter by category or synergy type below.</p>'
        f'<div class="answer-actions">{external_btn(data["meta"]["official_site"], "Play Pokelike (pokelike.xyz)")}'
        f'<a class="pk-btn-sec" href="{BASE}traits/">Match With {m["traits_count"]} Traits</a></div>'
    )

    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES)
    filter_ui = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="it-q">Search Item or Effect</label>'
        '<input id="it-q" type="search" data-filter-q placeholder="e.g. Choice Band, Leftovers, Eviolite, heal…"></div>'
        '<div class="filter-field"><label for="it-cat">Category</label>'
        f'<select id="it-cat" data-filter-key="cat"><option value="">All ({m["active_items_total"]})</option>'
        f'<option value="Relic">Relics / Passives ({m["relics_count"]})</option>'
        f'<option value="Held">Held Items ({m["held_count"]})</option>'
        f'<option value="Usable">Usable Items ({m["usable_count"]})</option></select></div>'
        '<div class="filter-field"><label for="it-type">Synergy Type</label>'
        f'<select id="it-type" data-filter-key="type"><option value="">All types</option><option value="General">General (No type lock)</option>{type_opts}</select></div>'
        '<div class="filter-field"><label for="it-sort">Sort By</label>'
        '<select id="it-sort" data-filter-sort><option value="catrank">Category (Held / Usable / Relic)</option><option value="name">Name (A–Z)</option></select></div>'
        '<button type="button" data-filter-reset>Reset</button>'
        f'<span class="filter-count" data-filter-count aria-live="polite">{m["active_items_total"]} / {m["active_items_total"]}</span>'
        "</div>"
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All {m["active_items_total"]} Pokelike active items and Relics">'
        f'<table><thead><tr><th>Item &amp; Category</th><th>Synergy Type</th><th>Exact Effect (v{esc(ver)})</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div></div>'
    )

    sections = [
        ("all-items", f"All {m['active_items_total']} active Relics, Held Items & Usables", (
            img_fig("/assets/pokelike/frames/item-guide-800.webp", f"Pokelike in-game Item Guide displaying {m['relics_count']} Relics with type badges and descriptions", eager=True)
            + f'<p>Quick filter presets: <a href="{BASE}items-relics/?type=Dragon">Dragon Relics</a> · <a href="{BASE}items-relics/?type=Fire">Fire Relics</a> · <a href="{BASE}items-relics/?type=Flying">Flying Relics</a> · <a href="{BASE}items-relics/?cat=Held">Held Items</a> · <a href="{BASE}items-relics/?cat=Usable">Usables</a>.</p>'
            + filter_ui
        )),
        ("priority-picks", "Highest-impact Held Items & Usables", (
            '<div class="pk-card-grid">'
            '<div class="pk-card"><h3>Damage Staples</h3><p><strong>Choice Band</strong> (+40% physical damage, −20% DEF), <strong>Choice Specs</strong> (+30% special damage), and <strong>Scope Lens</strong> (+30% crit) push sweepers past Gym Leader and Tower HP walls.</p></div>'
            '<div class="pk-card"><h3>Tempo &amp; Coverage</h3><p><strong>Lucky Egg</strong> (30% chance for +1 extra level after battles) prevents falling behind regional bosses, while <strong>Metronome</strong> lets dual-types attack with their secondary type at +20% damage.</p></div>'
            f'<div class="pk-card"><h3>{m["usable_count"]} Usable Consumables</h3><p><strong>Sacred Ash</strong> (full revive/heal), <strong>Rare Candy</strong> (+3 levels), <strong>Moon Stone</strong> (force-evolve regardless of level), and <strong>TM</strong> (+1 move tier upgrade).</p></div>'
            "</div>"
            + img_fig("/assets/pokelike/frames/battle-tower-800.webp", "Pokelike Battle Tower run modes where Relics stack passively across stages")
            + img_fig("/assets/pokelike/frames/patch-notes-800.webp", f"Pokelike v{ver} Patch Notes documenting active Relics and item balance updates")
        )),
        ("faq", "Frequently asked questions", faq_html(faqs)),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · PATCH v{ver} ITEM DATABASE",
        h1=f"Pokelike Items & Relics Database ({m['active_items_total']} Active)",
        byline=f"Megabonk.org · Updated {UPDATED_EN} · Patch v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}items-relics/",
        title=f"Pokelike Items & Relics Database: All {m['active_items_total']} Active (v{ver})",
        desc=f"Search all {m['relics_count']} Pokelike Relics, {m['held_count']} Held Items, and {m['usable_count']} Usable Items with exact v{ver} effects and type synergy tags.",
        body_html=main_html,
        version=ver,
        format_name="database",
        with_tools=True,
    )
    return html_out, faqs


def build_regions(data: dict, m: dict) -> tuple:
    ver = m["version"]
    region_rows = "".join(
        f'<tr id="region-{slugify(r["name"])}" data-filter-item data-slug="{slugify(r["name"])}" data-name="{esc(r["name"])}" '
        f'data-gen="{r["gen"]}" data-dex="{r["pokedex"]}" data-ach="{r["achievements"]}" data-search="{esc(r["name"] + " " + r["label"] + " " + r["starters"] + " " + r["notes"])}">'
        f'<td><strong>{esc(r["name"])}</strong><span class="sub-meta">{esc(r["label"])}</span></td>'
        f'<td>{r["pokedex"]}</td>'
        f'<td>{r["achievements"]}</td>'
        f'<td>{esc(r["starters"])}</td>'
        f'<td>{esc(r["notes"])}</td></tr>'
        for r in data["story_regions"]
    )
    hc_rows = "".join(
        f'<tr><td><strong>Stage {r["stage"]}</strong></td><td><strong>{esc(r["reward"])}</strong></td></tr>'
        for r in data["tower_hc_rewards"]
    )
    patch_rows = "".join(
        f'<tr><td><strong>v{esc(p["version"])}</strong></td><td>{esc(p["date"])}</td><td>{esc(p["title"])}</td></tr>'
        for p in data["patch_notes"]
    )

    faqs = [
        (f"How many Story regions are playable in Pokelike v{ver}?", f"Story mode includes {m['regions_count']} playable regions—Kanto, Johto, Hoenn, Sinnoh, Unova, and Kalos—totaling {m['story_dex_total']} regional Pokédex entries and {m['story_ach_total']} regional achievements."),
        ("How do you unlock Johto, Hoenn, Sinnoh, Unova, and Kalos?", "Regions unlock sequentially: clear Kanto first to open Johto, then progress through each generation in order across Story and Main Battle Towers."),
        (f"What is new in Pokelike v{ver} {m['patch_title']}?", f"Released {m['patch_date_en']}, v{ver} adds {m['og_spiremon_en']}, the {m['charx_event_en']} (with Mega ability Blue Flames: Fire or Dragon whichever hits harder, +30% damage), offline play from the menu, a dedicated Whole-Team Achievements section, and Alola Tower Poipole catches. In SpireMon Gen 2, {m['spiremon_route_rule_en']} and Level 5 {m['spiremon_l5_fallback_en']}."),
    ]

    answer = (
        f'<p>Pokelike v{esc(ver)} features <strong>{m["regions_count"]} Story regions</strong> (Kanto through Kalos, {m["story_dex_total"]} regional Pokédex slots and {m["story_ach_total"]} achievements) playable in Classic or Nuzlocke, '
        f'plus <strong>{m["tower_stages_count"]} Battle Tower Hardcore reward stages</strong> culminating in 1 Mega Token (Stage 6), 3 Aurora Eggs + 10,000 PD (Stage 7), 10 Ultra Tickets (Stage 8), and the Mega Charizard X Event Aurora Charmander starter (Stage 9, until Jan 15).</p>'
        f'<div class="answer-actions">{external_btn(data["meta"]["official_site"], "Play Pokelike (pokelike.xyz)")}'
        f'<a class="pk-btn-sec" href="{BASE}traits/">Battle Tower Traits Guide</a></div>'
    )

    region_filter = (
        '<div data-filter-root>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="rg-q">Search Region or Starter</label>'
        '<input id="rg-q" type="search" data-filter-q placeholder="e.g. Johto, Mudkip, Kalos, Froakie…"></div>'
        '<div class="filter-field"><label for="rg-sort">Sort Regions</label>'
        '<select id="rg-sort" data-filter-sort><option value="gen">Generation Order</option><option value="dex">Largest Pokédex</option><option value="ach">Most Achievements</option></select></div>'
        '<button type="button" data-filter-reset>Reset</button>'
        f'<span class="filter-count" data-filter-count aria-live="polite">{m["regions_count"]} / {m["regions_count"]}</span>'
        "</div>"
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All {m["regions_count"]} Pokelike Story regions">'
        '<table><thead><tr><th>Region</th><th>Pokédex</th><th>Achievements</th><th>Starters</th><th>Progression Notes</th></tr></thead>'
        f'<tbody>{region_rows}</tbody></table></div></div>'
    )

    sections = [
        ("story-regions", f"All {m['regions_count']} Story Regions (Classic & Nuzlocke)", (
            img_fig("/assets/pokelike/frames/story-regions-800.webp", f"Pokelike Story mode screen displaying Classic and Nuzlocke tabs and all {m['regions_count']} regional cards from Kanto to Kalos", eager=True)
            + region_filter
            + "<p><strong>Nuzlocke rule reminder:</strong> Any Pokémon that faints in Nuzlocke mode is lost permanently—except during Rival (Silver) battles, which spare fainted teammates as long as you win the fight.</p>"
        )),
        ("tower-rewards", f"Battle Tower & All {m['tower_stages_count']} Hardcore Rewards", (
            img_fig("/assets/pokelike/frames/battle-tower-800.webp", "Pokelike Battle Tower screen showing Normal and Hardcore modes with Kanto 63-starter counter")
            + f"<p>Battle Tower shifts the game from classic RPG progression to staged roguelike drafting: choose a starter from Pokémon you have caught, stack <a href=\"/pokelike/traits/\">{m['traits_count']} type Traits</a>, and push Normal or Hardcore stages for permanent currency and summon milestones:</p>"
            + '<div class="table-wrap" tabindex="0" role="region" aria-label="Battle Tower Hardcore stage rewards">'
            + f'<table><thead><tr><th>Hardcore Stage</th><th>Milestone Reward (v{esc(ver)})</th></tr></thead><tbody>{hc_rows}</tbody></table></div>'
        )),
        ("updates", f"Patch v{ver} {m['patch_title']} & Recent History", (
            img_fig("/assets/pokelike/frames/patch-notes-800.webp", f"Pokelike v{ver} Patch Notes modal highlighting OG SpireMon Gen 2 and Mega Charizard X")
            + f"<p>Pokelike v{esc(ver)} ({esc(m['patch_date'])}) introduces two major additions: <strong>OG SpireMon Gen 2</strong> ({esc(m['og_spiremon_en'])}) and the <strong>{esc(m['charx_event_en'])}</strong>, featuring new Mega ability <strong>Blue Flames</strong> (each attack is Fire or Dragon, whichever hits harder, for +30% damage). v{esc(ver)} also adds <strong>Offline play</strong> (download from the menu and sync progress back online), a dedicated whole-team Achievements section with in-run eligibility hints, and Alola Tower Poipole catches. Ongoing SpireMon Gen 2 runs keep the hotfix rule where {esc(m['spiremon_route_rule_en'])} and Level 5 {esc(m['spiremon_l5_fallback_en'])}.</p>"
            + '<div class="table-wrap" tabindex="0" role="region" aria-label="Recent Pokelike patch notes">'
            + f'<table><thead><tr><th>Version</th><th>Date</th><th>Release Title</th></tr></thead><tbody>{patch_rows}</tbody></table></div>'
        )),
        ("faq", "Frequently asked questions", faq_html(faqs)),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · PATCH v{ver} REGIONS & TOWER",
        h1="Pokelike Story Regions, Battle Tower & Hardcore Rewards",
        byline=f"Megabonk.org · Updated {m['checked_date_en']} · Patch v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}regions-battle-tower/",
        title=f"Pokelike Regions, Battle Tower & Hardcore Rewards (v{ver})",
        desc=f"All {m['regions_count']} Pokelike Story regions (Kanto–Kalos), Nuzlocke rules, {m['tower_stages_count']} Battle Tower Hardcore rewards, and v{ver} OG SpireMon Gen 2 & Mega Charizard X notes.",
        body_html=main_html,
        version=ver,
        format_name="database",
        with_tools=True,
    )
    return html_out, faqs


def build_es(data: dict, m: dict, email: str) -> tuple:
    ver = m["version"]
    max_t = m["max_trait_tiers"]
    top_megas = data["megas"][:8]
    mega_rows_es = "".join(
        f'<tr><td><strong>{esc(mg["mega_name"])}</strong><span class="sub-meta">{esc(mg["stone_name"])} · {mg["bst"]} BST</span></td>'
        f'<td>{type_pills(mg["types"])}</td>'
        f'<td><strong>{esc(mg["ability_name_es"])}:</strong> {esc(mg["ability_desc_es"])}</td></tr>'
        for mg in top_megas
    )
    top_traits_es = [t for t in data["traits"] if t["tier"] in ("S", "A")][:8]
    trait_rows_es = "".join(
        f'<tr><td><strong>{esc(t["name"])}</strong></td><td>{tier_badge(t["tier"])}</td><td>{esc((t.get("all_tiers") or [t["t1"]])[0])}</td><td>{esc((t.get("all_tiers") or [t["t6"]]*6)[5])}</td></tr>'
        for t in top_traits_es
    )
    faqs = [
        ("¿Cuál es la página oficial de Pokelike?", f"La web oficial de Pokelike es pokelike.xyz (versión v{ver} del {m['patch_date_es']}). Es un proyecto independiente de pokelike2.xyz / la app de MiniGames Labs, del dominio pokelite.app y del juego de supervivencia PokéLit (pokelit.0d4y.cc)."),
        ("¿Hace falta descargar APK para jugar a Pokelike en el móvil?", "No. Puedes jugar gratis directamente desde el navegador en pokelike.xyz en PC o móvil y añadirlo a la pantalla de inicio como PWA sin instalar APKs externos."),
        ("¿Cuáles son los mejores Traits en la Torre Batalla de Pokelike?", "Según las valoraciones comunitarias, Fuego (+1 a +12 etapas de Ataque y At. Esp. al inicio), Volador (+1 a +12 de Velocidad al equipo) y Dragón (+1 a +12 por KO) lideran los pisos altos; Acero (hasta 90% reducción de daño) y Fantasma (ejecución hasta 50% PS) destacan en Hardcore."),
        (f"¿Cuántas Megaevoluciones y Reliquias tiene Pokelike v{ver}?", f"La versión v{ver} incluye {m['megas_count']} Megaevoluciones con habilidades exclusivas y {m['active_items_total']} objetos activos ({m['relics_count']} Reliquias pasivas, {m['held_count']} objetos equipables y {m['usable_count']} consumibles)."),
        ("¿Qué recompensas da la Torre Batalla en modo Hardcore?", f"Superar las {m['tower_stages_count']} fases Hardcore otorga hasta 10.000 Pokédólares, Shards, 1 Mega Token en la fase 6, 3 Aurora Eggs en la fase 7, 10 Ultra Tickets en la fase 8 y un Charmander Aurora inicial (o Huevo Aurora) en la fase 9 del evento Mega-Charizard X hasta el 15 de enero."),
        ("¿Qué diferencia hay entre Pokelike y Pokelite?", f"Pokelike (pokelike.xyz) es el roguelike por turnos desarrollado por Beezy y equipo con Historia de {m['regions_count']} regiones, Torre Batalla de {m['traits_count']} Traits y Pokésort; pokelite.app es un dominio independiente externo a pokelike.xyz."),
    ]

    answer = (
        f'<p><strong>Pokelike</strong> es un roguelike gratuito de Pokémon para navegador en <strong>pokelike.xyz</strong> (parche <strong>v{esc(ver)}</strong>, {esc(m["patch_date_es"])}). '
        f'Esta guía en español reúne la ruta óptima para empezar, los mejores <strong>Traits</strong> de Torre Batalla ({m["traits_count"]} tipos hasta nivel {max_t}), <strong>{len(top_megas)} ejemplos destacados de Megaevoluciones</strong> con habilidades oficiales en español (de las {m["megas_count"]} totales en nuestra base EN) y las recompensas Hardcore.</p>'
        "<ol>"
        "<li><strong>Empieza en Historia (Kanto)</strong> y combate a todos los entrenadores para mantener el nivel sobre los gimnasios.</li>"
        f'<li><strong>Aplica los {m["traits_count"]} Traits en Torre Batalla</strong> usando Pokémon de doble tipo (Charizard, Gyarados, Dragonite) para doblar sinergias.</li>'
        f'<li><strong>Reclama recompensas diarias y eventos v{esc(ver)}</strong>: Pokésort diario (500 PD), OG SpireMon Gen 2 (69 cartas de Johto) y el evento Torre Batalla de Mega-Charizard X hasta el 15 de enero.</li>'
        "</ol>"
        f'<div class="answer-actions">{external_btn(data["meta"]["official_site"], "Jugar a Pokelike (pokelike.xyz)")}'
        f'<a class="pk-btn-sec" href="{BASE}traits/">Tabla completa de {m["traits_count"]} Traits (EN)</a></div>'
    )

    sections = [
        ("empezar", "Cómo empezar y ganar en tus primeras runs", (
            img_fig("/assets/pokelike/promo/home-hero-800.webp", f"Pantalla principal de Pokelike v{ver} con Historia, Torre Batalla, Desafíos, Ranked y Pokésort", eager=True)
            + "<ol>"
            "<li><strong>Prioriza combates contra entrenadores en el mapa.</strong> El nivel decide los gimnasios y el Alto Mando: evita quedarte por debajo del jefe de zona.</li>"
            "<li><strong>Equilibra tu equipo desde el principio (4–6 Pokémon).</strong> Cubre Fuego, Agua y Planta/Tierra antes de perseguir sweepers tardíos; en Torre Batalla mejora solo entre 3 y 6 pilares para no diluir tus Pokéballs.</li>"
            f'<li><strong>Aprovecha los {m["traits_count"]} Traits en Torre Batalla.</strong> Los Pokémon de doble tipo (como Charizard, Gyarados o Dragonite) suman puntos a ambos tipos a la vez. Consulta la <a href="{BASE}traits/">base de datos completa de Traits (EN)</a>.</li>'
            f'<li><strong>Combina Reliquias y objetos equipables clave.</strong> Choice Band (+40% daño físico, −20% DEF), Choice Specs (+30% especial), Lucky Egg y Leftovers marcan la diferencia en pisos altos — filtra los {m["active_items_total"]} objetos en <a href="{BASE}items-relics/">Items &amp; Relics (EN)</a>.</li>'
            f'<li><strong>Completa el Pokésort diario y las novedades de v{esc(ver)}.</strong> Pokésort otorga 500 Pokédólares al día; {esc(m["og_spiremon_es"])}. Además, en el {esc(m["charx_event_es"])}, y el menú ya permite jugar sin conexión. En SpireMon Gen 2 {esc(m["spiremon_route_rule_es"])} y el nivel 5 {esc(m["spiremon_l5_fallback_es"])}.</li>'
            "</ol>"
        )),
        ("traits-es", "Mejores Traits para Torre Batalla (Tier Comunitario S y A)", (
            img_fig("/assets/pokelike/frames/battle-tower-800.webp", "Selector de Torre Batalla en modo Normal y Hardcore de Pokelike")
            + f'<p>Los efectos de Nivel 1 y Nivel 6 provienen del cliente oficial v{esc(ver)}; la columna <strong>Tier (Comunidad)</strong> refleja la valoración editorial para Torre Batalla y Hardcore.</p>'
            + '<div class="table-wrap" tabindex="0" role="region" aria-label="Mejores Traits de Pokelike">'
            + f'<table><thead><tr><th>Tipo</th><th>Tier (Comunidad)</th><th>Nivel 1</th><th>Nivel 6</th></tr></thead><tbody>{trait_rows_es}</tbody></table></div>'
        )),
        ("megas-es", f"{len(top_megas)} Megaevoluciones destacadas en español y {m['active_items_total']} objetos", (
            img_fig("/assets/pokelike/frames/item-guide-800.webp", f"Guía de objetos dentro de Pokelike mostrando {m['relics_count']} Reliquias y sus sinergias de tipo")
            + f'<p>A continuación mostramos {len(top_megas)} ejemplos destacados con sus habilidades tomadas del diccionario español oficial de Pokelike v{esc(ver)}. Puedes consultar las {m["megas_count"]} Megaevoluciones completas en la base de datos en inglés <a href="{BASE}mega-evolutions/">Mega Evolutions (EN)</a> y filtrar los {m["active_items_total"]} objetos en <a href="{BASE}items-relics/">Items &amp; Relics (EN)</a>:</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Megaevoluciones destacadas en Pokelike">'
            f'<table><thead><tr><th>Mega y Piedra</th><th>Tipos</th><th>Habilidad Mega (Oficial ES)</th></tr></thead><tbody>{mega_rows_es}</tbody></table></div>'
        )),
        ("regiones-es", f"Las {m['regions_count']} regiones de Historia y recompensas Hardcore", (
            img_fig("/assets/pokelike/frames/story-regions-800.webp", f"Selector de las {m['regions_count']} regiones de Historia en Pokelike de Kanto a Kalos")
            + f"<p>El modo Historia abarca <strong>Kanto, Johto, Hoenn, Sinnoh, Unova y Kalos</strong> ({m['story_dex_total']} entradas de Pokédex y {m['story_ach_total']} logros). "
            f'En modo Nuzlocke cualquier Pokémon debilitado se pierde para siempre, excepto en combates contra el Rival (Silver) si ganas la batalla. Consulta la tabla completa de recompensas Hardcore (hasta Mega Token en fase 6, 10 Ultra Tickets en fase 8 y Charmander Aurora en la fase 9 del evento Mega-Charizard X) en <a href="{BASE}regions-battle-tower/">Regions &amp; Battle Tower (EN)</a>.</p>'
        )),
        ("faq", "Preguntas frecuentes", (
            faq_html(faqs)
            + f'<p>¿Encontraste algún cambio tras un nuevo parche? Escribe a <a href="mailto:{esc(email)}">{esc(email)}</a> o vuelve a la <a href="{BASE}">guía en inglés de Pokelike</a>.</p>'
        )),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · GUÍA EN ESPAÑOL · v{ver}",
        h1=f"Guía de Pokelike en Español (v{ver}): Traits, Megas y Torre Batalla",
        byline=f"Megabonk.org · Actualizado el {m['checked_date_es']} · Parche v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}es/",
        title=f"Guía Pokelike en Español (v{ver}): Traits, Megas y Torre",
        desc=f"Guía completa de Pokelike (pokelike.xyz v{ver}) en español: ruta para empezar, mejores Traits de Torre Batalla, {len(top_megas)} Megas en español y recompensas Hardcore.",
        body_html=main_html,
        version=ver,
        format_name="beginner",
        lang="es",
    )
    return html_out, faqs


def build_about(data: dict, m: dict, email: str) -> str:
    ver = m["version"]
    max_t = m["max_trait_tiers"]
    sections = [
        ("who", "About this Pokelike guide hub", (
            img_fig("/assets/pokelike/promo/home-hero-800.webp", f"Pokelike v{ver} browser game title screen covering Story, Battle Tower, Challenges, and Pokésort", eager=True)
            + f"<p>This Pokelike section on Megabonk.org is an independent fan reference covering <strong>pokelike.xyz</strong> (developed by Beezy and team). "
            "It is not affiliated with, endorsed by, or sponsored by Pokelike, Nintendo, Creatures, GAME FREAK, or The Pokémon Company.</p>"
        )),
        ("data", "How our Pokelike tables are maintained", (
            f"<p>All numerical tables—including all {m['traits_count']} Battle Tower Traits (Tier 1–{max_t}), {m['megas_count']} Mega Evolutions and abilities, "
            f"{m['active_items_total']} active Relics and items ({m['relics_count']} Relics, {m['held_count']} Held Items, {m['usable_count']} Usables), "
            f"{m['regions_count']} Story regions, and {m['tower_stages_count']} Hardcore Tower rewards—are extracted directly from the live Pokelike v{esc(ver)} ({esc(m['patch_date'])}) web client (bundle <code>{esc(m['bundle_hash'])}</code>, rechecked {esc(m['checked_date'])}) and updated when patches ship.</p>"
        )),
        ("corrections", "Corrections and contact", (
            f'<p>If a weekly Friday patch changes a Trait multiplier, Mega Ability, or item description, send a note to <a href="mailto:{esc(email)}">{esc(email)}</a> or visit the <a href="{BASE}contact/">Pokelike Contact page</a>.</p>'
        )),
    ]
    main_html = render_guide_main(
        eyebrow="POKELIKE · ABOUT",
        h1="About the Pokelike Guide Hub",
        byline=f"Megabonk.org · Updated {m['checked_date_en']} · Patch v{ver}",
        answer_html=f"<p>Independent player wiki and v{esc(ver)} reference databases for Pokelike (pokelike.xyz).</p>",
        sections=sections,
    )
    return render_shell(
        rel_url=f"{BASE}about/",
        title="About Our Pokelike Guide Hub | Megabonk.org",
        desc="How Megabonk.org compiles and updates Pokelike Traits, Mega Evolutions, Relics, and Battle Tower guides.",
        body_html=main_html,
        version=ver,
        format_name="",
        is_plain=True,
    )


def build_contact(data: dict, m: dict, email: str) -> str:
    ver = m["version"]
    sections = [
        ("email", "Report Pokelike updates or data corrections", (
            img_fig("/assets/pokelike/frames/patch-notes-800.webp", f"Pokelike v{ver} Patch Notes screen used to track weekly Friday updates", eager=True)
            + f'<p>Email <a href="mailto:{esc(email)}">{esc(email)}</a> with the subject line <strong>Pokelike v{esc(ver)} Correction</strong> to report:</p>'
            "<ul>"
            "<li>New or rebalanced Battle Tower Traits and Mega Abilities after weekly updates.</li>"
            "<li>Newly added or retired Relics, Held Items, or Story regions.</li>"
            "<li>Broken filters, layout issues, or translation corrections on the Spanish guide.</li>"
            "</ul>"
            '<p>For in-game account, save-file, or bug support, contact the game developers directly via the official Pokelike Discord linked in the footer.</p>'
        )),
    ]
    main_html = render_guide_main(
        eyebrow="POKELIKE · CONTACT",
        h1="Contact the Pokelike Guide Team",
        byline=f"Megabonk.org · Updated {UPDATED_EN}",
        answer_html=f'<p>Reach the Megabonk.org editorial team at <a href="mailto:{esc(email)}">{esc(email)}</a> for Pokelike wiki corrections.</p>',
        sections=sections,
    )
    return render_shell(
        rel_url=f"{BASE}contact/",
        title="Contact — Pokelike Guide Hub | Megabonk.org",
        desc="Contact Megabonk.org to report Pokelike patch changes, stat corrections, or database issues.",
        body_html=main_html,
        version=ver,
        format_name="",
        is_plain=True,
    )


def build_404(data: dict, m: dict) -> str:
    ver = m["version"]
    main_html = (
        '<main id="main" class="wrap">'
        '<header class="article-head"><p class="eyebrow">POKELIKE · 404</p>'
        "<h1>Page not found in the Pokelike guide</h1>"
        f'<div class="answer"><p>The Pokelike URL you opened does not exist. Jump directly to the <a href="{BASE}">Pokelike Hub</a>, '
        f'<a href="{BASE}traits/">All {m["traits_count"]} Traits</a>, <a href="{BASE}mega-evolutions/">All {m["megas_count"]} Mega Evolutions</a>, '
        f'or <a href="{BASE}items-relics/">{m["active_items_total"]} Items &amp; Relics</a>.</p></div></header>'
        "</main>"
    )
    return render_shell(
        rel_url=f"{BASE}404",
        title="404 — Pokelike Guide Not Found | Megabonk.org",
        desc="The requested Pokelike guide page could not be found. Browse the Pokelike hub, Traits, Megas, and Items databases.",
        body_html=main_html,
        version=ver,
        format_name="",
        is_404=True,
    )


def build_trait_build_page(data: dict, m: dict, trait_name: str, slug: str, pair_types: list) -> tuple:
    """Single-entity deep Trait Build guide derived 100% from data/pokelike-data.json."""
    ver = m["version"]
    max_t = m["max_trait_tiers"]
    tr = next((t for t in data["traits"] if t["name"].lower() == trait_name.lower()), data["traits"][0])
    t_name = tr["name"]
    t_slug = slugify(t_name)
    tiers = tr.get("all_tiers") or [tr["t1"], tr["t3"], tr["t6"], tr["t12"]]
    t1 = tiers[0]
    t6 = tiers[5] if len(tiers) > 5 else tiers[-1]
    t12 = tiers[-1]

    matching_megas = sorted(
        [mg for mg in data["megas"] if t_name in (mg.get("types") or [])],
        key=lambda x: (-int(x.get("bst") or 0), x["mega_name"]),
    )
    matching_relics = [r for r in data["relics"] if t_name in (r.get("types") or [])]

    tier_rows = "".join(
        f'<tr><td><strong>Tier {idx}</strong></td><td>{esc(val)}</td></tr>'
        for idx, val in enumerate(tiers, 1)
    )
    mega_rows = "".join(
        f'<tr><td><strong>{esc(mg["mega_name"])}</strong><span class="sub-meta">{esc(mg["stone_name"])} · {esc(format_mega_tier(mg["tier"]))}'
        + (f' · <a href="{BASE}mega-rayquaza-build/">Full Guide</a>' if slugify(mg["mega_name"]) == "mega-rayquaza" else f' · <a href="{BASE}mega-evolutions/?mega={slugify(mg["mega_name"])}">Inspect in DB</a>')
        + f'</span></td><td>{type_pills(mg["types"])}</td>'
        + f'<td><strong>{mg["bst"]}</strong><span class="sub-meta">HP {mg["stats"]["hp"]} / Atk {mg["stats"]["atk"]} / SpA {mg["stats"]["spa"]} / Spe {mg["stats"]["spe"]}</span></td>'
        + f'<td><strong>{esc(mg["ability_name_en"])}:</strong> {esc(mg["ability_desc_en"])}</td></tr>'
        for mg in matching_megas
    )
    relic_rows = "".join(
        f'<tr><td><strong>{esc(r["name"])}</strong><span class="sub-meta"><a href="{BASE}items-relics/?item={slugify(r["id"] or r["name"])}">Filter in Item DB</a></span></td>'
        f'<td>{type_pills(r["types"])}</td><td>{esc(r["desc"])}</td></tr>'
        for r in matching_relics
    )

    lead_mega = matching_megas[0] if matching_megas else data["megas"][0]
    pair_links = " and ".join(
        f'<a href="{BASE}traits/?trait={slugify(pt)}">{esc(pt)} Trait</a>' for pt in pair_types
    )
    pair_names = " + ".join(pair_types)
    faqs = [
        (
            f"What does the {t_name} Trait do at max Tier {len(tiers)} in Pokelike v{ver}?",
            f"At Tier 1 the {t_name} Trait grants {t1}; by Tier 6 it scales to {t6}; and at max Tier {len(tiers)} it reaches {t12}. {tr['summary']}",
        ),
        (
            f"Which Mega Evolution is strongest for a {t_name} Trait team?",
            f"In v{ver}, {len(matching_megas)} Mega Evolutions carry {t_name} typing, led in raw BST by {lead_mega['mega_name']} ({lead_mega['bst']} BST, {lead_mega['stone_name']}, {lead_mega['ability_name_en']}).",
        ),
        (
            f"How many {t_name}-synergy Relics exist in Pokelike v{ver}?",
            f"The live v{ver} Item Guide lists {len(matching_relics)} active Relics tagged with {t_name} synergy. You can filter every one directly in our Items & Relics database with ?type={t_name}.",
        ),
        (
            f"Which secondary Traits pair best with {t_name} in Battle Tower?",
            f"Dual-type {t_name} sweepers pair cleanly with {pair_names} Traits so a single party slot advances two Tier tracks at once without diluting Pokéball upgrades.",
        ),
    ]

    answer = (
        f'<p>The <strong>{esc(t_name)} Trait</strong> is rated <strong>Community {esc(tr["tier"])}-Tier</strong> in Pokelike v{esc(ver)}: '
        f'{esc(tr["summary"])} Scaling from <strong>{esc(t1)}</strong> (Tier 1) up to <strong>{esc(t12)}</strong> (Tier {len(tiers)}), '
        f'it connects with <strong>{len(matching_megas)} {esc(t_name)} Mega Evolutions</strong> (led by <strong>{esc(lead_mega["mega_name"])}</strong> at {lead_mega["bst"]} BST) '
        f'and <strong>{len(matching_relics)} {esc(t_name)}-tagged Relics</strong>.</p>'
        f'<div class="answer-actions">'
        f'<a class="pk-btn" href="{BASE}traits/?trait={esc(t_slug)}">Open {esc(t_name)} in Trait Table</a>'
        f'<a class="pk-btn-sec" href="{BASE}mega-evolutions/?type={esc(t_name)}">Filter {len(matching_megas)} {esc(t_name)} Megas</a>'
        f'<a class="pk-btn-sec" href="{BASE}items-relics/?type={esc(t_name)}">Filter {len(matching_relics)} {esc(t_name)} Relics</a>'
        f'</div>'
    )

    sections = [
        ("breakpoints", f"{t_name} Trait Tier 1–{len(tiers)} Exact Breakpoints (v{ver})", (
            img_fig("/assets/pokelike/frames/battle-tower-800.webp", f"Pokelike Battle Tower run screen where {t_name} Trait stacks up to Tier {len(tiers)}", eager=True)
            + f'<p>Every tier value below comes directly from the live Pokelike v{esc(ver)} client. Dual-type {esc(t_name)} Pokémon contribute points toward both types at once—pair with {pair_links} to hit high thresholds quickly.</p>'
            + f'<div class="table-wrap" tabindex="0" role="region" aria-label="{esc(t_name)} Trait tiers">'
            + f'<table><thead><tr><th>Trait Tier</th><th>Exact In-Game Effect (v{esc(ver)})</th></tr></thead><tbody>{tier_rows}</tbody></table></div>'
        )),
        ("megas", f"All {len(matching_megas)} {t_name} Mega Evolutions & Abilities", (
            img_fig("/assets/pokelike/frames/story-regions-800.webp", f"Pokelike Story regions selector for catching {t_name} starters and Mega candidates")
            + f'<p>All {len(matching_megas)} Mega Evolutions carrying the {esc(t_name)} type in v{esc(ver)}, sorted by Base Stat Total (BST). Open the <a href="{BASE}mega-evolutions/?type={esc(t_name)}">interactive Mega Evolutions filter pre-set to {esc(t_name)}</a> to sort by Speed or Stone Tier:</p>'
            + f'<div class="table-wrap" tabindex="0" role="region" aria-label="{esc(t_name)} Mega Evolutions">'
            + f'<table><thead><tr><th>Mega &amp; Stone</th><th>Types</th><th>BST &amp; Key Stats</th><th>Mega Ability (v{esc(ver)})</th></tr></thead><tbody>{mega_rows}</tbody></table></div>'
        )),
        ("relics", f"All {len(matching_relics)} {t_name}-Synergy Relics & Held Staples", (
            img_fig("/assets/pokelike/frames/item-guide-800.webp", f"Pokelike Item Guide listing {t_name} synergy Relics and passive triggers")
            + f'<p>Stacking {esc(t_name)}-tagged Relics multiplies your Trait tempo across multi-wave Battle Tower floors. Pair these {len(matching_relics)} passives with <a href="{BASE}items-relics/?cat=Held">Held Items</a> like Choice Band, Choice Specs, Scope Lens, or Leftovers:</p>'
            + f'<div class="table-wrap" tabindex="0" role="region" aria-label="{esc(t_name)} Relics">'
            + f'<table><thead><tr><th>Relic</th><th>Synergy Types</th><th>Exact Effect (v{esc(ver)})</th></tr></thead><tbody>{relic_rows}</tbody></table></div>'
        )),
        ("team-plan", f"Recommended {t_name} Battle Tower Pairings", (
            '<div class="pk-card-grid">'
            f'<div class="pk-card"><h3>Dual-Type Core ({esc(pair_names)})</h3><p>Anchor your 4–6 Pokémon roster with dual-type {esc(t_name)} sweepers so each slot advances {esc(t_name)} alongside {pair_links} simultaneously.</p></div>'
            f'<div class="pk-card"><h3>Mega Spike Timing</h3><p>Prioritize Stage 6 Hardcore for the guaranteed Mega Token (<a href="{BASE}regions-battle-tower/#tower-rewards">Hardcore reward table</a>), targeting <strong>{esc(lead_mega["mega_name"])}</strong> ({esc(lead_mega["stone_name"])}) or your highest-tier {esc(t_name)} Mega.</p></div>'
            f'<div class="pk-card"><h3>Related Deep Builds</h3><p>Compare this synergy against <a href="{BASE}dragon-trait-build/">Dragon Trait Build</a>, <a href="{BASE}fire-trait-build/">Fire Trait Build</a>, and our <a href="{BASE}mega-rayquaza-build/">Mega Rayquaza Guide</a>.</p></div>'
            "</div>"
        )),
        ("faq", "Frequently asked questions", faq_html(faqs)),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · PATCH v{ver} SYNERGY BUILD",
        h1=f"Pokelike {t_name} Trait Build Guide (v{ver}): Best Megas & Relics",
        byline=f"Megabonk.org · Updated {m['checked_date_en']} · Patch v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}{slug}/",
        title=f"Pokelike {t_name} Trait Build Guide (v{ver}): {len(matching_megas)} Megas & {len(matching_relics)} Relics",
        desc=f"Complete Pokelike v{ver} {t_name} Trait build guide: all {len(tiers)} exact tiers, all {len(matching_megas)} {t_name} Mega Evolutions, {len(matching_relics)} synergy Relics, and Battle Tower pairings.",
        body_html=main_html,
        version=ver,
        format_name="other",
        with_tools=False,
    )
    return html_out, faqs


def build_mega_rayquaza_page(data: dict, m: dict) -> tuple:
    """Single-entity deep Mega Rayquaza guide derived 100% from data/pokelike-data.json."""
    ver = m["version"]
    ray = next((mg for mg in data["megas"] if slugify(mg["mega_name"]) == "mega-rayquaza"), data["megas"][0])
    st = ray["stats"]
    ray_types = ray.get("types") or ["Dragon", "Flying"]
    trait_objs = [t for t in data["traits"] if t["name"] in ray_types]
    if not trait_objs:
        trait_objs = data["traits"][:2]
    relics_both = [r for r in data["relics"] if any(tp in (r.get("types") or []) for tp in ray_types)]
    peers = sorted(data["megas"], key=lambda x: (-int(x.get("bst") or 0), x["mega_name"]))[:6]

    trait_cards = "".join(
        f'<div class="pk-card"><h3>{esc(t["name"])} Trait ({esc(t["tier"])}-Tier)</h3>'
        f'<p>{esc(t["summary"])} <strong>T1:</strong> {esc((t.get("all_tiers") or [t["t1"]])[0])} · '
        f'<strong>T6:</strong> {esc((t.get("all_tiers") or [t["t6"]]*6)[5])} · '
        f'<strong>Max:</strong> {esc((t.get("all_tiers") or [t["t12"]])[-1])}. '
        f'<a href="{BASE}traits/?trait={slugify(t["name"])}">Full {esc(t["name"])} tiers →</a></p></div>'
        for t in trait_objs
    )
    relic_rows = "".join(
        f'<tr><td><strong>{esc(r["name"])}</strong><span class="sub-meta"><a href="{BASE}items-relics/?item={slugify(r["id"] or r["name"])}">Inspect in Item DB</a></span></td>'
        f'<td>{type_pills(r["types"])}</td><td>{esc(r["desc"])}</td></tr>'
        for r in relics_both[:16]
    )
    peer_rows = "".join(
        f'<tr><td><strong>{esc(mg["mega_name"])}</strong><span class="sub-meta">{esc(mg["stone_name"])} · {esc(format_mega_tier(mg["tier"]))}</span></td>'
        f'<td>{type_pills(mg["types"])}</td><td><strong>{mg["bst"]}</strong> (Atk {mg["stats"]["atk"]} / SpA {mg["stats"]["spa"]} / Spe {mg["stats"]["spe"]})</td>'
        f'<td><strong>{esc(mg["ability_name_en"])}:</strong> {esc(mg["ability_desc_en"])}</td></tr>'
        for mg in peers
    )

    faqs = [
        (
            f"What is {ray['mega_name']}'s Mega Stone and Mega Ability in Pokelike v{ver}?",
            f"{ray['mega_name']} uses {ray['stone_name']} (Stone Tier {ray['tier']}) and gains the unique ability {ray['ability_name_en']}: {ray['ability_desc_en']}",
        ),
        (
            f"What are {ray['mega_name']}'s exact stats in Pokelike v{ver}?",
            f"{ray['mega_name']} reaches {ray['bst']} BST with HP {st['hp']}, Attack {st['atk']}, Defense {st['def']}, Sp.Attack {st['spa']}, Sp.Defense {st['spd']}, and Speed {st['spe']}.",
        ),
        (
            f"Which Traits and Relics work best with {ray['mega_name']}?",
            f"Because {ray['mega_name']} is {'/'.join(ray_types)}, every slot advances both traits simultaneously—combining {len(relics_both)} active {'/'.join(ray_types)} Relics across Battle Tower runs.",
        ),
        (
            f"How do you get Mega Stones like {ray['stone_name']} in Pokelike?",
            f"Clear Stage 6 of Battle Tower Hardcore for a guaranteed Mega Token and watch Mega Weekend or seasonal events; see our Regions & Battle Tower guide for all {m['tower_stages_count']} Hardcore milestones.",
        ),
    ]

    answer = (
        f'<p><strong>{esc(ray["mega_name"])}</strong> sits at the top of Pokelike v{esc(ver)} raw power with <strong>{ray["bst"]} BST</strong> '
        f'(<strong>{st["atk"]} Atk / {st["spa"]} SpA / {st["spe"]} Spe</strong>), unlocked via <strong>{esc(ray["stone_name"])}</strong> (Tier {ray["tier"]}). '
        f'Its Mega Ability <strong>{esc(ray["ability_name_en"])}</strong>—{esc(ray["ability_desc_en"])}—turns dual {"/".join(ray_types)} scaling into an unresisted Battle Tower sweeper.</p>'
        f'<div class="answer-actions">'
        f'<a class="pk-btn" href="{BASE}mega-evolutions/?mega={slugify(ray["mega_name"])}">Inspect in Mega DB</a>'
        f'<a class="pk-btn-sec" href="{BASE}dragon-trait-build/">Dragon Trait Build</a>'
        f'<a class="pk-btn-sec" href="{BASE}items-relics/?type=Flying">Filter Flying Relics</a>'
        f'</div>'
    )

    sections = [
        ("stats-ability", f"{ray['mega_name']} Stats, Stone & Mega Ability (v{ver})", (
            img_fig("/assets/pokelike/promo/home-hero-800.webp", f"Pokelike v{ver} hub highlighting Battle Tower and Ranked modes where {ray['mega_name']} excels", eager=True)
            + '<div class="table-wrap" tabindex="0" role="region" aria-label="Mega Rayquaza full stat profile">'
            + '<table><thead><tr><th>Stone &amp; Tier</th><th>Types</th><th>BST</th><th>HP</th><th>Atk</th><th>Def</th><th>SpA</th><th>SpD</th><th>Spe</th></tr></thead>'
            + f'<tbody><tr><td><strong>{esc(ray["stone_name"])}</strong> (Tier {ray["tier"]})</td><td>{type_pills(ray_types)}</td>'
            + f'<td><strong>{ray["bst"]}</strong></td><td>{st["hp"]}</td><td>{st["atk"]}</td><td>{st["def"]}</td><td>{st["spa"]}</td><td>{st["spd"]}</td><td>{st["spe"]}</td></tr></tbody></table></div>'
            + f'<p><strong>{esc(ray["ability_name_en"])} (v{esc(ver)}):</strong> {esc(ray["ability_desc_en"])}</p>'
        )),
        ("trait-synergy", "Dual S-Tier Trait Scaling (Dragon + Flying)", (
            img_fig("/assets/pokelike/frames/battle-tower-800.webp", "Pokelike Battle Tower Normal and Hardcore screen for stacking Dragon and Flying Traits")
            + f'<div class="pk-card-grid">{trait_cards}</div>'
            + f'<p>Because {esc(ray["mega_name"])} carries both {" and ".join(ray_types)} types, it advances both S-tier Battle Tower tracks at the same time. Combine with <a href="{BASE}fire-trait-build/">Fire Trait</a> (e.g. Mega Charizard Y) for turn-1 Attack/Sp.Attack stages plus turn-1 Speed stages.</p>'
        )),
        ("best-relics", f"Top {len(relics_both[:16])} Dragon & Flying Relics (of {len(relics_both)} Matching)", (
            img_fig("/assets/pokelike/frames/item-guide-800.webp", "Pokelike Item Guide showcasing Dragon and Flying synergy Relics")
            + f'<p>Filter the complete list in our <a href="{BASE}items-relics/?type=Dragon">Dragon Relics filter</a> or <a href="{BASE}items-relics/?type=Flying">Flying Relics filter</a>. Top synergies for {esc(ray["mega_name"])}:</p>'
            + '<div class="table-wrap" tabindex="0" role="region" aria-label="Best Relics for Mega Rayquaza">'
            + f'<table><thead><tr><th>Relic</th><th>Synergy Types</th><th>Exact Effect (v{esc(ver)})</th></tr></thead><tbody>{relic_rows}</tbody></table></div>'
        )),
        ("bst-comparison", "Top High-BST Mega Comparison", (
            f'<p>How {esc(ray["mega_name"])} compares against the highest-BST Mega Evolutions in Pokelike v{esc(ver)} (<a href="{BASE}mega-evolutions/?sort=bst">sort all {m["megas_count"]} Megas by BST →</a>):</p>'
            + '<div class="table-wrap" tabindex="0" role="region" aria-label="Top BST Mega Evolutions comparison">'
            + f'<table><thead><tr><th>Mega &amp; Stone</th><th>Types</th><th>BST &amp; Offenses</th><th>Mega Ability (v{esc(ver)})</th></tr></thead><tbody>{peer_rows}</tbody></table></div>'
        )),
        ("faq", "Frequently asked questions", faq_html(faqs)),
    ]

    main_html = render_guide_main(
        eyebrow=f"POKELIKE · PATCH v{ver} MEGA BUILD",
        h1=f"Pokelike {ray['mega_name']} Build Guide (v{ver}): Stone, Traits & Relics",
        byline=f"Megabonk.org · Updated {m['checked_date_en']} · Patch v{ver}",
        answer_html=answer,
        sections=sections,
    )
    html_out = render_shell(
        rel_url=f"{BASE}mega-rayquaza-build/",
        title=f"Pokelike {ray['mega_name']} Build Guide (v{ver}): {ray['bst']} BST, Traits & Relics",
        desc=f"Complete Pokelike v{ver} {ray['mega_name']} guide: {ray['stone_name']} unlock path, {ray['ability_name_en']} mechanics, Dragon & Flying Trait scaling, and top Relics.",
        body_html=main_html,
        version=ver,
        format_name="other",
        with_tools=False,
    )
    return html_out, faqs


def build_manifest_dict(data: dict, m: dict) -> dict:
    ver = m["version"]
    max_t = m["max_trait_tiers"]
    return {
        "_note": "Pokelike (pokelike.xyz) game-section page manifest. Derived from data/pokelike-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Pokelike",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "traits", "label": "Traits"},
            {"id": "megas", "label": "Mega Evolutions"},
            {"id": "items", "label": "Items & Relics"},
            {"id": "regions", "label": "Regions & Tower"},
            {"id": "es", "label": "Español"},
            {"id": "about", "label": "About"},
        ],
        "nav": ["traits", "mega-evolutions", "items-relics", "regions-battle-tower", "es"],
        "footer": {
            "tagline": f"Patch v{ver} guide for Pokelike (pokelike.xyz): {m['traits_count']} Traits, {m['megas_count']} Mega Evolutions, {m['active_items_total']} active items, and {m['regions_count']} Story regions.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with Pokelike, Nintendo, Creatures, GAME FREAK, or The Pokémon Company.",
            "version": f"Patch v{ver} ({m['patch_date']})",
            "columns": [
                {
                    "label": "Databases",
                    "sections": [],
                    "links": [
                        {"label": f"All {m['traits_count']} Traits (Tier 1–{max_t})", "href": f"{BASE}traits/"},
                        {"label": f"All {m['megas_count']} Mega Evolutions", "href": f"{BASE}mega-evolutions/"},
                        {"label": f"{m['active_items_total']} Items & Relics", "href": f"{BASE}items-relics/"},
                        {"label": f"{m['regions_count']} Regions & Battle Tower", "href": f"{BASE}regions-battle-tower/"},
                    ],
                },
                {
                    "label": "Guides & Languages",
                    "sections": [],
                    "links": [
                        {"label": "Pokelike Starting Hub", "href": BASE},
                        {"label": "Dragon Trait Build", "href": f"{BASE}dragon-trait-build/"},
                        {"label": "Fire Trait Build", "href": f"{BASE}fire-trait-build/"},
                        {"label": "Mega Rayquaza Build", "href": f"{BASE}mega-rayquaza-build/"},
                        {"label": "Guía en Español (ES)", "href": f"{BASE}es/"},
                        {"label": f"v{ver} Patch Notes", "href": f"{BASE}regions-battle-tower/#updates"},
                        {"label": "Hardcore Tower Rewards", "href": f"{BASE}regions-battle-tower/#tower-rewards"},
                    ],
                },
            ],
            "official": [
                {"label": "Play Pokelike (pokelike.xyz)", "href": data["meta"]["official_site"]},
                {"label": "Official Discord", "href": data["meta"]["discord"]},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/games/"},
            ],
        },
        "pages": [
            {"slug": "", "title": f"Pokelike Guide & Wiki (v{ver})", "section": "home", "nav_label": "Overview", "updated": m["checked_date"]},
            {"slug": "traits", "title": f"All {m['traits_count']} Battle Tower Traits", "section": "traits", "nav_label": "Traits", "updated": BUILD_DATE, "related": ["mega-evolutions", "items-relics", "regions-battle-tower", "es"]},
            {"slug": "mega-evolutions", "title": f"All {m['megas_count']} Mega Evolutions", "section": "megas", "nav_label": "Megas", "updated": m["checked_date"], "related": ["traits", "items-relics", "regions-battle-tower", "es"]},
            {"slug": "items-relics", "title": f"{m['active_items_total']} Items & Relics", "section": "items", "nav_label": "Items & Relics", "updated": BUILD_DATE, "related": ["traits", "mega-evolutions", "regions-battle-tower", "es"]},
            {"slug": "regions-battle-tower", "title": f"{m['regions_count']} Regions & Battle Tower", "section": "regions", "nav_label": "Regions & Tower", "updated": m["checked_date"], "related": ["traits", "mega-evolutions", "items-relics", "es"]},
            {"slug": "dragon-trait-build", "title": f"Dragon Trait Build Guide (v{ver})", "section": "traits", "nav_label": "Dragon Build", "updated": m["checked_date"], "related": ["traits", "mega-rayquaza-build", "fire-trait-build", "mega-evolutions", "items-relics"]},
            {"slug": "fire-trait-build", "title": f"Fire Trait Build Guide (v{ver})", "section": "traits", "nav_label": "Fire Build", "updated": m["checked_date"], "related": ["traits", "dragon-trait-build", "mega-evolutions", "items-relics"]},
            {"slug": "mega-rayquaza-build", "title": f"Mega Rayquaza Build Guide (v{ver})", "section": "megas", "nav_label": "Mega Rayquaza", "updated": m["checked_date"], "related": ["mega-evolutions", "dragon-trait-build", "traits", "items-relics"]},
            {"slug": "es", "title": "Guía de Pokelike en Español", "section": "es", "nav_label": "Español", "updated": m["checked_date"], "related": ["traits", "mega-evolutions", "items-relics", "regions-battle-tower"]},
            {"slug": "about", "title": "About Pokelike Guide Hub", "section": "about", "plain": True, "updated": m["checked_date"]},
            {"slug": "contact", "title": "Contact Pokelike Guide Team", "section": "about", "plain": True, "updated": BUILD_DATE},
        ],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"],
            "exclude": ["about", "contact"],
        },
    }


def render_all(data: dict, email: str) -> tuple:
    m = compute_metrics(data)
    outputs = {}
    faqs = {}

    h_home, f_home = build_home(data, m, email)
    outputs[f"{GAME}/index.html"] = h_home
    faqs[f"{GAME}/index.html"] = f_home

    h_tr, f_tr = build_traits(data, m)
    outputs[f"{GAME}/traits/index.html"] = h_tr
    faqs[f"{GAME}/traits/index.html"] = f_tr

    h_mg, f_mg = build_megas(data, m)
    outputs[f"{GAME}/mega-evolutions/index.html"] = h_mg
    faqs[f"{GAME}/mega-evolutions/index.html"] = f_mg

    h_it, f_it = build_items(data, m)
    outputs[f"{GAME}/items-relics/index.html"] = h_it
    faqs[f"{GAME}/items-relics/index.html"] = f_it

    h_rg, f_rg = build_regions(data, m)
    outputs[f"{GAME}/regions-battle-tower/index.html"] = h_rg
    faqs[f"{GAME}/regions-battle-tower/index.html"] = f_rg

    h_drg, f_drg = build_trait_build_page(data, m, "Dragon", "dragon-trait-build", ["Flying", "Fire"])
    outputs[f"{GAME}/dragon-trait-build/index.html"] = h_drg
    faqs[f"{GAME}/dragon-trait-build/index.html"] = f_drg

    h_fir, f_fir = build_trait_build_page(data, m, "Fire", "fire-trait-build", ["Flying", "Dragon"])
    outputs[f"{GAME}/fire-trait-build/index.html"] = h_fir
    faqs[f"{GAME}/fire-trait-build/index.html"] = f_fir

    h_ray, f_ray = build_mega_rayquaza_page(data, m)
    outputs[f"{GAME}/mega-rayquaza-build/index.html"] = h_ray
    faqs[f"{GAME}/mega-rayquaza-build/index.html"] = f_ray

    h_es, f_es = build_es(data, m, email)
    outputs[f"{GAME}/es/index.html"] = h_es
    faqs[f"{GAME}/es/index.html"] = f_es

    outputs[f"{GAME}/about/index.html"] = build_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = build_contact(data, m, email)
    outputs[f"{GAME}/404.html"] = build_404(data, m)

    return outputs, faqs, m


def sync_404_shell_html(hub_html: str, html_404: str) -> str:
    m_hdr = re.search(r'<header class="top">.*?</header>', hub_html, re.S)
    m_ftr = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, re.S)
    if not m_hdr or not m_ftr:
        raise RuntimeError("Missing header/footer in hub HTML for 404 sync")
    clean_hdr = re.sub(r'\s+aria-current="page"', "", m_hdr.group(0))
    out, n1 = re.subn(r'<header class="top">.*?</header>', lambda _: clean_hdr, html_404, count=1, flags=re.S)
    out, n2 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', lambda _: m_ftr.group(0), out, count=1, flags=re.S)
    if n1 != 1 or n2 != 1:
        raise RuntimeError("Failed syncing 404 header/footer shell")
    return out


def sync_integrations() -> None:
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/traits/index.html",
        f"{GAME}/mega-evolutions/index.html",
        f"{GAME}/items-relics/index.html",
        f"{GAME}/regions-battle-tower/index.html",
        f"{GAME}/dragon-trait-build/index.html",
        f"{GAME}/fire-trait-build/index.html",
        f"{GAME}/mega-rayquaza-build/index.html",
        f"{GAME}/es/index.html",
    ]
    tool_pages = [
        f"{GAME}/traits/index.html",
        f"{GAME}/mega-evolutions/index.html",
        f"{GAME}/items-relics/index.html",
        f"{GAME}/regions-battle-tower/index.html",
    ]
    for item in obj.get("integrations", []):
        if item.get("id") in ("nitropay-stub", "nitropay-loader", "nitropay-units"):
            orig = item.get("include", [])
            first_idx = next((i for i, x in enumerate(orig) if x.startswith(f"{GAME}/")), None)
            inc = [x for x in orig if not x.startswith(f"{GAME}/")]
            if first_idx is None:
                inc.extend(ordinary_pages)
            else:
                inc[first_idx:first_idx] = ordinary_pages
            item["include"] = inc

    tools_v = asset_hash(f"assets/{GAME}/tools.js")
    tool_id = f"{GAME}-tools"
    tool_entry = {
        "id": tool_id,
        "kind": "functional",
        "enabled": True,
        "authorization": f"{BUILD_DATE} PKLK-EXEC local read-only database filters for Pokelike Traits, Mega Evolutions, Items & Relics, and Story Regions; zero network or storage.",
        "include": tool_pages,
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {"src": f"/assets/{GAME}/tools.js?v={tools_v}"},
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    ints = obj.get("integrations", [])
    first_tool_idx = next((i for i, it in enumerate(ints) if it.get("id") == tool_id), None)
    if first_tool_idx is None:
        ints.append(tool_entry)
    else:
        ints[first_tool_idx] = tool_entry

    cur_rev = str(obj.get("review_date", ""))
    if not cur_rev or cur_rev < BUILD_DATE:
        obj["review_date"] = BUILD_DATE
    cur_ref = str(obj.get("change_reference", ""))
    cur_ref_date = cur_ref[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", cur_ref) else ""
    if not cur_ref_date or cur_ref_date < BUILD_DATE:
        obj["change_reference"] = f"{BUILD_DATE} PKLK-EXEC: add Pokelike GAME_HUB (6 ordinary NitroPay Site 2373 + 4 local functional tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">Pokelike (pokelike.xyz) local filters and databases</h2>'
        f'<p>Updated 26 Dec 2026. The Pokelike {m["traits_count"]}-Trait table filter, {m["megas_count"]}-Mega Evolutions search, {m["active_items_total"]}-item Relics &amp; Held Items filter, and {m["regions_count"]}-region Story search run locally in your browser memory only. '
        'Optional URL parameters such as ?trait=, ?tier=, ?type=, ?starter=, ?cat=, or ?q= pre-select local rows without storing personal data, writing browser storage, or connecting to pokelike.xyz or Discord accounts. '
        "Ordinary Pokelike guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373), Google Analytics, and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. "
        "External links to pokelike.xyz and Discord open third-party platforms governed by their own privacy policies.</p>"
    )


def sync_privacy_policy(m: dict) -> None:
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = build_privacy_block(m)
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Pokelike block in privacy-policy.html")
    else:
        if "</body>" not in txt:
            raise RuntimeError("Missing </body> in privacy-policy.html")
        txt = txt.replace("</body>", block + "\n</body>", 1)
    write_preserving_eol(p, txt)


def sync_pages_list() -> None:
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    prefix = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith(prefix)), None)
    lines = [ln for ln in orig_lines if not ln.startswith(prefix)]
    new_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}traits/",
        f"{SITE}{BASE}mega-evolutions/",
        f"{SITE}{BASE}items-relics/",
        f"{SITE}{BASE}regions-battle-tower/",
        f"{SITE}{BASE}dragon-trait-build/",
        f"{SITE}{BASE}fire-trait-build/",
        f"{SITE}{BASE}mega-rayquaza-build/",
        f"{SITE}{BASE}es/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/home-hero-800.webp")
    return {
        "id": GAME,
        "name": "Pokelike",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": f"Pokelike v{m['version']} pixel-art title screen showing Story, Battle Tower, Challenges, Ranked, and Pokésort",
        "summary": f"v{m['version']} Pokelike wiki: all {m['traits_count']} Battle Tower Traits (Tier 1–{m['max_trait_tiers']}), {m['megas_count']} Mega Evolutions, {m['active_items_total']} Relics & items, {m['regions_count']} regions & Spanish guide.",
        "credit": "Official gameplay imagery © Pokelike / Nintendo / Creatures / GAME FREAK.",
        "action": "Traits & Megas",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["meta"]["official_site"],
        "host": "pokelike.xyz · official site",
        "original_image": f"/assets/{GAME}/promo/home-hero-800.webp",
    }


def sync_discovery(data: dict, m: dict) -> None:
    p = ROOT / "data/game-sections.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    entry = build_discovery_entry(data, m)
    first_idx = next((i for i, x in enumerate(arr) if x.get("id") == GAME), None)
    arr = [x for x in arr if x.get("id") != GAME]
    if first_idx is None:
        arr.append(entry)
    else:
        arr.insert(first_idx, entry)
    write_preserving_eol(p, json.dumps(arr, indent=2, ensure_ascii=False) + "\n")

    gp = ROOT / "data/games-index-groups.json"
    if gp.exists():
        gobj = json.loads(gp.read_text(encoding="utf-8"))
        for grp in gobj.get("groups", []):
            if grp.get("id") == "pokemon":
                ids = list(dict.fromkeys(grp.get("ids", [])))
                if GAME not in ids:
                    ids.append(GAME)
                grp["ids"] = ids
                break
        write_preserving_eol(gp, json.dumps(gobj, indent=2, ensure_ascii=False) + "\n")


def sync_game_seo(faqs_by_rel: dict, html_by_rel=None, apply_edit: bool = True) -> None:
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/traits/index.html",
            f"{GAME}/mega-evolutions/index.html",
            f"{GAME}/items-relics/index.html",
            f"{GAME}/regions-battle-tower/index.html",
            f"{GAME}/dragon-trait-build/index.html",
            f"{GAME}/fire-trait-build/index.html",
            f"{GAME}/mega-rayquaza-build/index.html",
            f"{GAME}/es/index.html",
            f"{GAME}/about/index.html",
            f"{GAME}/contact/index.html",
            f"{GAME}/404.html",
        ]
        for rel in all_rel:
            html_s = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(game_seo.candidates(html_s))
            lang_rev = (
                "Reciprocal EN/ES hub pair verified between /pokelike/ and /pokelike/es/."
                if rel in (f"{GAME}/index.html", f"{GAME}/es/index.html")
                else "No equivalent translated page."
            )
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_pokelike.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": lang_rev,
            }

    groups = obj.get("groups", [])
    grp_id = f"{GAME}-hub-en-es"
    new_grp = {
        "id": grp_id,
        "pages": {
            "en": f"{GAME}/index.html",
            "es": f"{GAME}/es/index.html",
        },
    }
    g_idx = next((i for i, g in enumerate(groups) if g.get("id") == grp_id), None)
    if g_idx is None:
        groups.append(new_grp)
    else:
        groups[g_idx] = new_grp
    obj["groups"] = groups

    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    game_seo.settings.cache_clear()
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith(f"{GAME}/")]:
            fp = ROOT / rel
            raw = fp.read_text(encoding="utf-8")
            updated_html = game_seo.edit(fp, raw)
            if updated_html != raw:
                write_html(fp, updated_html, encoding="utf-8")


def build() -> None:
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m = render_all(data, email)

    manifest_path = ROOT / f"data/{GAME}-pages.json"
    write_preserving_eol(manifest_path, json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n")

    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)
    sync_integrations()
    sync_privacy_policy(m)
    sync_discovery(data, m)
    sync_pages_list()

    for rel, html_s in outputs.items():
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html_s, encoding="utf-8")

    rc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--sync-dates"],
        check=False,
    )
    if rc.returncode != 0:
        raise RuntimeError(f"register_page.py failed with exit code {rc.returncode}")

    hub_html = (ROOT / f"{GAME}/index.html").read_text(encoding="utf-8")
    p404 = ROOT / f"{GAME}/404.html"
    write_html(p404, sync_404_shell_html(hub_html, p404.read_text(encoding="utf-8")), encoding="utf-8")

    sync_game_seo(faqs, apply_edit=True)

    gidx_script = ROOT / "scripts/build_games_index.py"
    if gidx_script.exists():
        grc = subprocess.run([sys.executable, str(gidx_script)], check=False)
        if grc.returncode != 0:
            raise RuntimeError(f"build_games_index.py failed with exit code {grc.returncode}")

    chk = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--check"],
        check=False,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"register_page.py --check failed with exit code {chk.returncode}")

    print(f"Built {GAME}: {len(outputs)} pages synced and verified.")


def self_test() -> None:
    """Explicit exception-raising single-source & mutation assertions (00 §0.2)."""
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m0 = render_all(data, email)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    for rel, html_s in outputs.items():
        must("<figcaption" not in html_s, f"unreviewed figcaption in {rel}")
        id_list = re.findall(r'(?<![A-Za-z0-9_-])id="([^"]+)"', html_s)
        dupes = sorted({i for i in id_list if id_list.count(i) > 1})
        must(not dupes, f"duplicate DOM id(s) {dupes} in {rel}")
        ids = set(id_list)
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")
        if rel in (f"{GAME}/about/index.html", f"{GAME}/contact/index.html", f"{GAME}/404.html"):
            must("nitropay.com" not in html_s, f"ad leak on {rel}")
        else:
            must("ads-2373.js" in html_s, f"missing NitroPay loader on {rel}")

    # In-memory mutation test: mutate version (incl. latest patch note), patch_date, Trait count/Tier 7, Mega count/tier/starter, Relic count
    mut = copy.deepcopy(data)
    mut["meta"]["version"] = "9.99"
    mut["meta"]["patch_date"] = "2027-01-02"
    mut["meta"]["checked_date"] = "2027-01-03"
    mut["meta"]["bundle_hash"] = "deadbeef00"
    mut["meta"]["spiremon_route_rule_en"] = "MUTATED_SPIREMON_ROUTE_EN"
    mut["meta"]["spiremon_route_rule_es"] = "MUTATED_SPIREMON_ROUTE_ES"
    mut["meta"]["spiremon_l5_fallback_en"] = "MUTATED_SPIREMON_EN"
    mut["meta"]["spiremon_l5_fallback_es"] = "MUTATED_SPIREMON_ES"
    mut["patch_notes"][0]["version"] = "9.99"
    mut["patch_notes"][0]["date"] = "2027-01-02"
    mut["traits"].pop()
    mut["traits"][0]["all_tiers"][6] = "MUTATED_TIER7_TEST"
    mut["megas"].pop()
    mut["megas"][0]["tier"] = 77
    mut["megas"][0]["starter"] = True
    mut["relics"].pop()
    out_m, _f_m, mm = render_all(mut, email)
    must(mm["version"] == "9.99", "version mutation mismatch")
    must(mm["traits_count"] == m0["traits_count"] - 1, "traits_count mutation mismatch")
    must(mm["megas_count"] == m0["megas_count"] - 1, "megas_count mutation mismatch")
    must(mm["starter_megas_count"] == m0["starter_megas_count"] + 1, "starter_megas_count mutation mismatch")
    must(mm["active_items_total"] == m0["active_items_total"] - 1, "active_items_total mutation mismatch")
    for rel_m, h_m in out_m.items():
        must("v9.99" in h_m, f"mutated version missing in header/body of {rel_m}")
        must(f"v{m0['version']}" not in h_m, f"stale literal v{m0['version']} leaked in {rel_m}")
    must("<h1>Pokelike Guide &amp; Wiki (v9.99)</h1>" in out_m[f"{GAME}/index.html"], "hub H1 version not derived")
    must(f"Starter Megas ({mm['starter_megas_count']})" in out_m[f"{GAME}/index.html"], "hub starter megas count not derived")
    must(f"All {mm['traits_count']} Synergies" in out_m[f"{GAME}/traits/index.html"], "traits title count not derived")
    must("MUTATED_TIER7_TEST" in out_m[f"{GAME}/traits/index.html"], "traits Tier 7 not derived from all_tiers")
    must(f"All {mm['megas_count']} Mega" in out_m[f"{GAME}/mega-evolutions/index.html"], "mega page count not derived")
    must('value="77">Tier 77 (1)' in out_m[f"{GAME}/mega-evolutions/index.html"], "mutated mega tier 77 option not derived")
    must(f'value="yes">Starter Megas ({mm["starter_megas_count"]})' in out_m[f"{GAME}/mega-evolutions/index.html"], "mutated starter count not derived")
    must(f"{mm['active_items_total']} Active" in out_m[f"{GAME}/items-relics/index.html"], "items page count not derived")
    must("2 de enero de 2027" in out_m[f"{GAME}/es/index.html"], "ES patch date not derived")
    must(f"Torre Batalla de {mm['traits_count']} Traits" in out_m[f"{GAME}/es/index.html"], "ES FAQ trait count not derived")
    must("18 Traits" not in out_m[f"{GAME}/es/index.html"], "stale literal 18 Traits leaked in ES page")
    must("deadbeef00" in out_m[f"{GAME}/about/index.html"], "mutated bundle_hash not derived on about page")
    must("MUTATED_SPIREMON_ROUTE_EN" in out_m[f"{GAME}/index.html"] and "MUTATED_SPIREMON_ROUTE_EN" in out_m[f"{GAME}/regions-battle-tower/index.html"], "mutated spiremon EN route rule not derived")
    must("MUTATED_SPIREMON_ROUTE_ES" in out_m[f"{GAME}/es/index.html"], "mutated spiremon ES route rule not derived")
    must("MUTATED_SPIREMON_EN" in out_m[f"{GAME}/index.html"] and "MUTATED_SPIREMON_EN" in out_m[f"{GAME}/regions-battle-tower/index.html"], "mutated spiremon EN fallback not derived")
    must("MUTATED_SPIREMON_ES" in out_m[f"{GAME}/es/index.html"], "mutated spiremon ES fallback not derived")
    must(f"All {mm['megas_count']} Mega" in out_m[f"{GAME}/404.html"], "404 count not derived")

    # Verify privacy block & discovery entry derive dynamically
    priv_m = build_privacy_block(mm)
    must(f"{mm['megas_count']}-Mega" in priv_m and f"{mm['active_items_total']}-item" in priv_m, "privacy block counts not derived")
    disc_m = build_discovery_entry(mut, mm)
    must("Pokelike v9.99" in disc_m["alt"] and f"{mm['megas_count']} Mega Evolutions" in disc_m["summary"], "discovery entry not derived")

    # Verify register_page.apply_page preserves dynamic footer & manifest counts/version on mutated manifest
    import register_page as rp
    man_m = build_manifest_dict(mut, mm)
    must("v9.99" in man_m["pages"][0]["title"], "manifest hub title version not derived")
    man_m["by"] = {p["slug"]: p for p in man_m["pages"]}
    applied_hub = rp.apply_page(out_m[f"{GAME}/index.html"], man_m, "")
    must("Patch v9.99 (2027-01-02)" in applied_hub, "registered footer version/date not derived")
    must(f"{mm['megas_count']} Mega Evolutions" in applied_hub, "registered footer mega count not derived")
    must(f"{mm['active_items_total']} active items" in applied_hub, "registered footer item count not derived")

    print(f"SELF-TEST PASS ({GAME}): {len(outputs)} pages + dynamic mutation assertions OK.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
