"""Build the Pokémon UNITE game hub, 4 data tool pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Roster, builds, held/battle items, emblems, patch 1.25.1.2 & EOS timeline: data/pokemon-unite-data.json
- Page manifest: data/pokemon-unite-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
Zero third-party dependencies (Python stdlib + local repo scripts only).
"""
from html import escape
from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/pokemon-unite/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'

TIER_ORDER_COMP = ["S", "A+", "A", "B+", "B", "C", "D", "F", "TBD"]
TIER_ORDER_SOLO = ["S", "A", "B", "C", "D", "TBD"]
HELD_TIER_ORDER = ["S", "A", "B", "C", "D", "F", "Signature"]
BATTLE_TIER_ORDER = ["S", "A", "B", "C", "D"]
ROLES = ["Attacker", "All-Rounder", "Defender", "Speedster", "Supporter"]


def slugify(name):
    s = name.lower().strip().replace("'", "").replace(".", "").replace("\u2019", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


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


def safe_json_ld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def load_data():
    return json.loads((ROOT / "data/pokemon-unite-data.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def tier_cls(tier):
    return "tier-" + tier.replace("+", "p")


def role_badge(role):
    return f'<span class="badge role-{escape(role, quote=True)}">{escape(role)}</span>'


def tier_badge(tier):
    return f'<span class="badge badge-tier {tier_cls(tier)}">{escape(tier)}</span>'


def patch_badge(pc):
    if not pc:
        return ""
    t = pc["type"]
    lbl = {"buff": "1.25.1.2 Buff", "nerf": "1.25.1.2 Nerf", "fix": "1.25.1.2 Fix"}.get(t, "1.25.1.2")
    return f'<span class="badge badge-{t}">{lbl}</span>'


def fig(src, alt, eager=False, src_1280=""):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    srcset_attr = ""
    if src_1280:
        image_dims(src_1280)
        srcset_attr = f' srcset="{escape(src, quote=True)} 800w, {escape(src_1280, quote=True)} 1280w" sizes="(max-width: 820px) 100vw, 800px"'
    return f'<figure class="shot"><img src="{escape(src, quote=True)}"{srcset_attr} width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def held_icon_path(name, held_by_name):
    if name in held_by_name:
        return held_by_name[name]["icon"]
    sl = slugify(name)
    rel = f"/assets/pokemon-unite/icons/held/{sl}.webp"
    if (ROOT / rel.lstrip("/")).exists():
        return rel
    return "/assets/pokemon-unite/icons/held/muscle-band.webp"


def battle_icon_path(name, battle_by_name):
    if name in battle_by_name:
        return battle_by_name[name]["icon"]
    sl = slugify(name)
    rel = f"/assets/pokemon-unite/icons/battle/{sl}.webp"
    if (ROOT / rel.lstrip("/")).exists():
        return rel
    return "/assets/pokemon-unite/icons/battle/eject-button.webp"


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash("assets/pokemon-unite/theme.css")
    hub_v = asset_hash("assets/pokemon-unite/hub.css") if home else ""
    tools_v = asset_hash("assets/pokemon-unite/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "pokemon-unite-theme guide-layout " + ("pokemon-unite-hub" if home else "pokemon-unite-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/pokemon-unite/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/pokemon-unite/tools.js?v={tools_v}"></script>' if tools else ""

    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="{SITE}{route}">'
        f'{robots}'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{SITE}{route}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/assets/pokemon-unite/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/pokemon-unite/favicon.svg">'
        f'<link rel="icon" type="image/png" sizes="64x64" href="/assets/pokemon-unite/favicon-64.png">'
        f'<link rel="apple-touch-icon" href="/assets/pokemon-unite/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/pokemon-unite/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/pokemon-unite/logo.svg" width="38" height="38" alt="">'
        f'<span><span class="brand-title">Pokémon UNITE</span><small>Patch 1.25.1.2 Tier List &amp; Builds</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Pokémon UNITE guides"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Pokémon UNITE guides"></nav></details>'
        f'</div></header>'
        f'<main id="main">{main_html}</main>'
        f'<footer class="site-footer" data-reg></footer>'
        f'</body></html>'
    )
    return clean_html(html)


def build_home(data):
    meta = data["meta"]
    pokemon = data["pokemon"]
    held_items = data["held_items"]
    battle_items = data["battle_items"]
    patch_changes = data["patch_changes"]
    eos = data["eos_timeline"]

    solo_s = [p for p in pokemon if p["solo_tier"] == "S"]
    comp_s = [p for p in pokemon if p["comp_tier"] == "S"]
    tbd_list = [p for p in pokemon if p["solo_tier"] == "TBD" or p["comp_tier"] == "TBD"]
    buffs_n = sum(1 for x in patch_changes if x["type"] == "buff")
    nerfs_n = sum(1 for x in patch_changes if x["type"] == "nerf")
    fixes_n = sum(1 for x in patch_changes if x["type"] == "fix")

    hero_src = "/assets/pokemon-unite/promo/hero-arena-800.webp"
    hero_src_1280 = "/assets/pokemon-unite/promo/hero-arena-1280.webp"
    hw, hh = image_dims(hero_src)
    image_dims(hero_src_1280)

    # 6 real-icon hub entries inside data-hub-entries (above-the-fold asymmetric dock)
    entries = [
        (
            "hub-entry hub-entry-lead",
            "/pokemon-unite/tier-list/",
            "/assets/pokemon-unite/icons/pokemon/blastoise.webp",
            f"Tier List ({meta['pokemon_count']} Pokémon)",
            f"Switch Solo Queue ({len(solo_s)} S-tier) and 5-Stack Competitive ({len(comp_s)} S-tier) rankings with role filters and Patch {meta['patch']} tags.",
        ),
        (
            "hub-entry hub-entry-lead",
            "/pokemon-unite/builds/",
            "/assets/pokemon-unite/icons/pokemon/moltres.webp",
            f"All {meta['pokemon_count']} Pokémon Builds",
            "Search every playable license for core Held Items, Battle Items, lane roles, and verified moveset paths (including fixed-kit and items-only licenses).",
        ),
        (
            "hub-entry",
            "/pokemon-unite/held-items-tier-list/",
            "/assets/pokemon-unite/icons/held/muscle-band.webp",
            f"Held & Battle Items ({meta['held_item_count']}+{meta['battle_item_count']})",
            "Level 40 stat scaling, S-to-F item tiers, and which items deserve Item Enhancers past Lv.30.",
        ),
        (
            "hub-entry",
            "/pokemon-unite/emblems/",
            "/assets/pokemon-unite/icons/pokemon/umbreon.webp",
            "Boost Emblems & Matcher",
            f"6 universal color pages, all {meta['emblem_color_count']} color bonus thresholds, and instant {meta['pokemon_count']}-roster emblem matching.",
        ),
        (
            "hub-entry",
            "/pokemon-unite/tier-list/?patch=changed#roster-table-section",
            "/assets/pokemon-unite/icons/pokemon/vaporeon.webp",
            f"Patch {meta['patch']} Balance",
            f"Echoes of Aeos ({meta['patch_date']}): filter all {buffs_n} buffs, {nerfs_n} nerfs, and {fixes_n} fixes directly.",
        ),
        (
            "hub-entry",
            "/pokemon-unite/held-items-tier-list/#lv40-priority",
            "/assets/pokemon-unite/icons/battle/eject-button.webp",
            "Lv.40 Upgrade Priority",
            "Skip low-ROI Lv.30-40 traps like Focus Band and max Muscle Band, Slick Spoon, Scope Lens, and Exp. Share first.",
        ),
    ]
    entries_html = "".join(
        f'<a class="{cls}" href="{href}">'
        f'<img class="hub-entry-icon" src="{ico}" width="48" height="48" alt="" loading="eager">'
        f'<span class="hub-entry-body"><span class="hub-entry-title">{escape(ttl)}</span>'
        f'<span class="hub-entry-desc">{escape(dsc)}</span></span></a>'
        for cls, href, ico, ttl, dsc in entries
    )

    solo_chips = "".join(
        f'<a class="unit-chip" href="/pokemon-unite/builds/?pokemon={p["slug"]}#build-{p["slug"]}">'
        f'<img src="{p["icon"]}" width="32" height="32" alt="" loading="lazy">'
        f'<span class="chip-role dot-{escape(p["role"], quote=True)}"></span>'
        f'<span>{escape(p["name"])}</span></a>'
        for p in solo_s
    )
    comp_chips = "".join(
        f'<a class="unit-chip" href="/pokemon-unite/builds/?pokemon={p["slug"]}#build-{p["slug"]}">'
        f'<img src="{p["icon"]}" width="32" height="32" alt="" loading="lazy">'
        f'<span class="chip-role dot-{escape(p["role"], quote=True)}"></span>'
        f'<span>{escape(p["name"])}</span></a>'
        for p in comp_s
    )

    # Embedded lightweight JSON for live 103-roster lookup
    roster_payload = []
    for p in pokemon:
        b0 = p["builds"][0] if p["builds"] else {}
        roster_payload.append({
            "name": p["name"],
            "slug": p["slug"],
            "icon": p["icon"],
            "role": p["role"],
            "damage": p["damage_type"],
            "solo": p["solo_tier"],
            "comp": p["comp_tier"],
            "moves": b0.get("moves_label") or (" + ".join(b0.get("moves", [])) or "Flexible moveset"),
            "items": ", ".join(b0.get("held_items", [])) or "Standard held items",
        })

    role_pills = "".join(
        f'<button type="button" class="role-pill-btn{" is-active" if r == "All" else ""}" '
        f'data-lookup-role="{escape(r, quote=True)}" aria-pressed="{"true" if r == "All" else "false"}">{escape(r)}</button>'
        for r in ["All"] + ROLES
    )

    patch_rows = "".join(
        f'<tr><td><span class="entity-cell"><img src="{pc["icon"]}" width="34" height="34" alt="" loading="lazy">'
        f'<a href="/pokemon-unite/builds/?pokemon={pc["slug"]}#build-{pc["slug"]}">{escape(pc["pokemon"])}</a></span></td>'
        f'<td>{patch_badge(pc)}</td>'
        f'<td>{escape(pc["summary"])}</td></tr>'
        for pc in patch_changes
    )

    timeline_cards = "".join(
        f'<article class="timeline-card"><div class="timeline-date">{escape(ev["date"])}</div>'
        f'<h3>{escape(ev["event"])}</h3><p>{escape(ev["detail"])}</p></article>'
        for ev in eos
    )

    faqs = [
        (
            "Who are the best S-tier Pokémon in Pokémon UNITE Patch 1.25.1.2?",
            f"In community Solo Queue rankings for Patch {meta['patch']}, the {len(solo_s)} S-tier picks are "
            f"{', '.join(p['name'] for p in solo_s)}. In coordinated 5-stack competitive play, the {len(comp_s)} S-tier picks are "
            f"{', '.join(p['name'] for p in comp_s)}.",
        ),
        (
            "When does Pokémon UNITE end service?",
            "The Pokémon Company announced that Pokémon UNITE will end service on Tuesday, March 23, 2027, at 00:00 UTC across both Nintendo Switch and mobile devices. Aeos Gem sales and new UNITE Club memberships ended on October 27, 2026.",
        ),
        (
            "How do I unlock remaining Pokémon licenses before shutdown?",
            "The Grand Shop Sale started on October 27, 2026 (05:00 UTC), and the November 12, 2026 Echoes of Aeos update added the Unite Coin Exchange plus event missions and login bonuses so players can redeem selected past Unite Licenses, Holowear, and items without purchasing Aeos Gems.",
        ),
        (
            "How does the Pokémon UNITE offline Library feature work?",
            "The Library feature added on November 12, 2026 lets you view selected records and collections after servers close, provided you complete the first-time in-game Library data download before March 23, 2027 at 00:00 UTC. Official guidance notes that Library data generally cannot transfer between devices and deleted data cannot be recovered after shutdown.",
        ),
        (
            "Which Held Items should I upgrade from Level 30 to Level 40 first?",
            "Prioritize Muscle Band, Slick Spoon, Scope Lens, and Exp. Share first, followed by Attack Weight, Resonant Guard, Vanguard Bell, Choice Specs, and Energy Amplifier. Stop Focus Band, Score Shield, Rescue Hood, and Tenacity Belt at Level 20 (and Buddy Barrier at Level 20-30) to save Item Enhancers.",
        ),
        (
            f"Why are {len(tbd_list)} Pokémon listed as TBD in the tier grid?",
            f"As of December 22, 2026, {len(tbd_list)} roster additions ({', '.join(p['name'] for p in tbd_list)}) carry recommended Held Item and moveset builds in the Unite-DB dataset while remaining unranked (TBD) in its formal tier brackets. Use our Builds page for their full item loadouts.",
        ),
    ]

    main_html = (
        f'<section class="arena-stage">'
        f'<div class="arena-grid">'
        f'<div class="arena-copy">'
        f'<div class="arena-kicker">'
        f'<span class="arena-tag">Patch {meta["patch"]} · {escape(meta["patch_name"])}</span>'
        f'<span class="arena-tag arena-tag-eos">EOS Mar 23, 2027 (00:00 UTC)</span>'
        f'<span class="arena-tag">Unofficial Fan Guide</span>'
        f'</div>'
        f'<h1>Pokémon UNITE Guide &amp; Wiki: Tier List, Builds &amp; Final Meta</h1>'
        f'<p class="arena-lead">Complete interactive meta hub for all {meta["pokemon_count"]} playable Pokémon, '
        f'{meta["held_item_count"]} Held Items (Level 40), {meta["battle_item_count"]} Battle Items, and '
        f'{meta["emblem_color_count"]}-color Boost Emblem pages for the final Echoes of Aeos patch.</p>'
        f'<div class="arena-status">'
        f'<span>Switch · iOS · Android</span>'
        f'<span>Free-to-Start</span>'
        f'<span>Updated Dec 22, 2026</span>'
        f'</div>'
        f'<div class="btn-row">'
        f'<a class="btn btn-primary" href="/pokemon-unite/tier-list/">Open Full Tier List</a>'
        f'<a class="btn btn-secondary" href="#roster-lookup">Quick Roster Lookup</a>'
        f'</div>'
        f'</div>'
        f'<div class="arena-visual">'
        f'<img src="{hero_src}" srcset="{hero_src} 800w, {hero_src_1280} 1280w" sizes="(max-width: 900px) 100vw, 520px" width="{hw}" height="{hh}" loading="eager" alt="Cinderace, Pikachu, Greninja, Mr. Mime, and Gengar battling for Aeos goals in Pokémon UNITE">'
        f'<div class="arena-visual-bar"><span><strong>{meta["pokemon_count"]}</strong> Licenses · <strong>{meta["held_item_count"]}</strong> Held Items</span><span>Aeos Crown 2027 Meta</span></div>'
        f'</div>'
        f'</div>'
        f'<div class="hub-dock" data-hub-entries>'
        f'<div class="hub-entries-grid">{entries_html}</div>'
        f'</div>'
        f'</section>'
        f'<section class="lookup-band" id="roster-lookup" data-unite-hub-lookup>'
        f'<div class="lookup-box">'
        f'<div class="lookup-head">'
        f'<h2>Quick Roster Lookup ({meta["pokemon_count"]} Pokémon)</h2>'
        f'<div class="role-pills" role="group" aria-label="Filter roster by role">{role_pills}</div>'
        f'</div>'
        f'<div class="filter-bar">'
        f'<label>Search Pokémon, move, or held item<input type="search" data-lookup-q placeholder="e.g. Blastoise, Moltres, Jolteon, Slick Spoon..."></label>'
        f'</div>'
        f'<p class="filter-status" data-lookup-count aria-live="polite"></p>'
        f'<div class="lookup-results" data-lookup-results></div>'
        f'<script type="application/json" id="unite-roster-json">{safe_json_ld(roster_payload)}</script>'
        f'</div>'
        f'</section>'
        f'<div class="container">'
        f'<section id="s-tier-snapshot">'
        f'<h2>Patch {meta["patch"]} S-Tier Snapshot (Solo Queue vs 5-Stack)</h2>'
        f'<p>Community rankings split Solo Queue carry power from coordinated 5-stack tournament drafts. Click any S-tier Pokémon below to jump straight to its full moveset and Held Items.</p>'
        f'<div class="meta-split">'
        f'<div class="meta-box"><h3>Solo Queue S-Tier <span class="badge badge-tier tier-S">{len(solo_s)} Picks</span></h3>'
        f'<div class="tier-chips">{solo_chips}</div></div>'
        f'<div class="meta-box"><h3>Competitive 5-Stack S-Tier <span class="badge badge-tier tier-S">{len(comp_s)} Picks</span></h3>'
        f'<div class="tier-chips">{comp_chips}</div></div>'
        f'</div>'
        f'</section>'
        f'<section id="echoes-patch">'
        f'<h2>Echoes of Aeos (Patch {meta["patch"]} Balance Snapshot)</h2>'
        f'<p>Released November 12, 2026 (04:00 UTC) as the final balance update alongside Unite Coin Exchange and the offline Library feature (followed by minor client text and bug patches such as iOS 1.26.1.1). Full official notes are published on {ext("https://community.pokemon.com/en-us/discussion/26869/echoes-of-aeos-patch-notes", "Pokémon Forums")}.</p>'
        f'<div class="table-wrap"><table><thead><tr><th>Pokémon</th><th>Change</th><th>Verified Patch {meta["patch"]} Adjustment</th></tr></thead>'
        f'<tbody>{patch_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="eos-checklist">'
        f'<h2>End of Service Timeline &amp; Offline Library Checklist</h2>'
        f'<p>Pokémon UNITE closes globally on <strong>March 23, 2027 at 00:00 UTC</strong> (see the {ext("https://unite.pokemon.com/en-us/news/unite-end-of-service/", "official End of Service notice")}). Before shutdown: check your region and platform refund rules for unused paid Aeos Gems (for example, Japan announced separate post-shutdown refund procedures for eligible unused paid Gems) before spending remaining Gems, redeem selected past items via the Unite Coin Exchange, and complete your first-time Library download on your target device—Library data generally cannot transfer between devices and cannot be recovered if deleted after shutdown.</p>'
        f'<div class="timeline-grid">{timeline_cards}</div>'
        f'</section>'
        f'<section id="all-guides">'
        f'<h2>All Pokémon UNITE Tools &amp; Guides</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3><a href="/pokemon-unite/tier-list/">Tier List (SoloQ &amp; 5-Stack)</a></h3><p>Compare Solo Queue and Competitive brackets across all {meta["pokemon_count"]} Pokémon, filter by all 5 roles, highlight Patch {meta["patch"]} buffs/nerfs, and inspect {len(tbd_list)} unranked late-2026 releases.</p></div>'
        f'<div class="info-card"><h3><a href="/pokemon-unite/builds/">Best Builds Database</a></h3><p>Verified movesets, 3 core Held Items, optional swaps, Battle Items, and lane notes for every playable license—from Blastoise and Moltres to Jolteon, Flareon, and Yveltal.</p></div>'
        f'<div class="info-card"><h3><a href="/pokemon-unite/held-items-tier-list/">Held Items &amp; Battle Items (Lv.40)</a></h3><p>Full {meta["held_item_count"]}-item Held Item tier list (34 universal + 7 signature stones), all {meta["battle_item_count"]} Battle Items with cooldowns, and Level 30-to-40 Item Enhancer priority tiers.</p></div>'
        f'<div class="info-card"><h3><a href="/pokemon-unite/emblems/">Boost Emblems &amp; 103-Roster Matcher</a></h3><p>Copy the 6 core color setups (6 Brown/6 White, 7 Black/6 Green, 6 White/6 Green, 7 Red/4 White) and look up the best emblem page for any Pokémon.</p></div>'
        f'</div>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'</div>'
    )

    title = f"Pokémon UNITE Guide & Wiki: Patch {meta['patch']} Tier List & Builds"
    desc = (
        f"Pokémon UNITE Patch {meta['patch']} (Echoes of Aeos) tier list, all {meta['pokemon_count']} Pokémon builds, "
        f"Level 40 held items, boost emblems, and March 2027 End of Service Library checklist."
    )
    return shell(BASE, title, desc, main_html, hero_src, fmt="hub", home=True, tools=True), [q for q, _ in faqs]


def build_tier_list(data):
    meta = data["meta"]
    pokemon = data["pokemon"]
    solo_s = [p for p in pokemon if p["solo_tier"] == "S"]
    comp_s = [p for p in pokemon if p["comp_tier"] == "S"]
    tbd_list = [p for p in pokemon if p["solo_tier"] == "TBD" or p["comp_tier"] == "TBD"]

    def render_grid(grid_id, field, order, hidden=False):
        rows_html = []
        for t in order:
            group = sorted([p for p in pokemon if p[field] == t], key=lambda x: x["name"])
            if not group:
                continue
            chips = "".join(
                f'<a class="unit-chip" href="#unit-{p["slug"]}" data-slug="{p["slug"]}" data-role="{escape(p["role"], quote=True)}" '
                f'data-dmg="{escape(p["damage_type"], quote=True)}" '
                f'data-solo="{escape(p["solo_tier"], quote=True)}" '
                f'data-comp="{escape(p["comp_tier"], quote=True)}" '
                f'data-patch="{escape(p["patch_note"]["type"] if p["patch_note"] else "", quote=True)}">'
                f'<img src="{p["icon"]}" width="32" height="32" alt="" loading="lazy">'
                f'<span class="chip-role dot-{escape(p["role"], quote=True)}"></span>'
                f'<span>{escape(p["name"])}</span></a>'
                for p in group
            )
            rows_html.append(
                f'<div class="tier-row"><div class="tier-label {tier_cls(t)}">{escape(t)}<small>{len(group)}</small></div>'
                f'<div class="tier-chips">{chips}</div></div>'
            )
        hid = " hidden" if hidden else ""
        return f'<div id="{grid_id}" class="tier-grid"{hid}>{"".join(rows_html)}</div>'

    solo_grid = render_grid("tier-grid-solo", "solo_tier", TIER_ORDER_SOLO, hidden=False)
    comp_grid = render_grid("tier-grid-comp", "comp_tier", TIER_ORDER_COMP, hidden=True)

    # Best picks by goal / role table
    goal_rows = [
        ("Solo Queue All-Around Carry", "Moltres, Zapdos, Greninja, Typhlosion", "High objective secure and independent skirmish damage without relying on 5-stack voice comms.", "Squishier into coordinated dive if you misposition before Rayquaza/final stretch."),
        ("Solo Queue Frontline & Engage", "Blastoise, Vaporeon, Meganium, Umbreon", "Blastoise and Vaporeon combine heavy crowd control with buffed durability and strong fight disruption.", "Needs teammates to follow up on engages during late objectives."),
        ("Best Ranked Support & Enabler", "Blissey, Psyduck, Eldegoss, Hoopa", "Blissey carries SoloQ through raw healing and Safeguard cleanse; Psyduck and Hoopa dominate coordinated 5-stack teamfights.", "Exp. Share supports depend on lane partners farming and rotating on time."),
        ("Fast Jungle Snowball & Picks", "Absol, Dodrio, Leafeon, Darkrai, Feraligatr", "High burst mobility to punish overextended lanes and control mid-game neutral spawns.", "Falling behind in levels sharply reduces one-shot reliability."),
        ("Beginner-Friendly High Win Impact", "Blastoise, Blissey, Zapdos, Umbreon", "Forgiving skill floors, reliable value even from behind, and top-tier placement in Patch 1.25.1.2.", "Less solo outplay montage potential than Expert speedsters."),
    ]
    goal_html = "".join(
        f"<tr><td><strong>{escape(g)}</strong></td><td>{escape(pk)}</td><td>{escape(why)}</td><td>{escape(tr)}</td></tr>"
        for g, pk, why, tr in goal_rows
    )

    # New / TBD 10 Pokemon cards
    tbd_cards = "".join(
        f'<article class="info-card"><h3><span class="entity-cell"><img src="{p["icon"]}" width="34" height="34" alt="" loading="lazy">{escape(p["name"])}</span></h3>'
        f'<p>{role_badge(p["role"])} <span class="badge badge-tier tier-TBD">TBD / Unranked</span> {patch_badge(p["patch_note"])}</p>'
        f'<p><strong>Core Moves:</strong> {escape(p["builds"][0]["moves_label"] if p["builds"] else "Flexible")}<br>'
        f'<strong>Core Items:</strong> {escape(", ".join(p["builds"][0]["held_items"]) if p["builds"] else "Standard")}</p>'
        f'<p><a href="/pokemon-unite/builds/?pokemon={p["slug"]}#build-{p["slug"]}">View full {escape(p["name"])} build</a></p></article>'
        for p in sorted(tbd_list, key=lambda x: x["name"])
    )

    # Sort full roster table by SoloQ tier then Comp tier then Name
    s_rank = {t: i for i, t in enumerate(TIER_ORDER_SOLO)}
    c_rank = {t: i for i, t in enumerate(TIER_ORDER_COMP)}
    sorted_pk = sorted(pokemon, key=lambda p: (s_rank.get(p["solo_tier"], 99), c_rank.get(p["comp_tier"], 99), p["name"]))

    table_rows = []
    for p in sorted_pk:
        b0 = p["builds"][0] if p["builds"] else {}
        moves_txt = b0.get("moves_label") or (" + ".join(b0.get("moves", [])) or "Flexible")
        items_txt = ", ".join(b0.get("held_items", [])) or "Standard"
        pc_txt = patch_badge(p["patch_note"]) or "—"
        table_rows.append(
            f'<tr id="unit-{p["slug"]}" data-slug="{p["slug"]}" data-role="{escape(p["role"], quote=True)}" '
            f'data-dmg="{escape(p["damage_type"], quote=True)}" data-solo="{escape(p["solo_tier"], quote=True)}" '
            f'data-comp="{escape(p["comp_tier"], quote=True)}" '
            f'data-patch="{escape(p["patch_note"]["type"] if p["patch_note"] else "", quote=True)}">'
            f'<td><span class="entity-cell"><img src="{p["icon"]}" width="34" height="34" alt="" loading="lazy">{escape(p["name"])}</span></td>'
            f'<td>{tier_badge(p["solo_tier"])}</td>'
            f'<td>{tier_badge(p["comp_tier"])}</td>'
            f'<td>{role_badge(p["role"])}</td>'
            f'<td>{escape(p["damage_type"])}</td>'
            f'<td>{escape(moves_txt)}<br><small style="color:var(--muted)">{escape(items_txt)}</small></td>'
            f'<td>{pc_txt}</td>'
            f'<td><a href="/pokemon-unite/builds/?pokemon={p["slug"]}#build-{p["slug"]}">Build</a></td>'
            f'</tr>'
        )
    table_rows.append('<tr class="empty-row" hidden><td colspan="8">No Pokémon match your active filters. Click Reset filters to show all entries.</td></tr>')

    faqs = [
        (
            "What is the difference between Solo Queue and 5-Stack tiers?",
            "Solo Queue rankings prioritize self-sufficient damage, objective secure, and reliable teamfight carry impact without voice comms (such as Blastoise, Moltres, Zapdos, Greninja, and Blissey). 5-Stack Competitive rankings reward coordinated drafts, macro portals, and combo synergy like Psyduck, Vaporeon, and Hoopa.",
        ),
        (
            "Which Pokémon got buffed or nerfed in Patch 1.25.1.2 (Echoes of Aeos)?",
            "Five Pokémon received buffs in Patch 1.25.1.2: Dragonite, Chandelure, Vaporeon, Moltres, and Goodra. Five received nerfs: Toxtricity, Slowbro, Mega Mewtwo X, Darkrai, and Urshifu (Rapid Strike Style). Morpeko and Blaziken also received combat bug fixes.",
        ),
        (
            "Why are Jolteon, Flareon, Toxtricity, Solgaleo, and Yveltal in TBD?",
            f"As of December 22, 2026, all {len(tbd_list)} unranked roster additions remain marked TBD in the Unite-DB tier dataset while still carrying full Held Item and moveset loadouts. Rather than inventing unverified letter grades, we keep them in a dedicated TBD bracket with direct links to their builds.",
        ),
        (
            "Which Defender and Supporter are safest to climb ranked with right now?",
            "Blastoise and Vaporeon lead Defenders across both Solo Queue and 5-Stack brackets (with Vaporeon buffed +8% shield in Patch 1.25.1.2), while Blissey and Psyduck are the highest-value Supporters.",
        ),
    ]

    role_opts = "".join(f'<option value="{r}">{r}</option>' for r in ROLES)

    main_html = (
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon UNITE Tier List: Patch {meta["patch"]} SoloQ &amp; Competitive Rankings</h1>'
        f'<p class="byline"><span>Megabonk.org · Updated Dec 22, 2026</span>'
        f'<span class="pill-meta">Patch {meta["patch"]} · Community-Reported Rankings · All {meta["pokemon_count"]} Pokémon</span></p>'
        f'<div class="answer">'
        f'<p><strong>Quick Answer:</strong> For ranked Solo Queue in Patch {meta["patch"]} (Echoes of Aeos), the top {len(solo_s)} S-tier picks are '
        f'<strong>{escape(", ".join(p["name"] for p in solo_s))}</strong>. In coordinated 5-stack competitive play, '
        f'<strong>{escape(", ".join(p["name"] for p in comp_s))}</strong> hold S-tier. Rankings synthesize the Unite-DB community tier dataset as of Dec 22, 2026 alongside official Patch {meta["patch"]} balance changes.</p>'
        f'</div>'
        f'<div class="tool-panel" data-unite-tier-tool>'
        f'<div class="mode-tabs" role="group" aria-label="Select ranking mode">'
        f'<button type="button" class="mode-tab is-active" data-tier-mode="solo" aria-pressed="true">Solo Queue ({len(solo_s)} S-Tier)</button>'
        f'<button type="button" class="mode-tab" data-tier-mode="comp" aria-pressed="false">Competitive 5-Stack ({len(comp_s)} S-Tier)</button>'
        f'</div>'
        f'<div class="filter-bar">'
        f'<label>Search Pokémon<input type="search" data-filter-q placeholder="e.g. Blastoise, Moltres, Umbreon..."></label>'
        f'<label>Role<select data-filter-role><option value="All">All 5 Roles</option>{role_opts}</select></label>'
        f'<label>Damage Type<select data-filter-dmg><option value="All">All Damage</option><option value="Physical">Physical</option><option value="Special">Special</option></select></label>'
        f'<label>Patch Filter<select data-filter-patch><option value="All">Full Roster ({meta["pokemon_count"]})</option><option value="changed">Patch {meta["patch"]} Changed Only</option><option value="tbd">New / TBD Releases ({len(tbd_list)})</option></select></label>'
        f'</div>'
        f'<div class="filter-status"><span data-filter-count aria-live="polite">Showing {meta["pokemon_count"]} of {meta["pokemon_count"]} Pokémon.</span>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset filters</button></div>'
        f'</div>'
        f'{solo_grid}'
        f'{comp_grid}'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#best-by-goal">Best Picks by Goal</a>'
        f'<a href="#new-releases">New &amp; TBD Releases ({len(tbd_list)})</a>'
        f'<a href="#roster-table-section">Full {meta["pokemon_count"]}-Pokémon Table</a>'
        f'<a href="#patch-impact">Patch {meta["patch"]} Impact</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="best-by-goal">'
        f'<h2>Best Pokémon by Ranked Goal</h2>'
        f'<div class="table-wrap"><table><thead><tr><th>Goal</th><th>Top Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>'
        f'<tbody>{goal_html}</tbody></table></div>'
        f'{fig("/assets/pokemon-unite/frames/battle-arena-800.webp", "In-game Pokémon UNITE battle practice arena showing Solar Beam+, Light Screen+, Potion Battle Item, Unite Move gauge, and Move Reset control", eager=False, src_1280="/assets/pokemon-unite/frames/battle-arena-1280.webp")}'
        f'</section>'
        f'<section id="new-releases">'
        f'<h2>Unranked Roster Additions ({len(tbd_list)} Pokémon Marked TBD)</h2>'
        f'<p>These {len(tbd_list)} roster additions carry recommended Held Item and moveset loadouts in our database while remaining formally unranked (TBD) in the Unite-DB tier matrix as of December 22, 2026. Note that Toxtricity received early-game attack-speed (+8% to +6% per stack), poison DoT (0.6% to 0.4% max HP every 0.5s per stack), and electric-chain (-5% to -8%) nerfs in Patch {meta["patch"]}, while Morpeko received a Spark+ bug fix.</p>'
        f'<div class="card-grid">{tbd_cards}</div>'
        f'</section>'
        f'<section id="roster-table-section">'
        f'<h2>Complete {meta["pokemon_count"]}-Pokémon Tier Comparison Table</h2>'
        f'<p>Click any chip in the tier grid above to jump directly to its row below (active filters unlock automatically if hidden). Use the Builds link on the right for full item cores, flex swaps, and moveset paths.</p>'
        f'<div class="table-wrap"><table id="roster-table"><thead><tr><th>Pokémon</th><th>SoloQ</th><th>5-Stack</th><th>Role</th><th>Damage</th><th>Primary Build</th><th>Patch {meta["patch"]}</th><th>Guide</th></tr></thead>'
        f'<tbody>{"".join(table_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="patch-impact">'
        f'<h2>Patch {meta["patch"]} Winners &amp; Nerfs</h2>'
        f'<p>Vaporeon (+8% Hydro Pump damage and +8% Flip Turn shield) and Moltres (+8% Heat Wave damage and 4.5% x 4 HP recovery) solidified their S-tier status after the November 12, 2026 {ext("https://community.pokemon.com/en-us/discussion/26869/echoes-of-aeos-patch-notes", "Echoes of Aeos patch")}. Goodra gained major survivability and CC buffs (Gooey 33% trigger, 1s Acid Spray knock-up), whereas Slowbro (Scald 5s to 6s and Amnesia 9.5s to 10s cooldowns), Darkrai (-8% Dark Pulse damage, Dark Pulse+ shield 2.5s to 2s), Urshifu Rapid Strike (4s to 3s window, 30% to 20% damage reduction), Mega Mewtwo X (-8% Psystrike), and Toxtricity were toned down.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<aside class="related" data-reg></aside>'
    )

    title = f"Pokémon UNITE Tier List (Patch {meta['patch']} SoloQ & 5-Stack)"
    desc = (
        f"Filter all {meta['pokemon_count']} Pokémon UNITE characters across Solo Queue ({len(solo_s)} S-tier) and "
        f"5-Stack Competitive ({len(comp_s)} S-tier) rankings for Patch {meta['patch']} Echoes of Aeos."
    )
    return shell(f"{BASE}tier-list/", title, desc, main_html, "/assets/pokemon-unite/frames/battle-arena-800.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def render_build_card(p, held_by_name, battle_by_name, is_featured=False):
    b0 = p["builds"][0] if p["builds"] else {"name": "Standard", "lane": "Flexible", "moves": [], "moves_label": "Any moveset (Items-only core)", "held_items": [], "held_optional": [], "battle_item": "Eject Button", "note": ""}
    moves_str = b0.get("moves_label") or (" + ".join(b0.get("moves", [])) or "Any moveset (Items-only core)")
    held_pills = "".join(
        f'<span class="item-pill"><img src="{held_icon_path(hi_name, held_by_name)}" width="26" height="26" alt="" loading="lazy">{escape(hi_name)}</span>'
        for hi_name in b0.get("held_items", [])
    )
    bi_name = b0.get("battle_item") or "Eject Button"
    battle_pill = f'<span class="item-pill item-pill-battle"><img src="{battle_icon_path(bi_name, battle_by_name)}" width="26" height="26" alt="" loading="lazy">{escape(bi_name)}</span>'
    opt_str = ", ".join(b0.get("held_optional", []))
    opt_html = f'<p class="build-note"><strong>Flex swap:</strong> {escape(opt_str)}</p>' if opt_str else ""
    note_html = f'<p class="build-note">{escape(b0.get("note", ""))}</p>' if b0.get("note") else ""
    card_id = f' id="build-{p["slug"]}"' if not is_featured else ""
    attrs = (
        f' data-build-card="1" data-slug="{p["slug"]}" data-name="{escape(p["name"], quote=True)}" data-role="{escape(p["role"], quote=True)}" '
        f'data-dmg="{escape(p["damage_type"], quote=True)}" data-solo="{escape(p["solo_tier"], quote=True)}"'
        if not is_featured else ""
    )
    return (
        f'<article class="build-card"{card_id}{attrs}>'
        f'<div class="build-head">'
        f'<img src="{p["icon"]}" width="56" height="56" alt="" loading="lazy">'
        f'<div class="build-head-meta">'
        f'<h3>{escape(p["name"])} · {escape(b0.get("name", "Meta Build"))}</h3>'
        f'<div class="build-badges">{role_badge(p["role"])}{tier_badge(p["solo_tier"])}'
        f'<span class="badge" style="background:rgba(255,255,255,0.08);color:#e2e8f0">{escape(p["damage_type"])}</span>'
        f'<span class="badge" style="background:rgba(34,211,238,0.14);color:#bae6fd">{escape(b0.get("lane", "Flex"))}</span>'
        f'{patch_badge(p["patch_note"])}</div>'
        f'</div></div>'
        f'<div class="build-moves"><strong>Moves:</strong> {escape(moves_str)}</div>'
        f'<div class="item-strip">{held_pills}{battle_pill}</div>'
        f'{opt_html}{note_html}'
        f'<p class="build-note"><a href="/pokemon-unite/emblems/?pokemon={p["slug"]}#emblem-{p["slug"]}">Recommended emblem page</a> · '
        f'<a href="/pokemon-unite/tier-list/#unit-{p["slug"]}">Tier ranking</a></p>'
        f'</article>'
    )


def build_builds_page(data):
    meta = data["meta"]
    pokemon = data["pokemon"]
    held_by_name = {h["name"]: h for h in data["held_items"]}
    battle_by_name = {b["name"]: b for b in data["battle_items"]}

    # Featured 6 SoloQ S-Tier loadout cards above the first H2 (satisfies F2 .loadout + >=8 icons)
    featured_names = ["Blastoise", "Moltres", "Zapdos", "Feraligatr", "Blissey", "Greninja"]
    by_name = {p["name"]: p for p in pokemon}
    featured_cards = "".join(
        render_build_card(by_name[n], held_by_name, battle_by_name, is_featured=True)
        for n in featured_names if n in by_name
    )

    # All 103 searchable build cards sorted alphabetically
    all_cards = "".join(
        render_build_card(p, held_by_name, battle_by_name, is_featured=False)
        for p in sorted(pokemon, key=lambda x: x["name"])
    )

    role_opts = "".join(f'<option value="{r}">{r}</option>' for r in ROLES)
    tier_opts = "".join(f'<option value="{t}">SoloQ {t}</option>' for t in TIER_ORDER_SOLO)

    mistakes = [
        ("Running Special Attack items on Physical attackers", "Check the Physical vs Special tag on every build card. Putting Choice Specs or Wise Glasses on Physical licenses like Greninja, Feraligatr, or Absol grants zero damage to their attacks."),
        ("Skipping Exp. Share on Defenders and Supporters", "Exp. Share generates bonus lane experience for your carry partner without stealing their evolution spikes—it remains mandatory on Blissey, Eldegoss, Umbreon, and frontline tanks."),
        ("Over-investing Level 40 enhancers into Focus Band", "Focus Band's recovery passive is unchanged past Level 20. Put Level 30-to-40 Item Enhancers into Muscle Band, Slick Spoon, Scope Lens, and Exp. Share first."),
        ("Ignoring Battle Item counterpicks", "Eject Button is the safest universal pick, but swap to Full Heal against heavy crowd-control drafts (Blastoise, Darkrai, Psyduck, Umbreon) so you are not locked out of your Unite Move."),
    ]
    mistakes_html = "".join(
        f'<div class="info-card"><h3>{escape(t)}</h3><p>{escape(d)}</p></div>'
        for t, d in mistakes
    )

    faqs = [
        (
            f"Do these builds cover all {meta['pokemon_count']} Pokémon including Jolteon, Flareon, and Yveltal?",
            f"Yes. Every one of the {meta['pokemon_count']} playable licenses in Patch {meta['patch']} shows its primary Unite-DB 3-Held-Item core and Battle Item below, along with optional flex swaps wherever listed in the dataset. Licenses with two-move branches show exact move pairs, 7 single-core licenses list their core move plus Flex 2nd move, Blaziken lists its fixed stance-swap kit, and 4 items-only licenses (Mew, Dhelmise, Mega Mewtwo Y, Pawmot) explain flexible matchup move choices.",
        ),
        (
            "What is the best general build setup for Attackers vs Defenders?",
            "Special Attackers typically pair Slick Spoon + Choice Specs/Wise Glasses + Drive Lens or Energy Amplifier; Physical auto-attackers run Muscle Band + Scope Lens/Rapid-Fire Scarf + Razor Claw or Attack Weight; Defenders and Supporters anchor around Exp. Share + Resonant Guard + Buddy Barrier or Vanguard Bell.",
        ),
        (
            "When should I pick Full Heal instead of Eject Button?",
            "Pick Full Heal on dive All-Rounders and Speedsters (such as Absol, Blaziken, Tsareena, or Feraligatr) whenever the opposing draft stacks stun chains from Blastoise, Psyduck, Slowbro, or Umbreon.",
        ),
        (
            "Can I share or bookmark a build for a specific Pokémon?",
            "Yes. Append ?pokemon=blastoise (or any Pokémon slug) to this URL, or click any Full build link from the Hub lookup and Tier List to jump straight to that Pokémon's filtered card.",
        ),
    ]

    main_html = (
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon UNITE Best Builds: Movesets &amp; Held Items for All {meta["pokemon_count"]} Pokémon</h1>'
        f'<p class="byline"><span>Megabonk.org · Updated Dec 22, 2026</span>'
        f'<span class="pill-meta">Patch {meta["patch"]} · {meta["pokemon_count"]} Verified Loadouts</span></p>'
        f'<div class="answer">'
        f'<p><strong>Top Meta Loadouts First:</strong> Use the live filter below to look up any of the <strong>{meta["pokemon_count"]} playable Pokémon</strong>, or copy the 6 highest-impact Solo Queue S-tier builds right underneath.</p>'
        f'</div>'
        f'<div class="tool-panel" data-unite-filter-tool data-target-selector="#builds-grid [data-build-card]" data-empty-selector="#builds-empty">'
        f'<div class="filter-bar">'
        f'<label>Search Pokémon, move, or item<input type="search" data-filter-q placeholder="e.g. Umbreon, Jolteon, Decidueye, Attack Weight..."></label>'
        f'<label>Role<select data-filter-attr="data-role" data-url-param="role"><option value="All">All 5 Roles</option>{role_opts}</select></label>'
        f'<label>Damage Type<select data-filter-attr="data-dmg" data-url-param="dmg"><option value="All">Physical &amp; Special</option><option value="Physical">Physical</option><option value="Special">Special</option></select></label>'
        f'<label>SoloQ Tier<select data-filter-attr="data-solo" data-url-param="tier"><option value="All">All Tiers</option>{tier_opts}</select></label>'
        f'</div>'
        f'<div class="filter-status"><span data-filter-count aria-live="polite">Showing {meta["pokemon_count"]} of {meta["pokemon_count"]} entries.</span>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset filters</button></div>'
        f'</div>'
        f'<div class="loadout">{featured_cards}</div>'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#all-builds">All {meta["pokemon_count"]} Builds Lookup</a>'
        f'<a href="#role-blueprints">Role Item Blueprints</a>'
        f'<a href="#common-mistakes">Common Build Mistakes</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="all-builds">'
        f'<h2>All {meta["pokemon_count"]} Pokémon Builds (Filtered Results)</h2>'
        f'<div id="builds-grid" class="loadout">{all_cards}</div>'
        f'<p id="builds-empty" class="build-note" hidden>No builds matched your filters. Click Reset filters to show all {meta["pokemon_count"]} Pokémon.</p>'
        f'</section>'
        f'<section id="role-blueprints">'
        f'<h2>Core Item Blueprints by Role</h2>'
        f'<div class="table-wrap"><table><thead><tr><th>Role Archetype</th><th>Default 3 Held Items</th><th>Battle Item</th><th>Emblem Page</th></tr></thead><tbody>'
        f'<tr><td><strong>Physical Auto-Attacker</strong></td><td>Muscle Band + Scope Lens + Rapid-Fire Scarf</td><td>Eject Button / X Speed</td><td><a href="/pokemon-unite/emblems/#preset-7-red-4-white">7 Red + 4 White</a></td></tr>'
        f'<tr><td><strong>Physical Brawler / Assassin</strong></td><td>Attack Weight + Razor Claw + Accel Bracer / Weakness Policy</td><td>Full Heal / Eject Button</td><td><a href="/pokemon-unite/emblems/#preset-6-brown-6-white">6 Brown + 6 White</a></td></tr>'
        f'<tr><td><strong>Special Mage / Poke Carry</strong></td><td>Slick Spoon + Choice Specs + Drive Lens / Energy Amplifier</td><td>Eject Button</td><td><a href="/pokemon-unite/emblems/#preset-7-black-6-green">7 Black + 6 Green</a></td></tr>'
        f'<tr><td><strong>Frontline Defender</strong></td><td>Exp. Share + Resonant Guard + Vanguard Bell / Buddy Barrier</td><td>Eject Button / Potion</td><td><a href="/pokemon-unite/emblems/#preset-6-white-6-green">6 White + 6 Green (Sp)</a></td></tr>'
        f'<tr><td><strong>Healing / Utility Supporter</strong></td><td>Exp. Share + Resonant Guard + Buddy Barrier / Wise Glasses</td><td>Eject Button / X Speed</td><td><a href="/pokemon-unite/emblems/#preset-6-green-6-white-cdr">6 Green + 6 White</a></td></tr>'
        f'</tbody></table></div>'
        f'{fig("/assets/pokemon-unite/frames/battle-arena-800.webp", "In-game Pokémon UNITE battle practice arena showing upgraded moves and Potion Battle Item controls", eager=False, src_1280="/assets/pokemon-unite/frames/battle-arena-1280.webp")}'
        f'</section>'
        f'<section id="common-mistakes">'
        f'<h2>4 Common Build Mistakes to Avoid</h2>'
        f'<div class="card-grid">{mistakes_html}</div>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<aside class="related" data-reg></aside>'
    )

    title = f"Pokémon UNITE Builds: All {meta['pokemon_count']} Movesets & Items (Patch {meta['patch']})"
    desc = (
        f"Search optimal Patch {meta['patch']} builds for all {meta['pokemon_count']} Pokémon UNITE characters—movesets, "
        f"3 core Held Items, flex swaps, Battle Items, and role blueprints."
    )
    return shell(f"{BASE}builds/", title, desc, main_html, "/assets/pokemon-unite/frames/battle-arena-800.webp", fmt="build", tools=True), [q for q, _ in faqs]


def build_held_items_page(data):
    meta = data["meta"]
    held = data["held_items"]
    battle = data["battle_items"]
    universal_held = [h for h in held if not h["signature"]]
    sig_held = [h for h in held if h["signature"]]
    s_held = [h for h in held if h["tier"] == "S"]
    s_battle = [b for b in battle if b["tier"] == "S"]

    # Held Items Tier Grid above first H2
    grid_rows = []
    for t in HELD_TIER_ORDER:
        grp = sorted([h for h in held if h["tier"] == t], key=lambda x: x["name"])
        if not grp:
            continue
        chips = "".join(
            f'<a class="unit-chip" href="#item-{h["slug"]}">'
            f'<img src="{h["icon"]}" width="32" height="32" alt="" loading="lazy">'
            f'<span>{escape(h["name"])}</span></a>'
            for h in grp
        )
        disp_t = "Sig." if t == "Signature" else t
        grid_rows.append(
            f'<div class="tier-row"><div class="tier-label {tier_cls(t)}">{escape(disp_t)}<small>{len(grp)}</small></div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    held_grid_html = f'<div class="tier-grid">{"".join(grid_rows)}</div>'

    # Battle Items Tier Grid
    b_rows = []
    for t in BATTLE_TIER_ORDER:
        grp = sorted([b for b in battle if b["tier"] == t], key=lambda x: x["name"])
        if not grp:
            continue
        chips = "".join(
            f'<a class="unit-chip" href="#bitem-{b["slug"]}">'
            f'<img src="{b["icon"]}" width="32" height="32" alt="" loading="lazy">'
            f'<span>{escape(b["name"])} ({b["cooldown"]}s)</span></a>'
            for b in grp
        )
        b_rows.append(
            f'<div class="tier-row"><div class="tier-label {tier_cls(t)}">{escape(t)}<small>{len(grp)}</small></div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    battle_grid_html = f'<div class="tier-grid">{"".join(b_rows)}</div>'

    # B05: Single source of truth for Lv.30->40 priority overview aggregated dynamically from data["held_items"]
    lv40_specs = [
        ("Must Lv.40", "Must Lv.40 First", "Highest stat-scaling ROI from Lv.30 to Lv.40 on Attack Speed, Crit Rate/Damage, Sp. Attack, or mandatory Support HP/Speed."),
        ("High Priority", "High Priority Lv.40", "Strong offensive, CDR, or frontline HP scaling across top S and A+ ranked builds."),
        ("Medium Priority", "Medium / Role-Specific", "Worth leveling past Lv.30 only if your main roster relies on auto-attack speed frames or anti-heal."),
        ("Stop at Lv.20-30", "Stop at Lv.20-30", "Passives cap at Lv.20; flat Lv.30->40 stat gains are lower return than offensive and Exp. Share staples."),
        ("Stop at Lv.20", "Stop at Lv.20 (Save Enhancers)", "Healing/shield passives cap at Lv.20; flat Defense/Sp. Def from Lv.30->40 delivers minimal ROI."),
        ("Skip Lv.40", "Skip Lv.40", "Outclassed in ranked lobbies; save Item Enhancers for higher-tier staples."),
    ]
    lv40_rows = []
    for key, label, why in lv40_specs:
        names = [h["name"] for h in sorted(held, key=lambda x: x["name"]) if h["lv40_priority"] == key]
        if names:
            lv40_rows.append(f"<tr><td><strong>{escape(label)} ({len(names)})</strong></td><td>{escape(', '.join(names))}</td><td>{escape(why)}</td></tr>")
    lv40_html = "".join(lv40_rows)

    # Full 41 Held Items filterable table
    t_rank = {t: i for i, t in enumerate(HELD_TIER_ORDER)}
    sorted_held = sorted(held, key=lambda h: (t_rank.get(h["tier"], 99), h["name"]))
    held_table_rows = []
    for h in sorted_held:
        held_table_rows.append(
            f'<tr id="item-{h["slug"]}" data-held-row="1" data-slug="{h["slug"]}" data-name="{escape(h["name"], quote=True)}" data-tier="{escape(h["tier"], quote=True)}" '
            f'data-cat="{escape(h["category"], quote=True)}" data-lv40="{escape(h["lv40_priority"], quote=True)}">'
            f'<td><span class="entity-cell"><img src="{h["icon"]}" width="34" height="34" alt="" loading="lazy">{escape(h["name"])}</span></td>'
            f'<td>{tier_badge(h["tier"])}</td>'
            f'<td>{escape(h["category"])}</td>'
            f'<td><strong>{escape(h["max_bonuses"])}</strong></td>'
            f'<td>{escape(h["lv40_priority"])}<br><small style="color:var(--muted)">{escape(h["lv40_note"])}</small></td>'
            f'<td>{escape(h["passive"])}</td>'
            f'</tr>'
        )
    held_table_rows.append('<tr class="empty-row" id="held-empty" hidden><td colspan="6">No Held Items match your filters. Click Reset filters to show all 41 items.</td></tr>')

    # Full 10 Battle Items table
    bt_rank = {t: i for i, t in enumerate(BATTLE_TIER_ORDER)}
    sorted_battle = sorted(battle, key=lambda b: (bt_rank.get(b["tier"], 99), b["name"]))
    battle_table_rows = "".join(
        f'<tr id="bitem-{b["slug"]}">'
        f'<td><span class="entity-cell"><img src="{b["icon"]}" width="34" height="34" alt="" loading="lazy">{escape(b["name"])}</span></td>'
        f'<td>{tier_badge(b["tier"])}</td>'
        f'<td><strong>{b["cooldown"]}s</strong></td>'
        f'<td>{escape(b["description"])}</td>'
        f'</tr>'
        for b in sorted_battle
    )

    cats = sorted({h["category"] for h in held})
    cat_opts = "".join(f'<option value="{escape(c, quote=True)}">{escape(c)}</option>' for c in cats)
    tier_opts = "".join(f'<option value="{t}">Tier {t}</option>' for t in HELD_TIER_ORDER)
    lv40_vals = ["Must Lv.40", "High Priority", "Medium Priority", "Stop at Lv.20-30", "Stop at Lv.20", "Skip Lv.40", "Signature (No Lv.40)"]
    lv40_opts = "".join(f'<option value="{escape(v, quote=True)}">{escape(v)}</option>' for v in lv40_vals)

    faqs = [
        (
            "What are the best S-tier Held Items in Pokémon UNITE right now?",
            f"The {len(s_held)} universal S-tier Held Items in the Unite-DB dataset are {', '.join(h['name'] for h in s_held)}. Core A-tier offensive staples right behind them include Muscle Band, Slick Spoon, Choice Specs, Accel Bracer, Drive Lens, Razor Claw, and Energy Amplifier.",
        ),
        (
            "Should I upgrade every Held Item to Level 40?",
            "No. Going from Level 30 to Level 40 costs heavily in Item Enhancers and only pays off on items with strong offensive, crit, attack-speed, CDR, or Exp. Share stat scaling. Stop Focus Band, Score Shield, Rescue Hood, and Buddy Barrier at Level 20 to 30.",
        ),
        (
            "What are the 7 Signature Held Items (Mega Stones & Rusted Sword)?",
            f"The {len(sig_held)} signature items ({', '.join(h['name'] for h in sig_held)}) lock into the first Held Item slot of their paired Pokémon automatically and do not use standard Level 40 Item Enhancers.",
        ),
        (
            "Which Battle Items are best for ranked climbing?",
            f"{' and '.join(b['name'] for b in s_battle)} sit alone in S-tier. Use Eject Button for reposition plays and combo extensions, or Full Heal when facing heavy stun compositions. Potion, X Attack, and X Speed sit cleanly in A-tier for specific roles.",
        ),
    ]

    main_html = (
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon UNITE Held Items &amp; Battle Items Tier List (Level 40)</h1>'
        f'<p class="byline"><span>Megabonk.org · Updated Dec 22, 2026</span>'
        f'<span class="pill-meta">Patch {meta["patch"]} · Community-Reported Rankings · {len(universal_held)} Universal + {len(sig_held)} Signature Held Items + {len(battle)} Battle Items</span></p>'
        f'<div class="answer">'
        f'<p><strong>Quick Answer:</strong> The top {len(s_held)} S-tier Held Items are <strong>{escape(", ".join(h["name"] for h in s_held))}</strong>, '
        f'while <strong>{escape(" and ".join(b["name"] for b in s_battle))}</strong> anchor Battle Items in S-tier. '
        f'With the Held Item cap at Level 40, spend Item Enhancers on <strong>Muscle Band, Slick Spoon, Scope Lens, and Exp. Share</strong> first and stop defensive passive items like Focus Band at Level 20.</p>'
        f'</div>'
        f'<div class="tool-panel" data-unite-filter-tool data-target-selector="#held-data-table tbody tr[data-held-row]" data-empty-selector="#held-empty">'
        f'<div class="filter-bar">'
        f'<label>Search Held Item<input type="search" data-filter-q placeholder="e.g. Muscle Band, Slick Spoon, Accel Bracer..."></label>'
        f'<label>Tier<select data-filter-attr="data-tier" data-url-param="tier"><option value="All">All Tiers</option>{tier_opts}</select></label>'
        f'<label>Category<select data-filter-attr="data-cat" data-url-param="cat"><option value="All">All Categories</option>{cat_opts}</select></label>'
        f'<label>Lv.40 Priority<select data-filter-attr="data-lv40" data-url-param="lv40"><option value="All">All Priorities</option>{lv40_opts}</select></label>'
        f'</div>'
        f'<div class="filter-status"><span data-filter-count aria-live="polite">Showing {meta["held_item_count"]} of {meta["held_item_count"]} entries.</span>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset filters</button></div>'
        f'</div>'
        f'{held_grid_html}'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#lv40-priority">Level 30 to 40 Priority</a>'
        f'<a href="#held-table">All {meta["held_item_count"]} Held Items Table</a>'
        f'<a href="#battle-items">All {meta["battle_item_count"]} Battle Items</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="lv40-priority">'
        f'<h2>Level 30 to 40 Upgrade Priority (Item Enhancer Guide)</h2>'
        f'<p>Held Item passive effects unlock their maximum tier at Level 20, so upgrading from Level 30 to Level 40 only increases base stats. Prioritize stat-scaling items used across your main role.</p>'
        f'<div class="table-wrap"><table><thead><tr><th>Priority Bracket</th><th>Held Items</th><th>Why</th></tr></thead>'
        f'<tbody>{lv40_html}</tbody></table></div>'
        f'{fig("/assets/pokemon-unite/frames/lobby-prep-800.webp", "Pokémon UNITE main lobby showing Trainer and Tyranitar with bottom Battle Prep and Unite Battle menu icons", eager=False, src_1280="/assets/pokemon-unite/frames/lobby-prep-1280.webp")}'
        f'</section>'
        f'<section id="held-table">'
        f'<h2>All {meta["held_item_count"]} Held Items: Max-Level Stats &amp; Passives</h2>'
        f'<div class="table-wrap"><table id="held-data-table"><thead><tr><th>Held Item</th><th>Tier</th><th>Category</th><th>Max-Level Stat Bonuses</th><th>Lv.40 Priority</th><th>Passive Effect</th></tr></thead>'
        f'<tbody>{"".join(held_table_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="battle-items">'
        f'<h2>Battle Items Tier List ({meta["battle_item_count"]} Items &amp; Cooldowns)</h2>'
        f'{battle_grid_html}'
        f'<div class="table-wrap"><table><thead><tr><th>Battle Item</th><th>Tier</th><th>Cooldown</th><th>In-Game Effect</th></tr></thead>'
        f'<tbody>{battle_table_rows}</tbody></table></div>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<aside class="related" data-reg></aside>'
    )

    title = f"Pokémon UNITE Held Items & Battle Items Tier List (Lv.40 · Patch {meta['patch']})"
    desc = (
        f"Complete Patch {meta['patch']} tier list for all {meta['held_item_count']} Pokémon UNITE Held Items and "
        f"{meta['battle_item_count']} Battle Items, max-level stats, and Level 30-to-40 upgrade priorities."
    )
    return shell(f"{BASE}held-items-tier-list/", title, desc, main_html, "/assets/pokemon-unite/frames/lobby-prep-800.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def build_emblems_page(data):
    meta = data["meta"]
    pokemon = data["pokemon"]
    presets = data["emblem_presets"]
    colors = data["emblem_colors"]
    preset_by_id = {pr["id"]: pr for pr in presets}

    role_opts = "".join(f'<option value="{r}">{r}</option>' for r in ROLES)
    preset_opts = "".join(f'<option value="{escape(pr["id"], quote=True)}">{escape(pr["name"])}</option>' for pr in presets)

    # 103-Pokemon Emblem Matcher table (100% row icon coverage >= 80% F4 gate)
    matcher_rows = []
    for p in sorted(pokemon, key=lambda x: x["name"]):
        pr = preset_by_id[p["emblem_preset"]]
        matcher_rows.append(
            f'<tr id="emblem-{p["slug"]}" data-emblem-row="1" data-slug="{p["slug"]}" data-name="{escape(p["name"], quote=True)}" data-role="{escape(p["role"], quote=True)}" '
            f'data-dmg="{escape(p["damage_type"], quote=True)}" data-preset="{escape(pr["id"], quote=True)}">'
            f'<td><span class="entity-cell"><img src="{p["icon"]}" width="34" height="34" alt="" loading="lazy">{escape(p["name"])}</span></td>'
            f'<td>{role_badge(p["role"])}</td>'
            f'<td>{escape(p["damage_type"])}</td>'
            f'<td><a href="#preset-{escape(pr["id"], quote=True)}"><strong>{escape(pr["name"])}</strong></a></td>'
            f'<td>{escape(" + ".join(pr["colors"]))}</td>'
            f'<td><a href="/pokemon-unite/builds/?pokemon={p["slug"]}#build-{p["slug"]}">Full build</a></td>'
            f'</tr>'
        )
    matcher_rows.append('<tr class="empty-row" id="emblem-empty" hidden><td colspan="6">No Pokémon matched your filters. Click Reset filters to show all 103 entries.</td></tr>')

    preset_cards = "".join(
        f'<article class="info-card" id="preset-{escape(pr["id"], quote=True)}">'
        f'<h3>{escape(pr["name"])}</h3>'
        f'<p><strong>Color Bonuses:</strong> {escape(" · ".join(pr["colors"]))}</p>'
        f'<p><strong>Best For:</strong> {escape(pr["target"])}</p>'
        f'<p><strong>Flat Stat Focus:</strong> {escape(pr["stats_focus"])}</p>'
        f'<p><strong>Core Dual-Color Emblems:</strong> {escape(", ".join(pr["sample_emblems"]))}</p>'
        f'<p>{escape(pr["why"])}</p>'
        f'</article>'
        for pr in presets
    )

    color_rows = "".join(
        f'<tr><td><strong>{escape(c["color"])}</strong></td><td>{escape(c["stat"])}</td>'
        f'<td>{escape(c["thresholds"])}</td><td><strong>{escape(c["bonuses"])}</strong></td>'
        f'<td>{escape(c["desc"])}</td></tr>'
        for c in colors
    )

    faqs = [
        (
            "What are the two best universal Boost Emblem pages to build first?",
            "Build 6 Brown + 6 White (for Physical All-Rounders, Speedsters, and Attackers) and 7 Black + 6 Green (for Special Attackers and CDR mages) first. Those two pages cover more than two-thirds of the 103-Pokémon roster.",
        ),
        (
            "Do Emblem colors matter more than flat stats?",
            "Hit your target color thresholds first (such as 6 Brown / 6 White or 7 Black / 6 Green using dual-color emblems like Ho-Oh, Aerodactyl, Venusaur, and Vileplume), then maximize flat HP while dumping the unused offensive stat (dump Sp. Attack on physical builds, dump Attack on special builds).",
        ),
        (
            "When is 7 Red Attack Speed better than 6 Brown?",
            "Use 7 Red + 4 White (+8% basic attack speed) on basic-attack carries like Cinderace, Dragapult, Decidueye, and Duraludon when pairing with Muscle Band and Rapid-Fire Scarf to hit higher attack-speed frame brackets.",
        ),
        (
            "Are Blue, Purple, Yellow, or Pink emblem pages worth building?",
            "Rarely as primary sets. Flat HP from White emblems scales better than percentage Defense/Sp. Defense from Blue or Purple in most early and mid-game fights, while Yellow only activates after 5 seconds out of combat.",
        ),
    ]

    main_html = (
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon UNITE Best Boost Emblems: 6 Core Pages &amp; {meta["pokemon_count"]}-Roster Matcher</h1>'
        f'<p class="byline"><span>Megabonk.org · Updated Dec 22, 2026</span>'
        f'<span class="pill-meta">Patch {meta["patch"]} · {len(presets)} Universal Pages · All {meta["emblem_color_count"]} Colors</span></p>'
        f'<div class="answer">'
        f'<p>You do not need 100 separate emblem loadouts. Six color pages—led by <strong>6 Brown + 6 White</strong> (physical), <strong>7 Black + 6 Green</strong> (special CDR), and <strong>6 White + 6 Green</strong> (special tanks)—cover every Pokémon in Patch {meta["patch"]}. Search any Pokémon below to match its ideal page.</p>'
        f'</div>'
        f'<div class="tool-panel" data-unite-filter-tool data-target-selector="#emblem-matcher-table tbody tr[data-emblem-row]" data-empty-selector="#emblem-empty">'
        f'<div class="filter-bar">'
        f'<label>Search Pokémon<input type="search" data-filter-q placeholder="e.g. Blastoise, Decidueye, Umbreon, Pikachu..."></label>'
        f'<label>Role<select data-filter-attr="data-role" data-url-param="role"><option value="All">All 5 Roles</option>{role_opts}</select></label>'
        f'<label>Damage Type<select data-filter-attr="data-dmg" data-url-param="dmg"><option value="All">Physical &amp; Special</option><option value="Physical">Physical</option><option value="Special">Special</option></select></label>'
        f'<label>Emblem Page<select data-filter-attr="data-preset" data-url-param="preset"><option value="All">All {len(presets)} Pages</option>{preset_opts}</select></label>'
        f'</div>'
        f'<div class="filter-status"><span data-filter-count aria-live="polite">Showing {meta["pokemon_count"]} of {meta["pokemon_count"]} entries.</span>'
        f'<button type="button" class="reset-btn" data-filter-reset>Reset filters</button></div>'
        f'</div>'
        f'<nav class="toc" aria-label="On this page">'
        f'<a href="#roster-matcher">{meta["pokemon_count"]}-Pokémon Matcher</a>'
        f'<a href="#core-pages">6 Core Emblem Pages</a>'
        f'<a href="#color-thresholds">All {meta["emblem_color_count"]} Color Bonuses</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="roster-matcher">'
        f'<h2>{meta["pokemon_count"]}-Pokémon Boost Emblem Matcher</h2>'
        f'<div class="table-wrap"><table id="emblem-matcher-table"><thead><tr><th>Pokémon</th><th>Role</th><th>Damage</th><th>Recommended Emblem Page</th><th>Color Bonus</th><th>Build</th></tr></thead>'
        f'<tbody>{"".join(matcher_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="core-pages">'
        f'<h2>6 Universal Boost Emblem Loadouts</h2>'
        f'<div class="card-grid">{preset_cards}</div>'
        f'{fig("/assets/pokemon-unite/frames/lobby-prep-800.webp", "Pokémon UNITE main lobby with Trainer and Tyranitar showing bottom navigation toward Battle Prep", eager=False, src_1280="/assets/pokemon-unite/frames/lobby-prep-1280.webp")}'
        f'</section>'
        f'<section id="color-thresholds">'
        f'<h2>All {meta["emblem_color_count"]} Boost Emblem Color Bonus Thresholds</h2>'
        f'<p>Exact tier thresholds and percentages from the Unite-DB emblem dataset (2/4/6 for primary stat colors; 3/5/7 for utility colors).</p>'
        f'<div class="table-wrap"><table><thead><tr><th>Color</th><th>Stat</th><th>Emblems Needed</th><th>Bonus Scaling</th><th>In-Game Effect</th></tr></thead>'
        f'<tbody>{color_rows}</tbody></table></div>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<aside class="related" data-reg></aside>'
    )

    title = f"Pokémon UNITE Best Boost Emblems: 6 Core Pages & {meta['pokemon_count']}-Roster Matcher"
    desc = (
        f"Match the optimal Boost Emblem page for all {meta['pokemon_count']} Pokémon UNITE licenses, copy 6 core color "
        f"loadouts (6 Brown/6 White, 7 Black/6 Green), and check all {meta['emblem_color_count']} color bonus thresholds."
    )
    return shell(f"{BASE}emblems/", title, desc, main_html, "/assets/pokemon-unite/frames/lobby-prep-800.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_trust_and_404(data, email):
    meta = data["meta"]
    about_html = shell(
        f"{BASE}about/",
        "About This Pokémon UNITE Guide — Megabonk.org",
        "Independent fan guide editorial scope, Patch 1.25.1.2 data sources, and correction standards for Megabonk.org's Pokémon UNITE section.",
        f'<h1>About This Pokémon UNITE Guide</h1>'
        f'<p class="byline"><span>Megabonk.org · Updated Dec 22, 2026</span><span class="pill-meta">Unofficial Fan Resource</span></p>'
        f'<div class="answer"><p>This Pokémon UNITE section on Megabonk.org is an independent, unofficial fan guide maintained for players looking up Patch {meta["patch"]} (Echoes of Aeos) tier lists, movesets, Held Items, and Boost Emblems ahead of the March 23, 2027 End of Service.</p></div>'
        f'<h2>Editorial Scope and Independence</h2>'
        f'<p>Megabonk.org is not affiliated with, endorsed by, or sponsored by TiMi Studio Group, The Pokémon Company, Nintendo, Creatures Inc., or GAME FREAK inc. All game names, character icons, and official capture references belong to their respective owners.</p>'
        f'<h2>Data Sources and Update Standard</h2>'
        f'<p>End-of-service dates, Unite Coin Exchange details, offline Library rules, and Patch {meta["patch"]} balance numbers are checked directly against official notices on {ext("https://unite.pokemon.com/en-us/news/unite-end-of-service/", "unite.pokemon.com")} and {ext("https://community.pokemon.com/en-us/discussion/26869/echoes-of-aeos-patch-notes", "community.pokemon.com")}. Full roster movesets, Solo Queue / 5-Stack community brackets, Held Item scaling, Battle Item cooldowns, and emblem color thresholds are compiled from the structured Unite-DB dataset as of December 22, 2026.</p>'
        f'<h2>Coverage and Corrections</h2>'
        f'<p>This hub covers four interactive tools: the dual-mode Tier List, the {meta["pokemon_count"]}-Pokémon Builds database, the Level 40 Held &amp; Battle Items Tier List, and the Boost Emblems Matcher. To report outdated stats, broken filters, or missing patch notes, use our <a href="/pokemon-unite/contact/">Contact page</a>.</p>',
        "/assets/pokemon-unite/promo/hero-arena-800.webp",
        trust=True,
    )

    contact_html = shell(
        f"{BASE}contact/",
        "Contact & Corrections for Pokémon UNITE Guides — Megabonk.org",
        "Report data corrections, build updates, or broken filters in the Megabonk.org Pokémon UNITE section.",
        f'<h1>Contact and Corrections</h1>'
        f'<p class="byline"><span>Megabonk.org · Updated Dec 22, 2026</span><span class="pill-meta">Direct Editorial Contact</span></p>'
        f'<div class="answer"><p>Reach the Megabonk.org editorial team directly at <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p></div>'
        f'<h2>Helpful Reports for This Section</h2>'
        f'<p>Include the page URL and exact Pokémon, Held Item, or Emblem entry when reporting:</p>'
        f'<ul>'
        f'<li>Balance hotfix changes or move name corrections after Patch {meta["patch"]}.</li>'
        f'<li>Tier placement updates for the 10 licenses currently marked TBD in Unite-DB.</li>'
        f'<li>Broken search filters, missing icons, or mobile layout issues.</li>'
        f'</ul>'
        f'<h2>Account and Game Support Boundary</h2>'
        f'<p>Megabonk.org cannot recover Pokémon UNITE accounts, restore Aeos Gems, or troubleshoot official server logins. For official account or refund inquiries ahead of the March 23, 2027 shutdown, use The Pokémon Company support portal linked from the official notice.</p>',
        "/assets/pokemon-unite/promo/hero-arena-800.webp",
        trust=True,
    )

    e404_html = shell(
        f"{BASE}404",
        "Page Not Found — Pokémon UNITE Guide | Megabonk.org",
        "The requested Pokémon UNITE guide page could not be found on Megabonk.org.",
        f'<h1>Page Not Found (404)</h1>'
        f'<div class="answer"><p>That Pokémon UNITE URL does not exist or has moved. Choose one of our active Patch {meta["patch"]} tools below.</p></div>'
        f'<div class="btn-row">'
        f'<a class="btn btn-primary" href="/pokemon-unite/">Pokémon UNITE Hub</a>'
        f'<a class="btn btn-secondary" href="/pokemon-unite/tier-list/">Tier List</a>'
        f'<a class="btn btn-secondary" href="/pokemon-unite/builds/">All {meta["pokemon_count"]} Builds</a>'
        f'<a class="btn btn-secondary" href="/pokemon-unite/held-items-tier-list/">Held Items (Lv.40)</a>'
        f'<a class="btn btn-secondary" href="/pokemon-unite/emblems/">Boost Emblems</a>'
        f'</div>',
        "/assets/pokemon-unite/promo/hero-arena-800.webp",
        trust=True,
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="pokemon-unite">Pokémon UNITE tier lists, builds, and local filters</h2>'
        '<p>Updated 22 December 2026. The Pokémon UNITE roster lookup, Solo Queue / 5-Stack tier switcher, 103-Pokémon build filters, Level 40 item filters, and Boost Emblem matcher run locally in your browser. '
        'Optional query parameters such as ?pokemon= or ?role= stay part of the page URL solely to pre-select local filters; the tools do not store personal data, connect to Nintendo/Pokémon Trainer Club accounts, or access Pokémon UNITE game servers. '
        'Ordinary Pokémon UNITE guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; '
        'section About, Contact, and 404 pages carry no advertising. External links to unite.pokemon.com and community.pokemon.com open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="pokemon-unite">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s = pat.sub(block, s, count=1)
    else:
        marker = "</main>" if "</main>" in s else "</body>"
        new_s = s.replace(marker, block + "\n" + marker, 1)
    if new_s != s:
        new_bytes = new_s.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
        f.write_bytes(new_bytes)


def sync_integrations_tools_script():
    """Keep config/integrations.json's pokemon-unite-tools src synced with exact content hash."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash("assets/pokemon-unite/tools.js")
    tools_src = f"/assets/pokemon-unite/tools.js?v={tools_v}"
    tools_pages = [
        "pokemon-unite/index.html",
        "pokemon-unite/tier-list/index.html",
        "pokemon-unite/builds/index.html",
        "pokemon-unite/held-items-tier-list/index.html",
        "pokemon-unite/emblems/index.html",
    ]
    entry = {
        "id": "pokemon-unite-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-22 Pokémon UNITE /yanjiu local 103-roster lookup, dual-mode tier switcher, build filters, Level 40 item filters, and emblem matcher; no network or storage.",
        "include": tools_pages,
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {
                    "src": tools_src,
                },
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    svcs = cfg.get("integrations", [])
    replaced = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "pokemon-unite-tools":
            svcs[i] = entry
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
    cur_ref = str(cfg.get("change_reference", ""))
    if not cur_ref or cur_ref[:10] < "2026-12-22":
        cfg["change_reference"] = "2026-12-22 Pokémon UNITE GAME_HUB (/yanjiu): 5 ordinary AdSense pages + local tools.js."
    new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    new_bytes = new_text.replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / "pokemon-unite").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_unite.py (2026-12-22)."
                if qs else "No FAQPage schema applied on this page (2026-12-22)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo = json.dumps(seo, ensure_ascii=False, indent=2) + "\n"
    new_seo_bytes = new_seo.replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'pokemon-unite').rglob('*.html')) "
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
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}builds/",
        f"{SITE}{BASE}held-items-tier-list/",
        f"{SITE}{BASE}emblems/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol
        pl.write_bytes(raw_pl + add_bytes)


def build():
    data = load_data()
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data)
    tl_html, tl_qs = build_tier_list(data)
    bl_html, bl_qs = build_builds_page(data)
    hi_html, hi_qs = build_held_items_page(data)
    em_html, em_qs = build_emblems_page(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("pokemon-unite/index.html", home_html, home_qs),
        ("pokemon-unite/tier-list/index.html", tl_html, tl_qs),
        ("pokemon-unite/builds/index.html", bl_html, bl_qs),
        ("pokemon-unite/held-items-tier-list/index.html", hi_html, hi_qs),
        ("pokemon-unite/emblems/index.html", em_html, em_qs),
        ("pokemon-unite/about/index.html", about_html, []),
        ("pokemon-unite/contact/index.html", contact_html, []),
        ("pokemon-unite/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        faq_map[rel] = qs

    # Pre-sync game-seo.json before write_html so updated FAQ question wording never trips edit_seo
    from game_seo import candidates as seo_candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    seo_eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))
    for rel, html, qs in outputs:
        cands = list(seo_candidates(html))
        valid_qs = [q for q in qs if q in cands]
        seo["pages"][rel] = {
            "questions": valid_qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_unite.py (2026-12-22)."
                if valid_qs else "No FAQPage schema applied on this page (2026-12-22)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", seo_eol).encode("utf-8")
    if new_seo_bytes != raw_seo:
        seo_file.write_bytes(new_seo_bytes)

    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "pokemon-unite"],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, "pokemon-unite")
    f404 = ROOT / "pokemon-unite/404.html"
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
    print(f"Built {len(outputs)} Pokémon UNITE pages and synced manifest/SEO/pages_list/integrations.")


if __name__ == "__main__":
    build()
