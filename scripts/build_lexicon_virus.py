#!/usr/bin/env python3
"""Build the Lexicon Virus (詞條感染) GAME_HUB on Megabonk.org.

Single source of truth:
- Game data: data/lexicon-virus-data.json (extracted from official v3.6.0-web.2 client)
- Page manifest: data/lexicon-virus-pages.json (derived & synced via scripts/register_page.py)
- Public contact: config/site-contact.json
Zero third-party dependencies (Python stdlib + local repo scripts only).
"""
from html import escape
from pathlib import Path
import copy
import hashlib
import json
import re
import struct
import subprocess
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from site_analytics import write_html
import game_seo

ROOT = Path(__file__).resolve().parents[1]
GAME = "lexicon-virus"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-24"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};'
    '</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def write_preserving_eol(path: Path, text: str):
    raw = path.read_bytes() if path.exists() else b""
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n").encode("utf-8") if eol == b"\r\n" else norm.encode("utf-8")
    path.write_bytes(out)


def clean_html(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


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
    raise ValueError(f"Unsupported image format for {rel_path}")


def load_data() -> dict:
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def compute_metrics(data: dict) -> dict:
    tags = data["tags"]
    red_tags = [t for t in tags if t["color"] == "red"]
    blue_tags = [t for t in tags if t["color"] == "blue"]
    gold_tags = [t for t in tags if t["color"] == "gold"]
    evolved_tags = [t for t in tags if t["source"] == "Evolved"]
    boss_tags = [t for t in tags if t["source"] == "Boss"]
    gold_evolved = [t for t in gold_tags if t["source"] == "Evolved"]
    gold_boss = [t for t in gold_tags if t["source"] == "Boss"]
    units = data["units"]
    enemies = [u for u in units if u["faction"] == "Enemy"]
    neutrals = [u for u in units if u["faction"] == "Neutral"]
    return {
        "n_tags": len(tags),
        "n_red": len(red_tags),
        "n_blue": len(blue_tags),
        "n_gold": len(gold_tags),
        "n_evolved": len(evolved_tags),
        "n_boss_tags": len(boss_tags),
        "n_gold_evolved": len(gold_evolved),
        "n_gold_boss": len(gold_boss),
        "n_evolutions": len(data["evolutions"]),
        "n_affixes": len(data["affixes"]),
        "n_protocols": len(data["protocols"]),
        "n_infections": len(data["infection_levels"]),
        "n_mods": len(data["mods"]),
        "n_relics": len(data["boss_relics"]),
        "n_events": len(data["events"]),
        "n_bosses": len(data["bosses"]),
        "n_units": len(units),
        "n_enemies": len(enemies),
        "n_neutrals": len(neutrals),
        "n_puzzles": len(data["puzzles"]),
        "n_daily": len(data["daily_rules"]),
    }


def row_icon(rel_path: str) -> str:
    w, h = image_dims(rel_path)
    return f'<img class="row-ico" src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="lazy" alt="">'


def shot_fig(rel_path: str, alt: str, eager: bool = False, compact: bool = False) -> str:
    w, h = image_dims(rel_path)
    ld = "eager" if eager else "lazy"
    cls = "shot shot-compact" if compact else "shot"
    return (
        f'<figure class="{cls}">'
        f'<img src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">'
        f'</figure>'
    )


def tag_pill(label: str, color: str) -> str:
    cls = {
        "red": "tag-red",
        "blue": "tag-blue",
        "gold": "tag-gold",
        "cyan": "tag-cyan",
        "violet": "tag-violet",
    }.get(color, "tag-cyan")
    return f'<span class="tag-pill {cls}">{escape(label)}</span>'


def ext_link(url: str, label: str, cls: str = "") -> str:
    c = f' class="{escape(cls, quote=True)}"' if cls else ""
    return f'<a{c} href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def faq_block(faqs, heading: str = "Frequently Asked Questions") -> str:
    items = []
    for q, a in faqs:
        items.append(f'<details class="faq-item" open><summary>{escape(q)}</summary><p>{escape(a)}</p></details>')
    return f'<section id="faq"><h2>{escape(heading)}</h2><div class="faq-list">' + "".join(items) + "</div></section>"


def shell(
    rel_url: str,
    title: str,
    desc: str,
    main_html: str,
    og_image: str,
    data: dict,
    data_format: str = "other",
    lang: str = "en",
    is_hub: bool = False,
    has_tools: bool = False,
    trust: bool = False,
    error: bool = False,
) -> str:
    canon = f"{SITE}{BASE}404" if error else f"{SITE}{rel_url}"
    og_url = f"{SITE}{BASE}" if error else canon
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={asset_hash(f"assets/{GAME}/hub.css")}">' if is_hub else ""
    tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={asset_hash(f"assets/{GAME}/tools.js")}"></script>' if has_tools else ""
    robots = '<meta name="robots" content="noindex, follow">' if error else ""
    ad_block = "" if (trust or error) else AD
    body_cls = f"guide-layout {GAME}-theme " + (f"{GAME}-hub" if is_hub else f"{GAME}-guide")
    mark_v = asset_hash(f"assets/{GAME}/mark.svg")
    og_abs = f"{SITE}{og_image}" if og_image.startswith("/") else og_image
    brand_sub = f"v{data['version']} · 詞條感染指南" if lang == "zh-Hant" else f"v{data['version']} Rules &amp; Tactics"
    menu_label = "選單" if lang == "zh-Hant" else "Menu"

    return clean_html(f"""<!DOCTYPE html>
<html lang="{escape(lang, quote=True)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc, quote=True)}">
{robots}
<link rel="canonical" href="{escape(canon, quote=True)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(desc, quote=True)}">
<meta property="og:url" content="{escape(og_url, quote=True)}">
<meta property="og:image" content="{escape(og_abs, quote=True)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico">
<link rel="stylesheet" href="/assets/guide-article-layout.css">
<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">
{hub_css}
{ad_block}
{tools_js}
</head>
<body class="{body_cls}" data-format="{escape(data_format, quote=True)}">
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand-link" href="{BASE}">
      <img src="/assets/{GAME}/mark.svg?v={mark_v}" width="34" height="34" alt="">
      <span>Lexicon Virus<span class="brand-sub">{brand_sub}</span></span>
    </a>
    <nav class="desktop-nav" aria-label="Section navigation"></nav>
    <details class="mobile-menu">
      <summary>{menu_label}</summary>
      <nav class="mobile-links" aria-label="Mobile section navigation"></nav>
    </details>
  </div>
</header>
{main_html}
<footer class="site-footer" data-reg></footer>
</body>
</html>""")


def build_hub(data: dict, m: dict):
    c = data["constants"]
    entry_cards = [
        (f"{BASE}tags/", f"/assets/{GAME}/crop-rule-slots.webp", "All Rule Tags & Builder", f"{m['n_tags']} tags · {m['n_evolutions']} evolutions"),
        (f"{BASE}builds/", f"/assets/{GAME}/crop-starter-weakest.webp", "Protocols & Best Builds", f"{m['n_protocols']} protocols · Infection 0-{m['n_infections']-1}"),
        (f"{BASE}mods-and-relics/", f"/assets/{GAME}/crop-shop-cards.webp", "Mods, Relics & Events", f"{m['n_mods']} mods · {m['n_relics']} relics · {m['n_events']} events"),
        (f"{BASE}bosses/", f"/assets/{GAME}/crop-sector-map.webp", "Sectors, Bosses & Units", f"{m['n_bosses']} bosses · {m['n_units']} unit counters"),
        (f"{BASE}puzzles/", f"/assets/{GAME}/crop-board-tactics.webp", f"{m['n_puzzles']} Practice Puzzle Solutions", f"Step-by-step L1-L{m['n_puzzles']} coordinates"),
        (f"{BASE}beginners-guide/", f"/assets/{GAME}/crop-compute-bar.webp", "Beginner & Mobile Guide", "Controls, WebGL 2 saves & Daily"),
        (f"{BASE}zh-hant/beginners-guide/", f"/assets/{GAME}/crop-zh-rule-bar.webp", "繁體中文入門攻略", "詞條感染規則與三大首領速查"),
        (f"{BASE}tags/#evolutions", f"/assets/{GAME}/crop-starter-onmove.webp", "Tag Evolutions & Affixes", f"{m['n_evolutions']} Rapid evolutions · Long & Eco"),
    ]
    tiles_html = []
    for href, img_p, head, sub in entry_cards:
        iw, ih = image_dims(img_p)
        tiles_html.append(
            f'<a class="lv-entry-tile" href="{href}">'
            f'<img src="{img_p}" width="{iw}" height="{ih}" loading="eager" alt="">'
            f'<div><strong>{escape(head)}</strong><span>{escape(sub)}</span></div></a>'
        )

    sector_cards = []
    for i, b in enumerate(data["bosses"], 1):
        cls = "" if i == 1 else (f" s{i}")
        pill_lbl = f"Sector {b['sector']} · Floor {b['floor']}"
        pill_col = "cyan" if i == 1 else ("gold" if i == 2 else "violet")
        sector_cards.append(
            f'<div class="lv-sector-node{cls}">'
            f'{tag_pill(pill_lbl, pill_col)}'
            f'<h3>{escape(b["name"])} ({b["hp"]} HP)</h3>'
            f'<p><strong>Locked:</strong> {escape(", ".join(b["locked_slots"]))}. <strong>Phase 2:</strong> {escape(b["phase2_name"])}.</p>'
            f'<a href="{BASE}bosses/#{b["slug"]}">Read {escape(b["name"])} counter plan →</a>'
            f'</div>'
        )

    proto_cards = []
    for pr in data["protocols"]:
        mag = ", ".join(pr["magazine"]) if pr["magazine"] else "Empty"
        hp_lbl = f"{pr['hp']} HP"
        proto_cards.append(
            f'<div class="protocol-card">'
            f'<h3>{escape(pr["name"])} ({escape(pr["zh"])})</h3>'
            f'<div class="stat-strip">{tag_pill(hp_lbl, "cyan")}{tag_pill(f"Mag: {mag}", "gold")}{tag_pill(pr["unlock"], "violet")}</div>'
            f'<p>{escape(pr["summary"])}</p>'
            f'<p><a href="{BASE}builds/#{pr["slug"]}">Open {escape(pr["name"])} build route →</a></p>'
            f'</div>'
        )

    faqs = [
        (
            "Where can I play Lexicon Virus (詞條感染) for free?",
            f"Lexicon Virus v{data['version']} by {data['developer']} runs free in any WebGL 2 desktop or mobile browser on itch.io in English and Traditional Chinese. There is no Steam or Google Play store version yet.",
        ),
        (
            "How does the three-color rule system work?",
            f"Every unit runs a rule made of Red (Trigger), Blue (Target), and Gold (Effect). Spend 1 of your {c['compute_per_turn']} Compute per turn to Extract a tag within {c['extract_range']} tiles and Inject it into any unlocked matching-color slot at any range.",
        ),
        (
            "How many sectors, floors, bosses, and practice puzzles are in Lexicon Virus?",
            f"The public playtest campaign spans {c['sectors']} sectors ({c['floors']} floors total, {c['floors_per_sector']} per sector) ending with {m['n_bosses']} bosses—Watchdog, Forge, and Virus Core—plus {m['n_puzzles']} standalone Practice puzzles and {m['n_daily']} Daily Challenge rules.",
        ),
        (
            "How do you evolve tags in Lexicon Virus?",
            f"Give an eligible tag the Rapid affix (by drafting a duplicate capsule, using the Tag Duplicator event, or Engraving at a Shop/Rest Stop), then choose Evolve at a Rest Stop or Shop. {m['n_evolutions']} tags can evolve, including Dmg 15 to Dmg 25 and Cross to Surround.",
        ),
        (
            "Is Lexicon Virus a real computer virus or related to Lexicon.exe?",
            "No. Lexicon Virus (詞條感染) is a safe, browser-based tactical roguelike game by WailiGames on itch.io. It is unrelated to the Lexicon.exe security threat or Lexicon DJ audio software.",
        ),
        (
            "Why did my Lexicon Virus browser save disappear?",
            "Progress saves locally in your current browser storage. Return to the main menu before closing, and avoid incognito mode, blocked storage, or clearing browser site data.",
        ),
    ]

    main_html = f"""<main id="main">
  <section class="lv-hero-band">
    <div class="lv-hero-wrap">
      <div>
        <p class="lv-status-bar"><span>WEB HTML5 (ITCH.IO)</span><span>·</span><span>FREE PLAYTEST</span><span>·</span><span>v{escape(data['version'])}</span><span>·</span><span>UPDATED {escape(data['updated'])}</span></p>
        <h1>Lexicon Virus Guide &amp; Wiki</h1>
        <p class="lv-hero-lead">Complete {m['n_tags']}-tag database, {m['n_protocols']} protocol builds, {m['n_mods']} mods, {m['n_relics']} boss relics, {m['n_bosses']} boss counters, and all {m['n_puzzles']} Practice puzzle solutions for WailiGames' tactical rule-rewriting roguelike (詞條感染).</p>
        <div class="lv-rule-strip" aria-label="Example three-color rule rewrite">
          {tag_pill("RED · Turn End", "red")}
          <span class="lv-rule-op">+</span>
          {tag_pill("BLUE · Self", "blue")}
          <span class="lv-rule-op">+</span>
          {tag_pill("GOLD · Dmg 15", "gold")}
          <span class="lv-rule-op">=&gt;</span>
          <span>Guard hits itself for 15</span>
        </div>
        <div class="lv-entry-matrix" data-hub-entries>
          {''.join(tiles_html)}
        </div>
        <div class="lv-hero-actions">
          {ext_link(data["official_url"], "Play Lexicon Virus on itch.io", "btn-primary")}
          <a class="btn-secondary" href="{BASE}tags/?color=gold#tags-table">Filter all {m['n_gold']} Gold Effects</a>
        </div>
      </div>
      <div class="lv-hero-media">
        {shot_fig(f"/assets/{GAME}/hero-battle-1280.webp", "Lexicon Virus English combat grid showing a Heavy Guard targeting the Hacker for 15 damage and injectable Red, Blue, and Gold rule slots", eager=True)}
        <div class="lv-live-preview">
          <p class="lv-live-preview-title">v{escape(data['version'])} Quick Data Snapshot</p>
          <div class="lv-preview-rows">
            <div class="lv-preview-cell"><strong>{m['n_tags']} Rule Tags</strong><span>{m['n_red']} Red · {m['n_blue']} Blue · {m['n_gold']} Gold</span></div>
            <div class="lv-preview-cell"><strong>{m['n_mods']} Mods &amp; {m['n_relics']} Relics</strong><span>Max {c['mod_limit']} mod slots · Lv2 stacks</span></div>
            <div class="lv-preview-cell"><strong>{c['sectors']} Sectors · {c['floors']} Floors</strong><span>{c['compute_per_turn']} Compute · {c['free_moves']} free moves</span></div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section class="lv-band" id="sectors">
    <h2>3 Sectors &amp; Boss Quick Counter Rail</h2>
    <p>Each sector runs {c['floors_per_sector']} floors from left to right with fork choices (Event, Elite, Battle, Shop, Rest Stop) ending at a two-phase Boss. System Crash starts on Turn {c['crash_turn_normal']} in normal battles and Turn {c['crash_turn_boss']} in boss fights.</p>
    <div class="lv-sector-rail">{''.join(sector_cards)}</div>
  </section>

  <section class="lv-band" id="protocols">
    <h2>All {m['n_protocols']} Protocols Overview</h2>
    <p>Protocols set your starting HP, Magazine capsule, and opening Mods. Clear runs to climb from Infection 0 to Infection {m['n_infections'] - 1}.</p>
    <div class="card-grid">{''.join(proto_cards)}</div>
  </section>

  <section class="lv-band" id="updates">
    <h2>Latest Version &amp; Hub Updates</h2>
    <ul class="lv-updates-list">
      <li><span class="lv-update-date">{escape(data['updated'])}</span><span>Launched the complete Megabonk.org Lexicon Virus hub with all {m['n_tags']} tags, {m['n_mods']} mods, {m['n_relics']} relics, {m['n_bosses']} bosses, and {m['n_puzzles']} practice puzzle solutions.</span><a href="{BASE}tags/">Open Tags DB →</a></li>
      <li><span class="lv-update-date">{escape(data['release_date'])}</span><span>WailiGames released public browser playtest v{escape(data['version'])} on itch.io with {c['sectors']} sectors, {c['floors']} floors, {m['n_bosses']} bosses, {m['n_puzzles']} practice puzzles, and EN/繁體中文 support.</span>{ext_link(data["devlog_url"], "Read official devlog →")}</li>
      <li><span class="lv-update-date">{escape(data['updated'])}</span><span>Added Traditional Chinese (繁體中文) beginner guide covering 《詞條感染》 controls, rule colors, and boss counters.</span><a href="{BASE}zh-hant/beginners-guide/">開啟繁中入門 →</a></li>
    </ul>
  </section>

  <section class="lv-band" id="overview">
    <h2>What Is Lexicon Virus?</h2>
    <p>Lexicon Virus (詞條感染) is a turn-based grid roguelike by {escape(data['developer'])} built in Godot 4 for WebGL 2 browsers. Instead of playing static attack cards, every enemy, neutral object, and the Hacker operates on a three-slot rule sentence. Stealing one word—such as lifting [Self] from a Repair Drone and injecting it into a Heavy Guard—flips lethal attacks into instant chain reactions.</p>
  </section>

  <div class="lv-band">
    {faq_block(faqs)}
  </div>
</main>"""

    title = "Lexicon Virus Guide & Wiki — Tags, Bosses & Builds"
    desc = (
        f"Lexicon Virus v{data['version']} wiki & guide: all {m['n_tags']} rule tags, {m['n_protocols']} protocol builds, "
        f"{m['n_mods']} mods, {m['n_relics']} relics, {m['n_bosses']} boss counters, and {m['n_puzzles']} puzzle solutions."
    )
    return shell(BASE, title, desc, main_html, f"/assets/{GAME}/hero-battle-1280.webp", data, data_format="hub", is_hub=True), faqs


def build_tags(data: dict, m: dict):
    c = data["constants"]
    red_opts = []
    blue_opts = []
    gold_opts = []
    rows = []
    for t in data["tags"]:
        if t["color"] == "red":
            sel = " selected" if t["slug"] == "turn-end" else ""
            red_opts.append(f'<option value="{t["slug"]}" data-phrase="{escape(t["phrase"], quote=True)}"{sel}>{escape(t["name"])} ({escape(t["zh"])})</option>')
        elif t["color"] == "blue":
            sel = " selected" if t["slug"] == "self" else ""
            blue_opts.append(f'<option value="{t["slug"]}" data-phrase="{escape(t["phrase"], quote=True)}"{sel}>{escape(t["name"])} ({escape(t["zh"])})</option>')
        else:
            sel = " selected" if t["slug"] == "dmg-15" else ""
            gold_opts.append(f'<option value="{t["slug"]}" data-phrase="{escape(t["phrase"], quote=True)}"{sel}>{escape(t["name"])} ({escape(t["zh"])})</option>')

        evo_txt = f'Evolves to {t["evolves_to"]}' if t["evolves_to"] else (f'From {t["evolves_from"]} (Rapid)' if t["evolves_from"] else "—")
        t_ico = row_icon(f"/assets/{GAME}/icons/tag-{t['color']}.webp")
        rows.append(
            f'<tr id="tag-{t["slug"]}" data-slug="{t["slug"]}" data-name="{escape(t["name"], quote=True)}" data-primary="{t["color"]}" data-secondary="{escape(t["source"], quote=True)}">'
            f'<td><span class="row-head">{t_ico}<span>{tag_pill(t["name"], t["color"])}<br><small>{escape(t["zh"])}</small></span></span></td>'
            f'<td>{escape(t["slot"])}</td>'
            f'<td>{escape(t["source"])}</td>'
            f'<td>{escape(t["desc"])}</td>'
            f'<td>{escape(t["usage"])}</td>'
            f'<td>{escape(evo_txt)}</td>'
            f'</tr>'
        )

    evo_rows = []
    for ev in data["evolutions"]:
        evo_rows.append(
            f'<tr>'
            f'<td>{tag_pill(ev["base"], ev["color"])} ({escape(ev["base_zh"])})</td>'
            f'<td>{tag_pill(ev["evolved"], ev["color"])} ({escape(ev["evolved_zh"])})</td>'
            f'<td>{escape(ev["upgrade"])}</td>'
            f'</tr>'
        )

    affix_cards = []
    for af in data["affixes"]:
        affix_cards.append(
            f'<div class="info-card"><h3>{tag_pill(af["name"], "cyan")} {escape(af["zh"])}</h3>'
            f'<p>{escape(af["effect"])}</p>'
            f'<p><strong>How to get:</strong> {escape(af["how_to_get"])}</p></div>'
        )

    blue_special = [f"{t['source']} {t['name']}" for t in data["tags"] if t["color"] == "blue" and t["source"] in ("Evolved", "Boss")]
    blue_note = f" (including {', '.join(blue_special)})" if blue_special else ""
    faqs = [
        (
            "How many total rule tags exist in Lexicon Virus?",
            f"Version {data['version']} contains {m['n_tags']} rule tags: {m['n_red']} Red Triggers, {m['n_blue']} Blue Targets{blue_note}, and {m['n_gold']} Gold Effects (including {m['n_gold_evolved']} evolved effects and {m['n_gold_boss']} Boss-exclusive gold tags).",
        ),
        (
            "How long do injected tags last on enemies versus yourself?",
            f"Injected tags last {c['enemy_inject_durability']} turn on enemies and {c['ally_inject_durability']} turns on you or neutral units. The Long affix adds +2 durability, while Longevity Coil and Symbiote extend enemy duration further.",
        ),
        (
            "How do you unlock the Mutate tag permanently?",
            "In Sector 3 (Floor 24), destroy the Crusher claw to unlock Virus Core's Gold Effect slot, extract [Mutate] into your chamber, and win the run. Mutate then enters future reward pools permanently.",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Lexicon Virus Tags Database &amp; Rule Builder</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])}</p>
  <div class="answer-box">
    <p>Lexicon Virus has <strong>{m['n_tags']} rule tags</strong> ({m['n_red']} Red Triggers, {m['n_blue']} Blue Targets, {m['n_gold']} Gold Effects), <strong>{m['n_affixes']} affixes</strong> (Rapid, Long, Eco), and <strong>{m['n_evolutions']} Rapid evolutions</strong>. Extract any unlocked tag within {c['extract_range']} tiles (1 Compute) and inject it into a matching-color slot at any distance.</p>
  </div>
  <nav class="toc-bar" aria-label="On this page">
    <a href="#rule-builder">3-Slot Rule Builder</a>
    <a href="#tags-table">All {m['n_tags']} Tags Table</a>
    <a href="#evolutions">All {m['n_evolutions']} Evolutions</a>
    <a href="#affixes">Affixes (Rapid / Long / Eco)</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="rule-builder" class="tool-panel">
    <h2>Interactive 3-Slot Rule Builder</h2>
    <p>Combine any Red Trigger, Blue Target, and Gold Effect to preview the exact rule sentence and injection durability.</p>
    <div class="filter-bar">
      <div class="filter-field"><label for="rb-red">Red · Trigger</label><select id="rb-red">{''.join(red_opts)}</select></div>
      <div class="filter-field"><label for="rb-blue">Blue · Target</label><select id="rb-blue">{''.join(blue_opts)}</select></div>
      <div class="filter-field"><label for="rb-gold">Gold · Effect</label><select id="rb-gold">{''.join(gold_opts)}</select></div>
      <div class="filter-field"><label for="rb-host">Target Host</label><select id="rb-host"><option value="enemy">Enemy unit (1-turn durability)</option><option value="player">Yourself / Neutral (3-turn durability)</option></select></div>
    </div>
    <div class="rule-preview-box">
      <div class="rule-sentence" id="rb-sentence">At the end of every turn, deal 15 damage to itself.</div>
      <p class="rule-meta" id="rb-meta">Injection durability on enemy: 1 turn (3 turns with Long affix).</p>
    </div>
  </section>

  {shot_fig(f"/assets/{GAME}/crop-rule-slots.webp", "Lexicon Virus injectable Red Trigger, Blue Target, and Gold Effect rule slots above the two-slot Chamber and Magazine", eager=True, compact=True)}

  <section id="tags-section">
    <h2>All {m['n_tags']} Rule Tags (Filterable)</h2>
    <div class="tool-panel" data-table-id="tags-table" data-item-label="tags" data-param-primary="color" data-param-slug="tag">
      <div class="chip-row" role="group" aria-label="Quick color filter">
        <button type="button" class="chip-btn is-active" data-chip="all" aria-pressed="true">All ({m['n_tags']})</button>
        <button type="button" class="chip-btn" data-chip="red" aria-pressed="false">Red Triggers ({m['n_red']})</button>
        <button type="button" class="chip-btn" data-chip="blue" aria-pressed="false">Blue Targets ({m['n_blue']})</button>
        <button type="button" class="chip-btn" data-chip="gold" aria-pressed="false">Gold Effects ({m['n_gold']})</button>
      </div>
      <div class="filter-bar">
        <div class="filter-field"><label for="tag-search">Search tags (EN / 繁中 / effect)</label><input id="tag-search" type="search" data-filter="search" placeholder="e.g. Self, Blast, Drain, 自爆"></div>
        <div class="filter-field"><label for="tag-color">Slot Color</label><select id="tag-color" data-filter="primary"><option value="all">All colors</option><option value="red">Red (Trigger)</option><option value="blue">Blue (Target)</option><option value="gold">Gold (Effect)</option></select></div>
        <div class="filter-field"><label for="filter-tag-source">Source Pool</label><select id="filter-tag-source" data-filter="secondary"><option value="all">All sources</option><option value="Standard">Standard</option><option value="Reward">Reward only</option><option value="Evolved">Evolved only</option><option value="Boss">Boss only</option></select></div>
        <div class="filter-field"><label for="tag-sort">Sort by</label><select id="tag-sort" data-filter="sort"><option value="default">Slot order</option><option value="name-asc">Name A-Z</option><option value="name-desc">Name Z-A</option><option value="group">Color group</option></select></div>
        <button type="button" class="btn-secondary" data-action="reset">Reset</button>
      </div>
      <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_tags']} of {m['n_tags']} tags</p>
    </div>
    <div class="table-wrap">
      <table class="data-table" id="tags-table">
        <thead><tr><th>Tag (EN / 繁中)</th><th>Slot</th><th>Source</th><th>Exact Rule Effect</th><th>Best Tactical Use</th><th>Evolution</th></tr></thead>
        <tbody>
          {''.join(rows)}
          <tr class="empty-row" hidden><td colspan="6">No tags match the current filter. Click Reset to show all {m['n_tags']} tags.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="evolutions">
    <h2>All {m['n_evolutions']} Tag Evolutions</h2>
    <p>Tags cannot evolve directly from base copies. First apply the <strong>Rapid</strong> affix (2 uses per battle), then select <strong>Evolve</strong> at a Rest Stop or Shop Engrave menu (40 bits). Evolved tags keep Rapid and never appear as raw battle rewards.</p>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Base Tag (+ Rapid)</th><th>Evolved Tag</th><th>Upgrade Jump</th></tr></thead>
        <tbody>{''.join(evo_rows)}</tbody>
      </table>
    </div>
  </section>

  <section id="affixes">
    <h2>All {m['n_affixes']} Magazine Affixes</h2>
    <div class="card-grid-3">{''.join(affix_cards)}</div>
    <p>Note: Boss-exclusive tags (<strong>Bite</strong>, <strong>Forge</strong>, <strong>Mutate</strong>) can be used once per battle and cannot be implanted, evolved, or engraved with affixes. Ready to pair these tags with optimal setups? Check our <a href="{BASE}builds/">Protocols &amp; Best Builds</a> or <a href="{BASE}mods-and-relics/">Mods &amp; Relics database</a>.</p>
  </section>

  {faq_block(faqs)}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = f"Lexicon Virus Tags List ({m['n_tags']}) & Rule Builder"
    desc = (
        f"Filter all {m['n_tags']} Lexicon Virus Red, Blue, and Gold tags, test rules in the 3-slot builder, "
        f"and check all {m['n_evolutions']} Rapid tag evolutions and affixes."
    )
    return shell(f"{BASE}tags/", title, desc, main_html, f"/assets/{GAME}/crop-rule-slots.webp", data, data_format="database", has_tools=True), faqs


def build_builds(data: dict, m: dict):
    proto_opts = []
    proto_cards_top = []
    proto_details = []
    for pr in data["protocols"]:
        proto_opts.append(
            f'<option value="{pr["slug"]}" data-hp="{pr["hp"]}" data-moves="{pr["moves"]}" data-compute="{pr["compute"]}">'
            f'{escape(pr["name"])} ({pr["hp"]} HP)</option>'
        )
        mag = ", ".join(pr["magazine"]) if pr["magazine"] else "None"
        smods = ", ".join(pr["starting_mods"]) if pr["starting_mods"] else "None"
        hp_lbl = f"{pr['hp']} HP"
        mv_lbl = f"{pr['moves']} Moves/Turn"
        rl_lbl = f"Rule: {pr['starting_rule']}"
        proto_cards_top.append(
            f'<div class="loadout-mini">'
            f'<a href="#{pr["slug"]}">{escape(pr["name"])}</a>'
            f'<span>{pr["hp"]} HP · {escape(mag)}</span>'
            f'</div>'
        )
        proto_details.append(
            f'<article id="{pr["slug"]}" class="protocol-card">'
            f'<h3>{escape(pr["name"])} ({escape(pr["zh"])}) — {escape(pr["unlock"])}</h3>'
            f'<div class="stat-strip">{tag_pill(hp_lbl, "cyan")}{tag_pill(mv_lbl, "blue")}{tag_pill(rl_lbl, "red")}</div>'
            f'<p><strong>Core Tags:</strong> {escape(", ".join(pr["best_tags"]))}</p>'
            f'<p><strong>Priority Mods:</strong> {escape(", ".join(pr["best_mods"]))} · <strong>Best Relics:</strong> {escape(", ".join(pr["best_relics"]))}</p>'
            f'<ol class="steps-list">'
            f'<li><strong>Sector 1 (Floors 1-8):</strong> {escape(pr["early_plan"])}</li>'
            f'<li><strong>Sector 2 (Floors 9-16):</strong> {escape(pr["mid_plan"])}</li>'
            f'<li><strong>Sector 3 (Floors 17-24):</strong> {escape(pr["late_plan"])}</li>'
            f'</ol>'
            f'<p><strong>Common mistake:</strong> {escape(pr["mistake"])}</p>'
            f'</article>'
        )

    mod_opts = ['<option value="none">— Empty mod slot —</option>']
    for md in data["mods"]:
        mod_opts.append(f'<option value="{md["slug"]}">{escape(md["name"])} ({escape(md["category"])})</option>')
    mod_opts_s = "".join(mod_opts)

    inf_opts = [f'<option value="{lv["level"]}">Infection {lv["level"]}</option>' for lv in data["infection_levels"]]
    inf_rows = []
    for lv in data["infection_levels"]:
        inf_rows.append(
            f'<tr><td>{tag_pill(lv["name"], "violet" if lv["level"] >= 3 else "cyan")}</td>'
            f'<td>{escape(lv["effect"])}</td><td>{escape(lv["tip"])}</td></tr>'
        )

    unlock_summary = "; ".join(f"{pr['name']} ({pr['unlock']})" for pr in data["protocols"]) + "."
    faqs = [
        (
            "Which Protocol is best for your first Lexicon Virus clear?",
            "Standard Protocol (50 HP + Dmg 15) is the safest starter because it gives the highest HP pool and adapts smoothly into whichever Starter Kit drops after Floor 1. Once unlocked, Demolition Protocol clears Sector 1-2 fastest.",
        ),
        (
            f"How do you unlock all {m['n_protocols']} Protocols in Lexicon Virus?",
            unlock_summary,
        ),
        (
            "Does Shield 10 work well on Mirror Protocol?",
            "Be careful with Shield on Mirror Protocol: damage completely absorbed by Shield does not count as taking damage, so it will NOT trigger Mirror's When Hit counter rule. Use Shock Shell (-2/-4 damage) plus Self-Repair or Drain 10 instead.",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Lexicon Virus Best Builds, Protocols &amp; Infection Guide</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])}</p>
  <div class="answer-box">
    <p>Every run starts with 1 of <strong>{m['n_protocols']} Protocols</strong> and pivots on Floor 1's <strong>Starter Kit</strong> (1 tag + 1 matching Mod). Below are all {m['n_protocols']} protocol setups, an interactive Synergy Checker, and Infection 0-{m['n_infections']-1} adjustments.</p>
  </div>
  <div class="loadout">
    {''.join(proto_cards_top)}
  </div>

  <section id="synergy-checker" class="tool-panel">
    <h2>Interactive Protocol &amp; Mod Synergy Checker</h2>
    <nav class="toc-bar" aria-label="On this page">
      <a href="#synergy-checker">Protocol Synergy Checker</a>
      <a href="#starter-kits">Floor 1 Starter Kits</a>
      <a href="#protocol-guides">All {m['n_protocols']} Protocol Routes</a>
      <a href="#infection-levels">Infection 0-{m['n_infections']-1} Table</a>
      <a href="#faq">FAQ</a>
    </nav>
    <p>Pick a Protocol, Infection level, and up to 3 unique Mods to check your exact starting HP, moves, resets, and synergy warnings.</p>
    <div class="checker-grid">
      <div class="filter-field"><label for="sc-protocol">Protocol</label><select id="sc-protocol">{''.join(proto_opts)}</select></div>
      <div class="filter-field"><label for="sc-infection">Infection Level</label><select id="sc-infection">{''.join(inf_opts)}</select></div>
      <div class="filter-field"><label for="sc-mod-1">Mod Slot 1</label><select id="sc-mod-1">{mod_opts_s}</select></div>
      <div class="filter-field"><label for="sc-mod-2">Mod Slot 2</label><select id="sc-mod-2">{mod_opts_s}</select></div>
      <div class="filter-field"><label for="sc-mod-3">Mod Slot 3</label><select id="sc-mod-3">{mod_opts_s}</select></div>
    </div>
    <div class="checker-summary">
      <p id="sc-stats"><strong>Starting HP: 50 | Free Moves/Turn: 2 | Base Compute: 3 | Battle Resets: 3 | Rest Stop Heal: 15 HP</strong></p>
      <p id="sc-notes">Select up to 3 unique mods to test stat changes and protocol synergies.</p>
      <p id="sc-warn" class="checker-warn" hidden></p>
    </div>
  </section>

  <section id="starter-kits">
    <h2>Floor 1 Starter Kits (Set Your Run Direction)</h2>
    <p>Clearing Floor 1 offers a 1-of-3 Starter Kit pairing a Red Trigger, Blue Target, or Gold Effect with a synergistic Mod. Match the kit to your Protocol or recycle unwanted choices for +10 bits.</p>
    {shot_fig(f"/assets/{GAME}/starter-kits-1280.webp", "Post-battle Starter Kit screen offering three color-coded tag and mod pairings after Floor 1", eager=True)}
    <div class="shot-grid">
      {shot_fig(f"/assets/{GAME}/crop-starter-onmove.webp", "Red Trigger Starter Kit pairing On Move with Sprint Module for 3 free moves per turn")}
      {shot_fig(f"/assets/{GAME}/crop-starter-weakest.webp", "Blue Target Starter Kit pairing Weakest Foe with Execute Protocol for +10 damage against low-HP enemies")}
      {shot_fig(f"/assets/{GAME}/crop-starter-shield.webp", "Gold Effect Starter Kit pairing Shield 10 with Shock Shell for flat damage reduction")}
    </div>
  </section>

  <section id="protocol-guides">
    <h2>Detailed Routes for All {m['n_protocols']} Protocols</h2>
    <div class="card-grid">{''.join(proto_details)}</div>
    <div class="shot-grid-2">
      {shot_fig(f"/assets/{GAME}/crop-shop-cards.webp", "Sector 1 Shop showing Capsules, Implants, Compute Warhead, Thorn Shell, and Magazine Capacity expansion")}
      {shot_fig(f"/assets/{GAME}/crop-rule-slots.webp", "Hacker injectable three-color self-rule slots used by Implants and Mirror Protocol")}
    </div>
    <div class="shot-grid-2">
      {shot_fig(f"/assets/{GAME}/crop-compute-bar.webp", "Bottom HUD showing Hacker HP bar, 3 Compute pips, 2 Move pips, Mods count, and End Turn shortcut")}
      {shot_fig(f"/assets/{GAME}/crop-vira-terminal.webp", "VIRA.exe terminal panel displaying run infection percentage and build recommendations")}
    </div>
  </section>

  <section id="infection-levels">
    <h2>Infection Levels 0-{m['n_infections']-1} (Stacking Difficulty)</h2>
    <p>Beating a run unlocks the next Infection tier. Higher Infection effects stack with every lower tier.</p>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Level</th><th>Added Modifier</th><th>Build Adjustment</th></tr></thead>
        <tbody>{''.join(inf_rows)}</tbody>
      </table>
    </div>
    <p>Need exact Lv2 Mod numbers or Boss Relic tradeoffs? Open the <a href="{BASE}mods-and-relics/">Mods, Relics &amp; Events database</a> or review <a href="{BASE}bosses/">all {m['n_bosses']} Boss counters</a>.</p>
  </section>

  {faq_block(faqs)}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = f"Lexicon Virus Best Builds & {m['n_protocols']} Protocols Guide"
    desc = (
        f"Best builds for all {m['n_protocols']} Lexicon Virus protocols (Standard, Demolition, Mirror, Resonance, Gale), "
        f"interactive Mod Synergy Checker, and Infection 0-{m['n_infections']-1} tips."
    )
    return shell(f"{BASE}builds/", title, desc, main_html, f"/assets/{GAME}/starter-kits-1280.webp", data, data_format="build", has_tools=True), faqs


def build_mods_relics(data: dict, m: dict):
    c = data["constants"]
    cats = []
    for md in data["mods"]:
        if md["category"] not in cats:
            cats.append(md["category"])

    cat_opts = ['<option value="all">All categories</option>'] + [f'<option value="{escape(ct, quote=True)}">{escape(ct)}</option>' for ct in cats]
    cat_chips = [f'<button type="button" class="chip-btn is-active" data-chip="all" aria-pressed="true">All ({m["n_mods"]})</button>']
    for ct in cats:
        cnt = sum(1 for md in data["mods"] if md["category"] == ct)
        cat_chips.append(f'<button type="button" class="chip-btn" data-chip="{escape(ct, quote=True)}" aria-pressed="false">{escape(ct)} ({cnt})</button>')

    mod_ico_map = {
        "Demolition": f"/assets/{GAME}/icons/mod-warhead.webp",
        "Collision": f"/assets/{GAME}/icons/mod-defense.webp",
        "Chain": f"/assets/{GAME}/icons/mod-thorn.webp",
        "Attack": f"/assets/{GAME}/icons/mod-attack.webp",
        "Inject & Chamber": f"/assets/{GAME}/icons/mod-mag.webp",
        "Movement": f"/assets/{GAME}/icons/mod-move.webp",
        "Economy & Safety": f"/assets/{GAME}/icons/mod-mag.webp",
    }
    mod_rows = []
    for md in data["mods"]:
        m_ico = row_icon(mod_ico_map.get(md["category"], f"/assets/{GAME}/icons/mod-attack.webp"))
        mod_rows.append(
            f'<tr id="mod-{md["slug"]}" data-slug="{md["slug"]}" data-name="{escape(md["name"], quote=True)}" data-primary="{escape(md["category"], quote=True)}" data-secondary="all">'
            f'<td><span class="row-head">{m_ico}<span><strong>{escape(md["name"])}</strong><br><small>{escape(md["zh"])}</small></span></span></td>'
            f'<td>{tag_pill(md["category"], "cyan")}</td>'
            f'<td>{escape(md["lv1"])}</td>'
            f'<td>{escape(md["lv2"])}</td>'
            f'<td>{escape(md["synergy"])}</td>'
            f'</tr>'
        )

    relic_rows = []
    for rl in data["boss_relics"]:
        relic_rows.append(
            f'<tr id="relic-{rl["slug"]}">'
            f'<td><strong>{escape(rl["name"])}</strong><br><small>{escape(rl["zh"])}</small></td>'
            f'<td>{escape(rl["gain"])}</td>'
            f'<td>{tag_pill(rl["cost"], "red")}</td>'
            f'<td>{escape(rl["verdict"])}</td>'
            f'</tr>'
        )

    event_rows = []
    for ev in data["events"]:
        event_rows.append(
            f'<tr>'
            f'<td><strong>{escape(ev["name"])}</strong><br><small>{escape(ev["zh"])}</small></td>'
            f'<td>{escape(ev["choice"])}</td>'
            f'<td>{escape(ev["rec"])}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "How many Mods can you carry in Lexicon Virus?",
            f"You can equip up to {c['mod_limit']} passive Mods by default (or 7 with the Expansion Slot boss relic). Picking up a duplicate Mod upgrades it to Lv2 without using an extra slot.",
        ),
        (
            "Do Boss Relics take up a Mod slot?",
            f"No. All {m['n_relics']} Boss Relics last for the rest of the run without consuming a Mod slot, and you draft 1 of 3 after defeating Sector 1 Watchdog and Sector 2 Forge.",
        ),
        (
            "Which random Events are highest value?",
            "Tag Duplicator (free Rapid upgrade for Evolution), Overheating Server (25 bits for +4 Max HP and +15 HP heal), and Broken Med Pod (free 20 HP heal or 30 bits) are the highest-value events across every Protocol.",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Lexicon Virus Mods, Boss Relics &amp; Events Guide</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])}</p>
  <div class="answer-box">
    <p>Complete reference for all <strong>{m['n_mods']} passive Mods</strong> (Lv1 and Lv2 upgrades), all <strong>{m['n_relics']} Boss Relics</strong> (gain vs. red cost), and all <strong>{m['n_events']} random Events</strong>. Default cap is {c['mod_limit']} Mods; duplicates auto-upgrade to Lv2 without taking a slot.</p>
  </div>
  <nav class="toc-bar" aria-label="On this page">
    <a href="#mods-section">All {m['n_mods']} Mods (Lv1/Lv2)</a>
    <a href="#relics">All {m['n_relics']} Boss Relics</a>
    <a href="#events">All {m['n_events']} Random Events</a>
    <a href="#faq">FAQ</a>
  </nav>

  {shot_fig(f"/assets/{GAME}/shop-sector1-1280.webp", "Lexicon Virus Sector 1 Shop offering Capsules, Implants, Uncommon and Common Mods, Healing, and Magazine capacity upgrades", eager=True)}

  <section id="mods-section">
    <h2>All {m['n_mods']} Passive Mods (Lv1 &amp; Lv2 Scaling)</h2>
    <div class="tool-panel" data-table-id="mods-table" data-item-label="mods" data-param-primary="cat" data-param-slug="mod">
      <div class="chip-row" role="group" aria-label="Filter mods by category">
        {''.join(cat_chips)}
      </div>
      <div class="filter-bar">
        <div class="filter-field"><label for="mod-search">Search mods (EN / 繁中 / effect)</label><input id="mod-search" type="search" data-filter="search" placeholder="e.g. Quickdraw, Blast, Compute, 速抽"></div>
        <div class="filter-field"><label for="mod-cat">Category</label><select id="mod-cat" data-filter="primary">{''.join(cat_opts)}</select></div>
        <div class="filter-field"><label for="mod-sort">Sort by</label><select id="mod-sort" data-filter="sort"><option value="default">Category order</option><option value="name-asc">Name A-Z</option><option value="name-desc">Name Z-A</option><option value="group">Group A-Z</option></select></div>
        <button type="button" class="btn-secondary" data-action="reset">Reset</button>
      </div>
      <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_mods']} of {m['n_mods']} mods</p>
    </div>
    <div class="table-wrap">
      <table class="data-table" id="mods-table">
        <thead><tr><th>Mod (EN / 繁中)</th><th>Category</th><th>Lv1 Effect</th><th>Lv2 Upgrade</th><th>Best Synergy</th></tr></thead>
        <tbody>
          {''.join(mod_rows)}
          <tr class="empty-row" hidden><td colspan="5">No mods match the current filter. Click Reset to show all {m['n_mods']} mods.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="relics">
    <h2>All {m['n_relics']} Boss Relics (Gain vs. Tradeoff)</h2>
    <p>Offered 1 of 3 after clearing Sector 1 (Watchdog) and Sector 2 (Forge). If you extracted the boss's signature tag during the fight, you may draft that Boss Tag instead of a Relic.</p>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Boss Relic</th><th>Permanent Gain</th><th>Red Cost</th><th>When to Take</th></tr></thead>
        <tbody>{''.join(relic_rows)}</tbody>
      </table>
    </div>
  </section>

  <section id="events">
    <h2>All {m['n_events']} Random Events Decision Table</h2>
    {shot_fig(f"/assets/{GAME}/event-server-1280.webp", "Sector 1 Overheating Server event offering +4 Max HP and +15 HP heal for 25 bits")}
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Event</th><th>Exact Options</th><th>Recommended Decision</th></tr></thead>
        <tbody>{''.join(event_rows)}</tbody>
      </table>
    </div>
    <p>Test how these mods affect your HP, moves, and resets in the <a href="{BASE}builds/#synergy-checker">Protocol Synergy Checker</a> or check <a href="{BASE}tags/">all {m['n_tags']} Tags</a>.</p>
  </section>

  {faq_block(faqs)}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = f"Lexicon Virus Mods ({m['n_mods']}), Boss Relics & Events"
    desc = (
        f"Filter all {m['n_mods']} Lexicon Virus Lv1/Lv2 Mods, compare all {m['n_relics']} Boss Relics and their red costs, "
        f"and pick the best choices across all {m['n_events']} random Events."
    )
    return shell(f"{BASE}mods-and-relics/", title, desc, main_html, f"/assets/{GAME}/shop-sector1-1280.webp", data, data_format="database", has_tools=True), faqs


def build_bosses(data: dict, m: dict):
    c = data["constants"]
    boss_blocks = []
    for b in data["bosses"]:
        steps_li = "".join(f"<li>{escape(st)}</li>" for st in b["how_to_beat"])
        sec_lbl = f"Sector {b['sector']} · {b['sector_name']} ({b['sector_zh']})"
        flr_lbl = f"Floor {b['floor']}"
        bhp_lbl = f"{b['hp']} HP"
        boss_blocks.append(
            f'<article id="{b["slug"]}" class="boss-card">'
            f'<div class="stat-strip">'
            f'{tag_pill(sec_lbl, "cyan")}'
            f'{tag_pill(flr_lbl, "violet")}'
            f'{tag_pill(bhp_lbl, "red")}'
            f'</div>'
            f'<h3>{escape(b["name"])} ({escape(b["zh"])})</h3>'
            f'<p><strong>Locked Slots:</strong> {escape(", ".join(b["locked_slots"]))}</p>'
            f'<p><strong>Signature Boss Tag:</strong> {escape(b["signature_tag"])}</p>'
            f'<p><strong>Phase 1 Pattern:</strong> {escape(b["default_rule"])}</p>'
            f'<p><strong>Phase 2 — {escape(b["phase2_name"])}:</strong> {escape(b["phase2_detail"])}</p>'
            f'<ol class="steps-list">{steps_li}</ol>'
            f'</article>'
        )

    unit_rows = []
    for u in data["units"]:
        uslug = re.sub(r"[^a-z0-9]+", "-", u["name"].lower()).strip("-")
        unit_rows.append(
            f'<tr id="unit-{uslug}" data-slug="{uslug}" data-primary="{escape(u["faction"], quote=True)}" data-secondary="all">'
            f'<td><strong>{escape(u["name"])}</strong><br><small>{escape(u["zh"])}</small></td>'
            f'<td>{tag_pill(u["faction"], "red" if u["faction"] == "Enemy" else "cyan")}</td>'
            f'<td>{u["hp"]} HP · ◇{u["range"]}</td>'
            f'<td>{escape(u["locks"])}</td>'
            f'<td>{escape(u["rule"])}</td>'
            f'<td>{escape(u["counter"])}</td>'
            f'</tr>'
        )

    faqs = [
        (
            "How do you beat Watchdog on Floor 8?",
            "On even (Bite) turns, stand still 3 or more tiles away: each tile you move gives Watchdog +1 chase distance (Hunt) and adds +5 to Bite's target-movement bonus damage (10 base, up to 25 max). Watchdog only locks Red, so rewrite its Blue Target to Self or blast it with nearby Mines and Powder Kegs.",
        ),
        (
            "Which part should you destroy first against Sector 2 Forge?",
            "Destroy the 20 HP Coolant Tank first. Breaking it stops adjacent part healing, immediately deals 15 HP to Furnace Core, and triggers permanent Overheat (-10 HP/turn to Furnace Core, ignoring Shield).",
        ),
        (
            "How do you counter Virus Core's Devour mechanic on Floor 24?",
            "Keep your Chamber empty at end of turn so Virus Core cannot eat offensive tags for +5 HP each. As a deliberate counter, you can feed it [Heal 10/20] or [Shield 10/20] once each harmlessly while breaking Gripper (unlocks Blue) and Crusher (unlocks Gold).",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Lexicon Virus Bosses &amp; All {m['n_units']} Unit Counters</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])}</p>
  <div class="answer-box">
    <p>Lexicon Virus spans <strong>{c['sectors']} sectors ({c['floors']} floors)</strong> guarded by <strong>{m['n_bosses']} two-phase Bosses</strong>: Watchdog (Floor 8), Forge / Furnace Core (Floor 16), and Virus Core (Floor 24). Boss damage caps at the white HP tick to trigger Phase 2 on the next turn; System Crash starts on Turn {c['crash_turn_boss']}.</p>
  </div>
  {shot_fig(f"/assets/{GAME}/crop-sector-map.webp", "Sector 1 Firewall 8-floor node progression map leading through Battle, Event, Shop, Elite, and Rest Stop to Boss Watchdog", eager=True)}
  <nav class="toc-bar" aria-label="On this page">
    <a href="#watchdog">Floor 8: Watchdog</a>
    <a href="#forge">Floor 16: Forge</a>
    <a href="#virus-core">Floor 24: Virus Core</a>
    <a href="#unit-counters">All {m['n_units']} Unit Counters</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="boss-walkthroughs">
    <h2>All {m['n_bosses']} Sector Boss Strategies</h2>
    <div class="card-grid">{''.join(boss_blocks)}</div>
    {shot_fig(f"/assets/{GAME}/crop-plan-preview.webp", "After End Turn plan preview panel showing numbered action order and HP forecast before ending turn")}
  </section>

  <section id="unit-counters">
    <h2>All {m['n_units']} Enemies &amp; Neutral Objects ({m['n_enemies']} Enemies · {m['n_neutrals']} Neutrals)</h2>
    <p>Note: Elite enemies have higher HP and two locked slots (check which slot remains open before planning an Extract/Inject). Use the filter below to look up any unit's default rule and fastest counter.</p>
    <div class="tool-panel" data-table-id="units-table" data-item-label="units" data-param-primary="faction" data-param-slug="unit">
      <div class="chip-row" role="group" aria-label="Filter units by faction">
        <button type="button" class="chip-btn is-active" data-chip="all" aria-pressed="true">All ({m['n_units']})</button>
        <button type="button" class="chip-btn" data-chip="Enemy" aria-pressed="false">Enemies ({m['n_enemies']})</button>
        <button type="button" class="chip-btn" data-chip="Neutral" aria-pressed="false">Neutral Objects ({m['n_neutrals']})</button>
      </div>
      <div class="filter-bar">
        <div class="filter-field"><label for="unit-search">Search unit (EN / 繁中 / rule)</label><input id="unit-search" type="search" data-filter="search" placeholder="e.g. Sniper, Railgun, Bomber, 火藥桶"></div>
        <div class="filter-field"><label for="unit-faction">Faction</label><select id="unit-faction" data-filter="primary"><option value="all">All factions</option><option value="Enemy">Enemy</option><option value="Neutral">Neutral</option></select></div>
        <button type="button" class="btn-secondary" data-action="reset">Reset</button>
      </div>
      <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_units']} of {m['n_units']} units</p>
    </div>
    <div class="table-wrap">
      <table class="data-table" id="units-table">
        <thead><tr><th>Unit (EN / 繁中)</th><th>Faction</th><th>HP &amp; Range</th><th>Locks</th><th>Default Rule</th><th>Best Counter</th></tr></thead>
        <tbody>
          {''.join(unit_rows)}
          <tr class="empty-row" hidden><td colspan="6">No units match the current filter. Click Reset to show all {m['n_units']} units.</td></tr>
        </tbody>
      </table>
    </div>
    <p>Stuck on a practice puzzle before challenging Sector 1? Check all <a href="{BASE}puzzles/">{m['n_puzzles']} Practice Puzzle solutions</a> or inspect every tag in the <a href="{BASE}tags/">Tags Database</a>.</p>
  </section>

  {faq_block(faqs)}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = f"Lexicon Virus Bosses ({m['n_bosses']}) & Unit Counters"
    desc = (
        f"How to beat all {m['n_bosses']} Lexicon Virus bosses (Watchdog, Forge, Virus Core) across 3 sectors, "
        f"plus default rules and counters for all {m['n_units']} enemies and neutral objects."
    )
    return shell(f"{BASE}bosses/", title, desc, main_html, f"/assets/{GAME}/crop-sector-map.webp", data, data_format="location", has_tools=True), faqs


def build_puzzles(data: dict, m: dict):
    toc_links = [f'<a href="#{pz["slug"]}">{escape(pz["id"])}: {escape(pz["name"])}</a>' for pz in data["puzzles"]]
    cards = []
    for pz in data["puzzles"]:
        step_items = "".join(f"<li>{escape(st)}</li>" for st in pz["steps"])
        unit_rows = "".join(
            f'<tr><td>{escape(u["id"])} · {escape(u["name"])} ({escape(u["zh"])})</td><td>{escape(u["pos"])}</td><td>{u["hp"]}</td><td>{escape(u["rule"])}</td><td>{escape(u["locks"])}</td></tr>'
            for u in pz["units"]
        )
        ch_txt = ", ".join(pz["starting_chamber"]) if pz["starting_chamber"] else "Empty"
        st_lbl = f"{len(pz['steps'])} steps"
        cards.append(
            f'<article id="{pz["slug"]}" class="puzzle-card">'
            f'<div class="stat-strip">{tag_pill(pz["id"], "cyan")}{tag_pill(f"Chamber: {ch_txt}", "gold")}{tag_pill(st_lbl, "violet")}</div>'
            f'<h3>{escape(pz["name"])} ({escape(pz["zh"])}) — {escape(pz["subtitle"])}</h3>'
            f'<p>{escape(pz["brief"])}</p>'
            f'<ol class="steps-list">{step_items}</ol>'
            f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Unit</th><th>Coord (X,Y)</th><th>HP</th><th>Starting Rule</th><th>Locks</th></tr></thead><tbody>{unit_rows}</tbody></table></div>'
            f'</article>'
        )

    faqs = [
        (
            "How do grid coordinates work in the Practice puzzle solutions?",
            "Grid coordinates are zero-indexed (X, Y) starting from (0, 0) at the top-left corner: X increases left-to-right across columns and Y increases top-to-bottom down rows.",
        ),
        (
            "Do Practice puzzles affect my main campaign run or resets?",
            "No. Practice mode tracks its own star progress separately and gives unlimited free Undo and Reset actions without overwriting your active 24-floor run save.",
        ),
        (
            "Why is a Practice level still locked?",
            f"The {m['n_puzzles']} Practice puzzles unlock sequentially—clear the previous level once to unlock the next puzzle up through L{m['n_puzzles']} Virus Core.",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Lexicon Virus Practice Puzzles (L1–L{m['n_puzzles']}) Solutions</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])}</p>
  <div class="answer-box">
    <p>Exact step-by-step solutions for all <strong>{m['n_puzzles']} Practice mode puzzles</strong> (L1 Push through L{m['n_puzzles']} Virus Core), verified directly from the v{escape(data['version'])} level definitions. Coordinates (X, Y) count from (0, 0) at the top-left tile.</p>
  </div>
  {shot_fig(f"/assets/{GAME}/crop-board-tactics.webp", "5x5 combat board in Lexicon Virus showing cyan move tiles, -15 predicted damage badges, and target lines", eager=True, compact=True)}

  <section id="solutions">
    <h2>Step-by-Step Solutions (L1–L{m['n_puzzles']})</h2>
    <nav class="toc-bar" aria-label="Jump to puzzle">
      {''.join(toc_links)}
    </nav>
    <div class="card-grid">{''.join(cards)}</div>
    {shot_fig(f"/assets/{GAME}/hero-battle-800.webp", "Full tactical board and right-hand rule slots panel used to preview puzzle chains before pressing End Turn")}
    <p>Cleared all {m['n_puzzles']} puzzles? Jump into a full 24-floor run with our <a href="{BASE}builds/">{m['n_protocols']} Protocol Build Routes</a> or prepare for Floor 8 Watchdog in the <a href="{BASE}bosses/">Boss Counter Guide</a>.</p>
  </section>

  {faq_block(faqs)}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = f"Lexicon Virus Practice Puzzles (L1-L{m['n_puzzles']}) Solutions"
    desc = (
        f"Exact step-by-step coordinate solutions for all {m['n_puzzles']} Lexicon Virus Practice puzzles "
        f"(L1 Push to L{m['n_puzzles']} Virus Core) with starting rules and locked slots."
    )
    return shell(f"{BASE}puzzles/", title, desc, main_html, f"/assets/{GAME}/crop-board-tactics.webp", data, data_format="location"), faqs


def build_beginners_en(data: dict, m: dict):
    c = data["constants"]
    daily_rows = "".join(
        f'<tr><td><strong>{escape(dr["name"])}</strong> ({escape(dr["zh"])})</td><td>{escape(dr["effect"])}</td></tr>'
        for dr in data["daily_rules"]
    )
    faqs = [
        (
            "Can you play Lexicon Virus on a phone or tablet?",
            "Yes. Open the itch.io page in a WebGL 2 mobile browser, rotate your phone to landscape, use the right-hand zoom arrows to focus quadrants, and tap the fit button to view the full board.",
        ),
        (
            "Why can I not move after pushing, extracting, or injecting?",
            f"By default you get {c['free_moves']} free moves per turn, and acting locks movement for the rest of that turn. Move into extraction range ({c['extract_range']} tiles) first, then spend your {c['compute_per_turn']} Compute.",
        ),
        (
            "What happens when System Crash triggers?",
            f"System Crash begins on Turn {c['crash_turn_normal']} in regular battles and Turn {c['crash_turn_boss']} in Boss fights. All range limits vanish, and every unit loses 10%, 20%, 30%... of max HP per turn (enemies first; bosses take half; neutral objects are unaffected; Shield cannot block it).",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Lexicon Virus Beginner Guide, Controls &amp; Saves</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])} · <a href="{BASE}zh-hant/beginners-guide/">繁體中文版入門指南 →</a></p>
  <div class="answer-box">
    <p>First 15 minutes in Lexicon Virus (詞條感染) — do these 6 things in order:</p>
    <ol class="steps-list">
      <li>Launch the free browser build on {ext_link(data["official_url"], "itch.io")} and pick English or 繁體中文 (requires WebGL 2).</li>
      <li>Move onto cyan tiles first ({c['free_moves']} free moves/turn) before spending any of your {c['compute_per_turn']} Compute on Push, Extract, or Inject.</li>
      <li>Turn on <strong>Preview (V)</strong> and <strong>Danger Zone (E)</strong> so every tile shows exact HP loss before you press End Turn (Space).</li>
      <li>Extract [Self] from Repair Drones or Medics (within {c['extract_range']} tiles) and inject it into Heavy Guards to make them kill themselves.</li>
      <li>Return a tag to its original slot before pushing or triggering a rule if you need a full Compute refund, or press <strong>Undo (Z)</strong>.</li>
      <li>Pause and return to the main menu before closing your browser tab so local progress saves cleanly.</li>
    </ol>
  </div>
  <nav class="toc-bar" aria-label="On this page">
    <a href="#core-loop">Core Combat Rules</a>
    <a href="#controls">Controls &amp; Mobile Landscape</a>
    <a href="#saves">WebGL 2 Saves &amp; Disambiguation</a>
    <a href="#daily-challenge">Daily Challenge ({m['n_daily']} Rules)</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="core-loop">
    <h2>Core Combat Rules &amp; Numbers</h2>
    {shot_fig(f"/assets/{GAME}/hero-battle-1280.webp", "Lexicon Virus Lesson 1 showing cyan move tiles, red danger indicators, and the three-slot rule panel", eager=True)}
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Rule</th><th>Exact Value (v{escape(data['version'])})</th></tr></thead>
        <tbody>
          <tr><td>Compute per turn</td><td>{c['compute_per_turn']} Compute (Push, Extract, Inject, Discard cost 1 each; Move is free)</td></tr>
          <tr><td>Free movement</td><td>{c['free_moves']} tiles per turn (move before acting)</td></tr>
          <tr><td>Extract &amp; Inject range</td><td>Extract within {c['extract_range']} tiles (cyan corners); Inject at unlimited distance into same-color unlocked slot</td></tr>
          <tr><td>Chamber vs. Magazine</td><td>Chamber holds {c['chamber_slots']} extracted tags; Magazine tags inject directly (1/battle, Rapid = 2/battle)</td></tr>
          <tr><td>Slot recovery &amp; durability</td><td>Extracted slots restore in {c['enemy_slot_recovery_turns']} turn (enemies) / {c['ally_slot_recovery_turns']} turns (you &amp; neutrals). Injected tags last {c['enemy_inject_durability']} turn (enemies) / {c['ally_inject_durability']} turns (you &amp; neutrals)</td></tr>
          <tr><td>Collision &amp; Blast damage</td><td>Collision deals {c['collision_dmg']} damage to both sides; Powder Keg / Blast 20 deals {c['blast_dmg']} damage (max chain depth {c['chain_max_depth']})</td></tr>
          <tr><td>Healing cap</td><td>In-battle healing cannot exceed your HP at the start of that battle; visit Shops or Rest Stops to recover run HP</td></tr>
          <tr><td>System Crash timer</td><td>Starts Turn {c['crash_turn_normal']} (normal) / Turn {c['crash_turn_boss']} (boss); lifts range limits and drains 10%, 20%, 30%... max HP/turn</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="controls">
    <h2>Keyboard Shortcuts &amp; Mobile Touch Controls</h2>
    <div class="shot-grid-2">
      {shot_fig(f"/assets/{GAME}/crop-compute-bar.webp", "Compute pips, movement pips, and End Turn Spacebar control bar")}
      {shot_fig(f"/assets/{GAME}/crop-plan-preview.webp", "Plan preview toggle V, animated Play preview Q, Undo Z, and Reset buttons")}
    </div>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Action</th><th>Desktop Control</th><th>Mobile Touch</th></tr></thead>
        <tbody>
          <tr><td>Select / Move</td><td>Left-click unit or cyan tile (or arrow/movement keys)</td><td>Tap unit or cyan tile in landscape mode</td></tr>
          <tr><td>Push adjacent unit</td><td>Right-click adjacent unit or click unit → Push</td><td>Tap adjacent unit → tap Push</td></tr>
          <tr><td>Extract / Inject</td><td>Click slot within {c['extract_range']} tiles → click or drag matching slot</td><td>Tap tag in Chamber/Magazine → tap matching slot</td></tr>
          <tr><td>Preview / Danger Zone</td><td>V (Preview) · Q (Play animation) · E (Danger Zone)</td><td>Tap Preview / Danger buttons on HUD</td></tr>
          <tr><td>Undo / End Turn / Pause</td><td>Z (Undo) · Space (End Turn) · Esc (Pause) · F11 (Fullscreen)</td><td>Use top-right Undo/Reset and right-side zoom arrows + fit icon</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section id="saves">
    <h2>WebGL 2 Saves &amp; Game Identity</h2>
    <p>Lexicon Virus stores run progress, Codex unlocks, and Practice stars locally in your browser. Private browsing windows, strict storage blockers, or clearing site data will wipe progress. Always pause and select <strong>Save &amp; Main Menu</strong> before closing the tab.</p>
    <p><strong>Identity note:</strong> Lexicon Virus (詞條感染) is a safe HTML5 tactical roguelike by {escape(data['developer'])} on itch.io. It is completely unrelated to the cybersecurity malware filename <code>Lexicon.exe</code> or Lexicon DJ audio software.</p>
  </section>

  <section id="daily-challenge">
    <h2>Daily Challenge ({m['n_daily']} Rotating Rules)</h2>
    <p>Daily Challenge gives all players the same 24-floor seed (Standard Protocol, Infection 0) plus one daily modifier:</p>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Daily Rule</th><th>Effect</th></tr></thead>
        <tbody>{daily_rows}</tbody>
      </table>
    </div>
    <p>Next steps: look up all <a href="{BASE}tags/">{m['n_tags']} Rule Tags</a>, copy a <a href="{BASE}builds/">Protocol Build</a>, or solve all <a href="{BASE}puzzles/">{m['n_puzzles']} Practice Puzzles</a>.</p>
  </section>

  {faq_block(faqs)}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = "Lexicon Virus Beginner Guide, Controls & Saves"
    desc = (
        f"Start Lexicon Virus v{data['version']} fast: 6 first-run steps, Compute & movement rules, "
        f"keyboard & mobile controls, WebGL 2 save safety, and all {m['n_daily']} Daily rules."
    )
    return shell(f"{BASE}beginners-guide/", title, desc, main_html, f"/assets/{GAME}/hero-battle-1280.webp", data, data_format="beginner"), faqs


def build_beginners_zh(data: dict, m: dict):
    c = data["constants"]
    boss_rows = "".join(
        f'<tr><td><strong>第 {b["floor"]} 層 · {escape(b["zh"])}</strong>（{escape(b["name"])}）</td><td>{b["hp"]} HP</td><td>{escape(b["phase2_name"])}</td><td>{escape(b["how_to_beat"][0])}</td></tr>'
        for b in data["bosses"]
    )
    proto_rows = "".join(
        f'<tr><td><strong>{escape(pr["zh"])}</strong>（{escape(pr["name"])}）</td><td>{pr["hp"]} HP</td><td>{escape(pr["unlock"])}</td><td>{escape(pr["summary"])}</td></tr>'
        for pr in data["protocols"]
    )
    faqs = [
        (
            "《詞條感染》（Lexicon Virus）在哪裡免費遊玩？有手機版嗎？",
            f"目前由 {data['developer']} 在 itch.io 開放免費網頁公測（v{data['version']}），支援繁體中文與 English。手機瀏覽器只要支援 WebGL 2 並橫向遊玩即可觸控操作，目前沒有 Steam 或 Google Play 商店版本。",
        ),
        (
            "為什麼我把詞條注入敵人後，下一回合就恢復原狀了？",
            f"注入到敵人身上的詞條預設耐久為 {c['enemy_inject_durability']} 回合，注入到自己或中立單位為 {c['ally_inject_durability']} 回合。想延長時間可在商店刻印「持久（Long）」詞綴（+2 耐久）或拿取「延壽線圈／共生體」。",
        ),
        (
            "練習室的 9 道謎題會覆蓋我的主線闖關存檔嗎？",
            f"不會。練習室共有 {m['n_puzzles']} 關（L1 推擠到 L{m['n_puzzles']} 病毒核心），進度與星等獨立計算且可不限次數重置，適合新手先練熟規則改寫。",
        ),
    ]

    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>詞條感染 Lexicon Virus 繁體中文新手入門攻略</h1>
  <p class="byline">Megabonk.org · 更新日期 {escape(data['updated'])} · 版本 v{escape(data['version'])} · <a href="{BASE}beginners-guide/">English Beginner Guide →</a></p>
  <div class="answer-box">
    <p>剛進入《詞條感染》前 15 分鐘，依序掌握這 6 個核心操作即可穩過第 1 扇區：</p>
    <ol class="steps-list">
      <li>前往 {ext_link(data["official_url"], "itch.io 官方網頁版")} 按 Run game 啟動（需 WebGL 2），開局可選擇「繁體中文」。</li>
      <li>每回合有 <strong>{c['free_moves']} 格免費移動</strong>與 <strong>{c['compute_per_turn']} 點算力</strong>；記得「先移動到 3 格提取範圍內，再進行推擠／提取／注入」。</li>
      <li>打開 <strong>預演（V）</strong>與 <strong>危險範圍（E）</strong>，滑過格子確認回合結束後的紅字傷害與行動編號再按空白鍵結束回合。</li>
      <li>看到維修無人機或醫護兵時，優先提取藍色 <strong>［自己］</strong> 詞條，注入敵方重裝守衛或狙擊手，讓牠們自己攻擊自己。</li>
      <li>在槍膛還未觸發規則或推擠前，把詞條放回原槽可退還算力；走錯步可直接按 <strong>復原（Z）</strong>。</li>
      <li>進度儲存在目前瀏覽器，離開前務必暫停並點「存檔並回主選單」，避免無痕模式或清除網站資料導致丟檔。</li>
    </ol>
  </div>
  <nav class="toc-bar" aria-label="本頁目錄">
    <a href="#three-colors">三色規則與詞條系統</a>
    <a href="#protocols-zh">{m['n_protocols']} 大協定開局總覽</a>
    <a href="#bosses-zh">三大首領破關重點</a>
    <a href="#mobile-zh">手機橫向與熱鍵</a>
    <a href="#faq">常見問題</a>
  </nav>

  <section id="three-colors">
    <h2>三色規則系統與詞條進化</h2>
    {shot_fig(f"/assets/{GAME}/zh-battle-1280.webp", "詞條感染繁體中文第 1 課實機畫面，顯示將藍色自己詞條注入重裝守衛後回合結束直接勝利", eager=True)}
    <p>遊戲中每個單位（含玩家、敵人、火藥桶與無人機）都依「紅＋藍＋金」三色規則運行，缺任何一槽就不會觸發：</p>
    <div class="stat-strip">
      {tag_pill(f"紅色觸發（{m['n_red']} 種）", "red")}
      {tag_pill(f"藍色目標（{m['n_blue']} 種）", "blue")}
      {tag_pill(f"金色效果（{m['n_gold']} 種）", "gold")}
    </div>
    {shot_fig(f"/assets/{GAME}/crop-zh-rule-bar.webp", "重裝守衛繁體中文三色規則欄：回合結束時對自己造成 15 點傷害")}
    <p>想把詞條進化（例如 <strong>傷害 15 → 傷害 25</strong> 或 <strong>十字相鄰 → 周圍八格</strong>），必須先透過重複膠囊、詞條複製機或商店刻印取得 <strong>［連發］</strong> 詞綴，再到補給站或商店選擇「進化」。完整 {m['n_tags']} 個詞條與模擬器請見 <a href="{BASE}tags/">全詞條資料庫與規則模擬器</a>。</p>
  </section>

  <section id="protocols-zh">
    <h2>全部 {m['n_protocols']} 大協定與解鎖條件</h2>
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>協定名稱</th><th>起始 HP</th><th>解鎖條件</th><th>開局特色</th></tr></thead>
        <tbody>{proto_rows}</tbody>
      </table>
    </div>
    <p>詳細配裝與感染等級 0–{m['n_infections']-1} 策略請見 <a href="{BASE}builds/">{m['n_protocols']} 大協定流派配裝與協同檢驗器</a>。</p>
  </section>

  <section id="bosses-zh">
    <h2>三大扇區首領（第 8 / 16 / 24 層）速通重點</h2>
    {shot_fig(f"/assets/{GAME}/crop-sector-map.webp", "第 1 扇區 8 層路線節點圖，包含一般戰鬥、事件、商店、精英、補給站與看門狗首領")}
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>首領</th><th>本體 HP</th><th>二階段</th><th>最關鍵破局法</th></tr></thead>
        <tbody>{boss_rows}</tbody>
      </table>
    </div>
    <p>查看三大首領完整兩階段與全部 {m['n_units']} 種敵我單位反制，請前往 <a href="{BASE}bosses/">首領與全單位反制攻略</a>；卡在練習題可直接查 <a href="{BASE}puzzles/">{m['n_puzzles']} 關練習室精準座標解法</a>。</p>
  </section>

  <section id="mobile-zh">
    <h2>手機橫向操作與瀏覽器存檔提醒</h2>
    <p>手機遊玩請務必橫放螢幕：右側箭頭可放大棋盤四個象限，按 <code>▣</code> 回到全景；觸控操作改為「先點選詞條，再點選同色未鎖定槽位」。全部 {m['n_mods']} 個插件、{m['n_relics']} 件首領遺物與 {m['n_events']} 個事件選項請查閱 <a href="{BASE}mods-and-relics/">插件、遺物與事件決策表</a>。</p>
  </section>

  {faq_block(faqs, heading="常見問題 FAQ")}
  <section class="related-tasks" data-reg></section>
</main>"""

    title = "詞條感染 Lexicon Virus 繁體中文新手入門攻略"
    desc = f"《詞條感染》v{data['version']} 繁體中文入門指南：三色詞條改寫規則、{m['n_protocols']} 大協定解鎖、三大首領破關重點與手機操作存檔提醒。"
    return shell(
        f"{BASE}zh-hant/beginners-guide/",
        title,
        desc,
        main_html,
        f"/assets/{GAME}/zh-battle-1280.webp",
        data,
        data_format="beginner",
        lang="zh-Hant",
    ), faqs


def build_about(data: dict, m: dict, email: str):
    c = data["constants"]
    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>About the Lexicon Virus Guide Section</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])} · Patch v{escape(data['version'])}</p>
  <p>This Lexicon Virus (詞條感染) guide section on Megabonk.org is an independent, unofficial fan reference covering WailiGames' tactical rule-rewriting roguelike. Megabonk.org is not affiliated with, endorsed by, or sponsored by {escape(data['developer'])} or itch.io.</p>
  <h2>Data Scope &amp; Methodology</h2>
  <p>All {m['n_tags']} rule tags, {m['n_evolutions']} Rapid evolutions, {m['n_protocols']} protocols, {m['n_mods']} mods (Lv1/Lv2), {m['n_relics']} boss relics, {m['n_events']} events, {m['n_bosses']} boss encounters, {m['n_units']} unit rules, and {m['n_puzzles']} Practice puzzle solutions are verified against the public browser client v{escape(data['version'])} ({c['sectors']} sectors, {c['floors']} floors) and official itch.io devlog published {escape(data['release_date'])}.</p>
  <p>Interactive tools on this section (table filters, the 3-Slot Rule Builder, and the Protocol Synergy Checker) execute strictly in browser memory with zero cookies, storage writes, or external requests.</p>
  <h2>Corrections &amp; Contact</h2>
  <p>Spotted a patch change or typo? Email <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a> or visit our <a href="{BASE}contact/">Contact page</a>.</p>
</main>"""
    return shell(
        f"{BASE}about/",
        "About Lexicon Virus Guide — Megabonk.org",
        f"Editorial scope, v{data['version']} data verification, and unofficial fan disclaimer for the Lexicon Virus section on Megabonk.org.",
        main_html,
        f"/assets/{GAME}/hero-battle-1280.webp",
        data,
        data_format="other",
        trust=True,
    )


def build_contact(data: dict, email: str):
    main_html = f"""<main id="main">
  <nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
  <h1>Contact &amp; Corrections — Lexicon Virus Guide</h1>
  <p class="byline">Megabonk.org · Updated {escape(data['updated'])}</p>
  <p>To report a patch update, tag/mod stat change, broken link, or bilingual translation fix for our Lexicon Virus (詞條感染) pages, contact our editorial team at <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>
  <h2>Helpful Details to Include</h2>
  <ul>
    <li>The exact Megabonk.org page URL and section heading</li>
    <li>The in-game Lexicon Virus build version (currently documented: v{escape(data['version'])})</li>
    <li>The observed rule behavior, mod stat, or puzzle step</li>
  </ul>
  <p>For game bug reports, browser save issues, or gameplay suggestions for the game itself, use the in-game Feedback menu or visit the official {ext_link(data["official_url"], "Lexicon Virus itch.io page")}.</p>
</main>"""
    return shell(
        f"{BASE}contact/",
        "Contact — Lexicon Virus Guide on Megabonk.org",
        "Report patch updates, data corrections, or broken links for the Lexicon Virus (詞條感染) guide section on Megabonk.org.",
        main_html,
        f"/assets/{GAME}/hero-battle-1280.webp",
        data,
        data_format="other",
        trust=True,
    )


def build_404(data: dict, m: dict):
    main_html = f"""<main id="main">
  <h1>404 — Page Not Found in Lexicon Virus Hub</h1>
  <p class="byline">Megabonk.org · Lexicon Virus v{escape(data['version'])}</p>
  <p>That Lexicon Virus page does not exist or moved. Jump directly to an active guide below:</p>
  <h2>Active Lexicon Virus Guides</h2>
  <div class="related-grid">
    <a href="{BASE}">Lexicon Virus Hub Home</a>
    <a href="{BASE}tags/">All {m['n_tags']} Rule Tags &amp; Builder</a>
    <a href="{BASE}builds/">All {m['n_protocols']} Protocol Builds</a>
    <a href="{BASE}mods-and-relics/">{m['n_mods']} Mods, {m['n_relics']} Relics &amp; Events</a>
    <a href="{BASE}bosses/">All {m['n_bosses']} Bosses &amp; {m['n_units']} Units</a>
    <a href="{BASE}puzzles/">All {m['n_puzzles']} Practice Puzzles</a>
  </div>
</main>"""
    return shell(
        f"{BASE}404",
        "404 Not Found — Lexicon Virus Guide",
        "Page not found in the Lexicon Virus guide section on Megabonk.org.",
        main_html,
        f"/assets/{GAME}/hero-battle-1280.webp",
        data,
        data_format="other",
        error=True,
    )


def build_manifest_dict(data: dict, m: dict) -> dict:
    upd = data["updated"]
    return {
        "_note": "Lexicon Virus game-section page manifest (SOP v3.24-v3.91). Derived from data/lexicon-virus-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Lexicon Virus",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "tags", "label": "Tags"},
            {"id": "builds", "label": "Builds"},
            {"id": "mods", "label": "Mods & Relics"},
            {"id": "bosses", "label": "Bosses"},
            {"id": "puzzles", "label": "Puzzles"},
            {"id": "beginners", "label": "Beginners"},
            {"id": "about", "label": "About"},
        ],
        "nav": ["tags", "builds", "mods-and-relics", "bosses", "puzzles"],
        "footer": {
            "tagline": f"v{data['version']} guide for Lexicon Virus (詞條感染): {m['n_tags']} rule tags, {m['n_protocols']} protocols, {m['n_mods']} mods, {m['n_bosses']} boss counters, and {m['n_puzzles']} practice puzzle solutions.",
            "disclaimer": f"Unofficial fan guide by Megabonk.org. Not affiliated with {data['developer']} or itch.io.",
            "version": f"Web Playtest v{data['version']}",
            "columns": [
                {
                    "label": "Databases & Builds",
                    "sections": [],
                    "links": [
                        {"label": f"All Rule Tags & Builder ({m['n_tags']})", "href": f"{BASE}tags/"},
                        {"label": f"Best Builds & Protocols ({m['n_protocols']})", "href": f"{BASE}builds/"},
                        {"label": f"Mods ({m['n_mods']}), Relics ({m['n_relics']}) & Events ({m['n_events']})", "href": f"{BASE}mods-and-relics/"},
                        {"label": f"Bosses ({m['n_bosses']}) & Unit Counters ({m['n_units']})", "href": f"{BASE}bosses/"},
                    ],
                },
                {
                    "label": "Puzzles & Getting Started",
                    "sections": [],
                    "links": [
                        {"label": f"Practice Puzzle Solutions (L1-L{m['n_puzzles']})", "href": f"{BASE}puzzles/"},
                        {"label": "Beginner Guide, Controls & Saves", "href": f"{BASE}beginners-guide/"},
                        {"label": "繁體中文入門攻略（詞條感染）", "href": f"{BASE}zh-hant/beginners-guide/"},
                        {"label": f"All {m['n_evolutions']} Tag Evolutions", "href": f"{BASE}tags/#evolutions"},
                    ],
                },
            ],
            "official": [
                {"label": "Play on itch.io (Official)", "href": data["official_url"]},
                {"label": "Official Playtest Devlog", "href": data["devlog_url"]},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/#more-games"},
            ],
        },
        "pages": [
            {"slug": "", "title": "Lexicon Virus Guide & Wiki", "section": "home", "updated": upd},
            {"slug": "tags", "title": f"All {m['n_tags']} Rule Tags & Builder", "section": "tags", "footer": True, "updated": upd, "related": ["builds", "mods-and-relics", "puzzles"]},
            {"slug": "builds", "title": f"Best Builds & {m['n_protocols']} Protocols", "section": "builds", "footer": True, "updated": upd, "related": ["tags", "mods-and-relics", "bosses"]},
            {"slug": "mods-and-relics", "title": f"Mods ({m['n_mods']}), Relics & Events", "section": "mods", "footer": True, "updated": upd, "related": ["builds", "tags", "bosses"]},
            {"slug": "bosses", "title": f"Bosses ({m['n_bosses']}) & {m['n_units']} Units", "section": "bosses", "footer": True, "updated": upd, "related": ["builds", "puzzles", "mods-and-relics"]},
            {"slug": "puzzles", "title": f"Practice Puzzles (L1-L{m['n_puzzles']})", "section": "puzzles", "footer": True, "updated": upd, "related": ["tags", "beginners-guide", "bosses"]},
            {"slug": "beginners-guide", "title": "Beginner Guide, Controls & Saves", "section": "beginners", "footer": True, "updated": upd, "related": ["puzzles", "tags", "zh-hant/beginners-guide"]},
            {"slug": "zh-hant/beginners-guide", "title": "繁體中文入門攻略（詞條感染）", "section": "beginners", "footer": True, "updated": upd, "related": ["beginners-guide", "tags", "bosses"]},
            {"slug": "about", "title": "About Lexicon Virus Guide", "section": "about", "plain": True, "updated": upd},
            {"slug": "contact", "title": "Contact — Lexicon Virus Guide", "section": "about", "plain": True, "updated": upd},
        ],
    }


def discovery_summary(data: dict, m: dict) -> str:
    return (
        f"v{data['version']} tactical roguelike wiki: {m['n_tags']} rule tags + builder, {m['n_protocols']} protocols, "
        f"{m['n_mods']} mods, {m['n_relics']} relics, {m['n_bosses']} bosses, and {m['n_puzzles']} puzzle solutions."
    )


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    hub_html, hub_faq = build_hub(data, m)
    tags_html, tags_faq = build_tags(data, m)
    builds_html, builds_faq = build_builds(data, m)
    mods_html, mods_faq = build_mods_relics(data, m)
    boss_html, boss_faq = build_bosses(data, m)
    puz_html, puz_faq = build_puzzles(data, m)
    beg_html, beg_faq = build_beginners_en(data, m)
    zh_html, zh_faq = build_beginners_zh(data, m)
    about_html = build_about(data, m, email)
    contact_html = build_contact(data, email)
    err_html = build_404(data, m)

    outputs = {
        f"{GAME}/index.html": hub_html,
        f"{GAME}/tags/index.html": tags_html,
        f"{GAME}/builds/index.html": builds_html,
        f"{GAME}/mods-and-relics/index.html": mods_html,
        f"{GAME}/bosses/index.html": boss_html,
        f"{GAME}/puzzles/index.html": puz_html,
        f"{GAME}/beginners-guide/index.html": beg_html,
        f"{GAME}/zh-hant/beginners-guide/index.html": zh_html,
        f"{GAME}/about/index.html": about_html,
        f"{GAME}/contact/index.html": contact_html,
        f"{GAME}/404.html": err_html,
    }
    faqs = {
        f"{GAME}/index.html": hub_faq,
        f"{GAME}/tags/index.html": tags_faq,
        f"{GAME}/builds/index.html": builds_faq,
        f"{GAME}/mods-and-relics/index.html": mods_faq,
        f"{GAME}/bosses/index.html": boss_faq,
        f"{GAME}/puzzles/index.html": puz_faq,
        f"{GAME}/beginners-guide/index.html": beg_faq,
        f"{GAME}/zh-hant/beginners-guide/index.html": zh_faq,
    }
    return outputs, faqs, m


def sync_404_shell_html(hub_html: str, err_html: str) -> str:
    m_dnav = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', hub_html, re.S)
    m_mnav = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', hub_html, re.S)
    m_foot = re.search(r'<footer class="site-footer"[^>]*>.*?</footer>', hub_html, re.S)
    if not (m_dnav and m_mnav and m_foot):
        raise RuntimeError("Hub HTML missing nav/footer blocks for 404 sync")
    dnav = re.sub(r'\s+aria-current="page"', "", m_dnav.group(0))
    mnav = re.sub(r'\s+aria-current="page"', "", m_mnav.group(0))
    err_html, n1 = re.subn(r'<nav class="desktop-nav"[^>]*>.*?</nav>', dnav, err_html, count=1, flags=re.S)
    err_html, n2 = re.subn(r'<nav class="mobile-links"[^>]*>.*?</nav>', mnav, err_html, count=1, flags=re.S)
    err_html, n3 = re.subn(r'<footer class="site-footer"[^>]*>.*?</footer>', m_foot.group(0), err_html, count=1, flags=re.S)
    if n1 != 1 or n2 != 1 or n3 != 1:
        raise RuntimeError(f"404 shell sync mismatch: nav={n1}, mnav={n2}, foot={n3}")
    return clean_html(err_html)


def sync_integrations():
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/tags/index.html",
        f"{GAME}/builds/index.html",
        f"{GAME}/mods-and-relics/index.html",
        f"{GAME}/bosses/index.html",
        f"{GAME}/puzzles/index.html",
        f"{GAME}/beginners-guide/index.html",
        f"{GAME}/zh-hant/beginners-guide/index.html",
    ]
    tool_pages = [
        f"{GAME}/tags/index.html",
        f"{GAME}/builds/index.html",
        f"{GAME}/mods-and-relics/index.html",
        f"{GAME}/bosses/index.html",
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
        "authorization": f"{BUILD_DATE} LV-EXEC local read-only table filters, 3-Slot Rule Builder, and Protocol Synergy Checker for Lexicon Virus; zero network or storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} LV-EXEC: add Lexicon Virus GAME_HUB (8 ordinary NitroPay Site 2373 + 4 local tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Lexicon Virus tools and local filters</h2>'
        '<p>Updated 24 Dec 2026. The Lexicon Virus tag, mod, and unit filters, 3-Slot Rule Builder, and Protocol Synergy Checker run locally in your browser in memory only. '
        'Optional URL parameters such as ?color=, ?cat=, or ?tag= pre-select local table rows without storing personal data, writing browser storage, or connecting to WailiGames or itch.io accounts. '
        'Ordinary Lexicon Virus guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to wailigames.itch.io open a third-party platform governed by its own privacy policy.</p>'
    )
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Lexicon Virus block in privacy-policy.html")
    else:
        if "</body>" not in txt:
            raise RuntimeError("Missing </body> in privacy-policy.html")
        txt = txt.replace("</body>", block + "\n</body>", 1)
    write_preserving_eol(p, txt)


def sync_pages_list():
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    prefix = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith(prefix)), None)
    lines = [ln for ln in orig_lines if not ln.startswith(prefix)]
    new_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}tags/",
        f"{SITE}{BASE}builds/",
        f"{SITE}{BASE}mods-and-relics/",
        f"{SITE}{BASE}bosses/",
        f"{SITE}{BASE}puzzles/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}zh-hant/beginners-guide/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def sync_discovery(data: dict, m: dict):
    p = ROOT / "data/game-sections.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    w, h = image_dims(f"/assets/{GAME}/hero-battle-800.webp")
    entry = {
        "id": GAME,
        "name": "Lexicon Virus",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Lexicon Virus pixel-art tactical grid showing three-color rule slots and target arrows",
        "summary": discovery_summary(data, m),
        "credit": "Official gameplay imagery © WailiGames.",
        "action": "Tags & puzzles",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["official_url"],
        "host": "WailiGames · itch.io",
        "original_image": f"/assets/{GAME}/hero-battle-800.webp",
    }
    first_idx = next((i for i, x in enumerate(arr) if x.get("id") == GAME), None)
    arr = [x for x in arr if x.get("id") != GAME]
    if first_idx is None:
        arr.append(entry)
    else:
        arr.insert(first_idx, entry)
    write_preserving_eol(p, json.dumps(arr, indent=2, ensure_ascii=False) + "\n")


def sync_game_seo(faqs_by_rel: dict, html_by_rel=None, apply_edit: bool = True):
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/tags/index.html",
            f"{GAME}/builds/index.html",
            f"{GAME}/mods-and-relics/index.html",
            f"{GAME}/bosses/index.html",
            f"{GAME}/puzzles/index.html",
            f"{GAME}/beginners-guide/index.html",
            f"{GAME}/zh-hant/beginners-guide/index.html",
            f"{GAME}/about/index.html",
            f"{GAME}/contact/index.html",
            f"{GAME}/404.html",
        ]
        bilingual = {f"{GAME}/beginners-guide/index.html", f"{GAME}/zh-hant/beginners-guide/index.html"}
        for rel in all_rel:
            html_s = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(game_seo.candidates(html_s))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_lexicon_virus.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": (
                    "Paired EN and zh-Hant beginner guide group."
                    if rel in bilingual else "No equivalent translated page."
                ),
            }

    groups = obj.get("groups", [])
    lv_group = {
        "reason": "Lexicon Virus beginner controls, rule rewriting, and first-run guide in English and Traditional Chinese.",
        "pages": {
            "en": f"{GAME}/beginners-guide/index.html",
            "zh-Hant": f"{GAME}/zh-hant/beginners-guide/index.html",
            "x-default": f"{GAME}/beginners-guide/index.html",
        },
    }
    first_g = next((i for i, g in enumerate(groups) if f"{GAME}/beginners-guide/index.html" in g.get("pages", {}).values()), None)
    groups = [g for g in groups if f"{GAME}/beginners-guide/index.html" not in g.get("pages", {}).values()]
    if first_g is None:
        groups.append(lv_group)
    else:
        groups.insert(first_g, lv_group)
    obj["groups"] = groups

    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    game_seo.settings.cache_clear()
    if apply_edit:
        for rel in [k for k in obj.get("pages", {}) if k.startswith(f"{GAME}/")]:
            fp = ROOT / rel
            raw = fp.read_text(encoding="utf-8")
            updated_html = game_seo.edit(fp, raw)
            if updated_html != raw:
                write_html(fp, updated_html, encoding="utf-8")


def build():
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m = render_all(data, email)

    manifest_path = ROOT / f"data/{GAME}-pages.json"
    write_preserving_eol(manifest_path, json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n")

    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)
    sync_integrations()
    sync_privacy_policy()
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
    idx_path = ROOT / "index.html"
    write_html(idx_path, idx_path.read_text(encoding="utf-8"), encoding="utf-8")

    chk = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--check"],
        check=False,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"register_page.py --check failed with exit code {chk.returncode}")

    print(f"Built {GAME}: {len(outputs)} pages synced and verified.")


def self_test():
    """Explicit exception-raising mutation & integrity tests (00 §0.2 #5/#7/#9)."""
    data = load_data()
    email = load_contact_email()
    outputs, _faqs, m0 = render_all(data, email)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    def get_meta(html_s):
        mo = re.search(r'<meta name="description" content="([^"]+)"', html_s)
        must(mo is not None, "missing meta description")
        return mo.group(1)

    def get_block(html_s, pat, name):
        mo = re.search(pat, html_s, re.S)
        must(mo is not None, f"missing block {name}")
        return mo.group(0)

    # 1. Baseline in-page #fragment integrity, unique DOM IDs (B04), & no figcaption
    for rel, html_s in outputs.items():
        must("<figcaption" not in html_s, f"unreviewed figcaption in {rel}")
        id_list = re.findall(r'(?<![A-Za-z0-9_-])id="([^"]+)"', html_s)
        dupes = sorted({i for i in id_list if id_list.count(i) > 1})
        must(not dupes, f"duplicate DOM id(s) {dupes} in {rel}")
        ids = set(id_list)
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")

    # 2. In-memory minus-1 mutation across tags, protocols, mods, relics, events, units, puzzles
    mut = copy.deepcopy(data)
    mut["tags"] = mut["tags"][:-1]
    mut["evolutions"] = mut["evolutions"][:-1]
    mut["protocols"] = mut["protocols"][:-1]
    mut["mods"] = mut["mods"][:-1]
    mut["boss_relics"] = mut["boss_relics"][:-1]
    mut["events"] = mut["events"][:-1]
    mut["units"] = mut["units"][:-1]
    mut["puzzles"] = mut["puzzles"][:-1]
    mut_out, _, m1 = render_all(mut, email)

    must(m1["n_tags"] == m0["n_tags"] - 1, "tags mutation setup")
    must(f"{m1['n_tags']} rule tags" in get_meta(mut_out[f"{GAME}/index.html"]), "hub meta hardcoded tags count")
    must(f"Showing {m1['n_tags']} of {m1['n_tags']} tags" in get_block(mut_out[f"{GAME}/tags/index.html"], r'data-role="status"[^>]*>.*?</p>', "tags status"), "tags status hardcoded")
    must(f"All ({m1['n_tags']})" in mut_out[f"{GAME}/tags/index.html"], "tags chip hardcoded")
    must(f"Showing {m1['n_mods']} of {m1['n_mods']} mods" in get_block(mut_out[f"{GAME}/mods-and-relics/index.html"], r'data-role="status"[^>]*>.*?</p>', "mods status"), "mods status hardcoded")
    must(f"Showing {m1['n_units']} of {m1['n_units']} units" in get_block(mut_out[f"{GAME}/bosses/index.html"], r'data-role="status"[^>]*>.*?</p>', "units status"), "units status hardcoded")
    must(f"all {m1['n_puzzles']} Lexicon Virus Practice puzzles" in get_meta(mut_out[f"{GAME}/puzzles/index.html"]), "puzzles meta hardcoded count")
    must(f"to L{m1['n_puzzles']}" in get_meta(mut_out[f"{GAME}/puzzles/index.html"]), "puzzles meta hardcoded max level")
    must(f"{m1['n_protocols']} Protocols" in get_block(mut_out[f"{GAME}/builds/index.html"], r'<div class="answer-box">.*?</div>', "builds answer"), "builds answer hardcoded")
    must(f"{m1['n_puzzles']} Practice Puzzle Solutions" in mut_out[f"{GAME}/index.html"], "hub entry card hardcoded puzzle count")
    must(f"{m1['n_gold_boss']} Boss-exclusive gold tags" in get_block(mut_out[f"{GAME}/tags/index.html"], r'<section id="faq">.*?</section>', "tags faq"), "tags faq hardcoded gold boss count")
    must(f"{m1['n_protocols']} Protocol Build Routes" in mut_out[f"{GAME}/puzzles/index.html"], "puzzles body hardcoded protocol count")
    must(f"{m1['n_protocols']} 大協定開局總覽" in mut_out[f"{GAME}/zh-hant/beginners-guide/index.html"], "zh toc hardcoded protocol count")
    must(f"{m1['n_protocols']} 大協定流派配裝與協同檢驗器" in mut_out[f"{GAME}/zh-hant/beginners-guide/index.html"], "zh body hardcoded protocol count")
    must(f"{m1['n_puzzles']} 關練習室精準座標解法" in mut_out[f"{GAME}/zh-hant/beginners-guide/index.html"], "zh body hardcoded puzzle count")
    builds_faq_blk = get_block(mut_out[f"{GAME}/builds/index.html"], r'<section id="faq">.*?</section>', "builds faq")
    must(f"all {m1['n_protocols']} Protocols" in builds_faq_blk and "Gale Protocol" not in builds_faq_blk, "builds faq hardcoded protocol list")
    mut_blue = copy.deepcopy(data)
    mut_blue["tags"] = [t for t in mut_blue["tags"] if t["id"] != "B8_NEUTRALS"]
    mb_out, _, mb_m = render_all(mut_blue, email)
    mb_faq = get_block(mb_out[f"{GAME}/tags/index.html"], r'<section id="faq">.*?</section>', "tags blue faq")
    must(f"{mb_m['n_blue']} Blue Targets" in mb_faq and "All Neutral" not in mb_faq, "tags faq hardcoded deleted blue tag")
    must(f"All {m1['n_tags']} Rule Tags" in mut_out[f"{GAME}/404.html"], "404 hardcoded tags count")
    must(f"{m1['n_tags']} rule tags" in discovery_summary(mut, m1), "discovery summary hardcoded")

    # 3. Verify post-register_page.apply_page footer/crumbs + 404 shell sync under mutation
    import register_page
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], mut_manifest, "")
    reg_tags = register_page.apply_page(mut_out[f"{GAME}/tags/index.html"], mut_manifest, "tags")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must(f"All Rule Tags &amp; Builder ({m1['n_tags']})" in reg_tags, "post-register footer tag count failed")
    must(f"Mods ({m1['n_mods']}), Relics ({m1['n_relics']}) &amp; Events ({m1['n_events']})" in reg_404, "404 inherited footer counts failed")
    must('aria-current="page"' not in reg_404, "404 nav leaked aria-current=page")

    print("SELF-TEST PASS: dynamic counts (minus-1 + post-register footer/crumbs/404), anchor integrity, and zero-figcaption verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
