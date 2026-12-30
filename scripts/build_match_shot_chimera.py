#!/usr/bin/env python3
"""Build the Match Shot Chimera GAME_HUB on Megabonk.org.

Single source of truth:
- Game snapshot & tables: data/match-shot-chimera-data.json
- Page manifest: data/match-shot-chimera-pages.json (derived & synced via scripts/register_page.py)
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
GAME = "match-shot-chimera"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-30"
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


def compute_metrics(data: dict) -> dict:
    chars = data["characters"]
    bosses = data["bosses"]
    stage_bosses = [b for b in bosses if b["kind"] != "Miniboss"]
    minibosses = [b for b in bosses if b["kind"] == "Miniboss"]
    upgrades = data["upgrades"]
    ichor_upgs = [u for u in upgrades if u["source"] == "Ichor Permanent"]
    rocket_upgs = [u for u in upgrades if u["source"] == "Upgrade Rocket"]
    levelup_upgs = [u for u in upgrades if u["source"] == "In-Run Level-Up"]
    achs = data["achievements"]
    perry = next((c for c in chars if c["slug"] == "perry"), chars[-1])
    wally = next((c for c in chars if c["slug"] == "wally"), chars[0])
    jeremy = next((c for c in chars if c["slug"] == "jeremy"), chars[0])
    ic = data["ichor_preview_costs"]
    ach_by_api = {a["api_name"]: a for a in achs}
    return {
        "n_chars": len(chars),
        "n_bosses": len(bosses),
        "n_stage_bosses": len(stage_bosses),
        "n_minibosses": len(minibosses),
        "n_upgrades": len(upgrades),
        "n_ichor_upgs": len(ichor_upgs),
        "n_rocket_upgs": len(rocket_upgs),
        "n_levelup_upgs": len(levelup_upgs),
        "n_ichor_steps": len(data.get("ichor_planner_steps", [])),
        "n_mech": len(data.get("patch_1_0_mechanics", [])),
        "n_achs": len(achs),
        "n_diffs": len(data["difficulties"]),
        "n_speeds": len([s for s in data["speeds"] if s["score_bonus"]]),
        "n_platforms": len(data["platforms"]),
        "n_fixes": len(data["fixed_issues"]),
        "perry_hp": perry["base_hp"],
        "wally_hp": wally["base_hp"],
        "jeremy_hp": jeremy["base_hp"],
        "half_heart_coin": data["rocket_half_heart_coin"],
        "full_heart_coin": data["rocket_full_heart_coin"],
        "ichor_mh_r1": ic["match_heal_r1"],
        "ichor_gh_r1": ic["grow_heart_r1"],
        "ichor_da_r2": ic["deadly_ammo_r2"],
        "ichor_da_r3": ic["deadly_ammo_r3"],
        "ichor_mh_r2": ic["match_heal_r2"],
        "char_names": ", ".join(c["name"] for c in chars),
        "crab_pct": ach_by_api.get("beatCrab", {}).get("global_percent", 0.0),
        "carp_pct": ach_by_api.get("beatCarp", {}).get("global_percent", 0.0),
        "hive_pct": ach_by_api.get("beatHive", {}).get("global_percent", 0.0),
        "factory_pct": ach_by_api.get("beatFactory", {}).get("global_percent", 0.0),
        "jeremy_pct": ach_by_api.get("winAsJeremy", {}).get("global_percent", 0.0),
        "wally_pct": ach_by_api.get("winAsWally", {}).get("global_percent", 0.0),
        "perry_pct": ach_by_api.get("winAsPerry", {}).get("global_percent", 0.0),
    }


def fmt_tokens(raw: str, data: dict, m: dict) -> str:
    return (
        str(raw)
        .replace("{PRICE_USD}", str(data["price_usd"]))
        .replace("{PERRY_HP}", str(m["perry_hp"]))
        .replace("{HALF_HEART_COIN}", str(m["half_heart_coin"]))
        .replace("{FULL_HEART_COIN}", str(m["full_heart_coin"]))
        .replace("{ICHOR_MATCH_HEAL_R1}", str(m["ichor_mh_r1"]))
        .replace("{ICHOR_GROW_HEART_R1}", str(m["ichor_gh_r1"]))
        .replace("{ICHOR_DEADLY_R2}", str(m["ichor_da_r2"]))
        .replace("{ICHOR_DEADLY_R3}", str(m["ichor_da_r3"]))
        .replace("{ICHOR_MATCH_HEAL_R2}", str(m["ichor_mh_r2"]))
    )


def latest_updates_list(data: dict, m: dict):
    return [
        {
            "date": data["updated"],
            "text": (
                f"Expanded Patch {data['version']} hub with 4 deep-dive guides (Final Boss Portal & Ending, "
                f"Perry {m['perry_hp']}-HP Build, Wally Shield Build, Speed/10k Score), zero-storage URL-shareable "
                f"Ichor & {m['n_achs']}-Achievement trackers, and refreshed {data['updated']} Steam clear rates."
            ),
            "href": f"{BASE}final-boss-portal-ending/",
        },
        {
            "date": data["release_date"],
            "text": (
                f"Patch {data['version']} full release live on Steam ({data['price_usd']}): added {m['n_achs']} Steam Achievements, "
                f"ending cutscene & replay menu, all-difficulty high scores, control remapping, and Perry {m['perry_hp']} base HP."
            ),
            "href": f"{BASE}speed-score-10k-guide/",
        },
        {
            "date": "2026-10-30",
            "text": (
                f"Beta 0.10–0.11 overhaul: added unlockable 4th Final Boss portal, {data['match_burst_count']} Match Burst weapons "
                f"(x{data['match_burst_levels']} power levels), Formation Bonus, Inventory UI, and speed score bonuses."
            ),
            "href": f"{BASE}ichor-shop-and-upgrades/",
        },
    ]


def discovery_summary(data: dict, m: dict) -> str:
    return (
        f"Patch {data['version']} guide hub covering all {m['n_chars']} characters ({m['char_names']}), "
        f"{m['n_bosses']} bosses & secret portal, {m['n_upgrades']} Ichor/Rocket upgrades, "
        f"{m['n_achs']} Steam achievements, and {data['coop_max_players']}-player local co-op."
    )


def icon_img(rel_path: str, alt: str = "", cls: str = "entity-icon", eager: bool = False) -> str:
    w, h = image_dims(rel_path)
    loading = "" if eager else ' loading="lazy"'
    return f'<img src="{escape(rel_path)}" alt="{escape(alt)}" width="{w}" height="{h}" class="{escape(cls)}"{loading}>'


def shot_figure(rel_path: str, alt: str, eager: bool = False, extra_cls: str = "") -> str:
    w, h = image_dims(rel_path)
    loading = "" if eager else ' loading="lazy"'
    cls_attr = f"game-shot {extra_cls}".strip()
    return (
        f'<figure class="{escape(cls_attr)}">'
        f'<img src="{escape(rel_path)}" alt="{escape(alt)}" width="{w}" height="{h}"{loading}>'
        f"</figure>"
    )


def next_actions_bar(items: list) -> str:
    cards = []
    for href, label, sub in items:
        cards.append(
            f'<a class="next-action-card" href="{escape(href)}">'
            f"<strong>{escape(label)}</strong>"
            f"<span>{escape(sub)}</span>"
            f"</a>"
        )
    return f'<nav class="next-actions" aria-label="Next actions">{"".join(cards)}</nav>'


def faq_block(faqs: list, heading: str = "Frequently Asked Questions") -> str:
    items = []
    for q, a, link_info in faqs:
        link_html = ""
        if link_info:
            l_href, l_label = link_info
            link_html = f'<nav class="faq-link-row" aria-label="Related guide"><a href="{escape(l_href)}">{escape(l_label)}</a></nav>'
        items.append(
            f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p>{link_html}</div>'
        )
    return (
        f'<section id="faq" class="faq-section">'
        f"<h2>{escape(heading)}</h2>"
        f'<div class="faq-list">{"".join(items)}</div>'
        f"</section>"
    )


def shell_page(
    *,
    rel_path: str,
    title: str,
    desc: str,
    canonical: str,
    body_format: str,
    main_html: str,
    data: dict,
    og_image: str,
    is_hub: bool = False,
    is_plain: bool = False,
    is_404: bool = False,
    include_ad: bool = True,
    include_tools: bool = False,
    extra_ld: list = None,
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_v = asset_hash(f"assets/{GAME}/hub.css")
    tools_v = asset_hash(f"assets/{GAME}/tools.js")
    layout_v = asset_hash("assets/guide-article-layout.css")
    mark_v = asset_hash(f"assets/{GAME}/mark.svg")

    body_classes = [f"{GAME}-theme", "guide-layout"]
    if is_hub:
        body_classes.append(f"{GAME}-hub")
    else:
        body_classes.append(f"{GAME}-guide")
    if is_plain:
        body_classes.append("plain-page")

    robots = '<meta name="robots" content="noindex, follow">' if is_404 else '<meta name="robots" content="index, follow">'
    hub_link = f'\n  <link rel="stylesheet" href="/assets/{GAME}/hub.css?v={hub_v}">' if is_hub else ""
    tools_tag = f'\n  <script defer src="/assets/{GAME}/tools.js?v={tools_v}"></script>' if include_tools else ""
    ad_tag = f"\n  {AD}" if (include_ad and not is_plain and not is_404) else ""

    ld_scripts = ""
    if extra_ld:
        for obj in extra_ld:
            ld_scripts += f'\n  <script type="application/ld+json">{safe_json_ld(obj)}</script>'

    og_abs = f"{SITE}{og_image}" if og_image.startswith("/") else og_image
    html_s = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(desc)}">
  {robots}
  <link rel="canonical" href="{escape(canonical)}">
  <meta property="og:type" content="{'website' if is_hub else 'article'}">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(desc)}">
  <meta property="og:url" content="{escape(canonical)}">
  <meta property="og:image" content="{escape(og_abs)}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" type="image/svg+xml" href="/assets/{GAME}/mark.svg?v={mark_v}">
  <link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">
  <link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">{hub_link}{ad_tag}{tools_tag}{ld_scripts}
</head>
<body class="{' '.join(body_classes)}" data-format="{escape(body_format)}">
  <a class="skip-link" href="#main">Skip to main content</a>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="{BASE}">
        <img src="/assets/{GAME}/mark.svg?v={mark_v}" alt="" width="38" height="38">
        <span class="brand-text">
          <span class="brand-title">Match Shot Chimera</span>
          <span class="brand-sub">Patch {escape(data['version'])} Guide &amp; Wiki</span>
        </span>
      </a>
      <nav class="desktop-nav" aria-label="Section navigation" data-reg></nav>
      <details class="mobile-menu">
        <summary>Menu</summary>
        <nav class="mobile-links" aria-label="Mobile navigation" data-reg></nav>
      </details>
    </div>
  </header>
  <main id="main">
{main_html}
  </main>
  <footer class="site-footer" data-reg></footer>
</body>
</html>
"""
    return clean_html(html_s)


def build_manifest_dict(data: dict, m: dict) -> dict:
    updates = latest_updates_list(data, m)
    return {
        "game": GAME,
        "name": "Match Shot Chimera",
        "base": BASE,
        "site": SITE,
        "updated": data["updated"],
        "version": f"Patch {data['version']} ({data['release_date']})",
        "latest_updates": updates,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "beginner", "label": "Beginner"},
            {"id": "characters", "label": "Characters"},
            {"id": "bosses", "label": "Bosses"},
            {"id": "economy", "label": "Ichor Shop"},
            {"id": "achievements", "label": "Achievements"},
            {"id": "platforms", "label": "Co-op & Demo"},
            {"id": "info", "label": "About"},
        ],
        "nav": [
            "beginners-guide",
            "characters",
            "bosses",
            "ichor-shop-and-upgrades",
            "achievements",
        ],
        "footer": {
            "tagline": f"Unofficial Patch {data['version']} database, character builds, boss routes, and {m['n_achs']}-achievement tracker.",
            "disclaimer": f"Fan-run guide section on Megabonk.org. Not affiliated with {data['developer']} ({data['developer_person']}).",
            "version": f"Verified for Steam Patch {data['version']} · Updated {data['updated']}",
            "columns": [
                {
                    "label": "Core Guides & Databases",
                    "sections": [],
                    "links": [
                        {"label": "Beginner Guide & Survival Tips", "href": f"{BASE}beginners-guide/"},
                        {"label": f"Characters & Builds ({m['n_chars']} Roster)", "href": f"{BASE}characters/"},
                        {"label": f"All {m['n_bosses']} Bosses & Secret Portal", "href": f"{BASE}bosses/"},
                        {"label": f"Ichor Shop & Rocket Upgrades ({m['n_upgrades']})", "href": f"{BASE}ichor-shop-and-upgrades/"},
                        {"label": f"All {m['n_achs']} Steam Achievements", "href": f"{BASE}achievements/"},
                        {"label": f"Co-op ({data['coop_max_players']}P), Controls & Demo", "href": f"{BASE}coop-controls-and-platforms/"},
                    ],
                },
                {
                    "label": "Deep-Dive Guides",
                    "sections": [],
                    "links": [
                        {"label": "Final Boss Portal & 1.0 Ending", "href": f"{BASE}final-boss-portal-ending/"},
                        {"label": f"Perry {m['perry_hp']}-HP Build & Reflector", "href": f"{BASE}perry-build/"},
                        {"label": "Wally Shield Wall & x3 Speed Build", "href": f"{BASE}wally-build/"},
                        {"label": "Speed Multipliers, 10k Score & 1.0 Mechanics", "href": f"{BASE}speed-score-10k-guide/"},
                    ],
                },
            ],
            "official": [
                {"label": "Steam Store Page", "href": data["steam_url"]},
                {"label": f"itch.io {data['itch_demo_version']} Demo", "href": data["itch_url"]},
                {"label": "Floating Island Games", "href": data["official_site_url"]},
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
                "title": "Match Shot Chimera Guide & Wiki",
                "section": "home",
                "updated": data["updated"],
                "related": ["beginners-guide", "characters", "bosses", "ichor-shop-and-upgrades"],
            },
            {
                "slug": "beginners-guide",
                "title": "Beginner Guide & Survival Tips",
                "section": "beginner",
                "footer": True,
                "updated": data["updated"],
                "related": ["characters", "ichor-shop-and-upgrades", "bosses", "speed-score-10k-guide"],
            },
            {
                "slug": "characters",
                "title": f"Characters & Builds ({m['n_chars']} Playable)",
                "section": "characters",
                "footer": True,
                "updated": data["updated"],
                "related": ["perry-build", "wally-build", "ichor-shop-and-upgrades", "bosses"],
            },
            {
                "slug": "perry-build",
                "title": f"Perry Build ({m['perry_hp']} HP Patch {data['version']} & Reflector)",
                "section": "characters",
                "footer": True,
                "updated": data["updated"],
                "related": ["characters", "wally-build", "ichor-shop-and-upgrades", "final-boss-portal-ending"],
            },
            {
                "slug": "wally-build",
                "title": "Wally Shield Wall & High-Speed Build",
                "section": "characters",
                "footer": True,
                "updated": data["updated"],
                "related": ["characters", "perry-build", "speed-score-10k-guide", "bosses"],
            },
            {
                "slug": "bosses",
                "title": f"All {m['n_bosses']} Bosses & Secret Portal",
                "section": "bosses",
                "footer": True,
                "updated": data["updated"],
                "related": ["final-boss-portal-ending", "characters", "ichor-shop-and-upgrades", "achievements"],
            },
            {
                "slug": "final-boss-portal-ending",
                "title": "Secret 4th Final Boss Portal & 1.0 Ending",
                "section": "bosses",
                "footer": True,
                "updated": data["updated"],
                "related": ["bosses", "speed-score-10k-guide", "wally-build", "achievements"],
            },
            {
                "slug": "ichor-shop-and-upgrades",
                "title": f"Ichor Shop & Rocket Upgrades ({m['n_upgrades']})",
                "section": "economy",
                "footer": True,
                "updated": data["updated"],
                "related": ["speed-score-10k-guide", "perry-build", "beginners-guide", "achievements"],
            },
            {
                "slug": "speed-score-10k-guide",
                "title": "Speed Multipliers, 10k Score & 1.0 Mechanics",
                "section": "economy",
                "footer": True,
                "updated": data["updated"],
                "related": ["wally-build", "final-boss-portal-ending", "ichor-shop-and-upgrades", "achievements"],
            },
            {
                "slug": "achievements",
                "title": f"All {m['n_achs']} Steam Achievements",
                "section": "achievements",
                "footer": True,
                "updated": data["updated"],
                "related": ["speed-score-10k-guide", "final-boss-portal-ending", "perry-build", "wally-build"],
            },
            {
                "slug": "coop-controls-and-platforms",
                "title": f"Co-op ({data['coop_max_players']}P), Controls & Demo",
                "section": "platforms",
                "footer": True,
                "updated": data["updated"],
                "related": ["beginners-guide", "characters", "achievements", "bosses"],
            },
            {
                "slug": "about",
                "title": "About This Match Shot Chimera Guide",
                "section": "info",
                "plain": True,
                "updated": data["updated"],
                "related": [],
            },
            {
                "slug": "contact",
                "title": "Contact Match Shot Chimera Guide",
                "section": "info",
                "plain": True,
                "updated": data["updated"],
                "related": [],
            },
        ],
    }


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    outputs = {}
    faqs_by_rel = {}
    updates = latest_updates_list(data, m)

    # ------------------------------------------------------------------
    # 1. HUB HOMEPAGE (F9)
    # ------------------------------------------------------------------
    hw, hh = image_dims(f"/assets/{GAME}/promo/hero-arena-1280.webp")
    roster_cards = []
    for ch in data["characters"]:
        ch_href = (
            f"{BASE}perry-build/"
            if ch["slug"] == "perry"
            else (f"{BASE}wally-build/" if ch["slug"] == "wally" else f"{BASE}characters/?char=jeremy#char-jeremy")
        )
        roster_cards.append(
            f'<a class="msc-roster-card" href="{escape(ch_href)}">'
            f'{icon_img(ch["icon"], alt="", cls="", eager=True)}'
            f'<span class="msc-roster-meta">'
            f'<strong>{escape(ch["name"])} · {ch["base_hp"]} HP</strong>'
            f'<span>{escape(ch["skill_name"])} — {escape(ch["role"])}</span>'
            f"</span></a>"
        )

    task_cards_spec = [
        (
            "beginners-guide/",
            "Beginner Guide & Early Survival",
            f"Learn the pupil weak point, grid-aware block matching, Upgrade Rocket timing, and first {m['half_heart_coin']}-coin shop tips.",
            "Start here · 6-step run loop",
            "/assets/match-shot-chimera/icons/upgrade-rocket.webp",
            True,
        ),
        (
            "bosses/",
            f"All {m['n_bosses']} Bosses & Secret 4th Portal",
            f"Filter all {m['n_stage_bosses']} stage/secret bosses and {m['n_minibosses']} minibosses, counterplay, and post-Level-3 portal access.",
            f"Database · {m['n_bosses']} encounters",
            "/assets/match-shot-chimera/icons/ach-beatHive.webp",
            True,
        ),
        (
            "characters/",
            f"Characters & Builds ({m['n_chars']} Roster)",
            f"Compare Jeremy ({m['jeremy_hp']} HP), Wally ({m['wally_hp']} HP), and Patch {data['version']} Perry ({m['perry_hp']} HP) with the shareable Run Planner.",
            f"Build Planner · {m['n_chars']} chimeras",
            "/assets/match-shot-chimera/icons/ach-winAs3.webp",
            False,
        ),
        (
            "ichor-shop-and-upgrades/",
            f"Ichor Shop & Rocket Upgrades ({m['n_upgrades']})",
            f"Plan Formation Bonus, Scouts, {data['match_burst_count']} Match Burst weapons, and Big Gains 10-upgrade routes with the Ichor Planner.",
            f"Economy Tool · {m['n_ichor_upgs']} Ichor + {m['n_rocket_upgs']} Rocket",
            "/assets/match-shot-chimera/icons/ichor-deadly-ammo.webp",
            False,
        ),
        (
            "achievements/",
            f"All {m['n_achs']} Steam Achievements",
            f"URL-shareable {m['n_achs']}-achievement checklist with {data['updated']} Steam global unlock snapshots across {m['n_diffs']} difficulties and {m['n_speeds']} speed tiers.",
            f"100% Tracker · {m['n_achs']} unlocks",
            "/assets/match-shot-chimera/icons/ach-winDifficulty3.webp",
            False,
        ),
        (
            "coop-controls-and-platforms/",
            f"Co-op ({data['coop_max_players']}P), Controls & Demo",
            f"{data['coop_max_players']}-player local co-op rez rules, Remote Play Together, 1.0 remapping, SteamOS, and Steam vs itch.io demo.",
            f"Platforms · {data['storage_mb']} MB · {data['price_usd']}",
            "/assets/match-shot-chimera/icons/ach-lose10.webp",
            False,
        ),
    ]
    task_cards_html = []
    for href, heading, summary, tag, ic, featured in task_cards_spec:
        cls = "msc-task-card is-featured" if featured else "msc-task-card"
        task_cards_html.append(
            f'<a class="{cls}" href="{BASE}{href}">'
            f'<span class="msc-task-top">{icon_img(ic, alt="", cls="", eager=featured)}<h3>{escape(heading)}</h3></span>'
            f"<p>{escape(summary)}</p>"
            f'<span class="msc-task-tag">{escape(tag)}</span>'
            f"</a>"
        )

    deep_dive_spec = [
        (
            "final-boss-portal-ending/",
            "Final Boss Portal & 1.0 Ending",
            f"Unlock the post-Level-3 portal ({m['hive_pct']:.1f}% global clear), Patch {data['version']} HP rebalance, ending cutscene & replay menu.",
            "Secret Boss · F5 Route",
            "/assets/match-shot-chimera/icons/ach-beatHive.webp",
        ),
        (
            "perry-build/",
            f"Perry {m['perry_hp']}-HP Build & Reflector",
            f"Survive Patch {data['version']}'s {m['perry_hp']}-HP rebalance with Swap Parry timing, Grow Heart priority, and Reflector ({m['perry_pct']:.1f}% clear).",
            f"Character Build · {m['perry_hp']} HP",
            "/assets/match-shot-chimera/icons/ach-winAsPerry.webp",
        ),
        (
            "wally-build/",
            "Wally Shield Wall & x3 Speed",
            f"Master 2-hit Shield Wall drops for Difficulty 2–3, x3 speed runs, and Wally Was Here ({m['wally_pct']:.1f}% global clear).",
            f"Character Build · {m['wally_hp']} HP",
            "/assets/match-shot-chimera/icons/ach-winAsWally.webp",
        ),
        (
            "speed-score-10k-guide/",
            "Speed x3, 10k Score & 1.0 Mechanics",
            f"Stack Beta 0.11+ speed score bonuses, bank 1,000 coins for Big Ticket Item, and check all {m['n_mech']} Patch {data['version']} mechanics.",
            "Endgame Tool · 10k Route",
            "/assets/match-shot-chimera/icons/ach-score10k.webp",
        ),
    ]
    deep_cards_html = []
    for href, heading, summary, tag, ic in deep_dive_spec:
        deep_cards_html.append(
            f'<a class="msc-deep-card" href="{BASE}{href}">'
            f'<span class="msc-task-top">{icon_img(ic, alt="", cls="")}<h3>{escape(heading)}</h3></span>'
            f"<p>{escape(summary)}</p>"
            f'<span class="msc-task-tag">{escape(tag)}</span>'
            f"</a>"
        )

    stage_bosses = [b for b in data["bosses"] if b["kind"] != "Miniboss"]
    boss_chips = []
    for b in stage_bosses:
        pct_label = f"{b['global_unlock_pct']:.1f}% Steam clear" if b["global_unlock_pct"] is not None else "Miniboss"
        chip_href = (
            f"{BASE}final-boss-portal-ending/"
            if b["slug"] == "final-boss-homeworld"
            else f"{BASE}bosses/?boss={escape(b['slug'])}#boss-{escape(b['slug'])}"
        )
        boss_chips.append(
            f'<a class="msc-boss-chip" href="{chip_href}">'
            f'{icon_img(b["icon"], alt="", cls="")}'
            f'<span class="msc-boss-chip-info"><strong>{escape(b["name"])}</strong>'
            f'<span>{escape(b["level"])} · {escape(pct_label)}</span></span></a>'
        )

    updates_html = "".join(
        f'<li><time datetime="{escape(u["date"])}">{escape(u["date"])}</time>'
        f'<a href="{escape(u["href"])}">{escape(u["text"])}</a></li>'
        for u in updates
    )

    hub_faqs = [
        (
            "When did Match Shot Chimera 1.0 release and how much does it cost?",
            f"Match Shot Chimera exited Early Access with Patch {data['version']} on {data['release_date']} for {data['price_usd']} USD on Steam (Windows, macOS, and Linux/SteamOS), after launching in Early Access on {data['ea_release_date']}.",
            (f"{BASE}coop-controls-and-platforms/", "See full platform specs & requirements"),
        ),
        (
            "Is there a free demo for Match Shot Chimera?",
            f"As of {data['updated']}, Steam lists no active free demo package, but developer {data['developer_person']} still hosts a free early {data['itch_demo_version']} demo on itch.io ({data['itch_demo_sizes_mb']['windows']} MB on Windows) that predates Wally, Perry, Ichor spending, and Local Co-op.",
            (f"{BASE}coop-controls-and-platforms/#demo", "Compare Steam 1.0 vs itch.io Alpha Demo"),
        ),
        (
            "What are the differences between Jeremy, Wally, and Perry?",
            f"Jeremy ({m['jeremy_hp']} HP) charges Focus Fire (2x fire rate, 0.5x spread), Wally ({m['wally_hp']} HP) charges a shield bubble that drops a temporary shield wall after breaking, and Perry ({m['perry_hp']} HP in Patch {data['version']}) parries enemy shots when swapping held blocks.",
            (f"{BASE}characters/", "Open the Run & Challenge Planner"),
        ),
        (
            "How do you unlock the secret 4th final boss and 1.0 ending cutscene?",
            f"Defeat King Killion Billions at the end of Level 3 (Space) to open the glowing blue space portal, clear the unlockable 4th Final Boss (Homeworld achievement) to watch Patch {data['version']}'s hand-drawn ending cutscene and credits, and rewatch anytime from the Cutscene Replay Menu.",
            (f"{BASE}final-boss-portal-ending/", "Read the Final Boss Portal & Ending guide"),
        ),
        (
            f"Why can I not afford {m['half_heart_coin']}-coin items at the first Upgrade Rocket shop?",
            f"Early runs without meta-upgrades frequently arrive below the {m['half_heart_coin']}-coin Half Heart threshold. Unlock Formation Bonus and Scouts in the Ichor Shop first so careful aim and mid-run Scout pickups fund Match Burst weapons and heals.",
            (f"{BASE}ichor-shop-and-upgrades/#ichor-planner", "Open the Ichor Priority & Budget Planner"),
        ),
        (
            "Does Match Shot Chimera support co-op and Steam Deck?",
            f"Yes—it supports up to {data['coop_max_players']}-player local shared-screen co-op and Steam Remote Play Together (carry-your-friends rez mode, no separate online matchmaking), plus a native Linux/SteamOS build with full controller support.",
            (f"{BASE}coop-controls-and-platforms/#coop", "View 4-player co-op rez mechanics"),
        ),
    ]

    hub_main = f"""
    <section class="msc-hero">
      <div class="msc-hero-inner">
        <div>
          <div class="msc-tri-blocks" aria-hidden="true">
            <span class="tb-red"></span><span class="tb-blue"></span><span class="tb-yellow"></span>
            <span class="tb-tag">Unofficial Fan Wiki · Patch {escape(data['version'])}</span>
          </div>
          <h1>Match Shot Chimera Guide &amp; Wiki</h1>
          <div class="msc-status-bar">
            <span>Steam · Win / Mac / SteamOS</span>
            <span>{escape(data['price_usd'])} USD</span>
            <span>Patch {escape(data['version'])} ({escape(data['release_date'])})</span>
            <span>Updated {escape(data['updated'])}</span>
          </div>
          <p class="msc-hero-lead">Patch {escape(data['version'])} wiki for {escape(data['developer'])}'s match-3 shmup: compare all {m['n_chars']} chimeras, unlock the secret 4th boss portal, plan Ichor buys, and track {m['n_achs']} Steam achievements.</p>
          <div class="msc-hero-cta">
            <a class="btn-primary" href="{BASE}beginners-guide/">Beginner Guide</a>
            <a class="btn-secondary" href="{BASE}final-boss-portal-ending/">4th Boss &amp; Ending</a>
          </div>
        </div>
        <div class="msc-hero-frame">
          <img src="/assets/{GAME}/promo/hero-arena-1280.webp" alt="Match Shot Chimera Maw Maw factory boss battle with exploding yellow and blue match-3 blocks" width="{hw}" height="{hh}" fetchpriority="high">
          <span class="msc-hero-badge">Patch {escape(data['version'])} · {m['n_achs']} Achievements · {data['coop_max_players']}P Local Co-op</span>
        </div>
      </div>
    </section>

    <div class="msc-roster-band" aria-label="Playable Chimeras">
      <div class="msc-roster-grid">{"".join(roster_cards)}</div>
    </div>

    <div class="msc-wrap">
      <div class="msc-quick-jumps" aria-label="Quick section jumps">
        <a href="#guides">Core Guides</a>
        <a href="#deep-dives">4 Deep Dives</a>
        <a href="#boss-preview">{m['n_stage_bosses']} Main Bosses</a>
        <a href="#updates">Patch Updates</a>
        <a href="#directory">Topic Index</a>
        <a href="#faq">{len(hub_faqs)} FAQs</a>
      </div>

      <section id="guides">
        <div class="msc-section-head">
          <h2>Core Guides &amp; Interactive Databases</h2>
          <p>{len(task_cards_spec)} core Patch {escape(data['version'])} sections · live URL-shareable tools</p>
        </div>
        <div class="msc-entries-board" data-hub-entries>
          {"".join(task_cards_html)}
        </div>
      </section>

      <section id="deep-dives" class="msc-deep-band">
        <div class="msc-section-head">
          <h2>Deep-Dive Patch {escape(data['version'])} Single-Entity Guides</h2>
          <p>Focused routes for 0.0% Steam unlocks, character builds &amp; 1.0 mechanics</p>
        </div>
        <div class="msc-deep-grid">
          {"".join(deep_cards_html)}
        </div>
      </section>

      <section id="boss-preview" class="msc-preview-band">
        <h2>Patch {escape(data['version'])} Boss Roster &amp; Steam Clear Rates</h2>
        <p class="msc-preview-sub">Steam global unlock percentage snapshot sampled on {escape(data['updated'])}. Select any boss to open its filtered counterplay or the secret 4th portal guide.</p>
        <div class="msc-boss-preview-grid">{"".join(boss_chips)}</div>
        <div class="msc-preview-actions">
          <a class="btn-secondary" href="{BASE}bosses/?level=Level%201#boss-table">Filter Level 1 Bosses</a>
          <a class="btn-secondary" href="{BASE}achievements/?cat=Bosses#ach-table">Filter All {m['n_stage_bosses']} Boss Achievements</a>
          <a class="btn-primary" href="{BASE}ichor-shop-and-upgrades/?preset=first-clear#ichor-planner">Open Ichor Priority Planner</a>
        </div>
      </section>

      <section class="msc-two-col" aria-label="Updates and directory">
        <div id="updates" class="msc-box">
          <h2>Latest Updates</h2>
          <ul class="msc-updates-list">{updates_html}</ul>
        </div>
        <div id="directory" class="msc-box">
          <h2>Browse by Player Task</h2>
          <div class="msc-groups-grid">
            <div class="msc-group-item">
              <h3>Getting Started</h3>
              <p>Pupil weak point, grid-aware spawns, controls, and demo options.</p>
              <ul>
                <li><a href="{BASE}beginners-guide/">Beginner Guide &amp; Survival Tips</a></li>
                <li><a href="{BASE}coop-controls-and-platforms/">Co-op ({data['coop_max_players']}P), Controls &amp; Demo</a></li>
              </ul>
            </div>
            <div class="msc-group-item">
              <h3>Characters &amp; Builds</h3>
              <p>3-character comparison plus dedicated Perry &amp; Wally routes.</p>
              <ul>
                <li><a href="{BASE}characters/">Characters &amp; Run Planner ({m['n_chars']})</a></li>
                <li><a href="{BASE}perry-build/">Perry {m['perry_hp']}-HP Swap Parry Build</a></li>
                <li><a href="{BASE}wally-build/">Wally Shield Wall &amp; x3 Speed Build</a></li>
              </ul>
            </div>
            <div class="msc-group-item">
              <h3>Bosses &amp; Secret Ending</h3>
              <p>All {m['n_bosses']} encounters, armored minibosses, and 1.0 cutscene replay.</p>
              <ul>
                <li><a href="{BASE}bosses/">All {m['n_bosses']} Bosses &amp; Minibosses</a></li>
                <li><a href="{BASE}final-boss-portal-ending/">Secret 4th Final Boss Portal &amp; Ending</a></li>
              </ul>
            </div>
            <div class="msc-group-item">
              <h3>Economy, Speed &amp; 100%</h3>
              <p>Ichor planner, 1,000-coin banking, x3 speed, and {m['n_achs']} unlocks.</p>
              <ul>
                <li><a href="{BASE}ichor-shop-and-upgrades/">Ichor Shop &amp; Rocket Upgrades ({m['n_upgrades']})</a></li>
                <li><a href="{BASE}speed-score-10k-guide/">Speed Multipliers, 10k Score &amp; 1.0 Mechanics</a></li>
                <li><a href="{BASE}achievements/">All {m['n_achs']} Steam Achievements Tracker</a></li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      <section id="about-game" class="comic-panel">
        <h2>About Match Shot Chimera</h2>
        <p>Developed solo by {escape(data['developer_person'])} ({escape(data['developer'])}), <strong>Match Shot Chimera</strong> fuses vertical bullet-hell dodging with live match-3 color-block detonations. Alien mechanovirus Typhon has invaded Earth, and Biochimera Jeremy (alongside unlockables Wally and Perry) blasts enemies to drop color blocks, trigger chain explosions for XP, and invest Ichor between runs. You can get the full Patch {escape(data['version'])} release on the <a href="{escape(data['steam_url'])}" target="_blank" rel="noopener noreferrer">Match Shot Chimera Steam store page</a> or test the older free {escape(data['itch_demo_version'])} prototype on the <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Tyrus itch.io page</a>.</p>
      </section>

      {faq_block(hub_faqs, "Match Shot Chimera FAQ")}
    </div>
"""
    outputs[f"{GAME}/index.html"] = shell_page(
        rel_path=f"{GAME}/index.html",
        title="Match Shot Chimera Guide: Characters, Bosses & Ichor",
        desc=(
            f"Patch {data['version']} Match Shot Chimera wiki: compare all {m['n_chars']} characters, "
            f"{m['n_bosses']} bosses & secret portal, {m['n_upgrades']} Ichor/Rocket upgrades, and {m['n_achs']} achievements."
        ),
        canonical=f"{SITE}{BASE}",
        body_format="hub",
        main_html=hub_main,
        data=data,
        og_image=f"/assets/{GAME}/promo/hero-arena-1280.webp",
        is_hub=True,
        include_ad=True,
        include_tools=False,
    )
    faqs_by_rel[f"{GAME}/index.html"] = [(q, a) for q, a, _ in hub_faqs]

    # ------------------------------------------------------------------
    # 2. BEGINNER GUIDE (F8 beginner)
    # ------------------------------------------------------------------
    beg_faqs = [
        (
            "Where is the player hitbox in Match Shot Chimera?",
            "Your weak point is specifically the dark pupil inside your chimera's eye—not the outer black body silhouette. Wally's charged shield bubble has a much larger hitbox than the standard pupil.",
            None,
        ),
        (
            "When do you level up during a run in Patch 1.0?",
            "Level-ups no longer interrupt active waves. XP levels queue on your HUD and trigger all at once after defeating a miniboss or stage boss when the Upgrade Rocket arrives; you can inspect active pickups anytime in the pause Inventory UI.",
            None,
        ),
        (
            "What should I spend my first Ichor on?",
            f"Buy Match Heal Rank 1 ({m['ichor_mh_r1']} Ichor in EA preview UI) and Grow Heart Rank 1 ({m['ichor_gh_r1']} Ichor in EA preview UI) for immediate survival, then unlock Formation Bonus and Scouts so you can afford Match Burst weapons in the Upgrade Rocket.",
            (f"{BASE}ichor-shop-and-upgrades/#ichor-planner", "Open the interactive Ichor Priority Planner"),
        ),
    ]
    beg_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Beginner Guide &amp; Survival Tips</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])}</span></p>

    <div class="answer-box">
      <p><strong>First 30 minutes checklist:</strong> Start with <strong>Jeremy</strong> ({m['jeremy_hp']} HP), dodge around your <strong>eye pupil</strong> rather than your outer silhouette, fire matching blocks into enemy grids to burst damage and XP, spend queued level-ups at the post-miniboss <strong>Upgrade Rocket</strong>, and unlock <strong>Formation Bonus</strong> + <strong>Scouts</strong> in the Ichor Shop before chasing higher difficulties.</p>
      <ol class="step-list">
        <li><strong>Track your pupil hitbox:</strong> Only hits to the central eye pupil deal heart damage; ignore grazing bullets touching your outer tentacles.</li>
        <li><strong>Prioritize color matches over raw gunfire:</strong> Loose color spawns actively account for enemy grid contents, so matching 3 identical blocks triggers reliable explosions, pierces armored minibosses like Sunbeam, and drops XP gems.</li>
        <li><strong>Clear screens quickly to accelerate pacing:</strong> Emptying waves spawns the next formation sooner and speeds up dynamic level scroll (tuned further on Level 2 in Patch {escape(data['version'])}).</li>
        <li><strong>Check queued levels &amp; Pause Inventory UI:</strong> XP levels trigger in one batch at the Upgrade Rocket, and the Beta 0.11+ pause menu Inventory UI shows every active Match Burst and upgrade card mid-run.</li>
        <li><strong>Do not panic if you lack {m['half_heart_coin']} coins on run 1:</strong> Early runs without Formation Bonus often fall short of the {m['half_heart_coin']}-coin Half Heart; bank Ichor after death and unlock economy upgrades first.</li>
        <li><strong>Beat Level 1 once to open alternate bosses:</strong> Clearing Heliclawpter unlocks Carpy Die 'em in Level 1; clearing Level 2 unlocks Maw Maw; beating Level 3 opens the secret 4th boss portal and 1.0 ending.</li>
      </ol>
    </div>

    {next_actions_bar([
        (f"{BASE}ichor-shop-and-upgrades/?preset=first-clear#ichor-planner", "Ichor First-Clear Plan", "Fix early coin shortages"),
        (f"{BASE}characters/?preset=first-clear#run-planner", "Run & Achievement Planner", "Build Jeremy Diff 0 route"),
        (f"{BASE}final-boss-portal-ending/", "Secret 4th Boss & Ending", "Post-Level-3 portal steps"),
        (f"{BASE}speed-score-10k-guide/", "Patch 1.0 Mechanics & 10k", "Scroll speed, Inventory & x3"),
    ])}

    <div class="toc-bar" aria-label="On this page">
      <a href="#weak-point">Pupil Hitbox</a>
      <a href="#core-loop">Match-3 &amp; Grid RNG</a>
      <a href="#upgrade-rocket">Upgrade Rocket &amp; Coins</a>
      <a href="#early-mistakes">Common Early Mistakes</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="weak-point" class="prose-block">
      <h2>Master Your Pupil Weak Point First</h2>
      <p>Like classic bullet-hell shmups, Match Shot Chimera gives you a tiny center hurtbox—specifically the <strong>pupil</strong> inside your chimera's eye. Alpha 0.9 added an explicit weak-point diagram to the in-game tutorial because new players frequently over-dodge and fly straight into walls or laser lanes trying to protect their outer outline.</p>
      {shot_figure("/assets/match-shot-chimera/frames/weak-point-pupil.webp", "In-game tutorial graphic pointing a magenta line directly to the chimera's central eye pupil labeled WEAK POINT", eager=True)}
      <p>Note one major exception: when playing <a href="{BASE}wally-build/">Wally</a>, holding charge raises a circular shield bubble that is much larger than the standard pupil weak point. Use it intentionally to absorb two hits and drop a protective shield wall instead of grazing stray pellets.</p>
    </section>

    <section id="core-loop" class="prose-block">
      <h2>The Match-3 Shooting &amp; Grid-Aware Block Loop</h2>
      <p>Enemies carry embedded 2x2, 3x1, or 4x3 color grids (red, blue, and yellow) and drop loose colored blocks you can hold and swap. Loose block spawns factor in the colors currently inside active enemy grids, and Patch {escape(data['version'])} further improved boss block randomness—making deliberate 3-match chains the fastest path to <a href="{BASE}achievements/?ach=playerLevel15#ach-playerLevel15">XP Level 15 (Well Matched)</a>.</p>
      {shot_figure("/assets/match-shot-chimera/frames/spear-squid-manta-800.webp", "Level 1 Spear Squid formation with chevron telegraph lines beside a black manta enemy exposing two red match blocks and one open slot")}
      <p>Watch for visual telegraphs before lining up a match: Spear Squids paint diagonal chevron flight lanes across the arena, and Level 2 factory hazards project vertical <code>WARNING</code> tracks before firing. Finish the dodge first, then drop the third block during the recovery window.</p>
    </section>

    <section id="upgrade-rocket" class="prose-block">
      <h2>Upgrade Rocket Timing &amp; Early Economy</h2>
      <p>After clearing a miniboss or stage boss, the <strong>Upgrade Rocket</strong> flies in to process all banked XP level-ups at once and open a coin shop selling healing hearts (<strong>{m['half_heart_coin']} Coins</strong> for Half Heart, <strong>{m['full_heart_coin']} Coins</strong> for Full Heart) alongside {data['match_burst_count']} upgradable <strong>Match Burst</strong> weapons.</p>
      {shot_figure("/assets/match-shot-chimera/frames/upgrade-rocket-shop.webp", "Upgrade Rocket shop screen showing a 200-coin half heart heal and a 400-coin full heart heal beside the level up rocket")}
      <p>If your first dozen runs reach the rocket with only 120–150 coins, your run is not bugged—the early economy is designed around unlocking <strong>Formation Bonus</strong> and <strong>Scouts</strong> in the <a href="{BASE}ichor-shop-and-upgrades/">Ichor Shop</a>. Once unlocked, precision formation clears and coin Scouts easily fund top-tier Match Burst levels.</p>
    </section>

    <section id="early-mistakes" class="prose-block">
      <h2>Four Early Mistakes to Avoid</h2>
      <ol class="step-list">
        <li><strong>Ignoring Scouts in the Ichor Shop:</strong> Without Scouts, Level 1 and Level 2 bosses spawn randomly after unlock and you miss large mid-run coin or XP pickups.</li>
        <li><strong>Shooting Sunbeam's armor with normal bullets:</strong> Against the Level 2 <a href="{BASE}bosses/?boss=sunbeam#boss-sunbeam">Sunbeam</a> miniboss, regular shots deflect off its shell—set up match-3 blasts to break through.</li>
        <li><strong>Taking Perry before buying Grow Heart:</strong> Patch {escape(data['version'])} set <a href="{BASE}perry-build/">Perry</a> to {m['perry_hp']} base HP. Grab at least one rank of Grow Heart ({m['ichor_gh_r1']} Ichor in EA preview UI) before pushing a full Perry clear.</li>
        <li><strong>Skipping high-speed settings on score runs:</strong> Pre-game speed settings (x1.5 to x3.0) add score bonuses—essential when chasing 5,000 and 10,000 single-run score achievements in our <a href="{BASE}speed-score-10k-guide/">Speed &amp; 10k Score Guide</a>.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/zapper-network-800.webp", "Level 3 Space stage with intersecting orange laser beams from a Zapper Network and a 2x2 enemy block cluster")}
      <p>Need control remapping, 4-player couch co-op, or Steam Deck setup? Jump to the <a href="{BASE}coop-controls-and-platforms/">Co-op, Controls &amp; Platforms Guide</a>, or check the <a href="{escape(data['steam_url'])}" target="_blank" rel="noopener noreferrer">official Steam store page</a> for the full Patch {escape(data['version'])} build.</p>
    </section>

    {faq_block(beg_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/beginners-guide/index.html"] = shell_page(
        rel_path=f"{GAME}/beginners-guide/index.html",
        title="Match Shot Chimera Beginner Guide & Early Survival Tips",
        desc=(
            f"Patch {data['version']} Match Shot Chimera beginner guide: master the pupil weak point, match-3 loop, "
            f"Upgrade Rocket {m['half_heart_coin']}-coin shop, and first Ichor buys."
        ),
        canonical=f"{SITE}{BASE}beginners-guide/",
        body_format="beginner",
        main_html=beg_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/weak-point-pupil.webp",
        include_ad=True,
        include_tools=False,
    )
    faqs_by_rel[f"{GAME}/beginners-guide/index.html"] = [(q, a) for q, a, _ in beg_faqs]

    # ------------------------------------------------------------------
    # 3. CHARACTERS & BUILDS + RUN PLANNER 2.0 (F2 build)
    # ------------------------------------------------------------------
    loadout_parts = [
        (f"Jeremy ({m['jeremy_hp']} HP)", "Focus Fire 2x rate / 0.5x spread", "/assets/match-shot-chimera/icons/ach-winAsJeremy.webp"),
        (f"Wally ({m['wally_hp']} HP)", "Shield Bubble + wall on break", "/assets/match-shot-chimera/icons/ach-winAsWally.webp"),
        (f"Perry ({m['perry_hp']} HP)", "Parries shots on block swap", "/assets/match-shot-chimera/icons/ach-winAsPerry.webp"),
        ("Formation Bonus", "Core Ichor coin engine", "/assets/match-shot-chimera/icons/ach-spendCoin10k.webp"),
        ("Scouts", "Choose boss & coin/XP payouts", "/assets/match-shot-chimera/icons/scouts-emblem.webp"),
        ("Grow Heart", f"+1 permanent heart ({m['ichor_gh_r1']} Ichor EA preview)", "/assets/match-shot-chimera/icons/ichor-grow-heart.webp"),
        ("Match Heal", "+25% 1/4 heart on match", "/assets/match-shot-chimera/icons/ichor-match-heal.webp"),
        ("Deadly Ammo", "+10% shot damage per rank", "/assets/match-shot-chimera/icons/ichor-deadly-ammo.webp"),
        ("Big Shot", "+30% shot size & damage", "/assets/match-shot-chimera/icons/upgrade-big-shot.webp"),
        ("Side Assist", "Flanking wave-clear firepower", "/assets/match-shot-chimera/icons/upgrade-side-assist.webp"),
    ]
    loadout_chips = "".join(
        f'<div class="loadout-item">'
        f'{icon_img(ic, alt="", cls="", eager=(idx < 4))}'
        f'<div><strong>{escape(nm)}</strong><span>{escape(note)}</span></div></div>'
        for idx, (nm, note, ic) in enumerate(loadout_parts)
    )

    char_profiles_html = []
    for ch in data["characters"]:
        deep_link = ""
        if ch["slug"] == "perry":
            deep_link = f'<p><a class="btn-secondary" href="{BASE}perry-build/">Read Full Perry {m["perry_hp"]}-HP Build Guide</a></p>'
        elif ch["slug"] == "wally":
            deep_link = f'<p><a class="btn-secondary" href="{BASE}wally-build/">Read Full Wally Shield Wall Build Guide</a></p>'
        char_profiles_html.append(
            f'<article id="char-{escape(ch["slug"])}" class="profile-card">'
            f'<div class="profile-head">{icon_img(ch["icon"], alt="", cls="")}'
            f'<div><h3>{escape(ch["name"])} · {ch["base_hp"]} Base HP</h3>'
            f'<span class="badge badge-blue">{escape(ch["role"])}</span></div></div>'
            f'<p><strong>Active Mechanic:</strong> {escape(ch["skill_exact"])}</p>'
            f'<p><strong>Best For:</strong> {escape(ch["best_for"])}</p>'
            f'<p><strong>Tradeoff:</strong> {escape(ch["tradeoff"])}</p>'
            f'<p><strong>Unlock &amp; Note:</strong> {escape(ch["unlock"])}. {escape(ch["hp_note"])}.</p>'
            f'{deep_link}'
            f'{shot_figure(ch["frame"], ch["frame_alt"])}'
            f"</article>"
        )

    planner_payload = {
        "version": data["version"],
        "rocket_half_heart_coin": m["half_heart_coin"],
        "ichor_preview_costs": data["ichor_preview_costs"],
        "characters": data["characters"],
        "difficulties": data["difficulties"],
        "speeds": data["speeds"],
        "achievements": data["achievements"],
    }
    char_opts = "".join(f'<option value="{escape(c["slug"])}">{escape(c["name"])} ({c["base_hp"]} HP)</option>' for c in data["characters"])
    diff_opts = "".join(f'<option value="{d["level"]}">{escape(d["label"])}</option>' for d in data["difficulties"])
    speed_opts = "".join(f'<option value="{escape(s["id"])}">{escape(s["label"])}</option>' for s in data["speeds"])

    char_faqs = [
        (
            "Who is the best character for your first win in Match Shot Chimera?",
            f"Jeremy ({m['jeremy_hp']} HP) is the most reliable starter for Difficulty 0 because Focus Fire doubles fire rate and halves spread against stationary boss grids. Once unlocked, Wally ({m['wally_hp']} HP) is the safest pick for learning dense Level 2–3 bullet patterns.",
            None,
        ),
        (
            "Did Patch 1.0 change Perry's health?",
            f"Yes. The Patch {data['version']} changelog ({data['release_date']}) explicitly lowered Perry to {m['perry_hp']} base HP to balance his swap-parry bullet clearing, making Grow Heart and Match Heal top Ichor priorities for Reflector achievement runs.",
            (f"{BASE}perry-build/", f"Open the full Perry {m['perry_hp']}-HP Build Guide"),
        ),
        (
            "Does Big Shot hurt Jeremy's accuracy?",
            "Big Shot adds +30% shot size and damage at the cost of -15% fire rate and +15% spread, but Jeremy's Focus Fire cuts spread to 0.5x and doubles fire rate—neutralizing both downsides during boss burst windows.",
            None,
        ),
    ]

    char_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Characters &amp; Best Builds (Patch {escape(data['version'])})</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_chars']} Playable Chimeras</span></p>

    <div class="loadout">
      <p><strong>Recommended Patch {escape(data['version'])} Clear Setup:</strong> Run <strong>Jeremy</strong> ({m['jeremy_hp']} HP) for Boss Burst or <strong>Wally</strong> ({m['wally_hp']} HP) for Bullet Curtain Safety; pair <strong>Formation Bonus + Scouts + Match Heal</strong> in the Ichor Shop with <strong>Match Burst Weapons + Big Shot + Side Assist</strong> during runs. If running <strong>Perry</strong> ({m['perry_hp']} base HP in 1.0), unlock <strong>Grow Heart</strong> first.</p>
      <div class="loadout-grid">
        {loadout_chips}
      </div>
    </div>

    {next_actions_bar([
        (f"{BASE}perry-build/", f"Perry {m['perry_hp']}-HP Build", "Swap Parry & Reflector route"),
        (f"{BASE}wally-build/", "Wally Shield Wall Build", "Diff 2–3 & x3 speed tank"),
        (f"{BASE}ichor-shop-and-upgrades/?preset=first-clear#ichor-planner", "Ichor Priority Planner", "Plan early survival buys"),
        (f"{BASE}speed-score-10k-guide/", "Speed & 10k Score Guide", "Pair speed bonus + clear"),
    ])}

    <div class="toc-bar" aria-label="On this page">
      <a href="#run-planner">Run &amp; Challenge Planner</a>
      <a href="#roster">All {m['n_chars']} Characters</a>
      <a href="#stage-plan">Stage-by-Stage Build Order</a>
      <a href="#alternatives">Substitutions &amp; Mistakes</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="run-planner" class="tool-box" data-msc-planner>
      <h2 style="margin-top:0;">Run &amp; Achievement Challenge Planner</h2>
      <p>Pick a preset or combine any playable chimera, difficulty ({m['n_diffs']} tiers), and pre-game speed multiplier. Selections sync to your URL so you can copy and share any setup with zero cookies or storage.</p>
      <div class="preset-row" aria-label="One-click run presets">
        <button type="button" class="chip-btn" data-plan-preset="first-clear" aria-pressed="false">First Clear (Jeremy Diff 0)</button>
        <button type="button" class="chip-btn" data-plan-preset="perry-2hp" aria-pressed="false">Perry {m['perry_hp']}-HP Reflector</button>
        <button type="button" class="chip-btn" data-plan-preset="wally-x3" aria-pressed="false">Wally x3 Speed + 10k</button>
        <button type="button" class="chip-btn" data-plan-preset="secret-portal" aria-pressed="false">Secret 4th Boss Portal</button>
        <button type="button" class="chip-btn" data-plan-preset="diff3-destroyer" aria-pressed="false">Diff 3 Destroyer Tank</button>
      </div>
      <div class="filter-bar">
        <div class="filter-field">
          <label for="plan-char">Character</label>
          <select id="plan-char">{char_opts}</select>
        </div>
        <div class="filter-field">
          <label for="plan-diff">Difficulty</label>
          <select id="plan-diff">{diff_opts}</select>
        </div>
        <div class="filter-field">
          <label for="plan-speed">Game Speed</label>
          <select id="plan-speed">{speed_opts}</select>
        </div>
        <div class="filter-field">
          <label for="plan-goal">Target Goal</label>
          <select id="plan-goal">
            <option value="standard">Standard Level 3 Clear</option>
            <option value="portal">Secret 4th Boss Portal (Homeworld)</option>
            <option value="score10k">10,000 Score Run (Ascendant)</option>
          </select>
        </div>
      </div>
      <div class="share-bar">
        <button type="button" class="btn-secondary" data-action="share-planner">Copy Share Link</button>
        <span class="share-note" data-role="planner-share-status" aria-live="polite">Live URL params: ?char=&amp;diff=&amp;speed=&amp;goal=</span>
      </div>
      <div id="planner-output" class="planner-result" aria-live="polite"></div>
      <script id="msc-planner-data" type="application/json">{safe_json_ld(planner_payload)}</script>
    </section>

    <section id="roster">
      <h2>All {m['n_chars']} Playable Characters Compared</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Character</th>
              <th>Base HP (v{escape(data['version'])})</th>
              <th>Charge / Passive Mechanic</th>
              <th>Best Role</th>
              <th>Primary Tradeoff</th>
            </tr>
          </thead>
          <tbody>
            {"".join(
                f'<tr><td><div class="entity-cell">{icon_img(c["icon"], alt="", cls="entity-icon")}<a href="#char-{escape(c["slug"])}"><strong>{escape(c["name"])}</strong></a></div></td>'
                f'<td><strong>{c["base_hp"]} HP</strong></td>'
                f'<td>{escape(c["skill_exact"])}</td>'
                f'<td>{escape(c["role"])}</td>'
                f'<td>{escape(c["tradeoff"])}</td></tr>'
                for c in data["characters"]
            )}
          </tbody>
        </table>
      </div>
      <div class="profile-grid">
        {"".join(char_profiles_html)}
      </div>
    </section>

    <section id="stage-plan" class="prose-block">
      <h2>Stage-by-Stage Upgrade &amp; Match Burst Plan</h2>
      {shot_figure("/assets/match-shot-chimera/frames/level-up-cards-800.webp", "Level Up choice screen displaying Big Shot (+30% shot size and damage), Match Heal (+25% chance for 1/4 heart), and Side Assist")}
      <ol class="step-list">
        <li><strong>Level 1 (Before first Upgrade Rocket):</strong> Focus on clean block-matching formations to trigger Formation Bonus coins and charge XP levels. Pick <strong>Side Assist</strong> or <strong>Match Heal</strong> at the first level-up bundle so waves clear quickly without burning rocket coins on {m['half_heart_coin']}-coin half hearts.</li>
        <li><strong>Level 2 (Post-first-shop HP spike):</strong> Beta 0.11 increased miniboss and boss health by roughly 50% after the first shop to balance Match Bursts. Buy your first <strong>Match Burst weapon</strong> (any of the {data['match_burst_count']} types) and take <strong>Big Shot</strong> if running Jeremy.</li>
        <li><strong>Level 3 (Space) &amp; Secret Portal:</strong> Use coin Scouts to upgrade your active Match Burst toward level 3 before facing <a href="{BASE}bosses/?boss=king-killion-billions#boss-king-killion-billions">King Killion Billions</a>. If entering the post-Level-3 portal for the <a href="{BASE}final-boss-portal-ending/">Final Boss</a>, keep at least 3 hearts or a Revive charge ready.</li>
      </ol>
    </section>

    <section id="alternatives" class="prose-block">
      <h2>Build Substitutions &amp; Common Mistakes</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>If You Miss / Struggle With</th><th>Swap To</th><th>What You Trade</th></tr>
          </thead>
          <tbody>
            <tr><td>Dense Level 2–3 bullet curtains on Jeremy</td><td>Switch to <strong><a href="{BASE}wally-build/">Wally</a></strong> + <strong>Match Heal</strong></td><td>Lower focused single-target DPS in exchange for on-demand shield walls.</td></tr>
            <tr><td>Dying early on Patch {escape(data['version'])} <a href="{BASE}perry-build/">Perry</a> ({m['perry_hp']} HP)</td><td>Unlock <strong>Grow Heart</strong> + <strong>Revive</strong> before Perry runs</td><td>Delays Deadly Ammunition damage ranks by 2–3 farming runs.</td></tr>
            <tr><td>Short on coins for Match Burst level 3</td><td>Prioritize <strong>Formation Bonus</strong> + <strong>Coin Scouts</strong></td><td>Gives up XP Scout boosts until your core burst weapon is online.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {faq_block(char_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/characters/index.html"] = shell_page(
        rel_path=f"{GAME}/characters/index.html",
        title=f"Match Shot Chimera Characters & Best Builds (Patch {data['version']})",
        desc=(
            f"Compare all {m['n_chars']} Match Shot Chimera characters (Jeremy, Wally, Patch {data['version']} "
            f"{m['perry_hp']}-HP Perry) with best builds and the Run Achievement Planner."
        ),
        canonical=f"{SITE}{BASE}characters/",
        body_format="build",
        main_html=char_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/level-up-cards-1280.webp",
        include_ad=True,
        include_tools=True,
    )
    faqs_by_rel[f"{GAME}/characters/index.html"] = [(q, a) for q, a, _ in char_faqs]

    # ------------------------------------------------------------------
    # 3B. NEW SINGLE-ENTITY F2 BUILD: PERRY 2-HP BUILD & REFLECTOR
    # ------------------------------------------------------------------
    perry_loadout_parts = [
        (f"Perry ({m['perry_hp']} HP)", "Parries enemy shots on block swap", "/assets/match-shot-chimera/icons/ach-winAsPerry.webp"),
        ("Grow Heart (R1–R2)", f"+1 heart per rank ({m['ichor_gh_r1']} Ichor R1 EA)", "/assets/match-shot-chimera/icons/ichor-grow-heart.webp"),
        ("Match Heal (Ichor)", f"+25% 1/4 heart ({m['ichor_mh_r1']} Ichor R1 EA)", "/assets/match-shot-chimera/icons/ichor-match-heal.webp"),
        ("Revive (R1–R2)", "Safety net for Level 3 & Portal", "/assets/match-shot-chimera/icons/ichor-revive.webp"),
        ("Formation Bonus", "Funds Match Bursts early", "/assets/match-shot-chimera/icons/ach-spendCoin10k.webp"),
        ("Scouts", "Target easier bosses + coins", "/assets/match-shot-chimera/icons/scouts-emblem.webp"),
        ("Match Burst", "Primary post-shop boss killer", "/assets/match-shot-chimera/icons/upgrade-rocket.webp"),
        ("Match Heal Card", "In-run sustain saves coins", "/assets/match-shot-chimera/icons/ach-lose50Hearts.webp"),
        ("Side Assist", "Clears trash waves safely", "/assets/match-shot-chimera/icons/upgrade-side-assist.webp"),
        ("Boosters", "Tighter pupil micro-dodging", "/assets/match-shot-chimera/icons/ichor-boosters.webp"),
    ]
    perry_chips = "".join(
        f'<div class="loadout-item">'
        f'{icon_img(ic, alt="", cls="", eager=(idx < 4))}'
        f'<div><strong>{escape(nm)}</strong><span>{escape(note)}</span></div></div>'
        for idx, (nm, note, ic) in enumerate(perry_loadout_parts)
    )
    perry_faqs = [
        (
            f"Why does Perry only have {m['perry_hp']} hearts in Patch {data['version']}?",
            f"Patch {data['version']} ({data['release_date']}) explicitly set Perry's base HP to {m['perry_hp']} to balance his block-swap bullet parry, which lets skilled players erase incoming enemy shots while cycling colors.",
            None,
        ),
        (
            "What Ichor upgrades are mandatory before attempting Perry's Reflector achievement?",
            f"Unlock Grow Heart Rank 1 ({m['ichor_gh_r1']} Ichor in EA preview UI) and Match Heal Rank 1 ({m['ichor_mh_r1']} Ichor in EA preview UI) first, then add Formation Bonus, Scouts, and Revive before pushing Level 3.",
            (f"{BASE}ichor-shop-and-upgrades/?preset=perry-2hp#ichor-planner", "Load the Perry Survival preset in Ichor Planner"),
        ),
        (
            "Does Perry's parry stay active if I hold the swap button?",
            "No—Alpha 0.8 fixed a bug where Perry's parry could persist past the player's button press. Treat Swap Parry as a deliberate timed press right as a bullet reaches your flight lane.",
            None,
        ),
    ]
    perry_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Perry Build: Patch {escape(data['version'])} {m['perry_hp']}-HP Guide</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['perry_hp']} Base HP · {m['perry_pct']:.1f}% Steam Clear</span></p>

    <div class="loadout">
      <p><strong>Best Patch {escape(data['version'])} Perry Loadout:</strong> Because Patch {escape(data['version'])} lowered Perry to <strong>{m['perry_hp']} base HP</strong>, never take him into a fresh save. Stack <strong>Grow Heart + Match Heal + Revive</strong> in the Ichor Shop first, fund a <strong>Match Burst weapon</strong> through <strong>Formation Bonus + Scouts</strong>, and clear Difficulty 0 at x1.0 speed for <strong>Reflector</strong>.</p>
      <div class="loadout-grid">
        {perry_chips}
      </div>
    </div>

    {next_actions_bar([
        (f"{BASE}ichor-shop-and-upgrades/?preset=perry-2hp#ichor-planner", "Load Perry Ichor Preset", "Pre-select Grow Heart + Revive"),
        (f"{BASE}characters/?preset=perry-2hp#run-planner", "Open Perry Run Planner", "Check Reflector unlock stack"),
        (f"{BASE}wally-build/", "Compare Wally Tank Build", "Safer 3-HP high-speed option"),
        (f"{BASE}achievements/?ach=winAsPerry#ach-winAsPerry", "Track Reflector Unlock", f"Currently {m['perry_pct']:.1f}% global clear"),
    ])}

    <div class="toc-bar" aria-label="On this page">
      <a href="#perry-mechanic">Swap Parry &amp; {m['perry_hp']}-HP Reality</a>
      <a href="#perry-ichor">Ichor Priority Order</a>
      <a href="#perry-stages">Stage-by-Stage Clear Plan</a>
      <a href="#perry-swaps">Substitutions &amp; Mistakes</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="perry-mechanic" class="prose-block">
      <h2>How Perry's Swap Parry Works in Patch {escape(data['version'])}</h2>
      <p>Perry parries incoming enemy shots the moment you swap your held color block. Unlike <a href="{BASE}wally-build/">Wally</a>, who holds a charge to drop a stationary shield wall, Perry stays mobile and converts defensive moments directly into color-cycling tempo.</p>
      {shot_figure("/assets/match-shot-chimera/frames/perry-chimera.webp", "Perry bio-chimera sprite holding a white block diamond above its eye on a dark purple combat backdrop", eager=True)}
      <p>Two official patch rules govern how Perry feels in Patch {escape(data['version'])}: Alpha 0.8 fixed Perry's parry from persisting after button release (so timing must match bullet impact), and Patch {escape(data['version'])} lowered Perry to <strong>{m['perry_hp']} base hearts</strong>—meaning two stray hits end an un-upgraded run immediately.</p>
    </section>

    <section id="perry-ichor" class="prose-block">
      <h2>Mandatory Ichor Unlock Order for Perry</h2>
      {shot_figure("/assets/match-shot-chimera/frames/ichor-shop-ui.webp", "Ichor upgrade screen highlighting Grow Heart, Match Heal, Deadly Ammunition, and Revive options")}
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Priority</th><th>Ichor Upgrade</th><th>EA Preview Cost / Note</th><th>Why Perry Needs It</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>1</strong></td><td><strong>Grow Heart (Rank 1–2)</strong></td><td>{m['ichor_gh_r1']} Ichor R1 (EA preview)</td><td>Lifts Perry from {m['perry_hp']} HP to 3–4 hearts so a single missed parry never spirals into a wipe.</td></tr>
            <tr><td><strong>2</strong></td><td><strong>Match Heal (Rank 1)</strong></td><td>{m['ichor_mh_r1']} Ichor R1 (EA preview)</td><td>+25% chance for 1/4 heart drops on matches, offsetting Perry's tight health buffer without spending {m['half_heart_coin']}-coin Rocket heals.</td></tr>
            <tr><td><strong>3</strong></td><td><strong>Formation Bonus + Scouts</strong></td><td>Added Beta 0.10 / Alpha 0.9</td><td>Lets Perry pick favorable Level 1–2 bosses (such as Heliclawpter) and buy Match Burst ranks early.</td></tr>
            <tr><td><strong>4</strong></td><td><strong>Revive (Rank 1)</strong></td><td>2 ranks total</td><td>Insurance against Level 3 Space boxing-glove bursts and dense Zapper Network corridors.</td></tr>
            <tr><td><strong>5</strong></td><td><strong>Deadly Ammunition</strong></td><td>{m['ichor_da_r2']} R2 / {m['ichor_da_r3']} R3 (EA preview)</td><td>Shortens miniboss and boss fights after the first shop (roughly 50% more health since Beta 0.11) so you face fewer parry checks per boss.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="perry-stages" class="prose-block">
      <h2>Stage-by-Stage Reflector Clear Route (Level 1 to Level 3)</h2>
      {shot_figure("/assets/match-shot-chimera/frames/level-up-cards-800.webp", "Level up choice screen with Big Shot, Match Heal, and Side Assist cards for in-run Perry builds")}
      <ol class="step-list">
        <li><strong>Pre-Run Menu:</strong> Lock <strong>Difficulty 0</strong> and <strong>x1.0 Speed</strong> for your first <strong>Reflector</strong> unlock. Do not stack x2 speed on a {m['perry_hp']}-HP base character until you own Grow Heart Rank 2 and Revive.</li>
        <li><strong>Level 1 (Heliclawpter / Carpy):</strong> Practice swapping into slow white/magenta pellets to clear lanes, then spend your first Upgrade Rocket level-ups on <strong>Match Heal</strong> or <strong>Side Assist</strong>—avoid buying {m['half_heart_coin']}-coin Half Hearts if you are above 2 hearts.</li>
        <li><strong>Level 2 (Deadeye / Maw Maw):</strong> Stay completely outside Deadeye's twin orange eye lasers (treat lasers as hard dodges, not casual parry targets) and purchase your first <strong>Match Burst weapon</strong> to handle the roughly 50% health increase on minibosses and bosses after the first shop (Beta 0.11).</li>
        <li><strong>Level 3 (Space — King Killion Billions):</strong> Take Coin Scouts to push your Match Burst toward power level 2–3. Clear King Killion Billions to pop <strong>Reflector</strong>; only enter the <a href="{BASE}final-boss-portal-ending/">4th Boss Portal</a> if you still hold 3+ hearts or an unspent Revive.</li>
      </ol>
    </section>

    <section id="perry-swaps" class="prose-block">
      <h2>Substitutions &amp; Common Perry Mistakes</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Situation</th><th>Best Adjustment</th><th>Tradeoff</th></tr>
          </thead>
          <tbody>
            <tr><td>Taking chip damage on Level 2 laser lanes</td><td>Swap <strong>Big Shot</strong> priority for <strong>Match Heal Card</strong> + <strong>Boosters</strong></td><td>Slightly slower single-target boss melt, much higher survival to Level 3.</td></tr>
            <tr><td>Struggling with Maw Maw factory waves</td><td>Use <strong>Scouts</strong> to pick <strong>Deadeye</strong> on Level 2</td><td>Gives up Maw Maw's bomb-tile chain clears for cleaner vertical laser safe lanes.</td></tr>
            <tr><td>Missing Reflector by 1 heart on King Killion</td><td>Buy one <strong>{m['full_heart_coin']}-coin Full Heart</strong> at the pre-Space Rocket</td><td>Delays Match Burst Level 3, but secures the clear achievement immediately.</td></tr>
          </tbody>
        </table>
      </div>
      <ol class="step-list">
        <li><strong>Mashing swap nonstop:</strong> Spamming block swaps scrambles your queued match-3 colors and leaves you without the color needed for the boss grid.</li>
        <li><strong>Taking Perry before farming Ichor on Jeremy:</strong> Running Perry at raw {m['perry_hp']} HP with zero Formation Bonus starves both survival and Rocket burst weapons.</li>
        <li><strong>Skipping the Pause Inventory UI:</strong> Open pause between bosses to verify your Match Burst tier before deciding between a heal and a weapon upgrade.</li>
      </ol>
    </section>

    {faq_block(perry_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/perry-build/index.html"] = shell_page(
        rel_path=f"{GAME}/perry-build/index.html",
        title=f"Match Shot Chimera Perry Build ({m['perry_hp']} HP Patch {data['version']})",
        desc=(
            f"Best Patch {data['version']} Perry build in Match Shot Chimera: survive {m['perry_hp']} base HP with "
            f"Grow Heart, Match Heal, Swap Parry timing, and the Reflector achievement route."
        ),
        canonical=f"{SITE}{BASE}perry-build/",
        body_format="build",
        main_html=perry_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/perry-chimera.webp",
        include_ad=True,
        include_tools=False,
    )
    faqs_by_rel[f"{GAME}/perry-build/index.html"] = [(q, a) for q, a, _ in perry_faqs]

    # ------------------------------------------------------------------
    # 3C. NEW SINGLE-ENTITY F2 BUILD: WALLY SHIELD WALL & HIGH-SPEED TANK
    # ------------------------------------------------------------------
    wally_loadout_parts = [
        (f"Wally ({m['wally_hp']} HP)", "Shield on charge, wall on 2 hits", "/assets/match-shot-chimera/icons/ach-winAsWally.webp"),
        ("Formation Bonus", "Steady coins for Match Bursts", "/assets/match-shot-chimera/icons/ach-spendCoin10k.webp"),
        ("Scouts", "Coin routes + boss selection", "/assets/match-shot-chimera/icons/scouts-emblem.webp"),
        ("Match Burst", "Compensates lower gun DPS", "/assets/match-shot-chimera/icons/upgrade-rocket.webp"),
        ("Deadly Ammo", f"+10%/rank ({m['ichor_da_r2']}/{m['ichor_da_r3']} EA)", "/assets/match-shot-chimera/icons/ichor-deadly-ammo.webp"),
        ("Grow Heart", f"+1 heart ({m['ichor_gh_r1']} Ichor R1 EA)", "/assets/match-shot-chimera/icons/ichor-grow-heart.webp"),
        ("Match Heal", f"+25% 1/4 heart ({m['ichor_mh_r1']} R1 EA)", "/assets/match-shot-chimera/icons/ichor-match-heal.webp"),
        ("Boosters", "Reposition behind shield walls", "/assets/match-shot-chimera/icons/ichor-boosters.webp"),
        ("Revive", "Safety net for Diff 3 & x3", "/assets/match-shot-chimera/icons/ichor-revive.webp"),
        ("Side Assist", "Clears flanks while shielding", "/assets/match-shot-chimera/icons/upgrade-side-assist.webp"),
    ]
    wally_chips = "".join(
        f'<div class="loadout-item">'
        f'{icon_img(ic, alt="", cls="", eager=(idx < 4))}'
        f'<div><strong>{escape(nm)}</strong><span>{escape(note)}</span></div></div>'
        for idx, (nm, note, ic) in enumerate(wally_loadout_parts)
    )
    wally_faqs = [
        (
            "How many hits break Wally's shield bubble into a shield wall?",
            "Exactly two hits. Charging Wally's shield only adds +50% to the break meter when taking a hit; on the second hit, the held block shatters and drops a temporary protective shield wall.",
            None,
        ),
        (
            "Why is Wally the best character for x2.5–x3.0 speed and Difficulty 3?",
            "High game speeds compress bullet curtains and shrink reaction time. Wally's 3 base HP plus on-demand shield walls create guaranteed safe pockets during dense Level 2–3 volleys without requiring frame-tight parries.",
            (f"{BASE}speed-score-10k-guide/?char=wally&speed=3.0&goal=score10k#speed-planner", "Load Wally x3 Speed in the Speed Planner"),
        ),
        (
            "Why do bullets hit Wally's shield when I feel far away?",
            "Wally's charged shield bubble has a much larger hitbox than the standard eye-pupil weak point. Release charge when dodging tight gaps between stray pellets so you only soak intentional waves.",
            None,
        ),
    ]
    wally_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Wally Build: Shield Wall &amp; x3 Speed Tank</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['wally_hp']} Base HP · {m['wally_pct']:.1f}% Steam Clear</span></p>

    <div class="loadout">
      <p><strong>Best Patch {escape(data['version'])} Wally Loadout:</strong> Wally ({m['wally_hp']} HP) is the premier defensive tank for <strong>Difficulty 2–3 (The Destroyer)</strong> and <strong>x2.0–x3.0 Speed</strong> runs. Charge Shield Bubble right into heavy volleys so 2 hits drop a temporary shield wall, and let <strong>Match Burst weapons + Deadly Ammunition + Side Assist</strong> supply boss damage.</p>
      <div class="loadout-grid">
        {wally_chips}
      </div>
    </div>

    {next_actions_bar([
        (f"{BASE}characters/?preset=wally-x3#run-planner", "Load Wally x3 Preset", "Stack Speed + 10k + Wally"),
        (f"{BASE}speed-score-10k-guide/?char=wally&speed=3.0&goal=speed3#speed-planner", "x3 Speed Calculator", "Optimize high-speed route"),
        (f"{BASE}perry-build/", f"Compare Perry {m['perry_hp']}-HP Build", "High-risk parry specialist"),
        (f"{BASE}achievements/?ach=winAsWally#ach-winAsWally", "Track Wally Was Here", f"Currently {m['wally_pct']:.1f}% global clear"),
    ])}

    <div class="toc-bar" aria-label="On this page">
      <a href="#wally-shield">2-Hit Shield Wall Mechanic</a>
      <a href="#wally-ichor">Ichor &amp; Upgrade Priority</a>
      <a href="#wally-stages">High-Speed &amp; Diff 3 Route</a>
      <a href="#wally-swaps">Substitutions &amp; Mistakes</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="wally-shield" class="prose-block">
      <h2>Mastering Wally's 2-Hit Shield Wall &amp; Larger Hitbox</h2>
      <p>Holding charge on Wally raises a circular defensive shield that only fills your break meter when absorbing enemy fire (<strong>+50% break on hit</strong>). Two absorbed hits fill the meter to 100%, shattering your held block and dropping a temporary <strong>shield wall</strong> that blocks incoming fire behind it.</p>
      {shot_figure("/assets/match-shot-chimera/frames/wally-shield-wall.webp", "Wally deploying a circular shield bubble to block an incoming orange laser beam while charging the break meter", eager=True)}
      <p>The critical tradeoff confirmed in the developer's kit notes: Wally's shield bubble is <strong>much larger than your standard eye-pupil weak point</strong>. Do not hold charge continuously during light waves—stay nimble on your pupil hurtbox, then snap the shield on specifically to soak dense boss spreads and plant a wall in mid-arena.</p>
    </section>

    <section id="wally-ichor" class="prose-block">
      <h2>Ichor &amp; In-Run Priority for Wally</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Slot</th><th>Recommended Pick</th><th>Role in Wally's Kit</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Ichor Core</strong></td><td><strong>Formation Bonus + Scouts</strong></td><td>Guarantees early coins for Match Burst weapons, compensating for Wally lacking Jeremy's 2x Focus Fire burst.</td></tr>
            <tr><td><strong>Ichor DPS</strong></td><td><strong>Deadly Ammunition</strong> ({m['ichor_da_r2']}/{m['ichor_da_r3']} Ichor EA)</td><td>Boosts shot damage +10% per rank to handle the Beta 0.11 +50% post-shop boss HP increase.</td></tr>
            <tr><td><strong>Ichor Sustain</strong></td><td><strong>Grow Heart + Match Heal + Revive</strong></td><td>Pairs with {m['wally_hp']} base HP to make Wally nearly unkillable on Difficulty 0–2 and x2–x3 speed runs.</td></tr>
            <tr><td><strong>Rocket Shop</strong></td><td><strong>1 Primary Match Burst Weapon (Lv 2–3)</strong></td><td>Triggers massive automated damage every time you complete a match-3 behind your shield wall.</td></tr>
            <tr><td><strong>Level-Up Cards</strong></td><td><strong>Side Assist &gt; Match Heal &gt; Big Shot</strong></td><td>Side Assist speeds up dynamic level scroll; avoid over-stacking Big Shot spread unless you rely mainly on Match Bursts.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="wally-stages" class="prose-block">
      <h2>Stage-by-Stage Plan for High Speed (x2–x3) &amp; Difficulty 3</h2>
      {shot_figure("/assets/match-shot-chimera/frames/deadeye-lasers-800.webp", "Deadeye Level 2 boss firing twin orange eye beams where Wally can shield-anchor safe firing pockets")}
      <ol class="step-list">
        <li><strong>Level 1 (Economy Setup):</strong> Keep your held block intact for clean matches rather than breaking it on easy pellets. Take Coin Scouts and save past the first Upgrade Rocket if you sit at full health.</li>
        <li><strong>Level 2 (Deadeye / Maw Maw &amp; Sunbeam):</strong> Plant a 2-hit shield wall directly beneath Deadeye's jaw blocks or beside Sunbeam's laser grid to buy 2–3 seconds of uninterrupted match-3 alignment.</li>
        <li><strong>Level 3 (Space — Zapper Networks &amp; King Killion):</strong> On x2.5–x3.0 speed, use Boosters to dash behind your dropped wall whenever King Killion swings both boxing gloves, then detonate upgraded Match Bursts.</li>
        <li><strong>Optional Level 4 Portal:</strong> If chasing <strong>Ascendant (10,000 Score)</strong> or <strong>Homeworld</strong> alongside <strong>Wally Was Here</strong>, keep Difficulty at 0 while pushing x2.0–x3.0 speed and enter the <a href="{BASE}final-boss-portal-ending/">post-Level-3 portal</a>.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/zapper-network-800.webp", "Level 3 Space Zapper Network laser grid where Wally's Boosters and shield wall keep lanes clear")}
    </section>

    <section id="wally-swaps" class="prose-block">
      <h2>Substitutions &amp; Common Wally Mistakes</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Pain Point</th><th>Swap To</th><th>Tradeoff</th></tr>
          </thead>
          <tbody>
            <tr><td>Bosses dying too slowly on Difficulty 3</td><td>Stack <strong>Deadly Ammunition</strong> + <strong>Big Shot</strong> alongside Match Burst</td><td>Wider shot spread (-15% fire rate), offset by safer close-range wall firing.</td></tr>
            <tr><td>Getting clipped on x3 speed turns</td><td>Prioritize <strong>Boosters (2 ranks)</strong> + <strong>Fast Bullets</strong></td><td>Delays secondary Match Burst ranks slightly for tighter movement control.</td></tr>
          </tbody>
        </table>
      </div>
      <ol class="step-list">
        <li><strong>Breaking your last needed color block:</strong> Remember that triggering a shield wall shatters the block you are holding—swap to a spare color before soaking two hits if you are holding the exact tile needed for a boss match.</li>
        <li><strong>Over-charging in light waves:</strong> Because the shield hitbox is wider than the pupil, stray pellets will waste your held block prematurely.</li>
        <li><strong>Ignoring Rocket Match Bursts:</strong> Wally's survival shines brightest when Match Burst weapons handle the heavy lifting on post-shop +50% HP bosses.</li>
      </ol>
    </section>

    {faq_block(wally_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/wally-build/index.html"] = shell_page(
        rel_path=f"{GAME}/wally-build/index.html",
        title="Match Shot Chimera Wally Build: Shield Wall & x3 Tank",
        desc=(
            f"Best Patch {data['version']} Wally build in Match Shot Chimera: master 2-hit Shield Wall drops, "
            f"x3 speed runs, Difficulty 3 tanking, and Wally Was Here."
        ),
        canonical=f"{SITE}{BASE}wally-build/",
        body_format="build",
        main_html=wally_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/wally-shield-wall.webp",
        include_ad=True,
        include_tools=False,
    )
    faqs_by_rel[f"{GAME}/wally-build/index.html"] = [(q, a) for q, a, _ in wally_faqs]

    # ------------------------------------------------------------------
    # 4. ALL BOSSES & SECRET FINAL BOSS PORTAL (F4 database)
    # ------------------------------------------------------------------
    boss_rows = []
    for idx, b in enumerate(data["bosses"]):
        pct_str = f"{b['global_unlock_pct']:.1f}%" if b["global_unlock_pct"] is not None else "Miniboss (no separate ach.)"
        pct_attr = f"{b['global_unlock_pct']:.1f}" if b["global_unlock_pct"] is not None else "-1"
        badge_cls = "badge-red" if b["kind"] == "Secret Boss" else ("badge-blue" if b["kind"] == "Stage Boss" else "badge-gold")
        boss_rows.append(
            f'<tr id="boss-{escape(b["slug"])}" data-slug="{escape(b["slug"])}" data-cat="{escape(b["level"])}" '
            f'data-sub="{escape(b["kind"])}" data-pct="{pct_attr}" data-name="{escape(b["name"])}" data-order="{idx}">'
            f'<td><div class="entity-cell">{icon_img(b["icon"], alt="", cls="entity-icon")}'
            f'<div><a href="#profile-{escape(b["slug"])}"><strong>{escape(b["name"])}</strong></a>'
            f'<div style="margin-top:3px;"><span class="badge {badge_cls}">{escape(b["kind"])}</span></div></div></div></td>'
            f'<td><strong>{escape(b["level"])}</strong></td>'
            f'<td>{escape(pct_str)}</td>'
            f'<td>{escape(b["unlock_rule"])}</td>'
            f'<td>{escape(b["counterplay"])}</td></tr>'
        )

    boss_profiles = []
    for b in data["bosses"]:
        ach_link = (
            f' · Achievement: <a href="{BASE}achievements/?ach={escape(b["achievement_api"])}#ach-{escape(b["achievement_api"])}">{escape(b["achievement_api"])}</a>'
            if b["achievement_api"]
            else ""
        )
        deep_portal = (
            f'<p><a class="btn-secondary" href="{BASE}final-boss-portal-ending/">Read Full 4th Boss Portal &amp; 1.0 Ending Guide</a></p>'
            if b["slug"] == "final-boss-homeworld"
            else ""
        )
        frame_html = (
            shot_figure(b["frame"], b["frame_alt"])
            if b.get("frame")
            else '<p style="font-size:0.86rem;color:#4b4360;margin-bottom:0;">Encounter image pending dedicated clam miniboss capture (Stage 1 miniboss leading into the Upgrade Rocket).</p>'
        )
        boss_profiles.append(
            f'<article id="profile-{escape(b["slug"])}" class="profile-card">'
            f'<div class="profile-head">{icon_img(b["icon"], alt="", cls="")}'
            f'<div><h3>{escape(b["name"])} ({escape(b["level"])})</h3>'
            f'<span class="badge badge-blue">{escape(b["kind"])}</span></div></div>'
            f'<p><strong>Block Grid &amp; Pattern:</strong> {escape(b["grid_note"])}</p>'
            f'<p><strong>Counterplay:</strong> {escape(b["counterplay"])}</p>'
            f'<p><strong>Unlock:</strong> {escape(b["unlock_rule"])}{ach_link}</p>'
            f'{deep_portal}'
            f'{frame_html}'
            f"</article>"
        )

    boss_faqs = [
        (
            "How do you reach the secret 4th boss in Match Shot Chimera?",
            "Defeat King Killion Billions at the end of Level 3 (Space). A glowing blue beam and space portal appear right after the fight—fly into the portal to challenge the unlockable 4th Final Boss (Homeworld achievement).",
            (f"{BASE}final-boss-portal-ending/", "Read the full 4th Boss Portal & Ending walkthrough"),
        ),
        (
            "How do you unlock Carpy Die 'em and Maw Maw?",
            "Each stage unlocks its alternate boss after you defeat that stage once: beating Level 1 adds Carpy Die 'em to the Level 1 pool, and beating Level 2 adds Maw Maw to Level 2. Buy Scouts in the Ichor Shop to pick which boss spawns.",
            None,
        ),
        (
            "How do you damage the armored Sunbeam miniboss?",
            "Standard bullets bounce off Sunbeam's armor plating. Position inside a safe box of its intersecting orange laser grid and trigger match-3 block explosions to break through its armor.",
            None,
        ),
    ]

    boss_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Bosses &amp; Secret Final Boss Portal</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_bosses']} Encounters</span></p>

    <div class="answer-box">
      <p>Patch {escape(data['version'])} features <strong>{m['n_stage_bosses']} stage and secret bosses</strong> plus <strong>{m['n_minibosses']} named minibosses</strong> across 4 encounters. Beat Level 1 and Level 2 once to unlock alternate bosses (<strong>Carpy Die 'em</strong> and <strong>Maw Maw</strong>), and defeat Level 3's <strong>King Killion Billions</strong> to open the portal to the 4th Final Boss.</p>
    </div>

    {next_actions_bar([
        (f"{BASE}final-boss-portal-ending/", "4th Boss Portal & Ending", "Step-by-step Homeworld route"),
        (f"{BASE}wally-build/", "Wally Boss-Tank Build", "Shield walls on Deadeye/Space"),
        (f"{BASE}ichor-shop-and-upgrades/?source=Upgrade%20Rocket#upgrade-table", "Match Burst Weapons", "Beat +50% post-shop boss HP"),
        (f"{BASE}achievements/?cat=Bosses#ach-table", "Track Boss Achievements", f"All {m['n_stage_bosses']} boss Steam unlocks"),
    ])}

    <section id="boss-table" class="tool-box" data-msc-table data-noun="boss encounters" data-param-cat="level" data-param-slug="boss">
      <div class="chip-row" aria-label="Filter by stage">
        <button type="button" class="chip-btn" data-cat-chip="all" aria-pressed="true">All ({m['n_bosses']})</button>
        <button type="button" class="chip-btn" data-cat-chip="Level 1" aria-pressed="false">Level 1</button>
        <button type="button" class="chip-btn" data-cat-chip="Level 2" aria-pressed="false">Level 2</button>
        <button type="button" class="chip-btn" data-cat-chip="Level 3" aria-pressed="false">Level 3</button>
        <button type="button" class="chip-btn" data-cat-chip="Level 4" aria-pressed="false">Level 4 (Secret)</button>
      </div>
      <div class="filter-bar">
        <div class="filter-field">
          <label for="boss-search">Search boss or mechanic</label>
          <input id="boss-search" type="search" placeholder="e.g. Carpy, portal, armor, Greg" data-filter="search">
        </div>
        <div class="filter-field">
          <label for="boss-level">Stage</label>
          <select id="boss-level" data-filter="cat">
            <option value="all">All Stages ({m['n_bosses']})</option>
            <option value="Level 1">Level 1</option>
            <option value="Level 2">Level 2</option>
            <option value="Level 3">Level 3 (Space)</option>
            <option value="Level 4">Level 4 (Secret Portal)</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="boss-kind">Encounter Type</label>
          <select id="boss-kind" data-filter="sub">
            <option value="all">All Types</option>
            <option value="Stage Boss">Stage Boss</option>
            <option value="Secret Boss">Secret Boss</option>
            <option value="Miniboss">Miniboss</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="boss-sort">Sort By</label>
          <select id="boss-sort" data-filter="sort">
            <option value="default">Stage Order</option>
            <option value="pct-desc">Steam Clear % (High to Low)</option>
            <option value="pct-asc">Steam Clear % (Low to High)</option>
            <option value="name-asc">Name (A–Z)</option>
          </select>
        </div>
        <div class="filter-field">
          <button type="button" class="btn-secondary" data-action="reset">Reset Filters</button>
        </div>
      </div>
      <div class="share-bar" style="margin:0 0 10px;">
        <button type="button" class="btn-secondary" data-action="share-table">Copy Filtered Link</button>
        <span class="share-note" data-role="share-status" aria-live="polite">Filters sync automatically to URL parameters.</span>
      </div>
      <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_bosses']} of {m['n_bosses']} boss encounters.</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Boss / Miniboss</th>
              <th>Stage</th>
              <th>Steam Clear % ({escape(data['updated'])})</th>
              <th>Unlock Condition</th>
              <th>Core Counterplay</th>
            </tr>
          </thead>
          <tbody>
            {"".join(boss_rows)}
            <tr data-empty-row hidden><td colspan="5">No boss encounters match the current filter. Click Reset Filters to show all {m['n_bosses']} entries.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="secret-portal" class="prose-block">
      <h2>How to Unlock the Secret 4th Final Boss Portal</h2>
      <ol class="step-list">
        <li><strong>Unlock Scouts early (recommended):</strong> Buying Scouts in the <a href="{BASE}ichor-shop-and-upgrades/">Ichor Shop</a> gives you extra coins and XP across Levels 1–2 so you enter Space upgraded.</li>
        <li><strong>Defeat King Killion Billions in Level 3:</strong> Bring an upgraded Match Burst weapon (Beta 0.11 raised post-shop boss HP by ~50%).</li>
        <li><strong>Enter the post-Level-3 portal:</strong> After King Killion Billions falls, ride the glowing blue beam into the upper portal to trigger the 4th boss fight and Patch {escape(data['version'])}'s ending cutscene. Read our dedicated <a href="{BASE}final-boss-portal-ending/">Final Boss Portal &amp; Ending Guide</a> for the full preparation checklist and Cutscene Replay details.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/final-boss-portal.webp", "Player chimera riding a blue light pillar up into the circular space portal after Level 3", eager=True)}
    </section>

    <section id="boss-profiles">
      <h2>Visual Breakdown: All {m['n_bosses']} Encounters</h2>
      <div class="profile-grid">
        {"".join(boss_profiles)}
      </div>
    </section>

    {faq_block(boss_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/bosses/index.html"] = shell_page(
        rel_path=f"{GAME}/bosses/index.html",
        title="Match Shot Chimera Bosses & Secret Final Boss Portal",
        desc=(
            f"Complete Patch {data['version']} database of all {m['n_stage_bosses']} Match Shot Chimera bosses and "
            f"{m['n_minibosses']} minibosses, counterplay, clear rates, and 4th boss portal."
        ),
        canonical=f"{SITE}{BASE}bosses/",
        body_format="database",
        main_html=boss_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/heliclawpter-fight-1280.webp",
        include_ad=True,
        include_tools=True,
    )
    faqs_by_rel[f"{GAME}/bosses/index.html"] = [(q, a) for q, a, _ in boss_faqs]

    # ------------------------------------------------------------------
    # 4B. NEW SINGLE-ENTITY F5 GUIDE: SECRET 4TH FINAL BOSS PORTAL & 1.0 ENDING
    # ------------------------------------------------------------------
    portal_faqs = [
        (
            "Do you have to beat the secret 4th boss on a high difficulty to see the 1.0 ending?",
            f"No—you can defeat King Killion Billions and enter the space portal on Difficulty 0 (Standard) to beat the 4th Final Boss, unlock the Homeworld achievement ({m['hive_pct']:.1f}% global clear on {data['updated']}), and trigger the Patch {data['version']} hand-drawn ending cutscene and credits.",
            None,
        ),
        (
            "Did Patch 1.0 nerf the secret Final Boss?",
            f"Yes. The Patch {data['version']} changelog ({data['release_date']}) states that the Final Boss is now easier with less health, adjusted bullet patterns, more combat sound effects, and improved boss block randomness.",
            None,
        ),
        (
            "How do you replay or skip cutscenes in Match Shot Chimera 1.0?",
            f"Patch {data['version']} added both skippable cutscenes during repeat runs and a dedicated Cutscene Replay Menu so you can rewatch the opening, first-death comic, Level 3 transition, and hand-drawn ending cutscene anytime.",
            None,
        ),
        (
            "Is there a Boss Rush mode in Match Shot Chimera 1.0?",
            f"Not at 1.0 launch. In the Patch {data['version']} release post ({data['release_date']}), developer {data['developer_person']} noted that balance updates and gameplay additions—potentially including a Boss Rush mode—remain possible future updates.",
            None,
        ),
    ]
    portal_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Final Boss Portal &amp; 1.0 Ending Guide</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · Homeworld ({m['hive_pct']:.1f}% Clear)</span></p>

    <div class="answer-box">
      <p><strong>One-line route:</strong> Defeat <strong>King Killion Billions</strong> in Level 3 (Space) on any difficulty, fly up the blue beam into the <strong>Space Portal</strong>, and clear the 4th Final Boss to unlock <strong>Homeworld</strong> plus Patch {escape(data['version'])}'s ending cutscene and Replay Menu.</p>
    </div>

    {shot_figure("/assets/match-shot-chimera/frames/final-boss-portal.webp", "Biochimera rising through the blue beam into the space portal after Level 3 to access the secret 4th Final Boss", eager=True, extra_cls="is-lead-shot")}

    <div class="toc-bar" aria-label="On this page">
      <a href="#portal-steps">5-Step Portal Unlock</a>
      <a href="#final-boss-rebalance">Patch {escape(data['version'])} Rebalance &amp; Prep</a>
      <a href="#ending-replay">1.0 Ending &amp; Cutscene Replay</a>
      <a href="#post-1-0-roadmap">Post-1.0 &amp; Boss Rush Status</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="portal-steps" class="prose-block">
      <h2>Step-by-Step: Reaching the Secret 4th Final Boss</h2>
      {next_actions_bar([
          (f"{BASE}characters/?preset=secret-portal#run-planner", "Load Secret Portal Preset", "Plan Jeremy/Wally + unlocks"),
          (f"{BASE}ichor-shop-and-upgrades/?preset=first-clear#ichor-planner", "Pre-Portal Ichor Setup", "Grow Heart, Scouts & Revive"),
          (f"{BASE}bosses/", f"All {m['n_bosses']} Bosses Database", "Level 1–3 prerequisites"),
          (f"{BASE}achievements/?ach=beatHive#ach-beatHive", "Track Homeworld Unlock", f"Currently {m['hive_pct']:.1f}% global clear"),
      ])}
      <ol class="step-list">
        <li><strong>Run Difficulty 0 first:</strong> Unless you are also hunting Difficulty 1–3 achievements, lock Difficulty 0 and pick <strong>Jeremy</strong> ({m['jeremy_hp']} HP) or <strong><a href="{BASE}wally-build/">Wally</a></strong> ({m['wally_hp']} HP) so you enter Space with maximum hearts.</li>
        <li><strong>Unlock Formation Bonus, Scouts &amp; Revive in the Ichor Shop:</strong> Scouts let you choose coin rewards across Levels 1–2, funding an upgraded Match Burst before post-shop bosses gain ~50% extra HP (Beta 0.11 scaling).</li>
        <li><strong>Survive Level 3 Zapper Networks cleanly:</strong> Space mixes intersecting orange Zapper Network beams with mobile alien block clusters—clear enemy formations fast so dynamic level scroll moves you to King Killion without attrition.</li>
        <li><strong>Defeat King Killion Billions:</strong> Watch for detached red and blue boxing glove lunges and trigger Match Burst chains whenever his block carrier opens.</li>
        <li><strong>Enter the glowing Space Portal:</strong> Right after defeating King Killion Billions, Beta 0.10+ spawns the space portal (with Beta 0.10.1 fixing the portal hack unlock display). Fly up the blue beam instead of skipping past it to start the Level 4 Final Boss encounter.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/king-killion-fight-800.webp", "King Killion Billions crowned brain boss battle in Level 3 Space immediately before the secret portal unlocks")}
    </section>

    <section id="final-boss-rebalance" class="prose-block">
      <h2>Patch {escape(data['version'])} Final Boss Rebalance &amp; Pre-Portal Checklist</h2>
      <p>Compared to its initial Beta 0.10 debut, Patch {escape(data['version'])} specifically tuned the unlockable 4th Final Boss to be fairer: <strong>lower total health</strong>, <strong>reworked bullet patterns</strong>, <strong>additional combat audio cues</strong>, and <strong>improved boss block randomness</strong> across bosses. As of {escape(data['updated'])}, Homeworld sits at <strong>{m['hive_pct']:.1f}%</strong> Steam global completion. Entering the portal with full hearts and upgraded Match Bursts gives you the widest survival margin across its multi-phase patterns.</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Pre-Portal Checkpoint</th><th>Target Before Entering</th><th>Why It Matters</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Hearts Remaining</strong></td><td>3+ Hearts (or {m['full_heart_coin']}-coin Rocket Full Heart)</td><td>Prevents 1–2 unfamiliar pattern hits from ending a 20-minute clear.</td></tr>
            <tr><td><strong>Match Burst Tier</strong></td><td>Power Level 2–3 (any of {data['match_burst_count']} types)</td><td>Offsets Beta 0.11 +50% post-shop boss HP and turns every 3-match into burst DPS.</td></tr>
            <tr><td><strong>Ichor Insurance</strong></td><td>Grow Heart + Match Heal + Revive</td><td>Match Heal spawns 1/4 hearts during long multi-phase boss grids.</td></tr>
            <tr><td><strong>Pause Inventory Check</strong></td><td>Verify active Burst &amp; Level-Up cards</td><td>Beta 0.11+ Pause Inventory UI confirms your exact upgrades before committing.</td></tr>
          </tbody>
        </table>
      </div>
      {shot_figure("/assets/match-shot-chimera/frames/upgrade-rocket-shop.webp", "Upgrade Rocket shop offering 200-coin half heart and 400-coin full heart refills before late-stage bosses")}
    </section>

    <section id="ending-replay" class="prose-block">
      <h2>Patch {escape(data['version'])} Ending Cutscene, Credits &amp; Cutscene Replay Menu</h2>
      <p>Patch {escape(data['version'])} ({escape(data['release_date'])}) finalized the story wrap-up that began in Beta 0.10 (first-death comic cutscene, per-level title cards, single-line level intros, and Level 3 clear scenes):</p>
      <ul class="step-list">
        <li><strong>Hand-drawn ending &amp; credits:</strong> Defeating the unlockable 4th Final Boss plays the hand-drawn ending cutscene and full credits while unlocking the <strong>Homeworld</strong> Steam achievement.</li>
        <li><strong>Cutscene Replay Menu:</strong> Once unlocked, story cutscenes can be rewatched from the main menu's Cutscene Replay Menu without re-running Level 3.</li>
        <li><strong>Skip toggle &amp; score logging:</strong> All cutscenes are skippable on repeat clears, and Patch {escape(data['version'])} fixed the finish screen occasionally failing to record new high scores on the all-difficulty High Score board.</li>
      </ul>
      {shot_figure("/assets/match-shot-chimera/frames/zapper-network-800.webp", "Level 3 Space laser network arena leading up to King Killion Billions and the 4th Final Boss portal")}
    </section>

    <section id="post-1-0-roadmap" class="prose-block">
      <h2>Post-1.0 Updates &amp; Boss Rush Mode Status</h2>
      <p>As of {escape(data['updated'])}, Patch {escape(data['version'])} remains the latest live Steam build. In the official <a href="{escape(data['steam_url'])}" target="_blank" rel="noopener noreferrer">Match Shot Chimera Steam 1.0 announcement</a>, developer {escape(data['developer_person'])} confirmed ongoing support for balance adjustments and floated a possible future <strong>Boss Rush mode</strong>, though no release date is announced yet. If you are chasing 100% now, combine the 4th Final Boss portal with x2.0–x3.0 speed in our <a href="{BASE}speed-score-10k-guide/">Speed &amp; 10k Score Guide</a> to knock out <strong>Homeworld</strong> and <strong>Ascendant</strong> together.</p>
    </section>

    {faq_block(portal_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/final-boss-portal-ending/index.html"] = shell_page(
        rel_path=f"{GAME}/final-boss-portal-ending/index.html",
        title="Match Shot Chimera Final Boss Portal & 1.0 Ending Guide",
        desc=(
            f"How to unlock the secret 4th Final Boss portal after Level 3 in Match Shot Chimera Patch {data['version']}, "
            f"HP rebalance tips, Homeworld unlock, and Cutscene Replay Menu."
        ),
        canonical=f"{SITE}{BASE}final-boss-portal-ending/",
        body_format="location",
        main_html=portal_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/final-boss-portal.webp",
        include_ad=True,
        include_tools=False,
    )
    faqs_by_rel[f"{GAME}/final-boss-portal-ending/index.html"] = [(q, a) for q, a, _ in portal_faqs]

    # ------------------------------------------------------------------
    # 5. ICHOR SHOP & UPGRADE ROCKET ECONOMY + ICHOR PLANNER (F4 database)
    # ------------------------------------------------------------------
    upg_rows = []
    for idx, u in enumerate(data["upgrades"]):
        badge_cls = "badge-blue" if u["source"] == "Ichor Permanent" else ("badge-red" if u["source"] == "Upgrade Rocket" else "badge-green")
        upg_rows.append(
            f'<tr id="upg-{escape(u["slug"])}" data-slug="{escape(u["slug"])}" data-cat="{escape(u["source"])}" '
            f'data-sub="{escape(u["currency"])}" data-name="{escape(u["name"])}" data-order="{idx}">'
            f'<td><div class="entity-cell">{icon_img(u["icon"], alt="", cls="entity-icon")}'
            f'<div><strong>{escape(u["name"])}</strong>'
            f'<div style="margin-top:3px;"><span class="badge {badge_cls}">{escape(u["source"])}</span></div></div></div></td>'
            f'<td>{escape(u["ranks"])}</td>'
            f'<td>{escape(fmt_tokens(u["cost_note"], data, m))}</td>'
            f'<td><strong>{escape(u["priority"])}</strong></td>'
            f'<td>{escape(fmt_tokens(u["effect"], data, m))}</td></tr>'
        )

    ichor_steps = []
    for st in data.get("ichor_planner_steps", []):
        c_val = st.get("known_ea_cost")
        if st["id"] == "mh1":
            c_val = m["ichor_mh_r1"]
        elif st["id"] == "gh1":
            c_val = m["ichor_gh_r1"]
        elif st["id"] == "da2":
            c_val = m["ichor_da_r2"]
        elif st["id"] == "da3":
            c_val = m["ichor_da_r3"]
        elif st["id"] == "mh2":
            c_val = m["ichor_mh_r2"]
        ichor_steps.append({
            "id": st["id"],
            "name": st["name"],
            "category": st["category"],
            "known_ea_cost": c_val,
            "note": fmt_tokens(st["note"], data, m),
        })

    ichor_boxes_html = []
    for st in ichor_steps:
        cost_badge = (
            f"{st['known_ea_cost']} Ichor (EA preview)"
            if isinstance(st["known_ea_cost"], int)
            else "Unprinted in 1.0 notes"
        )
        ichor_boxes_html.append(
            f'<label class="ichor-opt">'
            f'<input type="checkbox" data-ichor-id="{escape(st["id"])}">'
            f'<span class="ichor-opt-meta">'
            f'<strong>{escape(st["name"])}</strong>'
            f'<span>{escape(st["category"])} · {escape(cost_badge)} — {escape(st["note"])}</span>'
            f"</span></label>"
        )

    ichor_planner_payload = {
        "version": data["version"],
        "perry_hp": m["perry_hp"],
        "rocket_half_heart_coin": m["half_heart_coin"],
        "steps": ichor_steps,
    }

    econ_faqs = [
        (
            f"Why are Upgrade Rocket items {m['half_heart_coin']}+ coins when I only have 140 coins?",
            f"Without permanent economy upgrades, reaching the first Upgrade Rocket below the {m['half_heart_coin']}-coin Half Heart price is normal. Unlock Formation Bonus (Beta 0.10) and Scouts (Alpha 0.9) in the Ichor Shop to generate steady coin surplus.",
            None,
        ),
        (
            "How many Match Burst weapons exist in the Upgrade Rocket shop?",
            f"Patch {data['version']} includes {data['match_burst_count']} distinct Match Burst weapons, each upgradable through {data['match_burst_levels']} power levels inside the Upgrade Rocket shop, with active tiers displayed in the pause Inventory UI.",
            None,
        ),
        (
            "How do I unlock the Big Gains and Big Ticket Item achievements?",
            f"Big Gains requires buying 10 total upgrades in the Ichor Shop (start with lower-cost Rank 1 buys such as Match Heal at {m['ichor_mh_r1']} Ichor and Grow Heart at {m['ichor_gh_r1']} Ichor in the EA preview UI). Big Ticket Item requires spending 1,000 coins on a single item in a run—stack Formation Bonus and coin Scouts.",
            (f"{BASE}speed-score-10k-guide/?goal=coin1k#speed-planner", "Open the 1,000-Coin Banking Planner"),
        ),
    ]

    econ_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Ichor Shop &amp; Rocket Upgrades Guide</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_upgrades']} Upgrade Entries</span></p>

    <div class="answer-box">
      <p>Short on coins at the first Upgrade Rocket? Buy <strong>Match Heal Rank 1</strong> ({m['ichor_mh_r1']} Ichor in EA preview UI), <strong>Grow Heart Rank 1</strong> ({m['ichor_gh_r1']} Ichor in EA preview UI), <strong>Formation Bonus</strong>, and <strong>Scouts</strong> in the Ichor Shop first—then spend in-run coins on the <strong>{data['match_burst_count']} Match Burst weapons</strong> instead of {m['half_heart_coin']}-coin half hearts.</p>
    </div>

    {next_actions_bar([
        ("#ichor-planner", "Ichor Priority Planner", "Track Big Gains (10 buys)"),
        (f"{BASE}speed-score-10k-guide/?goal=coin1k#speed-planner", "1,000-Coin Banking Guide", "Big Ticket Item route"),
        (f"{BASE}perry-build/", f"Perry {m['perry_hp']}-HP Ichor Plan", "Mandatory survival order"),
        (f"{BASE}achievements/?cat=Score%20%26%20Economy#ach-table", "Economy Achievements", "Big Gains & Big Spender"),
    ])}

    <section id="ichor-planner" class="tool-box" data-msc-ichor-planner>
      <h2 style="margin-top:0;">Interactive Ichor Priority &amp; Big Gains (10-Upgrade) Planner</h2>
      <p>Check the permanent upgrades you own or plan to buy next. Known EA preview UI prices are totaled separately from unprinted 1.0 ranks (never treated as 0), and your build syncs straight into the URL for zero-storage sharing.</p>
      <div class="preset-row" aria-label="Ichor priority presets">
        <button type="button" class="chip-btn" data-ichor-preset="first-clear" aria-pressed="false">First Clear Sustain</button>
        <button type="button" class="chip-btn" data-ichor-preset="perry-2hp" aria-pressed="false">Perry {m['perry_hp']}-HP Survival</button>
        <button type="button" class="chip-btn" data-ichor-preset="coin-fix" aria-pressed="false">Early Coin Fix</button>
        <button type="button" class="chip-btn" data-ichor-preset="big-gains-10" aria-pressed="false">Big Gains (10 Upgrades)</button>
      </div>
      <div class="ichor-checklist">
        {"".join(ichor_boxes_html)}
      </div>
      <div class="share-bar">
        <button type="button" class="btn-secondary" data-action="share-ichor">Copy Share Link</button>
        <button type="button" class="chip-btn" data-action="clear-ichor">Clear Selection</button>
        <span class="share-note" data-role="ichor-share-status" aria-live="polite">Shareable URL params: ?preset=&amp;ichor=</span>
      </div>
      <div id="ichor-planner-output" class="planner-result" aria-live="polite"></div>
      <script id="msc-ichor-data" type="application/json">{safe_json_ld(ichor_planner_payload)}</script>
    </section>

    <section id="upgrade-table" class="tool-box" data-msc-table data-noun="upgrades" data-param-cat="source" data-param-slug="item">
      <div class="chip-row" aria-label="Filter by upgrade source">
        <button type="button" class="chip-btn" data-cat-chip="all" aria-pressed="true">All ({m['n_upgrades']})</button>
        <button type="button" class="chip-btn" data-cat-chip="Ichor Permanent" aria-pressed="false">Ichor Permanent ({m['n_ichor_upgs']})</button>
        <button type="button" class="chip-btn" data-cat-chip="Upgrade Rocket" aria-pressed="false">Upgrade Rocket ({m['n_rocket_upgs']})</button>
        <button type="button" class="chip-btn" data-cat-chip="In-Run Level-Up" aria-pressed="false">In-Run Level-Up ({m['n_levelup_upgs']})</button>
      </div>
      <div class="filter-bar">
        <div class="filter-field">
          <label for="upg-search">Search upgrade, cost, or effect</label>
          <input id="upg-search" type="search" placeholder="e.g. Formation, Scouts, {m['half_heart_coin']}, Match Burst" data-filter="search">
        </div>
        <div class="filter-field">
          <label for="upg-source">Upgrade Source</label>
          <select id="upg-source" data-filter="cat">
            <option value="all">All Sources ({m['n_upgrades']})</option>
            <option value="Ichor Permanent">Ichor Permanent ({m['n_ichor_upgs']})</option>
            <option value="Upgrade Rocket">Upgrade Rocket ({m['n_rocket_upgs']})</option>
            <option value="In-Run Level-Up">In-Run Level-Up ({m['n_levelup_upgs']})</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="upg-sort">Sort By</label>
          <select id="upg-sort" data-filter="sort">
            <option value="default">Recommended Priority Order</option>
            <option value="name-asc">Name (A–Z)</option>
          </select>
        </div>
        <div class="filter-field">
          <button type="button" class="btn-secondary" data-action="reset">Reset Filters</button>
        </div>
      </div>
      <div class="share-bar" style="margin:0 0 10px;">
        <button type="button" class="btn-secondary" data-action="share-table">Copy Filtered Link</button>
        <span class="share-note" data-role="share-status" aria-live="polite">Table filters sync automatically to URL parameters.</span>
      </div>
      <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_upgrades']} of {m['n_upgrades']} upgrades.</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Upgrade / Item</th>
              <th>Ranks</th>
              <th>Cost / Snapshot Note</th>
              <th>Priority</th>
              <th>Exact Effect &amp; Synergy</th>
            </tr>
          </thead>
          <tbody>
            {"".join(upg_rows)}
            <tr data-empty-row hidden><td colspan="5">No upgrades match the current filter. Click Reset Filters to show all {m['n_upgrades']} upgrades.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="ichor-order" class="prose-block">
      <h2>Recommended Ichor Shop Unlock Order</h2>
      <p>Ichor persists across every run (including losses). Costs labeled <em>EA preview UI</em> come directly from the official developer Ichor Shop showcase; later additions (Scouts and Formation Bonus) are verified from Alpha 0.9 and Beta 0.10 patch notes.</p>
      {shot_figure("/assets/match-shot-chimera/frames/ichor-shop-ui.webp", "Buy Upgrades with Ichor screen displaying Deadly Ammunition, Fast Bullets, Boosters, Grow Heart, Match Heal, and Revive with 250 Ichor cost", eager=True)}
      <ol class="step-list">
        <li><strong>Match Heal Rank 1 ({m['ichor_mh_r1']} Ichor in EA preview UI):</strong> Cheap sustain (+25% chance for matches to spawn a 1/4 heart) that immediately replaces expensive {m['half_heart_coin']}-coin Rocket hearts.</li>
        <li><strong>Grow Heart Rank 1 ({m['ichor_gh_r1']} Ichor in EA preview UI):</strong> Adds +1 permanent heart—mandatory before pushing <a href="{BASE}perry-build/">Perry</a> ({m['perry_hp']} base HP in Patch {escape(data['version'])}).</li>
        <li><strong>Formation Bonus &amp; Scouts:</strong> Formation Bonus rewards precise aim with extra coins; Scouts let you choose mid-run coin/XP drops and specific bosses.</li>
        <li><strong>Deadly Ammunition &amp; Revive:</strong> +10% shot damage per rank helps tear through the Beta 0.11 +50% post-shop boss HP increase, while Revive protects Level 3 and portal runs.</li>
      </ol>
    </section>

    <section id="rocket-scouts" class="prose-block">
      <h2>Upgrade Rocket, Scouts &amp; Match Burst Synergy</h2>
      <p>Scouts appear mid-level once unlocked in the Ichor Shop and display both the upcoming boss silhouette (such as Carpy Die 'em) and bonus reward type (coins or XP). Taking coin Scouts early lets you fund higher Match Burst weapon tiers at the Upgrade Rocket instead of scraping for heals.</p>
      <div class="profile-grid">
        <div class="profile-card">
          <h3>Scouts Mid-Run Target</h3>
          {shot_figure("/assets/match-shot-chimera/frames/scouts-route.webp", "Green hexagonal Scout target at the top of the screen offering a Carpy boss route with bonus XP")}
        </div>
        <div class="profile-card">
          <h3>Match Burst Triggered on Carpy</h3>
          {shot_figure("/assets/match-shot-chimera/frames/carpy-match-burst.webp", "Three-way yellow Match Burst beams firing out from the chimera during the Carpy Die 'em fight")}
        </div>
      </div>
    </section>

    {faq_block(econ_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/ichor-shop-and-upgrades/index.html"] = shell_page(
        rel_path=f"{GAME}/ichor-shop-and-upgrades/index.html",
        title="Match Shot Chimera Ichor Shop & Rocket Upgrades Guide",
        desc=(
            f"Complete Patch {data['version']} Match Shot Chimera economy guide: {m['n_ichor_upgs']} Ichor upgrades, "
            f"{data['match_burst_count']} Match Burst weapons, {m['half_heart_coin']}/{m['full_heart_coin']}-coin Rocket heals, and priority order."
        ),
        canonical=f"{SITE}{BASE}ichor-shop-and-upgrades/",
        body_format="database",
        main_html=econ_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/ichor-shop-ui.webp",
        include_ad=True,
        include_tools=True,
    )
    faqs_by_rel[f"{GAME}/ichor-shop-and-upgrades/index.html"] = [(q, a) for q, a, _ in econ_faqs]

    # ------------------------------------------------------------------
    # 5B. NEW DEEP-DIVE GUIDE: SPEED MULTIPLIERS, 10K SCORE, 1K COIN & 1.0 MECHANICS
    # ------------------------------------------------------------------
    mech_rows = "".join(
        f"<tr><td><strong>{escape(it['system'])}</strong></td>"
        f"<td>{escape(it['patch'])}</td>"
        f"<td>{escape(fmt_tokens(it['detail'], data, m))}</td></tr>"
        for it in data.get("patch_1_0_mechanics", [])
    )
    speed_planner_payload = {
        "version": data["version"],
        "rocket_half_heart_coin": m["half_heart_coin"],
        "rocket_full_heart_coin": m["full_heart_coin"],
        "characters": data["characters"],
    }
    speed_faqs = [
        (
            "Do speed multipliers (x1.5 to x3.0) work on Difficulty 0?",
            f"Yes. All {m['n_speeds']} speed multiplier settings run independently of Difficulty 0–3, so you can farm Speedster, GOTTA GO, FAST, That was too fast., and Beta 0.11+ speed score bonuses on Difficulty 0.",
            None,
        ),
        (
            "How do you reach 10,000 score (Ascendant) in a single run?",
            "Combine a higher pre-game speed tier (x2.0 to x3.0) on Difficulty 0 with continuous match-3 combos and enter the post-Level-3 portal to add the 4th Final Boss's points to your total.",
            (f"{BASE}final-boss-portal-ending/", "See how to enter the post-Level-3 portal"),
        ),
        (
            "How do you save 1,000 coins for a single item (Big Ticket Item)?",
            f"Unlock Formation Bonus and Scouts in the Ichor Shop, rely on Match Heal instead of buying {m['half_heart_coin']}/{m['full_heart_coin']}-coin Rocket hearts, pick Coin Scouts across Levels 1–2, and hold your coin bankroll until a 1,000-coin shop item appears (official patch notes do not list exact prices for individual Match Burst tiers).",
            (f"{BASE}ichor-shop-and-upgrades/?preset=coin-fix#ichor-planner", "Load the Early Coin Fix Ichor preset"),
        ),
        (
            "What new quality-of-life mechanics shipped in Patch 1.0?",
            f"Patch {data['version']} ({data['release_date']}) added {m['n_achs']} Steam Achievements, an all-difficulty High Score display, hand-drawn ending cutscene & credits, a Cutscene Replay Menu, skippable cutscenes, control remapping UI, automatic cursor hiding, improved boss block randomness, and faster Level 2 dynamic scrolling.",
            None,
        ),
    ]
    speed_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Speed, 10k Score &amp; 1.0 Mechanics</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_mech']} Verified Systems</span></p>

    <div class="answer-box">
      <p><strong>Fastest endgame formula:</strong> Keep <strong>Difficulty 0</strong> selected while raising pre-game speed to <strong>x2.0–x3.0</strong> on <strong><a href="{BASE}wally-build/">Wally</a></strong> (or <strong>Jeremy</strong>) to activate Beta 0.11+ speed score bonuses, unlock <strong>Formation Bonus + Scouts</strong> to bank 1,000 coins for <strong>Big Ticket Item</strong>, and enter the 4th Boss Portal to push past <strong>10,000 score (Ascendant)</strong>.</p>
      <ol class="step-list">
        <li><strong>Decouple Speed from Difficulty:</strong> High speeds grant score bonuses even on Difficulty 0—never stack Difficulty 3 and x3.0 speed in the same attempt.</li>
        <li><strong>Run Wally for x2.5–x3.0 safety:</strong> Wally's 2-hit Shield Wall absorbs sped-up bullet curtains while Match Bursts clear boss grids.</li>
        <li><strong>Skip Rocket heals on coin-banking runs:</strong> Rely on Ichor Match Heal so you avoid draining cash on {m['half_heart_coin']}/{m['full_heart_coin']}-coin Rocket hearts while saving for the 1,000-coin achievement.</li>
        <li><strong>Favor Coin Scouts on Levels 1–2:</strong> Combine Formation Bonus precision clears with Coin Scouts to grow your in-run bankroll (for example, Level 3 runs can carry 900+ coins into Space) until a 1,000-coin shop item appears.</li>
        <li><strong>Take the post-Level-3 portal on 10k attempts:</strong> Adding the rebalanced 4th Final Boss extends your scoring ceiling past a standard Level 3 finish.</li>
        <li><strong>Check Pause Inventory &amp; High Score board:</strong> Verify active Match Burst power levels mid-run via Pause Inventory and confirm new records on Patch {escape(data['version'])}'s all-difficulty High Score display.</li>
      </ol>
    </div>

    {next_actions_bar([
        ("#speed-planner", "Speed & 10k Calculator", "Build shareable target plan"),
        (f"{BASE}wally-build/", "Wally x3 Speed Build", "Safest high-speed tank"),
        (f"{BASE}final-boss-portal-ending/", "4th Boss Portal Route", "Extra points for 10k runs"),
        (f"{BASE}achievements/?cat=Speed#ach-table", "Track 4 Speed Unlocks", "x1.5 through x3.0 status"),
    ])}

    <div class="toc-bar" aria-label="On this page">
      <a href="#speed-planner">Speed &amp; 1k-Coin Planner</a>
      <a href="#patch-1-0-mechanics">Patch {escape(data['version'])} Mechanics ({m['n_mech']})</a>
      <a href="#coin-banking">1,000-Coin Banking Route</a>
      <a href="#score-stacking">5k &amp; 10k Score Stacking</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="speed-planner" class="tool-box" data-msc-speed-planner>
      <h2 style="margin-top:0;">Interactive Speed, 10k Score &amp; 1,000-Coin Planner</h2>
      <p>Pick your target milestone, character, and game speed to generate an exact Scout, Rocket, and Difficulty checklist. Settings sync to URL parameters for zero-storage sharing.</p>
      <div class="filter-bar">
        <div class="filter-field">
          <label for="sp-goal">Target Milestone</label>
          <select id="sp-goal">
            <option value="score10k">10,000 Score (Ascendant)</option>
            <option value="score5k">5,000 Score (Arrived)</option>
            <option value="coin1k">1,000-Coin Single Item (Big Ticket Item)</option>
            <option value="speed3">x1.5–x3.0 Speed Clears</option>
          </select>
        </div>
        <div class="filter-field">
          <label for="sp-char">Character</label>
          <select id="sp-char">{char_opts}</select>
        </div>
        <div class="filter-field">
          <label for="sp-speed">Pre-Game Speed</label>
          <select id="sp-speed">{speed_opts}</select>
        </div>
      </div>
      <div class="share-bar">
        <button type="button" class="btn-secondary" data-action="share-speed">Copy Share Link</button>
        <span class="share-note" data-role="speed-share-status" aria-live="polite">Live URL params: ?goal=&amp;char=&amp;speed=</span>
      </div>
      <div id="speed-planner-output" class="planner-result" aria-live="polite"></div>
      <script id="msc-speed-data" type="application/json">{safe_json_ld(speed_planner_payload)}</script>
    </section>

    <section id="patch-1-0-mechanics">
      <h2>Patch {escape(data['version'])} Full-Release Mechanics Reference ({m['n_mech']} Systems)</h2>
      <p>Every major gameplay system verified across the Beta 0.10–0.11 overhaul and the Patch {escape(data['version'])} full release on Steam (<a href="{escape(data['steam_url'])}" target="_blank" rel="noopener noreferrer">official Steam store hub</a>):</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>System / Mechanic</th><th>Introduced / Tuned</th><th>Verified Full-Release Behavior</th></tr>
          </thead>
          <tbody>{mech_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="coin-banking" class="prose-block">
      <h2>How to Bank 1,000 Coins for Big Ticket Item</h2>
      <p>A normal un-upgraded run often stalls under {m['half_heart_coin']} coins at the first Upgrade Rocket, and both <strong>Big Ticket Item</strong> (spend 1,000 coins on one item) and <strong>Big Spender</strong> (10,000 cumulative coins) sit at 0.0% global Steam completion as of {escape(data['updated'])}. Because official patch notes confirm 3 Match Burst weapons (3 power levels each) without printing exact individual item prices above the {m['half_heart_coin']}/{m['full_heart_coin']}-coin heals, the safest strategy is to maximize coin income and hold cash until a 1,000-coin purchase is available.</p>
      {shot_figure("/assets/match-shot-chimera/frames/king-killion-fight-800.webp", "Level 3 King Killion Billions combat HUD displaying 945 coins banked, XP Level 14, and 3595 score", eager=True)}
      <ol class="step-list">
        <li><strong>Unlock Formation Bonus + Scouts first:</strong> Formation Bonus rewards careful aiming with extra coins, while Scouts let you choose mid-stage coin payouts.</li>
        <li><strong>Run Difficulty 0 at x1.0–x1.5 speed:</strong> Cleaner aim triggers more Formation Bonus payouts than frantic x3 dodging.</li>
        <li><strong>Hold coins past optional Level 1–2 heals:</strong> Use Match Heal (Ichor + Level-Up card) for heart recovery instead of paying {m['half_heart_coin']} or {m['full_heart_coin']} coins at the Rocket, preserving your bankroll until you see a 1,000-coin item in the shop.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/scouts-route.webp", "Green hexagonal Scout target offering targeted boss routing and bonus currency or XP rewards")}
    </section>

    <section id="score-stacking" class="prose-block">
      <h2>Stacking Speed Multipliers for 5,000 &amp; 10,000 Score Runs</h2>
      <p>Standard x1.0 clears through Level 3 reliably cross <strong>3,000 score (Power Whelming)</strong>, but reaching <strong>5,000 (Arrived)</strong> and <strong>10,000 (Ascendant)</strong> depends on Beta 0.11's speed score bonuses and dense match-3 combos. Exact speed-multiplier percentages are not printed in the patch notes, so step up from x1.5 → x2.0 → x2.5 → x3.0 on Difficulty 0 while keeping one upgraded Match Burst weapon online.</p>
      <div class="profile-grid">
        <div class="profile-card">
          <h3>Match Burst Chain Clears</h3>
          {shot_figure("/assets/match-shot-chimera/frames/carpy-match-burst.webp", "Carpy Die 'em taking three-way Match Burst damage during a rapid score-building match-3 chain")}
        </div>
        <div class="profile-card">
          <h3>Upgrade Rocket Shop Economy</h3>
          {shot_figure("/assets/match-shot-chimera/frames/upgrade-rocket-shop.webp", "Upgrade Rocket shop displaying the 200-coin half heart and 400-coin full heart heal options beside the rocket")}
        </div>
      </div>
    </section>

    {faq_block(speed_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/speed-score-10k-guide/index.html"] = shell_page(
        rel_path=f"{GAME}/speed-score-10k-guide/index.html",
        title="Match Shot Chimera Speed, 10k Score & 1.0 Mechanics",
        desc=(
            f"Unlock x1.5–x3 speed clears, 10,000 score (Ascendant), and 1,000-coin Big Ticket Item in "
            f"Match Shot Chimera Patch {data['version']} with all {m['n_mech']} verified mechanics."
        ),
        canonical=f"{SITE}{BASE}speed-score-10k-guide/",
        body_format="beginner",
        main_html=speed_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/king-killion-fight-1280.webp",
        include_ad=True,
        include_tools=True,
    )
    faqs_by_rel[f"{GAME}/speed-score-10k-guide/index.html"] = [(q, a) for q, a, _ in speed_faqs]

    # ------------------------------------------------------------------
    # 6. ALL 29 STEAM ACHIEVEMENTS + URL PROGRESS CHECKLIST (F4 database)
    # ------------------------------------------------------------------
    cat_counts = {}
    for a in data["achievements"]:
        cat_counts[a["category"]] = cat_counts.get(a["category"], 0) + 1

    ach_rows = []
    for idx, a in enumerate(data["achievements"]):
        badge_cls = {
            "Bosses": "badge-red",
            "Difficulty": "badge-blue",
            "Speed": "badge-gold",
            "Score & Economy": "badge-green",
            "Characters & Runs": "badge-blue",
        }.get(a["category"], "badge-blue")
        ach_rows.append(
            f'<tr id="ach-{escape(a["api_name"])}" data-slug="{escape(a["api_name"])}" data-cat="{escape(a["category"])}" '
            f'data-pct="{a["global_percent"]:.1f}" data-name="{escape(a["name"])}" data-order="{idx}">'
            f'<td class="ach-check-cell"><input type="checkbox" data-ach-api="{escape(a["api_name"])}" aria-label="Mark {escape(a["name"])} completed"></td>'
            f'<td><div class="entity-cell">{icon_img(a["icon"], alt="", cls="entity-icon")}'
            f'<div><strong>{escape(a["name"])}</strong>'
            f'<div style="margin-top:3px;"><span class="badge {badge_cls}">{escape(a["category"])}</span></div></div></div></td>'
            f'<td>{escape(a["description"])}</td>'
            f'<td><strong>{a["global_percent"]:.1f}%</strong></td>'
            f'<td>{escape(fmt_tokens(a["tip"], data, m))}</td></tr>'
        )

    ach_faqs = [
        (
            "How many Steam achievements are in Match Shot Chimera 1.0?",
            f"Patch {data['version']} ({data['release_date']}) launched with exactly {m['n_achs']} Steam achievements, and none of them are hidden.",
            None,
        ),
        (
            "Can you stack speed achievements with Difficulty 0?",
            f"Yes. All {m['n_speeds']} speed achievements (x1.5 through x3.0) can be cleared on Difficulty 0 while still granting Beta 0.11+ speed score bonuses toward the 5,000 and 10,000 score unlocks.",
            (f"{BASE}speed-score-10k-guide/", "Open the Speed & 10k Score Guide"),
        ),
        (
            "Which boss achievement is currently the rarest?",
            f"As of {data['updated']}, Factory Defect (Maw Maw, {m['factory_pct']:.1f}%) and Homeworld (Final Boss, {m['hive_pct']:.1f}%) are the rarest boss clears, while Crab Down (Heliclawpter) leads at {m['crab_pct']:.1f}%.",
            (f"{BASE}final-boss-portal-ending/", "Read the Final Boss Portal & Ending Guide"),
        ),
    ]

    ach_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Achievements: All {m['n_achs']} Steam Unlocks</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_achs']} Achievements (0 Hidden)</span></p>

    <div class="answer-box">
      <p>Steam Patch {escape(data['version'])} includes <strong>{m['n_achs']} visible achievements</strong> (0 hidden): {cat_counts.get('Bosses', 0)} Boss clears, {cat_counts.get('Difficulty', 0)} Difficulty clears, {cat_counts.get('Speed', 0)} Speed clears, {cat_counts.get('Score & Economy', 0)} Score &amp; Economy goals, and {cat_counts.get('Characters & Runs', 0)} Character &amp; Run milestones. Global unlock rates below reflect Steam API snapshot data sampled on {escape(data['updated'])}.</p>
    </div>

    {next_actions_bar([
        (f"{BASE}final-boss-portal-ending/", "Homeworld (4th Boss)", f"{m['hive_pct']:.1f}% global · Portal guide"),
        (f"{BASE}speed-score-10k-guide/", "Speed x3 & 10k Score", "Stack 6 rare 0.0% unlocks"),
        (f"{BASE}perry-build/", "Reflector (Perry)", f"{m['perry_pct']:.1f}% global · {m['perry_hp']}-HP route"),
        (f"{BASE}wally-build/", "Wally Was Here", f"{m['wally_pct']:.1f}% global · Shield tank"),
    ])}

    <div data-msc-ach-tracker>
      <section id="ach-tracker" class="tool-box">
        <h2 style="margin-top:0;">URL-Shareable {m['n_achs']}-Achievement Progress Checklist</h2>
        <p id="ach-progress-summary" class="status-line" aria-live="polite">Tracked progress: 0 / {m['n_achs']} achievements (0%) — saved in URL only (zero cookies/storage).</p>
        <div class="ach-progress-track" aria-hidden="true"><div id="ach-progress-fill" class="ach-progress-fill"></div></div>
        <div id="ach-next-recommendation" class="ach-next-line" aria-live="polite">Check off completed unlocks below to calculate your next highest-value stacked run.</div>
        <div class="preset-row" aria-label="Achievement phase presets">
          <button type="button" class="chip-btn" data-ach-preset="phase1" aria-pressed="false">Simulate Phase 1 Done</button>
          <button type="button" class="chip-btn" data-ach-preset="phase2" aria-pressed="false">Simulate Phase 2 Done</button>
          <button type="button" class="chip-btn" data-ach-preset="phase3" aria-pressed="false">Simulate Phase 3 Done</button>
          <button type="button" class="chip-btn" data-action="clear-ach">Clear Checklist</button>
          <button type="button" class="btn-secondary" data-action="share-ach">Copy Progress Link</button>
          <span class="share-note" data-role="ach-share-status" aria-live="polite">Bookmark or share your ?done= link.</span>
        </div>
      </section>

      <section id="ach-table" class="tool-box" data-msc-table data-noun="achievements" data-param-cat="cat" data-param-slug="ach">
        <div class="chip-row" aria-label="Filter achievements by category">
          <button type="button" class="chip-btn" data-cat-chip="all" aria-pressed="true">All ({m['n_achs']})</button>
          <button type="button" class="chip-btn" data-cat-chip="Bosses" aria-pressed="false">Bosses ({cat_counts.get('Bosses', 0)})</button>
          <button type="button" class="chip-btn" data-cat-chip="Difficulty" aria-pressed="false">Difficulty ({cat_counts.get('Difficulty', 0)})</button>
          <button type="button" class="chip-btn" data-cat-chip="Speed" aria-pressed="false">Speed ({cat_counts.get('Speed', 0)})</button>
          <button type="button" class="chip-btn" data-cat-chip="Score &amp; Economy" aria-pressed="false">Score &amp; Economy ({cat_counts.get('Score & Economy', 0)})</button>
          <button type="button" class="chip-btn" data-cat-chip="Characters &amp; Runs" aria-pressed="false">Characters &amp; Runs ({cat_counts.get('Characters & Runs', 0)})</button>
        </div>
        <div class="filter-bar">
          <div class="filter-field">
            <label for="ach-search">Search achievement name or unlock</label>
            <input id="ach-search" type="search" placeholder="e.g. Homeworld, Perry, 10000, speed" data-filter="search">
          </div>
          <div class="filter-field">
            <label for="ach-cat">Category</label>
            <select id="ach-cat" data-filter="cat">
              <option value="all">All Categories ({m['n_achs']})</option>
              <option value="Bosses">Bosses ({cat_counts.get('Bosses', 0)})</option>
              <option value="Difficulty">Difficulty ({cat_counts.get('Difficulty', 0)})</option>
              <option value="Speed">Speed ({cat_counts.get('Speed', 0)})</option>
              <option value="Score &amp; Economy">Score &amp; Economy ({cat_counts.get('Score & Economy', 0)})</option>
              <option value="Characters &amp; Runs">Characters &amp; Runs ({cat_counts.get('Characters & Runs', 0)})</option>
            </select>
          </div>
          <div class="filter-field">
            <label for="ach-sort">Sort Order</label>
            <select id="ach-sort" data-filter="sort">
              <option value="default">Steam Schema Order</option>
              <option value="pct-desc">Global Unlock % (High to Low)</option>
              <option value="pct-asc">Global Unlock % (Low to High)</option>
              <option value="name-asc">Achievement Name (A–Z)</option>
            </select>
          </div>
          <div class="filter-field">
            <button type="button" class="btn-secondary" data-action="reset">Reset Filters</button>
          </div>
        </div>
        <div class="share-bar" style="margin:0 0 10px;">
          <button type="button" class="btn-secondary" data-action="share-table">Copy Filtered Link</button>
          <span class="share-note" data-role="share-status" aria-live="polite">Filters &amp; progress sync to URL parameters.</span>
        </div>
        <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_achs']} of {m['n_achs']} achievements.</p>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Done</th>
                <th>Achievement</th>
                <th>Official Steam Requirement</th>
                <th>Global % ({escape(data['updated'])})</th>
                <th>Fastest Unlock Tip</th>
              </tr>
            </thead>
            <tbody>
              {"".join(ach_rows)}
              <tr data-empty-row hidden><td colspan="5">No achievements match your filter. Click Reset Filters to restore all {m['n_achs']} unlocks.</td></tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>

    <section id="stacking-route" class="prose-block">
      <h2>Fastest 100% Stacking Roadmap</h2>
      <ol class="step-list">
        <li><strong>Phase 1 (Ichor &amp; Starter Clears):</strong> Clear Difficulty 0 with Jeremy while unlocking <strong>Crab Down</strong>, <strong>Dead Guy</strong>, <strong>Dethroned</strong>, <strong>Getting Started (1k)</strong>, and <strong>Big Gains (10 Ichor upgrades)</strong>.</li>
        <li><strong>Phase 2 (Alternate Bosses &amp; Roster):</strong> Use Scouts to target <strong>Carpy Died</strong> and <strong>Factory Defect (Maw Maw)</strong> while clearing with <a href="{BASE}wally-build/">Wally</a> and <a href="{BASE}perry-build/">Perry</a> to unlock <strong>The Three</strong>.</li>
        <li><strong>Phase 3 (Speed + Score Stacking):</strong> Leave Difficulty on 0 and climb x1.5 → x2 → x2.5 → x3 speed to combine speed score bonuses with <strong>Arrived (5k)</strong>, <strong>Ascendant (10k)</strong>, and <strong><a href="{BASE}final-boss-portal-ending/">Homeworld</a></strong> (4th boss portal).</li>
        <li><strong>Phase 4 (Max Difficulty &amp; Coin Totals):</strong> Finish Difficulty 1 → 2 → 3 (<strong>The Destroyer</strong>) and mop up cumulative <strong>Big Spender (10k coin)</strong> and <strong>Homeworlds (10 wins)</strong>.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/king-killion-fight-800.webp", "Level 3 King Killion Billions boss battle with XP Level 14, 945 coins, and 3595 score shown on the HUD")}
      <p>You can compare your live unlock ratios directly on the <a href="https://steamcommunity.com/stats/3552220/achievements?l=english" target="_blank" rel="noopener noreferrer">official Steam Global Achievement Stats page</a>.</p>
    </section>

    {faq_block(ach_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/achievements/index.html"] = shell_page(
        rel_path=f"{GAME}/achievements/index.html",
        title=f"Match Shot Chimera Achievements: All {m['n_achs']} Steam Unlocks",
        desc=(
            f"Search and track all {m['n_achs']} Match Shot Chimera Steam achievements (0 hidden) with {data['updated']} "
            f"global unlock rates and a shareable 100% checklist."
        ),
        canonical=f"{SITE}{BASE}achievements/",
        body_format="database",
        main_html=ach_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/king-killion-fight-1280.webp",
        include_ad=True,
        include_tools=True,
    )
    faqs_by_rel[f"{GAME}/achievements/index.html"] = [(q, a) for q, a, _ in ach_faqs]

    # ------------------------------------------------------------------
    # 7. CO-OP, CONTROLS, STEAM DECK & DEMO (F7 platform)
    # ------------------------------------------------------------------
    plat_rows = "".join(
        f"<tr><td><strong>{escape(p['platform'])}</strong></td>"
        f"<td>{escape(p['status'])}</td>"
        f"<td>{escape(fmt_tokens(p['price'], data, m))}</td>"
        f"<td>{escape(p['min_spec'])}</td>"
        f"<td>{escape(p['notes'])}</td></tr>"
        for p in data["platforms"]
    )
    fix_rows = "".join(
        f"<tr><td><strong>{escape(fx['issue'])}</strong></td>"
        f"<td>{escape(fx['status'])}</td>"
        f"<td>{escape(fx['detail'])}</td></tr>"
        for fx in data["fixed_issues"]
    )
    plat_faqs = [
        (
            "Does Match Shot Chimera have online multiplayer?",
            f"It has no native online lobby server, but supports up to {data['coop_max_players']}-player Shared/Split Screen Local Co-op and Steam Remote Play Together so friends can join over Steam streaming.",
            None,
        ),
        (
            "Can you move your chimera with the mouse cursor?",
            "Official itch.io notes confirm left, middle, and right mouse clicks can replace the Z, X, and C action keys, and Patch 1.0 added a control remapping UI plus cursor auto-hide on launch; mouse-cursor movement itself is not confirmed in available official materials.",
            None,
        ),
        (
            "Does Match Shot Chimera work on Steam Deck?",
            "Yes—the Steam release ships with a native Linux/SteamOS build, full controller support, and dedicated Steam Deck UI scaling added in Alpha 0.6, though Valve has not yet issued an official Deck Verified badge.",
            None,
        ),
    ]

    plat_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Co-op, Controls, Steam Deck &amp; Demo</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · Win / Mac / SteamOS</span></p>

    <div class="answer-box">
      <p><strong>Platform Verdict:</strong> Match Shot Chimera {escape(data['version'])} runs natively on <strong>Windows, macOS, and Linux/SteamOS</strong> ({data['price_usd']}, {data['storage_mb']} MB), supports <strong>up to {data['coop_max_players']}-player Local Co-op + Steam Remote Play Together</strong>, and includes full controller support plus 1.0 control remapping. Steam has no active free demo, while itch.io still hosts the older {escape(data['itch_demo_version'])} alpha demo.</p>
    </div>

    {next_actions_bar([
        (f"{BASE}beginners-guide/", "Beginner Survival Guide", "Pupil hitbox & Rocket loop"),
        (f"{BASE}characters/", "Compare All 3 Chimeras", "Pick co-op carry character"),
        (f"{BASE}speed-score-10k-guide/", "Patch 1.0 Mechanics", "Inventory UI, scroll & high scores"),
        (f"{BASE}final-boss-portal-ending/", "Secret 4th Boss & Ending", "Cutscene Replay & credits"),
    ])}

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Platform / Build</th>
            <th>Status ({escape(data['updated'])})</th>
            <th>Price</th>
            <th>Minimum Specs</th>
            <th>Key Features &amp; Notes</th>
          </tr>
        </thead>
        <tbody>{plat_rows}</tbody>
      </table>
    </div>

    <div class="toc-bar" aria-label="On this page">
      <a href="#coop">{data['coop_max_players']}-Player Local Co-op</a>
      <a href="#controls">Controls &amp; 1.0 Remapping</a>
      <a href="#demo">Steam 1.0 vs itch.io Demo</a>
      <a href="#fixes">Fixed Bugs ({m['n_fixes']})</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="coop" class="prose-block">
      <h2>How {data['coop_max_players']}-Player Local Co-op &amp; Remote Play Together Work</h2>
      <p>Added in Alpha 0.9, Local Co-op supports up to <strong>{data['coop_max_players']} players</strong> on one screen—or online via <strong>Steam Remote Play Together</strong> (only the host needs to own the game on Steam).</p>
      <ol class="step-list">
        <li><strong>Carry-your-friends health model:</strong> Player 1 keeps the standard multi-heart life pool, while co-op partners go down into a downed state whenever hit. (A harder shared-health "die with your friends" mode was tested internally during Early Access but remains unimplemented as of Patch {escape(data['version'])}.)</li>
        <li><strong>Two ways to resurrect partners:</strong> Either hover inside a downed partner's glowing <code>REZ</code> circle until the revive finishes, or trigger a match-3 explosion to drop an <strong>insta-rez pickup</strong>.</li>
        <li><strong>Controller pairing:</strong> Plug in Xbox, DualShock, DualSense, or generic USB/Bluetooth gamepads before starting a run, or invite friends through the Steam Overlay Remote Play Together menu.</li>
      </ol>
      {shot_figure("/assets/match-shot-chimera/frames/local-coop-rez.webp", "Local co-op gameplay showing Player 1 dodging orange beams while a downed partner sits inside a glowing REZ circle", eager=True)}
    </section>

    <section id="controls" class="prose-block">
      <h2>Controls, Patch {escape(data['version'])} Remapping &amp; Mouse Status</h2>
      <p>Match Shot Chimera supports full gamepads (DualShock, DualSense, and Xbox layouts), keyboards, and mouse action buttons:</p>
      <ul class="step-list">
        <li><strong>Action keys &amp; mouse clicks:</strong> On keyboard, left, middle, and right mouse clicks can be used in place of the <code>Z</code>, <code>X</code>, and <code>C</code> action inputs.</li>
        <li><strong>Patch {escape(data['version'])} remapping &amp; Pause Inventory UI:</strong> Full custom keybind remapping and automatic mouse-cursor hiding on run start shipped on {escape(data['release_date'])}, alongside the Beta 0.11+ pause menu Inventory UI and cutscene skip/replay options.</li>
        <li><strong>Movement precision:</strong> Alpha 0.7.4 removed movement acceleration for crisp instant-stop shmup dodging. Mouse-cursor ship movement has not been confirmed in available official materials.</li>
        <li><strong>Steam Deck / SteamOS:</strong> Ships as a native 64-bit Linux/SteamOS binary ({data['storage_mb']} MB, {data['ram_gb']} GB RAM) with Alpha 0.6 Deck UI scaling and full gamepad navigation.</li>
      </ul>
      {shot_figure("/assets/match-shot-chimera/frames/weak-point-pupil.webp", "Pupil weak point tutorial diagram illustrating the exact hitbox center for controller and keyboard micro-dodging")}
    </section>

    <section id="demo" class="prose-block">
      <h2>Steam Patch {escape(data['version'])} vs Free itch.io {escape(data['itch_demo_version'])} Demo</h2>
      <p>If you want to buy the complete game with all {m['n_chars']} characters, {m['n_bosses']} boss/miniboss encounters, {m['n_achs']} achievements, and co-op, get it on the <a href="{escape(data['steam_url'])}" target="_blank" rel="noopener noreferrer">Match Shot Chimera Steam page</a>. If you only want a free mechanics test before buying, download the older {escape(data['itch_demo_version'])} build from the <a href="{escape(data['itch_url'])}" target="_blank" rel="noopener noreferrer">Tyrus itch.io page</a> ({data['itch_demo_sizes_mb']['windows']} MB Windows / {data['itch_demo_sizes_mb']['macos']} MB macOS / {data['itch_demo_sizes_mb']['linux']} MB Linux)—keep in mind that {escape(data['itch_demo_version'])} predates Wally, Perry, Ichor spending, Scouts, Match Bursts, and Local Co-op.</p>
    </section>

    <section id="fixes" class="prose-block">
      <h2>Known Technical Fixes &amp; Patch History ({m['n_fixes']} Tracked Items)</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Issue / Display Behavior</th><th>Status</th><th>Patch Detail</th></tr>
          </thead>
          <tbody>{fix_rows}</tbody>
        </table>
      </div>
    </section>

    {faq_block(plat_faqs)}
    <section class="related-tasks" data-reg></section>
"""
    outputs[f"{GAME}/coop-controls-and-platforms/index.html"] = shell_page(
        rel_path=f"{GAME}/coop-controls-and-platforms/index.html",
        title="Match Shot Chimera Co-op, Controls, Steam Deck & Demo",
        desc=(
            f"Patch {data['version']} platform guide: {data['coop_max_players']}-player local co-op & Remote Play Together, "
            f"1.0 remapping, SteamOS ({data['storage_mb']} MB), and Steam vs itch.io demo."
        ),
        canonical=f"{SITE}{BASE}coop-controls-and-platforms/",
        body_format="platform",
        main_html=plat_main,
        data=data,
        og_image=f"/assets/{GAME}/frames/local-coop-rez.webp",
        include_ad=True,
        include_tools=False,
    )
    faqs_by_rel[f"{GAME}/coop-controls-and-platforms/index.html"] = [(q, a) for q, a, _ in plat_faqs]

    # ------------------------------------------------------------------
    # 8. TRUST PAGES: ABOUT & CONTACT (plain: true, 0 ads)
    # ------------------------------------------------------------------
    about_main = f"""
    <h1>About This Match Shot Chimera Guide</h1>
    <p class="byline"><span>Megabonk.org Editorial Section · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])}</span></p>
    <div class="comic-panel prose-block">
      <h2>Independent Fan-Run Reference</h2>
      <p>This Match Shot Chimera section on Megabonk.org is an independent, unofficial player reference. It is not affiliated with, endorsed by, or sponsored by <strong>{escape(data['developer'])}</strong> or developer <strong>{escape(data['developer_person'])}</strong>.</p>
      <h2>Data Sources &amp; Version Scope</h2>
      <p>All character stats, boss rosters, Upgrade Rocket costs, and achievement tables are compiled from official Steam store metadata (AppID {data['steam_appid']}), developer patch notes from Alpha 0.6 through Patch {escape(data['version'])} ({escape(data['release_date'])}), official Steam Global Achievement API data sampled on {escape(data['updated'])}, and the developer's itch.io {escape(data['itch_demo_version'])} page. Where early Ichor prices originate from the developer's EA preview UI, that scope is explicitly noted beside each entry, and unprinted 1.0 prices are never guessed or counted as zero.</p>
      <h2>Visual Assets &amp; Attribution</h2>
      <p>Gameplay screenshots, cropped in-game UI tiles, and all {m['n_achs']} Steam achievement icons are © {escape(data['developer'])} and used under editorial fair-use reference to illustrate mechanics, bosses, and unlock conditions. The section navigation emblem is an original geometric SVG mark created for Megabonk.org. No CC-BY-NC third-party artwork or generative AI imagery is used.</p>
      <h2>Coverage &amp; Corrections</h2>
      <p>This hub covers {m['n_chars']} playable chimeras (including dedicated Perry and Wally build guides), {m['n_bosses']} boss and miniboss encounters plus the secret 4th portal ending, {m['n_upgrades']} Ichor/Rocket/Level-Up entries, {m['n_mech']} verified Patch {escape(data['version'])} systems, {m['n_achs']} Steam achievements, and {data['coop_max_players']}-player co-op &amp; platform details. To report a post-1.0 balance change or correction, use our <a href="{BASE}contact/">Match Shot Chimera Contact page</a>.</p>
    </div>
"""
    outputs[f"{GAME}/about/index.html"] = shell_page(
        rel_path=f"{GAME}/about/index.html",
        title="About the Match Shot Chimera Guide — Megabonk.org",
        desc=f"Editorial scope, Patch {data['version']} data methodology, and asset attribution for the unofficial Match Shot Chimera wiki on Megabonk.org.",
        canonical=f"{SITE}{BASE}about/",
        body_format="other",
        main_html=about_main,
        data=data,
        og_image=f"/assets/{GAME}/promo/hero-arena-800.webp",
        is_plain=True,
        include_ad=False,
    )
    faqs_by_rel[f"{GAME}/about/index.html"] = []

    contact_main = f"""
    <h1>Contact the Match Shot Chimera Guide Team</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span></p>
    <div class="comic-panel prose-block">
      <h2>Editorial Corrections &amp; Patch Updates</h2>
      <p>Spotted a balance adjustment after Patch {escape(data['version'])}, an updated Ichor price, or a newly added Boss Rush mode? Email our editorial inbox at <a href="mailto:{escape(email)}">{escape(email)}</a> with the page URL and exact patch version.</p>
      <h2>Official Game Support &amp; Bug Reports</h2>
      <p>Megabonk.org is an unofficial guide site and cannot fix crashes, Steam achievements, or purchases. For official game bug reports or feedback, reach developer {escape(data['developer_person'])} directly through the <a href="{escape(data['steam_url'])}" target="_blank" rel="noopener noreferrer">Match Shot Chimera Steam Community Hub</a>.</p>
      <h2>Privacy &amp; Site Policies</h2>
      <p>Details about local in-browser filters, shareable URL planners, advertising on ordinary guide pages, and site-wide services are published on the <a href="/privacy-policy#{GAME}">Megabonk.org Privacy Policy</a>.</p>
    </div>
"""
    outputs[f"{GAME}/contact/index.html"] = shell_page(
        rel_path=f"{GAME}/contact/index.html",
        title="Contact Match Shot Chimera Guide — Megabonk.org",
        desc=f"Report Patch {data['version']} balance updates, Ichor price changes, or guide corrections for the Match Shot Chimera section on Megabonk.org.",
        canonical=f"{SITE}{BASE}contact/",
        body_format="other",
        main_html=contact_main,
        data=data,
        og_image=f"/assets/{GAME}/promo/hero-arena-800.webp",
        is_plain=True,
        include_ad=False,
    )
    faqs_by_rel[f"{GAME}/contact/index.html"] = []

    # ------------------------------------------------------------------
    # 9. SCOPED 404 PAGE (noindex, follow; clean /404 canonical; 0 ads)
    # ------------------------------------------------------------------
    p404_main = f"""
    <div class="comic-panel prose-block">
      <h1>Page Not Found in Match Shot Chimera Guide</h1>
      <p>The guide URL you requested does not exist in this Patch {escape(data['version'])} section. Jump back to one of the active Match Shot Chimera pages below:</p>
      <h2>Active Match Shot Chimera Guides</h2>
      <ul class="step-list">
        <li><a href="{BASE}">Match Shot Chimera Guide &amp; Wiki Home</a></li>
        <li><a href="{BASE}beginners-guide/">Beginner Guide &amp; Survival Tips</a></li>
        <li><a href="{BASE}characters/">Characters &amp; Builds ({m['n_chars']} Playable)</a></li>
        <li><a href="{BASE}perry-build/">Perry {m['perry_hp']}-HP Build &amp; Reflector Guide</a></li>
        <li><a href="{BASE}wally-build/">Wally Shield Wall &amp; High-Speed Build</a></li>
        <li><a href="{BASE}bosses/">All {m['n_bosses']} Bosses &amp; Secret 4th Portal</a></li>
        <li><a href="{BASE}final-boss-portal-ending/">Secret 4th Final Boss Portal &amp; 1.0 Ending</a></li>
        <li><a href="{BASE}ichor-shop-and-upgrades/">Ichor Shop &amp; Rocket Upgrades ({m['n_upgrades']})</a></li>
        <li><a href="{BASE}speed-score-10k-guide/">Speed Multipliers, 10k Score &amp; 1.0 Mechanics</a></li>
        <li><a href="{BASE}achievements/">All {m['n_achs']} Steam Achievements Tracker</a></li>
        <li><a href="{BASE}coop-controls-and-platforms/">Co-op ({data['coop_max_players']}P), Controls &amp; Platforms</a></li>
      </ul>
    </div>
"""
    outputs[f"{GAME}/404.html"] = shell_page(
        rel_path=f"{GAME}/404.html",
        title="Page Not Found — Match Shot Chimera Guide",
        desc=f"Requested page was not found in the Match Shot Chimera Patch {data['version']} guide section on Megabonk.org.",
        canonical=f"{SITE}{BASE}404",
        body_format="other",
        main_html=p404_main,
        data=data,
        og_image=f"/assets/{GAME}/promo/hero-arena-800.webp",
        is_plain=True,
        is_404=True,
        include_ad=False,
    )
    faqs_by_rel[f"{GAME}/404.html"] = []

    return outputs, faqs_by_rel, m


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
        f"{GAME}/beginners-guide/index.html",
        f"{GAME}/characters/index.html",
        f"{GAME}/perry-build/index.html",
        f"{GAME}/wally-build/index.html",
        f"{GAME}/bosses/index.html",
        f"{GAME}/final-boss-portal-ending/index.html",
        f"{GAME}/ichor-shop-and-upgrades/index.html",
        f"{GAME}/speed-score-10k-guide/index.html",
        f"{GAME}/achievements/index.html",
        f"{GAME}/coop-controls-and-platforms/index.html",
    ]
    tool_pages = [
        f"{GAME}/characters/index.html",
        f"{GAME}/bosses/index.html",
        f"{GAME}/ichor-shop-and-upgrades/index.html",
        f"{GAME}/speed-score-10k-guide/index.html",
        f"{GAME}/achievements/index.html",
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
        "authorization": (
            f"{BUILD_DATE} MSC-BUQUAN local read-only database filters, URL-shareable Run/Ichor/Speed planners, "
            "and 29-achievement checklist for Match Shot Chimera; zero network or storage."
        ),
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
        obj["change_reference"] = (
            f"{BUILD_DATE} MSC-BUQUAN: expand Match Shot Chimera GAME_HUB to 11 ordinary NitroPay Site 2373 pages "
            "+ 5 local tools.js pages (About/Contact/404 0 ads)."
        )
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Match Shot Chimera tools and local filters</h2>'
        '<p>Updated 30 Dec 2026. The Match Shot Chimera boss, upgrade, and achievement filters, plus the Run &amp; Challenge Planner, Ichor Priority Planner, Speed &amp; 10k Planner, and 29-Achievement Progress Checklist run locally in your browser in memory only with zero tool network requests, cookies, or browser storage. '
        'Free-text table search stays strictly in memory and is not written to the page URL. Optional controlled selection parameters (?char=, ?diff=, ?speed=, ?goal=, ?preset=, ?ichor=, ?done=, ?boss=, ?level=, ?source=, ?cat=, ?sub=, ?sort=, ?item=, or ?ach=) pre-select or share local views without connecting to Steam or Floating Island Games accounts; note that opening a shared URL with query parameters may still be recorded as a standard pageview URL by Megabonk.org\'s site-wide Google Analytics 4 and Umami analytics described above. '
        'Ordinary Match Shot Chimera guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373), Google Analytics 4, and Umami analytics services; section About, Contact, and 404 pages carry no advertising. '
        'External links to store.steampowered.com, steamcommunity.com, tyrus.itch.io, and floatingislandgames.com open third-party sites governed by their own policies.</p>'
    )
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update Match Shot Chimera block in privacy-policy.html")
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
        f"{SITE}{BASE}beginners-guide/",
        f"{SITE}{BASE}characters/",
        f"{SITE}{BASE}perry-build/",
        f"{SITE}{BASE}wally-build/",
        f"{SITE}{BASE}bosses/",
        f"{SITE}{BASE}final-boss-portal-ending/",
        f"{SITE}{BASE}ichor-shop-and-upgrades/",
        f"{SITE}{BASE}speed-score-10k-guide/",
        f"{SITE}{BASE}achievements/",
        f"{SITE}{BASE}coop-controls-and-platforms/",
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
        "name": "Match Shot Chimera",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Match Shot Chimera Maw Maw factory boss battle with exploding yellow and blue match-3 blocks",
        "summary": discovery_summary(data, m),
        "credit": "Official gameplay imagery © Floating Island Games.",
        "action": "Bosses & builds",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["steam_url"],
        "host": "Floating Island Games · Steam",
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
            f"{GAME}/beginners-guide/index.html",
            f"{GAME}/characters/index.html",
            f"{GAME}/perry-build/index.html",
            f"{GAME}/wally-build/index.html",
            f"{GAME}/bosses/index.html",
            f"{GAME}/final-boss-portal-ending/index.html",
            f"{GAME}/ichor-shop-and-upgrades/index.html",
            f"{GAME}/speed-score-10k-guide/index.html",
            f"{GAME}/achievements/index.html",
            f"{GAME}/coop-controls-and-platforms/index.html",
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_match_shot_chimera.py ({BUILD_DATE})."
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

    # 2. Pre-sync shared metadata & integrations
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

    # 6. Final game_seo FAQPage JSON-LD sync & trailing-whitespace cleanup
    sync_game_seo(faqs, apply_edit=True)
    for rel in outputs:
        fp = ROOT / rel
        cleaned = clean_html(fp.read_text(encoding="utf-8"))
        write_html(fp, cleaned, encoding="utf-8")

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

    # 1. Baseline JSON-LD & in-page #fragment integrity
    must(len(outputs) == 14, f"expected 14 rendered pages, got {len(outputs)}")
    for rel, html_s in outputs.items():
        for jm in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html_s, re.S):
            parsed = json.loads(jm.group(1))
            must("@context" in parsed, f"invalid JSON-LD in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")

    # 2. In-memory minus-1 mutation across characters, bosses, upgrades, achievements, fixes, mechanics
    mut = copy.deepcopy(data)
    mut["characters"] = [c for c in mut["characters"] if c["slug"] != "wally"]
    mut["bosses"] = [b for b in mut["bosses"] if b["slug"] != "sunbeam"]
    mut["upgrades"] = [u for u in mut["upgrades"] if u["slug"] != "boosters"]
    mut["achievements"] = mut["achievements"][:-1]
    mut["fixed_issues"] = mut["fixed_issues"][:-1]
    mut["patch_1_0_mechanics"] = mut["patch_1_0_mechanics"][:-1]
    mut_out, _, m1 = render_all(mut, email)

    must(m1["n_bosses"] == m0["n_bosses"] - 1, "boss count mutation setup")
    must(f"{m1['n_chars']} characters" in get_meta(mut_out[f"{GAME}/index.html"]), "hub meta hardcoded char count")
    must(f"{m1['n_achs']} achievements" in get_meta(mut_out[f"{GAME}/index.html"]), "hub meta hardcoded ach count")
    must(f"Showing {m1['n_bosses']} of {m1['n_bosses']} boss encounters" in get_block(mut_out[f"{GAME}/bosses/index.html"], r'data-role="status"[^>]*>.*?</p>', "boss status"), "boss status hardcoded")
    must(f"All ({m1['n_bosses']})" in mut_out[f"{GAME}/bosses/index.html"], "boss chip hardcoded")
    must(f"Showing {m1['n_upgrades']} of {m1['n_upgrades']} upgrades" in get_block(mut_out[f"{GAME}/ichor-shop-and-upgrades/index.html"], r'data-role="status"[^>]*>.*?</p>', "upg status"), "upgrade status hardcoded")
    must(f"Showing {m1['n_achs']} of {m1['n_achs']} achievements" in get_block(mut_out[f"{GAME}/achievements/index.html"], r'data-role="status"[^>]*>.*?</p>', "ach status"), "ach status hardcoded")
    must(f"All {m1['n_achs']} Steam Achievements" in mut_out[f"{GAME}/404.html"], "404 hardcoded ach count")
    must(f"{m1['n_mech']} Verified Systems" in mut_out[f"{GAME}/speed-score-10k-guide/index.html"], "speed guide hardcoded mechanics count")
    must(f"{m1['n_bosses']} bosses" in discovery_summary(mut, m1), "discovery summary hardcoded boss count")

    # 3. Verify post-register_page.apply_page footer/crumbs + 404 shell sync under mutation
    import register_page
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], mut_manifest, "")
    reg_b = register_page.apply_page(mut_out[f"{GAME}/bosses/index.html"], mut_manifest, "bosses")
    reg_p = register_page.apply_page(mut_out[f"{GAME}/perry-build/index.html"], mut_manifest, "perry-build")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must(f"All {m1['n_bosses']} Bosses &amp; Secret Portal" in reg_b, "post-register footer boss count failed")
    must(f"All {m1['n_achs']} Steam Achievements" in reg_404, "404 inherited footer ach count failed")
    must("Final Boss Portal &amp; 1.0 Ending" in reg_p, "perry-build footer missing new deep-dive link")
    must('aria-current="page"' not in reg_404, "404 nav leaked aria-current=page")

    # 4. Field-value mutation checks (price_usd, Perry HP, Rocket Half Heart coin, EA Ichor preview cost)
    mut_f = copy.deepcopy(data)
    mut_f["price_usd"] = "$5.49"
    for c in mut_f["characters"]:
        if c["slug"] == "perry":
            c["base_hp"] = 4
    mut_f["rocket_half_heart_coin"] = 275
    mut_f["ichor_preview_costs"]["grow_heart_r1"] = 135
    mf_out, _, _ = render_all(mut_f, email)
    for rel, html_s in mf_out.items():
        no_alt = re.sub(r'\balt="[^"]*"', "", html_s)
        must("$4.99" not in no_alt, f"hardcoded $4.99 leaked in {rel}")
        must("200-coin" not in no_alt and "200+ coins" not in no_alt, f"hardcoded 200-coin leaked in {rel}")
    must(not re.search(r"\b200\b", re.sub(r'\balt="[^"]*"', "", mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"])), "hardcoded 200 leaked on economy page")
    must("4 HP" in mf_out[f"{GAME}/characters/index.html"] and "2 HP" not in mf_out[f"{GAME}/characters/index.html"] and "2 base HP" not in mf_out[f"{GAME}/characters/index.html"], "hardcoded Perry 2 HP leaked on characters page")
    must("4-HP" in mf_out[f"{GAME}/perry-build/index.html"] and "2-HP" not in mf_out[f"{GAME}/perry-build/index.html"] and "2 base HP" not in mf_out[f"{GAME}/perry-build/index.html"], "hardcoded Perry 2 HP leaked on perry-build page")
    must("$5.49 USD" in mf_out[f"{GAME}/coop-controls-and-platforms/index.html"], "mutated price_usd missing on platforms page")
    must("275-coin" in mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"] and "275+ coins" in mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"], "mutated Half Heart coin missing on economy page")
    must("275-coin" in mf_out[f"{GAME}/index.html"], "mutated Half Heart coin missing in hub FAQ")
    must("135 Ichor" in mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"], "mutated Ichor preview cost missing on economy page")
    must("135 Ichor" in mf_out[f"{GAME}/perry-build/index.html"], "mutated Ichor preview cost missing on perry-build page")
    must("275-coin" in mf_out[f"{GAME}/beginners-guide/index.html"], "mutated Half Heart coin missing on beginner page")
    must("275/400-coin" in mf_out[f"{GAME}/speed-score-10k-guide/index.html"], "mutated Half Heart coin missing on speed-score-10k-guide page")

    print("SELF-TEST PASS: dynamic counts (incl. minus-1 + field mutations + post-register footer/crumbs/404 across 14 pages), JSON-LD, and fragment integrity verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
