"""Build the Doomsday: Last Survivors game hub, 10 guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Heroes, squad pairings, beasts, chips, equipment, alloy costs, events, Top Commander, VIP, HQ 1-25, platforms:
  data/doomsday-last-survivors-data.json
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


def next_steps_bar(tiles, label="Next tactical steps"):
    items = "".join(
        f'<a href="{escape(href, quote=True)}"><strong>{escape(title)}</strong><span>{escape(sub)}</span></a>'
        for href, title, sub in tiles
    )
    return f'<nav class="next-steps" aria-label="{escape(label, quote=True)}">{items}</nav>'


def json_script(el_id, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" id="{escape(el_id, quote=True)}">{raw}</script>'


CURRENT_PATCH = "1.64.5"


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
        f'<span><span class="brand-title">Doomsday: Last Survivors</span><small>v{escape(CURRENT_PATCH)} Tactical Guides &amp; Meta</small></span></a>'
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
        f"{n_pairs} squad pairs, {n_beasts} Beasts & Chips, Equipment costs, Events, HQ 1-25 & Migration."
    )


def build_home(data, codes_state):
    n_heroes = len(data["heroes"])
    n_pairs = len(data["combinations"])
    n_beasts = len(data["beasts"])
    n_chips = len(data["beast_chips"])
    n_hq = len(data["hq_levels"])
    n_equip = len(data["commander_equipment"])
    n_events = len(data["events"])
    n_active = len(codes_state["active"])
    n_disputed = codes_state.get("disputed_count", 0)
    patch = data["patch"]
    as_of = codes_state["as_of_date"]
    guide_updated = data["updated"]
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
            f"One-click copy for {n_active} community-tracked January 2027 codes"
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

    # Featured 2 + Tactical 8 symmetric 4x2 command deck + 3 Single-Entity Deep Guides showcase
    deep_cards = [
        (
            f"{BASE}felix-build/",
            "/assets/doomsday-last-survivors/icons/heroes/felix.webp",
            "Felix Build (S-Tier Rider)",
            "All 5 skills (3,100 DF + Rapid Duel), verified 33/41 Rider-Skills tree, Chasey/Daryl pairs & ?preset= link.",
            "Open Felix build ->",
        ),
        (
            f"{BASE}sophie-build/",
            "/assets/doomsday-last-survivors/icons/heroes/sophie.webp",
            "Sophie Build (S-Tier Ranged)",
            "900-Rage Giant's Wrath (13,500 DF), Charge AoE loop, 33/41 Ranged-Skills tree & Charon/Julia pairs.",
            "Open Sophie build ->",
        ),
        (
            f"{BASE}antpede-and-bosses/",
            "/assets/doomsday-last-survivors/icons/events/top-commander.webp",
            "Antpede & Alliance Bosses",
            "30-min Seismic Wave Trap cycle, Carbon Steel drops, Hidden Caves, Hivemind Lv 1-7 pts & Titan counters.",
            "Open boss guide ->",
        ),
    ]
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
            f"Version {patch} {tier_labels} rankings with cross-checked troop classes (Infantry, Rider, Ranged, Leader, Overall) and shareable filters.",
            "Filter hero roster ->",
        ),
    ]
    tactical_cards = [
        (
            f"{BASE}hero-combinations/#squad-planner",
            "/assets/doomsday-last-survivors/icons/heroes/felix.webp",
            f"Best Hero Pairs ({n_pairs} Duos)",
            f"Interactive ?preset= Squad & Beast Planner plus {n_pairs} Primary + Assistant marches and Troop x Beast matching.",
            "Launch squad planner ->",
        ),
        (
            f"{BASE}beasts/#beast-calculator",
            "/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-blaze-sabretooth.webp",
            f"Beasts & Chips ({n_beasts} Beasts)",
            f"Interactive CRIT/Combo Trigger & Tier 0-13 Fragment Calculator, {n_beasts} beasts, and {n_chips}-row Chips DB.",
            "Open beast calc ->",
        ),
        (
            f"{BASE}equipment-and-armaments/#alloy-calculator",
            "/assets/doomsday-last-survivors/icons/equipment/vanguard-helmet.webp",
            f"Equipment & Armaments ({n_equip})",
            "Interactive Enhanced Alloy +1 to +20 Calculator (27,850/piece), 18 Helmet grades, Secret Armory & Honing.",
            "Calculate alloy cost ->",
        ),
        (
            f"{BASE}events/#tc-calculator",
            "/assets/doomsday-last-survivors/icons/events/top-commander.webp",
            f"Events & Top Commander ({n_events})",
            "Interactive Top Commander Points Calculator (3M Superstar cap) plus 9 timed challenges & war modes.",
            "Calculate TC points ->",
        ),
        (
            f"{BASE}hq-upgrade-requirements/",
            "/assets/doomsday-last-survivors/promo/screen-6.webp",
            f"HQ Level 1-{n_hq} & T6",
            "Full building prerequisites, Prosperity, 5-queue milestones, resource costs, and T6 troop unlocks.",
            "Plan HQ upgrades ->",
        ),
        (
            f"{BASE}beginners-guide/",
            "/assets/doomsday-last-survivors/icons/heroes/charlie.webp",
            "Beginners, VIP 13 & Farms",
            "First-week checklist, VIP 10-15 daily Legendary fragment thresholds, Alliance rules, Farm Accounts & Z-Virus tips.",
            "Start efficiently ->",
        ),
        (
            f"{BASE}migration/",
            "/assets/doomsday-last-survivors/icons/ui/leader-talents.webp",
            "Server Migration & Visas",
            "In-game 9-rule Immigration checklist, Might visa tiers, 150-day region age rule, warehouse cap, and 30-day cooldown.",
            "Check migration rules ->",
        ),
        (
            f"{BASE}download-and-mods/",
            "/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-tier-13-max.webp",
            "PC Download & Mod Safety",
            "Steam vs Windows PC client vs mobile comparison, iPad/mobile crash fixes, and why Mod APKs are unsafe.",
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

    deep_html = "".join(render_card(c, featured=True) for c in deep_cards)
    featured_html = "".join(render_card(c, featured=True) for c in featured_cards)
    tactical_html = "".join(render_card(c, featured=False) for c in tactical_cards)

    hub_quick_tools = next_steps_bar(
        [
            (f"{BASE}hero-combinations/?preset=felix-chasey#squad-planner", "Squad Planner: Felix + Chasey", "Preload top Rider duo + Water/Fire beasts"),
            (f"{BASE}hero-combinations/?preset=sophie-charon#squad-planner", "Squad Planner: Sophie + Charon", "Preload #1 Ranged carry + Fire CRIT beasts"),
            (f"{BASE}beasts/?bpreset=leg-r5#beast-calculator", "Beast Trigger & T13 Calc", "Att/(Att+600) odds & 1,200 fragment tracker"),
            (f"{BASE}equipment-and-armaments/?apreset=max-20#alloy-calculator", "Alloy +1 to +20 Calc", "Single & 6-piece 27,850 Alloy planner"),
            (f"{BASE}events/?tcpreset=armament-dump#tc-calculator", "Top Commander Calc", "9 timed challenges + 3M Superstar cap"),
        ],
        label="Interactive calculators and preset shortcuts",
    )

    def top_list(troop):
        picks = [h for h in data["heroes"] if h["troop"] == troop][:4]
        deep_slugs = {"felix": f"{BASE}felix-build/", "sophie": f"{BASE}sophie-build/"}
        out = []
        for h in picks:
            slug_esc = escape(h["slug"])
            href = deep_slugs.get(h["slug"], f"{BASE}tier-list/#row-{slug_esc}")
            suffix = " (Build)" if h["slug"] in deep_slugs else ""
            out.append(
                f'<li><a href="{href}">{icon_img(h["icon"])}<span>{escape(h["name"])}{suffix}</span></a>'
                f'<span class="tier-pill tier-{h["tier"].lower()}">{escape(h["tier"])}</span></li>'
            )
        return "".join(out)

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
            "Moving an existing shelter requires Immigration Orders based on your Might, idle queues, zero wounded hospital troops, leaving your alliance, and staying within Warehouse resource caps, followed by a 30-day cooldown; new players can also start fresh in a new region via Settings -> Character Management.",
        ),
    ]

    main_html = (
        f'<main id="main" class="hub-main">'
        f'<section class="dls-horizon">'
        f'<div class="dls-horizon-bg"><img src="/assets/doomsday-last-survivors/promo/hero-dls-1280.webp" width="{hero_w}" height="{hero_h}" loading="eager" alt="Doomsday: Last Survivors Dune Part 3 crossover key artwork showing survivors in a desert wasteland"></div>'
        f'<div class="dls-horizon-inner">'
        f'<div>'
        f'<div class="dls-status-strip"><span class="dls-pill">Unofficial Guide</span><span>PC (Steam / Windows) · Android · iOS · Free</span><span>v{escape(patch)}</span><span class="dls-date">Updated {escape(guide_updated)}</span></div>'
        f'<h1>Doomsday: Last Survivors Guide &amp; Wiki</h1>'
        f'<p class="dls-sub">Community-tracked January 2027 gift codes, {n_heroes}-hero tier list ({escape(tier_labels)}), {n_pairs} squad pairs, {n_beasts} Biochemical Beasts &amp; Chips, Equipment &amp; Armaments costs, Top Commander &amp; War Events, HQ 1-{n_hq}, Beginners/VIP 13, and Migration rules.</p>'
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
        f'<section id="deep-builds" class="section-block" data-hub-entries>'
        f'<h2>Featured Hero Builds, Bosses &amp; Shareable Calculators</h2>'
        f'<div class="dls-meta-band">{deep_html}</div>'
        f'{hub_quick_tools}'
        f'</section>'
        f'<section id="guides" class="section-block">'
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
        f'<li><span class="u-date">{escape(guide_updated)}</span><strong>Version {escape(patch)} Live (31 Dec 2026)</strong> — <em>New Dawn Prologue</em> themed event starts 1/01 (UTC); new Legendary Rider heroes <strong>Daisy Quinn</strong> (&ldquo;Fate Gambler&rdquo;) &amp; <strong>Oliver Grant</strong> (&ldquo;Deep-Earth Explorer&rdquo;) arrive 1/11 (UTC); Doomsday Express adds Quick Raid/Refresh All/Quick Deploy; Metropolis adds Federation Buff scheduling; <em>Russell\'s Salvation</em> upgraded to <em>Gwon Hana\'s Trial</em> (Gwon Hana shards).</li>'
        f'<li><span class="u-date">{escape(guide_updated)}</span><a href="{BASE}codes/">Gift Codes</a> &amp; <a href="{BASE}tier-list/">Hero Roster ({n_heroes})</a> — {codes_update_text} Retired expired <code>DLSWORLDRECORD</code> (31 Dec UTC deadline).</li>'
        f'<li><span class="u-date">2026-12-30</span><a href="{BASE}felix-build/">Felix Build</a> &amp; <a href="{BASE}sophie-build/">Sophie Build</a> — Added dedicated 5-skill, 74-point talent (33/41) &amp; beast deep guides with one-click Squad Planner presets.</li>'
        f'<li><span class="u-date">2026-12-30</span><a href="{BASE}antpede-and-bosses/">Antpede &amp; Alliance Bosses</a> — Added 30-min Seismic Wave Trap rules, Hidden Caves, Hivemind Lv 1-7 Top Commander points &amp; Titan counters.</li>'
        f'<li><span class="u-date">2026-12-30</span><a href="{BASE}hero-combinations/#squad-planner">4 Shareable Calculators</a> — Launched zero-storage URL-shareable Squad Planner, Beast Trigger/T13 Calc, Alloy +1..+20 Calc &amp; Top Commander Calc.</li>'
        f'</ul>'
        f'</section>'
        f'<section id="overview" class="section-block prose-narrow">'
        f'<h2>About Doomsday: Last Survivors</h2>'
        f'<p>Developed and published by IGG SINGAPORE PTE. LTD., <strong>Doomsday: Last Survivors</strong> blends real-time squad tower defense, shelter base-building, and alliance-scale world map strategy. Players specialize in Infantry, Rider, or Ranged marches backed by Biochemical Beasts, Commander Equipment, and Armaments across Windows PC, Android, and iOS. Official downloads and live announcements are hosted on the {ext(data["official_links"]["site"], "official Doomsday: Last Survivors website")} and {ext(data["official_links"]["steam"], "Steam store page")}.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'</div></main>'
    )
    code_desc_part = (
        f"{n_active} tracked codes" + (f" ({n_disputed} disputed)" if n_disputed else "")
        if n_active else "0 active codes on record"
    )
    desc = f"Doomsday: Last Survivors v{patch} guide: {code_desc_part}, {n_heroes}-hero tier list ({tier_labels}), {n_pairs} pairs, {n_beasts} Beasts, Equipment, Events & HQ 1-{n_hq}."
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
                f' (including <strong>{n_disputed} disputed {"code" if n_disputed == 1 else "codes"}</strong> flagged with conflicting tracker status — verify in-game)'
                if n_disputed else ""
            )
            + f'. Use the Copy button below and redeem inside the game or through the {ext(data["official_links"]["exchange"], "official IGG Exchange Center")} with your numeric IGG ID.</p>'
        )
        meta_count_label = f"{n_active} tracked codes{disputed_meta}{review_note}"
        faq_active_answer = (
            f"There are currently {n_active} community-tracked gift codes listed for Version {patch} as of {as_of}"
            + (
                f" ({n_disputed} flagged with conflicting status across trackers — verify in-game)"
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
        f'<div class="page-head"><h1>Doomsday: Last Survivors Codes (January 2027)</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Tracked</span><span>Megabonk.org · Updated {escape(as_of)}</span><span>{escape(meta_count_label)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Community-Tracked Codes Summary</p>'
        f'{answer_html}'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}events/?tcpreset=f2p-hoard#tc-calculator", "Top Commander Calc", "Save free speedups for Phase I-VI"), (f"{BASE}tier-list/?f2p=yes#roster-table", "F2P Hero Tier List", "Best zero-spend heroes to level first"), (f"{BASE}hero-combinations/?preset=felix-chasey#squad-planner", "Squad & Beast Planner", "Plan your main troop march"), (f"{BASE}beginners-guide/", "VIP 13 & Beginners Roadmap", "Where to invest free code gems")], label="Spend your code rewards wisely")}'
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
        f'<p>IGG releases fresh gift codes during major IP collaborations (such as Dune: Part 3 and Fairy Tail), World Championship livestreams, holiday festivals, and major version milestones. Bookmark this page or check the official Discord announcements and the {ext(data["official_links"]["site"], "official Doomsday: Last Survivors portal")} when a new patch drops. Pair your free speedups with our <a href="{BASE}events/">Top Commander hoarding schedule</a>, <a href="{BASE}beginners-guide/">Beginners &amp; VIP 13 guide</a>, and <a href="{BASE}tier-list/">Hero Tier List</a>.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    if n_active > 0:
        disp_str = f"; {n_disputed} disputed" if n_disputed else ""
        desc = f"{n_active} community-tracked Doomsday: Last Survivors codes (Jan 2027, v{patch}{disp_str}). Copy codes and redeem via the IGG web Exchange Center or in-game."
    else:
        desc = f"0 active Doomsday: Last Survivors gift codes on record as of {as_of} (v{patch}). View observed expired codes and official IGG web Exchange Center redeem steps."
    return shell(f"{BASE}codes/", "Doomsday: Last Survivors Codes (Jan 2027) & Redeem Guide", desc, main_html, "/assets/doomsday-last-survivors/store-ui/exchange-center.webp", fmt="codes", tools=True), faq_items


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

    deep_hero_routes = {
        "felix": f"{BASE}felix-build/",
        "sophie": f"{BASE}sophie-build/",
    }
    table_rows = []
    for h in heroes:
        roles_list = h["role"].split("|")
        role_tags = " ".join(f'<span class="tag-chip">{escape(r)}</span>' for r in roles_list)
        rar_cls = "tag-leg" if h["rarity"] == "Legendary" else "tag-elite"
        f2p_tag = ' <span class="tag-chip tag-f2p">F2P</span>' if h["f2p"] else ""
        talents_str = " / ".join(h["talents"])
        build_link = (
            f' <a class="tag-chip tag-leg" href="{deep_hero_routes[h["slug"]]}">Build Guide</a>'
            if h["slug"] in deep_hero_routes else ""
        )
        table_rows.append(
            f'<tr id="row-{escape(h["slug"])}" data-row data-rank="{h["rank"]}" data-name="{escape(h["name"].lower())}" '
            f'data-tier="{escape(h["tier"])}" data-troop="{escape(h["troop"])}" data-rarity="{escape(h["rarity"])}" '
            f'data-role="{escape(h["role"])}" data-f2p="{"yes" if h["f2p"] else "no"}">'
            f'<td><span class="entity-cell">{icon_img(h["icon"])}<span>{escape(h["name"])}{build_link}</span></span></td>'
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
            f"Who are the best S-tier heroes in Doomsday: Last Survivors v{patch}?",
            "Sophie, Charon, Julia, and Ethan headline Ranged squads; Eren Yeager, Felix, Chasey, and Daryl dominate Rider open-field and rally fights; Cassius, Marco & Eri, and Sakura anchor Infantry marches, with Claude Le Blanc leading mixed-troop support.",
        ),
        (
            "Why do some hero troop types here differ from older guides?",
            "Several older articles misclassify heroes across troop tabs. Cross-checked against community hero talent records, Ethan, Louis, and Jack Bronte are Ranged Squad specialists, Rubina and Park Dong-wook are Rider Squad specialists, and Lee Seung-won is a Leader/Support unit.",
        ),
        (
            "Which heroes should F2P players build first?",
            "Start with Charlie (Infantry Garrison/Field), Park Dong-wook and Catherine Calamity (Rider PvE/Field), Peggy and Jaden (Z-Virus Adventure PvE), and Louis (accessible Ranged Legendary). Save all universal Legendary fragments until you commit to one primary late-game troop type.",
        ),
        (
            "Should I invest in gathering heroes like Maxine Wincott, Xia, or Alexander Sokolov?",
            "Level them using free EXP manuals and Elite badges to unlock gathering speed passives, but never spend universal Legendary combat fragments on gathering specialists.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Hero Tier List</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Hero Tier List (v{escape(patch)})</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported Rankings</span><span>Ranked for Open-Field PvP, Rallies &amp; Garrison</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p><strong>v{escape(patch)} Meta Snapshot ({n_heroes} heroes):</strong> Focus universal Legendary fragments on <strong>one troop class</strong> first (Infantry, Rider, or Ranged). Tap any portrait below, jump into our dedicated <a href="{BASE}felix-build/">Felix Build</a> or <a href="{BASE}sophie-build/">Sophie Build</a>, or filter the full {n_heroes}-hero table directly.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}felix-build/", "Felix Build (Rider #1)", "5 skills, 33/41 talents & Chasey pairs"), (f"{BASE}sophie-build/", "Sophie Build (Ranged #1)", "900-Rage Charge loop & Charon pairs"), (f"{BASE}hero-combinations/?preset=felix-chasey#squad-planner", "Launch Squad Planner", "Test any Primary + Assistant + Beast duo"), (f"{BASE}beasts/?bpreset=leg-r5#beast-calculator", "Beast Trigger & T13 Calc", "CRIT/Combo odds & fragment tracker"), (f"{BASE}antpede-and-bosses/", "Antpede & Boss Lineups", "Avoid immunity traps & counter Titans")], label="Hero tier next actions")}'
        f'{tier_grid_html}'
        f'<section id="roster-table" class="section-block" data-filter-root="hero-table">'
        f'<h2>Searchable Hero Tier Database ({n_heroes} Heroes)</h2>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="hero-q">Search Hero or Talent</label><input id="hero-q" type="search" placeholder="e.g. Felix, Chasey, Garrison..." data-filter-search></div>'
        f'<div class="filter-field"><label for="hero-troop">Troop Type</label><select id="hero-troop" data-filter-key="troop"><option value="all">All Troops ({n_heroes})</option><option value="Infantry">Infantry</option><option value="Rider">Rider</option><option value="Ranged">Ranged</option><option value="Leader">Leader (Mixed)</option><option value="Overall">Overall / Gather</option></select></div>'
        f'<div class="filter-field"><label for="hero-tier">Tier</label><select id="hero-tier" data-filter-key="tier"><option value="all">All Tiers</option><option value="S">S Tier</option><option value="A">A Tier</option><option value="B">B Tier</option><option value="C">C Tier</option></select></div>'
        f'<div class="filter-field"><label for="hero-role">Combat Role</label><select id="hero-role" data-filter-key="role"><option value="all">All Roles</option><option value="Field">Open-Field</option><option value="Rally">Rally</option><option value="Garrison">Garrison</option><option value="Support">Support</option><option value="Zombie Hunter">Zombie Hunter</option><option value="Gathering">Gathering</option></select></div>'
        f'<div class="filter-field"><label for="hero-f2p">F2P Friendly</label><select id="hero-f2p" data-filter-key="f2p"><option value="all">All Budgets</option><option value="yes">F2P Accessible Only</option></select></div>'
        f'<div class="filter-field"><label for="hero-sort">Sort By</label><select id="hero-sort" data-sort-select><option value="rank">Meta Rank (Default)</option><option value="name">Name (A-Z)</option></select></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_heroes} of {n_heroes} entries</span><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
        f'<div class="table-wrap"><table id="hero-table" class="data-table"><thead><tr><th>Hero</th><th>Tier</th><th>Troop</th><th>Rarity</th><th>Roles</th><th>Talent Trees</th><th>Best Partner</th><th>Meta Notes</th></tr></thead>'
        f'<tbody>{"".join(table_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="goals" class="section-block">'
        f'<h2>Best Heroes by Goal</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Player Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead><tbody>'
        f'<tr><td><strong>Open-Field PvP</strong></td><td>Felix, Chasey, Eren Yeager, Sophie, Marco &amp; Eri</td><td>High sustained skill cycles and superior trade ratios in multi-march brawls.</td><td>High Legendary fragment cost; requires matching <a href="{BASE}beasts/">Biochemical Beasts</a> and <a href="{BASE}equipment-and-armaments/">Armaments</a>.</td></tr>'
        f'<tr><td><strong>Alliance Rallies</strong></td><td>Julia + Bard, Sakura + Eddie, Eren + Rubina</td><td>Dedicated Siege/Skills scaling cracks fortified Garrison walls fast.</td><td>Rally leader must match 100% of joining alliance troop types.</td></tr>'
        f'<tr><td><strong>Shelter Garrison</strong></td><td>Cassius + Boyd Warden, Ethan + Nova, Victor Blackwood</td><td>Garrison talent mitigation and counterattack multipliers cut hospital losses.</td><td>Pure wall specialists underperform if sent out to open-field skirmishes.</td></tr>'
        f'<tr><td><strong>F2P &amp; Z-Virus PvE</strong></td><td>Charlie, Park Dong-wook, Peggy, Jaden, Louis</td><td>Fast awakening via Elite badges, campaign shards, and accessible early Legendaries.</td><td>Eventually outscaled by newer late-game S-tier wheel/roulette Legendaries; see our <a href="{BASE}beginners-guide/">Beginners &amp; VIP 13 guide</a>.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        f'<section id="corrections" class="section-block prose-narrow">'
        f'<h2>Key Troop-Class Cross-Checks &amp; Roster Notes (v{escape(patch)})</h2>'
        f'<p>Several older English tier lists group heroes under outdated or mismatched troop headings. Before spending universal fragments or crafting <a href="{BASE}equipment-and-armaments/">commander gear</a>, verify each hero\'s Red talent tree: <strong>Ethan</strong>, <strong>Louis</strong>, and <strong>Jack Bronte</strong> lead <em>Ranged Squads</em>; <strong>Rubina</strong>, <strong>Chasey</strong>, <strong>Mai Shiranui</strong>, and <strong>Park Dong-wook</strong> lead <em>Rider Squads</em>; <strong>Lee Seung-won</strong>, <strong>Hank Jannowitz</strong>, <strong>Peter Karelin</strong>, and <strong>Victor Blackwood</strong> sit in the <em>Leader</em> tree; and <strong>Alexander Sokolov</strong>, <strong>Peggy</strong>, <strong>Martin</strong>, and <strong>Xia</strong> use <em>Overall</em>. Note also that legacy hero <strong>Adut</strong> was replaced by <strong>Ammara</strong> (Infantry) and <strong>Edward</strong> by <strong>Gwon Hana</strong> (Infantry) in newer client builds, while early story Ranged hero <strong>Norah</strong> serves mainly as a starter bridge rather than a universal-fragment investment. Once you pick a main class, pair two commanders using our <a href="{BASE}hero-combinations/">Best Hero Combinations guide</a>.</p>'
        f'<p><strong>Version {escape(patch)} upcoming Riders (11 Jan 2027 UTC):</strong> IGG\'s v1.64.5 release notes announce two new Legendary Rider heroes—<strong>Daisy Quinn</strong> (&ldquo;Fate Gambler&rdquo;) and <strong>Oliver Grant</strong> (&ldquo;Deep-Earth Explorer&rdquo;)—scheduled to launch on January 11 (UTC), alongside upgrading <em>Russell\'s Salvation</em> to <em>Gwon Hana\'s Trial</em> (switching Zombie Warrior Helmet and Zombie Commander Vest drops from Captain Russell fragments to Gwon Hana fragments). Both new Riders will be ranked in the 60+ roster once live skill testing completes.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors v{patch} hero tier list ranking {n_heroes} heroes with cross-checked Infantry, Rider, Ranged & Leader classes, roles, talent trees, and F2P filters."
    return shell(f"{BASE}tier-list/", f"Doomsday: Last Survivors Hero Tier List (v{patch})", desc, main_html, "/assets/doomsday-last-survivors/promo/screen-2.webp", fmt="tier", tools=True), faq_items


def build_combinations(data):
    combos = data["combinations"]
    n_combos = len(combos)
    patch = data["patch"]
    updated = data["updated"]
    presets = data["planner_presets"]

    def hero_opts_for(default_slug):
        return "".join(
            f'<option value="{escape(h["slug"], quote=True)}"{" selected" if h["slug"] == default_slug else ""}>{escape(h["name"])} ({escape(h["tier"])} · {escape(h["troop"])})</option>'
            for h in data["heroes"]
        )

    def beast_opts_for(default_slug):
        return "".join(
            f'<option value="{escape(b["slug"], quote=True)}"{" selected" if b["slug"] == default_slug else ""}>{escape(b["name"])} ({escape(b["element"])})</option>'
            for b in data["beasts"]
        )

    primary_opts = hero_opts_for("felix")
    assistant_opts = hero_opts_for("chasey")
    lbeast_opts = beast_opts_for("pluto-jellyfish")
    sbeast_opts = beast_opts_for("blaze-sabretooth")
    preset_btns = "".join(
        f'<button type="button" class="preset-btn" data-sp-preset="{escape(p["id"], quote=True)}" aria-pressed="false">{escape(p["label"])}</button>'
        for p in presets
    )
    planner_payload = {
        "heroes": [
            {"slug": h["slug"], "name": h["name"], "tier": h["tier"], "troop": h["troop"], "talents": h["talents"]}
            for h in data["heroes"]
        ],
        "beasts": [
            {"slug": b["slug"], "name": b["name"], "element": b["element"], "best_troop": b["best_troop"]}
            for b in data["beasts"]
        ],
        "presets": presets,
    }

    deep_links = {"felix": f"{BASE}felix-build/", "sophie": f"{BASE}sophie-build/"}
    cards = []
    for c in combos:
        pw, ph = image_dims(c["primary_icon"])
        aw, ah = image_dims(c["assistant_icon"])
        b_tag = '<span class="tag-chip tag-f2p">F2P</span>' if c["budget"] == "F2P" else '<span class="tag-chip tag-leg">Meta</span>'
        troop_comp = "Mixed / PvE Adventure Squad" if c["troop"] == "Leader" else f'100% {c["troop"]} Troops'
        deep_cta = (
            f' <a href="{deep_links[c["primary_slug"]]}">Full {escape(c["primary"])} Build -&gt;</a>'
            if c["primary_slug"] in deep_links else ""
        )
        planner_href = f'{BASE}hero-combinations/?primary={escape(c["primary_slug"], quote=True)}&amp;assistant={escape(c["assistant_slug"], quote=True)}#squad-planner'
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
            f'<div><strong>Troop Composition</strong>{escape(troop_comp)}</div>'
            f'</div>'
            f'<p style="margin:0;font-size:0.86rem"><a href="{planner_href}">Load this duo in Squad Planner -&gt;</a>{deep_cta}</p>'
            f'</article>'
        )

    faq_items = [
        (
            "Does the Assistant hero's talent tree work in Doomsday: Last Survivors?",
            "No. Only the Primary (Leader) hero's talent tree and equipped Armaments apply to the march. The Assistant contributes only their active and passive skills, so always put your highest-level, properly spec'd commander in the Primary slot.",
        ),
        (
            "What is the best Rider pair in Doomsday: Last Survivors right now?",
            "Felix (Primary) + Chasey or Daryl (Assistant) dominates open-field Rider skirmishes, while Eren Yeager + Rubina excels in high-burst rallies and quick strikes.",
        ),
        (
            "Which Biochemical Beast element matches Infantry, Rider, and Ranged squads?",
            "Infantry frontline marches pair best with Grass (Gaia Deer / Hurricane Draco) or Physical (Undead Bull / Hammer Pangolin); Riders pair best with Water (Pluto Jellyfish) or Fire (Blaze Sabretooth); Ranged DPS marches pair best with Fire (Blaze Sabretooth + Volcano Rhino).",
        ),
        (
            "Should I mix Infantry, Riders, and Ranged in the same march?",
            "No. Mixing troop types dilutes your Primary hero's class-specific Red talent tree, Armament set, and passive bonuses. Run 100% pure Infantry, pure Rider, or pure Ranged troops matching your duo.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Hero Combinations</span></div>'
        f'<div class="page-head"><h1>Best Hero Combinations in Doomsday: Last Survivors</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported</span><span>Interactive Squad Planner + {n_combos} Primary/Assistant Duos</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Core Pairing Rule</p>'
        f'<p>Always place your <strong>highest-level hero with the right Red/Yellow/Blue talent tree in the Primary slot</strong> — the Assistant contributes skills only, not talents or Armaments. Test any custom Primary + Assistant + Beast duo in the shareable planner below, or filter all <strong>{n_combos} meta and F2P pairings</strong>.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}felix-build/", "Felix Build (Rider)", "33/41 talents & Chasey/Daryl pairs"), (f"{BASE}sophie-build/", "Sophie Build (Ranged)", "900-Rage Charge & Charon/Julia pairs"), (f"{BASE}antpede-and-bosses/", "Antpede & Boss Lineups", "Pure DPS squads & Titan counters"), (f"{BASE}beasts/?bpreset=leg-r5#beast-calculator", "Beast Trigger & T13 Calc", "Check Att/(Att+600) & 1,200 shards"), (f"{BASE}equipment-and-armaments/?apreset=max-20#alloy-calculator", "Alloy +1 to +20 Calc", "Plan gear for your Primary hero")], label="Squad building next actions")}'
        f'<section id="squad-planner" class="section-block">'
        f'<div id="squad-planner-app" class="calc-panel loadout">'
        f'<p class="lead-kicker" style="margin:0 0 8px">Interactive Squad &amp; Beast Planner (Zero-Storage Shareable URL)</p>'
        f'<div class="calc-presets" role="group" aria-label="Squad presets">{preset_btns}</div>'
        f'<div class="calc-grid">'
        f'<div class="calc-field"><label for="sp-primary">Primary Hero (Talents &amp; Armaments Active)</label><select id="sp-primary">{primary_opts}</select></div>'
        f'<div class="calc-field"><label for="sp-assistant">Assistant Hero (Skills Only)</label><select id="sp-assistant">{assistant_opts}</select></div>'
        f'<div class="calc-field"><label for="sp-lbeast">Leader Beast (Element Active)</label><select id="sp-lbeast">{lbeast_opts}</select></div>'
        f'<div class="calc-field"><label for="sp-sbeast">Support Beast (Stats &amp; Chips Transfer)</label><select id="sp-sbeast">{sbeast_opts}</select></div>'
        f'<div class="calc-field"><label for="sp-cs">Combat Support Research</label><select id="sp-cs"><option value="1">CS I (30%)</option><option value="2">CS II (40%)</option><option value="3">CS III (50%)</option><option value="4">CS IV (60%)</option><option value="5" selected>CS V (70% Max)</option></select></div>'
        f'</div>'
        f'<div id="sp-summary" class="calc-out-grid" aria-live="polite"></div>'
        f'<ul id="sp-alerts" class="calc-alerts" aria-live="polite"></ul>'
        f'<p id="sp-note" class="calc-note"></p>'
        f'<div class="calc-share-row"><label for="sp-share-url" class="skip">Shareable squad URL</label><input id="sp-share-url" type="text" readonly value="{SITE}{BASE}hero-combinations/?preset=felix-chasey#squad-planner"><button type="button" id="sp-copy-link" class="btn-share">Copy Share Link</button></div>'
        f'</div>'
        f'{json_script("dls-planner-data", planner_payload)}'
        f'</section>'
        f'<section id="pair-directory" class="section-block">'
        f'<h2>All {n_combos} Meta &amp; F2P Hero Pairings</h2>'
        f'<div class="filter-bar" data-loadout-root>'
        f'<div class="filter-field"><label for="pair-troop">Troop Type</label><select id="pair-troop" data-loadout-key="troop"><option value="all">All Troops ({n_combos})</option><option value="Infantry">Infantry</option><option value="Rider">Rider</option><option value="Ranged">Ranged</option><option value="Leader">Leader / PvE</option></select></div>'
        f'<div class="filter-field"><label for="pair-mode">Combat Mode</label><select id="pair-mode" data-loadout-key="mode"><option value="all">All Modes</option><option value="Field">Open-Field</option><option value="Rally">Rally</option><option value="Garrison">Garrison</option></select></div>'
        f'<div class="filter-field"><label for="pair-budget">Budget</label><select id="pair-budget" data-loadout-key="budget"><option value="all">Meta + F2P</option><option value="Meta">Meta Endgame</option><option value="F2P">F2P Starter</option></select></div>'
        f'<div class="filter-field"><label>Controls</label><div class="filter-actions"><button type="button" class="btn-share" data-loadout-share>Copy Filter Link</button><button type="button" class="btn-reset" data-loadout-reset>Reset Filters</button></div></div>'
        f'<div class="filter-meta" style="grid-column:1/-1;margin:0"><span data-loadout-count aria-live="polite">Showing {n_combos} of {n_combos} squad pairings</span></div>'
        f'</div>'
        f'<div class="loadout-grid">{"".join(cards)}</div>'
        f'<p id="loadout-empty" hidden>No pairings match that filter combination. Click Reset Filters to view all {n_combos} duos.</p>'
        f'</section>'
        f'{toc_bar([("squad-planner", "Squad Planner"), ("pair-directory", "All 12 Duos"), ("beast-matrix", "Troop x Beast Matrix"), ("talent-order", "Talent Tree Rules"), ("stage-plan", "Early to Late Plan"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}'
        f'<section id="beast-matrix" class="section-block">'
        f'<h2>Troop Type x Biochemical Beast Element Quick Match</h2>'
        f'<p class="prose-narrow">Matching your commander duo with the right <a href="{BASE}beasts/">Biochemical Beast element</a> (Fire, Water, Grass, or Physical) and <a href="{BASE}equipment-and-armaments/">troop-specific Armaments</a> multiplies field and rally trade efficiency:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Commander Class</th><th>Best Beast Element</th><th>Top Leader + Support Beasts</th><th>Core Combat Scaling</th></tr></thead><tbody>'
        f'<tr><td><strong>Infantry</strong> (Marco &amp; Eri, Cassius, Sakura)</td><td><strong>Grass</strong> or <strong>Physical</strong></td><td>Gaia Deer + Hurricane Draco (Field) / Undead Bull + Hammer Pangolin (Wall/Rally)</td><td>Shielding, Counter retaliation, and neutral-element Garrison stability.</td></tr>'
        f'<tr><td><strong>Rider</strong> (Felix, Chasey, Daryl, Eren)</td><td><strong>Water</strong> or <strong>Fire</strong></td><td>Pluto Jellyfish + General Crab (Combo) / Blaze Sabretooth + Pluto Jellyfish (Burst)</td><td>Multi-hit Combo chains and CRIT burst during rapid flanking skirmishes.</td></tr>'
        f'<tr><td><strong>Ranged</strong> (Sophie, Charon, Julia, Ethan)</td><td><strong>Fire</strong> (or <strong>Water</strong> for Wall)</td><td>Blaze Sabretooth + Volcano Rhino or Kirin (DPS) / Pluto Jellyfish + General Crab (Garrison)</td><td>Maximum CRIT &amp; CRIT DMG scaling behind allied Infantry frontlines.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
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
        f'<div class="info-card"><h3>1. Early Shelter (HQ 1-16)</h3><p>Awaken Elite heroes like <strong>Charlie</strong>, <strong>Peggy</strong>, and <strong>Park Dong-wook</strong> plus free Legendaries like <strong>Catherine Calamity</strong> and <strong>Jaden</strong>. Save every universal Gold fragment rather than half-building five Legendaries.</p></div>'
        f'<div class="info-card"><h3>2. Mid Game (HQ 17-24)</h3><p>Commit to one core troop type and finish your first S-tier Primary + Assistant pair (such as <strong>Felix + Daryl/Chasey</strong> or <strong>Julia + Bard</strong>) alongside your first <a href="{BASE}beasts/">Legendary Biochemical Beast</a> and <a href="{BASE}equipment-and-armaments/">matching Equipment set</a>.</p></div>'
        f'<div class="info-card"><h3>3. Endgame (HQ 25 &amp; T6)</h3><p>Pair maxed T6 troops (<a href="{BASE}hq-upgrade-requirements/">HQ 25 &amp; Research Lab 25</a>) with specialized Field, Rally, and Garrison duos for <a href="{BASE}events/">Archipelago Raid, Pompeii, and Genesis War</a>.</p></div>'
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
    tier_opts = "".join(f'<option value="{i}">Tier {i}</option>' for i in range(14))
    tier_opts_13 = "".join(
        f'<option value="{i}"{" selected" if i == 13 else ""}>Tier {i}</option>' for i in range(14)
    )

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
        f'<p><strong>Blaze Sabretooth</strong> (Fire CRIT), <strong>Pluto Jellyfish</strong> (Water Combo), and <strong>Gaia Deer</strong> (Grass Counter/Shield) lead the v{escape(patch)} meta, while <strong>Undead Bull</strong> and <strong>Hammer Pangolin</strong> anchor neutral Physical rallies and garrisons. Deploy 1 Leader + 1 Support Beast (up to <strong>70% stat &amp; Chip inheritance</strong> via Beast Development Center research) and use the calculator below to plan Tier 13 fragments and CRIT/Combo trigger odds.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}hero-combinations/?preset=felix-chasey#squad-planner", "Rider Water/Fire Planner", "Felix + Pluto Jellyfish / Blaze"), (f"{BASE}hero-combinations/?preset=sophie-charon#squad-planner", "Ranged Fire CRIT Planner", "Sophie + Blaze Sabretooth / Kirin"), (f"{BASE}felix-build/", "Felix Build & Beasts", "Best Water Combo setup for Riders"), (f"{BASE}sophie-build/", "Sophie Build & Beasts", "Best Fire CRIT setup for Ranged"), (f"{BASE}hq-upgrade-requirements/#row-hq-12", "Unlock at HQ 12", "Beast Development Center requirements")], label="Beast build next actions")}'
        f'<section id="beast-calculator" class="section-block">'
        f'<h2>Biochemical Beast Trigger Chance &amp; Tier 0-13 Fragment Calculator</h2>'
        f'<div id="beast-calc-app" class="calc-panel">'
        f'<div class="calc-presets" role="group" aria-label="Beast calculator presets">'
        f'<button type="button" class="preset-btn" data-bc-preset="early-chip" aria-pressed="false">Early Leg (160 Att · T0-&gt;T7)</button>'
        f'<button type="button" class="preset-btn" data-bc-preset="leg-r3" aria-pressed="false">Mid Leg R3 (360 Att · T4-&gt;T10)</button>'
        f'<button type="button" class="preset-btn" data-bc-preset="leg-r5" aria-pressed="false">Endgame R5 (500 Att · T7-&gt;T13)</button>'
        f'<button type="button" class="preset-btn" data-bc-preset="oc-max" aria-pressed="false">Full OC Push (620 Att · T0-&gt;T13)</button>'
        f'</div>'
        f'<div class="calc-grid">'
        f'<div class="calc-field"><label for="bc-att">Special Attribute (Left Arm Att.)</label><input id="bc-att" type="number" min="0" max="5000" value="360"></div>'
        f'<div class="calc-field"><label for="bc-curtier">Current Beast Tier</label><select id="bc-curtier">{tier_opts}</select></div>'
        f'<div class="calc-field"><label for="bc-tgttier">Target Beast Tier</label><select id="bc-tgttier">{tier_opts_13}</select></div>'
        f'<div class="calc-field"><label for="bc-owned">Owned Beast Fragments</label><input id="bc-owned" type="number" min="0" max="5000" value="0"></div>'
        f'</div>'
        f'<div class="calc-out-grid" aria-live="polite">'
        f'<div><span>Trigger Chance (Att / (Att + 600))</span><strong id="bc-out-chance">37.5%</strong></div>'
        f'<div><span>Marginal Gain (+100 Att)</span><strong id="bc-out-marginal">+5.9% (next +100 Att)</strong></div>'
        f'<div><span>Total Fragments Required</span><strong id="bc-out-gross">1,200 Fragments (T0 -&gt; T13)</strong></div>'
        f'<div><span>Remaining Shortage</span><strong id="bc-out-need">1,200 Fragments short</strong></div>'
        f'</div>'
        f'<div class="calc-share-row"><label for="bc-share-url" class="skip">Shareable beast calculator URL</label><input id="bc-share-url" type="text" readonly value="{SITE}{BASE}beasts/?bpreset=leg-r5#beast-calculator"><button type="button" id="bc-copy-link" class="btn-share">Copy Share Link</button></div>'
        f'</div>'
        f'</section>'
        f'<section id="beast-database" class="section-block" data-filter-root="beast-table">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="beast-q">Search Beast or Stat</label><input id="beast-q" type="search" placeholder="e.g. Blaze, CRIT, Combo, Infantry..." data-filter-search></div>'
        f'<div class="filter-field"><label for="beast-el">Element Type</label><select id="beast-el" data-filter-key="element"><option value="all">All 4 Elements ({n_beasts})</option><option value="Fire">Fire (CRIT)</option><option value="Water">Water (Combo)</option><option value="Grass">Grass (Counter)</option><option value="Physical">Physical (Neutral)</option></select></div>'
        f'<div class="filter-field"><label for="beast-rar">Rarity</label><select id="beast-rar" data-filter-key="rarity"><option value="all">Legendary + Epic</option><option value="Legendary">Legendary</option><option value="Epic">Epic (F2P)</option></select></div>'
        f'<div class="filter-field"><label for="beast-tier">Tier</label><select id="beast-tier" data-filter-key="tier"><option value="all">All Tiers</option><option value="S">S Tier</option><option value="A">A Tier</option><option value="B">B Tier</option></select></div>'
        f'<div class="filter-field"><label for="beast-sort">Sort By</label><select id="beast-sort" data-sort-select><option value="rank">Meta Rank (Default)</option><option value="name">Name (A-Z)</option></select></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_beasts} of {n_beasts} entries</span><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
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
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_chips} of {n_chips} entries</span><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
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


def build_equipment_armaments(data):
    equip = data["commander_equipment"]
    alloy = data["equipment_alloy_costs"]
    n_equip = len(equip)
    n_alloy = len(alloy)
    total_alloy = sum(r["step_alloy"] for r in alloy)
    if total_alloy != alloy[-1]["total_alloy"]:
        raise RuntimeError(f"Alloy cumulative mismatch: {total_alloy} vs {alloy[-1]['total_alloy']}")
    patch = data["patch"]
    updated = data["updated"]

    equip_rows = []
    for eq in equip:
        t_cls = "tag-leg" if eq["tier"] in ("Legendary", "Supreme") else ("tag-elite" if eq["tier"] == "Elite" else ("tag-f2p" if eq["tier"] == "Premium" else ""))
        equip_rows.append(
            f'<tr data-row data-rank="{eq["rank"]}" data-tier="{escape(eq["tier"])}">'
            f'<td><span class="entity-cell">{icon_img(eq["icon"])}<span>{escape(eq["name"])}</span></span></td>'
            f'<td><span class="tag-chip {t_cls}">{escape(eq["grade"])}</span></td>'
            f'<td><strong>{escape(eq["hospital"])}</strong></td>'
            f'<td><strong>{escape(eq["ranged_def"])}</strong></td>'
            f'<td>{escape(eq["adv_def"])}</td>'
            f'<td>{escape(eq["cost"])}</td></tr>'
        )
    equip_rows.append(f'<tr data-empty-row hidden><td colspan="6">No Commander Equipment grades match your filter. Click Reset Filters to see all {n_equip} grades.</td></tr>')

    alloy_rows = []
    for al in alloy:
        ph_cls = "tag-f2p" if al["phase"] == "Early" else ("tag-leg" if al["phase"] == "Late" else "")
        alloy_rows.append(
            f'<tr data-row data-level="{al["level"]}" data-phase="{escape(al["phase"])}">'
            f'<td><span class="entity-cell">{icon_img("/assets/doomsday-last-survivors/icons/ui/rss-steel.webp", "elem-icon")}<span>Level +{al["level"]}</span></span></td>'
            f'<td><span class="tag-chip {ph_cls}">{escape(al["phase"])}</span></td>'
            f'<td><strong>{al["step_alloy"]:,}</strong> Enhanced Alloy</td>'
            f'<td><strong>{al["total_alloy"]:,}</strong> Enhanced Alloy</td></tr>'
        )
    alloy_rows.append(f'<tr data-empty-row hidden><td colspan="4">No enhancement levels match your filter. Click Reset Filters to see Levels +1 to +{n_alloy}.</td></tr>')

    faq_items = [
        (
            "How much Enhanced Alloy does it take to reach Squad Equipment +20?",
            f"Upgrading a single piece of Squad Equipment from +1 to +20 requires {total_alloy:,} Enhanced Alloy in total (6,850 Alloy through +10, and 21,000 additional Alloy from +11 to +20).",
        ),
        (
            "Do Armaments work on the Assistant hero in Doomsday: Last Survivors?",
            "No. Armaments only apply to your Primary (Leader) hero and matching troop class. Equipping an Infantry Armament on a Rider march or placing rare Armaments on an Assistant hero grants no combat benefit.",
        ),
        (
            "When should I spend Honing Chips and Armament Trackers?",
            "Hoard Honing Chips and Armament Trackers for Top Commander Phase V or dedicated Honing Challenge events. Spending 10 Armament Trackers awards 440,000 bonus Top Commander points and 30 Honing Chips awards 630,000 bonus points.",
        ),
        (
            "What stats should F2P players prioritize when crafting Equipment and Armaments?",
            "Commit to one main troop class (Infantry, Rider, or Ranged), smelt mismatched pieces, and roll permanent combat stats (Attack, Defense, Health, Lethality, Squad Damage) before niche rally-only or garrison-only bonuses.",
        ),
    ]

    from_opts = "".join(f'<option value="{i}">+{i}</option>' for i in range(20))
    to_opts = "".join(f'<option value="{i}"{" selected" if i == 20 else ""}>+{i}</option>' for i in range(1, 21))
    piece_opts = "".join(f'<option value="{i}">{i} {"Piece" if i == 1 else "Pieces"}</option>' for i in range(1, 7))
    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Equipment &amp; Armaments</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Equipment &amp; Armaments Guide</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported Data</span><span>{n_equip} Helmet Grades · {n_alloy} Alloy Levels ({total_alloy:,} Total)</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Core Gear &amp; Armament Priority</p>'
        f'<p>Focus all <strong>Carbon Steel</strong> (farmed weekly from <a href="{BASE}antpede-and-bosses/">Antpede Hunt</a>), <strong>Enhanced Alloy</strong> ({total_alloy:,} total for +1 to +20 per piece), and <strong>Honing Chips</strong> on <strong>one main troop class</strong> first. Armaments unlock in late shelter progression (around HQ 24), require 30 fragments per crafted piece, and apply strictly to your <strong>Primary (Leader) hero</strong>.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}antpede-and-bosses/", "Farm Carbon Steel (Antpede)", "Weekly 30-min boss drops & Hidden Caves"), (f"{BASE}events/?tcpreset=armament-dump#tc-calculator", "Top Commander Honing Calc", "440k Trackers + 630k Honing bonus"), (f"{BASE}felix-build/", "Felix Rider Gear Focus", "Best Primary hero for Rider sets"), (f"{BASE}sophie-build/", "Sophie Ranged Gear Focus", "Best Primary hero for Ranged sets")], label="Equipment and Armaments next actions")}'
        f'<section id="alloy-calculator" class="section-block">'
        f'<h2>Enhanced Alloy +1 to +20 Budget Calculator (Shareable URL)</h2>'
        f'<div id="alloy-calc-app" class="calc-panel">'
        f'<div class="calc-presets" role="group" aria-label="Alloy presets">'
        f'<button type="button" class="preset-btn" data-ac-preset="early-10" aria-pressed="false">Early +1 to +10 (6,850)</button>'
        f'<button type="button" class="preset-btn" data-ac-preset="push-10-20" aria-pressed="false">Late +10 to +20 (21,000)</button>'
        f'<button type="button" class="preset-btn" data-ac-preset="max-20" aria-pressed="false">1 Piece +1 to +20 (27,850)</button>'
        f'<button type="button" class="preset-btn" data-ac-preset="full-set-20" aria-pressed="false">Full 6-Piece Set +20 (167,100)</button>'
        f'</div>'
        f'<div class="calc-grid">'
        f'<div class="calc-field"><label for="ac-from">Current Level</label><select id="ac-from">{from_opts}</select></div>'
        f'<div class="calc-field"><label for="ac-to">Target Level</label><select id="ac-to">{to_opts}</select></div>'
        f'<div class="calc-field"><label for="ac-pieces">Equipment Pieces</label><select id="ac-pieces">{piece_opts}</select></div>'
        f'<div class="calc-field"><label for="ac-owned">Owned Enhanced Alloy</label><input id="ac-owned" type="number" min="0" max="500000" value="0"></div>'
        f'</div>'
        f'<div class="calc-out-grid" aria-live="polite">'
        f'<div><span>Single-Piece Cost</span><strong id="ac-out-single">27,850 Alloy (+0 -&gt; +20)</strong></div>'
        f'<div><span>Total Selected Pieces</span><strong id="ac-out-total">27,850 Alloy (1 piece)</strong></div>'
        f'<div><span>Net Alloy Shortage</span><strong id="ac-out-need">27,850 Enhanced Alloy short</strong></div>'
        f'</div>'
        f'<div class="calc-share-row"><label for="ac-share-url" class="skip">Shareable alloy calculator URL</label><input id="ac-share-url" type="text" readonly value="{SITE}{BASE}equipment-and-armaments/?apreset=max-20#alloy-calculator"><button type="button" id="ac-copy-link" class="btn-share">Copy Share Link</button></div>'
        f'</div>'
        f'{json_script("dls-alloy-data", alloy)}'
        f'</section>'
        f'<section id="commander-equipment" class="section-block" data-filter-root="equip-table">'
        f'<h2>Commander Equipment Helmet Progression ({n_equip} Grades: Basic to Supreme)</h2>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="eq-q">Search Helmet or Stat</label><input id="eq-q" type="search" placeholder="e.g. Vanguard, 24.0%, Carbon Steel..." data-filter-search></div>'
        f'<div class="filter-field"><label for="eq-tier">Quality Tier</label><select id="eq-tier" data-filter-key="tier"><option value="all">All {n_equip} Grades</option><option value="Basic">Basic (Survivor)</option><option value="Common">Common (Survivor)</option><option value="Premium">Premium (Fighter)</option><option value="Elite">Elite (Mercenary)</option><option value="Legendary">Legendary (Commando)</option><option value="Supreme">Supreme (Vanguard)</option></select></div>'
        f'<div class="filter-field"><label>Controls</label><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_equip} of {n_equip} entries</span></div>'
        f'<div class="table-wrap"><table id="equip-table" class="data-table"><thead><tr><th>Helmet Piece</th><th>Grade</th><th>Hospital Cap</th><th>Ranged Squad DEF</th><th>Adventure DEF</th><th>Upgrade Materials</th></tr></thead>'
        f'<tbody>{"".join(equip_rows)}</tbody></table></div>'
        f'</section>'
        f'{toc_bar([("alloy-calculator", "Alloy Calculator"), ("commander-equipment", "Helmet Grades"), ("alloy-costs", "Alloy Table (+1 to +20)"), ("armaments", "Armaments & Secret Armory"), ("honing", "Honing & Event Timing"), ("faq", "FAQ")])}'
        f'<section id="alloy-costs" class="section-block" data-filter-root="alloy-table">'
        f'<h2>Squad Equipment Enhanced Alloy Upgrade Cost (+1 to +{n_alloy})</h2>'
        f'<p class="prose-narrow">Community-tracked Enhanced Alloy costs scale smoothly from 150 at +1 to 2,800 at +20, totaling <strong>{total_alloy:,} Enhanced Alloy</strong> per piece. Never sink Alloy into placeholder gear with mismatched troop affixes — smelt wrong-class pieces first.</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="al-phase">Upgrade Stage</label><select id="al-phase" data-filter-key="phase"><option value="all">All Levels (+1 to +{n_alloy})</option><option value="Early">Early (+1 to +7)</option><option value="Mid">Mid (+8 to +14)</option><option value="Late">Late (+15 to +20)</option></select></div>'
        f'<div class="filter-field"><label for="al-sort">Sort Order</label><select id="al-sort" data-sort-select><option value="level-asc">Level +1 -> +20</option><option value="level-desc">Level +20 -> +1</option></select></div>'
        f'<div class="filter-field"><label>Controls</label><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_alloy} of {n_alloy} entries</span></div>'
        f'<div class="table-wrap"><table id="alloy-table" class="data-table"><thead><tr><th>Enhancement Level</th><th>Stage</th><th>Cost for Next Level</th><th>Cumulative Total Alloy</th></tr></thead>'
        f'<tbody>{"".join(alloy_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="armaments" class="section-block">'
        f'<h2>Armaments, Secret Armory &amp; Troop Sets</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>30 Fragments &amp; Star Merging</h3><p>Craft Elite or Legendary Armaments from 30 matching fragments in the Secret Armory. Always pick the same troop set from Choice Boxes so you can merge duplicate pieces to higher star ranks faster.</p></div>'
        f'<div class="info-card"><h3>Leader-Only &amp; Strict Troop Match</h3><p>Infantry, Rider, and Ranged sets only activate when equipped on your <strong>Primary hero</strong> leading that exact troop type. Match your Armaments to your <a href="{BASE}hero-combinations/">core hero combinations</a>.</p></div>'
        f'<div class="info-card"><h3>F2P Dismantle Strategy</h3><p>Free-to-play shelters progress fastest by choosing one combat class (for example, Ranged or Infantry) and dismantling off-class Armaments to feed upgrades and milestone Gold pieces.</p></div>'
        f'</div>'
        f'</section>'
        f'<section id="honing" class="section-block">'
        f'<h2>Honing Chips &amp; Top Commander Point Timing</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/events/tc-armament-pro.webp", "elem-icon")} Save Armament Trackers for Phase V</h3><p>Hold your Armament Trackers until <a href="{BASE}events/#top-commander-challenges">Top Commander Phase V</a>: using <strong>10 Armament Trackers</strong> clears the Armament Pro timed challenge for <strong>440,000 bonus points</strong>.</p></div>'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/events/tc-armament-pro-2.webp", "elem-icon")} Save Honing Chips for Phase V &amp; VI</h3><p>Honing rerolls bonus sub-stats on Legendary/Elite Armaments. Prioritize permanent <strong>ATK / DEF / HP / Lethality</strong> lines and spend <strong>30 Honing Chips</strong> during Top Commander Phase V or VI for <strong>630,000 bonus points</strong>.</p></div>'
        f'</div>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors Equipment & Armaments (v{patch}): {n_equip}-grade Helmet table, Enhanced Alloy +1 to +20 ({total_alloy:,} total), Secret Armory & Honing."
    return shell(f"{BASE}equipment-and-armaments/", "Doomsday: Last Survivors Equipment & Armaments Guide", desc, main_html, "/assets/doomsday-last-survivors/icons/equipment/vanguard-helmet.webp", fmt="database", tools=True), faq_items


def build_events(data):
    events = data["events"]
    tc = data["top_commander_challenges"]
    n_events = len(events)
    n_tc = len(tc)
    patch = data["patch"]
    updated = data["updated"]

    ev_rows = []
    for ev in events:
        cat_cls = "tag-warn" if ev["category"] == "Alliance War" else ("tag-leg" if ev["category"] == "Growth" else ("tag-f2p" if ev["category"] == "PvE Boss" else "tag-elite"))
        ev_rows.append(
            f'<tr id="row-{escape(ev["slug"])}" data-row data-rank="{ev["rank"]}" data-name="{escape(ev["name"].lower())}" data-category="{escape(ev["category"])}">'
            f'<td><span class="entity-cell">{icon_img(ev["icon"])}<span>{escape(ev["name"])}</span></span></td>'
            f'<td><span class="tag-chip {cat_cls}">{escape(ev["category"])}</span></td>'
            f'<td>{escape(ev["cadence"])}</td>'
            f'<td>{escape(ev["troop_loss"])}</td>'
            f'<td>{escape(ev["key_rewards"])}</td>'
            f'<td>{escape(ev["hoard_tip"])}</td></tr>'
        )
    ev_rows.append(f'<tr data-empty-row hidden><td colspan="6">No events match your current filter. Click Reset Filters to view all {n_events} modes.</td></tr>')

    tc_rows = []
    for ch in tc:
        tc_rows.append(
            f'<tr data-row data-rank="{ch["rank"]}" data-phase="{escape(ch["phases"])}">'
            f'<td><span class="entity-cell">{icon_img(ch["icon"])}<span>{escape(ch["name"])}</span></span></td>'
            f'<td><strong>Phase {escape(ch["phases"])}</strong></td>'
            f'<td>{escape(ch["requirement"])}</td>'
            f'<td><span class="entity-cell">{icon_img("/assets/doomsday-last-survivors/icons/events/tc-points.webp", "elem-icon")}<strong>{escape(ch["points_label"])}</strong></span></td></tr>'
        )
    tc_rows.append(f'<tr data-empty-row hidden><td colspan="4">No Top Commander challenges match your search. Click Reset Filters to see all {n_tc} challenges.</td></tr>')

    faq_items = [
        (
            "What should I save for Top Commander in Doomsday: Last Survivors?",
            "Hoard building and research speedups (Phase I & VI), Police Station Search Maps and Hero EXP (Phase II), troop training speedups (Phase III), Vehicle Workshop upgrades (Phase IV), and Armament Trackers plus Honing Chips (Phase V & VI). Always trigger big dumps during a Superstar +100% bonus window.",
        ),
        (
            "Do troops permanently die in Recovery of Pompeii or Archipelago Raid?",
            "In Recovery of Pompeii, troops do not permanently die — they only consume healing speedups. In Archipelago Raid (Island Raid), 70% to 85% of dead troops typically return after the event ends depending on seasonal rules.",
        ),
        (
            "How does Alliance League eligibility work?",
            "Alliances need at least 10 active members at Headquarters Level 8 or higher (offline 7+ days excluded) for the R5 Leader or R4 Officers to register. Mission attempts never reset, so R4/R5 should delete low-point missions to refresh them every 10 minutes.",
        ),
        (
            "What is the best hero strategy for Antpede Hunt?",
            "Swap tanky Garrison or wall commanders for pure single-target skill DPS squads and coordinate marches when your alliance activates damage buffs.",
        ),
    ]

    tc_id_map = {
        "Speed Boost": ("speed-boost", "flex", "Phase I Superstar or Phase VI 1x"),
        "Greatest Hunter": ("greatest-hunter", "flex", "Phase IV Superstar or Phase V/VI 1x"),
        "Armament Pro (Honing)": ("armament-pro-2", "never", "Phase V/VI — 1x base only"),
        "Armament Pro (Trackers)": ("armament-pro", "never", "Phase V — 1x base only"),
        "Troop Training": ("troop-training", "always", "Phase III Superstar eligible"),
        "Hero Enhancement": ("hero-enhancement", "always", "Phase II Superstar eligible"),
        "Workshop Specialist": ("workshop-specialist", "always", "Phase IV Superstar eligible"),
        "Effective Cleanup": ("effective-cleanup", "flex", "Phase IV Superstar or Phase V/VI 1x"),
    }
    tc_checks = []
    default_checked = {"speed-boost", "armament-pro", "armament-pro-2"}
    for ch in tc:
        meta = tc_id_map.get(ch["name"])
        if not meta:
            continue
        cid, scope, sup_tag = meta
        chk_attr = " checked" if cid in default_checked else ""
        tc_checks.append(
            f'<label class="tc-check-item"><input type="checkbox" data-tc-id="{cid}" data-tc-pts="{ch["points"]}" data-tc-scope="{scope}"{chk_attr}>'
            f'<span><strong>{escape(ch["name"])}</strong> (Phase {escape(ch["phases"])}) — {ch["points"]:,} pts · <small>{sup_tag}</small></span></label>'
        )

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Events &amp; Top Commander</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Events &amp; Top Commander Guide</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · Community-Reported Data</span><span>{n_events} Core Modes · Interactive Top Commander Calculator</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Event Hoarding &amp; War Strategy</p>'
        f'<p>Never burn speedups, Search Maps, or Honing Chips outside matching event days. Stack your bi-weekly resources for <strong>Top Commander</strong> (paired with <strong>Superstar +100%</strong> windows up to 3,000,000 bonus points), farm weekly Carbon Steel via <a href="{BASE}antpede-and-bosses/">Antpede Hunt &amp; Hiveminds</a>, and stock heal speedups for <strong>Archipelago Raid</strong>, <strong>Recovery of Pompeii</strong>, <strong>Water War</strong>, and <strong>Genesis War</strong>.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}antpede-and-bosses/", "Antpede & Boss Guide", "30-min trap, Hidden Caves & Hivemind pts"), (f"{BASE}equipment-and-armaments/?apreset=max-20#alloy-calculator", "Alloy +1 to +20 Calc", "Spend Carbon Steel & Honing Chips smartly"), (f"{BASE}hero-combinations/?preset=antpede-dps#squad-planner", "Antpede DPS Planner", "Preload pure skill-damage boss squad"), (f"{BASE}codes/", "Active Gift Codes", "Claim free speedups before Phase I/VI"), (f"{BASE}hq-upgrade-requirements/#hq-table-sec", "HQ 1-25 Timers", "Time major HQ builds on Phase I/VI")], label="Events and Top Commander next actions")}'
        f'<section id="tc-calculator" class="section-block">'
        f'<h2>Top Commander Points &amp; Superstar Cap Calculator (Shareable URL)</h2>'
        f'<div id="tc-calc-app" class="calc-panel">'
        f'<div class="calc-presets" role="group" aria-label="Top Commander hoard presets">'
        f'<button type="button" class="preset-btn" data-tc-preset="armament-dump" aria-pressed="false">Phase V/VI Armament + Phase I Speed</button>'
        f'<button type="button" class="preset-btn" data-tc-preset="f2p-hoard" aria-pressed="false">F2P Phase I-IV Superstar Hoard</button>'
        f'<button type="button" class="preset-btn" data-tc-preset="full-hoard" aria-pressed="false">All 8 Challenges (Multi-Phase Sum)</button>'
        f'</div>'
        f'<div class="tc-check-grid">{"".join(tc_checks)}</div>'
        f'<div class="calc-grid">'
        f'<div class="calc-field"><label for="tc-window">Multi-Phase Tasks Completion Window (Speed Boost / Greatest Hunter / Cleanup)</label><select id="tc-window"><option value="early" selected>Phase I or IV Window (Superstar +100% eligible)</option><option value="late">Phase V or VI Window (1x base, no Superstar)</option></select></div>'
        f'</div>'
        f'<label class="tc-super-row"><input id="tc-superstar" type="checkbox" checked> Apply Superstar +100% Bonus Window (Phases I-IV only, capped at +3,000,000 pts)</label>'
        f'<div class="calc-out-grid" aria-live="polite">'
        f'<div><span>Base Timed Challenge Points</span><strong id="tc-out-base">1,970,000 pts (900,000 Phase I-IV eligible)</strong></div>'
        f'<div><span>Superstar +100% Bonus</span><strong id="tc-out-bonus">+900,000 pts (Phase I-IV only, 3M cap)</strong></div>'
        f'<div><span>Projected Multi-Phase Total</span><strong id="tc-out-total">2,870,000 Multi-Phase TC Points</strong></div>'
        f'</div>'
        f'<p id="tc-out-advice" class="calc-note"></p>'
        f'<div class="calc-share-row"><label for="tc-share-url" class="skip">Shareable Top Commander calculator URL</label><input id="tc-share-url" type="text" readonly value="{SITE}{BASE}events/?tcpreset=armament-dump#tc-calculator"><button type="button" id="tc-copy-link" class="btn-share">Copy Share Link</button></div>'
        f'</div>'
        f'</section>'
        f'<section id="events-database" class="section-block" data-filter-root="events-table">'
        f'<h2>Core Events &amp; War Modes Directory ({n_events} Modes)</h2>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="ev-q">Search Event or Mechanic</label><input id="ev-q" type="search" placeholder="e.g. Pompeii, Antpede, Cement, Roulette..." data-filter-search></div>'
        f'<div class="filter-field"><label for="ev-cat">Event Category</label><select id="ev-cat" data-filter-key="category"><option value="all">All {n_events} Modes</option><option value="Growth">Growth &amp; Hoarding</option><option value="Alliance War">Alliance War</option><option value="PvP Skirmish">PvP Skirmish</option><option value="PvE Boss">PvE Boss</option><option value="Alliance">Alliance Mission</option></select></div>'
        f'<div class="filter-field"><label for="ev-sort">Sort By</label><select id="ev-sort" data-sort-select><option value="rank">Priority Order</option><option value="name">Name (A-Z)</option></select></div>'
        f'<div class="filter-field"><label>Controls</label><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_events} of {n_events} entries</span></div>'
        f'<div class="table-wrap"><table id="events-table" class="data-table"><thead><tr><th>Event / Mode</th><th>Type</th><th>Schedule</th><th>Troop Loss Rule</th><th>Primary Rewards</th><th>Winning Strategy</th></tr></thead>'
        f'<tbody>{"".join(ev_rows)}</tbody></table></div>'
        f'</section>'
        f'{toc_bar([("tc-calculator", "TC Points Calculator"), ("events-database", "All 12 Modes"), ("top-commander-challenges", "Top Commander 9 Challenges"), ("war-modes", "Archipelago, Pompeii & Water War"), ("pve-modes", "Antpede & Alliance League"), ("faq", "FAQ")])}'
        f'<section id="top-commander-challenges" class="section-block" data-filter-root="tc-table">'
        f'<h2>Top Commander Time-Limited Challenges ({n_tc} Point Thresholds)</h2>'
        f'<p class="prose-narrow">Top Commander runs on a bi-weekly multi-phase cycle. Save your <a href="{BASE}equipment-and-armaments/#honing">Armament Trackers &amp; Honing Chips</a>, speedups, and hero upgrades until the matching Time-Limited Challenge activates so you double-dip on bonus points:</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="tc-q">Search Challenge or Phase</label><input id="tc-q" type="search" placeholder="e.g. Phase V, 6,000, Honing, Superstar..." data-filter-search></div>'
        f'<div class="filter-field"><label>Controls</label><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_tc} of {n_tc} entries</span></div>'
        f'<div class="table-wrap"><table id="tc-table" class="data-table"><thead><tr><th>Timed Challenge</th><th>Active Phases</th><th>Exact Task Requirement</th><th>Bonus Points</th></tr></thead>'
        f'<tbody>{"".join(tc_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="war-modes" class="section-block">'
        f'<h2>Archipelago Raid, Recovery of Pompeii, Water War &amp; Genesis War</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>Archipelago Raid (Island Raid)</h3><p>Multi-day island battleground fought in timed combat windows. Slay Scavenger and Pirate Zombies for <strong>Cement</strong> to build Alliance Towers, gather safely with fast T1 vehicles, and push hard on final days knowing <strong>70-85% of dead troops</strong> typically return after the raid.</p></div>'
        f'<div class="info-card"><h3>Recovery of Pompeii</h3><p>Fast 1-hour alliance clash with <strong>zero permanent troop deaths</strong>. Keep healing speedups ready, control Helipads and strategic checkpoints, escort Capsules, and reinforce alliance rallies instead of skirmishing solo.</p></div>'
        f'<div class="info-card"><h3>Water War &amp; Genesis War</h3><p>Water War rewards tight group rotations across water choke points rather than single-march trickling. Genesis War is endgame cross-server warfare — align shields between active sessions and fill dedicated rally leaders with 100% matching troop types.</p></div>'
        f'</div>'
        f'</section>'
        f'<section id="pve-modes" class="section-block prose-narrow">'
        f'<h2>Antpede Hunt, All-Star Night &amp; Alliance League Rules</h2>'
        f'<ul>'
        f'<li><strong>Antpede Hunt:</strong> Pure PvE single-target DPS race (immune to Silence and Rage Reduction). See our full <a href="{BASE}antpede-and-bosses/">Antpede Hunt, Hivemind &amp; Alliance Bosses guide</a> for Hidden Caves, Carbon Steel farming, and pure DPS rallies.</li>'
        f'<li><strong>All-Star Night &amp; Great Hunter:</strong> Combine Great Hunter Arrow spending (100 Arrows = 750,000 bonus points in Phases IV-VI) and Splendid Stele milestones with Top Commander days so every gem counts twice.</li>'
        f'<li><strong>Alliance League:</strong> Open to alliances with 10+ active members at HQ Lv 8+ (excluding 7-day offline players). Abandoned quests are not refunded; R4/R5 officers should purge low-score quests every 10 minutes.</li>'
        f'<li><strong>Version {escape(patch)} Seasonal &amp; QoL Updates (31 Dec 2026):</strong> <em>New Dawn Prologue</em> themed event starts 1 January 2027 (UTC); <strong>Doomsday Express</strong> adds <em>Quick Raid</em>, <em>Refresh All</em>, and <em>Quick Deploy</em> buttons; <strong>Metropolis</strong> adds Federation Buff scheduling; and <em>Russell\'s Salvation</em> upgrades to <em>Gwon Hana\'s Trial</em> (dropping Gwon Hana fragments instead of Captain Russell fragments from Zombie Warrior Helmets and Zombie Commander Vests).</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors events guide (v{patch}): {n_events} war & growth modes, {n_tc} Top Commander challenge point totals, Archipelago Raid, Pompeii & Antpede."
    return shell(f"{BASE}events/", "Doomsday: Last Survivors Events & Top Commander Guide", desc, main_html, "/assets/doomsday-last-survivors/icons/events/top-commander.webp", fmt="database", tools=True), faq_items


def build_beginners_guide(data):
    vips = data["vip_milestones"]
    patch = data["patch"]
    updated = data["updated"]

    vip_rows = "".join(
        f'<tr><td><strong>{escape(v["vip"])}</strong></td><td>{escape(v["step_pts"])} pts</td><td><strong>{escape(v["daily_gold_frags"])}</strong></td><td>{escape(v["priority"])}</td></tr>'
        for v in vips
    )

    starter_heroes = [
        ("Charlie", "/assets/doomsday-last-survivors/icons/heroes/charlie.webp", "Elite Infantry", "Best early F2P frontline & shelter wall; awaken via Elite badges only."),
        ("Park Dong-wook", "/assets/doomsday-last-survivors/icons/heroes/park-dong-wook.webp", "Elite Rider", "Fastest early Rider map skirmisher and zombie-hunting stamina saver."),
        ("Peggy", "/assets/doomsday-last-survivors/icons/heroes/peggy.webp", "Elite Overall / PvE", "Top F2P Z-Virus Adventure sustain & daily zombie hunter via free shards."),
        ("Jaden", "/assets/doomsday-last-survivors/icons/heroes/jaden.webp", "Free Legendary PvE", "Farmable in the Memory Trip shop; great early PvE without using Gold shards."),
        ("Alexander Sokolov", "/assets/doomsday-last-survivors/icons/heroes/alexander-sokolov.webp", "Elite Gatherer", "Core early resource node gatherer; pair with Xia or Maxine Wincott."),
        ("Maxine Wincott", "/assets/doomsday-last-survivors/icons/heroes/maxine-wincott.webp", "Legendary Gatherer", "Level with free EXP manuals for gathering passives; zero combat Gold shards."),
    ]
    starter_cards = "".join(
        f'<div class="info-card"><div class="dls-entry-top">{icon_img(ic)}<div><strong>{escape(nm)}</strong><br><span class="tag-chip tag-f2p">{escape(role)}</span></div></div><p style="margin-top:8px">{escape(desc)}</p></div>'
        for nm, ic, role, desc in starter_heroes
    )

    faq_items = [
        (
            "What VIP level should F2P players aim for in Doomsday: Last Survivors?",
            "Push gems toward VIP 11 (2 Legendary Hero Fragments daily) and then straight to VIP 13 (3 Legendary Hero Fragments daily — roughly 90 Gold shards per month). VIP 13 is the daily fragment cap; VIP 12 stays at 2 fragments/day so treat it as a pass-through step.",
        ),
        (
            "Why am I stuck in Memory Trip even with strong heroes?",
            "Unlike Z-Virus Adventure (which relies on hero healing and AoE skills), Memory Trip scales heavily off your total troop count, military research, and troop tier (T3/T4+). Upgrade your HQ, Barracks, and Research Lab rather than swapping heroes.",
        ),
        (
            "How does the Save Norah mini-game work?",
            "Save Norah segments are physics and logic puzzle stages that ignore hero power and troop tiers. Solve the environmental sequence directly; as a combat hero, treat Norah as an early Ranged bridge and save universal Gold fragments for endgame S-tier pairs.",
        ),
        (
            "Do I lose my Alliance Points if I change alliances?",
            "No. Individual Alliance Points earned from Alliance Help, building, and gifts stay with your commander when you leave an alliance and can be spent in your next alliance's store.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Beginners &amp; VIP Guide</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Beginners Guide: F2P, VIP 13 &amp; Alliance</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · F2P Progression Roadmap</span><span>First-Week Order · VIP 10-15 · Farm Accounts</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">First 30 Minutes &amp; Week-One Priority Checklist</p>'
        f'<ol>'
        f'<li><strong>Claim active gift codes immediately:</strong> Redeem every tracked code on our <a href="{BASE}codes/">Codes page</a> for free speedups, gems, and battle manuals.</li>'
        f'<li><strong>Rush Headquarters prerequisites only:</strong> Upgrade only the required buildings for your next <a href="{BASE}hq-upgrade-requirements/">HQ level</a> (rush HQ 10 for 3 queues, HQ 12 for Beasts, HQ 15 for 4 queues, and HQ 20 for 5 queues).</li>'
        f'<li><strong>Join an active Top-10 Alliance on Day 1:</strong> Upgrade your Alliance Center early to maximize free Help clicks, daily Glory Chests, and Hivemind rally gifts.</li>'
        f'<li><strong>Train troops nonstop &amp; gather with Vehicles:</strong> Automobiles/Vehicles carry the highest resource Load on world map nodes while Infantry, Riders, and Ranged handle combat.</li>'
        f'<li><strong>Hoard every Universal Legendary Fragment:</strong> Awaken Elite starters (Charlie, Park Dong-wook, Peggy) and save Gold fragments for one endgame S-tier troop class.</li>'
        f'<li><strong>Spend early gems on VIP 11 and VIP 13:</strong> Reaching VIP 13 unlocks the maximum <strong>3 Legendary Hero Fragments per day</strong> from your Daily VIP Chest.</li>'
        f'<li><strong>Keep resource packs inside your bag:</strong> Only unpack Food, Wood, Steel, and Oil right before starting a build so raiders cannot loot resources above your Warehouse cap.</li>'
        f'</ol>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}tier-list/?f2p=yes#roster-table", "F2P Hero Tier Filter", "Zero-spend heroes to awaken first"), (f"{BASE}hero-combinations/?preset=f2p-rider#squad-planner", "F2P Hivemind Planner", "Catherine + Park stamina-saving duo"), (f"{BASE}antpede-and-bosses/#hivemind", "Hivemind & Antpede Bosses", "Earn Victory Badges & Carbon Steel"), (f"{BASE}hq-upgrade-requirements/?phase=Early#hq-table-sec", "HQ 1-10 Fast Track", "Unlock 3 queues & HQ 12 Beasts")], label="Beginner next steps")}'
        f'{toc_bar([("vip-table", "VIP 10-15 Daily Shards"), ("early-heroes", "Early Heroes to Build vs Skip"), ("alliance-farm", "Alliance Rules & Farm Accounts"), ("pve-modes", "Z-Virus, Memory Trip & Save Norah"), ("faq", "FAQ")])}'
        f'{fig("/assets/doomsday-last-survivors/promo/screen-2.webp", "Doomsday: Last Survivors squad combat battle scene showing survivor heroes fighting zombie waves")}'
        f'<section id="vip-table" class="section-block">'
        f'<h2>VIP 10-15 Points &amp; Daily Legendary Fragment Milestones</h2>'
        f'<p class="prose-narrow">Community progression data highlights <strong>VIP 11</strong> and <strong>VIP 13</strong> as the highest-value long-term gem investments for F2P and low-spend accounts. Once you hit VIP 11, save gems straight through VIP 12 (which remains at 2 fragments/day) to lock in 3 Gold fragments/day at VIP 13:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>VIP Level</th><th>Step Points Needed</th><th>Daily VIP Chest Gold Shards</th><th>F2P Investment Priority</th></tr></thead>'
        f'<tbody>{vip_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="early-heroes" class="section-block">'
        f'<h2>Best Early F2P Heroes to Level (Zero Universal Gold Shards)</h2>'
        f'<p class="prose-narrow">Hero level directly increases your march troop capacity, so focus EXP manuals on a tight core of easy-to-awaken Elite and gathering commanders before committing to late-game <a href="{BASE}tier-list/">S-tier Legendaries</a>:</p>'
        f'<div class="info-grid">{starter_cards}</div>'
        f'</section>'
        f'<section id="alliance-farm" class="section-block">'
        f'<h2>Alliance Mechanics, Contribution Ranks &amp; Farm Accounts</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/ui/leader-talents.webp", "elem-icon")} Alliance Points &amp; Glory Chests</h3><p>Creating an Alliance costs 200 Gems. Assign a Hero Support unit to earn 1,000 Alliance Points per assist (up to <strong>5,000/day</strong>). Donate to Alliance Tech for Daily (<strong>15,000</strong>) and Weekly (<strong>75,000</strong>) rankings, and claim Kill/Shop Gift Rewards before the 300-item cap.</p></div>'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/ui/rss-food.webp", "elem-icon")} Building a Safe Farm Account</h3><p>Under <strong>Settings -&gt; Character Management</strong>, you can create a second shelter in the same Region dedicated to gathering Food, Wood, Steel, and Oil with Maxine, Sokolov, and Xia. Keep its Warehouse low so your main account can transfer resources via Trading Post or controlled raids during peacetime.</p></div>'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/ui/gather-talents.webp", "elem-icon")} Stamina &amp; Event Discipline</h3><p>Spend natural stamina on Hivemind rallies and daily zombies for Battle Manuals and Beast Stims, but hoard stamina potions and speedups for <a href="{BASE}events/">Top Commander and Endless War</a> phases.</p></div>'
        f'</div>'
        f'</section>'
        f'<section id="pve-modes" class="section-block prose-narrow">'
        f'<h2>Z-Virus Adventure, Memory Trip &amp; Save Norah Tips</h2>'
        f'<ul>'
        f'<li><strong>Z-Virus Adventure:</strong> Side-scrolling wave defense where troop count does not apply — hero healing, AoE skills, and crowd control win stages. Run <strong>Peggy or Tom</strong> (sustain), <strong>Jaden or Catherine</strong> (AoE), and <strong>Charlie or Liam</strong> (frontline), or borrow an Alliance Hero Support unit.</li>'
        f'<li><strong>Memory Trip:</strong> Governed by raw military Might and troop tier rather than individual hero tricks. When stuck, push your HQ and Military Research toward T3/T4 troops and buy Jaden fragments strictly from the Memory Trip shop.</li>'
        f'<li><strong>Save Norah Puzzles:</strong> Logic and pin-pull rescue stages unaffected by combat power. Solve the obstacle order directly, and avoid spending universal Legendary fragments on early story heroes.</li>'
        f'<li><strong>When to Migrate:</strong> If your starting region turns inactive or hostile, read our <a href="{BASE}migration/">Server Migration &amp; Immigration Orders guide</a> before using your free starting visas.</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors beginners guide (v{patch}): week-one F2P checklist, VIP 10-15 daily Gold shards, Alliance rules, Farm Accounts & Z-Virus tips."
    return shell(f"{BASE}beginners-guide/", "Doomsday: Last Survivors Beginners Guide: F2P & VIP 13", desc, main_html, "/assets/doomsday-last-survivors/promo/screen-2.webp", fmt="beginner", tools=False), faq_items


def build_migration(data):
    patch = data["patch"]
    updated = data["updated"]

    faq_items = [
        (
            "What happens to my resources when I migrate regions in Doomsday: Last Survivors?",
            "Everything stored inside your Backpack (resource crates, speedups, gems, hero fragments, and items) moves with you safely. Loose Food, Wood, Steel, and Oil exceeding your Warehouse protection capacity must be spent or donated first because carrying excess loose resources blocks immigration.",
        ),
        (
            "How long is the cooldown after migrating to another region?",
            "Per the in-game Immigration rules, after immigrating you must wait 30 days before you can immigrate again, and some ongoing Event Points may be cleared upon transfer.",
        ),
        (
            "Why does my target region block me for Might restrictions?",
            "Younger regions enforce Might caps to protect developing servers. Per the in-game Immigration info panel, target Federations with a history of more than 150 days have no Might restrictions.",
        ),
        (
            "How do I move to a brand-new server without Immigration Orders?",
            "You cannot migrate an existing high-level shelter into a brand-new region under construction. To start in a newly opened server, open Avatar -> Settings -> Character Management and create a fresh commander directly in the newest open region.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <span>Server Migration</span></div>'
        f'<div class="page-head"><h1>Doomsday: Last Survivors Migration &amp; Immigration Orders Guide</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · In-Game Rules Verified</span><span>9-Rule Checklist · Might Visa Tiers · 30-Day Cooldown</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Direct Answer: Change Region vs Start Fresh</p>'
        f'<p>Move an <strong>existing shelter</strong> via World Globe -&gt; target Federation using <strong>Immigration Orders</strong> (meet all 9 rules below). To start on a <strong>brand-new server</strong> free, use <strong>Settings -&gt; Character Management</strong>.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}hq-upgrade-requirements/?phase=Late#hq-table-sec", "Check HQ 18-25 Costs", "Spend loose resources before migrating"), (f"{BASE}events/?tcpreset=f2p-hoard#tc-calculator", "Finish Top Commander First", "Avoid losing active event points"), (f"{BASE}beginners-guide/#alliance-farm", "Farm Accounts & Alliances", "Personal Alliance Points stay safe"), (f"{BASE}download-and-mods/#pc-install", "Bind Account Before Moving", "Sync IGG/Google/Apple safely")], label="Migration preparation shortcuts")}'
        f'<section id="checklist" class="section-block">'
        f'<h2>All 9 In-Game Immigration Requirements (Verified Checklist)</h2>'
        f'<p class="prose-narrow">Every condition listed in the in-game <strong>Migrate -&gt; Info</strong> panel must show green before the <strong>MIGRATE</strong> button unlocks:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>#</th><th>In-Game Requirement</th><th>How to Clear It Fast</th></tr></thead><tbody>'
        f'<tr><td><strong>1</strong></td><td>Enough <strong>Immigration Orders</strong> (scales with your Might)</td><td>Check exact Order cost on the target region\'s Migrate button before buying packs or alliance items.</td></tr>'
        f'<tr><td><strong>2</strong></td><td>All deployment queues are idle</td><td>Recall every gathering, scouting, rally, and map march back to your Shelter.</td></tr>'
        f'<tr><td><strong>3</strong></td><td>Shelter and Squads are not in battle</td><td>Wait until all active skirmishes, rallies, and wall defenses completely finish.</td></tr>'
        f'<tr><td><strong>4</strong></td><td>You are <strong>not in any Alliance</strong></td><td>Transfer leadership if you are R5, then leave your current Alliance completely (your personal Alliance Points stay safe).</td></tr>'
        f'<tr><td><strong>5</strong></td><td>Loose resources do not exceed <strong>Warehouse protection capacity</strong></td><td>Spend excess unpacked Food/Wood/Steel/Oil on buildings, research, or troop training — items in your Backpack stay 100% safe.</td></tr>'
        f'<tr><td><strong>6</strong></td><td><strong>Zero wounded units</strong> in Hospital &amp; no dead Squads pending return</td><td>Heal every wounded troop in your Hospital and wait for event dead-troop returns (e.g., <a href="{BASE}events/">Archipelago Raid</a>) to finish first.</td></tr>'
        f'<tr><td><strong>7</strong></td><td><strong>30-day immigration cooldown</strong> clear</td><td>After any successful migration, you must wait 30 full days before immigrating again.</td></tr>'
        f'<tr><td><strong>8</strong></td><td>Target Federation Might &amp; age rules met</td><td>Regions with a <strong>Federation History &gt; 150 days</strong> have no Might restrictions; younger regions enforce regional Might caps and must be open.</td></tr>'
        f'<tr><td><strong>9</strong></td><td>Ongoing Event Points acceptance</td><td>Claim finished milestones first — some active Event Points clear upon transfer, and the client restarts automatically.</td></tr>'
        f'</tbody></table></div>'
        f'{fig("/assets/doomsday-last-survivors/frames/migrate-rules-info.webp", "In-game Doomsday: Last Survivors Immigration Info dialog listing all 9 mandatory requirements and the Migrate button", eager=True)}'
        f'</section>'
        f'{toc_bar([("how-to-migrate", "Step-by-Step Guide"), ("visa-tiers", "Immigration Orders by Might"), ("mistakes", "Resource & Cooldown Pitfalls"), ("faq", "FAQ")])}'
        f'<section id="how-to-migrate" class="section-block">'
        f'<h2>How to Change Regions Step by Step</h2>'
        f'<ol class="prose-narrow">'
        f'<li>Zoom all the way out on the Region Map until the <strong>Globe / Region List</strong> icon appears in the bottom-right corner.</li>'
        f'<li>Browse available Federations and check <strong>Federation History</strong> (days open), <strong>Battle Status</strong> (must be None), <strong>Construction Status</strong> (Open), and <strong>Immigrant Status</strong> (Requirements met).</li>'
        f'<li>Select your destination Warzone (or <strong>Random Region</strong>) to inspect the exact Immigration Orders cost for your account Might.</li>'
        f'<li>Confirm all 9 checklist items above, tap <strong>MIGRATE</strong>, and wait for the game to restart automatically.</li>'
        f'<li>After landing on the outer border of your new region, join your target alliance and use a standard Relocator to jump into alliance territory.</li>'
        f'</ol>'
        f'{fig("/assets/doomsday-last-survivors/frames/migrate-region-select.webp", "In-game Doomsday: Last Survivors Migrate screen showing Federation History, Battle and Construction Status, and six Warzone destinations")}'
        f'</section>'
        f'<section id="visa-tiers" class="section-block">'
        f'<h2>Immigration Orders Cost by Might &amp; Where to Get Visas</h2>'
        f'<p class="prose-narrow">New shelters typically start with a small starter supply of Immigration Orders (commonly 3 in inventory). Additional Orders come from Alliance Shop replenishment, special events, or the Unobstructed Access shop bundle. Because IGG adjusts server brackets dynamically by region age and power rankings, treat the table below as a community reference and always verify your live number on the in-game Migrate button:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Account Might Bracket (Community Reference)</th><th>Typical Immigration Orders</th><th>Planning Advice</th></tr></thead><tbody>'
        f'<tr><td><strong>Under 10M Might</strong> (Early Shelter)</td><td>1 Order</td><td>Ideal window to migrate cheaply using free starter Orders before pushing <a href="{BASE}hq-upgrade-requirements/">HQ 20-25</a>.</td></tr>'
        f'<tr><td><strong>10M – 20M Might</strong></td><td>~2 Orders</td><td>Finish current Top Commander milestones first so Event Points are not wasted.</td></tr>'
        f'<tr><td><strong>20M – 50M Might</strong></td><td>3 – 5 Orders</td><td>Check Alliance Shop stock weekly in advance so you do not have to buy cash bundles last-minute.</td></tr>'
        f'<tr><td><strong>50M – 100M+ Might</strong></td><td>6 – 20+ Orders</td><td>Verify target Federation History (&gt;150 days removes Might caps) and coordinate with destination R5/R4 leadership first.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        f'<section id="mistakes" class="section-block prose-narrow">'
        f'<h2>Common Migration Mistakes to Avoid</h2>'
        f'<ul>'
        f'<li><strong>Opening resource boxes before moving:</strong> Unpacked resources above your Warehouse cap block migration or get discarded. Keep all Food/Wood/Steel/Oil crates sealed in your Backpack until after you arrive.</li>'
        f'<li><strong>Leaving wounded troops in the Hospital:</strong> Even a single wounded unit or pending post-war dead squad return blocks the Migrate button.</li>'
        f'<li><strong>Migrating mid-event:</strong> Certain competitive events (such as Arena of Doom or Top Commander) clear active points or apply temporary entry lockouts after moving. Check our <a href="{BASE}events/">Events guide</a> and move right after rewards mail out.</li>'
        f'<li><strong>Switching devices at the same time:</strong> Bind your account via <strong>Settings -&gt; Account</strong> first; see our <a href="{BASE}download-and-mods/">PC &amp; Platform Sync guide</a>.</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors migration guide (v{patch}): 9 in-game Immigration rules, Orders by Might, Warehouse cap, 150-day region rule & 30-day cooldown."
    return shell(f"{BASE}migration/", "Doomsday: Last Survivors Migration & Immigration Guide", desc, main_html, "/assets/doomsday-last-survivors/frames/migrate-rules-info.webp", fmt="other", tools=False), faq_items


def build_hq(data):
    levels = data["hq_levels"]
    n_lvl = len(levels)
    patch = data["patch"]
    updated = data["updated"]

    rows = []
    for lv in levels:
        ph_cls = "tag-f2p" if lv["phase"] == "Early" else ("tag-leg" if lv["phase"] == "Late" else "")
        hq_ic = "/assets/doomsday-last-survivors/icons/ui/rss-wood.webp" if lv["phase"] == "Early" else ("/assets/doomsday-last-survivors/icons/ui/rss-steel.webp" if lv["phase"] == "Mid" else "/assets/doomsday-last-survivors/icons/equipment/vanguard-helmet.webp")
        rows.append(
            f'<tr id="row-hq-{lv["level"]}" data-row data-level="{lv["level"]}" data-cap="{lv["cap"]}" '
            f'data-phase="{escape(lv["phase"])}" data-queues="{lv["queues"]}">'
            f'<td><span class="entity-cell">{icon_img(hq_ic, "elem-icon")}<strong>HQ Lv {lv["level"]}</strong></span></td>'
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
        f'{next_steps_bar([(f"{BASE}beasts/?bpreset=early-chip#beast-calculator", "HQ 12 Beast Calculator", "Plan Beast Chips & Tier 13 shards"), (f"{BASE}equipment-and-armaments/?apreset=early-10#alloy-calculator", "HQ 24 Armaments & Alloy", "Budget +1 to +20 Enhanced Alloy"), (f"{BASE}events/?tcpreset=f2p-hoard#tc-calculator", "Time HQ on Top Commander", "Double-dip speedups in Phase I & VI"), (f"{BASE}migration/", "Migrate Before HQ 20+", "Keep Might low for 1-Order moves")], label="HQ progression next steps")}'
        f'<section id="hq-table-sec" class="section-block" data-filter-root="hq-table">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="hq-q">Search Building or Resource</label><input id="hq-q" type="search" placeholder="e.g. Research Lab, Garage, Oil..." data-filter-search></div>'
        f'<div class="filter-field"><label for="hq-phase">Progression Phase</label><select id="hq-phase" data-filter-key="phase"><option value="all">All Levels (1-25)</option><option value="Early">Early (HQ 1-10)</option><option value="Mid">Mid (HQ 11-17)</option><option value="Late">Late (HQ 18-25)</option></select></div>'
        f'<div class="filter-field"><label for="hq-qcnt">Deployment Queues</label><select id="hq-qcnt" data-filter-key="queues"><option value="all">Any Queue Count</option><option value="2">2 Queues (HQ 5-9)</option><option value="3">3 Queues (HQ 10-14)</option><option value="4">4 Queues (HQ 15-19)</option><option value="5">5 Queues (HQ 20-25)</option></select></div>'
        f'<div class="filter-field"><label for="hq-sort">Sort Order</label><select id="hq-sort" data-sort-select><option value="level-asc">Level 1 -> 25 (Default)</option><option value="level-desc">Level 25 -> 1</option><option value="cap-desc">Highest Unit Capacity</option></select></div>'
        f'</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {n_lvl} of {n_lvl} entries</span><div class="filter-actions"><button type="button" class="btn-share" data-filter-share>Copy Filter Link</button><button type="button" class="btn-reset" data-filter-reset>Reset Filters</button></div></div>'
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
        f'<div class="info-card"><h3>Hoard Resource Crates in Bag</h3><p>Never open Food, Wood, Steel, or Oil boxes until you start the upgrade — unpacked resources above your Warehouse cap can be looted during raids or block <a href="{BASE}migration/">server migration</a>.</p></div>'
        f'<div class="info-card"><h3>Stack Alliance Helps &amp; Speed Buffs</h3><p>Wait for full Alliance Help clicks before burning universal speedups, and pair big finishes with <a href="{BASE}events/">Top Commander</a> and <a href="{BASE}codes/">January 2027 gift codes</a>.</p></div>'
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
            "Why does Doomsday: Last Survivors keep crashing on iPad or mobile?",
            "Repeated crashes on iPad and older phones are usually caused by low RAM during large alliance wars, under 4 GB of free storage, or corrupted patch caches. Lower graphics and frame rate in Settings, close background apps, free up storage, and confirm your account is bound before reinstalling.",
        ),
        (
            "Does Doomsday: Last Survivors run natively on Mac or Nintendo Switch?",
            "No. IGG's official PC client is Windows-only, and there is no native macOS Steam build or Nintendo Switch release as of January 2027.",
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
        f'{next_steps_bar([(f"{BASE}codes/", "Legal Free Gift Codes", "Claim gems & speedups safely"), (f"{BASE}beginners-guide/", "F2P VIP 13 Roadmap", "3 Gold shards/day without mods"), (f"{BASE}tier-list/?f2p=yes#roster-table", "Best F2P Heroes", "Filter accessible commanders"), (f"{BASE}hero-combinations/?preset=f2p-rider#squad-planner", "F2P Squad Planner", "Build a zero-spend march")], label="Official download next steps")}'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Platform</th><th>Availability</th><th>Price</th><th>Online Requirement</th><th>Crossplay Status</th><th>Details</th></tr></thead>'
        f'<tbody>{plat_rows}</tbody></table></div>'
        f'{toc_bar([("pc-install", "Official PC Install"), ("mod-risks", "Why Mod APKs Fail"), ("troubleshooting", "iPad, Mobile & PC Crash Fixes"), ("legit-free", "Legal Free Gems & Armaments"), ("faq", "FAQ")])}'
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
        f'<section id="troubleshooting" class="section-block prose-narrow">'
        f'<h2>How to Fix Crashing on iPad, Android &amp; Windows PC</h2>'
        f'<ol>'
        f'<li><strong>Lower Graphics &amp; Frame Rate Before Large Wars:</strong> Open in-game <strong>Settings -&gt; General/Graphics</strong> and drop quality to Low/Medium before entering Archipelago Raid or crowded world map rallies — iPads with 3-4 GB RAM crash most often during multi-march map zoom.</li>'
        f'<li><strong>Free Up at Least 4 GB of Device Storage:</strong> Patch expansions unpack additional assets on launch; low free storage on iPadOS and Android causes startup freezes or sudden exits to home screen.</li>'
        f'<li><strong>Force-Close Background Apps &amp; Disable Low Power Mode:</strong> Restart your iPad/phone to clear cached memory, then relaunch without heavy browser tabs or screen recorders running.</li>'
        f'<li><strong>Verify Account Bind Before Clearing Cache / Reinstalling:</strong> Confirm your shelter is linked under <strong>Avatar -&gt; Settings -&gt; Account</strong>, then clear app cache (Android) or offload and reinstall (iPadOS/iOS). On Steam PC, right-click the game -&gt; <strong>Properties -&gt; Installed Files -&gt; Verify integrity of game files</strong>.</li>'
        f'</ol>'
        f'</section>'
        f'<section id="legit-free" class="section-block prose-narrow">'
        f'<h2>Best Legal Ways to Earn Free Gems, Heroes &amp; Armaments</h2>'
        f'<ul>'
        f'<li><strong>Redeem official gift codes:</strong> Claim every active community-tracked promo pack on our <a href="{BASE}codes/">Doomsday: Last Survivors Codes page</a> using the official web Exchange Center or in-game Gift Code menu.</li>'
        f'<li><strong>Push VIP 13 &amp; Active Alliance Gifts:</strong> Follow our <a href="{BASE}beginners-guide/">Beginners &amp; VIP 13 guide</a> to unlock 3 daily Legendary fragments and steady Alliance Glory Chests.</li>'
        f'<li><strong>Earn Armaments safely:</strong> Unlock Armaments legitimately through Secret Armory rotations and <a href="{BASE}events/">Top Commander</a> milestones rather than risky third-party tools.</li>'
        f'<li><strong>Optimize fragment spending:</strong> Follow our <a href="{BASE}tier-list/">Hero Tier List</a> and <a href="{BASE}equipment-and-armaments/">Equipment &amp; Armaments guide</a> so every free resource goes toward one endgame troop type.</li>'
        f'</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Download Doomsday: Last Survivors officially on Windows PC (Steam & IGG client), Android, and iOS. Crossplay sync rules and why Mod APKs are unsafe."
    return shell(f"{BASE}download-and-mods/", "Doomsday: Last Survivors PC Download & Mod APK Safety", desc, main_html, "/assets/doomsday-last-survivors/store-ui/steam-store-pc.webp", fmt="platform", tools=False), faq_items


def build_hero_guide(data, slug):
    hg = data["hero_guides"][slug]
    patch = data["patch"]
    updated = data["updated"]
    troop = hg["troop"]
    preset_id = hg["preset_id"]

    if slug == "felix":
        hero_shot = (
            "/assets/doomsday-last-survivors/frames/felix-portrait.webp",
            "Felix Black Hurricane official hero artwork with his racing helmet and armored vehicle in Doomsday: Last Survivors",
        )
        secondary_shot = (
            "/assets/doomsday-last-survivors/icons/beasts/biochemical-beast-type-advantage.webp",
            "Biochemical Beast elemental advantage chart illustrating Fire beats Grass, Grass beats Water, and Water beats Fire",
        )
        next_tiles = [
            (f"{BASE}hero-combinations/?preset=felix-chasey#squad-planner", "Load Felix + Chasey Planner", "Customize Assistant, Beasts & CS V"),
            (f"{BASE}tier-list/?troop=Rider#roster-table", "All Rider Heroes Tier List", "Compare Chasey, Daryl, Elena & Eren"),
            (f"{BASE}beasts/?element=Water#beast-database", "Water & Fire Beast Calc", "Pluto Jellyfish Combo & T13 shards"),
            (f"{BASE}equipment-and-armaments/?apreset=max-20#alloy-calculator", "Rider Gear Alloy Calc", "Plan +1 to +20 Enhanced Alloy budget"),
            (f"{BASE}sophie-build/", "Sophie Build (Ranged #1)", "Compare top backline Ranged carry"),
        ]
        faq_items = [
            (
                "What is the best talent tree build for Felix in Doomsday: Last Survivors?",
                "Allocate 33 points into the Rider Squad (Red) tree and 41 points into the Skills (Blue) tree, leaving General (Yellow) at 0. That verified 33/41 split maximizes Rider ATK/Speed while keeping Accelerate and Overtake cycling nonstop.",
            ),
            (
                "Who is the best Assistant hero to pair with Felix?",
                "Chasey is Felix's premier open-field Rider partner, while Daryl excels in prolonged brawls and Elena boosts flanking speed. Always keep Felix in the Primary slot so his 33/41 Rider-Skills tree and Rider Armaments apply.",
            ),
            (
                "Which Biochemical Beasts work best with Felix?",
                "Pair Pluto Jellyfish (Leader, Water Combo) with Blaze Sabretooth or General Crab (Support) once Combat Support V reaches 70% inheritance. Budget accounts can run Ash Sabretooth + Mimic Jellyfish while collecting Legendary fragments.",
            ),
            (
                "What skill upgrade order should I use for Felix?",
                "Lock Skill 1 (Accelerate and Overtake) to level 5 first (5/1/1/1), then max Skill 2 (Steady Airflow for -44% Counter DMG taken) before finishing Champion Declaration, Pit Stop, and his Rapid Duel awakening.",
            ),
        ]
        page_title = "Felix Build Guide: Skills, Talents & Pairs (DLS v1.64)"
        page_desc = f"Doomsday: Last Survivors Felix build (v{patch}): 5 max skill stats, 33/41 Rider-Skills talent split, Chasey/Daryl pairs, beasts & Squad Planner preset."
        og_img = "/assets/doomsday-last-survivors/frames/felix-portrait.webp"
        beast_elem_param = "Water"
    else:
        hero_shot = (
            "/assets/doomsday-last-survivors/promo/screen-3.webp",
            "Doomsday: Last Survivors general defensive combat scene showing shelter turrets and survivor defenders firing on a boss",
        )
        secondary_shot = (
            "/assets/doomsday-last-survivors/icons/beasts/biochemical-beasts-blaze-sabretooth.webp",
            "Blaze Sabretooth Fire Legendary Biochemical Beast paired with Sophie for maximum CRIT and CRIT DMG scaling",
        )
        next_tiles = [
            (f"{BASE}hero-combinations/?preset=sophie-charon#squad-planner", "Load Sophie + Charon Planner", "Customize Assistant, Fire Beasts & CS V"),
            (f"{BASE}tier-list/?troop=Ranged#roster-table", "All Ranged Heroes Tier List", "Compare Charon, Julia, Ethan & Nova"),
            (f"{BASE}beasts/?element=Fire#beast-database", "Fire Beast & CRIT Calc", "Blaze Sabretooth odds & 1,200 shards"),
            (f"{BASE}antpede-and-bosses/", "Antpede Boss DPS Lineup", "Run Sophie + Julia for weekly Carbon Steel"),
            (f"{BASE}felix-build/", "Felix Build (Rider #1)", "Compare top open-field Rider carry"),
        ]
        faq_items = [
            (
                "Why does Sophie cycle skills faster than most Ranged heroes?",
                "Sophie's active Rage skill Giant's Wrath costs only 900 Rage instead of the standard 1,000, allowing a 41-point Skills talent tree to generate and consume Charge stacks far faster in open-field fights.",
            ),
            (
                "Should Sophie lead Alliance Rallies or stay in Open-Field?",
                "Sophie performs strongest in Open-Field skirmishes because Skill 2 (Shoulder Ride: +20% Speed, +32% Ranged ATK) applies only when not rallying. In Antpede rallies, her value comes from her 900-Rage Giant's Wrath (+20% enemy Skill DMG taken) and Charge AoE cycle rather than Skill 2; for PvP Ranged rallies against Garrison walls, use Julia + Bard.",
            ),
            (
                f"Who is the best partner for Sophie in v{patch}?",
                "Charon delivers the highest open-field Ranged damage ceiling alongside Sophie's +20% enemy Skill DMG debuff, while Julia dominates Antpede boss DPS and Nova adds survivability against enemy Rider flankers.",
            ),
            (
                "What is the best Biochemical Beast pair for Sophie?",
                "Run Blaze Sabretooth (Leader) with Kirin or Volcano Rhino (Support) using pure Fire CRIT and CRIT DMG Chips, backed by Combat Support V (70% Support stat inheritance).",
            ),
        ]
        page_title = "Sophie Build Guide: Skills, Talents & Pairs (DLS v1.64)"
        page_desc = f"Doomsday: Last Survivors Sophie build (v{patch}): 900-Rage Giant's Wrath & Charge loop, 33/41 Ranged-Skills talents, Charon/Julia pairs & Fire beasts."
        og_img = "/assets/doomsday-last-survivors/promo/screen-3.webp"
        beast_elem_param = "Fire"

    hw, hh = image_dims(hg["icon"])
    talent_cards = "".join(
        f'<div class="info-card"><div class="dls-entry-top">{icon_img(t["icon"], "elem-icon")}<div><strong>{escape(t["tree"])}</strong><br><span class="tag-chip tag-leg">{escape(t["points"])} pts</span></div></div><p style="margin-top:8px">{escape(t["focus"])}</p></div>'
        for t in hg["talent_split"]
    )
    skill_rows = "".join(
        f'<tr><td><strong>{escape(s["slot"])}</strong></td><td><strong>{escape(s["name"])}</strong></td><td>{escape(s["unlock"])}</td><td>{escape(s["max_effect"])}</td><td><span class="tag-chip tag-f2p">{escape(s["priority"])}</span></td></tr>'
        for s in hg["skills"]
    )
    pair_cards = []
    for pr in hg["pairs"]:
        pw, ph = image_dims(pr["icon"])
        planner_url = f'{BASE}hero-combinations/?primary={escape(slug, quote=True)}&amp;assistant={escape(pr["slug"], quote=True)}#squad-planner'
        pair_cards.append(
            f'<article class="loadout">'
            f'<div class="loadout-head"><h3>{escape(hg["name"])} + {escape(pr["partner"])}</h3><span class="tag-chip">{escape(troop)}</span></div>'
            f'<div class="pair-avatars">'
            f'<div class="pair-unit"><img src="{escape(hg["icon"], quote=True)}" width="{hw}" height="{hh}" alt="" loading="lazy"><div><small>Primary (33/41 Talents)</small><strong>{escape(hg["name"])}</strong></div></div>'
            f'<span class="pair-plus" aria-hidden="true">+</span>'
            f'<div class="pair-unit"><img src="{escape(pr["icon"], quote=True)}" width="{pw}" height="{ph}" alt="" loading="lazy"><div><small>Assistant (Skills Only)</small><strong>{escape(pr["partner"])}</strong></div></div>'
            f'</div>'
            f'<p><strong>{escape(pr["role"])}:</strong> {escape(pr["why"])}</p>'
            f'<p style="margin:0;font-size:0.88rem"><a href="{planner_url}">Test {escape(hg["name"])} + {escape(pr["partner"])} in Squad Planner -&gt;</a></p>'
            f'</article>'
        )
    beast_rows = "".join(
        f'<tr><td><strong>{escape(b["combo"])}</strong></td><td><a href="{BASE}beasts/?element={escape(b["element"], quote=True)}#beast-database">{escape(b["element"])}</a></td><td>{escape(b["why"])}</td></tr>'
        for b in hg["beasts"]
    )
    stage_cards = "".join(
        f'<div class="info-card"><h3>{escape(st["stage"])}</h3><p><strong>{escape(st["target"])}:</strong> {escape(st["note"])}</p></div>'
        for st in hg["stages"]
    )
    mistake_items = "".join(f'<li>{escape(m)}</li>' for m in hg["mistakes"])

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <a href="{BASE}tier-list/">Hero Tier List</a> › <span>{escape(hg["name"])} Build</span></div>'
        f'<div class="page-head"><h1>{escape(hg["name"])} Build Guide: Skills, Talents &amp; Best Pairs (v{escape(patch)})</h1>'
        f'<p class="meta-line"><span class="meta-badge">{escape(hg["tier"])}-Tier {escape(troop)} · {escape(hg["epithet"])}</span><span>74-Pt Talent Route (33/41)</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="build-spec-card">'
        f'<div class="build-spec-top">'
        f'<div class="build-spec-id"><img src="{escape(hg["icon"], quote=True)}" width="{hw}" height="{hh}" alt="" loading="eager"><div><p class="lead-kicker" style="margin:0 0 3px">Optimal v{escape(patch)} Loadout Snapshot</p><strong style="font-size:1.08rem">{escape(hg["name"])} ({escape(hg["epithet"])}) — {escape(hg["roles"])}</strong></div></div>'
        f'<a class="build-spec-cta" href="{BASE}hero-combinations/?preset={escape(preset_id, quote=True)}#squad-planner">Edit in Squad Planner -&gt;</a>'
        f'</div>'
        f'<div class="loadout-meta">'
        f'<div><strong>Recommended 74-Pt Talents</strong>33 {escape(troop)} Squad (Red) + 41 Skills (Blue) + 0 General</div>'
        f'<div><strong>Top Meta Partner</strong>{escape(hg["pairs"][0]["partner"])} (Alt: {escape(hg["pairs"][1]["partner"])}, {escape(hg["pairs"][2]["partner"])})</div>'
        f'<div><strong>Best Beast Pair</strong>{escape(hg["beasts"][0]["combo"])}</div>'
        f'<div><strong>Skill Upgrade Order</strong>5/1/1/1 -&gt; 5/5/1/1 -&gt; 5/5/5/5 Awakening</div>'
        f'</div>'
        f'</div>'
        f'{next_steps_bar(next_tiles, label=hg["name"] + " build calculators and filters")}'
        f'{fig(hero_shot[0], hero_shot[1], eager=True)}'
        f'{toc_bar([("skills", "All 5 Max Skills"), ("talents", "74-Pt Talent Split"), ("pairings", "Best Hero Pairs"), ("beasts", "Beasts & Chips"), ("progression", "Skill & Gear Order"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}'
        f'<section id="skills" class="section-block">'
        f'<h2>{escape(hg["name"])} Skills &amp; Upgrade Priority (Max Level Stats)</h2>'
        f'<p class="prose-narrow">Community-recorded maximum-level values (checked Dec 2026 against doomsday.quest and community references) for all four core skills plus {escape(hg["name"])}\'s Awakened skill. Never star up past 1-Star until Skill 1 reaches level 5:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Slot</th><th>Skill Name</th><th>Unlock</th><th>Max-Level Effect</th><th>Priority</th></tr></thead>'
        f'<tbody>{skill_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="talents" class="section-block">'
        f'<h2>Recommended 74-Point Talent Tree Route (33 / 41 / 0)</h2>'
        f'<p class="prose-narrow">Remember that only your <strong>Primary hero\'s</strong> talent tree and Armaments apply to the march. Follow the in-game recommended 74-point plan below when leading with {escape(hg["name"])}:</p>'
        f'<div class="info-grid">{talent_cards}</div>'
        f'</section>'
        f'<section id="pairings" class="section-block">'
        f'<h2>Best {escape(hg["name"])} Hero Combinations (Primary + Assistant)</h2>'
        f'<p class="prose-narrow">Run 100% pure <strong>{escape(troop)} troops</strong> with every pairing below so class passives and <a href="{BASE}equipment-and-armaments/">Armament sets</a> apply at full strength:</p>'
        f'<div class="loadout-grid">{"".join(pair_cards)}</div>'
        f'</section>'
        f'<section id="beasts" class="section-block">'
        f'<h2>Best Biochemical Beasts &amp; Chips for {escape(hg["name"])}</h2>'
        f'<p class="prose-narrow">Check exact CRIT/Combo proc odds and your Tier 0-13 fragment shortage in our <a href="{BASE}beasts/?element={beast_elem_param}#beast-calculator">Biochemical Beast Calculator</a>:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Leader + Support Beast</th><th>Leader Element</th><th>Synergy Notes</th></tr></thead><tbody>{beast_rows}</tbody></table></div>'
        f'{fig(secondary_shot[0], secondary_shot[1])}'
        f'</section>'
        f'<section id="progression" class="section-block">'
        f'<h2>Investment Milestones &amp; Gear Priority</h2>'
        f'<div class="info-grid">{stage_cards}</div>'
        f'</section>'
        f'<section id="mistakes" class="section-block prose-narrow">'
        f'<h2>4 Common {escape(hg["name"])} Build Mistakes to Avoid</h2>'
        f'<ul>{mistake_items}</ul>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    return shell(hg["route"], page_title, page_desc, main_html, og_img, fmt="build", tools=False), faq_items


def build_antpede_bosses(data):
    bg = data["boss_guides"]
    ant = bg["antpede"]
    patch = data["patch"]
    updated = data["updated"]

    hivemind_rows = "".join(
        f'<tr><td><strong>Hivemind Lv {r["level"]}</strong></td><td><strong>{r["tc_phase6_pts"]:,} pts</strong></td><td>{escape(r["recommended"])}</td><td>{escape(r["reward_focus"])}</td></tr>'
        for r in bg["hivemind_points"]
    )
    titan_icons = {
        "Infantry": "/assets/doomsday-last-survivors/icons/ui/infantry-squad-talents.webp",
        "Rider": "/assets/doomsday-last-survivors/icons/ui/rider-squad-talents.webp",
        "Ranged": "/assets/doomsday-last-survivors/icons/ui/ranged-squad-talents.webp",
    }
    titan_rows_list = []
    for t in bg["titan_counters"]:
        tp = t.get("troop_param") or ""
        if tp:
            weak_cell = f'<a class="entity-cell" href="{BASE}tier-list/?troop={escape(tp, quote=True)}#roster-table">{icon_img(titan_icons.get(tp, "/assets/doomsday-last-survivors/icons/ui/leader-talents.webp"), "elem-icon")}<strong>{escape(t["weak_to"])}</strong></a>'
        else:
            weak_cell = f'<span class="entity-cell">{icon_img("/assets/doomsday-last-survivors/icons/ui/leader-talents.webp", "elem-icon")}<strong>{escape(t["weak_to"])}</strong></span>'
        titan_rows_list.append(
            f'<tr><td><strong>{escape(t["titan"])}</strong></td><td>{weak_cell}</td><td>{escape(t["recommended_pair"])}</td><td>{escape(t["beast"])}</td></tr>'
        )
    titan_rows = "".join(titan_rows_list)

    faq_items = [
        (
            "Why do Silence and Rage Reduction skills fail on the Antpede?",
            "IGG made the Antpede immune to negative control effects such as Silence and Rage Reduction. Instead of defensive or control heroes, lead and join rallies with pure sustained skill-damage duos like Sophie + Julia or Felix + Chasey.",
        ),
        (
            "How often can an alliance run Antpede Hunt and where are Hidden Caves?",
            "Antpede Hunt runs weekly: once an R5 Leader or R4 Officer activates or schedules the Seismic Wave Trap, the hunt lasts 30 minutes and then enters a 7-day cooldown. Zoom out slightly around the trap during the hunt to spot Hidden Caves and dispatch Scouts for extra rewards.",
        ),
        (
            "What do Hivemind rallies drop and how many Top Commander points do they give?",
            "Hivemind rallies drop Alliance Gifts for every member and Victory Badges needed to upgrade your Battle Center. Community Top Commander Phase VI point references scale from 2,880 pts at Level 1 up to 13,440 pts at Level 7 (verify live values on your active event tab).",
        ),
        (
            "Which troop types counter the Titan Approaches bosses?",
            "Match each Titan's weakness: bring Infantry against Blood Spider, Riders against Magic Eye, and Ranged squads against the Rock Titan, using your highest-tier pure offensive duo against the Tyrant.",
        ),
    ]

    main_html = (
        f'<main id="main" class="guide-main">'
        f'<div class="breadcrumbs"><a href="{BASE}">Doomsday: Last Survivors</a> › <a href="{BASE}events/">Events</a> › <span>Antpede &amp; Alliance Bosses</span></div>'
        f'<div class="page-head"><h1>Antpede Hunt, Hivemind &amp; Alliance Bosses Guide (v{escape(patch)})</h1>'
        f'<p class="meta-line"><span class="meta-badge">Version {escape(patch)} · PvE Boss Playbook</span><span>Antpede · Hivemind Lv 1-7 · Titan Counters · Horde Defense</span><span>Megabonk.org · Updated {escape(updated)}</span></p></div>'
        f'<div class="answer-box">'
        f'<p class="lead-kicker">Weekly Boss Summary</p>'
        f'<p><strong>Antpede Hunt</strong> is a weekly <strong>30-minute alliance boss</strong> (7-day Seismic Wave Trap cooldown) that drops critical <strong>Carbon Steel</strong> for <a href="{BASE}equipment-and-armaments/">Commander Equipment</a>. Because the Antpede is <strong>immune to Silence and Rage Reduction</strong>, swap out Garrison/wall commanders for pure offensive DPS marches, activate Attack &amp; Squad Capacity buffs, and send Scouts to nearby <strong>Hidden Caves</strong>.</p>'
        f'</div>'
        f'{next_steps_bar([(f"{BASE}hero-combinations/?preset=antpede-dps#squad-planner", "Antpede DPS Planner", "Sophie + Julia + Fire CRIT"), (f"{BASE}hero-combinations/?preset=f2p-rider#squad-planner", "F2P Hivemind Planner", "Catherine + Park stamina-saver"), (f"{BASE}tier-list/?role=Zombie%20Hunter#roster-table", "Zombie Hunter Heroes", "Best PvE stamina & DMG picks"), (f"{BASE}equipment-and-armaments/?apreset=max-20#alloy-calculator", "Carbon Steel & Alloy Calc", "Helmet & +1 to +20 budget")], label="Boss prep tools and filters")}'
        f'<section id="antpede-rallies" class="section-block">'
        f'<h2>Antpede Damage Checklist: Rally Leader vs. Joiner</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Role</th><th>Pre-Fight Buffs</th><th>Hero &amp; Troop Setup</th><th>Execution Rule</th></tr></thead><tbody>'
        f'<tr><td><strong>Rally Leader (Strongest Tech)</strong></td><td>Attack DMG Buff + Squad Capacity Buff (skip Defense buffs)</td><td>Pure offensive DPS Primary + Assistant (e.g., <a href="{BASE}sophie-build/">Sophie</a> + Julia or <a href="{BASE}felix-build/">Felix</a> + Chasey); lock Battle Center troop type if high level.</td><td>Launch continuous 5-minute rallies immediately after the prior march returns; never lead with Garrison or Gathering heroes.</td></tr>'
        f'<tr><td><strong>Rally Joiner (All Members)</strong></td><td>Attack Buff + Capacity Expansion</td><td>Match 100% of the rally leader\'s requested troop type with your highest-tier offensive units — the leader\'s tech and stats carry your damage.</td><td>Prioritize joining top-tech alliance leads and keep every deployment queue cycling nonstop until the 30-minute timer ends.</td></tr>'
        f'</tbody></table></div>'
        f'{fig("/assets/doomsday-last-survivors/frames/antpede-hunt-map.webp", "In-game Doomsday: Last Survivors Level 10 Antpede Hunt showing alliance shelters surrounding the boss, 1.7 billion HP bar, and Cave appearing countdown timer", eager=True)}'
        f'</section>'
        f'{toc_bar([("antpede-rallies", "Rally Checklist"), ("antpede-rules", "Antpede 30-Min Rules"), ("hivemind", "Hivemind Lv 1-7 Points"), ("titans", "Titan Approaches Counters"), ("horde-defense", "Horde Defense Tips"), ("faq", "FAQ")])}'
        f'<section id="antpede-rules" class="section-block">'
        f'<h2>Antpede Hunt: Seismic Wave Trap, Hidden Caves &amp; Immunities</h2>'
        f'<div class="info-grid">'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/events/top-commander.webp", "elem-icon")} 30-Minute Window &amp; 7-Day Cooldown</h3><p>R5 Leaders and R4 Officers can trigger or schedule the Seismic Wave Trap once every 7 days. Coordinate a fixed weekly alliance slot so members online can stack back-to-back rallies for the full 30 minutes.</p></div>'
        f'<div class="info-card warn-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/heroes/sophie.webp", "elem-icon")} Silence &amp; Rage Immunity</h3><p>{escape(ant["immunities"])} Focus on raw skill-damage multipliers (<a href="{BASE}sophie-build/">Sophie</a>, <a href="{BASE}felix-build/">Felix</a>, Julia, Charon) and steady DPS rather than control effects.</p></div>'
        f'<div class="info-card"><h3>{icon_img("/assets/doomsday-last-survivors/icons/ui/rss-steel.webp", "elem-icon")} Hidden Caves &amp; Carbon Steel</h3><p>Watch the top HUD timer for <strong>Hidden Caves</strong> spawning around the trap. Zoom out slightly and send Scouts to investigate caves while your marches cycle rallies for extra rewards alongside Carbon Steel.</p></div>'
        f'</div>'
        f'</section>'
        f'<section id="hivemind" class="section-block">'
        f'<h2>Hivemind Rallies: Victory Badges &amp; Top Commander Phase VI Points</h2>'
        f'<p class="prose-narrow">Hiveminds are permanent world-map rally bosses that reward every online and offline alliance member with Alliance Gifts, drop <strong>Victory Badges</strong> required for Battle Center upgrades, and contribute steady points during <a href="{BASE}events/#tc-calculator">Top Commander Phase VI</a> and Glorious Revival. Lead with a <strong>Zombie Hunter</strong> hero (such as Catherine Calamity + Park Dong-wook or Jaden + Peggy) to cut stamina cost per rally:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Hivemind Level</th><th>Community Phase VI TC Points</th><th>Recommended Rally Tier</th><th>Primary Farm Value</th></tr></thead>'
        f'<tbody>{hivemind_rows}</tbody></table></div>'
        f'{fig("/assets/doomsday-last-survivors/promo/boss-leader-approaching.webp", "Doomsday: Last Survivors giant mutant boss attacking shelter defenses with an X10 health bar and defensive turrets")}'
        f'</section>'
        f'<section id="titans" class="section-block">'
        f'<h2>Titan Approaches: Troop-Type Weakness Matrix</h2>'
        f'<p class="prose-narrow">When Titan Approaches opens in your region, check which Titan is active and click the matching troop filter below to assemble a pure counter squad:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Titan Boss</th><th>Weak To (Click to Filter)</th><th>Recommended Hero Pair</th><th>Recommended Beast Pair</th></tr></thead>'
        f'<tbody>{titan_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="horde-defense" class="section-block">'
        f'<h2>Horde Defense: Garrison Reinforcements &amp; Double Scoring</h2>'
        f'<p class="prose-narrow">Unlike Antpede Hunt (which favors pure offensive marches), <strong>Horde Defense</strong> sends escalating zombie waves directly at member shelters. Switch your wall captain to a dedicated <a href="{BASE}tier-list/?role=Garrison#roster-table">Garrison specialist</a> (such as Cassius + Stella or Ethan + Nova), and reinforce weaker nearby alliance shelters with extra marches so you earn defense points from both your own wall and allied shelters simultaneously.</p>'
        f'{fig("/assets/doomsday-last-survivors/promo/boss-horde-defense.webp", "Doomsday: Last Survivors shelter barricade defense and turret repairs against invading zombie waves")}'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<section class="related-guides"></section>'
        f'</main>'
    )
    desc = f"Doomsday: Last Survivors boss guide (v{patch}): Antpede 30-min Seismic Wave Trap, Carbon Steel & Hidden Caves, Hivemind Lv 1-7 points & Titan counters."
    return shell(f"{BASE}antpede-and-bosses/", f"Antpede Hunt, Hivemind & Bosses Guide (DLS v{patch})", desc, main_html, "/assets/doomsday-last-survivors/frames/antpede-hunt-map.webp", fmt="location", tools=False), faq_items


def build_about(data):
    patch = data["patch"]
    updated = data["updated"]
    n_heroes = len(data["heroes"])
    n_pairs = len(data["combinations"])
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
        f'<li><strong>Official Portals &amp; Storefronts:</strong> Platform availability, crossplay tags, PC download channels, and web Exchange Center mechanics are checked directly against Steam (AppID 2439510), App Store (ID 1552206075), and IGG\'s official website (<code>dls.igg.com</code>).</li>'
        f'<li><strong>Multi-Source Cross-Checking:</strong> Hero troop classifications, in-game recommended 74-point talent plans, Biochemical Beast formulas, Beast Chips values, Commander Equipment grades, Enhanced Alloy costs, Top Commander challenges, and Headquarters 1-25 prerequisites are cross-checked against community databases and live gameplay captures using Version {escape(patch)} as our cross-platform editorial baseline (individual store clients such as Samsung Galaxy Store may show minor hotfix digits).</li>'
        f'<li><strong>Transparent Code Tracking:</strong> Gift codes distinguish official published windows from community-tracked deadlines, with scheduled manual review dates rather than guessed timestamps.</li>'
        f'</ul>'
        f'</section>'
        f'<section class="section-block">'
        f'<h2>Covered Guide Modules</h2>'
        f'<p>This hub covers <a href="{BASE}codes/">community-tracked gift codes</a>, a <a href="{BASE}tier-list/">{n_heroes}-hero Tier List</a>, <a href="{BASE}hero-combinations/">{n_pairs} squad combinations &amp; interactive Squad Planner</a>, dedicated <a href="{BASE}felix-build/">Felix</a> and <a href="{BASE}sophie-build/">Sophie</a> build guides, <a href="{BASE}antpede-and-bosses/">Antpede &amp; Alliance Bosses</a>, <a href="{BASE}beasts/">Biochemical Beasts &amp; Chips Calculator</a>, <a href="{BASE}equipment-and-armaments/">Commander Equipment &amp; Alloy Calculator</a>, <a href="{BASE}events/">Events &amp; Top Commander Calculator</a>, <a href="{BASE}hq-upgrade-requirements/">HQ 1-25 &amp; T6 requirements</a>, <a href="{BASE}beginners-guide/">Beginners &amp; VIP 13 progression</a>, <a href="{BASE}migration/">Server Migration &amp; Immigration Orders</a>, and <a href="{BASE}download-and-mods/">official PC download, crash fixes &amp; Mod APK safety</a>. To report an expired code or patch change, visit our <a href="{BASE}contact/">Contact page</a>.</p>'
        f'</section>'
        f'</main>'
    )
    return shell(f"{BASE}about/", "About This Doomsday: Last Survivors Guide", f"Editorial methodology, Version {patch} data verification, and non-affiliation notice for Megabonk.org's Doomsday: Last Survivors guide hub.", main_html, "/assets/doomsday-last-survivors/promo/hero-dls-800.webp", trust=True)


def build_contact(data):
    email = load_contact_email()
    updated = "2026-12-21"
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
        f'<li>Noting Headquarters, Equipment, Event, or Migration rule changes, broken tables, or mobile layout issues.</li>'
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
        f'<div class="info-card"><h3><a href="{BASE}codes/">Tracked Gift Codes</a></h3><p>View community-tracked January 2027 gift codes, status notes, and web Exchange Center steps.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}tier-list/">Hero Tier List</a></h3><p>Filter {len(data["heroes"])} cross-checked heroes across Infantry, Riders, and Ranged.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}events/">Events &amp; Top Commander</a></h3><p>Check all {len(data["events"])} war/growth modes and {len(data["top_commander_challenges"])} timed Top Commander point thresholds.</p></div>'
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
        '<p>Updated 30 Dec 2026. The Doomsday: Last Survivors Squad &amp; Beast Planner, Beast Trigger/Fragment Calculator, Enhanced Alloy Calculator, Top Commander Calculator, filterable tables, shareable URL query links, and gift code copy buttons run locally in your browser in memory only. '
        'They do not store personal data, write browser storage or cookies, transmit form input, or connect to IGG, Steam, Google Play, or Apple accounts. '
        'Ordinary Doomsday: Last Survivors guide pages inherit Megabonk.org\'s existing advertising and site-wide analytics services described above; section About, Contact, and 404 pages carry no advertising. '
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
        for k in [k for k in list(pages_map.keys()) if k.startswith("/doomsday-last-survivors/")]:
            del pages_map[k]
        all_rel = [
            "doomsday-last-survivors/index.html",
            "doomsday-last-survivors/codes/index.html",
            "doomsday-last-survivors/tier-list/index.html",
            "doomsday-last-survivors/hero-combinations/index.html",
            "doomsday-last-survivors/felix-build/index.html",
            "doomsday-last-survivors/sophie-build/index.html",
            "doomsday-last-survivors/antpede-and-bosses/index.html",
            "doomsday-last-survivors/beasts/index.html",
            "doomsday-last-survivors/equipment-and-armaments/index.html",
            "doomsday-last-survivors/events/index.html",
            "doomsday-last-survivors/hq-upgrade-requirements/index.html",
            "doomsday-last-survivors/beginners-guide/index.html",
            "doomsday-last-survivors/migration/index.html",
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
                    "Visible FAQ and FAQPage JSON-LD share one source in build_doomsday_last_survivors.py (2026-12-30)."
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
        "doomsday-last-survivors/felix-build/index.html",
        "doomsday-last-survivors/sophie-build/index.html",
        "doomsday-last-survivors/antpede-and-bosses/index.html",
        "doomsday-last-survivors/beasts/index.html",
        "doomsday-last-survivors/equipment-and-armaments/index.html",
        "doomsday-last-survivors/events/index.html",
        "doomsday-last-survivors/hq-upgrade-requirements/index.html",
        "doomsday-last-survivors/beginners-guide/index.html",
        "doomsday-last-survivors/migration/index.html",
        "doomsday-last-survivors/download-and-mods/index.html",
    ]
    tool_pages = [
        "doomsday-last-survivors/codes/index.html",
        "doomsday-last-survivors/tier-list/index.html",
        "doomsday-last-survivors/hero-combinations/index.html",
        "doomsday-last-survivors/beasts/index.html",
        "doomsday-last-survivors/equipment-and-armaments/index.html",
        "doomsday-last-survivors/events/index.html",
        "doomsday-last-survivors/hq-upgrade-requirements/index.html",
    ]
    tools_v = asset_hash("assets/doomsday-last-survivors/tools.js")
    for item in obj.get("integrations", []):
        if item.get("id") in ("nitropay-stub", "nitropay-loader", "nitropay-units"):
            orig = item.get("include", [])
            first_idx = next((i for i, x in enumerate(orig) if x.startswith("doomsday-last-survivors/")), None)
            inc = [x for x in orig if not x.startswith("doomsday-last-survivors/")]
            if first_idx is None:
                inc.extend(ordinary_pages)
            else:
                inc[first_idx:first_idx] = ordinary_pages
            item["include"] = inc
    tool_id = "doomsday-last-survivors-tools"
    tool_entry = {
        "id": tool_id,
        "kind": "local-script",
        "enabled": True,
        "authorization": "2026-12-30 DLS-BUQUAN user-authorized local in-memory calculators, URL-synced filters, and safe copy script for Doomsday: Last Survivors guide pages; zero network or storage.",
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
    if not cur_rev or cur_rev < "2026-12-30":
        obj["review_date"] = "2026-12-30"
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
        "https://megabonk.org/doomsday-last-survivors/felix-build/",
        "https://megabonk.org/doomsday-last-survivors/sophie-build/",
        "https://megabonk.org/doomsday-last-survivors/antpede-and-bosses/",
        "https://megabonk.org/doomsday-last-survivors/beasts/",
        "https://megabonk.org/doomsday-last-survivors/equipment-and-armaments/",
        "https://megabonk.org/doomsday-last-survivors/events/",
        "https://megabonk.org/doomsday-last-survivors/hq-upgrade-requirements/",
        "https://megabonk.org/doomsday-last-survivors/beginners-guide/",
        "https://megabonk.org/doomsday-last-survivors/migration/",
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
    global CURRENT_PATCH
    data = load_data()
    CURRENT_PATCH = data["patch"]
    codes_payload = load_codes_data()
    codes_state = filter_codes(codes_payload, as_of_dt)

    home_html, home_faq = build_home(data, codes_state)
    codes_html, codes_faq = build_codes(data, codes_state)
    tier_html, tier_faq = build_tier_list(data)
    combos_html, combos_faq = build_combinations(data)
    felix_html, felix_faq = build_hero_guide(data, "felix")
    sophie_html, sophie_faq = build_hero_guide(data, "sophie")
    bosses_html, bosses_faq = build_antpede_bosses(data)
    beasts_html, beasts_faq = build_beasts(data)
    equip_html, equip_faq = build_equipment_armaments(data)
    events_html, events_faq = build_events(data)
    hq_html, hq_faq = build_hq(data)
    beg_html, beg_faq = build_beginners_guide(data)
    mig_html, mig_faq = build_migration(data)
    dl_html, dl_faq = build_download_mods(data)
    about_html = build_about(data)
    contact_html = build_contact(data)
    err_html = build_404(data)

    outputs = {
        "doomsday-last-survivors/index.html": home_html,
        "doomsday-last-survivors/codes/index.html": codes_html,
        "doomsday-last-survivors/tier-list/index.html": tier_html,
        "doomsday-last-survivors/hero-combinations/index.html": combos_html,
        "doomsday-last-survivors/felix-build/index.html": felix_html,
        "doomsday-last-survivors/sophie-build/index.html": sophie_html,
        "doomsday-last-survivors/antpede-and-bosses/index.html": bosses_html,
        "doomsday-last-survivors/beasts/index.html": beasts_html,
        "doomsday-last-survivors/equipment-and-armaments/index.html": equip_html,
        "doomsday-last-survivors/events/index.html": events_html,
        "doomsday-last-survivors/hq-upgrade-requirements/index.html": hq_html,
        "doomsday-last-survivors/beginners-guide/index.html": beg_html,
        "doomsday-last-survivors/migration/index.html": mig_html,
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
        "doomsday-last-survivors/felix-build/index.html": felix_faq,
        "doomsday-last-survivors/sophie-build/index.html": sophie_faq,
        "doomsday-last-survivors/antpede-and-bosses/index.html": bosses_faq,
        "doomsday-last-survivors/beasts/index.html": beasts_faq,
        "doomsday-last-survivors/equipment-and-armaments/index.html": equip_faq,
        "doomsday-last-survivors/events/index.html": events_faq,
        "doomsday-last-survivors/hq-upgrade-requirements/index.html": hq_faq,
        "doomsday-last-survivors/beginners-guide/index.html": beg_faq,
        "doomsday-last-survivors/migration/index.html": mig_faq,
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

    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)

    for rel, html in outputs.items():
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    sync_privacy_policy()
    sync_integrations()
    sync_discovery(load_data(), codes_state)
    sync_pages_list()

    subprocess.run([sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), "doomsday-last-survivors", "--sync-dates"], check=True)
    sync_404_shell()
    sync_game_seo(faqs)

    print(f"Built {len(outputs)} Doomsday: Last Survivors pages (active codes={len(codes_state['active'])}, as_of={codes_state['as_of_date']}).")


if __name__ == "__main__":
    main()
