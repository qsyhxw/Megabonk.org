"""Build the Hyrule Survivors (The Light Between Ages V4.2.0 & Dusklight v5.4.3) GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/hyrule-survivors-data.json
- Page manifest: data/hyrule-survivors-pages.json (synced with scripts/register_page.py)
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
BASE = "/hyrule-survivors/"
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
    return json.loads((ROOT / "data/hyrule-survivors-data.json").read_text(encoding="utf-8"))


def load_pages():
    return json.loads((ROOT / "data/hyrule-survivors-pages.json").read_text(encoding="utf-8"))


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


def shot_figure(rel_path, alt, caption="", eager=False):
    return f'<figure class="guide-shot">{img_tag(rel_path, alt, eager=eager)}</figure>'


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


def toc_bar(items):
    links = "".join(f'<a href="#{escape(anchor)}">{escape(label)}</a>' for anchor, label in items)
    return f'<nav class="toc-bar" aria-label="Page sections">{links}</nav>'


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
    theme_v = asset_hash("assets/hyrule-survivors/theme.css")
    hub_v = asset_hash("assets/hyrule-survivors/hub.css") if home else ""
    tools_v = asset_hash("assets/hyrule-survivors/tools.js") if tools else ""

    cls = "hyrule-survivors-theme guide-layout " + ("hyrule-survivors-hub" if home else "hyrule-survivors-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    extra_css = f'<link rel="stylesheet" href="/assets/hyrule-survivors/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/hyrule-survivors/tools.js?v={tools_v}"></script>' if tools else ""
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
        '<link rel="icon" href="/assets/hyrule-survivors/favicon.ico" sizes="any">\n'
        '<link rel="icon" href="/assets/hyrule-survivors/logo.svg" type="image/svg+xml">\n'
        '<link rel="icon" href="/assets/hyrule-survivors/favicon-32.png" type="image/png" sizes="32x32">\n'
        '<link rel="apple-touch-icon" href="/assets/hyrule-survivors/apple-touch-icon.png">\n'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={shared_v}">\n'
        f'<link rel="stylesheet" href="/assets/hyrule-survivors/theme.css?v={theme_v}">\n'
        f"{extra_css}\n"
        f"{extra_js}\n"
        f"{ad_tag}\n"
        f"{extra_ld}\n"
        "</head>\n"
        f'<body class="{cls}"{fmt_attr}>\n'
        '<a class="skip-link" href="#main-content">Skip to main content</a>\n'
        '<header class="site-header">\n'
        '  <div class="header-inner">\n'
        f'    <a class="brand" href="{BASE}">\n'
        '      <img src="/assets/hyrule-survivors/logo.svg" width="36" height="36" alt="">\n'
        '      <span class="brand-text"><span class="brand-name">Hyrule Survivors</span><span class="brand-sub">The Light Between Ages V4.2.0 &amp; Dusklight</span></span>\n'
        "    </a>\n"
        '    <nav class="desktop-nav" aria-label="Primary navigation"></nav>\n'
        '    <details class="mobile-menu">\n'
        "      <summary>Menu</summary>\n"
        '      <nav class="mobile-links" aria-label="Mobile navigation"></nav>\n'
        "    </details>\n"
        "  </div>\n"
        "</header>\n"
        f'<main id="main-content">\n{main_html}\n</main>\n'
        '<footer class="site-footer" data-reg></footer>\n'
        "</body>\n"
        "</html>\n"
    )
    return clean_html(html)


def build_home(data, pages_cfg):
    oot = data["oot_mod"]
    dl = data["dusklight_mod"]
    bp_count = len(data["blueprints"])
    wp_count = len(data["farore_waypoints"])
    fl_count = len(data["temple_floors"])
    ch_count = len(data["characters"])
    ar_count = len(data["dusklight_arenas"])
    weap_count = len(data["dusklight_weapons"])

    # Build 6 entry cards from manifest
    card_pages = sorted([p for p in pages_cfg["pages"] if p.get("card")], key=lambda x: x["card"])
    cards_html = []
    for idx, p in enumerate(card_pages):
        href = f"{BASE}{p['slug']}/"
        compact = " is-compact" if idx >= 2 else ""
        cards_html.append(
            f'<a class="hs-entry-card{compact}" href="{href}">'
            f'{img_tag(p["thumb"], "", eager=(idx < 2), cls="hs-entry-thumb")}'
            f'<span class="hs-entry-body"><strong>{escape(p["short"])}</strong>'
            f'<p>{escape(p["card_desc"])}</p></span></a>'
        )

    # Disambiguation split panel cards
    split_cards = []
    for d in data["disambiguation"]:
        tag_cls = "oot" if d["id"] == "oot-dlc" else "tp"
        tag_lbl = "Ocarina of Time DLC" if d["id"] == "oot-dlc" else "Twilight Princess Bullet Heaven"
        split_cards.append(
            f'<a class="hs-mod-card" href="{escape(d["start_href"])}">'
            f'<span class="hs-mod-tag {tag_cls}">{tag_lbl}</span>'
            f'<strong>{escape(d["name"])}</strong>'
            f'<span>{escape(d["version"])} &middot; {escape(d["genre"])}</span>'
            "</a>"
        )

    # Interactive quick finder panels
    finder_main = "".join(
        f'<div class="hs-finder-item"><strong>{escape(a["act"])}</strong>'
        f'<p>{escape(a["start"])}</p>'
        f'<a href="{BASE}temple-of-light-and-main-quest/#{escape(a["id"])}">Walkthrough &rarr;</a></div>'
        for a in data["main_quest_acts"]
    )
    finder_bp = "".join(
        f'<div class="hs-finder-item"><strong>{escape(b["code"])} ({escape(b["age"])})</strong>'
        f'<p>{escape(b["location"])}</p>'
        f'<a href="{BASE}blueprints-and-carpenter-quests/?site={escape(b["site"])}#{escape(b["id"])}">Filter {escape(b["site"])} &rarr;</a></div>'
        for b in data["blueprints"]
    )
    finder_floors = "".join(
        f'<div class="hs-finder-item"><strong>{escape(f["floor"])}: {escape(f["theme"])}</strong>'
        f'<p>{escape(f["enemies"])}</p>'
        f'<a href="{BASE}temple-of-light-and-main-quest/?floor={escape(f["floor"])}#{escape(f["id"])}">See puzzle &amp; lies &rarr;</a></div>'
        for f in data["temple_floors"]
    )
    finder_setup = "".join(
        f'<div class="hs-finder-item"><strong>{escape(s["platform"])}</strong>'
        f'<p>{escape(s["file"])} &middot; {escape(s["status"])}</p>'
        f'<a href="{BASE}install-and-fixes/#setup-table">Install steps &rarr;</a></div>'
        for s in data["install_packages"][:4]
    )

    # Latest updates
    updates_html = "".join(
        f'<article class="hs-update-card"><div class="hs-update-meta"><span class="ver-pill">{escape(u["version"])}</span><span>{escape(u["date"])}</span></div>'
        f'<h3>{escape(u["title"])}</h3><p>{escape(u["summary"])}</p>'
        f'<a href="{escape(u["href"])}">Read affected guide &rarr;</a></article>'
        for u in data["latest_updates"]
    )

    # Section index groups
    group_specs = [
        ("Setup & Compatibility", "Windows Python/EXE builders, Longshot 4+, Fritchii RomFS dumps, Defender workarounds, and V4 save resets.", ["setup"]),
        ("V4.2.0 Quests & Light Temple", "All 6 carpenter blueprints, 5 Farore's Wind waypoints, 6-floor Temple of Light false memories, and The Princess's Plan.", ["blueprints", "temple"]),
        ("Maps, Characters & Dusklight", "Official V4.2.0 region maps, playable Sheik & Zelda unlocks, Lake Hylia Waystone, and BeZide's Twilight Princess Survivors mode.", ["maps", "characters", "dusklight"]),
    ]
    groups_html = []
    for g_title, g_desc, sec_ids in group_specs:
        sec_pages = [p for p in pages_cfg["pages"] if p.get("section") in sec_ids and p["slug"] and not p.get("plain")]
        li_html = "".join(
            f'<li><a href="{BASE}{p["slug"]}/">{escape(p["title"])}</a></li>'
            for p in sec_pages
        )
        groups_html.append(
            f'<div class="info-card"><h3>{escape(g_title)}</h3>'
            f'<p>{escape(g_desc)}</p><ul>{li_html}</ul></div>'
        )

    main_html = (
        '<section class="hs-hero-band">\n'
        f'  {img_tag("/assets/hyrule-survivors/promo/hero-lake-1280.webp", "Adult Link wearing the blue Zora Tunic overlooking Lake Hylia and Death Mountain in Hyrule Survivors V4.2.0", eager=True, cls="hs-hero-bg")}\n'
        '  <div class="hs-hero-inner">\n'
        "    <div>\n"
        '      <span class="hs-hero-kicker">Unofficial Fan Guide &middot; Twin-Mod Hub</span>\n'
        "      <h1>Hyrule Survivors Guide &amp; Wiki (The Light Between Ages V4.2.0)</h1>\n"
        f'      <p class="hs-hero-lead">Complete source-verified guides for Hyraald\'s Ocarina of Time Switch 2 DLC mod ({bp_count} blueprints, {wp_count} Farore waypoints, {fl_count}-floor Temple of Light, {ch_count} playable characters &amp; mounts) plus BeZide\'s Dusklight {ar_count}-arena Survivors mode.</p>\n'
        '      <div class="hs-status-strip">\n'
        f'        <span>OoT DLC v{escape(oot["version"])}</span>\n'
        f'        <span>Dawnlight v{escape(dl["version"])}</span>\n'
        '        <span>Free Open-Source Mods</span>\n'
        f'        <span>Updated {escape(data["updated"])}</span>\n'
        "      </div>\n"
        '      <div class="hs-hero-actions">\n'
        f'        <a class="btn-primary" href="{BASE}install-and-fixes/">Install V{escape(oot["version"])}</a>\n'
        f'        <a class="btn-secondary" href="{BASE}blueprints-and-carpenter-quests/">All {bp_count} Blueprints</a>\n'
        "      </div>\n"
        "    </div>\n"
        '    <aside class="hs-split-panel" aria-label="Choose your Hyrule Survivors mod">\n'
        '      <p class="hs-split-title">Two Mods Share the Name "Hyrule Survivors"</p>\n'
        f'      <div class="hs-mod-cards">{"".join(split_cards)}</div>\n'
        "    </aside>\n"
        "  </div>\n"
        "</section>\n"
        '<div class="hs-wrap">\n'
        '  <nav class="hs-quick-jump" aria-label="Quick section jump">\n'
        '    <a href="#guides">6 Core Guides</a>\n'
        '    <a href="#chronicle-finder">Quick Finder</a>\n'
        '    <a href="#updates">V4.3.1 Changes</a>\n'
        '    <a href="#mod-compare">OoT vs Dusklight</a>\n'
        '    <a href="#guide-groups">All Sections</a>\n'
        '    <a href="#faq">FAQ</a>\n'
        "  </nav>\n"
        '  <section id="guides" class="hs-entries-section" data-hub-entries aria-labelledby="guides-h2">\n'
        '    <h2 id="guides-h2">Core Hyrule Survivors Guides</h2>\n'
        f'    <div class="hs-entries-grid">{"".join(cards_html)}</div>\n'
        "  </section>\n"
        '  <section id="chronicle-finder" aria-labelledby="finder-h2">\n'
        '    <h2 id="finder-h2">V4.3.1 Chronicle Quick Finder</h2>\n'
        '    <div class="tool-panel">\n'
        '      <p>Switch tabs to jump straight to the V4 story starts, all 6 blueprint rooms, Temple of Light floor weaknesses, or platform installer commands.</p>\n'
        '      <div class="chip-row" role="group" aria-label="Quick finder categories">\n'
        '        <button type="button" class="chip-btn is-active" data-hs-tab="main" aria-pressed="true">V4 Main Quest (3 Acts)</button>\n'
        f'        <button type="button" class="chip-btn" data-hs-tab="blueprints" aria-pressed="false">All {bp_count} Blueprints</button>\n'
        f'        <button type="button" class="chip-btn" data-hs-tab="temple" aria-pressed="false">Temple Floors (1-{fl_count})</button>\n'
        '        <button type="button" class="chip-btn" data-hs-tab="setup" aria-pressed="false">Installer Packages</button>\n'
        "      </div>\n"
        f'      <div class="hs-finder-grid" data-hs-panel="main">{finder_main}</div>\n'
        f'      <div class="hs-finder-grid" data-hs-panel="blueprints" hidden>{finder_bp}</div>\n'
        f'      <div class="hs-finder-grid" data-hs-panel="temple" hidden>{finder_floors}</div>\n'
        f'      <div class="hs-finder-grid" data-hs-panel="setup" hidden>{finder_setup}</div>\n'
        "    </div>\n"
        "  </section>\n"
        '  <section id="updates" aria-labelledby="updates-h2">\n'
        '    <h2 id="updates-h2">Latest Mod Updates</h2>\n'
        f'    <div class="hs-updates-grid">{updates_html}</div>\n'
        "  </section>\n"
        '  <section id="mod-compare" aria-labelledby="compare-h2">\n'
        '    <h2 id="compare-h2">Hyrule Survivors: Ocarina of Time DLC vs. Dusklight Survivors Mode</h2>\n'
        '    <p>Players searching for Hyrule Survivors land on two active open-source Zelda mods (OoT DLC updated Dec 22, 2026 to v4.3.1; Dusklight Dawnlight v5.4.3 updated Dec 20, 2026). Check the table below so you download the right package for your base game.</p>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Project</th><th>Creator &amp; Version</th><th>Base Game</th><th>Core Gameplay</th><th>Official Download</th></tr></thead><tbody>\n'
        f'      <tr><td><strong>The Light Between Ages [DLC] (Hyrule Survivors V4)</strong></td><td>Hyraald &middot; v{escape(oot["version"])}</td><td>Ocarina of Time (Switch 2 / Longshot / Fritchii)</td><td>4 Threads of Time quests, 5 new maps, own Mirage Sea island &amp; custom boat (4 sails), 6-floor Temple of Light, {bp_count} blueprints, playable Sheik &amp; Zelda</td><td><a href="{escape(oot["github_url"])}" target="_blank" rel="noopener noreferrer">GitHub v4.3.1</a> &middot; <a href="{escape(oot["gamebanana_url"])}" target="_blank" rel="noopener noreferrer">GameBanana</a></td></tr>\n'
        f'      <tr><td><strong>Dawnlight: Hyrule Survivors Mode</strong></td><td>BeZide &middot; v{escape(dl["version"])}</td><td>Twilight Princess (Dusklight PC &amp; Mobile)</td><td>20-minute bullet-heaven arena mode, {ar_count} maps, 20 timed elites, {weap_count} chest weapons, 23 permanent talents</td><td><a href="{escape(dl["twilit_url"])}" target="_blank" rel="noopener noreferrer">Twilit Realm v5.4.3</a></td></tr>\n'
        "    </tbody></table></div>\n"
        "  </section>\n"
        '  <section id="guide-groups" aria-labelledby="groups-h2">\n'
        '    <h2 id="groups-h2">Browse by Section</h2>\n'
        f'    <div class="card-grid">{"".join(groups_html)}</div>\n'
        "  </section>\n"
        f'  {faq_section(data["faqs"]["home"])}\n'
        "</div>\n"
    )
    title = "Hyrule Survivors Guide & Wiki (Light Between Ages V4.3)"
    desc = (
        f"Hyrule Survivors V4.3.1 (The Light Between Ages) guide: install fixes, {bp_count} blueprints, "
        f"Mirage Sea island & boat, Temple of Light, Sheik & Dusklight."
    )
    ld = json_ld_tag(
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "url": f"{SITE}{BASE}",
            "description": desc,
            "dateModified": data["updated"],
        }
    )
    return (
        shell(
            BASE,
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/promo/banner-ages-1280.webp",
            fmt="hub",
            home=True,
            tools=True,
            extra_ld=ld,
        ),
        [q["q"] for q in data["faqs"]["home"]],
    )


def build_install(data):
    oot = data["oot_mod"]
    pkgs = data["install_packages"]
    fixes = data["install_fixes"]

    pkg_rows = []
    pkg_opts = []
    for p in pkgs:
        pkg_rows.append(
            f'<tr data-setup-id="{escape(p["id"])}" '
            f'data-setup-platform="{escape(p["platform"], quote=True)}" '
            f'data-setup-file="{escape(p["file"], quote=True)}" '
            f'data-setup-cmd="{escape(p["command"], quote=True)}" '
            f'data-setup-notes="{escape(p["notes"], quote=True)}">'
            f'<td><strong>{escape(p["platform"])}</strong></td>'
            f'<td>{escape(p["loader"])}</td>'
            f'<td><code>{escape(p["file"])}</code></td>'
            f'<td>{escape(p["status"])}</td>'
            f'<td>{escape(p["time_space"])}</td></tr>'
        )
        pkg_opts.append(f'<option value="{escape(p["id"])}">{escape(p["platform"])} ({escape(p["loader"])})</option>')

    fix_rows = "".join(
        f'<tr><td><strong>{escape(fx["symptom"])}</strong></td><td>{escape(fx["cause"])}</td><td>{escape(fx["fix"])}</td></tr>'
        for fx in fixes
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>How to Install Hyrule Survivors V4.3.1 (Longshot, Fritchii &amp; Fixes)</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(oot["version"])} (The Light Between Ages)</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>Fastest clean setup on Windows:</strong> Download the Python patcher scripts from the <a href="{escape(oot["github_url"])}" target="_blank" rel="noopener noreferrer">official Hyraald GitHub repository</a> (or the <a href="{escape(oot["gamebanana_url"])}" target="_blank" rel="noopener noreferrer">GameBanana page</a> once its December 22 Rule 37 moderation hold clears), close Longshot, place the extracted folder beside your <code>*.nup</code> and <code>LongshotLauncher-data</code>, and run <code>Install for Longshot.cmd</code> (or <code>Install for Emulators.cmd</code> for Fritchii). Allow 5-10 minutes and ~25 GB of free temporary disk space if extracting a <code>.nup</code>.</p>\n'
        "</div>\n"
        '<div class="table-wrap" id="setup-table"><table><thead><tr><th>Platform</th><th>Loader / Emulator</th><th>Package</th><th>Release Status</th><th>Time &amp; Temp Space</th></tr></thead><tbody>\n'
        f'{"".join(pkg_rows)}\n'
        "</tbody></table></div>\n"
        f'{toc_bar([("setup-picker", "Setup Path Picker"), ("windows-longshot", "Longshot 4+ & Python"), ("fritchii-emulators", "Fritchii & Emulators"), ("fixes", "Common Error Fixes"), ("v4-upgrade", "Upgrading V2/V3 Saves"), ("faq", "FAQ")])}\n'
        '<section id="setup-picker" aria-labelledby="picker-h2">\n'
        '  <h2 id="picker-h2">Interactive Setup Path Picker</h2>\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="hs-setup-select">Choose your OS and loader</label>'
        f'<select id="hs-setup-select">{"".join(pkg_opts)}</select></div>\n'
        "    </div>\n"
        '    <div class="result-card" id="hs-setup-output" aria-live="polite">Select a platform above to highlight the matching package and build command.</div>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="windows-longshot" aria-labelledby="win-h2">\n'
        '  <h2 id="win-h2">Windows Setup: Longshot 4+ and Defender-Safe Python Builder</h2>\n'
        "  <p>Hyrule Survivors v4.3.1 generates its overlay locally from your own unmodified <code>Product.111</code> Ocarina of Time RomFS so no copyrighted game assets are distributed. The mod has been verified with Longshot 3.1.1, 4.0, 4.1, LongshotVR, and Fritchii (with Longshot Mod API support added on GitHub on December 22, 2026).</p>\n"
        "  <ol>\n"
        "    <li><strong>Close Longshot Launcher completely</strong> and remove any old Hyrule Survivors folders from your profile <code>mods</code> directory.</li>\n"
        "    <li><strong>Extract the full Python patcher archive</strong> (<code>hyrulesurvivors-431-python-patcher.zip</code> or GitHub source) and keep <code>Install for Longshot.cmd</code> beside the <code>install-scripts</code> folder.</li>\n"
        "    <li><strong>Place the folder next to your game data</strong> (same directory as your <code>*.nup</code> file and <code>LongshotLauncher-data</code> or <code>Longshot/data</code>) for Automatic mode.</li>\n"
        "    <li><strong>Run <code>Install for Longshot.cmd</code></strong>: choose <code>[1] Automatic</code> (~10 min, extracts RomFS and installs into your profile) or <code>[2] Manual</code> (~5 min, outputs <code>HyruleSurvivors-mod</code> for <em>Mods &rarr; Add mods &rarr; Add a folder</em>).</li>\n"
        "    <li><strong>Verify only one mod folder is enabled</strong> (<code>local~hyrulesurvivors</code> or <code>HylianSurvivors</code>), then launch Longshot.</li>\n"
        "  </ol>\n"
        '  <div class="callout-warn"><strong>Windows Defender EXE flag:</strong> Because <code>HylianSurvivors-Setup.exe</code> is unsigned, Windows Security frequently flags it. Use the Python ZIP above or compile the EXE yourself from the <a href="https://github.com/raald/hyrule-survivors" target="_blank" rel="noopener noreferrer">Hyraald GitHub repository</a> using <code>py -3.11 installers/build_windows.py</code>.</div>\n'
        "  <h3>Direct PowerShell or CLI Fallback (Windows / Linux / macOS)</h3>\n"
        '  <pre><code># Windows PowerShell fallback inside extracted folder:\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\\install-scripts\\install-win.ps1"\n\n# Cross-platform Python 3.12 / 3.13 venv CLI:\npython -m pip install -r requirements.txt\npython install.py --romfs "/path/to/romfs" --output-dir "/path/to/output" --output-name HyruleSurvivors-mod</code></pre>\n'
        "</section>\n"
        '<section id="fritchii-emulators" aria-labelledby="emu-h2">\n'
        '  <h2 id="emu-h2">Fritchii, Emulators &amp; Native .lsmod Requirements</h2>\n'
        f'  {shot_figure("/assets/hyrule-survivors/store-ui/install-4steps-1280.webp", "Official four-step visual installer walkthrough showing Dump the RomFS, Build the mod Manual tab, Game settings, and enabling local~hyrulesurvivors in Fritchii", "Official 4-step RomFS dump and manual build workflow for Fritchii and emulators.", eager=True)}\n'
        "  <ol>\n"
        "    <li><strong>Dump a complete unmodified RomFS:</strong> Right-click Ocarina of Time in Fritchii or your emulator and select <em>Dump RomFS</em>. Confirm the exported folder contains <code>Pack</code>, <code>RSDB</code>, <code>Event</code>, <code>Product.111</code> actor tables, and <code>Model/Land_HrlCity_PotsRoom.Land_HrlCity_PotsRoom.bfres.zs</code>.</li>\n"
        "    <li><strong>Run the builder in Manual mode:</strong> Use <code>Install for Emulators.cmd</code> (or the Windows EXE Manual tab), point it to your dumped <code>romfs</code> folder, and pick a destination folder.</li>\n"
        "    <li><strong>Enable the generated folder:</strong> Import the generated <code>HylianSurvivors</code> / <code>local~hyrulesurvivors</code> folder in your emulator mod settings and disable conflicting map or weather overhauls.</li>\n"
        "  </ol>\n"
        "  <p><strong>Native <code>.lsmod</code> builders:</strong> Packaging a single-file <code>.lsmod</code> requires Longshot <strong>Nightly 1539</strong> or newer with content aliases and asset patches; Longshot Stable 4.1.0 does not support both features yet.</p>\n"
        "</section>\n"
        '<section id="fixes" aria-labelledby="fixes-h2">\n'
        '  <h2 id="fixes-h2">Common Install Errors &amp; Troubleshooting</h2>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Symptom / Error</th><th>Root Cause</th><th>Verified Fix</th></tr></thead><tbody>\n'
        f'    {fix_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="v4-upgrade" aria-labelledby="upg-h2">\n'
        '  <h2 id="upg-h2">Upgrading a V2 or V3 Save to V4.2.0</h2>\n'
        "  <p>You do not need to start a brand-new save file when upgrading from earlier versions of Hyrule Survivors to The Light Between Ages v4.2.0. After replacing the old mod folder with your fresh v4.2.0 build:</p>\n"
        "  <ol>\n"
        "    <li>Load your existing Adult Link save in Kakariko Village and enter <strong>Impa's house</strong>.</li>\n"
        "    <li>Inspect the <strong>knife inside Impa's house</strong> and choose <strong>Restart Light Temple</strong>. This resets both the Temple of Light finale and The Princess's Plan to the new V4 script.</li>\n"
        f'    <li>Inside the temple, use the floor medallion\'s <strong>Next Floor</strong> option to skip basements you already cleared and jump straight to the new V4 finale. See the <a href="{BASE}temple-of-light-and-main-quest/">Temple of Light walkthrough</a> for all 6 floors.</li>\n'
        "  </ol>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/kakariko-houses-night-1280.webp", "Adult Kakariko Village at night with the windmill and rebuilt market row structures loaded in Hyrule Survivors V4.2.0", "Confirm your v4.2.0 overlay is active by checking Adult Kakariko Village and the new door behind the windmill.")}\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["install"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Install Hyrule Survivors V4.2.0 (Longshot & Fritchii)"
    desc = "Step-by-step Hyrule Survivors V4.2.0 install guide for Longshot 4+, Fritchii, Linux, and macOS, plus Defender, Python, and V4 save fixes."
    return (
        shell(
            f"{BASE}install-and-fixes/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/store-ui/install-4steps-1280.webp",
            fmt="platform",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["install"]],
    )


def build_blueprints(data):
    bps = data["blueprints"]
    wps = data["farore_waypoints"]

    bp_rows = []
    for b in bps:
        bp_rows.append(
            f'<tr id="{escape(b["id"])}" data-item-row data-filter-a="{escape(b["site"])}" data-filter-b="{escape(b["age"])}">'
            f'<td><div class="cell-with-icon">{img_tag(b["icon"], "", cls="row-icon")}<div><strong>{escape(b["code"])}</strong><br><small>{escape(b["project"])}</small></div></div></td>'
            f'<td>{escape(b["carpenter"])}</td>'
            f'<td><span class="ver-pill">{escape(b["age"])}</span></td>'
            f'<td>{escape(b["location"])}</td>'
            f'<td>{escape(b["prereq"])}</td>'
            f'<td>{escape(b["reward"])}</td></tr>'
        )
    bp_rows.append('<tr data-empty-row hidden><td colspan="6">No blueprints match your current filter. Click Reset to view all 6 blueprints.</td></tr>')

    wp_rows = "".join(
        f'<tr id="{escape(w["id"])}">'
        f'<td><div class="cell-with-icon">{img_tag(w["icon"], "", cls="row-icon")}<strong>{escape(w["name"])}</strong></div></td>'
        f'<td>{escape(w["quest"])}</td>'
        f'<td>{escape(w["era_find"])}</td>'
        f'<td>{escape(w["location"])}</td>'
        f'<td>{escape(w["unlocks"])}</td></tr>'
        for w in wps
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        f"<h1>All {len(bps)} Blueprints &amp; {len(wps)} Farore's Wind Upgrades (Carpenter Quests)</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(data["oot_mod"]["version"])}</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>Prerequisite first:</strong> Obtain the <strong>Gerudo Pass</strong> by freeing the carpenters in Gerudo Fortress, then speak to <strong>Saburo</strong> in Kakariko Village (Hylian Hillside Homes) and <strong>Jiro</strong> by Lake Hylia\'s fishing pond (Hylian Lakeside Homes). Collect {len(wps)} Farore\'s Wind upgrades and {len(bps)} blueprints (A-F) from chests resting on small <strong>golden tiles</strong>.</p>\n'
        "</div>\n"
        f'{toc_bar([("bp-database", f"All {len(bps)} Blueprints"), ("farore-upgrades", f"{len(wps)} Farore Waypoints"), ("pedestal-secrets", "Seal Clues & Instant Build"), ("faq", "FAQ")])}\n'
        '<section id="bp-database" aria-labelledby="bp-h2">\n'
        f'  <h2 id="bp-h2">All {len(bps)} Blueprint Locations (Filterable Table)</h2>\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="bp-search">Search blueprint or dungeon</label><input id="bp-search" type="search" placeholder="e.g. Shadow, Fire, Jiro, Bridges..."></div>\n'
        '      <div class="tool-field"><label for="bp-site">Village / Site</label><select id="bp-site"><option value="all">All Sites</option><option value="Kakariko">Kakariko (Saburo)</option><option value="Lake Hylia">Lake Hylia (Jiro)</option></select></div>\n'
        '      <div class="tool-field"><label for="bp-age">Required Age</label><select id="bp-age"><option value="all">Child &amp; Adult</option><option value="Child">Child</option><option value="Adult">Adult</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="bp-reset">Reset</button></div>\n'
        "    </div>\n"
        f'    <p class="tool-status" id="bp-status" aria-live="polite">Showing {len(bps)} of {len(bps)} blueprints</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="bp-table"><thead><tr><th>Blueprint</th><th>Carpenter</th><th>Age</th><th>Exact Room / Location</th><th>Unlock Prerequisite</th><th>What It Builds</th></tr></thead><tbody>\n'
        f'    {"".join(bp_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/lakeside-quest-ui-1280.webp", "Threads of Time quest log showing Hylian Lakeside Homes with Upgrades found 1 of 2 in Gerudo lands", "Hylian Lakeside Homes tracks your 2 Gerudo Farore upgrades before pointing you to Blueprints C and D.", eager=True)}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/farore-waypoint-1280.webp", "Link holding up a green crystal beside a chest with the notification New Waypoint added to Farore\'s Wind", "Every blueprint and Farore\'s Wind upgrade chest sits on a small golden floor tile.")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="farore-upgrades" aria-labelledby="wp-h2">\n'
        f'  <h2 id="wp-h2">All {len(wps)} Farore\'s Wind Waypoint Upgrades</h2>\n'
        "  <p>Before you can reach the cross-age dungeon blueprints (Shadow Temple as Child, Spirit Temple right side as Child, Inside the Deku Tree as Adult, and Fire Temple as Child), you must unlock the corresponding Farore's Wind waypoints below.</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Waypoint Upgrade</th><th>Side Quest</th><th>Find As</th><th>Exact Chest Location</th><th>Cross-Age Access Unlocked</th></tr></thead><tbody>\n'
        f'    {wp_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="pedestal-secrets" aria-labelledby="sec-h2">\n'
        '  <h2 id="sec-h2">Travel Pedestal Secrets, 500-Rupee Instant Builds &amp; Reset Pedestal</h2>\n'
        '  <div class="card-grid">\n'
        '    <div class="info-card"><h3>Kakariko Forest Seal (Saburo)</h3><p>Speak to Saburo near Kakariko\'s village square after earning the Gerudo Pass. His clue ("Think of rustling leaves on the seal") unlocks passage to the Forest Temple as Child Link, where Room 15 and Room 23 hold the Bottom of the Well and Shadow Temple waypoints.</p></div>\n'
        '    <div class="info-card"><h3>Lake Hylia Spirit Seal (Jiro)</h3><p>Speak to Jiro near Lake Hylia\'s fishing pond. His clue ("On the spirit seal, breathe out fast three times") opens the Gerudo horseback archery route so you can grab the Spirit Temple (Child Gerudo Valley) and Deku Tree (Adult Gerudo Fortress) waypoints.</p></div>\n'
        '    <div class="info-card"><h3>Blueprint E Heat Run &amp; Blueprint F Bridges</h3><p>After handing Saburo Blueprints A and B, accept his key to open the locked chest right beside him for the <strong>Fire Temple waypoint</strong>. Warp as Child Link, take the lift by the scarecrow, climb both ladders to Room 8 before the heat timer expires for Blueprint E. For Lake Hylia bridges (Blueprint F), find the <strong>Lakeside Chest Small Key</strong> to open the locked chest beside Jiro.</p></div>\n'
        '    <div class="info-card"><h3>Instant Builds &amp; Structure Reset</h3><p>Handing in a blueprint normally completes after leaving and reloading the area, or you can pay <strong>500 Rupees</strong> for an instant build. To reset side-quest builds or toggle off the Kakariko elevator, restored water, or half the lakeside houses, step on the <strong>reset pedestal uphill left of the Kakariko windmill</strong>.</p></div>\n'
        "  </div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/kakariko-minigame-1280.webp", "Rebuilt red-roofed house in Adult Kakariko Village with NPCs and a Your best time 00:59.53 minigame readout", "Completing Kakariko\'s Hillside Homes adds new settlers and a timed minigame.")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/kakariko-houses-night-1280.webp", "Overview of the rebuilt Kakariko Village windmill and market houses at night", "Once Blueprint E restores the drain, water flows through Kakariko\'s channels and intact well fountain again.")}\n'
        "  </div>\n"
        f'  <p>Looking for the main story instead? V4 separates housing from the main plot—head to the <a href="{BASE}temple-of-light-and-main-quest/">Temple of Light &amp; Main Quest guide</a> or explore the <a href="{BASE}maps-and-regions/">Mirage Sea &amp; Desert Province maps</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["blueprints"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = f"Hyrule Survivors All {len(bps)} Blueprints & {len(wps)} Waypoints"
    desc = f"Exact locations for all {len(bps)} blueprints (A-F), {len(wps)} Farore's Wind waypoints, Saburo & Jiro quests, and instant builds in V4.2.0."
    return (
        shell(
            f"{BASE}blueprints-and-carpenter-quests/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/farore-waypoint-1280.webp",
            fmt="database",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["blueprints"]],
    )


def build_temple(data):
    acts = data["main_quest_acts"]
    floors = data["temple_floors"]

    act_cards = "".join(
        f'<div class="info-card" id="{escape(a["id"])}"><h3>{escape(a["act"])}</h3>'
        f'<p><strong>How to start:</strong> {escape(a["start"])}</p>'
        f'<p>{escape(a["steps"])}</p>'
        f'<p><small>{escape(a["note"])}</small></p></div>'
        for a in acts
    )

    floor_rows = []
    floor_opts = []
    for f in floors:
        floor_rows.append(
            f'<tr id="{escape(f["id"])}" data-item-row data-filter-a="{escape(f["floor"])}">'
            f'<td><strong>{escape(f["floor"])}</strong><br><small>{escape(f["theme"])}</small></td>'
            f'<td>{escape(f["enemies"])}</td>'
            f'<td>{escape(f["child_false"])}</td>'
            f'<td>{escape(f["adult_false"])}</td>'
            f'<td>{escape(f["key_mechanic"])}</td></tr>'
        )
        floor_opts.append(f'<option value="{escape(f["floor"])}">{escape(f["floor"])} — {escape(f["theme"])}</option>')
    floor_rows.append('<tr data-empty-row hidden><td colspan="5">No Temple of Light floor matches your search. Click Reset to show all 6 floors.</td></tr>')

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Temple of Light Walkthrough, False Memories &amp; V4 Main Quest</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(data["oot_mod"]["version"])}</span></p>\n'
        '<div class="answer-box">\n'
        "  <p><strong>Direct start route:</strong> Enter the door behind the Kakariko Windmill as Adult Link, talk to all 6 Sages, and shoot the Triforce with a Light Arrow. Open both Floor 1 chests to upgrade <strong>Nayru's Love</strong> (Change Age + Sage's Help), expose one Child and one Adult lie on Floors 1-4, use Child Link's <strong>Boomerang</strong> on Floor 2, and defeat 16 Stalchildren on Floor 6.</p>\n"
        "</div>\n"
        f'{shot_figure("/assets/hyrule-survivors/frames/light-temple-hall-1280.webp", "Adult Link and Sheik standing beside two glowing chests inside the Temple of Light entrance hall", "Open both Floor 1 chests before speaking to Sheik to unlock Change Age and Sage\'s Help inside Nayru\'s Love.", eager=True)}\n'
        f'{toc_bar([("v4-main-acts", "V4 Main Quest (3 Acts)"), ("false-memories", "All 6 Floors & False Memories"), ("princess-plan", "The Princess\'s Plan Fountains"), ("stuck-tips", "Stuck / Reset Tips"), ("faq", "FAQ")])}\n'
        '<section id="v4-main-acts" aria-labelledby="acts-h2">\n'
        '  <h2 id="acts-h2">V4 Main Quest Order (No Building Required)</h2>\n'
        f'  <div class="card-grid">{act_cards}</div>\n'
        "</section>\n"
        '<section id="false-memories" aria-labelledby="mem-h2">\n'
        f'  <h2 id="mem-h2">Temple of Light: All {len(floors)} Floors, False Memories &amp; Boss Weaknesses</h2>\n'
        "  <p>On Floors 1 through 4, Zelda's echo warns you to catch <strong>one lie as a Child and one lie as an Adult</strong>. Talk to each witness in both eras (using Nayru's Love &rarr; Change Age for zero magic) and select <code>Expose the false memory.</code> on the exact dialogue lines listed below.</p>\n"
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="temple-search">Search NPC, enemy, or lie</label><input id="temple-search" type="search" placeholder="e.g. Boomerang, Mido, Stalchildren, Ruto..."></div>\n'
        '      <div class="tool-field"><label for="temple-floor">Filter by Floor</label><select id="temple-floor"><option value="all">All 6 Floors</option>' + "".join(floor_opts) + '</select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="temple-reset">Reset</button></div>\n'
        "    </div>\n"
        f'    <p class="tool-status" id="temple-status" aria-live="polite">Showing {len(floors)} of {len(floors)} Temple of Light floors</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="temple-table"><thead><tr><th>Floor</th><th>Enemies / Boss</th><th>Child False Memory (Expose)</th><th>Adult False Memory (Expose)</th><th>Key Puzzle &amp; Solution</th></tr></thead><tbody>\n'
        f'    {"".join(floor_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/light-temple-nayru-1280.webp", "Floor 2 Temple of Light battle against the green Jabu-Jabu tentacle showing the Use Nayru\'s Love menu with Change Age, Sage\'s Help, and Protect me", "Floor 2 Tentacle takes damage only from Child Link\'s Boomerang; cast Nayru\'s Love to swap ages on the spot.")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/light-temple-mirror-1280.webp", "Temple of Light lower chamber showing rotating light mirror globe and illuminated golden floor circuit", "Rotate mirrors and summon Sage\'s Help via Nayru\'s Love whenever two plates must be held or a beam needs adjusting.")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="princess-plan" aria-labelledby="plan-h2">\n'
        '  <h2 id="plan-h2">The Princess\'s Plan: 3 Fairy Fountains &amp; 4 Castle Days</h2>\n'
        "  <p>Once Sheik pulls Link into Mirage Sea after the Temple of Light, let Sheik take over and speak to Impa by the tent. Cleanse the three Great Fairy Fountains in any order:</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Fountain Trial</th><th>Location</th><th>Guardians to Defeat</th><th>Prep Tip</th></tr></thead><tbody>\n'
        '    <tr><td><strong>River Spring</strong></td><td>Zora\'s Fountain (Adult)</td><td>5 Freezards in a semicircle</td><td>Equip Zora Tunic on Sheik if needed; clear outer Freezards first to avoid freeze locks.</td></tr>\n'
        '    <tr><td><strong>Desert Spring</strong></td><td>Desert Colossus (Adult)</td><td>1 Black Iron Knuckle</td><td>Bait the slow axe overhead swing and counter with Sheik\'s faster knife combo.</td></tr>\n'
        '    <tr><td><strong>Mountain Summit</strong></td><td>Death Mountain Trail Summit (Adult)</td><td>4 initial + 3 reinforcement Wallmasters (7 total)</td><td>Wear Goron Tunic on Sheik; watch for ceiling shadows on the delayed second wave.</td></tr>\n'
        "  </tbody></table></div>\n"
        "  <p>After cleansing all three springs, return to Impa at Mirage Sea and rest in the tent bed. You will live through <strong>4 days inside Hyrule Castle as Princess Zelda</strong> before playing the <strong>Song of Time</strong> to reunite Link and Zelda at Mirage Sea for the Desert Province final duel.</p>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/sheik-castle-battle-1280.webp", "Playable Sheik dueling a dark enemy with glowing red light effects inside Hyrule Castle hall", "Sheik handles the three fountain trials and castle combat sequences with faster knife attacks.")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/zelda-castle-bed-1280.webp", "Princess Zelda standing beside a glowing castle bed with the prompt Zelda can travel through time here: Back to Kakariko or Day 4", "Use the bed menu inside Hyrule Castle to jump back to Kakariko or replay Day 4.")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="stuck-tips" aria-labelledby="stuck-h2">\n'
        '  <h2 id="stuck-h2">Skipping Floors &amp; Unsticking Temple Rooms</h2>\n'
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/light-temple-floors-1280.webp", "Temple of Light floor medallion menu with Darunia standing beside Link showing Leave the Temple, Previous Floor, Next Floor, and Cancel", "After clearing a floor once, the exit emblem lets you jump directly to Previous Floor or Next Floor.")}\n'
        '    <div class="info-card"><h3>Recovery Safeguards Built Into the Mod</h3><ul><li><strong>Glitched temple room:</strong> Step onto the small backup teleport tucked in the corner by the entrance.</li><li><strong>Restarting V4 finale:</strong> Check the knife inside Impa\'s house in Kakariko and pick <em>Restart Light Temple</em>, then use <em>Next Floor</em> to skip completed floors.</li><li><strong>Stuck as Sheik after talking to Sages:</strong> Shoot the courtyard Triforce with a Light Arrow, or swap back to Link in Kakariko / at the <a href="/hyrule-survivors/playable-characters-and-waystone/">Lake Hylia Waystone</a>.</li></ul></div>\n'
        "  </div>\n"
        "</section>\n"
        f'{faq_section(data["faqs"]["temple"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Temple of Light Walkthrough & V4 Quest (Hyrule Survivors)"
    desc = "Hyrule Survivors V4.2.0 Temple of Light walkthrough: all 6 floors, 8 exact false-memory lies, Floor 2 Boomerang boss, and The Princess's Plan."
    return (
        shell(
            f"{BASE}temple-of-light-and-main-quest/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/light-temple-hall-1280.webp",
            fmt="location",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["temple"]],
    )


def build_maps(data):
    regs = data["regions_and_maps"]
    bosses = data["optional_bosses"]
    cross = data["cross_age_access"]

    reg_blocks = []
    for idx, r in enumerate(regs):
        rname = r["name"]
        reg_blocks.append(
            f'<article class="info-card" id="{escape(r["id"])}">'
            f"<h3>{escape(rname)}</h3>"
            f'{shot_figure(r["map_img"], f"Official hand-drawn v4.2.0 region map of {rname} showing landmarks and exits", f"Official v4.2.0 {rname} map.", eager=(idx == 0))}'
            f'<p><strong>How to reach:</strong> {escape(r["access"])}</p>'
            f'<p><strong>Key landmarks:</strong> {escape(r["landmarks"])}</p>'
            f'<p><strong>V4.1–V4.3.1 additions &amp; secrets:</strong> {escape(r["secrets"])}</p>'
            "</article>"
        )

    boss_rows = "".join(
        f'<tr><td><strong>{escape(b["name"])}</strong></td><td>{escape(b["location"])}</td><td>{escape(b["notes"])}</td></tr>'
        for b in bosses
    )
    cross_rows = "".join(
        f'<tr><td><strong>{escape(c["age"])}</strong></td><td>{escape(c["destinations"])}</td></tr>'
        for c in cross
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Hyrule Survivors V4.3.1 Maps: Mirage Sea, Island, Boats &amp; 6 Bosses</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(data["oot_mod"]["version"])}</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>5 new maps, own island &amp; custom boat:</strong> V4.3.1 spans Inside Hyrule Castle, Mirage Sea (Song of Time warp, Lake bridges, v4.3.0 buyable player island &amp; free boat rental near Sea Zora Village, and v4.3.1 custom red-and-white boat with 2 speeds and 4 obtainable sails), and Desert Province (v4.2.0 Gerudo Fortress shortcut). Below are all {len(regs)} official region maps and {len(bosses)} optional bosses.</p>\n'
        "</div>\n"
        f'{shot_figure("/assets/hyrule-survivors/frames/mirage-sea-coast-1280.webp", "Adult Zelda standing on a sandy hill overlooking Mirage Sea turquoise waters, offshore islands, and distant shipwreck", "Mirage Sea after the v4.1.0–v4.3.1 coastal, player island, and customizable boat overhauls.", eager=True)}\n'
        f'{toc_bar([("region-maps", "3 Official Region Maps"), ("boss-encounters", f"{len(bosses)} Optional Bosses"), ("cross-age", "Cross-Age Shortcuts & Warps"), ("faq", "FAQ")])}\n'
        '<section id="region-maps" aria-labelledby="maps-h2">\n'
        f'  <h2 id="maps-h2">All {len(regs)} Official V4 Region Maps (v4.3.1)</h2>\n'
        f'  {"".join(reg_blocks)}\n'
        "</section>\n"
        '<section id="boss-encounters" aria-labelledby="boss-h2">\n'
        f'  <h2 id="boss-h2">All {len(bosses)} Optional Boss Encounters</h2>\n'
        "  <p>Alongside the Temple of Light's custom finale boss, the mod places six returning boss and mini-boss encounters in unexpected eras and locations:</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Boss Encounter</th><th>Location / Trigger</th><th>Source-Verified Behavior</th></tr></thead><tbody>\n'
        f'    {boss_rows}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/gerudo-archery-dodongo-1280.webp", "Child Link standing at the Gerudo Fortress horseback archery range while the Gerudo host comments on King Dodongo rolling past", "King Dodongo invades the Gerudo archery range with custom commentary from the Gerudo host.")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/shadow-ferry-1280.webp", "Young Zelda standing on the Shadow Temple ferry dock with the Set sail Yes or No dialogue prompt", "Cross-age dungeon access opens areas such as Shadow Temple Room 20 as a child.")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="cross-age" aria-labelledby="cross-h2">\n'
        '  <h2 id="cross-h2">Cross-Age Dungeon Access &amp; Song Fast Travel</h2>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Age / Method</th><th>Accessible Areas &amp; Fast Travel Destinations</th></tr></thead><tbody>\n'
        f'    {cross_rows}\n'
        "  </tbody></table></div>\n"
        f'  <p>Need the Farore\'s Wind upgrades that unlock these cross-age warps? Check the <a href="{BASE}blueprints-and-carpenter-quests/#farore-upgrades">5 Farore\'s Wind Waypoint locations</a>, or unlock <a href="{BASE}playable-characters-and-waystone/">Cucci\'s super-jump glide</a> to explore Mirage Sea\'s Rug\'n\'Soar island.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["maps"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Hyrule Survivors V4.3 Maps: Mirage Sea, Island & Bosses"
    desc = "Official V4.3.1 maps for Inside Hyrule Castle, Mirage Sea (own island & 4 boat sails), and Desert Province, plus 6 optional bosses and shortcuts."
    return (
        shell(
            f"{BASE}maps-and-regions/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/map-mirage-sea-1280.webp",
            fmt="location",
        ),
        [q["q"] for q in data["faqs"]["maps"]],
    )


def build_characters(data):
    chars = data["characters"]
    char_rows = "".join(
        f'<tr id="{escape(c["id"])}">'
        f'<td><div class="cell-with-icon">{img_tag(c["icon"], "", cls="row-icon")}<div><strong>{escape(c["name"])}</strong><br><small>{escape(c["role"])}</small></div></div></td>'
        f'<td>{escape(c["unlock"])}</td>'
        f'<td>{escape(c["combat"])}</td>'
        f'<td>{escape(c["gear"])}</td>'
        f'<td>{escape(c["switch_how"])}</td></tr>'
        for c in chars
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Playable Sheik, Zelda, Young Epona &amp; Lake Hylia Waystone Guide</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(data["oot_mod"]["version"])}</span></p>\n'
        '<div class="answer-box">\n'
        "  <p><strong>Unlock order:</strong></p>\n"
        "  <ol>\n"
        "    <li>Clear <strong>Forest Temple</strong> to unlock the Lake Hylia Waystone.</li>\n"
        "    <li>Get <strong>Epona</strong> as Adult Link/Sheik to unlock <strong>Young Epona</strong>.</li>\n"
        "    <li>Reach Adult Kakariko / Gardens for playable <strong>Sheik</strong>.</li>\n"
        "    <li>Clear <strong>Spirit Temple</strong> to rent <strong>Cucci</strong> at Lake Hylia.</li>\n"
        "    <li>Finish the V4 story for free-roam <strong>Adult &amp; Young Zelda</strong>.</li>\n"
        "  </ol>\n"
        "</div>\n"
        f'{toc_bar([("roster", f"All {len(chars)} Characters & Mounts"), ("waystone", "Lake Hylia Waystone"), ("cucci", "Cucci & Young Epona"), ("faq", "FAQ")])}\n'
        '<section id="roster" aria-labelledby="roster-h2">\n'
        f'  <h2 id="roster-h2">All {len(chars)} Playable Characters, Mounts &amp; Companions</h2>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Character / Mount</th><th>Unlock Condition</th><th>Attacks &amp; Movement</th><th>Tunics, Masks &amp; Gear Rules</th><th>How to Switch / Summon</th></tr></thead><tbody>\n'
        f'    {char_rows}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/zelda-castle-feast-1280.webp", "Playable Adult Zelda in Hyrule Castle Feast Hall during the 4-day castle story sequence", "Adult Zelda wields light magic and supports v4.2.0 recolored Goron and Zora dresses.", eager=True)}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/young-zelda-interior-1280.webp", "Playable Young Zelda inside a stone room examining a fallen skeleton with Navi nearby", "Young Zelda unlocks as a secret character after completing the main story, with upgraded v4.1.0 movement.")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="waystone" aria-labelledby="waystone-h2">\n'
        '  <h2 id="waystone-h2">Lake Hylia Fairy Waystone: Time Travel &amp; Hard-Mode Carryover</h2>\n'
        '  <div class="card-grid">\n'
        '    <div class="info-card"><h3>Switch Age Without Temple of Time</h3><p>After clearing the Forest Temple, interact with the stone beside Lake Hylia to travel directly between Childhood and Adulthood without returning to the Master Sword pedestal.</p></div>\n'
        '    <div class="info-card"><h3>Carry Child Gear Into the Future</h3><p>The Waystone lets you cross into Adulthood keeping your currently equipped sword and shield—use this deliberately to run Adult encounters with Child weapons for extra difficulty.</p></div>\n'
        '    <div class="info-card"><h3>Character Swap, Epona Spawn &amp; Fairy Notes</h3><p>The same lakeside stone swaps between Link, Sheik, Adult Zelda, and Young Zelda, spawns Epona immediately, and tracks your Childhood and Adult fairy messages read.</p></div>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="cucci" aria-labelledby="cucci-h2">\n'
        '  <h2 id="cucci-h2">Young Epona &amp; Cucci the Sightseeing Cucco</h2>\n'
        "  <p>Once Adult Link or Sheik owns Epona, child characters can ride Young Epona freely across Hyrule Field, Lake Hylia, and Gerudo Valley. Playing the <strong>Scarecrow's Song</strong> when no scarecrow spot is nearby warps you to the Lake Hylia field and spawns Epona (young or grown) right beside you.</p>\n"
        "  <p>After clearing the <strong>Spirit Temple</strong>, pay a small rupee fee at Lake Hylia to rent <strong>Cucci</strong> (identifiable by a golden comb added in v4.2.0). Holding Cucci overhead dramatically increases your jump arc for sweeping glides across canyons and rooftops. Cucci follows you to Hyrule Field, Kakariko, and Gerudo Valley, perches on Epona's saddle while you ride, and avoids deep water.</p>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/young-zelda-epona-1280.webp", "Young Zelda galloping on Young Epona across Gerudo Valley under a bright blue sky", "Young Epona unlocks for child characters as soon as Adult Link or Sheik earns Epona.")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/cucci-glide-1280.webp", "Adult Link gliding high above Hyrule Field while holding Cucci the Sightseeing Cucco overhead", "Rent Cucci at Lake Hylia after the Spirit Temple for high-altitude gliding and the Mirage Sea Rug\'n\'Soar minigame.")}\n'
        "  </div>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/epona-cucci-ride-1280.webp", "Link riding Epona at twilight with Cucci perched directly on the horse saddle", "Since v2.3.6b, Cucci rides on Epona\'s saddle so you can travel quickly without losing your gliding companion.")}\n'
        f'  <p>Ready to test Sheik and Zelda in the V4 story? Follow the <a href="{BASE}temple-of-light-and-main-quest/">Temple of Light &amp; Princess\'s Plan walkthrough</a> or check the <a href="{BASE}maps-and-regions/">Mirage Sea map</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["characters"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Playable Sheik, Zelda, Young Epona & Waystone Guide"
    desc = "How to unlock playable Sheik, Adult Zelda, Young Zelda, Young Epona, Cucci super-jump gliding, and the Lake Hylia Waystone in V4.2.0."
    return (
        shell(
            f"{BASE}playable-characters-and-waystone/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/young-zelda-epona-1280.webp",
            fmt="beginner",
        ),
        [q["q"] for q in data["faqs"]["characters"]],
    )


def build_dusklight(data):
    dl = data["dusklight_mod"]
    arenas = data["dusklight_arenas"]
    weapons = data["dusklight_weapons"]
    leg_powers = data["dusklight_legendary_powers"]
    talents = data["dusklight_talents"]

    arena_rows = []
    for a in arenas:
        arena_rows.append(
            f'<tr id="{escape(a["id"])}" data-item-row>'
            f'<td><div class="cell-with-icon">{img_tag(a["icon"], "", cls="row-icon")}<strong>{escape(a["map"])}</strong></div></td>'
            f'<td>{escape(a["mult"])}</td>'
            f'<td>{a["chests"]} chests / {escape(a["pots"])} pots</td>'
            f'<td>{escape(a["elites"])}</td>'
            f'<td>{a["final_hp"]:,} HP</td></tr>'
        )
    arena_rows.append('<tr data-empty-row hidden><td colspan="5">No Dusklight arena matches your search. Click Reset to show all 5 maps.</td></tr>')

    weapon_rows = "".join(
        f'<tr><td><strong>{escape(w["name"])}</strong></td><td>{escape(w["cap"])}</td><td>{escape(w["synergy"])}</td><td>{escape(w["effect"])}</td></tr>'
        for w in weapons
    )

    leg_rows = "".join(
        f'<tr><td><strong>{escape(lp["name"])}</strong></td><td>{escape(lp["requirement"])}</td><td>{escape(lp["effect"])}</td></tr>'
        for lp in leg_powers
    )

    talent_rows = "".join(
        f'<tr><td><strong>{escape(t["name"])}</strong></td><td>{t["ranks"]}</td><td>{escape(t["effect"])}</td></tr>'
        for t in talents
    )

    step_opts = "".join(f'<option value="{v:.1f}">x{v:.1f}</option>' for v in [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0])

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Hyrule Survivors in Dusklight (Dawnlight v5.4.3 Bullet Heaven Guide)</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">Dawnlight v{escape(dl["version"])} (Twilight Princess)</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>Twilight Princess Bullet Heaven:</strong> BeZide\'s <strong>Hyrule Survivors</strong> mode ships inside <code>dawnlight_mod.dusk</code> v{escape(dl["version"])} (<a href="{escape(dl["twilit_url"])}" target="_blank" rel="noopener noreferrer">Twilit Realm</a> / <a href="{escape(dl["github_url"])}" target="_blank" rel="noopener noreferrer">GitHub</a>). Speak to Zelda in Darknut Arena for the <strong>Ordon Sword</strong> before starting a 20-minute run.</p>\n'
        "</div>\n"
        f'{toc_bar([("arenas", f"{len(arenas)} Arenas & Elites"), ("score-calc", "Score Calculator"), ("weapons", f"{len(weapons)} Chest Weapons"), ("legendary-powers", f"{len(leg_powers)} Legendary Powers"), ("talents", f"{len(talents)} Permanent Talents"), ("faq", "FAQ")])}\n'
        '<section id="arenas" aria-labelledby="arenas-h2">\n'
        f'  <h2 id="arenas-h2">All {len(arenas)} Arenas, Timed Elites &amp; Final Boss HP (1x Difficulty)</h2>\n'
        '  <p>At 20:00, new horde spawns and guard respawns stop, and the run continues until all four timed elites (5:00, 10:00, 15:00, and 20:00) are defeated (with an optional Endless continuation after victory). <strong>Darknut Arena</strong> uses its own standalone HP curve (1.00x at 1 min to 28.30x at 20 min), while <strong>Hyrule Field</strong> and the three later maps share the Field curve (1.08x to 67.44x) with cumulative map multipliers (Field x1.00 &rarr; Gerudo Desert x1.10 &rarr; Palace of Twilight x1.21 &rarr; Hyrule Castle Throne Room x1.331).</p>\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="dl-search">Filter arena or boss name</label><input id="dl-search" type="search" placeholder="e.g. Ganondorf, Darknut, Desert, Zant..."></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="dl-reset">Reset</button></div>\n'
        "    </div>\n"
        f'    <p class="tool-status" id="dl-status" aria-live="polite">Showing {len(arenas)} of {len(arenas)} Dusklight arenas</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="dl-arena-table"><thead><tr><th>Arena Map</th><th>HP Curve Multiplier</th><th>Starting 40-Rupee Chests &amp; Pots</th><th>Timed Elites (5 / 10 / 15 / 20 min)</th><th>20:00 Boss HP (1x)</th></tr></thead><tbody>\n'
        f'    {"".join(arena_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/dawnlight-darknut-1280.webp", "Link facing an armored Darknut holding a raised sword inside a stone hall in Dawnlight for Dusklight", "", eager=True)}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/dawnlight-dualwield-1280.webp", "Link wielding two glowing swords in Dawnlight Dual Wield combat mode", "Ordon Sword chest upgrades enable Dual Wield (up to 5 targets and Multi Strike synergies).")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="score-calc" aria-labelledby="calc-h2">\n'
        '  <h2 id="calc-h2">Score, Difficulty Multiplier &amp; Meta XP Calculator</h2>\n'
        "  <p>Dawnlight computes final score as <code>floor((Survival + Kills/Horde + Elites + Levels + WinBonus) &times; (EnemyHP + BossHP + Damage + Speed + Horde) / 5)</code>. Every point converts 1:1 into shared permanent Talent XP (first Unlock Point at 2,000 XP, then 2,500, 3,000, +500 per level).</p>\n"
        '  <div class="tool-panel" id="dl-score-calc">\n'
        '    <div class="tool-controls">\n'
        f'      <div class="tool-field"><label for="calc-enemy-hp">Enemy HP</label><select id="calc-enemy-hp">{step_opts}</select></div>\n'
        f'      <div class="tool-field"><label for="calc-boss-hp">Boss HP</label><select id="calc-boss-hp">{step_opts}</select></div>\n'
        f'      <div class="tool-field"><label for="calc-dmg">Enemy Damage</label><select id="calc-dmg">{step_opts}</select></div>\n'
        f'      <div class="tool-field"><label for="calc-spd">Enemy Speed</label><select id="calc-spd">{step_opts}</select></div>\n'
        f'      <div class="tool-field"><label for="calc-horde">Horde Multiplier</label><select id="calc-horde">{step_opts}</select></div>\n'
        '      <div class="tool-field"><label for="calc-secs">Survival Seconds (0-1200)</label><input id="calc-secs" type="number" min="0" max="1200" value="1200"></div>\n'
        '      <div class="tool-field"><label for="calc-kills">Normal Kills</label><input id="calc-kills" type="number" min="0" value="400"></div>\n'
        '      <div class="tool-field"><label for="calc-elites">Timed Elites (0-4)</label><input id="calc-elites" type="number" min="0" max="4" value="4"></div>\n'
        '      <div class="tool-field"><label for="calc-extra">Extra Guard Elites</label><input id="calc-extra" type="number" min="0" value="0"></div>\n'
        '      <div class="tool-field"><label for="calc-level">Final Run Level</label><input id="calc-level" type="number" min="1" value="20"></div>\n'
        '      <div class="tool-field"><label for="calc-win">Completed Run?</label><select id="calc-win"><option value="yes" selected>Yes (+3,000 base)</option><option value="no">No (Defeat / End Run)</option></select></div>\n'
        "    </div>\n"
        '    <div class="score-metrics" aria-live="polite">\n'
        '      <div class="metric-box"><span class="metric-label">Difficulty Multiplier</span><span class="metric-val" id="out-mult">1.00x</span></div>\n'
        '      <div class="metric-box"><span class="metric-label">Base Points</span><span class="metric-val" id="out-base">12,350</span></div>\n'
        '      <div class="metric-box"><span class="metric-label">Final Score / XP</span><span class="metric-val" id="out-total">12,350 pts</span></div>\n'
        '      <div class="metric-box"><span class="metric-label">Fresh Save Talents</span><span class="metric-val" id="out-meta">+4 Unlock Pts</span></div>\n'
        "    </div>\n"
        "  </div>\n"
        "</section>\n"
        '<section id="weapons" aria-labelledby="weap-h2">\n'
        f'  <h2 id="weap-h2">All {len(weapons)} Chest Items &amp; Weapon Synergies</h2>\n'
        "  <p>You can equip up to <strong>four chest items</strong> per run (Red Potion shares a single slot for up to four bottles; Dual Wield and Shield coexist in separate slots). Replenishing chests scale in cost (20, 25, 32, 41, 52... rupees), while small keys dropped by pots open the next paid chest free.</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Chest Reward</th><th>Max Rank</th><th>Unlocks &amp; Synergies</th><th>Core Scaling Effect</th></tr></thead><tbody>\n'
        f'    {weapon_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="legendary-powers" aria-labelledby="leg-h2">\n'
        f'  <h2 id="leg-h2">All {len(leg_powers)} One-Rank Legendary Weapon Powers</h2>\n'
        "  <p>Each Legendary power below has a single rank, resets every run, and appears only on Legendary level-up cards once its exact prerequisite is active (Fire Edge works directly with the starting melee sword; Shockwave requires both Shield and Shield Attack).</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Legendary Power</th><th>Exact Requirement</th><th>Effect</th></tr></thead><tbody>\n'
        f'    {leg_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="talents" aria-labelledby="tal-h2">\n'
        f'  <h2 id="tal-h2">All {len(talents)} Permanent Hub Talents (Speak to Zelda)</h2>\n'
        "  <p>Spend Unlock Points with Zelda beside the fire bowl in Darknut Arena. Every point can be refunded freely without affecting your XP or high scores. Prioritize <strong>Starting Item</strong>, <strong>Sprint</strong>, <strong>Manual Jump &rarr; Glider</strong>, and <strong>Rerolls/Banishes</strong> first for consistent 20-minute clears.</p>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/dawnlight-glider-1280.webp", "Link gliding above Hyrule Castle rooftops using Dawnlight\'s Glider ability", "Manual Jump and Glider unlock airborne escapes and open Revali\'s Gale (up to 3 charges per run).")}\n'
        '  <div class="table-wrap"><table><thead><tr><th>Permanent Talent</th><th>Max Ranks</th><th>Effect &amp; Prerequisite</th></tr></thead><tbody>\n'
        f'    {talent_rows}\n'
        "  </tbody></table></div>\n"
        f'  <p>Were you actually looking for Hyraald\'s Ocarina of Time DLC mod? Return to the <a href="{BASE}">Hyrule Survivors V4.3.1 hub</a> or jump straight to <a href="{BASE}install-and-fixes/">Ocarina of Time installation</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["dusklight"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Hyrule Survivors in Dusklight (Dawnlight v5.4.3 Guide)"
    desc = f"BeZide's Dusklight Hyrule Survivors v5.4.3 guide: {len(arenas)} arenas, 20 timed elites, {len(weapons)} weapons, {len(talents)} permanent talents & score calculator."
    return (
        shell(
            f"{BASE}dusklight-survivors-mode/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/dawnlight-darknut-1280.webp",
            fmt="database",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["dusklight"]],
    )


def build_trust_and_404(data, email):
    oot = data["oot_mod"]
    dl = data["dusklight_mod"]
    about_main = (
        "<h1>About This Hyrule Survivors Guide</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span></p>\n'
        '<div class="answer-box">\n'
        "  <p>This section on Megabonk.org is an independent, unofficial fan guide covering both active Zelda projects known as <strong>Hyrule Survivors</strong>: Hyraald's Ocarina of Time (Switch 2) expansion mod <em>The Light Between Ages [DLC]</em> and BeZide's Twilight Princess <em>Dawnlight - Survivors</em> bullet-heaven mode.</p>\n"
        "</div>\n"
        "<h2>Independence and Trademark Notice</h2>\n"
        "<p>Megabonk.org is not affiliated with, endorsed by, or sponsored by Nintendo, Hyraald, BeZide, GameBanana, or the Dusklight / Longshot development teams. The Legend of Zelda, Ocarina of Time, and Twilight Princess are trademarks of Nintendo. We do not host ROMs, RomFS dumps, or third-party game files.</p>\n"
        "<h2>How We Verify Guide Data</h2>\n"
        f'<p>Every install step, blueprint room, Temple of Light false-memory answer, character unlock rule, and Dusklight score formula in this section is verified directly against the public GPL-3.0 source code in <code>raald/hyrule-survivors</code> (v{escape(oot["version"])}, updated {escape(oot["release_date"])}), the official GameBanana release page and changelogs, and BeZide\'s open-source <code>BeZide93/dawnlight</code> documentation (v{escape(dl["version"])}, updated {escape(dl["release_date"])}). Interactive filters and the Dusklight score calculator run strictly in browser memory with zero personal data collection.</p>\n'
        "<h2>Sections Covered</h2>\n"
        "<ul>\n"
        f'  <li><a href="{BASE}install-and-fixes/">Install &amp; Compatibility Fixes</a> (Longshot 4+, Fritchii, Python 3.12/3.13, Defender workarounds)</li>\n'
        f'  <li><a href="{BASE}blueprints-and-carpenter-quests/">All 6 Blueprints &amp; 5 Farore\'s Wind Waypoints</a></li>\n'
        f'  <li><a href="{BASE}temple-of-light-and-main-quest/">Temple of Light Walkthrough &amp; V4 Main Quest</a></li>\n'
        f'  <li><a href="{BASE}maps-and-regions/">V4.3.1 Region Maps, Island &amp; 6 Optional Bosses</a></li>\n'
        f'  <li><a href="{BASE}playable-characters-and-waystone/">Playable Sheik, Zelda, Young Epona &amp; Lake Hylia Waystone</a></li>\n'
        f'  <li><a href="{BASE}dusklight-survivors-mode/">Dusklight Dawnlight Hyrule Survivors Mode</a></li>\n'
        "</ul>\n"
        "<h2>Corrections and Updates</h2>\n"
        f'<p>Mod updates arrive rapidly. If a new patch changes a blueprint chest, Temple of Light floor, or Dusklight formula, report the version and details on our <a href="{BASE}contact/">Contact page</a>.</p>\n'
    )
    about_html = shell(
        f"{BASE}about/",
        "About — Hyrule Survivors Guide | Megabonk.org",
        "Editorial scope, open-source verification method, and independence notice for the Hyrule Survivors V4.3.1 and Dusklight guide section on Megabonk.org.",
        about_main,
        "/assets/hyrule-survivors/promo/hero-lake-800.webp",
        trust=True,
    )

    contact_main = (
        "<h1>Contact — Hyrule Survivors Guide</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p>Reach the Megabonk.org editors by email at <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>\n'
        "</div>\n"
        "<h2>What to Include in a Correction</h2>\n"
        "<ul>\n"
        "  <li><strong>Exact mod and version:</strong> Specify whether your note applies to Hyraald's Ocarina of Time DLC (e.g. v4.3.1) or BeZide's Dusklight Dawnlight Survivors mode (e.g. v5.4.3).</li>\n"
        "  <li><strong>Page URL and section:</strong> Link the specific guide page on Megabonk.org and name the blueprint, Temple floor, install error, or arena row that changed.</li>\n"
        "  <li><strong>Loader or platform details:</strong> For install reports, mention whether you used Longshot 4+, Fritchii, Linux AppImage, or the Python CLI.</li>\n"
        "</ul>\n"
        "<h2>Scope Boundaries</h2>\n"
        "<p>We cannot distribute Nintendo ROMs, RomFS dumps, or private save files, and we are not the mod authors. For mod bug reports or source pull requests, contact Hyraald on GameBanana/GitHub or BeZide on Twilit Realm/GitHub directly. Please do not send personal account credentials by email.</p>\n"
    )
    contact_html = shell(
        f"{BASE}contact/",
        "Contact — Hyrule Survivors Guide | Megabonk.org",
        "Contact Megabonk.org editors to report outdated Hyrule Survivors V4.2.0 install steps, blueprint changes, or Dusklight Survivors balance updates.",
        contact_main,
        "/assets/hyrule-survivors/promo/hero-lake-800.webp",
        trust=True,
    )

    e404_main = (
        "<h1>Page Not Found — Hyrule Survivors</h1>\n"
        '<div class="answer-box">\n'
        "  <p>The Hyrule Survivors guide URL you requested does not exist or has moved. Choose one of the verified guides below:</p>\n"
        "</div>\n"
        '<h2 id="available-guides">Available Hyrule Survivors Guides</h2>\n'
        "<ul>\n"
        f'  <li><a href="{BASE}">Hyrule Survivors Guide &amp; Wiki Home</a></li>\n'
        f'  <li><a href="{BASE}install-and-fixes/">Install V4.2.0 (Longshot, Fritchii &amp; Fixes)</a></li>\n'
        f'  <li><a href="{BASE}blueprints-and-carpenter-quests/">All 6 Blueprints &amp; 5 Farore\'s Wind Upgrades</a></li>\n'
        f'  <li><a href="{BASE}temple-of-light-and-main-quest/">Temple of Light Walkthrough &amp; False Memories</a></li>\n'
        f'  <li><a href="{BASE}maps-and-regions/">V4.3.1 Region Maps, Island &amp; 6 Optional Bosses</a></li>\n'
        f'  <li><a href="{BASE}playable-characters-and-waystone/">Playable Sheik, Zelda, Young Epona &amp; Waystone</a></li>\n'
        f'  <li><a href="{BASE}dusklight-survivors-mode/">Dusklight Dawnlight Survivors Mode Guide</a></li>\n'
        "</ul>\n"
    )
    e404_html = shell(
        f"{BASE}404.html",
        "Page Not Found — Hyrule Survivors Guide",
        "Requested Hyrule Survivors page was not found. Browse our verified V4.2.0 and Dusklight Survivors guides.",
        e404_main,
        "/assets/hyrule-survivors/promo/hero-lake-800.webp",
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="hyrule-survivors">Hyrule Survivors guides and local tools</h2>'
        "<p>Updated 22 Dec 2026. The Hyrule Survivors Chronicle Quick Finder, setup path picker, blueprint and Temple of Light filters, "
        "and Dusklight Survivors score calculator run locally in your browser in memory only. They do not store personal data, write browser storage, "
        "transmit input, or access game files or saves. Ordinary Hyrule Survivors guide pages inherit Megabonk.org's existing AdSense "
        "(<code>ca-pub-8830315294299920</code>) and site-wide Umami services described above; section About, Contact, and 404 pages carry no advertising. "
        "External links to GameBanana, GitHub, and Twilit Realm open third-party sites governed by their own policies.</p>"
    )
    pat = re.compile(r'<h2 id="hyrule-survivors">.*?</h2><p>.*?</p>', re.S)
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
    tools_v = asset_hash("assets/hyrule-survivors/tools.js")
    tools_src = f"/assets/hyrule-survivors/tools.js?v={tools_v}"
    tools_pages = [
        "hyrule-survivors/index.html",
        "hyrule-survivors/install-and-fixes/index.html",
        "hyrule-survivors/blueprints-and-carpenter-quests/index.html",
        "hyrule-survivors/temple-of-light-and-main-quest/index.html",
        "hyrule-survivors/dusklight-survivors-mode/index.html",
    ]
    entry = {
        "id": "hyrule-survivors-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-22 Hyrule Survivors /yanjiu local Quick Finder, setup picker, blueprint/Temple filters, and Dusklight score calculator; no network or storage.",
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
    if not cur_ref or cur_ref[:10] < "2026-12-22":
        cfg["change_reference"] = "2026-12-22 hyrule-survivors GAME_HUB (ROADMAP Hyrule Survivors)"
    svcs = cfg.get("integrations", [])
    replaced = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "hyrule-survivors-tools":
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

    all_htmls = sorted((ROOT / "hyrule-survivors").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_hyrule_survivors.py (2026-12-22)."
                if qs
                else "No FAQPage schema applied on this page (2026-12-22)."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'hyrule-survivors').rglob('*.html')) "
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
        f"{SITE}{BASE}install-and-fixes/",
        f"{SITE}{BASE}blueprints-and-carpenter-quests/",
        f"{SITE}{BASE}temple-of-light-and-main-quest/",
        f"{SITE}{BASE}maps-and-regions/",
        f"{SITE}{BASE}playable-characters-and-waystone/",
        f"{SITE}{BASE}dusklight-survivors-mode/",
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
    pages_cfg = load_pages()
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data, pages_cfg)
    inst_html, inst_qs = build_install(data)
    bp_html, bp_qs = build_blueprints(data)
    temple_html, temple_qs = build_temple(data)
    maps_html, maps_qs = build_maps(data)
    char_html, char_qs = build_characters(data)
    dl_html, dl_qs = build_dusklight(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("hyrule-survivors/index.html", home_html, home_qs),
        ("hyrule-survivors/install-and-fixes/index.html", inst_html, inst_qs),
        ("hyrule-survivors/blueprints-and-carpenter-quests/index.html", bp_html, bp_qs),
        ("hyrule-survivors/temple-of-light-and-main-quest/index.html", temple_html, temple_qs),
        ("hyrule-survivors/maps-and-regions/index.html", maps_html, maps_qs),
        ("hyrule-survivors/playable-characters-and-waystone/index.html", char_html, char_qs),
        ("hyrule-survivors/dusklight-survivors-mode/index.html", dl_html, dl_qs),
        ("hyrule-survivors/about/index.html", about_html, []),
        ("hyrule-survivors/contact/index.html", contact_html, []),
        ("hyrule-survivors/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "hyrule-survivors"],
        check=True,
    )

    import register_page as rp

    m = rp.load(ROOT, "hyrule-survivors")
    f404 = ROOT / "hyrule-survivors/404.html"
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
        f"Built {len(outputs)} Hyrule Survivors pages "
        f"(blueprints={len(data['blueprints'])}, waypoints={len(data['farore_waypoints'])}, "
        f"floors={len(data['temple_floors'])}, arenas={len(data['dusklight_arenas'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Hyrule Survivors GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of-updated", action="store_true", help="Compatibility flag for CI zero-drift builds")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
