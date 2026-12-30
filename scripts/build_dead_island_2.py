"""Build the Dead Island 2 game hub, 9 data-driven guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, stdlib only):
- Slayers, builds, weapons, Revenants, Lost & Found, DLC & deep guides: data/dead-island-2-data.json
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
from urllib.parse import quote_plus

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


def action_strip(label, items):
    """Above-the-fold 4-6 pill next-action strip wired with ?param= deep links."""
    links = "".join(f'<a href="{escape(href, quote=True)}">{escape(text)} &rarr;</a>' for text, href in items)
    return (
        f'<nav class="action-strip" aria-label="{escape(label, quote=True)}">'
        f'<p class="action-strip-label">{escape(label)}</p>'
        f"{links}</nav>"
    )


def faq_section(faqs):
    items_html = []
    for item in faqs:
        q = item["q"]
        a = item["a"]
        link_html = ""
        if item.get("link_href") and item.get("link_label"):
            link_html = f' <a href="{escape(item["link_href"])}">{escape(item["link_label"])} &rarr;</a>'
        items_html.append(
            f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}{link_html}</p></div>'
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
    lf_n = len(data["lost_and_found"])
    manifest_fp = ROOT / "data/dead-island-2-pages.json"
    raw = manifest_fp.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    m = json.loads(raw.decode("utf-8"))

    m["footer"]["tagline"] = (
        f"Patch 6 NG+ & Patch 7 Slayer tier list with exact internal stats, all {slayers_n} skill-card builds, "
        f"Ryan & Jacob deep guides, {weapons_n} Legendary & DLC weapons, {lf_n} Lost & Found quests, "
        f"Haus & SoLA order, and all {rev_n} NG+ Revenants for Dead Island 2."
    )
    m["footer"]["version"] = f"Updated {data['updated_display']} · {data['patch']}"
    m["footer"]["columns"][0]["links"][0]["label"] = f"Character Tier List & Exact Stats (All {slayers_n})"
    m["footer"]["columns"][0]["links"][1]["label"] = f"Best Builds for All {slayers_n} Slayers (Base + NG+)"
    m["footer"]["columns"][1]["links"][0]["label"] = f"All {weapons_n} Legendary & DLC Weapons"
    m["footer"]["columns"][1]["links"][1]["label"] = f"All {lf_n} Lost & Found Quests + Tracker"
    m["footer"]["columns"][1]["links"][4]["label"] = f"NG+ & All {rev_n} Revenant Locations"

    title_map = {
        "best-builds": f"Dead Island 2 Best Builds for All {slayers_n} Slayers (Patch 6 NG+)",
        "legendary-weapons": f"Dead Island 2 Legendary Weapons: All {weapons_n} Base & DLC Locations",
        "new-game-plus-revenants": f"Dead Island 2 NG+ & All {rev_n} Revenant Locations (Patch 6 Guide)",
        "ryan-build": "Dead Island 2 Ryan Build: Best Block-Counter Tank (NG+)",
        "jacob-build": "Dead Island 2 Jacob Build: Best Feral Crit-Chain DPS (NG+)",
        "lost-and-found-quests": f"Dead Island 2 Lost & Found Quests: All {lf_n} Locations Guide",
        "dlc-order-haus-sola": "Dead Island 2 DLC Order: Start Haus, SoLA & Early Guns",
    }
    for p in m.get("pages", []):
        if p["slug"] in title_map:
            p["title"] = title_map[p["slug"]]
        p["updated"] = data["updated"]

    new_bytes = (json.dumps(m, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        manifest_fp.write_bytes(new_bytes)


def build_home(data):
    slayers = data["slayers"]
    weapons = data["weapons"]
    revenants = data["revenants"]
    lf_quests = data["lost_and_found"]
    base_legs = [w for w in weapons if w["source"] == "Base Game"]
    sola_legs = [w for w in weapons if w["source"] == "SoLA DLC"]
    haus_uniques = [w for w in weapons if w["source"] == "Haus DLC"]
    named_rev_drops = sum(1 for r in revenants if r["drop_type"] == "4-Perk Unique")
    s_slayers = [s for s in slayers if s["tier"] == "S"]
    deep_ids = set(data["slayer_deep_guides"].keys())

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

    slayer_deck_items = []
    for s in slayers:
        if s["id"] in deep_ids:
            href = f'{BASE}{data["slayer_deep_guides"][s["id"]]["slug"]}/'
            sub = f'{s["archetype"]} · Deep Guide'
        else:
            href = f'{BASE}best-builds/?slayer={s["id"]}&mode=ngplus#build-{s["id"]}'
            sub = s["archetype"]
        slayer_deck_items.append(
            f'<a class="slayer-card" href="{href}">'
            f'<span class="slayer-tier tier-{s["tier"].lower()}">{escape(s["tier"])}</span>'
            f'{img_tag(s["icon"], alt="", eager=True)}'
            f'<strong>{escape(s["name"])}</strong>'
            f'<small>{escape(sub)}</small></a>'
        )
    slayer_deck_html = "".join(slayer_deck_items)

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
                f"{BASE}best-builds/?mode=ngplus",
                "/assets/dead-island-2/frames/bel-air-goat-pen-800.webp",
                f"Interactive Build Planner (All {len(slayers)} Slayers)",
                "Toggle Base Lv30 (15 cards) vs Patch 6 NG+ (18 cards) with shareable URLs.",
            ),
        ]
    )
    strip_cards = "".join(
        f'<a class="strip-card" href="{href}">{img_tag(icon, alt="")}'
        f'<div><strong>{lbl}</strong><span>{sub}</span></div></a>'
        for href, icon, lbl, sub in [
            (
                f"{BASE}ryan-build/",
                slayers[1]["icon"],
                "Ryan Build: Unkillable NG+ Tank",
                "Block-counter + Seesaw knockdown loop, card unlock order & Emma's Wrath.",
            ),
            (
                f"{BASE}jacob-build/",
                slayers[2]["icon"],
                "Jacob Build: Feral Crit-Chain DPS",
                "3,600 Peak HP Frenzy build, Critical Gains loop & hazard-safe weapon wheel.",
            ),
            (
                f"{BASE}legendary-weapons/#weapon-table",
                weapons[0]["icon"],
                f"All {len(weapons)} Legendary &amp; DLC Weapons",
                f"{len(base_legs)} base, {len(sola_legs)} SoLA &amp; {len(haus_uniques)} Haus drops with live filters.",
            ),
            (
                f"{BASE}lost-and-found-quests/",
                weapons[3]["icon"],
                f"All {len(lf_quests)} Lost &amp; Found Quests",
                "6 Weapon hunts + 9 Missing Persons, Muscle Beach breaker & Nadia 4-digit code.",
            ),
            (
                f"{BASE}dlc-order-haus-sola/",
                weapons[8]["icon"],
                "DLC Order: Haus, SoLA &amp; Early Guns",
                "Exact unlock missions, Dirge boss mechanics, Fast Travel & Peggy rifle.",
            ),
            (
                f"{BASE}new-game-plus-revenants/",
                revenants[0]["icon"],
                f"NG+ &amp; All {len(revenants)} Revenants",
                f"Shareable kill checklist, {named_rev_drops} 4-perk drops &amp; Neighborhood Watch.",
            ),
        ]
    )

    quick_filters = (
        '<nav class="quick-filter-bar" aria-label="Direct interactive filter shortcuts">'
        "<strong>Jump to Filtered Tools:</strong>"
        f'<a href="{BASE}character-tier-list/?role=ngplus&amp;sort=toughness#slayer-stats-table">Top NG+ Toughness</a>'
        f'<a href="{BASE}best-builds/?slayer=dani&amp;mode=ngplus#build-dani">Dani NG+ Deck</a>'
        f'<a href="{BASE}legendary-weapons/?source=Base+Game#weapon-table">Base {len(base_legs)} Legendaries</a>'
        f'<a href="{BASE}lost-and-found-quests/?type=Weapon+Quest#lf-table">6 Weapon Quests</a>'
        f'<a href="{BASE}new-game-plus-revenants/?droptype=4-Perk+Unique#revenant-table">9 4-Perk Revenants</a>'
        "</nav>"
    )

    s_preview = "".join(
        f'<div class="preview-row">{img_tag(s["icon"], alt="")}'
        f'<div><strong>{escape(s["name"])} &mdash; S-Tier ({escape(s["archetype"])})</strong>'
        f'<small>Lv30 Peak HP {s["stats"]["peak_health_lv30"]} &middot; Stamina {s["stats"]["stamina"]} &middot; Toughness {s["stats"]["toughness"]} &middot; '
        + (
            f'<a href="{BASE}{data["slayer_deep_guides"][s["id"]]["slug"]}/">Open {escape(s["name"])} Deep Guide &rarr;</a>'
            if s["id"] in deep_ids
            else f'<a href="{BASE}best-builds/?slayer={s["id"]}&amp;mode=ngplus#build-{s["id"]}">Open {escape(s["name"])} NG+ Deck &rarr;</a>'
        )
        + "</small></div></div>"
        for s in s_slayers
    )

    top_weapons = [weapons[0], weapons[5], weapons[8]]
    w_preview = "".join(
        f'<div class="preview-row">{img_tag(w["icon"], alt="")}'
        f'<div><strong>{escape(w["name"])} ({escape(w["source"])})</strong>'
        f'<small>{escape(w["weapon_class"])} &middot; {escape(w["quest"])} &middot; '
        f'<a href="{BASE}legendary-weapons/?q={quote_plus(w["name"])}#weapon-{w["id"]}">Filter weapon &rarr;</a></small></div></div>'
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
            "a": f"Unlock guns during Justifiable Zombicide, play Haus (available behind Emma's Mansion after Room Service for Major Booker / The Chosen One), finish the base campaign and SoLA (via the Blue Crab board at Beach Offensive) for The Ripper and Sawblade Launcher, move your best weapons out of the Storage Locker into your backpack, and then start New Game Plus to hunt all {len(revenants)} Revenants.",
            "link_href": f"{BASE}dlc-order-haus-sola/",
            "link_label": "Read the full Haus, SoLA & Early Guns order guide",
        },
    ]

    main_html = (
        '<section class="la-horizon">\n'
        f'  {horizon_bg}\n'
        '  <div class="wrap la-horizon-in">\n'
        '    <div class="la-horizon-copy">\n'
        f'      <p class="la-stamp-row"><span class="la-stamp">{escape(data["patch"])}</span><span class="la-stamp-meta">UNOFFICIAL FAN GUIDE &middot; UPDATED {data["updated_display"]}</span></p>\n'
        '      <h1>Dead Island 2 <span>Guide &amp; Wiki</span></h1>\n'
        '      <p class="la-lead">Pick your Slayer before locking your save, kick past the prologue plane trolley block, build legal Patch 6 NG+ skill decks, and track every Legendary, Lost &amp; Found quest, and Revenant drop across HELL-A.</p>\n'
        f'      <p class="la-platforms">{escape(data["platforms"])} &middot; {len(slayers)} Slayers &middot; {len(weapons)} Legendary/DLC Weapons &middot; {len(lf_quests)} Lost &amp; Found &middot; {len(revenants)} NG+ Revenants</p>\n'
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
        '  <p class="slayer-deck-label">Pick Your Slayer &rarr; Deep Guides (Ryan &amp; Jacob) or Instant NG+ Deck</p>\n'
        f'  <div class="slayer-deck">{slayer_deck_html}</div>\n'
        '</section>\n'
        '<div class="wrap">\n'
        '<section class="editorial-section" aria-label="Core Dead Island 2 guides">\n'
        '  <h2>Essential HELL-A Survival Guides</h2>\n'
        f'  <div class="editorial-board">{feature_card}<div class="side-stack">{side_cards}</div></div>\n'
        f'  <div class="bottom-strip">{strip_cards}</div>\n'
        '</section>\n'
        f"{quick_filters}\n"
        '<div class="preview-band">\n'
        '  <section class="preview-card">\n'
        "    <h2>Top S-Tier Slayers (Campaign &amp; NG+)</h2>\n"
        f'    <div class="preview-list">{s_preview}</div>\n'
        f'    <p><a href="{BASE}character-tier-list/?tier=S#slayer-stats-table">Filter S-Tier Slayers by internal stats &rarr;</a></p>\n'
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
        f'    <li><strong>Single-Entity Builds &amp; Quest Trackers:</strong> Jump straight into our deep <a href="{BASE}ryan-build/">Ryan NG+ Tank Build</a>, <a href="{BASE}jacob-build/">Jacob Feral Crit DPS Build</a>, <a href="{BASE}lost-and-found-quests/">all {len(lf_quests)} Lost &amp; Found Quests</a>, or <a href="{BASE}dlc-order-haus-sola/">Haus &amp; SoLA DLC order guide</a>.</li>\n'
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
    deep_ids = set(data["slayer_deep_guides"].keys())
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
        deep_link = ""
        if s["id"] in deep_ids:
            slug = data["slayer_deep_guides"][s["id"]]["slug"]
            deep_link = f' &middot; <a href="{BASE}{slug}/">Read Full {escape(s["name"])} Deep Guide &rarr;</a>'
        profiles.append(
            f'<article class="info-card" id="profile-{s["id"]}">'
            f'<div class="info-card-head">{img_tag(s["icon"], alt="")}'
            f'<div><h3>{escape(s["name"])} <span class="badge {badge_cls}">{s["tier"]}-Tier</span></h3>'
            f'<small>{escape(s["archetype"])} &middot; Best Defense: {escape(s["build"]["defensive_style"])}</small></div></div>'
            f'<p>{escape(s["verdict"])}</p>'
            f'<ul>{skills_li}</ul>'
            f'<p><strong>Main Trade-off:</strong> {escape(s["tradeoff"])}</p>'
            f'<p><a href="{BASE}best-builds/?slayer={s["id"]}&amp;mode=ngplus#build-{s["id"]}">Open {escape(s["name"])} Patch 6 NG+ Deck &rarr;</a>{deep_link}</p>'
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

    next_actions = action_strip(
        "Next Steps After Picking Your Slayer",
        [
            ("Ryan Tank Deep Guide", f"{BASE}ryan-build/"),
            ("Jacob DPS Deep Guide", f"{BASE}jacob-build/"),
            ("Dani NG+ Deck", f"{BASE}best-builds/?slayer=dani&mode=ngplus#build-dani"),
            ("Filter Base Legendaries", f"{BASE}legendary-weapons/?source=Base+Game#weapon-table"),
            ("NG+ Revenant Tracker", f"{BASE}new-game-plus-revenants/#revenant-tracker"),
        ],
    )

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
        f"{next_actions}\n"
        f'<div class="tier-grid" aria-label="Slayer Tier List">{"".join(grid_rows)}</div>\n'
        f'<nav class="toc-bar" aria-label="On this page"><a href="#goals">Best by Goal</a><a href="#stats-table">Internal Stats</a><a href="#slayer-profiles">All {len(slayers)} Breakdowns</a><a href="#faq">FAQ</a></nav>\n'
        '<section id="goals">\n'
        "  <h2>Best Slayer by Playstyle Goal</h2>\n"
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Player Goal</th><th>Best Pick</th><th>Why It Wins</th><th>Main Trade-off</th></tr></thead><tbody>\n'
        f'    <tr><td data-label="Player Goal"><strong>Best Overall &amp; Fast Clear</strong></td><td data-label="Best Pick"><a href="{BASE}best-builds/?slayer=dani&amp;mode=ngplus#build-dani">Dani (S)</a></td><td data-label="Why It Wins">Max Stamina (120) + Thunderstruck heavy-attack explosions + Bloodlust kill healing.</td><td data-label="Main Trade-off">Lowest passive Health Recovery (80).</td></tr>\n'
        f'    <tr><td data-label="Player Goal"><strong>Safest Solo &amp; NG+ Tank</strong></td><td data-label="Best Pick"><a href="{BASE}ryan-build/">Ryan (S)</a></td><td data-label="Why It Wins">Max Toughness (120) + Retaliation/Seesaw infinite block-knockdown heal loop.</td><td data-label="Main Trade-off">Lowest Agility (80) reduces sprint kiting.</td></tr>\n'
        f'    <tr><td data-label="Player Goal"><strong>Highest HP &amp; Single-Target DPS</strong></td><td data-label="Best Pick"><a href="{BASE}jacob-build/">Jacob (A)</a></td><td data-label="Why It Wins">Highest Lv30 Peak Health (3,600) + stacking Feral damage on fast weapons.</td><td data-label="Main Trade-off">Lowest elemental Resilience (80).</td></tr>\n'
        f'    <tr><td data-label="Player Goal"><strong>Hazard &amp; Co-op Bruiser</strong></td><td data-label="Best Pick"><a href="{BASE}best-builds/?slayer=carla&amp;mode=ngplus#build-carla">Carla (A)</a></td><td data-label="Why It Wins">Max Resilience (120) + Mosh Pit bonus when surrounded by swarms.</td><td data-label="Main Trade-off">Lowest Critical Damage (80).</td></tr>\n'
        f'    <tr><td data-label="Player Goal"><strong>Co-op Crit Specialist</strong></td><td data-label="Best Pick"><a href="{BASE}best-builds/?slayer=bruno&amp;mode=ngplus#build-bruno">Bruno (B)</a></td><td data-label="Why It Wins">Highest Critical Damage (120) + Backstab burst when teammates hold aggro.</td><td data-label="Main Trade-off">Lowest Peak Health (2,400 at Lv30).</td></tr>\n'
        "  </tbody></table></div>\n"
        "</section>\n"
        '<section id="stats-table">\n'
        f"  <h2>All {len(slayers)} Slayers Internal Stats Comparison</h2>\n"
        f'  <p class="prose">Dead Island 2\'s character select screen shows 1-to-5 bar ratings. The filterable table below lists the community-compiled internal stat values for all {len(slayers)} Slayers so you can sort exact health pools, stamina, toughness, resilience, and crit scaling—and share any filtered view via URL.</p>\n'
        '  <div class="tool-bar filter-bar" data-filter-tool data-table="slayer-stats-table">\n'
        '    <div class="tool-field"><label for="slayer-q">Search Slayer or Skill</label><input id="slayer-q" type="search" data-filter="search" placeholder="e.g. Dani, Bloodlust, Tank..."></div>\n'
        '    <div class="tool-field"><label for="slayer-tier">Tier</label><select id="slayer-tier" data-filter="tier"><option value="">All Tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>\n'
        '    <div class="tool-field"><label for="slayer-role">Best Mode</label><select id="slayer-role" data-filter="role"><option value="">All Modes</option><option value="beginner">Beginner Friendly</option><option value="solo">Solo</option><option value="ngplus">NG+ Ready</option><option value="coop">Co-op</option></select></div>\n'
        '    <div class="tool-field"><label for="slayer-sort">Sort By</label><select id="slayer-sort" data-sort data-default="rank"><option value="rank">Tier Rank</option><option value="health">Peak Health (High to Low)</option><option value="toughness">Toughness (High to Low)</option><option value="resilience">Resilience (High to Low)</option><option value="stamina">Stamina (High to Low)</option><option value="agility">Agility (High to Low)</option><option value="crit">Critical Damage (High to Low)</option></select></div>\n'
        '    <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '    <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'    <p class="tool-count" data-count data-noun="Slayers" aria-live="polite" style="flex-basis:100%;">Showing {len(slayers)} of {len(slayers)} Slayers</p>\n'
        '    <p class="share-status" data-share-status aria-live="polite"></p>\n'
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
    deep_ids = set(data["slayer_deep_guides"].keys())

    tabs_html = "".join(
        f'<button type="button" class="slayer-tab" data-slayer-tab="{s["id"]}" aria-pressed="{"true" if idx == 0 else "false"}">'
        f'{img_tag(s["icon"], alt="")}<span>{escape(s["name"])} ({s["tier"]})</span></button>'
        for idx, s in enumerate(slayers)
    )

    def render_loadout(s, is_panel=False, hidden=False):
        b = s["build"]
        badge_cls = f"badge-{s['tier'].lower()}"
        w_chips = "".join(
            f'<a class="weapon-chip" href="{BASE}legendary-weapons/?q={quote_plus(weapons_by_id[wid]["name"])}#weapon-{wid}">'
            f'{img_tag(weapons_by_id[wid]["icon"], alt="")}<span>{escape(weapons_by_id[wid]["name"])}</span></a>'
            for wid in b["recommended_weapons"]
            if wid in weapons_by_id
        )
        attr = f' data-slayer-panel="{s["id"]}"' if is_panel else f' id="build-{s["id"]}"'
        hid = " hidden" if hidden else ""
        deep_cta = ""
        if s["id"] in deep_ids:
            slug = data["slayer_deep_guides"][s["id"]]["slug"]
            deep_cta = (
                f' &middot; <a href="{BASE}{slug}/"><strong>Open Dedicated {escape(s["name"])} Deep Guide &rarr;</strong></a>'
            )
        ng_list = "".join(
            f'<li{" data-ngplus-item" if is_panel else ""}><strong>NG+:</strong> {escape(x)}</li>'
            for x in b["ngplus_extra_slots"]
        )
        base_note = (
            '<li data-base-note hidden><em>Base Campaign (Lv30): 3 extra NG+ slots unlock at Lv31, Lv33, and Lv35 in Patch 6 New Game Plus.</em></li>'
            if is_panel
            else ""
        )
        return (
            f'<div class="loadout"{attr}{hid}>'
            f'<div class="loadout-head">{img_tag(s["icon"], alt="", eager=(is_panel and not hidden))}'
            f'<div><h3>{escape(s["name"])} &mdash; {escape(b["title"])} <span class="badge {badge_cls}">{s["tier"]}-Tier</span></h3>'
            f'<p style="margin:4px 0 0;">{escape(b["summary"])}{deep_cta}</p></div></div>'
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
            + ng_list
            + base_note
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

    next_actions = action_strip(
        "Build Deep Dives & Gear Filters",
        [
            ("Ryan Tank Deep Guide", f"{BASE}ryan-build/"),
            ("Jacob DPS Deep Guide", f"{BASE}jacob-build/"),
            ("Filter Melee Legendaries", f"{BASE}legendary-weapons/?category=Melee#weapon-table"),
            ("Slayer Internal Stats", f"{BASE}character-tier-list/?role=ngplus&sort=health#slayer-stats-table"),
            ("DLC Order Before NG+", f"{BASE}dlc-order-haus-sola/"),
        ],
    )

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Best Builds", f"{BASE}best-builds/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Best Builds</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>Dead Island 2 Best Builds for All {len(slayers)} Slayers (Patch 6 NG+)</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {escape(data["patch"])} (Base Deck + Lv31/33/35 NG+ Slots)</p>\n'
        "</div>\n"
        '<div data-build-switcher>\n'
        f'  <div class="slayer-tabs filter-bar" role="group" aria-label="Select Slayer build">{tabs_html}</div>\n'
        '  <div class="mode-bar" role="group" aria-label="Campaign mode and share link">\n'
        '    <button type="button" class="mode-btn" data-build-mode="ngplus" aria-pressed="true">Patch 6 NG+ (18 Cards)</button>\n'
        '    <button type="button" class="mode-btn" data-build-mode="base" aria-pressed="false">Base Campaign (15 Cards)</button>\n'
        '    <p class="slot-meter" data-slot-meter aria-live="polite">Patch 6 NG+ Deck: 18 Active Cards (Base 15 + Lv31 Survivor · Lv33 Slayer · Lv35 Numen)</p>\n'
        '    <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '    <p class="share-status" data-share-status aria-live="polite"></p>\n'
        '  </div>\n'
        f"  {top_panels}\n"
        "</div>\n"
        f"{next_actions}\n"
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
        f'    <li><strong>Leaving Legendary weapons in your Storage Locker before NG+:</strong> Only weapons carried in your active inventory carry over into New Game Plus—withdraw your maxed <a href="{BASE}legendary-weapons/">Legendary weapons</a> into your backpack before starting NG+.</li>\n'
        "    <li><strong>Slotting ability-dependent passives without the matching Ability:</strong> Quake only triggers with Ground Pound equipped; if you swap to Dash Strike, replace Quake with Short Fuse or Ravenous.</li>\n"
        "  </ul>\n"
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = f"Dead Island 2 Best Builds for All {len(slayers)} Slayers (Patch 6 NG+)"
    desc = f"Legal Dead Island 2 skill card builds for all {len(slayers)} Slayers with Patch 6 NG+ Lv31/33/35 extra skill slots and Legendary weapon pairings."
    return shell(f"{BASE}best-builds/", title, desc, main_html, "/assets/dead-island-2/promo/steam-combat-800.webp", fmt="build", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_slayer_deep_guide(data, slayer_id):
    """Single-entity F2 Build deep guide (Calamity benchmark parity) for Ryan & Jacob."""
    slayer = next(s for s in data["slayers"] if s["id"] == slayer_id)
    guide = data["slayer_deep_guides"][slayer_id]
    weapons_by_id = {w["id"]: w for w in data["weapons"]}
    b = slayer["build"]
    st = slayer["stats"]
    badge_cls = f"badge-{slayer['tier'].lower()}"
    route = f"{BASE}{guide['slug']}/"
    other_id = "jacob" if slayer_id == "ryan" else "ryan"
    other_name = "Jacob" if slayer_id == "ryan" else "Ryan"
    other_slug = data["slayer_deep_guides"][other_id]["slug"]

    weapon_chips = "".join(
        f'<a class="weapon-chip" href="{BASE}legendary-weapons/?q={quote_plus(weapons_by_id[ww["weapon_id"]]["name"])}#weapon-{ww["weapon_id"]}">'
        f'{img_tag(weapons_by_id[ww["weapon_id"]]["icon"], alt="")}<span>{escape(weapons_by_id[ww["weapon_id"]]["name"])}</span></a>'
        for ww in guide["weapon_wheel"]
        if ww["weapon_id"] in weapons_by_id
    )

    weapon_cards = "".join(
        f'<article class="info-card">'
        f'<div class="info-card-head">{img_tag(weapons_by_id[ww["weapon_id"]]["icon"], alt=weapons_by_id[ww["weapon_id"]]["name"] + " weapon icon in Dead Island 2")}'
        f'<div><h3>{escape(weapons_by_id[ww["weapon_id"]]["name"])}</h3>'
        f'<small>{escape(ww["role"])} &middot; {escape(weapons_by_id[ww["weapon_id"]]["source"])}</small></div></div>'
        f'<p><strong>Mods &amp; Perks:</strong> {escape(ww["mods"])}</p>'
        f'<p>{escape(ww["why"])}</p>'
        f'<p><a href="{BASE}legendary-weapons/?q={quote_plus(weapons_by_id[ww["weapon_id"]]["name"])}#weapon-{ww["weapon_id"]}">View unlock quest in Legendary Database &rarr;</a></p>'
        "</article>"
        for ww in guide["weapon_wheel"]
        if ww["weapon_id"] in weapons_by_id
    )

    milestone_rows = "".join(
        f'<tr><td data-label="Milestone"><strong>{escape(m["stage"])}</strong></td>'
        f'<td data-label="Priority Cards">{escape(m["cards"])}</td>'
        f'<td data-label="Target Weapons">{escape(m["weapons"])}</td>'
        f'<td data-label="Combat Goal">{escape(m["goal"])}</td></tr>'
        for m in guide["progression_milestones"]
    )

    rotation_li = "".join(f"<li>{escape(step)}</li>" for step in guide["rotation"])

    alt_rows = "".join(
        f'<tr><td data-label="Situation"><strong>{escape(a["situation"])}</strong></td>'
        f'<td data-label="Recommended Swap">{escape(a["swap"])}</td>'
        f'<td data-label="Trade-off">{escape(a["tradeoff"])}</td></tr>'
        for a in guide["alternatives"]
    )

    mistakes_li = "".join(f"<li>{escape(m)}</li>" for m in guide["mistakes"])

    sort_stat = "toughness" if slayer_id == "ryan" else "health"
    next_actions = action_strip(
        f"{slayer['name']} Interactive Tools & Next Steps",
        [
            (f"Open {slayer['name']} in Build Planner", f"{BASE}best-builds/?slayer={slayer_id}&mode=ngplus#build-{slayer_id}"),
            (f"Compare {slayer['name']} Base (15 Cards)", f"{BASE}best-builds/?slayer={slayer_id}&mode=base#build-{slayer_id}"),
            (f"Sort Slayers by {sort_stat.title()}", f"{BASE}character-tier-list/?role=ngplus&sort={sort_stat}#slayer-stats-table"),
            ("Filter Melee Legendaries", f"{BASE}legendary-weapons/?category=Melee#weapon-table"),
            (f"Compare {other_name} Deep Guide", f"{BASE}{other_slug}/"),
            ("NG+ Revenant Kill Tracker", f"{BASE}new-game-plus-revenants/#revenant-tracker"),
        ],
    )

    bc = breadcrumb_ld(
        [
            ("Dead Island 2", BASE),
            ("Best Builds", f"{BASE}best-builds/"),
            (f"{slayer['name']} Build", route),
        ]
    )

    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <a class="bc-mid" href="{BASE}best-builds/">Best Builds</a> <span class="bc-mid">&rsaquo;</span> <span>{escape(slayer["name"])} Build</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>{escape(guide['h1'])}</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {escape(data["patch"])} &middot; {escape(guide["hero_pill"])}</p>\n'
        "</div>\n"
        '<div class="loadout" aria-label="Recommended Patch 6 NG+ Loadout">\n'
        f'  <div class="loadout-head">{img_tag(slayer["icon"], alt=slayer["name"] + " Slayer portrait in Dead Island 2", eager=True)}\n'
        f'    <div><h2>{escape(slayer["name"])} &mdash; {escape(b["title"])} <span class="badge {badge_cls}">{slayer["tier"]}-Tier</span></h2>\n'
        f'    <p style="margin:4px 0 0;">{escape(guide["lead"])} <a href="{BASE}best-builds/?slayer={slayer_id}&amp;mode=ngplus#build-{slayer_id}"><strong>Open interactive Base/NG+ switcher &rarr;</strong></a></p></div>\n'
        "  </div>\n"
        '  <div class="loadout-grid">\n'
        f'    <div class="card-box"><h3>Abilities (All 5 Sub-Slots &middot; {escape(b["defensive_style"])})</h3><ul>'
        + "".join(f"<li>{escape(x)}</li>" for x in b["abilities"])
        + "</ul></div>\n"
        '    <div class="card-box"><h3>Survivor Cards (Base 4)</h3><ul>'
        + "".join(f"<li>{escape(x)}</li>" for x in b["survivor_cards"])
        + "</ul></div>\n"
        '    <div class="card-box"><h3>Slayer Cards (Base 4)</h3><ul>'
        + "".join(f"<li>{escape(x)}</li>" for x in b["slayer_cards"])
        + "</ul></div>\n"
        '    <div class="card-box"><h3>Numen (Base 2) &amp; NG+ Extra 3 Slots</h3><ul>'
        + "".join(f"<li><strong>Numen:</strong> {escape(x)}</li>" for x in b["numen_cards"])
        + "".join(f"<li><strong>NG+:</strong> {escape(x)}</li>" for x in b["ngplus_extra_slots"])
        + "</ul></div>\n"
        "  </div>\n"
        f'  <p style="margin:12px 0 6px;"><strong>Internal Stats:</strong> Lv30 Peak HP {st["peak_health_lv30"]} &middot; Toughness {st["toughness"]} &middot; Resilience {st["resilience"]} &middot; Agility {st["agility"]} &middot; Stamina {st["stamina"]} &middot; Crit Damage {st["critical_damage"]} &middot; <strong>Innates:</strong> {escape(slayer["innate_skills"][0]["name"])} + {escape(slayer["innate_skills"][1]["name"])}</p>\n'
        f'  <div class="weapon-strip">{weapon_chips}</div>\n'
        "</div>\n"
        f"{next_actions}\n"
        '<nav class="toc-bar" aria-label="On this page"><a href="#weapon-wheel">Weapon Wheel</a><a href="#unlock-order">Leveling &amp; Card Order</a><a href="#combat-loop">Combat Rotation</a><a href="#alternatives">Alternatives</a><a href="#mistakes">Mistakes</a><a href="#faq">FAQ</a></nav>\n'
        '<section id="weapon-wheel">\n'
        f"  <h2>Best Weapon Wheel &amp; Mods for {escape(slayer['name'])}</h2>\n"
        f'  <p class="prose">Carry at least two distinct elemental mods across your active backpack so elemental-immune Revenants and Apex zombies never stall your clear. Before starting Patch 6 NG+, withdraw every weapon below from your Storage Locker.</p>\n'
        f'  <div class="card-grid">{weapon_cards}</div>\n'
        f'  <figure class="shot">{img_tag(guide["hero_shot"], alt=guide["hero_shot_alt"])}</figure>\n'
        "</section>\n"
        '<section id="unlock-order">\n'
        f"  <h2>{escape(slayer['name'])} Leveling &amp; Skill Card Unlock Order (Lv1 to NG+ Lv35)</h2>\n"
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Milestone</th><th>Priority Skill Cards</th><th>Target Weapons</th><th>Combat Goal</th></tr></thead><tbody>'
        + milestone_rows
        + "</tbody></table></div>\n"
        "</section>\n"
        '<section id="combat-loop">\n'
        f"  <h2>Stage-by-Stage {escape(slayer['name'])} Combat Rotation</h2>\n"
        f'  <ol class="step-list">{rotation_li}</ol>\n'
        "</section>\n"
        '<section id="alternatives">\n'
        f"  <h2>{escape(slayer['name'])} Build Alternatives (No DLC &amp; Revenant Swaps)</h2>\n"
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Situation / Missing Piece</th><th>Recommended Swap</th><th>Trade-off</th></tr></thead><tbody>'
        + alt_rows
        + "</tbody></table></div>\n"
        "</section>\n"
        '<section id="mistakes">\n'
        f"  <h2>Common {escape(slayer['name'])} Build Mistakes to Avoid</h2>\n"
        f"  <ul>{mistakes_li}</ul>\n"
        "</section>\n"
        + faq_section(guide["faqs"])
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    short_title = (
        "Dead Island 2 Ryan Build: Best Block-Counter Tank (NG+)"
        if slayer_id == "ryan"
        else "Dead Island 2 Jacob Build: Best Feral Crit-Chain DPS (NG+)"
    )
    return shell(route, short_title, guide["desc"], main_html, guide["hero_shot"], fmt="build", tools=False, extra_ld=bc), [f["q"] for f in guide["faqs"]]


def build_legendary_weapons(data):
    weapons = data["weapons"]
    base_count = sum(1 for w in weapons if w["source"] == "Base Game")
    sola_count = sum(1 for w in weapons if w["source"] == "SoLA DLC")
    haus_count = sum(1 for w in weapons if w["source"] == "Haus DLC")
    lf_by_leg = {q["legendary_id"]: q for q in data["lost_and_found"] if q.get("legendary_id")}

    rows = []
    for idx, w in enumerate(weapons, 1):
        quest_extra = ""
        if w["id"] in lf_by_leg:
            quest_extra = f'<br><a href="{BASE}lost-and-found-quests/?q={quote_plus(lf_by_leg[w["id"]]["name"])}#lf-{lf_by_leg[w["id"]]["id"]}">Quest walkthrough &rarr;</a>'
        rows.append(
            f'<tr id="weapon-{w["id"]}" data-item="1" data-rank="{idx}" data-name="{escape(w["name"])}" '
            f'data-source="{escape(w["source"])}" data-category="{escape(w["category"])}" data-stage="{escape(w["unlock_stage"])}">'
            f'<td data-label="Weapon"><div class="entity-cell">{img_tag(w["icon"], alt="", eager=(idx <= 2))}<div><a href="#detail-{w["id"]}"><strong>{escape(w["name"])}</strong></a><br><small>{escape(w["weapon_class"])}</small></div></div></td>'
            f'<td data-label="Source"><strong>{escape(w["source"])}</strong><br><small>{escape(w["rarity"])}</small></td>'
            f'<td data-label="Type">{escape(w["category"])}</td>'
            f'<td data-label="Quest &amp; Zone">{escape(w["quest"])}<br><small>{escape(w["zone"])}</small>{quest_extra}</td>'
            f'<td data-label="Unlock Stage">{escape(w["unlock_stage"])}</td>'
            f'<td data-label="Fixed Mod &amp; Perks"><strong>{escape(w["fixed_mod"])}</strong><br><small>{escape(w["fixed_perks"])}</small></td>'
            f'<td data-label="Best Slayers">{escape(w["best_for"])}</td>'
            "</tr>"
        )

    cards = []
    for w in weapons:
        extra_links = []
        if w["id"] in lf_by_leg:
            extra_links.append(
                f'<a href="{BASE}lost-and-found-quests/?q={quote_plus(lf_by_leg[w["id"]]["name"])}#lf-{lf_by_leg[w["id"]]["id"]}">Track in Lost &amp; Found Guide &rarr;</a>'
            )
        if w["source"] in ("SoLA DLC", "Haus DLC"):
            extra_links.append(f'<a href="{BASE}dlc-order-haus-sola/">DLC unlock order &rarr;</a>')
        if "Ryan" in w["best_for"]:
            extra_links.append(f'<a href="{BASE}ryan-build/">Ryan Build &rarr;</a>')
        if "Jacob" in w["best_for"]:
            extra_links.append(f'<a href="{BASE}jacob-build/">Jacob Build &rarr;</a>')
        links_p = f'<p>{" &middot; ".join(extra_links)}</p>' if extra_links else ""
        cards.append(
            f'<article class="info-card" id="detail-{w["id"]}">'
            f'<div class="info-card-head">{img_tag(w["icon"], alt="")}'
            f'<div><h3>{escape(w["name"])}</h3><small>{escape(w["source"])} &middot; {escape(w["rarity"])} &middot; {escape(w["weapon_class"])} &middot; {escape(w["zone"])}</small></div></div>'
            f'<p><strong>How to Unlock ({escape(w["quest"])}):</strong> {escape(w["how_to_get"])}</p>'
            f'<p><strong>Fixed Mod &amp; Perks:</strong> {escape(w["fixed_mod"])} &mdash; {escape(w["fixed_perks"])}</p>'
            f'<p><strong>Best Slayers:</strong> {escape(w["best_for"])}</p>'
            f"{links_p}"
            "</article>"
        )

    faqs = [
        {
            "q": "How many Legendary weapons are in Dead Island 2?",
            "a": f"Dead Island 2 has {base_count} Legendary weapons in the base game plus {sola_count} Legendary weapons in the SoLA expansion ({base_count + sola_count} total Legendary-tier weapons), alongside {haus_count} named unique Superior weapons in the Haus expansion ({len(weapons)} tracked above).",
        },
        {
            "q": "Which quest gives Krakatoa in Dead Island 2?",
            "a": "Krakatoa is unlocked by completing the post-game Missing Persons Lost & Found quest Missing: Steve from the Serling Hotel board on Ocean Avenue—not The Clean and the Snatch (which awards a Superior Electrocutor Officer's Sword instead).",
            "link_href": f"{BASE}lost-and-found-quests/?q=Missing%3A+Steve#lf-missing-steve",
            "link_label": "See Missing: Steve in Lost & Found Guide",
        },
        {
            "q": "Can you get Legendary weapons before finishing the main story?",
            "a": "Yes. Blood Rage (Fool's Gold on The Pier) and Bodycount ([REDACTED] at Venice Beach) unlock during late campaign progression, and SoLA's The Ripper plus Haus's unique weapons can be unlocked before Hollywood Ending.",
            "link_href": f"{BASE}dlc-order-haus-sola/",
            "link_label": "See exact DLC & campaign unlock order",
        },
        {
            "q": "Do Legendary weapons carry over into Patch 6 New Game Plus?",
            "a": "Yes, as long as they are in your Slayer's active backpack inventory. Weapons left inside the Storage Locker do not carry over into NG+—withdraw every Legendary and DLC weapon before exporting your Slayer.",
            "link_href": f"{BASE}new-game-plus-revenants/#ngplus-rules",
            "link_label": "Read full NG+ carry-over rules",
        },
    ]

    next_actions = action_strip(
        "Filter by Expansion & Related Trackers",
        [
            (f"Base {base_count} Legendaries", f"{BASE}legendary-weapons/?source=Base+Game#weapon-table"),
            (f"SoLA DLC ({sola_count})", f"{BASE}legendary-weapons/?source=SoLA+DLC#weapon-table"),
            (f"Haus DLC ({haus_count})", f"{BASE}legendary-weapons/?source=Haus+DLC#weapon-table"),
            ("All 15 Lost & Found Quests", f"{BASE}lost-and-found-quests/"),
            ("Haus & SoLA DLC Order", f"{BASE}dlc-order-haus-sola/"),
        ],
    )

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Legendary Weapons", f"{BASE}legendary-weapons/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Legendary Weapons</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>Dead Island 2 Legendary Weapons: All {len(weapons)} Base &amp; DLC Locations</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {base_count} Base Legendaries &middot; {sola_count} SoLA Legendaries &middot; {haus_count} Haus Uniques</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        f"  <p>Dead Island 2 features <strong>{base_count} base-game Legendaries</strong>, <strong>{sola_count} SoLA DLC Legendaries</strong>, and <strong>{haus_count} Haus DLC named Superior weapons</strong> ({len(weapons)} total below). Use the filter bar to sort by expansion, weapon type, or unlock stage—and click <strong>Copy Share Link</strong> to bookmark any filtered view.</p>\n"
        "</div>\n"
        f"{next_actions}\n"
        '<div class="tool-bar filter-bar" data-filter-tool data-table="weapon-table">\n'
        '  <div class="tool-field"><label for="wp-q">Search Weapon, Quest or Zone</label><input id="wp-q" type="search" data-filter="search" placeholder="e.g. Krakatoa, Bodycount, Pier..."></div>\n'
        '  <div class="tool-field"><label for="wp-source">Source</label><select id="wp-source" data-filter="source"><option value="">All Sources</option><option value="Base Game">Base Game</option><option value="SoLA DLC">SoLA DLC</option><option value="Haus DLC">Haus DLC</option></select></div>\n'
        '  <div class="tool-field"><label for="wp-cat">Category</label><select id="wp-cat" data-filter="category"><option value="">All Types</option><option value="Melee">Melee</option><option value="Ranged">Ranged</option></select></div>\n'
        '  <div class="tool-field"><label for="wp-sort">Sort By</label><select id="wp-sort" data-sort data-default="rank"><option value="rank">Default Order</option><option value="name">Name (A-Z)</option></select></div>\n'
        '  <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '  <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'  <p class="tool-count" data-count data-noun="Weapons" aria-live="polite" style="flex-basis:100%;">Showing {len(weapons)} of {len(weapons)} Weapons</p>\n'
        '  <p class="share-status" data-share-status aria-live="polite"></p>\n'
        "</div>\n"
        '<div class="table-wrap"><table id="weapon-table" class="data-table"><thead><tr><th>Weapon</th><th>Source &amp; Tier</th><th>Type</th><th>Quest &amp; Zone</th><th>Unlock Stage</th><th>Fixed Mod &amp; Perks</th><th>Best Slayers</th></tr></thead><tbody>'
        + "".join(rows)
        + f'<tr class="empty-row" hidden><td colspan="7">No weapons match your filter. Click Reset to show all {len(weapons)} weapons.</td></tr></tbody></table></div>\n'
        '<section id="weapon-details">\n'
        f"  <h2>All {len(weapons)} Unlock Steps &amp; Slayer Pairings</h2>\n"
        f'  <div class="card-grid">{"".join(cards)}</div>\n'
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = f"Dead Island 2 Legendary Weapons: All {len(weapons)} Base & DLC Locations"
    desc = f"Filterable database of all {base_count} base-game Legendaries, {sola_count} SoLA Legendaries, and {haus_count} Haus unique weapons in Dead Island 2 with exact quests and fixed perks."
    return shell(f"{BASE}legendary-weapons/", title, desc, main_html, "/assets/dead-island-2/promo/steam-la-800.webp", fmt="database", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_lost_and_found(data):
    """Core F4 Database + zero-storage URL shareable checklist for all 15 Lost & Found quests."""
    quests = data["lost_and_found"]
    weapons_by_id = {w["id"]: w for w in data["weapons"]}
    weapon_q_count = sum(1 for q in quests if q["quest_type"] == "Weapon Quest")
    missing_q_count = sum(1 for q in quests if q["quest_type"] == "Missing Person")
    zones = sorted({q["start_zone"] for q in quests})
    zone_opts = "".join(f'<option value="{escape(z)}">{escape(z)}</option>' for z in zones)

    check_pills = "".join(
        f'<label class="check-pill">'
        f'<input type="checkbox" data-check-id="{q["order"]}">'
        f'<span><strong>#{q["order"]} {escape(q["name"])}</strong>'
        f'<small>{escape(q["quest_type"])} &middot; {escape(q["start_zone"])}</small></span></label>'
        for q in quests
    )

    rows = []
    for q in quests:
        leg_id = q.get("legendary_id")
        if leg_id and leg_id in weapons_by_id:
            w = weapons_by_id[leg_id]
            name_cell = (
                f'<div class="entity-cell">{img_tag(w["icon"], alt="", eager=(q["order"] <= 4))}'
                f'<div><strong>#{q["order"]} {escape(q["name"])}</strong><br><small>Awards Legendary: '
                f'<a href="{BASE}legendary-weapons/?q={quote_plus(w["name"])}#weapon-{leg_id}">{escape(w["name"])}</a></small></div></div>'
            )
        else:
            name_cell = f'<strong>#{q["order"]} {escape(q["name"])}</strong>'
        badge_cls = "badge-s" if q["quest_type"] == "Weapon Quest" else "badge-b"
        rows.append(
            f'<tr id="lf-{q["id"]}" data-item="1" data-order="{q["order"]}" data-rank="{q["order"]}" '
            f'data-name="{escape(q["name"])}" data-type="{escape(q["quest_type"])}" data-zone="{escape(q["start_zone"])}">'
            f'<td data-label="Quest">{name_cell}</td>'
            f'<td data-label="Category"><span class="badge {badge_cls}">{escape(q["quest_type"])}</span></td>'
            f'<td data-label="Start &amp; Target Zone"><strong>{escape(q["start_zone"])}</strong><br><small>&rarr; {escape(q["target_zone"])}</small></td>'
            f'<td data-label="How to Start">{escape(q["start_trigger"])}</td>'
            f'<td data-label="Reward"><strong>{escape(q["reward"])}</strong></td>'
            f'<td data-label="Key Solution">{escape(q["key_tip"])}</td>'
            "</tr>"
        )

    next_actions = action_strip(
        "Filter Quests & Jump to Weapon Rewards",
        [
            ("Shareable 15-Quest Checklist", "#lf-tracker"),
            (f"Only {weapon_q_count} Weapon Quests", f"{BASE}lost-and-found-quests/?type=Weapon+Quest#lf-table"),
            (f"Only {missing_q_count} Missing Persons", f"{BASE}lost-and-found-quests/?type=Missing+Person#lf-table"),
            ("Legendary Weapons Database", f"{BASE}legendary-weapons/?source=Base+Game#weapon-table"),
            ("DLC Order & Early Guns", f"{BASE}dlc-order-haus-sola/"),
        ],
    )

    faqs = [
        {
            "q": "Can any Lost & Found quests be missed in Dead Island 2?",
            "a": f"No. All {len(quests)} base-game Lost & Found quests ({weapon_q_count} Weapon Quests and {missing_q_count} Missing Persons posters) remain available in free-roam after completing Hollywood Ending.",
        },
        {
            "q": "How do you get inside Muscle Beach Nutrition for Missing: Pablo?",
            "a": "Go behind Muscle Beach Nutrition to find the empty back-alley breaker box, then walk east to the Venice Autos garage office, grab the Circuit Breaker off the shelf, and plug it into the alley box to open the rear shutter.",
        },
        {
            "q": "What is the code for Missing: Nadia in The Metro?",
            "a": "You cannot type Nadia's keypad code manually ahead of time. Read Nadia's Map next to her locked Metro door and inspect all four spray-painted digits around the tunnels; your Slayer automatically compiles Nadia's Combination to open the door and Nadia's Thank You Safe.",
        },
        {
            "q": "Which Lost & Found quests reward Legendary weapons?",
            "a": "Four base-game Lost & Found quests award Legendaries: Fool's Gold (Blood Rage), [REDACTED] (Bodycount), Drunk and Disorderly (Party Starter), and Missing: Steve (Krakatoa). The Clean and the Snatch gives a Superior Electrocutor Officer's Sword instead.",
            "link_href": f"{BASE}legendary-weapons/?source=Base+Game#weapon-table",
            "link_label": "Compare all 8 base Legendary weapons",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("Lost & Found Quests", f"{BASE}lost-and-found-quests/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>Lost &amp; Found Quests</span></nav>\n'
        '<div class="page-head">\n'
        f"  <h1>Dead Island 2 Lost &amp; Found Quests: All {len(quests)} Locations &amp; Rewards</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; {weapon_q_count} Weapon Quests &middot; {missing_q_count} Missing Persons &middot; Zero Missables</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        f"  <p>Dead Island 2 includes <strong>{len(quests)} base-game Lost &amp; Found quests</strong>: <strong>{weapon_q_count} Weapon Scavenger Hunts</strong> (complete 5 for <em>Sharpest Tool in the Box</em>) and <strong>{missing_q_count} Missing Persons posters</strong> on the Serling Hotel board in Ocean Avenue (complete all {missing_q_count} for <em>Sole Survivor</em>). None are permanently missable, and four reward base Legendary weapons (Blood Rage, Bodycount, Party Starter, and Krakatoa).</p>\n"
        "</div>\n"
        f"{next_actions}\n"
        '<section id="all-quests">\n'
        f"  <h2>All {len(quests)} Lost &amp; Found Quests (Filterable Database)</h2>\n"
        '<nav class="toc-bar" aria-label="On this page"><a href="#lf-table">All 15 Quests</a><a href="#lf-tracker">Shareable Checklist</a><a href="#stuck-puzzles">Muscle Beach &amp; Nadia Fixes</a><a href="#legendary-links">4 Legendary Rewards</a><a href="#faq">FAQ</a></nav>\n'
        '<div class="tool-bar filter-bar" data-filter-tool data-table="lf-table">\n'
        '  <div class="tool-field"><label for="lf-q">Search Quest, Reward or Zone</label><input id="lf-q" type="search" data-filter="search" placeholder="e.g. Nadia, Pablo, Bodycount, Steve..."></div>\n'
        '  <div class="tool-field"><label for="lf-type">Category</label><select id="lf-type" data-filter="type"><option value="">All Categories</option><option value="Weapon Quest">Weapon Quest (6)</option><option value="Missing Person">Missing Person (9)</option></select></div>\n'
        f'  <div class="tool-field"><label for="lf-zone">Start Zone</label><select id="lf-zone" data-filter="zone"><option value="">All Start Zones</option>{zone_opts}</select></div>\n'
        '  <div class="tool-field"><label for="lf-sort">Sort By</label><select id="lf-sort" data-sort data-default="order"><option value="order">Recommended Order</option><option value="name">Name (A-Z)</option></select></div>\n'
        '  <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '  <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'  <p class="tool-count" data-count data-noun="Lost &amp; Found Quests" aria-live="polite" style="flex-basis:100%;">Showing {len(quests)} of {len(quests)} Lost &amp; Found Quests</p>\n'
        '  <p class="share-status" data-share-status aria-live="polite"></p>\n'
        "</div>\n"
        '<div class="table-wrap"><table id="lf-table" class="data-table"><thead><tr><th>Quest</th><th>Category</th><th>Zone Route</th><th>Start Trigger</th><th>Reward</th><th>Key Solution</th></tr></thead><tbody>'
        + "".join(rows)
        + f'<tr class="empty-row" hidden><td colspan="6">No Lost &amp; Found quests match your filter. Click Reset to show all {len(quests)} quests.</td></tr></tbody></table></div>\n'
        "</section>\n"
        '<section id="lf-tracker" class="checklist-box" data-checklist-tracker data-param="done" data-noun="Lost &amp; Found Quests Cleared" data-milestone="Sharpest Tool + Sole Survivor Ready">\n'
        "  <h2>Interactive Shareable 15-Quest Progress Checklist</h2>\n"
        '  <div class="checklist-top">\n'
        f'    <div class="checklist-meter" data-check-count>0 / {len(quests)} Lost &amp; Found Quests Cleared ({len(quests)} remaining)</div>\n'
        '    <div class="checklist-actions">\n'
        '      <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '      <button type="button" class="tool-reset" data-check-reset>Reset Checklist</button>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="progress-track" aria-hidden="true"><div class="progress-fill" data-check-bar></div></div>\n'
        f'  <div class="check-grid">{check_pills}</div>\n'
        '  <p class="share-status" data-share-status aria-live="polite" style="margin-top:8px;"></p>\n'
        "</section>\n"
        '<section id="stuck-puzzles">\n'
        "  <h2>Top 2 Stuck Puzzles: Muscle Beach Nutrition &amp; Nadia's Code</h2>\n"
        '  <div class="card-grid">\n'
        '    <article class="info-card">\n'
        "      <h3>1. Missing: Pablo &mdash; Entering Muscle Beach Nutrition</h3>\n"
        "      <ol>\n"
        "        <li>Walk around to the fenced back alley behind Muscle Beach Nutrition in Venice Beach to spot the empty Circuit Breaker box.</li>\n"
        "        <li>Head slightly east to the mechanics shop <strong>Venice Autos</strong> and enter its side office.</li>\n"
        "        <li>Pick up the <strong>Circuit Breaker</strong> off the office shelves, carry it back to the alley, and plug it in to open the rear shutter doors.</li>\n"
        "      </ol>\n"
        "    </article>\n"
        '    <article class="info-card">\n'
        "      <h3>2. Missing: Nadia &mdash; 4-Digit Metro Keypad Code</h3>\n"
        "      <ol>\n"
        "        <li>Inspect the note beside Nadia's locked room in <strong>The Metro</strong> to pick up <strong>Nadia's Map</strong>.</li>\n"
        "        <li>Visit all four marked spots in the tunnels and inspect the spray-painted digits (your Slayer logs <strong>Nadia's Combination</strong> automatically).</li>\n"
        "        <li>Interact with the keypad to unlock the room, defeat the Screamer and Crusher inside, and loot <strong>Nadia's Thank You Safe</strong> for the Superior Ranged Impactor Mod blueprint.</li>\n"
        "      </ol>\n"
        "    </article>\n"
        "  </div>\n"
        f'  <figure class="shot">{img_tag("/assets/dead-island-2/frames/bel-air-goat-pen-800.webp", alt="Bel-Air residential mansion landmarks near early Dead Island 2 Lost and Found and safe key routes")}</figure>\n'
        "</section>\n"
        '<section id="legendary-links">\n'
        "  <h2>Lost &amp; Found Quests That Drop Legendary Weapons</h2>\n"
        '  <p class="prose">Four of the eight base-game Legendaries come directly from Lost &amp; Found quests. Click any weapon below to open its full perk breakdown and Slayer pairings in our filtered database:</p>\n'
        '  <div class="weapon-strip">'
        + "".join(
            f'<a class="weapon-chip" href="{BASE}legendary-weapons/?q={quote_plus(weapons_by_id[lid]["name"])}#weapon-{lid}">'
            f'{img_tag(weapons_by_id[lid]["icon"], alt="")}<span>{escape(weapons_by_id[lid]["name"])} ({escape(weapons_by_id[lid]["quest"])})</span></a>'
            for lid in ("blood-rage", "bodycount", "party-starter", "krakatoa")
        )
        + "</div>\n"
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = f"Dead Island 2 Lost & Found Quests: All {len(quests)} Locations Guide"
    desc = f"Filterable checklist for all {len(quests)} Dead Island 2 Lost & Found quests ({weapon_q_count} Weapon Hunts + {missing_q_count} Missing Persons), Muscle Beach Nutrition breaker, and Nadia's code."
    return shell(f"{BASE}lost-and-found-quests/", title, desc, main_html, "/assets/dead-island-2/frames/bel-air-goat-pen-800.webp", fmt="location", tools=True, extra_ld=bc), [f["q"] for f in faqs]


def build_dlc_order(data):
    """Core F8 progression guide covering Haus & SoLA DLC order, Early Guns, Peggy, Dirge boss & NG+ handoff."""
    dlc = data["dlc_guide"]
    weapons_by_id = {w["id"]: w for w in data["weapons"]}

    order_rows = "".join(
        f'<tr><td data-label="Step"><strong>Step {r["step"]}</strong></td>'
        f'<td data-label="Phase"><strong>{escape(r["phase"])}</strong></td>'
        f'<td data-label="Unlock &amp; Milestone">{escape(r["milestone"])}</td>'
        f'<td data-label="Why This Order">{escape(r["why"])}</td></tr>'
        for r in dlc["recommended_order"]
    )

    exp_cards = []
    for ex in dlc["expansions"]:
        chips = "".join(
            f'<a class="weapon-chip" href="{BASE}legendary-weapons/?source={quote_plus(ex["weapons_filter"])}#weapon-{wid}">'
            f'{img_tag(weapons_by_id[wid]["icon"], alt="")}<span>{escape(weapons_by_id[wid]["name"])}</span></a>'
            for wid in ex["weapon_ids"]
            if wid in weapons_by_id
        )
        exp_cards.append(
            f'<article class="info-card">'
            f'<h3>{escape(ex["name"])} <span class="badge badge-a">{escape(ex["release"])}</span></h3>'
            f'<p><strong>Unlock Requirement:</strong> {escape(ex["unlock_quest"])}</p>'
            f'<p><strong>Where to Start:</strong> {escape(ex["entry_point"])}</p>'
            f'<p><strong>Key Additions:</strong> {escape(ex["highlight"])}</p>'
            f'<div class="weapon-strip">{chips}</div>'
            f'<p style="margin-top:10px;"><a href="{BASE}legendary-weapons/?source={quote_plus(ex["weapons_filter"])}#weapon-table">Filter all {escape(ex["name"])} weapons &rarr;</a></p>'
            "</article>"
        )

    milestone_rows = "".join(
        f'<tr><td data-label="Unlock"><strong>{escape(m["topic"])}</strong></td>'
        f'<td data-label="Exact Mission">{escape(m["quest"])}</td>'
        f'<td data-label="How It Works">{escape(m["detail"])}</td></tr>'
        for m in dlc["milestones"]
    )

    next_actions = action_strip(
        "Jump to DLC Weapons, Builds & NG+ Prep",
        [
            ("Filter Haus Weapons (3)", f"{BASE}legendary-weapons/?source=Haus+DLC#weapon-table"),
            ("Filter SoLA Weapons (2)", f"{BASE}legendary-weapons/?source=SoLA+DLC#weapon-table"),
            ("NG+ & 10 Revenants", f"{BASE}new-game-plus-revenants/"),
            ("All 15 Lost & Found Quests", f"{BASE}lost-and-found-quests/"),
            ("Ryan NG+ Tank Build", f"{BASE}ryan-build/"),
            ("Jacob NG+ DPS Build", f"{BASE}jacob-build/"),
        ],
    )

    faqs = [
        {
            "q": "When should you play Haus and SoLA DLC in Dead Island 2?",
            "a": "Unlock firearms first during Justifiable Zombicide, then play Haus mid-campaign (or right after the story) for the K-rossbow and melee uniques. Save SoLA for post-game after Hollywood Ending because Whippers, Clotters, and The Dirge hit hard; buy The Ripper from Grace's vending machine during Bad Vibrations and claim Sawblade Launcher from Grace after The Sound of Violence before starting NG+.",
        },
        {
            "q": "How do you start the Haus DLC in Dead Island 2?",
            "a": "Complete Room Service for Major Booker and report back at Emma Jaunt's Mansion in Bel-Air (The Chosen One). An orange invitation icon appears near the backyard tennis court behind Emma's Mansion—interact with it to begin The Invitation.",
        },
        {
            "q": "How do you start the SoLA DLC in Dead Island 2?",
            "a": "Advance the main story to Beach Offensive in Venice Beach, then interact with any safehouse Fast Travel map board (such as the Blue Crab Grill) and travel to SoLA to launch Bad Vibrations.",
        },
        {
            "q": "When do you get your first gun in Dead Island 2?",
            "a": "Guns unlock during Main Quest #10, Justifiable Zombicide, right after rescuing Michael Anders at Monarch Studios. Meet Sam B in Beverly Hills to open his gun room and claim your first Sporting Rifle.",
        },
        {
            "q": "How do you beat The Dirge final boss in SoLA?",
            "a": "Overload the Mood Speakers around the arena by defeating zombies near them to generate an Orgone Ball. Watch for the red beam connecting the main speaker to The Dirge, throw the Orgone Ball at him during that cue to strip his immunity, and punish him with Cremator (fire) melee attacks rather than guns.",
        },
    ]

    bc = breadcrumb_ld([("Dead Island 2", BASE), ("DLC Order: Haus & SoLA", f"{BASE}dlc-order-haus-sola/")])
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Dead Island 2</a> <span>&rsaquo;</span> <span>DLC Order: Haus &amp; SoLA</span></nav>\n'
        '<div class="page-head">\n'
        "  <h1>Dead Island 2 DLC Order: How to Start Haus, SoLA &amp; Early Guns</h1>\n"
        f'  <p class="byline">Megabonk.org &middot; Updated {data["updated_display"]} &middot; Base Campaign &rarr; Haus &rarr; SoLA &rarr; Patch 6 NG+</p>\n'
        "</div>\n"
        '<div class="answer-box">\n'
        "  <p><strong>Best Play Order (Base &rarr; DLC &rarr; Patch 6 NG+):</strong></p>\n"
        '  <ol class="step-list" style="margin-bottom:0;">\n'
        "    <li><strong>Reach Justifiable Zombicide &amp; The Red Mist:</strong> Unlock firearms from Sam B and Fast Travel boards before starting expansions.</li>\n"
        "    <li><strong>Clear Haus DLC:</strong> Inspect the orange invitation behind Emma Jaunt's Mansion after Room Service for Major Booker / The Chosen One.</li>\n"
        "    <li><strong>Finish Hollywood Ending:</strong> Claim Emma's Wrath (and grab Peggy anytime after mid-campaign Fast Travel via Curtis's Creature Comforts side quest).</li>\n"
        "    <li><strong>Clear SoLA DLC:</strong> Fast-travel via the Blue Crab board (unlocked at Beach Offensive), buy The Ripper from Grace's vending machine during Bad Vibrations, and claim Sawblade Launcher from Grace after The Sound of Violence.</li>\n"
        "    <li><strong>Prep &amp; Launch Patch 6 NG+:</strong> Move best weapons out of your Storage Locker into your backpack before exporting your Slayer.</li>\n"
        "  </ol>\n"
        "</div>\n"
        f"{next_actions}\n"
        '<nav class="toc-bar" aria-label="On this page"><a href="#play-order">5-Step Order</a><a href="#unlock-table">Haus vs SoLA Starts</a><a href="#early-guns">Early Guns, Fast Travel &amp; Peggy</a><a href="#dirge-boss">The Dirge Boss Guide</a><a href="#faq">FAQ</a></nav>\n'
        '<section id="play-order">\n'
        "  <h2>Recommended Campaign, DLC &amp; NG+ Play Order</h2>\n"
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Step</th><th>Phase</th><th>Unlock &amp; Milestone</th><th>Why This Order Works</th></tr></thead><tbody>'
        + order_rows
        + "</tbody></table></div>\n"
        "</section>\n"
        '<section id="unlock-table">\n'
        "  <h2>How to Start Haus &amp; SoLA (Exact Entry Points &amp; DLC Weapons)</h2>\n"
        f'  <div class="card-grid">{"".join(exp_cards)}</div>\n'
        f'  <figure class="shot">{img_tag("/assets/dead-island-2/promo/steam-la-800.webp", alt="Los Angeles coastal skyline in Dead Island 2 connecting Bel-Air, Venice Beach, Haus, and SoLA zones")}</figure>\n'
        "</section>\n"
        '<section id="early-guns">\n'
        "  <h2>Early Guns, Fast Travel &amp; Peggy Rifle Unlock Milestones</h2>\n"
        '  <p class="prose">Three major progression spikes catch returning and new players off guard. Use the exact mission milestones below instead of combing Bel-Air for guns that do not drop yet:</p>\n'
        '  <div class="table-wrap"><table class="data-table"><thead><tr><th>Progression Milestone</th><th>Exact Mission</th><th>How to Unlock</th></tr></thead><tbody>'
        + milestone_rows
        + "</tbody></table></div>\n"
        "</section>\n"
        '<section id="dirge-boss">\n'
        "  <h2>How to Beat The Dirge (SoLA Final Boss)</h2>\n"
        '  <p class="prose">The Dirge stays immune to normal hits while shielded and takes reduced damage from firearms until you break his immunity with the arena\'s speaker cue:</p>\n'
        '  <ol class="step-list">\n'
        "    <li><strong>Overload the Mood Speakers:</strong> Bait regular infected near the glowing Mood Speakers around the festival grounds and defeat them to charge each speaker until it spawns an <strong>Orgone Ball</strong>.</li>\n"
        "    <li><strong>Watch for the Main Speaker Red Beam &amp; Throw:</strong> Pick up the Orgone Ball and wait for the <strong>red beam</strong> linking the main speaker to The Dirge—hurl the Orgone Ball at him on that cue to strip his immunity.</li>\n"
        "    <li><strong>Punish with Fire (Cremator) Melee:</strong> Switch to a Cremator weapon (such as Krakatoa, Party Starter, or a modded melee blade) during the vulnerable window—fire outpaces firearms here.</li>\n"
        "    <li><strong>Keep Moving Against Adds:</strong> Whippers and Clotters spawn during later phases; keep Safety First, The Limb Reaper, and Born Survivor slotted so you never get trapped against stage walls.</li>\n"
        "  </ol>\n"
        f'  <figure class="shot">{img_tag("/assets/dead-island-2/icons/modes/neighborhood-watch.webp", alt="Dead Island 2 endgame action art leading into Patch 6 New Game Plus and Neighborhood Watch")}</figure>\n'
        "</section>\n"
        + faq_section(faqs)
        + '<section class="related-wrap" aria-labelledby="rel-h"><h2 id="rel-h">Related Dead Island 2 Guides</h2><div class="related-grid"></div></section>'
    )

    title = "Dead Island 2 DLC Order: Start Haus, SoLA & Early Guns"
    desc = "Exact Dead Island 2 DLC play order: how to start Haus and SoLA, unlock early guns and Fast Travel, earn Peggy, beat The Dirge, and prep gear for Patch 6 NG+."
    return shell(f"{BASE}dlc-order-haus-sola/", title, desc, main_html, "/assets/dead-island-2/promo/steam-la-800.webp", fmt="beginner", tools=False, extra_ld=bc), [f["q"] for f in faqs]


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

    next_actions = action_strip(
        "Next Early-Game Guides After Leaving the Plane",
        [
            ("Best Starter Slayers", f"{BASE}character-tier-list/?role=beginner#slayer-stats-table"),
            ("Ryan Tank Build", f"{BASE}ryan-build/"),
            ("Jacob DPS Build", f"{BASE}jacob-build/"),
            ("When Early Guns Unlock", f"{BASE}dlc-order-haus-sola/#early-guns"),
            ("All 15 Lost & Found Quests", f"{BASE}lost-and-found-quests/"),
        ],
    )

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
        f"{next_actions}\n"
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
        f'  <p class="prose">Right after leaving the plane crash and reaching Bel-Air, new players hit three frequent exploration roadblocks. Once you clear Bel-Air, see our <a href="{BASE}dlc-order-haus-sola/#early-guns">Early Guns &amp; DLC progression guide</a> and <a href="{BASE}lost-and-found-quests/">all 15 Lost &amp; Found quests</a>:</p>\n'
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

    check_pills = "".join(
        f'<label class="check-pill">'
        f'<input type="checkbox" data-check-id="{r["order"]}">'
        f'<span><strong>#{r["order"]} {escape(r["name"])}</strong>'
        f'<small>{escape(r["district"])} &middot; {escape(r["variant"])}</small></span></label>'
        for r in revenants
    )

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

    next_actions = action_strip(
        "Patch 6 NG+ Prep & Filtered Boss Views",
        [
            ("10-Boss Kill Checklist", "#revenant-tracker"),
            (f"Only {named_rev_drops} 4-Perk Drops", f"{BASE}new-game-plus-revenants/?droptype=4-Perk+Unique#revenant-table"),
            ("Ryan NG+ Tank Build", f"{BASE}ryan-build/"),
            ("Jacob NG+ DPS Build", f"{BASE}jacob-build/"),
            ("DLC Order Before NG+", f"{BASE}dlc-order-haus-sola/"),
        ],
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
        f"{next_actions}\n"
        '<section id="revenant-list">\n'
        f"  <h2>All {len(revenants)} Revenant Locations &amp; 4-Perk Weapon Drops</h2>\n"
        '<div class="tool-bar filter-bar" data-filter-tool data-table="revenant-table">\n'
        '  <div class="tool-field"><label for="rev-q">Search Revenant, Drop or District</label><input id="rev-q" type="search" data-filter="search" placeholder="e.g. The Maw, Bloodletter, Pier..."></div>\n'
        f'  <div class="tool-field"><label for="rev-dist">District</label><select id="rev-dist" data-filter="district"><option value="">All Districts</option>{district_opts}</select></div>\n'
        '  <div class="tool-field"><label for="rev-drop">Drop Type</label><select id="rev-drop" data-filter="droptype"><option value="">All Drops</option><option value="4-Perk Unique">4-Perk Unique</option><option value="Standard">Standard</option></select></div>\n'
        '  <div class="tool-field"><label for="rev-sort">Sort By</label><select id="rev-sort" data-sort data-default="order"><option value="order">Campaign Route Order</option><option value="name">Name (A-Z)</option></select></div>\n'
        '  <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '  <button type="button" class="tool-reset" data-reset>Reset</button>\n'
        f'  <p class="tool-count" data-count data-noun="Revenants" aria-live="polite" style="flex-basis:100%;">Showing {len(revenants)} of {len(revenants)} Revenants</p>\n'
        '  <p class="share-status" data-share-status aria-live="polite"></p>\n'
        "</div>\n"
        '<div class="table-wrap"><table id="revenant-table" class="data-table"><thead><tr><th>Revenant &amp; Variant</th><th>District</th><th>Spawn Location</th><th>Weapon Drop</th><th>Combat Tip</th></tr></thead><tbody>'
        + "".join(rev_rows)
        + f'<tr class="empty-row" hidden><td colspan="5">No Revenants match your filter. Click Reset to show all {len(revenants)} bosses.</td></tr></tbody></table></div>\n'
        "</section>\n"
        f'<section id="revenant-tracker" class="checklist-box" data-checklist-tracker data-param="killed" data-noun="Revenants Slain" data-milestone="Shoulda Stayed Dead Unlocked">\n'
        "  <h2>Interactive Shoulda Stayed Dead Kill Checklist</h2>\n"
        '  <div class="checklist-top">\n'
        f'    <div class="checklist-meter" data-check-count>0 / {len(revenants)} Revenants Slain ({len(revenants)} remaining)</div>\n'
        '    <div class="checklist-actions">\n'
        '      <button type="button" class="tool-share" data-share-link>Copy Share Link</button>\n'
        '      <button type="button" class="tool-reset" data-check-reset>Reset Checklist</button>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="progress-track" aria-hidden="true"><div class="progress-fill" data-check-bar></div></div>\n'
        f'  <div class="check-grid">{check_pills}</div>\n'
        '  <p class="share-status" data-share-status aria-live="polite" style="margin-top:8px;"></p>\n'
        "</section>\n"
        '<section id="ngplus-rules">\n'
        "  <h2>Patch 6 New Game Plus Carry-Over Rules (Storage Locker Warning)</h2>\n"
        f'  <p class="prose">Your original Standard save remains available after exporting a Slayer to NG+, but re-importing the same Slayer into NG+ again overwrites your previous NG+ run progress. Finish <a href="{BASE}dlc-order-haus-sola/">Haus and SoLA DLC</a> first so you bring The Ripper and Sawblade Launcher in your backpack.</p>\n'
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
        f"  <p>Patch 6 New Game Plus carry-over rules, Patch 7 release notes, and platform availability are checked against official Deep Silver / PLAION announcements and storefront documentation. Slayer internal stat tables, Legendary and DLC weapon unlock steps, Lost &amp; Found quest solutions, and Revenant spawn details are cross-checked against multi-source community documentation as of {data['updated_display']}. Slayer tier placements reflect editorial synthesis of published community guides and tier discussions.</p>\n"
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
        f'  <p>The Dead Island 2 guide page you requested does not exist. Start from the <a href="{BASE}">Dead Island 2 Guide Hub</a> or jump directly to the <a href="{BASE}character-tier-list/">Character Tier List</a>, <a href="{BASE}best-builds/">Best Builds</a>, <a href="{BASE}ryan-build/">Ryan Build</a>, <a href="{BASE}jacob-build/">Jacob Build</a>, or <a href="{BASE}legendary-weapons/">Legendary Weapons database</a>.</p>\n'
        "</div>\n"
    )

    return (
        shell(f"{BASE}about/", "About This Dead Island 2 Guide", "Editorial scope, Patch 6 & Patch 7 data sources, and update policy for Megabonk.org's unofficial Dead Island 2 section.", about_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", trust=True),
        shell(f"{BASE}contact/", "Contact & Corrections for Dead Island 2 Guides", "Report Dead Island 2 weapon quest corrections, patch updates, or build feedback to Megabonk.org.", contact_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", trust=True),
        shell(f"{BASE}404.html", "Page Not Found — Dead Island 2 Guide", "The requested Dead Island 2 guide page could not be found.", e404_html, "/assets/dead-island-2/promo/hero-di2-1280.webp", error=True),
    )


def patch_privacy(data):
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="dead-island-2">Dead Island 2 guides and local tools</h2>'
        f'<p>Updated {data["updated_display"]}. The Dead Island 2 Slayer stat comparison table, build switcher, Legendary weapons tracker, Lost &amp; Found quest checklist, and NG+ Revenants tracker run locally in your browser using URL query parameters and do not use cookies, localStorage, or custom API requests, and do not connect to Deep Silver, PROS, or Epic Online Services. Because Megabonk.org loads site-wide pageview analytics (GA4 and Umami) on guide pages, opening or updating URLs with query parameters (such as ?q=, ?slayer=, ?done=, or ?killed=) may include those non-personal query strings in standard pageview analytics. Ordinary Dead Island 2 guide pages inherit Megabonk.org\'s existing site advertising (NitroPay) and analytics services described above; section About, Contact, and 404 pages carry no advertising. External links to deepsilver.com, deadisland.com, and Steam open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="dead-island-2">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s, n = pat.subn(block, s, count=1)
        if n < 1:
            raise RuntimeError("Failed to patch #dead-island-2 section in privacy-policy.html")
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
        "dead-island-2/lost-and-found-quests/index.html",
        "dead-island-2/new-game-plus-revenants/index.html",
    ]
    entry = {
        "id": "dead-island-2-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-30 Dead Island 2 /buquan local Slayer stat table, Base/NG+ build switcher, Legendary weapon filter, Lost & Found checklist & NG+ Revenant kill tracker; zero network or storage.",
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


def register_seo_and_pages_list(data, faq_map):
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
                f"Visible FAQ and FAQPage JSON-LD share one source in build_dead_island_2.py ({data['updated']})."
                if qs
                else f"No FAQPage schema applied on this page ({data['updated']})."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'dead-island-2').rglob('*.html')) "
            "if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
        ],
        cwd=ROOT,
        check=True,
    )

    pl = ROOT / "pages_list.txt"
    raw_pl = pl.read_bytes()
    pl_eol = b"\r\n" if b"\r\n" in raw_pl else b"\n"
    lines = raw_pl.decode("utf-8").splitlines()
    want_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}character-tier-list/",
        f"{SITE}{BASE}best-builds/",
        f"{SITE}{BASE}ryan-build/",
        f"{SITE}{BASE}jacob-build/",
        f"{SITE}{BASE}legendary-weapons/",
        f"{SITE}{BASE}lost-and-found-quests/",
        f"{SITE}{BASE}dlc-order-haus-sola/",
        f"{SITE}{BASE}push-on-to-the-other-survivors/",
        f"{SITE}{BASE}new-game-plus-revenants/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    prefix_url = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(lines) if ln.strip().startswith(prefix_url)), None)
    kept = [ln for ln in lines if not ln.strip().startswith(prefix_url)]
    if first_idx is None:
        new_lines = kept + want_urls
    else:
        new_lines = kept[:first_idx] + want_urls + kept[first_idx:]
    new_pl_bytes = (pl_eol.decode("utf-8").join(new_lines) + pl_eol.decode("utf-8")).encode("utf-8")
    if new_pl_bytes != raw_pl:
        pl.write_bytes(new_pl_bytes)


def build():
    data = load_data()
    email = load_contact_email()
    sync_manifest_counts(data)
    faq_map = {}

    home_html, home_qs = build_home(data)
    tier_html, tier_qs = build_tier_list(data)
    builds_html, builds_qs = build_best_builds(data)
    ryan_html, ryan_qs = build_slayer_deep_guide(data, "ryan")
    jacob_html, jacob_qs = build_slayer_deep_guide(data, "jacob")
    weapons_html, weapons_qs = build_legendary_weapons(data)
    lf_html, lf_qs = build_lost_and_found(data)
    dlc_html, dlc_qs = build_dlc_order(data)
    prologue_html, prologue_qs = build_prologue_fix(data)
    ngplus_html, ngplus_qs = build_ngplus_revenants(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("dead-island-2/index.html", home_html, home_qs),
        ("dead-island-2/character-tier-list/index.html", tier_html, tier_qs),
        ("dead-island-2/best-builds/index.html", builds_html, builds_qs),
        ("dead-island-2/ryan-build/index.html", ryan_html, ryan_qs),
        ("dead-island-2/jacob-build/index.html", jacob_html, jacob_qs),
        ("dead-island-2/legendary-weapons/index.html", weapons_html, weapons_qs),
        ("dead-island-2/lost-and-found-quests/index.html", lf_html, lf_qs),
        ("dead-island-2/dlc-order-haus-sola/index.html", dlc_html, dlc_qs),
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

    patch_privacy(data)
    sync_integrations_tools_script()

    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve().parent / "register_page.py"),
            str(ROOT),
            "dead-island-2",
            "--sync-dates",
        ],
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

    register_seo_and_pages_list(data, faq_map)
    print(
        f"Built {len(outputs)} Dead Island 2 pages "
        f"(slayers={len(data['slayers'])}, weapons={len(data['weapons'])}, "
        f"lost_and_found={len(data['lost_and_found'])}, revenants={len(data['revenants'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Dead Island 2 GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of-updated", action="store_true", help="Compatibility flag for CI zero-drift builds")
    ap.parse_args()
    build()


if __name__ == "__main__":
    main()
