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
BUILD_DATE = "2026-12-24"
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
    ic = data["ichor_preview_costs"]
    return {
        "n_chars": len(chars),
        "n_bosses": len(bosses),
        "n_stage_bosses": len(stage_bosses),
        "n_minibosses": len(minibosses),
        "n_upgrades": len(upgrades),
        "n_ichor_upgs": len(ichor_upgs),
        "n_rocket_upgs": len(rocket_upgs),
        "n_levelup_upgs": len(levelup_upgs),
        "n_achs": len(achs),
        "n_diffs": len(data["difficulties"]),
        "n_speeds": len([s for s in data["speeds"] if s["score_bonus"]]),
        "n_platforms": len(data["platforms"]),
        "n_fixes": len(data["fixed_issues"]),
        "perry_hp": perry["base_hp"],
        "half_heart_coin": data["rocket_half_heart_coin"],
        "full_heart_coin": data["rocket_full_heart_coin"],
        "ichor_mh_r1": ic["match_heal_r1"],
        "ichor_gh_r1": ic["grow_heart_r1"],
        "ichor_da_r2": ic["deadly_ammo_r2"],
        "ichor_da_r3": ic["deadly_ammo_r3"],
        "ichor_mh_r2": ic["match_heal_r2"],
        "char_names": ", ".join(c["name"] for c in chars),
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
                f"Published Match Shot Chimera Patch {data['version']} hub with all {m['n_chars']} characters, "
                f"{m['n_stage_bosses']} stage/secret bosses + {m['n_minibosses']} minibosses, "
                f"{m['n_upgrades']} upgrade entries, and {m['n_achs']} Steam achievements."
            ),
            "href": BASE,
        },
        {
            "date": data["release_date"],
            "text": (
                f"Patch {data['version']} full release live on Steam ({data['price_usd']}): added {m['n_achs']} Steam Achievements, "
                f"control remapping UI, Perry base HP set to {m['perry_hp']}, and Final Boss HP rebalance."
            ),
            "href": f"{BASE}characters/",
        },
        {
            "date": "2026-10-30",
            "text": (
                f"Beta 0.10–0.11 overhaul: added unlockable 4th Final Boss portal, {data['match_burst_count']} Match Burst weapons "
                f"(x{data['match_burst_levels']} power levels), Formation Bonus, and pre-game speed multipliers."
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


def shot_figure(rel_path: str, alt: str, eager: bool = False) -> str:
    w, h = image_dims(rel_path)
    loading = "" if eager else ' loading="lazy"'
    return (
        f'<figure class="game-shot">'
        f'<img src="{escape(rel_path)}" alt="{escape(alt)}" width="{w}" height="{h}"{loading}>'
        f"</figure>"
    )


def faq_block(faqs: list, heading: str = "Frequently Asked Questions") -> str:
    items = []
    for q, a, link_info in faqs:
        link_html = ""
        if link_info:
            l_href, l_label = link_info
            link_html = f'<div class="faq-link-row"><a href="{escape(l_href)}">{escape(l_label)}</a></div>'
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
                    "label": "Core Guides",
                    "sections": [],
                    "links": [
                        {"label": "Beginner Guide & Survival Tips", "href": f"{BASE}beginners-guide/"},
                        {"label": f"Characters & Builds ({m['n_chars']} Roster)", "href": f"{BASE}characters/"},
                        {"label": f"Co-op ({data['coop_max_players']}P), Controls & Demo", "href": f"{BASE}coop-controls-and-platforms/"},
                    ],
                },
                {
                    "label": "Databases",
                    "sections": [],
                    "links": [
                        {"label": f"All {m['n_bosses']} Bosses & Secret Portal", "href": f"{BASE}bosses/"},
                        {"label": f"Ichor Shop & Rocket Upgrades ({m['n_upgrades']})", "href": f"{BASE}ichor-shop-and-upgrades/"},
                        {"label": f"All {m['n_achs']} Steam Achievements", "href": f"{BASE}achievements/"},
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
                "related": ["characters", "ichor-shop-and-upgrades", "bosses", "coop-controls-and-platforms"],
            },
            {
                "slug": "characters",
                "title": f"Characters & Builds ({m['n_chars']} Playable)",
                "section": "characters",
                "footer": True,
                "updated": data["updated"],
                "related": ["ichor-shop-and-upgrades", "bosses", "achievements", "beginners-guide"],
            },
            {
                "slug": "bosses",
                "title": f"All {m['n_bosses']} Bosses & Secret Portal",
                "section": "bosses",
                "footer": True,
                "updated": data["updated"],
                "related": ["characters", "ichor-shop-and-upgrades", "achievements", "beginners-guide"],
            },
            {
                "slug": "ichor-shop-and-upgrades",
                "title": f"Ichor Shop & Rocket Upgrades ({m['n_upgrades']})",
                "section": "economy",
                "footer": True,
                "updated": data["updated"],
                "related": ["beginners-guide", "characters", "bosses", "achievements"],
            },
            {
                "slug": "achievements",
                "title": f"All {m['n_achs']} Steam Achievements",
                "section": "achievements",
                "footer": True,
                "updated": data["updated"],
                "related": ["bosses", "characters", "ichor-shop-and-upgrades", "coop-controls-and-platforms"],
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
        roster_cards.append(
            f'<a class="msc-roster-card" href="{BASE}characters/?char={escape(ch["slug"])}#char-{escape(ch["slug"])}">'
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
            f"Learn the pupil weak point, block matching loop, Upgrade Rocket timing, and first {m['half_heart_coin']}-coin shop tips.",
            f"Start here · 6-step run loop",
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
            f"Compare Jeremy (3 HP), Wally (3 HP), and Patch {data['version']} Perry ({m['perry_hp']} HP) with the Run & Challenge Planner.",
            f"Build Planner · {m['n_chars']} chimeras",
            "/assets/match-shot-chimera/icons/ach-winAs3.webp",
            False,
        ),
        (
            "ichor-shop-and-upgrades/",
            f"Ichor Shop & Rocket Upgrades ({m['n_upgrades']})",
            f"Solve early coin shortages with Formation Bonus, Scouts, {data['match_burst_count']} Match Burst weapons, and exact Ichor prices.",
            f"Economy · {m['n_ichor_upgs']} Ichor + {m['n_rocket_upgs']} Rocket",
            "/assets/match-shot-chimera/icons/ichor-deadly-ammo.webp",
            False,
        ),
        (
            "achievements/",
            f"All {m['n_achs']} Steam Achievements",
            f"Searchable {m['n_achs']}-achievement tracker with {data['updated']} Steam global unlock snapshots across {m['n_diffs']} difficulties and {m['n_speeds']} speed tiers.",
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

    stage_bosses = [b for b in data["bosses"] if b["kind"] != "Miniboss"]
    boss_chips = []
    for b in stage_bosses:
        pct_label = f"{b['global_unlock_pct']:.1f}% Steam clear" if b["global_unlock_pct"] is not None else "Miniboss"
        boss_chips.append(
            f'<a class="msc-boss-chip" href="{BASE}bosses/?boss={escape(b["slug"])}#boss-{escape(b["slug"])}">'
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
            f"Jeremy (3 HP) charges Focus Fire (2x fire rate, 0.5x spread), Wally (3 HP) charges a shield bubble that drops a temporary shield wall after breaking, and Perry ({m['perry_hp']} HP in Patch {data['version']}) parries enemy shots when swapping held blocks.",
            (f"{BASE}characters/", "Open the Run & Challenge Planner"),
        ),
        (
            "How do you unlock the secret 4th final boss in Match Shot Chimera?",
            "Defeat King Killion Billions at the end of Level 3 (Space) to open the glowing blue space portal, which leads directly to the unlockable 4th boss encounter (Homeworld achievement).",
            (f"{BASE}bosses/#secret-portal", "Read the 4th Boss portal route"),
        ),
        (
            f"Why can I not afford {m['half_heart_coin']}-coin items at the first Upgrade Rocket shop?",
            f"Early runs without meta-upgrades frequently arrive below the {m['half_heart_coin']}-coin Half Heart threshold. Unlock Formation Bonus and Scouts in the Ichor Shop first so careful aim and mid-run Scout pickups fund Match Burst weapons and heals.",
            (f"{BASE}ichor-shop-and-upgrades/", "Check the Ichor Shop priority order"),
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
          <p class="msc-hero-lead">Complete Patch {escape(data['version'])} reference for {escape(data['developer'])}'s match-3 bullet-hell roguelite: compare all {m['n_chars']} playable chimeras, track every boss and the secret 4th portal, fix early Upgrade Rocket coin shortages, and filter all {m['n_achs']} Steam achievements.</p>
          <div class="msc-hero-cta">
            <a class="btn-primary" href="{BASE}beginners-guide/">Start Beginner Guide</a>
            <a class="btn-secondary" href="{BASE}bosses/">Browse {m['n_bosses']} Bosses</a>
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
        <a href="#guides">All {len(task_cards_spec)} Guides</a>
        <a href="#boss-preview">{m['n_stage_bosses']} Main Bosses</a>
        <a href="#updates">Patch Updates</a>
        <a href="#directory">Topic Index</a>
        <a href="#about-game">Game Facts</a>
        <a href="#faq">{len(hub_faqs)} FAQs</a>
      </div>

      <section id="guides">
        <div class="msc-section-head">
          <h2>Core Guides &amp; Interactive Databases</h2>
          <p>{len(task_cards_spec)} complete Patch {escape(data['version'])} sections · zero filler pages</p>
        </div>
        <div class="msc-entries-board" data-hub-entries>
          {"".join(task_cards_html)}
        </div>
      </section>

      <section id="boss-preview" class="msc-preview-band">
        <h2>Patch {escape(data['version'])} Boss Roster &amp; Steam Clear Rates</h2>
        <p class="msc-preview-sub">Steam global unlock percentage snapshot sampled on {escape(data['updated'])}. Select any boss to jump directly to its filtered grid breakdown and counterplay.</p>
        <div class="msc-boss-preview-grid">{"".join(boss_chips)}</div>
        <div class="msc-preview-actions">
          <a class="btn-secondary" href="{BASE}bosses/?level=Level%201#boss-table">Filter Level 1 Bosses</a>
          <a class="btn-secondary" href="{BASE}achievements/?cat=Bosses#ach-table">Filter All {m['n_stage_bosses']} Boss Achievements</a>
          <a class="btn-primary" href="{BASE}ichor-shop-and-upgrades/?source=Ichor%20Permanent#upgrade-table">View {m['n_ichor_upgs']} Ichor Upgrades</a>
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
              <p>Pupil weak point, match-3 explosions, controls, and demo options.</p>
              <ul>
                <li><a href="{BASE}beginners-guide/">Beginner Guide &amp; Survival Tips</a></li>
                <li><a href="{BASE}coop-controls-and-platforms/">Co-op ({data['coop_max_players']}P), Controls &amp; Demo</a></li>
              </ul>
            </div>
            <div class="msc-group-item">
              <h3>Builds &amp; Economy</h3>
              <p>Character kits, Match Burst weapons, and Ichor spend order.</p>
              <ul>
                <li><a href="{BASE}characters/">Characters &amp; Run Planner ({m['n_chars']})</a></li>
                <li><a href="{BASE}ichor-shop-and-upgrades/">Ichor Shop &amp; Rocket Upgrades ({m['n_upgrades']})</a></li>
              </ul>
            </div>
            <div class="msc-group-item">
              <h3>Encounters &amp; Endgame</h3>
              <p>Stage bosses, armored minibosses, and the post-Level-3 portal.</p>
              <ul>
                <li><a href="{BASE}bosses/">All {m['n_bosses']} Bosses &amp; Secret Portal</a></li>
                <li><a href="{BASE}bosses/#secret-portal">Final Boss Portal Unlock Steps</a></li>
              </ul>
            </div>
            <div class="msc-group-item">
              <h3>100% Completion</h3>
              <p>Every difficulty, speed multiplier, score, and coin unlock.</p>
              <ul>
                <li><a href="{BASE}achievements/">All {m['n_achs']} Steam Achievements Tracker</a></li>
                <li><a href="{BASE}characters/#run-planner">Difficulty &amp; Speed Achievement Planner</a></li>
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
            "Level-ups no longer interrupt active waves. XP levels queue on your HUD and trigger all at once after defeating a miniboss or stage boss when the Upgrade Rocket arrives.",
            None,
        ),
        (
            "What should I spend my first Ichor on?",
            f"Buy Match Heal Rank 1 ({m['ichor_mh_r1']} Ichor in EA preview UI) and Grow Heart Rank 1 ({m['ichor_gh_r1']} Ichor in EA preview UI) for immediate survival, then unlock Formation Bonus and Scouts so you can afford Match Burst weapons in the Upgrade Rocket.",
            (f"{BASE}ichor-shop-and-upgrades/", "See full Ichor Shop priority list"),
        ),
    ]
    beg_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Beginner Guide &amp; Survival Tips</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])}</span></p>

    <div class="answer-box">
      <p><strong>First 30 minutes checklist:</strong> Start with <strong>Jeremy</strong> (3 HP), dodge around your <strong>eye pupil</strong> rather than your outer silhouette, fire matching blocks into enemy grids to burst damage and XP, spend queued level-ups at the post-miniboss <strong>Upgrade Rocket</strong>, and unlock <strong>Formation Bonus</strong> + <strong>Scouts</strong> in the Ichor Shop before chasing higher difficulties.</p>
      <ol class="step-list">
        <li><strong>Track your pupil hitbox:</strong> Only hits to the central eye pupil deal heart damage; ignore grazing bullets touching your outer tentacles.</li>
        <li><strong>Prioritize color matches over raw gunfire:</strong> Matching 3 identical blocks triggers area explosions, pierces armored minibosses like Sunbeam, and drops XP gems.</li>
        <li><strong>Clear screens quickly to accelerate pacing:</strong> Emptying enemy waves spawns the next formation sooner and speeds up dynamic level scroll on Levels 2 and 3.</li>
        <li><strong>Expect queued level-ups at the Upgrade Rocket:</strong> Your HUD tracks unspent level-ups and coins; you cash them all in after each miniboss or stage boss.</li>
        <li><strong>Do not panic if you lack {m['half_heart_coin']} coins on run 1:</strong> Early runs without Formation Bonus often fall short of the {m['half_heart_coin']}-coin Half Heart; bank Ichor after death and unlock economy upgrades first.</li>
        <li><strong>Beat Level 1 once to open alternate bosses:</strong> Clearing Heliclawpter unlocks Carpy Die 'em in Level 1; clearing Level 2 unlocks Maw Maw; beating Level 3 opens the secret 4th boss portal.</li>
      </ol>
    </div>

    <div class="toc-bar" aria-label="On this page">
      <a href="#weak-point">Pupil Hitbox</a>
      <a href="#core-loop">Match-3 Combat Loop</a>
      <a href="#upgrade-rocket">Upgrade Rocket &amp; Coins</a>
      <a href="#early-mistakes">Common Early Mistakes</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="weak-point" class="prose-block">
      <h2>Master Your Pupil Weak Point First</h2>
      <p>Like classic bullet-hell shmups, Match Shot Chimera gives you a tiny center hurtbox—specifically the <strong>pupil</strong> inside your chimera's eye. Alpha 0.9 added an explicit weak-point diagram to the in-game tutorial because new players frequently over-dodge and fly straight into walls or laser lanes trying to protect their outer outline.</p>
      {shot_figure("/assets/match-shot-chimera/frames/weak-point-pupil.webp", "In-game tutorial graphic pointing a magenta line directly to the chimera's central eye pupil labeled WEAK POINT", eager=True)}
      <p>Note one major exception: when playing <a href="{BASE}characters/#char-wally">Wally</a>, holding charge raises a circular shield bubble that is much larger than the standard pupil weak point. Use it intentionally to absorb two hits and drop a protective shield wall instead of grazing stray pellets.</p>
    </section>

    <section id="core-loop" class="prose-block">
      <h2>The Match-3 Shooting &amp; Block-Swap Loop</h2>
      <p>Enemies carry embedded 2x2, 3x1, or 4x3 color grids (red, blue, and yellow) and drop loose colored blocks you can hold and swap. Firing a held color into an open slot beside two matching tiles detonates the cluster for massive burst damage and XP gems—critical for hitting <a href="{BASE}achievements/?ach=playerLevel15#ach-playerLevel15">XP Level 15 (Well Matched)</a>.</p>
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
        <li><strong>Taking Perry before buying Grow Heart:</strong> Patch {escape(data['version'])} set Perry to {m['perry_hp']} base HP. Grab at least one rank of Grow Heart ({m['ichor_gh_r1']} Ichor in EA preview UI) before pushing a full Perry clear.</li>
        <li><strong>Skipping high-speed settings on score runs:</strong> Pre-game speed settings (x1.5 to x3.0) add score bonuses—essential when chasing 5,000 and 10,000 single-run score achievements.</li>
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
    # 3. CHARACTERS & BUILDS + RUN PLANNER (F2 build)
    # ------------------------------------------------------------------
    loadout_parts = [
        ("Jeremy (3 HP)", "Focus Fire 2x rate / 0.5x spread", "/assets/match-shot-chimera/icons/ach-winAsJeremy.webp"),
        ("Wally (3 HP)", "Shield Bubble + wall on break", "/assets/match-shot-chimera/icons/ach-winAsWally.webp"),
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
        char_profiles_html.append(
            f'<article id="char-{escape(ch["slug"])}" class="profile-card">'
            f'<div class="profile-head">{icon_img(ch["icon"], alt="", cls="")}'
            f'<div><h3>{escape(ch["name"])} · {ch["base_hp"]} Base HP</h3>'
            f'<span class="badge badge-blue">{escape(ch["role"])}</span></div></div>'
            f'<p><strong>Active Mechanic:</strong> {escape(ch["skill_exact"])}</p>'
            f'<p><strong>Best For:</strong> {escape(ch["best_for"])}</p>'
            f'<p><strong>Tradeoff:</strong> {escape(ch["tradeoff"])}</p>'
            f'<p><strong>Unlock &amp; Note:</strong> {escape(ch["unlock"])}. {escape(ch["hp_note"])}.</p>'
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
            "Jeremy (3 HP) is the most reliable starter for Difficulty 0 because Focus Fire doubles fire rate and halves spread against stationary boss grids. Once unlocked, Wally (3 HP) is the safest pick for learning dense Level 2–3 bullet patterns.",
            None,
        ),
        (
            "Did Patch 1.0 change Perry's health?",
            f"Yes. The Patch {data['version']} changelog ({data['release_date']}) explicitly lowered Perry to {m['perry_hp']} base HP to balance his swap-parry bullet clearing, making Grow Heart and Match Heal top Ichor priorities for Reflector achievement runs.",
            None,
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
      <p><strong>Recommended Patch {escape(data['version'])} Clear Setup:</strong> Run <strong>Jeremy</strong> (3 HP) for Boss Burst or <strong>Wally</strong> (3 HP) for Bullet Curtain Safety; pair <strong>Formation Bonus + Scouts + Match Heal</strong> in the Ichor Shop with <strong>Match Burst Weapons + Big Shot + Side Assist</strong> during runs. If running <strong>Perry</strong> ({m['perry_hp']} base HP in 1.0), unlock <strong>Grow Heart</strong> first.</p>
      <div class="loadout-grid">
        {loadout_chips}
      </div>
    </div>

    <div class="toc-bar" aria-label="On this page">
      <a href="#run-planner">Run &amp; Challenge Planner</a>
      <a href="#roster">All {m['n_chars']} Characters</a>
      <a href="#stage-plan">Stage-by-Stage Build Order</a>
      <a href="#alternatives">Substitutions &amp; Mistakes</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="run-planner" class="tool-box" data-msc-planner>
      <h2 style="margin-top:0;">Run &amp; Achievement Challenge Planner</h2>
      <p>Combine any playable chimera, difficulty ({m['n_diffs']} tiers), and pre-game speed multiplier to preview base HP warnings, recommended Ichor setup, and every Steam achievement unlocked by clearing that exact run.</p>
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
        <li><strong>Level 3 (Space) &amp; Secret Portal:</strong> Use coin Scouts to upgrade your active Match Burst toward level 3 before facing <a href="{BASE}bosses/?boss=king-killion-billions#boss-king-killion-billions">King Killion Billions</a>. If entering the post-Level-3 portal for the Final Boss, keep at least 3 hearts or a Revive charge ready.</li>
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
            <tr><td>Dense Level 2–3 bullet curtains on Jeremy</td><td>Switch to <strong>Wally</strong> + <strong>Match Heal</strong></td><td>Lower focused single-target DPS in exchange for on-demand shield walls.</td></tr>
            <tr><td>Dying early on Patch {escape(data['version'])} Perry ({m['perry_hp']} HP)</td><td>Unlock <strong>Grow Heart</strong> + <strong>Revive</strong> before Perry runs</td><td>Delays Deadly Ammunition damage ranks by 2–3 farming runs.</td></tr>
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
            f'{frame_html}'
            f"</article>"
        )

    boss_faqs = [
        (
            "How do you reach the secret 4th boss in Match Shot Chimera?",
            "Defeat King Killion Billions at the end of Level 3 (Space). A glowing blue beam and space portal appear right after the fight—fly into the portal to challenge the unlockable 4th Final Boss (Homeworld achievement).",
            None,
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
        <li><strong>Enter the post-Level-3 portal:</strong> After King Killion Billions falls, ride the glowing blue beam into the upper portal to trigger the 4th boss fight. Patch {escape(data['version'])} reduced this boss's HP and adjusted its bullet patterns compared to Beta 0.10.</li>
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
    # 5. ICHOR SHOP & UPGRADE ROCKET ECONOMY (F4 database)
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

    econ_faqs = [
        (
            f"Why are Upgrade Rocket items {m['half_heart_coin']}+ coins when I only have 140 coins?",
            f"Without permanent economy upgrades, reaching the first Upgrade Rocket below the {m['half_heart_coin']}-coin Half Heart price is normal. Unlock Formation Bonus (Beta 0.10) and Scouts (Alpha 0.9) in the Ichor Shop to generate steady coin surplus.",
            None,
        ),
        (
            "How many Match Burst weapons exist in the Upgrade Rocket shop?",
            f"Patch {data['version']} includes {data['match_burst_count']} distinct Match Burst weapons, each upgradable through {data['match_burst_levels']} power levels inside the Upgrade Rocket shop.",
            None,
        ),
        (
            "How do I unlock the Big Gains and Big Ticket Item achievements?",
            f"Big Gains requires buying 10 total upgrades in the Ichor Shop (start with lower-cost Rank 1 buys such as Match Heal at {m['ichor_mh_r1']} Ichor and Grow Heart at {m['ichor_gh_r1']} Ichor in the EA preview UI). Big Ticket Item requires spending 1,000 coins on a single item in a run—stack Formation Bonus and coin Scouts.",
            (f"{BASE}achievements/?cat=Score%20%26%20Economy#ach-table", "Filter all Score & Economy achievements"),
        ),
    ]

    econ_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Ichor Shop &amp; Rocket Upgrades Guide</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_upgrades']} Upgrade Entries</span></p>

    <div class="answer-box">
      <p>Short on coins at the first Upgrade Rocket? Buy <strong>Match Heal Rank 1</strong> ({m['ichor_mh_r1']} Ichor in EA preview UI), <strong>Grow Heart Rank 1</strong> ({m['ichor_gh_r1']} Ichor in EA preview UI), <strong>Formation Bonus</strong>, and <strong>Scouts</strong> in the Ichor Shop first—then spend in-run coins on the <strong>{data['match_burst_count']} Match Burst weapons</strong> instead of {m['half_heart_coin']}-coin half hearts.</p>
    </div>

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
        <li><strong>Grow Heart Rank 1 ({m['ichor_gh_r1']} Ichor in EA preview UI):</strong> Adds +1 permanent heart—mandatory before pushing <a href="{BASE}characters/#char-perry">Perry</a> ({m['perry_hp']} base HP in Patch {escape(data['version'])}).</li>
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
    # 6. ALL 29 STEAM ACHIEVEMENTS (F4 database)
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
            None,
        ),
        (
            "Which boss achievement is currently the rarest?",
            f"As of {data['updated']}, Factory Defect (Maw Maw) and Homeworld (Final Boss) both sit at 0.0% global Steam completion, while Crab Down (Heliclawpter) leads at 15.5%.",
            (f"{BASE}bosses/", "Open the full Bosses & Portal guide"),
        ),
    ]

    ach_main = f"""
    <nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
    <h1>Match Shot Chimera Achievements: All {m['n_achs']} Steam Unlocks</h1>
    <p class="byline"><span>Megabonk.org · Updated {escape(data['updated'])}</span><span class="patch-pill">Patch {escape(data['version'])} · {m['n_achs']} Achievements (0 Hidden)</span></p>

    <div class="answer-box">
      <p>Steam Patch {escape(data['version'])} includes <strong>{m['n_achs']} visible achievements</strong> (0 hidden): {cat_counts.get('Bosses', 0)} Boss clears, {cat_counts.get('Difficulty', 0)} Difficulty clears, {cat_counts.get('Speed', 0)} Speed clears, {cat_counts.get('Score & Economy', 0)} Score &amp; Economy goals, and {cat_counts.get('Characters & Runs', 0)} Character &amp; Run milestones. Global unlock rates below reflect Steam API snapshot data sampled on {escape(data['updated'])}.</p>
    </div>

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
      <p class="status-line" data-role="status" aria-live="polite">Showing {m['n_achs']} of {m['n_achs']} achievements.</p>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Achievement</th>
              <th>Official Steam Requirement</th>
              <th>Global % ({escape(data['updated'])})</th>
              <th>Fastest Unlock Tip</th>
            </tr>
          </thead>
          <tbody>
            {"".join(ach_rows)}
            <tr data-empty-row hidden><td colspan="4">No achievements match your filter. Click Reset Filters to restore all {m['n_achs']} unlocks.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="stacking-route" class="prose-block">
      <h2>Fastest 100% Stacking Roadmap</h2>
      <ol class="step-list">
        <li><strong>Phase 1 (Ichor &amp; Starter Clears):</strong> Clear Difficulty 0 with Jeremy while unlocking <strong>Crab Down</strong>, <strong>Dead Guy</strong>, <strong>Dethroned</strong>, <strong>Getting Started (1k)</strong>, and <strong>Big Gains (10 Ichor upgrades)</strong>.</li>
        <li><strong>Phase 2 (Alternate Bosses &amp; Roster):</strong> Use Scouts to target <strong>Carpy Died</strong> and <strong>Factory Defect (Maw Maw)</strong> while clearing with Wally and Perry to unlock <strong>The Three</strong>.</li>
        <li><strong>Phase 3 (Speed + Score Stacking):</strong> Leave Difficulty on 0 and climb x1.5 → x2 → x2.5 → x3 speed to combine speed score bonuses with <strong>Arrived (5k)</strong>, <strong>Ascendant (10k)</strong>, and <strong>Homeworld</strong> (4th boss portal).</li>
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
            f"Search and sort all {m['n_achs']} Match Shot Chimera Steam achievements (0 hidden) with {data['updated']} "
            f"global unlock rates and a 100% stacking roadmap."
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
      <a href="#fixes">Fixed Bugs &amp; Ultrawide</a>
      <a href="#faq">FAQ</a>
    </div>

    <section id="coop" class="prose-block">
      <h2>How {data['coop_max_players']}-Player Local Co-op &amp; Remote Play Together Work</h2>
      <p>Added in Alpha 0.9, Local Co-op supports up to <strong>{data['coop_max_players']} players</strong> on one screen—or online via <strong>Steam Remote Play Together</strong> (only the host needs to own the game on Steam).</p>
      <ol class="step-list">
        <li><strong>Carry-your-friends health model:</strong> Player 1 keeps the standard multi-heart life pool, while co-op partners go down into a downed state whenever hit.</li>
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
        <li><strong>Patch {escape(data['version'])} remapping UI:</strong> Full custom keybind remapping and automatic mouse-cursor hiding on run start shipped on {escape(data['release_date'])}.</li>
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
      <p>All character stats, boss rosters, Upgrade Rocket costs, and achievement tables are compiled from official Steam store metadata (AppID {data['steam_appid']}), developer patch notes from Alpha 0.6 through Patch {escape(data['version'])} ({escape(data['release_date'])}), official Steam Global Achievement API data sampled on {escape(data['updated'])}, and the developer's itch.io {escape(data['itch_demo_version'])} page. Where early Ichor prices originate from the developer's EA preview UI, that scope is explicitly noted beside each entry.</p>
      <h2>Visual Assets &amp; Attribution</h2>
      <p>Gameplay screenshots, cropped in-game UI tiles, and all {m['n_achs']} Steam achievement icons are © {escape(data['developer'])} and used under editorial fair-use reference to illustrate mechanics, bosses, and unlock conditions. The section navigation emblem is an original geometric SVG mark created for Megabonk.org. No CC-BY-NC third-party artwork or generative AI imagery is used.</p>
      <h2>Coverage &amp; Corrections</h2>
      <p>This hub covers {m['n_chars']} playable chimeras, {m['n_bosses']} boss and miniboss encounters, {m['n_upgrades']} Ichor/Rocket/Level-Up entries, {m['n_achs']} Steam achievements, and {data['coop_max_players']}-player co-op &amp; platform details. To report a post-1.0 balance change or correction, use our <a href="{BASE}contact/">Match Shot Chimera Contact page</a>.</p>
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
      <p>Details about local in-browser filters, advertising on ordinary guide pages, and site-wide services are published on the <a href="/privacy-policy#{GAME}">Megabonk.org Privacy Policy</a>.</p>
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
        <li><a href="{BASE}bosses/">All {m['n_bosses']} Bosses &amp; Secret 4th Portal</a></li>
        <li><a href="{BASE}ichor-shop-and-upgrades/">Ichor Shop &amp; Rocket Upgrades ({m['n_upgrades']})</a></li>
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
        f"{GAME}/bosses/index.html",
        f"{GAME}/ichor-shop-and-upgrades/index.html",
        f"{GAME}/achievements/index.html",
        f"{GAME}/coop-controls-and-platforms/index.html",
    ]
    tool_pages = [
        f"{GAME}/characters/index.html",
        f"{GAME}/bosses/index.html",
        f"{GAME}/ichor-shop-and-upgrades/index.html",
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
        "authorization": f"{BUILD_DATE} MSC-EXEC local read-only database filters and Run & Challenge Planner for Match Shot Chimera; zero network or storage.",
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
        obj["change_reference"] = f"{BUILD_DATE} MSC-EXEC: add Match Shot Chimera GAME_HUB (7 ordinary NitroPay Site 2373 + 4 local tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Match Shot Chimera tools and local filters</h2>'
        '<p>Updated 24 Dec 2026. The Match Shot Chimera boss, upgrade, and achievement filters plus the Run &amp; Challenge Planner run locally in your browser in memory only. '
        'Optional URL parameters such as ?char=, ?boss=, ?level=, ?source=, ?cat=, or ?ach= pre-select local rows without storing personal data, writing browser storage, or connecting to Steam or Floating Island Games accounts. '
        'Ordinary Match Shot Chimera guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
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
        f"{SITE}{BASE}bosses/",
        f"{SITE}{BASE}ichor-shop-and-upgrades/",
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
            f"{GAME}/bosses/index.html",
            f"{GAME}/ichor-shop-and-upgrades/index.html",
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

    # 6. Final game_seo FAQPage JSON-LD sync
    sync_game_seo(faqs, apply_edit=True)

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
    for rel, html_s in outputs.items():
        for jm in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html_s, re.S):
            parsed = json.loads(jm.group(1))
            must("@context" in parsed, f"invalid JSON-LD in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")

    # 2. In-memory minus-1 mutation across characters, bosses, upgrades, achievements, fixes
    mut = copy.deepcopy(data)
    mut["characters"] = [c for c in mut["characters"] if c["slug"] != "wally"]
    mut["bosses"] = [b for b in mut["bosses"] if b["slug"] != "sunbeam"]
    mut["upgrades"] = [u for u in mut["upgrades"] if u["slug"] != "boosters"]
    mut["achievements"] = mut["achievements"][:-1]
    mut["fixed_issues"] = mut["fixed_issues"][:-1]
    mut_out, _, m1 = render_all(mut, email)

    must(m1["n_bosses"] == m0["n_bosses"] - 1, "boss count mutation setup")
    must(f"{m1['n_chars']} characters" in get_meta(mut_out[f"{GAME}/index.html"]), "hub meta hardcoded char count")
    must(f"{m1['n_achs']} achievements" in get_meta(mut_out[f"{GAME}/index.html"]), "hub meta hardcoded ach count")
    must(f"Showing {m1['n_bosses']} of {m1['n_bosses']} boss encounters" in get_block(mut_out[f"{GAME}/bosses/index.html"], r'data-role="status"[^>]*>.*?</p>', "boss status"), "boss status hardcoded")
    must(f"All ({m1['n_bosses']})" in mut_out[f"{GAME}/bosses/index.html"], "boss chip hardcoded")
    must(f"Showing {m1['n_upgrades']} of {m1['n_upgrades']} upgrades" in get_block(mut_out[f"{GAME}/ichor-shop-and-upgrades/index.html"], r'data-role="status"[^>]*>.*?</p>', "upg status"), "upgrade status hardcoded")
    must(f"Showing {m1['n_achs']} of {m1['n_achs']} achievements" in get_block(mut_out[f"{GAME}/achievements/index.html"], r'data-role="status"[^>]*>.*?</p>', "ach status"), "ach status hardcoded")
    must(f"All {m1['n_achs']} Steam Achievements" in mut_out[f"{GAME}/404.html"], "404 hardcoded ach count")
    must(f"{m1['n_bosses']} bosses" in discovery_summary(mut, m1), "discovery summary hardcoded boss count")

    # 3. Verify post-register_page.apply_page footer/crumbs + 404 shell sync under mutation
    import register_page
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], mut_manifest, "")
    reg_b = register_page.apply_page(mut_out[f"{GAME}/bosses/index.html"], mut_manifest, "bosses")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must(f"All {m1['n_bosses']} Bosses &amp; Secret Portal" in reg_b, "post-register footer boss count failed")
    must(f"All {m1['n_achs']} Steam Achievements" in reg_404, "404 inherited footer ach count failed")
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
    must("$5.49 USD" in mf_out[f"{GAME}/coop-controls-and-platforms/index.html"], "mutated price_usd missing on platforms page")
    must("275-coin" in mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"] and "275+ coins" in mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"], "mutated Half Heart coin missing on economy page")
    must("275-coin" in mf_out[f"{GAME}/index.html"], "mutated Half Heart coin missing in hub FAQ")
    must("135 Ichor" in mf_out[f"{GAME}/ichor-shop-and-upgrades/index.html"], "mutated Ichor preview cost missing on economy page")
    must("275-coin" in mf_out[f"{GAME}/beginners-guide/index.html"], "mutated Half Heart coin missing on beginner page")

    print("SELF-TEST PASS: dynamic counts (incl. minus-1 + field mutations + post-register footer/crumbs/404), JSON-LD, and fragment integrity verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
