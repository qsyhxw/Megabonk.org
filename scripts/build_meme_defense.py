"""Build the Meme Defense game hub, 5 core guides, 3 single-entity builds, endgame boss guide, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Game & meta data: data/meme-defense-data.json
- Page manifest: data/meme-defense-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
Zero third-party dependencies (stdlib only for clean CI).
"""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/meme-defense/"
SITE = "https://megabonk.org"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def asset_hash(rel_path):
    fp = ROOT / rel_path
    if not fp.is_file():
        raise FileNotFoundError(f"Missing referenced static asset: {fp}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def img_dims(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.is_file():
        raise FileNotFoundError(f"Missing referenced image asset: {fp}")
    head = fp.read_bytes()[:32]
    if len(head) >= 24 and head[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", head[16:24])
    if len(head) >= 30 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        chunk = head[12:16]
        if chunk == b"VP8X":
            w = 1 + int.from_bytes(head[24:27], "little")
            h = 1 + int.from_bytes(head[27:30], "little")
            return w, h
        if chunk == b"VP8L":
            bits = int.from_bytes(head[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if chunk == b"VP8 ":
            w = struct.unpack("<H", head[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", head[28:30])[0] & 0x3FFF
            return w, h
    raise ValueError(f"Unsupported image header: {fp}")


def safe_json_ld(obj):
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def parse_iso_dt(value):
    if not value:
        return None
    s = value.strip()
    if len(s) == 10:
        return datetime.fromisoformat(s + "T23:59:59+00:00")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def filter_active_codes(codes_meta, as_of_dt):
    active = []
    review_overdue = False
    meta_rb = parse_iso_dt(codes_meta.get("review_by"))
    if meta_rb and as_of_dt > meta_rb:
        review_overdue = True
    for item in codes_meta.get("active_codes", []):
        added_dt = parse_iso_dt(item.get("added"))
        if added_dt:
            added_start = added_dt.replace(hour=0, minute=0, second=0)
            if as_of_dt < added_start:
                continue
        exp_dt = parse_iso_dt(item.get("expires_at"))
        if exp_dt and as_of_dt > exp_dt:
            continue
        rb_dt = parse_iso_dt(item.get("review_by"))
        if rb_dt and as_of_dt > rb_dt:
            review_overdue = True
        active.append(item)
    return active, review_overdue


def sum_code_rewards(active_codes):
    gems = sum(int(c.get("gems", 0)) for c in active_codes)
    shards = sum(int(c.get("trait_shards", 0)) for c in active_codes)
    return gems, shards


def load_data():
    return json.loads((ROOT / "data/meme-defense-data.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def fig(rel_path, alt, eager=False):
    w, h = img_dims(rel_path)
    ld = "eager" if eager else "lazy"
    return (
        f'<figure class="shot">'
        f'<img src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">'
        f'</figure>'
    )


def icon_img(rel_path, cls="unit-thumb"):
    w, h = img_dims(rel_path)
    return f'<img class="{cls}" src="{escape(rel_path, quote=True)}" width="{w}" height="{h}" alt="" loading="lazy">'


def faq_block(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="md-section"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def clean_trailing_ws(html):
    lines = [line.rstrip(" \t") for line in html.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def make_shell(hashes):
    theme_href = f'/assets/meme-defense/theme.css?v={hashes["theme"]}'
    hub_href = f'/assets/meme-defense/hub.css?v={hashes["hub"]}'
    tools_src = f'/assets/meme-defense/tools.js?v={hashes["tools"]}'

    def render(
        *,
        title,
        desc,
        canonical,
        body_cls,
        data_format,
        content,
        og_image="/assets/meme-defense/promo/hero-keyart.webp",
        is_hub=False,
        include_tools=False,
        include_ads=True,
        noindex=False,
        extra_ld=None,
    ):
        robots = '<meta name="robots" content="noindex, follow">' if noindex else ""
        hub_css = f'\n  <link rel="stylesheet" href="{hub_href}">' if is_hub else ""
        tools_tag = f'\n  <script defer src="{tools_src}"></script>' if include_tools else ""
        ad_tag = f"\n  {AD}" if include_ads else ""
        og_abs = f"{SITE}{og_image}" if og_image.startswith("/") else og_image
        ld_tags = ""
        if extra_ld:
            for item in extra_ld:
                ld_tags += f'\n  <script type="application/ld+json">{safe_json_ld(item)}</script>'
        main_cls = "md-hub-main" if is_hub else "md-main"
        return clean_trailing_ws(
            f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(desc, quote=True)}">
  {robots}
  <link rel="canonical" href="{escape(canonical, quote=True)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(desc, quote=True)}">
  <meta property="og:url" content="{escape(canonical, quote=True)}">
  <meta property="og:image" content="{escape(og_abs, quote=True)}">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="stylesheet" href="/assets/guide-article-layout.css">
  <link rel="stylesheet" href="{theme_href}">{hub_css}{tools_tag}{ad_tag}{ld_tags}
</head>
<body class="guide-layout meme-defense-theme {body_cls}" data-format="{data_format}">
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{BASE}">
        <img src="/assets/meme-defense/logo.svg" width="36" height="36" alt="">
        <span class="brand-text">
          <span class="brand-name">Meme Defense</span>
          <span class="brand-sub">Guides &amp; Database</span>
        </span>
      </a>
      <nav class="desktop-nav" aria-label="Meme Defense navigation"></nav>
      <details class="mobile-menu">
        <summary>Menu</summary>
        <nav class="mobile-links" aria-label="Meme Defense mobile navigation"></nav>
      </details>
    </div>
  </header>
  <main id="main" class="{main_cls}">
{content}
  </main>
  <footer class="site-footer" data-reg></footer>
</body>
</html>"""
        )

    return render


def build_home(data, active_codes, shell):
    snap = data["api_snapshot"]
    gems_sum, shards_sum = sum_code_rewards(active_codes)
    if active_codes:
        pills = "".join(
            f'<span class="hero-code-pill"><code>{escape(c["code"])}</code> {escape(c["reward_text"])}</span>'
            for c in active_codes
        )
        codes_head = f'{len(active_codes)} Tracked Codes · {gems_sum:,} Gems &amp; {shards_sum} Trait Shards (Jan 2 tracker divergence — test in fresh server)'
    else:
        pills = '<span class="hero-code-pill">No active milestone codes listed right now — check back after the next patch.</span>'
        codes_head = "0 Active Codes Currently Listed"

    hero_w, hero_h = img_dims("/assets/meme-defense/promo/hero-keyart.webp")

    task_cards = [
        (True, "/meme-defense/codes/", "Redeem First", "Active Codes & Rewards",
         f"Copy {len(active_codes)} tracked milestone codes ({gems_sum:,} Gems + {shards_sum} Trait Shards), check Level 15 locks & Jan 2 status, and skip 7 expired launch codes.",
         "/assets/meme-defense/icons/nav-wiki-codes.webp"),
        (True, "/meme-defense/tier-list/", "Meta Rankings", "Best Units Tier List",
         f"Role-split S+ to B rankings across {len(data['units'])} verified DPS, Farm (Mr. B.E.S.T. #1), and Support units (Dancing Girl Lv 25) with 5 build guides.",
         "/assets/meme-defense/icons/unit-gowjo.webp"),
        (False, "/meme-defense/units-evolutions/", "Database", "Units, Evolutions & Secrets",
         f"Search {len(data['units'])} verified units with ?tier=/?role=/?rarity= filters, Witch & 67 Kid evos, Butcher 50K, plus CaseOh and Raga drop routes.",
         "/assets/meme-defense/icons/nav-units.webp"),
        (False, "/meme-defense/meme-rift-and-raids/", "Endgame & Bosses", "Rift, Raids & Tournaments",
         "Floor 10 Flowery, Meme Rift bans, JJK Raid 1% Raga & 50/wk Shards, Jupiter 2011 13K Gems, and Weekly/Monthly Tournaments.",
         "/assets/meme-defense/icons/nav-areas.webp"),
        (False, "/meme-defense/traits-farming/?preset=overnight-vip#time-chamber", "49 Traits + AFK", "Traits & Time Chamber Calc",
         "All 8 Mythical & 6 core Legendary traits (Meme God 0.1%, Midas, Origin, Knight, Ether), Trait Pity (3,000/1,500), and 6-preset AFK calc.",
         "/assets/meme-defense/icons/item-trait-shard.webp"),
        (False, "/meme-defense/beginners-guide/", "First 30 Min", "Beginner's Guide & Starters",
         "Starter DPS math (Round Haruto 42 vs Variety/Baldy 37), Day 1–7 Sandbox plan, Mr. B.E.S.T. economy, 30% sell trap, and official Macro.",
         "/assets/meme-defense/icons/nav-play.webp"),
        (True, "/meme-defense/stats-and-stat-cubes/", "Interactive Calc", "Stat Grades (67–F) & DPS Calc",
         "Calculate real Damage/SPA DPS across all 16 Stat Grades from 67 (0.15%, +20–22% DMG) down to F, plus Stat Cubes, Worthiness, Filter & Bazaar Transfer.",
         "/assets/meme-defense/icons/item-stat-cube.webp"),
        (True, "/meme-defense/summon-rates-and-teams/", "Pity + 5 Lineups", "Summon Rates, Pity & Best Teams",
         "Simulate 50 vs 45 VIP Gem pulls & duplicate Gold returns, Choose Mythical 12h CD, 5 role-balanced squads, and Bay Butcher 50K/100K kill farming.",
         "/assets/meme-defense/icons/nav-summon.webp"),
    ]
    cards_html = ""
    for featured, href, kicker, h3, desc, ic in task_cards:
        iw, ih = img_dims(ic)
        fcls = " is-featured" if featured else ""
        cards_html += (
            f'<a class="task-card{fcls}" href="{href}">'
            f'<span class="task-icon-box"><img src="{ic}" width="{iw}" height="{ih}" alt="" loading="eager"></span>'
            f'<span class="task-card-body"><span class="task-kicker">{escape(kicker)}</span>'
            f'<h3>{escape(h3)}</h3><p>{escape(desc)}</p></span></a>'
        )

    build_spots = [
        ("/meme-defense/units/raga-adapted/", "/assets/meme-defense/icons/unit-raga.webp", "S+ Secret · ¥41,400 Max",
         "Raga (Adapted) Build", "Cursed Beach Act 3 (1% Normal / 2% Hard, 300 pity), Adapted Wheel evo, General's Will +120% & Tournament True DMG."),
        ("/meme-defense/units/gowjo-limitless/", "/assets/meme-defense/icons/unit-gowjo.webp", "S+ Universal · Six Eyes",
         "Gowjo (Limitless) Build", "Universal pull + Raid Shop Six Eyes evo, Blue/Red & Domain freeze, 10-Charge x5 Hollow Nuke squad."),
        ("/meme-defense/units/toju-awakened/", "/assets/meme-defense/icons/unit-toju.webp", "S+ Carry · 3-Weapon Swap",
         "Toju (Awakened) Build", "Inverted Spear (True DMG, 34.4 Range), Playful Cloud, Soul Split <=15% execute, ~¥84/kill & Up3 ¥10,550 stop."),
        ("/meme-defense/units/67-kid/", "/assets/meme-defense/icons/unit-67kid.webp", "S Mythical · #1 First Evo",
         "67 Kid (Evo) Build", "White Earth (5% Mastery) evo, Up3 ¥8,100 pause, avoid Up6 DPS dip (774→706), ¥13,534 Up6–7 jump & 250% Shatter."),
        ("/meme-defense/units/caseoh-supermassive/", "/assets/meme-defense/icons/nav-summon.webp", "S Secret · ¥51,700 Max",
         "CaseOh & Jupiter 2011", "Base CaseOh (2% + separate pity) + Takeout (5%) evo, +25% Jupiter bonus, 13K quest Gems & 100 Devour stacks."),
        ("/meme-defense/meme-rift-and-raids/", "/assets/meme-defense/icons/nav-areas.webp", "Endgame & Tournaments",
         "Rift, Raids & Tournaments", "Weekly 20-min damage brackets, Monthly wave board, Meme Rift bans, Floor 10 Flowery & 50/wk Raid Shop Shards."),
    ]
    builds_spot_html = ""
    for href, ic, meta, h3, summary in build_spots:
        iw, ih = img_dims(ic)
        builds_spot_html += (
            f'<a class="build-spot-card" href="{href}">'
            f'<div class="build-spot-head"><img src="{ic}" width="{iw}" height="{ih}" alt="" loading="lazy">'
            f'<div><div class="build-spot-meta">{escape(meta)}</div><h3>{escape(h3)}</h3></div></div>'
            f'<p>{escape(summary)}</p>'
            f'<span class="build-spot-cta">Open deep guide &rarr;</span>'
            f'</a>'
        )

    meta_picks = [u for u in data["units"] if u["tier"] == "S+"][:4]
    meta_html = ""
    for u in meta_picks:
        if u.get("build_url"):
            links_html = (
                f'<div class="meta-unit-links">'
                f'<a href="{escape(u["build_url"])}">Full Build Guide &rarr;</a>'
                f'<a href="/meme-defense/units-evolutions/?unit={escape(u["slug"])}#unit-{escape(u["slug"])}">DB row</a>'
                f'</div>'
            )
        elif u["role"] == "Farm":
            links_html = (
                f'<div class="meta-unit-links">'
                f'<a href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farm Units &rarr;</a>'
                f'<a href="/meme-defense/units-evolutions/?unit={escape(u["slug"])}#unit-{escape(u["slug"])}">DB row</a>'
                f'</div>'
            )
        else:
            links_html = (
                f'<div class="meta-unit-links">'
                f'<a href="/meme-defense/units-evolutions/?unit={escape(u["slug"])}#unit-{escape(u["slug"])}">Inspect drop &amp; stats &rarr;</a>'
                f'<a href="/meme-defense/units-evolutions/?q=True#units-table">True DMG</a>'
                f'</div>'
            )
        meta_html += (
            f'<article class="meta-unit-card">'
            f'<div class="meta-top"><span class="badge {u["tier_class"]}">{escape(u["tier"])} · {escape(u["role"])}</span>'
            f'<span class="badge {u["rarity_class"]}">{escape(u["rarity"])}</span></div>'
            f'<h3>{escape(u["name"])}</h3><p>{escape(u["summary"])}</p>'
            f'{links_html}'
            f'</article>'
        )

    updates_dynamic = list(data["latest_updates"])
    if not active_codes:
        updates_dynamic[2] = {
            "date": data["updated"],
            "title": "Code Tracker Status Updated (0 Active Codes Listed)",
            "href": "/meme-defense/codes/",
            "summary": "No active milestone codes are currently confirmed for this build; early launch codes remain archived on the Codes page.",
        }

    updates_html = "".join(
        f'<article class="update-item"><div class="update-date">{escape(it["date"])}</div>'
        f'<a href="{it["href"]}">{escape(it["title"])}</a><p>{escape(it["summary"])}</p></article>'
        for it in updates_dynamic
    )

    lv15_codes = [c["code"] for c in active_codes if "15" in c.get("requirement", "")]
    if lv15_codes:
        code_faq_ans = (
            f"You must join the official Wunderkind Studio Roblox group first, and milestone codes like {' and '.join(lv15_codes)} "
            "also require Account Level 15. Early launch codes such as RELEASE and MORETRAITS had rotated out by December 28, 2026."
        )
    else:
        code_faq_ans = (
            "You must join the official Wunderkind Studio Roblox group first, and milestone codes often require Account Level 15. "
            "Early launch codes such as RELEASE and MORETRAITS had rotated out by December 28, 2026."
        )

    faq_items = [
        ("Is Meme Defense free to play on Roblox?",
         "Yes. Meme Defense by Wunderkind Studio is free on Roblox for PC, Mobile, and Console, with optional passes such as VIP (299 Robux) and Early Access (499 Robux)."),
        ("When did Meme Defense release on Roblox?",
         f"Meme Defense opened publicly during its {data['release_window']} after early access, and received its latest client hotfix on January 1, 2027."),
        ("How many units are in the Meme Defense Unit Index?",
         "The in-game Unit Index currently tracks 32 collectible units across 5 rarity tiers (7 Rare, 5 Epic, 7 Legendary, 9 Mythical, and 4 Secret), with 34 total units including evolutions advertised at launch."),
        ("Why are some Meme Defense codes not working?",
         code_faq_ans),
        ("Which unit is the best money farm in Meme Defense?",
         "Mr. B.E.S.T. is the #1 cash farm unit. He costs 550 Yen to place, scales to 3,500 Yen per wave per maxed copy (7,000 Yen/wave combined with 2 placed), and triggers bonus Yen quests every three waves."),
        ("How does AFK farming work in Meme Defense?",
         "Use the Time Chamber room for drops every 3 minutes (Gems, Stat Cubes, Trait Shards, Shiny Dexter, and Cool Kid), or enable official in-game Auto Play, Auto Upgrade (F Unit Manager), and Macro replay on cleared stages."),
    ]

    content = f"""    <section class="md-hero">
      <div class="md-hero-inner">
        <div class="md-hero-copy">
          <div class="hero-kicker-row">
            <span class="hero-pill hero-pill-main">Unofficial Guide</span>
            <span class="hero-pill hero-pill-meta">Roblox Tower Defense</span>
            <span class="hero-pill hero-pill-meta">{escape(data["patch_label"])}</span>
          </div>
          <h1>Meme Defense Guide &amp; Wiki</h1>
          <p class="md-hero-sub">Up-to-date milestone codes, 23-unit tier list, 5 single-entity builds (Raga, Gowjo, Toju, 67 Kid &amp; CaseOh), 14 core Mythical &amp; Legendary traits (49-trait system), 16-grade Stat DPS calculator, Summon pity &amp; team templates, and Tournament/Raid guides.</p>
          <div class="hero-status-strip">
            <span>Platform: <strong>Roblox (PC / Mobile / Console)</strong></span>
            <span>Visits: <strong>{escape(snap["visits_short"])}</strong></span>
            <span>Updated: <strong>{escape(data["updated_display"])}</strong></span>
          </div>
          <div class="hero-codes-strip">
            <div class="hero-codes-head">
              <h2>{codes_head}</h2>
              <a href="/meme-defense/codes/">Copy codes &amp; redeem steps &rarr;</a>
            </div>
            <div class="hero-code-list">{pills}</div>
          </div>
          <div class="hero-cta-row">
            <a class="btn-primary" href="/meme-defense/stats-and-stat-cubes/">Stat Grade DPS Calc</a>
            <a class="btn-secondary" href="/meme-defense/traits-farming/#traits-table">49 Traits &amp; Pity</a>
            <a class="btn-secondary" href="/meme-defense/summon-rates-and-teams/">Summon &amp; Teams</a>
            <a class="btn-secondary" href="{escape(data["roblox_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
        </div>
        <div class="hero-art-card">
          <img src="/assets/meme-defense/promo/hero-keyart.webp" width="{hero_w}" height="{hero_h}" loading="eager" alt="Meme Defense official Roblox key art showing Gowjo, Homelander, and Pop King in combat">
          <div class="hero-art-bar">
            <div><strong>{snap["playing"]:,}</strong><span>Live Players (Jan 2)</span></div>
            <div><strong>{snap["index_total"]}</strong><span>Index Units</span></div>
            <div><strong>{snap["approval_pct"]}</strong><span>Roblox Approval</span></div>
          </div>
        </div>
      </div>
    </section>

    <div class="hub-wrap">
      <section class="md-section" aria-labelledby="hub-tasks-title">
        <h2 id="hub-tasks-title">Start Here: Core Meme Defense Tools &amp; Guides</h2>
        <div class="hub-board" data-hub-entries>{cards_html}</div>
      </section>

      <section class="md-section" aria-labelledby="hub-builds-title">
        <h2 id="hub-builds-title">Featured Single-Entity Builds &amp; Endgame Boss Guides</h2>
        <div class="builds-showcase-grid">{builds_spot_html}</div>
        <div class="preset-strip" aria-label="Quick tool deep links">
          <span class="preset-strip-label">Direct Tool Presets:</span>
          <a class="preset-link" href="/meme-defense/stats-and-stat-cubes/?preset=raga-max#stat-calc">Raga SSS+Meme God DPS</a>
          <a class="preset-link" href="/meme-defense/traits-farming/?cat=Attack&amp;trarity=Mythical#traits-table">Mythical Attack Traits</a>
          <a class="preset-link" href="/meme-defense/summon-rates-and-teams/?spreset=jupiter-13k#summon-calc">13K Gems Summon Calc</a>
          <a class="preset-link" href="/meme-defense/units-evolutions/?tier=S%2B#units-table">Filter S+ Meta</a>
          <a class="preset-link" href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">8h VIP AFK Calc</a>
          <a class="preset-link" href="/meme-defense/traits-farming/?preset=dexter-hunt#time-chamber">24h Shiny Butcher Odds</a>
        </div>
      </section>

      <section class="md-section" aria-labelledby="hub-meta-title">
        <h2 id="hub-meta-title">Current S+ Meta Anchors</h2>
        <div class="meta-preview-grid">{meta_html}</div>
      </section>

      <section class="md-section" aria-labelledby="hub-updates-title">
        <h2 id="hub-updates-title">Latest Guide Updates</h2>
        <div class="updates-list">{updates_html}</div>
      </section>

      <section class="md-section" aria-labelledby="hub-overview-title">
        <h2 id="hub-overview-title">About Meme Defense</h2>
        <div class="prose">
          <p><strong>Meme Defense</strong> is a Roblox tower defense game by Wunderkind Studio released publicly during {escape(data["release_window"])}. You summon meme and anime-parody units across five collectible rarity tiers, manage Physical, Magical, and True damage matchups, evolve Legendaries and Mythics using Challenge Essences, and push endgame modes like Jujutsu Kaisen Raids, Jupiter 2011 events, and Meme Rift floors. Join the {ext(data["group_url"], "Wunderkind Studio Roblox group")} before claiming codes, and follow community patch alerts in the {ext(data["discord_url"], "Meme Defense Discord")} (or check social links directly on the Roblox experience page).</p>
        </div>
      </section>

      {faq_block(faq_items)}
    </div>"""

    # Preserve existing high-traffic TDK/H1/canonical strictly per 00 §5A on active production state,
    # while keeping zero-active/historical replays free of stale active-code counts.
    if len(active_codes) == 3 and gems_sum == 1750 and shards_sum == 25:
        home_desc = "Working Meme Defense Roblox codes (3 active), role-based unit tier list, evolution routes, and Time Chamber AFK calculator updated December 29, 2026."
    else:
        home_desc = f"Meme Defense Roblox wiki ({len(active_codes)} active codes currently listed), role-based unit tier list, evolution routes, and Time Chamber AFK calculator."
    html = shell(
        title="Meme Defense Guide & Wiki: Codes, Tier List & Units",
        desc=home_desc,
        canonical=f"{SITE}{BASE}",
        body_cls="meme-defense-hub",
        data_format="hub",
        content=content,
        is_hub=True,
        include_tools=False,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_codes(data, active_codes, review_overdue, shell):
    gems_sum, shards_sum = sum_code_rewards(active_codes)
    overdue_note = (
        '<div class="callout-warn"><strong>Pending manual re-check:</strong> Active code window passed scheduled review date. Confirm in-game before spending Gems.</div>'
        if review_overdue
        else ""
    )

    if active_codes:
        active_rows = "".join(
            f'<tr>'
            f'<td><span class="code-chip">{escape(c["code"])}</span></td>'
            f'<td>{escape(c["reward_text"])}</td>'
            f'<td><span class="badge {c["req_class"]}">{escape(c["req_badge"])}</span><br><small>{escape(c["requirement"])}</small></td>'
            f'<td>{escape(c["added"])}</td>'
            f'<td><button type="button" class="copy-btn" data-copy="{escape(c["code"], quote=True)}">Copy</button></td>'
            f'</tr>'
            for c in active_codes
        )
        summary_line = f'{len(active_codes)} active codes · {gems_sum:,} Gems + {shards_sum} Trait Shards total · Updated {data["updated_display"]}'
    else:
        active_rows = '<tr><td colspan="5">No active codes are currently confirmed. Check the official Discord for the next milestone drop.</td></tr>'
        summary_line = f'0 active codes currently listed · Updated {data["updated_display"]}'

    expired_rows = "".join(
        f'<tr><td><code>{escape(c["code"])}</code></td><td>{escape(c["reward"])}</td><td>{escape(c["status"])}</td></tr>'
        for c in data["codes_meta"]["expired_codes"]
    )

    lv15_codes = [c["code"] for c in active_codes if "15" in c.get("requirement", "")]
    no_lvl_codes = [c["code"] for c in active_codes if "15" not in c.get("requirement", "")]
    if lv15_codes and no_lvl_codes:
        lv_faq_q = "Why do some milestone codes fail on a new account?"
        lv_faq_a = (
            f"Codes such as {' and '.join(lv15_codes)} require Account Level 15 plus membership in the Wunderkind Studio Roblox group. "
            f"Redeem {', '.join(no_lvl_codes)} first because there is no level gate on that code."
        )
        spend_card_1 = (
            f"Spend your code Gems ({gems_sum:,} Gems across current codes) on the standard banner to secure <strong>Mr. B.E.S.T.</strong> "
            f"(¥550 deploy, #1 Yen farm) and a cheap opener like Bunny or Witch. "
            f'<a href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farm Units &rarr;</a>'
        )
        spend_card_2 = (
            f"Do not spend your {shards_sum} code Trait Shards on unevolved Rare or Epic units. Wait until you evolve "
            f"<strong>67 Kid</strong>, <strong>Sorceress (Hex)</strong>, or an S+ endgame carry like Universal Gowjo or Raga, then check "
            f'<a href="/meme-defense/traits-farming/?trait=meme-god#traits-table">Meme God &amp; Reroll Rules &rarr;</a>'
        )
        spend_card_3 = (
            f"Clear Story Act 1 and claim Level Milestones in the lobby so you hit Level 15 and unlock {' and '.join(lv15_codes)} "
            f"before those milestones rotate out. Pair with our "
            f'<a href="/meme-defense/traits-farming/?preset=1h-f2p#time-chamber">1h F2P Time Chamber Preset &rarr;</a>'
        )
    elif active_codes:
        lv_faq_q = "Why do some milestone codes fail on a new account?"
        lv_faq_a = (
            "You must join the Wunderkind Studio Roblox group first, and several milestone codes require Account Level 15. "
            f"Current active codes listed above: {', '.join(c['code'] for c in active_codes)}."
        )
        spend_card_1 = (
            f"Spend your current code Gems ({gems_sum:,} Gems) on the standard banner to secure <strong>Mr. B.E.S.T.</strong> "
            f'and a cheap Epic opener. <a href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farm Units &rarr;</a>'
        )
        spend_card_2 = (
            f"Hold your code Trait Shards ({shards_sum} total) until you evolve <strong>67 Kid</strong>, <strong>Sorceress (Hex)</strong>, "
            f'or an S+ banner Mythic. <a href="/meme-defense/traits-farming/?trait=meme-god#traits-table">Check Mythical Traits &rarr;</a>'
        )
        spend_card_3 = (
            "Clear Story Act 1 and claim Level Milestones in the lobby so you reach Level 15 ahead of future milestone drops. "
            '<a href="/meme-defense/traits-farming/?preset=1h-f2p#time-chamber">Plan 1h F2P AFK Gems &rarr;</a>'
        )
    else:
        lv_faq_q = "Why do some milestone codes fail on a new account?"
        lv_faq_a = (
            "All Meme Defense codes require joining the Wunderkind Studio Roblox group, and milestone codes commonly enforce an Account Level 15 gate. "
            "No active codes are currently listed for this window."
        )
        spend_card_1 = (
            "Once new milestone codes drop, spend starter Gems on the standard banner to secure <strong>Mr. B.E.S.T.</strong> "
            'and a cheap Epic opener. <a href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farm Units &rarr;</a>'
        )
        spend_card_2 = (
            "Save future code Trait Shards for evolved Mythics such as <strong>67 Kid</strong> or <strong>Sorceress (Hex)</strong> "
            'and review <a href="/meme-defense/traits-farming/?trait=meme-god#traits-table">Traits &amp; Reroll Rules &rarr;</a>'
        )
        spend_card_3 = (
            "Push Account Level 15 via Story Act 1 and Level Milestones so you are eligible the moment the next Level 15+ code drops. "
            '<a href="/meme-defense/traits-farming/?preset=1h-f2p#time-chamber">Open 1h F2P AFK Preset &rarr;</a>'
        )

    faq_items = [
        (lv_faq_q, lv_faq_a),
        ("Are RELEASE, MORETRAITS, and 1YEARDELAY still working?",
         "No. All seven launch and delay-compensation codes (RELEASE, 1YEARDELAY, DELAYDEFENDERS, ONEMOREDELAY, MORETRAITS, SORRYFOREA, and ROBLOXISSUE) rotated out by December 28, 2026."),
        ("Where do new Meme Defense codes drop first?",
         "New milestone codes appear in the Meme Defense Discord community and on the official Roblox game description when visit, like, or favorite goals are hit."),
    ]

    codes_lead = (
        f"Active Meme Defense codes tracked across public Roblox code lists as of {escape(data['updated_display'])} (UTC), "
        "with one-click copy buttons, Level 15 unlock gates, fast-rotation fallback routes, and all seven expired launch codes archived below."
        if active_codes
        else f"Current Meme Defense code status as of {escape(data['updated_display'])} (UTC): 0 active codes are currently listed. "
        "Check redemption steps, Level 15 requirements, and the seven archived launch codes below."
    )

    rotation_note = (
        '<p style="margin-top:10px;font-size:0.9rem;color:var(--muted);"><strong>Status &amp; rotation check (Jan 2, 2027):</strong> Major trackers currently diverge on these three late-December milestone codes after the Jan 1 hotfix (some lists keep them active while others report rotation). Test them in a fresh server after joining the Wunderkind Studio group and reaching Level 15; ignore unconfirmed cross-game strings such as <code>THANKSFOR25KLIKES</code> or generic <code>NEWYEAR</code> codes until posted on official Meme Defense channels. If any code rejects, use <a href="/meme-defense/meme-rift-and-raids/#jupiter-2011">Jupiter 2011 (13,000 reported quest Gems)</a> and <a href="/meme-defense/units-evolutions/#unit-index">Unit Index Milestones (300+ Trait Shards)</a>.</p>'
        if active_codes
        else ""
    )

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Codes (December 29, 2026)</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} (UTC) · {escape(data["patch_label"])}</span><span class="byline-tag">{len(active_codes)} Active</span></p>
      <p class="lead">{codes_lead}</p>
    </header>

    <div class="answer-box">
      <span class="answer-kicker">{summary_line}</span>
      {overdue_note}
      <p>Join the {ext(data["group_url"], "Wunderkind Studio Roblox group")} first or every redemption will reject. Codes are case-sensitive and single-use per account.</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Code</th><th>Reward</th><th>Requirement</th><th>First Seen</th><th>Copy</th></tr>
          </thead>
          <tbody>{active_rows}</tbody>
        </table>
      </div>
      {rotation_note}
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#how-to-redeem">How to Redeem</a>
      <a href="#spend-order">How to Spend Rewards</a>
      <a href="#expired-codes">Expired Codes</a>
      <a href="#more-codes">Where New Codes Drop</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="how-to-redeem" class="md-section">
      <h2>How to Redeem Meme Defense Codes</h2>
      <div class="prose">
        <ol>
          <li>Join the official {ext(data["group_url"], "Wunderkind Studio Roblox group")} and favorite the game page.</li>
          <li>Launch Meme Defense on Roblox and finish the brief opening tutorial.</li>
          <li>Click the green <strong>Ticket / Wiki</strong> button on the top-left HUD bar (or walk up to the Wiki NPC in the lobby).</li>
          <li>Open the <strong>Codes</strong> tab in the left sidebar of the Wiki menu.</li>
          <li>Paste a working code into the code input box and press the green <strong>Redeem</strong> button.</li>
        </ol>
      </div>
      {fig("/assets/meme-defense/frames/codes-redeem-box.webp", "Meme Defense in-game Codes input box next to the green Redeem button with Favorite Game and Joined group status buttons below", eager=True)}
      {fig("/assets/meme-defense/frames/lobby-hud.webp", "Meme Defense lobby showing the green top-left Ticket button next to Settings and UPD, plus left HUD panels for Units, Shop, Summon, and Daily Rewards")}
    </section>

    <section id="spend-order" class="md-section">
      <h2>What to Do With Code Gems &amp; Trait Shards</h2>
      <div class="card-grid">
        <div class="info-card">
          <h3>1. Roll for Mr. B.E.S.T. &amp; Starter Epics</h3>
          <p>{spend_card_1}</p>
        </div>
        <div class="info-card">
          <h3>2. Hold Code Trait Shards Until Evolution</h3>
          <p>{spend_card_2}</p>
        </div>
        <div class="info-card">
          <h3>3. Push Account Level 15 Quickly</h3>
          <p>{spend_card_3}</p>
        </div>
      </div>
    </section>

    <section id="expired-codes" class="md-section">
      <h2>Expired Meme Defense Codes</h2>
      <div class="prose">
        <p>Several older trackers still display launch-week delay codes as active. As of December 28–30, 2026, all seven codes below have expired and no longer pay out.</p>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Code</th><th>Former Reward</th><th>Status</th></tr></thead>
          <tbody>{expired_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="more-codes" class="md-section">
      <h2>Where New Codes Appear</h2>
      <div class="prose">
        <p>New codes drop around visit, like, and favorite milestones (now past 11.31M visits and 257.5K favorites as of January 2, 2027). Check the {ext(data["discord_url"], "Meme Defense Discord")} codes channel, the official Roblox game description, and lobby update notes right after major patches. Between drops, plan your banner budget in our <a href="/meme-defense/summon-rates-and-teams/#summon-calc">Summon Pity Calculator</a>, farm 13,000 reported quest Gems in <a href="/meme-defense/meme-rift-and-raids/#jupiter-2011">Jupiter 2011</a>, or run our <a href="/meme-defense/traits-farming/?preset=overnight-f2p#time-chamber">8h F2P Time Chamber Calculator</a>.</p>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    if len(active_codes) == 3 and gems_sum == 1750 and shards_sum == 25:
        codes_desc = "Copy 3 working Meme Defense Roblox codes for 1,750 Gems & 25 Trait Shards, see Level 15 locks, and check expired launch codes."
    elif active_codes:
        codes_desc = f"Copy {len(active_codes)} working Meme Defense Roblox codes for {gems_sum:,} Gems & {shards_sum} Trait Shards, see Level 15 locks, and check expired launch codes."
    else:
        codes_desc = "Current Meme Defense Roblox code status (0 active codes listed): check redemption steps, Level 15 locks, and archived expired launch codes."
    html = shell(
        title="Meme Defense Codes (December 2026): Working Rewards & Guide",
        desc=codes_desc,
        canonical=f"{SITE}{BASE}codes/",
        body_cls="meme-defense-guide",
        data_format="codes",
        content=content,
        og_image="/assets/meme-defense/frames/codes-redeem-box.webp",
        include_tools=True,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_tier_list(data, shell):
    tiers_order = [
        ("S+", "t-splus", "Meta Core"),
        ("S", "t-s", "Top Carry"),
        ("A", "t-a", "Strong Pick"),
        ("B", "t-b", "Early / Niche"),
    ]
    grid_rows = ""
    for t_key, t_cls, t_sub in tiers_order:
        units_in = [u for u in data["units"] if u["tier"] == t_key]
        chips = "".join(
            f'<a class="tier-chip" href="#rank-{escape(u["slug"])}">'
            f'{icon_img(u["icon"])}<span>{escape(u["name"])}</span></a>'
            for u in units_in
        )
        grid_rows += (
            f'<div class="tier-row">'
            f'<div class="tier-label {t_cls}">{escape(t_key)}<span>{escape(t_sub)}</span></div>'
            f'<div class="tier-units">{chips}</div>'
            f'</div>'
        )

    goal_rows = [
        ("Best Money Farm (Every Mode)", "Mr. B.E.S.T. (+ Hakuro secondary)", "¥550 deploy, 3,500 Yen/wave per maxed copy (7,000 Yen/wave with 2 placed), timed bonus quests every 3 waves, +1,000 Yen near Dancing Girl.", "Non-attacking; pair with cheap early DPS."),
        ("Best Beginner Evolution Carry", "67 Kid (siiix seeven) & Sorceress (Hex)", "67 Kid adds 67% True Damage on hits 6–7 + 250% in-range 67 Shatter nuke; Sorceress (Hex) maxes at ¥12,800 with 5 skeletons (+30% DMG / 4s slow).", "Requires Mastery/Raid evolution items (White Earth / Witch Staff)."),
        ("Best Endgame Boss Killer", "Raga (Adapted) & Gowjo (Limitless)", "Raga (¥41,400 max) scales 45,000 base hit to 99,000 raw (~13,026 base DPS) via General's Will +120% plus Accelerated Spin; Universal Gowjo brings Domain freeze & x5 Hollow Nuke.", "Base Raga drops in Cursed Beach Act 3 (1% Normal / 2% Hard, 300 pity) + Adapted Wheel evo."),
        ("Best Event Secret (With Pity)", "CaseOh (Supermassive)", "Base CaseOh drops at 2% base + separate pity in Jupiter 2011 (+13,000 reported quest Gems) + Takeout (5%) evo; 100 Devour stacks double damage and add +10% range.", "Steep ¥51,700 max cost demands two maxed Mr. B.E.S.T. farms (7,000 Yen/wave)."),
        ("Best True Damage / Anti-Resistance", "Toju (Awakened) & Lazybones (Megalovania)", "True Damage ignores Physical and Magical enemy resistances in Meme Rift and Challenge acts.", "Requires Raid Shop (Inverted Spear) or Mastery (Blaster) evolution."),
        ("Best Crowd Control & Support", "Sorceress (Hex), Chad & Electro Wizard (Overcharged)", "Full-AoE slows, stuns, +10% Physical vulnerability, and magic-damage amplification lock bosses in DPS range.", "Do not upgrade support ahead of your main carry."),
    ]
    goal_html = "".join(
        f'<tr><td><strong>{escape(g)}</strong></td><td>{escape(p)}</td><td>{escape(w)}</td><td>{escape(tr)}</td></tr>'
        for g, p, w, tr in goal_rows
    )

    breakdown_sections = ""
    for t_key, _, t_sub in tiers_order:
        units_in = [u for u in data["units"] if u["tier"] == t_key]
        cards = ""
        for u in units_in:
            build_cta = (
                f' · <a class="unit-build-pill" href="{escape(u["build_url"])}">Full Build Guide &rarr;</a>'
                if u.get("build_url")
                else ""
            )
            cost_line = f' · <strong>Cost:</strong> {escape(u["max_cost"])}' if u.get("max_cost") else ""
            cards += (
                f'<article id="rank-{escape(u["slug"])}" class="info-card">'
                f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">'
                f'{icon_img(u["icon"])}'
                f'<div><h3 style="margin:0;">{escape(u["name"])}</h3>'
                f'<span class="badge {u["tier_class"]}">{escape(u["tier"])}</span> '
                f'<span class="badge {u["rarity_class"]}">{escape(u["rarity"])}</span> '
                f'<span class="badge badge-lvl">{escape(u["role"])}</span></div></div>'
                f'<p>{escape(u["summary"])}</p>'
                f'<p style="margin-top:8px;font-size:0.86rem;"><strong>How to get:</strong> {escape(u["obtain_detail"])}{cost_line}<br>'
                f'<a href="/meme-defense/units-evolutions/?unit={escape(u["slug"])}#unit-{escape(u["slug"])}">Full unit row</a>{build_cta}</p>'
                f'</article>'
            )
        breakdown_sections += f'<h3>{escape(t_key)} Tier — {escape(t_sub)}</h3><div class="card-grid">{cards}</div>'

    faq_items = [
        ("Is Mr. B.E.S.T. a DPS unit or a Farm unit?",
         "Mr. B.E.S.T. is strictly an economy Farm unit, not a damage dealer. He costs 550 Yen to place, caps at 3,500 Yen per wave per copy (7,000 Yen/wave combined with 2 placed), and offers bonus Yen tasks every three waves."),
        ("Which Mythic should beginners evolve first in Meme Defense?",
         "Evolve 67 Kid (siiix seeven) and Witch into Sorceress (Hex) first. Both are significantly easier to build than Universal/Raid Secrets and carry Story Acts, Challenges, Jupiter 2011, and early Meme Rift floors."),
        ("What is the highest-damage endgame unit in Meme Defense?",
         "Raga (Adapted) reaches a 45,000 maxed base hit that scales to 99,000 raw (~13,026 base DPS at 7.6s SPA) after 60 witnessed waves of General's Will, and pushes much higher with Accelerated Spin (+30% DMG / -16% SPA), Mythical traits, and Curses. Universal Gowjo (Limitless) remains the most versatile carry with his x5 Hollow Nuke."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Tier List: Best Units by Role</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Community-Reported Rankings</span></p>
      <p class="lead">Patch {escape(data["patch_label"])} · Community-Reported Rankings combining live launch clears, Raid/Meme Rift setups, and creator rankings as of {escape(data["updated_display"])}. Click any unit chip to jump to its role notes or open a deep build guide.</p>
    </header>

    <div class="tier-grid">{grid_rows}</div>

    <div class="preset-strip" aria-label="Filter units database or launch calculator">
      <span class="preset-strip-label">Jump to Live Tools:</span>
      <a class="preset-link" href="/meme-defense/units-evolutions/?tier=S%2B#units-table">Filter S+ Meta</a>
      <a class="preset-link" href="/meme-defense/units-evolutions/?rarity=Secret#units-table">Filter Secrets</a>
      <a class="preset-link" href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farms</a>
      <a class="preset-link" href="/meme-defense/units-evolutions/?role=Support#units-table">Filter Supports</a>
      <a class="preset-link" href="/meme-defense/units/raga-adapted/">Raga Build</a>
      <a class="preset-link" href="/meme-defense/units/gowjo-limitless/">Gowjo Build</a>
      <a class="preset-link" href="/meme-defense/units/toju-awakened/">Toju Build</a>
      <a class="preset-link" href="/meme-defense/units/67-kid/">67 Kid Build</a>
      <a class="preset-link" href="/meme-defense/units/caseoh-supermassive/">CaseOh Build</a>
      <a class="preset-link" href="/meme-defense/stats-and-stat-cubes/">Stat Grade DPS Calc</a>
      <a class="preset-link" href="/meme-defense/summon-rates-and-teams/#best-teams">5 Best Teams</a>
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#best-by-goal">Best Picks by Goal</a>
      <a href="#tier-notes">Unit Breakdown</a>
      <a href="#in-game-reference">In-Game Wiki Tierlist</a>
      <a href="#patch-shifts">Launch Meta Notes</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="best-by-goal" class="md-section">
      <h2>Best Units by Goal (DPS, Farm &amp; Support)</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
          <tbody>{goal_html}</tbody>
        </table>
      </div>
    </section>

    <section id="tier-notes" class="md-section">
      <h2>Full Tier Breakdown &amp; Role Notes</h2>
      {breakdown_sections}
    </section>

    <section id="in-game-reference" class="md-section">
      <h2>In-Game Wiki Tester Tierlist Reference</h2>
      <div class="prose">
        <p>Meme Defense includes a built-in <strong>Wiki &rarr; Tier Lists</strong> tab inside the lobby where testers group main carries in S/A/B and dedicated support picks separately. Always pair one S+ farm (Mr. B.E.S.T.) and one slow/stun anchor (Sorceress Hex or Chad) with two evolved carries rather than running four greedy DPS units. Check our <a href="/meme-defense/traits-farming/?trait=meme-god#traits-table">Traits &amp; Reroll Guide</a> before spending shards on B-tier placeholders.</p>
      </div>
      {fig("/assets/meme-defense/frames/in-game-tierlist.webp", "Meme Defense built-in Wiki Tester Tierlist screen displaying S, A, B, C, and D unit portrait tiers inside the Roblox client")}
    </section>

    <section id="patch-shifts" class="md-section">
      <h2>Release 1.0 Meta Notes</h2>
      <div class="prose">
        <ul>
          <li><strong>Economy beats raw rarity:</strong> Maxing two Mr. B.E.S.T. units early (¥550 deploy, Upgrade 2 both first) alongside free Battle Pass Lv 25 <strong>Dancing Girl</strong> (+1,000 Yen proximity bonus + upgrade cost cuts) funds steep endgame carries like <a href="/meme-defense/units/raga-adapted/">Raga (¥41,400)</a> and <a href="/meme-defense/units/caseoh-supermassive/">CaseOh (¥51,700)</a> cleanly.</li>
          <li><strong>True Damage rules Meme Rift &amp; Tournaments:</strong> Enemy Physical/Magical resistances and rotating Tournament debuffs never reduce True Damage, pushing <a href="/meme-defense/units/raga-adapted/">Raga (Adapted)</a>, <a href="/meme-defense/units/toju-awakened/">Toju (Inverted Spear 34.4 Range)</a>, and Lazybones ahead of raw sheet-DPS picks.</li>
          <li><strong>67 Kid Upgrade 6 dip &amp; CaseOh grind order:</strong> Pause <a href="/meme-defense/units/67-kid/">67 Kid</a> at Upgrade 3 (~¥8,100) and never stop on Upgrade 6 (DPS dips ~774→706); farm <a href="/meme-defense/units/caseoh-supermassive/">CaseOh in Jupiter 2011</a> (2% base + separate pity + 13K quest Gems) before grinding Cursed Beach Act 3.</li>
        </ul>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Tier List: Best DPS, Farm & Support Units",
        desc="Updated December 29, 2026 Meme Defense tier list: S+ Gowjo, Raga, Toju, and Mr. B.E.S.T. farm rankings, beginner evolutions, and role breakdown.",
        canonical=f"{SITE}{BASE}tier-list/",
        body_cls="meme-defense-guide",
        data_format="tier",
        content=content,
        og_image="/assets/meme-defense/frames/in-game-tierlist.webp",
        include_tools=True,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_units_db(data, shell):
    unit_rows = ""
    for u in data["units"]:
        build_badge = (
            f'<br><a class="unit-build-pill" href="{escape(u["build_url"])}">Full Build Guide &rarr;</a>'
            if u.get("build_url")
            else ""
        )
        cost_meta = f'<br><small style="color:var(--cyan);">{escape(u["max_cost"])}</small>' if u.get("max_cost") else ""
        unit_rows += (
            f'<tr id="unit-{escape(u["slug"])}" data-slug="{escape(u["slug"])}" '
            f'data-tier="{escape(u["tier"])}" data-role="{escape(u["role"])}" data-source="{escape(u["obtain_type"])}" data-rarity="{escape(u["rarity"])}">'
            f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(u["icon"])}'
            f'<div><strong>{escape(u["name"])}</strong><br><small style="color:var(--muted);">{escape(u["evolution"])}</small>{build_badge}</div></div></td>'
            f'<td><span class="badge {u["tier_class"]}">{escape(u["tier"])}</span></td>'
            f'<td><span class="badge {u["rarity_class"]}">{escape(u["rarity"])}</span></td>'
            f'<td>{escape(u["role"])} · {escape(u["damage_type"])}{cost_meta}</td>'
            f'<td>{escape(u["obtain_detail"])}</td>'
            f'<td>{escape(u["summary"])}</td>'
            f'</tr>'
        )

    faq_items = [
        ("How do you get Sans (Lazybones Megalovania) in Meme Defense?",
         "Pull base Lazybones from the Summon Banner, then evolve him into Lazybones (Megalovania) with a Blaster (Snowed In Mastery, 5%), 10 Nature/Void/Water Essence, and 25,000 Gold."),
        ("How do you get CaseOh and Mahoraga (Raga)?",
         "Base CaseOh drops from the 2011 Jupiter Incident event at a 2% base rate with a separate event pity system (evolve into CaseOh Supermassive with Takeout 5%, 2 Meme Souls, 12 Cloud/Flame/Nature Essence, and 50,000 Gold). Base Raga drops from Cursed Beach (JJK) Raid Act 3 at 1% Normal or 2% Hard with a 300-win raid pity (evolve into Raga Adapted with Adapted Wheel 3%/6% and 55-win pity, 2 Meme Souls, 12 Flame/Nature/Water Essence, and 50,000 Gold)."),
        ("What is the drop rate for the Meme Token in Meme Defense?",
         "Community-reported drop tracking puts the Meme Token at roughly 1 in 1,000,000 during regular matches and invasions, making it an ultra-rare bonus rather than a farmable milestone."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Units List, Evolutions &amp; Secret Drops</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">32 Index Units · {len(data["units"])} Verified Profiles</span></p>
      <p class="lead">Filter {len(data["units"])} verified Meme Defense units by tier, role, rarity, or drop source—or click a preset filter below to jump straight to S+ carries, Secret drops, and our 5 dedicated single-unit build guides.</p>
    </header>

    <div class="preset-strip" role="group" aria-label="Quick unit filter presets">
      <span class="preset-strip-label">Quick Filters:</span>
      <button type="button" class="preset-btn unit-preset-btn is-active" aria-pressed="true">All {len(data["units"])} Units</button>
      <button type="button" class="preset-btn unit-preset-btn" data-tier="S+" aria-pressed="false">S+ Meta Core</button>
      <button type="button" class="preset-btn unit-preset-btn" data-rarity="Universal" aria-pressed="false">Universal</button>
      <button type="button" class="preset-btn unit-preset-btn" data-rarity="Secret" aria-pressed="false">Secret Units</button>
      <button type="button" class="preset-btn unit-preset-btn" data-role="Farm" aria-pressed="false">Economy Farms</button>
      <button type="button" class="preset-btn unit-preset-btn" data-role="Support" aria-pressed="false">Support &amp; CC</button>
      <button type="button" class="preset-btn unit-preset-btn" data-source="Evolution" aria-pressed="false">Evolutions</button>
      <button type="button" class="preset-btn unit-preset-btn" data-q="True" aria-pressed="false">True Damage</button>
    </div>

    <div class="filter-bar" role="search" aria-label="Filter Meme Defense units">
      <div class="filter-field">
        <label for="filter-search">Search Unit or Source</label>
        <input id="filter-search" type="search" placeholder="Gowjo, Raga, Sans, CaseOh, True...">
      </div>
      <div class="filter-field">
        <label for="filter-tier">Tier</label>
        <select id="filter-tier">
          <option value="all">All Tiers</option>
          <option value="S+">S+ Meta Core</option>
          <option value="S">S Top Carry</option>
          <option value="A">A Strong Pick</option>
          <option value="B">B Early / Niche</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="filter-role">Role</label>
        <select id="filter-role">
          <option value="all">All Roles</option>
          <option value="DPS">DPS</option>
          <option value="Farm">Farm</option>
          <option value="Support">Support</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="filter-rarity">Rarity</label>
        <select id="filter-rarity">
          <option value="all">All Rarities</option>
          <option value="Universal">Universal</option>
          <option value="Secret">Secret</option>
          <option value="Mythical">Mythical</option>
          <option value="Legendary">Legendary</option>
          <option value="Limited">Limited</option>
          <option value="Epic">Epic</option>
          <option value="Rare">Rare</option>
        </select>
      </div>
      <div class="filter-field">
        <label for="filter-source">How to Get</label>
        <select id="filter-source">
          <option value="all">All Sources</option>
          <option value="Banner">Banner</option>
          <option value="Evolution">Evolution</option>
          <option value="Raid">Raid</option>
          <option value="Event">Event</option>
          <option value="Time Chamber">Time Chamber</option>
        </select>
      </div>
    </div>
    <div class="filter-meta">
      <span id="filter-count" aria-live="polite">Showing {len(data["units"])} of {len(data["units"])} verified units</span>
      <div class="share-url-controls">
        <input id="filter-share-url" class="share-url-input" type="text" readonly value="{SITE}{BASE}units-evolutions/#units-table" aria-label="Shareable unit filter URL">
        <button type="button" id="filter-copy-link" class="btn-secondary">Copy Filter Link</button>
        <button type="button" id="filter-reset" class="btn-secondary">Reset Filters</button>
      </div>
    </div>

    <div class="table-wrap">
      <table id="units-table" class="data-table">
        <thead>
          <tr><th>Unit &amp; Form</th><th>Tier</th><th>Rarity</th><th>Role, Type &amp; Cost</th><th>How to Get</th><th>Key Strengths</th></tr>
        </thead>
        <tbody>
          {unit_rows}
          <tr id="units-empty-row" hidden><td colspan="6">No units match those filters. Click Reset Filters to view all {len(data["units"])} verified profiles.</td></tr>
        </tbody>
      </table>
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#evolution-guide">How Evolutions Work</a>
      <a href="#secret-drops">Secret &amp; Limited Drop Rates</a>
      <a href="#unit-index">Unit Index 32-Unit Milestones</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="evolution-guide" class="md-section">
      <h2>How Unit Evolutions Work (Essence &amp; Priority)</h2>
      <div class="prose">
        <p>Evolution upgrades base units into Mythical or Secret final forms with new passives, damage tags, and higher stat ceilings. Every evolution requires colored <strong>Essence</strong> (commonly 10 of each required Essence type), farmed directly from the <strong>Challenges</strong> portal in the lobby, then crafted inside the Summon workshop.</p>
        <ol>
          <li><strong>Never sell base units you plan to evolve:</strong> Keep one copy of every Legendary and Mythic in your inventory.</li>
          <li><strong>Evolve Witch and 67 Kid first:</strong> Legendary Witch evolves into Mythical <strong>Sorceress (Hex)</strong> (¥12,800 total max cost, 5 skeletons for +30% DMG / -12.5% SPA + 4-second Hex slow), while <strong>67 Kid</strong> (¥13,534 upgrades 6–7) gains 67% True Damage procs and a 250% 67 Shatter full-AoE nuke.</li>
          <li><strong>Roll traits after evolving:</strong> Evolving can shift a unit&apos;s role and stat tags, so hold Trait Shards until the evolved card is crafted. See our <a href="/meme-defense/traits-farming/?trait=meme-god#traits-table">Traits &amp; Reroll Rules</a> or open the deep <a href="/meme-defense/units/gowjo-limitless/">Gowjo (Limitless) Build</a>.</li>
        </ol>
      </div>
      {fig("/assets/meme-defense/frames/crafting-workshop.webp", "Meme Defense Summon room Crafting and Evolution workshop with twin robotic arms inside the Roblox lobby")}
    </section>

    <section id="secret-drops" class="md-section">
      <h2>Secret, Limited &amp; Ultra-Rare Drop Table</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Target</th><th>Where It Drops</th><th>Community-Reported Odds</th><th>Pity / Cap &amp; Deep Guide</th></tr></thead>
          <tbody>
            <tr><td><strong>CaseOh &rarr; CaseOh (Supermassive)</strong></td><td>2011 Jupiter Incident (20 Waves)</td><td>Base CaseOh 2.0% · Takeout 5.0%</td><td>Separate event pity + 2 Meme Souls + 12 Cloud/Flame/Nature + 50K Gold · <a href="/meme-defense/units/caseoh-supermassive/">CaseOh Build Guide</a></td></tr>
            <tr><td><strong>Raga &rarr; Raga (Adapted)</strong></td><td>Cursed Beach (JJK) Raid Act 3</td><td>Base Raga 1% Normal / 2% Hard · Wheel 3%/6%</td><td>300-win Raga pity · 55-win Wheel pity + 2 Meme Souls + 12 Flame/Nature/Water + 50K Gold · <a href="/meme-defense/units/raga-adapted/">Raga Build Guide</a></td></tr>
            <tr><td><strong>Gowjo &rarr; Gowjo (Limitless)</strong></td><td>Universal Summon + Raid Shop</td><td>Universal banner pull · Six Eyes (Raid Shop)</td><td>2 Meme Souls + 12 Flame/Nature/Water + 50K Gold · <a href="/meme-defense/units/gowjo-limitless/">Gowjo Build Guide</a></td></tr>
            <tr><td><strong>Butcher (Cold Killer) / Dexter</strong></td><td>The Bay Butcher Kill Track</td><td>Guaranteed at 50K kills · Human Heart at 100K</td><td>Free Tier 10 unlock (399 Robux Premium) · <a href="/meme-defense/summon-rates-and-teams/#butcher-event">Fast 50K Kill Route</a></td></tr>
            <tr><td><strong>Shiny Dexter</strong></td><td>Time Chamber (every 3 min)</td><td>1 in 12,500 (1 in 10,000 VIP)</td><td>No pity · <a href="/meme-defense/traits-farming/?preset=dexter-hunt#time-chamber">24h VIP Dexter Calculator</a></td></tr>
            <tr><td><strong>Cool Kid (c00lkid)</strong></td><td>Time Chamber (every 3 min) / Meme Token</td><td>1 in 100,000 (1 in 80,000 VIP)</td><td>Capped Universal stock (39 left at launch) · <a href="/meme-defense/traits-farming/?preset=coolkid-grind#time-chamber">72h VIP Cool Kid Calc</a></td></tr>
            <tr><td><strong>Meme Token</strong></td><td>Matches &amp; Invasions</td><td>~1 in 1,000,000</td><td>Ultra-rare bonus currency drop</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="unit-index" class="md-section">
      <h2>Unit Index Collection Milestones (32 Units)</h2>
      <div class="prose">
        <p>Open <strong>Wiki &rarr; Index</strong> in the lobby whenever you summon or evolve a new unit. The in-game Unit Index currently tracks <strong>32 units</strong> ({escape(data["api_snapshot"]["index_breakdown"])}) and awards massive free Trait Shards, Gems, and Stat Cubes across Collection and per-rarity milestones:</p>
        <ul>
          <li><strong>Collect 10 Units:</strong> 10 Trait Shards + 250 Gems</li>
          <li><strong>Collect 20 Units:</strong> 20 Trait Shards + 500 Gems + 1 Stat Cube</li>
          <li><strong>Collect 30 Units:</strong> 40 Trait Shards + 1,000 Gems + 3 Stat Cubes</li>
          <li><strong>Complete Unit Index (32/32):</strong> 150 Trait Shards + 5,000 Gems + 10 Stat Cubes (300+ total Trait Shards when combined with Rare/Epic, Legendary, Mythic, and Secret sub-milestones)</li>
        </ul>
      </div>
      {fig("/assets/meme-defense/frames/wiki-unit-index.webp", "Meme Defense Wiki Unit Index screen showing 30 of 32 units collected across Rare, Epic, Legendary, Mythical, and Secret categories with 10, 20, 30, and 32-unit Trait Shard and Gem milestones")}
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Units List, Evolutions & Secret Drops",
        desc="Searchable Meme Defense unit database: 20 verified profiles, Witch & 67 Kid evolutions, CaseOh 2% pity, Raga 1% raid drop, Sans, and 32-unit Index milestones.",
        canonical=f"{SITE}{BASE}units-evolutions/",
        body_cls="meme-defense-guide",
        data_format="database",
        content=content,
        og_image="/assets/meme-defense/frames/wiki-unit-index.webp",
        include_tools=True,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_unit_build(data, cfg, shell):
    slot_cards = ""
    for s in cfg["slots"]:
        iw, ih = img_dims(s["icon"])
        slot_cards += (
            f'<div class="loadout-slot">'
            f'<img src="{escape(s["icon"], quote=True)}" width="{iw}" height="{ih}" alt="" loading="eager">'
            f'<div><div class="slot-k">{escape(s["k"])}</div>'
            f'<div class="slot-v">{escape(s["v"])}</div>'
            f'<div class="slot-n">{escape(s["n"])}</div></div>'
            f'</div>'
        )

    action_links = "".join(
        f'<a href="{escape(a["href"], quote=True)}"{" class=\"is-primary-action\"" if a.get("primary") else ""}>{escape(a["label"])}</a>'
        for a in cfg["actions"]
    )

    media_cards = ""
    for idx, mc in enumerate(cfg["core_cards"]):
        mw, mh = img_dims(mc["img"])
        ld = "eager" if idx == 0 else "lazy"
        media_cards += (
            f'<article class="media-card">'
            f'<img src="{escape(mc["img"], quote=True)}" width="{mw}" height="{mh}" loading="{ld}" alt="{escape(mc["alt"], quote=True)}">'
            f'<h3>{escape(mc["title"])}</h3>'
            f'<p>{escape(mc["body"])}</p>'
            f'</article>'
        )

    milestone_rows = "".join(
        f'<tr><td><strong>{escape(m["stage"])}</strong></td><td>{escape(m["priority"])}</td><td>{escape(m["unlock"])}</td></tr>'
        for m in cfg["milestones"]
    )

    phase_items = "".join(f'<li>{escape(p)}</li>' for p in cfg["phases"])

    alt_icons = [
        "/assets/meme-defense/icons/unit-67kid.webp",
        "/assets/meme-defense/icons/unit-toju.webp",
        "/assets/meme-defense/icons/unit-mrbest.webp",
    ]
    alt_rows = "".join(
        f'<tr><td><div style="display:flex;align-items:center;gap:8px;">{icon_img(alt_icons[i % len(alt_icons)])}<strong>{escape(a["missing"])}</strong></div></td>'
        f'<td>{escape(a["swap"])}</td><td>{escape(a["tradeoff"])}</td></tr>'
        for i, a in enumerate(cfg["alternatives"])
    )

    mistake_items = "".join(f'<li>{escape(m)}</li>' for m in cfg["mistakes"])

    faq_items = [(q, a) for q, a in cfg["faq"]]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>{escape(cfg["h1"])}</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">{escape(cfg["badge_tag"])}</span></p>
      <p class="lead">{escape(cfg["lead"])}</p>
    </header>

    <section class="loadout" aria-label="Recommended loadout">
      <div class="loadout-head">
        <span class="loadout-title">{escape(cfg["loadout_title"])}</span>
        <span class="budget-pill">{escape(cfg["budget_pill"])}</span>
      </div>
      <div class="loadout-grid">{slot_cards}</div>
      <p class="loadout-summary">{escape(cfg["loadout_summary"])}</p>
      <div class="build-action-bar" aria-label="Next build actions">{action_links}</div>
    </section>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#core-setup">Core Setup</a>
      <a href="#upgrade-order">Upgrade &amp; Farm Order</a>
      <a href="#phases">Wave-by-Wave Rotation</a>
      <a href="#alternatives">Alternatives</a>
      <a href="#mistakes">Common Mistakes</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="core-setup" class="md-section">
      <h2>Core Setup &amp; Drop Mechanics</h2>
      <div class="media-grid">{media_cards}</div>
    </section>

    <section id="upgrade-order" class="md-section">
      <h2>Upgrade, Economy &amp; Progression Priority</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Milestone</th><th>Target Priority</th><th>Power Unlock</th></tr></thead>
          <tbody>{milestone_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="phases" class="md-section">
      <h2>Wave-by-Wave Combat Rotation</h2>
      <ol class="step-list">{phase_items}</ol>
    </section>

    <section id="alternatives" class="md-section">
      <h2>Alternatives When Missing Units or Traits</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Missing Piece / Mode</th><th>Swap To</th><th>Trade-Off</th></tr></thead>
          <tbody>{alt_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="mistakes" class="md-section">
      <h2>Common Mistakes to Avoid</h2>
      <div class="prose">
        <ul>{mistake_items}</ul>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title=cfg["title"],
        desc=cfg["desc"],
        canonical=f"{SITE}{BASE}{cfg['slug']}/",
        body_cls="meme-defense-guide",
        data_format="build",
        content=content,
        og_image=cfg["hero_og"],
        include_tools=False,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_endgame_modes(data, shell):
    mode_rows = "".join(
        f'<tr>'
        f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(m["icon"])}<strong>{escape(m["mode"])}</strong></div></td>'
        f'<td><span class="badge badge-s">{escape(m["priority"])}</span></td>'
        f'<td>{escape(m["reward"])}</td>'
        f'<td>{escape(m["difficulty"])}</td>'
        f'<td>{escape(m["recommended"])} · <a href="{escape(m["deep_link"], quote=True)}">Open route &rarr;</a></td>'
        f'</tr>'
        for m in data["endgame_modes"]
    )

    faq_items = [
        ("Should I farm Jupiter 2011 or Cursed Beach (JJK) Raid first?",
         "Farm 2011 Jupiter Incident first. It pays 13,000 reported quest Gems and drops base CaseOh at 2% with a separate event pity system (plus Takeout at 5%), whereas Cursed Beach Act 3 drops base Raga at 1% Normal / 2% Hard (300-win raid pity) and Adapted Wheel at 3% / 6% (55-win pity)."),
        ("How many Cursed Beach Raids clear the weekly Raid Shop Trait Shards?",
         "The Raid Shop stocks up to 50 Trait Shards per weekly restock at 50 Raid Coins each (2,500 Raid Coins total). At Act 3 payouts of 100–125 Coins on Normal or 200–250 Coins on Hard, buying out all 50 shards takes roughly 20–25 Normal clears or 10–13 Hard clears."),
        ("How do Meme Defense Tournaments work and which units ignore modifiers?",
         "Tournaments run on two tracks: a weekly timed bracket (~20 minutes, scored on total damage) and a monthly global board (scored on highest wave reached). True Damage units like Raga (Adapted) and Toju (Inverted Spear) are unaffected by rotating Tournament damage-type nerfs."),
        ("Which units are banned in Meme Rift?",
         "Community endgame testing reports c00lkid, Houselander, and Conqueror are unavailable in Meme Rift. Build Rift floors around Raga (Adapted), Gowjo (Limitless), CaseOh (Supermassive), Toju (Awakened), Lazybones, and 67 Kid instead."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Meme Rift, Raids &amp; Endgame Boss Guide</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Endgame &amp; Bosses</span></p>
      <p class="lead">Community-reported endgame order: farm base CaseOh &amp; Takeout in 2011 Jupiter Incident, clear Cursed Beach Act 3 for base Raga, Adapted Wheel &amp; Raid Coins, and climb Meme Rift past Floor 10 Flowery.</p>
    </header>

    <div class="answer-box">
      <span class="answer-kicker">Endgame Priority Route · First Screen Snapshot</span>
      {fig("/assets/meme-defense/frames/meme-rift-floors.webp", "Meme Defense Meme Rift screen showing Top 500 and Top 50 Conqueror rankings, Floor 10 boss Flowery preview, floor ladder, and Begin Floor 1 button", eager=True)}
      <h2 id="endgame-order" style="margin-top:8px;">Optimal Endgame Priority Order</h2>
      <ol style="margin:6px 0 12px;padding-left:20px;">
        <li><strong>2011 Jupiter Incident:</strong> Clear 20-wave quests (13,000 reported Gems) + farm base <a href="/meme-defense/units/caseoh-supermassive/">CaseOh</a> (2% base + separate pity) &amp; Takeout (5%).</li>
        <li><strong>Cursed Beach (JJK) Raid Act 3:</strong> Farm base <a href="/meme-defense/units/raga-adapted/">Raga</a> (1% Normal / 2% Hard, 300 pity), Adapted Wheel (3%/6%, 55 pity), and 2,500 Coins for the 50 weekly Raid Shop shards (~20–25 Normal / ~10–13 Hard runs).</li>
        <li><strong>Meme Rift:</strong> Read every +25% / -40% modifier tile before pushing toward Floor 10 boss Flowery.</li>
        <li><strong>Time Chamber:</strong> Park overnight using our <a href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">8h VIP AFK Preset</a>.</li>
      </ol>
      <div class="preset-strip" aria-label="Endgame tool shortcuts">
        <span class="preset-strip-label">Direct Endgame Tools:</span>
        <a class="preset-link" href="/meme-defense/units/raga-adapted/">Raga 1% Raid Build</a>
        <a class="preset-link" href="/meme-defense/units/caseoh-supermassive/">CaseOh Jupiter 2011 Build</a>
        <a class="preset-link" href="/meme-defense/units/gowjo-limitless/">Gowjo Rift Squad</a>
        <a class="preset-link" href="/meme-defense/units-evolutions/?source=Raid#units-table">Filter Raid Units</a>
        <a class="preset-link" href="/meme-defense/units-evolutions/?q=True#units-table">Filter True Damage</a>
        <a class="preset-link" href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">8h VIP AFK Calc</a>
      </div>
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#mode-priority">Endgame Modes Table</a>
      <a href="#meme-rift">Meme Rift &amp; Banned Units</a>
      <a href="#tournaments">Tournaments &amp; Houselander</a>
      <a href="#jjk-raid">JJK Raid Stage 3 &amp; Raid Shop</a>
      <a href="#jupiter-2011">Jupiter 2011 Solo &amp; 13K Gems</a>
      <a href="#weekly-schedule">Weekly &amp; 3-Hour Farm Loop</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="mode-priority" class="md-section">
      <h2>All Endgame Modes, Boss Drops &amp; Priority Order</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Mode</th><th>Priority</th><th>Headline Rewards</th><th>Difficulty / Rules</th><th>Recommended Lineup &amp; Link</th></tr></thead>
          <tbody>{mode_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="meme-rift" class="md-section">
      <h2>Meme Rift Floors, Modifiers &amp; Conqueror Leaderboard</h2>
      <div class="prose">
        <p><strong>Meme Rift</strong> is Meme Defense&apos;s progressive boss ladder on the Play board. Floor 1 (<em>Meadow</em>) introduces paired modifier tiles—one positive (such as <strong>+25%</strong>) and one negative (such as <strong>-40%</strong>)—while Floor 10 showcases the boss <strong>Flowery</strong>. Always inspect both modifier tiles before clicking <strong>Begin Floor</strong>.</p>
        <ul>
          <li><strong>Counter negative damage modifiers with mixed teams:</strong> Bring Magical (<a href="/meme-defense/units/gowjo-limitless/">Gowjo</a> / Sorceress Hex), True Damage (<a href="/meme-defense/units/raga-adapted/">Raga</a> / <a href="/meme-defense/units/toju-awakened/">Toju Inverted Spear</a> / Lazybones), and AoE wave control so a -40% floor debuff never bricks your clear.</li>
          <li><strong>Meme Rift Banned Units:</strong> Community floor runs confirm <strong>c00lkid</strong>, <strong>Houselander</strong>, and <strong>Conqueror</strong> are banned inside Meme Rift—build your Rift slots around Raga, Gowjo, CaseOh, Toju, 67 Kid, and Lazybones instead.</li>
          <li><strong>Conqueror Rankings (Top 500 / Top 50 / Top 1–3):</strong> Push early in the rotation and form a 4-player party inside 20-player servers to share slow/stun coverage and clear higher boss floors faster.</li>
        </ul>
      </div>
    </section>

    <section id="tournaments" class="md-section">
      <h2>Weekly &amp; Monthly Tournaments (Damage Brackets &amp; Houselander)</h2>
      <div class="prose">
        <p><strong>Tournaments</strong> opened on December 27, 2026 with two competitive tracks: a <strong>Weekly Bracket</strong> (~20-minute timed run against a bracket field scored on total damage dealt, with top solo Tournament #2 runs exceeding 375M–450M damage) and a <strong>Monthly Global Board</strong> scored on the highest wave survived. Strong placements are community-linked to unlocking <strong>Houselander (Evo)</strong> (¥1,450 place, ¥20,300 max, 2-unit cap)—an exit-lane Physical/Earth boss finisher that ignores half of enemy resistances and scales up to <strong>+200% damage</strong> as bosses drop below 50% and 25% HP.</p>
        <ul>
          <li><strong>True Damage bypasses Tournament nerfs:</strong> Rotating element/damage modifiers boost some types and nerf others each cycle, but <strong>True Damage</strong> is never reduced—making <a href="/meme-defense/units/raga-adapted/">Raga (Adapted)</a> and <a href="/meme-defense/units/toju-awakened/">Toju (Inverted Spear)</a> the safest tournament cores every week.</li>
          <li><strong>Weekly Bracket vs Global Wave strategy:</strong> For the 20-minute damage bracket, concentrate upgrades into one boosted carry + buffers (Dancing Girl with Origin/Regent, Ultra Knight, Electro Wizard) and use speed-ups; for the monthly wave board, add survival, slows (Chad / Sorceress Hex), and Doom suppression against Explosive/NUKE enemies.</li>
          <li><strong>Solo entries work:</strong> Top public bracket scores are posted solo, so you can optimize placement timing and macro loops without waiting for a 4-player lobby. See our <a href="/meme-defense/summon-rates-and-teams/#best-teams">5 Best Team Lineups</a> for ready-to-run Raid and Tournament squads.</li>
        </ul>
      </div>
    </section>

    <section id="jjk-raid" class="md-section">
      <h2>Cursed Beach (JJK) Raid Act 3 &amp; Weekly Raid Shop Stock</h2>
      <div class="prose">
        <p><strong>Cursed Beach Act 3 (<em>Pulling the Strings</em>, 25 waves)</strong> drops base <strong>Raga</strong> (1% Normal / 2% Hard, 300-win raid pity) and <strong>Adapted Wheel</strong> (3% Normal / 6% Hard, 55-win pity), plus <strong>100–125 Raid Coins on Normal</strong> (~400K Boss HP) or <strong>200–250 Raid Coins on Hard</strong> (~1.2M–1.5M Boss HP). There is no weekly cap on raid entries; the weekly limit is the <strong>Raid Shop restock</strong> (50 Trait Shards at 50 Coins each = 2,500 Coins, 15 Cursed Fingers at 150 Coins each, plus evolution items like <strong>Six Eyes</strong> for Gowjo and <strong>Inverted Spear of Heaven</strong> for Toju).</p>
        <ol>
          <li><strong>Pick Hard whenever it takes under 2x Normal time:</strong> Buying out all 50 weekly Trait Shards (2,500 Raid Coins) requires roughly <strong>20–25 Normal runs</strong> or <strong>10–13 Hard runs</strong>, while Hard also doubles both Raga and Adapted Wheel odds.</li>
          <li><strong>Bring two Mr. B.E.S.T. farms:</strong> Take both to Upgrade 2 before maxing either (7,000 Yen/wave combined maxed) and keep one unit near the back path for enemies that stand back up invisible.</li>
          <li><strong>Buy priority order in Raid Shop:</strong> Grab evolution items first if you own the base unit (Six Eyes / Inverted Spear), then clear all 50 weekly Trait Shards, then spend leftover Coins on Cursed Fingers. See our full <a href="/meme-defense/units/raga-adapted/">Raga (Adapted) Build &amp; Raid Guide</a>.</li>
        </ol>
      </div>
      {fig("/assets/meme-defense/frames/raid-shop.webp", "Meme Defense Raid Shop NPC displaying 50 of 50 weekly Trait Shards stock and restock countdown timer")}
    </section>

    <section id="jupiter-2011" class="md-section">
      <h2>2011 Jupiter Incident Event: 13,000 Reported Gems, Base CaseOh &amp; Takeout</h2>
      <div class="prose">
        <p>The 20-wave <strong>2011 Jupiter Incident</strong> event is the best mid-to-endgame bridge in Release 1.0: community quest logs report <strong>13,000 total Gems</strong> across its event quests while dropping base <strong>CaseOh</strong> at a 2% base rate (with a separate pity counter) and <strong>Takeout</strong> at 5% to craft <strong>CaseOh (Supermassive)</strong>. Note two critical stage rules: <strong>Key enemies are immune to Physical damage</strong> (so lead with Magical/True carries like <a href="/meme-defense/units/67-kid/">67 Kid</a> and Sorceress Hex and spread placements slightly), and once unlocked, <strong>CaseOh gains +25% bonus damage and faster attacks inside Jupiter 2011</strong>. Read the full hairpin placement and ¥51,700 economy breakdown in our <a href="/meme-defense/units/caseoh-supermassive/">CaseOh Build &amp; Jupiter 2011 Solo Guide</a>.</p>
      </div>
      {fig("/assets/meme-defense/frames/challenges-portal.webp", "Meme Defense Challenges and event portal entrance in the lobby used for Evolution Essences, Gems, and hourly shards")}
    </section>

    <section id="weekly-schedule" class="md-section">
      <h2>Optimal Hourly, Daily &amp; Weekly Farm Loop</h2>
      <div class="card-grid">
        <div class="info-card">
          <h3>Every Hour &amp; Every 3 Hours</h3>
          <p>Clear the <strong>Hourly Challenge</strong> (1–2 Trait Shards + Essences), immediately inspect the <strong>Bazaar Gold Shop</strong> for restocked shards/Possibility Fragments, and join the <strong>Hourly Invasion</strong> every 3 hours for an easy guaranteed shard.</p>
        </div>
        <div class="info-card">
          <h3>Weekly Restock Checklist</h3>
          <p>Complete <strong>Weekly Challenges</strong> (5,000–7,500 Gems per clear), craft all Daily/Weekly <strong>Possibility Fragments</strong> into Trait Shards, and earn 2,500 Raid Coins (~20–25 Normal or ~10–13 Hard Act 3 runs) to buy out all 50 weekly Raid Shop shards.</p>
        </div>
        <div class="info-card">
          <h3>Overnight Time Chamber AFK</h3>
          <p>Whenever stepping away from your PC, park in the Time Chamber for 3-minute payouts. Compare F2P vs VIP yields in our <a href="/meme-defense/traits-farming/?preset=overnight-f2p#time-chamber">8h F2P Preset</a> or <a href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">8h VIP Preset</a>.</p>
        </div>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Rift, Raids & Bosses Guide — Meme Defense",
        desc="Meme Defense endgame guide: Meme Rift Floor 10 Flowery modifiers, JJK Raid 1% Raga & 50/wk Shards, Jupiter 2011 13K Gems, and Hourly Invasions.",
        canonical=f"{SITE}{BASE}meme-rift-and-raids/",
        body_cls="meme-defense-guide",
        data_format="location",
        content=content,
        og_image="/assets/meme-defense/frames/meme-rift-floors.webp",
        include_tools=False,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_traits_farming(data, active_codes, shell):
    gems_sum, shards_sum = sum_code_rewards(active_codes)
    codes_payout_cell = (
        f"{gems_sum:,} Gems + {shards_sum} Trait Shards ({len(active_codes)} active)"
        if active_codes
        else "0 active codes currently listed"
    )
    trait_rows = "".join(
        f'<tr id="trait-{escape(t["slug"])}" data-trait="{escape(t["slug"])}" '
        f'data-cat="{escape(t["category"])}" data-trarity="{escape(t["rarity"])}">'
        f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(t["icon"])}'
        f'<div><strong>{escape(t["name"])}</strong><br><small style="color:var(--muted);">{escape(t["category"])} · Cap {escape(t["cap"])}</small></div></div></td>'
        f'<td><span class="badge {t["tier_class"]}">{escape(t["tier"])}</span></td>'
        f'<td><span class="badge {t["rarity_class"]}">{escape(t["rarity"])}</span><br><small>{escape(t["rate"])} · Pity {escape(t["pity"])}</small></td>'
        f'<td>{escape(t["effect"])}</td>'
        f'<td>{escape(t["best_for"])}</td>'
        f'<td>{escape(t["notes"])}</td>'
        f'</tr>'
        for t in data["traits"]
    )

    tc_rows = "".join(
        f'<tr><td><strong>{escape(r["reward"])}</strong></td><td>{escape(r["qty"])}</td><td>{escape(r["standard"])}</td><td>{escape(r["vip"])}</td><td>{escape(r["use"])}</td></tr>'
        for r in data["time_chamber_drops"]
    )

    calc_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "Meme Defense Time Chamber AFK Drop Calculator",
        "url": f"{SITE}{BASE}traits-farming/#time-chamber",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }

    faq_items = [
        ("How many traits are in Meme Defense and how does Trait Pity work?",
         "Meme Defense features 49 total traits (8 Mythical, 13 Legendary, 7 Epic, and 21 Rare) split across three Trait Index tabs: 17 Attack, 16 Farm, and 16 Buff. Every trait has its own pity bar inside Trait Index—top thresholds include 3,000 rolls for Meme God and 1,500 rolls each for Midas and Origin."),
        ("Should you keep Force III or Adaptation on a DPS carry?",
         "Pick based on match length. Force III (7.0% chance) gives +20% damage from wave 1, making it stronger on short Story Acts and Hourly Challenges. Adaptation (1.5% chance) grants +50% EXP and stacks +3% DMG, +3% Range, and -1% SPA per wave up to 10 stacks (+30% DMG / +30% Range / -10% SPA), passing Force III at stack 7 (+21% DMG) on Raids and Infinite runs."),
        ("How do Wealth, Financier, Stakeholder, and Midas compare for farms?",
         "Over equal-payout waves, Financier (1.1%, +100% every 5th wave) averages +20% extra Yen per wave, whereas Wealth (4.0%) pays a steady +25% every wave and rolls nearly four times more often. Stakeholder (0.5%) banks 20% and pays out with a +55% bonus every 3 waves, while Midas (0.1%) dominates all three with +35% Yen, 8% wave-end spending refunds, and -7% upgrade costs."),
        ("Is Guardian worth keeping in Slot 1 on a DPS unit?",
         "No. Guardian (Legendary, 3.0%) only grants +1 base health on placement and does not stack or renew. Lock Force III (+20% DMG), Adaptation, Knight, or Ether in Slot 1 for DPS carries, and reserve Slot 2 for safely chasing Meme God or Emperor."),
        ("What is the fastest free way to farm Trait Shards in Meme Defense?",
         "Claim Unit Index milestones (300+ total rerolls), buy all 50 weekly Trait Shards from the Raid Shop (2,500 Raid Coins: roughly 20–25 Normal or 10–13 Hard Act 3 clears), finish the 30-Day Calendar (50 Trait Shards on the final day), craft Daily/Weekly Possibility Fragments, and park overnight in the Time Chamber."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Traits, Trait Shards &amp; Time Chamber Calculator</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">49 Traits + AFK Calc</span></p>
      <p class="lead">Filter all 8 Mythical and 6 core Legendary traits across Attack, Farm, and Buff categories (exact roll odds, placement caps &amp; 3,000/1,500 Trait Pity), farm 300+ free Trait Shards, and calculate Time Chamber AFK yields below. Looking for 16-tier Stat Grades (67 down to F)? Open our <a href="/meme-defense/stats-and-stat-cubes/">Stat Grades &amp; DPS Calculator &rarr;</a></p>
    </header>

    <section id="time-chamber" class="answer-box" aria-labelledby="tc-calc-heading">
      <span class="answer-kicker">Interactive Tool · Exact 3-Minute Drop Math</span>
      <h2 id="tc-calc-heading" style="margin-top:6px;">Time Chamber AFK Drop &amp; Luck Calculator</h2>
      <p>Pick a quick preset or enter any AFK length (3 to 43,200 minutes) and VIP pass status (+25% luck). Outputs separate <strong>guaranteed Gems</strong> (100% per 3-minute drop), <strong>expected average quantities</strong> (Stat Cubes &amp; Trait Shards), and <strong>cumulative independent-roll odds</strong> for Shiny Dexter/Butcher and Cool Kid (assuming fixed Dec 23 launch-week rates and remaining Cool Kid stock).</p>
      <div class="preset-strip" role="group" aria-label="Time Chamber quick presets">
        <span class="preset-strip-label">Quick Presets:</span>
        <button type="button" class="preset-btn tc-preset-btn" data-preset="1h-f2p" aria-pressed="false">1h F2P</button>
        <button type="button" class="preset-btn tc-preset-btn is-active" data-preset="3h-f2p" aria-pressed="true">3h Standard</button>
        <button type="button" class="preset-btn tc-preset-btn" data-preset="overnight-f2p" aria-pressed="false">8h Overnight F2P</button>
        <button type="button" class="preset-btn tc-preset-btn" data-preset="overnight-vip" aria-pressed="false">8h Overnight VIP</button>
        <button type="button" class="preset-btn tc-preset-btn" data-preset="dexter-hunt" aria-pressed="false">24h VIP Dexter</button>
        <button type="button" class="preset-btn tc-preset-btn" data-preset="coolkid-grind" aria-pressed="false">72h VIP Cool Kid</button>
      </div>
      <form id="tc-calc-form" class="filter-bar" action="#time-chamber">
        <div class="filter-field">
          <label for="tc-minutes">AFK Minutes (3 min = 1 drop)</label>
          <input id="tc-minutes" type="number" min="3" max="43200" step="3" value="180">
        </div>
        <div class="filter-field">
          <label for="tc-vip">VIP Game Pass (+25% Luck)</label>
          <select id="tc-vip">
            <option value="standard">Standard (No VIP)</option>
            <option value="vip">VIP Pass Active (299 Robux)</option>
          </select>
        </div>
      </form>
      <div class="tool-share-row">
        <p id="tc-out-note" aria-live="polite" style="font-size:0.88rem;color:var(--muted);margin:0;flex:1;min-width:220px;">Calculated for 180 min [3h Standard] (60 drops, Standard non-VIP). Model assumes fixed, independent 3-minute launch-week rates (Dec 23, 2026); Cool Kid odds apply only while limited stock remains.</p>
        <div class="share-url-controls">
          <input id="tc-share-url" class="share-url-input" type="text" readonly value="{SITE}{BASE}traits-farming/?preset=3h-f2p#time-chamber" aria-label="Shareable Time Chamber preset URL">
          <button type="button" id="tc-copy-link" class="btn-secondary">Copy Preset Link</button>
        </div>
      </div>
      <div class="calc-grid">
        <div class="calc-card"><p class="calc-label">Total AFK Drops</p><p id="tc-out-drops" class="calc-val">60</p><p class="calc-sub">1 roll every 3 minutes</p></div>
        <div class="calc-card"><p class="calc-label">Guaranteed Gems</p><p id="tc-out-gems" class="calc-val">600 (+180)</p><p class="calc-sub">100% · 10 base + 3 table row</p></div>
        <div class="calc-card"><p class="calc-label">Expected Stat Cubes</p><p id="tc-out-cubes" class="calc-val">3.00</p><p class="calc-sub">Expected avg · 5.00% std / 6.25% VIP</p></div>
        <div class="calc-card"><p class="calc-label">Expected Trait Shards</p><p id="tc-out-shards" class="calc-val">1.80</p><p class="calc-sub">Expected avg · 3.00% std / 3.75% VIP</p></div>
        <div class="calc-card"><p class="calc-label">Shiny Dexter Odds (&ge;1)</p><p id="tc-out-dexter" class="calc-val">0.48%</p><p class="calc-sub">Independent roll · 1/12,500 std · 1/10,000 VIP</p></div>
        <div class="calc-card"><p class="calc-label">Cool Kid Odds (&ge;1)</p><p id="tc-out-cool" class="calc-val">0.060%</p><p class="calc-sub">Stock-dependent · 1/100,000 std · 1/80,000 VIP</p></div>
      </div>
    </section>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#traits-table">All 8 Mythical &amp; 6 Legendary Traits</a>
      <a href="#trait-pity">Filter, Slot 2 &amp; Pity Rules</a>
      <a href="#farming-routes">Free Trait Shards &amp; 30-Day Calendar</a>
      <a href="#curses-transfer">Cursed Fingers, Stat Grades &amp; Transfers</a>
      <a href="#tc-rates">Time Chamber Drop Table</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="traits-table" class="md-section">
      <h2>Mythical &amp; Core Legendary Traits Database (49-Trait System)</h2>
      <div class="prose">
        <p>The in-game <strong>Trait Index</strong> organizes <strong>49 total traits</strong> across four rarities (<strong>8 Mythical, 13 Legendary, 7 Epic, 21 Rare</strong>) and three role tabs (<strong>17 Attack, 16 Farm, 16 Buff</strong>). Together, the top four Mythical Attack traits (Meme God, Emperor, Ether, Knight) add up to a <strong>2.0%</strong> combined roll rate; Midas + Stakeholder combine for <strong>0.6%</strong> on farms.</p>
      </div>
      <div class="preset-strip" role="group" aria-label="Quick trait filter presets">
        <span class="preset-strip-label">Filter Traits:</span>
        <button type="button" class="preset-btn trait-preset-btn is-active" aria-pressed="true">All {len(data["traits"])} Core</button>
        <button type="button" class="preset-btn trait-preset-btn" data-trarity="Mythical" aria-pressed="false">All 8 Mythicals</button>
        <button type="button" class="preset-btn trait-preset-btn" data-cat="Attack" aria-pressed="false">Attack / DPS</button>
        <button type="button" class="preset-btn trait-preset-btn" data-cat="Farm" aria-pressed="false">Farm / Yen</button>
        <button type="button" class="preset-btn trait-preset-btn" data-cat="Buff" aria-pressed="false">Buff / Support</button>
      </div>
      <div class="filter-bar" role="search" aria-label="Filter Meme Defense traits">
        <div class="filter-field">
          <label for="trait-search">Search Trait, Effect or Unit</label>
          <input id="trait-search" type="search" placeholder="Meme God, Midas, Origin, Knight, DoT...">
        </div>
        <div class="filter-field">
          <label for="trait-cat">Trait Index Tab</label>
          <select id="trait-cat">
            <option value="all">All Categories</option>
            <option value="Attack">Attack (17 in Index)</option>
            <option value="Farm">Farm (16 in Index)</option>
            <option value="Buff">Buff (16 in Index)</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="trait-rarity">Rarity</label>
          <select id="trait-rarity">
            <option value="all">All Rarities</option>
            <option value="Mythical">Mythical (8 Total)</option>
            <option value="Legendary">Legendary (Core 6)</option>
          </select>
        </div>
      </div>
      <div class="filter-meta">
        <span id="trait-count" aria-live="polite">Showing {len(data["traits"])} of {len(data["traits"])} core Mythical &amp; Legendary traits</span>
        <div class="share-url-controls">
          <input id="trait-share-url" class="share-url-input" type="text" readonly value="{SITE}{BASE}traits-farming/#traits-table" aria-label="Shareable trait filter URL">
          <button type="button" id="trait-copy-link" class="btn-secondary">Copy Trait Filter Link</button>
          <button type="button" id="trait-reset" class="btn-secondary">Reset</button>
        </div>
      </div>
      <div class="table-wrap">
        <table id="traits-data-table" class="data-table">
          <thead><tr><th>Trait &amp; Tab</th><th>Tier</th><th>Rarity, Odds &amp; Pity</th><th>Exact Effect (Community-Reported)</th><th>Best Units</th><th>Positioning &amp; Keep Verdict</th></tr></thead>
          <tbody>
            {trait_rows}
            <tr id="traits-empty-row" hidden><td colspan="6">No traits match those filters. Click Reset to view all {len(data["traits"])} core Mythical and Legendary traits.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="trait-pity" class="md-section">
      <h2>Trait Wishes Filter, Slot 2 Protection &amp; Pity Thresholds</h2>
      <div class="card-grid">
        <div class="info-card">
          <h3>Lock Targets in Filter First</h3>
          <p>Before spending shards on Trait Wishes, open <strong>Filter</strong> and lock every keeper trait (Meme God, Emperor, Knight, Ether, Midas, Origin, or Regent). Locked traits automatically halt rerolling so you never roll past a 0.1% hit.</p>
        </div>
        <div class="info-card">
          <h3>Per-Trait Pity Bars</h3>
          <p>Every trait tracks its own pity counter inside <strong>Trait Index</strong>: <strong>Meme God guarantees at 3,000</strong> rolls, while <strong>Midas and Origin guarantee at 1,500</strong> rolls each. Always evolve your unit before burning pity progress.</p>
        </div>
        <div class="info-card">
          <h3>Role-Exact Spacing Rules</h3>
          <p><strong>Emperor</strong> needs fewer than 4 allies in range for its +75% DMG passive (best on exit-lane Houselander, bad on clustered <a href="/meme-defense/units/67-kid/">67 Kid</a>). <strong>Knight</strong> stacks +5% Range per nearby Knight unit (up to 2 stacks). <strong>Origin</strong> &amp; <strong>Regent</strong> belong on Battle Pass Lv 25 <strong>Dancing Girl</strong>.</p>
        </div>
      </div>
    </section>

    <section id="farming-routes" class="md-section">
      <h2>Best Free Trait Shards &amp; Gem Farming Routes</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Source</th><th>Payout</th><th>Cadence</th><th>Action Plan</th></tr></thead>
          <tbody>
            <tr><td><strong>Wiki Unit Index Milestones</strong></td><td>300+ Trait Shards + 6,750+ Gems</td><td>One-time (resets on major updates)</td><td>Collect and evolve cheap Rare/Epic/Legendary units to unlock 10/20/30/32 collection tiers.</td></tr>
            <tr><td><strong>Raid Shop Weekly Stock</strong></td><td>50 Trait Shards + 15 Cursed Fingers</td><td>Weekly restock</td><td>50 Raid Coins/shard (2,500 Coins = ~20–25 Normal or ~10–13 Hard Act 3 runs). See <a href="/meme-defense/meme-rift-and-raids/#jjk-raid">Cursed Beach Raid Guide</a>.</td></tr>
            <tr><td><strong>30-Day Login Calendar</strong></td><td>50 Trait Shards on Final Day + Daily Rewards</td><td>Daily login</td><td>Log in daily even on short sessions; Day 30 alone matches a full week of Raid Shop Trait Shards.</td></tr>
            <tr><td><strong>Possibility Fragments Crafting</strong></td><td>Steady Trait Shards</td><td>Daily &amp; Weekly quests</td><td>Do every Daily and Weekly quest, then craft all Possibility Fragments into Trait Shards inside Summon.</td></tr>
            <tr><td><strong>Jupiter 2011 Event Quests</strong></td><td>13,000 reported Gems + base CaseOh (2% base + separate pity)</td><td>Event duration</td><td>Clear the full <a href="/meme-defense/units/caseoh-supermassive/">Jupiter 2011 quest line</a> and farm Takeout (5%) for CaseOh (Supermassive).</td></tr>
            <tr><td><strong>Weekly &amp; Hourly Challenges</strong></td><td>5,000–7,500 Gems / clear + 1–2 Shards/hr</td><td>Per clear</td><td>Run Hourly Challenges for Essence and shards, then immediately check the Bazaar Gold Shop for restocked shards.</td></tr>
            <tr><td><strong>Hourly Invasion &amp; Level Milestones</strong></td><td>1 Shard / 3 hrs + Gems every 5 lvls</td><td>Every 3 hours / Level up</td><td>Join Hourly Invasions for fast free shards and claim Level Milestones at the lobby NPC.</td></tr>
            <tr><td><strong>Active Promo Codes</strong></td><td>{escape(codes_payout_cell)}</td><td>Per milestone drop</td><td>Check current code status on our <a href="/meme-defense/codes/">Meme Defense Codes</a> page.</td></tr>
          </tbody>
        </table>
      </div>
      {fig("/assets/meme-defense/frames/raid-shop.webp", "Meme Defense Raid Shop NPC showing Stock 50/50 weekly inventory and restock countdown timer")}
      {fig("/assets/meme-defense/frames/challenges-portal.webp", "Meme Defense lobby Challenges portal entrance used to farm evolution Essences, Gems, and hourly Trait Shards")}
    </section>

    <section id="curses-transfer" class="md-section">
      <h2>Cursed Fingers, 16 Stat Grades &amp; Bazaar Transfers</h2>
      <div class="prose">
        <p>Beyond Traits, endgame DPS multiplies through <strong>16 Stat Grades</strong> (from <strong>67</strong> at 0.15% [+20–22% DMG, -10–12% SPA] down to <strong>F</strong>) and <strong>Cursed Fingers</strong>. Use our interactive <a href="/meme-defense/stats-and-stat-cubes/">Stat Grades (67–F) &amp; DPS Calculator</a> to compare how S, SSS, and 67 grades stack with Meme God or Knight, then visit the <strong>Stat Transfer</strong> NPC beside the <strong>Bazaar Merchant</strong> to move top DMG/SPA/RNG grades onto your main carries (Trait Transfer works only between copies of the exact same unit).</p>
      </div>
      {fig("/assets/meme-defense/frames/bazaar-merchant-stat-transfer.webp", "Meme Defense lobby Bazaar Gold Shop Merchant dialog standing right beside the Stat Transfer NPC")}
    </section>

    <section id="tc-rates" class="md-section">
      <h2>Launch-Week Time Chamber Drop Table (Dec 23 Capture)</h2>
      <div class="prose">
        <p>Data basis: December 23, 2026 launch-week Time Chamber screen capture archived on {ext("https://memedefense.wiki/updates/time-chamber/", "memedefense.wiki Time Chamber table")}; confirm live odds inside the Time Chamber room after client patches. Cool Kid has a capped supply (39 remaining at launch capture), so its drop chance applies only while limited stock remains available in-game.</p>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Reward</th><th>Qty</th><th>Standard Odds</th><th>VIP (+25% Luck)</th><th>Use</th></tr></thead>
          <tbody>{tc_rows}</tbody>
        </table>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Traits, Trait Shards & Time Chamber Calculator",
        desc="Meme Defense traits tier list (Meme God 0.1%, Emperor, Midas), 300+ free Trait Shard routes, Raid Shop 50/wk stock, and interactive Time Chamber AFK calculator.",
        canonical=f"{SITE}{BASE}traits-farming/",
        body_cls="meme-defense-guide",
        data_format="database",
        content=content,
        og_image="/assets/meme-defense/frames/raid-shop.webp",
        include_tools=True,
        include_ads=True,
        extra_ld=[calc_ld],
    )
    return html, [q for q, _ in faq_items]


def build_stats_and_cubes(data, shell):
    grade_rows = "".join(
        f'<tr>'
        f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(g["icon"])}<span class="badge {g["tier_class"]}">{escape(g["grade"])}</span></div></td>'
        f'<td><strong>{escape(g["dmg_bonus"])}</strong></td>'
        f'<td>{escape(g["spa_bonus"])}</td>'
        f'<td>{escape(g["rng_bonus"])}</td>'
        f'<td>{escape(g["chance"])} <small style="color:var(--muted);">({escape(g["cum_pct"])} cum.)</small></td>'
        f'<td>{escape(g["verdict"])}</td>'
        f'</tr>'
        for g in data["stat_grades"]
    )

    starter_rows = "".join(
        f'<tr><td><strong>{escape(s["unit"])}</strong></td><td>{escape(s["dmg"])}</td><td>{escape(s["spa"])}</td><td>{escape(s["range"])}</td><td><strong>{escape(s["dps"])}</strong></td><td>{escape(s["verdict"])}</td></tr>'
        for s in data["starter_units_dps"]
    )

    calc_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "Meme Defense Stat Grade & DPS Boost Calculator",
        "url": f"{SITE}{BASE}stats-and-stat-cubes/#stat-calc",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }

    faq_items = [
        ("Is Stat Grade 67 better than SSS in Meme Defense?",
         "Yes. Stat Grade 67 sits above SSS at #1 on the 16-grade ladder (67 > SSS > SS > S+ > S > S- > A+ > A > A- > B+ > B > B- > C+ > C > C- > F). On Damage, 67 lands at 0.15% (+20% to +22% DMG, plus -10% to -12% SPA and +10% to +12% Range), making it over five times rarer than SSS (0.80%, +19.2% to +19.9% DMG)."),
        ("What percentage of Stat Cube rolls land A grade or higher?",
         "Grades A through 67 combine for exactly 16.0% of all Damage rolls (A 4%, A+ 3.5%, S- 3%, S 2%, S+ 1.5%, SS 1.05%, SSS 0.8%, and 67 0.15%). The remaining 84% fall between A- and F, which is why stopping at A or S while progressing saves huge stacks of Stat Cubes."),
        ("How does Worthiness and the Stat Potential Filter work?",
         "Worthiness boosts your next Stat Cube roll toward higher grades on the Stat Potential screen. Before running multiple rolls, lock any strong DMG, SPA, or Range grade inside the Stat Potential Filter so big rerolls skip and protect your good lines automatically."),
        ("Why does a slower SPA upgrade still increase DPS in Meme Defense?",
         "DPS equals Damage divided by SPA (Seconds Per Attack). For example, base Gowjo jumps from 4.23K DMG at 5.00s SPA (846 DPS) to 22.5K DMG at 7.30s SPA at Upgrade 7—even though SPA gets slower, his DPS surges to roughly 3,082 (a 3.6x gain) while Range climbs from 20 to 26."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Stat Grades (67–F), Stat Cubes &amp; DPS Calculator</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">16 Stat Grades + DPS Tool</span></p>
      <p class="lead">Simulate exact Damage/SPA DPS across all 16 Stat Grades—from top-tier <strong>67</strong> (0.15%, +20–22% DMG) down to <strong>F</strong>—stack Attack traits, check Stat Cube odds (top 16% vs lower 84%), and protect rolls with Worthiness, Filter, and Bazaar Stat Transfers.</p>
    </header>

    <section id="stat-calc" class="answer-box" aria-labelledby="stat-calc-heading">
      <span class="answer-kicker">Interactive Tool · Zero-Storage URL-Shareable Calculator</span>
      <h2 id="stat-calc-heading" style="margin-top:6px;">Stat Grade &amp; DPS Boost Calculator</h2>
      <p>Pick a verified unit preset or type any unit&apos;s Damage and SPA (Seconds Per Attack), choose a Stat Potential grade (67 down to F) and Attack Trait, and inspect your real DPS gain and average Stat Cubes required.</p>
      <div class="preset-strip" role="group" aria-label="Unit DPS presets">
        <span class="preset-strip-label">Unit Presets:</span>
        <button type="button" class="preset-btn stat-preset-btn is-active" data-preset="gowjo-up7" aria-pressed="true">Gowjo Up7 (S)</button>
        <button type="button" class="preset-btn stat-preset-btn" data-preset="raga-max" aria-pressed="false">Raga Max + Meme God (SSS)</button>
        <button type="button" class="preset-btn stat-preset-btn" data-preset="67kid-up3" aria-pressed="false">67 Kid Up3 + Force III</button>
        <button type="button" class="preset-btn stat-preset-btn" data-preset="67-target" aria-pressed="false">67 Ceiling + Knight</button>
        <button type="button" class="preset-btn stat-preset-btn" data-preset="haruto-start" aria-pressed="false">Round Haruto Starter</button>
      </div>
      <form id="stat-calc-form" class="filter-bar" action="#stat-calc">
        <div class="filter-field">
          <label for="stat-dmg">Base Unit Damage</label>
          <input id="stat-dmg" type="number" min="1" max="10000000" step="1" value="22500">
        </div>
        <div class="filter-field">
          <label for="stat-spa">Base SPA (Seconds)</label>
          <input id="stat-spa" type="number" min="0.2" max="60" step="0.05" value="7.3">
        </div>
        <div class="filter-field">
          <label for="stat-grade">Damage Grade (All 16 Tiers)</label>
          <select id="stat-grade">
            <option value="67">67 (0.15% · +20.0–22.0% DMG)</option>
            <option value="SSS">SSS (0.80% · +19.2–19.9% DMG)</option>
            <option value="SS">SS (1.05% · +18.5–19.1% DMG)</option>
            <option value="S+">S+ (1.50% · +17.8–18.4% DMG)</option>
            <option value="S" selected>S (2.00% · +17.0–17.7% DMG)</option>
            <option value="S-">S- (3.00% · +15.8–16.9% DMG)</option>
            <option value="A+">A+ (3.50% · +14.8–15.9% DMG)</option>
            <option value="A">A (4.00% · +12.5–14.7% DMG)</option>
            <option value="A-">A- (Lower 84% · 0% modeled)</option>
            <option value="B+">B+ (Lower 84% · 0% modeled)</option>
            <option value="B">B (Lower 84% · 0% modeled)</option>
            <option value="B-">B- (Lower 84% · 0% modeled)</option>
            <option value="C+">C+ (Lower 84% · 0% modeled)</option>
            <option value="C">C (Lower 84% · 0% modeled)</option>
            <option value="C-">C- (Lower 84% · 0% modeled)</option>
            <option value="F">F (Lowest · 0% baseline)</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="stat-spagrade">SPA Grade (Independent Roll)</label>
          <select id="stat-spagrade">
            <option value="none" selected>Base / Unverified Band (0%)</option>
            <option value="SSS">SSS SPA (-9.6% to -9.9% SPA)</option>
            <option value="67">67 SPA (-10.0% to -12.0% SPA)</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="stat-tmod">Optional Attack Trait</label>
          <select id="stat-tmod">
            <option value="none" selected>No Attack Trait</option>
            <option value="force3">Force III (+20% DMG)</option>
            <option value="adaptation">Adaptation Max (+30% DMG, -10% SPA)</option>
            <option value="knight">Knight (+135% DMG, -10% SPA)</option>
            <option value="emperor">Emperor Spaced (+225% DMG, -20% SPA)</option>
            <option value="meme-god">Meme God (+300% DMG, -5% SPA)</option>
          </select>
        </div>
      </form>
      <div class="tool-share-row">
        <p id="stat-out-note" aria-live="polite" style="font-size:0.88rem;color:var(--muted);margin:0;flex:1;min-width:220px;">Formula: DPS = Damage / SPA using DMG Grade S (+17.0–17.7% DMG) + Base / Unverified SPA Grade (0%) + No Attack Trait. Damage and SPA roll independently.</p>
        <div class="share-url-controls">
          <input id="stat-share-url" class="share-url-input" type="text" readonly value="{SITE}{BASE}stats-and-stat-cubes/?preset=gowjo-up7#stat-calc" aria-label="Shareable Stat Grade DPS calculator URL">
          <button type="button" id="stat-copy-link" class="btn-secondary">Copy Calc Link</button>
        </div>
      </div>
      <div class="calc-grid">
        <div class="calc-card"><p class="calc-label">Base DPS</p><p id="stat-out-basedps" class="calc-val">3,082</p><p class="calc-sub">Damage &divide; SPA before rolls</p></div>
        <div class="calc-card"><p class="calc-label">Boosted Hit DMG</p><p id="stat-out-dmg" class="calc-val">26,404</p><p class="calc-sub">Midpoint DMG grade + trait</p></div>
        <div class="calc-card"><p class="calc-label">Effective SPA</p><p id="stat-out-spa" class="calc-val">7.30s</p><p class="calc-sub">Verified SPA grade + trait</p></div>
        <div class="calc-card"><p class="calc-label">Final Boosted DPS</p><p id="stat-out-dps" class="calc-val">3,617</p><p class="calc-sub">Boosted DMG &divide; Effective SPA</p></div>
        <div class="calc-card"><p class="calc-label">Net DPS Gain</p><p id="stat-out-gain" class="calc-val">+17.4%</p><p class="calc-sub">Combined stat + trait lift</p></div>
        <div class="calc-card"><p class="calc-label">Grade Odds (or Better)</p><p id="stat-out-odds" class="calc-val">5.50% (~18 cubes avg)</p><p class="calc-sub">Damage Stat Potential chance</p></div>
      </div>
    </section>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#stat-grades-table">16-Grade Ladder &amp; Exact Odds</a>
      <a href="#dps-examples">Real DPS Examples (Starters &amp; Gowjo)</a>
      <a href="#stat-cubes">Stat Cubes, Worthiness &amp; Transfer</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="stat-grades-table" class="md-section">
      <h2>All 16 Stat Grades Ladder &amp; Top-8 Exact Chances</h2>
      <div class="prose">
        <p>Every individual copy of a unit rolls independent letter grades for <strong>Damage</strong>, <strong>SPA</strong>, and <strong>Range</strong> inside the <strong>Stat Potential</strong> menu. From best to worst, the 16-grade ladder runs: <strong>67 &gt; SSS &gt; SS &gt; S+ &gt; S &gt; S- &gt; A+ &gt; A &gt; A- &gt; B+ &gt; B &gt; B- &gt; C+ &gt; C &gt; C- &gt; F</strong>. Grades <strong>A through 67 represent 16.0%</strong> of Damage rolls; the remaining <strong>84.0%</strong> land between A- and F.</p>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Grade</th><th>Damage Bonus</th><th>SPA Reduction</th><th>Range Bonus</th><th>Roll Chance (Cum.)</th><th>Keep / Reroll Verdict</th></tr></thead>
          <tbody>{grade_rows}</tbody>
        </table>
      </div>
      {fig("/assets/meme-defense/frames/unit-upgrade-panel.webp", "Meme Defense in-match unit panel showing individual DMG, SPA, and RNG stat grades alongside upgrade controls", eager=True)}
    </section>

    <section id="dps-examples" class="md-section">
      <h2>How Damage, SPA &amp; Range Translate Into Real DPS</h2>
      <div class="prose">
        <p>Never judge a unit by raw hit size or attack speed alone—always compute <strong>DPS = Damage &divide; SPA</strong>. Below are the exact launch numbers for all three starter units (10 Range each) and base Gowjo from Base to Upgrade 7:</p>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Starter Unit</th><th>Damage</th><th>SPA</th><th>Range</th><th>Approx. DPS</th><th>Starter Pick Verdict</th></tr></thead>
          <tbody>{starter_rows}</tbody>
        </table>
      </div>
      <div class="table-wrap" style="margin-top:14px;">
        <table class="data-table">
          <thead><tr><th>Gowjo (Base) Stage</th><th>Upgrade Cost</th><th>Damage</th><th>SPA</th><th>Range</th><th>Approx. DPS</th></tr></thead>
          <tbody>
            <tr><td><strong>Base Placement</strong></td><td>¥1,450</td><td>4,230 (4.23K)</td><td>5.00s</td><td>20.0</td><td><strong>~846 DPS</strong></td></tr>
            <tr><td><strong>Upgrade 7</strong></td><td>¥5,550</td><td>22,500 (22.5K)</td><td>7.30s</td><td>26.0</td><td><strong>~3,082 DPS (+264% vs Base)</strong></td></tr>
          </tbody>
        </table>
      </div>
      {fig("/assets/meme-defense/frames/summon-stats-hall.webp", "Meme Defense Summon and Stat Potential hall where players spend Stat Cubes and inspect DMG, SPA, and Range grades")}
    </section>

    <section id="stat-cubes" class="md-section">
      <h2>Stat Cubes, Worthiness, Filter Locking &amp; Bazaar Stat Transfers</h2>
      <div class="card-grid">
        <div class="info-card">
          <h3>1. Lock Good Grades in Filter First</h3>
          <p>Inside <strong>Stat Potential</strong>, open the Filter and mark any S, SS, SSS, or 67 line before running multiple Stat Cubes so big rerolls automatically skip protected stats.</p>
        </div>
        <div class="info-card">
          <h3>2. Spend Cubes Only on Permanent Copies</h3>
          <p>Each duplicate copy holds its own stat grades. Wait until you evolve <a href="/meme-defense/units/67-kid/">67 Kid</a>, <a href="/meme-defense/units/raga-adapted/">Raga</a>, <a href="/meme-defense/units/gowjo-limitless/">Gowjo</a>, or <a href="/meme-defense/units/toju-awakened/">Toju</a>, and use <strong>Worthiness</strong> to bias rolls toward upper tiers.</p>
        </div>
        <div class="info-card">
          <h3>3. Transfer Spare S/SSS Rolls via Bazaar NPC</h3>
          <p>Pulled an SSS or 67 stat on a spare Epic or Rare? Walk to the <strong>Stat Transfer NPC</strong> beside the Bazaar Merchant to move top DMG/SPA/RNG grades onto your endgame carry (unlike Trait Transfer, Stat Transfer works across different units).</p>
        </div>
      </div>
      <div class="preset-strip" aria-label="Related calculator and trait links">
        <span class="preset-strip-label">Next Upgrade Tools:</span>
        <a class="preset-link" href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">Farm Stat Cubes (5% / 6.25% VIP)</a>
        <a class="preset-link" href="/meme-defense/traits-farming/?cat=Attack&amp;trarity=Mythical#traits-table">Compare Mythical Attack Traits</a>
        <a class="preset-link" href="/meme-defense/units/raga-adapted/">Raga (Adapted) Build</a>
        <a class="preset-link" href="/meme-defense/units/gowjo-limitless/">Gowjo (Limitless) Build</a>
      </div>
      {fig("/assets/meme-defense/frames/bazaar-merchant-stat-transfer.webp", "Meme Defense Bazaar Merchant standing right beside the Stat Transfer NPC used to move SSS and 67 grades onto main carries")}
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Stat Grades (67–F), Cubes & DPS Calculator",
        desc="Meme Defense Stat Grades guide & DPS calculator: 16 grades from 67 (0.15%, +20-22% DMG) to F, Stat Cubes, Worthiness, Filter locking, and Bazaar transfers.",
        canonical=f"{SITE}{BASE}stats-and-stat-cubes/",
        body_cls="meme-defense-guide",
        data_format="database",
        content=content,
        og_image="/assets/meme-defense/frames/summon-stats-hall.webp",
        include_tools=True,
        include_ads=True,
        extra_ld=[calc_ld],
    )
    return html, [q for q, _ in faq_items]


def build_summon_teams(data, active_codes, shell):
    rate_rows = "".join(
        f'<tr>'
        f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(r["icon"])}<span class="badge {r["rarity_class"]}">{escape(r["rarity"])}</span></div></td>'
        f'<td><strong>{escape(r["rate"])}</strong></td>'
        f'<td>{escape(r["pity"])}</td>'
        f'<td>{escape(r["dup_gold"])}</td>'
        f'<td>{escape(r["notes"])}</td>'
        f'</tr>'
        for r in data["summon_rates"]
    )

    team_cards = "".join(
        f'<article class="info-card">'
        f'<div class="task-kicker">{escape(tm["stage"])}</div>'
        f'<h3>{escape(tm["name"])}</h3>'
        f'<p><strong>Lineup:</strong> {escape(tm["core"])}</p>'
        f'<p style="margin-top:6px;">{escape(tm["why"])}</p>'
        f'<p style="margin-top:8px;"><a href="{escape(tm["link"], quote=True)}">Open core build &rarr;</a></p>'
        f'</article>'
        for tm in data["team_templates"]
    )

    calc_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "Meme Defense Summon Pity & Gem Budget Calculator",
        "url": f"{SITE}{BASE}summon-rates-and-teams/#summon-calc",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }

    faq_items = [
        ("How much does a 50-pull summon cost in Meme Defense?",
         "The Standard Banner costs 50 Gems per single summon (2,500 Gems for a 50-pull), or 45 Gems per summon with the VIP Pass (2,250 Gems for a 50-pull). Summon Tickets count as 50 Gems each and can be bought in the Bazaar for 2,500 Gold."),
        ("How does Choose Mythical work on the Summon Banner?",
         "Press Choose Mythical on the banner before pulling so any Mythical drop goes directly to your selected unit (such as 67 Kid or Lazybones). Switching your target triggers a 12-hour cooldown, so lock your pick before starting a Gem session."),
        ("How do you unlock Dancing Girl in Meme Defense?",
         "Dancing Girl is unlocked for free at Battle Pass Level 25 (with a Shiny variant on the Premium Pass). She reduces upgrade costs, buffs allies, boosts Mr. B.E.S.T. by +1,000 Yen within 10 studs, and is the #1 carrier for Origin or Regent traits."),
        ("How do you get Butcher (Cold Killer / formerly Dexter Morgan) fast?",
         "Reach 50,000 kills on The Bay Butcher event pass for the free Tier 10 unlock (100,000 kills for the Human Heart Cold Killer evolution; the 399-Robux Dexter Mini-Pass only adds a Premium reward row). Farm Happy Home Act 1 on Auto Play with AoE carries like 67 Kid, Pop King, or Jogu (~7 hours focused) and verify the live event end timer."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Summon Rates, Pity Calculator &amp; Best Teams</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Summon Math + 5 Lineups</span></p>
      <p class="lead">Calculate exact pulls, Legendary/Mythical pity progress, and duplicate Gold refunds from your Gems and Summon Tickets (50 vs 45 VIP), lock in <strong>Choose Mythical</strong> before pulling, and copy 5 role-balanced team lineups plus the 50K-kill <strong>Bay Butcher</strong> route.</p>
    </header>

    <section id="summon-calc" class="answer-box" aria-labelledby="summon-calc-heading">
      <span class="answer-kicker">Interactive Tool · Zero-Storage Gem Budget Planner</span>
      <h2 id="summon-calc-heading" style="margin-top:6px;">Summon Pulls, Pity &amp; Duplicate Gold Calculator</h2>
      <p>Enter your current Gems, Summon Tickets (2,500 Gold in Bazaar), and VIP Pass status (45 vs 50 Gems/pull). Estimates use community-reported Standard Banner rates (~1/100 Legendary, ~1/400 Mythical) and duplicate sell prices (50 Gold Rare / 200 Gold Epic).</p>
      <div class="preset-strip" role="group" aria-label="Summon budget presets">
        <span class="preset-strip-label">Quick Budgets:</span>
        <button type="button" class="preset-btn summon-preset-btn is-active" data-spreset="50pull-f2p" aria-pressed="true">50-Pull F2P (2.5K)</button>
        <button type="button" class="preset-btn summon-preset-btn" data-spreset="50pull-vip" aria-pressed="false">50-Pull VIP (2.25K)</button>
        <button type="button" class="preset-btn summon-preset-btn" data-spreset="jupiter-13k" aria-pressed="false">Jupiter 13K + 5 Tickets</button>
        <button type="button" class="preset-btn summon-preset-btn" data-spreset="mythic-pity" aria-pressed="false">500-Pull Mythic Pity</button>
      </div>
      <form id="summon-calc-form" class="filter-bar" action="#summon-calc">
        <div class="filter-field">
          <label for="sum-gems">Gems to Spend</label>
          <input id="sum-gems" type="number" min="0" max="5000000" step="50" value="2500">
        </div>
        <div class="filter-field">
          <label for="sum-tickets">Summon Tickets (1 = 1 Pull)</label>
          <input id="sum-tickets" type="number" min="0" max="10000" step="1" value="0">
        </div>
        <div class="filter-field">
          <label for="sum-vip">VIP Banner Discount</label>
          <select id="sum-vip">
            <option value="standard" selected>Standard F2P (50 Gems/pull)</option>
            <option value="vip">VIP Pass (45 Gems/pull)</option>
          </select>
        </div>
      </form>
      <div class="tool-share-row">
        <p id="sum-out-note" aria-live="polite" style="font-size:0.88rem;color:var(--muted);margin:0;flex:1;min-width:220px;">Calculated at 50 Gems/pull (Standard F2P) + 0 Summon Tickets. Verify live banner counters in-game before pulling.</p>
        <div class="share-url-controls">
          <input id="summon-share-url" class="share-url-input" type="text" readonly value="{SITE}{BASE}summon-rates-and-teams/?spreset=50pull-f2p#summon-calc" aria-label="Shareable Summon budget URL">
          <button type="button" id="summon-copy-link" class="btn-secondary">Copy Budget Link</button>
        </div>
      </div>
      <div class="calc-grid">
        <div class="calc-card"><p class="calc-label">Total Pulls</p><p id="sum-out-pulls" class="calc-val">50</p><p class="calc-sub">Gem pulls + Tickets</p></div>
        <div class="calc-card"><p class="calc-label">Leftover Gems</p><p id="sum-out-left" class="calc-val">0 Gems</p><p class="calc-sub">Remainder after pulls</p></div>
        <div class="calc-card"><p class="calc-label">Legendary Pity (~50)</p><p id="sum-out-leg" class="calc-val">1x (50/50)</p><p class="calc-sub">Community-reported 50 pity</p></div>
        <div class="calc-card"><p class="calc-label">Mythical Pity (~500)</p><p id="sum-out-myth" class="calc-val">10.0% (50/500)</p><p class="calc-sub">Community-reported 500 pity</p></div>
        <div class="calc-card"><p class="calc-label">Raw Mythical Odds (&ge;1)</p><p id="sum-out-mythodds" class="calc-val">11.8%</p><p class="calc-sub">Before pity (~1/400 base)</p></div>
        <div class="calc-card"><p class="calc-label">Est. Duplicate Gold</p><p id="sum-out-gold" class="calc-val">~4,868 Gold</p><p class="calc-sub">66.7% Rare (50G) + 32.0% Epic (200G) = ~97.35G/pull</p></div>
      </div>
    </section>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#summon-rates-table">Banner Rates, Pity &amp; Luck Potions</a>
      <a href="#best-teams">5 Best Team Templates</a>
      <a href="#butcher-event">Bay Butcher 50K / 100K Kill Route</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="summon-rates-table" class="md-section">
      <h2>Summon Banner Rates, Pity Counters &amp; Luck Potions</h2>
      <div class="prose">
        <p>Featured units rotate every hour inside the lobby <strong>Summon</strong> area. Always press <strong>Choose Mythical</strong> before spending Gems (switching locks for <strong>12 hours</strong>), drink standard <strong>Luck Potions (x1.2)</strong> right after an hourly refresh (or <strong>Ultra Luck Potions x1.35</strong> for 30-minute 50-pull bursts), and buy <strong>Summon Tickets</strong> from the Bazaar for 2,500 Gold to stretch evolution budgets. Shiny pulls (~1–3% base, boosted by Shiny Hunter) are cosmetic collector variants with no confirmed extra damage.</p>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Rarity</th><th>Approx. Rate</th><th>Community-Reported Pity</th><th>Duplicate Value</th><th>Banner Notes</th></tr></thead>
          <tbody>{rate_rows}</tbody>
        </table>
      </div>
      {fig("/assets/meme-defense/frames/summon-stats-hall.webp", "Meme Defense lobby Summon hall where players lock Choose Mythical, spend 50/45 Gems per pull, and convert Tickets", eager=True)}
    </section>

    <section id="best-teams" class="md-section">
      <h2>5 Best Meme Defense Team Lineups (4-Job Rule)</h2>
      <div class="prose">
        <p>Winning squads never stack five pure DPS units—every strong team fills four jobs: <strong>1) Farm</strong> (Mr. B.E.S.T. or Hakuro), <strong>2) Main Carry</strong> (<a href="/meme-defense/units/67-kid/">67 Kid</a>, <a href="/meme-defense/units/raga-adapted/">Raga</a>, <a href="/meme-defense/units/gowjo-limitless/">Gowjo</a>, <a href="/meme-defense/units/toju-awakened/">Toju</a>, or <a href="/meme-defense/units/caseoh-supermassive/">CaseOh</a>), <strong>3) Control / Buffer</strong> (Battle Pass Lv 25 <strong>Dancing Girl</strong>, Sorceress Hex, Chad, Ultra Knight, or Electro Wizard), and <strong>4) Boss / Anti-Resistance Answer</strong> (True Damage or Houselander).</p>
      </div>
      <div class="card-grid">{team_cards}</div>
      {fig("/assets/meme-defense/frames/lobby-hud.webp", "Meme Defense lobby HUD showing Units 6-slot loadout panel, Shop, Summon, and Daily Rewards")}
    </section>

    <section id="butcher-event" class="md-section">
      <h2>The Bay Butcher (Dexter Morgan): 50,000 Kills &amp; 100,000 Human Heart Route</h2>
      <div class="prose">
        <p>The unit previously shown as <strong>Dexter Morgan</strong> is now named <strong>Butcher</strong> inside <strong>The Bay Butcher</strong> kill pass (the 399-Robux Roblox pass keeps the legacy <em>Dexter Mini-Pass</em> name and only adds a Premium reward row—Butcher himself is on the <strong>free track</strong>). Check the live in-game countdown timer (expected to close around January 11, 2027) before committing a long grind:</p>
        <ul>
          <li><strong>Key Kill Milestones:</strong> Tier 6 (5,000) &rarr; Tier 7 (8,000) &rarr; Tier 8 (15,000) &rarr; Tier 9 (25,000) &rarr; <strong>Tier 10 = 50,000 kills (Free Butcher unlock)</strong> &rarr; <strong>100,000 kills = Human Heart</strong> (evolves into <strong>Butcher Cold Killer</strong>, applying Rupture to boost all Physical allies).</li>
          <li><strong>Fastest Farming Map (Happy Home Act 1):</strong> Run short, high-kill-per-minute clears on Auto Play / Macro with full-AoE clearers (<a href="/meme-defense/units/67-kid/">67 Kid</a>, Pop King, Jogu, or CaseOh) rather than high-difficulty boss acts; 4-player parties in 20-player servers share wave clears faster (~7 hours focused for 50K kills).</li>
          <li><strong>Stack Timed Modes:</strong> Hourly Invasions, Daily Challenges, and Weekly Challenges spawn dense enemy waves that count toward Butcher kills while simultaneously paying Gems and Trait Shards.</li>
        </ul>
      </div>
      {fig("/assets/meme-defense/frames/challenges-portal.webp", "Meme Defense lobby Challenges and Event portal used to farm Happy Home kills, Hourly Invasions, and weekly Gems")}
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Summon Rates, Pity Calc & Best Teams",
        desc="Meme Defense summon rates & gem budget calculator (50 vs 45 VIP), Choose Mythical 12h CD, 5 best team lineups with Dancing Girl, and Bay Butcher 50K route.",
        canonical=f"{SITE}{BASE}summon-rates-and-teams/",
        body_cls="meme-defense-guide",
        data_format="database",
        content=content,
        og_image="/assets/meme-defense/frames/summon-stats-hall.webp",
        include_tools=True,
        include_ads=True,
        extra_ld=[calc_ld],
    )
    return html, [q for q, _ in faq_items]


def build_beginners(data, active_codes, shell):
    gems_sum, shards_sum = sum_code_rewards(active_codes)
    no_lvl_codes = [c["code"] for c in active_codes if "15" not in c.get("requirement", "")]
    lv15_codes = [c["code"] for c in active_codes if "15" in c.get("requirement", "")]
    if active_codes and no_lvl_codes:
        code_step = (
            f'Join the {ext(data["group_url"], "Wunderkind Studio Roblox group")} and redeem the {len(active_codes)} current '
            f'<a href="/meme-defense/codes/">Meme Defense codes</a> ({gems_sum:,} Gems + {shards_sum} Trait Shards; '
            f'{", ".join(no_lvl_codes)} works at Level 1).'
        )
    elif active_codes:
        code_step = (
            f'Join the {ext(data["group_url"], "Wunderkind Studio Roblox group")} and redeem the {len(active_codes)} current '
            f'<a href="/meme-defense/codes/">Meme Defense codes</a> ({gems_sum:,} Gems + {shards_sum} Trait Shards).'
        )
    else:
        code_step = (
            f'Join the {ext(data["group_url"], "Wunderkind Studio Roblox group")} and check our '
            f'<a href="/meme-defense/codes/">Meme Defense codes</a> page for the latest milestone drops.'
        )

    lv15_card_text = (
        f"Milestone codes like {' and '.join(lv15_codes)} lock behind Level 15. Pushing Story Acts with Mr. B.E.S.T. and Bunny unlocks those free rewards on day one."
        if lv15_codes
        else "Milestone codes commonly lock behind Level 15. Pushing Story Acts with Mr. B.E.S.T. and Bunny ensures your account qualifies as soon as new codes drop."
    )

    faq_items = [
        ("How much Yen do you lose when selling a unit in Meme Defense?",
         "Selling a placed unit refunds only 30% of the Yen you spent on it. Place fewer strong attackers and upgrade them instead of spamming low-tier fillers."),
        ("How do you turn on Auto Upgrade and Macro in Meme Defense?",
         "Press F during a match to open the Unit Manager and toggle Auto Upgrading, enable Auto Play with Phantom Placing for automatic wave voting and unit placement, and click the gear icon next to Auto Play to set official Macro auto-replay on cleared stages."),
        ("Are third-party Meme Defense auto-farm scripts safe?",
         "No. Third-party executors and keyless scripts risk Roblox account bans. Use the game's built-in Auto Play, Unit Manager auto-upgrade, Macro replay, and Time Chamber AFK room instead."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Beginner&apos;s Guide: First 30 Minutes &amp; Controls</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">New Player Route</span></p>
      <p class="lead">Everything you need to clear Story Acts fast, avoid the 30% Yen sell trap, optimize Mr. B.E.S.T. and your first evolved Mythics, and set up official Auto Play &amp; Macro farming.</p>
    </header>

    <div class="answer-box">
      <span class="answer-kicker">First 30 Minutes Checklist</span>
      <ol>
        <li>{code_step}</li>
        <li><strong>Roll for Mr. B.E.S.T. + cheap Epics:</strong> Spend starter Gems at the Summon hall to get <strong>Mr. B.E.S.T.</strong> (¥550 deploy, #1 cash farm) and a 400-Yen Epic opener like <strong>Bunny</strong>, <strong>Fozzy</strong>, <strong>Baller</strong>, or <strong>Neighbor</strong>.</li>
        <li><strong>Upgrade instead of spamming units:</strong> Selling a unit refunds only <strong>30% of spent Yen</strong>, so place two core attackers and max them before adding fillers.</li>
        <li><strong>Upgrade two Mr. B.E.S.T. copies to Upgrade 2 first:</strong> Click his exclamation quest every 3 waves, place within 10 studs of Dancing Girl (+1,000 Yen bonus) if owned, and note his final ¥4,500 upgrade pays +750 Yen/wave (6-wave break-even).</li>
        <li><strong>Claim Level Milestones &amp; Unit Index rewards:</strong> Visit the Level Milestones NPC every 5 levels and open <strong>Wiki &rarr; Index</strong> for 300+ free Trait Shards and 6,750+ Gems.</li>
        <li><strong>Farm Challenges to evolve 67 Kid and Witch:</strong> Evolve Legendary Witch into <strong>Sorceress (Hex)</strong> (¥12,800 max) and <strong>67 Kid</strong> (¥13,534 upgrades 6–7) before entering Jupiter 2011, Raids, or Meme Rift.</li>
      </ol>
      <div class="preset-strip" aria-label="Beginner tool shortcuts">
        <span class="preset-strip-label">Beginner Tool Shortcuts:</span>
        <a class="preset-link" href="/meme-defense/stats-and-stat-cubes/?preset=haruto-start#stat-calc">Starter Stat DPS Calc</a>
        <a class="preset-link" href="/meme-defense/summon-rates-and-teams/?spreset=50pull-f2p#summon-calc">50-Pull Gem Planner</a>
        <a class="preset-link" href="/meme-defense/units/67-kid/">67 Kid Evo Build</a>
        <a class="preset-link" href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farm Units</a>
        <a class="preset-link" href="/meme-defense/traits-farming/?preset=1h-f2p#time-chamber">1h F2P AFK Calc</a>
        <a class="preset-link" href="/meme-defense/meme-rift-and-raids/">Endgame Boss Roadmap</a>
      </div>
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#combat-rules">Damage Types &amp; Core Loop</a>
      <a href="#starter-trio">Starter Trio DPS &amp; Day 1–7 Plan</a>
      <a href="#starter-math">Early Core Upgrade Math</a>
      <a href="#autoplay">Controls, Unit Manager &amp; Official Macro</a>
      <a href="#early-picks">Early Must-Haves vs Mistakes</a>
      <a href="#midgame-modes">Meme Rift, Raids &amp; Tournaments</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="combat-rules" class="md-section">
      <h2>Core Match Loop &amp; Damage Type Matchups</h2>
      <div class="prose">
        <p>Every stage in Meme Defense pits your six-unit loadout against waves with distinct resistance profiles across three damage types: <strong>Physical</strong> (Baller, Neighbor, Raga), <strong>Magical</strong> (Bunny, Fozzy, 67 Kid, Sorceress Hex), and <strong>True Damage</strong> (Toju Awakened, Lazybones Megalovania). Check enemy resistances before starting a map—bringing pure Physical into a Physical-resistant boss stalls your upgrades fast.</p>
        <p>Inside each match, click any placed unit to inspect its <strong>DMG</strong>, <strong>SPA</strong> (attack interval), <strong>RNG</strong> (range), targeting priority (First / Last / Strongest), and upgrade button. Corner tiles that cover two lane bends multiply your effective DPS far more than chasing a higher rarity placed on a short straightaway.</p>
      </div>
      {fig("/assets/meme-defense/frames/unit-upgrade-panel.webp", "Meme Defense in-match unit panel displaying DMG, SPA, RNG grades, Priority First targeting, Sell value, Upgrade 3/3 Max, and Auto toggle", eager=True)}
      {fig("/assets/meme-defense/frames/summon-stats-hall.webp", "Meme Defense lobby hub connecting the Summon hall and Stats area with quick-access left-side HUD buttons")}
    </section>

    <section id="starter-trio" class="md-section">
      <h2>Starter Unit DPS Pick &amp; First-Week Roadmap (Days 1–7)</h2>
      <div class="prose">
        <p>All three starter units share <strong>10 Range</strong>, but dividing Damage by SPA shows <strong>Round Haruto (~42 DPS)</strong> outperforms Variety (~37 DPS) and Baldy (~37 DPS) despite attacking slowest. Before burning Gems, like and favorite the Roblox game page for free community rewards, and lock <strong>Choose Mythical</strong> on the Standard Banner (12-hour cooldown before changing targets).</p>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Starter Unit</th><th>Damage</th><th>SPA</th><th>Range</th><th>Approx. DPS</th><th>Opening Verdict</th></tr></thead>
          <tbody>{"".join(f'<tr><td><strong>{escape(s["unit"])}</strong></td><td>{escape(s["dmg"])}</td><td>{escape(s["spa"])}</td><td>{escape(s["range"])}</td><td><strong>{escape(s["dps"])}</strong></td><td>{escape(s["verdict"])}</td></tr>' for s in data["starter_units_dps"])}</tbody>
        </table>
      </div>
      <div class="card-grid" style="margin-top:14px;">
        <div class="info-card">
          <h3>Days 1–2: Story Acts &amp; Sandbox</h3>
          <p>Clear early Story maps to hit Account Level 15, test unit ranges and upgrade curves inside <strong>Sandbox</strong> mode risk-free, and never spread upgrades thin across four unevolved fillers—max one carry at a time.</p>
        </div>
        <div class="info-card">
          <h3>Days 3–4: First Evolution Spike</h3>
          <p>Commit to evolving <a href="/meme-defense/units/67-kid/">67 Kid (White Earth 5%)</a> or Legendary Witch into <strong>Sorceress (Hex)</strong>, push Battle Pass Level 25 for free <strong>Dancing Girl</strong>, and keep A or S <a href="/meme-defense/stats-and-stat-cubes/">Stat Grades</a> before burning Stat Cubes.</p>
        </div>
        <div class="info-card">
          <h3>Days 5–7: 4-Player Parties &amp; Raids</h3>
          <p>Join full 20-player servers and form 4-player parties for Hourly Challenges, Jupiter 2011 (13,000 reported quest Gems), and Cursed Beach Raid Act 3. Copy proven 4-job setups from our <a href="/meme-defense/summon-rates-and-teams/#best-teams">5 Best Teams Guide</a>.</p>
        </div>
      </div>
    </section>

    <section id="starter-math" class="md-section">
      <h2>Early Core Upgrade Math (Community-Reported Values)</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Starter Core Unit</th><th>Key Cost Benchmark</th><th>Core Scaling Mechanic</th><th>Where It Carries You</th></tr></thead>
          <tbody>
            <tr><td><strong>Mr. B.E.S.T.</strong></td><td>¥550 place · ¥4,500 final upgrade (+750/wave, 6-wave payback)</td><td>Deploy 2 copies to Upgrade 2 first (3,500/wave each = 7,000/wave combined maxed); click <code>!</code> quest every 3 waves; +1,000 Yen within 10 studs of Dancing Girl.</td><td>Funds every Story Act, Jupiter 2011 (¥51,700 CaseOh), and Cursed Beach Raid (¥41,400 Raga).</td></tr>
            <tr><td><strong><a href="/meme-defense/units/67-kid/">67 Kid (Evo)</a></strong></td><td>Up3 ¥8,100 (~717 DPS) · Up6–7 ¥13,534 (~¥30,834 max)</td><td>Pause at Upgrade 3 and skip lingering on Upgrade 6 (temporary DPS dip ~774&rarr;706); nearby allies add +6.7% DMG / -0.67% SPA; 67 Shatter deals 250% range burst.</td><td>Fastest Mythic carry to clear Story, Hourly Challenges, Happy Home 50K kills, and Jupiter 2011.</td></tr>
            <tr><td><strong>Sorceress (Hex)</strong></td><td>¥12,800 total place + max</td><td>25% chance on nearby kill to summon up to 5 skeletons (+30% DMG &amp; -12.5% SPA at 5); every 5th hit slows 4s + +10% Physical vuln.</td><td>Early wave clear plus endgame support paired with <a href="/meme-defense/units/raga-adapted/">Raga</a> or <a href="/meme-defense/units/gowjo-limitless/">Gowjo</a>.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="autoplay" class="md-section">
      <h2>Keybinds, Unit Manager &amp; Official Auto Play Macro</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Control / Feature</th><th>How to Open</th><th>What It Does</th></tr></thead>
          <tbody>
            <tr><td><strong>Units / Shop / Items</strong></td><td>Press <code>H</code> / <code>F</code> / <code>J</code> in lobby</td><td>Fast access to your 6-slot team loadout, Shop bundles, and Essences/Shards inventory.</td></tr>
            <tr><td><strong>Unit Manager &amp; Auto Upgrade</strong></td><td>Press <code>F</code> during a match</td><td>Lists all placed units, switches targeting priorities, and toggles <strong>Auto Upgrading</strong> as soon as you earn enough Yen.</td></tr>
            <tr><td><strong>Auto Play &amp; Phantom Placing</strong></td><td>Right-side match HUD toggle</td><td>Automatically votes through waves and deploys your loadout via Phantom Placing.</td></tr>
            <tr><td><strong>Official In-Game Macro</strong></td><td>Gear icon beside Auto Play</td><td>Automatically replays cleared stages to farm Gems and Gold without risky third-party scripts or external executors.</td></tr>
          </tbody>
        </table>
      </div>
      {fig("/assets/meme-defense/frames/wiki-npc-lobby.webp", "Meme Defense lobby Wiki NPC interaction point alongside Mr. B.E.S.T. and the Level Milestones station")}
    </section>

    <section id="early-picks" class="md-section">
      <h2>Early Must-Haves &amp; Common Beginner Mistakes</h2>
      <div class="card-grid">
        <div class="info-card">
          <h3>Keep Every Legendary &amp; Mythic Copy</h3>
          <p>Base Witch looks modest until evolved into <strong>Sorceress (Hex)</strong>, which summons 5 skeletons and slows full waves for 4 seconds. Review the <a href="/meme-defense/units-evolutions/?source=Evolution#units-table">Units &amp; Evolutions</a> table before clearing inventory space.</p>
        </div>
        <div class="info-card">
          <h3>Stop Over-Spending Trait Shards &amp; Stat Cubes Early</h3>
          <p>Save Trait Shards and Stat Cubes for evolved carries. Lock <strong>Force III</strong> (+20% DMG) or <strong>Adaptation</strong> in Slot 1 on carries (skip Guardian&apos;s +1 base HP), lock <strong>Wealth</strong> or <strong>Midas</strong> on farms, and use <a href="/meme-defense/traits-farming/#trait-pity">Filter + Slot 2 swapping</a> so you never wipe a good roll.</p>
        </div>
        <div class="info-card">
          <h3>Reach Account Level 15 Immediately</h3>
          <p>{lv15_card_text}</p>
        </div>
      </div>
    </section>

    <section id="midgame-modes" class="md-section">
      <h2>Midgame Progression: Jupiter 2011, Raids &amp; Meme Rift</h2>
      <div class="prose">
        <p>Once your core team clears Story Acts cleanly, branch into four high-yield modes detailed in our <a href="/meme-defense/meme-rift-and-raids/">Meme Rift, Raids &amp; Bosses Guide</a>:</p>
        <ul>
          <li><strong>2011 Jupiter Incident Event:</strong> Complete event quests (13,000 reported Gems) and farm base <a href="/meme-defense/units/caseoh-supermassive/">CaseOh</a> (2% base + separate pity) plus Takeout (5%) for Supermassive evolution.</li>
          <li><strong>Raids &amp; Raid Shop:</strong> Farm 2,500 weekly Raid Coins (~20–25 Normal or ~10–13 Hard Act 3 runs) to buy out all 50 Trait Shards plus Six Eyes / Inverted Spear / Cursed Fingers, and hunt base <a href="/meme-defense/units/raga-adapted/">Raga</a> (1% Normal / 2% Hard, 300 pity) + Adapted Wheel (3%/6%, 55 pity).</li>
          <li><strong>Meme Rift Floors:</strong> Check both positive (+25%) and negative (-40%) floor modifiers on each floor card before clicking <strong>Begin Floor</strong>, climb toward Floor 10 boss Flowery, and compete for the <strong>Conqueror</strong> leaderboard title.</li>
          <li><strong>Time Chamber AFK Room:</strong> Park your avatar in the Time Chamber whenever stepping away to earn drops every 3 minutes. Plan sessions with our <a href="/meme-defense/traits-farming/?preset=overnight-f2p#time-chamber">8h F2P Time Chamber Preset</a>.</li>
        </ul>
      </div>
      {fig("/assets/meme-defense/frames/meme-rift-floors.webp", "Meme Defense Meme Rift screen showing Top 500 and Top 50 Conqueror rankings, Floor 10 boss Flowery preview, floor ladder, and Begin Floor 1 button")}
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Beginner's Guide: First 30 Minutes & Controls",
        desc="Meme Defense Roblox beginner guide: first 30-minute checklist, Mr. B.E.S.T. farming, 30% sell rule, Physical/Magical/True types, Unit Manager (F), and Macro setup.",
        canonical=f"{SITE}{BASE}beginners-guide/",
        body_cls="meme-defense-guide",
        data_format="beginner",
        content=content,
        og_image="/assets/meme-defense/frames/unit-upgrade-panel.webp",
        include_tools=False,
        include_ads=True,
    )
    return html, [q for q, _ in faq_items]


def build_trust_and_404(data, email, active_codes, shell):
    about_content = f"""    <header class="guide-head">
      <h1>About This Meme Defense Guide</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Editorial Policy</span></p>
      <p class="lead">Independent fan-run guides, code tracking, unit tables, single-entity builds, and Time Chamber tools for Meme Defense on Roblox.</p>
    </header>
    <section class="md-section">
      <h2>Independence &amp; Ownership</h2>
      <div class="prose">
        <p>This Meme Defense section on Megabonk.org is an unofficial fan resource. We are not affiliated with, endorsed by, or sponsored by <strong>Wunderkind Studio</strong> or <strong>Roblox Corporation</strong>. All character names, UI captures, and trademarks belong to their respective owners.</p>
      </div>
    </section>
    <section class="md-section">
      <h2>How Guides &amp; Data Are Compiled</h2>
      <div class="prose">
        <p>Game metadata (Place ID {data["place_id"]}, Universe ID {data["universe_id"]}, live availability, and update timestamps) is checked against the public Roblox Games API. Active codes ({len(active_codes)} listed as of {escape(data["updated_display"])}), 23 verified unit profiles, 49-trait odds &amp; pity thresholds, 16 Stat Grades, Summon pity math, Raid/Tournament boss routes, and Time Chamber AFK rates are cross-checked across multiple public trackers and in-game footage captures from Release 1.0 (Dec 23, 2026 – Jan 2, 2027). Community rankings and drop rates are clearly labeled and refreshed as patches roll out.</p>
      </div>
    </section>
    <section class="md-section">
      <h2>Section Coverage &amp; Corrections</h2>
      <div class="prose">
        <p>This 16-page section covers <a href="/meme-defense/codes/">Codes</a>, <a href="/meme-defense/tier-list/">Unit Tier Lists</a>, <a href="/meme-defense/units-evolutions/">Units &amp; Evolutions</a>, 5 dedicated single-entity builds (<a href="/meme-defense/units/raga-adapted/">Raga</a>, <a href="/meme-defense/units/gowjo-limitless/">Gowjo</a>, <a href="/meme-defense/units/toju-awakened/">Toju</a>, <a href="/meme-defense/units/67-kid/">67 Kid</a>, and <a href="/meme-defense/units/caseoh-supermassive/">CaseOh</a>), our <a href="/meme-defense/meme-rift-and-raids/">Meme Rift, Raids &amp; Tournaments Guide</a>, <a href="/meme-defense/traits-farming/">Traits &amp; Time Chamber Calculator</a>, <a href="/meme-defense/stats-and-stat-cubes/">Stat Grades (67–F) &amp; DPS Calculator</a>, <a href="/meme-defense/summon-rates-and-teams/">Summon Rates &amp; Best Teams</a>, and our <a href="/meme-defense/beginners-guide/">Beginner&apos;s Guide</a>. Report expired codes, new milestones, or stat changes on our <a href="/meme-defense/contact/">Contact page</a>.</p>
      </div>
      {fig("/assets/meme-defense/frames/wiki-npc-lobby.webp", "Meme Defense lobby Wiki NPC and milestone station used to verify unit indexes and patch updates")}
    </section>"""

    contact_content = f"""    <header class="guide-head">
      <h1>Contact &amp; Corrections — Meme Defense Guides</h1>
      <p class="byline"><span>Megabonk.org · Updated December 29, 2026</span><span class="byline-tag">Corrections</span></p>
      <p class="lead">Send expired code reports, newly released Meme Defense milestone codes, or patch balance corrections directly to our editorial inbox.</p>
    </header>
    <section class="md-section">
      <h2>Editorial Email</h2>
      <div class="prose">
        <p>Email: <a href="mailto:{escape(email)}">{escape(email)}</a></p>
        <p>Include the page URL, the exact code or unit name, and the date you checked it in-game so we can verify and update the section promptly.</p>
      </div>
    </section>
    <section class="md-section">
      <h2>What We Can Help With</h2>
      <div class="prose">
        <ul>
          <li>Reporting newly dropped or expired Meme Defense codes and Level 15 requirements.</li>
          <li>Updating unit evolution costs, Secret drop rates, or Time Chamber reward tables after a patch.</li>
          <li>Copyright or attribution requests concerning any image hosted in this section.</li>
        </ul>
        <p>For Roblox account bans, missing Robux passes, or in-game bugs, please reach out directly to Wunderkind Studio via their official Roblox group or the Roblox experience page.</p>
      </div>
      {fig("/assets/meme-defense/frames/codes-redeem-box.webp", "Meme Defense in-game Codes input box referenced when verifying player code reports")}
    </section>"""

    e404_content = f"""    <header class="guide-head">
      <h1>Page Not Found — Meme Defense Guides</h1>
      <p class="byline"><span>HTTP 404 · Megabonk.org</span></p>
      <p class="lead">The Meme Defense page you requested does not exist or has moved. Jump directly to one of our live guides below.</p>
    </header>
    <section class="md-section">
      <h2>Popular Meme Defense Pages</h2>
      <div class="card-grid">
        <div class="info-card"><h3><a href="/meme-defense/">Meme Defense Hub</a></h3><p>Overview, live codes strip, S+ meta anchors, and build spotlights.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/stats-and-stat-cubes/">Stat Grades &amp; DPS Calc</a></h3><p>16 Stat Grades from 67 (0.15%) to F, Stat Cubes, and live DPS math.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/traits-farming/">49 Traits &amp; AFK Calc</a></h3><p>All 8 Mythical traits, Trait Pity (3,000/1,500), and Time Chamber tool.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/summon-rates-and-teams/">Summon &amp; Best Teams</a></h3><p>Gem pity calculator, 5 best squads, and Bay Butcher 50K kill route.</p></div>
      </div>
    </section>"""

    about_html = shell(
        title="About This Meme Defense Guide — Megabonk.org",
        desc="How Megabonk.org compiles and verifies Meme Defense Roblox codes, unit tier lists, evolution tables, and Time Chamber calculator math.",
        canonical=f"{SITE}{BASE}about/",
        body_cls="meme-defense-guide",
        data_format="other",
        content=about_content,
        include_tools=False,
        include_ads=False,
    )
    contact_html = shell(
        title="Contact & Corrections — Meme Defense Guides",
        desc="Report expired Meme Defense codes, new milestone rewards, or unit balance updates to the Megabonk.org editorial team.",
        canonical=f"{SITE}{BASE}contact/",
        body_cls="meme-defense-guide",
        data_format="other",
        content=contact_content,
        include_tools=False,
        include_ads=False,
    )
    e404_html = shell(
        title="404 Not Found — Meme Defense Guides",
        desc="This Meme Defense guide page could not be found on Megabonk.org.",
        canonical=f"{SITE}{BASE}404",
        body_cls="meme-defense-guide",
        data_format="other",
        content=e404_content,
        include_tools=False,
        include_ads=False,
        noindex=True,
    )
    return about_html, contact_html, e404_html


def verify_code_clocks(data, shell):
    """5-tier deterministic clock & zero-leak HTML verification (no assert)."""
    real_codes = data["codes_meta"].get("active_codes", [])
    fixture_codes = [
        {
            "code": "FIXTURE-ONE",
            "gems": 500,
            "trait_shards": 5,
            "reward_text": "500 Gems + 5 Trait Shards",
            "requirement": "No level requirement",
            "req_badge": "No Level Req",
            "req_class": "badge-open",
            "added": "2026-12-27",
            "expires_at": None,
            "review_by": "2027-01-05",
        },
        {
            "code": "FIXTURE-TWO",
            "gems": 1000,
            "trait_shards": 0,
            "reward_text": "1,000 Gems",
            "requirement": "Requires Account Level 15",
            "req_badge": "Level 15+",
            "req_class": "badge-lvl",
            "added": "2026-12-28",
            "expires_at": None,
            "review_by": "2027-01-05",
        },
    ]
    fix_cm = dict(data["codes_meta"], review_by="2027-01-05", active_codes=fixture_codes)
    fix_data = dict(data, codes_meta=fix_cm)

    # 1. Historical replay hides future entries
    past_act, past_ov = filter_active_codes(fix_cm, parse_iso_dt("2026-12-20T00:00:00Z"))
    if len(past_act) != 0 or past_ov:
        raise RuntimeError(f"Clock replay failed: {len(past_act)} / {past_ov}")

    # 2. Past review_by triggers manual warning without auto-expiring null expires_at
    late_act, late_ov = filter_active_codes(fix_cm, parse_iso_dt("2027-01-20T00:00:00Z"))
    if len(late_act) != 2 or not late_ov:
        raise RuntimeError(f"Review_by check failed: {len(late_act)} / {late_ov}")
    late_html, _ = build_codes(fix_data, late_act, late_ov, shell)
    if "Pending manual re-check" not in late_html:
        raise RuntimeError("Missing overdue warning in /codes/ HTML")

    # 3. Single non-null expires_at removes only that code
    exp_list = [dict(fixture_codes[0], expires_at="2026-12-28T00:00:00Z"), fixture_codes[1]]
    exp_cm = dict(fix_cm, active_codes=exp_list)
    exp_act, exp_ov = filter_active_codes(exp_cm, parse_iso_dt(data["updated"]))
    if len(exp_act) != 1 or exp_act[0]["code"] != "FIXTURE-TWO":
        raise RuntimeError("Single expires_at filtering failed")
    exp_html, _ = build_codes(dict(data, codes_meta=exp_cm), exp_act, exp_ov, shell)
    if "FIXTURE-ONE" in exp_html or "FIXTURE-TWO" not in exp_html:
        raise RuntimeError("Single expires_at rendering leak")

    # 4. Zero-active state leaks zero active codes or active reward totals ANYWHERE in home, codes, traits, summon, or beginners HTML
    for name, html_out in [
        ("home", build_home(data, [], shell)[0]),
        ("codes", build_codes(data, [], False, shell)[0]),
        ("traits", build_traits_farming(data, [], shell)[0]),
        ("summon", build_summon_teams(data, [], shell)[0]),
        ("beginners", build_beginners(data, [], shell)[0]),
    ]:
        for c in real_codes:
            if c["code"] in html_out:
                raise RuntimeError(f"Zero-active full-page leak of {c['code']} in {name}")
        for stale_tok in ("3 working", "3 active", "1,750 Gems", "25 Trait Shards"):
            if stale_tok in html_out:
                raise RuntimeError(f"Zero-active stale reward token '{stale_tok}' leaked in {name}")

    # 5. Production single-expired check: expiring any active code removes it from home/codes/beginners
    ref_dt = parse_iso_dt(data["updated"])
    for target in real_codes:
        mut = [
            dict(c, expires_at="2026-12-28T00:00:00Z") if c["code"] == target["code"] else dict(c)
            for c in real_codes
        ]
        m_cm = dict(data["codes_meta"], active_codes=mut)
        m_act, m_ov = filter_active_codes(m_cm, ref_dt)
        for name, html_out in [
            ("home", build_home(data, m_act, shell)[0]),
            ("codes", build_codes(data, m_act, m_ov, shell)[0]),
            ("beginners", build_beginners(data, m_act, shell)[0]),
        ]:
            if target["code"] in html_out:
                raise RuntimeError(f"Single-expired leak of {target['code']} in {name}")


def patch_privacy(data):
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="meme-defense">Meme Defense Guides (/meme-defense/)</h2>'
        '<p>Meme Defense guide pages on Megabonk.org inherit the site NitroPay advertising integration (Site 2373) on content pages only; '
        'section About, Contact, and 404 pages carry no advertising. Interactive copy buttons, URL-parameter unit and trait filters, the preset '
        'Time Chamber calculator, the Stat Grade DPS calculator, and the Summon pity budget calculator run locally in your browser without '
        'external requests or persistent storage. External links to Roblox, the Wunderkind Studio group, and the Meme Defense Discord connect '
        'you to those third-party services when opened.</p>'
    )
    pattern = r'<h2 id="meme-defense">.*?</h2><p>.*?</p>'
    if re.search(pattern, s, flags=re.S):
        s_new = re.sub(pattern, block, s, count=1, flags=re.S)
    else:
        marker = "</main>" if "</main>" in s else "</body>"
        s_new = s.replace(marker, block + "\n" + marker, 1)
    out_bytes = s_new.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
    if out_bytes != raw:
        f.write_bytes(out_bytes)


def sync_tools_integration(tools_hash):
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_rule = {
        "id": "md-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2027-01-02 Meme Defense /buquan local code copy buttons, tier chip highlight, ?param= 23-unit & 14-trait filter presets, Time Chamber AFK calculator, Stat Grade DPS calculator, and Summon pity calculator; no network or storage.",
        "include": [
            "meme-defense/codes/index.html",
            "meme-defense/tier-list/index.html",
            "meme-defense/units-evolutions/index.html",
            "meme-defense/traits-farming/index.html",
            "meme-defense/stats-and-stat-cubes/index.html",
            "meme-defense/summon-rates-and-teams/index.html",
        ],
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {
                    "src": f"/assets/meme-defense/tools.js?v={tools_hash}"
                },
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    entries = cfg.get("integrations", [])
    replaced = False
    for i, item in enumerate(entries):
        if item.get("id") == "md-tools":
            entries[i] = tools_rule
            replaced = True
            break
    if not replaced:
        entries.append(tools_rule)
    new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    new_bytes = new_text.replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def sync_game_seo_json(outputs):
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    for rel, html, qs_in in outputs:
        cands = list(candidates(html))
        qs = [q for q in qs_in if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_meme_defense.py (2027-01-02)."
                if qs else "No FAQPage schema applied on this page (2027-01-02)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo = json.dumps(seo, ensure_ascii=False, indent=2) + "\n"
    new_seo_bytes = new_seo.replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)


def register_seo_and_pages_list(data, outputs):
    sync_game_seo_json(outputs)

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n.replace('\\r\\n', '\\n'), encoding='utf-8', newline='\\n') "
            "for fp in sorted((root/'meme-defense').rglob('*.html')) "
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
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}units-evolutions/",
        f"{SITE}{BASE}meme-rift-and-raids/",
        f"{SITE}{BASE}traits-farming/",
        f"{SITE}{BASE}stats-and-stat-cubes/",
        f"{SITE}{BASE}summon-rates-and-teams/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ] + [f"{SITE}{BASE}{b['slug']}/" for b in data.get("unit_builds", [])]
    missing = [u for u in want_urls if u not in pl_text]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol
        pl.write_bytes(raw_pl + add_bytes)


def build(as_of=None, anchor_updated=False):
    data = load_data()
    hashes = {
        "theme": asset_hash("assets/meme-defense/theme.css"),
        "hub": asset_hash("assets/meme-defense/hub.css"),
        "tools": asset_hash("assets/meme-defense/tools.js"),
    }
    shell = make_shell(hashes)
    verify_code_clocks(data, shell)

    if as_of:
        as_of_dt = parse_iso_dt(as_of)
    elif anchor_updated:
        as_of_dt = parse_iso_dt(data["updated"])
    else:
        as_of_dt = datetime.now(timezone.utc)
    active_codes, review_overdue = filter_active_codes(data["codes_meta"], as_of_dt)

    email = load_contact_email()

    home_html, home_qs = build_home(data, active_codes, shell)
    codes_html, codes_qs = build_codes(data, active_codes, review_overdue, shell)
    tier_html, tier_qs = build_tier_list(data, shell)
    units_html, units_qs = build_units_db(data, shell)
    endgame_html, endgame_qs = build_endgame_modes(data, shell)
    traits_html, traits_qs = build_traits_farming(data, active_codes, shell)
    stats_html, stats_qs = build_stats_and_cubes(data, shell)
    summon_html, summon_qs = build_summon_teams(data, active_codes, shell)
    beg_html, beg_qs = build_beginners(data, active_codes, shell)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, active_codes, shell)

    outputs = [
        ("meme-defense/index.html", home_html, home_qs),
        ("meme-defense/codes/index.html", codes_html, codes_qs),
        ("meme-defense/tier-list/index.html", tier_html, tier_qs),
        ("meme-defense/units-evolutions/index.html", units_html, units_qs),
        ("meme-defense/meme-rift-and-raids/index.html", endgame_html, endgame_qs),
        ("meme-defense/traits-farming/index.html", traits_html, traits_qs),
        ("meme-defense/stats-and-stat-cubes/index.html", stats_html, stats_qs),
        ("meme-defense/summon-rates-and-teams/index.html", summon_html, summon_qs),
        ("meme-defense/beginners-guide/index.html", beg_html, beg_qs),
        ("meme-defense/about/index.html", about_html, []),
        ("meme-defense/contact/index.html", contact_html, []),
        ("meme-defense/404.html", e404_html, []),
    ]

    for b_cfg in data.get("unit_builds", []):
        b_html, b_qs = build_unit_build(data, b_cfg, shell)
        outputs.append((f"meme-defense/{b_cfg['slug']}/index.html", b_html, b_qs))

    sync_game_seo_json(outputs)

    for rel, html, _ in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    patch_privacy(data)

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "meme-defense", "--sync-dates"],
        check=True,
    )

    sync_tools_integration(hashes["tools"])

    import register_page as rp
    m = rp.load(ROOT, "meme-defense")
    f404 = ROOT / "meme-defense/404.html"
    t404 = f404.read_text(encoding="utf-8")
    t404 = rp.re.sub(
        r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)',
        lambda x: x[1] + rp.nav_html(m, "") + x[2],
        t404,
        flags=rp.re.S,
    )
    t404 = rp.re.sub(r"<footer\b[^>]*>.*?</footer>", rp.footer_html(m), t404, flags=rp.re.S)
    f404.write_text(clean_trailing_ws(t404), encoding="utf-8", newline="\n")

    register_seo_and_pages_list(data, outputs)
    print(f"Built {len(outputs)} Meme Defense pages (hashes={hashes}, clock={as_of_dt.date()}, active_codes={len(active_codes)}) and synced registries.")


def main():
    ap = argparse.ArgumentParser(description="Build Meme Defense game section")
    ap.add_argument("--as-of", help="ISO date/datetime for code clock filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data.updated for CI zero-drift checks")
    args = ap.parse_args()
    build(as_of=args.as_of, anchor_updated=args.as_of_updated)


if __name__ == "__main__":
    main()
