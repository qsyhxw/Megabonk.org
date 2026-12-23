"""Build the Doomsday: Last Survivors game hub, 6 guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Heroes, squad pairings, beasts, chips, HQ 1-25, platforms: data/doomsday-last-survivors-data.json
- Dual-clock gift codes: data/doomsday-last-survivors-codes.json
- Page manifest: data/doomsday-last-survivors-pages.json (synced via scripts/register_page.py)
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
BASE = "/doomsday-last-survivors/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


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
    return json.loads((ROOT / "data/doomsday-last-survivors-data.json").read_text(encoding="utf-8"))


def load_codes_data():
    return json.loads((ROOT / "data/doomsday-last-survivors-codes.json").read_text(encoding="utf-8"))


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
    """Dual-clock code classifier (00 §0.2 #8): added lower-bound, expires_at upper-bound, and review_by."""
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
            if as_of_dt > exp_dt:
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

    disputed_count = sum(1 for c in active if c.get("disputed"))
    return {
        "as_of_date": as_of_date.isoformat(),
        "active": active,
        "expired": expired,
        "needs_review": needs_review,
        "disputed_count": disputed_count,
    }


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def icon_img(src, cls="row-icon"):
    w, h = image_dims(src)
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{w}" height="{h}" alt="" loading="lazy">'


def fig(src, alt, eager=False):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    return f'<figure class="shot"><img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def toc_bar(links):
    items = "".join(f'<a href="#{escape(anchor, quote=True)}">{escape(label)}</a>' for anchor, label in links)
    return f'<nav class="toc-bar" aria-label="On this page">{items}</nav>'


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash("assets/doomsday-last-survivors/theme.css")
    hub_v = asset_hash("assets/doomsday-last-survivors/hub.css") if home else ""
    tools_v = asset_hash("assets/doomsday-last-survivors/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "doomsday-last-survivors-theme guide-layout " + ("doomsday-last-survivors-hub" if home else "doomsday-last-survivors-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/doomsday-last-survivors/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/doomsday-last-survivors/tools.js?v={tools_v}"></script>' if tools else ""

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
        f'<link rel="icon" href="/assets/doomsday-last-survivors/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/doomsday-last-survivors/favicon.svg">'
        f'<link rel="icon" type="image/png" sizes="64x64" href="/assets/doomsday-last-survivors/favicon-64.png">'
        f'<link rel="apple-touch-icon" href="/assets/doomsday-last-survivors/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/doomsday-last-survivors/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/doomsday-last-survivors/logo.svg" width="38" height="38" alt="">'
        f'<span><span class="brand-title">Doomsday: Last Survivors</span><small>v1.64.0 Tactical Guides &amp; Meta</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Doomsday: Last Survivors guides"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Doomsday: Last Survivors guides"></nav></details>'
        f'</div></header>'
        f'{main_html}'
        f'<footer class="site-footer"></footer></body></html>'
    )
    return clean_html(html)


def discovery_summary(data, codes_state):
    patch = data["patch"]
    n_active = len(codes_state["active"])
    n_disputed = codes_state.get("disputed_count", 0)
    n_heroes = len(data["heroes"])
    n_pairs = len(data["combinations"])
    n_beasts = len(data["beasts"])
    if n_active > 0:
        disp = f" ({n_disputed} disputed)" if n_disputed else ""
        code_part = f"{n_active} tracked gift codes{disp}"
    else:
        code_part = "0 active gift codes on record"
    return (
        f"Version {patch} guide: {code_part}, {n_heroes} heroes, "
        f"{n_pairs} squad pairs, {n_beasts} Beasts & Rank 0-5 Chips, and HQ 1-25 costs."
    )


def build_home(data, codes_state):
    n_heroes = len(data["heroes"])
    n_pairs = len(data["combinations"])
    n_beasts = len(data["beasts"])
    n_chips = len(data["beast_chips"])
    n_hq = len(data["hq_levels"])
    n_active = len(codes_state["active"])
    n_disputed = codes_state.get("disputed_count", 0)
    patch = data["patch"]
    as_of = codes_state["as_of_date"]
    tier_order = ("S", "A", "B", "C")
    tier_labels = "/".join(t for t in tier_order if any(h["tier"] == t for h in data["heroes"]))

    hero_w, hero_h = image_dims("/assets/doomsday-last-survivors/promo/hero-dls-1280.webp")
    inf_ic = "/assets/doomsday-last-survivors/icons/ui/infantry-squad-talents.webp"
    rid_ic = "/assets/doomsday-last-survivors/icons/ui/rider-squad-talents.webp"
    rng_ic = "/assets/doomsday-last-survivors/icons/ui/ranged-squad-talents.webp"
    inf_w, inf_h = image_dims(inf_ic)
    rid_w, rid_h = image_dims(rid_ic)
    rng_w, rng_h = image_dims(rng_ic)

    inf_count = sum(1 for h in data["heroes"] if h["troop"] == "Infantry")
    rid_count = sum(1 for h in data["heroes"] if h["troop"] == "Rider")
    rng_count = sum(1 for h in data["heroes"] if h["troop"] == "Ranged")

    def short_reward(text):
        base = text.split("(")[0].strip().rstrip(".,;:")
        return base if len(base) <= 38 else base[:35].rsplit(" ", 1)[0] + "..."

    if codes_state["active"]:
        term_items = "".join(
            f'<li><code>{escape(c["code"])}</code><span>{"Verify in-game · " if c.get("disputed") else ""}{escape(short_reward(c["reward"]))}</span></li>'
            for c in codes_state["active"][:4]
        )
        code_badge = f"{n_active} tracked"
        if n_disputed:
            code_badge += f" · {n_disputed} disputed"
        if codes_state["needs_review"]:
            code_badge += " · review due"
        code_card_desc = (
            f"One-click copy for {n_active} community-tracked December 2026 codes"
            + (f" ({n_disputed} flagged may-have-expired — verify in-game)" if n_disputed else "")
            + " plus the official IGG web Exchange Center and in-game redeem steps."
        )
        cta_codes = f"View {n_active} Tracked Codes"
        term_cta = f"Copy all {n_active} tracked codes & redeem steps ->"
        latest_entry = max(codes_state["active"], key=lambda c: c["added"])
        first_code = escape(latest_entry["code"])
        disp_upd = f", {n_disputed} disputed" if n_disputed else ""
        codes_update_text = (
            f'Tracking {n_active} community-reported codes (latest: <code>{first_code}</code>{disp_upd}) '
            f'with IGG web Exchange Center steps.'
        )
    else:
        term_items = f'<li><span>No active gift codes on record as of {escape(as_of)}.</span></li>'
        code_badge = "0 active"
        code_card_desc = (
            f"0 active gift codes on record as of {as_of}. Check the observed expired archive "
            "plus official IGG web Exchange Center and in-game redeem steps."
        )
        cta_codes = "Check Codes & Archive"
        term_cta = "View expired archive & redeem steps ->"
        codes_update_text = (
            f'0 active gift codes on record as of {escape(as_of)} — review observed expired codes '
            f'and IGG web Exchange Center steps.'
        )

    # Featured 2 + Tactical 4 asymmetric command deck
    featured_cards = [
        (
            f"{BASE}codes/",
            "/assets/doomsday-last-survivors/icons/ui/dls-commander-equipment-survivor-helmet-icon.webp",
            f"Gift Codes ({n_active} Tracked)" if n_active else "Gift Codes (0 Active)",
            code_card_desc,
            "Open gift codes ->",
        ),
        (
            f"{BASE}tier-list/",
            "/assets/doomsday-last-survivors/icons/heroes/sophie.webp",
            f"Hero Tier List ({n_heroes} Heroes)",
            f"Version {patch} {tier_labels} rankings with cross-checked troop classes (Infantry, Rider, Ranged, Leader, Overall) and F2P filters.",
            "Filter hero roster ->",
        ),
    ]
    tactical_cards = [
        (
            f"{BASE}hero-combinations/",
            "/assets/doomsday-last-survivors/icons/heroes/felix.webp",
            f"Best Hero Pairs ({n_pairs} Duos)",
            f"{n_pairs} Primary + Assistant marches with Red/Yellow/Blue talent routes for Field, Rally, Garrison, and F2P.",
            "View pairings ->",
        ),
        (
            f"{BASE}beasts/",
            "/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-blaze-sabretooth.webp",
            f"Beasts & Chips ({n_beasts} Beasts)",
            f"Fire/Water/Grass/Physical rankings across {n_beasts} beasts, 70% Support inheritance, and {n_chips}-row Rank 0-5 Beast Chips stats.",
            "Open beast DB ->",
        ),
        (
            f"{BASE}hq-upgrade-requirements/",
            "/assets/doomsday-last-survivors/promo/screen-6.webp",
            f"HQ Level 1-{n_hq} & T6",
            "Full building prerequisites, Prosperity, 5-queue milestones, resource costs, and T6 troop unlocks.",
            "Plan HQ upgrades ->",
        ),
        (
            f"{BASE}download-and-mods/",
            "/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-tier-13-max.webp",
            "PC Download & Mod Safety",
            "Steam vs Windows PC client vs mobile platform comparison plus why server-side checks make Mod APKs unsafe.",
            "Check platforms ->",
        ),
    ]

    def render_card(item, featured=False):
        href, ic, title, summary, cta = item
        iw, ih = image_dims(ic)
        cls = "dls-entry-card is-featured" if featured else "dls-entry-card"
        return (
            f'<a class="{cls}" href="{escape(href, quote=True)}">'
            f'<div class="dls-entry-top"><img src="{escape(ic, quote=True)}" width="{iw}" height="{ih}" alt="" loading="eager">'
            f'<strong>{escape(title)}</strong></div>'
            f'<p>{escape(summary)}</p>'
            f'<span class="dls-entry-cta">{escape(cta)}</span></a>'
        )

    featured_html = "".join(render_card(c, featured=True) for c in featured_cards)
    tactical_html = "".join(render_card(c, featured=False) for c in tactical_cards)

    # Top S-tier snapshot by troop
    def top_list(troop):
        picks = [h for h in data["heroes"] if h["troop"] == troop][:4]
        return "".join(
            f'<li><a href="{BASE}tier-list/#row-{escape(h["slug"])}">{icon_img(h["icon"])}<span>{escape(h["name"])}</span></a>'
            f'<span class="tier-pill tier-{h["tier"].lower()}">{escape(h["tier"])}</span></li>'
            for h in picks
        )

    faq_items = [
        (
            "Can you play Doomsday: Last Survivors offline?",
            "No. Doomsday: Last Survivors is an always-online multiplayer strategy MMO across PC, Android, and iOS; shelter sync, alliance rallies, and world map marches all require an active internet connection.",
        ),
        (
            "Can you play Doomsday: Last Survivors on PC with your mobile account?",
            "Steam (AppID 2439510) carries the official Cross-Platform Multiplayer tag, and community reports indicate shelters bound to an IGG account under Settings -> Account sync across Windows PC (Steam or IGG client) and mobile.",
        ),
        (
            "Are Doomsday: Last Survivors Mod APKs safe or official?",
            "No. There is no official Mod APK. Currency, hero fragments, and armaments are validated server-side by IGG, so third-party modded APKs risk malware infection and permanent account bans.",
        ),
        (
            "How do you find your IGG ID to redeem gift codes on the web?",
            "Tap your commander avatar in the top-left corner of the main screen, open Settings, and tap Account to copy your numeric IGG ID for IGG's official Exchange Center website.",
        ),
        (
            "What is the best troop type for F2P players in Doomsday: Last Survivors?",
            "Infantry and Rider marches are the most forgiving early F2P paths because Charlie, Raigoro, Catherine Calamity, and Park Dong-wook scale cleanly without heavy spending; focus all universal fragments on one main troop type first.",
        ),
        (
            "How do you change servers or regions in Doomsday: Last Survivors?",
            "Server migration requires Immigration Visas and meeting target region power/age rules on the Region Map; new accounts can also start a fresh commander in a newly opened region via Settings -> Character Management.",
        ),
    ]

    main_html = (
        f'<main id="main" class="hub-main">'
        f'<section class="dls-horizon">'
        f'<div class="dls-horizon-bg"><img src="/assets/doomsday-last-survivors/promo/hero-dls-1280.webp" width="{hero_w}" height="{hero_h}" loading="eager" alt="Doomsday: Last Survivors Dune Part 3 crossover key artwork showing survivors in a desert wasteland"></div>'
        f'<div class="dls-horizon-inner">'
        f'<div>'
        f'<div class="dls-status-strip"><span class="dls-pill">Unofficial Guide</span><span>PC (Steam / Windows) · Android · iOS · Free</span><span>v{escape(patch)}</span><span class="dls-date">Updated {escape(as_of)}</span></div>'
        f'<h1>Doomsday: Last Survivors Guide &amp; Wiki</h1>'
        f'<p class="dls-sub">Community-tracked December 2026 gift codes with web &amp; in-game redemption, {n_heroes}-hero tier list ({escape(tier_labels)}), {n_pairs} squad combinations, {n_beasts} Biochemical Beasts &amp; Rank 0-5 Chips, HQ 1-{n_hq} planner, and official PC &amp; Mod APK safety checks.</p>'
        f'<div class="dls-cta-row">'
        f'<a class="dls-btn-primary" href="{BASE}codes/">{escape(cta_codes)}</a>'
        f'<a class="dls-btn-secondary" href="{BASE}tier-list/">Hero Tier List ({n_heroes})</a>'
        f'</div>'
        f'<div class="dls-troop-bar">'
        f'<a class="dls-troop-btn" href="{BASE}tier-list/?troop=Infantry#roster-table"><img src="/assets/doomsday-last-survivors/icons/heroes/cassius.webp" width="96" height="96" alt="" loading="eager"><span><strong>Infantry ({inf_count})</strong><small>Frontline &amp; Wall</small></span></a>'
        f'<a class="dls-troop-btn" href="{BASE}tier-list/?troop=Rider#roster-table"><img src="/assets/doomsday-last-survivors/icons/heroes/felix.webp" width="96" height="96" alt="" loading="eager"><span><strong>Riders ({rid_count})</strong><small>Speed &amp; Skirmish</small></span></a>'
        f'<a class="dls-troop-btn" href="{BASE}tier-list/?troop=Ranged#roster-table"><img src="/assets/doomsday-last-survivors/icons/heroes/sophie.webp" width="96" height="96" alt="" loading="eager"><span><strong>Ranged ({rng_count})</strong><small>Backline &amp; Rally</small></span></a>'
        f'</div>'
        f'</div>'
        f'<aside class="dls-code-terminal" aria-label="Latest community-tracked gift codes">'
        f'<div class="dls-term-head"><h2>Tracked Gift Codes</h2><span class="dls-term-count">{escape(code_badge)}</span></div>'
        f'<ul class="dls-term-list">{term_items}</ul>'
        f'<div class="dls-term-foot"><a href="{BASE}codes/">{escape(term_cta)}</a><a href="{BASE}codes/#how-to-redeem">Web Exchange Center</a></div>'
        f'</aside>'
        f'</div></section>'
        f'<div class="dls-hub-wrap">'
        f'<section id="guides" class="section-block" data-hub-entries>'
        f'<h2>Command Modules &amp; Core Guides</h2>'
        f'<div class="dls-deck-featured">{featured_html}</div>'
        f'<div class="dls-deck-grid">{tactical_html}</div>'
        f'</section>'
        f'<section id="meta-snapshot" class="section-block">'
        f'<h2>Version {escape(patch)} Top Meta Heroes by Troop</h2>'
        f'<div class="dls-meta-band">'
        f'<div class="dls-meta-col"><h3><img src="{inf_ic}" width="{inf_w}" height="{inf_h}" alt="">Infantry Leaders</h3><ul class="dls-meta-list">{top_list("Infantry")}</ul></div>'
        f'<div class="dls-meta-col"><h3><img src="{rid_ic}" width="{rid_w}" height="{rid_h}" alt="">Rider Leaders</h3><ul class="dls-meta-list">{top_list("Rider")}</ul></div>'
        f'<div class="dls-meta-col"><h3><img src="{rng_ic}" width="{rng_w}" height="{rng_h}" alt="">Ranged Leaders</h3><ul class="dls-meta-list">{top_list("Ranged")}</ul></div>'
        f'</div>'
        f'</section>'
        f'<section id="updates" class="section-block">'
        f'<h2>Latest Guide Updates</h2>'
        f'<ul class="dls-updates-list">'
        f'<li><span class="u-date">{escape(as_of)}</span><a href="{BASE}codes/">Gift Codes</a> — {codes_update_text}</li>'
        f'<li><span class="u-date">{escape(as_of)}</span><a href="{BASE}tier-list/">Hero Tier List</a> — Cross-checked troop classes for all {n_heroes} ranked heroes ({escape(tier_labels)}) in v{escape(patch)} and {n_pairs} squad pairs.</li>'
        f'<li><span class="u-date">{escape(as_of)}</span><a href="{BASE}beasts/">Beasts &amp; Chips</a> — Added {n_beasts} Biochemical Beasts, Fire-Grass-Water +5% additive loop, and full {n_chips}-row Rank 0-5 Beast Chips stats.</li>'
        f'<li><span class="u-date">{escape(as_of)}</span><a href="{BASE}hq-upgrade-requirements/">HQ 1-{n_hq} &amp; T6</a> — Complete building prerequisite table, queue unlock milestones, and T6 Research Lab 25 checklist.</li>'
        f'</ul>'
        f'</section>'
        f'<section id="overview" class="section-block prose-narrow">'
        f'<h2>About Doomsday: Last Survivors</h2>'
        f'<p>Developed and published by IGG SINGAPORE PTE. LTD., <strong>Doomsday: Last Survivors</strong> blends real-time squad tower defense, shelter base-building, and alliance-scale world map strategy. Players specialize in Infantry, Rider, or Ranged marches backed by Biochemical Beasts and commander equipment across Windows PC, Android, and iOS. Official downloads and live announcements are hosted on the {ext(data["official_links"]["site"], "official Doomsday: Last Survivors website")} and {ext(data["official_links"]["steam"], "Steam store page")}.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'</div></main>'
    )
    code_desc_part = (
        f"{n_active} tracked codes" + (f" ({n_disputed} disputed)" if n_disputed else "")
        if n_active else "0 active codes on record"
    )
    desc = f"Doomsday: Last Survivors v{patch} guide: {code_desc_part}, {n_heroes}-hero tier list ({tier_labels}), {n_pairs} pairs, {n_beasts} Beasts & Chips, HQ 1-{n_hq}, and PC safety."
    return shell(BASE, "Doomsday: Last Survivors Guide & Wiki: Codes & Tier List", desc, main_html, "/assets/doomsday-last-survivors/promo/hero-dls-800.webp", fmt="hub", home=True), faq_items


def build_codes(data, codes_state):
    n_active = len(codes_state["active"])
    n_disputed = codes_state.get("disputed_count", 0)
    as_of = codes_state["as_of_date"]
    patch = data["patch"]
    review_note = " (manual verification due — test in-game before relying on expiring codes)" if codes_state["needs_review"] else ""
    disputed_meta = f" ({n_disputed} disputed — verify in-game)" if (n_active and n_disputed) else ""

    if codes_state["active"]:
        active_rows = "".join(
            f'<tr><td><code class="code-str">{escape(c["code"])}</code></td>'
            f'<td>{escape(c["reward"])}</td>'
            f'<td>{escape(c["added"])}</td>'
            f'<td>{"<span class=\"tag-chip\">Verify in-game</span> " if c.get("disputed") else ""}{escape(c["source_status"])}</td>'
            f'<td><button type="button" class="copy-btn" data-copy-code="{escape(c["code"], quote=True)}">Copy</button></td></tr>'
            for c in codes_state["active"]
        )
        answer_html = (
            f'<p><strong>{n_active} community-tracked gift codes</strong> are listed as of {escape(as_of)} for Version {escape(patch)}'
            + (
                f' (including <strong>{n_disputed} disputed code</strong> flagged "may have expired" by a tracker — verify in-game)'
                if n_disputed else ""
            )
            + f'. Use the Copy button below and redeem inside the game or through the {ext(data["official_links"]["exchange"], "official IGG Exchange Center")} with your numeric IGG ID.</p>'
        )
        meta_count_label = f"{n_active} tracked codes{disputed_meta}{review_note}"
        faq_active_answer = (
            f"There are currently {n_active} community-tracked gift codes listed for Version {patch} as of {as_of}"
            + (
                f" ({n_disputed} flagged 'may have expired' on Doomsday.quest while listed active on Pocket Gamer — verify in-game)"
                if n_disputed else ""
            )
            + ". Redeem limited-time event codes promptly because IGG closes redemption caps without fixed UTC countdowns."
        )
    else:
        active_rows = f'<tr><td colspan="5">No active promotional gift codes are on record as of {escape(as_of)}. Check back after the next IGG crossover or championship event.</td></tr>'
        answer_html = (
            f'<p><strong>0 active gift codes</strong> are on record as of {escape(as_of)} for Version {escape(patch)}. '
            f'Review the observed expired archive below or bookmark this page for the next IGG crossover drop via the {ext(data["official_links"]["exchange"], "official IGG Exchange Center")}.</p>'
        )
        meta_count_label = f"0 active codes{review_note}"
        faq_active_answer = (
            f"There are currently 0 active gift codes on record for Version {patch} as of {as_of}. "
            "Check back after the next IGG crossover, livestream, or championship event."
        )

    expired_rows = "".join(
        f'<tr><td><code class="code-str">{escape(c["code"])}</code></td>'
        f'<td>{escape(c["reward"])}</td>'
        f'<td>{escape(c.get("expired_on") or "Observed expired")}</td></tr>'
        for c in codes_state["expired"]
    )

    faq_items = [
        (
            "How many Doomsday: Last Survivors gift codes are tracked right now?",
            faq_active_answer,
        ),
        (
            "Can I redeem Doomsday: Last Survivors codes on a website instead of in-game?",
            "Yes. IGG operates an official web Exchange Center at dls.igg.com/event/code/ where you enter your numeric IGG ID and Promo Code to claim rewards straight to your in-game mailbox.",
        ),
        (
            "Why does a Doomsday: Last Survivors gift code say invalid or expired?",
            "Codes are case-sensitive, single-use per account, and often tied to limited global redemption quotas. Check for trailing spaces, verify exact uppercase letters, and confirm you have not claimed it earlier.",
        ),
        (
            "Where do claimed gift code rewards appear?",
            "All successfully redeemed rewards are delivered automatically to your in-game Mailbox under the System tab rather than going straight into your bag.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Gift Codes</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Codes (December 2026)</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Tracked</span><span>Megabonk.org · Updated {escape(as_of)}</span><span>{escape(meta_count_label)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Community-Tracked Codes Summary</p>'
        f'{answer_html}'
        f'</div>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Code</th><th>Reward Bundle</th><th>Listed</th><th>Status Note</th><th>Action</th></tr></thead>'
        f'<tbody>{active_rows}</tbody></table></div>'
        f'{toc_bar([("how-to-redeem", "How to Redeem"), ("web-exchange", "Web Exchange Center"), ("expired-codes", "Expired Codes"), ("new-codes", "Where New Codes Post"), ("faq", "FAQ")])}'
        f'<section id="how-to-redeem" class="section-block prose-narrow">'
        f'<h2>How to Redeem Codes In-Game (PC, Android &amp; iOS)</h2>'
        f'<ol>'
        f'<li>Launch <strong>Doomsday: Last Survivors</strong> on Windows PC (Steam or IGG client), Android, or iOS.</li>'
        f'<li>Tap your <strong>Commander Avatar</strong> in the top-left corner of the main shelter screen.</li>'
        f'<li>Select <strong>Settings</strong> (gear icon), then tap <strong>Gift Code</strong> (gift box icon).</li>'
        f'<li>Paste the exact uppercase code with no leading or trailing spaces and tap <strong>Exchange</strong>.</li>'
        f'<li>Open your in-game <strong>Mail</strong> to claim the gems, battle manuals, speedups, and resource crates.</li>'
        f'</ol>'
        f'</section>'
        f'<section id="web-exchange" class="section-block">'
        f'<h2>How to Redeem via the Official Web Exchange Center</h2>'
        f'<p class="prose-narrow">If you cannot see the Gift Code button on iOS or prefer claiming from a browser, open the official {ext(data["official_links"]["exchange"], "IGG Exchange Center")}. To copy your numeric IGG ID, open the game and go to <strong>Avatar -> Settings -> Account</strong>. Enter your IGG ID and Promo Code, then click <strong>Claim</strong>.</p>'
        f'{fig("/assets/doomsday-last-survivors/store-ui/exchange-center.webp", "Official IGG Exchange Center web form showing IGG ID input, Promo Code input, and Claim button", eager=True)}'
        f'</section>'
        f'<section id="expired-codes" class="section-block">'
        f'<h2>Expired Gift Codes Archive</h2>'
        f'<details class="fold-box"><summary>Show {len(codes_state["expired"])} observed expired codes (do not waste time entering these)</summary>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Code</th><th>Past Event / Bundle</th><th>Observed Expired</th></tr></thead><tbody>{expired_rows}</tbody></table></div>'
        f'</details>'
        f'</section>'
        f'<section id="new-codes" class="section-block prose-narrow">'
        f'<h2>Where New Codes Are Posted</h2>'
        f'<p>IGG releases fresh gift codes during major IP collaborations (such as Dune: Part 3 and Fairy Tail), World Championship livestreams, holiday festivals, and major version milestones. Bookmark this page or check the official Discord announcements and the {ext(data["official_links"]["site"], "official Doomsday: Last Survivors portal")} when a new patch drops. Pair your free speedups with our <a href="{BASE}hq-upgrade-requirements/">HQ 1-25 upgrade planner</a> and <a href="{BASE}tier-list/">Hero Tier List</a> so you never spend resources on low-scaling heroes.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    if n_active > 0:
        disp_str = f"; {n_disputed} disputed" if n_disputed else ""
        desc = f"{n_active} community-tracked Doomsday: Last Survivors codes (Dec 2026, v{patch}{disp_str}). Copy codes and redeem via the IGG web Exchange Center or in-game."
    else:
        desc = f"0 active Doomsday: Last Survivors gift codes on record as of {as_of} (v{patch}). View observed expired codes and official IGG web Exchange Center redeem steps."
    return shell(f"{BASE}codes/", "Doomsday: Last Survivors Codes (Dec 2026) & Redeem Guide", desc, main_html, "/assets/doomsday-last-survivors/store-ui/exchange-center.webp", fmt="codes", tools=True), faq_items


def build_tier_list(data):
    heroes = data["heroes"]
    n_heroes = len(heroes)
    patch = data["patch"]
    updated = data["updated"]

    buckets = {"S": [], "A": [], "B": [], "C": []}
    for h in heroes:
        buckets[h["tier"]].append(h)

    tier_limits = {"S": 4, "A": 4, "B": 4}
    grid_rows = []
    for t in ("S", "A", "B"):
        chips = "".join(
            f'<a class="entity-chip" href="#row-{escape(h["slug"])}">{icon_img(h["icon"])}<span>{escape(h["name"])}</span></a>'
            for h in buckets[t][:tier_limits[t]]
        )
        grid_rows.append(
            f'<div class="tier-row"><div class="tier-badge tier-{t.lower()}">{t}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    tier_grid_html = f'<div class="tier-grid">{"".join(grid_rows)}</div>'

    table_rows = []
    for h in heroes:
        roles_list = h["role"].split("|")
        role_tags = " ".join(f'<span class="tag-chip">{escape(r)}</span>' for r in roles_list)
        rar_cls = "tag-leg" if h["rarity"] == "Legendary" else "tag-elite"
        f2p_tag = ' <span class="tag-chip tag-f2p">F2P</span>' if h["f2p"] else ""
        talents_str = " / ".join(h["talents"])
        table_rows.append(
            f'<tr id="row-{escape(h["slug"])}" data-row data-rank="{h["rank"]}" data-name="{escape(h["name"].lower())}" '
            f'data-tier="{escape(h["tier"])}" data-troop="{escape(h["troop"])}" data-rarity="{escape(h["rarity"])}" '
            f'data-role="{escape(h["role"])}" data-f2p="{"yes" if h["f2p"] else "no"}">'
            f'<td><span class="entity-cell">{icon_img(h["icon"])}<span>{escape(h["name"])}</span></span></td>'
            f'<td><span class="tier-pill tier-{h["tier"].lower()}">{escape(h["tier"])}</span></td>'
            f'<td><strong>{escape(h["troop"])}</strong></td>'
            f'<td><span class="tag-chip {rar_cls}">{escape(h["rarity"])}</span>{f2p_tag}</td>'
            f'<td>{role_tags}</td>'
            f'<td>{escape(talents_str)}</td>'
            f'<td>{escape(h["best_partner"])}</td>'
            f'<td>{escape(h["summary"])}</td></tr>'
        )
    table_rows.append('<tr data-empty-row hidden><td colspan="8">No heroes match your current filters. Click Reset Filters to view the full roster.</td></tr>')

    faq_items = [
        (
            "Who are the best S-tier heroes in Doomsday: Last Survivors v1.64.0?",
            "Sophie, Charon, Julia, and Ethan headline Ranged squads; Eren Yeager, Felix, and Daryl dominate Rider open-field and rally fights; Cassius, Marco & Eri, and Sakura anchor Infantry marches, with Claude Le Blanc leading mixed-troop support.",
        ),
        (
            "Why do some hero troop types here differ from older guides?",
            "Several older articles misclassify heroes across troop tabs. Cross-checked against community hero talent records, Ethan, Louis, and Jack Bronte are Ranged Squad specialists, Rubina and Park Dong-wook are Rider Squad specialists, and Lee Seung-won is a Leader/Support unit.",
        ),
        (
            "Which heroes should F2P players build first?",
            "Start with Charlie (Infantry Garrison/Field), Park Dong-wook and Catherine Calamity (Rider PvE/Field), and Louis (accessible Ranged Legendary). Save all universal Legendary fragments until you commit to one primary late-game troop type.",
        ),
        (
            "Should I invest in gathering heroes like Maxine Wincott or Alexander Sokolov?",
            "Level them using free EXP manuals and Elite badges to unlock gathering speed passives, but never spend universal Legendary combat fragments on gathering specialists.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Hero Tier List</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Hero Tier List (v{escape(patch)})</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported Rankings</span><span>Ranked for Open-Field PvP, Rallies &amp; Garrison</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p><strong>v{escape(patch)} Meta Snapshot ({n_heroes} heroes):</strong> Focus universal Legendary fragments on <strong>one troop class</strong> first (Infantry, Rider, or Ranged). Tap any portrait below or filter the full table directly.</p>'
        f'</div>'
        f'{tier_grid_html}'
        f'<section id="roster-table" class="section-block" data-filter-root="hero-table">'
        f'<h2>Searchable Hero Tier Database ({n_heroes} Heroes)</h2>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="hero-q">Search Hero or Talent</label><input id="hero-q" type="search" placeholder="e.g. Felix, Garrison, Skills..." data-filter-search></div>'
        f'<div class="filter-field"><label for="hero-troop">Troop Type</label><select id="hero-troop" data-filter-key="troop"><option value="all">All Troops ({n_heroes})</option><option value="Infantry">Infantry</option><option value="Rider">Rider</option><option value="Ranged">Ranged</option><option value="Leader">Leader (Mixed)</option><option value="Overall">Overall / Gather</option></select></div>'
        f'<div class="filter-field"><label for="hero-tier">Tier</label><select id="hero-tier" data-filter-key="tier"><option value="all">All Tiers</option><option value="S">S Tier</option><option value="A">A Tier</option><option value="B">B Tier</option><option value="C">C Tier</option></select></div>'
        f'<div class="filter-field"><label for="hero-role">Combat Role</label><select id="hero-role" data-filter-key="role"><option value="all">All Roles</option><option value="Field">Open-Field</option><option value="Rally">Rally</option><option value="Garrison">Garrison</option><option value="Support">Support</option><option value="Zombie Hunter">Zombie Hunter</option><option value="Gathering">Gathering</option></select></div>'
        f'<div class="filter-field"><label for="hero-f2p">F2P Friendly</label><select id="hero-f2p" data-filter-key="f2p"><option value="all">All Budgets</option><option value="yes">F2P Accessible Only</option></select></div>'
        f'<div class="filter-field"><label for="hero-sort">Sort By</label><select id="hero-sort" data-sort-select><option value="rank">Meta Rank (Default)</option><option value="name">Name (A-Z)</option></select></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_heroes} of {n_heroes} entries</span><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div>'
        f'<div class="table-wrap"><table id="hero-table" class="data-table"><thead><tr><th>Hero</th><th>Tier</th><th>Troop</th><th>Rarity</th><th>Roles</th><th>Talent Trees</th><th>Best Partner</th><th>Meta Notes</th></tr></thead>'
        f'<tbody>{"".join(table_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="goals" class="section-block">'
        f'<h2>Best Heroes by Goal</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Player Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead><tbody>'
        f'<tr><td><strong>Open-Field PvP</strong></td><td>Felix, Eren Yeager, Sophie, Marco &amp; Eri</td><td>High sustained skill cycles and superior trade ratios in multi-march brawls.</td><td>High Legendary fragment cost; requires matching <a href="{BASE}beasts/">Biochemical Beasts</a>.</td></tr>'
        f'<tr><td><strong>Alliance Rallies</strong></td><td>Julia + Bard, Sakura + Eddie, Eren + Rubina</td><td>Dedicated Siege/Skills scaling cracks fortified Garrison walls fast.</td><td>Rally leader must match 100% of joining alliance troop types.</td></tr>'
        f'<tr><td><strong>Shelter Garrison</strong></td><td>Cassius + Boyd Warden, Ethan + Nova, Victor Blackwood</td><td>Garrison talent mitigation and counterattack multipliers cut hospital losses.</td><td>Pure wall specialists underperform if sent out to open-field skirmishes.</td></tr>'
        f'<tr><td><strong>F2P Early Progression</strong></td><td>Charlie, Park Dong-wook, Catherine Calamity, Louis</td><td>Fast awakening via Elite badges and accessible early Legendary events.</td><td>Eventually outscaled by newer late-game S-tier wheel/roulette Legendaries.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        f'<section id="corrections" class="section-block prose-narrow">'
        f'<h2>Key Troop-Class Cross-Checks (v{escape(patch)})</h2>'
        f'<p>Several older English tier lists group heroes under outdated or mismatched troop headings. Before spending universal fragments or crafting commander gear, check each hero\'s Red talent tree: <strong>Ethan</strong>, <strong>Louis</strong>, and <strong>Jack Bronte</strong> lead <em>Ranged Squads</em>; <strong>Rubina</strong> and <strong>Park Dong-wook</strong> lead <em>Rider Squads</em>; <strong>Lee Seung-won</strong> and <strong>Victor Blackwood</strong> sit in the <em>Leader</em> tree; and <strong>Alexander Sokolov</strong> uses <em>Overall / Gather</em>. Note also that legacy hero <strong>Adut</strong> was replaced by <strong>Ammara</strong> and <strong>Edward</strong> by <strong>Gwon Hana</strong> in newer client builds. Once you pick a main class, build your two-hero march with our <a href="{BASE}hero-combinations/">Best Hero Combinations guide</a>.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors v{patch} hero tier list ranking {n_heroes} heroes with cross-checked Infantry, Rider, Ranged & Leader classes, roles, talent trees, and F2P filters."
    return shell(f"{BASE}tier-list/", "Doomsday: Last Survivors Hero Tier List (v1.64.0)", desc, main_html, "/assets/doomsday-last-survivors/promo/screen-2.webp", fmt="tier", tools=True), faq_items


def build_combinations(data):
    combos = data["combinations"]
    n_combos = len(combos)
    patch = data["patch"]
    updated = data["updated"]

    cards = []
    for c in combos:
        pw, ph = image_dims(c["primary_icon"])
        aw, ah = image_dims(c["assistant_icon"])
        b_tag = '<span class="tag-chip tag-f2p">F2P</span>' if c["budget"] == "F2P" else '<span class="tag-chip tag-leg">Meta</span>'
        cards.append(
            f'<article class="loadout" id="pair-{escape(c["id"])}" data-troop="{escape(c["troop"])}" data-mode="{escape(c["mode"])}" data-budget="{escape(c["budget"])}">'
            f'<div class="loadout-head"><h3>{escape(c["title"])}</h3><div><span class="tag-chip">{escape(c["troop"])}</span> <span class="tag-chip">{escape(c["mode"])}</span> {b_tag}</div></div>'
            f'<div class="pair-avatars">'
            f'<div class="pair-unit"><img src="{escape(c["primary_icon"], quote=True)}" width="{pw}" height="{ph}" alt="" loading="eager"><div><small>Primary (Talents Active)</small><strong>{escape(c["primary"])}</strong></div></div>'
            f'<span class="pair-plus" aria-hidden="true">+</span>'
            f'<div class="pair-unit"><img src="{escape(c["assistant_icon"], quote=True)}" width="{aw}" height="{ah}" alt="" loading="eager"><div><small>Assistant (Skills Only)</small><strong>{escape(c["assistant"])}</strong></div></div>'
            f'</div>'
            f'<p>{escape(c["synergy"])}</p>'
            f'<div class="loadout-meta">'
            f'<div><strong>Talent Tree Route</strong>{escape(c["talent_path"])}</div>'
            f'<div><strong>Alternative Assistant</strong>{escape(c["alt_assistant"])}</div>'
            f'<div><strong>Recommended Beasts</strong>{escape(c["beast_pair"])}</div>'
            f'<div><strong>Troop Composition</strong>100% {escape(c["troop"])} Troops</div>'
            f'</div></article>'
        )

    faq_items = [
        (
            "Does the Assistant hero's talent tree work in Doomsday: Last Survivors?",
            "No. Only the Primary (Leader) hero's talent tree and equipped commander armaments apply to the march. The Assistant contributes only their active and passive skills, so always put your highest-level, properly spec'd commander in the Primary slot.",
        ),
        (
            "What is the best Rider pair in Doomsday: Last Survivors right now?",
            "Felix (Primary) + Daryl (Assistant) is a premier sustained open-field Rider duo, while Eren Yeager + Rubina excels in high-burst rallies and quick strikes.",
        ),
        (
            "What is the best Ranged rally pair?",
            "Julia (Primary) + Bard (Assistant) remains a gold-standard Ranged rally duo for melting Infantry walls, while Sophie + Charon hits the highest pure open-field DPS ceiling.",
        ),
        (
            "Should I mix Infantry, Riders, and Ranged in the same march?",
            "No. Mixing troop types dilutes your Primary hero's class-specific Red talent tree and passive bonuses. Run 100% pure Infantry, pure Rider, or pure Ranged troops matching your duo.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Hero Combinations</span></div>'
        f'<div class="page-head"><h1>Best Hero Combinations in Doomsday: Last Survivors</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported</span><span>{n_combos} Primary + Assistant Duos</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Core Pairing Rule</p>'
        f'<p>Always place your <strong>highest-level hero with the right Red/Yellow/Blue talent tree in the Primary slot</strong> — the Assistant contributes skills only, not talents. Filter all <strong>{n_combos} meta and F2P pairings</strong> below by troop type, combat mode, or budget.</p>'
        f'</div>'
        f'<div class="filter-bar" data-loadout-root>'
        f'<div class="filter-field"><label for="pair-troop">Troop Type</label><select id="pair-troop" data-loadout-key="troop"><option value="all">All Troops ({n_combos})</option><option value="Infantry">Infantry</option><option value="Rider">Rider</option><option value="Ranged">Ranged</option></select></div>'
        f'<div class="filter-field"><label for="pair-mode">Combat Mode</label><select id="pair-mode" data-loadout-key="mode"><option value="all">All Modes</option><option value="Field">Open-Field</option><option value="Rally">Rally</option><option value="Garrison">Garrison</option></select></div>'
        f'<div class="filter-field"><label for="pair-budget">Budget</label><select id="pair-budget" data-loadout-key="budget"><option value="all">Meta + F2P</option><option value="Meta">Meta Endgame</option><option value="F2P">F2P Starter</option></select></div>'
        f'<div class="filter-field"><label>Controls</label><button type="button" class="btn-reset" data-loadout-reset>Reset Filters</button></div>'
        f'<div class="filter-meta" style="grid-column:1/-1;margin:0"><span data-loadout-count aria-live="polite">Showing {n_combos} of {n_combos} squad pairings</span></div>'
        f'</div>'
        f'<div class="loadout-grid">{"".join(cards)}</div>'
        f'<p id="loadout-empty" hidden>No pairings match that filter combination. Click Reset Filters to view all {n_combos} duos.</p>'
        f'{toc_bar([("talent-order", "Talent Tree Rules"), ("stage-plan", "Early to Late Progression"), ("mistakes", "Common Pairing Mistakes"), ("faq", "FAQ")])}'
        f'<section id="talent-order" class="section-block">'
        f'<h2>Talent Tree Priority by Role (Red / Yellow / Blue)</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Squad Role</th><th>Primary Tree</th><th>Secondary Tree</th><th>Key Nodes to Prioritize</th></tr></thead><tbody>'
        f'<tr><td><strong>Open-Field Infantry</strong></td><td>Red: Infantry Squad</td><td>Blue: Skills or Defense</td><td>Infantry HP/DEF first, then rage recovery so active skills cycle faster in prolonged trades.</td></tr>'
        f'<tr><td><strong>Open-Field Rider</strong></td><td>Red: Rider Squad</td><td>Blue: Field Battle / Skills</td><td>Rider ATK, march speed, and burst skill damage to punish exposed Ranged squads.</td></tr>'
        f'<tr><td><strong>Ranged DPS / Rally</strong></td><td>Red: Ranged Squad</td><td>Blue: Skills / Yellow: Siege</td><td>Ranged ATK, lethality, and active skill multipliers; never waste points on Gathering nodes.</td></tr>'
        f'<tr><td><strong>Shelter Garrison Wall</strong></td><td>Yellow: Garrison</td><td>Blue: Defense or Class Red</td><td>Counterattack damage and anti-rally damage reduction; never reuse an open-field preset on your wall.</td></tr>'
        f'<tr><td><strong>PvE / Hivemind Farming</strong></td><td>Yellow: Zombie Hunter</td><td>Red: Rider Squad</td><td>Stamina reduction and bonus commander EXP nodes for daily farming efficiency.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        f'<section id="stage-plan" class="section-block">'
        f'<h2>Early, Mid, and Endgame Squad Transition</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>1. Early Shelter (HQ 1-16)</h3><p>Awaken Elite heroes like <strong>Charlie</strong> and <strong>Park Dong-wook</strong> plus free Legendaries like <strong>Catherine Calamity</strong>. Save every universal Gold fragment rather than half-building five Legendaries.</p></div>'
        f'<div class="info-card"><h3>2. Mid Game (HQ 17-24)</h3><p>Commit to one core troop type and finish your first S-tier Primary + Assistant pair (such as <strong>Felix + Daryl</strong> or <strong>Julia + Bard</strong>) alongside your first <a href="{BASE}beasts/">Legendary Biochemical Beast</a>.</p></div>'
        f'<div class="info-card"><h3>3. Endgame (HQ 25 &amp; T6)</h3><p>Pair maxed T6 troops (<a href="{BASE}hq-upgrade-requirements/">HQ 25 &amp; Research Lab 25</a>) with specialized Field, Rally, and Garrison duos so your alliance has dedicated rally and wall captains.</p></div>'
        f'</div>'
        f'</section>'
        f'<section id="mistakes" class="section-block prose-narrow">'
        f'<h2>Common Pairing Mistakes to Avoid</h2>'
        f'<ul>'
        f'<li><strong>Running a Field talent preset on your Garrison wall:</strong> Open-field talents do not cover anti-rally mitigation. Use a Talent Reset Token from the Alliance or Arena shop before assigning a wall captain.</li>'
        f'<li><strong>Putting a lower-level hero in the Primary slot:</strong> Level determines total troop capacity and talent points; keep your higher-level commander as Primary even if the Assistant has flashier skills.</li>'
        f'<li><strong>Sending mixed troop types into an alliance rally:</strong> Always match 100% of your troops to the rally leader\'s class (Infantry, Rider, or Ranged) so class passives and armaments apply in full.</li>'
        f'<li><strong>Marching without Biochemical Beasts:</strong> Once HQ 12 unlocks the Beast Development Center, never send a PvP march without a Leader + Support beast pair.</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Best Doomsday: Last Survivors hero combinations (v{patch}): {n_combos} Primary + Assistant duos for Infantry, Riders, Ranged, Garrison, Rally, and F2P with talent routes."
    return shell(f"{BASE}hero-combinations/", "Best Hero Combinations in Doomsday: Last Survivors", desc, main_html, "/assets/doomsday-last-survivors/promo/screen-3.webp", fmt="build", tools=True), faq_items


def build_beasts(data):
    beasts = data["beasts"]
    chips = data["beast_chips"]
    n_beasts = len(beasts)
    patch = data["patch"]
    updated = data["updated"]

    rows = []
    for b in beasts:
        rar_cls = "tag-leg" if b["rarity"] == "Legendary" else "tag-elite"
        rows.append(
            f'<tr id="row-{escape(b["slug"])}" data-row data-rank="{b["rank"]}" data-name="{escape(b["name"].lower())}" '
            f'data-element="{escape(b["element"])}" data-rarity="{escape(b["rarity"])}" data-tier="{escape(b["tier"])}">'
            f'<td><span class="entity-cell">{icon_img(b["element_icon"], "elem-icon")}<span>{escape(b["name"])}</span></span></td>'
            f'<td><span class="tier-pill tier-{b["tier"].lower()}">{escape(b["tier"])}</span></td>'
            f'<td><strong>{escape(b["element"])}</strong></td>'
            f'<td><span class="tag-chip {rar_cls}">{escape(b["rarity"])}</span></td>'
            f'<td>{escape(b["focus"])}</td>'
            f'<td>{escape(b["best_slot"])}</td>'
            f'<td>{escape(b["best_troop"])}</td>'
            f'<td>{escape(b["summary"])}</td></tr>'
        )
    rows.append(f'<tr data-empty-row hidden><td colspan="8">No Biochemical Beasts match your current filter. Click Reset Filters to see all {n_beasts} beasts.</td></tr>')

    n_chips = len(chips)
    chip_rows_list = [
        f'<tr data-row data-chiptier="{escape(c["tier"])}">'
        f'<td><strong>{escape(c["tier"])}</strong></td><td>{escape(c["rank"])}</td><td>{escape(c["brain"])}</td>'
        f'<td>{escape(c["spine"])}</td><td>{escape(c["l_arm"])}</td><td>{escape(c["r_arm"])}</td>'
        f'<td>{escape(c["l_leg"])}</td><td>{escape(c["r_leg"])}</td><td>{escape(c["might"])}</td></tr>'
        for c in chips
    ]
    chip_rows_list.append(f'<tr data-empty-row hidden><td colspan="9">No Beast Chips rows match your current filter. Click Reset Filters to see all {n_chips} Rank 0-5 tiers.</td></tr>')
    chip_rows = "".join(chip_rows_list)

    faq_items = [
        (
            "How does Biochemical Beast elemental advantage work?",
            "Fire beats Grass, Grass beats Water, and Water beats Fire for +5% additive damage, while Physical stays neutral. Only the Leader Beast's element determines type advantage; the Support Beast's element does not affect matchups.",
        ),
        (
            "How do you unlock the Support Beast slot?",
            "Reach Headquarters Level 12 to unlock the Beast Development Center, then research Combat Support I. Upgrading Combat Support I through V raises the Support Beast stat and Chip inheritance ratio up to 70%.",
        ),
        (
            "How many fragments does it take to max a Biochemical Beast to Tier 13?",
            "Maxing any Elite or Legendary Biochemical Beast from Tier 0 to Tier 13 takes 1,200 total fragments (60 per tier for Tiers 1-7, 120 per tier for Tiers 8-12, and 180 for Tier 13).",
        ),
        (
            "Can a Fire Beast equip Water or Physical Beast Chips?",
            "No. Each Biochemical Beast can only equip Chips matching its own element (Fire, Water, Grass, or Physical) and its exact body-part slot (Brain, Spine, Left Arm, Right Arm, Left Leg, Right Leg).",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Beasts &amp; Chips</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Beast Tier List &amp; Chips</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported Data</span><span>{n_beasts} Legendary &amp; Epic Beasts</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Best Biochemical Beasts &amp; Pairing Rule</p>'
        f'<p><strong>Blaze Sabretooth</strong> (Fire CRIT), <strong>Pluto Jellyfish</strong> (Water Combo), and <strong>Gaia Deer</strong> (Grass Counter/Shield) lead the v{escape(patch)} meta, while <strong>Undead Bull</strong> and <strong>Hammer Pangolin</strong> anchor neutral Physical rallies and garrisons. Deploy 1 Leader + 1 Support Beast (up to <strong>70% stat &amp; Chip inheritance</strong> via Beast Development Center research) and concentrate upgrades on 2-3 core beasts.</p>'
        f'</div>'
        f'<section id="beast-database" class="section-block" data-filter-root="beast-table">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="beast-q">Search Beast or Stat</label><input id="beast-q" type="search" placeholder="e.g. Blaze, CRIT, Combo, Infantry..." data-filter-search></div>'
        f'<div class="filter-field"><label for="beast-el">Element Type</label><select id="beast-el" data-filter-key="element"><option value="all">All 4 Elements ({n_beasts})</option><option value="Fire">Fire (CRIT)</option><option value="Water">Water (Combo)</option><option value="Grass">Grass (Counter)</option><option value="Physical">Physical (Neutral)</option></select></div>'
        f'<div class="filter-field"><label for="beast-rar">Rarity</label><select id="beast-rar" data-filter-key="rarity"><option value="all">Legendary + Epic</option><option value="Legendary">Legendary</option><option value="Epic">Epic (F2P)</option></select></div>'
        f'<div class="filter-field"><label for="beast-tier">Tier</label><select id="beast-tier" data-filter-key="tier"><option value="all">All Tiers</option><option value="S">S Tier</option><option value="A">A Tier</option><option value="B">B Tier</option></select></div>'
        f'<div class="filter-field"><label for="beast-sort">Sort By</label><select id="beast-sort" data-sort-select><option value="rank">Meta Rank (Default)</option><option value="name">Name (A-Z)</option></select></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_beasts} of {n_beasts} entries</span><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div>'
        f'<div class="table-wrap"><table id="beast-table" class="data-table"><thead><tr><th>Biochemical Beast</th><th>Tier</th><th>Element</th><th>Rarity</th><th>Core Scaling</th><th>Best Slot</th><th>Best Squad</th><th>Combat Notes</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
        f'</section>'
        f'{toc_bar([("mechanics", "Element Loop & Combat"), ("pairings", "Best Beast Pairings"), ("chips", "Beast Chips (6 Slots)"), ("costs", "Level 100 & Tier 13 Costs"), ("faq", "FAQ")])}'
        f'<section id="mechanics" class="section-block">'
        f'<h2>Elemental Advantage &amp; Combat Layer Mechanics</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>Fire -> Grass -> Water -> Fire</h3><p>Type advantage grants <strong>+5% additive damage</strong> and is checked strictly using your <strong>Leader Beast</strong>. Physical beasts neither gain nor lose the 5% elemental modifier.</p></div>'
        f'<div class="info-card"><h3>Dedicated Beast Combat Layer</h3><p>Biochemical Beasts attack enemy beasts first; once an enemy beast\'s HP hits 0, excess beast damage spills over directly into enemy troops. In rallies and garrisons, beast HP scales with troop strength.</p></div>'
        f'<div class="info-card"><h3>CRIT / Combo / Counter Formula</h3><p>Special attribute trigger chance follows a diminishing curve: <code>Chance % = Att / (Att + 600) x 100%</code>. Direct active/leader hits can trigger CRIT, Combo, and Counter, while indirect status damage cannot trigger Combo or Counter.</p></div>'
        f'</div>'
        f'{fig("/assets/doomsday-last-survivors/icons/beasts/biochemical-beast-type-advantage.webp", "Biochemical Beast elemental advantage triangle showing Fire beats Grass, Grass beats Water, and Water beats Fire")}'
        f'{fig("/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-blaze-sabretooth.webp", "Blaze Sabretooth Legendary Fire Biochemical Beast artwork with flaming armor and twin fire tails")}'
        f'</section>'
        f'<section id="pairings" class="section-block">'
        f'<h2>Best Leader + Support Beast Pairings by Squad</h2>'
        f'<p class="prose-narrow">Remember that your <strong>Support Beast\'s 1st (Leader) skill is inactive</strong>. Only Support-tagged skill effects, Support Chip stats (up to 70% via Combat Support V), and active Chip Array bonuses carry over to your Leader Beast. Match your duo to your <a href="{BASE}hero-combinations/">hero combinations</a>:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Squad Archetype</th><th>Recommended Leader + Support</th><th>Why It Scales</th></tr></thead><tbody>'
        f'<tr><td><strong>Ranged Burst / Rally</strong></td><td>Blaze Sabretooth + Volcano Rhino (or Kirin)</td><td>Stacks pure Fire CRIT and CRIT DMG chips without diluting array thresholds.</td></tr>'
        f'<tr><td><strong>Rider Open-Field</strong></td><td>Pluto Jellyfish + General Crab (or Blaze Sabretooth)</td><td>High Combo multi-hit pressure complements mobile Rider skirmishers like Felix and Daryl.</td></tr>'
        f'<tr><td><strong>Infantry Frontline</strong></td><td>Gaia Deer + Hurricane Draco (or Hammer Pangolin)</td><td>Maximizes shielding, Counter retaliation, and frontline damage absorption.</td></tr>'
        f'<tr><td><strong>Garrison &amp; Heavy Rally</strong></td><td>Undead Bull + Hammer Pangolin (or Gaia Deer)</td><td>Physical neutrality prevents opponents from exploiting the +5% elemental counter against your wall.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        f'<section id="chips" class="section-block" data-filter-root="chips-table">'
        f'<h2>Beast Chips: 6 Body-Part Slots &amp; Rank 0-5 Stats ({n_chips} Rows)</h2>'
        f'<p class="prose-narrow">Equip and upgrade Beast Chips at your Shelter across six fixed slots: <strong>Brain</strong> (ATK/HP) and <strong>Spine</strong> (DEF/HP) supply basic stats, while <strong>Left Arm</strong> (Att.), <strong>Right Arm</strong> (Att. DMG), <strong>Left Leg</strong> (Att. DMG RED), and <strong>Right Leg</strong> (Element RED) drive special scaling. Uncommon and Elite chips cap at Rank 3 (0); Legendary and OC chips scale through Rank 5 (0).</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="chip-tier">Chip Quality</label><select id="chip-tier" data-filter-key="chiptier"><option value="all">All Qualities ({n_chips})</option><option value="Uncommon">Uncommon (Rank 0-3)</option><option value="Elite">Elite (Rank 0-3)</option><option value="Legendary">Legendary (Rank 0-5)</option><option value="OC">OC (Rank 0-5)</option></select></div>'
        f'<div class="filter-field"><label for="chip-q">Search Rank or Stat</label><input id="chip-q" type="search" placeholder="e.g. Rank 5, 503,000, 45.0%..." data-filter-search></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_chips} of {n_chips} entries</span><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div>'
        f'<div class="table-wrap"><table id="chips-table" class="data-table"><thead><tr><th>Chip Tier</th><th>Rank</th><th>Brain</th><th>Spine</th><th>L. Arm</th><th>R. Arm</th><th>L. Leg</th><th>R. Leg</th><th>Might</th></tr></thead>'
        f'<tbody>{chip_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="costs" class="section-block prose-narrow">'
        f'<h2>Level 100 EXP &amp; Tier 13 Fragment Requirements</h2>'
        f'<ul>'
        f'<li><strong>Level 100 Legendary EXP:</strong> Reaching Level 100 requires <strong>79,962,000 total EXP</strong>, with Stim breakthroughs at Level 20 (x5), Level 40 (x20), Level 60 (x125), and Level 80 (x350).</li>'
        f'<li><strong>Tier 13 Promotion:</strong> Both Elite and Legendary beasts require <strong>1,200 total fragments</strong> — 60 per tier from Tier 1 to 7 (420), 120 per tier from Tier 8 to 12 (600), and 180 for Tier 13.</li>'
        f'<li><strong>Unlock Milestone:</strong> The Beast Development Center unlocks at <a href="{BASE}hq-upgrade-requirements/">Headquarters Level 12</a> with 46 technologies across Combat, Defense, Survival, Utility, and Combat Support I-V.</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors Biochemical Beasts tier list (v{patch}): {n_beasts} Fire/Water/Grass/Physical beasts, 70% Support inheritance, and Rank 0-5 Beast Chips stats."
    return shell(f"{BASE}beasts/", "Doomsday: Last Survivors Beast Tier List & Chips Guide", desc, main_html, "/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-blaze-sabretooth.webp", fmt="database", tools=True), faq_items


def build_hq(data):
    levels = data["hq_levels"]
    n_lvl = len(levels)
    patch = data["patch"]
    updated = data["updated"]

    rows = []
    for lv in levels:
        ph_cls = "tag-f2p" if lv["phase"] == "Early" else ("tag-leg" if lv["phase"] == "Late" else "")
        rows.append(
            f'<tr id="row-hq-{lv["level"]}" data-row data-level="{lv["level"]}" data-cap="{lv["cap"]}" '
            f'data-phase="{escape(lv["phase"])}" data-queues="{lv["queues"]}">'
            f'<td><strong>HQ Lv {lv["level"]}</strong></td>'
            f'<td><span class="tag-chip {ph_cls}">{escape(lv["phase"])}</span></td>'
            f'<td>{escape(lv["req"])}</td>'
            f'<td>{escape(lv["prosperity"])}</td>'
            f'<td>{lv["cap"]:,}</td>'
            f'<td><strong>{lv["queues"]}</strong></td>'
            f'<td>{escape(lv["cost"])}</td>'
            f'<td>{escape(lv["time"])}</td></tr>'
        )
    rows.append('<tr data-empty-row hidden><td colspan="8">No Headquarters levels match your current filter. Click Reset Filters to see HQ 1-25.</td></tr>')

    faq_items = [
        (
            "What are the exact requirements for Headquarters Level 25?",
            "HQ Level 25 requires Barricade Level 24, Garage Level 24, 6.3M Prosperity, plus 78.8M Food, 78.8M Wood, 22.1M Steel, and 6.3M Oil, with a base build time of 18 days 11 hours 55 minutes before speed buffs.",
        ),
        (
            "At which HQ levels do you unlock extra Squad Deployment Queues?",
            "You start with 1 queue at HQ 1, then unlock Queue 2 at HQ 5, Queue 3 at HQ 10, Queue 4 at HQ 15, and the 5th queue at HQ 20.",
        ),
        (
            "How do you unlock Tier 6 (T6) troops in Doomsday: Last Survivors?",
            "Reach Headquarters Level 25, upgrade your Research Lab to Level 25, unlock all Tier 5 (T5) troop types, and max the required Military Technology prerequisites (ATK/DEF/HP and tactical nodes) for your chosen troop branch first.",
        ),
        (
            "When does Oil become required for HQ upgrades?",
            "Oil and Shelter Prosperity requirements first appear at Headquarters Level 17 (103K Oil and 610K Prosperity) and scale up sharply through HQ 25.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>HQ Upgrade Requirements</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors HQ Upgrade Requirements (1-25)</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)}</span><span>HQ 1-25 Prerequisites, Resources &amp; T6 Path</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Key Shelter Milestones</p>'
        f'<p>Rush <strong>HQ 12</strong> (Beast Development Center), <strong>HQ 15</strong> (4th march queue), <strong>HQ 20</strong> (5th march queue, 90,000 cap), and <strong>HQ 25</strong> (150,000 unit capacity, unlocks Research Lab 25 for T6 troops). Both <strong>HQ 4 and HQ 5</strong> require <strong>Barricade Lv 3</strong> (HQ 5 adds Barracks Lv 1); from <strong>HQ 6 onward</strong>, every level requires <strong>Barricade at HQ-1</strong> alongside rotating secondary buildings (Intel Post at HQ 6, Hospital at HQ 11, Warehouse at HQ 12, plus Barracks, Range, Garage, and Research Lab).</p>'
        f'</div>'
        f'<section id="hq-table-sec" class="section-block" data-filter-root="hq-table">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="hq-q">Search Building or Resource</label><input id="hq-q" type="search" placeholder="e.g. Research Lab, Garage, Oil..." data-filter-search></div>'
        f'<div class="filter-field"><label for="hq-phase">Progression Phase</label><select id="hq-phase" data-filter-key="phase"><option value="all">All Levels (1-25)</option><option value="Early">Early (HQ 1-10)</option><option value="Mid">Mid (HQ 11-17)</option><option value="Late">Late (HQ 18-25)</option></select></div>'
        f'<div class="filter-field"><label for="hq-qcnt">Deployment Queues</label><select id="hq-qcnt" data-filter-key="queues"><option value="all">Any Queue Count</option><option value="2">2 Queues (HQ 5-9)</option><option value="3">3 Queues (HQ 10-14)</option><option value="4">4 Queues (HQ 15-19)</option><option value="5">5 Queues (HQ 20-25)</option></select></div>'
        f'<div class="filter-field"><label for="hq-sort">Sort Order</label><select id="hq-sort" data-sort-select><option value="level-asc">Level 1 -> 25 (Default)</option><option value="level-desc">Level 25 -> 1</option><option value="cap-desc">Highest Unit Capacity</option></select></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_lvl} of {n_lvl} entries</span><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div>'
        f'<div class="table-wrap"><table id="hq-table" class="data-table"><thead><tr><th>Level</th><th>Phase</th><th>Building Prerequisites</th><th>Prosperity</th><th>Unit Capacity</th><th>Queues</th><th>Resource Cost</th><th>Base Time</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
        f'</section>'
        f'{toc_bar([("t6-unlock", "T6 Troop Unlock Path"), ("rush-tips", "Fast HQ 25 Strategy"), ("faq", "FAQ")])}'
        f'{fig("/assets/doomsday-last-survivors/promo/screen-6.webp", "Doomsday: Last Survivors shelter layout showing Headquarters, Barricade wall, and surrounding resource buildings")}'
        f'<section id="t6-unlock" class="section-block prose-narrow">'
        f'<h2>Tier 6 (T6) Troops Unlock Checklist</h2>'
        f'<ol>'
        f'<li><strong>Complete Headquarters Level 25:</strong> Requires Barricade Lv 24, Garage Lv 24, and 6.3M Prosperity.</li>'
        f'<li><strong>Upgrade Research Lab to Level 25:</strong> Keep your Research Lab running continuously from HQ 8 onward so military tech never lags behind construction.</li>'
        f'<li><strong>Unlock All Tier 5 (T5) Troops:</strong> The Military Technology tree requires all T5 troop classes unlocked before opening final T6 research branches.</li>'
        f'<li><strong>Focus One T6 Class First:</strong> Max the ATK, DEF, HP, and tactical nodes for your primary troop type (<a href="{BASE}tier-list/">Infantry, Rider, or Ranged</a>) before touching secondary T6 trees.</li>'
        f'</ol>'
        f'</section>'
        f'<section id="rush-tips" class="section-block">'
        f'<h2>How to Level Up Your HQ Fast Without Wasting Speedups</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>Hoard Resource Crates in Bag</h3><p>Never open Food, Wood, Steel, or Oil boxes until you start the upgrade — unpacked resources above your Warehouse cap can be looted during raids.</p></div>'
        f'<div class="info-card"><h3>Stack Alliance Helps &amp; Speed Buffs</h3><p>Wait for full Alliance Help clicks before burning universal speedups, and claim active <a href="{BASE}codes/">December 2026 gift codes</a> for extra speedup packs.</p></div>'
        f'<div class="info-card"><h3>Pre-Build Rotating Barracks</h3><p>HQ 18-25 alternates strictly between Barracks, Garage, and Range alongside Barricade. Queue the next cycle\'s prerequisite building while your current HQ timer runs.</p></div>'
        f'</div>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Complete Doomsday: Last Survivors HQ upgrade requirements (Levels 1-25): prerequisites, Prosperity, 5-queue unlocks, Food/Wood/Steel/Oil costs, and T6 troop unlock guide."
    return shell(f"{BASE}hq-upgrade-requirements/", "Doomsday: Last Survivors HQ Upgrade Requirements (1-25)", desc, main_html, "/assets/doomsday-last-survivors/promo/screen-6.webp", fmt="database", tools=True), faq_items


def build_download_mods(data):
    platforms = data["platforms"]
    patch = data["patch"]
    updated = data["updated"]

    plat_rows = "".join(
        f'<tr><td><strong>{escape(p["platform"])}</strong></td><td>{escape(p["available"])}</td><td>{escape(p["price"])}</td><td>{escape(p["online"])}</td><td>{escape(p["crossplay"])}</td><td>{escape(p["note"])}</td></tr>'
        for p in platforms
    )

    faq_items = [
        (
            "Is there any safe Doomsday: Last Survivors Mod APK with unlimited gems?",
            "No. Doomsday: Last Survivors validates gems, hero fragments, troop counts, and armaments on IGG's live multiplayer servers. Third-party Mod APKs cannot unlock server currency and expose your device to malware and permanent account bans.",
        ),
        (
            "How do I download Doomsday: Last Survivors officially on PC?",
            "You can install it free through Steam (AppID 2439510, tagged Cross-Platform Multiplayer) or download IGG's official Windows-only PC client directly from dls.igg.com. Community reports indicate shelters bound via Settings -> Account sync between mobile and PC.",
        ),
        (
            "Does Doomsday: Last Survivors run natively on Mac or Nintendo Switch?",
            "No. IGG's official PC client is Windows-only, and there is no native macOS Steam build or Nintendo Switch release as of December 2026.",
        ),
        (
            "What is the fastest legal way to get free gems and armaments?",
            "Redeem active monthly gift codes, join an active alliance for daily gift chests and rally rewards, clear daily zombie/Hivemind events, and save speedups for high-milestone alliance events.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>PC Download &amp; Mod Safety</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors PC Download &amp; Mod APK Safety</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Official Access</span><span>Windows PC, Android &amp; iOS</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Direct Answer: Platforms &amp; Mod APKs</p>'
        f'<p><strong>Play free on Windows PC</strong> via {ext(data["official_links"]["steam"], "Steam")} (tagged Cross-Platform Multiplayer) or the {ext(data["official_links"]["site"], "official IGG PC portal")}, or on Android and iOS (community-reported account sync via Settings -&gt; Account). <strong>Do not install third-party "Mod APKs"</strong> — because all currency, heroes, and armaments are verified server-side, modded APK files cannot grant unlimited gems and lead to malware risks or permanent account bans.</p>'
        f'</div>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Platform</th><th>Availability</th><th>Price</th><th>Online Requirement</th><th>Crossplay Status</th><th>Details</th></tr></thead>'
        f'<tbody>{plat_rows}</tbody></table></div>'
        f'{toc_bar([("pc-install", "Official PC Install"), ("mod-risks", "Why Mod APKs Fail"), ("legit-free", "Legal Free Gems & Armaments"), ("faq", "FAQ")])}'
        f'<section id="pc-install" class="section-block">'
        f'<h2>How to Download &amp; Sync on Windows PC (Steam vs IGG Client)</h2>'
        f'<ol class="prose-narrow">'
        f'<li><strong>Steam Option (Recommended for Steam users):</strong> Open the {ext(data["official_links"]["steam"], "Doomsday: Last Survivors Steam page")} (AppID <code>2439510</code>) and click <strong>Play Game</strong> (Free to Play, Windows PC).</li>'
        f'<li><strong>Official IGG Standalone Client:</strong> Visit {ext(data["official_links"]["site"], "dls.igg.com")} and select <strong>Play on PC (Only for Windows)</strong> to install IGG\'s lightweight launcher without needing an Android emulator.</li>'
        f'<li><strong>Cross-Platform Sync:</strong> On your existing mobile device, bind your shelter under <strong>Avatar -> Settings -> Account</strong> to an IGG ID, Google, or Apple login, then sign in with the same linked account on PC.</li>'
        f'</ol>'
        f'{fig("/assets/doomsday-last-survivors/store-ui/steam-store-pc.webp", "Steam Store English page for Doomsday: LS x Dune: Part 3 showing Free Play Game button and MMO, Online PvP, Online Co-op, and Cross-Platform Multiplayer tags", eager=True)}'
        f'</section>'
        f'<section id="mod-risks" class="section-block">'
        f'<h2>Why "Unlimited Gems / Max Armaments" Mod APKs Are Unsafe</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card warn-card"><h3>Server-Side Economy Validation</h3><p>Unlike offline single-player games, Doomsday: Last Survivors stores gems, speedups, hero fragments, and Armaments on IGG\'s servers. Client-side APK edits desync immediately or fake visual numbers only.</p></div>'
        f'<div class="info-card warn-card"><h3>Permanent Account Bans</h3><p>Abnormal client binaries or altered combat packets trigger automated anti-cheat flags, resulting in permanent shelter bans with zero appeal.</p></div>'
        f'<div class="info-card warn-card"><h3>Malware &amp; Account Theft</h3><p>Third-party APK sites frequently repackage popular strategy games with adware, credential stealers, or fake "human verification" loops targeting your IGG and Google logins.</p></div>'
        f'</div>'
        f'</section>'
        f'<section id="legit-free" class="section-block prose-narrow">'
        f'<h2>Best Legal Ways to Earn Free Gems, Heroes &amp; Armaments</h2>'
        f'<ul>'
        f'<li><strong>Redeem official gift codes:</strong> Claim every active community-tracked promo pack on our <a href="{BASE}codes/">Doomsday: Last Survivors Codes page</a> using the official web Exchange Center or in-game Gift Code menu.</li>'
        f'<li><strong>Join a top active alliance early:</strong> Alliance gifts, tech buffs, and daily Hivemind rallies generate more free speedups and gems than solo farming ever can.</li>'
        f'<li><strong>Earn Armaments safely:</strong> Unlock Armaments legitimately through Secret Armory rotations, seasonal collab tracks, and milestone events rather than risky third-party tools.</li>'
        f'<li><strong>Optimize fragment spending:</strong> Follow our <a href="{BASE}tier-list/">Hero Tier List</a> and <a href="{BASE}hq-upgrade-requirements/">HQ 1-25 planner</a> so every free gem and manual goes toward one endgame troop type.</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Download Doomsday: Last Survivors officially on Windows PC (Steam & IGG client), Android, and iOS. Crossplay sync rules and why Mod APKs are unsafe."
    return shell(f"{BASE}download-and-mods/", "Doomsday: Last Survivors PC Download & Mod APK Safety", desc, main_html, "/assets/doomsday-last-survivors/store-ui/steam-store-pc.webp", fmt="platform", tools=False), faq_items


def build_about(data):
    patch = data["patch"]
    updated = data["updated"]
    main_html = (
        f'<main id="main" class="guide-main prose-narrow">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>About</span></div>'
        f'<div class="page-head"><h1>About This Doomsday: Last Survivors Guide</h1>'
        f'<p class="meta-line"><span class="meta-badge">Unofficial Fan Resource</span><span>Megabonk.org · Updated {escape(updated)} · Version {escape(patch)}</span></p></div>'
        f'<section class="section-block">'
        f'<h2>Scope &amp; Independence</h2>'
        f'<p>This Doomsday: Last Survivors section is an independent, unofficial fan guide published by <strong>Megabonk.org</strong>. We are not affiliated with, sponsored by, or endorsed by <strong>IGG SINGAPORE PTE. LTD.</strong> All game names, character portraits, and UI captures belong to their respective rights holders and are used strictly for informational reference.</p>'
        f'</section>'
        f'<section class="section-block">'
        f'<h2>How We Verify Guide Data</h2>'
        f'<ul>'
        f'<li><strong>Official Portals &amp; Storefronts:</strong> Platform availability, crossplay tags, PC download channels, and web Exchange Center mechanics are checked directly against Steam (AppID 2439510) and IGG\'s official website (<code>dls.igg.com</code>).</li>'
        f'<li><strong>Multi-Source Cross-Checking:</strong> Hero troop classifications, talent tree paths, Biochemical Beast formulas, Beast Chips values, and Headquarters 1-25 prerequisites are cross-checked against community databases and active meta trackers for Version {escape(patch)}.</li>'
        f'<li><strong>Transparent Code Tracking:</strong> Gift codes distinguish official published windows from community-tracked deadlines, with scheduled manual review dates rather than guessed timestamps.</li>'
        f'</ul>'
        f'</section>'
        f'<section class="section-block">'
        f'<h2>Covered Guide Modules</h2>'
        f'<p>This hub covers <a href="{BASE}codes/">community-tracked gift codes</a>, a <a href="{BASE}tier-list/">cross-checked Hero Tier List</a>, <a href="{BASE}hero-combinations/">Primary + Assistant squad combinations</a>, <a href="{BASE}beasts/">Biochemical Beasts &amp; Rank 0-5 Chips</a>, <a href="{BASE}hq-upgrade-requirements/">HQ 1-25 &amp; T6 requirements</a>, and <a href="{BASE}download-and-mods/">official PC download &amp; Mod APK safety</a>. To report an expired code or patch change, visit our <a href="{BASE}contact/">Contact page</a>.</p>'
        f'</section>'
        f'</main>'
    )
    return shell(f"{BASE}about/", "About This Doomsday: Last Survivors Guide", "Editorial methodology, Version 1.64.0 data verification, and non-affiliation notice for Megabonk.org's Doomsday: Last Survivors guide hub.", main_html, "/assets/doomsday-last-survivors/promo/hero-dls-800.webp", trust=True)


def build_contact(data):
    email = load_contact_email()
    updated = data["updated"]
    main_html = (
        f'<main id="main" class="guide-main prose-narrow">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Contact</span></div>'
        f'<div class="page-head"><h1>Contact &amp; Corrections for Doomsday: Last Survivors</h1>'
        f'<p class="meta-line"><span class="meta-badge">Editorial Corrections</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<section class="section-block">'
        f'<h2>Report Expired Codes or Patch Changes</h2>'
        f'<p>Send corrections, newly released official gift codes, hero balance updates, or broken page reports to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>. Include the page URL and relevant game version or screenshot detail so we can verify and update the guide promptly.</p>'
        f'</section>'
        f'<section class="section-block">'
        f'<h2>What We Can Help With</h2>'
        f'<ul>'
        f'<li>Flagging expired gift codes or newly announced IGG crossover codes.</li>'
        f'<li>Reporting hero troop-type adjustments, newly added Legendaries, or Biochemical Beast balance updates.</li>'
        f'<li>Noting Headquarters upgrade cost changes, broken tables, or mobile layout issues.</li>'
        f'</ul>'
        f'<p>Please note that Megabonk.org is an unofficial fan site and cannot assist with IGG account recovery, billing refunds, or in-game bans — contact official IGG Customer Support via the in-game Help menu for account issues.</p>'
        f'</section>'
        f'</main>'
    )
    return shell(f"{BASE}contact/", "Contact & Corrections — Doomsday: Last Survivors Guide", "Report expired Doomsday: Last Survivors gift codes, hero updates, or data corrections to Megabonk.org.", main_html, "/assets/doomsday-last-survivors/promo/hero-dls-800.webp", trust=True)


def build_404(data):
    main_html = (
        f'<main id="main" class="guide-main prose-narrow">'
        f'<div class="page-head"><h1>Page Not Found (404)</h1>'
        f'<p class="meta-line"><span class="meta-badge">Doomsday: Last Survivors Hub</span><span>Requested route does not exist</span></p></div>'
        f'<div class="answer-box"><p>The Doomsday: Last Survivors guide page you requested could not be found. Jump directly to one of our active Version {escape(data["patch"])} guides below.</p></div>'
        f'<h2>Active Doomsday: Last Survivors Guides</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3><a href="{BASE}">Doomsday: Last Survivors Hub</a></h3><p>Return to the main tactical overview and latest updates.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}codes/">Tracked Gift Codes</a></h3><p>View community-tracked December 2026 gift codes, status notes, and web Exchange Center steps.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}tier-list/">Hero Tier List</a></h3><p>Filter {len(data["heroes"])} cross-checked heroes across Infantry, Riders, and Ranged.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}hero-combinations/">Best Hero Pairs</a></h3><p>Meta Primary + Assistant duos and talent tree routes.</p></div>'
        f'</div>'
        f'</main>'
    )
    return shell(f"{BASE}404.html", "404 Not Found — Doomsday: Last Survivors Guide", "The requested Doomsday: Last Survivors guide page was not found on Megabonk.org.", main_html, "/assets/doomsday-last-survivors/promo/hero-dls-800.webp", error=True)


def write_preserving_eol(path: Path, text: str):
    raw = path.read_bytes() if path.exists() else b""
    crlf = b"\r\n" in raw
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n") if crlf else norm
    path.write_bytes(out.encode("utf-8"))


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = '<h2 id="doomsday-last-survivors">'
    block = (
        '<h2 id="doomsday-last-survivors">Doomsday: Last Survivors guides and local tools</h2>'
        '<p>Updated 21 Dec 2026. The Doomsday: Last Survivors hero tier filter, squad pairing filter, Biochemical Beasts and HQ tables, and gift code copy buttons run locally in your browser in memory only. '
        'They do not store personal data, write browser storage, transmit form input, or connect to IGG, Steam, Google Play, or Apple accounts. '
        'Ordinary Doomsday: Last Survivors guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to dls.igg.com and Steam open third-party sites governed by their own policies.</p>'
    )
    if anchor in txt:
        txt = re.sub(r'<h2 id="doomsday-last-survivors">.*?</p>', block, txt, flags=re.S)
    else:
        txt = txt.replace("</body>", block + "\n</body>")
    write_preserving_eol(p, txt)


def sync_game_seo(faqs_by_rel, html_by_rel=None, apply_edit=True):
    from game_seo import candidates, edit
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        # Remove any stale leading-slash keys
        for k in [k for k in list(pages_map.keys()) if k.startswith("/doomsday-last-survivors/")]:
            del pages_map[k]
        all_rel = [
            "doomsday-last-survivors/index.html",
            "doomsday-last-survivors/codes/index.html",
            "doomsday-last-survivors/tier-list/index.html",
            "doomsday-last-survivors/hero-combinations/index.html",
            "doomsday-last-survivors/beasts/index.html",
            "doomsday-last-survivors/hq-upgrade-requirements/index.html",
            "doomsday-last-survivors/download-and-mods/index.html",
            "doomsday-last-survivors/about/index.html",
            "doomsday-last-survivors/contact/index.html",
            "doomsday-last-survivors/404.html",
        ]
        for rel in all_rel:
            html = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(candidates(html))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    "Visible FAQ and FAQPage JSON-LD share one source in build_doomsday_last_survivors.py (2026-12-21)."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "No equivalent translated page.",
            }
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith("doomsday-last-survivors/")]:
            fp = ROOT / rel
            raw = fp.read_text(encoding="utf-8")
            updated_html = edit(fp, raw)
            if updated_html != raw:
                write_html(fp, updated_html, encoding="utf-8")


def sync_404_shell():
    """Mirror synced nav and footer from hub index onto 404.html (without aria-current)."""
    hub_html = (ROOT / "doomsday-last-survivors/index.html").read_text(encoding="utf-8")
    err_fp = ROOT / "doomsday-last-survivors/404.html"
    err_html = err_fp.read_text(encoding="utf-8")
    m_dnav = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', hub_html, re.S)
    m_mnav = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', hub_html, re.S)
    m_foot = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, re.S)
    if m_dnav:
        dnav = re.sub(r'\s+aria-current="page"', '', m_dnav.group(0))
        err_html = re.sub(r'<nav class="desktop-nav"[^>]*>.*?</nav>', dnav, err_html, count=1, flags=re.S)
    if m_mnav:
        mnav = re.sub(r'\s+aria-current="page"', '', m_mnav.group(0))
        err_html = re.sub(r'<nav class="mobile-links"[^>]*>.*?</nav>', mnav, err_html, count=1, flags=re.S)
    if m_foot:
        err_html = re.sub(r'<footer class="site-footer"[^>]*>.*?</footer>', m_foot.group(0), err_html, count=1, flags=re.S)
    write_html(err_fp, clean_html(err_html), encoding="utf-8")


def sync_integrations():
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        "doomsday-last-survivors/index.html",
        "doomsday-last-survivors/codes/index.html",
        "doomsday-last-survivors/tier-list/index.html",
        "doomsday-last-survivors/hero-combinations/index.html",
        "doomsday-last-survivors/beasts/index.html",
        "doomsday-last-survivors/hq-upgrade-requirements/index.html",
        "doomsday-last-survivors/download-and-mods/index.html",
    ]
    tool_pages = [
        "doomsday-last-survivors/codes/index.html",
        "doomsday-last-survivors/tier-list/index.html",
        "doomsday-last-survivors/hero-combinations/index.html",
        "doomsday-last-survivors/beasts/index.html",
        "doomsday-last-survivors/hq-upgrade-requirements/index.html",
    ]
    tools_v = asset_hash("assets/doomsday-last-survivors/tools.js")
    for item in obj.get("integrations", []):
        if item.get("id") == "adsense-1":
            orig = item.get("include", [])
            first_idx = next((i for i, x in enumerate(orig) if x.startswith("doomsday-last-survivors/")), None)
            inc = [x for x in orig if not x.startswith("doomsday-last-survivors/")]
            if first_idx is None:
                inc.extend(ordinary_pages)
            else:
                inc[first_idx:first_idx] = ordinary_pages
            item["include"] = inc
    # Add or update exact local tools script integration
    tool_id = "doomsday-last-survivors-tools"
    tool_entry = {
        "id": tool_id,
        "kind": "local-script",
        "enabled": True,
        "authorization": "2026-12-21 DLS-EXEC user-authorized local in-memory filter and safe copy script for Doomsday: Last Survivors guide pages; zero network or storage.",
        "include": tool_pages,
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {"src": f"/assets/doomsday-last-survivors/tools.js?v={tools_v}"},
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    ints = obj.get("integrations", [])
    replaced = False
    for idx, it in enumerate(ints):
        if it.get("id") == tool_id:
            ints[idx] = tool_entry
            replaced = True
            break
    if not replaced:
        ints.append(tool_entry)
    cur_rev = str(obj.get("review_date", ""))
    if not cur_rev or cur_rev < "2026-12-21":
        obj["review_date"] = "2026-12-21"
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_pages_list():
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith("https://megabonk.org/doomsday-last-survivors/")), None)
    lines = [ln for ln in orig_lines if not ln.startswith("https://megabonk.org/doomsday-last-survivors/")]
    new_urls = [
        "https://megabonk.org/doomsday-last-survivors/",
        "https://megabonk.org/doomsday-last-survivors/codes/",
        "https://megabonk.org/doomsday-last-survivors/tier-list/",
        "https://megabonk.org/doomsday-last-survivors/hero-combinations/",
        "https://megabonk.org/doomsday-last-survivors/beasts/",
        "https://megabonk.org/doomsday-last-survivors/hq-upgrade-requirements/",
        "https://megabonk.org/doomsday-last-survivors/download-and-mods/",
        "https://megabonk.org/doomsday-last-survivors/about/",
        "https://megabonk.org/doomsday-last-survivors/contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def sync_discovery(data, codes_state):
    p = ROOT / "data/game-sections.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    entry = {
        "id": "doomsday-last-survivors",
        "name": "Doomsday: Last Survivors",
        "url": "/doomsday-last-survivors/",
        "image": "/assets/game-discovery/doomsday-last-survivors",
        "alt": "Survivors fighting across a desert wasteland in Doomsday: Last Survivors Dune Part 3 crossover artwork",
        "summary": discovery_summary(data, codes_state),
        "credit": "Official Steam store capture © IGG SINGAPORE PTE. LTD.",
        "action": "Codes & tier list",
        "sizes": [320, 480],
        "width": 800,
        "height": 450,
        "source": "https://store.steampowered.com/app/2439510/",
        "host": "Steam · Doomsday: Last Survivors",
        "original_image": "/assets/doomsday-last-survivors/promo/hero-dls-800.webp",
    }
    first_idx = next((i for i, x in enumerate(arr) if x.get("id") == "doomsday-last-survivors"), None)
    arr = [x for x in arr if x.get("id") != "doomsday-last-survivors"]
    if first_idx is None:
        arr.append(entry)
    else:
        arr.insert(first_idx, entry)
    write_preserving_eol(p, json.dumps(arr, indent=2, ensure_ascii=False) + "\n")


def render_all(as_of_dt):
    data = load_data()
    codes_payload = load_codes_data()
    codes_state = filter_codes(codes_payload, as_of_dt)

    home_html, home_faq = build_home(data, codes_state)
    codes_html, codes_faq = build_codes(data, codes_state)
    tier_html, tier_faq = build_tier_list(data)
    combos_html, combos_faq = build_combinations(data)
    beasts_html, beasts_faq = build_beasts(data)
    hq_html, hq_faq = build_hq(data)
    dl_html, dl_faq = build_download_mods(data)
    about_html = build_about(data)
    contact_html = build_contact(data)
    err_html = build_404(data)

    outputs = {
        "doomsday-last-survivors/index.html": home_html,
        "doomsday-last-survivors/codes/index.html": codes_html,
        "doomsday-last-survivors/tier-list/index.html": tier_html,
        "doomsday-last-survivors/hero-combinations/index.html": combos_html,
        "doomsday-last-survivors/beasts/index.html": beasts_html,
        "doomsday-last-survivors/hq-upgrade-requirements/index.html": hq_html,
        "doomsday-last-survivors/download-and-mods/index.html": dl_html,
        "doomsday-last-survivors/about/index.html": about_html,
        "doomsday-last-survivors/contact/index.html": contact_html,
        "doomsday-last-survivors/404.html": err_html,
    }
    faqs = {
        "doomsday-last-survivors/index.html": home_faq,
        "doomsday-last-survivors/codes/index.html": codes_faq,
        "doomsday-last-survivors/tier-list/index.html": tier_faq,
        "doomsday-last-survivors/hero-combinations/index.html": combos_faq,
        "doomsday-last-survivors/beasts/index.html": beasts_faq,
        "doomsday-last-survivors/hq-upgrade-requirements/index.html": hq_faq,
        "doomsday-last-survivors/download-and-mods/index.html": dl_faq,
    }
    return outputs, faqs, codes_state


def main():
    parser = argparse.ArgumentParser(description="Build Doomsday: Last Survivors GAME_HUB on Megabonk.org")
    parser.add_argument("--as-of", default="", help="Override date/ISO timestamp for dual-clock code filtering")
    parser.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data/doomsday-last-survivors-codes.json updated date (CI zero-drift)")
    args = parser.parse_args()

    codes_payload = load_codes_data()
    if args.as_of_updated:
        as_of_dt = parse_as_of(codes_payload["updated"], codes_payload["updated"])
    elif args.as_of:
        as_of_dt = parse_as_of(args.as_of, codes_payload["updated"])
    else:
        as_of_dt = datetime.datetime.now(datetime.timezone.utc)

    outputs, faqs, codes_state = render_all(as_of_dt)

    # Pre-sync game-seo.json from in-memory HTML so write_html()'s internal game_seo.edit sees updated FAQ keys immediately
    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)

    for rel, html in outputs.items():
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    sync_privacy_policy()
    sync_integrations()
    sync_discovery(load_data(), codes_state)
    sync_pages_list()

    # Sync nav, breadcrumbs, related guides, footer, sitemap, pages_list, content-dates
    subprocess.run([sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), "doomsday-last-survivors"], check=True)
    sync_404_shell()
    sync_game_seo(faqs)

    print(f"Built {len(outputs)} Doomsday: Last Survivors pages (active codes={len(codes_state['active'])}, as_of={codes_state['as_of_date']}).")


if __name__ == "__main__":
    main()
