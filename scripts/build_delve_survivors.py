"""Build the Delve Survivors: A Dungeon Roguelike GAME_HUB, 3 guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/delve-survivors-a-dungeon-roguelike-data.json
- Page manifest: data/delve-survivors-a-dungeon-roguelike-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
SLUG = "delve-survivors-a-dungeon-roguelike"
BASE = f"/{SLUG}/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


def asset_hash(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path):
    """Read real pixel dimensions from local WebP/PNG file using Python stdlib only."""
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
    raise ValueError(f"Unsupported image header for {rel_path}")


def clean_html(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def load_data():
    return json.loads((ROOT / f"data/{SLUG}-data.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def icon_img(src, cls="row-icon"):
    w, h = image_dims(src)
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{w}" height="{h}" alt="" loading="lazy">'


def fig(src, alt, eager=False, cls="shot"):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    return f'<figure class="{cls}"><img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash(f"assets/{SLUG}/theme.css")
    hub_v = asset_hash(f"assets/{SLUG}/hub.css") if home else ""
    tools_v = asset_hash(f"assets/{SLUG}/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "delve-theme guide-layout " + ("delve-hub" if home else "delve-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/{SLUG}/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/{SLUG}/tools.js?v={tools_v}"></script>' if tools else ""

    og_url = f"{SITE}{BASE}" if error else f"{SITE}{route}"
    canon_tag = f'<link rel="canonical" href="{og_url}">'

    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'{canon_tag}'
        f'{robots}'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{og_url}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/assets/{SLUG}/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/{SLUG}/favicon.svg">'
        f'<link rel="icon" type="image/png" sizes="64x64" href="/assets/{SLUG}/favicon-64.png">'
        f'<link rel="apple-touch-icon" href="/assets/{SLUG}/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/{SLUG}/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/{SLUG}/logo.svg" width="38" height="38" alt="">'
        f'<span><span class="brand-title">Delve Survivors</span><small>Dungeon Roguelike Guides &amp; Patch {escape(load_data()["patch"])}</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Delve Survivors guides"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Delve Survivors guides"></nav></details>'
        f'</div></header>'
        f'{main_html}'
        f'<footer class="site-footer"></footer></body></html>'
    )
    return clean_html(html)


def build_home(data):
    hero_w, hero_h = image_dims(f"/assets/{SLUG}/promo/hero-delve-800.webp")
    n_classes = len(data["classes"])
    n_modes = len(data["game_modes"])
    n_uniques = len(data["unique_items"])
    n_patches = len(data["patch_entries"])
    n_langs = data["languages_count"]

    task_cards = [
        (f"{BASE}platforms-and-demo/", f"/assets/{SLUG}/icons/item-potion.webp", "Switch, Switch 2 & Steam Editions", "Release dates, four-currency Steam pricing, Switch 2 Game-Key Card rules, and Japan store bonuses."),
        (f"{BASE}platforms-and-demo/#demo-and-cloud", f"/assets/{SLUG}/icons/skill-corpse.webp", "Demo, PS5 & Steam Deck Status", "Why the Steam demo is currently offline, no PS5/Xbox announcement, Steam Deck readiness, and Cloud saves."),
        (f"{BASE}classes-and-modes/", f"/assets/{SLUG}/icons/warrior.webp", "Warrior, Archer & Mage Guide", "Official STR/DEF/DEX/MGC stats, starting weapons, passives, and best first-clear pick."),
        (f"{BASE}classes-and-modes/#game-modes", f"/assets/{SLUG}/icons/archer.webp", "Casual vs Casual Rogue vs HardCore", "Exact death penalties, Shared Stash rules, and how drop-rate bonuses scale across the three modes."),
        (f"{BASE}dungeons-loot-and-patches/", f"/assets/{SLUG}/icons/item-club.webp", "9 Dungeons & 100-Floor Abyss", "Confirmed campaign stages, torch turn limits, Grim Reaper rules, and Abyss patch updates."),
        (f"{BASE}dungeons-loot-and-patches/?cat=Unique+Items#patch-ledger", f"/assets/{SLUG}/icons/item-armor.webp", "Unique Items & Patch v1.0.5", f"{n_uniques} fixed Unique items and {n_patches} selected balance changes from v1.0.1 through v1.0.5."),
    ]
    task_grid_html = "".join(
        f'<a class="rpg-cmd" href="{escape(href, quote=True)}">'
        f'<span class="rpg-cursor" aria-hidden="true">&#9654;</span>'
        f'<img src="{escape(ic, quote=True)}" width="42" height="42" alt="" loading="eager">'
        f'<div class="rpg-cmd-text"><strong>{escape(lbl)}</strong><p>{escape(txt)}</p></div></a>'
        for href, ic, lbl, txt in task_cards
    )

    def _party_stat(c):
        stats = [("STR", c["str"]), ("DEF", c["def"]), ("DEX", c["dex"]), ("MGC", c["mgc"])]
        nz = [f"{k} {v}" for k, v in stats if v > 0]
        if len(nz) >= 2:
            return " · ".join(nz[:2])
        if nz:
            weapon = c["starting_gear"].split("+")[0].strip().split()[0]
            return f"{nz[0]} · {weapon}"
        return "Balanced"

    party_chips_html = "".join(
        f'<a class="party-chip" href="{BASE}classes-and-modes/#class-{escape(c["id"])}">'
        f'<img src="{escape(c["icon"], quote=True)}" width="34" height="34" alt="" loading="eager">'
        f'<span><strong>{escape(c["name"])}</strong><small>{escape(_party_stat(c))}</small></span></a>'
        for c in data["classes"]
    )

    bg_w, bg_h = image_dims(f"/assets/{SLUG}/frames/tower-ruins-combat-800.webp")
    sf_w, sf_h = image_dims(f"/assets/{SLUG}/frames/gameplay-slime-forest-800.webp")
    ks_w, ks_h = image_dims(f"/assets/{SLUG}/frames/boss-king-spider-800.webp")

    class_rows = "".join(
        f'<tr>'
        f'<td><div class="entity-cell">{icon_img(c["icon"])}<a href="{BASE}classes-and-modes/#class-{escape(c["id"])}">{escape(c["name"])}</a></div></td>'
        f'<td>{escape(c["starting_gear"])}</td>'
        f'<td>STR {c["str"]} / DEF {c["def"]} / DEX {c["dex"]} / MGC {c["mgc"]}</td>'
        f'<td>{escape(c["passive"])}</td>'
        f'<td>{escape(c["difficulty"])}</td>'
        f'</tr>'
        for c in data["classes"]
    )

    updates_html = "".join(
        f'<li><span class="update-date">{escape(u["date"])} · {escape(u["patch"])}</span>'
        f'<strong><a href="{escape(u["href"], quote=True)}">{escape(u["title"])}</a></strong>'
        f'<span>{escape(u["summary"])}</span></li>'
        for u in data["updates"]
    )

    faqs = [
        (
            "When does Delve Survivors release on Nintendo Switch and Switch 2?",
            "Delve Survivors: A Dungeon Roguelike launched on Steam (Windows and macOS) on November 12, 2026, and is scheduled for Nintendo Switch and Nintendo Switch 2 on January 21, 2027 (planned for Japan, supporting 11 languages including English)."
        ),
        (
            "Does the Nintendo Switch 2 physical edition require an internet download?",
            "Yes. The Japanese Nintendo Switch 2 physical package (JPY 4,950, CERO A) uses a Game-Key Card format. An internet connection and a full game download are required on first-time play."
        ),
        (
            "Is the Delve Survivors free Steam demo still available?",
            "No standalone demo download is active on the Steam store page as of December 21, 2026. The expanded demo ran during Steam Next Fest (October 19 to 26, 2026) and returned briefly for Bullet Heaven 4.0 Fest on December 3, 2026."
        ),
        (
            "Is Delve Survivors coming to PS5, Xbox, or mobile?",
            "No PlayStation 5, Xbox Series X|S, iOS, or Android versions have been announced by iDiOSLAB or NGJ Corporation as of December 21, 2026."
        ),
        (
            "Are item drops locked behind HardCore mode?",
            "No. Items drop normally in Casual mode. Casual Rogue and HardCore provide higher item drop-rate bonuses to reward the added death penalty rather than gating drops behind permadeath."
        ),
        (
            "Does Delve Survivors support Steam Deck and Steam Cloud saves?",
            "iDiOSLAB confirmed the game was tested on Steam Deck throughout development with full controller support, while the Steam store badge still displays Unknown awaiting Valve review. Steam Cloud saves are not live yet while the developers build overwrite-safe syncing."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<section class="delve-stage">'
        f'<img class="delve-stage-bg" src="/assets/{SLUG}/frames/tower-ruins-combat-800.webp" width="{bg_w}" height="{bg_h}" loading="eager" alt="">'
        f'<div class="delve-wrap delve-stage-in">'
        f'<div class="stage-copy">'
        f'<p class="hub-eyebrow"><span class="pill">Unofficial Fan Guide</span><span>Patch {escape(data["patch"])} · Updated {escape(data["updated_display"])}</span></p>'
        f'<h1>Delve Survivors: A Dungeon Roguelike Guide &amp; Wiki</h1>'
        f'<ul class="hub-status" aria-label="Game status"><li>PC &amp; Mac Live ($10.39 Sale)</li><li>Switch / Switch 2: Jan 21, 2027</li><li>{n_classes} Classes · 9 Dungeons + 100F Abyss</li></ul>'
        f'<p class="hub-lead">Grid-based turn roguelike meets survivors skill builds. Check verified Switch 2 Game-Key Card rules, official Warrior/Archer/Mage base stats, mode drop-rate scaling, and 100-floor Abyss patches.</p>'
        f'<div class="hub-cta-row">'
        f'<a class="btn-primary" href="{BASE}platforms-and-demo/">Switch 2 &amp; Platforms</a>'
        f'<a class="btn-secondary" href="{BASE}classes-and-modes/">Classes &amp; Modes</a>'
        f'</div></div>'
        f'<div class="stage-showcase">'
        f'<div class="stage-art-frame">'
        f'<img src="/assets/{SLUG}/promo/hero-delve-800.webp" srcset="/assets/{SLUG}/promo/hero-delve-800.webp 800w, /assets/{SLUG}/promo/hero-delve-1280.webp 1280w" sizes="(max-width:960px) 100vw, 460px" width="{hero_w}" height="{hero_h}" loading="eager" alt="Pixel-art dungeon gate key visual for Delve Survivors showing a torch-bearing explorer facing a shadowy boss beside a treasure chest">'
        f'</div>'
        f'<div class="party-strip" aria-label="Jump directly to playable class">{party_chips_html}</div>'
        f'</div></div>'
        f'<div class="delve-battlement" aria-hidden="true"></div>'
        f'</section>'
        f'<div class="delve-wrap">'
        f'<section class="codex-split-section" data-hub-entries aria-label="Core Delve Survivors guides">'
        f'<div class="codex-split">'
        f'<div class="rpg-menu-box">'
        f'<div class="rpg-menu-head"><h2>Guild Command Menu</h2><span class="rpg-menu-sub">6 Patch {escape(data["patch"])} Guides</span></div>'
        f'<div class="rpg-menu-list">{task_grid_html}</div>'
        f'</div>'
        f'<aside class="codex-side" aria-label="Dungeon mode rules and live screenshots">'
        f'<div class="codex-card">'
        f'<h3>3 Game Modes at a Glance</h3>'
        f'<div class="mode-rows">'
        f'<div class="mode-row"><strong>Casual</strong><span>Keep gear &amp; gold · normal item drops</span></div>'
        f'<div class="mode-row"><strong>Casual Rogue</strong><span>Reset dungeon run · keep gear + bonus drops</span></div>'
        f'<div class="mode-row"><strong>HardCore</strong><span>Permadeath · highest drop-rate bonus</span></div>'
        f'</div></div>'
        f'<div class="codex-frames">'
        f'<div class="codex-frames-head"><span>16-Bit Dungeon Field Captures</span><a href="{BASE}dungeons-loot-and-patches/">All 9 Stages &rarr;</a></div>'
        f'<div class="codex-frames-grid">'
        f'<div class="codex-frame-item"><img src="/assets/{SLUG}/frames/gameplay-slime-forest-800.webp" width="{sf_w}" height="{sf_h}" loading="eager" alt="Turn-based Slime Forest combat grid with auto-cast skills in Delve Survivors"><span class="codex-frame-cap">Slime Forest Swarm</span></div>'
        f'<div class="codex-frame-item"><img src="/assets/{SLUG}/frames/boss-king-spider-800.webp" width="{ks_w}" height="{ks_h}" loading="eager" alt="King Spider dungeon boss encounter in Delve Survivors"><span class="codex-frame-cap">King Spider Boss</span></div>'
        f'</div></div>'
        f'</aside>'
        f'</div></section>'
        f'<section id="class-snapshot" class="section-block">'
        f'<h2>Live Class Stats &amp; Release Snapshot (Patch {escape(data["patch"])})</h2>'
        f'<nav class="quick-jump" aria-label="Quick section jump">'
        f'<a href="#class-snapshot">Class Stats</a>'
        f'<a href="#latest-updates">Patch Updates</a>'
        f'<a href="#guides">All Guides</a>'
        f'<a href="#overview">Game Overview</a>'
        f'<a href="#faq">FAQ</a>'
        f'<a href="{BASE}dungeons-loot-and-patches/?cat=The+Abyss#patch-ledger">Abyss Changes</a>'
        f'</nav>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Class</th><th>Starting Gear</th><th>Base Stats</th><th>Class Trait</th><th>Start Curve</th></tr></thead>'
        f'<tbody>{class_rows}</tbody></table></div>'
        f'<p>Compare platform pricing and Japan Switch 2 Game-Key Card bonuses on the <a href="{BASE}platforms-and-demo/">Platforms &amp; Demo page</a>, or explore {n_patches} selected balance changes (including the Dec 22 Online Ranking update) in the <a href="{BASE}dungeons-loot-and-patches/#patch-ledger">Patch Ledger</a>.</p>'
        f'</section>'
        f'<section id="latest-updates" class="section-block">'
        f'<h2>Latest Updates &amp; Release Milestones</h2>'
        f'<ul class="update-list">{updates_html}</ul>'
        f'</section>'
        f'<section id="guides" class="section-block">'
        f'<h2>Complete Guide Directory</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3><a href="{BASE}platforms-and-demo/">Platforms, Switch 2, Demo &amp; Steam Deck</a></h3><p>Four-currency Steam pricing, Jan 21, 2027 Switch and Switch 2 editions, Game-Key Card download requirements, Japan store bonuses, PS5 status, and interactive Edition Picker.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}classes-and-modes/">Classes, Modes &amp; Beginner Guide</a></h3><p>Warrior, Archer, and Mage stat comparison, {n_modes} death-penalty modes, torch turn limits, Grim Reaper triggers, town upgrades, and interactive Class &amp; Mode Matcher.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}dungeons-loot-and-patches/">Dungeons, The Abyss, Uniques &amp; Patches</a></h3><p>7 named campaign stages plus the 100-floor Abyss, {n_uniques} hotfixed Unique items (Dawnbringer, Aegis Helm, Sanctifier, Stormbrand), and a searchable {n_patches}-entry patch ledger.</p></div>'
        f'</div></section>'
        f'<section id="overview" class="section-block prose-box">'
        f'<h2>What Is Delve Survivors: A Dungeon Roguelike?</h2>'
        f'<p>Developed by two-person Japan-based studio iDiOSLAB and published with NGJ Corporation and WhisperGames, Delve Survivors fuses traditional grid-based, turn-based roguelike movement with automatic survivors-like skill synergies. Time and enemy projectiles advance only when you step or act, letting you pause to read spacing or sprint through swarms at your own pace.</p>'
        f'<p>Between runs you return to the Town Hub to upgrade weapons and armor, reroll Legendary enchantments, and share gear across characters inside the same game mode. The game supports {n_langs} interface languages, is strictly single-player (with opt-in Online Rankings for new characters added Dec 22, 2026 at {ext(data["official_links"]["ranking"], "ranking.delvesurvivors.com")}), and publishes official updates on the {ext(data["official_links"]["steam"], "Delve Survivors Steam page")} and the {ext(data["official_links"]["website"], "NGJ official website")}.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'</div></main>'
    )
    title = "Delve Survivors: A Dungeon Roguelike Guide & Wiki"
    desc = f"Patch {data['patch']} Delve Survivors guide: Steam & Jan 21, 2027 Switch 2 editions, Warrior/Archer/Mage stats, mode rules, 100-floor Abyss, and Unique item fixes."
    return shell(BASE, title, desc, main_html, f"/assets/{SLUG}/promo/hero-delve-1280.webp", fmt="hub", home=True), [q for q, _ in faqs]


def build_platforms_page(data):
    plat_rows = "".join(
        f'<tr>'
        f'<td><strong>{escape(p["platform"])}</strong></td>'
        f'<td><span class="tag-chip">{escape(p["status"])}</span></td>'
        f'<td>{escape(p["release_date"])}</td>'
        f'<td>{escape(p["price_primary"])}</td>'
        f'<td>{escape(p["format"])}</td>'
        f'<td>{escape(p["notes"])}</td>'
        f'</tr>'
        for p in data["platforms"]
    )
    bonus_rows = "".join(
        f'<tr><td><strong>{escape(b["bonus"])}</strong></td><td>{escape(b["retailers"])}</td><td>{escape(b["notes"])}</td></tr>'
        for b in data["retailer_bonuses"]
    )
    demo_rows = "".join(
        f'<tr><td>{escape(d["window"])}</td><td><strong>{escape(d["event"])}</strong></td><td>{escape(d["scope"])}</td><td>{escape(d["status"])}</td></tr>'
        for d in data["demo_history"]
    )
    faqs = [
        (
            "Why does the Switch 2 physical box cost more than Steam?",
            "The Japanese Nintendo Switch 2 physical package (JPY 4,950 tax included) is a boxed Game-Key Card release. Early purchases are planned to include a numbered Original Soundtrack BOOK, NGJ is preparing a serial-code merchandise giveaway, and participating Japanese retailers offer limited store-specific bonuses while supplies last, whereas the Steam base game is digital-only at $12.99 USD (JPY 1,800)."
        ),
        (
            "Can I play the Nintendo Switch 2 physical Game-Key Card completely offline on day one?",
            "No. NGJ explicitly notes that the Switch 2 physical edition is a Game-Key Card, meaning an internet connection and a full game download are required before first-time play."
        ),
        (
            "Will my Steam save transfer automatically between desktop PC and Steam Deck?",
            "Not automatically yet. As of December 21, 2026, Steam Cloud saves are not active because iDiOSLAB paused rollout to prevent overwriting existing local saves."
        ),
        (
            "Is there any official PS5, Xbox, or Android version of Delve Survivors?",
            "No. Only Windows/macOS (Steam) and Nintendo Switch / Nintendo Switch 2 (planned January 21, 2027) are officially announced. Mobile store apps with similar words in their titles are unrelated games."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Delve Survivors Platforms, Switch 2, Demo &amp; Steam Deck</h1>'
        f'<p class="meta-line"><span class="badge">PC Live · Switch / Switch 2 Jan 21, 2027</span><span>Megabonk.org · Updated {escape(data["updated_display"])} · Patch {escape(data["patch"])}</span></p>'
        f'<p class="lead">Play Delve Survivors immediately on Steam (Windows &amp; macOS, $10.39 USD at 20% off through January 4, 2027), or wait for the Nintendo Switch and Switch 2 release on January 21, 2027. No PS5, Xbox, or mobile ports are announced.</p>'
        f'</div>'
        f'<div id="platform-matrix" class="table-wrap"><table class="data-table"><thead><tr><th>Platform</th><th>Status</th><th>Release Date</th><th>Price</th><th>Format</th><th>Key Details</th></tr></thead>'
        f'<tbody>{plat_rows}</tbody></table></div>'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#edition-picker">Edition Picker</a>'
        f'<a href="#switch-2-physical">Switch 2 Physical &amp; Bonuses</a>'
        f'<a href="#demo-and-cloud">Demo, Deck &amp; Cloud Saves</a>'
        f'<a href="#system-requirements">PC &amp; Mac Specs</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="edition-picker" class="section-block">'
        f'<h2>Interactive Edition &amp; Platform Picker</h2>'
        f'<div class="tool-panel">'
        f'<p>Select your target hardware and buying priorities to see the exact edition, price tier, and caveats that fit your setup.</p>'
        f'<form id="edition-picker-form" class="tool-controls">'
        f'<div class="tool-field"><label for="pick-platform">Primary Hardware</label><select id="pick-platform">'
        f'<option value="pc">Windows PC or macOS (Steam)</option>'
        f'<option value="deck">Steam Deck</option>'
        f'<option value="switch2">Nintendo Switch 2</option>'
        f'<option value="switch1">Nintendo Switch (Original)</option>'
        f'<option value="ps5-xbox">PS5 / Xbox / Mobile</option>'
        f'</select></div>'
        f'<div class="tool-field"><label for="pick-priority">Buying Priority</label><select id="pick-priority">'
        f'<option value="lowest-price">Lowest Price / Play Now</option>'
        f'<option value="physical-ost">Soundtrack / Collector Bonus</option>'
        f'</select></div>'
        f'<div class="tool-field"><label for="pick-cloud">Need Multi-Device Cloud Saves?</label><select id="pick-cloud">'
        f'<option value="no">No, single device is fine</option>'
        f'<option value="yes">Yes, switching between PC and handheld</option>'
        f'</select></div>'
        f'</form>'
        f'<div id="edition-picker-output" class="tool-result" aria-live="polite"><p><strong>Recommended pick: Steam PC / macOS Digital ($10.39 at -20% through Jan 4, 2027)</strong></p><p>Play Patch v1.0.5 immediately on Windows 10/11 or macOS 11+ with full controller, keyboard, mouse, and touch support.</p></div>'
        f'</div></section>'
        f'<section id="steam-pricing" class="section-block prose-box">'
        f'<h2>Steam Pricing, Bundles &amp; Purchase Link</h2>'
        f'<p>The PC and macOS version is sold on the {ext(data["official_links"]["steam"], "Delve Survivors Steam store page")}. Standard base pricing is $12.99 USD, 12,49€ EUR, £10.59 GBP, or ¥1,800 JPY, with a 20% winter promotion ($10.39 USD / 9,99€ / £8.47 / ¥1,440) running through January 4, 2027. The standalone Soundtrack is $4.99 USD (¥800 JPY), and the Game + Soundtrack bundle discounts both items to $13.84 USD during the sale.</p>'
        f'{fig(f"/assets/{SLUG}/store-ui/steam-store-en-800.webp", "English Steam store page for Delve Survivors showing 20 percent discount to 10.39 USD through January 4, soundtrack bundle, 11 languages, and Steam Deck Unknown badge", eager=True)}'
        f'</section>'
        f'<section id="switch-2-physical" class="section-block">'
        f'<h2>Nintendo Switch &amp; Switch 2 Release, Game-Key Card &amp; Japan Bonuses</h2>'
        f'<div class="package-split">'
        f'{fig(f"/assets/{SLUG}/store-ui/switch2-package-320.webp", "Nintendo Switch 2 Japanese physical box art for Delve Survivors showing CERO A rating and Game-Key Card download notice", eager=False, cls="package-cover")}'
        f'<div>'
        f'<p>NGJ Corporation and porting partner DICO Co., Ltd. schedule both the Nintendo Switch digital edition (JPY 2,500 planned) and Nintendo Switch 2 digital edition (JPY 3,500 planned) for January 21, 2027 in Japan. Western press announcements cite $16.99 USD (Switch) and $19.99 USD (Switch 2), though the {ext(data["official_links"]["website"], "official NGJ Delve Survivors site")} lists Japanese yen pricing only as of December 21, 2026.</p>'
        f'<p>The boxed retail edition (JPY 4,950 tax included, CERO A) is exclusive to Nintendo Switch 2 and ships on a <strong>Game-Key Card</strong>: you must connect to the internet and download the full software before playing for the first time. Early purchases are planned to include a numbered <strong>OST BOOK</strong>, and NGJ is preparing a merchandise giveaway using its serial code (details to be announced). Retailer bonuses vary by store and are available while supplies last.</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Store Bonus</th><th>Participating Japan Retailers</th><th>Details</th></tr></thead><tbody>{bonus_rows}</tbody></table></div>'
        f'</div></div></section>'
        f'<section id="demo-and-cloud" class="section-block prose-box">'
        f'<h2>Free Demo Status, Steam Deck &amp; Cloud Saves</h2>'
        f'<p>Although older banners on the official homepage still reference a Steam Demo button, the Steam store currently carries no active demo download as of December 21, 2026. Following earlier 2026 demo builds during Bullet Fest and the East Asia Indie Game Conference, two recent limited-time demo windows ran around launch:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Window</th><th>Event</th><th>Included Content</th><th>Current Status</th></tr></thead><tbody>{demo_rows}</tbody></table></div>'
        f'<ul class="bullet-list">'
        f'<li><strong>Steam Deck:</strong> The Steam store sidebar displays Unknown because Valve has not finished official verification yet. iDiOSLAB confirmed the game was built and tested on Steam Deck with full controller support, adjustable text size, and no timed inputs.</li>'
        f'<li><strong>Steam Cloud Saves:</strong> Still offline as of December 21, 2026. Developers paused Cloud rollout after spotting a risk of overwriting existing player saves and are working on a safer implementation.</li>'
        f'<li><strong>Single-Player Only:</strong> Delve Survivors has no online co-op or PvP multiplayer on any platform.</li>'
        f'</ul></section>'
        f'<section id="system-requirements" class="section-block">'
        f'<h2>Minimum PC &amp; macOS Requirements (11 Languages)</h2>'
        f'<div class="card-grid-2">'
        f'<div class="info-card"><h3>Windows PC (Minimum)</h3><ul class="bullet-list"><li><strong>OS:</strong> Windows 10 64-bit / Windows 11 64-bit</li><li><strong>CPU:</strong> Intel Core i5-1135G7 or AMD Ryzen 5 5500U</li><li><strong>RAM:</strong> 4 GB</li><li><strong>GPU:</strong> Intel Iris Xe or equivalent integrated graphics (DirectX 11)</li><li><strong>Storage:</strong> 1 GB available space</li></ul></div>'
        f'<div class="info-card"><h3>macOS (Minimum)</h3><ul class="bullet-list"><li><strong>OS:</strong> macOS 11 (Big Sur) or later</li><li><strong>CPU:</strong> Apple Silicon (M1 or later) or 64-bit Intel Core</li><li><strong>RAM:</strong> 4 GB</li><li><strong>Storage:</strong> 1 GB available space</li><li><strong>Languages:</strong> All {data["languages_count"]} languages (EN, JA, ZH-Hans, ZH-Hant, KO, FR, IT, DE, RU, ES-419, PT-BR)</li></ul></div>'
        f'</div>'
        f'<p>Ready to start your first run? Pick your starting hero and death rules in the <a href="{BASE}classes-and-modes/">Classes &amp; Modes Guide</a>.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = "Delve Survivors Platforms, Switch 2, Demo & Steam Deck"
    desc = "Delve Survivors platform guide: Steam 4-currency prices, Jan 21, 2027 Switch & Switch 2 editions, Game-Key Card download rule, demo status, and PS5/Deck FAQ."
    return shell(f"{BASE}platforms-and-demo/", title, desc, main_html, f"/assets/{SLUG}/store-ui/steam-store-en-800.webp", fmt="platform", tools=True), [q for q, _ in faqs]


def build_classes_page(data):
    class_cards = "".join(
        f'<div id="class-{escape(c["id"])}" class="info-card" data-class-card="{escape(c["id"])}">'
        f'<div class="class-card-head">{icon_img(c["icon"], "pixel-icon")}<div><h3>{escape(c["name"])}</h3><span class="tag-chip">{escape(c["difficulty"])}</span></div></div>'
        f'<p><strong>Starting weapon / skill:</strong> {escape(c["starting_gear"])}</p>'
        f'<div class="stat-row">'
        f'<span class="stat-pill{" primary" if c["str"] else ""}">STR {c["str"]}</span>'
        f'<span class="stat-pill{" primary" if c["def"] else ""}">DEF {c["def"]}</span>'
        f'<span class="stat-pill{" primary" if c["dex"] else ""}">DEX {c["dex"]}</span>'
        f'<span class="stat-pill{" primary" if c["mgc"] else ""}">MGC {c["mgc"]}</span>'
        f'</div>'
        f'<p><strong>Class trait:</strong> {escape(c["passive"])}</p>'
        f'<p><strong>Best for:</strong> {escape(c["best_for"])}</p>'
        f'<p><strong>Watch out:</strong> {escape(c["watch_out"])}</p>'
        f'</div>'
        for c in data["classes"]
    )

    mode_rows = "".join(
        f'<tr>'
        f'<td><strong>{escape(m["name"])}</strong></td>'
        f'<td>{escape(m["on_death_progress"])}</td>'
        f'<td>{escape(m["on_death_gear_gold"])}</td>'
        f'<td>{escape(m["drop_rate_tier"])}</td>'
        f'<td>{escape(m["recommended_for"])}</td>'
        f'</tr>'
        for m in data["game_modes"]
    )

    faqs = [
        (
            "Which class is best for your first run in Delve Survivors?",
            "Pick Warrior for your first clear. Starting with STR 2, DEF 2, and a sword-and-shield loadout gives the widest margin for learning turn-based spacing, choke points, and boss mechanics without getting burst down in Slime Forest."
        ),
        (
            "Does Casual mode lock item drops behind HardCore?",
            "No. Items drop normally in Casual mode. Casual Rogue and HardCore increase drop-rate odds as a risk bonus rather than gating drops behind permadeath."
        ),
        (
            "Why do my level and run skills reset after beating a dungeon?",
            "Character level and level-up skills are run-specific, resetting each time you exit a dungeon back to the Town Hub. Your equipped weapons, armor, accessories, Shared Stash, and gold carry forward across dungeons."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Delve Survivors Classes, Modes &amp; Beginner Guide</h1>'
        f'<p class="meta-line"><span class="badge">Best Start: Warrior + Casual or Casual Rogue</span><span>Megabonk.org · Updated {escape(data["updated_display"])} · Patch {escape(data["patch"])}</span></p>'
        f'<p class="lead">Start with Warrior on Casual or Casual Rogue, move deliberately through doorway choke points, and keep an eye on your torch turn counter so the Grim Reaper never catches you before the boss floor.</p>'
        f'</div>'
        f'<div class="answer-box">'
        f'<h3>First 30 Minutes Checklist</h3>'
        f'<ol class="step-list">'
        f'<li><strong>Pick Warrior first</strong> (STR 2 / DEF 2) for safer early Spider Cave and Slime Forest clears.</li>'
        f'<li><strong>Start in Casual or Casual Rogue</strong>—both keep gear and gold on death, and Casual drops items normally without permadeath.</li>'
        f'<li><strong>Read turn spacing:</strong> enemies and shots move only on your step; bump to attack or re-aim in place.</li>'
        f'<li><strong>Respect the torch counter:</strong> reach stairs before 0 turns or the Grim Reaper spawns (community gameplay runs show boss, shop, and elite rooms pausing the clock).</li>'
        f'<li><strong>Upgrade gear in Town Hub:</strong> skills reset after each dungeon, so Blacksmith upgrades carry forward.</li>'
        f'</ol></div>'
        f'<section id="class-matcher" class="section-block">'
        f'<h2>Interactive Class &amp; Mode Matcher</h2>'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#class-matcher">Class Matcher</a>'
        f'<a href="#class-comparison">Class Stats</a>'
        f'<a href="#game-modes">3 Game Modes</a>'
        f'<a href="#core-loop">Combat &amp; Torch</a>'
        f'<a href="#town-hub">Town Hub</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<div class="tool-panel">'
        f'<p>Choose your preferred combat style and death-penalty tolerance to highlight the best opening class card below.</p>'
        f'<form id="class-matcher-form" class="tool-controls">'
        f'<div class="tool-field"><label for="match-style">Combat Preference</label><select id="match-style">'
        f'<option value="safe">High Defense &amp; Melee Bump Combat</option>'
        f'<option value="speed">Fast Kiting &amp; Ranged Arrows</option>'
        f'<option value="spells">Fast Leveling &amp; Magic AoE Spells</option>'
        f'</select></div>'
        f'<div class="tool-field"><label for="match-risk">Death Penalty Tolerance</label><select id="match-risk">'
        f'<option value="casual">Keep Everything (Casual)</option>'
        f'<option value="roguelite">Keep Gear, Reset Dungeons (Casual Rogue)</option>'
        f'<option value="hardcore">Permadeath &amp; Max Drops (HardCore)</option>'
        f'</select></div>'
        f'</form>'
        f'<div id="class-matcher-output" class="tool-result" aria-live="polite"><p><strong>Recommended start: Warrior + Casual</strong></p><p>Highest starting durability while learning turn rhythms, choke points, and boss patterns.</p></div>'
        f'</div></section>'
        f'<section id="class-comparison" class="section-block">'
        f'<h2>Warrior vs Archer vs Mage Base Stats</h2>'
        f'<p>Official base class attributes are listed below (starting equipment adds on top of these base values in-game—for example, Warrior starts equipped with Rusty Sword and shield, raising the level-1 screen panel to Attack 4 / Defense 3).</p>'
        f'<div class="card-grid">{class_cards}</div>'
        f'</section>'
        f'<section id="game-modes" class="section-block">'
        f'<h2>Casual vs Casual Rogue vs HardCore</h2>'
        f'<p>Each save file locks into one of three modes that trade death punishment for higher loot drop odds. You can still share gear via the Town Hub Shared Stash across characters within the same game mode.</p>'
        f'{fig(f"/assets/{SLUG}/frames/mode-select-800.webp", "Delve Survivors Mode Select screen comparing Casual, Casual Rogue, and Hard Core death penalties and item drop rates", eager=True)}'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Mode</th><th>World Progress on Death</th><th>Gear &amp; Gold on Death</th><th>Drop Rate</th><th>Best For</th></tr></thead>'
        f'<tbody>{mode_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="core-loop" class="section-block prose-box">'
        f'<h2>Turn-Based Combat, Auto-Skills &amp; The Grim Reaper</h2>'
        f'<p>Every move advances your turn-based skill cooldowns, enemy positions, and active projectiles at the same time. Pull swarms into narrow corridors so only one or two enemies can hit you per turn; in community gameplay footage, passive natural healing ticks on a recurring step cycle unless boosted by Regeneration skills or <a href="{BASE}dungeons-loot-and-patches/#unique-items">Aegis Helm</a>.</p>'
        f'{fig(f"/assets/{SLUG}/frames/gameplay-slime-forest-800.webp", "Archer fighting a Bear and slimes on Slime Forest floor 4 of 7 in Delve Survivors with combat log and minimap")}'
        f'<p>Leveling up pauses the floor and offers three skill cards with explicit scaling tags (for example, Blood Siphon and Ice Storm scale with Magic, while Decaying Corpse drops a miasma hazard). Favor skills matching your class primary stat or utility tools like Ice Block (buffed to 30 starting HP and 8-turn duration in Patch v1.0.5).</p>'
        f'{fig(f"/assets/{SLUG}/frames/skill-select-800.webp", "Delve Survivors level-up skill selection showing Decaying Corpse, Blood Siphon, and Ice Storm with cooldown and Magic scaling stats")}'
        f'<p>Do not linger indefinitely on standard floors: once the top-center torch counter reaches 0, the Grim Reaper spawns and hunts you across the dungeon. In community gameplay footage, boss floors, pre-boss shops, and elite mini-boss rooms pause the torch counter during a run.</p>'
        f'{fig(f"/assets/{SLUG}/frames/necropolis-reaper-800.webp", "Grim Reaper spawning in Necropolis floor 5 of 7 when the top torch turn counter hits zero in Delve Survivors")}'
        f'</section>'
        f'<section id="town-hub" class="section-block prose-box">'
        f'<h2>Dungeon Shops &amp; Town Hub Upgrade Loop</h2>'
        f'<p>Spend gold inside pre-boss dungeon shops on healing potions and defense upgrades—Mithril Armor and higher-tier weapons carry far more value than rerolling low-tier offers repeatedly (in the official shop showcase below, a reroll costs 100 gold). After beating Spider Cave, return to Town Hub between stages to upgrade weapons and armor at the Blacksmith, apply Legendary enchantments (gameplay runs show bosses and mimics dropping enchantment crystals), and check Tessa\'s Buyback Shop for items you left behind.</p>'
        f'{fig(f"/assets/{SLUG}/frames/shop-upgrade-800.webp", "In-dungeon shop screen in Delve Survivors offering Potion S for 50 gold, Mithril Armor for 870 gold, Mithril Club for 450 gold, and 100 gold reroll")}'
        f'<p>Next, track all confirmed dungeons, Unique item effects, and Patch v1.0.5 balance changes in the <a href="{BASE}dungeons-loot-and-patches/">Dungeons, Abyss &amp; Patch Ledger</a>.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = "Delve Survivors Classes, Modes & Beginner Guide"
    desc = "Warrior vs Archer vs Mage official base stats, Casual vs Casual Rogue vs HardCore drop-rate rules, torch counter tips, and first-run checklist for Patch v1.0.5."
    return shell(f"{BASE}classes-and-modes/", title, desc, main_html, f"/assets/{SLUG}/frames/mode-select-800.webp", fmt="beginner", tools=True), [q for q, _ in faqs]


def build_dungeons_patches_page(data):
    entries = data["patch_entries"]
    cats = []
    for e in entries:
        if e["category"] not in cats:
            cats.append(e["category"])

    cat_btns = '<button type="button" class="filter-btn" data-cat-filter="all" aria-pressed="true">All (' + str(len(entries)) + ')</button>' + "".join(
        f'<button type="button" class="filter-btn" data-cat-filter="{escape(cat, quote=True)}" aria-pressed="false">'
        f'{escape(cat)} ({sum(1 for e in entries if e["category"] == cat)})</button>'
        for cat in cats
    )

    patch_rows = "".join(
        f'<tr id="{escape(e["id"])}" data-cat="{escape(e["category"], quote=True)}" data-date="{escape(e["date"], quote=True)}" data-name="{escape(e["name"], quote=True)}">'
        f'<td><div class="entity-cell">{icon_img(e["icon"])}<span>{escape(e["name"])}</span></div></td>'
        f'<td><span class="tag-chip">{escape(e["category"])}</span></td>'
        f'<td>{escape(e["patch"])}</td>'
        f'<td>{escape(e["date"])}</td>'
        f'<td>{escape(e["summary"])}</td>'
        f'</tr>'
        for e in entries
    )

    unique_cards = "".join(
        f'<div id="unique-{escape(u["id"])}" class="info-card">'
        f'<div class="class-card-head">{icon_img(u["icon"], "pixel-icon")}<div><h3>{escape(u["name"])}</h3><span class="tag-chip">{escape(u["patch_verified"])}</span></div></div>'
        f'<p><strong>Active effect:</strong> {escape(u["effect"])}</p>'
        f'<p><strong>Best synergy:</strong> {escape(u["best_class"])}</p>'
        f'</div>'
        for u in data["unique_items"]
    )

    dungeon_rows = "".join(
        f'<tr id="dungeon-{escape(d["id"])}">'
        f'<td><strong>{escape(d["name"])}</strong></td>'
        f'<td>{escape(d["scope"])}</td>'
        f'<td>{escape(d["floors"])}</td>'
        f'<td>{escape(d["boss"])}</td>'
        f'<td>{escape(d["notes"])}</td>'
        f'</tr>'
        for d in data["dungeons"]
    )

    faqs = [
        (
            "How many dungeons and floors are in Delve Survivors?",
            "The full 1.0 campaign includes 9 procedurally generated main dungeons plus an endgame 100-floor mega-dungeon called The Abyss with exclusive bosses and secrets."
        ),
        (
            "What is the torch turn limit in The Abyss?",
            "Since Patch v1.0.1, The Abyss provides 1,000 turns on early sections and scales gradually up to 1,600 turns on deeper floors so players have enough moves to reach checkpoints."
        ),
        (
            "Can enchantment rerolls still give you the exact same stat twice in a row?",
            "No. Patch v1.0.4 changed town enchantment rerolls to automatically retry whenever a roll matches the item's existing enchantment, and fixed skill-tag bonuses for summoned units."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Delve Survivors Dungeons, The Abyss, Uniques &amp; Patch v1.0.5</h1>'
        f'<p class="meta-line"><span class="badge">{len(entries)} Selected Entries · {len(data["unique_items"])} Fixed Uniques</span><span>Megabonk.org · Updated {escape(data["updated_display"])} · Patch {escape(data["patch"])}</span></p>'
        f'<p class="lead">Explore {len(entries)} selected balance changes and fixes from Patch v1.0.1 through the December 22, 2026 Online Ranking update (including Patch v1.0.5 and the November 17 Unique item hotfix), then review the 4 hotfixed Unique items, 7 confirmed campaign stages, and 100-floor Abyss rules.</p>'
        f'</div>'
        f'<div id="patch-ledger" class="tool-panel">'
        f'<div class="filter-bar" role="group" aria-label="Filter by mechanics category">{cat_btns}</div>'
        f'<div class="tool-controls">'
        f'<div class="tool-field"><label for="patch-search">Search skills, items, or mechanics</label><input id="patch-search" type="search" placeholder="e.g. Ice Block, Abyss, Legendary, Aegis"></div>'
        f'<div class="tool-field"><label for="patch-sort">Sort order</label><select id="patch-sort">'
        f'<option value="date-desc">Newest Patch First</option>'
        f'<option value="date-asc">Oldest Patch First</option>'
        f'<option value="name-asc">Entry Name (A–Z)</option>'
        f'</select></div>'
        f'</div>'
        f'<p id="patch-count" class="status-count" aria-live="polite">Showing {len(entries)} of {len(entries)} verified patch and mechanics entries</p>'
        f'<div class="table-wrap"><table id="patch-ledger-table" class="data-table"><thead><tr><th>Change / Mechanic</th><th>Category</th><th>Patch</th><th>Date</th><th>Current Rule (Patch {escape(data["patch"])})</th></tr></thead>'
        f'<tbody>{patch_rows}<tr id="patch-empty-row" class="empty-row is-hidden"><td colspan="5">No matching patch or mechanics entries found. Clear the search box or switch back to All.</td></tr></tbody></table></div>'
        f'</div>'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#patch-ledger">Patch Ledger</a>'
        f'<a href="#unique-items">4 Fixed Unique Items</a>'
        f'<a href="#dungeon-list">Campaign &amp; The Abyss</a>'
        f'<a href="#loot-enchanting">Loot Tiers &amp; Enchanting</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="unique-items" class="section-block">'
        f'<h2>Hotfixed Unique Items Reference ({len(data["unique_items"])} Confirmed)</h2>'
        f'<p>Unique equipment drops sit above Magic, Rare, and Legendary tiers and carry over between runs inside your mode rules. The November 17 hotfix repaired and finalized the effects on these four named Uniques—paired closely with <a href="{BASE}classes-and-modes/#class-warrior">Warrior melee setups</a> and HardCore survival:</p>'
        f'<div class="card-grid-2">{unique_cards}</div>'
        f'</section>'
        f'<section id="dungeon-list" class="section-block">'
        f'<h2>Confirmed Campaign Dungeons &amp; The 100-Floor Abyss</h2>'
        f'<p>The full campaign contains 9 procedurally generated main dungeons (plus the 100-floor Abyss endgame). Seven campaign dungeon names are confirmed directly from official world-map captures and Steam announcements, alongside Frozen Caverns referenced in the store description.</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Dungeon</th><th>Progression Tier</th><th>Floor Structure</th><th>Known Boss</th><th>Tactical &amp; Patch Notes</th></tr></thead>'
        f'<tbody>{dungeon_rows}</tbody></table></div>'
        f'{fig(f"/assets/{SLUG}/frames/boss-king-spider-800.webp", "King Spider boss encounter on Spider Cave floor 7 of 7 showing crimson warning tiles and surrounding spider adds", eager=True)}'
        f'{fig(f"/assets/{SLUG}/frames/tower-ruins-combat-800.webp", "High-density combat on Tower Ruins floor 5 of 7 with snakes, golems, and active multi-skill cooldown bar")}'
        f'{fig(f"/assets/{SLUG}/frames/demons-gate-warrior-800.webp", "Warrior battling Elite Red Basilisks and Fire Drakes on Demon\'s Gate floor 5 of 7 with full skill bar")}'
        f'</section>'
        f'<section id="loot-enchanting" class="section-block prose-box">'
        f'<h2>Equipment Rarities, Scrolls &amp; Tessa\'s Buyback Shop</h2>'
        f'<p>Gear progresses through Magic, Rare, Legendary, and Unique tiers. Since Patch v1.0.5, low-tier dungeon chests can roll Legendary gear and early gem drops are substantially higher. Keep utility scrolls like <strong>Scroll of Blink</strong> (random teleport to an open tile) in your bag for emergency escapes when surrounded by elites or Grim Reaper pressure.</p>'
        f'{fig(f"/assets/{SLUG}/frames/inventory-blink-800.webp", "Equipment and Bag menu in Delve Survivors highlighting Scroll of Blink with Use, Swap, and Sell actions")}'
        f'<p>Tessa\'s Buyback Shop in town automatically sorts your saved items first, followed by up to 10 consumables and remaining gear by rarity, and properly catches items retrieved from The Abyss since the November 17 hotfix. Check official future announcements on the {ext(data["official_links"]["steam"], "Delve Survivors Steam News hub")}.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = "Delve Survivors Dungeons, The Abyss, Uniques & Patch v1.0.5"
    desc = f"Searchable Delve Survivors Patch {data['patch']} reference: {len(entries)} selected balance changes, 4 fixed Unique items, confirmed campaign dungeons, and 100-floor Abyss rules."
    return shell(f"{BASE}dungeons-loot-and-patches/", title, desc, main_html, f"/assets/{SLUG}/frames/boss-king-spider-800.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_trust_and_404(data, email):
    about_html = (
        f'<main id="main"><div class="page-head"><h1>About This Delve Survivors Guide</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(data["updated_display"])} · Patch {escape(data["patch"])}</span></p></div>'
        f'<section class="section-block prose-box">'
        f'<h2>Editorial Scope and Independence</h2>'
        f'<p>The Delve Survivors: A Dungeon Roguelike section on Megabonk.org is an independent, unofficial fan guide covering PC and Nintendo Switch / Switch 2 release details, starting class stats, game mode rules, dungeon progression, Unique equipment fixes, and post-launch patch changes. This site is not affiliated with, endorsed by, or sponsored by iDiOSLAB, NGJ Corporation, WhisperGames, or DICO Co., Ltd.</p>'
        f'<h2>Verification Baseline and Media Credits</h2>'
        f'<p>All platform pricing, Switch 2 Game-Key Card specifications, Japan retail bonuses, base Warrior/Archer/Mage stats, and Patch v1.0.1 through {escape(data["patch"])} changes are checked against the official Steam store API, Steam Community patch notes, developer forum responses, the official Online Ranking page, and the official NGJ website (checked December 23, 2026). Official key art, pixel sprites, and gameplay frames (which include both pre-release showcase captures and 1.0 scenes published by NGJ) are used in accordance with the NGJ fan content and media guidelines, crediting Delve Survivors © iDiOSLAB / NGJ Corporation.</p>'
        f'<h2>Corrections and Updates</h2>'
        f'<p>Console pricing, Steam Cloud save status, and balance patches will evolve through the January 21, 2027 Switch and Switch 2 launch. Report outdated figures or new patch adjustments through our <a href="{BASE}contact/">Contact page</a>.</p>'
        f'</section></main>'
    )
    contact_html = (
        f'<main id="main"><div class="page-head"><h1>Contact and Corrections for Delve Survivors Guides</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(data["updated_display"])}</span></p></div>'
        f'<section class="section-block prose-box">'
        f'<h2>Reporting Patch Updates or Platform Corrections</h2>'
        f'<p>Send balance updates, western Switch eShop price confirmations, Steam Cloud release updates, or broken links for this section to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>'
        f'<h2>Helpful Details to Include</h2>'
        f'<ul class="bullet-list">'
        f'<li>The exact page URL under megabonk.org{BASE}</li>'
        f'<li>Your platform (Steam Windows/macOS, Steam Deck, Switch, or Switch 2) and patch number</li>'
        f'<li>The specific class stat, Unique item effect, dungeon detail, or store price that changed</li>'
        f'</ul></section></main>'
    )
    e404_html = (
        f'<main id="main"><div class="page-head"><h1>Page Not Found in the Delve Survivors Guide</h1>'
        f'<p class="lead">The Delve Survivors page you requested does not exist or has moved. Choose one of the verified section guides below.</p></div>'
        f'<section class="section-block"><h2>Verified Delve Survivors Guides</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3><a href="{BASE}">Delve Survivors Hub</a></h3><p>Return to the Patch {escape(data["patch"])} overview, class stats snapshot, and release milestones.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}platforms-and-demo/">Platforms, Switch 2 &amp; Demo</a></h3><p>Steam pricing, Jan 21, 2027 Switch 2 details, Game-Key Card rules, and Steam Deck status.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}classes-and-modes/">Classes &amp; Modes Guide</a></h3><p>Warrior, Archer, Mage stats, Casual vs HardCore rules, and beginner survival tips.</p></div>'
        f'</div></section></main>'
    )
    return (
        shell(f"{BASE}about/", "About This Delve Survivors Guide", "Editorial scope, official patch sources, and media guidelines for Megabonk.org's unofficial Delve Survivors: A Dungeon Roguelike section.", about_html, f"/assets/{SLUG}/promo/hero-delve-1280.webp", trust=True),
        shell(f"{BASE}contact/", "Contact & Corrections for Delve Survivors Guides", "Report Delve Survivors patch changes, Switch 2 eShop updates, or stat corrections to the Megabonk.org editorial team.", contact_html, f"/assets/{SLUG}/promo/hero-delve-1280.webp", trust=True),
        shell(f"{BASE}404.html", "Page Not Found — Delve Survivors Guide", "The requested Delve Survivors guide page could not be found.", e404_html, f"/assets/{SLUG}/promo/hero-delve-1280.webp", error=True),
    )


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        f'<h2 id="{SLUG}">Delve Survivors: A Dungeon Roguelike guides and local tools</h2>'
        f'<p>Updated 21 Dec 2026. The Delve Survivors edition picker, class and mode matcher, and patch ledger filter run locally in your browser in memory only. They do not store personal data, write browser storage, transmit form input, or connect to Steam or Nintendo accounts. Ordinary Delve Survivors guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; section About, Contact, and 404 pages carry no advertising. External links to Steam and ngj.co.jp open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(rf'<h2 id="{re.escape(SLUG)}">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s = pat.sub(block, s, count=1)
    else:
        marker = "</body>"
        if marker not in s:
            raise ValueError("Missing </body> in privacy-policy.html")
        new_s = s.replace(marker, block + "\n" + marker, 1)
    if new_s != s:
        f.write_bytes(new_s.replace("\r\n", "\n").replace("\n", eol).encode("utf-8"))


def sync_integrations_tools_script():
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash(f"assets/{SLUG}/tools.js")
    tools_src = f"/assets/{SLUG}/tools.js?v={tools_v}"
    tools_pages = [
        f"{SLUG}/platforms-and-demo/index.html",
        f"{SLUG}/classes-and-modes/index.html",
        f"{SLUG}/dungeons-loot-and-patches/index.html",
    ]
    entry = {
        "id": "delve-survivors-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-21 Delve Survivors /yanjiu local edition picker, class/mode matcher, and patch ledger filter; no network or storage.",
        "include": tools_pages,
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {"src": tools_src},
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    svcs = cfg.get("integrations", [])
    replaced = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "delve-survivors-tools":
            svcs[i] = entry
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
    new_bytes = (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / SLUG).rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_delve_survivors.py (2026-12-21)."
                if qs else "No FAQPage schema applied on this page (2026-12-21)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)

    subprocess.run(
        [
            sys.executable,
            "-c",
            f"import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            f"root = Path('.').resolve(); "
            f"[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'{SLUG}').rglob('*.html')) "
            f"if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
        ],
        cwd=ROOT,
        check=True,
    )

    pl = ROOT / "pages_list.txt"
    raw_pl = pl.read_bytes()
    pl_eol = b"\r\n" if b"\r\n" in raw_pl else b"\n"
    pl_text = raw_pl.decode("utf-8")
    want_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}platforms-and-demo/",
        f"{SITE}{BASE}classes-and-modes/",
        f"{SITE}{BASE}dungeons-loot-and-patches/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        pl.write_bytes(raw_pl + prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol)


def build():
    data = load_data()
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data)
    plat_html, plat_qs = build_platforms_page(data)
    cls_html, cls_qs = build_classes_page(data)
    dung_html, dung_qs = build_dungeons_patches_page(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        (f"{SLUG}/index.html", home_html, home_qs),
        (f"{SLUG}/platforms-and-demo/index.html", plat_html, plat_qs),
        (f"{SLUG}/classes-and-modes/index.html", cls_html, cls_qs),
        (f"{SLUG}/dungeons-loot-and-patches/index.html", dung_html, dung_qs),
        (f"{SLUG}/about/index.html", about_html, []),
        (f"{SLUG}/contact/index.html", contact_html, []),
        (f"{SLUG}/404.html", e404_html, []),
    ]
    # Pre-sync game-seo questions before write_html runs edit_seo so renamed FAQ questions rebuild cleanly
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    seo_eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))
    for rel, html, qs in outputs:
        cands = list(candidates(html))
        seo["pages"][rel] = {
            "questions": [q for q in qs if q in cands],
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_delve_survivors.py (2026-12-21)."
                if qs else "No FAQPage schema applied on this page (2026-12-21)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", seo_eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)

    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), SLUG],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, SLUG)
    f404 = ROOT / f"{SLUG}/404.html"
    t404 = f404.read_text(encoding="utf-8")
    t404 = rp.re.sub(
        r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)',
        lambda x: x[1] + rp.nav_html(m, "") + x[2],
        t404,
        flags=rp.re.S,
    )
    t404 = rp.re.sub(r"<footer\b[^>]*>.*?</footer>", rp.footer_html(m), t404, flags=rp.re.S)
    f404.write_text(clean_html(t404), encoding="utf-8", newline="\n")

    register_seo_and_pages_list(faq_map)
    print(f"Built {len(outputs)} Delve Survivors pages (patch={data['patch']}, entries={len(data['patch_entries'])}).")


def main():
    ap = argparse.ArgumentParser(description="Build Delve Survivors: A Dungeon Roguelike GAME_HUB on Megabonk.org")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
