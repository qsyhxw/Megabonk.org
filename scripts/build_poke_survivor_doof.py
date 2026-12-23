#!/usr/bin/env python3
"""Build the PokéSurvivor Doofcraft Edition (pokesurvivor.doofcraft.com) GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/poke-survivor-doof-data.json
- Dual-clock codes data: data/poke-survivor-doof-codes.json
- Page manifest: data/poke-survivor-doof-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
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
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/poke-survivor-doof/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
OFFICIAL = "https://pokesurvivor.doofcraft.com/"
YT_XMAS = "https://www.youtube.com/watch?v=S07ziuWx2Cg"

ITEM_ICON_MAP = {
    "leftovers": "leftovers.svg",
    "choice-band": "choiceband.svg",
    "quick-claw": "quickclaw.svg",
    "focus-sash": "focussash.svg",
    "shell-bell": "shellbell.svg",
    "amulet-coin": "amuletcoin.svg",
    "lucky-egg": "luckyegg.svg",
    "life-orb": "lifeorb.svg",
    "choice-scarf": "choicescarf.svg",
    "rocky-helmet": "rockyhelmet.svg",
    "assault-vest": "assaultvest.svg",
    "scope-lens": "star.svg",
    "muscle-band": "upgrades.svg",
    "wise-glasses": "guide.svg",
    "big-root": "bond.svg",
    "eviolite": "medal.svg",
    "expert-belt": "crown.svg",
    "kings-rock": "crown.svg",
    "metronome": "metronome.svg",
    "safety-goggles": "safetygoggles.svg",
    "shiny-lure": "star.svg",
    "loaded-dice": "loadeddice.svg",
}

FRAME_ICON_MAP = {
    "laurel": "medal.svg",
    "trophy-wreath": "trophy.svg",
    "hot-streak": "star.svg",
    "golden-wreath": "crown.svg",
    "poke-ball": "gacha.svg",
    "great-ball": "gacha.svg",
    "ultra-ball": "pmega.svg",
    "master-ball": "pmega.svg",
    "champion-crown": "crown.svg",
}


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
    return json.loads((ROOT / "data/poke-survivor-doof-data.json").read_text(encoding="utf-8"))


def load_codes_data():
    return json.loads((ROOT / "data/poke-survivor-doof-codes.json").read_text(encoding="utf-8"))


def load_pages():
    return json.loads((ROOT / "data/poke-survivor-doof-pages.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def has_real_icon(dex):
    return (ROOT / f"assets/poke-survivor-doof/icons/p-{dex}.webp").exists()


def svg_icon_img(filename, size=28, alt="", eager=False):
    rel = f"/assets/poke-survivor-doof/icons/{filename}"
    load_attr = "" if eager else ' loading="lazy"'
    return f'<img class="px-icon px-{size}" src="{rel}" width="{size}" height="{size}" alt="{escape(alt, quote=True)}"{load_attr}>'


def px_img(dex, size=32, alt="", eager=False):
    if has_real_icon(dex):
        rel = f"/assets/poke-survivor-doof/icons/p-{dex}.webp"
        load_attr = "" if eager else ' loading="lazy"'
        return f'<img class="px-icon px-{size}" src="{rel}" width="{size}" height="{size}" alt="{escape(alt, quote=True)}"{load_attr}>'
    return f'<span class="dex-tag">#{dex}</span>'


def frame_fig(rel_path, alt, eager=False):
    w, h = image_dims(rel_path)
    load_attr = "" if eager else ' loading="lazy"'
    return (
        '<figure class="game-frame">'
        f'<img src="{rel_path}" width="{w}" height="{h}" alt="{escape(alt, quote=True)}"{load_attr}>'
        '</figure>'
    )


def ext(href, label):
    return f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def faq_section(faqs):
    items = "".join(
        f'<details class="faq-item" open><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faqs
    )
    return f'<section id="faq"><h2>Frequently Asked Questions</h2><div class="faq-list">{items}</div></section>'


def compute_counts(data):
    """Derive every count strictly from single-source arrays (SOP 00 §0.2.5)."""
    pokemon = data["pokemon"]
    forms = data["forms"]
    held_items = data["held_items"]
    modes = data["modes"]
    waves_arenas = data["waves_arenas"]
    frames = data["guilds"]["earned_frames"]
    shadow_5 = data["gacha"]["shadow_banner"]["five_star_pool"]
    shadow_4 = data["gacha"]["shadow_banner"]["four_star_pool"]
    return {
        "pokemon_count": len(pokemon),
        "s_tier_count": sum(1 for p in pokemon if p["tier"] == "S"),
        "a_tier_count": sum(1 for p in pokemon if p["tier"] == "A"),
        "b_tier_count": sum(1 for p in pokemon if p["tier"] == "B"),
        "c_tier_count": sum(1 for p in pokemon if p["tier"] == "C"),
        "shadow_count": sum(1 for p in pokemon if p["category"] == "shadow"),
        "regional_count": sum(1 for p in pokemon if p["category"] == "regional"),
        "special_count": sum(1 for p in pokemon if p["category"] == "special"),
        "forms_count": len(forms),
        "held_item_count": len(held_items),
        "mode_count": len(modes),
        "waves_arena_count": len(waves_arenas),
        "guild_frame_count": len(frames),
        "guild_frame_animated": sum(1 for fr in frames if fr.get("animated")),
        "guild_frame_static": sum(1 for fr in frames if not fr.get("animated")),
        "shadow_5_count": len(shadow_5),
        "shadow_4_count": len(shadow_4),
        "shadow_pool_total": len(shadow_5) + len(shadow_4),
        "daily_goal_count": len(data["daily_goals"]),
    }


def parse_as_of_dt(as_of_arg, updated_date):
    if as_of_arg == "__UPDATED__":
        d = datetime.date.fromisoformat(updated_date)
        return datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc)
    if not as_of_arg or as_of_arg == "__NOW__":
        return datetime.datetime.now(datetime.timezone.utc)
    s = as_of_arg.strip()
    if len(s) == 10:
        d = datetime.date.fromisoformat(s)
        return datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc)
    dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt


def filter_codes(codes_data, as_of_dt):
    """Dual-clock code filter (SOP 00 §0.2.8): respects added lower bound, expires_at upper bound, and review_by."""
    as_of_date = as_of_dt.date()
    active, expired, needs_review = [], [], []
    for item in codes_data.get("codes", []):
        added_str = item.get("added")
        if added_str:
            added_d = datetime.date.fromisoformat(added_str[:10])
            if added_d > as_of_date:
                continue
        exp_str = item.get("expires_at")
        if exp_str:
            exp_dt = parse_as_of_dt(exp_str, codes_data["updated"])
            if exp_dt <= as_of_dt:
                expired.append(item)
                continue
        elif item.get("status") == "expired":
            expired.append(item)
            continue
        rev_str = item.get("review_by")
        row = dict(item)
        if rev_str and datetime.date.fromisoformat(rev_str[:10]) < as_of_date:
            row["review_overdue"] = True
            needs_review.append(row)
        else:
            row["review_overdue"] = False
        active.append(row)
    return active, expired, needs_review


def shell(path, title, desc, main_html, og_img, *, fmt="other", hub=False, tools=False, trust=False, error=False):
    theme_v = asset_hash("assets/poke-survivor-doof/theme.css")
    layout_v = asset_hash("assets/guide-article-layout.css")
    css_links = [
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">',
        f'<link rel="stylesheet" href="/assets/poke-survivor-doof/theme.css?v={theme_v}">',
    ]
    if hub:
        hub_v = asset_hash("assets/poke-survivor-doof/hub.css")
        css_links.append(f'<link rel="stylesheet" href="/assets/poke-survivor-doof/hub.css?v={hub_v}">')

    extra_scripts = []
    if tools:
        tools_v = asset_hash("assets/poke-survivor-doof/tools.js")
        extra_scripts.append(f'<script src="/assets/poke-survivor-doof/tools.js?v={tools_v}" defer></script>')
    if not trust and not error:
        extra_scripts.append(AD)

    canon = f"{SITE}{path}"
    robots = '<meta name="robots" content="noindex, follow">\n' if error else ""
    body_cls = "poke-survivor-doof-theme poke-survivor-doof-hub guide-layout" if hub else "poke-survivor-doof-theme poke-survivor-doof-guide guide-layout"
    main_cls = "hub-main" if hub else "guide-main"

    header = (
        '<a class="skip-link" href="#main-content">Skip to main content</a>'
        '<header class="site-header">'
        '<div class="header-inner">'
        f'<a class="site-brand" href="{BASE}">'
        '<img src="/assets/poke-survivor-doof/logo.svg" width="34" height="34" alt="">'
        '<span>PokéSurvivor Doofcraft<span class="brand-sub">v59 Guide &amp; Dex</span></span>'
        '</a>'
        '<nav class="desktop-nav" aria-label="PokéSurvivor Doofcraft sections"></nav>'
        '<details class="nav-drawer"><summary>Menu</summary>'
        '<nav class="mobile-links" aria-label="PokéSurvivor Doofcraft mobile sections"></nav>'
        '</details>'
        '</div>'
        '</header>'
    )
    footer = '<footer class="site-footer" data-reg></footer>'

    html_doc = (
        '<!DOCTYPE html>\n'
        '<html lang="en">\n'
        '<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{escape(title)}</title>\n'
        f'<meta name="description" content="{escape(desc, quote=True)}">\n'
        f'{robots}'
        f'<link rel="canonical" href="{escape(canon, quote=True)}">\n'
        '<link rel="icon" href="/assets/poke-survivor-doof/logo.svg" type="image/svg+xml">\n'
        '<link rel="preload" href="/assets/fonts/pixelify-sans-700.woff2" as="font" type="font/woff2" crossorigin>\n'
        f'<meta property="og:type" content="{"website" if hub else "article"}">\n'
        f'<meta property="og:title" content="{escape(title, quote=True)}">\n'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">\n'
        f'<meta property="og:url" content="{escape(canon, quote=True)}">\n'
        f'<meta property="og:image" content="{SITE}{og_img}">\n'
        + "\n".join(css_links) + "\n"
        + ("\n".join(extra_scripts) + "\n" if extra_scripts else "")
        + '</head>\n'
        f'<body class="{body_cls}" data-format="{fmt}">\n'
        f'{header}\n'
        f'<main id="main-content" class="{main_cls}">\n'
        f'{main_html}\n'
        '</main>\n'
        f'{footer}\n'
        '</body>\n'
        '</html>\n'
    )
    return clean_html(html_doc)


def build_home(data, codes_data, pages_manifest, as_of_dt):
    c = compute_counts(data)
    active_codes, _, _ = filter_codes(codes_data, as_of_dt)
    meta = data["meta"]
    top_forms = data["forms"][:4]
    hero_w, hero_h = image_dims("/assets/poke-survivor-doof/promo/winter-camp-hero.webp")

    # Build asymmetric command desk cards from pages_manifest
    card_pages = sorted([p for p in pages_manifest["pages"] if p.get("card")], key=lambda x: x["card"])
    desk_cards = []
    for idx, p in enumerate(card_pages):
        cls = "desk-card featured" if idx < 2 else "desk-card compact"
        thumb = p.get("thumb", "icons/guide.svg")
        icon_html = f'<img class="px-icon px-40" src="/assets/poke-survivor-doof/{thumb}" width="40" height="40" alt=""{" loading=\"lazy\"" if idx >= 2 else ""}>'
        blurb = p["blurb"]
        if p["slug"] == "tier-list":
            blurb = f'Filter all {c["pokemon_count"]:,} entries, {c["shadow_count"]} Shadow Pokémon, and {c["forms_count"]} Mega/Fusion/Origin forms by live {meta["version"]} stats.'
        elif p["slug"] == "gacha-and-items":
            blurb = f'180/220 pity math, 1%–2% shiny odds, {c["shadow_pool_total"]}-species Shadow banner, and all {c["held_item_count"]} held items.'
        desk_cards.append(
            f'<a class="{cls}" href="{BASE}{p["slug"]}/">'
            f'{icon_html}'
            f'<span class="desk-card-body">'
            f'<strong class="desk-card-title">{escape(p["title"].replace("PokéSurvivor Doofcraft ", ""))}</strong>'
            f'<span class="desk-card-blurb">{escape(blurb)}</span>'
            f'</span></a>'
        )

    # Top 4 forms live data preview cards
    preview_cards = []
    for f in top_forms:
        preview_cards.append(
            '<div class="meta-stat-card">'
            f'<div class="meta-stat-head">{px_img(f["icon_dex"], 32, "", eager=False)}'
            f'<span class="meta-stat-name">{escape(f["name"])}</span></div>'
            f'<div class="meta-stat-num">{f["attack"]:.2f}× ATK · {f["bst"]} BST</div>'
            f'<div class="meta-stat-sub">Item: {escape(f["item"])} · Speed {int(f["speed"])} · HP {int(f["hp"])}</div>'
            '</div>'
        )

    # Comparison rows
    comp_rows = "".join(
        f'<tr><td><strong>{escape(row["feature"])}</strong></td>'
        f'<td>{escape(row["doofcraft"])}</td>'
        f'<td>{escape(row["original"])}</td></tr>'
        for row in data["comparison"]
    )

    # Latest updates
    upd_items = "".join(
        f'<li><span class="patch-tag">{escape(u["version"])} · {escape(u["date"])}</span>'
        f'<span>{escape(u["text"])} <a href="{BASE}{u["slug"]}/">Open guide</a></span></li>'
        for u in data["updates"][:4]
    )

    # Groups overview
    group_cards = []
    for g in pages_manifest["hub_groups"]:
        g_links = []
        for p in pages_manifest["pages"]:
            if p.get("section") in g["sections"]:
                g_links.append(f'<li><a href="{BASE}{p["slug"]}/">{escape(p["title"])}</a></li>')
        group_cards.append(
            '<div class="info-card">'
            f'<h3>{escape(g["title"])}</h3>'
            f'<p>{escape(g["note"])}</p>'
            f'<ul>{"".join(g_links)}</ul>'
            '</div>'
        )

    # Dynamic FAQ list
    faqs = []
    for item in pages_manifest["faq"]:
        q = item["q"]
        a = item["a"].replace("[[total_forms]]", str(c["forms_count"]))
        faqs.append((q, a))

    codes_badge = f'{len(active_codes)} Active Codes ({codes_data["updated"]})'
    main_html = (
        '<section class="camp-stage">'
        '<div class="camp-stage-inner">'
        '<div>'
        f'<div class="camp-kicker">Unofficial Fan Guide · {escape(meta["version"])} ({escape(meta["season"])})</div>'
        '<h1>PokéSurvivor Doofcraft Guide &amp; Wiki</h1>'
        f'<p class="camp-lead">Live {escape(meta["version"])} data for Borksoft’s browser rewrite at pokesurvivor.doofcraft.com: all {c["pokemon_count"]:,} Pokémon, {c["forms_count"]} Mega &amp; Shadow forms, Spinda’s Lucky Wheel codes, Christmas Battle Tower, Ultra Wilds, and weekend Guild Wars.</p>'
        '<div class="camp-status-strip">'
        '<span class="camp-status-item">Browser (PC &amp; Mobile) · Free</span>'
        f'<span class="camp-status-item">Patch {escape(meta["version"])} ({escape(meta["release_date"])})</span>'
        f'<span class="camp-status-item">Updated {escape(meta["checked_date"])}</span>'
        f'<span class="camp-status-item">{escape(codes_badge)}</span>'
        '</div>'
        '<div class="camp-actions">'
        f'<a class="btn-primary" href="{BASE}tier-list/">Open {c["pokemon_count"]:,} Dex &amp; Tier List</a>'
        f'<a class="btn-secondary" href="{BASE}codes/">Spinda’s Lucky Wheel Codes</a>'
        f'<a class="btn-secondary" href="{OFFICIAL}" target="_blank" rel="noopener noreferrer">Play Doofcraft Official Site</a>'
        '</div>'
        '</div>'
        '<div class="camp-visual">'
        f'<img src="/assets/poke-survivor-doof/promo/winter-camp-hero.webp" width="{hero_w}" height="{hero_h}" alt="Winter Camp in PokéSurvivor Doofcraft Edition v58 showing snow square, decorated Christmas tree, and Mr. Greedent">'
        '<div class="camp-visual-bar"><span>Winter Camp · Christmas Battle Tower Live</span><span>v59 · Season 2</span></div>'
        '</div>'
        '</div>'
        '</section>'
        '<section class="hub-band" data-hub-entries>'
        '<h2>Core Doofcraft Guides &amp; Databases</h2>'
        f'<div class="command-desk">{"".join(desk_cards)}</div>'
        '</section>'
        '<section class="hub-band" id="top-forms">'
        f'<h2>Live {escape(meta["version"])} Peak Attack Leaders ({c["forms_count"]} Forms)</h2>'
        f'<p>Top damage multipliers extracted from the {escape(meta["version"])} client. <a href="{BASE}tier-list/?category=shadow#dex-table">Filter all {c["shadow_count"]} Shadow Pokémon</a> or <a href="{BASE}tier-list/#forms-table">browse all {c["forms_count"]} transformations</a>.</p>'
        f'<div class="meta-preview-grid">{"".join(preview_cards)}</div>'
        '</section>'
        '<section class="hub-band" id="vs-original">'
        '<h2>Doofcraft Edition vs Original pokesurvivor.com</h2>'
        '<p>Players switching from JPTER78’s original site hit three immediate surprises: cloud saves do not carry over, gift codes move to Spinda’s Lucky Wheel, and Doofcraft runs an independent Rust/WASM build with Guilds and seasonal towers.</p>'
        '<div class="table-wrap"><table><thead><tr><th>Area</th><th>PokéSurvivor Doofcraft Edition</th><th>Original pokesurvivor.com</th></tr></thead>'
        f'<tbody>{comp_rows}</tbody></table></div>'
        '</section>'
        '<section class="hub-band" id="latest-updates">'
        '<h2>Latest Doofcraft Updates</h2>'
        f'<ul class="patch-list">{upd_items}</ul>'
        '</section>'
        '<section class="hub-band" id="guides">'
        '<h2>Browse All Guide Groups</h2>'
        f'<div class="info-grid">{"".join(group_cards)}</div>'
        '</section>'
        f'<div class="hub-band">{faq_section(faqs)}</div>'
    )

    title = f'PokéSurvivor Doofcraft Guide & Wiki ({meta["version"]}): Tier List & Codes'
    desc = (
        f'PokéSurvivor Doofcraft Edition ({meta["version"]}) guide: {c["pokemon_count"]:,} Pokémon tier list, '
        f'{c["forms_count"]} Mega/Shadow forms, Spinda’s Lucky Wheel codes, Christmas Battle Tower, and Guild Wars.'
    )
    return shell(BASE, title, desc, main_html, "/assets/poke-survivor-doof/promo/winter-camp-hero.webp", fmt="hub", hub=True), [q for q, _ in faqs]


def build_tier_list(data):
    c = compute_counts(data)
    meta = data["meta"]
    pokemon = data["pokemon"]
    forms = data["forms"]

    # Tier grid chips: pick top entries with real matched Pokédex sprites (never fake Pikachu fallback!)
    tier_limits = [("S", 12), ("A", 10), ("B", 8), ("C", 6)]
    tier_rows_html = []
    for t_label, lim in tier_limits:
        picks = [p for p in pokemon if p["tier"] == t_label and has_real_icon(p["icon_dex"])][:lim]
        chips = "".join(
            f'<a class="tier-chip" href="#dex-{escape(p["slug"], quote=True)}">'
            f'{px_img(p["icon_dex"], 24, "", eager=(t_label == "S"))}'
            f'<span>{escape(p["name"])}</span></a>'
            for p in picks
        )
        tier_rows_html.append(
            '<div class="tier-row">'
            f'<div class="tier-badge tier-{t_label}">{t_label}</div>'
            f'<div class="tier-chips">{chips}</div>'
            '</div>'
        )

    # All 1,017 Dex rows
    dex_rows = []
    all_types = sorted({t for p in pokemon for t in p["types"]})
    for p in pokemon:
        types_str = ", ".join(t.title() for t in p["types"])
        types_attr = ",".join(t.lower() for t in p["types"])
        peak_note = f'{p["peak_form"]} ({p["peak_attack"]:.2f}×)' if p["peak_form"] else f'{p["attack"]:.2f}×'
        cat_badge = f'<span class="badge-pill badge-shadow">{escape(p["category"])}</span>' if p["category"] == "shadow" else f'<span class="badge-pill">{escape(p["category"])}</span>'
        dex_rows.append(
            f'<tr id="dex-{escape(p["slug"], quote=True)}" data-slug="{escape(p["slug"], quote=True)}" '
            f'data-tier="{p["tier"].lower()}" data-category="{p["category"]}" data-type="{types_attr}" '
            f'data-score="{p["score"]}" data-peak="{p["peak_attack"]}" data-attack="{p["attack"]}" '
            f'data-bst="{p["peak_bst"]}" data-hp="{p["hp"]}" data-speed="{p["speed"]}">'
            f'<td><span class="entity-cell">{px_img(p["icon_dex"], 24, "")}{escape(p["name"])}</span></td>'
            f'<td><span class="badge-pill badge-{p["tier"]}">{p["tier"]}</span></td>'
            f'<td>{cat_badge}</td>'
            f'<td>{escape(types_str)}</td>'
            f'<td>{p["attack"]:.2f}×</td>'
            f'<td>{escape(peak_note)}</td>'
            f'<td>{p["peak_bst"]}</td>'
            f'<td>{int(p["hp"])} / {int(p["speed"])}</td>'
            '</tr>'
        )
    dex_rows.append('<tr data-empty-row hidden><td colspan="8">No Pokémon match your active filters. Click Reset filters to restore all entries.</td></tr>')

    # All 71 Forms rows
    form_kinds = sorted({f["kind"] for f in forms})
    form_rows = []
    for f in forms:
        types_str = ", ".join(t.title() for t in f["types"])
        form_rows.append(
            f'<tr id="form-{escape(f["slug"], quote=True)}" data-slug="{escape(f["slug"], quote=True)}" '
            f'data-kind="{escape(f["kind"].lower(), quote=True)}" data-attack="{f["attack"]}" data-bst="{f["bst"]}">'
            f'<td><span class="entity-cell">{px_img(f["icon_dex"], 24, "")}{escape(f["name"])}</span></td>'
            f'<td><span class="badge-pill">{escape(f["kind"].title())}</span></td>'
            f'<td>{escape(f["item"])}</td>'
            f'<td>{escape(types_str)}</td>'
            f'<td><strong>{f["attack"]:.2f}×</strong></td>'
            f'<td>{f["bst"]}</td>'
            f'<td>{int(f["hp"])} / {int(f["speed"])}</td>'
            '</tr>'
        )
    form_rows.append('<tr data-empty-row hidden><td colspan="7">No transformations match your filter.</td></tr>')

    type_opts = "".join(f'<option value="{t}">{t.title()}</option>' for t in all_types)
    kind_opts = "".join(f'<option value="{k}">{k.title()}</option>' for k in form_kinds)

    faqs = [
        (
            f"How are the {c['pokemon_count']:,} Pokémon ranked in this Doofcraft tier list?",
            f"Rankings use the live {meta['version']} client stats—peak attack multiplier (including any Mega, Fusion, Origin, or Unbound form), peak BST, movement speed, base HP, and defense. Shadow forms include their built-in +10% attack and -10% HP modifiers."
        ),
        (
            "Why do Shadow Pokémon rank above their regular counterparts?",
            f"All {c['shadow_count']} Shadow Pokémon in Doofcraft carry a permanent 1.10× attack multiplier at the cost of 0.90× HP, and top Shadow legendaries gain dedicated Shadow Megas such as Mega Shadow Mewtwo Y (1.95× attack), Mega Shadow Mewtwo X (1.91×), and Mega Shadow Rayquaza (1.86×)."
        ),
        (
            "Which Pokémon is easiest to unlock for endgame runs?",
            "Clear the Hoopa Unbound Raid once to unlock Hoopa Unbound (1.64× attack, 680 BST) for everyone, or defeat Floor 25 of Christmas Battle Tower to unlock Christmas Snorlax for team healing and explosive gift clear."
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>PokéSurvivor Doofcraft Tier List &amp; {c["pokemon_count"]:,} Pokémon Dex</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])} · Patch {escape(meta["version"])}</span>'
        f'<span class="status-pill">Data-Derived Community Rankings · Peak Attack &amp; BST</span></p>'
        '<div class="answer">'
        f'<p><strong>Patch {escape(meta["version"])} S-Tier ({c["s_tier_count"]} Pokémon):</strong> Shadow Mewtwo (Mega Y 1.95× / X 1.91×), Zygarde (Mega 1.89×), Shadow Rayquaza (1.86×), and Shadow Kyurem (1.80×) lead {c["pokemon_count"]:,} live entries. Tap any chip to jump to its full stats below.</p>'
        '</div>'
        f'<div class="tier-grid">{"".join(tier_rows_html)}</div>'
        '<section id="goal-picks">'
        '<h2>Best Picks by Mode &amp; Goal</h2>'
        '<nav class="toc-bar" aria-label="Page sections">'
        '<a href="#goal-picks">Best Picks by Mode</a>'
        f'<a href="#dex-table">All {c["pokemon_count"]:,} Pokémon Dex</a>'
        f'<a href="#forms-table">All {c["forms_count"]} Mega &amp; Shadow Forms</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        + frame_fig("/assets/poke-survivor-doof/frames/combat-deoxys-laser.webp",
                    "Ultra Space combat in PokéSurvivor Doofcraft Edition showing Deoxys boss laser telegraph and active damage numbers", eager=True) +
        '<div class="table-wrap"><table><thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-off</th></tr></thead><tbody>'
        '<tr><td><strong>Battle Tower Floor 100+</strong></td><td>Mega Shadow Mewtwo Y, Mega Zygarde, Christmas Snorlax (co-op)</td><td>Highest boss DPS to beat scaling cycles while Snorlax gifts heal teammates under the 30% max-HP hit cap</td><td>Shadow forms carry -10% base HP so pair with Leftovers or Focus Sash</td></tr>'
        '<tr><td><strong>Ultra Wilds (Silvally)</strong></td><td>Mega Shadow Rayquaza, Shadow Black/White Kyurem, Primal Groudon</td><td>Massive AoE and 1.69×–1.86× attack multipliers tear through Ultra Beast rifts and scaling 20-min Silvally fights</td><td>Requires Shadow Tickets or evolution stones</td></tr>'
        '<tr><td><strong>Hard Guild Wars (45 min)</strong></td><td>Mega Mewtwo Y/X, Primal Kyogre, Mega Shadow Tyranitar</td><td>High wave-clear speed hits kill milestones (50 pts) and Rocket par targets reliably on Hard (+30% enemy HP)</td><td>Hard mode lowers XP to 0.85×; use Poké Mart Lucky Egg slot</td></tr>'
        '<tr><td><strong>Fastest Free Unlock</strong></td><td>Hoopa Unbound (Raid), Christmas Snorlax (Tower F25)</td><td>Guaranteed deterministic unlocks without waiting on 0.15% 5★ gacha odds</td><td>Requires clearing one Hoopa Raid or Battle Tower floor 25</td></tr>'
        '</tbody></table></div>'
        '</section>'
        '<section id="dex-table" data-filter-root>'
        f'<h2>Search All {c["pokemon_count"]:,} Pokémon ({escape(meta["version"])})</h2>'
        f'<p>Filter by tier, special category ({c["shadow_count"]} Shadow, {c["regional_count"]} Regional, {c["special_count"]} Special), type, or name. Deep links such as <code>?pokemon=shadow-mewtwo</code> jump directly to any species.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="dex-search">Search Pokémon</label><input id="dex-search" type="search" placeholder="Mewtwo, Shadow, Snorlax..." data-filter-search></div>'
        f'<div class="filter-field"><label for="dex-tier">Tier</label><select id="dex-tier" data-filter-attr="tier"><option value="all">All Tiers ({c["pokemon_count"]:,})</option><option value="s">S-Tier ({c["s_tier_count"]})</option><option value="a">A-Tier ({c["a_tier_count"]})</option><option value="b">B-Tier ({c["b_tier_count"]})</option><option value="c">C-Tier ({c["c_tier_count"]})</option></select></div>'
        f'<div class="filter-field"><label for="dex-cat">Category</label><select id="dex-cat" data-filter-attr="category"><option value="all">All Categories ({c["pokemon_count"]:,})</option><option value="shadow">Shadow ({c["shadow_count"]})</option><option value="special">Special ({c["special_count"]})</option><option value="regional">Regional ({c["regional_count"]})</option><option value="legendary">Legendary</option><option value="starter">Starter</option><option value="standard">Standard</option></select></div>'
        f'<div class="filter-field"><label for="dex-type">Type</label><select id="dex-type" data-filter-attr="type"><option value="all">All 18 Types</option>{type_opts}</select></div>'
        '<div class="filter-field"><label for="dex-sort">Sort by</label><select id="dex-sort" data-filter-sort><option value="default">Composite Score (High→Low)</option><option value="peak:desc">Peak Attack (High→Low)</option><option value="attack:desc">Base Attack (High→Low)</option><option value="bst:desc">Peak BST (High→Low)</option><option value="speed:desc">Speed (High→Low)</option><option value="hp:desc">HP (High→Low)</option></select></div>'
        '</div>'
        '<div class="filter-meta">'
        f'<span data-filter-count aria-live="polite">Showing top 60 of {c["pokemon_count"]:,} Pokémon</span>'
        '<div style="display:flex;gap:8px;flex-wrap:wrap">'
        '<button type="button" class="btn-secondary" data-show-all>Show all matching rows</button>'
        '<button type="button" class="reset-btn" data-filter-reset>Reset filters</button>'
        '</div></div>'
        '<div class="table-wrap"><table data-filter-table data-page-limit="60" data-noun="Pokémon">'
        '<thead><tr><th>Pokémon</th><th>Tier</th><th>Category</th><th>Types</th><th>Base ATK</th><th>Peak Form / ATK</th><th>Peak BST</th><th>HP / Spd</th></tr></thead>'
        f'<tbody>{"".join(dex_rows)}</tbody></table></div>'
        '</section>'
        '<section id="forms-table" data-filter-root>'
        f'<h2>All {c["forms_count"]} Mega, Shadow, Fusion &amp; Origin Forms</h2>'
        '<p>Every transformation defined in the live client, including v58 additions Shadow Mega Mewtwo X and Shadow Mega Dragonite.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="form-search">Search Form or Item</label><input id="form-search" type="search" placeholder="Rayquaza, Kyurem, Prison Bottle..." data-filter-search></div>'
        f'<div class="filter-field"><label for="form-kind">Form Type</label><select id="form-kind" data-filter-attr="kind"><option value="all">All {c["forms_count"]} Forms</option>{kind_opts}</select></div>'
        '<div class="filter-field"><label for="form-sort">Sort by</label><select id="form-sort" data-filter-sort><option value="attack:desc">Attack (High→Low)</option><option value="bst:desc">BST (High→Low)</option></select></div>'
        '</div>'
        '<div class="filter-meta">'
        f'<span data-filter-count aria-live="polite">Showing {c["forms_count"]} of {c["forms_count"]} forms</span>'
        '<button type="button" class="reset-btn" data-filter-reset>Reset filters</button>'
        '</div>'
        '<div class="table-wrap"><table data-filter-table data-noun="forms">'
        '<thead><tr><th>Form</th><th>Kind</th><th>Required Item</th><th>Types</th><th>Attack</th><th>BST</th><th>HP / Spd</th></tr></thead>'
        f'<tbody>{"".join(form_rows)}</tbody></table></div>'
        '</section>'
        + faq_section(faqs) +
        '<section class="related-guides" data-reg></section>'
    )

    title = f'PokéSurvivor Doofcraft Tier List ({c["pokemon_count"]:,} Dex & {c["forms_count"]} Forms)'
    desc = (
        f'PokéSurvivor Doofcraft {meta["version"]} tier list and searchable database: all {c["pokemon_count"]:,} Pokémon, '
        f'{c["shadow_count"]} Shadow variants, and {c["forms_count"]} Mega/Fusion/Origin forms ranked by live attack and BST.'
    )
    return shell(f"{BASE}tier-list/", title, desc, main_html, "/assets/poke-survivor-doof/frames/combat-deoxys-laser.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def build_codes(data, codes_data, as_of_dt):
    c = compute_counts(data)
    meta = data["meta"]
    as_of_str = as_of_dt.date().isoformat()
    active, expired, needs_review = filter_codes(codes_data, as_of_dt)
    status_date = as_of_str if as_of_str != codes_data["updated"] else codes_data["updated"]

    # Active codes table (must appear before first H2 per 08 F1)
    free_count = len(codes_data.get("free_rewards", []))
    if active:
        code_rows = []
        for item in active:
            rev_tag = " (needs re-verification)" if item.get("review_overdue") else ""
            cat_raw = str(item.get("category") or "event").strip().lower()
            cat_label = "Creator Code" if cat_raw == "creator" else "Event Code"
            code_rows.append(
                f'<tr><td><code>{escape(item["code"])}</code> <span class="badge-pill">{cat_label}</span></td>'
                f'<td>{escape(item["reward"])}{escape(rev_tag)}</td>'
                f'<td>{escape(item.get("added", codes_data["updated"]))}</td>'
                f'<td><button type="button" class="copy-btn" data-copy-code="{escape(item["code"], quote=True)}">Copy</button></td></tr>'
            )
    else:
        code_rows = [
            f'<tr><td colspan="4"><strong>0 verified active public codes as of {escape(status_date)}</strong> (Spinda’s Lucky Wheel redemption UI is verified in live {escape(meta["version"])}, while private server-side codes cannot be enumerated from the client). Do not enter codes from pokesurvivor.com—they are rejected on Doofcraft. Claim the {free_count} free reward tracks below instead.</td></tr>'
        ]

    expired_html = ""
    if expired:
        exp_rows = "".join(
            f'<tr><td><code>{escape(item["code"])}</code></td><td>{escape(item["reward"])}</td><td>{escape(item.get("expires_at", "Expired"))}</td></tr>'
            for item in expired
        )
        expired_html = (
            '<section id="expired-codes"><h2>Expired Codes</h2>'
            '<div class="table-wrap"><table><thead><tr><th>Code</th><th>Previous Reward</th><th>Ended</th></tr></thead>'
            f'<tbody>{exp_rows}</tbody></table></div></section>'
        )
    else:
        expired_html = (
            '<section id="expired-codes"><h2>Expired &amp; Cross-Site Codes</h2>'
            '<p>Codes published for JPTER78’s original site (such as <code>ELEMENTS-WINNER</code>, <code>DISCORD-43K</code>, or Saturday YouTube milestone codes) belong strictly to pokesurvivor.com and will always return an invalid-code error at Doofcraft’s Spinda’s Lucky Wheel.</p>'
            '</section>'
        )

    free_rows = "".join(
        f'<tr><td><strong>{escape(fr["source"])}</strong></td><td>{escape(fr["cadence"])}</td><td>{escape(fr["reward"])}</td><td>{escape(fr["where"])}</td></tr>'
        for fr in codes_data["free_rewards"]
    )
    goal_rows = "".join(
        f'<tr><td>{escape(g["task"])}</td><td>{g["tickets"]} Tickets</td><td>{g["coins"]} Coins</td></tr>'
        for g in data["daily_goals"]
    )

    faqs = [
        (
            "Where do you enter gift codes in PokéSurvivor Doofcraft Edition?",
            "Walk to Spinda's Lucky Wheel in camp (look for the SLOTS stall on the lower-left path of the winter camp), type the code into the Redeem Code box, and press Redeem. Doofcraft does not put code redemption inside Settings."
        ),
        (
            "Why do pokesurvivor.com codes fail on pokesurvivor.doofcraft.com?",
            "PokéSurvivor Doofcraft Edition runs on separate servers and an independent account system maintained by Borksoft. Any code announced for JPTER78's pokesurvivor.com cannot be redeemed on Doofcraft."
        ),
        (
            "What is the fastest free reward source while no public code is active?",
            "Claim the camp Advent Calendar (10 regional Pokémon added in v55), clear Floor 25 of Christmas Battle Tower for Christmas Snorlax and Present boxes, and finish your 3 Daily Goals for 2–3 tickets and 150–250 coins each."
        ),
    ]

    review_banner = f' · {len(needs_review)} awaiting re-check' if needs_review else ""
    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        '<h1>PokéSurvivor Doofcraft Codes &amp; Spinda’s Lucky Wheel</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Status as of {escape(status_date)} (checked {escape(codes_data["updated"])}) · Patch {escape(meta["version"])}</span>'
        f'<span class="status-pill">{len(active)} active codes{escape(review_banner)}</span></p>'
        '<div class="answer">'
        f'<p><strong>{len(active)} verified active public codes · status {escape(status_date)}:</strong> PokéSurvivor Doofcraft Edition redeems codes at <strong>Spinda’s Lucky Wheel</strong> (added in v51), not in Settings → Codes. Original <code>pokesurvivor.com</code> codes do not work on Doofcraft.</p>'
        '</div>'
        '<div class="table-wrap"><table><thead><tr><th>Code</th><th>Reward</th><th>Added</th><th>Copy</th></tr></thead>'
        f'<tbody>{"".join(code_rows)}</tbody></table></div>'
        '<nav class="toc-bar" aria-label="Page sections">'
        '<a href="#how-to-redeem">How to Redeem</a>'
        f'<a href="#free-rewards">{free_count} Free Reward Tracks</a>'
        '<a href="#daily-goals">Daily Goal Payouts</a>'
        '<a href="#expired-codes">Expired / Cross-Site</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        '<section id="how-to-redeem">'
        '<h2>How to Redeem Codes at Spinda’s Lucky Wheel</h2>'
        '<ol class="prose-narrow">'
        f'<li>Open {ext(OFFICIAL, "pokesurvivor.doofcraft.com")} and sign in with your Doofcraft account or Discord login (guest mode does not exist).</li>'
        '<li>From the main camp square, head to <strong>Spinda’s Lucky Wheel</strong> (the SLOTS station visible at the bottom-left of the camp).</li>'
        '<li>Type or paste a Doofcraft-specific code into the code field (up to 32 characters, auto-capitalized).</li>'
        '<li>Click <strong>Redeem</strong> to claim coins, gacha tickets, or event items directly into your cloud inventory.</li>'
        '</ol>'
        + frame_fig("/assets/poke-survivor-doof/frames/doofcraft-login-camp.webp",
                    "PokéSurvivor Doofcraft Edition v59 winter camp screen showing account login, Discord sign-in, and the SLOTS Spinda station at the bottom left", eager=True) +
        '</section>'
        '<section id="free-rewards">'
        f'<h2>{free_count} Official Free Reward Sources (No Code Required)</h2>'
        '<p>Even between Discord code drops, Doofcraft gives steady tickets, regional unlocks, and holiday skins directly in camp:</p>'
        '<div class="table-wrap"><table><thead><tr><th>Reward Track</th><th>Reset / Cadence</th><th>What You Earn</th><th>Camp Location</th></tr></thead>'
        f'<tbody>{free_rows}</tbody></table></div>'
        + frame_fig("/assets/poke-survivor-doof/frames/christmas-santa-hats.webp",
                    "30 Pokémon wearing festive Santa Hats obtainable from Christmas Present loot boxes in PokéSurvivor Doofcraft Edition v58") +
        '</section>'
        '<section id="daily-goals">'
        f'<h2>Daily Goal Ticket &amp; Coin Table ({c["daily_goal_count"]} Core Tasks)</h2>'
        '<p>You receive 3 Daily Goals and 2 Weekly Goals in the camp Goals menu. Exact client payouts:</p>'
        '<div class="table-wrap"><table><thead><tr><th>Daily Goal</th><th>Tickets</th><th>Coins</th></tr></thead>'
        f'<tbody>{goal_rows}</tbody></table></div>'
        '</section>'
        '<section id="where-posted">'
        '<h2>Where New Doofcraft Codes Are Posted</h2>'
        f'<p>New Doofcraft codes are posted in the official Doofcraft Discord (linked from the in-game main menu) and alongside major patch announcements on {ext(YT_XMAS, "Bork Games on YouTube")}. Check the camp top-bar announcement banner after every numbered update.</p>'
        '</section>'
        + expired_html +
        faq_section(faqs) +
        '<section class="related-guides" data-reg></section>'
    )

    title = f'PokéSurvivor Doofcraft Codes ({meta["version"]}): Spinda’s Lucky Wheel'
    desc = (
        f'PokéSurvivor Doofcraft Edition codes ({len(active)} active as of {status_date}): redeem at Spinda’s Lucky Wheel, '
        'why original pokesurvivor.com codes fail, plus Advent Calendar and Christmas Present rewards.'
    )
    return shell(f"{BASE}codes/", title, desc, main_html, "/assets/poke-survivor-doof/frames/christmas-santa-hats.webp", fmt="codes", tools=True), [q for q, _ in faqs]


def build_modes(data):
    c = compute_counts(data)
    meta = data["meta"]

    overview_rows = "".join(
        f'<tr><td><a href="#{escape(m["id"], quote=True)}"><strong>{escape(m["name"])}</strong></a></td>'
        f'<td>{escape(m["introduced"])}</td>'
        f'<td>{escape(m["boss"])}</td>'
        f'<td>{escape(m["rewards"])}</td></tr>'
        for m in data["modes"]
    )
    arena_rows = "".join(
        f'<tr><td><strong>{escape(a["name"])}</strong></td><td>{escape(a["boss"])}</td><td>{escape(a["hazard"])}</td><td>{escape(a["added"])}</td></tr>'
        for a in data["waves_arenas"]
    )
    def _mul(val, fb):
        return f"{val:.2f}×" if val is not None else fb

    diff_rows = "".join(
        f'<tr><td><strong>{escape(d["name"])}</strong></td>'
        f'<td>{_mul(d["reward_mul"], "Menu preview")}</td>'
        f'<td>{_mul(d["enemy_hp_mul"], "High tempo")}</td>'
        f'<td>{_mul(d["enemy_speed_mul"], "Boosted")}</td>'
        f'<td>{_mul(d["xp_mul"], "Standard")}</td>'
        f'<td>{escape(d["note"])}</td></tr>'
        for d in data["difficulty"]
    )

    mode_blocks = []
    for m in data["modes"]:
        bullets = "".join(f'<li>{escape(k)}</li>' for k in m["key_rules"])
        extra_fig = ""
        if m["id"] == "christmas-battle-tower":
            extra_fig = frame_fig("/assets/poke-survivor-doof/frames/battle-tower-loot-floor.webp",
                                  "Christmas Battle Tower loot floor showing 3 held-item pedestals: Wise Glasses, Leftovers, and Muscle Band", eager=True)
        elif m["id"] == "waves":
            extra_fig = (
                frame_fig("/assets/poke-survivor-doof/frames/waves-black-kyurem.webp",
                          "Giant Chasm Waves arena fight against Black Kyurem telegraphing Freeze Shock")
                + frame_fig("/assets/poke-survivor-doof/frames/waves-primal-groudon.webp",
                            "Cinder Basin Waves arena battle against Primal Groudon telegraphing volcanic Eruption")
            )
        mode_blocks.append(
            f'<section id="{escape(m["id"], quote=True)}">'
            f'<h2>{escape(m["name"])}</h2>'
            f'<p class="meta-line"><span>Added: {escape(m["introduced"])}</span><span>Players: {escape(m["players"])}</span></p>'
            f'<p><strong>Main Boss:</strong> {escape(m["boss"])} · <strong>Core Rewards:</strong> {escape(m["rewards"])}</p>'
            f'<ul class="prose-narrow">{bullets}</ul>'
            f'{extra_fig}'
            '</section>'
        )

    faqs = [
        (
            "How do you unlock Christmas Snorlax in PokéSurvivor Doofcraft?",
            "Enter the Christmas Battle Tower (solo or co-op) and beat Christmas Snorlax on floor 25. Your first floor-25 clear unlocks playable Christmas Snorlax and grants a Christmas Present loot box."
        ),
        (
            "What changed in Battle Tower patch v59 on December 22, 2026?",
            "Patch v59 made floors past 100 tougher while capping every boss hit or Present volley at 30% of your max HP, enabled shiny Pokémon spawns inside the Battle Tower, moved the Skip pad farther from loot-floor spawn, and counted Christmas Snorlax kills as Waves boss wins for Mastery."
        ),
        (
            "Does Eternatus still spawn in Ultra Wilds?",
            "No. Patch v57 removed Eternatus from Ultra Wilds; Silvally is now the recurring 20-minute wormhole boss across all 7 Ultra Space biomes, dropping Ultra Loot Boxes."
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>PokéSurvivor Doofcraft Modes: Battle Tower, Ultra Wilds &amp; Waves ({meta["version"]})</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])} · Patch {escape(meta["version"])}</span>'
        f'<span class="status-pill">{c["mode_count"]} Exclusive Modes · {c["waves_arena_count"]} Waves Arenas</span></p>'
        '<div class="answer">'
        f'<p><strong>Quick priority order ({escape(meta["version"])}):</strong> Clear <strong>Christmas Battle Tower Floor 25</strong> first to unlock Christmas Snorlax and festive Present boxes, clear one <strong>Hoopa Unbound Raid</strong> for a guaranteed 680-BST attacker, farm <strong>Shadow Mewtwo Raids</strong> for Shadow Tickets, and run <strong>Ultra Wilds</strong> for 20-minute Silvally Ultra Loot Boxes.</p>'
        '</div>'
        '<div class="table-wrap"><table><thead><tr><th>Mode</th><th>Patch</th><th>Key Boss</th><th>Main Rewards</th></tr></thead>'
        f'<tbody>{overview_rows}</tbody></table></div>'
        '<nav class="toc-bar" aria-label="Page sections">'
        '<a href="#christmas-battle-tower">Christmas Battle Tower</a>'
        '<a href="#ultra-wilds">Ultra Wilds</a>'
        '<a href="#waves">Waves (7 Arenas)</a>'
        '<a href="#raids">Season 2 Raids</a>'
        '<a href="#greedent-den">Mr. Greedent Den</a>'
        '<a href="#difficulty-table">Difficulty Multipliers</a>'
        '</nav>'
        + "".join(mode_blocks) +
        '<section id="waves-arenas">'
        f'<h2>All {c["waves_arena_count"]} Waves Arenas &amp; Bosses</h2>'
        '<div class="table-wrap"><table><thead><tr><th>Arena</th><th>Boss</th><th>Arena Mechanic</th><th>Added</th></tr></thead>'
        f'<tbody>{arena_rows}</tbody></table></div>'
        '</section>'
        '<section id="difficulty-table">'
        '<h2>Difficulty &amp; Hyper Multipliers</h2>'
        '<p>Exact scaling multipliers from the client difficulty config (select Easy, Medium, or Hard independently of Normal, Waves, or Hyper):</p>'
        '<div class="table-wrap"><table><thead><tr><th>Difficulty</th><th>Rewards</th><th>Enemy HP</th><th>Enemy Speed</th><th>XP Rate</th><th>Best Use</th></tr></thead>'
        f'<tbody>{diff_rows}</tbody></table></div>'
        '</section>'
        + faq_section(faqs) +
        '<section class="related-guides" data-reg></section>'
    )

    title = f'PokéSurvivor Doofcraft Modes ({meta["version"]}): Battle Tower & Ultra Wilds'
    desc = (
        f'Complete {meta["version"]} guide to all {c["mode_count"]} Doofcraft modes: Christmas Battle Tower (Floor 25 Snorlax & Floor 100 cap), '
        f'Ultra Wilds Silvally, {c["waves_arena_count"]} Waves arenas, Hoopa/Shadow Mewtwo Raids, and difficulty multipliers.'
    )
    return shell(f"{BASE}modes/", title, desc, main_html, "/assets/poke-survivor-doof/frames/battle-tower-loot-floor.webp", fmt="other"), [q for q, _ in faqs]


def build_guilds(data):
    c = compute_counts(data)
    meta = data["meta"]
    g = data["guilds"]

    sched_rows = "".join(
        f'<tr><td><strong>{escape(s["stage"])}</strong></td><td>{escape(s["time"])}</td><td>{escape(s["detail"])}</td></tr>'
        for s in g["war_schedule"]
    )
    score_rows = "".join(
        f'<tr><td><strong>{escape(sc["source"])}</strong></td><td>+{sc["points"]} pts</td><td>{escape(sc["note"])}</td></tr>'
        for sc in g["war_scoring"]
    )
    frame_rows = "".join(
        f'<tr data-slug="{escape(fr["id"], quote=True)}" data-anim="{"animated" if fr["animated"] else "static"}">'
        f'<td><span class="entity-cell">{svg_icon_img(FRAME_ICON_MAP.get(fr["id"], "medal.svg"), 24, "")}{escape(fr["name"])}</span></td>'
        f'<td>{escape(fr["unlock"])}</td>'
        f'<td><span class="badge-pill">{"Animated" if fr["animated"] else "Static"}</span></td></tr>'
        for fr in g["earned_frames"]
    )
    frame_rows += '<tr data-empty-row hidden><td colspan="3">No guild frames match your filter.</td></tr>'

    faqs = [
        (
            "How much does it cost to create a Guild in PokéSurvivor Doofcraft?",
            f"Creating a Guild at the camp Guild Hall costs {g['create_cost_coins']:,} coins. Each guild holds up to {g['max_members']} players ({g['max_admins']} admins max) and needs at least {g['min_war_roster']} eligible members to lock into a weekend Guild War."
        ),
        (
            "How does the Tuesday–Thursday Guild Challenge unlock Galaxy Ho-Oh and Galaxy Rayquaza?",
            f"Every Tuesday through Thursday, your guild shares a {g['guild_challenge']['kill_target']:,}-kill target (updated in v57) and each member must contribute at least {g['guild_challenge']['personal_min_kills']:,} personal kills to claim the reward. Meeting both conditions awards Galaxy skins, including Galaxy Rayquaza (v56) and Galaxy Ho-Oh (v58)."
        ),
        (
            "What difficulty and time limit do Guild Wars use?",
            f"Guild Wars run on {g['war_difficulty']} difficulty (+30% enemy HP, 0.85× XP) with a {g['war_time_limit_minutes']}-minute run time limit. Rosters lock Friday at 16:00 and final runs must start before Sunday 20:15."
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>PokéSurvivor Doofcraft Guilds, Guild Wars &amp; 300k Challenge ({meta["version"]})</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])} · Patch {escape(meta["version"])}</span>'
        f'<span class="status-pill">{g["max_members"]} Members Max · {g["min_war_roster"]} Min for War · {g["guild_challenge"]["kill_target"]:,} Weekly Kills</span></p>'
        '<div class="answer">'
        f'<p><strong>Guild loop summary:</strong> Build or join a {g["max_members"]}-player guild ({g["create_cost_coins"]:,} coins to create) at the camp Guild Hall. Clear <strong>3 weekly Guild Quests</strong> for tokens, push the <strong>Tuesday–Thursday {g["guild_challenge"]["kill_target"]:,}-kill Guild Challenge</strong> (requires at least <strong>{g["guild_challenge"]["personal_min_kills"]:,} personal kills</strong> to claim) for Galaxy Ho-Oh and Galaxy Rayquaza skins, and play weekend <strong>Hard Guild Wars</strong> (Fri 17:00 – Sun 21:00) for league multiplier payouts.</p>'
        '</div>'
        '<section class="calc-box" data-guild-calc>'
        '<h2>Interactive Guild War Token Calculator</h2>'
        '<p>Exact client formula: <code>floor((Result Base + MVP) × League Multiplier)</code>. League tiers scale 1.00× / 1.25× / 1.50× / 2.00×.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="gw-result">War Result</label><select id="gw-result"><option value="250">Win (250 base)</option><option value="150">Played / Loss (150 base)</option><option value="125">Draw (125 base)</option></select></div>'
        '<div class="filter-field"><label for="gw-tier">Guild League Tier</label><select id="gw-tier"><option value="0">Tier 1 · Poké (1.00×)</option><option value="1">Tier 2 · Great (1.25×)</option><option value="2">Tier 3 · Ultra (1.50×)</option><option value="3">Tier 4 · Master (2.00×)</option></select></div>'
        '<div class="filter-field"><label for="gw-wars">Wars Played (1–52)</label><input id="gw-wars" type="number" min="1" max="52" value="4"></div>'
        '<div class="filter-field"><label for="gw-mvp">Guild MVP Bonus (+50)</label><input id="gw-mvp" type="checkbox" style="width:24px;height:24px;min-height:24px;margin-top:10px"></div>'
        '</div>'
        '<div class="calc-output" aria-live="polite">'
        '<div class="calc-stat"><strong data-out-match>250 Tokens</strong><span>Per Guild War payout</span></div>'
        '<div class="calc-stat"><strong data-out-total>1,000 Tokens</strong><span>Total across selected wars</span></div>'
        '<div class="calc-stat"><strong data-out-season>500 Tokens</strong><span>End-of-season League bonus</span></div>'
        '</div>'
        '</section>'
        '<nav class="toc-bar" aria-label="Page sections">'
        '<a href="#war-schedule">Fri–Sun War Schedule</a>'
        '<a href="#war-scoring">War Scoring &amp; Rules</a>'
        '<a href="#guild-challenge">Tue–Thu 300k Challenge</a>'
        f'<a href="#earned-frames">All {c["guild_frame_count"]} Guild Frames</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        + frame_fig("/assets/poke-survivor-doof/frames/guild-war-screen.webp",
                    "Live Guild War matchup scoreboard in PokéSurvivor Doofcraft showing Waves Hard 45 min run status and guild rankings", eager=True) +
        '<section id="war-schedule">'
        '<h2>Weekend Guild War Schedule</h2>'
        '<div class="table-wrap"><table><thead><tr><th>Stage</th><th>Weekly Window</th><th>Rule</th></tr></thead>'
        f'<tbody>{sched_rows}</tbody></table></div>'
        '</section>'
        '<section id="war-scoring">'
        '<h2>Guild Rules &amp; War Scoring Table</h2>'
        '<div class="info-grid">'
        '<div class="info-card"><h3>Guild Management Numbers</h3><ul>'
        f'<li>Create cost: <strong>{g["create_cost_coins"]:,} Coins</strong></li>'
        f'<li>Roster cap: <strong>{g["max_members"]} members</strong> ({g["max_admins"]} admins max)</li>'
        f'<li>Minimum war roster: <strong>{g["min_war_roster"]} players</strong></li>'
        f'<li>Cooldowns: {g["rename_cooldown_days"]}-day rename, {g["rejoin_cooldown_minutes"]}-min rejoin, {g["after_decline_hours"]}-hour re-apply after decline</li>'
        f'<li>Owner auto-succession: after {g["owner_inactive_days"]} inactive days</li>'
        '</ul></div>'
        '<div class="info-card"><h3>Guild Shop &amp; Quests</h3><p>Complete <strong>3 weekly Guild Quests</strong> with teammates for extra Guild Tokens. Spend Tokens in the Guild Shop on Gilded Pokémon unlocks (such as Gilded Shadow Mewtwo), Gem bundles, and Emote packs.</p></div>'
        '</div>'
        '<div class="table-wrap"><table><thead><tr><th>Scoring Action</th><th>War Points</th><th>Notes</th></tr></thead>'
        f'<tbody>{score_rows}</tbody></table></div>'
        + frame_fig("/assets/poke-survivor-doof/frames/guild-shop-tokens.webp",
                    "Guild Shop purchase confirmation in PokéSurvivor Doofcraft spending 1,125 Guild Tokens to Gild Shadow Mewtwo") +
        '</section>'
        '<section id="guild-challenge">'
        f'<h2>Tuesday–Thursday Guild Challenge ({g["guild_challenge"]["kill_target"]:,} Kills)</h2>'
        f'<p>Every <strong>{escape(g["guild_challenge"]["window"])}</strong>, kills across your entire guild pool toward a shared <strong>{g["guild_challenge"]["kill_target"]:,} kill goal</strong> (set in v57). To claim the reward once the guild clears the target, you must also hit at least <strong>{g["guild_challenge"]["personal_min_kills"]:,} personal kills</strong> during that window. Clearing both thresholds awards rotating Galaxy skins—<strong>Galaxy Ho-Oh</strong> (added in v58) and <strong>Galaxy Rayquaza</strong> (added in v56)—and Crimson/Galaxy skins stay visible through Mega Evolution and form changes.</p>'
        '</section>'
        '<section id="earned-frames" data-filter-root>'
        f'<h2>All {c["guild_frame_count"]} Earned Guild Frames</h2>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="frame-search">Search Frame</label><input id="frame-search" type="search" placeholder="Crown, Streak, Master..." data-filter-search></div>'
        f'<div class="filter-field"><label for="frame-anim">Style</label><select id="frame-anim" data-filter-attr="anim"><option value="all">All {c["guild_frame_count"]} Frames</option><option value="animated">Animated ({c["guild_frame_animated"]})</option><option value="static">Static ({c["guild_frame_static"]})</option></select></div>'
        '</div>'
        '<div class="filter-meta">'
        f'<span data-filter-count aria-live="polite">Showing {c["guild_frame_count"]} of {c["guild_frame_count"]} guild frames</span>'
        '<button type="button" class="reset-btn" data-filter-reset>Reset filters</button>'
        '</div>'
        '<div class="table-wrap"><table data-filter-table data-noun="guild frames">'
        '<thead><tr><th>Frame</th><th>Unlock Condition</th><th>Style</th></tr></thead>'
        f'<tbody>{frame_rows}</tbody></table></div>'
        '</section>'
        + faq_section(faqs) +
        '<section class="related-guides" data-reg></section>'
    )

    title = f'PokéSurvivor Doofcraft Guilds, Wars & 300k Challenge ({meta["version"]})'
    desc = (
        f'Exact PokéSurvivor Doofcraft Guild rules ({meta["version"]}): Fri–Sun Guild War schedule, scoring, interactive token calculator, '
        f'Tue–Thu 300,000-kill Galaxy Ho-Oh challenge, and all {c["guild_frame_count"]} guild frames.'
    )
    return shell(f"{BASE}guilds/", title, desc, main_html, "/assets/poke-survivor-doof/frames/guild-war-screen.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_gacha_items(data):
    c = compute_counts(data)
    meta = data["meta"]
    gc = data["gacha"]
    pity = gc["pity"]
    sh = gc["shadow_banner"]

    item_rows = []
    cats = sorted({i["category"] for i in data["held_items"]})
    for it in data["held_items"]:
        ico = ITEM_ICON_MAP.get(it["id"], "bag.svg")
        item_rows.append(
            f'<tr id="item-{escape(it["id"], quote=True)}" data-slug="{escape(it["id"], quote=True)}" data-cat="{escape(it["category"].lower(), quote=True)}">'
            f'<td><span class="entity-cell">{svg_icon_img(ico, 24, "")}{escape(it["name"])}</span></td>'
            f'<td><span class="badge-pill">{escape(it["category"])}</span></td>'
            f'<td>{escape(it["description"])}</td>'
            f'<td>{escape(it["acquisition"])}</td></tr>'
        )
    item_rows.append('<tr data-empty-row hidden><td colspan="4">No held items match your filter.</td></tr>')
    cat_opts = "".join(f'<option value="{escape(ct.lower(), quote=True)}">{escape(ct)}</option>' for ct in cats)

    rate_rows = "".join(
        f'<tr><td><strong>{r["rarity"]}★ {escape(r["name"])}</strong></td><td>{r["rate_pct"]:.2f}%</td><td>{r["dup_coins"]} Coins</td><td>{r["shiny_dup_coins"]} Coins (3×)</td></tr>'
        for r in gc["rates"]
    )

    dex_to_slug = {p["dex"]: p["slug"] for p in data["pokemon"]}
    sh5_links = ", ".join(f'<a href="{BASE}tier-list/?pokemon={escape(dex_to_slug.get(p["dex"], p["name"].lower().replace(" ", "-")), quote=True)}">{escape(p["name"])}</a>' for p in sh["five_star_pool"])
    sh4_links = ", ".join(f'<a href="{BASE}tier-list/?pokemon={escape(dex_to_slug.get(p["dex"], p["name"].lower().replace(" ", "-")), quote=True)}">{escape(p["name"])}</a>' for p in sh["four_star_pool"])

    faqs = [
        (
            "What are the exact pity and shiny odds in PokéSurvivor Doofcraft?",
            f"Standard generation banners have a 0.15% base 5★ Legendary rate with soft pity starting at pull {pity['soft_pity_start']} (+{pity['soft_pity_step_pct']:.0f}% per pull) and hard pity at pull {pity['hard_pity']}. Base shiny odds are {pity['shiny_base_pct']:.0f}% ({pity['shiny_charm_pct']:.0f}% with Shiny Charm)."
        ),
        (
            "How does the Season 2 Poké Mart second held-item slot work?",
            "Starting in Season 2 (v56), you can buy permanent Poké Mart items (one run per purchase) that equip into a second held-item slot. Amulet Coin and Lucky Egg were moved into Poké Mart with slightly tuned values."
        ),
        (
            "How do you get Shadow Tickets for the Shadow Banner?",
            f"Clear the Shadow Mewtwo Raid (introduced in v56) to earn Shadow Tickets. Each pull costs 1 Shadow Ticket and rolls a {sh['five_star_pct']}% chance for one of {c['shadow_5_count']} 5★ Shadow Legendaries or {sh['four_star_pct']}% for one of {c['shadow_4_count']} 4★ Shadow Pokémon."
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>PokéSurvivor Doofcraft Gacha Rates, Shadow Pool &amp; {c["held_item_count"]} Held Items</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])} · Patch {escape(meta["version"])}</span>'
        f'<span class="status-pill">{c["held_item_count"]} Held Items · 180/220 Pity · 1%–2% Shiny</span></p>'
        '<div class="answer">'
        f'<p><strong>Quick gacha &amp; item takeaways ({escape(meta["version"])}):</strong> Save each <strong>×25 Rainbow Ticket</strong> (1 ticket = 25 pulls with a guaranteed 5★ Legendary), rely on {pity["soft_pity_start"]}-pull soft pity / {pity["hard_pity"]}-pull hard pity on the 9 regional banners, and pair in-run drops (Leftovers, Quick Claw, Choice Band) with a Season 2 Poké Mart second-slot item.</p>'
        '</div>'
        '<section id="held-items" data-filter-root>'
        f'<h2>All {c["held_item_count"]} Held Items &amp; Season 2 Poké Mart</h2>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="item-search">Search Held Item</label><input id="item-search" type="search" placeholder="Leftovers, Choice Band, Lucky Egg..." data-filter-search></div>'
        f'<div class="filter-field"><label for="item-cat">Category</label><select id="item-cat" data-filter-attr="cat"><option value="all">All {c["held_item_count"]} Items</option>{cat_opts}</select></div>'
        '</div>'
        '<div class="filter-meta">'
        f'<span data-filter-count aria-live="polite">Showing {c["held_item_count"]} of {c["held_item_count"]} held items</span>'
        '<button type="button" class="reset-btn" data-filter-reset>Reset filters</button>'
        '</div>'
        '<div class="table-wrap"><table data-filter-table data-noun="held items">'
        '<thead><tr><th>Held Item</th><th>Category</th><th>Exact Effect</th><th>Where to Get</th></tr></thead>'
        f'<tbody>{"".join(item_rows)}</tbody></table></div>'
        '</section>'
        '<nav class="toc-bar" aria-label="Page sections">'
        f'<a href="#held-items">All {c["held_item_count"]} Held Items</a>'
        '<a href="#gacha-rates">Gacha Rates &amp; Pity</a>'
        f'<a href="#shadow-banner">Shadow Banner ({c["shadow_pool_total"]})</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        + frame_fig("/assets/poke-survivor-doof/frames/battle-tower-loot-floor.webp",
                    "Battle Tower 3-choice held item pedestals showing Wise Glasses, Leftovers, and Muscle Band in PokéSurvivor Doofcraft", eager=True) +
        '<section id="gacha-rates">'
        '<h2>Standard Gacha Drop Rates, Pity &amp; Duplicate Refunds</h2>'
        f'<p>Applies across all 9 regional banners ({", ".join(gc["banners"])}). Every duplicate also grants <strong>{pity["wish_shards_per_dup"]} Wish Shard</strong>, 10-pulls guarantee <strong>{escape(pity["multi_10_guarantee"])}</strong>, and ×25 Rainbow Tickets guarantee <strong>{escape(pity["rainbow_25_guarantee"])}</strong>.</p>'
        '<div class="table-wrap"><table><thead><tr><th>Rarity</th><th>Base Rate</th><th>Duplicate Refund</th><th>Shiny Duplicate Refund</th></tr></thead>'
        f'<tbody>{rate_rows}</tbody></table></div>'
        '<div class="info-grid">'
        '<div class="info-card"><h3>Pity Thresholds</h3><ul>'
        f'<li>Soft pity starts at <strong>{pity["soft_pity_start"]} pulls</strong> (+{pity["soft_pity_step_pct"]:.0f}% per pull)</li>'
        f'<li>Hard pity guaranteed 5★ at <strong>{pity["hard_pity"]} pulls</strong></li>'
        '<li>Batch pull caps: up to 100 single tickets, 10 ×10 tickets, or 10 ×25 Rainbow tickets at once</li>'
        '</ul></div>'
        '<div class="info-card"><h3>Shiny Odds</h3><ul>'
        f'<li>Base gacha shiny rate: <strong>{pity["shiny_base_pct"]:.0f}%</strong> (1 in 100)</li>'
        f'<li>With Shiny Charm (2× multiplier): <strong>{pity["shiny_charm_pct"]:.0f}%</strong> (1 in 50)</li>'
        '<li>Wild shinies boosted by Shiny Lure held item and enabled inside Battle Tower in v59</li>'
        '</ul></div>'
        '</div>'
        '</section>'
        '<section id="shadow-banner">'
        f'<h2>Shadow Banner Pool ({c["shadow_pool_total"]} Shadow Pokémon)</h2>'
        f'<p><strong>Cost:</strong> {escape(sh["cost"])}. All Shadow Pokémon inherit <strong>+10% Attack and -10% HP</strong> over their base forms.</p>'
        '<div class="table-wrap"><table><thead><tr><th>Pool Tier</th><th>Drop Rate</th><th>Count</th><th>Included Species</th></tr></thead><tbody>'
        f'<tr><td><strong>5★ Shadow Legendary</strong></td><td>{sh["five_star_pct"]}%</td><td>{c["shadow_5_count"]}</td><td>{sh5_links}</td></tr>'
        f'<tr><td><strong>4★ Shadow Epic</strong></td><td>{sh["four_star_pct"]}%</td><td>{c["shadow_4_count"]}</td><td>{sh4_links}</td></tr>'
        '</tbody></table></div>'
        '</section>'
        + faq_section(faqs) +
        '<section class="related-guides" data-reg></section>'
    )

    title = f'PokéSurvivor Doofcraft Gacha Rates & {c["held_item_count"]} Held Items'
    desc = (
        f'Exact PokéSurvivor Doofcraft ({meta["version"]}) gacha rates, 180/220 pity, 1%–2% shiny odds, {c["shadow_pool_total"]}-species Shadow banner, '
        f'and searchable table of all {c["held_item_count"]} held items.'
    )
    return shell(f"{BASE}gacha-and-items/", title, desc, main_html, "/assets/poke-survivor-doof/frames/battle-tower-loot-floor.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_beginners_guide(data):
    c = compute_counts(data)
    meta = data["meta"]

    faqs = [
        (
            "Can I transfer my pokesurvivor.com account into Doofcraft Edition?",
            "No. PokéSurvivor Doofcraft Edition uses its own server and cloud account database. Create a fresh free account (or sign in with Discord) on pokesurvivor.doofcraft.com; once created, your Doofcraft save syncs automatically across PC and mobile."
        ),
        (
            "Can I play PokéSurvivor Doofcraft as a guest without signing up?",
            "No. The live login screen requires either a free Name + Password account (Sign up tab) or Sign in with Discord so your progress, guild membership, and loot boxes stay saved in the cloud."
        ),
        (
            "How many moves can I ban and how much does STAB add?",
            "Since patch v51 you can ban up to 7 unwanted moves per run (raised from 5), and matching a move to your partner's type grants a 10% STAB damage bonus."
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>PokéSurvivor Doofcraft Beginner’s Guide ({meta["version"]})</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])} · Patch {escape(meta["version"])}</span>'
        '<span class="status-pill">First 30 Minutes · Cloud Save &amp; Controls</span></p>'
        '<div class="answer">'
        '<p><strong>First 30 minutes checklist:</strong></p>'
        '<ol>'
        f'<li>Sign up or use Discord on {ext(OFFICIAL, "pokesurvivor.doofcraft.com")} (saves are separate from pokesurvivor.com).</li>'
        '<li>Claim the camp <strong>Advent Calendar</strong> and finish 3 <strong>Daily Goals</strong> for tickets.</li>'
        '<li>Match move types for <strong>+10% STAB</strong> and use your <strong>7 move bans</strong> early.</li>'
        '<li>Clear <strong>Battle Tower Floor 25</strong> to unlock Christmas Snorlax and Present boxes.</li>'
        '<li>Clear one <strong>Hoopa Unbound Raid</strong> for a free 680-BST attacker, then join a <strong>Guild</strong>.</li>'
        '</ol>'
        '</div>'
        '<section id="account-sync">'
        '<h2>Account Setup, Discord Linking &amp; Migration</h2>'
        '<nav class="toc-bar" aria-label="Page sections">'
        '<a href="#account-sync">Account &amp; Discord Sync</a>'
        '<a href="#controls-loop">Controls &amp; Core Combat</a>'
        '<a href="#first-upgrades">Best Early Items &amp; Modes</a>'
        '<a href="#mistakes">Common Mistakes</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        + frame_fig("/assets/poke-survivor-doof/frames/doofcraft-login-camp.webp",
                    "PokéSurvivor Doofcraft Edition login screen showing Sign up, Log in, Sign in with Discord, and automatic cloud save notice", eager=True) +
        '<p class="prose-narrow">If you already made progress with a Name and Password login, you can bind Discord later inside <strong>Settings → Account</strong>. Because Doofcraft runs on Borksoft’s separate cloud database, your pokesurvivor.com roster, coins, and gift codes stay completely isolated—do not try entering pokesurvivor.com credentials or codes on Doofcraft.</p>'
        '</section>'
        '<section id="controls-loop">'
        '<h2>Core Loop, Waves Voting &amp; Combat Telegraphing</h2>'
        '<p class="prose-narrow">Move with WASD/Arrow keys on desktop or touch drag on mobile while your partner fires automatically. In <strong>Waves</strong> mode, pick or vote between 3 arena paths after each stage (such as Cinder Basin or Giant Chasm) and watch red floor telegraphs before bosses fire line lasers or eruptions. If screen flashes feel heavy in late co-op runs, enable <strong>Less Flashing</strong> in Settings (expanded in v54 to calm move and boss flashes).</p>'
        + frame_fig("/assets/poke-survivor-doof/frames/waves-choose-path.webp",
                    "Waves mode Choose Your Path screen entering Cinder Basin with move slots visible at the bottom of the screen")
        + frame_fig("/assets/poke-survivor-doof/frames/combat-deoxys-laser.webp",
                    "Boss combat frame against Deoxys showing the red laser telegraph line to sidestep before impact") +
        '</section>'
        '<section id="first-upgrades">'
        '<h2>Best Early Held Items &amp; Next Guides</h2>'
        '<div class="info-grid">'
        f'<div class="info-card"><h3>Safe Early Held Items</h3><p>Grab <strong>Leftovers</strong> (1.5% HP/sec regen), <strong>Quick Claw</strong> (-20% cooldown), or <strong>Focus Sash</strong> (survive a fatal hit at 1 HP every 60 s). See all <a href="{BASE}gacha-and-items/#held-items">{c["held_item_count"]} held items</a>.</p></div>'
        f'<div class="info-card"><h3>Pick Your Carry Early</h3><p>Check the <a href="{BASE}tier-list/">{c["pokemon_count"]:,}-entry Tier List</a> to see which starters and {c["forms_count"]} Mega/Shadow forms scale hardest into Battle Tower and Hard Guild Wars.</p></div>'
        '</div>'
        '</section>'
        '<section id="mistakes">'
        '<h2>4 Mistakes New Doofcraft Players Make</h2>'
        '<ul class="prose-narrow">'
        '<li><strong>Looking for codes in Settings:</strong> Doofcraft moved code redemption to <strong>Spinda’s Lucky Wheel</strong> in camp—see the <a href="/poke-survivor-doof/codes/">Codes guide</a>.</li>'
        '<li><strong>Skipping Hoopa Unbound Raid:</strong> One co-op clear unlocks Hoopa Unbound (1.64× attack) permanently without spending gacha tickets.</li>'
        '<li><strong>Stepping on the Battle Tower Skip pad by accident:</strong> Check all 3 held-item pedestals on loot floors before leaving.</li>'
        '<li><strong>Waiting until Sunday night for Guild Wars:</strong> Guild War rosters lock Friday at 16:00 and the final run cutoff is Sunday 20:15.</li>'
        '</ul>'
        '</section>'
        + faq_section(faqs) +
        '<section class="related-guides" data-reg></section>'
    )

    title = f'PokéSurvivor Doofcraft Beginner’s Guide ({meta["version"]}): Start & Saves'
    desc = (
        f'First-30-minute guide to PokéSurvivor Doofcraft Edition ({meta["version"]}): Discord cloud saves, '
        'why pokesurvivor.com accounts do not transfer, STAB +10%, 7 move bans, and early unlocks.'
    )
    return shell(f"{BASE}beginners-guide/", title, desc, main_html, "/assets/poke-survivor-doof/frames/doofcraft-login-camp.webp", fmt="beginner"), [q for q, _ in faqs]


def build_trust_and_404(data, email):
    c = compute_counts(data)
    meta = data["meta"]

    about_main = (
        '<h1>About This PokéSurvivor Doofcraft Guide</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])} · Baseline {escape(meta["version"])} ({escape(meta["season"])})</span></p>'
        '<section id="scope" class="prose-narrow">'
        '<h2>Independent Fan Reference</h2>'
        '<p>This section is an independent, unofficial player reference published by Megabonk.org for <strong>PokéSurvivor Doofcraft Edition</strong> (<code>pokesurvivor.doofcraft.com</code>), maintained by Borksoft / Bork Games. Megabonk.org is not affiliated with Borksoft, JPTER78 (creator of the original pokesurvivor.com), Nintendo, Creatures Inc., GAME FREAK, or The Pokémon Company.</p>'
        '</section>'
        '<section id="data-methodology" class="prose-narrow">'
        '<h2>How Values and Screenshots Are Verified</h2>'
        '<ul>'
        f'<li><strong>Live client baseline ({escape(meta["version"])}, {escape(meta["release_date"])}):</strong> All {c["pokemon_count"]:,} Pokémon entries, {c["forms_count"]} Mega/Shadow/Fusion/Origin transformations, {c["held_item_count"]} held items, gacha pity thresholds, difficulty multipliers, and guild constants are extracted directly from the public game client and verified on {escape(meta["checked_date"])}.</li>'
        '<li><strong>Visual documentation &amp; asset rights:</strong> Gameplay screenshots are captured directly from the live browser client and official Bork Games update showcases for editorial identification and commentary. Standard Pokédex reference sprites trace to the PokéAPI CC0 sprite repository (underlying Pokémon artwork © Nintendo, Creatures Inc., GAME FREAK, and The Pokémon Company, used strictly for species identification). No PMD SpriteCollab CC-BY-NC portrait packs are used anywhere in this section.</li>'
        '<li><strong>Edition separation:</strong> Facts, codes, and saves for Doofcraft Edition are kept strictly separate from our original PokéSurvivor (pokesurvivor.com) section.</li>'
        '</ul>'
        '</section>'
        '<section id="corrections" class="prose-narrow">'
        '<h2>Reporting Patch Changes</h2>'
        f'<p>Doofcraft ships frequent numbered updates (59 versions since October 2026). If a newer patch changes a Boss floor, Guild Challenge kill target, or held item value, send the page URL and in-game patch number via the <a href="{BASE}contact/">Contact page</a>.</p>'
        '</section>'
    )
    about_html = shell(
        f"{BASE}about/",
        "About This PokéSurvivor Doofcraft Guide | Megabonk.org",
        f"How Megabonk.org verifies PokéSurvivor Doofcraft Edition {meta['version']} stats ({c['pokemon_count']:,} entries, {c['forms_count']} forms), modes, and guild rules.",
        about_main,
        "/assets/poke-survivor-doof/promo/winter-camp-hero.webp",
        fmt="trust",
        trust=True,
    )

    contact_main = (
        '<h1>Contact — PokéSurvivor Doofcraft Guide</h1>'
        f'<p class="meta-line"><span>Megabonk.org · Updated {escape(meta["checked_date"])}</span></p>'
        '<section id="reach-us" class="prose-narrow">'
        '<h2>Send Guide Corrections or New Codes</h2>'
        f'<p>Email the Megabonk.org editorial team at <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a> to report a newly released Spinda’s Lucky Wheel code, a patch balance change past {escape(meta["version"])}, or a broken table entry in this section.</p>'
        '<ul>'
        '<li>Include the exact page URL on <code>megabonk.org/poke-survivor-doof/</code>.</li>'
        '<li>Note the Doofcraft version number shown in Settings and whether the issue appears in Solo, Co-op, Waves, Ultra Wilds, or Battle Tower.</li>'
        '<li>For game account logins, Discord OAuth linking, or billing/server issues, contact the game operator directly through the Privacy link on pokesurvivor.doofcraft.com—Megabonk.org cannot access game accounts.</li>'
        '</ul>'
        '</section>'
    )
    contact_html = shell(
        f"{BASE}contact/",
        "Contact — PokéSurvivor Doofcraft Guide | Megabonk.org",
        f"Report new Spinda's Lucky Wheel codes or {meta['version']} patch updates for the Megabonk.org PokéSurvivor Doofcraft guide.",
        contact_main,
        "/assets/poke-survivor-doof/promo/winter-camp-hero.webp",
        fmt="trust",
        trust=True,
    )

    e404_main = (
        '<h1>Page Not Found — PokéSurvivor Doofcraft Guide</h1>'
        '<p class="prose-narrow">That PokéSurvivor Doofcraft guide URL does not exist or has moved. Jump directly to one of our live v59 sections below:</p>'
        '<div class="info-grid">'
        f'<div class="info-card"><h3><a href="{BASE}">Doofcraft Guide Home</a></h3><p>Patch {escape(meta["version"])} hub and original vs Doofcraft comparison.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}tier-list/">Tier List ({c["pokemon_count"]:,} Dex)</a></h3><p>Search all {c["pokemon_count"]:,} Pokémon and {c["forms_count"]} Mega/Shadow forms.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}codes/">Spinda’s Lucky Wheel Codes</a></h3><p>Correct code redemption steps and free holiday rewards.</p></div>'
        f'<div class="info-card"><h3><a href="{BASE}modes/">Battle Tower &amp; Modes ({c["mode_count"]})</a></h3><p>Christmas Battle Tower, Ultra Wilds, Waves, and Raids.</p></div>'
        '</div>'
    )
    e404_html = shell(
        f"{BASE}404",
        "404 Page Not Found — PokéSurvivor Doofcraft Guide",
        "Page not found in the Megabonk.org PokéSurvivor Doofcraft Edition guide section.",
        e404_main,
        "/assets/poke-survivor-doof/promo/winter-camp-hero.webp",
        fmt="other",
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="poke-survivor-doof">PokéSurvivor Doofcraft tier list, Guild calculator, and guides</h2>'
        '<p>Updated 23 December 2026. The PokéSurvivor Doofcraft Edition 1,017-entry Dex filter, 71-form and 22-held-item tables, '
        'Guild War Token calculator, and Spinda’s Lucky Wheel code copy buttons run locally in your browser via '
        '<code>/assets/poke-survivor-doof/tools.js</code> with zero network calls and zero browser storage writes. '
        'Optional URL parameters such as ?pokemon=, ?tier=, ?category=, or ?kind= pre-select local table filters without collecting personal data '
        'or connecting to PokéSurvivor Doofcraft accounts or servers. '
        'Ordinary PokéSurvivor Doofcraft guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; '
        'section About, Contact, and 404 pages carry no advertising. External links to pokesurvivor.doofcraft.com and YouTube open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="poke-survivor-doof">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s = pat.sub(block, s, count=1)
    else:
        marker = "</main>" if "</main>" in s else "</body>"
        if marker not in s:
            raise RuntimeError("privacy-policy.html missing </main> or </body> anchor")
        new_s = s.replace(marker, block + "\n" + marker, 1)
    if new_s != s:
        f.write_bytes(new_s.replace("\r\n", "\n").replace("\n", eol).encode("utf-8"))


def sync_integrations_tools_script():
    """Update config/integrations.json in-place preserving order and change_reference date guard (SOP 00 §0.2.9)."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))

    tools_v = asset_hash("assets/poke-survivor-doof/tools.js")
    tools_src = f"/assets/poke-survivor-doof/tools.js?v={tools_v}"
    tools_pages = [
        "poke-survivor-doof/tier-list/index.html",
        "poke-survivor-doof/codes/index.html",
        "poke-survivor-doof/guilds/index.html",
        "poke-survivor-doof/gacha-and-items/index.html",
    ]
    entry = {
        "id": "poke-survivor-doof-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-23 PokéSurvivor Doofcraft /yanjiu local Dex/item filter, Guild Token calculator, and copy helper; zero network or storage.",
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
        if sv.get("id") == "poke-survivor-doof-tools":
            svcs[i] = entry
            replaced = True
            break
    if not replaced:
        svcs.append(entry)

    # Strict YYYY-MM-DD prefix guard on change_reference
    cur_ref = str(cfg.get("change_reference", ""))
    target_ref = "2026-12-23 PokéSurvivor Doofcraft GAME_HUB (/yanjiu): 7 ordinary AdSense pages + 4 local tools.js pages."
    if not cur_ref or cur_ref[:10] < "2026-12-23":
        cfg["change_reference"] = target_ref

    new_bytes = (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / "poke-survivor-doof").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_poke_survivor_doof.py (2026-12-23)."
                if qs else "No FAQPage schema applied on this page (2026-12-23)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if new_seo_bytes != raw_seo:
        seo_file.write_bytes(new_seo_bytes)

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'poke-survivor-doof').rglob('*.html')) "
            "if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
        ],
        cwd=ROOT,
        check=True,
    )

    # Preserve existing order in pages_list.txt (in-place update, append only if missing)
    pl = ROOT / "pages_list.txt"
    raw_pl = pl.read_bytes()
    pl_eol = b"\r\n" if b"\r\n" in raw_pl else b"\n"
    pl_text = raw_pl.decode("utf-8")
    want_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}modes/",
        f"{SITE}{BASE}guilds/",
        f"{SITE}{BASE}gacha-and-items/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol
        pl.write_bytes(raw_pl + add_bytes)


def self_test():
    """In-memory dynamic count mutation & dual-clock code regression assertions (SOP 00 §0.2.5 & §0.2.8, zero assert)."""
    data = load_data()
    codes_data = load_codes_data()
    pages_manifest = load_pages()
    email = load_contact_email()

    def check(cond, msg):
        if not cond:
            raise RuntimeError(f"self_test failed: {msg}")

    c0 = compute_counts(data)
    check(c0["pokemon_count"] == len(data["pokemon"]), "pokemon_count mismatch")
    check(c0["forms_count"] == len(data["forms"]), "forms_count mismatch")
    check(c0["held_item_count"] == len(data["held_items"]), "held_item_count mismatch")
    check(c0["guild_frame_count"] == len(data["guilds"]["earned_frames"]), "guild_frame_count mismatch")

    # 1. Mutate every key list by deleting 1 item and verify scoped HTML reflects mutated counts
    mut = copy.deepcopy(data)
    mut["pokemon"].pop()
    mut["forms"].pop()
    mut["held_items"].pop()
    mut["modes"].pop()
    mut["guilds"]["earned_frames"].pop()
    cm = compute_counts(mut)
    mut_codes = copy.deepcopy(codes_data)
    mut_codes["free_rewards"].pop()
    as_of_now = parse_as_of_dt("__UPDATED__", codes_data["updated"])

    home_mut, _ = build_home(mut, mut_codes, pages_manifest, as_of_now)
    tl_mut, _ = build_tier_list(mut)
    cd_mut, _ = build_codes(mut, mut_codes, as_of_now)
    md_mut, _ = build_modes(mut)
    gd_mut, _ = build_guilds(mut)
    gi_mut, _ = build_gacha_items(mut)
    about_mut, _, e404_mut = build_trust_and_404(mut, email)

    check(f'all {cm["pokemon_count"]:,} Pokémon, {cm["forms_count"]} Mega' in home_mut, "Home hero counts failed mutation")
    check(f'Among all {cm["forms_count"]} Mega, Fusion' in home_mut, "Home FAQ forms count failed mutation")
    check(f'Tier List &amp; {cm["pokemon_count"]:,} Pokémon Dex' in tl_mut, "Tier list H1 failed mutation")
    check(f'All {cm["forms_count"]} Mega, Shadow' in tl_mut, "Tier list forms H2 failed mutation")
    check(f'{cm["mode_count"]} Exclusive Modes' in md_mut, "Modes status pill failed mutation")
    check(f'All {cm["guild_frame_count"]} Earned Guild Frames' in gd_mut, "Guilds frames H2 failed mutation")
    check(f'Animated ({cm["guild_frame_animated"]})' in gd_mut and f'Static ({cm["guild_frame_static"]})' in gd_mut, "Guilds animated/static subcounts failed mutation (A01)")
    check(f'{len(mut_codes["free_rewards"])} Official Free Reward Sources' in cd_mut, "Codes free reward count failed mutation (A01)")
    check(f'All {cm["held_item_count"]} Held Items' in gi_mut, "Gacha/Items H2 failed mutation")
    check(f'All {cm["pokemon_count"]:,} Pokémon entries, {cm["forms_count"]} Mega' in about_mut, "About page counts failed mutation")
    check(f'Tier List ({cm["pokemon_count"]:,} Dex)' in e404_mut, "404 page count failed mutation")

    # 2. Dual-clock codes filter regression (realtime default, 0 active, active, event/creator categories, expired-before-expiry replay, overdue review_by, exact expiry)
    dt_realtime = parse_as_of_dt("__NOW__", codes_data["updated"])
    check(dt_realtime.tzinfo is not None and abs((datetime.datetime.now(datetime.timezone.utc) - dt_realtime).total_seconds()) < 10, "Default realtime UTC clock check failed (B03)")
    synthetic = {
        "updated": "2026-12-23",
        "version": "v59",
        "codes": [
            {"code": "WINTER-2026", "category": "event", "reward": "10 Tickets", "added": "2026-12-20", "expires_at": "2026-12-25T12:00:00Z", "review_by": "2026-12-24", "status": "expired"},
            {"code": "BORK-CREATOR", "category": "creator", "reward": "5 Tickets", "added": "2026-12-21", "expires_at": None, "review_by": "2026-12-28", "status": "active"},
            {"code": "FUTURE-2027", "category": "event", "reward": "500 Coins", "added": "2027-01-01", "expires_at": None, "review_by": "2027-01-10", "status": "active"},
        ],
        "free_rewards": codes_data["free_rewards"],
    }
    # 0 active in real data
    a0, _, _ = filter_codes(codes_data, parse_as_of_dt("2026-12-23", codes_data["updated"]))
    check(len(a0) == 0, "Real codes baseline should have 0 active")
    # Historical replay before added -> 0 active
    a_pre, _, _ = filter_codes(synthetic, parse_as_of_dt("2026-12-19", "2026-12-23"))
    check(len(a_pre) == 0, "Historical replay before added date failed")
    # Active window: even though WINTER-2026 is marked status='expired', historical replay before expires_at MUST treat it as active (B03)
    a_mid, e_mid, r_mid = filter_codes(synthetic, parse_as_of_dt("2026-12-23", "2026-12-23"))
    check(len(a_mid) == 2 and {x["code"] for x in a_mid} == {"WINTER-2026", "BORK-CREATOR"} and len(r_mid) == 0, "Historical replay before expires_at or creator/event filter failed (B03)")
    cd_mid, _ = build_codes(data, synthetic, parse_as_of_dt("2026-12-23", "2026-12-23"))
    check("Event Code" in cd_mid and "Creator Code" in cd_mid, "Event/Creator category badges missing in rendered codes page (B03)")
    # Overdue review_by (Dec 25 06:00Z -> still before expiry 12:00Z, past review_by Dec 24)
    a_ov, _, r_ov = filter_codes(synthetic, parse_as_of_dt("2026-12-25T06:00:00Z", "2026-12-23"))
    check(len(a_ov) == 2 and len(r_ov) == 1 and r_ov[0]["code"] == "WINTER-2026", "Overdue review_by flag failed")
    # Exact expiry boundary (expires_at <= as_of -> WINTER-2026 expired, BORK-CREATOR still active)
    a_exp, e_exp, _ = filter_codes(synthetic, parse_as_of_dt("2026-12-25T12:00:00Z", "2026-12-23"))
    check(len(a_exp) == 1 and a_exp[0]["code"] == "BORK-CREATOR" and len(e_exp) == 1 and e_exp[0]["code"] == "WINTER-2026", "Exact expiry boundary failed")
    # Rendered page reflects status_date separately from checked date on historical replay
    cd_hist, _ = build_codes(data, synthetic, parse_as_of_dt("2026-12-19", "2026-12-23"))
    check("Status as of 2026-12-19 (checked 2026-12-23)" in cd_hist, "Historical replay status/checked date decoupling failed")

    # 3. Full auditable formula & ROUND_HALF_UP verification across all 1,017 Pokemon and 18 Shadow entries (B01)
    def js_round(val, ndigits=0):
        d = Decimal(str(val))
        if ndigits == 0:
            return int(d.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return float(d.quantize(Decimal("1").scaleb(-ndigits), rounding=ROUND_HALF_UP))

    def compute_score_and_tier(peak_atk, peak_bst, speed, hp, defense):
        score = round(peak_atk * 45 + (peak_bst / 780) * 30 + (speed / 150) * 12 + (hp / 160) * 8 + (defense or 0) * 5, 1)
        if peak_atk >= 1.60 or (peak_atk >= 1.52 and peak_bst >= 670):
            tier = "S"
        elif peak_atk >= 1.42 or peak_bst >= 595:
            tier = "A"
        elif peak_atk >= 1.24 or peak_bst >= 485:
            tier = "B"
        else:
            tier = "C"
        return score, tier

    by_dex = {p["dex"]: p for p in data["pokemon"]}
    best_form = {}
    for fm in data["forms"]:
        d = fm["dex"]
        if d not in best_form or fm["attack"] > best_form[d]["attack"]:
            best_form[d] = fm

    shadow_checked = 0
    for p in data["pokemon"]:
        bf = best_form.get(p["dex"])
        exp_peak_atk = max(p["attack"], bf["attack"]) if bf else p["attack"]
        exp_peak_bst = max(p["bst"], bf["bst"]) if bf else p["bst"]
        check(p["peak_attack"] == exp_peak_atk, f"peak_attack mismatch for {p['slug']}")
        check(p["peak_bst"] == exp_peak_bst, f"peak_bst mismatch for {p['slug']}")
        exp_score, exp_tier = compute_score_and_tier(exp_peak_atk, exp_peak_bst, p["speed"], p["hp"], p["defense"])
        check(p["score"] == exp_score and p["tier"] == exp_tier, f"score/tier mismatch for {p['slug']}: got ({p['score']},{p['tier']}) vs ({exp_score},{exp_tier})")
        if p.get("form") == "shadow":
            base = by_dex[p["icon_dex"]]
            exp_hp = js_round(Decimal(str(base["hp"])) * Decimal("0.9"), 0)
            exp_atk = js_round(Decimal(str(base["attack"])) * Decimal("1.1"), 2)
            check(p["hp"] == exp_hp and p["attack"] == exp_atk, f"Shadow ROUND_HALF_UP mismatch for {p['slug']}: hp={p['hp']}/{exp_hp}, atk={p['attack']}/{exp_atk}")
            shadow_checked += 1
    check(shadow_checked == 18, f"Expected 18 shadow entries, checked {shadow_checked}")
    check(next(p for p in data["pokemon"] if p["slug"] == "charizard-shadow")["hp"] == 95, "Shadow Charizard HP must be 95")
    check(next(p for p in data["pokemon"] if p["slug"] == "bidoof-shadow")["attack"] == 1.05, "Shadow Bidoof ATK must be 1.05")

    print(
        f"SELF-TEST PASS: all 7 list/subcount mutations, 7 dual-clock/category code states, "
        f"18 Shadow ROUND_HALF_UP stats & {c0['pokemon_count']} score/tier derivations verified "
        f"({c0['pokemon_count']}->{cm['pokemon_count']} dex, {c0['forms_count']}->{cm['forms_count']} forms, "
        f"{c0['held_item_count']}->{cm['held_item_count']} items, {c0['mode_count']}->{cm['mode_count']} modes, "
        f"{c0['guild_frame_count']}->{cm['guild_frame_count']} frames)."
    )


def build(as_of_arg="__UPDATED__"):
    data = load_data()
    codes_data = load_codes_data()
    pages_manifest = load_pages()
    email = load_contact_email()
    as_of_dt = parse_as_of_dt(as_of_arg, codes_data["updated"])
    faq_map = {}

    home_html, home_qs = build_home(data, codes_data, pages_manifest, as_of_dt)
    tl_html, tl_qs = build_tier_list(data)
    cd_html, cd_qs = build_codes(data, codes_data, as_of_dt)
    md_html, md_qs = build_modes(data)
    gd_html, gd_qs = build_guilds(data)
    gi_html, gi_qs = build_gacha_items(data)
    bg_html, bg_qs = build_beginners_guide(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("poke-survivor-doof/index.html", home_html, home_qs),
        ("poke-survivor-doof/tier-list/index.html", tl_html, tl_qs),
        ("poke-survivor-doof/codes/index.html", cd_html, cd_qs),
        ("poke-survivor-doof/modes/index.html", md_html, md_qs),
        ("poke-survivor-doof/guilds/index.html", gd_html, gd_qs),
        ("poke-survivor-doof/gacha-and-items/index.html", gi_html, gi_qs),
        ("poke-survivor-doof/beginners-guide/index.html", bg_html, bg_qs),
        ("poke-survivor-doof/about/index.html", about_html, []),
        ("poke-survivor-doof/contact/index.html", contact_html, []),
        ("poke-survivor-doof/404.html", e404_html, []),
    ]
    for rel, _, qs in outputs:
        faq_map[rel] = qs

    # Pre-sync game-seo.json so write_html stays aligned
    from game_seo import candidates as seo_candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    seo_eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))
    for rel, html_doc, qs in outputs:
        cands = list(seo_candidates(html_doc))
        valid_qs = [q for q in qs if q in cands]
        seo["pages"][rel] = {
            "questions": valid_qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_poke_survivor_doof.py (2026-12-23)."
                if valid_qs else "No FAQPage schema applied on this page (2026-12-23)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", seo_eol).encode("utf-8")
    if new_seo_bytes != raw_seo:
        seo_file.write_bytes(new_seo_bytes)

    for rel, html_doc, _ in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html_doc, encoding="utf-8")

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "poke-survivor-doof"],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, "poke-survivor-doof")
    f404 = ROOT / "poke-survivor-doof/404.html"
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
    print(f"Built {len(outputs)} PokéSurvivor Doofcraft pages and synced manifest/SEO/pages_list/integrations.")


def main():
    ap = argparse.ArgumentParser(description="Build PokéSurvivor Doofcraft GAME_HUB on Megabonk.org.")
    ap.add_argument("--self-test", action="store_true", help="Run dynamic count & dual-clock tests without writing files.")
    ap.add_argument("--as-of", default="", help="Override clock ISO date/timestamp for dual-clock code filter.")
    ap.add_argument("--as-of-updated", action="store_true", help="Pin clock to codes_data.updated for deterministic CI builds.")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        if args.as_of_updated:
            as_of_arg = "__UPDATED__"
        elif args.as_of:
            as_of_arg = args.as_of
        else:
            as_of_arg = "__NOW__"
        build(as_of_arg=as_of_arg)


if __name__ == "__main__":
    main()
