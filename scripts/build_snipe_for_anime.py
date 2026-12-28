#!/usr/bin/env python3
"""Snipe for Anime GAME_HUB generator — pure Python stdlib, single source of truth from data/snipe-for-anime-{data,codes}.json."""
import copy
import datetime as dt
import hashlib
import html as H
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import game_seo
from site_analytics import write_html

GAME = "snipe-for-anime"
BASE = "/snipe-for-anime/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-29"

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


def load_data() -> dict:
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_codes() -> dict:
    return json.loads((ROOT / f"data/{GAME}-codes.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    return json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))["email"]


def partition_codes(codes_data: dict, as_of: dt.date) -> tuple:
    """Dual-clock split: filter future added dates; expired_observed/expires_at marks expiry; review_by flags stale."""
    active, expired = [], []
    for item in codes_data.get("codes", []):
        added_str = item.get("added")
        if added_str and as_of < parse_iso_date(added_str):
            continue
        exp_str = item.get("expires_at") or item.get("expired_observed")
        if exp_str:
            is_exp = as_of >= parse_iso_date(exp_str)
        else:
            is_exp = item.get("status") == "expired"
        if is_exp:
            expired.append(item)
        else:
            active.append(item)
    review_by = parse_iso_date(codes_data["review_by"])
    is_stale = as_of > review_by
    return active, expired, is_stale


def compute_metrics(data: dict, codes_data: dict, as_of: dt.date) -> dict:
    active, expired, is_stale = partition_codes(codes_data, as_of)
    gps = data["gamepasses"]
    badges = data["badges"]
    classes = data["classes_observed"]
    checked_date = data["meta"].get("checked_date", BUILD_DATE)
    codes_updated = codes_data.get("updated", checked_date)
    return {
        "checked_date": checked_date,
        "updated_en": format_date_en(checked_date),
        "codes_updated": codes_updated,
        "codes_updated_en": format_date_en(codes_updated),
        "review_by": codes_data["review_by"],
        "review_by_en": format_date_en(codes_data["review_by"]),
        "active_codes": active,
        "expired_codes": expired,
        "active_codes_count": len(active),
        "expired_codes_count": len(expired),
        "codes_stale": is_stale,
        "badges_count": len(badges),
        "gamepasses_count": len(gps),
        "gamepasses_total_robux": sum(int(g["price"]) for g in gps),
        "classes_count": len(classes),
        "update_label": data["meta"]["update_label"],
        "playing": int(data["meta"]["snapshot"]["playing"]),
        "visits": int(data["meta"]["snapshot"]["visits"]),
        "favorites": int(data["meta"]["snapshot"]["favorites"]),
        "approval_pct": data["meta"]["snapshot"]["approval_pct"],
        "rookie_24h": int(badges[0]["past_day"]),
        "official_url": data["meta"]["official_url"],
    }


def img_figure(web_path: str, alt: str, *, eager: bool = False) -> str:
    w, h = image_dims(web_path)
    ld = ' loading="eager"' if eager else ' loading="lazy"'
    return f'<figure class="sfa-figure"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="{esc(alt)}"{ld}></figure>'


def icon_slot(web_path: str, *, large: bool = False) -> str:
    w, h = image_dims(web_path)
    cls = "sfa-icon-slot sfa-icon-slot--lg" if large else "sfa-icon-slot"
    return f'<span class="{cls}"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="" loading="lazy"></span>'


def render_faq_section(faq_pairs: list, heading: str = "Frequently Asked Questions") -> str:
    cards = []
    for q, a in faq_pairs:
        cards.append(f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>')
    return f'<section id="faq" class="sfa-section"><h2>{esc(heading)}</h2><div class="faq-list">{"".join(cards)}</div></section>'


def page_shell(
    *,
    title: str,
    desc: str,
    canonical: str,
    body_classes: str,
    data_format: str,
    main_html: str,
    og_image: str,
    include_hub_css: bool = False,
    include_ads: bool = True,
    include_tools: bool = True,
    noindex: bool = False,
    extra_ld: list = None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_v = asset_hash(f"assets/{GAME}/hub.css")
    tools_v = asset_hash(f"assets/{GAME}/tools.js")
    og_abs = SITE + og_image if og_image.startswith("/") else og_image

    head_parts = [
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        f'<link rel="canonical" href="{esc(canonical)}">',
    ]
    if noindex:
        head_parts.append('<meta name="robots" content="noindex, follow">')
    head_parts.extend([
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:url" content="{esc(canonical)}">',
        f'<meta property="og:image" content="{esc(og_abs)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<link rel="icon" href="/assets/snipe-for-anime/logo.svg" type="image/svg+xml">',
        '<link rel="preload" href="/assets/fonts/bangers-400-latin.woff2" as="font" type="font/woff2" crossorigin>',
        '<link rel="stylesheet" href="/assets/guide-article-layout.css">',
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">',
    ])
    if include_hub_css:
        head_parts.append(f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">')
    if include_tools:
        head_parts.append(f'<script defer src="/assets/{GAME}/tools.js?v={tools_v}"></script>')
    if include_ads:
        head_parts.append(NITRO_ADS)
    for obj in (extra_ld or []):
        head_parts.append(f'<script type="application/ld+json">{safe_json_ld(obj)}</script>')

    header = (
        '<header class="site-header">'
        '<div class="header-inner">'
        f'<a class="brand" href="{BASE}">'
        '<img src="/assets/snipe-for-anime/logo.svg" width="36" height="36" alt="">'
        '<span class="brand-text"><span class="brand-title">Snipe for Anime</span>'
        '<span class="brand-sub">Roblox Guide &amp; Wiki</span></span></a>'
        '<nav class="desktop-nav" aria-label="Section navigation"></nav>'
        '<details class="mobile-nav"><summary>Menu</summary>'
        '<nav class="mobile-links" aria-label="Mobile section navigation"></nav></details>'
        "</div></header>"
    )
    footer = '<footer class="site-footer" data-reg></footer>'
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        + "\n".join(head_parts)
        + "\n</head>\n"
        f'<body class="guide-layout {GAME}-theme {body_classes}" data-format="{esc(data_format)}">\n'
        '<a class="skip-link" href="#main-content">Skip to content</a>\n'
        f"{header}\n"
        f'<main id="main-content">\n{main_html}\n</main>\n'
        f"{footer}\n"
        "</body>\n"
        "</html>\n"
    )


def render_hub(data: dict, m: dict) -> tuple:
    hero_w, hero_h = image_dims(f"/assets/{GAME}/promo/hero-sniper-768.webp")
    if m["active_codes_count"] > 0:
        code_btns = "".join(
            f'<span class="sfa-hero-code-item"><code id="hub-code-{idx}" class="sfa-hero-code-text">{esc(c["code"])}</code>'
            f'<button type="button" class="sfa-hero-code-btn" data-copy-code="{esc(c["code"])}" data-copy-target="hub-code-{idx}" data-copy-status="hub-copy-status">Copy</button></span>'
            for idx, c in enumerate(m["active_codes"])
        )
        strip_title = (
            f'Verification due ({m["active_codes_count"]} listed codes · last checked {esc(m["codes_updated_en"])})'
            if m["codes_stale"]
            else f'{m["active_codes_count"]} Listed Codes (2 gameplay-checked, 3 community-listed · {esc(m["codes_updated_en"])})'
        )
        codes_strip = (
            '<div class="sfa-hero-codes" data-hub-entries>'
            f'<div class="sfa-hero-codes-head"><h2>{strip_title}</h2>'
            f'<a href="{BASE}codes/">Rewards &amp; Redeem Guide →</a></div>'
            f'<div class="sfa-hero-code-pills">{code_btns}</div>'
            '<p id="hub-copy-status" class="sfa-hero-copy-status" aria-live="polite"></p>'
            "</div>"
        )
    else:
        codes_strip = (
            '<div class="sfa-hero-codes" data-hub-entries>'
            f'<div class="sfa-hero-codes-head"><h2>No active codes listed ({esc(m["codes_updated_en"])})</h2>'
            f'<a href="{BASE}codes/">Check Expired &amp; Redeem Steps →</a></div>'
            "</div>"
        )

    hero_html = (
        '<section class="sfa-hero">'
        '<div class="sfa-hero-inner">'
        '<div class="sfa-hero-copy">'
        '<span class="sfa-hero-kicker">Unofficial Roblox Guide</span>'
        "<h1>Snipe for Anime Guide &amp; Wiki</h1>"
        '<p class="sfa-hero-status">'
        f'<span>Roblox · Free</span><span>{esc(m["update_label"])}</span>'
        f'<span>Updated {esc(m["updated_en"])}</span></p>'
        '<p class="sfa-hero-lead">Complete guide to YWD Games\' <strong>[PVP] Snipe For Anime</strong>: '
        f'{m["active_codes_count"]} listed codes (2 gameplay-checked, 3 community-listed), beginner Range and dummy progression, Classes and PVP Battle (20 fights shown on unlock), '
        f'all {m["badges_count"]} official badges, and the {m["gamepasses_count"]}-pass Robux value calculator.</p>'
        '<div class="sfa-hero-actions">'
        f'<a class="btn btn-hero-red" href="{BASE}codes/">Get Active Codes</a>'
        f'<a class="btn btn-hero-light" href="{BASE}beginner-guide/">Start Beginner Guide</a>'
        f'<a class="btn btn-secondary" href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>'
        "</div>"
        f"{codes_strip}"
        "</div>"
        '<div class="sfa-hero-media">'
        '<div class="sfa-hero-frame">'
        f'<img src="/assets/{GAME}/promo/hero-sniper-768.webp" width="{hero_w}" height="{hero_h}" '
        'alt="Official Snipe for Anime Roblox key art showing an anime sniper aiming through a scope" loading="eager">'
        "</div>"
        '<div class="sfa-hero-metrics">'
        f'<div class="sfa-metric-chip"><span class="sfa-metric-val">{m["playing"]:,}</span><span class="sfa-metric-lbl">Playing Snapshot</span></div>'
        f'<div class="sfa-metric-chip"><span class="sfa-metric-val">{m["visits"]/1_000_000:.2f}M</span><span class="sfa-metric-lbl">Total Visits</span></div>'
        f'<div class="sfa-metric-chip"><span class="sfa-metric-val">{esc(m["approval_pct"])}</span><span class="sfa-metric-lbl">Approval Rating</span></div>'
        "</div>"
        "</div>"
        "</div></section>"
    )

    entries_html = (
        '<section id="guides" class="sfa-section" data-hub-entries>'
        "<h2>Core Snipe for Anime Guides</h2>"
        '<div class="sfa-hub-entries-top">'
        f'<a class="sfa-entry-card sfa-entry-card--feature" href="{BASE}codes/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/badge-lucky-shot.webp", large=True)}'
        f'<span class="sfa-entry-title">Codes ({m["active_codes_count"]} Listed)</span></div>'
        '<p class="sfa-entry-desc">Copy 2 gameplay-checked and 3 community-listed codes for free Gems, Lucky Snipes, and 2x Range Training boosts, see where the Codes bar hides inside the Shop menu, and avoid expired codes like RELEASE.</p>'
        '<span class="sfa-entry-cta">Open Codes &amp; Redeem Steps →</span></a>'
        f'<a class="sfa-entry-card sfa-entry-card--feature" href="{BASE}beginner-guide/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/badge-rookie-sniper.webp", large=True)}'
        '<span class="sfa-entry-title">Beginner Guide: Range, Guns &amp; Cash</span></div>'
        '<p class="sfa-entry-desc">First 30-minute route: dummy upgrade prices ($2.5K to $100K), base slot scaling, free Santa Egg 70% income copy, ~30-minute AFK diminishing returns, and official game disambiguation.</p>'
        '<span class="sfa-entry-cta">Read Beginner Walkthrough →</span></a>'
        "</div>"
        '<div class="sfa-hub-entries-sub">'
        f'<a class="sfa-entry-card" href="{BASE}classes-and-pvp/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/gp-class-auto-roll.webp")}'
        '<span class="sfa-entry-title">Classes &amp; PVP Battle</span></div>'
        '<p class="sfa-entry-desc">Observed class drop rates (Nine Tails 1.85%, Demon Mark 8%), PVP manual sniper assist (20 fights left on unlock), and Goblin Rush rewards.</p>'
        '<span class="sfa-entry-cta">Explore Classes &amp; PVP →</span></a>'
        f'<a class="sfa-entry-card" href="{BASE}gamepasses-and-upgrades/">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/gp-x2-range.webp")}'
        f'<span class="sfa-entry-title">Gamepasses ({m["gamepasses_total_robux"]} R$)</span></div>'
        f'<p class="sfa-entry-desc">All {m["gamepasses_count"]} official Roblox GamePasses ranked with a Robux budget picker and zero-Robux F2P alternatives.</p>'
        '<span class="sfa-entry-cta">Open Robux Calculator →</span></a>'
        f'<a class="sfa-entry-card" href="{BASE}classes-and-pvp/#badges">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/badge-completionist.webp")}'
        f'<span class="sfa-entry-title">All {m["badges_count"]} Badges &amp; Index</span></div>'
        f'<p class="sfa-entry-desc">Live 24-hour unlock rates from Rookie Sniper ({m["rookie_24h"]:,}/day) to Completionist (0.4%).</p>'
        '<span class="sfa-entry-cta">Check Badge Routes →</span></a>'
        f'<a class="sfa-entry-card" href="{BASE}classes-and-pvp/#events">'
        f'<div class="sfa-entry-head">{icon_slot(f"/assets/{GAME}/icons/gp-premium-pass.webp")}'
        '<span class="sfa-entry-title">Goblin Rush &amp; Events</span></div>'
        '<p class="sfa-entry-desc">How to farm Goblin Coins for free Gems, claim the free Santa Egg, and prepare for Saturday Admin Abuse.</p>'
        '<span class="sfa-entry-cta">See Event Rewards →</span></a>'
        "</div></section>"
    )

    badge_cards = []
    for b in data["badges"]:
        pct_bar = max(4.0, min(100.0, float(b["win_rate_pct"])))
        badge_cards.append(
            '<div class="sfa-badge-card">'
            f'{icon_slot(b["icon"], large=True)}'
            f'<span class="sfa-badge-name">{esc(b["name"])}</span>'
            f'<p class="sfa-badge-goal">{esc(b["description"])}</p>'
            f'<div class="sfa-badge-bar" aria-hidden="true"><div class="sfa-badge-fill" style="width:{pct_bar:.1f}%"></div></div>'
            f'<span class="sfa-badge-stat">+{int(b["past_day"]):,} in 24h · {b["win_rate_pct"]:.1f}%</span>'
            "</div>"
        )
    badges_preview = (
        '<section id="badges-preview" class="sfa-section">'
        f'<h2>Live Official Badge Progress ({m["badges_count"]} Badges)</h2>'
        '<p class="prose-block">Official Roblox badge unlock data sampled December 28, 2026 shows over '
        f'<strong>{m["rookie_24h"]:,}</strong> new players landing their first capture in 24 hours, while only '
        '<strong>0.4%</strong> finish the full Character Index. <a href="/snipe-for-anime/classes-and-pvp/#badges">See full unlock strategies →</a></p>'
        f'<div class="sfa-badge-grid">{"".join(badge_cards)}</div>'
        "</section>"
    )

    ev_cards = []
    for ev in data["updates_timeline"]:
        cls = "sfa-event-card sfa-event-card--next" if ev["status"] == "Scheduled" else "sfa-event-card"
        ev_cards.append(
            f'<div class="{cls}">'
            f'<div class="sfa-event-date">{esc(ev["date"])} · {esc(ev["status"])}</div>'
            f'<div class="sfa-event-title">{esc(ev["title"])}</div>'
            f'<p class="sfa-event-note">{esc(ev["note"])}</p>'
            "</div>"
        )
    timeline_html = (
        '<section id="updates" class="sfa-section">'
        "<h2>Update Schedule &amp; Saturday Admin Abuse</h2>"
        '<p class="prose-block">YWD Games ships weekly Saturday drops paired with live Admin Abuse events. Check back after each update for fresh milestone codes and zone changes.</p>'
        f'<div class="sfa-timeline">{"".join(ev_cards)}</div>'
        "</section>"
    )

    groups_html = (
        '<section id="directory" class="sfa-section">'
        "<h2>Browse Guides by Topic</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Codes &amp; Starting Fast</h3>'
        f'<p>Start with <a href="{BASE}codes/">Snipe for Anime Codes</a> for free Gems, Lucky Snipes, and 2x Training timers, then follow the <a href="{BASE}beginner-guide/">Beginner Guide</a> to balance dummy upgrades, base slots, and gun purchases without stalling.</p></div>'
        '<div class="sfa-mini-card"><h3>Classes, PVP &amp; Robux Value</h3>'
        f'<p>Compare Gem-rolled classes and 20-fight arena tactics in <a href="{BASE}classes-and-pvp/">Classes, PVP &amp; Events</a>, and run the <a href="{BASE}gamepasses-and-upgrades/">Gamepasses &amp; Upgrades Calculator</a> before spending Robux.</p></div>'
        "</div></section>"
    )

    faqs = [
        (
            "What is the official Snipe for Anime game on Roblox?",
            "The official experience is [PVP] Snipe For Anime by YWD Games (Place ID 119411665146303, Universe ID 10780419410). Avoid copycat listings like Scope for Anime! (108022672764813) or Snipe for Animes (128843239058453), which use different systems and do not share codes.",
        ),
        (
            "Does Snipe for Anime have working codes right now?",
            f"Yes. As of {m['codes_updated_en']}, {m['active_codes_count']} codes are listed active (including 1MILVISITS and 10KLIKES observed working in Dec 28 gameplay, plus 100KFAVS, 5KLIKES, and 2KCCU), while RELEASE has expired. Open the blue Shop button on the left and scroll to the bottom Codes box to redeem.",
        ),
        (
            "How do you get more Range quickly in Snipe for Anime?",
            "Upgrade your base dummy pad before grinding (Timber to Jade Bamboo costs $2.5K, Bamboo to Stone costs $20K, and the next tier is $100K), stack free 2x Range Training boosts from codes or the Goblin Shop, and pick up the 9 R$ x2 Range GamePass if you spend Robux.",
        ),
        (
            "What is the best class in Snipe for Anime?",
            "Among observed classes, Nine Tails (Legendary, 1.85% roll chance) offers the strongest all-around endgame boost with +10% Range and +15% Size Luck, while Demon Mark (Epic, 8%, +10% Mutation Luck) is the top mid-game pick for Golden, Rainbow, and Ruby multipliers.",
        ),
        (
            "How does PVP Battle work in Snipe for Anime?",
            "Added in the December 26 update, PVP Battle unlocks on the left HUD showing 20 fights left in gameplay. Your strongest base lineup battles a matched rival automatically, and you can fire your sniper rifle during the match to focus down the opponent's highest-HP unit.",
        ),
        (
            "Which Snipe for Anime GamePass gives the best Robux value?",
            f"Out of all {m['gamepasses_count']} official GamePasses totaling {m['gamepasses_total_robux']} R$, x2 Range (9 R$) is the clear #1 value because Range gates every deeper zone. Class Auto Roll (39 R$) and x3 Range (59 R$) are the best low-budget follow-ups.",
        ),
    ]

    main_html = (
        hero_html
        + '<div class="sfa-hub-shell">'
        + entries_html
        + badges_preview
        + timeline_html
        + groups_html
        + render_faq_section(faqs)
        + "</div>"
    )
    html_out = page_shell(
        title="Snipe for Anime Guide & Wiki: Codes, Classes & PVP",
        desc=f"Unofficial Snipe for Anime Roblox guide (YWD Games): {m['active_codes_count']} active codes, beginner Range and gun route, Classes & PVP Battle, all {m['badges_count']} badges, and {m['gamepasses_count']} GamePasses.",
        canonical=f"{SITE}{BASE}",
        body_classes=f"{GAME}-hub",
        data_format="hub",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_hub_css=True,
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_codes(data: dict, codes_data: dict, m: dict) -> tuple:
    stale_banner = ""
    if m["codes_stale"]:
        stale_banner = (
            f'<div class="sfa-callout"><strong>Verification notice:</strong> Codes were last checked {esc(m["codes_updated_en"])} '
            f'(past scheduled review date {esc(m["review_by_en"])}). Re-check inside the Shop menu after recent Saturday updates.</div>'
        )

    if m["active_codes_count"] > 0:
        rows = []
        for idx, c in enumerate(m["active_codes"]):
            cid = f"code-val-{idx}"
            rows.append(
                "<tr>"
                f'<td><code id="{cid}" class="code-chip">{esc(c["code"])}</code></td>'
                f'<td>{esc(c["reward"])}</td>'
                f'<td>{esc(c["added"])}</td>'
                f'<td><span class="pill pill-ok">{esc(c["verification"])}</span></td>'
                f'<td><button type="button" class="btn-copy" data-copy-code="{esc(c["code"])}" data-copy-target="{cid}">Copy</button></td>'
                "</tr>"
            )
        active_table = (
            '<div class="table-wrap"><table class="sfa-table">'
            "<thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Status</th><th>Action</th></tr></thead>"
            f'<tbody>{"".join(rows)}</tbody></table></div>'
        )
    else:
        active_table = (
            '<div class="table-wrap"><table class="sfa-table">'
            "<thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Status</th></tr></thead>"
            '<tbody><tr><td colspan="4">0 active codes are currently listed. Check the expired list below and watch the Saturday Admin Abuse update for new drops.</td></tr></tbody>'
            "</table></div>"
        )

    exp_rows = []
    for c in m["expired_codes"]:
        exp_rows.append(
            "<tr>"
            f'<td><code class="code-chip">{esc(c["code"])}</code></td>'
            f'<td>{esc(c["reward"])}</td>'
            f'<td>{esc(c["added"])}</td>'
            f'<td><span class="pill pill-warn">{esc(c["verification"])}</span></td>'
            "</tr>"
        )
    expired_table = (
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Code</th><th>Previous Reward</th><th>Added</th><th>Status</th></tr></thead>"
        f'<tbody>{"".join(exp_rows) if exp_rows else "<tr><td colspan=4>No expired codes recorded yet.</td></tr>"}</tbody>'
        "</table></div>"
    )

    faqs = [
        (
            "Where is the Codes button in Snipe for Anime?",
            "There is no separate Codes icon on the main HUD. Click the blue Shop button on the left side of the screen, scroll all the way down past the GamePasses, and enter your code in the bottom Codes text box before clicking REDEEM.",
        ),
        (
            "Why does the RELEASE code not work anymore?",
            "RELEASE was verified expired in December 28 gameplay and now returns an expired error message. Use 1MILVISITS and 10KLIKES first for active Gems, Lucky Snipes, and 2x Range Training boosts.",
        ),
        (
            "Do Snipe For Animals codes work in Snipe for Anime?",
            "No. Codes such as CANDYCANES, GOLDENWEEK, NEWZONE, GOBLINS12, and R4NG3 belong to Snipe For Animals (Place ID 134649509355224), not YWD Games' Snipe for Anime (119411665146303).",
        ),
    ]

    main_html = (
        '<div class="page-head">'
        "<h1>Snipe for Anime Codes (December 2026)</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["codes_updated_en"])}</span><span>{esc(m["update_label"])}</span></p>'
        f'<p class="page-lead"><strong>{m["active_codes_count"]} active codes · updated {esc(m["codes_updated_en"])}</strong>. '
        "Redeem them inside the bottom of the Shop menu for free Gems, Lucky Snipes, and 2x Range or Cash boosts. Codes are case-sensitive and checked against gameplay and community listings.</p>"
        "</div>"
        f"{stale_banner}"
        '<div class="sfa-answer-box">'
        f"{active_table}"
        '<p class="filter-status">Tip: Save your free Lucky Snipes for outer zones instead of spending them on Common or Uncommon targets in the starter field.</p>'
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#how-to-redeem">How to Redeem</a>'
        '<a href="#boost-timing">Best Boost Timing</a>'
        '<a href="#expired-codes">Expired Codes</a>'
        '<a href="#where-codes-drop">Where New Codes Drop</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="how-to-redeem" class="sfa-section">'
        "<h2>How to Redeem Snipe for Anime Codes</h2>"
        '<ol class="prose-block">'
        f'<li>Launch <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">[PVP] Snipe For Anime on Roblox</a> (verify creator <strong>YWD Games</strong>, Place ID <code>119411665146303</code>).</li>'
        "<li>Click the blue <strong>Shop</strong> button on the left side of your screen.</li>"
        "<li>Scroll down to the very bottom of the Shop popup until you see the <strong>Codes</strong> input bar.</li>"
        "<li>Paste an active code (such as <code>1MILVISITS</code> or <code>10KLIKES</code>) in all caps and click the green <strong>REDEEM</strong> button.</li>"
        "</ol>"
        + img_figure(
            f"/assets/{GAME}/frames/shop-codes-redeem.webp",
            "Snipe for Anime Shop popup scrolled to the bottom Codes input field with the green REDEEM button and dark gray JOIN US button",
            eager=True,
        )
        + "</section>"
        '<section id="boost-timing" class="sfa-section">'
        "<h2>When to Redeem Training &amp; Lucky Snipe Rewards</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Do Not Burn 2x Range on the Starter Dummy</h3>'
        "<p>Code boosts like <code>1MILVISITS</code> and <code>10KLIKES</code> start their 10-minute 2x Range Training timer the instant you redeem them. "
        "Catch a few quick units, upgrade your dummy pad from Timber to Jade Bamboo ($2.5K) or Stone ($20K) first, and then redeem so every boosted tick scales much faster.</p></div>"
        '<div class="sfa-mini-card"><h3>Hold Lucky Snipes for Legendary, Mythic &amp; Secret Targets</h3>'
        "<p>Free Lucky Snipes stack in the top-right <strong>LUCKY SNIPE</strong> toggle button. Leave it off while clearing early zones, then toggle it on only when you spot a high-rarity spawn at the edge of your Range to chase Huge, Gigantic, or Colossal catches.</p></div>"
        "</div>"
        + img_figure(
            f"/assets/{GAME}/frames/hud-aim-start.webp",
            "Main Snipe for Anime HUD showing the left Shop and Index buttons and top-right LUCKY SNIPE toggle during an active aiming session",
        )
        + "</section>"
        '<section id="expired-codes" class="sfa-section">'
        f'<h2>Expired Snipe for Anime Codes ({m["expired_codes_count"]})</h2>'
        "<p class=\"prose-block\">Many December videos still list <code>RELEASE</code> as active, but December 28 gameplay confirms it now triggers an expired prompt.</p>"
        f"{expired_table}"
        "</section>"
        '<section id="where-codes-drop" class="sfa-section">'
        "<h2>Where New Codes Are Posted</h2>"
        '<p class="prose-block">YWD Games releases milestone codes around Likes, Visits, Favorites, CCU records, and Saturday <strong>Admin Abuse</strong> updates. '
        f'Check the <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official Roblox experience page</a> and the in-game <strong>JOIN US</strong> group button inside the Shop menu on Saturdays (past Virtual Events began at 23:00, 21:00, and 19:00 UTC; the next event is scheduled for January 2, 2027 at 19:00 UTC). '
        f'Need more free boosts between code drops? Farm <a href="{BASE}classes-and-pvp/#events">Goblin Rush</a> for Goblin Coins or follow our <a href="{BASE}beginner-guide/">Beginner Guide</a>.</p>'
        + img_figure(
            f"/assets/{GAME}/frames/goblin-rush-upgrades.webp",
            "Active Goblin Rush event banner in Snipe for Anime alongside base dummy and slot upgrade pads",
        )
        + "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
    )

    html_out = page_shell(
        title="Snipe for Anime Codes (Dec 2026): Working & Expired",
        desc=f"All {m['active_codes_count']} active Snipe for Anime Roblox codes for free Gems, Lucky Snipes, and 2x Range boosts, plus Shop redeem steps and expired RELEASE status.",
        canonical=f"{SITE}{BASE}codes/",
        body_classes=f"{GAME}-guide",
        data_format="codes",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/shop-codes-redeem.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_beginner(data: dict, m: dict) -> tuple:
    upg_rows = "".join(
        f'<tr><td><strong>{esc(u["type"])}</strong></td><td>{esc(u["step"])}</td><td><strong>{esc(u["cost"])}</strong></td><td>{esc(u["effect"])}</td></tr>'
        for u in data["observed_upgrades"]
    )
    gun_rows = "".join(
        f'<tr><td><span class="pill pill-blue">{esc(g["stage"])}</span></td><td><strong>{esc(g["name"])}</strong></td><td>{esc(g["role"])}</td></tr>'
        for g in data["observed_guns"]
    )
    dis_rows = "".join(
        f'<tr><td><strong>{esc(d["name"])}</strong></td><td><code>{esc(d["place_id"])}</code></td><td>{esc(d["status"])}</td><td>{esc(d["diff"])}</td></tr>'
        for d in data["disambiguation"]
    )

    faqs = [
        (
            "Should I upgrade my Dummy Stand or buy a new gun first?",
            "Upgrade your Dummy Stand first whenever the next pad is affordable (such as Timber to Jade Bamboo at $2.5K or Bamboo to Stone at $20K). Faster Range gain unlocks deeper zones quickly, and a stronger gun only pays off when your Range reaches higher-rarity spawn strips.",
        ),
        (
            "What does the free Santa Egg do in Snipe for Anime?",
            "The free Santa Egg hatches an exclusive event unit whose passive income automatically stays equal to 70% of your single strongest character's cash per second. Every time you catch a stronger Mythic or Secret unit, your Santa Egg unit scales up automatically.",
        ),
        (
            "Is overnight 8-hour AFK farming worth it in Snipe for Anime?",
            "No. Dummy training hits sharp diminishing returns after roughly 20–30 minutes without buying the next dummy tier. Short 20–30 minute sessions followed by dummy, base slot, and rifle upgrades progress far faster than long un-upgraded AFK runs.",
        ),
    ]

    main_html = (
        '<div class="page-head">'
        "<h1>Snipe for Anime Beginner Guide: Range, Guns &amp; Cash</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>{esc(m["update_label"])}</span></p>'
        '<p class="page-lead">Master the first 30 minutes of YWD Games\' <strong>Snipe for Anime</strong>: exact early dummy and base slot upgrade priorities, why the free Santa Egg carries mid-game cash, how rarity and size scaling work, and how to avoid clone games.</p>'
        "</div>"
        '<div class="sfa-answer-box">'
        '<p class="answer-kicker"><strong>First 30 Minutes Action Checklist</strong></p>'
        "<ol>"
        "<li><strong>Land your first capture immediately</strong> to unlock the <em>Rookie Sniper</em> badge and start passive base income.</li>"
        "<li><strong>Fill every base slot before hunting rares</strong>—buy the cheap Slot 6 → 7 pad ($150) and click <strong>Equip Best</strong> inside the right-side <strong>Anime</strong> menu.</li>"
        "<li><strong>Upgrade your Dummy Stand early</strong> (Timber → Jade Bamboo for $2.5K, then Bamboo → Stone for $20K) so Range climbs fast enough to reach the next zone strip.</li>"
        f'<li><strong>Redeem active codes</strong> (<a href="{BASE}codes/">1MILVISITS and 10KLIKES</a>) only after upgrading your starter dummy, and save free Lucky Snipes for deep-zone Legendaries or Mythics.</li>'
        "<li><strong>Claim the free Santa Egg and Free Spin wheel</strong> whenever available—Free Spin cash payouts scale dynamically with your current balance, and Santa Egg copies 70% of your strongest unit.</li>"
        "<li><strong>Roll your first Class with Gems</strong> at the lobby stand (aim for Water Breathing, Demon Mark, or Nine Tails) and pause farming to snipe goblins whenever <strong>Goblin Rush</strong> starts.</li>"
        "</ol>"
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#core-loop">Core Loop &amp; HUD</a>'
        '<a href="#range-and-base">Dummy &amp; Base Upgrades</a>'
        '<a href="#guns-and-scaling">Guns, Rarities &amp; Sizes</a>'
        '<a href="#santa-egg-afk">Santa Egg &amp; AFK Rule</a>'
        '<a href="#clone-check">Official Game Check</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="core-loop" class="sfa-section">'
        "<h2>Core Gameplay Loop &amp; Screen Controls</h2>"
        '<p class="prose-block">Snipe for Anime runs on a tight four-step loop: <strong>train Range on your dummy stand → snipe the farthest anime unit you can reach → bank it in your base with Equip Best → reinvest cash into the next dummy pad, base slot, or rifle</strong>. '
        "Use your mouse scroll wheel or zoom keys while aiming downrange to inspect distant spawns cleanly, and note that catching an already-owned common unit skips the long reveal animation while new rare or size-rolled catches play the full size ladder.</p>"
        + img_figure(
            f"/assets/{GAME}/frames/hud-aim-start.webp",
            "Snipe for Anime gameplay HUD showing SHOOT A CHARACTER prompt, left Shop and Index buttons, and right Lucky Snipe, Event, and Anime controls",
            eager=True,
        )
        + img_figure(
            f"/assets/{GAME}/frames/dummy-range-training.webp",
            "Player training Range on a base dummy stand with the top RANGE: 1.16B progress bar and red LEAVE button visible",
        )
        + "</section>"
        '<section id="range-and-base" class="sfa-section">'
        "<h2>Dummy Stand &amp; Base Slot Upgrade Order</h2>"
        '<p class="prose-block">Range quietly gates the entire game: an Uncommon unit in a deeper zone routinely out-earns a Rare unit from the previous strip. '
        "Check the glowing ground pads around your plot between shots and prioritize dummy speed and cheap base slots before saving for expensive guns.</p>"
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Upgrade Type</th><th>Observed Tier Step</th><th>Observed Cost</th><th>Why It Matters</th></tr></thead>"
        f"<tbody>{upg_rows}</tbody></table></div>"
        + img_figure(
            f"/assets/{GAME}/frames/base-pen-itachi.webp",
            "Populated Snipe for Anime base pen displaying captured anime characters earning passive cash next to the slot upgrade pad and bottom Gems/Range/Cash bar",
        )
        + "</section>"
        '<section id="guns-and-scaling" class="sfa-section">'
        "<h2>Weapons, Rarity Ladder, Size &amp; Mutations</h2>"
        '<p class="prose-block">Upgrading rifles increases your catch luck multiplier so you roll higher rarities, larger sizes, and rare mutations. '
        "Community-observed gameplay tracks nine rarity tiers, six size tiers, and three visual cash mutations:</p>"
        '<div class="sfa-grid-3">'
        f'<div class="sfa-mini-card"><h3>9 Rarity Tiers</h3><p>{" → ".join(esc(x) for x in data["rarities"])}. Outer zones such as Devil City make Secret common and introduce Divine and Ancient targets.</p></div>'
        f'<div class="sfa-mini-card"><h3>6 Size Tiers</h3><p>{" → ".join(esc(x) for x in data["sizes"])}. Hitting Colossal unlocks the official <em>Colossal Sniper</em> badge (26.3% rate).</p></div>'
        f'<div class="sfa-mini-card"><h3>Observed Mutations</h3><p>{" · ".join(esc(x) for x in data["mutations"])}. Boost mutation odds with the <strong>Demon Mark</strong> class (+10% Mutation Luck).</p></div>'
        "</div>"
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Stage</th><th>Observed Weapons</th><th>Progression Role</th></tr></thead>"
        f"<tbody>{gun_rows}</tbody></table></div>"
        + img_figure(
            f"/assets/{GAME}/frames/far-zone-sniping.webp",
            "Close-up gameplay view of a player aiming an upgraded rifle inside the Snipe for Anime arena",
        )
        + "</section>"
        '<section id="santa-egg-afk" class="sfa-section">'
        "<h2>Free Santa Egg, Free Spins &amp; the 30-Minute AFK Rule</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Why Santa Egg Is Mandatory</h3>'
        "<p>Claim the free Santa Egg as soon as the reward prompt appears and place it in your base. Its exclusive character always earns <strong>70% of your best unit's cash per second</strong>. "
        "Whenever you catch a massive Mythic, Secret, or Divine unit, both that unit and your Santa Egg unit jump together.</p></div>"
        '<div class="sfa-mini-card"><h3>Stop AFK Grinding After 20–30 Minutes</h3>'
        "<p>Range requirements scale steeply between zones. Staying on one dummy tier for hours produces diminishing returns; return every 20–30 minutes to upgrade your dummy pad, claim scaling Free Spins, and swap in stronger units with <strong>Equip Best</strong>.</p></div>"
        "</div>"
        f'<p class="prose-block">Ready to push deeper? Check <a href="{BASE}classes-and-pvp/">Classes, PVP Battle &amp; Goblin Rush</a> or evaluate permanent multipliers in the <a href="{BASE}gamepasses-and-upgrades/">Gamepasses &amp; Robux Value Guide</a>.</p>'
        "</section>"
        '<section id="clone-check" class="sfa-section">'
        "<h2>How to Spot the Official YWD Games Version</h2>"
        '<p class="prose-block">Roblox search returns several similarly named games. Confirm creator <strong>YWD Games</strong> and Place ID <code>119411665146303</code> on the '
        f'<a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official Roblox page</a> before redeeming codes or buying GamePasses.</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Experience</th><th>Place ID</th><th>Status</th><th>Key Difference</th></tr></thead>"
        f"<tbody>{dis_rows}</tbody></table></div>"
        "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
    )

    html_out = page_shell(
        title="Snipe for Anime Beginner Guide: Range, Guns & Cash",
        desc="Complete Snipe for Anime beginner guide: first 30 minutes, dummy and slot prices, Santa Egg 70% income scaling, rarity/size tiers, and official game check.",
        canonical=f"{SITE}{BASE}beginner-guide/",
        body_classes=f"{GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/hud-aim-start.webp",
        include_ads=True,
        include_tools=False,
    )
    return html_out, faqs


def render_classes_pvp(data: dict, m: dict) -> tuple:
    combined = []
    order = 0
    for c in data["classes_observed"]:
        order += 1
        combined.append({
            "slug": c["id"],
            "name": c["name"],
            "cat": "class",
            "cat_label": "Class",
            "tier": c["tier"],
            "rarity": f'{c["rarity"]} ({c["chance_pct"]:g}%)',
            "rate_sort": c["rate_sort"],
            "order": order,
            "icon": c["icon"],
            "buff": c["buff"],
            "best_for": c["best_for"],
        })
    for s in data["systems_and_events"]:
        order += 1
        combined.append({
            "slug": s["id"],
            "name": s["name"],
            "cat": s["cat"],
            "cat_label": "PVP" if s["cat"] == "pvp" else ("Event" if s["cat"] == "event" else "Class System"),
            "tier": s["tier"],
            "rarity": s["rarity"],
            "rate_sort": s["rate_sort"],
            "order": order,
            "icon": s["icon"],
            "buff": s["buff"],
            "best_for": s["best_for"],
        })
    for b in data["badges"]:
        order += 1
        combined.append({
            "slug": "badge-" + b["id"],
            "name": b["name"] + " (Badge)",
            "cat": "badge",
            "cat_label": "Official Badge",
            "tier": "S" if b["win_rate_pct"] <= 10 else ("A" if b["win_rate_pct"] <= 30 else "B"),
            "rarity": f'{b["win_rate_pct"]:.1f}% · +{int(b["past_day"]):,}/24h',
            "rate_sort": int(round(b["win_rate_pct"] * 100)),
            "order": order,
            "icon": b["icon"],
            "buff": b["description"],
            "best_for": b["how_to_unlock"],
        })

    rows = []
    for item in combined:
        tier_cls = "pill-gold" if item["tier"] == "S" else ("pill-blue" if item["tier"] == "A" else "pill-ok")
        rows.append(
            f'<tr id="entry-{esc(item["slug"])}" data-slug="{esc(item["slug"])}" data-cat="{esc(item["cat"])}" '
            f'data-tier="{esc(item["tier"])}" data-rate="{item["rate_sort"]}" data-order="{item["order"]}" data-name="{esc(item["name"])}">'
            f'<td><div class="entity-cell">{icon_slot(item["icon"])}<strong>{esc(item["name"])}</strong></div></td>'
            f'<td>{esc(item["cat_label"])}</td>'
            f'<td><span class="pill {tier_cls}">{esc(item["tier"])}-Tier</span></td>'
            f'<td>{esc(item["rarity"])}</td>'
            f'<td>{esc(item["buff"])}</td>'
            f'<td>{esc(item["best_for"])}</td>'
            "</tr>"
        )

    badge_rows = "".join(
        f'<tr id="badge-{esc(b["id"])}">'
        f'<td><div class="entity-cell">{icon_slot(b["icon"])}<strong>{esc(b["name"])}</strong></div></td>'
        f'<td>{esc(b["description"])}</td>'
        f'<td><strong>+{int(b["past_day"]):,}</strong></td>'
        f'<td>{int(b["awarded_total"]):,} ({b["win_rate_pct"]:.1f}%)</td>'
        f'<td>{esc(b["how_to_unlock"])}</td>'
        "</tr>"
        for b in data["badges"]
    )

    faqs = [
        (
            "How do you roll Classes in Snipe for Anime?",
            "Walk to the Classes merchant in the main lobby and spend Gems earned from codes, Goblin Shop exchanges, or playtime rewards. Optional GamePasses add Class Auto Roll (39 R$) to stop at a chosen rarity and Extra Class Slot (99 R$) to store two classes.",
        ),
        (
            "Can you shoot during PVP Battle matches?",
            "Yes. While your strongest base anime team battles your matched rival automatically inside the arena, you keep control of your sniper rifle and can manually shoot enemy units—focus high-HP targets to swing close fights.",
        ),
        (
            "What should I buy first in the Goblin Shop during Goblin Rush?",
            "Prioritize 10 Gems (for Class rolls) and 2x Training Boosts (to push your next zone Range requirement faster). Only spend Goblin Coins on 2x Cash Boosts when you are right next to a major rifle or dummy price threshold.",
        ),
    ]

    main_html = (
        '<div class="page-head">'
        "<h1>Snipe for Anime Classes, PVP Battle &amp; Events Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>Community-Reported Classes · Official Badges &amp; PVP</span></p>'
        '<p class="page-lead">Filter observed Classes (Nine Tails, Demon Mark, Water Breathing, Three Swords), master the December 26 20-fight PVP Battle update, farm Goblin Rush &amp; Christmas Pass rewards, and track all five official badges.</p>'
        "</div>"
        '<div class="sfa-answer-box" data-sfa-filter-table>'
        "<h2>Classes, Systems &amp; Badges Lookup</h2>"
        '<p>Filter by category, priority tier, or keyword. Observed class drop rates and passives are community-reported from gameplay; official badge figures come directly from the Roblox Badges API (December 28, 2026).</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="cp-search">Search</label><input id="cp-search" type="search" placeholder="Nine Tails, PVP, Goblin, Colossal..." data-filter-search></div>'
        '<div class="filter-field"><label for="cp-cat">Category</label><select id="cp-cat" data-filter-cat>'
        '<option value="all">All categories</option><option value="class">Classes</option><option value="pvp">PVP Battle</option><option value="event">Events</option><option value="badge">Official Badges</option></select></div>'
        '<div class="filter-field"><label for="cp-tier">Priority Tier</label><select id="cp-tier" data-filter-tier>'
        '<option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>'
        '<div class="filter-field"><label for="cp-sort">Sort by</label><select id="cp-sort" data-filter-sort>'
        '<option value="default">Default order</option><option value="name-asc">Name (A–Z)</option><option value="rate-desc">Rate / Win % (High to Low)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button type="button" class="btn btn-ghost" data-filter-reset>Reset Filters</button></div>'
        "</div>"
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {len(combined)} of {len(combined)} entries</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Entry</th><th>Category</th><th>Tier</th><th>Rate / Release</th><th>Effect / Requirement</th><th>Best Use</th></tr></thead>"
        f'<tbody>{"".join(rows)}<tr data-empty-row hidden><td colspan="6">No matching entries. Click Reset Filters to view all rows.</td></tr></tbody>'
        "</table></div>"
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#pvp-battle">PVP Battle Mode</a>'
        '<a href="#events">Goblin Rush &amp; Christmas</a>'
        '<a href="#badges">All 5 Official Badges</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="pvp-battle" class="sfa-section">'
        "<h2>How the [PVP] Battle Mode Works (Dec 26 Update)</h2>"
        '<p class="prose-block">Once you advance past early progression, a green <strong>BATTLE UNLOCKED!</strong> notification opens the left-side <strong>Battle</strong> menu. '
        "Observed gameplay shows <strong>20 fights left</strong> on the battle counter against matched rivals. Your strongest equipped base lineup enters the arena automatically—so always press <strong>Equip Best</strong> before queuing—and you can actively snipe rival units during the brawl. "
        "Focus-firing the opponent's tankiest Divine or Secret unit while your own top-rarity fighters soak damage turns close matchups into consistent wins.</p>"
        + img_figure(
            f"/assets/{GAME}/frames/pvp-battle-unlocked.webp",
            "Snipe for Anime screen displaying BATTLE UNLOCKED on the left HUD above a base filled with high-tier anime characters",
            eager=True,
        )
        + "</section>"
        '<section id="events" class="sfa-section">'
        "<h2>Goblin Rush, Goblin Shop &amp; Christmas Event</h2>"
        '<div class="sfa-grid-2">'
        '<div class="sfa-mini-card"><h3>Goblin Rush &amp; Goblin Shop</h3>'
        "<p>When the green <strong>GOBLIN RUSH! They're in EVERY zone! Snipe them for Goblin Coins!</strong> banner appears, pause normal farming and snipe every goblin in sight. "
        "Bring your Goblin Coins to the blue <strong>GOBLIN SHOP</strong> stand next to the red <strong>SELL</strong> booth in the lobby to trade for <strong>10 Gems</strong>, <strong>2x Training Boosts</strong>, and <strong>2x Cash Boosts</strong>.</p></div>"
        '<div class="sfa-mini-card"><h3>Christmas Pass, Snowflakes &amp; Presents</h3>'
        "<p>Earn Snowflakes from playtime and tasks to open Christmas Presents for cash spikes and free <strong>Lucky Snipes</strong>, and never skip the free <strong>Santa Egg</strong> (70% of your best unit's income). "
        f'Thinking about the 99 R$ Christmas Premium Pass? Compare it against permanent Range passes in our <a href="{BASE}gamepasses-and-upgrades/">Gamepasses Calculator</a>.</p></div>'
        "</div>"
        + img_figure(
            f"/assets/{GAME}/frames/lobby-sell-goblin-shop.webp",
            "Snipe for Anime main lobby showing the red SELL booth, blue GOBLIN SHOP booth, and equipped Three Swords class label",
        )
        + img_figure(
            f"/assets/{GAME}/frames/goblin-rush-upgrades.webp",
            "GOBLIN RUSH live banner across the field while upgrading dummy stands and base slots",
        )
        + "</section>"
        '<section id="badges" class="sfa-section">'
        f'<h2>All {m["badges_count"]} Official Roblox Badges (Live Unlock Data)</h2>'
        '<p class="prose-block">Official unlock statistics sampled from the Roblox Badges API on December 28, 2026 show how quickly players progress from their first shot to full Index completion.</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>Badge</th><th>Official Goal</th><th>24h Awarded</th><th>Total (Win Rate)</th><th>Recommended Route</th></tr></thead>"
        f"<tbody>{badge_rows}</tbody></table></div>"
        "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
    )

    html_out = page_shell(
        title="Snipe for Anime Classes, PVP Battle & Events Guide",
        desc=f"Filter Snipe for Anime Classes (Nine Tails, Demon Mark, Water Breathing), 20-fight PVP Battle guide, Goblin Rush shop priority, and all {m['badges_count']} official badges.",
        canonical=f"{SITE}{BASE}classes-and-pvp/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/pvp-battle-unlocked.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_gamepasses(data: dict, m: dict) -> tuple:
    gps = data["gamepasses"]
    rows = []
    for idx, g in enumerate(gps, start=1):
        tier_cls = "pill-gold" if g["tier"] == "S" else ("pill-blue" if g["tier"] == "A" else "pill-ok")
        rows.append(
            f'<tr id="gp-{esc(g["id"])}" data-slug="{esc(g["id"])}" data-cat="{esc(g["category"])}" '
            f'data-tier="{esc(g["tier"])}" data-price="{int(g["price"])}" data-order="{idx}" data-name="{esc(g["name"])}">'
            f'<td><label class="entity-cell"><input type="checkbox" data-gp-price="{int(g["price"])}" data-gp-name="{esc(g["name"])}" data-gp-rank="{int(g["roi_rank"])}">'
            f'{icon_slot(g["icon"])}<strong>{esc(g["name"])}</strong></label></td>'
            f'<td><strong>{int(g["price"])} R$</strong></td>'
            f'<td><span class="pill {tier_cls}">{esc(g["tier"])}-Tier</span></td>'
            f'<td>{esc(g["official_desc"])}</td>'
            f'<td>{esc(g["verdict"])}</td>'
            f'<td>{esc(g["f2p_alt"])}</td>'
            "</tr>"
        )

    faqs = [
        (
            "How much do all Snipe for Anime GamePasses cost together?",
            f"All {m['gamepasses_count']} active official GamePasses on Roblox cost exactly {m['gamepasses_total_robux']} Robux combined (x2 Range 9 R$, Class Auto Roll 39 R$, x3 Range 59 R$, Extra Class Slot 99 R$, Christmas Premium Pass 99 R$, x4 Range 129 R$, and x2 Cash 199 R$).",
        ),
        (
            "What is the best GamePass under 100 Robux?",
            "Under 100 Robux, pick x2 Range (9 R$) + Class Auto Roll (39 R$) = 48 R$, or x2 Range (9 R$) + x3 Range (59 R$) = 68 R$ if you prefer pure dummy speed over class rolling. Both beat buying the seasonal 99 R$ Christmas Premium Pass first.",
        ),
        (
            "Can you play Snipe for Anime fully free-to-play?",
            f"Yes. Combine free 2x Range and Cash boosts from the {m['active_codes_count']} active codes, Goblin Rush coins at the Goblin Shop, the free Santa Egg (70% best-unit income copy), and short 20–30 minute dummy upgrade cycles to reach outer zones without spending Robux.",
        ),
    ]

    main_html = (
        '<div class="page-head">'
        "<h1>Snipe for Anime Gamepasses &amp; Upgrades Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>All {m["gamepasses_count"]} Official Passes · {m["gamepasses_total_robux"]} R$ Total</span></p>'
        '<p class="page-lead">Compare every official YWD Games GamePass by exact Roblox price, progression ROI, and free-to-play alternative—plus plan your exact Robux spend with the in-browser budget calculator.</p>'
        "</div>"
        '<div id="robux-budget-planner" class="calc-box" data-sfa-filter-table>'
        "<h2>Official GamePass Table &amp; Robux Budget Planner</h2>"
        "<p>Tick passes directly in the table or enter a whole Robux budget and click <strong>Pick Best Combo</strong> to select the highest-ROI passes within your budget (permanent Range, Class, and Cash passes are prioritized first; the seasonal Christmas Premium Pass is only added last if budget remains).</p>"
        '<div class="calc-controls">'
        '<div class="filter-field"><label for="gp-budget-input">Your Robux Budget (R$)</label><input id="gp-budget-input" type="number" min="0" max="100000" step="1" value="100"></div>'
        '<button type="button" id="gp-recommend-btn" class="btn btn-primary">Pick Best Combo</button>'
        '<button type="button" id="gp-clear-btn" class="btn btn-ghost">Clear Selection</button>'
        "</div>"
        '<div class="calc-summary">'
        '<div class="calc-stat"><div class="calc-stat-label">Selected Total</div><div class="calc-stat-val" id="gp-out-total">0 R$</div></div>'
        f'<div class="calc-stat"><div class="calc-stat-label">Passes Chosen</div><div class="calc-stat-val" id="gp-out-count">0 / {m["gamepasses_count"]}</div></div>'
        '<div class="calc-stat"><div class="calc-stat-label">Budget Balance</div><div class="calc-stat-val" id="gp-out-remaining">100 R$ left</div></div>'
        "</div>"
        '<p class="filter-status" aria-live="polite" id="gp-out-note">Select any official GamePass or enter a Robux budget and click Pick Best Combo.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="gp-search">Search Pass</label><input id="gp-search" type="search" placeholder="Range, Cash, Class, Christmas..." data-filter-search></div>'
        '<div class="filter-field"><label for="gp-cat">Category</label><select id="gp-cat" data-filter-cat>'
        '<option value="all">All categories</option><option value="range">Range Speed</option><option value="classes">Classes</option><option value="cash">Cash Multiplier</option><option value="event">Seasonal Event</option></select></div>'
        '<div class="filter-field"><label for="gp-tier">Value Tier</label><select id="gp-tier" data-filter-tier>'
        '<option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>'
        '<div class="filter-field"><label for="gp-sort">Sort by</label><select id="gp-sort" data-filter-sort>'
        '<option value="default">ROI Rank</option><option value="price-asc">Price (Low to High)</option><option value="price-desc">Price (High to Low)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button type="button" class="btn btn-ghost" data-filter-reset>Reset Filters</button></div>'
        "</div>"
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {m["gamepasses_count"]} of {m["gamepasses_count"]} entries</p>'
        '<div class="table-wrap"><table class="sfa-table">'
        "<thead><tr><th>GamePass (Tick to Sum)</th><th>Price</th><th>Value</th><th>Official Description</th><th>Buy Verdict</th><th>Free Alternative</th></tr></thead>"
        f'<tbody>{"".join(rows)}<tr data-empty-row hidden><td colspan="6">No matching GamePasses. Click Reset Filters to view all {m["gamepasses_count"]} passes.</td></tr></tbody>'
        "</table></div>"
        "</div>"
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#budget-tiers">Recommended Robux Bundles</a>'
        '<a href="#dummy-vs-guns">Dummy Pads vs. Gun Upgrades</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="budget-tiers" class="sfa-section">'
        "<h2>Best Robux Spending Tiers</h2>"
        '<div class="sfa-grid-3">'
        '<div class="sfa-mini-card"><h3>Starter Budget (9–48 R$)</h3><p>Buy <strong>x2 Range (9 R$)</strong> first—no other pass comes close per Robux. Add <strong>Class Auto Roll (39 R$)</strong> once you hold 50+ Gems from codes and Goblin Shop.</p></div>'
        '<div class="sfa-mini-card"><h3>Mid Budget (107–206 R$)</h3><p>Stack <strong>x2 Range (9 R$) + Class Auto Roll (39 R$) + x3 Range (59 R$)</strong> for 107 R$, then add <strong>Extra Class Slot (99 R$)</strong> once you pull Demon Mark or Nine Tails.</p></div>'
        '<div class="sfa-mini-card"><h3>Endgame / Skip Seasonal</h3><p>Add <strong>x2 Cash (199 R$)</strong> when weapon costs pass billions. Only buy <strong>Premium Pass (99 R$)</strong> if you plan to finish the active Christmas weekly Presents challenge before the event ends.</p></div>'
        "</div>"
        f'<p class="prose-block">Verify every GamePass directly on the <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">official YWD Games Roblox Store tab</a> before purchasing.</p>'
        "</section>"
        '<section id="dummy-vs-guns" class="sfa-section">'
        "<h2>In-Game Cash Priority: Dummy Pads vs. New Guns</h2>"
        '<p class="prose-block">With or without GamePasses, your cash should alternate between <strong>Dummy Stands</strong> (which raise Range speed) and <strong>Rifles</strong> (which raise catch luck for Mythic, Secret, Divine, and Ancient targets). '
        "Avoid hoarding cash for a multi-billion rifle while still training on a low-tier dummy pad: upgrading the dummy pad first cuts zone-unlock time dramatically.</p>"
        + img_figure(
            f"/assets/{GAME}/frames/stone-dummy-upgrade.webp",
            "Stone dummy upgrade pad ($100K) next to an active Range training meter inside a Snipe for Anime base",
            eager=True,
        )
        + img_figure(
            f"/assets/{GAME}/frames/far-zone-sniping.webp",
            "Close-up gameplay view of a player holding an upgraded rifle after balancing dummy Range upgrades with mid-to-late weapons",
        )
        + "</section>"
        + render_faq_section(faqs)
        + '<p class="back-top"><a href="#main-content">Back to top ↑</a></p>'
    )

    html_out = page_shell(
        title="Snipe for Anime Gamepasses & Upgrades (Robux Value)",
        desc=f"All {m['gamepasses_count']} official Snipe for Anime Roblox GamePasses ({m['gamepasses_total_robux']} R$ total) ranked with an interactive Robux budget calculator and F2P alternatives.",
        canonical=f"{SITE}{BASE}gamepasses-and-upgrades/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/stone-dummy-upgrade.webp",
        include_ads=True,
        include_tools=True,
    )
    return html_out, faqs


def render_about(data: dict, m: dict, email: str) -> str:
    main_html = (
        '<div class="page-head">'
        "<h1>About This Snipe for Anime Guide</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span></p>'
        "<p class=\"page-lead\">Independent, unofficial player guide and reference hub for YWD Games' Roblox experience <strong>[PVP] Snipe For Anime</strong>.</p>"
        "</div>"
        '<section class="sfa-card">'
        "<h2>Publisher Independence &amp; Affiliation</h2>"
        "<p>This guide section is published by <strong>Megabonk.org</strong>. We are not affiliated with, endorsed by, or sponsored by YWD Games, Roblox Corporation, or any anime license holder. Official icons, thumbnails, and gameplay captures are used strictly for identification and player reference.</p>"
        "<h2>How Data Is Verified</h2>"
        f'<p>Core experience details (Place ID <code>119411665146303</code>, Universe ID <code>10780419410</code>, live snapshot counts, all {m["badges_count"]} official badges, all {m["gamepasses_count"]} active GamePasses totaling {m["gamepasses_total_robux"]} R$, and Virtual Events schedule) are queried directly from public Roblox APIs. '
        "In-game mechanics—including Shop-bottom code redemption, dummy pad costs, Santa Egg 70% income copying, Classes drop rates, Goblin Rush rewards, and PVP Battle (showing 20 fights left on unlock)—are cross-checked across multiple recent gameplay recordings and clearly separated from official API metrics.</p>"
        "<h2>Clone &amp; Sister Game Disambiguation</h2>"
        "<p>This hub covers only YWD Games' <strong>[PVP] Snipe For Anime</strong> (Place <code>119411665146303</code>). We explicitly exclude clone listings such as <em>Scope for Anime!</em> (<code>108022672764813</code>) and separate titles like <em>Snipe For Animals</em> or <em>Snipe For Baddies</em> so codes and mechanics never mix.</p>"
        "<h2>Corrections &amp; Contact</h2>"
        f'<p>Spotted an expired code, a Saturday Admin Abuse update change, or a new Class stat? Reach us on our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{esc(email)}">{esc(email)}</a>.</p>'
        "</section>"
    )
    return page_shell(
        title="About This Snipe for Anime Guide | Megabonk.org",
        desc="Editorial method, official Roblox API verification scope, and independent disclaimer for the Snipe for Anime guide hub on Megabonk.org.",
        canonical=f"{SITE}{BASE}about/",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_ads=False,
        include_tools=False,
    )


def render_contact(m: dict, email: str) -> str:
    main_html = (
        '<div class="page-head">'
        "<h1>Contact &amp; Corrections for Snipe for Anime Guides</h1>"
        f'<p class="page-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span></p>'
        "<p class=\"page-lead\">Report expired codes, new Saturday update changes, Class drop-rate adjustments, or broken links in the Snipe for Anime section.</p>"
        "</div>"
        '<section class="sfa-card">'
        "<h2>Direct Editorial Email</h2>"
        f'<p>Send corrections or update tips to <a href="mailto:{esc(email)}"><strong>{esc(email)}</strong></a> with <code>Snipe for Anime</code> in the subject line.</p>'
        "<h2>Helpful Details to Include</h2>"
        "<ul>"
        "<li><strong>Code reports:</strong> Exact code spelling, reward shown in-game, or whether the Shop menu returned an expired notice.</li>"
        "<li><strong>Update &amp; PVP changes:</strong> Date of the Saturday update, new zone or Class names, and any changed GamePass prices.</li>"
        "<li><strong>Page issues:</strong> The Megabonk.org URL where you noticed a typo, broken filter, or outdated number.</li>"
        "</ul>"
        "<p>Please note that Megabonk.org cannot recover Roblox accounts, refund Robux, or restore in-game items; contact Roblox Support or YWD Games directly for account assistance.</p>"
        "</section>"
    )
    return page_shell(
        title="Contact & Corrections — Snipe for Anime | Megabonk.org",
        desc="Contact Megabonk.org to report expired Snipe for Anime codes, Saturday update changes, or guide corrections.",
        canonical=f"{SITE}{BASE}contact/",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_ads=False,
        include_tools=False,
    )


def render_404(m: dict) -> str:
    main_html = (
        '<div class="page-head">'
        "<h1>Page Not Found — Snipe for Anime Guide</h1>"
        "<p class=\"page-lead\">That Snipe for Anime URL does not exist or has moved. Jump directly to one of our live guides below.</p>"
        "</div>"
        '<div class="sfa-card">'
        "<h2>Popular Snipe for Anime Pages</h2>"
        "<ul>"
        f'<li><a href="{BASE}">Snipe for Anime Guide &amp; Wiki Home</a></li>'
        f'<li><a href="{BASE}codes/">Listed Codes ({m["active_codes_count"]} Active) &amp; Shop Redeem Steps</a></li>'
        f'<li><a href="{BASE}beginner-guide/">Beginner Guide: Range, Guns &amp; Santa Egg</a></li>'
        f'<li><a href="{BASE}classes-and-pvp/">Classes, PVP Battle, Goblin Rush &amp; Badges</a></li>'
        f'<li><a href="{BASE}gamepasses-and-upgrades/">Official GamePasses &amp; Robux Value Calculator</a></li>'
        "</ul>"
        "</div>"
    )
    return page_shell(
        title="404 Page Not Found — Snipe for Anime Guide",
        desc="Page not found in the Snipe for Anime guide section on Megabonk.org.",
        canonical=f"{SITE}{BASE}404",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-sniper-768.webp",
        include_ads=False,
        include_tools=False,
        noindex=True,
    )


def render_all(data: dict, codes_data: dict, email: str, as_of: dt.date) -> tuple:
    m = compute_metrics(data, codes_data, as_of)
    outputs = {}
    faqs = {}

    outputs[f"{GAME}/index.html"], faqs[f"{GAME}/index.html"] = render_hub(data, m)
    outputs[f"{GAME}/codes/index.html"], faqs[f"{GAME}/codes/index.html"] = render_codes(data, codes_data, m)
    outputs[f"{GAME}/beginner-guide/index.html"], faqs[f"{GAME}/beginner-guide/index.html"] = render_beginner(data, m)
    outputs[f"{GAME}/classes-and-pvp/index.html"], faqs[f"{GAME}/classes-and-pvp/index.html"] = render_classes_pvp(data, m)
    outputs[f"{GAME}/gamepasses-and-upgrades/index.html"], faqs[f"{GAME}/gamepasses-and-upgrades/index.html"] = render_gamepasses(data, m)
    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(m, email)
    outputs[f"{GAME}/404.html"] = render_404(m)
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    return {
        "_note": "Snipe for Anime GAME_HUB manifest (SOP v3.24-v3.126). Nav, breadcrumbs, related guides, footer, and registries are synced by scripts/register_page.py.",
        "game": GAME,
        "name": "Snipe for Anime",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "codes", "label": "Codes"},
            {"id": "beginner", "label": "Beginner Guide"},
            {"id": "classes", "label": "Classes & PVP"},
            {"id": "gamepasses", "label": "Gamepasses"},
            {"id": "about", "label": "About"},
        ],
        "nav": ["codes", "beginner-guide", "classes-and-pvp", "gamepasses-and-upgrades"],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"],
        },
        "footer": {
            "tagline": f"Unofficial Roblox guide & wiki for [PVP] Snipe For Anime: {m['active_codes_count']} active codes, Range & gun progression, Classes, PVP Battle, {m['badges_count']} badges & {m['gamepasses_count']} GamePasses.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with YWD Games or Roblox; game icons and artwork belong to their owners.",
            "version": f"Updated {m['updated_en']} · {m['update_label']}",
            "columns": [
                {
                    "label": "Core Guides",
                    "sections": [],
                    "links": [
                        {"label": "Active Codes & Redeem Steps", "href": f"{BASE}codes/"},
                        {"label": "Beginner Guide (First 30 Mins)", "href": f"{BASE}beginner-guide/"},
                        {"label": "Dummy & Base Slot Costs", "href": f"{BASE}beginner-guide/#range-and-base"},
                        {"label": "Official Game vs. Clones", "href": f"{BASE}beginner-guide/#clone-check"},
                    ],
                },
                {
                    "label": "Systems & Value",
                    "sections": [],
                    "links": [
                        {"label": "Classes & PVP Battle Guide", "href": f"{BASE}classes-and-pvp/"},
                        {"label": "Goblin Rush & Christmas Event", "href": f"{BASE}classes-and-pvp/#events"},
                        {"label": f"All {m['badges_count']} Official Badges", "href": f"{BASE}classes-and-pvp/#badges"},
                        {"label": "GamePasses & Robux Calculator", "href": f"{BASE}gamepasses-and-upgrades/"},
                    ],
                },
            ],
            "official": [
                {"label": "Official Roblox Experience", "href": m["official_url"]},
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
                "title": "Snipe for Anime Guide & Wiki: Codes, Classes & PVP",
                "short": "Overview",
                "section": "home",
                "updated": m["checked_date"],
            },
            {
                "slug": "codes",
                "title": "Snipe for Anime Codes (Dec 2026): Working & Expired",
                "short": "Codes",
                "section": "codes",
                "footer": True,
                "updated": m["codes_updated"],
                "related": ["beginner-guide", "classes-and-pvp", "gamepasses-and-upgrades"],
            },
            {
                "slug": "beginner-guide",
                "title": "Snipe for Anime Beginner Guide: Range, Guns & Cash",
                "short": "Beginner Guide",
                "section": "beginner",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["codes", "classes-and-pvp", "gamepasses-and-upgrades"],
            },
            {
                "slug": "classes-and-pvp",
                "title": "Snipe for Anime Classes, PVP Battle & Events Guide",
                "short": "Classes & PVP",
                "section": "classes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["codes", "beginner-guide", "gamepasses-and-upgrades"],
            },
            {
                "slug": "gamepasses-and-upgrades",
                "title": "Snipe for Anime Gamepasses & Upgrades (Robux Value)",
                "short": "Gamepasses",
                "section": "gamepasses",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["codes", "beginner-guide", "classes-and-pvp"],
            },
            {
                "slug": "about",
                "title": "About This Snipe for Anime Guide",
                "short": "About",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
            {
                "slug": "contact",
                "title": "Contact & Corrections for Snipe for Anime Guides",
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
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/codes/index.html",
        f"{GAME}/beginner-guide/index.html",
        f"{GAME}/classes-and-pvp/index.html",
        f"{GAME}/gamepasses-and-upgrades/index.html",
    ]
    tools_pages = [
        f"{GAME}/index.html",
        f"{GAME}/codes/index.html",
        f"{GAME}/classes-and-pvp/index.html",
        f"{GAME}/gamepasses-and-upgrades/index.html",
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
        "kind": "functional",
        "enabled": True,
        "authorization": f"{BUILD_DATE} SFA-EXEC local read-only code copy buttons, Classes/PVP/Badges filter table, and GamePass Robux budget calculator; zero network or browser storage.",
        "include": tools_pages,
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
        obj["change_reference"] = f"{BUILD_DATE} SFA-EXEC: add Snipe for Anime GAME_HUB (5 ordinary NitroPay Site 2373 + 4 local functional tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">Snipe for Anime guides and local tools</h2>'
        f'<p>Updated {esc(m["updated_en"])}. The Snipe for Anime code copy helpers, Classes and Badges filter table, and {m["gamepasses_count"]}-pass Robux budget calculator run entirely in browser memory with zero network calls and zero browser storage writes. '
        "Optional URL parameters such as ?cat=, ?tier=, ?sort=, ?q=, or ?item= pre-select local table rows without storing personal data or connecting to Roblox accounts. "
        "Ordinary Snipe for Anime guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373) and Umami analytics described above; section About, Contact, and 404 pages carry no advertising. "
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
            raise RuntimeError("Failed to update Snipe for Anime block in privacy-policy.html")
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
        f"{SITE}{BASE}classes-and-pvp/",
        f"{SITE}{BASE}gamepasses-and-upgrades/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-sniper-768.webp")
    return {
        "id": GAME,
        "name": "Snipe for Anime",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Official Snipe for Anime Roblox artwork showing an anime sniper aiming through a scope",
        "summary": f"Roblox anime sniping guide ({m['update_label']}): {m['active_codes_count']} active codes, Range & dummy route, Classes, PVP Battle, {m['badges_count']} badges & {m['gamepasses_count']}-pass Robux calculator.",
        "credit": "Official Roblox artwork © YWD Games.",
        "action": "Codes & Wiki",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": m["official_url"],
        "host": "roblox.com · official experience",
        "original_image": f"/assets/{GAME}/promo/hero-sniper-768.webp",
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
            if grp.get("id") == "action-survival":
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
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/codes/index.html",
            f"{GAME}/beginner-guide/index.html",
            f"{GAME}/classes-and-pvp/index.html",
            f"{GAME}/gamepasses-and-upgrades/index.html",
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_snipe_for_anime.py ({BUILD_DATE})."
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
    """Explicit single-source, anchor, FAQ, tools.js and mutation assertions (00 §0.2)."""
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
        if rel in (f"{GAME}/about/index.html", f"{GAME}/contact/index.html", f"{GAME}/404.html"):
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
        for raw_target, frag in re.findall(r'href="(/snipe-for-anime/[^"#]*)#([^"]+)"', html_s):
            target_path = raw_target.split("?", 1)[0]
            must(target_path in ids_by_url, f"unknown section link {target_path} in {rel}")
            must(frag in ids_by_url[target_path], f"broken cross-page anchor {target_path}#{frag} from {rel}")

    # Dynamic mutation checks
    mut_d = copy.deepcopy(data)
    mut_c = copy.deepcopy(codes_data)
    mut_d["meta"]["checked_date"] = "2027-01-09"
    mut_d["gamepasses"][0]["price"] = 19
    mut_c["codes"].append({
        "code": "TESTNEW",
        "reward": "99 Gems",
        "added": "2027-01-09",
        "status": "active",
        "verification": "Community-listed",
        "expires_at": None,
    })
    out_m, _f_m, mm = render_all(mut_d, mut_c, email, dt.date(2027, 1, 9))
    must(mm["gamepasses_total_robux"] == m0["gamepasses_total_robux"] + 10, "gamepasses_total_robux mutation mismatch")
    must(mm["active_codes_count"] == m0["active_codes_count"] + 1, "active_codes_count mutation mismatch")
    must("TESTNEW" in out_m[f"{GAME}/codes/index.html"], "new code missing on codes page")
    must("TESTNEW" in out_m[f"{GAME}/index.html"], "new code missing on hub hero strip")
    must("643 R$" in out_m[f"{GAME}/gamepasses-and-upgrades/index.html"], "mutated Robux sum missing")

    print(f"SELF-TEST PASS ({GAME}): {len(outputs)} pages + FAQ/anchor + dynamic mutation assertions OK.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build(sys.argv[1:])
