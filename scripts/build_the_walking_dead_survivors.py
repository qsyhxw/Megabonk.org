"""Build The Walking Dead: Survivors GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Survivors (10-star), Chemistry (15 trios), Star/Elite costs, Negan Clan Store, Whisperers Event (7 tiers),
  Builder Presets (6), Town Hall 1-25, Troops T1-T10, Vehicles (9), Quiz (76), Platforms:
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
from urllib.parse import quote

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
GAME = "the-walking-dead-survivors"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
BUILD_DATE = "2027-01-01"

ENTITY_GUIDES = {
    "ezekiel": ("ezekiel/", "Ezekiel Guide"),
    "negan": ("negan/", "Negan Guide"),
    "beta": ("whisperers-event/", "Whisperers Guide"),
    "alpha": ("whisperers-event/", "Whisperers Guide"),
    "lydia": ("whisperers-event/", "Whisperers Guide"),
}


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
        added_raw = entry["added"]
        if "T" in added_raw or "t" in added_raw or " " in added_raw:
            added_dt = datetime.datetime.fromisoformat(added_raw.replace("Z", "+00:00"))
            if added_dt > as_of_dt:
                continue
        else:
            added_date = datetime.date.fromisoformat(added_raw)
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


def next_action_bar(items) -> str:
    """First-screen anti-bounce Next-Step action bar (4-5 links, primary leads to interactive tool)."""
    out = []
    for href, title, sub, is_primary in items:
        cls = ' class="is-primary"' if is_primary else ""
        out.append(
            f'<a{cls} href="{escape(href, quote=True)}">'
            f'<strong>{escape(title)}</strong><span>{escape(sub)}</span></a>'
        )
    return f'<nav class="next-bar" aria-label="Next steps">{"".join(out)}</nav>'


def related_section_html(pages_manifest: dict, slug: str) -> str:
    by = {p["slug"]: p for p in pages_manifest["pages"]}
    cur = by.get(slug, {})
    picks = [s for s in cur.get("related", []) if s in by and s != slug][:3]
    if not picks:
        picks = [p["slug"] for p in pages_manifest["pages"] if p["slug"] and p["slug"] != slug and not p.get("plain")][:3]
    cards = []
    for s in picks:
        pg = by[s]
        cards.append(
            f'<a class="related-card" href="{BASE}{escape(s, quote=True)}/">'
            f'<strong>{escape(pg["title"])}</strong>'
            f'<span>{escape(pg.get("summary", ""))}</span></a>'
        )
    return (
        f'<section class="related-section" aria-label="Related guides">'
        f'<h2>Related TWD: Survivors Guides</h2>'
        f'<div class="related-grid">{"".join(cards)}</div></section>'
    )


def tier_cls(tier: str) -> str:
    return {"S+": "tier-sp", "S": "tier-s", "A": "tier-a"}.get(tier, "tier-b")


def tier_rank(tier: str) -> int:
    return {"S+": 0, "S": 1, "A": 2, "B": 3}.get(tier, 4)


def hero_link(slug: str, name: str) -> str:
    if slug in ENTITY_GUIDES:
        rel_href, _ = ENTITY_GUIDES[slug]
        return f'<a href="{BASE}{escape(rel_href, quote=True)}">{escape(name)}</a>'
    return f'<a href="{BASE}tier-list/?survivor={escape(slug, quote=True)}">{escape(name)}</a>'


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
        f"{n_chem} chemistry trios, interactive Formation Calculator, Ezekiel/Negan/Whisperers guides & Town Hall 1-25 costs."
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

    # Top 4 S+ survivors for signature Hero strip (Ezekiel goes to dedicated entity page)
    aces = [s for s in data["survivors"] if s["tier"] == "S+" and s.get("icon")][:4]
    ace_html = "".join(
        f'<a class="ace-card" href="{BASE}{"ezekiel/" if s["slug"] == "ezekiel" else "tier-list/?survivor=" + escape(s["slug"], quote=True)}">'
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
        "formation-builder": f"Interactive Tool · {len(data['builder_presets'])} Presets",
        "best-formations": f"Formations · {n_chem} Trios",
        "ezekiel": "Hero Deep Dive · S+ #1 Carry",
        "negan": "Hero Deep Dive · Clan Store F2P",
        "whisperers-event": f"PvE Boss & Build · {len(data['whisperers_event'])} Tiers",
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

    update_cards = "".join([
        f'<article class="update-card"><time datetime="{escape(data["updated"])}">{escape(data["updated"])}</time>'
        f'<h3><a href="{BASE}formation-builder/">New Interactive Formation Calculator + 3 Hero/Boss Guides</a></h3>'
        f'<p>Test 3-hero Chemistry presets with shareable URLs and read dedicated deep dives for <a href="{BASE}ezekiel/">Ezekiel</a>, <a href="{BASE}negan/">Negan</a>, and <a href="{BASE}whisperers-event/">Whisperers Event</a>.</p></article>',
        f'<article class="update-card"><time datetime="{escape(codes_checked)}">{escape(codes_checked)}</time>'
        f'<h3><a href="{BASE}codes/">Codes Update ({n_active} Tracked Active)</a></h3>'
        f'<p>Status as of {escape(codes_as_of)} (list date {escape(codes_checked)}): {escape(active_codes[0]["code"]) + " leads the current drop" if active_codes else "no active codes listed"}.</p></article>',
        f'<article class="update-card"><time datetime="{escape(patch_date)}">{escape(patch_date)}</time>'
        f'<h3><a href="{BASE}pc-download-and-mods/">Patch v{escape(patch)} Live on iOS &amp; Android</a></h3>'
        f'<p>Updates Survivor Keepsake, Ruby Showdown, and Mining Frontier; official Windows client hosted on twds.elex.com.</p></article>',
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
      <p class="hero-lead">Copy {n_active} tracked gift codes, test {n_chem} Formation Chemistry trios in our URL-shareable calculator, compare {n_surv} 10-star survivors, and plan Town Hall 1–{n_th} upgrades.</p>
      <div class="hero-actions">
        <a class="hero-cta-primary" href="{BASE}formation-builder/">Open Formation Calculator</a>
        <a class="hero-cta-secondary" href="{BASE}codes/">Get {n_active} Tracked Codes</a>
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
      <a href="{BASE}formation-builder/?preset=fierce-defenders-melee">Fierce Defenders Calc</a>
      <a href="{BASE}ezekiel/">Ezekiel Build &amp; Price</a>
      <a href="{BASE}negan/">Negan Clan Store</a>
      <a href="{BASE}whisperers-event/">Whisperers Boss Event</a>
      <a href="{BASE}tier-list/?troop=Melee">Filter Melee Heroes</a>
      <a href="{BASE}town-hall-requirements/?stage=Endgame">TH 19–25 Costs</a>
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

    # Protected TDK (00 §5A)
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


def build_codes(data: dict, codes_state: dict, pages_manifest: dict):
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

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?preset=love-triangle-f2p", "Plan Your Squad →", "Open Formation Calculator", True),
        (f"{BASE}tier-list/?tier=S%2B", "Top S+ Heroes", "Filter 10-star leaders", False),
        (f"{BASE}negan/", "Farm Negan F2P", "Clan Store 9,000 Prosperity", False),
        (f"{BASE}whisperers-event/", "Farm Skill Medals", "Whisperers PvE Event table", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Codes", f"{BASE}codes/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Codes</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors Codes (December 2026)</h1>
  <p class="meta-line"><span class="meta-badge">{n_active} Active · {n_expired} Archived</span><span>Megabonk.org · Status {escape(as_of)}{escape(replay_note)} · Patch v{escape(patch)}</span></p>
</div>

<div class="answer-box">
  <p><strong>{n_active} tracked active codes</strong> are listed for {escape(as_of)} (snapshot {escape(checked)}). Recent drops are cross-tracked from TryHardGuides, MrGuider, and PocketGamer; community-reported cutoffs (such as TWD2521V through Dec 27, 2026) are marked as manual re-check dates rather than official UTC expirations, and retired drops stay separated in the {n_expired}-code archive below.</p>
</div>
{active_table}
{review_banner}
{next_bar}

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
{related_section_html(pages_manifest, "codes")}
</main>"""

    # Protected TDK (00 §5A)
    title = "The Walking Dead: Survivors Codes (December 2026)"
    desc = f"{n_active} tracked active The Walking Dead: Survivors gift codes as of {as_of} with one-click copy, Settings redeem steps, and {n_expired} archived expired codes."
    html = shell(
        f"{BASE}codes/", title, desc, main_html, f"/assets/{GAME}/frames/inventory-rubies-reward.webp",
        data_format="codes", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_tier_list(data: dict, pages_manifest: dict):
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
        guide_tag = ""
        if s["slug"] in ENTITY_GUIDES:
            ghref, _glabel = ENTITY_GUIDES[s["slug"]]
            guide_tag = f'<a class="entity-guide-tag" href="{BASE}{escape(ghref, quote=True)}">Build Guide</a>'
        if s["chemistries"]:
            chems_html = ", ".join(
                f'<a href="{BASE}best-formations/?q={quote(ch)}#all-chemistry">{escape(ch)}</a>'
                for ch in s["chemistries"]
            )
        else:
            chems_html = "Standalone / Flex"
        crew_str = f'{fmt_pct(s["crew_atk_pct"])} / {fmt_pct(s["crew_def_pct"])} / {fmt_pct(s["crew_hp_pct"])}'
        plan_troop = s["troop_type"] if s["troop_type"] in ("Melee", "Cavalry", "Sharpshooter") else "Melee"
        plan_href = f'{BASE}formation-builder/?s1={quote(s["slug"])}&troop={quote(plan_troop)}'
        table_rows.append(
            f'<tr id="surv-{escape(s["slug"], quote=True)}" data-row="1" data-order="{idx}" '
            f'data-slug="{escape(s["slug"], quote=True)}" data-name="{escape(s["name"], quote=True)}" '
            f'data-tier="{escape(s["tier"], quote=True)}" data-troop="{escape(s["troop_type"], quote=True)}" '
            f'data-rarity="{escape(s["rarity"], quote=True)}" data-power="{s["power_10s"]}" data-cap="{s["troop_capacity_10s"]}">'
            f'<td><div class="entity-cell">{img}<span><strong>{escape(s["name"])}</strong>{guide_tag}</span></div></td>'
            f'<td><span class="tier-badge {tier_cls(s["tier"])}">{escape(s["tier"])}</span></td>'
            f'<td>{escape(s["rarity"])}</td>'
            f'<td>{escape(s["troop_type"])}</td>'
            f'<td>{s["power_10s"]:,}</td>'
            f'<td>{s["troop_capacity_10s"]:,}</td>'
            f'<td>{escape(crew_str)}</td>'
            f'<td>{escape(s["global_buff"])}</td>'
            f'<td>{chems_html}</td>'
            f'<td><a class="inline-plan-link" href="{escape(plan_href, quote=True)}">Plan →</a></td>'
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

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?preset=fierce-defenders-melee", "Formation Calculator →", "Test 3-hero Power & Chemistry", True),
        (f"{BASE}ezekiel/", "Ezekiel S+ Deep Dive", "2.968M Power & Elite cost table", False),
        (f"{BASE}negan/", "Negan Build & Clan Store", "3 meta trios · 9,000 Prosperity", False),
        (f"{BASE}whisperers-event/", "Beta / Alpha & Boss Event", "Whisperers Melee & Hell II guide", False),
        (f"{BASE}best-formations/?troop=Melee#all-chemistry", "15 Chemistry Trios", "Filter +1 Combat Speed combos", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Tier List", f"{BASE}tier-list/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Tier List</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors Tier List ({n_surv} Combat Heroes)</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Community-Reported Rankings</span><span>Ranked for PvP marches, 10-star stat caps &amp; Chemistry value · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>S+ Tier anchors:</strong> <a href="{BASE}ezekiel/">Ezekiel</a> leads all 10-star scaling (2,968,000 Power, 9,420 Capacity, +32% Global Attack), followed by the Fierce Defenders Melee trio (Defender Maggie, Inmate Tyreese, Axel) at 1,256,000 Power and 128% Crew Boosts. Click any portrait below to jump straight to their full 10-star stat line or click <strong>Plan →</strong> to load them directly into the <a href="{BASE}formation-builder/">Formation Calculator</a>.</p>
</div>

<div class="table-wrap"><table class="data-table">
  <thead><tr><th>Tier</th><th>Heroes</th><th>Meta Role</th><th>Headline Anchors</th></tr></thead>
  <tbody>
    <tr><td><span class="tier-badge tier-sp">S+</span></td><td>{len(by_tier["S+"])}</td><td>Highest 10-star scaling &amp; +40% Melee wall</td><td><a href="{BASE}ezekiel/">Ezekiel</a>, Defender Maggie, Inmate Tyreese, Axel</td></tr>
    <tr><td><span class="tier-badge tier-s">S</span></td><td>{len(by_tier["S"])}</td><td>Core Legendary +30% Chemistry trios</td><td><a href="{BASE}negan/">Negan</a>, Governor, <a href="{BASE}whisperers-event/">Beta, Alpha</a>, Pamela, Seasoned Rick</td></tr>
    <tr><td><span class="tier-badge tier-a">A</span></td><td>{len(by_tier["A"])}</td><td>Flexible Legendary bridges &amp; mixed squads</td><td>Glenn, Dwight, John, Morgan, Errant Shane</td></tr>
    <tr><td><span class="tier-badge tier-b">B</span></td><td>{len(by_tier["B"])}</td><td>Early-game Epic starters &amp; map clearing</td><td>Rick, Shane, Lara, Zeke, Billy, Coach</td></tr>
  </tbody>
</table></div>
{next_bar}

<div class="tier-grid" aria-label="Combat survivor tier rankings">{"".join(tier_rows)}</div>

{toc_bar([("goal-picks", "Best Picks by Goal"), ("roster-db", f"All {n_surv} Survivors (10-Star Stats)"), ("development-heroes", "Development Survivors"), ("faq", "FAQ")])}

<section id="goal-picks">
  <h2>Best Picks by Goal</h2>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Calculator Preset</th></tr></thead>
    <tbody>
      <tr><td><strong>#1 Overall Carry</strong></td><td><a href="{BASE}ezekiel/">Ezekiel</a></td><td>2,968,000 Power, 9,420 Capacity, +32% Global Attack &amp; Elite Warriors synergy.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=elite-warriors-ezekiel">Load Preset →</a></td></tr>
      <tr><td><strong>Best Melee Wall</strong></td><td>Defender Maggie, Inmate Tyreese, Axel</td><td>1,256,000 Power each + Fierce Defenders (+40% Melee Atk/Def, +1 Speed).</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=fierce-defenders-melee">Load Preset →</a></td></tr>
      <tr><td><strong>Best Cavalry Counter</strong></td><td><a href="{BASE}negan/">Negan</a>, Governor, Call to Arms Dwight</td><td>Violent Mind (+30% Cavalry Def/HP, +1 Speed) punishes Melee-heavy servers.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=violent-mind-cavalry">Load Preset →</a></td></tr>
      <tr><td><strong>Best Sharpshooter Burst</strong></td><td>Governor, Pamela, <a href="{BASE}negan/">Negan</a></td><td>Tyrants (+30% Sharpshooter Atk/HP, +1 Speed) melts Cavalry marches.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=tyrants-sharpshooter">Load Preset →</a></td></tr>
      <tr><td><strong>Best F2P Legendary Path</strong></td><td>Abraham, Holly, Rosita</td><td>Love Triangle (+30% Melee Atk/Def, +1 Speed) uses more accessible shards.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=love-triangle-f2p">Load Preset →</a></td></tr>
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
    <button type="button" class="btn-share" data-filter-share>Copy Filter Link</button>
  </div>
  <p id="survivor-table-count" class="result-count" aria-live="polite">Showing {n_surv} of {n_surv} survivors</p>
  <div class="table-wrap"><table id="survivor-table" class="data-table">
    <thead><tr><th>Survivor</th><th>Tier</th><th>Rarity</th><th>Type</th><th>10-Star Power</th><th>10-Star Capacity</th><th>Crew Atk/Def/HP</th><th>Global Buff</th><th>Chemistry Trio</th><th>Builder</th></tr></thead>
    <tbody>
      {"".join(table_rows)}
      <tr class="empty-row is-hidden"><td colspan="10">No survivors match the current filter. Click Reset to view all {n_surv} survivors.</td></tr>
    </tbody>
  </table></div>
</section>

<section id="development-heroes">
  <h2>Priority Development Survivors (Camp Economy)</h2>
  <p>Development survivors stay off the battlefield but save tens of millions of resources and weeks of timers on the push to Town Hall 25. Pair them with the <a href="{BASE}vehicles/?role=Economy">School Bus and RV vehicles</a>.</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Development Survivor</th><th>Specialty</th><th>Why Level Early</th></tr></thead>
    <tbody>{dev_rows}</tbody>
  </table></div>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "tier-list")}
</main>"""

    # Protected TDK (00 §5A)
    title = "The Walking Dead: Survivors Tier List (44 Heroes)"
    desc = f"Community-reported The Walking Dead: Survivors tier list & 10-star database covering {n_surv} combat survivors, Ezekiel scaling, and Development picks."
    html = shell(
        f"{BASE}tier-list/", title, desc, main_html, f"/assets/{GAME}/icons/ezekiel.webp",
        data_format="tier", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_formations(data: dict, pages_manifest: dict):
    patch = data["patch"]
    builds = data["featured_builds"]
    chems = data["chemistries"]
    troops = data["troops"]
    n_chem = len(chems)
    n_troops = len(troops)

    build_extra_link = {
        "fierce-defenders-melee": (f"{BASE}tier-list/?troop=Melee", "Filter Melee Heroes"),
        "whisperers-melee-offense": (f"{BASE}whisperers-event/", "Whisperers Event & Build"),
        "violent-mind-cavalry": (f"{BASE}negan/", "Negan Clan Store Guide"),
        "tyrants-sharpshooter": (f"{BASE}negan/#chemistries", "Tyrants vs Violent Mind"),
    }

    build_cards = []
    for b in builds:
        members_html = "".join(
            f'<div class="trio-member">{icon_img(f"/assets/{GAME}/icons/{ms}.webp", cls="", eager=True)}<span>{hero_link(ms, mn)}</span></div>'
            for mn, ms in zip(b["members"], b["member_slugs"])
        )
        pid = b.get("preset_id", b["slug"])
        sec_href, sec_label = build_extra_link.get(b["slug"], (f"{BASE}vehicles/?role=Endgame+Combat", "Compare Vehicles"))
        build_cards.append(
            f'<article class="loadout" id="build-{escape(b["slug"], quote=True)}">'
            f'<div class="loadout-head"><h3>{escape(b["name"])}</h3><span class="tier-badge {tier_cls(b["tier"])}">{escape(b["tier"])} · {escape(b["troop_type"])}</span></div>'
            f'<div class="trio-row">{members_html}</div>'
            f'<p class="loadout-meta"><strong>Chemistry:</strong> {escape(b["chemistry"])}</p>'
            f'<p class="loadout-meta"><strong>Why it wins:</strong> {escape(b["summary"])}</p>'
            f'<p class="loadout-meta"><strong>Recommended Vehicle:</strong> {escape(b["vehicle"])}</p>'
            f'<p class="loadout-meta"><strong>F2P / Budget Alternative:</strong> {escape(b["f2p_swap"])}</p>'
            f'<div class="loadout-actions">'
            f'<a class="btn-primary-link" href="{BASE}formation-builder/?preset={escape(pid, quote=True)}">Open in Calculator →</a>'
            f'<a class="btn-secondary-link" href="{escape(sec_href, quote=True)}">{escape(sec_label)}</a>'
            f'</div>'
            f'</article>'
        )

    chem_rows = []
    for idx, c in enumerate(chems):
        portraits = "".join(
            f'<span class="entity-cell">{icon_img(f"/assets/{GAME}/icons/{ms}.webp")}<span>{hero_link(ms, mn)}</span></span>'
            for mn, ms in zip(c["members"], c["member_slugs"])
        )
        c_troop = c["troop_type"] if c["troop_type"] in ("Melee", "Cavalry", "Sharpshooter") else "Melee"
        s1, s2, s3 = c["member_slugs"][0], c["member_slugs"][1], c["member_slugs"][2]
        plan_href = f"{BASE}formation-builder/?s1={quote(s1)}&s2={quote(s2)}&s3={quote(s3)}&troop={quote(c_troop)}"
        chem_rows.append(
            f'<tr data-row="1" data-order="{idx}" data-slug="{escape(c["slug"], quote=True)}" '
            f'data-name="{escape(c["title"], quote=True)}" data-troop="{escape(c["troop_type"], quote=True)}" data-tier="{escape(c["tier"], quote=True)}">'
            f'<td><strong>{escape(c["title"])}</strong><br><span class="tier-badge {tier_cls(c["tier"])}">{escape(c["tier"])}</span></td>'
            f'<td>{escape(c["troop_type"])}</td>'
            f'<td>{portraits}</td>'
            f'<td>{escape(c["bonus_2"])}</td>'
            f'<td><strong>{escape(c["bonus_3"])}</strong></td>'
            f'<td><a class="inline-plan-link" href="{escape(plan_href, quote=True)}">Build →</a></td>'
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
            f'<td><a href="{BASE}town-hall-requirements/?q={quote(t["building"])}">{escape(t["building"])} Lv.{t["building_level"]}</a></td>'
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
            "Start with Love Triangle (Abraham, Holly, Rosita) for +30% Melee Attack & Defense +1 Speed, or farm Negan in the Clan Store at 9,000 Prosperity to unlock Violent Mind or The Saviours.",
        ),
    ]

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?preset=fierce-defenders-melee", "Interactive Calculator →", "Mix 3 heroes & copy share URL", True),
        (f"{BASE}ezekiel/", "Ezekiel Elite Warriors", "5.344M Cavalry carry guide", False),
        (f"{BASE}negan/", "Negan 3-Trio Guide", "Violent Mind vs Tyrants", False),
        (f"{BASE}whisperers-event/", "Whisperers Melee & Boss", "Beta/Alpha/Lydia + Hell II", False),
        (f"{BASE}vehicles/?role=Endgame+Combat", "Match PvP Vehicle", "469,958 Steel truck costs", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Best Formations", f"{BASE}best-formations/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Best Formations</span></div>
<div class="page-head">
  <h1>Best Formations &amp; Survivor Chemistry in The Walking Dead: Survivors</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · {n_chem} Chemistry Trios</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Pick one mono-troop Chemistry trio and stick to it:</strong> <strong>Fierce Defenders</strong> (+40% Melee Atk/Def +1 Speed) and <a href="{BASE}whisperers-event/"><strong>The Whisperers</strong></a> (+30% Melee Atk/HP) dominate Melee; <a href="{BASE}negan/"><strong>Violent Mind</strong></a> (+30% Cavalry Def/HP) counters Melee; <strong>The Tyrants</strong> (+30% Sharpshooter Atk/HP) counters Cavalry. Click any loadout button below to customize stats and share a link in our <a href="{BASE}formation-builder/">Formation Calculator</a>.</p>
</div>

<div class="table-wrap"><table class="data-table">
  <thead><tr><th>Troop Class</th><th>Counters</th><th>Top Chemistry Trio</th><th>3-Hero Bonus</th></tr></thead>
  <tbody>
    <tr><td><strong>Melee</strong></td><td>Beats Sharpshooters</td><td>Fierce Defenders / <a href="{BASE}whisperers-event/">The Whisperers</a></td><td>+40% Atk &amp; Def (+1 Speed) / +30% Atk &amp; HP</td></tr>
    <tr><td><strong>Cavalry</strong></td><td>Beats Melee</td><td><a href="{BASE}negan/">Violent Mind</a> / <a href="{BASE}ezekiel/">Elite Warriors</a></td><td>+30% Def &amp; HP (+1 Speed) / +30% Atk &amp; HP</td></tr>
    <tr><td><strong>Sharpshooter</strong></td><td>Beats Cavalry</td><td><a href="{BASE}negan/">Tyrants</a> / Freedom Fighters</td><td>+30% Atk &amp; HP (+1 Speed) / +30% Def &amp; HP</td></tr>
  </tbody>
</table></div>
{next_bar}

<div class="loadout-grid">{"".join(build_cards)}</div>

{toc_bar([("upgrade-order", "Upgrade & Stage Plan"), ("all-chemistry", f"All {n_chem} Chemistry Trios"), ("troop-stats", "T1–T10 Troop Stats"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}

<section id="upgrade-order">
  <h2>Stage-by-Stage Formation Progression</h2>
  <ol class="step-list">
    <li><strong>Early Game (Town Hall 1–12):</strong> Run an Epic 3-hero synergy like <em>Cowboy Posse</em> (Rick, Zeke, Billy) or <em>Berserkers</em> while unlocking Square queues 1–3 (<a href="{BASE}town-hall-requirements/?stage=Early">check TH 1–10 table</a>). Do not spend universal Legendary fragments on filler heroes.</li>
    <li><strong>Mid Game (Town Hall 13–18):</strong> Commit to one troop counter lane (Melee via <a href="{BASE}formation-builder/?preset=love-triangle-f2p">Love Triangle</a> or <a href="{BASE}whisperers-event/">The Whisperers</a> is the smoothest F2P ramp). Focus matching barracks (Fire Station, Police Station, or Stables) and <a href="{BASE}vehicles/?role=Economy">Economy Vehicles (School Bus / RV)</a>.</li>
    <li><strong>Endgame (Town Hall 19–25):</strong> Push your core trio toward 10 stars alongside a matching War Cart and T9–T10 troops. Pair <a href="{BASE}ezekiel/"><strong>Ezekiel</strong></a> (+32% Global Attack at 10-Star) or <a href="{BASE}negan/"><strong>Negan</strong></a> (+20.8% Global Defense) into your roster for passive account-wide scaling.</li>
  </ol>
</section>

<section id="all-chemistry">
  <h2>All {n_chem} Survivor Formation Chemistry Trios</h2>
  <p>Data: community Formation Chemistry table (twds.wiki, Nov 2025 snapshot, cross-checked against strategy guides). Click <strong>Build →</strong> on any row to import all three heroes into the interactive calculator.</p>
  <div class="filter-bar" data-filter-table="chem-table" data-noun="chemistry formations" data-param-scope="all-chemistry">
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
    <button type="button" class="btn-share" data-filter-share>Copy Filter Link</button>
  </div>
  <p id="chem-table-count" class="result-count" aria-live="polite">Showing {n_chem} of {n_chem} chemistry formations</p>
  <div class="table-wrap"><table id="chem-table" class="data-table">
    <thead><tr><th>Chemistry</th><th>Troop</th><th>Required 3 Survivors</th><th>2-Hero Bonus</th><th>3-Hero Full Bonus</th><th>Calculator</th></tr></thead>
    <tbody>
      {"".join(chem_rows)}
      <tr class="empty-row is-hidden"><td colspan="6">No chemistry formations match that filter. Click Reset to view all {n_chem} trios.</td></tr>
    </tbody>
  </table></div>
</section>

<section id="troop-stats">
  <h2>T1–T10 Troop Stats &amp; Counter Reference ({n_troops} Tiers)</h2>
  <p><strong>Counter rule:</strong> Melee beats Sharpshooters, Sharpshooters beat Cavalry, and Cavalry beats Melee. Every T10 troop reaches 224 individual Power once its training building hits Level 25. Data: community troop stat table (twds.wiki, Sep 2024 snapshot; Cavalry T9 corrected to Tier 9 / 178 Power matching the Troop Power master table).</p>
  <div class="filter-bar" data-filter-table="troop-table" data-noun="troop tiers" data-param-scope="troop-stats">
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
    <button type="button" class="btn-share" data-filter-share>Copy Filter Link</button>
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
    <li><strong>Mismatching War Carts and troop types:</strong> Always pair your main formation with a matching War Cart bonus from our <a href="{BASE}vehicles/?role=Endgame+Combat">Vehicles &amp; War Carts guide</a>.</li>
  </ul>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "best-formations")}
</main>"""

    # Protected TDK (00 §5A)
    title = "Best Formations & Chemistry in TWD: Survivors"
    desc = f"Top Melee, Cavalry & Sharpshooter formations, all {n_chem} Survivor Chemistry trios (+1 Combat Speed), F2P swaps, and T1-T10 troop stats."
    html = shell(
        f"{BASE}best-formations/", title, desc, main_html, f"/assets/{GAME}/icons/defender-maggie.webp",
        data_format="build", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_formation_builder(data: dict, pages_manifest: dict):
    patch = data["patch"]
    survivors = sorted(data["survivors"], key=lambda x: (tier_rank(x["tier"]), -x["power_10s"], x["name"]))
    presets = data["builder_presets"]
    vehicles = data["vehicles"]
    chems = data["chemistries"]
    troops = data["troops"]
    surv_by_slug = {s["slug"]: s for s in survivors}

    def surv_opts(selected_slug: str) -> str:
        return "".join(
            f'<option value="{escape(s["slug"], quote=True)}"{" selected" if s["slug"] == selected_slug else ""}>{escape(s["name"])} ({escape(s["tier"])} · {escape(s["troop_type"])} · {s["power_10s"]:,})</option>'
            for s in survivors
        )
    veh_options = "".join(
        f'<option value="{escape(v["slug"], quote=True)}"{" selected" if v["slug"] == presets[0]["veh"] else ""}>{escape(v["name"])} ({escape(v["role"])} · {v["steel"]:,} Steel)</option>'
        for v in vehicles
    )
    tier_options = "".join(
        f'<option value="{t}"{" selected" if t == 10 else ""}>Tier {t} (T{t})</option>'
        for t in range(10, 0, -1)
    )
    preset_btns = "".join(
        f'<button type="button" class="preset-btn{" is-active" if idx == 0 else ""}" data-preset-id="{escape(p["id"], quote=True)}">{escape(p["name"])}</button>'
        for idx, p in enumerate(presets)
    )

    # Pre-rendered default preset summary for zero-JS & SSR completeness
    def_p = presets[0]
    def_picks = [surv_by_slug[def_p["s1"]], surv_by_slug[def_p["s2"]], surv_by_slug[def_p["s3"]]]
    def_power = sum(x["power_10s"] for x in def_picks)
    def_cap = sum(x["troop_capacity_10s"] for x in def_picks)
    def_trio_html = "".join(
        f'<div class="trio-member">{icon_img(x["icon"], cls="", eager=True) if x.get("icon") else monogram(x["name"])}<span>{escape(x["name"])} ({escape(x["tier"])})</span></div>'
        for x in def_picks
    )
    def_globals = "".join(
        f'<li><strong>{escape(x["name"])}:</strong> {escape(x["global_buff"])}</li>'
        for x in def_picks
    )

    preset_rows = []
    for p in presets:
        ps = [surv_by_slug[p["s1"]], surv_by_slug[p["s2"]], surv_by_slug[p["s3"]]]
        tot_p = sum(x["power_10s"] for x in ps)
        tot_c = sum(x["troop_capacity_10s"] for x in ps)
        names = ", ".join(x["name"] for x in ps)
        preset_rows.append(
            f'<tr>'
            f'<td><strong>{escape(p["name"])}</strong></td>'
            f'<td>{escape(p["troop"])} T{p["tier"]}</td>'
            f'<td>{escape(names)}</td>'
            f'<td>{tot_p:,}</td>'
            f'<td>{tot_c:,}</td>'
            f'<td><a class="inline-plan-link" href="{BASE}formation-builder/?preset={escape(p["id"], quote=True)}">Load Preset →</a></td>'
            f'</tr>'
        )

    builder_payload = {
        "base": BASE,
        "survivors": survivors,
        "chemistries": chems,
        "troops": troops,
        "vehicles": vehicles,
        "presets": presets,
    }

    faqs = [
        (
            "How does the Formation & Chemistry Calculator detect active Chemistry bonuses?",
            "It checks all 15 verified Formation Chemistry trios against your 3 chosen survivors. Selecting 3 matching members activates the full +30% or +40% bonus plus +1 Combat Speed; selecting 2 matching members highlights the exact missing third hero.",
        ),
        (
            "How do I share a custom formation with my clan?",
            "Click Copy Share Link inside the calculator. Every selection is encoded into URL query parameters (?preset= or ?s1=&s2=&s3=&troop=&tier=&veh=) with zero browser storage or account login required.",
        ),
        (
            "Does combining 10-star Power include research, pets, or Keepsake stats?",
            "No. The calculator sums base 10-star combat survivor Power, Troop Capacity, Crew Attack boost averages, and troop/vehicle reference numbers from the community stat tables so you can compare lineups on an equal baseline.",
        ),
        (
            "Why should my Troop Class match my Chemistry trio?",
            "Specialist Chemistries such as Fierce Defenders (+40% Melee), Violent Mind (+30% Cavalry), and Tyrants (+30% Sharpshooter) only buff their designated troop class. Running mismatched troops wastes the 3-hero multiplier.",
        ),
    ]

    next_bar = next_action_bar([
        (f"{BASE}ezekiel/", "Ezekiel Build & Cost", "Loadout + $15,200 Elite table", False),
        (f"{BASE}negan/", "Negan Clan Store Path", "Violent Mind vs Tyrants", False),
        (f"{BASE}whisperers-event/", "Whisperers Boss Event", "7 difficulties & Melee build", False),
        (f"{BASE}tier-list/", "44-Hero 10-Star DB", "Filter by Troop & Tier", False),
        (f"{BASE}vehicles/", "9 Vehicle Steel Costs", "Economy vs Combat trucks", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Formation Calculator", f"{BASE}formation-builder/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Formation &amp; Chemistry Calculator</span></div>
<div class="page-head">
  <h1>The Walking Dead: Survivors Formation &amp; Chemistry Calculator</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · URL Shareable</span><span>Megabonk.org · {len(survivors)} Heroes · {len(chems)} Trios · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Test any 3-survivor lineup in seconds:</strong> Pick one of the {len(presets)} meta presets below or customize all three heroes, Troop Class, Tier (T1–T10), and Vehicle to calculate combined 10-star Power, Troop Capacity, active Chemistry (+1 Combat Speed), counter matchups, and vehicle Steel cost—then click <strong>Copy Share Link</strong> to send your exact build URL to clanmates.</p>
</div>

<section id="twds-formation-builder" class="section-block">
  <h2 style="margin-top:0.5rem;">Interactive Squad &amp; Chemistry Workbench</h2>
  <div class="preset-bar" aria-label="Quick formation presets">{preset_btns}</div>
  <div class="builder-grid">
    <div class="builder-panel">
      <h3>1. Configure Your March</h3>
      <div class="builder-form-grid">
        <div class="filter-field span-2">
          <label for="fb-s1">Survivor Slot 1 (Leader)</label>
          <select id="fb-s1">{surv_opts(def_p["s1"])}</select>
        </div>
        <div class="filter-field span-2">
          <label for="fb-s2">Survivor Slot 2</label>
          <select id="fb-s2">{surv_opts(def_p["s2"])}</select>
        </div>
        <div class="filter-field span-2">
          <label for="fb-s3">Survivor Slot 3</label>
          <select id="fb-s3">{surv_opts(def_p["s3"])}</select>
        </div>
        <div class="filter-field">
          <label for="fb-troop">Main Troop Class</label>
          <select id="fb-troop">
            <option value="Melee" selected>Melee (Fire Station)</option>
            <option value="Cavalry">Cavalry (Stables)</option>
            <option value="Sharpshooter">Sharpshooter (Police Station)</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="fb-tier">Troop Tier</label>
          <select id="fb-tier">{tier_options}</select>
        </div>
        <div class="filter-field span-2">
          <label for="fb-veh">Garage Vehicle</label>
          <select id="fb-veh">{veh_options}</select>
        </div>
      </div>
      <div class="loadout-actions">
        <button type="button" id="fb-copy-link" class="btn-share">Copy Share Link</button>
        <button type="button" id="fb-reset" class="btn-reset">Reset Default</button>
      </div>
    </div>

    <div class="builder-panel" aria-live="polite">
      <div class="builder-summary-head">
        <h2 id="fb-out-title" style="margin:0;">{escape(def_p["name"])}</h2>
        <span id="fb-out-badge" class="tier-badge tier-sp">Melee · T10</span>
      </div>
      <div id="fb-out-trio" class="trio-row" style="margin-bottom:0.85rem;">{def_trio_html}</div>
      <div id="fb-out-chem" class="builder-chem-status"><strong>Full 3/3 Chemistry Active — Fierce Defenders:</strong> +40% melee attack and defence, +1 combat speed.</div>
      <div class="builder-kpi-grid">
        <div class="builder-kpi"><span>Combined 10-Star Power</span><strong id="fb-out-power">{def_power:,}</strong></div>
        <div class="builder-kpi"><span>Combined 10-Star Capacity</span><strong id="fb-out-cap">{def_cap:,} troops</strong></div>
        <div class="builder-kpi"><span>Average Crew Boost</span><strong id="fb-out-crew">128.0% Avg Crew Atk</strong></div>
        <div class="builder-kpi"><span>Counter Matchup</span><strong id="fb-out-counter">Beats Sharpshooter · Weak to Cavalry</strong></div>
      </div>
      <p id="fb-out-troop-meta" class="loadout-meta"><strong>Melee T10 Unit Stats:</strong> Power 224 · Atk 176 · Def 196 · HP 98 · Speed 32 · Unlock: <strong>Fire Station Lv.25</strong>.</p>
      <p id="fb-out-veh-meta" class="loadout-meta" style="margin-top:0.45rem;"><strong>Vehicle — Police Truck (Endgame Combat):</strong> 400,809 Copper · 968,799 Iron · <strong>469,958 Steel</strong> (1,839,566 total).</p>
      <h3 style="margin-top:0.85rem;">Passive Global Buffs Included</h3>
      <ul id="fb-out-globals" style="margin:0.3rem 0 0;padding-left:1.2rem;">{def_globals}</ul>
      <div id="fb-out-links" class="builder-links">
        <a class="btn-secondary-link" href="{BASE}tier-list/?troop=Melee">Filter Melee Heroes →</a>
        <a class="btn-secondary-link" href="{BASE}best-formations/?troop=Melee#all-chemistry">Melee Chemistries →</a>
        <a class="btn-secondary-link" href="{BASE}town-hall-requirements/?q=Fire%20Station">Fire Station TH Prereqs →</a>
        <a class="btn-secondary-link" href="{BASE}vehicles/?slug=police-truck">Police Truck Material Costs →</a>
      </div>
      <div class="share-bar">
        <code id="fb-share-url" class="share-url-preview">{SITE}{BASE}formation-builder/?preset=fierce-defenders-melee</code>
      </div>
    </div>
  </div>
  <script id="twds-builder-data" type="application/json">{safe_jsonld(builder_payload)}</script>
</section>
{next_bar}

{toc_bar([("preset-table", f"All {len(presets)} Meta Presets"), ("how-to-use", "How URL Sharing Works"), ("faq", "FAQ")])}

<section id="preset-table">
  <h2>All {len(presets)} One-Click Meta Formation Presets</h2>
  <p>Each preset below opens pre-loaded via <code>?preset=</code> so you can bookmark or share top Melee, Cavalry, Sharpshooter, and F2P builds directly.</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Preset Build</th><th>Troop</th><th>3-Hero Trio</th><th>Combined 10-Star Power</th><th>Combined 10-Star Cap</th><th>Action</th></tr></thead>
    <tbody>{"".join(preset_rows)}</tbody>
  </table></div>
</section>

<section id="how-to-use">
  <h2>How URL Parameters &amp; Clan Sharing Work</h2>
  <div class="info-grid">
    <div class="info-card">
      <h3>Zero-Storage Share Links</h3>
      <p>Every change updates the page query string in memory via <code>?preset=</code> or <code>?s1=&amp;s2=&amp;s3=&amp;troop=&amp;tier=&amp;veh=</code>. Nothing is written to cookies or browser storage, so links open identically on mobile and Windows PC.</p>
    </div>
    <div class="info-card">
      <h3>Single-Hero Auto-Pairing</h3>
      <p>Clicking <strong>Plan →</strong> beside any hero in the <a href="{BASE}tier-list/">44-Hero Tier List</a> passes <code>?s1=&lt;hero&gt;</code> and automatically fills their top Chemistry trio partners so you can compare upgrades immediately.</p>
    </div>
  </div>
  {fig(f"/assets/{GAME}/frames/war-carts-equipment.webp", "Official v5.9.0 War Carts Equipment screen showing Cart, Wheels, and Draft Animals formation synergy slots")}
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "formation-builder")}
</main>"""

    title = "TWD: Survivors Formation & Chemistry Calculator"
    desc = f"Interactive TWD: Survivors formation calculator: combine {len(survivors)} 10-star heroes, check {len(chems)} Chemistry trios, T1-T10 counters & copy share URLs."
    html = shell(
        f"{BASE}formation-builder/", title, desc, main_html, f"/assets/{GAME}/frames/war-carts-equipment.webp",
        data_format="other", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_ezekiel(data: dict, pages_manifest: dict):
    patch = data["patch"]
    surv_by = {s["slug"]: s for s in data["survivors"]}
    ez = surv_by["ezekiel"]
    mi = surv_by["michonne"]
    je = surv_by["jesus"]
    trio_power = ez["power_10s"] + mi["power_10s"] + je["power_10s"]
    trio_cap = ez["troop_capacity_10s"] + mi["troop_capacity_10s"] + je["troop_capacity_10s"]

    star_rows = []
    std_total = 0
    adv_total = 0
    for r in data["star_costs"]:
        if r["frag_type"] == "Standard":
            std_total += r["fragments"]
        else:
            adv_total += r["fragments"]
        star_rows.append(
            f'<tr><td><strong>{escape(r["star"])}</strong></td>'
            f'<td>{r["fragments"]:,} ({r["per_piece"]}/piece)</td>'
            f'<td>{escape(r["frag_type"])}</td>'
            f'<td>Lv.{r["max_level"]}</td></tr>'
        )

    price_rows = []
    for ep in data["elite_pricing"]:
        s8 = f"${ep['s8']:,}" if ep["s8"] is not None else "Unknown"
        s_obj = surv_by.get(ep["slug"])
        p_icon = icon_img(s_obj["icon"]) if (s_obj and s_obj.get("icon")) else ""
        price_rows.append(
            f'<tr><td><div class="entity-cell">{p_icon}<strong>{hero_link(ep["slug"], ep["name"])}</strong></div></td>'
            f'<td>${ep["s0"]:,}</td><td>${ep["s1"]:,}</td><td>${ep["s2"]:,}</td>'
            f'<td>${ep["s3"]:,}</td><td>${ep["s4"]:,}</td><td>${ep["s5"]:,}</td>'
            f'<td>${ep["s6"]:,}</td><td>${ep["s7"]:,}</td><td>{s8}</td>'
            f'<td><strong>${ep["total_usd"]:,}</strong></td></tr>'
        )

    faqs = [
        (
            "How much does Ezekiel cost to max in The Walking Dead: Survivors?",
            "Community Elite Pricing archives record roughly $100 to unlock 0-star Ezekiel, $10,100 cumulative through 5 stars, and $15,200 total through 8 stars across historical USD pack tiers. Actual pack prices vary by region, currency, and current server events.",
        ),
        (
            "What is the best formation for Ezekiel?",
            "Ezekiel anchors the Elite Warriors Cavalry trio alongside Michonne and Jesus, granting +30% Cavalry Attack & Health plus +1 Combat Speed and a combined 5,344,000 base 10-star Power with 20,724 Troop Capacity.",
        ),
        (
            "Do Weekly Cards or Survival Passes count toward Cumulative Top-Up for Elite packs?",
            "No. Cumulative Top-Up events only count direct Ruby purchases added straight to your Ruby balance; Weekly Cards, Survival Passes, Growth Funds, Traveling Contractor packs, and Inventory Rubies do not count.",
        ),
        (
            "Is Ezekiel worth unlocking for F2P or low-spend players?",
            "No. Because Ezekiel requires exclusive paid Elite tiers rather than Clan Store or standard recruitment pools, F2P and low-spend accounts get far better returns maxing Love Triangle (Melee) or farming Negan in the Clan Store for Violent Mind / Tyrants.",
        ),
    ]

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?preset=elite-warriors-ezekiel", "Load Ezekiel in Calculator →", "5.344M Elite Warriors preset", True),
        (f"{BASE}tier-list/?survivor=ezekiel", "Compare in 44-Hero DB", "Highlight Ezekiel 10-Star row", False),
        (f"{BASE}negan/", "F2P Alternative: Negan", "Clan Store 9,000 Prosperity", False),
        (f"{BASE}vehicles/?slug=war-chariot", "Best Cavalry Vehicle", "War Chariot 469,958 Steel", False),
        (f"{BASE}best-formations/?troop=Cavalry#troop-stats", "T1–T10 Cavalry Stats", "Stables Lv.25 T10 unlock", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Tier List", f"{BASE}tier-list/"), ("Ezekiel Build", f"{BASE}ezekiel/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <a href="{BASE}tier-list/">Tier List</a> › <span>Ezekiel Build &amp; Price</span></div>
<div class="page-head">
  <h1>Ezekiel Build, 10-Star Stats &amp; Elite Price Guide</h1>
  <p class="meta-line"><span class="meta-badge">S+ #1 Carry · Patch v{escape(patch)}</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Best Ezekiel setup:</strong> Run <strong>Ezekiel + Michonne + Jesus</strong> (<strong>Elite Warriors</strong>: +30% Cavalry Attack &amp; Health, +1 Combat Speed) with T10 Cavalry and a Cavalry-matched <strong>War Chariot</strong> or <strong>Police Truck</strong>. At 10 stars, Ezekiel alone hits <strong>2,968,000 Power</strong>, <strong>9,420 Troop Capacity</strong>, <strong>160% Crew Boosts</strong>, and a passive <strong>+32% All Fighters Attack</strong> global buff—more than double any standard Legendary hero's raw power.</p>
</div>

<section id="ezekiel-build-overview">
<article class="loadout" id="ezekiel-loadout">
  <div class="loadout-head"><h3>Best Ezekiel Formation: Elite Warriors (Cavalry Carry)</h3><span class="tier-badge tier-sp">S+ · Cavalry</span></div>
  <div class="trio-row">
    <div class="trio-member">{icon_img(ez["icon"], cls="", eager=True)}<span><strong>Ezekiel</strong> (S+ · 2.968M)</span></div>
    <div class="trio-member">{icon_img(mi["icon"], cls="", eager=True)}<span>{hero_link("michonne", "Michonne")} (S · 1.188M)</span></div>
    <div class="trio-member">{icon_img(je["icon"], cls="", eager=True)}<span>{hero_link("jesus", "Jesus")} (S · 1.188M)</span></div>
  </div>
  <p class="loadout-meta"><strong>Combined Base 10-Star Output:</strong> {trio_power:,} Power · {trio_cap:,} Troop Capacity · +30% Cavalry Attack &amp; Health · +1 Combat Speed.</p>
  <p class="loadout-meta"><strong>Counter Matchup:</strong> Cavalry crushes Melee walls (<a href="{BASE}best-formations/#build-fierce-defenders-melee">Fierce Defenders</a> and <a href="{BASE}whisperers-event/">The Whisperers</a>); avoid marching head-first into maxed <a href="{BASE}negan/">Tyrants Sharpshooter</a> rallies.</p>
  <p class="loadout-meta"><strong>Vehicle &amp; Barracks Priority:</strong> Push <a href="{BASE}town-hall-requirements/?q=Stable">Stables Lv.25</a> for T9/T10 Cavalry and invest your 469,958 Steel combat vehicle budget into <a href="{BASE}vehicles/?slug=war-chariot">War Chariot</a> or <a href="{BASE}vehicles/?slug=police-truck">Police Truck</a> after maxing School Bus and RV.</p>
  <div class="loadout-actions">
    <a class="btn-primary-link" href="{BASE}formation-builder/?preset=elite-warriors-ezekiel">Edit Ezekiel Preset in Calculator →</a>
    <a class="btn-secondary-link" href="{BASE}best-formations/?q=Elite%20Warriors#all-chemistry">Inspect Elite Warriors Chemistry</a>
  </div>
</article>
<div class="stat-kpi-grid" aria-label="Ezekiel 10-star key stats" style="margin-top:1rem;">
  <div class="stat-kpi"><span class="stat-kpi-label">10-Star Power</span><strong>{ez["power_10s"]:,}</strong><small>#1 overall (2.36× Fierce Defenders)</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">10-Star Capacity</span><strong>{ez["troop_capacity_10s"]:,}</strong><small>20,724 total with Michonne &amp; Jesus</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Crew Atk/Def/HP</span><strong>160% / 160% / 160%</strong><small>Highest flat crew multiplier</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Global Passive Buff</span><strong>+32% Attack</strong><small>Applies to all fighters account-wide</small></div>
</div>
</section>
{next_bar}

{toc_bar([("price-breakdown", "Elite Price & Cumulative Rules"), ("star-costs", "0–10 Star Fragment Costs"), ("f2p-swaps", "F2P & Low-Spend Swaps"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}

<section id="price-breakdown">
  <h2>Ezekiel Price &amp; Elite Tier Comparison (Historical USD Reference)</h2>
  <p>Unlike standard recruitment or Clan Store heroes, Ezekiel is unlocked and starred through paid Elite tiers and high-milestone spending. The table below summarizes the community-tracked Elite Pricing archive (twds.wiki, single-source historical USD reference; actual regional store prices and seasonal bundles vary).</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Elite Survivor</th><th>0-Star</th><th>1-Star</th><th>2-Star</th><th>3-Star</th><th>4-Star</th><th>5-Star</th><th>6-Star*</th><th>7-Star*</th><th>8-Star*</th><th>0–8 Star Sum</th></tr></thead>
    <tbody>{"".join(price_rows)}</tbody>
  </table></div>
  <div class="warn-box">
    <p><strong>Cumulative Top-Up Rule:</strong> If you time Ruby purchases with a 7-day Cumulative Top-Up event, only direct Ruby packs credited immediately to your Ruby balance count. Weekly Cards, Survival Passes, Growth Funds, Traveling Contractor offers, and Inventory Rubies are excluded.</p>
  </div>
  {fig(f"/assets/{GAME}/frames/war-carts-upgrading.webp", "Official v5.9.0 War Carts Upgrading screen showing endgame Level and Star combat upgrade progression")}
</section>

<section id="star-costs">
  <h2>0–10 Star Fragment &amp; Level Cap Schedule (All Legendary Survivors)</h2>
  <p>Every star tier splits into 5 incremental pieces so you gain stats as you progress. Pushing any Legendary survivor from unlock to 10 stars requires <strong>{std_total:,} Standard Fragments</strong> (0–5 Stars, Lv.100 cap) plus <strong>{adv_total:,} Advanced Fragments</strong> (6–10 Stars, Lv.140 cap) and <strong>41,520 total Skill Medals</strong> across Level 10–140 milestones (data: twds.wiki Survivors Costs archive).</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Star Rank</th><th>Fragments Needed</th><th>Fragment Type</th><th>Max Survivor Level</th></tr></thead>
    <tbody>{"".join(star_rows)}</tbody>
  </table></div>
  <p>Need faster Skill Medals for Lv.100–140 breakthroughs? Clear higher difficulties in the bi-weekly <a href="{BASE}whisperers-event/">Whisperers PvE Event</a> (up to 2,610 Legendary Combat Medals per Hell II cycle).</p>
</section>

<section id="f2p-swaps">
  <h2>Best Alternatives If You Skip Ezekiel</h2>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Budget Tier</th><th>Recommended Trio</th><th>Troop &amp; Bonus</th><th>Why It Works</th><th>Calculator</th></tr></thead>
    <tbody>
      <tr><td><strong>F2P Cavalry</strong></td><td><div class="entity-cell">{icon_img(surv_by["negan"]["icon"])}<span><a href="{BASE}negan/">Negan</a> + Governor + CTA Dwight</span></div></td><td>Cavalry · +30% Def/HP +1 Spd</td><td>Negan is farmable via Clan Store at 9,000 Prosperity without cash packs.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=violent-mind-cavalry">Load →</a></td></tr>
      <tr><td><strong>F2P Melee</strong></td><td><div class="entity-cell">{icon_img(surv_by["abraham"]["icon"])}<span>Abraham + Holly + Rosita</span></div></td><td>Melee · +30% Atk/Def +1 Spd</td><td>Accessible Love Triangle shards while saving for Fierce Defenders.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=love-triangle-f2p">Load →</a></td></tr>
      <tr><td><strong>Mid-Spend Cavalry</strong></td><td><div class="entity-cell">{icon_img(surv_by["yumiko"]["icon"])}<span>Magna + Yumiko + Connie</span></div></td><td>Cavalry · +30% Def/HP +1 Spd</td><td>Yumiko's historical Elite track ($3,360 to 8-Star) costs far less than Ezekiel's.</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?s1=magna&amp;s2=yumiko&amp;s3=connie&amp;troop=Cavalry">Load →</a></td></tr>
    </tbody>
  </table></div>
</section>

<section id="mistakes">
  <h2>Common Ezekiel Investment Mistakes</h2>
  <ul>
    <li><strong>Leaving Ezekiel in a broken mixed march:</strong> Even with 2.968M raw power, dropping Michonne or Jesus forfeits +30% Cavalry Attack &amp; Health and +1 Combat Speed—causing slower skill triggers against tuned trios.</li>
    <li><strong>Buying Survival Pass expecting Cumulative Top-Up credit:</strong> Bundle passes do not advance Ruby-only Cumulative Top-Up bars.</li>
    <li><strong>Neglecting Cavalry Stables &amp; War Cart alignment:</strong> Pair Elite Warriors strictly with Stables Lv.25 troops and a matching Cavalry War Cart instead of spreading WXP across Melee/Sharpshooter carts.</li>
  </ul>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "ezekiel")}
</main>"""

    title = "Ezekiel Build, 10-Star Stats & Price Guide (TWD: Survivors)"
    desc = f"Ezekiel guide for TWD: Survivors v{patch}: Elite Warriors Cavalry build, 2.968M 10-star stats, 0-10 star fragment costs, Elite pricing & F2P swaps."
    html = shell(
        f"{BASE}ezekiel/", title, desc, main_html, f"/assets/{GAME}/icons/ezekiel.webp",
        data_format="build", has_tools=False, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_negan(data: dict, pages_manifest: dict):
    patch = data["patch"]
    surv_by = {s["slug"]: s for s in data["survivors"]}
    ng = surv_by["negan"]
    gov = surv_by["governor"]
    cta = surv_by["call-to-arms-dwight"]
    pam = surv_by["pamela"]
    rng = surv_by["ruthless-negan"]

    clan_rows = "".join(
        f'<tr><td><strong>{escape(r["store"])}</strong></td>'
        f'<td>{escape(r["item"])}</td>'
        f'<td>{r["limit"]} / {escape(r["reset"])}</td>'
        f'<td>{escape(r["unit_cost"])}</td>'
        f'<td>{r["prosperity"]:,} Prosperity</td>'
        f'<td>{escape(r["purpose"])}</td></tr>'
        for r in data["clan_store_negan"]
    )

    faqs = [
        (
            "How do you get Negan for free in The Walking Dead: Survivors?",
            "Join an active clan that reaches 9,000 Clan Prosperity. Once unlocked, the Daily Clan Store sells 5 Negan Fragments and 5 Negan Advanced Fragments per day at 100,000 Clan Points each—letting F2P players unlock and star Negan without spending cash.",
        ),
        (
            "Which Negan formation is better: Violent Mind or The Tyrants?",
            "Run Violent Mind (Negan, Governor, Call to Arms Dwight) for +30% Cavalry Defense & Health if your server is dominated by Melee walls like Fierce Defenders or Whisperers. Run The Tyrants (Negan, Governor, Pamela) for +30% Sharpshooter Attack & Health to shred Cavalry marches and maximize Whisperers PvE Boss damage.",
        ),
        (
            "What is the difference between Negan and Ruthless Negan?",
            "Standard Negan is a flexible Combat Legendary (1,219,000 Power, +20.8% Global Defense) who anchors three Chemistry trios (Violent Mind, Tyrants, The Saviours) and is farmable in the Clan Store. Ruthless Negan is a specialist Sharpshooter Legendary (+20.8% Global Attack, 6,552 Capacity) without those three standard trios.",
        ),
        (
            "How long does it take to 5-star Negan using only Daily Clan Store fragments?",
            "Unlocking plus maxing 0 to 5 stars requires 1,050 standard fragments. Buying all 5 Daily Clan Store fragments every day takes 210 days (faster if supplemented by Weekly Store Ruby buys or event chests).",
        ),
    ]

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?preset=violent-mind-cavalry", "Load Violent Mind Calc →", "Cavalry anti-Melee preset", True),
        (f"{BASE}formation-builder/?preset=tyrants-sharpshooter", "Load Tyrants Calc →", "Sharpshooter burst preset", False),
        (f"{BASE}tier-list/?survivor=negan", "Negan 10-Star Stats Row", "Compare all 44 heroes", False),
        (f"{BASE}ezekiel/", "Compare vs Ezekiel", "Cavalry carry trade-off", False),
        (f"{BASE}vehicles/?role=Endgame+Combat", "Best Negan Vehicles", "War Chariot & Burn Truck", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Tier List", f"{BASE}tier-list/"), ("Negan Build", f"{BASE}negan/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <a href="{BASE}tier-list/">Tier List</a> › <span>Negan Build &amp; Clan Store</span></div>
<div class="page-head">
  <h1>Negan Build, Clan Store Unlock &amp; Best Chemistry Guide</h1>
  <p class="meta-line"><span class="meta-badge">S-Tier Triple-Chemistry Anchor · Patch v{escape(patch)}</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Why Negan is the #1 high-value Legendary for F2P &amp; mid-spenders:</strong> Negan is the only combat survivor who anchors <strong>three S/S+ Legendary Chemistry trios</strong>—<strong>Violent Mind</strong> (Cavalry), <strong>The Tyrants</strong> (Sharpshooter), and <strong>The Saviours</strong> (Sharpshooter)—and unlocks directly in the <strong>Clan Store at 9,000 Prosperity</strong> for 100,000 Clan Points per fragment (up to 5 standard + 5 advanced daily).</p>
</div>

<section id="negan-build-overview">
<div class="loadout-grid">
  <article class="loadout" id="negan-violent-mind">
    <div class="loadout-head"><h3>Build 1: Violent Mind (Anti-Melee Cavalry)</h3><span class="tier-badge tier-sp">S+ · Cavalry</span></div>
    <div class="trio-row">
      <div class="trio-member">{icon_img(ng["icon"], cls="", eager=True)}<span><strong>Negan</strong> (S · 1.219M)</span></div>
      <div class="trio-member">{icon_img(gov["icon"], cls="", eager=True)}<span>{hero_link("governor", "Governor")} (S · 1.219M)</span></div>
      <div class="trio-member">{icon_img(cta["icon"], cls="", eager=True)}<span>{hero_link("call-to-arms-dwight", "CTA Dwight")} (S · 1.204M)</span></div>
    </div>
    <p class="loadout-meta"><strong>Chemistry Bonus:</strong> +30% Cavalry Defense &amp; Health, +1 Combat Speed (12% at 2 heroes).</p>
    <p class="loadout-meta"><strong>When to run:</strong> Your server's top alliances stack Melee walls (<a href="{BASE}best-formations/#build-fierce-defenders-melee">Fierce Defenders</a> or <a href="{BASE}whisperers-event/">Whisperers</a>). Pair with <a href="{BASE}vehicles/?slug=war-chariot">War Chariot</a>.</p>
    <div class="loadout-actions">
      <a class="btn-primary-link" href="{BASE}formation-builder/?preset=violent-mind-cavalry">Open Violent Mind in Calculator →</a>
    </div>
  </article>

  <article class="loadout" id="negan-tyrants">
    <div class="loadout-head"><h3>Build 2: The Tyrants (Burst Sharpshooter)</h3><span class="tier-badge tier-sp">S+ · Sharpshooter</span></div>
    <div class="trio-row">
      <div class="trio-member">{icon_img(ng["icon"], cls="", eager=True)}<span><strong>Negan</strong> (S · 1.219M)</span></div>
      <div class="trio-member">{icon_img(gov["icon"], cls="", eager=True)}<span>{hero_link("governor", "Governor")} (S · 1.219M)</span></div>
      <div class="trio-member">{icon_img(pam["icon"], cls="", eager=True)}<span>{hero_link("pamela", "Pamela")} (S · 1.219M)</span></div>
    </div>
    <p class="loadout-meta"><strong>Chemistry Bonus:</strong> +30% Sharpshooter Attack &amp; Health, +1 Combat Speed (12% at 2 heroes).</p>
    <p class="loadout-meta"><strong>When to run:</strong> Punishing Cavalry marches and maximizing high-DPS boss damage in the <a href="{BASE}whisperers-event/">Whisperers PvE Event</a>. Pair with <a href="{BASE}vehicles/?slug=burn-truck">Burn Truck</a>.</p>
    <div class="loadout-actions">
      <a class="btn-primary-link" href="{BASE}formation-builder/?preset=tyrants-sharpshooter">Open Tyrants in Calculator →</a>
    </div>
  </article>
</div>
<div class="stat-kpi-grid" aria-label="Negan 10-star key stats">
  <div class="stat-kpi"><span class="stat-kpi-label">10-Star Power</span><strong>{ng["power_10s"]:,}</strong><small>Top-tier S-Rank Legendary scaling</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">10-Star Capacity</span><strong>{ng["troop_capacity_10s"]:,}</strong><small>112% Crew Atk / Def / HP</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Global Passive Buff</span><strong>+20.8% Defense</strong><small>All Fighters Defense account-wide</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Clan Store Unlock</span><strong>9,000 Prosperity</strong><small>5 Daily Standard + 5 Daily Advanced</small></div>
</div>
</section>
{next_bar}

{toc_bar([("clan-store", "Clan Store Unlock Math"), ("chemistries", "All 3 Negan Chemistries"), ("ruthless-vs-base", "Negan vs Ruthless Negan"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}

<section id="clan-store">
  <h2>How to Farm Negan in the Clan Store (9,000 Prosperity)</h2>
  <p>Once your clan crosses <strong>9,000 Clan Prosperity</strong>, Negan fragments unlock permanently in both the Daily Store (Clan Points) and Weekly Store (Rubies). Data: community Clan Store table (twds.wiki snapshot).</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Store Tab</th><th>Item</th><th>Purchase Limit</th><th>Unit Cost</th><th>Requirement</th><th>Upgrade Milestone</th></tr></thead>
    <tbody>{clan_rows}</tbody>
  </table></div>
  <ol class="step-list">
    <li><strong>Stack Clan Points daily:</strong> Donate to Clan Tech, tap every Clan Help prompt, assist Clan Building construction, and finish Clan events to fund 500,000 Clan Points/day for 5 standard fragments.</li>
    <li><strong>0 to 5-Star F2P timeline:</strong> Standard unlock + 5 stars requires <strong>1,050 fragments</strong>—210 days at 5/day from Daily Clan Points alone, or substantially faster when combined with Weekly Store Ruby buys.</li>
    <li><strong>6 to 10-Star Advanced Fragments:</strong> Start buying Daily Advanced Fragments early (5,150 needed total) so you do not stall at Level 100 once your 5-star bar finishes.</li>
  </ol>
  {fig(f"/assets/{GAME}/frames/camp-hud-overview.webp", "In-game settlement HUD showing active camp economy and top-bar resource balances used to support Clan donations and upgrades")}
</section>

<section id="chemistries">
  <h2>Negan's 3 Formation Chemistries Compared</h2>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Chemistry Trio</th><th>Troop</th><th>Partners</th><th>3-Hero Bonus</th><th>Best Use Case</th><th>Builder</th></tr></thead>
    <tbody>
      <tr><td><strong>Violent Mind</strong></td><td>Cavalry</td><td><div class="entity-cell">{icon_img(cta["icon"])}<span>Governor + Call to Arms Dwight</span></div></td><td>+30% Cavalry Def &amp; HP, +1 Speed</td><td>Countering Melee walls in PvP</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=violent-mind-cavalry">Load →</a></td></tr>
      <tr><td><strong>Tyrants</strong></td><td>Sharpshooter</td><td><div class="entity-cell">{icon_img(pam["icon"])}<span>Governor + Pamela</span></div></td><td>+30% Sharpshooter Atk &amp; HP, +1 Speed</td><td>Bursting Cavalry &amp; PvE Boss rallies</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?preset=tyrants-sharpshooter">Load →</a></td></tr>
      <tr><td><strong>The Saviours</strong></td><td>Sharpshooter</td><td><div class="entity-cell">{icon_img(surv_by["john"]["icon"])}{icon_img(surv_by["dwight"]["icon"])}<span>John + Dwight</span></div></td><td>+30% Sharpshooter Atk &amp; Def, +1 Speed</td><td>Early Sharpshooter bridge before Pamela/Governor</td><td><a class="inline-plan-link" href="{BASE}formation-builder/?s1=negan&amp;s2=john&amp;s3=dwight&amp;troop=Sharpshooter">Load →</a></td></tr>
    </tbody>
  </table></div>
</section>

<section id="ruthless-vs-base">
  <h2>Negan vs. Ruthless Negan (Which to Build First)</h2>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Hero</th><th>Troop Tag</th><th>10-Star Power</th><th>10-Star Capacity</th><th>Global Buff</th><th>Key Advantage</th></tr></thead>
    <tbody>
      <tr><td><strong>Negan</strong></td><td>Combat (Flex)</td><td>{ng["power_10s"]:,}</td><td>{ng["troop_capacity_10s"]:,}</td><td>{escape(ng["global_buff"])}</td><td>Clan Store F2P farmable + 3 Chemistry trios</td></tr>
      <tr><td><strong>Ruthless Negan</strong></td><td>Sharpshooter</td><td>{rng["power_10s"]:,}</td><td>{rng["troop_capacity_10s"]:,}</td><td>{escape(rng["global_buff"])}</td><td>Higher Attack Global Buff &amp; +120 Capacity for standalone offensive rallies</td></tr>
    </tbody>
  </table></div>
</section>

<section id="mistakes">
  <h2>Common Negan Build Mistakes</h2>
  <ul>
    <li><strong>Staying in a dead sub-9,000 Prosperity clan:</strong> Moving to an active clan above 9,000 Prosperity immediately unlocks 10 daily Negan fragment purchases for Clan Points.</li>
    <li><strong>Splitting barracks between Stables and Police Station:</strong> Because Negan fits both Violent Mind (Cavalry) and Tyrants (Sharpshooter), commit to one troop tree first and finish its <a href="{BASE}town-hall-requirements/?stage=Endgame">Lv.25 T10 barracks</a> before pivoting.</li>
    <li><strong>Ignoring Governor upgrades:</strong> Both Violent Mind and Tyrants require <strong>Governor</strong>—leveling Negan and Governor together lets you swap between Cavalry and Sharpshooters by changing only the third slot.</li>
  </ul>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "negan")}
</main>"""

    title = "Negan Build & Clan Store Guide (TWD: Survivors)"
    desc = f"Unlock Negan free via Clan Store (9,000 Prosperity) in TWD: Survivors v{patch}, compare Violent Mind Cavalry vs Tyrants Sharpshooter & Ruthless Negan."
    html = shell(
        f"{BASE}negan/", title, desc, main_html, f"/assets/{GAME}/icons/negan.webp",
        data_format="build", has_tools=False, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_whisperers_event(data: dict, pages_manifest: dict):
    patch = data["patch"]
    surv_by = {s["slug"]: s for s in data["survivors"]}
    beta = surv_by["beta"]
    alpha = surv_by["alpha"]
    lydia = surv_by["lydia"]
    trio_power = beta["power_10s"] + alpha["power_10s"] + lydia["power_10s"]
    trio_cap = beta["troop_capacity_10s"] + alpha["troop_capacity_10s"] + lydia["troop_capacity_10s"]

    ev_rows = "".join(
        f'<tr>'
        f'<td><strong>{escape(e["difficulty"])}</strong></td>'
        f'<td>{e["lv1_power"]:,}</td>'
        f'<td>{e["lv5_power"]:,}</td>'
        f'<td>{e["lv10_power"]:,}</td>'
        f'<td>{e["lv15_power"]:,}</td>'
        f'<td><strong>{e["lv20_power"]:,}</strong></td>'
        f'<td>{e["total_points"]:,}</td>'
        f'<td>{e["combat_exp"] / 1_000_000:.2f}M</td>'
        f'<td><strong>{e["leg_combat_medals"]:,}</strong> ({escape(e["medal_range"])})</td>'
        f'</tr>'
        for e in data["whisperers_event"]
    )

    faqs = [
        (
            "Which Whisperers Event levels require a Clan Rally?",
            "Levels 5, 10, 15, and 20 feature major Whisperer Boss power spikes across every difficulty tier. Solo the standard waves to save Whisperer Tokens, then call Clan Rallies for milestone bosses—especially from Headache through Hell II where Level 20 reaches 4.18M to 5.04M Walker Power.",
        ),
        (
            "How do you unlock Nightmare, Hell I, and Hell II in the Whisperers Event?",
            "You must clear all 20 levels of your currently selected difficulty tier before the event ends to unlock the next higher difficulty tier on the next event cycle.",
        ),
        (
            "What is the best troop type for Whisperers Event boss stages?",
            "Offensive Sharpshooter setups (such as The Tyrants: Negan, Governor, Pamela) or pure high-attack carries like Ezekiel excel at Whisperers Boss rallies because clearing boss waves rewards raw DPS output over defensive tanking.",
        ),
        (
            "Is The Whisperers (Beta, Alpha, Lydia) better than Fierce Defenders for PvP Melee?",
            "Fierce Defenders (Defender Maggie, Inmate Tyreese, Axel) holds the edge in raw 10-star Power (1.256M each) and Chemistry (+40% Melee Atk & Def), while The Whisperers (+30% Melee Atk & Health) remains a top aggressive Melee alternative if you already invested in Beta and Alpha.",
        ),
    ]

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?preset=whisperers-melee-offense", "Load Whisperers Preset →", "Beta + Alpha + Lydia Calc", True),
        (f"{BASE}formation-builder/?preset=tyrants-sharpshooter", "Boss Rally DPS Preset", "Tyrants Sharpshooter Calc", False),
        (f"{BASE}formation-builder/?preset=fierce-defenders-melee", "Compare Fierce Defenders", "+40% Melee Wall Calc", False),
        (f"{BASE}tier-list/?troop=Melee", "Filter Melee Heroes", "Compare 10-Star Melee stats", False),
        (f"{BASE}best-formations/?troop=Melee#troop-stats", "T1–T10 Melee Stats", "Fire Station Lv.25 table", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Best Formations", f"{BASE}best-formations/"), ("Whisperers Event & Build", f"{BASE}whisperers-event/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <a href="{BASE}best-formations/">Best Formations</a> › <span>Whisperers Event &amp; Melee Build</span></div>
<div class="page-head">
  <h1>The Whisperers Event Boss Guide &amp; Beta / Alpha Melee Build</h1>
  <p class="meta-line"><span class="meta-badge">7 PvE Boss Tiers + S+ Melee Trio · Patch v{escape(patch)}</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Event &amp; Build Quick Answer:</strong> Clear all <strong>20 Whisperers Event waves</strong> on your highest unlocked tier to farm up to <strong>239.3M Combat EXP</strong> and <strong>2,610 Legendary Combat Skill Medals</strong> (Hell II), saving Clan Rally tokens strictly for the <strong>Lv.5, Lv.10, Lv.15, and Lv.20 Boss spikes</strong>. For PvP Melee marches, pair <strong>Beta + Alpha + Lydia</strong> to activate <strong>The Whisperers</strong> (+30% Melee Attack &amp; Health, +1 Combat Speed).</p>
</div>

<section id="whisperers-build-overview">
<article class="loadout" id="whisperers-loadout">
  <div class="loadout-head"><h3>The Whisperers Trio (Beta, Alpha, Lydia — S+ Melee)</h3><span class="tier-badge tier-sp">S+ · Melee</span></div>
  <div class="trio-row">
    <div class="trio-member">{icon_img(beta["icon"], cls="", eager=True)}<span><strong>Beta</strong> (S · 1.219M)</span></div>
    <div class="trio-member">{icon_img(alpha["icon"], cls="", eager=True)}<span><strong>Alpha</strong> (S · 1.219M)</span></div>
    <div class="trio-member">{icon_img(lydia["icon"], cls="", eager=True)}<span><strong>Lydia</strong> (S · 1.158M)</span></div>
  </div>
  <p class="loadout-meta"><strong>Combined Base 10-Star Output:</strong> {trio_power:,} Power · {trio_cap:,} Troop Capacity · 96% Crew Atk/Def/HP each · +30% Melee Attack &amp; Health +1 Combat Speed.</p>
  <p class="loadout-meta"><strong>Global Buffs Stacked:</strong> Beta (+20.8% All Fighters Attack), Alpha (+20.8% All Fighters Attack), and Lydia (All Fighters Defense).</p>
  <p class="loadout-meta"><strong>Best Vehicle Pairing:</strong> <a href="{BASE}vehicles/?slug=battle-truck">Battle Truck</a> or <a href="{BASE}vehicles/?slug=burn-truck">Burn Truck</a> alongside <a href="{BASE}town-hall-requirements/?q=Fire%20Station">Fire Station Lv.25</a> T10 Melee fighters.</p>
  <div class="loadout-actions">
    <a class="btn-primary-link" href="{BASE}formation-builder/?preset=whisperers-melee-offense">Load Whisperers Trio in Calculator →</a>
    <a class="btn-secondary-link" href="{BASE}formation-builder/?preset=fierce-defenders-melee">Compare Fierce Defenders (+40%)</a>
  </div>
</article>
<div class="stat-kpi-grid" aria-label="Whisperers Event and Trio highlights" style="margin-top:1rem;">
  <div class="stat-kpi"><span class="stat-kpi-label">Difficulty Tiers</span><strong>7 Tiers (20 Waves)</strong><small>Simple through Hell II</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Boss Rally Spikes</span><strong>Lv. 5 · 10 · 15 · 20</strong><small>Up to 5,043,000 Walker Power</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Hell II Medal Yield</span><strong>2,610 Legendary</strong><small>+ 239.3M Combat &amp; Dev EXP</small></div>
  <div class="stat-kpi"><span class="stat-kpi-label">Whisperers Trio Bonus</span><strong>+30% Melee Atk/HP</strong><small>+1 Combat Speed (Beta/Alpha/Lydia)</small></div>
</div>
</section>
{next_bar}

{toc_bar([("event-table", "7-Tier Boss Power & Medal Table"), ("rally-strategy", "Boss Rally Strategy (Lv.5–20)"), ("vs-fierce", "Whisperers vs Fierce Defenders"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}

<section id="event-table">
  <h2>Whisperers PvE Event: All 7 Difficulties, Boss Power &amp; Skill Medals</h2>
  <p>Completing all 20 levels unlocks the next difficulty tier for the following event cycle. Each level awards both Combat and Development EXP plus Skill Medals: Development EXP mirrors Combat EXP across all 7 tiers, and Development Legendary Medals match Combat from Normal through Hell II (on Simple, Development awards 210 Legendary Medals across Lv.1–20 while Combat Legendary Medals start at Lv.15 for 105 total). Data: community Whisperers Event table (twds.wiki snapshot).</p>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Difficulty</th><th>Lv.1 Power</th><th>Lv.5 Boss</th><th>Lv.10 Boss</th><th>Lv.15 Boss</th><th>Lv.20 Boss</th><th>Total Points</th><th>Total Combat EXP</th><th>Total Legendary Medals</th></tr></thead>
    <tbody>{ev_rows}</tbody>
  </table></div>
  {fig(f"/assets/{GAME}/frames/school-bus-combat-frame.webp", "In-game combat encounter showing incoming walker waves and ranged projectiles along the road", eager=True)}
</section>

<section id="rally-strategy">
  <h2>How to Beat Nightmare, Hell I &amp; Hell II Boss Waves</h2>
  <ol class="step-list">
    <li><strong>Select your highest unlocked difficulty:</strong> Higher tiers drastically multiply Legendary Skill Medals (from 105 on Simple to 1,810 on Nightmare and 2,610 on Hell II), which directly fuels the 41,520 Medals needed to push heroes to Lv.140.</li>
    <li><strong>Conserve Rally Tokens for Boss waves:</strong> Solo standard waves (Lv.1–4, 6–9, 11–14, 16–19) and save Clan Rally help tokens strictly for the hard Boss spikes at <strong>Levels 5, 10, 15, and 20</strong> (on Nightmare and Hell I–II, rally Lv.19 as well if your solo march falls short of its ~4.7M–4.9M power threshold).</li>
    <li><strong>Swap to pure DPS marches for Boss Rallies:</strong> Whisperers Boss scoring favors maximum damage output over tankiness. Load offensive Sharpshooter marches like <a href="{BASE}formation-builder/?preset=tyrants-sharpshooter">The Tyrants</a> or high-attack carries like <a href="{BASE}ezekiel/">Ezekiel</a>, and activate clan attack buffs before launching Lv.15/20 rallies.</li>
    <li><strong>Rotate daily Clan helps:</strong> Helping clanmates clear their Whisperers Boss rallies earns up to 20 extra tokens per day so the whole alliance can finish Lv.20 and unlock the next tier together.</li>
  </ol>
</section>

<section id="vs-fierce">
  <h2>The Whisperers vs. Fierce Defenders (Melee Comparison)</h2>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>Metric</th><th>The Whisperers (Beta / Alpha / Lydia)</th><th>Fierce Defenders (Maggie / Tyreese / Axel)</th></tr></thead>
    <tbody>
      <tr><td><strong>Core Trio Portraits</strong></td><td><div class="entity-cell">{icon_img(beta["icon"])}{icon_img(alpha["icon"])}{icon_img(lydia["icon"])}<span>Beta, Alpha, Lydia</span></div></td><td><div class="entity-cell">{icon_img(surv_by["defender-maggie"]["icon"])}{icon_img(surv_by["inmate-tyreese"]["icon"])}{icon_img(surv_by["axel"]["icon"])}<span>Maggie, Tyreese, Axel</span></div></td></tr>
      <tr><td><strong>3-Hero Chemistry Bonus</strong></td><td>+30% Melee Attack &amp; Health, +1 Combat Speed</td><td><strong>+40% Melee Attack &amp; Defense, +1 Combat Speed</strong></td></tr>
      <tr><td><strong>Combined 10-Star Power</strong></td><td>{trio_power:,}</td><td><strong>3,768,000</strong> (1,256,000 each)</td></tr>
      <tr><td><strong>Combined 10-Star Capacity</strong></td><td>{trio_cap:,}</td><td><strong>19,656</strong> (6,552 each)</td></tr>
      <tr><td><strong>Crew Boost per Hero</strong></td><td>96% Atk / Def / HP</td><td><strong>128% Atk / Def / HP</strong></td></tr>
      <tr><td><strong>Best Role</strong></td><td>Aggressive Melee pressure &amp; strong Attack Global Buffs (+41.6% combined from Beta &amp; Alpha)</td><td>Highest late-game Melee defensive wall &amp; highest flat Chemistry multiplier</td></tr>
    </tbody>
  </table></div>
</section>

<section id="mistakes">
  <h2>Common Whisperers Event &amp; Build Mistakes</h2>
  <ul>
    <li><strong>Burning Rally Tokens on Lv.1–4 trash waves:</strong> Running out of tokens before Lv.15 and Lv.20 blocks you from clearing all 20 stages and delays unlocking the next difficulty by an entire cycle.</li>
    <li><strong>Sending defensive tank marches into Lv.20 Boss rallies:</strong> Pure mitigation heroes deal too little damage under boss timers—swap to offensive Sharpshooter or Attack-buffed lineups for PvE bosses.</li>
    <li><strong>Running Beta &amp; Alpha without Lydia in PvP:</strong> Missing the third Whisperer drops your Chemistry from +30% Atk/HP +1 Speed down to +12% with no Speed bonus.</li>
  </ul>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "whisperers-event")}
</main>"""

    title = "Whisperers Event & Beta/Alpha Build (TWD: Survivors)"
    desc = f"Simple to Hell II Whisperers Event Boss power and Skill Medal table in TWD: Survivors v{patch}, Lv.5/10/15/20 rally tips & Beta/Alpha/Lydia Melee build."
    html = shell(
        f"{BASE}whisperers-event/", title, desc, main_html, f"/assets/{GAME}/icons/alpha.webp",
        data_format="build", has_tools=False, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_townhall(data: dict, pages_manifest: dict):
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

    next_bar = next_action_bar([
        (f"{BASE}town-hall-requirements/?stage=Endgame", "Filter TH 19–25 Costs", "Endgame Wall & Bullet spikes", False),
        (f"{BASE}town-hall-requirements/?stage=Mid", "Filter TH 11–18 Costs", "Square Queue 3 & 4 unlocks", False),
        (f"{BASE}vehicles/?role=Economy", "Cut Costs: Bus & RV", "159,955 Steel economy priority", False),
        (f"{BASE}formation-builder/?tier=10", "Plan T10 March →", "Formation & Troop Calculator", True),
        (f"{BASE}best-formations/?troop=Melee#troop-stats", "Lv.25 Barracks Unlocks", "T1–T10 troop power table", False),
    ])

    crumbs = [("TWD: Survivors", BASE), ("Town Hall 1-25", f"{BASE}town-hall-requirements/")]
    main_html = f"""<main id="main" class="guide-main">
<div class="breadcrumbs"><a href="{BASE}">TWD: Survivors</a> › <span>Town Hall Requirements</span></div>
<div class="page-head">
  <h1>Town Hall 1–25 Upgrade Requirements &amp; Base Layout</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(patch)} · Complete Lv.1–{n_th} Table</span><span>Megabonk.org · Updated {escape(data["updated"])}</span></p>
</div>

<div class="answer-box">
  <p><strong>Fastest path to TH 25:</strong> Keep your <strong>Wall</strong> and <strong>Square</strong> paired with every Town Hall tier from Lv.12 onward, plan ahead for TH 25's hard prerequisites (<strong>Square 24, Broadcast Station 24, and Wall 24</strong>—which requires Fire Station, Police Station, and Stable Lv.24), and keep Hospital upgraded as a practical combat-sustain priority alongside the <a href="{BASE}vehicles/?slug=school-bus">School Bus vehicle</a> and Samantha.</p>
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
  <button type="button" class="btn-share" data-filter-share>Copy Filter Link</button>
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
{next_bar}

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
    <li><strong>Upgrade construction reducers before TH 18+:</strong> Level <strong>Samantha</strong> (Development survivor) and the <a href="{BASE}vehicles/?slug=school-bus">School Bus</a> vehicle before starting multi-week upgrades to cut tens of millions of Veggies, Water, Lumber, and Meat.</li>
    <li><strong>Train one primary troop tier to T9–T10:</strong> Troop count and higher-tier unlocks (Fire Station / Police Station / Stables Lv.25) account for the largest permanent power spikes alongside 10-star <a href="{BASE}tier-list/?tier=S%2B">Combat Survivors</a>.</li>
  </ul>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "town-hall-requirements")}
</main>"""

    # Protected TDK (00 §5A)
    title = "Town Hall 1-25 Requirements & Base Layout (TWD: Survivors)"
    desc = f"Complete Town Hall 1-{n_th} and Wall prerequisites, exact resource costs, base build times, Square march queues, and Settlement Siege layout tips."
    html = shell(
        f"{BASE}town-hall-requirements/", title, desc, main_html, f"/assets/{GAME}/frames/camp-hud-overview.webp",
        data_format="other", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_vehicles(data: dict, pages_manifest: dict):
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
            f'<td><a class="inline-plan-link" href="{BASE}formation-builder/?veh={quote(v["slug"])}">Equip →</a></td>'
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

    next_bar = next_action_bar([
        (f"{BASE}formation-builder/?veh=police-truck", "Test in Calculator →", "Pair vehicle with 3-hero trio", True),
        (f"{BASE}vehicles/?role=Economy", "Filter Economy (Bus/RV)", "159,955 Steel savers", False),
        (f"{BASE}vehicles/?role=Endgame+Combat", "Filter PvP Trucks (4)", "469,958 Steel endgame tier", False),
        (f"{BASE}town-hall-requirements/?stage=Endgame", "TH 19–25 Cost Table", "See how School Bus pays back", False),
        (f"{BASE}negan/", "Pair With Negan Trios", "War Chariot & Burn Truck", False),
    ])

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
      <option value="Utility">Utility / Mid-Game (2)</option>
      <option value="Starter">Starter (Carriage)</option>
    </select>
  </div>
  <div class="filter-field">
    <label for="veh-sort">Sort by</label>
    <select id="veh-sort" data-sort-select>
      <option value="default">Recommended Order</option>
      <option value="steel-asc">Lowest Steel Cost</option>
      <option value="steel-desc">Highest Steel Cost</option>
      <option value="name-asc">Name (A-Z)</option>
    </select>
  </div>
  <button type="button" class="btn-reset" data-filter-reset>Reset</button>
  <button type="button" class="btn-share" data-filter-share>Copy Filter Link</button>
</div>
<p id="vehicle-table-count" class="result-count" aria-live="polite">Showing {n_veh} of {n_veh} vehicles</p>
<div class="table-wrap"><table id="vehicle-table" class="data-table">
  <thead><tr><th>Vehicle</th><th>Role</th><th>Copper</th><th>Iron</th><th>Steel</th><th>Total Materials</th><th>Upgrade Priority</th><th>Builder</th></tr></thead>
  <tbody>
    {"".join(rows)}
    <tr class="empty-row is-hidden"><td colspan="8">No vehicles match that filter. Click Reset to view all {n_veh} vehicles.</td></tr>
  </tbody>
</table></div>

{toc_bar([("economy-priority", "RV vs. School Bus Priority"), ("war-carts", "War Carts & Reset Rules"), ("faq", "FAQ")])}
{next_bar}

<section id="economy-priority">
  <h2>Why School Bus &amp; RV Come Before Combat Trucks</h2>
  <div class="info-grid">
    <div class="info-card">
      <h3>School Bus — Construction Saver</h3>
      <p>Costs <strong>100,202 Copper / 236,913 Iron / 159,955 Steel</strong> (497,070 total materials) and lowers construction costs across all non-Bullet resources—paying itself back rapidly during the <a href="{BASE}town-hall-requirements/?stage=Endgame">Town Hall 18–25 climb</a>.</p>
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
{related_section_html(pages_manifest, "vehicles")}
</main>"""

    # Protected TDK (00 §5A)
    title = "Best Vehicles & War Carts Guide (TWD: Survivors)"
    desc = f"Upgrade material costs (Copper, Iron, Steel) for all {n_veh} vehicles in The Walking Dead: Survivors, RV vs School Bus priority, and War Carts guide."
    html = shell(
        f"{BASE}vehicles/", title, desc, main_html, f"/assets/{GAME}/frames/war-carts-upgrading.webp",
        data_format="other", has_tools=True, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_pc_download_mods(data: dict, pages_manifest: dict):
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

    next_bar = next_action_bar([
        (f"{BASE}codes/", "Safe Free Rubies: Codes", "Redeem active gift codes", False),
        (f"{BASE}formation-builder/?preset=love-triangle-f2p", "Plan Starter Squad →", "F2P Formation Calculator", True),
        (f"{BASE}town-hall-requirements/?stage=Early", "TH 1–10 Early Plan", "Unlock Square Queues fast", False),
        (f"{BASE}mystery-quiz-answers/", "76 Quiz Answers", "Fast Exploration Event loot", False),
    ])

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
{next_bar}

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
    <li><strong>Cut upgrade bills legally:</strong> Prioritize the <a href="{BASE}vehicles/?role=Economy">School Bus and RV vehicles</a> alongside Development survivors Samantha and Inventor Eugene to save tens of millions of resources on the road to Town Hall 25.</li>
  </ul>
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "pc-download-and-mods")}
</main>"""

    # Protected TDK (00 §5A)
    title = "The Walking Dead: Survivors PC Download & Mod Safety"
    desc = f"Official Windows PC client (twdsetup.exe), iOS v{patch} & Android requirements, online multiplayer rules, and why Mod APKs risk bans."
    html = shell(
        f"{BASE}pc-download-and-mods/", title, desc, main_html, f"/assets/{GAME}/frames/pc-official-portal.webp",
        data_format="platform", has_tools=False, breadcrumbs=crumbs, faq_items=faqs
    )
    return html, faqs


def build_quiz(data: dict, pages_manifest: dict):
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

    next_bar = next_action_bar([
        (f"{BASE}mystery-quiz-answers/?cat=TWD+Lore", f"Filter TWD Lore ({n_lore})", "Comic & character trivia", False),
        (f"{BASE}mystery-quiz-answers/?cat=Game+Mechanics", f"Filter Mechanics ({n_mech})", "Shield, camp & clan rules", False),
        (f"{BASE}codes/", "Active Gift Codes", "Claim free Rubies & crates", False),
        (f"{BASE}formation-builder/", "Formation Calculator →", "Optimize your event squad", True),
    ])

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
  <button type="button" class="btn-share" data-filter-share>Copy Filter Link</button>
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
  {next_bar}
  <h2>Quick Exploration Event Tips</h2>
  <p>Data note: all {n_quiz} prompts come from the single-source community quiz archive (twds.wiki, Jun 2023 snapshot). Pair daily quiz rewards with active <a href="{BASE}codes/">gift codes</a> and keep your <a href="{BASE}town-hall-requirements/?stage=Mid">Town Hall and Square</a> queues rolling while clearing map nodes.</p>
  {fig(f"/assets/{GAME}/frames/camp-hud-overview.webp", "In-game settlement camp HUD displaying top resource counters, a left-side construction icon, and settlement buildings")}
</section>

{faq_section(faqs)}
{related_section_html(pages_manifest, "mystery-quiz-answers")}
</main>"""

    # Protected TDK (00 §5A)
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
    <li><strong>Official Storefronts &amp; Portals:</strong> Current version v{escape(patch)} (Dec 21, 2026), download sizes (iOS/Apple Silicon 916.3 MB, Windows installer <code>twdsetup.exe</code> 34.8 MB), iOS/Android ratings, and platform availability are checked directly against Apple's iTunes Lookup API, Google Play, and <code>twds.elex.com</code>.</li>
    <li><strong>Structured Community Tables (Dated Snapshots):</strong> 10-star combat stats for {n_surv} survivors, all {n_chem} Formation Chemistry trios, 0–10 star fragment &amp; historical Elite pricing archives, Clan Store Negan costs (9,000 Prosperity), all 7 Whisperers PvE Event difficulties, Town Hall 1–25 prerequisites, T1–T10 troop tables &amp; 9 vehicle costs, and {n_quiz} Mystery Quiz answers are clearly dated and separated from official v{escape(patch)} store metadata.</li>
    <li><strong>Dual-Clock Code Policy:</strong> Gift codes separate official expiration timestamps (populated only when explicitly published by Elex) from community-reported cutoffs and drops with no announced end date (tracked via manual review dates), keeping {len(codes_state["active"])} active entries distinct from retired historical codes.</li>
  </ul>
</section>
<section class="section-block">
  <h2>Covered Guides</h2>
  <p>Explore our <a href="{BASE}codes/">gift codes</a>, <a href="{BASE}tier-list/">{n_surv}-survivor tier list</a>, <a href="{BASE}formation-builder/">interactive Formation &amp; Chemistry Calculator</a>, <a href="{BASE}best-formations/">{n_chem} chemistry formations</a>, dedicated guides for <a href="{BASE}ezekiel/">Ezekiel</a>, <a href="{BASE}negan/">Negan</a>, and the <a href="{BASE}whisperers-event/">Whisperers Event</a>, plus <a href="{BASE}town-hall-requirements/">Town Hall 1–25 requirements</a>, <a href="{BASE}vehicles/">vehicles &amp; War Carts</a>, <a href="{BASE}pc-download-and-mods/">PC download safety</a>, and <a href="{BASE}mystery-quiz-answers/">{n_quiz} Mystery Quiz answers</a>. Report corrections via our <a href="{BASE}contact/">Contact page</a>.</p>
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
    <li>Noting Town Hall cost updates, Whisperers Event changes, War Cart changes, or mobile display issues.</li>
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
  <div class="info-card"><h3><a href="{BASE}formation-builder/">Formation &amp; Chemistry Calculator</a></h3><p>Build 3-hero trios, inspect T1-T10 counters, and share build URLs.</p></div>
  <div class="info-card"><h3><a href="{BASE}codes/">Tracked Gift Codes ({n_active})</a></h3><p>Copy active tracked codes and follow in-game Settings steps.</p></div>
  <div class="info-card"><h3><a href="{BASE}tier-list/">Survivor Tier List ({n_surv})</a></h3><p>Compare 10-star Power, Troop Capacity, and Global Buffs.</p></div>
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
        '<p>Updated 01 Jan 2027. The Walking Dead: Survivors Formation &amp; Chemistry Calculator, tier list filters, Formation Chemistry and troop tables, Town Hall 1-25 and vehicle tables, Mystery Quiz search, and gift code copy buttons run locally in your browser in memory only, encoding optional shareable selections solely into URL query parameters. '
        'They do not store personal data, write browser storage or cookies, transmit form input, or connect to Elex, Galaxy Play, Apple, or Google accounts. '
        'Ordinary The Walking Dead: Survivors guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to twds.elex.com, twds-pay.elex.com, Discord, and app stores open third-party sites governed by their own policies.</p>'
    )
    if anchor in txt:
        txt, count = re.subn(rf'<h2 id="{GAME}">.*?</p>', block, txt, count=1, flags=re.S)
        if count != 1:
            raise RuntimeError(f"Expected 1 replacement for privacy anchor {GAME}, got {count}")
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
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/codes/index.html",
            f"{GAME}/tier-list/index.html",
            f"{GAME}/formation-builder/index.html",
            f"{GAME}/best-formations/index.html",
            f"{GAME}/ezekiel/index.html",
            f"{GAME}/negan/index.html",
            f"{GAME}/whisperers-event/index.html",
            f"{GAME}/town-hall-requirements/index.html",
            f"{GAME}/vehicles/index.html",
            f"{GAME}/pc-download-and-mods/index.html",
            f"{GAME}/mystery-quiz-answers/index.html",
            f"{GAME}/about/index.html",
            f"{GAME}/contact/index.html",
            f"{GAME}/404.html",
        ]
        new_block = {}
        for rel in all_rel:
            html = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(candidates(html))
            new_block[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_the_walking_dead_survivors.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "No equivalent translated page.",
            }
        rebuilt = {}
        inserted = False
        for k, v in pages_map.items():
            if k.startswith(f"{GAME}/") or k.startswith(f"/{GAME}/"):
                if not inserted:
                    rebuilt.update(new_block)
                    inserted = True
                continue
            rebuilt[k] = v
        if not inserted:
            rebuilt.update(new_block)
        obj["pages"] = rebuilt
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
        f"{GAME}/formation-builder/index.html",
        f"{GAME}/best-formations/index.html",
        f"{GAME}/ezekiel/index.html",
        f"{GAME}/negan/index.html",
        f"{GAME}/whisperers-event/index.html",
        f"{GAME}/town-hall-requirements/index.html",
        f"{GAME}/vehicles/index.html",
        f"{GAME}/pc-download-and-mods/index.html",
        f"{GAME}/mystery-quiz-answers/index.html",
    ]
    tool_pages = [
        f"{GAME}/codes/index.html",
        f"{GAME}/tier-list/index.html",
        f"{GAME}/formation-builder/index.html",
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
        "authorization": f"{BUILD_DATE} TWDS-BUQUAN user-authorized local in-memory Formation Calculator, table filter, URL share & safe copy script for The Walking Dead: Survivors guide pages; zero network or storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} TWDS-BUQUAN entity pages & URL calculator"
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
        f"{SITE}{BASE}formation-builder/",
        f"{SITE}{BASE}best-formations/",
        f"{SITE}{BASE}ezekiel/",
        f"{SITE}{BASE}negan/",
        f"{SITE}{BASE}whisperers-event/",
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
        "action": "Codes & calculator",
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
    codes_html, codes_faq = build_codes(data, codes_state, pages_manifest)
    tier_html, tier_faq = build_tier_list(data, pages_manifest)
    builder_html, builder_faq = build_formation_builder(data, pages_manifest)
    form_html, form_faq = build_formations(data, pages_manifest)
    ez_html, ez_faq = build_ezekiel(data, pages_manifest)
    ng_html, ng_faq = build_negan(data, pages_manifest)
    wh_html, wh_faq = build_whisperers_event(data, pages_manifest)
    th_html, th_faq = build_townhall(data, pages_manifest)
    veh_html, veh_faq = build_vehicles(data, pages_manifest)
    pc_html, pc_faq = build_pc_download_mods(data, pages_manifest)
    quiz_html, quiz_faq = build_quiz(data, pages_manifest)
    about_html = build_about(data, codes_state)
    contact_html = build_contact(data)
    err_html = build_404(data, codes_state)

    outputs = {
        f"{GAME}/index.html": home_html,
        f"{GAME}/codes/index.html": codes_html,
        f"{GAME}/tier-list/index.html": tier_html,
        f"{GAME}/formation-builder/index.html": builder_html,
        f"{GAME}/best-formations/index.html": form_html,
        f"{GAME}/ezekiel/index.html": ez_html,
        f"{GAME}/negan/index.html": ng_html,
        f"{GAME}/whisperers-event/index.html": wh_html,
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
        f"{GAME}/formation-builder/index.html": builder_faq,
        f"{GAME}/best-formations/index.html": form_faq,
        f"{GAME}/ezekiel/index.html": ez_faq,
        f"{GAME}/negan/index.html": ng_faq,
        f"{GAME}/whisperers-event/index.html": wh_faq,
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

    # 1. Baseline render & JSON-LD / anchor integrity across all 15 HTML outputs
    base_dt = parse_as_of(codes_payload["updated"], codes_payload["updated"])
    outputs, _faqs, state = render_all(base_dt, data, codes_payload, manifest)
    must(len(outputs) == 15, f"expected 15 rendered HTML pages, got {len(outputs)}")
    must(len(state["active"]) >= 8, f"expected >=8 active codes on {codes_payload['updated']}, got {len(state['active'])}")
    must(len(state["expired"]) == 7, f"expected 7 expired codes, got {len(state['expired'])}")
    for rel, html in outputs.items():
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            parsed = json.loads(m.group(1))
            must("@context" in parsed, f"invalid JSON-LD in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html))
        for href in re.findall(r'href="#([^"]+)"', html):
            must(href in ids, f"missing anchor #{href} in {rel}")

    # 1b. Verify new entity pages, calculator presets, and Cavalry T9 correction
    must("Cavalry T9" in outputs[f"{GAME}/best-formations/index.html"], "Cavalry T9 fix missing in best-formations")
    must("?preset=elite-warriors-ezekiel" in outputs[f"{GAME}/ezekiel/index.html"], "Ezekiel page missing calculator preset link")
    must("9,000 Prosperity" in outputs[f"{GAME}/negan/index.html"] and "?preset=violent-mind-cavalry" in outputs[f"{GAME}/negan/index.html"], "Negan page missing Clan Store or preset link")
    must("Hell II" in outputs[f"{GAME}/whisperers-event/index.html"] and "5,043,000" in outputs[f"{GAME}/whisperers-event/index.html"], "Whisperers page missing Hell II boss power")
    must('id="twds-builder-data"' in outputs[f"{GAME}/formation-builder/index.html"], "Formation builder missing inline JSON payload")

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
    # Historical replay prior to Dec 28 must hide Dec 28/30 codes (no future leak) while keeping historical expired archive
    replay_dec23 = filter_codes(codes_payload, parse_as_of("2026-12-23T12:00:00Z", codes_payload["updated"]))
    must(all(c["code"] != "WarmthInWinter" for c in replay_dec23["active"]), "future code leaked into historical replay")
    must(len(replay_dec23["expired"]) >= 5, "historical expired archive must be preserved on replay")
    # Real TWD2521V has expires_at=None, review_by=2026-12-27 -> stays active past 2026-12-27 with overdue_review=True
    after_twd = filter_codes(codes_payload, parse_as_of("2026-12-28T12:00:00Z", codes_payload["updated"]))
    twd_entry = next((c for c in after_twd["active"] if c["code"] == "TWD2521V"), None)
    must(twd_entry is not None and twd_entry["overdue_review"] is True, "TWD2521V must flag overdue_review rather than auto-expiring without official UTC")
    # Imogene null DEF/HP must render Unknown, never 0.0%
    tier_html = outputs[f"{GAME}/tier-list/index.html"]
    must("Imogene" in tier_html and "66.0% / Unknown / Unknown" in tier_html and "59.05% / 0.0%" not in tier_html, "Imogene null stats must render as Unknown")

    # 3. Overdue review_by & historical replay decoupling
    overdue = filter_codes(codes_payload, parse_as_of("2027-01-20T12:00:00Z", codes_payload["updated"]))
    must(overdue["needs_review"] is True, "needs_review must turn True past review_by")
    must(overdue["is_historical_replay"] is True, "is_historical_replay must be True when as_of != updated")
    ov_html, _ = build_codes(data, overdue, manifest)
    must("Scheduled manual re-check due" in ov_html, "codes page must surface overdue review warning")
    must("Status 2027-01-20" in ov_html and f"snapshot {codes_payload['updated']}" in ov_html, "replay date must decouple from data_updated")

    # 4. Zero active codes graceful rendering
    empty_codes = copy.deepcopy(codes_payload)
    for c in empty_codes["codes"]:
        c["expires_at"] = "2020-01-01T00:00:00Z"
    zero_state = filter_codes(empty_codes, base_dt)
    must(len(zero_state["active"]) == 0, "zero-active fixture must produce 0 active codes")
    z_home, _ = build_home(data, zero_state, manifest)
    z_codes, _ = build_codes(data, zero_state, manifest)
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

    print("PASS: The Walking Dead: Survivors self-test passed (15 pages, presets, Cavalry T9, dual-clock, 0-active, minus-1 mutations, JSON-LD, anchors, 404 shell).")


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
    gidx_script = ROOT / "scripts/build_games_index.py"
    if gidx_script.exists():
        subprocess.run([sys.executable, str(gidx_script)], check=True)
    sync_pages_list()

    subprocess.run([sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--sync-dates"], check=True)
    sync_404_shell()
    sync_game_seo(faqs)

    print(f"Built {len(outputs)} The Walking Dead: Survivors pages (active codes={len(codes_state['active'])}, as_of={codes_state['as_of_date']}).")


if __name__ == "__main__":
    main()
