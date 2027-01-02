#!/usr/bin/env python3
"""MECHA [REBALANCED] GAME_HUB generator — pure Python stdlib, single source from data/mecha-{data,codes}.json."""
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

GAME = "mecha"
BASE = "/mecha/"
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
    """Dual-clock code partition: filter future added dates, split expired, and flag past review_by."""
    active, expired = [], []
    for item in codes_data.get("codes", []):
        added_str = item.get("added")
        if added_str and parse_iso_date(added_str) > as_of:
            continue
        is_exp = False
        if item.get("status") == "expired":
            is_exp = True
        exp_obs = item.get("expired_observed")
        if exp_obs and parse_iso_date(exp_obs) <= as_of:
            is_exp = True
        exp_at = item.get("expires_at")
        if exp_at and parse_iso_date(exp_at) <= as_of:
            is_exp = True
        if is_exp:
            expired.append(item)
        else:
            active.append(item)
    review_by = codes_data.get("review_by")
    stale = bool(review_by and parse_iso_date(review_by) < as_of)
    return active, expired, stale


def derive_metrics(data: dict, codes_data: dict, as_of: dt.date) -> dict:
    active, expired, stale = partition_codes(codes_data, as_of)
    meta = data["meta"]
    badges = data["badges"]
    mechs = data["mechs"]
    maps = data["maps"]
    modes = data["modes"]
    rarest_badge = min(badges, key=lambda b: b["awarded_total"])
    vip = data["gamepasses"][0]
    holiday_active = parse_iso_date(meta["holiday_map_end_date"]) >= as_of
    active_maps_count = len(maps) if holiday_active else sum(1 for mp in maps if mp["availability"].startswith("Permanent"))
    return {
        "active_codes": active,
        "expired_codes": expired,
        "active_codes_count": len(active),
        "expired_codes_count": len(expired),
        "codes_stale": stale,
        "codes_updated": codes_data["updated"],
        "codes_updated_en": format_date_en(codes_data["updated"]),
        "codes_review_by": codes_data["review_by"],
        "codes_review_by_en": format_date_en(codes_data["review_by"]),
        "checked_date": meta["checked_date"],
        "updated_en": format_date_en(meta["checked_date"]),
        "snapshot_utc": meta.get("snapshot_utc", f"{meta['checked_date']} UTC"),
        "update_label": meta["update_label"],
        "official_url": meta["official_url"],
        "group_url": meta["group_url"],
        "mechs_count": len(mechs),
        "maps_count": len(maps),
        "active_maps_count": active_maps_count,
        "permanent_maps_count": sum(1 for mp in maps if mp["availability"].startswith("Permanent")),
        "modes_count": len(modes),
        "badges_count": len(badges),
        "rarest_badge": rarest_badge,
        "vip_price": vip["price_robux"],
        "holiday_active": holiday_active,
        "holiday_end_en": format_date_en(meta["holiday_map_end_date"]),
    }


def render_media_frame(web_path: str, alt: str, eager: bool = False) -> str:
    w, h = image_dims(web_path)
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        '<figure class="media-frame">'
        f'<img src="{esc(web_path)}" width="{w}" height="{h}" alt="{esc(alt)}" {loading} decoding="async">'
        "</figure>"
    )


def render_faq_section(faqs: list, link_map=None) -> str:
    items = []
    for q, a in faqs:
        extra = ""
        if link_map and q in link_map:
            lbl, href = link_map[q]
            extra = f'<div class="faq-more"><a href="{esc(href)}">{esc(lbl)}</a></div>'
        items.append(
            '<div class="faq-item">'
            f"<h3>{esc(q)}</h3>"
            f"<p>{esc(a)}</p>"
            f"{extra}"
            "</div>"
        )
    return (
        '<section id="faq" class="panel">'
        "<h2>Frequently Asked Questions</h2>"
        f'<div class="faq-list">{"".join(items)}</div>'
        "</section>"
    )


def render_shell(
    *,
    title: str,
    desc: str,
    canonical: str,
    og_image: str,
    body_classes: str,
    data_format: str,
    main_html: str,
    include_hub_css: bool = False,
    include_tools: bool = False,
    include_ads: bool = True,
    noindex: bool = False,
    extra_ld=None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_v = asset_hash(f"assets/{GAME}/hub.css")
    tools_v = asset_hash(f"assets/{GAME}/tools.js")
    og_abs = og_image if og_image.startswith("http") else f"{SITE}{og_image}"

    head_parts = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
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
        f'<link rel="icon" href="/assets/{GAME}/logo.svg" type="image/svg+xml">',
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
        '<div class="header-inner">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/{GAME}/logo.svg" width="36" height="36" alt="">'
        '<span class="brand-text"><span class="brand-title">MECHA</span>'
        '<span class="brand-sub">Roblox Field Guide</span></span></a>'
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
        f'<main id="main-content" class="{"hub-main" if include_hub_css else "guide-main"}">\n{main_html}\n</main>\n'
        f"{footer}\n"
        "</body>\n"
        "</html>\n"
    )


def render_hub(data: dict, m: dict) -> tuple:
    meta = data["meta"]
    snap = meta["snapshot"]
    hero_path = f"/assets/{GAME}/promo/hero-cockpit-768.webp"
    hw, hh = image_dims(hero_path)

    codes_label = (
        f'{m["active_codes_count"]} Active Codes'
        if m["active_codes_count"] > 0
        else "0 Active Codes"
    )
    codes_sub = (
        f'Updated {m["codes_updated_en"]} · VIP calculator included'
        if m["active_codes_count"] > 0
        else f'Verified {m["codes_updated_en"]} · Free Cash/XP & VIP calculator'
    )

    maps_card_title = (
        f"All {m['mechs_count']} Mechs & {m['active_maps_count']} Maps"
        if m["holiday_active"]
        else f"All {m['mechs_count']} Mechs & {m['active_maps_count']} Core Maps"
    )
    maps_stat_sub = (
        f"{m['permanent_maps_count']} rebuilt +40% & 1 holiday"
        if m["holiday_active"]
        else f"{m['permanent_maps_count']} rebuilt +40% (holiday ended)"
    )

    entry_cards = [
        (f"{BASE}codes/", "/assets/mecha/icons/vip-crown.webp", f"Codes & VIP ({codes_label})", codes_sub),
        (f"{BASE}mechs-and-maps/", "/assets/mecha/icons/mech-annihilator.webp", maps_card_title, "Annihilator, Riot, Prowler, +40% rebuilt maps, Infection & Sandbox."),
        (f"{BASE}survival-guide/", "/assets/mecha/icons/radio-tower.webp", "Rebalancing Survival Guide", "Radio Tower -20s timer calculator, map chests, Shovel, Electric Pad & escape."),
        (f"{BASE}badges/", "/assets/mecha/icons/badge-no-one-left-behind.webp", f"All {m['badges_count']} Official Badges", f"API snapshot rates and routes for rarest badge {m['rarest_badge']['name']}."),
        (f"{BASE}survival-guide/#rebalancing-tools", "/assets/mecha/icons/mech-riot.webp", "Chest Tools & Returning Armory", "Persistent chest tools, returning Armory/Imposter & grab escape."),
        (f"{BASE}mechs-and-maps/#modes", "/assets/mecha/icons/badge-nobody-escaped.webp", "Infection & Free Sandbox", "Practice every mech for free or survive multi-mech Infection waves."),
    ]
    cards_html = "".join(
        f'<a class="hub-entry-card" href="{esc(href)}">'
        f'<img src="{esc(icon)}" width="54" height="54" alt="" loading="eager" decoding="async">'
        f'<div class="hub-entry-body"><strong>{esc(ttl)}</strong><span>{esc(sub)}</span></div></a>'
        for href, icon, ttl, sub in entry_cards
    )

    mech_cards = "".join(
        '<article class="mech-card">'
        '<div class="mech-card-top">'
        f'<img src="{esc(mc["icon"])}" width="60" height="60" alt="" loading="lazy" decoding="async">'
        f'<div><h3>{esc(mc["name"])}</h3><span class="mech-card-role">{esc(mc["role"])}</span></div>'
        '</div>'
        f'<p>{esc(mc["summary"])}</p>'
        f'<a href="{BASE}mechs-and-maps/?entity={esc(mc["slug"])}#entry-{esc(mc["slug"])}">Counter &amp; pilot guide →</a>'
        '</article>'
        for mc in data["mechs"]
    )

    updates_html = "".join(
        '<div class="update-row">'
        f'<time datetime="{esc(u["date"])}">{esc(format_date_en(u["date"]))}</time>'
        f'<strong>{esc(u["title"])}</strong>'
        f'<p>{esc(u["summary"])}</p>'
        '</div>'
        for u in data["patch_history"]
    )

    disambig_rows = "".join(
        f'<tr><td><strong>{esc(d["other_game"])}</strong></td><td>{esc(d["difference"])}</td></tr>'
        for d in data["disambiguation"]
    )

    faqs = [
        (
            "Are there any working codes for MECHA on Roblox right now?",
            (
                f'There are currently {m["active_codes_count"]} active promo codes for MECHA as of {m["codes_updated_en"]}.'
                if m["active_codes_count"] > 0
                else f'No. As of {m["codes_updated_en"]}, no active promo codes are listed in Unbound Archives\' official Roblox description or update announcements. Codes for Break Apart: Mech Battles or Mechs vs Kaiju do not work here.'
            ),
        ),
        (
            "How many mechs are in MECHA?",
            "Our verified database profiles the three core Rebalancing chassis—Annihilator (heavy dual-cannon ranged pressure), Riot (close-quarters wall breacher and grabber), and Prowler (blade-armed melee hunter)—and Unbound Archives' January 2, 2027 MECH AND MAP update added a new mech and new map (exact in-game names pending verification; levels are capped at Lv 50+ without dropping existing higher levels until the next mech releases).",
        ),
        (
            "How do Radio Towers and radios work after the Rebalancing update?",
            "Every map now has a central Radio Tower. Follow its cables to locate and repair three radios: each fixed radio cuts 20 seconds off the helicopter timer, and repairing all three calls rescue immediately unless a mech destroys them first.",
        ),
        (
            "Where did the lobby Armory go in MECHA?",
            "The December 28 Rebalancing update temporarily replaced the lobby Armory with map chests (dropping Shovels, Electric Pads, Med Kits, Cash, and XP that carry across rounds until used up). On January 2, 2027 (MECH AND MAP update), Unbound Archives announced that both the Armory and Imposter are returning after fixes and adjustments.",
        ),
        (
            "How do you escape if a MECHA grabs you?",
            "Spam the Jump key rapidly as soon as a mech grabs you to break free from its hand before it finishes you.",
        ),
        (
            "What is the rarest badge in MECHA on Roblox?",
            f'No One Left Behind (carry a downed survivor onto a helicopter and escape together) is the rarest badge by total unlocks with {m["rarest_badge"]["awarded_total"]:,} earned overall ({m["rarest_badge"]["win_rate_pct"]:.1f}% daily win rate). Welcome to MECHA is an automatic join badge, not a rare unlock.',
        ),
        (
            "How much is the MECHA VIP GamePass and what does it give?",
            f'VIP costs {m["vip_price"]} Robux and includes the Gilded Skin Pack (gold skins for every mech and your flashlight), the Hologram emote, +50% XP and +50% Cash from every round, and a gold VIP name tag.',
        ),
        (
            "What platforms support MECHA on Roblox?",
            "MECHA is free to play on Roblox across PC, mobile, tablet, console, and full VR (added in the December 28 Rebalancing update), with up to 16 players per server.",
        ),
    ]
    faq_links = {
        "Are there any working codes for MECHA on Roblox right now?": ("Check MECHA Codes & Free Cash/XP Guide →", f"{BASE}codes/"),
        "How many mechs are in MECHA?": ("Compare all 3 mechs & 5 maps →", f"{BASE}mechs-and-maps/"),
        "How do Radio Towers and radios work after the Rebalancing update?": ("Use the Radio Rescue Timer Calculator →", f"{BASE}survival-guide/#radio-calculator"),
        "What is the rarest badge in MECHA on Roblox?": ("View all 9 official badges & unlock routes →", f"{BASE}badges/"),
    }

    main_html = (
        '<section class="mc-hero">'
        '<div class="mc-hero-inner">'
        '<div>'
        '<span class="mc-eyebrow">Unofficial Roblox Field Guide</span>'
        '<h1>MECHA Roblox Guide &amp; Wiki</h1>'
        '<div class="mc-status-strip">'
        f'<span>Roblox · {esc(meta["price"])}</span>'
        f'<span>{esc(m["update_label"])}</span>'
        f'<span>Updated {esc(m["updated_en"])}</span>'
        '</div>'
        '<p class="mc-hero-copy">Complete guide to <strong>MECHA [NEW MECH]</strong> by Unbound Archives: Annihilator, Riot &amp; Prowler counters, January 2 MECH AND MAP update (new mech, new map, returning Armory &amp; Imposter, Lv 50+ cap), Radio Tower math, badge API rates, and codes status.</p>'
        '<div class="mc-hero-actions">'
        f'<a class="mc-btn mc-btn--primary" href="{BASE}survival-guide/">Survival Guide</a>'
        f'<a class="mc-btn mc-btn--ghost" href="{esc(m["official_url"])}" rel="noopener noreferrer" target="_blank">Play on Roblox</a>'
        '</div>'
        '<div class="mc-telemetry-row">'
        f'<div class="mc-stat-box"><strong>{m["mechs_count"]} Mechs</strong><span>Annihilator · Riot · Prowler</span></div>'
        f'<div class="mc-stat-box"><strong>{m["active_maps_count"]} Maps</strong><span>{esc(maps_stat_sub)}</span></div>'
        f'<div class="mc-stat-box"><strong>{m["badges_count"]} Badges</strong><span>{esc(m["updated_en"])} API snapshot</span></div>'
        f'<div class="mc-stat-box"><strong>{snap["like_ratio_pct"]}% Liked</strong><span>{snap["visits"]:,} visits · 16p servers</span></div>'
        '</div>'
        '</div>'
        '<div class="mc-hero-visual">'
        f'<img src="{hero_path}" width="{hw}" height="{hh}" alt="First-person MECHA cockpit view shining a night spotlight onto fleeing survivors in Town" loading="eager" fetchpriority="high" decoding="async">'
        '</div>'
        '</div>'
        '</section>'
        '<div class="hub-wrap">'
        '<section class="hub-entries-section" data-hub-entries>'
        '<div class="hub-section-head">'
        '<h2>Core MECHA Guides &amp; Tools</h2>'
        '<p>Jump directly to updated Rebalancing mechanics, mech counters, badges, and VIP math.</p>'
        '</div>'
        f'<div class="hub-entries-grid">{cards_html}</div>'
        '</section>'
        '<section id="mechs-preview" class="panel">'
        '<h2>All 3 Playable Mechs (Rebalanced Dec 28)</h2>'
        '<p>Every round can place any player in the cockpit. Test all three chassis for free in Sandbox mode before queuing into live 16-player servers.</p>'
        f'<div class="mech-preview-grid">{mech_cards}</div>'
        '</section>'
        '<section id="updates" class="panel">'
        '<h2>Recent MECHA Patch Timeline</h2>'
        f'<div class="updates-list">{updates_html}</div>'
        '</section>'
        '<section id="disambiguation" class="panel">'
        '<h2>Verify You Have the Right Roblox MECHA Game</h2>'
        '<p>Several unrelated Roblox experiences share the word "Mecha." This guide covers <strong>MECHA [NEW MECH]</strong> (formerly titled MECHA / MECHA [REBALANCED]) by <strong>Unbound Archives</strong> (Place ID <code>79030830346089</code>).</p>'
        '<div class="table-scroll"><table class="mc-table"><thead><tr><th>Other Game</th><th>Key Difference</th></tr></thead>'
        f'<tbody>{disambig_rows}</tbody></table></div>'
        '</section>'
        + render_faq_section(faqs, faq_links)
        + '</div>'
    )

    html_s = render_shell(
        title="MECHA Roblox Guide & Wiki: Mechs, Survival & Badges",
        desc="MECHA [REBALANCED] Roblox guide by Megabonk.org: Annihilator, Riot & Prowler counters, Radio Tower -20s timer, chest tools, all 9 badge rates, and codes.",
        canonical=f"{SITE}{BASE}",
        og_image=hero_path,
        body_classes=f"{GAME}-hub",
        data_format="hub",
        main_html=main_html,
        include_hub_css=True,
        include_tools=False,
        include_ads=True,
    )
    return html_s, faqs


def render_codes(data: dict, codes_data: dict, m: dict) -> tuple:
    vip = data["gamepasses"][0]
    stale_badge = (
        f'<span class="mc-tag mc-tag--warn">Recheck due after {esc(m["codes_review_by_en"])}</span>'
        if m["codes_stale"]
        else f'<span class="mc-tag">Checked {esc(m["codes_updated_en"])}</span>'
    )

    if m["active_codes_count"] > 0:
        code_rows = "".join(
            f'<tr><td><code>{esc(c["code"])}</code></td><td>{esc(c["reward"])}</td>'
            f'<td>{esc(format_date_en(c["added"]))}</td>'
            f'<td><button type="button" class="copy-btn" data-copy-code="{esc(c["code"])}">Copy</button></td></tr>'
            for c in m["active_codes"]
        )
        codes_table = (
            '<div class="table-scroll"><table class="mc-table">'
            '<thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Copy</th></tr></thead>'
            f'<tbody>{code_rows}</tbody></table></div>'
        )
        lead_answer = f'There are <strong>{m["active_codes_count"]} active MECHA codes</strong> listed as of {esc(m["codes_updated_en"])}.'
    else:
        codes_table = (
            '<div class="table-scroll"><table class="mc-table">'
            '<thead><tr><th>Code</th><th>Status</th><th>Last Checked</th><th>Official Source</th></tr></thead>'
            '<tbody><tr><td><code>None listed</code></td>'
            '<td><span class="mc-tag mc-tag--warn">No official codes listed</span></td>'
            f'<td>{esc(m["codes_updated_en"])}</td>'
            '<td>Unbound Archives Roblox description &amp; update notes</td></tr></tbody></table></div>'
        )
        lead_answer = (
            f'<strong>0 active codes</strong> as of {esc(m["codes_updated_en"])}. '
            'No official MECHA promo codes are listed in Unbound Archives\' Roblox description or update announcements—use the free Cash/XP bonuses below or compare the 299 Robux VIP pass.'
        )

    expired_html = ""
    if m["expired_codes_count"] > 0:
        exp_rows = "".join(
            f'<tr><td><code>{esc(c["code"])}</code></td><td>{esc(c["reward"])}</td><td>Expired</td></tr>'
            for c in m["expired_codes"]
        )
        expired_html = (
            '<section id="expired-codes" class="panel"><h2>Expired MECHA Codes</h2>'
            '<div class="table-scroll"><table class="mc-table"><thead><tr><th>Code</th><th>Former Reward</th><th>Status</th></tr></thead>'
            f'<tbody>{exp_rows}</tbody></table></div></section>'
        )

    free_rows = "".join(
        f'<tr><td><strong>{esc(f["method"])}</strong></td><td>{esc(f["detail"])}</td></tr>'
        for f in data["free_cash_xp_methods"]
    )
    wrong_rows = "".join(
        f'<tr><td><strong>{esc(d["other_game"])}</strong></td><td>{esc(d["difference"])}</td></tr>'
        for d in data["disambiguation"]
    )
    perks_li = "".join(f"<li>{esc(pk)}</li>" for pk in vip["perks"])

    faqs = [
        (
            "Does MECHA on Roblox have any official promo codes right now?",
            (
                f'Yes—{m["active_codes_count"]} code(s) are currently listed as of {m["codes_updated_en"]}.'
                if m["active_codes_count"] > 0
                else f'No. As of {m["codes_updated_en"]}, neither the official Roblox experience description nor any of Unbound Archives\' 6 official update announcements (including the January 2, 2027 MECH AND MAP update) list promo codes or a code redemption menu. Pre-Rebalancing lobby footage showed only SHOP, BACKPACK, EMOTES, and INVITE.'
            ),
        ),
        (
            "Why did XMAS or BREAK APART fail in MECHA?",
            "Those codes belong to Break Apart: Mech Battles, a separate Roblox arena game. MECHA is made by Unbound Archives and does not share codes with other mech games.",
        ),
        (
            "Is the 299 Robux VIP GamePass worth buying in MECHA?",
            "VIP gives +50% Cash and +50% XP every round plus gold mech and flashlight skins and the Hologram emote. All three mechs are already testable for free in Sandbox mode, so VIP is strictly optional for frequent grinders.",
        ),
    ]

    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>MECHA Codes (Dec 2026) &amp; VIP Value Calculator</h1>'
        f'<div class="guide-meta"><span>Megabonk.org</span><span>Updated {esc(m["codes_updated_en"])}</span><span>{esc(m["update_label"])}</span></div>'
        f'<p class="guide-lead">Verified MECHA promo code status, why third-party mech codes fail, free Cash/XP routes, and a +50% VIP bonus calculator.</p>'
        '</header>'
        '<div class="answer-box">'
        f'<p>{lead_answer} {stale_badge}</p>'
        f'{codes_table}'
        '</div>'
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#lobby-check">Lobby Menu Check</a>'
        '<a href="#free-cash-xp">Free Cash &amp; XP Routes</a>'
        '<a href="#vip-calculator">VIP 299 R$ Calculator</a>'
        '<a href="#wrong-game-codes">Wrong-Game Codes</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        '<section id="lobby-check" class="panel">'
        '<h2>How to Check for Future MECHA Codes</h2>'
        '<p>If Unbound Archives adds a promo code system in a future patch, announcements will appear on the official Roblox experience page or inside the lobby menu. Pre-Rebalancing lobby footage below shows the sidebar holding <strong>SHOP</strong>, <strong>BACKPACK</strong>, <strong>EMOTES</strong>, and <strong>INVITE</strong>, and neither the Dec 28 Rebalancing nor the Jan 2 MECH AND MAP notes announced any codes feature.</p>'
        + render_media_frame(
            "/assets/mecha/frames/lobby-menu-intermission.webp",
            "Pre-Rebalancing MECHA lobby screen during intermission showing SHOP, BACKPACK, EMOTES, and INVITE buttons on the left",
            eager=True,
        )
        + f'<p>Check the <a href="{esc(m["official_url"])}" rel="noopener noreferrer" target="_blank">official MECHA Roblox experience page</a> and the <a href="{esc(m["group_url"])}" rel="noopener noreferrer" target="_blank">Unbound Archives Roblox community</a> whenever a major update drops.</p>'
        '</section>'
        + expired_html
        + '<section id="free-cash-xp" class="panel">'
        '<h2>Best Free Cash &amp; XP Sources (No Codes Needed)</h2>'
        '<p>Because MECHA has no active promo codes, fast progression comes from stacking the post-Dec 23 daily and leaderboard bonuses with Rebalancing map chests.</p>'
        '<div class="table-scroll"><table class="mc-table"><thead><tr><th>Method</th><th>How It Pays Out</th></tr></thead>'
        f'<tbody>{free_rows}</tbody></table></div>'
        '</section>'
        '<section id="vip-calculator" class="panel">'
        f'<h2>VIP GamePass ({vip["price_robux"]} Robux) +50% Bonus Calculator</h2>'
        '<div class="card-grid-2">'
        '<div class="info-card">'
        f'<h3><img src="{esc(vip["icon"])}" width="40" height="40" alt="" loading="lazy" decoding="async">VIP Pass ({vip["price_robux"]} R$)</h3>'
        f'<ul>{perks_li}</ul>'
        f'<p><strong>Verdict:</strong> {esc(vip["verdict"])}</p>'
        '</div>'
        '<div class="info-card">'
        '<h3>Starter Pack (Fresh Paint)</h3>'
        '<p>The December 23 update also introduced an in-game Starter Pack featuring Riot\'s <strong>Fresh Paint</strong> skin. Check the in-game SHOP stand for current bundle pricing; all core mechs remain playable without spending Robux.</p>'
        '</div>'
        '</div>'
        '<div class="tool-controls">'
        '<div class="filter-field"><label for="vip-rounds">Rounds Played per Day</label><input id="vip-rounds" type="text" inputmode="numeric" value="10" aria-describedby="vip-status"></div>'
        '<div class="filter-field"><label for="vip-cash">Avg Base Cash per Round</label><input id="vip-cash" type="text" inputmode="numeric" value="120"></div>'
        '<div class="filter-field"><label for="vip-xp">Avg Base XP per Round</label><input id="vip-xp" type="text" inputmode="numeric" value="200"></div>'
        '</div>'
        '<p id="vip-status" class="tool-status" aria-live="polite">Formula estimate (+50% integer floor per day x 7; official per-round odd-number rounding is unpublished).</p>'
        '<div class="calc-grid">'
        '<div class="calc-stat"><span>Extra Cash / Day (+50%)</span><strong id="vip-out-day-cash">+600 Cash</strong></div>'
        '<div class="calc-stat"><span>Extra Cash / Week (+50%)</span><strong id="vip-out-week-cash">+4,200 Cash</strong></div>'
        '<div class="calc-stat"><span>Extra XP / Day (+50%)</span><strong id="vip-out-day-xp">+1,000 XP</strong></div>'
        '<div class="calc-stat"><span>Weekly Boost Volume</span><strong id="vip-out-ratio">70 boosted rounds/wk</strong></div>'
        '</div>'
        '</section>'
        '<section id="wrong-game-codes" class="panel">'
        '<h2>Why Popular "Mecha Codes" Online Do Not Work Here</h2>'
        '<p>Most search results for "mecha roblox codes" list codes for completely different games. Confirm you are not entering codes from these separate titles:</p>'
        '<div class="table-scroll"><table class="mc-table"><thead><tr><th>Different Game</th><th>Why Its Codes Fail in MECHA</th></tr></thead>'
        f'<tbody>{wrong_rows}</tbody></table></div>'
        '</section>'
        + render_faq_section(faqs)
        + '</article>'
    )

    codes_desc = (
        f'MECHA [REBALANCED] Roblox codes ({m["active_codes_count"]} active as of {m["codes_updated_en"]}): '
        f'official status check, free 2x XP/Cash routes, and {m["vip_price"]}-Robux VIP bonus calculator.'
    )
    html_s = render_shell(
        title="MECHA Codes (Dec 2026): Status, Free Cash & VIP Math",
        desc=codes_desc,
        canonical=f"{SITE}{BASE}codes/",
        og_image="/assets/mecha/frames/lobby-menu-intermission.webp",
        body_classes=f"{GAME}-guide",
        data_format="codes",
        main_html=main_html,
        include_tools=True,
        include_ads=True,
    )
    return html_s, faqs


def render_mechs_maps(data: dict, m: dict) -> tuple:
    db_entries = []
    order = 0
    for mc in data["mechs"]:
        order += 1
        db_entries.append({
            "order": order,
            "slug": mc["slug"],
            "name": mc["name"],
            "cat": "mech",
            "cat_label": "Mech",
            "icon": mc["icon"],
            "role": mc["role"],
            "trait": f'{mc["signature_gear"]} · {mc["audio_profile"]}',
            "tactic": mc["survivor_counter"],
            "profile_href": f'#profile-{mc["slug"]}',
        })
    for mp in data["maps"]:
        order += 1
        avail = mp["availability"]
        if mp["slug"] == "new-years-town" and not m["holiday_active"]:
            avail = f'Seasonal rotation ended {m["holiday_end_en"]}'
        db_entries.append({
            "order": order,
            "slug": mp["slug"],
            "name": mp["name"],
            "cat": "map",
            "cat_label": "Map",
            "icon": mp["icon"],
            "role": avail,
            "trait": f'Extraction: {mp["escape_vehicle"]}',
            "tactic": mp["tactical_note"],
            "profile_href": "#maps-detail",
        })
    for md in data["modes"]:
        order += 1
        db_entries.append({
            "order": order,
            "slug": md["slug"],
            "name": md["name"],
            "cat": "mode",
            "cat_label": "Mode",
            "icon": md["icon"],
            "role": md["role"],
            "trait": "Official playlist / practice mode",
            "tactic": md["summary"],
            "profile_href": "#modes",
        })

    rows_html = "".join(
        f'<tr id="entry-{esc(e["slug"])}" data-slug="{esc(e["slug"])}" data-cat="{esc(e["cat"])}" data-order="{e["order"]}">'
        f'<td><div class="cell-entity"><img src="{esc(e["icon"])}" width="44" height="44" alt="" loading="lazy" decoding="async">'
        f'<div><strong>{esc(e["name"])}</strong><br><span class="mc-tag">{esc(e["cat_label"])}</span></div></div></td>'
        f'<td>{esc(e["role"])}</td>'
        f'<td>{esc(e["trait"])}</td>'
        f'<td>{esc(e["tactic"])}</td>'
        '</tr>'
        for e in db_entries
    )

    chips_html = "".join(
        f'<a class="mc-chip" href="#entry-{esc(mc["slug"])}">'
        f'<img src="{esc(mc["icon"])}" width="24" height="24" alt="" loading="eager" decoding="async">{esc(mc["name"])}</a>'
        for mc in data["mechs"]
    ) + "".join(
        f'<a class="mc-chip" href="#entry-{esc(mp["slug"])}">{esc(mp["name"])}</a>'
        for mp in data["maps"]
    )

    mech_profiles = "".join(
        f'<div id="profile-{esc(mc["slug"])}" class="info-card">'
        f'<h3><img src="{esc(mc["icon"])}" width="40" height="40" alt="" loading="lazy" decoding="async">{esc(mc["name"])}</h3>'
        f'<p><strong>Role:</strong> {esc(mc["role"])} ({esc(mc["audio_profile"])})</p>'
        f'<p>{esc(mc["summary"])}</p>'
        f'<p><strong>Pilot tip:</strong> {esc(mc["pilot_tip"])}</p>'
        f'<p><strong>Survivor counter:</strong> {esc(mc["survivor_counter"])}</p>'
        '</div>'
        for mc in data["mechs"]
    )

    modes_cards = "".join(
        '<div class="info-card">'
        f'<h3><img src="{esc(md["icon"])}" width="40" height="40" alt="" loading="lazy" decoding="async">{esc(md["name"])}</h3>'
        f'<p><strong>{esc(md["role"])}:</strong> {esc(md["summary"])}</p>'
        '</div>'
        for md in data["modes"]
    )

    faqs = [
        (
            "Which MECHA is quieter on Roblox?",
            "Earlier official Roblox description notes confirmed that most mechs shake the ground with every step while one of them is much quieter (the January 1, 2027 store description was shortened to a brief overview), though Unbound Archives has not named that chassis in writing. Prowler is the slim blade-armed melee mech confirmed in the Dec 23 patch notes—test all three audio profiles for free in Sandbox mode.",
        ),
        (
            "Which MECHA is best for destroying rescue helicopters?",
            "Annihilator carries dual drum cannons and shoulder missiles, making it the strongest ranged pick for pressuring rescue helicopters and working toward the Grounded badge outside close-range turret slowing zones.",
        ),
        (
            "How long is New Year's Town in the map vote?",
            (
                f'Unbound Archives confirmed in the December 28 Rebalancing patch notes that New Year\'s Town remains in the map vote until {m["holiday_end_en"]}.'
                if m["holiday_active"]
                else f'New Year\'s Town was a limited-time map vote scheduled through {m["holiday_end_en"]}; check the lobby map vote to see whether a new seasonal map replaced it.'
            ),
        ),
    ]

    maps_intro_line = (
        f'seasonal <strong>New Year\'s Town</strong> (until {m["holiday_end_en"]})'
        if m["holiday_active"]
        else f'archived seasonal <strong>New Year\'s Town</strong> (ended {m["holiday_end_en"]})'
    )
    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>MECHA Mechs, Maps &amp; Modes Database</h1>'
        f'<div class="guide-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>{esc(m["update_label"])}</span></div>'
        f'<p class="guide-lead">Filter all {m["mechs_count"]} rebalanced mechs, {m["maps_count"]} tracked maps ({m["permanent_maps_count"]} rebuilt +40% larger plus seasonal rotation), and {m["modes_count"]} game modes.</p>'
        '</header>'
        '<div class="answer-box">'
        f'<p>MECHA\'s core database profiles <strong>3 named mechs</strong> (Annihilator, Riot, Prowler), <strong>4 permanent maps rebuilt 40% larger</strong> (Town, Factory, Forest, Moon Base), {maps_intro_line}, plus Standard 1 vs All, Infection, and Free Sandbox. On January 2, 2027, the <strong>MECH AND MAP</strong> update added a new mech and new map, brought back Imposter and the Armory after fixes, and capped level progression at Lv 50+ (freezing existing higher levels without dropping them until the next mech releases).</p>'
        '<div class="tool-controls">'
        '<div class="filter-field"><label for="mm-search">Search Mech, Map, or Mode</label><input id="mm-search" type="search" placeholder="e.g. Prowler, Moon Base, Infection"></div>'
        '<div class="filter-field"><label for="mm-cat">Filter Category</label>'
        '<select id="mm-cat"><option value="all">All Categories (11)</option><option value="mech">Mechs (3)</option><option value="map">Maps (5)</option><option value="mode">Modes (3)</option></select></div>'
        '<div class="filter-field"><label for="mm-reset">Reset Filters</label><button id="mm-reset" type="button" class="mc-btn mc-btn--dark">Reset</button></div>'
        '</div>'
        '<p id="mm-count" class="tool-status" aria-live="polite">Showing 11 of 11 entries</p>'
        '</div>'
        '<section id="database-table" class="panel">'
        '<h2>Interactive Mechs, Maps &amp; Modes Table</h2>'
        f'<div class="chip-row" aria-label="Quick jump to database row">{chips_html}</div>'
        '<div class="table-scroll"><table id="mechs-maps-table" class="mc-table">'
        '<thead><tr><th>Entry</th><th>Role / Rotation</th><th>Signature Trait</th><th>Counter / Tactical Note</th></tr></thead>'
        f'<tbody>{rows_html}'
        '<tr id="mechs-maps-empty" hidden><td colspan="4">No matching MECHA entries found. Click Reset to view all 11 entries.</td></tr>'
        '</tbody></table></div>'
        '</section>'
        '<section id="mech-profiles" class="panel">'
        '<h2>All 3 Playable Mechs Compared</h2>'
        '<p>All three mechs were rebalanced and made easier to pilot in the December 28 update. From left to right in the Rebalancing lineup below: <strong>Prowler</strong>, <strong>Riot</strong>, and <strong>Annihilator</strong>.</p>'
        + render_media_frame(
            "/assets/mecha/frames/three-mechs-lineup.webp",
            "Official Rebalancing lineup showing Prowler on the left, Riot in the center, and Annihilator on the right behind fleeing survivors",
            eager=True,
        )
        + f'<div class="card-grid-3">{mech_profiles}</div>'
        + render_media_frame(
            "/assets/mecha/frames/riot-wall-breach.webp",
            "Riot mech smashing straight through a wooden building wall at night while a survivor with a flashlight flees",
        )
        + '</section>'
        '<section id="maps-detail" class="panel">'
        '<h2>Rebuilt Maps (+40% Size) &amp; Extraction Landmarks</h2>'
        '<p>Town, Factory, Forest, and Moon Base were all rebuilt and expanded by roughly 40% in Rebalancing. Each map now features a towering <strong>Radio Tower</strong> whose cables lead directly to three repairable radios—see the <a href="/mecha/survival-guide/#radio-calculator">Radio Rescue Timer Calculator</a> for exact extraction timing.</p>'
        + render_media_frame(
            "/assets/mecha/frames/radio-tower-town-night.webp",
            "Rebuilt Town street at night showing the red-lit Radio Tower rising above downtown buildings",
        )
        + '</section>'
        '<section id="modes" class="panel">'
        '<h2>Standard 1 vs All, Infection &amp; Free Sandbox</h2>'
        f'<div class="card-grid-3">{modes_cards}</div>'
        + render_media_frame(
            "/assets/mecha/frames/double-mechs-night.webp",
            "Two giant mechs advancing down a night street together during multi-mech Infection pressure",
        )
        + '<p>Before playing live Infection rounds, test every chassis inside Free Sandbox and review the <a href="/mecha/badges/">9 Official Badges guide</a> to plan your unlocks.</p>'
        '</section>'
        + render_faq_section(faqs)
        + '</article>'
    )

    html_s = render_shell(
        title="MECHA Mechs, Maps & Modes: Annihilator, Riot & Prowler",
        desc="Interactive MECHA [REBALANCED] Roblox database: compare Annihilator, Riot, and Prowler, all 4 rebuilt +40% maps, New Year's Town, Infection, and Sandbox.",
        canonical=f"{SITE}{BASE}mechs-and-maps/",
        og_image="/assets/mecha/frames/three-mechs-lineup.webp",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        include_tools=True,
        include_ads=True,
    )
    return html_s, faqs


def render_survival_guide(data: dict, m: dict) -> tuple:
    tools_rows = "".join(
        f'<tr><td><strong>{esc(t["name"])}</strong></td><td>{esc(t["source"])}</td><td>{esc(t["effect"])}</td><td>{esc(t["risk"])}</td></tr>'
        for t in data["rebalancing_tools"]
    )

    faqs = [
        (
            "How much time does each fixed radio save in MECHA?",
            "Each repaired radio brings the rescue helicopter 20 seconds sooner. Fixing all three radios connected to the map's Radio Tower calls rescue immediately.",
        ),
        (
            "Do Shovels and Electric Pads stay after a round ends?",
            "Yes. Under the December 28 Rebalancing update, tools looted from map chests stay in your inventory across rounds until they are completely used up.",
        ),
        (
            "Can you hide underground permanently with a Shovel?",
            "No. Tunnels dug with a Shovel are marked so mechs can locate them. Use tunnels to break line of sight or slip past a chokepoint, then move on.",
        ),
        (
            "Why did the rescue helicopter take off early?",
            "When a mech deals heavy damage to a landed rescue helicopter, the helicopter triggers a TAKING OFF EARLY countdown and departs ahead of schedule, leaving slower survivors behind.",
        ),
    ]

    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>MECHA Survival &amp; Rebalancing Escape Guide</h1>'
        f'<div class="guide-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>{esc(m["update_label"])}</span></div>'
        '<p class="guide-lead">First-30-minute survival checklist, Radio Tower -20s timer calculator, map-chest tools (Shovel, Electric Pad, Med Kits), grab-escape timing, and helicopter extraction.</p>'
        '</header>'
        '<div class="answer-box">'
        '<p class="answer-title"><strong>First 30 Minutes: 6 Steps to Survive Every Round</strong></p>'
        '<ol>'
        '<li><strong>Start in Free Sandbox for 3 minutes:</strong> test Annihilator, Riot, and Prowler so you recognize their footsteps, attack reach, and turning blind spots.</li>'
        '<li><strong>Never camp inside houses:</strong> mechs smash walls and collapse roofs—rotate across open back-lanes and solid terrain instead.</li>'
        '<li><strong>Spot the Radio Tower immediately:</strong> follow its cables to repair three radios (-20s rescue timer per radio, instant call at 3/3).</li>'
        '<li><strong>Loot map chests &amp; check the returning Armory:</strong> chests along cable routes drop Cash, XP, and persistent tools (Shovels, Electric Pads, Med Kits) across rounds; the January 2 MECH AND MAP update also announced the Armory and Imposter returning after fixes.</li>'
        '<li><strong>Toggle your flashlight at night:</strong> darker Rebalancing nights require light to navigate, but mechs see active beams from afar—flash briefly, then cut the light.</li>'
        '<li><strong>Spam Jump if grabbed &amp; board early:</strong> mashing Jump breaks you out of a mech\'s hand, and damaged helicopters can launch early without waiting.</li>'
        '</ol>'
        '</div>'
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#radio-calculator">Radio Timer Calculator</a>'
        '<a href="#rebalancing-tools">Chest Tools &amp; Gear</a>'
        '<a href="#extraction-rules">Helicopter &amp; Rocket Escape</a>'
        '<a href="#broken-leg-mistakes">Broken Legs &amp; Mistakes</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        '<section id="radio-calculator" class="panel">'
        '<h2>Radio Tower &amp; Rescue Timer Calculator</h2>'
        '<p>Every rebuilt map contains a central Radio Tower wired to three radios. Use the calculator below to see how much wait time your team shaves off before a mech smashes a station.</p>'
        + render_media_frame(
            "/assets/mecha/frames/radio-tower-town-night.webp",
            "Nighttime view of rebuilt Town with the illuminated Radio Tower visible down the main avenue",
            eager=True,
        )
        + '<div class="tool-controls">'
        '<div class="filter-field"><label for="radio-base-sec">Baseline Rescue Wait (seconds, 0-600)</label><input id="radio-base-sec" type="text" inputmode="numeric" value="180" aria-describedby="radio-status"></div>'
        '<div class="filter-field"><label for="radio-fixed-count">Radios Fixed (0 to 3)</label>'
        '<select id="radio-fixed-count"><option value="0">0 Radios Fixed</option><option value="1">1 Radio Fixed (-20s)</option><option value="2" selected>2 Radios Fixed (-40s)</option><option value="3">3 Radios Fixed (Instant Call)</option></select></div>'
        '</div>'
        '<p id="radio-status" class="tool-status" aria-live="polite">Calculating rescue wait time...</p>'
        '<div class="calc-grid">'
        '<div class="calc-stat"><span>Time Saved</span><strong id="radio-out-saved">-40s</strong></div>'
        '<div class="calc-stat"><span>Estimated Wait Left</span><strong id="radio-out-remain">140s</strong></div>'
        '<div class="calc-stat"><span>Extraction Trigger</span><strong id="radio-out-trigger">1 radio(s) left for instant call</strong></div>'
        '</div>'
        '</section>'
        '<section id="rebalancing-tools" class="panel">'
        '<h2>Rebalancing Chest Tools &amp; Survival Gear</h2>'
        '<p>The December 28 Rebalancing update shifted survivor gear into map chests so looted tools stay across rounds until depleted; on January 2, 2027 (MECH AND MAP update), Unbound Archives announced the lobby Armory and Imposter returning after changes and fixes, alongside a Level 50+ progression cap until the next mech drops.</p>'
        '<div class="table-scroll"><table class="mc-table"><thead><tr><th>Tool / Objective</th><th>Where to Get It</th><th>What It Does</th><th>Key Risk / Counterplay</th></tr></thead>'
        f'<tbody>{tools_rows}</tbody></table></div>'
        + render_media_frame(
            "/assets/mecha/frames/hud-campsite-survival.webp",
            "Survivor gameplay HUD displaying top Survivors and Mecha bars, round countdown timer, and flashlight equipped in slot 1",
        )
        + '</section>'
        '<section id="extraction-rules" class="panel">'
        '<h2>Rescue Helicopters, Rockets &amp; Early Takeoff</h2>'
        '<p>Both rescue helicopters and rockets now mount defensive guns that slow any MECHA pushing too close to the landing pad, reducing extraction camping. However, heavy mech fire still damages the helicopter—watch for the <strong>TAKING OFF EARLY</strong> HUD bar and sprint straight into the open cabin door before it lifts off.</p>'
        + render_media_frame(
            "/assets/mecha/frames/hud-helicopter-early-takeoff.webp",
            "Damaged rescue helicopter displaying the TAKING OFF EARLY warning bar while a giant mech towers behind it",
        )
        + '<p>Want to hunt specific helicopter badges like <em>Left the Others</em> or <em>No One Left Behind</em>? Check the <a href="/mecha/badges/">full 9-badge unlock table</a> or compare mech ranged counters in the <a href="/mecha/mechs-and-maps/">Mechs &amp; Maps database</a>.</p>'
        '</section>'
        '<section id="broken-leg-mistakes" class="panel">'
        '<h2>Broken Legs, Sliding &amp; Common Beginner Mistakes</h2>'
        + render_media_frame(
            "/assets/mecha/frames/hud-damaged-building.webp",
            "Survivor standing beside a house with its exterior wall smashed away by a mech",
        )
        + '<ul>'
        '<li><strong>Ignoring a broken leg:</strong> a heavy hit breaks your leg and forces you to crawl until a teammate stops to help or carry you onto extraction. Drop an Electric Pad before rescuing a crawling ally.</li>'
        '<li><strong>Forgetting to slide:</strong> Rebalancing added sliding—use slides down slopes or around corners to cut exposure when crossing open streets.</li>'
        '<li><strong>Leaving your flashlight on during radio repairs:</strong> a single beam across darker nights guides Prowler or Annihilator straight to your radio station.</li>'
        '<li><strong>Stopping jump inputs when grabbed:</strong> keep mashing Jump immediately when picked up to force a break-out before lethal damage lands.</li>'
        '</ul>'
        '</section>'
        + render_faq_section(faqs)
        + '</article>'
    )

    html_s = render_shell(
        title="MECHA Survival Guide: Radios, Chest Tools & Escape",
        desc="MECHA [REBALANCED] Roblox beginner & survival guide: 6-step checklist, Radio Tower -20s timer calculator, Shovel/Electric Pad chests, grab escape & extraction.",
        canonical=f"{SITE}{BASE}survival-guide/",
        og_image="/assets/mecha/frames/hud-helicopter-early-takeoff.webp",
        body_classes=f"{GAME}-guide",
        data_format="beginner",
        main_html=main_html,
        include_tools=True,
        include_ads=True,
    )
    return html_s, faqs


def render_badges(data: dict, m: dict) -> tuple:
    badges = data["badges"]
    rows_html = "".join(
        f'<tr id="badge-{esc(b["slug"])}" data-slug="{esc(b["slug"])}" data-role="{esc(b["role"].lower())}" '
        f'data-rate="{b["win_rate_pct"]}" data-total="{b["awarded_total"]}" data-day="{b["awarded_24h"]}" data-order="{idx}">'
        f'<td><div class="cell-entity"><img src="{esc(b["icon"])}" width="44" height="44" alt="" loading="lazy" decoding="async">'
        f'<div><strong>{esc(b["name"])}</strong><br><span class="mc-tag">{esc(b["role"])}</span></div></div></td>'
        f'<td>{esc(b["description"])}</td>'
        f'<td><strong>{b["win_rate_pct"]:.1f}%</strong><br>{b["awarded_total"]:,} total ({b["awarded_24h"]:,} / 24h)</td>'
        f'<td>{esc(b["how_to"])}</td>'
        '</tr>'
        for idx, b in enumerate(badges, start=1)
    )

    chips_html = "".join(
        f'<a class="mc-chip" href="#badge-{esc(b["slug"])}">'
        f'<img src="{esc(b["icon"])}" width="24" height="24" alt="" loading="eager" decoding="async">{esc(b["name"])}</a>'
        for b in badges
    )

    badge_by_slug = {b["slug"]: b for b in badges}
    b_welcome = badge_by_slug["welcome-to-mecha"]
    b_no_one = badge_by_slug["no-one-left-behind"]
    b_no_surv = badge_by_slug["no-survivors-left"]
    b_grounded = badge_by_slug["grounded"]

    faqs = [
        (
            "What is the rarest badge in MECHA on Roblox?",
            f'No One Left Behind is the rarest badge by total unlocks ({b_no_one["awarded_total"]:,} earned overall, {b_no_one["win_rate_pct"]:.1f}% daily win rate), followed by No Survivors Left ({b_no_surv["awarded_total"]:,} total, {b_no_surv["win_rate_pct"]:.1f}% daily rate).',
        ),
        (
            "Why do some sites claim Welcome to MECHA has a 0% unlock rate?",
            f'Welcome to MECHA was added on December 25, 2026 and temporarily showed 1 unlock on early scraper caches. Our {m["updated_en"]} Roblox Badges API snapshot shows {b_welcome["awarded_24h"]:,} unlocks in 24 hours ({b_welcome["win_rate_pct"]:.1f}% win rate)—it unlocks automatically when you join.',
        ),
        (
            "Which mech is easiest for unlocking Grounded?",
            "Annihilator is the most consistent choice for Grounded because its dual cannons and missiles damage rescue helicopters at range before the helicopter's defensive guns slow you down.",
        ),
    ]

    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>All 9 MECHA Badges: API Snapshot Rates &amp; Unlocks</h1>'
        f'<div class="guide-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>Roblox Badges API Snapshot ({esc(m["snapshot_utc"])})</span></div>'
        '<p class="guide-lead">Filter and sort every official MECHA badge by role, daily win rate, and total unlocks from our verified Roblox API snapshot, with unlock routes for the rarest achievements.</p>'
        '</header>'
        '<div class="answer-box">'
        f'<p>MECHA has <strong>{m["badges_count"]} official Roblox badges</strong> (5 Survivor, 3 MECHA, 1 General). The rarest overall unlock is <strong>No One Left Behind</strong> ({b_no_one["awarded_total"]:,} total), while <strong>Welcome to MECHA</strong> is an automatic join badge with {b_welcome["awarded_24h"]:,} daily unlocks.</p>'
        '<div class="tool-controls">'
        '<div class="filter-field"><label for="badge-search">Search Badge or Requirement</label><input id="badge-search" type="search" placeholder="e.g. helicopter, downed, Grounded"></div>'
        '<div class="filter-field"><label for="badge-role">Filter Role</label>'
        '<select id="badge-role"><option value="all">All Roles (9)</option><option value="survivor">Survivor (5)</option><option value="mecha">MECHA (3)</option><option value="general">General (1)</option></select></div>'
        '<div class="filter-field"><label for="badge-sort">Sort Order</label>'
        '<select id="badge-sort"><option value="default">Default (Easiest to Rarest)</option><option value="rate-asc">Daily Rate: Rarest First</option><option value="total-asc">Total Unlocks: Rarest First</option><option value="day-desc">24h Unlocks: Most Active</option></select></div>'
        '<div class="filter-field"><label for="badge-reset">Reset</label><button id="badge-reset" type="button" class="mc-btn mc-btn--dark">Reset</button></div>'
        '</div>'
        '<p id="badge-count" class="tool-status" aria-live="polite">Showing 9 of 9 badges</p>'
        '</div>'
        '<section id="badges-database" class="panel">'
        f'<h2>Complete MECHA Badges Table (Snapshot: {esc(m["updated_en"])})</h2>'
        f'<div class="chip-row" aria-label="Quick jump to badge row">{chips_html}</div>'
        '<div class="table-scroll"><table id="badges-table" class="mc-table">'
        '<thead><tr><th>Badge</th><th>Official Requirement</th><th>API Snapshot Stats</th><th>How to Unlock Faster</th></tr></thead>'
        f'<tbody>{rows_html}'
        '<tr id="badges-empty" hidden><td colspan="4">No badges match your filter. Click Reset to view all 9 badges.</td></tr>'
        '</tbody></table></div>'
        '</section>'
        '<section id="rare-badge-routes" class="panel">'
        '<h2>Priority Routes for the 3 Hardest Badges</h2>'
        '<div class="card-grid-3">'
        f'<div class="info-card"><h3>No One Left Behind ({b_no_one["win_rate_pct"]:.1f}%)</h3><p>Grab an Electric Pad from map chests and shadow a teammate near the landing pad. When they get hit with a broken leg, drop the pad between the mech and the helicopter, carry them aboard, and wait for lift-off together.</p></div>'
        f'<div class="info-card"><h3>No Survivors Left ({b_no_surv["win_rate_pct"]:.1f}%)</h3><p>Queue into a server with at least 3 survivors. Break Radio Tower stations early so extraction takes longer, hunt glowing Shovel tunnel markers, and finish every survivor yourself.</p></div>'
        f'<div class="info-card"><h3>Grounded ({b_grounded["win_rate_pct"]:.1f}%)</h3><p>Use Annihilator\'s cannons and missiles to down every rescue helicopter from medium range so the Rebalancing anti-camp turret guns cannot stall your movement.</p></div>'
        '</div>'
        + render_media_frame(
            "/assets/mecha/frames/annihilator-helicopter-battle.webp",
            "Annihilator firing rockets and twin cannons into a burning rescue helicopter while survivors scatter",
            eager=True,
        )
        + '<p>Pair these badge routes with the <a href="/mecha/survival-guide/">Rebalancing Survival Guide</a> and <a href="/mecha/mechs-and-maps/">Mechs &amp; Maps Database</a>.</p>'
        '</section>'
        + render_faq_section(faqs)
        + '</article>'
    )

    badges_desc = (
        f'All {m["badges_count"]} official MECHA [REBALANCED] Roblox badges from the {m["updated_en"]} API snapshot, '
        'rarest unlock routes (No One Left Behind, No Survivors Left, Grounded) & filters.'
    )
    html_s = render_shell(
        title="MECHA Badges Guide: All 9 Unlocks & API Rarity Rates",
        desc=badges_desc,
        canonical=f"{SITE}{BASE}badges/",
        og_image="/assets/mecha/frames/annihilator-helicopter-battle.webp",
        body_classes=f"{GAME}-guide",
        data_format="database",
        main_html=main_html,
        include_tools=True,
        include_ads=True,
    )
    return html_s, faqs


def render_about(data: dict, m: dict, email: str) -> str:
    meta = data["meta"]
    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>About This MECHA Roblox Guide</h1>'
        f'<div class="guide-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span><span>Unofficial Fan Resource</span></div>'
        '<p class="guide-lead">Editorial scope, data verification standards, and independence notice for the Megabonk.org MECHA section.</p>'
        '</header>'
        '<section class="panel">'
        '<h2>Independent Fan Guide</h2>'
        f'<p>This section of Megabonk.org is an independent fan guide for <strong>{esc(meta["official_title"])}</strong> on Roblox (Place ID <code>{meta["place_id"]}</code>, Universe ID <code>{meta["universe_id"]}</code>). Megabonk.org is not affiliated with, endorsed by, or sponsored by <strong>{esc(meta["developer"])}</strong> or Roblox Corporation. All game names, badges, icons, and artwork belong to their respective owners.</p>'
        '</section>'
        '<section class="panel">'
        '<h2>How Facts Are Verified</h2>'
        f'<p>Game stats, patch notes (including the {esc(m["update_label"])}), all {m["badges_count"]} badge totals, and the {m["vip_price"]}-Robux VIP GamePass details are verified against official Roblox public APIs, official Unbound Archives event announcements, and recorded gameplay captures. We clearly separate MECHA (formerly titled MECHA [REBALANCED]) from unrelated Roblox titles such as Break Apart: Mech Battles, Mechs vs Kaiju\'s Ragdoll, and Mecha Chameleon.</p>'
        '<p>Our guides cover codes status and VIP value, all 3 playable mechs and 5 maps, Rebalancing survival mechanics, and badge unlock strategies. When major updates change mech balance or add promo codes, affected pages and calculators are updated from our central data files.</p>'
        '</section>'
        '<section class="panel">'
        '<h2>Corrections &amp; Updates</h2>'
        f'<p>Spotted a newly released promo code, map rotation change, or badge adjustment? Send details through our <a href="{BASE}contact/">MECHA Contact page</a> or email <a href="mailto:{esc(email)}">{esc(email)}</a>.</p>'
        '</section>'
        '</article>'
    )
    return render_shell(
        title="About This MECHA Roblox Guide",
        desc="Independent editorial overview, Roblox API verification method, and game disambiguation policy for the Megabonk.org MECHA [REBALANCED] guide section.",
        canonical=f"{SITE}{BASE}about/",
        og_image=f"/assets/{GAME}/promo/hero-cockpit-768.webp",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        include_tools=False,
        include_ads=False,
    )


def render_contact(data: dict, m: dict, email: str) -> str:
    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>Contact &amp; Corrections for MECHA Guides</h1>'
        f'<div class="guide-meta"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span></div>'
        '<p class="guide-lead">Report newly dropped MECHA codes, patch changes, or guide corrections to the Megabonk.org editorial team.</p>'
        '</header>'
        '<section class="panel">'
        '<h2>Editorial Contact Channel</h2>'
        f'<p>Email us at <a href="mailto:{esc(email)}">{esc(email)}</a> with <strong>MECHA</strong> in the subject line. Useful reports include newly announced promo codes (with screenshot or official announcement date), mech rebalance changes, or seasonal map rotation updates.</p>'
        '</section>'
        '<section class="panel">'
        '<h2>Account &amp; Game Support Notice</h2>'
        f'<p>Megabonk.org cannot assist with Roblox account bans, Robux purchases, or in-game bug tickets. For developer support or gameplay feedback, use the in-game Settings Feedback panel or visit the <a href="{esc(m["group_url"])}" rel="noopener noreferrer" target="_blank">Unbound Archives Roblox community</a>.</p>'
        '</section>'
        '</article>'
    )
    return render_shell(
        title="Contact & Corrections for MECHA Guides",
        desc="Contact Megabonk.org to report new MECHA [REBALANCED] Roblox codes, patch changes, or factual corrections.",
        canonical=f"{SITE}{BASE}contact/",
        og_image=f"/assets/{GAME}/promo/hero-cockpit-768.webp",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        include_tools=False,
        include_ads=False,
    )


def render_404(m: dict) -> str:
    main_html = (
        '<article>'
        '<header class="article-head">'
        '<h1>404: MECHA Guide Page Not Found</h1>'
        '<p class="guide-lead">That MECHA URL does not exist or moved after a guide update. Jump directly to an active section below.</p>'
        '</header>'
        '<section class="panel">'
        '<h2>Active MECHA Sections</h2>'
        '<ul>'
        f'<li><a href="{BASE}">MECHA Guide &amp; Wiki Home</a></li>'
        f'<li><a href="{BASE}codes/">MECHA Codes &amp; VIP Value Calculator</a></li>'
        f'<li><a href="{BASE}mechs-and-maps/">All 3 Mechs, 5 Maps &amp; Modes</a></li>'
        f'<li><a href="{BASE}survival-guide/">Rebalancing Survival &amp; Radio Guide</a></li>'
        f'<li><a href="{BASE}badges/">All 9 Official Badges &amp; Rarity Rates</a></li>'
        '</ul>'
        '</section>'
        '</article>'
    )
    return render_shell(
        title="Page Not Found — MECHA Guide",
        desc="The requested MECHA Roblox guide page was not found on Megabonk.org.",
        canonical=f"{SITE}{BASE}404",
        og_image=f"/assets/{GAME}/promo/hero-cockpit-768.webp",
        body_classes=f"{GAME}-guide",
        data_format="other",
        main_html=main_html,
        include_tools=False,
        include_ads=False,
        noindex=True,
    )


def render_all(data: dict, codes_data: dict, email: str, as_of: dt.date) -> tuple:
    m = derive_metrics(data, codes_data, as_of)
    outputs = {}
    faqs = {}

    hub_html, hub_faqs = render_hub(data, m)
    outputs[f"{GAME}/index.html"] = hub_html
    faqs[f"{GAME}/index.html"] = hub_faqs

    codes_html, codes_faqs = render_codes(data, codes_data, m)
    outputs[f"{GAME}/codes/index.html"] = codes_html
    faqs[f"{GAME}/codes/index.html"] = codes_faqs

    mm_html, mm_faqs = render_mechs_maps(data, m)
    outputs[f"{GAME}/mechs-and-maps/index.html"] = mm_html
    faqs[f"{GAME}/mechs-and-maps/index.html"] = mm_faqs

    surv_html, surv_faqs = render_survival_guide(data, m)
    outputs[f"{GAME}/survival-guide/index.html"] = surv_html
    faqs[f"{GAME}/survival-guide/index.html"] = surv_faqs

    badge_html, badge_faqs = render_badges(data, m)
    outputs[f"{GAME}/badges/index.html"] = badge_html
    faqs[f"{GAME}/badges/index.html"] = badge_faqs

    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(data, m, email)
    outputs[f"{GAME}/404.html"] = render_404(m)
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    return {
        "_note": "MECHA GAME_HUB manifest (SOP v3.24-v3.134). Nav, breadcrumbs, related guides, footer, and registries are synced by scripts/register_page.py.",
        "game": GAME,
        "name": "MECHA",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "codes", "label": "Codes & VIP"},
            {"id": "mechs", "label": "Mechs & Maps"},
            {"id": "survival", "label": "Survival Guide"},
            {"id": "badges", "label": "Badges"},
            {"id": "about", "label": "About"},
        ],
        "nav": ["codes", "mechs-and-maps", "survival-guide", "badges"],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"],
        },
        "footer": {
            "tagline": f'Unofficial Roblox field guide for MECHA: all {m["mechs_count"]} mechs, {m["maps_count"]} tracked maps, Radio Tower timer, chest tools, {m["badges_count"]} badges & VIP math.',
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with Unbound Archives or Roblox; game names, badges, and artwork belong to their owners.",
            "version": f'Updated {m["updated_en"]} · {m["update_label"]}',
            "columns": [
                {
                    "label": "Core Guides",
                    "sections": [],
                    "links": [
                        {"label": "MECHA Codes & VIP Value", "href": f"{BASE}codes/"},
                        {"label": "Rebalancing Survival Guide", "href": f"{BASE}survival-guide/"},
                        {"label": "Radio Tower Timer Calculator", "href": f"{BASE}survival-guide/#radio-calculator"},
                        {"label": "Chest Tools & Grab Escape", "href": f"{BASE}survival-guide/#rebalancing-tools"},
                    ],
                },
                {
                    "label": "Databases & Badges",
                    "sections": [],
                    "links": [
                        {"label": "All 3 Mechs & 5 Maps", "href": f"{BASE}mechs-and-maps/"},
                        {"label": "Infection & Free Sandbox", "href": f"{BASE}mechs-and-maps/#modes"},
                        {"label": "All 9 Official Badges", "href": f"{BASE}badges/"},
                        {"label": "Rarest Badge Routes", "href": f"{BASE}badges/#rare-badge-routes"},
                    ],
                },
            ],
            "official": [
                {"label": "Official MECHA Roblox Page", "href": m["official_url"]},
                {"label": "Unbound Archives Community", "href": m["group_url"]},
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
                "title": "MECHA Roblox Guide & Wiki: Mechs, Survival & Badges",
                "short": "Overview",
                "section": "home",
                "updated": m["checked_date"],
            },
            {
                "slug": "codes",
                "title": "MECHA Codes (Dec 2026): Status, Free Cash & VIP Math",
                "short": "Codes & VIP",
                "section": "codes",
                "footer": True,
                "updated": m["codes_updated"],
                "related": ["survival-guide", "mechs-and-maps", "badges"],
            },
            {
                "slug": "mechs-and-maps",
                "title": "MECHA Mechs, Maps & Modes: Annihilator, Riot & Prowler",
                "short": "Mechs & Maps",
                "section": "mechs",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["survival-guide", "badges", "codes"],
            },
            {
                "slug": "survival-guide",
                "title": "MECHA Survival Guide: Radios, Chest Tools & Escape",
                "short": "Survival Guide",
                "section": "survival",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["mechs-and-maps", "badges", "codes"],
            },
            {
                "slug": "badges",
                "title": "MECHA Badges Guide: All 9 Unlocks & API Rarity Rates",
                "short": "Badges",
                "section": "badges",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["survival-guide", "mechs-and-maps", "codes"],
            },
            {
                "slug": "about",
                "title": "About This MECHA Roblox Guide",
                "short": "About",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
            {
                "slug": "contact",
                "title": "Contact & Corrections for MECHA Guides",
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
        f"{GAME}/mechs-and-maps/index.html",
        f"{GAME}/survival-guide/index.html",
        f"{GAME}/badges/index.html",
    ]
    tools_pages = [
        f"{GAME}/codes/index.html",
        f"{GAME}/mechs-and-maps/index.html",
        f"{GAME}/survival-guide/index.html",
        f"{GAME}/badges/index.html",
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
        "authorization": f"{BUILD_DATE} MC-EXEC local read-only code copy helper, VIP 299 R$ exact integer calculator, Radio Tower -20s timer calculator, Mechs/Maps filter table, and Badges sorter; zero network or browser storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} MC-EXEC: add MECHA GAME_HUB (5 ordinary NitroPay Site 2373 + 4 local functional tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">MECHA guides and local tools</h2>'
        f'<p>Updated {esc(m["updated_en"])}. The MECHA code copy helpers, VIP 299-Robux bonus calculator, Radio Tower rescue timer calculator, Mechs and Maps database filter, and 9-badge sorter run strictly in browser memory with zero network calls and zero browser storage writes. '
        "Optional URL parameters such as ?cat=, ?role=, or ?entity= pre-select local table rows without storing personal data or connecting to Roblox accounts. "
        "Ordinary MECHA guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373), while all MECHA pages (including section About, Contact, and 404 pages) inherit the site-wide Umami analytics (loaded from stats.megabonk.org) and Google Analytics 4 (GA4) telemetry disclosed above; section About, Contact, and 404 pages carry no advertising. "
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
            raise RuntimeError("Failed to update MECHA block in privacy-policy.html")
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
        f"{SITE}{BASE}mechs-and-maps/",
        f"{SITE}{BASE}survival-guide/",
        f"{SITE}{BASE}badges/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-cockpit-768.webp")
    return {
        "id": GAME,
        "name": "MECHA",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Official MECHA Roblox cockpit key art shining a night spotlight onto fleeing survivors",
        "summary": f'Roblox 1 vs All mech survival horror guide ({m["update_label"]}): Annihilator, Riot & Prowler counters, Radio Tower -20s timer, chest tools, {m["badges_count"]} official badges & VIP math.',
        "credit": "Official Roblox artwork © Unbound Archives.",
        "action": "Mechs & Survival",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": m["official_url"],
        "host": "roblox.com · official experience",
        "original_image": f"/assets/{GAME}/promo/hero-cockpit-768.webp",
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
            f"{GAME}/mechs-and-maps/index.html",
            f"{GAME}/survival-guide/index.html",
            f"{GAME}/badges/index.html",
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_mecha.py ({BUILD_DATE})."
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
        for raw_target, frag in re.findall(r'href="(/mecha/[^"#]*)#([^"]+)"', html_s):
            target_path = raw_target.split("?", 1)[0]
            must(target_path in ids_by_url, f"unknown section link {target_path} in {rel}")
            must(frag in ids_by_url[target_path], f"broken cross-page anchor {target_path}#{frag} from {rel}")

    # Dynamic mutation tests: adding a code updates both /codes/ and hub card
    mut_d = copy.deepcopy(data)
    mut_c = copy.deepcopy(codes_data)
    mut_d["gamepasses"][0]["price_robux"] = 349
    mut_c["codes"].append({
        "code": "REBALANCE2026",
        "reward": "500 Cash",
        "added": "2026-12-30",
        "status": "active",
        "expires_at": None,
    })
    out_m, _f_m, mm = render_all(mut_d, mut_c, email, dt.date(2026, 12, 30))
    must(mm["active_codes_count"] == m0["active_codes_count"] + 1, "active_codes_count mutation mismatch")
    must("REBALANCE2026" in out_m[f"{GAME}/codes/index.html"], "new code missing on codes page")
    must("1 Active Codes" in out_m[f"{GAME}/index.html"], "hub card did not dynamically update active code count")
    must("349 Robux" in out_m[f"{GAME}/codes/index.html"], "mutated VIP price missing")

    print(f"SELF-TEST PASS ({GAME}): {len(outputs)} pages + FAQ/anchor + dynamic mutation assertions OK.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build(sys.argv[1:])
