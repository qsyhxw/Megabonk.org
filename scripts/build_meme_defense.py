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
        codes_head = f'{len(active_codes)} Active Codes · {gems_sum:,} Gems &amp; {shards_sum} Trait Shards'
    else:
        pills = '<span class="hero-code-pill">No active milestone codes listed right now — check back after the next patch.</span>'
        codes_head = "0 Active Codes Currently Listed"

    hero_w, hero_h = img_dims("/assets/meme-defense/promo/hero-keyart.webp")

    task_cards = [
        (True, "/meme-defense/codes/", "Redeem First", "Active Codes & Rewards",
         f"Copy {len(active_codes)} current milestone codes ({gems_sum:,} Gems + {shards_sum} Trait Shards), check Level 15 locks, and skip 7 expired launch codes.",
         "/assets/meme-defense/icons/nav-wiki-codes.webp"),
        (True, "/meme-defense/tier-list/", "Meta Rankings", "Best Units Tier List",
         "Role-split S+ to B rankings across DPS, Farm (Mr. B.E.S.T. #1), and Support with direct links to dedicated build guides.",
         "/assets/meme-defense/icons/unit-gowjo.webp"),
        (False, "/meme-defense/units-evolutions/", "Database", "Units, Evolutions & Secrets",
         "Search 20 verified units with ?tier=/?role=/?rarity= filters, Witch & 67 Kid evolutions, plus base CaseOh (2% base + separate pity) and Raga (1% Normal / 2% Hard) routes.",
         "/assets/meme-defense/icons/nav-units.webp"),
        (False, "/meme-defense/meme-rift-and-raids/", "Endgame & Bosses", "Meme Rift, Raids & Bosses",
         "Floor 10 Flowery modifiers (+25%/-40%), Jujutsu Kaisen Raid Stage 3 1% Raga & 50/wk Shards, Jupiter 2011 13K Gems, and Hourly Invasions.",
         "/assets/meme-defense/icons/nav-areas.webp"),
        (False, "/meme-defense/traits-farming/?preset=overnight-vip#time-chamber", "AFK Calculator", "Traits & Time Chamber Calc",
         "Mythical Meme God & Emperor rules, 300+ free Unit Index rerolls, and 6-preset Time Chamber AFK yield calculator.",
         "/assets/meme-defense/icons/item-trait-shard.webp"),
        (False, "/meme-defense/beginners-guide/", "First 30 Min", "Beginner's Guide & Controls",
         "Mr. B.E.S.T. ¥550 economy curve, 30% sell-loss warning, 67 Kid & Sorceress (Hex) math, Unit Manager (F), and built-in Macro.",
         "/assets/meme-defense/icons/nav-play.webp"),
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
         "Raga (Adapted) Build", "Cursed Beach Act 3 (1% Normal / 2% Hard, 300 pity), Adapted Wheel evo, General's Will +120% & boss squad."),
        ("/meme-defense/units/gowjo-limitless/", "/assets/meme-defense/icons/unit-gowjo.webp", "S+ Universal · Six Eyes",
         "Gowjo (Limitless) Build", "Universal pull + Raid Shop Six Eyes evo, Blue/Red & Domain freeze, 10-Charge x5 Hollow Nuke squad."),
        ("/meme-defense/units/caseoh-supermassive/", "/assets/meme-defense/icons/nav-summon.webp", "S Secret · ¥51,700 Max",
         "CaseOh & Jupiter 2011", "Base CaseOh (2% base + separate pity) + Takeout (5%) evo, 13K reported quest Gems, 100 Devour stacks & hairpin bends."),
        ("/meme-defense/meme-rift-and-raids/", "/assets/meme-defense/icons/nav-areas.webp", "Endgame Boss Roadmap",
         "Meme Rift & Raids Guide", "Floor 10 Flowery modifiers (+25%/-40%), 50/wk Raid Shop Shards (20–25 Normal / 10–13 Hard runs)."),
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
         f"Meme Defense opened publicly during its {data['release_window']} after early access, and received its latest client hotfix on December 29, 2026."),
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
          <p class="md-hero-sub">Up-to-date milestone codes, role-based unit tier list, deep builds for Raga, Gowjo &amp; CaseOh, Meme Rift &amp; Raid boss routes, and a preset Time Chamber AFK calculator.</p>
          <div class="hero-status-strip">
            <span>Platform: <strong>Roblox (PC / Mobile / Console)</strong></span>
            <span>Visits: <strong>7.11M</strong></span>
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
            <a class="btn-primary" href="/meme-defense/codes/">Open Working Codes</a>
            <a class="btn-secondary" href="/meme-defense/units/raga-adapted/">Raga Build Guide</a>
            <a class="btn-secondary" href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">AFK Calculator</a>
            <a class="btn-secondary" href="{escape(data["roblox_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
        </div>
        <div class="hero-art-card">
          <img src="/assets/meme-defense/promo/hero-keyart.webp" width="{hero_w}" height="{hero_h}" loading="eager" alt="Meme Defense official Roblox key art showing Gowjo, Homelander, and Pop King in combat">
          <div class="hero-art-bar">
            <div><strong>{snap["playing"]:,}</strong><span>Live Players (Dec 30)</span></div>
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
          <a class="preset-link" href="/meme-defense/units-evolutions/?tier=S%2B#units-table">Filter S+ Meta</a>
          <a class="preset-link" href="/meme-defense/units-evolutions/?rarity=Secret#units-table">Filter Secret Units</a>
          <a class="preset-link" href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Economy Farms</a>
          <a class="preset-link" href="/meme-defense/traits-farming/?preset=overnight-f2p#time-chamber">8h F2P AFK Calc</a>
          <a class="preset-link" href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">8h VIP AFK Calc</a>
          <a class="preset-link" href="/meme-defense/traits-farming/?preset=dexter-hunt#time-chamber">24h Shiny Dexter Odds</a>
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

    # Preserve existing high-traffic TDK/H1/canonical strictly per 00 §5A
    html = shell(
        title="Meme Defense Guide & Wiki: Codes, Tier List & Units",
        desc="Working Meme Defense Roblox codes (3 active), role-based unit tier list, evolution routes, and Time Chamber AFK calculator updated December 29, 2026.",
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
            f"<strong>67 Kid</strong>, <strong>Sorceress (Hex)</strong>, or an S+ banner Mythic like Gowjo, then check "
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
        '<p style="margin-top:10px;font-size:0.9rem;color:var(--muted);"><strong>Status &amp; rotation check (Dec 30):</strong> Public trackers currently report conflicting live status for these milestone codes after the Dec 28–29 hotfixes. Test them in a fresh server after joining the Wunderkind Studio group and reaching Level 15; if any code rejects, use <a href="/meme-defense/meme-rift-and-raids/#jupiter-2011">Jupiter 2011 (13,000 reported quest Gems)</a> and <a href="/meme-defense/units-evolutions/#unit-index">Unit Index Milestones (300+ Trait Shards)</a>.</p>'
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
        <p>New codes drop around visit, like, and favorite milestones (now past 7.1M visits and 183K favorites). Check the {ext(data["discord_url"], "Meme Defense Discord")} codes channel, the official Roblox game description, and lobby update notes right after major patches. Between drops, farm 13,000 reported quest Gems in <a href="/meme-defense/meme-rift-and-raids/#jupiter-2011">Jupiter 2011</a> or run our <a href="/meme-defense/traits-farming/?preset=overnight-f2p#time-chamber">8h F2P Time Chamber Calculator</a>.</p>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Codes (December 2026): Working Rewards & Guide",
        desc="Copy 3 working Meme Defense Roblox codes for 1,750 Gems & 25 Trait Shards, see Level 15 locks, and check expired launch codes.",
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
      <a class="preset-link" href="/meme-defense/units-evolutions/?rarity=Universal#units-table">Filter Universal</a>
      <a class="preset-link" href="/meme-defense/units-evolutions/?rarity=Secret#units-table">Filter Secrets</a>
      <a class="preset-link" href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farms</a>
      <a class="preset-link" href="/meme-defense/units-evolutions/?role=Support#units-table">Filter Supports</a>
      <a class="preset-link" href="/meme-defense/units/raga-adapted/">Raga Build</a>
      <a class="preset-link" href="/meme-defense/units/gowjo-limitless/">Gowjo Build</a>
      <a class="preset-link" href="/meme-defense/units/caseoh-supermassive/">CaseOh Build</a>
      <a class="preset-link" href="/meme-defense/traits-farming/?preset=overnight-vip#time-chamber">8h VIP AFK Calc</a>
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
          <li><strong>Economy beats raw rarity:</strong> Maxing two Mr. B.E.S.T. units early (¥550 deploy, Upgrade 2 both first) funds steep endgame carries like <a href="/meme-defense/units/raga-adapted/">Raga (¥41,400)</a> and <a href="/meme-defense/units/caseoh-supermassive/">CaseOh (¥51,700)</a> twice as fast as raw wave cash.</li>
          <li><strong>True Damage value rose in late acts:</strong> Enemy Physical and Magical resistances make Toju (Awakened) and Lazybones (Megalovania) dramatically stronger on higher <a href="/meme-defense/meme-rift-and-raids/#meme-rift">Meme Rift floors</a> than raw sheet DPS suggests.</li>
          <li><strong>CaseOh vs Raga grind order:</strong> Farm <a href="/meme-defense/units/caseoh-supermassive/">base CaseOh + Takeout in Jupiter 2011</a> first because its 2% base drop carries separate pity and pays 13,000 reported quest Gems; then clear <a href="/meme-defense/units/raga-adapted/">Cursed Beach (JJK) Raid Act 3</a> (1% Normal / 2% Hard, 300-win pity for base Raga + Adapted Wheel at 3%/6%, 55-win pity).</li>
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
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">32 Index Units · 20 Verified Profiles</span></p>
      <p class="lead">Filter verified Meme Defense units by tier, role, rarity, or drop source—or click a preset filter below to jump straight to S+ carries, Secret drops, and dedicated single-unit build guides.</p>
    </header>

    <div class="preset-strip" role="group" aria-label="Quick unit filter presets">
      <span class="preset-strip-label">Quick Filters:</span>
      <button type="button" class="preset-btn unit-preset-btn is-active" aria-pressed="true">All 20 Units</button>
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
          <tr id="units-empty-row" hidden><td colspan="6">No units match those filters. Click Reset Filters to view all 20 verified profiles.</td></tr>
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
            <tr><td><strong>Dexter Morgan</strong></td><td>Dexter Mini-Pass Tier 10</td><td>Guaranteed at 50,000 kills</td><td>Premium track 399 Robux</td></tr>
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
        ("What is the Floor 10 boss in Meme Rift?",
         "Floor 10 of Meme Rift features the boss Flowery. Check every floor card's positive (+25%) and negative (-40%) modifier tiles before clicking Begin Floor so you do not bring a countered damage type."),
        ("Why does Meme Rift sometimes show Closed on the Play board?",
         "Meme Rift is a rotating challenge ladder on the Play board. If it displays Closed, farm Hourly Challenges, weekly Raids, or the Time Chamber AFK room until the next rotation opens."),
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
      <a href="#meme-rift">Meme Rift &amp; Floor 10 Flowery</a>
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
          <li><strong>Counter negative damage modifiers with mixed teams:</strong> Bring Magical (<a href="/meme-defense/units/gowjo-limitless/">Gowjo</a> / Sorceress Hex), Physical (<a href="/meme-defense/units/raga-adapted/">Raga</a>), and True Damage (<a href="/meme-defense/units-evolutions/?q=True#units-table">Toju / Lazybones</a>) so a -40% floor debuff never bricks your clear.</li>
          <li><strong>Conqueror Rankings (Top 500 / Top 50 / Top 1–3):</strong> Push early in the rotation and form a 4-player party inside 20-player servers to share slow/stun coverage and clear higher boss floors faster.</li>
          <li><strong>Use My Floor wisely:</strong> If a floor&apos;s negative modifier hard-counters your current carries, replay a cleared lower floor or upgrade traits via <a href="/meme-defense/traits-farming/#farming-routes">Raid Shop &amp; Unit Index routes</a> before retrying.</li>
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
        <p>The 20-wave <strong>2011 Jupiter Incident</strong> event is the best mid-to-endgame bridge in Release 1.0: community quest logs report <strong>13,000 total Gems</strong> across its event quests while dropping base <strong>CaseOh</strong> at a 2% base rate (with a separate pity counter) and <strong>Takeout</strong> at 5% to craft <strong>CaseOh (Supermassive)</strong>. Players routinely solo or run Meme Defense&apos;s official in-game Macro (gear icon beside Auto Play + Unit Manager <code>F</code> Auto Upgrade) using two Mr. B.E.S.T. farms plus evolved 67 Kid and Sorceress (Hex). Read the full hairpin placement and ¥51,700 economy breakdown in our <a href="/meme-defense/units/caseoh-supermassive/">CaseOh Build &amp; Jupiter 2011 Solo Guide</a>.</p>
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
    trait_icons = {
        "Meme God": "/assets/meme-defense/icons/item-trait-shard.webp",
        "Emperor": "/assets/meme-defense/icons/unit-raga.webp",
        "Midas": "/assets/meme-defense/icons/unit-mrbest.webp",
        "Guardian": "/assets/meme-defense/icons/unit-gowjo.webp",
        "Void": "/assets/meme-defense/icons/unit-witch-evo.webp",
        "Ether / Phantom": "/assets/meme-defense/icons/item-stat-cube.webp",
    }
    trait_rows = "".join(
        f'<tr id="trait-{escape(t["slug"])}" data-trait="{escape(t["slug"])}">'
        f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(trait_icons[t["name"]])}<strong>{escape(t["name"])}</strong></div></td>'
        f'<td><span class="badge {t["tier_class"]}">{escape(t["tier"])}</span></td>'
        f'<td><span class="badge {t["rarity_class"]}">{escape(t["rarity"])}</span></td>'
        f'<td>{escape(t["rate"])}</td>'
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
        ("What is the fastest free way to farm Trait Shards in Meme Defense?",
         "Claim active codes first, then collect Unit Index milestones (over 300 total rerolls), buy all 50 weekly Trait Shards from the Raid Shop (2,500 Raid Coins: roughly 20–25 Normal or 10–13 Hard Act 3 clears), and craft all Possibility Fragments from daily/weekly quests into Trait Shards."),
        ("How does the second trait slot work in Trait Wishes?",
         "Trait Wishes displays Slot 1 as your active trait and Slot 2 as an empty swap slot. Once Slot 1 lands a strong keeper like Guardian or Void, switch to Slot 2 before rolling again so you never overwrite a good trait."),
        ("Can you transfer traits and stats between units?",
         "Yes. Visit the Stat Transfer NPC next to the Bazaar Merchant in the lobby. Good DMG/SPA/RNG stat rolls can transfer onto any unit you use, while Trait Transfers are restricted to duplicates of the exact same unit."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Traits, Trait Shards &amp; Time Chamber Calculator</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Traits + AFK Tool</span></p>
      <p class="lead">Keep Meme God, Emperor, or Midas on the right units, farm 300+ free Trait Shards from Index and Raid Shop routes, and calculate exact Time Chamber AFK yields with shareable presets below.</p>
    </header>

    <section id="time-chamber" class="answer-box" aria-labelledby="tc-calc-heading">
      <span class="answer-kicker">Interactive Tool · Exact 3-Minute Drop Math</span>
      <h2 id="tc-calc-heading" style="margin-top:6px;">Time Chamber AFK Drop &amp; Luck Calculator</h2>
      <p>Pick a quick preset or enter any AFK length (3 to 43,200 minutes) and VIP pass status (+25% luck). Outputs separate <strong>guaranteed Gems</strong> (100% per 3-minute drop), <strong>expected average quantities</strong> (Stat Cubes &amp; Trait Shards), and <strong>cumulative independent-roll odds</strong> for Shiny Dexter and Cool Kid (assuming fixed Dec 23 launch-week rates and remaining Cool Kid stock).</p>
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
      <a href="#traits-table">Confirmed Traits Tier List</a>
      <a href="#farming-routes">Best Trait Shards &amp; Gem Routes</a>
      <a href="#curses-transfer">Cursed Fingers &amp; Transfers</a>
      <a href="#tc-rates">Time Chamber Drop Table</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="traits-table" class="md-section">
      <h2>Confirmed Traits Tier List &amp; Reroll Rules</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Trait</th><th>Tier</th><th>Rarity</th><th>Rate</th><th>Best Units</th><th>When to Keep</th></tr></thead>
          <tbody>{trait_rows}</tbody>
        </table>
      </div>
      <div class="prose">
        <ul>
          <li><strong>Evolve before spending shards:</strong> Never burn Trait Shards on a base Legendary or Mythic that has an evolved form waiting.</li>
          <li><strong>Use Slot 2 once Slot 1 is solid:</strong> Lock in Guardian, Void, or Midas in Slot 1, then swap to Slot 2 to chase Meme God (0.1%) or Emperor safely on <a href="/meme-defense/units/raga-adapted/">Raga (Adapted)</a>, <a href="/meme-defense/units/gowjo-limitless/">Gowjo (Limitless)</a>, or <a href="/meme-defense/units/caseoh-supermassive/">CaseOh</a>.</li>
          <li><strong>Match trait to role:</strong> Roll economy traits like Midas on <a href="/meme-defense/units-evolutions/?role=Farm#units-table">Mr. B.E.S.T. &amp; Farm units</a>; reserve Mythical attack multipliers for evolved S+/S carries.</li>
        </ul>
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
            <tr><td><strong>Possibility Fragments Crafting</strong></td><td>Steady Trait Shards</td><td>Daily &amp; Weekly quests</td><td>Do every Daily and Weekly quest, then craft all Possibility Fragments into Trait Shards inside Summon.</td></tr>
            <tr><td><strong>Jupiter 2011 Event Quests</strong></td><td>13,000 reported Gems + base CaseOh (2% base + separate pity)</td><td>Event duration</td><td>Clear the full <a href="/meme-defense/units/caseoh-supermassive/">Jupiter 2011 quest line</a> and farm Takeout (5%) for CaseOh (Supermassive).</td></tr>
            <tr><td><strong>Weekly &amp; Hourly Challenges</strong></td><td>5,000–7,500 Gems / clear + 1–2 Shards/hr</td><td>Per clear (Dec 25–27 patches)</td><td>Run Hourly Challenges for Essence and shards, then immediately check the Bazaar Gold Shop for restocked shards.</td></tr>
            <tr><td><strong>Hourly Invasion &amp; Level Milestones</strong></td><td>1 Shard / 3 hrs + Gems every 5 lvls</td><td>Every 3 hours / Level up</td><td>Join Hourly Invasions for fast free shards and claim Level Milestones at the lobby NPC.</td></tr>
            <tr><td><strong>Active Promo Codes</strong></td><td>{escape(codes_payout_cell)}</td><td>Per milestone drop</td><td>Check current code status on our <a href="/meme-defense/codes/">Meme Defense Codes</a> page.</td></tr>
          </tbody>
        </table>
      </div>
      {fig("/assets/meme-defense/frames/raid-shop.webp", "Meme Defense Raid Shop NPC showing Stock 50/50 weekly inventory and restock countdown timer")}
      {fig("/assets/meme-defense/frames/challenges-portal.webp", "Meme Defense lobby Challenges portal entrance used to farm evolution Essences, Gems, and hourly Trait Shards")}
    </section>

    <section id="curses-transfer" class="md-section">
      <h2>Cursed Fingers, Bazaar Gold Shop &amp; Stat Transfers</h2>
      <div class="prose">
        <p>Beyond Traits and levels, late-game power comes from <strong>Cursed Fingers</strong> and <strong>Stat Rolls</strong>. Buy Cursed Fingers from the Raid Shop to spin Curses (strong damage or attack-speed buffs with potential trade-offs) on your top carry. After every hourly challenge, speak with the <strong>Bazaar Merchant</strong> for discounted Gold Shop Trait Shards and Possibility Fragments, then use the adjacent <strong>Stat Transfer</strong> NPC to move high DMG/SPA/RNG grades from spare summons onto your main lineup (Trait Transfer works only between copies of the same unit).</p>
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
        <a class="preset-link" href="/meme-defense/units-evolutions/?role=Farm#units-table">Filter Farm Units</a>
        <a class="preset-link" href="/meme-defense/units-evolutions/?source=Evolution#units-table">Filter Evolutions</a>
        <a class="preset-link" href="/meme-defense/traits-farming/?preset=1h-f2p#time-chamber">1h F2P AFK Calc</a>
        <a class="preset-link" href="/meme-defense/meme-rift-and-raids/">Endgame Boss Roadmap</a>
      </div>
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#combat-rules">Damage Types &amp; Core Loop</a>
      <a href="#starter-math">Starter Trio Exact Math</a>
      <a href="#autoplay">Controls, Unit Manager &amp; Official Macro</a>
      <a href="#early-picks">Early Must-Haves vs Mistakes</a>
      <a href="#midgame-modes">Meme Rift, Raids &amp; Jupiter 2011</a>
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

    <section id="starter-math" class="md-section">
      <h2>Starter Core Upgrade Math (Community-Reported Values)</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Starter Core Unit</th><th>Key Cost Benchmark</th><th>Core Scaling Mechanic</th><th>Where It Carries You</th></tr></thead>
          <tbody>
            <tr><td><strong>Mr. B.E.S.T.</strong></td><td>¥550 place · ¥4,500 final upgrade (+750/wave, 6-wave payback)</td><td>Deploy 2 copies to Upgrade 2 first (3,500/wave each = 7,000/wave combined maxed); click <code>!</code> quest every 3 waves; +1,000 Yen within 10 studs of Dancing Girl.</td><td>Funds every Story Act, Jupiter 2011 (¥51,700 CaseOh), and Cursed Beach Raid (¥41,400 Raga).</td></tr>
            <tr><td><strong>67 Kid (Evo)</strong></td><td>¥13,534 combined upgrades 6 &amp; 7</td><td>Nearby animated allies add +6.7% DMG and -0.67% SPA each; 6th/7th hits add 67% True DMG; 67 Shatter deals 250% damage to all enemies in range.</td><td>Fastest Mythic carry to clear Story, Hourly Challenges, and Jupiter 2011 solo/macro.</td></tr>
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
          <h3>Stop Over-Spending Trait Shards Early</h3>
          <p>Trait Shards are precious once Index milestones run out. Save your shards for evolved carries and use <a href="/meme-defense/traits-farming/?trait=guardian#traits-table">Slot 2 swapping</a> so you never wipe a Guardian or Midas roll.</p>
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
        <p>Game metadata (Place ID {data["place_id"]}, Universe ID {data["universe_id"]}, live availability, and update timestamps) is checked against the public Roblox Games API. Active codes ({len(active_codes)} listed as of {escape(data["updated_display"])}), unit costs and passives, evolution steps, Raid/Meme Rift boss routes, and Trait Shard farming routes are cross-checked across multiple public trackers and in-game footage captures from Release 1.0 (Dec 23–30, 2026). Community rankings and drop rates are clearly labeled and refreshed as patches roll out.</p>
      </div>
    </section>
    <section class="md-section">
      <h2>Section Coverage &amp; Corrections</h2>
      <div class="prose">
        <p>This section covers <a href="/meme-defense/codes/">Codes</a>, <a href="/meme-defense/tier-list/">Unit Tier Lists</a>, <a href="/meme-defense/units-evolutions/">Units &amp; Evolutions</a>, dedicated builds for <a href="/meme-defense/units/raga-adapted/">Raga (Adapted)</a>, <a href="/meme-defense/units/gowjo-limitless/">Gowjo (Limitless)</a>, and <a href="/meme-defense/units/caseoh-supermassive/">CaseOh (Supermassive)</a>, our <a href="/meme-defense/meme-rift-and-raids/">Meme Rift &amp; Raids Boss Guide</a>, <a href="/meme-defense/traits-farming/">Traits &amp; Time Chamber Calculator</a>, and our <a href="/meme-defense/beginners-guide/">Beginner&apos;s Guide</a>. Report expired codes, new milestones, or stat changes on our <a href="/meme-defense/contact/">Contact page</a>.</p>
      </div>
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
        <div class="info-card"><h3><a href="/meme-defense/codes/">Active Codes</a></h3><p>Copy current milestone codes and check expired rewards.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/units/raga-adapted/">Raga (Adapted) Build</a></h3><p>1% JJK Raid Stage 3 route, ¥41,400 max cost, and +120% scaling.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/meme-rift-and-raids/">Meme Rift &amp; Raids</a></h3><p>Floor 10 Flowery, Jupiter 2011 13K Gems, and weekly 50 Shards.</p></div>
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

    # 4. Zero-active state leaks zero active codes or active reward totals ANYWHERE in home, codes, traits, or beginners HTML
    for name, html_out in [
        ("home", build_home(data, [], shell)[0]),
        ("codes", build_codes(data, [], False, shell)[0]),
        ("traits", build_traits_farming(data, [], shell)[0]),
        ("beginners", build_beginners(data, [], shell)[0]),
    ]:
        for c in real_codes:
            if c["code"] in html_out:
                raise RuntimeError(f"Zero-active full-page leak of {c['code']} in {name}")
        if name == "traits" and "1,750 Gems + 25 Trait Shards" in html_out:
            raise RuntimeError("Zero-active reward total leaked in traits farming table")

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
        'section About, Contact, and 404 pages carry no advertising. Interactive copy buttons, URL-parameter unit table filters, and the preset '
        'Time Chamber calculator run locally in your browser without external requests or persistent storage. External links to Roblox, the '
        'Wunderkind Studio group, and the Meme Defense Discord connect you to those third-party services when opened.</p>'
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
        "authorization": "2026-12-30 Meme Defense /buquan local code copy buttons, tier chip highlight, ?param= 20-unit filter presets, and preset Time Chamber AFK calculator; no network or storage.",
        "include": [
            "meme-defense/codes/index.html",
            "meme-defense/tier-list/index.html",
            "meme-defense/units-evolutions/index.html",
            "meme-defense/traits-farming/index.html",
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
                "Visible FAQ and FAQPage JSON-LD share one source in build_meme_defense.py (2026-12-30)."
                if qs else "No FAQPage schema applied on this page (2026-12-30)."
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
    beg_html, beg_qs = build_beginners(data, active_codes, shell)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, active_codes, shell)

    outputs = [
        ("meme-defense/index.html", home_html, home_qs),
        ("meme-defense/codes/index.html", codes_html, codes_qs),
        ("meme-defense/tier-list/index.html", tier_html, tier_qs),
        ("meme-defense/units-evolutions/index.html", units_html, units_qs),
        ("meme-defense/meme-rift-and-raids/index.html", endgame_html, endgame_qs),
        ("meme-defense/traits-farming/index.html", traits_html, traits_qs),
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
