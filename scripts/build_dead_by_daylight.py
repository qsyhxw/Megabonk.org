"""Build the Dead by Daylight game hub, 5 data-driven guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, stdlib only):
- Roster, builds & perks: data/dead-by-daylight-data.json
- Dual-clock codes data: data/dead-by-daylight-codes.json
- Page manifest: data/dead-by-daylight-pages.json (synced via scripts/register_page.py)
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

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/dead-by-daylight/"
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
    return json.loads((ROOT / "data/dead-by-daylight-data.json").read_text(encoding="utf-8"))


def load_codes_data():
    return json.loads((ROOT / "data/dead-by-daylight-codes.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def parse_as_of(raw_val, default_date_str):
    if raw_val:
        s = raw_val.strip()
        if len(s) == 10:
            return datetime.datetime.fromisoformat(s + "T12:00:00+00:00")
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return datetime.datetime.fromisoformat(default_date_str + "T12:00:00+00:00")


def filter_codes(codes_payload, as_of_dt):
    """Dual-clock code classifier (00 §0.2 #8): respects added lower-bound, expires_at upper-bound, and review_by."""
    as_of_date = as_of_dt.date()
    active_limited = []
    active_permanent = []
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
            if as_of_dt > exp_dt:
                is_expired = True
        elif entry.get("expired_on"):
            exp_date = datetime.date.fromisoformat(entry["expired_on"])
            if as_of_date >= exp_date:
                is_expired = True
        if is_expired:
            expired.append(entry)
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
        if entry.get("category") == "permanent":
            active_permanent.append(item)
        else:
            active_limited.append(item)

    active_all = active_limited + active_permanent
    total_bp = sum(int(c.get("bloodpoints", 0)) for c in active_all)
    return {
        "as_of_date": as_of_date.isoformat(),
        "limited": active_limited,
        "permanent": active_permanent,
        "active": active_all,
        "expired": expired,
        "total_bp": total_bp,
        "needs_review": needs_review,
    }


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def icon_img(src, size=34, cls="row-icon"):
    w, h = image_dims(src)
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{w}" height="{h}" alt="" loading="lazy">'


def fig(src, alt, eager=False, caption=""):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    cap = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    return f'<figure class="shot"><img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">{cap}</figure>'


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def unlock_slug(label):
    s = label.lower()
    if "base" in s or "general" in s or "free" in s:
        return "free"
    if "licensed" in s:
        return "licensed"
    return "shards"


def unlock_short(label):
    s = label.lower()
    if "base" in s or "general" in s:
        return "Base Game (Free)"
    if "free" in s:
        return "Free Chapter"
    if "licensed" in s:
        return "Licensed DLC"
    return "Shards / DLC"


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash("assets/dead-by-daylight/theme.css")
    hub_v = asset_hash("assets/dead-by-daylight/hub.css") if home else ""
    tools_v = asset_hash("assets/dead-by-daylight/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "dead-by-daylight-theme guide-layout " + ("dead-by-daylight-hub" if home else "dead-by-daylight-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/dead-by-daylight/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/dead-by-daylight/tools.js?v={tools_v}"></script>' if tools else ""

    og_url = f"{SITE}{BASE}" if error else f"{SITE}{route}"
    canon_tag = f'<link rel="canonical" href="{og_url}">'

    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'{canon_tag}'
        f'{robots}'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{og_url}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/assets/dead-by-daylight/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/dead-by-daylight/favicon.svg">'
        f'<link rel="icon" type="image/png" sizes="64x64" href="/assets/dead-by-daylight/favicon-64.png">'
        f'<link rel="apple-touch-icon" href="/assets/dead-by-daylight/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/dead-by-daylight/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/dead-by-daylight/logo.svg" width="38" height="38" alt="">'
        f'<span><span class="brand-title">Dead by Daylight</span><small>Patch 10.3.2b Guides &amp; Meta</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Dead by Daylight guides"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Dead by Daylight guides"></nav></details>'
        f'</div></header>'
        f'{main_html}'
        f'<footer class="site-footer"></footer></body></html>'
    )
    return clean_html(html)


def render_tier_grid(rows, id_prefix, limit_per_tier=None):
    buckets = {"S": [], "A": [], "B": []}
    for r in rows:
        t = r["tier"]
        if t in buckets:
            if limit_per_tier is None or len(buckets[t]) < limit_per_tier.get(t, 8):
                buckets[t].append(r)
    parts = []
    for t in ("S", "A", "B"):
        chips = "".join(
            f'<a class="entity-chip" href="#{id_prefix}{escape(r["slug"])}">'
            f'{icon_img(r["icon"], 34, "row-icon")}<span>#{r["rank"]} {escape(r["name"])}</span></a>'
            for r in buckets[t]
        )
        parts.append(
            f'<div class="tier-row"><div class="tier-badge tier-{t.lower()}">{t}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    return f'<div class="tier-grid">{"".join(parts)}</div>'


def build_home(data, codes_state):
    n_surv = len(data["survivors"])
    n_kill = len(data["killers"])
    n_perks = len(data["survivor_perks"])
    n_builds = len(data["builds"])
    n_active_codes = len(codes_state["active"])
    n_limited_codes = len(codes_state["limited"])
    total_bp = codes_state["total_bp"]
    hero_w, hero_h = image_dims("/assets/dead-by-daylight/promo/hero-dbd-800.webp")

    top_survs = [s for s in data["survivors"] if s["tier"] == "S"][:5]
    top_kills = [k for k in data["killers"] if k["tier"] == "S"][:5]
    preview_codes = codes_state["limited"][:4] if codes_state["limited"] else codes_state["permanent"][:4]

    surv_preview_li = "".join(
        f'<li>{icon_img(s["icon"], 30, "row-icon")}<a href="{BASE}best-survivors/#row-{escape(s["slug"])}">{escape(s["name"])}</a>'
        f'<span class="tag-chip">{escape(s["perks"][0]) if s["perks"] else ""}</span></li>'
        for s in top_survs
    )
    kill_preview_li = "".join(
        f'<li>{icon_img(k["icon"], 30, "row-icon")}<a href="{BASE}killer-tier-list/#row-{escape(k["slug"])}">{escape(k["name"])}</a>'
        f'<span class="tag-chip">{k["speed"]} m/s</span></li>'
        for k in top_kills
    )
    if preview_codes:
        codes_preview_li = "".join(
            f'<li><code class="code-str">{escape(c["code"])}</code><span>{escape(c["reward"])}</span></li>'
            for c in preview_codes
        )
    else:
        codes_preview_li = '<li><span>No active promotional codes on record for this date.</span></li>'

    n_free_survs = sum(1 for s in data["survivors"] if unlock_slug(s["unlock"]) == "free")
    task_cards = [
        (f"{BASE}best-survivors/", "/assets/dead-by-daylight/icons/ui/survivors.webp", "Best Survivors Tier List", f"All {n_surv} Survivors ranked for Prestige perk priority and free unlocks."),
        (f"{BASE}survivor-builds/", "/assets/dead-by-daylight/icons/perks/sprint-burst.webp", "Best Survivor Builds", f"{n_builds} Patch {data['patch']} loadouts for solo queue, gen rush, chase, and beginners."),
        (f"{BASE}killer-tier-list/", "/assets/dead-by-daylight/icons/ui/killers.webp", "Killer Tier List", f"All {n_kill} Killers ranked with Dec 17 Live Balance stats and movement speeds."),
        (f"{BASE}survivor-perks/", "/assets/dead-by-daylight/icons/ui/perks.webp", "Survivor Perks Database", f"Search and filter all {n_perks} active Survivor perks by character and role."),
        (f"{BASE}codes/", "/assets/dead-by-daylight/icons/ui/bloodpoints.webp", "Active Store Codes", f"{n_active_codes} active codes ({total_bp:,} Bloodpoints) with one-click copy."),
        (f"{BASE}best-survivors/?unlock=free#roster-table", "/assets/dead-by-daylight/icons/survivors/meg-thomas.webp", "Free Roster Filter", f"Jump straight to all {n_free_survs} Base Game & Free Chapter survivors you can Prestige without DLC."),
    ]
    surv_tasks = task_cards[0], task_cards[1], task_cards[3]
    kill_tasks = task_cards[2], task_cards[4], task_cards[5]
    surv_links_html = "".join(
        f'<a class="dbd-role-link" href="{escape(href, quote=True)}">'
        f'<img src="{escape(ic, quote=True)}" width="36" height="36" alt="" loading="eager">'
        f'<div><strong>{escape(lbl)}</strong><p>{escape(txt)}</p></div><span aria-hidden="true">→</span></a>'
        for href, ic, lbl, txt in surv_tasks
    )
    kill_links_html = "".join(
        f'<a class="dbd-role-link" href="{escape(href, quote=True)}">'
        f'<img src="{escape(ic, quote=True)}" width="36" height="36" alt="" loading="eager">'
        f'<div><strong>{escape(lbl)}</strong><p>{escape(txt)}</p></div><span aria-hidden="true">→</span></a>'
        for href, ic, lbl, txt in kill_tasks
    )
    surv_avatars = "".join(
        f'<a class="dbd-mini-unit" href="{BASE}best-survivors/#row-{escape(s["slug"])}">{icon_img(s["icon"], 30, "row-icon")}<span>{escape(s["name"])}</span></a>'
        for s in top_survs[:4]
    )
    kill_avatars = "".join(
        f'<a class="dbd-mini-unit" href="{BASE}killer-tier-list/#row-{escape(k["slug"])}">{icon_img(k["icon"], 30, "row-icon")}<span>{escape(k["name"])}</span></a>'
        for k in top_kills[:4]
    )

    updates_html = "".join(
        f'<li><span class="update-date">{escape(u["date"])} · {escape(u["patch"])}</span>'
        f'<strong><a href="{escape(u["href"], quote=True)}">{escape(u["title"])}</a></strong>'
        f'<span>{escape(u["summary"])}</span></li>'
        for u in data["updates"]
    )

    faqs = [
        (
            "Who are the best Survivors to unlock first in Dead by Daylight?",
            f"All {n_surv} Survivors share the same base movement speed and hitbox, so start by Prestiging Meg Thomas (Sprint Burst, Adrenaline), Kate Denson (Windows of Opportunity), Zarina Kassir (Off the Record), Feng Min (Lithe), and Bill Overbeck (Unbreakable, Borrowed Time)."
        ),
        (
            "What is the latest Dead by Daylight patch and active seasonal event?",
            f"As of 23 December 2026, Dead by Daylight runs on Patch {data['patch']} following the December 17 Live Balance Update and the Patch 10.3.0 Terrifier Chapter. The {data['event']['name']} winter event runs until January 5, 2027 (with 500 daily Advent Calendar Iridescent Shards and 1,000 on Dec 24, 25, and 31), followed by {data['event']['next_modifier']}."
        ),
        (
            "How many Dead by Daylight codes are active right now?",
            f"There are {n_active_codes} active codes listed ({n_limited_codes} limited-time and {len(codes_state['permanent'])} permanent codes) worth {total_bp:,} Bloodpoints plus cosmetic charms and banners. Redeem them inside the in-game Store under the Redeem button."
        ),
        (
            "Does Dead by Daylight support crossplay and cross-progression?",
            "Yes. Dead by Daylight supports crossplay across PC (Steam, Epic Games Store, Microsoft Store), PlayStation 4 and 5, Xbox One and Series X|S, and Nintendo Switch, along with cross-progression via a Behaviour Account."
        ),
        (
            "Who is the strongest Killer after the December 17 Live Balance Update?",
            "The Nurse, The Blight, The Hillbilly, The Spirit, and The Ghoul remain the S-tier meta leaders. In the December 17 Live Balance Update, The Judgment regained momentum with a 7s Divine Light cooldown and 45s Zealous duration, while The Legion settled at 5.4 m/s Feral Frenzy speed."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<section class="dbd-fog-hero">'
        f'<div class="wrap dbd-fog-in">'
        f'<div class="hub-hero-copy">'
        f'<p class="hub-eyebrow"><span class="pill">PATCH {escape(data["patch"])}</span><span>UNOFFICIAL FAN GUIDE · UPDATED 23 DEC 2026</span></p>'
        f'<h1>Dead by Daylight Guide &amp; Wiki</h1>'
        f'<p class="hub-status"><span>PC · PS5 · Xbox · Switch</span><span>$19.99 Base ($7.99 Winter Sale)</span><span>{n_surv} Survivors · {n_kill} Killers · {n_perks} Perks</span></p>'
        f'<p class="hub-lead">Asymmetric Patch {escape(data["patch"])} Survivor unlock priorities, meta perk loadouts, Killer rankings after the Dec 17 Live Balance Update, and {n_active_codes} active Store codes.</p>'
        f'<div class="hub-cta-row">'
        f'<a class="btn-primary" href="{BASE}best-survivors/">Best Survivors</a>'
        f'<a class="btn-secondary" href="{BASE}codes/">Codes ({n_active_codes})</a>'
        f'</div></div>'
        f'<div class="hub-hero-media">'
        f'<div class="dbd-trial-bar"><span>THE ENTITY // 4V1 TRIAL DECK</span><span>{total_bp:,} BP LIVE</span></div>'
        f'<img src="/assets/dead-by-daylight/promo/hero-dbd-800.webp" srcset="/assets/dead-by-daylight/promo/hero-dbd-800.webp 800w, /assets/dead-by-daylight/promo/hero-dbd-1280.webp 1280w" sizes="(max-width:900px) 100vw, 440px" width="{hero_w}" height="{hero_h}" loading="eager" alt="Dwight Fairfield pulling the lit red Exit Gate switch in Dead by Daylight">'
        f'</div></div></section>'
        f'<div class="dbd-split-wrap"><div class="wrap">'
        f'<section class="dbd-asymmetric-deck dbd-cards" data-hub-entries aria-label="Choose Survivor or Killer guides">'
        f'<div class="dbd-side-panel is-survivor">'
        f'<div class="dbd-side-head"><span class="dbd-role-tag">4 SURVIVORS · BLOODWEB</span><h2>Survivor Guides ({n_surv})</h2></div>'
        f'<div class="dbd-mini-roster">{surv_avatars}</div>'
        f'<div class="dbd-role-links">{surv_links_html}</div>'
        f'</div>'
        f'<div class="dbd-side-panel is-killer">'
        f'<div class="dbd-side-head"><span class="dbd-role-tag">1 KILLER · TRIALS &amp; CODES</span><h2>Killer Tier List &amp; Store ({n_kill})</h2></div>'
        f'<div class="dbd-mini-roster">{kill_avatars}</div>'
        f'<div class="dbd-role-links">{kill_links_html}</div>'
        f'</div>'
        f'</section></div></div>'
        f'<div class="wrap">'
        f'<section id="meta-snapshot" class="section-block">'
        f'<h2>Live Meta Snapshot (Patch {escape(data["patch"])})</h2>'
        f'<nav class="quick-jump" aria-label="Quick section jump">'
        f'<a href="#meta-snapshot">Meta Snapshot</a>'
        f'<a href="#latest-updates">Patch Updates</a>'
        f'<a href="#guide-directory">All Guides</a>'
        f'<a href="#game-overview">Game Overview</a>'
        f'<a href="#faq">FAQ</a>'
        f'<a href="{BASE}survivor-perks/?tier=S#perks-table">S-Tier Perks</a>'
        f'</nav>'
        f'<div class="preview-grid">'
        f'<div class="preview-panel"><h3>Top S-Tier Survivors</h3><ul class="preview-list">{surv_preview_li}</ul>'
        f'<a class="preview-more" href="{BASE}best-survivors/?tier=S#roster-table">Filter all {len([s for s in data["survivors"] if s["tier"] == "S"])} S-Tier Survivors →</a></div>'
        f'<div class="preview-panel"><h3>Top S-Tier Killers</h3><ul class="preview-list">{kill_preview_li}</ul>'
        f'<a class="preview-more" href="{BASE}killer-tier-list/?tier=S#killers-table">Filter all {len([k for k in data["killers"] if k["tier"] == "S"])} S-Tier Killers →</a></div>'
        f'<div class="preview-panel"><h3>Active Bloodpoint &amp; Charm Codes</h3><ul class="preview-list">{codes_preview_li}</ul>'
        f'<a class="preview-more" href="{BASE}codes/">View all {n_active_codes} active codes ({total_bp:,} BP) →</a></div>'
        f'</div></section>'
        f'<section id="latest-updates" class="section-block">'
        f'<h2>Latest Patches &amp; Live Balance Changes</h2>'
        f'<ul class="update-list">{updates_html}</ul>'
        f'</section>'
        f'<section id="guide-directory" class="section-block">'
        f'<h2>Dead by Daylight Guide Directory</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3><a href="{BASE}best-survivors/">Best Survivors Tier List</a></h3><p>All {n_surv} Survivors ranked by Prestige teachable value, including Chapter 10.3.0 newcomer Sienna Shaw, with free-to-unlock filters.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}survivor-builds/">Best Survivor Builds</a></h3><p>{n_builds} ready-to-copy 4-perk loadouts covering Solo Queue, zero-DLC beginners, Gen Rush, Chase Looping, Anti-Tunnel, and Sienna Shaw.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}killer-tier-list/">Killer Tier List</a></h3><p>All {n_kill} Killers ranked with exact movement speeds, Terror Radius values, difficulty tiers, and December 10/17 Live Balance adjustments.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}survivor-perks/">Survivor Perks Database</a></h3><p>Complete searchable database of all {n_perks} active Survivor perks with icons, unlock sources, role tags, and Patch 10.3.x mechanics.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}codes/">Dead by Daylight Codes</a></h3><p>Community-reported active Bloodpoint, charm, and permanent Pride codes with one-click copy, store redemption steps, and an expired code archive.</p></div>'
        f'</div></section>'
        f'<section id="game-overview" class="section-block prose-box">'
        f'<h2>About Dead by Daylight</h2>'
        f'<p>Developed and published by Behaviour Interactive Inc., Dead by Daylight is a 4v1 asymmetrical survival horror game where four Survivors repair five generators to power Exit Gates while evading one Killer across procedurally tiled realms. Official patch notes and store listings are maintained on {ext("https://deadbydaylight.com/", "deadbydaylight.com")} and {ext("https://store.steampowered.com/app/381210/Dead_by_Daylight/", "Steam")}.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'</div></main>'
    )
    title = "Dead by Daylight Guide & Wiki: Tier Lists, Builds & Codes"
    desc = f"Dead by Daylight Patch {data['patch']} hub: all {n_surv} Survivors ranked, {n_builds} Survivor builds, {n_kill} Killers tier list, {n_perks} Survivor perks, and {n_active_codes} active codes."
    return shell(BASE, title, desc, main_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", fmt="hub", home=True), [q for q, _ in faqs]


def build_best_survivors(data):
    survs = data["survivors"]
    n_surv = len(survs)
    tier_grid = render_tier_grid(survs, "row-", {"S": 7, "A": 10, "B": 8})

    rows_html = []
    for s in survs:
        perks_chips = "".join(f'<span class="tag-chip">{escape(p)}</span>' for p in s["perks"])
        u_slug = unlock_slug(s["unlock"])
        rows_html.append(
            f'<tr id="row-{escape(s["slug"])}" data-item="1" data-rank="{s["rank"]}" data-order="{s["id"]}" '
            f'data-name="{escape(s["name"], quote=True)}" data-tier="{escape(s["tier"])}" data-unlock="{u_slug}">'
            f'<td><span class="tier-pill pill-{s["tier"].lower()}">{escape(s["tier"])}</span> #{s["rank"]}</td>'
            f'<td><div class="entity-cell">{icon_img(s["icon"], 34, "row-icon")}<div><strong>{escape(s["name"])}</strong><small>{escape(s["chapter"])}</small></div></div></td>'
            f'<td>{escape(unlock_short(s["unlock"]))}</td>'
            f'<td><div class="perk-list-inline">{perks_chips}</div></td>'
            f'<td>{escape(s["note"])}</td></tr>'
        )
    rows_html.append('<tr class="empty-row" hidden><td colspan="5">No Survivors match your current filter. Click Reset to view all entries.</td></tr>')

    faqs = [
        (
            "Do different Survivors have different speed or hitboxes in Dead by Daylight?",
            f"No. All {n_surv} Survivors have identical base movement speed (4.0 m/s running), vault speed, repair speed, and hitboxes. Rankings reflect which characters unlock the strongest Teachable Perks via Prestige 1, with minor stealth differences in injured breathing volume and model size."
        ),
        (
            "Which free Base Game Survivors should new players Prestige first?",
            "Prestige Meg Thomas first for Sprint Burst and Adrenaline, followed by Bill Overbeck for Unbreakable and Borrowed Time, Dwight Fairfield for Bond and Prove Thyself, and David King for Dead Hard. All four require zero DLC purchases."
        ),
        (
            "Is Sienna Shaw worth unlocking in Patch 10.3.2b?",
            "Yes if you enjoy aggressive pallet chases. Sienna Shaw (Chapter 10.3.0 Terrifier) sits in A-tier thanks to Valkyrie's Rage extending pallet stun duration by 75% and Best Gift Ever granting passive item-drop effects, though Meg, Kate, and Zarina remain higher priorities for new accounts."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Best Survivors in Dead by Daylight: All {n_surv} Ranked</h1>'
        f'<p class="meta-line"><span class="badge">Patch {escape(data["patch"])}</span><span>Community-Reported Rankings · Ranked for Teachable Perk Value &amp; Unlock Priority</span><span>Megabonk.org · Updated 21 Dec 2026</span></p>'
        f'<p class="lead">Because every Survivor shares identical base stats, the best Survivors to level first are the ones whose Prestige 1 Teachable Perks immediately strengthen your whole roster. Start with Meg Thomas, Kate Denson, Zarina Kassir, Feng Min, and Bill Overbeck.</p>'
        f'</div>'
        f'{tier_grid}'
        f'<nav class="toc-strip" aria-label="On this page">'
        f'<a href="#goals">Best Picks by Goal</a>'
        f'<a href="#roster-table">All {n_surv} Survivors Table</a>'
        f'<a href="#prestige-order">Prestige Unlock Order</a>'
        f'<a href="#patch-notes">Patch 10.3.x Shifts</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="goals" class="section-block">'
        f'<h2>Best Survivors by Goal</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead><tbody>'
        f'<tr><td><strong>Absolute First Prestige (Free)</strong></td><td><a href="#row-meg-thomas">Meg Thomas</a>, <a href="#row-bill-overbeck">Bill Overbeck</a></td><td>Sprint Burst, Adrenaline, Unbreakable, and Borrowed Time cover chase, slugging, and endgame without spending currency.</td><td>Sprint Burst requires walking discipline to avoid wasting exhaustion early.</td></tr>'
        f'<tr><td><strong>Best Solo Queue Info &amp; Looping</strong></td><td><a href="#row-kate-denson">Kate Denson</a>, <a href="#row-feng-min">Feng Min</a>, <a href="#row-dwight-fairfield">Dwight Fairfield</a></td><td>Windows of Opportunity eliminates blind dead zones, Lithe gives on-demand vault escapes, and Bond tracks teammates.</td><td>Windows of Opportunity takes one perk slot you may drop once maps are memorized.</td></tr>'
        f'<tr><td><strong>Anti-Tunneling (High MMR)</strong></td><td><a href="#row-zarina-kassir">Zarina Kassir</a>, <a href="#row-laurie-strode">Laurie Strode</a></td><td>Off the Record (30/35/40s) and Decisive Strike / Will to Live punish killers who return immediately to unhooked targets.</td><td>Off the Record ends if you touch a generator; after the Jan 2026 Halloween removal, new accounts unlock Will to Live in the General Pool.</td></tr>'
        f'<tr><td><strong>Fastest Generator Objective</strong></td><td><a href="#row-rebecca-chambers">Rebecca Chambers</a>, <a href="#row-detective-david-tapp">Detective Tapp</a>, <a href="#row-felix-richter">Felix Richter</a></td><td>Hyperfocus + Stake Out + Built to Last melt generators with Great Skill Checks and recharged toolboxes.</td><td>Leaves fewer chase safety perks if the killer finds you first.</td></tr>'
        f'<tr><td><strong>Quietest Main Skin (Post-Unlock)</strong></td><td><a href="#row-ace-visconti">Ace Visconti</a>, <a href="#row-ada-wong">Ada Wong</a></td><td>Noticeably quieter injured breathing audio compared to louder characters like Bill or Jeff.</td><td>Their own teachables are secondary; unlock Meg and Kate first before maining them.</td></tr>'
        f'</tbody></table></div></section>'
        f'<section id="roster-table" class="section-block">'
        f'<h2>Complete {n_surv}-Survivor Tier List &amp; Unlock Table</h2>'
        f'<div class="dbd-filter-bar" data-table="survivors-full-table">'
        f'<div class="field"><label for="surv-q">Search Survivor or Perk</label><input id="surv-q" type="search" data-filter="search" placeholder="e.g. Meg, Lithe, Sienna..."></div>'
        f'<div class="field"><label for="surv-tier">Tier</label><select id="surv-tier" data-filter="tier"><option value="">All Tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option></select></div>'
        f'<div class="field"><label for="surv-unlock">Unlock Type</label><select id="surv-unlock" data-filter="unlock"><option value="">All Sources</option><option value="free">Base Game &amp; Free Chapters</option><option value="shards">Iridescent Shards / Original</option><option value="licensed">Licensed DLC</option></select></div>'
        f'<div class="field"><label for="surv-sort">Sort By</label><select id="surv-sort" data-sort="1" data-default="rank"><option value="rank">Tier Rank (#1–#{n_surv})</option><option value="name">Name (A–Z)</option><option value="release">Newest Chapters First</option></select></div>'
        f'<button type="button" class="btn-reset" data-reset="1">Reset</button>'
        f'<p class="filter-status" data-count="1" data-noun="Survivors" aria-live="polite">Showing {n_surv} of {n_surv} Survivors</p>'
        f'</div>'
        f'<div class="table-wrap"><table id="survivors-full-table" class="data-table"><thead><tr><th>Tier</th><th>Survivor &amp; Chapter</th><th>Unlock</th><th>Unique Perks</th><th>Why Rank Here</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div></section>'
        f'<section id="prestige-order" class="section-block prose-box">'
        f'<h2>Recommended Prestige 1 Order for New Accounts</h2>'
        f'<p>Spend Bloodpoints to hit Prestige 1 (Level 50) on each Survivor below in order so their three Teachable Perks immediately unlock across your entire roster. Pair these with our <a href="{BASE}survivor-builds/">Patch {escape(data["patch"])} Survivor Builds</a> and browse every perk stat in the <a href="{BASE}survivor-perks/">Survivor Perks Database</a>.</p>'
        f'<ol class="step-list">'
        f'<li><strong>Meg Thomas (Base Game):</strong> Unlocks Sprint Burst and Adrenaline immediately.</li>'
        f'<li><strong>Bill Overbeck (Base Game):</strong> Adds Unbreakable and Borrowed Time at zero cost.</li>'
        f'<li><strong>Kate Denson (Iridescent Shards):</strong> Unlocks Windows of Opportunity, the single highest value perk for solo queue looping.</li>'
        f'<li><strong>Zarina Kassir (Iridescent Shards):</strong> Adds Off the Record to neutralize tunneling killers.</li>'
        f'<li><strong>Feng Min (Iridescent Shards / Free on Console):</strong> Unlocks Lithe and Alert for flexible chase control.</li>'
        f'</ol></section>'
        f'<section id="patch-notes" class="section-block prose-box">'
        f'<h2>Patch 10.3.x Survivor Roster Changes</h2>'
        f'<ul class="bullet-list">'
        f'<li><strong>Sienna Shaw (New in Patch 10.3.0):</strong> Added on November 24, 2026 in the Terrifier Chapter. Enters A-Tier (#23) with Valkyrie\'s Rage and Best Gift Ever (adjusted in Patch 10.3.1 so Flashlight blinds trigger specifically on pallet stuns).</li>'
        f'<li><strong>Kwon Tae-young (Rising in Patch 10.3.x):</strong> Five Moves Ahead climbed into steady A-Tier consideration alongside Windows of Opportunity for chase-oriented players.</li>'
        f'<li><strong>Base Roster Value Boost:</strong> The general-pool rework to Dark Sense (now banking up to 5 tokens) makes zero-DLC starter setups stronger while you grind Iridescent Shards for Kate and Zarina.</li>'
        f'</ul></section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = f"Best Survivors in Dead by Daylight: All {n_surv} Ranked (10.3.2b)"
    desc = f"All {n_surv} Dead by Daylight Survivors ranked for Patch {data['patch']} by Teachable Perk value, including Sienna Shaw, free-to-unlock filters, and Prestige order."
    return shell(f"{BASE}best-survivors/", title, desc, main_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def render_build_card(b, hero=False):
    slots = "".join(
        f'<div class="perk-slot">'
        f'<div class="perk-slot-top"><img src="{escape(p["icon"], quote=True)}" width="42" height="42" alt="" loading="lazy">'
        f'<div><strong><a href="{BASE}survivor-perks/#perk-{escape(p["slug"])}">{escape(p["name"])}</a></strong>'
        f'<small>{escape(p["owner"])}</small></div></div>'
        f'<p>{escape(p["note"])}</p></div>'
        for p in b["perks"]
    )
    cls = "loadout loadout-hero" if hero else "loadout"
    return (
        f'<article id="{escape(b["id"])}" class="{cls}">'
        f'<div class="loadout-head"><h3>{escape(b["name"])}</h3><span class="loadout-role">{escape(b["role"])}</span></div>'
        f'<p class="loadout-why">{escape(b["why"])}</p>'
        f'<div class="perk-slots">{slots}</div>'
        f'<div class="loadout-meta"><span><strong>Recommended Item:</strong> {escape(b["item"])}</span>'
        f'<span><strong>Flex Swap:</strong> {escape(b["swap"])}</span></div>'
        f'</article>'
    )


def build_survivor_builds(data):
    builds = data["builds"]
    first_card = render_build_card(builds[0], hero=True)
    rest_cards = "".join(render_build_card(b) for b in builds[1:])

    faqs = [
        (
            "What is the best overall Survivor build in Dead by Daylight right now?",
            "For solo queue in Patch 10.3.2b, run Sprint Burst, Windows of Opportunity, Déjà Vu, and Kindred. It pairs safe chase openers and pallet vision with 3-gen prevention and team hook awareness."
        ),
        (
            "What is the best free Survivor build without buying DLC?",
            "Run Sprint Burst (Meg Thomas), Dark Sense (General), Déjà Vu (General), and Kindred (General). Every perk is available in the base game, and you can swap Dark Sense for Resilience or Unbreakable once unlocked."
        ),
        (
            "Should I run Sprint Burst or Lithe in Patch 10.3.2b?",
            "Choose Sprint Burst if you want instant safety when working risky center generators against high-mobility killers like The Blight or The Hillbilly. Choose Lithe if you dislike walking between tiles and prefer triggering speed cleanly over a window during chases."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Best Survivor Builds in Dead by Daylight (Patch {escape(data["patch"])})</h1>'
        f'<p class="meta-line"><span class="badge">Patch {escape(data["patch"])}</span><span>{len(builds)} Complete 4-Perk Loadouts · Solo Queue, Beginner &amp; Meta</span><span>Megabonk.org · Updated 21 Dec 2026</span></p>'
        f'<p class="lead">Copy the top-performing Solo Queue setup below right away, or jump to zero-DLC beginner, anti-tunnel, gen-rush, chase-looping, medic, and Patch 10.3 Sienna Shaw loadouts.</p>'
        f'</div>'
        f'{first_card}'
        f'<section id="all-loadouts" class="section-block">'
        f'<h2>Specialized Survivor Loadouts (Patch {escape(data["patch"])})</h2>'
        f'<nav class="toc-strip" aria-label="On this page">'
        f'<a href="#all-loadouts">All {len(builds)} Builds</a>'
        f'<a href="#match-plan">Early, Mid &amp; Endgame Plan</a>'
        f'<a href="#alternatives">Missing Perk Swaps</a>'
        f'<a href="#common-mistakes">Common Mistakes</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'{rest_cards}'
        f'</section>'
        f'<section id="match-plan" class="section-block prose-box">'
        f'<h2>How to Play Meta Builds Across Match Phases</h2>'
        f'<h3>Early Game (5–4 Generators Remaining)</h3>'
        f'<ul class="bullet-list">'
        f'<li>Prioritize one of the three highlighted Déjà Vu generators in the center of the map so you deny the killer a tight late-game 3-gen.</li>'
        f'<li>Scan two nearby loops with Windows of Opportunity before committing to a repair spot so you know your exact Sprint Burst or Lithe exit path.</li>'
        f'</ul>'
        f'<h3>Mid Game (3–2 Generators Remaining)</h3>'
        f'<ul class="bullet-list">'
        f'<li>Watch the Survivor HUD icons: if a teammate is already in chase, stay glued to your generator instead of hovering near the loop.</li>'
        f'<li>When unhooked with Off the Record active, relocate to a safe loop before touching a generator or healing, since conspicuous actions cancel Endurance immediately.</li>'
        f'</ul>'
        f'<h3>Endgame (1 Generator &amp; Exit Gates)</h3>'
        f'<ul class="bullet-list">'
        f'<li>With Adrenaline equipped, finish the final generator while injured instead of spending 16 seconds healing first—the instant health state saves a full chase cycle.</li>'
        f'<li>99% the Exit Gate only when a teammate is actively being chased nearby; against high-mobility killers like The Nurse or The Blight, open the gate early so rescued allies can sprint straight out.</li>'
        f'</ul></section>'
        f'<section id="alternatives" class="section-block">'
        f'<h2>Missing Perk Alternatives</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>If You Lack</th><th>Use Instead</th><th>Unlock Source</th><th>Trade-Off</th></tr></thead><tbody>'
        f'<tr><td><strong>Windows of Opportunity</strong></td><td><a href="{BASE}survivor-perks/#perk-dark-sense">Dark Sense</a> or <a href="{BASE}survivor-perks/#perk-five-moves-ahead">Five Moves Ahead</a></td><td>General / Kwon Tae-young</td><td>Token-based or cooldown vision instead of constant passive pallet auras.</td></tr>'
        f'<tr><td><strong>Off the Record</strong></td><td><a href="{BASE}survivor-perks/#perk-decisive-strike">Decisive Strike</a> / <a href="{BASE}survivor-perks/#perk-will-to-live">Will to Live</a> or <a href="{BASE}survivor-perks/#perk-unbreakable">Unbreakable</a></td><td>General Pool / Bill Overbeck</td><td>Single-use burst stun or slug recovery rather than up to 40 seconds of silent Endurance.</td></tr>'
        f'<tr><td><strong>Lithe</strong></td><td><a href="{BASE}survivor-perks/#perk-sprint-burst">Sprint Burst</a> or <a href="{BASE}survivor-perks/#perk-balanced-landing">Balanced Landing</a></td><td>Meg Thomas / Nea Karlsson</td><td>Sprint Burst activates on run start; Balanced Landing needs drop height.</td></tr>'
        f'<tr><td><strong>Hyperfocus + Stake Out</strong></td><td><a href="{BASE}survivor-perks/#perk-deja-vu">Déjà Vu</a> + <a href="{BASE}survivor-perks/#perk-resilience">Resilience</a></td><td>General Pool (Free)</td><td>Slightly slower peak gen speed, but works every match with zero skill-check RNG.</td></tr>'
        f'<tr><td><strong>Finesse</strong></td><td><a href="{BASE}survivor-perks/#perk-resilience">Resilience</a></td><td>General Pool (Free)</td><td>Requires staying injured for the 9% vault speed bonus instead of healthy vaults.</td></tr>'
        f'</tbody></table></div></section>'
        f'<section id="common-mistakes" class="section-block prose-box">'
        f'<h2>Common Survivor Build Mistakes</h2>'
        f'<ul class="bullet-list">'
        f'<li><strong>Stacking two Exhaustion perks:</strong> Running Sprint Burst alongside Lithe or Dead Hard leaves one perk dead every chase because Exhaustion locks both.</li>'
        f'<li><strong>Wasting Self-Care against slowdown killers:</strong> Self-healing without Botany Knowledge burns over 45 seconds off generators; bring a Med-Kit or We\'ll Make It instead.</li>'
        f'<li><strong>Canceling Off the Record early:</strong> Tapping a generator for half a second immediately strips your 30/35/40-second Endurance shield.</li>'
        f'<li><strong>Ignoring unlock order:</strong> Check our <a href="{BASE}best-survivors/">Best Survivors Tier List</a> before spending Iridescent Shards so every Prestige unlocks at least one staple perk.</li>'
        f'</ul></section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = f"Best Survivor Builds in Dead by Daylight (Patch {data['patch']})"
    desc = f"{len(builds)} best Dead by Daylight Survivor builds for Patch {data['patch']}: Solo Queue meta, zero-DLC beginner, anti-tunnel, gen rush, chase looper, and Sienna Shaw."
    return shell(f"{BASE}survivor-builds/", title, desc, main_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", fmt="build"), [q for q, _ in faqs]


def build_killer_tier_list(data):
    kills = data["killers"]
    n_kill = len(kills)
    tier_grid = render_tier_grid(kills, "row-", {"S": 5, "A": 10, "B": 8})

    rows_html = []
    for k in kills:
        u_slug = unlock_slug(k["unlock"])
        rad_str = k.get("radiusLabel") or (f'{k["radius"]} m' if k["radius"] is not None else "32 m")
        rad_num = str(k["radius"]) if k["radius"] is not None else "32"
        badge_html = f'<span class="tag-chip">{escape(k["patchTag"])}</span>' if k.get("patchTag") else ""
        rows_html.append(
            f'<tr id="row-{escape(k["slug"])}" data-item="1" data-rank="{k["rank"]}" data-order="{k["id"]}" '
            f'data-name="{escape(k["name"], quote=True)}" data-tier="{escape(k["tier"])}" data-unlock="{u_slug}" '
            f'data-difficulty="{escape(k["difficulty"].lower())}" data-speed="{k["speed"]}" data-radius="{rad_num}">'
            f'<td><span class="tier-pill pill-{k["tier"].lower()}">{escape(k["tier"])}</span> #{k["rank"]}</td>'
            f'<td><div class="entity-cell">{icon_img(k["icon"], 34, "row-icon")}<div><strong>{escape(k["name"])}</strong><small>{escape(k["power"])}</small></div></div></td>'
            f'<td>{k["speed"]} m/s</td>'
            f'<td>{rad_str}</td>'
            f'<td>{escape(k["difficulty"])}</td>'
            f'<td>{escape(unlock_short(k["unlock"]))}</td>'
            f'<td>{badge_html} {escape(k["note"])}</td></tr>'
        )
    rows_html.append('<tr class="empty-row" hidden><td colspan="7">No Killers match your current filter. Click Reset to view all 45 Killers.</td></tr>')

    faqs = [
        (
            "Who are the best Killers in Dead by Daylight Patch 10.3.2b?",
            "The Nurse, The Blight, The Hillbilly, The Spirit, and The Ghoul hold S-Tier in Patch 10.3.2b because their mobility or loop-ignoring powers consistently outpace fast generator progress."
        ),
        (
            "How did the December 17 Live Balance Update change Killers?",
            "On December 17, 2026, Behaviour adjusted The Legion's Feral Frenzy to 5.4 m/s with a 14s recharge (down from the Dec 10 buff), buffed The Judgment by dropping Divine Light cooldown to 7s and raising Zealous duration to 45s, and fine-tuned The Mastermind's infection cooldown."
        ),
        (
            "Where does The Terrifier (Art the Clown) rank after Patch 10.3.2?",
            "The Terrifier sits in upper B-Tier (#20). Patch 10.3.2 cut Bag of Toys cooldown from 10s to 8s, capped Deadliness at 5 points, allowed Flail swings to hit multiple Survivors through obstacles, and ensured Endurance no longer blocks Torture."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Dead by Daylight Killer Tier List: All {n_kill} Ranked</h1>'
        f'<p class="meta-line"><span class="badge">Patch {escape(data["patch"])}</span><span>Community-Reported Rankings · Ranked for 4K Consistency in Public &amp; High-MMR Lobbies</span><span>Megabonk.org · Updated 21 Dec 2026</span></p>'
        f'<p class="lead">Every Killer ranked through the December 17, 2026 Live Balance Update and Patch 10.3.2 Terrifier buffs, complete with verified base movement speeds, Terror Radius values, difficulty ratings, and unlock sources.</p>'
        f'</div>'
        f'{tier_grid}'
        f'<nav class="toc-strip" aria-label="On this page">'
        f'<a href="#killer-goals">Best Killers by Goal</a>'
        f'<a href="#patch-changes">Dec 2026 Patch Shifts</a>'
        f'<a href="#killers-table">All {n_kill} Killers Table</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="killer-goals" class="section-block">'
        f'<h2>Best Killers by Playstyle &amp; Goal</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Excel</th><th>Trade-Off</th></tr></thead><tbody>'
        f'<tr><td><strong>Highest 4K Ceiling</strong></td><td><a href="#row-the-nurse">The Nurse</a>, <a href="#row-the-blight">The Blight</a></td><td>Bypass or outrun standard tiles so strong Survivor loops cannot stall the match.</td><td>Steep mechanical learning curve on blink distance and rush collision.</td></tr>'
        f'<tr><td><strong>Best Free Base Killer</strong></td><td><a href="#row-the-hillbilly">The Hillbilly</a>, <a href="#row-the-huntress">The Huntress</a></td><td>Included in the base game with top-tier lethality and instant-down or ranged snowballing.</td><td>Hillbilly requires chainsaw curving practice; Huntress moves at 4.4 m/s.</td></tr>'
        f'<tr><td><strong>Best Beginner Killer</strong></td><td><a href="#row-the-wraith">The Wraith</a></td><td>Free, fast cloaked traversal lets new players learn macro generator pressure without complex aiming.</td><td>Needs slowdown perks and smart body-blocking against experienced loopers.</td></tr>'
        f'<tr><td><strong>Biggest Dec 2026 Winners</strong></td><td><a href="#row-the-judgment">The Judgment</a>, <a href="#row-the-terrifier">The Terrifier</a></td><td>Both received direct cooldown and usability buffs across Patch 10.3.2 and Dec 17 Live Balance.</td><td>Still require tighter setup than S-Tier mobility staples.</td></tr>'
        f'</tbody></table></div></section>'
        f'<section id="patch-changes" class="section-block">'
        f'<h2>December 2026 Balance Changes (10.3.2, Dec 10 &amp; Dec 17)</h2>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3>The Judgment (Buffed Dec 17)</h3><p>Divine Light cooldown decreased from 8s to 7s and Zealous duration extended from 30s to 45s after the Dec 10 nerf dropped kill rates too far. Firmly A-Tier (#8).</p></div>'
        f'<div class="info-card"><h3>The Legion (Tuned Dec 10 &amp; Dec 17)</h3><p>Feral Frenzy base speed moved from 5.2 → 5.6 → 5.4 m/s and recharge settled at 14s to rein in Never-Sleep Pills synergy. Remains C-Tier (#36).</p></div>'
        f'<div class="info-card"><h3>The Terrifier (Buffed Patch 10.3.2)</h3><p>Bag of Toys cooldown cut to 8s, max Deadliness cap lowered to 5 points, Flail hits multiple Survivors without obstacle interruption, and Endurance no longer blocks Torture. Climbs to B-Tier (#20).</p></div>'
        f'<div class="info-card"><h3>The Skull Merchant &amp; The Mastermind</h3><p>The Skull Merchant received Dec 10 tuning adjustments while staying D-Tier (#45); The Mastermind received infection cooldown tuning on Dec 17 and holds A-Tier (#7).</p></div>'
        f'</div></section>'
        f'<section id="killers-table" class="section-block">'
        f'<h2>Complete {n_kill}-Killer Tier List &amp; Base Stats</h2>'
        f'<div class="dbd-filter-bar" data-table="killers-full-table">'
        f'<div class="field"><label for="kill-q">Search Killer or Power</label><input id="kill-q" type="search" data-filter="search" placeholder="e.g. Nurse, Terrifier, Chainsaw..."></div>'
        f'<div class="field"><label for="kill-tier">Tier</label><select id="kill-tier" data-filter="tier"><option value="">All Tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option><option value="D">D-Tier</option></select></div>'
        f'<div class="field"><label for="kill-unlock">Unlock Type</label><select id="kill-unlock" data-filter="unlock"><option value="">All Sources</option><option value="free">Base Game &amp; Free Chapters</option><option value="shards">Iridescent Shards / Original</option><option value="licensed">Licensed DLC</option></select></div>'
        f'<div class="field"><label for="kill-sort">Sort By</label><select id="kill-sort" data-sort="1" data-default="rank"><option value="rank">Tier Rank (#1–#{n_kill})</option><option value="name">Name (A–Z)</option><option value="speed">Move Speed (Fastest)</option><option value="radius">Terror Radius (Smallest)</option><option value="release">Newest Chapters First</option></select></div>'
        f'<button type="button" class="btn-reset" data-reset="1">Reset</button>'
        f'<p class="filter-status" data-count="1" data-noun="Killers" aria-live="polite">Showing {n_kill} of {n_kill} Killers</p>'
        f'</div>'
        f'<div class="table-wrap"><table id="killers-full-table" class="data-table"><thead><tr><th>Tier</th><th>Killer &amp; Power</th><th>Speed</th><th>Radius</th><th>Difficulty</th><th>Unlock</th><th>Patch 10.3.2b Notes</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div></section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = f"Dead by Daylight Killer Tier List: All {n_kill} Ranked (10.3.2b)"
    desc = f"All {n_kill} Dead by Daylight Killers ranked for Patch {data['patch']} (Dec 17 Live Balance) with speeds, Terror Radius, difficulty filters, and Terrifier updates."
    return shell(f"{BASE}killer-tier-list/", title, desc, main_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def build_survivor_perks(data):
    perks = data["survivor_perks"]
    n_perks = len(perks)
    categories = sorted({p["category"] for p in perks})
    cat_opts = '<option value="">All Roles</option>' + "".join(
        f'<option value="{escape(c.lower(), quote=True)}">{escape(c)}</option>' for c in categories
    )

    rows_html = []
    for p in perks:
        u_slug = unlock_slug(p["unlock"])
        if p["ownerSlug"] != "general":
            owner_html = f'<a href="{BASE}best-survivors/#row-{escape(p["ownerSlug"])}">{escape(p["owner"])}</a>'
        else:
            owner_html = '<span>General Pool (Free)</span>'
        rows_html.append(
            f'<tr id="perk-{escape(p["slug"])}" data-item="1" data-rank="{p["rank"]}" '
            f'data-name="{escape(p["name"], quote=True)}" data-tier="{escape(p["tier"])}" '
            f'data-category="{escape(p["category"].lower(), quote=True)}" data-unlock="{u_slug}">'
            f'<td><div class="entity-cell"><img class="perk-icon" src="{escape(p["icon"], quote=True)}" width="34" height="34" alt="" loading="lazy">'
            f'<div><strong>{escape(p["name"])}</strong><small>Patch {escape(p["patch"])}</small></div></div></td>'
            f'<td><span class="tier-pill pill-{p["tier"].lower()}">{escape(p["tier"])}</span></td>'
            f'<td>{owner_html}</td>'
            f'<td><span class="tag-chip">{escape(p["category"])}</span></td>'
            f'<td>{escape(p["desc"])}</td></tr>'
        )
    rows_html.append('<tr class="empty-row" hidden><td colspan="5">No Survivor perks match your filter. Click Reset to view all 182 perks.</td></tr>')

    n_general = sum(1 for p in perks if p["ownerSlug"] == "general")
    n_unique = n_perks - n_general
    faqs = [
        (
            "How many Survivor perks are in Dead by Daylight Patch 10.3.2b?",
            f"The Patch {data['patch']} database tracks {n_perks} active Survivor perk entries: {n_unique} unique Teachable perks across all {len(data['survivors'])} Survivors plus {n_general} General Pool entries (14 classic General perks and 3 general-pool equivalents—Will to Live, Bound by Obsession, and Down to the Last—introduced after the January 2026 Halloween chapter removal)."
        ),
        (
            "How do you unlock a Survivor's perks for every character?",
            "Level the owning Survivor to Level 50 and purchase Prestige 1 in their Bloodweb. Prestige 1 immediately unlocks Tier 1 of all three unique perks for every other Survivor, while Prestige 2 and 3 unlock Tier 2 and Tier 3 automatically."
        ),
        (
            "What are the best General Survivor perks for beginners?",
            "Kindred, Déjà Vu, Resilience, Dark Sense, We'll Make It, and Hope are the strongest General perks because they require zero Prestige investment and slot directly into high-MMR builds."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Dead by Daylight Survivor Perks Database: All {n_perks} Perks</h1>'
        f'<p class="meta-line"><span class="badge">Patch {escape(data["patch"])}</span><span>Data: Official Dead by Daylight Wiki Datatable (17 Dec 2026) · Community-Reported Meta Tiers · {n_perks} Active Entries</span><span>Megabonk.org · Updated 21 Dec 2026</span></p>'
        f'<p class="lead">Search all {n_perks} active Survivor perk entries by name, owning Survivor, role category, or community-reported meta tier. Every character-specific perk links directly to its owning Survivor in our <a href="{BASE}best-survivors/">Best Survivors Tier List</a>.</p>'
        f'</div>'
        f'<section id="perks-table" class="section-block">'
        f'<h2>Search All {n_perks} Survivor Perks</h2>'
        f'<div class="dbd-filter-bar" data-table="perks-full-table">'
        f'<div class="field"><label for="perk-q">Search Perk, Survivor or Effect</label><input id="perk-q" type="search" data-filter="search" placeholder="e.g. Sprint Burst, Haste, Aura, Sienna..."></div>'
        f'<div class="field"><label for="perk-cat">Role Category</label><select id="perk-cat" data-filter="category">{cat_opts}</select></div>'
        f'<div class="field"><label for="perk-tier">Meta Tier</label><select id="perk-tier" data-filter="tier"><option value="">All Tiers</option><option value="S">S-Tier Staples</option><option value="A">A-Tier Strong</option><option value="B">B-Tier Situational</option><option value="C">C-Tier Niche</option></select></div>'
        f'<div class="field"><label for="perk-sort">Sort By</label><select id="perk-sort" data-sort="1" data-default="rank"><option value="rank">Meta Priority (S→C)</option><option value="name">Perk Name (A–Z)</option></select></div>'
        f'<button type="button" class="btn-reset" data-reset="1">Reset</button>'
        f'<p class="filter-status" data-count="1" data-noun="Survivor perks" aria-live="polite">Showing {n_perks} of {n_perks} Survivor perks</p>'
        f'</div>'
        f'<div class="table-wrap"><table id="perks-full-table" class="data-table"><thead><tr><th>Perk</th><th>Tier</th><th>Owner</th><th>Role</th><th>Patch {escape(data["patch"])} Effect Summary</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div></section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = f"Dead by Daylight Survivor Perks Database: All {n_perks} Perks"
    desc = f"Searchable database of all {n_perks} Dead by Daylight Survivor perks in Patch {data['patch']} with real icons, unlock owners, meta tiers, and Patch 10.3.2b descriptions."
    return shell(f"{BASE}survivor-perks/", title, desc, main_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_codes(data, codes_payload, codes_state):
    n_active = len(codes_state["active"])
    n_limited = len(codes_state["limited"])
    n_perm = len(codes_state["permanent"])
    total_bp = codes_state["total_bp"]

    def render_code_rows(entries):
        if not entries:
            return '<tr><td colspan="4">No active codes in this group as of the current check date. Check back during the next chapter or holiday stream.</td></tr>'
        out = []
        for c in entries:
            if c.get("expires_at"):
                status = f'Expires {c["expires_at"][:10]}'
            elif c.get("category") == "permanent":
                status = "Permanent"
            else:
                status = f'Review by {c.get("review_by", codes_payload["review_by"])}'
            if c.get("overdue_review"):
                status += " (Pending re-check)"
            out.append(
                f'<tr><td><code class="code-str">{escape(c["code"])}</code></td>'
                f'<td>{escape(c["reward"])}</td>'
                f'<td>{escape(status)}</td>'
                f'<td><button type="button" class="btn-copy" data-copy="{escape(c["code"], quote=True)}">Copy</button></td></tr>'
            )
        return "".join(out)

    limited_rows = render_code_rows(codes_state["limited"])
    perm_rows = render_code_rows(codes_state["permanent"])
    expired_rows = "".join(
        f'<tr><td><code class="code-str">{escape(c["code"])}</code></td><td>{escape(c["reward"])}</td><td>{escape(c.get("note", "Expired"))}</td></tr>'
        for c in codes_state["expired"]
    )

    review_banner = ""
    if codes_state["needs_review"]:
        review_banner = (
            '<div class="review-warn" role="status">'
            'Some limited-time codes below have passed their scheduled manual review date and are awaiting re-verification.'
            '</div>'
        )

    # Use real captured Store Redeem UI frame if available, otherwise real Bloodpoints icon + Store info
    redeem_fig = ""
    redeem_frame = ROOT / "assets/dead-by-daylight/frames/store-redeem-800.webp"
    if redeem_frame.exists():
        redeem_fig = fig(
            "/assets/dead-by-daylight/frames/store-redeem-800.webp",
            "Dead by Daylight in-game Store screen showing the Redeem Code input dialog",
            eager=False,
            caption="Open the in-game Store from the main menu, click Redeem, and enter each code exactly as listed."
        )

    bp_icon_w, bp_icon_h = image_dims("/assets/dead-by-daylight/icons/ui/bloodpoints.webp")

    faqs = [
        (
            "Why does a Dead by Daylight code say invalid or expired?",
            "Codes are case-insensitive in most clients but fail if you include trailing spaces, if you already claimed the reward on your Behaviour Account, or if a limited-time code passed its server shutoff window."
        ),
        (
            "Are Dead by Daylight codes available for Auric Cells or Iridescent Shards?",
            "Official promotional codes rarely grant Auric Cells. Most drops award Bloodpoints (spend them in Bloodwebs to Prestige top Survivors), Profile Badges, Banners, or cosmetic Charms."
        ),
        (
            "Can console players on PlayStation, Xbox, and Switch redeem these codes?",
            "Store code redemption is available through the in-game Store Redeem button on PC, PlayStation, Xbox, and Nintendo Switch. Individual promotional codes listed here are community-reported and may deactivate or vary by rollout without advance notice."
        ),
    ]

    main_html = (
        f'<main id="main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="page-head">'
        f'<h1>Dead by Daylight Codes (December 2026)</h1>'
        f'<p class="meta-line"><span class="badge">{n_active} Community-Reported Active Codes</span><span>{total_bp:,} Total Bloodpoints · Listed as of {escape(codes_state["as_of_date"])}</span><span>Megabonk.org · Patch {escape(data["patch"])}</span></p>'
        f'<p class="lead">Copy the community-reported active Dead by Daylight Bloodpoint, seasonal charm, and permanent Pride codes below (each limited-time entry shows its next scheduled review date). Alongside Store codes, the December 22 holiday Blood Feast runs 3x Bloodpoints through January 5, 2027, and the Advent Calendar grants 500 Iridescent Shards daily (1,000 on Dec 24, 25, and 31) with no code needed. Spend Bloodpoint rewards on <a href="{BASE}best-survivors/">S-Tier Survivor Prestiges</a>.</p>'
        f'</div>'
        f'<div class="codes-summary">'
        f'<div style="display:flex;align-items:center;gap:10px;">'
        f'<img src="/assets/dead-by-daylight/icons/ui/bloodpoints.webp" width="{bp_icon_w}" height="{bp_icon_h}" alt="Dead by Daylight Bloodpoints icon" style="width:36px;height:36px;object-fit:contain;">'
        f'<strong>{n_limited} limited-time + {n_perm} permanent community-reported active codes ({total_bp:,} Bloodpoints)</strong></div>'
        f'<span>Checked {escape(codes_state["as_of_date"])}</span>'
        f'</div>'
        f'{review_banner}'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Code</th><th>Reward</th><th>Window</th><th>Action</th></tr></thead>'
        f'<tbody>{limited_rows}</tbody></table></div>'
        f'<section id="permanent-codes" class="section-block">'
        f'<h2>Permanent Pride &amp; Community Codes ({n_perm})</h2>'
        f'<p>These permanent cosmetic codes have no scheduled expiration date and can be redeemed once per account.</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Code</th><th>Reward</th><th>Status</th><th>Action</th></tr></thead>'
        f'<tbody>{perm_rows}</tbody></table></div></section>'
        f'<section id="how-to-redeem" class="section-block prose-box">'
        f'<h2>How to Redeem Dead by Daylight Codes</h2>'
        f'<ol class="step-list">'
        f'<li>Launch Dead by Daylight and wait for the main lobby menu to finish loading.</li>'
        f'<li>Open the <strong>Store</strong> tab from the main menu.</li>'
        f'<li>Select the <strong>Redeem</strong> button in the Store interface.</li>'
        f'<li>Paste a single code from the table above (with no extra spaces) and confirm to claim your Bloodpoints or cosmetic immediately.</li>'
        f'</ol>'
        f'{redeem_fig}'
        f'</section>'
        f'<section id="expired-codes" class="section-block">'
        f'<h2>Recently Expired Codes</h2>'
        f'<details class="expired-box"><summary>View {len(codes_state["expired"])} expired codes (archive)</summary>'
        f'<div class="table-wrap" style="margin-top:10px;"><table class="data-table"><thead><tr><th>Code</th><th>Former Reward</th><th>Status</th></tr></thead>'
        f'<tbody>{expired_rows}</tbody></table></div></details></section>'
        f'<section id="where-posted" class="section-block prose-box">'
        f'<h2>Where New Codes Are Posted</h2>'
        f'<p>Behaviour Interactive publishes new promotional codes during major chapter launches, seasonal events like {escape(data["event"]["name"])}, and developer livestreams on {ext("https://deadbydaylight.com/news/", "deadbydaylight.com/news")} and official social channels.</p>'
        f'</section>'
        f'{faq_section(faqs)}'
        f'<section class="related" aria-label="Related guides"></section>'
        f'</main>'
    )
    title = f"Dead by Daylight Codes (December 2026): {n_active} Active Codes"
    desc = f"{n_active} community-reported active Dead by Daylight codes worth {total_bp:,} Bloodpoints plus Scooby-Doo, Bone Chill, and permanent Pride charms ({codes_state['as_of_date']})."
    return shell(f"{BASE}codes/", title, desc, main_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", fmt="codes", tools=True), [q for q, _ in faqs]


def build_trust_and_404(data, email):
    n_surv = len(data["survivors"])
    n_kill = len(data["killers"])
    n_perks = len(data["survivor_perks"])

    about_html = (
        f'<main id="main"><div class="page-head"><h1>About This Dead by Daylight Guide</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated 21 Dec 2026 · Patch {escape(data["patch"])}</span></p></div>'
        f'<section class="section-block prose-box">'
        f'<h2>Editorial Scope and Independence</h2>'
        f'<p>The Dead by Daylight section on Megabonk.org is an independent, unofficial fan reference covering Survivor unlock priorities, meta perk loadouts, Killer tier lists, perk lookup tables, and promotional Store codes. This guide is not affiliated with, endorsed by, or sponsored by Behaviour Interactive Inc.</p>'
        f'<h2>Data Sources and Update Standard</h2>'
        f'<p>Character rosters ({n_surv} Survivors and {n_kill} Killers), movement speeds, Terror Radius values, and all {n_perks} active Survivor perk entries are cross-checked against official Steam Community patch notes (through Patch {escape(data["patch"])} on December 17, 2026) and the structured Dead by Daylight Wiki Datatable. Tier placements synthesize competitive community consensus and balance patch changes.</p>'
        f'<h2>Corrections and Updates</h2>'
        f'<p>Dead by Daylight receives frequent Live Balance Updates and bugfix patches. If a perk description, killer stat, or promotional code changes after an update, report it via our <a href="{BASE}contact/">Contact page</a>.</p>'
        f'</section></main>'
    )
    contact_html = (
        f'<main id="main"><div class="page-head"><h1>Contact and Corrections for Dead by Daylight Guides</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated 21 Dec 2026</span></p></div>'
        f'<section class="section-block prose-box">'
        f'<h2>Reporting Outdated Codes, Perks, or Balance Values</h2>'
        f'<p>Send expired code notices, patch balance corrections, or broken links for the Dead by Daylight section to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>'
        f'<h2>Helpful Details to Include</h2>'
        f'<ul class="bullet-list">'
        f'<li>The exact page URL on megabonk.org/dead-by-daylight/</li>'
        f'<li>The Dead by Daylight patch number or Live Balance Update date</li>'
        f'<li>The specific Survivor, Killer, perk value, or Store code that needs updating</li>'
        f'</ul></section></main>'
    )
    e404_html = (
        f'<main id="main"><div class="page-head"><h1>Page Not Found in the Dead by Daylight Guide</h1>'
        f'<p class="lead">The Dead by Daylight page you requested does not exist or has moved. Use one of the verified guides below.</p></div>'
        f'<div class="card-grid">'
        f'<div class="info-card"><h3><a href="{BASE}">Dead by Daylight Hub</a></h3><p>Return to the main Patch {escape(data["patch"])} overview and live meta snapshot.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}best-survivors/">Best Survivors Tier List</a></h3><p>All {n_surv} Survivors ranked by Prestige perk value.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}codes/">Active Codes</a></h3><p>Current Bloodpoint, charm, and permanent Pride codes.</p></div>'
        f'</div></main>'
    )
    return (
        shell(f"{BASE}about/", "About This Dead by Daylight Guide", "Editorial scope, official patch sources, and update standards for Megabonk.org's unofficial Dead by Daylight section.", about_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", trust=True),
        shell(f"{BASE}contact/", "Contact & Corrections for Dead by Daylight Guides", "Report expired Dead by Daylight codes, perk updates, or killer balance corrections to the Megabonk.org editorial team.", contact_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", trust=True),
        shell(f"{BASE}404.html", "Page Not Found — Dead by Daylight Guide", "The requested Dead by Daylight guide page could not be found.", e404_html, "/assets/dead-by-daylight/promo/hero-dbd-1280.webp", error=True),
    )


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="dead-by-daylight">Dead by Daylight guides and local tools</h2>'
        '<p>Updated 21 Dec 2026. The Dead by Daylight Survivor, Killer, and perk filter tables and Store code copy buttons run locally in your browser. They do not store personal data, transmit input, connect to Behaviour Accounts, or modify game saves. Ordinary Dead by Daylight guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; section About, Contact, and 404 pages carry no advertising. External links to deadbydaylight.com and Steam open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="dead-by-daylight">.*?</h2>\s*<p>.*?</p>', re.S)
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
    tools_v = asset_hash("assets/dead-by-daylight/tools.js")
    tools_src = f"/assets/dead-by-daylight/tools.js?v={tools_v}"
    tools_pages = [
        "dead-by-daylight/best-survivors/index.html",
        "dead-by-daylight/killer-tier-list/index.html",
        "dead-by-daylight/survivor-perks/index.html",
        "dead-by-daylight/codes/index.html",
    ]
    entry = {
        "id": "dead-by-daylight-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-21 Dead by Daylight /yanjiu local Survivor/Killer/Perk table filters, anchor auto-unlock, and safe code copy; no network or storage.",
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
        if sv.get("id") == "dead-by-daylight-tools":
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

    all_htmls = sorted((ROOT / "dead-by-daylight").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_dead_by_daylight.py (2026-12-21)."
                if qs else "No FAQPage schema applied on this page (2026-12-21)."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'dead-by-daylight').rglob('*.html')) "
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
        f"{SITE}{BASE}best-survivors/",
        f"{SITE}{BASE}survivor-builds/",
        f"{SITE}{BASE}killer-tier-list/",
        f"{SITE}{BASE}survivor-perks/",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        pl.write_bytes(raw_pl + prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol)


def build(as_of_arg=None, as_of_updated=False):
    data = load_data()
    codes_payload = load_codes_data()
    email = load_contact_email()

    if as_of_updated:
        as_of_dt = parse_as_of(None, codes_payload["updated"])
    elif as_of_arg:
        as_of_dt = parse_as_of(as_of_arg, codes_payload["updated"])
    else:
        as_of_dt = datetime.datetime.now(datetime.timezone.utc)

    codes_state = filter_codes(codes_payload, as_of_dt)
    faq_map = {}

    home_html, home_qs = build_home(data, codes_state)
    surv_html, surv_qs = build_best_survivors(data)
    builds_html, builds_qs = build_survivor_builds(data)
    kill_html, kill_qs = build_killer_tier_list(data)
    perks_html, perks_qs = build_survivor_perks(data)
    codes_html, codes_qs = build_codes(data, codes_payload, codes_state)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("dead-by-daylight/index.html", home_html, home_qs),
        ("dead-by-daylight/best-survivors/index.html", surv_html, surv_qs),
        ("dead-by-daylight/survivor-builds/index.html", builds_html, builds_qs),
        ("dead-by-daylight/killer-tier-list/index.html", kill_html, kill_qs),
        ("dead-by-daylight/survivor-perks/index.html", perks_html, perks_qs),
        ("dead-by-daylight/codes/index.html", codes_html, codes_qs),
        ("dead-by-daylight/about/index.html", about_html, []),
        ("dead-by-daylight/contact/index.html", contact_html, []),
        ("dead-by-daylight/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "dead-by-daylight"],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, "dead-by-daylight")
    f404 = ROOT / "dead-by-daylight/404.html"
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
    print(f"Built {len(outputs)} Dead by Daylight pages (as_of={codes_state['as_of_date']}, active_codes={len(codes_state['active'])}, total_bp={codes_state['total_bp']}).")


def main():
    ap = argparse.ArgumentParser(description="Build Dead by Daylight GAME_HUB on Megabonk.org")
    ap.add_argument("--as-of", dest="as_of", default=None, help="ISO date/datetime for deterministic code filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor code filtering to data/dead-by-daylight-codes.json updated date (CI zero-drift)")
    args = ap.parse_args()
    build(as_of_arg=args.as_of, as_of_updated=args.as_of_updated)


if __name__ == "__main__":
    main()
