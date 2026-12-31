#!/usr/bin/env python3
"""Build the Pokémon Survivors (pokemonsurvivors.com) GAME_HUB on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- Game data: data/pokemon-survivors-data.json
- Page manifest: data/pokemon-survivors-pages.json (synced via scripts/register_page.py)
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
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/pokemon-survivors/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
OFFICIAL = "https://www.pokemonsurvivors.com/en/"
REPO = "https://github.com/pedrobarretto/pokemon-survivors"

TYPE_DEX = {
    "Fire": 4, "Water": 7, "Grass": 1, "Normal": 133, "Electric": 25,
    "Poison": 92, "Flying": 16, "Ice": 363, "Rock": 246, "Bug": 123,
    "Dragon": 147, "Fighting": 66, "Steel": 374, "Ghost": 94, "Dark": 570,
    "Psychic": 63, "Ground": 104, "Fairy": 175,
}
ITEM_ICON_DEX = {
    "Muscle Band": 66, "Quick Claw": 25, "Wide Lens": 137, "Light Clay": 175,
    "Loaded Dice": 133, "Leftovers": 143, "Choice Scarf": 656, "Lucky Egg": 113,
    "Dowsing Machine": 81, "King's Rock": 60, "Toxic Orb": 92, "Assault Vest": 650,
    "Metronome": 35, "Power Herb": 1, "Scope Lens": 123, "Rocky Helmet": 448,
    "Razor Fang": 248, "Shell Bell": 848, "Charcoal": 4, "Mystic Water": 7,
    "Miracle Seed": 1, "Silk Scarf": 133, "Magnet": 25, "Poison Barb": 92,
    "Sharp Beak": 16, "Never-Melt Ice": 363, "Hard Stone": 246, "Silver Powder": 123,
    "Dragon Fang": 147, "Black Belt": 66, "Metal Coat": 374, "Spell Tag": 94,
    "Black Glasses": 570, "Twisted Spoon": 63, "Soft Sand": 104, "Fairy Feather": 175,
}
BOX_ICON_DEX = {
    "b01": 352, "b02": 133, "b03": 25, "b04": 175, "b05": 137, "b06": 363,
    "b07": 225, "b08": 361, "b09": 363, "b10": 225, "b11": 225, "b12": 225,
    "b13": 225, "b14": 151, "golden": 149,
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
    return json.loads((ROOT / "data/pokemon-survivors-data.json").read_text(encoding="utf-8"))


def load_pages():
    return json.loads((ROOT / "data/pokemon-survivors-pages.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def icon_rel(dex):
    rel = f"/assets/pokemon-survivors/icons/p-{dex}.webp"
    if (ROOT / rel.lstrip("/")).exists():
        return rel
    return "/assets/pokemon-survivors/icons/p-25.webp"


def px_img(dex, size=32, alt="", eager=False):
    rel = icon_rel(dex)
    load_attr = "" if eager else ' loading="lazy"'
    return f'<img class="px-icon px-{size}" src="{rel}" width="{size}" height="{size}" alt="{escape(alt, quote=True)}"{load_attr}>'


def frame_fig(rel_path, alt, caption="", eager=False):
    w, h = image_dims(rel_path)
    load_attr = "" if eager else ' loading="lazy"'
    return (
        f'<figure class="game-frame">'
        f'<img src="{rel_path}" width="{w}" height="{h}" alt="{escape(alt, quote=True)}"{load_attr}>'
        f'</figure>'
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
    """Derive every dynamic count strictly from data arrays (SOP 00 §0.2.5)."""
    tier_list = data["tier_list"]
    starters = data["starters"]
    move_evos = data["move_evolutions"]
    duo_moves = data["duo_moves"]
    held_items = data["held_items"]
    megas = data["megas"]
    legendaries = data["legendaries"]
    legend_paths = data["legend_paths"]
    builds = data["builds"]
    chalet_boxes = data["christmas"]["chalet_boxes"]
    dual_megas = [m for m in megas if m.get("dual_mega")]
    s_tier = [r for r in tier_list if r["tier"] == "S"]
    ranked_runs_sum = sum(r["total_runs"] for r in tier_list)
    return {
        "ranked_count": len(tier_list),
        "ranked_runs_sum": ranked_runs_sum,
        "starter_count": len(starters),
        "s_tier_count": len(s_tier),
        "move_evo_count": len(move_evos),
        "duo_move_count": len(duo_moves),
        "held_item_count": len(held_items),
        "universal_item_count": sum(1 for i in held_items if i["category"] == "Universal"),
        "family_item_count": sum(1 for i in held_items if i["category"] == "Move-Family"),
        "type_item_count": sum(1 for i in held_items if i["category"] == "Type-Boost"),
        "move_reaction_count": len(data.get("move_reactions", [])),
        "mega_count": len(megas),
        "dual_mega_count": len(dual_megas),
        "legendary_count": len(legendaries),
        "legend_path_count": len(legend_paths),
        "build_count": len(builds),
        "chalet_box_count": len(chalet_boxes),
    }


def parse_as_of_date(as_of_arg, updated_date):
    if not as_of_arg or as_of_arg == "__UPDATED__":
        return datetime.date.fromisoformat(updated_date)
    return datetime.date.fromisoformat(as_of_arg.strip()[:10])


def christmas_status_label(xmas, as_of_date, new_year=None):
    p_from = datetime.date.fromisoformat(xmas["party_from"])
    p_to = datetime.date.fromisoformat(xmas["party_to"])
    g_to = datetime.date.fromisoformat(xmas["grace_to"])
    ny_from = datetime.date.fromisoformat(new_year["gift_from"]) if new_year else None
    ny_to = datetime.date.fromisoformat(new_year["gift_to"]) if new_year else None
    ny_live = bool(ny_from and ny_to and ny_from <= as_of_date <= ny_to)
    if p_from <= as_of_date <= p_to:
        return f'No Code Box · Christmas Party Active ({xmas["party_from"]} to {xmas["party_to"]})'
    if p_to < as_of_date <= g_to:
        if ny_live:
            return f'No Code Box · New Year Gift (Jan 1–7) & Chalet Grace (through {xmas["grace_to"]})'
        return f'No Code Box · Chalet Grace Window (through {xmas["grace_to"]})'
    if ny_live:
        return f'No Code Box · New Year 2027 Gift Active ({new_year["gift_from"]} to {new_year["gift_to"]}) · Natal 2026 Event Concluded ({xmas["grace_to"]})'
    if as_of_date < p_from:
        return f'No Code Box · Christmas Party Scheduled ({xmas["party_from"]} to {xmas["party_to"]})'
    return f'No Code Box · Natal 2026 Event Concluded ({xmas["grace_to"]})'


def christmas_home_copy(xmas, as_of_date, new_year=None):
    p_from = datetime.date.fromisoformat(xmas["party_from"])
    p_to = datetime.date.fromisoformat(xmas["party_to"])
    g_to = datetime.date.fromisoformat(xmas["grace_to"])
    ny_from = datetime.date.fromisoformat(new_year["gift_from"]) if new_year else None
    ny_to = datetime.date.fromisoformat(new_year["gift_to"]) if new_year else None
    ny_live = bool(ny_from and ny_to and ny_from <= as_of_date <= ny_to)
    if p_from <= as_of_date <= p_to:
        return (
            "Christmas Party: Dec 22–25",
            "Christmas Party &amp; Iron Bundle (Dec 22–25)",
            "Double presents drop in every run through December 25 (Brasília time) while an Iron Bundle boss crashes at minute 6. Two separate December 25 prizes unlock: Delibird’s Chalet Golden Box (Dragonite Courier cosmetic, claimable until Jan 4) and the Community Tree goal (playable shiny Iron Bundle for everyone). There is no redeem-code box.",
        )
    if p_to < as_of_date <= g_to:
        if ny_live:
            return (
                "New Year 2027 Gift (Jan 1–7) · Chalet Grace: Through Jan 4",
                "Happy New Year 2027! Lobby Gift Box (Jan 1–7) &amp; Chalet Grace (Through Jan 4)",
                "Open the lobby Gifts card between January 1 and January 7 (your device clock, with or without an account) for a free Kecleon Egg, 1 Lure (2× wild shiny odds), and ₽2,027—plus midnight fireworks on January 1. Winter snow and lights packed away early, while uncollected Delibird’s Chalet boxes (1 per day + Golden Box) and Delibird’s stall stay open through January 4. There is no redeem-code box.",
            )
        return (
            "Chalet Grace: Through Jan 4 · Dec 31 Update",
            "Christmas Chalet Grace Window &amp; New Year 2027 Preview (Through Jan 4)",
            "The Dec 22–25 double-present Christmas Party has wrapped up, and the holiday grace period runs through January 4, 2027: uncollected Delibird’s Chalet boxes plus the Dec 25 Golden Box (Dragonite Courier cosmetic) remain open, and the Jan 1–7 New Year 2027 Gift Box (Kecleon Egg, 1 Lure &amp; ₽2,027) opens in the lobby with or without an account. There is no redeem-code box.",
        )
    if ny_live:
        return (
            "New Year 2027 Gift (Jan 1–7) · Natal 2026 Archived",
            "New Year 2027 Lobby Gift Box (Through Jan 7) &amp; Holiday Archive",
            "The Natal 2026 Chalet grace window ended on January 4, 2027, while the New Year 2027 Gift Box (Kecleon Egg, 1 Lure &amp; ₽2,027—no account required) stays open in the lobby Gifts card through January 7 on your device clock. Pokémon Survivors still has no redeem-code box.",
        )
    if as_of_date < p_from:
        return (
            "Christmas Party: Starts Dec 22",
            "Christmas Party &amp; Iron Bundle (Dec 22–25)",
            "Delibird’s Chalet daily boxes are open, with the Dec 22–25 Christmas Party bringing double run presents, the 6-minute Iron Bundle boss, the Dec 25 Golden Box, and the Community Tree shiny Iron Bundle unlock. There is no redeem-code box.",
        )
    return (
        "Natal 2026 Archived · No Code Box",
        "Natal 2026 &amp; New Year 2027 Holiday Archive",
        "The Natal 2026 Delibird’s Chalet grace window (Jan 4) and New Year 2027 Gift Box (Jan 7) have ended. Pokémon Survivors still has no redeem-code box—review the archived rewards, per-Pokémon Mastery milestones, and permanent free ₽ progression below.",
    )


def shell(path, title, desc, main_html, og_img, *, fmt="other", hub=False, tools=False, trust=False, error=False):
    theme_v = asset_hash("assets/pokemon-survivors/theme.css")
    layout_v = asset_hash("assets/guide-article-layout.css")
    css_links = [
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">',
        f'<link rel="stylesheet" href="/assets/pokemon-survivors/theme.css?v={theme_v}">',
    ]
    if hub:
        hub_v = asset_hash("assets/pokemon-survivors/hub.css")
        css_links.append(f'<link rel="stylesheet" href="/assets/pokemon-survivors/hub.css?v={hub_v}">')

    extra_scripts = []
    if tools:
        tools_v = asset_hash("assets/pokemon-survivors/tools.js")
        extra_scripts.append(f'<script src="/assets/pokemon-survivors/tools.js?v={tools_v}" defer></script>')
    if not trust and not error:
        extra_scripts.append(AD)

    canon = f"{SITE}{path}"
    robots = '<meta name="robots" content="noindex, follow">' if error else ""
    body_cls = "pokemon-survivors-theme pokemon-survivors-hub guide-layout" if hub else "pokemon-survivors-theme pokemon-survivors-guide guide-layout"
    main_cls = "hub-main" if hub else "guide-main"

    header = (
        '<a class="skip-link" href="#main-content">Skip to main content</a>'
        '<header class="site-header">'
        '<div class="header-inner">'
        f'<a class="site-brand" href="{BASE}">'
        '<img src="/assets/pokemon-survivors/logo.svg" width="34" height="34" alt="">'
        '<span>Pokémon Survivors<span class="brand-sub">Guide &amp; Wiki</span></span>'
        '</a>'
        '<nav class="desktop-nav" aria-label="Pokémon Survivors sections"></nav>'
        '<details class="nav-drawer"><summary>Menu</summary>'
        '<nav class="mobile-links" aria-label="Pokémon Survivors mobile sections"></nav>'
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
        f'{robots}\n'
        f'<link rel="canonical" href="{escape(canon, quote=True)}">\n'
        '<link rel="icon" href="/assets/pokemon-survivors/logo.svg" type="image/svg+xml">\n'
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


def build_home(data, pages_manifest, as_of_date=None):
    meta = data["meta"]
    c = compute_counts(data)
    if as_of_date is None:
        as_of_date = parse_as_of_date("__UPDATED__", meta["checked_date"])
    hero_xmas_pill, event_band_h2, event_band_p = christmas_home_copy(data["christmas"], as_of_date, data.get("new_year"))
    s_tier = [r for r in data["tier_list"] if r["tier"] == "S"]
    hero_w, hero_h = image_dims("/assets/pokemon-survivors/promo/hero-aurora.webp")

    stier_pills = "".join(
        f'<a class="ps-stier-pill" href="{BASE}tier-list/?pokemon={r["slug"]}#tier-{r["slug"]}">'
        f'{px_img(r["dex"], 32, alt="", eager=True)}'
        f'<span><strong>#{r["rank"]} {escape(r["name"])}</strong>'
        f'<span>{escape(r["score"])} · N:{r["normal"]["win_pct"]}%</span></span></a>'
        for r in s_tier
    )

    # 6 core task cards from manifest (2 lead spotlights + 4 utility cards)
    card_stats = {
        "tier-list": f'{c["ranked_count"]} ranked · {c["starter_count"]} starters',
        "evolutions": f'{c["move_evo_count"]} evolutions · {c["held_item_count"]} items',
        "builds": f'{c["build_count"]} full 6-move loadouts',
        "legendaries-and-megas": f'{c["mega_count"]} Megas · {c["legendary_count"]} bosses',
        "codes": f'New Year Gift + {c["chalet_box_count"]} Chalet gifts',
        "beginners-guide": "7 modes · Co-op Queue & Lab",
    }
    card_pages = sorted([p for p in pages_manifest["pages"] if p.get("card")], key=lambda x: x["card"])
    cards_html = []
    for idx, p in enumerate(card_pages):
        slug = p["slug"]
        lead_cls = " is-lead" if idx < 2 else ""
        thumb_path = f"/assets/pokemon-survivors/{p['thumb']}"
        sz = 48 if idx < 2 else 40
        cards_html.append(
            f'<a class="hub-entry-card{lead_cls}" href="{BASE}{slug}/">'
            f'<div class="hub-entry-top">'
            f'<img class="px-icon px-{sz}" src="{thumb_path}" width="{sz}" height="{sz}" alt=""{" " if idx < 2 else " loading=\"lazy\""}>'
            f'<h3>{escape(p["title"].split(":")[0].replace("Pokémon Survivors ", ""))}</h3>'
            f'</div>'
            f'<p>{escape(p["blurb"])}</p>'
            f'<span class="hub-entry-stat">{escape(card_stats.get(slug, "Open guide"))} →</span>'
            f'</a>'
        )

    updates_html = "".join(
        f'<li><span class="update-date">{escape(u["date"])}</span>'
        f'<a href="{BASE}{u["slug"]}/"><strong>{escape(u["slug"].replace("-", " ").title())}</strong></a> — {escape(u["text"])}</li>'
        for u in pages_manifest["updates"]
    )

    # Top 6 evolution preview rows
    evo_preview = "".join(
        f'<tr><td><strong>{escape(e["base_move"])}</strong> (Lv {e["max_lv"]})</td>'
        f'<td>{escape(e["item"])}</td>'
        f'<td><span class="cell-entity">{px_img(TYPE_DEX.get(e["type"], 25), 32, alt="")}<strong>{escape(e["evolved_move"])}</strong></span></td></tr>'
        for e in data["move_evolutions"][:6]
    )

    by_section = {}
    for p in pages_manifest["pages"]:
        if p.get("section") and not p.get("plain"):
            by_section.setdefault(p["section"], []).append(p)

    groups_html = []
    for grp in pages_manifest["hub_groups"]:
        links = []
        for sec in grp["sections"]:
            for p in by_section.get(sec, []):
                links.append(f'<li><a href="{BASE}{p["slug"]}/">{escape(p["title"])} →</a></li>')
        groups_html.append(
            f'<article class="hub-group-card"><h3>{escape(grp["title"])}</h3>'
            f'<p>{escape(grp["note"])}</p>'
            f'<ul class="hub-group-links">{"".join(links)}</ul></article>'
        )

    faqs = [
        (item["q"], item["a"].replace("[[total_runs]]", f'{c["ranked_runs_sum"]:,}'))
        for item in pages_manifest["faq"]
    ]

    main_html = (
        '<section class="ps-hero-band">'
        '<div class="ps-hero-inner">'
        '<div class="ps-hero-copy">'
        '<div class="ps-status-strip">'
        '<span class="meta-pill">Free Browser · PC &amp; Mobile</span>'
        f'<span class="meta-pill gold">{escape(hero_xmas_pill)}</span>'
        f'<span class="meta-pill">Updated {meta["checked_date"]} · Unofficial</span>'
        '</div>'
        '<h1>Pokémon Survivors Guide &amp; Wiki</h1>'
        f'<p class="ps-hero-lead">Interactive tier list ({c["ranked_count"]} ranked families from {c["ranked_runs_sum"]:,} runs), all {c["move_evo_count"]} move evolutions, {c["held_item_count"]} held items, {c["mega_count"]} Mega Evolutions, {c["legendary_count"]} Legend Mode bosses, and Delibird’s Chalet rewards for Pedro Barretto’s browser game.</p>'
        '<div class="ps-hero-actions">'
        f'<a class="ps-btn ps-btn-primary" href="{BASE}tier-list/">Open Tier List ({c["ranked_count"]})</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}evolutions/">Move Evolutions ({c["move_evo_count"]})</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{OFFICIAL}" target="_blank" rel="noopener noreferrer">Play Official Game ↗</a>'
        '</div>'
        '</div>'
        '<figure class="ps-hero-visual">'
        f'<img src="/assets/pokemon-survivors/promo/hero-aurora.webp" width="{hero_w}" height="{hero_h}" alt="Pokémon Survivors winter aurora title screen with pixel Pokémon walking on snowfield paths">'
        '</figure>'
        '</div>'
        '<div class="ps-stier-strip">'
        f'<div class="ps-stier-head"><h2 class="ps-stier-title">Current S-Tier Leaders ({c["s_tier_count"]} Pokémon · {c["ranked_runs_sum"]:,} Tracked Runs)</h2>'
        f'<a href="{BASE}tier-list/?tier=S">Filter all {c["ranked_count"]} entries →</a></div>'
        f'<div class="ps-stier-row">{stier_pills}</div>'
        '</div>'
        '</section>'
        '<div class="hub-wrap">'
        '<section id="guides" data-hub-entries>'
        '<h2>Core Tools &amp; Guides</h2>'
        f'<div class="hub-entries-grid">{"".join(cards_html)}</div>'
        '</section>'
        '<section class="ps-event-band">'
        '<div>'
        f'<h2>{event_band_h2}</h2>'
        f'<p>{event_band_p}</p>'
        f'<a class="ps-btn ps-btn-primary" href="{BASE}codes/">See New Year Gift &amp; {c["chalet_box_count"]} Chalet Boxes</a>'
        '</div>'
        '<div class="ps-event-pills">'
        '<div class="ps-event-box"><strong>New Year Gift (Jan 1–7)</strong>Kecleon Egg + 1 Lure + ₽2,027 in lobby (no account needed)</div>'
        '<div class="ps-event-box"><strong>Midnight Fireworks (Jan 1)</strong>60-second sky show in lobby &amp; Poké Realm (local clock)</div>'
        '<div class="ps-event-box"><strong>Chalet Grace (Through Jan 4)</strong>1 late box/day + Golden Box + shiny Iron Bundle; snow packed away</div>'
        '<div class="ps-event-box"><strong>Looking for Codes?</strong>No code box here — PokéSurvivor &amp; Burst links inside</div>'
        '</div>'
        '</section>'
        '<div class="hub-split">'
        '<section class="hub-panel">'
        f'<h2>Quick Move Evolution Preview ({c["move_evo_count"]} Total)</h2>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Base Move</th><th>Held Item</th><th>Evolved Move</th></tr></thead>'
        f'<tbody>{evo_preview}</tbody></table></div>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}evolutions/">Search All {c["move_evo_count"]} Evolutions &amp; {c["duo_move_count"]} Duo Moves →</a>'
        '</section>'
        '<section class="hub-panel">'
        '<h2>Latest Updates</h2>'
        f'<ul class="update-list">{updates_html}</ul>'
        '</section>'
        '</div>'
        '<section id="all-sections">'
        '<h2>Browse by Category</h2>'
        f'<div class="hub-groups-grid">{"".join(groups_html)}</div>'
        '</section>'
        '<section class="prose">'
        '<h2>About Pokémon Survivors</h2>'
        '<p>Pokémon Survivors is a free browser roguelite created by Pedro Barretto in Brazil (with no in-run ads; only a temporary Dec 23–25 lobby holiday ad beside Santa and Delibird that closes in one tap and gives no in-game items). You pick one of 27 starters (or unlock 177 egg/Safari families and 63 Legend Mode bosses), auto-fire up to 6 moves at once for 15 minutes until Mewtwo appears, and push Endless Mode against Arceus. If you landed here searching for JPTER78’s ticket-gacha game or ClessioTV’s downloadable client, jump straight to our <a href="/poke-survivor/">PokéSurvivor wiki</a> or <a href="/pokemon-survivor-burst/">Pokémon Survivor Burst hub</a>.</p>'
        '</section>'
        f'{faq_section(faqs)}'
        '</div>'
    )

    title = "Pokémon Survivors Wiki: Tier List, Evolutions & Builds"
    desc = (
        f"Pokémon Survivors (pokemonsurvivors.com) wiki: {c['ranked_count']}-family tier list, "
        f"{c['move_evo_count']} move evolutions, {c['mega_count']} Megas, {c['build_count']} builds & {c['chalet_box_count']} Chalet gifts."
    )
    return shell(BASE, title, desc, main_html, "/assets/pokemon-survivors/promo/hero-aurora.webp", fmt="hub", hub=True), [q for q, _ in faqs]


def build_tier_list(data):
    meta = data["meta"]
    c = compute_counts(data)
    rows = data["tier_list"]

    # Tier Grid (S/A/B/C/D) directly above H2
    tier_blocks = []
    for t in ["S", "A", "B", "C", "D"]:
        group = [r for r in rows if r["tier"] == t]
        chips = "".join(
            f'<a class="tier-chip" href="#tier-{r["slug"]}">'
            f'{px_img(r["dex"], 32, alt="", eager=(t == "S"))}'
            f'<span>{escape(r["name"])} <span class="chip-sub">{escape(r["score"])}</span></span></a>'
            for r in group
        )
        tier_blocks.append(
            f'<div class="tier-row"><div class="tier-label tier-{t}">{t}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    tier_grid_html = f'<div class="tier-grid">{"".join(tier_blocks)}</div>'

    # Full 86-row sortable/filterable table
    table_rows = []
    for r in rows:
        n_pct = r["normal"]["win_pct"] if r["normal"]["win_pct"] is not None else -1
        h_pct = r["hard"]["win_pct"] if r["hard"]["win_pct"] is not None else -1
        nm_pct = r["nightmare"]["win_pct"] if r["nightmare"]["win_pct"] is not None else -1
        starter_flag = "starter" if r["is_starter"] else "egg"
        starter_badge = ' <span class="type-tag">Starter</span>' if r["is_starter"] else ""
        n_str = f'{r["normal"]["win_pct"]}% ({r["normal"]["runs"]})' if r["normal"]["win_pct"] is not None else "—"
        h_str = f'{r["hard"]["win_pct"]}% ({r["hard"]["runs"]})' if r["hard"]["win_pct"] is not None else "—"
        nm_str = f'{r["nightmare"]["win_pct"]}% ({r["nightmare"]["runs"]})' if r["nightmare"]["win_pct"] is not None else "—"
        table_rows.append(
            f'<tr id="tier-{r["slug"]}" data-row="1" data-slug="{r["slug"]}" data-tier="{r["tier"]}" data-pool="{starter_flag}" '
            f'data-sort-rank="{r["rank"]}" data-sort-score="{r["score_num"]}" data-sort-normal="{n_pct}" '
            f'data-sort-hard="{h_pct}" data-sort-nightmare="{nm_pct}" data-sort-avg="{r["avg_min"]}">'
            f'<td>#{r["rank"]}</td>'
            f'<th scope="row"><span class="cell-entity">{px_img(r["dex"], 32, alt="")}{escape(r["name"])}{starter_badge}</span></th>'
            f'<td><span class="tier-badge tier-{r["tier"]}">{r["tier"]}</span></td>'
            f'<td><strong>{escape(r["score"])}</strong></td>'
            f'<td>{n_str}</td>'
            f'<td>{h_str}</td>'
            f'<td>{nm_str}</td>'
            f'<td>{r["avg_min"]:.1f}m</td>'
            f'</tr>'
        )
    table_rows.append(
        f'<tr class="empty-row" data-empty-row hidden><td colspan="8">No Pokémon matched your filters. Click Reset to view all {c["ranked_count"]} ranked entries.</td></tr>'
    )

    # Best starters table (all 27 starters with region, evolution line, and tracked rank if present)
    rank_by_name = {r["name"].lower(): r for r in rows}
    starter_rows = []
    for s in data["starters"]:
        tr_info = rank_by_name.get(s["name"].lower())
        tier_cell = f'<span class="tier-badge tier-{tr_info["tier"]}">{tr_info["tier"]}</span> (#{tr_info["rank"]} · {tr_info["score"]})' if tr_info else "Unranked"
        starter_rows.append(
            f'<tr><th scope="row"><span class="cell-entity">{px_img(s["dex"], 32, alt="")}{escape(s["name"])}</span></th>'
            f'<td>{escape(s["region"])}</td>'
            f'<td>{escape(" → ".join(s["line"]))}</td>'
            f'<td>Lv {s["evolve_at"][0]} / Lv {s["evolve_at"][1]}</td>'
            f'<td>{tier_cell}</td></tr>'
        )

    # Compute starter Nightmare leaders dynamically from tier_list so prose matches table 100%
    starter_nm = sorted(
        [r for r in rows if r["is_starter"] and r["nightmare"]["win_pct"] is not None],
        key=lambda x: (x["nightmare"]["win_pct"], x["score_num"]),
        reverse=True,
    )
    nm_top_str = ", ".join(
        f'{r["name"]} ({r["nightmare"]["win_pct"]}% across {r["nightmare"]["runs"]} runs, #{r["rank"]})'
        for r in starter_nm[:4]
    )

    faqs = [
        (
            "Who are the best starters in Pokémon Survivors for Nightmare mode?",
            f"By tracked Nightmare win rate among the {c['starter_count']} starters, the top four are {nm_top_str}.",
        ),
        (
            f"How are the {c['ranked_count']} ranked families and {c['ranked_runs_sum']:,} runs counted?",
            f"The official 30-day snapshot through {meta['tier_snapshot_date']} aggregates exactly {c['ranked_runs_sum']:,} finished standard-mode runs across all {c['ranked_count']} qualifying families (families with fewer than 50 tracked runs sit in the unranked '?' bucket). Endless runs count as Mewtwo wins.",
        ),
        (
            "Are Legend Mode Pokémon included in this Tier List?",
            "No. The official PostHog run-end snapshot tracks standard-mode starters and egg families against Mewtwo, excluding Daily Challenge and Legend Mode. Check our Legendaries & Megas guide for the 63 Legend Mode picks.",
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon Survivors Tier List &amp; Best Starters ({c["ranked_count"]} Ranked)</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span>'
        f'<span class="meta-pill gold">Official Run Data · {c["ranked_runs_sum"]:,} Runs (30d to {meta["tier_snapshot_date"]})</span></p>'
        '<div class="answer">'
        f'<p>Ranked by Mewtwo clear rate across Normal, Hard, and Nightmare ({c["ranked_runs_sum"]:,} tracked runs across {c["ranked_count"]} qualifying families): <strong>Chespin (2.82×)</strong>, <strong>Spheal (2.71×)</strong>, and <strong>Larvitar (2.25×)</strong> lead S-Tier.</p>'
        '</div>'
        f'<div id="tier-explorer" data-filter-widget data-deeplink-param="pokemon" data-count-unit="ranked families">'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="tl-q">Search Pokémon</label><input id="tl-q" type="search" data-filter-search placeholder="e.g. Chespin, Spheal, Gengar..."></div>'
        '<div class="filter-field"><label for="tl-tier">Tier</label><select id="tl-tier" data-filter-key="tier"><option value="all">All Tiers (S–D)</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option><option value="D">D-Tier</option></select></div>'
        f'<div class="filter-field"><label for="tl-pool">Pool</label><select id="tl-pool" data-filter-key="pool"><option value="all">Starters + Eggs ({c["ranked_count"]})</option><option value="starter">{c["starter_count"]} Starters Only</option><option value="egg">Egg / Safari Families Only</option></select></div>'
        '<div class="filter-field"><label for="tl-sort">Sort By</label><select id="tl-sort" data-filter-sort><option value="rank:asc">Overall Rank (#1 first)</option><option value="nightmare:desc">Nightmare Win % (High–Low)</option><option value="hard:desc">Hard Win % (High–Low)</option><option value="normal:desc">Normal Win % (High–Low)</option><option value="avg:desc">Avg. Minute Reached</option></select></div>'
        '</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {c["ranked_count"]} of {c["ranked_count"]} ranked families</span><button type="button" class="filter-reset" data-filter-reset>Reset filters</button></div>'
        f'{tier_grid_html}'
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#goal-picks">Best Picks by Goal</a>'
        f'<a href="#full-table">All {c["ranked_count"]} Ranked Stats</a>'
        f'<a href="#starters">All {c["starter_count"]} Starters</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        '<section id="goal-picks">'
        '<h2>Best Pokémon by Goal</h2>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead><tbody>'
        '<tr><td><strong>First Clear (Normal)</strong></td><td>Larvitar (91%), Chespin (90%), Charcadet (86%), Spheal (85%)</td><td>Top S-Tier Normal clear rates (A-Tier Smeargle 95% and Scraggy 94% also clear reliably; Bulbasaur 78% and Chikorita 79% are safe backup starters).</td><td>Slower base speed until you pick Choice Scarf or Trailblaze.</td></tr>'
        '<tr><td><strong>Hard Mode Farming</strong></td><td>Larvitar (64%), Charcadet (64%), Spheal (57%)</td><td>Highest Hard win rates in the 30-day dataset with reliable mid-run scaling.</td><td>Larvitar needs careful spacing before reaching Lv 28 Tyranitar.</td></tr>'
        '<tr><td><strong>Nightmare Clear</strong></td><td>Chespin (37%), Spheal (37%), Porygon (23%)</td><td>Armor, sustain, and freeze control survive Nightmare’s 1.8× HP and 2× damage taken scaling (Porygon posts 23% across 31 Nightmare runs).</td><td>Requires locking defensive passives (Leftovers / Assault Vest) before Minute 10.</td></tr>'
        '<tr><td><strong>Best Egg Families</strong></td><td>Spheal, Larvitar, Charcadet, Porygon, Toxel</td><td>Five of the seven S-Tier slots are egg-hatched lines rather than default starters.</td><td>Must hatch eggs with run steps or catch them in the Safari Zone first.</td></tr>'
        '</tbody></table></div>'
        '</section>'
        '<section id="full-table" class="wide-block">'
        f'<h2>All {c["ranked_count"]} Ranked Families — Normal, Hard &amp; Nightmare Stats</h2>'
        '<div class="table-wrap"><table class="data-table" data-filter-table><thead><tr><th>#</th><th>Pokémon</th><th>Tier</th><th>Score</th><th>Normal</th><th>Hard</th><th>Nightmare</th><th>Avg Min</th></tr></thead>'
        f'<tbody>{"".join(table_rows)}</tbody></table></div>'
        '</section>'
        '</div>'
        '<section id="starters">'
        f'<h2>All {c["starter_count"]} Starters (Kanto to Paldea)</h2>'
        '<p>Every starter line evolves at Lv 12 and Lv 28 during a run. Compare their region, full evolution line, and real-run tier placement below, or jump to our <a href="/pokemon-survivors/builds/">complete builds page</a> for 6-move loadouts.</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Starter</th><th>Region</th><th>Evolution Line</th><th>Evo Levels</th><th>Current Tier</th></tr></thead>'
        f'<tbody>{"".join(starter_rows)}</tbody></table></div>'
        f'{frame_fig("/assets/pokemon-survivors/frames/charmander-live-combat.webp", "Charmander fighting wild Pokémon in a live Pokémon Survivors aurora snowfield run with 6 move slots and 6 held item slots visible", "Live standard-mode HUD showing the 6 move slots, 6 held item slots, and Special gauge.")}'
        '</section>'
        f'{faq_section(faqs)}'
        '<section class="related-tasks" data-reg></section>'
    )

    title = f"Pokémon Survivors Tier List & Best Starters ({c['ranked_count']} Ranked)"
    desc = (
        f"Filter all {c['ranked_count']} ranked Pokémon Survivors families and {c['starter_count']} starters by Normal, Hard, "
        f"and Nightmare clear rate from {meta['tier_total_runs']:,} official runs."
    )
    return shell(f"{BASE}tier-list/", title, desc, main_html, "/assets/pokemon-survivors/frames/charmander-live-combat.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def build_evolutions(data):
    meta = data["meta"]
    c = compute_counts(data)
    evos = data["move_evolutions"]
    duos = data["duo_moves"]
    items = data["held_items"]

    types_list = sorted({e["type"] for e in evos if e["type"]})
    items_list = sorted({e["item"] for e in evos if e["item"]})

    evo_rows = []
    for e in evos:
        tdex = TYPE_DEX.get(e["type"], 25)
        evo_rows.append(
            f'<tr id="evo-{e["slug"]}" data-row="1" data-slug="{e["slug"]}" '
            f'data-type="{escape(e["type"], quote=True)}" data-item="{escape(e["item"], quote=True)}" '
            f'data-sort-name="{escape(e["evolved_move"], quote=True)}" data-sort-base="{escape(e["base_move"], quote=True)}">'
            f'<th scope="row"><span class="cell-entity">{px_img(tdex, 32, alt="")}<strong>{escape(e["evolved_move"])}</strong></span></th>'
            f'<td>{escape(e["base_move"])} <small>(Lv {e["max_lv"]})</small></td>'
            f'<td><a href="#item-{re.sub(r"[^a-z0-9]+", "-", e["item"].lower()).strip("-")}">{escape(e["item"])}</a></td>'
            f'<td><span class="type-tag">{escape(e["type"])}</span></td>'
            f'<td>{escape(e["effect"])}</td>'
            f'</tr>'
        )
    evo_rows.append(
        f'<tr class="empty-row" data-empty-row hidden><td colspan="5">No move evolutions matched your search. Click Reset to show all {c["move_evo_count"]} recipes.</td></tr>'
    )

    duo_rows = []
    for d in duos:
        tdex = TYPE_DEX.get(d["types"][0], 25) if d["types"] else 25
        badges = " + ".join(f'<span class="type-tag">{escape(t)}</span>' for t in d["types"])
        duo_rows.append(
            f'<tr><th scope="row"><span class="cell-entity">{px_img(tdex, 32, alt="")}<strong>{escape(d["name"])}</strong></span></th>'
            f'<td>{badges}</td><td>{escape(d["effect"])}</td></tr>'
        )

    item_rows = []
    for it in items:
        idex = ITEM_ICON_DEX.get(it["name"], 25)
        if it["evolves"]:
            evos_str = ", ".join(it["evolves"])
        elif it.get("family"):
            evos_str = f'Lv 3 {it["family"]} reaction (not in Arena)'
        else:
            evos_str = "Stat passive only"
        item_rows.append(
            f'<tr id="item-{it["slug"]}" data-row="1" data-slug="{it["slug"]}" data-cat="{escape(it["category"], quote=True)}" data-sort-name="{escape(it["name"], quote=True)}">'
            f'<th scope="row"><span class="cell-entity">{px_img(idex, 32, alt="")}<strong>{escape(it["name"])}</strong></span></th>'
            f'<td><span class="type-tag">{escape(it["category"])}</span></td>'
            f'<td>Lv {it["max_lv"]}</td>'
            f'<td>{escape(it["effect"])}</td>'
            f'<td>{escape(evos_str)}</td>'
            f'</tr>'
        )
    item_rows.append(
        f'<tr class="empty-row" data-empty-row hidden><td colspan="5">No held items matched. Click Reset to show all {c["held_item_count"]} items.</td></tr>'
    )

    reaction_rows = "".join(
        f'<tr id="reaction-{r["slug"]}">'
        f'<th scope="row"><span class="cell-entity">{px_img(ITEM_ICON_DEX.get(r["item"], 25), 32, alt="")}'
        f'<a href="#item-{r["slug"]}"><strong>{escape(r["item"])}</strong></a></span></th>'
        f'<td><span class="type-tag">{escape(r["family"])}</span></td>'
        f'<td>{escape(r["reaction"])}</td>'
        f'<td><small>{escape(r["moves"])}</small></td>'
        f'</tr>'
        for r in data.get("move_reactions", [])
    )

    type_opts = "".join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in types_list)
    item_opts = "".join(f'<option value="{escape(i, quote=True)}">{escape(i)}</option>' for i in items_list)

    faqs = [
        (
            "Do I need to max out the held item to evolve a move or trigger a move reaction?",
            "For Lv 8 move evolutions, no—your base move must reach Lv 8 while the paired held item only needs to be equipped at Lv 1+. By contrast, the four Move-Family items added on Dec 31, 2026 (Scope Lens, Rocky Helmet, Razor Fang, Shell Bell) must reach max level (Lv 3) to trigger their move reactions, which also work on signature and TM moves.",
        ),
        (
            "Can one held item evolve two different moves in the same run?",
            "Yes. Every type-boosting item (such as Charcoal, Mystic Water, or Miracle Seed) pairs with up to two moves of its type, so holding Charcoal lets you evolve both Ember (Flamethrower) and Fire Spin (Fire Blast) using a single passive slot.",
        ),
        (
            "How do Duo Moves trigger?",
            f"Max out or evolve two moves whose types match one of the {c['duo_move_count']} dual-type recipes below. A golden fusion card then merges both into one Duo Move (scaling up to Lv 5), freeing the second move slot—limited to 1 Duo Move per run, and Poké Balls never fuse moves automatically.",
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon Survivors Move Evolutions ({c["move_evo_count"]}), Duo Moves &amp; Held Items</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span>'
        f'<span class="meta-pill">{c["move_evo_count"]} Evolutions · {c["duo_move_count"]} Duo Moves · {c["held_item_count"]} Held Items</span></p>'
        '<div class="answer">'
        f'<p>Every Pokémon Survivors move evolves Vampire Survivors–style: level a base move to <strong>Lv 8</strong> while holding its paired passive item. Search all <strong>{c["move_evo_count"]} move evolutions</strong>, <strong>{c["duo_move_count"]} dual-type Duo Move recipes (8 Duo Moves)</strong>, <strong>{c["held_item_count"]} held items</strong> ({c["universal_item_count"]} universal + {c["family_item_count"]} Move-Family reaction items + {c["type_item_count"]} type boosters), and all <strong>{c["move_reaction_count"]} Lv 3 move reactions</strong> below.</p>'
        '</div>'
        '<section id="evolutions-db" class="wide-block" data-filter-widget data-deeplink-param="move" data-count-unit="move evolutions">'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="ev-q">Search Move or Effect</label><input id="ev-q" type="search" data-filter-search placeholder="e.g. Flamethrower, Blizzard, Charcoal..."></div>'
        f'<div class="filter-field"><label for="ev-type">Move Type</label><select id="ev-type" data-filter-key="type"><option value="all">All Types</option>{type_opts}</select></div>'
        f'<div class="filter-field"><label for="ev-item">Paired Held Item</label><select id="ev-item" data-filter-key="item"><option value="all">All Paired Items</option>{item_opts}</select></div>'
        '<div class="filter-field"><label for="ev-sort">Sort</label><select id="ev-sort" data-filter-sort><option value="name:asc">Evolved Move (A–Z)</option><option value="base:asc">Base Move (A–Z)</option></select></div>'
        '</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {c["move_evo_count"]} of {c["move_evo_count"]} move evolutions</span><button type="button" class="filter-reset" data-filter-reset>Reset filters</button></div>'
        '<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#evolutions-db">All {c["move_evo_count"]} Evolutions</a>'
        f'<a href="#duo-moves">{c["duo_move_count"]} Duo Recipes</a>'
        f'<a href="#held-items">All {c["held_item_count"]} Held Items</a>'
        f'<a href="#move-reactions">{c["move_reaction_count"]} Move Reactions</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        f'<h2>All {c["move_evo_count"]} Move Evolution Recipes</h2>'
        '<div class="table-wrap"><table class="data-table" data-filter-table><thead><tr><th>Evolved Move</th><th>Base Move</th><th>Required Held Item</th><th>Type</th><th>In-Game Effect</th></tr></thead>'
        f'<tbody>{"".join(evo_rows)}</tbody></table></div>'
        '</section>'
        '<section id="duo-moves">'
        f'<h2>All {c["duo_move_count"]} Duo Moves (Dual-Type Fusions)</h2>'
        '<p>Raise two moves whose types match a recipe below to max level (or evolve them) to draw a golden fusion card. Fusing replaces the first slot with a Lv 1–5 Duo Move, frees the second slot, and permanently removes the two source moves for that run (max 1 Duo Move per run; using Forget dismisses that recipe for the rest of the run).</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Duo Move</th><th>Required Types</th><th>Effect</th></tr></thead>'
        f'<tbody>{"".join(duo_rows)}</tbody></table></div>'
        '</section>'
        f'<section id="held-items" class="wide-block" data-filter-widget data-deeplink-param="item" data-count-unit="held items">'
        f'<h2>All {c["held_item_count"]} Held Items ({c["universal_item_count"]} Universal + {c["family_item_count"]} Move-Family + {c["type_item_count"]} Type Boosters)</h2>'
        '<p>Universal items appear for any Pokémon; Move-Family items (added Dec 31, 2026: Scope Lens, Rocky Helmet, Razor Fang, Shell Bell) only roll if your Pokémon learns or already holds a matching move family and never appear in the Arena; type-boosting items (+10% damage per level, Lv 3 max) only roll for Pokémon that learn moves of that type. Lucky Egg also grants +5% Might per level once your build is completely maxed.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="it-q">Search Held Item</label><input id="it-q" type="search" data-filter-search placeholder="e.g. Scope Lens, Rocky Helmet, Quick Claw..."></div>'
        f'<div class="filter-field"><label for="it-cat">Category</label><select id="it-cat" data-filter-key="cat"><option value="all">All {c["held_item_count"]} Items</option><option value="Universal">{c["universal_item_count"]} Universal Items</option><option value="Move-Family">{c["family_item_count"]} Move-Family Items</option><option value="Type-Boost">{c["type_item_count"]} Type-Boost Items</option></select></div>'
        '</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {c["held_item_count"]} of {c["held_item_count"]} held items</span><button type="button" class="filter-reset" data-filter-reset>Reset filters</button></div>'
        '<div class="table-wrap"><table class="data-table" data-filter-table><thead><tr><th>Held Item</th><th>Category</th><th>Max Lv</th><th>Effect per Level</th><th>Evolves / Reaction</th></tr></thead>'
        f'<tbody>{"".join(item_rows)}</tbody></table></div>'
        '</section>'
        '<section id="move-reactions" class="wide-block">'
        f'<h2>Moves That React to a Held Item ({c["move_reaction_count"]} Move-Family Reactions, Dec 31, 2026)</h2>'
        '<p>Each Move-Family item triggers a special reaction once leveled to <strong>Lv 3</strong>. Unlike single-move evolutions, reactions apply to <strong>signature moves and TM moves</strong> too. Every qualifying move card displays which item it reacts to, and the pause menu indicates when a reaction is active.</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Item (Lv 3)</th><th>Move Family</th><th>Max-Level Reaction</th><th>Qualifying Moves</th></tr></thead>'
        f'<tbody>{reaction_rows}</tbody></table></div>'
        f'{frame_fig("/assets/pokemon-survivors/frames/combat-hud-controls.webp", "Pokémon Survivors top-left HUD displaying 6 move slots on the upper row and 6 held item slots on the lower row", "Top-left HUD layout showing the 6 active move slots above the 6 passive held item slots (evolutions match by recipe table, not column alignment).")}'
        '</section>'
        f'{faq_section(faqs)}'
        '<section class="related-tasks" data-reg></section>'
    )

    title = f"Pokémon Survivors Move Evolutions ({c['move_evo_count']}) & Held Items ({c['held_item_count']})"
    desc = (
        f"Search all {c['move_evo_count']} Pokémon Survivors move evolution recipes, {c['duo_move_count']} Duo Moves, "
        f"and {c['held_item_count']} held items with exact Lv 8 pairings and passive bonuses."
    )
    return shell(f"{BASE}evolutions/", title, desc, main_html, "/assets/pokemon-survivors/frames/combat-hud-controls.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_builds(data):
    meta = data["meta"]
    c = compute_counts(data)
    builds = data["builds"]

    # First build loadout immediately above first H2 (F2 format requirement!)
    def render_loadout(b, eager=False):
        pair_rows = "".join(
            f'<tr><td><span class="cell-entity">{px_img(b["dex"], 32, alt="", eager=eager)}<span>{escape(m)}</span></span></td>'
            f'<td><span class="cell-entity">{px_img(ITEM_ICON_DEX.get(it.split(" (")[0], 25), 32, alt="", eager=eager)}<span>{escape(it)}</span></span></td></tr>'
            for m, it in zip(b["core_moves"], b["core_items"])
        )
        phases_ol = "".join(f"<li>{escape(step)}</li>" for step in b["phases"])
        alts_tr = "".join(
            f'<tr><td><strong>{escape(a["missing"])}</strong></td><td>{escape(a["swap"])}</td><td>{escape(a["tradeoff"])}</td></tr>'
            for a in b["alternatives"]
        )
        return (
            f'<article class="loadout" id="build-{b["slug"]}">'
            '<div class="loadout-head">'
            f'{px_img(b["dex"], 64, alt=b["name"], eager=eager)}'
            '<div>'
            f'<h3 class="loadout-title">{escape(b["name"])}</h3>'
            f'<p class="loadout-role">{escape(b["tier"])} · {escape(b["role"])}</p>'
            '</div>'
            '</div>'
            '<div class="table-wrap"><table class="data-table"><thead><tr><th>6 Core Move Evolutions</th><th>6 Held Items Priority</th></tr></thead>'
            f'<tbody>{pair_rows}</tbody></table></div>'
            f'<p>{escape(b["why"])}</p>'
            f'<h4>Minute-by-Minute Run Pacing</h4><ol>{phases_ol}</ol>'
            '<h4>Substitutions &amp; Alternatives</h4>'
            '<div class="table-wrap"><table class="data-table"><thead><tr><th>If Missing</th><th>Swap In</th><th>Trade-Off</th></tr></thead>'
            f'<tbody>{alts_tr}</tbody></table></div>'
            '</article>'
        )

    toc_links = "".join(f'<a href="#build-{b["slug"]}">{escape(b["name"].split(" (")[0])}</a>' for b in builds)
    first_card = render_loadout(builds[0], eager=True)
    rest_cards = "".join(render_loadout(b, eager=False) for b in builds[1:])

    faqs = [
        (
            "How many moves and held items fit in one Pokémon Survivors build?",
            "Every standard build holds up to 6 active moves (all firing automatically at the same time) and 6 passive held items. Prioritizing type items that evolve two moves from one passive slot frees room for Quick Claw, Wide Lens, Leftovers, or Assault Vest.",
        ),
        (
            "What is the best Nightmare build in Pokémon Survivors?",
            "Chespin (Chesnaught) and Spheal (Walrein) lead Nightmare clears at 37% win rates each. Chespin pairs Miracle Seed (Leaf Storm + Power Whip) with Leftovers and Assault Vest; Spheal pairs Never-Melt Ice (Blizzard) and Mystic Water (Surf + Hydro Pump) for constant slow and knockback.",
        ),
        (
            "Should Mega Charizard pick Charizardite X or Charizardite Y?",
            "Pick Charizardite Y for standard wave clearing and Hard farming because Drought boosts all Fire moves by ×1.5 with +15% Area. Pick Charizardite X on Nightmare if you prefer +8 speed, +1 armor, and Tough Claws melee burst.",
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>Best Pokémon Survivors Builds ({c["build_count"]} Complete Loadouts)</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span>'
        '<span class="meta-pill gold">6-Move + 6-Item Setups · Standard &amp; Legend Mode</span></p>'
        '<div class="answer">'
        '<p><strong>Data-Synthesis Loadouts:</strong> Built strictly from verified official learnsets &amp; evolution recipes (cited win rates are official family totals, not single-build playtests).</p>'
        '</div>'
        f'{first_card}'
        f'<nav class="toc-bar" aria-label="Jump to build">{toc_links}<a href="#dec-31-mechanics">Dec 31 Build Rules</a><a href="#mistakes">Common Mistakes</a><a href="#faq">FAQ</a></nav>'
        '<section id="all-builds">'
        f'<h2>More Meta &amp; Legend Mode Builds ({c["build_count"] - 1} Setups)</h2>'
        f'{rest_cards}'
        '</section>'
        '<section id="dec-31-mechanics" class="prose">'
        '<h2>Dec 31, 2026 Build Mechanics: Improv, 2-TM Draws &amp; Move Reactions</h2>'
        '<ul>'
        '<li><strong>Improv (+6% damage per off-learnset move, max +18%):</strong> Each move learned from a boss TM or the Move Tutor that your Pokémon would never learn naturally carries an <code>IMPROV</code> tag for +6% damage (up to 3 moves = +18%), and the bonus stays even if that move evolves or fuses into a Duo Move. Shop TMs and legendary gold TMs do not count.</li>'
        '<li><strong>Shop 2-TM Lv 3 Trade-Off:</strong> From the Kecleon Mart (Shop Lv 4) onward, arming two Shop TMs makes each run randomly draw one of the two—but it arrives at <strong>Lv 3</strong> immediately. Arming only one Shop TM still guarantees that exact move at Lv 1.</li>'
        '<li><strong>Move-Family Reaction Synergies (Lv 3):</strong> Four new held items react with specific move tags (including signatures and TMs; see our <a href="/pokemon-survivors/evolutions/#move-reactions">full Move Reactions table</a>). In the loadouts above, <strong>Kartana</strong> triggers <strong>Scope Lens</strong> (Slicing) across Leaf Storm, Trailblaze, Sacred Sword, Swords Dance, and Night Slash; <strong>Chespin</strong> can pair Slicing (Leaf Storm/Trailblaze/Stone Axe), Punches (Mach Punch/Superpower → <strong>Rocky Helmet</strong>), or Sound (Drum Beating/Giga Drain → <strong>Shell Bell</strong>); <strong>Spheal</strong> triggers Scope Lens on Aqua Cutter and Liquidation; and <strong>Mewtwo</strong> triggers Rocky Helmet on Focus Punch / Sky Uppercut.</li>'
        '<li><strong>Reroll, Skip &amp; Forget Budgets:</strong> Your first Reroll and first Skip each run are free; the 2nd costs <code>₽300</code> and the 3rd costs <code>₽900</code> out of the run’s Poké Dollars (team purse in Co-op). Only the <strong>first boss beaten</strong> now drops a Forget charge (Escape Rope, evolution, and awakening charges remain unchanged).</li>'
        '<li><strong>Manual Flame Charge (1 Manual Move Cap):</strong> Flame Charge now waits for your lunge press (<code>Shift</code> / <code>X</code> / <code>□</code>, same as U-turn) outside the Arena, and runs allow only one manual move at a time.</li>'
        '</ul>'
        '</section>'
        '<section id="mistakes" class="prose">'
        '<h2>5 Common Build Mistakes to Avoid</h2>'
        '<ol>'
        '<li><strong>Filling all 6 item slots before locking evolution pairings:</strong> Leave at least 2 passive slots open until your core Lv 8 move evolutions are secured (check our <a href="/pokemon-survivors/evolutions/">53 move evolution recipes</a>).</li>'
        '<li><strong>Skipping defense on Nightmare:</strong> Pure glass-cannon builds clear Normal quickly but get deleted by Nightmare bullet rings; take Assault Vest or Leftovers by Minute 10.</li>'
        '<li><strong>Wasting Mega Evolution off-cooldown:</strong> Mega lasts 20s with a 60s recharge—hold <code>E</code> for Rift bosses, elite waves, or Mewtwo phases to leverage the 1.1s invulnerable knockback burst.</li>'
        '<li><strong>Ignoring dual-Mega stone choice:</strong> On Charizard, Mewtwo, Garchomp, or Lucario, walking onto the first dropped Mega Stone immediately crumbles the other stone.</li>'
        '<li><strong>Splitting XP without Wide Lens or AoE early:</strong> One early screen-sweeping move (Leaf Storm, Blizzard, Surf, or Flamethrower) multiplies level-up pace more than stacking four single-target attacks.</li>'
        '</ol>'
        f'{frame_fig("/assets/pokemon-survivors/frames/outbreak-christmas-run.webp", "Early-run (00:07, Lv 1) Pokémon Survivors capture showing Mass Outbreak of Litwick banner, Charmander flame projectiles, and wild spawns", "Early snowfield run (00:07, Lv 1) showing the daily Mass Outbreak alert banner and live combat HUD.")}'
        '</section>'
        f'{faq_section(faqs)}'
        '<section class="related-tasks" data-reg></section>'
    )

    title = "Best Pokémon Survivors Builds: Chespin, Gengar & Mewtwo"
    desc = (
        f"Six Pokémon Survivors 6-move, 6-item builds for Chespin, Spheal, Mega Gengar, Mega Charizard, "
        f"Mewtwo & Kartana with Lv 8 evolutions and Nightmare pacing."
    )
    return shell(f"{BASE}builds/", title, desc, main_html, "/assets/pokemon-survivors/frames/outbreak-christmas-run.webp", fmt="build"), [q for q, _ in faqs]


def build_legendaries_megas(data):
    meta = data["meta"]
    c = compute_counts(data)
    megas = data["megas"]
    legs = data["legendaries"]
    paths = data["legend_paths"]

    mega_types = sorted({m["special_type"] for m in megas if m["special_type"]})
    mega_rows = []
    for m in megas:
        dual_val = "dual" if m["dual_mega"] else "single"
        dual_tag = ' <span class="type-tag">Dual Stone</span>' if m["dual_mega"] else ""
        mega_rows.append(
            f'<tr id="mega-{m["slug"]}" data-row="1" data-slug="{m["slug"]}" data-type="{escape(m["special_type"], quote=True)}" data-branch="{dual_val}" data-sort-name="{escape(m["name"], quote=True)}">'
            f'<th scope="row"><span class="cell-entity">{px_img(m["dex"], 32, alt="")}<strong>{escape(m["name"])}</strong>{dual_tag}</span></th>'
            f'<td>{escape(m["stone"])}</td>'
            f'<td><strong>{escape(m["ability"])}</strong><br><small>{escape(m["ability_effect"])}</small></td>'
            f'<td><span class="type-tag">{escape(m["special_type"])}</span> <strong>{escape(m["special_name"])}</strong><br><small>{escape(m["special_effect"])}</small></td>'
            f'</tr>'
        )
    mega_rows.append(
        f'<tr class="empty-row" data-empty-row hidden><td colspan="4">No Mega forms matched. Click Reset to view all {c["mega_count"]} Megas.</td></tr>'
    )

    leg_groups = sorted({l["group"] for l in legs})
    leg_rows = []
    for l in legs:
        leg_rows.append(
            f'<tr id="legend-{l["slug"]}" data-row="1" data-slug="{l["slug"]}" data-group="{escape(l["group"], quote=True)}" data-sort-name="{escape(l["name"], quote=True)}">'
            f'<th scope="row"><span class="cell-entity">{px_img(l["dex"], 32, alt="")}<strong>{escape(l["name"])}</strong></span></th>'
            f'<td><span class="type-tag">{escape(l["group"])}</span></td>'
            f'<td>{escape(l["where"])}</td>'
            f'<td>{escape(l["capture"])}</td>'
            f'<td><strong>{escape(l["innate"])}</strong> · {escape(l["legendary_move"])}</td>'
            f'</tr>'
        )
    leg_rows.append(
        f'<tr class="empty-row" data-empty-row hidden><td colspan="5">No Legend Mode Pokémon matched. Click Reset to view all {c["legendary_count"]} entries.</td></tr>'
    )

    path_cards = "".join(
        f'<article class="info-card" id="path-{p["id"]}">'
        f'<h3>{px_img(p["dex"], 40, alt="")}<span>{escape(p["name"])}</span></h3>'
        f'<p><strong>How to Start:</strong> {escape(p["trigger"])}</p>'
        f'<p><strong>Unlock Milestones:</strong> {escape(p["milestones"])}</p>'
        '</article>'
        for p in paths
    )

    mega_type_opts = "".join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in mega_types)
    leg_grp_opts = "".join(f'<option value="{escape(g, quote=True)}">{escape(g)}</option>' for g in leg_groups)

    faqs = [
        (
            "Which Pokémon have two Mega Evolutions in Pokémon Survivors?",
            "Eight family lines cover 16 dual-Mega forms: six dual-stone lines (Charizard X/Y, Raichu X/Y, Mewtwo X/Y, Absol/Absol Z, Garchomp/Garchomp Z, and Lucario/Lucario Z) drop both stones from the first Rift so the one you pick up locks your form while the other crumbles, while two split-evolution lines (Ralts → Gardevoir/Gallade and Snorunt → Glalie/Froslass) tie their Mega Stone to the evolution branch you chose.",
        ),
        (
            "How do you unlock Arceus in Pokémon Survivors?",
            "Survive past the 15-minute Mewtwo boss into Endless Mode until Arceus arrives to hunt you, and unlock the 23 regular Legendaries counted toward Arceus’s progression check in Legend Mode.",
        ),
        (
            "How many cells do you need for Zygarde Complete Forme?",
            "Collect 10 pieces in the Zygarde Cube to unlock Zygarde 10%, 50 pieces for 50% Forme, and 100 pieces—including all 5 rarer Zygarde Cores—for Complete Forme. Picking up a shiny Core unlocks Shiny Zygarde.",
        ),
    ]

    leg_diff_rows = "".join(
        f'<tr><th scope="row"><strong>{escape(d["level"])}</strong></th><td>{escape(d["enemy_hp"])}</td>'
        f'<td>{escape(d["damage_taken"])}</td><td>{escape(d["spawn_rate"])}</td>'
        f'<td>{escape(d["enemy_speed"])}</td><td>{escape(d["scaling_per_min"])}</td><td>{escape(d["healing"])}</td></tr>'
        for d in data["legend_difficulties"]
    )

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon Survivors Mega Evolutions ({c["mega_count"]}), Legendaries &amp; Legend Paths</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span>'
        f'<span class="meta-pill">{c["mega_count"]} Mega Forms · {c["legendary_count"]} Legend Bosses (+Cresselia) · {c["legend_path_count"]} Paths</span></p>'
        '<div class="answer">'
        f'<p><strong>{meta["total_mega_lines"]} evolution lines ({c["mega_count"]} total Mega forms, including {c["dual_mega_count"]} dual-stone forms across 8 families)</strong> drop their Mega Stone from the first Legendary Rift boss you defeat; once you hold the stone and reach final evolution, press <code>E</code> / gamepad <code>Y</code> for a 20s Mega boost (60s cooldown). Legend Mode adds <strong>{meta["total_source_legendaries"]} playable Legendaries, Mythicals, and Ultra Beasts</strong> ({c["legendary_count"]} documented in the official guide plus Cresselia in source data) and <strong>{c["legend_path_count"]} Legend Paths</strong>.</p>'
        '</div>'
        '<section id="mega-db" class="wide-block" data-filter-widget data-deeplink-param="mega" data-count-unit="Mega forms">'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="mg-q">Search Mega, Stone or Ability</label><input id="mg-q" type="search" data-filter-search placeholder="e.g. Charizard, Gengarite, Tough Claws..."></div>'
        f'<div class="filter-field"><label for="mg-type">Special Type</label><select id="mg-type" data-filter-key="type"><option value="all">All Types</option>{mega_type_opts}</select></div>'
        f'<div class="filter-field"><label for="mg-br">Stone Branch</label><select id="mg-br" data-filter-key="branch"><option value="all">All {c["mega_count"]} Megas</option><option value="dual">Dual-Mega Families ({c["dual_mega_count"]} forms)</option><option value="single">Single-Mega Only</option></select></div>'
        '</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {c["mega_count"]} of {c["mega_count"]} Mega forms</span><button type="button" class="filter-reset" data-filter-reset>Reset filters</button></div>'
        '<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#mega-db">All {c["mega_count"]} Megas</a>'
        f'<a href="#legend-paths">{c["legend_path_count"]} Legend Paths</a>'
        f'<a href="#legendaries-db">{c["legendary_count"]} Legend Mode Unlocks</a>'
        '<a href="#legend-difficulty">Legend Mode Scaling</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        f'<h2>All {c["mega_count"]} Mega Evolutions, Stones &amp; Abilities</h2>'
        '<div class="table-wrap"><table class="data-table" data-filter-table><thead><tr><th>Mega Form</th><th>Mega Stone</th><th>Ability &amp; Stat Boost</th><th>Mega Special</th></tr></thead>'
        f'<tbody>{"".join(mega_rows)}</tbody></table></div>'
        '</section>'
        '<section id="legend-paths">'
        f'<h2>All {c["legend_path_count"]} Legend Paths (Automatic Long-Term Unlocks)</h2>'
        '<p>These five Legend Mode Pokémon unlock through persistent save-file goals rather than standard Rift boss captures.</p>'
        f'<div class="card-grid">{path_cards}</div>'
        '</section>'
        f'<section id="legendaries-db" class="wide-block" data-filter-widget data-deeplink-param="legend" data-count-unit="Legend Mode entries">'
        f'<h2>All {c["legendary_count"]} Legend Mode Boss Captures &amp; Ultra Beasts</h2>'
        '<p>Legend Mode Pokémon do not evolve; instead, they awaken twice during a run (gaining an Ability pick, stat boost, forget charge, and alternate form where applicable). Note: <code>src/data/legends.ts</code> contains 63 total entries including Cresselia alongside the 62 rows documented in the official English guide table. As of the Dec 28, 2026 Year-end fixes, Mine Dig’s 10-wall guaranteed missing fossil always fits even when that wall also contains Meltan’s Mystery Box or Diancie’s Pink Diamond.</p>'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="lg-q">Search Legendary or Move</label><input id="lg-q" type="search" data-filter-search placeholder="e.g. Mewtwo, Kartana, Arceus, Rayquaza..."></div>'
        f'<div class="filter-field"><label for="lg-grp">Unlock Category</label><select id="lg-grp" data-filter-key="group"><option value="all">All Categories</option>{leg_grp_opts}</select></div>'
        '</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {c["legendary_count"]} of {c["legendary_count"]} Legend Mode entries</span><button type="button" class="filter-reset" data-filter-reset>Reset filters</button></div>'
        '<div class="table-wrap"><table class="data-table" data-filter-table><thead><tr><th>Legendary</th><th>Category</th><th>Where to Beat It</th><th>To Capture</th><th>Innate &amp; Signature Move</th></tr></thead>'
        f'<tbody>{"".join(leg_rows)}</tbody></table></div>'
        '</section>'
        '<section id="legend-difficulty">'
        '<h2>Legend Mode Difficulty Multipliers (Harder Than Standard)</h2>'
        '<p>Legend Mode scales enemies steeper than Standard Mode (compare Standard’s Nightmare 1.8× HP / 2× damage taken on our <a href="/pokemon-survivors/beginners-guide/#difficulty">Beginner’s Guide</a>).</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Difficulty</th><th>Enemy HP</th><th>Damage Taken</th><th>Spawn Rate</th><th>Enemy Speed</th><th>Scaling / Min</th><th>Healing</th></tr></thead>'
        f'<tbody>{leg_diff_rows}</tbody></table></div>'
        '</section>'
        f'{faq_section(faqs)}'
        '<section class="related-tasks" data-reg></section>'
    )

    title = f"Pokémon Survivors Mega Evolutions ({c['mega_count']}) & Legendaries"
    desc = (
        f"Filter all {c['mega_count']} Pokémon Survivors Mega Evolutions, {c['legendary_count']} Legend Mode unlocks, "
        f"and {c['legend_path_count']} Legend Paths (Zygarde, Cosmog, Kubfu, Meltan, Regigigas)."
    )
    return shell(f"{BASE}legendaries-and-megas/", title, desc, main_html, "/assets/pokemon-survivors/frames/charmander-live-combat.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_codes(data, as_of_date):
    meta = data["meta"]
    c = compute_counts(data)
    xmas = data["christmas"]
    ny = data.get("new_year", {})
    boxes = xmas["chalet_boxes"]
    status_pill = christmas_status_label(xmas, as_of_date, ny)

    cats = sorted({b["category"] for b in boxes})
    cat_opts = "".join(f'<option value="{escape(cat, quote=True)}">{escape(cat)}</option>' for cat in cats)

    box_rows = []
    for b in boxes:
        bdex = BOX_ICON_DEX.get(b["id"], 225)
        box_rows.append(
            f'<tr id="box-{b["id"]}" data-row="1" data-slug="{b["id"]}" data-cat="{escape(b["category"], quote=True)}" data-sort-id="{b["id"]}">'
            f'<th scope="row"><span class="cell-entity">{px_img(bdex, 32, alt="")}<strong>{escape(b["label"])}</strong></span></th>'
            f'<td><span class="type-tag">{escape(b["category"])}</span></td>'
            f'<td><strong>{escape(b["reward"])}</strong></td>'
            f'<td>{escape(b["window"])}</td>'
            f'</tr>'
        )
    box_rows.append(
        f'<tr class="empty-row" data-empty-row hidden><td colspan="4">No Chalet boxes matched. Click Reset to view all {c["chalet_box_count"]} fixed gifts.</td></tr>'
    )

    faqs = [
        (
            "Is there a code redemption box in Pokémon Survivors?",
            "No. Pokémon Survivors (pokemonsurvivors.com) has no gift-code input menu. Most websites listing Pokémon Survivors codes are actually publishing codes for JPTER78’s PokéSurvivor or passwords for Pokémon Survivor Burst.",
        ),
        (
            "Do all players get the same rewards from Delibird’s Chalet boxes?",
            "Yes. According to src/data/chaletGifts.ts, boxes b01 through b14 plus the December 25 Golden Box contain the exact same fixed reward for every account, and you can open one box per day in any order through January 4, 2027.",
        ),
        (
            "Do I need an account to claim the New Year 2027 Gift Box?",
            "No. Open the Gifts card in the lobby between January 1 and the end of January 7, 2027 (on your device’s own clock) with or without an account to receive 1 Kecleon Egg, 1 Lure, and ₽2,027. If your incubator and waiting line are full, the whole gift waits unopened so you can hatch an egg and claim it before January 7 ends.",
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        f'<h1>Pokémon Survivors Codes &amp; Delibird’s Chalet Gifts ({c["chalet_box_count"]} Fixed Boxes)</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span>'
        f'<span class="meta-pill crimson">{escape(status_pill)}</span></p>'
        '<div class="answer">'
        f'<p><strong>No redeem-code box exists in Pokémon Survivors.</strong> Claim the <strong>New Year 2027 Gift Box</strong> in the lobby (<strong>Jan 1–7, 2027</strong> on your device clock: 1× Kecleon Egg, 1× Lure &amp; ₽2,027, <strong>no account required</strong>), plus <strong>{c["chalet_box_count"]} fixed Delibird’s Chalet boxes</strong> (open through Jan 4, 2027) and the <strong>Community Tree</strong> shiny Iron Bundle reward.</p>'
        '</div>'
        '<section id="new-year-2027" class="prose">'
        '<h2>New Year 2027 Gift Box (Jan 1–7) &amp; Midnight Fireworks</h2>'
        '<ul>'
        '<li><strong>Claim Window &amp; Account Rule:</strong> Open the <strong>Gifts</strong> card in the lobby between <strong>January 1 and the end of January 7, 2027</strong> (based on your own device’s clock, not Brasília time). One box per player, <strong>with or without an account</strong>.</li>'
        '<li><strong>Exact Contents:</strong> <strong>1× Kecleon Egg</strong> (hatches Porygon, Exeggcute, Scraggy, or Smeargle), <strong>1× Lure</strong> for your Bag (doubles wild shiny odds during the run you arm it), and <strong>₽2,027 Poké Dollars</strong>—all delivered at once.</li>'
        '<li><strong>Full Incubator Protection:</strong> If your incubator and its waiting line are full, the entire box stays intact so you can hatch an egg and come back to open it by January 7.</li>'
        '<li><strong>Jan 1 Midnight Fireworks:</strong> At midnight on January 1 (your device clock), a 10-second countdown and ~60-second fireworks show play over the lobby and Poké Realm sky (writing <code>2027</code> at the finale; entering after midnight on Jan 1 plays the full show on your first visit, followed by lighter fireworks all day). You can launch a run mid-show; runs show a short Happy New Year message only, and reduced-motion devices see a static <code>2027</code> sky.</li>'
        '</ul>'
        '</section>'
        f'<section id="chalet-gifts" class="wide-block" data-filter-widget data-deeplink-param="box" data-count-unit="Chalet boxes">'
        '<div class="filter-bar">'
        '<div class="filter-field"><label for="ch-q">Search Reward</label><input id="ch-q" type="search" data-filter-search placeholder="e.g. Gems, Egg, Ice Stone, Dragonite..."></div>'
        f'<div class="filter-field"><label for="ch-cat">Reward Category</label><select id="ch-cat" data-filter-key="cat"><option value="all">All {c["chalet_box_count"]} Boxes</option>{cat_opts}</select></div>'
        '</div>'
        f'<div class="filter-meta"><span data-filter-count aria-live="polite">Showing {c["chalet_box_count"]} of {c["chalet_box_count"]} Chalet boxes</span><button type="button" class="filter-reset" data-filter-reset>Reset filters</button></div>'
        '<div class="callout-warn">'
        '<p><strong>Looking for active gift codes or passwords from a similarly named game?</strong> Visit our dedicated <a href="/poke-survivor/codes/">PokéSurvivor (pokesurvivor.com) Active Codes</a> or <a href="/pokemon-survivor-burst/codes/">Pokémon Survivor Burst Secret Passwords</a> pages.</p>'
        '</div>'
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#new-year-2027">New Year 2027 Gift (Jan 1–7)</a>'
        f'<a href="#chalet-gifts">All {c["chalet_box_count"]} Chalet Boxes</a>'
        '<a href="#christmas-party">Christmas Grace &amp; Decorations</a>'
        '<a href="#other-free">Mastery &amp; Free ₽</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        f'<h2>All {c["chalet_box_count"]} Fixed Delibird’s Chalet Gift Boxes (Natal 2026)</h2>'
        '<p>Enter the Poké Realm (requires a free account with <code>@handle</code>) and ride the lobby sleigh to Delibird’s Chalet. Open one wrapped box per day in any order; the Golden Box unlocks on December 25 on top of your daily box and remains open through January 4, 2027.</p>'
        '<div class="table-wrap"><table class="data-table" data-filter-table><thead><tr><th>Box</th><th>Category</th><th>Fixed Reward (All Accounts)</th><th>Claim Window</th></tr></thead>'
        f'<tbody>{"".join(box_rows)}</tbody></table></div>'
        '</section>'
        '<section id="christmas-party" class="prose">'
        '<h2>Christmas Party Schedule &amp; Iron Bundle Boss (Dec 22–25)</h2>'
        '<ol>'
        '<li><strong>Double Run Presents (Dec 22–25, Brasília time — ended):</strong> During the four-day party, every wrapped present dropped by fainted Pokémon or Blizzard Bosses counted double toward holiday rewards.</li>'
        '<li><strong>Minute-6 Iron Bundle Boss Crash (Dec 22–25):</strong> Iron Bundle (the game’s first Paradox Pokémon) crashed standard runs around the 6-minute mark and dropped more presents than Blizzard Bosses.</li>'
        '<li><strong>December 25 Unlocks (Live Now):</strong> Open the Golden Box in Delibird’s Chalet for the Dragonite Courier cosmetic and claim playable Iron Bundle (shiny included) from the completed 17-ornament community tree.</li>'
        '<li><strong>Grace Period &amp; Early Decoration Removal (Dec 29 – Jan 4, 2027 — Active):</strong> Winter snow, lights, the plaza village, and the pier skating rink packed away early in the Dec 31 update, leaving a small tree, the sleigh, and Snom in Poké Realm. Through January 4, 2027, Delibird’s Chalet still opens one late present per day (plus the Golden Box), the Sleigh Stop stays in the lobby, and Delibird’s stall and Christmas mini games keep running. Everything you earned or bought—and Christmas Radio songs you already heard—stays yours permanently.</li>'
        '<li><strong>Dec 23–25 Lobby Holiday Ad (Ended, No In-Game Reward):</strong> Through the end of December 25 (Brasília time), Santa and Delibird stood in the lobby with a tap-to-open external ad for a third-party site that creates a living-room Santa photo (picture free, AI video paid). It never appeared during runs, closed in one tap, opened automatically at most twice per day, and gave no redeem code or in-game bonus.</li>'
        '</ol>'
        f'{frame_fig("/assets/pokemon-survivors/frames/christmas-sleigh-intro.webp", "Pokémon Survivors winter aurora scene showing Delibird flying its sleigh overhead and the decorated holiday shop stall", "Delibird flying its sleigh over the aurora snowfield during the December 2026 holiday event.")}'
        '</section>'
        '<section id="other-free" class="prose">'
        '<h2>Free Progression Without Codes</h2>'
        '<ul>'
        '<li><strong>Per-Pokémon Mastery Prizes (Added Dec 31, 2026):</strong> Every 5+ minute run with a Pokémon (wins or losses across Standard, Daily Challenge, Legend Mode, and Co-op) counts toward five free milestones per species: <strong>5 runs → ₽3,000</strong>, <strong>10 → 3× Lures</strong>, <strong>20 → 2× Quick Incubators</strong>, <strong>40 → Stone Statue</strong>, and <strong>50 → Golden Statue</strong> (your first 50-run Pokémon also unlocks the <em>True Partner</em> title via Mystery Gift).</li>'
        '<li><strong>Lower Incubator &amp; Kecleon Egg Prices (Dec 31, 2026):</strong> Extra incubator slots 4–8 dropped from ₽7,650,000 total to <strong>₽1,240,000</strong> (₽40k / ₽80k / ₽160k / ₽320k / ₽640k), daily Kecleon Eggs 1–6 dropped from ₽630,000 to <strong>₽240,000</strong> (₽10k / ₽15k / ₽25k / ₽40k / ₽60k / ₽90k), and Quick Incubators cost <strong>₽5,000</strong>.</li>'
        '<li><strong>No Pay-to-Win:</strong> Optional Gems only buy cosmetics and secret-base furniture; Poké Dollars (<code>₽</code>) cannot be purchased with real money.</li>'
        '<li><strong>Daily Challenge &amp; Outbreaks:</strong> Complete seeded daily runs and hunt Mass Outbreaks for boosted shiny odds and fast egg steps.</li>'
        '<li><strong>Play directly:</strong> Launch the official event in your browser at ' + ext(OFFICIAL, "pokemonsurvivors.com") + '.</li>'
        '</ul>'
        '</section>'
        f'{faq_section(faqs)}'
        '<section class="related-tasks" data-reg></section>'
    )

    title = f"Pokémon Survivors Codes & {c['chalet_box_count']} Fixed Christmas Chalet Gifts"
    desc = (
        f"Does Pokémon Survivors have redeem codes? No—claim all {c['chalet_box_count']} fixed Delibird’s Chalet gifts, "
        f"Dec 22–25 double presents, and playable shiny Iron Bundle instead."
    )
    return shell(f"{BASE}codes/", title, desc, main_html, "/assets/pokemon-survivors/frames/christmas-sleigh-intro.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_beginners_guide(data):
    meta = data["meta"]
    c = compute_counts(data)

    ctrl_rows = "".join(
        f'<tr><th scope="row">{escape(r["action"])}</th><td><code>{escape(r["keyboard"])}</code></td>'
        f'<td>{escape(r["gamepad"])}</td><td>{escape(r["touch"])}</td></tr>'
        for r in data["controls"]
    )
    mode_rows = "".join(
        f'<tr><th scope="row"><strong>{escape(m["name"])}</strong></th>'
        f'<td><span class="type-tag">{escape(m["account"])}</span></td><td>{escape(m["summary"])}</td></tr>'
        for m in data["game_modes"]
    )
    coop_rows = "".join(
        f'<tr><th scope="row"><strong>{escape(r["rule"])}</strong></th><td>{escape(r["value"])}</td></tr>'
        for r in data["coop_rules"]
    )
    diff_rows = "".join(
        f'<tr><th scope="row"><strong>{escape(d["level"])}</strong></th><td>{escape(d["enemy_hp"])}</td>'
        f'<td>{escape(d["damage_taken"])}</td><td>{escape(d["spawn_rate"])}</td>'
        f'<td>{escape(d["enemy_speed"])}</td><td>{escape(d["scaling_per_min"])}</td><td>{escape(d["healing"])}</td></tr>'
        for d in data["standard_difficulties"]
    )
    vs_rows = "".join(
        f'<tr><th scope="row">{escape(v["feature"])}</th><td><strong>{escape(v["ps"])}</strong></td>'
        f'<td>{escape(v["pokesurvivor"])}</td><td>{escape(v["burst"])}</td></tr>'
        for v in data["vs_comparison"]
    )

    faqs = [
        (
            "Is there a Pokémon Survivors Android APK, Steam, or Nintendo Switch download?",
            "No. Pokémon Survivors runs strictly in desktop and mobile browsers (Chrome, Safari, Firefox, Edge) and installs as a Progressive Web App (PWA) via Add to Home Screen. Avoid third-party APK or ROM sites claiming to package it.",
        ),
        (
            "Do I need an account to play Pokémon Survivors?",
            "Not for solo runs, Legend Mode, Arena, or Dojo. Creating a free account with an @handle is only required for cloud saves, official leaderboards, 4-player Online Co-op, and entering the Poké Realm online town.",
        ),
        (
            "How does reviving work in Online Co-op?",
            "When a teammate faints, they turn into a Poké Ball on the ground. Stand next to their Poké Ball for 3 seconds to revive them at 40% HP; the run only ends when every player is down.",
        ),
    ]

    main_html = (
        '<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>'
        '<h1>Pokémon Survivors Beginner’s Guide: Controls, Co-op, Poké Realm &amp; Mobile</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span>'
        '<span class="meta-pill">7 Modes · 4-Player Co-op · PC / Android / iOS PWA</span></p>'
        '<div class="answer">'
        '<ol class="compact-steps">'
        f'<li>Open {ext(OFFICIAL, "pokemonsurvivors.com")} (solo is free/no login; account unlocks Co-op &amp; Poké Realm).</li>'
        '<li>Pick <strong>Chespin</strong>, <strong>Bulbasaur</strong>, or <strong>Squirtle</strong> (<a href="/pokemon-survivors/tier-list/">Tier List</a>); 6 moves auto-fire.</li>'
        '<li>Max a move to Lv 8 + paired item to trigger a <a href="/pokemon-survivors/evolutions/">move evolution</a>.</li>'
        '<li>Clear your first Rift for your Mega Stone (activates at final evolution), then beat Mewtwo at 15:00.</li>'
        '</ol>'
        '</div>'
        '<section id="controls">'
        '<h2>Controls (Keyboard, Gamepad &amp; Touch)</h2>'
        '<nav class="toc-bar" aria-label="On this page">'
        '<a href="#controls">Controls</a>'
        '<a href="#modes">All 7 Game Modes</a>'
        '<a href="#coop">Online Co-op &amp; Public Queue</a>'
        '<a href="#mastery-shop">Mastery, Bosses &amp; Shop Prices</a>'
        '<a href="#difficulty">Difficulty Multipliers</a>'
        '<a href="#mobile">Android, iOS &amp; PWA</a>'
        '<a href="#comparison">vs PokéSurvivor &amp; Burst</a>'
        '<a href="#faq">FAQ</a>'
        '</nav>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Action</th><th>Keyboard</th><th>Gamepad</th><th>Mobile Touch</th></tr></thead>'
        f'<tbody>{ctrl_rows}</tbody></table></div>'
        f'{frame_fig("/assets/pokemon-survivors/frames/combat-hud-controls.webp", "Pokémon Survivors live combat HUD showing WASD movement prompt, 6 move slots, 6 item slots, SPACE Special, and minimap", "In-game combat HUD on desktop showing the 6 move slots, 6 item slots, Special button, and minimap.")}'
        '</section>'
        '<section id="modes">'
        '<h2>All 7 Game Modes &amp; Poké Realm Overview</h2>'
        '<p>Poké Realm places signed-in players into four town channels (Pallet Town, Cerulean City, Goldenrod City, Jubilife City—up to 40 trainers each) with quick-chat/emotes only, 12×9 Secret Bases (up to 60 pieces from Bibarel’s Carpentry’s 167 catalog items: 121 for ₽, 46 for Gems), Fishing, Arcade, Café tables, two newly sittable beach chairs under the Pier parasols, Safari Zone, and Delibird’s Chalet. In the lobby north-west of center, Smeargle’s new <strong>Pokémon Lab</strong> (press <code>K</code> on PC, or open from the Plaza/Collection tab on mobile) houses your Pokédex, the site Pokédex, Tier List, guide Library, and the <strong>Art Studio</strong> crediting every sprite and portrait artist.</p>'
        '<p><strong>Dec 28, 2026 Year-end fixes:</strong> Opening a move-choice or evolution screen while walking over a <strong>Tera Shard</strong> now resets the shard timer with a brief walk-off buffer instead of switching your Tera type (stand still until the ring fills to switch). In <strong>Mine Dig</strong>, after 10 walls without a missing fossil, the guaranteed fossil on the next wall now always fits even when that wall also holds Meltan’s Mystery Box or Diancie’s Pink Diamond (dig it out completely before the wall collapses, or the next wall spawns another). In <strong>Express Delivery</strong>, chimney spacing from Delibird now stays consistent across portrait, landscape, tablet, and desktop screens.</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Mode</th><th>Account</th><th>What You Do</th></tr></thead>'
        f'<tbody>{mode_rows}</tbody></table></div>'
        '</section>'
        '<section id="coop">'
        '<h2>4-Player Online Co-op Rules, Public Queue &amp; Scaling</h2>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Rule</th><th>Verified Co-op Behavior</th></tr></thead>'
        f'<tbody>{coop_rows}</tbody></table></div>'
        '</section>'
        '<section id="mastery-shop">'
        '<h2>Pokémon Mastery, Boss Fight Variety, Fastest Win &amp; Shop Price Cuts (Dec 31, 2026)</h2>'
        '<h3>Per-Pokémon Mastery Milestones</h3>'
        f'<p>Every run lasting <strong>{data["mastery"]["min_minutes"]} minutes or longer</strong> counts toward that Pokémon’s Mastery ({escape(data["mastery"]["counted_modes"])}). {escape(data["mastery"]["account_note"])} Check progress on the partner select screen (press <code>M</code> on desktop or tap the Mastery line on mobile).</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Runs (≥5 min)</th><th>Milestone Reward</th></tr></thead><tbody>'
        + "".join(f'<tr><th scope="row"><strong>{m["runs"]} runs</strong></th><td>{escape(m["reward"])}</td></tr>' for m in data["mastery"]["milestones"])
        + '</tbody></table></div>'
        '<h3>Dynamic Boss Fights &amp; Fastest Win Board</h3>'
        '<ul>'
        '<li><strong>Per-Run Boss Draws &amp; Red “!” Warnings:</strong> Onix, Snorlax, Blizzard bosses, and map legendaries/mythicals (including Mewtwo) now draw attack substitutions, order, and rhythm (steady, paired with rest, or accelerating to a pause) each run—with a red <code>!</code> on attack start, <code>!!</code> before chained attacks, dotted trajectory lines before projectile rings fire, and ground circles rendered on top of the horde. Daily Challenge and Co-op share the same draw; rift bosses, Tera Raids, and Arceus remain fixed.</li>'
        '<li><strong>Fastest Win Ranking (<code>V</code> Key):</strong> Switch between <em>Time survived</em> and <em>Fastest win</em> in Ranking to compare server-verified solo Mewtwo clear times down to the hundredth of a second per difficulty (ties break by earlier run start; solo only, no prizes; starts fresh from Dec 31, 2026).</li>'
        '</ul>'
        '<h3>Updated Incubator &amp; Kecleon Egg Prices</h3>'
        f'<p>Extra incubator slots 4–8 now total <strong>{escape(data["shop_economy"]["incubator_total"])}</strong> (slots 5 and 6 moved down to Shop Lv 3 and Lv 4), daily Kecleon Eggs cost <strong>{escape(data["shop_economy"]["kecleon_egg_prices"])}</strong>, and Quick Incubators cost <strong>{escape(data["shop_economy"]["quick_incubator_price"])}</strong>. Permanent upgrades, shop levels, Bag items, TMs, evolution items, Bottle Caps, and styles kept their prices.</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Incubator Slot</th><th>Shop Level Required</th><th>New Price</th></tr></thead><tbody>'
        + "".join(f'<tr><th scope="row"><strong>{s["slot"]}</strong></th><td>{escape(s["shop_req"])}</td><td><strong>{escape(s["price"])}</strong></td></tr>' for s in data["shop_economy"]["incubator_slots"])
        + '</tbody></table></div>'
        '</section>'
        '<section id="difficulty">'
        '<h2>Standard Mode Difficulty Multipliers (Normal, Hard &amp; Nightmare)</h2>'
        '<p>Applies to standard-mode runs (for Legend Mode’s steeper Nightmare scaling of 2.61× HP / 2.5× damage taken, see <a href="/pokemon-survivors/legendaries-and-megas/#legend-difficulty">Legend Mode Scaling</a>).</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Difficulty</th><th>Enemy HP</th><th>Damage Taken</th><th>Spawn Rate</th><th>Enemy Speed</th><th>Scaling / Min</th><th>Healing</th></tr></thead>'
        f'<tbody>{diff_rows}</tbody></table></div>'
        f'{frame_fig("/assets/pokemon-survivors/frames/outbreak-christmas-run.webp", "Early-run (00:07, Lv 1) Pokémon Survivors capture showing Mass Outbreak of Litwick alert and live snowfield HUD", "Early snowfield run (00:07, Lv 1) showing the daily Mass Outbreak banner and live HUD.")}'
        '</section>'
        '<section id="mobile" class="prose">'
        '<h2>How to Play on Android, iOS &amp; PC (PWA Install)</h2>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Platform</th><th>Status</th><th>How to Play</th></tr></thead><tbody>'
        '<tr><td><strong>Windows / macOS / Linux</strong></td><td>Official (Free)</td><td>Any modern browser (Chrome, Edge, Firefox, Safari) with keyboard or USB/Bluetooth gamepad.</td></tr>'
        '<tr><td><strong>Android</strong></td><td>Official Web / PWA</td><td>Open pokemonsurvivors.com in Chrome (portrait or landscape) → Menu → <em>Add to Home screen</em>. No official APK.</td></tr>'
        '<tr><td><strong>iPhone / iPad (iOS)</strong></td><td>Official Web / PWA</td><td>Open pokemonsurvivors.com in Safari → Share → <em>Add to Home Screen</em> for full-screen play.</td></tr>'
        '<tr><td><strong>Steam / Switch / 3DS / ROM</strong></td><td>Not Available</td><td>Browser-only fan game; no console port, Steam store page, or downloadable ROM exists.</td></tr>'
        '</tbody></table></div>'
        '<p><strong>Embedded-site sign-in &amp; crash-notice fixes (Dec 28, 2026):</strong> If you play inside a third-party site and your browser (such as Firefox) blocks the sign-in tab, the game now displays a direct link to sign in on pokemonsurvivors.com and carries your local progress over when tapped (if the host site also blocks taps, long-press to open in a new tab—though progress does not transfer that way). False “game closed by itself” prompts when switching tabs or closing the browser are also fixed, and optional crash reports now include anonymous session duration, Pokémon memory use, and tab-return state for review before sending.</p>'
        f'{frame_fig("/assets/pokemon-survivors/frames/christmas-sleigh-intro.webp", "Rotom welcoming a new player on the snowfield map with Delibird flying overhead", "First-run Rotom introduction lets you take a 2-minute tutorial or jump straight into standard mode.")}'
        '</section>'
        '<section id="comparison">'
        '<h2>Pokémon Survivors vs PokéSurvivor vs Pokémon Survivor Burst</h2>'
        '<p>Search results frequently mix up three completely different Pokémon survivor fan games. Compare them side by side so you open the right wiki:</p>'
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Feature</th><th>Pokémon Survivors (This Hub)</th><th><a href="/poke-survivor/">PokéSurvivor</a></th><th><a href="/pokemon-survivor-burst/">Pokémon Survivor Burst</a></th></tr></thead>'
        f'<tbody>{vs_rows}</tbody></table></div>'
        '</section>'
        f'{faq_section(faqs)}'
        '<section class="related-tasks" data-reg></section>'
    )

    title = "Pokémon Survivors Beginner’s Guide: Controls, Co-op & Mobile"
    desc = (
        "Pokémon Survivors beginner guide: first-run steps, PC/gamepad/touch controls, "
        "4-player Online Co-op scaling, Poké Realm, 7 modes & Android/iOS PWA setup."
    )
    return shell(f"{BASE}beginners-guide/", title, desc, main_html, "/assets/pokemon-survivors/frames/combat-hud-controls.webp", fmt="beginner"), [q for q, _ in faqs]


def build_trust_and_404(data, email):
    meta = data["meta"]
    c = compute_counts(data)

    about_html = shell(
        f"{BASE}about/",
        "About This Pokémon Survivors Guide — Megabonk.org",
        "Editorial scope, MIT open-source data references, and correction standards for Megabonk.org's Pokémon Survivors hub.",
        '<h1>About This Pokémon Survivors Guide</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span><span class="meta-pill">Unofficial Fan Resource</span></p>'
        '<div class="answer">'
        f'<p>This Pokémon Survivors section on Megabonk.org is an independent fan reference covering Pedro Barretto’s free browser game at {ext(OFFICIAL, "pokemonsurvivors.com")}. It organizes real-run tier rankings, all {c["move_evo_count"]} move evolutions, {c["held_item_count"]} held items, {c["mega_count"]} Mega Evolutions, Legend Mode unlocks, and seasonal events.</p>'
        '</div>'
        '<div class="prose">'
        '<h2>Independence and Attribution</h2>'
        '<p>Megabonk.org is not affiliated with, endorsed by, or sponsored by Pedro Barretto, Nintendo, Creatures Inc., GAME FREAK inc., The Pokémon Company, or Spike Chunsoft. To respect the non-commercial CC BY-NC 4.0 license on PMD SpriteCollab fan portraits used inside the game, this hub does not redistribute SpriteCollab portrait files; table and build reference icons use standard Pokédex sprite references (via PokéAPI sprites, consistent with other Pokémon sections on Megabonk.org), while in-game interface captures document gameplay directly from the public browser edition.</p>'
        '<h2>Data Sources and Verification Scope</h2>'
        f'<p>Game rules, held-item scaling, move evolution pairs, Lv 3 move reactions, Mega Stones, Legend Paths, per-Pokémon Mastery, New Year 2027 gifts, and Natal 2026 Chalet rewards are verified directly against the official English guide, changelog, and MIT-licensed open-source repository ({ext(REPO, "pedrobarretto/pokemon-survivors")}) checked on {meta["checked_date"]}. Tier List win rates reflect the official 30-day snapshot of {meta["tier_total_runs"]:,} standard runs through {meta["tier_snapshot_date"]}. Loadout setups on our Builds page combine those verified mechanics into practical 6-move plans.</p>'
        '<h2>Section Coverage and Corrections</h2>'
        f'<p>This hub maintains six dedicated guides: Tier List ({c["ranked_count"]} ranked families), Move Evolutions &amp; Held Items ({c["move_evo_count"]} evolutions + {c["held_item_count"]} items), Builds ({c["build_count"]} loadouts), Mega Evolutions &amp; Legendaries ({c["mega_count"]} Megas + {c["legendary_count"]} bosses), Codes &amp; Christmas Chalet Gifts ({c["chalet_box_count"]} boxes), and Beginner’s Guide &amp; Co-op. To report changes or errors, visit our <a href="/pokemon-survivors/contact/">Contact page</a>.</p>'
        '</div>',
        "/assets/pokemon-survivors/promo/hero-aurora.webp",
        trust=True,
    )

    contact_html = shell(
        f"{BASE}contact/",
        "Contact — Pokémon Survivors Guide | Megabonk.org",
        "Report patch updates, data corrections, or broken filters for Megabonk.org's Pokémon Survivors section.",
        '<h1>Contact and Corrections</h1>'
        f'<p class="page-meta"><span>Megabonk.org · Updated {meta["checked_date"]}</span><span class="meta-pill">Editorial Contact</span></p>'
        '<div class="answer">'
        f'<p>Send corrections, patch updates, or broken-filter reports directly to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>'
        '</div>'
        '<div class="prose">'
        '<h2>What to Include in a Report</h2>'
        '<ul>'
        '<li>The page URL and exact Pokémon, move evolution, Mega Stone, or Legend Path entry affected.</li>'
        '<li>The date or changelog note if a recent update changed stats, event windows, or Co-op rules.</li>'
        '<li>Browser and device width if you spotted a mobile layout or filter issue.</li>'
        '</ul>'
        '<h2>Game Account Boundary</h2>'
        '<p>Megabonk.org is an unofficial fan wiki and cannot restore cloud saves, reset @handles, or resolve gem ledger issues. For official account or bug support, use the links provided on the official Pokémon Survivors website.</p>'
        '</div>',
        "/assets/pokemon-survivors/promo/hero-aurora.webp",
        trust=True,
    )

    e404_html = shell(
        f"{BASE}404",
        "Page Not Found — Pokémon Survivors Guide | Megabonk.org",
        "The requested Pokémon Survivors guide page was not found on Megabonk.org.",
        '<h1>Page Not Found (404)</h1>'
        '<div class="answer"><p>That Pokémon Survivors guide page does not exist or has moved. Jump back into our live tools below.</p></div>'
        '<h2>Active Pokémon Survivors Guides</h2>'
        '<div class="ps-hero-actions">'
        f'<a class="ps-btn ps-btn-primary" href="{BASE}">Pokémon Survivors Hub</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}tier-list/">Tier List ({c["ranked_count"]})</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}evolutions/">Move Evolutions ({c["move_evo_count"]})</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}builds/">Best Builds ({c["build_count"]})</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}legendaries-and-megas/">Megas &amp; Legendaries</a>'
        f'<a class="ps-btn ps-btn-secondary" href="{BASE}codes/">Codes &amp; Chalet Gifts</a>'
        '</div>',
        "/assets/pokemon-survivors/promo/hero-aurora.webp",
        trust=True,
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="pokemon-survivors">Pokémon Survivors tier list, evolution filters, and guides</h2>'
        '<p>Updated 1 January 2027. The Pokémon Survivors tier-list table, 53-move evolution and 36-held-item filters, '
        '71-Mega and Legend Mode lookup, and Delibird’s Chalet gift table run locally in your browser using read-only page data. '
        'Optional URL parameters such as ?pokemon=, ?tier=, ?move=, or ?item= pre-select local table filters without storing personal data, '
        'sending analytics, or connecting to Pokémon Survivors accounts or servers. '
        'Ordinary Pokémon Survivors guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; '
        'section About, Contact, and 404 pages carry no advertising. External links to pokemonsurvivors.com and GitHub open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="pokemon-survivors">.*?</h2>\s*<p>.*?</p>', re.S)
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
    """Keep config/integrations.json's pokemon-survivors-tools synced in place with exact hash and date guard."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash("assets/pokemon-survivors/tools.js")
    tools_src = f"/assets/pokemon-survivors/tools.js?v={tools_v}"
    tools_pages = [
        "pokemon-survivors/tier-list/index.html",
        "pokemon-survivors/evolutions/index.html",
        "pokemon-survivors/legendaries-and-megas/index.html",
        "pokemon-survivors/codes/index.html",
    ]
    entry = {
        "id": "pokemon-survivors-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-23 Pokémon Survivors /yanjiu local table search, sort, filter, and anchor-unlock helper; zero network or storage.",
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
        if sv.get("id") == "pokemon-survivors-tools":
            svcs[i] = entry
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
    cur_ref = str(cfg.get("change_reference", ""))
    target_ref = "2026-12-23 Pokémon Survivors GAME_HUB (/yanjiu): 7 ordinary AdSense pages + 4 local tools.js pages."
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

    all_htmls = sorted((ROOT / "pokemon-survivors").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_survivors.py (2026-12-23)."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'pokemon-survivors').rglob('*.html')) "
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
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}evolutions/",
        f"{SITE}{BASE}builds/",
        f"{SITE}{BASE}legendaries-and-megas/",
        f"{SITE}{BASE}codes/",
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
    """In-memory dynamic count mutation & scoped section assertions (SOP 00 §0.2.5, no Python assert)."""
    data = load_data()
    pages_manifest = load_pages()
    email = load_contact_email()

    def check(cond, msg):
        if not cond:
            raise RuntimeError(f"self_test failed: {msg}")

    c0 = compute_counts(data)
    check(c0["ranked_count"] == len(data["tier_list"]), "ranked_count mismatch")
    check(c0["move_evo_count"] == len(data["move_evolutions"]), "move_evo_count mismatch")
    check(c0["mega_count"] == len(data["megas"]), "mega_count mismatch")
    check(c0["chalet_box_count"] == len(data["christmas"]["chalet_boxes"]), "chalet_box_count mismatch")

    # Mutate in-memory copies by deleting 1 record from EVERY key list and verify ALL rendered counts drop by 1
    mut = copy.deepcopy(data)
    mut["tier_list"].pop()
    mut["move_evolutions"].pop()
    mut["held_items"].pop()
    mut["megas"].pop()
    mut["christmas"]["chalet_boxes"].pop()
    cm = compute_counts(mut)
    as_of_d = parse_as_of_date("__UPDATED__", mut["meta"]["checked_date"])

    home_mut, _ = build_home(mut, pages_manifest, as_of_d)
    home_archived, _ = build_home(mut, pages_manifest, datetime.date(2027, 1, 8))
    tl_html, _ = build_tier_list(mut)
    ev_html, _ = build_evolutions(mut)
    mg_html, _ = build_legendaries_megas(mut)
    cd_party, _ = build_codes(mut, datetime.date(2026, 12, 24))
    cd_after, _ = build_codes(mut, datetime.date(2026, 12, 29))
    cd_ny, _ = build_codes(mut, datetime.date(2027, 1, 1))
    cd_concluded, _ = build_codes(mut, datetime.date(2027, 1, 8))
    about_html, _, e404_html = build_trust_and_404(mut, email)

    # Scoped assertions in homepage FAQ/hero, meta description, H1, filter dropdowns, counter, status, and trust/404 pages
    check(f'Across all {cm["ranked_runs_sum"]:,} tracked standard runs' in home_mut, "Home FAQ total_runs failed dynamic mutation (B07)")
    check(f'({cm["ranked_count"]} ranked families from {cm["ranked_runs_sum"]:,} runs)' in home_mut, "Home hero runs failed dynamic mutation")
    check("Chalet Grace: Through Jan 4" in home_mut and "Natal 2026 Archived" in home_archived, "Home Christmas/New Year archive switch failed (2027-01-08)")
    check(f'({cm["ranked_count"]} Ranked)' in tl_html, "Tier list H1/title failed dynamic mutation")
    check(f'Starters + Eggs ({cm["ranked_count"]})' in tl_html, "Tier list dropdown failed dynamic mutation")
    check(f'Showing {cm["ranked_count"]} of {cm["ranked_count"]} ranked families' in tl_html, "Tier list counter failed mutation")
    check(f'Move Evolutions ({cm["move_evo_count"]})' in ev_html, "Evolutions H1/title failed mutation")
    check(f'All {cm["held_item_count"]} Items' in ev_html, "Held items dropdown failed dynamic mutation (B07)")
    check(f'Showing {cm["held_item_count"]} of {cm["held_item_count"]} held items' in ev_html, "Held items counter failed mutation")
    check(f'Mega Evolutions ({cm["mega_count"]})' in mg_html, "Megas H1/title failed mutation")
    check(f'All {cm["mega_count"]} Megas' in mg_html, "Megas dropdown failed dynamic mutation (B07)")
    check(f'Dual-Mega Families ({cm["dual_mega_count"]} forms)' in mg_html, "Dual-Mega count failed mutation")
    check(f'({cm["chalet_box_count"]} Fixed Boxes)' in cd_party, "Codes H1 failed mutation")
    check("Christmas Party Active" in cd_party and "Chalet Grace Window" in cd_after and "New Year Gift (Jan 1–7)" in cd_ny and "Natal 2026 Event Concluded" in cd_concluded, "Christmas/New Year status date switch failed (A01)")
    check(f'({cm["ranked_count"]} ranked families)' in about_html, "About page count failed dynamic mutation")
    check(f'Tier List ({cm["ranked_count"]})' in e404_html, "404 page count failed dynamic mutation")
    print(f"SELF-TEST PASS: all 5 list mutations & date switch verified ({c0['ranked_count']}->{cm['ranked_count']} ranked, {c0['move_evo_count']}->{cm['move_evo_count']} evos, {c0['held_item_count']}->{cm['held_item_count']} items, {c0['mega_count']}->{cm['mega_count']} megas, {c0['chalet_box_count']}->{cm['chalet_box_count']} boxes).")


def build(as_of_arg="__UPDATED__"):
    data = load_data()
    pages_manifest = load_pages()
    email = load_contact_email()
    as_of_date = parse_as_of_date(as_of_arg, data["meta"]["checked_date"])
    faq_map = {}

    home_html, home_qs = build_home(data, pages_manifest, as_of_date)
    tl_html, tl_qs = build_tier_list(data)
    ev_html, ev_qs = build_evolutions(data)
    bl_html, bl_qs = build_builds(data)
    mg_html, mg_qs = build_legendaries_megas(data)
    cd_html, cd_qs = build_codes(data, as_of_date)
    bg_html, bg_qs = build_beginners_guide(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("pokemon-survivors/index.html", home_html, home_qs),
        ("pokemon-survivors/tier-list/index.html", tl_html, tl_qs),
        ("pokemon-survivors/evolutions/index.html", ev_html, ev_qs),
        ("pokemon-survivors/builds/index.html", bl_html, bl_qs),
        ("pokemon-survivors/legendaries-and-megas/index.html", mg_html, mg_qs),
        ("pokemon-survivors/codes/index.html", cd_html, cd_qs),
        ("pokemon-survivors/beginners-guide/index.html", bg_html, bg_qs),
        ("pokemon-survivors/about/index.html", about_html, []),
        ("pokemon-survivors/contact/index.html", contact_html, []),
        ("pokemon-survivors/404.html", e404_html, []),
    ]
    for rel, html_doc, qs in outputs:
        faq_map[rel] = qs

    # Pre-sync game-seo.json so write_html / edit_seo stay aligned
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
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_survivors.py (2026-12-23)."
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
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "pokemon-survivors"],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, "pokemon-survivors")
    f404 = ROOT / "pokemon-survivors/404.html"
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
    print(f"Built {len(outputs)} Pokémon Survivors pages and synced manifest/SEO/pages_list/integrations.")


def main():
    ap = argparse.ArgumentParser(description="Build Pokémon Survivors GAME_HUB on Megabonk.org.")
    ap.add_argument("--self-test", action="store_true", help="Run dynamic count & mutation tests without writing files.")
    ap.add_argument("--as-of", default="", help="Override Brasília event date (YYYY-MM-DD) for time-sensitive status labels.")
    ap.add_argument("--as-of-updated", action="store_true", help="Pin event date to data.meta.checked_date for deterministic CI builds.")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        as_of_arg = "__UPDATED__" if args.as_of_updated or not args.as_of else args.as_of
        build(as_of_arg=as_of_arg)


if __name__ == "__main__":
    main()
