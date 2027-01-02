#!/usr/bin/env python3
"""Baseball Duels GAME_HUB generator — pure Python stdlib, single source of truth from data/baseball-duels-{data,codes}.json."""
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

GAME = "baseball-duels"
BASE = "/baseball-duels/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-30"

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
    """Dual-clock code partition: excludes future-dated additions, marks expires_at/expired_observed, flags review_by."""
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
    checked_date = data["meta"].get("checked_date", BUILD_DATE)
    codes_updated = codes_data.get("updated", checked_date)

    total_lucky = sum(int(c.get("amount", 0)) for c in active if c.get("reward_type") == "lucky_spins")
    total_tickets = sum(int(c.get("amount", 0)) for c in active if c.get("reward_type") == "tickets")
    total_release_cases = sum(int(c.get("amount", 0)) for c in active if c.get("reward_type") == "release_cases")
    total_xmas_cases = sum(int(c.get("amount", 0)) for c in active if c.get("reward_type") == "christmas_cases")
    total_allstar_cases = sum(int(c.get("amount", 0)) for c in active if c.get("reward_type") == "allstar_cases")
    total_free_cases = total_release_cases + total_xmas_cases + total_allstar_cases

    basic_cost = int(data["spin_rules"]["basic_spin_ticket_cost"])
    lucky_pity = int(data["spin_rules"]["lucky_spin_pity_value"])
    tickets_basic_spins = total_tickets // basic_cost
    code_pity_total = total_lucky * lucky_pity + tickets_basic_spins

    visible_bonus = [
        b for b in codes_data.get("bonus_unconfirmed_codes", [])
        if not b.get("added") or as_of >= parse_iso_date(b["added"])
    ]
    return {
        "checked_date": checked_date,
        "updated_en": format_date_en(checked_date),
        "codes_updated": codes_updated,
        "codes_updated_en": format_date_en(codes_updated),
        "review_by": codes_data["review_by"],
        "review_by_en": format_date_en(codes_data["review_by"]),
        "active_codes": active,
        "expired_codes": expired,
        "bonus_codes": visible_bonus,
        "active_codes_count": len(active),
        "expired_codes_count": len(expired),
        "codes_stale": is_stale,
        "total_lucky": total_lucky,
        "total_tickets": total_tickets,
        "total_release_cases": total_release_cases,
        "total_xmas_cases": total_xmas_cases,
        "total_allstar_cases": total_allstar_cases,
        "total_free_cases": total_free_cases,
        "tickets_basic_spins": tickets_basic_spins,
        "code_pity_total": code_pity_total,
        "basic_cost": basic_cost,
        "lucky_pity": lucky_pity,
        "slot_gems": int(data["spin_rules"]["second_slot_gem_cost"]),
        "update_label": data["meta"]["update_label"],
        "official_url": data["meta"]["official_url"],
        "group_url": data["meta"]["group_url"],
        "playing": int(data["meta"]["snapshot"]["playing"]),
        "visits": int(data["meta"]["snapshot"]["visits"]),
        "favorites": int(data["meta"]["snapshot"]["favorites"]),
        "approval_pct": data["meta"]["snapshot"]["approval_pct"],
        "group_members": int(data["meta"]["snapshot"]["group_members"]),
        "sampled_utc": data["meta"]["snapshot"].get("sampled_utc", f"{checked_date}T00:00:00Z"),
        "as_of": as_of,
        "has_2kccu_active": any(c["code"] == "2KCCU" for c in active),
        "pity_alt_2kccu": max(0, code_pity_total - 15),
        "lucky_alt_2kccu": max(0, total_lucky - 3),
        "release_alt_2kccu": total_release_cases + 5,
        "shop_items_count": len(data["shop_items"]),
        "abilities_count": len(data["verified_abilities"]),
        "rarity_tiers_count": len(data["rarity_odds"]),
        "builds_count": len(data.get("ability_builds", [])),
    }


def img_figure(web_path: str, alt: str, *, eager: bool = False) -> str:
    w, h = image_dims(web_path)
    ld = ' loading="eager"' if eager else ' loading="lazy"'
    return f'<figure class="bd-figure"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="{esc(alt)}"{ld}></figure>'


def icon_slot(web_path: str, *, large: bool = False) -> str:
    w, h = image_dims(web_path)
    cls = "bd-icon-slot bd-icon-slot--lg" if large else "bd-icon-slot"
    return f'<span class="{cls}"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="" loading="lazy"></span>'


def render_next_steps(items: list, aria_label: str = "Next guide actions") -> str:
    links = "".join(
        f'<a href="{esc(href)}"{" class=\"is-primary\"" if primary else ""}>'
        f'<span>{esc(label)}</span><span aria-hidden="true">&rarr;</span></a>'
        for label, href, primary in items
    )
    return f'<nav class="next-steps-bar" aria-label="{esc(aria_label)}">{links}</nav>'


def render_faq_section(faq_pairs: list, heading: str = "Frequently Asked Questions") -> str:
    cards = "".join(
        f'<div class="faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>'
        for q, a in faq_pairs
    )
    return f'<section id="faq" class="bd-section"><h2>{esc(heading)}</h2><div class="faq-list">{cards}</div></section>'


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
        f'<link rel="icon" href="/assets/{GAME}/brand-mark.svg" type="image/svg+xml">',
        '<link rel="preload" href="/assets/fonts/goldman-700-latin.woff2" as="font" type="font/woff2" crossorigin>',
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
        '<div class="bd-header-inner">'
        f'<a class="bd-brand" href="{BASE}">'
        f'<img src="/assets/{GAME}/brand-mark.svg" width="36" height="36" alt="">'
        '<span class="bd-brand-text"><span class="bd-brand-name">Baseball Duels</span>'
        '<span class="bd-brand-sub">Roblox Guide &amp; Wiki</span></span></a>'
        '<nav class="desktop-nav" aria-label="Section navigation"></nav>'
        '<details class="mobile-menu"><summary>Menu</summary>'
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
    hero_w, hero_h = image_dims(f"/assets/{GAME}/promo/hero-pitch-768.webp")
    g1_w, g1_h = image_dims(f"/assets/{GAME}/promo/stadium-day-768.webp")
    g2_w, g2_h = image_dims(f"/assets/{GAME}/promo/stadium-winter-768.webp")
    g3_w, g3_h = image_dims(f"/assets/{GAME}/promo/stadium-homerun-768.webp")

    if m["active_codes_count"] > 0:
        stale_hidden = "" if m["codes_stale"] else " hidden"
        stale_note = (
            f'<div class="stale-banner" data-review-by="{esc(m["review_by"])}"{stale_hidden}>'
            f'Verification due: {m["active_codes_count"]} listed codes from our {esc(m["codes_updated_en"])} pass (scheduled re-check {esc(m["review_by_en"])}).</div>'
        )
        rows = "".join(
            f'<tr><td><span class="code-pill">{esc(c["code"])}</span></td>'
            f'<td>{esc(c["reward"])}</td>'
            f'<td><button type="button" class="copy-btn" data-code="{esc(c["code"])}">Copy</button></td></tr>'
            for c in m["active_codes"][:6]
        )
        allstar_bit = f', and <strong>{m["total_allstar_cases"]} All-Star Cases</strong>' if m["total_allstar_cases"] > 0 else ""
        xmas_conj = "" if m["total_allstar_cases"] > 0 else "and "
        codes_preview = (
            f'{stale_note}'
            f'<p><strong>{m["active_codes_count"]} active codes</strong> listed ({esc(m["codes_updated_en"])}) worth '
            f'<strong>{m["total_lucky"]} Lucky Spins</strong>, <strong>{m["total_tickets"]:,} Tickets</strong>, '
            f'<strong>{m["total_release_cases"]} Release Cases</strong>, {xmas_conj}<strong>{m["total_xmas_cases"]} Christmas Cases</strong>{allstar_bit}.</p>'
            '<div class="table-wrap"><table class="bd-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Action</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            f'<p><a class="btn-primary" href="{BASE}codes/">See All {m["active_codes_count"]} Codes &amp; Redeem Path</a></p>'
        )
    else:
        codes_preview = (
            f'<p>No active codes listed as of {esc(m["codes_updated_en"])}. '
            f'<a href="{BASE}codes/">Open the Codes tracker</a> for expired codes and redemption steps.</p>'
        )

    odds_bars = "".join(
        '<div class="odds-row">'
        f'<div class="odds-row-top"><span>{esc(r["rarity"])}</span><span>{r["basic_odds_pct"]:g}% · {esc(r["pity_protected"])}</span></div>'
        f'<div class="odds-track"><div class="odds-fill odds-fill--{esc(r["color_token"])}" style="width:{max(3, min(100, r["basic_odds_pct"]))}%"></div></div>'
        "</div>"
        for r in data["rarity_odds"]
    )

    entries = [
        (
            f"{BASE}codes/",
            "Active Codes & Free Spins",
            (
                f"{m['active_codes_count']} active codes giving {m['total_lucky']} Lucky Spins, {m['total_tickets']:,} Tickets, and {m['total_free_cases']} free cases with Shop -> Offers redeem steps."
                if m["active_codes_count"] > 0
                else "Code status tracker, expired archive, and the verified Shop -> Offers redeem path."
            ),
            f"/assets/{GAME}/icons/icon-codes.webp",
            "Claim Codes" if m["active_codes_count"] > 0 else "Check Codes",
            True,
        ),
        (
            f"{BASE}tier-list/",
            "Ability & Rarity Tier List",
            "S-to-C ranking across all 5 Basic Odds tiers and verified in-game abilities (Twin Mirage, Boomerang, Focus, Small Ball) by match goal.",
            f"/assets/{GAME}/icons/icon-legendary-case.webp",
            "View Tier List",
            True,
        ),
        (
            f"{BASE}abilities-and-spins/",
            "Abilities, Odds & Pity Calculator",
            f"All {m['rarity_tiers_count']} Basic Odds tiers (60% to 0.01% Limited DOOM) with shareable ?preset= pity budget links.",
            f"/assets/{GAME}/icons/icon-abilities.webp",
            "Calculate Pity",
            False,
        ),
        (
            f"{BASE}pitching-and-batting/",
            "Pitching & Batting Mastery",
            "108 MPH short-line pitch patterns, gold vs. Great release bar timing, batting reticle reads, and 1v1/2v2/Rapid tactics.",
            f"/assets/{GAME}/icons/icon-pitching.webp",
            "Master Pitching",
            False,
        ),
        (
            f"{BASE}abilities/twin-mirage/",
            "Twin Mirage Build Guide",
            "Rare 35.05% strikeout setup: short-line shadow combos, 2-strike putaways, and 24-Gem Slot 2 pairing.",
            f"/assets/{GAME}/icons/icon-spins.webp",
            "Twin Mirage Build",
            False,
        ),
        (
            f"{BASE}abilities/boomerang/",
            "Boomerang Build Guide",
            "Rare 35.05% outer-corner hook setup: foul-to-strike tunneling, Practice Area calibration, and walk-hunter counters.",
            f"/assets/{GAME}/icons/icon-pass-premium.webp",
            "Boomerang Build",
            False,
        ),
        (
            f"{BASE}beginners-guide/",
            "Beginner's Guide & Platforms",
            "First-30-minute checklist, 1v1/2v2/Rapid modes, cross-play controls, and verified private server API status.",
            f"/assets/{GAME}/icons/icon-bat-lollipop.webp",
            "Start Here",
            False,
        ),
        (
            f"{BASE}cases-and-shop/",
            "Cases, Bat Skins & Shop Value",
            "All 10 tracked shop items with ?bpreset= currency planner for Tickets vs. Release Cases, Starter Pack, and Requiem Bundle.",
            f"/assets/{GAME}/icons/icon-release-case.webp",
            "Compare Shop Value",
            False,
        ),
    ]

    entries_html = "".join(
        f'<a class="bd-entry-card{" bd-entry-card--lead" if lead else ""}" href="{href}">'
        f'<div class="bd-entry-top">{icon_slot(ico, large=lead)}<h3 class="bd-entry-title">{esc(title)}</h3></div>'
        f'<p class="bd-entry-desc">{esc(desc)}</p>'
        f'<span class="bd-entry-cta">{esc(cta)} &rarr;</span></a>'
        for href, title, desc, ico, cta, lead in entries
    )

    build_cards_html = "".join(
        '<article class="bd-build-card">'
        f'<div class="bd-build-card-top">{icon_slot(b["loadout_slots"][0]["icon"], large=True)}'
        f'<div><h3>{esc(b["name"])}</h3><span class="tag tag-rare">{esc(b["rarity"])}</span></div></div>'
        f'<p>{esc(b["summary"])}</p>'
        '<div class="bd-build-card-links">'
        f'<a class="btn-primary" href="{BASE}{esc(b["url_slug"])}/">Full Build Guide</a>'
        f'<a class="btn-secondary" href="{BASE}abilities-and-spins/?preset={esc(b["preset"])}#pity-calculator">Pity Preset</a>'
        '</div></article>'
        for b in data.get("ability_builds", [])
    )

    visible_updates = [u for u in data["latest_updates"] if parse_iso_date(u["date"]) <= m["as_of"]]
    update_cards = []
    for u in visible_updates:
        u_title = u["title"]
        u_summary = u["summary"]
        if u["slug"] == "codes":
            if m["active_codes_count"] > 0:
                u_title = f"Codes Re-Check: {m['active_codes_count']} Active Codes ({m['visits'] / 1_000_000:.2f}M Visits)"
                u_summary = (
                    f"Re-verified {m['active_codes_count']} active codes ({m['total_lucky']} Lucky Spins + "
                    f"{m['total_tickets']:,} Tickets + {m['total_free_cases']} free cases) with Pity Calculator presets."
                )
            else:
                u_title = "Codes Re-Check: 0 Active Codes Listed"
                u_summary = "No active codes are currently listed as of this snapshot; check the Codes tracker for expired drops and redeem steps."
        update_cards.append(
            '<article class="bd-update-item">'
            f'<span class="bd-update-date">{esc(format_date_en(u["date"]))}</span>'
            f'<h3><a href="{BASE}{esc(u["slug"])}/">{esc(u_title)}</a></h3>'
            f'<p>{esc(u_summary)}</p></article>'
        )
    if not update_cards:
        update_cards.append(
            '<article class="bd-update-item">'
            f'<span class="bd-update-date">{esc(format_date_en(m["as_of"].isoformat()))}</span>'
            f'<h3><a href="{BASE}beginners-guide/">Baseline Guide Snapshot</a></h3>'
            '<p>Core pitching/batting mechanics, 5-tier ability Basic Odds, and shop prices active for this date.</p></article>'
        )
    updates_html = "".join(update_cards)

    faqs = [
        (
            "What is Baseball Duels on Roblox?",
            "Baseball Duels is a free-to-play 1v1 and 2v2 Roblox baseball game by DUDEAC Games where pitchers draw custom throw lines (shorter lines pitch faster) and batters aim with their reticle for Perfect Timing swings.",
        ),
        (
            "How many active Baseball Duels codes are available right now?",
            (
                (
                    f"There are {m['active_codes_count']} active codes listed as of {m['codes_updated_en']}, granting {m['total_lucky']} Lucky Spins, {m['total_tickets']:,} Tickets, {m['total_release_cases']} Release Cases, {m['total_xmas_cases']} Christmas Cases, and {m['total_allstar_cases']} All-Star Cases."
                    if m["total_allstar_cases"] > 0
                    else f"There are {m['active_codes_count']} active codes listed as of {m['codes_updated_en']}, granting {m['total_lucky']} Lucky Spins, {m['total_tickets']:,} Tickets, {m['total_release_cases']} Release Cases, and {m['total_xmas_cases']} Christmas Cases."
                )
                if m["active_codes_count"] > 0
                else f"No active codes are listed as of {m['codes_updated_en']}. Check the Codes page for expired codes and the official Shop -> Offers redeem steps."
            ),
        ),
        (
            "Where do you redeem codes in Baseball Duels?",
            "Finish the brief lobby tutorial, click Shop at the bottom of the screen, switch to the Offers tab (marked CODES), scroll to the bottom REDEEM CODE box, enter the code, and press Claim.",
        ),
        (
            "Which starter ability is best in Baseball Duels?",
            "Both Twin Mirage and Boomerang sit in the 35.05% Rare pool and are the strongest accessible pitching kits. Twin Mirage excels with short-line 108 MPH strikeout fastballs, while Boomerang freezes patient batters with outer-corner hooks.",
        ),
        (
            "How much does a Basic Spin cost and how does Pity work?",
            f"One Basic Spin costs {m['basic_cost']} Tickets and adds 1 Pity, while 1 Lucky Spin adds {m['lucky_pity']} Pity. The in-game checkpoints are 250 Pity for Legendary+, 500 Pity for Godlike+, and 1,000 Pity for a 50% Limited DOOM roll.",
        ),
        (
            "Can you play Baseball Duels on Mobile or Console with friends?",
            "Yes. Baseball Duels runs on PC, iOS/Android mobile (cross-play confirmed in live lobbies), and Xbox/PlayStation via Roblox, with 1v1, 2v2, and Rapid queues live. Private/VIP servers are currently disabled by the developer (Roblox API: createVipServersAllowed = false), so join a friend's public 20-player lobby via Friends to queue together.",
        ),
    ]

    hero_cta_codes = (
        f"Get {m['active_codes_count']} Active Codes"
        if m["active_codes_count"] > 0
        else "Check Codes &amp; Redeem Path"
    )
    hero_lead_codes = (
        f"{m['active_codes_count']} active codes ({m['total_lucky']} Lucky Spins + {m['total_tickets']:,} Tickets)"
        if m["active_codes_count"] > 0
        else "code status tracker"
    )

    main_html = (
        '<section class="bd-hero-band">'
        '<div class="bd-hero-inner">'
        '<div class="bd-hero-copy">'
        '<div class="bd-kicker-row">'
        '<span class="bd-badge-unofficial">Unofficial Fan Guide</span>'
        f'<span class="bd-status-line"><span>Roblox · Free</span> · <span>{esc(m["update_label"])}</span> · <span>Updated {esc(m["updated_en"])}</span></span>'
        "</div>"
        "<h1>Baseball Duels Guide &amp; Wiki</h1>"
        f'<p class="bd-hero-lead">Complete data-backed handbook for DUDEAC Games\' <strong>Baseball Duels</strong>: '
        f'{hero_lead_codes}, S-to-C ability tier list, single-ability build guides, shareable pity &amp; shop calculators, and 108 MPH pitching mastery.</p>'
        '<div class="bd-hero-actions">'
        f'<a class="btn-primary" href="{BASE}codes/">{hero_cta_codes}</a>'
        f'<a class="btn-secondary" href="{BASE}tier-list/">Ability Tier List</a>'
        f'<a class="btn-secondary" href="{BASE}abilities-and-spins/?preset=all-codes#pity-calculator">Pity Calculator</a>'
        f'<a class="btn-secondary" href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>'
        "</div>"
        '<div class="bd-scoreboard" aria-label="Roblox live snapshot">'
        f'<div class="bd-score-cell"><span class="bd-score-num">{m["playing"]:,}</span><span class="bd-score-lbl">Playing</span></div>'
        f'<div class="bd-score-cell"><span class="bd-score-num">{m["visits"] / 1_000_000:.2f}M</span><span class="bd-score-lbl">Visits</span></div>'
        f'<div class="bd-score-cell"><span class="bd-score-num">{m["approval_pct"]:.0f}%</span><span class="bd-score-lbl">Approval</span></div>'
        f'<div class="bd-score-cell"><span class="bd-score-num">{m["active_codes_count"]}</span><span class="bd-score-lbl">Codes</span></div>'
        "</div>"
        f'<p class="bd-hero-art-tag" style="text-align:left;margin-top:8px">Roblox API snapshot ({esc(m["sampled_utc"].replace("T", " ").replace("Z", " UTC"))}) · {m["favorites"]:,} Favorites · {m["group_members"]:,} DUDEAC Games members.</p>'
        "</div>"
        '<div class="bd-hero-art">'
        f'<img src="/assets/{GAME}/promo/hero-pitch-768.webp" width="{hero_w}" height="{hero_h}" '
        'alt="Official Baseball Duels Roblox artwork illustrating a hand drawing a curved cyan pitch path into the 3x3 strike zone" loading="eager">'
        '<p class="bd-hero-art-tag">Shorter drawn pitch lines raise velocity up to the observed 108 MPH gauge cap.</p>'
        "</div>"
        "</div>"
        "</section>"
        '<div class="bd-hub-container">'
        '<section id="start" class="bd-section" data-hub-entries>'
        "<h2>Core Baseball Duels Guides &amp; Tools</h2>"
        f'<div class="bd-entries-grid">{entries_html}</div>'
        "</section>"
        '<section id="ability-builds" class="bd-section">'
        "<h2>Meta Ability Builds at a Glance</h2>"
        "<p>Deep single-ability blueprints for every verified in-match kit, paired with one-click Pity Calculator presets and 24-Gem Slot 2 progression paths.</p>"
        f'<div class="bd-builds-grid">{build_cards_html}</div>'
        "</section>"
        '<div class="bd-preview-split">'
        '<section id="codes-preview" class="bd-preview-card">'
        "<h2>Latest Active Codes Preview</h2>"
        f"{codes_preview}"
        "</section>"
        '<section id="odds-preview" class="bd-preview-card">'
        "<h2>Ability Basic Odds &amp; Pity</h2>"
        f'<p>1 Basic Spin = <strong>{m["basic_cost"]} Tickets</strong> (1 Pity) · 1 Lucky Spin = <strong>{m["lucky_pity"]} Pity</strong> · 2nd Slot = <strong>{m["slot_gems"]} Gems</strong>.</p>'
        f'<div class="odds-bars">{odds_bars}</div>'
        f'<p><a class="btn-secondary" href="{BASE}abilities-and-spins/?preset=all-codes#pity-calculator">Open Shareable Pity Calculator &rarr;</a></p>'
        "</section>"
        "</div>"
        '<section id="updates" class="bd-section">'
        "<h2>Latest Patch &amp; Guide Updates</h2>"
        f'<div class="bd-updates-grid">{updates_html}</div>'
        "</section>"
        '<section id="about-game" class="bd-section">'
        "<h2>How Baseball Duels Works &amp; Stadium Modes</h2>"
        '<p>Developed by <strong>DUDEAC Games</strong> (Place ID 114183113258713), Baseball Duels strips baseball down to fast pitcher-vs-batter mind games. '
        'Pitchers sketch a custom line ending inside or around the strike zone and release on the top gold power bar for peak speed, while batters track the ball with their mouse or thumbstick for Perfect Timing hits. '
        f'Matches run in <strong>1v1</strong>, <strong>2v2</strong>, and <strong>Rapid</strong> queues (with 3v3 and 4v4 listed as Coming Soon), backed by F-key active abilities like <a href="{BASE}abilities/twin-mirage/">Twin Mirage</a>, <a href="{BASE}abilities/boomerang/">Boomerang</a>, and <a href="{BASE}abilities/focus-and-small-ball/">Focus &amp; Small Ball</a>.</p>'
        '<div class="bd-gallery-3">'
        f'<img src="/assets/{GAME}/promo/stadium-day-768.webp" width="{g1_w}" height="{g1_h}" alt="Daytime Baseball Duels stadium matchup showing pitcher and batter across the green diamond" loading="lazy">'
        f'<img src="/assets/{GAME}/promo/stadium-winter-768.webp" width="{g2_w}" height="{g2_h}" alt="Winter night Baseball Duels stadium event with snowy field and glowing pitch trail" loading="lazy">'
        f'<img src="/assets/{GAME}/promo/stadium-homerun-768.webp" width="{g3_w}" height="{g3_h}" alt="Holiday event batter swinging at a baseball under winter night stadium floodlights" loading="lazy">'
        "</div>"
        "</section>"
        f"{render_faq_section(faqs)}"
        "</div>"
    )

    html_s = page_shell(
        title="Baseball Duels Guide & Wiki: Codes, Abilities & Controls",
        desc="Baseball Duels Roblox guide (2027 Update (Dec 29, 2026)): 10 active codes, 5-tier ability odds & pity calculator, pitching controls, and shop prices.",
        canonical=f"{SITE}{BASE}",
        body_classes=f"{GAME}-hub",
        data_format="hub",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-pitch-768.webp",
        include_hub_css=True,
        include_ads=True,
        include_tools=True,
    )
    return html_s, faqs


def render_codes(data: dict, codes_data: dict, m: dict) -> tuple:
    stale_hidden = "" if m["codes_stale"] else " hidden"
    stale_banner = (
        f'<div class="stale-banner" data-review-by="{esc(m["review_by"])}"{stale_hidden}>'
        f'Review reminder: Code list snapshot from {esc(m["codes_updated_en"])} (scheduled re-check {esc(m["review_by_en"])}). Test each code in-game for server rotation.</div>'
    )

    video_cnt = sum(1 for c in m["active_codes"] if c.get("verification") == "video_redeemed")
    comm_cnt = m["active_codes_count"] - video_cnt

    if m["active_codes_count"] > 0:
        active_rows = "".join(
            f'<tr><td><span class="code-pill">{esc(c["code"])}</span></td>'
            f'<td><strong>{esc(c["reward"])}{"*" if c["code"] == "2KCCU" else ""}</strong></td>'
            f'<td>{esc(format_date_en(c["added"]))}</td>'
            f'<td><span class="tag {"tag-ok" if c.get("verification") == "video_redeemed" else "tag-gold"}">'
            f'{"In-game redeemed (Dec 28)" if c.get("verification") == "video_redeemed" else ("Community-listed · payout conflict*" if c["code"] == "2KCCU" else "Community-listed (Dec 29)")}</span></td>'
            f'<td><button type="button" class="copy-btn" data-code="{esc(c["code"])}">Copy</button></td></tr>'
            for c in m["active_codes"]
        )
        tier_note = (
            f" ({video_cnt} in-game redeemed, {comm_cnt} community-listed)"
            if comm_cnt > 0
            else f" ({video_cnt} in-game redeemed)"
        )
        conflict_note = (
            f'<p class="filter-meta">*<strong>2KCCU payout note:</strong> Most trackers list <strong>3 Lucky Spins</strong> '
            f'(used for the {m["total_lucky"]} Lucky Spins / {m["code_pity_total"]} Pity total below), while one tracker lists <strong>5 Release Cases</strong> '
            f'(which would put the active haul at {m["lucky_alt_2kccu"]} Lucky Spins / {m["pity_alt_2kccu"]} Pity and {m["release_alt_2kccu"]} Release Cases). Check your in-game claim popup.</p>'
            if m["has_2kccu_active"]
            else ""
        )
        active_table = (
            f'<p class="meta-line"><strong>{m["active_codes_count"]} active codes</strong>{tier_note} · updated {esc(m["codes_updated_en"])} · '
            f'Total free haul: {m["total_lucky"]} Lucky Spins, {m["total_tickets"]:,} Tickets, {m["total_release_cases"]} Release Cases, {m["total_xmas_cases"]} Christmas Cases'
            + (f', {m["total_allstar_cases"]} All-Star Cases' if m["total_allstar_cases"] > 0 else "")
            + '.</p>'
            f"{stale_banner}"
            '<div class="table-wrap"><table class="bd-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Verification Tier</th><th>Copy</th></tr></thead>'
            f'<tbody>{active_rows}</tbody></table></div>'
            f"{conflict_note}"
        )
    else:
        active_table = (
            f'<p class="meta-line"><strong>0 active codes</strong> · updated {esc(m["codes_updated_en"])}.</p>'
            f"{stale_banner}"
            '<div class="table-wrap"><table class="bd-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Status</th></tr></thead>'
            '<tbody><tr><td>None active</td><td>Waiting for next DUDEAC Games drop</td><td>Check expired list below</td></tr></tbody></table></div>'
        )

    if m["bonus_codes"]:
        bonus_rows = "".join(
            f'<tr><td><span class="code-pill">{esc(b["code"])}</span></td>'
            f'<td>{esc(b["reward"])}</td>'
            f'<td>{esc(b["notes"])}</td>'
            f'<td><button type="button" class="copy-btn" data-code="{esc(b["code"])}">Copy</button></td></tr>'
            for b in m["bonus_codes"]
        )
        bonus_block = (
            "<p>These unconfirmed seasonal/milestone codes appear on community trackers and are excluded from the verified reward totals above:</p>"
            '<div class="table-wrap"><table class="bd-table">'
            '<thead><tr><th>Code</th><th>Listed Reward</th><th>Notes</th><th>Copy</th></tr></thead>'
            f'<tbody>{bonus_rows}</tbody></table></div>'
        )
    else:
        bonus_block = f"<p>No unconfirmed seasonal or bonus codes are tracked as of {esc(format_date_en(m['as_of'].isoformat()))}.</p>"

    if m["expired_codes"]:
        exp_rows = "".join(
            f'<tr><td><span class="code-pill">{esc(c["code"])}</span></td><td>{esc(c["reward"])}</td>'
            f'<td>{esc(c.get("expired_observed") or c.get("expires_at") or "Expired")}</td></tr>'
            for c in m["expired_codes"]
        )
        expired_block = (
            '<div class="table-wrap"><table class="bd-table">'
            '<thead><tr><th>Expired Code</th><th>Former Reward</th><th>Status</th></tr></thead>'
            f'<tbody>{exp_rows}</tbody></table></div>'
        )
    elif m["active_codes_count"] > 0:
        expired_block = (
            "<p>No launch codes have been confirmed expired yet as of "
            f"{esc(m['codes_updated_en'])}. Seasonal holiday codes are the most likely to rotate out first once the holiday event ends.</p>"
        )
    else:
        expired_block = f"<p>No expired codes are archived as of {esc(format_date_en(m['as_of'].isoformat()))}.</p>"

    steps_li = "".join(f"<li>{esc(s)}</li>" for s in codes_data["redeem_steps"])

    next_bar = render_next_steps([
        (
            f"Load {m['code_pity_total']} Pity in Calculator" if m["active_codes_count"] > 0 else "Open Pity Calculator",
            f"{BASE}abilities-and-spins/?preset=all-codes#pity-calculator",
            True,
        ),
        ("Ability & Rarity Tier List", f"{BASE}tier-list/", False),
        ("Twin Mirage Build Guide", f"{BASE}abilities/twin-mirage/", False),
        ("Boomerang Build Guide", f"{BASE}abilities/boomerang/", False),
        ("108 MPH Pitching Mastery", f"{BASE}pitching-and-batting/", False),
        ("Tickets vs. Cases Planner", f"{BASE}cases-and-shop/?bpreset=code-loot#budget-planner", False),
    ], aria_label="Next steps after redeeming codes")

    sample_codes = [c["code"] for c in m["active_codes"][:2]]
    rejoin_hint = (
        f"so newly released milestone codes like {' or '.join(sample_codes)} register."
        if sample_codes
        else "so newly released milestone codes register."
    )
    release_hint = (
        "DUDEAC Games releases codes on concurrent player milestones, favorite counts, update delays, and seasonal patches."
        if not sample_codes
        else f"DUDEAC Games releases codes on concurrent player milestones (such as {sample_codes[0]}), favorite counts, update delays, and seasonal patches."
    )
    pity_faq_alt = (
        f" (or {m['pity_alt_2kccu']} Pity / {m['pity_alt_2kccu'] / 250 * 100:.1f}% if 2KCCU grants 5 Release Cases on your server)"
        if m["has_2kccu_active"]
        else ""
    )

    faqs = [
        (
            "Why is my Baseball Duels code not working?",
            f"Finish the initial lobby tutorial before opening Shop, match uppercase letters without trailing spaces, and rejoin a fresh Roblox server after a patch {rejoin_hint}",
        ),
        (
            "What is the total pity value of all active Baseball Duels codes?",
            (
                f"Redeeming all {m['active_codes_count']} active codes gives {m['total_lucky']} Lucky Spins ({m['total_lucky'] * m['lucky_pity']} Pity) plus {m['total_tickets']:,} Tickets ({m['tickets_basic_spins']} Basic Spins = {m['tickets_basic_spins']} Pity), totaling {m['code_pity_total']} Pity toward the 250 Legendary+ threshold{pity_faq_alt}."
                if m["active_codes_count"] > 0
                else "With 0 active codes currently listed, there is 0 Pity available from codes until DUDEAC Games releases a new drop."
            ),
        ),
        (
            "Should I spend code Tickets on Basic Spins or Release Cases?",
            (
                f"Put your {m['total_tickets']:,} code Tickets into {m['tickets_basic_spins']} Basic Spins first until you roll a strong Rare or better ability like Twin Mirage or Boomerang. You also get {m['total_release_cases']} free Release Cases from active codes for cosmetic bat skins."
                if m["active_codes_count"] > 0 and m["total_tickets"] > 0
                else "Whenever Ticket codes are active, put early Tickets into 250-Ticket Basic Spins before 500-Ticket cosmetic Release Cases until you land a strong Rare+ ability."
            ),
        ),
        (
            "When do new Baseball Duels codes release?",
            release_hint,
        ),
    ]

    main_html = (
        '<div class="article-head">'
        "<h1>Baseball Duels Codes (December 2026)</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["codes_updated_en"])} · {esc(m["update_label"])}</p>'
        f"{active_table}"
        f"{next_bar}"
        "</div>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#reward-value">Code Value Math</a>'
        '<a href="#how-to-redeem">How to Redeem</a>'
        '<a href="#bonus-codes">Seasonal &amp; Extra Codes</a>'
        '<a href="#expired-codes">Expired Codes</a>'
        '<a href="#where-to-find">Where New Codes Drop</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="reward-value" class="bd-section">'
        "<h2>Total Reward Value &amp; Best Way to Spend Code Loot</h2>"
        '<div class="stat-strip">'
        f'<div class="stat-card"><span class="stat-val">{m["total_lucky"]}</span><span class="stat-lbl">Lucky Spins ({m["total_lucky"] * m["lucky_pity"]} Pity)</span></div>'
        f'<div class="stat-card"><span class="stat-val">{m["total_tickets"]:,}</span><span class="stat-lbl">Tickets ({m["tickets_basic_spins"]} Basic Spins)</span></div>'
        f'<div class="stat-card"><span class="stat-val">{m["total_release_cases"]}</span><span class="stat-lbl">Free Release Cases</span></div>'
        f'<div class="stat-card"><span class="stat-val">{m["code_pity_total"]} / 250</span><span class="stat-lbl">Legendary+ Pity Progress</span></div>'
        "</div>"
        + (
            f"<p>Every Lucky Spin counts as <strong>5 Pity</strong> and each Basic Spin costs <strong>250 Tickets</strong> (1 Pity). "
            f"If you convert all {m['total_tickets']:,} code Tickets into {m['tickets_basic_spins']} Basic Spins instead of buying 500-Ticket Release Cases, your active codes push you to "
            f"<strong>{m['code_pity_total']} / 250 Pity ({m['code_pity_total'] / 250 * 100:.1f}%)</strong> toward the 250-Pity Legendary+ guarantee"
            + (
                f" (or <strong>{m['pity_alt_2kccu']} / 250 Pity ({m['pity_alt_2kccu'] / 250 * 100:.1f}%)</strong> if 2KCCU grants 5 Release Cases instead of 3 Lucky Spins on your server). "
                if m["has_2kccu_active"]
                else ". "
            )
            + f'Use the <a href="{BASE}abilities-and-spins/?preset=all-codes#pity-calculator">Abilities &amp; Pity Calculator</a> to see how many spins remain, or compare starter rolls in our <a href="{BASE}tier-list/">Ability Tier List</a>.</p>'
            if m["active_codes_count"] > 0
            else f'<p>Every Lucky Spin counts as <strong>5 Pity</strong> and each Basic Spin costs <strong>250 Tickets</strong> (1 Pity). With 0 active codes listed right now, use the <a href="{BASE}abilities-and-spins/#pity-calculator">Abilities &amp; Pity Calculator</a> with your match-earned Tickets to plan toward the 250-Pity Legendary+ guarantee.</p>'
        )
        + "</section>"
        '<section id="how-to-redeem" class="bd-section">'
        "<h2>How to Redeem Codes in Baseball Duels</h2>"
        f"<ol>{steps_li}</ol>"
        + img_figure(
            f"/assets/{GAME}/frames/redeem-codes-shop.webp",
            "Baseball Duels Shop Offers screen showing Premium Pass, Deluxe Pass, and the bottom REDEEM CODE input box with green Claim button",
            eager=False,
        )
        + "<p>Tip: Open <strong>Daily Rewards</strong> and <strong>Level Rewards</strong> in the lobby right after claiming codes to collect extra Basic Spins and Tickets before entering your first match.</p>"
        "</section>"
        '<section id="bonus-codes" class="bd-section">'
        "<h2>Unconfirmed &amp; Seasonal Codes to Test</h2>"
        f"{bonus_block}"
        "</section>"
        '<section id="expired-codes" class="bd-section">'
        "<h2>Expired Baseball Duels Codes</h2>"
        f"{expired_block}"
        "</section>"
        '<section id="where-to-find" class="bd-section">'
        "<h2>Where New Codes Are Posted</h2>"
        f'<p>DUDEAC Games posts fresh milestone codes in their community server linked from the official '
        f'<a href="{esc(m["group_url"])}" target="_blank" rel="noopener noreferrer">DUDEAC Games Roblox Group</a> '
        f'and on the <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Baseball Duels Roblox page</a>. '
        f'After claiming your spins, practice 108 MPH lines in our <a href="{BASE}pitching-and-batting/">Pitching &amp; Batting Mastery Guide</a> or follow the <a href="{BASE}beginners-guide/">Beginner\'s Guide</a>.</p>'
        "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title="Baseball Duels Codes (Dec 2026): Working Spins & Tickets",
        desc=f"All {m['active_codes_count']} active Baseball Duels Roblox codes for December 2026 ({m['total_lucky']} Lucky Spins, {m['total_tickets']:,} Tickets & free cases) with Shop redeem steps.",
        canonical=f"{SITE}{BASE}codes/",
        body_classes=f"{GAME}-guide",
        data_format="codes",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/redeem-codes-shop.webp",
        include_hub_css=False,
        include_ads=True,
        include_tools=True,
    )
    return html_s, faqs


def render_tier_list(data: dict, m: dict) -> tuple:
    tiers = data["tier_list"]["tiers"]
    tier_rows_html = []
    for t in tiers:
        chips = "".join(
            f'<a class="tier-chip" href="#{esc(e["slug"])}-detail">'
            f'<img src="{esc(e["icon"])}" width="32" height="32" alt="" loading="lazy">'
            f'<span>{esc(e["name"])}</span></a>'
            for e in t["entries"]
        )
        tier_rows_html.append(
            f'<div class="tier-row">'
            f'<div class="tier-grade tier-grade--{esc(t["tone"])}">{esc(t["grade"])}</div>'
            f'<div class="tier-chips">{chips}</div>'
            "</div>"
        )

    goal_rows = "".join(
        f'<tr><td><strong>{esc(g["goal"])}</strong></td>'
        f'<td><strong>{esc(g["pick"])}</strong></td>'
        f'<td>{esc(g["why"])}</td>'
        f'<td>{esc(g["tradeoff"])}</td></tr>'
        for g in data["tier_list"]["goal_picks"]
    )

    detail_sections = []
    for t in tiers:
        cards = "".join(
            f'<article id="{esc(e["slug"])}-detail" class="info-card">'
            f'<div class="info-card-head">{icon_slot(e["icon"])}'
            f'<div><h3>{esc(e["name"])}</h3><span class="tag tag-{esc(t["tone"])}">{esc(e["odds"])}</span></div></div>'
            f'<p><strong>Role:</strong> {esc(e["role"])}. {esc(e["why"])}</p>'
            f'<p><a href="{esc(e["href"])}">Open detailed guide &rarr;</a></p>'
            "</article>"
            for e in t["entries"]
        )
        detail_sections.append(
            f'<section id="tier-{esc(t["grade"].lower())}" class="bd-section">'
            f'<h2>{esc(t["label"])}</h2>'
            f'<div class="card-grid-2">{cards}</div>'
            "</section>"
        )

    next_bar = render_next_steps([
        ("Twin Mirage Build Guide", f"{BASE}abilities/twin-mirage/", True),
        ("Boomerang Build Guide", f"{BASE}abilities/boomerang/", False),
        ("Focus & Small Ball Guide", f"{BASE}abilities/focus-and-small-ball/", False),
        ("Pity Calculator (250/500)", f"{BASE}abilities-and-spins/?preset=legendary-250#pity-calculator", False),
        (f"Claim {m['active_codes_count']} Active Codes" if m["active_codes_count"] > 0 else "Check Active Codes", f"{BASE}codes/", False),
        ("108 MPH Pitching Mastery", f"{BASE}pitching-and-batting/", False),
    ], aria_label="Next tier list actions")

    pity_code_answer = (
        f"Active codes currently give {m['total_lucky']} Lucky Spins and {m['total_tickets']:,} Tickets ({m['code_pity_total']}/250 Pity toward Legendary+)."
        if m["active_codes_count"] > 0
        else "Earn Tickets in 1v1 and Rapid matches (250 Tickets = 1 Basic Spin = 1 Pity) and watch the Codes page for Lucky Spin drops."
    )

    faqs = [
        (
            "What is the best early ability in Baseball Duels?",
            "Twin Mirage and Boomerang are our top editorial early-game picks because both sit in the 35.05% Rare pool and offer strong pitching utility in 1v1 and 2v2 matches before you reach 250 Legendary+ pity.",
        ),
        (
            "How are Baseball Duels tier rankings structured right now?",
            "Rankings combine the exact in-game 5-tier Basic Odds and pity hierarchy (DOOM 0.01%, Godly 0.94%, Legendary 4%, Rare 35.05%, Common 60%) with the four abilities verified directly in live matches (Twin Mirage, Boomerang, Focus, and Small Ball).",
        ),
        (
            "Should I keep rolling for Godly or save for 2x Luck?",
            f"Lock Twin Mirage or Boomerang in Slot 1, buy the 24-Gem 2nd Ability Slot, and bank Lucky Spins (+5 Pity each) for 2x Luck events. {pity_code_answer}",
        ),
        (
            "Do Bat Skins or Finishers affect the Baseball Duels tier list?",
            "No. Bat Skins (Classic, Lollipop, Requiem Bundle) and Finishers in Inventory are purely cosmetic and sit in C-Tier for progression spending.",
        ),
    ]

    main_html = (
        '<div class="article-head">'
        "<h1>Baseball Duels Tier List (December 2026)</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])} · Editorial &amp; Community-Reported Progression Rankings · ranked for 1v1, 2v2 &amp; F2P progression</p>'
        '<p class="lead-answer">This editorial progression tier list separates verified in-game rarity pools (<strong>DOOM 0.01%</strong>, <strong>Godly 0.94%</strong>, <strong>Legendary 4%</strong>, plus <strong>250 Legendary+</strong> and <strong>500 Godlike+</strong> "or higher" pity bars) from our match-value rankings of the four live-verified abilities (<strong>Twin Mirage</strong>, <strong>Boomerang</strong>, <strong>Focus</strong>, <strong>Small Ball</strong>) and the 24-Gem 2nd Slot.</p>'
        f'<div class="tier-grid">{"".join(tier_rows_html)}</div>'
        f"{next_bar}"
        "</div>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#best-by-goal">Best Picks by Goal</a>'
        '<a href="#tier-s">S-Tier</a>'
        '<a href="#tier-a">A-Tier</a>'
        '<a href="#tier-b">B-Tier</a>'
        '<a href="#tier-c">C-Tier</a>'
        '<a href="#roll-roadmap">Pity Roadmap</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="best-by-goal" class="bd-section">'
        "<h2>Best Picks by Match Goal</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Player Goal</th><th>Best Pick</th><th>Why It Wins</th><th>Trade-Off</th></tr></thead>'
        f'<tbody>{goal_rows}</tbody></table></div>'
        "</section>"
        + "".join(detail_sections)
        + '<section id="roll-roadmap" class="bd-section">'
        "<h2>Patch 2027 Pity &amp; Roll Upgrade Roadmap</h2>"
        "<ol>"
        + (
            f'<li><strong>Claim free spins first:</strong> Redeem <a href="{BASE}codes/">all {m["active_codes_count"]} active codes</a> ({m["total_lucky"]} Lucky Spins + {m["total_tickets"]:,} Tickets = {m["code_pity_total"]} Pity).</li>'
            if m["active_codes_count"] > 0
            else f'<li><strong>Check active drops first:</strong> Visit the <a href="{BASE}codes/">Codes page</a> and claim Daily/Level Rewards for free Basic Spins.</li>'
        )
        + f'<li><strong>Secure an A-Tier Rare starter:</strong> Roll 250-Ticket Basic Spins until you hit <a href="{BASE}abilities/twin-mirage/">Twin Mirage</a> or <a href="{BASE}abilities/boomerang/">Boomerang</a>.</li>'
        f'<li><strong>Unlock Slot 2 ({m["slot_gems"]} Gems):</strong> Never roll over your starter Rare—unlock the second slot so Slot 2 absorbs all pity rolls.</li>'
        f'<li><strong>Target 250 &amp; 500 Pity during 2x Luck:</strong> Track exact remaining spins in the <a href="{BASE}abilities-and-spins/?preset=legendary-250#pity-calculator">Shareable Pity Calculator</a>.</li>'
        "</ol>"
        + img_figure(
            f"/assets/{GAME}/frames/abilities-odds-boomerang.webp",
            "Baseball Duels Abilities menu displaying the 5-tier Basic Odds breakdown, 2x Luck indicator, and 250/500/1000 pity thresholds alongside Rare Boomerang",
        )
        + img_figure(
            f"/assets/{GAME}/frames/abilities-twin-mirage.webp",
            "Baseball Duels Abilities screen displaying Rare Twin Mirage with its two-shadow pitching description and active pity counter",
        )
        + "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title="Baseball Duels Tier List (Dec 2026): Best Abilities & Rarities",
        desc="Baseball Duels ability & rarity tier list: S-to-C rankings across DOOM, Godly, Legendary, Twin Mirage, Boomerang, Focus & Small Ball with pity roadmap.",
        canonical=f"{SITE}{BASE}tier-list/",
        body_classes=f"{GAME}-guide",
        data_format="tier",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/abilities-odds-boomerang.webp",
        include_hub_css=False,
        include_ads=True,
        include_tools=False,
    )
    return html_s, faqs


def render_ability_build(b: dict, data: dict, m: dict) -> tuple:
    slots_html = "".join(
        '<div class="loadout-slot">'
        f'<img src="{esc(s["icon"])}" width="44" height="44" alt="" loading="eager">'
        f'<div><div class="slot-k">{esc(s["k"])}</div>'
        f'<div class="slot-v">{esc(s["v"])}</div>'
        f'<div class="slot-n">{esc(s["n"])}</div></div></div>'
        for s in b["loadout_slots"]
    )

    other_builds = [
        (f"{ob['name']} Build", f"{BASE}{ob['url_slug']}/", False)
        for ob in data.get("ability_builds", [])
        if ob["slug"] != b["slug"]
    ]
    next_items = [
        ("Exact 5-Tier Basic Odds", f"{BASE}abilities-and-spins/#basic-odds", True),
        ("Ability & Rarity Tier List", f"{BASE}tier-list/", False),
        ("108 MPH Pitching Mastery", f"{BASE}pitching-and-batting/", False),
        (f"Active Codes ({m['active_codes_count']})" if m["active_codes_count"] > 0 else "Codes & Redeem Path", f"{BASE}codes/", False),
    ] + other_builds[:2]
    next_bar = render_next_steps(next_items, aria_label=f"Next actions for {b['name']} build")

    media_cards_html = "".join(
        '<div class="media-card">'
        f'<img src="{esc(mc["img"])}" width="{image_dims(mc["img"])[0]}" height="{image_dims(mc["img"])[1]}" alt="{esc(mc["alt"])}" loading="lazy">'
        f'<h3>{esc(mc["title"])}</h3>'
        f'<p>{esc(mc["text"])}</p>'
        "</div>"
        for mc in b["media_cards"]
    )

    order_rows = "".join(
        f'<tr><td><strong>{esc(r["count"])}</strong></td>'
        f'<td>{esc(r["line"])}</td>'
        f'<td>{esc(r["meter"])}</td>'
        f'<td>{esc(r["goal"])}</td></tr>'
        for r in b["pitch_order"]
    )

    phases_li = "".join(f"<li>{esc(p)}</li>" for p in b["phases"])

    alt_rows = "".join(
        f'<tr><td><strong>{esc(a["situation"])}</strong></td>'
        f'<td>{esc(a["swap"])}</td>'
        f'<td>{esc(a["tradeoff"])}</td></tr>'
        for a in b["alternatives"]
    )

    mistakes_li = "".join(f"<li>{esc(mk)}</li>" for mk in b["mistakes"])
    faqs = [(q, a) for q, a in b["faqs"]]

    code_callout = (
        f'Start with <a href="{BASE}codes/">all {m["active_codes_count"]} active codes</a> ({m["total_tickets"]:,} Tickets = {m["tickets_basic_spins"]} Basic Spins + {m["total_lucky"]} Lucky Spins) to roll without spending Robux.'
        if m["active_codes_count"] > 0
        else f'Check the <a href="{BASE}codes/">Codes page</a> and grind 1v1/Rapid matches for 250-Ticket Basic Spins.'
    )

    main_html = (
        '<div class="article-head">'
        f'<h1>{esc(b["h1"])}</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])} · {esc(b["rarity"])}</p>'
        "</div>"
        '<section class="loadout" aria-label="Recommended ability loadout">'
        '<div class="loadout-head">'
        f'<span class="loadout-title">{esc(b["name"])} · {esc(b["role"])}</span>'
        f'<span class="budget-pill">{esc(b["badge"])}</span>'
        "</div>"
        f'<div class="loadout-grid">{slots_html}</div>'
        f'<p class="loadout-summary"><strong>In-game note:</strong> &ldquo;{esc(b["in_game_quote"])}&rdquo; {esc(b["summary"])} {code_callout}</p>'
        '<div class="loadout-cta-row">'
        f'<a class="btn-primary" href="{BASE}abilities-and-spins/?preset={esc(b["preset"])}#pity-calculator">Load Preset in Pity Calculator &rarr;</a>'
        f'<a class="btn-secondary" href="{BASE}cases-and-shop/?bpreset=slot-2#budget-planner">Plan 24-Gem Slot 2</a>'
        "</div>"
        f"{next_bar}"
        "</section>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#core-setup">Core Setup &amp; Visuals</a>'
        '<a href="#count-priority">Count &amp; Trigger Order</a>'
        '<a href="#match-phases">Progression &amp; Rotation</a>'
        '<a href="#alternatives">Alternatives</a>'
        '<a href="#mistakes">Common Mistakes</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="core-setup" class="bd-section">'
        f'<h2>{esc(b["name"])} Core Setup &amp; In-Game Execution</h2>'
        f'<div class="media-grid">{media_cards_html}</div>'
        "</section>"
        '<section id="count-priority" class="bd-section">'
        "<h2>Count-by-Count Pitch &amp; Ability Priority</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Match Count / Phase</th><th>Drawn Line / Action</th><th>Meter &amp; Release</th><th>Tactical Goal</th></tr></thead>'
        f'<tbody>{order_rows}</tbody></table></div>'
        "</section>"
        '<section id="match-phases" class="bd-section">'
        "<h2>Stage-by-Stage Progression &amp; Match Rotation</h2>"
        f"<ol>{phases_li}</ol>"
        "</section>"
        '<section id="alternatives" class="bd-section">'
        "<h2>Alternatives &amp; Roll Substitutions</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Scenario</th><th>Recommended Swap</th><th>Trade-Off</th></tr></thead>'
        f'<tbody>{alt_rows}</tbody></table></div>'
        "</section>"
        '<section id="mistakes" class="bd-section">'
        f'<h2>Common {esc(b["name"])} Mistakes to Avoid</h2>'
        f"<ul>{mistakes_li}</ul>"
        f'<p>Compare {esc(b["name"])} against every tier in our <a href="{BASE}tier-list/">Ability &amp; Rarity Tier List</a> or refine your drawn curves in the <a href="{BASE}pitching-and-batting/">Pitching &amp; Batting Mastery Guide</a>.</p>'
        "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title=b["title"],
        desc=b["desc"],
        canonical=f"{SITE}{BASE}{b['url_slug']}/",
        body_classes=f"{GAME}-guide",
        data_format="build",
        main_html=main_html,
        og_image=b["og_image"],
        include_hub_css=False,
        include_ads=True,
        include_tools=False,
    )
    return html_s, faqs


def render_pitching_batting(data: dict, m: dict) -> tuple:
    pattern_rows = "".join(
        f'<tr><td><strong>{esc(p["name"])}</strong></td>'
        f'<td>{esc(p["shape"])}</td>'
        f'<td>{esc(p["speed"])}</td>'
        f'<td>{esc(p["release"])}</td>'
        f'<td>{esc(p["best_count"])}</td>'
        f'<td>{esc(p["ability_synergy"])}</td></tr>'
        for p in data["pitch_patterns"]
    )

    modes_rows = "".join(
        f'<tr><td><strong>{esc(gm["name"])}</strong></td>'
        f'<td><span class="tag {"tag-ok" if "Live" in gm["status"] else "tag-gold"}">{esc(gm["status"])}</span></td>'
        f'<td>{esc(gm["format"])}</td>'
        f'<td>{esc(gm["best_for"])}</td></tr>'
        for gm in data["game_modes"]
    )

    next_bar = render_next_steps([
        ("Twin Mirage Pitching Build", f"{BASE}abilities/twin-mirage/", True),
        ("Boomerang Curveball Build", f"{BASE}abilities/boomerang/", False),
        ("Focus & Small Ball Guide", f"{BASE}abilities/focus-and-small-ball/", False),
        ("Ability & Rarity Tier List", f"{BASE}tier-list/", False),
        ("Pity Budget Calculator", f"{BASE}abilities-and-spins/?preset=all-codes#pity-calculator", False),
        ("Beginner 30-Min Checklist", f"{BASE}beginners-guide/", False),
    ], aria_label="Next gameplay mastery actions")

    faqs = [
        (
            "How do you reach 108 MPH pitches in Baseball Duels?",
            "Keep your drawn cyan pitch line short and compact to the strike-zone edge (the left gauge confirms 'Shorter is faster!'), then hold the charge meter and let go inside the top gold zone (Release on gold).",
        ),
        (
            "What is the difference between the gold zone and green GREAT zone when pitching?",
            "The in-game charge bar prompts Release on gold at the top cap for peak release quality, while releasing slightly earlier inside the green band below it registers GREAT.",
        ),
        (
            "How do you hit home runs consistently in Baseball Duels?",
            "Anchor your circular aim reticle near the center of the transparent strike box, track short-line heat vs. curved trails early, let clear balls pass to work the 4-ball walk counter, and save F Focus Ready for high-leverage counts.",
        ),
        (
            "Are 3v3 and 4v4 modes playable yet?",
            "Not yet—1v1, 2v2 (NEW), and RAPID queues plus Play Area and Practice Area are live, while 3v3 and 4v4 appear locked as Coming Soon in the Game Modes menu.",
        ),
    ]

    main_html = (
        '<div class="article-head">'
        "<h1>Baseball Duels Pitching &amp; Batting Guide: 108 MPH Fastballs &amp; Timing</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])}</p>'
        '<div class="answer-box">'
        "<p><strong>5 Rules That Immediately Raise Your Win Rate:</strong></p>"
        "<ol>"
        "<li><strong>Draw shorter lines for speed:</strong> Compact lines keep your gauge near the observed <strong>108 MPH</strong> cap, whereas wide looping scribbles lose velocity.</li>"
        "<li><strong>Release on gold, not just green GREAT:</strong> Hold the left vertical bar until it hits the top gold cap on strikeout pitches.</li>"
        "<li><strong>Tunnel fastballs and hooks off the same corner:</strong> Mix high-heat fastballs with <a href=\"/baseball-duels/abilities/boomerang/\">Boomerang</a> hooks or <a href=\"/baseball-duels/abilities/twin-mirage/\">Twin Mirage</a> shadows on 2-strike counts.</li>"
        "<li><strong>Read the opponent's nameplate:</strong> Live HUD nameplates reveal both platform icons (PC/Mobile cross-play) and equipped ability tags before the pitch leaves their hand.</li>"
        "<li><strong>Hold F-key abilities for leverage:</strong> Save <strong>F Focus Ready</strong> (batting) and <strong>F Small Ball / Twin Mirage Ready</strong> (pitching) for 2-strike or runner-on-base moments.</li>"
        "</ol>"
        "</div>"
        f"{next_bar}"
        "</div>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#pitch-patterns">4 Pitch Patterns</a>'
        '<a href="#gold-release">Gold vs. Great Release</a>'
        '<a href="#batting-timing">Batting Reticle &amp; Focus</a>'
        '<a href="#mode-tactics">1v1, 2v2 &amp; Rapid Tactics</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="pitch-patterns" class="bd-section">'
        "<h2>4 Winning Pitch-Drawing Patterns (Speed vs. Break)</h2>"
        "<p>Every pitch starts inside an 11-second countdown (<strong>DRAW YOUR PITCH — Release to set your aim</strong>). Use the four patterns below to avoid becoming predictable:</p>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Pitch Pattern</th><th>Drawn Line Shape</th><th>Speed Profile</th><th>Target Release</th><th>Best Count</th><th>Ability Synergy</th></tr></thead>'
        f'<tbody>{pattern_rows}</tbody></table></div>'
        + img_figure(
            f"/assets/{GAME}/frames/pitch-draw-line.webp",
            "Baseball Duels pitching HUD showing cyan S-curve trajectory into the strike box, 108 MPH Shorter is faster gauge, and 11-second pitch clock",
        )
        + "</section>"
        '<section id="gold-release" class="bd-section">'
        "<h2>Gold Release Cap vs. Green GREAT Band</h2>"
        "<p>After locking your trajectory, hold to fill the left vertical power bar:</p>"
        "<ul>"
        "<li><strong>Top Gold Zone (Release on gold):</strong> In-game HUD prompts <strong>Release on gold</strong> at the top of the vertical meter; tactical recommendation: aim for the gold cap on short-line fastballs and 2-strike putaways.</li>"
        "<li><strong>Green GREAT Band:</strong> Registers <strong>GREAT</strong> when releasing slightly below the top gold cap, serving as a reliable timing fallback on medium S-curves.</li>"
        "<li><strong>Warm-Up Calibration:</strong> Spend 2 minutes in the <strong>Practice Area</strong> hitting three consecutive gold releases whenever you switch between PC mouse, Mobile touch, or Console controller.</li>"
        "</ul>"
        + img_figure(
            f"/assets/{GAME}/frames/pitch-gold-meter.webp",
            "Baseball Duels vertical charge bar showing top gold Release on gold cap, green Great band, and F SMALL BALL READY active gauge",
        )
        + "</section>"
        '<section id="batting-timing" class="bd-section">'
        "<h2>Batting Reticle Control, Perfect Timing &amp; Cross-Play Reads</h2>"
        "<ul>"
        "<li><strong>Park Near Center, Snap to Edges:</strong> Keep your white circular reticle centered inside the transparent strike zone before the throw so you have the shortest mouse or thumbstick distance to all four corners.</li>"
        "<li><strong>Work the Count (4 Balls / 3 Strikes / 3 Outs):</strong> Watch the top-right diamond HUD. Letting wide S-curves go by forces pitchers back into the strike box on 2-0 or 3-1 counts where you can hunt fastballs.</li>"
        "<li><strong>Deploy F Focus Ready Smartly:</strong> Even if you carry a pitching Rare like Twin Mirage, your batting bar charges to <strong>F FOCUS READY</strong>—save it for runners on base or a pitcher's 2-strike putaway. Read our <a href=\"/baseball-duels/abilities/focus-and-small-ball/\">Focus &amp; Small Ball Guide</a> for full meter pacing.</li>"
        "</ul>"
        + img_figure(
            f"/assets/{GAME}/frames/batting-focus-hud.webp",
            "Baseball Duels batting view showing transparent strike zone, white aim reticle, Mouse Aim and Left Click Swing controls, and F FOCUS READY bar",
        )
        + "</section>"
        '<section id="mode-tactics" class="bd-section">'
        "<h2>1v1, 2v2, RAPID &amp; Upcoming 3v3/4v4 Mode Tactics</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Mode / Lobby Area</th><th>Status</th><th>Format</th><th>Best Strategy</th></tr></thead>'
        f'<tbody>{modes_rows}</tbody></table></div>'
        + img_figure(
            f"/assets/{GAME}/frames/game-modes-menu.webp",
            "Baseball Duels Game Modes menu showing live 1v1, NEW 2v2, RAPID, locked 3v3 and 4v4 Coming Soon, Play Area, and Practice Area",
        )
        + f'<p>Need more Tickets for Basic Spins? Queue <strong>RAPID</strong> for the fastest at-bats per minute, claim <a href="{BASE}codes/">active codes</a>, and plan your upgrades in the <a href="{BASE}cases-and-shop/">Cases &amp; Shop Value Guide</a>.</p>'
        "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title="Baseball Duels Pitching & Batting Guide: 108 MPH Fastballs & Timing",
        desc="Master Baseball Duels gameplay: 108 MPH short-line pitch patterns, gold release bar timing, batting reticle Perfect Timing, F-abilities & 1v1/2v2/Rapid tactics.",
        canonical=f"{SITE}{BASE}pitching-and-batting/",
        body_classes=f"{GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/pitch-draw-line.webp",
        include_hub_css=False,
        include_ads=True,
        include_tools=False,
    )
    return html_s, faqs


def render_abilities(data: dict, m: dict) -> tuple:
    odds_rows = "".join(
        f'<tr><td><span class="entity-cell">{icon_slot(r["icon"])}'
        f'<span class="tag tag-{esc(r["color_token"])}">{esc(r["rarity"])}</span></span></td>'
        f'<td><strong>{r["basic_odds_pct"]:g}%</strong></td>'
        f'<td>{esc(r["pity_protected"])}</td>'
        f'<td>{esc(r["advice"])}</td></tr>'
        for r in data["rarity_odds"]
    )

    pity_rows = "".join(
        f'<tr><td><strong>{esc(pt["label"])}</strong></td>'
        f'<td>{pt["threshold"]:,} Pity</td>'
        f'<td>{pt["lucky_spins_needed"]:,} Lucky Spins</td>'
        f'<td>{pt["basic_tickets_needed"]:,} Tickets</td>'
        f'<td>{esc(pt["guarantee"])}</td></tr>'
        for pt in data["spin_rules"]["pity_tiers"]
    )

    ab_rows = "".join(
        f'<tr id="ab-{esc(a["slug"])}" data-slug="{esc(a["slug"])}" data-role="{esc(a["role"].lower())}" data-name="{esc(a["name"].lower())}" data-order="{idx}">'
        f'<td><span class="entity-cell">{icon_slot(a["icon"])}<a href="{esc(a["build_url"])}">{esc(a["name"])}</a></span></td>'
        f'<td><span class="tag {"tag-rare" if a["rarity"] == "Rare" else "tag-gold"}">{esc(a["rarity"])}</span></td>'
        f'<td>{esc(a["role"])}</td>'
        f'<td>{esc(a["activation"])}</td>'
        f'<td>{esc(a["in_game_text"])}</td>'
        f'<td>{esc(a["tactical_use"])}</td></tr>'
        for idx, a in enumerate(data["verified_abilities"])
    )

    preset_btns = "".join(
        f'<button type="button" class="preset-btn pity-preset-btn" data-preset="{esc(pr["id"])}" aria-pressed="false">{esc(pr["label"])}</button>'
        for pr in data.get("pity_presets", [])
    )

    next_bar = render_next_steps([
        ("Ability & Rarity Tier List", f"{BASE}tier-list/", True),
        ("Twin Mirage Build Guide", f"{BASE}abilities/twin-mirage/", False),
        ("Boomerang Build Guide", f"{BASE}abilities/boomerang/", False),
        ("Focus & Small Ball Guide", f"{BASE}abilities/focus-and-small-ball/", False),
        (f"Claim {m['active_codes_count']} Active Codes" if m["active_codes_count"] > 0 else "Check Active Codes", f"{BASE}codes/", False),
        ("Cases & Shop Budget Tool", f"{BASE}cases-and-shop/?bpreset=slot-2#budget-planner", False),
    ], aria_label="Next abilities and spins actions")

    faqs = [
        (
            "What are the exact rarity odds in Baseball Duels?",
            "In-game Basic Odds are 60% Common, 35.05% Rare, 4% Legendary, 0.94% Godly, and 0.01% for the time-limited DOOM tier.",
        ),
        (
            "How much Pity does 1 Lucky Spin give in Baseball Duels?",
            "Each Lucky Spin adds 5 Pity toward every pity bar, while each Basic Spin costs 250 Tickets and adds 1 Pity.",
        ),
        (
            "How do you activate abilities during a match?",
            "Abilities charge as you play rallies and trigger by pressing F once the bottom meter hits 100% READY (such as Twin Mirage, Focus, or Small Ball).",
        ),
        (
            "Is the 24-Gem second ability slot worth buying first?",
            "Yes. Unlocking the 2nd slot for 24 Gems lets you lock a reliable Rare pitching ability like Twin Mirage or Boomerang so you never downgrade your active kit while spinning for Legendary or Godly rolls.",
        ),
    ]

    leg_rem = max(0, 250 - m["code_pity_total"])
    god_rem = max(0, 500 - m["code_pity_total"])
    lim_rem = max(0, 1000 - m["code_pity_total"])
    leg_rem_txt = "Reached (0 Pity left)" if leg_rem == 0 else f"{leg_rem:,} Pity left"
    god_rem_txt = "Reached (0 Pity left)" if god_rem == 0 else f"{god_rem:,} Pity left"
    lim_rem_txt = "Reached 50% Limited Pity" if lim_rem == 0 else f"{lim_rem:,} Pity left"
    default_share = f"{SITE}{BASE}abilities-and-spins/?tickets={m['total_tickets']}&lucky={m['total_lucky']}&pity=0#pity-calculator"

    main_html = (
        '<div class="article-head">'
        "<h1>Baseball Duels Abilities, Spin Odds &amp; Pity Calculator</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])}</p>'
        '<p class="lead-answer">Baseball Duels abilities use five Basic Odds tiers from <strong>60% Common</strong> down to <strong>0.01% Limited DOOM</strong>, with guaranteed pity at <strong>250 (Legendary+)</strong> and <strong>500 (Godlike+)</strong> plus a <strong>50% Limited DOOM pity at 1,000</strong> (1 Basic Spin = 250 Tickets, 1 Lucky Spin = 5 Pity). Filter verified abilities below or share a custom pity plan.</p>'
        f"{next_bar}"
        "</div>"
        '<section id="abilities-database" class="bd-section">'
        "<h2>Verified In-Game Abilities Roster</h2>"
        '<div class="tool-panel">'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="ab-filter-q">Search ability or effect</label>'
        '<input id="ab-filter-q" type="search" placeholder="Twin Mirage, Boomerang, Focus..."></div>'
        '<div class="filter-field"><label for="ab-filter-role">Filter by role</label>'
        '<select id="ab-filter-role"><option value="all">All Roles</option><option value="pitching">Pitching</option><option value="batting">Batting</option></select></div>'
        '<div class="filter-field"><label for="ab-filter-sort">Sort by</label>'
        '<select id="ab-filter-sort"><option value="default">Recommended</option><option value="name-asc">Name (A-Z)</option><option value="name-desc">Name (Z-A)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button id="ab-filter-reset" type="button" class="btn-secondary">Reset Filter</button></div>'
        "</div>"
        f'<p id="ab-filter-count" class="filter-meta" aria-live="polite">Showing {m["abilities_count"]} of {m["abilities_count"]} verified abilities</p>'
        "</div>"
        '<div class="table-wrap"><table id="abilities-table" class="bd-table">'
        '<thead><tr><th>Ability</th><th>Rarity</th><th>Role</th><th>Trigger</th><th>In-Game Effect</th><th>Match Usage</th></tr></thead>'
        f'<tbody>{ab_rows}'
        '<tr id="ab-empty-row" hidden><td colspan="6">No verified abilities match that filter. Click Reset Filter to restore all rows.</td></tr>'
        "</tbody></table></div>"
        "<p>Click any ability name above to open its dedicated build guide. This table lists only abilities directly confirmed on-screen in the current December patch; additional Legendary, Godly, and Limited DOOM entries will be added as their exact in-game descriptions are verified.</p>"
        "</section>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#abilities-database">Verified Abilities</a>'
        '<a href="#pity-calculator">Pity Calculator</a>'
        '<a href="#basic-odds">5-Tier Basic Odds</a>'
        '<a href="#roll-strategy">2x Luck &amp; Slot Guide</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="pity-calculator" class="bd-section">'
        "<h2>Interactive Spin &amp; Pity Budget Calculator</h2>"
        "<p>Pick a quick preset or enter your current Tickets, Lucky Spins, and Pity counter from the bottom-right Abilities menu, then copy a shareable URL (zero cookies or browser storage):</p>"
        f'<div id="pity-calculator-app" class="tool-panel" data-code-tickets="{m["total_tickets"]}" data-code-lucky="{m["total_lucky"]}">'
        f'<div class="preset-bar" aria-label="Quick pity presets">{preset_btns}</div>'
        '<div class="calc-grid">'
        f'<div class="filter-field"><label for="calc-tickets">Tickets (250 = 1 Basic Spin)</label><input id="calc-tickets" type="number" min="0" step="50" value="{m["total_tickets"]}"></div>'
        f'<div class="filter-field"><label for="calc-lucky">Lucky Spins (1 = 5 Pity)</label><input id="calc-lucky" type="number" min="0" step="1" value="{m["total_lucky"]}"></div>'
        '<div class="filter-field"><label for="calc-pity">Current Pity Progress</label><input id="calc-pity" type="number" min="0" step="1" value="0"></div>'
        "</div>"
        '<label class="calc-check"><input id="calc-2x-luck" type="checkbox"> 2x Luck event is active on my server (scenario toggle)</label>'
        '<div class="calc-results">'
        f'<div class="calc-box"><h3>Total Spins Available</h3><p id="out-basic-spins" class="calc-num">{m["tickets_basic_spins"]:,} Basic + {m["total_lucky"]:,} Lucky</p><p id="out-total-pity">{m["code_pity_total"]:,} Pity (+{m["code_pity_total"]:,})</p></div>'
        f'<div class="calc-box"><h3>Remaining for Legendary+ (250)</h3><p id="out-leg-rem" class="calc-num">{leg_rem_txt}</p><p>Guaranteed Legendary or higher at 250 Pity</p></div>'
        f'<div class="calc-box"><h3>Godlike+ (500) &amp; 50% Limited (1,000)</h3><p id="out-god-rem">{god_rem_txt}</p><p id="out-lim-rem">{lim_rem_txt}</p></div>'
        "</div>"
        '<p id="out-pity-advice" class="filter-meta" aria-live="polite"></p>'
        '<div class="share-bar">'
        f'<input id="pity-share-url" type="text" readonly value="{esc(default_share)}" aria-label="Shareable pity calculator URL">'
        '<button id="pity-copy-link" type="button" class="copy-btn">Copy Share Link</button>'
        "</div>"
        "</div>"
        "</section>"
        '<section id="basic-odds" class="bd-section">'
        "<h2>Exact Basic Odds &amp; Pity Checkpoints</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Rarity Tier</th><th>Basic Odds</th><th>Pity Checkpoint</th><th>Roll Advice</th></tr></thead>'
        f'<tbody>{odds_rows}</tbody></table></div>'
        "<h3>Full Pity Cost Table (From 0 Pity)</h3>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Pity Bar</th><th>Pity Needed</th><th>Lucky Spins Only</th><th>Basic Spins Ticket Cost</th><th>Guarantee</th></tr></thead>'
        f'<tbody>{pity_rows}</tbody></table></div>'
        + img_figure(
            f"/assets/{GAME}/frames/abilities-odds-boomerang.webp",
            "Baseball Duels Abilities menu showing Boomerang equipped, 5 Basic Odds tiers from 60% Common to 0.01% Limited DOOM, 2x Luck, and 250/500/1000 pity bars",
        )
        + "</section>"
        '<section id="roll-strategy" class="bd-section">'
        "<h2>Rolling Priority: 2x Luck, Twin Mirage &amp; 2nd Slot</h2>"
        "<ol>"
        + (
            f'<li><strong>Redeem all codes first:</strong> Claim <a href="{BASE}codes/">all {m["active_codes_count"]} active codes</a> for {m["total_lucky"]} Lucky Spins and {m["total_tickets"]:,} Tickets before spending Robux or Gems.</li>'
            if m["active_codes_count"] > 0
            else f'<li><strong>Check active codes first:</strong> Visit the <a href="{BASE}codes/">Codes tracker</a> and claim Daily/Level Rewards before spending Gems.</li>'
        )
        + f'<li><strong>Unlock the 2nd Ability Slot ({m["slot_gems"]} Gems):</strong> Keep <a href="{BASE}abilities/twin-mirage/">Twin Mirage</a> or <a href="{BASE}abilities/boomerang/">Boomerang</a> safe in Slot 1 while using Slot 2 to chase Legendary, Godly, or Limited DOOM rolls.</li>'
        "<li><strong>Bank Lucky Spins for 2x Luck windows:</strong> Basic Spins from Tickets (250 Tickets, +1 Pity) are ideal for landing your starter Rare ability. Each Lucky Spin always grants a fixed +5 Pity regardless of events, and saving Lucky Spins for an active 2x Luck banner avoids missing event rate bonuses (exact Lucky Odds multipliers are not published in-game).</li>"
        f'<li><strong>Charge and press F in-match:</strong> Both pitching abilities (Twin Mirage, Small Ball) and batting abilities (Focus) fill a bottom gauge during duels and activate on <strong>F</strong> at 100% READY. See our <a href="{BASE}abilities/focus-and-small-ball/">Focus &amp; Small Ball Guide</a>.</li>'
        "</ol>"
        + img_figure(
            f"/assets/{GAME}/frames/abilities-twin-mirage.webp",
            "Baseball Duels Abilities screen displaying Rare Twin Mirage roll description and updated 1/250 Legendary pity counter",
        )
        + img_figure(
            f"/assets/{GAME}/frames/pitch-gold-meter.webp",
            "In-match pitching HUD showing the gold release power bar on the left and F SMALL BALL READY active ability gauge at the bottom",
        )
        + f'<p>Compare every tier in our <a href="{BASE}tier-list/">Ability Tier List</a>, check currency packs in the <a href="{BASE}cases-and-shop/">Cases &amp; Shop Value Guide</a>, or drill pitch lines in the <a href="{BASE}pitching-and-batting/">Pitching &amp; Batting Guide</a>.</p>'
        "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title="Baseball Duels Abilities, Spin Odds & Pity Calculator",
        desc="Baseball Duels Basic Odds (60% Common to 0.01% Limited DOOM), 250/500/1,000 pity checkpoints, verified abilities, and Spin & Pity calculator.",
        canonical=f"{SITE}{BASE}abilities-and-spins/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/abilities-odds-boomerang.webp",
        include_hub_css=False,
        include_ads=True,
        include_tools=True,
    )
    return html_s, faqs


def render_beginner(data: dict, m: dict) -> tuple:
    modes_rows = "".join(
        f'<tr><td><strong>{esc(gm["name"])}</strong></td>'
        f'<td><span class="tag {"tag-ok" if "Live" in gm["status"] else "tag-gold"}">{esc(gm["status"])}</span></td>'
        f'<td>{esc(gm["format"])}</td>'
        f'<td>{esc(gm["best_for"])}</td></tr>'
        for gm in data["game_modes"]
    )
    plat_rows = "".join(
        f'<tr><td><strong>{esc(pl["platform"])}</strong></td>'
        f'<td><span class="tag tag-ok">{esc(pl["supported"])}</span></td>'
        f'<td>{esc(pl["controls"])}</td>'
        f'<td>{esc(pl["private_server_note"])}</td></tr>'
        for pl in data["platforms"]
    )

    next_bar = render_next_steps([
        (f"Claim {m['active_codes_count']} Active Codes" if m["active_codes_count"] > 0 else "Check Active Codes", f"{BASE}codes/", True),
        ("108 MPH Pitching Mastery", f"{BASE}pitching-and-batting/", False),
        ("Ability & Rarity Tier List", f"{BASE}tier-list/", False),
        ("Twin Mirage Build Guide", f"{BASE}abilities/twin-mirage/", False),
        ("Boomerang Build Guide", f"{BASE}abilities/boomerang/", False),
        ("Shop & Cases Value Tool", f"{BASE}cases-and-shop/?bpreset=code-loot#budget-planner", False),
    ], aria_label="Next beginner guide actions")

    faqs = [
        (
            "How do you throw faster pitches in Baseball Duels?",
            "Draw a shorter pitch line to the strike zone. The in-game speed gauge explicitly warns 'Shorter is faster!'—a compact line reaches up to the observed 108 MPH gauge cap when paired with a gold-zone release on the left power bar.",
        ),
        (
            "What does Release on gold mean when pitching?",
            "After drawing your pitch line, hold to charge the vertical meter on the left and let go right as the indicator hits the top gold cap for maximum velocity and accuracy; hitting the green band below it registers Great.",
        ),
        (
            "What game modes are currently playable in Baseball Duels?",
            "1v1, 2v2 (marked NEW), and Rapid queues are live alongside the lobby Play Area and Practice Area. 3v3 and 4v4 appear in the Game Modes menu as Coming Soon.",
        ),
        (
            "Does Baseball Duels have private servers for PC, mobile, or console?",
            f"No—as of {m['updated_en']}, the official Roblox experience API reports createVipServersAllowed = false, meaning private/VIP servers are currently disabled. To play with friends on PC, mobile, or console, join the same 20-player public lobby through your Roblox Friends list and queue 1v1 or 2v2 together.",
        ),
    ]

    step3_codes = (
        f'<li>Open <strong>Shop &rarr; Offers</strong> and redeem <a href="{BASE}codes/">all {m["active_codes_count"]} active codes</a> for {m["total_lucky"]} Lucky Spins, {m["total_tickets"]:,} Tickets, and {m["total_free_cases"]} free cases.</li>'
        if m["active_codes_count"] > 0
        else f'<li>Open <strong>Shop &rarr; Offers</strong> and check our <a href="{BASE}codes/">Codes page</a> for any newly released spin or Ticket codes.</li>'
    )

    main_html = (
        '<div class="article-head">'
        "<h1>Baseball Duels Beginner's Guide: Pitching, Batting &amp; Modes</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])}</p>'
        '<div class="answer-box">'
        "<p><strong>First 30 Minutes Checklist (Do These 6 Steps First):</strong></p>"
        "<ol>"
        "<li>Finish the short intro tutorial to unlock the main lobby and bottom menu bar.</li>"
        "<li>Claim all freebies in <strong>Daily Rewards</strong> and <strong>Level Rewards</strong> for immediate Tickets and Basic Spins.</li>"
        f'{step3_codes}'
        f'<li>Roll in <strong>Abilities</strong> until you equip <a href="{BASE}abilities/twin-mirage/">Twin Mirage</a> or <a href="{BASE}abilities/boomerang/">Boomerang</a> (save your first {m["slot_gems"]} Gems for the 2nd slot).</li>'
        "<li>Spend 3 minutes in the <strong>Practice Area</strong> testing short-line fastballs vs. curved S-lines and hitting the top gold release bar.</li>"
        "<li>Queue <strong>1v1</strong> or <strong>Rapid</strong> to farm Tickets and match experience before jumping into 2v2 team duels.</li>"
        "</ol>"
        "</div>"
        f"{next_bar}"
        "</div>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#pitching-guide">Pitching Mechanics</a>'
        '<a href="#batting-guide">Batting &amp; F-Abilities</a>'
        '<a href="#game-modes">All Game Modes</a>'
        '<a href="#platforms-and-private-servers">Platforms &amp; Private Servers</a>'
        '<a href="#beginner-mistakes">Common Mistakes</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="pitching-guide" class="bd-section">'
        "<h2>Pitching Controls: Line Length, 108 MPH Cap &amp; Gold Release</h2>"
        "<p>Pitching happens in two quick phases inside a countdown timer (11 seconds visible above the pitcher):</p>"
        "<ol>"
        "<li><strong>Draw Your Pitch:</strong> Click and drag a cyan trajectory path ending where you want the ball to cross the strike zone, then release to lock your aim.</li>"
        "<li><strong>Speed vs. Break Trade-Off:</strong> The left gauge shows your live max velocity (up to <strong>108 MPH</strong> on short paths) with the prompt <strong>Shorter is faster!</strong> Longer S-curves drop peak velocity in exchange for lateral deception.</li>"
        "<li><strong>Charge &amp; Release on Gold:</strong> Hold to charge the vertical bar on the left and release inside the <strong>gold zone</strong> at the top for maximum speed and sharp break; releasing slightly early lands in the green <strong>GREAT</strong> band.</li>"
        "</ol>"
        + img_figure(
            f"/assets/{GAME}/frames/pitch-draw-line.webp",
            "Baseball Duels pitching screen showing Draw Your Pitch cyan S-curve into the strike box, Max Speed 108 MPH with Shorter is faster prompt, and F Twin Mirage charge",
        )
        + img_figure(
            f"/assets/{GAME}/frames/pitch-gold-meter.webp",
            "Vertical pitching charge meter showing green Great band and top gold Release on gold cap during a live duel",
        )
        + '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Pitch Style</th><th>Drawn Line Shape</th><th>Speed vs. Movement</th><th>Best Count to Throw</th></tr></thead>'
        "<tbody>"
        "<tr><td><strong>High-Heat Fastball</strong></td><td>Short straight line to top/outside corner</td><td>Max velocity (near 108 MPH), minimal bend</td><td>0-0 or 0-2 strikeout blow-by</td></tr>"
        "<tr><td><strong>Late-Break S-Curve</strong></td><td>Medium curved line starting wide and finishing inside box</td><td>Moderate speed, strong visual shift</td><td>1-1 or 2-1 to disrupt timing</td></tr>"
        "<tr><td><strong>Mirage / Ability Pitch</strong></td><td>Press <strong>F</strong> at 100% READY, then short line</td><td>Fast release plus decoy shadow (Twin Mirage)</td><td>2-strike putaway or full count</td></tr>"
        "</tbody></table></div>"
        f'<p>For full count-by-count pitch tunneling and batting drills, read our dedicated <a href="{BASE}pitching-and-batting/">Pitching &amp; Batting Mastery Guide</a>.</p>'
        "</section>"
        '<section id="batting-guide" class="bd-section">'
        "<h2>Batting Controls, Scoreboard HUD &amp; Active Abilities</h2>"
        "<p>When batting, your goal is to align the white circular reticle inside the strike box and time your click as the pitch arrives:</p>"
        "<ul>"
        "<li><strong>Aim &amp; Swing (PC):</strong> Move your mouse to track the incoming ball inside the transparent strike zone and press <strong>Left Click</strong> to swing for <strong>Perfect Timing</strong> home runs.</li>"
        "<li><strong>Read the Scoreboard HUD:</strong> The top-right diamond tracks active baserunners alongside <strong>Balls</strong> (4 blue dots), <strong>Strikes</strong> (3 red dots), and <strong>Outs</strong> (3 yellow dots), plus the match progress bar.</li>"
        f'<li><strong>Trigger Abilities on F:</strong> Both batters (<strong>Focus</strong>) and pitchers (<strong>Twin Mirage</strong>, <strong>Small Ball</strong>) build meter over rallies. Press <strong>F</strong> as soon as the bottom bar flashes <strong>READY</strong> in a high-leverage count. See the <a href="{BASE}abilities/focus-and-small-ball/">Focus &amp; Small Ball Guide</a>.</li>'
        "</ul>"
        + img_figure(
            f"/assets/{GAME}/frames/batting-focus-hud.webp",
            "Baseball Duels batting view showing transparent strike zone, circular aim reticle, Mouse Aim and Left Click Swing hints, and F FOCUS READY bar",
        )
        + "</section>"
        '<section id="game-modes" class="bd-section">'
        "<h2>All Game Modes &amp; Lobby Areas</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Mode / Area</th><th>Status</th><th>Format</th><th>Best For</th></tr></thead>'
        f'<tbody>{modes_rows}</tbody></table></div>'
        + img_figure(
            f"/assets/{GAME}/frames/game-modes-menu.webp",
            "Baseball Duels Game Modes menu showing 1v1, NEW 2v2, RAPID, locked 3v3 and 4v4 Coming Soon, plus Play Area and Practice Area",
        )
        + "</section>"
        '<section id="platforms-and-private-servers" class="bd-section">'
        "<h2>Platform Support, Controls &amp; Private Servers</h2>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Platform</th><th>Support</th><th>Controls Summary</th><th>Private Server Note</th></tr></thead>'
        f'<tbody>{plat_rows}</tbody></table></div>'
        f'<p>Launch directly from the official <a href="{esc(m["official_url"])}" target="_blank" rel="noopener noreferrer">Baseball Duels Roblox page</a> (servers support up to 20 players in the lobby; PC and Mobile cross-play is live in public lobbies).</p>'
        "</section>"
        '<section id="beginner-mistakes" class="bd-section">'
        "<h2>4 Common Beginner Mistakes to Avoid</h2>"
        "<ul>"
        "<li><strong>Drawing massive scribbles every pitch:</strong> Long looping lines tank pitch velocity and give experienced batters plenty of time to track your reticle. Mix short high-velocity lines with selective curves.</li>"
        "<li><strong>Spending early Tickets on Release Cases:</strong> Cosmetic bat skins do not increase pitch speed or timing windows. Spend early Tickets on 250-Ticket Basic Spins until you secure a reliable Rare+ ability.</li>"
        "<li><strong>Overwriting a Rare ability without a 2nd slot:</strong> Rolling over Twin Mirage or Boomerang in Slot 1 risks dropping back to a 60% Common. Unlock Slot 2 for 24 Gems first.</li>"
        "<li><strong>Forgetting the Practice Area:</strong> Spend 2–3 minutes calibrating your gold release timing in the Practice Area whenever you change mouse sensitivity or switch devices.</li>"
        "</ul>"
        f'<p>Ready to optimize your rolls and spending? Continue to the <a href="{BASE}tier-list/">Ability Tier List</a>, <a href="{BASE}cases-and-shop/">Cases &amp; Shop Value Guide</a>, or <a href="{BASE}abilities-and-spins/">Abilities &amp; Pity Calculator</a>.</p>'
        "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title="Baseball Duels Beginner's Guide: Pitching, Batting & Modes",
        desc="Master Baseball Duels on Roblox: first-30-minute checklist, 108 MPH short-line pitching, gold release bar, F-key abilities, 1v1/2v2/Rapid modes & console tips.",
        canonical=f"{SITE}{BASE}beginners-guide/",
        body_classes=f"{GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/pitch-draw-line.webp",
        include_hub_css=False,
        include_ads=True,
        include_tools=False,
    )
    return html_s, faqs


def render_shop(data: dict, m: dict) -> tuple:
    def cur_price_attrs(it: dict) -> str:
        cprices = it.get("currency_prices") or {it["currency"].lower(): int(it["price_num"])}
        parts = []
        for k, v in cprices.items():
            attr_key = "data-price-" + re.sub(r"\s+", "-", k.lower())
            parts.append(f'{attr_key}="{int(v)}"')
        return " ".join(parts)

    shop_rows = "".join(
        f'<tr id="shop-{esc(it["slug"])}" data-slug="{esc(it["slug"])}" data-cat="{esc(it["category"].lower())}" data-cur="{esc(",".join(it.get("currencies", [it["currency"].lower()])))}" data-name="{esc(it["name"].lower())}" data-price="{int(it["price_num"])}" {cur_price_attrs(it)} data-order="{idx}">'
        f'<td><span class="entity-cell">{icon_slot(it["icon"])}<span>{esc(it["name"])}</span></span></td>'
        f'<td>{esc(it["category"])}</td>'
        f'<td><strong>{esc(it["price_display"])}</strong></td>'
        f'<td>{esc(it["alt_price"])}</td>'
        f'<td><span class="tag {"tag-ok" if "S-" in it["priority"] or "A-" in it["priority"] else "tag-gold"}">{esc(it["priority"])}</span></td>'
        f'<td>{esc(it["contents"])}</td></tr>'
        for idx, it in enumerate(data["shop_items"])
    )

    inv_rows = "".join(
        f'<tr><td><strong>{esc(iv["tab"])}</strong></td><td>{esc(iv["examples"])}</td><td>{esc(iv["gameplay_impact"])}</td></tr>'
        for iv in data["inventory_categories"]
    )

    shop_preset_btns = "".join(
        f'<button type="button" class="preset-btn shop-preset-btn" data-bpreset="{esc(pr["id"])}" aria-pressed="false">{esc(pr["label"])}</button>'
        for pr in data.get("shop_presets", [])
    )

    next_bar = render_next_steps([
        ("Open Shareable Pity Calculator", f"{BASE}abilities-and-spins/?preset=all-codes#pity-calculator", True),
        (f"Claim {m['active_codes_count']} Active Codes" if m["active_codes_count"] > 0 else "Check Active Codes", f"{BASE}codes/", False),
        ("Ability & Rarity Tier List", f"{BASE}tier-list/", False),
        ("Twin Mirage Build Guide", f"{BASE}abilities/twin-mirage/", False),
        ("Boomerang Build Guide", f"{BASE}abilities/boomerang/", False),
        ("108 MPH Pitching Guide", f"{BASE}pitching-and-batting/", False),
    ], aria_label="Next shop and currency actions")

    faqs = [
        (
            "What is the best thing to buy first in the Baseball Duels Shop?",
            "For gameplay progression, unlock the 2nd Ability Slot for 24 Gems first and convert early Tickets into 250-Ticket Basic Spins instead of 500-Ticket Release Cases.",
        ),
        (
            "How much do Release Cases and Christmas Cases cost?",
            "A single Release Case costs 500 Tickets or 40 Gems (5x pack for 2,500 Tickets or 200 Gems). A Christmas Case costs 100 Candy Canes or 40 Gems.",
        ),
        (
            "What is inside the Beginner Starter Pack and Requiem Bundle?",
            "The one-time Beginner Starter Pack costs 500 Gems and includes 1 Legendary Case, 2,500 Tickets, 5 Basic Spins, and 5 Lucky Spins. The limited Requiem Bundle costs 1,199 Robux and contains 3 cosmetic Bat Skins (Serpent of Spite, Splitfang, Last Rites) plus the Devour Finisher.",
        ),
        (
            "Do Bat Skins or Finishers give extra power in Baseball Duels?",
            "No. Bat Skins (such as Classic or Lollipop), Finishers, and Animations in Inventory are cosmetic customizations; match advantages come from Abilities and manual pitch/swing execution.",
        ),
    ]

    default_shop_share = f"{SITE}{BASE}cases-and-shop/?tickets={m['total_tickets']}&gems=0&canes=0#budget-planner"

    main_html = (
        '<div class="article-head">'
        "<h1>Baseball Duels Cases, Bat Skins &amp; Shop Value Guide</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])}</p>'
        '<p class="lead-answer">Every cosmetic <strong>Release Case</strong> costs <strong>500 Tickets</strong> (2 Basic Spins), while gameplay progression comes from <strong>250-Ticket Basic Spins</strong> and the <strong>24-Gem 2nd Ability Slot</strong>. Filter 10 tracked shop items (9 captured in-game + 1 catalog-reported gamepass) below or share your currency budget plan.</p>'
        f"{next_bar}"
        "</div>"
        '<section id="shop-database" class="bd-section">'
        "<h2>Complete Shop Prices &amp; Value Priority Table</h2>"
        '<div class="tool-panel">'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="shop-filter-q">Search item or skin</label>'
        '<input id="shop-filter-q" type="search" placeholder="Release Case, Requiem, Pass..."></div>'
        '<div class="filter-field"><label for="shop-filter-cat">Category</label>'
        '<select id="shop-filter-cat"><option value="all">All Categories</option><option value="progression">Progression</option><option value="cases">Cases</option><option value="bundles">Bundles</option><option value="passes">Passes</option></select></div>'
        '<div class="filter-field"><label for="shop-filter-cur">Accepted Currency</label>'
        '<select id="shop-filter-cur"><option value="all">All Currencies</option><option value="tickets">Tickets</option><option value="gems">Gems (incl. alt price)</option><option value="candy canes">Candy Canes</option><option value="robux">Robux</option></select></div>'
        '<div class="filter-field"><label for="shop-filter-sort">Sort by</label>'
        '<select id="shop-filter-sort"><option value="default">Recommended</option><option value="price-asc">Price (Low-High)</option><option value="price-desc">Price (High-Low)</option><option value="name-asc">Name (A-Z)</option></select></div>'
        '<div class="filter-field"><label>&nbsp;</label><button id="shop-filter-reset" type="button" class="btn-secondary">Reset</button></div>'
        "</div>"
        f'<p id="shop-filter-count" class="filter-meta" aria-live="polite">Showing {m["shop_items_count"]} of {m["shop_items_count"]} shop items</p>'
        '<p class="filter-meta">Note: Selecting a single currency (such as Gems) automatically sorts by that currency\'s exact price (e.g., 24 / 40 / 40 / 200 / 500 Gems). When viewing All Currencies, price sorting orders by primary numeric value.</p>'
        "</div>"
        '<div class="table-wrap"><table id="shop-items-table" class="bd-table">'
        '<thead><tr><th>Shop Item</th><th>Category</th><th>Primary Price</th><th>Alt / Limit</th><th>Priority</th><th>Contents &amp; Value Note</th></tr></thead>'
        f'<tbody>{shop_rows}'
        '<tr id="shop-empty-row" hidden><td colspan="6">No shop items match that filter. Click Reset to show all 10 items.</td></tr>'
        "</tbody></table></div>"
        "</section>"
        '<nav class="quick-jump" aria-label="On this page">'
        '<a href="#shop-database">Shop Price Table</a>'
        '<a href="#budget-planner">Currency Planner</a>'
        '<a href="#inventory-guide">Inventory &amp; Bat Skins</a>'
        '<a href="#passes-bundles">Passes &amp; Bundles</a>'
        '<a href="#faq">FAQ</a>'
        "</nav>"
        '<section id="budget-planner" class="bd-section">'
        "<h2>Tickets vs. Release Cases &amp; Gems Budget Planner</h2>"
        "<p>Pick a preset or enter your current currencies to compare gameplay spins versus cosmetic crates, then copy a zero-storage share link (note: active codes grant Tickets plus ready-made Release/Christmas Cases directly—0 Gems and 0 Candy Canes—while Demo presets illustrate common upgrade milestones):</p>"
        f'<div id="shop-budget-app" class="tool-panel" data-code-tickets="{m["total_tickets"]}">'
        f'<div class="preset-bar" aria-label="Quick shop budget presets">{shop_preset_btns}</div>'
        '<div class="calc-grid">'
        f'<div class="filter-field"><label for="shop-tickets">Tickets</label><input id="shop-tickets" type="number" min="0" step="100" value="{m["total_tickets"]}"></div>'
        '<div class="filter-field"><label for="shop-gems">Gems</label><input id="shop-gems" type="number" min="0" step="10" value="0"></div>'
        '<div class="filter-field"><label for="shop-canes">Candy Canes</label><input id="shop-canes" type="number" min="0" step="50" value="0"></div>'
        "</div>"
        '<div class="calc-results">'
        f'<div class="calc-box"><h3>Tickets as Ability Spins</h3><p id="shop-out-spins" class="calc-num">{m["tickets_basic_spins"]:,} Basic Spins (+{m["tickets_basic_spins"]:,} Pity)</p><p>Recommended until Rare+ ability equipped</p></div>'
        f'<div class="calc-box"><h3>Tickets as Release Cases</h3><p id="shop-out-cases" class="calc-num">{m["total_tickets"] // 500:,} Release Cases</p><p>500 Tickets each (cosmetic bat skins)</p></div>'
        '<div class="calc-box"><h3>Gems &amp; Candy Canes Plan</h3><p id="shop-out-gems">Need 24 more Gems to unlock the 2nd Ability Slot (24 Gems).</p><p id="shop-out-canes">Need 100 more Candy Canes for 1 Christmas Case.</p></div>'
        "</div>"
        '<div class="share-bar">'
        f'<input id="shop-share-url" type="text" readonly value="{esc(default_shop_share)}" aria-label="Shareable shop budget URL">'
        '<button id="shop-copy-link" type="button" class="copy-btn">Copy Share Link</button>'
        "</div>"
        "</div>"
        + img_figure(
            f"/assets/{GAME}/frames/shop-cases-bundles.webp",
            "Baseball Duels Shop Home showing Requiem Bundle (1,199 Robux), Beginner Starter Pack (500 Gems), Release Case (500 Tickets / 40 Gems), and Christmas Case (100 Candy Canes / 40 Gems)",
        )
        + "</section>"
        '<section id="inventory-guide" class="bd-section">'
        "<h2>Inventory Tabs: Bats, Finishers, Animations &amp; Cases</h2>"
        "<p>Your Inventory organizes all unlocked cosmetics and unopened crates across four functional tabs plus an ALL view:</p>"
        '<div class="table-wrap"><table class="bd-table">'
        '<thead><tr><th>Inventory Tab</th><th>Observed Items</th><th>Gameplay Impact</th></tr></thead>'
        f'<tbody>{inv_rows}</tbody></table></div>'
        + img_figure(
            f"/assets/{GAME}/frames/inventory-tabs.webp",
            "Baseball Duels Inventory screen showing ALL, BATS, FINISHERS, ANIMATIONS, and CASES tabs with Classic bat, Lollipop bat, Default hitting, Overhand pitching, Christmas Case, and Release Case",
        )
        + "</section>"
        '<section id="passes-bundles" class="bd-section">'
        "<h2>Passes, Starter Pack &amp; F2P vs. Spender Priorities</h2>"
        "<ul>"
        f'<li><strong>Zero-Robux (F2P) Path:</strong> '
        + (
            f'Redeem <a href="/baseball-duels/codes/">all {m["active_codes_count"]} active codes</a> for {m["total_release_cases"]} free Release Cases, {m["total_xmas_cases"]} Christmas Cases, {m["total_tickets"]:,} Tickets, and {m["total_lucky"]} Lucky Spins. '
            if m["active_codes_count"] > 0
            else 'Check our <a href="/baseball-duels/codes/">Codes tracker</a> whenever new drops go live. '
        )
        + "Spend Tickets on 250-Ticket Basic Spins and spend event Candy Canes exclusively on 100-Cane Christmas Cases.</li>"
        "<li><strong>Low-Spend Priority:</strong> Unlock the <strong>2nd Ability Slot (24 Gems)</strong> first, followed by the one-time <strong>Beginner Starter Pack (500 Gems)</strong> if you want a Legendary Case plus 10 spins (including 5 Lucky Spins = 25 Pity; 524 Gems total for both). If <strong>Skip Roll (49 Robux, catalog-reported)</strong> is live in your store menu, it is a pure animation-skip QoL option.</li>"
        "<li><strong>Seasonal Passes &amp; Cosmetics:</strong> <strong>Premium Pass (279 Robux; regional pricing may vary)</strong>, <strong>Deluxe Pass (499 Robux)</strong>, and the timed <strong>Requiem Bundle (1,199 Robux)</strong> are strictly optional cosmetic/reward accelerators—skip them until you know you enjoy 1v1 and 2v2 queues.</li>"
        "</ul>"
        + img_figure(
            f"/assets/{GAME}/frames/redeem-codes-shop.webp",
            "Baseball Duels Shop Offers screen showing Premium Pass (279 Robux) and Deluxe Pass (499 Robux) above the code claim bar",
        )
        + f'<p>Check how your spins translate to pity guarantees in the <a href="{BASE}abilities-and-spins/?preset=all-codes#pity-calculator">Abilities &amp; Pity Calculator</a> or review the <a href="{BASE}tier-list/">Ability Tier List</a>.</p>'
        "</section>"
        f"{render_faq_section(faqs)}"
        '<p class="back-top"><a href="#main-content">Back to top &uarr;</a></p>'
    )

    html_s = page_shell(
        title="Baseball Duels Cases, Bat Skins & Shop Value Guide",
        desc="Baseball Duels Shop price guide: Release Cases (500 Tickets), Christmas Cases (100 Candy Canes), Beginner Starter Pack, Skip Roll, Requiem Bundle & budget tool.",
        canonical=f"{SITE}{BASE}cases-and-shop/",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        og_image=f"/assets/{GAME}/frames/shop-cases-bundles.webp",
        include_hub_css=False,
        include_ads=True,
        include_tools=True,
    )
    return html_s, faqs


def render_about(data: dict, m: dict, email: str) -> str:
    main_html = (
        '<div class="article-head">'
        "<h1>About This Baseball Duels Guide</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])} · {esc(m["update_label"])}</p>'
        "<p class=\"lead-answer\">This section on Megabonk.org is an independent, unofficial fan guide for <strong>Baseball Duels</strong> on Roblox (Place ID 114183113258713), created by DUDEAC Games.</p>"
        "</div>"
        '<section class="bd-section">'
        "<h2>Publisher Independence &amp; Trademarks</h2>"
        "<p>Megabonk.org is not affiliated with, endorsed by, or sponsored by DUDEAC Games or Roblox Corporation. "
        "All game titles, in-game UI artwork, and screenshots belong to their respective owners and are used for informational reference.</p>"
        "</section>"
        '<section class="bd-section">'
        "<h2>How We Maintain Data &amp; Verification Tiers</h2>"
        "<p>Facts in this Baseball Duels section follow three explicit verification tiers as of "
        f"<strong>{esc(m['updated_en'])}</strong>: (1) <strong>Official Roblox metadata</strong> (Place ID 114183113258713, DUDEAC Games group, PC controls, and createVipServersAllowed status); "
        "(2) <strong>In-game captured UI and gameplay frames</strong> (5-tier Basic Odds, 250/500/1,000 pity checkpoints, 9 shop prices, lobby modes, Twin Mirage/Boomerang/Focus/Small Ball, PC/Mobile cross-play, and 7 launch codes redeemed in-game); and "
        "(3) <strong>Community-listed / catalog-reported entries</strong> clearly labeled in tables (3 Dec 29 milestone codes, 3 unconfirmed seasonal codes, and the catalog-reported 49-Robux Skip Roll gamepass). "
        "This guide covers the Roblox experience by DUDEAC Games rather than the Steam/PC indie title <em>2D Baseball Duel</em> or the mobile titles <em>Baseball Duel</em> and <em>Baseball Duel 2</em>.</p>"
        "<ul>"
        f'<li><a href="{BASE}codes/">Codes Tracker</a> — active codes, Ticket/Pity totals, and Shop redeem path.</li>'
        f'<li><a href="{BASE}tier-list/">Ability &amp; Rarity Tier List</a> — S-to-C rankings and role picks.</li>'
        f'<li><a href="{BASE}abilities-and-spins/">Abilities &amp; Spins</a> — verified ability kits, Basic Odds, and shareable Pity Calculator.</li>'
        f'<li><a href="{BASE}pitching-and-batting/">Pitching &amp; Batting Mastery</a> — 108 MPH short-line patterns, gold release bar, and mode tactics.</li>'
        f'<li><a href="{BASE}beginners-guide/">Beginner\'s Guide</a> — first-30-minute checklist and platform/private server status.</li>'
        f'<li><a href="{BASE}cases-and-shop/">Cases &amp; Shop</a> — Inventory tabs, crate prices, passes, and shareable budget planner.</li>'
        "</ul>"
        "</section>"
        '<section class="bd-section">'
        "<h2>Corrections &amp; Updates</h2>"
        f'<p>Spotted an expired code, a new ability tier, or a changed bundle price? Reach us via our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{esc(email)}">{esc(email)}</a>.</p>'
        "</section>"
    )
    return page_shell(
        title="About This Baseball Duels Guide",
        desc="About Megabonk.org's unofficial Baseball Duels Roblox guide: data verification scope, patch coverage, independence notice, and correction channel.",
        canonical=f"{SITE}{BASE}about/",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-pitch-768.webp",
        include_hub_css=False,
        include_ads=False,
        include_tools=False,
    )


def render_contact(data: dict, m: dict, email: str) -> str:
    main_html = (
        '<div class="article-head">'
        "<h1>Contact &amp; Corrections — Baseball Duels Guides</h1>"
        f'<p class="meta-line">Megabonk.org · Updated {esc(m["updated_en"])}</p>'
        f'<p class="lead-answer">Send Baseball Duels code updates, newly observed ability descriptions, or shop price changes to <a href="mailto:{esc(email)}">{esc(email)}</a>.</p>'
        "</div>"
        '<section class="bd-section">'
        "<h2>What You Can Report</h2>"
        "<ul>"
        "<li><strong>Expired or new redeem codes:</strong> Include the exact code text, reward granted, and approximate patch date.</li>"
        "<li><strong>New abilities &amp; Lucky Odds:</strong> Share screenshots of new Legendary, Godly, or Limited DOOM ability tooltips or pity changes.</li>"
        "<li><strong>Shop &amp; mode updates:</strong> Report when 3v3/4v4 unlock, new event currencies launch, or bundles rotate out.</li>"
        "<li><strong>Rights &amp; attribution requests:</strong> Rights holders may email the same address for immediate review or asset removal.</li>"
        "</ul>"
        "</section>"
        '<section class="bd-section">'
        "<h2>Response Scope</h2>"
        "<p>This inbox handles editorial corrections for Megabonk.org only. For Roblox account issues, Robux billing, or in-game bans, contact Roblox Support or the developer via the official DUDEAC Games community page.</p>"
        f'<p>Return to the <a href="{BASE}">Baseball Duels Guide overview</a> or review our <a href="/privacy-policy#{GAME}">Privacy Policy</a>.</p>'
        "</section>"
    )
    return page_shell(
        title="Contact & Corrections — Baseball Duels Guides",
        desc="Report expired Baseball Duels codes, new ability stats, shop updates, or corrections to the Megabonk.org editorial team.",
        canonical=f"{SITE}{BASE}contact/",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-pitch-768.webp",
        include_hub_css=False,
        include_ads=False,
        include_tools=False,
    )


def render_404(m: dict) -> str:
    main_html = (
        '<div class="article-head">'
        "<h1>Page Not Found — Baseball Duels Guide</h1>"
        "<p class=\"lead-answer\">That Baseball Duels URL does not exist or has moved. Jump straight to one of the active guides below:</p>"
        "</div>"
        '<section class="bd-section">'
        "<h2>Active Baseball Duels Pages</h2>"
        + render_next_steps([
            ("Baseball Duels Home", BASE, True),
            (f"Active Codes ({m['active_codes_count']})" if m["active_codes_count"] > 0 else "Codes & Redeem Path", f"{BASE}codes/", False),
            ("Ability Tier List", f"{BASE}tier-list/", False),
            ("Abilities & Pity Calculator", f"{BASE}abilities-and-spins/", False),
            ("Pitching & Batting Mastery", f"{BASE}pitching-and-batting/", False),
            ("Cases & Shop Value", f"{BASE}cases-and-shop/", False),
        ], aria_label="Baseball Duels recovery links")
        + "</section>"
    )
    return page_shell(
        title="404 Not Found — Baseball Duels Guide",
        desc="The requested Baseball Duels guide page could not be found. Browse active codes, tier list, ability builds, pitching guides, and shop prices.",
        canonical=f"{SITE}{BASE}404",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        og_image=f"/assets/{GAME}/promo/hero-pitch-768.webp",
        include_hub_css=False,
        include_ads=False,
        include_tools=False,
        noindex=True,
    )


def render_all(data: dict, codes_data: dict, email: str, as_of: dt.date) -> tuple:
    m = compute_metrics(data, codes_data, as_of)
    outputs = {}
    faqs = {}

    hub_html, hub_faqs = render_hub(data, m)
    outputs[f"{GAME}/index.html"] = hub_html
    faqs[f"{GAME}/index.html"] = hub_faqs

    codes_html, codes_faqs = render_codes(data, codes_data, m)
    outputs[f"{GAME}/codes/index.html"] = codes_html
    faqs[f"{GAME}/codes/index.html"] = codes_faqs

    tier_html, tier_faqs = render_tier_list(data, m)
    outputs[f"{GAME}/tier-list/index.html"] = tier_html
    faqs[f"{GAME}/tier-list/index.html"] = tier_faqs

    ab_html, ab_faqs = render_abilities(data, m)
    outputs[f"{GAME}/abilities-and-spins/index.html"] = ab_html
    faqs[f"{GAME}/abilities-and-spins/index.html"] = ab_faqs

    for b in data.get("ability_builds", []):
        b_html, b_faqs = render_ability_build(b, data, m)
        rel = f"{GAME}/{b['url_slug']}/index.html"
        outputs[rel] = b_html
        faqs[rel] = b_faqs

    pb_html, pb_faqs = render_pitching_batting(data, m)
    outputs[f"{GAME}/pitching-and-batting/index.html"] = pb_html
    faqs[f"{GAME}/pitching-and-batting/index.html"] = pb_faqs

    beg_html, beg_faqs = render_beginner(data, m)
    outputs[f"{GAME}/beginners-guide/index.html"] = beg_html
    faqs[f"{GAME}/beginners-guide/index.html"] = beg_faqs

    shop_html, shop_faqs = render_shop(data, m)
    outputs[f"{GAME}/cases-and-shop/index.html"] = shop_html
    faqs[f"{GAME}/cases-and-shop/index.html"] = shop_faqs

    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(data, m, email)
    outputs[f"{GAME}/404.html"] = render_404(m)

    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    build_pages = []
    for b in data.get("ability_builds", []):
        other_slugs = [ob["url_slug"] for ob in data.get("ability_builds", []) if ob["slug"] != b["slug"]]
        build_pages.append({
            "slug": b["url_slug"],
            "title": b["title"],
            "short": b["short"],
            "section": "abilities",
            "footer": True,
            "updated": m["checked_date"],
            "related": other_slugs + ["tier-list", "abilities-and-spins", "pitching-and-batting"],
        })

    return {
        "_note": "Baseball Duels GAME_HUB page manifest (SOP v3.24-v3.142). Nav, breadcrumbs, related tasks, footer, and shared registries are synced by scripts/register_page.py.",
        "game": GAME,
        "name": "Baseball Duels",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "codes", "label": "Codes"},
            {"id": "tier-list", "label": "Tier List"},
            {"id": "abilities", "label": "Abilities & Spins"},
            {"id": "gameplay", "label": "Pitching & Batting"},
            {"id": "beginner", "label": "Beginner Guide"},
            {"id": "shop", "label": "Cases & Shop"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "codes",
            "tier-list",
            "abilities-and-spins",
            "pitching-and-batting",
            "beginners-guide",
            "cases-and-shop",
        ],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"],
        },
        "footer": {
            "tagline": f"Unofficial Baseball Duels Roblox guide: {m['active_codes_count']} active codes, ability tier list, single-entity builds, shareable pity calculator, and shop value.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with DUDEAC Games or Roblox Corporation; game icons and screenshots belong to their respective owners.",
            "version": f"Updated {m['updated_en']} · {m['update_label']}",
            "columns": [
                {
                    "label": "Core Guides & Tools",
                    "sections": [],
                    "links": [
                        {"label": "Active Baseball Duels Codes", "href": f"{BASE}codes/"},
                        {"label": "Ability & Rarity Tier List", "href": f"{BASE}tier-list/"},
                        {"label": "Abilities, Odds & Pity Calculator", "href": f"{BASE}abilities-and-spins/"},
                        {"label": "Pitching & Batting Mastery", "href": f"{BASE}pitching-and-batting/"},
                        {"label": "Beginner's Guide & Platforms", "href": f"{BASE}beginners-guide/"},
                    ],
                },
                {
                    "label": "Ability Builds & Shop",
                    "sections": [],
                    "links": [
                        {"label": "Twin Mirage Build Guide", "href": f"{BASE}abilities/twin-mirage/"},
                        {"label": "Boomerang Build Guide", "href": f"{BASE}abilities/boomerang/"},
                        {"label": "Focus & Small Ball Guide", "href": f"{BASE}abilities/focus-and-small-ball/"},
                        {"label": "Cases, Bat Skins & Shop Value", "href": f"{BASE}cases-and-shop/"},
                    ],
                },
            ],
            "official": [
                {"label": "Play Baseball Duels on Roblox", "href": m["official_url"]},
                {"label": "DUDEAC Games Roblox Group", "href": m["group_url"]},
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
                "title": "Baseball Duels Guide & Wiki: Codes, Abilities & Controls",
                "short": "Overview",
                "section": "home",
                "updated": m["checked_date"],
            },
            {
                "slug": "codes",
                "title": "Baseball Duels Codes (Dec 2026): Working Spins & Tickets",
                "short": "Codes",
                "section": "codes",
                "footer": True,
                "updated": m["codes_updated"],
                "related": ["tier-list", "abilities-and-spins", "abilities/twin-mirage", "cases-and-shop"],
            },
            {
                "slug": "tier-list",
                "title": "Baseball Duels Tier List (Dec 2026): Best Abilities & Rarities",
                "short": "Tier List",
                "section": "tier-list",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["abilities/twin-mirage", "abilities/boomerang", "abilities-and-spins", "codes"],
            },
            {
                "slug": "abilities-and-spins",
                "title": "Baseball Duels Abilities, Spin Odds & Pity Calculator",
                "short": "Abilities & Spins",
                "section": "abilities",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["tier-list", "abilities/twin-mirage", "abilities/boomerang", "codes"],
            },
            *build_pages,
            {
                "slug": "pitching-and-batting",
                "title": "Baseball Duels Pitching & Batting Guide: 108 MPH Fastballs & Timing",
                "short": "Pitching & Batting",
                "section": "gameplay",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["abilities/twin-mirage", "abilities/boomerang", "beginners-guide", "tier-list"],
            },
            {
                "slug": "beginners-guide",
                "title": "Baseball Duels Beginner's Guide: Pitching, Batting & Modes",
                "short": "Beginner Guide",
                "section": "beginner",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["codes", "pitching-and-batting", "tier-list", "cases-and-shop"],
            },
            {
                "slug": "cases-and-shop",
                "title": "Baseball Duels Cases, Bat Skins & Shop Value Guide",
                "short": "Cases & Shop",
                "section": "shop",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["codes", "abilities-and-spins", "tier-list", "beginners-guide"],
            },
            {
                "slug": "about",
                "title": "About This Baseball Duels Guide",
                "short": "About",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
            {
                "slug": "contact",
                "title": "Contact & Corrections — Baseball Duels Guides",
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


def ordinary_page_rels(data: dict) -> list:
    rels = [
        f"{GAME}/index.html",
        f"{GAME}/codes/index.html",
        f"{GAME}/tier-list/index.html",
        f"{GAME}/abilities-and-spins/index.html",
    ]
    for b in data.get("ability_builds", []):
        rels.append(f"{GAME}/{b['url_slug']}/index.html")
    rels.extend([
        f"{GAME}/pitching-and-batting/index.html",
        f"{GAME}/beginners-guide/index.html",
        f"{GAME}/cases-and-shop/index.html",
    ])
    return rels


def all_page_rels(data: dict) -> list:
    return ordinary_page_rels(data) + [
        f"{GAME}/about/index.html",
        f"{GAME}/contact/index.html",
        f"{GAME}/404.html",
    ]


def sync_integrations(data: dict) -> None:
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = ordinary_page_rels(data)
    tools_pages = [
        f"{GAME}/index.html",
        f"{GAME}/codes/index.html",
        f"{GAME}/abilities-and-spins/index.html",
        f"{GAME}/cases-and-shop/index.html",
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
        "authorization": f"{BUILD_DATE} BD-BUQUAN local read-only code copy buttons, shareable ?preset= Spin & Pity calculator, Shop budget planner, and filter tables; zero network or browser storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} BD-BUQUAN: expand Baseball Duels GAME_HUB to {len(ordinary_pages)} ordinary NitroPay Site 2373 pages + 4 local functional tools.js (About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">Baseball Duels guides and local tools</h2>'
        f'<p>Updated {esc(m["updated_en"])}. The Baseball Duels code copy helpers, Spin &amp; Pity budget calculator, Tickets vs. Release Cases planner, and local Abilities/Shop filter tables run entirely in browser memory with zero network calls and zero browser storage writes. '
        "Optional URL parameters such as ?preset=, ?bpreset=, ?tickets=, ?lucky=, ?pity=, ?twox=, ?gems=, ?canes=, ?cat=, ?cur=, ?role=, ?q=, or ?item= pre-select local calculator presets or table rows and update shareable links via history.replaceState without storing personal data or connecting to Roblox accounts. "
        "Ordinary Baseball Duels guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373) and Umami analytics described above; section About, Contact, and 404 pages carry no advertising. "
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
            raise RuntimeError("Failed to update Baseball Duels block in privacy-policy.html")
    else:
        if "</body>" not in txt:
            raise RuntimeError("Missing </body> in privacy-policy.html")
        txt = txt.replace("</body>", block + "\n</body>", 1)
    write_preserving_eol(p, txt)


def sync_pages_list(data: dict) -> None:
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    prefix = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith(prefix)), None)
    lines = [ln for ln in orig_lines if not ln.startswith(prefix)]
    new_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}abilities-and-spins/",
    ]
    for b in data.get("ability_builds", []):
        new_urls.append(f"{SITE}{BASE}{b['url_slug']}/")
    new_urls.extend([
        f"{SITE}{BASE}pitching-and-batting/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}cases-and-shop/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ])
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-pitch-768.webp")
    return {
        "id": GAME,
        "name": "Baseball Duels",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Official Baseball Duels Roblox artwork showing a hand drawing a curved cyan pitch path into the strike zone",
        "summary": f"Roblox 1v1/2v2 baseball guide ({m['update_label']}): {m['active_codes_count']} active codes, ability tier list, Twin Mirage & Boomerang builds, shareable pity calculator & shop value.",
        "credit": "Official Roblox artwork © DUDEAC Games.",
        "action": "Codes & Wiki",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": m["official_url"],
        "host": "roblox.com · official experience",
        "original_image": f"/assets/{GAME}/promo/hero-pitch-768.webp",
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


def sync_game_seo(data: dict, faqs_by_rel: dict, html_by_rel=None, apply_edit: bool = True) -> None:
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        all_rel = all_page_rels(data)
        for rel in all_rel:
            html_s = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(game_seo.candidates(html_s))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_baseball_duels.py ({BUILD_DATE})."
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

    sync_game_seo(data, faqs, html_by_rel=outputs, apply_edit=False)
    sync_integrations(data)
    sync_privacy_policy(m)
    sync_discovery(data, m)
    sync_pages_list(data)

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

    sync_game_seo(data, faqs, apply_edit=True)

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
    """Explicit single-source, anchor, FAQ, tools.js and dynamic mutation assertions (00 §0.2)."""
    data = load_data()
    codes_data = load_codes()
    email = load_contact_email()
    as_of = parse_iso_date(codes_data["updated"])
    outputs, faqs, m0 = render_all(data, codes_data, email, as_of)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    must(len(outputs) == 13, f"expected 13 rendered HTML pages, got {len(outputs)}")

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
        for raw_target, frag in re.findall(rf'href="({re.escape(BASE)}[^"#]*)#([^"]+)"', html_s):
            target_path = raw_target.split("?", 1)[0]
            must(target_path in ids_by_url, f"unknown section link {target_path} in {rel}")
            must(frag in ids_by_url[target_path], f"broken cross-page anchor {target_path}#{frag} from {rel}")

    # Verify new benchmark pages & shareable calculator controls
    must("pity-copy-link" in outputs[f"{GAME}/abilities-and-spins/index.html"], "missing pity share button")
    must("shop-copy-link" in outputs[f"{GAME}/cases-and-shop/index.html"], "missing shop share button")
    must("tier-grid" in outputs[f"{GAME}/tier-list/index.html"], "missing tier-grid on tier-list")
    for slug in ("twin-mirage", "boomerang", "focus-and-small-ball"):
        b_rel = f"{GAME}/abilities/{slug}/index.html"
        must(b_rel in outputs, f"missing entity build page {b_rel}")
        must('class="loadout"' in outputs[b_rel], f"missing loadout card in {b_rel}")
        must("next-steps-bar" in outputs[b_rel], f"missing next-steps-bar in {b_rel}")

    # Dynamic mutation checks (+1 code & -1 code)
    mut_d = copy.deepcopy(data)
    mut_c = copy.deepcopy(codes_data)
    mut_c["codes"].append({
        "code": "TESTHOMERUN",
        "reward": "4 Lucky Spins",
        "reward_type": "lucky_spins",
        "amount": 4,
        "added": as_of.isoformat(),
        "status": "active",
        "verification": "cross_checked",
        "notes": "Mutation test",
    })
    out_m, _f_m, mm = render_all(mut_d, mut_c, email, as_of)
    must(mm["active_codes_count"] == m0["active_codes_count"] + 1, "active_codes_count mutation mismatch")
    must(mm["total_lucky"] == m0["total_lucky"] + 4, "total_lucky mutation mismatch")
    must(mm["code_pity_total"] == m0["code_pity_total"] + 20, "code_pity_total mutation mismatch")
    must("TESTHOMERUN" in out_m[f"{GAME}/codes/index.html"], "new code missing on codes page")

    # Zero-code state conflict check across all 13 pages
    mut_zero = copy.deepcopy(codes_data)
    for item in mut_zero["codes"]:
        item["status"] = "expired"
        item["expired_observed"] = as_of.isoformat()
    out_z, _f_z, mz = render_all(mut_d, mut_zero, email, as_of)
    must(mz["active_codes_count"] == 0, "zero-code count mismatch")
    for rel, html_s in out_z.items():
        must("Get 0 Active Codes" not in html_s, f"zero-code CTA leak in {rel}")
        must("Claim 0 Active Codes" not in html_s, f"zero-code action leak in {rel}")
        must(f"{m0['code_pity_total']} Pity" not in html_s, f"stale {m0['code_pity_total']} Pity leak in {rel}")

    print(f"SELF-TEST PASS ({GAME}): {len(outputs)} pages + FAQ/anchor + preset/share + dynamic mutation assertions OK.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build(sys.argv[1:])
