"""Build the Survivor's Arsenal (Minecraft 1.20.1 Forge Mod Suite) GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/survivors-arsenal-data.json
- Page manifest: data/survivors-arsenal-pages.json (synced with scripts/register_page.py)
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
BASE = "/survivors-arsenal/"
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
    return json.loads((ROOT / "data/survivors-arsenal-data.json").read_text(encoding="utf-8"))


def load_pages():
    return json.loads((ROOT / "data/survivors-arsenal-pages.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def json_ld_tag(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{raw}</script>'


def img_tag(rel_path, alt="", eager=False, cls=""):
    w, h = image_dims(rel_path)
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<img src="{rel_path}" width="{w}" height="{h}" {loading} alt="{escape(alt, quote=True)}"{cls_attr}>'


def slot_icon(rel_path, eager=False):
    if not rel_path:
        return ""
    return f'<span class="sa-slot" aria-hidden="true">{img_tag(rel_path, alt="", eager=eager)}</span>'


def shot_figure(rel_path, alt, eager=False):
    return f'<figure class="guide-shot">{img_tag(rel_path, alt=alt, eager=eager)}</figure>'


def toc_bar(items):
    links = "".join(f'<a href="#{escape(anchor)}">{escape(label)}</a>' for anchor, label in items)
    return f'<nav class="toc-bar" aria-label="Page sections">{links}</nav>'


def faq_section(faqs):
    cards = []
    for item in faqs:
        link_html = ""
        if item.get("link_href") and item.get("link_label"):
            link_html = (
                f'<nav class="faq-link" aria-label="Related guide"><a href="{escape(item["link_href"])}">'
                f'{escape(item["link_label"])} &rarr;</a></nav>'
            )
        cards.append(
            f'<div class="faq-card"><details class="faq-item" open>'
            f'<summary>{escape(item["q"])}</summary>'
            f'<p>{escape(item["a"])}</p>'
            f"</details>{link_html}</div>"
        )
    return (
        '<section id="faq" aria-labelledby="faq-heading">'
        '<h2 id="faq-heading">Frequently Asked Questions</h2>'
        f'<div class="faq-list">{"".join(cards)}</div>'
        "</section>"
    )


def stack_checker_widget(prefix_id, heading, subtext):
    return (
        f'<div class="sa-stack-box" data-stack-checker>'
        f'<div class="sa-checker-head">{escape(heading)}</div>'
        f'<p class="sa-checker-sub">{escape(subtext)}</p>'
        '<div class="stack-checks">'
        f'<label class="stack-opt"><input type="checkbox" id="{prefix_id}-ess" data-stack-mod="essentials" checked><span>Essentials (1.0.0)</span></label>'
        f'<label class="stack-opt"><input type="checkbox" id="{prefix_id}-dec" data-stack-mod="decor" checked><span>Loot Crates &amp; Decor (1.0.3)</span></label>'
        f'<label class="stack-opt"><input type="checkbox" id="{prefix_id}-str" data-stack-mod="structures"><span>Community Structures (1.0.1)</span></label>'
        f'<label class="stack-opt"><input type="checkbox" id="{prefix_id}-sa" data-stack-mod="still_alive"><span>Still Alive Addon (0.1.73)</span></label>'
        f'<label class="stack-opt"><input type="checkbox" id="{prefix_id}-leg" data-stack-mod="legacy"><span>Legacy Monolithic (1.1.7)</span></label>'
        "</div>"
        '<div class="stack-output" data-stack-output aria-live="polite">'
        "<strong>Valid Modular Stack (3 Survivor's Arsenal JARs)</strong>"
        "<ul>"
        "<li>Required Survivor's Arsenal files: Survivor's Arsenal: Lib (modId: sa_core, v1.0.1) + Survivor's Arsenal: Essentials (modId: sa_combat, v1.0.0) + Survivor's Arsenal: Loot Crates &amp; Decor (modId: sa_decor, v1.0.3).</li>"
        "<li>Mandatory loader &amp; libraries: Forge &gt;= 47.4.10 (&lt; 48), Minecraft 1.20.1, GeckoLib &gt;= 4.8.3 (&lt; 5.0), Curios API &gt;= 5.14.1.</li>"
        "</ul></div></div>"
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
    theme_v = asset_hash("assets/survivors-arsenal/theme.css")
    hub_v = asset_hash("assets/survivors-arsenal/hub.css") if home else ""
    tools_v = asset_hash("assets/survivors-arsenal/tools.js") if tools else ""

    cls = "survivors-arsenal-theme guide-layout " + ("survivors-arsenal-hub" if home else "survivors-arsenal-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    extra_css = f'<link rel="stylesheet" href="/assets/survivors-arsenal/hub.css?v={hub_v}">\n' if home else ""
    extra_js = f'<script defer src="/assets/survivors-arsenal/tools.js?v={tools_v}"></script>\n' if tools else ""
    robots = '<meta name="robots" content="noindex, follow">' if error else '<meta name="robots" content="index, follow">'
    ad_tag = "" if (trust or error) else (AD + "\n")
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
        '<link rel="icon" href="/assets/survivors-arsenal/favicon.ico" sizes="any">\n'
        '<link rel="icon" href="/assets/survivors-arsenal/favicon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="/assets/survivors-arsenal/apple-touch-icon.png">\n'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={shared_v}">\n'
        f'<link rel="stylesheet" href="/assets/survivors-arsenal/theme.css?v={theme_v}">\n'
        f"{extra_css}"
        f"{ad_tag}"
        f"{extra_js}"
        f"{extra_ld}"
        "</head>\n"
        f'<body class="{cls}"{fmt_attr}>\n'
        '<a class="skip-link" href="#main-content">Skip to main content</a>\n'
        '<header class="site-header">\n'
        '  <div class="header-inner">\n'
        f'    <a class="brand" href="{BASE}">\n'
        '      <img src="/assets/survivors-arsenal/logo.svg" width="34" height="34" alt="">\n'
        '      <span class="brand-text"><span class="brand-name">Survivor\'s Arsenal</span><span class="brand-sub">MC 1.20.1 Mod Wiki</span></span>\n'
        "    </a>\n"
        '    <nav class="desktop-nav" data-reg aria-label="Section navigation"></nav>\n'
        '    <details class="mobile-nav">\n'
        "      <summary>Menu</summary>\n"
        '      <nav class="mobile-links" data-reg aria-label="Mobile section navigation"></nav>\n'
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
    icons = data["hub_icons"]
    weapons = data["weapons"]
    bp_weapons = [w for w in weapons if w["blueprint_required"]]
    modifiers = data["modifiers"]
    medical = data["medical"]
    recycling = data["recycling"]
    loot_tags = data["loot_tags"]
    structures = data["structures"]
    sa_recipes = data["still_alive_recipes"]
    serums = data["still_alive_serums"]
    total_serums = sum(s["tiers"] for s in serums)
    mods = data["modules"]

    # 6 Supply Rail entries (data-hub-entries, authentic 2D pixel icons, 2x3 grid on 390px)
    rail_items = [
        (f"{BASE}download-install-versions/", icons["install"], "Install & Forge", "Lib + Forge 47.4.10+"),
        (f"{BASE}essentials-weapons-gear/", icons["weapons"], f"{len(weapons)} Weapons", f"{len(bp_weapons)} Blueprint Unlocks"),
        (f"{BASE}essentials-weapons-gear/#medical-herbs", icons["medical"], f"{len(medical)} Medical & Herbs", "Heal & Recovery Stats"),
        (f"{BASE}loot-crates-decor/", icons["loot"], "Loot Crates & Decor", f"{len(loot_tags)} Loot Pool Tags"),
        (f"{BASE}loot-crates-decor/#recycling-db", icons["scrap"], f"{len(recycling)} Scrap Recipes", "Lib & Decor Recycling"),
        (f"{BASE}community-structures-still-alive/", icons["structures"], "Structures & Still Alive", f"{len(structures)} Builds + {total_serums} Serums"),
    ]
    rail_html = "".join(
        f'<a class="sa-rail-card" href="{href}">'
        f'<div class="sa-rail-top">{slot_icon(ico, eager=True)}<span class="sa-rail-title">{escape(lbl)}</span></div>'
        f'<span class="sa-rail-meta">{escape(meta)}</span></a>'
        for href, ico, lbl, meta in rail_items
    )

    # Blueprint weapon preview rows (first 6 iconic unlocks)
    bp_preview = "".join(
        f'<tr><td><a href="{BASE}essentials-weapons-gear/#wpn-{escape(w["id"])}"><strong>{escape(w["name"])}</strong></a></td>'
        f'<td>{escape(w["weapon_class"])}</td>'
        f'<td><span class="tag-pill tag-bp">{escape(w["blueprint_name"])}</span></td>'
        f'<td>{escape(", ".join(w["ingredients"][:3]))}</td></tr>'
        for w in bp_weapons[:6]
    )

    # Module comparison snapshot rows (all 6 modules)
    mod_rows = "".join(
        f'<tr><td><strong>{escape(m["name"])}</strong><br><small><code>{escape(m["id"])}</code></small></td>'
        f'<td>v{escape(m["version"])}</td>'
        f'<td>{escape(m["forge_range"])}</td>'
        f'<td>{escape(", ".join(m["required_deps"]))}</td>'
        f'<td>{m["downloads"]:,}</td></tr>'
        for m in mods
    )

    # Latest updates synchronized directly from pages manifest (sorted newest-first like footer)
    latest_pages = sorted(
        [p for p in pages_cfg["pages"] if p.get("slug") and not p.get("plain")],
        key=lambda p: p.get("updated", ""),
        reverse=True,
    )
    updates_html = "".join(
        f'<li><strong>{escape(p["updated"])}</strong> &mdash; <a href="{BASE}{escape(p["slug"])}/">{escape(p["title"])}</a></li>'
        for p in latest_pages
    )

    main_html = (
        '<section class="sa-hero-band" aria-label="Survivor\'s Arsenal Overview">\n'
        '  <div class="sa-hero-inner">\n'
        '    <div class="sa-hero-copy">\n'
        '      <span class="sa-kicker">Unofficial Minecraft Mod Database</span>\n'
        "      <h1>Survivor's Arsenal Mod Guide &amp; Wiki</h1>\n"
        '      <div class="sa-status-strip">\n'
        f'        <span>MC {escape(data["minecraft_version"])} {escape(data["loader"])}</span>\n'
        '        <span>&middot;</span>\n'
        f'        <span>{data["total_downloads_checked"]:,}+ CurseForge Downloads</span>\n'
        '        <span>&middot;</span>\n'
        f'        <span>Updated {escape(data["updated_display"])}</span>\n'
        "      </div>\n"
        f'      <p class="sa-hero-lead">Complete field reference extracted directly from all {len(mods)} Minecraft 1.20.1 Forge JARs: exact Forge 47.4.10+ dependencies, all {len(weapons)} Arsenal Table weapons, {len(medical)} medical consumables, {len(recycling)} scrap recycling recipes, {len(structures)} Community Structures, and Still Alive v0.1.73.</p>\n'
        '      <div class="sa-hero-actions">\n'
        f'        <a class="btn-primary" href="{BASE}download-install-versions/">Check 1.20.1 Dependencies</a>\n'
        f'        <a class="btn-secondary" href="{BASE}essentials-weapons-gear/?blueprint=yes#weapons-db">Browse {len(bp_weapons)} Blueprint Weapons</a>\n'
        "      </div>\n"
        '      <div class="sa-hero-visual">\n'
        f'        {img_tag("/assets/survivors-arsenal/promo/hero-crates-960.webp", alt="In-game Survivor\'s Arsenal metal cabinet, open cardboard box, olive ammo box, and wasteland supplies on a wooden platform", eager=True)}\n'
        "      </div>\n"
        "    </div>\n"
        f'    <nav class="sa-supply-rail" data-hub-entries aria-label="Core Survivor\'s Arsenal guides">{rail_html}</nav>\n'
        '    <div class="sa-hero-checker">\n'
        f'      {stack_checker_widget("hub", "1.20.1 Mod Stack & Dependency Checker", "Tick the Survivor\'s Arsenal modules you want to run to verify required JARs, minimum Forge/GeckoLib/Curios versions, and Legacy conflicts.")}\n'
        "    </div>\n"
        "  </div>\n"
        "</section>\n"
        '<section id="databases" aria-labelledby="board-h2">\n'
        '  <h2 id="board-h2">Core Databases &amp; Field Guides</h2>\n'
        '  <div class="sa-board">\n'
        '    <article class="sa-board-card is-feature">\n'
        f'      <div class="sa-board-head">{slot_icon(icons["weapons"])}<h3>Essentials: Weapons, Modifiers &amp; Medical</h3></div>\n'
        f'      <p>Search all {len(weapons)} Arsenal Table weapons ({len(bp_weapons)} blueprint-locked), {len(modifiers)} visual weapon modifiers, {len(data["upgrades"])} universal weapon upgrades, {len(data["armor_sets"])} armor sets, and {len(medical)} medical &amp; mixed-herb healing consumables.</p>\n'
        '      <div class="sa-board-links">\n'
        f'        <a class="link-main" href="{BASE}essentials-weapons-gear/">Open Weapons &amp; Gear DB</a>\n'
        f'        <a class="link-sub" href="{BASE}essentials-weapons-gear/?blueprint=yes#weapons-db">Filter {len(bp_weapons)} Blueprint Weapons</a>\n'
        "      </div>\n"
        "    </article>\n"
        '    <article class="sa-board-card is-feature">\n'
        f'      <div class="sa-board-head">{slot_icon(icons["loot"])}<h3>Loot Crates, Decor &amp; Scrap Recycling</h3></div>\n'
        f'      <p>Filter all {len(recycling)} built-in recycling recipes across Lib and Decor, inspect {len(loot_tags)} container loot pool tags, and set up locks, key duplication, power tools, and Lootr multiplayer crates.</p>\n'
        '      <div class="sa-board-links">\n'
        f'        <a class="link-main" href="{BASE}loot-crates-decor/">Open Loot &amp; Recycling DB</a>\n'
        f'        <a class="link-sub" href="{BASE}loot-crates-decor/?module=Decor#recycling-db">Filter Decor Scrap Recipes</a>\n'
        "      </div>\n"
        "    </article>\n"
        '    <article class="sa-board-card is-utility">\n'
        f'      <div class="sa-board-head">{slot_icon(icons["install"])}<h3>Download, Forge Dependencies &amp; Platform Status</h3></div>\n'
        '      <p>Fix 1.20.1 launch crashes fast: exact Forge 47.4.10+, GeckoLib 4.8.3+, Curios 5.14.1+, and Berezka API requirements, Legacy vs Modular rules, plus official Fabric, 1.21.1, and Bedrock 3D disambiguation.</p>\n'
        '      <div class="sa-board-links">\n'
        f'        <a class="link-main" href="{BASE}download-install-versions/">Install &amp; Versions Guide</a>\n'
        f'        <a class="link-sub" href="{BASE}download-install-versions/#fabric-bedrock">Fabric &amp; Bedrock Status</a>\n'
        "      </div>\n"
        "    </article>\n"
        '    <article class="sa-board-card is-utility">\n'
        f'      <div class="sa-board-head">{slot_icon(icons["structures"])}<h3>Community Structures &amp; Still Alive (1.20.1)</h3></div>\n'
        f'      <p>Exact spawn rules for all {len(structures)} forest structures (Watchtower, Quarantine Zone, Umbrella Bunker, Residential House) plus Still Alive v0.1.73\'s {len(sa_recipes)} recipes, {len(data["still_alive_turrets"])} turrets, and {total_serums}-tier Serum Synthesizer.</p>\n'
        '      <div class="sa-board-links">\n'
        f'        <a class="link-main" href="{BASE}community-structures-still-alive/">Structures &amp; Still Alive Guide</a>\n'
        f'        <a class="link-sub" href="{BASE}community-structures-still-alive/#still-alive-serums">View {total_serums} Upgrade Serums</a>\n'
        "      </div>\n"
        "    </article>\n"
        "  </div>\n"
        "</section>\n"
        '<section id="data-snapshot" aria-labelledby="snap-h2">\n'
        '  <h2 id="snap-h2">Live 1.20.1 Mod Ecosystem Snapshot</h2>\n'
        '  <div class="sa-kpi-row">\n'
        f'    <div class="sa-kpi"><strong>{len(weapons) + len(modifiers) + len(data["misc_items"]) + len(data["upgrades"])}</strong><span>Arsenal Table Recipes (Essentials)</span></div>\n'
        f'    <div class="sa-kpi"><strong>{len(recycling)}</strong><span>Scrap Recycling Recipes (Lib + Decor)</span></div>\n'
        f'    <div class="sa-kpi"><strong>{len(medical)}</strong><span>Medical &amp; Mixed Herb Consumables</span></div>\n'
        f'    <div class="sa-kpi"><strong>{len(structures)} + {total_serums}</strong><span>Forest Structures &amp; Still Alive Serums</span></div>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Module</th><th>Latest 1.20.1</th><th>Forge Min</th><th>Mandatory Dependencies</th><th>CurseForge DLs</th></tr></thead><tbody>\n'
        f'    {mod_rows}\n'
        "  </tbody></table></div>\n"
        '  <h3>Featured Blueprint-Locked Weapons (Preview)</h3>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Weapon</th><th>Class</th><th>Required Blueprint</th><th>Core Ingredients</th></tr></thead><tbody>\n'
        f'    {bp_preview}\n'
        "  </tbody></table></div>\n"
        '  <p>Official Java modules are distributed on <a href="https://www.curseforge.com/minecraft/mc-mods/sa-essentials" target="_blank" rel="noopener noreferrer">CurseForge: Survivor\'s Arsenal: Essentials</a> and <a href="https://www.curseforge.com/minecraft/mc-mods/survivors-arsenal-loot-crates-decor" target="_blank" rel="noopener noreferrer">CurseForge: Loot Crates &amp; Decor</a>.</p>\n'
        "</section>\n"
        '<section id="latest-updates" aria-labelledby="upd-h2">\n'
        '  <h2 id="upd-h2">Latest Guide Updates</h2>\n'
        f'  <ul class="sa-updates-list">{updates_html}</ul>\n'
        "</section>\n"
        f'{faq_section(data["faqs"]["home"])}\n'
    )
    title = "Survivor's Arsenal Mod Guide & Wiki (Minecraft 1.20.1)"
    desc = (
        f"Survivor's Arsenal Minecraft 1.20.1 Forge wiki: exact dependencies, {len(weapons)} Essentials weapons, "
        f"{len(recycling)} recycling recipes, Loot Crates, Community Structures & Still Alive."
    )
    return (
        shell(
            BASE,
            title,
            desc,
            main_html,
            "/assets/survivors-arsenal/promo/hero-crates-960.webp",
            fmt="hub",
            home=True,
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["home"]],
    )


def build_install(data):
    mods = data["modules"]
    plat_rows = "".join(
        f'<tr><td><strong>{escape(p["platform"])}</strong></td>'
        f'<td>{escape(p["supported"])}</td>'
        f'<td>{escape(p["modules"])}</td>'
        f'<td>{escape(p["notes"])}</td></tr>'
        for p in data["platform_matrix"]
    )
    dep_rows = "".join(
        f'<tr><td><strong>{escape(m["name"])}</strong><br><small><code>{escape(m["file"])}</code></small></td>'
        f'<td>v{escape(m["version"])}<br><small>{escape(m["uploaded"])}</small></td>'
        f'<td><code>{escape(m["forge_range"])}</code></td>'
        f'<td>{escape(", ".join(m["required_deps"]))}</td>'
        f'<td>{escape(", ".join(m["optional_deps"]) if m["optional_deps"] else "None")}</td></tr>'
        for m in mods
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Survivor's Arsenal Download, Dependencies, Fabric &amp; Bedrock (1.20.1)</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">Forge 1.20.1 (47.4.10+)</span></p>\n'
        '<div class="answer-box">\n'
        "  <p><strong>Recommended 1.20.1 install:</strong> Run <strong>Minecraft 1.20.1 with Forge &gt;= 47.4.10 (&lt; 48)</strong> and install the 3 modern modules — <strong>Survivor's Arsenal: Lib (1.0.1)</strong>, <strong>Essentials (1.0.0)</strong>, and <strong>Loot Crates &amp; Decor (1.0.3)</strong> — plus mandatory libraries <strong>GeckoLib &gt;= 4.8.3 (&lt; 5.0)</strong> and <strong>Curios API &gt;= 5.14.1</strong>. Never mix <strong>Legacy 1.1.7</strong> into the same mods folder.</p>\n"
        "</div>\n"
        '<div class="table-wrap"><table><thead><tr><th>Platform / Loader</th><th>Status</th><th>Active Files</th><th>Important Boundary</th></tr></thead><tbody>\n'
        f'  {plat_rows}\n'
        "</tbody></table></div>\n"
        f'{toc_bar([("stack-checker", "Interactive Dependency Checker"), ("module-deps", "All 6 Modules & Exact Forge Ranges"), ("install-steps", "Step-by-Step Forge Install"), ("legacy-vs-modular", "Legacy 1.1.7 vs Modular Split"), ("fabric-bedrock", "Fabric, 1.21.1 & Bedrock 3D"), ("faq", "FAQ")])}\n'
        '<section id="stack-checker" aria-labelledby="chk-h2">\n'
        '  <h2 id="chk-h2">Interactive Mod Stack &amp; Crash Checker</h2>\n'
        '  <div class="tool-panel">\n'
        f'    {stack_checker_widget("inst", "Build Your Exact 1.20.1 Mod List", "Check the modules you plan to load. The checker flags Legacy conflicts and upgrades your Forge minimum to 47.4.10+ when Decor is included.")}\n'
        "  </div>\n"
        f'  {shot_figure("/assets/survivors-arsenal/frames/jei-scrap-axe-960.webp", "In-game Minecraft 1.20.1 JEI crafting screen showing Survivor\'s Arsenal Core Scrap Axe recipe on the left and Decor crates, lockers, and street signs in the JEI sidebar", eager=True)}\n'
        "</section>\n"
        '<section id="module-deps" aria-labelledby="dep-h2">\n'
        f'  <h2 id="dep-h2">All {len(mods)} Survivor\'s Arsenal Modules &amp; Exact Dependencies</h2>\n'
        "  <p>Every version floor and ceiling below comes directly from each release JAR's <code>META-INF/mods.toml</code> manifest. Because <code>sa_decor 1.0.3</code> enforces <code>forge [47.4.10,48)</code> and <code>geckolib [4.8.3,5)</code>, Forge builds below 47.4.10 or GeckoLib 5.x fail Forge dependency validation at launch.</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Module &amp; JAR</th><th>Version / Date</th><th>Forge Range</th><th>Mandatory Dependencies</th><th>Optional Compatibility</th></tr></thead><tbody>\n'
        f'    {dep_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="install-steps" aria-labelledby="steps-h2">\n'
        '  <h2 id="steps-h2">How to Install Survivor\'s Arsenal on Forge 1.20.1</h2>\n'
        "  <h3>Modern 3-Module Split (Recommended Path)</h3>\n"
        "  <ol>\n"
        "    <li><strong>Install Forge 1.20.1 (47.4.10 or newer, below 48):</strong> Create a 1.20.1 Forge profile in the CurseForge App, Prism Launcher, or the official Minecraft Launcher.</li>\n"
        '    <li><strong>Download the core trio from CurseForge:</strong> Grab <strong>Survivor\'s Arsenal: Lib</strong> (<code>sa-library</code>), <a href="https://www.curseforge.com/minecraft/mc-mods/sa-essentials" target="_blank" rel="noopener noreferrer">Survivor\'s Arsenal: Essentials</a>, and <a href="https://www.curseforge.com/minecraft/mc-mods/survivors-arsenal-loot-crates-decor" target="_blank" rel="noopener noreferrer">Loot Crates &amp; Decor</a>.</li>\n'
        "    <li><strong>Add required modern libraries:</strong> Place <strong>GeckoLib &gt;= 4.8.3 (&lt; 5.0)</strong> and <strong>Curios API &gt;= 5.14.1</strong> into your <code>mods</code> folder.</li>\n"
        "    <li><strong>Add recommended companion mods:</strong> Install <strong>JEI 15.20.0.112+</strong> to browse all 163 recycling recipes and Serum Synthesizer tiers in-game, <strong>Lootr 0.7.28+</strong> for multiplayer crates, and <strong>TACZ 1.0.0+</strong> so the Essentials Merchant stocks firearms.</li>\n"
        "    <li><strong>Launch and verify (modern modular path only):</strong> Confirm no old <code>survivorsarsenal-1.1.7*.jar</code> Legacy file remains in your <code>mods</code> folder before loading a modern modular world.</li>\n"
        "  </ol>\n"
        "  <h3>Legacy 1.1.7 (+ Community Structures 1.0.1) Install &amp; Launch Check</h3>\n"
        '  <div class="info-card"><p><strong>Separate Legacy path:</strong> If you are intentionally running an old Pre-Alpha world or <strong>Community Structures 1.0.1</strong>, keep <code>survivorsarsenal-1.1.7*.jar</code> in your <code>mods</code> folder and remove all modern modular JARs (<code>sa_core</code>, <code>sa_combat</code>, <code>sa_decor</code>, and <code>sa_still_alive</code>). Install <strong>Forge &gt;= 47.4.0 (&lt; 48)</strong>, <strong>MrCrayfish Framework &gt;= 0.8.0</strong>, <strong>Curios API &gt;= 5.14.1</strong>, <strong>GeckoLib &gt;= 4.4.4</strong>, and—when Community Structures 1.0.1 is loaded—<strong>Berezka API &gt;= 1.2.9.1</strong>, then confirm before launch that no <code>sa_*.jar</code> files exist alongside the Legacy JAR.</p></div>\n'
        "</section>\n"
        '<section id="legacy-vs-modular" aria-labelledby="leg-h2">\n'
        '  <h2 id="leg-h2">Legacy 1.1.7 vs Modern Modular Split</h2>\n'
        '  <div class="warn-box"><strong>Do not combine both branches:</strong> <code>Survivor\'s Arsenal [Legacy]</code> uses mod ID <code>survivorsarsenal</code> and requires <code>framework &gt;= 0.8.0</code> (MrCrayfish\'s Framework), while the modern split uses <code>sa_core</code>, <code>sa_combat</code>, and <code>sa_decor</code> without Framework.</div>\n'
        '  <div class="card-grid">\n'
        '    <article class="info-card"><h3>Use Modern 3-Module Split (Recommended)</h3><p>Gives you 278 Essentials combat/medical items, 412 Decor blocks, 415 loot tables, Arsenal Table weapon upgrades, Lootr multiplayer integration, and direct compatibility with <a href="' + BASE + 'community-structures-still-alive/#still-alive">Still Alive (JAR v0.1.73 / CurseForge 0.2.5)</a>.</p></article>\n'
        '    <article class="info-card"><h3>Use Legacy 1.1.7 Only for Old Worlds or Legacy Structures</h3><p>Keep <code>survivorsarsenal-1.1.7_test_version.jar</code> (uploaded 15 Dec 2026) when loading Pre-Alpha saves built on its 7 built-in structures (<code>gas_station</code>, <code>mini_gas_station</code>, <code>house1-5</code>) or pairing with <a href="' + BASE + 'community-structures-still-alive/#community-structures">Community Structures 1.0.1</a> (whose NBT templates reference <code>survivorsarsenal:*</code> block IDs).</p></article>\n'
        "  </div>\n"
        "</section>\n"
        '<section id="fabric-bedrock" aria-labelledby="fb-h2">\n'
        '  <h2 id="fb-h2">Fabric, Minecraft 1.21.1 &amp; Bedrock Edition Status</h2>\n'
        '  <div class="card-grid">\n'
        '    <article class="info-card"><h3>Is There a Fabric or NeoForge Version?</h3><p>No official Fabric build exists as of 22 Dec 2026. All 6 CurseForge Java jars declare <code>modLoader="javafml"</code> targeting Forge 47.x on Minecraft 1.20.1, and no native Fabric jar is published by the official authors on CurseForge.</p></article>\n'
        '    <article class="info-card"><h3>When Is Minecraft 1.21.1 Releasing?</h3><p>The developers confirmed on the Lib, Essentials, and Decor project pages that 1.20.1 is feature-complete (bug fixes only) and moved the full rework—including the new zombie system—to Minecraft 1.21.1. Until 1.21.1 launches, <a href="' + BASE + 'community-structures-still-alive/#still-alive">Still Alive (JAR v0.1.73 / CF 0.2.5)</a> extends the 3-module 1.20.1 stack.</p></article>\n'
        '    <article class="info-card"><h3>Bedrock Edition (Survivor\'s arsenal :3D)</h3><p>The Bedrock addon <a href="https://www.curseforge.com/minecraft-bedrock/addons/survivors-arsenal-3d" target="_blank" rel="noopener noreferrer">Survivor\'s arsenal :3D on CurseForge</a> (<code>.mcaddon</code>) is created independently by <strong>Cheezy_boi</strong> and focuses on 3D improvised melee weapons. It does not share code, loot crates, or updates with the Java Edition Forge series.</p></article>\n'
        "  </div>\n"
        "</section>\n"
        f'{faq_section(data["faqs"]["install"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Survivor's Arsenal Download, Dependencies, Fabric & Bedrock"
    desc = "Install Survivor's Arsenal on Minecraft 1.20.1 Forge: exact Forge 47.4.10+, GeckoLib, Curios & Berezka API dependencies, Legacy conflicts, Fabric & Bedrock."
    return (
        shell(
            f"{BASE}download-install-versions/",
            title,
            desc,
            main_html,
            "/assets/survivors-arsenal/frames/jei-scrap-axe-960.webp",
            fmt="platform",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["install"]],
    )


def build_essentials(data):
    weapons = data["weapons"]
    bp_weapons = [w for w in weapons if w["blueprint_required"]]
    modifiers = data["modifiers"]
    upgrades = data["upgrades"]
    misc_items = data["misc_items"]
    medical = data["medical"]
    armor_sets = data["armor_sets"]

    w_classes = sorted({w["weapon_class"] for w in weapons})
    w_opts = "".join(f'<option value="{escape(c)}">{escape(c)}</option>' for c in w_classes)

    # Medical rows (27 items, 20/27 flat 2D icons, sorted by healing value desc default)
    med_rows = []
    for m in sorted(medical, key=lambda x: (-x["healing_value"], x["name"])):
        rec_txt = (
            f'Recovery Lv.{m["recovery_amplifier"] + 1} ({round(m["recovery_duration_ticks"]/20.0, 1)}s)'
            if m["recovery_duration_ticks"] > 0
            else "None"
        )
        ico = slot_icon(m["icon"])
        med_rows.append(
            f'<tr id="med-{escape(m["id"])}" data-item-row data-name="{escape(m["name"])}" '
            f'data-fa="{escape(m["type"])}" data-num="{m["healing_value"]}" data-num2="{m["healing_time_sec"]}">'
            f'<td><div class="item-cell">{ico}<strong>{escape(m["name"])}</strong></div></td>'
            f'<td><span class="tag-pill">{escape(m["type"])}</span></td>'
            f'<td><strong>{m["healing_value"]}</strong></td>'
            f'<td>{m["healing_charges"]}</td>'
            f'<td>{m["healing_time_sec"]}s</td>'
            f'<td>{escape(rec_txt)}</td></tr>'
        )
    med_rows.append('<tr data-empty-row hidden><td colspan="6">No medical item matches your filter. Click Reset to view all 27 consumables.</td></tr>')

    # Weapon rows (all 49 Arsenal Table crafting weapons)
    wpn_rows = []
    for w in weapons:
        bp_badge = (
            f'<span class="tag-pill tag-bp">{escape(w["blueprint_name"])}</span>'
            if w["blueprint_required"]
            else '<span class="tag-pill tag-ok">Unlocked</span>'
        )
        wpn_rows.append(
            f'<tr id="wpn-{escape(w["id"])}" data-item-row data-name="{escape(w["name"])}" '
            f'data-fa="{escape(w["weapon_class"])}" data-fb="{"yes" if w["blueprint_required"] else "no"}">'
            f'<td><strong>{escape(w["name"])}</strong><br><small><code>{escape(w["item_id"])}</code></small></td>'
            f'<td>{escape(w["weapon_class"])}</td>'
            f'<td>{escape(w["combat_style"])}</td>'
            f'<td>{bp_badge}</td>'
            f'<td>{escape(", ".join(w["ingredients"]))}</td></tr>'
        )
    wpn_rows.append(f'<tr data-empty-row hidden><td colspan="5">No weapon matches your filter. Click Reset to view all {len(weapons)} Arsenal Table weapons.</td></tr>')

    # Modifiers table (22 recipes, 21/22 exact 16x16 GUI icons)
    mod_rows = "".join(
        f'<tr><td><div class="item-cell">{slot_icon(m["icon"])}<strong>{escape(m["modifier"])}</strong></div></td>'
        f'<td>{escape(m["target"])}</td>'
        f'<td>{escape(", ".join(m["ingredients"]))}</td></tr>'
        for m in modifiers
    )

    # Upgrades cards (4 universal upgrades with exact GUI icons)
    upg_cards = []
    for u in upgrades:
        lvl_lines = "".join(
            f'<li><strong>Lv.{escape(lvl)}:</strong> {escape(", ".join(ings))}</li>'
            for lvl, ings in u["levels"].items()
        )
        upg_cards.append(
            f'<article class="info-card"><div class="item-cell">{slot_icon(u["icon"])}<h3>{escape(u["name"])}</h3></div>'
            f'<ul>{lvl_lines}</ul></article>'
        )

    # Armor sets table (7/7 verified 2D armor icons)
    armor_rows = "".join(
        f'<tr><td><div class="item-cell">{slot_icon(a["icon"])}<strong>{escape(a["name"])}</strong></div></td>'
        f'<td><span class="tag-pill">{escape(a["tier"])}</span></td>'
        f'<td>{escape(a["source"])}</td>'
        f'<td>{escape(a["notes"])}</td></tr>'
        for a in armor_sets
    )

    # Misc items (Armor Plates I-III, Repair Kits I-III, Explosives, Bolts)
    misc_rows = "".join(
        f'<tr><td><div class="item-cell">{slot_icon(x["icon"])}<strong>{escape(x["name"])}</strong> (x{x["output_count"]})</div></td>'
        f'<td><span class="tag-pill">{escape(x["category"])}</span></td>'
        f'<td>{escape(", ".join(x["ingredients"]))}</td></tr>'
        for x in misc_items
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Survivor's Arsenal: Essentials Weapons, Modifiers, Armor &amp; Medical</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">Essentials v1.0.0 &middot; 101 Arsenal Recipes</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>Core progression loop:</strong> Craft an <strong>Arsenal Table</strong> first, break down wasteland furniture for Metal Scrap and Weapon Parts, start with unlocked melee like <strong>Fire Axe</strong> or <strong>Aluminum Baseball Bat</strong>, then hunt blueprints for the {len(bp_weapons)} top-tier weapons (<strong>Katana</strong>, <strong>Lucille</strong>, <strong>Compound Bow</strong>, <strong>Chainsaw Sword</strong>) and pair <strong>First Aid Kit</strong> or <strong>Mixed G+R+Y Herbs</strong> for high-value healing.</p>\n'
        "</div>\n"
        '<div class="tool-panel filter-bar" data-filter-table="weapons-table" data-filter-noun="Arsenal Table weapons" data-param-a="class" data-param-b="blueprint">\n'
        '  <div class="tool-controls">\n'
        '    <div class="tool-field"><label for="wpn-search">Search Weapon or Material</label><input id="wpn-search" type="search" data-filter-search placeholder="e.g. Katana, Lucille, Ashen Steel, Axe..."></div>\n'
        f'    <div class="tool-field"><label for="wpn-class">Weapon Class</label><select id="wpn-class" data-filter-a><option value="all">All Classes ({len(weapons)})</option>{w_opts}</select></div>\n'
        f'    <div class="tool-field"><label for="wpn-bp">Blueprint Lock</label><select id="wpn-bp" data-filter-b><option value="all">All Weapons</option><option value="yes">Blueprint Required ({len(bp_weapons)})</option><option value="no">Unlocked Immediately ({len(weapons) - len(bp_weapons)})</option></select></div>\n'
        '    <div class="tool-field"><button type="button" class="btn-secondary" data-filter-reset>Reset</button></div>\n'
        "  </div>\n"
        f'  <p class="tool-status" data-filter-status aria-live="polite">Showing {len(weapons)} of {len(weapons)} Arsenal Table weapons</p>\n'
        "</div>\n"
        f'{toc_bar([("weapons-db", f"All {len(weapons)} Weapons"), ("modifiers-db", f"{len(modifiers)} Weapon Modifiers"), ("upgrades-armor", "Upgrades, Plates & Armor"), ("medical-herbs", f"{len(medical)} Medical & Herbs"), ("explosives-misc", f"{len(misc_items)} Explosives & Misc"), ("faq", "FAQ")])}\n'
        '<section id="weapons-db" aria-labelledby="wpn-h2">\n'
        f'  <h2 id="wpn-h2">All {len(weapons)} Arsenal Table Weapons &amp; Crafting Recipes</h2>\n'
        "  <p>Essentials includes 54 Better Combat weapon attribute profiles and relies on the <strong>Arsenal Table</strong> for all weapon crafting. Core status effects from <code>sa_core</code> include <strong>Bleeding</strong> and <strong>Electric Shock</strong>.</p>\n"
        '  <div class="table-wrap"><table id="weapons-table"><thead><tr><th>Weapon</th><th>Class</th><th>Better Combat Style</th><th>Blueprint</th><th>Arsenal Table Ingredients</th></tr></thead><tbody>\n'
        f'    {"".join(wpn_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/survivors-arsenal/frames/combat-bleeding-cleaver-960.webp", "In-game Survivor\'s Arsenal melee combat showing the Cleaver inflicting red Bleeding particle spirals with stop sign shield and blades in the hotbar", eager=True)}\n'
        f'    {shot_figure("/assets/survivors-arsenal/frames/combat-armor-umbrella-960.webp", "Player wearing the dark Umbrella Corp Uniform gas mask and tactical vest in Minecraft 1.20.1 with military and emergency armor sets in the hotbar")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="modifiers-db" aria-labelledby="mod-h2">\n'
        f'  <h2 id="mod-h2">All {len(modifiers)} Weapon Modifiers (Arsenal Table)</h2>\n'
        "  <p>Modifiers visually alter supported weapons and add tactical traits (bleed/barbed wire, electric shock kits, sights, silencers, or extended magazines). You can strip an installed modifier back to normal at the Arsenal Table anytime.</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Modifier</th><th>Compatible Weapon</th><th>Ingredients</th></tr></thead><tbody>\n'
        f'    {mod_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="upgrades-armor" aria-labelledby="ua-h2">\n'
        f'  <h2 id="ua-h2">{len(upgrades)} Universal Weapon Upgrades &amp; {len(armor_sets)} Armor Sets</h2>\n'
        "  <p>Unlike single-weapon modifiers, these 4 universal upgrade tracks scale across multiple tiers directly on the Arsenal Table:</p>\n"
        f'  <div class="card-grid">{"".join(upg_cards)}</div>\n'
        "  <h3>Wasteland Armor Progression</h3>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Armor Set</th><th>Stage</th><th>Primary Source</th><th>Role &amp; Notes</th></tr></thead><tbody>\n'
        f'    {armor_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="medical-herbs" aria-labelledby="med-h2">\n'
        f'  <h2 id="med-h2">All {len(medical)} Medical &amp; Mixed Herb Consumables</h2>\n'
        "  <p>Heal values, charge counts, application times (ticks converted at 20 ticks/sec), and Recovery buff durations below come directly from <code>sa_combat</code>'s Legendary Survival Overhaul body-damage definitions. Pair <strong>First Aid Kit</strong> for maximum total healing or <strong>First Aid Spray</strong> / <strong>Mixed G+R+Y Herbs</strong> for fast combat recovery.</p>\n"
        '  <div class="tool-panel" data-filter-table="medical-table" data-filter-noun="medical consumables" data-param-a="medtype">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="med-search">Search Medical Item</label><input id="med-search" type="search" data-filter-search placeholder="e.g. Herb, Bandage, Morphine, Spray..."></div>\n'
        '      <div class="tool-field"><label for="med-type">Category</label><select id="med-type" data-filter-a><option value="all">All Consumables</option><option value="Medical Supply">Medical Supply</option><option value="Mixed Herbs">Mixed Herbs</option></select></div>\n'
        '      <div class="tool-field"><label for="med-sort">Sort Order</label><select id="med-sort" data-filter-sort><option value="heal-desc">Highest Heal First</option><option value="time-asc">Fastest Use Time</option><option value="name-asc">Name A-Z</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" data-filter-reset>Reset</button></div>\n'
        "    </div>\n"
        f'    <p class="tool-status" data-filter-status aria-live="polite">Showing {len(medical)} of {len(medical)} medical consumables</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="medical-table"><thead><tr><th>Consumable</th><th>Category</th><th>Heal Value</th><th>Charges</th><th>Use Time</th><th>Recovery Effect</th></tr></thead><tbody>\n'
        f'    {"".join(med_rows)}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="explosives-misc" aria-labelledby="misc-h2">\n'
        f'  <h2 id="misc-h2">Armor Plates, Explosives, Bolts &amp; Repair Kits ({len(misc_items)} Recipes)</h2>\n'
        '  <p>Crafted under the <strong>Miscellaneous</strong> tab of the Arsenal Table. Need more Weapon Parts, Metal Sheets, or Electric Scrap? Check the <a href="' + BASE + 'loot-crates-decor/#recycling-db">163 Scrap Recycling Recipes</a>, or download Essentials on <a href="https://www.curseforge.com/minecraft/mc-mods/sa-essentials" target="_blank" rel="noopener noreferrer">CurseForge: Survivor\'s Arsenal: Essentials</a>.</p>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Item</th><th>Category</th><th>Arsenal Table Ingredients</th></tr></thead><tbody>\n'
        f'    {misc_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        f'{faq_section(data["faqs"]["essentials"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Survivor's Arsenal: Essentials Weapons, Modifiers & Medical"
    desc = (
        f"Complete Survivor's Arsenal: Essentials (1.20.1) database: all {len(weapons)} Arsenal Table weapons, "
        f"{len(bp_weapons)} blueprints, {len(modifiers)} modifiers, {len(armor_sets)} armor sets & {len(medical)} medical items."
    )
    return (
        shell(
            f"{BASE}essentials-weapons-gear/",
            title,
            desc,
            main_html,
            "/assets/survivors-arsenal/frames/combat-armor-umbrella-960.webp",
            fmt="database",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["essentials"]],
    )


def build_decor(data):
    recycling = data["recycling"]
    lib_cnt = sum(1 for r in recycling if r["module"] == "Lib")
    dec_cnt = sum(1 for r in recycling if r["module"] == "Decor")
    loot_tags = data["loot_tags"]
    utils = data["decor_utility_items"]

    rec_rows = []
    for r in recycling:
        rec_rows.append(
            f'<tr id="rec-{escape(r["id"])}" data-item-row data-name="{escape(r["input_name"])}" data-fa="{escape(r["module"])}">'
            f'<td><div class="item-cell">{slot_icon(r["icon"])}<strong>{escape(r["input_name"])}</strong></div></td>'
            f'<td><span class="tag-pill">{escape(r["module"])}</span></td>'
            f'<td>{escape(", ".join(r["outputs"]))}</td></tr>'
        )
    rec_rows.append(f'<tr data-empty-row hidden><td colspan="3">No recycling recipe matches your query. Click Reset to show all {len(recycling)} recipes.</td></tr>')

    util_rows = "".join(
        f'<tr><td><div class="item-cell">{slot_icon(u["icon"])}<strong>{escape(u["name"])}</strong></div></td>'
        f'<td><span class="tag-pill">{escape(u["role"])}</span></td>'
        f'<td>{escape(u["notes"])}</td></tr>'
        for u in utils
    )

    tag_rows = "".join(
        f'<tr><td><strong>{escape(t["label"])}</strong><br><small><code>{escape(t["tag"])}</code></small></td>'
        f'<td>{t["item_count"]}</td>'
        f'<td>{escape(", ".join(t["sample_items"]))}</td></tr>'
        for t in loot_tags
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Survivor's Arsenal: Loot Crates, Decor &amp; Recycling Database</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">Decor v1.0.3 &middot; 412 Blocks &middot; {len(recycling)} Recycling</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>Scavenging &amp; scrap core:</strong> <strong>Loot Crates &amp; Decor (v1.0.3)</strong> adds 412 post-apocalyptic props, lootable containers, locks, electrical systems, and Air Drops on <strong>Forge 47.4.10+</strong> (requires Lib + GeckoLib 4.8.3+; Essentials is optional). Break down salvaged gear and furniture via <strong>{len(recycling)} recycling recipes</strong> ({lib_cnt} in Lib + {dec_cnt} in Decor) to feed your Arsenal Table.</p>\n'
        "</div>\n"
        '<div class="tool-panel filter-bar" data-filter-table="recycling-table" data-filter-noun="recycling recipes" data-param-a="module">\n'
        '  <div class="tool-controls">\n'
        '    <div class="tool-field"><label for="rec-search">Search Input Item or Scrap Output</label><input id="rec-search" type="search" data-filter-search placeholder="e.g. Metal Scrap, Electric Scrap, Wire, Fridge, Pipe..."></div>\n'
        f'    <div class="tool-field"><label for="rec-mod">Source Module</label><select id="rec-mod" data-filter-a><option value="all">All Modules ({len(recycling)})</option><option value="Decor">Loot Crates &amp; Decor ({dec_cnt})</option><option value="Lib">Survivor\'s Arsenal: Lib ({lib_cnt})</option></select></div>\n'
        '    <div class="tool-field"><button type="button" class="btn-secondary" data-filter-reset>Reset</button></div>\n'
        "  </div>\n"
        f'  <p class="tool-status" data-filter-status aria-live="polite">Showing {len(recycling)} of {len(recycling)} recycling recipes</p>\n'
        "</div>\n"
        f'{toc_bar([("recycling-db", f"All {len(recycling)} Scrap Recipes"), ("utility-tools", "Locks, Keys, Power & Air Drops"), ("loot-tags", f"All {len(loot_tags)} Loot Pool Tags"), ("multiplayer-lootr", "Lootr Co-op & Modpack Tips"), ("faq", "FAQ")])}\n'
        '<section id="recycling-db" aria-labelledby="rec-h2">\n'
        f'  <h2 id="rec-h2">All {len(recycling)} Scrap Recycling Recipes (Lib &amp; Decor)</h2>\n'
        "  <p>Every entry below is read directly from <code>sa_core:recycling</code> JSON recipes inside <code>sa_lib 1.0.1</code> and <code>sa_decor 1.0.3</code>. Search for a target material like <em>Electric Scrap</em>, <em>Metal Sheet</em>, or <em>Rubber</em> to see every item you can break down for it.</p>\n"
        '  <div class="table-wrap"><table id="recycling-table"><thead><tr><th>Salvaged Input</th><th>Module</th><th>Scrap &amp; Material Outputs</th></tr></thead><tbody>\n'
        f'    {"".join(rec_rows)}\n'
        "  </tbody></table></div>\n"
        '  <div class="shot-grid">\n'
        f'    {shot_figure("/assets/survivors-arsenal/frames/decor-loot-crates-960.webp", "Survivor\'s Arsenal Loot Crates & Decor blocks placed outdoors: grey wall cabinet, open cardboard box, olive ammo box, and scattered wasteland supplies", eager=True)}\n'
        f'    {shot_figure("/assets/survivors-arsenal/frames/decor-cash-register-960.webp", "In-game Cash Register block and teal hospital curtain from Survivor\'s Arsenal Decor with functional wasteland furniture items in the hotbar")}\n'
        "  </div>\n"
        "</section>\n"
        '<section id="utility-tools" aria-labelledby="util-h2">\n'
        '  <h2 id="util-h2">Locks, Key Duplication, Power Wiring &amp; Functional Props</h2>\n'
        "  <p>Beyond cosmetic furniture (chairs you can sit in, working microwaves, barricades, barbed wire, and bear traps), Decor provides 8 core utility items for base security, electrical circuits, and modpack loot setup:</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Utility Item</th><th>Role</th><th>Verified Behavior</th></tr></thead><tbody>\n'
        f'    {util_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="loot-tags" aria-labelledby="tags-h2">\n'
        f'  <h2 id="tags-h2">All {len(loot_tags)} Container Loot Pool Tags (sa_decor)</h2>\n'
        "  <p>Loot Crates &amp; Decor groups scavengeable items into modular item tags under <code>data/sa_decor/tags/items/</code> so modpack authors and datapacks can customize Military Crates, Medicinal Cabinets, Fridges, and Lockers without rewriting 415 block loot tables:</p>\n"
        '  <div class="table-wrap"><table><thead><tr><th>Loot Pool Tag</th><th>Entries</th><th>Sample Items</th></tr></thead><tbody>\n'
        f'    {tag_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="multiplayer-lootr" aria-labelledby="mp-h2">\n'
        '  <h2 id="mp-h2">Multiplayer Lootr Setup &amp; Official Download</h2>\n'
        '  <div class="card-grid">\n'
        '    <article class="info-card"><h3>Lootr Per-Player Containers</h3><p><code>sa_decor 1.0.3</code> ships optional integration with <strong>Lootr &gt;= 0.7.28</strong>. On co-op servers, adding Lootr ensures every player gets fresh loot from Military Crates, Ammo Boxes, and Fridges rather than racing for one shared chest.</p></article>\n'
        '    <article class="info-card"><h3>Restoring Lootable Environment Props</h3><p>If environmental props like trash piles or paper do not loot by default in your 1.20.1 world, install <a href="' + BASE + 'community-structures-still-alive/#still-alive">Survivor\'s Arsenal: Still Alive</a> or download Decor updates from <a href="https://www.curseforge.com/minecraft/mc-mods/survivors-arsenal-loot-crates-decor" target="_blank" rel="noopener noreferrer">CurseForge: Loot Crates &amp; Decor</a>.</p></article>\n'
        "  </div>\n"
        "</section>\n"
        f'{faq_section(data["faqs"]["decor"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Survivor's Arsenal: Loot Crates, Decor & Recycling Guide"
    desc = (
        f"Survivor's Arsenal: Loot Crates & Decor (1.20.1) database: all {len(recycling)} Lib & Decor scrap recycling recipes, "
        f"{len(loot_tags)} loot pool tags, locks, keys, power wiring & Lootr."
    )
    return (
        shell(
            f"{BASE}loot-crates-decor/",
            title,
            desc,
            main_html,
            "/assets/survivors-arsenal/frames/decor-loot-crates-960.webp",
            fmt="database",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["decor"]],
    )


def build_structures_still_alive(data):
    structs = data["structures"]
    recipes = data["still_alive_recipes"]
    serums = data["still_alive_serums"]
    turrets = data["still_alive_turrets"]
    total_serums = sum(s["tiers"] for s in serums)

    struct_rows = "".join(
        f'<tr><td><strong>{escape(s["name"])}</strong><br><small>by {escape(s["builder"])}</small></td>'
        f'<td><code>{escape(s["biomes"])}</code> (Flat terrain only)</td>'
        f'<td>Spacing {s["spacing"]} / Sep {s["separation"]}</td>'
        f'<td>{s["y_offset"]}</td>'
        f'<td>{escape(s["notes"])}</td></tr>'
        for s in structs
    )

    turret_rows = "".join(
        f'<tr><td><strong>{escape(t["name"])}</strong></td>'
        f'<td>{escape(t["ammo"])}</td>'
        f'<td>{escape(t["upgrade"])}</td>'
        f'<td>{escape(t["notes"])}</td></tr>'
        for t in turrets
    )

    serum_rows = "".join(
        f'<tr><td><strong>{escape(s["name"])}</strong></td>'
        f'<td>{s["tiers"]} Tiers</td>'
        f'<td>{escape(s["effect"])}</td>'
        f'<td>{escape(s["unlock"])}</td></tr>'
        for s in serums
    )

    sa_rec_rows = []
    for r in recipes:
        sa_rec_rows.append(
            f'<tr id="sa-{escape(r["id"])}" data-item-row data-name="{escape(r["name"])}" data-fa="{escape(r["category"])}">'
            f'<td><div class="item-cell">{slot_icon(r["icon"])}<strong>{escape(r["name"])}</strong> (x{r["output_count"]})</div></td>'
            f'<td><span class="tag-pill">{escape(r["category"].title())}</span></td>'
            f'<td>{escape(", ".join(r["ingredients"]))}</td></tr>'
        )
    sa_rec_rows.append(f'<tr data-empty-row hidden><td colspan="3">No Still Alive recipe matches your filter. Click Reset to show all {len(recipes)} recipes.</td></tr>')

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>\n'
        "<h1>Survivor's Arsenal Community Structures &amp; Still Alive (1.20.1)</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">Structures v1.0.1 &middot; Still Alive v0.1.73</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p><strong>Two separate 1.20.1 community addons:</strong> <strong>Survivor\'s Arsenal: Still Alive</strong> (JAR v0.1.73 / CurseForge display <em>0.2.5 Home Defence Update</em>) extends the modern 3-module split (requires <code>sa_core</code>, <code>sa_combat</code>, and <code>sa_decor</code>) with lootable prop fixes, 3 improvised guns, {len(turrets)} turrets, cellphone airdrops, and {total_serums} upgrade serums. <strong>Community Structures v1.0.1</strong> (requires <strong>Berezka API &gt;= 1.2.9.1</strong>) adds {len(structs)} forest structures whose NBT templates reference the Legacy <code>survivorsarsenal:*</code> block namespace rather than <code>sa_decor:*</code>.</p>\n'
        "</div>\n"
        f'{shot_figure("/assets/survivors-arsenal/frames/still-alive-serum-bench-960.webp", "In-game Serum Synthesizer workbench from Survivor\'s Arsenal: Still Alive while holding a Mining Boost Level 3 syringe", eager=True)}\n'
        '<section id="community-structures" aria-labelledby="cs-h2">\n'
        f'  <h2 id="cs-h2">Community Structures v1.0.1: All {len(structs)} Forest Spawns</h2>\n'
        f'  {toc_bar([("community-structures", f"All {len(structs)} Community Structures"), ("still-alive", "Still Alive Firearms & Turrets"), ("still-alive-serums", f"Serum Synthesizer ({total_serums} Tiers)"), ("still-alive-recipes", f"All {len(recipes)} Still Alive Recipes"), ("faq", "FAQ")])}\n'
        '  <p>Published by <strong>Berezka</strong> on <a href="https://www.curseforge.com/minecraft/mc-mods/survivors-arsenal-community-structures" target="_blank" rel="noopener noreferrer">CurseForge: Community Structures</a> (uploaded 7 Jun 2026), this addon requires <strong>Berezka API &gt;= 1.2.9.1</strong>. Every structure enforces <code>only_flat_terrain: true</code> inside <code>#berezka_api:is_forest</code> biomes (customizable via datapacks). Note: all 4 packaged <code>.nbt</code> templates reference Legacy <code>survivorsarsenal:*</code> block IDs (for example <code>survivorsarsenal:ammo_box</code> and <code>survivorsarsenal:cabinet</code>) rather than <code>sa_decor:*</code>, so pair it with Legacy 1.1.7 rather than assuming direct compatibility with the newer modular Decor split:</p>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Structure &amp; Builder</th><th>Biome Filter</th><th>Chunk Spacing / Sep</th><th>Y Offset</th><th>Scavenging Role</th></tr></thead><tbody>\n'
        f'    {struct_rows}\n'
        "  </tbody></table></div>\n"
        f'  <p><strong>Legacy built-in structures vs community addon:</strong> Legacy 1.1.7 already bundles {len(data["legacy_structures"])} built-in structures (<code>{escape(", ".join(data["legacy_structures"]))}</code>); Community Structures v1.0.1 adds 4 separate community-built forest structures on top of the Legacy <code>survivorsarsenal:</code> namespace.</p>\n'
        "</section>\n"
        '<section id="still-alive" aria-labelledby="sa-h2">\n'
        '  <h2 id="sa-h2">Survivor\'s Arsenal: Still Alive (v0.1.73) — Guns, Turrets &amp; Fixes</h2>\n'
        '  <p>Created independently by <strong>SrNoodlebowl</strong> on <a href="https://www.curseforge.com/minecraft/mc-mods/survivors-arsenal-still-alive" target="_blank" rel="noopener noreferrer">CurseForge: Still Alive</a> to keep Minecraft 1.20.1 alive after official development shifted to 1.21.1. It requires <strong>Lib 1.0.1+</strong>, <strong>Essentials 1.0.0+</strong>, and <strong>Loot Crates &amp; Decor 1.0.3+</strong>, and every feature can be disabled in config.</p>\n'
        '  <div class="card-grid">\n'
        '    <article class="info-card"><h3>Improvised Firearms &amp; Sawblade Launcher</h3><p>Adds <strong>Improvised Handgun</strong> (strong falloff past 20 blocks), <strong>Improvised Rifle</strong> (gradual long-range falloff), <strong>Improvised Shotgun</strong> (per-shell reload), and the single-shot <strong>Sawblade Launcher</strong> (pierces up to 3 mobs, -20% damage per hit).</p></article>\n'
        '    <article class="info-card"><h3>Lootable Props Fix &amp; Cellphone Airdrops</h3><p>Restores default looting on environmental trash, paper, and medical props, and lets survivors spend Cash on a <strong>Cellphone</strong> to call in supply aircraft airdrops on a cooldown timer.</p></article>\n'
        "  </div>\n"
        '  <h3>Automated Base Defense Turrets</h3>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Turret</th><th>Ammo Type</th><th>Upgrade / Targeting</th><th>Placement Notes</th></tr></thead><tbody>\n'
        f'    {turret_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="still-alive-serums" aria-labelledby="ser-h2">\n'
        f'  <h2 id="ser-h2">Serum Synthesizer: All {len(serums)} Permanent Upgrades ({total_serums} Tiers)</h2>\n'
        "  <p>Craft the <strong>Serum Synthesizer</strong> to brew permanent player stat boosts using salvage materials and XP. Tiers unlock sequentially (1 &rarr; 2 &rarr; 3 &rarr; 4) and are viewable inside JEI:</p>\n"
        f'  {shot_figure("/assets/survivors-arsenal/frames/still-alive-jei-serum-960.webp", "JEI Serum Synthesizer screen showing page 21 of 28 for Damage Guard Level 1 granting 3 percent chance to halve damage for 100 XP")}\n'
        '  <div class="table-wrap"><table><thead><tr><th>Serum Track</th><th>Tiers</th><th>Permanent Effect</th><th>Unlock Rule</th></tr></thead><tbody>\n'
        f'    {serum_rows}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="still-alive-recipes" aria-labelledby="sar-h2">\n'
        f'  <h2 id="sar-h2">All {len(recipes)} Still Alive Crafting &amp; Attachment Recipes</h2>\n'
        '  <div class="tool-panel" data-filter-table="sa-recipes-table" data-filter-noun="Still Alive recipes" data-param-a="cat">\n'
        '    <div class="tool-controls">\n'
        '      <div class="tool-field"><label for="sa-search">Search Gun, Turret, Ammo, or Attachment</label><input id="sa-search" type="search" data-filter-search placeholder="e.g. Turret, Rifle, Silencer, Serum, Bullet..."></div>\n'
        f'      <div class="tool-field"><label for="sa-cat">Recipe Category</label><select id="sa-cat" data-filter-a><option value="all">All Categories ({len(recipes)})</option><option value="crafting">Guns &amp; Turrets</option><option value="modifiers">Weapon Attachments</option><option value="miscellaneous">Ammo</option><option value="workbench">Serum Workbench</option></select></div>\n'
        '      <div class="tool-field"><button type="button" class="btn-secondary" data-filter-reset>Reset</button></div>\n'
        "    </div>\n"
        f'    <p class="tool-status" data-filter-status aria-live="polite">Showing {len(recipes)} of {len(recipes)} Still Alive recipes</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="sa-recipes-table"><thead><tr><th>Recipe Output</th><th>Category</th><th>Required Ingredients</th></tr></thead><tbody>\n'
        f'    {"".join(sa_rec_rows)}\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        f'{faq_section(data["faqs"]["structures"])}\n'
        '<section class="related-tasks" data-reg aria-label="Related guides"></section>\n'
    )
    title = "Survivor's Arsenal Community Structures & Still Alive Guide"
    desc = (
        f"Exact spawn parameters for all {len(structs)} Survivor's Arsenal Community Structures (Berezka API) "
        f"plus Still Alive v0.1.73 guns, {len(turrets)} turrets & {total_serums} upgrade serums."
    )
    return (
        shell(
            f"{BASE}community-structures-still-alive/",
            title,
            desc,
            main_html,
            "/assets/survivors-arsenal/frames/still-alive-serum-bench-960.webp",
            fmt="location",
            tools=True,
        ),
        [q["q"] for q in data["faqs"]["structures"]],
    )


def build_trust_and_404(data, email):
    about_main = (
        "<h1>About — Survivor's Arsenal Mod Guide</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span><span class="ver-pill">MC 1.20.1 Forge</span></p>\n'
        '<div class="answer-box">\n'
        "  <p>This section is an independent, unofficial fan wiki published by <strong>Megabonk.org</strong>. We are not affiliated with, endorsed by, or sponsored by Mojang AB, Microsoft, CurseForge, ogabasferr, titammods, Berezka, SrNoodlebowl, or Cheezy_boi.</p>\n"
        "</div>\n"
        "<h2>Data Extraction &amp; Verification Method</h2>\n"
        "<p>All dependency floors, recipe tables, weapon modifier ingredients, medical consumable parameters, loot pool item tags, structure spawn offsets, and Still Alive workbench recipes on this section are extracted directly from the publicly released Minecraft 1.20.1 Forge JAR files hosted on CurseForge, then cross-checked against public developer logs and showcase footage.</p>\n"
        "<ul>\n"
        "  <li><strong>Verified release snapshot (22 Dec 2026):</strong> Lib v1.0.1, Essentials v1.0.0, Loot Crates &amp; Decor v1.0.3, Community Structures v1.0.1, Still Alive v0.1.73, and Legacy v1.1.7_test_version.</li>\n"
        "  <li><strong>Scope boundaries:</strong> Numeric tables reflect the mod data files for the listed versions; custom modpack datapacks or KubeJS overrides can alter recipes and loot spawns on individual servers.</li>\n"
        "</ul>\n"
        "<h2>Guides Covered in This Section</h2>\n"
        "<ul>\n"
        f'  <li><a href="{BASE}">Survivor\'s Arsenal Guide &amp; Wiki Home</a></li>\n'
        f'  <li><a href="{BASE}download-install-versions/">Download, Forge Dependencies, Fabric &amp; Bedrock Status</a></li>\n'
        f'  <li><a href="{BASE}essentials-weapons-gear/">Essentials Weapons, Modifiers, Armor &amp; Medical Database</a></li>\n'
        f'  <li><a href="{BASE}loot-crates-decor/">Loot Crates, Decor &amp; Scrap Recycling Database</a></li>\n'
        f'  <li><a href="{BASE}community-structures-still-alive/">Community Structures &amp; Still Alive (1.20.1) Guide</a></li>\n'
        "</ul>\n"
        "<h2>Reporting Updates &amp; Corrections</h2>\n"
        f'<p>When Minecraft 1.21.1 builds or new Still Alive patches ship, send the updated JAR version and affected table via our <a href="{BASE}contact/">Contact page</a>.</p>\n'
    )
    about_html = shell(
        f"{BASE}about/",
        "About — Survivor's Arsenal Guide | Megabonk.org",
        "Editorial scope, JAR data verification method, and unofficial disclaimer for the Survivor's Arsenal Minecraft 1.20.1 guide section on Megabonk.org.",
        about_main,
        "/assets/survivors-arsenal/promo/hero-crates-960.webp",
        trust=True,
    )

    contact_main = (
        "<h1>Contact — Survivor's Arsenal Mod Guide</h1>\n"
        f'<p class="byline"><span>Megabonk.org &middot; Updated {escape(data["updated_display"])}</span></p>\n'
        '<div class="answer-box">\n'
        f'  <p>Reach the Megabonk.org editorial team at <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>\n'
        "</div>\n"
        "<h2>Helpful Details for Mod Corrections</h2>\n"
        "<ul>\n"
        "  <li><strong>Exact mod &amp; file version:</strong> Note whether your report applies to Lib, Essentials, Loot Crates &amp; Decor, Community Structures, Still Alive, Legacy, or an upcoming 1.21.1 build.</li>\n"
        "  <li><strong>Affected page &amp; row:</strong> Include the Megabonk.org URL and the exact weapon, recycling recipe, dependency range, or structure parameter that changed.</li>\n"
        "  <li><strong>Modpack context:</strong> Mention if you are running a custom modpack with KubeJS/CraftTweaker recipe overrides.</li>\n"
        "</ul>\n"
        "<h2>Support Boundaries</h2>\n"
        "<p>We do not host JAR mirrors or provide official mod tech support. For mod bug reports, crash logs, or feature requests, reach the respective mod authors through their official CurseForge pages or Discord servers. Never email passwords or private server credentials.</p>\n"
    )
    contact_html = shell(
        f"{BASE}contact/",
        "Contact — Survivor's Arsenal Guide | Megabonk.org",
        "Contact Megabonk.org editors to report outdated Survivor's Arsenal 1.20.1 or 1.21.1 mod versions, recipe changes, or dependency updates.",
        contact_main,
        "/assets/survivors-arsenal/promo/hero-crates-960.webp",
        trust=True,
    )

    e404_main = (
        "<h1>Page Not Found — Survivor's Arsenal</h1>\n"
        '<div class="answer-box">\n'
        "  <p>The Survivor's Arsenal guide page you requested does not exist or has moved. Choose one of the live section pages below:</p>\n"
        "</div>\n"
        '<h2 id="available-guides">Available Survivor\'s Arsenal Guides</h2>\n'
        "<ul>\n"
        f'  <li><a href="{BASE}">Survivor\'s Arsenal Guide &amp; Wiki Home</a></li>\n'
        f'  <li><a href="{BASE}download-install-versions/">Download, Dependencies, Fabric &amp; Bedrock (1.20.1)</a></li>\n'
        f'  <li><a href="{BASE}essentials-weapons-gear/">Essentials Weapons, Modifiers, Armor &amp; Medical</a></li>\n'
        f'  <li><a href="{BASE}loot-crates-decor/">Loot Crates, Decor &amp; Scrap Recycling Database</a></li>\n'
        f'  <li><a href="{BASE}community-structures-still-alive/">Community Structures &amp; Still Alive Guide</a></li>\n'
        "</ul>\n"
    )
    e404_html = shell(
        f"{BASE}404.html",
        "Page Not Found — Survivor's Arsenal Guide",
        "Requested Survivor's Arsenal guide page was not found. Browse our verified Minecraft 1.20.1 Forge mod databases.",
        e404_main,
        "/assets/survivors-arsenal/promo/hero-crates-960.webp",
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="survivors-arsenal">Survivor\'s Arsenal guides and local tools</h2>'
        "<p>Updated 22 Dec 2026. The Survivor's Arsenal 1.20.1 Mod Stack &amp; Dependency Checker and database search/filter tables "
        "run locally in your browser in memory only. They do not store personal data, write cookies or browser storage, transmit input, "
        "or access Minecraft files or saves. Ordinary Survivor's Arsenal guide pages inherit Megabonk.org's existing AdSense "
        "(<code>ca-pub-8830315294299920</code>) and site-wide Umami services described above; section About, Contact, and 404 pages carry no advertising. "
        "External links to CurseForge open third-party sites governed by their own policies.</p>"
    )
    pat = re.compile(r'<h2 id="survivors-arsenal">.*?</h2><p>.*?</p>', re.S)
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
    tools_v = asset_hash("assets/survivors-arsenal/tools.js")
    tools_src = f"/assets/survivors-arsenal/tools.js?v={tools_v}"
    tools_pages = [
        "survivors-arsenal/index.html",
        "survivors-arsenal/download-install-versions/index.html",
        "survivors-arsenal/essentials-weapons-gear/index.html",
        "survivors-arsenal/loot-crates-decor/index.html",
        "survivors-arsenal/community-structures-still-alive/index.html",
    ]
    entry = {
        "id": "survivors-arsenal-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-22 Survivor's Arsenal /yanjiu local Mod Stack Checker and database filters; in-memory only, no network or storage.",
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
    changed_entry = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "survivors-arsenal-tools":
            if sv != entry:
                svcs[i] = entry
                changed_entry = True
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
        changed_entry = True
    cur_ref = str(cfg.get("change_reference", ""))
    if not cur_ref or cur_ref[:10] < "2026-12-22":
        cfg["change_reference"] = "2026-12-22 survivors-arsenal GAME_HUB (ROADMAP Survivor's Arsenal)"
    new_bytes = (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates

    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / "survivors-arsenal").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_survivors_arsenal.py (2026-12-22)."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'survivors-arsenal').rglob('*.html')) "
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
        f"{SITE}{BASE}download-install-versions/",
        f"{SITE}{BASE}essentials-weapons-gear/",
        f"{SITE}{BASE}loot-crates-decor/",
        f"{SITE}{BASE}community-structures-still-alive/",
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
    ess_html, ess_qs = build_essentials(data)
    dec_html, dec_qs = build_decor(data)
    str_html, str_qs = build_structures_still_alive(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("survivors-arsenal/index.html", home_html, home_qs),
        ("survivors-arsenal/download-install-versions/index.html", inst_html, inst_qs),
        ("survivors-arsenal/essentials-weapons-gear/index.html", ess_html, ess_qs),
        ("survivors-arsenal/loot-crates-decor/index.html", dec_html, dec_qs),
        ("survivors-arsenal/community-structures-still-alive/index.html", str_html, str_qs),
        ("survivors-arsenal/about/index.html", about_html, []),
        ("survivors-arsenal/contact/index.html", contact_html, []),
        ("survivors-arsenal/404.html", e404_html, []),
    ]
    # Pre-sync data/game-seo.json questions so site_analytics.write_html sees updated FAQ titles
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))
    for rel, _, qs in outputs:
        if rel in seo.get("pages", {}):
            seo["pages"][rel]["questions"] = list(qs)
    seo_file.write_bytes((json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8"))

    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "survivors-arsenal"],
        check=True,
    )

    import register_page as rp

    m = rp.load(ROOT, "survivors-arsenal")
    f404 = ROOT / "survivors-arsenal/404.html"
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
        f"Built {len(outputs)} Survivor's Arsenal pages "
        f"(weapons={len(data['weapons'])}, modifiers={len(data['modifiers'])}, "
        f"medical={len(data['medical'])}, recycling={len(data['recycling'])}, "
        f"structures={len(data['structures'])}, still_alive={len(data['still_alive_recipes'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Survivor's Arsenal GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of-updated", action="store_true", help="Compatibility flag for CI zero-drift builds")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
