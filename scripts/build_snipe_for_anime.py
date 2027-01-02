#!/usr/bin/env python3
"""Snipe for Anime GAME_HUB generator — pure Python stdlib, single source of truth from data/snipe-for-anime-{data,codes}.json."""
import copy
import datetime as dt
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

GAME = "snipe-for-anime"
BASE = "/snipe-for-anime/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-30"

NITRO_ADS = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||'
    '{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)

MONTHS_EN = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

ORDINARY_PAGES = [
    f"{GAME}/index.html",
    f"{GAME}/codes/index.html",
    f"{GAME}/beginner-guide/index.html",
    f"{GAME}/classes-and-pvp/index.html",
    f"{GAME}/guns-and-zones/index.html",
    f"{GAME}/mutations-and-luck/index.html",
    f"{GAME}/gamepasses-and-upgrades/index.html",
    f"{GAME}/classes/shadow-monarch/index.html",
    f"{GAME}/classes/six-eyes/index.html",
    f"{GAME}/classes/nine-tails/index.html",
]

TOOLS_PAGES = [
    f"{GAME}/index.html",
    f"{GAME}/codes/index.html",
    f"{GAME}/classes-and-pvp/index.html",
    f"{GAME}/guns-and-zones/index.html",
    f"{GAME}/mutations-and-luck/index.html",
    f"{GAME}/gamepasses-and-upgrades/index.html",
]

TRUST_AND_404_PAGES = [
    f"{GAME}/about/index.html",
    f"{GAME}/contact/index.html",
    f"{GAME}/404.html",
]


def esc(s) -> str:
    return H.escape(str(s), quote=True)


def safe_json_ld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def parse_iso_date(s: str) -> dt.date:
    y, mo, d = (int(x) for x in s.split("-"))
    return dt.date(y, mo, d)


def format_date_en(iso_date: str) -> str:
    y, mo, d = (int(x) for x in iso_date.split("-"))
    return f"{MONTHS_EN[mo]} {d}, {y}"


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


def load_codes() -> dict:
    return json.loads((ROOT / f"data/{GAME}-codes.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    return json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))["email"]


def partition_codes(codes_data: dict, as_of: dt.date) -> tuple:
    """Dual-clock split: filter future added dates; expired_observed/expires_at marks expiry; review_by flags stale."""
    active, expired = [], []
    for item in codes_data.get("codes", []):
        added_str = item.get("added")
        if added_str and as_of < parse_iso_date(added_str):
            continue
        exp_str = item.get("expires_at") or item.get("expired_observed")
        if exp_str:
            is_exp = as_of >= parse_iso_date(exp_str)
        else:
            is_exp = item.get("status") == "expired"
        if is_exp:
            expired.append(item)
        else:
            active.append(item)
    review_by = parse_iso_date(codes_data["review_by"])
    is_stale = as_of > review_by
    return active, expired, is_stale


def sum_active_gems(active_codes: list) -> int:
    total = 0
    for c in active_codes:
        m = re.search(r"(\d+)\s+Gems", c.get("reward", ""), re.I)
        if m:
            total += int(m.group(1))
    return total


def sum_active_lucky_snipes(active_codes: list) -> int:
    total = 0
    for c in active_codes:
        m = re.search(r"(\d+)\s+Lucky Snipe", c.get("reward", ""), re.I)
        if m:
            total += int(m.group(1))
    return total


def compute_metrics(data: dict, codes_data: dict, as_of: dt.date) -> dict:
    active, expired, is_stale = partition_codes(codes_data, as_of)
    gps = data["gamepasses"]
    badges = data["badges"]
    classes = data["classes_observed"]
    weapons = data["weapons"]
    dummies = data["dummies"]
    zones = data["zones"]
    checked_date = data["meta"].get("checked_date", BUILD_DATE)
    codes_updated = codes_data.get("updated", checked_date)
    return {
        "checked_date": checked_date,
        "updated_en": format_date_en(checked_date),
        "codes_updated": codes_updated,
        "codes_updated_en": format_date_en(codes_updated),
        "review_by": codes_data["review_by"],
        "review_by_en": format_date_en(codes_data["review_by"]),
        "active_codes": active,
        "expired_codes": expired,
        "active_codes_count": len(active),
        "expired_codes_count": len(expired),
        "active_gems_total": sum_active_gems(active),
        "active_lucky_snipes_total": sum_active_lucky_snipes(active),
        "codes_stale": is_stale,
        "badges_count": len(badges),
        "gamepasses_count": len(gps),
        "gamepasses_total_robux": sum(int(g["price"]) for g in gps),
        "classes_count": len(classes),
        "weapons_count": len(weapons),
        "dummies_count": len(dummies),
        "zones_count": len(zones),
        "update_label": data["meta"]["update_label"],
        "playing": int(data["meta"]["snapshot"]["playing"]),
        "visits": int(data["meta"]["snapshot"]["visits"]),
        "favorites": int(data["meta"]["snapshot"]["favorites"]),
        "approval_pct": data["meta"]["snapshot"]["approval_pct"],
        "rookie_24h": int(badges[0]["past_day"]),
        "official_url": data["meta"]["official_url"],
    }


def img_figure(web_path: str, alt: str, *, eager: bool = False) -> str:
    w, h = image_dims(web_path)
    ld = ' loading="eager"' if eager else ' loading="lazy"'
    return f'<figure class="sfa-figure"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="{esc(alt)}"{ld}></figure>'


def icon_slot(web_path: str, *, large: bool = False) -> str:
    w, h = image_dims(web_path)
    cls = "sfa-icon-slot sfa-icon-slot--lg" if large else "sfa-icon-slot"
    return f'<span class="{cls}"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="" loading="lazy"></span>'


def render_faq_section(faq_pairs: list, heading: str = "Frequently Asked Questions") -> str:
    cards = []
    for q, a in faq_pairs:
        cards.append(f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>')
    return f'<section id="faq" class="sfa-section"><h2>{esc(heading)}</h2><div class="faq-list">{"".join(cards)}</div></section>'


def render_param_strip(links: list) -> str:
    items = "".join(f'<a class="sfa-param-link" href="{esc(it["href"])}">{esc(it["label"])}</a>' for it in links)
    return f'<div class="sfa-param-strip">{items}</div>'


def page_shell(
    *,
    title: str,
    desc: str,
    canonical: str,
    body_classes: str,
    data_format: str,
    main_html: str,
    og_image: str,
    include_hub_css: bool = False,
    include_ads: bool = True,
    include_tools: bool = True,
    noindex: bool = False,
    extra_ld: list = None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_v = asset_hash(f"assets/{GAME}/hub.css")
    tools_v = asset_hash(f"assets/{GAME}/tools.js")
    og_abs = SITE + og_image if og_image.startswith("/") else og_image

    head_parts = [
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        f'<link rel="canonical" href="{esc(canonical)}">',
    ]
    if noindex:
        head_parts.append('<meta name="robots" content="noindex, follow">')
    head_parts.extend([
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:url" content="{esc(canonical)}">',
        f'<meta property="og:image" content="{esc(og_abs)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<link rel="icon" href="/assets/snipe-for-anime/logo.svg" type="image/svg+xml">',
        '<link rel="preload" href="/assets/fonts/bangers-400-latin.woff2" as="font" type="font/woff2" crossorigin>',
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">',
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">',
    ])
    if include_hub_css:
        head_parts.append(f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">')
    if include_tools:
        head_parts.append(f'<script defer src="/assets/{GAME}/tools.js?v={tools_v}"></script>')
    if include_ads:
        head_parts.append(NITRO_ADS)
    for obj in (extra_ld or []):
        head_parts.append(f'<script type="application/ld+json">{safe_json_ld(obj)}</script>')

    header = (
        '<header class="site-header">'
        '<div class="header-inner">'
        f'<a class="brand" href="{BASE}">'
        '<img src="/assets/snipe-for-anime/logo.svg" width="36" height="36" alt="">'
        '<span class="brand-text"><span class="brand-title">Snipe for Anime</span>'
        '<span class="brand-sub">Roblox Guide &amp; Wiki</span></span></a>'
        '<nav class="desktop-nav" aria-label="Section navigation"></nav>'
        '<details class="mobile-nav"><summary>Menu</summary>'
        '<nav class="mobile-links" aria-label="Mobile section navigation"></nav></details>'
        "</div></header>"
    )
    footer = '<footer class="site-footer" data-reg></footer>'
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        + "\n".join(head_parts)
        + "\n</head>\n"
        f'<body class="guide-layout {GAME}-theme {body_classes}" data-format="{esc(data_format)}">\n'
        '<a class="skip-link" href="#main-content">Skip to content</a>\n'
        f"{header}\n"
        f'<main id="main-content">\n{main_html}\n</main>\n'
        f"{footer}\n"
        "</body>\n"
        "</html>\n"
    )


def render_hub(data: dict, m: dict) -> tuple:
    hero_w, hero_h = image_dims(f"/assets/{GAME}/promo/hero-sniper-768.webp")
    if m["active_codes_count"] > 0:
        code_btns = "".join(
            f'<span class="sfa-hero-code-item"><code id="hub-code-{idx}" class="sfa-hero-code-text">{esc(c["code"])}</code>'
            f'<button type="button" class="sfa-hero-code-btn" data-copy-code="{esc(c["code"])}" data-copy-target="hub-code-{idx}" data-copy-status="hub-copy-status">Copy</button></span>'
            for idx, c in enumerate(m["active_codes"])
        )
        strip_title = (
            f'Verification due ({m["active_codes_count"]} listed codes · last checked {esc(m["codes_updated_en"])})'
            if m["codes_stale"]
            else f'{m["active_codes_count"]} Listed Codes (2 checked, 3 community · up to {m["active_gems_total"]} Gems · {esc(m["codes_updated_en"])})'
        )
        codes_strip = (
            '<div class="sfa-hero-codes" data-hub-entries>'
            f'<div class="sfa-hero-codes-head"><h2>{strip_title}</h2>'
            f'<a href="{BASE}codes/">Rewards &amp; Redeem Guide →</a></div>'
            f'<div class="sfa-hero-code-pills">{code_btns}</div>'
            '<p id="hub-copy-status" class="sfa-hero-copy-status" aria-live="polite"></p>'
            "</div>"
        )
    else:
        codes_strip = (
            '<div class="sfa-hero-codes" data-hub-entries>'
            f'<div class="sfa-hero-codes-head"><h2>No active codes listed ({esc(m["codes_updated_en"])})</h2>'
            f'<a href="{BASE}codes/">Check Expired &amp; Redeem Steps →</a></div>'
            "</div>"
        )

    hero_html = (
        '<section class="sfa-hero">'
        '<div class="sfa-hero-inner">'
        '<div class="sfa-hero-copy">'
        '<span class="sfa-hero-kicker">Unofficial Roblox Guide</span>'
        "<h1>Snipe for Anime Guide &amp; Wiki</h1>"
        '<p class="sfa-hero-status">'
        f'<span>Roblox · Free</span><span>{esc(m["update_label"])}</span>'
        f'<span>Updated {esc(m["updated_en"])}</span></p>'
        '<p class="sfa-hero-lead">Complete guide to YWD Games\' <strong>Snipe For Anime</strong> (formerly titled [PVP] Snipe For Anime): '
        f'{m["active_codes_count"]} listed codes ({m["active_gems_total"]} Gems &amp; {m["active_lucky_snipes_total"]} Lucky Snipes if all remain active), all {m["classes_count"]} Classes with dedicated S-Tier build guides, '
        f'{m["weapons_count"]} guns &amp; {m["dummies_count"]} dummy tiers to Devil City (25.2B Range), Blood Moon mutations, and the {m["gamepasses_count"]}-pass Robux calculator.</p>'
        '<div class="sfa-hero-actions">'
        f'<a class="btn btn-hero-red" href="{BASE}codes/">Get Active Codes</a>'
        f'<a class="btn btn-hero-light" href="{BASE}guns-and-zones/">Guns &amp; Zones DB</a>'
        f'<a class="btn btn-secondary" href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>'
        "</div>"
        f"{codes_strip}"
        "</div>"
        '<div class="sfa-hero-media">'
        '<div class="sfa-hero-frame">'
        f'<img src="/assets/{GAME}/promo/hero-sniper-768.webp" width="{hero_w}" height="{hero_h}" '
        'alt="Official Snipe for Anime Roblox key art showing an anime sniper aiming through a scope" loading="eager">'
        "</div>"
        '<div class="sfa-hero-metrics">'
        f'<div class="sfa-metric-chip"><span class="sfa-metric-val">{m["playing"]:,}</span><span class="sfa-metric-lbl">Playing Snapshot</span></div>'
        f'<div class="sfa-metric-chip"><span class="sfa-metric-val">{m["visits"]/1_000_000:.2f}M</span><span class="sfa-metric-lbl">Total Visits</span></div>'
        f'<div class="sfa-metric-chip"><span class="sfa-metric-val">{esc(m["approval_pct"])}</span><span class="sfa-metric-lbl">Approval Rating</span></div>'
        "</div>"
        "</div>"
        "</div></section>"
    )

    entries_html = (
        '<section id="guides" class="sfa-section" data-hub-entries>'
        "<h2>Core Snipe for Anime Guides &amp; Databases</h2>"
        '<div class="sfa-hub-entries-top">'
        f'<a class="sfa-entry-card sfa-entry-card--feature" href="{BASE}codes/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/badge-lucky-shot.webp", large=True)}'
        f'<span class="sfa-entry-title">Codes ({m["active_codes_count"]} Listed · {m["active_gems_total"]} Gems)</span></div>'
        f'<p class="sfa-entry-desc">Copy {m["active_codes_count"]} listed active codes (2 gameplay-checked Dec 28 plus community-listed milestone/update drops—up to {m["active_gems_total"]} Gems &amp; {m["active_lucky_snipes_total"]} Lucky Snipes if all remain active) plus exact Shop-bottom redeem steps.</p>'
        '<span class="sfa-entry-cta">Open Codes &amp; Redeem Steps →</span></a>'
        f'<a class="sfa-entry-card sfa-entry-card--feature" href="{BASE}guns-and-zones/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/gp-x3-range.webp", large=True)}'
        f'<span class="sfa-entry-title">Guns ({m["weapons_count"]}), Dummies ({m["dummies_count"]}) &amp; Zones</span></div>'
        '<p class="sfa-entry-desc">Full Gun Shop price &amp; dice table (Ronin Revolver $3K to Hushwind $750Qi), Mecha (+220K/hit) vs Magma (+800K/hit) dummies, zone gates to Devil City (25.2B), and Range Planner.</p>'
        '<span class="sfa-entry-cta">Filter Guns &amp; Plan Range →</span></a>'
        "</div>"
        '<div class="sfa-hub-entries-sub">'
        f'<a class="sfa-entry-card" href="{BASE}classes-and-pvp/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/gp-class-auto-roll.webp")}'
        f'<span class="sfa-entry-title">All {m["classes_count"]} Classes &amp; PVP</span></div>'
        '<p class="sfa-entry-desc">Complete 100% class roll pool (Shadow Monarch 0.05% to Hawk Eye 40%), 150-roll Pity Calculator, 20-fight PVP Battle, and Goblin Rush.</p>'
        '<span class="sfa-entry-cta">Open Classes &amp; Pity Calc →</span></a>'
        f'<a class="sfa-entry-card" href="{BASE}mutations-and-luck/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/badge-colossal-sniper.webp")}'
        '<span class="sfa-entry-title">Mutations, Sizes &amp; Dice</span></div>'
        '<p class="sfa-entry-desc">Blood Moon (3x Ruby), Unknown Spawn (Kira 1/100,000), 4-die luck up to 9,216x, and Colossal Sniper / Lucky Shot routes.</p>'
        '<span class="sfa-entry-cta">Explore Luck &amp; Mutations →</span></a>'
        f'<a class="sfa-entry-card" href="{BASE}beginner-guide/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/badge-rookie-sniper.webp")}'
        '<span class="sfa-entry-title">Beginner Guide (30 Min)</span></div>'
        '<p class="sfa-entry-desc">First 30-minute checklist, Santa Egg 55%–70% income copy, 30-minute AFK rule, Bounty Hunter quests, and clone check.</p>'
        '<span class="sfa-entry-cta">Read Beginner Route →</span></a>'
        f'<a class="sfa-entry-card" href="{BASE}gamepasses-and-upgrades/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/gp-x2-range.webp")}'
        f'<span class="sfa-entry-title">Gamepasses ({m["gamepasses_total_robux"]} R$)</span></div>'
        f'<p class="sfa-entry-desc">All {m["gamepasses_count"]} official Roblox GamePasses ranked with preset Robux combos, shareable URLs, and Astra Seraph (439 R$) verdict.</p>'
        '<span class="sfa-entry-cta">Open Robux Calculator →</span></a>'
        "</div>"
        '<div class="sfa-quick-params" aria-label="Direct interactive tool shortcuts">'
        f'<a href="{BASE}classes-and-pvp/?target=nine-tails&amp;gems=190#pity-calc">Simulate 190 Free Code Gems (150-Pity) →</a>'
        f'<a href="{BASE}guns-and-zones/?zone=devil-city&amp;dummy=magma&amp;class=nine-tails&amp;boost=2#range-planner">Devil City 25.2B Range Calc →</a>'
        f'<a href="{BASE}mutations-and-luck/?dice=6&amp;class=shadow-monarch&amp;event=blood-moon#luck-calc">Blood Moon 3x Ruby Planner →</a>'
        f'<a href="{BASE}gamepasses-and-upgrades/?preset=starter#robux-budget-planner">Best 48 R$ Starter Pass Combo →</a>'
        "</div>"
        "</section>"
    )

    class_cards = []
    for cb in data["class_builds"]:
        rar_cls = "secret" if cb["rarity"] == "Secret" else ("mythic" if cb["rarity"] == "Mythic" else "legendary")
        class_cards.append(
            f'<a class="sfa-class-card sfa-class-card--{rar_cls}" href="{BASE}{esc(cb["slug"])}/">'
            f'<div class="sfa-entry-head">{icon_slot(cb["hero_icon"], large=True)}'
            f'<div><span class="sfa-entry-title">{esc(cb["class_name"])} Build</span>'
            f'<div class="sfa-class-meta">{esc(cb["rarity"])} · {cb["chance_pct"]:g}% ({esc(cb["odds_label"])})</div></div></div>'
            f'<p class="sfa-entry-desc"><strong>{esc(cb["headline_stat"])}</strong> — {esc(cb["summary"])}</p>'
            f'<span class="sfa-entry-cta">Open {esc(cb["class_name"])} Loadout &amp; Route →</span></a>'
        )
    builds_showcase = (
        '<section id="class-builds" class="sfa-section">'
        "<h2>Top S-Tier Class Builds (Dedicated Loadout Guides)</h2>"
        '<p class="prose-block">All three Legendary+ classes sit inside the 2.0% 150-roll pity pool. Open a dedicated class guide for exact Slot 2 pairings, dummy-vs-gun priorities, and pre-filled calculator presets.</p>'
        f'<div class="sfa-class-showcase">{"".join(class_cards)}</div>'
        "</section>"
    )

    badge_cards = []
    for b in data["badges"]:
        pct_bar = max(4.0, min(100.0, float(b["win_rate_pct"])))
        badge_cards.append(
            '<div class="sfa-badge-card">'
            f'{icon_slot(b["icon"], large=True)}'
            f'<span class="sfa-badge-name">{esc(b["name"])}</span>'
            f'<p class="sfa-badge-goal">{esc(b["description"])}</p>'
            f'<div class="sfa-badge-bar" aria-hidden="true"><div class="sfa-badge-fill" style="width:{pct_bar:.1f}%"></div></div>'
            f'<span class="sfa-badge-stat">+{int(b["past_day"]):,} in 24h · {b["win_rate_pct"]:.1f}%</span>'
            "</div>"
        )
    badges_preview = (
        '<section id="badges-preview" class="sfa-section">'
        f'<h2>Live Official Badge Progress ({m["badges_count"]} Badges)</h2>'
        '<p class="prose-block">Official Roblox Badges API data sampled December 30, 2026 records '
        f'<strong>{m["rookie_24h"]:,}</strong> Rookie Sniper badge awards in 24 hours, while Completionist carries a '
        f'<strong>{data["badges"][4]["win_rate_pct"]:.1f}%</strong> Roblox badge rarity (winRatePercentage). <a href="{BASE}classes-and-pvp/#badges">See full unlock strategies →</a></p>'
        f'<div class="sfa-badge-grid">{"".join(badge_cards)}</div>'
        "</section>"
    )

    ev_cards = []
    for ev in data["updates_timeline"]:
        cls = "sfa-event-card sfa-event-card--next" if ev["status"] == "Scheduled" else "sfa-event-card"
        ev_cards.append(
            f'<div class="{cls}">'
            f'<div class="sfa-event-date">{esc(ev["date"])} · {esc(ev["status"])}</div>'
            f'<div class="sfa-event-title">{esc(ev["title"])}</div>'
            f'<p class="sfa-event-note">{esc(ev["note"])}</p>'
            "</div>"
        )
    timeline_html = (
        '<section id="updates" class="sfa-section">'
        "<h2>Update Schedule &amp; Saturday Admin Abuse</h2>"
        '<p class="prose-block">YWD Games ships weekly Saturday updates paired with live Admin Abuse events. Check back after each drop for fresh milestone codes, class changes, and outer zones.</p>'
        f'<div class="sfa-timeline">{"".join(ev_cards)}</div>'
        "</section>"
    )

    groups_html = (
        '<section id="directory" class="sfa-section">'
        "<h2>Browse Guides by Topic</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Progression, Codes &amp; Economy</h3>'
        f'<p>Start with <a href="{BASE}codes/">Snipe for Anime Codes</a> ({m["active_gems_total"]} free Gems), follow the <a href="{BASE}beginner-guide/">Beginner Guide</a>, compare all {m["weapons_count"]} weapons and {m["dummies_count"]} dummy tiers in <a href="{BASE}guns-and-zones/">Guns, Dummies &amp; Zones</a>, and evaluate Robux bundles in the <a href="{BASE}gamepasses-and-upgrades/">Gamepasses Calculator</a>.</p></div>'
        '<div class="sfa-mini-card"><h3>Classes, Mutations &amp; PVP Meta</h3>'
        f'<p>Explore all 7 classes and the 150-roll pity calculator in <a href="{BASE}classes-and-pvp/">Classes &amp; PVP</a>, master Blood Moon and Dice Luck in <a href="{BASE}mutations-and-luck/">Mutations &amp; Luck</a>, or jump straight into <a href="{BASE}classes/shadow-monarch/">Shadow Monarch</a>, <a href="{BASE}classes/six-eyes/">Six Eyes</a>, and <a href="{BASE}classes/nine-tails/">Nine Tails</a> builds.</p></div>'
        "</div></section>"
    )

    faqs = [
        (
            "What is the official Snipe for Anime game on Roblox?",
            "The official experience is Snipe For Anime by YWD Games (Place ID 119411665146303, Universe ID 10780419410; formerly titled [PVP] Snipe For Anime). Avoid copycat listings like Scope for Anime! (108022672764813) or sister titles like Snipe For Animals (134649509355224), which do not share codes or progress.",
        ),
        (
            "Does Snipe for Anime have working codes right now?",
            f"Yes. As of {m['codes_updated_en']}, {m['active_codes_count']} codes are listed active (including 1MILVISITS and 10KLIKES gameplay-checked Dec 28, plus community-listed 20KLIKES, 150KMEMBERS, 10KCCU, PVP, GOBLINRUSH, 100KFAVS, 5KLIKES, and 2KCCU—up to {m['active_gems_total']} Gems and {m['active_lucky_snipes_total']} Lucky Snipes if all remain redeemable), while RELEASE has expired. Open the blue Shop button on the left and scroll to the bottom Codes box to redeem.",
        ),
        (
            "What is the best class in Snipe for Anime?",
            "Shadow Monarch (Secret, 0.05% roll chance) is the best overall class because it buffs all five stats at once (+25% Cash, +15% Range, +25% Bonus Gem, +20% Mutation Luck, +20% Size Luck). Six Eyes (Mythic, 0.1%) is #2 for four-stat Cash/Mutation scaling, and Nine Tails (Legendary, 1.85%) is the most reachable S-Tier via the 150-roll pity.",
        ),
        (
            "How does the 150-roll Class pity work in Snipe for Anime?",
            f"Each Class roll at the main plaza merchant costs 1 Gem. If 149 consecutive spins pass without a Legendary, Mythic, or Secret class, roll 150 guarantees a Legendary+ pull (Nine Tails, Six Eyes, or Shadow Monarch; base pool rates are 1.85% / 0.1% / 0.05%). All {m['active_codes_count']} listed codes total up to {m['active_gems_total']} Gems if still redeemable—enough to reach one 150-roll cap.",
        ),
        (
            "How much Range do you need for Devil City and what dummy is fastest?",
            "Devil City requires roughly 25.2B Range (following Shibuya 500, Marineford 15K, Hidden Leaf 96K, Infinity Castle 384K, and Greed Island 98.3M). Upgrading from Mecha Robot Dummy ($3.1B, +220K/hit) to Magma Dummy ($43B, +800K/hit) gives a 3.6x Range speed jump before Storm ($650B) and Celestial ($177T).",
        ),
        (
            "Which Snipe for Anime GamePass gives the best Robux value?",
            f"Out of all {m['gamepasses_count']} official GamePasses totaling {m['gamepasses_total_robux']} R$, x2 Range (9 R$) is #1, followed by Class Auto Roll (39 R$) and x3 Range (59 R$). Five permanent S/A-tier passes cost 405 R$ combined—beating the 439 R$ Astra Seraph limited weapon in long-term progression ROI.",
        ),
    ]

    main_html = (
        hero_html
        + '<div class="sfa-hub-shell">'
        + entries_html
        + builds_showcase
        + badges_preview
        + timeline_html
        + groups_html
        + render_faq_section(faqs)
        + "</div>"
    )
    html_out = page_shell(
        title="Snipe for Anime Guide & Wiki: Codes, Classes & PVP",
        desc=f"Unofficial Snipe for Anime Roblox guide (YWD Games): {m['active_codes_count']} active codes, beginner Range and gun route, Classes & PVP Battle, all {m['badges_count']} badges, and {m['gamepasses_count']} GamePasses.",
        canonical=f"{SITE}{BASE}",
        body_classes=f"{GAME}-hub",
        data_format="hub",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_hub_css=True,
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_codes(data: dict, codes_data: dict, m: dict) -> tuple:
    stale_banner = ""
    if m["codes_stale"]:
        stale_banner = (
            f'<div class="sfa-callout"><strong>Verification notice:</strong> Codes were last checked {esc(m["codes_updated_en"])} '
            f'(past scheduled review date {esc(m["review_by_en"])}). Re-check inside the Shop menu after recent Saturday updates.</div>'
        )

    if m["active_codes_count"] > 0:
        rows = []
        for idx, c in enumerate(m["active_codes"]):
            cid = f"code-val-{idx}"
            rows.append(
                "<tr>"
                f'<td><code id="{cid}" class="code-chip">{esc(c["code"])}</code></td>'
                f'<td>{esc(c["reward"])}</td>'
                f'<td>{esc(c["added"])}</td>'
                f'<td><span class="pill pill-ok">{esc(c["verification"])}</span></td>'
                f'<td><button type="button" class="btn-copy" data-copy-code="{esc(c["code"])}" data-copy-target="{cid}">Copy</button></td>'
                "</tr>"
            )
        active_table = (
            '<div class="table-wrap"><table class="sfa-table">'
            "<thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Status</th><th>Action</th></tr></thead>"
            f'<tbody>{"".join(rows)}</tbody></table></div>'
        )
    else:
        active_table = (
            '<div class="table-wrap"><table class="sfa-table">'
            "<thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Status</th></tr></thead>"
            '<tbody><tr><td colspan="4">0 active codes are currently listed. Check the expired list below and watch the Saturday Admin Abuse update for new drops.</td></tr></tbody>'
            "</table></div>"
        )

    exp_rows = []
    for c in m["expired_codes"]:
        exp_rows.append(
            "<tr>"
            f'<td><code class="code-chip">{esc(c["code"])}</code></td>'
            f'<td>{esc(c["reward"])}</td>'
            f'<td>{esc(c["added"])}</td>'
            f'<td><span class="pill pill-warn">{esc(c["verification"])}</span></td>'
            "</tr>"
        )
    expired_table = (
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Code</th><th>Previous Reward</th><th>Added</th><th>Status</th></tr></thead>"
        f'<tbody>{"".join(exp_rows) if exp_rows else "<tr><td colspan=4>No expired codes recorded yet.</td></tr>"}</tbody>'
        "</table></div>"
    )

    faqs = [
        (
            "Where is the Codes button in Snipe for Anime?",
            "There is no separate Codes icon on the main HUD. Click the blue Shop button on the left side of the screen, scroll all the way down past the GamePasses, and enter your code in the bottom Codes text box before clicking REDEEM.",
        ),
        (
            "Are the listed code Gems enough to guarantee a Legendary+ Class?",
            f"If all {m['active_codes_count']} listed active codes remain redeemable (2 gameplay-checked Dec 28 plus community-listed milestone/update codes), they award {m['active_gems_total']} Gems combined. Because Class spins cost 1 Gem each and Legendary+ pity triggers at 150 rolls, that covers more than a full pity cycle without spending Robux.",
        ),
        (
            "Why does the RELEASE code not work anymore?",
            "RELEASE was verified expired in December 28 gameplay and now returns an expired error message. Use 1MILVISITS and 10KLIKES first for active Gems, Lucky Snipes, and 2x Range Training boosts.",
        ),
        (
            "Do Snipe For Animals codes work in Snipe for Anime?",
            "No. Codes such as CANDYCANES, GOLDENWEEK, NEWZONE, GOBLINS12, and R4NG3 belong to Snipe For Animals (Place ID 134649509355224), not YWD Games' Snipe for Anime (119411665146303).",
        ),
    ]

    param_links = [
        {"label": f"Simulate {m['active_gems_total']} Code Gems in 150-Pity Calc →", "href": f"{BASE}classes-and-pvp/?target=nine-tails&gems={m['active_gems_total']}#pity-calc"},
        {"label": "See Best Nine Tails Pity Loadout →", "href": f"{BASE}classes/nine-tails/"},
        {"label": "Check 48 R$ Starter Pass Combo →", "href": f"{BASE}gamepasses-and-upgrades/?preset=starter#robux-budget-planner"},
    ]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        "<h1>Snipe for Anime Codes (December 2026)</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["codes_updated_en"])}</span><span>{esc(m["update_label"])}</span></p>'
        f'<p class="page-lead"><strong>{m["active_codes_count"]} active codes · {m["active_gems_total"]} Gems &amp; {m["active_lucky_snipes_total"]} Lucky Snipes total · updated {esc(m["codes_updated_en"])}</strong>. '
        "Redeem them inside the bottom of the Shop menu for free Gems, Lucky Snipes, and 2x Range or Cash boosts.</p>"
        "</div></header>"
        f"{stale_banner}"
        '<div class="sfa-answer-box">'
        f"{active_table}"
        f'<p class="filter-status">Total free pool from listed active codes: <strong>{m["active_gems_total"]} Gems</strong> (clears the 150-roll Class pity cap) + <strong>{m["active_lucky_snipes_total"]} Lucky Snipes</strong>.</p>'
        f"{render_param_strip(param_links)}"
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#how-to-redeem">How to Redeem</a>'
        f'<a href="#gem-pity-plan">How to Spend {m["active_gems_total"]} Gems</a>'
        '<a href="#boost-timing">Best Boost Timing</a>'
        '<a href="#expired-codes">Expired Codes</a>'
        '<a href="#where-codes-drop">Where New Codes Drop</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="how-to-redeem" class="sfa-section">'
        "<h2>How to Redeem Snipe for Anime Codes</h2>"
        '<ol class="prose-block">'
        f'<li>Launch <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Snipe For Anime on Roblox</a> (verify creator <strong>YWD Games</strong>, Place ID <code>119411665146303</code>).</li>'
        "<li>Click the blue <strong>Shop</strong> button on the left side of your screen.</li>"
        "<li>Scroll down to the very bottom of the Shop popup until you see the <strong>Codes</strong> input bar.</li>"
        "<li>Paste an active code (such as <code>1MILVISITS</code> or <code>10KLIKES</code>) in all caps and click the green <strong>REDEEM</strong> button.</li>"
        "</ol>"
        + img_figure(
            f"/assets/{GAME}/frames/shop-codes-redeem.webp",
            "Snipe for Anime Shop popup scrolled to the bottom Codes input field with the green REDEEM button and dark gray JOIN US button",
            eager=True,
        )
        + "</section>"
        '<section id="gem-pity-plan" class="sfa-section">'
        f'<h2>How to Spend Your {m["active_gems_total"]} Free Code Gems on Class Pity</h2>'
        '<p class="prose-block">Walk to the <strong>Classes</strong> merchant in the main plaza where every roll costs <strong>1 Gem</strong> and a Legendary-or-higher class is guaranteed at <strong>150 rolls</strong>. '
        f'Because all {m["active_codes_count"]} active codes supply <strong>{m["active_gems_total"]} Gems</strong>, stop spinning the instant you land <a href="{BASE}classes/nine-tails/">Nine Tails</a> (1.85%), <a href="{BASE}classes/six-eyes/">Six Eyes</a> (0.1%), or <a href="{BASE}classes/shadow-monarch/">Shadow Monarch</a> (0.05%)—never overwrite a rare Slot 1 pull unless you own <a href="{BASE}gamepasses-and-upgrades/?item=extra-class-slot#robux-budget-planner">Extra Class Slot (99 R$)</a>.</p>'
        "</section>"
        '<section id="boost-timing" class="sfa-section">'
        "<h2>When to Redeem Training &amp; Lucky Snipe Rewards</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Do Not Burn 2x Range on the Straw Dummy</h3>'
        "<p>Code boosts like <code>1MILVISITS</code> and <code>10KLIKES</code> start their 10-minute 2x Range Training timer the instant you redeem them. "
        f'Upgrade your dummy pad from Straw to Timber ($250) and Jade Bamboo ($2.5K) or Stone ($20K) first—see the full <a href="{BASE}guns-and-zones/?cat=dummy#gz-table">{m["dummies_count"]}-Dummy Upgrade Table</a>—then redeem so every boosted tick scales faster.</p></div>'
        '<div class="sfa-mini-card"><h3>Hold Lucky Snipes for Blood Moon &amp; Outer Zones</h3>'
        "<p>Free Lucky Snipes stack in the top-right <strong>LUCKY SNIPE</strong> toggle button. Leave it off in early lanes, then toggle it on during "
        f'<a href="{BASE}mutations-and-luck/?item=blood-moon#ml-table">Blood Moon (3x Ruby)</a> or an Unknown Spawn to chase Colossal Sniper and Lucky Shot (1 in 50,000).</p></div>'
        "</div>"
        + img_figure(
            f"/assets/{GAME}/frames/hud-aim-start.webp",
            "Main Snipe for Anime HUD showing the left Shop and Index buttons and top-right LUCKY SNIPE toggle during an active aiming session",
        )
        + "</section>"
        '<section id="expired-codes" class="sfa-section">'
        f'<h2>Expired Snipe for Anime Codes ({m["expired_codes_count"]})</h2>'
        '<p class="prose-block">Many December videos still list <code>RELEASE</code> as active, but December 28 gameplay confirms it now triggers an expired prompt.</p>'
        f"{expired_table}"
        "</section>"
        '<section id="where-codes-drop" class="sfa-section">'
        "<h2>Where New Codes Are Posted</h2>"
        '<p class="prose-block">YWD Games releases milestone codes around Likes, Visits, Favorites, CCU records, and Saturday <strong>Admin Abuse</strong> updates. '
        f'Check the <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official Roblox experience page</a> and the in-game <strong>JOIN US</strong> group button inside the Shop menu on Saturdays (next scheduled Virtual Event: January 2, 2027 at 19:00 UTC). '
        f'Need more free Gems between code drops? Farm <a href="{BASE}classes-and-pvp/#events">Goblin Rush</a> for Goblin Coins or follow our <a href="{BASE}beginner-guide/">Beginner Guide</a>.</p>'
        + img_figure(
            f"/assets/{GAME}/frames/goblin-rush-upgrades.webp",
            "Active Goblin Rush event banner in Snipe for Anime alongside base dummy and slot upgrade pads",
        )
        + "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title="Snipe for Anime Codes (Dec 2026): Working & Expired",
        desc=f"All {m['active_codes_count']} active Snipe for Anime Roblox codes for free Gems, Lucky Snipes, and 2x Range boosts, plus Shop redeem steps and expired RELEASE status.",
        canonical=f"{SITE}{BASE}codes/",
        body_classes=f"{GAME}-guide",
        data_format="codes",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/shop-codes-redeem.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_beginner(data: dict, m: dict) -> tuple:
    upg_rows = "".join(
        f'<tr><td><strong>{esc(u["type"])}</strong></td><td>{esc(u["step"])}</td><td><strong>{esc(u["cost"])}</strong></td><td>{esc(u["effect"])}</td></tr>'
        for u in data["observed_upgrades"]
    )
    gun_rows = "".join(
        f'<tr><td><span class="pill pill-blue">{esc(g["stage"])}</span></td><td><strong>{esc(g["name"])}</strong></td><td>{esc(g["role"])}</td></tr>'
        for g in data["observed_guns"]
    )
    zone_rows = "".join(
        f'<tr><td><strong>{esc(z["name"])}</strong></td><td><strong>{esc(z["range_label"])}</strong></td><td><span class="pill pill-blue">{esc(z["stage"])}</span></td><td>{esc(z["note"])}</td></tr>'
        for z in data["zones"]
    )
    dis_rows = "".join(
        f'<tr><td><strong>{esc(d["name"])}</strong></td><td><code>{esc(d["place_id"])}</code></td><td>{esc(d["status"])}</td><td>{esc(d["diff"])}</td></tr>'
        for d in data["disambiguation"]
    )

    faqs = [
        (
            "Should I upgrade my Dummy Stand or buy a new gun first?",
            "Upgrade your Dummy Stand first whenever the next gate is close—especially Timber ($250), Jade Bamboo ($2.5K), Stone ($20K), Mecha ($3.1B before $4.5B Yoka's Longshot), and Magma ($43B before $200B/$240B guns). Faster Range unlocks deeper zones whose Uncommon drops out-earn earlier Rares.",
        ),
        (
            "What does the free Santa Egg do in Snipe for Anime?",
            "The free timed Santa Egg hatches an exclusive event unit (such as Epic Ace Santa) whose passive income dynamically copies 55% to 70% of your single strongest character's cash per second. Every time you equip a better unit, your Santa Egg unit scales automatically.",
        ),
        (
            "Is overnight 8-hour AFK farming worth it in Snipe for Anime?",
            "No. Dummy training hits sharp diminishing returns after roughly 20–30 minutes without buying the next dummy tier. Short 20–30 minute sessions followed by dummy, base slot, and rifle upgrades progress far faster than long un-upgraded AFK runs.",
        ),
        (
            "What are the Range requirements for Shibuya, Marineford, and Devil City?",
            "Observed milestone Range gates start at Shibuya (500), Marineford (15K), Hidden Leaf Village (96K), Infinity Castle (384K), Greed Island (~98.3M), and climb to Devil City (~25.2B Range).",
        ),
    ]

    param_links = [
        {"label": f"Filter All {m['dummies_count']} Dummies & {m['weapons_count']} Weapons →", "href": f"{BASE}guns-and-zones/?cat=dummy#gz-table"},
        {"label": "Simulate 190 Free Code Gems (Pity) →", "href": f"{BASE}classes-and-pvp/?target=nine-tails&gems=190#pity-calc"},
        {"label": "Best 68 R$ Range Rush Pass Combo →", "href": f"{BASE}gamepasses-and-upgrades/?preset=range-rush#robux-budget-planner"},
        {"label": "Nine Tails F2P Colossal Build →", "href": f"{BASE}classes/nine-tails/"},
    ]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        "<h1>Snipe for Anime Beginner Guide: Range, Guns &amp; Cash</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>{esc(m["update_label"])}</span></p>'
        '<p class="page-lead">Master the first 30 minutes of YWD Games\' <strong>Snipe for Anime</strong>: dummy and base slot priorities from $250 to $177T, zone Range gates up to Devil City (25.2B), free Santa Egg scaling, Bounty Hunter quests, and clone checks.</p>'
        "</div></header>"
        '<div class="sfa-answer-box">'
        '<p class="answer-kicker"><strong>First 30 Minutes Action Checklist</strong></p>'
        "<ol>"
        "<li><strong>Land your first capture inside the red MAX RANGE box</strong> to unlock the <em>Rookie Sniper</em> badge and start passive base income.</li>"
        "<li><strong>Fill every display slot before chasing rares</strong>—buy the cheap Slot 6 → 7 pad ($150) and click <strong>Equip Best</strong> inside the right-side <strong>Anime</strong> menu after every catch.</li>"
        "<li><strong>Upgrade your Dummy Stand early</strong> (Straw → Timber $250 → Jade Bamboo $2.5K → Desert Stone $20K) and grab Ronin Revolver ($3K) to blast past Shibuya (500), Marineford (15K), and Hidden Leaf (96K).</li>"
        f'<li><strong>Redeem listed codes</strong> (<a href="{BASE}codes/">up to {m["active_gems_total"]} Gems if all 5 remain active</a>) after reaching Jade Bamboo or Stone Dummy, then spin at the plaza Classes stand (1 Gem/roll, 150-roll Legendary+ cap) until you land <a href="{BASE}classes/nine-tails/">Nine Tails</a> or rarer.</li>'
        "<li><strong>Claim the timed free Santa Egg, Bounty Hunter Daily Quests, and Free Spin wheel</strong>—Free Spin payouts scale off your current cash/sec, so always press Equip Best before spinning.</li>"
        f'<li><strong>Pause normal farming for Goblin Rush, Blood Moon (3x Ruby), and 5-second Unknown Spawn alerts</strong>—check <a href="{BASE}mutations-and-luck/">Mutations &amp; Luck</a> to maximize multipliers.</li>'
        "</ol>"
        f"{render_param_strip(param_links)}"
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#core-loop">Core Loop &amp; Controls</a>'
        '<a href="#range-and-base">Dummy &amp; Base Upgrades</a>'
        '<a href="#zone-gates">Zone Range Gates</a>'
        '<a href="#guns-and-scaling">Guns, Rarities &amp; Mutations</a>'
        '<a href="#santa-egg-afk">Santa Egg, Bounties &amp; AFK</a>'
        '<a href="#clone-check">Official Game Check</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="core-loop" class="sfa-section">'
        "<h2>Core Gameplay Loop &amp; Screen Controls</h2>"
        '<p class="prose-block">Snipe for Anime runs on a tight four-step loop: <strong>train Range on your dummy stand → snipe the farthest anime unit inside the red MAX RANGE box → equip it via Equip Best → reinvest cash into the next dummy pad, base slot, or higher-dice rifle</strong>. '
        "Use <strong>W / S</strong> or your mouse scroll wheel while aiming downrange to zoom in and out cleanly, and click the screen to skip repeat capture animations when farming common units.</p>"
        + img_figure(
            f"/assets/{GAME}/frames/hud-aim-start.webp",
            "Snipe for Anime gameplay HUD showing SHOOT A CHARACTER prompt, left Shop and Index buttons, and right Lucky Snipe, Event, and Anime controls",
            eager=True,
        )
        + img_figure(
            f"/assets/{GAME}/frames/dummy-range-training.webp",
            "Player training Range on a base dummy stand with the top RANGE progress bar and red LEAVE button visible",
        )
        + "</section>"
        '<section id="range-and-base" class="sfa-section">'
        "<h2>Dummy Stand &amp; Base Slot Upgrade Order</h2>"
        '<p class="prose-block">Range gates the entire economy: an Uncommon unit in a deeper zone routinely out-earns a Rare unit from the previous strip. '
        f'Always unlock key dummy jumps—especially <strong>Mecha ($3.1B, +220K/hit)</strong> and <strong>Magma ($43B, +800K/hit)</strong>—before buying similarly priced guns. <a href="{BASE}guns-and-zones/">Open the full {m["dummies_count"]}-dummy &amp; {m["weapons_count"]}-weapon database →</a></p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Upgrade Type</th><th>Observed Tier Step</th><th>Observed Cost</th><th>Why It Matters</th></tr></thead>"
        f"<tbody>{upg_rows}</tbody></table></div>"
        + img_figure(
            f"/assets/{GAME}/frames/base-pen-itachi.webp",
            "Populated Snipe for Anime base pen displaying captured anime characters earning passive cash next to the slot upgrade pad and bottom Gems/Range/Cash bar",
        )
        + "</section>"
        '<section id="zone-gates" class="sfa-section">'
        "<h2>Zone Range Gates (Shibuya to Devil City)</h2>"
        f'<p class="prose-block">Each outer zone unlocks automatically once your trained Range crosses its threshold. Use the <a href="{BASE}guns-and-zones/?zone=devil-city&amp;dummy=magma&amp;class=nine-tails&amp;boost=2#range-planner">Range Training Planner</a> to estimate hits needed from your current dummy.</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Zone</th><th>Observed Range Gate</th><th>Stage</th><th>Progression Note</th></tr></thead>"
        f"<tbody>{zone_rows}</tbody></table></div>"
        "</section>"
        '<section id="guns-and-scaling" class="sfa-section">'
        "<h2>Weapons, Rarity Ladder, Size &amp; Mutations</h2>"
        '<p class="prose-block">Better rifles add extra Luck dice (from 2 dice on Ronin Revolver up to 8 dice on Hushwind and 9 dice on Limited Astra Seraph) whose rolls multiply together on every catch. '
        f'See full dice math and Blood Moon mechanics in <a href="{BASE}mutations-and-luck/">Mutations, Sizes &amp; Dice Luck</a>.</p>'
        '<div class="sfa-grid-3">'
        f'<div class="sfa-mini-card"><h3>9 Rarity Tiers</h3><p>{" → ".join(esc(x) for x in data["rarities"])}. Outer zones like Devil City (25.2B) open Divine and Ancient spawns.</p></div>'
        f'<div class="sfa-mini-card"><h3>6 Size Tiers</h3><p>{" → ".join(esc(x) for x in data["sizes"])}. Boost with <a href="{BASE}classes/nine-tails/">Nine Tails</a> (+15%) or <a href="{BASE}classes/shadow-monarch/">Shadow Monarch</a> (+20%).</p></div>'
        f'<div class="sfa-mini-card"><h3>4 Mutations</h3><p>{" · ".join(esc(x) for x in data["mutations"])}. Stack <a href="{BASE}classes/six-eyes/">Six Eyes</a> or Demon Mark during Blood Moon (3x Ruby).</p></div>'
        "</div>"
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Stage</th><th>Observed Weapons</th><th>Progression Role</th></tr></thead>"
        f"<tbody>{gun_rows}</tbody></table></div>"
        + img_figure(
            f"/assets/{GAME}/frames/far-zone-sniping.webp",
            "Close-up gameplay view of a player aiming an upgraded rifle inside the Snipe for Anime arena",
        )
        + "</section>"
        '<section id="santa-egg-afk" class="sfa-section">'
        "<h2>Free Santa Egg, Bounty Hunter Quests &amp; the 30-Minute AFK Rule</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Santa Egg &amp; Bounty Hunter Cash Bursts</h3>'
        "<p>Claim the timed free Santa Egg from the hub pedestal and equip its hatched unit (scaling at <strong>55%–70% of your single strongest character's cash/sec</strong>). "
        "Combine that with <strong>Bounty Hunter Daily Quests</strong> (such as catching 6 Gold+ units for $5.16B+ payouts) and scaling Free Spins after hitting <strong>Equip Best</strong>.</p></div>"
        '<div class="sfa-mini-card"><h3>Stop AFK Grinding After 20–30 Minutes</h3>'
        "<p>Range requirements scale steeply between zones. Staying on one dummy tier for hours produces diminishing returns; return every 20–30 minutes to buy the next dummy pad, watch for 5-second <strong>Unknown Spawn</strong> alerts, and refresh your lineup.</p></div>"
        "</div>"
        f'<p class="prose-block">Next step: compare all 7 classes in <a href="{BASE}classes-and-pvp/">Classes, PVP Battle &amp; Events</a> or plan Robux value in <a href="{BASE}gamepasses-and-upgrades/">Gamepasses &amp; Upgrades</a>.</p>'
        "</section>"
        '<section id="clone-check" class="sfa-section">'
        "<h2>How to Spot the Official YWD Games Version</h2>"
        '<p class="prose-block">Roblox search returns several similarly named games. Confirm creator <strong>YWD Games</strong> and Place ID <code>119411665146303</code> on the '
        f'<a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official Roblox page</a> before redeeming codes or buying GamePasses.</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Experience</th><th>Place ID</th><th>Status</th><th>Key Difference</th></tr></thead>"
        f"<tbody>{dis_rows}</tbody></table></div>"
        "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title="Snipe for Anime Beginner Guide: Range, Guns & Cash",
        desc="Complete Snipe for Anime beginner guide: first 30 minutes, dummy and slot prices, Santa Egg 70% income scaling, rarity/size tiers, and official game check.",
        canonical=f"{SITE}{BASE}beginner-guide/",
        body_classes=f"{GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/hud-aim-start.webp",
        include_ads=True,
        include_tools=False,
    )
    return html_out, faqs


def render_classes_pvp(data: dict, m: dict) -> tuple:
    combined = []
    order = 0
    for c in data["classes_observed"]:
        order += 1
        combined.append({
            "slug": c["id"],
            "name": c["name"],
            "cat": "class",
            "cat_label": "Class",
            "tier": c["tier"],
            "rarity": f'{c["rarity"]} ({c["chance_pct"]:g}% · {c["odds_label"]})',
            "rate_sort": c["rate_sort"],
            "order": order,
            "icon": c["icon"],
            "buff": c["buff"],
            "best_for": c["best_for"],
            "build_slug": c.get("build_slug"),
        })
    for s in data["systems_and_events"]:
        order += 1
        combined.append({
            "slug": s["id"],
            "name": s["name"],
            "cat": s["cat"],
            "cat_label": "PVP" if s["cat"] == "pvp" else ("Event" if s["cat"] == "event" else "Class System"),
            "tier": s["tier"],
            "rarity": s["rarity"],
            "rate_sort": s["rate_sort"],
            "order": order,
            "icon": s["icon"],
            "buff": s["buff"],
            "best_for": s["best_for"],
            "build_slug": None,
        })
    for b in data["badges"]:
        order += 1
        combined.append({
            "slug": "badge-" + b["id"],
            "name": b["name"] + " (Badge)",
            "cat": "badge",
            "cat_label": "Official Badge",
            "tier": "S" if b["win_rate_pct"] <= 10 else ("A" if b["win_rate_pct"] <= 30 else "B"),
            "rarity": f'{b["win_rate_pct"]:.1f}% · +{int(b["past_day"]):,}/24h',
            "rate_sort": int(round(b["win_rate_pct"] * 100)),
            "order": order,
            "icon": b["icon"],
            "buff": b["description"],
            "best_for": b["how_to_unlock"],
            "build_slug": None,
        })

    rows = []
    for item in combined:
        tier_cls = "pill-gold" if item["tier"] == "S" else ("pill-blue" if item["tier"] == "A" else "pill-ok")
        if item["build_slug"]:
            name_cell = f'<div class="entity-cell">{icon_slot(item["icon"])}<a class="entity-link" href="{BASE}{esc(item["build_slug"])}/">{esc(item["name"])} (Build Guide)</a></div>'
        else:
            name_cell = f'<div class="entity-cell">{icon_slot(item["icon"])}<strong>{esc(item["name"])}</strong></div>'
        rows.append(
            f'<tr id="entry-{esc(item["slug"])}" data-slug="{esc(item["slug"])}" data-cat="{esc(item["cat"])}" '
            f'data-tier="{esc(item["tier"])}" data-rate="{item["rate_sort"]}" data-order="{item["order"]}" data-name="{esc(item["name"])}">'
            f"<td>{name_cell}</td>"
            f'<td>{esc(item["cat_label"])}</td>'
            f'<td><span class="pill {tier_cls}">{esc(item["tier"])}-Tier</span></td>'
            f'<td>{esc(item["rarity"])}</td>'
            f'<td>{esc(item["buff"])}</td>'
            f'<td>{esc(item["best_for"])}</td>'
            "</tr>"
        )

    badge_rows = "".join(
        f'<tr id="badge-{esc(b["id"])}">'
        f'<td><div class="entity-cell">{icon_slot(b["icon"])}<strong>{esc(b["name"])}</strong></div></td>'
        f'<td>{esc(b["description"])}</td>'
        f'<td><strong>+{int(b["past_day"]):,}</strong></td>'
        f'<td>{int(b["awarded_total"]):,} ({b["win_rate_pct"]:.1f}%)</td>'
        f'<td>{esc(b["how_to_unlock"])}</td>'
        "</tr>"
        for b in data["badges"]
    )

    faqs = [
        (
            "How do you roll Classes and how does 150-roll pity work in Snipe for Anime?",
            "Walk to the Classes merchant in the main plaza and stand inside the white dotted circle. Each spin costs 1 Gem (Cash and the Lucky Wheel do not spin Classes). If 149 spins pass without a Legendary+ pull, roll 150 guarantees a Legendary+ class (Nine Tails, Six Eyes, or Shadow Monarch; normal pool rates are 1.85%, 0.1%, and 0.05%).",
        ),
        (
            "Which Class is better: Shadow Monarch, Six Eyes, or Nine Tails?",
            "Shadow Monarch (Secret, 0.05%) is #1 overall because it buffs all five stats at once. Six Eyes (Mythic, 0.1%) is #2 for four-stat Cash, Range, Gem, and Blood Moon Mutation farming. Nine Tails (Legendary, 1.85%) is the most reachable S-Tier via 150-roll pity and is best for Colossal Size Luck (+15%).",
        ),
        (
            "Can you shoot during PVP Battle matches?",
            "Yes. While your strongest base anime team battles your matched rival automatically inside the arena (20 fights left counter), you keep control of your sniper rifle and can manually focus-fire the opponent's highest-HP unit.",
        ),
        (
            "What should I buy first in the Goblin Shop during Goblin Rush?",
            "Prioritize 10 Gems (to reach 150-roll Class pity faster) and 2x Training Boosts (to push Mecha/Magma dummy Range faster). Only buy 2x Cash Boosts when you are right next to a major dummy gate or rifle price threshold.",
        ),
    ]

    build_links = [
        {"label": "Shadow Monarch (0.05%) Build Guide →", "href": f"{BASE}classes/shadow-monarch/"},
        {"label": "Six Eyes (0.1%) Build Guide →", "href": f"{BASE}classes/six-eyes/"},
        {"label": "Nine Tails (1.85%) Build Guide →", "href": f"{BASE}classes/nine-tails/"},
        {"label": "Extra Class Slot (99 R$) Budget Calc →", "href": f"{BASE}gamepasses-and-upgrades/?preset=class-roller#robux-budget-planner"},
    ]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        "<h1>Snipe for Anime Classes, PVP Battle &amp; Events Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>All {m["classes_count"]} Classes (100% Pool) · Official Badges &amp; PVP</span></p>'
        '<p class="page-lead">Filter all 7 Classes (Shadow Monarch 0.05% to Hawk Eye 40%), calculate your 150-roll Legendary+ pity odds, master 20-fight PVP Battle, and plan Blood Moon, Goblin Rush, and all 5 official badges.</p>'
        "</div></header>"
        '<div class="sfa-answer-box" data-sfa-filter-table>'
        f'<h2>All {m["classes_count"]} Classes, PVP Systems &amp; Badges Lookup</h2>'
        '<p>Filter by category, tier, or keyword. S-Tier Classes link directly to dedicated loadout guides. Observed class probabilities sum to 100% (1 Gem/spin, 150-roll Legendary+ pity); badge stats come directly from the Roblox Badges API (December 30, 2026).</p>'
        f"{render_param_strip(build_links)}"
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="cp-search">Search</label><input id="cp-search" type="search" placeholder="Nine Tails, PVP, Goblin..." data-filter-search></div>'
        '<div class="filter-field"><label for="cp-cat">Category</label><select id="cp-cat" data-filter-cat>'
        '<option value="all">All categories</option><option value="class">Classes (7)</option><option value="pvp">PVP Battle</option><option value="event">Events</option><option value="badge">Official Badges</option></select></div>'
        '<div class="filter-field"><label for="cp-tier">Priority Tier</label><select id="cp-tier" data-filter-tier>'
        '<option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option></select></div>'
        '<div class="filter-field"><label for="cp-sort">Sort by</label><select id="cp-sort" data-filter-sort>'
        '<option value="default">Default order</option><option value="name-asc">Name (A–Z)</option><option value="rate-desc">Rate / Win % (High to Low)</option><option value="rate-asc">Rarest First (Low to High)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button type="button" class="btn btn-ghost" data-filter-reset>Reset Filters</button></div>'
        "</div>"
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {len(combined)} of {len(combined)} entries</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Entry</th><th>Category</th><th>Tier</th><th>Rate / Release</th><th>Effect / Requirement</th><th>Best Use</th></tr></thead>"
        f'<tbody>{"".join(rows)}<tr data-empty-row hidden><td colspan="6">No matching entries. Click Reset Filters to view all rows.</td></tr></tbody>'
        "</table></div>"
        "</div>"
        '<div id="pity-calc" class="calc-box">'
        "<h2>Class Roll &amp; 150-Pity Gem Calculator</h2>"
        "<p>Every spin costs <strong>1 Gem</strong> at the plaza Classes stand, and when 149 spins pass without a Legendary+ pull, roll 150 replaces a normal spin with a guaranteed Legendary+ pull (estimated proportional split: Nine Tails 92.5%, Six Eyes 5.0%, Shadow Monarch 2.5%, assuming standard pity reset on any Legendary+ pull).</p>"
        '<div class="calc-controls">'
        '<div class="filter-field"><label for="pity-target">Target Class</label><select id="pity-target">'
        '<option value="nine-tails">Nine Tails (Legendary · 1.85%)</option>'
        '<option value="six-eyes">Six Eyes (Mythic · 0.1%)</option>'
        '<option value="shadow-monarch">Shadow Monarch (Secret · 0.05%)</option>'
        '<option value="demon-mark">Demon Mark (Epic · 8.0%)</option>'
        '<option value="water-breathing">Water Breathing (Rare · 20.0%)</option>'
        "</select></div>"
        '<div class="filter-field"><label for="pity-gems">Gems to Spend (1 Gem/roll)</label><input id="pity-gems" type="number" min="0" max="50000" step="1" value="190"></div>'
        '<div class="filter-field"><label for="pity-used">Current Pity Count (0–149)</label><input id="pity-used" type="number" min="0" max="149" step="1" value="0"></div>'
        '<button type="button" id="pity-share-btn" class="btn btn-secondary">Copy Share URL</button>'
        "</div>"
        '<div class="calc-summary">'
        '<div class="calc-stat"><div class="calc-stat-label">Estimated Pull Chance</div><div class="calc-stat-val" id="pity-out-chance">97.2%</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">150-Roll Cap Status</div><div class="calc-stat-val" id="pity-out-pity">Guaranteed ≥1 Legendary+ (1 cap)</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Average Raw Cost</div><div class="calc-stat-val" id="pity-out-avg">~54 Gems</div></div>'
        "</div>"
        '<p class="filter-status" aria-live="polite" id="pity-out-note">Nine Tails (Legendary) is 1.85% per 1-Gem spin (conditional 150-roll replacement model; estimated 92.5% proportional Legendary+ pity share, assuming reset on any Legendary+ pull).</p>'
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#pity-calc">150-Pity Calculator</a>'
        '<a href="#pvp-battle">PVP Battle Mode</a>'
        '<a href="#events">Blood Moon, Goblin Rush &amp; Christmas</a>'
        '<a href="#badges">All 5 Official Badges</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="pvp-battle" class="sfa-section">'
        "<h2>How the [PVP] Battle Mode Works (Dec 26 Update)</h2>"
        '<p class="prose-block">Once you advance past early progression, a green <strong>BATTLE UNLOCKED!</strong> notification opens the left-side <strong>Battle</strong> menu showing <strong>20 fights left</strong> against matched rivals. '
        "Your strongest equipped base lineup enters the arena automatically—always press <strong>Equip Best</strong> before queuing—and you can actively snipe rival units during the match to focus down the opponent's tankiest Divine or Secret fighter.</p>"
        + img_figure(
            f"/assets/{GAME}/frames/pvp-battle-unlocked.webp",
            "Snipe for Anime screen displaying BATTLE UNLOCKED on the left HUD above a base filled with high-tier anime characters",
            eager=True,
        )
        + "</section>"
        '<section id="events" class="sfa-section">'
        "<h2>Blood Moon, Goblin Rush, Bounty Hunter &amp; Christmas Event</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Goblin Rush &amp; Goblin Shop</h3>'
        "<p>When the green <strong>GOBLIN RUSH! They're in EVERY zone! Snipe them for Goblin Coins!</strong> banner appears, snipe every goblin and trade Goblin Coins at the blue <strong>GOBLIN SHOP</strong> booth for <strong>10 Gems</strong> (fueling 150-roll pity) and <strong>2x Training Boosts</strong>.</p></div>"
        '<div class="sfa-mini-card"><h3>Blood Moon (3x Ruby) &amp; Unknown Spawns</h3>'
        f'<p>During <strong>Blood Moon</strong>, villains walk the lane and Ruby mutations receive a <strong>3x boost</strong>—pair it with <a href="{BASE}classes/shadow-monarch/">Shadow Monarch</a>, <a href="{BASE}classes/six-eyes/">Six Eyes</a>, or Demon Mark. Also watch for 5-second <strong>Unknown Spawn</strong> alerts (<a href="{BASE}mutations-and-luck/">see Mutation &amp; Luck Guide</a>).</p></div>'
        '<div class="sfa-mini-card"><h3>Christmas Pass &amp; Free Santa Egg</h3>'
        "<p>Earn Snowflakes from playtime and tasks for Presents and Lucky Snipes, and always claim the timed free <strong>Santa Egg</strong> (55%–70% of your best unit's cash/sec). "
        f'Compare the 99 R$ Christmas Premium Pass against permanent passes in our <a href="{BASE}gamepasses-and-upgrades/?cat=event#robux-budget-planner">Gamepasses Calculator</a>.</p></div>'
        '<div class="sfa-mini-card"><h3>Bounty Hunter Daily Quests</h3>'
        "<p>Check Bounty Hunter tasks each session (such as capturing 6 Gold+ units for $5.16B+ cash or clearing Marineford targets) to skip slow mid-game dummy walls without spending Robux.</p></div>"
        "</div>"
        + img_figure(
            f"/assets/{GAME}/frames/lobby-sell-goblin-shop.webp",
            "Snipe for Anime main lobby showing the red SELL booth, blue GOBLIN SHOP booth, and equipped Three Swords class label",
        )
        + img_figure(
            f"/assets/{GAME}/frames/goblin-rush-upgrades.webp",
            "GOBLIN RUSH live banner across the field while upgrading dummy stands and base slots",
        )
        + "</section>"
        '<section id="badges" class="sfa-section">'
        f'<h2>All {m["badges_count"]} Official Roblox Badges (Live Unlock Data)</h2>'
        '<p class="prose-block">Official unlock statistics sampled from the Roblox Badges API on December 30, 2026 show player progression from first shot to full Index completion.</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Badge</th><th>Official Goal</th><th>24h Awarded</th><th>Total (Win Rate)</th><th>Recommended Route</th></tr></thead>"
        f"<tbody>{badge_rows}</tbody></table></div>"
        "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title="Snipe for Anime Classes, PVP Battle & Events Guide",
        desc=f"Filter Snipe for Anime Classes (Nine Tails, Demon Mark, Water Breathing), 20-fight PVP Battle guide, Goblin Rush shop priority, and all {m['badges_count']} official badges.",
        canonical=f"{SITE}{BASE}classes-and-pvp/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/pvp-battle-unlocked.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_guns_and_zones(data: dict, m: dict) -> tuple:
    combined = []
    order = 0
    gun_icons = {
        "Common": f"/assets/{GAME}/icons/badge-rookie-sniper.webp",
        "Uncommon": f"/assets/{GAME}/icons/badge-collector.webp",
        "Rare": f"/assets/{GAME}/icons/gp-x2-range.webp",
        "Epic": f"/assets/{GAME}/icons/gp-x3-range.webp",
        "Legendary": f"/assets/{GAME}/icons/badge-colossal-sniper.webp",
        "Mythic": f"/assets/{GAME}/icons/badge-lucky-shot.webp",
        "Limited": f"/assets/{GAME}/icons/gp-premium-pass.webp",
    }
    for w in data["weapons"]:
        order += 1
        combined.append({
            "slug": w["id"],
            "name": w["name"],
            "cat": "gun",
            "cat_label": f'Gun ({w["rarity"]})',
            "stage": w["stage"],
            "tier": w["tier"],
            "cost_or_gate": w["price"],
            "price_sort": 439 if w["rarity"] == "Limited" else w["price_sort"],
            "price_group": 1 if w["rarity"] == "Limited" else 0,
            "dice": w["dice"],
            "metric": f'{w["dice"]} Dice',
            "order": order,
            "icon": gun_icons.get(w["rarity"], f"/assets/{GAME}/icons/badge-rookie-sniper.webp"),
            "note": w["role"],
        })
    for d in data["dummies"]:
        order += 1
        combined.append({
            "slug": d["id"],
            "name": d["name"],
            "cat": "dummy",
            "cat_label": "Training Dummy",
            "stage": d["stage"],
            "tier": d["tier"],
            "cost_or_gate": d["price"],
            "price_sort": d["price_sort"],
            "price_group": 0,
            "dice": 0,
            "metric": d["range_label"],
            "order": order,
            "icon": f"/assets/{GAME}/icons/gp-x2-range.webp" if d["tier"] == "S" else f"/assets/{GAME}/icons/gp-x4-range.webp",
            "note": d["note"],
        })
    for z in data["zones"]:
        order += 1
        combined.append({
            "slug": "zone-" + z["id"],
            "name": z["name"] + " (Zone)",
            "cat": "zone",
            "cat_label": "Zone Gate",
            "stage": z["stage"],
            "tier": z["tier"],
            "cost_or_gate": z["range_label"],
            "price_sort": z["range_req"],
            "price_group": 2,
            "dice": 0,
            "metric": z["range_label"],
            "order": order,
            "icon": f"/assets/{GAME}/icons/badge-completionist.webp" if z["id"] == "devil-city" else f"/assets/{GAME}/icons/badge-collector.webp",
            "note": z["note"],
        })

    rows = []
    for item in combined:
        tier_cls = "pill-gold" if item["tier"] == "S" else ("pill-blue" if item["tier"] == "A" else "pill-ok")
        rows.append(
            f'<tr id="gz-{esc(item["slug"])}" data-slug="{esc(item["slug"])}" data-cat="{esc(item["cat"])}" '
            f'data-stage="{esc(item["stage"])}" data-tier="{esc(item["tier"])}" data-price="{item["price_sort"]}" '
            f'data-price-group="{item["price_group"]}" data-dice="{item["dice"]}" data-order="{item["order"]}" data-name="{esc(item["name"])}">'
            f'<td><div class="entity-cell">{icon_slot(item["icon"])}<strong>{esc(item["name"])}</strong></div></td>'
            f'<td>{esc(item["cat_label"])}</td>'
            f'<td><span class="pill {tier_cls}">{esc(item["tier"])}-Tier</span></td>'
            f'<td><strong>{esc(item["cost_or_gate"])}</strong></td>'
            f'<td>{esc(item["metric"])}</td>'
            f'<td>{esc(item["note"])}</td>'
            "</tr>"
        )

    faqs = [
        (
            "What is the best F2P gun in Snipe for Anime?",
            "Hushwind ($750Qi, Mythic, 8 dice) is the strongest cash-purchased weapon in the Gun Shop. Along the way, the highest-value milestones are Ronin Revolver ($3K), Mame's Musket ($15M), Hiraishun Kunai ($680M), Dominion ($240B), Bakugu's Grenadier ($1.7T, 6 dice), and Frierin's Staff ($71T).",
        ),
        (
            "Should I buy Mecha and Magma Dummies before late-game guns?",
            "Yes. Mecha Robot Dummy ($3.1B, +220K Range/hit + extra display stand) is cheaper and higher priority than Yoka's Longshot ($4.5B), and Magma Dummy ($43B, +800K/hit, 3.6x faster than Mecha) beats buying Jakkal 13mm ($200B) or Dominion ($240B) first.",
        ),
        (
            "Is the 439 Robux Astra Seraph weapon worth buying?",
            "Usually no for mid-budget players. Although Astra Seraph rolls 9 dice (one more than Hushwind), spending 405 R$ on five permanent GamePasses (x2 Range, Class Auto Roll, x3 Range, Extra Class Slot, and x2 Cash) accelerates your entire account far more.",
        ),
        (
            "How much does Base Slot 11 and Slot 12 cost?",
            "Upgrading from 10 to 11 base display slots costs $10B (strong buy around Mecha/Magma), while Slot 11 to 12 jumps to $1.5T—wait until after unlocking Storm Dummy ($650B).",
        ),
    ]

    param_links = [
        {"label": f"Filter Guns Only ({m['weapons_count']} Weapons) →", "href": f"{BASE}guns-and-zones/?cat=gun#gz-table"},
        {"label": f"Filter Dummies Only ({m['dummies_count']} Tiers) →", "href": f"{BASE}guns-and-zones/?cat=dummy#gz-table"},
        {"label": f"Filter Zone Range Gates ({m['zones_count']} Zones) →", "href": f"{BASE}guns-and-zones/?cat=zone#gz-table"},
        {"label": "Compare Astra Seraph vs GamePasses →", "href": f"{BASE}gamepasses-and-upgrades/?preset=endgame#robux-budget-planner"},
    ]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        "<h1>Snipe for Anime Guns, Dummies &amp; Zones Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>{m["weapons_count"]} Weapons · {m["dummies_count"]} Dummies · {m["zones_count"]} Zone Gates</span></p>'
        f'<p class="page-lead">Search every Gun Shop weapon (Ronin Revolver $3K to Hushwind $750Qi &amp; 439 R$ Astra Seraph), all {m["dummies_count"]} training dummy tiers (Straw to Phantom $10.4T and Celestial $177T), and exact Range gates to Devil City (25.2B).</p>'
        "</div></header>"
        '<div id="gz-table" class="sfa-answer-box" data-sfa-filter-table>'
        "<h2>Complete Guns, Dummies &amp; Zones Database</h2>"
        "<p>Community-reported weapon prices, dice counts, dummy tiers (including Storm → Phantom $10.4T and Phantom → Celestial $177T), and zone milestones. Cash items sort by cash cost; Robux weapons and Range gates group at the end of cost sorting.</p>"
        f"{render_param_strip(param_links)}"
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="gz-search">Search</label><input id="gz-search" type="search" placeholder="Magma, Devil City..." data-filter-search></div>'
        '<div class="filter-field"><label for="gz-cat">Category</label><select id="gz-cat" data-filter-cat>'
        f'<option value="all">All ({len(combined)})</option><option value="gun">Guns ({m["weapons_count"]})</option><option value="dummy">Training Dummies ({m["dummies_count"]})</option><option value="zone">Zone Gates ({m["zones_count"]})</option></select></div>'
        '<div class="filter-field"><label for="gz-stage">Stage</label><select id="gz-stage" data-filter-stage>'
        '<option value="all">All stages</option><option value="Early">Early</option><option value="Early-Mid">Early-Mid</option><option value="Mid">Mid</option><option value="Mid-Late">Mid-Late</option><option value="Late">Late</option><option value="Endgame">Endgame</option></select></div>'
        '<div class="filter-field"><label for="gz-sort">Sort by</label><select id="gz-sort" data-filter-sort>'
        '<option value="default">Default order</option><option value="price-asc">Cost / Gate (Low to High)</option><option value="price-desc">Cost / Gate (High to Low)</option><option value="dice-desc">Dice Count (High to Low)</option><option value="name-asc">Name (A–Z)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button type="button" class="btn btn-ghost" data-filter-reset>Reset Filters</button></div>'
        "</div>"
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {len(combined)} of {len(combined)} entries</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Entry</th><th>Type</th><th>Priority</th><th>Cost / Gate</th><th>Dice / Range Tick</th><th>Upgrade Strategy</th></tr></thead>"
        f'<tbody>{"".join(rows)}<tr data-empty-row hidden><td colspan="6">No matching entries. Click Reset Filters to view all rows.</td></tr></tbody>'
        "</table></div>"
        "</div>"
        '<div id="range-planner" class="calc-box">'
        "<h2>Interactive Range &amp; Dummy Training Planner</h2>"
        "<p>Estimate your effective Range per hit and total dummy hits from 0 Range to unlock Greed Island (98.3M) or Devil City (25.2B). Observed benchmarks: Mecha (+220K/hit) and Magma (+800K/hit, 3.6x faster); actual session time depends on your attack speed.</p>"
        '<div class="calc-controls">'
        '<div class="filter-field"><label for="rp-zone">Target Zone</label><select id="rp-zone">'
        '<option value="shibuya">Shibuya (500 Range)</option>'
        '<option value="marineford">Marineford (15K Range)</option>'
        '<option value="hidden-leaf">Hidden Leaf (96K Range)</option>'
        '<option value="infinity-castle">Infinity Castle (384K Range)</option>'
        '<option value="greed-island">Greed Island (98.3M Range)</option>'
        '<option value="devil-city" selected>Devil City (25.2B Range)</option>'
        "</select></div>"
        '<div class="filter-field"><label for="rp-dummy">Training Dummy</label><select id="rp-dummy">'
        '<option value="stone">Stone Dummy ($20K · ~600/hit est.)</option>'
        '<option value="mecha">Mecha Robot Dummy ($3.1B · +220K/hit)</option>'
        '<option value="magma" selected>Magma Dummy ($43B · +800K/hit)</option>'
        "</select></div>"
        '<div class="filter-field"><label for="rp-class">Equipped Class Buff</label><select id="rp-class">'
        '<option value="none">No Range Class (0%)</option>'
        '<option value="hawk-eye">Hawk Eye (+5% Range)</option>'
        '<option value="nine-tails" selected>Nine Tails (+10% Range)</option>'
        '<option value="six-eyes">Six Eyes (+10% Range)</option>'
        '<option value="shadow-monarch">Shadow Monarch (+15% Range)</option>'
        "</select></div>"
        '<div class="filter-field"><label for="rp-boost">Training Multiplier</label><select id="rp-boost">'
        '<option value="1">1x (No Boost)</option>'
        '<option value="2" selected>2x (Code / Goblin / x2 Pass)</option>'
        '<option value="3">3x (x3 Range Pass)</option>'
        '<option value="4">4x (x4 Range Pass)</option>'
        '<option value="6">6x (x3 Pass + 2x Code Boost)</option>'
        "</select></div>"
        '<button type="button" id="rp-share-btn" class="btn btn-secondary">Copy Share URL</button>'
        "</div>"
        '<div class="calc-summary">'
        '<div class="calc-stat"><div class="calc-stat-label">Effective Range / Hit</div><div class="calc-stat-val" id="rp-out-tick">+1.76M / hit</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Estimated Hits to Gate</div><div class="calc-stat-val" id="rp-out-hits">14,319 hits</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Next Upgrade Verdict</div><div class="calc-stat-val" id="rp-out-advice">Reachable in active 20–30 min bursts</div></div>'
        "</div>"
        '<p class="filter-status" aria-live="polite" id="rp-out-note">Uses observed Magma Dummy ($43B) base (+800K/hit) x 2x boost x Nine Tails (+10% Range) toward Devil City (25.2B Range).</p>'
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#range-planner">Range Planner</a>'
        '<a href="#buy-order">Dummy Gates vs. Guns Order</a>'
        '<a href="#slot-prices">Base Slot Traps ($10B vs $1.5T)</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="buy-order" class="sfa-section">'
        "<h2>Dummy Gates vs. Gun Shop Buy Order</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>3 Guns You Should Delay</h3>'
        "<p>Do not buy <strong>Yoka's Longshot ($4.5B)</strong> before unlocking the <strong>$3.1B Mecha Gate</strong> (+220K/hit and a bonus Mycelium Display Stand). "
        "Likewise, skip <strong>Sazuke's Windmill ($30B)</strong> and <strong>Jakkal 13mm ($200B)</strong> until you own the <strong>$43B Magma Dummy</strong> (+800K/hit)—then leapfrog straight to <strong>Dominion ($240B)</strong> or <strong>Bakugu's Grenadier ($1.7T, 6 dice)</strong>.</p></div>"
        '<div class="sfa-mini-card"><h3>Why Magma Dummy Is the Biggest Mid-Late Spike</h3>'
        "<p>Magma Dummy jumps from +220K to <strong>+800K Range per hit</strong> (+1.6M with a free 2x Training Boost)—a <strong>3.6x jump</strong> in training speed, and occasional in-game sales drop its price from $43B to ~$35.7B. "
        f'Combine it with <a href="{BASE}classes/nine-tails/">Nine Tails (+10%)</a> or <a href="{BASE}classes/shadow-monarch/">Shadow Monarch (+15%)</a> to sprint toward Devil City (25.2B).</p></div>'
        "</div>"
        '<div class="sfa-media-grid">'
        + img_figure(
            f"/assets/{GAME}/frames/stone-dummy-upgrade.webp",
            "Training dummy upgrade pad ($100K) and active Range gauge inside a Snipe for Anime base",
            eager=True,
        )
        + img_figure(
            f"/assets/{GAME}/frames/far-zone-sniping.webp",
            "Player aiming an upgraded late-game rifle downrange toward outer zones in Snipe for Anime",
        )
        + "</div>"
        "</section>"
        '<section id="slot-prices" class="sfa-section">'
        "<h2>Base Slot Upgrade Thresholds ($150 to $1.5T)</h2>"
        '<p class="prose-block">Base capacity expands on the same plot pads as your zone gates. Early slots (<strong>6 → 7 at $150</strong>, <strong>8 → 9 at $600K</strong>, and <strong>10 → 11 at $10B</strong>) pay back rapidly when filled with Equip Best. '
        "However, <strong>Slot 11 → 12 jumps to $1.5T</strong>—more than double the cost of the <strong>$650B Storm Dummy</strong>. Always unlock Storm first, then buy Slot 12 once your late-game catches earn hundreds of millions per second.</p>"
        "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title="Snipe for Anime Guns, Dummies & Zones: Prices & Range",
        desc=f"Complete Snipe for Anime weapon & zone database: all {m['weapons_count']} Gun Shop rifles with prices and dice, {m['dummies_count']} dummy tiers to $177T, Devil City 25.2B Range planner.",
        canonical=f"{SITE}{BASE}guns-and-zones/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/stone-dummy-upgrade.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_mutations_and_luck(data: dict, m: dict) -> tuple:
    entries = data["mutation_entries"]
    rows = []
    for idx, it in enumerate(entries, start=1):
        tier_cls = "pill-gold" if it["tier"] == "S" else ("pill-blue" if it["tier"] == "A" else "pill-ok")
        cat_label = {
            "event": "Live / Weather Event",
            "mutation": "Mutation",
            "size": "Size Tier",
            "rarity": "Rarity / Dice",
        }.get(it["cat"], it["cat"].title())
        rows.append(
            f'<tr id="ml-{esc(it["id"])}" data-slug="{esc(it["id"])}" data-cat="{esc(it["cat"])}" '
            f'data-tier="{esc(it["tier"])}" data-order="{idx}" data-name="{esc(it["name"])}">'
            f'<td><div class="entity-cell">{icon_slot(it["icon"])}<strong>{esc(it["name"])}</strong></div></td>'
            f'<td>{esc(cat_label)}</td>'
            f'<td><span class="pill {tier_cls}">{esc(it["tier"])}-Tier</span></td>'
            f'<td><strong>{esc(it["odds_or_mult"])}</strong></td>'
            f'<td>{esc(it["effect"])}</td>'
            f'<td>{esc(it["best_for"])}</td>'
            "</tr>"
        )

    faqs = [
        (
            "How does Dice Luck work when catching anime characters?",
            "Every time you shoot a character inside your MAX RANGE box, your equipped rifle rolls 2 to 9 dice whose values multiply together (for example, 10 x 8 x 8 x 8 = 5,120x, with observed peaks reaching 9,216x). Higher multipliers lift your odds of landing Rare/Mythic/Divine tiers, Colossal sizes, and Rainbow or Ruby mutations.",
        ),
        (
            "What happens during the Blood Moon event in Snipe for Anime?",
            "Blood Moon spawns villain characters down the sniping lane and boosts Ruby mutation odds by 3x. Stacking Demon Mark (+10% Mutation Luck), Six Eyes (+10%), or Shadow Monarch (+20%) with Lucky Snipe during Blood Moon creates the highest cash/sec spikes in the game.",
        ),
        (
            "How do you unlock the Lucky Shot (1 in 50,000) and Colossal Sniper badges?",
            f"For Colossal Sniper ({data['badges'][1]['win_rate_pct']:.1f}% official win rate), pair Nine Tails (+15% Size Luck) or Shadow Monarch (+20%) with a 6+ dice rifle and Lucky Snipe. For Lucky Shot ({data['badges'][3]['win_rate_pct']:.1f}% official win rate), chase Unknown Spawns (1 in 100,000 base rarity after a 5-second warning) or stack Blood Moon 3x Ruby with high-tier size rolls.",
        ),
    ]

    param_links = [
        {"label": "Nine Tails (+15% Size) Build →", "href": f"{BASE}classes/nine-tails/"},
        {"label": "Shadow Monarch (+20% Both) Build →", "href": f"{BASE}classes/shadow-monarch/"},
        {"label": "Filter High-Dice Rifles (6–9 Dice) →", "href": f"{BASE}guns-and-zones/?cat=gun&sort=dice-desc#gz-table"},
        {"label": "Calculate Class Pity Odds →", "href": f"{BASE}classes-and-pvp/?target=shadow-monarch&gems=190#pity-calc"},
    ]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        "<h1>Snipe for Anime Mutations, Sizes &amp; Dice Luck Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>9 Rarities · 6 Sizes · 4 Mutations · Blood Moon 3x Ruby</span></p>'
        '<p class="page-lead">How Dice Luck (up to 9,216x), Blood Moon (3x Ruby), Unknown Spawns (Kira 1 in 100,000), and Class passives combine to turn $82/s catches into $192M/s base anchors—and unlock Colossal Sniper &amp; Lucky Shot.</p>'
        "</div></header>"
        '<div id="ml-table" class="sfa-answer-box" data-sfa-filter-table>'
        "<h2>Rarities, Sizes, Mutations &amp; Special Events Lookup</h2>"
        "<p>Filter by mechanic type or priority tier to plan your next badge hunt or cash spike.</p>"
        f"{render_param_strip(param_links)}"
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="ml-search">Search</label><input id="ml-search" type="search" placeholder="Blood Moon, Ruby, Kira..." data-filter-search></div>'
        '<div class="filter-field"><label for="ml-cat">Category</label><select id="ml-cat" data-filter-cat>'
        '<option value="all">All categories</option><option value="event">Events (Blood Moon / Unknown)</option><option value="mutation">Mutations (Silver–Ruby)</option><option value="size">Size Tiers</option><option value="rarity">Rarities &amp; Dice</option></select></div>'
        '<div class="filter-field"><label for="ml-tier">Impact Tier</label><select id="ml-tier" data-filter-tier>'
        '<option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>'
        '<div class="filter-field"><label for="ml-sort">Sort by</label><select id="ml-sort" data-filter-sort>'
        '<option value="default">Default priority</option><option value="name-asc">Name (A–Z)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button type="button" class="btn btn-ghost" data-filter-reset>Reset Filters</button></div>'
        "</div>"
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {len(entries)} of {len(entries)} entries</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Mechanic / Tier</th><th>Category</th><th>Impact</th><th>Multiplier / Odds</th><th>Observed Effect</th><th>Best Setup</th></tr></thead>"
        f'<tbody>{"".join(rows)}<tr data-empty-row hidden><td colspan="6">No matching entries. Click Reset Filters to view all rows.</td></tr></tbody>'
        "</table></div>"
        "</div>"
        '<div id="luck-calc" class="calc-box">'
        "<h2>Dice Luck &amp; Mutation Build Synergy Advisor</h2>"
        "<p>Pick your rifle dice tier, Class luck passive, and active event window to compare recommended farming goals and stacked passives.</p>"
        '<div class="calc-controls">'
        '<div class="filter-field"><label for="lc-dice">Weapon Dice Tier</label><select id="lc-dice">'
        '<option value="2">2 Dice (Ronin Revolver)</option>'
        '<option value="3">3 Dice (Mame\'s Musket)</option>'
        '<option value="6" selected>6 Dice (Bakugu\'s Grenadier / Gundum)</option>'
        '<option value="7">7 Dice (Frierin\'s Staff / Harkonnan)</option>'
        '<option value="8">8 Dice (Penance Cross / Hushwind)</option>'
        '<option value="9">9 Dice (Astra Seraph · 439 R$)</option>'
        "</select></div>"
        '<div class="filter-field"><label for="lc-class">Class Luck Passive</label><select id="lc-class">'
        '<option value="none">No Luck Class (0%)</option>'
        '<option value="demon-mark">Demon Mark (+10% Mutation)</option>'
        '<option value="nine-tails">Nine Tails (+15% Size)</option>'
        '<option value="six-eyes">Six Eyes (+10% Mutation)</option>'
        '<option value="shadow-monarch" selected>Shadow Monarch (+20% Mutation &amp; +20% Size)</option>'
        "</select></div>"
        '<div class="filter-field"><label for="lc-event">Event / Toggle Window</label><select id="lc-event">'
        '<option value="normal">Standard Lane Farming</option>'
        '<option value="blood-moon" selected>Blood Moon (3x Ruby)</option>'
        '<option value="lucky-snipe">Lucky Snipe Toggle ON</option>'
        '<option value="unknown-spawn">Unknown Spawn (5s Alert)</option>'
        "</select></div>"
        '<button type="button" id="lc-share-btn" class="btn btn-secondary">Copy Share URL</button>'
        "</div>"
        '<div class="calc-summary">'
        '<div class="calc-stat"><div class="calc-stat-label">Mutation Stack</div><div class="calc-stat-val" id="lc-out-mut">+20% (3x Ruby)</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Size &amp; Dice Tier</div><div class="calc-stat-val" id="lc-out-size">+20% · 6 Dice</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Recommended Goal</div><div class="calc-stat-val" id="lc-out-target">Colossal Ruby (Upgrade to 8-Dice)</div></div>'
        "</div>"
        '<p class="filter-status" aria-live="polite" id="lc-out-note">Build Synergy Advisor: 6-dice weapon + Shadow Monarch (Secret) during Blood Moon Event. Stack Mutation Luck + Lucky Snipe on villains and Secret/Divine lanes.</p>'
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#luck-calc">Synergy Planner</a>'
        '<a href="#income-jumps">Real Income Multiplier Examples</a>'
        '<a href="#blood-moon-unknown">Blood Moon &amp; Unknown Spawns</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="income-jumps" class="sfa-section">'
        "<h2>Why Size &amp; Mutations Dwarf Base Rarity (Observed Income Jumps)</h2>"
        '<p class="prose-block">A mutated or oversized unit in your current zone frequently replaces an entire base of normal catches—and immediately scales your free Santa Egg (55%–70% of your single strongest unit):</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Observed Character Example</th><th>Size &amp; Mutation</th><th>Observed Cash/sec</th><th>Takeaway</th></tr></thead>"
        "<tbody>"
        "<tr><td><strong>Silver Friezo</strong></td><td>Normal · Silver</td><td>+$7.5/s</td><td>Opening lane mutation baseline.</td></tr>"
        "<tr><td><strong>Normal Rare Mahorago</strong></td><td>Normal · None</td><td>+$82/s</td><td>Unmutated Rare income baseline.</td></tr>"
        "<tr><td><strong>Huge Rainbow Mahorago</strong></td><td>Huge · Rainbow (~1 in 70,584)</td><td><strong>+$4.1K/s</strong></td><td>50x jump over the same base unit; triggers Lucky Shot (1 in 50,000).</td></tr>"
        "<tr><td><strong>Normal Legendary Blast</strong></td><td>Normal · None</td><td>+$732K/s</td><td>Solid mid-game Legendary anchor.</td></tr>"
        "<tr><td><strong>Large Ruby Kira</strong></td><td>Large · Ruby (~1 in 1,965,339)</td><td><strong>+$192M/s</strong></td><td>262x jump over a normal Legendary; transforms late-game cash speed.</td></tr>"
        "</tbody></table></div>"
        '<div class="sfa-media-grid">'
        + img_figure(
            f"/assets/{GAME}/frames/base-pen-itachi.webp",
            "Snipe for Anime base pen filled with captured high-income characters generating passive cash per second",
            eager=True,
        )
        + img_figure(
            f"/assets/{GAME}/frames/hud-aim-start.webp",
            "Snipe for Anime HUD showing the top-right LUCKY SNIPE toggle for boosting rare size and mutation catches",
        )
        + "</div>"
        "</section>"
        '<section id="blood-moon-unknown" class="sfa-section">'
        "<h2>Blood Moon &amp; Unknown Spawn Farming Rules</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Blood Moon Routine</h3>'
        f'<p>Whenever Blood Moon activates, villains appear in the lane and <strong>Ruby mutations get a 3x multiplier</strong>. Swap to <a href="{BASE}classes/shadow-monarch/">Shadow Monarch</a> (+20% Mutation), <a href="{BASE}classes/six-eyes/">Six Eyes</a> (+10%), or Demon Mark (+10%) and toggle <strong>Lucky Snipe ON</strong> for outer-zone spawns.</p></div>'
        '<div class="sfa-mini-card"><h3>5-Second Unknown Spawn Alerts</h3>'
        "<p>Ultra-rare characters such as <strong>Kira</strong> (1 in 100,000 base chance) can spawn in any zone after a ~5-second warning banner. Drop dummy training immediately and run to the shooting alley so you do not miss a single shot.</p></div>"
        "</div>"
        "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title="Snipe for Anime Mutations, Sizes & Dice Luck Guide",
        desc="Master Snipe for Anime mutations (Silver, Gold, Rainbow, Ruby), 6 size tiers to Colossal, Dice Luck up to 9,216x, Blood Moon 3x Ruby, and Unknown Spawn alerts.",
        canonical=f"{SITE}{BASE}mutations-and-luck/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/base-pen-itachi.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_class_build(cb: dict, data: dict, m: dict) -> tuple:
    loadout_cards = []
    for slot in cb["loadout"]:
        loadout_cards.append(
            '<div class="loadout-slot">'
            f'{icon_slot(slot["icon"])}'
            '<div>'
            f'<span class="loadout-slot-k">{esc(slot["slot"])}</span>'
            f'<span class="loadout-slot-v">{esc(slot["name"])}</span>'
            f'<span class="loadout-slot-n">{esc(slot["note"])}</span>'
            "</div></div>"
        )

    core_cards = []
    for item in cb["core_components"]:
        core_cards.append(
            '<div class="sfa-mini-card">'
            f'<div class="sfa-entry-head">{icon_slot(item["icon"])}<h3>{esc(item["name"])}</h3></div>'
            f'<p>{esc(item["text"])}</p>'
            "</div>"
        )

    upg_rows = "".join(
        f'<tr><td><strong>{esc(u["step"])}</strong></td><td><strong>{esc(u["target"])}</strong></td><td>{esc(u["detail"])}</td></tr>'
        for u in cb["upgrade_order"]
    )

    stage_cards = []
    for st in cb["stages"]:
        lis = "".join(f"<li>{esc(a)}</li>" for a in st["actions"])
        stage_cards.append(f'<div class="sfa-mini-card"><h3>{esc(st["stage"])}</h3><ul>{lis}</ul></div>')

    alt_rows = "".join(
        f'<tr><td><strong>{esc(a["missing"])}</strong></td><td><strong>{esc(a["swap"])}</strong></td><td>{esc(a["tradeoff"])}</td></tr>'
        for a in cb["alternatives"]
    )

    mistake_lis = "".join(f"<li>{esc(x)}</li>" for x in cb["mistakes"])

    other_builds = []
    for ob in data["class_builds"]:
        if ob["id"] != cb["id"]:
            other_builds.append(
                f'<div class="sfa-mini-card"><h3><a href="{BASE}{esc(ob["slug"])}/">{esc(ob["class_name"])} Build ({esc(ob["rarity"])} · {ob["chance_pct"]:g}%)</a></h3>'
                f'<p>{esc(ob["headline_stat"])}</p></div>'
            )

    short_title = {
        "shadow-monarch": "Shadow Monarch Build in Snipe for Anime: Best Setup",
        "six-eyes": "Six Eyes Build in Snipe for Anime: Best Slot 2 Pair",
        "nine-tails": "Nine Tails Build in Snipe for Anime: Colossal Route",
    }[cb["id"]]
    short_desc = {
        "shadow-monarch": "Complete Shadow Monarch Secret class (0.05%) build in Snipe for Anime: all-5-stat loadout, 150-roll pity math, Blood Moon & Devil City setup, and alternatives.",
        "six-eyes": "Complete Six Eyes Mythic class (0.1%) build in Snipe for Anime: +20% Cash & Blood Moon loadout, why Nine Tails Slot 2 covers Size Luck, and upgrade order.",
        "nine-tails": "Complete Nine Tails Legendary class (1.85%) build in Snipe for Anime: 150-roll free code pity route, Devil City 25.2B Range push, and Colossal Sniper setup.",
    }[cb["id"]]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        f'<h1>{esc(cb["title"])}</h1>'
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>{esc(cb["rarity"])} Class · {cb["chance_pct"]:g}% ({esc(cb["odds_label"])})</span></p>'
        f'<p class="page-lead">{esc(cb["summary"])}</p>'
        "</div></header>"
        '<div class="loadout">'
        '<div class="loadout-head">'
        f'{icon_slot(cb["hero_icon"], large=True)}'
        f'<div><div class="loadout-title">{esc(cb["class_name"])} Optimal Loadout</div>'
        f'<p class="loadout-statline">{esc(cb["headline_stat"])}</p></div>'
        "</div>"
        f'<div class="loadout-grid">{"".join(loadout_cards)}</div>'
        f'{render_param_strip(cb["tool_links"])}'
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#core-setup">Core Setup</a>'
        '<a href="#upgrade-order">Roll &amp; Upgrade Order</a>'
        '<a href="#stage-gameplay">Stage Progression</a>'
        '<a href="#alternatives">Alternatives</a>'
        '<a href="#mistakes">Common Mistakes</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="core-setup" class="sfa-section">'
        f'<h2>Core {esc(cb["class_name"])} Setup &amp; Synergies</h2>'
        f'<div class="sfa-grid-2">{"".join(core_cards)}</div>'
        '<div class="sfa-media-grid">'
        + img_figure(cb["primary_frame"], cb["primary_frame_alt"], eager=True)
        + img_figure(cb["secondary_frame"], cb["secondary_frame_alt"])
        + "</div>"
        "</section>"
        '<section id="upgrade-order" class="sfa-section">'
        "<h2>Roll, Dummy &amp; Weapon Priority Order</h2>"
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Priority Step</th><th>Target Milestone</th><th>Execution Detail</th></tr></thead>"
        f"<tbody>{upg_rows}</tbody></table></div>"
        "</section>"
        '<section id="stage-gameplay" class="sfa-section">'
        "<h2>Stage-by-Stage Progression Plan</h2>"
        f'<div class="sfa-grid-3">{"".join(stage_cards)}</div>'
        "</section>"
        '<section id="alternatives" class="sfa-section">'
        "<h2>Alternatives &amp; Swaps If You Are Missing Pieces</h2>"
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>If You Lack</th><th>Use Instead</th><th>Trade-Off</th></tr></thead>"
        f"<tbody>{alt_rows}</tbody></table></div>"
        "</section>"
        '<section id="mistakes" class="sfa-section">'
        f'<h2>Common {esc(cb["class_name"])} Mistakes to Avoid</h2>'
        f'<ul class="prose-block">{mistake_lis}</ul>'
        "</section>"
        '<section id="other-builds" class="sfa-section">'
        "<h2>Compare Other S-Tier Class Builds</h2>"
        f'<div class="sfa-grid-2">{"".join(other_builds)}</div>'
        "</section>"
        + render_faq_section(cb["faqs"])
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title=short_title,
        desc=short_desc,
        canonical=f'{SITE}{BASE}{cb["slug"]}/',
        body_classes=f"{GAME}-guide",
        data_format="build",
        main_html=main_html,
        og_image=cb["primary_frame"],
        include_ads=True,
        include_tools=False,
    )
    return html_out, cb["faqs"]


def render_gamepasses(data: dict, m: dict) -> tuple:
    gps = data["gamepasses"]
    rows = []
    for idx, g in enumerate(gps, start=1):
        tier_cls = "pill-gold" if g["tier"] == "S" else ("pill-blue" if g["tier"] == "A" else "pill-ok")
        rows.append(
            f'<tr id="gp-{esc(g["id"])}" data-slug="{esc(g["id"])}" data-cat="{esc(g["category"])}" '
            f'data-tier="{esc(g["tier"])}" data-price="{int(g["price"])}" data-order="{idx}" data-name="{esc(g["name"])}">'
            f'<td><label class="entity-cell"><input type="checkbox" data-gp-id="{esc(g["id"])}" data-gp-price="{int(g["price"])}" data-gp-name="{esc(g["name"])}" data-gp-rank="{int(g["roi_rank"])}">'
            f'{icon_slot(g["icon"])}<strong>{esc(g["name"])}</strong></label></td>'
            f'<td><strong>{int(g["price"])} R$</strong></td>'
            f'<td><span class="pill {tier_cls}">{esc(g["tier"])}-Tier</span></td>'
            f'<td>{esc(g["official_desc"])}</td>'
            f'<td>{esc(g["verdict"])}</td>'
            f'<td>{esc(g["f2p_alt"])}</td>'
            "</tr>"
        )

    preset_btns = "".join(
        f'<button type="button" class="preset-btn" data-gp-preset="{esc(pr["id"])}" '
        f'data-gp-budget="{int(pr["budget"])}" data-gp-picks="{esc(",".join(pr["picks"]))}" '
        f'data-gp-note="{esc(pr["note"])}">{esc(pr["label"])}</button>'
        for pr in data["robux_presets"]
    )

    faqs = [
        (
            "How much do all Snipe for Anime GamePasses cost together?",
            f"All {m['gamepasses_count']} active official GamePasses on Roblox cost exactly {m['gamepasses_total_robux']} Robux combined (x2 Range 9 R$, Class Auto Roll 39 R$, x3 Range 59 R$, Extra Class Slot 99 R$, Christmas Premium Pass 99 R$, x4 Range 129 R$, and x2 Cash 199 R$).",
        ),
        (
            "What is the best GamePass under 100 Robux?",
            "Under 100 Robux, pick x2 Range (9 R$) + Class Auto Roll (39 R$) = 48 R$, or x2 Range (9 R$) + x3 Range (59 R$) = 68 R$ if you prefer pure dummy speed over class rolling. Both beat buying the seasonal 99 R$ Christmas Premium Pass first.",
        ),
        (
            "Should I buy Astra Seraph (439 R$) or permanent GamePasses?",
            "Buy permanent GamePasses first. All five permanent S/A-tier passes (x2 Range, Class Auto Roll, x3 Range, Extra Class Slot, and x2 Cash) total 405 R$—less than Astra Seraph's 439 R$ price while permanently accelerating Range, Class safety, and Cash.",
        ),
        (
            "Can you play Snipe for Anime fully free-to-play?",
            f"Yes. Combine free 2x Range boosts and up to {m['active_gems_total']} Gems from the {m['active_codes_count']} listed codes (2 gameplay-checked, 3 community-listed), Goblin Rush coins at the Goblin Shop, the free Santa Egg, and cash rifles up to Hushwind ($750Qi).",
        ),
    ]

    main_html = (
        "<article>"
        '<header class="article-head"><div class="page-head">'
        "<h1>Snipe for Anime Gamepasses &amp; Upgrades Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>All {m["gamepasses_count"]} Official Passes · {m["gamepasses_total_robux"]} R$ Total</span></p>'
        '<p class="page-lead">Compare every official YWD Games GamePass by exact Roblox price, progression ROI, and free-to-play alternative—plus load one-click budget presets or share your custom Robux plan.</p>'
        "</div></header>"
        '<div id="robux-budget-planner" class="calc-box" data-sfa-filter-table>'
        "<h2>Official GamePass Table &amp; Robux Budget Planner</h2>"
        "<p>Pick a preset bundle, tick passes directly, or enter a whole Robux budget and click <strong>Pick Best Combo</strong>. This planner runs locally in browser memory with zero tool storage or tool network calls, and shareable URLs preserve your exact budget and checkboxes (including empty 0 R$ selections).</p>"
        f'<div class="preset-bar" aria-label="Recommended Robux presets">{preset_btns}</div>'
        '<div class="calc-controls">'
        '<div class="filter-field"><label for="gp-budget-input">Your Robux Budget (R$)</label><input id="gp-budget-input" type="number" min="0" max="100000" step="1" value="100"></div>'
        '<button type="button" id="gp-recommend-btn" class="btn btn-primary">Pick Best Combo</button>'
        '<button type="button" id="gp-share-btn" class="btn btn-secondary">Copy Share URL</button>'
        '<button type="button" id="gp-clear-btn" class="btn btn-ghost">Clear Selection</button>'
        "</div>"
        '<div class="calc-summary">'
        '<div class="calc-stat"><div class="calc-stat-label">Selected Total</div><div class="calc-stat-val" id="gp-out-total">0 R$</div></div>'
        f'<div class="calc-stat"><div class="calc-stat-label">Passes Chosen</div><div class="calc-stat-val" id="gp-out-count">0 / {m["gamepasses_count"]}</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Budget Balance</div><div class="calc-stat-val" id="gp-out-remaining">100 R$ left</div></div>'
        "</div>"
        '<p class="filter-status" aria-live="polite" id="gp-out-note">Select any official GamePass or enter a Robux budget and click Pick Best Combo.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="gp-search">Search Pass</label><input id="gp-search" type="search" placeholder="Range, Cash, Class..." data-filter-search></div>'
        '<div class="filter-field"><label for="gp-cat">Category</label><select id="gp-cat" data-filter-cat>'
        '<option value="all">All categories</option><option value="range">Range Speed</option><option value="classes">Classes</option><option value="cash">Cash Multiplier</option><option value="event">Seasonal Event</option></select></div>'
        '<div class="filter-field"><label for="gp-tier">Value Tier</label><select id="gp-tier" data-filter-tier>'
        '<option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>'
        '<div class="filter-field"><label for="gp-sort">Sort by</label><select id="gp-sort" data-filter-sort>'
        '<option value="default">ROI Rank</option><option value="price-asc">Price (Low to High)</option><option value="price-desc">Price (High to Low)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button type="button" class="btn btn-ghost" data-filter-reset>Reset Filters</button></div>'
        "</div>"
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {m["gamepasses_count"]} of {m["gamepasses_count"]} entries</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>GamePass (Tick to Sum)</th><th>Price</th><th>Value</th><th>Official Description</th><th>Buy Verdict</th><th>Free Alternative</th></tr></thead>"
        f'<tbody>{"".join(rows)}<tr data-empty-row hidden><td colspan="6">No matching GamePasses. Click Reset Filters to view all {m["gamepasses_count"]} passes.</td></tr></tbody>'
        "</table></div>"
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#budget-tiers">Recommended Robux Bundles</a>'
        '<a href="#astra-vs-passes">Astra Seraph (439 R$) vs. Passes</a>'
        '<a href="#dummy-vs-guns">Dummy Pads vs. Gun Upgrades</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="budget-tiers" class="sfa-section">'
        "<h2>Best Robux Spending Tiers</h2>"
        '<div class="sfa-grid-3">'
        '<div class="sfa-mini-card"><h3>Starter Budget (9–48 R$)</h3><p>Buy <strong>x2 Range (9 R$)</strong> first—no other pass comes close per Robux. Add <strong>Class Auto Roll (39 R$)</strong> once you hold 150+ Gems from codes and Goblin Shop.</p></div>'
        '<div class="sfa-mini-card"><h3>Class Hunter (147 R$)</h3><p>Stack <strong>x2 Range (9 R$) + Class Auto Roll (39 R$) + Extra Class Slot (99 R$)</strong> so you can protect <a href="/snipe-for-anime/classes/nine-tails/">Nine Tails</a> or <a href="/snipe-for-anime/classes/six-eyes/">Six Eyes</a> in Slot 1 while rolling Slot 2.</p></div>'
        '<div class="sfa-mini-card"><h3>Endgame Core (405 R$)</h3><p>Add <strong>x3 Range (59 R$)</strong> and <strong>x2 Cash (199 R$)</strong> when weapons jump into Quadrillions. Skip the seasonal <strong>Premium Pass (99 R$)</strong> unless finishing the weekly Christmas Presents row.</p></div>'
        "</div>"
        f'<p class="prose-block">Verify every GamePass directly on the <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official YWD Games Roblox Store tab</a> before purchasing.</p>'
        "</section>"
        '<section id="astra-vs-passes" class="sfa-section">'
        "<h2>Astra Seraph (439 R$ Limited Gun) vs. Permanent GamePasses</h2>"
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Option</th><th>Robux Cost</th><th>Core Benefit</th><th>Verdict</th></tr></thead>"
        "<tbody>"
        "<tr><td><strong>Endgame Core 5-Pass Bundle</strong></td><td><strong>405 R$</strong></td><td>x2 &amp; x3 Range + Auto Roll + Extra Class Slot + x2 Cash</td><td><strong>Best ROI</strong> — permanently boosts Range, Class safety, and Cash across every future update.</td></tr>"
        "<tr><td><strong>Astra Seraph (Limited Gun)</strong></td><td><strong>439 R$</strong></td><td>9 Luck Dice (vs 8 dice on F2P Hushwind $750Qi)</td><td>Luxury late-game pickup only after owning core permanent passes.</td></tr>"
        "</tbody></table></div>"
        "</section>"
        '<section id="dummy-vs-guns" class="sfa-section">'
        "<h2>In-Game Cash Priority: Dummy Pads vs. New Guns</h2>"
        '<p class="prose-block">With or without GamePasses, alternate between <strong>Dummy Stands</strong> and <strong>Rifles</strong>: unlock Mecha ($3.1B) before Yoka\'s Longshot ($4.5B), and unlock Magma ($43B, +800K/hit) before $200B+ weapons. '
        f'<a href="{BASE}guns-and-zones/">Open the full {m["weapons_count"]}-Weapon &amp; {m["dummies_count"]}-Dummy Database →</a></p>'
        + img_figure(
            f"/assets/{GAME}/frames/stone-dummy-upgrade.webp",
            "Stone dummy upgrade pad ($100K) next to an active Range training meter inside a Snipe for Anime base",
            eager=True,
        )
        + img_figure(
            f"/assets/{GAME}/frames/far-zone-sniping.webp",
            "Close-up gameplay view of a player holding an upgraded rifle after balancing dummy Range upgrades with mid-to-late weapons",
        )
        + "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
        + "</article>"
    )

    html_out = page_shell(
        title="Snipe for Anime Gamepasses & Upgrades (Robux Value)",
        desc=f"All {m['gamepasses_count']} official Snipe for Anime Roblox GamePasses ({m['gamepasses_total_robux']} R$ total) ranked with an interactive Robux budget calculator and F2P alternatives.",
        canonical=f"{SITE}{BASE}gamepasses-and-upgrades/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/stone-dummy-upgrade.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_about(data: dict, m: dict, email: str) -> str:
    main_html = (
        '<div class="page-head">'
        "<h1>About This Snipe for Anime Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span></p>'
        '<p class="page-lead">Independent, unofficial player guide and reference hub for YWD Games\' Roblox experience <strong>Snipe For Anime</strong> (formerly titled [PVP] Snipe For Anime).</p>'
        "</div>"
        '<section class="sfa-card">'
        "<h2>Publisher Independence &amp; Affiliation</h2>"
        "<p>This guide section is published by <strong>Megabonk.org</strong>. We are not affiliated with, endorsed by, or sponsored by YWD Games, Roblox Corporation, or any anime license holder. Official icons, thumbnails, and gameplay captures are used strictly for identification and player reference.</p>"
        "<h2>How Data Is Verified</h2>"
        f'<p>Core experience details (Place ID <code>119411665146303</code>, Universe ID <code>10780419410</code>, live snapshot counts, all {m["badges_count"]} official badges, all {m["gamepasses_count"]} active GamePasses totaling {m["gamepasses_total_robux"]} R$, and Virtual Events schedule) are queried directly from public Roblox APIs. '
        f'In-game mechanics—including Shop-bottom code redemption, all {m["classes_count"]} Classes with 150-roll pity, {m["weapons_count"]} Gun Shop weapons, {m["dummies_count"]} training dummy tiers, zone Range gates up to Devil City (25.2B), Blood Moon (3x Ruby), Goblin Rush, Santa Egg, and PVP Battle—are cross-checked across gameplay recordings and independent guides and clearly separated from official API metrics.</p>'
        "<h2>Clone &amp; Sister Game Disambiguation</h2>"
        "<p>This hub covers only YWD Games' <strong>Snipe For Anime</strong> (Place <code>119411665146303</code>). We explicitly exclude clone listings such as <em>Scope for Anime!</em> (<code>108022672764813</code>) and separate titles like <em>Snipe For Animals</em> or <em>Snipe For Baddies</em> so codes, guns, and mechanics never mix.</p>"
        "<h2>Corrections &amp; Contact</h2>"
        f'<p>Spotted an expired code, a Saturday Admin Abuse update change, or a new Class or Gun price? Reach us on our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{esc(email)}">{esc(email)}</a>.</p>'
        "</section>"
    )
    return page_shell(
        title="About This Snipe for Anime Guide | Megabonk.org",
        desc="Editorial method, official Roblox API verification scope, and independent disclaimer for the Snipe for Anime guide hub on Megabonk.org.",
        canonical=f"{SITE}{BASE}about/",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_ads=False,
        include_tools=False,
    )


def render_contact(m: dict, email: str) -> str:
    main_html = (
        '<div class="page-head">'
        "<h1>Contact &amp; Corrections for Snipe for Anime Guides</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span></p>'
        '<p class="page-lead">Report expired codes, new Saturday update changes, Class or Gun Shop price adjustments, or broken links in the Snipe for Anime section.</p>'
        "</div>"
        '<section class="sfa-card">'
        "<h2>Direct Editorial Email</h2>"
        f'<p>Send corrections or update tips to <a href="mailto:{esc(email)}"><strong>{esc(email)}</strong></a> with <code>Snipe for Anime</code> in the subject line.</p>'
        "<h2>Helpful Details to Include</h2>"
        "<ul>"
        "<li><strong>Code reports:</strong> Exact code spelling, reward shown in-game, or whether the Shop menu returned an expired notice.</li>"
        "<li><strong>Update &amp; balance changes:</strong> Date of the Saturday update, new zone Range gates, gun/dummy prices, or Class stat shifts.</li>"
        "<li><strong>Page issues:</strong> The Megabonk.org URL where you noticed a typo, broken calculator preset, or outdated number.</li>"
        "</ul>"
        "<p>Please note that Megabonk.org cannot recover Roblox accounts, refund Robux, or restore in-game items; contact Roblox Support or YWD Games directly for account assistance.</p>"
        "</section>"
    )
    return page_shell(
        title="Contact & Corrections — Snipe for Anime | Megabonk.org",
        desc="Contact Megabonk.org to report expired Snipe for Anime codes, Saturday update changes, or guide corrections.",
        canonical=f"{SITE}{BASE}contact/",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_ads=False,
        include_tools=False,
    )


def render_404(m: dict) -> str:
    main_html = (
        '<div class="page-head">'
        "<h1>Page Not Found — Snipe for Anime Guide</h1>"
        '<p class="page-lead">That Snipe for Anime URL does not exist or has moved. Jump directly to one of our live guides below.</p>'
        "</div>"
        '<div class="sfa-card">'
        "<h2>Popular Snipe for Anime Pages</h2>"
        "<ul>"
        f'<li><a href="{BASE}">Snipe for Anime Guide &amp; Wiki Home</a></li>'
        f'<li><a href="{BASE}codes/">Listed Codes ({m["active_codes_count"]} Active · {m["active_gems_total"]} Gems)</a></li>'
        f'<li><a href="{BASE}guns-and-zones/">Guns ({m["weapons_count"]}), Dummies ({m["dummies_count"]}) &amp; Zones Database</a></li>'
        f'<li><a href="{BASE}classes-and-pvp/">All {m["classes_count"]} Classes, 150-Pity Calculator &amp; PVP Battle</a></li>'
        f'<li><a href="{BASE}mutations-and-luck/">Mutations, Sizes, Blood Moon &amp; Dice Luck Guide</a></li>'
        f'<li><a href="{BASE}classes/shadow-monarch/">Shadow Monarch Build</a> · <a href="{BASE}classes/six-eyes/">Six Eyes Build</a> · <a href="{BASE}classes/nine-tails/">Nine Tails Build</a></li>'
        f'<li><a href="{BASE}gamepasses-and-upgrades/">Official GamePasses &amp; Robux Value Calculator</a></li>'
        "</ul>"
        "</div>"
    )
    return page_shell(
        title="404 Page Not Found — Snipe for Anime Guide",
        desc="Page not found in the Snipe for Anime guide section on Megabonk.org.",
        canonical=f"{SITE}{BASE}404",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_ads=False,
        include_tools=False,
        noindex=True,
    )


def render_all(data: dict, codes_data: dict, email: str, as_of: dt.date) -> tuple:
    m = compute_metrics(data, codes_data, as_of)
    outputs = {}
    faqs = {}

    outputs[f"{GAME}/index.html"], faqs[f"{GAME}/index.html"] = render_hub(data, m)
    outputs[f"{GAME}/codes/index.html"], faqs[f"{GAME}/codes/index.html"] = render_codes(data, codes_data, m)
    outputs[f"{GAME}/beginner-guide/index.html"], faqs[f"{GAME}/beginner-guide/index.html"] = render_beginner(data, m)
    outputs[f"{GAME}/classes-and-pvp/index.html"], faqs[f"{GAME}/classes-and-pvp/index.html"] = render_classes_pvp(data, m)
    outputs[f"{GAME}/guns-and-zones/index.html"], faqs[f"{GAME}/guns-and-zones/index.html"] = render_guns_and_zones(data, m)
    outputs[f"{GAME}/mutations-and-luck/index.html"], faqs[f"{GAME}/mutations-and-luck/index.html"] = render_mutations_and_luck(data, m)
    outputs[f"{GAME}/gamepasses-and-upgrades/index.html"], faqs[f"{GAME}/gamepasses-and-upgrades/index.html"] = render_gamepasses(data, m)
    for cb in data["class_builds"]:
        rel = f'{GAME}/{cb["slug"]}/index.html'
        outputs[rel], faqs[rel] = render_class_build(cb, data, m)
    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(m, email)
    outputs[f"{GAME}/404.html"] = render_404(m)
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    return {
        "_note": "Snipe for Anime GAME_HUB manifest (SOP v3.24-v3.141). Nav, breadcrumbs, related guides, footer, and registries are synced by scripts/register_page.py.",
        "game": GAME,
        "name": "Snipe for Anime",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "codes", "label": "Codes"},
            {"id": "beginner", "label": "Beginner Guide"},
            {"id": "classes", "label": "Classes & PVP"},
            {"id": "progression", "label": "Guns & Zones"},
            {"id": "gamepasses", "label": "Gamepasses"},
            {"id": "about", "label": "About"},
        ],
        "nav": ["codes", "beginner-guide", "classes-and-pvp", "guns-and-zones", "gamepasses-and-upgrades"],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"],
        },
        "footer": {
            "tagline": f"Unofficial Roblox guide & wiki for Snipe For Anime: {m['active_codes_count']} active codes ({m['active_gems_total']} Gems), {m['classes_count']} Classes & builds, {m['weapons_count']} guns, {m['dummies_count']} dummies & {m['gamepasses_count']} GamePasses.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with YWD Games or Roblox; game icons and artwork belong to their owners.",
            "version": f"Updated {m['updated_en']} · {m['update_label']}",
            "columns": [
                {
                    "label": "Core Guides",
                    "sections": [],
                    "links": [
                        {"label": "Active Codes & Redeem Steps", "href": f"{BASE}codes/"},
                        {"label": "Beginner Guide (First 30 Mins)", "href": f"{BASE}beginner-guide/"},
                        {"label": "Guns, Dummies & Zones DB", "href": f"{BASE}guns-and-zones/"},
                        {"label": "Mutations, Sizes & Dice Luck", "href": f"{BASE}mutations-and-luck/"},
                        {"label": "GamePasses & Robux Calculator", "href": f"{BASE}gamepasses-and-upgrades/"},
                    ],
                },
                {
                    "label": "Classes & Builds",
                    "sections": [],
                    "links": [
                        {"label": "All 7 Classes & 150-Pity Calc", "href": f"{BASE}classes-and-pvp/"},
                        {"label": "Shadow Monarch Build (0.05%)", "href": f"{BASE}classes/shadow-monarch/"},
                        {"label": "Six Eyes Build (0.1%)", "href": f"{BASE}classes/six-eyes/"},
                        {"label": "Nine Tails Build (1.85%)", "href": f"{BASE}classes/nine-tails/"},
                    ],
                },
            ],
            "official": [
                {"label": "Official Roblox Experience", "href": m["official_url"]},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/#more-games"},
            ],
        },
        "pages": [
            {
                "slug": "",
                "title": "Snipe for Anime Guide & Wiki: Codes, Classes & PVP",
                "short": "Overview",
                "section": "home",
                "updated": m["checked_date"],
            },
            {
                "slug": "codes",
                "title": "Snipe for Anime Codes (Dec 2026): Working & Expired",
                "short": "Codes",
                "section": "codes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["classes/nine-tails", "classes-and-pvp", "beginner-guide", "gamepasses-and-upgrades"],
            },
            {
                "slug": "beginner-guide",
                "title": "Snipe for Anime Beginner Guide: Range, Guns & Cash",
                "short": "Beginner Guide",
                "section": "beginner",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["guns-and-zones", "codes", "classes/nine-tails", "mutations-and-luck"],
            },
            {
                "slug": "classes-and-pvp",
                "title": "Snipe for Anime Classes, PVP Battle & Events Guide",
                "short": "Classes & PVP",
                "section": "classes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["classes/shadow-monarch", "classes/six-eyes", "classes/nine-tails", "mutations-and-luck"],
            },
            {
                "slug": "guns-and-zones",
                "title": "Snipe for Anime Guns, Dummies & Zones: Prices & Range",
                "short": "Guns & Zones",
                "section": "progression",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["mutations-and-luck", "beginner-guide", "classes/nine-tails", "gamepasses-and-upgrades"],
            },
            {
                "slug": "mutations-and-luck",
                "title": "Snipe for Anime Mutations, Sizes & Dice Luck Guide",
                "short": "Mutations & Luck",
                "section": "progression",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["guns-and-zones", "classes/shadow-monarch", "classes/nine-tails", "classes-and-pvp"],
            },
            {
                "slug": "gamepasses-and-upgrades",
                "title": "Snipe for Anime Gamepasses & Upgrades (Robux Value)",
                "short": "Gamepasses",
                "section": "gamepasses",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["guns-and-zones", "classes-and-pvp", "classes/six-eyes", "codes"],
            },
            {
                "slug": "classes/shadow-monarch",
                "title": "Shadow Monarch Build in Snipe for Anime: Best Setup",
                "short": "Shadow Monarch Build",
                "section": "classes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["classes/six-eyes", "classes/nine-tails", "classes-and-pvp", "mutations-and-luck"],
            },
            {
                "slug": "classes/six-eyes",
                "title": "Six Eyes Build in Snipe for Anime: Best Slot 2 Pair",
                "short": "Six Eyes Build",
                "section": "classes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["classes/shadow-monarch", "classes/nine-tails", "classes-and-pvp", "gamepasses-and-upgrades"],
            },
            {
                "slug": "classes/nine-tails",
                "title": "Nine Tails Build in Snipe for Anime: Colossal Route",
                "short": "Nine Tails Build",
                "section": "classes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["classes/shadow-monarch", "classes/six-eyes", "guns-and-zones", "mutations-and-luck"],
            },
            {
                "slug": "about",
                "title": "About This Snipe for Anime Guide",
                "short": "About",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
            {
                "slug": "contact",
                "title": "Contact & Corrections for Snipe for Anime Guides",
                "short": "Contact",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
        ],
    }


def sync_404_shell_html(hub_html: str, html_404: str) -> str:
    m_hdr = re.search(r'<header class="site-header">.*?</header>', hub_html, flags=re.S)
    m_ftr = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, flags=re.S)
    if not m_hdr or not m_ftr:
        raise RuntimeError("Missing header/footer in hub HTML for 404 sync")
    clean_hdr = re.sub(r'\s+aria-current="page"', "", m_hdr.group(0))
    out, n1 = re.subn(r'<header class="site-header">.*?</header>', lambda _: clean_hdr, html_404, count=1, flags=re.S)
    out, n2 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', lambda _: m_ftr.group(0), out, count=1, flags=re.S)
    if n1 != 1 or n2 != 1:
        raise RuntimeError("Failed syncing 404 header/footer shell")
    return out


def sync_integrations() -> None:
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    for item in obj.get("integrations", []):
        if item.get("id") in ("nitropay-stub", "nitropay-loader", "nitropay-units"):
            orig = item.get("include", [])
            first_idx = next((i for i, x in enumerate(orig) if x.startswith(f"{GAME}/")), None)
            inc = [x for x in orig if not x.startswith(f"{GAME}/")]
            if first_idx is None:
                inc.extend(ORDINARY_PAGES)
            else:
                inc[first_idx:first_idx] = ORDINARY_PAGES
            item["include"] = inc

    tools_v = asset_hash(f"assets/{GAME}/tools.js")
    tool_id = f"{GAME}-tools"
    tool_entry = {
        "id": tool_id,
        "kind": "functional",
        "enabled": True,
        "authorization": f"{BUILD_DATE} SFA-BUQUAN local read-only code copy buttons, Classes/PVP/Guns/Mutations filter tables, 150-Pity, Range, Luck, and Robux calculators with shareable URL parameters; zero network or browser storage.",
        "include": TOOLS_PAGES,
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
        obj["change_reference"] = f"{BUILD_DATE} SFA-BUQUAN: expand Snipe for Anime GAME_HUB to 10 ordinary NitroPay Site 2373 pages + 6 local functional tools.js pages (About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">Snipe for Anime guides and local tools</h2>'
        f'<p>Updated {esc(m["updated_en"])}. The Snipe for Anime code copy helpers, Classes/Guns/Mutations filter tables, 150-roll Class pity calculator, Range training planner, Dice Luck planner, and {m["gamepasses_count"]}-pass Robux budget calculator run entirely in browser memory with zero network calls and zero browser storage writes. '
        "Optional URL parameters such as ?cat=, ?tier=, ?stage=, ?sort=, ?q=, ?item=, ?target=, ?gems=, ?pity=, ?zone=, ?dummy=, ?class=, ?boost=, ?dice=, ?event=, ?budget=, ?preset=, or ?picks= pre-select local views or shareable configurations in browser memory without storing local cookies or connecting to Roblox accounts (standard page-view analytics may record the visited page URL including query parameters per site-wide policy). "
        "All Snipe for Anime pages (including About, Contact, and 404) load Megabonk.org's site-wide Umami and Google Analytics (GA4) described above; ordinary content pages inherit site-wide NitroPay advertising (Site 2373), while section About, Contact, and 404 pages carry zero advertising. "
        "External links to roblox.com open Roblox under its own terms and privacy policy.</p>"
    )


def sync_privacy_policy(m: dict) -> None:
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = build_privacy_block(m)
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Snipe for Anime block in privacy-policy.html")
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
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}beginner-guide/",
        f"{SITE}{BASE}classes-and-pvp/",
        f"{SITE}{BASE}guns-and-zones/",
        f"{SITE}{BASE}mutations-and-luck/",
        f"{SITE}{BASE}gamepasses-and-upgrades/",
        f"{SITE}{BASE}classes/shadow-monarch/",
        f"{SITE}{BASE}classes/six-eyes/",
        f"{SITE}{BASE}classes/nine-tails/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-sniper-768.webp")
    return {
        "id": GAME,
        "name": "Snipe for Anime",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Official Snipe for Anime Roblox artwork showing an anime sniper aiming through a scope",
        "summary": f"Roblox anime sniping guide ({m['update_label']}): {m['active_codes_count']} active codes ({m['active_gems_total']} Gems), {m['classes_count']} Classes & S-Tier builds, {m['weapons_count']} guns, {m['dummies_count']} dummies to Devil City & Robux calculator.",
        "credit": "Official Roblox artwork © YWD Games.",
        "action": "Codes & Wiki",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": m["official_url"],
        "host": "roblox.com · official experience",
        "original_image": f"/assets/{GAME}/promo/hero-sniper-768.webp",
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
            if grp.get("id") == "action-survival":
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
        all_rel = ORDINARY_PAGES + TRUST_AND_404_PAGES
        for rel in all_rel:
            html_s = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(game_seo.candidates(html_s))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_snipe_for_anime.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "English-only launch per v3.126 multilingual policy; no translated counterpart yet.",
            }

    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    game_seo.settings.cache_clear()
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith(f"{GAME}/")]:
            fp = ROOT / rel
            if not fp.exists():
                continue
            raw = fp.read_text(encoding="utf-8")
            updated_html = game_seo.edit(fp, raw)
            if updated_html != raw:
                write_html(fp, updated_html, encoding="utf-8")


def resolve_as_of(argv: list, codes_data: dict) -> dt.date:
    if "--as-of-updated" in argv:
        return parse_iso_date(codes_data["updated"])
    if "--as-of" in argv:
        idx = argv.index("--as-of")
        if idx + 1 >= len(argv):
            raise ValueError("--as-of requires YYYY-MM-DD")
        return parse_iso_date(argv[idx + 1])
    return parse_iso_date(codes_data["updated"])


def build(argv: list) -> None:
    data = load_data()
    codes_data = load_codes()
    email = load_contact_email()
    as_of = resolve_as_of(argv, codes_data)
    outputs, faqs, m = render_all(data, codes_data, email, as_of)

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

    print(f"Built {GAME}: {len(outputs)} pages synced and verified (as_of={as_of.isoformat()}).")


def self_test() -> None:
    """Explicit single-source, anchor, FAQ, tools.js, class-probability and mutation assertions (00 §0.2)."""
    data = load_data()
    codes_data = load_codes()
    email = load_contact_email()
    as_of = parse_iso_date(codes_data["updated"])
    outputs, faqs, m0 = render_all(data, codes_data, email, as_of)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    # Class probability sum assertion (must equal 100.00%)
    prob_sum = round(sum(float(c["chance_pct"]) for c in data["classes_observed"]), 4)
    must(abs(prob_sum - 100.0) < 1e-6, f"classes chance_pct sum != 100 (got {prob_sum})")

    # Preset price & ID integrity
    gp_by_id = {g["id"]: g for g in data["gamepasses"]}
    for pr in data["robux_presets"]:
        calc_sum = sum(int(gp_by_id[pid]["price"]) for pid in pr["picks"])
        must(calc_sum == int(pr["budget"]), f"preset {pr['id']} budget {pr['budget']} != sum {calc_sum}")

    ids_by_url = {}
    for rel, html_s in outputs.items():
        must("<figcaption" not in html_s, f"unreviewed figcaption in {rel}")
        id_list = re.findall(r'(?<![A-Za-z0-9_-])id="([^"]+)"', html_s)
        dupes = sorted({i for i in id_list if id_list.count(i) > 1})
        must(not dupes, f"duplicate DOM id(s) {dupes} in {rel}")
        ids = set(id_list)
        url_key = BASE if rel == f"{GAME}/index.html" else "/" + rel.replace("/index.html", "/").replace("404.html", "404.html")
        ids_by_url[url_key] = ids
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")
        if rel in TRUST_AND_404_PAGES:
            must("nitropay.com" not in html_s, f"ad leak on {rel}")
            must("tools.js" not in html_s, f"tools.js leak on {rel}")
        else:
            must("ads-2373.js" in html_s, f"missing NitroPay loader on {rel}")
        if rel in TOOLS_PAGES:
            must("tools.js" in html_s, f"missing tools.js on {rel}")

        if faqs.get(rel):
            m_faq = re.search(r'<section id="faq"[^>]*>(.*?)</section>', html_s, re.S)
            must(m_faq is not None, f"missing visible section#faq in {rel}")
            vis_qs = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<h3>(.*?)</h3>", m_faq.group(1), re.S)]
            vis_as = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<p>(.*?)</p>", m_faq.group(1), re.S)]
            must(len(vis_qs) == len(faqs[rel]) and len(vis_as) == len(faqs[rel]), f"FAQ count mismatch in {rel}")
            for idx, item in enumerate(faqs[rel]):
                must(vis_qs[idx] == item[0], f"FAQ Q mismatch #{idx} in {rel}")
                must(vis_as[idx] == item[1], f"FAQ A mismatch #{idx} in {rel}")

    for rel, html_s in outputs.items():
        for raw_target, frag in re.findall(r'href="(/snipe-for-anime/[^"#]*)#([^"]+)"', html_s):
            target_path = raw_target.split("?", 1)[0]
            must(target_path in ids_by_url, f"unknown section link {target_path} in {rel}")
            must(frag in ids_by_url[target_path], f"broken cross-page anchor {target_path}#{frag} from {rel}")

    # Dynamic mutation checks
    mut_d = copy.deepcopy(data)
    mut_c = copy.deepcopy(codes_data)
    stale_date = parse_iso_date(codes_data["review_by"]) + dt.timedelta(days=2)
    stale_iso = stale_date.isoformat()
    mut_d["meta"]["checked_date"] = stale_iso
    mut_d["gamepasses"][0]["price"] = 19
    mut_c["codes"].append({
        "code": "TESTNEW",
        "reward": "99 Gems",
        "added": stale_iso,
        "status": "active",
        "verification": "Community-listed",
        "expires_at": None,
    })
    mut_out, _, mut_m = render_all(mut_d, mut_c, email, stale_date)
    must(mut_m["active_codes_count"] == m0["active_codes_count"] + 1, "active_codes_count failed to react to added code")
    must(mut_m["active_gems_total"] == m0["active_gems_total"] + 99, "active_gems_total failed to react to added code")
    must(mut_m["gamepasses_total_robux"] == m0["gamepasses_total_robux"] + 10, "gamepasses_total_robux failed to react to price change")
    must(mut_m["codes_stale"] is True, "codes_stale failed to trigger past review_by")
    must("TESTNEW" in mut_out[f"{GAME}/codes/index.html"], "new code missing on codes page")
    must("TESTNEW" in mut_out[f"{GAME}/index.html"], "new code missing on hub page")

    # Zero-active codes regression
    zero_c = copy.deepcopy(codes_data)
    for item in zero_c["codes"]:
        item["expired_observed"] = "2026-12-28"
    zero_out, _, zero_m = render_all(data, zero_c, email, as_of)
    must(zero_m["active_codes_count"] == 0, "zero-active code test failed")
    must("0 active codes are currently listed" in zero_out[f"{GAME}/codes/index.html"], "zero-active empty row missing")

    # tools.js safety checks
    tjs = (ROOT / f"assets/{GAME}/tools.js").read_text(encoding="utf-8")
    must("localStorage" not in tjs and "sessionStorage" not in tjs and "fetch(" not in tjs, "tools.js violates zero-network/zero-storage rule")
    must("setSelectSafe" in tjs, "tools.js missing safe select option validation")

    print(f"SELF-TEST PASS: {len(outputs)} pages, prob_sum=100%, presets, anchors, FAQs, dynamic mutations, zero-active, and tools.js verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build(sys.argv[1:])
