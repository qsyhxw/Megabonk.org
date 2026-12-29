"""Build the Pokémon Champions game hub, 5 interactive guide/database pages, trust pages, and 404 on Megabonk.org.

Single sources of truth:
- Game meta, 86-Pokémon Reg M-D tier list, 87 Megas, 8 new abilities, 16 top teams, 10 top cores, VP/platform rules:
  data/pokemon-champions-data.json
- Dual-clock Mystery Gift codes:
  data/pokemon-champions-codes.json
- Page manifest:
  data/pokemon-champions-pages.json (synced via scripts/register_page.py)
- Public contact:
  config/site-contact.json

Zero third-party dependencies (Python stdlib + local repo scripts only).
"""
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
import argparse
import copy
import hashlib
import json
import re
import struct
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/pokemon-champions/"
SITE = "https://megabonk.org"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js">'
    '</script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)

TYPES_ALL = [
    "Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting", "Poison", "Ground",
    "Flying", "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy",
]
TIERS_ORDER = ["S", "A", "B", "C"]
TIER_LABELS = {"S": "Meta Defining", "A": "Strong", "B": "Viable", "C": "Niche"}


def clean_html(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def asset_hash(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    return hashlib.sha256(fp.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]


def image_dims(rel_path):
    """Read real pixel dimensions from local WebP/PNG file using stdlib only."""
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


def load_data():
    return json.loads((ROOT / "data/pokemon-champions-data.json").read_text(encoding="utf-8"))


def load_codes_raw():
    return json.loads((ROOT / "data/pokemon-champions-codes.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def parse_iso_date(s):
    return date.fromisoformat(s)


def resolve_codes(codes_obj, as_of_str):
    """Dual-clock code classifier: enforces added <= as_of, expires_at, and review_by."""
    as_of = parse_iso_date(as_of_str)
    active = []
    expired = []
    needs_review = []
    for item in codes_obj.get("codes", []):
        added = item.get("added")
        if added and as_of < parse_iso_date(added):
            continue
        exp = item.get("expires_at")
        rev = item.get("review_by")
        is_expired = bool(exp and as_of > parse_iso_date(exp))
        entry = dict(item)
        entry["is_expired"] = is_expired
        entry["needs_review"] = bool((not is_expired) and rev and as_of > parse_iso_date(rev))
        if is_expired:
            expired.append(entry)
        else:
            active.append(entry)
            if entry["needs_review"]:
                needs_review.append(entry)
    return {"as_of": as_of_str, "active": active, "expired": expired, "needs_review": needs_review}


def resolve_home_bonuses(bonuses, as_of_str):
    """Evaluate HOME deposit bonus active/expired status as of as_of_str."""
    as_of = parse_iso_date(as_of_str)
    out = []
    for h in bonuses:
        starts = h.get("starts_at")
        if starts and as_of < parse_iso_date(starts):
            continue
        exp = h.get("expires_at")
        is_exp = bool(exp and as_of > parse_iso_date(exp))
        entry = dict(h)
        entry["resolved_status"] = "expired" if is_exp else "active"
        entry["display_window"] = f"{h['window']} (Ended)" if is_exp else h["window"]
        out.append(entry)
    return out


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def type_pills(types):
    return " ".join(f'<span class="type-pill type-{escape(t, quote=True)}">{escape(t)}</span>' for t in types)


def fig(src, alt, eager=False, src_1280=""):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    srcset_attr = ""
    if src_1280:
        image_dims(src_1280)
        srcset_attr = f' srcset="{escape(src, quote=True)} 800w, {escape(src_1280, quote=True)} 1280w" sizes="(max-width: 820px) 100vw, 800px"'
    return f'<figure class="shot"><img src="{escape(src, quote=True)}"{srcset_attr} width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'


def faq_block(items):
    """Render visible FAQ items (each <p> matches FAQPage JSON-LD verbatim)."""
    parts = ['<div class="faq-list">']
    for item in items:
        q, a = item[0], item[1]
        parts.append(f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>')
    parts.append("</div>")
    return "".join(parts)


def shell(
    *,
    title,
    desc,
    canonical_path,
    og_image,
    body_class,
    data_format,
    main_html,
    include_ads=True,
    include_hub_css=False,
    include_tools_js=False,
    noindex=False,
    theme_v="",
    hub_v="",
    tools_v="",
):
    canon = f"{SITE}{canonical_path}"
    og_abs = f"{SITE}{og_image}" if og_image.startswith("/") else og_image
    robots_meta = '<meta name="robots" content="noindex, follow">' if noindex else ""
    hub_link = f'<link rel="stylesheet" href="/assets/pokemon-champions/hub.css?v={hub_v}">' if include_hub_css else ""
    ad_block = AD if include_ads else ""
    tools_tag = f'<script defer src="/assets/pokemon-champions/tools.js?v={tools_v}"></script>' if include_tools_js else ""

    return clean_html(f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(desc)}">
  {robots_meta}
  <link rel="canonical" href="{escape(canon, quote=True)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(desc)}">
  <meta property="og:url" content="{escape(canon, quote=True)}">
  <meta property="og:image" content="{escape(og_abs, quote=True)}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/assets/pokemon-champions/favicon.ico" sizes="any">
  <link rel="icon" type="image/svg+xml" href="/assets/pokemon-champions/favicon.svg">
  <link rel="icon" type="image/png" sizes="64x64" href="/assets/pokemon-champions/favicon-64.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/assets/pokemon-champions/apple-touch-icon.png">
  <link rel="preload" href="/assets/fonts/barlow-condensed-800-italic.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/assets/guide-article-layout.css">
  <link rel="stylesheet" href="/assets/pokemon-champions/theme.css?v={theme_v}">
  {hub_link}
  {ad_block}
</head>
<body class="{escape(body_class, quote=True)}" data-format="{escape(data_format, quote=True)}">
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="{BASE}">
        <img src="/assets/pokemon-champions/logo.svg" width="34" height="34" alt="">
        <span class="brand-text">
          <span class="brand-title">Pokémon Champions</span>
          <span class="brand-sub">Reg M-D Guide &amp; Wiki</span>
        </span>
      </a>
      <nav class="desktop-nav" aria-label="Pokémon Champions navigation"></nav>
      <details class="mobile-menu">
        <summary>Menu</summary>
        <nav class="mobile-links" aria-label="Pokémon Champions mobile navigation"></nav>
      </details>
    </div>
  </header>
  <main id="main">
    {main_html}
  </main>
  <footer class="site-footer" data-reg></footer>
  {tools_tag}
</body>
</html>""")


def build_home(data, codes_state, versions):
    meta = data["meta"]
    tl = data["tier_list"]
    megas = data["megas"]
    s_tier = [p for p in tl if p["tier"] == "S"]
    active_n = len(codes_state["active"])
    active_preview = codes_state["active"][0]["code"] if active_n else "No active shared code"
    resolved_home = resolve_home_bonuses(data["home_bonuses"], codes_state["as_of"])
    viv_active = any("Vivillon" in h["title"] and h["resolved_status"] == "active" for h in resolved_home)

    # Lookup cards (all 86 ranked Pokemon)
    lookup_cards = []
    for p in tl:
        search_blob = f"{p['name']} {' '.join(p['types'])} {p['role']} {p['tier']} tier"
        lookup_cards.append(
            f'<a class="pc-mini-pk" href="{BASE}tier-list/?pokemon={escape(p["slug"], quote=True)}#pk-{escape(p["slug"], quote=True)}" '
            f'data-slug="{escape(p["slug"], quote=True)}" data-tier="{escape(p["tier"], quote=True)}" '
            f'data-mega="{"1" if p["is_mega"] else "0"}" data-regmd="{"1" if p["is_reg_md"] else "0"}" '
            f'data-search="{escape(search_blob, quote=True)}">'
            f'<img src="{escape(p["icon"], quote=True)}" width="38" height="38" loading="lazy" alt="">'
            f'<span class="pk-info"><span class="pk-name">{escape(p["name"])}</span>'
            f'<span class="pk-meta">Tier {escape(p["tier"])} · {p["score"]:.1f}</span></span></a>'
        )

    # S-Tier preview strip (8 picks)
    featured_build_slugs = {"mega-raichu-y", "mega-floette", "mega-charizard-y"}
    stier_cards = []
    for p in s_tier:
        card_href = f"{BASE}{p['slug']}-build/" if p["slug"] in featured_build_slugs else f"{BASE}tier-list/?pokemon={escape(p['slug'], quote=True)}#pk-{escape(p['slug'], quote=True)}"
        stier_cards.append(
            f'<a class="pc-stier-card" href="{card_href}">'
            f'<img src="{escape(p["icon"], quote=True)}" width="48" height="48" loading="lazy" alt="">'
            f'<span class="st-body"><span class="st-name">{escape(p["name"])}</span>'
            f'<span class="st-role">{escape(p["role"])} · {p["score"]:.1f}</span></span></a>'
        )

    # Asymmetric 6-entry mosaic (1 featured + 5 tool/guide tiles, all using real game icons)
    entries = [
        (
            True,
            f"{BASE}tier-list/",
            "/assets/pokemon-champions/icons/rillaboom.webp",
            f"Regulation M-D Tier List ({len(tl)} Pokémon)",
            "Filter all 86 VGC Doubles tournament-ranked picks by S–C tier, type, Mega status, and Reg M-D additions, plus 3v3 Singles standout notes.",
            "Open full tier grid →",
        ),
        (
            False,
            f"{BASE}mega-evolutions/",
            "/assets/pokemon-champions/icons/mega-raichu-y.webp",
            f"All {len(megas)} Mega Evolutions & Abilities",
            f"Complete Omni Ring Mega database covering all {sum(1 for m in megas if m['is_za_new'])} Legends: Z-A / Champions Mega forms and 8 brand-new Abilities.",
            "Browse Mega database →",
        ),
        (
            False,
            f"{BASE}teams/",
            "/assets/pokemon-champions/icons/mega-charizard-y.webp",
            f"Best Reg M-D Teams & Top {len(data['top_cores'])} Cores",
            "6 tournament-proven 6-Pokémon loadouts, Top 10 pair win rates, Doubles vs Singles planning, and the 8 new Reg M-D items.",
            "View top teams →",
        ),
        (
            False,
            f"{BASE}codes/",
            "/assets/pokemon-champions/icons/mega-floette.webp",
            f"Mystery Gift Codes ({active_n} Active) & HOME Stones",
            (
                f"Current code {active_preview} plus free Kalos & Eternal Floette Mega Stones and Vivillon VP via Pokémon HOME."
                if viv_active
                else f"Current code {active_preview} plus ongoing free Kalos & Eternal Floette Mega Stones via Pokémon HOME."
            ),
            "Claim active rewards →",
        ),
        (
            False,
            f"{BASE}vp-training/",
            "/assets/pokemon-champions/icons/incineroar.webp",
            "VP Farming & Stat Points (32/66) Calculator",
            "Convert 252/510 EVs into 32/66 Stat Points, calculate exact VP costs, and check Switch/Mobile/Starter Pack rules.",
            "Open VP calculator →",
        ),
        (
            False,
            f"{BASE}mega-evolutions/?batch=regmd#mega-table",
            "/assets/pokemon-champions/icons/mega-heatran.webp",
            "New Reg M-D Additions & v1.3.0 Patch",
            "Filter the 4 new Regulation M-D Megas (Heatran, Latias, Latios, Tatsugiri) and inspect the 24 new Pokémon and 8 items.",
            "Inspect Reg M-D Megas →",
        ),
    ]
    mosaic_html = []
    for feat, href, icon, heading, desc_s, cta in entries:
        cls = "pc-entry-card is-featured" if feat else "pc-entry-card"
        mosaic_html.append(
            f'<a class="{cls}" href="{escape(href, quote=True)}">'
            f'<div class="entry-head"><img class="entry-icon" src="{escape(icon, quote=True)}" width="50" height="50" loading="eager" alt="">'
            f'<h3 class="entry-title">{escape(heading)}</h3></div>'
            f'<p class="entry-desc">{escape(desc_s)}</p>'
            f'<span class="entry-cta">{escape(cta)}</span></a>'
        )

    # Reg M-D patch & new additions lists
    patch_items = "".join(
        f'<li><strong>{escape(m["move"])}:</strong> {escape(m["change"])}</li>'
        for m in data["reg_md"]["patch_130_moves"]
    )
    new_items_list = ", ".join(x["name"] for x in data["reg_md"]["new_items"])
    new_poke_list = ", ".join(data["reg_md"]["new_pokemon"])

    faqs = [
        (
            "What is the current competitive ruleset in Pokémon Champions?",
            f"Pokémon Champions runs {meta['regulation']} ({meta['regulation_window']}) on software Version {meta['version']}, with Ranked Battle {meta['season']} running {meta['season_window']}. Regulation M-D adds 24 Pokémon, 4 Mega Evolutions, and 8 returning held items including Choice Band, Choice Specs, and Assault Vest.",
            f'<div class="faq-link-row"><a href="{BASE}tier-list/">See the full Regulation M-D Tier List →</a></div>',
        ),
        (
            "Do you need Nintendo Switch Online to play Pokémon Champions?",
            "No. Because Pokémon Champions is a free-to-start title, Ranked Battles, Casual Battles, and Private Battles on Nintendo Switch and Switch 2 do not require a Nintendo Switch Online subscription. Cross-platform play with iOS and Android is included by default.",
            f'<div class="faq-link-row"><a href="{BASE}vp-training/#platforms">Check full platform &amp; Starter Pack table →</a></div>',
        ),
        (
            "How do Stat Points replace EVs in Pokémon Champions?",
            "Every Pokémon is calculated with the equivalent of 31 IVs in all stats, and traditional 510 EVs are replaced by Stat Points capped at 32 per single stat and 66 total. Spending 2 VP adds 1 Stat Point, while importing from Pokémon HOME converts Level 50 EVs automatically (4 EVs for the first point, 8 EVs for each additional point).",
            f'<div class="faq-link-row"><a href="{BASE}vp-training/#vp-calc">Calculate spreads in the Stat Points &amp; VP Calculator →</a></div>',
        ),
        (
            "Can Pokémon recruited in Pokémon Champions be sent back to Pokémon HOME?",
            "No. Pokémon HOME transfers into Pokémon Champions are one-way for Champions-recruited Pokémon: any Pokémon recruited or claimed inside Pokémon Champions cannot be deposited into Pokémon HOME.",
        ),
        (
            "What is the active Pokémon Champions Mystery Gift code right now?",
            (
                f"As of {codes_state['as_of']}, the active shared region-free Mystery Gift code is {active_preview}, granting {codes_state['active'][0]['reward']} through {codes_state['active'][0]['expires_at']}. Players who transfer Chesnaught, Delphox, Greninja, or Eternal Flower Floette from Pokémon Legends: Z-A via Pokémon HOME also receive their Mega Stones for free."
                if active_n
                else f"As of {codes_state['as_of']}, no shared serial code is active, but ongoing Pokémon HOME deposit bonuses from Pokémon Legends: Z-A still grant 4 free Mega Stones for Chesnaught, Delphox, Greninja, and Eternal Flower Floette."
            ),
            f'<div class="faq-link-row"><a href="{BASE}codes/">View all Mystery Gift codes &amp; HOME rewards →</a></div>',
        ),
        (
            "What is included in the Pokémon Champions Starter Pack on Nintendo Switch?",
            "The optional Nintendo Switch Starter Pack expands your Pokémon Box storage from 30 to 80 slots, grants 50 Training Tickets and 30 Teammate Tickets, and unlocks the Pokémon Let's Go Battle! Trainer music track. You can buy it even after downloading the free version.",
        ),
        (
            "What is Pokémon Champions Junior?",
            "Released on September 9, 2026 in Germany (USK 12+) and Brazil (ClassInd 14+), Pokémon Champions Junior is a restricted Nintendo eShop edition for younger VGC competitors that removes in-app purchases, Roster Ranch recruitment, Battle Passes, missions, tickets, friends, and Mystery Gift.",
        ),
    ]

    hero_w, hero_h = image_dims("/assets/pokemon-champions/promo/hero-arena-800.webp")

    main_html = f"""
    <section class="pc-stage-hero">
      <div class="wrap pc-hero-grid">
        <div class="pc-hero-copy">
          <span class="pc-hero-kicker">Unofficial Competitive Wiki · {escape(meta['regulation'])}</span>
          <h1>Pokémon Champions Guide &amp; Wiki</h1>
          <p class="pc-hero-lead">Data-backed Regulation M-D tier lists for {len(tl)} ranked Pokémon, all {len(megas)} Mega Evolutions &amp; new Abilities, top tournament teams, active Mystery Gift codes, and a 32/66 Stat Points VP calculator.</p>
          <div class="pc-status-strip">
            <span>Switch · Switch 2 · iOS · Android</span>
            <span>Free-to-start (No NSO)</span>
            <span>v{escape(meta['version'])} · {escape(meta['season'])}</span>
            <span>Updated {escape(meta['updated_human'])}</span>
          </div>
          <div class="pc-hero-actions">
            <a class="btn-primary" href="{BASE}tier-list/">Reg M-D Tier List</a>
            <a class="btn-secondary" href="{BASE}mega-evolutions/">All {len(megas)} Megas</a>
          </div>
        </div>
        <div class="pc-hero-visual">
          <img src="/assets/pokemon-champions/promo/hero-arena-800.webp" srcset="/assets/pokemon-champions/promo/hero-arena-800.webp 800w, /assets/pokemon-champions/promo/hero-arena-1280.webp 1200w" sizes="(max-width: 960px) 100vw, 520px" width="{hero_w}" height="{hero_h}" loading="eager" alt="Pokémon Champions stadium battle key art with Charizard, Gardevoir, Pikachu, and Lucario">
        </div>
      </div>
    </section>

    <section class="wrap pc-straddle-wrap" aria-label="Quick Pokémon Champions roster lookup">
      <div class="pc-lookup-bar">
        <h2 style="margin:0 0 10px;font-size:1.2rem;border-bottom:none;padding-bottom:0;">Instant Reg M-D Lookup ({len(tl)} Ranked Pokémon)</h2>
        <div class="pc-lookup-top">
          <div class="filter-field">
            <label for="hub-search">Search Pokémon, Type, or Role</label>
            <input id="hub-search" type="search" placeholder="Search Rillaboom, Mega Floette, Heatran, Fairy...">
          </div>
          <div class="filter-field">
            <label for="hub-tier">Filter Group</label>
            <select id="hub-tier">
              <option value="all">Top 8 (All Ranked)</option>
              <option value="S">S Tier Only ({len(s_tier)})</option>
              <option value="A">A Tier ({sum(1 for p in tl if p['tier']=='A')})</option>
              <option value="mega">Ranked Mega Evolutions</option>
              <option value="regmd">New in Regulation M-D</option>
            </select>
          </div>
        </div>
        <div class="pc-quick-chips" aria-label="Quick filtered views">
          <a href="{BASE}tier-list/?tier=S#tier-table">S-Tier ({len(s_tier)})</a>
          <a href="{BASE}tier-list/?filter=regmd#tier-table">Reg M-D New</a>
          <a href="{BASE}mega-evolutions/?batch=za#mega-table">Z-A Megas</a>
          <a href="{BASE}mega-evolutions/?batch=new-ability#mega-table">8 New Abilities</a>
          <a href="{BASE}codes/#active-codes">Active Codes ({active_n})</a>
          <a href="{BASE}vp-training/#vp-calc">VP Calculator</a>
        </div>
        <p id="hub-count" class="filter-count" aria-live="polite" style="margin-top:8px;">Showing top 4 of {len(tl)} ranked Reg M-D Pokémon (type to search all {len(tl)}).</p>
        <div id="hub-results" class="pc-lookup-results">
          {''.join(lookup_cards)}
        </div>
      </div>
    </section>

    <div class="wrap">
      <section class="pc-hub-section" data-hub-entries aria-label="Core Pokémon Champions guides and tools">
        <h2 style="margin-top:16px;">Core Databases &amp; Competitive Tools</h2>
        <div class="pc-mosaic">
          {''.join(mosaic_html)}
        </div>
      </section>

      <section aria-label="Current S-Tier preview">
        <h2>Current Regulation M-D S-Tier ({len(s_tier)} Meta Staples)</h2>
        <p>Community-reported tournament standings across 4,040 teams in 125 events (updated 23 Dec 2026). Click any Pokémon to jump straight to its role breakdown and synergy notes.</p>
        <div class="pc-stier-grid">
          {''.join(stier_cards)}
        </div>
      </section>

      <section id="reg-md-changes" aria-label="Regulation M-D and Version 1.3.0 changes">
        <h2>Regulation M-D &amp; Version {escape(meta['version'])} Changes</h2>
        <div class="pc-split-two">
          <div class="pc-panel">
            <h3>What Joined in Regulation M-D (2 Dec 2026 – 3 Mar 2027)</h3>
            <ul>
              <li><strong>4 New Mega Evolutions:</strong> {', '.join(escape(x) for x in data['reg_md']['new_megas'])}.</li>
              <li><strong>8 Returning Held Items:</strong> {escape(new_items_list)}.</li>
              <li><strong>24 Newly Legal Pokémon:</strong> {escape(new_poke_list)}.</li>
            </ul>
          </div>
          <div class="pc-panel">
            <h3>Version {escape(meta['version'])} Move Adjustments &amp; Latest Updates</h3>
            <ul>
              {patch_items}
              <li><strong>Active Code Watch:</strong> {escape(active_preview)} expires 31 Dec 2026 — see <a href="{BASE}codes/">Mystery Gift Codes</a>.</li>
            </ul>
          </div>
        </div>
      </section>

      <section id="about-game" aria-label="About Pokémon Champions">
        <h2>About Pokémon Champions</h2>
        <p>Developed by The Pokémon Works and published by Nintendo and The Pokémon Company, <em>Pokémon Champions</em> is a free-to-start online battle simulator for Nintendo Switch (launched 8 Apr 2026) and mobile devices (iOS/Android launched 17 Jun 2026). It combines main-series types, Abilities, and Omni Ring Mega Evolution with a streamlined 32/66 Stat Points training system and Pokémon HOME connectivity. Check the {ext('https://champions.pokemon.com/en-us/', 'official Pokémon Champions website')} for tournament announcements.</p>
      </section>

      <section id="faq" aria-label="Frequently asked questions">
        <h2>Pokémon Champions FAQ</h2>
        {faq_block(faqs)}
      </section>
    </div>
    """

    html = shell(
        title="Pokémon Champions Guide & Wiki: Tier List, Megas & Teams",
        desc=f"Pokémon Champions v{meta['version']} Reg M-D wiki: 86-Pokémon tier list, all {len(megas)} Mega Evolutions & new Abilities, top teams, active codes, and VP calculator.",
        canonical_path=BASE,
        og_image="/assets/pokemon-champions/promo/hero-arena-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-hub",
        data_format="hub",
        main_html=main_html,
        include_ads=True,
        include_hub_css=True,
        include_tools_js=True,
        theme_v=versions["theme"],
        hub_v=versions["hub"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_tier_list(data, versions):
    meta = data["meta"]
    tl = data["tier_list"]
    by_tier = {t: [p for p in tl if p["tier"] == t] for t in TIERS_ORDER}

    tier_rows = []
    for t in TIERS_ORDER:
        chips = []
        for p in by_tier[t]:
            badge = '<span class="chip-tag">M-D</span>' if p["is_reg_md"] else ""
            chips.append(
                f'<a class="tier-chip" href="#pk-{escape(p["slug"], quote=True)}">'
                f'<img src="{escape(p["icon"], quote=True)}" width="36" height="36" loading="eager" alt="">'
                f'<span>{escape(p["name"])}</span>{badge}</a>'
            )
        tier_rows.append(
            f'<div class="tier-row"><div class="tier-rank tier-{t}">{t}<small>{escape(TIER_LABELS[t])}</small></div>'
            f'<div class="tier-cells">{"".join(chips)}</div></div>'
        )

    table_rows = []
    for p in tl:
        badges = []
        if p["is_mega"]:
            badges.append('<span class="badge badge-za">Mega</span>')
        if p["is_reg_md"]:
            badges.append('<span class="badge badge-new">Reg M-D</span>')
        if p["singles_note"]:
            badges.append('<span class="badge badge-tier-B">3v3 Pick</span>')
        reason_full = p["reason"] + (f" Singles note: {p['singles_note']}" if p["singles_note"] else "")
        table_rows.append(
            f'<tr id="pk-{escape(p["slug"], quote=True)}" data-slug="{escape(p["slug"], quote=True)}" '
            f'data-name="{escape(p["name"], quote=True)}" data-tier="{escape(p["tier"], quote=True)}" '
            f'data-score="{p["score"]:.1f}" data-types="{escape(",".join(p["types"]), quote=True)}" '
            f'data-mega="{"1" if p["is_mega"] else "0"}" data-regmd="{"1" if p["is_reg_md"] else "0"}" '
            f'data-singles="{"1" if p["singles_note"] else "0"}">'
            f'<td><span class="badge badge-tier-{escape(p["tier"], quote=True)}">{escape(p["tier"])}</span></td>'
            f'<td><div class="entity-cell"><img src="{escape(p["icon"], quote=True)}" width="40" height="40" loading="lazy" alt=""><span>{escape(p["name"])}</span></div></td>'
            f'<td>{type_pills(p["types"])}</td>'
            f'<td><strong>{p["score"]:.1f}</strong></td>'
            f'<td>{escape(p["role"])} {" ".join(badges)}</td>'
            f'<td>{escape(reason_full)}</td>'
            f'</tr>'
        )

    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in TYPES_ALL)
    w3_rows = "".join(
        f'<tr><td><strong>{escape(x["pokemon"])}</strong></td><td><span class="badge badge-new">{escape(x["change"])}</span></td><td>{escape(x["reason"])}</td></tr>'
        for x in data["tier_week3_changes"]
    )
    singles_rows = "".join(
        f'<tr><td><div class="entity-cell"><img src="{escape(p["icon"], quote=True)}" width="36" height="36" loading="lazy" alt=""><span>{escape(p["name"])}</span></div></td>'
        f'<td><span class="badge badge-tier-{escape(p["tier"], quote=True)}">{escape(p["tier"])}</span></td><td>{escape(p["singles_note"])}</td></tr>'
        for p in tl if p["singles_note"]
    )

    faqs = [
        (
            "Who are the best S-Tier Pokémon in Pokémon Champions Regulation M-D?",
            "The 8 S-Tier staples in Regulation M-D (23 Dec 2026 tournament standings) are Rillaboom, Sneasler, Basculegion, Mega Raichu Y, Mega Floette, Incineroar, Kingambit, and Heatran. Together they control terrain, Intimidate pivoting, Mega speed tiers, and late-game priority.",
        ),
        (
            "Which Regulation M-D newcomers climbed fastest into the meta?",
            "Heatran jumped straight into S tier as the premier Fire/Steel answer to Fairy Aura Mega Floette and Sun cores, while Regidrago, Regieleki, and Dondozo established strong A-tier tournament shares.",
        ),
        (
            "How does the 3v3 Singles meta differ from VGC Doubles in Pokémon Champions?",
            "In 3v3 Singles, your chosen Mega Evolution fills one-third of your battle party and Protect is far less common, elevating self-sufficient wallbreakers and setup threats like Mega Floette, Kingambit, Sneasler, Dragapult, and Mega Charizard Y.",
        ),
        (
            "How often does the Pokémon Champions Tier List shift?",
            "Regulation M-D runs from December 2, 2026 through March 3, 2027 across three monthly Ranked Seasons (starting with Season M-9 through January 6, 2027), with tournament usage shifting weekly as players adapt to Choice Band, Choice Specs, Assault Vest, and the new Megas.",
        ),
    ]

    main_html = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Pokémon Champions Tier List (Regulation M-D)</h1>
        <p class="page-meta">
          <span class="meta-pill">Patch v{escape(meta['version'])}</span>
          <span class="meta-pill crimson">Community-Reported Rankings</span>
          <span>Megabonk.org · Updated {escape(meta['updated_human'])} · VGC Doubles Tournament Standings + 3v3 Singles Notes</span>
        </p>
        <div class="quick-answer">
          <p><strong>Best S-Tier picks right now (Reg M-D Week 3):</strong> <strong>Rillaboom</strong>, <strong>Sneasler</strong>, <strong>Basculegion</strong>, <strong>Mega Raichu Y</strong>, <strong>Mega Floette</strong>, <strong>Incineroar</strong>, <strong>Kingambit</strong>, and <strong>Heatran</strong>. Rankings combine 4,040 teams across 125 tournament events (updated 23 Dec 2026); click any icon below to jump straight to its matchup breakdown.</p>
        </div>
        <div class="tier-grid" aria-label="Regulation M-D Tier Grid">
          {''.join(tier_rows)}
        </div>
        <nav class="toc" aria-label="On this page">
          <span class="toc-label">Jump to:</span>
          <a href="#goal-picks">Best by Goal</a>
          <a href="#tier-table">Full 86-Pokémon Filter Table</a>
          <a href="#singles-meta">3v3 Singles Highlights</a>
          <a href="#week3-shifts">Week 3 Tier Shifts</a>
          <a href="#faq">FAQ</a>
        </nav>
      </div>

      <article class="prose">
        <h2 id="goal-picks">Best Picks by Competitive Goal</h2>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Goal</th><th>Top Recommendations</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
            <tbody>
              <tr><td><strong>Fastest Ranked Climb</strong></td><td>Incineroar + Rillaboom + Mega Floette</td><td>Fake Out and Parting Shot loops buy safe turns for Fairy Aura spread damage.</td><td>Requires careful play into Heatran and Steel-heavy balance teams.</td></tr>
              <tr><td><strong>Best Mega Slot (Doubles)</strong></td><td>Mega Raichu Y / Mega Floette / Mega Metagross</td><td>No Guard Thunder, Fairy Aura burst, and Psychic Terrain Tough Claws dictate match pace.</td><td>You can only Mega Evolve one Pokémon per battle via the Omni Ring.</td></tr>
              <tr><td><strong>Best Anti-Meta Answer</strong></td><td>Heatran + Kingambit + Milotic</td><td>Punishes Fairy Aura spam, Sun cores, and double-Intimidate leads simultaneously.</td><td>Vulnerable to fast Fighting burst from Sneasler if speed control slips.</td></tr>
              <tr><td><strong>Budget Starter Core</strong></td><td>Incineroar + Rillaboom + Sneasler + Kingambit</td><td>Zero Mega Stones required; functions across multiple Regulations without rebuilding from scratch.</td><td>Lower burst ceiling until you add a Reg M-D Mega or Choice-item sweeper.</td></tr>
            </tbody>
          </table>
        </div>

        {fig("/assets/pokemon-champions/frames/battle-doubles-800.webp", "Pokémon Champions 2v2 Doubles arena battle featuring Milotic, Charizard, and opposing stadium threats", src_1280="/assets/pokemon-champions/frames/battle-doubles-1280.webp")}

        <h2 id="tier-table">Full 86-Pokémon Regulation M-D Filter Table</h2>
        <div class="filter-bar" role="region" aria-label="Filter ranked Pokémon">
          <div class="filter-field">
            <label for="tier-q">Search Name or Role</label>
            <input id="tier-q" type="search" placeholder="e.g. Heatran, Tailwind, Mega...">
          </div>
          <div class="filter-field">
            <label for="tier-select">Tier</label>
            <select id="tier-select">
              <option value="all">All Tiers (86)</option>
              <option value="S">S Tier (8)</option>
              <option value="A">A Tier (29)</option>
              <option value="B">B Tier (18)</option>
              <option value="C">C Tier (31)</option>
            </select>
          </div>
          <div class="filter-field">
            <label for="tier-type">Type</label>
            <select id="tier-type"><option value="all">All 18 Types</option>{type_opts}</select>
          </div>
          <div class="filter-field">
            <label for="tier-tag">Format Tag</label>
            <select id="tier-tag">
              <option value="all">All Entries</option>
              <option value="mega">Mega Evolutions Only</option>
              <option value="regmd">New in Reg M-D</option>
              <option value="singles">3v3 Singles Standouts</option>
            </select>
          </div>
          <div class="filter-field">
            <label for="tier-sort">Sort By</label>
            <select id="tier-sort">
              <option value="score-desc">Score (High → Low)</option>
              <option value="score-asc">Score (Low → High)</option>
              <option value="name-asc">Name (A → Z)</option>
            </select>
          </div>
          <div class="filter-actions">
            <button type="button" id="tier-reset" class="filter-reset">Reset</button>
          </div>
        </div>
        <p id="tier-count" class="filter-count" aria-live="polite">Showing {len(tl)} of {len(tl)} ranked Regulation M-D Pokémon.</p>
        <div class="table-wrap">
          <table class="data-table" id="tier-table-inner">
            <thead><tr><th>Tier</th><th>Pokémon</th><th>Type</th><th>Score</th><th>Role</th><th>Why It Ranks Here</th></tr></thead>
            <tbody>
              {''.join(table_rows)}
              <tr class="empty-row" hidden><td colspan="6">No ranked Pokémon match the current filters. Press Reset to restore all 86 entries.</td></tr>
            </tbody>
          </table>
        </div>

        <h2 id="singles-meta">3v3 Singles Meta Standouts (Reg M-D)</h2>
        <p>While official Play! Pokémon circuits use VGC Doubles, the in-game Ranked 3v3 Singles ladder rewards self-sufficient 1v1 wallbreakers and single-Mega carries. Prioritize these high-impact Singles threats, and pair them with our <a href="{BASE}mega-evolutions/">full 87 Mega Evolutions database</a>:</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Pokémon</th><th>Doubles Tier</th><th>3v3 Singles Role &amp; Edge</th></tr></thead>
            <tbody>{singles_rows}</tbody>
          </table>
        </div>

        <h2 id="week3-shifts">Regulation M-D Week 3 Risers &amp; Fallers</h2>
        <p>Tracked from live Limitless VGC and Play! Pokémon results through 23 Dec 2026 (compare full team builds on our <a href="{BASE}teams/">Best Reg M-D Teams</a> page or view live weekly usage charts on {ext('https://champteams.gg/tier-list', 'ChampTeams.gg')}):</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Pokémon</th><th>Movement</th><th>Meta Reason</th></tr></thead>
            <tbody>{w3_rows}</tbody>
          </table>
        </div>

        <section id="faq">
          <h2>Tier List FAQ</h2>
          {faq_block(faqs)}
        </section>
      </article>
      <p class="back-top"><a href="#main">Back to top ↑</a></p>
    </div>
    """
    # Ensure table id matches tools.js selector (#tier-table)
    main_html = main_html.replace('id="tier-table"', 'id="tier-table-sec"').replace('id="tier-table-inner"', 'id="tier-table"').replace('href="#tier-table"', 'href="#tier-table-sec"')

    html = shell(
        title="Pokémon Champions Tier List (Reg M-D Doubles & Singles)",
        desc="Regulation Set M-D Pokémon Champions tier list ranking 86 meta Pokémon from S to C across 4,040 tournament teams, with Doubles & 3v3 Singles filters.",
        canonical_path=f"{BASE}tier-list/",
        og_image="/assets/pokemon-champions/frames/battle-doubles-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="tier",
        main_html=main_html,
        include_ads=True,
        include_tools_js=True,
        theme_v=versions["theme"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_mega_evolutions(data, versions):
    meta = data["meta"]
    megas = data["megas"]
    new_abs = data["new_abilities"]
    za_count = sum(1 for m in megas if m["is_za_new"])
    md_count = sum(1 for m in megas if m["is_reg_md"])

    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in TYPES_ALL)

    ab_cards = []
    # Map ability -> megas that have it
    ab_holders = {}
    for m in megas:
        ab_holders.setdefault(m["ability"], []).append(m["name"])
    for ab in new_abs:
        raw_holders = ab_holders.get(ab["name"], ["Champions Mega"])
        if len(raw_holders) >= 3 and all("Tatsugiri" in h for h in raw_holders):
            holders = "Mega Tatsugiri (All 3 Forms)"
        else:
            holders = ", ".join(raw_holders)
        ab_cards.append(
            f'<div class="info-card"><h3>{escape(ab["name"])} <span class="badge badge-new">{escape(holders)}</span></h3>'
            f'<p>{escape(ab["effect"])}</p></div>'
        )

    featured_build_slugs = {"mega-raichu-y", "mega-floette", "mega-charizard-y"}
    rows = []
    for m in megas:
        st = m["stats"]
        stat_str = f"{st[0]}/{st[1]}/{st[2]}/{st[3]}/{st[4]}/{st[5]}" if len(st) == 6 else "—"
        spe = st[5] if len(st) == 6 else 0
        b_cls = "badge-new" if m["is_reg_md"] else ("badge-za" if m["is_za_new"] else "badge-classic")
        ab_html = f'<strong>{escape(m["ability"])}</strong> <span class="badge badge-new">New</span>' if m["is_new_ability"] else escape(m["ability"])
        tier_html = f'<span class="badge badge-tier-{escape(m["tier"], quote=True)}">{escape(m["tier"])}</span>'
        name_html = (
            f'<a href="{BASE}{escape(m["slug"], quote=True)}-build/"><strong>{escape(m["name"])}</strong></a> <small>· Build Guide</small>'
            if m["slug"] in featured_build_slugs
            else f'<span>{escape(m["name"])}</span>'
        )
        rows.append(
            f'<tr id="mega-{escape(m["slug"], quote=True)}" data-slug="{escape(m["slug"], quote=True)}" '
            f'data-dex="{m["dex"]}" data-name="{escape(m["name"], quote=True)}" data-bst="{m["bst"]}" '
            f'data-spe="{spe}" data-types="{escape(",".join(m["types"]), quote=True)}" '
            f'data-za="{"1" if m["is_za_new"] else "0"}" data-regmd="{"1" if m["is_reg_md"] else "0"}" '
            f'data-new-ab="{"1" if m["is_new_ability"] else "0"}">'
            f'<td><div class="entity-cell"><img src="{escape(m["icon"], quote=True)}" width="40" height="40" loading="lazy" alt="">{name_html}</div></td>'
            f'<td>{type_pills(m["types"])}</td>'
            f'<td>{ab_html}</td>'
            f'<td><strong>{m["bst"]}</strong><br><small>{stat_str}</small></td>'
            f'<td>{tier_html}</td>'
            f'<td><span class="badge {b_cls}">{escape(m["batch"])}</span></td>'
            f'</tr>'
        )

    faqs = [
        (
            "How many Mega Evolutions are playable in Pokémon Champions Regulation M-D?",
            f"As of Version {meta['version']} (Regulation Set M-D), Pokémon Champions supports {len(megas)} Mega Evolution entries, including {za_count} Legends: Z-A / Champions Mega forms (counting all three Mega Tatsugiri forms) and {len(megas) - za_count} returning classic Megas.",
        ),
        (
            "How do you trigger Mega Evolution in Pokémon Champions?",
            "Players Mega Evolve once per battle using the new Omni Ring mechanic while the Pokémon holds its matching Mega Stone. If you bring two Mega-capable Pokémon on your 6-slot team, choose which one transforms during the match based on team preview.",
        ),
        (
            "Which Mega Evolutions received brand-new Abilities in Pokémon Champions?",
            "Eight Legends: Z-A Mega Evolutions debut unique Abilities in Pokémon Champions: Piercing Drill (Mega Excadrill), Dragonize (Mega Feraligatr), Eelevate (Mega Eelektross), Mega Sol (Mega Meganium), Fire Mane (Mega Pyroar), Spicy Spray (Mega Scovillain), Aura Guard (Mega Lucario Z), and Special Order (Mega Tatsugiri).",
        ),
        (
            "How can you get Mega Stones for free via Pokémon HOME?",
            "Depositing a Chesnaught, Delphox, Greninja, or Eternal Flower Floette originally obtained in Pokémon Legends: Z-A into Pokémon HOME and accessing them in Pokémon Champions automatically unlocks Chesnaughtite, Delphoxite, Greninjite, and Floettite for free.",
            f'<div class="faq-link-row"><a href="{BASE}codes/#home-bonuses">Check all Pokémon HOME free deposit bonuses →</a></div>',
        ),
    ]

    main_html = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Pokémon Champions Mega Evolutions &amp; New Abilities ({len(megas)} Total)</h1>
        <p class="page-meta">
          <span class="meta-pill">Patch v{escape(meta['version'])}</span>
          <span class="meta-pill crimson">{za_count} Z-A / Champions Forms · {md_count} Reg M-D Entries</span>
          <span>Megabonk.org · Updated {escape(meta['updated_human'])}</span>
        </p>
        <div class="quick-answer">
          <p><strong>All {len(megas)} Omni Ring Megas:</strong> Filter by type, Legends: Z-A newcomers, Reg M-D debuts (<strong>Mega Heatran, Latias, Latios, Tatsugiri</strong>), and the <strong>8 new Abilities</strong>. Stats show HP/Atk/Def/SpA/SpD/Spe.</p>
          <p style="margin-top:8px;"><strong>Top Mega Build Guides:</strong> <a href="{BASE}mega-raichu-y-build/">Mega Raichu Y (S-Tier)</a> · <a href="{BASE}mega-floette-build/">Mega Floette (S-Tier)</a> · <a href="{BASE}mega-charizard-y-build/">Mega Charizard Y (#1 Sun Core)</a></p>
        </div>
        <nav class="toc" aria-label="On this page">
          <span class="toc-label">Jump to:</span>
          <a href="#mega-table-sec">All {len(megas)} Megas Table</a>
          <a href="#new-abilities">8 Exclusive Abilities</a>
          <a href="#omni-ring">Omni Ring &amp; Free Mega Stones</a>
          <a href="#top-megas">Best Reg M-D Megas</a>
          <a href="#faq">FAQ</a>
        </nav>
      </div>

      <article class="prose">
        <h2 id="mega-table-sec">Searchable All-{len(megas)} Mega Evolutions Database</h2>
        <div class="filter-bar" role="region" aria-label="Filter Mega Evolutions">
          <div class="filter-field">
            <label for="mega-q">Search Mega or Ability</label>
            <input id="mega-q" type="search" placeholder="e.g. Raichu, Fairy Aura, Levitate...">
          </div>
          <div class="filter-field">
            <label for="mega-batch">Origin / Batch</label>
            <select id="mega-batch">
              <option value="all">All {len(megas)} Megas</option>
              <option value="regmd">New in Reg M-D ({md_count})</option>
              <option value="za">Legends: Z-A / Champions ({za_count})</option>
              <option value="new-ability">8 Exclusive New Abilities</option>
              <option value="classic">Classic Megas ({len(megas) - za_count})</option>
            </select>
          </div>
          <div class="filter-field">
            <label for="mega-type">Type</label>
            <select id="mega-type"><option value="all">All 18 Types</option>{type_opts}</select>
          </div>
          <div class="filter-field">
            <label for="mega-sort">Sort By</label>
            <select id="mega-sort">
              <option value="bst-desc">Base Stat Total (High → Low)</option>
              <option value="spe-desc">Base Speed (Fast → Slow)</option>
              <option value="dex-asc">Pokédex Number</option>
              <option value="name-asc">Name (A → Z)</option>
            </select>
          </div>
          <div class="filter-actions">
            <button type="button" id="mega-reset" class="filter-reset">Reset</button>
          </div>
        </div>
        <p id="mega-count" class="filter-count" aria-live="polite">Showing {len(megas)} of {len(megas)} Mega Evolutions.</p>
        <div class="table-wrap">
          <table class="data-table" id="mega-table">
            <thead><tr><th>Mega Pokémon</th><th>Type</th><th>Ability</th><th>BST (HP/Atk/Def/SpA/SpD/Spe)</th><th>Reg M-D Tier</th><th>Batch</th></tr></thead>
            <tbody>
              {''.join(rows)}
              <tr class="empty-row" hidden><td colspan="6">No Mega Evolutions match the active filters. Press Reset to view all {len(megas)} entries.</td></tr>
            </tbody>
          </table>
        </div>
        <h2 id="new-abilities">8 Brand-New Mega Abilities in Pokémon Champions</h2>
        <p>Eight Mega Evolutions introduced in <em>Pokémon Legends: Z-A</em> receive brand-new Abilities engineered for the traditional turn-based battle system in <em>Pokémon Champions</em> (cross-checked against {ext('https://www.serebii.net/pokemonchampions/newabilities.shtml', 'Serebii New Abilities')}):</p>
        <div class="card-grid">
          {''.join(ab_cards)}
        </div>

        {fig("/assets/pokemon-champions/frames/mega-evolution-800.webp", "Mega Charizard Y transforming mid-battle during an Omni Ring Mega Evolution sequence in Pokémon Champions", src_1280="/assets/pokemon-champions/frames/mega-evolution-1280.webp")}

        <h2 id="omni-ring">Omni Ring Rules &amp; Free Mega Stone Unlocks</h2>
        <p>The <strong>Omni Ring</strong> replaces region-specific Mega Rings and allows one Mega Evolution per match. While most Mega Stones are acquired through in-game shop progression and Ranked Battle Passes, four top Kalos Mega Stones—<strong>Chesnaughtite</strong>, <strong>Delphoxite</strong>, <strong>Greninjite</strong>, and <strong>Floettite</strong>—are permanently free when you transfer the matching Pokémon from <em>Pokémon Legends: Z-A</em> through Pokémon HOME (see step-by-step details on our <a href="{BASE}codes/#home-bonuses">Codes &amp; HOME Bonuses</a> page).</p>

        <h2 id="top-megas">Top Reg M-D Mega Evolutions to Prioritize</h2>
        <p>If you are spending limited Victory Points or Teammate Tickets, start with <strong>Mega Raichu Y</strong> (No Guard Thunder/Focus Blast) or <strong>Mega Floette</strong> (Fairy Aura Light of Ruin)—both sit in S Tier on our <a href="{BASE}tier-list/">Regulation M-D Tier List</a> and anchor top squads on the <a href="{BASE}teams/">Best Reg M-D Teams</a> page. For weather teams, <strong>Mega Charizard Y</strong> (Drought), <strong>Mega Tyranitar</strong> (Sand Stream), and <strong>Mega Froslass</strong> (Snow Warning) remain top A-tier centerpieces.</p>

        <section id="faq">
          <h2>Mega Evolutions FAQ</h2>
          {faq_block(faqs)}
        </section>
      </article>
      <p class="back-top"><a href="#main">Back to top ↑</a></p>
    </div>
    """

    html = shell(
        title=f"Pokémon Champions Mega Evolutions: All {len(megas)} Megas & Abilities",
        desc=f"Searchable Pokémon Champions database of all {len(megas)} Mega Evolutions, 41 Legends: Z-A Mega Abilities, 8 brand-new Abilities, BSTs, and free HOME Mega Stones.",
        canonical_path=f"{BASE}mega-evolutions/",
        og_image="/assets/pokemon-champions/frames/mega-evolution-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="database",
        main_html=main_html,
        include_ads=True,
        include_tools_js=True,
        theme_v=versions["theme"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_teams(data, versions):
    meta = data["meta"]
    featured = [t for t in data["top_teams"] if t["featured"]]
    cores = data["top_cores"]
    new_items = data["reg_md"]["new_items"]

    featured_build_slugs = {"mega-raichu-y", "mega-floette", "mega-charizard-y"}
    loadout_cards = []
    for t in featured:
        slots = []
        for m in t["members"]:
            cls = "roster-slot is-mega" if m["is_mega"] else "roster-slot"
            slot_href = f"{BASE}{m['slug']}-build/" if m["slug"] in featured_build_slugs else f"{BASE}tier-list/?pokemon={escape(m['slug'], quote=True)}#pk-{escape(m['slug'], quote=True)}"
            slots.append(
                f'<a class="{cls}" href="{slot_href}"><img src="{escape(m["icon"], quote=True)}" width="48" height="48" loading="eager" alt="">'
                f'<span>{escape(m["name"])}</span></a>'
            )
        loadout_cards.append(
            f'<div class="loadout">'
            f'<div class="loadout-head"><h3>#{t["rank"]} {escape(t["archetype"])}</h3>'
            f'<div class="loadout-stats"><span class="badge badge-active">{t["win_rate"]:.1f}% WR</span>'
            f'<span class="badge badge-tier-A">{t["sample_teams"]} teams</span></div></div>'
            f'<div class="roster-six">{"".join(slots)}</div>'
            f'<p><strong>Default Leads:</strong> {escape(t["lead_pair"])}</p>'
            f'<p>{escape(t["strategy"])}</p>'
            f'<p><strong>Matchup Swap:</strong> {escape(t["swap_note"])}</p>'
            f'</div>'
        )

    core_rows = []
    for c in cores:
        pair_html = " + ".join(
            f'<span class="entity-cell"><img src="{escape(m["icon"], quote=True)}" width="32" height="32" loading="lazy" alt=""><span>{escape(m["name"])}</span></span>'
            for m in c["members"]
        )
        core_rows.append(
            f'<tr><td><strong>#{c["rank"]}</strong></td><td>{pair_html}</td>'
            f'<td><strong>{c["win_rate"]:.1f}%</strong></td><td>{c["play_rate"]:.1f}% ({c["sample_teams"]})</td>'
            f'<td>{escape(c["synergy"])}</td></tr>'
        )

    item_rows = "".join(
        f'<tr><td><strong>{escape(it["name"])}</strong></td><td>{escape(it["effect"])}</td></tr>'
        for it in new_items
    )

    faqs = [
        (
            "What is the #1 tournament team in Pokémon Champions Regulation M-D?",
            "The highest-ranked tournament roster in Reg M-D Week 3 combines Mega Charizard Y, Mega Metagross, Indeedee-F, Regidrago, Sneasler, and Whimsicott (57.5% win rate across 113 Limitless/Play! Pokémon entries), pairing Tailwind Regidrago pressure with Psychic Terrain protection.",
        ),
        (
            "Why do top Regulation M-D teams run two Mega Evolutions on one roster?",
            "Although the Omni Ring allows only one Mega Evolution per match, carrying two complementary Megas (such as Mega Charizard Y + Mega Metagross, or Mega Floette + Mega Raichu Y) lets you pick the winning weather or speed profile at Team Preview without locking yourself into bad matchups.",
        ),
        (
            "Which held items changed the meta most in Regulation M-D?",
            "Choice Band, Choice Specs, and Assault Vest returned for the first time in Regulation M-D alongside Flame Orb, Toxic Orb, Weakness Policy, Adrenaline Orb, and Mirror Herb. Choice Specs Gholdengo/Regidrago and Assault Vest Rillaboom/Heatran immediately became format staples.",
        ),
        (
            "How much VP does it take to build a full 6-Pokémon ranked team from scratch?",
            "Training full 66 Stat Points costs 132 VP per Pokémon, plus 100 VP per move change, 200 VP for Nature, and 400 VP for Ability. Use Training Tickets and Pokémon HOME imports whenever possible—each Ranked Battle win pays 300 VP.",
            f'<div class="faq-link-row"><a href="{BASE}vp-training/#vp-calc">Estimate exact team cost in the VP Calculator →</a></div>',
        ),
    ]

    main_html = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Best Pokémon Champions Teams (Regulation M-D)</h1>
        <p class="page-meta">
          <span class="meta-pill">Patch v{escape(meta['version'])} · Reg M-D</span>
          <span class="meta-pill crimson">Community Tournament Loadouts</span>
          <span>Megabonk.org · Updated {escape(meta['updated_human'])}</span>
        </p>
        <div class="quick-answer">
          <p><strong>Top Regulation M-D archetypes:</strong> Dual-Mega teams rule the current ladder. Start with <strong>#1 Sun/Psychic Offense</strong> (Mega Charizard Y + Mega Metagross + Regidrago) for immediate Tailwind burst, or <strong>#2 Terrain Balance</strong> (62.9% WR with Mega Floette + Mega Raichu Y + Incineroar + Rillaboom) for reliable Ranked climbing.</p>
        </div>
        <div class="loadouts-grid" aria-label="Top 6 Regulation M-D tournament team loadouts">
          {''.join(loadout_cards)}
        </div>
        <nav class="toc" aria-label="On this page">
          <span class="toc-label">Jump to:</span>
          <a href="#top-cores">Top 10 Winning Pairs</a>
          <a href="#new-items">8 New Reg M-D Held Items</a>
          <a href="#teambuilding">Doubles vs 3v3 Team Rules</a>
          <a href="#mistakes">Common Teambuilding Mistakes</a>
          <a href="#faq">FAQ</a>
        </nav>
      </div>

      <article class="prose">
        <h2 id="top-cores">Top 10 Tournament Pairs &amp; Synergy Cores</h2>
        <p>Building around a proven two-Pokémon core is the fastest way to climb without wasting Victory Points (source: Limitless VGC and Play! Pokémon Reg M-D results via {ext('https://champteams.gg/top-cores', 'ChampTeams.gg Top Cores')}):</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Rank</th><th>Core Pair</th><th>Win Rate</th><th>Share (Teams)</th><th>Why the Pair Works</th></tr></thead>
            <tbody>{''.join(core_rows)}</tbody>
          </table>
        </div>

        {fig("/assets/pokemon-champions/frames/team-preview-800.webp", "Pokémon Champions team selection preview screen displaying a 6-Pokémon party and bring-3/bring-4 lock-in", src_1280="/assets/pokemon-champions/frames/team-preview-1280.webp")}

        <h2 id="new-items">8 New Regulation M-D Held Items to Equip</h2>
        <p>Regulation M-D added eight major competitive items (duplicate held items remain banned under Ranked rules; see Serebii's full {ext('https://www.serebii.net/pokemonchampions/items.shtml', 'Held Items list')} for shop prices):</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Held Item</th><th>Battle Effect</th></tr></thead>
            <tbody>{item_rows}</tbody>
          </table>
        </div>

        <h2 id="teambuilding">Doubles (Bring 6, Pick 4) vs 3v3 Singles Teambuilding</h2>
        <ul>
          <li><strong>Lock in Speed Control first:</strong> Every Doubles squad needs at least one speed lever—Prankster Tailwind (Whimsicott), Electroweb (Regieleki), Trick Room (Farigiraf / Sinistcha), or Sand Rush (Excadrill).</li>
          <li><strong>Respect Fairy Aura &amp; Heatran:</strong> Because Mega Floette and Heatran sit in S Tier on our <a href="{BASE}tier-list/">Reg M-D Tier List</a>, pack at least one Ground/Water answer for Heatran and a Steel/Poison check for Mega Floette.</li>
          <li><strong>Adjust for 3v3 Singles:</strong> Drop Protect and Follow Me supports in favor of self-sufficient sweepers (Mega Floette, Kingambit, Dragapult, Sneasler, Dondozo) and check their exact <a href="{BASE}mega-evolutions/">Mega Abilities</a> before investing VP.</li>
        </ul>

        <h2 id="mistakes">Common Reg M-D Teambuilding Mistakes</h2>
        <ol>
          <li><strong>Spending 1,000 VP on permanent recruits before testing:</strong> Always use your daily free 7-day Trial Recruitment at Roster Ranch to verify team chemistry first.</li>
          <li><strong>Running zero Intimidate or Terrain disruption:</strong> Leaving Psychic Terrain unchecked lets Indeedee-F + Mega Metagross steamroll unprotected leads; Rillaboom or Incineroar fixes both problems.</li>
          <li><strong>Ignoring the 66 Stat Point cap:</strong> A 32/32/2 spread leaves zero defensive padding against Choice Specs spread moves—tune bulk with our <a href="{BASE}vp-training/#vp-calc">Stat Points &amp; VP Calculator</a>.</li>
        </ol>

        <section id="faq">
          <h2>Teams &amp; Builds FAQ</h2>
          {faq_block(faqs)}
        </section>
      </article>
      <p class="back-top"><a href="#main">Back to top ↑</a></p>
    </div>
    """

    html = shell(
        title="Best Pokémon Champions Teams (Reg M-D Top Cores & Items)",
        desc="Copy the 6 best Pokémon Champions Regulation M-D tournament teams, Top 10 winning pair cores, Doubles vs 3v3 Singles rules, and the 8 new Reg M-D held items.",
        canonical_path=f"{BASE}teams/",
        og_image="/assets/pokemon-champions/frames/team-preview-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="build",
        main_html=main_html,
        include_ads=True,
        include_tools_js=False,
        theme_v=versions["theme"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_codes(data, codes_raw, codes_state, versions):
    meta = data["meta"]
    active = codes_state["active"]
    expired = codes_state["expired"]
    active_n = len(active)

    if active:
        active_rows = "".join(
            f'<tr>'
            f'<td><span class="code-pill">{escape(c["code"])}</span>{" <span class=\"badge badge-new\">Needs re-check</span>" if c["needs_review"] else ""}</td>'
            f'<td><strong>{escape(c["reward"])}</strong><br><small>{escape(c["notes"])}</small></td>'
            f'<td>{escape(c["added"])} · Expires {escape(c["expires_at"])}</td>'
            f'<td><button type="button" class="copy-btn" data-copy="{escape(c["code"], quote=True)}">Copy</button></td>'
            f'</tr>'
            for c in active
        )
    else:
        active_rows = '<tr><td colspan="4"><strong>0 active shared serial codes</strong> as of ' + escape(codes_state["as_of"]) + '. Claim the ongoing Pokémon HOME deposit bonuses below while waiting for the next official tournament broadcast code.</td></tr>'

    exp_rows = "".join(
        f'<tr><td><span class="code-pill">{escape(c["code"])}</span></td>'
        f'<td>{escape(c["reward"])}</td>'
        f'<td>{escape(c["added"])} – {escape(c["expires_at"])}</td>'
        f'<td><span class="badge badge-expired">Expired</span></td></tr>'
        for c in expired
    )

    single_rows = "".join(
        f'<tr><td><strong>{escape(s["event"])}</strong></td><td>{escape(s["window"])}</td><td>{escape(s["reward"])}</td></tr>'
        for s in codes_raw.get("single_use_history", [])
    )

    resolved_home = resolve_home_bonuses(data["home_bonuses"], codes_state["as_of"])
    home_rows = "".join(
        f'<tr><td><strong>{escape(h["title"])}</strong></td>'
        f'<td><strong>{escape(h["reward"])}</strong></td>'
        f'<td>{escape(h["requirement"])}</td>'
        f'<td><span class="badge {"badge-active" if h["resolved_status"]=="active" else "badge-expired"}">{escape(h["display_window"])}</span></td></tr>'
        for h in resolved_home
    )

    faqs = [
        (
            "Are Pokémon Champions Mystery Gift codes region-locked?",
            "No. Shared Mystery Gift serial codes in Pokémon Champions are region-free—even when announced via a regional promotion (such as Blinkit in India or the Japanese Nintendo Newsletter), players worldwide can redeem them once per account before expiration.",
        ),
        (
            "Why does my Pokémon Champions code say invalid or not work?",
            "Mystery Gift codes exclude the letters I, O, and Z and expire strictly at the end of their promotional window. Double-check zero (0) vs O and one (1) vs I, ensure you finished the opening tutorial, and note that Pokémon Champions Junior (DE/BR) removes the Mystery Gift menu entirely.",
        ),
        (
            "Where do claimed Mystery Gift rewards appear after redeeming?",
            "After confirming a valid serial code under Submenu → Mystery Gifts, return to the main lobby screen and open your in-game Mailbox at the bottom bar to collect your Quick Coupons, Victory Points, Training Tickets, or gift Pokémon.",
        ),
        (
            "How do Quick Coupons work in Roster Ranch?",
            "Each Quick Coupon reduces the 22-hour Roster Ranch refresh timer by 1 hour. Redeeming 100 Quick Coupons gives you four full instant Roster Ranch refreshes plus 12 hours toward a fifth refresh.",
            f'<div class="faq-link-row"><a href="{BASE}vp-training/#roster-ranch">Read full Roster Ranch &amp; VP farming tips →</a></div>',
        ),
    ]

    viv_active = any("Vivillon" in h["title"] and h["resolved_status"] == "active" for h in resolved_home)
    home_summary_line = (
        "for 4 free Legends: Z-A Mega Stones and 666 VP."
        if viv_active
        else "for 4 ongoing free Legends: Z-A Mega Stones."
    )
    main_html = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Pokémon Champions Codes &amp; Mystery Gifts (December 2026)</h1>
        <p class="page-meta">
          <span class="meta-pill">{active_n} Active Code{"s" if active_n != 1 else ""}</span>
          <span class="meta-pill crimson">Region-Free</span>
          <span>Megabonk.org · Updated {escape(meta['updated_human'])} · Listed by developer / Serebii</span>
        </p>
        <div class="quick-answer">
          <p><strong>{active_n} active shared serial code{"s" if active_n != 1 else ""}</strong> for Nintendo Switch, iOS, and Android. Shared codes are region-free worldwide; also claim the ongoing <strong>Pokémon HOME deposit bonuses</strong> below {home_summary_line}</p>
        </div>
        <div class="table-wrap" id="active-codes">
          <table class="data-table">
            <thead><tr><th>Code</th><th>Reward</th><th>Window</th><th>Copy</th></tr></thead>
            <tbody>{active_rows}</tbody>
          </table>
        </div>
        <nav class="toc" aria-label="On this page">
          <span class="toc-label">Jump to:</span>
          <a href="#redeem">How to Redeem</a>
          <a href="#home-bonuses">Free HOME Deposit Bonuses</a>
          <a href="#expired">Expired &amp; Event Codes</a>
          <a href="#faq">FAQ</a>
        </nav>
      </div>

      <article class="prose">
        <h2 id="redeem">How to Redeem Mystery Gift Codes in Pokémon Champions</h2>
        <ol>
          <li>Finish the opening tutorial and recruit your initial battle team so the main lobby unlocks.</li>
          <li>On the main lobby screen (shown below), tap <strong>Submenu</strong> on the bottom-right bar (or press the <strong>-</strong> button on Nintendo Switch).</li>
          <li>Scroll down the Submenu list and select <strong>Mystery Gifts</strong>, then choose <strong>Get with Code/Password</strong>.</li>
          <li>Enter the code exactly (watch <code>0</code> vs <code>O</code> and <code>1</code> vs <code>I</code>) and press <strong>Confirm</strong>.</li>
          <li>Return to the main lobby and open your <strong>Mailbox</strong> to claim the reward into your inventory.</li>
        </ol>

        {fig("/assets/pokemon-champions/frames/main-menu-lobby-480.webp", "Pokémon Champions main lobby showing the Mailbox and Submenu icons on the bottom navigation bar")}

        <h2 id="home-bonuses">Active Pokémon HOME Free Deposit Bonuses (No Code Needed)</h2>
        <p>Linking Pokémon HOME unlocks high-value Mega Stones and VP without entering a serial code (see our <a href="{BASE}mega-evolutions/">Mega Evolutions database</a> for full stats on Mega Floette, Mega Greninja, Mega Delphox, and Mega Chesnaught):</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Bonus Event</th><th>Reward</th><th>How to Unlock</th><th>Status / Dates</th></tr></thead>
            <tbody>{home_rows}</tbody>
          </table>
        </div>

        <h2 id="expired">Expired Shared Codes &amp; Past Tournament Distributions</h2>
        <p>The following shared serial codes have passed their official redemption deadline. New shared codes are most often announced during major VGC livestreams and official {ext('https://champions.pokemon.com/en-us/', 'Pokémon Champions News')} posts, and tracked on {ext('https://www.serebii.net/pokemonchampions/serialcode.shtml', 'Serebii Serial Codes')}:</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Code</th><th>Past Reward</th><th>Active Window</th><th>Status</th></tr></thead>
            <tbody>{exp_rows}</tbody>
          </table>
        </div>

        <h3>Past Single-Use Serial Code &amp; Twitch Drop Events</h3>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Event</th><th>Window</th><th>Reward</th></tr></thead>
            <tbody>{single_rows}</tbody>
          </table>
        </div>

        <section id="faq">
          <h2>Mystery Gift Codes FAQ</h2>
          {faq_block(faqs)}
        </section>
      </article>
      <p class="back-top"><a href="#main">Back to top ↑</a></p>
    </div>
    """

    codes_desc = (
        f"Active Pokémon Champions Mystery Gift code ({active[0]['code']} for {active[0]['reward']}), free Pokémon HOME Mega Stones, redeem steps, and expired archive."
        if active
        else "Pokémon Champions Mystery Gift codes, free Pokémon HOME Mega Stones & deposit bonuses, exact redeem steps, and expired serial code archive."
    )
    html = shell(
        title="Pokémon Champions Codes & Active Mystery Gifts (Dec 2026)",
        desc=codes_desc,
        canonical_path=f"{BASE}codes/",
        og_image="/assets/pokemon-champions/frames/main-menu-lobby-480.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="codes",
        main_html=main_html,
        include_ads=True,
        include_tools_js=True,
        theme_v=versions["theme"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_vp_training(data, as_of_str, versions):
    meta = data["meta"]
    vp = data["vp_rules"]
    resolved_home = resolve_home_bonuses(data["home_bonuses"], as_of_str)
    viv_active = any("Vivillon" in h["title"] and h["resolved_status"] == "active" for h in resolved_home)
    home_step_txt = (
        "free Legends: Z-A Mega Stones + Vivillon 666 VP from HOME."
        if viv_active
        else "free Legends: Z-A Mega Stones from HOME."
    )

    ranked_rows = "".join(
        f'<tr><td><strong>{escape(r["tier"])}</strong></td><td><strong>{r["win_vp"]} VP</strong> / win</td><td>{escape(r["rank_up_reward"])}</td></tr>'
        for r in vp["ranked_tiers"]
    )
    plat_rows = "".join(
        f'<tr><td><strong>{escape(p["platform"])}</strong></td><td>{escape(p["price"])}</td><td>{escape(p["online_sub"])}</td><td>{escape(p["crossplay"])}</td><td>{escape(p["notes"])}</td></tr>'
        for p in vp["platforms"]
    )

    faqs = [
        (
            "What is the maximum Stat Points cap in Pokémon Champions?",
            "Each individual stat caps at 32 Stat Points, and every Pokémon has a combined maximum of 66 Stat Points across all six stats—allowing one extra Level 50 stat point compared to the traditional 510 EV system.",
        ),
        (
            "How much VP does it cost to fully customize a Pokémon?",
            "Customizing Stat Points costs 2 VP per point (132 VP for a full 66-point spread), changing a move costs 100 VP per slot, changing Nature costs 200 VP, and changing Ability costs 400 VP. Using a Training Ticket waives the VP fee.",
        ),
        (
            "What is the fastest way to farm Victory Points (VP) in Pokémon Champions?",
            "Every Ranked Battle win grants 300 VP, and first-time rank-ups into Great Ball, Ultra Ball, and Master Ball tiers pay 1,000 VP plus extra storage slots each. Pair daily/weekly missions and Battle Pass tiers with Ranked wins, and save VP by importing pre-trained Pokémon via Pokémon HOME or redeeming Training Tickets.",
        ),
        (
            "Should I buy the Nintendo Switch Starter Pack?",
            "If you plan to build multiple Regulation rosters without relying on Pokémon HOME, the Switch Starter Pack saves substantial grind by expanding Box storage from 30 to 80 slots and bundling 50 Training Tickets plus 30 Teammate Tickets. Check your regional Nintendo eShop for current local pricing.",
        ),
    ]

    main_html = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Pokémon Champions VP Farming, Stat Points (32/66) &amp; Beginner Guide</h1>
        <p class="page-meta">
          <span class="meta-pill">Patch v{escape(meta['version'])}</span>
          <span class="meta-pill crimson">32 Single / 66 Total Cap</span>
          <span>Megabonk.org · Updated {escape(meta['updated_human'])}</span>
        </p>
        <div class="quick-answer">
          <p><strong>First 30 minutes checklist (do these 6 steps first):</strong></p>
          <ol style="margin:6px 0 0;padding-left:20px;">
            <li>Finish the tutorial and link your Nintendo Account + Pokémon HOME before spending VP.</li>
            <li>Redeem active <a href="{BASE}codes/">Mystery Gift codes</a> and claim {home_step_txt}</li>
            <li>Use your daily free <strong>7-day Trial Recruitment</strong> at Roster Ranch before paying 1,000 VP for a permanent recruit.</li>
            <li>Build around one S/A-tier pair from our <a href="{BASE}teams/">Best Reg M-D Teams</a> instead of training six unrelated Pokémon.</li>
            <li>Spend <strong>Training Tickets</strong> on expensive Ability (400 VP) + 4-move (400 VP) overhauls rather than cheap stat tweaks.</li>
            <li>Push Ranked Battles to Great Ball and Ultra Ball tiers for quick 1,000 VP milestones and free box expansion slots.</li>
          </ol>
        </div>
        <nav class="toc" aria-label="On this page">
          <span class="toc-label">Jump to:</span>
          <a href="#vp-calc">Stat Points &amp; VP Calculator</a>
          <a href="#vp-farming">Ranked VP &amp; Training Costs</a>
          <a href="#roster-ranch">Roster Ranch &amp; Tickets</a>
          <a href="#platforms">Platforms, NSO &amp; Starter Pack</a>
          <a href="#faq">FAQ</a>
        </nav>
      </div>

      <article class="prose">
        <h2 id="vp-calc">Interactive Stat Points (32/66) &amp; VP Cost Calculator</h2>
        <p>Every Pokémon in <em>Pokémon Champions</em> calculates stats as if all six IVs are 31. Adjust Stat Points (0–32 per stat, max 66 total) or load a competitive preset to see Level 50 EV equivalents, total Training VP, and Ranked wins required:</p>

        <div class="calc-panel" id="vp-calc-panel" role="region" aria-label="Stat Points and VP cost calculator">
          <div id="vp-calc-app">
            <div class="filter-actions" style="margin-bottom:12px;">
              <button type="button" class="filter-reset" data-preset="2,32,0,0,0,32">Fast Physical (32 Atk / 32 Spe / 2 HP)</button>
              <button type="button" class="filter-reset" data-preset="2,0,0,32,0,32">Fast Special (32 SpA / 32 Spe / 2 HP)</button>
              <button type="button" class="filter-reset" data-preset="32,0,18,0,16,0">Bulky Pivot (32 HP / 18 Def / 16 SpD)</button>
              <button type="button" class="filter-reset" data-preset="0,0,0,0,0,0">Clear</button>
            </div>
            <div class="calc-grid">
              <div class="calc-stat"><label for="sp-hp"><span>HP</span><span>Max 32</span></label><input id="sp-hp" type="number" min="0" max="32" value="2"><div id="sp-hp-ev" class="ev-hint">Lv.50 EV equiv: 12 EV</div></div>
              <div class="calc-stat"><label for="sp-atk"><span>Attack</span><span>Max 32</span></label><input id="sp-atk" type="number" min="0" max="32" value="32"><div id="sp-atk-ev" class="ev-hint">Lv.50 EV equiv: 252 EV</div></div>
              <div class="calc-stat"><label for="sp-def"><span>Defense</span><span>Max 32</span></label><input id="sp-def" type="number" min="0" max="32" value="0"><div id="sp-def-ev" class="ev-hint">Lv.50 EV equiv: 0 EV</div></div>
              <div class="calc-stat"><label for="sp-spa"><span>Sp. Atk</span><span>Max 32</span></label><input id="sp-spa" type="number" min="0" max="32" value="0"><div id="sp-spa-ev" class="ev-hint">Lv.50 EV equiv: 0 EV</div></div>
              <div class="calc-stat"><label for="sp-spd"><span>Sp. Def</span><span>Max 32</span></label><input id="sp-spd" type="number" min="0" max="32" value="0"><div id="sp-spd-ev" class="ev-hint">Lv.50 EV equiv: 0 EV</div></div>
              <div class="calc-stat"><label for="sp-spe"><span>Speed</span><span>Max 32</span></label><input id="sp-spe" type="number" min="0" max="32" value="32"><div id="sp-spe-ev" class="ev-hint">Lv.50 EV equiv: 252 EV</div></div>
            </div>
            <div class="calc-extras">
              <div class="filter-field">
                <label for="vp-moves">Move Changes (100 VP ea)</label>
                <select id="vp-moves">
                  <option value="0">0 Moves (0 VP)</option>
                  <option value="1">1 Move (100 VP)</option>
                  <option value="2">2 Moves (200 VP)</option>
                  <option value="3">3 Moves (300 VP)</option>
                  <option value="4" selected>4 Moves (400 VP)</option>
                </select>
              </div>
              <div class="filter-field">
                <label for="vp-nature">Nature (200 VP)</label>
                <label style="display:flex;align-items:center;gap:8px;min-height:44px;font-weight:700;text-transform:none;"><input id="vp-nature" type="checkbox" checked style="width:20px;height:20px;"> Change Nature</label>
              </div>
              <div class="filter-field">
                <label for="vp-ability">Ability (400 VP)</label>
                <label style="display:flex;align-items:center;gap:8px;min-height:44px;font-weight:700;text-transform:none;"><input id="vp-ability" type="checkbox" style="width:20px;height:20px;"> Change Ability</label>
              </div>
              <div class="filter-field">
                <label for="vp-recruit">Permanent Recruit</label>
                <label style="display:flex;align-items:center;gap:8px;min-height:44px;font-weight:700;text-transform:none;"><input id="vp-recruit" type="checkbox" style="width:20px;height:20px;"> +1,000 VP</label>
              </div>
            </div>
            <div class="calc-summary" aria-live="polite">
              <div class="calc-kpi"><strong id="kpi-pts">66 / 66</strong><span>Total Stat Points</span></div>
              <div class="calc-kpi"><strong id="kpi-train">732 VP</strong><span>Training VP Cost</span></div>
              <div class="calc-kpi"><strong id="kpi-total">732 VP</strong><span>Total VP (with Recruit)</span></div>
              <div class="calc-kpi"><strong id="kpi-wins">3 Wins</strong><span>Ranked Wins (300 VP/win)</span></div>
            </div>
            <div id="calc-warn" class="calc-warn" role="alert"></div>
          </div>
        </div>

        {fig("/assets/pokemon-champions/frames/training-stats-800.webp", "Pokémon Champions Training overview showing Gardevoir with 66/66 Stat Points, Moves, Ability, Nature, and Commence Training VP total", src_1280="/assets/pokemon-champions/frames/training-stats-1280.webp")}

        {fig("/assets/pokemon-champions/frames/stat-gauge-800.webp", "Pokémon Champions Stat Points gauge slider illustrating the 32 single-stat cap and 66 total Stat Points limit", src_1280="/assets/pokemon-champions/frames/stat-gauge-1280.webp")}

        <h2 id="vp-farming">Ranked Battle Tiers, Training Fees &amp; VP Farming</h2>
        <p>Every Ranked Battle win awards <strong>300 VP</strong> regardless of tier, and hitting Great Ball, Ultra Ball, and Master Ball for the first time grants <strong>1,000 VP</strong> plus permanent storage box expansions (verified on {ext('https://www.serebii.net/pokemonchampions/training.shtml', 'Serebii Training')}):</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Ranked Tier</th><th>Win Payout</th><th>First-Time Rank-Up Reward</th></tr></thead>
            <tbody>{ranked_rows}</tbody>
          </table>
        </div>
        <ul>
          <li><strong>Best VP-saving shortcut:</strong> Importing an already EV-trained Pokémon from <em>Pokémon Scarlet/Violet</em> or <em>Legends: Z-A</em> through Pokémon HOME automatically converts its EVs into Stat Points (usually 65–66 points), skipping both the 1,000 VP recruit fee and the 132 VP stat cost.</li>
          <li><strong>Mission &amp; Battle Pass stacking:</strong> Complete daily and weekly battle missions while grinding Season M-9 Battle Pass tiers (running through 6 Jan 2027) for steady passive VP and ticket drops.</li>
        </ul>

        <h2 id="roster-ranch">Roster Ranch Recruiting &amp; Ticket Strategy</h2>
        <p>Kitt's Roster Ranch refreshes every <strong>22 hours</strong>, offering Pokémon with two maxed stats, a random Nature/Ability/moveset, and a chance for Marks or Shiny colors. Each <strong>Quick Coupon / Quick Ticket</strong> shaves 1 hour off the refresh timer (22 tickets = full instant refresh). You can run <strong>one free 7-day Trial Recruitment per day</strong> (cannot edit stats or moves) or pay <strong>1,000 VP / 1 Teammate Ticket</strong> for permanent editable ownership. Type Affinity Tickets increase the odds of that type appearing on your next lineup refresh without guaranteeing a specific species.</p>

        {fig("/assets/pokemon-champions/frames/roster-ranch-800.webp", "Pokémon Champions Roster Ranch dialog comparing 0 VP 7-day Trial Recruitment against 1,000 VP Permanent Recruitment", src_1280="/assets/pokemon-champions/frames/roster-ranch-1280.webp")}

        <h2 id="platforms">Platforms, Crossplay, NSO &amp; Starter Pack</h2>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Platform</th><th>Price</th><th>Online Subscription</th><th>Crossplay Status</th><th>Key Notes</th></tr></thead>
            <tbody>{plat_rows}</tbody>
          </table>
        </div>
        <p>Check the {ext('https://champions.pokemon.com/en-us/', 'official Pokémon Champions site')} for regional store links. Once your first team is trained, jump into our <a href="{BASE}tier-list/">Regulation M-D Tier List</a> to counter the most common ladder leads.</p>

        <section id="faq">
          <h2>VP &amp; Training FAQ</h2>
          {faq_block(faqs)}
        </section>
      </article>
      <p class="back-top"><a href="#main">Back to top ↑</a></p>
    </div>
    """

    html = shell(
        title="Pokémon Champions VP Farming & Stat Points (32/66) Guide",
        desc="Interactive Pokémon Champions 32/66 Stat Points & VP calculator, Ranked VP farming table, Roster Ranch ticket tips, and Switch/Mobile Starter Pack guide.",
        canonical_path=f"{BASE}vp-training/",
        og_image="/assets/pokemon-champions/frames/training-stats-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="beginner",
        main_html=main_html,
        include_ads=True,
        include_tools_js=True,
        theme_v=versions["theme"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_mega_entity_page(data, mega_slug, versions):
    """Single-entity Reg M-D Mega Build Guide derived 100% from data/pokemon-champions-data.json."""
    meta = data["meta"]
    tl_item = next((p for p in data["tier_list"] if p["slug"] == mega_slug), data["tier_list"][0])
    mg_item = next((m for m in data["megas"] if m["slug"] == mega_slug), data["megas"][0])
    st = mg_item["stats"] if len(mg_item.get("stats") or []) == 6 else [0, 0, 0, 0, 0, 0]
    vp = data["vp_rules"]

    matching_teams = [t for t in data["top_teams"] if any(m["slug"] == mega_slug for m in t["members"])]
    matching_cores = [c for c in data["top_cores"] if any(m["slug"] == mega_slug for m in c["members"])]
    featured_build_slugs = {"mega-raichu-y", "mega-floette", "mega-charizard-y"}

    team_cards = []
    for t in matching_teams[:4]:
        slots = []
        for m in t["members"]:
            cls = "roster-slot is-mega" if m["is_mega"] else "roster-slot"
            href = (
                f"{BASE}{m['slug']}-build/"
                if m["slug"] in featured_build_slugs
                else f"{BASE}tier-list/?pokemon={escape(m['slug'], quote=True)}#pk-{escape(m['slug'], quote=True)}"
            )
            slots.append(
                f'<a class="{cls}" href="{href}"><img src="{escape(m["icon"], quote=True)}" width="48" height="48" loading="lazy" alt="">'
                f'<span>{escape(m["name"])}</span></a>'
            )
        team_cards.append(
            f'<div class="loadout">'
            f'<div class="loadout-head"><h3>#{t["rank"]} {escape(t["archetype"])}</h3>'
            f'<div class="loadout-stats"><span class="badge badge-active">{t["win_rate"]:.1f}% WR</span>'
            f'<span class="badge badge-tier-A">{t["sample_teams"]} teams</span></div></div>'
            f'<div class="roster-six">{"".join(slots)}</div>'
            f'<p><strong>Default Leads:</strong> {escape(t["lead_pair"])}</p>'
            f'<p>{escape(t["strategy"])}</p>'
            f'<p><strong>Matchup Swap:</strong> {escape(t["swap_note"])}</p>'
            f'</div>'
        )

    core_rows = []
    for c in matching_cores:
        pair_html = " + ".join(
            f'<span class="entity-cell"><img src="{escape(m["icon"], quote=True)}" width="32" height="32" loading="lazy" alt=""><span>{escape(m["name"])}</span></span>'
            for m in c["members"]
        )
        core_rows.append(
            f'<tr><td><strong>#{c["rank"]}</strong></td><td>{pair_html}</td>'
            f'<td><strong>{c["win_rate"]:.1f}%</strong></td><td>{c["play_rate"]:.1f}% ({c["sample_teams"]})</td>'
            f'<td>{escape(c["synergy"])}</td></tr>'
        )

    peer_megas = [p for p in data["tier_list"] if p.get("is_mega") and p["slug"] != mega_slug][:6]
    peer_rows = []
    for p in peer_megas:
        p_mg = next((m for m in data["megas"] if m["slug"] == p["slug"]), None)
        ab = p_mg["ability"] if p_mg else "—"
        bst = p_mg["bst"] if p_mg else "—"
        p_href = (
            f"{BASE}{p['slug']}-build/"
            if p["slug"] in featured_build_slugs
            else f"{BASE}mega-evolutions/?mega={escape(p['slug'], quote=True)}#mega-{escape(p['slug'], quote=True)}"
        )
        peer_rows.append(
            f'<tr><td><a class="entity-cell" href="{p_href}"><img src="{escape(p["icon"], quote=True)}" width="36" height="36" loading="lazy" alt=""><span>{escape(p["name"])}</span></a></td>'
            f'<td><span class="badge badge-tier-{escape(p["tier"], quote=True)}">{escape(p["tier"])} (#{p["rank"]})</span></td>'
            f'<td>{type_pills(p["types"])}</td><td><strong>{bst}</strong></td><td>{escape(ab)}</td><td>{escape(p["role"])}</td></tr>'
        )

    best_wr_team = max(matching_teams, key=lambda x: float(x["win_rate"])) if matching_teams else data["top_teams"][0]
    faqs = [
        (
            f"What tier is {mg_item['name']} in Pokémon Champions Regulation M-D?",
            f"{mg_item['name']} ranks #{tl_item['rank']} overall ({tl_item['tier']} Tier, {tl_item['score']:.1f} score) as a {tl_item['role']} in Regulation M-D (v{meta['version']}). {tl_item['reason']}",
        ),
        (
            f"What are {mg_item['name']}'s exact stats and Mega Ability?",
            f"{mg_item['name']} has {mg_item['bst']} BST (HP {st[0]} / Atk {st[1]} / Def {st[2]} / SpA {st[3]} / SpD {st[4]} / Spe {st[5]}) with the {mg_item['ability']} Ability.",
        ),
        (
            f"How do you unlock {mg_item['name']}'s Mega Stone in Pokémon Champions?",
            f"{mg_item['obtain_note']}. Trigger Mega Evolution once per match via the Omni Ring while holding the matching Mega Stone.",
        ),
        (
            f"How much VP does it take to train {mg_item['name']} to 66 Stat Points?",
            f"Maxing {vp['stat_point_cap_total']} Stat Points (capped at {vp['stat_point_cap_single']} per stat) costs {vp['stat_point_cap_total'] * vp['cost_per_stat_point']} VP at {vp['cost_per_stat_point']} VP per point, plus {vp['cost_nature']} VP to change Nature and {vp['cost_move']} VP per move swap.",
        ),
    ]

    cores_section = ""
    if core_rows:
        cores_section = f"""
        <h2 id="best-partners">Top Tournament Partner Cores ({len(core_rows)} Verified Pairs)</h2>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Rank</th><th>Partner Core</th><th>Win Rate</th><th>Share (Teams)</th><th>Why It Wins</th></tr></thead>
            <tbody>{''.join(core_rows)}</tbody>
          </table>
        </div>
        """

    main_html = f"""
    <div class="wrap">
      <div class="guide-head">
        <div class="entity-cell" style="margin-bottom:8px;">
          <img src="{escape(mg_item['icon'], quote=True)}" width="64" height="64" loading="eager" alt="{escape(mg_item['name'], quote=True)} icon">
          <div>
            <h1 style="margin:0;">{escape(mg_item['name'])} Build Guide (Reg M-D)</h1>
            <p class="page-meta" style="margin:6px 0 0;">
              <span class="meta-pill">Patch v{escape(meta['version'])} · Reg M-D</span>
              <span class="meta-pill crimson">Tier {escape(tl_item['tier'])} · Rank #{tl_item['rank']} ({tl_item['score']:.1f})</span>
              <span>Megabonk.org · Updated {escape(meta['updated_human'])}</span>
            </p>
          </div>
        </div>
        <div class="quick-answer">
          <p><strong>{escape(mg_item['name'])}</strong> ({type_pills(mg_item['types'])}) sits at <strong>Rank #{tl_item['rank']} ({escape(tl_item['tier'])} Tier)</strong> with <strong>{mg_item['bst']} BST</strong> and <strong>{escape(mg_item['ability'])}</strong>. {escape(tl_item['reason'])} Appears on <strong>{len(matching_teams)}</strong> ranked tournament rosters (led by <strong>#{best_wr_team['rank']} {escape(best_wr_team['archetype'])}</strong> at <strong>{best_wr_team['win_rate']:.1f}% WR</strong>).</p>
          <div class="pc-hero-actions" style="display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;">
            <a class="btn-primary" href="{BASE}tier-list/?pokemon={escape(mega_slug, quote=True)}#pk-{escape(mega_slug, quote=True)}">Inspect in Reg M-D Tier List</a>
            <a class="btn-secondary" href="{BASE}mega-evolutions/?mega={escape(mega_slug, quote=True)}#mega-{escape(mega_slug, quote=True)}">Open in 87-Mega Database</a>
            <a class="btn-secondary" href="{BASE}vp-training/#vp-calc">Plan 32/66 Stat Points &amp; VP</a>
          </div>
        </div>
        <nav class="toc" aria-label="On this page">
          <span class="toc-label">Jump to:</span>
          <a href="#stats-ability">Stats &amp; Mega Stone</a>
          <a href="#tournament-teams">Top Tournament Teams ({len(matching_teams)})</a>
          {"<a href=\"#best-partners\">Best Partner Cores</a>" if core_rows else ""}
          <a href="#training-plan">32/66 Stat Points &amp; Singles Role</a>
          <a href="#mega-compare">Compare Top Reg M-D Megas</a>
          <a href="#faq">FAQ</a>
        </nav>
      </div>

      <article class="prose">
        <h2 id="stats-ability">{escape(mg_item['name'])} Base Stats, Ability &amp; Unlock Path</h2>
        {fig("/assets/pokemon-champions/frames/mega-evolution-800.webp", f"Pokémon Champions Omni Ring Mega Evolution showcase featuring {mg_item['name']} and Regulation M-D forms", eager=True, src_1280="/assets/pokemon-champions/frames/mega-evolution-1280.webp")}
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Types</th><th>Mega Ability</th><th>BST</th><th>HP</th><th>Atk</th><th>Def</th><th>SpA</th><th>SpD</th><th>Spe</th></tr></thead>
            <tbody>
              <tr>
                <td>{type_pills(mg_item['types'])}</td>
                <td><strong>{escape(mg_item['ability'])}</strong></td>
                <td><strong>{mg_item['bst']}</strong></td>
                <td>{st[0]}</td><td>{st[1]}</td><td>{st[2]}</td><td>{st[3]}</td><td>{st[4]}</td><td>{st[5]}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <ul>
          <li><strong>Mega Stone Unlock:</strong> {escape(mg_item['obtain_note'])} ({escape(mg_item['batch'])}).</li>
          <li><strong>Doubles Role ({escape(tl_item['role'])}):</strong> {escape(tl_item['reason'])}</li>
          <li><strong>3v3 Singles Role:</strong> {escape(tl_item.get('singles_note') or tl_item['reason'])}</li>
        </ul>

        <h2 id="tournament-teams">Best {escape(mg_item['name'])} Teams in Regulation M-D ({len(matching_teams)} Proven Rosters)</h2>
        <p>Every 6-Pokémon team below is taken from verified Regulation M-D tournament rosters on our <a href="{BASE}teams/">Best Reg M-D Teams hub</a>. Click any teammate to jump straight to their Tier List breakdown or Mega Build guide:</p>
        <div class="loadouts-grid" aria-label="{escape(mg_item['name'], quote=True)} tournament team loadouts">
          {''.join(team_cards)}
        </div>
        {fig("/assets/pokemon-champions/frames/team-preview-800.webp", f"Pokémon Champions Team Preview screen for selecting a Bring-4 or Bring-3 lead pair around {mg_item['name']}", src_1280="/assets/pokemon-champions/frames/team-preview-1280.webp")}

        {cores_section}

        <h2 id="training-plan">32/66 Stat Points Training &amp; Dual-Mega Pairing</h2>
        <ul>
          <li><strong>Stat Point Budget ({vp['stat_point_cap_single']}/{vp['stat_point_cap_total']}):</strong> Offensive special Megas typically invest <strong>{vp['stat_point_cap_single']} SpA / {vp['stat_point_cap_single']} Spe / 2 HP</strong> (or shave 4–6 Speed points into HP/Def to survive Choice Specs spread moves). Calculate exact VP cost ({vp['stat_point_cap_total'] * vp['cost_per_stat_point']} VP for 66 points) in our <a href="{BASE}vp-training/#vp-calc">VP &amp; Stat Points Calculator</a>.</li>
          <li><strong>Dual-Mega Flexibility:</strong> Because the Omni Ring allows only one Mega Evolution per match, pair {escape(mg_item['name'])} with a second complementary Mega on your 6-slot team—check our <a href="{BASE}mega-raichu-y-build/">Mega Raichu Y</a>, <a href="{BASE}mega-floette-build/">Mega Floette</a>, and <a href="{BASE}mega-charizard-y-build/">Mega Charizard Y</a> guides to compare complementary weather and terrain leads.</li>
          <li><strong>Zero-Waste Testing:</strong> Use your free 7-day Trial Recruitment at Roster Ranch before paying {vp['cost_permanent_recruit']:,} VP for permanent recruitment.</li>
        </ul>

        <h2 id="mega-compare">Compare {escape(mg_item['name'])} vs Other Top Reg M-D Megas</h2>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Mega Pokémon</th><th>Reg M-D Tier</th><th>Types</th><th>BST</th><th>Ability</th><th>Role</th></tr></thead>
            <tbody>{''.join(peer_rows)}</tbody>
          </table>
        </div>

        <section id="faq">
          <h2>{escape(mg_item['name'])} FAQ</h2>
          {faq_block(faqs)}
        </section>
      </article>
      <p class="back-top"><a href="#main">Back to top ↑</a></p>
    </div>
    """

    html = shell(
        title=f"{mg_item['name']} Build Guide (Reg M-D): Stats, Teams & Counters",
        desc=f"Complete Pokémon Champions v{meta['version']} {mg_item['name']} guide: {mg_item['bst']} BST stats, {mg_item['ability']} ability, {len(matching_teams)} Reg M-D tournament teams, and 32/66 VP training.",
        canonical_path=f"{BASE}{mega_slug}-build/",
        og_image="/assets/pokemon-champions/frames/mega-evolution-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="build",
        main_html=main_html,
        include_ads=True,
        include_tools_js=False,
        theme_v=versions["theme"],
        tools_v=versions["tools"],
    )
    return html, [f[0] for f in faqs]


def build_trust_and_404(data, email, versions):
    meta = data["meta"]
    about_main = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>About This Pokémon Champions Guide</h1>
        <p class="page-meta"><span>Megabonk.org · Independent Fan Reference · Updated {escape(meta['updated_human'])}</span></p>
      </div>
      <article class="prose">
        <h2>Independent Fan Project</h2>
        <p>This Pokémon Champions section is maintained by Megabonk.org as an unofficial competitive reference. It is not affiliated with, endorsed by, or sponsored by The Pokémon Works, The Pokémon Company, Nintendo, Creatures, or GAME FREAK. All Pokémon names, game imagery, and trademarks belong to their respective owners.</p>
        <h2>Data Sources &amp; Version Scope</h2>
        <p>Current guides reflect <strong>Version {escape(meta['version'])}</strong> and <strong>{escape(meta['regulation'])}</strong> ({escape(meta['regulation_window'])}, {escape(meta['season'])}). Game mechanics, Stat Points rules, 87 Mega Evolutions, 8 new Mega Abilities, patch notes, Mystery Gift serial codes, and Pokémon HOME deposit bonuses are cross-checked against official Pokémon Champions notices, Serebii, and Bulbapedia. Community tier rankings and tournament team loadouts synthesize Limitless VGC and Play! Pokémon event results compiled on ChampTeams.gg (4,040 teams across 125 events as of 23 Dec 2026). Gameplay figures are drawn from official captures and public footage rather than hands-on competitive ladder testing.</p>
        <h2>Coverage &amp; Corrections</h2>
        <p>The section covers the <a href="{BASE}tier-list/">Regulation M-D Tier List</a>, <a href="{BASE}mega-evolutions/">All 87 Mega Evolutions &amp; Abilities</a>, <a href="{BASE}teams/">Best Reg M-D Teams &amp; Cores</a>, <a href="{BASE}codes/">Mystery Gift Codes &amp; HOME Bonuses</a>, and <a href="{BASE}vp-training/">VP Farming &amp; Stat Points Calculator</a>. To report an expired code, patch change, or data error, visit our <a href="{BASE}contact/">Contact page</a>.</p>
      </article>
    </div>
    """

    contact_main = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Contact &amp; Corrections for Pokémon Champions Guides</h1>
        <p class="page-meta"><span>Megabonk.org · Updated {escape(meta['updated_human'])}</span></p>
      </div>
      <article class="prose">
        <h2>Editorial Corrections &amp; Updates</h2>
        <p>Email our editorial team at <strong><a href="mailto:{escape(email, quote=True)}">{escape(email)}</a></strong> to flag expired Mystery Gift serial codes, new Regulation Set M-E / Season M-10 announcements, Mega Ability changes, or calculator edge cases.</p>
        <h2>Helpful Information to Include</h2>
        <ul>
          <li>The page URL under <code>https://megabonk.org/pokemon-champions/</code></li>
          <li>The Pokémon, Mega Evolution, code, or VP rule that changed</li>
          <li>Your software version (currently v{escape(meta['version'])}) and official patch or tournament reference</li>
        </ul>
        <h2>Game Account &amp; Technical Support</h2>
        <p>Megabonk.org cannot recover Nintendo Accounts, Pokémon HOME transfers, Starter Pack purchases, or in-game bans. For official technical support, contact The Pokémon Company directly through the {ext('https://champions.pokemon.com/en-us/', 'official Pokémon Champions website')}.</p>
      </article>
    </div>
    """

    e404_main = f"""
    <div class="wrap">
      <div class="guide-head">
        <h1>Page Not Found — Pokémon Champions Guide</h1>
        <p class="page-meta"><span>HTTP 404 · Megabonk.org Pokémon Champions Section</span></p>
        <div class="quick-answer">
          <p>The Pokémon Champions guide URL you requested does not exist or has moved. Choose one of the live Regulation M-D resources below to continue.</p>
        </div>
      </div>
      <section aria-label="Popular Pokémon Champions destinations">
        <h2>Live Pokémon Champions Guides</h2>
        <div class="pc-hero-actions" style="display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;">
          <a class="btn-primary" href="{BASE}">Pokémon Champions Home</a>
          <a class="btn-secondary" href="{BASE}tier-list/">Reg M-D Tier List</a>
          <a class="btn-secondary" href="{BASE}mega-evolutions/">All 87 Mega Evolutions</a>
          <a class="btn-secondary" href="{BASE}teams/">Best Reg M-D Teams</a>
          <a class="btn-secondary" href="{BASE}codes/">Active Codes</a>
        </div>
      </section>
    </div>
    """

    about_html = shell(
        title="About This Pokémon Champions Guide — Megabonk.org",
        desc="Editorial scope, official & tournament data sources, version coverage, and non-affiliation notice for Megabonk.org's Pokémon Champions wiki.",
        canonical_path=f"{BASE}about/",
        og_image="/assets/pokemon-champions/promo/hero-arena-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="other",
        main_html=about_main,
        include_ads=False,
        theme_v=versions["theme"],
    )
    contact_html = shell(
        title="Contact & Corrections — Pokémon Champions Guide",
        desc="How to report expired Pokémon Champions Mystery Gift codes, Regulation updates, or stat corrections to Megabonk.org.",
        canonical_path=f"{BASE}contact/",
        og_image="/assets/pokemon-champions/promo/hero-arena-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="other",
        main_html=contact_main,
        include_ads=False,
        theme_v=versions["theme"],
    )
    e404_html = shell(
        title="Page Not Found — Pokémon Champions Guide",
        desc="The requested Pokémon Champions guide page could not be found on Megabonk.org.",
        canonical_path=f"{BASE}404",
        og_image="/assets/pokemon-champions/promo/hero-arena-800.webp",
        body_class="guide-layout pokemon-champions-theme pokemon-champions-guide",
        data_format="other",
        main_html=e404_main,
        include_ads=False,
        noindex=True,
        theme_v=versions["theme"],
    )
    return about_html, contact_html, e404_html


def patch_privacy(updated_human):
    p = ROOT / "privacy-policy.html"
    raw = p.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    txt = raw.decode("utf-8")
    block = (
        f'<h2 id="pokemon-champions">Pokémon Champions tools and local filters</h2>'
        f'<p>Updated {escape(updated_human)}. The Pokémon Champions Reg M-D roster lookup, 86-Pokémon tier filter, '
        f'87-Mega Evolutions database filter, Mystery Gift code copy buttons, and 32/66 Stat Points &amp; VP calculator '
        f'run locally in your browser in memory only. Optional URL parameters such as ?pokemon=, ?tier=, ?type=, ?filter=, '
        f'?batch=, or ?mega= pre-select local table rows without storing personal data, writing browser storage, or connecting '
        f'to Nintendo, Pokémon HOME, or Pokémon Champions accounts. Ordinary Pokémon Champions guide pages inherit '
        f"Megabonk.org's site-wide NitroPay advertising (Site 2373), Google Analytics, and Umami analytics services described above; "
        f'section About, Contact, and 404 pages carry no advertising. External links to champions.pokemon.com, serebii.net, and '
        f'champteams.gg open third-party sites governed by their own privacy policies.</p>'
    )
    pattern = re.compile(r'<h2 id="pokemon-champions">.*?</h2><p>.*?</p>', re.S)
    if pattern.search(txt):
        new_txt = pattern.sub(lambda _: block, txt, count=1)
    else:
        assert "</body>" in txt, "privacy-policy.html missing </body>"
        new_txt = txt.replace("</body>", block + "\n</body>", 1)
    new_bytes = new_txt.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        p.write_bytes(new_bytes)


def sync_integrations_tools_script(tools_v):
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    target_src = f"/assets/pokemon-champions/tools.js?v={tools_v}"
    entry = {
        "id": "pokemon-champions-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-26 PC-EXEC pure client-side Reg M-D lookup, tier/Mega table filters, Mystery Gift clipboard fallback, and 32/66 Stat Points VP calculator (zero storage, zero network).",
        "include": [
            "pokemon-champions/index.html",
            "pokemon-champions/tier-list/index.html",
            "pokemon-champions/mega-evolutions/index.html",
            "pokemon-champions/codes/index.html",
            "pokemon-champions/vp-training/index.html",
        ],
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {"src": target_src},
                "boolean_attrs": ["defer"],
                "location": "body",
                "count": 1,
            }
        ],
    }
    arr = cfg.get("integrations", [])
    replaced = False
    for idx, item in enumerate(arr):
        if item.get("id") == "pokemon-champions-tools":
            arr[idx] = entry
            replaced = True
            break
    if not replaced:
        arr.append(entry)
    cur_ref = str(cfg.get("change_reference", ""))
    if cur_ref[:10] < "2026-12-26":
        cfg["change_reference"] = "2026-12-26 PC-EXEC"
    out_bytes = (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if out_bytes != raw:
        cfg_path.write_bytes(out_bytes)


def sync_discovery_registries(data):
    meta = data["meta"]
    gs_path = ROOT / "data/game-sections.json"
    raw_gs = gs_path.read_bytes()
    eol_gs = "\r\n" if b"\r\n" in raw_gs else "\n"
    sections = json.loads(raw_gs.decode("utf-8"))
    entry = {
        "id": "pokemon-champions",
        "name": "Pokémon Champions",
        "url": "/pokemon-champions/",
        "image": "/assets/game-discovery/pokemon-champions",
        "alt": "Pokémon Champions stadium arena battle featuring Charizard, Gardevoir, Pikachu, and Lucario",
        "summary": f"v{meta['version']} Reg M-D wiki: {len(data['tier_list'])}-Pokémon tier list, all {len(data['megas'])} Mega Evolutions & 8 new Abilities, top teams, codes, and 32/66 VP calculator.",
        "credit": "Official key art © Pokémon / Nintendo / Creatures / GAME FREAK.",
        "action": "Reg M-D wiki",
        "sizes": [320, 480],
        "width": 800,
        "height": 420,
        "source": "https://champions.pokemon.com/en-us/",
        "host": "champions.pokemon.com · official site",
        "original_image": "/assets/pokemon-champions/promo/hero-arena-800.webp",
    }
    found = False
    for idx, s in enumerate(sections):
        if s.get("id") == "pokemon-champions":
            sections[idx] = entry
            found = True
            break
    if not found:
        sections.append(entry)
    new_gs = (json.dumps(sections, ensure_ascii=False, indent=2) + "\n").replace("\n", eol_gs).encode("utf-8")
    if new_gs != raw_gs:
        gs_path.write_bytes(new_gs)

    grp_path = ROOT / "data/games-index-groups.json"
    raw_grp = grp_path.read_bytes()
    eol_grp = "\r\n" if b"\r\n" in raw_grp else "\n"
    groups = json.loads(raw_grp.decode("utf-8"))
    for g in groups.get("groups", []):
        if g.get("id") == "pokemon":
            if "pokemon-champions" not in g["ids"]:
                if "pokelike" in g["ids"]:
                    g["ids"].insert(g["ids"].index("pokelike"), "pokemon-champions")
                else:
                    g["ids"].append("pokemon-champions")
            break
    new_grp = (json.dumps(groups, ensure_ascii=False, indent=2) + "\n").replace("\n", eol_grp).encode("utf-8")
    if new_grp != raw_grp:
        grp_path.write_bytes(new_grp)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates as seo_candidates, edit as seo_edit

    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))
    for rel, qs in faq_map.items():
        fp = ROOT / rel
        html = fp.read_text(encoding="utf-8")
        cands = list(seo_candidates(html))
        valid_qs = [q for q in qs if q in cands]
        seo["pages"][rel] = {
            "questions": valid_qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_champions.py (2026-12-26)."
                if valid_qs
                else "No FAQPage schema applied on this page (2026-12-26)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)

    for rel in sorted(faq_map.keys()):
        fp = ROOT / rel
        cur = fp.read_text(encoding="utf-8")
        nxt = seo_edit(fp, cur)
        if nxt != cur:
            fp.write_text(nxt, encoding="utf-8", newline="\n")

    pl = ROOT / "pages_list.txt"
    raw_pl = pl.read_bytes()
    pl_eol = b"\r\n" if b"\r\n" in raw_pl else b"\n"
    pl_text = raw_pl.decode("utf-8")
    want_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}mega-evolutions/",
        f"{SITE}{BASE}teams/",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}vp-training/",
        f"{SITE}{BASE}mega-raichu-y-build/",
        f"{SITE}{BASE}mega-floette-build/",
        f"{SITE}{BASE}mega-charizard-y-build/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol
        pl.write_bytes(raw_pl + add_bytes)


def render_all(data, codes_raw, as_of_str, email, versions):
    codes_state = resolve_codes(codes_raw, as_of_str)
    home_html, home_qs = build_home(data, codes_state, versions)
    tl_html, tl_qs = build_tier_list(data, versions)
    mg_html, mg_qs = build_mega_evolutions(data, versions)
    tm_html, tm_qs = build_teams(data, versions)
    cd_html, cd_qs = build_codes(data, codes_raw, codes_state, versions)
    vp_html, vp_qs = build_vp_training(data, as_of_str, versions)
    mry_html, mry_qs = build_mega_entity_page(data, "mega-raichu-y", versions)
    mfl_html, mfl_qs = build_mega_entity_page(data, "mega-floette", versions)
    mcy_html, mcy_qs = build_mega_entity_page(data, "mega-charizard-y", versions)
    ab_html, ct_html, e404_html = build_trust_and_404(data, email, versions)
    return [
        ("pokemon-champions/index.html", home_html, home_qs),
        ("pokemon-champions/tier-list/index.html", tl_html, tl_qs),
        ("pokemon-champions/mega-evolutions/index.html", mg_html, mg_qs),
        ("pokemon-champions/teams/index.html", tm_html, tm_qs),
        ("pokemon-champions/codes/index.html", cd_html, cd_qs),
        ("pokemon-champions/vp-training/index.html", vp_html, vp_qs),
        ("pokemon-champions/mega-raichu-y-build/index.html", mry_html, mry_qs),
        ("pokemon-champions/mega-floette-build/index.html", mfl_html, mfl_qs),
        ("pokemon-champions/mega-charizard-y-build/index.html", mcy_html, mcy_qs),
        ("pokemon-champions/about/index.html", ab_html, []),
        ("pokemon-champions/contact/index.html", ct_html, []),
        ("pokemon-champions/404.html", e404_html, []),
    ]


def run_self_test():
    data = load_data()
    codes_raw = load_codes_raw()
    email = load_contact_email()
    versions = {
        "theme": asset_hash("/assets/pokemon-champions/theme.css"),
        "hub": asset_hash("/assets/pokemon-champions/hub.css"),
        "tools": asset_hash("/assets/pokemon-champions/tools.js"),
    }

    # 1. Dual-clock code & HOME bonus states: pre-launch, release day, active, review_by overdue, post-expiry (0 active)
    st_pre = resolve_codes(codes_raw, "2026-04-07")
    assert len(st_pre["active"]) == 0 and len(st_pre["expired"]) == 0, "Pre-launch date must not show future codes"
    st_launch = resolve_codes(codes_raw, "2026-04-08")
    assert [c["code"] for c in st_launch["active"]] == ["CHAMP10N"], "2026-04-08 should show CHAMP10N only"
    st_hist = resolve_codes(codes_raw, "2026-11-15")
    assert any(c["code"] == "LA1CTRA1N1NG27" for c in st_hist["active"]), "Historical date should keep LA1CTRA1N1NG27 active"
    st_exp = resolve_codes(codes_raw, "2027-01-05")
    assert len(st_exp["active"]) == 0 and len(st_exp["expired"]) == len(codes_raw["codes"]), "Post-2026-12-31 must archive all codes to expired"
    hb_feb = resolve_home_bonuses(data["home_bonuses"], "2027-02-01")
    viv_feb = [h for h in hb_feb if "Vivillon" in h["title"]][0]
    assert viv_feb["resolved_status"] == "expired", "Vivillon HOME bonus must expire after 2027-01-31"

    # 2. Rendered 0-active HTML must reflect 0 active codes cleanly without contradicting metadata
    out_zero = dict((r, h) for r, h, _ in render_all(data, codes_raw, "2027-01-05", email, versions))
    assert "0 active shared serial codes" in out_zero["pokemon-champions/codes/index.html"], "0-active state missing fallback message"
    assert "10M1NTRNR for 100" not in out_zero["pokemon-champions/codes/index.html"], "0-active meta description still advertised expired code"
    assert "As of 2027-01-05, no shared serial code is active" in out_zero["pokemon-champions/index.html"], "Hub FAQ date must reflect as_of"
    assert "0 Active" in out_zero["pokemon-champions/index.html"], "Hub card must dynamically reflect 0 active codes"

    # 2b. Post-Vivillon expiry (2027-02-01) must drop Vivillon 666 VP active prompts everywhere
    out_feb = dict((r, h) for r, h, _ in render_all(data, codes_raw, "2027-02-01", email, versions))
    assert "and 666 VP" not in out_feb["pokemon-champions/codes/index.html"], "Codes intro must drop expired 666 VP prompt after 2027-01-31"
    assert "Vivillon 666 VP" not in out_feb["pokemon-champions/vp-training/index.html"], "VP checklist must drop expired Vivillon 666 VP prompt after 2027-01-31"
    assert "Vivillon VP" not in out_feb["pokemon-champions/index.html"], "Hub card must drop expired Vivillon VP prompt after 2027-01-31"

    # 3. Minus-1 & field mutation assertions
    m_data = copy.deepcopy(data)
    m_data["meta"]["version"] = "9.9.9"
    m_data["tier_list"].pop()
    m_data["megas"].pop()
    out_mut = dict((r, h) for r, h, _ in render_all(m_data, codes_raw, codes_raw["updated"], email, versions))
    assert "9.9.9" in out_mut["pokemon-champions/index.html"]
    assert f"({len(m_data['tier_list'])} Pokémon)" in out_mut["pokemon-champions/index.html"]
    assert f"All {len(m_data['megas'])} Megas" in out_mut["pokemon-champions/mega-evolutions/index.html"]
    assert f"({len(m_data['megas'])} Total)" in out_mut["pokemon-champions/mega-evolutions/index.html"]
    assert "1.3.0" not in out_mut["pokemon-champions/about/index.html"], "Hardcoded version leaked into About page"

    # 4. Canonical & no-ad checks on trust & 404
    base_out = dict((r, h) for r, h, _ in render_all(data, codes_raw, codes_raw["updated"], email, versions))
    for trust_rel in ("pokemon-champions/about/index.html", "pokemon-champions/contact/index.html", "pokemon-champions/404.html"):
        assert "nitropay" not in base_out[trust_rel].lower(), f"Ad script leaked into {trust_rel}"
    assert 'href="https://megabonk.org/pokemon-champions/404"' in base_out["pokemon-champions/404.html"], "404 canonical must omit .html"
    assert 'content="noindex, follow"' in base_out["pokemon-champions/404.html"], "404 must be noindex, follow"
    print("SELF_TEST_PASS: dual-clock (hist/current/0-active), minus-1, version mutation, zero-ad trust/404 verified.")


def build(as_of_str):
    data = load_data()
    codes_raw = load_codes_raw()
    email = load_contact_email()
    versions = {
        "theme": asset_hash("/assets/pokemon-champions/theme.css"),
        "hub": asset_hash("/assets/pokemon-champions/hub.css"),
        "tools": asset_hash("/assets/pokemon-champions/tools.js"),
    }

    outputs = render_all(data, codes_raw, as_of_str, email, versions)
    faq_map = {rel: qs for rel, _, qs in outputs}

    # Pre-sync game-seo.json before write_html so FAQ candidates never drift
    from game_seo import candidates as seo_candidates

    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    seo_eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))
    for rel, html, qs in outputs:
        cands = list(seo_candidates(html))
        valid_qs = [q for q in qs if q in cands]
        seo["pages"][rel] = {
            "questions": valid_qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_champions.py (2026-12-26)."
                if valid_qs
                else "No FAQPage schema applied on this page (2026-12-26)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo_bytes = (json.dumps(seo, ensure_ascii=False, indent=2) + "\n").replace("\n", seo_eol).encode("utf-8")
    if new_seo_bytes != raw_seo:
        seo_file.write_bytes(new_seo_bytes)

    for rel, html, _ in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    patch_privacy(data["meta"]["updated_human"])
    sync_integrations_tools_script(versions["tools"])
    sync_discovery_registries(data)

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "pokemon-champions"],
        check=True,
    )

    # Sync scoped 404 nav & footer from manifest
    import register_page as rp
    m = rp.load(ROOT, "pokemon-champions")
    f404 = ROOT / "pokemon-champions/404.html"
    t404 = f404.read_text(encoding="utf-8")
    t404 = re.sub(
        r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)',
        lambda x: x[1] + rp.nav_html(m, "") + x[2],
        t404,
        flags=re.S,
    )
    t404 = re.sub(r"<footer\b[^>]*>.*?</footer>", rp.footer_html(m), t404, flags=re.S)
    f404.write_text(clean_html(t404), encoding="utf-8", newline="\n")

    register_seo_and_pages_list(faq_map)
    print(f"Built {len(outputs)} Pokémon Champions pages (as_of={as_of_str}) and synced registries.")


def main():
    ap = argparse.ArgumentParser(description="Build Pokémon Champions guides on Megabonk.org.")
    ap.add_argument("--as-of", help="Evaluate code expiration as of YYYY-MM-DD (UTC).")
    ap.add_argument("--as-of-updated", action="store_true", help="Evaluate code expiration using codes JSON updated date (CI idempotent mode).")
    ap.add_argument("--self-test", action="store_true", help="Run mutation and dual-clock self-tests without writing pages.")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return

    codes_raw = load_codes_raw()
    if args.as_of:
        as_of_str = args.as_of
    elif args.as_of_updated:
        as_of_str = codes_raw["updated"]
    else:
        as_of_str = datetime.now(timezone.utc).date().isoformat()
    build(as_of_str)


if __name__ == "__main__":
    main()
