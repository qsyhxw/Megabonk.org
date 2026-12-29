#!/usr/bin/env python3
"""Dreamland Survivors GAME_HUB generator — pure Python stdlib, single source of truth from data/dreamland-survivors-data.json."""
import copy
import hashlib
import html as H
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import game_seo
from site_analytics import write_html

GAME = "dreamland-survivors"
BASE = "/dreamland-survivors/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-28"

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


def load_contact_email() -> str:
    return json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))["email"]


def compute_metrics(data: dict) -> dict:
    chars = data["characters"]
    weapons = data["weapons"]
    tomes = data["tomes"]
    items = data["items"]
    upgrades = data["meta_upgrades"]
    maps = data["maps"]
    shrines = data["shrine_blessings"]
    builds = data["builds"]

    rar_counts = {"common": 0, "rare": 0, "epic": 0, "legendary": 0}
    for it in items:
        r = it["rarity"]
        rar_counts[r] = rar_counts.get(r, 0) + 1

    char_silver = sum(int(c.get("cost", 0)) for c in chars)
    weapon_silver = sum(int(w.get("cost", 0)) for w in weapons)
    item_silver = sum(int(it.get("cost", 0)) for it in items)
    upgrade_silver = sum(int(u.get("total_cost", 0)) for u in upgrades)
    total_silver = char_silver + weapon_silver + item_silver + upgrade_silver
    total_perks = sum(len(w.get("perks", [])) for w in weapons)
    free_weapons = sum(1 for w in weapons if int(w.get("cost", 0)) == 0)
    free_chars = sum(1 for c in chars if int(c.get("cost", 0)) == 0)

    items_free = sum(1 for it in items if it.get("unlock_type", "free") == "free")
    items_silver_count = sum(1 for it in items if it.get("unlock_type") == "silver")
    items_ach_count = sum(1 for it in items if it.get("unlock_type") == "achievement")

    checked_date = data["meta"].get("checked_date", BUILD_DATE)
    return {
        "version": data["meta"]["client_version"],
        "published_date": data["meta"]["published_date"],
        "checked_date": checked_date,
        "updated_en": format_date_en(checked_date),
        "heroes_count": len(chars),
        "free_heroes_count": free_chars,
        "weapons_count": len(weapons),
        "free_weapons_count": free_weapons,
        "perks_count": total_perks,
        "generic_perks_count": len(data["generic_perks"]),
        "tomes_count": len(tomes),
        "shrines_count": len(shrines),
        "items_count": len(items),
        "items_free": items_free,
        "items_silver_count": items_silver_count,
        "items_ach_count": items_ach_count,
        "items_common": rar_counts["common"],
        "items_rare": rar_counts["rare"],
        "items_epic": rar_counts["epic"],
        "items_legendary": rar_counts["legendary"],
        "upgrades_count": len(upgrades),
        "maps_count": len(maps),
        "builds_count": len(builds),
        "char_silver": char_silver,
        "weapon_silver": weapon_silver,
        "item_silver": item_silver,
        "upgrade_silver": upgrade_silver,
        "total_silver": total_silver,
        "boss_plains_hp": maps[0]["boss_effective_hp"],
        "boss_winter_hp": maps[1]["boss_effective_hp"],
        "boss_crypt_hp": maps[2]["boss_effective_hp"],
    }


def img_figure(web_path: str, alt: str, *, eager: bool = False) -> str:
    w, h = image_dims(web_path)
    ld = ' loading="eager"' if eager else ' loading="lazy"'
    return f'<figure class="ds-figure"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="{esc(alt)}"{ld}></figure>'


def sprite_slot(web_path: str, *, large: bool = False) -> str:
    w, h = image_dims(web_path)
    cls = "ds-icon-slot ds-icon-slot--lg" if large else "ds-icon-slot"
    return f'<span class="{cls}"><img src="{esc(web_path)}" width="{w}" height="{h}" alt="" loading="lazy"></span>'


def tier_badge(tier: str) -> str:
    t = str(tier).upper()
    cls = f"ds-tier-badge ds-tier-{t}" if t in ("S", "A", "B") else "ds-tier-badge ds-tier-B"
    return f'<span class="{cls}">{esc(t)}</span>'


def rar_badge(rarity: str) -> str:
    r = str(rarity).lower()
    return f'<span class="ds-rar ds-rar-{esc(r)}">{esc(r.capitalize())}</span>'


def faq_section(items) -> str:
    parts = ['<section id="faq"><h2>Frequently Asked Questions</h2><div class="ds-faq-list">']
    for item in items:
        q, a = item[0], item[1]
        parts.append(f'<div class="ds-faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></div>')
    parts.append("</div></section>")
    return "".join(parts)


def render_shell(
    *,
    rel_url: str,
    title: str,
    desc: str,
    body_html: str,
    version: str,
    format_name: str = "database",
    is_hub: bool = False,
    is_plain: bool = False,
    is_404: bool = False,
    with_tools: bool = False,
    og_image: str = "/assets/dreamland-survivors/promo/hero-cover-1280.webp",
    extra_ld=None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={asset_hash(f"assets/{GAME}/hub.css")}">' if is_hub else ""
    tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={asset_hash(f"assets/{GAME}/tools.js")}"></script>' if with_tools else ""
    canonical = f"{SITE}{BASE}404" if is_404 else f"{SITE}{rel_url}"
    robots = '<meta name="robots" content="noindex, follow">' if is_404 else ""
    ads = "" if (is_plain or is_404) else NITRO_ADS
    body_cls = f"guide-layout {GAME}-theme {GAME}-hub" if is_hub else f"guide-layout {GAME}-theme {GAME}-guide"
    fmt_attr = f' data-format="{format_name}"' if format_name else ""
    ld_html = ""
    if extra_ld:
        for obj in extra_ld:
            ld_html += f'<script type="application/ld+json">{safe_json_ld(obj)}</script>'

    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{esc(title)}</title>"
        f'<meta name="description" content="{esc(desc)}">'
        f"{robots}"
        f'<link rel="canonical" href="{canonical}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/assets/{GAME}/logo.svg" type="image/svg+xml">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">'
        f"{hub_css}"
        f"{ld_html}"
        f"{ads}"
        f"{tools_js}"
        f'</head><body class="{body_cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/{GAME}/logo.svg" width="36" height="36" alt="">'
        f'<span>Dreamland Survivors<small>v{esc(version)} Browser Guide &amp; Wiki</small></span>'
        f"</a>"
        f'<nav class="desktop-nav" aria-label="Dreamland Survivors navigation"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Dreamland Survivors mobile navigation"></nav>'
        f"</details>"
        f"</div></header>"
        f"{body_html}"
        f'<footer class="site-footer"></footer>'
        f"</body></html>\n"
    )


def build_hub_page(data: dict, m: dict):
    rel_url = BASE
    title = "Dreamland Survivors Guide & Wiki: Play, Builds & Evos"
    desc = (
        f"Play Dreamland Survivors free online and browse v{m['version']} data: all {m['heroes_count']} heroes, "
        f"{m['weapons_count']} weapons & Lv.25 evolutions, {m['tomes_count']} tomes, {m['items_count']} items, "
        f"{m['maps_count']} bosses & Silver upgrades."
    )
    embed_url = data["meta"]["embed_url"]
    catalog_url = data["meta"]["official_catalog_url"]
    cov_w, cov_h = image_dims(f"/assets/{GAME}/promo/hero-cover-1280.webp")

    roster_html = "".join(
        f'<a class="ds-roster-item" href="{BASE}heroes-builds/#hero-{esc(c["id"])}">'
        f'<img src="{esc(c["sprite_path"])}" width="36" height="36" alt="" loading="eager">'
        f'<span>{esc(c["name"])}</span></a>'
        for c in data["characters"]
    )

    s_weapons = [w for w in data["weapons"] if w["tier"] == "S"][:4]
    s_preview = "".join(
        f'<div class="ds-loadout-chip">'
        f'<img src="{esc(w["icon_path"])}" width="24" height="24" alt="" loading="lazy">'
        f'<span><strong>{esc(w["name"])}</strong> &rarr; {esc(w["evo_name"])}</span></div>'
        for w in s_weapons
    )

    realm_cards = []
    for mp in data["maps"]:
        cls = f"ds-realm-card ds-realm-card--{mp['id']}"
        portal_note = (
            f"Portal to {mp['next'].capitalize()} (100% HP heal)"
            if mp["next"]
            else "No portal — enters endless Final Swarm"
        )
        bw, bh = image_dims(mp["boss_icon"])
        realm_cards.append(
            f'<div class="{cls}">'
            f'<div class="ds-realm-head">'
            f'<img src="{esc(mp["boss_icon"])}" width="{bw}" height="{bh}" alt="{esc(mp["boss_name"])} pixel boss sprite" loading="lazy">'
            f'<div><span class="ds-pill">Stage {mp["stage"]} &middot; 10:00 Boss</span>'
            f'<h3>{esc(mp["name"])}</h3></div></div>'
            f'<p><strong>{esc(mp["boss_name"])}</strong> &middot; {mp["boss_effective_hp"]:,} HP '
            f'({mp["boss_scale"]}x scale) &middot; drops {mp["boss_chest_drops"]} free chest{"s" if mp["boss_chest_drops"] > 1 else ""} &amp; {mp["boss_gold_burst"]} Gold.</p>'
            f'<p class="ds-entity-sub">{esc(portal_note)}</p>'
            f'</div>'
        )

    task_cards = [
        (
            "Weapons, Lv.25 Evolutions & Perks",
            f"{BASE}weapons-evolutions/",
            f"/assets/{GAME}/icons/w-lightning.webp",
            f"S-to-B tier list and searchable database of all {m['weapons_count']} weapons, {m['weapons_count']} Lv.25 evolutions, {m['perks_count']} exclusive perks, and cooldown floor rules.",
            "Browse all weapons",
            True,
        ),
        (
            "Heroes Tier List & 4-Slot Build Validator",
            f"{BASE}heroes-builds/",
            f"/assets/{GAME}/icons/hero-mage.webp",
            f"Compare all {m['heroes_count']} heroes' uncapped per-level passives, review {m['builds_count']} formula-checked editorial builds, and validate 4-weapon + 4-tome setups.",
            "Compare heroes & builds",
            True,
        ),
        (
            f"All {m['items_count']} Items, {m['tomes_count']} Tomes & Luck Math",
            f"{BASE}items-tomes/",
            f"/assets/{GAME}/icons/it-thermal_shock.webp",
            f"Filter {m['items_common']} Common, {m['items_rare']} Rare, {m['items_epic']} Epic & {m['items_legendary']} Legendary items plus real-time Luck softcap (100) rarity odds.",
            "Open item & tome DB",
            False,
        ),
        (
            f"{m['maps_count']} Maps, 10:00 Bosses & Silver Upgrades",
            f"{BASE}maps-bosses-upgrades/",
            f"/assets/{GAME}/icons/boss-crypt.webp",
            f"Plains to Forgotten Crypt boss attacks ({m['boss_plains_hp']:,} to {m['boss_crypt_hp']:,} HP), {m['upgrades_count']} Silver upgrades ({m['upgrade_silver']:,} total) & payout calculator.",
            "Plan Silver & bosses",
            False,
        ),
        (
            "Cursed Chests & Dream Altars Rules",
            f"{BASE}items-tomes/#luck-calculator",
            f"/assets/{GAME}/icons/t-luck.webp",
            f"14% cursed chest rate (70% Epic / 30% Legendary initial roll at 0 Luck, Luck-shifted, eligible-pool fallback + 5 elites) and {data['rules']['shrine_count']} Dream Altars per map (+{data['rules']['shrine_luck_bonus']} Luck).",
            "Calculate rarity odds",
            False,
        ),
        (
            "Full Silver Unlock Budget (19,070)",
            f"{BASE}maps-bosses-upgrades/#silver-calculator",
            f"/assets/{GAME}/icons/up-greed.webp",
            f"Exact Silver breakdown: {m['upgrade_silver']:,} upgrades, {m['weapon_silver']:,} weapons, {m['item_silver']:,} items & {m['char_silver']:,} heroes with 300-Silver soft cap math.",
            "Open Silver calculator",
            False,
        ),
    ]

    mosaic_html = "".join(
        f'<a class="ds-task-card{" ds-task-card--feature" if feat else ""}" href="{esc(href)}">'
        f'<div class="ds-task-card-top">{sprite_slot(icon)}<h3 class="ds-task-card-title">{esc(ttl)}</h3></div>'
        f"<p>{esc(summary)}</p>"
        f'<span class="ds-task-card-cta">{esc(cta)} &rarr;</span></a>'
        for ttl, href, icon, summary, cta, feat in task_cards
    )

    updates_html = "".join(
        f'<div class="ds-card">'
        f'<span class="ds-pill">{esc(u["date"])}</span>'
        f'<h3><a href="{esc(u["href"])}">{esc(u["title"])}</a></h3>'
        f'<p>{esc(u["summary"])}</p></div>'
        for u in data["updates"]
    )

    hub_faqs = [
        (
            "Is Dreamland Survivors free to play in a browser?",
            "Yes. Dreamland Survivors by Zadzi is free to play directly in desktop or mobile landscape browsers through GameDistribution with no download or account required. A brief GameDistribution pre-roll ad may appear before the game loads.",
        ),
        (
            "What are the controls for Dreamland Survivors?",
            "Move with WASD or arrow keys (drag anywhere on touchscreens or use a gamepad left stick) and press Space or Shift to dash with 0.32 seconds of invulnerability frames. Weapons fire automatically; select level-up cards with the mouse or keys 1–3, press E for chests and portals, M for the full map, and Esc or P to pause.",
        ),
        (
            "How do weapon evolutions work in Dreamland Survivors?",
            f"You do not need a specific pairing tome to evolve weapons. Reach Level {data['rules']['weapon_max_level']} on any of the {m['weapons_count']} weapons and it automatically evolves on that final level-up, alongside four perk choices at Levels 5, 10, 15, and 20.",
            ("See all 17 Lv.25 evolutions", f"{BASE}weapons-evolutions/"),
        ),
        (
            "When does the boss spawn and how do portals work?",
            f"Each map spawns its boss at 10:00 (600 seconds): Crimson Demon ({m['boss_plains_hp']:,} HP) in Dreamland Plains, Frost Titan ({m['boss_winter_hp']:,} HP) in Frostlands, and Void Lord ({m['boss_crypt_hp']:,} HP) in Forgotten Crypt. Defeating the Plains or Frostlands boss opens a portal that carries your entire build forward and heals you to 100% HP; Forgotten Crypt has no portal and continues into the endless Final Swarm.",
            ("Read full boss & portal guide", f"{BASE}maps-bosses-upgrades/"),
        ),
        (
            "Why is the game window blank or stuck loading?",
            "Dreamland Survivors loads from GameDistribution's HTML5 servers and requires active WebGL/Canvas support. Strict ad blockers, privacy shields, or school/office network filters can block GameDistribution's SDK script; disable blocking for this page, refresh, or open the official GameDistribution page directly.",
        ),
        (
            "Is this the same game as Dark Fairy Tale: Dreamland Survivors on Steam?",
            "No. This guide covers the free HTML5 pixel-art browser roguelike Dreamland Survivors created by Zadzi and distributed on GameDistribution (released October 12, 2026). Dark Fairy Tale: Dreamland Survivors is a separate paid PC game by BINGOBELL featuring Pinocchio and Dream Eggs.",
        ),
    ]

    body = (
        f'<section class="ds-hub-hero" aria-label="Dreamland Survivors overview and browser game">'
        f'<div class="ds-hero-inner">'
        f'<div class="ds-hero-copy">'
        f"<h1>Dreamland Survivors Guide &amp; Wiki</h1>"
        f'<div class="ds-hero-status">'
        f'<span class="ds-pill ds-pill--gold">Free Browser HTML5</span>'
        f'<span>Unofficial Guide</span>'
        f'<span>Client v{esc(m["version"])}</span>'
        f'<span>Updated {esc(m["updated_en"])}</span>'
        f"</div>"
        f'<p class="ds-hero-sub">Play the pixel-art survivor roguelike by Zadzi right below, then optimize your 4-weapon + 4-tome build using exact v{esc(m["version"])} data for all {m["heroes_count"]} heroes, {m["weapons_count"]} Lv.25 evolutions, {m["items_count"]} items, and {m["maps_count"]} boss realms.</p>'
        f'<div class="ds-hero-actions">'
        f'<a class="ds-btn ds-btn--primary" href="#play-now">Play Free Online</a>'
        f'<a class="ds-btn ds-btn--emerald" href="{BASE}weapons-evolutions/">All {m["weapons_count"]} Weapons &amp; Evos</a>'
        f'<a class="ds-btn" href="{BASE}heroes-builds/">Builds &amp; Heroes</a>'
        f"</div>"
        f'<div class="ds-roster-strip" data-hub-entries aria-label="Playable heroes quick jump">{roster_html}</div>'
        f"</div>"
        f'<div id="play-now" class="ds-play-stage" data-ds-play-stage data-embed-url="{esc(embed_url)}">'
        f'<div class="ds-play-frame-box">'
        f'<div class="ds-play-cover" data-ds-cover>'
        f'<img src="/assets/{GAME}/promo/hero-cover-1280.webp" srcset="/assets/{GAME}/promo/hero-cover-800.webp 800w, /assets/{GAME}/promo/hero-cover-1280.webp 1280w" sizes="(max-width: 960px) 100vw, 620px" width="{cov_w}" height="{cov_h}" alt="Dreamland Survivors cover showing the blue-haired pixel hero fighting slimes beneath the Crimson Demon" loading="eager">'
        f'<div class="ds-play-overlay">'
        f'<button type="button" class="ds-btn ds-btn--primary ds-play-launch-btn" data-ds-launch>Play Dreamland Survivors</button>'
        f'<p class="ds-play-note">Click to load GameDistribution HTML5 client &middot; WASD + Space Dash &middot; Saves in browser</p>'
        f"</div></div>"
        f'<iframe id="game-frame" class="ds-play-iframe" data-game-frame title="Dreamland Survivors HTML5 game" allow="autoplay; fullscreen" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen hidden></iframe>'
        f"</div>"
        f'<div class="ds-play-bar">'
        f'<span>Official GameDistribution embed &middot; No download</span>'
        f'<div class="ds-play-bar-actions">'
        f'<button type="button" class="ds-play-mini-btn" data-ds-fullscreen>Fullscreen</button>'
        f'<a class="ds-play-mini-btn" href="{esc(catalog_url)}" target="_blank" rel="noopener noreferrer">Open on GameDistribution &#8599;</a>'
        f"</div></div></div>"
        f"</div></section>"
        f'<main id="main" class="ds-hub-main">'
        f'<nav class="ds-quick-jump" aria-label="Quick section links">'
        f'<a href="{BASE}weapons-evolutions/">17 Weapons</a>'
        f'<a href="{BASE}heroes-builds/">7 Heroes</a>'
        f'<a href="{BASE}heroes-builds/#ds-build-validator">4-Slot Builder</a>'
        f'<a href="{BASE}items-tomes/">51 Items</a>'
        f'<a href="{BASE}items-tomes/#tomes">12 Tomes</a>'
        f'<a href="{BASE}maps-bosses-upgrades/">3 Bosses &amp; Silver</a>'
        f"</nav>"
        f'<section id="guides" data-hub-entries>'
        f"<h2>Core Guides &amp; Interactive Databases</h2>"
        f'<div class="ds-task-mosaic">{mosaic_html}</div>'
        f"</section>"
        f'<section id="meta-snapshot">'
        f"<h2>Live v{esc(m['version'])} Meta Snapshot: Top Evolutions &amp; 3 Boss Realms</h2>"
        f'<div class="ds-answer-box">'
        f'<p><strong>Top S-Tier Lv.25 Evolutions:</strong> Every run caps at {data["rules"]["weapon_max_slots"]} weapons and {data["rules"]["tome_max_slots"]} tomes. Push one carry weapon to Level {data["rules"]["weapon_max_level"]} quickly—no pairing tome is required.</p>'
        f'<div class="ds-loadout-strip">{s_preview}</div>'
        f'<p><a href="{BASE}weapons-evolutions/?tier=S#weapons-db">Filter all S-tier weapons &rarr;</a> &middot; <a href="{BASE}items-tomes/?rarity=legendary#items-db">Filter all {m["items_legendary"]} Legendary items &rarr;</a> &middot; <a href="{BASE}heroes-builds/?preset=mage-tempest-snowball#ds-build-validator">Open Crypt Mage Preset in 4-Slot Builder &rarr;</a> &middot; <a href="{BASE}heroes-builds/?preset=starter-plains-clear#ds-build-validator">0-Silver Starter Preset &rarr;</a></p>'
        f"</div>"
        f'<div class="ds-preview-grid">{"".join(realm_cards)}</div>'
        f"</section>"
        f'<section id="how-to-play">'
        f"<h2>First-Run Loop, Controls &amp; Browser Save Notes</h2>"
        f'<div class="ds-card-grid ds-card-grid--2">'
        f'<div class="ds-card"><h3>5-Step Run Loop</h3>'
        f"<ol>"
        f"<li><strong>Move &amp; loop swarms:</strong> Steer with WASD/arrows or touch drag while weapons auto-fire; save Space/Shift Dash ({data['rules']['dash_iframes']}s i-frames) for encirclements.</li>"
        f"<li><strong>Lock 4 weapons &amp; 4 tomes:</strong> Spend your free Reroll and Banish early to remove off-build cards and hit Lv.5/10/15/20 weapon perks faster.</li>"
        f"<li><strong>Charge Dream Altars:</strong> Stand inside each altar circle for {data['rules']['shrine_charge_sec']} seconds to claim a permanent blessing rolled with +{data['rules']['shrine_luck_bonus']} bonus Luck.</li>"
        f"<li><strong>Open chests smartly:</strong> Each map holds {data['rules']['chest_count']} chests (first costs {data['rules']['chest_base_cost']} Gold, scaling {data['rules']['chest_cost_mult']}x per buy). Cursed chests guarantee Epic or Legendary loot but wake {data['rules']['cursed_elites']} elites.</li>"
        f"<li><strong>Beat the 10:00 Boss:</strong> Step into its portal with <code>E</code> to heal to 100% HP and carry your entire build into Frostlands and Forgotten Crypt.</li>"
        f"</ol></div>"
        f'<div class="ds-card"><h3>Controls &amp; Save Boundaries</h3>'
        f"<ul>"
        f"<li><strong>Desktop:</strong> WASD / Arrows move, Space / Shift dash, Mouse or 1–3 pick cards, E opens chests/portals, M toggles map, Esc / P pauses.</li>"
        f"<li><strong>Mobile &amp; Gamepad:</strong> Landscape orientation recommended; drag anywhere to move, tap DASH, and tap upgrade cards. Left stick + A button on gamepads.</li>"
        f"<li><strong>Local Browser Saves:</strong> Silver, unlocked heroes, weapons, items, and permanent upgrades save locally inside your browser profile under GameDistribution's origin; clearing site data or switching browsers resets progress.</li>"
        f"<li><strong>Separate From Steam Title:</strong> Looking for Pinocchio and Dream Eggs? That is BINGOBELL's paid Steam game <em>Dark Fairy Tale: Dreamland Survivors</em>, unrelated to Zadzi's browser roguelike covered here.</li>"
        f"</ul></div>"
        f"</div>"
        f"</section>"
        f'<section id="latest-updates">'
        f"<h2>Latest Guide Updates</h2>"
        f'<div class="ds-updates-list">{updates_html}</div>'
        f"</section>"
        f"{faq_section(hub_faqs)}"
        f"</main>"
    )

    ld_game = {
        "@context": "https://schema.org",
        "@type": "VideoGame",
        "name": "Dreamland Survivors",
        "author": {"@type": "Organization", "name": data["meta"]["creator"]},
        "publisher": {"@type": "Organization", "name": data["meta"]["publisher"]},
        "genre": ["Roguelike", "Survivors-like", "Action", "Pixel Art"],
        "gamePlatform": "Web browser",
        "operatingSystem": "Any",
        "datePublished": data["meta"]["published_date"],
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "url": f"{SITE}{BASE}",
    }
    html = render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="hub",
        is_hub=True,
        with_tools=True,
        extra_ld=[ld_game],
    )
    return html, [(q, a) for q, a, *_ in hub_faqs]


def build_weapons_page(data: dict, m: dict):
    rel_url = f"{BASE}weapons-evolutions/"
    title = "Dreamland Survivors Weapons, Evolutions & Perks Tier List"
    desc = (
        f"All {m['weapons_count']} Dreamland Survivors weapons ranked S to B with v{m['version']} base damage, "
        f"cooldowns, Lv.25 evolutions, {m['perks_count']} exclusive perks, and Silver unlock costs."
    )

    tiers = {"S": [], "A": [], "B": []}
    for w in data["weapons"]:
        tiers.setdefault(w["tier"], []).append(w)

    tier_rows = []
    for t_key in ("S", "A", "B"):
        chips = "".join(
            f'<a class="tier-chip" href="#weapon-{esc(w["id"])}">'
            f'<img src="{esc(w["icon_path"])}" width="28" height="28" alt="" loading="eager">'
            f'<span>{esc(w["name"])}</span></a>'
            for w in tiers[t_key]
        )
        tier_rows.append(
            f'<div class="tier-row"><div class="tier-label tier-label--{t_key}">{t_key}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )

    roles = sorted({w["role"] for w in data["weapons"]})
    role_opts = "".join(f'<option value="{esc(r)}">{esc(r)}</option>' for r in roles)

    table_rows = []
    for idx, w in enumerate(data["weapons"]):
        unlock_cat = "free" if w["cost"] == 0 else "silver"
        unlock_lbl = "Free" if w["cost"] == 0 else f"{w['cost']} Silver"
        perks_html = "<br>".join(
            f'<strong>{esc(p["name"])}:</strong> {esc(p["desc"])}'
            for p in w["perks"]
        )
        base = w["base"]
        stats_txt = (
            f'Dmg {base["damage"]} &middot; CD {base["cooldown"]}s &middot; '
            f'Amt {base["amount"]}'
            + (f' &middot; Pierce {base["pierce"]}' if base.get("pierce") else "")
        )
        table_rows.append(
            f'<tr id="weapon-{esc(w["id"])}" data-slug="{esc(w["id"])}" data-order="{idx}" '
            f'data-tier="{esc(w["tier"])}" data-unlock="{unlock_cat}" data-role="{esc(w["role"])}" '
            f'data-damage="{base["damage"]}" data-cooldown="{base["cooldown"]}" data-cost="{w["cost"]}">'
            f'<td><div class="ds-entity-cell">{sprite_slot(w["icon_path"])}'
            f'<div><strong>{esc(w["name"])}</strong>'
            f'<span class="ds-entity-sub">{esc(w["role"])} &middot; {esc(unlock_lbl)}</span></div></div></td>'
            f'<td>{tier_badge(w["tier"])}</td>'
            f'<td><strong>{esc(w["evo_name"])}</strong><br><span class="ds-entity-sub">{esc(w["evo_desc"])}</span></td>'
            f'<td>{stats_txt}<br><span class="ds-entity-sub">{esc(w["why"])}</span></td>'
            f'<td>{perks_html}</td>'
            f"</tr>"
        )

    gen_cards = "".join(
        f'<div class="ds-card"><h3>{esc(gp["name"])}</h3><p>{esc(gp["desc"])}</p></div>'
        for gp in data["generic_perks"]
    )

    faqs = [
        (
            "Do Dreamland Survivors weapons require a matching tome to evolve?",
            f"No. Every weapon evolves automatically upon hitting Level {data['rules']['weapon_max_level']}, regardless of which 4 tomes you carry. High Luck and XP Gain simply help you reach Level {data['rules']['weapon_max_level']} with stronger rarity-scaled stat rolls.",
        ),
        (
            "When do weapon perk choices appear?",
            f"Weapon perk prompts appear at Levels {', '.join(str(x) for x in data['rules']['weapon_perk_levels'])}. Each prompt offers 2 choices drawn from that weapon's 3 signature perks and the {m['generic_perks_count']} generic perks (Honed, Tempo, Reach, Twin), guaranteeing at least one weapon-specific perk while any remain.",
        ),
        (
            "What is the fastest attack speed / cooldown cap for weapons?",
            f"A weapon can never fire faster than {int(data['rules']['weapon_cooldown_floor'] * 100)}% of its base cooldown ({data['rules']['weapon_cooldown_floor']}x cooldown floor). Once Haste and weapon upgrades approach that cap, shift extra picks into Damage, Crit, Area, or Projectiles.",
        ),
    ]

    shop_fig = img_figure(
        f"/assets/{GAME}/frames/weapons-unlock-shop.webp",
        "Dreamland Survivors in-game Weapons Silver unlock shop grid displaying weapon icons and Silver costs",
    )

    body = (
        f'<main id="main" class="ds-main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="ds-page-head">'
        f"<h1>Dreamland Survivors Weapons, Evolutions &amp; Perks</h1>"
        f'<p class="ds-byline"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span>'
        f'<span class="ds-pill">Client v{esc(m["version"])}</span>'
        f'<span class="ds-pill ds-pill--gold">Data-Backed Tier Rankings</span></p>'
        f'<p class="ds-lead">Complete v{esc(m["version"])} database for all {m["weapons_count"]} weapons ({m["free_weapons_count"]} free starters + {m["weapons_count"] - m["free_weapons_count"]} Silver unlocks totaling {m["weapon_silver"]:,} Silver). Ranked for multi-stage clears through Forgotten Crypt ({m["boss_crypt_hp"]:,} HP Void Lord).</p>'
        f"</div>"
        f'<section id="tier-list">'
        f"<h2>Weapon Tier List (Click Any Icon to Jump to Full Stats)</h2>"
        f'<p>Client v{esc(m["version"])} &middot; Data-backed rankings weighted for multi-stage Boss DPS, horde control, and Lv.25 evolution payoff.</p>'
        f'<div class="tier-grid">{"".join(tier_rows)}</div>'
        f"</section>"
        f'<nav class="ds-toc" aria-label="Page sections">'
        f'<a href="#weapons-db">All {m["weapons_count"]} Weapons Table</a>'
        f'<a href="#generic-perks">Generic Perks &amp; Scaling</a>'
        f'<a href="#unlock-order">Best Weapon Unlock Order</a>'
        f'<a href="#faq">FAQ</a>'
        f"</nav>"
        f'<section id="weapons-db" data-ds-table="weapons">'
        f"<h2>All {m['weapons_count']} Weapons, Lv.25 Evolutions &amp; {m['perks_count']} Exclusive Perks</h2>"
        f'<div class="ds-filter-bar">'
        f'<div class="filter-field"><label for="w-search">Search weapon, evolution, or perk</label><input id="w-search" type="search" data-filter-search placeholder="e.g. Tempest, Plague, stun, crit"></div>'
        f'<div class="filter-field"><label for="w-tier">Tier</label><select id="w-tier" data-filter-key="tier"><option value="all">All Tiers ({m["weapons_count"]})</option><option value="S">S Tier ({len(tiers["S"])})</option><option value="A">A Tier ({len(tiers["A"])})</option><option value="B">B Tier ({len(tiers["B"])})</option></select></div>'
        f'<div class="filter-field"><label for="w-unlock">Unlock Type</label><select id="w-unlock" data-filter-key="unlock"><option value="all">All Weapons</option><option value="free">Free Starters ({m["free_weapons_count"]})</option><option value="silver">Silver Unlocks ({m["weapons_count"] - m["free_weapons_count"]})</option></select></div>'
        f'<div class="filter-field"><label for="w-role">Role</label><select id="w-role" data-filter-key="role"><option value="all">All Roles</option>{role_opts}</select></div>'
        f'<div class="filter-field"><label for="w-sort">Sort By</label><select id="w-sort" data-filter-sort><option value="default">In-Game Shop Order</option><option value="damage:desc">Base Damage (High &rarr; Low)</option><option value="cooldown:asc">Base Cooldown (Fast &rarr; Slow)</option><option value="cost:asc">Silver Cost (Low &rarr; High)</option></select></div>'
        f'<div class="filter-field"><label>&nbsp;</label><button type="button" class="ds-btn" data-filter-reset>Reset</button></div>'
        f"</div>"
        f'<div class="ds-filter-status"><span data-filter-count aria-live="polite">Showing {m["weapons_count"]} of {m["weapons_count"]} entries</span></div>'
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Weapon</th><th>Tier</th><th>Lv.25 Evolution</th><th>Base Stats &amp; Role</th><th>Signature Perks (Lv.5/10/15/20)</th></tr></thead>"
        f'<tbody>{"".join(table_rows)}<tr class="ds-empty-row" hidden><td colspan="5">No weapons match your current filter. Click Reset to view all {m["weapons_count"]} weapons.</td></tr></tbody>'
        f"</table></div>"
        f"</section>"
        f'<section id="generic-perks">'
        f"<h2>{m['generic_perks_count']} Generic Perks &amp; Level-Up Card Scaling Rules</h2>"
        f'<div class="ds-answer-box">'
        f'<p><strong>Late-Run Damage Growth:</strong> Every weapon <code>+damage</code> upgrade line scales by <code>1 + 0.10 &times; (weaponLevel - 1)</code>—meaning a damage pick at Lv.15 adds <strong>2.4x</strong> as much damage as a Lv.1 pick.</p>'
        f'<p><strong>Stat Lines Per Card:</strong> Common cards always roll 1 stat line, Rare/Epic roll 1–2 lines, and Legendary rolls 2–3 lines (Luck adds up to +40% chance for the higher line count; the Legendary item <a href="{BASE}items-tomes/?item=masters_codex#items-db">Master&#39;s Codex</a> raises the ceiling to 4 lines).</p>'
        f"</div>"
        f'<div class="ds-card-grid">{gen_cards}</div>'
        f"</section>"
        f'<section id="unlock-order">'
        f"<h2>Recommended Silver Weapon Unlock Order</h2>"
        f"{shop_fig}"
        f'<div class="ds-card-grid ds-card-grid--2">'
        f'<div class="ds-card"><h3>First 3 Weapons to Buy (850 Silver Total)</h3>'
        f"<ol>"
        f"<li><strong>Throwing Knives (250 Silver):</strong> Cheap, fast scaling, and Fan of Knives handles both single-target bosses and surrounding swarms.</li>"
        f"<li><strong>Plague Flask (300 Silver):</strong> Unlocking Corrosive (+20% damage taken by poisoned foes) boosts your entire 4-weapon loadout.</li>"
        f"<li><strong>Lightning (300 Silver):</strong> Highest impact AoE chain carry; alternatively unlock <a href=\"{BASE}heroes-builds/#hero-mage\">Mage (450 Silver)</a> to start with Lightning immediately while bypassing the weapon shop lock.</li>"
        f"</ol></div>"
        f'<div class="ds-card"><h3>Mid &amp; Elemental Synergy Unlocks</h3>'
        f"<ol>"
        f"<li><strong>Shotgun (250 Silver):</strong> Best burst cone for killing elite packs spawned by Cursed Chests.</li>"
        f"<li><strong>Frost Amulet + Fire Amulet (350 Silver each):</strong> Core engine for Frostbite Rune, Kindling, and <a href=\"{BASE}items-tomes/?item=thermal_shock#items-db\">Thermal Shock</a> blast builds.</li>"
        f"<li><strong>Wisps (300 Silver) &amp; Mines (400 Silver):</strong> Strong autonomous seekers and high-area traps once Area/Haste meta upgrades are leveled.</li>"
        f"</ol></div>"
        f"</div>"
        f"</section>"
        f"{faq_section(faqs)}"
        f'<section class="related-tasks"></section>'
        f"</main>"
    )
    html = render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="database",
        with_tools=True,
        og_image=f"/assets/{GAME}/frames/weapons-unlock-shop.webp",
    )
    return html, faqs


def build_heroes_builds_page(data: dict, m: dict):
    rel_url = f"{BASE}heroes-builds/"
    title = "Dreamland Survivors Best Heroes & Builds (4-Slot Guide)"
    desc = (
        f"All {m['heroes_count']} Dreamland Survivors heroes ranked with Lv.1 HP/speed and uncapped per-level passives, "
        f"{m['builds_count']} formula-checked editorial builds, and a 4-weapon loadout validator."
    )
    weapons_by_id = {w["id"]: w for w in data["weapons"]}
    tomes_by_id = {t["id"]: t for t in data["tomes"]}
    items_by_id = {it["id"]: it for it in data["items"]}
    heroes_by_id = {c["id"]: c for c in data["characters"]}

    hero_rows = []
    for c in data["characters"]:
        cost_lbl = "Free" if c["cost"] == 0 else f"{c['cost']} Silver"
        hero_rows.append(
            f'<tr id="hero-{esc(c["id"])}">'
            f'<td><div class="ds-entity-cell">{sprite_slot(c["sprite_path"], large=True)}'
            f'<div><strong>{esc(c["name"])}</strong><span class="ds-entity-sub">{esc(cost_lbl)} &middot; {esc(c["playstyle"])}</span></div></div></td>'
            f'<td>{tier_badge(c["tier"])}</td>'
            f'<td><a class="ds-loadout-chip" href="{BASE}weapons-evolutions/?weapon={esc(c["starting_weapon"])}#weapon-{esc(c["starting_weapon"])}">'
            f'<img src="{esc(c["weapon_icon"])}" width="24" height="24" alt="" loading="lazy">'
            f'<span>{esc(c["starting_weapon_name"])}</span></a></td>'
            f'<td><strong>{c["base_hp"]} HP &middot; {esc(c["base_speed"])}</strong><span class="ds-entity-sub">{esc(" · ".join(c["base_bonuses"]))}</span></td>'
            f'<td><strong>{esc(" · ".join(c["per_level"]))}</strong></td>'
            f'<td>{esc(c["summary"])}</td>'
            f"</tr>"
        )

    build_cards = []
    for b in data["builds"]:
        h = heroes_by_id[b["hero"]]
        core_cost = h["cost"] + sum(weapons_by_id[wid]["cost"] for wid in b["weapons"] if wid != h["starting_weapon"])
        opt_item_cost = sum(items_by_id[iid]["cost"] for iid in b["priority_items"])
        cost_summary = f"Core unlock: {core_cost:,} Silver (Hero + non-starting weapons)"
        if opt_item_cost > 0:
            cost_summary += f" · Optional listed shop items: +{opt_item_cost:,} Silver"
        else:
            cost_summary += " · Listed shop item cost: 0 Silver"
        w_chips = "".join(
            f'<a class="ds-loadout-chip" href="{BASE}weapons-evolutions/?weapon={esc(wid)}#weapon-{esc(wid)}">'
            f'<img src="{esc(weapons_by_id[wid]["icon_path"])}" width="24" height="24" alt="" loading="lazy">'
            f'<span>{esc(weapons_by_id[wid]["name"])}</span></a>'
            for wid in b["weapons"]
        )
        t_chips = "".join(
            f'<a class="ds-loadout-chip" href="{BASE}items-tomes/#tome-{esc(tid)}">'
            f'<img src="{esc(tomes_by_id[tid]["icon_path"])}" width="24" height="24" alt="" loading="lazy">'
            f'<span>{esc(tomes_by_id[tid]["name"])}</span></a>'
            for tid in b["tomes"]
        )
        it_chips = "".join(
            f'<a class="ds-loadout-chip" href="{BASE}items-tomes/?item={esc(iid)}#item-{esc(iid)}">'
            f'<img src="{esc(items_by_id[iid]["icon_path"])}" width="24" height="24" alt="" loading="lazy">'
            f'<span>{esc(items_by_id[iid]["name"])}'
            + (f' ({items_by_id[iid]["cost"]} Silver)' if items_by_id[iid]["cost"] > 0 else (' (Achievement)' if items_by_id[iid].get("unlock_type") == "achievement" else ''))
            + '</span></a>'
            for iid in b["priority_items"]
        )
        phases_li = "".join(f"<li>{esc(p)}</li>" for p in b["phases"])
        build_cards.append(
            f'<div class="ds-card" id="build-{esc(b["id"])}">'
            f'<div class="ds-build-head">{sprite_slot(h["sprite_path"], large=True)}'
            f'<div><span class="ds-pill ds-pill--gold">{esc(b["goal"])}</span>'
            f'<h3>{esc(b["name"])}</h3></div></div>'
            f'<p>{esc(b["summary"])}</p>'
            f'<p class="ds-entity-sub"><strong>Unlock Budget:</strong> {esc(cost_summary)}</p>'
            f'<p><strong>4 Weapons:</strong></p><div class="ds-loadout-strip">{w_chips}</div>'
            f'<p><strong>4 Tomes:</strong></p><div class="ds-loadout-strip">{t_chips}</div>'
            f'<p><strong>Key Chest Items:</strong></p><div class="ds-loadout-strip">{it_chips}</div>'
            f'<ol>{phases_li}</ol>'
            f'<p style="margin-top:10px;"><a class="ds-play-mini-btn" href="{BASE}heroes-builds/?preset={esc(b["id"])}#ds-build-validator">Load in 4-Slot Builder &rarr;</a></p>'
            f'</div>'
        )

    # Interactive 4-Weapon + 4-Tome validator options & JSON payload
    hero_opts = "".join(f'<option value="{esc(c["id"])}">{esc(c["name"])} ({esc(c["starting_weapon_name"])})</option>' for c in data["characters"])
    weapon_opts = "".join(f'<option value="{esc(w["id"])}">{esc(w["name"])} [{esc(w["tier"])}]</option>' for w in data["weapons"])
    tome_opts = "".join(f'<option value="{esc(t["id"])}">{esc(t["name"])}</option>' for t in data["tomes"])
    preset_btns = "".join(
        f'<button type="button" class="ds-play-mini-btn" data-bv-preset="{esc(b["id"])}">{esc(b["name"])}</button>'
        for b in data["builds"]
    )
    bv_payload = {
        "heroes": {
            c["id"]: {
                "name": c["name"],
                "cost": c["cost"],
                "starting_weapon": c["starting_weapon"],
                "per_level": " · ".join(c["per_level"]),
            }
            for c in data["characters"]
        },
        "weapons": {
            w["id"]: {"name": w["name"], "tier": w["tier"], "cost": w["cost"], "evo": w["evo_name"]}
            for w in data["weapons"]
        },
        "tomes": {t["id"]: {"name": t["name"]} for t in data["tomes"]},
        "presets": {
            b["id"]: {"hero": b["hero"], "weapons": b["weapons"], "tomes": b["tomes"]}
            for b in data["builds"]
        },
    }

    faqs = [
        (
            "Which hero is best for beating Forgotten Crypt in Dreamland Survivors?",
            f"Mage (450 Silver) and Bomber (550 Silver) scale hardest into Forgotten Crypt's {m['boss_crypt_hp']:,} HP Void Lord. Mage's uncapped +2% XP Gain per level finishes Lv.25 weapon evolutions fastest, while Bomber's +1.5 Luck per level feeds Epic and Legendary offers; Guardian (250 Silver) is the safest tank thanks to +0.25 Armor per level.",
        ),
        (
            "Can a hero use their starting weapon before I unlock it in the shop?",
            "Yes. Every hero always starts a run equipped with their signature weapon even if you have not yet bought that weapon in the Silver Weapons tab. For example, unlocking Mage (450 Silver) lets you play with Lightning right away without paying Lightning's 300 Silver shop cost.",
        ),
        (
            "How many weapon and tome slots can a single build hold?",
            f"Every run has {data['rules']['weapon_max_slots']} unique weapon slots and {data['rules']['tome_max_slots']} unique tome slots. Once all 4 slots are filled, level-up cards only offer upgrades for the weapons and tomes you already carry.",
        ),
    ]

    menu_fig = img_figure(
        f"/assets/{GAME}/frames/hero-select-menu.webp",
        "Dreamland Survivors main menu hero selection screen showing playable pixel heroes and starting weapons",
    )
    combat_fig = img_figure(
        f"/assets/{GAME}/frames/dreamland-plains-combat.webp",
        "Dreamland Survivors live combat in Dreamland Plains with auto-firing sword swings, slimes, and blue XP gems",
    )

    w_defaults = ["lightning", "plague", "knives", "aura"]
    t_defaults = ["haste", "might", "precision", "quantity"]

    def make_select(sel_id, label, opts_html, default_val):
        marked = opts_html.replace(f'value="{default_val}"', f'value="{default_val}" selected', 1)
        return f'<div class="filter-field"><label for="{sel_id}">{label}</label><select id="{sel_id}">{marked}</select></div>'

    body = (
        f'<main id="main" class="ds-main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="ds-page-head">'
        f"<h1>Dreamland Survivors Best Heroes &amp; Builds</h1>"
        f'<p class="ds-byline"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span>'
        f'<span class="ds-pill">Client v{esc(m["version"])}</span>'
        f'<span class="ds-pill ds-pill--gold">{m["heroes_count"]} Heroes &middot; {m["builds_count"]} Builds</span></p>'
        f'<p class="ds-lead">Every hero starts with a bound signature weapon, 1–2 starting stat modifiers (Ranger begins with +8% Crit Chance only), and an <strong>uncapped per-level passive</strong> that scales for the entire run. Compare all {m["heroes_count"]} heroes ({m["char_silver"]:,} Silver to unlock all {m["heroes_count"] - m["free_heroes_count"]} locked characters), review {m["builds_count"]} editorial 4-weapon + 4-tome setups, or validate custom loadouts below.</p>'
        f"</div>"
        f'<nav class="ds-toc" aria-label="Page sections">'
        f'<a href="#heroes-table">All {m["heroes_count"]} Heroes</a>'
        f'<a href="#best-builds">{m["builds_count"]} Top Builds</a>'
        f'<a href="#ds-build-validator">4-Slot Loadout Builder</a>'
        f'<a href="#faq">FAQ</a>'
        f"</nav>"
        f'<section id="heroes-table">'
        f"<h2>All {m['heroes_count']} Playable Heroes &amp; Uncapped Per-Level Passives</h2>"
        f'<p>Client v{esc(m["version"])} &middot; Base HP and Move Speed reflect <strong>Lv.1 with 0 Silver upgrades</strong> (baseline 100 HP / 92 px/s; Rogue&#39;s +10% Move Speed soft-caps from 101.2 to 101.0 px/s). Tier placements are editorial rankings derived from per-level scaling against multi-map boss HP.</p>'
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Hero</th><th>Tier</th><th>Starting Weapon</th><th>Lv.1 Stats &amp; Modifiers</th><th>Per-Level Bonus</th><th>Why Pick</th></tr></thead>"
        f'<tbody>{"".join(hero_rows)}</tbody>'
        f"</table></div>"
        f"{menu_fig}"
        f"</section>"
        f'<section id="best-builds">'
        f"<h2>{m['builds_count']} Best Dreamland Survivors Builds (Plains to Forgotten Crypt)</h2>"
        f'<div class="ds-card-grid ds-card-grid--2">{"".join(build_cards)}</div>'
        f"{combat_fig}"
        f"</section>"
        f'<section id="ds-build-validator" class="ds-tool-box">'
        f"<h2>Interactive 4-Weapon + 4-Tome Build Validator</h2>"
        f'<p>Pick a hero, 4 unique weapons, and 4 unique tomes to compute exact Silver unlock cost (automatically skipping your hero&#39;s free starting weapon), Lv.25 evolutions, and multi-stage readiness.</p>'
        f'<div class="ds-play-bar-actions" style="margin-bottom:12px;"><span>Load preset:</span>{preset_btns}</div>'
        f'<div class="ds-tool-grid">'
        f'{make_select("bv-hero", "Hero", hero_opts, "mage")}'
        f'{make_select("bv-w1", "Weapon Slot 1", weapon_opts, w_defaults[0])}'
        f'{make_select("bv-w2", "Weapon Slot 2", weapon_opts, w_defaults[1])}'
        f'{make_select("bv-w3", "Weapon Slot 3", weapon_opts, w_defaults[2])}'
        f'{make_select("bv-w4", "Weapon Slot 4", weapon_opts, w_defaults[3])}'
        f'{make_select("bv-t1", "Tome Slot 1", tome_opts, t_defaults[0])}'
        f'{make_select("bv-t2", "Tome Slot 2", tome_opts, t_defaults[1])}'
        f'{make_select("bv-t3", "Tome Slot 3", tome_opts, t_defaults[2])}'
        f'{make_select("bv-t4", "Tome Slot 4", tome_opts, t_defaults[3])}'
        f"</div>"
        f'<div class="ds-tool-output">'
        f'<div class="ds-stat-row">'
        f'<div class="ds-stat-tile"><span>Build Verdict</span><strong id="bv-out-rating">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Shop Unlock Cost</span><strong id="bv-out-silver">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Hero Scaling</span><strong id="bv-out-hero">-</strong></div>'
        f"</div>"
        f'<p style="margin:12px 0 0;"><strong>Lv.25 Evolutions:</strong> <span id="bv-out-evos">-</span></p>'
        f'<p id="bv-out-warn" class="ds-warn-msg" role="alert" hidden></p>'
        f"</div>"
        f'<script type="application/json" id="ds-build-data">{safe_json_ld(bv_payload)}</script>'
        f"</section>"
        f"{faq_section(faqs)}"
        f'<section class="related-tasks"></section>'
        f"</main>"
    )

    ld_app = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "Dreamland Survivors 4-Slot Build Validator",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "url": f"{SITE}{rel_url}#ds-build-validator",
    }
    html = render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="build",
        with_tools=True,
        og_image=f"/assets/{GAME}/frames/hero-select-menu.webp",
        extra_ld=[ld_app],
    )
    return html, faqs


def build_items_tomes_page(data: dict, m: dict):
    rel_url = f"{BASE}items-tomes/"
    title = "Dreamland Survivors Items, Tomes, Shrines & Luck Guide"
    desc = (
        f"Complete Dreamland Survivors v{m['version']} database: all {m['items_count']} items, {m['tomes_count']} tomes "
        f"with exact 0.8x rarity math, {m['shrines_count']} Dream Altar blessings, and Luck softcap calculator."
    )

    cats = sorted({it["category"] for it in data["items"]})
    cat_opts = "".join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in cats)
    rar_rank = {"common": 1, "rare": 2, "epic": 3, "legendary": 4}

    item_rows = []
    for idx, it in enumerate(data["items"]):
        unlock_cat = it.get("unlock_type") or ("free" if it["cost"] == 0 else "silver")
        unlock_lbl = it.get("unlock_text") or ("Default Pool" if it["cost"] == 0 else f"{it['cost']} Silver")
        stack_note = f"Max {it['max_stack']} stacks" if it.get("max_stack") else "Stacks unlimited"
        stack2_html = f'<br><span class="ds-entity-sub">At 2 stacks: {esc(it["stack2"])}</span>' if it.get("stack2") else ""
        item_rows.append(
            f'<tr id="item-{esc(it["id"])}" data-slug="{esc(it["id"])}" data-order="{idx}" '
            f'data-rarity="{esc(it["rarity"])}" data-rarity-rank="{rar_rank[it["rarity"]]}" '
            f'data-cat="{esc(it["category"])}" data-unlock="{esc(unlock_cat)}" data-cost="{it["cost"]}">'
            f'<td><div class="ds-entity-cell">{sprite_slot(it["icon_path"])}'
            f'<div><strong>{esc(it["name"])}</strong><span class="ds-entity-sub">{esc(unlock_lbl)} &middot; {esc(stack_note)}</span></div></div></td>'
            f'<td>{rar_badge(it["rarity"])}</td>'
            f'<td>{esc(it["category"])}</td>'
            f'<td>{esc(it["effect"])}{stack2_html}</td>'
            f"</tr>"
        )

    tome_rows = []
    for tm in data["tomes"]:
        cap_note = f"Max Lv.{tm['max_level']}" + (f" (weight {tm['weight']})" if tm["weight"] < 1 else "")
        fixed_note = "Fixed per rarity (no 0.8x)" if tm["fixed_values"] else "0.8x rarity-scaled"
        tome_rows.append(
            f'<tr id="tome-{esc(tm["id"])}">'
            f'<td><div class="ds-entity-cell">{sprite_slot(tm["icon_path"])}'
            f'<div><strong>{esc(tm["name"])}</strong><span class="ds-entity-sub">{esc(cap_note)} &middot; {esc(fixed_note)}</span></div></div></td>'
            f'<td>{esc(tm["common"])}</td>'
            f'<td>{esc(tm["rare"])}</td>'
            f'<td>{esc(tm["epic"])}</td>'
            f'<td>{esc(tm["legendary"])}</td>'
            f"</tr>"
        )

    shrine_rows = "".join(
        f"<tr><td><strong>{esc(s['stat'])}</strong></td><td>{esc(s['common'])}</td>"
        f"<td>{esc(s['rare'])}</td><td>{esc(s['epic'])}</td><td>{esc(s['legendary'])}</td></tr>"
        for s in data["shrine_blessings"]
    )

    faqs = [
        (
            "How does the Luck soft cap work in Dreamland Survivors?",
            f"Luck feeds rarity rolls through the soft-cap formula Effective Luck = L / (1 + L / {data['rules']['luck_softcap']}). That means 100 Luck acts like 50 effective Luck, 200 acts like 66.7, and 300 acts like 75—always improving Epic and Legendary odds without ever reaching 100%.",
        ),
        (
            "What are Cursed Chest odds compared to normal Gold Chests?",
            f"Each map spawns {data['rules']['chest_count']} chests with a {int(data['rules']['cursed_chance'] * 100)}% chance to be Cursed (waking {data['rules']['cursed_elites']} elites). Normal chests start at 100/55/18/5 rarity weights (Common/Rare/Epic/Legendary), whereas Cursed Chests roll 0/0/70/30 initial weights—70% Epic / 30% Legendary at 0 Luck, shifting to 64.7% Epic / 35.3% Legendary at 100 Luck. If no eligible unlocked Epic or Legendary item remains in your pool, the client's chestItem(true) logic falls back to the remaining eligible pool (which can return a Common item).",
        ),
        (
            "Why do Tome of Plenty and Tome of Fortune scale differently from other tomes?",
            f"Most tomes multiply their base value by rarity multipliers (1.0x / 1.75x / 2.75x / 4.4x) and the global {data['rules']['rarity_power']}x power factor. Tome of Plenty is capped at Level 3 with fixed projectile bonuses (+1/+1/+1/+2), and Tome of Fortune uses fixed Luck values (+4/+5/+6/+8) so high rarity cannot endlessly snowball itself.",
        ),
    ]

    shop_fig = img_figure(
        f"/assets/{GAME}/frames/items-unlock-shop.webp",
        "Dreamland Survivors in-game Items unlock shop showing Common, Rare, Epic, and Legendary item cards",
    )
    cards_fig = img_figure(
        f"/assets/{GAME}/frames/level-up-cards-ui.webp",
        "Dreamland Survivors level-up 3-card upgrade screen with Reroll and Banish controls underneath",
    )

    body = (
        f'<main id="main" class="ds-main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="ds-page-head">'
        f"<h1>Dreamland Survivors Items, Tomes, Shrines &amp; Luck</h1>"
        f'<p class="ds-byline"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span>'
        f'<span class="ds-pill">Client v{esc(m["version"])}</span>'
        f'<span class="ds-pill ds-pill--gold">{m["items_count"]} Items &middot; {m["tomes_count"]} Tomes</span></p>'
        f'<p class="ds-lead">Verified v{esc(m["version"])} reference covering all {m["items_count"]} chest items ({m["items_common"]} Common, {m["items_rare"]} Rare, {m["items_epic"]} Epic, {m["items_legendary"]} Legendary — {m["items_free"]} default pool, {m["items_silver_count"]} Silver shop unlocks totaling {m["item_silver"]:,} Silver, and {m["items_ach_count"]} achievement unlocks), all {m["tomes_count"]} tomes, {m["shrines_count"]} Dream Altar blessings, and the real-time Luck soft-cap calculator.</p>'
        f"</div>"
        f'<nav class="ds-toc" aria-label="Page sections">'
        f'<a href="#items-db">All {m["items_count"]} Items</a>'
        f'<a href="#tomes">All {m["tomes_count"]} Tomes</a>'
        f'<a href="#luck-calculator">Luck &amp; Chest Calculator</a>'
        f'<a href="#shrines">{m["shrines_count"]} Dream Altar Blessings</a>'
        f'<a href="#faq">FAQ</a>'
        f"</nav>"
        f'<section id="items-db" data-ds-table="items">'
        f"<h2>All {m['items_count']} Items Database (Chests, Silver &amp; Achievements)</h2>"
        f'<div class="ds-filter-bar">'
        f'<div class="filter-field"><label for="it-search">Search item or effect</label><input id="it-search" type="search" data-filter-search placeholder="e.g. Thermal Shock, burn, revive, crit"></div>'
        f'<div class="filter-field"><label for="it-rar">Rarity</label><select id="it-rar" data-filter-key="rarity"><option value="all">All Rarities ({m["items_count"]})</option><option value="common">Common ({m["items_common"]})</option><option value="rare">Rare ({m["items_rare"]})</option><option value="epic">Epic ({m["items_epic"]})</option><option value="legendary">Legendary ({m["items_legendary"]})</option></select></div>'
        f'<div class="filter-field"><label for="it-cat">Category</label><select id="it-cat" data-filter-key="cat"><option value="all">All Categories</option>{cat_opts}</select></div>'
        f'<div class="filter-field"><label for="it-unlock">Unlock Source</label><select id="it-unlock" data-filter-key="unlock"><option value="all">All Items ({m["items_count"]})</option><option value="free">Default Pool ({m["items_free"]})</option><option value="silver">Silver Shop ({m["items_silver_count"]})</option><option value="achievement">Achievement Unlock ({m["items_ach_count"]})</option></select></div>'
        f'<div class="filter-field"><label for="it-sort">Sort By</label><select id="it-sort" data-filter-sort><option value="default">In-Game Order</option><option value="rarity-rank:desc">Rarity (Legendary &rarr; Common)</option><option value="cost:desc">Silver Cost (High &rarr; Low)</option></select></div>'
        f'<div class="filter-field"><label>&nbsp;</label><button type="button" class="ds-btn" data-filter-reset>Reset</button></div>'
        f"</div>"
        f'<div class="ds-filter-status"><span data-filter-count aria-live="polite">Showing {m["items_count"]} of {m["items_count"]} entries</span></div>'
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Item</th><th>Rarity</th><th>Category</th><th>Exact 1-Stack &amp; Stacking Effect</th></tr></thead>"
        f'<tbody>{"".join(item_rows)}<tr class="ds-empty-row" hidden><td colspan="4">No items match your filter. Click Reset to view all {m["items_count"]} items.</td></tr></tbody>'
        f"</table></div>"
        f"{shop_fig}"
        f"</section>"
        f'<section id="tomes">'
        f"<h2>All {m['tomes_count']} Tomes (Exact Common to Legendary Values)</h2>"
        f'<p>You can carry up to {data["rules"]["tome_max_slots"]} tomes per run. Values below follow the client&#39;s <code>RarityData.POWER = {data["rules"]["rarity_power"]}</code> scaling and match the in-game rounded UI readout; internally the engine applies full floating-point values (for example, Tome of Might adds 6.4% / 11.2% / 17.6% / 28.16% internally).</p>'
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Tome</th><th>Common (1.0x)</th><th>Rare (1.75x)</th><th>Epic (2.75x)</th><th>Legendary (4.4x)</th></tr></thead>"
        f'<tbody>{"".join(tome_rows)}</tbody>'
        f"</table></div>"
        f"{cards_fig}"
        f"</section>"
        f'<section id="luck-calculator" class="ds-tool-box">'
        f"<h2>Luck Soft-Cap ({data['rules']['luck_softcap']}) &amp; Chest Rarity Calculator</h2>"
        f'<p>Enter your current Luck stat (clamped to 0–1,000) to compute initial rarity roll weights using <code>Effective Luck = L / (1 + L / {data["rules"]["luck_softcap"]})</code> and <code>base &times; (1 + L_eff &times; coeff)</code>. For chests, actual drops also depend on eligible unlocked items not yet at max stack—if no Epic/Legendary item is eligible in a Cursed Chest, the client falls back to remaining eligible items.</p>'
        f'<div class="ds-tool-grid">'
        f'<div class="filter-field"><label for="lc-luck">Current Luck Stat (0–1000)</label><input id="lc-luck" type="number" min="0" max="1000" step="5" value="25"></div>'
        f'<div class="filter-field"><label for="lc-source">Roll Source</label><select id="lc-source">'
        f'<option value="levelup">Level-Up Card Offer</option>'
        f'<option value="shrine">Dream Altar Blessing (+25 Bonus Luck)</option>'
        f'<option value="chest">Normal Gold Chest (100/55/18/5)</option>'
        f'<option value="cursed">Cursed Chest (0/0/70/30 + 5 Elites)</option>'
        f"</select></div>"
        f"</div>"
        f'<div class="ds-tool-output">'
        f'<div class="ds-stat-row">'
        f'<div class="ds-stat-tile"><span>Effective Luck</span><strong id="lc-eff">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Common Odds</span><strong id="lc-c">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Rare Odds</span><strong id="lc-r">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Epic Odds</span><strong id="lc-e">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Legendary Odds</span><strong id="lc-l">-</strong></div>'
        f"</div></div>"
        f"</section>"
        f'<section id="shrines">'
        f"<h2>{m['shrines_count']} Dream Altar Blessings (+{data['rules']['shrine_luck_bonus']} Bonus Luck)</h2>"
        f'<p>Every map spawns {data["rules"]["shrine_count"]} Dream Altars by default (up to 15 with Devotion Lv.3). Stand in the ring for {data["rules"]["shrine_charge_sec"]} seconds to pick 1 of 3 permanent run blessings.</p>'
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Stat</th><th>Common</th><th>Rare</th><th>Epic</th><th>Legendary</th></tr></thead>"
        f"<tbody>{shrine_rows}</tbody>"
        f"</table></div>"
        f"</section>"
        f"{faq_section(faqs)}"
        f'<section class="related-tasks"></section>'
        f"</main>"
    )

    ld_app = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "Dreamland Survivors Luck & Chest Rarity Calculator",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "url": f"{SITE}{rel_url}#luck-calculator",
    }
    html = render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="database",
        with_tools=True,
        og_image=f"/assets/{GAME}/frames/level-up-cards-ui.webp",
        extra_ld=[ld_app],
    )
    return html, faqs


def build_maps_upgrades_page(data: dict, m: dict):
    rel_url = f"{BASE}maps-bosses-upgrades/"
    title = "Dreamland Survivors Maps, Bosses & Silver Upgrades Guide"
    desc = (
        f"Dreamland Plains, Frostlands & Forgotten Crypt boss guide ({m['boss_plains_hp']:,} to {m['boss_crypt_hp']:,} HP), "
        f"Final Swarm rules, {m['upgrades_count']} Silver upgrades priority & Silver calculator."
    )

    boss_rows = []
    for mp in data["maps"]:
        portal_txt = f"Opens portal to {mp['next'].capitalize()} (100% HP heal)" if mp["next"] else "No portal (endless Final Swarm)"
        gaps = " / ".join(f"{g}s" for g in mp["boss_attack_gap"])
        attacks = (
            f'Slam ({mp["boss_slam"]["damage"]} dmg, {mp["boss_slam"]["radius"]}px, {mp["boss_slam"]["telegraph"]}s warn) · '
            f'Burst ({mp["boss_burst"]["count"]} orbs, {"/".join(str(x) for x in mp["boss_burst"]["rings"])} rings) · '
            f'Charge ({mp["boss_charge"]["length"]}px @ {mp["boss_charge"]["speed"]} px/s) · '
            f'Summon ({mp["boss_summon"]["count"]} {mp["boss_summon"]["type"]})'
        )
        boss_rows.append(
            f'<tr id="stage-{esc(mp["id"])}">'
            f'<td><div class="ds-entity-cell">{sprite_slot(mp["boss_icon"], large=True)}'
            f'<div><strong>Stage {mp["stage"]}: {esc(mp["name"])}</strong><span class="ds-entity-sub">{esc(mp["boss_name"])} (10:00)</span></div></div></td>'
            f'<td><strong>{mp["boss_effective_hp"]:,} HP</strong><br><span class="ds-entity-sub">{mp["boss_base_hp"]:,} base &times; {mp["boss_scale"]}x</span></td>'
            f'<td>{gaps}<br><span class="ds-entity-sub">Phases at 66% &amp; 33% HP</span></td>'
            f'<td>{esc(attacks)}</td>'
            f'<td>{mp["boss_chest_drops"]} chest{"s" if mp["boss_chest_drops"] > 1 else ""} + {mp["boss_gold_burst"]} Gold<br><span class="ds-entity-sub">{esc(portal_txt)}</span></td>'
            f"</tr>"
        )

    upgrades_sorted = sorted(data["meta_upgrades"], key=lambda u: u["priority"])
    up_rows = []
    for u in upgrades_sorted:
        costs_str = " / ".join(str(c) for c in u["costs"])
        up_rows.append(
            f'<tr id="upgrade-{esc(u["id"])}">'
            f'<td><strong>#{u["priority"]}</strong> {tier_badge(u["tier"])}</td>'
            f'<td><div class="ds-entity-cell">{sprite_slot(u["icon_path"])}'
            f'<div><strong>{esc(u["name"])}</strong><span class="ds-entity-sub">Max Lv.{u["max_level"]}</span></div></div></td>'
            f'<td>{esc(u["per_level"])}</td>'
            f'<td>{costs_str}<br><span class="ds-entity-sub">Total: {u["total_cost"]:,} Silver</span></td>'
            f'<td>{esc(u["note"])}</td>'
            f"</tr>"
        )

    fs = data["rules"]["final_swarm"]
    sil = data["rules"]["silver"]
    faqs = [
        (
            "Why does Silver payout slow down after 300 Silver in a single run?",
            f"End-of-run Silver uses the exact formula: raw = minutes * {sil['perMinute']} + kills * {sil['perKill']} + level * {sil['perLevel']} + bosses * {sil['boss']} + gold * {sil['goldShare']}. Up to {sil['softCap']} raw Silver pays out at 100%, while everything above {sil['softCap']} is multiplied by {sil['softRate']}x before rounding down.",
        ),
        (
            "What happens after defeating the Void Lord in Forgotten Crypt?",
            f"Forgotten Crypt is the final stage (Stage {m['maps_count']}) and spawns no portal. After defeating Void Lord ({m['boss_crypt_hp']:,} HP), the run continues into the endless Final Swarm, which stacks every {fs['step_sec']} seconds (up to {fs['max_stacks']} stacks) with {fs['hp_mult']}x HP, {fs['rate_mult']}x spawn rate, and {fs['dmg_mult']}x damage per stack.",
        ),
        (
            "How much Silver does it take to unlock everything in Dreamland Survivors?",
            f"Full account completion costs exactly {m['total_silver']:,} Silver: {m['upgrade_silver']:,} for all {m['upgrades_count']} permanent upgrades, {m['weapon_silver']:,} for {m['weapons_count'] - m['free_weapons_count']} shop weapons, {m['item_silver']:,} for locked chest items, and {m['char_silver']:,} for {m['heroes_count'] - m['free_heroes_count']} locked heroes.",
        ),
    ]

    shop_fig = img_figure(
        f"/assets/{GAME}/frames/silver-upgrades-shop.webp",
        "Dreamland Survivors permanent Silver Upgrades menu showing Might, Vitality, Greed, Growth, Luck, and Devotion levels",
    )

    body = (
        f'<main id="main" class="ds-main">'
        f'<nav class="crumbs" aria-label="Breadcrumb"></nav>'
        f'<div class="ds-page-head">'
        f"<h1>Dreamland Survivors Maps, Bosses &amp; Silver Upgrades</h1>"
        f'<p class="ds-byline"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span>'
        f'<span class="ds-pill">Client v{esc(m["version"])}</span>'
        f'<span class="ds-pill ds-pill--gold">{m["maps_count"]} Maps &middot; {m["total_silver"]:,} Total Silver</span></p>'
        f'<p class="ds-lead">Exact 10:00 boss scaling across Dreamland Plains ({m["boss_plains_hp"]:,} HP), Frostlands ({m["boss_winter_hp"]:,} HP), and Forgotten Crypt ({m["boss_crypt_hp"]:,} HP), plus the buy-order priority table for all {m["upgrades_count"]} permanent Silver upgrades and an exact Silver payout calculator.</p>'
        f"</div>"
        f'<div class="ds-answer-box" style="padding:12px 14px;margin-bottom:14px;">'
        f'<p><strong>5-Step Run Loop:</strong></p>'
        f'<ol style="margin:6px 0 0;padding-left:20px;font-size:0.9rem;line-height:1.45;">'
        f"<li>Lock 4 weapons &amp; 4 tomes early (take Orbit axes or Aura for 360&deg; safety).</li>"
        f"<li>Charge Dream Altars (4s, +{data['rules']['shrine_luck_bonus']} Luck) and buy early {data['rules']['chest_base_cost']}-Gold chests.</li>"
        f"<li>Dash ({data['rules']['dash_iframes']}s i-frames) through Crimson Demon&#39;s 10:00 charge, then take the portal (<code>E</code>) for 100% heal.</li>"
        f"<li>Push Lv.25 weapon evolutions before Frost Titan ({m['boss_winter_hp']:,} HP) and Void Lord ({m['boss_crypt_hp']:,} HP).</li>"
        f"<li>Spend early Silver on Greed, Growth, Might, and Luck first.</li>"
        f"</ol>"
        f"</div>"
        f'<nav class="ds-toc" aria-label="Page sections">'
        f'<a href="#maps-bosses">{m["maps_count"]} Maps &amp; Bosses</a>'
        f'<a href="#final-swarm">Final Swarm &amp; Armor Math</a>'
        f'<a href="#silver-upgrades">{m["upgrades_count"]} Silver Upgrades</a>'
        f'<a href="#silver-calculator">Silver Payout Calculator</a>'
        f'<a href="#faq">FAQ</a>'
        f"</nav>"
        f'<section id="maps-bosses">'
        f"<h2>All {m['maps_count']} Maps &amp; 10:00 Boss Mechanics</h2>"
        f'<div class="ds-answer-box">'
        f'<p><strong>Quick Survival Rule:</strong> Boss HP jumps <strong>8.2x</strong> from Plains to Frostlands and <strong>90.4x</strong> in Forgotten Crypt. Step through the post-boss portal with <code>E</code> for a full 100% heal while keeping all 4 weapons, 4 tomes, items, and altar blessings.</p>'
        f'<p style="margin-top:8px;"><strong>Recommended Boss Presets in 4-Slot Builder:</strong> '
        f'<a href="{BASE}heroes-builds/?preset=starter-plains-clear#ds-build-validator">Plains Starter (Knight)</a> &middot; '
        f'<a href="{BASE}heroes-builds/?preset=bomber-thermal-luck#ds-build-validator">Frostlands (Bomber)</a> &middot; '
        f'<a href="{BASE}heroes-builds/?preset=mage-tempest-snowball#ds-build-validator">Crypt DPS (Mage)</a> &middot; '
        f'<a href="{BASE}heroes-builds/?preset=guardian-immortal-orbit#ds-build-validator">Crypt Tank (Guardian)</a></p>'
        f"</div>"
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Map &amp; 10:00 Boss</th><th>Effective Boss HP</th><th>Attack Cadence</th><th>Boss Move Kit</th><th>Kill Drops &amp; Portal</th></tr></thead>"
        f'<tbody>{"".join(boss_rows)}</tbody>'
        f"</table></div>"
        f"</section>"
        f'<section id="final-swarm">'
        f"<h2>Final Swarm Scaling &amp; Armor Damage Reduction</h2>"
        f'<div class="ds-card-grid ds-card-grid--2">'
        f'<div class="ds-card"><h3>Final Swarm (After 10:00)</h3>'
        f"<ul>"
        f"<li>Triggers every <strong>{fs['step_sec']} seconds</strong> past 10:00 while you stay on a map (up to {fs['max_stacks']} stacks).</li>"
        f"<li>Each stack multiplies enemy HP by <strong>{fs['hp_mult']}x</strong>, spawn rate by <strong>{fs['rate_mult']}x</strong>, damage by <strong>{fs['dmg_mult']}x</strong>, and adds <strong>+{int(fs['speed_add'] * 100)}%</strong> speed.</li>"
        f"<li>Take the Plains and Frostlands portals soon after grabbing the boss chest drops unless you are intentionally farming extra kills.</li>"
        f"</ul></div>"
        f'<div class="ds-card"><h3>Hyperbolic Armor &amp; Dash I-Frames</h3>'
        f"<ul>"
        f"<li>Armor mitigates incoming hits via <code>0.90 &times; Armor / (Armor + {data['rules']['armor_scale']})</code> (hard cap <strong>{int(data['rules']['armor_max_reduction'] * 100)}%</strong>).</li>"
        f"<li><strong>Key Breakpoints:</strong> 6 Armor = 30.0% · 12 Armor = 45.0% · 25 Armor = 60.8% · 60 Armor = 75.0% reduction.</li>"
        f"<li>Dash grants <strong>{data['rules']['dash_iframes']}s</strong> of invulnerability on a {data['rules']['dash_cooldown']}s base cooldown (minimum {data['rules']['dash_cooldown_min']}s).</li>"
        f"</ul></div>"
        f"</div>"
        f"</section>"
        f'<section id="silver-upgrades">'
        f"<h2>All {m['upgrades_count']} Permanent Silver Upgrades (Buy Order)</h2>"
        f'<p>Maxing all {m["upgrades_count"]} upgrades costs <strong>{m["upgrade_silver"]:,} Silver</strong> (out of <strong>{m["total_silver"]:,} Silver</strong> for 100% unlocks across upgrades, {m["weapons_count"] - m["free_weapons_count"]} weapons, locked items, and {m["heroes_count"] - m["free_heroes_count"]} heroes). Start with Greed, Growth, Might, and Luck to compound every run.</p>'
        f"{shop_fig}"
        f'<div class="table-wrap"><table class="ds-table">'
        f"<thead><tr><th>Priority</th><th>Upgrade</th><th>Per Level</th><th>Level Costs (Silver)</th><th>Why Buy Here</th></tr></thead>"
        f'<tbody>{"".join(up_rows)}</tbody>'
        f"</table></div>"
        f"</section>"
        f'<section id="silver-calculator" class="ds-tool-box">'
        f"<h2>Exact End-of-Run Silver Payout Calculator</h2>"
        f'<p>Matches client <code>MetaSystem.silverFor</code> down to the second: <code>(elapsedSec / 60) &times; {sil["perMinute"]}</code> + {sil["perKill"]}/kill + {sil["perLevel"]}/level + {sil["boss"]}/boss + {int(sil["goldShare"] * 100)}% gold, applying the {sil["softCap"]}-Silver soft cap ({int(sil["softRate"] * 100)}% above {sil["softCap"]}) before flooring to an integer.</p>'
        f'<div class="ds-tool-grid">'
        f'<div class="filter-field"><label for="sc-minutes">Minutes Survived (0–120)</label><input id="sc-minutes" type="number" min="0" max="120" step="any" value="10"></div>'
        f'<div class="filter-field"><label for="sc-seconds">Extra Seconds (0–59)</label><input id="sc-seconds" type="number" min="0" max="59.999" step="any" value="0"></div>'
        f'<div class="filter-field"><label for="sc-kills">Enemies Killed</label><input id="sc-kills" type="number" min="0" max="500000" value="2500"></div>'
        f'<div class="filter-field"><label for="sc-level">Final Level</label><input id="sc-level" type="number" min="1" max="500" value="35"></div>'
        f'<div class="filter-field"><label for="sc-boss">Bosses Defeated (0–3)</label><input id="sc-boss" type="number" min="0" max="3" value="1"></div>'
        f'<div class="filter-field"><label for="sc-gold">Gold Collected</label><input id="sc-gold" type="number" min="0" max="500000" value="600"></div>'
        f"</div>"
        f'<div class="ds-tool-output">'
        f'<div class="ds-stat-row">'
        f'<div class="ds-stat-tile"><span>Raw Silver Score</span><strong id="sc-raw">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Final Silver Payout</span><strong id="sc-final">-</strong></div>'
        f'<div class="ds-stat-tile"><span>Soft-Cap Status</span><strong id="sc-cap-note">-</strong></div>'
        f"</div></div>"
        f"</section>"
        f"{faq_section(faqs)}"
        f'<section class="related-tasks"></section>'
        f"</main>"
    )

    ld_app = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "Dreamland Survivors Silver Payout Calculator",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "url": f"{SITE}{rel_url}#silver-calculator",
    }
    html = render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="beginner",
        with_tools=True,
        og_image=f"/assets/{GAME}/frames/silver-upgrades-shop.webp",
        extra_ld=[ld_app],
    )
    return html, faqs


def build_about_page(data: dict, m: dict, email: str):
    rel_url = f"{BASE}about/"
    title = "About This Dreamland Survivors Guide"
    desc = f"Editorial scope, v{m['version']} data methodology, and non-affiliation statement for the Dreamland Survivors section on Megabonk.org."
    body = (
        f'<main id="main" class="ds-main">'
        f'<div class="ds-page-head">'
        f"<h1>About This Dreamland Survivors Guide</h1>"
        f'<p class="ds-byline"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span>'
        f'<span class="ds-pill">Client v{esc(m["version"])}</span></p>'
        f"</div>"
        f'<section class="ds-card">'
        f"<h2>Independent Fan Database</h2>"
        f'<p>This Dreamland Survivors guide section is published independently by Megabonk.org. It is not affiliated with, endorsed by, or sponsored by Zadzi or GameDistribution. All Dreamland Survivors sprites, game names, and artwork belong to their respective owners and are used for informational reference.</p>'
        f"<h2>How Numbers Are Checked</h2>"
        f'<p>All weapon stats, Lv.25 evolutions, {m["perks_count"]} exclusive perks, {m["heroes_count"]} hero per-level passives, {m["tomes_count"]} tome rarity values (including the 0.8x power factor), {m["items_count"]} chest items, {m["upgrades_count"]} Silver upgrades, and {m["maps_count"]} boss scaling tables were extracted directly from the public Dreamland Survivors v{esc(m["version"])} browser client (GameDistribution MD5 <code>{esc(data["meta"]["gd_md5"])}</code>) on {esc(m["updated_en"])}.</p>'
        f'<p>Tier placements on the Weapons and Heroes pages are editorial models derived from those client formulas and multi-map boss HP scaling ({m["boss_plains_hp"]:,} to {m["boss_crypt_hp"]:,} HP) rather than developer rankings.</p>'
        f"<h2>Title Disambiguation</h2>"
        f'<p>This section covers the free HTML5 pixel-art browser game <strong>Dreamland Survivors</strong> (by Zadzi on GameDistribution, released October 12, 2026). It does not cover BINGOBELL&#39;s separate paid PC/Steam game <em>Dark Fairy Tale: Dreamland Survivors</em>.</p>'
        f"<h2>Corrections &amp; Updates</h2>"
        f'<p>Spot a changed patch number, broken embed, or outdated unlock cost? Email <a href="mailto:{esc(email)}">{esc(email)}</a> or visit the <a href="{BASE}contact/">Contact page</a>.</p>'
        f"</section></main>"
    )
    return render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="other",
        is_plain=True,
    )


def build_contact_page(m: dict, email: str):
    rel_url = f"{BASE}contact/"
    title = "Contact & Corrections for Dreamland Survivors Guides"
    desc = "Report Dreamland Survivors patch changes, data corrections, or embed issues to the Megabonk.org editorial team."
    body = (
        f'<main id="main" class="ds-main">'
        f'<div class="ds-page-head">'
        f"<h1>Contact &amp; Corrections</h1>"
        f'<p class="ds-byline"><span>Megabonk.org</span><span>Updated {esc(m["updated_en"])}</span></p>'
        f"</div>"
        f'<section class="ds-card">'
        f"<h2>Reach the Guide Maintainers</h2>"
        f'<p>Send corrections, newly spotted Dreamland Survivors client updates, or bug reports for our calculators and filters to: <strong><a href="mailto:{esc(email)}">{esc(email)}</a></strong>.</p>'
        f"<h2>Helpful Details to Include</h2>"
        f"<ul>"
        f"<li>The exact Megabonk.org page URL and section name.</li>"
        f"<li>The in-game weapon, hero, item, or upgrade number that changed after a patch.</li>"
        f"<li>Your browser and device if reporting a GameDistribution embed loading issue (please do not send personal account passwords).</li>"
        f"</ul>"
        f'<p>For hosting, analytics, and privacy disclosures covering this section, review our <a href="/privacy-policy#{GAME}">Privacy Policy</a>.</p>'
        f"</section></main>"
    )
    return render_shell(
        rel_url=rel_url,
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="other",
        is_plain=True,
    )


def build_404_page(m: dict):
    title = "Page Not Found — Dreamland Survivors Guide"
    desc = "The Dreamland Survivors page you requested does not exist. Jump back to the main wiki, weapons database, builds, or boss guide."
    body = (
        f'<main id="main" class="ds-main">'
        f'<div class="ds-page-head">'
        f"<h1>404 — Dreamland Survivors Page Not Found</h1>"
        f'<p class="ds-lead">That route does not exist in our Dreamland Survivors v{esc(m["version"])} guide. Use one of the verified hubs below:</p>'
        f"</div>"
        f'<section id="verified-routes"><h2>Verified Dreamland Survivors Guides</h2>'
        f'<div class="ds-card-grid ds-card-grid--2">'
        f'<div class="ds-card"><h3><a href="{BASE}">Dreamland Survivors Hub &amp; Play</a></h3><p>Click-to-Play browser window, controls, and full section overview.</p></div>'
        f'<div class="ds-card"><h3><a href="{BASE}weapons-evolutions/">All {m["weapons_count"]} Weapons &amp; Lv.25 Evolutions</a></h3><p>Weapon tier list, base stats, and all {m["perks_count"]} exclusive perks.</p></div>'
        f'<div class="ds-card"><h3><a href="{BASE}heroes-builds/">All {m["heroes_count"]} Heroes &amp; 4-Slot Builder</a></h3><p>Uncapped per-level hero passives and proven multi-stage builds.</p></div>'
        f'<div class="ds-card"><h3><a href="{BASE}items-tomes/">All {m["items_count"]} Items, {m["tomes_count"]} Tomes &amp; Luck</a></h3><p>Chest item filter, Dream Altar blessings, and Luck softcap math.</p></div>'
        f"</div></section>"
        f"</main>"
    )
    return render_shell(
        rel_url=f"{BASE}404",
        title=title,
        desc=desc,
        body_html=body,
        version=m["version"],
        format_name="other",
        is_404=True,
    )


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    hub_html, hub_faqs = build_hub_page(data, m)
    w_html, w_faqs = build_weapons_page(data, m)
    h_html, h_faqs = build_heroes_builds_page(data, m)
    i_html, i_faqs = build_items_tomes_page(data, m)
    m_html, m_faqs = build_maps_upgrades_page(data, m)
    about_html = build_about_page(data, m, email)
    contact_html = build_contact_page(m, email)
    p404_html = build_404_page(m)

    outputs = {
        f"{GAME}/index.html": hub_html,
        f"{GAME}/weapons-evolutions/index.html": w_html,
        f"{GAME}/heroes-builds/index.html": h_html,
        f"{GAME}/items-tomes/index.html": i_html,
        f"{GAME}/maps-bosses-upgrades/index.html": m_html,
        f"{GAME}/about/index.html": about_html,
        f"{GAME}/contact/index.html": contact_html,
        f"{GAME}/404.html": p404_html,
    }
    faqs = {
        f"{GAME}/index.html": hub_faqs,
        f"{GAME}/weapons-evolutions/index.html": w_faqs,
        f"{GAME}/heroes-builds/index.html": h_faqs,
        f"{GAME}/items-tomes/index.html": i_faqs,
        f"{GAME}/maps-bosses-upgrades/index.html": m_faqs,
        f"{GAME}/about/index.html": [],
        f"{GAME}/contact/index.html": [],
        f"{GAME}/404.html": [],
    }
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    return {
        "_note": "Dreamland Survivors game-section page manifest (SOP v3.24-v3.126). Nav, breadcrumbs, related guides, footer, and registries are synced by scripts/register_page.py.",
        "game": GAME,
        "name": "Dreamland Survivors",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "weapons", "label": "Weapons & Evos"},
            {"id": "heroes", "label": "Heroes & Builds"},
            {"id": "items", "label": "Items & Tomes"},
            {"id": "maps", "label": "Maps & Upgrades"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "weapons-evolutions",
            "heroes-builds",
            "items-tomes",
            "maps-bosses-upgrades",
        ],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"]
        },
        "footer": {
            "tagline": f"v{m['version']} browser guide & database for Dreamland Survivors: {m['heroes_count']} heroes, {m['weapons_count']} Lv.25 weapon evolutions, {m['tomes_count']} tomes, {m['items_count']} items, {m['maps_count']} bosses & {m['upgrades_count']} Silver upgrades.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with Zadzi or GameDistribution; game sprites and artwork belong to their owners.",
            "version": f"Updated {m['updated_en']} · Client v{m['version']} (GameDistribution)",
            "columns": [
                {
                    "label": "Combat & Builds",
                    "sections": [],
                    "links": [
                        {"label": f"All {m['weapons_count']} Weapons & Evolutions", "href": f"{BASE}weapons-evolutions/"},
                        {"label": f"All {m['heroes_count']} Heroes & Best Builds", "href": f"{BASE}heroes-builds/"},
                        {"label": "4-Weapon + 4-Tome Builder", "href": f"{BASE}heroes-builds/#ds-build-validator"},
                        {"label": "Play Dreamland Survivors", "href": f"{BASE}#play-now"},
                    ],
                },
                {
                    "label": "Loot, Bosses & Silver",
                    "sections": [],
                    "links": [
                        {"label": f"All {m['items_count']} Items & {m['tomes_count']} Tomes", "href": f"{BASE}items-tomes/"},
                        {"label": "Luck & Cursed Chest Calculator", "href": f"{BASE}items-tomes/#luck-calculator"},
                        {"label": f"{m['maps_count']} Maps & 10:00 Bosses", "href": f"{BASE}maps-bosses-upgrades/"},
                        {"label": f"{m['upgrades_count']} Silver Upgrades & Calculator", "href": f"{BASE}maps-bosses-upgrades/#silver-calculator"},
                    ],
                },
            ],
            "official": [
                {"label": "GameDistribution Official Page", "href": data["meta"]["official_catalog_url"]},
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
                "title": "Dreamland Survivors Guide & Wiki: Play, Builds & Evos",
                "short": "Overview",
                "section": "home",
                "updated": m["checked_date"],
            },
            {
                "slug": "weapons-evolutions",
                "title": "Dreamland Survivors Weapons, Evolutions & Perks Tier List",
                "short": "Weapons & Evos",
                "section": "weapons",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["heroes-builds", "items-tomes", "maps-bosses-upgrades"],
            },
            {
                "slug": "heroes-builds",
                "title": "Dreamland Survivors Best Heroes & Builds (4-Slot Guide)",
                "short": "Heroes & Builds",
                "section": "heroes",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["weapons-evolutions", "items-tomes", "maps-bosses-upgrades"],
            },
            {
                "slug": "items-tomes",
                "title": "Dreamland Survivors Items, Tomes, Shrines & Luck Guide",
                "short": "Items & Tomes",
                "section": "items",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["weapons-evolutions", "heroes-builds", "maps-bosses-upgrades"],
            },
            {
                "slug": "maps-bosses-upgrades",
                "title": "Dreamland Survivors Maps, Bosses & Silver Upgrades Guide",
                "short": "Maps & Upgrades",
                "section": "maps",
                "footer": True,
                "updated": m["checked_date"],
                "related": ["heroes-builds", "weapons-evolutions", "items-tomes"],
            },
            {
                "slug": "about",
                "title": "About This Dreamland Survivors Guide",
                "short": "About",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
            {
                "slug": "contact",
                "title": "Contact & Corrections for Dreamland Survivors Guides",
                "short": "Contact",
                "section": "about",
                "plain": True,
                "updated": m["checked_date"],
            },
        ],
    }


def sync_404_shell_html(hub_html: str, html_404: str) -> str:
    m_hdr = re.search(r'<header class="top">.*?</header>', hub_html, flags=re.S)
    m_ftr = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, flags=re.S)
    if not m_hdr or not m_ftr:
        raise RuntimeError("Missing header/footer in hub HTML for 404 sync")
    clean_hdr = re.sub(r'\s+aria-current="page"', "", m_hdr.group(0))
    out, n1 = re.subn(r'<header class="top">.*?</header>', lambda _: clean_hdr, html_404, count=1, flags=re.S)
    out, n2 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', lambda _: m_ftr.group(0), out, count=1, flags=re.S)
    if n1 != 1 or n2 != 1:
        raise RuntimeError("Failed syncing 404 header/footer shell")
    return out


def sync_integrations() -> None:
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/weapons-evolutions/index.html",
        f"{GAME}/heroes-builds/index.html",
        f"{GAME}/items-tomes/index.html",
        f"{GAME}/maps-bosses-upgrades/index.html",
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
        "authorization": f"{BUILD_DATE} DS-EXEC local read-only Click-to-Play launcher, weapons/items filters, 4-slot build validator, Luck calculator, and Silver payout calculator; zero network or storage.",
        "include": ordinary_pages,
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

    pc = obj.setdefault("protected_containers", {})
    pc[f"{GAME}/index.html"] = [
        {
            "tag": "iframe",
            "attrs": {
                "id": "game-frame",
                "class": "ds-play-iframe",
                "data-game-frame": None,
                "title": "Dreamland Survivors HTML5 game",
                "allow": "autoplay; fullscreen",
                "referrerpolicy": "strict-origin-when-cross-origin",
                "allowfullscreen": None,
                "hidden": None,
            },
            "location": "body",
        }
    ]

    cur_rev = str(obj.get("review_date", ""))
    if not cur_rev or cur_rev < BUILD_DATE:
        obj["review_date"] = BUILD_DATE
    cur_ref = str(obj.get("change_reference", ""))
    cur_ref_date = cur_ref[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", cur_ref) else ""
    if not cur_ref_date or cur_ref_date < BUILD_DATE:
        obj["change_reference"] = f"{BUILD_DATE} DS-EXEC: add Dreamland Survivors GAME_HUB (5 ordinary NitroPay Site 2373 + local functional tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_privacy_block(m: dict) -> str:
    return (
        f'<h2 id="{GAME}">Dreamland Survivors browser embed and local tools</h2>'
        f'<p>Updated {esc(m["updated_en"])}. On /dreamland-survivors/, the initial HTML includes a hidden placeholder <code>&lt;iframe&gt;</code> with no <code>src</code> attribute, so no GameDistribution request is made on page load. Only when you click <strong>Play Dreamland Survivors</strong> or <strong>Fullscreen</strong> does the page assign the official HTML5 embed URL on html5.gamedistribution.com and load the third-party game. Once launched, GameDistribution and its partners receive technical request data, may serve in-game pre-roll ads, and store game progress locally in your browser under their own privacy policy. '
        f'The local {m["weapons_count"]}-weapon and {m["items_count"]}-item table filters, 4-slot build validator, Luck soft-cap calculator, and Silver payout calculator run entirely in browser memory with zero network calls and zero browser storage writes. '
        f"Ordinary Dreamland Survivors guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373) and Umami analytics described above; section About, Contact, and 404 pages carry no advertising. External links to gamedistribution.com open third-party sites governed by their own policies.</p>"
    )


def sync_privacy_policy(m: dict) -> None:
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = build_privacy_block(m)
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Dreamland Survivors block in privacy-policy.html")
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
        f"{SITE}{BASE}weapons-evolutions/",
        f"{SITE}{BASE}heroes-builds/",
        f"{SITE}{BASE}items-tomes/",
        f"{SITE}{BASE}maps-bosses-upgrades/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(data: dict, m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-cover-800.webp")
    return {
        "id": GAME,
        "name": "Dreamland Survivors",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": f"Dreamland Survivors v{m['version']} pixel-art cover showing the blue-haired hero fighting slimes below the Crimson Demon",
        "summary": f"Free browser pixel roguelike (v{m['version']}): Click-to-Play window, all {m['heroes_count']} heroes, {m['weapons_count']} Lv.25 evolutions, {m['items_count']} items, {m['maps_count']} bosses & Silver calculator.",
        "credit": "Official game artwork © Zadzi / GameDistribution.",
        "action": "Play & Wiki",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["meta"]["official_catalog_url"],
        "host": "gamedistribution.com · official catalog",
        "original_image": f"/assets/{GAME}/promo/hero-cover-800.webp",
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
            if grp.get("id") == "survivors-roguelike":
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
            f"{GAME}/weapons-evolutions/index.html",
            f"{GAME}/heroes-builds/index.html",
            f"{GAME}/items-tomes/index.html",
            f"{GAME}/maps-bosses-upgrades/index.html",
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_dreamland_survivors.py ({BUILD_DATE})."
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


def build() -> None:
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m = render_all(data, email)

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

    print(f"Built {GAME}: {len(outputs)} pages synced and verified.")


def self_test() -> None:
    """Explicit exception-raising single-source & mutation assertions (00 §0.2)."""
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m0 = render_all(data, email)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    class _FrameParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.frames = []
        def handle_starttag(self, tag, attrs):
            if tag == "iframe":
                self.frames.append(dict(attrs))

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
            must("tools.js" in html_s, f"missing tools.js on {rel}")

        # Visible section#faq vs FAQPage JSON-LD 1:1 check
        if faqs.get(rel):
            m_faq = re.search(r'<section id="faq"[^>]*>(.*?)</section>', html_s, re.S)
            must(m_faq is not None, f"missing visible section#faq in {rel}")
            sec_tag = re.search(r'<section id="faq"[^>]*>', html_s).group(0)
            must("hidden" not in sec_tag and 'aria-hidden="true"' not in sec_tag, f"hidden section#faq in {rel}")
            vis_qs = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<h3>(.*?)</h3>", m_faq.group(1), re.S)]
            vis_as = [H.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<p>(.*?)</p>", m_faq.group(1), re.S)]
            must(len(vis_qs) == len(faqs[rel]) and len(vis_as) == len(faqs[rel]), f"FAQ count mismatch in {rel}")
            for idx, item in enumerate(faqs[rel]):
                must(vis_qs[idx] == item[0], f"FAQ Q mismatch #{idx} in {rel}")
                must(vis_as[idx] == item[1], f"FAQ A mismatch #{idx} in {rel}")

    # Cross-page fragment check within section
    for rel, html_s in outputs.items():
        for raw_target, frag in re.findall(r'href="(/dreamland-survivors/[^"#]*)#([^"]+)"', html_s):
            target_path = raw_target.split("?", 1)[0]
            must(target_path in ids_by_url, f"unknown section link {target_path} in {rel}")
            must(frag in ids_by_url[target_path], f"broken cross-page anchor {target_path}#{frag} from {rel}")

    # Parse <iframe data-game-frame> attributes directly (order-independent)
    fp = _FrameParser()
    fp.feed(outputs[f"{GAME}/index.html"])
    game_frames = [a for a in fp.frames if "data-game-frame" in a]
    must(len(game_frames) == 1, f"expected 1 game iframe on hub, got {len(game_frames)}")
    must("src" not in game_frames[0], "hub game iframe must not have pre-filled src attribute")
    must("hidden" in game_frames[0], "hub game iframe must start hidden")

    # Verify tools.js B01 (10:30 Lv.1 -> 149), B02 (missing starter -> Invalid), A01 (prototype preset guard) via Node if available
    node_exe = shutil.which("node")
    if node_exe:
        tools_path = ROOT / f"assets/{GAME}/tools.js"
        js_probe = r"""
const fs = require('fs'), vm = require('vm');
const code = fs.readFileSync(process.argv[1], 'utf8');
const bvJson = process.argv[2];
function mkEl(id, val, opts) {
  return {
    id, value: val ?? '', textContent: '', hidden: false,
    options: (opts || []).map(v => ({ value: v })),
    listeners: {},
    attrs: {},
    addEventListener(ev, fn) { this.listeners[ev] = fn; },
    getAttribute(k) { return this.attrs[k] ?? null; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    querySelectorAll() { return []; },
    querySelector() { return null; }
  };
}
function runCase(searchStr, mutateFn) {
  const els = {};
  const heroes = ['knight','ranger','monk','guardian','rogue','mage','bomber'];
  const weapons = ['sword','bow','aura','orbit','boomerang','lightning','mines','knives','plague','fire_amulet','frost_amulet'];
  const tomes = ['might','haste','precision','quantity','vitality','armor','area','luck'];
  els['bv-hero'] = mkEl('bv-hero', 'knight', heroes);
  for (let i=1;i<=4;i++) els['bv-w'+i] = mkEl('bv-w'+i, 'sword', weapons);
  for (let i=1;i<=4;i++) els['bv-t'+i] = mkEl('bv-t'+i, 'might', tomes);
  ['bv-out-hero','bv-out-silver','bv-out-rating','bv-out-evos','bv-out-warn'].forEach(k => els[k] = mkEl(k, ''));
  els['ds-build-data'] = mkEl('ds-build-data', ''); els['ds-build-data'].textContent = bvJson;
  els['ds-build-validator'] = { querySelector: s => els[s.replace('#','')] || null, querySelectorAll: () => [] };
  els['sc-minutes'] = mkEl('sc-minutes', '10');
  els['sc-seconds'] = mkEl('sc-seconds', '30');
  els['sc-kills'] = mkEl('sc-kills', '0');
  els['sc-level'] = mkEl('sc-level', '1');
  els['sc-boss'] = mkEl('sc-boss', '0');
  els['sc-gold'] = mkEl('sc-gold', '0');
  ['sc-raw','sc-final','sc-cap-note'].forEach(k => els[k] = mkEl(k, ''));
  els['silver-calculator'] = { querySelector: s => els[s.replace('#','')] || null };
  let readyFn = null;
  const ctx = {
    URLSearchParams, Number, Math, isFinite, isNaN, Object, Array, JSON,
    window: { location: { search: searchStr, hash: '' }, addEventListener(){} },
    document: {
      addEventListener(ev, fn) { if (ev === 'DOMContentLoaded') readyFn = fn; },
      querySelector() { return null; },
      getElementById(id) { return els[id] || null; }
    }
  };
  vm.runInNewContext(code, ctx);
  readyFn();
  if (mutateFn) mutateFn(els);
  return els;
}
// 1. B01: exact IEEE-754 client parity checks + A01 empty query auto-initializes valid loadout
let r1 = runCase('');
if (r1['sc-final'].textContent !== '149 Silver') throw new Error('B01 10:30 failed: ' + r1['sc-final'].textContent);
if (r1['bv-out-rating'].textContent.startsWith('Invalid')) throw new Error('A01 default invalid: ' + r1['bv-out-rating'].textContent);
let r1b = runCase('', els => {
  els['sc-minutes'].value = '1'; els['sc-seconds'].value = '9'; els['sc-kills'].value = '60';
  els['sc-level'].value = '1'; els['sc-boss'].value = '0'; els['sc-gold'].value = '0';
  els['sc-seconds'].listeners.input();
});
if (r1b['sc-final'].textContent !== '18 Silver') throw new Error('B01 1:09+60k failed: ' + r1b['sc-final'].textContent);
let r1c = runCase('', els => {
  els['sc-minutes'].value = '10'; els['sc-seconds'].value = '29.99'; els['sc-kills'].value = '0';
  els['sc-level'].value = '1'; els['sc-boss'].value = '0'; els['sc-gold'].value = '0';
  els['sc-seconds'].listeners.input();
});
if (r1c['sc-final'].textContent !== '148 Silver') throw new Error('B01 629.99s failed: ' + r1c['sc-final'].textContent);
// 2. B02: Knight without Sword -> Invalid (never S-Tier)
let r2 = runCase('?preset=starter-plains-clear', els => {
  els['bv-w1'].value = 'knives';
  els['bv-w1'].listeners.change();
});
if (!r2['bv-out-rating'].textContent.startsWith('Invalid')) throw new Error('B02 failed: ' + r2['bv-out-rating'].textContent);
// 3. A01: prototype pollution query params must not throw or crash
for (const bad of ['?preset=constructor', '?preset=__proto__']) {
  let rb = runCase(bad);
  if (rb['bv-out-rating'].textContent.startsWith('Invalid')) throw new Error('A01 bad preset fallback invalid: ' + bad);
}
"""
        m_bv = re.search(r'<script type="application/json" id="ds-build-data">(.*?)</script>', outputs[f"{GAME}/heroes-builds/index.html"], re.S)
        must(m_bv is not None, "missing ds-build-data JSON payload")
        res = subprocess.run([node_exe, "-e", js_probe, str(tools_path), m_bv.group(1)], capture_output=True, text=True, check=False)
        must(res.returncode == 0, f"tools.js logic self-test failed: {res.stderr or res.stdout}")

    # In-memory mutation test (version, date, counts, boss HP)
    mut = copy.deepcopy(data)
    mut["meta"]["client_version"] = "2.5.0"
    mut["meta"]["checked_date"] = "2027-01-05"
    mut["weapons"].pop()
    mut["items"].pop()
    mut["characters"] = [c for c in mut["characters"] if c["id"] != "ranger"]
    mut["maps"][2]["boss_effective_hp"] = 9999999
    out_m, _f_m, mm = render_all(mut, email)
    must(mm["version"] == "2.5.0", "version mutation mismatch")
    must(mm["updated_en"] == "January 5, 2027", "date mutation mismatch")
    must(mm["weapons_count"] == m0["weapons_count"] - 1, "weapons_count mutation mismatch")
    must(mm["items_count"] == m0["items_count"] - 1, "items_count mutation mismatch")
    must(mm["heroes_count"] == m0["heroes_count"] - 1, "heroes_count mutation mismatch")
    for rel_m, h_m in out_m.items():
        must("v2.5.0" in h_m, f"mutated version missing in {rel_m}")
        if rel_m != f"{GAME}/404.html":
            must("January 5, 2027" in h_m, f"mutated date missing in {rel_m}")
    must("9,999,999" in out_m[f"{GAME}/maps-bosses-upgrades/index.html"], "mutated boss HP not derived")
    must(f"All {mm['weapons_count']} Weapons" in out_m[f"{GAME}/weapons-evolutions/index.html"], "mutated weapon count not derived")
    must(f"All {mm['items_count']} Items" in out_m[f"{GAME}/items-tomes/index.html"], "mutated item count not derived")

    priv_m = build_privacy_block(mm)
    must(f"{mm['weapons_count']}-weapon" in priv_m and f"{mm['items_count']}-item" in priv_m and "January 5, 2027" in priv_m, "privacy block not derived")
    disc_m = build_discovery_entry(mut, mm)
    must(f"v2.5.0" in disc_m["summary"] and f"{mm['items_count']} items" in disc_m["summary"], "discovery entry not derived")

    print(f"SELF-TEST PASS ({GAME}): {len(outputs)} pages + FAQ/anchor/iframe/tools.js + dynamic mutation assertions OK.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
