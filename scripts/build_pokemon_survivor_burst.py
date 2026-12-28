"""Build the Pokémon Survivor Burst game hub, 6 core guides, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Game & leaderboard data: data/pokemon-survivor-burst-data.json
- Page manifest: data/pokemon-survivor-burst-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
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
BASE = "/pokemon-survivor-burst/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'

MODE_LABELS = {
    "classic": "Classic (15m)",
    "rush": "Rush (Bosses)",
    "tower": "Tower (50 Floors)",
    "endless": "Endless",
    "season": "Seasonal Breach (S1–3)",
}

ALLOWED_FAQ_TAGS = {"a", "strong", "em", "code"}


def asset_hash(rel_path):
    """LF-normalized 8-char SHA-256 cache-busting hash for text assets."""
    fp = ROOT / rel_path
    if not fp.is_file():
        raise FileNotFoundError(f"Missing referenced static asset: {fp}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def img_dims(rel_path):
    """Read real PNG/WebP pixel dimensions using Python stdlib only (zero third-party CI deps)."""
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
    raise ValueError(f"Unsupported image header for stdlib dimension parser: {fp}")


def sanitize_faq_html(text):
    """Allow only safe plain text or whitelisted inline tags (a/strong/em/code)."""
    def check_tag(m):
        slash, tag, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if tag not in ALLOWED_FAQ_TAGS:
            return escape(m.group(0))
        if slash:
            return f"</{tag}>"
        if tag == "a":
            href_m = re.search(r'href="([^"]+)"', attrs)
            if not href_m:
                return ""
            href = href_m.group(1)
            if not (href.startswith("/") or href.startswith("#") or href.startswith("https://")):
                return ""
            return f'<a href="{escape(href, quote=True)}">'
        return f"<{tag}>"
    return re.sub(r"<(/?)([a-zA-Z0-9]+)([^>]*)>", check_tag, text)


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


def filter_secret_passwords(codes_meta, as_of_dt):
    """Filter password entries by added lower bound and expires_at upper bound; flag review_by."""
    active = []
    review_overdue = False
    meta_rb = parse_iso_dt(codes_meta.get("review_by"))
    if meta_rb and as_of_dt > meta_rb:
        review_overdue = True
    for item in codes_meta.get("secret_passwords", []):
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


def verify_leaderboard_integrity(data):
    """Enforce exact top-window slot conservation and true max-level/score consistency."""
    lt = data["leaderboard_tiers"]
    roster = data["roster"]
    by_id = {r["id"]: r for r in roster}
    expected_total = 0
    for mode, md in lt.items():
        win = int(md["top_window"])
        expected_total += win
        cnt_sum = sum(int(c) for _, c in md["top_window_counts"])
        if cnt_sum != win:
            raise RuntimeError(f"Mode {mode} top-window conservation failed: {cnt_sum} != {win}")
        for run in md["top_runs"]:
            pk = run["pokemon_id"]
            if pk not in by_id:
                raise RuntimeError(f"Top run pokemon {pk} missing from roster")
            if int(run["level"]) > int(by_id[pk]["best_level"]):
                raise RuntimeError(f"Peak level mismatch for {pk}: top run Lv.{run['level']} > roster Lv.{by_id[pk]['best_level']}")
            if int(run["score"]) > int(by_id[pk]["best_score"]):
                raise RuntimeError(f"Best score mismatch for {pk}: top run {run['score']} > roster {by_id[pk]['best_score']}")
    roster_slot_sum = sum(int(r["top_slots_total"]) for r in roster)
    if roster_slot_sum != expected_total:
        raise RuntimeError(f"Global top-slot conservation failed: roster sum {roster_slot_sum} != {expected_total}")


def verify_code_clocks(data, shell):
    """Mandatory 5-tier in-memory clock + rendered HTML regression checks using deterministic fixtures (no assert)."""
    sample_items = data["codes_meta"].get("secret_passwords", [])
    fixture_items = [
        {
            "code": "FIXTURE-ALPHA",
            "unlock_target": "Psyduck (Golduck line)",
            "pokemon_id": "PSYDUCK",
            "where": "Choose a Pokémon select screen",
            "added": "2026-09-25",
            "expires_at": None,
            "review_by": "2027-01-02",
            "source_tier": "Community-Reported",
            "notes": "Synthetic fixture entry with null expires_at.",
        },
        {
            "code": "FIXTURE-BETA",
            "unlock_target": "Whismur (Loudred / Exploud line)",
            "pokemon_id": "WHISMUR",
            "where": "Choose a Pokémon select screen",
            "added": "2026-09-25",
            "expires_at": None,
            "review_by": "2027-01-02",
            "source_tier": "Community-Reported",
            "notes": "Synthetic fixture entry with null expires_at.",
        },
    ]
    fixture_cm = dict(data["codes_meta"], review_by="2027-01-02", secret_passwords=fixture_items)
    fixture_data = dict(data, codes_meta=fixture_cm)

    # 1. Historical replay before added date hides future entries
    past_dt = parse_iso_dt("2026-09-01T12:00:00Z")
    past_active, past_overdue = filter_secret_passwords(fixture_cm, past_dt)
    if len(past_active) != 0 or past_overdue:
        raise RuntimeError(f"Clock replay check failed: expected 0 active / not overdue, got {len(past_active)} / {past_overdue}")

    # 2. Past review_by with explicit expires_at=None triggers manual review warning without auto-expiring
    late_dt = parse_iso_dt("2027-02-01T12:00:00Z")
    late_active, late_overdue = filter_secret_passwords(fixture_cm, late_dt)
    if len(late_active) != len(fixture_items) or not late_overdue:
        raise RuntimeError(f"Clock review_by check failed: got {len(late_active)} active, overdue={late_overdue}")
    late_codes_html, _ = build_codes(fixture_data, late_active, late_overdue, shell)
    if "Pending manual re-check" not in late_codes_html:
        raise RuntimeError("Overdue review_by warning missing from rendered /codes/ HTML")

    # 3. Non-null expires_at properly removes expired entry from both filter & rendered HTML
    exp_items = [dict(fixture_items[0], expires_at="2026-12-01T00:00:00Z"), fixture_items[1]]
    exp_cm = dict(fixture_cm, secret_passwords=exp_items)
    exp_data = dict(data, codes_meta=exp_cm)
    exp_active, exp_overdue = filter_secret_passwords(exp_cm, parse_iso_dt(data["updated"]))
    if len(exp_active) != 1 or exp_active[0]["code"] != "FIXTURE-BETA":
        raise RuntimeError("Non-null expires_at failed to exclude expired entry")
    exp_html, _ = build_codes(exp_data, exp_active, exp_overdue, shell)
    if "FIXTURE-ALPHA" in exp_html or "FIXTURE-BETA" not in exp_html:
        raise RuntimeError("Single-expired rendering check failed on /codes/ HTML")
    exp_poke_html, _ = build_pokemon_db(exp_data, exp_active, shell)
    if "Check Current Unlock Status" not in exp_poke_html:
        raise RuntimeError("Expired password unlock fallback missing neutral status label on /pokemon/ HTML")

    # 4. Zero-active state (all expired or empty) leaves zero old password strings across ALL pages
    all_check_codes = [p["code"] for p in sample_items] + [p["code"] for p in fixture_items]
    for builder_name, html_out in [
        ("home", build_home(data, [], shell)[0]),
        ("codes", build_codes(data, [], False, shell)[0]),
        ("pokemon", build_pokemon_db(data, [], shell)[0]),
        ("beginners", build_beginners(data, [], shell)[0]),
        ("about", build_trust_and_404(data, "contact@megabonk.org", [], shell)[0]),
    ]:
        for leaked in all_check_codes:
            if leaked in html_out:
                raise RuntimeError(f"Zero-active leak: {leaked} still present in rendered {builder_name} HTML")

    # 5. Production data resilience: mutating any currently-active real entry (or all entries) to expired must filter and render cleanly
    ref_dt = parse_iso_dt(data["updated"])
    base_active, _ = filter_secret_passwords(data["codes_meta"], ref_dt)
    if base_active:
        for idx, target in enumerate(base_active):
            mutated_one = [
                (dict(p, expires_at="2026-12-18T23:59:59Z") if p["code"] == target["code"] else dict(p))
                for p in sample_items
            ]
            m_cm = dict(data["codes_meta"], secret_passwords=mutated_one)
            m_data = dict(data, codes_meta=m_cm)
            m_act, m_ov = filter_secret_passwords(m_cm, ref_dt)
            if len(m_act) != len(base_active) - 1:
                raise RuntimeError(f"Production single-expired[{idx}] check failed: expected {len(base_active) - 1}, got {len(m_act)}")
            m_html, _ = build_codes(m_data, m_act, m_ov, shell)
            if target["code"] in m_html:
                raise RuntimeError(f"Production single-expired[{idx}] leaked expired code {target['code']}")
    all_exp = [dict(p, expires_at="2026-12-18T23:59:59Z") for p in sample_items]
    m_all_cm = dict(data["codes_meta"], secret_passwords=all_exp)
    m_all_data = dict(data, codes_meta=m_all_cm)
    m_all_act, m_all_ov = filter_secret_passwords(m_all_cm, ref_dt)
    if len(m_all_act) != 0:
        raise RuntimeError(f"Production all-expired check failed: expected 0, got {len(m_all_act)}")
    m_all_html, _ = build_codes(m_all_data, m_all_act, m_all_ov, shell)
    for p in sample_items:
        if p["code"] in m_all_html:
            raise RuntimeError(f"Production all-expired leaked expired code {p['code']}")


def load_data():
    return json.loads((ROOT / "data/pokemon-survivor-burst-data.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def fmt_int(n):
    return f"{int(n):,}"


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def poke_icon(row, size=34):
    src = row.get("icon", "")
    if not src:
        return ""
    w, h = img_dims(src)
    return f'<img class="poke-icon" src="{escape(src, quote=True)}" width="{w}" height="{h}" alt="" loading="lazy">'


def fig(stem, alt, eager=False, caption=""):
    """Render responsive gameplay screenshot without redundant figcaption (00 §4 / check_game_image_captions)."""
    src800 = f"/assets/pokemon-survivor-burst/{stem}-800.webp"
    src1280 = f"/assets/pokemon-survivor-burst/{stem}-1280.webp"
    w, h = img_dims(src1280)
    ld = "eager" if eager else "lazy"
    return (
        f'<figure class="shot"><img src="{src1280}" srcset="{src800} 800w, {src1280} 1280w" '
        f'sizes="(max-width:900px) calc(100vw - 32px), 920px" width="{w}" height="{h}" '
        f'loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'
    )


def faq_block(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{sanitize_faq_html(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def clean_trailing_ws(html):
    lines = [line.rstrip(" \t") for line in html.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def format_pw_inline(active_passwords):
    """Format active community-reported password list dynamically (empty-safe)."""
    if not active_passwords:
        return ""
    return ", ".join(p["code"] for p in active_passwords)


def format_pw_code_tags(active_passwords):
    if not active_passwords:
        return ""
    return ", ".join(f'<code>{escape(p["code"])}</code>' for p in active_passwords)


def make_shell(hashes):
    theme_href = f'/assets/pokemon-survivor-burst/theme.css?v={hashes["theme"]}'
    hub_href = f'/assets/pokemon-survivor-burst/hub.css?v={hashes["hub"]}'
    tools_src = f'/assets/pokemon-survivor-burst/tools.js?v={hashes["tools"]}'

    def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
        og_type = "website" if home else "article"
        cls = "psb-theme guide-layout " + ("psb-hub" if home else "psb-guide")
        fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
        robots = '<meta name="robots" content="noindex,follow">' if error else ""
        ads = "" if (trust or error) else AD
        extra_css = f'<link rel="stylesheet" href="{hub_href}">' if home else ""
        extra_js = f'<script defer src="{tools_src}"></script>' if tools else ""
        return clean_trailing_ws(
            f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)}</title>'
            f'<meta name="description" content="{escape(desc, quote=True)}">'
            f'<link rel="canonical" href="{SITE}{route}">'
            f'{robots}'
            f'<meta property="og:type" content="{og_type}">'
            f'<meta property="og:title" content="{escape(title, quote=True)}">'
            f'<meta property="og:description" content="{escape(desc, quote=True)}">'
            f'<meta property="og:url" content="{SITE}{route}">'
            f'<meta property="og:image" content="{SITE}{og_image}">'
            f'<link rel="icon" href="/assets/pokemon-survivor-burst/favicon.ico">'
            f'<link rel="icon" type="image/svg+xml" href="/assets/pokemon-survivor-burst/favicon.svg">'
            f'<link rel="apple-touch-icon" href="/assets/pokemon-survivor-burst/apple-touch-icon.png">'
            f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
            f'<link rel="stylesheet" href="{theme_href}">{extra_css}'
            f'{ads}{extra_js}</head>'
            f'<body class="{cls}"{fmt_attr}>'
            f'<a class="skip" href="#main">Skip to content</a>'
            f'<header class="top"><div class="wrap">'
            f'<a class="brand" href="{BASE}">'
            f'<img src="/assets/pokemon-survivor-burst/logo.svg" width="38" height="38" alt="">'
            f'<span><span class="brand-title">Pokémon Survivor Burst</span><small>Codes, Updates &amp; Roster</small></span></a>'
            f'<nav class="desktop-nav" aria-label="Pokémon Survivor Burst guides"></nav>'
            f'<details class="mobile-nav"><summary>Menu</summary>'
            f'<nav class="mobile-links" aria-label="Pokémon Survivor Burst guides"></nav></details>'
            f'</div></header>'
            f'{main_html}'
            f'<footer class="site-footer"></footer></body></html>'
        )
    return shell


def build_home(data, active_passwords, shell):
    g = data["game"]
    by_id = {r["id"]: r for r in data["roster"]}
    n_roster = len(data["roster"])
    n_regional = sum(1 for r in data["roster"] if r["unlock_tag"] == "Regional Form")
    n_patches = len(data["patches"])
    n_pw = len(active_passwords)
    latest = data["patches"][0]
    oldest = data["patches"][-1]
    pw_tags = format_pw_code_tags(active_passwords)
    pw_plain = format_pw_inline(active_passwords)

    pw_card_blurb = (
        f"{n_pw} community-reported select-screen unlock passwords plus why PokéSurvivor gift codes do not apply here."
        if n_pw else
        "Current password system status plus why PokéSurvivor gift codes do not apply to this game."
    )
    pw_preview_p = (
        f'{n_pw} community-reported select-screen unlock passwords tracked ({pw_tags}) and 0 web-style gift codes. Looking for JPTER78\'s browser game? <a href="/poke-survivor/">Switch to PokéSurvivor →</a>'
        if n_pw else
        '0 active unlock passwords currently listed and 0 web-style gift codes. Looking for JPTER78\'s browser game? <a href="/poke-survivor/">Switch to PokéSurvivor →</a>'
    )
    pw_group_desc = (
        f"Community-reported passwords ({pw_plain}), name password protection, and PokéSurvivor disambiguation."
        if n_pw else
        "Secret password status, name password protection, and PokéSurvivor disambiguation."
    )

    cards = [
        (BASE + "codes/", by_id["PSYDUCK"]["icon"], "Codes & Secret Passwords", pw_card_blurb),
        (BASE + "updates/", by_id["MEWTWO"]["icon"], f"{g['current_version']} Patch Notes", f"New Year Event, Event Certificates, Raid Banners, Cloud Save fix, and {n_patches} official updates back to v2.0."),
        (BASE + "download/", by_id["ROTOM"]["icon"], "Download & Platforms", "Official Windows, macOS, Linux, and Android launchers, iOS status, and save migration."),
        (BASE + "tier-list/", by_id["KYOGRE"]["icon"], "5-Mode Tier List", "Official leaderboard rankings for Classic, Rush, Tower, Endless, and Seasonal Breach."),
        (BASE + "pokemon/", by_id["BULBASAUR"]["icon"], f"All {n_roster} Ranked Pokémon", f"Filterable roster of all {n_roster} leaderboard-ranked playable Pokémon with icons and records."),
        (BASE + "beginners-guide/", by_id["RIOLU"]["icon"], "Beginner's Guide & Controls", "Dash, Burst, ×3 speed keybinds, Castform Weather values, Tomes, and Magikarp tips."),
    ]
    cart_cards_html = "".join(
        f'<a class="psb-cart-card{" psb-cart-wide" if idx == 4 else ""}" href="{href}">'
        f'<span class="psb-sprite-box"><img src="{ic}" width="42" height="42" alt="" loading="eager"></span>'
        f'<div class="psb-cart-body"><h3>{escape(t)}</h3><p>{escape(p)}</p></div>'
        f'<span class="psb-cart-go" aria-hidden="true">→</span></a>'
        for idx, (href, ic, t, p) in enumerate(cards)
    )

    podium_chips = []
    for mode_key, label in [("classic", "Classic #1"), ("rush", "Rush #1"), ("tower", "Tower #1"), ("endless", "Endless #1"), ("season", "Breach #1")]:
        run = data["leaderboard_tiers"][mode_key]["top_runs"][0]
        pk = by_id[run["pokemon_id"]]
        podium_chips.append(
            f'<a class="psb-podium-slot" href="{BASE}tier-list/?mode={mode_key}#tier-board">'
            f'<span class="psb-podium-mode">{label}</span>'
            f'<div class="psb-podium-unit">{poke_icon(pk, 36)}<strong>{escape(pk["name"])}</strong></div></a>'
        )
    podium_html = "".join(podium_chips)

    recent_items = "".join(
        f'<li><span class="u-date">{escape(p["date"])} · Ver {escape(p["version"])}</span><br>'
        f'<strong>{escape(p["title"])}:</strong> {escape(p["highlights"][0])} '
        f'<a href="{BASE}updates/#v-{escape(p["version"].replace(".", "-"))}">Read patch notes →</a></li>'
        for p in data["patches"][:4]
    )

    faq_codes_ans = (
        f"No. Gift codes such as DISCORD-43K, 50KHYPE, and ELEMENTS-WINNER belong to PokéSurvivor, a separate browser game by JPTER78. Pokémon Survivor Burst is a standalone Godot application by ClessioTV; Ver 8.0 introduced a special-code unlock system with community-reported select-screen passwords ({pw_plain}) rather than gift-ticket promo codes."
        if n_pw else
        "No. Gift codes such as DISCORD-43K, 50KHYPE, and ELEMENTS-WINNER belong to PokéSurvivor, a separate browser game by JPTER78. Pokémon Survivor Burst is a standalone Godot application by ClessioTV with no gift-ticket promo code system."
    )

    faqs = [
        ("Does Pokémon Survivor Burst have gift codes like DISCORD-43K?", faq_codes_ans),
        ("What is the latest version of Pokémon Survivor Burst?", f"The latest release is {g['current_version']} ({g['current_patch_name']}, {g['current_patch_date']}), which added the New Year Event, a dedicated New Year Event Leaderboard, exclusive Event Certificates for obtaining past event Pokémon, Raid Banners for Player Profiles, new Prestige Forms, a new playable Pokémon, and a Retro Forms Cloud Save synchronization fix."),
        ("Can you play Pokémon Survivor Burst on Android, iOS, or in a browser?", "Windows, macOS, Linux, and Android have official dedicated launchers on Clessio's itch.io page and Eevee Expo. There is no native iOS version due to Apple licensing restrictions, no official browser build is distributed, and it is not a GBA ROM."),
        ("How many playable Pokémon are tracked on the official leaderboard?", f"Our {data['updated_display']} snapshot of the official leaderboard records {n_roster} distinct playable Pokémon across Classic, Rush, Tower, Endless, and Seasonal Breach (Seasons 1–3 combined), including {n_regional} regional forms."),
        ("Which Pokémon dominate the current leaderboards?", "Top picks depend on the mode: Kyogre leads Classic (35/100), Rush (42/100), and Tower (10/100) by Top-100 volume, Axew holds the #1 scores in Rush (6,376,802 in 42s) and Tower (4,715,610, Floor 50), Mew dominates Endless (15/97 entries and #1 score 1,315,370,443), and Mewtwo leads Seasonal Breach (26/100 across Seasons 1–3)."),
        ("How do you keep your save file when switching to the v11.4.0+ launcher?", "Keep your previous Pokémon Survivor Burst installation on your device before running the new dedicated launcher so it migrates your save automatically. In Ver 11.6.0+, if you own Retro Forms, upload your save containing those Retro Forms to the Cloud before restoring it on another device."),
    ]

    hw, hh = img_dims("/assets/pokemon-survivor-burst/promo/hero-burst-1280.webp")
    main = f'''<section class="hero-band">
  <div class="wrap hero-grid">
    <div>
      <p class="hero-kicker"><span class="psb-arcade-tag">{escape(g["current_version"])} LIVE</span><span>GODOT 4.7 SURVIVOR ROGUELIKE · UPDATED {escape(data["updated_display"]).upper()}</span></p>
      <h1>Pokémon Survivor Burst Guide &amp; Wiki</h1>
      <p class="hero-sub">Check community-reported unlock passwords, track {g["current_version"]} New Year Event &amp; Event Certificates changes, install the right platform launcher, and filter all {n_roster} leaderboard-ranked playable Pokémon.</p>
      <div class="status-strip">
        <span class="status-pill">Win · macOS · Linux · Android</span>
        <span class="status-pill">Free Fan Game</span>
        <span class="status-pill">{n_roster} Ranked Pokémon</span>
      </div>
      <div class="hero-actions">
        <a class="btn" href="{BASE}codes/">Codes &amp; Passwords</a>
        <a class="btn btn-outline" href="{BASE}pokemon/">All {n_roster} Pokémon</a>
        <a class="btn btn-outline" href="{escape(g["itch_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Official itch.io</a>
      </div>
    </div>
    <div class="hero-media">
      <div class="psb-screen-bar"><span>BURST TERMINAL // NEW YEAR EVENT</span><span class="psb-led">● LIVE</span></div>
      <img src="/assets/pokemon-survivor-burst/promo/hero-burst-1280.webp" srcset="/assets/pokemon-survivor-burst/promo/hero-burst-800.webp 800w, /assets/pokemon-survivor-burst/promo/hero-burst-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 24px), 460px" width="{hw}" height="{hh}" loading="eager" alt="Lucario firing an expanding blue Burst ring against a swarm on Floor 28 of Tower Mode in Pokémon Survivor Burst">
    </div>
  </div>
</section>
<div class="psb-podium-wrap">
  <div class="wrap">
    <div class="psb-podium-bar" aria-label="Official Leaderboard #1 Picks across 5 modes">
      <div class="psb-podium-head">
        <strong>Official 5-Mode Leaderboard #1 Leaders</strong>
        <a href="{BASE}tier-list/">Compare all 5 modes →</a>
      </div>
      <div class="psb-podium-grid">{podium_html}</div>
    </div>
  </div>
</div>
<main class="wrap" id="main">
  <section class="hub-section" id="start" data-hub-entries aria-label="Core Pokémon Survivor Burst guides">
    <div class="psb-console-layout">
      <aside class="psb-pw-terminal" aria-label="Secret passwords and version terminal">
        <span class="psb-term-tag">PASSWORD &amp; LAUNCHER STATUS</span>
        <h2>{escape(g["current_version"])} Snapshot</h2>
        <p>{pw_preview_p}</p>
        <div class="psb-term-meta">
          <div><span>Latest Patch</span><strong>{escape(latest["version"])} ({escape(latest["date"])})</strong></div>
          <div><span>Platforms</span><strong>Win · Mac · Linux · Android</strong></div>
        </div>
        <a class="psb-term-btn" href="{BASE}codes/">Open Passwords &amp; Unlock Guide →</a>
      </aside>
      <div class="psb-cart-grid">{cart_cards_html}</div>
    </div>
  </section>

  <section class="hub-section" id="meta-preview">
    <h2>Live Snapshot ({escape(g["current_version"])} · {escape(data["updated_display"])})</h2>
    <div class="preview-grid">
      <div class="preview-card">
        <strong>Latest Update: {escape(latest["title"])}</strong>
        <p>{escape(latest["highlights"][0])} {escape(latest["highlights"][1])}</p>
        <p><a href="{BASE}updates/">Full {n_patches}-patch changelog →</a></p>
      </div>
      <div class="preview-card">
        <strong>Quick Roster Filters</strong>
        <p>Filter all {n_roster} ranked Pokémon by unlock method, regional forms, or mode standings.</p>
        <p><a href="{BASE}pokemon/?unlock=Starter#roster-table">Filter Starters</a> · <a href="{BASE}pokemon/?unlock=Secret+Password#roster-table">Filter Password Unlocks</a></p>
      </div>
    </div>
  </section>

  <section class="hub-section" id="updates">
    <h2>Latest Updates &amp; Patch Highlights</h2>
    <ul class="updates-list">{recent_items}</ul>
  </section>

  <section class="hub-section" id="guides">
    <h2>All Section Guides by Task</h2>
    <div class="group-grid">
      <div class="group-card">
        <h3>Codes, Downloads &amp; Patch Tracking</h3>
        <ul>
          <li><a href="{BASE}codes/">Codes &amp; Secret Passwords</a> — {escape(pw_group_desc)}</li>
          <li><a href="{BASE}updates/">{escape(g["current_version"])} Updates &amp; Changelog</a> — Filterable archive from v{escape(latest["version"])} back to v{escape(oldest["version"])}.</li>
          <li><a href="{BASE}download/">Download &amp; Platform Setup</a> — Windows, macOS, Linux, Android, Steam Deck Linux setup, iOS status, and save migration.</li>
        </ul>
      </div>
      <div class="group-card">
        <h3>Roster, Meta &amp; Gameplay Systems</h3>
        <ul>
          <li><a href="{BASE}tier-list/">5-Mode Leaderboard Tier List</a> — Full Top-window share ({data["leaderboard_window_total"]} slots) and #1 records across Classic, Rush, Tower, Endless, and Breach.</li>
          <li><a href="{BASE}pokemon/">All {n_roster} Playable Pokémon Roster</a> — Searchable table with pixel sprites, unlock tags, and true peak levels.</li>
          <li><a href="{BASE}beginners-guide/">Beginner's Guide, Controls &amp; Weather</a> — Keybinds, 7 core modes, Castform Forecast numbers, Tomes, and Magikarp tips.</li>
        </ul>
      </div>
    </div>
  </section>

  <section class="hub-section" id="about-game">
    <h2>About Pokémon Survivor Burst</h2>
    <p><strong>Pokémon Survivor Burst</strong> (also listed as <em>PokéSurvivor Burst</em> on itch.io) is a free, non-commercial Pokémon fan game created by <strong>Clessio (ClessioTV)</strong> and rebuilt in <strong>Godot 4.7</strong> (v10.0.1 onward). You control a Pokémon directly against escalating waves across Classic, Rush, 50-floor Tower, Endless, seasonal Breach/Titan/Distortion, Challenge, 2–4 player Raid, Ver 11.5.0 Arceus Mode, and the Ver 11.6.0 New Year Event, with 9-language support and a live global leaderboard.</p>
  </section>

  <div class="hub-section">{faq_block(faqs)}</div>
</main>'''

    title = "Pokémon Survivor Burst Guide & Wiki: Codes, Updates & Roster"
    desc = (
        f"Pokémon Survivor Burst {g['current_version']} guide: secret passwords ({pw_plain}), New Year Event notes, PC/Mac/Linux/Android downloads, and {n_roster} ranked Pokémon."
        if n_pw else
        f"Pokémon Survivor Burst {g['current_version']} guide: code status, New Year Event notes, PC/Mac/Linux/Android downloads, and all {n_roster} ranked Pokémon."
    )
    return shell(BASE, title, desc, main, "/assets/pokemon-survivor-burst/promo/hero-burst-1280.webp", fmt="hub", home=True), [q for q, _ in faqs]


def build_codes(data, active_passwords, review_overdue, shell):
    g = data["game"]
    cm = data["codes_meta"]
    by_id = {r["id"]: r for r in data["roster"]}
    n_pw = len(active_passwords)
    overdue_note = " · Pending manual re-check" if review_overdue else f" · Next review by {cm['review_by']}"
    pw_plain = format_pw_inline(active_passwords)

    if active_passwords:
        pw_rows = "".join(
            f'<tr>'
            f'<td><code class="code-pill">{escape(p["code"])}</code></td>'
            f'<td><span class="poke-cell">{poke_icon(by_id[p["pokemon_id"]], 32)}<a href="{BASE}pokemon/#poke-{escape(by_id[p["pokemon_id"]]["slug"])}">{escape(p["unlock_target"])}</a></span></td>'
            f'<td>{escape(p["where"])}</td>'
            f'<td>{escape(p["added"])} <span class="badge badge-warn">{escape(p["source_tier"])}</span></td>'
            f'<td><button type="button" class="copy-btn" data-copy="{escape(p["code"], quote=True)}" data-state="idle">Copy</button></td>'
            f'</tr>'
            for p in active_passwords
        )
        quick_text = (
            f"<strong>{n_pw} community-reported select-screen unlock passwords · updated {escape(data['updated_display'])}{escape(overdue_note)}.</strong> "
            f"Gift-ticket promo code system: <strong>Not present</strong>. The passwords below are compiled from community reports (not posted in developer patch notes); test them on the Pokémon select screen."
        )
        step3 = "Type one of the listed passwords (" + " or ".join(f'<code>{escape(p["code"])}</code> for {escape(p["unlock_target"])}' for p in active_passwords) + ") in uppercase with no extra spaces."
        faq1_ans = (
            f"No. As of {g['current_version']} ({data['updated_display']}), Pokémon Survivor Burst has no gift-box redemption menu for coins or gacha tickets. Ver 8.0 added a special-code Pokémon unlock feature, and {n_pw} select-screen unlock passwords ({pw_plain}) are tracked alongside Ver 10.0.1 account-name password protection."
        )
        faq3_q = "Where do you enter secret unlock passwords in Pokémon Survivor Burst?"
        faq3_ans = (
            f"Enter unlock passwords ({pw_plain}) on the Choose a Pokémon selection screen in uppercase with no leading or trailing spaces. Because the developer has not published the exact strings in official patch notes, availability can change with updates."
        )
        desc = f"Community-reported Pokémon Survivor Burst secret unlock passwords ({pw_plain}), {g['current_version']} status, name passwords, and why PokéSurvivor gift codes fail."
    else:
        pw_rows = '<tr><td colspan="5">No community-reported secret passwords are active for this date. Check the official Discord for newly announced unlock codes.</td></tr>'
        quick_text = (
            f"<strong>0 listed unlock passwords for this date · updated {escape(data['updated_display'])}{escape(overdue_note)}.</strong> "
            f"Gift-ticket promo code system: <strong>Not present</strong>. Check the official Discord below for any newly announced secret unlock codes."
        )
        step3 = "When the developer announces a new special unlock code, type it in uppercase on the selection screen with no extra spaces."
        faq1_ans = f"No. As of {g['current_version']} ({data['updated_display']}), Pokémon Survivor Burst has no gift-box redemption menu for coins or tickets, and no unlock passwords are currently listed for this date."
        faq3_q = "Where do you enter special unlock passwords when one is active?"
        faq3_ans = "Special unlock passwords introduced in Ver 8.0 are entered on the Choose a Pokémon selection screen in uppercase with no extra spaces. Watch the official Discord for newly revealed strings."
        desc = f"Pokémon Survivor Burst codes status for {g['current_version']}: no gift-ticket promo code system, Ver 10.0.1 save passwords, and PokéSurvivor disambiguation."

    wrong_rows = "".join(
        f'<tr><td><code>{escape(w["code"])}</code></td><td>{escape(w["belongs_to"])}</td><td><a href="{escape(w["route"])}">Open PokéSurvivor Codes →</a></td></tr>'
        for w in cm["wrong_game_codes"]
    )

    faqs = [
        ("Are there any gift codes for Pokémon Survivor Burst?", faq1_ans),
        ("Why do DISCORD-43K, 50KHYPE, and ELEMENTS-WINNER fail in Pokémon Survivor Burst?", "Those codes belong to PokéSurvivor, a completely different browser-based game made by JPTER78. Several aggregator pages mix the two titles together; if you are playing the browser version, use our dedicated PokéSurvivor Codes page instead."),
        (faq3_q, faq3_ans),
        ("What is the Password feature added in Ver 10.0.1?", "The Ver 10.0.1 Godot Evolution Update added password protection for player names and save data transfers so other players cannot overwrite your leaderboard name or cloud profile. It is an account security feature rather than a promo-code box."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">CODES &amp; SECRET PASSWORDS · {escape(g["current_version"])}</p>
    <h1>Pokémon Survivor Burst Codes &amp; Secret Passwords</h1>
    <p class="byline">Megabonk.org · Updated {escape(data["updated_display"])} · {escape(g["current_version"])}</p>
  </header>

  <div class="quick-answer">
    <p>{quick_text}</p>
  </div>

  <div class="table-wrap" tabindex="0" role="region" aria-label="Pokémon Survivor Burst community-reported unlock passwords">
    <table>
      <thead><tr><th>Password</th><th>Reported Unlock</th><th>Where to Enter</th><th>Added / Evidence</th><th>Copy</th></tr></thead>
      <tbody>{pw_rows}</tbody>
    </table>
  </div>

  <nav class="jump-nav" aria-label="On this page">
    <a href="#how-to-redeem">How to Enter</a>
    <a href="#wrong-game">Wrong-Game Codes</a>
    <a href="#name-password">Save Passwords</a>
    <a href="#where-posted">Official Channels</a>
  </nav>

  <article class="prose">
    <section id="how-to-redeem">
      <h2>How to Enter Secret Unlock Passwords</h2>
      <ol>
        <li>Update to the latest Godot build (<strong>{escape(g["current_version"])}</strong>) via the official launcher so unlock triggers match current patches.</li>
        <li>Open the <strong>Choose a Pokémon</strong> selection menu from the main hub.</li>
        <li>{step3}</li>
        <li>Confirm the unlock and verify the species appears on your roster and Profile Showcase grid.</li>
      </ol>
      {fig("frames/profile-showcase", "Pokémon Survivor Burst Profile Showcase showing Bulbasaur, Cyndaquil, Mudkip, Whismur, Psyduck, Ralts, and Mareep", eager=True, caption="Official Godot 4.7 Profile Showcase screenshot confirming Whismur and Psyduck exist in the playable roster; password strings remain community-reported.")}
    </section>

    <section id="wrong-game">
      <h2>Why PokéSurvivor Gift Codes Do Not Work Here</h2>
      <div class="callout-warn">
        <strong>Different game warning:</strong> ClessioTV's <em>Pokémon Survivor Burst</em> (standalone Godot app) is unrelated to JPTER78's <em>PokéSurvivor</em> (browser game). Promo codes with coins, tickets, and TMs only work in the browser game.
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Codes that belong to PokéSurvivor instead of Pokémon Survivor Burst">
        <table>
          <thead><tr><th>Code Seen Online</th><th>Actual Game</th><th>Correct Guide</th></tr></thead>
          <tbody>{wrong_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="name-password">
      <h2>Player Name &amp; Cloud Save Password Protection</h2>
      <p>Starting in <strong>Ver 10.0.1 (The Godot Evolution Update, 30 Oct 2026)</strong>, ClessioTV added password protection for player names and save-data transfers, followed by the full <strong>Account Login &amp; Cloud Save</strong> overhaul in <strong>Ver 10.5.0 (2 Nov 2026)</strong>.</p>
      <p>If a menu asks for your password when logging in or restoring a save after switching to the v11.4.0+ launcher, enter your own account password rather than a promo code. For step-by-step launcher migration, see the <a href="{BASE}download/#migration">Save Data Migration checklist</a>.</p>
    </section>

    <section id="where-posted">
      <h2>Where New Codes &amp; Unlock Announcements Are Posted</h2>
      <p>Developer announcements for new secret Pokémon unlocks, seasonal events, and launcher updates are posted first in the {ext(g["discord_url"], "Official Pokémon Survivor Burst Discord")} and mirrored in the {ext(g["eevee_url"], "Eevee Expo Release Thread")}. For every unlockable species tracked on the live leaderboard, browse the <a href="{BASE}pokemon/">All {len(data["roster"])} Playable Pokémon Roster</a>.</p>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    title = "Pokémon Survivor Burst Codes & Secret Passwords (Dec 2026)"
    return shell(BASE + "codes/", title, desc, main, "/assets/pokemon-survivor-burst/frames/profile-showcase-1280.webp", fmt="codes", tools=True), [q for q, _ in faqs]


def build_updates(data, shell):
    g = data["game"]
    patches = data["patches"]
    latest = patches[0]
    n_patches = len(patches)

    patch_cards = []
    for p in patches:
        anchor = "v-" + p["version"].replace(".", "-")
        cls = "patch-card is-major" if p["category"] == "major" else "patch-card"
        lis = "".join(f"<li>{escape(h)}</li>" for h in p["highlights"])
        patch_cards.append(
            f'<article class="{cls}" id="{anchor}" data-cat="{escape(p["category"])}">'
            f'<div class="patch-head"><h3>Ver {escape(p["version"])} — {escape(p["title"])}</h3>'
            f'<span class="patch-meta">{escape(p["date"])} · {escape(p["category"].title())}</span></div>'
            f'<ul>{lis}</ul></article>'
        )

    faqs = [
        ("What did the Pokémon Survivor Burst Ver 11.6.0 update add?", "Released on 27 Dec 2026, Ver 11.6.0 (New Year Event Update) added the New Year Event with a dedicated New Year Event Leaderboard, new cosmetic rewards, new Prestige Forms, a new playable Pokémon, Raid Banners for Player Profiles, exclusive Event Certificates for obtaining Pokémon from previous events, and a Cloud Save synchronization fix for Retro Forms."),
        ("How do I update Pokémon Survivor Burst safely without losing my save?", "Use the dedicated platform launcher introduced in Ver 11.4.0 (Windows, macOS, Linux, or Android) and keep your previous game installation on disk until migration completes. In Ver 11.6.0+, if you own Retro Forms, upload your save containing those Retro Forms to the Cloud before restoring it on another device."),
        ("When did Pokémon Survivor Burst switch to the Godot Engine?", "The full rewrite to Godot Engine (currently Godot 4.7) shipped in Ver 10.0.1 (The Godot Evolution Update) on 30 Oct 2026, bringing 90+ procedural maps, the Weather and Shield systems, redesigned UI, and cross-platform launchers."),
        ("Does Pokémon Survivor Burst have online multiplayer and Raids?", "Yes. Ver 11.0.1 (21 Nov 2026) launched multiplayer for Classic, Rush, Tower, and 2–4 player Raid Mode, Ver 11.5.0 added Global and Regional Raid lobby filters (Regional by default), and Ver 11.6.0 added Raid Banners for Player Profiles."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">PATCH NOTES &amp; CHANGELOG · {n_patches} OFFICIAL RELEASES</p>
    <h1>Pokémon Survivor Burst Updates &amp; Ver {escape(latest["version"])} Changelog</h1>
    <p class="byline">Megabonk.org · Updated {escape(data["updated_display"])} · Latest: {escape(g["current_version"])} ({escape(latest["date"])})</p>
  </header>

  <div class="quick-answer">
    <p><strong>Latest patch: Ver {escape(latest["version"])} — {escape(latest["title"])} ({escape(latest["date"])}).</strong> Added the <strong>New Year Event</strong> &amp; Leaderboard, exclusive <strong>Event Certificates</strong> (past event Pokémon), <strong>Raid Banners</strong>, a new playable Pokémon, new Prestige Forms, and a <strong>Retro Forms Cloud Save</strong> sync fix. Own Retro Forms? Follow the <a href="{BASE}download/#migration">Cloud Save &amp; Migration guide</a> before restoring on another device.</p>
  </div>

  <article class="prose">
    <section id="changelog">
      <h2>Filterable Patch History (Ver {escape(latest["version"])} to Ver {escape(patches[-1]["version"])})</h2>
      <div class="filter-bar">
        <label>Search patch notes
          <input id="psb-patch-q" type="search" placeholder="e.g. New Year, Event Certificates, Arceus, Raid, Godot...">
        </label>
        <label>Update type
          <select id="psb-patch-cat">
            <option value="all">All updates ({n_patches})</option>
            <option value="major">Major content</option>
            <option value="balance">Balance &amp; fixes</option>
            <option value="system">System &amp; controls</option>
            <option value="event">Seasonal events</option>
          </select>
        </label>
      </div>
      <p id="psb-patch-status" class="filter-status" aria-live="polite">Showing {n_patches} of {n_patches} official patch releases.</p>
      <div class="patch-list">{"".join(patch_cards)}</div>
      <p id="psb-patch-empty" hidden>No patch entries match that filter. Clear the search box or switch Update type back to All updates.</p>
    </section>

    <section id="how-to-update">
      <h2>How to Update Safely on Every Platform</h2>
      <ol>
        <li><strong>Windows / macOS / Linux (v11.4.0+):</strong> Open your dedicated platform launcher from {ext(g["itch_url"], "Clessio's itch.io page")} to pull Ver {escape(latest["version"])} automatically. Keep your older install directory intact during the first launch so local progress migrates.</li>
        <li><strong>Android:</strong> Update through the dedicated Android launcher. If an older Android build shows <em>update channel is unavailable</em>, download the latest APK directly from {ext(g["eevee_url"], "Eevee Expo")}—your save data stays intact.</li>
        <li><strong>Cloud backup &amp; Retro Forms check (Ver 11.6.0):</strong> Log in to your in-game account (reworked in v10.5.0) before changing devices. If you own <strong>Retro Forms</strong>, upload your save containing those Retro Forms to the Cloud before restoring it on another device. See <a href="{BASE}download/">Download &amp; Troubleshooting</a> for full steps.</li>
      </ol>
      {fig("frames/rush-dialga", "Rush Mode Boss 4/4 Dialga encounter with Garchomp showing Godot 4.7 HUD, timer, KO counter, and minimap shortcuts", eager=True, caption="Rush Mode Boss 4/4 (Dialga) in the Godot 4.7 engine—reworked across v11.4.0 and v11.4.1.")}
    </section>

    <section id="milestones">
      <h2>Four Turning Points That Reshaped the Meta</h2>
      <ul>
        <li><strong>Ver 10.0.1 (Godot Evolution, 30 Oct 2026):</strong> Replaced the legacy RPG Maker runtime with Godot, adding 90+ procedural maps, Weather, Shields, and combo multipliers.</li>
        <li><strong>Ver 11.0.1–11.4.1 (Multiplayer, Raids &amp; Rebalance):</strong> Opened 2–4 player co-op, Raid Shops, tighter Endless/Tower scaling, and dedicated launchers for Android, macOS, and Linux. Check how these shifts affect top performers on the <a href="{BASE}tier-list/">5-Mode Tier List</a>.</li>
        <li><strong>Ver 11.5.0 (Arceus &amp; Retro Forms, 18 Dec 2026):</strong> Added Arceus Mode, Retro cosmetic forms across non-Prestige species, and Regional Raid matchmaking.</li>
        <li><strong>Ver 11.6.0 (New Year Event &amp; Event Certificates, 27 Dec 2026):</strong> Launched the New Year Event with its own leaderboard, Raid Banners, new Prestige Forms, a new playable Pokémon, Event Certificates to obtain past event species, and a Retro Forms Cloud Save sync fix.</li>
      </ul>
      {fig("frames/breach-darkrai", "Breach Room 100/100 Darkrai boss fight with Gliscor at x103 combo score multiplier", caption="Breach Room 100/100 (Darkrai) with the x103 score combo multiplier and Shield indicator.")}
      {fig("frames/achievement-medals", "Achievement Medals screen tracking 58 of 259 medals including Untouched Summit for Tower Mode", caption="Achievement Medals gallery tracking 259 milestones—new Achievements were added in Ver 11.5.0.")}
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    title = f"Pokémon Survivor Burst Updates & Ver {latest['version']} Changelog"
    desc = f"Full Pokémon Survivor Burst changelog through Ver {latest['version']} (New Year Event & Event Certificates, 27 Dec 2026), Cloud Save fix, and update steps."
    return shell(BASE + "updates/", title, desc, main, "/assets/pokemon-survivor-burst/frames/rush-dialga-1280.webp", fmt="other", tools=True), [q for q, _ in faqs]


def build_download(data, shell):
    g = data["game"]
    plat_rows = []
    for p in data["platforms"]:
        st = p["status"]
        bcls = "badge-ok" if st.startswith("Supported (Official)") else ("badge-warn" if ("Android" in p["platform"] or "Steam Deck" in p["platform"]) else "badge-no")
        plat_rows.append(
            f'<tr><td><strong>{escape(p["platform"])}</strong></td>'
            f'<td><span class="badge {bcls}">{escape(st)}</span></td>'
            f'<td>{escape(p["package"])}</td>'
            f'<td>{escape(p["notes"])}</td></tr>'
        )

    faqs = [
        ("Can you play Pokémon Survivor Burst on iPhone or iPad (iOS)?", "No. Developer Clessio confirmed that Pokémon Survivor Burst is not available on iOS due to Apple licensing restrictions. Because the game is a compiled Godot 4.7 application rather than a GBA or NDS ROM, iOS emulators like Delta cannot run it."),
        ("How do you install Pokémon Survivor Burst on Android?", "Download the official Android build directly from Clessio's itch.io page or Eevee Expo thread and install the dedicated Android launcher APK. Clessio notes that mobile compatibility is not fully tested on every device, so performance varies by handset."),
        ("How do you run Pokémon Survivor Burst on Steam Deck?", "Switch to Steam Deck Desktop Mode, download the official Linux launcher from itch.io, and add it to Steam as a Non-Steam Game. Do not place it in RetroArch or EmuDeck console folders because it is a native PC/Linux Godot program, not a ROM hack."),
        ("Does Pokémon Survivor Burst have a browser version?", "No official browser build is distributed; Pokémon Survivor Burst is download-only across Windows, macOS, Linux, and Android. If you want the browser-based Pokémon survivor game that runs in Chrome or Safari, play PokéSurvivor instead."),
        ("Why did my Android launcher say update channel is unavailable?", "Older Android launcher builds (such as v0.3.16) can display that error when server channels change. Re-download and install the latest Android launcher APK over your existing install—your save data is preserved."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">DOWNLOAD &amp; PLATFORM COMPATIBILITY · {escape(g["current_version"])}</p>
    <h1>Pokémon Survivor Burst Download: PC, Mac, Linux, Android &amp; iOS</h1>
    <p class="byline">Megabonk.org · Updated {escape(data["updated_display"])} · {escape(g["current_version"])} ({escape(g["engine"])})</p>
  </header>

  <div class="quick-answer">
    <p><strong>Official free downloads are live for Windows, macOS, Linux, and Android</strong> via {ext(g["itch_url"], "Clessio's itch.io page")} and the {ext(g["eevee_url"], "Eevee Expo thread")}. Steam Deck runs the Linux build via Desktop Mode; there is <strong>no iOS app</strong>, no official browser build, and it is <strong>not a GBA ROM</strong>.</p>
  </div>

  <div class="table-wrap" tabindex="0" role="region" aria-label="Pokémon Survivor Burst platform compatibility">
    <table>
      <thead><tr><th>Platform</th><th>Status</th><th>Official Package</th><th>Key Notes</th></tr></thead>
      <tbody>{"".join(plat_rows)}</tbody>
    </table>
  </div>

  <nav class="jump-nav" aria-label="On this page">
    <a href="#install">Official Install Steps</a>
    <a href="#migration">Save Migration</a>
    <a href="#troubleshooting">Fixes &amp; Performance</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="install">
      <h2>How to Download &amp; Install Safely</h2>
      <ol>
        <li><strong>Use only official pages:</strong> Download from {ext(g["itch_url"], "clessio.itch.io/poksurvivor-burst")} (Windows, macOS, Linux, Android) or the developer's {ext(g["eevee_url"], "Eevee Expo release thread")}. Avoid third-party APK mirrors carrying outdated RPG Maker builds.</li>
        <li><strong>Create a dedicated folder first (Windows/Linux/Mac):</strong> Place the launcher inside its own clean subfolder (for example <code>Games/PokemonSurvivorBurst/</code>) before running install, repair, or uninstall so it stays isolated from other games.</li>
        <li><strong>Android setup:</strong> Enable installing APKs from your browser/files app, install the dedicated v11.4.0+ Android launcher, and grant storage permission if prompted so local saves persist.</li>
        <li><strong>Steam Deck setup (via Linux build):</strong> Download the official Linux build in Desktop Mode, mark the launcher executable if needed, and add it as a Non-Steam Game with Gamepad controls (standard L1/LB Dash and R2/L2 Speed keys work out of the box).</li>
      </ol>
      <p>Looking for a browser-based game with no install? <a href="/poke-survivor/">PokéSurvivor</a> is a separate web-hosted fan game covered in its own section on this site.</p>
    </section>

    <section id="migration">
      <h2>Save Data Migration &amp; Launcher Safety Warning</h2>
      <div class="callout-warn">
        <strong>Do not delete your old installation first:</strong> In Ver 11.4.0, ClessioTV warned that the new dedicated launchers automatically migrate your local save only if your previous Pokémon Survivor Burst installation is still present on disk.
      </div>
      <ul>
        <li><strong>Ver 11.6.0 Retro Forms Cloud Save rule:</strong> Ver 11.6.0 fixed Cloud Save synchronization issues affecting Retro Forms. If you own Retro Forms, upload your save containing those Retro Forms to the Cloud first before restoring your save on another device.</li>
        <li><strong>Already deleted the old folder?</strong> Sign in to your in-game account to pull your progress from the <strong>Cloud Save System</strong> (overhauled in Ver 10.5.0), provided you enabled cloud backup previously.</li>
        <li><strong>Legacy Rotom Launcher uninstall caution:</strong> Keep any launcher executable in an empty dedicated directory—never drop it directly inside a shared root folder full of other fan games before running uninstall.</li>
        <li><strong>Track every launcher change:</strong> Review the <a href="{BASE}updates/">Updates &amp; Changelog page</a> for version-specific compatibility notes.</li>
      </ul>
    </section>

    <section id="troubleshooting">
      <h2>Fixing Lag, Connection Errors &amp; Launch Issues</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Pokémon Survivor Burst troubleshooting table">
        <table>
          <thead><tr><th>Symptom</th><th>Likely Cause</th><th>Fix</th></tr></thead>
          <tbody>
            <tr><td>Retro Forms missing after Cloud Save restore</td><td>Cloud Save sync order before Ver 11.6.0</td><td>Update to <strong>Ver 11.6.0+</strong>, upload the save containing your Retro Forms to the Cloud on the original device first, then restore on the target device.</td></tr>
            <tr><td>Android says <em>update channel unavailable</em></td><td>Outdated Android launcher version</td><td>Download and install the newest official Android APK directly; your existing save data stays intact.</td></tr>
            <tr><td>Lag or FPS drops in late waves</td><td>High projectile VFX density or CRT filter enabled</td><td>Open <strong>Performance Options</strong>, toggle <strong>Reduced VFX</strong> on, disable <strong>Screen Shake</strong> and <strong>CRT Filter</strong>, and lower resolution if needed.</td></tr>
            <tr><td>Breach or Raid won't connect</td><td>Offline state or Regional lobby mismatch</td><td>Breach Mode requires a permanent internet connection; in Ver 11.5.0+ Raid Mode, switch lobby filter between <strong>Regional</strong> and <strong>Global</strong>.</td></tr>
            <tr><td>Game won't open in RetroArch / Delta / ArkOS</td><td>Wrong runtime assumption</td><td>Pokémon Survivor Burst is a compiled Godot 4.7 app, not a console ROM. Use the native Windows, macOS, Linux, or Android build.</td></tr>
          </tbody>
        </table>
      </div>
      {fig("frames/performance-options", "Pokémon Survivor Burst Performance Options screen showing 1920x1080 Screen Size, Starting View Zoom, CRT Filter, Color Accessibility, Reduced VFX, Screen Shake, and Auto Bonuses", eager=True, caption="Performance Options in Godot 4.7: enable Reduced VFX and disable Screen Shake or CRT Filter to smooth out heavy late-game waves.")}
      <p>Once installed, check the <a href="{BASE}beginners-guide/">Beginner's Guide &amp; Controls</a> for Dash, Burst, and ×3 run-speed keybinds.</p>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    title = "Pokémon Survivor Burst Download: PC, Mac, Android & iOS"
    desc = f"Download Pokémon Survivor Burst ({g['current_version']}) on Windows, macOS, Linux, and Android, plus Steam Deck setup, iOS status, and Cloud Save migration."
    return shell(BASE + "download/", title, desc, main, "/assets/pokemon-survivor-burst/frames/performance-options-1280.webp", fmt="platform", tools=False), [q for q, _ in faqs]


def build_tier_list(data, shell):
    g = data["game"]
    by_id = {r["id"]: r for r in data["roster"]}
    lt = data["leaderboard_tiers"]

    tabs_html = "".join(
        f'<button type="button" class="mode-tab{" is-active" if i == 0 else ""}" data-mode-panel="{m}" aria-pressed="{"true" if i == 0 else "false"}">{escape(MODE_LABELS[m])}</button>'
        for i, m in enumerate(["classic", "rush", "tower", "endless", "season"])
    )

    panels_html = []
    runs_panels_html = []
    for i, m in enumerate(["classic", "rush", "tower", "endless", "season"]):
        md = lt[m]
        win = int(md["top_window"])
        counts_map = dict(md["top_window_counts"])
        tier_rows_html = []
        for rank_key, rank_cls in [("S", "rank-s"), ("A", "rank-a"), ("B", "rank-b")]:
            chips = "".join(
                f'<a class="tier-chip" href="{BASE}pokemon/#poke-{escape(by_id[pk]["slug"])}">'
                f'{poke_icon(by_id[pk], 32)}<span>{escape(by_id[pk]["name"])} <small>{counts_map.get(pk, 0)}/{win}</small></span></a>'
                for pk in md["tiers"][rank_key] if pk in by_id
            )
            tier_rows_html.append(
                f'<div class="tier-row"><div class="tier-rank {rank_cls}">{rank_key}</div><div class="tier-items">{chips}</div></div>'
            )

        run_rows = []
        for idx, r in enumerate(md["top_runs"], 1):
            pk = by_id[r["pokemon_id"]]
            extra = []
            if r.get("run_time_seconds"):
                extra.append(f'{int(r["run_time_seconds"])}s')
            if r.get("floor_reached"):
                extra.append(f'Floor {int(r["floor_reached"])}')
            if r.get("total_threat"):
                extra.append(f'Threat {fmt_int(r["total_threat"])}')
            if r.get("season_id") is not None:
                extra.append(f'Season {int(r["season_id"])}')
            extra_str = " · ".join(extra) if extra else "—"
            run_rows.append(
                f'<tr><td>#{idx}</td>'
                f'<td><span class="poke-cell">{poke_icon(pk, 30)}<a href="{BASE}pokemon/#poke-{escape(pk["slug"])}">{escape(pk["name"])}</a></span></td>'
                f'<td><strong>{fmt_int(r["score"])}</strong></td>'
                f'<td>Lv. {fmt_int(r["level"])}</td>'
                f'<td>{escape(extra_str)}</td></tr>'
            )

        scope_note = (
            f"All Seasons Combined (Seasons {', '.join(str(s) for s in md['seasons_covered'])})"
            if m == "season" and md.get("seasons_covered") else
            f"Top {win} window out of {fmt_int(md['fetched_rows'])} sampled runs"
        )
        hid = "" if i == 0 else " hidden"
        panels_html.append(
            f'<div class="tier-mode-panel" id="mode-{m}" data-mode="{m}"{hid}>'
            f'<div class="tier-grid">{"".join(tier_rows_html)}</div></div>'
        )
        runs_panels_html.append(
            f'<div class="runs-mode-panel" id="runs-{m}" data-mode="{m}"{hid}>'
            f'<p class="filter-status">{escape(MODE_LABELS[m])} · {escape(scope_note)} · {md["unique_pokemon"]} ranked species.</p>'
            f'<div class="table-wrap" tabindex="0" role="region" aria-label="Top 5 {escape(MODE_LABELS[m])} leaderboard runs">'
            f'<table><thead><tr><th>Rank</th><th>Pokémon</th><th>Score</th><th>Level</th><th>Time / Floor / Threat</th></tr></thead>'
            f'<tbody>{"".join(run_rows)}</tbody></table></div></div>'
        )

    endless_win = int(lt["endless"]["top_window"])
    n_roster = len(data["roster"])
    goal_rows = [
        ("Classic 15-Minute High Score", "Kyogre, Rotom, Zeraora, Ponyta (Galarian)", f"{fmt_int(lt['classic']['top_runs'][0]['score'])} (#1 Kyogre)", "Kyogre holds 35/100 Top Classic slots; Rotom surged to 18/100 (#3 score 209,589,162) alongside Zeraora (5/100) and Galarian Ponyta (4/100)."),
        ("Rush Boss Speedclear", "Kyogre, Axew, Zeraora, Groudon", f"{fmt_int(lt['rush']['top_runs'][0]['score'])} (#1 Axew, 42s)", "Kyogre leads Rush volume at 42/100, while Axew (37/100) retains the fastest #1 Rush score at 42s."),
        ("Tower 50-Floor Climb", "Kyogre, Axew, Groudon, Kyurem", f"{fmt_int(lt['tower']['top_runs'][0]['score'])} (#1 Axew, Floor 50)", "Kyogre (10/100) edges out Axew (9/100), Groudon (8/100), and Kyurem (7/100), while Axew keeps the #1 Floor 50 score."),
        (f"Endless Scaling ({endless_win}-run sample)", "Mew, Gastly, Zeraora, Mudkip", f"{fmt_int(lt['endless']['top_runs'][0]['score'])} (#1 Mew, Lv. {fmt_int(lt['endless']['top_runs'][0]['level'])})", f"Mew dominates Endless at 15/{endless_win} (15.5%) and the #1 score, ahead of Gastly (9/{endless_win}), Zeraora (7/{endless_win}), and Mudkip (7/{endless_win})."),
        ("Seasonal Breach (Seasons 1–3)", "Mewtwo, Gastly, Honedge, Darkrai", f"{fmt_int(lt['season']['top_runs'][0]['score'])} (#1 Mewtwo, Threat 17,360)", "Across all-seasons Breach runs, Mewtwo holds 26/100 entries; Gastly (11/100), Honedge (10/100), and Darkrai (10/100) follow."),
    ]
    goal_html = "".join(
        f'<tr><td><strong>{escape(a)}</strong></td><td>{escape(b)}</td><td>{escape(c)}</td><td>{escape(d)}</td></tr>'
        for a, b, c, d in goal_rows
    )

    faqs = [
        ("How is this Pokémon Survivor Burst tier list ranked?", f"Each mode's S/A/B grid is computed deterministically from our {data['updated_display']} official leaderboard snapshot ({data['leaderboard_window_total']} combined Top-window slots: Top 100 in Classic, Rush, Tower, and combined Seasons 1–3 Breach, plus all {endless_win} Endless runs). Species are ordered by Top-window appearances descending, with ties broken by highest recorded score in that mode (S = ranks 1–4, A = ranks 5–10, B = ranks 11–16)."),
        ("Who is the best Pokémon overall across multiple modes?", f"Kyogre (96/{data['leaderboard_window_total']} combined Top-window slots), Axew (54/{data['leaderboard_window_total']}), Mewtwo (35/{data['leaderboard_window_total']}), Zeraora (33/{data['leaderboard_window_total']}), and Gastly (23/{data['leaderboard_window_total']}) lead multi-mode consistency across the official tables, with Rotom (20/{data['leaderboard_window_total']}) surging in Classic and Mew (17/{data['leaderboard_window_total']}) dominating Endless."),
        ("Why are Arceus Mode and the New Year Event Leaderboard not listed in this tier snapshot?", f"Arceus Mode shipped in Ver 11.5.0 (18 Dec 2026) and the New Year Event Leaderboard shipped in Ver 11.6.0 (27 Dec 2026), while our {data['updated_display']} public web leaderboard snapshot covers only the five tables published on the web board (Classic, Rush, Tower, Endless, and Seasonal Breach)."),
        (f"How do I inspect all {n_roster} ranked Pokémon and peak levels?", f"Click any Pokémon chip in the tier grid above or open the All {n_roster} Ranked Pokémon database to filter by mode, unlock group, Top-window slots, and peak level."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">DATA-DRIVEN LEADERBOARD META · 5 MODES</p>
    <h1>Pokémon Survivor Burst Tier List &amp; Best Pokémon</h1>
    <p class="byline">{escape(g["current_version"])} · Official Leaderboard Snapshot ({escape(data["updated_display"])}) · Ranked by Top-window share ({data["leaderboard_window_total"]} total slots)</p>
  </header>

  <div class="quick-answer">
    <p><strong>Leaders:</strong> <strong>Kyogre</strong> (Classic 35/100, Rush 42/100, Tower 10/100), <strong>Axew</strong> (#1 Rush &amp; Tower scores), <strong>Mew</strong> (Endless 15/{endless_win} &amp; #1 score), <strong>Mewtwo</strong> (Breach 26/100).</p>
  </div>

  <div id="tier-board">
    <div class="mode-tabs" role="group" aria-label="Select leaderboard mode">{tabs_html}</div>
    {"".join(panels_html)}
  </div>

  <article class="prose">
    <section id="top-runs">
      <h2>Top 5 Recorded Runs by Mode</h2>
      {"".join(runs_panels_html)}
      <p><strong>Tier cutoff &amp; tie-break rule:</strong> Within each mode's Top window (<code>min(100, sampled runs)</code>, so Endless uses <code>/{endless_win}</code>), Pokémon are sorted by appearance count descending and ties are broken by highest score in that mode: <strong>S</strong> = ranks 1–4, <strong>A</strong> = ranks 5–10, <strong>B</strong> = ranks 11–16. This leaderboard snapshot includes historical runs from multiple client versions.</p>
    </section>

    <section id="by-goal">
      <h2>Best Pokémon by Goal &amp; Mode</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Best Pokémon recommendations by game mode">
        <table>
          <thead><tr><th>Goal / Mode</th><th>Best Picks</th><th>Snapshot #1 Record</th><th>Why They Win</th></tr></thead>
          <tbody>{goal_html}</tbody>
        </table>
      </div>
    </section>

    <section id="patch-shifts">
      <h2>Recent Balance Shifts (Ver 11.4.0 – Ver 11.6.0)</h2>
      <ul>
        <li><strong>Endless &amp; Tower tightened (Ver 11.4.1):</strong> Difficulty increased to reduce late-run power creep, with Mew surging to 15/{endless_win} Endless entries and a 1,315,370,443 #1 score in v11.5.5–v11.6.0 runs.</li>
        <li><strong>Rush, Raid &amp; Burst fixes (Ver 11.4.0–11.5.0):</strong> Rush generation was rebuilt, Raid/Event Pokémon gained dedicated Skill upgrades, and Ver 11.5.0 fixed Galarian Ponyta's Burst (now 4/100 in Classic S-Tier) alongside Arceus Mode.</li>
        <li><strong>New Year Event &amp; Event Certificates (Ver 11.6.0):</strong> Launched on 27 Dec 2026 with a new playable Pokémon, new Prestige Forms, Event Certificates for past event species, and a dedicated New Year Event Leaderboard (neither Arceus nor New Year Event tables are published on the 5-mode web board as of {escape(data["updated_display"])}).</li>
      </ul>
      <p>Need unlock routes or sprite lookup for every ranked species? Open the <a href="{BASE}pokemon/">All {n_roster} Ranked Playable Pokémon Database</a>.</p>
    </section>

    <section id="leaderboard-ui">
      <h2>Checking Your Own Rank In-Game &amp; Online</h2>
      <p>Open the Leaderboard button on the Pokémon select screen (or visit the {ext(g["leaderboard_url"], "Official Pokémon Survivor Burst Leaderboard")}) to filter runs by mode and species. Rankings combine the five live public tables (Classic, Rush, Tower, Endless, and combined Seasons 1–3 Breach) as of {escape(data["updated_display"])}.</p>
      {fig("frames/leaderboard-classic", "In-game Leaderboard Classic view showing Rank, Player, Pokemon, Level, Score, and bottom filter and claim controls", caption="In-game Classic Leaderboard UI in Godot 4.7 with Mode, Sort, All Pokemon filter, Profile, and Claim controls.")}
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    title = "Pokémon Survivor Burst Tier List: Best Pokémon (5 Modes)"
    desc = f"Data-driven Pokémon Survivor Burst tier list from the official leaderboard ({data['updated_display']}): S/A/B picks across {data['leaderboard_window_total']} Top-window slots in 5 modes."
    return shell(BASE + "tier-list/", title, desc, main, "/assets/pokemon-survivor-burst/frames/leaderboard-classic-1280.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def build_pokemon_db(data, active_passwords, shell):
    g = data["game"]
    roster = data["roster"]
    n_roster = len(roster)
    n_regional = sum(1 for r in roster if r["unlock_tag"] == "Regional Form")
    by_id = {r["id"]: r for r in roster}
    active_pw_by_pid = {p["pokemon_id"]: p["code"] for p in active_passwords}
    n_pw = len(active_passwords)

    featured_ids = ["BULBASAUR", "CYNDAQUIL", "MUDKIP", "PSYDUCK", "WHISMUR", "KYOGRE", "AXEW", "MEWTWO", "MEW", "GASTLY", "MAGIKARP", "GROWLITHE_1"]
    featured_set = set(featured_ids)

    rows_html = []
    has_unconfirmed_unlock = False
    for r in roster:
        modes_txt = ", ".join("Breach" if m == "season" else m.title() for m in r["modes_seen"]) if r["modes_seen"] else "—"
        utag = r["unlock_tag"]
        if utag == "Secret Password" and r["id"] not in active_pw_by_pid:
            utag = "Check Current Unlock Status"
            has_unconfirmed_unlock = True
        bcls = "badge-ok" if utag == "Starter" else ("badge-warn" if utag in ("Secret Password", "Check Current Unlock Status") else "badge-info")
        name_cell = (
            f'<a href="#profile-{escape(r["slug"])}">{escape(r["name"])}</a>'
            if r["id"] in featured_set else escape(r["name"])
        )
        rows_html.append(
            f'<tr id="poke-{escape(r["slug"])}" data-slug="{escape(r["slug"])}" data-name="{escape(r["name"])}" '
            f'data-modes="{escape(",".join(r["modes_seen"]))}" data-modes-count="{r["modes_count"]}" '
            f'data-unlock="{escape(utag)}" data-top100="{r["top_slots_total"]}" data-score="{r["best_score"]}">'
            f'<td><span class="poke-cell">{poke_icon(r, 34)}<span>{name_cell}</span></span></td>'
            f'<td><span class="badge {bcls}">{escape(utag)}</span></td>'
            f'<td>{escape(modes_txt)}</td>'
            f'<td><strong>{r["top_slots_total"]}</strong></td>'
            f'<td>{fmt_int(r["best_score"])}</td>'
            f'<td>Lv. {fmt_int(r["best_level"])}</td>'
            f'</tr>'
        )

    psy_note = (
        f"Community-reported select-screen password: {active_pw_by_pid['PSYDUCK']}. Confirmed playable in v11.x Showcase and leaderboard."
        if "PSYDUCK" in active_pw_by_pid else
        "Confirmed playable in v11.x Showcase and leaderboard; check the Codes page for current unlock status."
    )
    whi_note = (
        f"Community-reported select-screen password: {active_pw_by_pid['WHISMUR']}. Skills and Bursts buffed in Ver 10.6."
        if "WHISMUR" in active_pw_by_pid else
        "Confirmed playable in v11.x Showcase and leaderboard; Skills and Bursts buffed in Ver 10.6."
    )
    notes_extra = {
        "BULBASAUR": "Starter pick with Poison projectile rain and AoE poison burst (reworked in v7.5). Reliable early Classic clear.",
        "CYNDAQUIL": "Starter pick with strong Fire scaling and Hisuian Typhlosion alternate form burst added in v7.5.",
        "MUDKIP": "Starter pick with Ground zone slowdowns (v7.5) and Damp Recovery sustain for forgiving beginner runs.",
        "PSYDUCK": psy_note,
        "WHISMUR": whi_note,
        "KYOGRE": f"Multi-mode volume leader: holds {by_id['KYOGRE']['top_slots_total']}/{data['leaderboard_window_total']} combined Top-window slots (35/100 Classic, 42/100 Rush, 10/100 Tower), #1 Classic score ({fmt_int(by_id['KYOGRE']['best_score'])}), and peak Lv. {fmt_int(by_id['KYOGRE']['best_level'])}.",
        "AXEW": f"Rush and Tower record holder: {by_id['AXEW']['top_slots_total']}/{data['leaderboard_window_total']} combined Top-window slots, 42s #1 Rush clear, #1 Floor 50 Tower score, and peak Lv. {fmt_int(by_id['AXEW']['best_level'])}.",
        "MEWTWO": f"Seasonal Breach leader (26/100 across Seasons 1–3, {fmt_int(by_id['MEWTWO']['best_score'])} #1 score) and consistent Endless contender.",
        "MEW": f"Endless Mode leader at 15/{data['leaderboard_tiers']['endless']['top_window']} entries and {fmt_int(by_id['MEW']['best_score'])} #1 score (Lv. {fmt_int(by_id['MEW']['best_level'])}) in the {data['updated_display']} snapshot.",
        "GASTLY": f"Top non-legendary all-rounder across Endless (9/{data['leaderboard_tiers']['endless']['top_window']}), Seasonal Breach (11/100), and Tower (3/100).",
        "MAGIKARP": "High-difficulty challenge run until Gyarados evolution. Train base stats first and use Burst on the first miniboss for an early TM drop.",
        "GROWLITHE_1": "Hisuian regional form ranked on the official leaderboard. Note: its table icon reuses the official base Growlithe sprite because the leaderboard host has no separate GROWLITHE_1 image.",
    }
    profile_cards = []
    for pid in featured_ids:
        r = by_id[pid]
        utag_card = r["unlock_tag"]
        if utag_card == "Secret Password" and pid not in active_pw_by_pid:
            utag_card = "Check Current Unlock Status"
        profile_cards.append(
            f'<div class="faq-item" id="profile-{escape(r["slug"])}">'
            f'<h3><span class="poke-cell">{poke_icon(r, 34)}<span>{escape(r["name"])}</span></span></h3>'
            f'<p><strong>Unlock group:</strong> {escape(utag_card)} · '
            f'<strong>Snapshot:</strong> {r["top_slots_total"]} Top-window slots · Best score {fmt_int(r["best_score"])} · Peak Lv. {fmt_int(r["best_level"])}. '
            f'{escape(notes_extra[pid])}</p></div>'
        )

    pw_unlock_li = (
        "<li><strong>Community-Reported Passwords (" + str(n_pw) + "):</strong> "
        + " and ".join(f'<code>{escape(p["code"])}</code> ({escape(p["unlock_target"])})' for p in active_passwords)
        + f'—see the <a href="{BASE}codes/">Codes &amp; Secret Passwords page</a> for details and evidence scope.</li>'
        if n_pw else
        f'<li><strong>Secret Passwords:</strong> Check the <a href="{BASE}codes/">Codes &amp; Secret Passwords page</a> for any newly announced select-screen unlock codes.</li>'
    )
    faq_pw_ans = (
        "Enter " + " or ".join(f'{p["code"]} ({p["unlock_target"]})' for p in active_passwords)
        + " on the Choose a Pokémon select screen. Check the Codes & Secret Passwords page for current status and copy buttons."
        if n_pw else
        "No active select-screen unlock passwords are listed for this date; check the Codes & Secret Passwords page or official Discord for new announcements."
    )

    faqs = [
        ("How many playable Pokémon are in Pokémon Survivor Burst?", f"The store description lists 88+ playable Pokémon, and continual updates through {g['current_version']} have expanded the live leaderboard roster to {n_roster} distinct playable species and regional forms ({n_regional} regional variants)."),
        ("Which Pokémon do you start with in Pokémon Survivor Burst?", "New players begin with Bulbasaur, Cyndaquil, and Mudkip, then unlock additional playable Pokémon by completing run challenges, Achievements, free Battle Pass Tomes, events, and special unlock codes."),
        ("How do you unlock secret-password Pokémon like Psyduck and Whismur?", faq_pw_ans),
        ("How do you evolve Magikarp safely in Pokémon Survivor Burst?", "Level up Magikarp's base stats in the Training menu before attempting a full clear, then trigger your Burst on the first miniboss to roll an early attack TM that carries you until evolution."),
    ]

    pw_opt = f'<option value="Secret Password">Secret Password ({n_pw})</option>' if n_pw else ""
    unconf_opt = '<option value="Check Current Unlock Status">Check Current Unlock Status</option>' if has_unconfirmed_unlock else ""

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">INTERACTIVE ROSTER DATABASE · {n_roster} RANKED SPECIES</p>
    <h1>Pokémon Survivor Burst Playable Pokémon Roster ({n_roster} Ranked)</h1>
    <p class="byline">Megabonk.org · Data: Official Leaderboard Snapshot ({escape(data["updated_display"])} · {data["leaderboard_window_total"]} Top-window slots) · {escape(g["current_version"])}</p>
  </header>

  <div class="quick-answer">
    <p>Filter all <strong>{n_roster} leaderboard-ranked playable Pokémon</strong> (3 starters, {n_pw} community-reported password unlocks, and {n_regional} regional forms). Top Slots sums all 5 modes ({data["leaderboard_window_total"]} exact slots: 100 each in Classic/Rush/Tower/Breach S1–3 and {data["leaderboard_tiers"]["endless"]["top_window"]} in Endless); Peak Level reflects the highest level across all sampled runs. This leaderboard snapshot includes historical runs from multiple client versions.</p>
  </div>

  <div class="filter-bar" id="roster-table">
    <label>Search Pokémon
      <input id="psb-roster-q" type="search" placeholder="e.g. Kyogre, Magikarp, Psyduck, Axew...">
    </label>
    <label>Ranked in mode
      <select id="psb-roster-mode">
        <option value="all">All 5 modes</option>
        <option value="classic">Classic</option>
        <option value="rush">Rush</option>
        <option value="tower">Tower</option>
        <option value="endless">Endless</option>
        <option value="season">Seasonal Breach (S1–3)</option>
      </select>
    </label>
    <label>Unlock group
      <select id="psb-roster-unlock">
        <option value="all">All unlock groups</option>
        <option value="Starter">Starter (3)</option>
        {pw_opt}
        {unconf_opt}
        <option value="Regional Form">Regional Form ({n_regional})</option>
        <option value="Run / Tome Unlock">Run / Tome Unlock</option>
      </select>
    </label>
    <label>Sort by
      <select id="psb-roster-sort">
        <option value="top100">Top-Window Slots (High → Low)</option>
        <option value="score">Highest Score (High → Low)</option>
        <option value="modes">Modes Ranked (Most → Least)</option>
        <option value="name">Name (A → Z)</option>
      </select>
    </label>
  </div>
  <p id="psb-roster-status" class="filter-status" aria-live="polite">Showing {n_roster} of {n_roster} ranked playable Pokémon.</p>

  <div class="table-wrap" tabindex="0" role="region" aria-label="All {n_roster} ranked playable Pokémon in Pokémon Survivor Burst">
    <table id="psb-roster-table">
      <thead>
        <tr><th>Pokémon</th><th>Unlock Group</th><th>Modes Ranked</th><th>Top Slots ({data["leaderboard_window_total"]})</th><th>Best Score</th><th>Peak Level</th></tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
        <tr id="psb-roster-empty" hidden><td colspan="6">No playable Pokémon match the current filters. Reset the search box or switch Mode/Unlock back to All.</td></tr>
      </tbody>
    </table>
  </div>
  <p class="filter-status">Icon note: all {n_roster} rows use official pixel sprites stored locally; Growlithe (Hisuian) reuses the official base Growlithe sprite because the leaderboard host lacks a separate <code>GROWLITHE_1.png</code> file.</p>

  <nav class="jump-nav" aria-label="On this page">
    <a href="#unlock-paths">Unlock Paths</a>
    <a href="#spotlight">Spotlight Profiles</a>
    <a href="#select-ui">Select Screen</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="unlock-paths">
      <h2>How Playable Pokémon Unlocks Work</h2>
      <ul>
        <li><strong>Default Starters (3):</strong> Bulbasaur, Cyndaquil, and Mudkip are playable immediately.</li>
        <li><strong>In-Run Challenges &amp; Star Pieces:</strong> Complete specific run objectives with existing Pokémon to unlock new lines and fill the Star Piece slots shown on every portrait.</li>
        <li><strong>Free Battle Pass Tomes, Events &amp; Event Certificates:</strong> Activate one Tome at a time (Tomes 1–7 and Infinite Tome) to earn milestone unlocks, Mega Stones (e.g., Sceptilite in Tome 2), and seasonal Event Pokémon; Ver 11.6.0 also added exclusive <strong>Event Certificates</strong> allowing players to obtain Pokémon from previous events.</li>
        {pw_unlock_li}
      </ul>
    </section>

    <section id="spotlight">
      <h2>Spotlight Pokémon Profiles</h2>
      <div class="faq-list">{"".join(profile_cards)}</div>
    </section>

    <section id="select-ui">
      <h2>Reading the Choose a Pokémon Screen</h2>
      <p>Each roster tile displays its Star Piece completion icon in the top-right corner, while the right panel previews the Pokémon's type, passive ability (such as Charmander's <em>Flame Spiral</em>), and <strong>Pokemon details</strong>. For mode-specific rankings, switch to the <a href="{BASE}tier-list/">5-Mode Tier List</a> or check the {ext(g["leaderboard_url"], "Official Live Leaderboard")}.</p>
      {fig("frames/choose-pokemon", "Choose a Pokemon screen in Godot 4.7 showing Star Piece badges on 18 roster tiles and Charmander's Flame Spiral passive on the right", caption="Choose a Pokémon grid in Godot 4.7 showing Star Piece slots, Charmander's Flame Spiral passive, and Profile/Leaderboard shortcuts.")}
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    title = f"Pokémon Survivor Burst All {n_roster} Playable Pokémon & Unlocks"
    desc = f"Filterable database of all {n_roster} leaderboard-ranked playable Pokémon in Pokémon Survivor Burst: pixel sprites, unlock groups, Top-window slots, and peak levels."
    return shell(BASE + "pokemon/", title, desc, main, "/assets/pokemon-survivor-burst/frames/choose-pokemon-1280.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_beginners(data, active_passwords, shell):
    g = data["game"]
    ctrl_rows = "".join(
        f'<tr><td><strong>{escape(c["action"])}</strong></td><td><code>{escape(c["keyboard"])}</code></td><td><code>{escape(c["controller"])}</code></td><td>{escape(c["notes"])}</td></tr>'
        for c in data["controls"]
    )
    mode_rows = "".join(
        f'<tr><td><strong>{escape(m["name"])}</strong></td><td>{escape(m["format"])}</td><td>{escape(m["coop"])}</td><td>{escape(m["key_goal"])}</td></tr>'
        for m in data["modes"]
    )
    weather_rows = "".join(
        f'<tr><td><strong>{escape(w["weather"])}</strong></td><td>{escape(w["types"])}</td><td><strong>{escape(w["damage"])}</strong></td><td>{escape(w["projectile_size"])}</td><td><strong>{escape(w["exp"])}</strong></td><td>{escape(w["duration"])}</td></tr>'
        for w in data["weather_forecast"]
    )

    step5 = (
        f'Activate <strong>Tome 1</strong>, check <a href="{BASE}codes/">community-reported passwords</a>, and enable Cloud Save.'
        if active_passwords else
        f'Activate <strong>Tome 1</strong>, review <a href="{BASE}codes/">code status</a>, and enable Cloud Save.'
    )

    faqs = [
        ("How do you dash in Pokémon Survivor Burst?", "Press Q on keyboard or L1 / LB on a controller. The universal Dash ability was added for every playable Pokémon in Ver 7.1 and can be remapped in Options → Controls."),
        ("How do you unlock x2 and x3 Run Speed?", "Win a run with a Pokémon in Classic, Rush, or Tower to unlock ×2 and ×3 speed for that Pokémon in that mode (G increases speed, F decreases speed; R2/L2 on controller). Endless speed-up unlocks for all Pokémon once Endless Mode is unlocked, while Breach is permanently locked at ×1."),
        ("What do Star Pieces on the Pokémon select screen mean?", "Star Pieces are per-Pokémon completion markers showing which mode and achievement milestones you have cleared with that species. Filling them tracks roster mastery toward the 259 Achievement Medals."),
        ("How do you unlock and use Equipment slots?", "Equipment slots are unlocked through the Pokémon Training menu by spending Candies earned from runs, shops, and maxed-out Ability Capsules."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">BEGINNER'S GUIDE &amp; CORE SYSTEMS · {escape(g["current_version"])}</p>
    <h1>Pokémon Survivor Burst Beginner's Guide: Controls, Modes &amp; Weather</h1>
    <p class="byline">Megabonk.org · Updated {escape(data["updated_display"])} · {escape(g["current_version"])}</p>
  </header>

  <div class="quick-answer">
    <p><strong>First 30 Minutes — 5 Steps:</strong></p>
    <ol>
      <li>Start Classic with <strong>Mudkip</strong> (heal sustain) or <strong>Bulbasaur</strong> (AoE poison).</li>
      <li>Use <strong>Q / L1</strong> to Dash and <strong>C / Space / Enter</strong> for Burst.</li>
      <li>Clear Classic once to unlock <strong>×2 / ×3 speed</strong> (<code>G</code>/<code>F</code>).</li>
      <li>Unlock <strong>Rotom Core (35)</strong> and <strong>Kecleon Shop</strong> upgrades first.</li>
      <li>{step5}</li>
    </ol>
  </div>

  <article class="prose">
    <section id="controls">
      <h2>Default Keyboard &amp; Controller Controls</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Pokémon Survivor Burst keyboard and controller controls">
        <table>
          <thead><tr><th>Action</th><th>Keyboard</th><th>Controller</th><th>Notes</th></tr></thead>
          <tbody>{ctrl_rows}</tbody>
        </table>
      </div>
      {fig("promo/hero-burst", "Lucario activating an AoE Burst ring in Tower Mode Floor 28 while managing shields and combo multiplier", eager=True, caption="Tower Mode Floor 28/50 HUD: watch your Shield bonus (+8), Score Combo multiplier (x58!), and right-side W/M/X/R hotkeys.")}
    </section>

    <section id="modes">
      <h2>{len(data["modes"])} Core Game Modes Explained</h2>
      <p>The Game Mode Selection Menu (reworked in Ver 11.5.0) organizes solo, co-op, and rotating seasonal activities into seven core modes—with Breach, Titan, Distortion, and Seasonal Challenge grouped under seasonal online content:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Pokémon Survivor Burst core game modes">
        <table>
          <thead><tr><th>Mode</th><th>Structure</th><th>Co-op / Online</th><th>Primary Objective</th></tr></thead>
          <tbody>{mode_rows}</tbody>
        </table>
      </div>
      <p>Ready to climb the boards? Check which Pokémon dominate each mode on our <a href="{BASE}tier-list/">5-Mode Leaderboard Tier List</a>.</p>
    </section>

    <section id="weather">
      <h2>Castform's Forecast: Exact Weather Bonuses</h2>
      <p>When Castform's Forecast triggers mid-run, match the weather to your main skill types. Every forecast lasts <strong>5.0 minutes</strong> and grants <strong>+50% Damage</strong>, <strong>+10% Projectile Size</strong> to its five boosted types, and <strong>+50% EXP</strong> across the run:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Castform Forecast weather bonuses">
        <table>
          <thead><tr><th>Weather</th><th>Boosted Skill Types</th><th>Damage</th><th>Projectile Size</th><th>EXP</th><th>Duration</th></tr></thead>
          <tbody>{weather_rows}</tbody>
        </table>
      </div>
      {fig("frames/castform-forecast", "Castform Forecast selection screen listing Sun, Rain, Sandstorm, and Snow with +50% Damage, +10% Projectile size, +50% EXP, and 5.0 minutes duration", caption="Castform's Forecast menu: picking the weather matching your active move types stacks +50% damage and +50% EXP for 5 full minutes.")}
    </section>

    <section id="progression">
      <h2>Permanent Upgrades, Tomes, Evolution &amp; Magikarp Tips</h2>
      <ul>
        <li><strong>Rotom Tool System &amp; Kecleon Shop:</strong> Invest permanent currency into Kecleon's repeatable upgrades and unlock <strong>Rotom Core</strong> (cost 35) to deploy a Rotom Assistant with pickup/utility nodes every run.</li>
        <li><strong>Equipment &amp; Training:</strong> Spend Candies in the Pokémon Training menu to boost base stats and unlock Equipment slots. Once a Pokémon maxes all Bonuses, Ability Capsules convert into extra Candies or Fragments.</li>
        <li><strong>Tomes (Free Battle Pass) &amp; Mega Evolution:</strong> Activate Tomes 1–7 (and Infinite Tome) one at a time to claim quests, Mega Stones (such as Sceptilite at Tome 2 Tier 58), and Z-Moves.</li>
        <li><strong>Evolving Magikarp:</strong> Magikarp starts weak early—upgrade its Training stats first, save your Burst for the first miniboss to roll a reliable TM attack, and kite until evolution into Gyarados.</li>
        <li><strong>Star Pieces &amp; Medals:</strong> Track per-Pokémon Star Pieces on the roster grid toward {g["achievement_medals_total"]} Achievement Medals, and check <a href="{BASE}pokemon/">All {len(data["roster"])} Ranked Pokémon</a> to plan your next unlock.</li>
      </ul>
      {fig("frames/rotom-tool", "Rotom Tool System skill tree highlighting Rotom Core at unlock cost 35 with branching utility nodes", caption="Rotom Tool System: unlocking Rotom Core (35) opens branching utility nodes including magnet and candy boosts.")}
      {fig("frames/rush-dialga", "Garchomp fighting Rush Mode Boss 4/4 Dialga in Godot 4.7", caption="Rush Mode Boss 4/4 against Dialga: save your Burst and Dash cooldowns to dodge dense boss projectile waves.")}
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    title = "Pokémon Survivor Burst Beginner's Guide: Controls & Weather"
    desc = "Learn Pokémon Survivor Burst fast: Dash (Q/L1), Burst, x3 speed controls, 7 core modes, exact Castform Forecast weather bonuses, Rotom Tools, and Magikarp tips."
    return shell(BASE + "beginners-guide/", title, desc, main, "/assets/pokemon-survivor-burst/frames/castform-forecast-1280.webp", fmt="beginner", tools=False), [q for q, _ in faqs]


def build_trust_and_404(data, email, active_passwords, shell):
    g = data["game"]
    n_roster = len(data["roster"])
    n_patches = len(data["patches"])
    pw_tags = format_pw_code_tags(active_passwords)
    pw_method_note = (
        f"Community-reported select-screen password unlocks ({pw_tags}) are labeled explicitly as Community-Reported (not official patch-note strings) and scheduled for periodic re-checks."
        if active_passwords else
        "Any community-reported password unlocks are labeled explicitly by evidence tier when active and scheduled for periodic re-checks."
    )

    about_main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">ABOUT THIS SECTION · MEGABONK.ORG</p>
    <h1>About This Pokémon Survivor Burst Guide</h1>
    <p class="byline">Updated {escape(data["updated_display"])} · Calibrated to {escape(g["current_version"])}</p>
  </header>
  <article class="prose">
    <section id="affiliation">
      <h2>Independent Fan Guide</h2>
      <p>This Pokémon Survivor Burst section is published independently by Megabonk.org. It is not affiliated with, endorsed by, or sponsored by <strong>Clessio (ClessioTV)</strong>, <strong>Nintendo</strong>, <strong>Game Freak</strong>, or <strong>The Pokémon Company</strong>. All game sprites, names, and screenshots belong to their respective owners.</p>
    </section>
    <section id="scope">
      <h2>What This Section Covers</h2>
      <ul>
        <li><a href="{BASE}codes/">Codes &amp; Secret Passwords</a>: Community-reported select-screen unlock passwords, name password protection notes, and disambiguation from JPTER78's PokéSurvivor.</li>
        <li><a href="{BASE}updates/">Updates &amp; Changelog</a>: {n_patches} official releases archived through {escape(g["current_version"])} ({escape(g["current_patch_name"])}).</li>
        <li><a href="{BASE}download/">Download &amp; Platforms</a>: Official Windows, macOS, Linux, and Android launchers, Steam Deck Linux setup, iOS status, and v11.4.0 save migration.</li>
        <li><a href="{BASE}tier-list/">5-Mode Leaderboard Tier List</a> &amp; <a href="{BASE}pokemon/">All {n_roster} Ranked Pokémon</a>: Full Top-window counts ({data["leaderboard_window_total"]} slots) and peak levels aggregated from the official leaderboard snapshot on {escape(data["updated_display"])}.</li>
        <li><a href="{BASE}beginners-guide/">Beginner's Guide</a>: Controls, {len(data["modes"])} core game modes, Castform Forecast numbers, and permanent upgrades.</li>
      </ul>
    </section>
    <section id="methodology">
      <h2>How Facts &amp; Leaderboard Data Are Verified</h2>
      <p>Patch notes, platform availability, and control changes are verified directly against ClessioTV's official {ext(g["itch_url"], "itch.io page")} and {ext(g["eevee_url"], "Eevee Expo thread")}. Roster counts, peak levels, and mode tier grids are derived from a dated read-only snapshot of the {ext(g["leaderboard_url"], "official leaderboard")} (covering Classic, Rush, Tower, Endless, and combined Seasons 1–3 Breach; Ver 11.5.0 Arceus Mode and the Ver 11.6.0 New Year Event Leaderboard are not yet included in that web snapshot). {pw_method_note}</p>
      <p><strong>Visual assets:</strong> In-game screenshots come from Clessio's official itch.io gallery (Godot 4.7 build), and {n_roster} species pixel icons are stored locally from the official leaderboard icon set (with Growlithe (Hisuian) reusing the official base Growlithe sprite where no separate regional file is hosted).</p>
    </section>
    <section id="disambiguation">
      <h2>Which Game This Section Covers</h2>
      <p>This section covers <strong>Pokémon Survivor Burst</strong> (also titled <em>PokéSurvivor Burst</em>), the free Godot 4.7 standalone fan game by ClessioTV. For JPTER78's browser-based game with gift-ticket promo codes, visit our separate <a href="/poke-survivor/">PokéSurvivor section</a>.</p>
    </section>
  </article>
</main>'''

    contact_main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">CONTACT &amp; CORRECTIONS · MEGABONK.ORG</p>
    <h1>Contact &amp; Corrections for Pokémon Survivor Burst Guides</h1>
    <p class="byline">Updated {escape(data["updated_display"])}</p>
  </header>
  <article class="prose">
    <section id="email">
      <h2>Report New Passwords, Patch Notes or Corrections</h2>
      <p>Send newly observed secret unlock passwords, patch updates, broken links, or data corrections for this section to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>
      <ul>
        <li>Include the page URL, the game version (for example, {escape(g["current_version"])}), and the affected Pokémon, mode, or platform detail.</li>
        <li>For game crashes, launcher bugs, or account recovery issues, contact ClessioTV via the {ext(g["discord_url"], "Official Pokémon Survivor Burst Discord")} rather than this fan guide.</li>
      </ul>
    </section>
  </article>
</main>'''

    e404_main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">404 · POKÉMON SURVIVOR BURST SECTION</p>
    <h1>Page Not Found</h1>
  </header>
  <article class="prose">
    <p>That Pokémon Survivor Burst guide URL does not exist. Return to the <a href="{BASE}">Pokémon Survivor Burst Guide Home</a>, check <a href="{BASE}codes/">Codes &amp; Secret Passwords</a>, or browse <a href="{BASE}pokemon/">All {n_roster} Ranked Pokémon</a>.</p>
  </article>
</main>'''

    about_html = shell(BASE + "about/", "About This Pokémon Survivor Burst Guide | Megabonk.org", "About Megabonk.org's unofficial Pokémon Survivor Burst guide section, verification sources, and disambiguation from PokéSurvivor.", about_main, "/assets/pokemon-survivor-burst/promo/hero-burst-1280.webp", trust=True)
    contact_html = shell(BASE + "contact/", "Contact & Corrections — Pokémon Survivor Burst Guides", "Contact Megabonk.org to report new secret passwords, patch changes, or corrections for Pokémon Survivor Burst guides.", contact_main, "/assets/pokemon-survivor-burst/promo/hero-burst-1280.webp", trust=True)
    e404_html = shell(BASE + "404", "Page Not Found | Pokémon Survivor Burst Guide", "The requested Pokémon Survivor Burst guide page could not be found.", e404_main, "/assets/pokemon-survivor-burst/promo/hero-burst-1280.webp", trust=True, error=True)
    return about_html, contact_html, e404_html


def patch_privacy(data):
    """Idempotently update or append the scoped privacy section while preserving original EOL."""
    f = ROOT / "privacy-policy.html"
    raw = f.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    s = raw.decode("utf-8")
    block = (
        '<h2 id="pokemon-survivor-burst">Pokémon Survivor Burst guides and local tools</h2>'
        f'<p>Updated {escape(data["updated_display"])}. The Pokémon Survivor Burst copy buttons, patch filters, mode tabs, and roster table run locally in your browser. '
        'They do not store selections, transmit input, connect to game servers, or modify game saves. '
        "Ordinary Pokémon Survivor Burst guide pages inherit Megabonk.org's site-wide NitroPay advertising (Site 2373) and Umami analytics services described above; "
        'section About, Contact, and 404 pages carry no advertising. External links to itch.io, Eevee Expo, Discord, and the official leaderboard connect you to those third-party services when opened.</p>'
    )
    pattern = r'<h2 id="pokemon-survivor-burst">.*?</h2><p>.*?</p>'
    if re.search(pattern, s, flags=re.S):
        s_new = re.sub(pattern, block, s, count=1, flags=re.S)
    else:
        marker = "</main>" if "</main>" in s else "</body>"
        s_new = s.replace(marker, block + "\n" + marker, 1)
    out_bytes = s_new.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
    if out_bytes != raw:
        f.write_bytes(out_bytes)


def sync_tools_integration(tools_hash):
    """Keep config/integrations.json synced with exact versioned tools.js src while preserving EOL."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_rule = {
        "id": "psb-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-19 Pokémon Survivor Burst /yanjiu local copy buttons, patch filter, 5-mode tier tabs, and 119-Pokemon roster filter; no network or storage.",
        "include": [
            "pokemon-survivor-burst/codes/index.html",
            "pokemon-survivor-burst/pokemon/index.html",
            "pokemon-survivor-burst/tier-list/index.html",
            "pokemon-survivor-burst/updates/index.html",
        ],
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {
                    "src": f"/assets/pokemon-survivor-burst/tools.js?v={tools_hash}"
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
        if item.get("id") == "psb-tools":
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
    """Sync data/game-seo.json BEFORE write_html so FAQ wording updates never clash with stale entries."""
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
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_survivor_burst.py (2026-12-29)."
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
            "for fp in sorted((root/'pokemon-survivor-burst').rglob('*.html')) "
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
        f"{SITE}{BASE}updates/",
        f"{SITE}{BASE}download/",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}pokemon/",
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
    verify_leaderboard_integrity(data)

    hashes = {
        "theme": asset_hash("assets/pokemon-survivor-burst/theme.css"),
        "hub": asset_hash("assets/pokemon-survivor-burst/hub.css"),
        "tools": asset_hash("assets/pokemon-survivor-burst/tools.js"),
    }
    shell = make_shell(hashes)
    verify_code_clocks(data, shell)

    if as_of:
        as_of_dt = parse_iso_dt(as_of)
    elif anchor_updated:
        as_of_dt = parse_iso_dt(data["updated"])
    else:
        as_of_dt = datetime.now(timezone.utc)
    active_passwords, review_overdue = filter_secret_passwords(data["codes_meta"], as_of_dt)

    email = load_contact_email()

    home_html, home_qs = build_home(data, active_passwords, shell)
    codes_html, codes_qs = build_codes(data, active_passwords, review_overdue, shell)
    updates_html, updates_qs = build_updates(data, shell)
    download_html, download_qs = build_download(data, shell)
    tier_html, tier_qs = build_tier_list(data, shell)
    poke_html, poke_qs = build_pokemon_db(data, active_passwords, shell)
    beg_html, beg_qs = build_beginners(data, active_passwords, shell)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, active_passwords, shell)

    outputs = [
        ("pokemon-survivor-burst/index.html", home_html, home_qs),
        ("pokemon-survivor-burst/codes/index.html", codes_html, codes_qs),
        ("pokemon-survivor-burst/updates/index.html", updates_html, updates_qs),
        ("pokemon-survivor-burst/download/index.html", download_html, download_qs),
        ("pokemon-survivor-burst/tier-list/index.html", tier_html, tier_qs),
        ("pokemon-survivor-burst/pokemon/index.html", poke_html, poke_qs),
        ("pokemon-survivor-burst/beginners-guide/index.html", beg_html, beg_qs),
        ("pokemon-survivor-burst/about/index.html", about_html, []),
        ("pokemon-survivor-burst/contact/index.html", contact_html, []),
        ("pokemon-survivor-burst/404.html", e404_html, []),
    ]
    # Sync game-seo.json first so write_html's inline SEO hook matches updated FAQ wording
    sync_game_seo_json(outputs)

    for rel, html, _ in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")

    patch_privacy(data)

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "pokemon-survivor-burst"],
        check=True,
    )

    sync_tools_integration(hashes["tools"])

    import register_page as rp
    m = rp.load(ROOT, "pokemon-survivor-burst")
    f404 = ROOT / "pokemon-survivor-burst/404.html"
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
    print(f"Built {len(outputs)} Pokémon Survivor Burst pages (hashes={hashes}, clock={as_of_dt.date()}, slots={data['leaderboard_window_total']}) and synced registries.")


def main():
    ap = argparse.ArgumentParser(description="Build Pokémon Survivor Burst section")
    ap.add_argument("--as-of", help="ISO date/datetime for code clock filtering")
    ap.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data.updated for CI zero-drift checks")
    args = ap.parse_args()
    build(as_of=args.as_of, anchor_updated=args.as_of_updated)


if __name__ == "__main__":
    main()
