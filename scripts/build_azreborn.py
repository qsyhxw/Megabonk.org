#!/usr/bin/env python3
"""Build the Azeroth Survivors Reborn (AzReborn) GAME_HUB on Megabonk.org.

Single source of truth:
- Game data: data/azreborn-data.json (derived from official azreborn.com/data/v1/ v0.8.30 + 200-run Mythic snapshot)
- Page manifest: data/azreborn-pages.json (synced via scripts/register_page.py)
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
GAME = "azreborn"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-29"
DISPLAY_DATE = "29 Dec 2026"
LEADERBOARD_DATE = "25 Dec 2026"
INITIAL_BUILD_DATE = "2026-12-25"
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
    classes = data["classes"]
    starter = [c for c in classes if c["open"]]
    unlockable = [c for c in classes if not c["open"]]
    playable_zones = data["playable_zones"]
    legends = data["legends"]
    sets = data["set_bonuses"]
    jewelry = data["jewelry"]
    amulets = data["amulets"]
    caps = data["stat_caps"]
    upcoming = data["upcoming_zones"]
    special = data["special_zones"]
    return {
        "n_classes": len(classes),
        "n_starter": len(starter),
        "n_unlockable": len(unlockable),
        "n_spells": sum(int(c["spell_count"]) for c in classes),
        "n_talents": sum(sum(int(t["count"]) for t in c["trees"]) for c in classes),
        "n_legends": len(legends),
        "n_sets": len(sets),
        "n_jewelry": len(jewelry),
        "n_amulets": len(amulets),
        "n_caps": len(caps),
        "n_zones": len(playable_zones),
        "n_bosses": sum(int(z["boss_count"]) for z in playable_zones),
        "n_upcoming": len(upcoming),
        "n_special": len(special),
        "n_lb": int(data["meta"]["leaderboard_sample_size"]),
    }


def icon_img(slug: str, cls: str = "entity-icon", size: int = 28) -> str:
    return (
        f'<img class="{cls}" src="/assets/{GAME}/icons/{escape(slug)}.webp" '
        f'width="{size}" height="{size}" loading="lazy" decoding="async" alt="">'
    )


def frame_fig(rel_path: str, alt_text: str, eager: bool = False) -> str:
    w, h = image_dims(rel_path)
    load = "eager" if eager else "lazy"
    return (
        f'<figure class="game-image">'
        f'<img src="{escape(rel_path)}" width="{w}" height="{h}" '
        f'loading="{load}" decoding="async" alt="{escape(alt_text)}">'
        f"</figure>"
    )


def faq_section(items: list) -> str:
    blocks = []
    for q, a, _link in items:
        blocks.append(
            f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        )
    return (
        '<section id="faq"><h2>Frequently Asked Questions</h2>'
        f'<div class="faq-list">{"".join(blocks)}</div></section>'
    )


def shell_page(
    *,
    title: str,
    description: str,
    canonical: str,
    og_image: str,
    body_format: str,
    body_classes: str,
    main_html: str,
    is_ordinary: bool = True,
    has_tools: bool = False,
    is_hub: bool = False,
    robots: str = "",
) -> str:
    layout_v = asset_hash("assets/guide-article-layout.css")
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={asset_hash(f"assets/{GAME}/hub.css")}">' if is_hub else ""
    tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={asset_hash(f"assets/{GAME}/tools.js")}"></script>' if has_tools else ""
    robots_tag = f'<meta name="robots" content="{escape(robots)}">' if robots else ""
    ad_block = AD if is_ordinary else ""

    head = (
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n"
        f'<meta name="description" content="{escape(description)}">\n'
        f"{robots_tag}\n"
        f'<link rel="canonical" href="{escape(canonical)}">\n'
        f"{ad_block}\n"
        f'<link rel="icon" type="image/svg+xml" href="/assets/{GAME}/mark.svg">\n'
        f'<link rel="apple-touch-icon" href="/assets/azeroth-survivors/apple-touch-icon.png">\n'
        f'<link rel="preload" href="/assets/fonts/cinzel-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">\n'
        f'<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">\n'
        f"{hub_css}\n"
        f"{tools_js}\n"
        '<meta property="og:type" content="article">\n'
        f'<meta property="og:title" content="{escape(title)}">\n'
        f'<meta property="og:description" content="{escape(description)}">\n'
        f'<meta property="og:url" content="{escape(canonical)}">\n'
        f'<meta property="og:image" content="{escape(SITE + og_image)}">\n'
        "</head>\n"
    )
    header = (
        f'<body data-v320="1" data-format="{escape(body_format)}" class="{escape(body_classes)}">\n'
        '<a class="skip" href="#main">Skip to content</a>\n'
        '<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/{GAME}/mark.svg" width="38" height="38" alt="">'
        '<span>AzReborn<small>Azeroth Survivors Reborn Wiki</small></span></a>'
        '<nav class="desktop-nav" aria-label="Main navigation"></nav>'
        '<details class="mobile-nav"><summary>Menu</summary>'
        '<nav class="mobile-links" aria-label="Mobile navigation"></nav></details>'
        "</div></header>\n"
    )
    footer = '<footer class="site-footer" data-reg></footer>\n</body>\n</html>\n'
    return clean_html(head + header + main_html + "\n" + footer)


def render_hub(data: dict, m: dict):
    ver = data["meta"]["version"]
    classes = data["classes"]
    by_mythic = sorted(classes, key=lambda c: (-c["mythic_count"], c["name"]))
    top_bars = []
    max_c = max(c["mythic_count"] for c in by_mythic) or 1
    for c in by_mythic[:6]:
        pct_bar = max(4, round(c["mythic_count"] * 100 / max_c))
        top_bars.append(
            '<div class="azr-bar-row">'
            f'<a class="azr-bar-class" href="{BASE}builds/?class={escape(c["key"])}">'
            f'{icon_img(c["icon"], "entity-icon", 24)}<span>{escape(c["name"])}</span></a>'
            f'<div class="azr-bar-track"><div class="azr-bar-fill" style="width:{pct_bar}%"></div></div>'
            f'<span class="azr-bar-val">{c["mythic_count"]}/{m["n_lb"]} ({c["mythic_pct"]}%)</span>'
            "</div>"
        )

    roster_pills = "".join(
        f'<a class="azr-roster-pill" href="{BASE}builds/?class={escape(c["key"])}">'
        f'{icon_img(c["icon"], "entity-icon", 26)}<span>{escape(c["name"])}</span></a>'
        for c in classes
    )

    hw, hh = image_dims(f"/assets/{GAME}/promo/hero-party-800.webp")

    faqs = [
        (
            "What is AzReborn (Azeroth Survivors Reborn) and how is it different from the original?",
            f"Azeroth Survivors Reborn (azreborn.com) is a standalone free 3.3.5a survivors roguelite with {m['n_classes']} classes, {m['n_zones']} playable campaign zones, Mythic difficulty, and 5-player cross-platform co-op. It is separate from Aethus's 9-class original at wow.aethus.pl and does not share save files.",
            ("Compare Original vs. Reborn in full", "/azeroth-survivors/reborn-vs-original/"),
        ),
        (
            "How do you unlock Monk, Demon Hunter, and Death Knight in AzReborn?",
            "All three hero classes unlock account-wide by clearing each expansion's final zone on any character: beat Kel'Thuzad in Naxxramas for Monk, Illidan Stormrage in Shadowmoon Valley for Demon Hunter, and the Lich King in Icecrown Citadel for Death Knight.",
            ("See full 3-world unlock route", f"{BASE}unlock-classes/"),
        ),
        (
            "Are there active free promo codes for Azeroth Survivors Reborn?",
            "There are no public free promo codes. Patch v0.8.28 added a Redeem Code box in the Account window for Patreon and Buy Me a Coffee supporter gifts that unlock the Game Pass premium track (also unlockable in-game for 500,000 gold), alongside Recruit a Friend referral codes.",
            None,
        ),
        (
            f"Which class is strongest in Patch v{ver} Mythic runs?",
            f"In our {LEADERBOARD_DATE} snapshot of {m['n_lb']} official Mythic Top 50 clears (post-v0.8.25 reset), Warrior ({by_mythic[0]['mythic_count']}/{m['n_lb']}) and Druid ({by_mythic[1]['mythic_count']}/{m['n_lb']}) lead overall clears. Patch v0.8.30 trimmed Warrior Exotic (-7%) and Paladin Elementium/Consecration, restored Druid Mythic Insect Swarm to last until death (10 boss stacks), raised Priest Shadow Weaving to 0.25% max HP, and reworked Shaman Earth Shield into a cheat-death save.",
            ("Open the 12-class Tier List", f"{BASE}tier-list/"),
        ),
        (
            "Can you play Azeroth Survivors Reborn on Android or iPhone?",
            "There is no native Android APK or App Store app. Play directly in Chrome, Edge, or Safari at play.azreborn.com on WebGPU-capable phones; Patch v0.8.29 rebuilt the mobile browser HUD for full-screen landscape play.",
            ("Read platform, safety & mobile guide", f"{BASE}download-mods-and-saves/"),
        ),
        (
            "Are Cataclysm and Pandaria zones playable right now?",
            f"Currently {m['n_zones']} campaign zones across Classic, The Burning Crusade, and Wrath of the Lich King are playable. The {m['n_upcoming']} Cataclysm and Pandaria entries in official data files are marked Coming Soon or locked placeholders in-game.",
            ("Browse all 36 playable zones & 180 bosses", f"{BASE}zones-and-bosses/"),
        ),
    ]

    main_html = f"""<main id="main">
<section class="azr-hero">
  <div class="wrap azr-hero-grid">
    <div>
      <span class="azr-hero-badge">Unofficial Fan Guide &middot; Patch {escape(ver)}</span>
      <h1>Azeroth Survivors Reborn (AzReborn) Guide &amp; Wiki</h1>
      <p class="azr-hero-sub">Complete v{escape(ver)} reference for all {m['n_classes']} classes, {m['n_lb']}-run Mythic leaderboard builds, {m['n_legends']} legendary amulets, {m['n_sets']} set bonuses, and {m['n_zones']} campaign zones.</p>
      <div class="azr-status-line">
        <span><strong>Platforms:</strong> Win / Mac / Linux / WebGPU</span>
        <span><strong>Price:</strong> Free</span>
        <span><strong>Patch:</strong> {escape(ver)}</span>
        <span><strong>Updated:</strong> {DISPLAY_DATE}</span>
      </div>
      <div class="azr-hero-actions">
        <a class="btn-primary-gold" href="{BASE}tier-list/">12-Class Tier List</a>
        <a class="btn-outline-ice" href="{BASE}builds/">All {m['n_classes']} Builds</a>
        <a class="btn-outline-ice" href="{BASE}items-and-sets/">Items &amp; Sets</a>
        <a class="btn-outline-ice" href="https://play.azreborn.com/" target="_blank" rel="noopener noreferrer">Play Official Browser &#8599;</a>
      </div>
    </div>
    <div class="azr-hero-media">
      <img src="/assets/{GAME}/promo/hero-party-800.webp" srcset="/assets/{GAME}/promo/hero-party-800.webp 800w, /assets/{GAME}/promo/hero-party-1280.webp 1280w" sizes="(max-width: 960px) 100vw, 540px" width="{hw}" height="{hh}" loading="eager" alt="Five Azeroth Survivors Reborn heroes in endgame armor sets and wings in the co-op lobby">
      <div class="azr-hero-caption"><span>5-player cross-platform co-op &middot; {m['n_classes']} classes</span><span>Season 3: 25 Jan 2027</span></div>
    </div>
  </div>
</section>

<div class="wrap azr-unlock-strip-wrap">
  <div class="azr-unlock-strip" data-hub-entries aria-label="Unlockable hero classes">
    <a class="azr-unlock-card" href="{BASE}unlock-classes/#monk">
      {icon_img("classicon_monk", "entity-icon-lg", 42)}
      <div><strong>Unlock Monk</strong><span>Beat Kel&#39;Thuzad in Naxxramas (Classic #12)</span></div>
    </a>
    <a class="azr-unlock-card" href="{BASE}unlock-classes/#demonhunter">
      {icon_img("classicon_demonhunter", "entity-icon-lg", 42)}
      <div><strong>Unlock Demon Hunter</strong><span>Beat Illidan in Shadowmoon Valley (TBC #24)</span></div>
    </a>
    <a class="azr-unlock-card" href="{BASE}unlock-classes/#deathknight">
      {icon_img("classicon_deathknight", "entity-icon-lg", 42)}
      <div><strong>Unlock Death Knight</strong><span>Beat the Lich King in Icecrown Citadel (WotLK #36)</span></div>
    </a>
  </div>
</div>

<section class="wrap azr-section" id="guides">
  <div class="azr-section-head">
    <h2>Core Guides &amp; Databases</h2>
    <p>Every guide is built from official v{escape(ver)} JSON files ({m['n_spells']} spells, {m['n_talents']} talents) and our {LEADERBOARD_DATE} 4-zone Mythic leaderboard snapshot (editorial rankings by Megabonk.org).</p>
  </div>
  <div class="azr-board" data-hub-entries>
    <a class="azr-task-card is-wide" href="{BASE}tier-list/">
      <div class="azr-task-top">{icon_img("inv_misc_trophy_argent", "entity-icon-lg", 36)}<h3>12-Class Tier List &amp; Best Class</h3></div>
      <p>S/A/B rankings combining {m['n_lb']} post-reset Mythic leaderboard clears with Patch {escape(ver)} balance changes to Priest, Shaman, Druid, Paladin, and Warrior.</p>
      <span class="azr-task-cta">Filter all {m['n_classes']} classes &rarr;</span>
    </a>
    <a class="azr-task-card is-wide" href="{BASE}builds/">
      <div class="azr-task-top">{icon_img("inv_misc_book_09", "entity-icon-lg", 36)}<h3>Best Builds &amp; 52-Point Cap Checker</h3></div>
      <p>Copyable 6-spell loadouts, talent splits, and legendary amulets for all {m['n_classes']} classes plus an interactive 52-point and {m['n_caps']}-stat cap validator.</p>
      <span class="azr-task-cta">Open build switcher &rarr;</span>
    </a>
    <a class="azr-task-card" href="{BASE}unlock-classes/">
      <div class="azr-task-top">{icon_img("achievement_boss_lichking", "entity-icon-lg", 36)}<h3>Unlock DK, Monk &amp; DH</h3></div>
      <p>Step-by-step 3-expansion unlock chain, exclusive stance/race locks, and Account Level 1&ndash;30 talent order.</p>
      <span class="azr-task-cta">Unlock roadmap &rarr;</span>
    </a>
    <a class="azr-task-card" href="{BASE}items-and-sets/">
      <div class="azr-task-top">{icon_img("inv_chest_plate_26", "entity-icon-lg", 36)}<h3>{m['n_legends']} Legends &amp; {m['n_sets']} Sets</h3></div>
      <p>Filterable database of all {m['n_legends']} legendary amulets, {m['n_sets']} armor set bonuses, {m['n_jewelry']} rings/trinkets, and {m['n_caps']} stat caps.</p>
      <span class="azr-task-cta">Search items &amp; sets &rarr;</span>
    </a>
    <a class="azr-task-card" href="{BASE}zones-and-bosses/">
      <div class="azr-task-top">{icon_img("inv_misc_map_01", "entity-icon-lg", 36)}<h3>{m['n_zones']} Zones &amp; Mythic Tiers</h3></div>
      <p>All {m['n_zones']} playable zones ({m['n_bosses']} bosses with exact HP/damage), Heroic I&ndash;V &amp; Mythic modifiers, and weekly affixes.</p>
      <span class="azr-task-cta">Search {m['n_zones']} zones &rarr;</span>
    </a>
    <a class="azr-task-card" href="{BASE}download-mods-and-saves/">
      <div class="azr-task-top">{icon_img("inv_misc_enggizmos_19", "entity-icon-lg", 36)}<h3>Download, Mods &amp; Saves</h3></div>
      <p>Windows/Mac/Linux/mobile setup, SmartScreen SHA-256 verification, save paths, cheat ban boundaries, and AddOns/Mods.</p>
      <span class="azr-task-cta">Setup &amp; fixes &rarr;</span>
    </a>
  </div>
</section>

<section class="wrap azr-section" id="meta-snapshot">
  <div class="azr-split">
    <div class="azr-panel">
      <h2>Mythic Leaderboard Snapshot ({m['n_lb']} Runs, {LEADERBOARD_DATE})</h2>
      <p>Sampled {LEADERBOARD_DATE} across Top 50 Solo Mythic wins in Elwynn Forest, Naxxramas, Shadowmoon Valley, and Icecrown Citadel (boards reset in v0.8.25 on 20 Dec 2026; static snapshot synthesized by Megabonk.org).</p>
      <div class="azr-bar-list">{"".join(top_bars)}</div>
      <p><a href="{BASE}tier-list/">View full {m['n_classes']}-class breakdown &rarr;</a></p>
    </div>
    <div class="azr-panel">
      <h2>Latest Patch &amp; Season Notes</h2>
      <ul class="azr-update-list">
        <li><span class="azr-update-date">28 Dec 2026 &middot; v0.8.30</span><strong>Sockets, Gems, Relics &amp; Workshop Crafting</strong> added (Blood Forge sockets &amp; free gem swaps; Trophy bosses drop gems; campaign final bosses drop expansion relics); Shaman Earth Shield reworked into a 1-min cheat-death save (30%+ max HP); Priest Shadow Weaving buffed to 0.25% max HP; Druid Mythic Insect Swarm lasts until death again (10 boss stacks); Paladin Consecration -8% &amp; Elementium 6pc 50%/75%; Warrior Exotic -7%; leaving a campaign run early now keeps earned gear; older Windows CPU crash fixed.</li>
        <li><span class="azr-update-date">23 Dec 2026 &middot; v0.8.29</span>Heals cast on cooldown and strike enemies within 12 yd (Priest/Paladin/Shaman); Monk skills buffed 2x&ndash;3x; DH Void Ray &amp; Collapsing Star 2.5x; Survival Hunter Demolitionist buffed to 70%/105%; Mythic damage cut 20% with single-hit cap; mobile browser full-screen UI overhaul.</li>
        <li><span class="azr-update-date">22 Dec 2026 &middot; v0.8.28</span>Blood Forge 5-segment upgrade bar, Season 2 Tier 30 grants all Challenge Mode armor sets, and Account Redeem Code box added for supporter Game Pass gifts.</li>
        <li><span class="azr-update-date">25 Jan 2027</span>Game Pass Season 3 (<strong>Call of the Crusade</strong>) launches at 00:00 UTC.</li>
      </ul>
    </div>
  </div>
</section>

<section class="wrap azr-section" id="all-classes">
  <div class="azr-section-head">
    <h2>Jump Straight to Any Class Build</h2>
    <p>Playing Aethus&#39;s 9-class original instead? <a href="/azeroth-survivors/reborn-vs-original/">Compare Original vs. Reborn &rarr;</a></p>
  </div>
  <div class="azr-roster-grid">{roster_pills}</div>
</section>

<div class="wrap azr-section">
  {faq_section(faqs)}
</div>
</main>"""

    html = shell_page(
        title=f"Azeroth Survivors Reborn (AzReborn) Guide & Wiki (v{ver})",
        description=f"Azeroth Survivors Reborn (AzReborn) v{ver} guide: {m['n_classes']}-class tier list, Mythic builds, DK/Monk/DH unlocks, {m['n_legends']} legends, {m['n_sets']} sets, and {m['n_zones']} zones.",
        canonical=f"{SITE}{BASE}",
        og_image=f"/assets/{GAME}/promo/hero-party-800.webp",
        body_format="hub",
        body_classes="azr-theme azr-hub guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=False,
        is_hub=True,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_tier_list(data: dict, m: dict):
    ver = data["meta"]["version"]
    classes = data["classes"]
    tiers = {"S": [], "A": [], "B": []}
    for c in classes:
        tiers[c["tier"]].append(c)

    tier_rows = []
    for tkey in ("S", "A", "B"):
        chips = "".join(
            f'<a class="tier-chip" href="#class-{escape(c["key"])}">'
            f'{icon_img(c["icon"], "entity-icon", 28)}<span>{escape(c["name"])}</span></a>'
            for c in sorted(tiers[tkey], key=lambda x: (-x["mythic_count"], x["name"]))
        )
        tier_rows.append(
            f'<div class="tier-row"><div class="tier-label t-{tkey.lower()}">{tkey}</div>'
            f'<div class="tier-items">{chips}</div></div>'
        )

    table_rows = []
    for idx, c in enumerate(sorted(classes, key=lambda x: (-x["mythic_count"], x["name"])), 1):
        unlock_tag = "Starter" if c["open"] else "Unlockable"
        t_badge = f'badge-{c["tier"].lower()}'
        dmg_s = f'+{c["damage_pct"]}%' if c["damage_pct"] > 0 else f'{c["damage_pct"]}%'
        tkn_s = f'+{c["taken_pct"]}%' if c["taken_pct"] > 0 else f'{c["taken_pct"]}%'
        fast = c["fastest_sample"]
        fast_txt = f'{fast["time"]} ({fast["zone"]})' if fast else "—"
        table_rows.append(
            f'<tr id="class-{escape(c["key"])}" data-slug="{escape(c["key"])}" data-name="{escape(c["name"])}" '
            f'data-order="{idx}" data-tier="{escape(c["tier"])}" data-access="{unlock_tag.lower()}" '
            f'data-mythic="{c["mythic_count"]}" data-hp="{c["health"]}" data-spells="{c["spell_count"]}">'
            f'<td><span class="entity-cell">{icon_img(c["icon"], "entity-icon", 28)}'
            f'<a href="{BASE}builds/?class={escape(c["key"])}">{escape(c["name"])}</a></span></td>'
            f'<td><span class="badge {t_badge}">{escape(c["tier"])}-Tier</span></td>'
            f'<td>{unlock_tag}</td>'
            f'<td><strong>{c["mythic_count"]}/{m["n_lb"]}</strong> ({c["mythic_pct"]}%)<br><small>ICC: {c["mythic_icc"]} &middot; Fast: {escape(fast_txt)}</small></td>'
            f'<td>{c["health"]} HP &middot; {dmg_s} dmg &middot; {tkn_s} taken</td>'
            f'<td>{c["spell_count"]} ({escape(c["starter_name"])})</td>'
            f'<td>{escape(c["patch_status"])}</td>'
            "</tr>"
        )

    reasons = []
    for tkey, heading in [
        ("S", "S-Tier — Proven Mythic Speedrun & Endgame Carries"),
        ("A", "A-Tier — High-Ceiling Contenders, Safest Starters & Patch Buff Winners"),
        ("B", "B-Tier — Strong Specialists With Higher Gear or Positioning Needs"),
    ]:
        cards = []
        for c in sorted(tiers[tkey], key=lambda x: (-x["mythic_count"], x["name"])):
            cards.append(
                f'<div class="info-card"><h3>{escape(c["name"])} &middot; {escape(c["role"])}</h3>'
                f'<p>{escape(c["why"])}</p>'
                f'<p><strong>Recommended split:</strong> <code>{escape(c["recommended_split"])}</code> &middot; '
                f'<a href="{BASE}builds/?class={escape(c["key"])}">Open {escape(c["name"])} build &rarr;</a></p></div>'
            )
        reasons.append(f'<section id="tier-{tkey.lower()}"><h2>{heading}</h2><div class="card-grid-3">{"".join(cards)}</div></section>')

    faqs = [
        (
            "What is the best starter class in Azeroth Survivors Reborn?",
            "Paladin is the safest starter for clearing Classic through WotLK thanks to 245 base HP, +5% damage, Holy shields, and Consecration. Warrior (230 HP, +6% damage, -6% damage taken) is the fastest starter that scales straight into Mythic farming.",
            None,
        ),
        (
            f"Which class holds the most Mythic Top 50 clears in Patch v{ver}?",
            f"In the {m['n_lb']}-run post-reset Mythic snapshot sampled on {LEADERBOARD_DATE}, Warrior leads with 70/200 (35.0%) followed closely by Druid with 65/200 (32.5%), with Druid holding #1 on Icecrown Citadel Mythic (24/50, 2:47). Patch v0.8.30 trimmed Warrior Exotic (-7%) and Paladin Elementium/Consecration while restoring Druid Mythic Insect Swarm to last until death (10 boss stacks).",
            None,
        ),
        (
            "Why are Death Knight, Demon Hunter, and Monk lower in raw leaderboard counts?",
            "All three hero classes require beating an entire expansion first (Naxxramas, Shadowmoon Valley, or Icecrown Citadel), so fewer accounts have geared them to 5-star sets after the v0.8.25 reset. Patch v0.8.29 also massively buffed Monk (2x-3x) and Demon Hunter (2.5x).",
            ("Check exact unlock steps", f"{BASE}unlock-classes/"),
        ),
        (
            "Is this tier list for Original Azeroth Survivors or Reborn?",
            "This tier list is strictly for Azeroth Survivors Reborn (azreborn.com, 12 classes, 3.3.5a client). Do not apply these rankings or 52-point builds to Aethus's 9-class original at wow.aethus.pl.",
            ("See Original 9-class tier list", "/azeroth-survivors/tier-list/"),
        ),
    ]

    s_total = sum(int(c["mythic_count"]) for c in tiers["S"])
    s_pct = round(s_total * 100 / m["n_lb"], 1) if m["n_lb"] else 0.0
    s_names = ", ".join(c["name"] for c in sorted(tiers["S"], key=lambda x: (-x["mythic_count"], x["name"])))

    main_html = f"""<main class="wrap" id="main">
<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
<header class="article-head">
  <span class="tag">Tier List &middot; Patch {escape(ver)}</span>
  <h1>Azeroth Survivors Reborn Tier List &amp; Best Class (All {m['n_classes']} Classes)</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)} &middot; Community-Reported Rankings &middot; ranked for Solo Mythic &amp; Campaign progression</p>
  <div class="answer">
    <p><strong>Patch {escape(ver)} S-Tier:</strong> <strong>{escape(s_names)}</strong> ({s_total} of {m['n_lb']}, {s_pct}% in our {LEADERBOARD_DATE} Mythic snapshot). Pick <strong>Paladin</strong> for the safest first clear, <strong>Priest</strong> or <strong>Shaman</strong> for v0.8.30 buffs (0.25% Shadow Weaving / Earth Shield cheat-death), or <strong>Monk</strong> and <strong>Demon Hunter</strong> for high melee/caster multipliers.</p>
  </div>
</header>
<div class="article-layout">
  <aside class="toc" aria-label="On this page"><strong>On this page</strong>
    <a href="#compare-table">12-Class Filter Table</a>
    <a href="#by-goal">Best Class by Goal</a>
    <a href="#tier-s">S-Tier</a>
    <a href="#tier-a">A-Tier</a>
    <a href="#tier-b">B-Tier</a>
    <a href="#faq">FAQ</a>
  </aside>
  <article class="prose">
    <div class="tier-grid" aria-label="Class tier grid">{"".join(tier_rows)}</div>
    <section id="compare-table" data-azr-filter data-slug-param="class">
      <h2>All {m['n_classes']} Classes: Stats, Mythic Share &amp; Patch {escape(ver)} Status</h2>
      <p>Rankings combine {m['n_lb']} post-reset official Mythic leaderboard clears sampled on {LEADERBOARD_DATE}, official base class stats from <code>classes.json</code>, and Patch {escape(ver)} balance changes.</p>
      <div class="tool-panel">
        <div class="filter-bar">
          <div class="filter-field"><label for="tl-q">Search class or buff</label><input id="tl-q" type="search" placeholder="e.g. Druid, Death Knight, buffed" data-filter-search></div>
          <div class="filter-field"><label for="tl-tier">Tier</label><select id="tl-tier" data-filter-key="tier" data-param="tier"><option value="all">All tiers</option><option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option></select></div>
          <div class="filter-field"><label for="tl-acc">Unlock status</label><select id="tl-acc" data-filter-key="access" data-param="access"><option value="all">All ({m['n_classes']})</option><option value="starter">Starter ({m['n_starter']})</option><option value="unlockable">Unlockable ({m['n_unlockable']})</option></select></div>
          <div class="filter-field"><label for="tl-sort">Sort by</label><select id="tl-sort" data-sort-select><option value="mythic-desc">Mythic clears (high to low)</option><option value="hp-desc">Base HP (high to low)</option><option value="spells-desc">Spell pool size</option><option value="name-asc">Class name (A&ndash;Z)</option></select></div>
          <button type="button" class="btn btn-ghost" data-reset-filter>Reset</button>
        </div>
        <p class="tool-status" data-filter-status aria-live="polite">Showing {m['n_classes']} of {m['n_classes']} entries</p>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="12-class comparison table">
        <table>
          <thead><tr><th>Class</th><th>Tier</th><th>Access</th><th>Mythic Top 50</th><th>Base Stats</th><th>Spells (Starter)</th><th>Patch {escape(ver)} Note</th></tr></thead>
          <tbody>
            {"".join(table_rows)}
            <tr data-empty-row hidden><td colspan="7">No classes match your current filter. Click Reset to view all {m['n_classes']} classes.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="by-goal">
      <h2>Best Class by Goal</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Best class by goal">
        <table>
          <thead><tr><th>Player Goal</th><th>Best Picks</th><th>Why They Win</th><th>Main Trade-off</th></tr></thead>
          <tbody>
            <tr><td><strong>First Campaign Clear (Zones 1&ndash;36)</strong></td><td>Paladin, Warrior</td><td>Highest base HP (245 / 230), built-in mitigation, and effortless early AoE with Consecration or Cleave.</td><td>v0.8.30 trimmed Consecration -8% (44 base hit) &amp; Paladin Elementium rings to 50% (75% empowered).</td></tr>
            <tr><td><strong>Icecrown Citadel Mythic Speedruns</strong></td><td>Druid (10/31/11 or 31/21/0)</td><td>Holds 24 of 50 ICC Mythic Top 50 clears and the fastest 2:47 ICC win.</td><td>v0.8.30 restored Mythic Insect Swarm to last until death, with boss stacks capped at 10 (down from 12).</td></tr>
            <tr><td><strong>Shadowmoon &amp; Naxxramas Mythic</strong></td><td>Warrior, Mage</td><td>Warrior owns 31/50 Shadowmoon &amp; 21/50 Naxxramas spots; Mage holds #1 Naxx Mythic at 2:35.</td><td>Mage needs Ice Barrier timing; Warrior Exotic Fury lost another 7% damage in v0.8.30.</td></tr>
            <tr><td><strong>Endless Mode Endurance</strong></td><td>Priest (18/0/34), Shaman</td><td>Priest holds #1 Elwynn Endless at 1:02:42 (187,031 kills); Shaman Earth Shield now saves from death (30%+ HP, 1m CD) in v0.8.30.</td><td>Priest Shadow Weaving was raised back to 0.25% max HP in v0.8.30; Earth Shield CD cannot be shortened.</td></tr>
            <tr><td><strong>Recent Buff Winners (v0.8.29&ndash;v0.8.30)</strong></td><td>Monk, Demon Hunter, Priest, Shaman</td><td>Monk (2x&ndash;3x), DH Void Ray/Collapsing Star (2.5x), Priest Shadow Weaving (0.25%), and AoE scaling on all heal-to-damage effects.</td><td>Monk and DH require clearing Classic / TBC first to unlock.</td></tr>
          </tbody>
        </table>
      </div>
      {frame_fig(f"/assets/{GAME}/frames/run-elwynn.webp", "In-game Azeroth Survivors Reborn Heroic II combat in Elwynn Forest showing auto-casting AoE spells and chests")}
    </section>

    {"".join(reasons)}
    {faq_section(faqs)}
    <section class="related-tasks" data-reg aria-label="Related guides"></section>
  </article>
</div>
</main>"""

    html = shell_page(
        title=f"AzReborn Tier List & Best Class (All {m['n_classes']} Classes, v{ver})",
        description=f"Azeroth Survivors Reborn (AzReborn) v{ver} tier list for all {m['n_classes']} classes, backed by {m['n_lb']} live Mythic leaderboard wins, base stats, and buff winners.",
        canonical=f"{SITE}{BASE}tier-list/",
        og_image=f"/assets/{GAME}/frames/run-elwynn.webp",
        body_format="tier",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=True,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_builds(data: dict, m: dict):
    ver = data["meta"]["version"]
    classes = data["classes"]
    by_key = {c["key"]: c for c in classes}

    # First-screen flagship 3 loadouts (Warrior, Druid, Death Knight)
    flagship_cards = []
    for ck in ("warrior", "druid", "deathknight"):
        if ck not in by_key:
            continue
        c = by_key[ck]
        spills = "".join(
            f'<span class="spell-pill">{icon_img(sp["icon"], "entity-icon", 22)}<span>{escape(sp["name"])}</span></span>'
            for sp in c["core_spells"]
        )
        flagship_cards.append(
            '<div class="loadout">'
            f'<div class="loadout-head">{icon_img(c["icon"], "entity-icon-lg", 40)}'
            f'<div><h3>{escape(c["name"])}</h3><p class="loadout-sub">{escape(c["recommended_split"])}</p></div></div>'
            f'<div class="spell-row">{spills}</div>'
            f'<p><strong>Key Legend:</strong> {escape(c["key_legend_name"])}</p>'
            f'<p class="loadout-desc">{escape(c["build_summary"])}</p>'
            "</div>"
        )

    # Interactive 12-class tabs & panels
    tabs = []
    panels = []
    for idx, c in enumerate(classes):
        pressed = "true" if idx == 0 else "false"
        hidden = "" if idx == 0 else " hidden"
        tabs.append(
            f'<button type="button" class="class-tab" data-class-tab="{escape(c["key"])}" aria-pressed="{pressed}">'
            f'{icon_img(c["icon"], "entity-icon", 22)}<span>{escape(c["name"])}</span></button>'
        )
        spills = "".join(
            f'<span class="spell-pill">{icon_img(sp["icon"], "entity-icon", 22)}'
            f'<span>{escape(sp["name"])} ({sp["cooldown"]}s CD)</span></span>'
            for sp in c["core_spells"]
        )
        tree_lines = " &middot; ".join(
            f'<strong>{escape(t["name"])}</strong> (Capstone: {escape(", ".join(t["capstones"]))})'
            for t in c["trees"]
        )
        panels.append(
            f'<div class="info-card" data-class-panel="{escape(c["key"])}"{hidden}>'
            f'<div class="loadout-head">{icon_img(c["icon"], "entity-icon-lg", 40)}'
            f'<div><h3>{escape(c["name"])} Best Build &mdash; {escape(c["role"])}</h3>'
            f'<p class="loadout-sub">Unlock: {escape(c["unlock"])} &middot; Base HP {c["health"]} &middot; {c["spell_count"]} spells</p></div></div>'
            f'<p><strong>52-Point Talent Split:</strong> <code>{escape(c["recommended_split"])}</code></p>'
            f'<p><strong>Trees &amp; Capstones:</strong> {tree_lines}</p>'
            f'<div class="spell-row">{spills}</div>'
            f'<p><strong>Priority Legendary Amulet:</strong> {icon_img(c["key_legend_icon"], "entity-icon", 22)} '
            f'<strong>{escape(c["key_legend_name"])}</strong> ({escape(c["key_legend_effect"])})</p>'
            f'<p><strong>Target Armor Set:</strong> {escape(c["best_set"])}</p>'
            f'<p>{escape(c["build_summary"])}</p>'
            f'<p><a href="{BASE}items-and-sets/?class={escape(c["key"])}">Browse all {escape(c["name"])} legends &amp; set bonuses &rarr;</a></p>'
            "</div>"
        )

    # Full 12-class summary table for scannability & no-JS completeness
    all_rows = []
    for c in classes:
        spell_names = ", ".join(sp["name"] for sp in c["core_spells"])
        all_rows.append(
            f'<tr id="build-{escape(c["key"])}">'
            f'<td><span class="entity-cell">{icon_img(c["icon"], "entity-icon", 28)}<span>{escape(c["name"])}</span></span></td>'
            f'<td><code>{escape(c["recommended_split"])}</code></td>'
            f'<td>{escape(spell_names)}</td>'
            f'<td>{escape(c["key_legend_name"])}</td>'
            f'<td>{escape(c["best_set"])}</td>'
            "</tr>"
        )

    faqs = [
        (
            "How many total talent points do you get per class in AzReborn?",
            "Every class starts with 1 free point and earns up to 51 more from class talent XP, for 52 total points. Unlocking each tree hub costs 1 point, rows open every 5 points, and capstones sit at 30 points—enough for one full 30-point capstone plus 21–22 points in secondary trees.",
            None,
        ),
        (
            "Can you respec talents or save multiple builds per class?",
            "Yes. Respecs are free via Reset All in the Talents window, and every class stores up to 5 named Talent Loadouts (for example one AoE farming loadout and one single-target Mythic boss loadout).",
            None,
        ),
        (
            "What happens if a build exceeds the 80% CDR or 60% Damage Reduction cap?",
            "Base stat caps stop further scaling at 80% Cooldown Reduction, 100% Crit Chance, 60% Damage Reduction, 100% Echo Chance, 60% Haste Buff, and 300% Multi-Strike unless a specific class talent raises that cap. Shift extra cards into raw damage, targets, or Multi-Strike once capped.",
            ("Check all 6 stat caps & raising talents", f"{BASE}items-and-sets/#stat-caps"),
        ),
        (
            "Can I copy an Original Azeroth Survivors build into Reborn?",
            "No. Original Azeroth Survivors runs on 1.12.1 trees with 9 classes, while Reborn runs on 3.3.5a trees with 12 classes, legendary spell amulets, and 4/6-piece empowered armor sets.",
            None,
        ),
    ]

    main_html = f"""<main class="wrap" id="main">
<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
<header class="article-head">
  <span class="tag">Builds &amp; Talents &middot; Patch {escape(ver)}</span>
  <h1>Azeroth Survivors Reborn Best Builds: All {m['n_classes']} Classes</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)} &middot; Official {m['n_spells']}-spell data &amp; Mythic leaderboard splits</p>
  <div class="answer">
    <p><strong>Fastest Mythic setups in Patch {escape(ver)}:</strong> Run <strong>Fury Warrior (21/31/0)</strong>, <strong>Druid (10/31/11 or 31/21/0)</strong>, or <strong>Fire/Arcane Mage (21/31/0)</strong>. Every hero equips up to <strong>6 auto-cast spells</strong> and <strong>52 talent points</strong> (5 loadouts, free respecs).</p>
  </div>
</header>
<div class="article-layout">
  <aside class="toc" aria-label="On this page"><strong>On this page</strong>
    <a href="#class-switcher">12-Class Build Switcher</a>
    <a href="#cap-checker">52-Point &amp; Cap Checker</a>
    <a href="#all-builds">All 12 Builds Table</a>
    <a href="#run-order">Early / Mid / Late Order</a>
    <a href="#mistakes">Alternatives &amp; Mistakes</a>
    <a href="#faq">FAQ</a>
  </aside>
  <article class="prose">
    <div class="loadout-grid">{"".join(flagship_cards)}</div>
    <section id="class-switcher" data-azr-build-switcher>
      <h2>Interactive {m['n_classes']}-Class Build Switcher</h2>
      <p>Select any class to inspect its verified 6-spell loadout, cooldowns, 30-point capstone trees, priority legendary amulet, and armor set target (or test nodes live in the <a href="https://azreborn.com/planner" target="_blank" rel="noopener noreferrer">official AzReborn Build Planner &#8599;</a>).</p>
      <div class="class-tabs" role="group" aria-label="Select class build">{"".join(tabs)}</div>
      {"".join(panels)}
      {frame_fig(f"/assets/{GAME}/frames/talents-paladin.webp", "In-game Azeroth Survivors Reborn Paladin talent window showing Holy and Retribution node allocation and five loadouts")}
    </section>

    <section id="cap-checker" data-azr-cap-checker>
      <h2>52-Point Talent Budget &amp; Stat-Cap Checker</h2>
      <p>Verify that your 3-tree talent split fits the 52-point maximum (1 starter + 51 earned) and check your Mythic single-hit damage cap before entering Heroic IV&ndash;Mythic runs.</p>
      <div class="tool-panel">
        <div class="filter-bar">
          <div class="filter-field"><label for="azr-t1">Tree 1 pts</label><input id="azr-t1" type="number" min="0" max="52" value="21"></div>
          <div class="filter-field"><label for="azr-t2">Tree 2 pts</label><input id="azr-t2" type="number" min="0" max="52" value="31"></div>
          <div class="filter-field"><label for="azr-t3">Tree 3 pts</label><input id="azr-t3" type="number" min="0" max="52" value="0"></div>
          <div class="filter-field"><label for="azr-cdr">CDR % (cap 80)</label><input id="azr-cdr" type="number" min="0" max="120" value="65"></div>
          <div class="filter-field"><label for="azr-crit">Crit % (cap 100)</label><input id="azr-crit" type="number" min="0" max="150" value="85"></div>
          <div class="filter-field"><label for="azr-dr">Dmg Red % (cap 60)</label><input id="azr-dr" type="number" min="0" max="100" value="60"></div>
          <div class="filter-field"><label for="azr-echo">Echo % (cap 100)</label><input id="azr-echo" type="number" min="0" max="150" value="50"></div>
          <div class="filter-field"><label for="azr-haste">Haste Buff % (cap 60)</label><input id="azr-haste" type="number" min="0" max="120" value="40"></div>
          <div class="filter-field"><label for="azr-multi">Multi-Strike % (cap 300)</label><input id="azr-multi" type="number" min="0" max="400" value="150"></div>
        </div>
        <p class="tool-status" data-cap-output aria-live="polite"></p>
      </div>
    </section>

    <section id="all-builds">
      <h2>All {m['n_classes']} Class Builds at a Glance</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 12 class builds summary">
        <table>
          <thead><tr><th>Class</th><th>Talent Split</th><th>6-Spell Core Setup</th><th>Key Legendary Amulet</th><th>Target Armor Set</th></tr></thead>
          <tbody>{"".join(all_rows)}</tbody>
        </table>
      </div>
    </section>

    <section id="run-order">
      <h2>Early, Mid &amp; Late Run Card Priority</h2>
      <ol>
        <li><strong>Minutes 0&ndash;4 (Lock core 6 spells):</strong> Grab your primary AoE clear spell and defensive cooldown immediately; use Banish (Wisdom account branch) to remove off-spec spells so level-up cards concentrate ranks on your main carry spell.</li>
        <li><strong>Minutes 4&ndash;10 (Extra targets &amp; legendary amulet):</strong> Open Boss Treasures and Guardians for your carry spell&#39;s matching Legendary Amulet. For DoT classes (Warlock, Shadow Priest, Balance Druid, Demon Hunter Sigil of Flame), prioritize <strong>extra targets</strong> over flat damage because DoTs automatically tag untagged enemies with zero cap.</li>
        <li><strong>Minutes 10+ (Hit caps &amp; Empowered sets):</strong> Push Damage Reduction toward 60% on Heroic/Mythic so single hits cap at 45% max HP, stop stacking CDR at 80% / Crit at 100%, and pour remaining cards into Multi-Strike (cap 300%) and Echo (cap 100%).</li>
      </ol>
    </section>

    <section id="mistakes">
      <h2>Alternatives &amp; Common Build Mistakes</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Build alternatives">
        <table>
          <thead><tr><th>If You Lack...</th><th>Use This Instead</th><th>Trade-off</th></tr></thead>
          <tbody>
            <tr><td><strong>6-Piece 5-Star Empowered Set</strong></td><td>4-Piece 1-Star Spec Set (buffed ~40% in v0.8.29)</td><td>Lower peak ceiling than 5-star empowered (+50%), but easily clears Heroic I&ndash;IV.</td></tr>
            <tr><td><strong>Class Legendary Amulet</strong></td><td>General Legendary/Epic Amulet (Cooldown, Multi-Strike, or Damage)</td><td>Loses spell-specific procs, keeps consistent DPS across all 6 spells.</td></tr>
            <tr><td><strong>Unlocked DK / DH / Monk</strong></td><td>Paladin (Holy/Ret) or Warrior (Arms/Fury)</td><td>Available from minute 1 and fast enough to unlock all 36 campaign zones.</td></tr>
          </tbody>
        </table>
      </div>
      <ul>
        <li><strong>Picking passive spell legendaries:</strong> Passives like Shaman&#39;s Call of Flame never have a Legendary Amulet and gain only +1 rank per card regardless of rarity&mdash;never spend rerolls chasing a Legendary card for a passive.</li>
        <li><strong>Over-capping CDR or Crit:</strong> Wasting cards past 80% CDR or 100% Crit adds zero DPS unless a class talent explicitly lifts that cap.</li>
        <li><strong>Ignoring Monk stance exclusivity:</strong> Choosing Fierce Tiger, Sturdy Ox, or Wise Serpent locks the other two stances and controls which spells enter your card pool.</li>
        <li><strong>Forgetting Account Talent &amp; Racial slots:</strong> Your account equips one active and one passive racial from any unlocked race across every hero&mdash;swap off starter Darkflight/Treasure Finding as you level toward Account Level 30.</li>
        <li><strong>Patch v0.8.30 build rules:</strong> All heal-to-damage effects (Tranquility, Jade Serpent&#39;s Gift, Sanctified Light, Spiritual Healing, Healing Way, and Priest&#39;s full Mythic set) now scale damage reach with AoE bonuses; Paladin&#39;s Divine Storm heal no longer triggers Sanctified Light; Rogue&#39;s 6-piece Black Conrad&#39;s Legacy now allows shields (healing remains blocked); and Blood Forge sockets let you slot or swap gems on helmets, chests, legs, and weapons without losing them.</li>
      </ul>
    </section>

    {faq_section(faqs)}
    <section class="related-tasks" data-reg aria-label="Related guides"></section>
  </article>
</div>
</main>"""

    html = shell_page(
        title=f"AzReborn Best Builds: All {m['n_classes']} Classes (v{ver})",
        description=f"Copyable Azeroth Survivors Reborn v{ver} builds for all {m['n_classes']} classes including Death Knight, Demon Hunter, and Monk, plus a 52-point talent and stat-cap checker.",
        canonical=f"{SITE}{BASE}builds/",
        og_image=f"/assets/{GAME}/frames/talents-paladin.webp",
        body_format="build",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=True,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_unlock_classes(data: dict, m: dict):
    ver = data["meta"]["version"]
    by_key = {c["key"]: c for c in data["classes"]}

    hero_blocks = []
    for ck, step_num, world, boss, zone_name, extra_rules in [
        (
            "monk",
            "1",
            "Classic (Zones 1–12)",
            "Kel'Thuzad",
            "Naxxramas (Zone #12)",
            "Three mutually exclusive stances (Fierce Tiger, Sturdy Ox, Wise Serpent) filter your in-run spell pool; Patch v0.8.29 buffed Strike of the Windlord, Keg Smash, and Black Ox Statue by 3x and Spinning Crane Kick / Whirling Dragon Punch by 2x.",
        ),
        (
            "demonhunter",
            "2",
            "The Burning Crusade (Zones 13–24)",
            "Illidan Stormrage",
            "Shadowmoon Valley (Zone #24, 5 staged arenas)",
            "Restricted to Night Elf and Blood Elf races. Spirit Bomb and Demon Spikes only appear if you take the Soul Rending talent. Third tree is Devourer (capstone Void Metamorphosis; older docs called it Fel-Scarred). Patch v0.8.29 buffed Collapsing Star and Void Ray by 2.5x.",
        ),
        (
            "deathknight",
            "3",
            "Wrath of the Lich King (Zones 25–36)",
            "the Lich King",
            "Icecrown Citadel (Zone #36, 5 arenas—visit 4)",
            "Starts with Icy Touch (235 base HP, -8% damage taken). Blood (Dancing Rune Weapon), Frost (Hungering Cold), and Unholy (Army of the Dead) trees excel at late Heroic and Mythic boss scaling.",
        ),
    ]:
        if ck not in by_key:
            continue
        c = by_key[ck]
        hero_blocks.append(
            f'<section id="{escape(ck)}">'
            f'<h2>Step {step_num}: How to Unlock {escape(c["name"])} ({escape(zone_name)})</h2>'
            f'<div class="info-card"><div class="loadout-head">{icon_img(c["icon"], "entity-icon-lg", 40)}'
            f'<div><h3>{escape(c["name"])} &mdash; Beat {escape(boss)}</h3>'
            f'<p class="loadout-sub">{escape(world)} &middot; {c["health"]} HP &middot; {c["spell_count"]} spells &middot; Starter: {escape(c["starter_name"])}</p></div></div>'
            f'<p><strong>Unlock requirement:</strong> Defeat <strong>{escape(boss)}</strong> at the end of <strong>{escape(zone_name)}</strong> on Normal difficulty or higher with any hero. Unlocks are account-wide.</p>'
            f'<p><strong>Unique class rules:</strong> {escape(extra_rules)}</p>'
            f'<p><a href="{BASE}builds/?class={escape(ck)}">Open recommended {escape(c["name"])} build &rarr;</a></p></div></section>'
        )

    faqs = [
        (
            "Do I need to beat Heroic or Mythic to unlock Monk, Demon Hunter, or Death Knight?",
            "No. Clearing Naxxramas, Shadowmoon Valley, and Icecrown Citadel on Normal difficulty unlocks all three hero classes permanently across your entire account.",
            None,
        ),
        (
            "Can a friend carry me in co-op to unlock Death Knight faster?",
            "Yes. Campaign co-op supports up to 5 players across Windows and browser lobbies, and winning a zone in co-op counts for progression. However, players must still have the zone unlocked on their account to queue it.",
            None,
        ),
        (
            "Why can't I pick Human or Orc for Demon Hunter?",
            "Race-to-class restrictions follow Warcraft lore: Demon Hunter is restricted to Night Elf and Blood Elf, Paladin to Human/Dwarf/Draenei/Blood Elf, and Druid to Night Elf/Worgen/Tauren. However, your two equipped Account Racials can come from any race you have unlocked.",
            None,
        ),
        (
            "Do I lose my unlocked classes when switching devices?",
            "No, as long as Cloud Save is enabled in the Account window (and optionally linked to Discord so you can sign into the same account on another PC or browser).",
            ("See cloud saves & Discord linking", f"{BASE}download-mods-and-saves/#saves"),
        ),
    ]

    main_html = f"""<main class="wrap" id="main">
<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
<header class="article-head">
  <span class="tag">Unlock Guide &middot; Patch {escape(ver)}</span>
  <h1>How to Unlock Death Knight, Monk &amp; Demon Hunter in AzReborn</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)} &middot; Account-wide campaign unlocks</p>
  <div class="answer">
    <p><strong>Direct route:</strong> Beat <strong>Kel&#39;Thuzad in Naxxramas</strong> (#12) for <strong>Monk</strong>, <strong>Illidan in Shadowmoon Valley</strong> (#24) for <strong>Demon Hunter</strong>, and <strong>the Lich King in Icecrown Citadel</strong> (#36) for <strong>Death Knight</strong> on Normal with any starter hero.</p>
  </div>
</header>
<div class="article-layout">
  <aside class="toc" aria-label="On this page"><strong>On this page</strong>
    <a href="#summary-table">Unlock Summary</a>
    <a href="#monk">Monk (Classic)</a>
    <a href="#demonhunter">Demon Hunter (TBC)</a>
    <a href="#deathknight">Death Knight (WotLK)</a>
    <a href="#account-tree">Account Talents 1&ndash;30</a>
    <a href="#faq">FAQ</a>
  </aside>
  <article class="prose">
    {frame_fig(f"/assets/{GAME}/frames/zone-icc.webp", "Icecrown Citadel Frozen Throne arena where defeating the Lich King unlocks Death Knight in Azeroth Survivors Reborn", eager=True)}
    <section id="summary-table">
      <h2>All {m['n_unlockable']} Unlockable Hero Classes at a Glance</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Hero class unlock requirements">
        <table>
          <thead><tr><th>Class</th><th>Final Zone</th><th>Final Boss</th><th>Minimum Difficulty</th><th>Key Restriction / Mechanic</th></tr></thead>
          <tbody>
            <tr><td><span class="entity-cell">{icon_img("classicon_monk", "entity-icon", 28)}<span>Monk</span></span></td><td>Naxxramas (Zone 12)</td><td>Kel&#39;Thuzad</td><td>Normal (any class)</td><td>3 mutually exclusive stances (Tiger / Ox / Serpent)</td></tr>
            <tr><td><span class="entity-cell">{icon_img("classicon_demonhunter", "entity-icon", 28)}<span>Demon Hunter</span></span></td><td>Shadowmoon Valley (Zone 24)</td><td>Illidan Stormrage</td><td>Normal (any class)</td><td>Night Elf or Blood Elf only; 5 staged arenas in Black Temple</td></tr>
            <tr><td><span class="entity-cell">{icon_img("classicon_deathknight", "entity-icon", 28)}<span>Death Knight</span></span></td><td>Icecrown Citadel (Zone 36)</td><td>the Lich King</td><td>Normal (any class)</td><td>5 staged arenas (choose Plagueworks or Crimson Hall fork)</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {"".join(hero_blocks)}

    <section id="account-tree">
      <h2>Fastest Progression Order: Account Level 1&ndash;30 &amp; Staged Zones</h2>
      <ol>
        <li><strong>Push Normal straight through Zone 36 first:</strong> Do not farm Heroic tiers in early Classic zones while unlocking classes. Every unlocked zone opens account-wide for all {m['n_classes']} heroes, and later zones pay significantly more gold and XP.</li>
        <li><strong>Invest Account Talents into Wisdom first:</strong> Spend early Account Level points (max level 30) on <strong>Scholar</strong>, <strong>Second Thoughts</strong>, <strong>Banish</strong>, and <strong>Veteran&#39;s Lessons</strong> (boosts talent XP for newly unlocked classes like Monk, DH, and DK so they catch up to 52 points rapidly).</li>
        <li><strong>Unlock Vigor &amp; Fortune next:</strong> Take <strong>Divine Steed</strong> (mounted Shift sprint) and <strong>Plating</strong> in Vigor for surviving Outland Fel Reavers and Northrend cold, plus <strong>Magnetism</strong> and <strong>Lucky</strong> in Fortune for higher rarity cards.</li>
        <li><strong>Handle Outland &amp; Northrend world hazards:</strong> In Outland (Zones 13&ndash;24), dodge the unkillable Fel Reaver and destroy Legion portals for gold bursts. In Northrend (Zones 25&ndash;36), stay near central bonfires to thaw the cold slow (except Howling Fjord, Grizzly Hills, and Sholazar Basin) and watch for reviving undead.</li>
      </ol>
      <p><a href="{BASE}zones-and-bosses/">See exact boss HP and damage for all {m['n_zones']} zones &rarr;</a></p>
    </section>

    {faq_section(faqs)}
    <section class="related-tasks" data-reg aria-label="Related guides"></section>
  </article>
</div>
</main>"""

    html = shell_page(
        title="How to Unlock Death Knight, Monk & Demon Hunter (AzReborn)",
        description=f"Unlock Monk (Naxxramas), Demon Hunter (Shadowmoon Valley), and Death Knight (Icecrown Citadel) in AzReborn v{ver}, plus Account Level 1-30 route.",
        canonical=f"{SITE}{BASE}unlock-classes/",
        og_image=f"/assets/{GAME}/frames/zone-icc.webp",
        body_format="location",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=False,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_items_and_sets(data: dict, m: dict):
    ver = data["meta"]["version"]
    classes = data["classes"]
    class_opts = "".join(f'<option value="{escape(c["key"])}">{escape(c["name"])}</option>' for c in classes)

    # 243 Legendary Amulets rows
    leg_rows = []
    for idx, l in enumerate(data["legends"], 1):
        gr = f'+{round(l["growth"]*100)}%/rank' if isinstance(l.get("growth"), (int, float)) else "Fixed"
        leg_rows.append(
            f'<tr id="leg-{escape(l["spell"])}" data-slug="{escape(l["spell"])}" data-name="{escape(l["name"])}" '
            f'data-order="{idx}" data-class="{escape(l["class"])}">'
            f'<td><span class="entity-cell">{icon_img(l["icon"], "entity-icon", 28)}<span>{escape(l["name"])}</span></span></td>'
            f'<td>{escape(l["class_name"])}</td>'
            f'<td>{escape(l["spell_name"])}</td>'
            f'<td>{escape(l["effect"])}</td>'
            f'<td>{gr}</td>'
            "</tr>"
        )

    # 170 Set Bonuses rows
    tiers_list = sorted({s["tier"] for s in data["set_bonuses"] if s["tier"]})
    tier_opts = "".join(f'<option value="{escape(t)}">{escape(t.title())}</option>' for t in tiers_list)
    set_rows = []
    for idx, s in enumerate(data["set_bonuses"], 1):
        set_rows.append(
            f'<tr id="set-{escape(s["key"])}" data-slug="{escape(s["key"])}" data-name="{escape(s["class_name"])} {escape(s["tier"])}" '
            f'data-order="{idx}" data-class="{escape(s["class"])}" data-tier="{escape(s["tier"])}" data-pieces="{s["pieces"]}">'
            f'<td><span class="entity-cell">{icon_img(s["icon"], "entity-icon", 28)}<span>{escape(s["class_name"])}</span></span></td>'
            f'<td><span class="badge">{escape(s["tier"].title())}</span></td>'
            f'<td>{s["pieces"]}-Piece</td>'
            f'<td>{escape(s["text"])}</td>'
            "</tr>"
        )

    # 44 Jewelry + 22 Amulets rows (combined 66 items filterable table)
    misc_rows = []
    idx_m = 0
    for j in data["jewelry"]:
        idx_m += 1
        misc_rows.append(
            f'<tr id="jewel-{escape(j["key"])}" data-slug="{escape(j["key"])}" data-name="{escape(j["name"])}" '
            f'data-order="{idx_m}" data-slot="{escape(j["slot"])}">'
            f'<td><span class="entity-cell">{icon_img(j["icon"], "entity-icon", 28)}<span>{escape(j["name"])}</span></span></td>'
            f'<td>{escape(j["slot"].title())}</td>'
            f'<td>Cache / Boss Treasure</td>'
            f'<td>In-run {escape(j["slot"])} upgrade slot</td>'
            "</tr>"
        )
    for a in data["amulets"]:
        idx_m += 1
        cls_scope = ", ".join(a["classes"]) if a["classes"] else "All classes"
        misc_rows.append(
            f'<tr id="amulet-{escape(a["key"])}" data-slug="{escape(a["key"])}" data-name="{escape(a["name"])}" '
            f'data-order="{idx_m}" data-slot="amulet">'
            f'<td><span class="entity-cell">{icon_img(a["icon"], "entity-icon", 28)}<span>{escape(a["name"])}</span></span></td>'
            f'<td>Amulet ({escape(a["rarity"].title())})</td>'
            f'<td>{escape(cls_scope)}</td>'
            f'<td>{escape(a["effects"])}</td>'
            "</tr>"
        )

    cap_rows = []
    for cap in data["stat_caps"]:
        raised = cap.get("raised_by") or []
        raised_s = ", ".join(
            f'{r.get("class","").title()}: {r.get("name") or r.get("talent","")}' if isinstance(r, dict) else str(r)
            for r in raised
        ) or "None (hard cap)"
        cap_rows.append(
            f'<tr><td><strong>{escape(cap["name"])}</strong></td>'
            f'<td><span class="badge badge-gold">{cap["percent"]}%</span></td>'
            f'<td>{escape(cap["text"])}</td>'
            f'<td>{escape(raised_s)}</td></tr>'
        )

    faqs = [
        (
            "How do 4-piece, 6-piece, and Empowered armor set bonuses activate?",
            "Wearing 4 armor pieces of the same set at 1 star or higher activates the 4-piece bonus. Wearing 6 pieces at 3 stars or higher activates the large 6-piece bonus, and raising all 6 pieces to 5 stars empowers that bonus by +50%.",
            None,
        ),
        (
            "Do all 249 spells have a Legendary Amulet?",
            f"Almost all active spells do ({m['n_legends']} total). Passive spells such as Shaman's Call of Flame never have a Legendary Amulet.",
            None,
        ),
        (
            "How does gear drop bad-luck protection work in AzReborn?",
            "Bosses drop gear for the class you are playing, and the final boss drops weapons. Every miss raises that specific piece's drop chance by +10%, while duplicate drops convert into account gold.",
            None,
        ),
        (
            "How do Sockets, Gems, Relics, and Workshop Crafting work in Patch v0.8.30?",
            "Helmets, chest pieces, leg armor, and weapons can hold gems—open extra sockets and insert or remove gems freely in the Blood Forge without losing them. Trophy bosses drop gems (which have separate weapon vs. armor effects and upgrade in the Workshop), while each campaign zone's final boss drops expansion Relics used with Trophies in the Workshop to craft gear by chosen slot and rarity.",
            None,
        ),
    ]

    main_html = f"""<main class="wrap" id="main">
<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
<header class="article-head">
  <span class="tag">Database &middot; Patch {escape(ver)}</span>
  <h1>Azeroth Survivors Reborn Items: {m['n_legends']} Legendary Amulets, {m['n_sets']} Sets &amp; Stat Caps</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)} &middot; Data: official azreborn.com/data/v1 ({escape(data['meta']['data_content_hash'])})</p>
  <div class="answer">
    <p>Search all <strong>{m['n_legends']} spell-specific Legendary Amulets</strong>, <strong>{m['n_sets']} armor set bonuses</strong> (4-piece 1&#9733;, 6-piece 3&#9733;, Empowered 5&#9733;), <strong>{m['n_jewelry']} rings/trinkets</strong>, <strong>{m['n_amulets']} general amulets</strong>, and <strong>{m['n_caps']} hard stat caps</strong> directly below.</p>
  </div>
</header>
<div class="article-layout">
  <aside class="toc" aria-label="On this page"><strong>On this page</strong>
    <a href="#legends-db">Legendary Amulets ({m['n_legends']})</a>
    <a href="#sets-db">Set Bonuses ({m['n_sets']})</a>
    <a href="#stat-caps">Stat Caps ({m['n_caps']})</a>
    <a href="#workshop-gems">Sockets, Gems &amp; Workshop</a>
    <a href="#jewelry-db">Rings, Trinkets &amp; Amulets ({m['n_jewelry'] + m['n_amulets']})</a>
    <a href="#faq">FAQ</a>
  </aside>
  <article class="prose">
    <section id="legends-db" data-azr-filter data-slug-param="spell">
      <h2>All {m['n_legends']} Legendary Amulets</h2>
      <div class="tool-panel">
        <div class="filter-bar">
          <div class="filter-field"><label for="leg-q">Search amulet, spell, or effect</label><input id="leg-q" type="search" placeholder="e.g. Gargoyle, Starfall, Cleave, burn" data-filter-search></div>
          <div class="filter-field"><label for="leg-cls">Class</label><select id="leg-cls" data-filter-key="class" data-param="class"><option value="all">All {m['n_classes']} classes</option>{class_opts}</select></div>
          <div class="filter-field"><label for="leg-sort">Sort</label><select id="leg-sort" data-sort-select><option value="order-asc">Default order</option><option value="name-asc">Name (A&ndash;Z)</option></select></div>
          <button type="button" class="btn btn-ghost" data-reset-filter>Reset</button>
        </div>
        <p class="tool-status" data-filter-status aria-live="polite">Showing {m['n_legends']} of {m['n_legends']} entries</p>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Legendary amulets database">
        <table>
          <thead><tr><th>Legendary Amulet</th><th>Class</th><th>Spell</th><th>Base Effect</th><th>Rank Scaling</th></tr></thead>
          <tbody>
            {"".join(leg_rows)}
            <tr data-empty-row hidden><td colspan="5">No legendary amulets match that filter. Click Reset to show all {m['n_legends']}.</td></tr>
          </tbody>
        </table>
      </div>
      {frame_fig(f"/assets/{GAME}/frames/gear-stars.webp", "In-game Azeroth Survivors Reborn Gear window showing 11 armor slots, star ranks, 600-slot class bag, and Blood Forge button")}
    </section>

    <section id="sets-db" data-azr-filter>
      <h2>All {m['n_sets']} Armor Set Bonuses</h2>
      <p>Equip 4 pieces at 1&#9733;+ for the 4-piece bonus, 6 pieces at 3&#9733;+ for the 6-piece bonus, and 6 pieces at 5&#9733; to empower the 6-piece bonus by +50%. Partial 1&#9733; sets grant ~40% more early damage (since v0.8.29), and Patch v0.8.30 updated Monk Exotic (6s vs 9s text), Druid Mythic Eternal Brood (lasts until death, 10 boss stacks), Paladin Elementium (50% / 75% empowered rings), and Rogue Black Conrad&#39;s Legacy (allows shields).</p>
      <div class="tool-panel">
        <div class="filter-bar">
          <div class="filter-field"><label for="set-q">Search set effect</label><input id="set-q" type="search" placeholder="e.g. Whirlwind, Explosive Trap, Insect Swarm" data-filter-search></div>
          <div class="filter-field"><label for="set-cls">Class</label><select id="set-cls" data-filter-key="class" data-param="class"><option value="all">All classes + Universal</option>{class_opts}</select></div>
          <div class="filter-field"><label for="set-tier">Set Tier</label><select id="set-tier" data-filter-key="tier" data-param="tier"><option value="all">All tiers</option>{tier_opts}</select></div>
          <div class="filter-field"><label for="set-pc">Pieces</label><select id="set-pc" data-filter-key="pieces"><option value="all">4 &amp; 6-piece</option><option value="4">4-piece</option><option value="6">6-piece</option></select></div>
          <button type="button" class="btn btn-ghost" data-reset-filter>Reset</button>
        </div>
        <p class="tool-status" data-filter-status aria-live="polite">Showing {m['n_sets']} of {m['n_sets']} entries</p>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Armor set bonuses database">
        <table>
          <thead><tr><th>Class</th><th>Tier</th><th>Pieces</th><th>Set Bonus Effect</th></tr></thead>
          <tbody>
            {"".join(set_rows)}
            <tr data-empty-row hidden><td colspan="4">No set bonuses match that filter. Click Reset to show all {m['n_sets']}.</td></tr>
          </tbody>
        </table>
      </div>
      {frame_fig(f"/assets/{GAME}/frames/wardrobe-sets.webp", "In-game Azeroth Survivors Reborn Wardrobe showing Judgement Armor transmog pieces worn over active stat gear")}
    </section>

    <section id="stat-caps">
      <h2>All {m['n_caps']} Hard Stat Caps</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Hero stat caps table">
        <table>
          <thead><tr><th>Stat</th><th>Base Cap</th><th>Rule</th><th>Talents That Raise Cap</th></tr></thead>
          <tbody>{"".join(cap_rows)}</tbody>
        </table>
      </div>
    </section>

    <section id="workshop-gems">
      <h2>Sockets, Gems, Relics &amp; Workshop Crafting (Patch v0.8.30)</h2>
      <p>Patch v0.8.30 added permanent gem socketing and deterministic slot/rarity crafting on top of the Blood Forge star upgrade system:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Sockets, gems, relics, and Workshop crafting rules">
        <table>
          <thead><tr><th>System</th><th>Where It Drops / Opens</th><th>How It Works</th></tr></thead>
          <tbody>
            <tr><td><strong>Sockets</strong></td><td>Blood Forge</td><td>Helmets, chest pieces, leg armor, and weapons can hold gems; open additional sockets and insert or remove gems without ever losing them.</td></tr>
            <tr><td><strong>Gems</strong></td><td>Trophy-dropping bosses</td><td>Each gem grants one effect in a weapon and a different effect in armor; combine lower-quality gems into higher qualities inside the <strong>Workshop</strong>.</td></tr>
            <tr><td><strong>Relics</strong></td><td>Campaign zone final bosses</td><td>Each campaign zone&#39;s 5th boss drops expansion-specific Relics stored alongside Trophies in your bag.</td></tr>
            <tr><td><strong>Workshop Crafting</strong></td><td>Workshop</td><td>Combine Trophies and expansion Relics to craft gear—you pick the exact equipment slot and rarity, while the item rolls randomly.</td></tr>
            <tr><td><strong>Bag Safety</strong></td><td>Class Bag / Salvage</td><td>Selling or salvaging any selection that includes Legendary items or set pieces now asks for confirmation first, and leaving a campaign run early keeps earned gear.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="jewelry-db" data-azr-filter>
      <h2>All {m['n_jewelry']} Rings &amp; Trinkets + {m['n_amulets']} General Amulets</h2>
      <div class="tool-panel">
        <div class="filter-bar">
          <div class="filter-field"><label for="jw-q">Search ring, trinket, or amulet</label><input id="jw-q" type="search" placeholder="e.g. Accuria, Mark of Fordring" data-filter-search></div>
          <div class="filter-field"><label for="jw-slot">Slot</label><select id="jw-slot" data-filter-key="slot"><option value="all">All ({m['n_jewelry'] + m['n_amulets']})</option><option value="ring">Rings (12)</option><option value="trinket">Trinkets (32)</option><option value="amulet">General Amulets ({m['n_amulets']})</option></select></div>
          <button type="button" class="btn btn-ghost" data-reset-filter>Reset</button>
        </div>
        <p class="tool-status" data-filter-status aria-live="polite">Showing {m['n_jewelry'] + m['n_amulets']} of {m['n_jewelry'] + m['n_amulets']} entries</p>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Rings, trinkets, and general amulets">
        <table>
          <thead><tr><th>Item</th><th>Type / Rarity</th><th>Class Scope</th><th>Summary</th></tr></thead>
          <tbody>
            {"".join(misc_rows)}
            <tr data-empty-row hidden><td colspan="4">No items match that filter.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {faq_section(faqs)}
    <section class="related-tasks" data-reg aria-label="Related guides"></section>
  </article>
</div>
</main>"""

    html = shell_page(
        title=f"AzReborn Items: {m['n_legends']} Legends, {m['n_sets']} Sets & Caps",
        description=f"Filter all {m['n_legends']} Legendary Amulets, {m['n_sets']} armor set bonuses, {m['n_jewelry']} rings/trinkets, and {m['n_caps']} stat caps in Azeroth Survivors Reborn v{ver}.",
        canonical=f"{SITE}{BASE}items-and-sets/",
        og_image=f"/assets/{GAME}/frames/gear-stars.webp",
        body_format="database",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=True,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_zones_and_bosses(data: dict, m: dict):
    ver = data["meta"]["version"]
    zrows = []
    for z in data["playable_zones"]:
        blist = " &rarr; ".join(f'{escape(b["name"])} ({b["minute"]}m)' for b in z["bosses"])
        fhp = f'{z["final_hp"]:,}' if isinstance(z["final_hp"], int) else "—"
        fdmg = str(z["final_dmg"]) if z["final_dmg"] is not None else "—"
        staged_key = "staged" if z["staged"] != "Single arena" else "single"
        zrows.append(
            f'<tr id="zone-{escape(z["key"])}" data-slug="{escape(z["key"])}" data-name="{escape(z["name"])}" '
            f'data-order="{z["order"]}" data-world="{escape(z["world"])}" data-staged="{staged_key}" '
            f'data-gold="{z["gold_factor"] or 1}">'
            f'<td><span class="entity-cell">{icon_img(z["icon"], "entity-icon", 28)}'
            f'<span>#{z["order"]} {escape(z["name"])}</span></span><br><small>{escape(z["subtitle"])}</small></td>'
            f'<td>{escape(z["world"])}</td>'
            f'<td><strong>{escape(z["final_boss"])}</strong><br><small>{fhp} HP &middot; {fdmg} dmg &middot; {z["final_minute"]}m</small></td>'
            f'<td>{blist}</td>'
            f'<td>{escape(z["staged"])}</td>'
            f'<td>{z["gold_factor"]}x gold</td>'
            "</tr>"
        )

    upcoming_names = ", ".join(z["name"] for z in data["upcoming_zones"][:12])
    faqs = [
        (
            "How many zones are playable in Azeroth Survivors Reborn right now?",
            f"{m['n_zones']} campaign zones are playable today—12 in Classic, 12 in The Burning Crusade, and 12 in Wrath of the Lich King ({m['n_bosses']} bosses total). The 12 Cataclysm maps show as Coming Soon and the 12 Pandaria slots remain locked placeholders.",
            None,
        ),
        (
            "How do Heroic I-V and Mythic unlock?",
            "Difficulty tiers unlock per zone and per hero: winning Normal in a zone opens Heroic I for that hero in that zone, continuing step by step through Heroic V up to Mythic.",
            None,
        ),
        (
            "What is the difference between a Rift Portal and a Goblin Treasury portal?",
            "Rift Portals require collecting 4 unmarked rift crystals scattered on the map and summon a stronger cross-zone boss that can drop Epic or Legendary gear. Goblin Treasury portals are gold portals between bosses where catching fleeing goblins pays bonus gold and rift bar progress.",
            None,
        ),
        (
            "What is the single-hit damage cap on Heroic and Mythic?",
            "Introduced in Patch v0.8.29, no single hit from Heroic I through Mythic can exceed 90% of your max HP at 20% Damage Reduction or 45% of your max HP at the 60% DR cap. Multi-hits together and Endless mode remain uncapped.",
            None,
        ),
    ]

    main_html = f"""<main class="wrap" id="main">
<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
<header class="article-head">
  <span class="tag">Zones &amp; Mythic &middot; Patch {escape(ver)}</span>
  <h1>Azeroth Survivors Reborn Zones, Bosses &amp; Mythic Guide ({m['n_zones']} Zones)</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)} &middot; Official zones.json ({m['n_zones']} playable / {m['n_bosses']} bosses)</p>
  <div class="answer">
    <p>Filter all <strong>{m['n_zones']} playable campaign zones</strong> ({m['n_bosses']} bosses) across Classic, TBC, and WotLK below. Clearing each zone&#39;s 5th boss unlocks the next zone account-wide; Heroic I&ndash;V and Mythic unlock per zone per hero.</p>
  </div>
</header>
<div class="article-layout">
  <aside class="toc" aria-label="On this page"><strong>On this page</strong>
    <a href="#zones-db">36 Playable Zones</a>
    <a href="#difficulties">7 Difficulty Tiers &amp; Affixes</a>
    <a href="#modes">6 Game Modes &amp; Challenges</a>
    <a href="#upcoming">Cataclysm &amp; Special Zones</a>
    <a href="#faq">FAQ</a>
  </aside>
  <article class="prose">
    <section id="zones-db" data-azr-filter data-slug-param="zone">
      <h2>All {m['n_zones']} Playable Campaign Zones &amp; {m['n_bosses']} Bosses</h2>
      <div class="tool-panel">
        <div class="filter-bar">
          <div class="filter-field"><label for="zn-q">Search zone or boss name</label><input id="zn-q" type="search" placeholder="e.g. Lich King, Illidan, Karazhan, Hogger" data-filter-search></div>
          <div class="filter-field"><label for="zn-w">Expansion</label><select id="zn-w" data-filter-key="world" data-param="world"><option value="all">All 3 worlds ({m['n_zones']})</option><option value="Classic">Classic (12)</option><option value="The Burning Crusade">The Burning Crusade (12)</option><option value="Wrath of the Lich King">Wrath of the Lich King (12)</option></select></div>
          <div class="filter-field"><label for="zn-st">Arena Type</label><select id="zn-st" data-filter-key="staged"><option value="all">All layouts</option><option value="staged">Staged multi-arena (4)</option><option value="single">Single arena (32)</option></select></div>
          <div class="filter-field"><label for="zn-sort">Sort</label><select id="zn-sort" data-sort-select><option value="order-asc">Campaign order (1&ndash;{m['n_zones']})</option><option value="gold-desc">Gold factor (high to low)</option><option value="name-asc">Zone name (A&ndash;Z)</option></select></div>
          <button type="button" class="btn btn-ghost" data-reset-filter>Reset</button>
        </div>
        <p class="tool-status" data-filter-status aria-live="polite">Showing {m['n_zones']} of {m['n_zones']} entries</p>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="36 playable campaign zones">
        <table>
          <thead><tr><th>Zone</th><th>Expansion</th><th>Final Boss (Base)</th><th>5-Boss Sequence</th><th>Arenas</th><th>Gold</th></tr></thead>
          <tbody>
            {"".join(zrows)}
            <tr data-empty-row hidden><td colspan="6">No playable zones match your filter. Click Reset to show all {m['n_zones']} zones.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="difficulties">
      <h2>7 Difficulty Tiers, Single-Hit Cap &amp; Weekly Affixes</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Difficulty tiers table">
        <table>
          <thead><tr><th>Tier</th><th>Rating Base</th><th>Key Modifiers Added</th></tr></thead>
          <tbody>
            <tr><td><strong>Normal</strong></td><td>100</td><td>Standard horde and 5-boss chain; clears unlock next zone and hero classes.</td></tr>
            <tr><td><strong>Heroic I</strong></td><td>200</td><td>Shorter boss ground warnings, predictive aimed skills, elites spawn in pairs, single-hit cap activates (90% max HP at 20% DR down to 45% at 60% DR).</td></tr>
            <tr><td><strong>Heroic II</strong></td><td>250</td><td>Relentless (shorter boss cooldowns) and Wardens (lairs refill faster, stronger guardians).</td></tr>
            <tr><td><strong>Heroic III</strong></td><td>300</td><td>Lean Purse (fewer free rerolls, pricier caches) + <strong>1 weekly horde affix</strong>.</td></tr>
            <tr><td><strong>Heroic IV</strong></td><td>400</td><td>Old Mechanics (boss towers &amp; gazes return) + Unforgiving (ground attacks hit harder).</td></tr>
            <tr><td><strong>Heroic V</strong></td><td>500</td><td>Withering (healing cut), Council (final boss brings an earlier boss), + <strong>2nd weekly affix</strong>.</td></tr>
            <tr><td><strong>Mythic</strong></td><td>600</td><td>Strongest Relentless/Withering (heals cut to 30%)/full-HP Council; v0.8.29 trimmed Mythic enemy damage by 20%. Best loot and highest Rating points.</td></tr>
          </tbody>
        </table>
      </div>
      <p><strong>Weekly Horde Affixes (Heroic III+):</strong> <strong>Bolstering</strong> (slain enemies buff nearby foes), <strong>Volcanic</strong> (ground erupts under you every 10s), and <strong>Explosive</strong> (destroy spawned orbs before detonation).</p>
    </section>

    <section id="modes">
      <h2>6 Playable Game Modes &amp; 8 Run Challenges</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Game modes table">
        <table>
          <thead><tr><th>Mode</th><th>Players</th><th>Leaderboards</th><th>How It Plays</th></tr></thead>
          <tbody>
            <tr><td><strong>Campaign</strong></td><td>1&ndash;5</td><td>Yes</td><td>Standard {m['n_zones']}-zone progression with Heroic/Mythic tiers, Endless continuation, expansion Relic drops from final bosses, and v0.8.30 early-leave loot retention.</td></tr>
            <tr><td><strong>Swarm</strong></td><td>1&ndash;5</td><td>No</td><td>Much denser, frailer hordes and faster level-ups across campaign zones.</td></tr>
            <tr><td><strong>Warband</strong></td><td>2&ndash;10</td><td>No</td><td>Two 5-hero raid groups tackling scaled hordes together.</td></tr>
            <tr><td><strong>Proving Grounds</strong></td><td>1</td><td>No</td><td>Free sandbox with immortal pullable/knockback dummies (v0.8.30), custom enemy HP/damage &amp; pull-radius rings, unlimited legendaries/spells, and Simulation tab.</td></tr>
            <tr><td><strong>Daily Challenge</strong></td><td>1</td><td>Daily Board</td><td>Resets 00:00 UTC; identical hero, zone, affix, and card offers for everyone (no gear/talents; first run counts).</td></tr>
            <tr><td><strong>Hub</strong></td><td>Up to 16</td><td>No</td><td>Social square (Dalaran &amp; 7 other spots) with emotes, wardrobe keepers, and dummies; no combat timer.</td></tr>
          </tbody>
        </table>
      </div>
      <p><strong>Opt-In Run Challenges</strong> (raise gold &amp; XP per handicap, host-controlled in co-op): Hardcore, One Life, Speed Up, Half XP, Half Damage, Glass Cannon, No Healing (shields still work), and No Dash. In Patch v0.8.30, Goblin Treasury treasure goblins also display as green goblin heads (with edge arrows) on the minimap.</p>
    </section>

    <section id="upcoming">
      <h2>Special Modes &amp; Upcoming Expansion Zones ({m['n_upcoming']} Not Yet Playable)</h2>
      <div class="callout"><p><strong>Data boundary:</strong> Official <code>zones.json</code> contains {m['n_upcoming']} extra expansion rows beyond the {m['n_zones']} playable campaign zones: 12 <strong>Cataclysm</strong> zones ({escape(upcoming_names)}) currently marked <em>Coming soon</em> in-game, and 12 locked <strong>Pandaria</strong> placeholders. Standalone <strong>Endless</strong> and <strong>Boss Rush</strong> mode buttons are also marked Coming soon (post-victory Endless play already works). <strong>Rainbow Road (Beta)</strong> is a playable 4-player kart race mode, and <strong>Torghast</strong> tracks an 11-boss tower board.</p></div>
      {frame_fig(f"/assets/{GAME}/frames/kart-rainbow.webp", "In-game Rainbow Road Beta kart racing mode in Azeroth Survivors Reborn with boost pads and item boxes")}
    </section>

    {faq_section(faqs)}
    <section class="related-tasks" data-reg aria-label="Related guides"></section>
  </article>
</div>
</main>"""

    html = shell_page(
        title=f"AzReborn Zones, {m['n_bosses']} Bosses & Mythic Guide ({m['n_zones']} Zones)",
        description=f"Search all {m['n_zones']} playable Azeroth Survivors Reborn zones and {m['n_bosses']} bosses with exact HP/damage, Heroic I-V & Mythic modifiers, affixes, and 6 game modes.",
        canonical=f"{SITE}{BASE}zones-and-bosses/",
        og_image=f"/assets/{GAME}/frames/zone-icc.webp",
        body_format="database",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=True,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_download_mods_saves(data: dict, m: dict):
    ver = data["meta"]["version"]
    faqs = [
        (
            "Is Azeroth Survivors Reborn safe to download despite Windows SmartScreen?",
            "Yes when downloaded directly from azreborn.com/download. Windows SmartScreen triggers 'Windows protected your PC' because the fan-made launcher does not have a paid code-signing certificate; verify the file with PowerShell Get-FileHash against the official SHA-256 checksums published on the download page.",
            None,
        ),
        (
            "Is there an Azeroth Survivors Reborn Android APK or iOS app?",
            "No. Any third-party Android APK is unofficial. Play on Android or iPhone directly in Chrome, Edge, or Safari at play.azreborn.com; Patch v0.8.29 overhauled phone browsers for full-screen landscape play.",
            None,
        ),
        (
            "Where is the Azeroth Survivors Reborn save file located and can I use a save editor or Cheat Engine?",
            "Local saves, cloud keys, and custom maps live in Saved Games\\Azeroth Survivors inside your Windows user folder (mods and settings live in UserData and WTF). Editing saves or using Cheat Engine triggers 'YOUR SAVE WAS CHANGED OUTSIDE THE GAME' and bans the account from leaderboards—use built-in Proving Grounds or Menu -> Mods instead.",
            None,
        ),
        (
            "Do AddOns and Mods work in the browser version?",
            "No. Both AddOns (such as Survivor UI and Survivor Plates) and content Mods (Menu -> Mods) are desktop-only features. Patch v0.8.29 also prevents addons from triggering dash, trinkets, or auto-restarting runs.",
            None,
        ),
    ]

    main_html = f"""<main class="wrap" id="main">
<nav class="crumbs" data-reg aria-label="Breadcrumb"></nav>
<header class="article-head">
  <span class="tag">Platform, Safety, Mods &amp; Saves &middot; Patch {escape(ver)}</span>
  <h1>Azeroth Survivors Reborn Download, Safety, Android, Mods &amp; Saves</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)} &middot; Official launcher, browser &amp; troubleshooting rules</p>
  <div class="answer">
    <p><strong>Official access:</strong> Download the free auto-updating launcher for <strong>Windows 10/11</strong>, <strong>macOS (Apple Silicon)</strong>, or <strong>Linux x86-64</strong> from <a href="https://azreborn.com/download" target="_blank" rel="noopener noreferrer">azreborn.com/download &#8599;</a>, or play instantly with zero install at <a href="https://play.azreborn.com/" target="_blank" rel="noopener noreferrer">play.azreborn.com &#8599;</a> (desktop &amp; mobile WebGPU browsers). There is <strong>no Android APK</strong>, and editing saves or running Cheat Engine bans accounts from leaderboards.</p>
  </div>
  <div class="table-wrap" tabindex="0" role="region" aria-label="Platform compatibility table">
    <table>
      <thead><tr><th>Platform</th><th>Status</th><th>Requirement</th><th>Cross-Platform Co-op</th><th>Mods &amp; AddOns</th></tr></thead>
      <tbody>
        <tr><td><strong>Windows 10 / 11</strong></td><td>Official Launcher</td><td><code>AzerothSurvivorsSetup.exe</code> (no admin rights)</td><td>Confirmed (Win + Browser)</td><td>Full (Mods + AddOns + FSR 3 Vulkan)</td></tr>
        <tr><td><strong>macOS</strong></td><td>Official Launcher</td><td>Apple Silicon only (<code>.dmg</code>; approve first launch in Privacy &amp; Security)</td><td>Confirmed</td><td>Desktop Mods &amp; AddOns</td></tr>
        <tr><td><strong>Linux</strong></td><td>Official Launcher</td><td>x86-64 with <code>glibc 2.35+</code> (<code>.tar.gz</code>)</td><td>Confirmed</td><td>Desktop Mods &amp; AddOns</td></tr>
        <tr><td><strong>Desktop Browser</strong></td><td>Official WebGPU</td><td>Chrome or Edge with WebGPU (<code>play.azreborn.com</code>)</td><td>Confirmed (with Windows)</td><td>Not supported</td></tr>
        <tr><td><strong>Android &amp; iPhone</strong></td><td>Mobile Browser Only</td><td>No native APK/App Store app; WebGPU Chrome/Safari (v0.8.29 full-screen HUD)</td><td>Confirmed</td><td>Not supported</td></tr>
      </tbody>
    </table>
  </div>
</header>
<div class="article-layout">
  <aside class="toc" aria-label="On this page"><strong>On this page</strong>
    <a href="#safety">Safe Download &amp; SmartScreen</a>
    <a href="#saves">Save Files &amp; Cheat Boundaries</a>
    <a href="#mods">Mods, AddOns &amp; GitHub SDK</a>
    <a href="#fixes">Quick Fixes</a>
    <a href="#faq">FAQ</a>
  </aside>
  <article class="prose">

    <section id="safety">
      <h2>Is Azeroth Survivors Reborn Safe to Download? (SmartScreen &amp; SHA-256)</h2>
      <ol>
        <li><strong>Why SmartScreen warns you:</strong> The free fan launcher does not carry a paid Authenticode certificate, so Windows displays <em>&ldquo;Windows protected your PC.&rdquo;</em> Click <strong>More info &rarr; Run anyway</strong> only after confirming the file came from <code>azreborn.com/download</code>.</li>
        <li><strong>Verify SHA-256 before running:</strong> Run <code>Get-FileHash AzerothSurvivorsSetup.exe</code> in PowerShell and compare the output against the official SHA-256 hash listed on the download page.</li>
        <li><strong>Antivirus false positives after updates:</strong> Because launcher updates change unsigned binaries, Windows Defender occasionally quarantines a file right after a patch. Open <em>Windows Security &rarr; Virus &amp; threat protection &rarr; Protection history</em> to restore/allow the verified file.</li>
        <li><strong>Clean uninstall keeps your saves:</strong> Uninstall via <em>Settings &rarr; Apps &rarr; Azeroth Survivors</em>; cloud saves and your local <code>Saved Games\\Azeroth Survivors</code> folder stay intact.</li>
      </ol>
    </section>

    <section id="saves">
      <h2>Save File Location, Cloud Sync &amp; Save Editor / Cheat Engine Policy</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Save locations and cheat rules">
        <table>
          <thead><tr><th>Topic</th><th>Exact Rule / Path</th><th>Safe Action</th></tr></thead>
          <tbody>
            <tr><td><strong>Local Save Path (Windows)</strong></td><td><code>%USERPROFILE%\\Saved Games\\Azeroth Survivors</code></td><td>Back up this folder before reinstalling Windows; it holds hero saves, cloud key, and custom maps.</td></tr>
            <tr><td><strong>Mods &amp; Settings Path</strong></td><td><code>UserData\\</code> and <code>WTF\\</code> inside your install directory</td><td>Crash logs write to <code>UserData\\Diagnostics</code>; imported mods go in <code>UserData\\mods\\import\\</code>.</td></tr>
            <tr><td><strong>Cloud Sync / Cross-Device</strong></td><td>Enabled in <strong>ACCOUNT</strong> window; optional Discord link</td><td>Link the same Discord account on a second PC/browser to carry cloud progress and friends.</td></tr>
            <tr><td><strong>Save Editor / Cheat Engine / Trainer</strong></td><td>Detected by cloud integrity check (<em>&ldquo;YOUR SAVE WAS CHANGED OUTSIDE THE GAME&rdquo;</em>)</td><td><strong>Do not edit saves or memory</strong>&mdash;accounts are banned from leaderboards. Use <strong>Proving Grounds</strong> (free unlimited legendaries &amp; invincibility) or isolated <strong>Mods</strong> instead.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="mods">
      <h2>Installing Mods, AddOns &amp; Official GitHub SDK</h2>
      <p>Reborn separates UI <strong>AddOns</strong> (which include compatibility with original addons like <em>Survivor UI</em> and <em>Survivor Plates</em>) from TOML content <strong>Mods</strong> (which can add new classes, spells, bosses, and sandboxed Lua boss scripts while keeping an isolated local save that never touches official cloud progress).</p>
      <ol>
        <li><strong>Community Mods (in-game):</strong> Open <strong>MENU &rarr; Mods &rarr; GET MORE</strong> on desktop, review badges (<em>Modded</em> / <em>Scripts</em>), click <strong>Install</strong>, switch to <strong>INSTALLED &rarr; Choose</strong>, and restart the game.</li>
        <li><strong>Manual Folder Import:</strong> Drop a locked mod folder (containing <code>profile.json</code> with BLAKE3 hashes) into <code>UserData\\mods\\import\\</code>, press <strong>Import</strong> in <strong>MENU &rarr; Mods</strong>, choose it, and restart (up to 32 mods kept).</li>
        <li><strong>Official Modding SDK (GitHub):</strong> Grab starter profiles, content references, and releases from the official <a href="https://github.com/Syiana/azs-mods" target="_blank" rel="noopener noreferrer">Syiana/azs-mods GitHub repository &#8599;</a>.</li>
        <li><strong>Toggle AddOns safely:</strong> Open <strong>MENU &rarr; AddOns</strong> to disable misbehaving UI addons and restart without deleting folders.</li>
        <li><strong>Patch v0.8.30 mod engine additions:</strong> Content mods can now position companions/totems/set models in formation around the hero, swap companion forms after attack counts, pull or push enemies, teleport heroes or images to targets, tint/outline models, align flat runes/rings to slopes and stairs, and merge set projectiles on one damage-meter line.</li>
      </ol>
      {frame_fig(f"/assets/{GAME}/frames/shop-cosmetics.webp", "In-game Azeroth Survivors Reborn Shop window displaying account gold, wings, mounts, and cosmetic tabs")}
    </section>

    <section id="fixes">
      <h2>Quick Troubleshooting Table</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Common troubleshooting fixes">
        <table>
          <thead><tr><th>Symptom</th><th>Cause</th><th>Fix</th></tr></thead>
          <tbody>
            <tr><td><strong>Instant close on older Windows CPUs</strong></td><td>Legacy processor crash (e.g. Core 2 Quad)</td><td>Update to Patch v0.8.30 (28 Dec 2026), which fixed immediate launch crashes on older Windows CPUs.</td></tr>
            <tr><td><strong>1 FPS stuck on start (AMD GPU)</strong></td><td>Vulkan stall on specific AMD drivers</td><td>Update to v0.8.29 (auto-switches Vulkan/DX12 on stall) or set Graphics API manually under <em>Options &rarr; Video &rarr; General</em>.</td></tr>
            <tr><td><strong>&ldquo;Could not sign in&rdquo; at launch</strong></td><td>Local WoW private server/repack occupying port 3724 or 8085</td><td>Close the other server process and restart Azeroth Survivors Reborn.</td></tr>
            <tr><td><strong>Low FPS or heavy stutter</strong></td><td>Heavy lighting/water/fog presets</td><td>Lower Water Quality to Classic, set Painted Look &amp; Ambient Occlusion to 0%, keep Shorter View in Fog enabled, and disable Show Blood.</td></tr>
            <tr><td><strong>Launcher cannot reach update server</strong></td><td>ISP/router/antivirus web filter blocking download host</td><td>Test via phone hotspot or temporarily pause web-shield filtering, then relaunch.</td></tr>
            <tr><td><strong>Cyrillic / non-Latin boxes</strong></td><td>Friz Quadrata font lacks Cyrillic glyphs</td><td>Open <strong>MENU &rarr; Font</strong> and pick <strong>Auto</strong> or <strong>Prototype</strong>.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {faq_section(faqs)}
    <section class="related-tasks" data-reg aria-label="Related guides"></section>
  </article>
</div>
</main>"""

    html = shell_page(
        title="AzReborn Download, Safety, Android, Mods & Saves Guide",
        description=f"Download Azeroth Survivors Reborn v{ver} safely on Win/Mac/Linux/WebGPU, check Android mobile play, SHA-256 SmartScreen steps, save paths, Mods, and AddOns.",
        canonical=f"{SITE}{BASE}download-mods-and-saves/",
        og_image=f"/assets/{GAME}/frames/shop-cosmetics.webp",
        body_format="platform",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=True,
        has_tools=False,
    )
    return html, [(q, a) for q, a, _ in faqs]


def render_about(data: dict, m: dict, email: str) -> str:
    ver = data["meta"]["version"]
    chash = data["meta"]["data_content_hash"]
    main_html = f"""<main class="wrap" id="main">
<header class="article-head">
  <span class="tag">About This Section</span>
  <h1>About the Azeroth Survivors Reborn Guide</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Game baseline: Patch {escape(ver)}</p>
</header>
<article class="prose">
  <section id="independence">
    <h2>Unofficial Fan Guide Statement</h2>
    <p>This section at <code>megabonk.org/azreborn/</code> is an independent, unofficial fan guide published by <strong>Megabonk.org</strong>. It is not created by, endorsed by, or affiliated with the Azeroth Survivors Reborn development team, Aethus (creator of original Azeroth Survivors), or Blizzard Entertainment. World of Warcraft and Warcraft are trademarks of Blizzard Entertainment, Inc.</p>
  </section>
  <section id="methodology">
    <h2>Data Verification and Leaderboard Methodology</h2>
    <p>Class stats, {m['n_spells']} spells, {m['n_talents']} talents, {m['n_legends']} legendary amulets, {m['n_sets']} armor set bonuses, {m['n_jewelry']} rings/trinkets, {m['n_amulets']} general amulets, {m['n_caps']} stat caps, and {m['n_zones']} playable campaign zones ({m['n_bosses']} bosses) are compiled directly from the official public JSON files published at <code>azreborn.com/data/v1/</code> (content hash <code>{escape(chash)}</code>, checked {DISPLAY_DATE} on Patch {escape(ver)}).</p>
    <p>Tier list placements and build recommendations combine those official patch rules with a {m['n_lb']}-run snapshot of live Solo Mythic Top 50 leaderboards sampled on {LEADERBOARD_DATE} across Elwynn Forest, Naxxramas, Shadowmoon Valley, and Icecrown Citadel (following the v0.8.25 board reset on 20 Dec 2026). The {m['n_upcoming']} Cataclysm and Pandaria records present in raw data files are explicitly separated as upcoming or placeholder zones rather than currently playable content.</p>
  </section>
  <section id="media-attribution">
    <h2>Visual Assets and Icon Attribution</h2>
    <p>In-game screenshots are sourced from public gameplay showcases published on <code>azreborn.com</code> and used for informational guide reference (game imagery &copy; Azeroth Survivors Reborn team / Blizzard Entertainment). Ability, class, item, and zone icons are localized WebP thumbnails matching the 3.3.5a icon identifiers referenced by the game&#39;s public data files. The frost compass mark is an original geometric emblem created for this guide section.</p>
  </section>
  <section id="corrections">
    <h2>Reporting Errors or Patch Changes</h2>
    <p>If a new patch changes a spell cooldown, set bonus, stat cap, or unlock requirement before our next update, email <a href="mailto:{escape(email)}">{escape(email)}</a> or visit our <a href="{BASE}contact/">Contact page</a>.</p>
  </section>
</article>
</main>"""
    return shell_page(
        title="About Azeroth Survivors Reborn Guide — Megabonk.org",
        description=f"Editorial methodology, Patch {ver} official JSON verification, 200-run Mythic snapshot scope, and non-affiliation notice for Megabonk.org's AzReborn guide.",
        canonical=f"{SITE}{BASE}about/",
        og_image=f"/assets/{GAME}/promo/hero-party-800.webp",
        body_format="other",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=False,
    )


def render_contact(data: dict, email: str) -> str:
    ver = data["meta"]["version"]
    main_html = f"""<main class="wrap" id="main">
<header class="article-head">
  <span class="tag">Contact</span>
  <h1>Contact the AzReborn Guide Editors</h1>
  <p class="meta">Megabonk.org &middot; Updated {DISPLAY_DATE} &middot; Patch {escape(ver)}</p>
</header>
<article class="prose">
  <section id="email-channel">
    <h2>Guide Corrections and Patch Feedback</h2>
    <p>Reach the Megabonk.org editorial team at <strong><a href="mailto:{escape(email)}">{escape(email)}</a></strong>.</p>
    <p>Helpful reports include: outdated Patch {escape(ver)} balance numbers, incorrect Legendary Amulet or set bonus effects, broken interactive table filters, or new Cataclysm/Season 3 content changes. Please include the page URL and the exact spell, class, or zone name.</p>
  </section>
  <section id="official-support">
    <h2>Game Accounts, Crashes, and Official Support</h2>
    <p>Megabonk.org cannot access game accounts, restore cloud saves, lift leaderboard bans, or fix launcher crashes. For in-game bugs, account recovery, or supporter Game Pass codes, contact the official Azeroth Survivors Reborn team via <a href="https://azreborn.com/contact" target="_blank" rel="noopener noreferrer">azreborn.com/contact &#8599;</a> or the official Discord server.</p>
    <p>Please do not email account tokens, Discord credentials, or personal files. See our <a href="/privacy-policy#{GAME}">Privacy Policy section</a> for details on how messages are handled.</p>
  </section>
</article>
</main>"""
    return shell_page(
        title="Contact — Azeroth Survivors Reborn Guide | Megabonk.org",
        description="Contact Megabonk.org editors to report outdated Azeroth Survivors Reborn patch data, build errors, or broken filters, and find official game support channels.",
        canonical=f"{SITE}{BASE}contact/",
        og_image=f"/assets/{GAME}/promo/hero-party-800.webp",
        body_format="other",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=False,
    )


def render_404(data: dict, m: dict) -> str:
    ver = data["meta"]["version"]
    main_html = f"""<main class="wrap" id="main">
<header class="article-head">
  <span class="tag">404 &middot; Page Not Found</span>
  <h1>AzReborn Guide Page Not Found</h1>
  <p class="meta">Megabonk.org &middot; Patch {escape(ver)} &middot; All {m['n_classes']} classes &amp; {m['n_zones']} zones</p>
  <div class="answer">
    <p>That Azeroth Survivors Reborn URL does not exist. Jump straight into one of our live Patch {escape(ver)} guides below.</p>
  </div>
</header>
<section class="related-tasks" aria-label="Popular AzReborn guides">
  <h2>Popular AzReborn Guides</h2>
  <div class="related-links">
    <a href="{BASE}">AzReborn Guide Home <span>&rarr;</span></a>
    <a href="{BASE}tier-list/">{m['n_classes']}-Class Tier List <span>&rarr;</span></a>
    <a href="{BASE}builds/">All {m['n_classes']} Class Builds <span>&rarr;</span></a>
    <a href="{BASE}unlock-classes/">Unlock DK, Monk &amp; DH <span>&rarr;</span></a>
    <a href="{BASE}items-and-sets/">{m['n_legends']} Legends &amp; {m['n_sets']} Sets <span>&rarr;</span></a>
    <a href="{BASE}zones-and-bosses/">{m['n_zones']} Zones &amp; {m['n_bosses']} Bosses <span>&rarr;</span></a>
  </div>
</section>
</main>"""
    return shell_page(
        title="Page Not Found — Azeroth Survivors Reborn Guide",
        description="The requested Azeroth Survivors Reborn guide page could not be found. Browse our tier list, builds, class unlocks, legends database, and zones guide.",
        canonical=f"{SITE}{BASE}404",
        og_image=f"/assets/{GAME}/promo/hero-party-800.webp",
        body_format="other",
        body_classes="azr-theme azr-guide guide-layout",
        main_html=main_html,
        is_ordinary=False,
        robots="noindex, follow",
    )


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    outputs = {}
    faqs = {}

    outputs[f"{GAME}/index.html"], faqs[f"{GAME}/index.html"] = render_hub(data, m)
    outputs[f"{GAME}/tier-list/index.html"], faqs[f"{GAME}/tier-list/index.html"] = render_tier_list(data, m)
    outputs[f"{GAME}/builds/index.html"], faqs[f"{GAME}/builds/index.html"] = render_builds(data, m)
    outputs[f"{GAME}/unlock-classes/index.html"], faqs[f"{GAME}/unlock-classes/index.html"] = render_unlock_classes(data, m)
    outputs[f"{GAME}/items-and-sets/index.html"], faqs[f"{GAME}/items-and-sets/index.html"] = render_items_and_sets(data, m)
    outputs[f"{GAME}/zones-and-bosses/index.html"], faqs[f"{GAME}/zones-and-bosses/index.html"] = render_zones_and_bosses(data, m)
    outputs[f"{GAME}/download-mods-and-saves/index.html"], faqs[f"{GAME}/download-mods-and-saves/index.html"] = render_download_mods_saves(data, m)
    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(data, email)
    outputs[f"{GAME}/404.html"] = render_404(data, m)
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    ver = data["meta"]["version"]
    return {
        "_note": "Azeroth Survivors Reborn (AzReborn) game-section page manifest. Derived from data/azreborn-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Azeroth Survivors Reborn",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "tier", "label": "Tier List"},
            {"id": "builds", "label": "Builds"},
            {"id": "unlock", "label": "Unlock Classes"},
            {"id": "items", "label": "Items & Sets"},
            {"id": "zones", "label": "Zones & Mythic"},
            {"id": "setup", "label": "Download & Mods"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "tier-list",
            "builds",
            "unlock-classes",
            "items-and-sets",
            "zones-and-bosses",
        ],
        "footer": {
            "tagline": f"Patch {ver} guide for Azeroth Survivors Reborn (AzReborn): {m['n_classes']} classes, {m['n_legends']} legends, {m['n_sets']} set bonuses, and {m['n_zones']} playable zones.",
            "disclaimer": "Unofficial fan guide by Megabonk.org. Not affiliated with Azeroth Survivors Reborn, Aethus, or Blizzard Entertainment.",
            "version": f"Patch {ver} ({data['meta']['version_date']})",
            "columns": [
                {
                    "label": "Classes & Builds",
                    "sections": [],
                    "links": [
                        {"label": f"12-Class Tier List ({m['n_classes']})", "href": f"{BASE}tier-list/"},
                        {"label": f"All {m['n_classes']} Class Builds", "href": f"{BASE}builds/"},
                        {"label": "Unlock DK, Monk & DH", "href": f"{BASE}unlock-classes/"},
                        {"label": "52-Point & Stat-Cap Checker", "href": f"{BASE}builds/#cap-checker"},
                    ],
                },
                {
                    "label": "Databases & Setup",
                    "sections": [],
                    "links": [
                        {"label": f"{m['n_legends']} Legends & {m['n_sets']} Sets", "href": f"{BASE}items-and-sets/"},
                        {"label": f"{m['n_zones']} Zones & {m['n_bosses']} Bosses", "href": f"{BASE}zones-and-bosses/"},
                        {"label": "Download, Mods & Saves", "href": f"{BASE}download-mods-and-saves/"},
                        {"label": f"All {m['n_caps']} Hard Stat Caps", "href": f"{BASE}items-and-sets/#stat-caps"},
                    ],
                },
            ],
            "official": [
                {"label": "Official Site (azreborn.com)", "href": "https://azreborn.com/"},
                {"label": "Play in Browser (WebGPU)", "href": "https://play.azreborn.com/"},
                {"label": "Official Discord", "href": "https://discord.gg/PAkjPpryPP"},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/#more-games"},
            ],
        },
        "pages": [
            {"slug": "", "title": "AzReborn Guide & Wiki", "section": "home", "updated": BUILD_DATE},
            {"slug": "tier-list", "title": "Tier List", "section": "tier", "footer": True, "updated": BUILD_DATE, "related": ["builds", "unlock-classes", "items-and-sets"]},
            {"slug": "builds", "title": "Builds", "section": "builds", "footer": True, "updated": BUILD_DATE, "related": ["tier-list", "items-and-sets", "unlock-classes"]},
            {"slug": "unlock-classes", "title": "Unlock Classes", "section": "unlock", "footer": True, "updated": INITIAL_BUILD_DATE, "related": ["zones-and-bosses", "builds", "tier-list"]},
            {"slug": "items-and-sets", "title": "Items & Sets", "section": "items", "footer": True, "updated": BUILD_DATE, "related": ["builds", "tier-list", "zones-and-bosses"]},
            {"slug": "zones-and-bosses", "title": "Zones & Mythic", "section": "zones", "footer": True, "updated": BUILD_DATE, "related": ["unlock-classes", "tier-list", "builds"]},
            {"slug": "download-mods-and-saves", "title": "Download, Mods & Saves", "section": "setup", "footer": True, "updated": BUILD_DATE, "related": ["unlock-classes", "builds", "zones-and-bosses"]},
            {"slug": "about", "title": "About AzReborn Guide", "section": "about", "plain": True, "updated": BUILD_DATE},
            {"slug": "contact", "title": "Contact — AzReborn Guide", "section": "about", "plain": True, "updated": INITIAL_BUILD_DATE},
        ],
    }


def discovery_summary(data: dict, m: dict) -> str:
    return (
        f"Patch {data['meta']['version']} AzReborn wiki: {m['n_classes']}-class Mythic tier list, "
        f"all {m['n_classes']} builds, DK/Monk/DH unlocks, {m['n_legends']} legends, {m['n_sets']} sets, and {m['n_zones']} zones."
    )


def sync_404_shell_html(hub_html: str, html_404: str) -> str:
    m_hdr = re.search(r"<header class=\"top\">.*?</header>", hub_html, re.S)
    m_ftr = re.search(r"<footer class=\"site-footer\"[^>]*>.*?</footer>", hub_html, re.S)
    if not m_hdr or not m_ftr:
        raise RuntimeError("Missing header/footer in hub HTML for 404 sync")
    clean_hdr = re.sub(r'\s+aria-current="page"', "", m_hdr.group(0))
    out, n1 = re.subn(r"<header class=\"top\">.*?</header>", lambda _: clean_hdr, html_404, count=1, flags=re.S)
    out, n2 = re.subn(r"<footer class=\"site-footer\"[^>]*>.*?</footer>", lambda _: m_ftr.group(0), out, count=1, flags=re.S)
    if n1 != 1 or n2 != 1:
        raise RuntimeError("Failed syncing 404 header/footer shell")
    return out


def sync_integrations():
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/tier-list/index.html",
        f"{GAME}/builds/index.html",
        f"{GAME}/unlock-classes/index.html",
        f"{GAME}/items-and-sets/index.html",
        f"{GAME}/zones-and-bosses/index.html",
        f"{GAME}/download-mods-and-saves/index.html",
    ]
    tool_pages = [
        f"{GAME}/tier-list/index.html",
        f"{GAME}/builds/index.html",
        f"{GAME}/items-and-sets/index.html",
        f"{GAME}/zones-and-bosses/index.html",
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
        "authorization": f"{INITIAL_BUILD_DATE} AZR-EXEC local read-only table filters, 12-class build switcher, and 52-point/stat-cap checker for Azeroth Survivors Reborn; zero network or storage.",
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
    if not cur_rev or cur_rev < INITIAL_BUILD_DATE:
        obj["review_date"] = INITIAL_BUILD_DATE
    cur_ref = str(obj.get("change_reference", ""))
    cur_ref_date = cur_ref[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", cur_ref) else ""
    if not cur_ref_date or cur_ref_date < INITIAL_BUILD_DATE:
        obj["change_reference"] = f"{INITIAL_BUILD_DATE} AZR-EXEC: add Azeroth Survivors Reborn (AzReborn) GAME_HUB (7 ordinary NitroPay Site 2373 + 4 local tools.js; About/Contact/404 0 ads)."
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy():
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Azeroth Survivors Reborn (AzReborn) tools and local filters</h2>'
        '<p>Updated 25 Dec 2026. The Azeroth Survivors Reborn class tier filter, 12-class build switcher, 52-point talent and stat-cap checker, legendary amulet and set bonus filters, and 36-zone boss search run locally in your browser in memory only. '
        'Optional URL parameters such as ?class=, ?tier=, ?spell=, ?world=, or ?zone= pre-select local rows without storing personal data, writing browser storage, or connecting to azreborn.com or Discord accounts. '
        'Ordinary AzReborn guide pages inherit Megabonk.org\'s site-wide NitroPay advertising (Site 2373), Google Analytics, and Umami analytics services described above; section About, Contact, and 404 pages carry no advertising. '
        'External links to azreborn.com, play.azreborn.com, GitHub, and Discord open third-party platforms governed by their own privacy policies.</p>'
    )
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed to update AzReborn block in privacy-policy.html")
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
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}builds/",
        f"{SITE}{BASE}unlock-classes/",
        f"{SITE}{BASE}items-and-sets/",
        f"{SITE}{BASE}zones-and-bosses/",
        f"{SITE}{BASE}download-mods-and-saves/",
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
    w, h = image_dims(f"/assets/{GAME}/promo/hero-party-800.webp")
    entry = {
        "id": GAME,
        "name": "Azeroth Survivors Reborn",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Five Azeroth Survivors Reborn heroes wearing endgame armor sets and wings in the co-op lobby",
        "summary": discovery_summary(data, m),
        "credit": "Official gameplay imagery © Azeroth Survivors Reborn team / Blizzard Entertainment.",
        "action": "12-class wiki",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": data["meta"]["official_site"],
        "host": "azreborn.com · official site",
        "original_image": f"/assets/{GAME}/promo/hero-party-800.webp",
    }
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
            if grp.get("id") == "warcraft":
                ids = list(dict.fromkeys(grp.get("ids", [])))
                if GAME not in ids:
                    ids.append(GAME)
                grp["ids"] = ids
                break
        write_preserving_eol(gp, json.dumps(gobj, indent=2, ensure_ascii=False) + "\n")


def sync_game_seo(faqs_by_rel: dict, html_by_rel=None, apply_edit: bool = True):
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    if isinstance(pages_map, dict):
        all_rel = [
            f"{GAME}/index.html",
            f"{GAME}/tier-list/index.html",
            f"{GAME}/builds/index.html",
            f"{GAME}/unlock-classes/index.html",
            f"{GAME}/items-and-sets/index.html",
            f"{GAME}/zones-and-bosses/index.html",
            f"{GAME}/download-mods-and-saves/index.html",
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
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_azreborn.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "No equivalent translated page.",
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


def self_test():
    """Explicit exception-raising mutation & integrity tests (00 §0.2)."""
    data = load_data()
    email = load_contact_email()
    outputs, _faqs, m0 = render_all(data, email)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    for rel, html_s in outputs.items():
        must("<figcaption" not in html_s, f"unreviewed figcaption in {rel}")
        id_list = re.findall(r'(?<![A-Za-z0-9_-])id="([^"]+)"', html_s)
        dupes = sorted({i for i in id_list if id_list.count(i) > 1})
        must(not dupes, f"duplicate DOM id(s) {dupes} in {rel}")
        ids = set(id_list)
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page anchor #{frag} in {rel}")

    # Minus-1 mutation assertions across classes, legends, sets, playable_zones, jewelry
    mut = copy.deepcopy(data)
    mut["classes"] = mut["classes"][:-1]
    mut["classes"][0]["mythic_count"] = max(0, int(mut["classes"][0]["mythic_count"]) - 1)
    mut["legends"] = mut["legends"][:-1]
    mut["set_bonuses"] = mut["set_bonuses"][:-1]
    mut["playable_zones"] = mut["playable_zones"][:-1]
    mut["jewelry"] = mut["jewelry"][:-1]
    mut_out, _, m1 = render_all(mut, email)

    must(m1["n_classes"] == m0["n_classes"] - 1, "classes mutation setup")
    want_s = sum(int(c["mythic_count"]) for c in mut["classes"] if c["tier"] == "S")
    must(f"({want_s} of {m1['n_lb']}" in mut_out[f"{GAME}/tier-list/index.html"], "tier-list S-tier sum hardcoded")
    must(f"all {m1['n_classes']} classes" in mut_out[f"{GAME}/index.html"].lower(), "hub hardcoded class count")
    must(f"All {m1['n_classes']} Classes" in mut_out[f"{GAME}/tier-list/index.html"], "tier-list hardcoded class count")
    must(f"Showing {m1['n_legends']} of {m1['n_legends']} entries" in mut_out[f"{GAME}/items-and-sets/index.html"], "legends count hardcoded")
    must(f"Showing {m1['n_sets']} of {m1['n_sets']} entries" in mut_out[f"{GAME}/items-and-sets/index.html"], "sets count hardcoded")
    must(f"Showing {m1['n_zones']} of {m1['n_zones']} entries" in mut_out[f"{GAME}/zones-and-bosses/index.html"], "zones count hardcoded")
    must(f"{m1['n_bosses']} bosses" in mut_out[f"{GAME}/zones-and-bosses/index.html"].lower(), "bosses count hardcoded")
    must(f"{m1['n_legends']} Legends" in mut_out[f"{GAME}/404.html"], "404 hardcoded legends count")
    must(f"{m1['n_zones']} zones" in discovery_summary(mut, m1), "discovery summary hardcoded")

    import register_page
    mut_manifest = build_manifest_dict(mut, m1)
    mut_manifest["by"] = {p["slug"]: p for p in mut_manifest["pages"]}
    reg_hub = register_page.apply_page(mut_out[f"{GAME}/index.html"], mut_manifest, "")
    reg_404 = sync_404_shell_html(reg_hub, mut_out[f"{GAME}/404.html"])
    must(f"{m1['n_legends']} Legends &amp; {m1['n_sets']} Sets" in reg_404, "404 footer sync mutation failed")
    must('aria-current="page"' not in reg_404, "404 nav leaked aria-current")

    print("SELF-TEST PASS: dynamic counts, anchor integrity, unique IDs, zero-figcaption, and 404 shell sync verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
