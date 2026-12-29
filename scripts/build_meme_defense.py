"""Build the Meme Defense game hub, 5 core guides, trust pages, and 404 on Megabonk.org.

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
         "Role-split S+ to B rankings across DPS, Farm (Mr. B.E.S.T. #1), and Support so you evolve the right carries first.",
         "/assets/meme-defense/icons/unit-gowjo.webp"),
        (False, "/meme-defense/units-evolutions/", "Database", "Units, Evolutions & Secrets",
         "Search 20 verified units, Witch to Sorceress (Hex) and 67 Kid evolutions, plus CaseOh (2% pity) and Raga (1% raid) drop routes.",
         "/assets/meme-defense/icons/nav-units.webp"),
        (False, "/meme-defense/traits-farming/", "Tools & Farming", "Traits & Time Chamber Calc",
         "Mythical Meme God & Emperor rules, 300+ free Unit Index rerolls, Raid Shop 50/wk stock, and exact Time Chamber AFK yield calculator.",
         "/assets/meme-defense/icons/item-trait-shard.webp"),
        (False, "/meme-defense/beginners-guide/", "First 30 Min", "Beginner's Guide & Controls",
         "Step-by-step opening route, 30% sell-loss warning, Physical/Magical/True resistances, Unit Manager (F), and official Auto Play Macro.",
         "/assets/meme-defense/icons/nav-play.webp"),
        (False, "/meme-defense/traits-farming/#time-chamber", "AFK Tool", "Time Chamber AFK Planner",
         "Plug in AFK minutes and VIP +25% luck to calculate guaranteed Gems, Stat Cubes, Trait Shards, Shiny Dexter, and Cool Kid odds.",
         "/assets/meme-defense/icons/item-gem.webp"),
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

    meta_picks = [u for u in data["units"] if u["tier"] == "S+"][:4]
    meta_html = ""
    for u in meta_picks:
        meta_html += (
            f'<article class="meta-unit-card">'
            f'<div class="meta-top"><span class="badge {u["tier_class"]}">{escape(u["tier"])} · {escape(u["role"])}</span>'
            f'<span class="badge {u["rarity_class"]}">{escape(u["rarity"])}</span></div>'
            f'<h3>{escape(u["name"])}</h3><p>{escape(u["summary"])}</p>'
            f'<a href="/meme-defense/units-evolutions/?unit={escape(u["slug"])}#unit-{escape(u["slug"])}">Inspect drop &amp; build route &rarr;</a>'
            f'</article>'
        )

    updates_dynamic = list(data["latest_updates"])
    if active_codes:
        live_names = ", ".join(c["code"] for c in active_codes)
        updates_dynamic[0] = {
            "date": data["updated"],
            "title": f"{len(active_codes)} Active Milestone Codes Checked ({gems_sum:,} Gems + {shards_sum} Shards)",
            "href": "/meme-defense/codes/",
            "summary": f"{live_names} currently listed across public trackers ({data['updated_display']} UTC); early launch codes including RELEASE and MORETRAITS rotated out.",
        }
    else:
        updates_dynamic[0] = {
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
         f"Meme Defense opened publicly during its {data['release_window']} after early access, and received its latest client update on December 28, 2026."),
        ("How many units are in the Meme Defense Unit Index?",
         "The in-game Unit Index currently tracks 32 collectible units across 5 rarity tiers (7 Rare, 5 Epic, 7 Legendary, 9 Mythical, and 4 Secret), with 34 total units including evolutions advertised at launch."),
        ("Why are some Meme Defense codes not working?",
         code_faq_ans),
        ("Which unit is the best money farm in Meme Defense?",
         "Mr. B.E.S.T. is the #1 cash farm unit. He generates 250 Yen per wave at base and 3,500 Yen maxed (up to 2 placed), plus timed bonus Yen tasks every three waves."),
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
          <p class="md-hero-sub">Up-to-date milestone codes, role-based unit tier list, evolution &amp; Secret drop routes, and Time Chamber AFK calculator for Wunderkind Studio&apos;s Meme Defense.</p>
          <div class="hero-status-strip">
            <span>Platform: <strong>Roblox (PC / Mobile / Console)</strong></span>
            <span>Price: <strong>Free</strong></span>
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
            <a class="btn-secondary" href="/meme-defense/tier-list/">View Unit Tier List</a>
            <a class="btn-secondary" href="{escape(data["roblox_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Play on Roblox</a>
          </div>
        </div>
        <div class="hero-art-card">
          <img src="/assets/meme-defense/promo/hero-keyart.webp" width="{hero_w}" height="{hero_h}" loading="eager" alt="Meme Defense official Roblox key art showing Gowjo, Homelander, and Pop King in combat">
          <div class="hero-art-bar">
            <div><strong>{snap["playing"]:,}</strong><span>Live Players (Dec 28)</span></div>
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

      <section class="md-section" aria-labelledby="hub-meta-title">
        <h2 id="hub-meta-title">Current S+ Meta Anchors (Dec 29 Snapshot)</h2>
        <div class="meta-preview-grid">{meta_html}</div>
      </section>

      <section class="md-section" aria-labelledby="hub-updates-title">
        <h2 id="hub-updates-title">Latest Guide Updates</h2>
        <div class="updates-list">{updates_html}</div>
      </section>

      <section class="md-section" aria-labelledby="hub-overview-title">
        <h2 id="hub-overview-title">About Meme Defense</h2>
        <div class="prose">
          <p><strong>Meme Defense</strong> is a Roblox tower defense game by Wunderkind Studio released publicly during {escape(data["release_window"])}. You summon meme and anime-parody units across five collectible rarity tiers, manage Physical, Magical, and True damage matchups, evolve Legendaries and Mythics using Challenge Essences, and push endgame modes like Jujutsu Kaisen Raids, Jupiter 2011 events, and Meme Rift floors. Join the {ext(data["group_url"], "Wunderkind Studio Roblox group")} before claiming codes, and follow community patch alerts in the {ext(data["discord_url"], "Meme Defense Discord")} (or verify social links directly on the Roblox experience page).</p>
        </div>
      </section>

      {faq_block(faq_items)}
    </div>"""

    html = shell(
        title="Meme Defense Guide & Wiki: Codes, Tier List & Units",
        desc=f"Working Meme Defense Roblox codes ({len(active_codes)} active), role-based unit tier list, evolution routes, and Time Chamber AFK calculator updated {data['updated_display']}.",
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
            f"(the #1 Yen farm) and a cheap opener like Bunny or Witch. Check our <a href=\"/meme-defense/tier-list/\">Unit Tier List</a> before investing gold."
        )
        spend_card_2 = (
            f"Do not spend your {shards_sum} code Trait Shards on unevolved Rare or Epic units. Wait until you evolve "
            f"<strong>67 Kid</strong>, <strong>Sorceress (Hex)</strong>, or an S+ banner Mythic, then follow the "
            f"<a href=\"/meme-defense/traits-farming/\">Traits &amp; Reroll Rules</a>."
        )
        spend_card_3 = (
            f"Clear Story Act 1 and claim Level Milestones in the lobby so you hit Level 15 and unlock {' and '.join(lv15_codes)} "
            f"before those milestones rotate out. Follow the <a href=\"/meme-defense/beginners-guide/\">Beginner&apos;s Guide</a> to level fast."
        )
    elif active_codes:
        lv_faq_q = "Why do some milestone codes fail on a new account?"
        lv_faq_a = (
            "You must join the Wunderkind Studio Roblox group first, and several milestone codes require Account Level 15. "
            f"Current active codes listed above: {', '.join(c['code'] for c in active_codes)}."
        )
        spend_card_1 = (
            f"Spend your current code Gems ({gems_sum:,} Gems) on the standard banner to secure <strong>Mr. B.E.S.T.</strong> "
            f"and a cheap Epic opener. Check our <a href=\"/meme-defense/tier-list/\">Unit Tier List</a> before investing gold."
        )
        spend_card_2 = (
            f"Hold your code Trait Shards ({shards_sum} total) until you evolve <strong>67 Kid</strong>, <strong>Sorceress (Hex)</strong>, "
            f"or an S+ banner Mythic, then follow the <a href=\"/meme-defense/traits-farming/\">Traits &amp; Reroll Rules</a>."
        )
        spend_card_3 = (
            "Clear Story Act 1 and claim Level Milestones in the lobby so you reach Level 15 ahead of future milestone drops. "
            "Follow the <a href=\"/meme-defense/beginners-guide/\">Beginner&apos;s Guide</a> to level fast."
        )
    else:
        lv_faq_q = "Why do some milestone codes fail on a new account?"
        lv_faq_a = (
            "All Meme Defense codes require joining the Wunderkind Studio Roblox group, and milestone codes commonly enforce an Account Level 15 gate. "
            "No active codes are currently listed for this window."
        )
        spend_card_1 = (
            "Once new milestone codes drop, spend starter Gems on the standard banner to secure <strong>Mr. B.E.S.T.</strong> "
            "and a cheap Epic opener. Check our <a href=\"/meme-defense/tier-list/\">Unit Tier List</a> before investing gold."
        )
        spend_card_2 = (
            "Save future code Trait Shards for evolved Mythics such as <strong>67 Kid</strong> or <strong>Sorceress (Hex)</strong> "
            "and follow the <a href=\"/meme-defense/traits-farming/\">Traits &amp; Reroll Rules</a>."
        )
        spend_card_3 = (
            "Push Account Level 15 via Story Act 1 and Level Milestones so you are eligible the moment the next Level 15+ code drops. "
            "Follow the <a href=\"/meme-defense/beginners-guide/\">Beginner&apos;s Guide</a> to level fast."
        )

    faq_items = [
        (lv_faq_q, lv_faq_a),
        ("Are RELEASE, MORETRAITS, and 1YEARDELAY still working?",
         "No. All seven launch and delay-compensation codes (RELEASE, 1YEARDELAY, DELAYDEFENDERS, ONEMOREDELAY, MORETRAITS, SORRYFOREA, and ROBLOXISSUE) rotated out by December 28, 2026."),
        ("Where do new Meme Defense codes drop first?",
         "New milestone codes appear in the Meme Defense Discord community and on the official Roblox game description when visit, like, or favorite goals are hit."),
    ]

    codes_lead = (
        f"Active Meme Defense codes cross-checked across public Roblox trackers as of {escape(data['updated_display'])} (UTC), "
        "with one-click copy buttons, exact Level 15 unlock gates, and all seven expired launch codes archived below."
        if active_codes
        else f"Current Meme Defense code status as of {escape(data['updated_display'])} (UTC): 0 active codes are currently listed. "
        "Check redemption steps, Level 15 requirements, and the seven archived launch codes below."
    )

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Codes ({data["updated_display"]})</h1>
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
        <p>Several older trackers still display launch-week delay codes as active. As of December 28–29, 2026, all seven codes below have expired and no longer pay out.</p>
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
        <p>New codes drop around visit, like, and favorite milestones (currently past 5.6M visits and 150K favorites). Check the {ext(data["discord_url"], "Meme Defense Discord")} codes channel, the official Roblox game description, and lobby update notes right after major patches.</p>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Codes (December 2026): Working Rewards & Guide",
        desc=f"Copy {len(active_codes)} working Meme Defense Roblox codes for {gems_sum:,} Gems & {shards_sum} Trait Shards, see Level 15 locks, and check expired launch codes.",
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
        ("Best Money Farm (Every Mode)", "Mr. B.E.S.T. (+ Hakuro secondary)", "250 to 3,500 Yen/wave (max 2 placed) + timed bonus Yen quests every 3 waves.", "Non-attacking; pair with cheap early DPS."),
        ("Best Beginner Evolution Carry", "67 Kid (siiix seeven) & Sorceress (Hex)", "Easy evolution recipes; 67 Kid fires a 250% full-AoE nuke while Sorceress (Hex) slows waves for 4s with 5 skeletons.", "Needs Challenge Essences to unlock evolved peak."),
        ("Best Endgame Boss Killer", "Raga (Adapted) & Gowjo (Limitless)", "Raga stacks +120% damage up to 1M–1.4M DPS; Gowjo swaps Blue/Red modes with Domain control.", "Raga is a 1% Jujutsu Kaisen Raid Stage 3 drop with no pity."),
        ("Best True Damage / Anti-Resistance", "Toju (Awakened) & Lazybones (Megalovania)", "True Damage ignores Physical and Magical enemy resistances in Meme Rift and Challenges.", "Requires Mythical pull plus evolution materials."),
        ("Best Crowd Control & Support", "Sorceress (Hex), Chad & Electro Wizard (Overcharged)", "Full-AoE slows, stuns, and magic-damage amplification keep bosses locked in DPS range.", "Do not upgrade support ahead of your main carry."),
    ]
    goal_html = "".join(
        f'<tr><td><strong>{escape(g)}</strong></td><td>{escape(p)}</td><td>{escape(w)}</td><td>{escape(tr)}</td></tr>'
        for g, p, w, tr in goal_rows
    )

    breakdown_sections = ""
    for t_key, _, t_sub in tiers_order:
        units_in = [u for u in data["units"] if u["tier"] == t_key]
        cards = "".join(
            f'<article id="rank-{escape(u["slug"])}" class="info-card">'
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">'
            f'{icon_img(u["icon"])}'
            f'<div><h3 style="margin:0;">{escape(u["name"])}</h3>'
            f'<span class="badge {u["tier_class"]}">{escape(u["tier"])}</span> '
            f'<span class="badge {u["rarity_class"]}">{escape(u["rarity"])}</span> '
            f'<span class="badge badge-lvl">{escape(u["role"])}</span></div></div>'
            f'<p>{escape(u["summary"])}</p>'
            f'<p style="margin-top:8px;font-size:0.86rem;"><strong>How to get:</strong> {escape(u["obtain_detail"])} · '
            f'<a href="/meme-defense/units-evolutions/?unit={escape(u["slug"])}#unit-{escape(u["slug"])}">Full unit row</a></p>'
            f'</article>'
            for u in units_in
        )
        breakdown_sections += f'<h3>{escape(t_key)} Tier — {escape(t_sub)}</h3><div class="card-grid">{cards}</div>'

    faq_items = [
        ("Is Mr. B.E.S.T. a DPS unit or a Farm unit?",
         "Mr. B.E.S.T. is strictly an economy Farm unit, not a damage dealer. He starts at 250 Yen per wave, caps at 3,500 Yen per wave (2 placement limit), and offers bonus Yen tasks every three waves."),
        ("Which Mythic should beginners evolve first in Meme Defense?",
         "Evolve 67 Kid (siiix seeven) and Witch into Sorceress (Hex) first. Both are significantly easier to craft than raid Secrets and carry Story Acts, Challenges, and early Meme Rift floors."),
        ("What is the highest-damage endgame unit in Meme Defense?",
         "Raga (Adapted) from Jujutsu Kaisen Raid Stage 3 reaches 1M to 1.4M damage with top traits like Meme God or Emperor, while Gowjo (Limitless) remains the most versatile overall carry."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Tier List: Best Units by Role</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Community-Reported Rankings</span></p>
      <p class="lead">Patch {escape(data["patch_label"])} · Community-Reported Rankings combining live launch clears, Raid/Meme Rift setups, and creator rankings as of {escape(data["updated_display"])}. Click any unit chip to jump to its role notes.</p>
    </header>

    <div class="tier-grid">{grid_rows}</div>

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
        <p>Meme Defense includes a built-in <strong>Wiki &rarr; Tier Lists</strong> tab inside the lobby where testers group main carries in S/A/B and dedicated support picks separately. Always pair one S+ farm (Mr. B.E.S.T.) and one slow/stun anchor (Sorceress Hex or Chad) with two evolved carries rather than running four greedy DPS units. Check our <a href="/meme-defense/traits-farming/">Traits &amp; Reroll Guide</a> before spending shards on B-tier placeholders.</p>
      </div>
      {fig("/assets/meme-defense/frames/in-game-tierlist.webp", "Meme Defense built-in Wiki Tester Tierlist screen displaying S, A, B, C, and D unit portrait tiers inside the Roblox client")}
    </section>

    <section id="patch-shifts" class="md-section">
      <h2>Release 1.0 Meta Notes</h2>
      <div class="prose">
        <ul>
          <li><strong>Economy beats raw rarity:</strong> Maxing two Mr. B.E.S.T. units early funds level-maxed carries twice as fast as relying on wave-clear cash alone.</li>
          <li><strong>True Damage value rose in late acts:</strong> Enemy Physical and Magical resistances make Toju (Awakened) and Lazybones (Megalovania) dramatically stronger on higher floors than raw sheet DPS suggests.</li>
          <li><strong>CaseOh vs Raga grind order:</strong> Farm CaseOh in Jupiter 2011 first because its 2% drop carries pity and pays 13,000 quest Gems; tackle Raga&apos;s 1% no-pity Jujutsu Kaisen Raid Stage 3 once your team clears comfortably.</li>
        </ul>
      </div>
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Tier List: Best DPS, Farm & Support Units",
        desc=f"Updated {data['updated_display']} Meme Defense tier list: S+ Gowjo, Raga, Toju, and Mr. B.E.S.T. farm rankings, beginner evolutions, and role breakdown.",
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
        unit_rows += (
            f'<tr id="unit-{escape(u["slug"])}" data-slug="{escape(u["slug"])}" '
            f'data-role="{escape(u["role"])}" data-source="{escape(u["obtain_type"])}" data-rarity="{escape(u["rarity"])}">'
            f'<td><div style="display:flex;align-items:center;gap:9px;">{icon_img(u["icon"])}'
            f'<div><strong>{escape(u["name"])}</strong><br><small style="color:var(--muted);">{escape(u["evolution"])}</small></div></div></td>'
            f'<td><span class="badge {u["tier_class"]}">{escape(u["tier"])}</span></td>'
            f'<td><span class="badge {u["rarity_class"]}">{escape(u["rarity"])}</span></td>'
            f'<td>{escape(u["role"])} · {escape(u["damage_type"])}</td>'
            f'<td>{escape(u["obtain_detail"])}</td>'
            f'<td>{escape(u["summary"])}</td>'
            f'</tr>'
        )

    faq_items = [
        ("How do you get Sans (Lazybones Megalovania) in Meme Defense?",
         "Lazybones (Megalovania) is pulled from the Summon Banner and evolved into his Megalovania form using Challenge Essences. His True Damage AoE ignores enemy Physical and Magical resistances."),
        ("How do you get CaseOh and Mahoraga (Raga)?",
         "CaseOh drops from the Jupiter 2011 event at a 2% rate with a pity system. Raga (Adapted) drops from Stage 3 of the Jujutsu Kaisen Raid at a 1% rate with no pity."),
        ("What is the drop rate for the Meme Token in Meme Defense?",
         "Community-reported drop tracking puts the Meme Token at roughly 1 in 1,000,000 during regular matches and invasions, making it an ultra-rare bonus rather than a farmable milestone."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Units List, Evolutions &amp; Secret Drops</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">32 Index Units · 20 Verified Profiles</span></p>
      <p class="lead">Filter verified Meme Defense units by role, rarity, or drop source, then follow the exact evolution, Secret drop, and Unit Index milestone routes below.</p>
    </header>

    <div class="filter-bar" role="search" aria-label="Filter Meme Defense units">
      <div class="filter-field">
        <label for="filter-search">Search Unit or Source</label>
        <input id="filter-search" type="search" placeholder="Gowjo, Sans, CaseOh, Raid...">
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
      <button type="button" id="filter-reset" class="btn-secondary">Reset Filters</button>
    </div>

    <div class="table-wrap">
      <table id="units-table" class="data-table">
        <thead>
          <tr><th>Unit &amp; Form</th><th>Tier</th><th>Rarity</th><th>Role &amp; Damage</th><th>How to Get</th><th>Key Strengths</th></tr>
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
          <li><strong>Evolve Witch and 67 Kid first:</strong> Legendary Witch evolves into Mythical <strong>Sorceress (Hex)</strong> (5 skeleton summons + 4-second full-AoE Hex slow), while <strong>67 Kid</strong> gains a 250% full-AoE nuke.</li>
          <li><strong>Roll traits after evolving:</strong> Evolving can shift a unit&apos;s role and stat tags, so hold Trait Shards until the evolved card is crafted. See our <a href="/meme-defense/traits-farming/">Traits &amp; Reroll Rules</a>.</li>
        </ol>
      </div>
      {fig("/assets/meme-defense/frames/crafting-workshop.webp", "Meme Defense Summon room Crafting and Evolution workshop with twin robotic arms inside the Roblox lobby")}
    </section>

    <section id="secret-drops" class="md-section">
      <h2>Secret, Limited &amp; Ultra-Rare Drop Table</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Target</th><th>Where It Drops</th><th>Community-Reported Odds</th><th>Pity / Cap</th></tr></thead>
          <tbody>
            <tr><td><strong>CaseOh</strong></td><td>Jupiter 2011 Event</td><td>2.0%</td><td>Includes pity system + 13,000 event quest Gems</td></tr>
            <tr><td><strong>Raga (Adapted)</strong></td><td>Jujutsu Kaisen Raid Stage 3</td><td>1.0%</td><td>No pity reported; endgame boss carry</td></tr>
            <tr><td><strong>Dexter Morgan</strong></td><td>Dexter Mini-Pass Tier 10</td><td>Guaranteed at 50,000 kills</td><td>Premium track 399 Robux</td></tr>
            <tr><td><strong>Shiny Dexter</strong></td><td>Time Chamber (every 3 min)</td><td>1 in 12,500 (1 in 10,000 VIP)</td><td>No pity; estimate via <a href="/meme-defense/traits-farming/#time-chamber">AFK Calculator</a></td></tr>
            <tr><td><strong>Cool Kid</strong></td><td>Time Chamber (every 3 min)</td><td>1 in 100,000 (1 in 80,000 VIP)</td><td>Capped limited stock (39 left at launch capture)</td></tr>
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
        desc=f"Searchable Meme Defense unit database: 20 verified profiles, Witch & 67 Kid evolutions, CaseOh 2% pity, Raga 1% raid drop, Sans, and 32-unit Index milestones.",
        canonical=f"{SITE}{BASE}units-evolutions/",
        body_cls="meme-defense-guide",
        data_format="database",
        content=content,
        og_image="/assets/meme-defense/frames/wiki-unit-index.webp",
        include_tools=True,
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
        f'<tr>'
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
         "Claim active codes first, then collect Unit Index milestones (over 300 total rerolls), buy all 50 weekly Trait Shards from the Raid Shop (2,500 Raid Tokens, about 10 raids), and craft all Possibility Fragments from daily/weekly quests into Trait Shards."),
        ("How does the second trait slot work in Trait Wishes?",
         "Trait Wishes displays Slot 1 as your active trait and Slot 2 as an empty swap slot. Once Slot 1 lands a strong keeper like Guardian or Void, switch to Slot 2 before rolling again so you never overwrite a good trait."),
        ("Can you transfer traits and stats between units?",
         "Yes. Visit the Stat Transfer NPC next to the Bazaar Merchant in the lobby. Good DMG/SPA/RNG stat rolls can transfer onto any unit you use, while Trait Transfers are restricted to duplicates of the exact same unit."),
    ]

    content = f"""    <div class="breadcrumbs" data-reg></div>
    <header class="guide-head">
      <h1>Meme Defense Traits, Trait Shards &amp; Time Chamber Calculator</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])} · {escape(data["patch_label"])}</span><span class="byline-tag">Traits + AFK Tool</span></p>
      <p class="lead">Keep Meme God, Emperor, or Midas on the right units, farm 300+ free Trait Shards from Index and Raid Shop routes, and calculate exact Time Chamber AFK yields below.</p>
    </header>

    <section id="time-chamber" class="answer-box" aria-labelledby="tc-calc-heading">
      <span class="answer-kicker">Interactive Tool · Exact 3-Minute Drop Math</span>
      <h2 id="tc-calc-heading" style="margin-top:6px;">Time Chamber AFK Drop &amp; Luck Calculator</h2>
      <p>Enter your planned AFK session length (3 to 43,200 minutes) and VIP pass status (+25% luck). Outputs separate <strong>guaranteed Gems</strong> (100% per 3-minute drop), <strong>expected average quantities</strong> (Stat Cubes &amp; Trait Shards), and <strong>cumulative independent-roll odds</strong> for Shiny Dexter and Cool Kid (assuming fixed Dec 23 launch-week rates and remaining Cool Kid stock).</p>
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
      <p id="tc-out-note" aria-live="polite" style="font-size:0.88rem;color:var(--muted);margin:6px 0 0;">Calculated for 180 min (60 drops, Standard non-VIP). Model assumes fixed, independent 3-minute launch-week rates (Dec 23, 2026); Cool Kid odds apply only while limited stock remains.</p>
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
          <li><strong>Use Slot 2 once Slot 1 is solid:</strong> Lock in Guardian, Void, or Midas in Slot 1, then swap to Slot 2 to chase Meme God (0.1%) or Emperor safely.</li>
          <li><strong>Match trait to role:</strong> Roll economy traits like Midas on <a href="/meme-defense/units-evolutions/?unit=mr-best#unit-mr-best">Mr. B.E.S.T.</a>; reserve Mythical attack multipliers for evolved S+/S carries.</li>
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
            <tr><td><strong>Raid Shop Weekly Stock</strong></td><td>50 Trait Shards + Cursed Fingers</td><td>Weekly restock</td><td>Costs 50 Raid Tokens each (2,500 tokens total — roughly 10 raid clears per week).</td></tr>
            <tr><td><strong>Possibility Fragments Crafting</strong></td><td>Steady Trait Shards</td><td>Daily &amp; Weekly quests</td><td>Do every Daily and Weekly quest, then craft all Possibility Fragments into Trait Shards inside Summon.</td></tr>
            <tr><td><strong>Jupiter 2011 Event Quests</strong></td><td>13,000 Gems + CaseOh (2% pity)</td><td>Event duration</td><td>Clear the full Jupiter 2011 quest line for the single biggest free Gem burst in Release 1.0.</td></tr>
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
        desc=f"Meme Defense traits tier list (Meme God 0.1%, Emperor, Midas), 300+ free Trait Shard routes, Raid Shop 50/wk stock, and interactive Time Chamber AFK calculator.",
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
      <p class="lead">Everything you need to clear Story Acts fast, avoid the 30% Yen sell trap, evolve your first Mythic carry, and set up official Auto Play &amp; Macro farming.</p>
    </header>

    <div class="answer-box">
      <span class="answer-kicker">First 30 Minutes Checklist</span>
      <ol>
        <li>{code_step}</li>
        <li><strong>Roll for Mr. B.E.S.T. + cheap Epics:</strong> Spend starter Gems at the Summon hall to get <strong>Mr. B.E.S.T.</strong> (cash farm) and a 400-Yen Epic opener like <strong>Bunny</strong>, <strong>Fozzy</strong>, <strong>Baller</strong>, or <strong>Neighbor</strong>.</li>
        <li><strong>Upgrade instead of spamming units:</strong> Selling a unit refunds only <strong>30% of spent Yen</strong>, so place two core attackers and max them before adding fillers.</li>
        <li><strong>Click Mr. B.E.S.T.&apos;s exclamation mark every 3 waves:</strong> Complete his timed Yen challenges while scaling him from 250 Yen/wave up to 3,500 Yen/wave (2 max placed).</li>
        <li><strong>Claim Level Milestones &amp; Unit Index rewards:</strong> Visit the Level Milestones NPC every 5 levels and open <strong>Wiki &rarr; Index</strong> for hundreds of free Gems and Trait Shards.</li>
        <li><strong>Farm Challenges to evolve 67 Kid and Witch:</strong> Gather Essence early so you evolve Legendary Witch into <strong>Sorceress (Hex)</strong> and <strong>67 Kid</strong> before entering Raids or Meme Rift.</li>
      </ol>
    </div>

    <nav class="toc-bar" aria-label="On this page">
      <a href="#combat-rules">Damage Types &amp; Core Loop</a>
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
          <p>Base Witch looks modest until evolved into <strong>Sorceress (Hex)</strong>, which summons 5 skeletons and slows full waves for 4 seconds. Review the <a href="/meme-defense/units-evolutions/">Units &amp; Evolutions</a> table before clearing inventory space.</p>
        </div>
        <div class="info-card">
          <h3>Stop Over-Spending Trait Shards Early</h3>
          <p>Trait Shards are precious once Index milestones run out. Save your shards for evolved carries and use <a href="/meme-defense/traits-farming/">Slot 2 swapping</a> so you never wipe a Guardian or Midas roll.</p>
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
        <p>Once your core team clears Story Acts cleanly, branch into four high-yield modes:</p>
        <ul>
          <li><strong>Jupiter 2011 Event:</strong> Complete all event quests for <strong>13,000 free Gems</strong> and pity progress toward Secret unit <strong>CaseOh</strong> (2% rate).</li>
          <li><strong>Raids &amp; Raid Shop:</strong> Clear roughly 10 weekly raids to buy all 50 Trait Shards (2,500 Raid Tokens) and Cursed Fingers, then target Jujutsu Kaisen Raid Stage 3 for <strong>Raga (Adapted)</strong>.</li>
          <li><strong>Meme Rift Floors:</strong> Check both positive (+25%) and negative (-40%) floor modifiers on each floor card before clicking <strong>Begin Floor</strong>, climb toward Floor 10 boss Flowery, and compete for the <strong>Conqueror</strong> leaderboard title.</li>
          <li><strong>Time Chamber AFK Room:</strong> Park your avatar in the Time Chamber whenever stepping away to earn drops every 3 minutes. Plan sessions with our <a href="/meme-defense/traits-farming/#time-chamber">Time Chamber Calculator</a>.</li>
        </ul>
      </div>
      {fig("/assets/meme-defense/frames/meme-rift-floors.webp", "Meme Defense Meme Rift screen showing Top 500 and Top 50 Conqueror rankings, Floor 10 boss Flowery preview, floor ladder, and Begin Floor 1 button")}
    </section>

    {faq_block(faq_items)}
    <section class="related-guides" data-reg></section>"""

    html = shell(
        title="Meme Defense Beginner's Guide: First 30 Minutes & Controls",
        desc=f"Meme Defense Roblox beginner guide: first 30-minute checklist, Mr. B.E.S.T. farming, 30% sell rule, Physical/Magical/True types, Unit Manager (F), and Macro setup.",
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
      <p class="lead">Independent fan-run guides, code tracking, unit tables, and Time Chamber tools for Meme Defense on Roblox.</p>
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
        <p>Game metadata (Place ID {data["place_id"]}, Universe ID {data["universe_id"]}, live availability, and update timestamps) is checked against the public Roblox Games API. Active codes ({len(active_codes)} listed as of {escape(data["updated_display"])}), unit roles, evolution steps, and Trait Shard farming routes are cross-checked across multiple public trackers and in-game footage captures from Release 1.0 (Dec 23–28, 2026). Community rankings and drop rates are clearly labeled and refreshed as patches roll out.</p>
      </div>
    </section>
    <section class="md-section">
      <h2>Section Coverage &amp; Corrections</h2>
      <div class="prose">
        <p>This section covers <a href="/meme-defense/codes/">Codes</a>, <a href="/meme-defense/tier-list/">Unit Tier Lists</a>, <a href="/meme-defense/units-evolutions/">Units &amp; Evolutions</a>, <a href="/meme-defense/traits-farming/">Traits, Farming &amp; Time Chamber Calculator</a>, and our <a href="/meme-defense/beginners-guide/">Beginner&apos;s Guide</a>. Report expired codes, new milestones, or stat changes on our <a href="/meme-defense/contact/">Contact page</a>.</p>
      </div>
    </section>"""

    contact_content = f"""    <header class="guide-head">
      <h1>Contact &amp; Corrections — Meme Defense Guides</h1>
      <p class="byline"><span>Megabonk.org · Updated {escape(data["updated_display"])}</span><span class="byline-tag">Corrections</span></p>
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
        <div class="info-card"><h3><a href="/meme-defense/">Meme Defense Hub</a></h3><p>Overview, live codes strip, and S+ meta anchors.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/codes/">Active Codes</a></h3><p>Copy current milestone codes and check expired rewards.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/tier-list/">Unit Tier List</a></h3><p>Best DPS, Farm, and Support units ranked by role.</p></div>
        <div class="info-card"><h3><a href="/meme-defense/traits-farming/">Traits &amp; AFK Calculator</a></h3><p>Trait Shards routes and Time Chamber yield planner.</p></div>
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
        'section About, Contact, and 404 pages carry no advertising. Interactive copy buttons, unit table filters, and the Time Chamber calculator '
        'run locally in your browser without external requests or persistent storage. External links to Roblox, the Wunderkind Studio group, '
        'and the Meme Defense Discord connect you to those third-party services when opened.</p>'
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
        "authorization": "2026-12-29 Meme Defense /yanjiu local code copy buttons, tier chip highlight, 20-unit filter table, and exact Time Chamber AFK calculator; no network or storage.",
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
                "Visible FAQ and FAQPage JSON-LD share one source in build_meme_defense.py (2026-12-29)."
                if qs else "No FAQPage schema applied on this page (2026-12-29)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo = json.dumps(seo, ensure_ascii=False, indent=2) + "\n"
    new_seo_bytes = new_seo.replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)


def register_seo_and_pages_list(outputs):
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
        f"{SITE}{BASE}traits-farming/",
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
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
    traits_html, traits_qs = build_traits_farming(data, active_codes, shell)
    beg_html, beg_qs = build_beginners(data, active_codes, shell)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, active_codes, shell)

    outputs = [
        ("meme-defense/index.html", home_html, home_qs),
        ("meme-defense/codes/index.html", codes_html, codes_qs),
        ("meme-defense/tier-list/index.html", tier_html, tier_qs),
        ("meme-defense/units-evolutions/index.html", units_html, units_qs),
        ("meme-defense/traits-farming/index.html", traits_html, traits_qs),
        ("meme-defense/beginners-guide/index.html", beg_html, beg_qs),
        ("meme-defense/about/index.html", about_html, []),
        ("meme-defense/contact/index.html", contact_html, []),
        ("meme-defense/404.html", e404_html, []),
    ]

    sync_game_seo_json(outputs)

    for rel, html, _ in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    patch_privacy(data)

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "meme-defense"],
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

    register_seo_and_pages_list(outputs)
    print(f"Built {len(outputs)} Meme Defense pages (hashes={hashes}, clock={as_of_dt.date()}, active_codes={len(active_codes)}) and synced registries.")


def main():
    ap = argparse.ArgumentParser(description="Build Meme Defense game section")
    ap.add_argument("--as-of", help="ISO date/datetime for code clock filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data.updated for CI zero-drift checks")
    args = ap.parse_args()
    build(as_of=args.as_of, anchor_updated=args.as_of_updated)


if __name__ == "__main__":
    main()
