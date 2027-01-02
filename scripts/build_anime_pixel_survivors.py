#!/usr/bin/env python3
"""Anime Pixel Survivors GAME_HUB generator — pure Python stdlib, single source from data/anime-pixel-survivors-{data,codes}.json."""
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

GAME = "anime-pixel-survivors"
BASE = "/anime-pixel-survivors/"
SITE = "https://megabonk.org"
BUILD_DATE = "2027-01-03"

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
    f"{GAME}/worlds-and-gamepasses/index.html",
]

TOOLS_PAGES = [
    f"{GAME}/codes/index.html",
    f"{GAME}/worlds-and-gamepasses/index.html",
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


def img_tag(web_path: str, alt: str, cls: str = "", eager: bool = False) -> str:
    w, h = image_dims(web_path)
    load_attr = 'fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{esc(cls)}"' if cls else ""
    return f'<img src="{esc(web_path)}" alt="{esc(alt)}" width="{w}" height="{h}"{cls_attr} {load_attr} decoding="async">'


def figure_shot(web_path: str, alt: str, eager: bool = False) -> str:
    return f'<figure class="aps-shot">{img_tag(web_path, alt, eager=eager)}</figure>'


def load_data() -> dict:
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_codes() -> dict:
    return json.loads((ROOT / f"data/{GAME}-codes.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    return json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))["email"]


def partition_codes(codes_data: dict, as_of: dt.date) -> tuple:
    """Dual-clock code partition: filter future added dates, split expired, and flag past review_by."""
    active, expired = [], []
    for item in codes_data.get("codes", []):
        added_str = item.get("added")
        if added_str and parse_iso_date(added_str) > as_of:
            continue
        status = str(item.get("status", "active")).lower()
        exp_str = item.get("expires_at")
        is_exp = status == "expired"
        if exp_str and parse_iso_date(exp_str) < as_of:
            is_exp = True
        if is_exp:
            expired.append(item)
        else:
            active.append(item)
    review_by = codes_data.get("review_by")
    review_overdue = bool(review_by and parse_iso_date(review_by) < as_of)
    return active, expired, review_overdue


def build_metrics(data: dict, codes_data: dict, as_of: dt.date) -> dict:
    active_codes, expired_codes, review_overdue = partition_codes(codes_data, as_of)
    passes = data["gamepasses"]
    on_sale = [p for p in passes if p.get("is_for_sale")]
    off_sale = [p for p in passes if not p.get("is_for_sale")]
    vip = next(p for p in passes if p["slug"] == "vip")
    extra_life = next(p for p in passes if p["slug"] == "extra-life")
    gear_pass = next(p for p in passes if p["slug"] == "2x-gear")
    nuke = next(b for b in data["in_run_boosts"] if b["slug"] == "nuke")
    magnet = next(b for b in data["in_run_boosts"] if b["slug"] == "magnet")
    on_sale_total_robux = sum(int(p["price_robux"] or 0) for p in on_sale)

    return {
        "checked_date": data["checked_date"],
        "updated_en": format_date_en(data["checked_date"]),
        "codes_updated": codes_data["updated"],
        "codes_updated_en": format_date_en(codes_data["updated"]),
        "review_by": codes_data["review_by"],
        "review_by_en": format_date_en(codes_data["review_by"]),
        "review_overdue": review_overdue,
        "active_codes": active_codes,
        "expired_codes": expired_codes,
        "active_codes_count": len(active_codes),
        "expired_codes_count": len(expired_codes),
        "wrong_codes_count": len(codes_data["wrong_game_codes"]),
        "update_label": data["update_label"],
        "official_url": data["official_url"],
        "group_url": data["group_url"],
        "group_name": data["group_name"],
        "group_id": data["group_id"],
        "group_members": data["group_members"],
        "place_id": data["place_id"],
        "universe_id": data["universe_id"],
        "playing": data["stats"]["playing"],
        "visits": data["stats"]["visits"],
        "favorites": data["stats"]["favorites"],
        "like_ratio": data["stats"]["like_ratio_pct"],
        "heroes_count": data["stats"]["heroes_count"],
        "worlds_count": data["stats"]["worlds_count"],
        "stages_per_world": data["stats"]["stages_per_world"],
        "total_stages": data["stats"]["total_stages"],
        "max_coop_party": data["stats"]["max_coop_party"],
        "passes_total": len(passes),
        "on_sale_count": len(on_sale),
        "off_sale_count": len(off_sale),
        "on_sale_total_robux": on_sale_total_robux,
        "vip_price": int(vip["price_robux"]),
        "vip_daily_gems": int(vip["daily_gems"]),
        "vip_silver_pct": int(vip["silver_bonus_pct"]),
        "extra_life_price": int(extra_life["price_robux"]),
        "gear_price": int(gear_pass["price_robux"]),
        "nuke_price": int(nuke["price_robux"]),
        "magnet_price": int(magnet["price_robux"]),
    }


def render_shell(
    *,
    title: str,
    description: str,
    canonical: str,
    og_image: str,
    body_classes: str,
    data_format: str,
    main_html: str,
    extra_head: str = "",
    include_ads: bool = True,
    include_tools: bool = False,
    include_hub_css: bool = False,
    noindex: bool = False,
    json_ld_list: list = None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_link = ""
    if include_hub_css:
        hub_v = asset_hash(f"assets/{GAME}/hub.css")
        hub_link = f'\n  <link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">'
    tools_tag = ""
    if include_tools:
        tools_v = asset_hash(f"assets/{GAME}/tools.js")
        tools_tag = f'\n  <script defer src="/assets/{GAME}/tools.js?v={tools_v}"></script>'
    ads_block = f"\n  {NITRO_ADS}" if include_ads else ""
    robots_meta = '<meta name="robots" content="noindex, follow">' if noindex else '<meta name="robots" content="index, follow">'
    ld_blocks = ""
    for obj in (json_ld_list or []):
        ld_blocks += f'\n  <script type="application/ld+json">{safe_json_ld(obj)}</script>'

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"  <title>{esc(title)}</title>\n"
        f'  <meta name="description" content="{esc(description)}">\n'
        f"  {robots_meta}\n"
        f'  <link rel="canonical" href="{esc(canonical)}">\n'
        f'  <meta property="og:type" content="website">\n'
        f'  <meta property="og:title" content="{esc(title)}">\n'
        f'  <meta property="og:description" content="{esc(description)}">\n'
        f'  <meta property="og:url" content="{esc(canonical)}">\n'
        f'  <meta property="og:image" content="{esc(SITE + og_image)}">\n'
        '  <meta name="twitter:card" content="summary_large_image">\n'
        '  <link rel="icon" href="/favicon.ico" sizes="any">\n'
        '  <link rel="stylesheet" href="/assets/guide-article-layout.css">\n'
        f'  <link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">{hub_link}{ads_block}{tools_tag}{ld_blocks}{extra_head}\n'
        "</head>\n"
        f'<body class="guide-layout aps-theme {esc(body_classes)}" data-format="{esc(data_format)}">\n'
        '  <a class="skip-link" href="#main-content">Skip to content</a>\n'
        '  <header class="site-header">\n'
        '    <div class="header-inner">\n'
        f'      <a class="site-brand" href="{BASE}">\n'
        f'        <img class="brand-mark" src="/assets/{GAME}/mark.svg" alt="" width="34" height="34">\n'
        '        <span class="brand-text">\n'
        '          <span class="brand-title">Anime Pixel Survivors</span>\n'
        '          <span class="brand-sub">Roblox Guide &amp; Database</span>\n'
        "        </span>\n"
        "      </a>\n"
        '      <nav class="desktop-nav" aria-label="Anime Pixel Survivors navigation"></nav>\n'
        '      <details class="nav-drawer">\n'
        '        <summary>Menu</summary>\n'
        '        <nav class="mobile-links" aria-label="Mobile navigation"></nav>\n'
        "      </details>\n"
        "    </div>\n"
        "  </header>\n"
        f'  <main id="main-content">\n{main_html}\n  </main>\n'
        '  <footer class="site-footer"></footer>\n'
        "</body>\n"
        "</html>\n"
    )


def render_faq_section(faq_pairs: list) -> str:
    items = []
    for q, a in faq_pairs:
        items.append(
            '      <div class="faq-item">\n'
            f"        <h3>{esc(q)}</h3>\n"
            f"        <p>{esc(a)}</p>\n"
            "      </div>"
        )
    return (
        '  <section id="faq">\n'
        "    <h2>Frequently Asked Questions</h2>\n"
        '    <div class="faq-list">\n'
        + "\n".join(items)
        + "\n    </div>\n"
        "  </section>"
    )


def breadcrumb_ld(items: list) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": name,
                "item": SITE + href,
            }
            for idx, (name, href) in enumerate(items)
        ],
    }


def render_breadcrumb(items: list) -> str:
    parts = []
    for idx, (name, href) in enumerate(items):
        if idx < len(items) - 1:
            parts.append(f'<a href="{esc(href)}">{esc(name)}</a>')
            parts.append('<span aria-hidden="true">/</span>')
        else:
            parts.append(f'<span aria-current="page">{esc(name)}</span>')
    return f'  <nav class="breadcrumb" aria-label="Breadcrumb">{" ".join(parts)}</nav>'


def render_action_strip(items: list) -> str:
    chips = []
    for href, icon_rel, title, sub in items:
        chips.append(
            f'    <a class="action-chip" href="{esc(href)}">\n'
            f'      {img_tag(icon_rel, "", eager=False)}\n'
            '      <span class="action-chip-text">\n'
            f"        <strong>{esc(title)}</strong>\n"
            f"        <span>{esc(sub)}</span>\n"
            "      </span>\n"
            "    </a>"
        )
    return '  <div class="action-strip" aria-label="Next steps">\n' + "\n".join(chips) + "\n  </div>"


def render_hub(data: dict, codes_data: dict, m: dict) -> tuple:
    faqs = [
        (
            "Are there any verified Anime Pixel Survivors codes right now?",
            f"No verified public codes are listed. As of {m['codes_updated_en']} ({m['update_label']}), there are {m['active_codes_count']} verified public promo codes listed for Survive and Level!'s Anime Pixel Survivors (Place {m['place_id']}). Codes like MASKSANDREAPERS belong to Anime Pixel Legends, and OPENBETA belongs to an unrelated 257-visit clone.",
        ),
        (
            "How do you get free rewards without promo codes?",
            f"Join the official {m['group_name']} Roblox group (Group {m['group_id']}) to claim the free group reward, then open minimap chests during Stage 1 to 3 runs for Silver and utility drops.",
        ),
        (
            "Is Anime Pixel Survivors the same game as Anime Pixel Legends?",
            "No. Anime Pixel Survivors is a top-down 2D pixel horde survival roguelite by Survive and Level! where attacks fire automatically across 5 worlds. Anime Pixel Legends is a separate auto-battler RPG with Tank, Healer, and DPS squads, so its codes and tier lists do not carry over.",
        ),
        (
            "Does Anime Pixel Survivors have an official Discord server link on Roblox?",
            f"No official public Discord invite is listed in the experience description or group bio for Place {m['place_id']} as of {m['updated_en']}. Be cautious of small lookalike servers named Anime Pixels Survivors; use the official {m['group_name']} Roblox group for updates.",
        ),
        (
            "How many heroes, worlds, and co-op players are in the game?",
            f"The official {m['update_label']} build features {m['heroes_count']} pixel anime heroes, {m['worlds_count']} worlds (Orc Plains, Haunted Crypt, Dark Keep, Demon Realm, and Hell) with {m['stages_per_world']} stages each ({m['total_stages']} stages total), plus co-op for up to {m['max_coop_party']} players per run.",
        ),
        (
            "Which GamePasses are currently on sale in Anime Pixel Survivors?",
            f"Only {m['on_sale_count']} of the {m['passes_total']} official GamePasses are currently On Sale: VIP ({m['vip_price']} Robux), 2x Gear ({m['gear_price']} Robux, added in Update 5), and Extra Life ({m['extra_life_price']} Robux). Auto Summon, 2x Silver, Lucky, and Hero Power are currently listed as Off-Sale in the Roblox API.",
        ),
    ]

    codes_headline = (
        f"{m['active_codes_count']} Verified Public Codes · Group Reward Active"
        if m["active_codes_count"] == 0
        else f"{m['active_codes_count']} Verified Public Codes Listed"
    )

    world_cards = []
    for w in data["worlds"]:
        world_cards.append(
            '        <div class="aps-world-pill">\n'
            f'          <span class="aps-world-num">World {w["order"]} · {w["stages"]} Stages</span>\n'
            f'          <h3>{esc(w["name"])}</h3>\n'
            f'          <p>{esc(w["focus"])}</p>\n'
            "        </div>"
        )

    lookalike_rows = []
    for g in data["lookalike_games"]:
        lookalike_rows.append(
            "        <tr>\n"
            f'          <td><strong>{esc(g["name"].replace("[🌀DARK] ", "[DARK] ").replace("[🔥UPD] ", "[UPD] ").replace("🌸 ", ""))}</strong></td>\n'
            f'          <td class="col-nowrap">{esc(g["place_id"])}</td>\n'
            f'          <td>{esc(g["codes_status"])}</td>\n'
            f'          <td>{esc(g["key_difference"])}</td>\n'
            "        </tr>"
        )

    main_html = f"""  <section class="aps-hero">
    <div class="aps-hero-inner">
      <div>
        <p class="aps-hero-kicker">
          <span class="aps-hero-tag">{esc(m["update_label"])}</span>
          <span>Roblox · Free · Unofficial Guide · Updated {esc(m["updated_en"])}</span>
        </p>
        <h1>Anime Pixel Survivors Guide &amp; Wiki</h1>
        <p class="aps-hero-lead">Verified Roblox field guide for <strong>{esc(m["group_name"])}</strong>'s 2D pixel horde-survival roguelite (Place {m["place_id"]}): public codes status, fake-code checker, 2x2 loadout loop, Boss Gate routes, all {m["worlds_count"]} worlds, and exact Robux GamePass availability.</p>
        <div class="aps-hero-metrics">
          <div class="aps-metric"><span>Public Codes</span><strong>{m["active_codes_count"]} Verified</strong></div>
          <div class="aps-metric"><span>Hero Roster</span><strong>{m["heroes_count"]} Heroes</strong></div>
          <div class="aps-metric"><span>Worlds / Stages</span><strong>{m["worlds_count"]} / {m["total_stages"]}</strong></div>
          <div class="aps-metric"><span>On-Sale Passes</span><strong>{m["on_sale_count"]} of {m["passes_total"]}</strong></div>
        </div>
        <div class="aps-hero-actions">
          <a class="btn btn-primary" href="{BASE}codes/">Check Codes &amp; Free Rewards</a>
          <a class="btn btn-outline" href="{BASE}worlds-and-gamepasses/#robux-planner">Open Run &amp; Robux Planner</a>
        </div>
      </div>
      <div class="aps-hero-media">
        <div class="aps-hero-art">
          {img_tag(f"/assets/{GAME}/promo/hero-goku-768.webp", "Official Anime Pixel Survivors pixel artwork showing an anime hero firing an energy blast at a horde of orcs on Orc Plains", eager=True)}
        </div>
        <div class="aps-hero-strip">
          <div class="aps-hero-mini">
            <strong>Codes Status ({esc(m["codes_updated_en"])})</strong>
            <span>{esc(codes_headline)}. Skip Anime Pixel Legends codes.</span>
          </div>
          <div class="aps-hero-mini">
            <strong>Official Roblox Snapshot</strong>
            <span>{m["playing"]:,} playing · {m["visits"]:,} visits · {m["like_ratio"]}% likes ({esc(data["snapshot_utc"])})</span>
          </div>
        </div>
      </div>
    </div>
  </section>

  <div class="aps-hub-wrap">
    <section id="guides" data-hub-entries="true">
      <h2>Core Guides &amp; Interactive Tools</h2>
      <div class="aps-featured-entries">
        <a class="aps-entry-card featured-red" href="{BASE}codes/">
          {img_tag(f"/assets/{GAME}/icons/chest.webp", "", eager=False)}
          <div class="aps-entry-body">
            <h3>Codes Status, Free Group Reward &amp; Fake Code Checker</h3>
            <p>Confirm why {m["active_codes_count"]} verified public promo codes are listed right now, claim the {esc(m["group_name"])} group reward, and test any code against {m["wrong_codes_count"]} known wrong-game codes.</p>
          </div>
        </a>
        <a class="aps-entry-card featured-blue" href="{BASE}beginner-guide/">
          {img_tag(f"/assets/{GAME}/icons/loadout-grid.webp", "", eager=False)}
          <div class="aps-entry-body">
            <h3>Beginner Guide: 2x2 Loadouts, Tomes &amp; Boss Gates</h3>
            <p>Real gameplay walkthrough covering the 8-minute timer, red-arrow Boss Gate wakes (Orc Warchief), Power and Swiftness Tomes, Reroll/Skip cards, and 4-player Co-Op.</p>
          </div>
        </a>
      </div>
      <div class="aps-secondary-entries">
        <a class="aps-entry-card" href="{BASE}worlds-and-gamepasses/">
          {img_tag(f"/assets/{GAME}/icons/minimap-boss.webp", "", eager=False)}
          <div class="aps-entry-body">
            <h3>All {m["worlds_count"]} Worlds, Modes &amp; {m["passes_total"]} Official GamePasses</h3>
            <p>Full stage progression from Orc Plains to Hell, Normal/Hard/Nightmare rules, and exact On-Sale vs. Off-Sale Roblox pass status.</p>
          </div>
        </a>
        <a class="aps-entry-card" href="{BASE}worlds-and-gamepasses/#robux-planner">
          {img_tag(f"/assets/{GAME}/icons/nuke-orb.webp", "", eager=False)}
          <div class="aps-entry-body">
            <h3>Run &amp; Robux Value Planner</h3>
            <p>Interactive calculator comparing VIP ({m["vip_price"]} R$), 2x Gear ({m["gear_price"]} R$), Extra Life ({m["extra_life_price"]} R$), daily Gems, and single-use Nuke/Magnet costs with shareable URLs.</p>
          </div>
        </a>
        <a class="aps-entry-card" href="{BASE}codes/#code-checker">
          {img_tag(f"/assets/{GAME}/icons/power-tome.webp", "", eager=False)}
          <div class="aps-entry-body">
            <h3>Wrong-Game Code Checker</h3>
            <p>Saw OPENBETA or MASKSANDREAPERS on a code list? Check in one click which lookalike Roblox game it actually belongs to.</p>
          </div>
        </a>
        <a class="aps-entry-card" href="{BASE}beginner-guide/#boss-gates">
          {img_tag(f"/assets/{GAME}/icons/swiftness-tome.webp", "", eager=False)}
          <div class="aps-entry-body">
            <h3>Boss Gates &amp; Final Swarm</h3>
            <p>Step-by-step route for waking Orc Warchief at the red-ring Boss Gate, kiting elites, and clearing Stage 1 to 3 waves.</p>
          </div>
        </a>
      </div>
    </section>

    <section id="quick-presets">
      <h2>Jump Straight Into Preloaded Tools</h2>
      <div class="aps-quick-presets">
        <a class="aps-quick-link" href="{BASE}codes/?code=OPENBETA#code-checker">
          <strong>Verify OPENBETA</strong>
          <span>Check the 257-visit clone code</span>
        </a>
        <a class="aps-quick-link" href="{BASE}codes/?code=MASKSANDREAPERS#code-checker">
          <strong>Verify MASKSANDREAPERS</strong>
          <span>Confirm Anime Pixel Legends mismatch</span>
        </a>
        <a class="aps-quick-link" href="{BASE}worlds-and-gamepasses/?preset=solo-push#robux-planner">
          <strong>Solo Push Preset ({m["extra_life_price"]} R$)</strong>
          <span>Dark Keep Hard + Extra Life math</span>
        </a>
        <a class="aps-quick-link" href="{BASE}worlds-and-gamepasses/?preset=full-onsale#robux-planner">
          <strong>VIP + Extra Life ({m["on_sale_total_robux"]} R$)</strong>
          <span>30-day Gems &amp; Nightmare Co-Op plan</span>
        </a>
      </div>
    </section>

    <section id="live-status">
      <h2>Public Codes &amp; Free Reward Preview</h2>
      <div class="aps-preview-banner">
        <div>
          <p class="answer-kicker">Verified {esc(m["codes_updated_en"])} · {esc(m["update_label"])}</p>
          <h3>{esc(codes_headline)}</h3>
          <p><strong>{esc(codes_data["status_summary"])}</strong> Next scheduled code check: <strong>{esc(m["review_by_en"])}</strong>. Do not waste time entering Anime Pixel Legends or clone-server codes.</p>
          <p><a class="btn btn-blue" href="{BASE}codes/">Open Full Codes &amp; Free Rewards Page</a></p>
        </div>
        <div>
          <h3>Official Launch &amp; Group Links</h3>
          <p>Confirm you are launching Place <strong>{m["place_id"]}</strong> by <strong>{esc(m["group_name"])}</strong> ({m["group_members"]:,} members) before joining for the free group reward:</p>
          <p>
            <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Official Anime Pixel Survivors on Roblox</a><br>
            <a href="{esc(m["group_url"])}" target="_blank" rel="noopener noreferrer">Survive and Level! Roblox Group (Free Reward)</a>
          </p>
        </div>
      </div>
    </section>

    <section id="worlds-overview">
      <h2>All {m["worlds_count"]} Worlds Progression Order ({m["total_stages"]} Stages)</h2>
      <div class="aps-world-strip">
{chr(10).join(world_cards)}
      </div>
      <p>Need difficulty breakdowns or Robux pass value? Open the <a href="{BASE}worlds-and-gamepasses/">Worlds, Modes &amp; GamePasses Database</a> or follow our <a href="{BASE}beginner-guide/">Beginner Guide with real gameplay screenshots</a>.</p>
    </section>

    <section id="updates">
      <h2>Latest Updates &amp; Guide Coverage</h2>
      <ul class="aps-updates-list">
        <li>
          <span class="u-date">{esc(m["updated_en"])}</span>
          <strong>Update 4 Hub Launch:</strong> Verified Place {m["place_id"]} stats ({m["playing"]:,} playing, {m["visits"]:,} visits), recorded {m["active_codes_count"]} verified public codes, and cataloged all {m["passes_total"]} official GamePasses ({m["on_sale_count"]} On Sale, {m["off_sale_count"]} Off-Sale).
        </li>
        <li>
          <span class="u-date">2026-12-30</span>
          <strong>Game Update 4 Patch:</strong> Roblox experience icon updated to Update 4 and title refreshed with the UPD tag; <a href="{BASE}codes/">Codes Status</a> and <a href="{BASE}worlds-and-gamepasses/">GamePasses</a> synced to this build.
        </li>
        <li>
          <span class="u-date">Next Review: {esc(m["review_by_en"])}</span>
          <strong>Hero Tier List Queue:</strong> A full {m["heroes_count"]}-hero tier list will be added once verified in-game hero stats are captured — we refuse to reuse Anime Pixel Legends units here.
        </li>
        <li>
          <span class="u-date">Gameplay Verified</span>
          <strong>Boss Gate &amp; Card Draft Walkthrough:</strong> Added 5 gameplay frame breakdowns covering Stage 1 chests, 2x2 hero/tome slots, Orc Warchief Boss Gate, and Level Up Reroll/Skip choices in the <a href="{BASE}beginner-guide/">Beginner Guide</a>.
        </li>
      </ul>
    </section>

    <section id="which-game">
      <h2>Avoid Lookalike Guides &amp; Wrong-Game Codes</h2>
      <p>Most search results for Anime Pixel Survivors mistakenly show guides or codes for Anime Pixel Legends or small clone places. Match your Roblox Place ID before using any code or build advice:</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Roblox Experience</th>
              <th class="col-nowrap">Place ID</th>
              <th>Codes Status</th>
              <th>How to Tell Them Apart</th>
            </tr>
          </thead>
          <tbody>
{chr(10).join(lookalike_rows)}
          </tbody>
        </table>
      </div>
    </section>

{render_faq_section(faqs)}
  </div>"""

    html_out = render_shell(
        title="Anime Pixel Survivors Guide & Wiki: Codes, Worlds & Passes",
        description=f"Anime Pixel Survivors (Roblox Update 4) guide: {m['active_codes_count']} verified public codes status, free group reward, fake-code checker, 5 worlds, Boss Gates, and exact GamePass prices.",
        canonical=f"{SITE}{BASE}",
        og_image=f"/assets/{GAME}/promo/hero-goku-768.webp",
        body_classes="aps-hub",
        data_format="hub",
        main_html=main_html,
        include_ads=True,
        include_tools=False,
        include_hub_css=True,
        json_ld_list=[breadcrumb_ld([("Anime Pixel Survivors", BASE)])],
    )
    return html_out, faqs


def render_codes(data: dict, codes_data: dict, m: dict) -> tuple:
    faqs = [
        (
            "Are there any working Anime Pixel Survivors codes in January 2027?",
            f"No verified public codes are listed. As of {m['codes_updated_en']} ({m['update_label']}), there are {m['active_codes_count']} verified public codes in Survive and Level!'s Anime Pixel Survivors (Place {m['place_id']}). The official Roblox description lists no promo codes, and confirmed free rewards come from the official Roblox group bonus and in-run chests.",
        ),
        (
            "Why did OPENBETA, MASKSANDREAPERS, or MERRYCHRISTMAS fail?",
            "Those codes belong to completely different Roblox games. OPENBETA is from an unrelated 257-visit game named [OPEN BETA] Anime Pixel Survivors by OGBaseball24, while MASKSANDREAPERS and MERRYCHRISTMAS belong to Anime Pixel Legends.",
        ),
        (
            "How do I claim the free group reward in Anime Pixel Survivors?",
            f"Join the official {m['group_name']} Roblox group (Group {m['group_id']}) using the same Roblox account, then launch Anime Pixel Survivors (Place {m['place_id']}) to access the free group reward noted in the official game description.",
        ),
        (
            "Where should players check for future official Anime Pixel Survivors codes?",
            f"Check the official Roblox experience description for Place {m['place_id']} and the {m['group_name']} Roblox group page for any official promo code announcements.",
        ),
        (
            "Is buying VIP worth it for Gems while there are no verified public codes?",
            f"If you log in daily to summon from the {m['heroes_count']}-hero pool, VIP ({m['vip_price']} Robux, On Sale in API snapshot) grants {m['vip_daily_gems']} Gems every day plus +{m['vip_silver_pct']}% Silver per run — yielding {m['vip_daily_gems'] * 30:,} Gems over 30 days.",
        ),
    ]

    if m["active_codes"]:
        active_rows = []
        for item in m["active_codes"]:
            c = item["code"]
            active_rows.append(
                f'          <tr data-active-code="{esc(c)}" data-active-reward="{esc(item["reward"])}">\n'
                f'            <td class="col-nowrap"><strong><code>{esc(c)}</code></strong></td>\n'
                f'            <td>{esc(item["reward"])}</td>\n'
                f'            <td class="col-nowrap">{esc(item.get("added", m["codes_updated"]))}</td>\n'
                f'            <td class="col-nowrap"><button type="button" class="btn btn-blue" data-copy-code="{esc(c)}">Copy</button></td>\n'
                "          </tr>"
            )
        active_table_html = (
            '      <p class="live-count" id="codes-copy-status" aria-live="polite">'
            f'{m["active_codes_count"]} active code(s) listed by the developer as of {esc(m["codes_updated_en"])}.</p>\n'
            '      <div class="table-wrap">\n'
            "        <table>\n"
            '          <thead><tr><th class="col-nowrap">Code</th><th>Reward</th><th class="col-nowrap">Added</th><th class="col-nowrap">Action</th></tr></thead>\n'
            "          <tbody>\n"
            + "\n".join(active_rows)
            + "\n          </tbody>\n        </table>\n      </div>"
        )
    else:
        overdue_note = " (scheduled review due)" if m["review_overdue"] else ""
        active_table_html = (
            '      <div class="answer-box alert-accent">\n'
            f'        <p class="answer-kicker">0 Verified Public Codes · Checked {esc(m["codes_updated_en"])}{overdue_note}</p>\n'
            f'        <p><strong>{esc(codes_data["status_summary"])}</strong> Next scheduled verification: <strong>{esc(m["review_by_en"])}</strong>. Use the free Roblox group reward and chest farming loop below instead of entering lookalike game codes.</p>\n'
            "      </div>"
        )

    channel_rows = []
    for ch in codes_data["free_reward_channels"]:
        badge_cls = "badge-ok" if ch["status"] == "Confirmed Active" else "badge-gold"
        channel_rows.append(
            "        <tr>\n"
            f'          <td><strong>{esc(ch["name"])}</strong></td>\n'
            f'          <td>{esc(ch["requirement"])}</td>\n'
            f'          <td>{esc(ch["reward"])}</td>\n'
            f'          <td class="col-nowrap"><span class="badge {badge_cls}">{esc(ch["status"])}</span></td>\n'
            "        </tr>"
        )

    wrong_rows = []
    for w in codes_data["wrong_game_codes"]:
        wrong_rows.append(
            f'        <tr data-code="{esc(w["code"])}" data-game="{esc(w["actual_game"].replace("🌸 ", ""))}" data-cat="{esc(w["category"])}" data-why="{esc(w["why_invalid"])}">\n'
            f'          <td class="col-nowrap"><code>{esc(w["code"])}</code></td>\n'
            f'          <td>{esc(w["actual_game"].replace("🌸 ", ""))}</td>\n'
            f'          <td>{esc(w["why_invalid"])}</td>\n'
            "        </tr>"
        )

    action_strip = render_action_strip([
        ("#code-checker", f"/assets/{GAME}/icons/power-tome.webp", "Check a Code", "Detect clone & Legends codes"),
        ("#free-rewards", f"/assets/{GAME}/icons/chest.webp", "Free Group Bonus", "Working no-code rewards"),
        (f"{BASE}beginner-guide/", f"/assets/{GAME}/icons/loadout-grid.webp", "Beginner Guide", "Fast Stage 1 chest farming"),
        (f"{BASE}worlds-and-gamepasses/?preset=daily-farm#robux-planner", f"/assets/{GAME}/icons/nuke-orb.webp", "VIP Gems Math", f"{m['vip_price']} R$ daily 50 Gems"),
    ])

    main_html = f"""  <header class="page-head">
    <h1>Anime Pixel Survivors Codes ({esc(m["update_label"])}): Status &amp; Free Rewards</h1>
    <p class="meta-line">
      <span class="meta-pill">{m["active_codes_count"]} Verified Public Codes</span>
      <span>Megabonk.org · Updated {esc(m["codes_updated_en"])} · Place {m["place_id"]}</span>
    </p>
    <p class="lead">Verified public code status for <strong>{esc(m["group_name"])}</strong>'s Anime Pixel Survivors on Roblox, including the confirmed free group reward and an interactive checker for wrong-game codes.</p>
  </header>

  <section id="active-codes">
    <p class="table-scroll-hint">Swipe table sideways to see all columns.</p>
    <div class="table-wrap" tabindex="0">
      <table>
        <thead>
          <tr>
            <th class="col-nowrap">Public Codes</th>
            <th class="col-nowrap">Redemption UI</th>
            <th>Working Free Reward</th>
            <th class="col-nowrap">Next Review</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td class="col-nowrap"><strong>{m["active_codes_count"]} Verified</strong></td>
            <td>{"Listed" if m["active_codes"] else "None listed officially (unverified in-game)"}</td>
            <td>Join Survive and Level! Roblox Group + Stage Chests</td>
            <td class="col-nowrap">{esc(m["review_by_en"])}</td>
          </tr>
        </tbody>
      </table>
    </div>
{active_table_html}
{action_strip}
    <h2>Active Anime Pixel Survivors Codes</h2>
    <p>When official public promo codes are published for Place {m["place_id"]}, each verified code will appear directly in the table above with a one-click copy button.</p>
  </section>

  <nav class="toc-bar" aria-label="On this page">
    <a href="#active-codes">Code Status</a>
    <a href="#code-checker">Fake Code Checker</a>
    <a href="#free-rewards">Free Rewards &amp; Group Bonus</a>
    <a href="#where-codes-drop">Where New Codes Drop</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="code-checker">
    <h2>Wrong-Game &amp; Clone Code Checker</h2>
    <p>Because several Roblox games share nearly identical names, most code websites copy codes from <em>Anime Pixel Legends</em> or a 257-visit clone onto Anime Pixel Survivors pages. Paste any code below to confirm which game it belongs to (shares cleanly via URL with zero browser storage).</p>
    <div class="tool-panel" id="aps-code-checker">
      <div class="tool-controls">
        <div class="field-group">
          <label for="aps-code-input">Enter a code to verify</label>
          <input id="aps-code-input" type="text" placeholder="e.g. OPENBETA or MASKSANDREAPERS" autocomplete="off">
        </div>
        <div class="field-group">
          <label for="aps-wrong-cat">Filter lookalike source</label>
          <select id="aps-wrong-cat">
            <option value="all">All wrong-game codes ({m["wrong_codes_count"]})</option>
            <option value="clone">Same-name clone server (OPENBETA)</option>
            <option value="legends">Anime Pixel Legends codes</option>
            <option value="other">Warriors / Defense codes</option>
          </select>
        </div>
        <div class="field-group">
          <button type="button" id="aps-code-check-btn" class="btn btn-blue">Check Code</button>
        </div>
      </div>
      <div class="preset-row" aria-label="Quick test codes">
        <button type="button" class="preset-btn" data-sample-code="OPENBETA">Test OPENBETA</button>
        <button type="button" class="preset-btn" data-sample-code="MASKSANDREAPERS">Test MASKSANDREAPERS</button>
        <button type="button" class="preset-btn" data-sample-code="MERRYCHRISTMAS">Test MERRYCHRISTMAS</button>
        <button type="button" class="preset-btn" data-sample-code="RELEASE">Test RELEASE</button>
        <button type="button" class="preset-btn" data-sample-code="GODLIKE">Test GODLIKE</button>
        <button type="button" id="aps-code-reset-btn" class="preset-btn">Reset</button>
      </div>
      <div class="tool-output" aria-live="polite">
        <div class="output-stats">
          <div class="stat-box"><span class="stat-label">Verdict</span><span class="stat-val" id="aps-check-verdict">{m["active_codes_count"]} Verified Public Codes</span></div>
          <div class="stat-box"><span class="stat-label">Actual Experience</span><span class="stat-val" id="aps-check-game">Place {m["place_id"]}</span></div>
          <div class="stat-box"><span class="stat-label">Verified Public Codes</span><span class="stat-val">{m["active_codes_count"]}</span></div>
          <div class="stat-box"><span class="stat-label">Next Review</span><span class="stat-val">{esc(m["review_by"])}</span></div>
        </div>
        <p id="aps-check-detail">Enter any code you saw online to verify whether it belongs to Survive and Level!'s Anime Pixel Survivors or a lookalike title.</p>
        <div class="share-row">
          <button type="button" id="aps-code-share-btn" class="btn btn-primary">Copy Share Link</button>
          <span class="share-status" id="aps-code-share-status" aria-live="polite"></span>
        </div>
      </div>
    </div>

    <p class="live-count" id="aps-wrong-count" aria-live="polite">Showing {m["wrong_codes_count"]} of {m["wrong_codes_count"]} verified wrong-game / clone codes.</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-nowrap">Code</th>
            <th>Actual Roblox Experience</th>
            <th>Why It Does Not Work Here</th>
          </tr>
        </thead>
        <tbody id="aps-wrong-tbody">
{chr(10).join(wrong_rows)}
          <tr id="aps-wrong-empty" hidden><td colspan="3">No wrong-game codes match your current filter. Click Reset to view all {m["wrong_codes_count"]} verified lookalike codes.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="free-rewards">
    <h2>Working Free Rewards &amp; Silver Farming Without Codes</h2>
    <p>Until Survive and Level! publishes an official promo code in the Roblox description or community announcements, your fastest legitimate currency gains come from the Roblox group reward and consistent minimap chest routing during Stage 1 to 3 clears.</p>
    {figure_shot(f"/assets/{GAME}/frames/chest-silver-drop.webp", "Anime Pixel Survivors Stage 1 treasure chest opening screen awarding +153 Silver and in-run utility drops")}
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Channel</th>
            <th>How to Claim</th>
            <th>Confirmed Reward</th>
            <th class="col-nowrap">Status</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(channel_rows)}
        </tbody>
      </table>
    </div>
    <div class="aps-card prose">
      <h3>Step-by-Step: Claim the Free Group Reward</h3>
      <ol>
        <li>Open the official <a href="{esc(m["group_url"])}" target="_blank" rel="noopener noreferrer">Survive and Level! Roblox Group (ID {m["group_id"]})</a> while signed into your Roblox account.</li>
        <li>Click <strong>Join Community</strong>, then fully close any active game session.</li>
        <li>Launch <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Anime Pixel Survivors (Place {m["place_id"]})</a> and collect the group bonus in-game.</li>
        <li>In your first Stage 1 run on Orc Plains, sweep the gold bags and treasure chests marked on the top-right minimap to bank starter Silver (a single early chest dropped +153 Silver in Stefan's recorded Stage 1 run, though individual drops vary).</li>
      </ol>
      <p>If you plan to spend Robux for steady summon Gems instead of waiting for codes, compare VIP ({m["vip_price"]} Robux, {m["vip_daily_gems"]} Gems daily), 2x Gear ({m["gear_price"]} Robux), and Extra Life ({m["extra_life_price"]} Robux) in our <a href="{BASE}worlds-and-gamepasses/#robux-planner">Run &amp; Robux Value Planner</a>.</p>
    </div>
  </section>

  <section id="where-codes-drop">
    <h2>Where to Check for Future Official Codes</h2>
    <div class="card-grid-2">
      <div class="aps-card">
        <h3>Official Roblox Listing &amp; Group</h3>
        <p>Survive and Level! maintains the official experience title and description directly on Place <strong>{m["place_id"]}</strong> (most recently updated on {esc(data["api_updated_date"])} for {esc(m["update_label"])}). Check the official game description and group page for any future promo code announcements.</p>
      </div>
      <div class="aps-card">
        <h3>Watch Out for Fake Discord Invites</h3>
        <p>No official Discord invite is linked in Place {m["place_id"]}'s description or group bio as of {esc(m["updated_en"])}. Small lookalike servers titled <em>Anime Pixels Survivors</em> are unrelated and do not distribute official codes for this game.</p>
      </div>
    </div>
  </section>

{render_faq_section(faqs)}"""

    html_out = render_shell(
        title="Anime Pixel Survivors Codes: Status & Free Rewards (2027)",
        description=f"Verified Anime Pixel Survivors codes status ({m['codes_updated_en']}): {m['active_codes_count']} verified public codes, how to claim the Survive and Level! free group reward, and fake-code checker.",
        canonical=f"{SITE}{BASE}codes/",
        og_image=f"/assets/{GAME}/frames/chest-silver-drop.webp",
        body_classes="aps-guide",
        data_format="codes",
        main_html=main_html,
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_beginner(data: dict, m: dict) -> tuple:
    faqs = [
        (
            "How does combat work in Anime Pixel Survivors?",
            "Your pixel anime hero's signature moves fire automatically while you steer across the map. Leveling up pauses the action to present three upgrade cards so you can stack signature moves from heroes you own alongside passive Tomes.",
        ),
        (
            "How do you wake the boss in each stage?",
            "Follow the red directional arrow on screen and the red skull icon on the top-right minimap to locate the stage Boss Gate. Step inside the glowing red ring around the gate to wake the stage boss (such as Orc Warchief on Orc Plains) before surviving the Final Swarm.",
        ),
        (
            "What do the 4 slots in the top-left corner hold?",
            "In gameplay, the top-left 2x2 grid tracks your active build: the top row holds equipped hero signature moves (upgradable to high levels) while the bottom row holds passive Tomes such as Power Tome (+Damage) and Swiftness Tome (+Speed).",
        ),
        (
            "How many friends can play Co-Op together in one run?",
            f"Anime Pixel Survivors supports teaming up with up to 3 friends ({m['max_coop_party']} players total) in a single run, while servers hold up to 12 players in the hub.",
        ),
        (
            "Should beginners use Anime Pixel Legends team comps here?",
            "No. Anime Pixel Legends is a different RPG built around 1 Tank, 1 Healer, and 2 DPS units. In Anime Pixel Survivors, you control one hero per run, stack auto-firing signature moves plus Tomes, and star up duplicate heroes through Summons.",
        ),
    ]

    card_rows = []
    for c in data["observed_cards"]:
        card_rows.append(
            "        <tr>\n"
            f'          <td><div class="cell-with-icon">{img_tag(c["icon"], "", cls="aps-icon")}<strong>{esc(c["name"])}</strong></div></td>\n'
            f'          <td class="col-nowrap">{esc(c["slot"])}</td>\n'
            f'          <td>{esc(c["observed_example"])}</td>\n'
            f'          <td>{esc(c["role"])}</td>\n'
            "        </tr>"
        )

    action_strip = render_action_strip([
        ("#first-30-minutes", f"/assets/{GAME}/icons/loadout-grid.webp", "First 30 Mins", "6-step opening checklist"),
        ("#boss-gates", f"/assets/{GAME}/icons/minimap-boss.webp", "Boss Gates", "Orc Warchief & Final Swarm"),
        (f"{BASE}codes/", f"/assets/{GAME}/icons/chest.webp", "Codes & Group", "Claim free group reward first"),
        (f"{BASE}worlds-and-gamepasses/?preset=f2p#robux-planner", f"/assets/{GAME}/icons/swiftness-tome.webp", "5 Worlds Plan", "Orc Plains to Hell roadmap"),
    ])

    main_html = f"""  <header class="page-head">
    <h1>Anime Pixel Survivors Beginner Guide: First 30 Minutes &amp; Boss Gates</h1>
    <p class="meta-line">
      <span class="meta-pill">{esc(m["update_label"])}</span>
      <span>Megabonk.org · Updated {esc(m["updated_en"])} · 40 Heroes · 5 Worlds</span>
    </p>
    <p class="lead">Everything you need for your first runs on Orc Plains: reading the HUD, filling your 2x2 signature move and Tome slots, waking the Boss Gate safely, and avoiding single-use Robux traps.</p>
  </header>

  <section id="first-30-minutes">
    <div class="answer-box">
      <p class="answer-kicker">First 30 Minutes · 6-Step Opening Checklist</p>
      <ol>
        <li><strong>Claim the free group reward first:</strong> Join <a href="{esc(m["group_url"])}" target="_blank" rel="noopener noreferrer">{esc(m["group_name"])}</a> before launching Place {m["place_id"]} (<a href="{BASE}codes/#free-rewards">step-by-step instructions</a>).</li>
        <li><strong>Keep moving while auto-fire works:</strong> Your hero's signature attack fires automatically during the 8-minute stage timer; focus on wide circular kiting so enemies clump behind you instead of boxing you in.</li>
        <li><strong>Sweep chests and gold bags on the minimap:</strong> Follow gold bag and chest icons on the top-right minimap early to grab Silver and recovery drops before enemy density spikes.</li>
        <li><strong>Fill your 2x2 loadout quickly:</strong> Stack a second collected hero's signature move alongside Power Tome (+Damage) and Swiftness Tome (+Speed) so both offense and kiting scale together.</li>
        <li><strong>Save Reroll and Skip charges for bad drafts:</strong> Each Level Up screen gives limited Reroll and Skip buttons (2 each observed in Stage 2); hold them for high-impact Rare cards or main move upgrades.</li>
        <li><strong>Wake the Boss Gate when you have space:</strong> Follow the red arrow to the red-ring Boss Gate, clear nearby elites, then step in to fight the stage boss and outlast the Final Swarm.</li>
      </ol>
    </div>
{action_strip}
    <h2>First 30 Minutes Progression Plan</h2>
    <p>Follow the six steps above on Orc Plains Normal before pushing Haunted Crypt or Dark Keep so your early Silver and Tome levels stay ahead of stage boss spikes.</p>
  </section>

  <nav class="toc-bar" aria-label="On this page">
    <a href="#first-30-minutes">First 30 Minutes</a>
    <a href="#hud-loop">Reading the HUD</a>
    <a href="#loadout-slots">2x2 Slots &amp; Tomes</a>
    <a href="#boss-gates">Boss Gates &amp; Final Swarm</a>
    <a href="#summon-coop">Summons, Star-Up &amp; Co-Op</a>
    <a href="#mistakes">Common Mistakes</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="hud-loop">
    <h2>Reading the In-Run HUD &amp; Stage Loop</h2>
    <p>Every stage in Orc Plains and later worlds runs on a visible countdown timer at top center (starting around 8 minutes per stage) with a full-width XP bar directly above it. Keep your eyes on two corners while kiting:</p>
    <ul>
      <li><strong>Top-right minimap &amp; counters:</strong> Displays the red skull Boss Gate marker, gold bags, treasure chests, plus live kill count, Silver (grey coin), and Gold (yellow coin) totals.</li>
      <li><strong>Left HUD action orbs:</strong> Holds two paid single-use Robux buttons — a 49 Robux screen Nuke and a 39 Robux Map Magnet. You do not need either to clear Normal stages; skip them and kite back through XP gems instead.</li>
    </ul>
    {figure_shot(f"/assets/{GAME}/frames/stage1-opening-hud.webp", "Anime Pixel Survivors Stage 1 opening HUD with the 8-minute timer, red Boss Gate arrow, top-right minimap, and left-side 49 Robux Nuke and 39 Robux Magnet buttons", eager=True)}
  </section>

  <section id="loadout-slots">
    <h2>2x2 Loadout Slots, Tomes &amp; Card Draft Priorities</h2>
    <p>As you summon more heroes from the {m["heroes_count"]}-hero roster, their signature moves enter your in-run card pool so one hero can stack multiple anime abilities in the same run. In Stefan's recorded Stage 1 to 2 gameplay, the top-left grid displays <strong>2 signature move slots on top</strong> and <strong>2 Tome slots underneath</strong>.</p>
    {figure_shot(f"/assets/{GAME}/frames/stage2-dual-skills.webp", "Anime Pixel Survivors Stage 2 gameplay showing two active hero signature moves stacked in the top-left grid while clearing purple axe-wielding enemies")}
    {figure_shot(f"/assets/{GAME}/frames/levelup-tomes-reroll.webp", "Anime Pixel Survivors Level Up three-card draft displaying Power Tome Lv 2 (+15% Damage), Blessing Lv 5 (+30% Damage, +8% Faster), Rare Swiftness Tome Lv 3 (+13% Speed), Reroll 2, and Skip 2")}
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Verified Card / Slot</th>
            <th class="col-nowrap">Grid Position</th>
            <th>Observed Level Example</th>
            <th>Why Prioritize It</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(card_rows)}
        </tbody>
      </table>
    </div>
    <p><strong>Priority rule for beginners:</strong> Take damage multipliers (<strong>Power Tome</strong>) and main signature move upgrades (such as <strong>Blessing</strong>) first so waves die before surrounding you, then lock in <strong>Swiftness Tome</strong> so you can outrun elites and reposition around Boss Gates. Because we only publish verified hero stats, we have not published a full 40-hero tier list yet — do not copy <em>Anime Pixel Legends</em> tier lists, as those units belong to a separate game.</p>
  </section>

  <section id="boss-gates">
    <h2>Waking Boss Gates &amp; Surviving the Final Swarm</h2>
    <p>Clearing a stage requires two milestones: waking and defeating the stage boss at its gate, then surviving the Final Swarm. A red pointer arrow at the screen edge guides you straight toward the Boss Gate shown as a red skull on the minimap.</p>
    {figure_shot(f"/assets/{GAME}/frames/orc-warchief-boss-gate.webp", "Anime Pixel Survivors Orc Warchief stage boss battle triggered at the glowing red-ring Boss Gate with a full 2x2 loadout of two hero moves and two Tomes")}
    <div class="card-grid-2">
      <div class="aps-card">
        <h3>Before Stepping Into the Red Ring</h3>
        <p>Hit at least Level 10–14 with both Tome slots active and collect any nearby minimap chest first. Once you enter the red ring, the stage boss (such as <strong>Orc Warchief</strong> in Orc Plains) spawns with a top health bar while regular waves continue pressuring you.</p>
      </div>
      <div class="aps-card">
        <h3>Kiting the Boss &amp; Final Swarm</h3>
        <p>Circle wide around the gate rather than backing into map trees or corners. Let auto-firing AoE signature moves chip down the boss while you harvest dropped XP gems for mid-fight level-ups and emergency healing meat from chests.</p>
      </div>
    </div>
  </section>

  <section id="summon-coop">
    <h2>Summoning Heroes, Starring Up &amp; 4-Player Co-Op</h2>
    <div class="card-grid-3">
      <div class="aps-card">
        <h3>Summon &amp; Star Up</h3>
        <p>Spend earned currency to summon from the {m["heroes_count"]}-hero roster. Duplicate copies are not wasted — use copies to <strong>star up</strong> your favorite heroes for stronger base scaling in Dark Keep, Demon Realm, Hell, and Hard/Nightmare modes.</p>
      </div>
      <div class="aps-card">
        <h3>Shrines, Items &amp; Chests</h3>
        <p>Every run randomizes Shrines, Items, Tomes, and Chests across the field. Route through Shrines and gold bags early while enemy HP is still low so your mid-run power curve stays ahead of boss spawns.</p>
      </div>
      <div class="aps-card">
        <h3>Up to {m["max_coop_party"]}-Player Co-Op</h3>
        <p>You can run solo or team up with up to 3 friends in one run. Co-Op makes late worlds (Demon Realm, Hell) and endless Nightmare leaderboards far more forgiving when splitting wave pressure around Boss Gates.</p>
      </div>
    </div>
    <p>Ready to plan your progression across all {m["worlds_count"]} worlds or check which GamePasses are actually on sale? Head to our <a href="{BASE}worlds-and-gamepasses/">Worlds, Modes &amp; GamePasses Database</a>.</p>
  </section>

  <section id="mistakes">
    <h2>4 Common Beginner Mistakes to Avoid</h2>
    <div class="aps-card prose">
      <ol>
        <li><strong>Wasting Robux on 49 R$ Nukes or 39 R$ Magnets:</strong> Five single-use Nukes cost 245 Robux — almost the exact price of the permanent <strong>Extra Life</strong> GamePass ({m["extra_life_price"]} Robux), which revives you once in every run forever.</li>
        <li><strong>Following Anime Pixel Legends guides:</strong> Team templates asking for 1 Tank, 1 Healer, and 2 DPS apply to Anime Pixel Legends, not this survivor roguelite.</li>
        <li><strong>Triggering the Boss Gate at low level:</strong> Walking into the red ring before filling your Tome slots traps you between boss pressure and high-HP waves.</li>
        <li><strong>Burning Rerolls on Stage 1 Level 2:</strong> Save Reroll charges for mid-run level-ups when upgrading a main Lv 5+ signature move or landing a Rare Tome swings boss clear speed.</li>
      </ol>
    </div>
  </section>

{render_faq_section(faqs)}"""

    html_out = render_shell(
        title="Anime Pixel Survivors Beginner Guide: Loadouts & Boss Gates",
        description="Anime Pixel Survivors Roblox beginner guide: first 30 minutes checklist, 2x2 hero move and Tome slots, Orc Warchief Boss Gate tips, chests, and 4-player Co-Op.",
        canonical=f"{SITE}{BASE}beginner-guide/",
        og_image=f"/assets/{GAME}/frames/orc-warchief-boss-gate.webp",
        body_classes="aps-guide",
        data_format="beginner",
        main_html=main_html,
        include_ads=True,
        include_tools=False,
    )
    return html_out, faqs


def render_worlds_and_passes(data: dict, m: dict) -> tuple:
    faqs = [
        (
            "What are all 5 worlds in Anime Pixel Survivors in order?",
            "The five official worlds are Orc Plains, Haunted Crypt, Dark Keep, Demon Realm, and Hell. Each world is split into 3 stages (15 stages total) with Boss Gates and a Final Swarm.",
        ),
        (
            "Why can't I buy 2x Silver, Lucky, Hero Power, or Auto Summon right now?",
            f"As of {m['updated_en']}, the official Roblox GamePasses API lists Auto Summon, 2x Silver, Lucky, and Hero Power as Off-Sale (isForSale: false). Only VIP ({m['vip_price']} Robux), 2x Gear ({m['gear_price']} Robux), and Extra Life ({m['extra_life_price']} Robux) are currently available to purchase.",
        ),
        (
            "Should I buy VIP (499 Robux) or Extra Life (249 Robux) first?",
            f"Buy Extra Life ({m['extra_life_price']} Robux) first if you play solo and want a permanent half-HP revive every run for Boss Gates and Hard/Nightmare pushes. Buy VIP ({m['vip_price']} Robux) first if you log in daily for {m['vip_daily_gems']} Gems per day and +10% Silver on every run.",
        ),
        (
            "Are the 49 Robux Nuke and 39 Robux Magnet permanent unlocks?",
            "No. The Nuke (49 Robux) and Magnet (39 Robux) buttons on the left side of the combat HUD are single-use in-run actions. Permanent GamePasses like Extra Life (249 Robux) deliver far better value over multiple runs.",
        ),
        (
            "What is the difference between Normal, Hard, and Nightmare difficulties?",
            "Normal and Hard use the three-stage world structure with stage bosses and Final Swarms, while Nightmare is an endless survival mode tied to ranks and global leaderboards.",
        ),
    ]

    world_icons = [
        f"/assets/{GAME}/icons/minimap-boss.webp",
        f"/assets/{GAME}/icons/chest.webp",
        f"/assets/{GAME}/icons/loadout-grid.webp",
        f"/assets/{GAME}/icons/power-tome.webp",
        f"/assets/{GAME}/icons/nuke-orb.webp",
    ]
    world_rows = []
    for idx, w in enumerate(data["worlds"]):
        world_rows.append(
            "        <tr>\n"
            f'          <td class="col-nowrap"><div class="cell-with-icon">{img_tag(world_icons[idx % len(world_icons)], "", cls="aps-icon")}<strong>World {w["order"]}</strong></div></td>\n'
            f'          <td class="col-nowrap"><strong>{esc(w["name"])}</strong></td>\n'
            f'          <td class="col-nowrap">{w["stages"]} Stages</td>\n'
            f'          <td>{esc(w["verified_boss"])} ({esc(w["boss_status"])})</td>\n'
            f'          <td>{esc(w["focus"])}</td>\n'
            "        </tr>"
        )

    diff_rows = []
    for d in data["difficulties"]:
        diff_rows.append(
            "        <tr>\n"
            f'          <td class="col-nowrap"><strong>{esc(d["name"])}</strong></td>\n'
            f'          <td>{esc(d["format"])}</td>\n'
            f'          <td>{esc(d["goal"])}</td>\n'
            f'          <td>{esc(d["recommended_party"])}</td>\n'
            "        </tr>"
        )

    pass_icons = {
        "vip": f"/assets/{GAME}/icons/chest.webp",
        "extra-life": f"/assets/{GAME}/icons/swiftness-tome.webp",
        "2x-gear": f"/assets/{GAME}/icons/power-tome.webp",
        "auto-summon": f"/assets/{GAME}/icons/loadout-grid.webp",
        "2x-silver": f"/assets/{GAME}/icons/magnet-orb.webp",
        "lucky": f"/assets/{GAME}/icons/minimap-boss.webp",
        "hero-power": f"/assets/{GAME}/icons/power-tome.webp",
    }
    pass_rows = []
    for idx, p in enumerate(data["gamepasses"]):
        st_key = "on-sale" if p["is_for_sale"] else "off-sale"
        badge = '<span class="badge badge-ok">On Sale</span>' if p["is_for_sale"] else '<span class="badge badge-warn">Off-Sale</span>'
        price_str = f'{p["price_robux"]} Robux' if p["is_for_sale"] and p["price_robux"] is not None else "Off-Sale"
        price_num = str(p["price_robux"]) if p["is_for_sale"] and p["price_robux"] is not None else "999999"
        extra_kw = " revive respawn second chance" if p["slug"] == "extra-life" else ""
        search_txt = f'{p["name"]} {p["effect"]} {p["verdict"]} {st_key}{extra_kw}'
        p_icon = pass_icons.get(p["slug"], f"/assets/{GAME}/icons/chest.webp")
        pass_rows.append(
            f'        <tr data-status="{st_key}" data-order="{idx}" data-price="{price_num}" data-name="{esc(p["name"])}" data-search="{esc(search_txt)}">\n'
            f'          <td class="col-nowrap"><div class="cell-with-icon">{img_tag(p_icon, "", cls="aps-icon")}<strong>{esc(p["name"])}</strong></div></td>\n'
            f'          <td class="col-nowrap">{esc(price_str)}</td>\n'
            f'          <td class="col-nowrap">{badge}</td>\n'
            f'          <td>{esc(p["effect"])}</td>\n'
            f'          <td>{esc(p["verdict"])}</td>\n'
            "        </tr>"
        )

    boost_rows = []
    for b in data["in_run_boosts"]:
        boost_rows.append(
            "        <tr>\n"
            f'          <td><div class="cell-with-icon">{img_tag(b["icon"], "", cls="aps-icon")}<strong>{esc(b["name"])}</strong></div></td>\n'
            f'          <td class="col-nowrap">{b["price_robux"]} Robux</td>\n'
            f'          <td>{esc(b["scope"])}</td>\n'
            f'          <td>{esc(b["note"])}</td>\n'
            "        </tr>"
        )

    world_opts = "\n".join(
        f'            <option value="{esc(w["slug"])}">World {w["order"]}: {esc(w["name"])} ({w["stages"]} stages)</option>'
        for w in data["worlds"]
    )

    action_strip = render_action_strip([
        ("#robux-planner", f"/assets/{GAME}/icons/nuke-orb.webp", "Robux Planner", "VIP, 2x Gear & Extra Life"),
        ("#gamepasses-db", f"/assets/{GAME}/icons/chest.webp", f"{m['passes_total']} Official Passes", f"{m['on_sale_count']} On Sale · {m['off_sale_count']} Off-Sale"),
        (f"{BASE}codes/", f"/assets/{GAME}/icons/power-tome.webp", "Codes & Freebies", "Group reward & fake-code check"),
        (f"{BASE}beginner-guide/", f"/assets/{GAME}/icons/minimap-boss.webp", "Boss Gate Guide", "Orc Warchief & 2x2 loadouts"),
    ])

    main_html = f"""  <header class="page-head">
    <h1>Anime Pixel Survivors Worlds, Modes &amp; GamePasses ({esc(m["update_label"])})</h1>
    <p class="meta-line">
      <span class="meta-pill">{m["worlds_count"]} Worlds · {m["on_sale_count"]}/{m["passes_total"]} Passes On Sale</span>
      <span>Megabonk.org · Updated {esc(m["updated_en"])} · Universe {m["universe_id"]}</span>
    </p>
    <p class="lead">Complete progression table for all {m["worlds_count"]} worlds ({m["total_stages"]} stages), Normal/Hard/Nightmare rules, Roblox API snapshot ({esc(data["snapshot_utc"])}) for all {m["passes_total"]} GamePasses, and a shareable Robux value planner.</p>
  </header>

  <section id="summary">
    <h2>Quick Verdict: Progression &amp; Pass Availability</h2>
    <div class="answer-box">
      <p class="answer-kicker">Roblox API Snapshot · {esc(data["snapshot_utc"])}</p>
      <p>Clear <strong>Orc Plains → Haunted Crypt → Dark Keep → Demon Realm → Hell</strong> (3 stages each) on Normal, then push Hard and endless <strong>Nightmare</strong> leaderboards. Only <strong>{m["on_sale_count"]} GamePasses are On Sale</strong> in our API snapshot: <strong>VIP ({m["vip_price"]} Robux)</strong>, <strong>2x Gear ({m["gear_price"]} Robux)</strong>, and <strong>Extra Life ({m["extra_life_price"]} Robux)</strong> ({m["on_sale_total_robux"]} Robux combined). Auto Summon, 2x Silver, Lucky, and Hero Power are listed as <strong>Off-Sale</strong>.</p>
    </div>
{action_strip}
  </section>

  <nav class="toc-bar" aria-label="On this page">
    <a href="#robux-planner">Run &amp; Robux Planner</a>
    <a href="#worlds-table">All 5 Worlds</a>
    <a href="#difficulties">Difficulty Modes</a>
    <a href="#gamepasses-db">{m["passes_total"]} Official GamePasses</a>
    <a href="#in-run-boosts">Nuke &amp; Magnet Costs</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="robux-planner">
    <h2>Interactive Run &amp; Robux Value Planner</h2>
    <p>Pick your current world, difficulty, Co-Op party size, login horizon, and currently On-Sale GamePasses to calculate exact Robux cost, VIP daily Gem output, and single-use Nuke/Magnet equivalents. Click <strong>Copy Share Link</strong> to share your exact configuration via URL parameters (zero browser storage).</p>
    <div class="tool-panel" id="aps-worlds-planner" data-vip-price="{m["vip_price"]}" data-vip-gems="{m["vip_daily_gems"]}" data-vip-silver="{m["vip_silver_pct"]}" data-life-price="{m["extra_life_price"]}" data-gear-price="{m["gear_price"]}" data-nuke-price="{m["nuke_price"]}" data-magnet-price="{m["magnet_price"]}">
      <div class="preset-row" aria-label="Planner presets">
        <button type="button" class="preset-btn" data-preset="f2p" aria-pressed="false">F2P Starter (0 R$)</button>
        <button type="button" class="preset-btn" data-preset="solo-push" aria-pressed="false">Solo Boss Push ({m["extra_life_price"]} R$)</button>
        <button type="button" class="preset-btn" data-preset="daily-farm" aria-pressed="false">Daily Summoner ({m["vip_price"]} R$)</button>
        <button type="button" class="preset-btn" data-preset="full-onsale" aria-pressed="false">Nightmare Co-Op ({m["on_sale_total_robux"]} R$)</button>
        <button type="button" class="preset-btn" id="aps-plan-reset-btn">Reset</button>
      </div>
      <div class="tool-controls">
        <div class="field-group">
          <label for="aps-plan-world">Target World</label>
          <select id="aps-plan-world">
{world_opts}
          </select>
        </div>
        <div class="field-group">
          <label for="aps-plan-diff">Difficulty Mode</label>
          <select id="aps-plan-diff">
            <option value="normal">Normal (3 stages + Final Swarm)</option>
            <option value="hard">Hard (Escalated 3 stages)</option>
            <option value="nightmare">Nightmare (Endless Leaderboards)</option>
          </select>
        </div>
        <div class="field-group">
          <label for="aps-plan-coop">Party Size (Co-Op)</label>
          <select id="aps-plan-coop">
            <option value="1">Solo (1 player)</option>
            <option value="2">Duo (2 players)</option>
            <option value="3">Trio (3 players)</option>
            <option value="4">Full Squad (4 players max)</option>
          </select>
        </div>
      </div>
      <div class="tool-controls">
        <div class="field-group">
          <label for="aps-plan-days">VIP Login Days (1–365)</label>
          <input id="aps-plan-days" type="number" min="1" max="365" value="30">
        </div>
        <label class="check-card" for="aps-pass-vip">
          <input type="checkbox" id="aps-pass-vip">
          <span><strong>VIP ({m["vip_price"]} Robux · On Sale)</strong><br>{m["vip_daily_gems"]} Gems/day + {m["vip_silver_pct"]}% Silver</span>
        </label>
        <label class="check-card" for="aps-pass-extra-life">
          <input type="checkbox" id="aps-pass-extra-life">
          <span><strong>Extra Life ({m["extra_life_price"]} Robux · On Sale)</strong><br>1 half-HP revive every run</span>
        </label>
        <label class="check-card" for="aps-pass-2x-gear">
          <input type="checkbox" id="aps-pass-2x-gear">
          <span><strong>2x Gear ({m["gear_price"]} Robux · On Sale)</strong><br>2x run gear &amp; chest payouts</span>
        </label>
      </div>
      <div class="tool-output" aria-live="polite">
        <div class="output-stats">
          <div class="stat-box"><span class="stat-label">On-Sale Pass Total</span><span class="stat-val" id="aps-out-robux">0 R$</span></div>
          <div class="stat-box"><span class="stat-label">VIP Gems (Selected Days)</span><span class="stat-val" id="aps-out-gems">0 Gems</span></div>
          <div class="stat-box"><span class="stat-label">Run Silver Multiplier</span><span class="stat-val" id="aps-out-silver">Base 100%</span></div>
          <div class="stat-box"><span class="stat-label">Single-Use Equivalent</span><span class="stat-val" id="aps-out-equiv">0 R$ (Free Route)</span></div>
        </div>
        <p id="aps-out-plan">Select a world, difficulty, and pass setup to see your tailored progression and Robux value breakdown.</p>
        <div class="share-row">
          <button type="button" id="aps-plan-share-btn" class="btn btn-primary">Copy Share Link</button>
          <span class="share-status" id="aps-plan-share-status" aria-live="polite"></span>
        </div>
      </div>
    </div>
  </section>

  <section id="worlds-table">
    <h2>All {m["worlds_count"]} Worlds &amp; {m["total_stages"]} Stages</h2>
    <p>Each world spans three sequential stages featuring randomized Items, Tomes, Shrines, Chests, a stage Boss Gate, and a Final Swarm finish.</p>
    {figure_shot(f"/assets/{GAME}/frames/orc-warchief-boss-gate.webp", "Anime Pixel Survivors Orc Plains Stage 2 Boss Gate encounter against Orc Warchief with the minimap showing boss skull and chest markers")}
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-nowrap">Order</th>
            <th class="col-nowrap">World</th>
            <th class="col-nowrap">Stages</th>
            <th>Boss Gate Status</th>
            <th>Progression Focus</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(world_rows)}
        </tbody>
      </table>
    </div>
  </section>

  <section id="difficulties">
    <h2>Difficulty Modes: Normal, Hard &amp; Endless Nightmare</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="col-nowrap">Difficulty</th>
            <th>Run Structure</th>
            <th>Primary Goal</th>
            <th>Recommended Party</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(diff_rows)}
        </tbody>
      </table>
    </div>
  </section>

  <section id="gamepasses-db">
    <h2>All {m["passes_total"]} Official Roblox GamePasses (On-Sale vs. Off-Sale)</h2>
    <p>Filter the complete official Roblox GamePass catalog for Universe <strong>{m["universe_id"]}</strong>. Four legacy passes remain registered in the API with <code>isForSale: false</code>, so only VIP, 2x Gear (added in Update 5), and Extra Life can currently be purchased on the <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official Roblox experience page</a>.</p>
    <div class="tool-panel">
      <div class="tool-controls">
        <div class="field-group">
          <label for="aps-pass-status-filter">Availability Status</label>
          <select id="aps-pass-status-filter">
            <option value="all">All GamePasses ({m["passes_total"]})</option>
            <option value="on-sale">Currently On Sale ({m["on_sale_count"]})</option>
            <option value="off-sale">Currently Off-Sale ({m["off_sale_count"]})</option>
          </select>
        </div>
        <div class="field-group">
          <label for="aps-pass-search">Search pass name or effect</label>
          <input id="aps-pass-search" type="text" placeholder="e.g. Gems, Silver, revive, Luck">
        </div>
        <div class="field-group">
          <label for="aps-pass-sort">Sort passes by</label>
          <select id="aps-pass-sort">
            <option value="default">API Order (On-Sale first)</option>
            <option value="price-asc">Price: Low to High</option>
            <option value="name-asc">Name: A to Z</option>
            <option value="status">Availability: On-Sale first</option>
          </select>
        </div>
      </div>
      <p class="live-count" id="aps-pass-count" aria-live="polite">Showing {m["passes_total"]} of {m["passes_total"]} official Roblox GamePasses.</p>
    </div>
    <p class="table-scroll-hint">Swipe table sideways to see all columns.</p>
    <div class="table-wrap" tabindex="0">
      <table>
        <thead>
          <tr>
            <th class="col-nowrap">GamePass</th>
            <th class="col-nowrap">Price</th>
            <th class="col-nowrap">Status</th>
            <th>Official Effect</th>
            <th>Buying Verdict</th>
          </tr>
        </thead>
        <tbody id="aps-pass-tbody">
{chr(10).join(pass_rows)}
          <tr id="aps-pass-empty" hidden><td colspan="5">No GamePasses match your current filter. Clear the search box or switch status to All.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="in-run-boosts">
    <h2>In-Run Robux Actions: Nuke (49 R$) vs. Magnet (39 R$)</h2>
    <p>Both buttons sit permanently on the left side of the combat HUD during runs. Compare them against permanent GamePasses before clicking:</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>In-Run Action</th>
            <th class="col-nowrap">Cost</th>
            <th>Usage Scope</th>
            <th>Value Verdict</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(boost_rows)}
        </tbody>
      </table>
    </div>
  </section>

{render_faq_section(faqs)}"""

    html_out = render_shell(
        title="Anime Pixel Survivors Worlds & GamePasses: VIP & Pass Status",
        description=f"All {m['worlds_count']} Anime Pixel Survivors worlds ({m['total_stages']} stages), Normal/Hard/Nightmare modes, exact On-Sale vs. Off-Sale status for all {m['passes_total']} Roblox GamePasses, and Robux planner.",
        canonical=f"{SITE}{BASE}worlds-and-gamepasses/",
        og_image=f"/assets/{GAME}/frames/stage2-dual-skills.webp",
        body_classes="aps-guide",
        data_format="database",
        main_html=main_html,
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_about(data: dict, m: dict, email: str) -> str:
    main_html = f"""{render_breadcrumb([("Anime Pixel Survivors", BASE), ("About", f"{BASE}about/")])}
  <header class="page-head">
    <h1>About This Anime Pixel Survivors Guide</h1>
    <p class="meta-line">
      <span class="meta-pill">Unofficial Fan Guide</span>
      <span>Megabonk.org · Updated {esc(m["updated_en"])}</span>
    </p>
    <p class="lead">Editorial scope, entity verification standards, and data sources for Megabonk.org's Anime Pixel Survivors section.</p>
  </header>

  <section class="aps-card prose">
    <h2>Editorial Independence &amp; Scope</h2>
    <p>This Anime Pixel Survivors section is an unofficial fan guide published by <strong>Megabonk.org</strong>. We are not affiliated with, endorsed by, or connected to <strong>{esc(m["group_name"])}</strong>, Skardoll, or Roblox Corporation. All game names, pixel artwork, and trademarks belong to their respective owners.</p>
    <p>Every guide in this section is strictly scoped to Roblox Place <strong>{m["place_id"]}</strong> (Universe <strong>{m["universe_id"]}</strong>, <em>{esc(m["group_name"])}</em>). We explicitly separate this game from lookalike experiences such as <em>Anime Pixel Legends</em> and the 257-visit <em>[OPEN BETA] Anime Pixel Survivors</em> clone so players never receive wrong-game codes or mismatched team guides.</p>
  </section>

  {figure_shot(f"/assets/{GAME}/frames/stage1-opening-hud.webp", "Anime Pixel Survivors Stage 1 combat HUD verifying the top-down pixel horde-survival format covered by this guide")}

  <section class="aps-card prose">
    <h2>How Facts Are Verified</h2>
    <ul>
      <li><strong>Official Roblox API checks:</strong> Experience title, description, world list, hero count ({m["heroes_count"]}), co-op cap ({m["max_coop_party"]}), and all {m["passes_total"]} GamePass prices and On-Sale/Off-Sale flags are verified directly against Roblox public APIs (latest check: {esc(m["updated_en"])}).</li>
      <li><strong>Gameplay frame verification:</strong> HUD elements, 2x2 active move and Tome slots, Orc Warchief Boss Gate triggers, chest Silver drops, and Level Up Reroll/Skip screens are verified from real recorded gameplay of Place {m["place_id"]}.</li>
      <li><strong>No fabricated tier lists or fake codes:</strong> We list {m["active_codes_count"]} verified public codes until Survive and Level! publishes official promo codes, and we defer a full {m["heroes_count"]}-hero tier list until complete hero stats are verified.</li>
    </ul>
    <p>Spotted a patch change, new code drop, or re-listed GamePass? Reach our editors via the <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{esc(email)}">{esc(email)}</a>. Review site-wide service and privacy details on our <a href="/privacy-policy#{GAME}">Privacy Policy</a>.</p>
  </section>"""

    return render_shell(
        title="About This Anime Pixel Survivors Guide | Megabonk.org",
        description="Editorial independence, Roblox API verification standards, and lookalike-game separation for Megabonk.org's unofficial Anime Pixel Survivors guide.",
        canonical=f"{SITE}{BASE}about/",
        og_image=f"/assets/{GAME}/frames/stage1-opening-hud.webp",
        body_classes="aps-guide",
        data_format="other",
        main_html=main_html,
        include_ads=False,
        include_tools=False,
        json_ld_list=[breadcrumb_ld([("Anime Pixel Survivors", BASE), ("About", f"{BASE}about/")])],
    )


def render_contact(m: dict, email: str) -> str:
    main_html = f"""{render_breadcrumb([("Anime Pixel Survivors", BASE), ("Contact", f"{BASE}contact/")])}
  <header class="page-head">
    <h1>Contact &amp; Corrections for Anime Pixel Survivors Guides</h1>
    <p class="meta-line">
      <span class="meta-pill">Corrections Desk</span>
      <span>Megabonk.org · Updated {esc(m["updated_en"])}</span>
    </p>
    <p class="lead">Report new Anime Pixel Survivors codes, Update 5 patch changes, GamePass price edits, or hero data corrections.</p>
  </header>

  <section class="aps-card prose">
    <h2>Direct Editorial Email</h2>
    <p>Send corrections, newly released official codes, or verified screenshot tips to <a href="mailto:{esc(email)}"><strong>{esc(email)}</strong></a>.</p>
    <p>To help us verify updates quickly, please include:</p>
    <ul>
      <li>The exact page URL under <code>megabonk.org/anime-pixel-survivors/</code>.</li>
      <li>Confirmation that your tip applies to <strong>{esc(m["group_name"])}</strong>'s Anime Pixel Survivors (Place <strong>{m["place_id"]}</strong>), not Anime Pixel Legends or a clone server.</li>
      <li>For new promo codes or re-listed GamePasses, the exact reward text or Robux price shown in-game.</li>
    </ul>
    <p>Note: Megabonk.org is an unofficial fan site and cannot restore Roblox accounts, refund Robux purchases, or alter in-game drops. For account or billing issues, use Roblox Support directly.</p>
  </section>

  {figure_shot(f"/assets/{GAME}/frames/levelup-tomes-reroll.webp", "Anime Pixel Survivors Level Up card screen showing Power Tome, Blessing, and Swiftness Tome options")}"""

    return render_shell(
        title="Contact & Corrections | Anime Pixel Survivors Guide",
        description="Contact Megabonk.org editors to report new Anime Pixel Survivors Roblox codes, Update patch changes, or GamePass corrections.",
        canonical=f"{SITE}{BASE}contact/",
        og_image=f"/assets/{GAME}/frames/levelup-tomes-reroll.webp",
        body_classes="aps-guide",
        data_format="other",
        main_html=main_html,
        include_ads=False,
        include_tools=False,
        json_ld_list=[breadcrumb_ld([("Anime Pixel Survivors", BASE), ("Contact", f"{BASE}contact/")])],
    )


def render_404(m: dict) -> str:
    main_html = f"""  <section class="page-head">
    <h1>Page Not Found — Anime Pixel Survivors</h1>
    <p class="meta-line">
      <span class="meta-pill">HTTP 404</span>
      <span>Megabonk.org · {esc(m["update_label"])}</span>
    </p>
    <p class="lead">That Anime Pixel Survivors guide URL does not exist or moved. Jump directly to one of our live verified guides below.</p>
  </section>
  <section id="available-guides">
    <h2>Available Anime Pixel Survivors Guides</h2>
    <div class="card-grid-2">
      <div class="aps-card">
        <h3><a href="{BASE}">Anime Pixel Survivors Hub</a></h3>
        <p>Overview, public codes status, 5-world order, and lookalike-game comparison.</p>
      </div>
      <div class="aps-card">
        <h3><a href="{BASE}codes/">Codes &amp; Free Group Reward</a></h3>
        <p>{m["active_codes_count"]} verified public codes status, free group reward steps, and fake-code checker.</p>
      </div>
      <div class="aps-card">
        <h3><a href="{BASE}beginner-guide/">Beginner Guide &amp; Boss Gates</a></h3>
        <p>First 30 minutes checklist, 2x2 loadout slots, Tomes, and Orc Warchief Boss Gate tips.</p>
      </div>
      <div class="aps-card">
        <h3><a href="{BASE}worlds-and-gamepasses/">Worlds &amp; GamePasses</a></h3>
        <p>All {m["worlds_count"]} worlds, difficulty tiers, {m["passes_total"]} official GamePasses, and Robux planner.</p>
      </div>
    </div>
  </section>"""

    return render_shell(
        title="404 Page Not Found | Anime Pixel Survivors Guide",
        description="Page not found in Megabonk.org's Anime Pixel Survivors section. Return to our verified codes, beginner guide, and worlds database.",
        canonical=f"{SITE}{BASE}404",
        og_image=f"/assets/{GAME}/promo/hero-goku-768.webp",
        body_classes="aps-guide",
        data_format="other",
        main_html=main_html,
        include_ads=False,
        include_tools=False,
        noindex=True,
    )


def render_all(data: dict, codes_data: dict, email: str, as_of: dt.date) -> tuple:
    m = build_metrics(data, codes_data, as_of)
    hub_html, hub_faqs = render_hub(data, codes_data, m)
    codes_html, codes_faqs = render_codes(data, codes_data, m)
    beg_html, beg_faqs = render_beginner(data, m)
    wg_html, wg_faqs = render_worlds_and_passes(data, m)
    about_html = render_about(data, m, email)
    contact_html = render_contact(m, email)
    html_404 = render_404(m)

    outputs = {
        f"{GAME}/index.html": hub_html,
        f"{GAME}/codes/index.html": codes_html,
        f"{GAME}/beginner-guide/index.html": beg_html,
        f"{GAME}/worlds-and-gamepasses/index.html": wg_html,
        f"{GAME}/about/index.html": about_html,
        f"{GAME}/contact/index.html": contact_html,
        f"{GAME}/404.html": html_404,
    }
    faqs = {
        f"{GAME}/index.html": hub_faqs,
        f"{GAME}/codes/index.html": codes_faqs,
        f"{GAME}/beginner-guide/index.html": beg_faqs,
        f"{GAME}/worlds-and-gamepasses/index.html": wg_faqs,
        f"{GAME}/about/index.html": [],
        f"{GAME}/contact/index.html": [],
        f"{GAME}/404.html": [],
    }
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    return {
        "_note": "Anime Pixel Survivors GAME_HUB manifest (SOP v3.24-v3.145). Nav, breadcrumbs, related guides, footer, and registries are synced by scripts/register_page.py.",
        "game": GAME,
        "name": "Anime Pixel Survivors",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "codes", "label": "Codes"},
            {"id": "beginner", "label": "Beginner Guide"},
            {"id": "worlds", "label": "Worlds & Passes"},
            {"id": "about", "label": "About"},
        ],
        "nav": ["codes", "beginner-guide", "worlds-and-gamepasses"],
        "nav_extra": [
            {"label": "FAQ", "href": f"{BASE}#faq"},
        ],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"],
        },
        "footer": {
            "tagline": f'Unofficial Roblox guide for Survive and Level!\'s Anime Pixel Survivors ({m["update_label"]}): public codes status, fake-code checker, {m["worlds_count"]} worlds, Boss Gates & exact GamePass availability.',
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with Survive and Level! or Roblox; game names and artwork belong to their respective owners.",
            "version": f'Updated {m["updated_en"]} · {m["update_label"]} (Place {m["place_id"]})',
            "columns": [
                {
                    "label": "Core Guides",
                    "sections": [],
                    "links": [
                        {"label": "Codes & Free Group Reward", "href": f"{BASE}codes/"},
                        {"label": "Wrong-Game Code Checker", "href": f"{BASE}codes/#code-checker"},
                        {"label": "Beginner Guide & Boss Gates", "href": f"{BASE}beginner-guide/"},
                        {"label": "2x2 Loadouts & Tomes", "href": f"{BASE}beginner-guide/#loadout-slots"},
                    ],
                },
                {
                    "label": "Worlds & Passes",
                    "sections": [],
                    "links": [
                        {"label": "All 5 Worlds & 15 Stages", "href": f"{BASE}worlds-and-gamepasses/"},
                        {"label": "Run & Robux Value Planner", "href": f"{BASE}worlds-and-gamepasses/#robux-planner"},
                        {"label": f'{m["passes_total"]} Official GamePasses Status', "href": f"{BASE}worlds-and-gamepasses/#gamepasses-db"},
                        {"label": "Normal, Hard & Nightmare", "href": f"{BASE}worlds-and-gamepasses/#difficulties"},
                    ],
                },
            ],
            "official": [
                {"label": "Anime Pixel Survivors on Roblox", "href": m["official_url"]},
                {"label": "Survive and Level! Group", "href": m["group_url"]},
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
                "title": "Anime Pixel Survivors Guide & Wiki: Codes, Worlds & Passes",
                "short": "Overview",
                "section": "home",
                "updated": m["checked_date"],
            },
            {
                "slug": "codes",
                "title": "Anime Pixel Survivors Codes: Status & Free Rewards (2027)",
                "short": "Codes",
                "section": "codes",
                "footer": True,
                "updated": m["codes_updated"],
                "related": ["beginner-guide", "worlds-and-gamepasses"],
            },
            {
                "slug": "beginner-guide",
                "title": "Anime Pixel Survivors Beginner Guide: Loadouts & Boss Gates",
                "short": "Beginner Guide",
                "section": "beginner",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["codes", "worlds-and-gamepasses"],
            },
            {
                "slug": "worlds-and-gamepasses",
                "title": "Anime Pixel Survivors Worlds & GamePasses: VIP & Pass Status",
                "short": "Worlds & Passes",
                "section": "worlds",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["beginner-guide", "codes"],
            },
            {
                "slug": "about",
                "title": "About This Anime Pixel Survivors Guide | Megabonk.org",
                "short": "About",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
            {
                "slug": "contact",
                "title": "Contact & Corrections | Anime Pixel Survivors Guide",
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
        "authorization": f"{BUILD_DATE} APS-EXEC local read-only fake-code checker, URL-shareable Run & Robux Value Planner, and GamePass filter table; zero network calls and zero browser storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} APS-EXEC: add Anime Pixel Survivors GAME_HUB (4 ordinary NitroPay Site 2373 + 2 local functional tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">Anime Pixel Survivors guides and local tools</h2>'
        f'<p>Updated {esc(m["updated_en"])}. The Anime Pixel Survivors wrong-game code checker, Run and Robux Value Planner, and official GamePass filter run strictly in browser memory with zero network calls and zero browser storage writes. '
        "Optional URL parameters such as ?code=, ?cat=, ?world=, ?diff=, ?coop=, ?days=, ?passes=, or ?preset= pre-fill local calculations and copyable share links without storing personal data or connecting to Roblox accounts. "
        "Ordinary Anime Pixel Survivors guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373), while all Anime Pixel Survivors pages (including section About, Contact, and 404 pages) inherit the site-wide Umami analytics (loaded from stats.megabonk.org) and Google Analytics 4 (GA4) telemetry disclosed above; section About, Contact, and 404 pages carry no advertising. "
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
            raise RuntimeError("Failed to update Anime Pixel Survivors block in privacy-policy.html")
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
        f"{SITE}{BASE}worlds-and-gamepasses/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-goku-768.webp")
    return {
        "id": GAME,
        "name": "Anime Pixel Survivors",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Official Anime Pixel Survivors pixel key art showing an anime hero firing an energy blast at a horde of orcs",
        "summary": f'Roblox 2D pixel horde-survivor guide ({m["update_label"]}): {m["active_codes_count"]} verified public codes status, free group reward, fake-code checker, {m["worlds_count"]} worlds, Boss Gates & GamePass value planner.',
        "credit": "Official Roblox artwork © Survive and Level!.",
        "action": "Codes & Worlds",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": m["official_url"],
        "host": "roblox.com · official experience",
        "original_image": f"/assets/{GAME}/promo/hero-goku-768.webp",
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
            if grp.get("id") == "survivors-roguelike":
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_anime_pixel_survivors.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "English-only launch per v3.126 multilingual policy; no translated counterpart yet.",
            }

    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    game_seo.settings.cache_clear()
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith(f"{GAME}/")]:
            fp = ROOT / rel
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
    """Explicit single-source, anchor, FAQ, and dynamic mutation assertions."""
    data = load_data()
    codes_data = load_codes()
    email = load_contact_email()
    as_of = parse_iso_date(codes_data["updated"])
    outputs, faqs, m0 = render_all(data, codes_data, email, as_of)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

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
        for raw_target, frag in re.findall(r'href="(/anime-pixel-survivors/[^"#]*)#([^"]+)"', html_s):
            target_path = raw_target.split("?", 1)[0]
            must(target_path in ids_by_url, f"unknown section link {target_path} in {rel}")
            must(frag in ids_by_url[target_path], f"broken cross-page anchor {target_path}#{frag} from {rel}")

    # Dynamic mutation tests: adding a code updates both /codes/ and hub card; VIP price mutation propagates
    mut_d = copy.deepcopy(data)
    mut_c = copy.deepcopy(codes_data)
    mut_d["gamepasses"][0]["price_robux"] = 549
    mut_c["codes"].append({
        "code": "UPDATE5GEMS",
        "reward": "250 Gems",
        "added": "2027-01-03",
        "status": "active",
        "expires_at": None,
    })
    out_m, _f_m, mm = render_all(mut_d, mut_c, email, dt.date(2027, 1, 3))
    must(mm["active_codes_count"] == m0["active_codes_count"] + 1, "active_codes_count mutation mismatch")
    must("UPDATE5GEMS" in out_m[f"{GAME}/codes/index.html"], "new code missing on codes page")
    must("1 Verified Public Codes" in out_m[f"{GAME}/index.html"], "hub card did not dynamically update verified code count")
    must("549 Robux" in out_m[f"{GAME}/codes/index.html"], "mutated VIP price missing on codes page")
    must("549 Robux" in out_m[f"{GAME}/worlds-and-gamepasses/index.html"], "mutated VIP price missing on worlds page")
    must('data-vip-price="549"' in out_m[f"{GAME}/worlds-and-gamepasses/index.html"], "planner data-vip-price attr did not mutate")
    must("1197 Robux combined" in out_m[f"{GAME}/worlds-and-gamepasses/index.html"], "mutated combined Robux total missing")

    print(f"SELF-TEST PASS ({GAME}): {len(outputs)} pages + FAQ/anchor + dynamic mutation assertions OK.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build(sys.argv[1:])
