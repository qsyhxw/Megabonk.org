"""Build the Hyrule Survivors (The Light Between Ages V4.5.2 & Dusklight v5.4.3) GAME_HUB on Megabonk.org.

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
from urllib.parse import quote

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


def img_tag(rel_path, alt="", eager=False, cls="", extra=""):
    w, h = image_dims(rel_path)
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{cls}"' if cls else ""
    extra_attr = f" {extra}" if extra else ""
    return f'<img src="{rel_path}" width="{w}" height="{h}" {loading} alt="{escape(alt, quote=True)}"{cls_attr}{extra_attr}>'


def shot_figure(rel_path, alt, caption="", eager=False):
    return f'<figure class="guide-shot">{img_tag(rel_path, alt, eager=eager)}</figure>'


def action_strip(items):
    cards = []
    for kicker, label, sub, href in items:
        cards.append(
            f'<a class="hs-action-card" href="{escape(href, quote=True)}">'
            f'<span class="hs-action-kicker">{escape(kicker)}</span>'
            f'<strong>{escape(label)}</strong>'
            f'<span class="hs-action-sub">{escape(sub)}</span>'
            "</a>"
        )
    return f'<nav class="hs-action-strip" aria-label="Next-step interactive shortcuts">{"".join(cards)}</nav>'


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
        '      <span class="brand-text"><span class="brand-name">Hyrule Survivors</span><span class="brand-sub">The Light Between Ages V4.5.2 &amp; Dusklight</span></span>\n'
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
    sail_count = len(data["boat_sails"])
    dp_count = len(data["duality_peak_treasures"])

    # Build 8 entry cards from manifest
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

    # Interactive quick finder panels (all deep-linked with ?param= filters/calculators)
    finder_main = "".join(
        f'<div class="hs-finder-item"><strong>{escape(a["act"])}</strong>'
        f'<p>{escape(a["start"])}</p>'
        f'<a href="{BASE}temple-of-light-and-main-quest/#{escape(a["id"])}">Walkthrough &rarr;</a></div>'
        for a in data["main_quest_acts"]
    )
    finder_bp = "".join(
        f'<div class="hs-finder-item"><strong>{escape(b["code"])} ({escape(b["age"])})</strong>'
        f'<p>{escape(b["location"])}</p>'
        f'<a href="{BASE}blueprints-and-carpenter-quests/?site={quote(b["site"])}&amp;age={quote(b["age"])}#{escape(b["id"])}">Filter {escape(b["site"])} ({escape(b["age"])}) &rarr;</a></div>'
        for b in data["blueprints"]
    )
    finder_floors = "".join(
        f'<div class="hs-finder-item"><strong>{escape(f["floor"])}: {escape(f["theme"])}</strong>'
        f'<p>{escape(f["enemies"])}</p>'
        f'<a href="{BASE}temple-of-light-and-main-quest/?floor={quote(f["floor"])}#{escape(f["id"])}">Filter {escape(f["floor"])} &rarr;</a></div>'
        for f in data["temple_floors"]
    )
    finder_v452 = (
        f'<div class="hs-finder-item"><strong>Duality Snow &amp; Ash Peak</strong>'
        f'<p>Zora\'s Fountain entry, Fire/Ice Arrow summit eye swap, {dp_count} caches &amp; Forgotten Codex.</p>'
        f'<a href="{BASE}duality-peak/?ice=Red%20Ice#duality-chests">Filter Red Ice caches &rarr;</a></div>'
        f'<div class="hs-finder-item"><strong>Goron Bowl Roll (64-Pt Calc)</strong>'
        f'<p>27 White (1 pt) + 16 Blue (3 pts) Tektites + remaining seconds. Beat 64 pts for Peak\'s Breeze.</p>'
        f'<a href="{BASE}duality-peak/?preset=safe-64#goron-bowl-calc">Open 64-pt calculator &rarr;</a></div>'
        f'<div class="hs-finder-item"><strong>Outset Islet &amp; All {sail_count} Boat Sails</strong>'
        f'<p>Buy Outset Islet (640 rupees, 236-rupee crest refund) and track all {sail_count} unlockable sails.</p>'
        f'<a href="{BASE}dusk-island-and-sails/?source=Minigame#all-sails">Filter minigame sails &rarr;</a></div>'
        f'<div class="hs-finder-item"><strong>Dusk Island Lighthouse &amp; Cipher</strong>'
        f'<p>4 tide-randomized groves (32 lineups each) + 3 tower flights for the Dusk Cipher.</p>'
        f'<a href="{BASE}dusk-island-and-sails/?zone=Lighthouse#dusk-gauntlet">Inspect lighthouse tiers &rarr;</a></div>'
    )
    finder_setup = "".join(
        f'<div class="hs-finder-item"><strong>{escape(s["platform"])}</strong>'
        f'<p>{escape(s["file"])} &middot; {escape(s["status"])}</p>'
        f'<a href="{BASE}install-and-fixes/?platform={quote(s["id"])}#setup-picker">Preselect this setup &rarr;</a></div>'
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
        ("Setup & Compatibility", "Longshot 4.3.1 split .lsmod pairs, Windows Python/EXE builders, Fritchii RomFS dumps, Rule 37 & V4 save resets.", ["setup"]),
        ("V4.5.2 Quests & Light Temple", "All 6 carpenter blueprints, 5 Farore's Wind waypoints, 6-floor Temple of Light false memories, and The Princess's Plan.", ["blueprints", "temple"]),
        ("Peaks, Islands, Characters & Dusklight", "Duality Peak (Snow/Ash & Goron Bowl Roll), Outset Islet & Dusk Island (6 sails), official maps, playable Sheik/Zelda, and Dawnlight v5.4.3.", ["maps", "characters", "dusklight"]),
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
        f'  {img_tag("/assets/hyrule-survivors/promo/hero-lake-1280.webp", "Adult Link wearing the blue Zora Tunic overlooking Lake Hylia and Death Mountain in Hyrule Survivors V4.5.2", eager=True, cls="hs-hero-bg")}\n'
        '  <div class="hs-hero-inner">\n'
        "    <div>\n"
        '      <span class="hs-hero-kicker">Unofficial Fan Guide &middot; Twin-Mod Hub</span>\n'
        "      <h1>Hyrule Survivors Guide &amp; Wiki (The Light Between Ages V4.2.0)</h1>\n"
        f'      <p class="hs-hero-lead">Complete guides for Hyraald\'s Ocarina of Time Switch 2 DLC mod v{escape(oot["version"])} ({bp_count} blueprints, {wp_count} Farore waypoints, {fl_count}-floor Temple of Light, Duality Peak Snow/Ash, Outset Islet &amp; {sail_count} sails, Dusk Island, {ch_count} playable characters) plus BeZide\'s Dusklight {ar_count}-arena Survivors mode.</p>\n'
        '      <div class="hs-status-strip">\n'
        f'        <span>OoT DLC v{escape(oot["version"])}</span>\n'
        f'        <span>Dawnlight v{escape(dl["version"])}</span>\n'
        '        <span>Free Open-Source Mods</span>\n'
        f'        <span>Updated {escape(data["updated"])}</span>\n'
        "      </div>\n"
        '      <div class="hs-hero-actions">\n'
        f'        <a class="btn-primary" href="{BASE}install-and-fixes/?platform=lsmod-split#setup-picker">Install V{escape(oot["version"])}</a>\n'
        f'        <a class="btn-secondary" href="{BASE}duality-peak/">Duality Peak &amp; Sails</a>\n'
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
        '    <a href="#guides">8 Core Guides</a>\n'
        '    <a href="#chronicle-finder">Quick Finder</a>\n'
        '    <a href="#updates">V4.5.2 Changes</a>\n'
        '    <a href="#mod-compare">OoT vs Dusklight</a>\n'
        '    <a href="#guide-groups">All Sections</a>\n'
        '    <a href="#faq">FAQ</a>\n'
        "  </nav>\n"
        '  <section id="guides" class="hs-entries-section" data-hub-entries aria-labelledby="guides-h2">\n'
        '    <h2 id="guides-h2">Core Hyrule Survivors Guides</h2>\n'
        f'    <div class="hs-entries-grid">{"".join(cards_html)}</div>\n'
        "  </section>\n"
        '  <section id="chronicle-finder" aria-labelledby="finder-h2">\n'
        '    <h2 id="finder-h2">V4.5.2 Chronicle Quick Finder</h2>\n'
        '    <div class="tool-panel">\n'
        '      <p>Switch tabs to jump directly into pre-filtered calculators, Duality Peak &amp; 6-sail guides, blueprint rooms, Temple of Light floors, or Longshot 4.3.1 setup commands.</p>\n'
        '      <div class="chip-row" role="group" aria-label="Quick finder categories">\n'
        '        <button type="button" class="chip-btn is-active" data-hs-tab="main" aria-pressed="true">V4 Main Quest (3 Acts)</button>\n'
        '        <button type="button" class="chip-btn" data-hs-tab="v452" aria-pressed="false">V4.5.2 Peaks &amp; Sails</button>\n'
        f'        <button type="button" class="chip-btn" data-hs-tab="blueprints" aria-pressed="false">All {bp_count} Blueprints</button>\n'
        f'        <button type="button" class="chip-btn" data-hs-tab="temple" aria-pressed="false">Temple Floors (1-{fl_count})</button>\n'
        '        <button type="button" class="chip-btn" data-hs-tab="setup" aria-pressed="false">Installer Packages</button>\n'
        "      </div>\n"
        f'      <div class="hs-finder-grid" data-hs-panel="main">{finder_main}</div>\n'
        f'      <div class="hs-finder-grid" data-hs-panel="v452" hidden>{finder_v452}</div>\n'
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
        '    <p>Players searching for Hyrule Survivors land on two active open-source Zelda mods (OoT DLC updated Dec 30, 2026 to v4.5.2; Dusklight Dawnlight v5.4.3 updated Dec 20, 2026). Check the table below so you download the right package for your base game.</p>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Project</th><th>Creator &amp; Version</th><th>Base Game</th><th>Core Gameplay</th><th>Official Download</th></tr></thead><tbody>\n'
        f'      <tr><td><strong>The Light Between Ages [DLC] (Hyrule Survivors V4)</strong></td><td>Hyraald &middot; v{escape(oot["version"])}</td><td>Ocarina of Time (Switch 2 / Longshot 4.3.1 / Fritchii)</td><td>2 main quests, 2 carpenter side quests, Duality Peak (Snow &amp; Ash), Outset Islet &amp; Dusk Island, {sail_count} custom sails, 4 mini-games, 6-floor Temple of Light, playable Sheik &amp; Zelda</td><td><a href="{escape(oot["github_url"])}" target="_blank" rel="noopener noreferrer">GitHub v4.5.2</a> &middot; <a href="{escape(oot["gamebanana_url"])}" target="_blank" rel="noopener noreferrer">GameBanana</a></td></tr>\n'
        f'      <tr><td><strong>Dawnlight: Hyrule Survivors Mode</strong></td><td>BeZide &middot; v{escape(dl["version"])}</td><td>Twilight Princess (Dusklight PC &amp; Mobile)</td><td>20-minute bullet-heaven arena mode, {ar_count} maps, 20 timed elites, {weap_count} chest weapons, 23 permanent talents &amp; <a href="{BASE}dusklight-survivors-mode/?preset=field-2x#score-calc">shareable score calculator</a></td><td><a href="{escape(dl["twilit_url"])}" target="_blank" rel="noopener noreferrer">Twilit Realm v5.4.3</a></td></tr>\n'
        "    </tbody></table></div>\n"
        "  </section>\n"
        '  <section id="guide-groups" aria-labelledby="groups-h2">\n'
        '    <h2 id="groups-h2">Browse by Section</h2>\n'
        f'    <div class="card-grid">{"".join(groups_html)}</div>\n'
        "  </section>\n"
        f'  {faq_section(data["faqs"]["home"])}\n'
        "</div>\n"
    )
    # Protected TDK (00 §5A)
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
        f'  <p><strong>Fastest clean setup for v{escape(oot["version"])} (Longshot 4.3.1 stable):</strong> Clone or download the GPL-3.0 source from the <a href="{escape(oot["github_url"])}" target="_blank" rel="noopener noreferrer">official Hyraald GitHub repository</a> (GameBanana remains on Rule 37 moderation hold), create a Python 3.12 virtual environment with <code>mmh3==5.3.1</code>, and run <code>installers/build_longshot_452.py</code> against your unmodified 1.1.1 RomFS and Longshot 4.3.1 builder. Disable all older versions, then enable <strong>Assets 4.5.2</strong> first and <strong>Main 4.5.2</strong> second.</p>\n'
        "</div>\n"
        + action_strip([
            ("Direct Picker", "Longshot 4.3.1 Split .lsmod", "Preselect two-package v4.5.2 build command", f"{BASE}install-and-fixes/?platform=lsmod-split#setup-picker"),
            ("Defender-Safe", "Windows Python Patcher", "Preselect unsigned-EXE workaround", f"{BASE}install-and-fixes/?platform=win-python#setup-picker"),
            ("New in V4.5.2", "Duality Peak Walkthrough", "Snow Peak, Ash Peak & Goron Bowl Roll", f"{BASE}duality-peak/?ice=Red%20Ice#duality-chests"),
            ("New in V4.5.2", "Outset Islet & 6 Sails", "Buy your island & clear Dusk Island", f"{BASE}dusk-island-and-sails/?source=Minigame#all-sails"),
        ])
        + '\n<div class="table-wrap" id="setup-table"><table><thead><tr><th>Platform</th><th>Loader / Emulator</th><th>Package</th><th>Release Status</th><th>Time &amp; Temp Space</th></tr></thead><tbody>\n'
        f'{"".join(pkg_rows)}\n'
        "</tbody></table></div>\n"
        f'{toc_bar([("setup-picker", "Setup Path Picker"), ("windows-longshot", "Longshot 4.3.1 Split"), ("fritchii-emulators", "Fritchii & Emulators"), ("fixes", "Common Error Fixes"), ("v4-upgrade", "Upgrading V2/V3/V4 Saves"), ("faq", "FAQ")])}\n'
        '<section id="setup-picker" aria-labelledby="picker-h2">\n'
        '  <h2 id="picker-h2">Interactive Setup Path Picker (Shareable URL)</h2>\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="hs-setup-select">Choose your OS and loader</label>'
        f'<select id="hs-setup-select">{"".join(pkg_opts)}</select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="hs-setup-share">Copy Share Link</button></div>\n'
        "    </div>\n"
        '    <p class="share-status" id="hs-setup-share-status" aria-live="polite"></p>\n'
        '    <div class="result-card" id="hs-setup-output" aria-live="polite">Select a platform above to highlight the matching package and build command.</div>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="windows-longshot" aria-labelledby="win-h2">\n'
        '  <h2 id="win-h2">Longshot 4.3.1 Stable Split .lsmod &amp; Windows Python Builder</h2>\n'
        "  <p>Hyrule Survivors v4.5.2 generates its overlay locally from your own unmodified <code>Product.111</code> Ocarina of Time RomFS so no copyrighted game assets are distributed. Because Longshot enforces a 1,024-declaration limit per package, v4.5.2 builds a matched two-package pair inside <code>dist/longshot-split/</code>.</p>\n"
        "  <ol>\n"
        "    <li><strong>Disable all older Hyrule Survivors versions</strong> (both legacy folders like <code>local~hyrulesurvivors</code> and older <code>.lsmod</code> archives) and close Longshot Launcher.</li>\n"
        "    <li><strong>Install Python 3.12 and dependencies</strong> inside a fresh virtual environment from the GitHub source folder (<code>requirements.txt</code> plus <code>mmh3==5.3.1</code>).</li>\n"
        "    <li><strong>Run <code>installers/build_longshot_452.py</code></strong> pointing <code>--romfs</code> at your unmodified 1.1.1 <code>romfs</code> folder and <code>--builder</code> at <code>longshot-builder-v4.3.1</code> (the first run fetches the pinned AINB compiler).</li>\n"
        "    <li><strong>Load the pair in strict order:</strong> enable <code>hyraald.the-light-between-ages-assets_4.5.2.lsmod</code> first, then enable <code>hyraald.the-light-between-ages_4.5.2.lsmod</code>.</li>\n"
        "    <li><strong>Need a native folder instead?</strong> Run <code>python3 installers/build_python.py</code> (or <code>build_patch.py</code> for the manual <code>START_HERE.html</code> ZIP) and use <code>Install for Longshot.cmd</code> or <code>Install for Emulators.cmd</code>.</li>\n"
        "  </ol>\n"
        '  <div class="callout-warn"><strong>Windows Defender EXE flag:</strong> Because <code>HylianSurvivors-Setup.exe</code> is unsigned, Windows Security frequently flags it. Use the Longshot 4.3.1 <code>.lsmod</code> builder or Python patcher above, or compile the EXE locally from the <a href="https://github.com/raald/hyrule-survivors" target="_blank" rel="noopener noreferrer">Hyraald GitHub repository</a> via <code>py installers/build_windows.py</code>.</div>\n'
        "  <h3>Longshot 4.3.1 PowerShell &amp; Linux Commands (v4.5.2)</h3>\n"
        '  <pre><code># Windows PowerShell (Python 3.12):\npy -3.12 -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r mod-source\\MarketRowBehindWindmill\\requirements.txt mmh3==5.3.1\n.\\.venv\\Scripts\\python.exe installers\\build_longshot_452.py --romfs "D:\\Game\\romfs" --builder "D:\\Tools\\longshot-builder-v4.3.1-windows-x64.exe"\n\n# Linux / Steam Deck Desktop Mode:\npython3.12 -m venv .venv\n.venv/bin/python -m pip install -r mod-source/MarketRowBehindWindmill/requirements.txt mmh3==5.3.1\n.venv/bin/python installers/build_longshot_452.py --romfs "/path/to/romfs" --builder "/path/to/longshot-builder"</code></pre>\n'
        "</section>\n"
        '<section id="fritchii-emulators" aria-labelledby="emu-h2">\n'
        '  <h2 id="emu-h2">Fritchii, Emulators &amp; Existing Build Reuse</h2>\n'
        f'  {shot_figure("/assets/hyrule-survivors/store-ui/install-4steps-1280.webp", "Official four-step visual installer walkthrough showing Dump the RomFS, Build the mod Manual tab, Game settings, and enabling local~hyrulesurvivors in Fritchii", "", eager=True)}\n'
        "  <ol>\n"
        "    <li><strong>Dump a complete unmodified RomFS:</strong> Right-click Ocarina of Time in Fritchii or your emulator and select <em>Dump RomFS</em>. Confirm the exported folder contains <code>Pack</code>, <code>RSDB</code>, <code>Event</code>, <code>Product.111</code> actor tables, and <code>Model/Land_HrlCity_PotsRoom.Land_HrlCity_PotsRoom.bfres.zs</code>.</li>\n"
        "    <li><strong>Run the builder in Manual mode:</strong> Use <code>Install for Emulators.cmd</code> (or <code>installers/build_patch.py</code>), point it to your dumped <code>romfs</code> folder, and pick a destination folder.</li>\n"
        "    <li><strong>Audit or reuse a 4.5.2 overlay:</strong> Pass <code>--count-only</code> instead of <code>--builder</code> to check Longshot's 1,024-declaration budget, or pass <code>--from-build /path/to/mod</code> to repack an existing 4.5.2 folder containing <code>BUILD.json</code> and <code>romfs/</code>.</li>\n"
        "  </ol>\n"
        "</section>\n"
        '<section id="fixes" aria-labelledby="fixes-h2">\n'
        '  <h2 id="fixes-h2">Common Install Errors &amp; Troubleshooting</h2>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Symptom / Error</th><th>Root Cause</th><th>Verified Fix</th></tr></thead><tbody>\n'
        f'    {fix_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="v4-upgrade" aria-labelledby="upg-h2">\n'
        '  <h2 id="upg-h2">Upgrading a V2, V3, or Early V4 Save to V4.5.2</h2>\n'
        "  <p>You do not need to start a brand-new save file when upgrading from earlier versions of Hyrule Survivors to The Light Between Ages v4.5.2. After replacing old folders with your fresh Assets + Main v4.5.2 build:</p>\n"
        "  <ol>\n"
        "    <li>Load your existing Adult Link save in Kakariko Village and enter <strong>Impa's house</strong>.</li>\n"
        "    <li>Inspect the <strong>knife inside Impa's house</strong> and choose <strong>Restart Light Temple</strong> if you are upgrading from V2/V3 to replay the V4 finale and Mirage Sea handoff.</li>\n"
        f'    <li>Inside the temple, use the floor medallion\'s <strong>Next Floor</strong> option to skip cleared basements—or jump straight to <a href="{BASE}temple-of-light-and-main-quest/?floor=Floor%206#floor-6">Floor 6 in the Temple filter</a>, head to Zora\'s Fountain for <a href="{BASE}duality-peak/">Duality Peak</a>, or sail Mirage Sea for <a href="{BASE}dusk-island-and-sails/">Outset Islet &amp; Dusk Island</a>.</li>\n'
        "  </ol>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/kakariko-houses-night-1280.webp", "Adult Kakariko Village at night with the windmill and rebuilt market row structures loaded in Hyrule Survivors V4.5.2")}\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["install"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    # Protected TDK (00 §5A)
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
        + action_strip([
            ("Quick Filter", "Kakariko (Saburo A/B/E)", "Show only Kakariko hillside blueprints", f"{BASE}blueprints-and-carpenter-quests/?site=Kakariko#bp-database"),
            ("Quick Filter", "Lake Hylia (Jiro C/D/F)", "Filter Fishing Hall & Mirage Sea bridges", f"{BASE}blueprints-and-carpenter-quests/?site=Lake%20Hylia#bp-database"),
            ("Sail Link", "Hammer Hall -> Majora Sail", "Blueprint D unlocks the Majora's Swath minigame", f"{BASE}dusk-island-and-sails/?sail=Majora#all-sails"),
            ("Main Story", "Temple Floor 2 Boomerang", "Jump to Floor 2 false memories & boss fix", f"{BASE}temple-of-light-and-main-quest/?floor=Floor%202#floor-2"),
        ])
        + f'\n{toc_bar([("bp-database", f"All {len(bps)} Blueprints"), ("farore-upgrades", f"{len(wps)} Farore Waypoints"), ("pedestal-secrets", "Seal Clues & Instant Build"), ("faq", "FAQ")])}\n'
        '<section id="bp-database" aria-labelledby="bp-h2">\n'
        f'  <h2 id="bp-h2">All {len(bps)} Blueprint Locations (Filterable Table)</h2>\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="bp-search">Search blueprint or dungeon</label><input id="bp-search" type="search" placeholder="e.g. Shadow, Fire, Jiro, Bridges..."></div>\n'
        '      <div class="tool-field"><label for="bp-site">Village / Site</label><select id="bp-site"><option value="all">All Sites</option><option value="Kakariko">Kakariko (Saburo)</option><option value="Lake Hylia">Lake Hylia (Jiro)</option></select></div>\n'
        '      <div class="tool-field"><label for="bp-age">Required Age</label><select id="bp-age"><option value="all">Child &amp; Adult</option><option value="Child">Child</option><option value="Adult">Adult</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="bp-reset">Reset</button></div>\n'
        "    </div>\n"
        '    <div class="tool-actions">\n'
        f'      <p class="tool-status" id="bp-status" aria-live="polite" style="margin:0;">Showing {len(bps)} of {len(bps)} blueprints</p>\n'
        '      <button type="button" class="btn-secondary" id="bp-share">Copy Share Link</button>\n'
        '      <span class="share-status" id="bp-share-status" aria-live="polite"></span>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="table-wrap"><table id="bp-table"><thead><tr><th>Blueprint</th><th>Carpenter</th><th>Age</th><th>Exact Room / Location</th><th>Unlock Prerequisite</th><th>What It Builds</th></tr></thead><tbody>\n'
        f'    {"".join(bp_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/lakeside-quest-ui-1280.webp", "Threads of Time quest log showing Hylian Lakeside Homes with Upgrades found 1 of 2 in Gerudo lands", "", eager=True)}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/farore-waypoint-1280.webp", "Link holding up a green crystal beside a chest with the notification New Waypoint added to Farore\'s Wind")}\n'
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
        f'    <div class="info-card"><h3>Blueprint E Heat Run &amp; Blueprint F Bridges</h3><p>After handing Saburo Blueprints A and B, accept his key to open the locked chest right beside him for the <strong>Fire Temple waypoint</strong>. Warp as Child Link, take the lift by the scarecrow, climb both ladders to Room 8 before the heat timer expires for Blueprint E. For Lake Hylia bridges (Blueprint F), find the <strong>Lakeside Chest Small Key</strong> to open the locked chest beside Jiro—connecting directly to <a href="{BASE}dusk-island-and-sails/">Outset Islet &amp; Mirage Sea</a>.</p></div>\n'
        '    <div class="info-card"><h3>Instant Builds &amp; Structure Reset</h3><p>Handing in a blueprint normally completes after leaving and reloading the area, or you can pay <strong>500 Rupees</strong> for an instant build. To reset side-quest builds or toggle off the Kakariko elevator, restored water, or half the lakeside houses, step on the <strong>reset pedestal uphill left of the Kakariko windmill</strong>.</p></div>\n'
        "  </div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/kakariko-minigame-1280.webp", "Rebuilt red-roofed house in Adult Kakariko Village with NPCs and a Your best time 00:59.53 minigame readout")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/kakariko-houses-night-1280.webp", "Overview of the rebuilt Kakariko Village windmill and market houses at night")}\n'
        "  </div>\n"
        f'  <p>Building the Lake Hylia Community Hall (Blueprint D) also unlocks <strong>Hammer Hall</strong> for the <a href="{BASE}dusk-island-and-sails/?sail=Majora#all-sails">Majora\'s Swath boat sail</a>. Ready for the main story or new peaks instead? Open the <a href="{BASE}temple-of-light-and-main-quest/">Temple of Light walkthrough</a> or explore <a href="{BASE}duality-peak/">Duality Peak (Snow &amp; Ash)</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["blueprints"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    # Protected TDK (00 §5A)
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
        "  <p><strong>Direct Temple of Light route:</strong></p>\n"
        "  <ol>\n"
        "    <li>Enter behind the Kakariko Windmill as Adult Link, talk to all 6 Sages, and shoot the Triforce with a Light Arrow.</li>\n"
        "    <li>Open both Floor 1 chests to upgrade <strong>Nayru's Love</strong> (Change Age + Sage's Help) and expose one Child + one Adult lie on Floors 1-4.</li>\n"
        "    <li>Use Child Link's <strong>Boomerang</strong> on Floor 2 and clear 16 Stalchildren on Floor 6.</li>\n"
        "  </ol>\n"
        "</div>\n"
        + action_strip([
            ("Floor Filter", "Floor 2 Boomerang Boss", "Jump directly to Floor 2 false memories & fix", f"{BASE}temple-of-light-and-main-quest/?floor=Floor%202#floor-2"),
            ("Floor Filter", "Floor 6 (16 Stalchildren)", "Jump to Floor 6 dual-beam mirror solution", f"{BASE}temple-of-light-and-main-quest/?floor=Floor%206#floor-6"),
            ("After Temple", "Outset Islet & Dusk Island", "Buy island, unlock 6 sails & Dusk Cipher", f"{BASE}dusk-island-and-sails/?zone=Lighthouse#dusk-gauntlet"),
            ("V4.5.2 Side", "Duality Peak (Snow & Ash)", "Forgotten Codex for Impa & Goron Bowl Roll", f"{BASE}duality-peak/?ice=Red%20Ice#duality-chests"),
        ])
        + f'\n{shot_figure("/assets/hyrule-survivors/frames/light-temple-hall-1280.webp", "Adult Link and Sheik standing beside two glowing chests inside the Temple of Light entrance hall", "", eager=True)}\n'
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
        '    <div class="tool-actions">\n'
        f'      <p class="tool-status" id="temple-status" aria-live="polite" style="margin:0;">Showing {len(floors)} of {len(floors)} Temple of Light floors</p>\n'
        '      <button type="button" class="btn-secondary" id="temple-share">Copy Share Link</button>\n'
        '      <span class="share-status" id="temple-share-status" aria-live="polite"></span>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="table-wrap"><table id="temple-table"><thead><tr><th>Floor</th><th>Enemies / Boss</th><th>Child False Memory (Expose)</th><th>Adult False Memory (Expose)</th><th>Key Puzzle &amp; Solution</th></tr></thead><tbody>\n'
        f'    {"".join(floor_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/light-temple-nayru-1280.webp", "Floor 2 Temple of Light battle against the green Jabu-Jabu tentacle showing the Use Nayru\'s Love menu with Change Age, Sage\'s Help, and Protect me")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/light-temple-mirror-1280.webp", "Temple of Light lower chamber showing rotating light mirror globe and illuminated golden floor circuit")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="princess-plan" aria-labelledby="plan-h2">\n'
        '  <h2 id="plan-h2">The Princess\'s Plan: 3 Fairy Fountains &amp; 4 Castle Days</h2>\n'
        "  <p>Once Sheik pulls Link into Mirage Sea after the Temple of Light, let Sheik take over and speak to Impa by the tent. Cleanse the three Great Fairy Fountains in any order:</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Fountain Trial</th><th>Location</th><th>Guardians to Defeat</th><th>Prep Tip</th></tr></thead><tbody>\n'
        '    <tr><td><strong>River Spring</strong></td><td>Zora\'s Fountain (Adult)</td><td>5 Freezards in a semicircle</td><td>Equip Zora Tunic on Sheik if needed; clear outer Freezards first to avoid freeze locks. Also near the <a href="/hyrule-survivors/duality-peak/">Duality Snow Peak arch</a>.</td></tr>\n'
        '    <tr><td><strong>Desert Spring</strong></td><td>Desert Colossus (Adult)</td><td>1 Black Iron Knuckle</td><td>Bait the slow axe overhead swing and counter with Sheik\'s faster knife combo.</td></tr>\n'
        '    <tr><td><strong>Mountain Summit</strong></td><td>Death Mountain Trail Summit (Adult)</td><td>4 initial + 3 reinforcement Wallmasters (7 total)</td><td>Wear Goron Tunic on Sheik; watch for ceiling shadows on the delayed second wave.</td></tr>\n'
        "  </tbody></table></div>\n"
        f'  <p>After cleansing all three springs, return to Impa at Mirage Sea and rest in the tent bed. You will live through <strong>4 days inside Hyrule Castle as Princess Zelda</strong> before playing the <strong>Song of Time</strong> to reunite Link and Zelda at Mirage Sea for the Desert Province final duel. While at Mirage Sea, bring Impa the <a href="{BASE}dusk-island-and-sails/#dusk-gauntlet">Dusk Cipher from Dusk Island</a> and the <a href="{BASE}duality-peak/?ice=Red%20Ice#duality-chests">Forgotten Codex from Ash Peak</a>.</p>\n'
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/sheik-castle-battle-1280.webp", "Playable Sheik dueling a dark enemy with glowing red light effects inside Hyrule Castle hall")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/zelda-castle-bed-1280.webp", "Princess Zelda standing beside a glowing castle bed with the prompt Zelda can travel through time here: Back to Kakariko or Day 4")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="stuck-tips" aria-labelledby="stuck-h2">\n'
        '  <h2 id="stuck-h2">Skipping Floors &amp; Unsticking Temple Rooms</h2>\n'
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/light-temple-floors-1280.webp", "Temple of Light floor medallion menu with Darunia standing beside Link showing Leave the Temple, Previous Floor, Next Floor, and Cancel")}\n'
        '    <div class="info-card"><h3>Recovery Safeguards Built Into the Mod</h3><ul><li><strong>Glitched temple room:</strong> Step onto the small backup teleport tucked in the corner by the entrance.</li><li><strong>Restarting V4 finale:</strong> Check the knife inside Impa\'s house in Kakariko and pick <em>Restart Light Temple</em>, then use <em>Next Floor</em> to skip completed floors.</li><li><strong>Stuck as Sheik after talking to Sages:</strong> Shoot the courtyard Triforce with a Light Arrow, or swap back to Link in Kakariko / at the <a href="/hyrule-survivors/playable-characters-and-waystone/">Lake Hylia Waystone</a>.</li></ul></div>\n'
        "  </div>\n"
        "</section>\n"
        f'{faq_section(data["faqs"]["temple"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    # Protected TDK (00 §5A)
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


def build_duality_peak(data):
    """Single-entity deep guide #1: Duality Peak (Snow Peak & Ash Peak) + Goron Bowl Roll 64-pt calculator."""
    treasures = data["duality_peak_treasures"]

    t_rows = []
    for t in treasures:
        t_rows.append(
            f'<tr id="{escape(t["id"])}" data-item-row data-filter-a="{escape(t["peak"])}" data-filter-b="{escape(t["ice"])}">'
            f'<td><strong>{escape(t["name"])}</strong></td>'
            f'<td><span class="ver-pill">{escape(t["peak"])}</span></td>'
            f'<td>{escape(t["ice"])}</td>'
            f'<td>{escape(t["location"])}</td>'
            f'<td>{escape(t["requirement"])}</td>'
            f'<td>{escape(t["reward"])}</td></tr>'
        )
    t_rows.append('<tr data-empty-row hidden><td colspan="6">No Duality Peak cache matches your filter. Click Reset to view all 9 caches.</td></tr>')

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Duality Peak Guide: Snow &amp; Ash Peak, Blue Fire Caches &amp; Goron Bowl Roll</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(data["oot_mod"]["version"])}</span></p>\n'
        '<div class="answer-box">\n'
        "  <p><strong>Direct Duality Peak route (v4.4.0-v4.5.2):</strong></p>\n"
        "  <ol>\n"
        "    <li>Enter <strong>Duality Snow Peak</strong> via the stone arch at <strong>Zora's Fountain</strong> (Child or Adult) and bottle <strong>Blue Fire</strong> at the summit basin.</li>\n"
        "    <li>Shoot the summit <strong>Ice Eye</strong> with a <strong>Fire Arrow</strong> to shift to <strong>Duality Ash Peak</strong> (use an <strong>Ice Arrow</strong> on Ash Peak's Flame Eye to freeze it back), then melt Red Ice for the <strong>Forgotten Codex</strong>.</li>\n"
        "    <li>Score <strong>64+ points in 60 seconds</strong> at Snow Peak's <strong>Goron Bowl Roll</strong> to unlock <strong>Peak's Breeze</strong> sail.</li>\n"
        "  </ol>\n"
        "</div>\n"
        + action_strip([
            ("Calculator", "Goron Bowl 64-Pt Planner", "Preload safe 64-pt route & copy URL", f"{BASE}duality-peak/?preset=safe-64#goron-bowl-calc"),
            ("Cache Filter", "Filter 4 Red Ice Caches", "Blue Fire & Forgotten Codex chests", f"{BASE}duality-peak/?ice=Red%20Ice#duality-chests"),
            ("Boat Sail", "Peak's Breeze Sail Rack", "Equip on Outset Islet + 5 other sails", f"{BASE}dusk-island-and-sails/?sail=Peaks#all-sails"),
            ("V4.5.2 Setup", "Longshot 4.3.1 Split .lsmod", "Install v4.5.2 to unlock winding peaks", f"{BASE}install-and-fixes/?platform=lsmod-split#setup-picker"),
        ])
        + f'\n{shot_figure("/assets/hyrule-survivors/frames/duality-snow-entrance-1280.webp", "Link running through the stone arch entrance of Duality Snow Peak with the v4.5.1 in-game region map screen visible in the corner", "", eager=True)}\n'
        f'{toc_bar([("peak-entry", "Access & Arrow Eye Swaps"), ("duality-chests", f"All {len(treasures)} Caches & Codex"), ("goron-bowl-calc", "Goron Bowl Roll (64-Pt Calc)"), ("mansion-shortcut", "Mansion Garden & Map Screen"), ("faq", "FAQ")])}\n'
        '<section id="peak-entry" aria-labelledby="dp-entry-h2">\n'
        '  <h2 id="dp-entry-h2">How to Reach Duality Snow Peak &amp; Switch to Ash Peak</h2>\n'
        "  <p>Added in v4.4.0 and expanded with winding rock-tunnel approaches, first-visit cinematics, and dedicated in-game map screens in v4.5.1-v4.5.2, <strong>Duality Peak</strong> is a twin-state mountain region with two mirrored layouts: frozen <strong>Duality Snow Peak</strong> and volcanic <strong>Duality Ash Peak</strong>.</p>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/duality-snow-slopes-1280.webp", "Sheik overlooking the snowy slopes and yellow course flags of Duality Snow Peak")}\n'
        '  <div class="table-wrap"><table><thead><tr><th>Mountain State</th><th>Entry / Trigger</th><th>Elemental Eye Target</th><th>Unlocked Connections &amp; Key Items</th></tr></thead><tbody>\n'
        '    <tr><td><strong>Duality Snow Peak</strong></td><td>Walk through the recessed stone passage at <strong>Zora\'s Fountain</strong> (Child or Adult) along the winding Fountain Trail.</td><td>Shoot <code>SnowMountain_IceEye</code> at the summit with a <strong>Fire Arrow</strong> to trigger <code>SnowMountain_Thaw</code>.</td><td>Refillable Summit Blue Fire Basin, 4 Snow/Rime caches, 5 mountain Goron residents, and <strong>Goron Bowl Roll</strong> minigame.</td></tr>\n'
        '    <tr><td><strong>Duality Ash Peak</strong></td><td>Arrive at the summit immediately after thawing Snow Peak, or enter from Kakariko\'s <strong>Mansion Garden</strong> north lane once unlocked.</td><td>Shoot <code>BurntMountain_FlameEye</code> on Ash Peak with an <strong>Ice Arrow</strong> to trigger <code>BurntMountain_Freeze</code> back to Snow Peak.</td><td>Old lava slide descent, 5 Ash/Embers caches including the Red-Ice-sealed <strong>Forgotten Codex</strong>, and the Burial Walk arch to Mansion Garden.</td></tr>\n'
        "  </tbody></table></div>\n"
        '  <div class="callout-warn"><strong>Bring at least one Empty Bottle, Fire Arrows, and Ice Arrows:</strong> The mountain inscription clue reads <em>"The fiery needle of the lake will open the way. Carry a flame over to the other side. Join the blue flame and the scorched soil."</em> Refill your bottle at the Snow Peak summit Blue Fire Basin before shooting the Ice Eye so you land on Ash Peak already carrying Blue Fire for the Forgotten Codex.</div>\n'
        "</section>\n"
        '<section id="duality-chests" aria-labelledby="dp-chests-h2">\n'
        f'  <h2 id="dp-chests-h2">All {len(treasures)} Duality Peak Caches, Blue Fire Red Ice &amp; Forgotten Codex</h2>\n'
        "  <p>Both mountain states track their own treasure flags independently alongside two supply caches (<code>Rime</code> Large Arrow Bundle on Snow Peak and <code>Embers</code> Red Rupee on Ash Peak). Filter below by peak or Red Ice status, or share a filtered view URL directly.</p>\n"
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="dp-search">Search cache or reward</label><input id="dp-search" type="search" placeholder="e.g. Codex, Gallery, Arrow, Crown..."></div>\n'
        '      <div class="tool-field"><label for="dp-peak">Mountain State</label><select id="dp-peak"><option value="all">Snow &amp; Ash Peak</option><option value="Snow Peak">Snow Peak</option><option value="Ash Peak">Ash Peak</option></select></div>\n'
        '      <div class="tool-field"><label for="dp-ice">Barrier Type</label><select id="dp-ice"><option value="all">All Barriers</option><option value="Red Ice">Red Ice (Blue Fire)</option><option value="Open">Open Chest</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="dp-reset">Reset</button></div>\n'
        "    </div>\n"
        '    <div class="tool-actions">\n'
        f'      <p class="tool-status" id="dp-status" aria-live="polite" style="margin:0;">Showing {len(treasures)} of {len(treasures)} Duality Peak caches</p>\n'
        '      <button type="button" class="btn-secondary" id="dp-share">Copy Share Link</button>\n'
        '      <span class="share-status" id="dp-share-status" aria-live="polite"></span>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="table-wrap"><table id="dp-treasure-table"><thead><tr><th>Cache / Relic</th><th>Peak</th><th>Barrier</th><th>Location</th><th>Unlock Requirement</th><th>Reward / Flag</th></tr></thead><tbody>\n'
        f'    {"".join(t_rows)}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="goron-bowl-calc" aria-labelledby="dp-bowl-h2">\n'
        '  <h2 id="dp-bowl-h2">Goron Bowl Roll Mini-Game &amp; 64-Point Score Calculator</h2>\n'
        "  <p>On Duality Snow Peak, speak to the Goron host to start <strong>Goron Bowl Roll</strong>. You have <strong>60 seconds</strong> to roll down the snowy traverses, cross the finish line before time expires, and hit at least <strong>64 points</strong>. The course spawns exactly <strong>27 White Tektites (1 point each)</strong> and <strong>16 Blue Tektites (3 points each)</strong> for 75 maximum pin points, plus <strong>+1 point for every second left on the clock</strong>. First victory awards the <strong>Peak's Breeze</strong> custom boat sail; every repeat win pays <strong>50 rupees</strong>.</p>\n"
        '  <div class="tool-panel" id="dp-bowl-calc">\n'
        '    <div class="chip-row" role="group" aria-label="Goron Bowl Roll route presets" style="margin-top:0; margin-bottom:14px;">\n'
        '      <button type="button" class="chip-btn is-active" data-bowl-preset="safe-64" aria-pressed="true">Safe 64-Pt Clear (14W / 12B / 14s)</button>\n'
        '      <button type="button" class="chip-btn" data-bowl-preset="blue-rush" aria-pressed="false">Blue Rush (8W / 15B / 15s)</button>\n'
        '      <button type="button" class="chip-btn" data-bowl-preset="full-clear" aria-pressed="false">Full 75-Pin Sweep (27W / 16B / 12s)</button>\n'
        "    </div>\n"
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="bowl-white">White Tektites (0-27 &middot; 1 pt each)</label><input id="bowl-white" type="number" min="0" max="27" value="14"></div>\n'
        '      <div class="tool-field"><label for="bowl-blue">Blue Tektites (0-16 &middot; 3 pts each)</label><input id="bowl-blue" type="number" min="0" max="16" value="12"></div>\n'
        '      <div class="tool-field"><label for="bowl-time">Seconds Left on 60s Clock (0-60)</label><input id="bowl-time" type="number" min="0" max="60" value="14"></div>\n'
        "    </div>\n"
        '    <div class="score-metrics" aria-live="polite">\n'
        '      <div class="metric-box"><span class="metric-label">Tektite Pin Points</span><span class="metric-val" id="bowl-out-pins">50 / 75 pts</span></div>\n'
        '      <div class="metric-box"><span class="metric-label">Time Bonus</span><span class="metric-val" id="bowl-out-bonus">+14 pts</span></div>\n'
        '      <div class="metric-box"><span class="metric-label">Total Run Score</span><span class="metric-val" id="bowl-out-total">64 pts</span></div>\n'
        '      <div class="metric-box"><span class="metric-label">64-Pt Threshold</span><span class="metric-val" id="bowl-out-status">PASS (&gt;=64): Peak\'s Breeze / 50 Rupees</span></div>\n'
        "    </div>\n"
        '    <div class="tool-actions">\n'
        '      <button type="button" class="btn-primary" id="bowl-share">Copy Share Link</button>\n'
        '      <span class="share-status" id="bowl-share-status" aria-live="polite"></span>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="card-grid">\n'
        '    <div class="info-card"><h3>Prioritize Blue Tektites (3x Value)</h3><p>Every Blue Tektite is worth 3 points—the equivalent of 3 White Tektites or 3 seconds of speed. Hitting just 12 of the 16 Blue pins already puts you at 36 points before counting a single White pin or time bonus.</p></div>\n'
        '    <div class="info-card"><h3>Use the Goron Brothers as Bumpers</h3><p>As the Goron host hints, bouncing into his brothers at full roll speed automatically redirects you along the downhill turns so you keep speed instead of stalling against rock walls.</p></div>\n'
        f'    <div class="info-card"><h3>Claim &amp; Equip Peak\'s Breeze</h3><p>Once you cross the finish line with 64+ points before 60 seconds elapse, sail to <a href="{BASE}dusk-island-and-sails/?sail=Peaks#all-sails">Outset Islet\'s Right Sail Rack</a> to equip Peak\'s Breeze on your Mirage Sea skiff.</p></div>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="mansion-shortcut" aria-labelledby="dp-short-h2">\n'
        '  <h2 id="dp-short-h2">Mansion Garden Shortcut &amp; V4.5.1 In-Game Map Screen</h2>\n'
        f'  <p>Descending Duality Ash Peak along the <strong>Burial Walk</strong> opens a permanent stone arch linking directly into Kakariko\'s <strong>Mansion Garden</strong> behind the windmill—making it fast to hop between <a href="{BASE}temple-of-light-and-main-quest/">Temple of Light</a>, Impa\'s house, and both Duality Peaks without trekking back to Zora\'s Fountain. Opening your map screen inside Duality Peak displays the dedicated v4.5.1/v4.5.2 region overlay showing the Fountain Trail switchbacks, Goron ridge, and Burial Walk exit. You can check all other regional maps and the Lost Woods trail on our <a href="{BASE}maps-and-regions/">Maps &amp; Bosses guide</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["duality_peak"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Duality Peak Guide: Snow, Ash & Goron Bowl Roll"
    desc = "Hyrule Survivors V4.5.2 Duality Peak guide: Snow & Ash routes, Fire/Ice Arrow swaps, Forgotten Codex Blue Fire caches, and Goron Bowl 64-pt calculator."
    return (
        shell(
            f"{BASE}duality-peak/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/duality-snow-entrance-1280.webp",
            fmt="location",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["duality_peak"]],
    )


def build_dusk_island(data):
    """Single-entity deep guide #2: Outset Islet (640 Rupees + 236 refund), All 6 Boat Sails & Dusk Island Lighthouse."""
    sails = data["boat_sails"]
    stages = data["dusk_island_stages"]

    sail_rows = []
    for s in sails:
        checked = " checked" if s["id"] == "Default" else ""
        sail_rows.append(
            f'<tr id="sail-{escape(s["id"].lower())}" data-item-row data-entity="{escape(s["id"])}" data-filter-a="{escape(s["source"])}">'
            f'<td><label class="sail-check-label"><input type="checkbox" data-sail-check="{escape(s["id"])}"{checked}><span>{escape(s["name"])}</span></label><br><small>{escape(s["rack"])}</small></td>'
            f'<td><span class="ver-pill">{escape(s["source"])}</span></td>'
            f'<td>{escape(s["location"])}</td>'
            f'<td>{escape(s["unlock"])}</td>'
            f'<td>{escape(s["repeat_reward"])}<br><a class="inline-tool-link" href="{escape(s["link_href"])}">{escape(s["link_label"])} &rarr;</a></td></tr>'
        )
    sail_rows.append('<tr data-empty-row hidden><td colspan="5">No boat sail matches your current filter. Click Reset to view all 6 sails.</td></tr>')

    stage_rows = []
    for st in stages:
        stage_rows.append(
            f'<tr id="{escape(st["id"])}" data-item-row data-filter-a="{escape(st["zone"])}">'
            f'<td><strong>{escape(st["stage"])}</strong></td>'
            f'<td><span class="ver-pill">{escape(st["zone"])}</span></td>'
            f'<td>{escape(st["combos"])}</td>'
            f'<td>{escape(st["enemies"])}</td>'
            f'<td>{escape(st["tip"])}</td></tr>'
        )
    stage_rows.append('<tr data-empty-row hidden><td colspan="5">No Dusk Island stage matches your filter. Click Reset to view all 7 encounters.</td></tr>')

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Dusk Island, Outset Islet (640 Rupees) &amp; All 6 Custom Boat Sails</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">v{escape(data["oot_mod"]["version"])}</span></p>\n'
        '<div class="answer-box">\n'
        "  <p><strong>Mirage Sea island &amp; fleet summary:</strong></p>\n"
        "  <ol>\n"
        "    <li>Talk to the red Zora on Mirage Sea's west coast to rent the skiff (<strong>5 rupees</strong>) or buy <strong>Outset Islet</strong> for <strong>640 rupees</strong> (net <strong>404 rupees</strong> after the 236-rupee dune crest refund).</li>\n"
        "    <li>Swap all <strong>6 custom sails</strong> (Default, Wind, Twilight, Majora, Diego, Peaks) at Outset Islet's two sail racks.</li>\n"
        "    <li>Sail west to <strong>Dusk Island</strong> (<code>X -407, Z -51</code>) with <strong>Light Arrows</strong> to clear 4 shifting-tide groves + 3 lighthouse flights for the <strong>Dusk Cipher</strong>.</li>\n"
        "  </ol>\n"
        "</div>\n"
        + action_strip([
            ("Sail Filter", "3 Minigame Sails", "Filter Wind, Majora & Peak's Breeze", f"{BASE}dusk-island-and-sails/?source=Minigame#all-sails"),
            ("Dusk Filter", "Lighthouse 3 Flights", "Filter Lower, Middle & Crown tower tiers", f"{BASE}dusk-island-and-sails/?zone=Lighthouse#dusk-gauntlet"),
            ("64-Pt Tool", "Win Peak's Breeze Sail", "Open Goron Bowl Roll score calculator", f"{BASE}duality-peak/?preset=safe-64#goron-bowl-calc"),
            ("Bridge Link", "Lake Bridges Blueprint F", "Open Lake Hylia -> Mirage Sea access", f"{BASE}blueprints-and-carpenter-quests/?site=Lake%20Hylia#bp-f"),
        ])
        + f'\n{shot_figure("/assets/hyrule-survivors/frames/outset-islet-sunset-1280.webp", "Link standing on the Outset Islet wooden pier at sunset facing the driftwood hut and palm trees", "", eager=True)}\n'
        f'{toc_bar([("outset-islet", "Outset Islet & 236-Rupee Refund"), ("all-sails", f"All {len(sails)} Boat Sails & Tracker"), ("dusk-gauntlet", "Dusk Island & Dusk Cipher"), ("faq", "FAQ")])}\n'
        '<section id="outset-islet" aria-labelledby="di-outset-h2">\n'
        '  <h2 id="di-outset-h2">How to Buy Outset Islet, Free Boat Access &amp; The 236-Rupee Crest Refund</h2>\n'
        "  <p>Once you reach <strong>Mirage Sea</strong> (via the Temple of Light finale, the Song of Time warp, or Jiro's <a href=\"/hyrule-survivors/blueprints-and-carpenter-quests/?site=Lake%20Hylia&amp;age=Adult#bp-f\">Blueprint F Lake Hylia bridges</a>), head to the western headland beside Sea Zora Village to meet the red Zora island seller.</p>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/mirage-sea-skiff-cucci-1280.webp", "Sheik sailing the red-and-white custom skiff rigged with Wind\'s Sail and Cucci aboard across Mirage Sea")}\n'
        '  <div class="card-grid">\n'
        '    <div class="info-card"><h3>5-Rupee Rental vs. 640-Rupee Deed</h3><p>Renting the custom red-and-white skiff costs <strong>5 rupees per Mirage Sea visit</strong> (check the sailboat sign just north along the beach). Buying <strong>Outset Islet</strong> for <strong>640 rupees</strong> grants the Outset Islet Deed, permanent free boat launches, a driftwood hut where you can rest to refill hearts, barrel rupees, and two sail-switching racks.</p></div>\n'
        '    <div class="info-card"><h3>The 404-Rupee Shield Crest &amp; 236-Rupee Refund</h3><p>After buying the island, return directly to Mirage Sea without fast-traveling (or speak to the seller again) to see the western dune surprise: the seller built a massive green-rupee bird crest matching your shield using exactly <strong>404 rupees</strong> and hands back your leftover <strong>236 rupees</strong>—bringing your true net cost down to 404 rupees.</p></div>\n'
        '    <div class="info-card"><h3>Skiff Controls &amp; Two Speeds (v4.3.1-v4.5.2)</h3><p>The custom skiff features a walkable centered deck, two throttle speeds (cruise and dash), water audio cues, and improved turn clearance. To swap rigs, walk up to either of the two sail racks on Outset Islet; your skiff automatically returns to the pier outfitted with the chosen sail.</p></div>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="all-sails" aria-labelledby="di-sails-h2">\n'
        f'  <h2 id="di-sails-h2">All {len(sails)} Custom Boat Sails (Filterable Unlock Checklist)</h2>\n'
        "  <p>Check off the sails you already unlocked to generate a shareable zero-storage checklist URL (encoded only in the address bar), or filter by unlock category to finish the remaining mini-games and chests.</p>\n"
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="sail-search">Search sail, minigame, or location</label><input id="sail-search" type="search" placeholder="e.g. Majora, Diego, Hammer, Desert..."></div>\n'
        '      <div class="tool-field"><label for="sail-source">Unlock Source</label><select id="sail-source"><option value="all">All Sources (6)</option><option value="Minigame">Minigame (3)</option><option value="Exploration">Exploration (1)</option><option value="Companion">Companion (1)</option><option value="Starter">Starter (1)</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="sail-reset">Reset Filter</button></div>\n'
        "    </div>\n"
        '    <div class="tool-actions">\n'
        f'      <p class="tool-status" id="sail-status" aria-live="polite" style="margin:0;">Showing {len(sails)} of {len(sails)} custom boat sails</p>\n'
        '      <span class="ver-pill" id="sail-owned-status" aria-live="polite">Collected: 1 / 6 sails</span>\n'
        '      <button type="button" class="btn-primary" id="sail-owned-share">Copy Checklist URL</button>\n'
        '      <button type="button" class="btn-secondary" id="sail-share">Copy Filter URL</button>\n'
        '      <span class="share-status" id="sail-owned-share-status" aria-live="polite"></span>\n'
        '      <span class="share-status" id="sail-share-status" aria-live="polite"></span>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="table-wrap"><table id="sail-table"><thead><tr><th>Sail &amp; Outset Rack</th><th>Category</th><th>Where to Earn</th><th>Exact Unlock Condition</th><th>Repeat Reward &amp; Guide</th></tr></thead><tbody>\n'
        f'    {"".join(sail_rows)}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="dusk-gauntlet" aria-labelledby="di-dusk-h2">\n'
        '  <h2 id="di-dusk-h2">Dusk Island Combat Gauntlet, Lighthouse Locks &amp; Dusk Cipher</h2>\n'
        "  <p>Sail out to the twin sea beacons on Mirage Sea's far west border (<code>X -407, Z -51</code>) to land on <strong>Dusk Island</strong>. The cove sign warns: <em>\"Changed challenge with every tide. Come again, in case you survive. Light Arrows recommended.\"</em> Every visit rolls fresh 5-bit enemy combinations (<strong>32 possible lineups per grove</strong>) across four island groves before unlocking the two-lock lighthouse ascent.</p>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/dusk-island-crystal-1280.webp", "Sheik facing a glowing purple crystal and arched stone doorway with a treasure chest on Dusk Island")}\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="dusk-search">Search enemy or tower stage</label><input id="dusk-search" type="search" placeholder="e.g. ReDead, Dinolfos, Beamos, Cipher..."></div>\n'
        '      <div class="tool-field"><label for="dusk-zone">Zone Type</label><select id="dusk-zone"><option value="all">All 7 Stages</option><option value="Grove">4 Island Groves</option><option value="Lighthouse">3 Lighthouse Flights</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="dusk-reset">Reset</button></div>\n'
        "    </div>\n"
        f'    <p class="tool-status" id="dusk-status" aria-live="polite">Showing {len(stages)} of {len(stages)} Dusk Island encounters</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="dusk-stage-table"><thead><tr><th>Stage</th><th>Zone</th><th>Tide / Lock Structure</th><th>Verified Enemy Pools</th><th>Tactical Tip &amp; Reward</th></tr></thead><tbody>\n'
        f'    {"".join(stage_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="callout-warn"><strong>What to do with the Dusk Cipher:</strong> Clearing the Crown tier opens the Lantern deck chest containing the <strong>Dusk Cipher</strong> (a perforated blackened brass plate). Sail back to Mirage Sea and show it to <strong>Impa at the shelter tent</strong>. Repeat clears on later tides reward a <strong>Purple Rupee (50 rupees)</strong> alongside Arrow Bundle and 10-Bomb supply chests.</div>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["dusk_island"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Dusk Island, Outset Islet (640 Rupees) & 6 Boat Sails"
    desc = "Buy Outset Islet (236-rupee crest refund), unlock all 6 custom sails (Wind, Twilight, Majora, Diego, Peaks), and clear Dusk Island for the Dusk Cipher."
    return (
        shell(
            f"{BASE}dusk-island-and-sails/",
            title,
            desc,
            main_html,
            "/assets/hyrule-survivors/frames/mirage-sea-skiff-cucci-1280.webp",
            fmt="location",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["dusk_island"]],
    )


def build_maps(data):
    regs = data["regions_and_maps"]
    bosses = data["optional_bosses"]
    cross = data["cross_age_access"]

    reg_blocks = []
    for idx, r in enumerate(regs):
        rname = r["name"]
        extra_link = ""
        if r["id"] == "reg-mirage-sea":
            extra_link = f'<p><a class="inline-tool-link" href="{BASE}dusk-island-and-sails/">Open dedicated Outset Islet, Dusk Island &amp; 6 Sails guide &rarr;</a></p>'
        elif r["id"] == "reg-desert":
            extra_link = f'<p><a class="inline-tool-link" href="{BASE}dusk-island-and-sails/?sail=Twilight#all-sails">Find Twilight Stitch sail chest in Desert Province &rarr;</a></p>'
        reg_blocks.append(
            f'<article class="info-card" id="{escape(r["id"])}">'
            f"<h3>{escape(rname)}</h3>"
            f'{shot_figure(r["map_img"], f"Official hand-drawn region map of {rname} showing landmarks and exits", "", eager=(idx == 0))}'
            f'<p><strong>How to reach:</strong> {escape(r["access"])}</p>'
            f'<p><strong>Key landmarks:</strong> {escape(r["landmarks"])}</p>'
            f'<p><strong>V4.1-V4.5.2 additions &amp; secrets:</strong> {escape(r["secrets"])}</p>'
            f"{extra_link}"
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
        "  <p><strong>Expanded V4.5.2 world atlas:</strong></p>\n"
        "  <ol>\n"
        "    <li>Explore 3 hand-drawn region maps: <strong>Inside Hyrule Castle</strong>, <strong>Mirage Sea</strong> (Outset Islet, Dusk Island &amp; 6 sails), and <strong>Desert Province</strong> (Gerudo shortcut).</li>\n"
        "    <li>Visit v4.4-v4.5.2 <strong>Duality Peak</strong> (Snow &amp; Ash Peak with in-game map screens) plus <strong>The Hike</strong> trail off Lost Woods.</li>\n"
        f"    <li>Track all {len(bosses)} optional boss encounters and Song of Time / Scarecrow's Song warps below.</li>\n"
        "  </ol>\n"
        "</div>\n"
        + action_strip([
            ("New Region", "Duality Peak (Snow/Ash)", "Fire/Ice eye swaps, 9 caches & map screen", f"{BASE}duality-peak/?peak=Snow%20Peak#duality-chests"),
            ("Mirage Sea", "Outset Islet & Dusk Island", "640-rupee island, 6 sails & Dusk Cipher", f"{BASE}dusk-island-and-sails/?sail=Twilight#all-sails"),
            ("64-Pt Calc", "Goron Bowl Roll Tool", "Plan 64+ score for Peak's Breeze sail", f"{BASE}duality-peak/?preset=safe-64#goron-bowl-calc"),
            ("Blueprint F", "Filter Lake Hylia Bridges", "Unlock Lake Hylia -> Mirage Sea access", f"{BASE}blueprints-and-carpenter-quests/?site=Lake%20Hylia&amp;age=Adult#bp-f"),
        ])
        + f'\n{shot_figure("/assets/hyrule-survivors/frames/mirage-sea-coast-1280.webp", "Adult Zelda standing on a sandy hill overlooking Mirage Sea turquoise waters, offshore islands, and distant shipwreck", "", eager=True)}\n'
        f'{toc_bar([("region-maps", "3 Official Region Maps"), ("v452-regions", "V4.5.2 Duality Peak & Hike"), ("boss-encounters", f"{len(bosses)} Optional Bosses"), ("cross-age", "Cross-Age Shortcuts & Warps"), ("faq", "FAQ")])}\n'
        '<section id="region-maps" aria-labelledby="maps-h2">\n'
        f'  <h2 id="maps-h2">All {len(regs)} Official V4 Region Maps (v4.5.2)</h2>\n'
        f'  {"".join(reg_blocks)}\n'
        "</section>\n"
        '<section id="v452-regions" aria-labelledby="v452-reg-h2">\n'
        '  <h2 id="v452-reg-h2">V4.4-V4.5.2 Additions: Duality Peak, In-Game Map Screens &amp; The Hike</h2>\n'
        '  <div class="card-grid">\n'
        f'    <div class="info-card"><h3>Duality Peak (Snow &amp; Ash)</h3><p>Enter from Zora\'s Fountain (Fountain Trail) into Duality Snow Peak, shoot the summit Ice Eye with a Fire Arrow to shift into Duality Ash Peak, and unlock the Burial Walk return arch into Kakariko\'s Mansion Garden. Includes v4.5.1 in-game map screens.</p><p><a class="inline-tool-link" href="{BASE}duality-peak/">Read full Duality Peak guide &rarr;</a></p></div>\n'
        f'    <div class="info-card"><h3>Outset Islet &amp; Dusk Island</h3><p>Purchase Outset Islet for 640 rupees (236-rupee shield crest refund), collect all 6 boat sails across mini-games and chests, and challenge Dusk Island\'s shifting-tide groves and lighthouse at sea coordinates (-407, -51).</p><p><a class="inline-tool-link" href="{BASE}dusk-island-and-sails/">Read Dusk Island &amp; 6 Sails guide &rarr;</a></p></div>\n'
        '    <div class="info-card"><h3>The Hike (Lost Woods Ridge Trail)</h3><p>Accessible from the first Lost Woods clearing (<code>LostWood_Entrance</code> &rarr; <code>Trailhead</code>), <em>The Hike</em> adds a scenic rocky ridge trail with custom lookout sections for exploration outside the main story.</p></div>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="boss-encounters" aria-labelledby="boss-h2">\n'
        f'  <h2 id="boss-h2">All {len(bosses)} Optional Boss Encounters</h2>\n'
        "  <p>Alongside the Temple of Light's custom finale boss, the mod places six returning boss and mini-boss encounters in unexpected eras and locations:</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Boss Encounter</th><th>Location / Trigger</th><th>Verified Behavior</th></tr></thead><tbody>\n'
        f'    {boss_rows}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/gerudo-archery-dodongo-1280.webp", "Child Link standing at the Gerudo Fortress horseback archery range while the Gerudo host comments on King Dodongo rolling past")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/shadow-ferry-1280.webp", "Young Zelda standing on the Shadow Temple ferry dock with the Set sail Yes or No dialogue prompt")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="cross-age" aria-labelledby="cross-h2">\n'
        '  <h2 id="cross-h2">Cross-Age Dungeon Access &amp; Song Fast Travel</h2>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Age / Method</th><th>Accessible Areas &amp; Fast Travel Destinations</th></tr></thead><tbody>\n'
        f'    {cross_rows}\n'
        "  </tbody></table></div>\n"
        f'  <p>Need the Farore\'s Wind upgrades that unlock these cross-age warps? Check the <a href="{BASE}blueprints-and-carpenter-quests/?site=Kakariko#farore-upgrades">5 Farore\'s Wind Waypoint locations</a>, or unlock <a href="{BASE}playable-characters-and-waystone/">Cucci\'s super-jump glide</a> to win <a href="{BASE}dusk-island-and-sails/?sail=Wind#all-sails">Wind\'s Sail at Rug\'n\'Soar</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["maps"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    # Protected TDK (00 §5A)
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
        + action_strip([
            ("Cucci Sail", "Rug'n'Soar -> Wind's Sail", "Use Cucci's super-jump to catch 18 lights", f"{BASE}dusk-island-and-sails/?sail=Wind#all-sails"),
            ("Hut Secret", "Diego's Delight Sail", "Find sleeping cat Diego inside Outset hut", f"{BASE}dusk-island-and-sails/?sail=Diego#all-sails"),
            ("Sheik Story", "Temple Floor 2 Age Swap", "Nayru's Love Change Age + 3 Fountains", f"{BASE}temple-of-light-and-main-quest/?floor=Floor%202#floor-2"),
            ("V4.5.2 Peaks", "Duality Peak Red Ice", "Explore Snow & Ash Peak as Link or Sheik", f"{BASE}duality-peak/?ice=Red%20Ice#duality-chests"),
        ])
        + f'\n{toc_bar([("roster", f"All {len(chars)} Characters & Mounts"), ("waystone", "Lake Hylia Waystone"), ("cucci", "Cucci & Young Epona"), ("faq", "FAQ")])}\n'
        '<section id="roster" aria-labelledby="roster-h2">\n'
        f'  <h2 id="roster-h2">All {len(chars)} Playable Characters, Mounts &amp; Companions</h2>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Character / Mount</th><th>Unlock Condition</th><th>Attacks &amp; Movement</th><th>Tunics, Masks &amp; Gear Rules</th><th>How to Switch / Summon</th></tr></thead><tbody>\n'
        f'    {char_rows}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/zelda-castle-feast-1280.webp", "Playable Adult Zelda in Hyrule Castle Feast Hall during the 4-day castle story sequence", "", eager=True)}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/young-zelda-interior-1280.webp", "Playable Young Zelda inside a stone room examining a fallen skeleton with Navi nearby")}\n'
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
        f'  <p>After clearing the <strong>Spirit Temple</strong>, pay a small rupee fee at Lake Hylia to rent <strong>Cucci</strong> (identifiable by a golden comb added in v4.2.0). Holding Cucci overhead dramatically increases your jump arc for sweeping glides across canyons and rooftops—and is required to win <a href="{BASE}dusk-island-and-sails/?sail=Wind#all-sails">Wind\'s Sail in Mirage Sea\'s Rug\'n\'Soar minigame</a> (18 lights in 60 seconds). Cucci follows you to Hyrule Field, Kakariko, and Gerudo Valley, perches on Epona\'s saddle while you ride, and avoids deep water.</p>\n'
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/young-zelda-epona-1280.webp", "Young Zelda galloping on Young Epona across Gerudo Valley under a bright blue sky")}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/cucci-glide-1280.webp", "Adult Link gliding high above Hyrule Field while holding Cucci the Sightseeing Cucco overhead")}\n'
        "  </div>\n"
        f'  {shot_figure("/assets/hyrule-survivors/frames/epona-cucci-ride-1280.webp", "Link riding Epona at twilight with Cucci perched directly on the horse saddle")}\n'
        f'  <p>Ready to test Sheik and Zelda in V4.5.2? Follow the <a href="{BASE}temple-of-light-and-main-quest/">Temple of Light &amp; Princess\'s Plan walkthrough</a>, climb <a href="{BASE}duality-peak/">Duality Peak</a>, or sail <a href="{BASE}dusk-island-and-sails/">Outset Islet &amp; Dusk Island</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["characters"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    # Protected TDK (00 §5A)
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

    arena_preset_map = {
        "arena-darknut": ("darknut-1x", "1x Clear Preset"),
        "arena-field": ("field-2x", "2x Farm Preset"),
        "arena-desert": ("desert-25x", "2.5x Preset"),
        "arena-palace": ("palace-3x", "3x Preset"),
        "arena-castle": ("castle-5x", "5x Max Preset"),
    }

    arena_rows = []
    for a in arenas:
        pr_key, pr_lbl = arena_preset_map.get(a["id"], ("darknut-1x", "Calc Preset"))
        arena_rows.append(
            f'<tr id="{escape(a["id"])}" data-item-row data-entity="{escape(a["id"])}">'
            f'<td><div class="cell-with-icon">{img_tag(a["icon"], "", cls="row-icon")}<div><strong>{escape(a["map"])}</strong><br><a class="inline-tool-link" href="{BASE}dusklight-survivors-mode/?preset={pr_key}#score-calc">{pr_lbl} &rarr;</a></div></div></td>'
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
        + action_strip([
            ("Calc Preset", "Darknut 1x Clear", "Preload baseline 20:00 win XP math", f"{BASE}dusklight-survivors-mode/?preset=darknut-1x#score-calc"),
            ("Calc Preset", "Hyrule Field 2x Farm", "Preload high-chest 2x talent farm", f"{BASE}dusklight-survivors-mode/?preset=field-2x#score-calc"),
            ("Calc Preset", "Throne Room 5x Max", "Preload maximum 5.0x multiplier run", f"{BASE}dusklight-survivors-mode/?preset=castle-5x#score-calc"),
            ("Arena Filter", "Filter Ganondorf Map", "Jump to Throne Room (14,375 HP boss)", f"{BASE}dusklight-survivors-mode/?arena=arena-castle#arenas"),
        ])
        + f'\n{toc_bar([("arenas", f"{len(arenas)} Arenas & Elites"), ("score-calc", "Score Calculator"), ("weapons", f"{len(weapons)} Chest Weapons"), ("legendary-powers", f"{len(leg_powers)} Legendary Powers"), ("talents", f"{len(talents)} Permanent Talents"), ("faq", "FAQ")])}\n'
        '<section id="arenas" aria-labelledby="arenas-h2">\n'
        f'  <h2 id="arenas-h2">All {len(arenas)} Arenas, Timed Elites &amp; Final Boss HP (1x Difficulty)</h2>\n'
        '  <p>At 20:00, new horde spawns and guard respawns stop, and the run continues until all four timed elites (5:00, 10:00, 15:00, and 20:00) are defeated (with an optional Endless continuation after victory). <strong>Darknut Arena</strong> uses its own standalone HP curve (1.00x at 1 min to 28.30x at 20 min), while <strong>Hyrule Field</strong> and the three later maps share the Field curve (1.08x to 67.44x) with cumulative map multipliers (Field x1.00 &rarr; Gerudo Desert x1.10 &rarr; Palace of Twilight x1.21 &rarr; Hyrule Castle Throne Room x1.331).</p>\n'
        '  <div class="tool-panel">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="dl-search">Filter arena or boss name</label><input id="dl-search" type="search" placeholder="e.g. Ganondorf, Darknut, Desert, Zant..."></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" id="dl-reset">Reset</button></div>\n'
        "    </div>\n"
        '    <div class="tool-actions">\n'
        f'      <p class="tool-status" id="dl-status" aria-live="polite" style="margin:0;">Showing {len(arenas)} of {len(arenas)} Dusklight arenas</p>\n'
        '      <button type="button" class="btn-secondary" id="dl-share">Copy Share Link</button>\n'
        '      <span class="share-status" id="dl-share-status" aria-live="polite"></span>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="table-wrap"><table id="dl-arena-table"><thead><tr><th>Arena Map</th><th>HP Curve Multiplier</th><th>Starting 40-Rupee Chests &amp; Pots</th><th>Timed Elites (5 / 10 / 15 / 20 min)</th><th>20:00 Boss HP (1x)</th></tr></thead><tbody>\n'
        f'    {"".join(arena_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/dawnlight-darknut-1280.webp", "Link facing an armored Darknut holding a raised sword inside a stone hall in Dawnlight for Dusklight", "", eager=True)}\n'
        f'    {shot_figure("/assets/hyrule-survivors/frames/dawnlight-dualwield-1280.webp", "Link wielding two glowing swords in Dawnlight Dual Wield combat mode")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="score-calc" aria-labelledby="calc-h2">\n'
        '  <h2 id="calc-h2">Score, Difficulty Multiplier &amp; Meta XP Calculator (Shareable URL)</h2>\n'
        "  <p>Dawnlight computes final score as <code>floor((Survival + Kills/Horde + Elites + Levels + WinBonus) &times; (EnemyHP + BossHP + Damage + Speed + Horde) / 5)</code>. Every point converts 1:1 into shared permanent Talent XP (first Unlock Point at 2,000 XP, then 2,500, 3,000, +500 per level). Pick a preset or tune sliders below and copy the shareable zero-storage link.</p>\n"
        '  <div class="tool-panel" id="dl-score-calc">\n'
        '    <div class="chip-row" role="group" aria-label="Dusklight score presets" style="margin-top:0; margin-bottom:14px;">\n'
        '      <button type="button" class="chip-btn" data-dl-preset="darknut-1x" aria-pressed="false">Darknut 1x Clear</button>\n'
        '      <button type="button" class="chip-btn" data-dl-preset="field-2x" aria-pressed="false">Hyrule Field 2x Farm</button>\n'
        '      <button type="button" class="chip-btn" data-dl-preset="desert-25x" aria-pressed="false">Gerudo Desert 2.5x</button>\n'
        '      <button type="button" class="chip-btn" data-dl-preset="palace-3x" aria-pressed="false">Palace of Twilight 3x</button>\n'
        '      <button type="button" class="chip-btn" data-dl-preset="castle-5x" aria-pressed="false">Throne Room 5x Max</button>\n'
        "    </div>\n"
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
        '    <div class="tool-actions">\n'
        '      <button type="button" class="btn-primary" id="dl-calc-share">Copy Share Link</button>\n'
        '      <button type="button" class="btn-secondary" id="dl-calc-reset">Reset 1x</button>\n'
        '      <span class="share-status" id="dl-calc-share-status" aria-live="polite"></span>\n'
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
        f'  {shot_figure("/assets/hyrule-survivors/frames/dawnlight-glider-1280.webp", "Link gliding above Hyrule Castle rooftops using Dawnlight\'s Glider ability")}\n'
        '  <div class="table-wrap"><table><thead><tr><th>Permanent Talent</th><th>Max Ranks</th><th>Effect &amp; Prerequisite</th></tr></thead><tbody>\n'
        f'    {talent_rows}\n'
        "  </tbody></table></div>\n"
        f'  <p>Were you actually looking for Hyraald\'s Ocarina of Time DLC mod? Return to the <a href="{BASE}">Hyrule Survivors V4.5.2 hub</a>, check <a href="{BASE}duality-peak/">Duality Peak</a>, or jump straight to <a href="{BASE}install-and-fixes/?platform=lsmod-split#setup-picker">Ocarina of Time Longshot 4.3.1 installation</a>.</p>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["dusklight"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    # Protected TDK (00 §5A)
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
        f'<p>Every install step, blueprint room, Temple of Light false-memory answer, Duality Peak cache, Outset Islet &amp; Dusk Island sail unlock, character rule, and Dusklight score formula in this section is verified directly against the public GPL-3.0 source code in <code>raald/hyrule-survivors</code> (v{escape(oot["version"])}, updated {escape(oot["release_date"])}) and BeZide\'s open-source <code>BeZide93/dawnlight</code> documentation (v{escape(dl["version"])}, updated {escape(dl["release_date"])}). Interactive filters, the Goron Bowl Roll calculator, the 6-sail checklist, and the Dusklight score calculator run strictly in browser memory with optional URL query parameters and zero browser storage.</p>\n'
        "<h2>Sections Covered</h2>\n"
        "<ul>\n"
        f'  <li><a href="{BASE}install-and-fixes/">Install &amp; Compatibility Fixes</a> (Longshot 4.3.1 split .lsmod, Fritchii, Python 3.12, Defender workarounds)</li>\n'
        f'  <li><a href="{BASE}blueprints-and-carpenter-quests/">All 6 Blueprints &amp; 5 Farore\'s Wind Waypoints</a></li>\n'
        f'  <li><a href="{BASE}temple-of-light-and-main-quest/">Temple of Light Walkthrough &amp; V4 Main Quest</a></li>\n'
        f'  <li><a href="{BASE}duality-peak/">Duality Peak (Snow &amp; Ash Peak), Blue Fire Caches &amp; Goron Bowl Roll</a></li>\n'
        f'  <li><a href="{BASE}dusk-island-and-sails/">Dusk Island, Outset Islet (640 Rupees) &amp; All 6 Custom Boat Sails</a></li>\n'
        f'  <li><a href="{BASE}maps-and-regions/">V4.5.2 Region Maps, The Hike &amp; 6 Optional Bosses</a></li>\n'
        f'  <li><a href="{BASE}playable-characters-and-waystone/">Playable Sheik, Zelda, Young Epona &amp; Lake Hylia Waystone</a></li>\n'
        f'  <li><a href="{BASE}dusklight-survivors-mode/">Dusklight Dawnlight Hyrule Survivors Mode &amp; Score Calculator</a></li>\n'
        "</ul>\n"
        "<h2>Corrections and Updates</h2>\n"
        f'<p>Mod updates arrive rapidly. If a new patch changes a blueprint chest, Duality Peak cache, sail condition, Temple floor, or Dusklight formula, report the version and details on our <a href="{BASE}contact/">Contact page</a>.</p>\n'
    )
    about_html = shell(
        f"{BASE}about/",
        "About — Hyrule Survivors Guide | Megabonk.org",
        "Editorial scope, open-source verification method, and independence notice for the Hyrule Survivors V4.5.2 and Dusklight guide section on Megabonk.org.",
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
        "  <li><strong>Exact mod and version:</strong> Specify whether your note applies to Hyraald's Ocarina of Time DLC (e.g. v4.5.2) or BeZide's Dusklight Dawnlight Survivors mode (e.g. v5.4.3).</li>\n"
        "  <li><strong>Page URL and section:</strong> Link the specific guide page on Megabonk.org and name the blueprint, Duality Peak cache, sail, Temple floor, install error, or arena row that changed.</li>\n"
        "  <li><strong>Loader or platform details:</strong> For install reports, mention whether you used Longshot 4.3.1 split .lsmod, Fritchii, Linux CLI, or macOS.</li>\n"
        "</ul>\n"
        "<h2>Scope Boundaries</h2>\n"
        "<p>We cannot distribute Nintendo ROMs, RomFS dumps, or private save files, and we are not the mod authors. For mod bug reports or source pull requests, contact Hyraald on GitHub/GameBanana or BeZide on Twilit Realm/GitHub directly. Please do not send personal account credentials by email.</p>\n"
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
        f'  <li><a href="{BASE}install-and-fixes/">Install V4.5.2 (Longshot 4.3.1, Fritchii &amp; Fixes)</a></li>\n'
        f'  <li><a href="{BASE}blueprints-and-carpenter-quests/">All 6 Blueprints &amp; 5 Farore\'s Wind Upgrades</a></li>\n'
        f'  <li><a href="{BASE}temple-of-light-and-main-quest/">Temple of Light Walkthrough &amp; False Memories</a></li>\n'
        f'  <li><a href="{BASE}duality-peak/">Duality Peak (Snow &amp; Ash Peak) &amp; Goron Bowl Roll</a></li>\n'
        f'  <li><a href="{BASE}dusk-island-and-sails/">Dusk Island, Outset Islet &amp; All 6 Custom Boat Sails</a></li>\n'
        f'  <li><a href="{BASE}maps-and-regions/">V4.5.2 Region Maps, The Hike &amp; 6 Optional Bosses</a></li>\n'
        f'  <li><a href="{BASE}playable-characters-and-waystone/">Playable Sheik, Zelda, Young Epona &amp; Waystone</a></li>\n'
        f'  <li><a href="{BASE}dusklight-survivors-mode/">Dusklight Dawnlight Survivors Mode Guide &amp; Calculator</a></li>\n'
        "</ul>\n"
    )
    e404_html = shell(
        f"{BASE}404.html",
        "Page Not Found — Hyrule Survivors Guide",
        "Requested Hyrule Survivors page was not found. Browse our verified V4.5.2 and Dusklight Survivors guides.",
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
        "<p>Updated 2 January 2027. The Hyrule Survivors Chronicle Quick Finder, setup path picker, blueprint and Temple of Light filters, "
        "Duality Peak cache filter and Goron Bowl Roll score calculator, 6-sail checklist, and Dusklight Survivors score calculator run locally "
        "in your browser via <code>/assets/hyrule-survivors/tools.js</code> in memory only. The local tool script does not write cookies or browser "
        "storage, transmit form input, or access game files or saves; optional shareable presets or filter states (such as <code>?platform=</code>, "
        "<code>?site=</code>, <code>?floor=</code>, <code>?preset=</code>, <code>?sail=</code>, <code>?owned=</code>, or <code>?white=</code>) are "
        "encoded only in the page URL. Ordinary Hyrule Survivors guide pages load third-party display advertising served by NitroPay (Site 2373, "
        "<code>s.nitropay.com</code>) alongside Megabonk.org's site-wide analytics services described above; section About, Contact, and 404 pages "
        "carry no advertising. External links to GitHub, GameBanana, and Twilit Realm open third-party sites governed by their own policies.</p>"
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
        "hyrule-survivors/duality-peak/index.html",
        "hyrule-survivors/dusk-island-and-sails/index.html",
        "hyrule-survivors/dusklight-survivors-mode/index.html",
    ]
    entry = {
        "id": "hyrule-survivors-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2027-01-02 Hyrule Survivors /buquan local Quick Finder, setup picker, blueprint/Temple/Duality/Dusk filters, 6-sail URL checklist, Goron Bowl Roll & Dusklight score calculators; zero network or browser storage.",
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
    if not cur_ref or cur_ref[:10] < "2027-01-02":
        cfg["change_reference"] = "2027-01-02 hyrule-survivors /buquan (ROADMAP Hyrule Survivors)"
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
                "Visible FAQ and FAQPage JSON-LD share one source in build_hyrule_survivors.py (2027-01-02)."
                if qs
                else "No FAQPage schema applied on this page (2027-01-02)."
            ),
            "language_review": "English-only section; no localized sibling pages mapped yet.",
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
        f"{SITE}{BASE}duality-peak/",
        f"{SITE}{BASE}dusk-island-and-sails/",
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
    dp_html, dp_qs = build_duality_peak(data)
    di_html, di_qs = build_dusk_island(data)
    maps_html, maps_qs = build_maps(data)
    char_html, char_qs = build_characters(data)
    dl_html, dl_qs = build_dusklight(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("hyrule-survivors/index.html", home_html, home_qs),
        ("hyrule-survivors/install-and-fixes/index.html", inst_html, inst_qs),
        ("hyrule-survivors/blueprints-and-carpenter-quests/index.html", bp_html, bp_qs),
        ("hyrule-survivors/temple-of-light-and-main-quest/index.html", temple_html, temple_qs),
        ("hyrule-survivors/duality-peak/index.html", dp_html, dp_qs),
        ("hyrule-survivors/dusk-island-and-sails/index.html", di_html, di_qs),
        ("hyrule-survivors/maps-and-regions/index.html", maps_html, maps_qs),
        ("hyrule-survivors/playable-characters-and-waystone/index.html", char_html, char_qs),
        ("hyrule-survivors/dusklight-survivors-mode/index.html", dl_html, dl_qs),
        ("hyrule-survivors/about/index.html", about_html, []),
        ("hyrule-survivors/contact/index.html", contact_html, []),
        ("hyrule-survivors/404.html", e404_html, []),
    ]
    # Pre-sync data/game-seo.json questions for hyrule-survivors/* before write_html calls game_seo.edit()
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    seo_eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo_pre = json.loads(raw_seo.decode("utf-8"))
    for rel, _, qs in outputs:
        seo_pre["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_hyrule_survivors.py (2027-01-02)."
                if qs
                else "No FAQPage schema applied on this page (2027-01-02)."
            ),
            "language_review": "English-only section; no localized sibling pages mapped yet.",
            "reviewed_candidates": qs,
        }
    pre_bytes = (json.dumps(seo_pre, ensure_ascii=False, indent=2) + "\n").replace("\n", seo_eol).encode("utf-8")
    if pre_bytes != raw_seo:
        seo_file.write_bytes(pre_bytes)

    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "hyrule-survivors", "--sync-dates"],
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
        f"floors={len(data['temple_floors'])}, duality_caches={len(data['duality_peak_treasures'])}, "
        f"sails={len(data['boat_sails'])}, arenas={len(data['dusklight_arenas'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Hyrule Survivors GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of-updated", action="store_true", help="Compatibility flag for CI zero-drift builds")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
