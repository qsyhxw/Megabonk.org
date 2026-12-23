"""Build The Walking Dead: Survivors GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Survivors (10-star), Chemistry (15 trios), Town Hall 1-25, Troops T1-T10, Vehicles (9), Quiz (76), Platforms:
  data/the-walking-dead-survivors-data.json
- Dual-clock gift codes (expires_at + review_by): data/the-walking-dead-survivors-codes.json
- Page manifest (synced via scripts/register_page.py): data/the-walking-dead-survivors-pages.json
- Public contact email: config/site-contact.json
"""
import argparse
import copy
import datetime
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
GAME = "the-walking-dead-survivors"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
BUILD_DATE = "2026-12-23"


def asset_hash(rel_path: str) -> str:
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path: str):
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


def clean_html(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def safe_jsonld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def load_data():
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_codes_data():
    return json.loads((ROOT / f"data/{GAME}-codes.json").read_text(encoding="utf-8"))


def load_pages_manifest():
    return json.loads((ROOT / f"data/{GAME}-pages.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def parse_as_of(raw_val: str, default_date_str: str) -> datetime.datetime:
    if raw_val:
        s = raw_val.strip()
        if len(s) == 10:
            return datetime.datetime.fromisoformat(s + "T12:00:00+00:00")
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return datetime.datetime.fromisoformat(default_date_str + "T12:00:00+00:00")


def filter_codes(codes_payload: dict, as_of_dt: datetime.datetime) -> dict:
    """Dual-clock code classifier (00 §0.2 #8): added lower bound, expires_at upper bound, review_by."""
    as_of_date = as_of_dt.date()
    active = []
    expired = []
    needs_review = False

    for entry in codes_payload.get("codes", []):
        added_date = datetime.date.fromisoformat(entry["added"])
        if added_date > as_of_date:
            continue
        exp_raw = entry.get("expires_at")
        is_expired = False
        if exp_raw:
            exp_dt = datetime.datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
            if as_of_dt >= exp_dt:
                is_expired = True
        elif entry.get("expired_on"):
            exp_date = datetime.date.fromisoformat(entry["expired_on"])
            if as_of_date >= exp_date:
                is_expired = True
        if is_expired:
            expired.append(dict(entry))
            continue
        rev_raw = entry.get("review_by")
        overdue = False
        if rev_raw:
            rev_date = datetime.date.fromisoformat(rev_raw)
            if as_of_date > rev_date:
                overdue = True
                needs_review = True
        item = dict(entry)
        item["overdue_review"] = overdue
        active.append(item)

    active.sort(key=lambda x: x["added"], reverse=True)
    expired.sort(key=lambda x: x["added"], reverse=True)
    return {
        "as_of_date": as_of_date.isoformat(),
        "data_updated": codes_payload["updated"],
        "is_historical_replay": as_of_date.isoformat() != codes_payload["updated"],
        "active": active,
        "expired": expired,
        "needs_review": needs_review,
        "disputed_count": sum(1 for c in active if c.get("disputed")),
        "categories": sorted({c.get("category", "Event") for c in active}),
    }


def ext(url: str, label: str) -> str:
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def icon_img(src: str, cls: str = "row-icon", eager: bool = False) -> str:
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{w}" height="{h}" alt="" loading="{ld}">'


def monogram(name: str) -> str:
    parts = [p[0].upper() for p in re.findall(r"[A-Za-z0-9]+", name)][:2]
    return f'<span class="row-monogram" aria-hidden="true">{escape("".join(parts) or "S")}</span>'


def fig(src: str, alt: str, eager: bool = False) -> str:
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    return f'<figure class="shot"><img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def faq_section(items) -> str:
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def toc_bar(links) -> str:
    items = "".join(f'<a href="#{escape(anchor, quote=True)}">{escape(label)}</a>' for anchor, label in links)
    return f'<nav class="toc-bar" aria-label="On this page">{items}</nav>'


def tier_cls(tier: str) -> str:
    return {"S+": "tier-sp", "S": "tier-s", "A": "tier-a"}.get(tier, "tier-b")


def tier_rank(tier: str) -> int:
    return {"S+": 0, "S": 1, "A": 2, "B": 3}.get(tier, 4)


def shell(
    url_path: str,
    title: str,
    description: str,
    main_html: str,
    og_image: str,
    data_format: str = "other",
    is_hub: bool = False,
    has_tools: bool = False,
    trust: bool = False,
    error: bool = False,
    breadcrumbs=None,
    faq_items=None,
) -> str:
    canonical = f"{SITE}{url_path}"
    if error:
        canonical = f"{SITE}{BASE}404"
    layout_v = asset_hash("assets/guide-article-layout.css")
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = ""
    if is_hub:
        hub_v = asset_hash(f"assets/{GAME}/hub.css")
        hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">\n'
    tools_js = ""
    if has_tools:
        tv = asset_hash(f"assets/{GAME}/tools.js")
        tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={tv}"></script>\n'
    ad_tag = "" if (trust or error) else (AD + "\n")
    robots = '<meta name="robots" content="noindex,follow">\n' if error else ""

    schemas = []
    if breadcrumbs:
        schemas.append({
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": idx, "name": name, "item": f"{SITE}{href}"}
                for idx, (name, href) in enumerate(breadcrumbs, 1)
            ],
        })
    schema_tags = "".join(
        f'<script type="application/ld+json">{safe_jsonld(s)}</script>\n' for s in schemas
    )

    body_cls = f"guide-layout twds-theme {'twds-hub' if is_hub else 'twds-guide'}"
    body_fmt = "" if (trust or error) else f' data-format="{escape(data_format, quote=True)}"'
    og_abs = f"{SITE}{og_image}"

    return clean_html(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description, quote=True)}">
{robots}<link rel="canonical" href="{escape(canonical, quote=True)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Megabonk.org">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(description, quote=True)}">
<meta property="og:url" content="{escape(canonical, quote=True)}">
<meta property="og:image" content="{escape(og_abs, quote=True)}">
<link rel="icon" href="/assets/{GAME}/favicon.ico" sizes="any">
<link rel="icon" type="image/svg+xml" href="/assets/{GAME}/favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/{GAME}/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/{GAME}/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">
<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">
{hub_css}{ad_tag}{tools_js}{schema_tags}</head>
<body class="{body_cls}"{body_fmt}>
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{BASE}">
      <img src="/assets/{GAME}/logo.svg" width="36" height="36" alt="">
      <span class="brand-text">
        <span class="brand-title">TWD: Survivors</span>
        <span class="brand-sub">Field Guide &amp; Database</span>
      </span>
    </a>
    <nav class="desktop-nav" aria-label="Section navigation" data-reg></nav>
    <details class="mobile-nav">
      <summary>Menu</summary>
      <nav class="mobile-links" aria-label="Mobile navigation" data-reg></nav>
    </details>
  </div>
</header>
{main_html}
<footer class="site-footer" data-reg></footer>
</body>
</html>""")


def discovery_summary(data: dict, codes_state: dict) -> str:
    n_active = len(codes_state["active"])
    n_surv = len(data["survivors"])
    n_chem = len(data["chemistries"])
    return (
        f"v{data['patch']} guide hub: {n_active} tracked gift codes, {n_surv} 10-star survivors, "
        f"{n_chem} chemistry trios, Town Hall 1-25 costs, 9 vehicles & 76 quiz answers."
    )


def build_home(data: dict, codes_state: dict, pages_manifest: dict):
    patch = data["patch"]
    patch_date = data["patch_date"]
    active_codes = codes_state["active"]
    n_active = len(active_codes)
    n_surv = len(data["survivors"])
    n_chem = len(data["chemistries"])
    n_th = len(data["townhall"])
    n_veh = len(data["vehicles"])
    n_quiz = len(data["quiz"])
    codes_as_of = codes_state["as_of_date"]
    codes_checked = codes_state["data_updated"]

    # Top 4 S+ survivors for signature Hero strip
    aces = [s for s in data["survivors"] if s["tier"] == "S+" and s.get("icon")][:4]
    ace_html = "".join(
        f'<a class="ace-card" href="{BASE}tier-list/?survivor={escape(s["slug"], quote=True)}">'
        f'{icon_img(s["icon"], cls="", eager=True)}'
        f'<span class="ace-info"><strong>{escape(s["name"])}</strong><span>{escape(s["troop_type"])} · {s["troop_capacity_10s"]:,} Cap</span></span></a>'
        for s in aces
    )

    # Dispatch code preview (derived dynamically from codes_state)
    if active_codes:
        top_codes = active_codes[:3]
        code_rows = "".join(
            f'<li><span class="dispatch-code">{escape(c["code"])}</span>'
            f'<span class="dispatch-note">{"Reported thru " + escape(c["reported_expiry"]) if c.get("reported_expiry") else ("Expires " + escape(c["expires_at"][:10]) if c.get("expires_at") else "Added " + escape(c["added"]))}</span></li>'
            for c in top_codes
        )
        code_badge = f"{n_active} Tracked Active"
        code_cta = f"View All {n_active} Tracked Codes &amp; Steps"
    else:
        code_rows = '<li><span class="dispatch-code">No active codes right now</span><span class="dispatch-note">Check archive &amp; official Discord</span></li>'
        code_badge = "0 Active"
        code_cta = "Open Codes Archive &amp; Redeem Guide"

    # Build asymmetric command board from pages_manifest (card > 0)
    card_pages = sorted([p for p in pages_manifest["pages"] if p.get("card", 0) > 0], key=lambda x: x["card"])
    card_meta = {
        "codes": f"Live Codes · {n_active} Active",
        "tier-list": f"Tier List · {n_surv} Combat Heroes",
        "best-formations": f"Formations · {n_chem} Trios",
        "town-hall-requirements": f"Town Hall · Lv.1-{n_th}",
        "vehicles": f"Vehicles · {n_veh} Chassis",
        "pc-download-and-mods": "Platforms · PC + Mobile",
        "mystery-quiz-answers": f"Event Tool · {n_quiz} Answers",
    }
    cmd_cards = []
    for idx, pg in enumerate(card_pages):
        slug = pg["slug"]
        featured = " is-featured" if idx < 2 else ""
        thumb = pg.get("thumb") or f"/assets/{GAME}/icons/ezekiel.webp"
        tag = card_meta.get(slug, pg.get("section", "Guide"))
        cmd_cards.append(
            f'<a class="cmd-card{featured}" href="{BASE}{escape(slug, quote=True)}/">'
            f'{icon_img(thumb, cls="", eager=(idx < 2))}'
            f'<span class="cmd-body"><span class="cmd-tag">{escape(tag)}</span>'
            f'<strong>{escape(pg["title"])}</strong>'
            f'<p>{escape(pg["summary"])}</p></span></a>'
        )

    hero_w, hero_h = image_dims(f"/assets/{GAME}/promo/hero-outpost-1280.webp")

    # Updates strip derived from manifest latest pages + patch
    update_cards = "".join([
        f'<article class="update-card"><time datetime="{escape(codes_checked)}">{escape(codes_checked)}</time>'
        f'<h3><a href="{BASE}codes/">Codes Update ({n_active} Tracked Active)</a></h3>'
        f'<p>Status as of {escape(codes_as_of)} (list date {escape(codes_checked)}): {escape(active_codes[0]["code"]) + " leads the current drop" if active_codes else "no active codes listed"}.</p></article>',
        f'<article class="update-card"><time datetime="{escape(patch_date)}">{escape(patch_date)}</time>'
        f'<h3><a href="{BASE}pc-download-and-mods/">Patch v{escape(patch)} Live on iOS &amp; Android</a></h3>'
        f'<p>Updates Survivor Keepsake, Ruby Showdown, and Mining Frontier; official Windows client hosted on twds.elex.com.</p></article>',
        f'<article class="update-card"><time datetime="{escape(data["updated"])}">{escape(data["updated"])}</time>'
        f'<h3><a href="{BASE}tier-list/">{n_surv} Survivors &amp; {n_chem} Chemistry Trios Indexed</a></h3>'
        f'<p>Filter 10-star Power, Troop Capacity, Global Buffs, Town Hall 1-{n_th} costs, and {n_quiz} Mystery Quiz answers.</p></article>',
    ])

    faqs = [
        (
            "Can you play The Walking Dead: Survivors offline?",
            "No. The Walking Dead: Survivors is an always-online multiplayer strategy MMO with live clan territory, regional maps, and server-side accounts, so an active internet connection is required.",
        ),
        (
            "Is The Walking Dead: Survivors available on PC or Steam?",
            "There is no Steam version, but Elex distributes an official Windows PC installer directly from twds.elex.com alongside the official iOS and Android apps.",
        ),
        (
            "Which combat survivor is strongest at 10 stars?",
            "Ezekiel leads raw 10-star stats with 2,968,000 Power, 9,420 Troop Capacity, +160% Crew Boosts, and a +32% All Fighters Attack global buff, followed by the Fierce Defenders Melee trio (Defender Maggie, Inmate Tyreese, and Axel).",
        ),
        (
            "What is the best formation chemistry in The Walking Dead: Survivors?",
            "Fierce Defenders delivers the highest flat Chemistry bonus at +40% Melee Attack and Defense plus +1 Combat Speed, while The Whisperers (Melee), Violent Mind (Cavalry), and Tyrants (Sharpshooter) lead the +30% specialist trios.",
        ),
        (
            "How do you redeem gift codes in The Walking Dead: Survivors?",
            "Open the game, tap your profile avatar in the top-left corner, open Settings, tap the Redeem gift-box button, enter the code, and confirm to receive rewards in your mailbox.",
        ),
        (
            "Is The Walking Dead: Survivors the same game as No Man's Land?",
            "No. The Walking Dead: Survivors is an Elex / Galaxy Play base-building and clan strategy MMO (2021), whereas The Walking Dead: No Man's Land is a turn-based tactical RPG published by Deca.",
        ),
    ]

    main_html = f"""<main id="main" class="hub-main">
<section class="outpost-hero">
  <img class="outpost-hero-bg" src="/assets/{GAME}/promo/hero-outpost-1280.webp" width="{hero_w}" height="{hero_h}" alt="" loading="eager">
  <div class="outpost-hero-inner">
    <div class="hero-copy">
      <p class="hero-kicker"><span class="hero-tag">Unofficial Field Guide</span><span class="hero-meta">iOS · Android · Windows PC · Free (IAP) · v{escape(patch)} · <span class="hero-date">Updated {escape(data["updated"])}</span></span></p>
      <h1>The Walking Dead: Survivors Guide &amp; Wiki</h1>
      <p class="hero-lead">Copy {n_active} tracked gift codes, compare {n_surv} 10-star combat survivors across {n_chem} Formation Chemistry trios, plan Town Hall 1–{n_th} upgrades, and search all {n_quiz} Mystery Quiz answers.</p>
      <div class="hero-actions">
        <a class="hero-cta-primary" href="{BASE}codes/">Get {n_active} Tracked Codes</a>
        <a class="hero-cta-secondary" href="{BASE}tier-list/">Browse {n_surv} Survivors</a>
      </div>
      <div class="ace-strip" aria-label="Top S+ combat survivors">{ace_html}</div>
    </div>
    <aside class="dispatch-panel hub-preview" aria-label="Latest tracked gift codes">
      <div class="dispatch-head">
        <strong>Active Code Dispatch</strong>
        <span class="dispatch-count">{escape(code_badge)}</span>
      </div>
      <ul class="dispatch-list">{code_rows}</ul>
      <a class="dispatch-link" href="{BASE}codes/">{code_cta}</a>
    </aside>
  </div>
</section>

<div class="hub-band">
  <section id="guides" data-hub-entries>
    <h2>Outpost Command Guides</h2>
    <div class="command-board">{"".join(cmd_cards)}</div>
    <nav class="quick-jump" aria-label="Quick filters">
      <a href="{BASE}tier-list/?troop=Melee">Melee Heroes</a>
      <a href="{BASE}tier-list/?troop=Cavalry">Cavalry Heroes</a>
      <a href="{BASE}tier-list/?troop=Sharpshooter">Sharpshooters</a>
      <a href="{BASE}town-hall-requirements/?stage=Endgame">TH 19–25 Costs</a>
      <a href="{BASE}vehicles/?role=Economy">RV &amp; Bus Priority</a>
      <a href="{BASE}mystery-quiz-answers/">76 Quiz Answers</a>
    </nav>
  </section>

  <section id="updates">
    <h2>Latest Outpost Updates</h2>
    <div class="updates-strip">{update_cards}</div>
  </section>

  <section id="overview">
    <h2>About The Walking Dead: Survivors</h2>
    <div class="info-grid">
      <div class="info-card">
        <h3>Core Loop &amp; Troop Counter Triangle</h3>
        <p>Built on Robert Kirkman's comic series by Galaxy Play Technology and Elex, the game blends settlement expansion, walker tower defense, and cross-server clan warfare. Combat follows a hard counter triangle: <strong>Melee beats Sharpshooters</strong>, <strong>Sharpshooters beat Cavalry</strong>, and <strong>Cavalry beats Melee</strong>. Focusing fragments, tech, and vehicles into one main troop type outperforms split rosters.</p>
      </div>
      <div class="info-card">
        <h3>Official Platforms &amp; Patch v{escape(patch)}</h3>
        <p>Available free-to-play on iOS ({data["ios_ratings"]:,} US ratings, {data["ios_score"]}/5), Android ({escape(data["android_downloads"])} downloads, {data["android_ratings"]:,} ratings), Huawei AppGallery, and the {ext(data["official_links"]["website"], "official Elex Windows PC portal")}. Patch v{escape(patch)} ({escape(patch_date)}) updated Survivor Keepsake, Ruby Showdown, and Mining Frontier.</p>
      </div>
    </div>
  </section>

  {faq_section(faqs)}
</div>
</main>"""

    title = "The Walking Dead: Survivors Guide & Wiki (Codes & Tiers)"
    desc = (
        f"The Walking Dead: Survivors v{patch} hub: {n_active} tracked gift codes, {n_surv}-hero tier list, "
        f"{n_chem} chemistry formations, Town Hall 1-{n_th} costs, {n_veh} vehicles & {n_quiz} quiz answers."
    )
    html = shell(
        BASE, title, desc, main_html, f"/assets/{GAME}/promo/hero-outpost-800.webp",
        data_format="hub", is_hub=True, has_tools=False, faq_items=faqs
    )
    return html, faqs


def build_codes(data: dict, codes_state: dict):
    patch = data["patch"]
    active = codes_state["active"]
    expired = codes_state["expired"]
    n_active = len(active)
    n_expired = len(expired)
    as_of = codes_state["as_of_date"]
    checked = codes_state["data_updated"]
    replay_note = (
        f" · Historical replay view for {as_of} (source list {checked})"
        if codes_state["is_historical_replay"]
        else f" · Updated {checked}"
    )

    review_banner = ""
    if codes_state["needs_review"]:
        review_banner = (
            '<div class="warn-box"><p><strong>Scheduled manual re-check due:</strong> One or more tracked codes with no announced end date '
            'or a community-reported cutoff have passed their review target date. Test in-game and report expired entries via our Contact page.</p></div>'
        )

    if active:
        active_rows = []
        for c in active:
            status_bits = []
            if c.get("expires_at"):
                status_bits.append(f'<span class="status-pill pill-active">Expires {escape(c["expires_at"][:10])}</span>')
            elif c.get("reported_expiry"):
                status_bits.append(f'<span class="status-pill pill-active">Reported thru {escape(c["reported_expiry"])}</span>')
            else:
                status_bits.append('<span class="status-pill pill-active">No end date posted</span>')
            if c.get("overdue_review"):
                status_bits.append(' <span class="status-pill pill-warn">Needs re-check</span>')
            elif c.get("disputed"):
                status_bits.append(' <span class="status-pill pill-warn">Older drop · verify</span>')
            active_rows.append(
                f'<tr>'
                f'<td><span class="code-token">{escape(c["code"])}</span></td>'
                f'<td>{escape(c["category"])}</td>'
                f'<td>{escape(c["reward"])}</td>'
                f'<td>{escape(c["added"])}</td>'
                f'<td>{"".join(status_bits)}</td>'
                f'<td><button type="button" class="copy-btn" data-copy-code="{escape(c["code"], quote=True)}">Copy</button></td>'
                f'</tr>'
            )
        active_table = (
            f'<div class="table-wrap"><table class="data-table">'
            f'<thead><tr><th>Code</th><th>Type</th><th>Reported Reward</th><th>Added</th><th>Status</th><th>Action</th></tr></thead>'
            f'<tbody>{"".join(active_rows)}</tbody></table></div>'
        )
    else:
        active_table = (
            '<div class="table-wrap"><table class="data-table">'
            '<thead><tr><th>Code</th><th>Type</th><th>Reported Reward</th><th>Added</th><th>Status</th></tr></thead>'
            '<tbody><tr class="empty-row"><td colspan="5">0 active codes for this date window. Check the expired archive below or watch the official Discord for the next weekly drop.</td></tr></tbody></table></div>'
        )

    expired_rows = "".join(
        f'<tr><td><span class="code-token">{escape(c["code"])}</span></td>'
        f'<td>{escape(c["category"])}</td><td>{escape(c["reward"])}</td>'
        f'<td>{escape((c.get("expires_at") or c.get("expired_on") or "")[:10])}</td>'
        f'<td><span class="status-pill pill-expired">Expired</span></td></tr>'
        for c in expired
    )

    faqs = [
        (
            "Why does a code say invalid or expired in The Walking Dead: Survivors?",
            "Gift codes are case-sensitive, single-use per account, and often expire after a 7-day weekly window. Check for trailing spaces and confirm the code has not moved into the expired archive.",
        ),
        (
            "Is there a web redemption page for The Walking Dead: Survivors codes?",
            "Code entry happens inside the game under Profile Avatar > Settings > Redeem (gift box icon). Elex hosts the official top-up store at twds-pay.elex.com, while gift codes are redeemed directly in the client.",
        ),
        (
            "How often are new The Walking Dead: Survivors gift codes released?",
            "Weekly event codes typically drop around weekends or holiday campaigns on the official Discord server and Facebook fanpage, usually staying active for roughly one week.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("Codes", f"{BASE}codes/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Codes</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors Codes (December 2026)</h1>
  <p class="meta-line"><span class="meta-badge">{n_active} Active · {n_expired} Archived</span><span>Megabonk.org · Status {escape(as_of)}{escape(replay_note)} · Patch v{escape(patch)}</span></p>
</div>

<div class="answer-box">
  <p><strong>{n_active} tracked active codes</strong> are listed for {escape(as_of)} (snapshot {escape(checked)}). Codes below are community-tracked from PocketGamer's Dec 20, 2026 listing; community-reported cutoffs (such as TWD2521V through Dec 27, 2026) are marked as manual re-check dates rather than official UTC expirations, and retired drops stay separated in the {n_expired}-code archive below.</p>
</div>
{review_banner}
{active_table}

{toc_bar([("how-to-redeem", "How to Redeem"), ("where-to-find", "Official Channels"), ("expired-codes", f"Expired Archive ({n_expired})"), ("faq", "FAQ")])}

<section id="how-to-redeem">
  <h2>How to Redeem Gift Codes In-Game</h2>
  <ol class="step-list">
    <li>Launch <strong>The Walking Dead: Survivors</strong> on iOS, Android, or the official Windows PC client.</li>
    <li>Tap your <strong>Profile Avatar</strong> in the top-left corner of the camp screen.</li>
    <li>Open the <strong>Settings</strong> menu and select the <strong>Redeem</strong> option (gift-box icon).</li>
    <li>Paste one code from the table above (exact capitalization, no extra spaces) and tap <strong>Confirm</strong>.</li>
    <li>Collect your Rubies, speed-ups, and resource crates from your in-game <strong>Letters / Inventory</strong> tab.</li>
  </ol>
  <div class="info-grid">
    {fig(f"/assets/{GAME}/frames/camp-hud-overview.webp", "In-game camp HUD showing the top-left profile avatar icon, resource counters, and settlement buildings", eager=True)}
    {fig(f"/assets/{GAME}/frames/inventory-rubies-reward.webp", "In-game Inventory popup displaying a 200 Rubies reward item ready to claim")}
  </div>
</section>

<section id="where-to-find">
  <h2>Where New Codes Are Posted</h2>
  <p>New weekly and seasonal codes are published directly on the {ext(data["official_links"]["discord"], "official TWD: Survivors Discord server")} and official Facebook fanpage. For official web bundles and top-up perks, Elex operates the {ext(data["official_links"]["web_store"], "official TWD: Survivors Web Store")}.</p>
</section>

<section id="expired-codes">
  <h2>Expired Codes Archive ({n_expired} Retired Codes)</h2>
  <p>Older sites still list 2021–2025 codes as active. The {n_expired} codes below have passed their redemption window and are archived so you do not waste time re-entering them.</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Code</th><th>Type</th><th>Past Reward</th><th>Expired</th><th>Status</th></tr></thead>
    <tbody>{expired_rows}</tbody>
  </table></div>
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "The Walking Dead: Survivors Codes (December 2026)"
    desc = f"{n_active} tracked active The Walking Dead: Survivors gift codes as of {as_of} with one-click copy, Settings redeem steps, and {n_expired} archived expired codes."
    html = shell(
        f"{BASE}codes/", title, desc, main_html, f"/assets/{GAME}/frames/inventory-rubies-reward.webp",
        data_format="codes", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_tier_list(data: dict):
    patch = data["patch"]
    survivors = data["survivors"]
    n_surv = len(survivors)
    by_tier = {t: [s for s in survivors if s["tier"] == t] for t in ("S+", "S", "A", "B")}

    tier_rows = []
    for t in ("S+", "S", "A", "B"):
        chips = []
        for s in by_tier[t]:
            img = icon_img(s["icon"], cls="") if s.get("icon") else monogram(s["name"])
            chips.append(f'<a class="tier-chip" href="#surv-{escape(s["slug"], quote=True)}">{img}<span>{escape(s["name"])}</span></a>')
        tier_rows.append(
            f'<div class="tier-row"><div class="tier-label {tier_cls(t)}">{escape(t)}</div>'
            f'<div class="tier-chips">{"".join(chips)}</div></div>'
        )

    def fmt_pct(val):
        return f"{val:.1f}%" if val is not None else "Unknown"

    table_rows = []
    for idx, s in enumerate(sorted(survivors, key=lambda x: (tier_rank(x["tier"]), -x["power_10s"], x["name"]))):
        img = icon_img(s["icon"]) if s.get("icon") else monogram(s["name"])
        chems = ", ".join(s["chemistries"]) if s["chemistries"] else "Standalone / Flex"
        crew_str = f'{fmt_pct(s["crew_atk_pct"])} / {fmt_pct(s["crew_def_pct"])} / {fmt_pct(s["crew_hp_pct"])}'
        table_rows.append(
            f'<tr id="surv-{escape(s["slug"], quote=True)}" data-row="1" data-order="{idx}" '
            f'data-slug="{escape(s["slug"], quote=True)}" data-name="{escape(s["name"], quote=True)}" '
            f'data-tier="{escape(s["tier"], quote=True)}" data-troop="{escape(s["troop_type"], quote=True)}" '
            f'data-rarity="{escape(s["rarity"], quote=True)}" data-power="{s["power_10s"]}" data-cap="{s["troop_capacity_10s"]}">'
            f'<td><div class="entity-cell">{img}<strong>{escape(s["name"])}</strong></div></td>'
            f'<td><span class="tier-badge {tier_cls(s["tier"])}">{escape(s["tier"])}</span></td>'
            f'<td>{escape(s["rarity"])}</td>'
            f'<td>{escape(s["troop_type"])}</td>'
            f'<td>{s["power_10s"]:,}</td>'
            f'<td>{s["troop_capacity_10s"]:,}</td>'
            f'<td>{escape(crew_str)}</td>'
            f'<td>{escape(s["global_buff"])}</td>'
            f'<td>{escape(chems)}</td>'
            f'</tr>'
        )

    dev_rows = "".join(
        f'<tr><td><strong>{escape(d["name"])}</strong></td><td>{escape(d["specialty"])}</td><td>{escape(d["role"])}</td></tr>'
        for d in data["dev_survivors"]
    )

    faqs = [
        (
            "Who is the best overall survivor in The Walking Dead: Survivors?",
            "Ezekiel sits alone at the top of raw 10-star combat scaling with 2,968,000 Power, 9,420 Troop Capacity, 160% across all three Crew Boosts, and a +32% All Fighters Attack global buff.",
        ),
        (
            "Should F2P players invest in Legendary or Epic combat survivors first?",
            "Build one Epic Chemistry trio (Cowboy Posse or Berserkers) early for map clearing, then funnel all universal Legendary tokens into one specialist trio such as Love Triangle (Melee) or Fierce Defenders.",
        ),
        (
            "Do Global Buffs apply when a survivor is not in your active march?",
            "Yes. Global Buffs like Ezekiel's +32% All Fighters Attack or Defender Maggie's +22.4% All Fighters Attack boost your entire roster passively once unlocked and upgraded.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("Tier List", f"{BASE}tier-list/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Tier List</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors Tier List ({n_surv} Combat Heroes)</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Community-Reported Rankings</span><span>Ranked for PvP marches, 10-star stat caps &amp; Chemistry value · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>S+ Tier anchors:</strong> Ezekiel leads all 10-star scaling (2,968,000 Power, 9,420 Capacity, +32% Global Attack), followed by the Fierce Defenders Melee trio (Defender Maggie, Inmate Tyreese, Axel) at 1,256,000 Power and 128% Crew Boosts. Click any portrait below to jump straight to their full 10-star stat line.</p>
</div>

<div class="table-wrap"><table class="data-table">
  <thead><tr><th>Tier</th><th>Heroes</th><th>Meta Role</th><th>Headline Anchors</th></tr></thead>
  <tbody>
    <tr><td><span class="tier-badge tier-sp">S+</span></td><td>{len(by_tier["S+"])}</td><td>Highest 10-star scaling &amp; +40% Melee wall</td><td>Ezekiel, Defender Maggie, Inmate Tyreese, Axel</td></tr>
    <tr><td><span class="tier-badge tier-s">S</span></td><td>{len(by_tier["S"])}</td><td>Core Legendary +30% Chemistry trios</td><td>Negan, Governor, Beta, Alpha, Pamela, Seasoned Rick</td></tr>
    <tr><td><span class="tier-badge tier-a">A</span></td><td>{len(by_tier["A"])}</td><td>Flexible Legendary bridges &amp; mixed squads</td><td>Glenn, Dwight, John, Morgan, Errant Shane</td></tr>
    <tr><td><span class="tier-badge tier-b">B</span></td><td>{len(by_tier["B"])}</td><td>Early-game Epic starters &amp; map clearing</td><td>Rick, Shane, Lara, Zeke, Billy, Coach</td></tr>
  </tbody>
</table></div>

<div class="tier-grid" aria-label="Combat survivor tier rankings">{"".join(tier_rows)}</div>

{toc_bar([("goal-picks", "Best Picks by Goal"), ("roster-db", f"All {n_surv} Survivors (10-Star Stats)"), ("development-heroes", "Development Survivors"), ("faq", "FAQ")])}

<section id="goal-picks">
  <h2>Best Picks by Goal</h2>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
    <tbody>
      <tr><td><strong>#1 Overall Carry</strong></td><td>Ezekiel</td><td>2,968,000 Power, 9,420 Capacity, +32% Global Attack &amp; Elite Warriors synergy.</td><td>Slowest and costliest Legendary fragment path.</td></tr>
      <tr><td><strong>Best Melee Wall</strong></td><td>Defender Maggie, Inmate Tyreese, Axel</td><td>1,256,000 Power each + Fierce Defenders (+40% Melee Atk/Def, +1 Speed).</td><td>Requires maxing all three Legendaries to peak.</td></tr>
      <tr><td><strong>Best Cavalry Counter</strong></td><td>Negan, Governor, Call to Arms Dwight</td><td>Violent Mind (+30% Cavalry Def/HP, +1 Speed) punishes Melee-heavy servers.</td><td>Vulnerable to maxed Tyrants Sharpshooter rallies.</td></tr>
      <tr><td><strong>Best Sharpshooter Burst</strong></td><td>Governor, Pamela, Negan</td><td>Tyrants (+30% Sharpshooter Atk/HP, +1 Speed) melts Cavalry marches.</td><td>Fragile against top Fierce Defenders Melee walls.</td></tr>
      <tr><td><strong>Best F2P Legendary Path</strong></td><td>Abraham, Holly, Rosita</td><td>Love Triangle (+30% Melee Atk/Def, +1 Speed) uses more accessible shards.</td><td>Lower raw 10-star cap than Fierce Defenders.</td></tr>
    </tbody>
  </table></div>
</section>

<section id="roster-db">
  <h2>All {n_surv} Combat Survivors — 10-Star Stat Database</h2>
  <p>Filter all {n_surv} combat survivors ({sum(1 for s in survivors if s["rarity"] == "Legendary")} Legendary, {sum(1 for s in survivors if s["rarity"] == "Epic")} Epic) by troop type, tier, or rarity. Data: single-source community 10-star table (twds.wiki, Nov 2024 snapshot); S+–B tiers are editorial guide ratings combining 10-star scaling and Chemistry pairings, and missing source cells (Imogene Defense/Health) are marked Unknown rather than estimated.</p>
  <div class="filter-bar" data-filter-table="survivor-table" data-noun="survivors">
    <div class="filter-field">
      <label for="surv-search">Search survivor or buff</label>
      <input id="surv-search" type="search" data-filter-search placeholder="e.g. Ezekiel, Whisperers, Attack">
    </div>
    <div class="filter-field">
      <label for="surv-tier">Tier</label>
      <select id="surv-tier" data-filter-key="tier">
        <option value="all">All tiers</option>
        <option value="S+">S+ Tier</option>
        <option value="S">S Tier</option>
        <option value="A">A Tier</option>
        <option value="B">B Tier</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="surv-troop">Troop Type</label>
      <select id="surv-troop" data-filter-key="troop">
        <option value="all">All troop types</option>
        <option value="Melee">Melee</option>
        <option value="Cavalry">Cavalry</option>
        <option value="Sharpshooter">Sharpshooter</option>
        <option value="Combat">Combat (Flex)</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="surv-rarity">Rarity</label>
      <select id="surv-rarity" data-filter-key="rarity">
        <option value="all">All rarities</option>
        <option value="Legendary">Legendary</option>
        <option value="Epic">Epic</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="surv-sort">Sort by</label>
      <select id="surv-sort" data-sort-select>
        <option value="default">Tier + Power</option>
        <option value="power-desc">Highest 10-Star Power</option>
        <option value="cap-desc">Highest Troop Capacity</option>
        <option value="name-asc">Name (A-Z)</option>
      </select>
    </div>
    <button type="button" class="btn-reset" data-filter-reset>Reset</button>
  </div>
  <p id="survivor-table-count" class="result-count" aria-live="polite">Showing {n_surv} of {n_surv} survivors</p>
  <div class="table-wrap"><table id="survivor-table" class="data-table">
    <thead><tr><th>Survivor</th><th>Tier</th><th>Rarity</th><th>Type</th><th>10-Star Power</th><th>10-Star Capacity</th><th>Crew Atk/Def/HP</th><th>Global Buff</th><th>Chemistry Trio</th></tr></thead>
    <tbody>
      {"".join(table_rows)}
      <tr class="empty-row is-hidden"><td colspan="9">No survivors match the current filter. Click Reset to view all {n_surv} survivors.</td></tr>
    </tbody>
  </table></div>
</section>

<section id="development-heroes">
  <h2>Priority Development Survivors (Camp Economy)</h2>
  <p>Development survivors stay off the battlefield but save tens of millions of resources and weeks of timers on the push to Town Hall 25. Pair them with the <a href="{BASE}vehicles/">School Bus and RV vehicles</a>.</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Development Survivor</th><th>Specialty</th><th>Why Level Early</th></tr></thead>
    <tbody>{dev_rows}</tbody>
  </table></div>
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "The Walking Dead: Survivors Tier List (44 Heroes)"
    desc = f"Community-reported The Walking Dead: Survivors tier list & 10-star database covering {n_surv} combat survivors, Ezekiel scaling, and Development picks."
    html = shell(
        f"{BASE}tier-list/", title, desc, main_html, f"/assets/{GAME}/icons/ezekiel.webp",
        data_format="tier", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_formations(data: dict):
    patch = data["patch"]
    builds = data["featured_builds"]
    chems = data["chemistries"]
    troops = data["troops"]
    n_chem = len(chems)
    n_troops = len(troops)

    build_cards = []
    for b in builds:
        members_html = "".join(
            f'<div class="trio-member">{icon_img(f"/assets/{GAME}/icons/{ms}.webp", cls="", eager=True)}<span>{escape(mn)}</span></div>'
            for mn, ms in zip(b["members"], b["member_slugs"])
        )
        build_cards.append(
            f'<article class="loadout" id="build-{escape(b["slug"], quote=True)}">'
            f'<div class="loadout-head"><h3>{escape(b["name"])}</h3><span class="tier-badge {tier_cls(b["tier"])}">{escape(b["tier"])} · {escape(b["troop_type"])}</span></div>'
            f'<div class="trio-row">{members_html}</div>'
            f'<p class="loadout-meta"><strong>Chemistry:</strong> {escape(b["chemistry"])}</p>'
            f'<p class="loadout-meta"><strong>Why it wins:</strong> {escape(b["summary"])}</p>'
            f'<p class="loadout-meta"><strong>Recommended Vehicle:</strong> {escape(b["vehicle"])}</p>'
            f'<p class="loadout-meta"><strong>F2P / Budget Alternative:</strong> {escape(b["f2p_swap"])}</p>'
            f'</article>'
        )

    chem_rows = []
    for idx, c in enumerate(chems):
        portraits = "".join(
            f'<span class="entity-cell">{icon_img(f"/assets/{GAME}/icons/{ms}.webp")}<span>{escape(mn)}</span></span>'
            for mn, ms in zip(c["members"], c["member_slugs"])
        )
        chem_rows.append(
            f'<tr data-row="1" data-order="{idx}" data-slug="{escape(c["slug"], quote=True)}" '
            f'data-name="{escape(c["title"], quote=True)}" data-troop="{escape(c["troop_type"], quote=True)}" data-tier="{escape(c["tier"], quote=True)}">'
            f'<td><strong>{escape(c["title"])}</strong><br><span class="tier-badge {tier_cls(c["tier"])}">{escape(c["tier"])}</span></td>'
            f'<td>{escape(c["troop_type"])}</td>'
            f'<td>{portraits}</td>'
            f'<td>{escape(c["bonus_2"])}</td>'
            f'<td><strong>{escape(c["bonus_3"])}</strong></td>'
            f'</tr>'
        )

    troop_rows = []
    for idx, t in enumerate(troops):
        troop_rows.append(
            f'<tr data-row="1" data-order="{idx}" data-troop="{escape(t["troop_type"], quote=True)}" data-level="{t["tier"]}">'
            f'<td><strong>{escape(t["troop_type"])} T{t["tier"]}</strong></td>'
            f'<td>{t["power"]}</td>'
            f'<td>{t["attack"]}</td>'
            f'<td>{t["defense"]}</td>'
            f'<td>{t["health"]}</td>'
            f'<td>{t["speed"]}</td>'
            f'<td>{t["load"]}</td>'
            f'<td>{escape(t["building"])} Lv.{t["building_level"]}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "What is the troop counter triangle in The Walking Dead: Survivors?",
            "Melee fighters counter Sharpshooters, Sharpshooters counter Cavalry, and Cavalry counters Melee. Match your main formation and tech tree to one troop type rather than splitting upgrades evenly.",
        ),
        (
            "Why does +1 Combat Speed matter so much on 3-hero Chemistry?",
            "Every +30% and +40% Legendary 3-survivor Chemistry grants +1 Combat Speed, letting your formation cast active combat skills before slower mixed squads in PvP exchanges.",
        ),
        (
            "What is the best F2P formation if I do not have Fierce Defenders or Tyrants?",
            "Start with Love Triangle (Abraham, Holly, Rosita) for +30% Melee Attack & Defense +1 Speed, or Prison Recon (Michonne, Glenn, Militia Rick) if your early Legendary shards are split across troop types.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("Best Formations", f"{BASE}best-formations/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Best Formations</span></div>
<div class="page-head">
  <h1>Best Formations &amp; Survivor Chemistry in The Walking Dead: Survivors</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · {n_chem} Chemistry Trios</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Pick one mono-troop Chemistry trio and stick to it:</strong> <strong>Fierce Defenders</strong> (+40% Melee Atk/Def +1 Speed) and <strong>The Whisperers</strong> (+30% Melee Atk/HP) dominate Melee; <strong>Violent Mind</strong> (+30% Cavalry Def/HP) counters Melee; <strong>The Tyrants</strong> (+30% Sharpshooter Atk/HP) counters Cavalry.</p>
</div>

<div class="table-wrap"><table class="data-table">
  <thead><tr><th>Troop Class</th><th>Counters</th><th>Top Chemistry Trio</th><th>3-Hero Bonus</th></tr></thead>
  <tbody>
    <tr><td><strong>Melee</strong></td><td>Beats Sharpshooters</td><td>Fierce Defenders / The Whisperers</td><td>+40% Atk &amp; Def (+1 Speed) / +30% Atk &amp; HP</td></tr>
    <tr><td><strong>Cavalry</strong></td><td>Beats Melee</td><td>Violent Mind / Elite Warriors</td><td>+30% Def &amp; HP (+1 Speed) / +30% Atk &amp; HP</td></tr>
    <tr><td><strong>Sharpshooter</strong></td><td>Beats Cavalry</td><td>Tyrants / Freedom Fighters</td><td>+30% Atk &amp; HP (+1 Speed) / +30% Def &amp; HP</td></tr>
  </tbody>
</table></div>

<div class="loadout-grid">{"".join(build_cards)}</div>

{toc_bar([("upgrade-order", "Upgrade & Stage Plan"), ("all-chemistry", f"All {n_chem} Chemistry Trios"), ("troop-stats", "T1–T10 Troop Stats"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}

<section id="upgrade-order">
  <h2>Stage-by-Stage Formation Progression</h2>
  <ol class="step-list">
    <li><strong>Early Game (Town Hall 1–12):</strong> Run an Epic 3-hero synergy like <em>Cowboy Posse</em> (Rick, Zeke, Billy) or <em>Berserkers</em> while unlocking Square queues 1–3. Do not spend universal Legendary fragments on filler heroes.</li>
    <li><strong>Mid Game (Town Hall 13–18):</strong> Commit to one troop counter lane (Melee via <em>Love Triangle</em> or <em>The Whisperers</em> is the smoothest F2P ramp). Focus matching barracks (Fire Station, Police Station, or Stables) and <a href="{BASE}vehicles/">Economy Vehicles (School Bus / RV)</a>.</li>
    <li><strong>Endgame (Town Hall 19–25):</strong> Push your core trio toward 10 stars alongside a matching War Cart and T9–T10 troops. Pair <strong>Ezekiel</strong> (+32% Global Attack at 10-Star) into your roster for passive account-wide scaling.</li>
  </ol>
</section>

<section id="all-chemistry">
  <h2>All {n_chem} Survivor Formation Chemistry Trios</h2>
  <p>Data: community Formation Chemistry table (twds.wiki, Nov 2025 snapshot, cross-checked against strategy guides).</p>
  <div class="filter-bar" data-filter-table="chem-table" data-noun="chemistry formations">
    <div class="filter-field">
      <label for="chem-search">Search trio or survivor</label>
      <input id="chem-search" type="search" data-filter-search placeholder="e.g. Negan, Whisperers, Rick">
    </div>
    <div class="filter-field">
      <label for="chem-troop">Troop Type</label>
      <select id="chem-troop" data-filter-key="troop">
        <option value="all">All troop types</option>
        <option value="Melee">Melee (4)</option>
        <option value="Sharpshooter">Sharpshooter (3)</option>
        <option value="Cavalry">Cavalry (3)</option>
        <option value="Any">Any / Mixed (5)</option>
      </select>
    </div>
    <button type="button" class="btn-reset" data-filter-reset>Reset</button>
  </div>
  <p id="chem-table-count" class="result-count" aria-live="polite">Showing {n_chem} of {n_chem} chemistry formations</p>
  <div class="table-wrap"><table id="chem-table" class="data-table">
    <thead><tr><th>Chemistry</th><th>Troop</th><th>Required 3 Survivors</th><th>2-Hero Bonus</th><th>3-Hero Full Bonus</th></tr></thead>
    <tbody>
      {"".join(chem_rows)}
      <tr class="empty-row is-hidden"><td colspan="5">No chemistry formations match that filter. Click Reset to view all {n_chem} trios.</td></tr>
    </tbody>
  </table></div>
</section>

<section id="troop-stats">
  <h2>T1–T10 Troop Stats &amp; Counter Reference ({n_troops} Tiers)</h2>
  <p><strong>Counter rule:</strong> Melee beats Sharpshooters, Sharpshooters beat Cavalry, and Cavalry beats Melee. Every T10 troop reaches 224 individual Power once its training building hits Level 25. Data: community troop stat table (twds.wiki, Sep 2024 snapshot, cross-checked against community strategy guides).</p>
  <div class="filter-bar" data-filter-table="troop-table" data-noun="troop tiers">
    <div class="filter-field">
      <label for="troop-type">Filter Troop Class</label>
      <select id="troop-type" data-filter-key="troop">
        <option value="all">All 3 troop classes</option>
        <option value="Melee">Melee (Fire Station)</option>
        <option value="Sharpshooter">Sharpshooter (Police Station)</option>
        <option value="Cavalry">Cavalry (Stables)</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="troop-sort">Sort by</label>
      <select id="troop-sort" data-sort-select>
        <option value="default">Class &amp; Tier</option>
        <option value="level-desc">Highest Tier (T10 first)</option>
        <option value="level-asc">Lowest Tier (T1 first)</option>
      </select>
    </div>
    <button type="button" class="btn-reset" data-filter-reset>Reset</button>
  </div>
  <p id="troop-table-count" class="result-count" aria-live="polite">Showing {n_troops} of {n_troops} troop tiers</p>
  <div class="table-wrap"><table id="troop-table" class="data-table">
    <thead><tr><th>Troop</th><th>Power</th><th>Attack</th><th>Defense</th><th>Health</th><th>Speed</th><th>Load</th><th>Unlock Building</th></tr></thead>
    <tbody>
      {"".join(troop_rows)}
      <tr class="empty-row is-hidden"><td colspan="8">No troop tiers match that filter.</td></tr>
    </tbody>
  </table></div>
</section>

<section id="mistakes">
  <h2>Common Formation Mistakes to Avoid</h2>
  <ul>
    <li><strong>Splitting universal tokens across all three troop classes:</strong> One maxed mono-type Formation 1 with +30%–40% Chemistry and focused tech beats three half-built marches.</li>
    <li><strong>Breaking 3-hero Chemistry for raw power score:</strong> Dropping the third Chemistry partner forfeits +1 Combat Speed and 18%–28% bonus stats, often causing slower skill casts in PvP.</li>
    <li><strong>Mismatching War Carts and troop types:</strong> Always pair your main formation with a matching War Cart bonus from our <a href="{BASE}vehicles/">Vehicles &amp; War Carts guide</a>.</li>
  </ul>
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "Best Formations & Chemistry in TWD: Survivors"
    desc = f"Top Melee, Cavalry & Sharpshooter formations, all {n_chem} Survivor Chemistry trios (+1 Combat Speed), F2P swaps, and T1-T10 troop stats."
    html = shell(
        f"{BASE}best-formations/", title, desc, main_html, f"/assets/{GAME}/icons/defender-maggie.webp",
        data_format="build", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_townhall(data: dict):
    patch = data["patch"]
    th = data["townhall"]
    n_th = len(th)

    rows = []
    for idx, r in enumerate(th):
        ms = f'<br><small>{escape(r["milestone"])}</small>' if r["milestone"] else ""
        rows.append(
            f'<tr data-row="1" data-order="{idx}" data-level="{r["level"]}" data-stage="{escape(r["stage"], quote=True)}">'
            f'<td><strong>TH {r["level"]}</strong>{ms}</td>'
            f'<td>{escape(r["th_req"])}</td>'
            f'<td>Wall {escape(r["wall_lvl"])}</td>'
            f'<td>{escape(r["wall_req"])}</td>'
            f'<td>{escape(r["time"])}</td>'
            f'<td>{escape(r["veggies"])}</td>'
            f'<td>{escape(r["water"])}</td>'
            f'<td>{escape(r["lumber"])}</td>'
            f'<td>{escape(r["meat"])}</td>'
            f'<td>{escape(r["bullets"])}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "What buildings are required for Town Hall 25 in The Walking Dead: Survivors?",
            "Town Hall 25 requires Square Lv.24, Broadcast Station Lv.24, and Wall Lv.24 (which itself requires Fire Station, Police Station, and Stable all at Lv.24), plus 66.7M Veggies, 66.7M Water, 44.5M Lumber, 33.3M Meat, and 71.8M Bullets.",
        ),
        (
            "When do you unlock extra march queues via the Square?",
            "The Square unlocks additional march formations at Town Hall Levels 2, 7, 12, and 18. Pushing directly to TH 18 unlocks your fourth march queue for gathering and rallies.",
        ),
        (
            "What is the best base layout for Settlement Siege?",
            "Use a closed outer building ring with Watchtowers positioned along the perimeter and an inner buffer gap so incoming walkers spend maximum travel time under overlapping tower fire.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("Town Hall 1-25", f"{BASE}town-hall-requirements/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Town Hall Requirements</span></div>
<div class="page-head">
  <h1>Town Hall 1–25 Upgrade Requirements &amp; Base Layout</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Complete Lv.1–{n_th} Table</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Fastest path to TH 25:</strong> Keep your <strong>Wall</strong> and <strong>Square</strong> paired with every Town Hall tier from Lv.12 onward, plan ahead for TH 25's hard prerequisites (<strong>Square 24, Broadcast Station 24, and Wall 24</strong>—which requires Fire Station, Police Station, and Stable Lv.24), and keep Hospital upgraded as a practical combat-sustain priority alongside the <a href="{BASE}vehicles/">School Bus vehicle</a> and Samantha.</p>
</div>

<div class="filter-bar" data-filter-table="th-table" data-noun="Town Hall levels">
  <div class="filter-field">
    <label for="th-search">Search building or level</label>
    <input id="th-search" type="search" data-filter-search placeholder="e.g. Hospital, Broadcast, 25">
  </div>
  <div class="filter-field">
    <label for="th-stage">Progression Stage</label>
    <select id="th-stage" data-filter-key="stage">
      <option value="all">All Levels (1–25)</option>
      <option value="Early">Early (Lv.1–10)</option>
      <option value="Mid">Mid (Lv.11–18)</option>
      <option value="Endgame">Endgame (Lv.19–25)</option>
    </select>
  </div>
  <div class="filter-field">
    <label for="th-sort">Sort Order</label>
    <select id="th-sort" data-sort-select>
      <option value="level-asc">Level 1 to 25</option>
      <option value="level-desc">Level 25 to 1</option>
    </select>
  </div>
  <button type="button" class="btn-reset" data-filter-reset>Reset</button>
</div>
<p id="th-table-count" class="result-count" aria-live="polite">Showing {n_th} of {n_th} Town Hall levels</p>
<p>Data: community Town Hall &amp; Wall upgrade table (twds.wiki, Mar 2023 snapshot, cross-checked against community tracking sheets).</p>
<div class="table-wrap"><table id="th-table" class="data-table">
  <thead><tr><th>TH Level</th><th>Town Hall Prereqs</th><th>Wall</th><th>Wall Prereqs</th><th>Base Time</th><th>Veggies</th><th>Water</th><th>Lumber</th><th>Meat</th><th>Bullets</th></tr></thead>
  <tbody>
    {"".join(rows)}
    <tr class="empty-row is-hidden"><td colspan="10">No Town Hall levels match that filter. Click Reset to show all {n_th} levels.</td></tr>
  </tbody>
</table></div>

{toc_bar([("milestones", "Key Unlock Milestones"), ("base-layout", "Best Base Layout (Siege)"), ("power-tips", "How to Increase Power Fast"), ("faq", "FAQ")])}

<section id="milestones">
  <h2>Key Town Hall &amp; Square Milestones</h2>
  <div class="info-grid">
    <div class="info-card">
      <h3>March Queues (Square Unlocks)</h3>
      <p>Extra march queues unlock at <strong>TH 2, TH 7, TH 12, and TH 18</strong>. Reaching TH 18 before stalling on optional production buildings lets you farm four resource tiles simultaneously and sustain late-game Bullet costs.</p>
    </div>
    <div class="info-card">
      <h3>TH 25 Wall Bottleneck Warning</h3>
      <p>Wall Lv.24 requires <strong>Fire Station Lv.24, Police Station Lv.24, and Stable Lv.24</strong> simultaneously. Start bringing your two secondary barracks up around TH 21–22 so they do not freeze your TH 25 push for weeks.</p>
    </div>
  </div>
</section>

<section id="base-layout">
  <h2>Best Base Layout for Settlement Siege</h2>
  <ol class="step-list">
    <li><strong>Close the outer perimeter ring:</strong> Arrange non-essential storage and production buildings into an unbroken outer wall so walker waves must path around the perimeter instead of cutting straight to your center.</li>
    <li><strong>Overlap Watchtower coverage:</strong> Place Watchtowers just inside the ring corners so every walker path stays under overlapping fire while bottlenecked.</li>
    <li><strong>Leave an inner kiting corridor:</strong> Keep a clean spacing lane between the outer ring and inner combat core so frontline defenders engage weakened waves rather than fresh clumps.</li>
  </ol>
  {fig(f"/assets/{GAME}/frames/camp-hud-overview.webp", "In-game settlement view showing camp buildings, defensive layout, and active construction progress")}
</section>

<section id="power-tips">
  <h2>How to Increase Power Without Wasting Speed-Ups</h2>
  <ul>
    <li><strong>Upgrade construction reducers before TH 18+:</strong> Level <strong>Samantha</strong> (Development survivor) and the <strong>School Bus</strong> vehicle before starting multi-week upgrades to cut tens of millions of Veggies, Water, Lumber, and Meat.</li>
    <li><strong>Train one primary troop tier to T9–T10:</strong> Troop count and higher-tier unlocks (Fire Station / Police Station / Stables Lv.25) account for the largest permanent power spikes alongside 10-star <a href="{BASE}tier-list/">Combat Survivors</a>.</li>
  </ul>
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "Town Hall 1-25 Requirements & Base Layout (TWD: Survivors)"
    desc = f"Complete Town Hall 1-{n_th} and Wall prerequisites, exact resource costs, base build times, Square march queues, and Settlement Siege layout tips."
    html = shell(
        f"{BASE}town-hall-requirements/", title, desc, main_html, f"/assets/{GAME}/frames/camp-hud-overview.webp",
        data_format="other", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_vehicles(data: dict):
    patch = data["patch"]
    vehs = data["vehicles"]
    n_veh = len(vehs)

    rows = []
    for idx, v in enumerate(vehs):
        rows.append(
            f'<tr data-row="1" data-order="{idx}" data-slug="{escape(v["slug"], quote=True)}" '
            f'data-name="{escape(v["name"], quote=True)}" data-role="{escape(v["role"], quote=True)}" data-steel="{v["steel"]}">'
            f'<td><strong>{escape(v["name"])}</strong></td>'
            f'<td>{escape(v["role"])}</td>'
            f'<td>{v["copper"]:,}</td>'
            f'<td>{v["iron"]:,}</td>'
            f'<td>{v["steel"]:,}</td>'
            f'<td>{v["total_materials"]:,}</td>'
            f'<td>{escape(v["note"])}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "Which vehicle should you upgrade first in The Walking Dead: Survivors?",
            "Upgrade the School Bus (construction cost reduction, excluding Bullets) and the RV (research cost reduction, excluding Bullets) first. Both cost only 159,955 Steel compared to 469,958 Steel for endgame combat trucks.",
        ),
        (
            "How do War Carts differ from standard garage vehicles?",
            "Unlocked from Season 3 onward via the War Workshop, War Carts equip Cart, Wheels, and Draft Animals pieces, provide passive global buffs simply by being owned, and trigger active combat skills when slotted into a formation.",
        ),
        (
            "Can you reset War Cart upgrade materials?",
            "Yes. The War Workshop lets you spend Rubies to reset a War Weapon back to Level 1 and refund the upgrading and equipment materials invested into it.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("Vehicles & War Carts", f"{BASE}vehicles/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Vehicles &amp; War Carts</span></div>
<div class="page-head">
  <h1>Best Vehicles &amp; War Carts Guide ({n_veh} Vehicles Compared)</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Copper / Iron / Steel Costs</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Upgrade order for every account:</strong> Skip heavy investment in the starter Carriage, max <strong>School Bus</strong> (cuts building costs) and <strong>RV</strong> (cuts research costs) first at 159,955 Steel each, then commit your 469,958-Steel endgame budget to one primary PvP chassis (<strong>Police Truck</strong>, <strong>War Chariot</strong>, <strong>Battle Truck</strong>, or <strong>Burn Truck</strong>) matched to your main <a href="{BASE}best-formations/">Formation Chemistry</a>.</p>
</div>

<div class="filter-bar" data-filter-table="vehicle-table" data-noun="vehicles">
  <div class="filter-field">
    <label for="veh-search">Search vehicle</label>
    <input id="veh-search" type="search" data-filter-search placeholder="e.g. School Bus, RV, Police">
  </div>
  <div class="filter-field">
    <label for="veh-role">Role</label>
    <select id="veh-role" data-filter-key="role">
      <option value="all">All roles ({n_veh})</option>
      <option value="Economy">Economy (School Bus / RV)</option>
      <option value="Endgame Combat">Endgame Combat (4)</option>
      <option value="Mid Combat">Mid Combat (2)</option>
      <option value="Starter">Starter (Carriage)</option>
    </select>
  </div>
  <div class="filter-field">
    <label for="veh-sort">Sort by</label>
    <select id="veh-sort" data-sort-select>
      <option value="default">Default Order</option>
      <option value="steel-asc">Lowest Steel Cost</option>
      <option value="steel-desc">Highest Steel Cost</option>
      <option value="name-asc">Name (A-Z)</option>
    </select>
  </div>
  <button type="button" class="btn-reset" data-filter-reset>Reset</button>
</div>
<p id="vehicle-table-count" class="result-count" aria-live="polite">Showing {n_veh} of {n_veh} vehicles</p>
<p>Data: single-source community vehicle database (twds.wiki, Sep 2024 snapshot).</p>
<div class="table-wrap"><table id="vehicle-table" class="data-table">
  <thead><tr><th>Vehicle</th><th>Role</th><th>Copper</th><th>Iron</th><th>Steel</th><th>Total Mats</th><th>Upgrade Priority</th></tr></thead>
  <tbody>
    {"".join(rows)}
    <tr class="empty-row is-hidden"><td colspan="7">No vehicles match that filter. Click Reset to view all {n_veh} vehicles.</td></tr>
  </tbody>
</table></div>

{toc_bar([("economy-vs-combat", "RV vs School Bus"), ("war-carts", "War Carts System"), ("faq", "FAQ")])}

<section id="economy-vs-combat">
  <h2>Why School Bus &amp; RV Beat Early Combat Trucks</h2>
  <div class="info-grid">
    <div class="info-card">
      <h3>School Bus — Construction Saver</h3>
      <p>Costs <strong>100,202 Copper / 236,913 Iron / 159,955 Steel</strong> (497,070 total materials) and lowers construction costs across all non-Bullet resources—paying itself back rapidly during the <a href="{BASE}town-hall-requirements/">Town Hall 18–25 climb</a>.</p>
    </div>
    <div class="info-card">
      <h3>RV — Research Saver</h3>
      <p>Shares the exact same <strong>497,070 total material cost</strong> as the School Bus and cuts non-Bullet Research Lab costs before you hit the steepest T8–T10 military tech nodes.</p>
    </div>
  </div>
  {fig(f"/assets/{GAME}/frames/school-bus-combat-frame.webp", "In-game highway lane combat frame showing approaching walkers and incoming projectiles along the road", eager=True)}
</section>

<section id="war-carts">
  <h2>War Carts: Equipment, Upgrading &amp; Reset Rules</h2>
  <p>Starting in Season 3, the <strong>War Workshop</strong> unlocks War Carts (War Weapons) with three equipment slots: <strong>Cart, Wheels, and Draft Animals</strong>. Vehicle material totals above come from the single-source community twds.wiki vehicle database (Sep 2024 snapshot), and the official War Carts instructional screens below document v5.9.0 UI mechanics.</p>
  <ul>
    <li><strong>Level vs. Star upgrades:</strong> Spend War Weapon XP (WXP) and Weapon Cleaning Sets to raise level bonuses (Attack, Defense, Health), and spend War Weapon Fragments to increase Star rank and skill levels.</li>
    <li><strong>Focus one main War Cart:</strong> Match your primary War Cart's chemistry/troop passive to your main PvP squad instead of spreading fragments evenly.</li>
    <li><strong>Ruby Reset safety net:</strong> If you pivot troop classes later, War Carts can be reset to Lv.1 with Rubies to recover invested upgrade and equipment items.</li>
  </ul>
  <div class="info-grid">
    {fig(f"/assets/{GAME}/frames/war-carts-upgrading.webp", "Official v5.9.0 War Carts Upgrading instructional graphic displaying Level and Star upgrade UI panels")}
    {fig(f"/assets/{GAME}/frames/war-carts-equipment.webp", "Official v5.9.0 War Carts Equipment instructional graphic showing Cart, Wheels, and Draft Animals slots")}
  </div>
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "Best Vehicles & War Carts Guide (TWD: Survivors)"
    desc = f"Upgrade material costs (Copper, Iron, Steel) for all {n_veh} vehicles in The Walking Dead: Survivors, RV vs School Bus priority, and War Carts guide."
    html = shell(
        f"{BASE}vehicles/", title, desc, main_html, f"/assets/{GAME}/frames/war-carts-upgrading.webp",
        data_format="other", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_pc_download_mods(data: dict):
    patch = data["patch"]
    plats = data["platforms"]

    plat_rows = []
    for p in plats:
        sz = f"{p['size_mb']:.1f} MB" if p["size_mb"] is not None else "Store-managed"
        plat_rows.append(
            f'<tr><td><strong>{escape(p["platform"])}</strong></td>'
            f'<td>{escape(p["available"])}</td>'
            f'<td>{escape(p["price"])}</td>'
            f'<td>{escape(sz)}</td>'
            f'<td>{escape(p["version"])}</td>'
            f'<td>{escape(p["notes"])}</td></tr>'
        )

    faqs = [
        (
            "Does The Walking Dead: Survivors have an official PC version?",
            "Yes. Elex provides an official Windows PC client installer (twdsetup.exe, 34.8 MB bootstrapper) directly on twds.elex.com. There is no Steam release.",
        ),
        (
            "Can I play The Walking Dead: Survivors offline?",
            "No. All settlement progress, clan wars, regional maps, and resource balances are stored server-side, so an active internet connection is mandatory.",
        ),
        (
            "Do unlimited money or unlimited gems Mod APKs work?",
            "No. Currencies such as Rubies and resources are validated on Elex servers. Third-party Mod APKs cannot grant real server-side currency and carry high malware and permanent account-ban risks.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("PC Download & Mods", f"{BASE}pc-download-and-mods/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>PC Download &amp; Mod Safety</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors PC Download, Platforms &amp; Mod Safety</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Official Windows + Mobile</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Official platform verdict:</strong> Play free on <strong>iOS</strong> (v{escape(patch)}, 916.3 MB), <strong>macOS with Apple Silicon M1+</strong> (macOS 12.0+ via App Store), <strong>Android</strong> (Google Play &amp; Huawei AppGallery), or Windows PC using Elex's <strong>official PC client</strong> on {ext(data["official_links"]["website"], "twds.elex.com")} (34.8 MB installer). There is <strong>no Steam, PS5, Xbox, Switch, or offline mode</strong>, and unofficial Mod APKs carry serious account-ban and malware risks.</p>
</div>

<div class="table-wrap"><table class="data-table">
  <thead><tr><th>Platform</th><th>Status</th><th>Price</th><th>Download Size</th><th>Verified Build</th><th>Key Details</th></tr></thead>
  <tbody>{"".join(plat_rows)}</tbody>
</table></div>

{toc_bar([("pc-install", "Official PC Install"), ("online-multiplayer", "Online & Multiplayer"), ("mod-apk-risks", "Mod APK Risks & Safe Rubies"), ("faq", "FAQ")])}

<section id="pc-install">
  <h2>How to Download the Official Windows PC Client</h2>
  <ol class="step-list">
    <li>Open the {ext(data["official_links"]["website"], "official Elex TWD: Survivors portal")} in your Windows browser.</li>
    <li>Click the green <strong>PLAY ON PC — ONLY FOR WINDOWS</strong> button in the hero bar to download the official 34.8 MB installer (<code>twdsetup.exe</code>).</li>
    <li>Run the installer, allow the client to pull the current game files, and sign in with your linked account so your mobile settlement progress stays synced.</li>
    <li>On <strong>Apple Silicon Macs (M1 or later, macOS 12.0+)</strong>, install the official iOS/iPadOS build directly through the Mac App Store instead of running an emulator. On Intel Macs or Android containers, install only from the {ext(data["official_links"]["google_play"], "official Google Play listing")} rather than sideloading third-party APKs.</li>
  </ol>
  {fig(f"/assets/{GAME}/frames/pc-official-portal.webp", "Official Elex portal desktop capture showing the Play on PC Only for Windows button alongside App Store and Google Play links", eager=True)}
</section>

<section id="online-multiplayer">
  <h2>Online-Only Rules, Multiplayer &amp; Region Switching</h2>
  <div class="info-grid">
    <div class="info-card">
      <h3>Multiplayer &amp; Clan Co-op</h3>
      <p>Yes—the game is an always-online multiplayer strategy MMO. You join global Clans with built-in chat translation, reinforce allies during rallies, and fight cross-server seasonal campaigns. Playing offline is not supported.</p>
    </div>
    <div class="info-card">
      <h3>Playing With Friends on the Same Region</h3>
      <p>To join the same clan as a friend, both accounts must be in the same Region. New accounts can use Cross-Region Relocation rules during eligible migration windows; always check your target server's Season bracket before relocating.</p>
    </div>
  </div>
</section>

<section id="mod-apk-risks">
  <h2>Why "Unlimited Rubies" Mod APKs Are Risky &amp; Safe Ways to Earn Resources</h2>
  <div class="warn-box">
    <p><strong>Security &amp; Account Risk Warning:</strong> Because The Walking Dead: Survivors runs as an online multiplayer MMO with server-hosted account progression, unofficial "Mod APK" or "Mod Menu" downloads promising unlimited Rubies cannot reliably unlock legitimate server resources and violate publisher terms—exposing devices to adware/malware and putting accounts at high risk of suspension or permanent ban.</p>
  </div>
  <ul>
    <li><strong>Redeem weekly gift codes:</strong> Claim free Rubies, speed-ups, and crates from our <a href="{BASE}codes/">tracked active gift codes page</a>.</li>
    <li><strong>Answer Exploration Event quizzes:</strong> Grab fast event rewards using our <a href="{BASE}mystery-quiz-answers/">76-question Mystery Quiz lookup</a>.</li>
    <li><strong>Cut upgrade bills legally:</strong> Prioritize the <a href="{BASE}vehicles/">School Bus and RV vehicles</a> alongside Development survivors Samantha and Inventor Eugene to save tens of millions of resources on the road to Town Hall 25.</li>
  </ul>
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "The Walking Dead: Survivors PC Download & Mod Safety"
    desc = f"Official Windows PC client (twdsetup.exe), iOS v{patch} & Android requirements, online multiplayer rules, and why Mod APKs risk bans."
    html = shell(
        f"{BASE}pc-download-and-mods/", title, desc, main_html, f"/assets/{GAME}/frames/pc-official-portal.webp",
        data_format="platform", has_tools=False, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_quiz(data: dict):
    patch = data["patch"]
    quiz = data["quiz"]
    n_quiz = len(quiz)
    n_mech = sum(1 for q in quiz if q["category"] == "Game Mechanics")
    n_lore = n_quiz - n_mech

    rows = []
    for idx, q in enumerate(quiz):
        rows.append(
            f'<tr data-row="1" data-order="{idx}" data-cat="{escape(q["category"], quote=True)}">'
            f'<td>{q["id"]}</td>'
            f'<td>{escape(q["category"])}</td>'
            f'<td>{escape(q["question"])}</td>'
            f'<td><strong>{escape(q["answer"])}</strong></td>'
            f'</tr>'
        )

    faqs = [
        (
            "Where do Mystery Quiz questions appear in The Walking Dead: Survivors?",
            "Mystery Quiz prompts appear during Exploration Events and limited-time trivia tasks inside the game, mixing comic lore questions with camp-defense and clan mechanics.",
        ),
        (
            "How fast can I find a question during a timed quiz?",
            "Type any two distinct words from the prompt (such as 'Andrea', 'Shield', or 'Restricted') into the search bar above to filter all 76 questions instantly in memory.",
        ),
    ]

    crumbs = [("TWD: Survivors", BASE), ("Mystery Quiz Answers", f"{BASE}mystery-quiz-answers/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Mystery Quiz Answers</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors Mystery Quiz Answers ({n_quiz} Questions)</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Instant Lookup</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Instant trivia lookup:</strong> Type 1–2 keywords from any Exploration Event or Mystery Quiz prompt below to filter all <strong>{n_quiz} verified questions</strong> ({n_lore} TWD Comic Lore + {n_mech} Game Mechanics) without scrolling through static lists.</p>
</div>

<div class="filter-bar" data-filter-table="quiz-table" data-noun="quiz questions">
  <div class="filter-field">
    <label for="quiz-search">Type any word from the question</label>
    <input id="quiz-search" type="search" data-filter-search placeholder="e.g. Andrea, Shield, Rick, Negan, Restricted">
  </div>
  <div class="filter-field">
    <label for="quiz-cat">Category</label>
    <select id="quiz-cat" data-filter-key="cat">
      <option value="all">All {n_quiz} Questions</option>
      <option value="TWD Lore">TWD Lore &amp; Characters ({n_lore})</option>
      <option value="Game Mechanics">Game Mechanics ({n_mech})</option>
    </select>
  </div>
  <button type="button" class="btn-reset" data-filter-reset>Reset</button>
</div>
<p id="quiz-table-count" class="result-count" aria-live="polite">Showing {n_quiz} of {n_quiz} quiz questions</p>
<div class="table-wrap"><table id="quiz-table" class="data-table">
  <thead><tr><th>#</th><th>Category</th><th>Mystery Quiz Question</th><th>Correct Answer</th></tr></thead>
  <tbody>
    {"".join(rows)}
    <tr class="empty-row is-hidden"><td colspan="4">No quiz questions match that keyword. Try a single shorter word or click Reset.</td></tr>
  </tbody>
</table></div>

<section id="quiz-tips">
  <h2>Quick Exploration Event Tips</h2>
  <p>Data note: all {n_quiz} prompts come from the single-source community quiz archive (twds.wiki, Jun 2023 snapshot). Pair daily quiz rewards with active <a href="{BASE}codes/">gift codes</a> and keep your <a href="{BASE}town-hall-requirements/">Town Hall and Square</a> queues rolling while clearing map nodes.</p>
  {fig(f"/assets/{GAME}/frames/camp-hud-overview.webp", "In-game settlement camp HUD displaying top resource counters, a left-side construction icon, and settlement buildings")}
</section>

{faq_section(faqs)}
<section class="related-section" data-reg></section>
</main>"""

    title = "The Walking Dead: Survivors Mystery Quiz Answers (76 Q&A)"
    desc = f"Search all {n_quiz} The Walking Dead: Survivors Mystery Quiz and Exploration Event answers instantly across comic lore and game mechanics."
    html = shell(
        f"{BASE}mystery-quiz-answers/", title, desc, main_html, f"/assets/{GAME}/frames/camp-hud-overview.webp",
        data_format="other", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_about(data: dict, codes_state: dict):
    patch = data["patch"]
    n_surv = len(data["survivors"])
    n_chem = len(data["chemistries"])
    n_quiz = len(data["quiz"])
    main_html = f"""<main id="main" class="guide-main prose-narrow">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>About</span></div>
<div class="page-head">
  <h1>About This The Walking Dead: Survivors Guide</h1>
  <p class="meta-line"><span class="meta-badge">Unofficial Fan Resource</span><span>Megabonk.org · Updated {escape(data["updated"])} · Patch v{escape(patch)}</span></p>
</div>
<section class="section-block">
  <h2>Scope &amp; Non-Affiliation</h2>
  <p>This The Walking Dead: Survivors section is an independent, unofficial fan guide published by <strong>Megabonk.org</strong>. We are not affiliated with, sponsored by, or endorsed by <strong>Galaxy Play Technology Limited</strong>, <strong>Elex Technology</strong>, or <strong>Skybound Entertainment</strong>. Game names, character portraits, and UI captures belong to their respective rights holders and appear here strictly for informational reference.</p>
</section>
<section class="section-block">
  <h2>How Data Is Verified</h2>
  <ul>
    <li><strong>Official Storefronts &amp; Portals (2026-12-23):</strong> Current version v{escape(patch)} (Dec 21, 2026), download sizes (iOS/Apple Silicon 916.3 MB, Windows installer <code>twdsetup.exe</code> 34.8 MB), iOS/Android ratings, and platform availability are checked directly against Apple's iTunes Lookup API, Google Play, and <code>twds.elex.com</code>.</li>
    <li><strong>Structured Community Tables (Dated Snapshots):</strong> 10-star combat stats for {n_surv} survivors (single-source twds.wiki Nov 2024 snapshot; S+–B tiers are editorial guide ratings, and conflicting cells like Imogene DEF/HP are marked Unknown), all {n_chem} Formation Chemistry trios (Nov 2025), Town Hall 1–25 prerequisites (Mar 2023), T1–T10 troop tables &amp; 9 vehicle costs (single-source Sep 2024), and {n_quiz} Mystery Quiz answers (single-source Jun 2023) are clearly dated and separated from official v{escape(patch)} store metadata.</li>
    <li><strong>Dual-Clock Code Policy:</strong> Gift codes separate official expiration timestamps (populated only when explicitly published by Elex) from community-reported cutoffs and drops with no announced end date (tracked via manual review dates), keeping {len(codes_state["active"])} active entries distinct from retired historical codes.</li>
  </ul>
</section>
<section class="section-block">
  <h2>Covered Guides</h2>
  <p>Explore our <a href="{BASE}codes/">gift codes</a>, <a href="{BASE}tier-list/">{n_surv}-survivor tier list</a>, <a href="{BASE}best-formations/">{n_chem} chemistry formations</a>, <a href="{BASE}town-hall-requirements/">Town Hall 1–25 requirements</a>, <a href="{BASE}vehicles/">vehicles &amp; War Carts guide</a>, <a href="{BASE}pc-download-and-mods/">PC download &amp; Mod safety</a>, and <a href="{BASE}mystery-quiz-answers/">{n_quiz}-question Mystery Quiz lookup</a>. Report corrections via our <a href="{BASE}contact/">Contact page</a>.</p>
</section>
</main>"""
    return shell(
        f"{BASE}about/", "About This The Walking Dead: Survivors Guide",
        f"Editorial scope, Patch v{patch} verification method, and non-affiliation notice for Megabonk.org's The Walking Dead: Survivors guide hub.",
        main_html, f"/assets/{GAME}/promo/hero-outpost-800.webp", trust=True
    )


def build_contact(data: dict):
    email = load_contact_email()
    main_html = f"""<main id="main" class="guide-main prose-narrow">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Contact</span></div>
<div class="page-head">
  <h1>Contact &amp; Corrections — TWD: Survivors Guide</h1>
  <p class="meta-line"><span class="meta-badge">Editorial Corrections</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>
<section class="section-block">
  <h2>Send Code Updates or Data Corrections</h2>
  <p>Email corrections, newly posted gift codes, survivor balance changes, or broken table reports to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>. Include the page URL and relevant game version so we can verify and update the section promptly.</p>
</section>
<section class="section-block">
  <h2>What This Inbox Covers</h2>
  <ul>
    <li>Flagging expired gift codes or newly announced Discord/Facebook event codes.</li>
    <li>Reporting new Legendary survivors, Formation Chemistry additions, or 10-star stat adjustments.</li>
    <li>Noting Town Hall cost updates, War Cart changes, or mobile display issues.</li>
  </ul>
  <p>Megabonk.org is an unofficial fan site and cannot assist with Elex account recovery, billing refunds, or in-game bans. Contact official Elex customer support through the in-game Settings menu for account issues.</p>
</section>
</main>"""
    return shell(
        f"{BASE}contact/", "Contact & Corrections — TWD: Survivors Guide",
        "Report expired The Walking Dead: Survivors gift codes, survivor stat updates, or corrections to Megabonk.org.",
        main_html, f"/assets/{GAME}/promo/hero-outpost-800.webp", trust=True
    )


def build_404(data: dict, codes_state: dict):
    n_surv = len(data["survivors"])
    n_active = len(codes_state["active"])
    main_html = f"""<main id="main" class="guide-main prose-narrow">
<div class="page-head">
  <h1>Page Not Found (404)</h1>
  <p class="meta-line"><span class="meta-badge">TWD: Survivors Hub</span><span>Requested route does not exist</span></p>
</div>
<div class="answer-box">
  <p>The Walking Dead: Survivors page you requested could not be found. Jump directly to one of our active Patch v{escape(data["patch"])} guides below.</p>
</div>
<h2>Active The Walking Dead: Survivors Guides</h2>
<div class="info-grid">
  <div class="info-card"><h3><a href="{BASE}">TWD: Survivors Hub</a></h3><p>Return to the main outpost command overview and latest updates.</p></div>
  <div class="info-card"><h3><a href="{BASE}codes/">Tracked Gift Codes ({n_active})</a></h3><p>Copy active December 2026 codes and follow in-game Settings steps.</p></div>
  <div class="info-card"><h3><a href="{BASE}tier-list/">Survivor Tier List ({n_surv})</a></h3><p>Compare 10-star Power, Troop Capacity, and Global Buffs.</p></div>
  <div class="info-card"><h3><a href="{BASE}best-formations/">Best Formations &amp; Chemistry</a></h3><p>Top Melee, Cavalry, and Sharpshooter 3-hero lineups.</p></div>
</div>
</main>"""
    return shell(
        f"{BASE}404.html", "404 Not Found — TWD: Survivors Guide",
        "The requested The Walking Dead: Survivors guide page was not found on Megabonk.org.",
        main_html, f"/assets/{GAME}/promo/hero-outpost-800.webp", error=True
    )


def write_preserving_eol(path: Path, text: str):
    raw = path.read_bytes() if path.exists() else b""
    crlf = b"\r\n" in raw
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n") if crlf else norm
    path.write_bytes(out.encode("utf-8"))


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">The Walking Dead: Survivors guides and local tools</h2>'
        '<p>Updated 23 Dec 2026. The Walking Dead: Survivors tier list filters, Formation Chemistry and troop tables, Town Hall 1-25 and vehicle tables, Mystery Quiz search, and gift code copy buttons run locally in your browser in memory only. '
        'They do not store personal data, write browser storage, transmit form input, or connect to Elex, Galaxy Play, Apple, or Google accounts. '
        'Ordinary The Walking Dead: Survivors guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to twds.elex.com, twds-pay.elex.com, Discord, and app stores open third-party sites governed by their own policies.</p>'
    )
    if anchor in txt:
        txt = re.sub(rf'<h2 id="{GAME}">.*?</p>', block, txt, flags=re.S)
    else:
        if "</body>" not in txt:
            raise RuntimeError("Missing </body> in privacy-policy.html")
        txt = txt.replace("</body>", block + "\n</body>", 1)
    write_preserving_eol(p, txt)


def sync_game_seo(faqs_by_rel, html_by_rel=None, apply_edit=True):
    from game_seo import candidates, edit
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        for k in [k for k in list(pages_map.keys()) if k.startswith(f"/{GAME}/")]:
            del pages_map[k]
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/codes/index.html",
            f"{GAME}/tier-list/index.html",
            f"{GAME}/best-formations/index.html",
            f"{GAME}/town-hall-requirements/index.html",
            f"{GAME}/vehicles/index.html",
            f"{GAME}/pc-download-and-mods/index.html",
            f"{GAME}/mystery-quiz-answers/index.html",
            f"{GAME}/about/index.html",
            f"{GAME}/contact/index.html",
            f"{GAME}/404.html",
        ]
        for rel in all_rel:
            html = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(candidates(html))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_the_walking_dead_survivors.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "No equivalent translated page.",
            }
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith(f"{GAME}/")]:
            fp = ROOT / rel
            raw = fp.read_text(encoding="utf-8")
            updated_html = edit(fp, raw)
            if updated_html != raw:
                write_html(fp, updated_html, encoding="utf-8")


def sync_404_shell_html(hub_html: str, err_html: str) -> str:
    m_dnav = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', hub_html, re.S)
    m_mnav = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', hub_html, re.S)
    m_foot = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, re.S)
    if not (m_dnav and m_mnav and m_foot):
        raise RuntimeError("Hub HTML missing nav/footer markers for 404 shell sync")
    dnav = re.sub(r'\s+aria-current="page"', '', m_dnav.group(0))
    mnav = re.sub(r'\s+aria-current="page"', '', m_mnav.group(0))
    err_html, n1 = re.subn(r'<nav class="desktop-nav"[^>]*>.*?</nav>', dnav, err_html, count=1, flags=re.S)
    err_html, n2 = re.subn(r'<nav class="mobile-links"[^>]*>.*?</nav>', mnav, err_html, count=1, flags=re.S)
    err_html, n3 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', m_foot.group(0), err_html, count=1, flags=re.S)
    if n1 != 1 or n2 != 1 or n3 != 1:
        raise RuntimeError(f"404 shell sync mismatch: nav={n1}, mnav={n2}, foot={n3}")
    return clean_html(err_html)


def sync_404_shell():
    hub_html = (ROOT / f"{GAME}/index.html").read_text(encoding="utf-8")
    err_fp = ROOT / f"{GAME}/404.html"
    err_html = err_fp.read_text(encoding="utf-8")
    write_html(err_fp, sync_404_shell_html(hub_html, err_html), encoding="utf-8")


def sync_integrations():
    """Update config/integrations.json in-place preserving order, NitroPay Site 2373 inheritance, and adsense-1=false baseline."""
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/codes/index.html",
        f"{GAME}/tier-list/index.html",
        f"{GAME}/best-formations/index.html",
        f"{GAME}/town-hall-requirements/index.html",
        f"{GAME}/vehicles/index.html",
        f"{GAME}/pc-download-and-mods/index.html",
        f"{GAME}/mystery-quiz-answers/index.html",
    ]
    tool_pages = [
        f"{GAME}/codes/index.html",
        f"{GAME}/tier-list/index.html",
        f"{GAME}/best-formations/index.html",
        f"{GAME}/town-hall-requirements/index.html",
        f"{GAME}/vehicles/index.html",
        f"{GAME}/mystery-quiz-answers/index.html",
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
        "kind": "local-script",
        "enabled": True,
        "authorization": f"{BUILD_DATE} TWDS-EXEC user-authorized local in-memory filter and safe copy script for The Walking Dead: Survivors guide pages; zero network or storage.",
        "include": tool_pages,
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
        obj["change_reference"] = f"{BUILD_DATE} TWDS-EXEC GAME_HUB"
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_pages_list():
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    prefix = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith(prefix)), None)
    lines = [ln for ln in orig_lines if not ln.startswith(prefix)]
    new_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}best-formations/",
        f"{SITE}{BASE}town-hall-requirements/",
        f"{SITE}{BASE}vehicles/",
        f"{SITE}{BASE}pc-download-and-mods/",
        f"{SITE}{BASE}mystery-quiz-answers/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def sync_discovery(data: dict, codes_state: dict):
    p = ROOT / "data/game-sections.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    w, h = image_dims(f"/assets/{GAME}/promo/hero-outpost-800.webp")
    entry = {
        "id": GAME,
        "name": "The Walking Dead: Survivors",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Aerial view of a walled wooden settlement surrounded by walkers in The Walking Dead: Survivors",
        "summary": discovery_summary(data, codes_state),
        "credit": "Official outpost artwork © Galaxy Play Technology Limited / Elex Technology.",
        "action": "Codes & tier list",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": "https://twds.elex.com/",
        "host": "Elex · The Walking Dead: Survivors",
        "original_image": f"/assets/{GAME}/promo/hero-outpost-800.webp",
    }
    first_idx = next((i for i, x in enumerate(arr) if x.get("id") == GAME), None)
    arr = [x for x in arr if x.get("id") != GAME]
    if first_idx is None:
        arr.append(entry)
    else:
        arr.insert(first_idx, entry)
    write_preserving_eol(p, json.dumps(arr, indent=2, ensure_ascii=False) + "\n")


def render_all(as_of_dt: datetime.datetime, data=None, codes_payload=None, pages_manifest=None):
    data = data if data is not None else load_data()
    codes_payload = codes_payload if codes_payload is not None else load_codes_data()
    pages_manifest = pages_manifest if pages_manifest is not None else load_pages_manifest()
    codes_state = filter_codes(codes_payload, as_of_dt)

    home_html, home_faq = build_home(data, codes_state, pages_manifest)
    codes_html, codes_faq = build_codes(data, codes_state)
    tier_html, tier_faq = build_tier_list(data)
    form_html, form_faq = build_formations(data)
    th_html, th_faq = build_townhall(data)
    veh_html, veh_faq = build_vehicles(data)
    pc_html, pc_faq = build_pc_download_mods(data)
    quiz_html, quiz_faq = build_quiz(data)
    about_html = build_about(data, codes_state)
    contact_html = build_contact(data)
    err_html = build_404(data, codes_state)

    outputs = {
        f"{GAME}/index.html": home_html,
        f"{GAME}/codes/index.html": codes_html,
        f"{GAME}/tier-list/index.html": tier_html,
        f"{GAME}/best-formations/index.html": form_html,
        f"{GAME}/town-hall-requirements/index.html": th_html,
        f"{GAME}/vehicles/index.html": veh_html,
        f"{GAME}/pc-download-and-mods/index.html": pc_html,
        f"{GAME}/mystery-quiz-answers/index.html": quiz_html,
        f"{GAME}/about/index.html": about_html,
        f"{GAME}/contact/index.html": contact_html,
        f"{GAME}/404.html": err_html,
    }
    faqs = {
        f"{GAME}/index.html": home_faq,
        f"{GAME}/codes/index.html": codes_faq,
        f"{GAME}/tier-list/index.html": tier_faq,
        f"{GAME}/best-formations/index.html": form_faq,
        f"{GAME}/town-hall-requirements/index.html": th_faq,
        f"{GAME}/vehicles/index.html": veh_faq,
        f"{GAME}/pc-download-and-mods/index.html": pc_faq,
        f"{GAME}/mystery-quiz-answers/index.html": quiz_faq,
    }
    return outputs, faqs, codes_state


def run_self_test():
    """Explicit exception-raising regression and mutation tests (00 §0.2 #5/#7/#8)."""
    data = load_data()
    codes_payload = load_codes_data()
    manifest = load_pages_manifest()

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    # 1. Baseline render & JSON-LD / anchor integrity
    base_dt = parse_as_of(codes_payload["updated"], codes_payload["updated"])
    outputs, _faqs, state = render_all(base_dt, data, codes_payload, manifest)
    must(len(state["active"]) == 8, f"expected 8 active codes on {codes_payload['updated']}, got {len(state['active'])}")
    must(len(state["expired"]) == 7, f"expected 7 expired codes, got {len(state['expired'])}")
    for rel, html in outputs.items():
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            parsed = json.loads(m.group(1))
            must("@context" in parsed, f"invalid JSON-LD in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html))
        for href in re.findall(r'href="#([^"]+)"', html):
            must(href in ids, f"missing anchor #{href} in {rel}")

    # 2. Dual-clock exact expiry boundary using in-memory fixture with official expires_at
    fixture_codes = copy.deepcopy(codes_payload)
    fixture_codes["codes"].append({
        "code": "TEST_EXACT_EXP",
        "category": "Event",
        "reward": "Test pack",
        "added": "2026-12-20",
        "expires_at": "2026-12-27T23:59:59Z",
        "review_by": "2026-12-27",
        "disputed": False,
    })
    before_exp = filter_codes(fixture_codes, parse_as_of("2026-12-27T23:59:58Z", codes_payload["updated"]))
    at_exp = filter_codes(fixture_codes, parse_as_of("2026-12-27T23:59:59Z", codes_payload["updated"]))
    must(any(c["code"] == "TEST_EXACT_EXP" for c in before_exp["active"]), "official expires_at code must be active 1s before boundary")
    must(all(c["code"] != "TEST_EXACT_EXP" for c in at_exp["active"]), "official expires_at code must expire at boundary")
    must(any(c["code"] == "TEST_EXACT_EXP" for c in at_exp["expired"]), "official expires_at code must move to expired at boundary")
    # Real TWD2521V has expires_at=None, review_by=2026-12-27 -> stays active past 2026-12-27 with overdue_review=True
    after_twd = filter_codes(codes_payload, parse_as_of("2026-12-28T12:00:00Z", codes_payload["updated"]))
    twd_entry = next((c for c in after_twd["active"] if c["code"] == "TWD2521V"), None)
    must(twd_entry is not None and twd_entry["overdue_review"] is True, "TWD2521V must flag overdue_review rather than auto-expiring without official UTC")
    # Imogene null DEF/HP must render Unknown, never 0.0%
    tier_html = outputs[f"{GAME}/tier-list/index.html"]
    must("Imogene" in tier_html and "66.0% / Unknown / Unknown" in tier_html and "59.05% / 0.0%" not in tier_html, "Imogene null stats must render as Unknown")

    # 3. Overdue review_by & historical replay decoupling
    overdue = filter_codes(codes_payload, parse_as_of("2027-01-05T12:00:00Z", codes_payload["updated"]))
    must(overdue["needs_review"] is True, "needs_review must turn True past 2026-12-30")
    must(overdue["is_historical_replay"] is True, "is_historical_replay must be True when as_of != updated")
    ov_html, _ = build_codes(data, overdue)
    must("Scheduled manual re-check due" in ov_html, "codes page must surface overdue review warning")
    must("Status 2027-01-05" in ov_html and f"snapshot {codes_payload['updated']}" in ov_html, "replay date must decouple from data_updated")

    # 4. Zero active codes graceful rendering
    empty_codes = copy.deepcopy(codes_payload)
    for c in empty_codes["codes"]:
        c["expires_at"] = "2020-01-01T00:00:00Z"
    zero_state = filter_codes(empty_codes, base_dt)
    must(len(zero_state["active"]) == 0, "zero-active fixture must produce 0 active codes")
    z_home, _ = build_home(data, zero_state, manifest)
    z_codes, _ = build_codes(data, zero_state)
    must("No active codes right now" in z_home, "hub must render 0-active fallback")
    must("0 active codes for this date window" in z_codes, "codes page must render 0-active fallback")

    # 5. In-memory minus-1 mutation assertions across sectioned blocks + 404 + discovery
    mut_data = copy.deepcopy(data)
    mut_data["survivors"] = mut_data["survivors"][:-1]
    mut_data["chemistries"] = mut_data["chemistries"][:-1]
    mut_data["vehicles"] = mut_data["vehicles"][:-1]
    mut_data["quiz"] = mut_data["quiz"][:-1]
    mut_codes = copy.deepcopy(codes_payload)
    mut_codes["codes"] = [c for c in mut_codes["codes"] if c["code"] != "TWD2521V"]
    mut_out, _, mut_state = render_all(base_dt, mut_data, mut_codes, manifest)

    # Check sectioned assertions (meta description, answer-box, result-count, 404, discovery summary)
    n_s = len(mut_data["survivors"])
    n_c = len(mut_data["chemistries"])
    n_v = len(mut_data["vehicles"])
    n_q = len(mut_data["quiz"])
    n_a = len(mut_state["active"])
    must(f"Showing {n_s} of {n_s} survivors" in mut_out[f"{GAME}/tier-list/index.html"], "tier list count failed minus-1 mutation")
    must(f"Showing {n_c} of {n_c} chemistry formations" in mut_out[f"{GAME}/best-formations/index.html"], "chemistry count failed minus-1 mutation")
    must(f"Showing {n_v} of {n_v} vehicles" in mut_out[f"{GAME}/vehicles/index.html"], "vehicles count failed minus-1 mutation")
    must(f"Showing {n_q} of {n_q} quiz questions" in mut_out[f"{GAME}/mystery-quiz-answers/index.html"], "quiz count failed minus-1 mutation")
    must(f"Tracked Gift Codes ({n_a})" in mut_out[f"{GAME}/404.html"] and f"Survivor Tier List ({n_s})" in mut_out[f"{GAME}/404.html"], "404 failed minus-1 mutation")
    disc = discovery_summary(mut_data, mut_state)
    must(f"{n_a} tracked gift codes, {n_s} 10-star survivors, {n_c} chemistry trios" in disc, "discovery summary failed minus-1 mutation")

    # 6. Verify register_page.apply_page + 404 shell sync propagation in memory
    import register_page
    reg_m = register_page.load(ROOT, GAME)
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], reg_m, "")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must('<footer class="site-footer" data-reg>' in reg_404 and "Official Website" in reg_404, "404 shell footer sync failed")
    must('aria-current="page"' not in reg_404, "404 nav must not carry aria-current=page")

    print("PASS: The Walking Dead: Survivors self-test passed (dual-clock, 0-active, minus-1 mutations, JSON-LD, anchors, 404 shell).")


def main():
    parser = argparse.ArgumentParser(description="Build The Walking Dead: Survivors GAME_HUB on Megabonk.org")
    parser.add_argument("--as-of", default="", help="Override date/ISO timestamp for dual-clock code filtering")
    parser.add_argument("--as-of-updated", action="store_true", help="Anchor clock to codes JSON updated date (CI zero-drift)")
    parser.add_argument("--self-test", action="store_true", help="Run stdlib self-test and exit without writing files")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    codes_payload = load_codes_data()
    if args.as_of_updated:
        as_of_dt = parse_as_of(codes_payload["updated"], codes_payload["updated"])
    elif args.as_of:
        as_of_dt = parse_as_of(args.as_of, codes_payload["updated"])
    else:
        as_of_dt = datetime.datetime.now(datetime.timezone.utc)

    outputs, faqs, codes_state = render_all(as_of_dt)

    # Pre-sync game-seo.json so write_html sees fresh FAQ keys immediately
    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)

    for rel, html in outputs.items():
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    sync_privacy_policy()
    sync_integrations()
    sync_discovery(load_data(), codes_state)
    sync_pages_list()

    subprocess.run([sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME], check=True)
    sync_404_shell()
    sync_game_seo(faqs)

    print(f"Built {len(outputs)} The Walking Dead: Survivors pages (active codes={len(codes_state['active'])}, as_of={codes_state['as_of_date']}).")


if __name__ == "__main__":
    main()
