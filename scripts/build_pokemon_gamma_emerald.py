"""Build the Pokémon Gamma Emerald game hub, 5 guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Game & guide data: data/pokemon-gamma-emerald-data.json
- Mystery Gift dual-clock codes: data/pokemon-gamma-emerald-codes.json
- Page manifest: data/pokemon-gamma-emerald-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json

Zero third-party dependencies (Python stdlib only) for clean CI and sandbox builds.
"""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import copy
import hashlib
import json
import re
import struct
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/pokemon-gamma-emerald/"
SITE = "https://megabonk.org"
GAME_SLUG = "pokemon-gamma-emerald"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
CHANGE_DATE = "2026-12-23"


def asset_hash(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path):
    """Read real pixel dimensions from local WebP/PNG file using Python stdlib only."""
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


def clean_html(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def load_data():
    return json.loads((ROOT / "data/pokemon-gamma-emerald-data.json").read_text(encoding="utf-8"))


def load_codes():
    return json.loads((ROOT / "data/pokemon-gamma-emerald-codes.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def fig(src, alt, eager=False, caption=""):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    return (
        f'<figure class="shot">'
        f'<img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">'
        f"</figure>"
    )


def icon_img(src, size=36, cls="pkm-icon"):
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{size}" height="{size}" alt="" loading="lazy">'


def parse_as_of(argv, codes_data):
    """Resolve effective UTC timestamp and UTC calendar date for dual-clock code filtering (00 §0.2 #8)."""
    if "--as-of-updated" in argv:
        iso = codes_data["updated"] + "T12:00:00+00:00"
        dt = datetime.fromisoformat(iso)
        return dt, dt.strftime("%Y-%m-%d")
    for i, a in enumerate(argv):
        if a == "--as-of" and i + 1 < len(argv):
            raw = argv[i + 1].strip()
            if len(raw) == 10:
                dt = datetime.fromisoformat(raw + "T12:00:00+00:00")
                return dt, raw
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            dt_utc = dt.astimezone(timezone.utc)
            return dt_utc, dt_utc.strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc)
    return now, now.strftime("%Y-%m-%d")


def evaluate_codes(codes_data, as_of_dt, as_of_date):
    """Filter Mystery Gift codes using UTC added lower bound, explicit expires_at upper bound, build_scope, and review_by."""
    reported_ea = []
    legacy_demo = []
    expired = []
    needs_review = []
    for item in codes_data.get("codes", []):
        added = item.get("added", "1970-01-01")
        if added > as_of_date:
            continue
        exp_raw = item.get("expires_at")
        is_expired = False
        if exp_raw:
            exp_dt = datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            if exp_dt.astimezone(timezone.utc) <= as_of_dt:
                is_expired = True
        if is_expired:
            expired.append(item)
            continue
        scope = item.get("build_scope", "early_access")
        if scope == "legacy_demo":
            legacy_demo.append(item)
        else:
            reported_ea.append(item)
            rev = item.get("review_by")
            if rev and as_of_date > rev:
                needs_review.append(item["code"])
    return {
        "reported_ea": reported_ea,
        "legacy_demo": legacy_demo,
        "expired": expired,
        "needs_review": needs_review,
        "as_of_date": as_of_date,
        "checked_date": codes_data["updated"],
        "is_replay": as_of_date != codes_data["updated"],
    }


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def toc_bar(items):
    links = "".join(f'<a href="#{escape(anchor, quote=True)}">{escape(label)}</a>' for anchor, label in items)
    return f'<nav class="toc-bar" aria-label="On this page">{links}</nav>'


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash("assets/pokemon-gamma-emerald/theme.css")
    hub_v = asset_hash("assets/pokemon-gamma-emerald/hub.css") if home else ""
    tools_v = asset_hash("assets/pokemon-gamma-emerald/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "pge-theme guide-layout " + ("pge-hub" if home else "pge-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/pokemon-gamma-emerald/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/pokemon-gamma-emerald/tools.js?v={tools_v}"></script>' if tools else ""
    canon_tag = f'<link rel="canonical" href="{SITE}{route}">'
    og_url_tag = f'<meta property="og:url" content="{SITE}{route}">'
    main_body = main_html if (home or trust or error) else f'<article id="guide">{main_html}</article>'

    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'{canon_tag}'
        f'{robots}'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'{og_url_tag}'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/assets/pokemon-gamma-emerald/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/pokemon-gamma-emerald/favicon.svg">'
        f'<link rel="icon" type="image/png" sizes="64x64" href="/assets/pokemon-gamma-emerald/favicon-64.png">'
        f'<link rel="apple-touch-icon" href="/assets/pokemon-gamma-emerald/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/pokemon-gamma-emerald/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/pokemon-gamma-emerald/logo.svg" width="38" height="38" alt="">'
        f'<span class="brand-text">'
        f'<span class="brand-name">Pokémon Gamma Emerald</span>'
        f'<span class="brand-sub">Early Access Guide &amp; Wiki</span>'
        f'</span></a>'
        f'<nav class="desktop-nav" aria-label="Section navigation"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation"></nav></details>'
        f'</div></header>'
        f'<main id="main">{main_body}</main>'
        f'<footer class="site-footer"></footer>'
        f'</body></html>'
    )
    return clean_html(html)


def build_home(data, codes_eval):
    n_ea = len(codes_eval["reported_ea"])
    n_demo = len(codes_eval["legacy_demo"])
    n_platforms = len(data["platforms"])
    n_gyms = len(data["gyms"])
    n_secrets = len(data["secrets"])
    n_fixes = len(data["fixes"])
    n_picks = len(data["early_team_picks"])
    status_date = codes_eval["as_of_date"]
    gj_b = data["official_builds"][0]
    itch_b = data["official_builds"][1]

    hero_w, hero_h = image_dims("/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-1280.webp")

    entries = [
        (
            "Featured · Setup",
            "Download, Steam Deck & Android Guide",
            f"Game Jolt {gj_b['version']} ({gj_b['filename']}) vs itch.io {itch_b['version']} ({itch_b['filename']}), {n_platforms}-platform matrix, and Proton setup.",
            f"{BASE}download-and-platforms/",
            "/assets/pokemon-gamma-emerald/thumbs/thumb-download.webp",
            True,
        ),
        (
            f"Featured · {n_ea} Reported EA Codes",
            "Mystery Gift Codes & Cheat Rules",
            f"Copy {n_ea} community-reported Early Access Mystery Gift codes (verify at Pokémon Center 2F), {n_demo} legacy demo record, and GBA cheat limits.",
            f"{BASE}codes/",
            "/assets/pokemon-gamma-emerald/thumbs/thumb-codes.webp",
            True,
        ),
        (
            f"{n_fixes} Fixes · UE5",
            "Crash, Fatal Error & Save Fixes",
            "First-boot shader black screens, community crash workarounds, single-peripheral controller rule, and Saved folder paths.",
            f"{BASE}crash-and-save-fixes/",
            "/assets/pokemon-gamma-emerald/thumbs/thumb-fixes.webp",
            False,
        ),
        (
            f"{n_secrets} Secrets · Map",
            "Mysterious Flower, Mew & Ralts",
            "Community-reported Mysterious Flower & Mew hunts, Route 102 Ralts, official automatic HMs, Daycare, and 2F Rematches.",
            f"{BASE}secrets-and-locations/",
            "/assets/pokemon-gamma-emerald/thumbs/thumb-secrets.webp",
            False,
        ),
        (
            f"{n_gyms} Gyms · {n_picks} Picks",
            "Beginner Guide & Best EA Team",
            "First 30 minutes checklist, Mudkip vs Treecko vs Torchic for all 3 Early Access Gyms, TM Change Move screen, and post-EA Rematches.",
            f"{BASE}beginners-guide-and-best-team/",
            "/assets/pokemon-gamma-emerald/thumbs/thumb-beginner.webp",
            False,
        ),
        (
            "Controls · Spec",
            "Official Controls & Hardware Specs",
            "Full Keyboard vs Controller bindings, single-peripheral rule, and Windows 10/11 64-bit RAM/GPU requirements.",
            f"{BASE}crash-and-save-fixes/#controls",
            "/assets/pokemon-gamma-emerald/thumbs/thumb-fixes.webp",
            False,
        ),
    ]
    entry_cards = []
    for kicker, title, desc, href, thumb, feat in entries:
        fcls = " featured" if feat else ""
        entry_cards.append(
            f'<a class="pge-entry-card{fcls}" href="{escape(href, quote=True)}">'
            f'<img class="pge-entry-thumb" src="{escape(thumb, quote=True)}" width="64" height="64" alt="" loading="eager">'
            f'<span class="pge-entry-body">'
            f'<span class="pge-entry-kicker">{escape(kicker)}</span>'
            f'<span class="pge-entry-title">{escape(title)}</span>'
            f'<span class="pge-entry-desc">{escape(desc)}</span>'
            f'</span></a>'
        )

    if codes_eval["reported_ea"]:
        code_items = "".join(
            f'<li><div class="preview-mini-left">{icon_img(c["icon"], 34)}'
            f'<div><span class="code-pill">{escape(c["code"])}</span> <strong>{escape(c["reward"])}</strong></div></div>'
            f'<span class="badge badge-warn">Verify at 2F</span></li>'
            for c in codes_eval["reported_ea"]
        )
    else:
        code_items = '<li><span>No Early Access Mystery Gift codes recorded for this snapshot date. Check the full codes archive and Discord updates.</span></li>'

    gym_items = "".join(
        f'<li><div class="preview-mini-left">{icon_img(g["ace_icon"], 34)}'
        f'<div><strong>Gym {g["num"]}: {escape(g["leader"])}</strong> ({escape(g["city"])})<br>'
        f'<span style="font-size:0.86rem;color:var(--pge-muted)">{escape(g["type"])} · {escape(g["badge"])}</span></div></div>'
        f'<span class="badge badge-warn">EA Part 1</span></li>'
        for g in data["gyms"]
    )

    vs_rows = "".join(
        f'<tr><td><strong>{escape(r["feature"])}</strong></td><td>{escape(r["gamma"])}</td><td>{escape(r["vanilla"])}</td></tr>'
        for r in data["vs_emerald"]
    )

    faq_items = [
        (
            "Where can I safely download Pokémon Gamma Emerald Early Access?",
            f"Download the free Windows 64-bit build only from UndreamedPanic's official pages: Game Jolt hosts {gj_b['version']} ({gj_b['filename']}, {gj_b['size_label']}, extract with 7-Zip/WinRAR) and itch.io hosts {itch_b['version']} ({itch_b['filename']}, {itch_b['size_label']}, standard zip). Avoid the discontinued 2025 Demo page.",
        ),
        (
            "Can you play Pokémon Gamma Emerald on Android, iOS, or GBA emulators?",
            "No official Android, iOS, or mobile build exists because the Unreal Engine 5 minimum memory footprint exceeds standard phone limits. It is a standalone Windows .exe rather than a GBA ROM, so mGBA, Delta, and JoiPlay cannot run it.",
        ),
        (
            "How long is Pokémon Gamma Emerald Early Access and how many Gyms are in it?",
            f"Early Access covers the first third of Hoenn from Littleroot Town through Mauville City, offering roughly 3 to 6 hours of main story across {n_gyms} Gyms (Roxanne, Brawly, and Wattson) before hitting a development roadblock past Mauville.",
        ),
        (
            "Does Pokémon Gamma Emerald have multiplayer or trading?",
            "Yes. Early Access includes built-in peer-to-peer (P2P) trading for friends and shiny hunting. Separately, earning all 3 Early Access Badges (Stone, Knuckle, and Dynamo) unlocks Trainer Rematches on the 2nd floor of every Pokémon Center.",
        ),
        (
            "Does Pokémon Gamma Emerald have Mega Evolution or the Battle Frontier?",
            "Neither Mega Evolution nor the Battle Frontier is available inside Early Access Part 1, which stops after Mauville City. Combat uses Gen 6 Physical/Special split formulas with Single Battles only while the rest of Hoenn remains in development.",
        ),
        (
            "What Mystery Gift codes have been reported for Pokémon Gamma Emerald?",
            (
                f"As of {status_date}, {n_ea} community-reported Early Access codes are tracked ("
                + ", ".join(f'{c["code"]} for {c["reward"]}' for c in codes_eval["reported_ea"])
                + "), entered at the 2nd-floor Online Counter in any Pokémon Center. Live redemption on v1.13.x is unverified—test in-game and check Discord for new drops."
                if n_ea > 0
                else f"As of {status_date}, 0 Early Access Mystery Gift codes are recorded for this snapshot date."
            ),
        ),
        (
            "How do I fix startup black screens or Pure Virtual Function crashes?",
            "On first boot, wait several full minutes without closing the window while Unreal Engine 5 compiles shaders. For Pure Virtual Function errors (widely reported in the June 2025 Demo), try setting Shadow Quality and Texture Buffer to Low in title-screen Options, keeping Windows IME on English, and extracting the game outside protected Windows folders.",
        ),
        (
            "Is Pokémon Gamma Emerald free and safe to play on PC?",
            "Yes, it is a free fan project built from scratch in Unreal Engine 5 by UndreamedPanic. Always download directly from Game Jolt or itch.io rather than third-party repack mirrors.",
        ),
    ]

    main_html = (
        f'<section class="pge-hero">'
        f'<div class="pge-hero-bg"><img src="/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-1280.webp" width="{hero_w}" height="{hero_h}" loading="eager" alt="Sceptile and Swampert battling in a sunlit 2.5D Unreal Engine 5 forest in Pokémon Gamma Emerald"></div>'
        f'<div class="pge-hero-inner">'
        f'<div>'
        f'<span class="pge-eyebrow">Unofficial Fan Guide · Unreal Engine 5 HD-2D</span>'
        f'<h1>Pokémon Gamma Emerald Guide &amp; Wiki</h1>'
        f'<p class="pge-hero-sub">Complete Early Access reference for UndreamedPanic\'s standalone Hoenn remake: Game Jolt ({escape(gj_b["version"])}) &amp; itch.io ({escape(itch_b["version"])}) downloads, Steam Deck Proton setup, {n_ea} reported Mystery Gift codes, UE5 crash fixes, secrets, and 3-Gym teams.</p>'
        f'<div class="pge-status-strip">'
        f'<span>Windows 10/11 (64-bit) · Free</span>'
        f'<span>·</span>'
        f'<span>Early Access ({n_gyms} Gyms · 3–6 hrs)</span>'
        f'<span>·</span>'
        f'<span>Updated {escape(status_date)}</span>'
        f'</div>'
        f'<div class="pge-hero-cta">'
        f'<a class="pge-btn-primary" href="{BASE}download-and-platforms/">Download &amp; Deck</a>'
        f'<a class="pge-btn-secondary" href="{BASE}codes/">Codes ({n_ea} Reported)</a>'
        f'</div></div>'
        f'<aside class="pge-hero-snapshot" aria-label="Early Access quick facts">'
        f'<p class="pge-hero-snapshot-title">Early Access Snapshot</p>'
        f'<ul class="pge-snapshot-list">'
        f'<li><strong>Build Scope</strong><span>Littleroot → Mauville (1/3 Hoenn)</span></li>'
        f'<li><strong>Game Jolt</strong><span>{ext(gj_b["url"], gj_b["version"] + " · " + gj_b["filename"])}</span></li>'
        f'<li><strong>itch.io</strong><span>{ext(itch_b["url"], itch_b["version"] + " · zip")}</span></li>'
        f'<li><strong>EA Codes Tracked</strong><span>{n_ea} reported (verify at 2F)</span></li>'
        f'<li><strong>Multiplayer &amp; Post-EA</strong><span>P2P Trading · 2F Rematches (3 Badges)</span></li>'
        f'</ul></aside>'
        f'</div></section>'
        f'<div class="pge-container">'
        f'<section class="pge-entries-band" data-hub-entries aria-label="Core Pokémon Gamma Emerald guides">'
        f'<div class="pge-entries-grid">{"".join(entry_cards)}</div>'
        f'</section>'
        f'<section class="hub-band" id="live-preview">'
        f'<h2>Quick Data Preview: Reported EA Codes &amp; Early Access Gyms</h2>'
        f'<div class="preview-split">'
        f'<div class="preview-panel">'
        f'<h3>Reported EA Mystery Gift Codes ({n_ea} Tracked)</h3>'
        f'<p style="margin:0 0 10px;font-size:0.92rem;color:var(--pge-muted)">Community-reported for Early Access (status unverified on v1.13.x). Redeem at the 2nd-floor Online Counter inside any Pokémon Center.</p>'
        f'<ul class="preview-mini-list">{code_items}</ul>'
        f'<a class="preview-action" href="{BASE}codes/">Open full Mystery Gift tracker &amp; copy buttons →</a>'
        f'</div>'
        f'<div class="preview-panel">'
        f'<h3>Early Access {n_gyms}-Gym Progression Cap</h3>'
        f'<p style="margin:0 0 10px;font-size:0.92rem;color:var(--pge-muted)">Collecting all {n_gyms} Badges unlocks 2F Pokémon Center Trainer Rematches; P2P Trading is built into Early Access separately.</p>'
        f'<ul class="preview-mini-list">{gym_items}</ul>'
        f'<a class="preview-action" href="{BASE}beginners-guide-and-best-team/#gyms">View best starter &amp; {n_picks}-pick EA team filter →</a>'
        f'</div></div></section>'
        f'<section class="hub-band" id="vs-emerald">'
        f'<h2>Pokémon Gamma Emerald vs Original GBA Emerald</h2>'
        f'<p>Gamma Emerald is rebuilt from scratch in Unreal Engine 5 rather than patched over a Game Boy Advance ROM. These {len(data["vs_emerald"])} core differences change how you install, teach TMs, clear HM obstacles, and reset encounters.</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>System</th><th>Pokémon Gamma Emerald (Early Access)</th><th>Original GBA Emerald</th></tr></thead>'
        f'<tbody>{vs_rows}</tbody></table></div>'
        f'</section>'
        f'<section class="hub-band" id="updates">'
        f'<h2>Latest Updates &amp; Roadmap</h2>'
        f'<ul class="updates-list">'
        f'<li><span class="updates-date">{escape(data["gj_modified_date"])}</span><span>Game Jolt Early Access listing updated ({ext(gj_b["url"], "Game Jolt " + gj_b["version"])}, <code>{escape(gj_b["filename"])}</code>); itch.io hosts {escape(itch_b["version"])} (<code>{escape(itch_b["filename"])}</code>).</span></li>'
        f'<li><span class="updates-date">{escape(data["updated"])}</span><span>Published all 5 core Early Access guides covering <a href="{BASE}download-and-platforms/">{n_platforms} platforms</a>, <a href="{BASE}codes/">{n_ea} reported EA codes</a>, <a href="{BASE}crash-and-save-fixes/">{n_fixes} crash fixes</a>, <a href="{BASE}secrets-and-locations/">{n_secrets} secrets</a>, and <a href="{BASE}beginners-guide-and-best-team/">best 3-Gym teams</a>.</span></li>'
        f'<li><span class="updates-date">{escape(data["ea_release_date"])}</span><span>Official Early Access launch (Littleroot Town through Mauville City) replacing the unsupported 2025 Demo build. Next announced milestones: areas past Mauville, expanded National Dex, and localization.</span></li>'
        f'</ul></section>'
        f'{faq_section(faq_items)}'
        f'</div>'
    )

    title = "Pokémon Gamma Emerald Guide & Wiki: Download, Codes & Fixes"
    desc = (
        f"Unofficial Pokémon Gamma Emerald Early Access guide: Game Jolt {gj_b['version']} & itch.io {itch_b['version']} downloads, "
        f"{n_platforms}-platform & Steam Deck matrix, {n_ea} reported Mystery Gift codes, UE5 fixes, and 3-Gym teams."
    )
    html = shell(
        BASE,
        title,
        desc,
        main_html,
        "/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-800.webp",
        fmt="hub",
        home=True,
    )
    return html, [q for q, _ in faq_items]


def build_download_platforms(data):
    n_plat = len(data["platforms"])
    gj_b = data["official_builds"][0]
    itch_b = data["official_builds"][1]

    build_rows = "".join(
        f'<tr>'
        f'<td><strong>{ext(b["url"], b["host"])}</strong></td>'
        f'<td>{escape(b["version"])}</td>'
        f'<td><code>{escape(b["filename"])}</code></td>'
        f'<td>{escape(b["size_label"])}</td>'
        f'<td>{escape(b["extract_tool"])}</td></tr>'
        for b in data["official_builds"]
    )

    rows = []
    for p in data["platforms"]:
        st = p["status"]
        if "Official" in st and "Not" not in st:
            bcls, st_key = "badge-ok", "official"
        elif "Community" in st or "Workaround" in st:
            bcls, st_key = "badge-warn", "workaround"
        else:
            bcls, st_key = "badge-no", "unsupported"
        rows.append(
            f'<tr data-slug="{escape(p["slug"], quote=True)}" data-support="{st_key}">'
            f'<td><strong>{escape(p["platform"])}</strong></td>'
            f'<td><span class="badge {bcls}">{escape(st)}</span></td>'
            f'<td>{escape(p["method"])}</td>'
            f'<td>{escape(p["notes"])}</td></tr>'
        )

    req_rows = "".join(
        f'<tr><td><strong>{escape(r["spec"])}</strong></td><td>{escape(r["minimum"])}</td><td>{escape(r["recommended"])}</td></tr>'
        for r in data["system_reqs"]
    )

    faq_items = [
        (
            "What is the difference between the Game Jolt and itch.io downloads?",
            f"Both are official UndreamedPanic releases, but their package format and listed build differ as of {data['updated']}: Game Jolt hosts {gj_b['version']} as {gj_b['filename']} ({gj_b['size_label']}, requires 7-Zip or WinRAR), whereas itch.io hosts {itch_b['version']} as {itch_b['filename']} ({itch_b['size_label']}, standard zip). Avoid the older discontinued 2025 Demo page on itch.io.",
        ),
        (
            "Why is there no Android APK or iPhone version of Gamma Emerald?",
            "UndreamedPanic explicitly confirmed there are no mobile builds because Unreal Engine 5's minimum RAM requirement exceeds what standard Android and iOS devices handle reliably. Any site advertising a native Android APK is unofficial.",
        ),
        (
            "How do I update Pokémon Gamma Emerald without losing my save file?",
            "Before extracting a newer Early Access archive, back up both C:\\Users\\<YourUsername>\\AppData\\Local\\PokemonEmerald\\Saved and the Saved folder inside your existing game directory, then extract the new build into a clean folder.",
        ),
    ]

    main_html = (
        f'<header class="article-head">'
        f'<h1>Pokémon Gamma Emerald Download: Game Jolt, Steam Deck &amp; Android</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(data["updated"])} · {escape(data["version_label"])}</p>'
        f'</header>'
        f'<div class="answer-panel">'
        f'<p class="lead"><strong>Direct answer:</strong> Officially, Pokémon Gamma Emerald Early Access supports <strong>Windows 10/11 (64-bit)</strong> only—choose either {ext(gj_b["url"], "Game Jolt (" + gj_b["version"] + " · " + gj_b["filename"] + ")")} or {ext(itch_b["url"], "itch.io (" + itch_b["version"] + " · " + itch_b["filename"] + ")")}. Steam Deck and Linux rely on community Proton setups, Snapdragon handheld translation (Winlator) is unofficial and crash-prone, and there is <strong>no official Android, iOS, Mac, Switch, 3DS, or GBA emulator build</strong>.</p>'
        f'<div data-filter-root data-filter-noun="platforms">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="plat-search">Search platform or tool</label><input id="plat-search" type="search" placeholder="e.g. Steam Deck, Android, Mac, Winlator" data-filter-search></div>'
        f'<div class="filter-field"><label for="plat-support">Support status</label>'
        f'<select id="plat-support" data-filter-key="support">'
        f'<option value="all">All {n_plat} platforms</option>'
        f'<option value="official">Official native</option>'
        f'<option value="workaround">Proton / community workaround</option>'
        f'<option value="unsupported">Not supported</option>'
        f'</select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {n_plat} of {n_plat} platforms</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Platform</th><th>Status</th><th>Install Method</th><th>Key Boundary / Notes</th></tr></thead>'
        f'<tbody data-filter-body>{"".join(rows)}</tbody></table></div>'
        f'</div></div>'
        f'{toc_bar([("pc-install", "Windows PC Install"), ("steam-deck", "Steam Deck Setup"), ("android-thor", "Android & AYN Thor"), ("specs", "System Requirements"), ("update-safe", "Safe Updating"), ("faq", "FAQ")])}'
        f'<section id="pc-install" class="section-block">'
        f'<h2>How to Download and Install on Windows PC (Game Jolt vs itch.io)</h2>'
        f'<p>Check the two official host packages before downloading so you have the right archive tool ready:</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Official Host</th><th>Listed Version</th><th>Archive File</th><th>Size</th><th>Extraction Tool</th></tr></thead>'
        f'<tbody>{build_rows}</tbody></table></div>'
        f'<ol>'
        f'<li>Choose your official source above and confirm the listing says <strong>Early Access</strong> rather than the discontinued 2025 Demo.</li>'
        f'<li>Verify at least <strong>5 GB</strong> of free space on a standard user folder (such as <code>C:\\Games\\GammaEmeraldEA\\</code>, outside protected Windows directories like <code>Program Files</code>).</li>'
        f'<li>Extract the entire archive first: use <strong>7-Zip or WinRAR</strong> for Game Jolt\'s <code>{escape(gj_b["filename"])}</code>, or built-in Windows <strong>Extract All</strong> for itch.io\'s <code>{escape(itch_b["filename"])}</code>. Never run the executable from inside an archive preview window.</li>'
        f'<li>Launch the extracted Windows 64-bit executable. If Windows SmartScreen displays an unrecognized-app prompt for the unsigned fan executable you just downloaded from an official host, verify the file source and click <strong>More info → Run anyway</strong>—do not elevate it to Administrator because of SmartScreen.</li>'
        f'<li>On your very first launch, wait several full minutes on the black screen while Unreal Engine 5 compiles shaders (see our <a href="{BASE}crash-and-save-fixes/">Crash &amp; Fatal Error Fixes</a> if startup stalls).</li>'
        f'</ol>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/coastal-battle-1280.webp", "Skarmory coastal trainer battle showing widescreen 2.5D Unreal Engine 5 HUD and battle log in Pokémon Gamma Emerald", eager=True, caption="Widescreen PC battle UI in Pokémon Gamma Emerald Early Access.")}'
        f'</section>'
        f'<section id="steam-deck" class="section-block">'
        f'<h2>Steam Deck &amp; Linux Setup Guide (Community Proton Method)</h2>'
        f'<p>Because Gamma Emerald ships as a Windows x64 binary, Steam Deck and Linux players run it through Valve\'s Proton compatibility layer without any GBA emulator.</p>'
        f'<ol>'
        f'<li>Switch your Steam Deck to <strong>Desktop Mode</strong> and download either the itch.io <code>.zip</code> (simplest to unpack in Dolphin) or Game Jolt\'s <code>{escape(gj_b["filename"])}</code> (unpack with Ark / unrar).</li>'
        f'<li>Extract the full folder onto your internal SSD so Unreal Engine 5 async route loading stays responsive.</li>'
        f'<li>Open Steam in Desktop Mode, click <strong>Games → Add a Non-Steam Game to My Library</strong>, browse to the extracted folder, and add the main Windows <code>.exe</code>.</li>'
        f'<li>Open <strong>Properties → Compatibility</strong>, enable <em>Force the use of a specific Steam Play compatibility tool</em>, and choose <strong>Proton Experimental</strong> (or the latest GE-Proton).</li>'
        f'<li>Switch back to Gaming Mode, wait out first-boot shader compilation, then set resolution to <strong>1280×720</strong> in title-screen Options.</li>'
        f'<li>Community Steam Deck OLED showcases (August 2026) test a <strong>30 FPS</strong> cap via the SteamOS Quick Access menu; following UndreamedPanic\'s general recommendation to commit to one peripheral per session, avoid mixing trackpad/mouse and gamepad inputs mid-run.</li>'
        f'</ol></section>'
        f'<section id="android-thor" class="section-block">'
        f'<h2>Android, iPhone, AYN Thor &amp; Winlator Boundaries</h2>'
        f'<div class="callout"><strong>Official stance:</strong> UndreamedPanic has confirmed there are no native Android or iOS builds because the UE5 minimum memory target exceeds standard mobile hardware. Do not download third-party APK files claiming to be Pokémon Gamma Emerald Mobile.</div>'
        f'<p>Some Snapdragon Android handheld owners (including AYN Thor showcase clips) experiment with running the Windows PC build through unofficial Windows translation layers, but results are unverified and crash-prone:</p>'
        f'<ul>'
        f'<li><strong>Unofficial Winlator / GameHub Lite / GameNative route:</strong> Requires copying the extracted Windows folder onto a high-RAM Snapdragon device and tuning a Windows translation container (e.g., Turnip/Zink graphics drivers). Expect high risk of out-of-memory errors and shader timeouts with no developer support.</li>'
        f'<li><strong>Why Delta, mGBA, and JoiPlay fail:</strong> Gamma Emerald is neither a <code>.gba</code> ROM nor an RPG Maker XP project, so emulator apps and JoiPlay cannot parse it.</li>'
        f'</ul>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/hoenn-map-1280.webp", "Hand-drawn full Hoenn regional map from Pokémon Gamma Emerald Early Access showing Slateport City selected", caption="Hand-drawn Hoenn Town Map; Early Access Part 1 currently spans Littleroot Town through Mauville City.")}'
        f'</section>'
        f'<section id="specs" class="section-block">'
        f'<h2>Official Windows System Requirements</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Component</th><th>Minimum</th><th>Recommended</th></tr></thead>'
        f'<tbody>{req_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="update-safe" class="section-block">'
        f'<h2>How to Update Safely Without Losing Saves</h2>'
        f'<p>Early Access updates ship as fresh archives rather than an auto-updater. Before replacing files, copy your <code>Saved</code> directory from <code>C:\\Users\\&lt;YourUsername&gt;\\AppData\\Local\\PokemonEmerald\\Saved</code> and check your existing install folder\'s <code>Saved/Logs/</code> folder. Extract the newer build into a clean directory and verify your save loads before removing the old folder. Next, review our <a href="{BASE}beginners-guide-and-best-team/">Beginner Guide &amp; 3-Gym Team Planner</a> or check the <a href="{BASE}codes/">Mystery Gift Codes Tracker</a>.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<p class="back-top"><a href="#guide">Back to top ↑</a></p>'
    )

    title = "Pokémon Gamma Emerald Download: Game Jolt, Steam Deck & Android"
    desc = (
        f"Download Pokémon Gamma Emerald Early Access from Game Jolt ({gj_b['version']} {gj_b['filename']}) or itch.io ({itch_b['version']} zip), "
        f"{n_plat}-platform compatibility table, Steam Deck Proton setup, and safe updates."
    )
    html = shell(
        f"{BASE}download-and-platforms/",
        title,
        desc,
        main_html,
        "/assets/pokemon-gamma-emerald/frames/coastal-battle-800.webp",
        fmt="platform",
        tools=True,
    )
    return html, [q for q, _ in faq_items]


def build_codes(data, codes_data, codes_eval):
    reported_ea = codes_eval["reported_ea"]
    legacy_demo = codes_eval["legacy_demo"]
    expired = codes_eval["expired"]
    n_ea = len(reported_ea)
    n_demo = len(legacy_demo)
    n_exp = len(expired)
    status_date = codes_eval["as_of_date"]
    checked_date = codes_eval["checked_date"]

    review_note = ""
    if codes_eval["needs_review"]:
        review_note = (
            f'<div class="callout"><strong>Manual re-check due:</strong> '
            f'{", ".join(escape(c) for c in codes_eval["needs_review"])} passed the scheduled review date; confirm availability at the 2F Online Counter.</div>'
        )

    if codes_eval["is_replay"]:
        meta_scope = f"Snapshot {status_date} UTC · Source checked {checked_date}"
        date_line = f"{n_ea} reported Early Access codes ({n_demo} legacy demo) as of {status_date} UTC · source checked {checked_date}"
        ea_names = ", ".join(c["code"] for c in reported_ea)
        faq_invalid = (
            f"Double-check uppercase spelling without trailing spaces and confirm which build you are running ({n_demo} legacy demo-era code tracked separately). "
            + (
                f"As of {status_date} UTC, {n_ea} community-reported Early Access codes ({ea_names}) are recorded without live redemption confirmation."
                if n_ea > 0
                else f"As of {status_date} UTC, 0 Early Access codes are recorded in this snapshot."
            )
        )
        lead_tail = "Availability is not officially confirmed or live-redeemed; verify in-game on your build."
    else:
        meta_scope = codes_data["version_label"]
        date_line = f"{n_ea} reported Early Access codes (unverified live) · updated {checked_date}"
        ea_names = ", ".join(c["code"] for c in reported_ea)
        faq_invalid = (
            f"Double-check uppercase spelling without trailing spaces and confirm you are running Early Access rather than the 2025 Demo ({n_demo} legacy demo-era code tracked separately). "
            + (
                f"Our tracker currently lists {n_ea} community-reported Early Access codes ({ea_names}) with no live redemption confirmation on current builds; time-limited entries may have already rotated out."
                if n_ea > 0
                else "Our tracker currently lists 0 community-reported Early Access codes."
            )
        )
        lead_tail = "Availability on current builds is not officially confirmed or live-redeemed; test in-game before relying on a reward."

    if reported_ea:
        ea_rows = "".join(
            f'<tr>'
            f'<td><span class="code-pill">{escape(c["code"])}</span></td>'
            f'<td><div class="cell-entity">{icon_img(c["icon"], 34)}<span>{escape(c["reward"])}</span></div></td>'
            f'<td>{escape(c["added"])}</td>'
            f'<td><span class="badge badge-warn">Unverified live</span></td>'
            f'<td><button type="button" class="copy-btn" data-copy-code="{escape(c["code"], quote=True)}">Copy</button></td>'
            f'</tr>'
            for c in reported_ea
        )
    else:
        ea_rows = '<tr><td colspan="5">No Early Access Mystery Gift codes are recorded for this snapshot date. Check the legacy demo archive below or the official Discord channel for new drops.</td></tr>'

    archive_items = legacy_demo + expired
    if archive_items:
        arch_rows = "".join(
            f'<tr>'
            f'<td><span class="code-pill">{escape(c["code"])}</span></td>'
            f'<td><div class="cell-entity">{icon_img(c["icon"], 34)}<span>{escape(c["reward"])}</span></div></td>'
            f'<td>{escape("Legacy Demo Era" if c.get("build_scope") == "legacy_demo" else "Expired")}</td>'
            f'<td>{escape(c["added"])}</td>'
            f'<td>{escape(c["notes"])}</td>'
            f'</tr>'
            for c in archive_items
        )
    else:
        arch_rows = '<tr><td colspan="5">No legacy demo-era or expired codes recorded for this snapshot date.</td></tr>'

    steps_html = "".join(f"<li>{escape(s)}</li>" for s in codes_data["redeem_steps"])

    faq_items = [
        (
            "Where do I enter Mystery Gift codes in Pokémon Gamma Emerald?",
            "Walk into any Pokémon Center, climb the stairs to the 2nd floor, talk to the attendant at the Online Counter, select Mystery Gift, and enter the code in uppercase.",
        ),
        (
            "Do GameShark, Action Replay, or Rare Candy cheat codes work in Gamma Emerald?",
            "No. Gamma Emerald is a standalone Unreal Engine 5 PC game rather than a GBA ROM hack, so classic VisualBoyAdvance, GameShark, and Action Replay cheat strings will not work.",
        ),
        (
            "Why did a Pokémon Gamma Emerald Mystery Gift code say invalid or expired?",
            faq_invalid,
        ),
    ]

    main_html = (
        f'<header class="article-head">'
        f'<h1>Pokémon Gamma Emerald Mystery Gift Codes &amp; Redeem Guide</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(checked_date)} · {escape(meta_scope)}</p>'
        f'</header>'
        f'<div class="answer-panel">'
        f'<p class="lead"><strong>{escape(date_line)}</strong> — enter Mystery Gift codes at the <strong>2nd-floor Online Counter</strong> inside any Pokémon Center. {escape(lead_tail)}</p>'
        f'{review_note}'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Code</th><th>Reported Reward</th><th>First Reported</th><th>Status</th><th>Copy</th></tr></thead>'
        f'<tbody>{ea_rows}</tbody></table></div>'
        f'</div>'
        f'{toc_bar([("how-to-redeem", "How to Redeem"), ("legacy-codes", "Legacy Demo & Expired"), ("cheats-rule", "Why GBA Cheats Fail"), ("new-codes", "Where New Codes Drop"), ("faq", "FAQ")])}'
        f'<section id="how-to-redeem" class="section-block">'
        f'<h2>How to Redeem Mystery Gift Codes (Pokémon Center 2F)</h2>'
        f'<ol>{steps_html}</ol>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/poke-center-2f-1280.webp", "Unreal Engine 5 Pokémon Center interior in Pokémon Gamma Emerald showing staircases leading to the 2nd-floor Online Counter", eager=True, caption="Head up either staircase inside any Pokémon Center to reach the 2nd-floor Online Counter.")}'
        f'</section>'
        f'<section id="legacy-codes" class="section-block">'
        f'<h2>Legacy Demo-Era &amp; Retired Codes ({n_demo + n_exp})</h2>'
        f'<p>Promotional codes reported during the discontinued 2025 standalone demo era (or codes with confirmed expiration timestamps) are kept separate from Early Access entries so you do not mix build versions.</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Code</th><th>Associated Event</th><th>Scope / Status</th><th>Added</th><th>Notes</th></tr></thead>'
        f'<tbody>{arch_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="cheats-rule" class="section-block">'
        f'<h2>Why Traditional GBA Cheat Codes Do Not Work</h2>'
        f'<p>Many players searching for <em>Pokémon Gamma Emerald cheat codes</em> try pasting classic Pokémon Emerald GameShark or Action Replay lines for infinite Rare Candies or Master Balls. Those hex memory patches only target Game Boy Advance emulators. Because Gamma Emerald is compiled natively in <strong>Unreal Engine 5</strong>, GBA cheat tables have no effect.</p>'
        f'<p>To progress or hunt shinies cleanly inside Early Access, use these in-game routes instead:</p>'
        f'<ul>'
        f'<li>Check the community-reported <strong>Mysterious Flower</strong> reward at Devon Corp after Gym 1 (see our <a href="{BASE}secrets-and-locations/">Secrets &amp; Locations Guide</a>).</li>'
        f'<li>Earn all 3 Early Access Badges to unlock <strong>Pokémon Center 2F Trainer Rematches</strong> for repeatable XP and cash.</li>'
        f'<li>Use Early Access\'s built-in <strong>Peer-to-Peer (P2P) Trading</strong> with friends to share catches and shiny hunts.</li>'
        f'</ul></section>'
        f'<section id="new-codes" class="section-block">'
        f'<h2>Where New Mystery Gift Codes Are Posted</h2>'
        f'<p>Developer UndreamedPanic shares build announcements and community news through the {ext(codes_data["official_channel"]["url"], codes_data["official_channel"]["label"])}. Check back whenever a new Early Access build drops on <a href="{BASE}download-and-platforms/">Game Jolt or itch.io</a>.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<p class="back-top"><a href="#guide">Back to top ↑</a></p>'
    )

    title = "Pokémon Gamma Emerald Mystery Gift Codes & Redeem Guide"
    desc = (
        f"Track {n_ea} community-reported Early Access Mystery Gift codes and {n_demo} legacy demo record for Pokémon Gamma Emerald "
        f"(checked {checked_date}), 2F Pokémon Center redeem steps, and why GBA cheats do not work."
    )
    html = shell(
        f"{BASE}codes/",
        title,
        desc,
        main_html,
        "/assets/pokemon-gamma-emerald/frames/poke-center-2f-800.webp",
        fmt="codes",
        tools=True,
    )
    return html, [q for q, _ in faq_items]


def build_crash_fixes(data):
    n_fixes = len(data["fixes"])
    fix_rows = "".join(
        f'<tr id="fix-{escape(f["slug"], quote=True)}">'
        f'<td><strong>{escape(f["symptom"])}</strong></td>'
        f'<td>{escape(f["cause"])}</td>'
        f'<td>{escape(f["fix"])}</td></tr>'
        for f in data["fixes"]
    )
    ctrl_rows = "".join(
        f'<tr><td><strong>{escape(c["action"])}</strong></td><td><code>{escape(c["keyboard"])}</code></td><td>{escape(c["controller"])}</td></tr>'
        for c in data["controls"]
    )

    faq_items = [
        (
            "How do I fix Pure Virtual Function Being Called in Pokémon Gamma Emerald?",
            "Community fixes documented in the June 2025 Demo build recommend setting Shadow Quality and Texture Buffer to Low in title-screen Options before loading, switching Windows keyboard input to English, and extracting the game into a non-protected user folder. Test these steps on your current Early Access build and keep GPU drivers updated.",
        ),
        (
            "Where is the Pokémon Gamma Emerald save file location on Windows?",
            "Check C:\\Users\\<YourUsername>\\AppData\\Local\\PokemonEmerald\\Saved for local save and configuration files, and check the Saved/Logs/ folder inside your extracted game directory for crash logs (confirmed by the developer for bug reports).",
        ),
        (
            "Does Pokémon Gamma Emerald have autosave or soft reset?",
            "No background autosave is advertised and classic GBA soft-reset button combos (A+B+Start+Select) do not work in UE5. Follow the developer's advice to save often via the in-game menu (Escape, Tab, or Start), and close and relaunch the app to reset encounters.",
        ),
    ]

    main_html = (
        f'<header class="article-head">'
        f'<h1>Pokémon Gamma Emerald Crash Fixes, Fatal Error &amp; Save Location</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(data["updated"])} · {escape(data["version_label"])}</p>'
        f'</header>'
        f'<div class="answer-panel">'
        f'<p class="lead"><strong>Fastest 4 checks for startup black screens &amp; <code>Pure virtual function</code> crashes:</strong></p>'
        f'<ol>'
        f'<li><strong>Wait on first-boot black screen (official):</strong> UE5 compiles shaders for several minutes—do not force-close.</li>'
        f'<li><strong>Stick to one peripheral (official):</strong> Use controller only or keyboard only—mixing inputs clogs UI menus.</li>'
        f'<li><strong>Lower Shadow &amp; Texture Buffer (2025 Demo workaround):</strong> Set both to Low in title Options before loading.</li>'
        f'<li><strong>Use an English IME &amp; writable folder:</strong> Extract outside <code>Program Files</code> and keep Windows keyboard on English.</li>'
        f'</ol></div>'
        f'{toc_bar([("symptom-table", "All 7 Symptom Fixes"), ("controls", "Official Controls & Controller Fix"), ("save-location", "Save File & Logs Path"), ("report-bug", "Bug Reports"), ("faq", "FAQ")])}'
        f'<section id="symptom-table" class="section-block">'
        f'<h2>All {n_fixes} Crash, Black Screen &amp; Performance Fixes</h2>'
        f'<p>The table below separates <strong>official Early Access known issues</strong> (first-boot shader compilation, low-RAM async/battle hitching, and single-peripheral UI locks) from <strong>community-reported workarounds</strong> (such as the June 2025 Demo low-shadow workaround for Pure Virtual Function errors).</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Symptom</th><th>Cause &amp; Scope</th><th>Recommended Fix</th></tr></thead>'
        f'<tbody>{fix_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="controls" class="section-block">'
        f'<h2>Official Controls &amp; Single-Peripheral Controller Rule</h2>'
        f'<div class="callout"><strong>Official developer guidance:</strong> UndreamedPanic strongly recommends committing to a single peripheral per session because switching between controller, keyboard, and mouse can clog the Unreal Engine UI system and cause unexpected menu bugs.</div>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Action</th><th>Keyboard</th><th>Controller</th></tr></thead>'
        f'<tbody>{ctrl_rows}</tbody></table></div>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/change-move-tms-1280.webp", "Change Move and Available TMs menu showing LB and RB controller shoulder prompts in Pokémon Gamma Emerald", eager=True, caption="In-game menus display controller prompts like LB/RB Cycle Moves—stay on one input device to avoid UI lockups.")}'
        f'</section>'
        f'<section id="save-location" class="section-block">'
        f'<h2>Save File Location, Manual Saving &amp; Soft Resets</h2>'
        f'<ul>'
        f'<li><strong>Windows Save &amp; Config Path (community-reported):</strong> <code>C:\\Users\\&lt;YourUsername&gt;\\AppData\\Local\\PokemonEmerald\\Saved</code> (press <code>Win + R</code>, type <code>%LOCALAPPDATA%\\PokemonEmerald\\Saved</code>, and press Enter).</li>'
        f'<li><strong>Crash Logs Folder (official):</strong> Inside your extracted game install directory under <code>Saved/Logs/</code>. Attach the latest log file when reporting a crash.</li>'
        f'<li><strong>Save Often:</strong> Open the menu with <code>Escape</code>, <code>Tab</code>, or <code>Start</code> and save manually every 15–20 minutes, especially before major cave transitions or using rare one-time items.</li>'
        f'<li><strong>Resetting for Shinies:</strong> Classic GBA soft-reset shortcuts do not exist in UE5. Close the window cleanly and relaunch the executable when resetting encounters.</li>'
        f'</ul>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/birch-lab-1280.webp", "Professor Birch laboratory interior rendered in Unreal Engine 5 inside Pokémon Gamma Emerald", caption="Installing on an SSD helps reduce official known async loading pauses on lower-spec PCs.")}'
        f'</section>'
        f'<section id="report-bug" class="section-block">'
        f'<h2>Still Crashing? How to Submit a Useful Crash Report</h2>'
        f'<p>If none of the {n_fixes} fixes above resolve your issue, verify your archive from our <a href="{BASE}download-and-platforms/">Download &amp; Platforms Guide</a>, then post what you were doing alongside your <code>Saved/Logs/</code> file in the {ext(data["official_links"]["discord"], "UndreamedPanic Official Discord")}.</p>'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<p class="back-top"><a href="#guide">Back to top ↑</a></p>'
    )

    title = "Pokémon Gamma Emerald Crash Fixes, Fatal Error & Save Location"
    desc = (
        f"Fix {n_fixes} Pokémon Gamma Emerald UE5 issues: first-launch shader black screen, Pure Virtual Function workarounds, "
        f"controller UI lock, official keybinds, and Windows Saved/Logs paths."
    )
    html = shell(
        f"{BASE}crash-and-save-fixes/",
        title,
        desc,
        main_html,
        "/assets/pokemon-gamma-emerald/frames/change-move-tms-800.webp",
        fmt="fix",
    )
    return html, [q for q, _ in faq_items]


def build_secrets_locations(data):
    n_sec = len(data["secrets"])
    sec_rows = "".join(
        f'<tr>'
        f'<td><div class="cell-entity">{icon_img(s["icon"], 36)}<a href="#secret-{escape(s["slug"], quote=True)}">{escape(s["name"])}</a></div></td>'
        f'<td>{escape(s["type"])}</td>'
        f'<td>{escape(s["location"])}</td>'
        f'<td>{escape(s["requirement"])}</td>'
        f'</tr>'
        for s in data["secrets"]
    )

    faq_items = [
        (
            "How do you get the Mysterious Flower in Pokémon Gamma Emerald?",
            "Community Early Access guides report that after beating Gym 1 (Roxanne) and rescuing the Wingull in the cave, returning to the Devon Corp President in Rustboro lets you pick Mysterious Flower instead of Devon Dividends cash. Exact rewards may change across Early Access builds.",
        ),
        (
            "Where do you catch Ralts in Pokémon Gamma Emerald?",
            "Community Early Access guides report finding Ralts as a rare encounter in Route 102 tall grass between Oldale Town and Petalburg City; official EA spawn tables and exact encounter percentages are not published.",
        ),
        (
            "How do Automatic HMs like Cut and Rock Smash work in Gamma Emerald?",
            "Officially, once you obtain an HM item during Early Access, walk directly up to the tree, rock, or boulder and press Confirm. Your party clears the obstacle automatically without taking a battle move slot.",
        ),
    ]

    main_html = (
        f'<header class="article-head">'
        f'<h1>Pokémon Gamma Emerald Secrets: Mysterious Flower, Mew &amp; Ralts</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(data["updated"])} · {escape(data["version_label"])}</p>'
        f'</header>'
        f'<div class="answer-panel">'
        f'<p class="lead"><strong>Quick Early Access route summary:</strong> Official EA systems include <strong>Automatic HMs</strong>, <strong>Daycare breeding</strong>, <strong>8-hour real-time Berries</strong>, built-in <strong>P2P Trading</strong>, and <strong>3-Badge 2F Rematches</strong>. Community Early Access guides also highlight <strong>Route 102 Ralts</strong>, the one-time <strong>Mysterious Flower</strong> at Devon Corp, and <strong>Mew</strong> shiny hunts (verify details on your current build).</p>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/hoenn-map-1280.webp", "Hand-drawn full Hoenn regional map from Pokémon Gamma Emerald Early Access showing Slateport City selected", eager=True)}'
        f'</div>'
        f'{toc_bar([("secrets-index", "All 6 Secrets Table"), ("secret-mysterious-flower", "Mysterious Flower"), ("secret-mew-shiny-hunt", "Mew & Shiny Mew"), ("secret-ralts-route-102", "Ralts & Early Rares"), ("secret-automatic-hms-cut", "Automatic HMs & Cut"), ("secret-daycare-berries", "Daycare & Rematches"), ("faq", "FAQ")])}'
        f'<section id="secrets-index" class="section-block">'
        f'<h2>All {n_sec} Early Access Secrets, QoL &amp; Rare Locations</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Secret / System</th><th>Source Scope</th><th>Location</th><th>Unlock Requirement</th></tr></thead>'
        f'<tbody>{sec_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="secret-mysterious-flower" class="section-block">'
        f'<h2>Mysterious Flower (Community-Reported Guaranteed Shiny)</h2>'
        f'<div class="callout"><strong>Community EA note:</strong> August 2026 Early Access gameplay guides report choosing <strong>Mysterious Flower</strong> over Devon Dividends cash at Devon Corp for a single-use guaranteed Shiny item. Because this mechanic is community-reported rather than documented in official patch notes, save manually before claiming or using it.</div>'
        f'<ol>'
        f'<li>Defeat <strong>Roxanne</strong> at the Rustboro City Gym to earn the Stone Badge.</li>'
        f'<li>Follow the Rustboro story east to rescue the Wingull in the cave and recover Devon Goods.</li>'
        f'<li>Return to the <strong>Devon Corp</strong> building in Rustboro City and speak with the President.</li>'
        f'<li>Select <strong>Mysterious Flower</strong> instead of Devon Dividends cash, and save manually before spending the one-time effect on a rare target.</li>'
        f'</ol></section>'
        f'<section id="secret-mew-shiny-hunt" class="section-block">'
        f'<h2>Mew &amp; Shiny Mew Hunting (Community-Reported EA Route)</h2>'
        f'<p>Early Access shiny-hunting showcases feature players encountering and shiny hunting Mew inside Gamma Emerald, though UndreamedPanic has not published official spawn tables or shiny odds.</p>'
        f'<ul>'
        f'<li><strong>Prepare Repels &amp; extra Balls:</strong> Community hunters bring Repels to cut down standard wild interruptions alongside status moves (like Shroomish\'s Stun Spore) and plenty of Poké Balls.</li>'
        f'<li><strong>Manual save &amp; client restart:</strong> Community shiny-hunt clips show players saving manually before an attempt and closing/relaunching the Windows client between tries because GBA button soft resets do not exist in UE5 (exact spawn-loop rules are community-reported rather than officially documented; see <a href="{BASE}crash-and-save-fixes/#save-location">Save &amp; Reset Rules</a>).</li>'
        f'</ul></section>'
        f'<section id="secret-ralts-route-102" class="section-block">'
        f'<h2>Ralts Location, Beldum &amp; Day/Night Encounters</h2>'
        f'<ul>'
        f'<li><strong>Ralts (Route 102, community-reported):</strong> Community Early Access guides report Ralts as a rare tall-grass catch between Oldale Town and Petalburg City (official EA encounter tables and rates are not published). If you catch one early, it serves as a strong Psychic answer for Brawly in our <a href="{BASE}beginners-guide-and-best-team/">Best Early Access Team</a>.</li>'
        f'<li><strong>Official Day/Night Shift:</strong> Gamma Emerald includes a real-time Day/Night system that adjusts wild encounters with the time of day, so check routes during both daytime and nighttime windows.</li>'
        f'<li><strong>Beldum &amp; Late-Hoenn Targets:</strong> In vanilla Emerald, Steven\'s gift Beldum does not unlock until Mossdeep City well past Mauville. Early Access currently ends at the Mauville roadblock, so National Dex targets past Part 1 await future chapters (or community trades via built-in P2P Trading and reported <a href="{BASE}codes/">Mystery Gift Codes</a>).</li>'
        f'</ul></section>'
        f'<section id="secret-automatic-hms-cut" class="section-block">'
        f'<h2>Automatic HMs (Official Early Access Feature)</h2>'
        f'<p>Officially confirmed by UndreamedPanic: HMs are automatic in Early Access. Once you obtain an HM item (such as Cut in Rustboro City or Rock Smash in Mauville progression), walk up to small trees, cracked rocks, or boulders and press Confirm—your party clears the obstacle automatically without spending a move slot.</p>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/auto-hm-rock-1280.webp", "Cave overworld screen showing Your Pokémon came to break the rock for you automatic HM prompt with follower Pokémon", caption="Official Automatic HM system clearing a rock on interact while your lead Pokémon follows behind you.")}'
        f'</section>'
        f'<section id="secret-daycare-berries" class="section-block">'
        f'<h2>Full Daycare Breeding, 8-Hour Berries, P2P Trading &amp; 2F Rematches</h2>'
        f'<p id="secret-post-ea-rematch-p2p">All four official Early Access systems below remain usable even once you reach the Mauville City roadblock:</p>'
        f'<ul>'
        f'<li><strong>Full Daycare Breeding:</strong> Implemented in Early Access for egg hatching and breeding projects.</li>'
        f'<li><strong>8-Hour Real-Time Berries:</strong> Planted Berries follow your real-world clock and take <strong>8 real hours</strong> to grow.</li>'
        f'<li><strong>Built-In P2P Trading:</strong> Peer-to-peer trading is built directly into Early Access so friends can trade or shiny hunt together (no 3-Badge gate is stated by the developer).</li>'
        f'<li><strong>2F Pokémon Center Rematches (3-Badge Unlock):</strong> Once you hold the Stone Badge, Knuckle Badge, and Dynamo Badge, talk to the attendant on the 2nd floor of any Pokémon Center to rematch trainers.</li>'
        f'<li><strong>Game Corner:</strong> Added in Early Access, though the developer notes some listed Pokémon prizes are currently out of stock.</li>'
        f'</ul>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/egg-hatch-1280.webp", "Pixel egg hatching under a dark spotlight in Pokémon Gamma Emerald Daycare system", caption="Full Daycare egg breeding is already active in Early Access Part 1.")}'
        f'</section>'
        f'{faq_section(faq_items)}'
        f'<p class="back-top"><a href="#guide">Back to top ↑</a></p>'
    )

    title = "Pokémon Gamma Emerald Secrets: Mysterious Flower, Mew & Ralts"
    desc = (
        f"All {n_sec} Pokémon Gamma Emerald Early Access secrets and systems: community-reported Mysterious Flower & Mew hunts, "
        f"Route 102 Ralts, official automatic HMs, Daycare, P2P Trading, and 3-Badge 2F Rematches."
    )
    html = shell(
        f"{BASE}secrets-and-locations/",
        title,
        desc,
        main_html,
        "/assets/pokemon-gamma-emerald/frames/hoenn-map-800.webp",
        fmt="location",
    )
    return html, [q for q, _ in faq_items]


def build_beginner_team(data):
    n_gyms = len(data["gyms"])
    n_picks = len(data["early_team_picks"])

    starter_cards = []
    for st in data["starters"]:
        starter_cards.append(
            f'<article class="info-card">'
            f'<h3>{icon_img(st["icon"], 40)} {escape(st["name"])}</h3>'
            f'<p><span class="badge badge-ok">{escape(st["rank"])}</span> · <strong>{escape(st["types"])}</strong></p>'
            f'<p>{escape(st["why"])}</p>'
            f'<ul>'
            f'<li><strong>Gym 1 (Roxanne):</strong> {escape(st["roxanne"])}</li>'
            f'<li><strong>Gym 2 (Brawly):</strong> {escape(st["brawly"])}</li>'
            f'<li><strong>Gym 3 (Wattson):</strong> {escape(st["wattson"])}</li>'
            f'</ul></article>'
        )

    gym_cards = []
    for g in data["gyms"]:
        gym_cards.append(
            f'<article class="info-card">'
            f'<h3>{icon_img(g["ace_icon"], 40)} Gym {g["num"]}: {escape(g["leader"])}</h3>'
            f'<p><strong>{escape(g["city"])}</strong> · {escape(g["type"])} Type · <em>{escape(g["badge"])}</em></p>'
            f'<p><strong>Best counters:</strong> {escape(g["counters"])}</p>'
            f'<p>{escape(g["note"])}</p></article>'
        )

    pick_rows = []
    for p in data["early_team_picks"]:
        vs_key = p["best_vs"].lower()
        role_key = p["role"].lower()
        pick_rows.append(
            f'<tr data-slug="{escape(p["slug"], quote=True)}" data-gym="{escape(vs_key, quote=True)}" data-role="{escape(role_key, quote=True)}">'
            f'<td><div class="cell-entity">{icon_img(p["icon"], 36)}<span>{escape(p["name"])}</span></div></td>'
            f'<td>{escape(p["types"])}</td>'
            f'<td>{escape(p["location"])}</td>'
            f'<td><strong>{escape(p["best_vs"])}</strong></td>'
            f'<td>{escape(p["note"])}</td>'
            f'</tr>'
        )

    faq_items = [
        (
            "Who is the best starter in Pokémon Gamma Emerald Early Access?",
            "Mudkip is the strongest overall Early Access starter. Evolving into Marshtomp at Lv. 16 gives you Water coverage for Gym 1 (Roxanne) and Ground immunity against Gym 3 (Wattson).",
        ),
        (
            "How do you teach TMs in Pokémon Gamma Emerald?",
            "Do not look for TMs in your Bag. Open your Pokémon's Change Move screen and switch to the Available TMs tab (LB/RB or Q/E) to teach TMs directly.",
        ),
        (
            "What happens after beating Wattson in Mauville City?",
            "Routes north and east of Mauville City are currently roadblocked because Early Access covers the first third of Hoenn. Holding all 3 Early Access Badges unlocks Trainer Rematches on the 2nd floor of every Pokémon Center, while P2P Trading is built in separately.",
        ),
    ]

    main_html = (
        f'<header class="article-head">'
        f'<h1>Pokémon Gamma Emerald Beginner Guide, 3 Gyms &amp; Best Team</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(data["updated"])} · {escape(data["version_label"])}</p>'
        f'</header>'
        f'<div class="answer-panel">'
        f'<p class="lead"><strong>First 30 minutes (7 essential actions):</strong></p>'
        f'<ol>'
        f'<li><strong>Stick to one input:</strong> Controller only or keyboard only—mixing inputs clogs menus.</li>'
        f'<li><strong>Pick Mudkip</strong> to sweep Gym 1 (Roxanne) and wall Gym 3 (Wattson) once evolved.</li>'
        f'<li><strong>Save manually (Escape/Tab/Start)</strong> every 15–20 minutes (developer advises saving often).</li>'
        f'<li><strong>Search Route 102 for Ralts</strong> (or Route 103/104 for Wingull) for Gym 2 (Brawly).</li>'
        f'<li><strong>Test reported 2F Mystery Gift codes</strong> (such as <code>ZAPPY</code>) via our <a href="{BASE}codes/">Codes Tracker</a>.</li>'
        f'<li><strong>Teach TMs in Change Move</strong> (<em>Available TMs</em> tab), not from the Bag.</li>'
        f'<li><strong>Check Devon Corp rewards</strong> after Gym 1 (community guides recommend Mysterious Flower over cash).</li>'
        f'</ol></div>'
        f'{toc_bar([("starters", "Best Starter"), ("team-planner", "10 Best EA Team Picks"), ("gyms", "All 3 EA Gyms"), ("mechanics", "Key UE5 QoL Mechanics"), ("mistakes", "Common Mistakes"), ("faq", "FAQ")])}'
        f'<section id="starters" class="section-block">'
        f'<h2>Best Starter for Early Access (Mudkip vs Treecko vs Torchic)</h2>'
        f'<p>Early Access spans roughly 3–6 hours through Mauville City using <strong>Gen 6 Physical/Special split</strong> formulas and Single Battles only. Here is how all three Hoenn starters line up against the {n_gyms} available Gyms.</p>'
        f'<div class="card-grid">{"".join(starter_cards)}</div>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/birch-lab-1280.webp", "Professor Birch laboratory interior in Littleroot Town rebuilt in Unreal Engine 5", eager=True, caption="Your starter choice sets the pace for all 3 Early Access Gyms from Littleroot through Mauville.")}'
        f'</section>'
        f'<section id="team-planner" class="section-block">'
        f'<h2>Best Early Access Team Picks ({n_picks} Recommended Pokémon)</h2>'
        f'<p>Filter the {n_picks} highest-value Early Access catches and reported gifts by target Gym or search term. A balanced 6-Pokémon core for Part 1 is <strong>Marshtomp + Gardevoir (Ralts) + Shroomish + Wingull + Geodude + Aron</strong> (or Shiny Magnemite if <code>ZAPPY</code> claims on your build).</p>'
        f'<div data-filter-root data-filter-noun="team picks">'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="team-search">Search Pokémon, type, or route</label><input id="team-search" type="search" placeholder="e.g. Ralts, Ground, Granite Cave" data-filter-search></div>'
        f'<div class="filter-field"><label for="team-gym">Best against Gym</label>'
        f'<select id="team-gym" data-filter-key="gym">'
        f'<option value="all">All {n_picks} picks</option>'
        f'<option value="roxanne">Gym 1: Roxanne (Rock)</option>'
        f'<option value="brawly">Gym 2: Brawly (Fighting)</option>'
        f'<option value="wattson">Gym 3: Wattson (Electric)</option>'
        f'<option value="rematches">Post-EA Rematches</option>'
        f'</select></div>'
        f'<button type="button" class="filter-reset" data-filter-reset>Reset</button>'
        f'</div>'
        f'<p class="filter-status" aria-live="polite" data-filter-status>Showing {n_picks} of {n_picks} team picks</p>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Pokémon</th><th>Type</th><th>Where to Get</th><th>Best Against</th><th>Why It Works in EA</th></tr></thead>'
        f'<tbody data-filter-body>{"".join(pick_rows)}</tbody></table></div>'
        f'</div></section>'
        f'<section id="gyms" class="section-block">'
        f'<h2>Early Access {n_gyms}-Gym Walkthrough &amp; Post-EA Rematches</h2>'
        f'<div class="card-grid">{"".join(gym_cards)}</div>'
        f'<p>Once you defeat Wattson and hold all {n_gyms} Badges, roads past Mauville display a development roadblock. Head to the 2nd floor of any Pokémon Center for <strong>Trainer Rematches</strong>, breed at Daycare, or use built-in P2P Trading with friends for trade evolutions like Alakazam.</p>'
        f'</section>'
        f'<section id="mechanics" class="section-block">'
        f'<h2>Key UE5 Quality-of-Life Systems You Should Use Immediately</h2>'
        f'<ul>'
        f'<li><strong>TMs live in Change Move:</strong> Open any Pokémon\'s move menu and press <code>Q/E</code> or <code>LB/RB</code> to switch to the <em>Available TMs</em> tab.</li>'
        f'<li><strong>Portable PC &amp; Box Storage:</strong> Swap party Pokémon anywhere without trekking back to a Pokémon Center.</li>'
        f'<li><strong>Automatic HMs:</strong> Never teach Cut or Rock Smash to a battle slot—interact directly with trees and rocks once you own the HM.</li>'
        f'<li><strong>Lead Pokémon Follows You:</strong> Your first party slot walks beside you in the overworld across day and night lighting.</li>'
        f'</ul>'
        f'{fig("/assets/pokemon-gamma-emerald/frames/change-move-tms-1280.webp", "Available TMs tab inside the Change Move interface in Pokémon Gamma Emerald", caption="TMs are taught directly from the Change Move → Available TMs screen rather than from your Bag.")}'
        f'{fig("/assets/pokemon-gamma-emerald/frames/poke-mart-1280.webp", "Unreal Engine 5 Poké Mart interior in Pokémon Gamma Emerald", caption="Stock up on Repels and Poké Balls early at Poké Marts before hunting Route 102 Ralts or rare encounters.")}'
        f'</section>'
        f'<section id="mistakes" class="section-block">'
        f'<h2>4 Common Early Access Mistakes to Avoid</h2>'
        f'<ul>'
        f'<li><strong>Rushing Devon Corp dialogue:</strong> Community EA guides recommend checking the Mysterious Flower reward rather than picking Devon Dividends cash (see <a href="{BASE}secrets-and-locations/#secret-mysterious-flower">Mysterious Flower Notes</a>).</li>'
        f'<li><strong>Forgetting manual saves:</strong> Always save manually before entering caves or major cutscenes.</li>'
        f'<li><strong>Mixing controller and mouse inputs:</strong> Stick to one input method per session or menus can freeze.</li>'
        f'<li><strong>Downloading the outdated 2025 Demo:</strong> Confirm you installed Early Access from our <a href="{BASE}download-and-platforms/">Download Guide</a> so your save spans all {n_gyms} Gyms.</li>'
        f'</ul></section>'
        f'{faq_section(faq_items)}'
        f'<p class="back-top"><a href="#guide">Back to top ↑</a></p>'
    )

    title = "Pokémon Gamma Emerald Beginner Guide, 3 Gyms & Best Team"
    desc = (
        f"Pokémon Gamma Emerald Early Access beginner guide: first 30 minutes checklist, best starter, "
        f"interactive {n_picks}-pick team filter for all {n_gyms} Gyms, TM Change Move screen, and post-EA Rematches."
    )
    html = shell(
        f"{BASE}beginners-guide-and-best-team/",
        title,
        desc,
        main_html,
        "/assets/pokemon-gamma-emerald/frames/birch-lab-800.webp",
        fmt="beginner",
        tools=True,
    )
    return html, [q for q, _ in faq_items]


def build_trust_and_404(data, codes_eval, email):
    n_ea = len(codes_eval["reported_ea"])
    n_plat = len(data["platforms"])
    n_fixes = len(data["fixes"])
    n_picks = len(data["early_team_picks"])
    gj_b = data["official_builds"][0]
    itch_b = data["official_builds"][1]

    about_main = (
        f'<header class="article-head">'
        f'<h1>About This Pokémon Gamma Emerald Guide</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(data["updated"])}</p>'
        f'</header>'
        f'<section class="section-block prose">'
        f'<h2>Unofficial Fan Reference Scope</h2>'
        f'<p>This Pokémon Gamma Emerald section on Megabonk.org is an independent fan guide covering UndreamedPanic\'s free Unreal Engine 5 Early Access remake (Littleroot Town through Mauville City, 3 Gyms). It is not affiliated with, endorsed by, or connected to UndreamedPanic, Nintendo, The Pokémon Company, Creatures, or GAME FREAK.</p>'
        f'<h2>How Guide Facts Are Verified</h2>'
        f'<p>Core specifications—including Game Jolt ({escape(gj_b["version"])} <code>{escape(gj_b["filename"])}</code>) and itch.io ({escape(itch_b["version"])} <code>{escape(itch_b["filename"])}</code>) packages, Early Access scope, automatic HMs, Change Move TM teaching, single-battle Gen 6 rules, built-in P2P trading, 3-Badge 2nd-floor Rematches, official controls, Windows 10/11 system requirements, and no-mobile-build boundaries—are checked directly against UndreamedPanic\'s official Early Access listings (last verified {escape(data["updated"])}).</p>'
        f'<p>Current coverage spans the hub overview, {n_plat}-platform download matrix, {n_ea} community-reported Early Access Mystery Gift codes tracker, {n_fixes} Unreal Engine 5 crash and save fixes, 6 Early Access secrets and QoL systems, and a {n_picks}-pick Early Access team guide. Community-reported workarounds, Steam Deck Proton recipes, and shiny-hunting routes are clearly separated from official developer specifications.</p>'
        f'<h2>Screenshots &amp; Corrections</h2>'
        f'<p>In-game screenshots come from UndreamedPanic\'s official Early Access galleries on Game Jolt and itch.io to illustrate real UE5 UI menus and locations; non-commercial third-party portrait packs are excluded. If a new build changes a code, save path, or Gym roadblock, report it on our <a href="{BASE}contact/">Contact page</a>.</p>'
        f'</section>'
    )
    about_html = shell(
        f"{BASE}about/",
        "About This Pokémon Gamma Emerald Guide",
        f"Editorial scope, official Game Jolt & itch.io verification method, and coverage of {n_ea} reported EA codes and 5 guides for Pokémon Gamma Emerald on Megabonk.org.",
        about_main,
        "/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-800.webp",
        trust=True,
    )

    contact_main = (
        f'<header class="article-head">'
        f'<h1>Contact &amp; Corrections for Pokémon Gamma Emerald Guides</h1>'
        f'<p class="meta-line">Megabonk.org · Updated {escape(data["updated"])}</p>'
        f'</header>'
        f'<section class="section-block prose">'
        f'<h2>Report Outdated Codes, Fixes, or Build Changes</h2>'
        f'<p>Email corrections, newly posted Mystery Gift codes, broken links, or Early Access patch updates to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>. Include the page URL and which Early Access build you are running so we can verify and update the guide promptly.</p>'
        f'<h2>Technical Bug Reports for the Game Itself</h2>'
        f'<p>Megabonk.org does not develop Pokémon Gamma Emerald and cannot patch crashes or recover corrupted saves. For game bug reports, attach your <code>Saved/Logs/</code> file in {ext(data["official_links"]["discord"], "UndreamedPanic\'s official Discord")}.</p>'
        f'</section>'
    )
    contact_html = shell(
        f"{BASE}contact/",
        "Contact & Corrections for Pokémon Gamma Emerald Guides",
        "Contact Megabonk.org to report outdated Pokémon Gamma Emerald Mystery Gift codes, new Early Access patches, or guide corrections.",
        contact_main,
        "/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-800.webp",
        trust=True,
    )

    e404_main = (
        f'<header class="article-head">'
        f'<h1>Page Not Found — Pokémon Gamma Emerald Guide</h1>'
        f'<p class="meta-line">HTTP 404 · Megabonk.org</p>'
        f'</header>'
        f'<div class="answer-panel">'
        f'<p class="lead">That Pokémon Gamma Emerald URL does not exist or has moved.</p>'
        f'<h2>Active Early Access Guides</h2>'
        f'<ul>'
        f'<li><a href="{BASE}">Pokémon Gamma Emerald Guide Hub</a></li>'
        f'<li><a href="{BASE}download-and-platforms/">Download, Game Jolt, Steam Deck &amp; Android Matrix ({n_plat} Platforms)</a></li>'
        f'<li><a href="{BASE}codes/">Mystery Gift Codes ({n_ea} Reported EA)</a></li>'
        f'<li><a href="{BASE}crash-and-save-fixes/">Crash, Pure Virtual Function &amp; Save Location Fixes</a></li>'
        f'<li><a href="{BASE}secrets-and-locations/">Secrets: Mysterious Flower, Mew &amp; Ralts</a></li>'
        f'<li><a href="{BASE}beginners-guide-and-best-team/">Beginner Guide, 3 Gyms &amp; Best Team ({n_picks} Picks)</a></li>'
        f'</ul></div>'
    )
    e404_html = shell(
        f"{BASE}404",
        "Page Not Found | Pokémon Gamma Emerald Guide",
        "Requested Pokémon Gamma Emerald guide page was not found on Megabonk.org.",
        e404_main,
        "/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-800.webp",
        trust=True,
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="pokemon-gamma-emerald">Pokémon Gamma Emerald guides and local tools</h2>'
        '<p>Updated 23 December 2026. The Pokémon Gamma Emerald platform compatibility filter, Early Access team filter, and Mystery Gift copy buttons run locally in your browser. '
        'They do not collect personal data, transmit input, connect to Game Jolt or itch.io accounts, or read local save files. '
        'Ordinary Pokémon Gamma Emerald guide pages inherit Megabonk.org\'s site-wide Umami analytics and advertising policies described above; '
        'section About, Contact, and 404 pages carry no advertising. External links to Game Jolt, itch.io, and Discord open external websites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="pokemon-gamma-emerald">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s = pat.sub(block, s, count=1)
    else:
        marker = "</main>" if "</main>" in s else "</body>"
        if marker not in s:
            raise RuntimeError("privacy-policy.html missing expected insertion marker")
        new_s = s.replace(marker, block + "\n" + marker, 1)
    if new_s != s:
        new_bytes = new_s.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
        f.write_bytes(new_bytes)


def sync_integrations_tools_script():
    """Keep config/integrations.json's pokemon-gamma-emerald-tools synced in place with date guard."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash("assets/pokemon-gamma-emerald/tools.js")
    tools_src = f"/assets/pokemon-gamma-emerald/tools.js?v={tools_v}"
    tools_pages = [
        "pokemon-gamma-emerald/download-and-platforms/index.html",
        "pokemon-gamma-emerald/codes/index.html",
        "pokemon-gamma-emerald/beginners-guide-and-best-team/index.html",
    ]
    entry = {
        "id": "pokemon-gamma-emerald-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-23 Pokémon Gamma Emerald (/yanjiu) local platform filter, Early Access team filter, and Mystery Gift code copy buttons; no network or storage.",
        "include": tools_pages,
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {
                    "src": tools_src,
                },
                "boolean_attrs": ["defer"],
                "location": "head",
                "count": 1,
            }
        ],
    }
    svcs = cfg.get("integrations", [])
    replaced = False
    changed = False
    for i, sv in enumerate(svcs):
        if sv.get("id") == "pokemon-gamma-emerald-tools":
            if sv != entry:
                svcs[i] = entry
                changed = True
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
        changed = True

    cur_ref = str(cfg.get("change_reference", ""))
    if changed and (not cur_ref or cur_ref[:10] < CHANGE_DATE):
        cfg["change_reference"] = f"{CHANGE_DATE} Pokémon Gamma Emerald (/yanjiu): add GAME_HUB pages to AdSense & local tools.js."

    new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    new_bytes = new_text.replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def sync_game_sections(data, codes_eval):
    """Add or update pokemon-gamma-emerald in data/game-sections.json in place."""
    gs_path = ROOT / "data/game-sections.json"
    raw = gs_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    items = json.loads(raw.decode("utf-8"))
    n_ea = len(codes_eval["reported_ea"])
    entry = {
        "id": GAME_SLUG,
        "name": "Pokémon Gamma Emerald",
        "url": BASE,
        "image": "/assets/game-discovery/pokemon-gamma-emerald",
        "alt": "Sceptile and Swampert battling in a sunlit 2.5D Unreal Engine 5 forest in Pokémon Gamma Emerald",
        "summary": f"UE5 HD-2D Hoenn Early Access guide: Game Jolt v1.13.2 & itch.io v1.13.1 downloads, Steam Deck setup, {n_ea} reported Mystery Gift codes, crash fixes & 3-Gym teams.",
        "credit": "In-game Unreal Engine 5 capture from Gamma Emerald Early Access by UndreamedPanic.",
        "action": "Guides, codes & fixes",
        "sizes": [320, 480],
        "width": 800,
        "height": 450,
        "source": data["official_links"]["gamejolt"],
        "host": "Windows PC (UE5) · Gamma Emerald EA",
        "original_image": "/assets/pokemon-gamma-emerald/promo/hero-hoenn-battle-800.webp",
    }
    replaced = False
    for i, it in enumerate(items):
        if it.get("id") == GAME_SLUG:
            items[i] = entry
            replaced = True
            break
    if not replaced:
        items.append(entry)
    new_text = json.dumps(items, ensure_ascii=False, indent=2) + "\n"
    new_bytes = new_text.replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        gs_path.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates

    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / GAME_SLUG).rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                f"Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_gamma_emerald.py ({CHANGE_DATE})."
                if qs else f"No FAQPage schema applied on this page ({CHANGE_DATE})."
            ),
            "language_review": "English-only initial launch; official localization still in roadmap.",
            "reviewed_candidates": cands,
        }
    new_seo = json.dumps(seo, ensure_ascii=False, indent=2) + "\n"
    new_seo_bytes = new_seo.replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)

    subprocess.run(
        [
            sys.executable,
            "-c",
            f"import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            f"root = Path('.').resolve(); "
            f"[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'{GAME_SLUG}').rglob('*.html')) "
            f"if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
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
        f"{SITE}{BASE}download-and-platforms/",
        f"{SITE}{BASE}codes/",
        f"{SITE}{BASE}crash-and-save-fixes/",
        f"{SITE}{BASE}secrets-and-locations/",
        f"{SITE}{BASE}beginners-guide-and-best-team/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol
        pl.write_bytes(raw_pl + add_bytes)


def build(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    data = load_data()
    codes_data = load_codes()
    email = load_contact_email()
    as_of_dt, as_of_date = parse_as_of(argv, codes_data)
    codes_eval = evaluate_codes(codes_data, as_of_dt, as_of_date)

    home_html, home_qs = build_home(data, codes_eval)
    dl_html, dl_qs = build_download_platforms(data)
    cd_html, cd_qs = build_codes(data, codes_data, codes_eval)
    fx_html, fx_qs = build_crash_fixes(data)
    sc_html, sc_qs = build_secrets_locations(data)
    bg_html, bg_qs = build_beginner_team(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, codes_eval, email)

    outputs = [
        (f"{GAME_SLUG}/index.html", home_html, home_qs),
        (f"{GAME_SLUG}/download-and-platforms/index.html", dl_html, dl_qs),
        (f"{GAME_SLUG}/codes/index.html", cd_html, cd_qs),
        (f"{GAME_SLUG}/crash-and-save-fixes/index.html", fx_html, fx_qs),
        (f"{GAME_SLUG}/secrets-and-locations/index.html", sc_html, sc_qs),
        (f"{GAME_SLUG}/beginners-guide-and-best-team/index.html", bg_html, bg_qs),
        (f"{GAME_SLUG}/about/index.html", about_html, []),
        (f"{GAME_SLUG}/contact/index.html", contact_html, []),
        (f"{GAME_SLUG}/404.html", e404_html, []),
    ]
    faq_map = {}
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(clean_html(html), encoding="utf-8", newline="\n")
        faq_map[rel] = qs

    register_seo_and_pages_list(faq_map)

    # Apply site-wide Umami + fresh game-seo JSON-LD in a fresh subprocess so CFG reloads cleanly
    subprocess.run(
        [
            sys.executable,
            "-c",
            f"import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from site_analytics import write_html; "
            f"root = Path('.').resolve(); "
            f"[write_html(fp, fp.read_text(encoding='utf-8'), encoding='utf-8') for fp in sorted((root/'{GAME_SLUG}').rglob('*.html'))]",
        ],
        cwd=ROOT,
        check=True,
    )

    patch_privacy()
    sync_integrations_tools_script()
    sync_game_sections(data, codes_eval)

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), GAME_SLUG],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, GAME_SLUG)
    f404 = ROOT / f"{GAME_SLUG}/404.html"
    t404 = f404.read_text(encoding="utf-8")
    t404 = rp.re.sub(
        r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)',
        lambda x: x[1] + rp.nav_html(m, "") + x[2],
        t404,
        flags=rp.re.S,
    )
    t404 = rp.re.sub(r"<footer\b[^>]*>.*?</footer>", rp.footer_html(m), t404, flags=rp.re.S)
    f404.write_text(clean_html(t404), encoding="utf-8", newline="\n")

    register_seo_and_pages_list(faq_map)
    print(f"Built {len(outputs)} Pokémon Gamma Emerald pages (as_of={as_of_date}, reported_ea={len(codes_eval['reported_ea'])}, legacy_demo={len(codes_eval['legacy_demo'])}).")


def _assert_section(html, pattern, expected_substr, label):
    m = re.search(pattern, html, re.S)
    if not m or expected_substr not in m.group(0):
        raise RuntimeError(f"[{label}] Expected {expected_substr!r} in section matching {pattern!r}")


def run_self_test():
    """Pure in-memory stdlib regression suite (safe inside read-only sandboxes)."""
    data = load_data()
    codes_data = load_codes()
    email = load_contact_email()
    n_plat = len(data["platforms"])
    n_picks = len(data["early_team_picks"])

    # 1. Baseline (--as-of-updated) partitioned assertions
    dt0, d0 = parse_as_of(["--as-of-updated"], codes_data)
    ev0 = evaluate_codes(codes_data, dt0, d0)
    n_ea0 = len(ev0["reported_ea"])
    n_demo0 = len(ev0["legacy_demo"])
    if n_ea0 != 2 or n_demo0 != 1:
        raise RuntimeError(f"[baseline] Expected 2 reported_ea / 1 legacy_demo, got {n_ea0}/{n_demo0}")

    home0, _ = build_home(data, ev0)
    cd0, _ = build_codes(data, codes_data, ev0)
    dl0, _ = build_download_platforms(data)
    bg0, _ = build_beginner_team(data)
    ab0, _, e4040 = build_trust_and_404(data, ev0, email)

    _assert_section(cd0, r'<meta name="description" content="[^"]+"', f"Track {n_ea0} community-reported Early Access", "codes-meta")
    _assert_section(cd0, r'<div class="answer-panel">.*?</div>\s*<nav', f"{n_ea0} reported Early Access codes", "codes-answer")
    _assert_section(cd0, r'<section id="faq".*?</section>', f"currently lists {n_ea0} community-reported Early Access codes", "codes-faq")
    _assert_section(dl0, r'data-filter-status[^>]*>.*?</p>', f"Showing {n_plat} of {n_plat} platforms", "dl-status")
    _assert_section(dl0, r'<section id="pc-install".*?</section>', "windows.rar", "dl-gj-rar")
    _assert_section(dl0, r'<section id="pc-install".*?</section>', "gamma-emerald-ea-windows.zip", "dl-itch-zip")
    _assert_section(bg0, r'data-filter-status[^>]*>.*?</p>', f"Showing {n_picks} of {n_picks} team picks", "bg-status")
    _assert_section(home0, r'<section class="pge-hero">.*?</section>', f"{n_ea0} reported Mystery Gift codes", "home-hero")
    _assert_section(ab0, r'<main id="main">.*?</main>', f"{n_ea0} community-reported Early Access Mystery Gift codes", "about")
    _assert_section(e4040, r'<main id="main">.*?</main>', f"Mystery Gift Codes ({n_ea0} Reported EA)", "404")

    # 2. UTC timezone normalization equivalence (same instant in +02:00 vs Z must yield identical results)
    dt_tz1, d_tz1 = parse_as_of(["--as-of", "2026-08-26T00:30:00+02:00"], codes_data)
    dt_tz2, d_tz2 = parse_as_of(["--as-of", "2026-08-25T22:30:00Z"], codes_data)
    if d_tz1 != "2026-08-25" or d_tz1 != d_tz2 or dt_tz1 != dt_tz2:
        raise RuntimeError(f"[utc-tz] Same instant produced different UTC dates: {d_tz1} vs {d_tz2}")
    ev_tz1 = evaluate_codes(codes_data, dt_tz1, d_tz1)
    ev_tz2 = evaluate_codes(codes_data, dt_tz2, d_tz2)
    if len(ev_tz1["reported_ea"]) != 0 or len(ev_tz2["reported_ea"]) != 0:
        raise RuntimeError(f"[utc-tz] Expected 0 EA codes at 2026-08-25 UTC, got {ev_tz1['reported_ea']} / {ev_tz2['reported_ea']}")

    # 3. Historical replay decoupling & build_scope isolation (2026-06-01 has 0 EA codes, 1 legacy demo code)
    dt_rep, d_rep = parse_as_of(["--as-of", "2026-06-01"], codes_data)
    ev_rep = evaluate_codes(codes_data, dt_rep, d_rep)
    if len(ev_rep["reported_ea"]) != 0 or len(ev_rep["legacy_demo"]) != 1 or ev_rep["legacy_demo"][0]["code"] != "ICHOOSEYOU":
        raise RuntimeError(f"[replay-2026-06-01] Expected 0 EA / 1 legacy demo ICHOOSEYOU, got {ev_rep}")
    cd_rep, _ = build_codes(data, codes_data, ev_rep)
    _assert_section(cd_rep, r'<div class="answer-panel">.*?</div>\s*<nav', f"0 reported Early Access codes (1 legacy demo) as of 2026-06-01 UTC · source checked {codes_data['updated']}", "replay-date")
    _assert_section(cd_rep, r'<section id="faq".*?</section>', "As of 2026-06-01 UTC, 0 Early Access codes are recorded", "replay-faq-scope")
    if "SLUGMAD33Z" in cd_rep or "ZAPPY" in cd_rep or "v1.13." in cd_rep:
        raise RuntimeError("[replay-2026-06-01] Future EA code names or v1.13.x version leaked into historical replay")

    # 4. Exact expiry boundary (explicit expires_at <= as_of_dt)
    mut_exp = copy.deepcopy(codes_data)
    mut_exp["codes"][0]["expires_at"] = "2026-10-01T00:00:00Z"
    dt_exp, d_exp = parse_as_of(["--as-of", "2026-10-01T00:00:00Z"], mut_exp)
    ev_exp = evaluate_codes(mut_exp, dt_exp, d_exp)
    if len(ev_exp["reported_ea"]) != 1 or len(ev_exp["expired"]) != 1:
        raise RuntimeError(f"[exact-expiry] Expected 1 EA / 1 expired at exact boundary, got {ev_exp}")

    # 5. Past review_by warning trigger (without marking expired)
    dt_rev, d_rev = parse_as_of(["--as-of", "2027-01-07"], codes_data)
    ev_rev = evaluate_codes(codes_data, dt_rev, d_rev)
    if len(ev_rev["reported_ea"]) != 2 or len(ev_rev["needs_review"]) != 2:
        raise RuntimeError(f"[review-by] Expected 2 EA + 2 needs_review, got {len(ev_rev['reported_ea'])}/{len(ev_rev['needs_review'])}")
    cd_rev, _ = build_codes(data, codes_data, ev_rev)
    _assert_section(cd_rev, r'<div class="answer-panel">.*?</div>\s*<nav', "Manual re-check due", "review-callout")

    # 6. Zero EA codes graceful fallback
    mut_zero = copy.deepcopy(codes_data)
    for c in mut_zero["codes"]:
        if c.get("build_scope") == "early_access":
            c["expires_at"] = "2026-09-01T00:00:00Z"
    ev_zero = evaluate_codes(mut_zero, dt0, d0)
    if len(ev_zero["reported_ea"]) != 0:
        raise RuntimeError("[zero-ea] Expected 0 reported EA codes")
    cd_zero, _ = build_codes(data, mut_zero, ev_zero)
    home_zero, _ = build_home(data, ev_zero)
    _assert_section(cd_zero, r'<div class="answer-panel">.*?</div>\s*<nav', "0 reported Early Access codes", "zero-codes-answer")
    _assert_section(home_zero, r'<section class="hub-band" id="live-preview">.*?</section>', "No Early Access Mystery Gift codes recorded", "zero-home")

    # 7. Pop-1 mutation test (platforms, team picks, EA codes) + pure in-memory register_page.apply_page() check
    mut_data = copy.deepcopy(data)
    mut_data["platforms"].pop()
    mut_data["early_team_picks"].pop()
    mut_codes = copy.deepcopy(codes_data)
    mut_codes["codes"] = [c for c in mut_codes["codes"] if c["code"] != "SLUGMAD33Z"]
    ev_mut = evaluate_codes(mut_codes, dt0, d0)

    dl_mut, _ = build_download_platforms(mut_data)
    bg_mut, _ = build_beginner_team(mut_data)
    cd_mut, _ = build_codes(mut_data, mut_codes, ev_mut)
    ab_mut, _, e404_mut = build_trust_and_404(mut_data, ev_mut, email)

    _assert_section(dl_mut, r'data-filter-status[^>]*>.*?</p>', f"Showing {n_plat - 1} of {n_plat - 1} platforms", "mut-dl")
    _assert_section(bg_mut, r'data-filter-status[^>]*>.*?</p>', f"Showing {n_picks - 1} of {n_picks - 1} team picks", "mut-bg")
    _assert_section(cd_mut, r'<meta name="description" content="[^"]+"', f"Track {n_ea0 - 1} community-reported Early Access", "mut-cd-meta")
    _assert_section(ab_mut, r'<main id="main">.*?</main>', f"{n_ea0 - 1} community-reported Early Access Mystery Gift codes", "mut-about")
    _assert_section(e404_mut, r'<main id="main">.*?</main>', f"Mystery Gift Codes ({n_ea0 - 1} Reported EA)", "mut-404")

    import register_page as rp
    m = rp.load(ROOT, GAME_SLUG)
    applied = rp.apply_page(cd_mut, m, "codes")
    if 'class="crumbs"' not in applied or 'class="site-footer" data-reg' not in applied:
        raise RuntimeError("[mut-register] register_page.apply_page did not inject breadcrumbs/footer")
    if f"{n_ea0 - 1} reported Early Access codes" not in applied:
        raise RuntimeError("[mut-register] mutated code count lost after register_page.apply_page")

    print(
        f"build_pokemon_gamma_emerald.py --self-test PASS "
        f"(ea={n_ea0}->{n_ea0-1}, zero=0, utc_tz=OK, replay=2026-06-01, review_by=OK, platforms={n_plat}->{n_plat-1}, picks={n_picks}->{n_picks-1})."
    )


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_self_test()
    else:
        build()
