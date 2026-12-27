"""Build the Mythic Survivors (Pixery v1.1.5 / Wiki v1.1.6) GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/mythic-survivors-data.json
- Codes dual-clock data: data/mythic-survivors-codes.json
- Page manifest: data/mythic-survivors-pages.json (synced with scripts/register_page.py)
- Live iOS version placeholder: data/live-versions.json via scripts/live_versions.py
- Public contact: config/site-contact.json
"""
import argparse
import datetime
import hashlib
import json
import re
import struct
import subprocess
import sys
from html import escape
from pathlib import Path

from live_versions import value as live_value, when as live_when
from mythic_builds import (
    build_archer_build,
    build_beginners_guide,
    build_druid_build,
    build_mage_build,
    build_reaver_build,
    build_skills_tier_list,
)
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/mythic-survivors/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
PLAY = "https://play.google.com/store/apps/details?id=com.pixery.mythicsurvivors"
APPLE = "https://apps.apple.com/us/app/mythic-survivors/id6775568333"
OFFICIAL = "https://mythicsurvivors.games/"
REDEEM = "https://redeem.mythicsurvivors.games"
MOD = "https://vipmod.app/game/mythic-survivors"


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
    return json.loads((ROOT / "data/mythic-survivors-data.json").read_text(encoding="utf-8"))


def load_skills():
    return json.loads((ROOT / "data/mythic-survivors-skills.json").read_text(encoding="utf-8"))


def load_codes_data():
    return json.loads((ROOT / "data/mythic-survivors-codes.json").read_text(encoding="utf-8"))


def load_pages():
    return json.loads((ROOT / "data/mythic-survivors-pages.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def parse_as_of(as_of_arg, updated_date):
    if not as_of_arg:
        return datetime.datetime.now(datetime.timezone.utc)
    if as_of_arg == "__UPDATED__":
        d = datetime.date.fromisoformat(updated_date)
        return datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc)
    raw = as_of_arg.strip()
    if len(raw) == 10:
        d = datetime.date.fromisoformat(raw)
        return datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc)
    dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def filter_codes(payload, as_of_dt):
    """Dual-clock code filter (00 §0.2.8): enforces added lower bound, explicit expires_at upper bound, and review_by flags."""
    as_of_date = as_of_dt.date()
    active = []
    expired = []
    for raw in payload.get("codes", []):
        added_d = datetime.date.fromisoformat(raw["added"])
        if added_d > as_of_date:
            continue
        exp_raw = raw.get("expires_at")
        is_expired = False
        if exp_raw:
            exp_dt = datetime.datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=datetime.timezone.utc)
            if exp_dt <= as_of_dt:
                is_expired = True
        rev_raw = raw.get("review_by") or payload.get("review_by")
        overdue = False
        if rev_raw:
            rev_d = datetime.date.fromisoformat(rev_raw)
            if as_of_date > rev_d:
                overdue = True
        item = dict(raw)
        item["overdue_review"] = overdue
        if is_expired:
            expired.append(item)
        else:
            active.append(item)

    active.sort(key=lambda x: x["added"], reverse=True)
    expired.sort(key=lambda x: x["added"], reverse=True)
    disputed_count = sum(1 for c in active if c.get("disputed"))
    creator_count = sum(1 for c in active if c.get("category") == "creator")
    official_count = len(active) - creator_count
    payload_rev = payload.get("review_by")
    payload_overdue = bool(payload_rev and as_of_date > datetime.date.fromisoformat(payload_rev))
    needs_review = payload_overdue or any(c["overdue_review"] for c in active)
    return {
        "updated": payload["updated"],
        "as_of_date": as_of_date.isoformat(),
        "patch": payload.get("patch", "1.1.6"),
        "review_by": payload.get("review_by", ""),
        "portal_url": payload.get("portal_url", REDEEM),
        "as_of": as_of_dt.isoformat(),
        "active": active,
        "expired": expired,
        "disputed_count": disputed_count,
        "creator_count": creator_count,
        "official_count": official_count,
        "needs_review": needs_review,
        "latest_code": active[0]["code"] if active else None,
    }


def external(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def img_tag(rel_path, alt="", eager=False, cls=""):
    w, h = image_dims(rel_path)
    loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<img src="{rel_path}" width="{w}" height="{h}" {loading} alt="{escape(alt, quote=True)}"{cls_attr}>'


def shot_figure(rel_path, alt, eager=False):
    return f'<figure class="guide-shot">{img_tag(rel_path, alt, eager=eager)}</figure>'


def tier_badge(tier):
    t = tier.upper()
    cls = {
        "S+": "badge-splus",
        "S": "badge-s",
        "A+": "badge-aplus",
        "A": "badge-a",
        "B+": "badge-b",
        "B": "badge-b",
        "C": "badge-c",
    }.get(t, "badge-b")
    return f'<span class="badge {cls}">{escape(tier)}</span>'


def toc_bar(items):
    links = "".join(f'<a href="#{escape(anchor)}">{escape(label)}</a>' for anchor, label in items)
    return f'<nav class="toc-bar" aria-label="On this page">{links}</nav>'


def faq_section(faqs):
    items_html = []
    for q, a, href, lbl in faqs:
        link_html = (
            f'<nav class="faq-link" aria-label="Related guide"><a href="{escape(href)}">{escape(lbl)} &rarr;</a></nav>'
            if href and lbl
            else ""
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


def shell(
    route,
    title,
    desc,
    main_html,
    og_image,
    *,
    fmt="",
    home=False,
    tools=False,
    trust=False,
    error=False,
):
    shared_v = asset_hash("assets/guide-article-layout.css")
    theme_v = asset_hash("assets/mythic-survivors/theme.css")
    hub_v = asset_hash("assets/mythic-survivors/hub.css") if home else ""
    tools_v = asset_hash("assets/mythic-survivors/tools.js") if tools else ""

    cls = "mythic-survivors-theme guide-layout " + ("mythic-survivors-hub" if home else "mythic-survivors-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    extra_css = f'\n<link rel="stylesheet" href="/assets/mythic-survivors/hub.css?v={hub_v}">' if home else ""
    extra_js = f'\n<script defer src="/assets/mythic-survivors/tools.js?v={tools_v}"></script>' if tools else ""
    robots = '<meta name="robots" content="noindex, follow">' if error else '<meta name="robots" content="index, follow">'
    ad_tag = "" if (trust or error) else f"\n{AD}"
    og_url = f"{SITE}{BASE}" if error else f"{SITE}{route}"

    html = (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"<title>{escape(title)}</title>\n"
        f'<meta name="description" content="{escape(desc, quote=True)}">\n'
        f"{robots}\n"
        f'<link rel="canonical" href="{og_url}">\n'
        f'<meta property="og:type" content="{"website" if home else "article"}">\n'
        f'<meta property="og:title" content="{escape(title, quote=True)}">\n'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">\n'
        f'<meta property="og:url" content="{og_url}">\n'
        f'<meta property="og:image" content="{SITE}{og_image}">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        '<link rel="icon" href="/assets/mythic-survivors/favicon.ico" sizes="any">\n'
        '<link rel="icon" href="/assets/mythic-survivors/logo.svg" type="image/svg+xml">\n'
        '<link rel="icon" href="/assets/mythic-survivors/favicon-32.png" type="image/png" sizes="32x32">\n'
        '<link rel="apple-touch-icon" href="/assets/mythic-survivors/apple-touch-icon.png">\n'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={shared_v}">\n'
        f'<link rel="stylesheet" href="/assets/mythic-survivors/theme.css?v={theme_v}">'
        f"{extra_css}{extra_js}{ad_tag}\n"
        "</head>\n"
        f'<body class="{cls}"{fmt_attr}>\n'
        '<a class="skip-link" href="#main-content">Skip to main content</a>\n'
        '<header class="site-header">\n'
        '  <div class="header-inner">\n'
        f'    <a class="brand" href="{BASE}">\n'
        '      <img src="/assets/mythic-survivors/logo.svg" width="36" height="36" alt="">\n'
        '      <span class="brand-text"><span class="brand-name">Mythic Survivors</span><span class="brand-sub">Pixery Store &amp; Wiki v1.1.6 Guide</span></span>\n'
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


def discovery_summary(data, st):
    n_active = len(st["active"])
    n_cls = len(data["classes"])
    n_weap = len(data["weapons"])
    status_date = st["as_of_date"]
    if n_active == 0:
        code_part = f"0 active gift codes on record as of {status_date}"
    else:
        disp = f" ({st['disputed_count']} creator-shared, verify in-game)" if st["disputed_count"] else ""
        code_part = f"{n_active} tracked gift code{'' if n_active == 1 else 's'}{disp}"
    return (
        f"Pixery v{data['wiki_version']} guide hub covering all {n_cls} classes, {n_weap} weapons, "
        f"runes & Forge Lv.1-{len(data['forge_levels'])}, and {code_part}."
    )


def build_home(data, pages_cfg, st, skills=None):
    if skills is None:
        skills = load_skills()
    n_cls = len(data["classes"])
    n_weap = len(data["weapons"])
    n_sets = len(data["armor_sets"])
    n_runes = len(data["runes"])
    n_forge = len(data["forge_levels"])
    n_active = len(st["active"])
    n_skills = len(skills["normal_abilities"]) + len(skills["class_abilities"]) + len(skills["passive_abilities"])
    n_ults = len(skills["ultimates"])

    # Dedicated class build URLs (4 dedicated guides + 2 base guides on /best-class/)
    class_href_map = {
        "ranger": f"{BASE}archer-build/",
        "arcanist": f"{BASE}mage-build/",
        "reaver": f"{BASE}reaver-build/",
        "druid": f"{BASE}druid-build/",
        "warlord": f"{BASE}best-class/#warlord",
        "vanguard": f"{BASE}best-class/#vanguard",
    }

    # Core Entry Cards from manifest (all 12 indexable content pages reachable from hub)
    card_pages = sorted([p for p in pages_cfg["pages"] if p.get("card")], key=lambda x: x["card"])
    cards_html = []
    for idx, p in enumerate(card_pages):
        href = f"{BASE}{p['slug']}/"
        compact = " is-compact" if idx >= 2 else ""
        title_label = p["short"]
        if p["slug"] == "codes":
            title_label = f"Gift Codes ({n_active} Tracked)" if n_active else "Gift Codes (0 Active)"
        elif p["slug"] == "tier-list":
            title_label = f"Tier List ({n_cls} Classes & {n_weap} Weapons)"
        elif p["slug"] == "skills-tier-list":
            title_label = f"Skill Tier List ({n_skills} Skills & {n_ults} Ults)"
        elif p["slug"] == "best-class":
            title_label = f"Best Class & {n_cls} Builds"
        elif p["slug"] == "runes-forge":
            title_label = f"Runes & Forge ({n_runes} Runes / Lv.{n_forge})"
        cards_html.append(
            f'<a class="ms-entry-card{compact}" href="{href}">'
            f'{img_tag(p["thumb"], "", eager=(idx < 2), cls="ms-entry-thumb")}'
            f'<span class="ms-entry-body"><strong>{escape(title_label)}</strong>'
            f'<p>{escape(p["card_desc"])}</p></span></a>'
        )

    # Roster strip inside Hero right panel
    roster_chips = "".join(
        f'<a class="ms-roster-chip" href="{class_href_map.get(c["id"], BASE + "best-class/#" + c["id"])}">'
        f'{img_tag(c["icon"], "", eager=True)}'
        f'<span>{escape(c["name"])}</span></a>'
        for c in data["classes"]
    )

    status_date = st["as_of_date"]
    if n_active == 0:
        code_teaser_html = (
            f'<a class="ms-code-teaser" href="{BASE}codes/">'
            f'<span><strong>0 active gift codes on record as of {escape(status_date)}</strong> &middot; Use official redeem portal</span>'
            '<span>Check &rarr;</span></a>'
        )
    else:
        latest = st["latest_code"]
        code_teaser_html = (
            f'<a class="ms-code-teaser" href="{BASE}codes/">'
            f'<span><strong>{n_active} tracked gift code{"" if n_active == 1 else "s"}</strong> (latest: <code>{escape(latest)}</code> &middot; verify in-game)</span>'
            '<span>Redeem &rarr;</span></a>'
        )

    # Quick Finder panels
    finder_classes = "".join(
        f'<div class="ms-finder-item"><strong>{escape(c["name"])} &middot; {escape(c["tier_overall"])}-Tier</strong>'
        f'<p>{escape(c["role"])}. Mastery: {escape(c["mastery_100"])}</p>'
        f'<a href="{class_href_map.get(c["id"], BASE + "best-class/#" + c["id"])}">Build &amp; Talents &rarr;</a></div>'
        for c in data["classes"]
    )
    top_weapons = [w for w in data["weapons"] if w["tier"] == "S+"]
    finder_weapons = "".join(
        f'<div class="ms-finder-item"><strong>{escape(w["name"])} ({escape(w["class"])})</strong>'
        f'<p>{escape(w["grade"])} &middot; {escape(w["source"])}</p>'
        f'<a href="{BASE}tier-list/?class={escape(w["class"])}#weapon-table">Filter {escape(w["class"])} &rarr;</a></div>'
        for w in top_weapons
    )
    finder_runes = "".join(
        f'<div class="ms-finder-item"><strong>{escape(g["chapter"])}</strong>'
        f'<p>Needs {g["required"]} Exalted Rune{"" if g["required"] == 1 else "s"} ({escape(g["bonus_outside_arena"])})</p>'
        f'<a href="{BASE}runes-forge/#exalted-runes">Exalted Rune Plan &rarr;</a></div>'
        for g in data["exalted_gates"]
    ) + (
        f'<div class="ms-finder-item"><strong>Forge Level {n_forge}</strong>'
        f'<p>605 Embers/craft &middot; 2% bonus Exalted roll &middot; 4% Divine craft chance</p>'
        f'<a href="{BASE}runes-forge/#forge-table">Full Lv.1-{n_forge} Table &rarr;</a></div>'
        f'<div class="ms-finder-item"><strong>Rune Socket Cap</strong>'
        f'<p>8 gear sockets + 1 shared skin socket; max 3 identical runes per set</p>'
        f'<a href="{BASE}runes-forge/#rune-lookup">{n_runes}-Rune Lookup &rarr;</a></div>'
    )
    finder_unlocks = "".join(
        f'<div class="ms-finder-item"><strong>{escape(u["chapter"])}</strong>'
        f'<p>{escape(u["unlocks"])}</p>'
        f'<a href="#chapter-unlocks">Full Unlock Schedule &rarr;</a></div>'
        for u in data["unlocks"][:6]
    )

    updates_html = "".join(
        f'<article class="ms-update-card"><div class="ms-update-meta"><span class="ver-pill">{escape(u["version"])}</span><span>{escape(u["date"])}</span></div>'
        f'<h3>{escape(f"Full {n_skills} Abilities, {n_ults} Ultimates & {n_cls} Class Builds Verified" if idx == 1 else u["title"])}</h3><p>{escape(u["summary"])}</p>'
        f'<a href="{escape(u["href"])}">Open guide &rarr;</a></article>'
        for idx, u in enumerate(data["latest_updates"])
    )

    unlock_rows = "".join(
        f'<tr><td><strong>{escape(u["chapter"])}</strong></td><td>{escape(u["unlocks"])}</td></tr>'
        for u in data["unlocks"]
    )

    faqs = [
        (
            "What is the best starting class in Mythic Survivors?",
            "Start with Warlord (Greatsword) for Chapters 1-35 because all melee classes receive 30% less damage outside Arena and Guild Wars and Warlord gains built-in Life Steal. Once Class Trail opens after Chapter 10, unlock Reaver or Druid at 45,000 points for late-game Talent Trees.",
            f"{BASE}best-class/",
            "Read the Best Class & 6 Builds guide",
        ),
        (
            "Which classes are Archer and Mage in Mythic Survivors?",
            "Archer is the Ranger class (activated by equipping any Bow), and Mage is the Arcanist class (activated by equipping any Staff, with Druid as the Chapter 10+ advanced ranged caster). Both Ranger and Arcanist unlock exclusive +1 Extra Target and +1 Extra Ricochet passive evolutions in Campaign.",
            f"{BASE}archer-build/",
            "Open the Archer (Ranger) & Mage (Arcanist) build guides",
        ),
        (
            "Where do you redeem Mythic Survivors gift codes?",
            f"Copy your Player ID from your in-game Avatar -> Player Info menu, then enter your ID and code on Pixery's official portal at redeem.mythicsurvivors.games. Rewards arrive in your in-game mailbox. As of {status_date}, {n_active} tracked code{'' if n_active == 1 else 's'} {'is' if n_active == 1 else 'are'} listed for verification.",
            f"{BASE}codes/",
            "Check Gift Codes & Redeem steps",
        ),
        (
            "Is there a Mythic Survivors 2 game or separate codes list?",
            "No. Pixery has only released one Mythic Survivors app (Android com.pixery.mythicsurvivors / iOS id6775568333). Searches for 'Mythic Survivors 2 codes' come from video titles advertising '2 Free Gift Codes', not a sequel.",
            f"{BASE}codes/#not-sequel",
            "See the gift code entity check",
        ),
        (
            "How do you switch classes without losing class levels?",
            "Equipping any weapon immediately switches your active class. To move levels between two base classes (Warlord, Vanguard, Ranger, Arcanist), use Transfer Class with a Transfer Class Tome or gems when the source class is Level 10 or higher; gems spent on Hyper Talents are refunded.",
            f"{BASE}best-class/#transfer-class",
            "Read Transfer Class rules",
        ),
        (
            "When do Exalted Runes unlock and why are they mandatory?",
            "Exalted Runes start rolling from Forge crafts after you clear Chapter 35 and drop from salvaging Exalted Divine gear (100%) or True Divine gear (25%). You must socket 1 Exalted Rune for Chapter 40, 2 for Chapter 41, 4 for Chapter 42, and 6 for Chapters 43-45.",
            f"{BASE}runes-forge/#exalted-runes",
            "Open the Runes & Forge calculator",
        ),
    ]

    main_html = (
        '<section class="ms-hero-band">\n'
        f'  {img_tag("/assets/mythic-survivors/promo/hero-main-1280.webp", "Mythic Survivors hero with blue cape and glowing sword overlooking an autumn labyrinth and golden rune rift portal", eager=True, cls="ms-hero-bg")}\n'
        '  <div class="ms-hero-inner">\n'
        "    <div>\n"
        '      <span class="ms-hero-kicker">Unofficial Fan Database &middot; Pixery Mobile Roguelite</span>\n'
        "      <h1>Mythic Survivors Guide &amp; Wiki (v1.1.6)</h1>\n"
        f'      <p class="ms-hero-lead">Verified Pixery v{escape(data["wiki_version"])} guides for all {n_cls} classes (Archer, Mage, Reaver &amp; Druid builds), {n_weap} weapons, {n_skills} abilities &amp; {n_ults} ultimates, {n_sets} armor sets, {n_runes} runes, Forge Lv.1-{n_forge} odds, and gift code redemption.</p>\n'
        '      <div class="ms-status-strip">\n'
        f'        <span>Store v{escape(data["store_version"])} (Ascension)</span>\n'
        f'        <span>Wiki v{escape(data["wiki_version"])} Data</span>\n'
        f'        <span>{n_cls} Classes &middot; {n_weap} Weapons &middot; {n_skills} Skills</span>\n'
        f'        <span>Codes Checked {escape(st["updated"])}</span>\n'
        "      </div>\n"
        '      <div class="ms-hero-actions">\n'
        f'        <a class="btn-primary" href="{BASE}codes/">Gift Codes &amp; Redeem</a>\n'
        f'        <a class="btn-secondary" href="{BASE}tier-list/">All {n_weap} Weapons Tier List</a>\n'
        "      </div>\n"
        "    </div>\n"
        '    <aside class="ms-snapshot-panel ms-preview" aria-label="All Mythic Survivors classes and code status">\n'
        f'      <p class="ms-snapshot-title">Jump to Any Class Build ({n_cls} Classes)</p>\n'
        f'      <div class="ms-roster-mini">{roster_chips}</div>\n'
        f'      {code_teaser_html}\n'
        "    </aside>\n"
        "  </div>\n"
        "</section>\n"
        '<div class="ms-wrap">\n'
        '  <nav class="ms-quick-jump" aria-label="Quick section jump">\n'
        f'    <a href="#guides">All {len(card_pages)} Guides</a>\n'
        '    <a href="#quick-finder">Quick Finder</a>\n'
        '    <a href="#updates">v1.1.6 Ascension Updates</a>\n'
        '    <a href="#chapter-unlocks">Chapter Unlocks</a>\n'
        '    <a href="#faq">FAQ</a>\n'
        "  </nav>\n"
        '  <section id="guides" data-hub-entries aria-labelledby="guides-h2">\n'
        '    <h2 id="guides-h2">Core Mythic Survivors Guides &amp; Class Builds</h2>\n'
        f'    <div class="ms-entries-grid">{"".join(cards_html)}</div>\n'
        "  </section>\n"
        '  <section id="quick-finder" aria-labelledby="finder-h2">\n'
        '    <h2 id="finder-h2">v1.1.6 Data Quick Finder</h2>\n'
        '    <div class="tool-panel">\n'
        '      <p>Switch tabs to inspect all 6 classes, Ascended S+ weapons, Chapter 40-45 Exalted Rune requirements, or early chapter unlocks.</p>\n'
        '      <div class="chip-row" role="group" aria-label="Quick finder tabs">\n'
        f'        <button type="button" class="chip-btn is-active" data-ms-tab="classes" aria-pressed="true">All {n_cls} Classes</button>\n'
        f'        <button type="button" class="chip-btn" data-ms-tab="weapons" aria-pressed="false">Ascended Weapons ({len(top_weapons)})</button>\n'
        '        <button type="button" class="chip-btn" data-ms-tab="runes" aria-pressed="false">Exalted Runes &amp; Forge</button>\n'
        '        <button type="button" class="chip-btn" data-ms-tab="unlocks" aria-pressed="false">Chapter Unlocks</button>\n'
        "      </div>\n"
        f'      <div class="ms-finder-grid" data-ms-panel="classes">{finder_classes}</div>\n'
        f'      <div class="ms-finder-grid" data-ms-panel="weapons" hidden>{finder_weapons}</div>\n'
        f'      <div class="ms-finder-grid" data-ms-panel="runes" hidden>{finder_runes}</div>\n'
        f'      <div class="ms-finder-grid" data-ms-panel="unlocks" hidden>{finder_unlocks}</div>\n'
        "    </div>\n"
        "  </section>\n"
        '  <section id="updates" aria-labelledby="updates-h2">\n'
        '    <h2 id="updates-h2">Latest Mythic Survivors Updates</h2>\n'
        f'    <div class="ms-updates-grid">{updates_html}</div>\n'
        "  </section>\n"
        '  <section id="chapter-unlocks" aria-labelledby="unlocks-h2">\n'
        '    <h2 id="unlocks-h2">Chapter Unlock Roadmap &amp; Progression Rules</h2>\n'
        '    <div class="prose-col"><p>Clearing campaign chapters unlocks almost every system in Mythic Survivors. From Chapter 3 onward, each chapter also requires matching Eternal Tower floors; from Chapter 15, quest, login, Battle Pass, and leaderboard gold (+4%) and gem (+2%) rewards scale upward with every chapter cleared. Equipment slot upgrades stay on the slot when you swap gear, so push gear merges to Divine first and run Forge upgrades continuously from Chapter 9.</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Milestone</th><th>Unlocked Systems &amp; Progression Rules</th></tr></thead>'
        f'<tbody>{unlock_rows}</tbody></table></div>\n'
        "  </section>\n"
        f"  {faq_section(faqs)}\n"
        "</div>\n"
    )

    title = "Mythic Survivors Guide & Wiki: Codes, Tier List & Builds"
    desc = (
        f"Mythic Survivors v{data['wiki_version']} hub: {n_cls} classes, {n_weap} weapons tier list, "
        f"{n_runes} runes & Forge Lv.{n_forge}, evolutions, and gift code redemption."
    )
    html = shell(
        BASE,
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        fmt="hub",
        home=True,
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_codes(data, st):
    n_active = len(st["active"])
    n_expired = len(st["expired"])
    n_disp = st["disputed_count"]
    n_creator = st["creator_count"]
    n_official = st["official_count"]
    upd = st["updated"]
    status_date = st["as_of_date"]

    review_banner = (
        f'<div class="notice-box"><strong>Manual verification due:</strong> This code list passed its {escape(st["review_by"])} review window. Confirm availability directly on the official portal below before claiming.</div>'
        if st["needs_review"]
        else ""
    )

    if n_active == 0:
        answer_html = (
            f"<p><strong>0 active codes on record as of {escape(status_date)}.</strong> No active promotional gift codes are on record for Pixery's Mythic Survivors right now. "
            f"When Pixery drops event or creator codes, claim them with your Player ID at {external(st['portal_url'], 'redeem.mythicsurvivors.games')}.</p>"
        )
        desc = f"0 active Mythic Survivors gift codes on record as of {status_date}. Official redeem.mythicsurvivors.games portal steps, Player ID guide, and fake code checks."
        table_html = (
            '<div class="notice-box"><strong>No active promotional gift codes are on record</strong> as of '
            f'{escape(status_date)}. Watch Pixery\'s official Discord announcements and update notices for new drops.</div>'
            '<div class="table-wrap"><table><thead><tr><th>Status</th><th>Official Redeem Portal</th><th>Checked Date</th><th>Next Review</th></tr></thead>'
            f'<tbody><tr><td><strong>0 active codes on record</strong></td><td><code>redeem.mythicsurvivors.games</code></td><td>{escape(status_date)}</td><td>{escape(st["review_by"] or "Next patch")}</td></tr></tbody></table></div>'
        )
        faq_active_answer = (
            f"There are 0 active gift codes on record as of {status_date}. Pixery does not keep permanent starter codes online; check official Discord announcements for limited drops."
        )
    else:
        disp_note = f" ({n_disp} creator-shared; verify in-game)" if n_disp else ""
        answer_html = (
            f"<p><strong>{n_active} tracked code{'' if n_active == 1 else 's'}{escape(disp_note)} as of {escape(status_date)}.</strong> "
            f"Pixery distributes Mythic Survivors gift codes sparingly through creator promotions and seasonal events rather than permanent global lists. "
            f"Redeem any code with your Player ID at the official portal ({external(st['portal_url'], 'redeem.mythicsurvivors.games')}) and claim rewards from your in-game mailbox.</p>"
        )
        desc = f"Mythic Survivors gift codes ({status_date}): {n_active} tracked code{'' if n_active == 1 else 's'}, official redeem.mythicsurvivors.games steps, Player ID guide, and fake code checks."
        if n_official > 0 and n_creator > 0:
            faq_active_answer = (
                f"As of {status_date}, {n_active} codes are tracked ({n_official} event/official code{'' if n_official == 1 else 's'} and {n_creator} creator-shared code{'' if n_creator == 1 else 's'}; latest: {st['latest_code']}). "
                "Creator codes lack official expiry timestamps and community notes cite a Chapter 5 claim threshold, so verify availability on redeem.mythicsurvivors.games."
            )
        elif n_creator == n_active:
            faq_active_answer = (
                f"As of {status_date}, {n_active} creator-shared code{'' if n_active == 1 else 's'} ({st['latest_code']}) {'is' if n_active == 1 else 'are'} tracked for Mythic Survivors. "
                "Because Pixery does not publish official expiry timestamps for creator codes and community notes cite a Chapter 5 claim threshold, verify availability directly on redeem.mythicsurvivors.games."
            )
        else:
            faq_active_answer = (
                f"As of {status_date}, {n_active} event/promotional code{'' if n_active == 1 else 's'} (latest: {st['latest_code']}) {'is' if n_active == 1 else 'are'} tracked for Mythic Survivors. Claim each code once per account on redeem.mythicsurvivors.games."
            )
        rows = []
        for c in st["active"]:
            status_lbl = '<span class="badge badge-warn">Verify in-game</span>' if c.get("disputed") else '<span class="badge badge-ok">Tracked</span>'
            exp_lbl = escape(c["expires_at"]) if c.get("expires_at") else "No official expiry posted"
            rows.append(
                f'<tr><td><span class="code-pill">{escape(c["code"])}</span></td>'
                f'<td>{status_lbl}</td>'
                f'<td>{escape(c["reward"])}</td>'
                f'<td>{exp_lbl}</td>'
                f'<td><button type="button" class="copy-btn" data-copy-code="{escape(c["code"])}">Copy</button></td></tr>'
            )
        table_html = (
            '<div class="table-wrap"><table><thead><tr><th>Code</th><th>Status</th><th>Reported Reward &amp; Condition</th><th>Expiry Window</th><th>Action</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            '<p id="copy-status" class="muted-note" aria-live="polite"></p>'
        )

    expired_html = ""
    if n_expired > 0:
        erows = "".join(
            f'<tr><td><code>{escape(c["code"])}</code></td><td>{escape(c["reward"])}</td><td>Observed Expired ({escape(c.get("expires_at") or "Ended")})</td></tr>'
            for c in st["expired"]
        )
        expired_html = (
            '<section id="expired-codes"><h2>Expired Mythic Survivors Codes</h2>'
            '<div class="table-wrap"><table><thead><tr><th>Code</th><th>Past Reward</th><th>Status</th></tr></thead>'
            f'<tbody>{erows}</tbody></table></div></section>'
        )

    faqs = [
        (
            "Are there active Mythic Survivors gift codes right now?",
            faq_active_answer,
            "",
            "",
        ),
        (
            "How do I find my Player ID to redeem a Mythic Survivors code?",
            "Launch Mythic Survivors, tap your Avatar icon in the top-left corner to open Player Info, and tap the Copy button next to your Player ID. Paste that exact ID into redeem.mythicsurvivors.games alongside the gift code.",
            "",
            "",
        ),
        (
            "Why do codes like MH7777 or MH8888 fail in Mythic Survivors?",
            "Codes such as MH7777, MH8888, and EXTRA10 belong to a completely different idle RPG called Mythic Heroes, not Pixery's Mythic Survivors. Always verify the game name and developer (Pixery) before entering a code.",
            f"{BASE}download-mod/",
            "Check Mythic Survivors store identity",
        ),
        (
            "Are there separate Mythic Survivors 2 codes?",
            "No. There is no Mythic Survivors 2 sequel on iOS, Android, or Steam. Searches for 'Mythic Survivors 2 codes' stem from YouTube videos titled 'Mythic Survivors 2 Free Gift Codes' referring to two promo codes for the original Pixery game.",
            "",
            "",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Gift Codes</p>\n'
        '    <h1>Mythic Survivors Gift Codes &amp; Official Redeem Guide (2026)</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(upd)} &middot; Patch {escape(st["patch"])}</p>\n'
        "  </header>\n"
        f'  <div class="answer">{answer_html}</div>\n'
        f'  {review_banner}\n'
        f'  <div id="active-codes">{table_html}</div>\n'
        f'  {toc_bar([("active-codes", "Tracked Codes"), ("how-to-redeem", "How to Redeem"), ("not-sequel", "Avoid Fake & \'2 Codes\'"), ("free-gems", "Guaranteed Free Gems"), ("faq", "FAQ")])}\n'
        '  <section id="portal-box">\n'
        '    <h2>Official Redemption Portal &amp; Code Status</h2>\n'
        '    <div class="code-banner">\n'
        '      <div><strong>Official Redemption Portal:</strong> Pixery processes all gift codes on the web portal (one claim per player account).</div>\n'
        f'      <div>{external(st["portal_url"], "Open redeem.mythicsurvivors.games")}</div>\n'
        "    </div>\n"
        "  </section>\n"
        f"  {expired_html}\n"
        '  <section id="how-to-redeem">\n'
        '    <h2>How to Redeem Gift Codes Step by Step</h2>\n'
        f'    {shot_figure("/assets/mythic-survivors/promo/mode-tower-960.webp", "Mythic Survivors Eternal Tower floating arena stages above the clouds", eager=True)}\n'
        '    <div class="prose-col"><ol>\n'
        '      <li>Open <strong>Mythic Survivors</strong> (Pixery) on Android or iOS.</li>\n'
        '      <li>Tap your <strong>Avatar</strong> icon to open the <strong>Player Info</strong> screen.</li>\n'
        '      <li>Tap the <strong>Copy</strong> icon next to your <strong>Player ID</strong>.</li>\n'
        '      <li>Open the official portal (<code>redeem.mythicsurvivors.games</code>), paste your Player ID, enter the gift code in exact uppercase, and submit.</li>\n'
        '      <li>Return to the game and open your <strong>in-game mailbox</strong> to collect the reward. Each code can only be redeemed once per account.</li>\n'
        '    </ol></div>\n'
        "  </section>\n"
        '  <section id="not-sequel">\n'
        '    <h2>Why Most Listed Codes Fail (&ldquo;Mythic Survivors 2&rdquo; &amp; Wrong-Game Mix-Ups)</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>No &ldquo;Mythic Survivors 2&rdquo; Sequel Exists</h3><p>Searches for <code>mythic survivors 2 codes</code> trace back to popular YouTube videos titled <em>&ldquo;Mythic Survivors 2 Free Gift Codes&rdquo;</em> (meaning two codes for the first game). Pixery has only released one Mythic Survivors title (Android <code>com.pixery.mythicsurvivors</code> / iOS <code>6775568333</code>).</p></div>\n'
        '      <div class="info-card"><h3>Do Not Use Mythic Heroes or Survivor.io Codes</h3><p>Many generic code sites copy <code>MH7777</code>, <code>MH8888</code>, or <code>EXTRA10</code> into Mythic Survivors pages. Those belong to the idle RPG <em>Mythic Heroes</em> and will always return an invalid code error on Pixery\'s portal.</p></div>\n'
        '    </div>\n'
        '    <div class="prose-col"><p>Community-circulated strings such as <code>ESCAYT</code> lack an official Pixery announcement or verifiable expiry window, so they are not listed as confirmed active codes here. If a newly announced official code fails on the portal, remove leading/trailing spaces on your Player ID, confirm you cleared <strong>Chapter 5</strong> (reported gate for certain creator bundles), and check whether you already redeemed it once on that account.</p></div>\n'
        "  </section>\n"
        '  <section id="free-gems">\n'
        '    <h2>Guaranteed Free Gems &amp; Keys Without Waiting for Codes</h2>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Source</th><th>Free Reward</th><th>Requirement / Reset</th></tr></thead><tbody>\n'
        '      <tr><td><div class="item-cell">' + img_tag("/assets/mythic-survivors/art/hero-new-player.webp", "", cls="item-icon") + '<strong>Friend Gifts</strong></div></td><td>Up to 100 Gems/day (20 Gems &times; 5 gifts received)</td><td>Add active friends; send 10 gifts daily</td></tr>\n'
        '      <tr><td><div class="item-cell">' + img_tag("/assets/mythic-survivors/art/hero-class-trail.webp", "", cls="item-icon") + '<strong>Invite Friends</strong></div></td><td>500 Gems each + Legendary Chest Keys + S-Tier Legendary item</td><td>Unlocks at Chapter 5; friend clears Chapter 10</td></tr>\n'
        '      <tr><td><strong>Class Trail Milestones</strong></td><td>3,500 Gems + 12 Legendary Chest Keys + Celestial Class Weapon</td><td>Chapter 10+; 28-day season dice board (free daily dice)</td></tr>\n'
        '      <tr><td><strong>Chapter Stars &amp; Daily Basics</strong></td><td>One-time star gems + scaled daily/weekly quest gems</td><td>Gem rewards scale +2% per chapter from Chapter 15 onward</td></tr>\n'
        '    </tbody></table></div>\n'
        f'    <p class="prose-col">Ready to invest your free gems and keys? Compare every S-Tier drop in our <a href="{BASE}tier-list/">Mythic Survivors Tier List</a>, follow our <a href="{BASE}beginners-guide/">Beginner &amp; Merging Guide</a>, or pick your main in the <a href="{BASE}best-class/">Best Class guide</a>.</p>\n'
        "  </section>\n"
        f"  {faq_section(faqs)}\n"
        "</article></div>\n"
    )

    title = "Mythic Survivors Gift Codes & Redeem Guide (2026)"
    html = shell(
        f"{BASE}codes/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/mode-tower-960.webp",
        fmt="codes",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_tier_list(data):
    classes = data["classes"]
    weapons = data["weapons"]
    sets = data["armor_sets"]
    n_cls = len(classes)
    n_weap = len(weapons)
    n_sets = len(sets)

    cls_rows = "".join(
        f'<tr><td><div class="item-cell">{img_tag(c["icon"], c["name"] + " class emblem", cls="class-icon-sm")}<div><strong><a href="{BASE}best-class/#{escape(c["id"])}">{escape(c["name"])}</a></strong><div class="muted-note">{escape(c["type"])} &middot; {escape(c["role"])}</div></div></div></td>'
        f'<td>{tier_badge(c["tier_overall"])}</td>'
        f'<td>{tier_badge(c["tier_campaign"])}</td>'
        f'<td>{tier_badge(c["tier_boss"])}</td>'
        f'<td>{tier_badge(c["tier_arena"])}</td>'
        f'<td>{"30% Melee DR (except Arena/Guild Wars)" if c["melee_dr"] else "Ranged (no 30% DR)"}</td>'
        f'<td>{escape(c["mastery_100"])}</td></tr>'
        for c in classes
    )

    weap_alias = {"Ranger": "archer bow", "Arcanist": "mage staff", "Warlord": "greatsword melee", "Vanguard": "sword shield tank", "Reaver": "chain advanced", "Druid": "talismans caster advanced"}
    weap_rows = "".join(
        f'<tr data-class="{escape(w["class"])}" data-grade="{escape(w["grade"])}" data-alias="{escape(weap_alias.get(w["class"], ""))}">'
        f'<td><div class="item-cell">{img_tag(w["icon"], "", cls="item-icon")}<div><strong>{escape(w["name"])}</strong><div class="muted-note">{escape(w["source"])}</div></div></div></td>'
        f'<td>{escape(w["class"])}</td>'
        f'<td>{escape(w["grade"])}</td>'
        f'<td>{tier_badge(w["tier"])}</td>'
        f'<td>{escape(w["legendary"])}</td>'
        f'<td>{escape(w["exalted_divine"])}</td></tr>'
        for w in weapons
    )

    set_rows = "".join(
        f'<tr><td><strong>{escape(s["name"])}</strong></td><td>{tier_badge(s["tier"])}</td>'
        f'<td>{escape(s["b2"])}</td><td>{escape(s["b3"])}</td><td>{escape(s["b5"])}</td><td>{escape(s["best_for"])}</td></tr>'
        for s in sets
    )

    faqs = [
        (
            "What are the S-Tier classes in Mythic Survivors v1.1.6?",
            "Reaver, Druid, and Warlord lead S-Tier overall. Warlord is the top starter for Chapters 1-35 with innate 30% melee reduction and Life Steal; Reaver and Druid take over late game once unlocked via Class Trail (45,000 points) with customizable 36-point Talent Trees. Ranger moves to S-Tier specifically in Boss Battle and Arena.",
            f"{BASE}best-class/",
            "Compare all 6 class builds",
        ),
        (
            "Which weapons are strongest in Mythic Survivors?",
            "Ascended Weapon Chest drops (Versecleaver Katana, Slapstick Mallet, Framebreak Bow, Riftgate Staff, Glitch Chain, and Inkbeast Talismans) sit in S+ Tier thanks to multi-stage proc scaling up to Exalted Divine. Among obtainable S-Tier Challenge weapons, Dreadwyrm Greatsword, Excalibur, Wyrmfrost Bow, Voidcall Staff, Dusk Chain, and Soul Talismans anchor S Tier.",
            "",
            "",
        ),
        (
            "What is the best armor set in Mythic Survivors?",
            "Arcane Seeker (and its Ascended twin Everfrost: +8% Max HP, +5% Damage, +8% Crit Chance) is the best universal DPS 5-piece set. Shadowstalker (and Paradox: +2% Dodge, +15% Attack Speed, +25% Max HP) is best for melee bruisers and high-chapter survival unless you already hit the 2.5x Attack Speed soft cap.",
            f"{BASE}runes-forge/",
            "Check stat caps and rune pairing",
        ),
        (
            "Why do melee classes rank differently in Arena vs Campaign?",
            "In Campaign, Eternal Tower, and standard modes, Warlord, Vanguard, and Reaver receive 30% less damage automatically. Pixery disables that 30% melee damage reduction in Arena and Guild War fights, which elevates ranged classes like Ranger and Druid in PvP.",
            "",
            "",
        ),
    ]

    class_counts = {}
    for w in weapons:
        class_counts[w["class"]] = class_counts.get(w["class"], 0) + 1
    class_filter_opts = f'<option value="all">All {n_cls} Classes</option>' + "".join(
        f'<option value="{escape(c["name"])}">{escape(c["name"])} ({class_counts.get(c["name"], 0)})</option>'
        for c in classes
    )

    s_classes = [c for c in classes if c["tier_overall"] == "S"]
    a_classes = [c for c in classes if c["tier_overall"] in ("A+", "A")]
    splus_weaps = [w for w in weapons if w["tier"] == "S+"]
    tier_grid_html = (
        '<div class="tier-grid" aria-label="v1.1.6 Tier Snapshot">'
        '<div class="tier-slot"><strong>S-Tier Overall Classes</strong><div class="tier-slot-icons">'
        + "".join(f'<span class="item-cell">{img_tag(c["icon"], c["name"] + " S-tier badge", cls="class-icon-sm")}<span>{escape(c["name"])}</span></span>' for c in s_classes)
        + '</div></div>'
        '<div class="tier-slot"><strong>A+ / A Specialist Classes</strong><div class="tier-slot-icons">'
        + "".join(f'<span class="item-cell">{img_tag(c["icon"], c["name"] + " A-tier badge", cls="class-icon-sm")}<span>{escape(c["name"])} ({escape(c["tier_overall"])})</span></span>' for c in a_classes)
        + '</div></div>'
        f'<div class="tier-slot"><strong>S+ Ascended Weapons ({len(splus_weaps)})</strong><div class="tier-slot-icons">'
        + "".join(f'<span class="item-cell">{img_tag(w["icon"], w["name"] + " S+ icon", cls="item-icon")}<span>{escape(w["name"])}</span></span>' for w in splus_weaps[:3])
        + '</div></div></div>'
    )

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Tier List (v1.1.6)</p>\n'
        f'    <h1>Mythic Survivors Tier List: All {n_cls} Classes, {n_weap} Weapons &amp; {n_sets} Sets</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Top picks for v1.1.6:</strong> <strong>Reaver</strong>, <strong>Druid</strong>, and <strong>Warlord</strong> hold S-Tier overall, while <strong>Ranger</strong> reaches S-Tier in Boss Battle and Arena (where melee loses its 30% damage reduction). Pair <strong>Ascended / S-Tier</strong> weapons with <strong>Arcane Seeker / Everfrost</strong> or <strong>Shadowstalker / Paradox</strong> armor sets.</p></div>\n'
        f'  {tier_grid_html}\n'
        '  <section id="class-tier">\n'
        f'    <h2>Class Tier List by Mode (All {n_cls} Classes)</h2>\n'
        f'    {toc_bar([("class-tier", f"Class Tier List ({n_cls})"), ("weapon-table", f"All {n_weap} Weapons Filter"), ("armor-sets", f"Armor Sets ({n_sets})"), ("mode-shifts", "Why Rankings Shift"), ("faq", "FAQ")])}\n'
        f'    {shot_figure("/assets/mythic-survivors/promo/cta-battle-1280.webp", "Mythic Survivors Ranger, Warlord, and Arcanist squad fighting an ice dragon boss in a winter fortress", eager=True)}\n'
        '    <p class="prose-col">Every class levels to 100 and unlocks a permanent global <strong>Class Mastery</strong>. Rank priority combines campaign push stability, Boss Battle DPS (where DoT deals only 5% damage), and Arena/Guild Wars (where melee loses its innate 30% reduction).</p>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Class</th><th>Overall</th><th>Campaign</th><th>Boss Battle</th><th>Arena</th><th>Survivability Rule</th><th>Lv.100 Global Mastery</th></tr></thead>'
        f'<tbody>{cls_rows}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="weapon-table">\n'
        f'    <h2>All {n_weap} Weapons Tier List &amp; Filterable Database</h2>\n'
        '    <p class="prose-col">All S-Tier and Ascended weapons share Rare <strong>+40% Damage</strong> and Epic <strong>+60% Damage</strong> before scaling their signature procs through Exalted Divine. Standard chapter weapons cap out at generic True Divine (+5% Final Damage) and Exalted Divine (+5% Final Max HP) passives.</p>\n'
        '    <div class="tool-panel">\n'
        '      <div class="filter-controls">\n'
        f'        <label>Class <select id="filter-weapon-class">{class_filter_opts}</select></label>\n'
        '        <label>Weapon Grade <select id="filter-weapon-grade"><option value="all">All Grades</option><option value="Ascended">Ascended (S+)</option><option value="S-Tier">S-Tier Challenge / Event</option><option value="Standard">Standard Drops</option></select></label>\n'
        '        <label>Search Weapon / Effect <input type="search" id="filter-weapon-search" placeholder="e.g. Excalibur, archer, mage, wyrm..."></label>\n'
        '      </div>\n'
        f'      <p id="weapon-filter-count" class="muted-note">Showing {n_weap} of {n_weap} weapons</p>\n'
        '      <div class="table-wrap"><table id="weapon-tier-table"><thead><tr><th>Weapon &amp; Source</th><th>Class</th><th>Grade</th><th>Tier</th><th>Legendary Effect</th><th>Exalted Divine Peak</th></tr></thead>'
        f'<tbody>{weap_rows}</tbody></table></div>\n'
        "    </div>\n"
        "  </section>\n"
        '  <section id="armor-sets">\n'
        f'    <h2>Armor Set Tier List (All {n_sets} Sets)</h2>\n'
        '    <p class="prose-col">Equipping 2, 3, or 5 pieces from the same armor set activates tiered bonuses. Everfrost mirrors Arcane Seeker and Paradox mirrors Shadowstalker as Ascended Armor Chest sets.</p>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Armor Set</th><th>Tier</th><th>2-Piece Bonus</th><th>3-Piece Bonus</th><th>5-Piece Bonus</th><th>Best Use</th></tr></thead>'
        f'<tbody>{set_rows}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="mode-shifts">\n'
        '    <h2>Three Rules That Shift Real In-Game Performance</h2>\n'
        '    <div class="card-grid-3">\n'
        '      <div class="info-card"><h3>1. Slot Upgrades Stay Permanent</h3><p>Equipment upgrade levels belong to the slot, not the item. Swap into a higher-tier S-Tier or Ascended weapon immediately once its rank cap catches up.</p></div>\n'
        '      <div class="info-card"><h3>2. Bosses Resist 95% of DoT</h3><p>Damage-over-time ticks deal only <strong>5% damage to bosses</strong> (35% to Paragons). Prioritize direct-hit S-Tier weapons and Crit/Final Damage runes for Boss Battle.</p></div>\n'
        '      <div class="info-card"><h3>3. Respect Stat Caps</h3><p>Dodge caps at <strong>50%</strong>, Crit Chance at <strong>100%</strong>, Move Speed at <strong>+100%</strong>, and Attack Speed past <strong>2.5&times;</strong> counts at only 25%. Switch sets once capped.</p></div>\n'
        '    </div>\n'
        f'    <p class="prose-col">After Ascension (v1.1.6), S-Tier signature weapons and Ascended S weapons can ascend at Exalted Divine for <strong>30,000 Starshards</strong> (+50% base Damage, HP, and Armor). Continue to our <a href="{BASE}skills-tier-list/">Skill Tier List (37 abilities &amp; 34 ultimates)</a>, <a href="{BASE}archer-build/">Archer (Ranger) Build</a>, <a href="{BASE}mage-build/">Mage (Arcanist) Build</a>, or <a href="{BASE}best-class/">Best Class guide</a>.</p>\n'
        "  </section>\n"
        f"  {faq_section(faqs)}\n"
        "</article></div>\n"
    )

    title = f"Mythic Survivors Tier List: {n_cls} Classes & {n_weap} Weapons"
    desc = (
        f"Mythic Survivors v{data['wiki_version']} tier list ranking all {n_cls} classes, {n_weap} weapons "
        f"(Ascended & S-Tier), and {n_sets} armor sets with live class filters."
    )
    html = shell(
        f"{BASE}tier-list/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/cta-battle-1280.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_best_class(data):
    classes = data["classes"]
    n_cls = len(classes)

    options_html = "".join(
        f'<option value="{escape(c["id"])}">{escape(c["name"])} ({escape(c["type"])})</option>'
        for c in classes
    )
    options_b = options_html.replace('value="druid">', 'value="druid" selected>')

    class_guide_links = {
        "ranger": (f"{BASE}archer-build/", "Full Archer / Ranger Build (all 7 bows, 22 talents & skills)"),
        "arcanist": (f"{BASE}mage-build/", "Full Mage / Arcanist Build (all 7 staves, 22 talents & AoE skills)"),
        "reaver": (f"{BASE}reaver-build/", "Full Reaver 36-Point Talent Tree Build (Campaign & Boss presets)"),
        "druid": (f"{BASE}druid-build/", "Full Druid 36-Point Talent Tree Build (Survival & Twin Maw presets)"),
    }
    class_cards = []
    for c in classes:
        t_list = "".join(f"<li>{escape(t)}</li>" for t in c["key_talents"])
        w_icons = []
        by_wname = {w["name"]: w for w in data["weapons"]}
        for wn in c["signature_weapons"]:
            wobj = by_wname.get(wn)
            if wobj:
                w_icons.append(
                    f'<span class="item-cell">{img_tag(wobj["icon"], "", cls="item-icon")}<strong>{escape(wobj["name"])}</strong> ({escape(wobj["tier"])})</span>'
                )
        deep_link = ""
        if c["id"] in class_guide_links:
            ghref, glbl = class_guide_links[c["id"]]
            deep_link = f'<p><a class="btn-secondary" href="{ghref}">{escape(glbl)} &rarr;</a></p>'
        alias_tag = " &middot; Alias: Archer" if c["id"] == "ranger" else (" &middot; Alias: Mage" if c["id"] == "arcanist" else "")
        class_cards.append(
            f'<article class="info-card" id="{escape(c["id"])}">'
            f'<div class="compare-head">{img_tag(c["icon"], "", cls="class-icon-sm")}<div>'
            f'<h3>{escape(c["name"])} {tier_badge(c["tier_overall"])}</h3>'
            f'<div class="muted-note">{escape(c["type"])} &middot; {escape(c["role"])}{alias_tag}</div></div></div>'
            f'<p>{escape(c["verdict"])}</p>'
            f'<p><strong>Unlock:</strong> {escape(c["unlock"])}<br>'
            f'<strong>Lv.100 Global Mastery:</strong> {escape(c["mastery_100"])}<br>'
            f'<strong>Best Armor Sets:</strong> {escape(" / ".join(c["best_armor_sets"]))}<br>'
            f'<strong>Stat Scaling:</strong> {escape(c["base_stat_source"])}</p>'
            f'<p><strong>Core Talents / Build Path:</strong></p><ul>{t_list}</ul>'
            f'<p><strong>Recommended Weapons:</strong></p><div class="chip-row">{"".join(w_icons)}</div>'
            f'{deep_link}'
            "</article>"
        )

    mastery_sorted = sorted(classes, key=lambda x: (x["mastery_priority"], x["name"]))
    mastery_rows = "".join(
        f'<tr><td>#{idx}</td><td><strong>{escape(c["name"])}</strong></td><td>{escape(c["mastery_100"])}</td><td>{escape(c["best_for"])}</td></tr>'
        for idx, c in enumerate(mastery_sorted, 1)
    )

    classes_json = json.dumps(classes, ensure_ascii=False).replace("<", "\\u003c")

    faqs = [
        (
            "Which class is best for beginners in Mythic Survivors?",
            "Warlord (Greatsword) is the best starter class from Chapter 1 through Chapter 35. It receives 30% less damage everywhere except Arena and Guild Wars, rotates built-in Life Steal and Armor stats, and unlocks the high-value +20% execute damage Mastery at Level 100.",
            "",
            "",
        ),
        (
            "Should I unlock Reaver or Druid first on Class Trail?",
            "Pick Reaver first if you want safer melee crowd control (30% melee damage reduction + Iron Whirl/Chain Prison + +15% global Crit Damage Mastery). Pick Druid first if you prefer ranged kiting and Boss Battle scaling via Twin Maw plus Fairy Ward's 40% HP invulnerability net.",
            "",
            "",
        ),
        (
            "How do you change or transfer classes in Mythic Survivors?",
            "Simply equip a weapon of another type (Bow = Ranger, Staff = Arcanist, 1H Sword = Vanguard, 2H Greatsword = Warlord, Chain = Reaver, Talismans = Druid) to play that class. To swap levels between two base classes without re-grinding, use Transfer Class (requires a Transfer Class Tome or gems and source class Level 10+); Hyper Talent gems are refunded.",
            "",
            "",
        ),
        (
            "Do Class Mastery bonuses stack across different classes?",
            "Yes. Once any class hits Level 100, its Class Mastery bonus applies permanently to every class on your account. Level your main class to 100 first, then push Ranger (+8% Boss/Elite damage) and Reaver (+15% Crit Damage) for maximum account-wide DPS.",
            f"{BASE}tier-list/",
            "View full class & weapon rankings",
        ),
    ]

    loadout_html = (
        '<div class="loadout" aria-label="Quick recommended class loadouts">'
        '<strong>Recommended Loadouts by Stage (v1.1.6)</strong>'
        '<div class="loadout-grid">'
        '<div class="loadout-pick"><strong>Ch.1-35 Starter: Warlord</strong><span>Greatsword (Shadowfang / Excalibur / Dreadwyrm) &middot; Shadowstalker 5pc &middot; 30% melee DR + Life Steal</span></div>'
        '<div class="loadout-pick"><strong>Late-Game Melee: Reaver</strong><span>Dusk Chain / Glitch Chain &middot; Arcane Seeker 5pc &middot; Iron Whirl + Executioner + Warden&rsquo;s Verdict</span></div>'
        '<div class="loadout-pick"><strong>Boss &amp; Arena: Druid / Ranger</strong><span>Soul Talismans or Wyrmfrost Bow &middot; Arcane Seeker / Everfrost 5pc &middot; No melee DR penalty in Arena</span></div>'
        '</div></div>'
    )

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Best Class &amp; Builds</p>\n'
        f'    <h1>Mythic Survivors Best Class, Builds &amp; Transfer Guide (v{escape(data["wiki_version"])})</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Best overall path:</strong> Start with <strong>Warlord</strong> (30% melee DR + Life Steal), then unlock <strong>Reaver</strong> or <strong>Druid</strong> via Class Trail (45,000 pts). For Boss Battle and Arena PvP, swap to <strong>Ranger</strong> or <strong>Druid</strong> because melee loses 30% DR in PvP.</p></div>\n'
        f'  {loadout_html}\n'
        '  <section id="class-compare">\n'
        '    <h2>Compare Any Two Mythic Survivors Classes</h2>\n'
        f'    {toc_bar([("class-compare", "Side-by-Side Compare"), ("reaver-vs-druid", "Reaver vs Druid"), ("all-builds", f"All {n_cls} Class Builds"), ("mastery-order", "Lv.100 Mastery Order"), ("transfer-class", "How to Change/Transfer Class"), ("faq", "FAQ")])}\n'
        '    <div class="tool-panel">\n'
        '      <div class="filter-controls filter-bar">\n'
        f'        <label>Class A <select id="compare-class-a">{options_html}</select></label>\n'
        f'        <label>Class B <select id="compare-class-b">{options_b}</select></label>\n'
        '      </div>\n'
        '      <div class="class-compare-box">\n'
        '        <div id="compare-out-a" class="compare-col"></div>\n'
        '        <div id="compare-out-b" class="compare-col"></div>\n'
        '      </div>\n'
        f'      <script type="application/json" id="ms-classes-json">{classes_json}</script>\n'
        '    </div>\n'
        '  </section>\n'
        '  <section id="reaver-vs-druid">\n'
        '    <h2>Reaver vs Druid: Which Class Trail Should You Pick First?</h2>\n'
        f'    {shot_figure("/assets/mythic-survivors/promo/hero-main-1280.webp", "Mythic Survivors champion standing before a golden rune portal in the campaign labyrinth", eager=True)}\n'
        '    <div class="prose-col"><p>Class Trail appears after Chapter 5 and opens after <strong>Chapter 10</strong> as a 28-day dice board. Reaching <strong>45,000 points</strong> awards that class\'s Celestial weapon (<strong>Dusk Chain</strong> for Reaver or <strong>Soul Talismans</strong> for Druid), immediately unlocking the class. Both earn <strong>36 Talent Tree points</strong> by Level 100, support 5 saved builds, and allow <strong>free Talent Tree resets</strong>.</p></div>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>Choose Reaver First If...</h3><ul><li>You want <strong>30% melee damage reduction</strong> (Vanguard base stat scaling) while farming high chapters.</li><li>You want the <strong>+15% Critical Damage</strong> Lv.100 global Mastery to boost every other class.</li><li>You like pulling hordes into <em>Iron Whirl + Wild Frenzy</em> and executing marked waves with <em>Deathmark Dash + Executioner</em>.</li></ul></div>\n'
        '      <div class="info-card"><h3>Choose Druid First If...</h3><ul><li>You prefer <strong>ranged kiting</strong> with Arcanist Crit Damage &amp; Dodge stat scaling.</li><li>You want stronger late-game boss melting via <em>Dragon\'s Maw + Twin Maw</em> (140% overlapping dragon damage) and <em>Web Sentry + Venom</em> boss poison.</li><li>You rely on <em>Fairy Ward + Second Wind</em> (3s invulnerability + 50% heal below 40% HP) as a safety net.</li></ul></div>\n'
        '    </div>\n'
        '  </section>\n'
        '  <section id="all-builds">\n'
        f'    <h2>All {n_cls} Class Builds, Archer/Mage Aliases &amp; Best Gear</h2>\n'
        '    <div class="notice-box"><strong>Looking for Archer or Mage builds?</strong> In Pixery&rsquo;s Mythic Survivors, <strong>Archer = Ranger (Bow)</strong> and <strong>Mage = Arcanist (Staff)</strong> (with <strong>Druid</strong> as the advanced ranged caster). Open dedicated deep-dive guides for '
        f'<a href="{BASE}archer-build/">Archer / Ranger</a>, <a href="{BASE}mage-build/">Mage / Arcanist</a>, <a href="{BASE}reaver-build/">Reaver (36-pt Tree)</a>, and <a href="{BASE}druid-build/">Druid (36-pt Tree)</a>, or follow the Warlord &amp; Vanguard builds below.</div>\n'
        f'    <div class="card-grid-2">{"".join(class_cards)}</div>\n'
        '  </section>\n'
        '  <section id="mastery-order">\n'
        '    <h2>Best Level 100 Class Mastery Priority</h2>\n'
        '    <p class="prose-col">Class XP only goes to the class matching your equipped weapon, and secondary classes level more slowly while your main is high. Push one starter main to 100 first, then unlock the highest-impact account-wide Masteries in this order:</p>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Priority</th><th>Class</th><th>Global Lv.100 Mastery Bonus</th><th>Why Level It</th></tr></thead>'
        f'<tbody>{mastery_rows}</tbody></table></div>\n'
        '  </section>\n'
        '  <section id="transfer-class">\n'
        '    <h2>How to Change Class &amp; Transfer Levels Safely</h2>\n'
        '    <div class="prose-col"><ol>\n'
        '      <li><strong>Instant Class Switch:</strong> Open Equipment and equip any weapon belonging to the target class. Your active class updates immediately, and slot upgrade levels remain intact.</li>\n'
        '      <li><strong>Swap Base Class Levels (Transfer Class):</strong> Use a <strong>Transfer Class Tome</strong> or gems to swap the level of your highest base class (must be Level 10+) with any lower-level base class (Warlord, Vanguard, Ranger, or Arcanist). For example, a Lv.90 Warlord and Lv.10 Ranger become a Lv.10 Warlord and Lv.90 Ranger.</li>\n'
        '      <li><strong>Hyper Talent Gem Refund:</strong> Gems spent on the transferred base class\'s Lv.100 Hyper Talents are automatically refunded during transfer. Note that Transfer Class applies only to the four base classes, not Reaver or Druid.</li>\n'
        '    </ol>\n'
        f'    <p>Pair your class build with the right late-game sockets in our <a href="{BASE}runes-forge/">Runes &amp; Forge guide</a> and check in-run <a href="{BASE}evolution/">Ultimate Evolution prerequisites</a>.</p></div>\n'
        '  </section>\n'
        f'  {faq_section(faqs)}\n'
        '</article></div>\n'
    )

    title = "Mythic Survivors Best Class, Builds & Transfer Guide"
    desc = (
        f"Best class in Mythic Survivors v{data['wiki_version']}: compare all {n_cls} classes, Reaver vs Druid "
        f"Class Trail priority, Lv.100 Mastery order, and Transfer Class rules."
    )
    html = shell(
        f"{BASE}best-class/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        fmt="build",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_runes_forge(data):
    ranks = data["rune_ranks"]
    drops = data["rune_drop_rates"]
    runes = data["runes"]
    forge = data["forge_levels"]
    gates = data["exalted_gates"]

    n_runes = len(runes)
    n_ranks = len(ranks)
    n_forge = len(forge)

    rank_options = "".join(
        f'<option value="{escape(r)}"{" selected" if r == "Divine" else ""}>{escape(r)}</option>'
        for r in ranks
    )
    drop_map_json = json.dumps(
        {d["rank"]: {"standard": d["standard"], "s_tier": d["s_tier"]} for d in drops},
        ensure_ascii=False,
    ).replace("<", "\\u003c")

    rune_icons = {
        "Damage Rune": "/assets/mythic-survivors/skills/StatDamage.webp",
        "Critical Chance Rune": "/assets/mythic-survivors/skills/StatCritChance.webp",
        "Critical Damage Rune": "/assets/mythic-survivors/skills/StatCritDamage.webp",
        "Attack Speed Rune": "/assets/mythic-survivors/skills/StatAttackSpeed.webp",
        "Max HP Rune": "/assets/mythic-survivors/skills/StatMaxHp.webp",
        "Armor Rune": "/assets/mythic-survivors/skills/StatArmor.webp",
        "HP Regeneration Rune": "/assets/mythic-survivors/skills/StatHpRegen.webp",
        "Life Steal Rune": "/assets/mythic-survivors/skills/StatLifesteal.webp",
        "Dodge Chance Rune": "/assets/mythic-survivors/skills/StatDodge.webp",
        "Move Speed Rune": "/assets/mythic-survivors/skills/StatMoveSpeed.webp",
        "Ability Damage Rune": "/assets/mythic-survivors/skills/Kratos.webp",
        "Ability Cooldown Rune": "/assets/mythic-survivors/skills/TimeBarrier.webp",
        "Talent Damage Rune": "/assets/mythic-survivors/skills/EclipsePyre.webp",
        "Fire Damage Rune": "/assets/mythic-survivors/skills/EternalFire.webp",
        "Frost Damage Rune": "/assets/mythic-survivors/skills/Blizzard.webp",
        "Poison Damage Rune": "/assets/mythic-survivors/skills/ArcherBackflip.webp",
        "Lightning Damage Rune": "/assets/mythic-survivors/skills/QuantumBarrage.webp",
        "Shadow Damage Rune": "/assets/mythic-survivors/skills/Dreadgaze.webp",
    }
    rune_rows = []
    for idx_r, r in enumerate(runes):
        attrs = " ".join(
            f'data-rank-{re.sub(r"[^a-z0-9]+", "-", rk.lower())}="{escape(r["values"][rk])}"'
            for rk in ranks
        )
        rico = rune_icons.get(r["name"], "/assets/mythic-survivors/art/hero-runes.webp")
        w_num = re.sub(r"[^0-9.]", "", r["chance"]) or "0"
        asc_max = re.findall(r"[0-9.]+", r["values"]["Ascended Divine"])
        asc_num = asc_max[-1] if asc_max else "0"
        rune_rows.append(
            f'<tr {attrs} data-idx="{idx_r}" data-weight="{w_num}" data-ascmax="{asc_num}">'
            f'<td><div class="item-cell">{img_tag(rico, "", cls="item-icon")}<strong>{escape(r["name"])}</strong></div></td>'
            f'<td>{escape(r["group"])}</td>'
            f'<td>{escape(r["chance"])}</td>'
            f'<td class="rune-roll-val">{escape(r["values"]["Divine"])}</td>'
            f'<td>{escape(r["values"]["Exalted Divine"])}</td>'
            f'<td>{escape(r["values"]["Ascended Divine"])}</td></tr>'
        )

    drop_rows = "".join(
        f'<tr><td><strong>{escape(d["rank"])}</strong></td><td>{escape(d["standard"])}</td><td>{escape(d["s_tier"])}</td></tr>'
        for d in drops
    )

    gate_rows = "".join(
        f'<tr><td><strong>{escape(g["chapter"])}</strong></td><td>{g["required"]} Exalted Rune{"" if g["required"] == 1 else "s"}</td><td>{escape(g["bonus_outside_arena"])}</td></tr>'
        for g in gates
    )

    forge_options = "".join(
        f'<option value="{row["level"]}"{" selected" if row["level"] == 25 else ""}>Level {row["level"]} ({row["ember_cost"]} Embers · {row["exalted_chance"]} Exalted)</option>'
        for row in forge
    )
    forge_rows = "".join(
        f'<tr><td><strong>Lv.{row["level"]}</strong></td><td>{row["ember_cost"]}</td><td>{escape(row["odds"])}</td>'
        f'<td>{escape(row["exalted_chance"])}</td><td>{row["epics_per_1k"]}</td><td>{escape(row["upgrade_gold"])}</td><td>{escape(row["upgrade_time"])}</td></tr>'
        for row in forge
    )
    forge_json = json.dumps(forge, ensure_ascii=False).replace("<", "\\u003c")

    faqs = [
        (
            "How do you get runes in Mythic Survivors?",
            "Runes have a chance to drop when you salvage Epic or higher equipment, including items crafted in the Forge (with Auto-salvage enabled). Drop odds scale from 0.2% on standard Epic gear (0.5% S-Tier) up to 40%/75% on True Divine and 100% on Exalted Divine or Ascended Divine gear.",
            "",
            "",
        ),
        (
            "How do you get Exalted Runes for Chapters 40 to 45?",
            "Clear Chapter 35 to unlock bonus Exalted Rune rolls on every Forge craft (up to 2.0% per craft at Forge Level 25). You can also salvage Exalted Divine gear (100% Exalted Rune; S-Tier lets you pick 1 of 3) or True Divine gear (25% chance to drop an Exalted Rune instead of a True Divine rune).",
            "",
            "",
        ),
        (
            "Can you upgrade or merge runes in Mythic Survivors?",
            "No. A rune's rank is locked to the salvaged item's rank, and its stat rolls once between 80% and 120% permanently. New Exalted Runes can be rerolled up to 2 times before keeping using a Reroll Stone or gems; unwanted runes salvage into Embers (3,000 Embers for an Exalted Rune).",
            "",
            "",
        ),
        (
            "Is it worth upgrading the Forge all the way to Level 25?",
            "Yes. Every Forge level returns roughly 55-57 Epics worth of gear per 1,000 Embers. Per-craft Exalted odds peak at Level 25 (2.0%, ~50 crafts / ~30,250 Embers before salvage returns); pure Ember efficiency peaks slightly earlier near Level 21 (~0.0349 vs ~0.0331 Exalted rolls per 1,000 Embers unrecycled), while Level 25 saves bag merges and offers the highest direct Divine craft chance (4%).",
            "",
            "",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Runes &amp; Forge Database</p>\n'
        '    <h1>How to Get Runes in Mythic Survivors &amp; Forge Lv.1-25 Guide</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Fastest way to get runes:</strong> Unlock the <strong>Forge after Chapter 9</strong>, enable <strong>Auto-salvage</strong>, and salvage <strong>Epic or higher gear</strong> (S-Tier gives up to 3&times; rune odds). After <strong>Chapter 35</strong>, bulk-craft at high Forge levels (Lv.25 = <strong>2.0% bonus Exalted roll</strong>) to meet Chapter 40-45 gates.</p></div>\n'
        '  <div class="tool-panel" id="rune-lookup">\n'
        f'    <p><strong>Interactive Rune Lookup (All {n_runes} Types &times; {n_ranks} Ranks):</strong> Pick any gear rank to inspect its 80%-120% roll range and salvage odds.</p>\n'
        '    <div class="filter-controls filter-bar">\n'
        f'      <label>Inspect Rune Roll Range by Rank <select id="rune-rank-select">{rank_options}</select></label>\n'
        '      <label>Sort Runes <select id="rune-sort-select" data-sort="rune"><option value="default">Default Order</option><option value="weight">Roll Weight (High &rarr; Low)</option><option value="ascmax">Ascended Max Roll (High &rarr; Low)</option></select></label>\n'
        '    </div>\n'
        '    <p id="rune-drop-summary" class="muted-note"></p>\n'
        '    <div class="table-wrap"><table id="rune-values-table"><thead><tr><th>Rune Type</th><th>Group</th><th>Roll Weight</th><th>Selected Rank Range</th><th>Exalted Divine</th><th>Ascended Divine</th></tr></thead>'
        f'<tbody>{"".join(rune_rows)}</tbody></table></div>\n'
        '    <p class="muted-note">Displayed roll weights reflect Pixery Wiki single-decimal rounding (sum = 99.4% across all 18 entries).</p>\n'
        f'    <script type="application/json" id="ms-drops-json">{drop_map_json}</script>\n'
        '  </div>\n'
        f'  {toc_bar([("rune-lookup", f"All {n_runes} Runes Lookup"), ("how-to-get", "Salvage Drop Rates"), ("exalted-runes", "Exalted Runes (Ch.40-45)"), ("forge-table", f"Forge Lv.1-{n_forge} Odds"), ("faq", "FAQ")])}\n'
        f'  {shot_figure("/assets/mythic-survivors/promo/mode-boss-960.webp", "Mythic Survivors fiery molten forge arena with giant iron chains and skull lavafalls", eager=True)}\n'
        '  <section id="how-to-get">\n'
        f'    <h2>How to Get Runes: Salvage Drop Rates Across All {n_ranks} Ranks</h2>\n'
        '    <div class="prose-col"><p>Each gear set holds <strong>8 rune sockets</strong> (one per slot) plus <strong>1 shared skin socket</strong>, with at most <strong>3 runes of the same type</strong> per set. Runes roll once between <strong>80% and 120%</strong> of their rank baseline and cannot be merged. Wait until you no longer need Divine gear for merging before salvaging it—Divine runes nearly double Ethereal values.</p>'
        '    <p><strong>Ability Rune Scope:</strong> Damage runes exist for <em>Elemental Orbit, Elemental Aura, Dreadgaze, Pierce Ray, Kratos,</em> and <em>Phantom Shuriken</em>. Cooldown runes exist for <em>Dreadgaze, Pierce Ray, Kratos,</em> and <em>Phantom Shuriken</em>. Element runes boost direct skill hits only (not damage-over-time ticks).</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Salvaged Item Rank</th><th>Standard Item Rune Chance</th><th>S-Tier Item Rune Chance</th></tr></thead>'
        f'<tbody>{drop_rows}</tbody></table></div>\n'
        '    <p class="muted-note">True Divine items also have a flat 25% chance to drop an Exalted Rune instead of a True Divine rune (S-Tier does not increase that 25% Exalted conversion).</p>\n'
        "  </section>\n"
        '  <section id="exalted-runes">\n'
        '    <h2>Exalted Runes &amp; Chapter 40-45 Entry Requirements</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>Core Exalted Rules</h3><ul><li>Unlocks in Forge crafts immediately after clearing <strong>Chapter 35</strong>.</li><li>Each counted Exalted Rune adds <strong>+25% Final Damage and +25% Final Max HP</strong> outside Arena (up to 6 counted, max 3 of one type).</li><li>Can be rerolled up to <strong>2 times</strong> before keeping using a Reroll Stone or gems.</li><li>Salvaging an Exalted Rune pays <strong>3,000 Embers</strong> (after ascending, an unsocketed Exalted Rune salvage has a 20% chance to upgrade into an Ascended Divine rune at 1.25&times;-2&times; strength).</li></ul></div>\n'
        '      <div class="info-card"><h3>Chapter Socket Gates</h3><div class="table-wrap"><table><thead><tr><th>Campaign Gate</th><th>Required</th><th>Total Bonus</th></tr></thead>'
        f'<tbody>{gate_rows}</tbody></table></div></div>\n'
        '    </div>\n'
        "  </section>\n"
        '  <section id="forge-table">\n'
        f'    <h2>Forge Calculator &amp; Complete Level 1-{n_forge} Craft Odds</h2>\n'
        '    <div class="tool-panel">\n'
        '      <div class="filter-controls">\n'
        f'        <label>Select Forge Level <select id="forge-level-select">{forge_options}</select></label>\n'
        '      </div>\n'
        '      <p id="forge-calc-out"></p>\n'
        f'      <script type="application/json" id="ms-forge-json">{forge_json}</script>\n'
        '    </div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Level</th><th>Ember Cost</th><th>Craft Odds</th><th>Exalted Roll (Ch.35+)</th><th>Epics / 1K Embers</th><th>Upgrade Gold</th><th>Build Time</th></tr></thead>'
        f'<tbody>{forge_rows}</tbody></table></div>\n'
        f'    <p class="prose-col">Check which armor sets and weapons deserve your Divine merges in the <a href="{BASE}tier-list/">Mythic Survivors Tier List</a>, review the <a href="{BASE}beginners-guide/#merging">13-rank Merging &amp; Advanced Merge table</a>, or pick your main build in <a href="{BASE}best-class/">Best Class</a>.</p>\n'
        "  </section>\n"
        f"  {faq_section(faqs)}\n"
        "</article></div>\n"
    )

    title = "Mythic Survivors Runes & Forge Guide (Drop Rates & Lv.25)"
    desc = (
        f"How to get runes in Mythic Survivors v{data['wiki_version']}: {n_ranks}-rank salvage drop odds, "
        f"interactive {n_runes}-rune lookup, Forge Lv.1-{n_forge} table, and Ch.40-45 Exalted gates."
    )
    html = shell(
        f"{BASE}runes-forge/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/mode-boss-960.webp",
        fmt="database",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_evolution(data, skills=None):
    """Preserve existing /mythic-survivors/evolution/ TDK, H1, canonical, and reviewed figure caption while adding full 34-ultimate recipe table."""
    if skills is None:
        skills = load_skills()
    abilities = OFFICIAL + "wiki/abilities/"
    ults = skills["ultimates"]
    ult_rows = "".join(
        f'<tr><td><div class="item-cell">{img_tag(u["icon"], "", cls="item-icon")}<strong>{escape(u["name"])}</strong></div></td>'
        f'<td><strong>{escape(u["evolves_from"])}</strong></td>'
        f'<td>{escape("All Classes" if u["classes"] == ["All"] else ", ".join(u["classes"]))}</td>'
        f'<td>{escape(u["unlock"])}</td>'
        f'<td>{escape(u["effect"])}</td></tr>'
        for u in ults
    )
    faqs = [
        (
            "Why are ultimate evolutions not appearing in Boss Battle or Eternal Tower?",
            "Pixery's Wiki limits ultimate evolutions strictly to Campaign runs. Normal abilities cap at 5 stars in Campaign, 2 stars in Boss Battle, and 3 stars in Eternal Tower, Raid, Gold Mine, Mythic Maze, and Tower Defense.",
            "",
            "",
        ),
        (
            "Does maxing the prerequisite ability guarantee the ultimate on the next level-up?",
            "No. Maxing the one or two listed prerequisite abilities in Campaign makes the ultimate eligible to enter the draft pool; it does not force it to appear on the immediate next pick.",
            "",
            "",
        ),
        (
            "Why did my max level drop from 25 to 20 with 4 ability slots?",
            "From Chapter 6 onward, starting a Campaign run with 5 or more active class talent skills caps the run at Level 20 instead of 25 and gives 4 active ability slots instead of 5.",
            f"{BASE}best-class/",
            "Review class talent skills",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Ability Evolutions</p>\n'
        '    <h1>Mythic Survivors evolution requirements and missing picks</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Check your mode first:</strong> Ultimates only appear in <strong>Campaign</strong> (5-star cap; Boss Battle caps at 2 stars, Tower/Raid/Maze at 3 stars).</p><ol><li>Confirm you are in <strong>Campaign</strong>.</li><li>Max every listed prerequisite ability to <strong>5 stars</strong>.</li><li>Keep leveling—maxing makes the ultimate eligible rather than guaranteed on the next roll.</li></ol></div>\n'
        '  <section id="mode">\n'
        '    <h2>Check the mode before spending more picks</h2>\n'
        f'    {toc_bar([("mode", "Mode Star Caps"), ("recipe", "Ultimate Prerequisites"), ("all-recipes", f"All {len(ults)} Evolution Recipes"), ("report", "Missing-Pick Checklist"), ("faq", "FAQ")])}\n'
        f'    <div class="prose-col"><p>The {external(abilities, "Pixery abilities reference")} restricts ultimate evolutions to Campaign runs. Normal abilities reach 5 stars in Campaign, while Boss Battle caps them at 2 stars and Eternal Tower, Raid, Gold Mine, Mythic Maze, and Tower Defense cap them at 3 stars. Starting from Chapter 6, entering a Campaign run with 5 or more active class talent skills also lowers the run cap from Level 25 (5 active slots) to Level 20 (4 active slots).</p>'
        '    <p>Confirm the game mode first, then verify the target ultimate, its exact prerequisite abilities, and their current star counts before diagnosing a missing pick.</p></div>\n'
        '    <figure class="game-image portrait"><a href="/assets/mythic-survivors/abilities-original.webp"><img src="/assets/mythic-survivors/abilities-480.webp" width="480" height="853" loading="eager" fetchpriority="high" alt="Mythic Survivors skill selection showing Nightfall Flip, Astral Halo and Elemental Orbit"></a><figcaption>Pixery Google Play gameplay image, capture build unspecified. Checked 11 November 2026. This image illustrates the game; the evolution conditions below come from the developer’s 1.0.27 Wiki.</figcaption></figure>\n'
        "  </section>\n"
        '  <section id="recipe">\n'
        '    <h2>Check the intended ultimate&rsquo;s prerequisites</h2>\n'
        '    <div class="prose-col"><ol>\n'
        f'      <li>Open the ultimate entry in the {external(abilities + "#ultimates", "developer’s ability list")} or the complete v{escape(data["wiki_version"])} recipe table below and verify the one or two base abilities required for it.</li>\n'
        '      <li>In a Campaign run, raise every required base ability to <strong>5 stars</strong>.</li>\n'
        '      <li>Check subsequent level-up drafts for the ultimate. Reaching 5 stars makes the ultimate eligible in the pick pool rather than guaranteeing it on the very next roll.</li>\n'
        '      <li>If a base ability never appears, check whether it is restricted to a specific class or unlocks in a later chapter.</li>\n'
        '    </ol>\n'
        '    <p>For example, <strong>Eclipse Pyre &rarr; Tempest Avatar</strong> is a single-ingredient evolution available across classes, while <strong>Arcane Cut + Kratos &rarr; Dragon&rsquo;s Ashes</strong> requires both base abilities maxed to 5 stars and is restricted to Vanguard (because Arcane Cut is Vanguard-only). Ignore generic advice asking for passive catalysts and gold chests; rely on each ultimate&rsquo;s named base ability prerequisites. Permanent equipment merging is a separate out-of-run system.</p></div>\n'
        "  </section>\n"
        '  <section id="all-recipes">\n'
        f'    <h2>All {len(ults)} Ultimate Evolution Recipes (v{escape(data["wiki_version"])})</h2>\n'
        f'    <p class="prose-col">Every ultimate below requires maxing its listed prerequisite ability (or pair of abilities) to 5 stars inside a Campaign run. Want interactive class filters and S/A/B rankings? Open our <a href="{BASE}skills-tier-list/">Skill Tier List &amp; 37-Ability Database</a>.</p>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Ultimate</th><th>Prerequisite (5-Star)</th><th>Class Scope</th><th>Chapter</th><th>Effect</th></tr></thead>'
        f'<tbody>{ult_rows}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="report">\n'
        '    <h2>If the requirements appear satisfied</h2>\n'
        '    <div class="prose-col"><p>If you hit 5 stars on every listed prerequisite inside Campaign and still never see the ultimate before reaching the run level cap, record these six details before contacting Pixery support:</p>\n'
        '    <ul><li>Installed app version and platform (Android/iOS)</li><li>Campaign chapter number and active class</li><li>Target ultimate name and each prerequisite ability&rsquo;s star count</li><li>Whether you started with 5+ active talent skills (20-level / 4-slot cap)</li><li>Screenshot of the level-up choices offered after maxing prerequisites</li><li>Your Player ID (Avatar &rarr; Player Info)</li></ul>\n'
        f'    <p>Need to confirm which game build or installer you are running? Check our <a href="{BASE}download-mod/">Pixery download and mod identity checks</a> or compare class skills in <a href="{BASE}skills-tier-list/">Skill Tier List</a>.</p></div>\n'
        "  </section>\n"
        f"  {faq_section(faqs)}\n"
        "</article></div>\n"
    )

    title = "Mythic Survivors Evolution: Requirements & Missing Picks"
    desc = "Check Mythic Survivors ultimate evolution requirements, campaign-only rules, star caps and the details to record when an expected pick fails to appear."
    html = shell(
        f"{BASE}evolution/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/abilities-480.webp",
        fmt="fix",
    )
    return html, [q for q, _, _, _ in faqs]


def build_download_mod(data):
    """Preserve existing /mythic-survivors/download-mod/ TDK, H1, canonical, live_versions hook, and reviewed figure caption."""
    faqs = [
        (
            "What are the official store IDs for Pixery's Mythic Survivors?",
            "On Android Google Play the package ID is com.pixery.mythicsurvivors, and on Apple App Store the app ID is 6775568333, both published by Pixery Bilgi Teknolojileri.",
            "",
            "",
        ),
        (
            "Does installing a third-party mod APK replace the store version directly?",
            "Third-party listings such as VipMod describe installing a separate mod launcher first and running Mythic Survivors inside that launcher, often tied to older patch numbers or VIP feature tiers. Back up your Player ID and account recovery details before changing installations.",
            "",
            "",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Download &amp; Identity</p>\n'
        '    <h1>Mythic Survivors download and mod APK checks</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Store v{escape(data["store_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Install Pixery&rsquo;s release through Google Play or the App Store.</strong> For a mod search, first identify the product behind the download button. VipMod describes a separate launcher installation, and its feature claims carry version and VIP conditions.</p></div>\n'
        '  <div class="table-wrap"><table><thead><tr><th>Platform</th><th>Publisher</th><th>Official Identifier</th><th>Distribution</th></tr></thead><tbody>'
        '<tr><td>Android (Google Play)</td><td>Pixery Bilgi Teknolojileri</td><td><code>com.pixery.mythicsurvivors</code></td><td>Free (ads &amp; IAP)</td></tr>'
        '<tr><td>iOS (App Store)</td><td>Pixery Bilgi Teknolojileri</td><td><code>6775568333</code></td><td>Free (ads &amp; IAP)</td></tr>'
        '</tbody></table></div>\n'
        f'  {toc_bar([("download", "Official Store Links"), ("identify", "Recognize Pixery App"), ("platform-facts", "PC, Offline, Co-op & Ads"), ("mod", "Mod Launcher Claims"), ("checks", "Before Switching"), ("faq", "FAQ")])}\n'
        '  <section id="download">\n'
        '    <h2>Choose the right download</h2>\n'
        f'    <div class="prose-col"><p>For Pixery&rsquo;s Mythic Survivors, use {external(PLAY, "Google Play for Android")} or {external(APPLE, "the App Store for iPhone and iPad")}. The Android identifier is <code>com.pixery.mythicsurvivors</code>, and Apple&rsquo;s app ID is <code>6775568333</code>. The App Store currently lists version {live_value("mythic-ios")}, released {live_when("mythic-ios")}; Google Play versions can differ by device.</p>'
        '    <ol><li>Choose your device&rsquo;s store above.</li><li>Confirm the developer is <strong>Pixery Bilgi Teknolojileri</strong> and match the exact package or app ID.</li><li>Check regional availability and device compatibility before installing.</li><li>If you arrived via a mod search, review the launcher comparison below before replacing an active save.</li></ol>'
        '    <p>Mythic Survivors is a free-to-play, class-based 3D roguelite with Campaign chapters, Guild Wars, Eternal Tower, and Rift battles. Google Play discloses ads and in-app purchases.</p></div>\n'
        "  </section>\n"
        '  <section id="identify">\n'
        '    <h2>Recognize the Pixery game</h2>\n'
        '    <figure class="game-image portrait"><a href="/assets/mythic-survivors/store-original.webp"><img src="/assets/mythic-survivors/store-480.webp" srcset="/assets/mythic-survivors/store-320.webp 320w, /assets/mythic-survivors/store-480.webp 480w, /assets/mythic-survivors/store-800.webp 800w" sizes="(max-width:480px) calc(100vw - 64px), 396px" width="480" height="853" loading="eager" fetchpriority="high" alt="Pixery Mythic Survivors store screenshot showing a sword wielder surrounded by enemies and a circular blue attack"></a><figcaption>Pixery’s Google Play promotional gameplay screenshot. Capture build unspecified, checked 11 November 2026. Damage values in this image do not establish a mod feature.</figcaption></figure>\n'
        '    <div class="prose-col"><p>Match the gameplay style above alongside the developer name and package ID. Searches for Mythic Survivors also mix in Fortnite Save the World survivor squads, <em>Mythic Heroes</em>, and an unrelated anime app. Always verify the publisher before installing an APK or redeeming codes.</p></div>\n'
        "  </section>\n"
        '  <section id="platform-facts">\n'
        '    <h2>PC Play, Offline Support, Multiplayer &amp; Ads</h2>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Question</th><th>Verified Status (v1.1.6)</th><th>What to Expect</th></tr></thead><tbody>\n'
        '      <tr><td><strong>Can you play on PC?</strong></td><td>Via Google Play Games / Android emulator</td><td>No native Steam release exists for Pixery&rsquo;s Mythic Survivors (do not confuse with unrelated Steam titles). Play on Windows via Google Play Games on PC or an Android emulator signed into your Google account.</td></tr>\n'
        '      <tr><td><strong>Is it offline?</strong></td><td>Online connection required</td><td>Account progression, 00:00 UTC daily resets, Guild Wars, World League, Arena, and gift code claims require an active internet connection.</td></tr>\n'
        '      <tr><td><strong>Does it have multiplayer / co-op?</strong></td><td>Single-player runs + async Guild/Arena PvP</td><td>Core runs are solo. Social play comes from asynchronous Arena battles, Guild Research, Friday Guild Boss damage totals, and weekly Guild Wars (unlocks after Chapter 8).</td></tr>\n'
        '      <tr><td><strong>Does it have a lot of ads?</strong></td><td>Free-to-play with optional reward ads &amp; IAP</td><td>Google Play discloses ads and in-app purchases. Rewarded ads (Ad Shop, Watch &amp; Win dice, &times;2 offers) are optional rather than mandatory for clearing chapters; avoid unverified &ldquo;no ads&rdquo; APK wrappers that risk account loss.</td></tr>\n'
        '    </tbody></table></div>\n'
        "  </section>\n"
        '  <section id="mod">\n'
        '    <h2>What a &ldquo;mod download&rdquo; installs</h2>\n'
        '    <div class="prose-col"><p>Third-party listings such as VipMod describe downloading a <strong>separate installer and mod launcher</strong> rather than a standalone official APK, with Mythic Survivors loaded inside that wrapper. Advertised perks like ad skipping, battle-speed toggles, and combat multipliers carry VIP1 conditions and cite older patch numbers than current store releases, with save-transfer compatibility unconfirmed.</p></div>\n'
        '    <div class="table-wrap" tabindex="0" role="region" aria-label="Installation route comparison"><table><thead><tr><th>Your goal</th><th>Route to inspect</th><th>Decision check</th></tr></thead><tbody>\n'
        '      <tr><td>Install Pixery&rsquo;s official release</td><td>Google Play or App Store</td><td>Confirm Pixery Bilgi Teknolojileri, exact package ID, and live patch support.</td></tr>\n'
        '      <tr><td>Evaluate a third-party mod listing</td><td>Inspect the installer description</td><td>Expect a launcher wrapper, VIP tier locks, and older version mismatches.</td></tr>\n'
        '      <tr><td>Keep existing progress</td><td>Record Player ID &amp; account link first</td><td>Keep your working store copy until account recovery is confirmed.</td></tr>\n'
        '      <tr><td>Claim official freebies safely</td><td>Official web code portal</td><td>Use <a href="/mythic-survivors/codes/">Mythic Survivors Gift Codes</a> and friend/invite gems instead of modified binaries.</td></tr>\n'
        '    </tbody></table></div>\n'
        "  </section>\n"
        '  <section id="checks">\n'
        '    <h2>Before changing an existing installation</h2>\n'
        '    <div class="prose-col"><p>To update safely, open the store that supplied your current copy and copy your <strong>Player ID</strong> (Avatar &rarr; Player Info) beforehand. If the store listing shows unavailable in your region, check account region and OS version requirements rather than assuming a third-party APK matches your device or live server build.</p>'
        f'    <p>Once installed, start with our <a href="{BASE}best-class/">Best Class guide</a>, check <a href="{BASE}evolution/">Ultimate Evolution requirements</a>, or browse the <a href="{BASE}tier-list/">v1.1.6 Weapon Tier List</a>.</p></div>\n'
        "  </section>\n"
        f"  {faq_section(faqs)}\n"
        "</article></div>\n"
    )

    title = "Mythic Survivors Download & Mod APK Identity Checks"
    desc = "Find Pixery’s Mythic Survivors on Android and iOS, identify its package, and compare store installs with third-party mod launcher claims."
    html = shell(
        f"{BASE}download-mod/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/store-800.webp",
        fmt="platform",
    )
    return html, [q for q, _, _, _ in faqs]


def build_trust_and_404(data, email, skills=None):
    if skills is None:
        skills = load_skills()
    n_cls = len(data["classes"])
    n_weap = len(data["weapons"])
    n_sets = len(data["armor_sets"])
    n_runes = len(data["runes"])
    n_forge = len(data["forge_levels"])
    n_skills = len(skills["normal_abilities"]) + len(skills["class_abilities"]) + len(skills["passive_abilities"])
    n_ults = len(skills["ultimates"])

    about_main = (
        '<div class="ms-wrap ms-guide">\n'
        '  <div class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; About</p>\n'
        '    <h1>About This Mythic Survivors Guide</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])}</p>\n'
        "  </div>\n"
        '  <div class="prose-col">\n'
        '    <p>This Mythic Survivors section is an independent, unofficial fan guide published by <strong>Megabonk.org</strong>. It is not affiliated with, sponsored by, or endorsed by Pixery Bilgi Teknolojileri.</p>\n'
        f'    <h2>How We Compile &amp; Update Data</h2>\n'
        f'    <p>Class talents, {n_cls}-class Mastery bonuses, {n_weap} weapon rank effects, {n_skills} abilities &amp; {n_ults} ultimate evolutions, {n_sets} armor sets, {n_runes} rune roll ranges, Forge Level 1-{n_forge} odds, and equipment merging tables are cross-checked against Pixery&rsquo;s official Wiki (v{escape(data["wiki_version"])}), live Apple App Store / Google Play listings (v{escape(data["store_version"])}), and the official gift code portal ({external(REDEEM, "redeem.mythicsurvivors.games")}).</p>\n'
        '    <p>Gift code entries distinguish official expiry timestamps from unconfirmed creator codes and display review dates clearly. All interactive filters, talent tree presets, and calculators run locally in your browser without collecting personal data or game accounts.</p>\n'
        f'    <h2>Corrections &amp; Contact</h2>\n'
        f'    <p>Spotted a patch change, new code, or stat adjustment? Email <a href="mailto:{escape(email)}">{escape(email)}</a> or visit our <a href="{BASE}contact/">Contact page</a>.</p>\n'
        "  </div>\n"
        "</div>\n"
    )
    about_html = shell(
        f"{BASE}about/",
        "About This Mythic Survivors Guide",
        "Independent editorial standards, official Pixery v1.1.6 data references, and correction channels for Megabonk.org's Mythic Survivors guides.",
        about_main,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        trust=True,
    )

    contact_main = (
        '<div class="ms-wrap ms-guide">\n'
        '  <div class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Contact</p>\n'
        '    <h1>Contact — Mythic Survivors Guide</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])}</p>\n'
        "  </div>\n"
        '  <div class="prose-col">\n'
        f'    <p>For guide corrections, new Mythic Survivors patch numbers, expired gift code reports, or takedown requests, email Megabonk.org at <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>\n'
        '    <h2>What Helps Us Update Faster</h2>\n'
        '    <ul><li>The page URL and exact section name</li><li>Your game build version (Android or iOS)</li><li>Exact gift code or stat discrepancy observed</li></ul>\n'
        '    <p>Note: Megabonk.org cannot access Pixery player accounts, restore lost saves, or send in-game mailbox rewards. For account recovery or billing issues, use the official Pixery support channel listed on Google Play or the App Store.</p>\n'
        "  </div>\n"
        "</div>\n"
    )
    contact_html = shell(
        f"{BASE}contact/",
        "Contact — Mythic Survivors Guide",
        "Contact Megabonk.org editors for Mythic Survivors guide corrections, patch updates, or gift code status reports.",
        contact_main,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        trust=True,
    )

    e404_main = (
        '<div class="ms-wrap ms-guide">\n'
        '  <div class="article-head">\n'
        '    <p class="article-kicker">404 &middot; Page Not Found</p>\n'
        '    <h1>Mythic Survivors Page Not Found</h1>\n'
        '    <div class="answer"><p>The requested Mythic Survivors page does not exist or moved. Jump straight to an active v1.1.6 guide below.</p></div>\n'
        "  </div>\n"
        '  <h2>Browse Verified Mythic Survivors Guides</h2>\n'
        '  <div class="card-grid-3">\n'
        f'    <div class="info-card"><h3><a href="{BASE}">Mythic Survivors Hub</a></h3><p>Full v1.1.6 overview, chapter unlocks, and quick finder.</p></div>\n'
        f'    <div class="info-card"><h3><a href="{BASE}codes/">Tracked Gift Codes</a></h3><p>Official redeem.mythicsurvivors.games steps and Player ID guide.</p></div>\n'
        f'    <div class="info-card"><h3><a href="{BASE}tier-list/">Tier List ({n_weap} Weapons)</a></h3><p>Filter all {n_cls} classes, S-Tier weapons, and {n_sets} armor sets.</p></div>\n'
        f'    <div class="info-card"><h3><a href="{BASE}skills-tier-list/">Skill Tier List ({n_skills} Skills)</a></h3><p>Filter {n_skills} abilities and {n_ults} ultimate evolutions by class.</p></div>\n'
        f'    <div class="info-card"><h3><a href="{BASE}archer-build/">Archer &amp; Mage Builds</a></h3><p>Dedicated <a href="{BASE}archer-build/">Archer (Ranger)</a>, <a href="{BASE}mage-build/">Mage</a>, <a href="{BASE}reaver-build/">Reaver</a> &amp; <a href="{BASE}druid-build/">Druid</a> builds.</p></div>\n'
        f'    <div class="info-card"><h3><a href="{BASE}runes-forge/">Runes &amp; Forge Lv.1-{n_forge}</a></h3><p>Salvage drop rates, {n_runes}-rune lookup, and <a href="{BASE}beginners-guide/">Merging &amp; Daily Routine</a>.</p></div>\n'
        "  </div>\n"
        "</div>\n"
    )
    e404_html = shell(
        f"{BASE}404.html",
        "Page Not Found — Mythic Survivors Guide",
        "Requested Mythic Survivors page was not found. Browse verified v1.1.6 class, weapon, skill, rune, and gift code guides.",
        e404_main,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        error=True,
    )
    return about_html, contact_html, e404_html


def render_all(as_of_dt):
    data = load_data()
    skills = load_skills()
    codes_payload = load_codes_data()
    pages_cfg = load_pages()
    email = load_contact_email()
    st = filter_codes(codes_payload, as_of_dt)

    helpers = {
        "img_tag": img_tag,
        "shot_figure": shot_figure,
        "tier_badge": tier_badge,
        "toc_bar": toc_bar,
        "faq_section": faq_section,
        "shell": shell,
    }

    home_html, home_qs = build_home(data, pages_cfg, st, skills)
    codes_html, codes_qs = build_codes(data, st)
    tier_html, tier_qs = build_tier_list(data)
    skills_html, skills_qs = build_skills_tier_list(data, skills, helpers)
    class_html, class_qs = build_best_class(data)
    runes_html, runes_qs = build_runes_forge(data)
    beg_html, beg_qs = build_beginners_guide(data, skills, helpers)
    archer_html, archer_qs = build_archer_build(data, skills, helpers)
    mage_html, mage_qs = build_mage_build(data, skills, helpers)
    reaver_html, reaver_qs = build_reaver_build(data, skills, helpers)
    druid_html, druid_qs = build_druid_build(data, skills, helpers)
    evo_html, evo_qs = build_evolution(data, skills)
    dl_html, dl_qs = build_download_mod(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, skills)

    outputs = {
        "mythic-survivors/index.html": home_html,
        "mythic-survivors/codes/index.html": codes_html,
        "mythic-survivors/tier-list/index.html": tier_html,
        "mythic-survivors/skills-tier-list/index.html": skills_html,
        "mythic-survivors/best-class/index.html": class_html,
        "mythic-survivors/runes-forge/index.html": runes_html,
        "mythic-survivors/beginners-guide/index.html": beg_html,
        "mythic-survivors/archer-build/index.html": archer_html,
        "mythic-survivors/mage-build/index.html": mage_html,
        "mythic-survivors/reaver-build/index.html": reaver_html,
        "mythic-survivors/druid-build/index.html": druid_html,
        "mythic-survivors/evolution/index.html": evo_html,
        "mythic-survivors/download-mod/index.html": dl_html,
        "mythic-survivors/about/index.html": about_html,
        "mythic-survivors/contact/index.html": contact_html,
        "mythic-survivors/404.html": e404_html,
    }
    faqs = {
        "mythic-survivors/index.html": home_qs,
        "mythic-survivors/codes/index.html": codes_qs,
        "mythic-survivors/tier-list/index.html": tier_qs,
        "mythic-survivors/skills-tier-list/index.html": skills_qs,
        "mythic-survivors/best-class/index.html": class_qs,
        "mythic-survivors/runes-forge/index.html": runes_qs,
        "mythic-survivors/beginners-guide/index.html": beg_qs,
        "mythic-survivors/archer-build/index.html": archer_qs,
        "mythic-survivors/mage-build/index.html": mage_qs,
        "mythic-survivors/reaver-build/index.html": reaver_qs,
        "mythic-survivors/druid-build/index.html": druid_qs,
        "mythic-survivors/evolution/index.html": evo_qs,
        "mythic-survivors/download-mod/index.html": dl_qs,
        "mythic-survivors/about/index.html": [],
        "mythic-survivors/contact/index.html": [],
        "mythic-survivors/404.html": [],
    }
    return outputs, faqs, st


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="mythic-survivors">Mythic Survivors guides and local tools</h2>'
        "<p>Updated 27 Dec 2026. The Mythic Survivors Quick Finder, gift code copy helper, 32-weapon and "
        "71-ability/ultimate tier filters, class comparison panel, 36-point Reaver/Druid talent tree presets, "
        "rune rank lookup, and Forge calculator run locally in your browser in memory only. "
        "They do not store personal data, write browser storage, transmit Player IDs, or connect to Pixery game accounts. "
        "Ordinary Mythic Survivors guide pages load third-party display advertising served by NitroPay "
        "(Site 2373, <code>s.nitropay.com</code>) alongside Megabonk.org's site-wide Umami analytics; "
        "section About, Contact, and 404 pages carry no advertising. External links to Pixery's redeem portal, "
        "official Wiki, Google Play, and Apple App Store open third-party services governed by their own policies.</p>"
    )
    pat = re.compile(r'<h2 id="mythic-survivors">.*?</h2><p>.*?</p>', re.S)
    if pat.search(s):
        new_s, n = pat.subn(block, s, count=1)
        if n != 1:
            raise RuntimeError("Failed to patch #mythic-survivors block in privacy-policy.html")
    else:
        marker = "</body>"
        if marker not in s:
            raise ValueError("Missing </body> in privacy-policy.html")
        new_s = s.replace(marker, block + "\n" + marker, 1)
    if new_s != s:
        f.write_bytes(new_s.replace("\r\n", "\n").replace("\n", eol).encode("utf-8"))


def replace_in_place_list(items, prefix, new_items):
    """Preserve first-seen slot order for a game section's entries (00 §0.2.9)."""
    first_idx = next((i for i, x in enumerate(items) if isinstance(x, str) and x.startswith(prefix)), None)
    kept = [x for x in items if not (isinstance(x, str) and x.startswith(prefix))]
    if first_idx is None:
        return kept + list(new_items)
    insert_at = min(first_idx, len(kept))
    return kept[:insert_at] + list(new_items) + kept[insert_at:]


def sync_integrations_tools_script():
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash("assets/mythic-survivors/tools.js")
    tools_src = f"/assets/mythic-survivors/tools.js?v={tools_v}"
    tools_pages = [
        "mythic-survivors/index.html",
        "mythic-survivors/codes/index.html",
        "mythic-survivors/tier-list/index.html",
        "mythic-survivors/skills-tier-list/index.html",
        "mythic-survivors/best-class/index.html",
        "mythic-survivors/runes-forge/index.html",
        "mythic-survivors/reaver-build/index.html",
        "mythic-survivors/druid-build/index.html",
    ]
    ordinary_pages = [
        "mythic-survivors/index.html",
        "mythic-survivors/codes/index.html",
        "mythic-survivors/tier-list/index.html",
        "mythic-survivors/skills-tier-list/index.html",
        "mythic-survivors/best-class/index.html",
        "mythic-survivors/runes-forge/index.html",
        "mythic-survivors/beginners-guide/index.html",
        "mythic-survivors/archer-build/index.html",
        "mythic-survivors/mage-build/index.html",
        "mythic-survivors/reaver-build/index.html",
        "mythic-survivors/druid-build/index.html",
        "mythic-survivors/evolution/index.html",
        "mythic-survivors/download-mod/index.html",
    ]
    entry = {
        "id": "mythic-survivors-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-27 Mythic Survivors GAME_HUB & /buquan local Quick Finder, code copy, 32-weapon & 71-skill filters, class compare, 36-pt talent presets, rune lookup, and Forge calculator; no network or storage.",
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
    if not cur_ref or cur_ref[:10] < "2026-12-27":
        cfg["change_reference"] = "2026-12-27 mythic-survivors /buquan 6 new guides (ROADMAP Mythic Survivors)"
    svcs = cfg.get("integrations", [])
    for sv in svcs:
        if sv.get("id") in ("nitropay-stub", "nitropay-loader", "nitropay-units"):
            sv["include"] = replace_in_place_list(sv.get("include", []), "mythic-survivors/", ordinary_pages)
    replaced = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "mythic-survivors-tools":
            svcs[i] = entry
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
    new_bytes = (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def sync_game_sections_card(data, st):
    """Update existing mythic-survivors entry in data/game-sections.json in-place to point to /mythic-survivors/ GAME_HUB."""
    p = ROOT / "data/game-sections.json"
    raw = p.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    items = json.loads(raw.decode("utf-8"))
    found = False
    for item in items:
        if item.get("id") == "mythic-survivors":
            item["url"] = BASE
            item["summary"] = discovery_summary(data, st)
            item["action"] = "Game & guides"
            found = True
            break
    if not found:
        raise RuntimeError("Missing mythic-survivors entry in data/game-sections.json")
    new_bytes = (json.dumps(items, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        p.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates

    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / "mythic-survivors").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_mythic_survivors.py (2026-12-27)."
                if qs
                else "No FAQPage schema applied on this page (2026-12-27)."
            ),
            "language_review": "English-only GAME_HUB section; no localized sibling pages mapped yet.",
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'mythic-survivors').rglob('*.html')) "
            "if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
        ],
        cwd=ROOT,
        check=True,
    )

    # In-place order-preserving update of pages_list.txt (00 §0.2.9)
    pl = ROOT / "pages_list.txt"
    raw_pl = pl.read_bytes()
    pl_eol = "\r\n" if b"\r\n" in raw_pl else "\n"
    lines = [line.strip() for line in raw_pl.decode("utf-8").splitlines() if line.strip()]
    want_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}skills-tier-list/",
        f"{SITE}{BASE}best-class/",
        f"{SITE}{BASE}runes-forge/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}archer-build/",
        f"{SITE}{BASE}mage-build/",
        f"{SITE}{BASE}reaver-build/",
        f"{SITE}{BASE}druid-build/",
        f"{SITE}{BASE}evolution/",
        f"{SITE}{BASE}download-mod/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    updated_lines = replace_in_place_list(lines, f"{SITE}{BASE}", want_urls)
    new_pl_bytes = (pl_eol.join(updated_lines) + pl_eol).encode("utf-8")
    if new_pl_bytes != raw_pl:
        pl.write_bytes(new_pl_bytes)


def build(as_of_arg=None):
    data = load_data()
    codes_payload = load_codes_data()
    as_of_dt = parse_as_of(as_of_arg, codes_payload["updated"])
    outputs, faq_map, st = render_all(as_of_dt)

    for rel, html in outputs.items():
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    patch_privacy()
    sync_integrations_tools_script()
    sync_game_sections_card(data, st)

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "mythic-survivors", "--sync-dates"],
        check=True,
    )

    import register_page as rp

    m = rp.load(ROOT, "mythic-survivors")
    f404 = ROOT / "mythic-survivors/404.html"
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

    # Refresh root index.html & /games/index.html discovery cards from data/game-sections.json
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "build_game_discovery.py")], cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "build_games_index.py")], cwd=ROOT, check=True)

    print(
        f"Built {len(outputs)} Mythic Survivors pages "
        f"(classes={len(data['classes'])}, weapons={len(data['weapons'])}, "
        f"runes={len(data['runes'])}, forge_levels={len(data['forge_levels'])}, "
        f"active_codes={len(st['active'])})."
    )


def main():
    ap = argparse.ArgumentParser(description="Build Mythic Survivors GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of", default=None, help="ISO date/timestamp for dual-clock code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to codes JSON updated date for CI zero-drift builds")
    args = ap.parse_args()
    as_of_arg = "__UPDATED__" if args.as_of_updated else args.as_of
    build(as_of_arg)


if __name__ == "__main__":
    main()
