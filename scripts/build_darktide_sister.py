"""Build the Darktide Sisters Novitiate GAME_HUB, 5 guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/darktide-sister-data.json
- Page manifest: data/darktide-sister-pages.json (synced with scripts/register_page.py)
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
BASE = "/darktide-sister/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


def asset_hash(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path):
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
    raise ValueError(f"Unsupported image header for {rel_path}")


def clean_html(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def load_data():
    return json.loads((ROOT / "data/darktide-sister-data.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def json_ld_tag(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{raw}</script>'


def breadcrumb_ld(items):
    return json_ld_tag(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": idx, "name": label, "item": SITE + href}
                for idx, (label, href) in enumerate(items, 1)
            ],
        }
    )


def img_tag(rel_path, alt="", eager=False, cls="", extra=""):
    w, h = image_dims(rel_path)
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{cls}"' if cls else ""
    extra_attr = f" {extra}" if extra else ""
    return f'<img src="{rel_path}" width="{w}" height="{h}" {loading} alt="{escape(alt, quote=True)}"{cls_attr}{extra_attr}>'


def faq_section(faqs):
    items_html = []
    for item in faqs:
        q = item["q"]
        a = item["a"]
        link_html = ""
        if item.get("link_href") and item.get("link_label"):
            link_html = (
                f'<nav class="faq-link" aria-label="Related guide"><a href="{escape(item["link_href"])}">'
                f'{escape(item["link_label"])} &rarr;</a></nav>'
            )
        items_html.append(
            f'<div class="faq-card"><details class="faq-item" open><summary>{escape(q)}</summary><p>{escape(a)}</p></details>{link_html}</div>'
        )
    return (
        '<section id="faq" aria-labelledby="faq-heading">'
        '<h2 id="faq-heading">Frequently Asked Questions</h2>'
        '<div class="faq-list">'
        + "".join(items_html)
        + "</div></section>"
    )


def shell(
    route,
    title,
    desc,
    main_html,
    og_image,
    *,
    fmt="other",
    home=False,
    tools=False,
    trust=False,
    error=False,
    extra_ld="",
):
    shared_v = asset_hash("assets/guide-article-layout.css")
    theme_v = asset_hash("assets/darktide-sister/theme.css")
    hub_v = asset_hash("assets/darktide-sister/hub.css") if home else ""
    tools_v = asset_hash("assets/darktide-sister/tools.js") if tools else ""

    cls = "darktide-sister-theme guide-layout " + ("darktide-sister-hub" if home else "darktide-sister-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    extra_css = f'<link rel="stylesheet" href="/assets/darktide-sister/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/darktide-sister/tools.js?v={tools_v}"></script>' if tools else ""
    robots = '<meta name="robots" content="noindex, follow">' if error else '<meta name="robots" content="index, follow">'
    ad_tag = "" if (trust or error) else AD
    og_url = f"{SITE}{BASE}" if error else f"{SITE}{route}"
    canonical = f'<link rel="canonical" href="{og_url}">'

    html = (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"<title>{escape(title)}</title>\n"
        f'<meta name="description" content="{escape(desc, quote=True)}">\n'
        f"{robots}\n"
        f"{canonical}\n"
        f'<meta property="og:type" content="{"website" if home else "article"}">\n'
        f'<meta property="og:title" content="{escape(title, quote=True)}">\n'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">\n'
        f'<meta property="og:url" content="{og_url}">\n'
        f'<meta property="og:image" content="{SITE}{og_image}">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        '<link rel="icon" href="/assets/darktide-sister/favicon.ico" sizes="any">\n'
        '<link rel="icon" type="image/svg+xml" href="/assets/darktide-sister/favicon.svg">\n'
        '<link rel="icon" type="image/png" sizes="64x64" href="/assets/darktide-sister/favicon-64.png">\n'
        '<link rel="apple-touch-icon" sizes="180x180" href="/assets/darktide-sister/apple-touch-icon.png">\n'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={shared_v}">\n'
        f'<link rel="stylesheet" href="/assets/darktide-sister/theme.css?v={theme_v}">\n'
        f"{extra_css}\n"
        f"{extra_js}\n"
        f"{ad_tag}\n"
        f"{extra_ld}\n"
        "</head>\n"
        f'<body class="{cls}"{fmt_attr}>\n'
        '<a class="skip-link" href="#main">Skip to content</a>\n'
        '<header class="site-header">\n'
        '  <div class="header-inner">\n'
        f'    <a class="brand-link" href="{BASE}">\n'
        '      <img src="/assets/darktide-sister/logo.svg" width="36" height="36" alt="">\n'
        '      <span class="brand-text">\n'
        '        <span class="brand-name">Darktide Sister</span>\n'
        '        <span class="brand-sub">Sisters Novitiate Guide</span>\n'
        "      </span>\n"
        "    </a>\n"
        '    <nav class="desktop-nav" aria-label="Darktide Sister navigation" data-reg></nav>\n'
        '    <details class="mobile-menu">\n'
        "      <summary>Menu</summary>\n"
        '      <nav class="mobile-links" aria-label="Darktide Sister mobile navigation" data-reg></nav>\n'
        "    </details>\n"
        "  </div>\n"
        "</header>\n"
        f'<main id="main">\n{main_html}\n</main>\n'
        '<footer class="site-footer" data-reg></footer>\n'
        "</body>\n"
        "</html>\n"
    )
    return clean_html(html)


def build_home(data):
    m = data["meta"]
    acts = data["acts_of_faith"]
    builds = data["builds"]
    weapons = data["weapons"]
    editions = data["dlc_editions"]
    updates = data["latest_updates"]
    faqs = data["home_faqs"]

    # Interactive 6-Act Faith Altar pills
    pills_html = []
    for idx, act in enumerate(acts):
        pressed = "true" if idx == 0 else "false"
        pills_html.append(
            f'<button type="button" class="faith-pill" aria-pressed="{pressed}" '
            f'data-name="{escape(act["name"], quote=True)}" '
            f'data-cost="{act["cost"]}" '
            f'data-role="{escape(act["role"], quote=True)}" '
            f'data-summary="{escape(act["summary"], quote=True)}" '
            f'data-best="{escape(act["best_with"], quote=True)}">'
            f'{img_tag(act["icon"], alt="", eager=True)}'
            f'<span class="faith-pill-meta">'
            f'<span class="faith-pill-name">{escape(act["name"])}</span>'
            f'<span class="faith-pill-cost">{act["cost"]} Faith</span>'
            f"</span></button>"
        )

    first_act = acts[0]
    altar_html = (
        '<div class="faith-altar preview-altar" data-faith-altar>'
        '<div class="faith-altar-head">'
        '<p class="faith-altar-title">6 Acts of Faith Altar</p>'
        '<span class="faith-altar-cap">100 Base Faith · 1/s Regen</span>'
        "</div>"
        '<div class="faith-pills">' + "".join(pills_html) + "</div>"
        '<div class="faith-altar-readout" data-altar-readout aria-live="polite">'
        f'<strong>{escape(first_act["name"])} ({first_act["cost"]} Faith · {escape(first_act["role"])}): </strong>'
        f'{escape(first_act["summary"])} Best with: {escape(first_act["best_with"])}.'
        "</div></div>"
    )

    hero_html = (
        '<section class="cathedral-hero" aria-label="Sisters Novitiate overview">'
        '<div class="cathedral-backdrop">'
        f'{img_tag("/assets/darktide-sister/promo/hero-sister-1280.webp", alt="Two Sisters Novitiate armed with Mace of the Righteous and Meltagun standing in burning Tertium cathedral ruins", eager=True)}'
        "</div>"
        '<div class="cathedral-inner">'
        '<div class="hero-copy">'
        '<p class="hero-kicker"><span class="unofficial-tag">Unofficial Guide</span> Order of the Steel Crucible</p>'
        "<h1>Darktide Sister Novitiate Guide &amp; Wiki</h1>"
        '<p class="hero-status">'
        f'<span>{escape(m["platforms"])}</span><span class="dot">&middot;</span>'
        f'<span>{escape(m["price_summary"])}</span><span class="dot">&middot;</span>'
        f'<span>{escape(m["patch"])}</span><span class="dot">&middot;</span>'
        f'<span>Updated {escape(m["updated_display"])}</span>'
        "</p>"
        '<p class="hero-lead">'
        f'Copy-ready Havoc 40 &amp; Auric builds, all {len(weapons)} core weapons with exact Blessings and dump stats, '
        f'all {len(acts)} Acts of Faith costs, 1&ndash;30 leveling routes, and Hotfix 1.14.3 crash fixes.'
        "</p>"
        '<div class="hero-cta-row">'
        '<a class="tool-btn" href="/darktide-sister/best-builds/">Top 4 Meta Builds</a>'
        '<a class="tool-btn secondary" href="/darktide-sister/weapons-tier-list/">Weapons &amp; Blessings</a>'
        "</div>"
        "</div>"
        f"{altar_html}"
        "</div></section>"
    )

    quick_jump = (
        '<nav class="quick-jump" aria-label="Quick section jump">'
        '<a href="/darktide-sister/best-builds/">Best Builds</a>'
        '<a href="/darktide-sister/weapons-tier-list/">Weapons Tier</a>'
        '<a href="/darktide-sister/acts-of-faith-talents/">Acts &amp; Talents</a>'
        '<a href="/darktide-sister/leveling-guide/">1&ndash;30 Leveling</a>'
        '<a href="/darktide-sister/crash-fix/">Crash Fix</a>'
        '<a href="#editions">DLC Pricing</a>'
        "</nav>"
    )

    entries_html = (
        '<section id="guides" data-hub-entries aria-labelledby="guides-heading">'
        '<h2 id="guides-heading">Core Sisters Novitiate Guides</h2>'
        '<div class="reliquary-entries">'
        '<div class="reliquary-featured">'
        '<a class="feature-card" href="/darktide-sister/best-builds/">'
        '<div class="feature-thumb">'
        f'{img_tag("/assets/darktide-sister/promo/steam-eviscerator-800.webp", alt="Sister Novitiate swinging the Penitent Eviscerator chainsword against a Plague Ogryn", eager=True)}'
        "</div>"
        '<div class="feature-body">'
        '<span class="feature-eyebrow">4 Endgame Loadouts</span>'
        '<h3 class="feature-title">Best Sister Novitiate Builds</h3>'
        '<p class="feature-desc">Shield Tank, Burning Mace, Eviscerator Auto-Chastise, and Relic Support with exact Blessings, Perks, and Curios.</p>'
        "</div></a>"
        '<a class="feature-card" href="/darktide-sister/weapons-tier-list/">'
        '<div class="feature-thumb">'
        f'{img_tag("/assets/darktide-sister/promo/steam-deluxe-800.webp", alt="Sisters Novitiate Deluxe Edition promotional showcase displaying class outfits, Cherub backpack, and 6 exclusive weapon skins", eager=False)}'
        "</div>"
        '<div class="feature-body">'
        f'<span class="feature-eyebrow">{len(weapons)} Core Weapons · Hotfix 1.14.3</span>'
        '<h3 class="feature-title">Weapons Tier List &amp; Blessings</h3>'
        '<p class="feature-desc">S/A/B rankings, 60% dump stats, official combos, and full Blessing tables for all 6 unique weapons + free Meltagun.</p>'
        "</div></a>"
        "</div>"
        '<div class="reliquary-ledger">'
        '<a class="ledger-row" href="/darktide-sister/acts-of-faith-talents/">'
        f'{img_tag("/assets/darktide-sister/icons/acts/icon-of-purity.webp", alt="")}'
        '<span class="ledger-text">'
        '<span class="ledger-title">Acts of Faith, Doctrines &amp; Keystones</span>'
        '<span class="ledger-desc">Dual-slot Faith cost calculator, all 6 Acts (20–100 Faith), 3 Doctrines, Sanctification math, and Zealot synergy.</span>'
        "</span></a>"
        '<a class="ledger-row" href="/darktide-sister/leveling-guide/">'
        f'{img_tag("/assets/darktide-sister/icons/keystones/stirring-rhetoric.webp", alt="")}'
        '<span class="ledger-text">'
        '<span class="ledger-title">1&ndash;30 Leveling Guide &amp; Personalities</span>'
        '<span class="ledger-desc">Battle for Tertium XP route, Curio unlock milestones (Lv 8/16/24), Meltagun Lv 18 unlock, and all 4 voice actors.</span>'
        "</span></a>"
        '<a class="ledger-row" href="/darktide-sister/crash-fix/">'
        f'{img_tag("/assets/darktide-sister/icons/acts/shield-of-aversion.webp", alt="")}'
        '<span class="ledger-text">'
        '<span class="ledger-title">Crash Fix &amp; Hotfix 1.14.1&ndash;1.14.3</span>'
        '<span class="ledger-desc">RTX 5000 shader crash, AMD RX 7000 26.8.1 rollback, Sanctification Grenade &amp; Mod Loader fixes.</span>'
        "</span></a>"
        '<a class="ledger-row" href="/darktide-sister/weapons-tier-list/?slot=Ranged#weapon-table">'
        f'{img_tag("/assets/darktide-sister/icons/weapons/meltagun.webp", alt="")}'
        '<span class="ledger-text">'
        '<span class="ledger-title">Meltagun &amp; Ranged Arsenal Filter</span>'
        '<span class="ledger-desc">Jump straight to filtered Ranged weapons: Meltagun, Banisher Mk VII Stakethrower, and Ministorum Hand Flamer.</span>'
        "</span></a>"
        "</div></div></section>"
    )

    # Top 3 Meta Builds Data Preview
    preview_cards = []
    for b in builds[:3]:
        acts_txt = " + ".join(f'{a["name"]} ({a["cost"]})' for a in b["acts"])
        preview_cards.append(
            '<article class="meta-preview-card">'
            '<div class="meta-preview-top">'
            f'{img_tag(b["melee_icon"], alt="")}'
            f'<div><h3>{escape(b["name"])}</h3><span class="meta-preview-sub">{escape(b["role"])} · {escape(b["difficulty"])}</span></div>'
            "</div>"
            f'<p class="meta-preview-kv"><strong>Weapons:</strong> {escape(b["melee"])} + {escape(b["ranged"])}</p>'
            f'<p class="meta-preview-kv"><strong>Keystone &amp; Acts:</strong> {escape(b["keystone"])} · {escape(acts_txt)}</p>'
            f'<a class="meta-preview-link" href="/darktide-sister/best-builds/#{escape(b["id"])}">Copy full build &amp; Curios &rarr;</a>'
            "</article>"
        )
    meta_preview = (
        '<section id="meta-preview" aria-labelledby="meta-heading">'
        '<h2 id="meta-heading">Top 3 Havoc &amp; Auric Meta Builds (Hotfix 1.14.3)</h2>'
        '<div class="meta-preview-grid">' + "".join(preview_cards) + "</div></section>"
    )

    # Latest Updates
    upd_cards = []
    for u in updates:
        upd_cards.append(
            f'<a class="update-card" href="{escape(u["href"])}">'
            f'<span class="update-date">{escape(u["date"])}</span>'
            f'<span class="update-title">{escape(u["title"])}</span>'
            f'<span class="update-summary">{escape(u["summary"])}</span>'
            "</a>"
        )
    updates_html = (
        '<section id="updates" aria-labelledby="updates-heading">'
        '<h2 id="updates-heading">Latest Patch &amp; Hotfix Changes</h2>'
        '<div class="updates-list">' + "".join(upd_cards) + "</div></section>"
    )

    # DLC Editions & Price Table
    ed_rows = []
    for ed in editions:
        ed_rows.append(
            "<tr>"
            f'<td><strong>{escape(ed["edition"])}</strong></td>'
            f'<td><strong>{escape(ed["price_usd"])}</strong></td>'
            f'<td>{escape(ed["includes"])}</td>'
            f'<td>{escape(ed["best_for"])}</td>'
            "</tr>"
        )
    editions_html = (
        '<section id="editions" aria-labelledby="editions-heading">'
        '<h2 id="editions-heading">Sisters Novitiate DLC Editions, Price &amp; Free Update</h2>'
        '<p>Launched December 7, 2026 on PC (Steam), PS5, and Xbox Series X|S as Darktide\'s 8th playable class. '
        'Only buy the <a href="https://store.steampowered.com/app/5026140/" target="_blank" rel="noopener noreferrer">Steam Standard Class DLC</a> ($11.99) if you just want gameplay; '
        'the Meltagun arrived free in Patch 1.14.0.</p>'
        '<div class="table-wrap"><table class="ds-table">'
        "<thead><tr><th>Edition / Update</th><th>US Steam Price</th><th>What Is Included</th><th>Recommendation</th></tr></thead>"
        "<tbody>" + "".join(ed_rows) + "</tbody></table></div>"
        "</section>"
    )

    main_html = (
        hero_html
        + '<div class="hub-band">'
        + quick_jump
        + entries_html
        + meta_preview
        + updates_html
        + editions_html
        + faq_section(faqs)
        + "</div>"
    )
    html = shell(
        BASE,
        "Darktide Sister Novitiate Guide: Builds, Weapons & Faith",
        "Darktide Sisters Novitiate guide for Hotfix 1.14.3: 4 Havoc builds, weapon tier list & Blessings, 6 Acts of Faith, leveling, and crash fixes.",
        main_html,
        "/assets/darktide-sister/promo/hero-sister-1280.webp",
        fmt="hub",
        home=True,
        tools=True,
    )
    return html, [f["q"] for f in faqs]


def build_best_builds(data):
    m = data["meta"]
    builds = data["builds"]
    b_faqs = [
        {
            "q": "Which Darktide Sister build is safest for Havoc 40?",
            "a": "Holy Knight Aegis Tank (Novitiate Blade and Shield Mk Ia + God Emperor's Beacon + Shield of Aversion and Icon of Purity) is the safest Havoc 40 anchor because heavy attacks auto-block while Blessed Shield doubles Shield Warfare damage and cuts block costs.",
        },
        {
            "q": "What is the best high-DPS Darktide Sister build?",
            "a": "Penitent Eviscerator Gloriana Mk III (Rampage + Shred) paired with the Kantrael Mk Ib Meltagun (Overwhelming Fire + Quickflame) and Auto-Chastise delivers the highest melee cleave and boss burst.",
        },
        {
            "q": "What Curios should I run on Sisters Novitiate?",
            "a": "Frontline Mace and Shield builds perform best with 2x or 3x +20% Health (or 1x +3 Stamina on Shield), while DPS/Support builds favor 2x +17% Toughness + 1x +20% Health. Prioritize +4% Combat Ability Regeneration, +20% Gunner Damage Resistance, and +12% Revive Speed.",
        },
    ]

    # Top copy-ready loadout card ABOVE first H2 (08 F2 requirement)
    top_b = builds[0]
    top_loadout = (
        '<div class="loadout top-pick-loadout">'
        '<div class="loadout-head">'
        f'<p class="loadout-title">Top Pick: {escape(top_b["name"])}</p>'
        '<div class="loadout-meta">'
        '<span class="tag-badge tier-s">S-Tier</span>'
        f'<span class="tag-badge">{escape(top_b["difficulty"])}</span>'
        "</div></div>"
        '<div class="loadout-slots">'
        f'<div class="slot-card">{img_tag(top_b["melee_icon"], alt="", eager=True)}<div class="slot-info"><span class="slot-label">Melee</span><span class="slot-val">{escape(top_b["melee"])}</span><span class="slot-note">{escape(top_b["melee_blessings"])}</span></div></div>'
        f'<div class="slot-card">{img_tag(top_b["ranged_icon"], alt="", eager=True)}<div class="slot-info"><span class="slot-label">Ranged</span><span class="slot-val">{escape(top_b["ranged"])}</span><span class="slot-note">{escape(top_b["ranged_blessings"])}</span></div></div>'
        f'<div class="slot-card">{img_tag(top_b["keystone_icon"], alt="", eager=True)}<div class="slot-info"><span class="slot-label">Keystone</span><span class="slot-val">{escape(top_b["keystone"])}</span><span class="slot-note">25 Radiance = +25% DR</span></div></div>'
        f'<div class="slot-card">{img_tag(top_b["acts"][0]["icon"], alt="", eager=True)}<div class="slot-info"><span class="slot-label">Acts</span><span class="slot-val">{escape(top_b["acts"][0]["name"])} + {escape(top_b["acts"][1]["name"])}</span><span class="slot-note">{top_b["acts"][0]["cost"]} / {top_b["acts"][1]["cost"]} Faith</span></div></div>'
        "</div>"
        f'<p class="slot-note"><strong>Curios:</strong> {escape(top_b["curios"])}</p>'
        "</div>"
    )

    toc = (
        '<nav class="article-toc" aria-label="On this page">'
        '<a href="#holy-knight-shield">1. Holy Knight Shield</a>'
        '<a href="#burning-mace-bruiser">2. Burning Mace</a>'
        '<a href="#eviscerator-auto-chastise">3. Eviscerator DPS</a>'
        '<a href="#iconic-relic-support">4. Iconic Support</a>'
        '<a href="#curios-summary">Curios &amp; Perks</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
    )

    filter_bar = (
        '<div class="tool-bar filter-bar" data-build-filter>'
        '<div class="tool-field"><label for="build-role">Filter by Role</label>'
        '<select id="build-role">'
        '<option value="all">All 4 Playstyles</option>'
        '<option value="Tank / Havoc Anchor">Tank / Havoc Anchor</option>'
        '<option value="Frontline Bruiser / CC">Frontline Bruiser / CC</option>'
        '<option value="Melee DPS / Boss Shredder">Melee DPS / Boss Shredder</option>'
        '<option value="Team Support / Golden Toughness">Team Support / Golden Toughness</option>'
        "</select></div>"
        '<div class="tool-field"><label for="build-keystone">Filter by Keystone</label>'
        '<select id="build-keystone">'
        '<option value="all">All 3 Keystones</option>'
        '<option value="God Emperor\'s Beacon">God Emperor\'s Beacon</option>'
        '<option value="Auto-Chastise">Auto-Chastise</option>'
        '<option value="Sainted Reliquae">Sainted Reliquae</option>'
        "</select></div>"
        '<button type="button" class="tool-btn secondary" data-build-reset>Reset Filters</button>'
        "</div>"
        f'<p class="tool-count" data-build-count aria-live="polite">Showing {len(builds)} of {len(builds)} verified builds</p>'
        '<p class="answer" data-build-empty hidden>No builds match that role and Keystone combination. Reset filters to view all 4 complete loadouts.</p>'
    )

    sections = []
    for idx, b in enumerate(builds, 1):
        talents_li = "".join(f"<li>{escape(t)}</li>" for t in b["key_talents"])
        loop_li = "".join(f"<li>{escape(s)}</li>" for s in b["loop"])
        mist_li = "".join(f"<li>{escape(ms)}</li>" for ms in b["mistakes"])
        alt_rows = "".join(
            f'<tr><td>{escape(a["missing"])}</td><td><strong>{escape(a["swap"])}</strong></td><td>{escape(a["tradeoff"])}</td></tr>'
            for a in b["alternatives"]
        )
        sections.append(
            f'<section id="{escape(b["id"])}" class="build-card-item" data-role="{escape(b["role"], quote=True)}" data-keystone="{escape(b["keystone"], quote=True)}">'
            f'<h2>{idx}. {escape(b["name"])} ({escape(b["tier"])}-Tier)</h2>'
            f'<p>{escape(b["summary"])}</p>'
            '<div class="loadout">'
            '<div class="loadout-slots">'
            f'<div class="slot-card">{img_tag(b["melee_icon"], alt="")}<div class="slot-info"><span class="slot-label">Primary Melee · Dump {escape(b["melee_dump"])}</span><span class="slot-val">{escape(b["melee"])}</span><span class="slot-note">Blessings: {escape(b["melee_blessings"])}<br>Perks: {escape(b["melee_perks"])}</span></div></div>'
            f'<div class="slot-card">{img_tag(b["ranged_icon"], alt="")}<div class="slot-info"><span class="slot-label">Secondary Ranged</span><span class="slot-val">{escape(b["ranged"])}</span><span class="slot-note">Blessings: {escape(b["ranged_blessings"])}<br>Perks: {escape(b["ranged_perks"])}</span></div></div>'
            f'<div class="slot-card">{img_tag(b["acts"][0]["icon"], alt="")}<div class="slot-info"><span class="slot-label">Primary Act ({b["acts"][0]["cost"]} Faith)</span><span class="slot-val">{escape(b["acts"][0]["name"])}</span><span class="slot-note">Secondary: {escape(b["acts"][1]["name"])} ({b["acts"][1]["cost"]} Faith)</span></div></div>'
            f'<div class="slot-card">{img_tag(b["keystone_icon"], alt="")}<div class="slot-info"><span class="slot-label">Keystone &amp; Aura</span><span class="slot-val">{escape(b["keystone"])}</span><span class="slot-note">Aura: Stirring Rhetoric (+1 Wound &amp; 20% HP regen)</span></div></div>'
            "</div>"
            f'<p class="slot-note"><strong>Curios:</strong> {escape(b["curios"])}</p>'
            "</div>"
            f'<figure class="game-frame">{img_tag(b["frame"], alt=b["frame_alt"])}</figure>'
            '<div class="ds-grid-2">'
            f'<div class="ds-card"><h3>Core Talent Nodes</h3><ul>{talents_li}</ul></div>'
            f'<div class="ds-card"><h3>Combat Rotation</h3><ol class="ds-steps">{loop_li}</ol></div>'
            "</div>"
            "<h3>Substitutions &amp; Alternatives</h3>"
            '<div class="table-wrap"><table class="ds-table"><thead><tr><th>If Missing</th><th>Swap To</th><th>Trade-Off</th></tr></thead>'
            f"<tbody>{alt_rows}</tbody></table></div>"
            f'<h3>Common Mistakes to Avoid</h3><ul>{mist_li}</ul>'
            "</section>"
        )

    curios_sec = (
        '<section id="curios-summary">'
        "<h2>Best Curios &amp; Perks Across All Novitiate Builds</h2>"
        "<p>Patch 1.14.0 updated the Combat Ability Regeneration curio perk to accelerate overall ability regeneration speed, making <strong>+4% Combat Ability Regeneration</strong> a universal pick on all three Curio slots alongside <strong>+20% Gunner Damage Resistance</strong> and <strong>+12% Ally Revive Speed</strong>.</p>"
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/curios-loadout-800.webp", alt="In-game Curio inspection showing Guardian of the Lost Casket at 400 Rating with +20% Maximum Health, +4% Combat Ability Regeneration, +12% Ally Revive Speed, and +20% Damage Resistance vs Gunners")}</figure>'
        '<div class="ds-grid-3">'
        f'<div class="ds-card"><div class="ds-card-head">{img_tag("/assets/darktide-sister/icons/blessings/curio-casket.webp", alt="")}<h3>Health Bruiser</h3></div><p>3x +20% Health (400 Rating). Best with Burning Mace and Shield of Aversion Unshakable Faith so absorbing chip hits refunds Faith safely.</p></div>'
        f'<div class="ds-card"><div class="ds-card-head">{img_tag("/assets/darktide-sister/icons/blessings/shield-warfare.webp", alt="")}<h3>Shield Tank</h3></div><p>1x +3 Stamina (420 Rating) + 2x +20% Health. Adds Stamina Regen on the first Curio to hold block through Crusher patrols.</p></div>'
        f'<div class="ds-card"><div class="ds-card-head">{img_tag("/assets/darktide-sister/icons/blessings/execution.webp", alt="")}<h3>DPS &amp; Support</h3></div><p>2x +17% Toughness + 1x +20% Health. Maximizes Toughness cushions for Auto-Chastise and Icon of Purity Golden Toughness uptime.</p></div>'
        "</div></section>"
    )

    main_html = (
        '<nav class="breadcrumbs" aria-label="Breadcrumb" data-reg></nav>'
        "<h1>Best Darktide Sister Builds (Hotfix 1.14.3)</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])} <span class="patch-pill">{escape(m["patch"])}</span></p>'
        + top_loadout
        + toc
        + filter_bar
        + "".join(sections)
        + curios_sec
        + faq_section(b_faqs)
        + '<section class="related-guides" data-reg></section>'
    )
    ld = breadcrumb_ld([("Darktide Sister", BASE), ("Best Builds", BASE + "best-builds/")])
    html = shell(
        BASE + "best-builds/",
        "Best Darktide Sister Builds: Shield, Mace & Eviscerator",
        "All 4 Havoc 40 & Auric Darktide Sisters Novitiate builds for Hotfix 1.14.3: Sword & Shield tank, Burning Mace, Eviscerator, and Relic Support.",
        main_html,
        "/assets/darktide-sister/frames/shield-loadout-800.webp",
        fmt="build",
        tools=True,
        extra_ld=ld,
    )
    return html, [f["q"] for f in b_faqs]


def build_weapons(data):
    m = data["meta"]
    weapons = data["weapons"]
    shared = data["shared_weapons_summary"]
    w_faqs = [
        {
            "q": "What are the best Sisters Novitiate weapons in Patch 1.14.3?",
            "a": "Meltagun (Kantrael Mk Ib) and Penitent Eviscerator (Gloriana Mk III) lead S-Tier for raw elite/boss damage, while Novitiate Blade and Shield (Hallowed Mk Ia / Mk IIb) is S-Tier for Havoc 40 tanking after Hotfix 1.14.3 doubled its Light Vanguard Flak multiplier from 0.3 to 0.6.",
        },
        {
            "q": "What are the best dump stats for Novitiate weapons?",
            "a": "Dump Defences to 60% on Mace of the Righteous and Novitiate Blade and Shield, dump Mobility to 60% on Penitent Eviscerator and Banisher Mk VII Stakethrower, and dump Stability on the Meltagun while keeping Damage and Penetration/Reload at 80%.",
        },
        {
            "q": "Which Blessings are mandatory on the Meltagun?",
            "a": "Run Overwhelming Fire (+4% Strength per 25 single-target beam ticks, maxing +20% almost instantly on bosses) paired with Quickflame (+30% Reload Speed when empty) to fix its slow reload.",
        },
    ]

    s_chips = []
    a_chips = []
    for w in weapons:
        chip = (
            f'<a class="tier-chip" href="#weapon-{escape(w["id"])}">'
            f'{img_tag(w["icon"], alt="", eager=True)}'
            f'<span>{escape(w["name"])}</span></a>'
        )
        if w["tier"] == "S":
            s_chips.append(chip)
        else:
            a_chips.append(chip)

    tier_grid = (
        '<p class="answer"><strong>Hotfix 1.14.3 · Community-Reported Rankings · Ranked for Auric Damnation &amp; Havoc 40.</strong> '
        'Rankings combine high-difficulty endgame runs and official Patch 1.14.3 damage adjustments. Click any weapon chip to jump straight to its dump stat, combos, and full Blessing list.</p>'
        '<div class="tier-grid">'
        '<div class="tier-row"><div class="tier-badge s">S</div><div class="tier-items">' + "".join(s_chips) + "</div></div>"
        '<div class="tier-row"><div class="tier-badge a">A</div><div class="tier-items">' + "".join(a_chips) + "</div></div>"
        "</div>"
    )

    filter_bar = (
        '<div class="tool-bar filter-bar" data-weapon-filter>'
        '<div class="tool-field"><label for="weapon-search">Search Weapons or Blessings</label>'
        '<input id="weapon-search" type="search" placeholder="e.g. Meltagun, Rampage, Flak, Faith"></div>'
        '<div class="tool-field"><label for="weapon-slot">Slot</label>'
        '<select id="weapon-slot" data-filter-key="slot">'
        '<option value="all">All Slots</option>'
        '<option value="Melee">Melee (4)</option>'
        '<option value="Ranged">Ranged (3)</option>'
        "</select></div>"
        '<div class="tool-field"><label for="weapon-tier">Tier</label>'
        '<select id="weapon-tier" data-filter-key="tier">'
        '<option value="all">All Tiers</option>'
        '<option value="S">S-Tier</option>'
        '<option value="A">A-Tier</option>'
        "</select></div>"
        '<div class="tool-field"><label for="weapon-faith">Faith Special</label>'
        '<select id="weapon-faith" data-filter-key="faith">'
        '<option value="all">Any Special</option>'
        '<option value="yes">Uses Faith</option>'
        '<option value="no">No Faith Cost</option>'
        "</select></div>"
        '<button type="button" class="tool-btn secondary" data-filter-reset>Reset</button>'
        "</div>"
        f'<p class="tool-count" data-weapon-count aria-live="polite">Showing {len(weapons)} of {len(weapons)} entries</p>'
    )

    rows_html = []
    profiles_html = []
    for w in weapons:
        faith_str = "yes" if w["uses_faith"] else "no"
        faith_label = "Spends Faith" if w["uses_faith"] else "No Faith cost"
        rows_html.append(
            f'<tr id="weapon-{escape(w["id"])}" class="weapon-row" '
            f'data-slot="{escape(w["slot"], quote=True)}" data-tier="{escape(w["tier"], quote=True)}" data-faith="{faith_str}">'
            f'<td><div class="entity-cell">{img_tag(w["icon"], alt="")}'
            f'<div><a href="#profile-{escape(w["id"])}">{escape(w["name"])}</a><br><span class="slot-note">{escape(w["role"])}</span></div></div></td>'
            f'<td><span class="tag-badge tier-{w["tier"].lower()}">{escape(w["tier"])}</span></td>'
            f'<td>{escape(w["slot"])}<br><span class="slot-note">{faith_label}</span></td>'
            f'<td>{escape(w["dump_stat"])}</td>'
            f'<td>{" · ".join(escape(b) for b in w["best_blessings"])}</td>'
            f'<td>{escape(w["best_perks"])}</td>'
            "</tr>"
        )
        all_b_li = "".join(f"<li>{escape(b)}</li>" for b in w["all_blessings"])
        profiles_html.append(
            f'<article id="profile-{escape(w["id"])}" class="ds-card">'
            f'<div class="ds-card-head">{img_tag(w["icon"], alt="")}'
            f'<div><h3>{escape(w["name"])}</h3><span class="slot-note">{escape(w["slot"])} · {escape(w["unlock_level"])} · Tier {escape(w["tier"])}</span></div></div>'
            f'<p>{escape(w["official_notes"])}</p>'
            f'<p><strong>Horde Combo:</strong> {escape(w["horde_combo"])}</p>'
            f'<p><strong>Single-Target Combo:</strong> {escape(w["single_combo"])}</p>'
            f'<p><strong>Recommended Perks:</strong> {escape(w["best_perks"])}</p>'
            f'<details><summary style="cursor:pointer;color:var(--ds-gold-bright);font-weight:700;">All {len(w["all_blessings"])} Official Blessings</summary><ul>{all_b_li}</ul></details>'
            "</article>"
        )

    table_html = (
        '<section id="weapon-table">'
        f"<h2>All {len(weapons)} Core Weapons: Dump Stats, Blessings &amp; Perks</h2>"
        + filter_bar
        + '<div class="table-wrap"><table class="ds-table">'
        "<thead><tr><th>Weapon</th><th>Tier</th><th>Slot</th><th>Dump Stat</th><th>Best Blessings</th><th>Best Perks</th></tr></thead>"
        "<tbody>"
        + "".join(rows_html)
        + '<tr data-weapon-empty hidden><td colspan="6">No weapons match your current filter. Click Reset to view all 7 core weapons.</td></tr>'
        "</tbody></table></div></section>"
    )

    frames_html = (
        '<section id="in-game-stats">'
        "<h2>In-Game Power 500 Stat &amp; Damage Inspections</h2>"
        "<p>Power 500 weapon inspections below show Penitent Eviscerator Mk III base Heavy damage (282 Unarmoured / 334 Flak / 172 Carapace), Banisher Mk VII Stakethrower 743 base damage with 60% Mobility dump, and the Novitiate Blade Psykanium Flak test after Hotfix 1.14.3 raised Light Vanguard first-target Flak modifier from 0.3 to 0.6.</p>"
        '<div class="ds-grid-2">'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/eviscerator-inspect-800.webp", alt="Penitent Eviscerator Gloriana Mk III Power 500 inspection showing Heavy Attack 282 and Flak, Carapace, and Unyielding damage table")}</figure>'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/stakethrower-loadout-800.webp", alt="Banisher Mk VII Stakethrower Power 500 loadout showing 743 damage, 16/64 ammo, Mobility 60 dump stat, Puncture, and Surgical")}</figure>'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/novitiate-blade-inspect-800.webp", alt="First-person inspection of the Novitiate Blade showing the fleur-de-lis crossguard in the Psykanium")}</figure>'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/blade-flak-combat-800.webp", alt="Psykanium Flak Armoured melee damage test hitting a Scab enemy")}</figure>'
        "</div></section>"
    )

    profiles_sec = (
        '<section id="weapon-profiles">'
        "<h2>Official Combos &amp; Full Blessing Pools</h2>"
        '<div class="ds-grid-2">' + "".join(profiles_html) + "</div>"
        "</section>"
    )

    shared_sec = (
        '<section id="shared-arsenal">'
        "<h2>Shared Weapons &amp; Why Bolters Are Restricted</h2>"
        f'<p>{escape(shared["restricted_note"])}</p>'
        '<div class="ds-grid-2">'
        f'<div class="ds-card"><h3>Shared Melee ({len(shared["melee"])})</h3><p>{escape(", ".join(shared["melee"]))}</p></div>'
        f'<div class="ds-card"><h3>Shared Ranged ({len(shared["ranged"])})</h3><p>{escape(", ".join(shared["ranged"]))}</p></div>'
        "</div></section>"
    )

    main_html = (
        '<nav class="breadcrumbs" aria-label="Breadcrumb" data-reg></nav>'
        "<h1>Darktide Sister Weapons Tier List &amp; Blessings</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])} <span class="patch-pill">{escape(m["patch"])}</span></p>'
        + tier_grid
        + table_html
        + frames_html
        + profiles_sec
        + shared_sec
        + faq_section(w_faqs)
        + '<section class="related-guides" data-reg></section>'
    )
    ld = breadcrumb_ld([("Darktide Sister", BASE), ("Weapons Tier List", BASE + "weapons-tier-list/")])
    html = shell(
        BASE + "weapons-tier-list/",
        "Darktide Sister Weapons Tier List: Dump Stats & Blessings",
        "Hotfix 1.14.3 Darktide Sisters Novitiate weapons tier list, dump stats, combos, and full Blessing tables for all 6 exclusive weapons plus Meltagun.",
        main_html,
        "/assets/darktide-sister/frames/eviscerator-inspect-800.webp",
        fmt="tier",
        tools=True,
        extra_ld=ld,
    )
    return html, [f["q"] for f in w_faqs]


def build_acts_and_talents(data):
    m = data["meta"]
    acts = data["acts_of_faith"]
    doctrines = data["doctrines"]
    keystones = data["keystones"]
    aura = data["aura"]
    a_faqs = [
        {
            "q": "Can I change my Sisters Novitiate Doctrine after character creation?",
            "a": "Your Doctrine only sets which two Acts of Faith are pre-slotted at Level 1. You can freely unequip or swap to any of the six Acts of Faith in the talent tree immediately with zero penalty.",
        },
        {
            "q": "Does Icon of Purity work through walls?",
            "a": "No. Icon of Purity has unlimited distance, but you and allies only receive +10 Toughness every 1.2s (up to +100 Golden Toughness) while maintaining direct line of sight to the planted banner.",
        },
        {
            "q": "Why did my Faith stop regenerating with Auto-Chastise?",
            "a": "Auto-Chastise explicitly stops Faith generation while you are wielding a ranged weapon. Swap back to your melee weapon immediately after firing your Meltagun or Stakethrower.",
        },
    ]

    # F4 Database top: brief 2-sentence answer + filter bar + full 6 Acts table
    answer_box = (
        '<div class="answer">'
        '<p>Sisters Novitiate replace Combat Abilities and Blitzes with a <strong>100-Faith pool</strong> (1 Faith/s base regen) and equip any <strong>0 to 2 of 6 Acts of Faith</strong>. '
        'Pair <strong>Shield of Aversion (65) + Icon of Purity (100)</strong> for Havoc tanking, or <strong>Neural Whip (20) + Sanctification Grenade (35)</strong> for aggressive melee builds.</p>'
        "</div>"
    )

    filter_bar = (
        '<div class="tool-bar filter-bar" data-act-filter>'
        '<div class="tool-field"><label for="act-search">Search Acts of Faith</label>'
        '<input id="act-search" type="search" placeholder="e.g. Unkillable, Sanctification, revive, 65"></div>'
        '<div class="tool-field"><label for="act-tier">Faith Cost Tier</label>'
        '<select id="act-tier" data-filter-key="costband">'
        '<option value="all">All 6 Acts (20–100 Faith)</option>'
        '<option value="low">Low Cost (20–35 Faith)</option>'
        '<option value="mid">Mid Cost (50–65 Faith)</option>'
        '<option value="high">High Cost (75–100 Faith)</option>'
        "</select></div>"
        '<div class="tool-field"><label for="act-sort">Sort Acts</label>'
        '<select id="act-sort" data-sort-select>'
        '<option value="cost-asc">Faith Cost: Low to High</option>'
        '<option value="cost-desc">Faith Cost: High to Low</option>'
        '<option value="name-asc">Name: A to Z</option>'
        "</select></div>"
        '<button type="button" class="tool-btn secondary" data-filter-reset>Reset</button>'
        "</div>"
        f'<p class="tool-count" data-act-count aria-live="polite">Showing {len(acts)} of {len(acts)} entries</p>'
    )

    act_rows = []
    act_opts = []
    for a in acts:
        band = "low" if a["cost"] <= 35 else ("mid" if a["cost"] <= 65 else "high")
        act_rows.append(
            f'<tr id="act-{escape(a["id"])}" class="act-row" data-costband="{band}" data-cost="{a["cost"]}" data-name="{escape(a["name"], quote=True)}">'
            f'<td><div class="entity-cell">{img_tag(a["icon"], alt="", eager=True)}'
            f'<div><strong>{escape(a["name"])}</strong><br><span class="slot-note">{escape(a["role"])}</span></div></div></td>'
            f'<td><span class="tag-badge faith-cost">{a["cost"]} Faith</span></td>'
            f'<td>{escape(a["duration"])}</td>'
            f'<td>{escape(a["summary"])}</td>'
            f'<td>{escape(a["upgrades"])}</td>'
            "</tr>"
        )
        act_opts.append(
            f'<option value="{escape(a["id"])}" data-name="{escape(a["name"], quote=True)}" data-cost="{a["cost"]}">'
            f'{escape(a["name"])} ({a["cost"]} Faith)</option>'
        )

    acts_table = (
        '<div class="table-wrap"><table class="ds-table">'
        "<thead><tr><th>Act of Faith</th><th>Cost</th><th>Duration</th><th>Core Effect</th><th>Key Subnode Upgrades</th></tr></thead>"
        "<tbody>"
        + "".join(act_rows)
        + '<tr data-act-empty hidden><td colspan="5">No Acts of Faith match your filter. Click Reset to show all 6 Acts.</td></tr>'
        "</tbody></table></div>"
    )

    none_opt = '<option value="none" data-name="None (Empty Slot)" data-cost="0">None (Empty Slot — 0 Faith)</option>'
    opts_primary = none_opt + "".join(act_opts).replace('value="shield-of-aversion"', 'value="shield-of-aversion" selected')
    opts_secondary = none_opt + "".join(act_opts).replace('value="sanctification-grenade"', 'value="sanctification-grenade" selected')
    calc_html = (
        '<section id="faith-calculator">'
        "<h2>Dual-Slot Faith Economy Calculator</h2>"
        '<p>Pick 0, 1, or 2 distinct Acts of Faith below to check exact costs against your 100 or 150 Faith cap (all 6 Acts radiate around the stained-glass rose window shown below).</p>'
        '<div class="faith-calc" data-faith-calc>'
        '<div class="tool-bar" style="margin:0;border:none;padding:0;background:transparent;">'
        f'<div class="tool-field"><label for="faith-primary">Primary Act (Combat Ability Key)</label><select id="faith-primary">{opts_primary}</select></div>'
        f'<div class="tool-field"><label for="faith-secondary">Secondary Act (Blitz Key)</label><select id="faith-secondary">{opts_secondary}</select></div>'
        "</div>"
        '<div style="display:flex;flex-wrap:wrap;gap:18px;margin-top:12px;">'
        '<label style="display:inline-flex;align-items:center;gap:8px;cursor:pointer;"><input type="checkbox" id="faith-pool-boost"> Path of the Reliquarius (+50 Max Faith &rarr; 150)</label>'
        '<label style="display:inline-flex;align-items:center;gap:8px;cursor:pointer;"><input type="checkbox" id="faith-cost-cut" checked> Miraculous Resilience (-15% Faith Cost)</label>'
        "</div>"
        '<div class="faith-result" data-faith-output aria-live="polite">Loading Faith calculation...</div>'
        "</div>"
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/acts-rose-window-shield-800.webp", alt="Sisters Novitiate stained-glass rose window displaying all 6 Acts of Faith with Shield of Aversion tooltip (75% less damage, Unkillable 5s, 65 Faith)")}</figure>'
        "</section>"
    )

    # Doctrines
    doc_cards = []
    for d in doctrines:
        doc_cards.append(
            '<article class="ds-card">'
            f'<h3>{escape(d["name"])}</h3>'
            f'<p><strong>Starting Acts:</strong> {escape(d["starting_acts"])}</p>'
            f'<p>{escape(d["focus"])}</p>'
            f'<p><strong>Verdict:</strong> {escape(d["verdict"])}</p>'
            "</article>"
        )
    doctrines_sec = (
        '<section id="doctrines">'
        "<h2>Best Doctrine to Pick (Exactor vs Reliquarius vs Hospitalier)</h2>"
        "<p>Doctrines only choose your starting template at Level 1 and never lock your tree. Pick <strong>Exactor</strong> for solo leveling, <strong>Reliquarius</strong> for premade squads, or <strong>Hospitalier</strong> for pure clutch revives.</p>"
        '<div class="ds-grid-3">' + "".join(doc_cards) + "</div>"
        "</section>"
    )

    # Keystones
    ks_cards = []
    for k in keystones:
        ks_cards.append(
            '<article class="ds-card">'
            f'<div class="ds-card-head">{img_tag(k["icon"], alt="")}<div><h3>{escape(k["name"])}</h3><span class="slot-note">{escape(k["branch"])}</span></div></div>'
            f'<p><strong>Trigger:</strong> {escape(k["trigger"])}</p>'
            f'<p>{escape(k["effect"])}</p>'
            f'<p><strong>Key Rule:</strong> {escape(k["tradeoff"])}</p>'
            "</article>"
        )
    keystones_sec = (
        '<section id="keystones">'
        "<h2>All 3 Keystones &amp; Talent Tree Routing</h2>"
        "<p>Unlike other Darktide classes, Sisters Novitiate Keystones sit higher in the talent tree so your build archetype comes online earlier during leveling.</p>"
        '<div class="ds-grid-3">' + "".join(ks_cards) + "</div>"
        '<div class="ds-grid-2">'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/talents-beacon-tree-800.webp", alt="Sisters Novitiate center talent branch showing God Emperor Beacon keystone and Lethal Proximity (+15% Ranged and +10% Melee within 12.5m)")}</figure>'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/talents-autochastise-tree-800.webp", alt="Sisters Novitiate right talent branch showing Auto-Chastise keystone and Catechism of Repulsion (5% Toughness on kill at >=8 stacks)")}</figure>'
        "</div></section>"
    )

    # Aura + Sanctification
    sanct_sec = (
        '<section id="sanctification">'
        "<h2>Stirring Rhetoric Aura &amp; Sanctification DoT Rules</h2>"
        '<div class="ds-grid-2">'
        '<div class="ds-card">'
        f'<div class="ds-card-head">{img_tag(aura["icon"], alt="")}<h3>Default Aura: {escape(aura["name"])}</h3></div>'
        f'<p>{escape(aura["effect"])}</p>'
        "<p>Sisters Novitiate only have this single universal Aura so squads always know they get +1 Wound and 20% damage recovery.</p>"
        "</div>"
        '<div class="ds-card">'
        f'<div class="ds-card-head">{img_tag("/assets/darktide-sister/icons/acts/sanctification-grenade.webp", alt="")}<h3>Sanctification (Unique DoT)</h3></div>'
        "<p>Deals <strong>2.5% of the target's current HP per second</strong> (capped at <strong>200 damage per tick</strong>) and stacks up to <strong>20 times</strong> to extend duration. Because it scales off current health, it melts full-HP Crushers and Monstrosities fast while leaving low-HP chaff for melee finishes.</p>"
        "<p><strong>Counts as Burning:</strong> Sanctified enemies trigger every Burn-dependent talent on both the Novitiate and allied Zealots (such as Purifying Hatred).</p>"
        "</div></div></section>"
    )

    main_html = (
        '<nav class="breadcrumbs" aria-label="Breadcrumb" data-reg></nav>'
        "<h1>Darktide Sister Acts of Faith, Doctrines &amp; Keystones</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])} <span class="patch-pill">{escape(m["patch"])}</span></p>'
        + answer_box
        + filter_bar
        + acts_table
        + calc_html
        + doctrines_sec
        + keystones_sec
        + sanct_sec
        + faq_section(a_faqs)
        + '<section class="related-guides" data-reg></section>'
    )
    ld = breadcrumb_ld([("Darktide Sister", BASE), ("Acts of Faith & Talents", BASE + "acts-of-faith-talents/")])
    html = shell(
        BASE + "acts-of-faith-talents/",
        "Darktide Sister Acts of Faith, Doctrines & Talent Keystones",
        "All 6 Darktide Sisters Novitiate Acts of Faith (20–100 Faith), dual-slot calculator, 3 Doctrines, 3 Keystones, and Sanctification rules.",
        main_html,
        "/assets/darktide-sister/frames/acts-rose-window-shield-800.webp",
        fmt="database",
        tools=True,
        extra_ld=ld,
    )
    return html, [f["q"] for f in a_faqs]


def build_leveling(data):
    m = data["meta"]
    stages = data["leveling_stages"]
    pers = data["personalities"]
    l_faqs = [
        {
            "q": "What is the fastest way to level a Sister Novitiate to 30?",
            "a": "Skip the base campaign if prompted, filter the Mission Board for Battle for Tertium missions (community-reported ~75% to 80% bonus XP), step up difficulties as soon as they unlock, and roll +10% XP on your Curio slots at Levels 8, 16, and 24.",
        },
        {
            "q": "What level does the Sister Novitiate unlock the Meltagun?",
            "a": "Sisters Novitiate unlock the Kantrael Mk Ib Meltagun at Trust Level 18, seven levels earlier than the Veteran's Level 25 unlock.",
        },
        {
            "q": "Do Sisters Novitiate personalities affect gameplay or stats?",
            "a": "No. The Saint, The Soldier, The Martyr, and The Survivor only change your voice actress, combat callouts, and squad banter with other Darktide classes.",
        },
    ]

    first_30 = (
        '<div class="answer">'
        "<p><strong>First 30 Minutes on Sisters Novitiate:</strong></p>"
        '<ol class="ds-steps">'
        "<li><strong>Pick Exactor Doctrine:</strong> starts with 20-Faith Whip + 35-Faith Grenade (swap freely at Lv 1).</li>"
        "<li><strong>Voices &amp; Body:</strong> all 4 personalities and the muscular frame are cosmetic only.</li>"
        "<li><strong>Battle for Tertium XP:</strong> skip tutorial if prompted and run campaign-filter runs (community-reported ~75&ndash;80% bonus XP).</li>"
        "<li><strong>+10% XP Curios:</strong> slot at Trust Levels <strong>8, 16, and 24</strong>.</li>"
        "<li><strong>Early Keystone:</strong> rush <strong>God Emperor's Beacon</strong> + <strong>Hardened Warrior</strong>.</li>"
        "<li><strong>Level 18 Meltagun:</strong> unlock Meltagun, then sacrifice green Brunt bases at Hadron for Mastery.</li>"
        "</ol></div>"
    )

    stage_rows = "".join(
        "<tr>"
        f'<td><strong>{escape(s["stage"])}</strong></td>'
        f'<td>{escape(s["weapons"])}</td>'
        f'<td>{escape(s["acts"])}</td>'
        f'<td>{escape(s["priorities"])}</td>'
        "</tr>"
        for s in stages
    )

    pers_rows = "".join(
        "<tr>"
        f'<td><strong>{escape(p["name"])}</strong></td>'
        f'<td>{escape(p["actor"])}</td>'
        f'<td>{escape(p["tone"])}</td>'
        f'<td>{escape(p["lore"])}</td>'
        "</tr>"
        for p in pers
    )

    main_html = (
        '<nav class="breadcrumbs" aria-label="Breadcrumb" data-reg></nav>'
        "<h1>Darktide Sister Leveling Guide (1&ndash;30) &amp; Character Creation</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])} <span class="patch-pill">{escape(m["patch"])}</span></p>'
        + first_30
        + '<section id="stages">'
        "<h2>Level 1&ndash;30 Progression &amp; Weapon Milestones</h2>"
        '<div class="table-wrap"><table class="ds-table">'
        "<thead><tr><th>Level Band</th><th>Recommended Weapons</th><th>Acts of Faith</th><th>Key Priorities</th></tr></thead>"
        f"<tbody>{stage_rows}</tbody></table></div>"
        '<div class="ds-grid-2">'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/eviscerator-loadout-800.webp", alt="Level 30 Sister Novitiate loadout screen featuring Power 500 Penitent Eviscerator Mk III and Stakethrower Mk VII")}</figure>'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/mace-burn-test-800.webp", alt="Mace of the Righteous testing in the Psykanium showing the three-segment Ardour flame arc around the crosshair")}</figure>'
        "</div></section>"
        '<section id="early-picks">'
        "<h2>Early Talents to Grab vs Traps to Avoid</h2>"
        '<div class="ds-grid-2">'
        '<div class="ds-card">'
        f'<div class="ds-card-head">{img_tag("/assets/darktide-sister/icons/keystones/god-emperors-beacon.webp", alt="")}<h3>Grab Early (Lv 1&ndash;18)</h3></div>'
        "<ul>"
        "<li><strong>Strength in Congregation:</strong> Steady Coherency Toughness regen for you and teammates right out of the gate.</li>"
        "<li><strong>Hardened Warrior:</strong> Scales Toughness DR with Faith and restores Toughness every time you spend &ge;10 Faith.</li>"
        "<li><strong>Miraculous Resilience:</strong> Cuts all Faith costs by 15% and converts lethal hits into a 100%-Faith survival window.</li>"
        "</ul></div>"
        '<div class="ds-card">'
        f'<div class="ds-card-head">{img_tag("/assets/darktide-sister/icons/keystones/auto-chastise.webp", alt="")}<h3>Avoid Early</h3></div>'
        "<ul>"
        "<li><strong>Double-slotting 100 + 75 Faith Acts at Level 1:</strong> Without Faith regen nodes or Path of the Reliquarius, you will sit empty for 75&ndash;100 seconds.</li>"
        "<li><strong>Running Auto-Chastise while gun-focusing:</strong> Faith generation stops while wielding a ranged weapon.</li>"
        "<li><strong>Ignoring Heavy attack chains:</strong> Most Novitiate melee weapons get their best cleave, stagger, and auto-block frames on Heavy swings.</li>"
        "</ul></div></div></section>"
        '<section id="personalities">'
        "<h2>All 4 Sisters Novitiate Personalities &amp; Voice Actors</h2>"
        "<p>Character creation includes two female body frames (standard and a new muscular Sororitas build), unique faces, hairstyles, and tattoos, plus four selectable personalities (the prologue Sister Superior is voiced by Marta Svetek):</p>"
        '<div class="table-wrap"><table class="ds-table">'
        "<thead><tr><th>Personality</th><th>Official Voice Actor</th><th>Combat Tone</th><th>Background</th></tr></thead>"
        f"<tbody>{pers_rows}</tbody></table></div>"
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/curios-loadout-800.webp", alt="Three 400 Rating Curios equipped on a Level 30 Sister Novitiate with +20% Maximum Health, +4% Ability Regen, +12% Revive Speed, and +20% Gunner DR")}</figure>'
        "</section>"
        + faq_section(l_faqs)
        + '<section class="related-guides" data-reg></section>'
    )
    ld = breadcrumb_ld([("Darktide Sister", BASE), ("Leveling Guide", BASE + "leveling-guide/")])
    html = shell(
        BASE + "leveling-guide/",
        "Darktide Sister Leveling Guide (1–30), Doctrines & Voices",
        "Fast 1–30 Darktide Sisters Novitiate leveling build, Battle for Tertium XP route, Meltagun Level 18 unlock, Doctrine pick, and all 4 voice actors.",
        main_html,
        "/assets/darktide-sister/frames/eviscerator-loadout-800.webp",
        fmt="beginner",
        tools=False,
        extra_ld=ld,
    )
    return html, [f["q"] for f in l_faqs]


def build_crash_fix(data):
    m = data["meta"]
    symptoms = data["crash_symptoms"]
    f_faqs = [
        {
            "q": "Is the Nvidia RTX 5000 Sisters Novitiate crash fixed?",
            "a": "Yes. Fatshark patched the Nvidia RTX 5000 shader crash in Hotfix 1.14.1 (December 8, 2026), shipped a tentative Icon of Purity client crash fix in Hotfix 1.14.2, and fixed the Sanctification Grenade crash in Hotfix 1.14.3. Update your client and verify game files if crashes persist.",
        },
        {
            "q": "Why does Darktide still freeze or timeout on AMD RX 7000 GPUs?",
            "a": "Fatshark's Hotfix 1.14.3 Known Issues confirm an AMD driver timeout affecting RX 7000-series GPUs starting with Adrenalin 26.10.1 and still present in subsequent releases (26.11.2 was the latest noted at Hotfix 1.14.3). Affected RX 7000 users are officially advised to roll back to AMD driver 26.8.1.",
        },
        {
            "q": "Do I need to delete my mods to play Sisters Novitiate?",
            "a": "Disable all mods first via toggle_darktide_mods.bat. Outdated Darktide Mod Framework (dmf) and custom HUD mods frequently crash the 8th class Faith meter until updated for Patch 1.14.",
        },
    ]

    quick_fix = (
        '<div class="answer">'
        "<p><strong>Fastest 4-Step Crash Fix (Hotfix 1.14.3):</strong></p>"
        '<ol class="ds-steps">'
        "<li><strong>Patch to 1.14.3+ &amp; Verify Files:</strong> Steam &rarr; Properties &rarr; Installed Files &rarr; Verify (applies confirmed RTX 5000, Meltagun, Expert Duellist, and Sanctification Grenade fixes, plus 1.14.2's tentative Icon of Purity fix).</li>"
        "<li><strong>Disable Outdated Mods:</strong> run <code>toggle_darktide_mods.bat</code> and update <em>dmf</em> / Mod Loader for Patch 1.14.</li>"
        "<li><strong>Community RTX 50-Series Workaround:</strong> if DXGI shader crashes persist on an unpatched cache, enable <strong>Settings &rarr; Interface &rarr; Show Faith Bar at Crosshair</strong>.</li>"
        "<li><strong>AMD RX 7000 Timeout Workaround (affected users):</strong> roll back Adrenalin 26.10.1+ (latest 26.11.2 at 1.14.3 launch) to driver <strong>26.8.1</strong>.</li>"
        "</ol></div>"
    )

    sym_rows = "".join(
        "<tr>"
        f'<td><strong>{escape(s["symptom"])}</strong></td>'
        f'<td>{escape(s["cause"])}</td>'
        f'<td><span class="tag-badge">{escape(s["status"])}</span></td>'
        f'<td>{escape(s["fix"])}</td>'
        "</tr>"
        for s in symptoms
    )

    main_html = (
        '<nav class="breadcrumbs" aria-label="Breadcrumb" data-reg></nav>'
        "<h1>Darktide Sister Novitiate Crash Fix &amp; Hotfix 1.14.3</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])} <span class="patch-pill">{escape(m["patch"])}</span></p>'
        + quick_fix
        + '<section id="symptoms">'
        "<h2>Crash Symptoms, Causes &amp; Exact Fixes</h2>"
        '<div class="table-wrap"><table class="ds-table">'
        "<thead><tr><th>Symptom</th><th>Cause</th><th>Patch Status</th><th>Fix</th></tr></thead>"
        f"<tbody>{sym_rows}</tbody></table></div>"
        "</section>"
        '<section id="hotfix-log">'
        "<h2>Hotfix 1.14.1&ndash;1.14.3 Sisters Novitiate Summary</h2>"
        '<div class="ds-grid-3">'
        '<div class="ds-card"><h3>Hotfix 1.14.3 (Dec 15)</h3><ul>'
        "<li>Doubled Light Vanguard 1st-target Flak modifier (0.3 &rarr; 0.6) on Novitiate Blade &amp; Blade and Shield.</li>"
        "<li>Fixed crash when throwing Sanctification Grenade.</li>"
        "<li>Fixed Blight Mark Life Steal crash and removed Aura of Rotflies from the Blight Mark pool.</li>"
        "</ul></div>"
        '<div class="ds-card"><h3>Hotfix 1.14.2 (Dec 10)</h3><ul>'
        "<li>Fixed crash when equipping the Expert Duellist Novitiate talent.</li>"
        "<li>Shipped tentative fix for Icon of Purity client crash.</li>"
        "<li>Fixed crash while loading into a mission inside the Valkyrie.</li>"
        "</ul></div>"
        '<div class="ds-card"><h3>Hotfix 1.14.1 (Dec 8)</h3><ul>'
        "<li>Fixed Nvidia RTX 5000 shader crash on Sisters Novitiate.</li>"
        "<li>Fixed Meltagun firing crash and Stakethrower zoom rapid-fire exploit.</li>"
        "<li>Fixed Uncorruptable talent healing past the current wound.</li>"
        "</ul></div></div>"
        "<p>If an older talent preset still crashes after patching, reset your Sisters Novitiate tree on the Talents screen and re-pick your Acts cleanly, and test vanilla HUD with <code>dmf</code> disabled before re-enabling custom HUD overlays.</p>"
        '<div class="ds-grid-2">'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/acts-rose-window-shield-800.webp", alt="Sisters Novitiate stained-glass Acts of Faith talent screen displaying the Shield of Aversion 65-Faith tooltip and Deactivate prompt")}</figure>'
        f'<figure class="game-frame">{img_tag("/assets/darktide-sister/frames/eviscerator-havoc40-800.webp", alt="Havoc 40 mission frame showing Penitent Eviscerator melee combat against a Chaos Spawn with in-mission HUD indicators visible")}</figure>'
        "</div>"
        '<p>Still crashing on an unmodded Hotfix 1.14.3 client? Check the official <a href="https://store.steampowered.com/news/app/1361210" target="_blank" rel="noopener noreferrer">Darktide Steam Patch News</a> or file a crash log via Fatshark Support.</p>'
        "</section>"
        + faq_section(f_faqs)
        + '<section class="related-guides" data-reg></section>'
    )
    ld = breadcrumb_ld([("Darktide Sister", BASE), ("Crash Fix", BASE + "crash-fix/")])
    html = shell(
        BASE + "crash-fix/",
        "Darktide Sister Novitiate Crash Fix & Hotfix 1.14.3 Notes",
        "Fix Darktide Sisters Novitiate crashes in Hotfix 1.14.3: Nvidia RTX 5000 fix, AMD RX 7000 26.8.1 driver rollback, Sanctification & mod steps.",
        main_html,
        "/assets/darktide-sister/frames/acts-rose-window-shield-800.webp",
        fmt="fix",
        tools=False,
        extra_ld=ld,
    )
    return html, [f["q"] for f in f_faqs]


def build_trust_and_404(data, email):
    m = data["meta"]

    about_main = (
        "<h1>About This Darktide Sister Novitiate Guide</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])} <span class="patch-pill">{escape(m["patch"])}</span></p>'
        '<div class="answer">'
        "<p><strong>Darktide Sister on Megabonk.org</strong> is an unofficial fan-made build, weapon, and mechanics reference for the <em>Sisters Novitiate</em> class DLC in <em>Warhammer 40,000: Darktide</em>. We are not affiliated with, endorsed by, or connected to Fatshark or Games Workshop.</p>"
        "</div>"
        "<h2>How Data Is Verified</h2>"
        "<p>Official mechanics — Act of Faith costs, Keystone formulas, Stirring Rhetoric aura, weapon combos, Blessing ranges, and hotfix notes — are verified directly against Fatshark's Patch 1.14.0&ndash;1.14.3 Steam announcements and store listings; where an in-game Tier IV tooltip wording differs from the launch announcement (such as Rampage's Strength vs. Damage text), both wordings are documented on the Weapons page. Weapon tier rankings, Havoc 40 build setups, and XP speed-leveling tips are community-reported recommendations clearly separated from official mechanical numbers.</p>"
        "<h2>Coverage Scope</h2>"
        "<ul>"
        "<li><strong>Builds:</strong> 4 complete endgame setups (Shield Tank, Burning Mace, Eviscerator Auto-Chastise, Iconic Relic Support).</li>"
        "<li><strong>Weapons:</strong> All 6 Novitiate-exclusive weapons plus the free Patch 1.14.0 Meltagun, dump stats, and full Blessing tables.</li>"
        "<li><strong>Faith &amp; Leveling:</strong> All 6 Acts of Faith, dual-slot Faith calculator, 3 Doctrines, 3 Keystones, 4 voice personalities, and 1&ndash;30 XP route.</li>"
        "<li><strong>Troubleshooting:</strong> Hotfix 1.14.1&ndash;1.14.3 crash fixes and active GPU driver workarounds.</li>"
        "</ul>"
        "<h2>Corrections &amp; Updates</h2>"
        f'<p>Spotted an outdated Blessing number or a newly patched hotfix? Send corrections via our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>'
    )
    about_html = shell(
        BASE + "about/",
        "About This Darktide Sister Novitiate Guide",
        "Editorial scope, Patch 1.14.3 verification standards, and unofficial fan disclaimer for the Darktide Sisters Novitiate section on Megabonk.org.",
        about_main,
        "/assets/darktide-sister/promo/hero-sister-800.webp",
        trust=True,
    )

    contact_main = (
        "<h1>Contact &amp; Corrections for Darktide Sister Guides</h1>"
        f'<p class="byline">Megabonk.org · Updated {escape(m["updated_display"])}</p>'
        '<div class="answer">'
        f'<p>Reach the editorial team at <a href="mailto:{escape(email)}">{escape(email)}</a>. Please include the page URL and patch number (for example, <strong>{escape(m["patch"])}</strong>) so we can verify and update numbers quickly.</p>'
        "</div>"
        "<h2>Helpful Reports to Send</h2>"
        "<ul>"
        "<li><strong>Balance &amp; Blessing changes:</strong> New Darktide hotfixes that alter Faith costs, Flak/Carapace modifiers, or weapon Blessings.</li>"
        "<li><strong>New crash workarounds:</strong> Verified GPU driver or mod fixes affecting Sisters Novitiate missions.</li>"
        "<li><strong>Broken links or display bugs:</strong> Mobile layout issues, table filter bugs, or image errors.</li>"
        "</ul>"
        "<h2>Scope Notice</h2>"
        "<p>Megabonk.org is an independent fan resource and cannot restore lost Darktide accounts, process Steam DLC refunds, or resolve Fatshark server outages.</p>"
    )
    contact_html = shell(
        BASE + "contact/",
        "Contact & Corrections for Darktide Sister Guides",
        "Contact Megabonk.org to report Patch 1.14 balance changes, outdated Sisters Novitiate build numbers, or site errors.",
        contact_main,
        "/assets/darktide-sister/promo/hero-sister-800.webp",
        trust=True,
    )

    e404_main = (
        "<h1>Page Not Found in Darktide Sister</h1>"
        '<div class="answer">'
        "<p>That Sisters Novitiate guide URL does not exist or has moved. Choose one of our active Patch 1.14.3 guides below:</p>"
        "</div>"
        "<h2>Active Patch 1.14.3 Guides</h2>"
        '<div class="ds-grid-2">'
        f'<a class="ds-card" style="text-decoration:none;" href="{BASE}"><h3>Darktide Sister Hub</h3><p>6-Act Faith Altar, DLC pricing, and patch summary.</p></a>'
        f'<a class="ds-card" style="text-decoration:none;" href="{BASE}best-builds/"><h3>Best Sister Builds</h3><p>4 Havoc 40 &amp; Auric setups with exact Blessings and Curios.</p></a>'
        f'<a class="ds-card" style="text-decoration:none;" href="{BASE}weapons-tier-list/"><h3>Weapons Tier List</h3><p>All 6 exclusive weapons + free Meltagun dump stats and combos.</p></a>'
        f'<a class="ds-card" style="text-decoration:none;" href="{BASE}acts-of-faith-talents/"><h3>Acts of Faith &amp; Talents</h3><p>Faith cost calculator, 3 Doctrines, and 3 Keystones.</p></a>'
        "</div>"
    )
    e404_html = shell(
        BASE + "404.html",
        "Page Not Found — Darktide Sister Guide",
        "The requested Darktide Sisters Novitiate guide page could not be found on Megabonk.org.",
        e404_main,
        "/assets/darktide-sister/promo/hero-sister-800.webp",
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="darktide-sister">Darktide Sister guides and local tools</h2>'
        "<p>Updated 21 Dec 2026. The Darktide Sisters Novitiate 6-Act Faith Altar, build filter, weapons &amp; Blessings table, "
        "and dual-slot Faith calculator run locally in your browser. They do not store personal data, transmit input, or connect to Fatshark services. "
        "Ordinary Darktide Sister guide pages inherit Megabonk.org's existing AdSense (<code>ca-pub-8830315294299920</code>) and site-wide Umami services described above; "
        "section About, Contact, and 404 pages carry no advertising. External links to playdarktide.com and Steam open third-party sites governed by their own policies.</p>"
    )
    pat = re.compile(r'<h2 id="darktide-sister">.*?</h2><p>.*?</p>', re.S)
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
    tools_v = asset_hash("assets/darktide-sister/tools.js")
    tools_src = f"/assets/darktide-sister/tools.js?v={tools_v}"
    tools_pages = [
        "darktide-sister/index.html",
        "darktide-sister/best-builds/index.html",
        "darktide-sister/weapons-tier-list/index.html",
        "darktide-sister/acts-of-faith-talents/index.html",
    ]
    entry = {
        "id": "darktide-sister-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-21 Darktide Sister /yanjiu local Faith altar, build filter, weapon/Act filters, and dual-slot Faith calculator; no network or storage.",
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
    cur_ref = str(cfg.get("change_reference", ""))
    if not cur_ref or cur_ref[:10] < "2026-12-21":
        cfg["change_reference"] = "2026-12-21 darktide-sister GAME_HUB (ROADMAP Darktide Sister)"
    svcs = cfg.get("integrations", [])
    replaced = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "darktide-sister-tools":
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

    all_htmls = sorted((ROOT / "darktide-sister").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_darktide_sister.py (2026-12-21)."
                if qs
                else "No FAQPage schema applied on this page (2026-12-21)."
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
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'darktide-sister').rglob('*.html')) "
            "if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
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
        f"{SITE}{BASE}best-builds/",
        f"{SITE}{BASE}weapons-tier-list/",
        f"{SITE}{BASE}acts-of-faith-talents/",
        f"{SITE}{BASE}leveling-guide/",
        f"{SITE}{BASE}crash-fix/",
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
    builds_html, builds_qs = build_best_builds(data)
    weapons_html, weapons_qs = build_weapons(data)
    acts_html, acts_qs = build_acts_and_talents(data)
    leveling_html, leveling_qs = build_leveling(data)
    crash_html, crash_qs = build_crash_fix(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("darktide-sister/index.html", home_html, home_qs),
        ("darktide-sister/best-builds/index.html", builds_html, builds_qs),
        ("darktide-sister/weapons-tier-list/index.html", weapons_html, weapons_qs),
        ("darktide-sister/acts-of-faith-talents/index.html", acts_html, acts_qs),
        ("darktide-sister/leveling-guide/index.html", leveling_html, leveling_qs),
        ("darktide-sister/crash-fix/index.html", crash_html, crash_qs),
        ("darktide-sister/about/index.html", about_html, []),
        ("darktide-sister/contact/index.html", contact_html, []),
        ("darktide-sister/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "darktide-sister"],
        check=True,
    )

    import register_page as rp

    m = rp.load(ROOT, "darktide-sister")
    f404 = ROOT / "darktide-sister/404.html"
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
    print(
        f"Built {len(outputs)} Darktide Sister pages "
        f"(builds={len(data['builds'])}, weapons={len(data['weapons'])}, acts={len(data['acts_of_faith'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Darktide Sister GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of-updated", action="store_true", help="Compatibility flag for CI zero-drift builds")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
