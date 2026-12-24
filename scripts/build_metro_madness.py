#!/usr/bin/env python3
"""Build the Metro Madness GAME_HUB on Megabonk.org.

Single source of truth:
- Game snapshot & extracted v0.4 data: data/metro-madness-data.json
- Page manifest: data/metro-madness-pages.json (derived & synced via scripts/register_page.py)
- Public contact: config/site-contact.json
Zero third-party dependencies (Python stdlib + local repo scripts only).
"""
from html import escape
from pathlib import Path
import copy
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from site_analytics import write_html
import game_seo

ROOT = Path(__file__).resolve().parents[1]
GAME = "metro-madness"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-24"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};'
    '</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def write_preserving_eol(path: Path, text: str):
    raw = path.read_bytes() if path.exists() else b""
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n").encode("utf-8") if eol == b"\r\n" else norm.encode("utf-8")
    path.write_bytes(out)


def clean_html(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def safe_json_ld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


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


def load_data() -> dict:
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def derive_metrics(data: dict) -> dict:
    cats = []
    for c in data["cards"]:
        if c["category"] not in cats:
            cats.append(c["category"])
    prop_cats = []
    for pr in data["props"]:
        if pr["category"] not in prop_cats:
            prop_cats.append(pr["category"])
    ach_cats = []
    for a in data["achievements"]:
        if a["category"] not in ach_cats:
            ach_cats.append(a["category"])
    return {
        "n_combos": len(data["secret_combos"]),
        "n_props": len(data["props"]),
        "n_cards": len(data["cards"]),
        "n_builds": len(data["builds"]),
        "n_stations": len(data["stations"]),
        "n_passengers": len(data["passengers"]),
        "n_events": len(data["events"]),
        "n_controls": len(data["controls"]),
        "n_stranded": len(data["stranded_causes"]),
        "n_achievements": len(data["achievements"]),
        "card_cats": cats,
        "prop_cats": prop_cats,
        "ach_cats": ach_cats,
        "ext_days_text": ", ".join(str(d) for d in data["extension_days"]),
    }


def discovery_summary(data: dict, m: dict) -> str:
    return (
        f"v{data['version']} guide: {m['n_combos']} secret prop combos (+{data['secret_combo_discovery_bonus']}), "
        f"{m['n_props']} props, {m['n_cards']} cards & {m['n_builds']} builds, "
        f"{m['n_stations']} stations, and {m['n_achievements']} achievements."
    )


def latest_updates_list(data: dict, m: dict):
    return [
        {
            "date": data["updated"],
            "text": (
                f"Launched Metro Madness v{data['version']} hub with all {m['n_combos']} secret three-prop combos, "
                f"{m['n_props']} prop circle effects, {m['n_cards']} filterable cards, and {m['n_achievements']} achievements."
            ),
            "href": f"{BASE}secret-combos/",
        },
        {
            "date": data["v04_release_date"],
            "text": (
                f"Patch v{data['version']} Handheld live on itch.io: props now use reach circles (+{data['circle_cross_bonus_pct']}% cross bonus), "
                "bins next to food stands trigger Smelly, Usher & Wave upgrades stay permanent, and phones/tablets play in landscape."
            ),
            "href": f"{BASE}beginners-guide/",
        },
        {
            "date": data["v03_release_date"],
            "text": (
                f"Patch v0.3 introduced outdoor Old Market bus transfers, permanent station extensions on Days {m['ext_days_text']}, "
                f"6 card categories, and {m['n_achievements']} achievements."
            ),
            "href": f"{BASE}stations-and-events/",
        },
    ]


def picture_figure(slug: str, alt: str, eager: bool = False) -> str:
    p1280 = f"/assets/{GAME}/frames/{slug}-1280.webp"
    p800 = f"/assets/{GAME}/frames/{slug}-800.webp"
    w, h = image_dims(p1280)
    loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        '<figure class="mm-figure">'
        f'<img src="{p1280}" srcset="{p800} 800w, {p1280} 1280w" '
        f'sizes="(max-width: 760px) 96vw, 1060px" '
        f'width="{w}" height="{h}" alt="{escape(alt)}" {loading} decoding="async">'
        '</figure>'
    )


def icon_img(rel_path: str, cls: str = "mm-cell-icon", alt: str = "") -> str:
    w, h = image_dims(rel_path)
    return f'<img class="{cls}" src="{rel_path}" width="{w}" height="{h}" alt="{escape(alt)}" loading="lazy" decoding="async">'


def render_faq_section(faqs) -> str:
    items = []
    for q, a, _extra_link in faqs:
        items.append(
            f'<div class="mm-faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        )
    return (
        '<section id="faq">'
        '<h2>Frequently Asked Questions</h2>'
        f'<div class="mm-faq-list">{"".join(items)}</div>'
        '</section>'
    )


def build_manifest_dict(data: dict, m: dict) -> dict:
    upd = data["updated"]
    updates = latest_updates_list(data, m)
    return {
        "_note": "Metro Madness game-section page manifest (SOP v3.24-v3.90). Derived from data/metro-madness-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Metro Madness",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "combos", "label": "Secret Combos"},
            {"id": "cards", "label": "Cards & Builds"},
            {"id": "guide", "label": "Beginner Guide"},
            {"id": "stations", "label": "Stations & Events"},
            {"id": "achievements", "label": "Achievements"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "secret-combos",
            "cards",
            "beginners-guide",
            "stations-and-events",
            "achievements",
        ],
        "latest_updates": updates,
        "footer": {
            "tagline": (
                f"Patch v{data['version']} guide to all {m['n_combos']} secret prop combos, {m['n_props']} prop circles, "
                f"{m['n_cards']} cards, {m['n_stations']} stations, and {m['n_achievements']} achievements for Goober Studios' Metro Madness."
            ),
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with Goober Studios.",
            "version": f"Patch {data['version_label']} · Checked {upd}",
            "columns": [
                {
                    "label": "Core Databases",
                    "sections": [],
                    "links": [
                        {"label": f"Secret Combos ({m['n_combos']}) & {m['n_props']} Props", "href": f"{BASE}secret-combos/"},
                        {"label": f"Cards Database ({m['n_cards']}) & {m['n_builds']} Builds", "href": f"{BASE}cards/"},
                        {"label": f"Achievements Tracker ({m['n_achievements']})", "href": f"{BASE}achievements/"},
                    ],
                },
                {
                    "label": "Station & Survival Guides",
                    "sections": [],
                    "links": [
                        {"label": f"Beginner Guide, {m['n_controls']} Controls & Mobile", "href": f"{BASE}beginners-guide/"},
                        {"label": f"Fix All {m['n_stranded']} Stranded Failure Causes", "href": f"{BASE}beginners-guide/#stranded-fixes"},
                        {"label": f"{m['n_stations']} Stations, {m['n_passengers']} Passengers & {m['n_events']} Events", "href": f"{BASE}stations-and-events/"},
                    ],
                },
            ],
            "official": [
                {"label": "Play Metro Madness on itch.io", "href": data["itch_url"]},
                {"label": "Official Devlog (v0.4)", "href": data["devlog_url"]},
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
                "title": "Metro Madness Guide & Wiki",
                "section": "home",
                "updated": upd,
                "related": ["secret-combos", "cards", "beginners-guide", "stations-and-events", "achievements"],
            },
            {
                "slug": "secret-combos",
                "title": f"All {m['n_combos']} Secret Combos & {m['n_props']} Props Guide",
                "section": "combos",
                "card": 1,
                "footer": True,
                "updated": upd,
                "thumb": f"/assets/{GAME}/icons/vending-upgrade.webp",
                "desc": f"Exact 3-prop recipes (+{data['secret_combo_discovery_bonus']} & ×2), interactive combo checker, and Smelly bin avoidance.",
                "related": ["cards", "beginners-guide", "achievements", ""],
            },
            {
                "slug": "cards",
                "title": f"Cards Database ({m['n_cards']}) & {m['n_builds']} Meta Builds",
                "section": "cards",
                "card": 2,
                "footer": True,
                "updated": upd,
                "thumb": f"/assets/{GAME}/icons/claw-machine.webp",
                "desc": f"Filter all {m['n_cards']} core cards across 6 categories plus Dream Machine and Secret Combo decks.",
                "related": ["secret-combos", "stations-and-events", "achievements", ""],
            },
            {
                "slug": "beginners-guide",
                "title": "Beginner Guide, Controls & Stranded Fixes",
                "section": "guide",
                "card": 3,
                "footer": True,
                "updated": upd,
                "thumb": f"/assets/{GAME}/icons/strong-wave.webp",
                "desc": f"First 30 minutes checklist, {m['n_controls']} PC/mobile controls, and cures for all {m['n_stranded']} stranded causes.",
                "related": ["secret-combos", "stations-and-events", "cards", ""],
            },
            {
                "slug": "stations-and-events",
                "title": f"{m['n_stations']} Stations, {m['n_passengers']} Passengers & {m['n_events']} Events",
                "section": "stations",
                "card": 4,
                "footer": True,
                "updated": upd,
                "thumb": f"/assets/{GAME}/icons/double-decker.webp",
                "desc": "Central, Riverside, and Old Market unlock paths, permanent extensions, and event counters.",
                "related": ["beginners-guide", "cards", "achievements", ""],
            },
            {
                "slug": "achievements",
                "title": f"All {m['n_achievements']} Achievements & Fast Unlocks",
                "section": "achievements",
                "card": 5,
                "footer": True,
                "updated": upd,
                "thumb": f"/assets/{GAME}/icons/lucky-paint.webp",
                "desc": f"Searchable checklist for all {m['n_achievements']} achievements including Dream Machine and Hands in Pockets.",
                "related": ["secret-combos", "cards", "stations-and-events", ""],
            },
            {
                "slug": "about",
                "title": "About Metro Madness Guide",
                "section": "about",
                "plain": True,
                "updated": upd,
                "related": [],
            },
            {
                "slug": "contact",
                "title": "Contact Metro Madness Guide",
                "section": "about",
                "plain": True,
                "updated": upd,
                "related": [],
            },
        ],
    }


def page_shell(
    *,
    title: str,
    description: str,
    canonical_path: str,
    body_classes: str,
    data_format: str,
    main_html: str,
    og_image: str,
    include_ads: bool = True,
    include_hub_css: bool = False,
    include_tools_js: bool = False,
    noindex: bool = False,
    extra_ld=None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_link = ""
    if include_hub_css:
        hub_v = asset_hash(f"assets/{GAME}/hub.css")
        hub_link = f'\n  <link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">'
    tools_tag = ""
    if include_tools_js:
        tools_v = asset_hash(f"assets/{GAME}/tools.js")
        tools_tag = f'\n  <script defer src="/assets/{GAME}/tools.js?v={tools_v}"></script>'
    ads_tag = f"\n  {AD}" if include_ads else ""
    robots_tag = '\n  <meta name="robots" content="noindex, follow">' if noindex else ""
    canonical_url = f"{SITE}{canonical_path}"
    og_url = f"{SITE}{og_image}"

    ld_scripts = []
    if extra_ld:
        for obj in extra_ld:
            ld_scripts.append(f'  <script type="application/ld+json">{safe_json_ld(obj)}</script>')
    ld_block = ("\n" + "\n".join(ld_scripts)) if ld_scripts else ""

    html_s = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">{robots_tag}
  <link rel="canonical" href="{escape(canonical_url)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{escape(canonical_url)}">
  <meta property="og:image" content="{escape(og_url)}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/assets/{GAME}/logo.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/assets/guide-article-layout.css">
  <link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">{hub_link}{ads_tag}{tools_tag}{ld_block}
</head>
<body class="{escape(body_classes)}" data-format="{escape(data_format)}">
  <a class="skip-link" href="#main-content">Skip to main content</a>
  <header class="mm-header">
    <div class="mm-header-inner">
      <a class="mm-brand" href="{BASE}">
        <img src="/assets/{GAME}/logo.svg" width="38" height="38" alt="">
        <span class="mm-brand-text">
          <span class="mm-brand-title">Metro Madness</span>
          <span class="mm-brand-sub">v0.4 Guide &amp; Database</span>
        </span>
      </a>
      <nav class="desktop-nav" aria-label="Metro Madness navigation" data-reg="nav"></nav>
      <details class="mobile-menu">
        <summary aria-label="Open menu">Menu</summary>
        <nav class="mobile-links" aria-label="Mobile Metro Madness navigation" data-reg="mnav"></nav>
      </details>
    </div>
  </header>
  {main_html}
  <footer class="site-footer" data-reg="footer"></footer>
</body>
</html>
'''
    return clean_html(html_s)


def render_hub(data: dict, m: dict):
    v = data["version"]
    upd = data["updated"]
    bonus = data["secret_combo_discovery_bonus"]
    cross = data["circle_cross_bonus_pct"]
    hero_w, hero_h = image_dims(f"/assets/{GAME}/frames/platform-rush-1280.webp")

    secret_nodes = []
    for c in data["secret_combos"]:
        recipe_txt = " + ".join(c["recipe"])
        secret_nodes.append(
            f'<a class="mm-secret-node" data-line="{escape(c["line_color"])}" '
            f'href="{BASE}secret-combos/?combo={escape(c["slug"])}#mm-combo-checker">'
            f'<span class="mm-node-tag">{escape(c["line_code"])} · +{bonus}</span>'
            f'<strong>{escape(c["name"])}</strong>'
            f'<span>{escape(recipe_txt)}</span>'
            '</a>'
        )

    hub_entries = [
        (
            f"All {m['n_combos']} Secret Combos & {m['n_props']} Props",
            f"{BASE}secret-combos/",
            f"/assets/{GAME}/icons/vending-upgrade.webp",
            f"Exact 3-prop circles (+{bonus} & ×2), interactive Secret Combo Checker, and Smelly bin spacing rules.",
            "Open Combo Checker",
            True,
        ),
        (
            f"Cards Database ({m['n_cards']}) & {m['n_builds']} Meta Builds",
            f"{BASE}cards/",
            f"/assets/{GAME}/icons/claw-machine.webp",
            f"Search all {m['n_cards']} core cards across 6 categories, including permanent Usher & Wave tools and Dream Machine.",
            "Filter All Cards",
            True,
        ),
        (
            f"Beginner Guide & {m['n_controls']} Controls",
            f"{BASE}beginners-guide/",
            f"/assets/{GAME}/icons/strong-wave.webp",
            f"First 30 minutes route, PC shortcuts (double-tap Q, G heat map), v{v} mobile landscape touch, and {m['n_stranded']} stranded cures.",
            "Read Starter Steps",
            False,
        ),
        (
            f"{m['n_stations']} Stations, {m['n_passengers']} Passengers & {m['n_events']} Events",
            f"{BASE}stations-and-events/",
            f"/assets/{GAME}/icons/double-decker.webp",
            f"Central, Riverside, and outdoor Old Market unlocks, Day {m['ext_days_text']} extensions, and Cup Final counters.",
            "View Station Maps",
            False,
        ),
        (
            f"All {m['n_achievements']} Achievements Checklist",
            f"{BASE}achievements/",
            f"/assets/{GAME}/icons/lucky-paint.webp",
            f"Filterable tracker for all {m['n_achievements']} achievements with exact thresholds for Dream Machine, Master Planner, and Ghost Train.",
            "Track Achievements",
            False,
        ),
        (
            f"Smelly Rule & +{cross}% Circle Crosses",
            f"{BASE}secret-combos/#props-table",
            f"/assets/{GAME}/icons/tidy-station.webp",
            f"How v{v} reach circles boost different props by +{cross}% while keeping bins 1 tile away from Vending and Food kiosks.",
            "Check All Props",
            False,
        ),
    ]
    entry_cards_html = []
    for title_e, href_e, ico_e, desc_e, cta_e, feat in hub_entries:
        cls = "mm-entry-card is-featured" if feat else "mm-entry-card"
        entry_cards_html.append(
            f'<a class="{cls}" href="{escape(href_e)}">'
            f'<div class="mm-entry-top">{icon_img(ico_e, cls="mm-entry-icon")}<span class="mm-entry-title">{escape(title_e)}</span></div>'
            f'<p class="mm-entry-desc">{escape(desc_e)}</p>'
            f'<span class="mm-entry-cta">{escape(cta_e)} &rarr;</span>'
            '</a>'
        )

    updates_html = []
    for u in latest_updates_list(data, m):
        updates_html.append(
            f'<li><time datetime="{escape(u["date"])}">{escape(u["date"])}</time>'
            f'<span><a href="{escape(u["href"])}">{escape(u["text"])}</a></span></li>'
        )

    faqs = [
        (
            f"What are the {m['n_combos']} secret prop combos in Metro Madness v{v}?",
            (
                f"The {m['n_combos']} hidden three-prop sets are Rest stop (Bench + Bin + Plant), Green wave (2 Long planters + 1 Plant, or 3 Long planters), "
                "Recycling point (2 Bins + 1 Big bin), Waiting room (2 Benches + 1 Station clock), and Food hall (Food kiosk + Vending machine + Round bench). "
                f"Leave their overlapping circles standing for one full day to earn +{bonus} points and double output."
            ),
            ("Test any 3 props in the Secret Combo Checker", f"{BASE}secret-combos/#mm-combo-checker"),
        ),
        (
            "Can you play Metro Madness on mobile phones and tablets?",
            (
                f"Yes. Patch v{v} Handheld added full mobile and tablet landscape support in the browser on itch.io. "
                "Turn your phone sideways to tap to place props, drag to move them, press and hold to empty bins or mop puddles, and use dedicated Rotate, Remove, and Pause buttons."
            ),
            ("See all PC and mobile controls", f"{BASE}beginners-guide/#controls-table"),
        ),
        (
            "Why does a Vending machine or Food kiosk turn Smelly?",
            (
                "Placing a Bin or Big bin directly adjacent to a Vending machine or Food kiosk turns the food stand Smelly and shuts off its reach circle so nobody gets hungry there. "
                "Leave at least one full empty tile between bins and food stands — their outer circles can still cross safely."
            ),
            ("Browse all prop circle rules", f"{BASE}secret-combos/#props-table"),
        ),
        (
            "How do you unlock Riverside and Old Market stations?",
            (
                "Central acts as the 4-day tutorial where Days 1–3 cannot be failed; finishing Day 4 unlocks Riverside. "
                "Reaching Riverside's target score unlocks the outdoor Old Market station with street buses, rain, and snow. Harbour and Hill Park remain under construction in v0.4."
            ),
            ("Read the full station unlock and extension guide", f"{BASE}stations-and-events/"),
        ),
        (
            "Do Usher and Wave-through card upgrades reset when a run ends?",
            (
                f"No. Starting in v{v}, Usher and Wave-through upgrades sit in their own permanent card category. "
                "Once you draft one, you keep it permanently across every station and every future run, even after a failed shift."
            ),
            ("Filter permanent Usher & Wave cards", f"{BASE}cards/?cat=usher%20%26%20wave#mm-cards-tool"),
        ),
        (
            "Where can you play Metro Madness online for free?",
            (
                "Metro Madness runs free as an HTML5 Unity WebGL game directly on Goober Studios' official itch.io page. "
                "Because itch.io blocks third-party hotlink embedding, launch the latest build directly on the official itch.io page for full leaderboard and save support."
            ),
            None,
        ),
    ]

    main_html = f'''<main id="main-content" class="mm-hub-main">
    <section class="mm-hero-band">
      <div class="mm-hero-wrap">
        <div class="mm-hero-copy">
          <div class="mm-status-strip">
            <span class="mm-pill mm-pill--red">Patch {escape(data['version_label'])}</span>
            <span class="mm-pill mm-pill--blue">{escape(data['platform_label'])}</span>
            <span class="mm-pill">Unofficial Guide · Updated {escape(upd)}</span>
          </div>
          <h1>Metro Madness Guide &amp; Wiki</h1>
          <p class="mm-hero-lead">Patch v{escape(v)} handbook &amp; tracked database for Goober Studios' subway platform roguelike — exact recipes for all {m['n_combos']} hidden secret prop combos (+{bonus} &amp; &times;2), {m['n_props']} tracked prop circles, {m['n_cards']} core upgrade cards, {m['n_stations']} playable stations, and all {m['n_achievements']} achievements.</p>
          <div class="mm-cta-row">
            <a class="mm-btn" href="{BASE}secret-combos/#mm-combo-checker">Check {m['n_combos']} Secret Combos</a>
            <a class="mm-btn mm-btn--secondary" href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Play Official v{escape(v)} on itch.io</a>
          </div>
          <nav class="mm-quick-jump" aria-label="Quick jump to Metro Madness tools">
            <a href="{BASE}secret-combos/">Secret Combos ({m['n_combos']})</a>
            <a href="{BASE}cards/?build=dream-machine#mm-cards-tool">Dream Machine</a>
            <a href="{BASE}cards/?cat=usher%20%26%20wave#mm-cards-tool">Permanent Tools</a>
            <a href="{BASE}beginners-guide/#stranded-fixes">Stranded Fixes ({m['n_stranded']})</a>
            <a href="{BASE}stations-and-events/#events">Day Events ({m['n_events']})</a>
            <a href="{BASE}achievements/">Achievements ({m['n_achievements']})</a>
          </nav>
        </div>
        <div class="mm-hero-visual">
          <img src="/assets/{GAME}/frames/platform-rush-1280.webp" srcset="/assets/{GAME}/frames/platform-rush-800.webp 800w, /assets/{GAME}/frames/platform-rush-1280.webp 1280w" sizes="(max-width: 900px) 94vw, 520px" width="{hero_w}" height="{hero_h}" alt="Metro Madness crowded dual-track platform with blue Usher arrow, Wave-through ring, and impatient red commuter speech bubbles" fetchpriority="high" decoding="async">
          <div class="mm-stat-rail">
            <div class="mm-stat-cell"><strong>{m['n_combos']}</strong><span>Secret Sets</span></div>
            <div class="mm-stat-cell"><strong>{m['n_props']}</strong><span>Props</span></div>
            <div class="mm-stat-cell"><strong>{m['n_cards']}</strong><span>Core Cards</span></div>
            <div class="mm-stat-cell"><strong>{m['n_achievements']}</strong><span>Achievements</span></div>
          </div>
        </div>
      </div>
    </section>

    <div class="mm-hub-body">
      <section aria-labelledby="hub-secrets-h2" data-hub-entries>
        <h2 id="hub-secrets-h2">All {m['n_combos']} Secret Three-Prop Combos (v{escape(v)} Quick Map)</h2>
        <p class="mm-prose">In v{escape(v)}, every prop projects a reach circle. Overlapping two different prop types makes both +{cross}% stronger, and keeping any of the {m['n_combos']} hidden three-prop sets overlapping for one full day awards <strong>+{bonus} bonus points</strong> and doubles their ongoing layout effect.</p>
        <div class="mm-secret-strip">{"".join(secret_nodes)}</div>
      </section>

      <section aria-labelledby="hub-entries-h2">
        <h2 id="hub-entries-h2">Metro Madness Guides &amp; Interactive Databases</h2>
        <div class="mm-entries-grid">{"".join(entry_cards_html)}</div>
      </section>

      <section aria-labelledby="hub-updates-h2">
        <h2 id="hub-updates-h2">Latest Patch &amp; Guide Updates</h2>
        <ul class="mm-updates">{"".join(updates_html)}</ul>
        <p><a href="{escape(data['devlog_url'])}" target="_blank" rel="noopener noreferrer">Read Goober Studios' official Metro Madness devlog on itch.io</a></p>
      </section>

      <section aria-labelledby="hub-about-h2">
        <h2 id="hub-about-h2">How Metro Madness Plays</h2>
        <p class="mm-prose">Metro Madness is a minimalist 2D roguelike subway simulation where you cannot click individual commuters to move them. Instead, you design platform layouts between days with props and cards, steer live surges with Usher arrows (<strong>Q</strong>) and Wave-through rings (<strong>E</strong>), clear puddles and bins by holding click, and survive escalating rush-hour crowds across {m['n_stations']} playable stations ({", ".join(s["name"] for s in data["stations"])}).</p>
        {picture_figure("station-overview", "Metro Madness top-down station overview showing dual tracks, Wave (E) and Usher (Q) buttons, speed controls, and floor selector")}
      </section>

      {render_faq_section(faqs)}
    </div>
  </main>'''

    title = f"Metro Madness Guide (v{v}): {m['n_combos']} Secret Combos & Cards"
    desc = (
        f"Metro Madness v{v} guide: all {m['n_combos']} secret prop combos (+{bonus}), {m['n_props']} prop circles, "
        f"{m['n_cards']} cards, {m['n_stations']} stations, and {m['n_achievements']} achievements."
    )
    html_s = page_shell(
        title=title,
        description=desc,
        canonical_path=BASE,
        body_classes=f"guide-layout {GAME}-theme {GAME}-hub",
        data_format="hub",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/cover-800.webp",
        include_ads=True,
        include_hub_css=True,
        include_tools_js=False,
    )
    return html_s, [(q, a) for q, a, _ in faqs]


def render_secret_combos(data: dict, m: dict):
    v = data["version"]
    upd = data["updated"]
    bonus = data["secret_combo_discovery_bonus"]
    mult = data.get("secret_combo_repeat_multiplier", 2)
    cross = data["circle_cross_bonus_pct"]

    def fmt_rule(tpl: str) -> str:
        return (
            tpl.replace("{bonus}", str(bonus))
            .replace("{mult}", str(mult))
            .replace("{cross}", str(cross))
            .replace("{version}", str(v))
        )

    prop_options = "".join(
        f'<option value="{escape(pr["slug"])}">{escape(pr["name"])} ({escape(pr["category"])})</option>'
        for pr in data["props"]
    )
    preset_btns = []
    for c in data["secret_combos"]:
        preset_str = ",".join(c["preset_props"])
        preset_btns.append(
            f'<button type="button" class="mm-chip" data-combo-slug="{escape(c["slug"])}" '
            f'data-preset-combo="{escape(preset_str)}">'
            f'{escape(c["name"])}</button>'
        )
    combo_rules_payload = {
        "version": v,
        "discovery_bonus": bonus,
        "repeat_multiplier": mult,
        "cross_bonus_pct": cross,
        "prop_groups": data["prop_groups"],
        "secret_combos": [
            {
                "slug": c["slug"],
                "name": c["name"],
                "matcher": c["matcher"],
                "preset_props": c["preset_props"],
                "checker_note": c["checker_note"],
            }
            for c in data["secret_combos"]
        ],
        "snack_corner": data["card_synergy_combo"],
        "smelly_rule": data["smelly_rule"],
    }
    combo_rules_json = json.dumps(combo_rules_payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    combo_cards = []
    for c in data["secret_combos"]:
        rec_lis = "".join(f"<li>{escape(r)}</li>" for r in c["recipe"])
        combo_cards.append(
            f'<article class="mm-combo-card" id="combo-{escape(c["slug"])}" data-line="{escape(c["line_color"])}">'
            f'<div class="mm-card-head">{icon_img(c["icon"], cls="mm-card-icon")}'
            f'<div><span class="mm-pill mm-pill--{escape(c["line_color"])}">{escape(c["line_code"])} · +{bonus} &amp; &times;{mult}</span>'
            f'<h3 style="margin:4px 0 0">{escape(c["name"])}</h3></div></div>'
            f'<ul class="mm-recipe-list">{rec_lis}</ul>'
            f'<p>{escape(fmt_rule(c["ongoing_effect"]))}</p>'
            f'<p><strong>Placement:</strong> {escape(c["placement_tip"])}</p>'
            '</article>'
        )

    cat_opts = '<option value="all">All categories</option>' + "".join(
        f'<option value="{escape(cat.lower())}">{escape(cat)}</option>' for cat in m["prop_cats"]
    )
    prop_chips = [f'<button type="button" class="mm-chip is-active" data-filter-chip="all" aria-pressed="true">All ({m["n_props"]})</button>']
    for cat in m["prop_cats"]:
        cnt = sum(1 for pr in data["props"] if pr["category"] == cat)
        prop_chips.append(
            f'<button type="button" class="mm-chip" data-filter-chip="{escape(cat.lower())}" aria-pressed="false">{escape(cat)} ({cnt})</button>'
        )

    prop_rows = []
    for pr in data["props"]:
        smelly_flag = "smelly" if pr["smelly_risk"] != "None" else "safe"
        prop_rows.append(
            f'<tr id="prop-{escape(pr["slug"])}" data-slug="{escape(pr["slug"])}" data-name="{escape(pr["name"].lower())}" '
            f'data-cat="{escape(pr["category"].lower())}" data-extra="{smelly_flag}">'
            f'<td><div class="mm-cell-entity">{icon_img(pr["icon"])}<strong>{escape(pr["name"])}</strong></div></td>'
            f'<td>{escape(pr["category"])}</td>'
            f'<td>{escape(pr["circle_role"])}</td>'
            f'<td>{escape(pr["combo_group"])}</td>'
            f'<td>{escape(pr["smelly_risk"])}</td>'
            '</tr>'
        )
    prop_rows.append('<tr class="mm-empty-row" hidden><td colspan="5">No props match your current filter. Click Reset to view all props.</td></tr>')

    sc = data["card_synergy_combo"]
    faqs = [
        (
            "How long must a secret three-prop combo stay active to unlock?",
            (
                f"All three props must have overlapping reach circles for one complete day. At the end of that day the game awards +{bonus} points, "
                "records the set permanently in your Prop Guide, and doubles output for commuters helped inside that combo."
            ),
            None,
        ),
        (
            "Does Green wave work with three regular Plants?",
            (
                "No. Green wave requires three green props whose circles cross and at least two of them must be Long planters — "
                "use 2 Long planters + 1 Plant, or 3 Long planters."
            ),
            None,
        ),
        (
            f"Do two identical props give the +{cross}% circle crossing bonus?",
            (
                f"No. In v{v}, only two different prop types crossing each other gain the +{cross}% boost. "
                "Two identical props (such as two Small benches) do not add a cross bonus unless paired with a third prop that completes a Secret Set like Waiting room."
            ),
            None,
        ),
        (
            "How do you trigger Snack Corner without causing Smelly?",
            (
                "Place the Bin at least one full tile away from the Vending machine so the tiles do not touch, then overlap both of their reach circles with any Bench. "
                "Interior Designer (+1 cell reach) makes safe spacing even easier."
            ),
            ("Browse Interior Designer and Showcase Paint in the Cards Database", f"{BASE}cards/?build=layout-combo#mm-cards-tool"),
        ),
    ]

    main_html = f'''<main id="main-content" class="mm-main">
    <nav class="mm-breadcrumb" aria-label="Breadcrumb"><a href="{BASE}">Metro Madness</a> / <span>Secret Combos &amp; Props</span></nav>
    <div class="mm-page-head" id="guide">
      <h1>Metro Madness Secret Combos ({m['n_combos']}) &amp; Props Guide</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>

    <div class="mm-answer">
      <p><strong>Quick Answer:</strong> Overlap any of the <strong>{m['n_combos']} hidden three-prop sets</strong> for one full day to earn <strong>+{bonus} points</strong> and <strong>&times;2 output</strong>: <strong>Rest stop</strong>, <strong>Green wave</strong>, <strong>Recycling point</strong>, <strong>Waiting room</strong>, and <strong>Food hall</strong>. Two different crossing circles gain <strong>+{cross}%</strong>; keep bins 1 cell away from food stands to avoid <strong>Smelly</strong>.</p>
    </div>

    <nav class="mm-toc" aria-label="On this page">
      <a href="#mm-combo-checker">Secret Combo Checker</a>
      <a href="#all-secret-combos">All {m['n_combos']} Secret Recipes</a>
      <a href="#snack-corner-smelly">Snack Corner &amp; Smelly Rules</a>
      <a href="#props-table">All {m['n_props']} Props Table</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section class="mm-tool" id="mm-combo-checker" aria-labelledby="checker-h2">
      <h2 id="checker-h2" style="margin-top:0">Interactive 3-Prop Secret Combo Checker</h2>
      <p>Pick any three props (or click a preset) to verify whether their crossing circles unlock a Secret Set, trigger the Snack Corner card bonus, grant +{cross}% cross synergy, or risk Smelly.</p>
      <div class="mm-chip-row">{"".join(preset_btns)}</div>
      <div class="mm-filter-bar">
        <div class="mm-field"><label for="mm-prop-1">Prop 1</label><select id="mm-prop-1">{prop_options}</select></div>
        <div class="mm-field"><label for="mm-prop-2">Prop 2</label><select id="mm-prop-2">{prop_options}</select></div>
        <div class="mm-field"><label for="mm-prop-3">Prop 3</label><select id="mm-prop-3">{prop_options}</select></div>
      </div>
      <button type="button" id="mm-combo-reset" class="mm-btn mm-btn--secondary">Reset to Rest stop</button>
      <div id="mm-combo-output" class="mm-result-box" aria-live="polite"></div>
      <script type="application/json" id="mm-combo-rules">{combo_rules_json}</script>
    </section>

    <section id="all-secret-combos">
      <h2>All {m['n_combos']} Secret Three-Prop Combos (+{bonus} &amp; &times;2)</h2>
      <p class="mm-prose">In the in-game Prop Guide, all {m['n_combos']} secret sets appear as <code>???</code> until you leave the exact three props overlapping for one full day. Discovering one unlocks <strong>Secret Ingredient</strong> and completing all {m['n_combos']} unlocks <strong>Master Planner</strong> (<a href="{BASE}achievements/#ach-combo5">view achievement</a>).</p>
      <div class="mm-grid-2">{"".join(combo_cards)}</div>
      {picture_figure("platform-rush", "Crowded Metro Madness platform with passengers waiting beside dual tracks, a blue Usher arrow, and a circular Wave-through ring")}
    </section>

    <section id="snack-corner-smelly">
      <h2>Snack Corner Card Synergy &amp; Smelly Bin Rule</h2>
      <div class="mm-grid-2">
        <article class="mm-card">
          <h3>{escape(sc['name'])}</h3>
          <p><strong>Required Props:</strong> {escape(' + '.join(sc['recipe']))}</p>
          <p>{escape(fmt_rule(sc['effect']))}</p>
        </article>
        <article class="mm-card">
          <h3>Avoid Smelly Food Stands</h3>
          <p>Patch v{escape(v)} removed old negative clash penalties, replacing them with one strict spacing rule: a Bin or Big bin placed directly touching a Vending machine or Food kiosk turns the stand <strong>Smelly</strong> and turns its circle off until you drag the bin one tile away.</p>
        </article>
      </div>
    </section>

    <section id="props-table">
      <h2>All {m['n_props']} Props &amp; Reach Circle Effects</h2>
      <div id="mm-props-tool" class="mm-tool">
        <div class="mm-chip-row">{"".join(prop_chips)}</div>
        <div class="mm-filter-bar">
          <div class="mm-field"><label for="mm-props-search">Search prop or effect</label><input id="mm-props-search" type="search" placeholder="e.g. bench, clock, smelly, 60%"></div>
          <div class="mm-field"><label for="mm-props-cat">Category</label><select id="mm-props-cat">{cat_opts}</select></div>
          <div class="mm-field"><label for="mm-props-smelly">Smelly Interaction</label><select id="mm-props-smelly"><option value="all">All props</option><option value="smelly">Has Smelly interaction</option><option value="safe">Safe beside any prop</option></select></div>
          <div class="mm-field"><label for="mm-props-sort">Sort props</label><select id="mm-props-sort"><option value="default">Default order</option><option value="name">Name (A-Z)</option><option value="cat">Category (A-Z)</option></select></div>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:8px">
          <p class="mm-status-line" data-role="status" aria-live="polite" style="margin:0">Showing {m['n_props']} of {m['n_props']} props</p>
          <button type="button" class="mm-btn mm-btn--secondary" data-role="reset">Reset filters</button>
        </div>
        <div class="mm-table-wrap">
          <table class="mm-table">
            <thead><tr><th>Prop</th><th>Category</th><th>v{escape(v)} Circle / Placement Effect</th><th>Combo Role</th><th>Smelly Rule</th></tr></thead>
            <tbody>{"".join(prop_rows)}</tbody>
          </table>
        </div>
      </div>
      {picture_figure("station-overview", "Top-down Metro Madness dual-track station view showing tiled platforms, staircases, and waiting passengers")}
      <p>Need cards that expand circle reach? See <a href="{BASE}cards/?build=layout-combo#mm-cards-tool">Interior Designer, Showcase Paint, and Showroom in the Cards Database</a>, or launch the game on <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Goober Studios' official itch.io page</a>.</p>
    </section>

    {render_faq_section(faqs)}
    <p><a href="#guide">Back to top</a></p>
  </main>'''

    title = f"Metro Madness Secret Combos ({m['n_combos']}) & {m['n_props']} Props (v{v})"
    desc = (
        f"Exact recipes for all {m['n_combos']} Metro Madness v{v} secret prop combos (+{bonus}), "
        f"interactive 3-prop checker, {m['n_props']} prop circles, and Smelly bin spacing."
    )
    html_s = page_shell(
        title=title,
        description=desc,
        canonical_path=f"{BASE}secret-combos/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/platform-rush-800.webp",
        include_ads=True,
        include_tools_js=True,
    )
    return html_s, [(q, a) for q, a, _ in faqs]


def render_cards(data: dict, m: dict):
    v = data["version"]
    upd = data["updated"]

    cat_opts = '<option value="all">All 6 categories</option>' + "".join(
        f'<option value="{escape(c.lower())}">{escape(c)}</option>' for c in m["card_cats"]
    )
    build_opts = (
        '<option value="all">All archetypes</option>'
        '<option value="dream-machine">Dream Machine (Train Capacity)</option>'
        '<option value="layout-combo">Secret Combo &amp; Layout Multiplier</option>'
        '<option value="old-market">Old Market Bus Transfers</option>'
        '<option value="zero-strand">Zero-Strand Safety</option>'
        '<option value="score-engine">High-Score Engine</option>'
        '<option value="permanent-tools">Permanent Usher &amp; Wave</option>'
    )
    chips = [f'<button type="button" class="mm-chip is-active" data-filter-chip="all" aria-pressed="true">All ({m["n_cards"]})</button>']
    for cat in m["card_cats"]:
        cnt = sum(1 for c in data["cards"] if c["category"] == cat)
        chips.append(
            f'<button type="button" class="mm-chip" data-filter-chip="{escape(cat.lower())}" aria-pressed="false">{escape(cat)} ({cnt})</button>'
        )

    rows = []
    for c in data["cards"]:
        rows.append(
            f'<tr id="card-{escape(c["slug"])}" data-slug="{escape(c["slug"])}" data-name="{escape(c["name"].lower())}" '
            f'data-cat="{escape(c["category"].lower())}" data-extra="{escape(c["build_tag"])}">'
            f'<td><div class="mm-cell-entity">{icon_img(c["icon"])}<strong>{escape(c["name"])}</strong></div></td>'
            f'<td>{escape(c["category"])}</td>'
            f'<td><span class="mm-pill">{escape(c["rarity"])}</span></td>'
            f'<td>{escape(c["effect"])}</td>'
            f'<td>{escape(c["drawback"])}</td>'
            f'<td>{escape(c["note"])}</td>'
            '</tr>'
        )
    rows.append('<tr class="mm-empty-row" hidden><td colspan="6">No cards match your current filter. Click Reset to view all cards.</td></tr>')

    build_cards = []
    for b in data["builds"]:
        clist = "".join(f"<li>{escape(x)}</li>" for x in b["core_cards"])
        build_cards.append(
            f'<article class="mm-card" id="build-{escape(b["slug"])}">'
            f'<span class="mm-pill mm-pill--blue">{escape(b["best_station"])}</span>'
            f'<h3>{escape(b["name"])}</h3>'
            f'<p><strong>Goal:</strong> {escape(b["goal"])}</p>'
            f'<ul class="mm-recipe-list">{clist}</ul>'
            f'<p>{escape(b["why"])}</p>'
            f'<p><strong>Draft Order:</strong> {escape(b["play_order"])}</p>'
            '</article>'
        )

    faqs = [
        (
            f"When do card nights happen in Metro Madness v{v}?",
            (
                f"Card nights trigger on {data['card_night_cadence']}. "
                f"You can reroll up to {data['reroll_cap']} times per run, buy shop extras like Insurance or Perfect-Day Bet, and keep 1 Station or Crowd card permanently for that station after a run (2 keepers if you reach Day {data['keeper_day_threshold']})."
            ),
            None,
        ),
        (
            "Which 5 cards unlock the Dream Machine achievement?",
            (
                "Draft and hold Longer Carriages, Extra Cart, More Seats, Double Doors, and Connect the Tubes in the same run. "
                "Take platform length extensions early on Riverside so Extra Cart can attach to every train."
            ),
            ("Track Dream Machine in the Achievements Checklist", f"{BASE}achievements/#ach-metromax"),
        ),
        (
            "Which cards stay unlocked permanently across all runs?",
            (
                f"In v{v}, every card inside the Usher & Wave category (Strong Wave, Big Wave, Quick Wave, Packed House, Long Haul, Open Lane, Double Draw) stays permanently unlocked across all stations and future runs once drafted."
            ),
            None,
        ),
    ]

    main_html = f'''<main id="main-content" class="mm-main">
    <nav class="mm-breadcrumb" aria-label="Breadcrumb"><a href="{BASE}">Metro Madness</a> / <span>Cards &amp; Builds</span></nav>
    <div class="mm-page-head" id="guide">
      <h1>Metro Madness Cards Database ({m['n_cards']}) &amp; Best Builds</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>

    <div class="mm-answer">
      <p><strong>Quick Answer:</strong> Card nights arrive on <strong>{escape(data['card_night_cadence'])}</strong> across 6 categories (Metro, Props, Station, Ticketing, Crowd, and permanent Usher &amp; Wave). Filter <strong>{m['n_cards']} tracked core cards</strong> from the wider v{escape(v)} pool below or review <strong>{m['n_builds']} editorial synergy builds</strong>.</p>
      <p><strong>Top Priority Picks:</strong> Prioritize <strong>Usher &amp; Wave</strong> cards early (permanent across all runs in v{escape(v)}), then pair <strong>Interior Designer</strong> + <strong>Showcase Paint</strong> for layout multipliers or <strong>Contactless Ticketing</strong> + <strong>Stair Rails</strong> for low-strand survival.</p>
    </div>

    <nav class="mm-toc" aria-label="On this page">
      <a href="#mm-cards-tool">Filterable Cards Table ({m['n_cards']})</a>
      <a href="#meta-builds">{m['n_builds']} Best Builds</a>
      <a href="#shop-keepers">Rerolls, Shop &amp; Keepers</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="mm-cards-tool" class="mm-tool" aria-labelledby="cards-table-h2">
      <h2 id="cards-table-h2" style="margin-top:0">Filter All {m['n_cards']} Metro Madness Core Cards</h2>
      <div class="mm-chip-row">{"".join(chips)}</div>
      <div class="mm-filter-bar">
        <div class="mm-field"><label for="mm-cards-search">Search card name or effect</label><input id="mm-cards-search" type="search" placeholder="e.g. Double Doors, Showcase, Bus Pass"></div>
        <div class="mm-field"><label for="mm-cards-cat">Category</label><select id="mm-cards-cat">{cat_opts}</select></div>
        <div class="mm-field"><label for="mm-cards-build">Build Archetype</label><select id="mm-cards-build">{build_opts}</select></div>
        <div class="mm-field"><label for="mm-cards-sort">Sort cards</label><select id="mm-cards-sort"><option value="default">Default order</option><option value="name">Name (A-Z)</option><option value="cat">Category (A-Z)</option></select></div>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:8px">
        <p class="mm-status-line" data-role="status" aria-live="polite" style="margin:0">Showing {m['n_cards']} of {m['n_cards']} cards</p>
        <button type="button" class="mm-btn mm-btn--secondary" data-role="reset">Reset filters</button>
      </div>
      <div class="mm-table-wrap">
        <table class="mm-table">
          <thead><tr><th>Card</th><th>Category</th><th>Rarity</th><th>Effect</th><th>Drawback</th><th>Synergy Note</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
      </div>
    </section>

    <section id="meta-builds">
      <h2>{m['n_builds']} Best Metro Madness Builds (v{escape(v)})</h2>
      <div class="mm-grid-2">{"".join(build_cards)}</div>
      {picture_figure("cards-wall", "Metro Madness card selection screen displaying hand-drawn upgrade cards including Vending Upgrade Tier II, Comfy Seats, and passenger cards")}
    </section>

    <section id="shop-keepers">
      <h2>Rerolls, Shop Perks &amp; Permanent Keepers</h2>
      <div class="mm-grid-3">
        <article class="mm-card">
          <h3>Rerolls (Up to {data['reroll_cap']}/Run)</h3>
          <p>Save your {data['reroll_cap']} rerolls for odd-night drafts where you need the final piece of Dream Machine, a Secret Combo prop pack, or Contactless Ticketing.</p>
        </article>
        <article class="mm-card">
          <h3>Shop: Insurance &amp; Perfect-Day Bet</h3>
          <p>Spend score on <strong>Insurance</strong> (empties the stranded counter once instead of ending your run), <strong>Perfect-Day Bet</strong> (wins extra points on zero-strand days), or <strong>Sell Back</strong> (+150 common / +300 rare).</p>
        </article>
        <article class="mm-card">
          <h3>Keepers (Day {data['keeper_day_threshold']}+ = 2)</h3>
          <p>After a run finishes, lock 1 Station or Crowd card permanently onto that station. Reaching Day {data['keeper_day_threshold']} lets you keep 2 cards at once.</p>
        </article>
      </div>
      <p>Combine card synergies with all <a href="{BASE}secret-combos/">{m['n_combos']} hidden Secret Prop Combos</a>, or try these decks on <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Goober Studios' official itch.io build</a>.</p>
    </section>

    {render_faq_section(faqs)}
    <p><a href="#guide">Back to top</a></p>
  </main>'''

    title = f"Metro Madness Cards ({m['n_cards']}) & {m['n_builds']} Best Builds (v{v})"
    desc = (
        f"Filter all {m['n_cards']} Metro Madness v{v} cards across 6 categories, permanent Usher & Wave upgrades, "
        f"and {m['n_builds']} meta builds including Dream Machine."
    )
    html_s = page_shell(
        title=title,
        description=desc,
        canonical_path=f"{BASE}cards/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/cards-wall-800.webp",
        include_ads=True,
        include_tools_js=True,
    )
    return html_s, [(q, a) for q, a, _ in faqs]


def render_beginners(data: dict, m: dict):
    v = data["version"]
    upd = data["updated"]
    bonus = data["secret_combo_discovery_bonus"]
    cross = data["circle_cross_bonus_pct"]

    ctrl_rows = "".join(
        f'<tr><td><strong>{escape(c["input"])}</strong></td><td>{escape(c["platform"])}</td><td>{escape(c["action"])}</td></tr>'
        for c in data["controls"]
    )
    strand_rows = "".join(
        f'<tr><td><strong>{escape(s["cause"])}</strong></td><td>{escape(s["meaning"])}</td><td>{escape(s["fix"])}</td></tr>'
        for s in data["stranded_causes"]
    )

    faqs = [
        (
            "How does the red patience meter work?",
            (
                "Each commuter's circle fills red as they wait and miss trains. Missing one train fills the meter halfway; sitting on a bench calms them back down to one-third so they can wait for one extra train (two extra with Comfy Seats). A full red meter means they walk out stranded."
            ),
            None,
        ),
        (
            "How do you replay the same Usher arrow fast?",
            (
                "On PC, tap Q twice quickly whenever Usher is ready to drop the arrow on the exact spot you placed it last time. This keeps bottlenecked stairs and doors flowing without redrawing."
            ),
            None,
        ),
        (
            "Does Wave-through work on ticket booths and stairs?",
            (
                "Yes. Dropping a Wave-through ring (E) over a ticket booth or kiosk makes tickets sell 50% faster by default (and double speed with upgrades). Usher arrows also work on staircases with a narrower lane."
            ),
            ("See all permanent Usher & Wave cards", f"{BASE}cards/?cat=usher%20%26%20wave#mm-cards-tool"),
        ),
    ]

    main_html = f'''<main id="main-content" class="mm-main">
    <nav class="mm-breadcrumb" aria-label="Breadcrumb"><a href="{BASE}">Metro Madness</a> / <span>Beginner Guide</span></nav>
    <div class="mm-page-head" id="guide">
      <h1>Metro Madness Beginner Guide, Controls &amp; Stranded Fixes</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>

    <div class="mm-answer">
      <p><strong>First 30 Minutes Action Plan:</strong></p>
      <ol>
        <li><strong>Clear Central Days 1–4 first:</strong> Days 1–3 cannot be failed, and finishing Day 4 permanently unlocks Riverside.</li>
        <li><strong>Overlap different prop circles (+{cross}%):</strong> Point at any prop to preview its reach circle (click to pin it) and pair two different prop types — never put a Bin touching a Vending machine or Food kiosk (Smelly).</li>
        <li><strong>Unlock Rest stop early (+{bonus} &amp; &times;2):</strong> Overlap any Bench + Bin + Plant for one full day (<a href="{BASE}secret-combos/">see all {m['n_combos']} Secret Combos</a>).</li>
        <li><strong>Use Space + G Heat Map every evening:</strong> Press <strong>G</strong> to see bright red congestion hotspots before placing props in prep.</li>
        <li><strong>Double-tap Q &amp; Wave ticket booths:</strong> Double-tap <strong>Q</strong> to repeat your last Usher arrow instantly, and drop <strong>E</strong> (Wave-through) over ticket queues to sell tickets 50% faster.</li>
        <li><strong>Draft permanent Usher &amp; Wave cards first:</strong> In v{escape(v)}, tool upgrades stay permanently across every station and future run.</li>
        <li><strong>Hold-click to maintain on x1 speed:</strong> Hold left-click to empty full bins (adjacent bins clear together), mop puddles, and wake bench sleepers before cleaning the bench.</li>
      </ol>
    </div>

    <nav class="mm-toc" aria-label="On this page">
      <a href="#controls-table">PC &amp; Mobile Controls ({m['n_controls']})</a>
      <a href="#core-loop">Core Loop &amp; Patience Meter</a>
      <a href="#stranded-fixes">Fix All {m['n_stranded']} Stranded Causes</a>
      <a href="#mistakes">Common Beginner Mistakes</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="controls-table">
      <h2>All {m['n_controls']} PC &amp; Mobile Handheld Controls (v{escape(v)})</h2>
      <p class="mm-prose">Patch v{escape(v)} Handheld brings full one-finger mobile and tablet landscape play alongside PC shortcuts. Use the speed keys aggressively: speed up to <strong>3</strong> during quiet mornings and drop back to <strong>1</strong> or <strong>Space</strong> during heavy train overlaps.</p>
      <div class="mm-table-wrap">
        <table class="mm-table">
          <thead><tr><th>Key / Gesture</th><th>Platform</th><th>Action</th></tr></thead>
          <tbody>{ctrl_rows}</tbody>
        </table>
      </div>
      {picture_figure("station-overview", "Metro Madness platform interface showing Wave (E) and Usher (Q) buttons on the left, Day and x1 speed at top right, and floor switcher buttons at bottom right", eager=True)}
    </section>

    <section id="core-loop">
      <h2>Core Gameplay Loop &amp; Red Patience Meter</h2>
      <p class="mm-prose">Every shift alternates between a timed <strong>Day Phase</strong> (trains arrive, doors slide open, commuters stream in and out) and an untimed <strong>Prep Phase</strong> where you place props, rotate items with <strong>R</strong>, and draft cards on odd nights ({escape(data['card_night_cadence'])}). Click any commuter mid-day to inspect their portrait, destination, current activity, and remaining patience.</p>
      {picture_figure("platform-rush", "Metro Madness platform scene showing red commuter speech bubbles, a blue directional Usher arrow, and a Wave-through ring")}
    </section>

    <section id="stranded-fixes">
      <h2>How to Fix All {m['n_stranded']} Stranded Failure Causes</h2>
      <p class="mm-prose">Too many stranded commuters end your run. At the end of a shift, Metro Madness tells you which bottleneck caused the majority of walkouts — match that exact cause below to fix it on the very next prep phase.</p>
      <div class="mm-table-wrap">
        <table class="mm-table">
          <thead><tr><th>Stranded Cause</th><th>What Happened</th><th>Immediate Fix</th></tr></thead>
          <tbody>{strand_rows}</tbody>
        </table>
      </div>
      {picture_figure("stranded-screen", "Metro Madness end-of-day stranded commuter breakdown screen showing a red patience icon and ticket queue reason")}
    </section>

    <section id="mistakes">
      <h2>5 Common Beginner Mistakes to Avoid</h2>
      <ol class="mm-prose">
        <li><strong>Putting bins flush against food stands:</strong> Even one touching side triggers <strong>Smelly</strong> and shuts off the Vending machine or Food kiosk circle. Leave 1 empty cell between them.</li>
        <li><strong>Placing props directly in front of train doors:</strong> Doorway clutter traps exiting passengers inside the cart, causing <em>Missed Stop</em> strandings. Keep a 2-cell clear strip along train edges.</li>
        <li><strong>Stacking identical props together:</strong> Two Small benches overlapping do not trigger the +{cross}% boost. Always mix different prop categories or complete a <a href="{BASE}secret-combos/">3-prop Secret Combo</a>.</li>
        <li><strong>Trying to Usher Elderly travellers:</strong> Elderly riders completely ignore Usher arrows and Wave-through rings. Place benches near doors for them instead.</li>
        <li><strong>Breaking up Networking Event circles:</strong> Ushering or Waving through talking Business commuters deducts &minus;15 points; leave them alone for +25 points.</li>
      </ol>
      <p>Ready to climb the global leaderboard? Check <a href="{BASE}stations-and-events/">all {m['n_stations']} stations and {m['n_events']} day events</a> or play free on <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Metro Madness's official itch.io page</a>.</p>
    </section>

    {render_faq_section(faqs)}
    <p><a href="#guide">Back to top</a></p>
  </main>'''

    title = f"Metro Madness Beginner Guide & {m['n_stranded']} Stranded Fixes (v{v})"
    desc = (
        f"Learn Metro Madness v{v}: first 30 minutes checklist, all {m['n_controls']} PC & mobile landscape controls, "
        f"patience meter tips, and cures for all {m['n_stranded']} stranded causes."
    )
    html_s = page_shell(
        title=title,
        description=desc,
        canonical_path=f"{BASE}beginners-guide/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/station-overview-800.webp",
        include_ads=True,
        include_tools_js=False,
    )
    return html_s, [(q, a) for q, a, _ in faqs]


def render_stations_events(data: dict, m: dict):
    v = data["version"]
    upd = data["updated"]

    station_cards = []
    for st in data["stations"]:
        station_cards.append(
            f'<article class="mm-card" id="station-{escape(st["slug"])}">'
            f'<span class="mm-pill mm-pill--green">{escape(st["status"])}</span>'
            f'<h3>{escape(st["name"])} — {escape(st["role"])}</h3>'
            f'<p><strong>Unlock:</strong> {escape(st["unlock"])}</p>'
            f'<p><strong>Layout:</strong> {escape(st["layout"])}</p>'
            f'<p><strong>Signature Cards:</strong> {escape(st["exclusive_cards"])}</p>'
            f'<p><strong>Strategy:</strong> {escape(st["tip"])}</p>'
            '</article>'
        )

    pass_rows = "".join(
        f'<tr id="pax-{escape(p["slug"])}"><td><strong>{escape(p["name"])}</strong></td><td>{escape(p["behavior"])}</td><td>{escape(p["counter"])}</td></tr>'
        for p in data["passengers"]
    )
    ev_rows = "".join(
        f'<tr id="event-{escape(e["slug"])}"><td><strong>{escape(e["name"])}</strong></td><td>{escape(e["trigger"])}</td><td>{escape(e["counter"])}</td></tr>'
        for e in data["events"]
    )

    faqs = [
        (
            f"How many playable stations are in Metro Madness v{v}?",
            (
                f"There are {m['n_stations']} playable stations in v{v}: Central (4-day tutorial), Riverside (growing multi-floor underground station), and Old Market (outdoor street with buses, snow, and rain). "
                "Harbour and Hill Park appear in client data as upcoming stations under construction, while the earlier Airport station was removed in v0.3."
            ),
            None,
        ),
        (
            "When do Station Extensions trigger on Riverside and Old Market?",
            (
                f"Permanent Station Extensions unlock on Days {m['ext_days_text']} (and every 5 days after Day 15). "
                "Extensions stay built permanently across future runs on that station, expanding platforms, adding tracks, or opening new ticket halls while raising your stranded limit."
            ),
            None,
        ),
        (
            "What is the difference between Kick-off, Full Time, and Cup Final Match Days?",
            (
                "Kick-off floods fans down the entry stairs toward trains, Full Time pours fans off arriving trains toward exits, and Cup Final fires both surges simultaneously. "
                "Stair Rails and Direction signs are the most reliable defense against Cup Final gridlock."
            ),
            ("Track Cup Final and Home Win in the Achievements Checklist", f"{BASE}achievements/?cat=events#mm-ach-tool"),
        ),
    ]

    main_html = f'''<main id="main-content" class="mm-main">
    <nav class="mm-breadcrumb" aria-label="Breadcrumb"><a href="{BASE}">Metro Madness</a> / <span>Stations, Passengers &amp; Events</span></nav>
    <div class="mm-page-head" id="guide">
      <h1>Metro Madness Stations ({m['n_stations']}), Passengers ({m['n_passengers']}) &amp; Events ({m['n_events']})</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>

    <div class="mm-answer">
      <p><strong>Station Progression &amp; Event Survival Route:</strong></p>
      <ol>
        <li><strong>Finish Central Day 4</strong> to open Riverside; Days 1–3 on Central cannot be failed.</li>
        <li><strong>Pick length &amp; stair extensions first</strong> on Riverside and Old Market (Days {escape(m['ext_days_text'])}) before stacking Extra Cart cards.</li>
        <li><strong>On Old Market, draft Bus Pass + Park &amp; Ride early</strong> so riders coming off the bus skip ticket queues and turn bus-to-metro transfers into +8 points each.</li>
        <li><strong>Place a Food kiosk along Old Market's sidewalk</strong> to draw passing street pedestrians inside for bonus score.</li>
        <li><strong>Check tomorrow's headline every evening</strong> so you can lay Dry Floor before Rainy Days or clear stairs before Cup Final Match Days.</li>
        <li><strong>Never break up Networking Event circles</strong> (undisturbed = +25; broken = &minus;15) and never waste Usher arrows on Elderly travellers.</li>
      </ol>
    </div>

    <nav class="mm-toc" aria-label="On this page">
      <a href="#stations">All {m['n_stations']} Playable Stations</a>
      <a href="#passengers">All {m['n_passengers']} Passenger Types</a>
      <a href="#events">All {m['n_events']} Day Events</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="stations">
      <h2>All {m['n_stations']} Playable Stations &amp; Permanent Extensions</h2>
      <p class="mm-prose">Metro Madness v{escape(v)} features <strong>{m['n_stations']} playable stations</strong> ({", ".join(s["name"] for s in data["stations"])}). Starting in v0.3, saves, station extensions, achievements, and leaderboards carry forward across updates. Upcoming stations listed in client data: {escape(", ".join(data["upcoming_stations"]))}.</p>
      <div class="mm-grid-3">{"".join(station_cards)}</div>
      {picture_figure("station-overview", "Top-down Metro Madness multi-floor station showing vertical track lanes, stairs, and floor selector controls", eager=True)}
    </section>

    <section id="passengers">
      <h2>All {m['n_passengers']} Passenger Types &amp; How to Handle Them</h2>
      <p class="mm-prose">Beyond standard commuters and bag travellers, drafting Crowd cards introduces 5 specialty passenger types (meeting all {m['n_passengers']} unlocks <strong>Everybody's Here</strong>, and holding all 5 New Passenger cards in one run unlocks <strong>Melting Pot</strong>).</p>
      <div class="mm-table-wrap">
        <table class="mm-table">
          <thead><tr><th>Passenger Type</th><th>Behavior &amp; Scoring</th><th>Best Counter / Synergy</th></tr></thead>
          <tbody>{pass_rows}</tbody>
        </table>
      </div>
      {picture_figure("platform-rush", "Metro Madness platform scene showing mixed passenger icons queuing near staircases and train doors")}
    </section>

    <section id="events">
      <h2>All {m['n_events']} Daily Events &amp; Weather Counters</h2>
      <p class="mm-prose">Every evening summary announces tomorrow's headline event (for example, <em>"Holiday rush tomorrow"</em>). Surviving all {m['n_events']} types unlocks <strong>Never a Dull Day</strong>.</p>
      <div class="mm-table-wrap">
        <table class="mm-table">
          <thead><tr><th>Event</th><th>What Changes</th><th>Winning Counter</th></tr></thead>
          <tbody>{ev_rows}</tbody>
        </table>
      </div>
      {picture_figure("match-day", "Metro Madness Match Day scene showing passengers in striped jerseys walking across staircases with speech bubbles")}
      <p>Looking for synergy decks for Old Market or Riverside? Explore <a href="{BASE}cards/#meta-builds">{m['n_builds']} editorial synergy builds in the Cards Database</a>, or open the official game on <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">itch.io</a>.</p>
    </section>

    {render_faq_section(faqs)}
    <p><a href="#guide">Back to top</a></p>
  </main>'''

    title = f"Metro Madness Stations ({m['n_stations']}), Passengers & Events (v{v})"
    desc = (
        f"Unlock Central, Riverside, and Old Market in Metro Madness v{v}: permanent extensions, "
        f"all {m['n_passengers']} passenger types, and all {m['n_events']} daily event counters."
    )
    html_s = page_shell(
        title=title,
        description=desc,
        canonical_path=f"{BASE}stations-and-events/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/match-day-800.webp",
        include_ads=True,
        include_tools_js=False,
    )
    return html_s, [(q, a) for q, a, _ in faqs]


def render_achievements(data: dict, m: dict):
    v = data["version"]
    upd = data["updated"]

    cat_icon = {
        "Stations": f"/assets/{GAME}/icons/double-decker.webp",
        "Score": f"/assets/{GAME}/icons/lucky-paint.webp",
        "Commuters": f"/assets/{GAME}/icons/business-commuters.webp",
        "Props & Combos": f"/assets/{GAME}/icons/vending-upgrade.webp",
        "Cards & Tools": f"/assets/{GAME}/icons/more-seats.webp",
        "Events": f"/assets/{GAME}/icons/strong-wave.webp",
    }
    cat_opts = '<option value="all">All categories</option>' + "".join(
        f'<option value="{escape(c.lower())}">{escape(c)}</option>' for c in m["ach_cats"]
    )
    chips = [f'<button type="button" class="mm-chip is-active" data-filter-chip="all" aria-pressed="true">All ({m["n_achievements"]})</button>']
    for cat in m["ach_cats"]:
        cnt = sum(1 for a in data["achievements"] if a["category"] == cat)
        chips.append(
            f'<button type="button" class="mm-chip" data-filter-chip="{escape(cat.lower())}" aria-pressed="false">{escape(cat)} ({cnt})</button>'
        )

    rows = []
    for a in data["achievements"]:
        ico = cat_icon.get(a["category"], f"/assets/{GAME}/icons/lucky-paint.webp")
        rows.append(
            f'<tr id="ach-{escape(a["id"])}" data-slug="{escape(a["id"])}" data-name="{escape(a["title"].lower())}" data-cat="{escape(a["category"].lower())}">'
            f'<td><input type="checkbox" class="mm-ach-check" aria-label="Mark {escape(a["title"])} complete"></td>'
            f'<td><div class="mm-cell-entity">{icon_img(ico)}<strong>{escape(a["title"])}</strong></div></td>'
            f'<td>{escape(a["category"])}</td>'
            f'<td>{escape(a["desc"])}</td>'
            f'<td>{escape(a["tip"])}</td>'
            '</tr>'
        )
    rows.append('<tr class="mm-empty-row" hidden><td colspan="5">No achievements match your current filter. Click Reset to view all achievements.</td></tr>')

    faqs = [
        (
            f"How many achievements are in Metro Madness v{v}?",
            (
                f"There are {m['n_achievements']} achievements in Metro Madness v{v}, covering station progression, single-day and lifetime score milestones, passenger counts, all {m['n_combos']} Secret Prop Combos, deck challenges, and weather/event survival."
            ),
            None,
        ),
        (
            "What is the easiest way to unlock Hands in Pockets?",
            (
                "Draft Cleaner (auto-mops puddles, empties bins, and wakes sleepers), Night Shift (auto-empties bins overnight), and Contactless Ticketing before Day 5. "
                "Then run Day 5 completely hands-off without triggering Usher, Wave-through, or hold-clicking anything."
            ),
            ("See the full Zero-Strand Safety build", f"{BASE}cards/#build-hands-off-safety"),
        ),
        (
            "Why did Ghost Train not unlock on the first train of the day?",
            (
                f"Patch v{v} fixed a bug so a track's very first train of the day no longer counts toward Ghost Train. "
                "To unlock it legitimately, let any later train depart with zero new boarders (for example on a quiet secondary platform)."
            ),
            None,
        ),
    ]

    main_html = f'''<main id="main-content" class="mm-main">
    <nav class="mm-breadcrumb" aria-label="Breadcrumb"><a href="{BASE}">Metro Madness</a> / <span>Achievements</span></nav>
    <div class="mm-page-head" id="guide">
      <h1>Metro Madness Achievements List ({m['n_achievements']}) &amp; Unlock Guide</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>

    <div class="mm-answer">
      <p><strong>Quick Answer:</strong> Track all <strong>{m['n_achievements']} Metro Madness v{escape(v)} achievements</strong> below by category or keyword. Hardest milestone unlocks: <strong>Master Planner</strong> (<a href="{BASE}secret-combos/">all {m['n_combos']} Secret Prop Combos</a>), <strong>Dream Machine</strong> (5 specific Metro cards in one run), <strong>Hands in Pockets</strong> (zero clicks on Day 5+ using Cleaner), and <strong>Perfect Plan</strong> (+70% layout bonus in one day).</p>
      <p id="mm-ach-progress" aria-live="polite" style="font-weight:800;color:var(--green)">Session checklist: 0 / {m['n_achievements']} checked</p>
    </div>

    <nav class="mm-toc" aria-label="On this page">
      <a href="#mm-ach-tool">All {m['n_achievements']} Achievements Table</a>
      <a href="#hardest-routes">Hardest Achievements Fast Routes</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="mm-ach-tool" class="mm-tool" aria-labelledby="ach-table-h2">
      <h2 id="ach-table-h2" style="margin-top:0">Search &amp; Track All {m['n_achievements']} Achievements</h2>
      <p class="mm-prose" style="margin-top:0">Checkmarks track your current page session in memory only (no account login or browser storage required).</p>
      <div class="mm-chip-row">{"".join(chips)}</div>
      <div class="mm-filter-bar">
        <div class="mm-field"><label for="mm-ach-search">Search achievement or requirement</label><input id="mm-ach-search" type="search" placeholder="e.g. Ghost Train, 3000, secret, bench"></div>
        <div class="mm-field"><label for="mm-ach-cat">Category</label><select id="mm-ach-cat">{cat_opts}</select></div>
        <div class="mm-field"><label for="mm-ach-sort">Sort achievements</label><select id="mm-ach-sort"><option value="default">Default order</option><option value="name">Title (A-Z)</option><option value="cat">Category (A-Z)</option></select></div>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:8px">
        <p class="mm-status-line" data-role="status" aria-live="polite" style="margin:0">Showing {m['n_achievements']} of {m['n_achievements']} achievements</p>
        <button type="button" class="mm-btn mm-btn--secondary" data-role="reset">Reset filters</button>
      </div>
      <div class="mm-table-wrap">
        <table class="mm-table">
          <thead><tr><th>Done</th><th>Achievement</th><th>Category</th><th>Unlock Requirement</th><th>Fastest Method</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
      </div>
    </section>

    <section id="hardest-routes">
      <h2>Fastest Routes for the Hardest Achievements</h2>
      <div class="mm-grid-2">
        <article class="mm-card">
          <h3>Master Planner &amp; Perfect Plan (+70%)</h3>
          <p>Build all <a href="{BASE}secret-combos/">{m['n_combos']} Secret Combos</a> across runs, then combine <strong>Showcase Paint</strong> (+50% prop strength) + <strong>Showroom</strong> (&times;1.5 layout count) + <strong>Interior Designer</strong> (+1 cell reach) to push single-day layout bonus past +70%.</p>
        </article>
        <article class="mm-card">
          <h3>Dream Machine &amp; Endless Train (6 Carts)</h3>
          <p>Play Riverside, pick platform length extensions on Days 3 and 5, and save all {data['reroll_cap']} rerolls for <strong>Longer Carriages</strong>, <strong>Extra Cart</strong>, <strong>More Seats</strong>, <strong>Double Doors</strong>, and <strong>Connect the Tubes</strong> (<a href="{BASE}cards/?build=dream-machine#mm-cards-tool">filter these cards</a>).</p>
        </article>
      </div>
      {picture_figure("match-day", "Metro Madness Match Day platform crowd with passengers in team jerseys crossing between tracks")}
      {picture_figure("stranded-screen", "Metro Madness stranded commuter breakdown panel listing a failure icon and summary note")}
      <p>Play the latest build and sync your achievement runs on <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Metro Madness's official itch.io page</a>.</p>
    </section>

    {render_faq_section(faqs)}
    <p><a href="#guide">Back to top</a></p>
  </main>'''

    title = f"Metro Madness Achievements ({m['n_achievements']}) & Unlock Tracker"
    desc = (
        f"Searchable checklist for all {m['n_achievements']} Metro Madness v{v} achievements, "
        f"including Master Planner ({m['n_combos']} secret combos), Dream Machine, and Hands in Pockets."
    )
    html_s = page_shell(
        title=title,
        description=desc,
        canonical_path=f"{BASE}achievements/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/match-day-800.webp",
        include_ads=True,
        include_tools_js=True,
    )
    return html_s, [(q, a) for q, a, _ in faqs]


def render_about(data: dict, m: dict, email: str) -> str:
    v = data["version"]
    upd = data["updated"]
    main_html = f'''<main id="main-content" class="mm-main">
    <div class="mm-page-head">
      <h1>About the Metro Madness Guide</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>
    <div class="mm-prose">
      <p>This Metro Madness section on <strong>Megabonk.org</strong> is an unofficial fan-made reference and database for Goober Studios' HTML5 subway platform roguelike. It is not affiliated with, endorsed by, or sponsored by Goober Studios or itch.io.</p>
      <h2>Data Scope and Version Coverage</h2>
      <p>This catalog tracks {m['n_combos']} hidden three-prop secret combos (+{data['secret_combo_discovery_bonus']} discovery bonus), {m['n_props']} prop circle entries, {m['n_cards']} core upgrade cards selected from the wider v{escape(v)} card pool, {m['n_stations']} playable stations, {m['n_passengers']} passenger types, {m['n_events']} daily events, and all {m['n_achievements']} achievements, alongside {m['n_builds']} editorial synergy builds. Entries are cross-checked against Goober Studios' official itch.io devlogs (v0.2–v{escape(v)}) and the public Patch v{escape(v)} WebGL client data checked on {escape(upd)}.</p>
      <h2>Editorial Updates and Corrections</h2>
      <p>Because Metro Madness is actively updated on itch.io, card values, station extensions, and upcoming platforms (such as Harbour and Hill Park) can change in future releases. If you spot an outdated rule or newly added card after a patch, send details via our <a href="{BASE}contact/">Metro Madness Contact page</a> or email <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>
    </div>
  </main>'''
    return page_shell(
        title="About Metro Madness Guide — Megabonk.org",
        description=f"Editorial scope, v{v} verification method, and unofficial fan guide disclosure for the Metro Madness section on Megabonk.org.",
        canonical_path=f"{BASE}about/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/cover-800.webp",
        include_ads=False,
        include_tools_js=False,
    )


def render_contact(data: dict, email: str) -> str:
    v = data["version"]
    upd = data["updated"]
    main_html = f'''<main id="main-content" class="mm-main">
    <div class="mm-page-head">
      <h1>Contact the Metro Madness Guide Team</h1>
      <p class="mm-meta-line">Megabonk.org · Updated {escape(upd)} · Patch {escape(data['version_label'])}</p>
    </div>
    <div class="mm-prose">
      <p>Have a correction for our Metro Madness v{escape(v)} secret combos, card stats, station unlocks, or achievement requirements? Reach our editors directly at <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>
      <h2>Helpful Details to Include</h2>
      <ul>
        <li>The exact page URL on Megabonk.org and section name.</li>
        <li>The Metro Madness patch version shown on itch.io (for example, v{escape(v)} or a newer build).</li>
        <li>The card name, prop pairing, or achievement requirement that changed.</li>
      </ul>
      <p>For game bug reports, leaderboard account issues, or gameplay suggestions, contact the developer directly on <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Goober Studios' official itch.io page</a>.</p>
    </div>
  </main>'''
    return page_shell(
        title="Contact Metro Madness Guide — Megabonk.org",
        description=f"Report corrections, patch updates, or broken links for the Metro Madness v{v} guide section on Megabonk.org.",
        canonical_path=f"{BASE}contact/",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/cover-800.webp",
        include_ads=False,
        include_tools_js=False,
    )


def render_404(data: dict, m: dict) -> str:
    main_html = f'''<main id="main-content" class="mm-main">
    <div class="mm-page-head">
      <h1>Station Not Found (404)</h1>
      <p class="mm-meta-line">Metro Madness · Megabonk.org</p>
    </div>
    <div class="mm-answer">
      <p>That Metro Madness route does not exist or moved to a new platform. Jump straight to a Patch v{escape(data['version'])} guide below:</p>
      <ul>
        <li><a href="{BASE}">Metro Madness Guide &amp; Wiki Home</a></li>
        <li><a href="{BASE}secret-combos/">All {m['n_combos']} Secret Combos &amp; {m['n_props']} Props Guide</a></li>
        <li><a href="{BASE}cards/">Cards Database ({m['n_cards']}) &amp; {m['n_builds']} Meta Builds</a></li>
        <li><a href="{BASE}beginners-guide/">Beginner Guide, Controls &amp; {m['n_stranded']} Stranded Fixes</a></li>
        <li><a href="{BASE}stations-and-events/">{m['n_stations']} Stations, {m['n_passengers']} Passengers &amp; {m['n_events']} Events</a></li>
        <li><a href="{BASE}achievements/">All {m['n_achievements']} Achievements Checklist</a></li>
      </ul>
    </div>
  </main>'''
    return page_shell(
        title="Page Not Found — Metro Madness Guide",
        description=f"The requested Metro Madness guide page could not be found. Browse Patch v{data['version']} secret combos, cards, stations, and achievements.",
        canonical_path=f"{BASE}404",
        body_classes=f"guide-layout {GAME}-theme {GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/cover-800.webp",
        include_ads=False,
        include_tools_js=False,
        noindex=True,
    )


def render_all(data: dict, email: str):
    m = derive_metrics(data)
    outputs = {}
    faqs = {}

    outputs[f"{GAME}/index.html"], faqs[f"{GAME}/index.html"] = render_hub(data, m)
    outputs[f"{GAME}/secret-combos/index.html"], faqs[f"{GAME}/secret-combos/index.html"] = render_secret_combos(data, m)
    outputs[f"{GAME}/cards/index.html"], faqs[f"{GAME}/cards/index.html"] = render_cards(data, m)
    outputs[f"{GAME}/beginners-guide/index.html"], faqs[f"{GAME}/beginners-guide/index.html"] = render_beginners(data, m)
    outputs[f"{GAME}/stations-and-events/index.html"], faqs[f"{GAME}/stations-and-events/index.html"] = render_stations_events(data, m)
    outputs[f"{GAME}/achievements/index.html"], faqs[f"{GAME}/achievements/index.html"] = render_achievements(data, m)
    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(data, email)
    outputs[f"{GAME}/404.html"] = render_404(data, m)
    return outputs, faqs, m


def sync_404_shell_html(hub_html: str, err_html: str) -> str:
    m_dnav = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', hub_html, re.S)
    m_mnav = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', hub_html, re.S)
    m_foot = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, re.S)
    if not (m_dnav and m_mnav and m_foot):
        raise RuntimeError("Hub HTML missing nav/footer blocks for 404 sync")
    dnav = re.sub(r'\s+aria-current="page"', "", m_dnav.group(0))
    mnav = re.sub(r'\s+aria-current="page"', "", m_mnav.group(0))
    err_html, n1 = re.subn(r'<nav class="desktop-nav"[^>]*>.*?</nav>', dnav, err_html, count=1, flags=re.S)
    err_html, n2 = re.subn(r'<nav class="mobile-links"[^>]*>.*?</nav>', mnav, err_html, count=1, flags=re.S)
    err_html, n3 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', m_foot.group(0), err_html, count=1, flags=re.S)
    if n1 != 1 or n2 != 1 or n3 != 1:
        raise RuntimeError(f"404 shell sync mismatch: nav={n1}, mnav={n2}, foot={n3}")
    return clean_html(err_html)


def sync_integrations():
    """Update config/integrations.json in-place preserving order, NitroPay Site 2373 inheritance, and strict '<' date guard."""
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/secret-combos/index.html",
        f"{GAME}/cards/index.html",
        f"{GAME}/beginners-guide/index.html",
        f"{GAME}/stations-and-events/index.html",
        f"{GAME}/achievements/index.html",
    ]
    tool_pages = [
        f"{GAME}/secret-combos/index.html",
        f"{GAME}/cards/index.html",
        f"{GAME}/achievements/index.html",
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
        "kind": "local-script",
        "enabled": True,
        "authorization": f"{BUILD_DATE} MM-EXEC local read-only Secret Combo Checker, props/cards filters, and in-memory achievement checklist for Metro Madness; zero network or storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} MM-EXEC: add Metro Madness GAME_HUB (6 ordinary NitroPay Site 2373 + 3 local tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Metro Madness tools and local filters</h2>'
        '<p>Updated 24 Dec 2026. The Metro Madness Secret Combo Checker, props and cards table filters, and achievement session checklist run locally in your browser in memory only. '
        'Optional URL parameters such as ?combo=, ?cat=, or ?build= pre-select local filters without storing personal data, writing browser storage, or connecting to itch.io or Goober Studios accounts. '
        'Ordinary Metro Madness guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to goober-studios.itch.io open itch.io under its own privacy policy.</p>'
    )
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Metro Madness block in privacy-policy.html")
    else:
        if "</body>" not in txt:
            raise RuntimeError("Missing </body> in privacy-policy.html")
        txt = txt.replace("</body>", block + "\n</body>", 1)
    write_preserving_eol(p, txt)


def sync_pages_list():
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    prefix = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith(prefix)), None)
    lines = [ln for ln in orig_lines if not ln.startswith(prefix)]
    new_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}secret-combos/",
        f"{SITE}{BASE}cards/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}stations-and-events/",
        f"{SITE}{BASE}achievements/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def sync_discovery(data: dict, m: dict):
    p = ROOT / "data/game-sections.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    w, h = image_dims(f"/assets/{GAME}/promo/cover-800.webp")
    entry = {
        "id": GAME,
        "name": "Metro Madness",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Metro Madness minimalist red, blue, and yellow subway line cover art",
        "summary": discovery_summary(data, m),
        "credit": "Official game artwork © Goober Studios.",
        "action": "Combos & cards",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["itch_url"],
        "host": "Goober Studios · Metro Madness",
        "original_image": f"/assets/{GAME}/promo/cover-800.webp",
    }
    first_idx = next((i for i, x in enumerate(arr) if x.get("id") == GAME), None)
    arr = [x for x in arr if x.get("id") != GAME]
    if first_idx is None:
        arr.append(entry)
    else:
        arr.insert(first_idx, entry)
    write_preserving_eol(p, json.dumps(arr, indent=2, ensure_ascii=False) + "\n")


def sync_game_seo(faqs_by_rel: dict, html_by_rel=None, apply_edit: bool = True):
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/secret-combos/index.html",
            f"{GAME}/cards/index.html",
            f"{GAME}/beginners-guide/index.html",
            f"{GAME}/stations-and-events/index.html",
            f"{GAME}/achievements/index.html",
            f"{GAME}/about/index.html",
            f"{GAME}/contact/index.html",
            f"{GAME}/404.html",
        ]
        for rel in all_rel:
            html_s = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(game_seo.candidates(html_s))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_metro_madness.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "No equivalent translated page.",
            }
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith(f"{GAME}/")]:
            fp = ROOT / rel
            raw = fp.read_text(encoding="utf-8")
            updated_html = game_seo.edit(fp, raw)
            if updated_html != raw:
                write_html(fp, updated_html, encoding="utf-8")


def build():
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m = render_all(data, email)

    manifest_path = ROOT / f"data/{GAME}-pages.json"
    write_preserving_eol(manifest_path, json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n")

    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)
    sync_integrations()
    sync_privacy_policy()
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
    idx_path = ROOT / "index.html"
    write_html(idx_path, idx_path.read_text(encoding="utf-8"), encoding="utf-8")

    chk = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--check"],
        check=False,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"register_page.py --check failed with exit code {chk.returncode}")

    print(f"Built {GAME}: {len(outputs)} pages synced and verified.")


def self_test():
    """Explicit exception-raising mutation & integrity tests (00 §0.2 #5/#7/#9)."""
    data = load_data()
    email = load_contact_email()
    outputs, _faqs, m0 = render_all(data, email)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    def get_meta(html_s):
        mo = re.search(r'<meta name="description" content="([^"]+)"', html_s)
        must(mo is not None, "missing meta description")
        return mo.group(1)

    def get_block(html_s, pat, name):
        mo = re.search(pat, html_s, re.S)
        must(mo is not None, f"missing block {name}")
        return mo.group(0)

    # 1. Baseline JSON-LD & in-page #fragment integrity
    for rel, html_s in outputs.items():
        for jm in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html_s, re.S):
            parsed = json.loads(jm.group(1))
            must("@context" in parsed, f"invalid JSON-LD in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")
        must("<figcaption" not in html_s, f"unreviewed figcaption leaked in {rel}")

    # 2. In-memory minus-1 array mutations
    mut = copy.deepcopy(data)
    mut["secret_combos"] = mut["secret_combos"][:-1]
    mut["props"] = mut["props"][:-1]
    mut["cards"] = mut["cards"][:-1]
    mut["builds"] = mut["builds"][:-1]
    mut["stations"] = mut["stations"][:-1]
    mut["achievements"] = mut["achievements"][:-1]
    mut_out, _, m1 = render_all(mut, email)

    must(m1["n_combos"] == m0["n_combos"] - 1, "combo count mutation setup")
    must(f"{m1['n_combos']} secret prop combos" in get_meta(mut_out[f"{GAME}/index.html"]).lower(), "hub meta hardcoded combo count")
    must(f"Showing {m1['n_props']} of {m1['n_props']} props" in get_block(mut_out[f"{GAME}/secret-combos/index.html"], r'data-role="status"[^>]*>.*?</p>', "props status"), "props status hardcoded")
    must(f"Showing {m1['n_cards']} of {m1['n_cards']} cards" in get_block(mut_out[f"{GAME}/cards/index.html"], r'data-role="status"[^>]*>.*?</p>', "cards status"), "cards status hardcoded")
    must(f"Showing {m1['n_achievements']} of {m1['n_achievements']} achievements" in get_block(mut_out[f"{GAME}/achievements/index.html"], r'data-role="status"[^>]*>.*?</p>', "ach status"), "ach status hardcoded")
    must(f"All {m1['n_combos']} Secret Combos" in mut_out[f"{GAME}/404.html"], "404 hardcoded combo count")
    must(f"{m1['n_combos']} secret prop combos" in discovery_summary(mut, m1), "discovery summary hardcoded")

    # 3. Post-register_page footer/crumbs + related-tasks slot + 404 shell sync under mutation
    import register_page
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], mut_manifest, "")
    reg_sc = register_page.apply_page(mut_out[f"{GAME}/secret-combos/index.html"], mut_manifest, "secret-combos")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must(f"Cards Database ({m1['n_cards']}) &amp; {m1['n_builds']} Builds" in reg_sc, "post-register footer cards count failed")
    must(f"Achievements Tracker ({m1['n_achievements']})" in reg_404, "404 inherited footer achievements count failed")
    must('aria-current="page"' not in reg_404, "404 leaked aria-current=page")
    must(reg_sc.count('class="related-tasks"') == 1, "expected exactly 1 related-tasks section after register_page")
    faq_end = reg_sc.find("</section>", reg_sc.find('id="faq"'))
    rel_pos = reg_sc.find('class="related-tasks"')
    must(faq_end != -1 and rel_pos > faq_end, "related-tasks was injected inside #faq")

    # 4. Scalar field mutation checks (static HTML + #mm-combo-rules JSON + live tools.js execution)
    mut_f = copy.deepcopy(data)
    mut_f["secret_combo_discovery_bonus"] = 450
    mut_f["secret_combo_repeat_multiplier"] = 3
    mut_f["circle_cross_bonus_pct"] = 65
    mut_f["version"] = "0.5"
    mut_f["version_label"] = "v0.5 Test"
    mf_out, _, _ = render_all(mut_f, email)
    sc_mut = mf_out[f"{GAME}/secret-combos/index.html"]
    must("+450" in sc_mut and "+300" not in sc_mut, "hardcoded +300 leaked on secret-combos")
    must("+65%" in sc_mut and "+50%" not in sc_mut, "mutated circle_cross_bonus_pct missing or +50% leaked")
    must("v0.5" in mf_out[f"{GAME}/index.html"], "mutated version missing on hub")
    rm = re.search(r'<script type="application/json" id="mm-combo-rules">(.*?)</script>', sc_mut, re.S)
    must(rm is not None, "missing #mm-combo-rules JSON script")
    rules_mut = json.loads(rm.group(1))
    must(
        rules_mut["discovery_bonus"] == 450
        and rules_mut["repeat_multiplier"] == 3
        and rules_mut["cross_bonus_pct"] == 65,
        "mutated rules JSON did not update",
    )

    # Execute actual assets/metro-madness/tools.js against mutated rules JSON when node is available
    node_bin = shutil.which("node")
    if node_bin:
        probe = r'''
const fs = require("fs");
const rulesJson = process.env.MM_RULES_JSON;
const jsCode = fs.readFileSync(process.env.MM_TOOLS_JS, "utf8");
function makeSelect(opts) {
  const listeners = {};
  return {
    options: opts.map(([v, t]) => ({ value: v, textContent: t })),
    selectedIndex: 0,
    get value() { return this.options[this.selectedIndex].value; },
    set value(v) { const i = this.options.findIndex(o => o.value === v); if (i >= 0) this.selectedIndex = i; },
    addEventListener(ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatch(ev) { (listeners[ev] || []).forEach(fn => fn()); }
  };
}
const opts = [["small-bench","Small bench"],["bin","Bin"],["plant","Plant"],["map-stand","Map stand"],["station-clock","Station clock"],["vending-machine","Vending machine"],["food-kiosk","Food kiosk"]];
const s1 = makeSelect(opts), s2 = makeSelect(opts), s3 = makeSelect(opts);
const out = { attrs: {}, children: [], textContent: "", setAttribute(k,v){ this.attrs[k]=v; }, appendChild(c){ this.children.push(c); } };
const rulesEl = { textContent: rulesJson };
const box = {
  querySelector(sel) {
    if (sel === "#mm-prop-1") return s1;
    if (sel === "#mm-prop-2") return s2;
    if (sel === "#mm-prop-3") return s3;
    if (sel === "#mm-combo-output") return out;
    if (sel === "#mm-combo-rules") return rulesEl;
    return null;
  },
  querySelectorAll() { return []; }
};
const domListeners = {};
global.window = { location: { search: "" } };
global.document = {
  querySelector(sel) { return sel === "#mm-combo-checker" ? box : (sel === "#mm-combo-rules" ? rulesEl : null); },
  querySelectorAll() { return []; },
  createElement(tag) { return { tag, style: {}, textContent: "" }; },
  addEventListener(ev, fn) { (domListeners[ev] = domListeners[ev] || []).push(fn); }
};
eval(jsCode);
(domListeners["DOMContentLoaded"] || []).forEach(fn => fn());
const restText = out.children.map(c => c.textContent).join(" | ");
s1.value = "vending-machine"; s2.value = "small-bench"; s3.value = "bin";
s1.dispatch("change");
const snackText = out.children.map(c => c.textContent).join(" | ");
s1.value = "food-kiosk"; s2.value = "bin"; s3.value = "plant";
s1.dispatch("change");
const smellyText = out.children.map(c => c.textContent).join(" | ");
s1.value = "small-bench"; s2.value = "map-stand"; s3.value = "station-clock";
s1.dispatch("change");
const crossText = out.children.map(c => c.textContent).join(" | ");
console.log(JSON.stringify({ restText, snackText, smellyText, crossText }));
'''
        env = os.environ.copy()
        env["MM_RULES_JSON"] = rm.group(1)
        env["MM_TOOLS_JS"] = str(ROOT / f"assets/{GAME}/tools.js")
        proc = subprocess.run([node_bin, "-e", probe], env=env, capture_output=True, text=True, check=False)
        must(proc.returncode == 0, f"node tools.js probe failed: {proc.stderr}")
        res = json.loads(proc.stdout.strip())
        must("+450" in res["restText"] and "+300" not in res["restText"], f"tools.js rest bonus hardcoded: {res['restText']}")
        must("×3" in res["restText"] and "double" not in res["restText"].lower() and "×2" not in res["restText"], f"tools.js rest mult mismatch: {res['restText']}")
        must("×3" in res["snackText"] and "twice" not in res["snackText"].lower() and "×2" not in res["snackText"], f"tools.js snack mult mismatch: {res['snackText']}")
        must("+65%" in res["smellyText"] and "+50%" not in res["smellyText"], f"tools.js smelly cross hardcoded: {res['smellyText']}")
        must("+65%" in res["crossText"] and "+50%" not in res["crossText"], f"tools.js cross output hardcoded: {res['crossText']}")

    print("SELF-TEST PASS: dynamic counts (minus-1 + scalar mutations + tools.js live rules + post-register footer/related/404), JSON-LD, figcaption-free, and fragment integrity verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
