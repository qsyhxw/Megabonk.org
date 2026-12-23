"""Build the Dead Island 2 game hub, 5 data-driven guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, stdlib only):
- Slayers, builds, weapons & Revenants: data/dead-island-2-data.json
- Page manifest: data/dead-island-2-pages.json (synced dynamically from data + scripts/register_page.py)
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
BASE = "/dead-island-2/"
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
    return json.loads((ROOT / "data/dead-island-2-data.json").read_text(encoding="utf-8"))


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


def faq_section(faqs):
    items_html = []
    for item in faqs:
        q = item["q"]
        a = item["a"]
        link_html = ""
        if item.get("link_href") and item.get("link_label"):
            link_html = f'<div class="faq-link"><a href="{escape(item["link_href"])}">{escape(item["link_label"])} &rarr;</a></div>'
        items_html.append(
            f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p>{link_html}</div>'
        )
    return (
        '<section id="faq" aria-labelledby="faq-heading">'
        '<h2 id="faq-heading">Frequently Asked Questions</h2>'
        '<div class="faq-list">'
        + "".join(items_html)
        + "</div></section>"
    )


def img_tag(rel_path, alt="", eager=False, cls="", extra=""):
    w, h = image_dims(rel_path)
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{cls}"' if cls else ""
    extra_attr = f" {extra}" if extra else ""
    return f'<img src="{rel_path}" width="{w}" height="{h}" {loading} alt="{escape(alt, quote=True)}"{cls_attr}{extra_attr}>'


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
    theme_v = asset_hash("assets/dead-island-2/theme.css")
    hub_v = asset_hash("assets/dead-island-2/hub.css") if home else ""
    tools_v = asset_hash("assets/dead-island-2/tools.js") if tools else ""

    cls = "dead-island-2-theme guide-layout " + ("dead-island-2-hub" if home else "dead-island-2-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    extra_css = f'<link rel="stylesheet" href="/assets/dead-island-2/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/dead-island-2/tools.js?v={tools_v}"></script>' if tools else ""
    robots = '<meta name="robots" content="noindex, follow">' if error else '<meta name="robots" content="index, follow">'
    ad_tag = "" if (trust or error) else AD
    og_url = f"{SITE}{BASE}" if error else f"{SITE}{route}"
    canonical = f'<link rel="canonical" href="{og_url}">'

    html = (
        '<!DOCTYPE html>\n'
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
        f'<meta name="twitter:card" content="summary_large_image">\n'
        '<link rel="icon" href="/assets/dead-island-2/favicon.ico">\n'
        '<link rel="icon" type="image/svg+xml" href="/assets/dead-island-2/favicon.svg">\n'
        '<link rel="icon" type="image/png" sizes="64x64" href="/assets/dead-island-2/favicon-64.png">\n'
        '<link rel="apple-touch-icon" href="/assets/dead-island-2/apple-touch-icon.png">\n'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={shared_v}">\n'
        f'<link rel="stylesheet" href="/assets/dead-island-2/theme.css?v={theme_v}">{extra_css}\n'
        f"{ad_tag}\n"
        f"{extra_js}\n"
        f"{extra_ld}\n"
        "</head>\n"
        f'<body class="{cls}"{fmt_attr}>\n'
        '<a class="skip" href="#main">Skip to content</a>\n'
        '<header class="top">\n'
        '  <div class="wrap">\n'
        f'    <a class="brand" href="{BASE}">\n'
        '      <img src="/assets/dead-island-2/logo.svg" width="38" height="38" alt="">\n'
        '      <span><span class="brand-title">Dead Island 2 Guide</span><small>Megabonk.org &middot; Patch 6 &amp; 7</small></span>\n'
        "    </a>\n"
        '    <nav class="desktop-nav" aria-label="Dead Island 2 sections"></nav>\n'
        '    <details class="mobile-menu">\n'
        '      <summary aria-label="Open section menu">Menu</summary>\n'
        '      <nav class="mobile-links" aria-label="Dead Island 2 mobile sections"></nav>\n'
        "    </details>\n"
        "  </div>\n"
        "</header>\n"
        '<main id="main">\n'
        + (main_html if home else f'  <div class="wrap">\n{main_html}\n  </div>\n')
        + "</main>\n"
        '<footer class="site-footer"></footer>\n'
        "</body>\n"
        "</html>\n"
    )
    return clean_html(html)


def sync_manifest_counts(data):
    """Keep data/dead-island-2-pages.json titles and footer counts derived from dead-island-2-data.json."""
    slayers_n = len(data["slayers"])
    weapons_n = len(data["weapons"])
    rev_n = len(data["revenants"])
    manifest_fp = ROOT / "data/dead-island-2-pages.json"
    raw = manifest_fp.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    m = json.loads(raw.decode("utf-8"))

    m["footer"]["tagline"] = (
        f"Patch 6 NG+ & Patch 7 Slayer tier list with exact internal stats, all {slayers_n} skill-card builds, "
        f"{weapons_n} Legendary & DLC weapons, prologue stuck fixes, and all {rev_n} NG+ Revenant locations for Dead Island 2."
    )
    m["footer"]["version"] = f"Updated {data['updated_display']} · {data['patch']}"
    m["footer"]["columns"][0]["links"][0]["label"] = f"Character Tier List & Exact Stats (All {slayers_n})"
    m["footer"]["columns"][0]["links"][1]["label"] = f"Best Builds for All {slayers_n} Slayers (Base + NG+)"
    m["footer"]["columns"][0]["links"][2]["label"] = f"All {weapons_n} Legendary & DLC Weapons"
    m["footer"]["columns"][0]["links"][2]["href"] = "/dead-island-2/legendary-weapons/#weapon-table"
    m["footer"]["columns"][0]["links"][3]["label"] = "Crossplay, Co-op & Account Rewards"
    m["footer"]["columns"][1]["links"][2]["label"] = f"NG+ & All {rev_n} Revenant Locations"

    title_map = {
        "best-builds": f"Dead Island 2 Best Builds for All {slayers_n} Slayers (Patch 6 NG+)",
        "legendary-weapons": f"Dead Island 2 Legendary Weapons: All {weapons_n} Base & DLC Locations",
        "new-game-plus-revenants": f"Dead Island 2 NG+ & All {rev_n} Revenant Locations (Patch 6 Guide)",
    }
    for p in m.get("pages", []):
        if p["slug"] in title_map:
            p["title"] = title_map[p["slug"]]

    new_bytes = (json.dumps(m, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        manifest_fp.write_bytes(new_bytes)


def build_home(data):
    slayers = data["slayers"]
    weapons = data["weapons"]
    revenants = data["revenants"]
    base_legs = [w for w in weapons if w["source"] == "Base Game"]
    sola_legs = [w for w in weapons if w["source"] == "SoLA DLC"]
    haus_uniques = [w for w in weapons if w["source"] == "Haus DLC"]
    named_rev_drops = sum(1 for r in revenants if r["drop_type"] == "4-Perk Unique")
    s_slayers = [s for s in slayers if s["tier"] == "S"]

    horizon_bg = img_tag(
        "/assets/dead-island-2/promo/steam-la-800.webp",
        alt="",
        eager=True,
        cls="la-horizon-bg",
    )
    postcard_img = img_tag(
        "/assets/dead-island-2/promo/hero-di2-800.webp",
        alt="First-person melee swing against a Crusher zombie on sunny Venice Beach in Dead Island 2",
        eager=True,
    )

    slayer_deck_html = "".join(
        f'<a class="slayer-card" href="{BASE}best-builds/?slayer={s["id"]}#build-{s["id"]}">'
        f'<span class="slayer-tier tier-{s["tier"].lower()}">{escape(s["tier"])}</span>'
        f'{img_tag(s["icon"], alt="", eager=True)}'
        f'<strong>{escape(s["name"])}</strong>'
        f'<small>{escape(s["archetype"])}</small></a>'
        for s in slayers
    )

    feature_card = (
        f'<a class="feature-story" href="{BASE}character-tier-list/">'
        f'<div class="feature-story-media">{img_tag("/assets/dead-island-2/promo/steam-combat-800.webp", alt="", eager=True)}'
        f'<span class="feature-badge">Must Read Before Starting</span></div>'
        f'<div class="feature-story-body">'
        f'<strong>Character Tier List: All {len(slayers)} Slayers &amp; Internal Stats</strong>'
        f'<span>You cannot swap Slayers mid-save. Compare exact Lv30 HP, Stamina, Toughness, innate cards, and Campaign vs Patch 6 NG+ rankings.</span>'
        f'</div></a>'
    )
    side_cards = "".join(
        f'<a class="side-card" href="{href}">{img_tag(thumb, alt="", eager=True)}'
        f'<div class="side-card-body"><strong>{lbl}</strong><span>{sub}</span></div></a>'
        for href, thumb, lbl, sub in [
            (
                f"{BASE}push-on-to-the-other-survivors/",
                "/assets/dead-island-2/frames/flight-cabin-1-800.webp",
                "Stuck at Push On to the Other Survivors?",
                "Kick past the crashed plane trolley (F / R3 / RS) plus Bel-Air keys.",
            ),
            (
                f"{BASE}best-builds/",
                "/assets/dead-island-2/frames/bel-air-goat-pen-800.webp",
                f"Best Builds for All {len(slayers)} Slayers",
                "Legal Base campaign decks plus Patch 6 NG+ Lv31/33/35 bonus slots.",
            ),
        ]
    )
    strip_cards = "".join(
        f'<a class="strip-card" href="{href}">{img_tag(icon, alt="")}'
        f'<div><strong>{lbl}</strong><span>{sub}</span></div></a>'
        for href, icon, lbl, sub in [
            (
                f"{BASE}legendary-weapons/#weapon-table",
                weapons[0]["icon"],
                f"All {len(weapons)} Legendary &amp; DLC Weapons",
                f"{len(base_legs)} base, {len(sola_legs)} SoLA &amp; {len(haus_uniques)} Haus drops.",
            ),
            (
                f"{BASE}new-game-plus-revenants/",
                revenants[0]["icon"],
                f"NG+ &amp; All {len(revenants)} Revenants",
                f"All districts, {named_rev_drops} 4-perk drops &amp; Neighborhood Watch.",
            ),
            (
                f"{BASE}legendary-weapons/?source=Base+Game#weapon-table",
                weapons[5]["icon"],
                f"Filter {len(base_legs)} Base Legendaries",
                "Jump straight to base-campaign quests including Krakatoa.",
            ),
        ]
    )

    s_preview = "".join(
        f'<div class="preview-row">{img_tag(s["icon"], alt="")}'
        f'<div><strong>{escape(s["name"])} &mdash; S-Tier ({escape(s["archetype"])})</strong>'
        f'<small>Lv30 Peak HP {s["stats"]["peak_health_lv30"]} &middot; Stamina {s["stats"]["stamina"]} &middot; Toughness {s["stats"]["toughness"]} &middot; '
        f'<a href="{BASE}best-builds/?slayer={s["id"]}#build-{s["id"]}">Open {escape(s["name"])} Build &rarr;</a></small></div></div>'
        for s in s_slayers
    )

    top_weapons = [weapons[0], weapons[5], weapons[8]]
    w_preview = "".join(
        f'<div class="preview-row">{img_tag(w["icon"], alt="")}'
        f'<div><strong>{escape(w["name"])} ({escape(w["source"])})</strong>'
        f'<small>{escape(w["weapon_class"])} &middot; {escape(w["quest"])}</small></div></div>'
        for w in top_weapons
    )

    cp_rows = "".join(
        f'<tr><td data-label="Platform Pairing"><strong>{escape(r["pair"])}</strong></td>'
        f'<td data-label="Crossplay"><span class="badge {"badge-ok" if r["status"] == "Supported" else "badge-no"}">{escape(r["status"])}</span></td>'
        f'<td data-label="Requirements &amp; Limits">{escape(r["detail"])}</td></tr>'
        for r in data["crossplay_matrix"]
    )

    faqs = [
        {
            "q": "Who is the best character in Dead Island 2?",
            "a": "Dani and Ryan are the top S-tier Slayers across both first playthroughs and Patch 6 New Game Plus. Dani dominates crowds with explosive heavy attacks (Thunderstruck) and kill-streak healing (Bloodlust), while Ryan is the safest tank through Block counters and knockdown health recovery (Seesaw).",
            "link_href": f"{BASE}character-tier-list/",
            "link_label": f"Compare all {len(slayers)} Slayers and exact stats",
        },
        {
            "q": "How do you get past Push on to the other survivors in Dead Island 2?",
            "a": "Inside the dark crashed plane cabin during Flight of the Damned, look at the food trolley blocking the aisle and kick it out of the way: press F on PC, R3 on PlayStation, or RS on Xbox. Then switch on your flashlight and crouch past the lavatories to exit the wreckage.",
            "link_href": f"{BASE}push-on-to-the-other-survivors/",
            "link_label": "See full prologue and Bel-Air stuck fixes",
        },
        {
            "q": "Does Dead Island 2 have crossplay or cross-save?",
            "a": "Dead Island 2 supports PC cross-store co-op between Steam and Epic Games Store via Epic Online Services (random matchmaking works without linking an Epic account, while cross-store friend invites require linking an Epic account; saves do not auto-sync) plus same-family console cross-gen co-op (PS4 with PS5, Xbox One with Xbox Series X|S). It does not support PlayStation-to-Xbox play, console-to-PC play, or cross-save.",
        },
        {
            "q": "Are there active SHiFT codes or redeem codes for Dead Island 2?",
            "a": "No. Dead Island 2 does not use text-based SHiFT or promotional redeem codes. Bonus weapons and skins are claimed via official Deep Silver Account rewards (separate from older PROS campaign drops) and collected from safehouse traders, or through occasional Twitch Drops.",
        },
        {
            "q": "When does multiplayer co-op unlock in Dead Island 2?",
            "a": "Up to 3-player online co-op unlocks during the fourth main story mission, Call the Cavalry, right after you reach Emma Jaunt's Mansion in Bel-Air and prepare to head to the Halperin Hotel.",
        },
        {
            "q": "What order should I play Dead Island 2 DLC and New Game Plus?",
            "a": f"Play the base campaign first (Haus opens after The Chosen One, and SoLA opens upon reaching Beach Offensive via the Blue Crab fast-travel board), finish SoLA for The Ripper and Sawblade Launcher, move your best weapons out of the Storage Locker into your active inventory, and then start New Game Plus to hunt all {len(revenants)} Revenants.",
            "link_href": f"{BASE}new-game-plus-revenants/",
            "link_label": f"Read the NG+ & {len(revenants)} Revenants guide",
        },
    ]

    main_html = (
        '<section class="la-horizon">\n'
        f'  {horizon_bg}\n'
        '  <div class="wrap la-horizon-in">\n'
        '    <div class="la-horizon-copy">\n'
        f'      <p class="la-stamp-row"><span class="la-stamp">{escape(data["patch"])}</span><span class="la-stamp-meta">UNOFFICIAL FAN GUIDE &middot; UPDATED {data["updated_display"]}</span></p>\n'
        '      <h1>Dead Island 2 <span>Guide &amp; Wiki</span></h1>\n'
        '      <p class="la-lead">Pick your Slayer before locking your save, kick past the prologue plane trolley block, build legal Patch 6 NG+ skill decks, and track every Legendary &amp; Revenant drop across HELL-A.</p>\n'
        f'      <p class="la-platforms">{escape(data["platforms"])} &middot; {len(slayers)} Slayers &middot; {len(weapons)} Legendary/DLC Weapons &middot; {len(revenants)} NG+ Revenants</p>\n'
        '      <div class="la-cta-row">\n'
        f'        <a class="btn-primary" href="{BASE}character-tier-list/">Best Slayer Tier List</a>\n'
        f'        <a class="btn-secondary" href="{BASE}push-on-to-the-other-survivors/">Prologue Stuck Fix</a>\n'
        '      </div>\n'
        '    </div>\n'
        '    <div class="la-postcard">\n'
        '      <span class="la-postcard-tag">Postcard from HELL-A</span>\n'
        f'      {postcard_img}\n'
        '      <div class="la-postcard-foot"><span>Venice Beach &middot; Patch 6 NG+</span><span>No Mid-Save Swap</span></div>\n'
        '    </div>\n'
        '  </div>\n'
        '  <div class="la-horizon-stripe" aria-hidden="true"></div>\n'
        '</section>\n'
        '<section class="wrap slayer-deck-wrap" data-hub-entries aria-label="Pick your Slayer build">\n'
        '  <p class="slayer-deck-label">Pick Your Slayer &rarr; Jump Straight to Legal NG+ Skill Deck</p>\n'
        f'  <div class="slayer-deck">{slayer_deck_html}</div>\n'
        '</section>\n'
        '<div class="wrap">\n'
        '<section class="editorial-section" aria-label="Core Dead Island 2 guides">\n'
        '  <h2>Essential HELL-A Survival Guides</h2>\n'
        f'  <div class="editorial-board">{feature_card}<div class="side-stack">{side_cards}</div></div>\n'
        f'  <div class="bottom-strip">{strip_cards}</div>\n'
        '</section>\n'
        '<div class="preview-band">\n'
        '  <section class="preview-card">\n'
        "    <h2>Top S-Tier Slayers (Campaign &amp; NG+)</h2>\n"
        f'    <div class="preview-list">{s_preview}</div>\n'
        f'    <p><a href="{BASE}character-tier-list/">Compare all {len(slayers)} Slayers by internal stats &rarr;</a></p>\n'
        "  </section>\n"
        '  <section class="preview-card">\n'
        "    <h2>Priority Legendary Weapons</h2>\n"
        f'    <div class="preview-list">{w_preview}</div>\n'
        f'    <p><a href="{BASE}legendary-weapons/#weapon-table">Filter all {len(weapons)} base, Haus &amp; SoLA weapons &rarr;</a></p>\n'
        "  </section>\n"
        "</div>\n"
        '<section id="updates">\n'
        "  <h2>Current Game Status &amp; Patch 6 / Patch 7 Highlights</h2>\n"
        "  <ul>\n"
        f'    <li><strong>Patch 6 NG+ &amp; Patch 7 Stability:</strong> Patch 6 added <a href="{BASE}new-game-plus-revenants/">New Game Plus</a> with 3 extra skill slots (Lv31/33/35), a raised level cap, {len(revenants)} Revenant mini-bosses ({named_rev_drops} dropping named 4-perk Superior gear), and the 3-player Neighborhood Watch roguelike horde mode; Patch 7 (Dec 10, 2024) followed with crash, quest, and Neighborhood Watch fixes.</li>\n'
        f'    <li><strong>New Player Entry Point:</strong> You cannot change your Slayer mid-save. Check our <a href="{BASE}character-tier-list/">Slayer Tier List</a> first, and if the plane crash aisle blocks you five minutes in, see the <a href="{BASE}push-on-to-the-other-survivors/">Push On to the Other Survivors fix</a>.</li>\n'
        f'    <li><strong>Storefront &amp; Editions:</strong> Available on <a href="{data["steam_url"]}" target="_blank" rel="noopener noreferrer">Steam</a>, Epic Games Store, PlayStation, and Xbox Game Pass; Denuvo was removed on PC in October 2025.</li>\n'
        "  </ul>\n"
        "</section>\n"
        '<section id="crossplay">\n'
        "  <h2>Crossplay, Co-op Unlock &amp; Account Rewards</h2>\n"
        '  <p class="prose">Online co-op supports up to 3 players and unlocks during the fourth main story mission, <strong>Call the Cavalry</strong>, once you arrive at Emma Jaunt\'s Mansion in Bel-Air. On PC, Steam and Epic Games Store players can join random matchmaking via Epic Online Services without linking an Epic account, while cross-store friend invites require linking an Epic Games account. Dead Island 2 has <strong>no text-based SHiFT or redeem codes</strong>; bonus cosmetics and weapons are claimed through official <a href="https://www.deepsilver.com/games/dead-island-2/news/deep-silver-account-reward-list-dead-island-2" target="_blank" rel="noopener noreferrer">Deep Silver Account rewards</a> (separate from older PROS campaign drops) and collected from safehouse traders.</p>\n'
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Platform Pairing</th><th>Crossplay</th><th>Requirements &amp; Limits</th></tr></thead><tbody>'
        + cp_rows
        + "</tbody></table></div>\n"
        "</section>\n"
        + faq_section(faqs)
        + "\n</div>\n"
    )

    title = "Dead Island 2 Guide & Wiki: Tier List, Builds & Weapons"
    desc = f"Dead Island 2 Patch 6 NG+ & Patch 7 guide: all {len(slayers)} Slayers ranked, legal NG+ builds, all {len(weapons)} Legendary & DLC weapons, prologue trolley fix, and {len(revenants)} Revenants."
    return shell(BASE, title, desc, main_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", fmt="hub", home=True), [f["q"] for f in faqs]


def build_tier_list(data):
    slayers = data["slayers"]
    tiers = [("S", "tier-s"), ("A", "tier-a"), ("B", "tier-b")]
    grid_rows = []
    for t_key, t_cls in tiers:
        chips = "".join(
            f'<a class="tier-chip" href="#slayer-{s["id"]}">{img_tag(s["icon"], alt="")}'
            f'<span>{escape(s["name"])}<small>{escape(s["archetype"])}</small></span></a>'
            for s in slayers
            if s["tier"] == t_key
        )
        grid_rows.append(
            f'<div class="tier-row {t_cls}"><div class="tier-label">{t_key}</div><div class="tier-chips">{chips}</div></div>'
        )

    table_rows = []
    for s in slayers:
        st = s["stats"]
        badge_cls = f"badge-{s['tier'].lower()}"
        roles = "|".join(s["role_tags"])
        innates = f'{s["innate_skills"][0]["name"]} + {s["innate_skills"][1]["name"]}'
        table_rows.append(
            f'<tr id="slayer-{s["id"]}" data-item="1" data-rank="{s["rank"]}" data-name="{escape(s["name"])}" '
            f'data-tier="{s["tier"]}" data-role="{roles}" '
            f'data-health="{st["peak_health_lv30"]}" data-toughness="{st["toughness"]}" '
            f'data-resilience="{st["resilience"]}" data-agility="{st["agility"]}" '
            f'data-stamina="{st["stamina"]}" data-crit="{st["critical_damage"]}">'
            f'<td data-label="Slayer"><div class="entity-cell">{img_tag(s["icon"], alt="")}<div><a href="#profile-{s["id"]}"><strong>{escape(s["name"])}</strong></a><br><small>{escape(s["archetype"])}</small></div></div></td>'
            f'<td data-label="Tier"><span class="badge {badge_cls}">{s["tier"]}-Tier</span></td>'
            f'<td data-label="Peak HP (Lv1 / Lv30)">{st["peak_health_lv1"]} / {st["peak_health_lv30"]}</td>'
            f'<td data-label="HP Recovery">{st["health_recovery"]}</td>'
            f'<td data-label="Toughness">{st["toughness"]}</td>'
            f'<td data-label="Resilience">{st["resilience"]}</td>'
            f'<td data-label="Agility">{st["agility"]}</td>'
            f'<td data-label="Stamina">{st["stamina"]}</td>'
            f'<td data-label="Crit Damage">{st["critical_damage"]}</td>'
            f'<td data-label="Innate Skills">{escape(innates)}</td>'
            "</tr>"
        )

    profiles = []
    for s in slayers:
        badge_cls = f"badge-{s['tier'].lower()}"
        skills_li = "".join(
            f'<li><strong>{escape(sk["name"])}:</strong> {escape(sk["effect"])}</li>'
            for sk in s["innate_skills"]
        )
        profiles.append(
            f'<article class="info-card" id="profile-{s["id"]}">'
            f'<div class="info-card-head">{img_tag(s["icon"], alt="")}'
            f'<div><h3>{escape(s["name"])} <span class="badge {badge_cls}">{s["tier"]}-Tier</span></h3>'
            f'<small>{escape(s["archetype"])} &middot; Best Defense: {escape(s["build"]["defensive_style"])}</small></div></div>'
            f'<p>{escape(s["verdict"])}</p>'
            f'<ul>{skills_li}</ul>'
            f'<p><strong>Main Trade-off:</strong> {escape(s["tradeoff"])}</p>'
            f'<p><a href="{BASE}best-builds/?slayer={s["id"]}#build-{s["id"]}">Open {escape(s["name"])} Patch 6 NG+ Build &rarr;</a></p>'
            "</article>"
        )

    faqs = [
        {
            "q": "Can you change your character later in Dead Island 2?",
            "a": "No. Once you pick a Slayer on the plane at the start of a save slot, that character is locked for the entire campaign and New Game Plus on that save. Switching to another Slayer requires starting a separate save slot.",
        },
        {
            "q": "Who is the best solo Slayer for Patch 6 New Game Plus?",
            "a": "Dani and Ryan are the strongest solo NG+ choices. Dani clears dense packs with Thunderstruck explosions and Bloodlust healing, while Ryan neutralizes high NG+ damage with 120 Toughness, Block counters, and Seesaw knockdown healing.",
        },
        {
            "q": "Why are Bruno and Amy ranked B-Tier despite high Critical Damage?",
            "a": "Bruno (2,400 Lv30 Peak Health) and Amy (2,700 Lv30 Peak Health, 80 Toughness) have the lowest survivability pools. In late-game arenas and NG+ Revenant fights, swarms leave little room for isolated targets or uninterrupted backstabs, making them far less forgiving solo.",
        },
        {
            "q": "Do Dead Island 2 Slayers share different skill cards?",
            "a": "Each Slayer has two permanent Innate Skill Cards that cannot be swapped. Almost all remaining Ability, Survivor, Slayer, and Numen cards are shared across the roster, with only a few Slayer-specific synergy cards.",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Character Tier List", f"{BASE}character-tier-list/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Character Tier List</span></nav>\n'
        '<div class="page-head">\n'
        "  <h1>Dead Island 2 Character Tier List: Best Slayer &amp; Exact Stats</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {escape(data["patch"])} &middot; Editorial Synthesis of Campaign &amp; NG+ Rankings</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        "  <p><strong>Pick Dani</strong> for explosive crowd-clearing offense or <strong>Ryan</strong> for unkillable Block-counter survivability. Rankings below synthesize campaign and Patch 6 NG+ community picks into an editorial tier list—you cannot change Slayers mid-save, so picking an S-tier or A-tier fighter upfront pays off in endgame.</p>\n"
        "</div>\n"
        f'<div class="tier-grid" aria-label="Slayer Tier List">{"".join(grid_rows)}</div>\n'
        f'<nav class="toc-bar" aria-label="On this page"><a href="#goals">Best by Goal</a><a href="#stats-table">Internal Stats</a><a href="#slayer-profiles">All {len(slayers)} Breakdowns</a><a href="#faq">FAQ</a></nav>\n'
        '<section id="goals">\n'
        "  <h2>Best Slayer by Playstyle Goal</h2>\n"
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Player Goal</th><th>Best Pick</th><th>Why It Wins</th><th>Main Trade-off</th></tr></thead><tbody>\n'
        '    <tr><td data-label="Player Goal"><strong>Best Overall &amp; Fast Clear</strong></td><td data-label="Best Pick">Dani (S)</td><td data-label="Why It Wins">Max Stamina (120) + Thunderstruck heavy-attack explosions + Bloodlust kill healing.</td><td data-label="Main Trade-off">Lowest passive Health Recovery (80).</td></tr>\n'
        '    <tr><td data-label="Player Goal"><strong>Safest Solo &amp; NG+ Tank</strong></td><td data-label="Best Pick">Ryan (S)</td><td data-label="Why It Wins">Max Toughness (120) + Retaliation/Seesaw infinite block-knockdown heal loop.</td><td data-label="Main Trade-off">Lowest Agility (80) reduces sprint kiting.</td></tr>\n'
        '    <tr><td data-label="Player Goal"><strong>Highest HP &amp; Single-Target DPS</strong></td><td data-label="Best Pick">Jacob (A)</td><td data-label="Why It Wins">Highest Lv30 Peak Health (3,600) + stacking Feral damage on fast weapons.</td><td data-label="Main Trade-off">Lowest elemental Resilience (80).</td></tr>\n'
        '    <tr><td data-label="Player Goal"><strong>Hazard &amp; Co-op Bruiser</strong></td><td data-label="Best Pick">Carla (A)</td><td data-label="Why It Wins">Max Resilience (120) + Mosh Pit bonus when surrounded by swarms.</td><td data-label="Main Trade-off">Lowest Critical Damage (80).</td></tr>\n'
        '    <tr><td data-label="Player Goal"><strong>Co-op Crit Specialist</strong></td><td data-label="Best Pick">Bruno (B)</td><td data-label="Why It Wins">Highest Critical Damage (120) + Backstab burst when teammates hold aggro.</td><td data-label="Main Trade-off">Lowest Peak Health (2,400 at Lv30).</td></tr>\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="stats-table">\n'
        f"  <h2>All {len(slayers)} Slayers Internal Stats Comparison</h2>\n"
        f'  <p class="prose">Dead Island 2\'s character select screen shows 1-to-5 bar ratings. The filterable table below lists the community-compiled internal stat values for all {len(slayers)} Slayers so you can sort exact health pools, stamina, toughness, resilience, and crit scaling.</p>\n'
        '  <div class="tool-bar filter-bar" data-filter-tool data-table="slayer-stats-table">\n'
        '    <div class="tool-field"><label for="slayer-q">Search Slayer or Skill</label><input id="slayer-q" type="search" data-filter="search" placeholder="e.g. Dani, Bloodlust, Tank..."></div>\n'
        '    <div class="tool-field"><label for="slayer-tier">Tier</label><select id="slayer-tier" data-filter="tier"><option value="">All Tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>\n'
        '    <div class="tool-field"><label for="slayer-role">Best Mode</label><select id="slayer-role" data-filter="role"><option value="">All Modes</option><option value="beginner">Beginner Friendly</option><option value="solo">Solo</option><option value="ngplus">NG+ Ready</option><option value="coop">Co-op</option></select></div>\n'
        '    <div class="tool-field"><label for="slayer-sort">Sort By</label><select id="slayer-sort" data-sort data-default="rank"><option value="rank">Tier Rank</option><option value="health">Peak Health (High to Low)</option><option value="toughness">Toughness (High to Low)</option><option value="resilience">Resilience (High to Low)</option><option value="stamina">Stamina (High to Low)</option><option value="agility">Agility (High to Low)</option><option value="crit">Critical Damage (High to Low)</option></select></div>\n'
        '    <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'    <p class="tool-count" data-count data-noun="Slayers" aria-live="polite" style="flex-basis:100%;">Showing {len(slayers)} of {len(slayers)} Slayers</p>\n'
        "  </div>\n"
        '  <div class="table-wrap"><table id="slayer-stats-table" class="data-table"><thead><tr><th>Slayer</th><th>Tier</th><th>Peak HP (Lv1 / Lv30)</th><th>HP Rec.</th><th>Toughness</th><th>Resilience</th><th>Agility</th><th>Stamina</th><th>Crit Dmg</th><th>Innate Skills</th></tr></thead><tbody>'
        + "".join(table_rows)
        + f'<tr class="empty-row" hidden><td colspan="10">No Slayers match your current filter. Click Reset to show all {len(slayers)} Slayers.</td></tr></tbody></table></div>\n'
        "</section>\n"
        '<section id="slayer-profiles">\n'
        f"  <h2>All {len(slayers)} Slayer Rankings &amp; Innate Skills</h2>\n"
        f'  <div class="card-grid">{"".join(profiles)}</div>\n'
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = "Dead Island 2 Character Tier List: Best Slayer & Exact Stats"
    desc = f"All {len(slayers)} Dead Island 2 Slayers ranked for Patch 6 NG+ with community-verified internal stats, innate skill breakdowns, and solo vs co-op picks."
    return shell(f"{BASE}character-tier-list/", title, desc, main_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", fmt="tier", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_best_builds(data):
    slayers = data["slayers"]
    weapons_by_id = {w["id"]: w for w in data["weapons"]}

    tabs_html = "".join(
        f'<button type="button" class="slayer-tab" data-slayer-tab="{s["id"]}" aria-pressed="{"true" if idx == 0 else "false"}">'
        f'{img_tag(s["icon"], alt="")}<span>{escape(s["name"])} ({s["tier"]})</span></button>'
        for idx, s in enumerate(slayers)
    )

    def render_loadout(s, is_panel=False, hidden=False):
        b = s["build"]
        badge_cls = f"badge-{s['tier'].lower()}"
        w_chips = "".join(
            f'<a class="weapon-chip" href="{BASE}legendary-weapons/#weapon-{wid}">'
            f'{img_tag(weapons_by_id[wid]["icon"], alt="")}<span>{escape(weapons_by_id[wid]["name"])}</span></a>'
            for wid in b["recommended_weapons"]
            if wid in weapons_by_id
        )
        attr = f' data-slayer-panel="{s["id"]}"' if is_panel else f' id="build-{s["id"]}"'
        hid = " hidden" if hidden else ""
        return (
            f'<div class="loadout"{attr}{hid}>'
            f'<div class="loadout-head">{img_tag(s["icon"], alt="", eager=(is_panel and not hidden))}'
            f'<div><h3>{escape(s["name"])} &mdash; {escape(b["title"])} <span class="badge {badge_cls}">{s["tier"]}-Tier</span></h3>'
            f'<p style="margin:4px 0 0;">{escape(b["summary"])}</p></div></div>'
            '<div class="loadout-grid">'
            f'<div class="card-box"><h4>Abilities (All 5 Sub-Slots &middot; {escape(b["defensive_style"])})</h4><ul>'
            + "".join(f"<li>{escape(x)}</li>" for x in b["abilities"])
            + "</ul></div>"
            '<div class="card-box"><h4>Survivor Cards (Base 4)</h4><ul>'
            + "".join(f"<li>{escape(x)}</li>" for x in b["survivor_cards"])
            + "</ul></div>"
            '<div class="card-box"><h4>Slayer Cards (Base 4)</h4><ul>'
            + "".join(f"<li>{escape(x)}</li>" for x in b["slayer_cards"])
            + "</ul></div>"
            '<div class="card-box"><h4>Numen (Base 2) &amp; NG+ Extra 3 Slots</h4><ul>'
            + "".join(f"<li><strong>Numen:</strong> {escape(x)}</li>" for x in b["numen_cards"])
            + "".join(f"<li><strong>NG+:</strong> {escape(x)}</li>" for x in b["ngplus_extra_slots"])
            + "</ul></div>"
            "</div>"
            f'<p style="margin:12px 0 6px;"><strong>Recommended Weapon Mods:</strong> {escape(b["weapon_mods"])}</p>'
            f'<div class="weapon-strip">{w_chips}</div>'
            "</div>"
        )

    top_panels = "".join(
        render_loadout(s, is_panel=True, hidden=(idx != 0))
        for idx, s in enumerate(slayers)
    )
    full_sections = "".join(render_loadout(s, is_panel=False, hidden=False) for s in slayers)

    faqs = [
        {
            "q": "What are the best universal Skill Cards for Dead Island 2 NG+?",
            "a": "The Limb Reaper (health on maim), Safety First (health on timed Dodge or Block), No Mercy (bonus damage against status-afflicted zombies), and Born Survivor (prevents lethal hits using Fury) fit almost every Slayer in Patch 6 New Game Plus.",
        },
        {
            "q": "How many extra Skill Card slots does Patch 6 New Game Plus add?",
            "a": "Patch 6 New Game Plus unlocks three additional Skill Card slots as you level past 30: one Survivor slot at Level 31, one Slayer slot at Level 33, and one Numen slot at Level 35.",
        },
        {
            "q": "Should you use Block or Dodge in Dead Island 2?",
            "a": "Use Block on Ryan and Carla to trigger Retaliation force spikes and safely absorb multi-hit flurries. Use Dodge on Dani, Jacob, Bruno, and Amy to stay mobile, circle behind Apex zombies, and activate agility or stamina cards.",
        },
        {
            "q": "Can you respec your Skill Deck anytime?",
            "a": "Yes. Every Ability, Survivor, Slayer, and Numen card can be swapped freely from your menu at no cost, so you can adjust elemental resistance or single-target boss cards before fighting Revenants.",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Best Builds", f"{BASE}best-builds/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Best Builds</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>Dead Island 2 Best Builds for All {len(slayers)} Slayers (Patch 6 NG+)</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {escape(data["patch"])} (Base Deck + Lv31/33/35 NG+ Slots)</p>\n'
        "</div>\n"
        '<div data-build-switcher>\n'
        f'  <div class="slayer-tabs filter-bar" role="group" aria-label="Select Slayer build">{tabs_html}</div>\n'
        f"  {top_panels}\n"
        "</div>\n"
        f'<nav class="toc-bar" aria-label="On this page"><a href="#universal-cards">Universal NG+ Cards</a><a href="#all-slayer-decks">All {len(slayers)} Slayer Decks</a><a href="#mistakes">Common Mistakes</a><a href="#faq">FAQ</a></nav>\n'
        '<section id="universal-cards">\n'
        "  <h2>Universal Meta Skill Cards &amp; Weapon Pairings</h2>\n"
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Card</th><th>Slot</th><th>Why It Scales in Patch 6 NG+</th><th>Alternative</th></tr></thead><tbody>\n'
        '    <tr><td data-label="Card"><strong>The Limb Reaper</strong></td><td data-label="Slot">Slayer</td><td data-label="Why It Scales">Restores health every time you maim a limb; pairs directly with Maiming weapons.</td><td data-label="Alternative">Cull the Weak (damage vs injured targets)</td></tr>\n'
        '    <tr><td data-label="Card"><strong>Safety First</strong></td><td data-label="Slot">Survivor</td><td data-label="Why It Scales">Regenerates health on timed Blocks or Dodges without spending med kits.</td><td data-label="Alternative">Safe Space (shockwave on med kit)</td></tr>\n'
        '    <tr><td data-label="Card"><strong>No Mercy</strong></td><td data-label="Slot">Slayer</td><td data-label="Why It Scales">Large damage boost against any zombie suffering Bleed, Fire, Shock, or Caustic.</td><td data-label="Alternative">Janus Rage (damage while Fury charges)</td></tr>\n'
        '    <tr><td data-label="Card"><strong>Born Survivor</strong></td><td data-label="Slot">Numen</td><td data-label="Why It Scales">Saves you from lethal NG+ Revenant spikes by entering Fury instead of dying.</td><td data-label="Alternative">Corpse Blossom (status death explosions)</td></tr>\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="all-slayer-decks">\n'
        f"  <h2>Complete Skill Card Decks for All {len(slayers)} Slayers</h2>\n"
        '  <p class="prose">Every loadout below respects Dead Island 2\'s five mutually exclusive Ability sub-slots (Defense, Jump Kick, Special Attack, Fury, and Fury Special Attack) and maps the three NG+ slots directly to Lv31 Survivor, Lv33 Slayer, and Lv35 Numen.</p>\n'
        f"  {full_sections}\n"
        "</section>\n"
        '<section id="mistakes">\n'
        "  <h2>Common Dead Island 2 Build Mistakes</h2>\n"
        "  <ul>\n"
        "    <li><strong>Stacking only one element:</strong> Several Apex variants and NG+ Revenants (such as The Maw being bleed-immune and Firestorm Slobbers resisting fire) force you to carry at least two distinct damage mods across your weapon wheel.</li>\n"
        "    <li><strong>Leaving Legendary weapons in your Storage Locker before NG+:</strong> Only weapons carried in your active inventory carry over into New Game Plus—withdraw your maxed <a href=\"/dead-island-2/legendary-weapons/\">Legendary weapons</a> into your backpack before starting NG+.</li>\n"
        "    <li><strong>Slotting ability-dependent passives without the matching Ability:</strong> Quake only triggers with Ground Pound equipped; if you swap to Dash Strike, replace Quake with Short Fuse or Ravenous.</li>\n"
        "  </ul>\n"
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = f"Dead Island 2 Best Builds for All {len(slayers)} Slayers (Patch 6 NG+)"
    desc = f"Legal Dead Island 2 skill card builds for all {len(slayers)} Slayers with Patch 6 NG+ Lv31/33/35 extra skill slots and Legendary weapon pairings."
    return shell(f"{BASE}best-builds/", title, desc, main_html, "/assets/dead-island-2/promo/steam-combat-800.webp", fmt="build", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_legendary_weapons(data):
    weapons = data["weapons"]
    base_count = sum(1 for w in weapons if w["source"] == "Base Game")
    sola_count = sum(1 for w in weapons if w["source"] == "SoLA DLC")
    haus_count = sum(1 for w in weapons if w["source"] == "Haus DLC")

    rows = []
    for idx, w in enumerate(weapons, 1):
        rows.append(
            f'<tr id="weapon-{w["id"]}" data-item="1" data-rank="{idx}" data-name="{escape(w["name"])}" '
            f'data-source="{escape(w["source"])}" data-category="{escape(w["category"])}" data-stage="{escape(w["unlock_stage"])}">'
            f'<td data-label="Weapon"><div class="entity-cell">{img_tag(w["icon"], alt="", eager=(idx <= 2))}<div><a href="#detail-{w["id"]}"><strong>{escape(w["name"])}</strong></a><br><small>{escape(w["weapon_class"])}</small></div></div></td>'
            f'<td data-label="Source"><strong>{escape(w["source"])}</strong><br><small>{escape(w["rarity"])}</small></td>'
            f'<td data-label="Type">{escape(w["category"])}</td>'
            f'<td data-label="Quest &amp; Zone">{escape(w["quest"])}<br><small>{escape(w["zone"])}</small></td>'
            f'<td data-label="Unlock Stage">{escape(w["unlock_stage"])}</td>'
            f'<td data-label="Fixed Mod &amp; Perks"><strong>{escape(w["fixed_mod"])}</strong><br><small>{escape(w["fixed_perks"])}</small></td>'
            f'<td data-label="Best Slayers">{escape(w["best_for"])}</td>'
            "</tr>"
        )

    cards = "".join(
        f'<article class="info-card" id="detail-{w["id"]}">'
        f'<div class="info-card-head">{img_tag(w["icon"], alt="")}'
        f'<div><h3>{escape(w["name"])}</h3><small>{escape(w["source"])} &middot; {escape(w["rarity"])} &middot; {escape(w["weapon_class"])} &middot; {escape(w["zone"])}</small></div></div>'
        f'<p><strong>How to Unlock ({escape(w["quest"])}):</strong> {escape(w["how_to_get"])}</p>'
        f'<p><strong>Fixed Mod &amp; Perks:</strong> {escape(w["fixed_mod"])} &mdash; {escape(w["fixed_perks"])}</p>'
        "</article>"
        for w in weapons
    )

    faqs = [
        {
            "q": "How many Legendary weapons are in Dead Island 2?",
            "a": f"Dead Island 2 has {base_count} base-game Legendary weapons plus {sola_count} SoLA DLC Legendary weapons (The Ripper and Sawblade Launcher), alongside {haus_count} named Haus DLC Unique (Superior-rarity) weapons ({len(weapons)} tracked here in total). Patch 6 NG+ also adds named 4-perk Superior weapons dropped by Revenants.",
        },
        {
            "q": "Which quest gives Krakatoa in Dead Island 2?",
            "a": "Krakatoa is rewarded by completing the post-game Missing Persons Lost & Found quest Missing: Steve, picked up from the Serling Hotel board on Ocean Avenue. The Clean and Snatch awards a different Superior Electrocutor sword, not Krakatoa.",
        },
        {
            "q": "Can you get Legendary weapons before finishing the main story?",
            "a": "Most base-game Legendaries unlock only after completing Hollywood Ending. Exceptions available earlier include Bodycount ([REDACTED] at Venice Beach), Blood Rage (Fool's Gold on Santa Monica Pier after Boardwalking Dead), plus Haus (after The Chosen One) and SoLA (upon reaching Beach Offensive via the Blue Crab fast-travel board) expansion weapons.",
        },
        {
            "q": "Do Legendary weapons carry over into Patch 6 New Game Plus?",
            "a": "Only weapons in your Slayer's active inventory carry over into New Game Plus with their installed mods and perks. Per Deep Silver's Patch 6 FAQ, weapons left in the Storage Locker do not carry over—withdraw any Legendary weapons you want into your inventory before launching NG+.",
            "link_href": f"{BASE}new-game-plus-revenants/",
            "link_label": "See full NG+ carry-over rules and Revenant drops",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Legendary Weapons", f"{BASE}legendary-weapons/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Legendary Weapons</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>Dead Island 2 Legendary Weapons: All {len(weapons)} Base &amp; DLC Locations</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {base_count} Base Legendaries + {sola_count} SoLA Legendaries + {haus_count} Haus Uniques</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        f"  <p>Legendary and DLC unique weapons never drop as random loot; each one is tied to a specific finale, side quest, Lost &amp; Found trail, or DLC vendor. Filter all {len(weapons)} weapons ({base_count} base Legendaries, {sola_count} SoLA Legendaries, and {haus_count} Haus Superior uniques) below.</p>\n"
        "</div>\n"
        '<div class="tool-bar filter-bar" data-filter-tool data-table="weapon-table">\n'
        '  <div class="tool-field"><label for="w-q">Search Weapon, Quest or Zone</label><input id="w-q" type="search" data-filter="search" placeholder="e.g. Krakatoa, Bodycount, Pier..."></div>\n'
        '  <div class="tool-field"><label for="w-src">Source</label><select id="w-src" data-filter="source"><option value="">All Sources</option><option value="Base Game">Base Game</option><option value="SoLA DLC">SoLA DLC</option><option value="Haus DLC">Haus DLC</option></select></div>\n'
        '  <div class="tool-field"><label for="w-cat">Category</label><select id="w-cat" data-filter="category"><option value="">Melee &amp; Ranged</option><option value="Melee">Melee</option><option value="Ranged">Ranged</option></select></div>\n'
        '  <div class="tool-field"><label for="w-sort">Sort By</label><select id="w-sort" data-sort data-default="rank"><option value="rank">Default Order</option><option value="name">Name (A-Z)</option></select></div>\n'
        '  <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'  <p class="tool-count" data-count data-noun="weapons" aria-live="polite" style="flex-basis:100%;">Showing {len(weapons)} of {len(weapons)} weapons</p>\n'
        "</div>\n"
        '<div class="table-wrap"><table id="weapon-table" class="data-table"><thead><tr><th>Weapon</th><th>Source</th><th>Type</th><th>Quest &amp; Zone</th><th>Unlock Stage</th><th>Fixed Mod &amp; Perks</th><th>Best Slayers</th></tr></thead><tbody>'
        + "".join(rows)
        + '<tr class="empty-row" hidden><td colspan="7">No weapons match your filter. Click Reset to view all entries.</td></tr></tbody></table></div>\n'
        '<section id="weapon-details">\n'
        f"  <h2>Step-by-Step Unlock Locations (All {len(weapons)} Weapons)</h2>\n"
        f'  <div class="card-grid">{cards}</div>\n'
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = f"Dead Island 2 Legendary Weapons: All {len(weapons)} Base & DLC Locations"
    desc = f"Filterable database of all {base_count} base-game Legendaries, {sola_count} SoLA Legendaries, and {haus_count} Haus unique weapons in Dead Island 2 with exact quests and fixed perks."
    return shell(f"{BASE}legendary-weapons/", title, desc, main_html, "/assets/dead-island-2/promo/steam-la-800.webp", fmt="database", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_prologue_fix(data):
    faqs = [
        {
            "q": "How do you move the food cart during Push on to the other survivors?",
            "a": "Aim directly at the metal cabin food trolley blocking the dark plane aisle and press the Kick button: F on PC, R3 (click right stick) on PlayStation, or RS (click right stick) on Xbox. Attacking or jumping will not move it.",
        },
        {
            "q": "Where do you get Fuses in Bel-Air in Dead Island 2?",
            "a": "Fuses do not spawn as free ground loot. Buy them for $1,500 each from Carlos, the trader inside Emma Jaunt's Mansion in Bel-Air (or any other safehouse trader). You can carry up to 3 Fuses at once.",
        },
        {
            "q": "Why isn't Crystal the Lawyer spawning for Curtis' Safe Key?",
            "a": "Crystal the Lawyer is a Screamer variant who does not spawn during your first visit to Bel-Air. Complete Curtis' side quest The Death of the Party and advance the main story past the Screamer introduction (around the main quest Justifiable Zombicide / Venice Beach progression), then check the backyard guesthouse area behind Curtis Sinclair's mansion.",
        },
        {
            "q": "How do you get inside the locked master bedroom for the GOAT Pen Master Key?",
            "a": "Climb onto the GOAT Pen roof terrace during the Creature Comforts side quest, go to the southeast corner of the roof, drop down onto the lower master bedroom balcony, smash the glass windows, and grab the keys beside the bed.",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Push On to the Other Survivors", f"{BASE}push-on-to-the-other-survivors/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Push On to the Other Survivors</span></nav>\n'
        '<div class="page-head">\n'
        "  <h1>Dead Island 2 Push On to the Other Survivors: Plane Trolley &amp; Early Stuck Fixes</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; Flight of the Damned &amp; Bel-Air</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        '  <p><strong>Direct Fix:</strong> Walk up to the metal cabin food trolley blocking the dark plane aisle and <strong>Kick</strong> it out of the way. Punching, crouching, and jumping will not clear it.</p>\n'
        '  <div class="key-strip">\n'
        '    <div class="key-pill"><strong>PC: Press F</strong><span>Default Kick key</span></div>\n'
        '    <div class="key-pill"><strong>PlayStation: Press R3</strong><span>Click Right Stick</span></div>\n'
        '    <div class="key-pill"><strong>Xbox: Press RS</strong><span>Click Right Stick</span></div>\n'
        "  </div>\n"
        "</div>\n"
        '<figure class="shot">'
        + img_tag(
            "/assets/dead-island-2/frames/flight-cabin-1-800.webp",
            alt="Dark crashed airplane cabin interior and movement prompt at the start of Flight of the Damned in Dead Island 2",
            eager=True,
        )
        + '</figure>\n'
        '<p class="prose" style="font-size:0.86rem;color:var(--ink-soft);margin-top:-10px;">Cabin environment reference at the start of Flight of the Damned: move forward down this darkened aisle until the metal cabin food trolley blocks your path, then Kick (F / R3 / RS) to knock it aside.</p>\n'
        '<nav class="toc-bar" aria-label="On this page"><a href="#trolley-steps">Plane Wreckage Steps</a><a href="#bel-air-keys">Bel-Air Keys &amp; Fuses</a><a href="#faq">FAQ</a></nav>\n'
        '<section id="trolley-steps">\n'
        "  <h2>Step-by-Step: Escaping the Plane in Flight of the Damned</h2>\n"
        "  <ol>\n"
        "    <li><strong>Heal and move forward down the cabin:</strong> After pulling the rebar out and waking up inside the crashed plane, turn on your flashlight if the corridor is too dark (<code>T</code> on PC, <code>Up</code> on D-Pad for consoles).</li>\n"
        "    <li><strong>Kick the cabin food trolley:</strong> Stand directly in front of the metal drinks/food cart wedged across the aisle and tap <strong>F (PC)</strong>, <strong>R3 (PS4/PS5)</strong>, or <strong>RS (Xbox)</strong>. One kick blasts the cart clear of the hallway.</li>\n"
        "    <li><strong>Crouch past the lavatories:</strong> Immediately past the cleared trolley, crouch underneath the bent cabin frame beside the plane restrooms to squeeze out into the burning wreckage corridor.</li>\n"
        "    <li><strong>Push through the flames to the crash clearing:</strong> Follow the open wreckage breach toward the red flare smoke to reach the survivors outside and finish the opening sequence.</li>\n"
        "  </ol>\n"
        '<figure class="shot">'
        + img_tag(
            "/assets/dead-island-2/frames/flight-cabin-2-800.webp",
            alt="Burning airplane wreckage corridor with Find the other survivors objective in Flight of the Damned",
        )
        + '</figure>\n'
        '<figure class="shot">'
        + img_tag(
            "/assets/dead-island-2/frames/flight-cabin-4-800.webp",
            alt="Armed male survivor holding a pipe amidst red smoke outside the plane crash in Dead Island 2",
        )
        + '</figure>\n'
        "</section>\n"
        '<section id="bel-air-keys">\n'
        "  <h2>Next 3 Early Bel-Air Stuck Points (Fuses, GOAT Pen Key &amp; Curtis Safe)</h2>\n"
        '  <p class="prose">Right after leaving the plane crash and reaching Bel-Air, new players hit three frequent exploration roadblocks. Here are the exact solutions without wasted backtracking:</p>\n'
        "  <h3>1. Bel-Air Fuse Boxes (Emma's House &amp; Street Garages)</h3>\n"
        "  <ul>\n"
        "    <li><strong>Where to get Fuses:</strong> You cannot loot Fuses off the ground. Buy them for <strong>$1,500</strong> each from <strong>Carlos</strong> inside Emma Jaunt's Mansion (max 3 carried at once).</li>\n"
        "    <li><strong>When to open them:</strong> Wait until you reach level 6+ or need a weapon upgrade, then slot a Fuse into any locked red Fuse Box panel to crack open guaranteed rare weapon crates.</li>\n"
        "  </ul>\n"
        "  <h3>2. GOAT Pen Master Key (The GOAT Pen Mansion)</h3>\n"
        "  <ul>\n"
        "    <li><strong>Prerequisite:</strong> Active during Curtis Sinclair's side quest <strong>Creature Comforts</strong> in western Bel-Air on Alpine Drive.</li>\n"
        "    <li><strong>Exact Route:</strong> Climb up to the mansion's roof terrace, walk to the <strong>southeast corner</strong> overlooking the front yard, drop down onto the lower master-bedroom balcony, break the glass window (clear the alarm and zombies inside), and grab the <strong>Goat Pen Master Keys</strong> on the left side of the bed.</li>\n"
        "  </ul>\n"
        '<figure class="shot">'
        + img_tag(
            "/assets/dead-island-2/frames/bel-air-goat-pen-800.webp",
            alt="Exterior view of The GOAT Pen mansion in Bel-Air showing upper roof terrace and lower glass balconies",
        )
        + '</figure>\n'
        "  <h3>3. Curtis' Safe Key (Curtis' Valuables Safe)</h3>\n"
        "  <ul>\n"
        "    <li><strong>Why you cannot get it immediately:</strong> The key carrier is a Screamer zombie named <strong>Crystal the Lawyer</strong>. She will not spawn on your initial Bel-Air visit—first complete Curtis' side quest <strong>The Death of the Party</strong> and advance the main story past the Screamer enemy introduction (around the main quest <strong>Justifiable Zombicide</strong> and Venice Beach story progression).</li>\n"
        "    <li><strong>Exact Drop &amp; Safe:</strong> Return to Curtis Sinclair's backyard guesthouse area to defeat Crystal the Lawyer and loot <strong>Curtis' Safe Key</strong>, then unlock the wall safe beside the wine shelves inside Curtis' mansion for a Rare Tactical Heavy Revolver.</li>\n"
        "  </ul>\n"
        '<figure class="shot">'
        + img_tag(
            "/assets/dead-island-2/frames/curtis-safe-800.webp",
            alt="Curtis' Valuables Safe mounted on the brick wall beside the wine rack inside Curtis Sinclair's mansion",
        )
        + '</figure>\n'
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = "Dead Island 2 Push On to the Other Survivors: Trolley & Early Fixes"
    desc = "Stuck on Push on to the other survivors in Dead Island 2? Kick the plane food trolley (F / R3 / RS), plus fixes for Bel-Air Fuses, GOAT Pen Master Key, and Curtis' Safe Key."
    return shell(f"{BASE}push-on-to-the-other-survivors/", title, desc, main_html, "/assets/dead-island-2/frames/flight-cabin-2-800.webp", fmt="location", tools=False, extra_ld=bc), [f["q"] for f in faqs]


def build_ngplus_revenants(data):
    revenants = data["revenants"]
    bobcats = data["bobcats"]
    named_rev_drops = sum(1 for r in revenants if r["drop_type"] == "4-Perk Unique")
    districts = sorted({r["district"] for r in revenants})
    district_opts = "".join(f'<option value="{escape(d)}">{escape(d)}</option>' for d in districts)

    rev_rows = []
    for r in revenants:
        rev_rows.append(
            f'<tr id="rev-{r["id"]}" data-item="1" data-order="{r["order"]}" data-rank="{r["order"]}" '
            f'data-name="{escape(r["name"])}" data-district="{escape(r["district"])}" data-droptype="{escape(r["drop_type"])}">'
            f'<td data-label="Revenant"><div class="entity-cell">{img_tag(r["icon"], alt="", eager=(r["order"] <= 2))}<div><strong>#{r["order"]} {escape(r["name"])}</strong><br><small>{escape(r["variant"])}</small></div></div></td>'
            f'<td data-label="District"><strong>{escape(r["district"])}</strong></td>'
            f'<td data-label="Spawn Location">{escape(r["location"])}</td>'
            f'<td data-label="Weapon Drop"><strong>{escape(r["drop"])}</strong></td>'
            f'<td data-label="Combat Tip">{escape(r["tip"])}</td>'
            "</tr>"
        )

    bob_rows = "".join(
        f'<tr><td data-label="Bobcat"><strong>{escape(b["name"])}</strong></td><td data-label="Class Role">{escape(b["role"])}</td><td data-label="Best Strength">{escape(b["specialty"])}</td></tr>'
        for b in bobcats
    )

    faqs = [
        {
            "q": "How do you start New Game Plus in Dead Island 2?",
            "a": "Complete the base campaign final mission (Hollywood Ending) on any Slayer. After the Patch 6 unlock prompt, export that Slayer into New Game Plus from the Slayers menu. Your original Standard save stays intact, but re-importing a Slayer later overwrites your existing NG+ progress for that character.",
        },
        {
            "q": "What carries over into Dead Island 2 New Game Plus?",
            "a": "Weapons currently held in your Slayer's active inventory (with installed mods and perks), Skill Cards, Curveballs, challenges, cash, and crafting resources carry over. Per Deep Silver's Patch 6 FAQ, weapons left in the Storage Locker, story keys, and journals do not carry over—take your best weapons out of the Storage Locker before starting NG+.",
        },
        {
            "q": "Do NG+ Revenants respawn if you miss one?",
            "a": "Revenants do not respawn once defeated in a New Game Plus playthrough, but any Revenant you have not killed yet remains waiting in its district until you hunt it down for the Shoulda Stayed Dead achievement.",
        },
        {
            "q": "What is Neighborhood Watch mode in Patch 6?",
            "a": "Neighborhood Watch is a separate roguelike-inspired 3-player co-op horde mode accessed from the Main Menu. You play as the Bobcats (Dez, Rav, and Bozzy) across a 5-day cycle of scavenging, trap setup, and a final VCLA frat house defense.",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("NG+ & Revenants", f"{BASE}new-game-plus-revenants/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>NG+ &amp; Revenants</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>Dead Island 2 NG+ &amp; All {len(revenants)} Revenant Locations (Patch 6 Guide)</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {escape(data["patch"])} Endgame Database</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        f"  <p>Patch 6 New Game Plus raises the level cap, adds 3 extra Skill Card slots (Lv31/33/35), and spawns <strong>{len(revenants)} non-respawning Revenant Apex bosses</strong> across Los Angeles ({named_rev_drops} drop named 4-perk Superior weapons; The Hellfire drops standard loot; defeat all {len(revenants)} for <em>Shoulda Stayed Dead</em>). <strong>Important:</strong> move desired weapons out of your Storage Locker into your active inventory before starting NG+.</p>\n"
        "</div>\n"
        '<div class="tool-bar filter-bar" data-filter-tool data-table="revenant-table">\n'
        '  <div class="tool-field"><label for="rev-q">Search Revenant, Drop or District</label><input id="rev-q" type="search" data-filter="search" placeholder="e.g. The Maw, Bloodletter, Pier..."></div>\n'
        f'  <div class="tool-field"><label for="rev-dist">District</label><select id="rev-dist" data-filter="district"><option value="">All Districts</option>{district_opts}</select></div>\n'
        '  <div class="tool-field"><label for="rev-drop">Drop Type</label><select id="rev-drop" data-filter="droptype"><option value="">All Drops</option><option value="4-Perk Unique">4-Perk Unique</option><option value="Standard">Standard</option></select></div>\n'
        '  <div class="tool-field"><label for="rev-sort">Sort By</label><select id="rev-sort" data-sort data-default="order"><option value="order">Campaign Route Order</option><option value="name">Name (A-Z)</option></select></div>\n'
        '  <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'  <p class="tool-count" data-count data-noun="Revenants" aria-live="polite" style="flex-basis:100%;">Showing {len(revenants)} of {len(revenants)} Revenants</p>\n'
        "</div>\n"
        '<div class="table-wrap"><table id="revenant-table" class="data-table"><thead><tr><th>Revenant &amp; Variant</th><th>District</th><th>Spawn Location</th><th>Weapon Drop</th><th>Combat Tip</th></tr></thead><tbody>'
        + "".join(rev_rows)
        + f'<tr class="empty-row" hidden><td colspan="5">No Revenants match your filter. Click Reset to show all {len(revenants)} bosses.</td></tr></tbody></table></div>\n'
        '<section id="ngplus-rules">\n'
        "  <h2>Patch 6 New Game Plus Carry-Over Rules (Storage Locker Warning)</h2>\n"
        '  <p class="prose">Your original Standard save remains available after exporting a Slayer to NG+, but re-importing the same Slayer into NG+ again overwrites your previous NG+ run progress.</p>\n'
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Carries Over into NG+</th><th>Does NOT Carry Over / Resets</th></tr></thead><tbody>\n'
        '    <tr><td data-label="Carries Over">Active inventory weapons (with installed mods &amp; perks)</td><td data-label="Does NOT Carry Over"><strong>Weapons left inside the Storage Locker</strong> (withdraw before starting NG+)</td></tr>\n'
        '    <tr><td data-label="Carries Over">All unlocked Skill Cards + 3 new NG+ slots (Lv31/33/35)</td><td data-label="Does NOT Carry Over">Story-progression keys, lockbox keys, and collected journals</td></tr>\n'
        '    <tr><td data-label="Carries Over">Curveballs, challenges, cash, and crafting materials</td><td data-label="Does NOT Carry Over">Quest states and district fast-travel unlocks (re-earned in NG+)</td></tr>\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="neighborhood-watch">\n'
        f"  <h2>Neighborhood Watch Mode: All {len(bobcats)} Bobcats Roles</h2>\n"
        '<figure class="shot">'
        + img_tag(
            "/assets/dead-island-2/icons/modes/neighborhood-watch.webp",
            alt="Dead Island 2 Patch 6 Neighborhood Watch horde defense mode key art",
        )
        + '</figure>\n'
        '  <p class="prose">Complete daily missions on Days 1&ndash;4 to stockpile weapons, unlock Utility and Ability Talents, and build team Bond for Signature Attacks before the massive Day 5 siege.</p>\n'
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Bobcat</th><th>Class Role</th><th>Best Strength</th></tr></thead><tbody>'
        + bob_rows
        + "</tbody></table></div>\n"
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = f"Dead Island 2 NG+ & All {len(revenants)} Revenant Locations (Patch 6 Guide)"
    desc = f"Complete Dead Island 2 Patch 6 New Game Plus guide: Storage Locker carry-over rules, all {len(revenants)} Revenant locations, {named_rev_drops} named 4-perk drops, and Neighborhood Watch."
    return shell(f"{BASE}new-game-plus-revenants/", title, desc, main_html, "/assets/dead-island-2/icons/modes/neighborhood-watch.webp", fmt="database", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_trust_and_404(data, email):
    about_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>About</span></nav>\n'
        "<h1>About This Dead Island 2 Guide</h1>\n"
        f'<p class="byline">Megabonk.org &middot; Updated {data["updated_display"]}</p>\n'
        '<div class="prose">\n'
        "  <p>This Dead Island 2 section is an unofficial fan-maintained reference published by Megabonk.org. It is not affiliated with, sponsored by, or endorsed by Deep Silver, Dambuster Studios, or PLAION.</p>\n"
        "  <h2>How We Compile &amp; Verify Data</h2>\n"
        f"  <p>Patch 6 New Game Plus carry-over rules, Patch 7 release notes, and platform availability are checked against official Deep Silver / PLAION announcements and storefront documentation. Slayer internal stat tables, Legendary and DLC weapon unlock steps, and Revenant spawn details are cross-checked against multi-source community documentation as of {data['updated_display']}. Slayer tier placements reflect editorial synthesis of published community guides and tier discussions.</p>\n"
        "  <h2>Corrections &amp; Updates</h2>\n"
        f'  <p>If a future patch adjusts weapon perks, skill slots, or storefront availability, email <a href="mailto:{escape(email)}">{escape(email)}</a> or visit our <a href="{BASE}contact/">Contact page</a>.</p>\n'
        "</div>\n"
    )

    contact_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Contact</span></nav>\n'
        "<h1>Contact &amp; Corrections for Dead Island 2 Guides</h1>\n"
        f'<p class="byline">Megabonk.org &middot; Updated {data["updated_display"]}</p>\n'
        '<div class="prose">\n'
        f'  <p>Spotted a wrong quest trigger, missing Revenant note, or broken table filter? Send corrections to <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>\n'
        "  <h2>What to Include</h2>\n"
        "  <ul>\n"
        "    <li>The exact page URL under megabonk.org/dead-island-2/</li>\n"
        "    <li>Your platform (PC Steam/Epic, PS4/PS5, or Xbox) and mode (Base, Haus, SoLA, or NG+)</li>\n"
        "    <li>The specific stat, weapon quest, or skill card detail that needs updating</li>\n"
        "  </ul>\n"
        "</div>\n"
    )

    e404_html = (
        "<h1>Page Not Found &mdash; Dead Island 2 Guide</h1>\n"
        '<div class="answer-box">\n'
        f'  <p>The Dead Island 2 guide page you requested does not exist. Start from the <a href="{BASE}">Dead Island 2 Guide Hub</a> or jump directly to the <a href="{BASE}character-tier-list/">Character Tier List</a>, <a href="{BASE}best-builds/">Best Builds</a>, or <a href="{BASE}legendary-weapons/">Legendary Weapons database</a>.</p>\n'
        "</div>\n"
    )

    return (
        shell(f"{BASE}about/", "About This Dead Island 2 Guide", "Editorial scope, Patch 6 & Patch 7 data sources, and update policy for Megabonk.org's unofficial Dead Island 2 section.", about_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", trust=True),
        shell(f"{BASE}contact/", "Contact & Corrections for Dead Island 2 Guides", "Report Dead Island 2 weapon quest corrections, patch updates, or build feedback to Megabonk.org.", contact_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", trust=True),
        shell(f"{BASE}404.html", "Page Not Found — Dead Island 2 Guide", "The requested Dead Island 2 guide page could not be found.", e404_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", error=True),
    )


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="dead-island-2">Dead Island 2 guides and local tools</h2>'
        '<p>Updated 21 Dec 2026. The Dead Island 2 Slayer stat comparison table, build switcher, Legendary weapons tracker, and NG+ Revenants filter run locally in your browser. They do not store personal data, transmit input, connect to Deep Silver, PROS, or Epic Online Services, or modify game saves. Ordinary Dead Island 2 guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; section About, Contact, and 404 pages carry no advertising. External links to deepsilver.com, deadisland.com, and Steam open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="dead-island-2">.*?</h2>\s*<p>.*?</p>', re.S)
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
    tools_v = asset_hash("assets/dead-island-2/tools.js")
    tools_src = f"/assets/dead-island-2/tools.js?v={tools_v}"
    tools_pages = [
        "dead-island-2/character-tier-list/index.html",
        "dead-island-2/best-builds/index.html",
        "dead-island-2/legendary-weapons/index.html",
        "dead-island-2/new-game-plus-revenants/index.html",
    ]
    entry = {
        "id": "dead-island-2-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-21 Dead Island 2 /yanjiu local Slayer stat table, build switcher, Legendary weapon & NG+ Revenant filters; no network or storage.",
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
        if sv.get("id") == "dead-island-2-tools":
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

    all_htmls = sorted((ROOT / "dead-island-2").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_dead_island_2.py (2026-12-21)."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'dead-island-2').rglob('*.html')) "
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
        f"{SITE}{BASE}character-tier-list/",
        f"{SITE}{BASE}best-builds/",
        f"{SITE}{BASE}legendary-weapons/",
        f"{SITE}{BASE}push-on-to-the-other-survivors/",
        f"{SITE}{BASE}new-game-plus-revenants/",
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
    sync_manifest_counts(data)
    faq_map = {}

    home_html, home_qs = build_home(data)
    tier_html, tier_qs = build_tier_list(data)
    builds_html, builds_qs = build_best_builds(data)
    weapons_html, weapons_qs = build_legendary_weapons(data)
    prologue_html, prologue_qs = build_prologue_fix(data)
    ngplus_html, ngplus_qs = build_ngplus_revenants(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("dead-island-2/index.html", home_html, home_qs),
        ("dead-island-2/character-tier-list/index.html", tier_html, tier_qs),
        ("dead-island-2/best-builds/index.html", builds_html, builds_qs),
        ("dead-island-2/legendary-weapons/index.html", weapons_html, weapons_qs),
        ("dead-island-2/push-on-to-the-other-survivors/index.html", prologue_html, prologue_qs),
        ("dead-island-2/new-game-plus-revenants/index.html", ngplus_html, ngplus_qs),
        ("dead-island-2/about/index.html", about_html, []),
        ("dead-island-2/contact/index.html", contact_html, []),
        ("dead-island-2/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "dead-island-2"],
        check=True,
    )

    import register_page as rp

    m = rp.load(ROOT, "dead-island-2")
    f404 = ROOT / "dead-island-2/404.html"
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
        f"Built {len(outputs)} Dead Island 2 pages "
        f"(slayers={len(data['slayers'])}, weapons={len(data['weapons'])}, revenants={len(data['revenants'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Dead Island 2 GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of-updated", action="store_true", help="Compatibility flag for CI zero-drift builds")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
