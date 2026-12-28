#!/usr/bin/env python3
"""Build the Monster Survivors Best GAME_HUB on Megabonk.org.

Single source of truth:
- Game snapshot & meta data: data/monster-survivors-best-data.json
- Page manifest: data/monster-survivors-best-pages.json (derived & synced via scripts/register_page.py)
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
GAME = "monster-survivors-best"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-27"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};'
    '</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def read_with_eol(path: Path):
    raw = path.read_bytes()
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    return raw.decode("utf-8"), eol


def write_with_eol(path: Path, text: str, eol: bytes):
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n").encode("utf-8") if eol == b"\r\n" else norm.encode("utf-8")
    path.write_bytes(out)


def write_preserving_eol(path: Path, text: str):
    raw = path.read_bytes() if path.exists() else b""
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    write_with_eol(path, text, eol)


def clean_html(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def safe_json_ld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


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


def fmt_mb(num_bytes: int) -> str:
    return f"{round(int(num_bytes) / 1_000_000)} MB"


def fmt_int(n: int) -> str:
    return f"{int(n):,}"


def fmt_unlock(raw: str, data: dict) -> str:
    return str(raw).replace("{ECHO_GEMS}", fmt_int(data["echo_gem_cost"]))


def fmt_slots(data: dict) -> dict:
    lv = data["slot_unlock_levels"]
    return {
        "s1": lv[0],
        "s2": lv[1],
        "s3": lv[2],
        "s4": lv[3],
        "all_slash": f"{lv[0]}/{lv[1]}/{lv[2]}/{lv[3]}",
        "later_slash": f"{lv[1]}/{lv[2]}/{lv[3]}",
        "later_words": f"Level {lv[1]} (Slot 2), Level {lv[2]} (Slot 3), and Level {lv[3]} (Slot 4)",
    }


def latest_updates_list(data: dict, m: dict):
    sl = fmt_slots(data)
    return [
        {
            "date": data["updated"],
            "text": f"Launched dedicated Echo Best Build guide ({m['n_echo_variants']} Plasma Beam & Overdrive variants) and expanded Best Builds to {m['n_builds']} hero loadouts with Rootsy.",
            "href": f"{BASE}echo-build/",
        },
        {
            "date": "2026-12-26",
            "text": f"Expanded VOODOO weapon rankings to {m['n_weapons']} weapons (added Fist, Guardian, Bow), launched the {m['n_combos']}-combo Weapon Combos Tier List, and upgraded Pets ({m['n_pets']} ranked + Dragon Egg check).",
            "href": f"{BASE}weapon-combos-tier-list/",
        },
        {
            "date": data["initial_updated"],
            "text": f"Launched Monster Survivors Best hub with Patch v{data['ios_version']} weapon tier list, 4-slot Loadout Synergy Checker, hero unlocks, 4+2 gear/pet tables, and crash fixes.",
            "href": BASE,
        },
        {
            "date": data["ios_release_date"],
            "text": f"iOS Patch v{data['ios_version']} live on US App Store ({fmt_int(data['ios_ratings_count'])} ratings, {data['ios_rating_score']:.2f}/5, {m['ios_mb']}) — smoother runs and more monsters to survive.",
            "href": f"{BASE}best-weapons/",
        },
        {
            "date": data["android_release_date"],
            "text": f"Android Patch v{data['android_version']} live on Google Play ({data['android_reviews_label']} reviews, {data['android_rating_score']:.1f}/5); community guides cover the 4-slot weapon cadence (Lvl {sl['all_slash']}) and 4+2 gear meta.",
            "href": f"{BASE}best-builds/",
        },
    ]


def icon_or_badge(icon_path, monogram: str = "", alt: str = "", cls: str = "") -> str:
    if icon_path:
        return icon_img(icon_path, alt=alt, cls=cls)
    label = escape((monogram or "MS")[:3].upper())
    return f'<span class="icon-badge" aria-hidden="true">{label}</span>'


def compute_metrics(data: dict) -> dict:
    weapons = data["weapons"]
    combos = data["weapon_combos"]
    heroes = data["heroes"]
    gear = data["gear_sets"]
    pets = data["pets"]
    builds = data["builds"]
    echo_variants = data.get("echo_variants", [])
    skills = data["skill_cards"]
    fixes = data["fixes"]
    s_weapons = [w for w in weapons if w["tier"] == "S"]
    a_weapons = [w for w in weapons if w["tier"] == "A"]
    b_weapons = [w for w in weapons if w["tier"] == "B"]
    s_combos = [c for c in combos if c["tier"] == "S"]
    a_combos = [c for c in combos if c["tier"] == "A"]
    b_combos = [c for c in combos if c["tier"] == "B"]
    s_heroes = [h for h in heroes if h["tier"] == "S"]
    return {
        "n_weapons": len(weapons),
        "n_s_weapons": len(s_weapons),
        "n_a_weapons": len(a_weapons),
        "n_b_weapons": len(b_weapons),
        "n_combos": len(combos),
        "n_s_combos": len(s_combos),
        "n_a_combos": len(a_combos),
        "n_b_combos": len(b_combos),
        "n_heroes": len(heroes),
        "n_s_heroes": len(s_heroes),
        "n_gear": len(gear),
        "n_pets": len(pets),
        "n_builds": len(builds),
        "n_echo_variants": len(echo_variants),
        "n_skills": len(skills),
        "n_fixes": len(fixes),
        "top_weapon": weapons[0]["name"] if weapons else "Plasma Beam",
        "top_combo": combos[0]["short_name"] if combos else "Echo Endgame Quad",
        "top_hero": heroes[0]["name"] if heroes else "Echo",
        "top_gear": gear[0]["name"] if gear else "Striker Hybrid",
        "top_pet": pets[0]["name"] if pets else "Prospero",
        "ios_mb": fmt_mb(data["ios_file_size_bytes"]),
        "s_weapon_names": ", ".join(w["name"] for w in s_weapons),
        "s_combo_names": ", ".join(c["short_name"] for c in s_combos),
        "s_hero_names": ", ".join(h["name"] for h in s_heroes),
    }


def tier_badge(tier: str) -> str:
    t = tier.upper()
    cls = "badge-s" if t == "S" else ("badge-a" if t == "A" else "badge-b")
    return f'<span class="badge {cls}">{escape(t)}-Tier</span>'


def icon_img(rel_path: str, alt: str = "", cls: str = "") -> str:
    w, h = image_dims(rel_path)
    c = f' class="{escape(cls, quote=True)}"' if cls else ""
    return f'<img{c} src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="lazy" alt="{escape(alt, quote=True)}">'


def shot_fig(rel_path: str, alt: str, eager: bool = False) -> str:
    w, h = image_dims(rel_path)
    ld = "eager" if eager else "lazy"
    return f'<figure class="shot"><img src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def ext_link(url: str, label: str) -> str:
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def faq_block(faqs) -> str:
    items = []
    for q, a in faqs:
        items.append(f'<details class="faq-item" open><summary>{escape(q)}</summary><p>{escape(a)}</p></details>')
    return '<section id="faq"><h2>Frequently Asked Questions</h2><div class="faq-list">' + "".join(items) + "</div></section>"


def shell(
    rel_url: str,
    title: str,
    desc: str,
    main_html: str,
    og_image: str,
    data_format: str = "other",
    is_hub: bool = False,
    has_tools: bool = False,
    trust: bool = False,
    error: bool = False,
) -> str:
    canon = f"{SITE}{BASE}404" if error else f"{SITE}{rel_url}"
    canon_tag = f'<link rel="canonical" href="{escape(canon, quote=True)}">'
    og_url = f"{SITE}{BASE}" if error else canon
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={asset_hash(f"assets/{GAME}/hub.css")}">' if is_hub else ""
    tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={asset_hash(f"assets/{GAME}/tools.js")}"></script>' if has_tools else ""
    robots = '<meta name="robots" content="noindex, follow">' if error else ""
    ad_block = "" if (trust or error) else AD
    body_cls = f"guide-layout {GAME}-theme " + (f"{GAME}-hub" if is_hub else f"{GAME}-guide")
    mark_v = asset_hash(f"assets/{GAME}/mark.svg")
    og_abs = f"{SITE}{og_image}" if og_image.startswith("/") else og_image

    return clean_html(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc, quote=True)}">
{robots}
{canon_tag}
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
      <span>Monster Survivors Best<span class="brand-sub">Patch v2.7.5 Guides &amp; Meta</span></span>
    </a>
    <nav class="desktop-nav" aria-label="Section navigation"></nav>
    <details class="mobile-menu">
      <summary>Menu</summary>
      <nav class="mobile-links" aria-label="Mobile section navigation"></nav>
    </details>
  </div>
</header>
{main_html}
<footer class="site-footer" data-reg></footer>
</body>
</html>""")


def build_hub(data: dict, m: dict):
    w_by_slug = {w["slug"]: w for w in data["weapons"]}
    h_by_slug = {h["slug"]: h for h in data["heroes"]}
    top_w = data["weapons"][:4]
    hw, hh = image_dims(f"/assets/{GAME}/promo/hero-arena-800.webp")

    sl = fmt_slots(data)
    hero_thumbs = "".join(
        f'<a class="msb-thumb-chip" href="{BASE}best-weapons/#weapon-{escape(w["slug"])}">'
        f'{icon_or_badge(w["icon"], w.get("monogram", ""), alt="")}<span>{escape(w["name"].split(" (")[0])}</span></a>'
        for w in top_w
    )

    preview_rows = "".join(
        f'<tr>'
        f'<td><div class="entity-cell">{icon_or_badge(w["icon"], w.get("monogram", ""), alt="")}<span>{escape(w["name"])}</span></div></td>'
        f'<td>{tier_badge(w["tier"])}</td>'
        f'<td>{escape(w["role_label"])}</td>'
        f'<td>{escape(fmt_unlock(w["unlock"], data))}</td>'
        f'</tr>'
        for w in data["weapons"][:6]
    )

    updates_html = "".join(
        f'<li><span class="msb-update-date">{escape(u["date"])}</span><br>'
        f'<a href="{escape(u["href"])}">{escape(u["text"])}</a></li>'
        for u in latest_updates_list(data, m)
    )

    faqs = [
        (
            "What are the best weapons in Monster Survivors right now?",
            f"For Patch v{data['ios_version']} late-game clears, our {m['n_s_weapons']} S-tier community picks are {m['s_weapon_names']}. Run Plasma Beam (Echo) or Chain Lightning for crowd clear, Sword for melee knockback and boss damage, and Bat Gun for Life Steal."
        ),
        (
            "Which hero should you unlock first in Monster Survivors?",
            f"Balancio is the strongest early progression hero because Adrenaline Freak converts Movement Speed directly into damage. Once you save {fmt_int(data['echo_gem_cost'])} Gems or finish Summon Shards, unlock Echo first for exclusive access to Plasma Beam."
        ),
        (
            "When do all 4 weapon slots unlock during a run?",
            f"Official store parkour captures show Slot 1 starting unlocked at Level {sl['s1']}, with locked slot badges at {sl['later_words']} (exact slot timing can vary by mode or build preview), so picking Natural Lure early speeds up your full 4-weapon spike."
        ),
        (
            "What is the best gear set and pet combination?",
            f"Only {data['gear_set_pieces_required']} matching pieces are needed out of {data['gear_slots_total']} gear slots to trigger a set bonus. Most endgame setups run 4-piece Striker with Cursed Helmet (Dodge) or Seeker flex pieces, paired with Prospero (S-tier pet) for 50% in-run shop discounts."
        ),
        (
            "Are there any active Monster Survivors redeem codes?",
            f"As of {data['updated_label']}, no public in-game redeem code menu or active official promo codes have been found in VOODOO's mobile version of Monster Survivors. Earn Gems legitimately through chapter milestones, Battlepass rewards, and events."
        ),
        (
            "Is this guide for the VOODOO mobile app or the Switch and PS5 console versions?",
            f"Every build, weapon ranking, and gear table here covers VOODOO / Rivvy Games' mobile app (iOS v{data['ios_version']} and Android v{data['android_version']}). QubicGames publishes official VOODOO-licensed console ports on Nintendo Switch and PlayStation (PS4 playable on PS5) with separate patch pacing and trophies, while Monster Survivors: Hunting Wilds (Kanuni Games) is a different game."
        ),
    ]

    main_html = f"""<main id="main" class="hub-main">
<section class="msb-hero-band">
  <div class="msb-hero-inner">
    <div class="msb-hero-copy">
      <div class="msb-status-strip">
        <span class="msb-pill msb-pill-unofficial">Unofficial Fan Guide</span>
        <span class="msb-pill msb-pill-ver">iOS v{escape(data["ios_version"])} · Android v{escape(data["android_version"])}</span>
        <span>Free · Updated {escape(data["updated_label"])}</span>
      </div>
      <h1>Monster Survivors Best Guide &amp; Meta Hub</h1>
      <p class="msb-hero-lead">Skip guesswork on waves and bosses. Compare all {m["n_weapons"]} weapons, test 4-slot loadouts, plan your {fmt_int(data["echo_gem_cost"])}-gem hero unlock, and build the 4+2 gear and pet meta for VOODOO's Monster Survivors.</p>
      <div class="msb-hero-ctas">
        <a class="btn btn-primary" href="{BASE}best-weapons/">Weapon Tier List ({m["n_weapons"]})</a>
        <a class="btn btn-secondary" href="{BASE}best-builds/">4-Slot Build Checker</a>
      </div>
    </div>
    <div class="msb-hero-visual">
      <div class="msb-visual-frame">
        <img src="/assets/{GAME}/promo/hero-arena-800.webp" width="{hw}" height="{hh}" loading="eager" alt="Monster Survivors top-down horde combat showing four equipped weapon slots and beam attacks">
      </div>
      <div class="msb-hero-thumbs" aria-label="Top S-tier weapons">
        {hero_thumbs}
      </div>
    </div>
  </div>
</section>

<div class="msb-meta-strip msb-meta-cards">
  <div class="msb-meta-grid">
    <a class="msb-meta-card" href="{BASE}best-weapons/?tier=s#weapon-table">
      {icon_img(w_by_slug["plasma-beam"]["icon"], alt="")}
      <div><small>#1 Meta Weapon</small><strong>{escape(m["top_weapon"])}</strong></div>
    </a>
    <a class="msb-meta-card" href="{BASE}best-heroes/?hero=echo#hero-table">
      {icon_img(h_by_slug["echo"]["icon"], alt="")}
      <div><small>#1 Carry Hero</small><strong>{escape(m["top_hero"])}</strong></div>
    </a>
    <a class="msb-meta-card" href="{BASE}best-gear-and-pets/#gear-table">
      {icon_img("/assets/monster-survivors-best/icons/gear-gloves.webp", alt="")}
      <div><small>Best 4+2 Gear</small><strong>Striker + Cursed</strong></div>
    </a>
    <a class="msb-meta-card" href="{BASE}best-gear-and-pets/#pet-table">
      {icon_img("/assets/monster-survivors-best/icons/pet-prospero.webp", alt="")}
      <div><small>#1 Stage Pet</small><strong>Prospero (Clover)</strong></div>
    </a>
  </div>
</div>

<div class="msb-wrap">
  <nav class="msb-quick-jumps" aria-label="Quick section jump">
    <a href="{BASE}best-weapons/">Weapons</a>
    <a href="{BASE}best-builds/">Builds</a>
    <a href="{BASE}best-heroes/">Heroes</a>
    <a href="{BASE}best-gear-and-pets/">Gear &amp; Pets</a>
    <a href="{BASE}beginner-tips-and-fixes/">Tips &amp; Fixes</a>
    <a href="#faq">Quick FAQ</a>
  </nav>

  <section class="msb-entries" data-hub-entries id="guides">
    <h2>Start With Your Exact Monster Survivors Goal</h2>
    <div class="msb-entries-grid">
      <a class="msb-entry msb-entry-wide" href="{BASE}best-weapons/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/plasma-beam.webp", alt="")}
          <h3>Best Weapons &amp; Tier List ({m["n_weapons"]} Ranked)</h3>
        </div>
        <p>Filter all {m["n_weapons"]} weapons by S/A/B tier and job (Crowd Clear, Boss DPS, Sustain), check starter picks, and copy winning 4-slot weapon combos.</p>
        <span class="msb-entry-cta">Open filterable weapon tier list →</span>
      </a>
      <a class="msb-entry msb-entry-wide msb-entry-accent" href="{BASE}best-builds/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/sword.webp", alt="")}
          <h3>Best Builds &amp; 4-Slot Synergy Checker ({m["n_builds"]} Meta Setups)</h3>
        </div>
        <p>Copy ready-to-run builds for Echo, Balancio, Arcanix, Miyu, and Rootsy, check Lvl {escape(sl["all_slash"])} slot tempo, and score your own 4-weapon + gear loadout live.</p>
        <span class="msb-entry-cta">Launch 4-slot build checker →</span>
      </a>
      <a class="msb-entry msb-entry-compact" href="{BASE}echo-build/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/hero-echo.webp", alt="")}
          <h3>Echo Best Build ({m["n_echo_variants"]} Plasma Variants)</h3>
        </div>
        <p>Legendary Plasma Beam pull mechanics, Overdrive Lv 1–3 tree, Dodge slow-motion control, VR Headset picks, and 4+2 Striker gear.</p>
        <span class="msb-entry-cta">Open Echo build guide →</span>
      </a>
      <a class="msb-entry msb-entry-compact" href="{BASE}weapon-combos-tier-list/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/shotgun.webp", alt="")}
          <h3>Weapon Combos Tier List ({m["n_combos"]} Ranked)</h3>
        </div>
        <p>Compare all {m["n_combos"]} S/A/B 4-slot weapon combos, duplicate Sword gold-merge setups, and no-Echo F2P survival pairings.</p>
        <span class="msb-entry-cta">See weapon combos tier list →</span>
      </a>
      <a class="msb-entry msb-entry-compact" href="{BASE}best-heroes/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/hero-arcanix.webp", alt="")}
          <h3>Best Heroes &amp; Unlocks ({m["n_heroes"]} Heroes)</h3>
        </div>
        <p>Compare Echo, Balancio, Arcanix, Miyu, and Rootsy perks, Level 40 stat scaling, and the {fmt_int(data["echo_gem_cost"])}-gem unlock order.</p>
        <span class="msb-entry-cta">See hero rankings →</span>
      </a>
      <a class="msb-entry msb-entry-half" href="{BASE}best-gear-and-pets/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/gear-helmet.webp", alt="")}
          <h3>Best Gear Sets ({m["n_gear"]}), Pets ({m["n_pets"]}) &amp; Gilded Cores</h3>
        </div>
        <p>Master 4+2 Striker/Cursed/Seeker mixing, rank all {m["n_pets"]} pets (Prospero vs Shimmerling), check Dragon Egg, and plan Level 30+ Gilded Core upgrades.</p>
        <span class="msb-entry-cta">Compare gear &amp; pets →</span>
      </a>
      <a class="msb-entry msb-entry-half" href="{BASE}beginner-tips-and-fixes/">
        <div class="msb-entry-top">
          {icon_img("/assets/monster-survivors-best/icons/skill-resilience.webp", alt="")}
          <h3>Beginner Tips, Dodge &amp; Crash Fixes</h3>
        </div>
        <p>First 30 minutes checklist, staggered dodging, iPhone/Android ad-freeze &amp; lag fixes, and official redeem code status.</p>
        <span class="msb-entry-cta">Fix crashes &amp; learn dodge →</span>
      </a>
    </div>
  </section>

  <section class="msb-split" id="meta-snapshot">
    <div>
      <h2>Patch v{escape(data["ios_version"])} Top Weapons Snapshot</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Weapon</th><th>Tier</th><th>Primary Role</th><th>How to Unlock</th></tr>
          </thead>
          <tbody>
            {preview_rows}
          </tbody>
        </table>
      </div>
      <p><a class="btn btn-primary" href="{BASE}best-weapons/?tier=s#weapon-table">Filter all {m["n_weapons"]} weapons</a></p>
    </div>
    <aside class="msb-updates-box" id="updates">
      <h2>Latest Updates</h2>
      <ul class="msb-update-list">{updates_html}</ul>
    </aside>
  </section>

  <section id="which-version">
    <h2>About Monster Survivors (VOODOO Mobile)</h2>
    <p>Monster Survivors (also listed as <em>Monster Survivors: Last Stand</em>) is a 3D top-down roguelike action survival game published by VOODOO and developed by Rivvy Games for iOS ({escape(data["ios_version"])}, {escape(m["ios_mb"])}, {escape(data["ios_min_os"])}, {fmt_int(data["ios_ratings_count"])} US ratings at {data["ios_rating_score"]:.2f}/5) and Android ({escape(data["android_version"])}, {escape(data["android_reviews_label"])} reviews at {data["android_rating_score"]:.1f}/5). Official downloads: {ext_link(data["ios_url"], "Apple App Store")} and {ext_link(data["android_url"], "Google Play Store")}.</p>
    <p>Want another reference for the mobile RPG edition of Monster Survivors by VOODOO? Check our dedicated <a href="https://monstersurvivors.plus/guides/">VOODOO Monster Survivors walkthrough &amp; tier list</a> for weapon paths, hero builds, and version notes.</p>
  </section>

  {faq_block(faqs)}
</div>
</main>"""

    title = "Monster Survivors Best Guide: Weapons, Builds, Heroes & Gear"
    desc = f"Monster Survivors best weapons ({m['n_weapons']} ranked), Echo build, {m['n_combos']} combos, {m['n_builds']}-hero build checker, {m['n_pets']} pets, and fixes (v{data['ios_version']})."
    html = shell(BASE, title, desc, main_html, f"/assets/{GAME}/promo/hero-arena-800.webp", data_format="hub", is_hub=True)
    return html, faqs


def build_weapons(data: dict, m: dict):
    weapons = data["weapons"]
    by_tier = {"S": [], "A": [], "B": []}
    for w in weapons:
        by_tier.setdefault(w["tier"], []).append(w)

    sl = fmt_slots(data)
    def chips_for(t):
        return "".join(
            f'<a class="tier-chip" href="#weapon-{escape(w["slug"])}">'
            f'{icon_or_badge(w["icon"], w.get("monogram", ""), alt="")}<span>{escape(w["name"])}</span></a>'
            for w in by_tier.get(t, [])
        )

    rows = "".join(
        f'<tr id="weapon-{escape(w["slug"])}" data-slug="{escape(w["slug"])}" data-name="{escape(w["name"])}" '
        f'data-tier="{escape(w["tier"].lower())}" data-tier-order="{w["tier_order"]}" data-rank="{w["rank"]}" '
        f'data-role-key="{escape(w["role_key"])}">'
        f'<td><div class="entity-cell">{icon_or_badge(w["icon"], w.get("monogram", ""), alt="")}<span>{escape(w["name"])}</span></div></td>'
        f'<td>{tier_badge(w["tier"])}</td>'
        f'<td>{escape(w["role_label"])}</td>'
        f'<td>{escape(w["best_upgrades"])}</td>'
        f'<td>{escape(fmt_unlock(w["unlock"], data))}</td>'
        f'<td>{escape(w["summary"])}</td>'
        f'</tr>'
        for w in weapons
    )

    faqs = [
        (
            "What is the #1 best weapon in Monster Survivors?",
            f"Plasma Beam ranks #1 for late-game wave clear once you unlock Echo, while Sword is the best universal weapon across every hero because it scales both knockback defense and boss damage."
        ),
        (
            "What is the best starting weapon for new Monster Survivors accounts?",
            "Pick Sword first whenever it appears in your early weapon pool. If Sword is not available yet, Crossbow or Chain Lightning carries early chapters cleanly until you unlock Echo and Bat Gun."
        ),
        (
            "How many weapons can you carry in one run?",
            f"You can carry up to 4 weapons simultaneously. Official parkour gameplay captures display Slot 1 open at Level {sl['s1']} with locked slot badges at {sl['later_words']} (exact timing can vary by mode or build preview)."
        ),
        (
            "Why do high-wave builds run Bat Gun alongside Plasma Beam?",
            "Plasma Beam melts dense crowds but gives zero recovery. Bat Gun rolls high Life Steal (community-reported up to 50%), turning rapid hits into continuous healing against boss projectiles."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Best Weapons &amp; Tier List</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated 2026-12-26 · Community-Reported Rankings</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">VOODOO Mobile Weapon Meta ({m["n_weapons"]} Ranked)</span>
  <p><strong>VOODOO's Monster Survivors (iOS v{escape(data["ios_version"])} / Android v{escape(data["android_version"])}) rankings as of Dec 26, 2026:</strong> For late-game survival, prioritize our {m["n_s_weapons"]} S-tier picks: <strong>{escape(m["s_weapon_names"])}</strong>. Pair one screen-clear weapon (Plasma Beam or Chain Lightning) with Sword (Energy Blade), Bat Gun for Life Steal, and Shotgun or Sniper for bosses—or jump to our <a href="{BASE}weapon-combos-tier-list/">full {m["n_combos"]}-setup Weapon Combos Tier List</a>.</p>
</div>

<div class="tier-grid" aria-label="Monster Survivors Weapon Tier List">
  <div class="tier-row tier-s">
    <div class="tier-label">S<small>Meta Core</small></div>
    <div class="tier-chips">{chips_for("S")}</div>
  </div>
  <div class="tier-row tier-a">
    <div class="tier-label">A<small>Strong</small></div>
    <div class="tier-chips">{chips_for("A")}</div>
  </div>
  <div class="tier-row tier-b">
    <div class="tier-label">B<small>Early / Flex</small></div>
    <div class="tier-chips">{chips_for("B")}</div>
  </div>
</div>

<section id="by-goal">
  <h2>Best Weapons by Job</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#by-goal">Best by Role</a>
    <a href="#weapon-table">All {m["n_weapons"]} Weapons Table</a>
    <a href="#weapon-combos">4-Slot Combos</a>
    <a href="#upgrade-caps">Upgrade Milestones</a>
    <a href="#faq">FAQ</a>
  </nav>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-off</th></tr>
      </thead>
      <tbody>
        <tr><td><strong>Best Overall Late Game</strong></td><td>Plasma Beam + Sword</td><td>Full-lane piercing clear paired with melee knockback and boss damage.</td><td>Plasma Beam requires unlocking Echo first.</td></tr>
        <tr><td><strong>Best Starter / F2P</strong></td><td>Sword + Chain Lightning</td><td>Available early, strong knockback, zero exclusive hero gate.</td><td>Needs Bat Gun or Thirst card for late-game sustain.</td></tr>
        <tr><td><strong>Best Boss Killer</strong></td><td>Shotgun / Sniper / Sword</td><td>High focused burst chunks down bosses like Burnt Baron quickly.</td><td>Weak solo wave clear; always pair with AoE.</td></tr>
        <tr><td><strong>Best Survival &amp; Sustain</strong></td><td>Bat Gun + Water Gun</td><td>Community-reported up to 50% Life Steal recovery plus pushback spacing.</td><td>Lower raw boss DPS unless paired with Sword/Shotgun.</td></tr>
      </tbody>
    </table>
  </div>
  {shot_fig(f"/assets/{GAME}/frames/weapons-upgrade-ui.webp", "Monster Survivors weapon armory screen highlighting Plasma Beam as exclusive alongside Shuriken, Sniper, and Blaster cards with Level, DMG, Rank, and Lv 31/41/51 milestone locks", eager=True)}
</section>

<section id="weapon-table" data-filter-root data-noun="weapons">
  <h2>All {m["n_weapons"]} Weapons Ranked &amp; Filterable Table</h2>
  <div class="tool-panel">
    <div class="chip-row" role="group" aria-label="Filter weapons by tier">
      <button type="button" class="chip-btn" data-chip-filter="all" aria-pressed="true">All ({m["n_weapons"]})</button>
      <button type="button" class="chip-btn" data-chip-filter="s" aria-pressed="false">S-Tier ({m["n_s_weapons"]})</button>
      <button type="button" class="chip-btn" data-chip-filter="a" aria-pressed="false">A-Tier ({m["n_a_weapons"]})</button>
      <button type="button" class="chip-btn" data-chip-filter="b" aria-pressed="false">B-Tier ({m["n_b_weapons"]})</button>
    </div>
    <div class="filter-bar">
      <div class="filter-field">
        <label for="wf-search">Search weapon or stat</label>
        <input id="wf-search" type="search" data-filter="search" placeholder="e.g. Plasma, Life Steal, Echo...">
      </div>
      <div class="filter-field">
        <label for="wf-tier">Tier</label>
        <select id="wf-tier" data-filter="tier">
          <option value="all">All Tiers</option>
          <option value="s">S-Tier</option>
          <option value="a">A-Tier</option>
          <option value="b">B-Tier</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="wf-role">Combat Job</label>
        <select id="wf-role" data-filter="role">
          <option value="all">All Roles</option>
          <option value="crowd-clear">Crowd Clear</option>
          <option value="boss-dps">Boss DPS</option>
          <option value="sustain">Sustain / Control</option>
          <option value="all-rounder">All-Rounder</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="wf-sort">Sort by</label>
        <select id="wf-sort" data-filter="sort">
          <option value="rank">Meta Rank</option>
          <option value="tier">Tier (S → B)</option>
          <option value="name">Name (A → Z)</option>
        </select>
      </div>
      <button type="button" class="btn btn-ghost" data-filter="reset">Reset</button>
    </div>
    <p class="status-line" data-role="status" aria-live="polite">Showing {m["n_weapons"]} of {m["n_weapons"]} weapons</p>
  </div>

  <div class="table-wrap">
    <table class="data-table" data-filter-table>
      <thead>
        <tr><th>Weapon</th><th>Tier</th><th>Role</th><th>Best Augments</th><th>Unlock</th><th>Why It Ranks Here</th></tr>
      </thead>
      <tbody>
        {rows}
        <tr class="empty-row is-hidden"><td colspan="6">No weapons match those filters. Clear search or click Reset.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="weapon-combos">
  <h2>Top 4-Slot Weapon Combos</h2>
  <div class="card-grid">
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/plasma-beam.webp", alt="")}Endgame 4-Slot Meta (Echo)</h3>
      <p><strong>Plasma Beam + Sword + Bat Gun + Shotgun.</strong> Covers full-screen mob density, close knockback, community-reported up to 50% Life Steal recovery, and boss burst. Follow our <a href="{BASE}echo-build/">full Echo Build guide</a> or test swaps in the <a href="{BASE}best-builds/">4-Slot Loadout Checker</a>.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/sword.webp", alt="")}No-Echo Progression Combo</h3>
      <p><strong>Sword + Chain Lightning + Bat Gun + Water Gun (or Wand).</strong> Works smoothly on <a href="{BASE}best-heroes/#hero-balancio">Balancio</a> and <a href="{BASE}best-heroes/#hero-arcanix">Arcanix</a> while you save {fmt_int(data["echo_gem_cost"])} Gems for Echo.</p>
    </div>
  </div>
  <p>Need duplicate Sword gold-merge setups, Guardian projectile-deflection walls, or Fist melee pairings? Compare all {m["n_combos"]} ranked setups in our <a href="{BASE}weapon-combos-tier-list/">Monster Survivors Weapon Combos Tier List ({m["n_combos"]} Ranked)</a>.</p>
</section>

<section id="upgrade-caps">
  <h2>Account Upgrade Priority &amp; Level 30+ Caps</h2>
  <p>Persistent weapon upgrades and rarity ranks often outweigh a one-tier gap on base gear. Focus gold and scraps on merging your core Sword and primary AoE weapon first. Once a weapon hits Level 30, advancing into the Lv 31 / Lv 41 / Lv 51 perk slots requires rare Gilded Cores—see our <a href="{BASE}best-gear-and-pets/#gilded-cores">Gilded Core &amp; gear priority guide</a> before investing heavily in B-tier starter guns.</p>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = f"Monster Survivors Best Weapons & Tier List ({m['n_weapons']} Ranked)"
    desc = f"Filter all {m['n_weapons']} VOODOO Monster Survivors weapons by S/A/B tier and role: Plasma Beam, Sword, Bat Gun, Fist, Guardian, Bow, and combos (v{data['ios_version']})."
    html = shell(f"{BASE}best-weapons/", title, desc, main_html, f"/assets/{GAME}/frames/weapons-upgrade-ui.webp", data_format="tier", has_tools=True)
    return html, faqs


def build_weapon_combos(data: dict, m: dict):
    combos = data["weapon_combos"]
    w_map = {w["slug"]: w for w in data["weapons"]}
    by_tier = {"S": [], "A": [], "B": []}
    for c in combos:
        by_tier.setdefault(c["tier"], []).append(c)

    sl = fmt_slots(data)

    def chips_for(t):
        return "".join(
            f'<a class="tier-chip" href="#combo-{escape(c["slug"])}">'
            f'{icon_img(c["lead_icon"], alt="")}<span>{escape(c["short_name"])}</span></a>'
            for c in by_tier.get(t, [])
        )

    rows = []
    for c in combos:
        w_icons = "".join(
            icon_or_badge(w_map[ws]["icon"], w_map[ws].get("monogram", ""), alt="")
            for ws in c["weapons"] if ws in w_map
        )
        rows.append(
            f'<tr id="combo-{escape(c["slug"])}" data-slug="{escape(c["slug"])}" data-name="{escape(c["short_name"])}" '
            f'data-tier="{escape(c["tier"].lower())}" data-tier-order="{c["tier_order"]}" data-rank="{c["rank"]}" '
            f'data-role-key="{escape(c["role_key"])}">'
            f'<td><div class="entity-cell">{icon_img(c["lead_icon"], alt="")}<span><strong>{escape(c["short_name"])}</strong><br><small>{escape(c["name"])}</small></span></div></td>'
            f'<td>{tier_badge(c["tier"])}</td>'
            f'<td>{escape(c["role_label"])}</td>'
            f'<td>{escape(c["hero_fit"])}</td>'
            f'<td><div class="entity-cell">{w_icons}</div></td>'
            f'<td>{escape(c["summary"])} <strong>Trade-off:</strong> {escape(fmt_unlock(c["tradeoff"], data))}</td>'
            f'</tr>'
        )
    rows_html = "".join(rows)

    faqs = [
        (
            "What is the #1 best weapon combo in Monster Survivors?",
            "Plasma Beam + Sword (Energy Blade) + Bat Gun + Shotgun on Echo is the top late-game 4-slot weapon combo, combining piercing lane clear, melee knockback, Life Steal sustain, and boss burst."
        ),
        (
            "What is the best Monster Survivors weapon combo without Echo?",
            "Run Sword + Chain Lightning + Bat Gun + Water Gun on Balancio, Arcanix, or Miyu. Chain Lightning handles wide swarms while Sword, Bat Gun, and Water Gun lock down sustain and spacing."
        ),
        (
            "Should you stack duplicate Swords to merge Gold or run 4 different weapons?",
            "Grab duplicate Swords early whenever the shop feeds them so you can rush a Gold or Legendary Sword power spike fast, then round out your remaining slots with AoE clear (Plasma Beam or Chain Lightning) and Bat Gun Life Steal."
        ),
        (
            "What weapon combo handles heavy ranged bullet waves best?",
            "Pair Bat Gun + Sword + Guardian + Water Gun. Guardian's orbiting blades deflect incoming ranged projectiles while Bat Gun Life Steal and Water Gun pushback stabilize your dodge lanes."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Weapon Combos Tier List</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated 2026-12-26 · {m["n_combos"]} Ranked 4-Slot Combos</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">Best 4-Slot Weapon Combos ({m["n_combos"]} Ranked)</span>
  <p><strong>VOODOO's Monster Survivors (iOS v{escape(data["ios_version"])} / Android v{escape(data["android_version"])}) rankings as of Dec 26, 2026:</strong> Our {m["n_s_combos"]} S-tier weapon combos are <strong>{escape(m["s_combo_names"])}</strong>. Every winning 4-slot loadout balances screen clear, melee knockback or boss burst, and Life Steal recovery once all slots open (Lvl {escape(sl["all_slash"])} in parkour captures).</p>
</div>

<div class="tier-grid" aria-label="Monster Survivors Weapon Combos Tier List">
  <div class="tier-row tier-s">
    <div class="tier-label">S<small>Top Meta</small></div>
    <div class="tier-chips">{chips_for("S")}</div>
  </div>
  <div class="tier-row tier-a">
    <div class="tier-label">A<small>Strong</small></div>
    <div class="tier-chips">{chips_for("A")}</div>
  </div>
  <div class="tier-row tier-b">
    <div class="tier-label">B<small>Starter</small></div>
    <div class="tier-chips">{chips_for("B")}</div>
  </div>
</div>

<section id="combo-table" data-filter-root data-noun="weapon combos">
  <h2>All {m["n_combos"]} Weapon Combos Ranked &amp; Filterable Table</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#combo-table">All {m["n_combos"]} Combos</a>
    <a href="#merge-vs-mix">Gold Merge vs 4 Unique</a>
    <a href="#combo-by-goal">Best by Goal</a>
    <a href="#combo-tips">Synergy Rules</a>
    <a href="#faq">FAQ</a>
  </nav>
  <div class="tool-panel">
    <div class="chip-row" role="group" aria-label="Filter weapon combos by tier">
      <button type="button" class="chip-btn" data-chip-filter="all" aria-pressed="true">All ({m["n_combos"]})</button>
      <button type="button" class="chip-btn" data-chip-filter="s" aria-pressed="false">S-Tier ({m["n_s_combos"]})</button>
      <button type="button" class="chip-btn" data-chip-filter="a" aria-pressed="false">A-Tier ({m["n_a_combos"]})</button>
      <button type="button" class="chip-btn" data-chip-filter="b" aria-pressed="false">B-Tier ({m["n_b_combos"]})</button>
    </div>
    <div class="filter-bar">
      <div class="filter-field">
        <label for="cf-search">Search weapon or hero</label>
        <input id="cf-search" type="search" data-filter="search" placeholder="e.g. Sword, Echo, Bat Gun, Guardian...">
      </div>
      <div class="filter-field">
        <label for="cf-tier">Tier</label>
        <select id="cf-tier" data-filter="tier">
          <option value="all">All Tiers</option>
          <option value="s">S-Tier</option>
          <option value="a">A-Tier</option>
          <option value="b">B-Tier</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="cf-role">Combo Focus</label>
        <select id="cf-role" data-filter="role">
          <option value="all">All Playstyles</option>
          <option value="endgame-clear">Late-Game Clear</option>
          <option value="f2p-sustain">F2P / Sustain</option>
          <option value="boss-burst">Boss Burst</option>
          <option value="early-game">Early Starter</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="cf-sort">Sort by</label>
        <select id="cf-sort" data-filter="sort">
          <option value="rank">Meta Rank</option>
          <option value="tier">Tier (S → B)</option>
          <option value="name">Name (A → Z)</option>
        </select>
      </div>
      <button type="button" class="btn btn-ghost" data-filter="reset">Reset</button>
    </div>
    <p class="status-line" data-role="status" aria-live="polite">Showing {m["n_combos"]} of {m["n_combos"]} weapon combos</p>
  </div>

  <div class="table-wrap">
    <table class="data-table" data-filter-table>
      <thead>
        <tr><th>Weapon Combo</th><th>Tier</th><th>Focus</th><th>Best Hero</th><th>Core Slots</th><th>Why It Wins &amp; Trade-off</th></tr>
      </thead>
      <tbody>
        {rows_html}
        <tr class="empty-row is-hidden"><td colspan="6">No weapon combos match those filters. Clear search or click Reset.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="merge-vs-mix">
  <h2>Duplicate Weapon Gold Merging vs 4 Unique Weapons</h2>
  {shot_fig(f"/assets/{GAME}/frames/combat-4-slots-hud.webp", "Monster Survivors 4-slot weapon HUD showing four active weapon icons during a high-density wave")}
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr><th>Strategy</th><th>Example 4-Slot Lineup</th><th>When to Pick It</th><th>Main Risk</th></tr>
      </thead>
      <tbody>
        <tr><td><strong>Duplicate Core Merge (Pure Melt)</strong></td><td>2x–3x Sword (merge to Gold/Legendary) + Plasma Beam or Wand</td><td>Shop offers multiple Swords early; rushing Gold Sword spikes wave and boss DPS immediately.</td><td>Lower utility coverage if you skip Bat Gun sustain too long.</td></tr>
        <tr><td><strong>4-Unique-Role Coverage</strong></td><td>Plasma Beam (or Chain Lightning) + Sword + Bat Gun + Shotgun</td><td>Standard late-game chapters (50+ / World 75+) with mixed swarms, ranged orbs, and timed bosses.</td><td>Slower single-weapon Gold merge if shop rolls spread thin.</td></tr>
        <tr><td><strong>Projectile-Control Hybrid</strong></td><td>Bat Gun + Sword + Guardian + Water Gun (or Bow)</td><td>Ranged-heavy arenas where bullet density kills glass-cannon setups before bosses spawn.</td><td>Requires Crit/Attack Speed upgrades on Sword to clear boss timers.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="combo-by-goal">
  <h2>Pick Your Combo by Stage &amp; Hero Unlock</h2>
  <div class="card-grid">
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/plasma-beam.webp", alt="")}Have Echo Unlocked?</h3>
      <p>Lock in <strong>Echo Endgame Quad</strong> (Plasma Beam + Sword + Bat Gun + Shotgun), read our <a href="{BASE}echo-build/">full Echo Plasma Beam &amp; Overdrive guide</a>, or test swaps in the <a href="{BASE}best-builds/?preset=echo-endgame#loadout-checker">Echo Loadout Checker preset</a>.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/sword.webp", alt="")}Playing F2P Before Echo?</h3>
      <p>Run <strong>F2P Sustain &amp; Clear</strong> (Sword + Chain Lightning + Bat Gun + Water Gun) on Balancio or Arcanix—load the <a href="{BASE}best-builds/?preset=balancio-f2p#loadout-checker">Balancio F2P Checker preset</a>.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/sniper.webp", alt="")}Stuck on a Boss Timer?</h3>
      <p>Switch to <strong>Dual Boss Melter</strong> (Sword + Sniper + Shotgun + Chain Lightning) with <a href="{BASE}best-builds/?preset=miyu-boss-hunter#loadout-checker">Miyu Boss Hunter preset</a> and 4pc Striker gear.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/crossbow.webp", alt="")}Need Single-Weapon Ranks?</h3>
      <p>Check individual unlocks, augments, and all {m["n_weapons"]} weapon roles in our <a href="{BASE}best-weapons/">VOODOO Weapons Tier List ({m["n_weapons"]} Ranked)</a>.</p>
    </div>
  </div>
</section>

<section id="combo-tips">
  <h2>4 Rules to Make Any Weapon Combo Scale Past Wave 50</h2>
  <ol class="step-list">
    <li><strong>Always Pair AoE + Boss Burst:</strong> Never fill all four slots with pure crowd-clear picks (Plasma Beam, Chain Lightning, Wand, Shuriken); keep Sword, Shotgun, or Sniper for bosses.</li>
    <li><strong>Prioritize Attack Speed &amp; Range Lv 3:</strong> Faster fire rate multiplies both damage and Bat Gun Life Steal ticks, while hitting Range Level 3 unlocks key long-range crit uptime.</li>
    <li><strong>Merge Core Weapons Early:</strong> Combining duplicate Swords or Fists to Gold/Legendary outscales holding four unmerged Level 1 weapons.</li>
    <li><strong>Match Your 4+2 Gear &amp; Pet:</strong> Pair aggressive combos with <a href="{BASE}best-gear-and-pets/">4-piece Striker + Cursed Helmet and Prospero</a> so 50% Legendary shop discounts accelerate mid-run weapon merges.</li>
  </ol>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = f"Monster Survivors Weapon Combos Tier List ({m['n_combos']} Ranked)"
    desc = f"Rank all {m['n_combos']} Monster Survivors 4-slot weapon combos for Patch v{data['ios_version']}: Echo Plasma Beam, F2P Bat Gun sustain, Gold Sword merging, and boss setups."
    html = shell(f"{BASE}weapon-combos-tier-list/", title, desc, main_html, f"/assets/{GAME}/frames/combat-4-slots-hud.webp", data_format="tier", has_tools=True)
    return html, faqs


def build_builds(data: dict, m: dict):
    w_map = {w["slug"]: w for w in data["weapons"]}
    h_map = {h["slug"]: h for h in data["heroes"]}
    g_map = {g["slug"]: g for g in data["gear_sets"]}
    p_map = {p["slug"]: p for p in data["pets"]}

    sl = fmt_slots(data)
    loadout_cards = []
    for b in data["builds"]:
        hero = h_map[b["hero"]]
        gear = g_map[b["gear"]]
        pet = p_map[b["pet"]]
        slot_html = "".join(
            f'<div class="slot-pill">{icon_or_badge(w_map[ws]["icon"], w_map[ws].get("monogram", ""), alt="")}'
            f'<div><span>{escape(w_map[ws]["name"].split(" (")[0])}</span><small>Slot {i+1} · Lvl {data["slot_unlock_levels"][i]}</small></div></div>'
            for i, ws in enumerate(b["weapons"])
        )
        deep_link = (
            f' · <a href="{BASE}echo-build/">Full Echo Plasma Beam &amp; Overdrive guide →</a>'
            if b["hero"] == "echo" else ""
        )
        loadout_cards.append(
            f'<div class="loadout" id="build-{escape(b["id"])}">'
            f'<div class="loadout-head">{icon_or_badge(hero["icon"], hero.get("monogram", ""), alt="")}<div>'
            f'<h3>{escape(b["name"])}</h3>'
            f'<span class="badge badge-magenta">{escape(b["tag"])}</span> '
            f'<span class="badge badge-dark">{escape(hero["name"])}</span>'
            f'</div></div>'
            f'<p>{escape(b["why"])}</p>'
            f'<div class="loadout-slots">{slot_html}</div>'
            f'<p><strong>Gear &amp; Skills:</strong> {escape(gear["name"])} + {escape(pet["name"])} · {escape(", ".join(b["skills"][:3]))}{deep_link}</p>'
            f'</div>'
        )

    skill_rows = "".join(
        f'<tr>'
        f'<td><div class="entity-cell">{icon_img(s["icon"], alt="")}<span>{escape(s["name"])}</span></div></td>'
        f'<td><span class="badge badge-a">{escape(s["priority"])}</span></td>'
        f'<td>{escape(s["role"])}</td>'
        f'</tr>'
        for s in data["skill_cards"]
    )

    stat_rows = "".join(
        f'<tr><td><strong>#{st["rank"]} {escape(st["stat"])}</strong></td><td>{escape(st["target"])}</td><td>{escape(st["why"].replace("{SLOTS_LATER}", sl["later_slash"]))}</td></tr>'
        for st in data["stat_priorities"]
    )

    sub_rows = "".join(
        f'<tr><td><strong>{escape(b["name"])}</strong></td><td>{escape(sub["missing"])}</td><td>{escape(sub["swap"])}</td><td>{escape(sub["tradeoff"])}</td></tr>'
        for b in data["builds"] for sub in b["substitutions"]
    )

    checker_payload = {
        "weapons": [{"slug": w["slug"], "name": w["name"], "clear_score": w["clear_score"], "boss_score": w["boss_score"], "sustain_score": w["sustain_score"]} for w in data["weapons"]],
        "heroes": [{"slug": h["slug"], "name": h["name"], "clear_bonus": h["clear_bonus"], "boss_bonus": h["boss_bonus"], "sustain_bonus": h["sustain_bonus"]} for h in data["heroes"]],
        "gear": [{"slug": g["slug"], "name": g["name"], "boss_bonus": g["boss_bonus"], "sustain_bonus": g["sustain_bonus"]} for g in data["gear_sets"]],
        "pets": [{"slug": p["slug"], "name": p["name"]} for p in data["pets"]],
        "presets": [{"id": b["id"], "name": b["name"], "hero": b["hero"], "weapons": b["weapons"], "gear": b["gear"], "pet": b["pet"]} for b in data["builds"]],
    }

    w_opts = "".join(f'<option value="{escape(w["slug"])}">{escape(w["name"])} ({escape(w["tier"])})</option>' for w in data["weapons"])
    h_opts = "".join(f'<option value="{escape(h["slug"])}">{escape(h["name"])} ({escape(h["tier"])})</option>' for h in data["heroes"])
    g_opts = "".join(f'<option value="{escape(g["slug"])}">{escape(g["name"])}</option>' for g in data["gear_sets"])
    p_opts = "".join(f'<option value="{escape(p["slug"])}">{escape(p["name"])}</option>' for p in data["pets"])
    preset_btns = "".join(f'<button type="button" class="chip-btn" data-preset="{escape(b["id"])}">{escape(b["name"].split(" ")[0])} Preset</button>' for b in data["builds"])

    faqs = [
        (
            "What is the best Echo build in Monster Survivors?",
            "Run Plasma Beam + Sword + Bat Gun + Shotgun on Echo with 4-piece Striker plus Cursed Helmet/Seeker flex pieces and Prospero as your pet. Prioritize Attack Speed, Pierce, Scavenger, Muscles Unleashed, and Thirst."
        ),
        (
            "What stat upgrade order works best during a run?",
            "Prioritize Attack Speed first to multiply hit frequency and Life Steal procs, followed by Damage and Critical Chance, then Range/Area Size, and finally Movement Speed and Dodge for late-wave projectile safety."
        ),
        (
            "Why should you grab Scavenger and Natural Lure early?",
            f"Natural Lure pulls XP cubes across a wide radius so you reach later weapon slot unlocks ({sl['later_words']} in store parkour captures) faster, while Scavenger scales material income and late-run attack bonuses."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Best Builds &amp; 4-Slot Loadouts</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated {escape(data["updated"])}</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">Best Build Formula ({m["n_builds"]} Setups)</span>
  <p>Every winning Monster Survivors build balances <strong>1 screen clear</strong> (Plasma Beam / Chain Lightning), <strong>Sword</strong>, <strong>Bat Gun</strong> (Life Steal), and <strong>1 boss melter or deflector</strong> (Shotgun / Sniper / Guardian). Running Echo? Jump straight to our dedicated <a href="{BASE}echo-build/">Echo Plasma Beam &amp; Overdrive build guide</a>.</p>
</div>

{loadout_cards[0]}

<section id="all-builds">
  <h2>All {m["n_builds"]} Meta Builds Compared</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#all-builds">All {m["n_builds"]} Builds</a>
    <a href="#loadout-checker">4-Slot Synergy Checker</a>
    <a href="#slot-pacing">Wave &amp; Stat Order</a>
    <a href="#skill-cards">Skill Cards ({m["n_skills"]})</a>
    <a href="#alternatives">Substitutions</a>
    <a href="#faq">FAQ</a>
  </nav>
  <div class="loadout-grid">
    {"".join(loadout_cards[1:])}
  </div>
</section>

<section id="loadout-checker" data-loadout-checker>
  <h2>Interactive 4-Slot Loadout Synergy Checker</h2>
  <p>Editorial role-coverage scorer: points sum unique weapon roles plus hero and gear bonuses (duplicate weapon slots are flagged and not double-counted; pet selection updates economy and utility notes rather than combat points).</p>
  <div class="tool-panel">
    <div class="chip-row" aria-label="Loadout presets">
      {preset_btns}
      <button type="button" class="btn btn-ghost" id="lc-reset">Reset to Echo Meta</button>
    </div>
    <div class="filter-bar">
      <div class="filter-field"><label for="lc-hero">Hero</label><select id="lc-hero">{h_opts}</select></div>
      <div class="filter-field"><label for="lc-gear">Gear Set (4+2)</label><select id="lc-gear">{g_opts}</select></div>
      <div class="filter-field"><label for="lc-pet">Pet</label><select id="lc-pet">{p_opts}</select></div>
    </div>
    <div class="filter-bar">
      <div class="filter-field"><label for="lc-w1">Slot 1 (Lvl {sl["s1"]})</label><select id="lc-w1">{w_opts}</select></div>
      <div class="filter-field"><label for="lc-w2">Slot 2 (Lvl {sl["s2"]})</label><select id="lc-w2">{w_opts.replace('value="sword"', 'value="sword" selected')}</select></div>
      <div class="filter-field"><label for="lc-w3">Slot 3 (Lvl {sl["s3"]})</label><select id="lc-w3">{w_opts.replace('value="bat-gun"', 'value="bat-gun" selected')}</select></div>
      <div class="filter-field"><label for="lc-w4">Slot 4 (Lvl {sl["s4"]})</label><select id="lc-w4">{w_opts.replace('value="shotgun"', 'value="shotgun" selected')}</select></div>
    </div>
    <div class="checker-output" aria-live="polite">
      <h3>Live Loadout Balance</h3>
      <div class="checker-metrics">
        <div class="metric-box"><strong id="lc-m-clear">--</strong><span>Crowd Clear</span></div>
        <div class="metric-box"><strong id="lc-m-boss">--</strong><span>Boss Burst</span></div>
        <div class="metric-box"><strong id="lc-m-sustain">--</strong><span>Sustain / Control</span></div>
        <div class="metric-box"><strong id="lc-m-grade">--</strong><span>Overall Verdict</span></div>
      </div>
      <ul class="checker-notes" id="lc-notes"></ul>
    </div>
  </div>
  <script type="application/json" id="loadout-checker-data">{safe_json_ld(checker_payload)}</script>
</section>

<section id="slot-pacing">
  <h2>Stage-by-Stage Upgrade Order</h2>
  <ol class="step-list">
    <li><strong>Opening Waves (Lvl {sl["s1"]}–{sl["s2"]}):</strong> Focus XP cubes and grab <strong>Natural Lure</strong>, <strong>Scavenger</strong>, <strong>Gunslinger</strong>, or <strong>Swift</strong> early. Push your starter weapon (Sword or Plasma Beam) rather than splitting coins across four weak Lv 1 guns.</li>
    <li><strong>Mid-Run Spike (Lvl {sl["s2"]}–{sl["s3"]}):</strong> Slot your second weapon once Slot 2 opens (opposite job from Slot 1: pair AoE with boss/melee) and prioritize <strong>Attack Speed</strong> + <strong>Damage</strong> so normal waves never box you in.</li>
    <li><strong>Late-Wave Stabilization (Lvl {sl["s3"]}–{sl["s4"]}):</strong> Fill Slots 3 and 4 as they open (shown as Lvl {sl["s3"]} and Lvl {sl["s4"]} in store parkour captures, while some combat previews display 4 equipped slots earlier at Lvl 7). Lock in <strong>Bat Gun</strong> (Life Steal) or <strong>Thirst</strong> plus <strong>Dodge</strong> before heavy boss bullet rings spawn.</li>
    <li><strong>Boss Phases (e.g., Burnt Baron):</strong> Keep moving in staggered arcs outside fire rings while Shotgun, Sniper, or Legendary Sword burns down the boss bar.</li>
  </ol>
  {shot_fig(f"/assets/{GAME}/frames/combat-4-slots-hud.webp", "Monster Survivors official combat preview showing four equipped weapon icons at the top HUD during a Level 7 horde wave")}
  <h3>In-Run Stat Priority (Level 50+ / World 75+)</h3>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Priority Stat</th><th>Target Window</th><th>Why It Matters</th></tr></thead>
      <tbody>{stat_rows}</tbody>
    </table>
  </div>
  <p>Looking strictly for 4-weapon pairings (including duplicate Sword merges and Guardian deflection)? See our <a href="{BASE}weapon-combos-tier-list/">Weapon Combos Tier List ({m["n_combos"]} Ranked)</a>.</p>
</section>

<section id="skill-cards">
  <h2>Verified In-Run Skill &amp; Power-Up Card Priority ({m["n_skills"]} Cards)</h2>
  {shot_fig(f"/assets/{GAME}/frames/hero-skill-cards.webp", "Monster Survivors hero skill cards grid displaying Resilience, Natural Lure, Sixth Sense, Thirst, Muscles Unleashed, Pulse Overload, Absorb, and Craft")}
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Skill Card</th><th>Priority</th><th>What It Solves</th></tr></thead>
      <tbody>{skill_rows}</tbody>
    </table>
  </div>
</section>

<section id="alternatives">
  <h2>Missing-Piece Substitutions</h2>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Build</th><th>If You Lack</th><th>Use Instead</th><th>Trade-off</th></tr></thead>
      <tbody>{sub_rows}</tbody>
    </table>
  </div>
</section>

<section id="mistakes">
  <h2>Common Build Mistakes to Avoid</h2>
  <ul>
    <li><strong>Stacking four AoE weapons with no boss burst:</strong> Plasma Beam + Chain Lightning + Wand + Shuriken melts swarms fast, then stalls hard against high-HP bosses. Keep Sword, Shotgun, or Sniper in one slot.</li>
    <li><strong>Over-stacking Pierce past 3–4 on Sword:</strong> Community upgrades show diminishing returns past 3–4 Pierce; pivot extra rolls into Attack Speed, Damage, and Crit.</li>
    <li><strong>Rerolling for Pandora's Box:</strong> Finding both Pandora's Box and its Key relies on double RNG and deals weak late-game tick damage compared to weapon merges.</li>
    <li><strong>Standing still on Rootsy past Wave 70:</strong> Late-chapter ranged mobs and pink boss orbs punish stationary play—pair Rootsy with Guardian deflection, Bat Gun Life Steal, and steady kiting.</li>
    <li><strong>Forcing a 6-piece gear set:</strong> Only 4 matching items are needed for the set bonus; keep 2 slots open for Strike Gloves or Cursed Helmet (<a href="{BASE}best-gear-and-pets/">see gear guide</a>).</li>
  </ul>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = f"Monster Survivors Best Builds & Loadout Checker ({m['n_builds']})"
    desc = f"Copy all {m['n_builds']} best Monster Survivors builds (Echo, Balancio, Arcanix, Miyu, Rootsy), check Lvl {sl['all_slash']} slot pacing, and score your 4-slot loadout."
    html = shell(f"{BASE}best-builds/", title, desc, main_html, f"/assets/{GAME}/frames/combat-4-slots-hud.webp", data_format="build", has_tools=True)
    return html, faqs


def build_echo_build(data: dict, m: dict):
    w_map = {w["slug"]: w for w in data["weapons"]}
    h_echo = {h["slug"]: h for h in data["heroes"]}["echo"]
    sl = fmt_slots(data)
    variants = data.get("echo_variants", [])
    overdrive_rows = "".join(
        f'<tr><td><strong>{escape(ov["tier"])}</strong></td><td>{escape(ov["effect"])}</td><td>{escape(ov["role"])}</td></tr>'
        for ov in data.get("echo_overdrive", [])
    )
    inrun_rows = "".join(
        f'<tr><td><strong>{escape(it["name"])}</strong></td><td><span class="badge badge-a">{escape(it["category"])}</span></td><td>{escape(it["why"])}</td></tr>'
        for it in data.get("echo_inrun_items", [])
    )
    variant_rows = []
    for v in variants:
        w_icons = "".join(
            icon_or_badge(w_map[ws]["icon"], w_map[ws].get("monogram", ""), alt="")
            for ws in v["weapons"] if ws in w_map
        )
        w_names = " + ".join(w_map[ws]["name"].split(" (")[0] for ws in v["weapons"] if ws in w_map)
        variant_rows.append(
            f'<tr id="variant-{escape(v["slug"])}">'
            f'<td><strong>{escape(v["name"])}</strong><br><span class="badge badge-magenta">{escape(v["tag"])}</span></td>'
            f'<td><div class="entity-cell">{w_icons}<span>{escape(w_names)}</span></div></td>'
            f'<td>{escape(v["gear"])}<br><small>Pet: {escape(v["pet"])}</small></td>'
            f'<td>{escape(v["best_for"])} <strong>Trade-off:</strong> {escape(v["tradeoff"])}</td>'
            f'</tr>'
        )
    variant_rows_html = "".join(variant_rows)

    lead_weapons = variants[0]["weapons"] if variants else ["plasma-beam", "sword", "bat-gun", "shotgun"]
    lead_slots = "".join(
        f'<div class="slot-pill">{icon_or_badge(w_map[ws]["icon"], w_map[ws].get("monogram", ""), alt="")}'
        f'<div><span>{escape(w_map[ws]["name"].split(" (")[0])}</span><small>Slot {i+1} · Lvl {data["slot_unlock_levels"][i]}</small></div></div>'
        for i, ws in enumerate(lead_weapons) if ws in w_map
    )

    echo_skill_slugs = ["muscles-unleashed", "pulse-overload", "thirst", "sixth-sense", "resilience", "natural-lure"]
    s_map = {s["slug"]: s for s in data["skill_cards"]}
    echo_skill_rows = "".join(
        f'<tr>'
        f'<td><div class="entity-cell">{icon_img(s_map[ss]["icon"], alt="")}<span>{escape(s_map[ss]["name"])}</span></div></td>'
        f'<td><span class="badge badge-a">{escape(s_map[ss]["priority"])}</span></td>'
        f'<td>{escape(s_map[ss]["role"])}</td>'
        f'</tr>'
        for ss in echo_skill_slugs if ss in s_map
    )

    faqs = [
        (
            "What is the best Echo build in Monster Survivors right now?",
            "The most consistent late-game Echo build runs Plasma Beam + Sword (Energy Blade) + Bat Gun + Shotgun with 4-piece Striker + Cursed Helmet (or Seeker 2pc) and Prospero as your pet. Push Plasma Beam to Legendary first so its piercing beams pull enemies inward, then level Attack Speed, Scavenger, Dodge, and Tank."
        ),
        (
            "Should Echo stack 2 to 4 Plasma Beams or run 4 different weapons?",
            "If the in-run shop feeds duplicate Plasma Beams early, stacking 2x–4x Legendary Plasma Beams creates an overlapping pull web that melts normal waves. If high-HP end bosses stall a pure beam stack, keep Sword (knockback and boss DPS) and Bat Gun (Life Steal) in Slots 3–4."
        ),
        (
            "Why does Echo feel weak in early waves and how do you fix it?",
            "Base Plasma Beam has lower early burst than Sword, so splitting coins across four Level 1 weapons stalls your run. Funnel early coins into upgrading Plasma Beam toward Gold/Legendary while grabbing Scavenger, Gunslinger, and Swift—or lean on Sword in Slot 2 until Legendary Plasma Beam comes online."
        ),
        (
            "How do you avoid dying when Echo's Overdrive speed ramps up?",
            "Community-reported Overdrive Tier 3 adds a stacking speed boost every 5 kills, making it easy to over-steer into elite attacks or pink boss orbs. Max Dodge for brief slow-motion evade windows, add Tank shields or VR Headset (+5 shield + Crit), and keep Cursed Helmet in your 4+2 gear setup."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Echo Build: Plasma Beam &amp; Overdrive</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated {escape(data["updated"])} · {m["n_echo_variants"]} Echo Variants</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">Best Echo Loadout (v{escape(data["ios_version"])})</span>
  <p>Run <strong>Plasma Beam + Sword + Bat Gun + Shotgun</strong> on Echo with <strong>4pc Striker + Cursed Helmet</strong> and <strong>Prospero</strong>. Rush <strong>Legendary Plasma Beam</strong> first to unlock screen-wide piercing beams that pull enemies into the line, then pair <strong>Overdrive</strong> with maxed <strong>Dodge</strong> and <strong>Tank</strong> so high kill-speed never sends you into boss orbs.</p>
</div>

<div class="loadout" id="echo-core-card">
  <div class="loadout-head">{icon_img(h_echo["icon"], alt="")}<div>
    <h3>Echo Plasma Beam Endgame Quad (Default Meta)</h3>
    <span class="badge badge-magenta">S-Tier Carry</span>
    <span class="badge badge-dark">Echo Exclusive ({fmt_int(data["echo_gem_cost"])} Gems)</span>
  </div></div>
  <p>Solves Echo's early-wave softness and late-game boss checks simultaneously: Plasma Beam deletes swarms, Sword carves close-range space, Bat Gun supplies Life Steal, and Shotgun breaks timed bosses.</p>
  <div class="loadout-slots">{lead_slots}</div>
  <p><strong>Gear, Pet &amp; Core Stats:</strong> Striker 4pc + Cursed Helmet / Seeker 2pc · Prospero · Attack Speed → Crit → Range Lv 3 → Dodge &amp; Tank · <a href="{BASE}best-builds/?preset=echo-endgame#loadout-checker">Open Echo preset in 4-Slot Checker →</a></p>
</div>

<section id="echo-variants">
  <h2>All {m["n_echo_variants"]} Echo Build Variants Compared</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#echo-variants">Echo Variants ({m["n_echo_variants"]})</a>
    <a href="#core-setup">Core Weapons &amp; Gear</a>
    <a href="#overdrive-order">Overdrive &amp; Skills</a>
    <a href="#wave-plan">Wave-by-Wave Plan</a>
    <a href="#echo-alternatives">Substitutions</a>
    <a href="#echo-mistakes">Mistakes</a>
    <a href="#faq">FAQ</a>
  </nav>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Echo Variant</th><th>4-Slot Weapons</th><th>Account Gear &amp; Pet</th><th>Best Use &amp; Trade-off</th></tr></thead>
      <tbody>{variant_rows_html}</tbody>
    </table>
  </div>
  {shot_fig(f"/assets/{GAME}/frames/weapons-upgrade-ui.webp", "Monster Survivors weapon armory highlighting Echo's exclusive Plasma Beam alongside Shuriken, Sniper, and Blaster with Lv 31/41/51 milestone locks", eager=True)}
</section>

<section id="core-setup">
  <h2>Core Weapons, Account Gear &amp; In-Run Items</h2>
  <div class="card-grid">
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/plasma-beam.webp", alt="")}Plasma Beam (Slot 1 Priority)</h3>
      <p>Echo's exclusive anchor weapon. Base tiers feel modest, so funnel early upgrades into hitting <strong>Legendary</strong>—where full-screen piercing beams actively pull enemies into the beam lane. See full weapon ranks in our <a href="{BASE}best-weapons/#weapon-plasma-beam">15-Weapon Tier List</a>.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/sword.webp", alt="")}Sword / Energy Blade (Slot 2)</h3>
      <p>Covers Echo's weak opening waves and protects your perimeter with melee knockback while cutting through elites. Stop stacking Pierce around 3–4 and shift rolls into Attack Speed and Crit.</p>
    </div>
    <div class="info-card">
      <h3>{icon_or_badge(w_map["bat-gun"]["icon"], w_map["bat-gun"]["monogram"], alt="")}Bat Gun + {icon_img("/assets/monster-survivors-best/icons/shotgun.webp", alt="")}Shotgun (Slots 3–4)</h3>
      <p>Bat Gun provides community-reported up to 50% Life Steal recovery against stray chip hits, while Shotgun delivers close-range burst so high-HP bosses never outlast your beam clear.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/gear-gloves.webp", alt="")}Striker 4pc + {icon_img("/assets/monster-survivors-best/icons/gear-helmet.webp", alt="")}Cursed Helmet</h3>
      <p>Only {data["gear_set_pieces_required"]} matching pieces activate a set bonus across {data["gear_slots_total"]} account gear slots. Anchor 4 Striker pieces with Strike Gloves for Crit, then flex Cursed Helmet for late-wave Dodge (<a href="{BASE}best-gear-and-pets/">full gear guide</a>).</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/pet-prospero.webp", alt="")}Prospero (Clover Pet)</h3>
      <p>S-tier companion for Echo: Legendary Prospero discounts a random in-run shop item by 50%, letting you lock and merge Legendary Plasma Beams far faster than combat pets.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/gear-ring.webp", alt="")}In-Run Shop Picks: VR Headset</h3>
      <p>During runs, prioritize budget high-value pickups like <strong>VR Headset</strong> (strong Crit Chance + +5 Shield) and <strong>Quantum Headphones</strong> so you can spend level-ups on Attack Speed, Dodge, and Tank.</p>
    </div>
  </div>
  <h3>In-Run Echo Item &amp; Passive Synergies (Community-Reported)</h3>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Item / Passive</th><th>Role</th><th>Why Echo Wants It</th></tr></thead>
      <tbody>{inrun_rows}</tbody>
    </table>
  </div>
</section>

<section id="overdrive-order">
  <h2>Echo Overdrive Tree, Skill Cards &amp; Upgrade Priority</h2>
  <p>Echo's unique <strong>Overdrive</strong> wave-rank tree turns defensive reflection into extreme kill-streak movement speed. Combine it with Attack Speed, Critical Chance, and Range Lv 3 before heavy boss waves arrive.</p>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Overdrive Rank</th><th>Reported Effect</th><th>Tactical Takeaway</th></tr></thead>
      <tbody>{overdrive_rows}</tbody>
    </table>
  </div>
  <h3>Priority Skill Cards for Echo</h3>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Skill Card</th><th>Priority</th><th>What It Solves for Echo</th></tr></thead>
      <tbody>{echo_skill_rows}</tbody>
    </table>
  </div>
</section>

<section id="wave-plan">
  <h2>Early, Mid &amp; Late-Wave Playstyle</h2>
  <ol class="step-list">
    <li><strong>Opening Waves (Lvl {sl["s1"]}–{sl["s2"]} — Survive Echo's Slow Start):</strong> Grab <strong>Scavenger</strong>, <strong>Natural Lure</strong>, <strong>Gunslinger</strong>, and <strong>Swift</strong> first. Do not spread coins across four Level 1 weapons; pair Plasma Beam with Sword at Slot 2 and funnel merges into Plasma Beam.</li>
    <li><strong>Mid Waves (Lvl {sl["s2"]}–{sl["s3"]} — Hit the Legendary Beam Spike):</strong> Lock duplicate Plasma Beams in the shop whenever Prospero's 50% discount can roll onto them. Once Plasma Beam reaches <strong>Legendary</strong>, its full-screen pull anchors crowd control so you can safely collect green cubes.</li>
    <li><strong>High Waves (Lvl {sl["s3"]}–{sl["s4"]} — Tame Overdrive Tier 3 Speed):</strong> Slot <strong>Bat Gun</strong> for Life Steal and push <strong>Range to Level 3</strong> plus <strong>Dodge</strong> and <strong>Tank</strong>. Maxed Dodge slow-motion keeps you from over-steering into pink boss orbs once Overdrive kill-speed ramps up.</li>
    <li><strong>Boss Phases (e.g., Burnt Baron &amp; Timed Walls):</strong> Sweep Plasma Beams across incoming adds while stepping in staggered arcs so Shotgun (or Sniper) and Gold/Legendary Sword focus the boss bar. Need non-Echo fallbacks? Compare all <a href="{BASE}best-builds/">{m["n_builds"]} Hero Builds</a> or <a href="{BASE}weapon-combos-tier-list/">{m["n_combos"]} Weapon Combos</a>.</li>
  </ol>
  {shot_fig(f"/assets/{GAME}/frames/combat-4-slots-hud.webp", "Monster Survivors 4-slot weapon combat HUD showing active beam clearing across a dense horde wave")}
</section>

<section id="echo-alternatives">
  <h2>Missing-Piece Substitutions</h2>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>If You Lack</th><th>Use Instead</th><th>Trade-off &amp; Adjustment</th></tr></thead>
      <tbody>
        <tr><td><strong>Bat Gun</strong></td><td>Water Gun or Chain Lightning</td><td>No weapon Life Steal; prioritize Thirst skill cards, Tank shields, and Cursed Helmet Dodge.</td></tr>
        <tr><td><strong>Shotgun</strong></td><td>Sniper or Duplicate Gold Sword</td><td>Sniper gives safer long-range boss focus; a second Gold Sword improves close knockback.</td></tr>
        <tr><td><strong>Striker 4-Piece</strong></td><td>Seeker 4-Piece + Strike Gloves</td><td>Lower endgame Crit ceiling, but smoother Wave 1–5 material economy to rush Legendary Plasma Beam.</td></tr>
        <tr><td><strong>Prospero (Pet)</strong></td><td>Shimmerling (Coin Pet)</td><td>Loses 50% shop discounts on beam merges; farm extra coins to compensate before hard chapter pushes.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="echo-mistakes">
  <h2>Common Echo Build Mistakes to Avoid</h2>
  <ul>
    <li><strong>Splitting early coins across four Level 1 weapons:</strong> Base Plasma Beam feels sluggish until merged; rush Legendary Plasma Beam (or Gold Sword alongside it) instead of spreading upgrades evenly.</li>
    <li><strong>Stacking 4 Plasma Beams with zero boss or sustain backup:</strong> Pure beam stacks erase swarms but can stall on high-HP end bosses or chip damage; slot Sword and Bat Gun whenever bosses wall your chapter.</li>
    <li><strong>Ignoring Dodge and Tank after unlocking Overdrive Tier 3:</strong> Rapid kill-streak movement speed makes accidental collisions with elite attacks or pink orbs your biggest death cause—pair speed with Dodge slow-motion and Tank shields.</li>
    <li><strong>Forcing a 6-piece armor set or spending Gilded Cores on B-tier guns:</strong> Stop at 4 matching Striker pieces so Cursed Helmet stays equipped, and save Level 30+ <a href="{BASE}best-gear-and-pets/#gilded-cores">Gilded Cores</a> strictly for Plasma Beam, Sword, and Bat Gun.</li>
  </ul>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = "Monster Survivors Echo Build: Plasma Beam & Overdrive"
    desc = f"Best Monster Survivors Echo build ({m['n_echo_variants']} variants): Legendary Plasma Beam pull, Overdrive Lv1-3, 4+2 Striker gear, VR Headset, and Prospero (v{data['ios_version']})."
    html = shell(f"{BASE}echo-build/", title, desc, main_html, f"/assets/{GAME}/frames/weapons-upgrade-ui.webp", data_format="build", has_tools=False)
    return html, faqs


def build_heroes(data: dict, m: dict):
    heroes = data["heroes"]
    by_tier = {"S": [], "A": [], "B": []}
    for h in heroes:
        by_tier.setdefault(h["tier"], []).append(h)

    def chips(t):
        return "".join(
            f'<a class="tier-chip" href="#hero-{escape(h["slug"])}">{icon_or_badge(h["icon"], h.get("monogram", ""), alt="")}<span>{escape(h["name"])}</span></a>'
            for h in by_tier.get(t, [])
        )

    rows = "".join(
        f'<tr id="hero-{escape(h["slug"])}" data-slug="{escape(h["slug"])}" data-name="{escape(h["name"])}" '
        f'data-tier="{escape(h["tier"].lower())}" data-tier-order="{h["tier_order"]}" data-rank="{h["rank"]}" '
        f'data-role-key="{escape(h["role_key"])}">'
        f'<td><div class="entity-cell">{icon_or_badge(h["icon"], h.get("monogram", ""), alt="")}<span>{escape(h["name"])}</span></div></td>'
        f'<td>{tier_badge(h["tier"])}</td>'
        f'<td>{escape(h["role_label"])}</td>'
        f'<td>{escape(fmt_unlock(h["unlock"], data))}</td>'
        f'<td>{escape(h["signature"])}</td>'
        f'<td>{escape(h["best_pair"])}</td>'
        f'</tr>'
        for h in heroes
    )

    detail_cards = "".join(
        f'<div class="info-card"><h3>{icon_or_badge(h["icon"], h.get("monogram", ""), alt="")}{escape(h["name"])} {tier_badge(h["tier"])}</h3>'
        f'<p><strong>Signature Kit:</strong> {escape(h["signature"])}</p>'
        f'<p>{escape(h["summary"])}</p>'
        f'<p><strong>Best Loadout:</strong> {escape(h["best_pair"])} · '
        + (f'<a href="{BASE}echo-build/">Full Echo Build Guide</a> · ' if h["slug"] == "echo" else "")
        + f'<a href="{BASE}best-builds/">Test in Build Checker</a></p></div>'
        for h in heroes
    )

    faqs = [
        (
            "How do you unlock Echo in Monster Survivors without paying?",
            f"Save {fmt_int(data['echo_gem_cost'])} Gems from chapter clears, Battlepass milestones, daily logins, and events to buy Echo directly from the Heroes tab, or save Summons for 5x multi-pulls to collect Echo shards steadily."
        ),
        (
            f"Is Echo or Miyu better to buy first for {fmt_int(data['echo_gem_cost'])} Gems?",
            "Unlock Echo first. Echo grants exclusive access to the Plasma Beam weapon, which dramatically speeds up wave clearing across late chapters; Miyu is a strong second unlock for speed/Crit playstyles."
        ),
        (
            "Do all heroes end up with similar base stats at Level 40?",
            "Yes. Once heroes reach high Legendary caps like Level 40, base HP and base damage largely normalize—meaning your choice comes down to unique hero passives, weapon access (like Echo's Plasma Beam), and gear synergies."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Best Heroes Tier List &amp; Unlock Guide</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated {escape(data["updated"])} · Community-Reported Rankings</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">Best Hero &amp; Character Verdict ({m["n_heroes"]} Ranked)</span>
  <p><strong>VOODOO Monster Survivors heroes &amp; characters tier list as of {escape(data["updated_label"])} (Patch v{escape(data["ios_version"])}):</strong> <strong>Echo</strong> is #1 overall for late-game clears thanks to exclusive Plasma Beam access, while <strong>Balancio</strong> is #1 for early F2P progression through speed-to-damage scaling. Save {fmt_int(data["echo_gem_cost"])} Gems, Blue Crowns, or Summon Shards for Echo first.</p>
</div>

<div class="tier-grid" aria-label="Monster Survivors Hero Tier List">
  <div class="tier-row tier-s"><div class="tier-label">S<small>Top Meta</small></div><div class="tier-chips">{chips("S")}</div></div>
  <div class="tier-row tier-a"><div class="tier-label">A<small>Strong</small></div><div class="tier-chips">{chips("A")}</div></div>
  <div class="tier-row tier-b"><div class="tier-label">B<small>Niche</small></div><div class="tier-chips">{chips("B")}</div></div>
</div>

<section id="hero-table" data-filter-root data-noun="heroes">
  <h2>All {m["n_heroes"]} Heroes Compared</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#hero-table">All {m["n_heroes"]} Heroes Table</a>
    <a href="#unlock-order">{fmt_int(data["echo_gem_cost"])}-Gem Unlock Order</a>
    <a href="#hero-profiles">Hero Breakdowns</a>
    <a href="#faq">FAQ</a>
  </nav>
  <div class="tool-panel">
    <div class="filter-bar">
      <div class="filter-field">
        <label for="hf-search">Search hero or perk</label>
        <input id="hf-search" type="search" data-filter="search" placeholder="e.g. Echo, Plasma, Crit, Bear...">
      </div>
      <div class="filter-field">
        <label for="hf-tier">Tier</label>
        <select id="hf-tier" data-filter="tier">
          <option value="all">All Tiers</option>
          <option value="s">S-Tier</option>
          <option value="a">A-Tier</option>
          <option value="b">B-Tier</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="hf-sort">Sort by</label>
        <select id="hf-sort" data-filter="sort">
          <option value="rank">Meta Rank</option>
          <option value="name">Name (A → Z)</option>
        </select>
      </div>
      <button type="button" class="btn btn-ghost" data-filter="reset">Reset</button>
    </div>
    <p class="status-line" data-role="status" aria-live="polite">Showing {m["n_heroes"]} of {m["n_heroes"]} heroes</p>
  </div>
  <div class="table-wrap">
    <table class="data-table" data-filter-table>
      <thead><tr><th>Hero</th><th>Tier</th><th>Role</th><th>Unlock Path</th><th>Signature Trait</th><th>Best 4-Slot Pair</th></tr></thead>
      <tbody>
        {rows}
        <tr class="empty-row is-hidden"><td colspan="6">No heroes match that query. Click Reset to show all {m["n_heroes"]} heroes.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="unlock-order">
  <h2>F2P Hero Unlock Order &amp; Level 40 Scaling</h2>
  {shot_fig(f"/assets/{GAME}/frames/hero-gear-6slots.webp", "Monster Survivors hero loadout screen showing Arcanix with six equipped gear slots, pet companion, and close-range critical chance passive", eager=True)}
  <ol class="step-list">
    <li><strong>Start with Balancio or Arcanix:</strong> Push opening chapters cleanly using <a href="{BASE}best-weapons/#weapon-sword">Sword</a> and <a href="{BASE}best-weapons/#weapon-chain-lightning">Chain Lightning</a> without spending Gems on random shop refreshes.</li>
    <li><strong>Save {fmt_int(data["echo_gem_cost"])} Gems for Echo First:</strong> Echo unlocks the exclusive <a href="{BASE}best-weapons/#weapon-plasma-beam">Plasma Beam</a> and Overdrive speed scaling, creating the biggest single power jump on an account.</li>
    <li><strong>Use 5x Multi-Pulls &amp; Blue Crowns for Shards:</strong> If unlocking via Summons, save currencies for 5x multi-pulls rather than single rolls, and collect Gems plus <strong>Blue Crowns</strong> from Journey milestones, Battlepass tracks, and seasonal events to unlock Miyu and Rootsy F2P.</li>
    <li><strong>Why Passives Beat Base Stats at Level 40:</strong> Maxed Legendary characters converge to similar base HP and ATK scaling (for example, maxed Echo and Arcanix share the same Legendary scaling framework), so late-game chapters are decided by Echo's Plasma Beam, Balancio's speed-to-damage loop, your <a href="{BASE}weapon-combos-tier-list/">4-slot weapon combo</a>, and your <a href="{BASE}best-gear-and-pets/">4+2 gear set</a>.</li>
  </ol>
</section>

<section id="hero-profiles">
  <h2>Hero-by-Hero Breakdowns</h2>
  <div class="card-grid">{detail_cards}</div>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = f"Monster Survivors Best Heroes & Unlocks ({m['n_heroes']} Ranked)"
    desc = f"Monster Survivors heroes & characters tier list ({m['n_heroes']} ranked): Echo, Balancio, Arcanix, Miyu, and Rootsy perks, {fmt_int(data['echo_gem_cost'])}-gem unlock order (v{data['ios_version']})."
    html = shell(f"{BASE}best-heroes/", title, desc, main_html, f"/assets/{GAME}/frames/hero-gear-6slots.webp", data_format="tier", has_tools=True)
    return html, faqs


def build_gear_pets(data: dict, m: dict):
    gear_rows = "".join(
        f'<tr id="gear-{escape(g["slug"])}" data-slug="{escape(g["slug"])}" data-name="{escape(g["name"])}" '
        f'data-tier="{escape(g["tier"].lower())}" data-tier-order="{g["tier_order"]}" data-rank="{g["rank"]}" '
        f'data-role-key="{escape(g["role_key"])}">'
        f'<td><div class="entity-cell">{icon_img(g["icon"], alt="")}<span>{escape(g["name"])}</span></div></td>'
        f'<td>{tier_badge(g["tier"])}</td>'
        f'<td>{escape(g["role_label"])}</td>'
        f'<td>{escape(g["pieces_needed"])}</td>'
        f'<td>{escape(g["summary"])}</td>'
        f'</tr>'
        for g in data["gear_sets"]
    )

    pet_by_tier = {"S": [], "A": [], "B": []}
    for p in data["pets"]:
        pet_by_tier.setdefault(p["tier"], []).append(p)

    def pet_chips(t):
        return "".join(
            f'<a class="tier-chip" href="#pet-{escape(p["slug"])}">'
            f'{icon_or_badge(p["icon"], p.get("monogram", ""), alt="")}<span>{escape(p["name"].split(" (")[0])}</span></a>'
            for p in pet_by_tier.get(t, [])
        )

    pet_rows = "".join(
        f'<tr id="pet-{escape(p["slug"])}" data-slug="{escape(p["slug"])}" data-name="{escape(p["name"])}" '
        f'data-tier="{escape(p["tier"].lower())}" data-tier-order="{p["tier_order"]}" data-rank="{p["rank"]}" '
        f'data-role-key="{escape(p["role_key"])}">'
        f'<td><div class="entity-cell">{icon_or_badge(p["icon"], p.get("monogram", ""), alt="")}<span>{escape(p["name"])}</span></div></td>'
        f'<td>{tier_badge(p["tier"])}</td>'
        f'<td>{escape(p["role_label"])}</td>'
        f'<td>{escape(p["perk"])}</td>'
        f'<td>{escape(p["best_for"])}</td>'
        f'</tr>'
        for p in data["pets"]
    )

    faqs = [
        (
            "Should you wear a full 6-piece gear set or mix sets?",
            f"Mix sets in a 4+2 layout. Only {data['gear_set_pieces_required']} matching pieces are required to activate a set bonus across your {data['gear_slots_total']} gear slots, so pair 4 Striker pieces with Cursed Helmet (Dodge) or Seeker pieces for extra opening cubes."
        ),
        (
            "What is the best pet in Monster Survivors?",
            "Prospero (the Clover pet) is S-tier for clearing hard stages because its Legendary perk gives a 50% discount on a random in-run shop item. Swap to Shimmerling (A-tier) when grinding gold for permanent upgrades; combat pets like Chillwhisper, Explosis, and Boingwisp fall off in late waves."
        ),
        (
            "Is the Dragon Egg a permanent pet slot item in Monster Survivors?",
            "No. The Dragon Egg appears as a Season Pass milestone or an in-run legendary shop item on later waves and requires a roughly 180-second mid-run hatch countdown. Its hatched companion deals minimal late-game damage, so keep Prospero in your permanent pet slot and save shop coins for weapon merges."
        ),
        (
            "How do you get Gilded Cores past weapon Level 30?",
            "Gilded Cores unlock weapon level caps above Level 30 alongside scraps. Community-reported free sources include high-difficulty Death Trials and boss competition milestones (drop rates are low and can shift across patches), so prioritize S-tier weapons like Plasma Beam or Sword."
        ),
        (
            "Is Pandora's Box worth chasing in runs?",
            "No. Even if you find both Pandora's Box and its matching Key in the same run, the purple soul ring scales poorly against late-game waves and bosses. Spend shop rerolls on weapon merges and core stat cards instead."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Best Gear Sets, Pets &amp; Gilded Cores</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated 2026-12-26 · {m["n_gear"]} Gear Sets &amp; {m["n_pets"]} Pets</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">Best 6-Slot Gear &amp; Pet Setup</span>
  <p>Run a <strong>4+2 hybrid gear setup</strong>: 4 Striker pieces (anchored by Strike Gloves) for Crit burst plus Cursed Helmet for Dodge or Seeker pieces for starting materials, paired with <strong>Prospero</strong> as your progression pet. Save Gilded Cores for Level 30+ S-tier weapons.</p>
</div>

<section id="gear-table" data-filter-root data-noun="gear sets">
  <h2>All {m["n_gear"]} Gear Sets &amp; 4+2 Hybrid Database</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#gear-table">Gear Sets ({m["n_gear"]})</a>
    <a href="#pet-table">Pets Tier List ({m["n_pets"]})</a>
    <a href="#dragon-egg">Dragon Egg Check</a>
    <a href="#gilded-cores">Gilded Cores &amp; Merging</a>
    <a href="#pandora-box">Pandora's Box Verdict</a>
    <a href="#faq">FAQ</a>
  </nav>
  <div class="tool-panel">
    <div class="filter-bar">
      <div class="filter-field">
        <label for="gf-search">Search gear set or perk</label>
        <input id="gf-search" type="search" data-filter="search" placeholder="e.g. Striker, Dodge, Seeker, Shield...">
      </div>
      <div class="filter-field">
        <label for="gf-tier">Tier</label>
        <select id="gf-tier" data-filter="tier">
          <option value="all">All Tiers</option>
          <option value="s">S-Tier</option>
          <option value="a">A-Tier</option>
          <option value="b">B-Tier</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="gf-sort">Sort by</label>
        <select id="gf-sort" data-filter="sort">
          <option value="rank">Meta Rank</option>
          <option value="name">Name (A → Z)</option>
        </select>
      </div>
      <button type="button" class="btn btn-ghost" data-filter="reset">Reset</button>
    </div>
    <p class="status-line" data-role="status" aria-live="polite">Showing {m["n_gear"]} of {m["n_gear"]} gear sets</p>
  </div>
  <div class="table-wrap">
    <table class="data-table" data-filter-table>
      <thead><tr><th>Gear Set / Layout</th><th>Tier</th><th>Focus</th><th>Slot Requirement</th><th>Strengths &amp; Trade-offs</th></tr></thead>
      <tbody>
        {gear_rows}
        <tr class="empty-row is-hidden"><td colspan="5">No gear sets match that search. Click Reset to view all {m["n_gear"]} sets.</td></tr>
      </tbody>
    </table>
  </div>

  <div class="card-grid-3">
    <div class="info-card"><h3>{icon_img("/assets/monster-survivors-best/icons/gear-gloves.webp", alt="")}Strike Gloves</h3><p>Top offensive merge priority; drives Crit and instakill tempo in Striker 4+2 builds.</p></div>
    <div class="info-card"><h3>{icon_img("/assets/monster-survivors-best/icons/gear-helmet.webp", alt="")}Cursed Helmet</h3><p>Best defensive flex slot for late-game bullet-hell stages thanks to Dodge scaling.</p></div>
    <div class="info-card"><h3>{icon_img("/assets/monster-survivors-best/icons/gear-boots.webp", alt="")}6-Slot Merge Rule</h3><p>Do not sacrifice rare Epic pieces from Striker, Cursed, or Seeker until your 4+2 layout is finalized.</p></div>
  </div>
</section>

<section id="pet-table" data-filter-root data-noun="pets">
  <h2>Monster Survivors Pets Tier List ({m["n_pets"]} Pets Ranked)</h2>
  <p>Utility and economy pets dominate late-game progression because pet combat damage scales poorly next to evolved 4-slot weapons. Merge matching duplicate pets of the same rarity toward Epic and Legendary tiers, prioritizing <strong>Prospero</strong> first.</p>
  <div class="tier-grid" aria-label="Monster Survivors Pets Tier List">
    <div class="tier-row tier-s"><div class="tier-label">S<small>Meta Push</small></div><div class="tier-chips">{pet_chips("S")}</div></div>
    <div class="tier-row tier-a"><div class="tier-label">A<small>Farming</small></div><div class="tier-chips">{pet_chips("A")}</div></div>
    <div class="tier-row tier-b"><div class="tier-label">B<small>Early Only</small></div><div class="tier-chips">{pet_chips("B")}</div></div>
  </div>
  {shot_fig(f"/assets/{GAME}/frames/hero-gear-6slots.webp", "Monster Survivors 6-slot hero equipment layout showing helmet, armor, boots, gloves, ring, amulet, and active companion pet")}
  <div class="tool-panel">
    <div class="filter-bar">
      <div class="filter-field">
        <label for="pf-search">Search pet or perk</label>
        <input id="pf-search" type="search" data-filter="search" placeholder="e.g. Prospero, Luck, Coin, Freeze...">
      </div>
      <div class="filter-field">
        <label for="pf-tier">Tier</label>
        <select id="pf-tier" data-filter="tier">
          <option value="all">All Tiers</option>
          <option value="s">S-Tier</option>
          <option value="a">A-Tier</option>
          <option value="b">B-Tier</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="pf-role">Category</label>
        <select id="pf-role" data-filter="role">
          <option value="all">All Categories</option>
          <option value="progression">Progression / Luck</option>
          <option value="farming">Gold Farming</option>
          <option value="combat">Combat / CC</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="pf-sort">Sort by</label>
        <select id="pf-sort" data-filter="sort">
          <option value="rank">Meta Rank</option>
          <option value="name">Name (A → Z)</option>
        </select>
      </div>
      <button type="button" class="btn btn-ghost" data-filter="reset">Reset</button>
    </div>
    <p class="status-line" data-role="status" aria-live="polite">Showing {m["n_pets"]} of {m["n_pets"]} pets</p>
  </div>
  <div class="table-wrap">
    <table class="data-table" data-filter-table>
      <thead><tr><th>Pet</th><th>Tier</th><th>Category</th><th>Key Passive / Legendary Perk</th><th>Best Use Case</th></tr></thead>
      <tbody>
        {pet_rows}
        <tr class="empty-row is-hidden"><td colspan="5">No pets match that filter. Click Reset to show all {m["n_pets"]} pets.</td></tr>
      </tbody>
    </table>
  </div>
  <p><strong>Pro Tip for Prospero:</strong> Lock a high-value weapon merge in the in-run shop at the end of a wave so Prospero's 50% Legendary discount can roll onto your next purchase—crucial when chasing <a href="{BASE}weapon-combos-tier-list/">top S-tier weapon combos</a>.</p>
</section>

<section id="dragon-egg">
  <h2>Dragon Egg: Permanent Pet or In-Run Shop Item?</h2>
  <p>Many players mistake the <strong>Dragon Egg</strong> for a permanent companion slot upgrade. In VOODOO's Monster Survivors, the Dragon Egg is obtained via Season Pass milestones or bought during later/odd-numbered waves in the in-run shop, where it counts down roughly <strong>180 seconds</strong> before hatching into a temporary run helper. Because it hatches slowly and deals minimal late-wave damage compared to upgraded weapons, treat Dragon Egg as a low-priority novelty rather than a replacement for Prospero or Shimmerling.</p>
</section>

<section id="gilded-cores">
  <h2>Gilded Cores &amp; Breaking the Level 30 Weapon Cap</h2>
  <p>Weapons stall at Level 30 until you invest <strong>Gilded Cores</strong> and scraps to raise their rank ceiling into the Lv 31 / Lv 41 / Lv 51 skill tiers. Because reported free-to-play Gilded Core sources—such as high-level Death Trials and boss competition chests—drop slowly and can shift with updates, hold your cores for <a href="{BASE}best-weapons/#weapon-plasma-beam">Plasma Beam</a>, <a href="{BASE}best-weapons/#weapon-sword">Sword</a>, or <a href="{BASE}best-weapons/#weapon-bat-gun">Bat Gun</a> rather than early B-tier guns.</p>
</section>

<section id="pandora-box">
  <h2>Pandora's Box &amp; Key: Worth Opening?</h2>
  <p>Collecting both Pandora's Box and Pandora's Key in the same run creates a purple ring around your character that spawns floating souls dealing tick damage. While fun early on, requiring two separate RNG drops for modest flat damage makes it inefficient in late chapters—skip shop rerolls for Pandora's Box and put those materials into <a href="{BASE}best-builds/">core 4-slot weapon merges</a>.</p>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = f"Monster Survivors Best Gear Sets & Pets ({m['n_gear']} Sets)"
    desc = f"Compare all {m['n_gear']} Monster Survivors gear sets (Striker, Cursed, Seeker, Guardian), full {m['n_pets']}-pet tier list (Prospero, Shimmerling, Boingwisp), and Dragon Egg."
    html = shell(f"{BASE}best-gear-and-pets/", title, desc, main_html, f"/assets/{GAME}/frames/hero-gear-6slots.webp", data_format="database", has_tools=True)
    return html, faqs


def build_tips_fixes(data: dict, m: dict):
    sl = fmt_slots(data)
    fix_rows = "".join(
        f'<tr><td><strong>{escape(f["symptom"])}</strong></td><td>{escape(f["cause"])}</td><td>{escape(f["fix"])}</td></tr>'
        for f in data["fixes"]
    )

    faqs = [
        (
            "How do you dodge ranged projectiles and bosses consistently?",
            "Upgrade Dodge toward max rank to unlock brief slow-motion windows, and use staggered movement: pause half a beat so ranged mobs lock onto your previous tile, then step sideways rather than running in predictable circles."
        ),
        (
            "Why does Monster Survivors freeze on a black screen after ads on iPhone?",
            "Reward ad callbacks can stall returning to the run scene. Swipe briefly to your iPhone Home Screen and tap back into Monster Survivors to force the ad engine to cycle without forfeiting your wave."
        ),
        (
            "Are there any working Monster Survivors promo codes or gift codes?",
            f"As of {data['updated_label']}, no public in-game promo code menu or active official gift codes have been found in VOODOO's mobile version. Avoid third-party gem generators or mod APKs, which risk account loss and malware."
        ),
    ]

    main_html = f"""<main id="main" class="guide-main">
<article id="guide">
<header class="article-head">
  <h1>Monster Survivors Beginner Tips, Dodge Guide &amp; Crash Fixes</h1>
  <p class="meta-line"><span class="meta-badge">Patch v{escape(data["ios_version"])}</span><span class="meta-date">Megabonk.org · Updated {escape(data["initial_updated"])} · First 30 Min + {m["n_fixes"]} Crash Fixes</span></p>
</header>

<div class="answer-box">
  <span class="answer-kicker">First 30 Minutes &amp; Quick Fixes</span>
  <p>Hit Weapon Slot 4 (Lvl {sl["s4"]} in parkour HUD) fast with Natural Lure + Scavenger, ride ziplines to reset swarms, and disable Haptics first if waves stutter.</p>
</div>

<ol class="step-list">
  <li><strong>Pick Sword First:</strong> Grab <a href="{BASE}best-weapons/#weapon-sword">Sword</a> for knockback, then add Chain Lightning or Wand at Slot 2 (Lvl {sl["s2"]}).</li>
  <li><strong>Rush Slot 4 (Lvl {sl["s4"]}):</strong> Prioritize <strong>Natural Lure</strong> and <strong>Scavenger</strong> early to unlock all 4 weapon slots fast.</li>
  <li><strong>Use Parkour &amp; Staggered Dodge:</strong> Ride ziplines to break swarms, pause half a beat so ranged mobs lock on, then sidestep cleanly.</li>
  <li><strong>Save {fmt_int(data["echo_gem_cost"])} Gems for Echo:</strong> Skip shop rerolls—unlock <a href="{BASE}best-heroes/#hero-echo">Echo</a> first and link cloud save before troubleshooting crashes.</li>
</ol>

<section id="parkour-dodge">
  <h2>Arena Parkour, Slot Unlocks &amp; Boss Patterns</h2>
  <nav class="toc-bar" aria-label="Page sections">
    <a href="#parkour-dodge">Parkour &amp; Boss Dodge</a>
    <a href="#crash-fixes">iPhone &amp; Android Crash Fixes ({m["n_fixes"]})</a>
    <a href="#codes-status">Redeem Codes Status</a>
    <a href="#faq">FAQ</a>
  </nav>
  {shot_fig(f"/assets/{GAME}/frames/parkour-slot-unlocks.webp", f"Monster Survivors desert arena gameplay showing weapon slot unlock badges at Lvl {sl['s2']}, Lvl {sl['s3']}, and Lvl {sl['s4']} alongside ziplines, jump pads, and Prospero clover pet", eager=True)}
  <p>Watch the top HUD during early waves: official parkour gameplay captures display Slot 2 unlocking at Level {sl["s2"]}, Slot 3 at Level {sl["s3"]}, and Slot 4 at Level {sl["s4"]} (exact slot timing can vary by mode or build preview). Ziplines cross gaps safely while your weapons keep firing, letting you reset enemy aggro during dense waves.</p>
  {shot_fig(f"/assets/{GAME}/frames/boss-burnt-baron.webp", "Monster Survivors boss battle against Burnt Baron casting expanding radial fire rings and projectile lines across the arena")}
  <p>Against radial bullet-hell bosses like <strong>Burnt Baron</strong>, keep mid-range distance so the gaps between fire beams widen, then step laterally through each opening while Shotgun, Sniper, or Sword burns down the boss bar.</p>
</section>

<section id="crash-fixes">
  <h2>iPhone &amp; Android Crashing, Freezing &amp; Lag Fixes ({m["n_fixes"]} Symptoms)</h2>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Symptom</th><th>Likely Cause</th><th>Working Fix</th></tr></thead>
      <tbody>{fix_rows}</tbody>
    </table>
  </div>
  <p>If crashes persist after toggling Haptics and graphics settings, contact official VOODOO support through the in-game Settings menu or check store updates on {ext_link(data["ios_url"], "App Store")} / {ext_link(data["android_url"], "Google Play")}.</p>
</section>

<section id="codes-status">
  <h2>Monster Survivors Codes &amp; Free Gems Truth Check</h2>
  <div class="card-grid">
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/game-icon.webp", alt="")}No Official Promo Code Box Found</h3>
      <p>As of {escape(data["updated_label"])} (iOS v{escape(data["ios_version"])} / Android v{escape(data["android_version"])}), no public in-game promo code input menu or active official gift codes have been found in the mobile app.</p>
    </div>
    <div class="info-card">
      <h3>{icon_img("/assets/monster-survivors-best/icons/skill-craft.webp", alt="")}Safe F2P Gem Sources</h3>
      <p>Earn legitimate Gems via first-clear chapter rewards, Battlepass tracks, daily login events, and seasonal mini-games—skip fake code generators and mod APKs.</p>
    </div>
  </div>
</section>

{faq_block(faqs)}
</article>
</main>"""

    title = "Monster Survivors Beginner Tips, Dodge Guide & Crash Fixes"
    desc = f"First 30 minutes Monster Survivors tips, Lvl {sl['later_slash']} slot unlocks, Burnt Baron dodging, {m['n_fixes']} iPhone/Android crash & lag fixes, and redeem code status."
    html = shell(f"{BASE}beginner-tips-and-fixes/", title, desc, main_html, f"/assets/{GAME}/frames/parkour-slot-unlocks.webp", data_format="beginner", has_tools=False)
    return html, faqs


def build_about(data: dict, m: dict, email: str):
    main_html = f"""<main id="main" class="guide-main prose-narrow">
<header class="article-head">
  <h1>About This Monster Survivors Best Guide</h1>
  <p class="meta-line"><span class="meta-badge">Unofficial Fan Resource</span><span class="meta-date">Megabonk.org · Updated {escape(data["updated"])} · Patch v{escape(data["ios_version"])}</span></p>
</header>
<section>
  <h2>Scope &amp; Non-Affiliation</h2>
  <p>This Monster Survivors Best section is an independent, unofficial player guide published by <strong>Megabonk.org</strong>. We are not affiliated with, sponsored by, or endorsed by <strong>VOODOO</strong> or <strong>Rivvy Games</strong>. Game artwork, UI screens, weapon icons, and trademarks belong to their respective owners and appear strictly for informational reference.</p>
</section>
<section>
  <h2>How Information Is Checked</h2>
  <ul>
    <li><strong>Official Storefronts ({escape(data["updated"])}):</strong> Current app versions (iOS v{escape(data["ios_version"])} released {escape(data["ios_release_date"])}, {escape(m["ios_mb"])}, {fmt_int(data["ios_ratings_count"])} US ratings at {data["ios_rating_score"]:.2f}/5; Android v{escape(data["android_version"])} updated {escape(data["android_release_date"])}, {escape(data["android_reviews_label"])} reviews at {data["android_rating_score"]:.1f}/5) and UI captures are verified directly from the Apple iTunes API and Google Play.</li>
    <li><strong>Structured Meta Tables:</strong> Rankings covering {m["n_weapons"]} weapons, {m["n_combos"]} weapon combos, {m["n_heroes"]} heroes, {m["n_builds"]} builds, {m["n_gear"]} gear layouts, {m["n_pets"]} pets, {m["n_skills"]} skill cards, and {m["n_fixes"]} crash fixes synthesize recurring player progression reports and official UI mechanics.</li>
    <li><strong>Version Clarity:</strong> All pages focus on VOODOO / Rivvy Games' iOS and Android mobile app. QubicGames publishes official VOODOO-licensed console ports for Nintendo Switch and PlayStation with separate patch cadence and trophies, while <em>Monster Survivors: Hunting Wilds</em> (Kanuni Games) is an unrelated console title.</li>
  </ul>
</section>
<section>
  <h2>Section Coverage &amp; Corrections</h2>
  <p>Explore our <a href="{BASE}best-weapons/">Weapon Tier List ({m["n_weapons"]})</a>, <a href="{BASE}weapon-combos-tier-list/">Weapon Combos Tier List ({m["n_combos"]})</a>, <a href="{BASE}best-builds/">Builds &amp; 4-Slot Checker ({m["n_builds"]})</a>, <a href="{BASE}echo-build/">Echo Build Guide ({m["n_echo_variants"]} Variants)</a>, <a href="{BASE}best-heroes/">Heroes Guide ({m["n_heroes"]})</a>, <a href="{BASE}best-gear-and-pets/">Gear Sets &amp; Pets ({m["n_pets"]})</a>, and <a href="{BASE}beginner-tips-and-fixes/">Beginner Tips &amp; Crash Fixes</a>. Send corrections via our <a href="{BASE}contact/">Contact page</a> or email <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>
</section>
</main>"""
    return shell(
        f"{BASE}about/",
        "About Monster Survivors Best Guide",
        f"Editorial scope, Patch v{data['ios_version']} check method, and non-affiliation statement for Megabonk.org's Monster Survivors Best section.",
        main_html,
        f"/assets/{GAME}/promo/hero-arena-800.webp",
        data_format="other",
        trust=True,
    )


def build_contact(data: dict, email: str):
    main_html = f"""<main id="main" class="guide-main prose-narrow">
<header class="article-head">
  <h1>Contact &amp; Corrections — Monster Survivors Best</h1>
  <p class="meta-line"><span class="meta-badge">Editorial Corrections</span><span class="meta-date">Megabonk.org · Updated {escape(data["initial_updated"])}</span></p>
</header>
<section>
  <h2>Report Patch Changes or Data Updates</h2>
  <p>Email weapon balance updates, newly added heroes or pets, gear set adjustments, or page issues to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>. Include the page URL and your iOS or Android version number so we can verify changes quickly.</p>
</section>
<section>
  <h2>What This Inbox Handles</h2>
  <ul>
    <li>Balance shifts affecting S/A/B weapon or hero rankings after new VOODOO patches.</li>
    <li>New hero unlock costs, Gilded Core drop changes, or official promo code launches.</li>
    <li>Mobile display issues, broken filters, or crash workaround updates.</li>
  </ul>
  <p>Megabonk.org cannot recover lost cloud saves, process refunds, or resolve billing issues—contact VOODOO support directly through the in-game Settings menu for account help.</p>
</section>
</main>"""
    return shell(
        f"{BASE}contact/",
        "Contact & Corrections — Monster Survivors Best",
        "Send Monster Survivors patch updates, weapon or hero corrections, or bug reports to Megabonk.org.",
        main_html,
        f"/assets/{GAME}/promo/hero-arena-800.webp",
        data_format="other",
        trust=True,
    )


def build_404(data: dict, m: dict):
    main_html = f"""<main id="main" class="guide-main prose-narrow">
<header class="article-head">
  <h1>Page Not Found (404)</h1>
  <p class="meta-line"><span class="meta-badge">Monster Survivors Best</span><span>Requested route does not exist</span></p>
</header>
<div class="answer-box">
  <p>The Monster Survivors guide URL you requested could not be found. Jump straight into one of our active Patch v{escape(data["ios_version"])} guides below.</p>
</div>
<h2>Active Monster Survivors Best Guides</h2>
<div class="card-grid">
  <div class="info-card"><h3><a href="{BASE}">Monster Survivors Best Hub</a></h3><p>Overview, top meta snapshot, and latest patch updates.</p></div>
  <div class="info-card"><h3><a href="{BASE}best-weapons/">Best Weapons ({m["n_weapons"]} Ranked)</a></h3><p>Filter S/A/B tier weapons and check VOODOO mobile roles.</p></div>
  <div class="info-card"><h3><a href="{BASE}weapon-combos-tier-list/">Weapon Combos ({m["n_combos"]} Ranked)</a></h3><p>Compare 4-slot S/A/B weapon pairings and Gold Sword merges.</p></div>
  <div class="info-card"><h3><a href="{BASE}best-builds/">Best Builds ({m["n_builds"]} Setups)</a></h3><p>Copy meta builds or test synergies in the 4-slot checker.</p></div>
  <div class="info-card"><h3><a href="{BASE}echo-build/">Echo Best Build ({m["n_echo_variants"]} Variants)</a></h3><p>Legendary Plasma Beam, Overdrive tree, and 4+2 Striker setup.</p></div>
  <div class="info-card"><h3><a href="{BASE}best-heroes/">Best Heroes ({m["n_heroes"]} Ranked)</a></h3><p>Compare Echo, Balancio, Arcanix, Miyu, and Rootsy unlocks.</p></div>
</div>
</main>"""
    return shell(
        f"{BASE}404.html",
        "404 Not Found — Monster Survivors Best Guide",
        "The requested Monster Survivors guide page was not found on Megabonk.org.",
        main_html,
        f"/assets/{GAME}/promo/hero-arena-800.webp",
        data_format="other",
        error=True,
    )


def build_manifest_dict(data: dict, m: dict) -> dict:
    upd = data["updated"]
    prev_upd = "2026-12-26"
    init_upd = data.get("initial_updated", upd)
    return {
        "_note": "Monster Survivors Best game-section page manifest (SOP v3.24-v3.85). Derived from data/monster-survivors-best-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Monster Survivors Best",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "weapons", "label": "Weapons"},
            {"id": "builds", "label": "Builds"},
            {"id": "heroes", "label": "Heroes"},
            {"id": "gear", "label": "Gear & Pets"},
            {"id": "tips", "label": "Tips & Fixes"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "best-weapons",
            "best-builds",
            "best-heroes",
            "best-gear-and-pets",
            "beginner-tips-and-fixes",
        ],
        "footer": {
            "tagline": f"Patch v{data['ios_version']} weapon tier list, {m['n_combos']} weapon combos, Echo Plasma Beam build, {m['n_builds']}-hero build checker, hero unlocks, 4+2 gear sets, pets, and crash fixes for VOODOO's Monster Survivors.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with VOODOO or Rivvy Games.",
            "version": f"iOS v{data['ios_version']} · Android v{data['android_version']}",
            "columns": [
                {
                    "label": "Meta & Tier Lists",
                    "sections": [],
                    "links": [
                        {"label": f"Best Weapons Tier List ({m['n_weapons']} Ranked)", "href": f"{BASE}best-weapons/"},
                        {"label": f"Weapon Combos Tier List ({m['n_combos']} Ranked)", "href": f"{BASE}weapon-combos-tier-list/"},
                        {"label": f"Best Builds & Loadout Checker ({m['n_builds']})", "href": f"{BASE}best-builds/"},
                        {"label": f"Echo Best Build ({m['n_echo_variants']} Variants)", "href": f"{BASE}echo-build/"},
                        {"label": f"Best Heroes & Unlocks ({m['n_heroes']} Ranked)", "href": f"{BASE}best-heroes/"},
                        {"label": f"Best Gear Sets ({m['n_gear']}) & Pets ({m['n_pets']})", "href": f"{BASE}best-gear-and-pets/"},
                    ],
                },
                {
                    "label": "Quick Jumps & Help",
                    "sections": [],
                    "links": [
                        {"label": "Beginner Tips & Dodge Guide", "href": f"{BASE}beginner-tips-and-fixes/"},
                        {"label": f"iPhone & Android Crash Fixes ({m['n_fixes']})", "href": f"{BASE}beginner-tips-and-fixes/#crash-fixes"},
                        {"label": "Level 30+ Gilded Cores Priority", "href": f"{BASE}best-gear-and-pets/#gilded-cores"},
                        {"label": "Dragon Egg vs Permanent Pets", "href": f"{BASE}best-gear-and-pets/#dragon-egg"},
                        {"label": "Redeem Codes Truth Check", "href": f"{BASE}beginner-tips-and-fixes/#codes-status"},
                    ],
                },
            ],
            "official": [
                {"label": "Apple App Store", "href": data["ios_url"]},
                {"label": "Google Play Store", "href": data["android_url"]},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/#more-games"},
            ],
        },
        "pages": [
            {"slug": "", "title": "Monster Survivors Best Guide & Meta Hub", "section": "home", "updated": upd},
            {"slug": "best-weapons", "title": f"Best Weapons & Tier List ({m['n_weapons']} Ranked)", "section": "weapons", "footer": True, "updated": prev_upd, "related": ["weapon-combos-tier-list", "echo-build", "best-builds", "best-heroes"]},
            {"slug": "weapon-combos-tier-list", "title": f"Weapon Combos Tier List ({m['n_combos']} Ranked)", "section": "weapons", "footer": True, "updated": prev_upd, "related": ["best-weapons", "echo-build", "best-builds", "best-heroes"]},
            {"slug": "best-builds", "title": f"Best Builds & 4-Slot Checker ({m['n_builds']} Setups)", "section": "builds", "footer": True, "updated": upd, "related": ["echo-build", "weapon-combos-tier-list", "best-weapons", "best-heroes"]},
            {"slug": "echo-build", "title": f"Echo Best Build ({m['n_echo_variants']} Variants)", "section": "builds", "footer": True, "updated": upd, "related": ["best-builds", "best-heroes", "best-weapons", "best-gear-and-pets"]},
            {"slug": "best-heroes", "title": f"Best Heroes & Unlock Guide ({m['n_heroes']} Ranked)", "section": "heroes", "footer": True, "updated": upd, "related": ["echo-build", "best-builds", "weapon-combos-tier-list", "best-weapons"]},
            {"slug": "best-gear-and-pets", "title": f"Best Gear Sets ({m['n_gear']}) & Pets ({m['n_pets']})", "section": "gear", "footer": True, "updated": prev_upd, "related": ["echo-build", "best-builds", "weapon-combos-tier-list", "best-weapons"]},
            {"slug": "beginner-tips-and-fixes", "title": "Beginner Tips, Dodge & Crash Fixes", "section": "tips", "footer": True, "updated": init_upd, "related": ["best-weapons", "echo-build", "best-builds", "best-heroes"]},
            {"slug": "about", "title": "About Monster Survivors Best Guide", "section": "about", "plain": True, "updated": upd},
            {"slug": "contact", "title": "Contact & Corrections — Monster Survivors Best", "section": "about", "plain": True, "updated": init_upd},
        ],
    }


def discovery_summary(data: dict, m: dict) -> str:
    return (
        f"Patch v{data['ios_version']} rankings for {m['n_weapons']} weapons, {m['n_combos']} weapon combos, Echo Plasma Beam build, "
        f"{m['n_heroes']} heroes, {m['n_builds']} 4-slot builds with synergy checker, {m['n_gear']} gear sets, {m['n_pets']} pets, and crash fixes."
    )


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    home_html, home_faq = build_hub(data, m)
    w_html, w_faq = build_weapons(data, m)
    c_html, c_faq = build_weapon_combos(data, m)
    b_html, b_faq = build_builds(data, m)
    e_html, e_faq = build_echo_build(data, m)
    h_html, h_faq = build_heroes(data, m)
    g_html, g_faq = build_gear_pets(data, m)
    t_html, t_faq = build_tips_fixes(data, m)
    about_html = build_about(data, m, email)
    contact_html = build_contact(data, email)
    err_html = build_404(data, m)

    outputs = {
        f"{GAME}/index.html": home_html,
        f"{GAME}/best-weapons/index.html": w_html,
        f"{GAME}/weapon-combos-tier-list/index.html": c_html,
        f"{GAME}/best-builds/index.html": b_html,
        f"{GAME}/echo-build/index.html": e_html,
        f"{GAME}/best-heroes/index.html": h_html,
        f"{GAME}/best-gear-and-pets/index.html": g_html,
        f"{GAME}/beginner-tips-and-fixes/index.html": t_html,
        f"{GAME}/about/index.html": about_html,
        f"{GAME}/contact/index.html": contact_html,
        f"{GAME}/404.html": err_html,
    }
    faqs = {
        f"{GAME}/index.html": home_faq,
        f"{GAME}/best-weapons/index.html": w_faq,
        f"{GAME}/weapon-combos-tier-list/index.html": c_faq,
        f"{GAME}/best-builds/index.html": b_faq,
        f"{GAME}/echo-build/index.html": e_faq,
        f"{GAME}/best-heroes/index.html": h_faq,
        f"{GAME}/best-gear-and-pets/index.html": g_faq,
        f"{GAME}/beginner-tips-and-fixes/index.html": t_faq,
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
    """Update config/integrations.json in-place preserving order, NitroPay Site 2373 inheritance, and strict '<' date guard."""
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/best-weapons/index.html",
        f"{GAME}/weapon-combos-tier-list/index.html",
        f"{GAME}/best-builds/index.html",
        f"{GAME}/echo-build/index.html",
        f"{GAME}/best-heroes/index.html",
        f"{GAME}/best-gear-and-pets/index.html",
        f"{GAME}/beginner-tips-and-fixes/index.html",
    ]
    tool_pages = [
        f"{GAME}/best-weapons/index.html",
        f"{GAME}/weapon-combos-tier-list/index.html",
        f"{GAME}/best-builds/index.html",
        f"{GAME}/best-heroes/index.html",
        f"{GAME}/best-gear-and-pets/index.html",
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
        "authorization": f"{BUILD_DATE} MSB-EXEC local read-only table filters and 4-slot Loadout Synergy Checker for Monster Survivors Best; zero network or storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} MSB-BUQUAN: add echo-build & 5th Rootsy build (8 ordinary NitroPay Site 2373 + 5 local tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Monster Survivors Best tools and local filters</h2>'
        '<p>Updated 26 Dec 2026. The Monster Survivors Best weapon, combo, hero, gear, and pet filters as well as the 4-slot Loadout Synergy Checker run locally in your browser in memory only. '
        'Optional URL parameters such as ?tier=, ?role=, ?weapon=, or ?preset= pre-select local table rows or presets without storing personal data, writing browser storage, or connecting to VOODOO, Apple, or Google accounts. '
        'Ordinary Monster Survivors Best guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to apps.apple.com and play.google.com open third-party storefronts governed by their own policies.</p>'
    )
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Monster Survivors Best block in privacy-policy.html")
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
        f"{SITE}{BASE}best-weapons/",
        f"{SITE}{BASE}weapon-combos-tier-list/",
        f"{SITE}{BASE}best-builds/",
        f"{SITE}{BASE}echo-build/",
        f"{SITE}{BASE}best-heroes/",
        f"{SITE}{BASE}best-gear-and-pets/",
        f"{SITE}{BASE}beginner-tips-and-fixes/",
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
    w, h = image_dims(f"/assets/{GAME}/promo/hero-arena-800.webp")
    entry = {
        "id": GAME,
        "name": "Monster Survivors Best",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Monster Survivors top-down horde combat showing four equipped weapon slots and beam attacks",
        "summary": discovery_summary(data, m),
        "credit": "Official gameplay imagery © VOODOO / Rivvy Games.",
        "action": "Weapons & builds",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["ios_url"],
        "host": "VOODOO · Monster Survivors",
        "original_image": f"/assets/{GAME}/promo/hero-arena-800.webp",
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
            f"{GAME}/best-weapons/index.html",
            f"{GAME}/weapon-combos-tier-list/index.html",
            f"{GAME}/best-builds/index.html",
            f"{GAME}/echo-build/index.html",
            f"{GAME}/best-heroes/index.html",
            f"{GAME}/best-gear-and-pets/index.html",
            f"{GAME}/beginner-tips-and-fixes/index.html",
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_monster_survivors_best.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "No equivalent translated page.",
            }
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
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

    # 1. Write derived page manifest
    manifest_path = ROOT / f"data/{GAME}-pages.json"
    write_preserving_eol(manifest_path, json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n")

    # 2. Pre-sync game-seo & integrations so write_html sees fresh state
    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)
    sync_integrations()
    sync_privacy_policy()
    sync_discovery(data, m)
    sync_pages_list()

    # 3. Write all section pages
    for rel, html_s in outputs.items():
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html_s, encoding="utf-8")

    # 4. Run register_page.py to inject nav, crumbs, related tasks, footer, sitemap, content-dates
    rc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--sync-dates"],
        check=False,
    )
    if rc.returncode != 0:
        raise RuntimeError(f"register_page.py failed with exit code {rc.returncode}")

    # 5. Sync 404 shell nav + footer from rendered hub
    hub_html = (ROOT / f"{GAME}/index.html").read_text(encoding="utf-8")
    p404 = ROOT / f"{GAME}/404.html"
    write_html(p404, sync_404_shell_html(hub_html, p404.read_text(encoding="utf-8")), encoding="utf-8")

    # 6. Final game_seo FAQPage JSON-LD sync & root index.html / games/index.html discovery card sync
    sync_game_seo(faqs, apply_edit=True)
    idx_path = ROOT / "index.html"
    write_html(idx_path, idx_path.read_text(encoding="utf-8"), encoding="utf-8")
    gidx_script = ROOT / "scripts/build_games_index.py"
    if gidx_script.exists():
        grc = subprocess.run([sys.executable, str(gidx_script)], check=False)
        if grc.returncode != 0:
            raise RuntimeError(f"build_games_index.py failed with exit code {grc.returncode}")

    # 7. Verify register_page --check clean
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

    # 1. Baseline JSON-LD + in-page #fragment integrity
    for rel, html_s in outputs.items():
        for jm in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html_s, re.S):
            parsed = json.loads(jm.group(1))
            must("@context" in parsed, f"invalid JSON-LD in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")

    # 2. In-memory minus-1 mutation across weapons, combos, heroes, gear_sets, pets, builds, fixes
    mut = copy.deepcopy(data)
    mut["weapons"] = [w for w in mut["weapons"] if w["slug"] != "bow"]
    mut["weapon_combos"] = [c for c in mut["weapon_combos"] if c["slug"] != "starter-early-chapters"]
    mut["heroes"] = [h for h in mut["heroes"] if h["slug"] != "rootsy"]
    mut["gear_sets"] = [g for g in mut["gear_sets"] if g["slug"] != "guardian-set"]
    mut["pets"] = [p for p in mut["pets"] if p["slug"] != "boingwisp"]
    mut["builds"] = mut["builds"][:-1]
    mut["echo_variants"] = mut["echo_variants"][:-1]
    mut["fixes"] = mut["fixes"][:-1]
    mut_out, _, m1 = render_all(mut, email)

    must(m1["n_weapons"] == m0["n_weapons"] - 1, "weapon count mutation setup")
    must(m1["n_combos"] == m0["n_combos"] - 1, "combo count mutation setup")
    must(m1["n_echo_variants"] == m0["n_echo_variants"] - 1, "echo_variants count mutation setup")
    must(f"{m1['n_weapons']} ranked" in get_meta(mut_out[f"{GAME}/index.html"]).lower(), "hub meta description hardcoded weapon count")
    must(f"{m1['n_combos']} combos" in get_meta(mut_out[f"{GAME}/index.html"]).lower(), "hub meta description hardcoded combo count")
    must(f"({m1['n_echo_variants']} variants)" in get_meta(mut_out[f"{GAME}/echo-build/index.html"]).lower(), "echo-build meta hardcoded variant count")
    must(f"All {m1['n_echo_variants']} Echo Build Variants" in mut_out[f"{GAME}/echo-build/index.html"], "echo-build H2 hardcoded variant count")
    must(f"Showing {m1['n_weapons']} of {m1['n_weapons']} weapons" in get_block(mut_out[f"{GAME}/best-weapons/index.html"], r'data-role="status"[^>]*>.*?</p>', "weapon status"), "weapon status hardcoded")
    must(f"All ({m1['n_weapons']})" in mut_out[f"{GAME}/best-weapons/index.html"], "weapon chip hardcoded")
    must(f"Showing {m1['n_combos']} of {m1['n_combos']} weapon combos" in get_block(mut_out[f"{GAME}/weapon-combos-tier-list/index.html"], r'data-role="status"[^>]*>.*?</p>', "combo status"), "combo status hardcoded")
    must(f"All ({m1['n_combos']})" in mut_out[f"{GAME}/weapon-combos-tier-list/index.html"], "combo chip hardcoded")
    must(f"Showing {m1['n_heroes']} of {m1['n_heroes']} heroes" in get_block(mut_out[f"{GAME}/best-heroes/index.html"], r'data-role="status"[^>]*>.*?</p>', "hero status"), "hero status hardcoded")
    must(f"Showing {m1['n_gear']} of {m1['n_gear']} gear sets" in get_block(mut_out[f"{GAME}/best-gear-and-pets/index.html"], r'data-role="status"[^>]*>.*?</p>', "gear status"), "gear status hardcoded")
    must(f"Showing {m1['n_pets']} of {m1['n_pets']} pets" in mut_out[f"{GAME}/best-gear-and-pets/index.html"], "pet status hardcoded")
    must(f"{m1['n_builds']} setups" in get_block(mut_out[f"{GAME}/best-builds/index.html"], r'<div class="answer-box">.*?</div>', "builds answer").lower(), "builds answer hardcoded")
    must(f"{m1['n_fixes']} iPhone/Android" in get_meta(mut_out[f"{GAME}/beginner-tips-and-fixes/index.html"]), "tips meta hardcoded fix count")
    must(f"Best Weapons ({m1['n_weapons']} Ranked)" in mut_out[f"{GAME}/404.html"], "404 hardcoded weapon count")
    must(f"Weapon Combos ({m1['n_combos']} Ranked)" in mut_out[f"{GAME}/404.html"], "404 hardcoded combo count")
    must(f"{m1['n_weapons']} weapons, {m1['n_combos']} weapon combos, Echo Plasma Beam build, {m1['n_heroes']} heroes" in discovery_summary(mut, m1), "discovery summary hardcoded")

    # 3. Verify post-register_page.apply_page footer/crumbs + 404 shell sync under mutation
    import register_page
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], mut_manifest, "")
    reg_w = register_page.apply_page(mut_out[f"{GAME}/best-weapons/index.html"], mut_manifest, "best-weapons")
    reg_c = register_page.apply_page(mut_out[f"{GAME}/weapon-combos-tier-list/index.html"], mut_manifest, "weapon-combos-tier-list")
    reg_e = register_page.apply_page(mut_out[f"{GAME}/echo-build/index.html"], mut_manifest, "echo-build")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must(f"Best Weapons Tier List ({m1['n_weapons']} Ranked)" in reg_w, "post-register footer weapon count failed")
    must(f"Weapon Combos Tier List ({m1['n_combos']} Ranked)" in reg_c, "post-register footer combo count failed")
    must(f"Echo Best Build ({m1['n_echo_variants']} Variants)" in reg_e, "post-register footer echo variant count failed")
    must(f"Best Heroes &amp; Unlocks ({m1['n_heroes']} Ranked)" in reg_404, "404 inherited footer hero count failed")
    must('aria-current="page"' not in reg_404, "404 nav leaked aria-current=page")

    # 4. Field-value mutation checks (slot_unlock_levels, echo_gem_cost, android_rating_score — B07)
    mut_f = copy.deepcopy(data)
    mut_f["slot_unlock_levels"] = [1, 6, 13, 21]
    mut_f["echo_gem_cost"] = 12345
    mut_f["android_rating_score"] = 4.1
    mf_out, _, _ = render_all(mut_f, email)
    for rel, html_s in mf_out.items():
        must("10,000" not in html_s, f"hardcoded 10,000 gems leaked in {rel}")
        must("5/12/20" not in html_s, f"hardcoded 5/12/20 slots leaked in {rel}")
        must("Level 5 (Slot 2)" not in html_s, f"hardcoded Level 5 slot leaked in {rel}")
        must("Lvl 5," not in html_s and "Lvl 12," not in html_s and "Lvl 20" not in html_s, f"hardcoded Lvl 5/12/20 leaked in {rel}")
    must("12,345" in mf_out[f"{GAME}/best-heroes/index.html"], "mutated echo_gem_cost missing on heroes page")
    must("6/13/21" in mf_out[f"{GAME}/beginner-tips-and-fixes/index.html"], "mutated slot_unlock_levels missing on tips page")
    must("4.1/5" in mf_out[f"{GAME}/index.html"] and "3.9/5" not in mf_out[f"{GAME}/index.html"], "mutated android_rating_score failed on hub")

    print("SELF-TEST PASS: dynamic counts (incl. minus-1 + field mutations + post-register footer/crumbs/404), JSON-LD, and fragment integrity verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
