"""Build the Pokémon GO game hub, 4 tier-list tool pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Meta & rankings data: data/pokemon-go-data.json
- Page manifest: data/pokemon-go-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
"""
from html import escape
from pathlib import Path
import hashlib
import json
import re
import struct
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/pokemon-go/"
SITE = "https://megabonk.org"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'

ALL_TYPES = [
    "Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost", "Steel",
    "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon", "Dark", "Fairy",
]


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


def safe_json_ld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def load_data():
    return json.loads((ROOT / "data/pokemon-go-data.json").read_text(encoding="utf-8"))


def load_similar_data():
    return json.loads((ROOT / "data/pokemon-go-similar.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def icon_img(src, size=32, cls="pkm-icon"):
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{size}" height="{size}" alt="" loading="lazy">'


def fig(src, alt, eager=False, caption=""):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    cap = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    return f'<figure class="shot"><img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">{cap}</figure>'


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def tier_pill_cls(tier):
    return "t-" + tier.replace("+", "p")


def tags_html(row):
    out = []
    if row.get("mega"):
        out.append('<span class="tag tag-mega">Mega</span>')
    if row.get("shadow"):
        out.append('<span class="tag tag-shadow">Shadow</span>')
    if row.get("xl"):
        out.append('<span class="tag tag-xl">XL</span>')
    return "".join(out)


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash("assets/pokemon-go/theme.css")
    hub_v = asset_hash("assets/pokemon-go/hub.css") if home else ""
    tools_v = asset_hash("assets/pokemon-go/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "pokemon-go-theme guide-layout " + ("pokemon-go-hub" if home else "pokemon-go-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/pokemon-go/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/pokemon-go/tools.js?v={tools_v}"></script>' if tools else ""

    html = (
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
        f'<link rel="icon" href="/assets/pokemon-go/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/pokemon-go/favicon.svg">'
        f'<link rel="icon" type="image/png" sizes="64x64" href="/assets/pokemon-go/favicon-64.png">'
        f'<link rel="apple-touch-icon" href="/assets/pokemon-go/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/pokemon-go/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/pokemon-go/logo.svg" width="38" height="38" alt="">'
        f'<span><span class="brand-title">Pokémon GO</span><small>GBL &amp; Raid Tier Lists</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Pokémon GO guides"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Pokémon GO guides"></nav></details>'
        f'</div></header>'
        f'{main_html}'
        f'<footer class="site-footer"></footer></body></html>'
    )
    return clean_html(html)


def render_pvp_tier_grid(rows, mode_key):
    buckets = {"S": [], "A": [], "B": []}
    for r in rows:
        t = r["tier"]
        if t in buckets and len(buckets[t]) < (6 if t == "S" else 8):
            buckets[t].append(r)
    grid_rows = []
    for t in ("S", "A", "B"):
        chips = "".join(
            f'<a class="pkm-chip" href="#row-{escape(mode_key)}-{escape(r["speciesId"])}">'
            f'{icon_img(r["icon"], 32)}<span>#{r["rank"]} {escape(r["name"])}</span></a>'
            for r in buckets[t]
        )
        grid_rows.append(
            f'<div class="tier-row"><div class="tier-badge tier-{t.lower()}">{t}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    return f'<div class="tier-grid">{"".join(grid_rows)}</div>'


def render_pvp_tool(modes, include_roles=True):
    tabs_html = "".join(
        f'<button type="button" class="mode-tab{" is-active" if i == 0 else ""}" '
        f'data-mode="{escape(m["key"])}" aria-pressed="{"true" if i == 0 else "false"}">'
        f'{escape(m["label"])} ({len(m["rows"])})</button>'
        for i, m in enumerate(modes)
    )
    type_opts = '<option value="">All types</option>' + "".join(
        f'<option value="{t}">{t}</option>' for t in ALL_TYPES
    )
    sort_opts = (
        '<option value="rank">Overall Rank</option>'
        '<option value="score">Overall Score</option>'
        '<option value="lead">Lead Score</option>'
        '<option value="switch">Switch Score</option>'
        '<option value="closer">Closer Score</option>'
        if include_roles
        else '<option value="rank">Overall Rank</option><option value="score">Overall Score</option>'
    )
    rows_html = []
    for i, m in enumerate(modes):
        mk = m["key"]
        for r in m["rows"]:
            rid = f'row-{mk}-{r["speciesId"]}'
            types_csv = ",".join(r["types"])
            types_disp = " / ".join(r["types"])
            moves_disp = " · ".join(r["moves"])
            bonus = r.get("bonus_moves") or []
            bonus_html = (
                f' <span class="tag tag-mega">Super Mega +move: {escape(", ".join(bonus))}</span>'
                if bonus else ""
            )
            lead_v = "" if r.get("lead") is None else f'{r["lead"]:.1f}'
            sw_v = "" if r.get("switch") is None else f'{r["switch"]:.1f}'
            cl_v = "" if r.get("closer") is None else f'{r["closer"]:.1f}'
            role_cells = (
                f'<td>{lead_v or "—"}</td><td>{sw_v or "—"}</td><td>{cl_v or "—"}</td>'
                if include_roles else ""
            )
            counters_disp = ", ".join(r.get("counters") or []) or "—"
            note_flag = " *" if r.get("simulated_form") else ""
            rows_html.append(
                f'<tr id="{escape(rid)}" data-mode="{escape(mk)}" data-rank="{r["rank"]}" '
                f'data-score="{r["score"]}" data-lead="{lead_v}" data-switch="{sw_v}" data-closer="{cl_v}" '
                f'data-types="{escape(types_csv)}" data-mega="{1 if r["mega"] else 0}" '
                f'data-shadow="{1 if r["shadow"] else 0}" data-legendary="{1 if r["legendary"] else 0}" '
                f'data-xl="{1 if r["xl"] else 0}"{" hidden" if i > 0 else ""}>'
                f'<td><span class="tier-pill {tier_pill_cls(r["tier"])}">{escape(r["tier"])}</span></td>'
                f'<td>#{r["rank"]}</td>'
                f'<td><span class="pkm-cell">{icon_img(r["icon"], 28, "pkm-icon-sm")}<span>{escape(r["name"])}{note_flag}{tags_html(r)}</span></span></td>'
                f'<td>{escape(types_disp)}</td>'
                f'<td><strong>{r["score"]:.1f}</strong></td>'
                f'{role_cells}'
                f'<td>{escape(moves_disp)}{bonus_html}</td>'
                f'<td>{escape(counters_disp)}</td>'
                f'</tr>'
            )
    colspan = 10 if include_roles else 7
    role_heads = "<th>Lead</th><th>Switch</th><th>Closer</th>" if include_roles else ""
    return (
        f'<div class="tool-panel" data-pvp-tool>'
        f'<div class="mode-tabs" role="group" aria-label="League format">{tabs_html}</div>'
        f'<div class="filter-bar">'
        f'<label>Search Pokémon or move<input type="search" data-filter-search placeholder="e.g. Kyogre, Zacian, Clefable"></label>'
        f'<label>Type<select data-filter-type>{type_opts}</select></label>'
        f'<label>Roster filter<select data-filter-tag>'
        f'<option value="">All Pokémon</option>'
        f'<option value="non-legend">Non-Legendary only</option>'
        f'<option value="mega">Mega &amp; Primal only</option>'
        f'<option value="shadow">Shadow only</option>'
        f'<option value="no-xl">No XL Candy required</option>'
        f'</select></label>'
        f'<label>Sort by<select data-filter-sort>{sort_opts}</select></label>'
        f'</div>'
        f'<div class="filter-status-row"><span data-filter-status aria-live="polite">Showing {len(modes[0]["rows"])} of {len(modes[0]["rows"])} ranked Pokémon in this format.</span>'
        f'<button type="button" class="btn-reset" data-filter-reset>Reset filters</button></div>'
        f'<div class="table-scroll"><table class="data-table"><thead><tr>'
        f'<th>Tier</th><th>#</th><th>Pokémon</th><th>Type</th><th>Score</th>{role_heads}<th>Recommended Moveset</th><th>Key Checks</th>'
        f'</tr></thead><tbody data-pvp-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="{colspan}">No Pokémon matched your current filters. Clear search or reset filters to see the full league table.</td></tr>'
        f'</tbody></table></div></div>'
    )


def render_teams(team_list):
    cards = []
    for t in team_list:
        mems = "".join(
            f'<li>{icon_img(f"/assets/pokemon-go/icons/p-{m["dex"]}.webp", 36)}'
            f'<div><strong>{escape(m["name"])} · {escape(m["role"])}</strong>'
            f'<span>{escape(m["moves"])}</span></div></li>'
            for m in t["members"]
        )
        cards.append(
            f'<article class="team-card"><h3>{escape(t["name"])}</h3>'
            f'<p class="team-meta">{escape(t["format"])} · Investment: {escape(t["budget"])}</p>'
            f'<ul class="team-members">{mems}</ul>'
            f'<p>{escape(t["plan"])}</p></article>'
        )
    return f'<div class="team-grid">{"".join(cards)}</div>'


def build_home(data, similar):
    meta = data["meta"]
    ml_open = data["master_league"]["open"]
    ml_mega = data["master_league"]["mega"]
    gl_open = data["great_league"]["open"]
    ul_open = data["ultra_league"]["open"]
    pve_top = data["pve"]["overall"]
    n_lookup = len(data["quick_lookup"])
    n_weeks = len(data["schedule"])
    n_types = len(data["pve"]["by_type"])
    n_sim_active = len(similar["active_games"])
    n_sim_dead = len(similar["shutdown_games"])

    hero_w, hero_h = image_dims("assets/pokemon-go/promo/hero-daydream-800.webp")

    league_cards = [
        ("master", "Master League", "Uncapped CP · Open & Mega", "/pokemon-go/master-league-tier-list/", ml_open[0], f'{ml_open[0]["score"]:.1f}'),
        ("great", "Great League", "1,500 CP · Open & Fighting", "/pokemon-go/great-league-tier-list/", gl_open[0], f'{gl_open[0]["score"]:.1f}'),
        ("ultra", "Ultra League", "2,500 CP · XL & Mega", "/pokemon-go/ultra-league-tier-list/", ul_open[0], f'{ul_open[0]["score"]:.1f}'),
        ("raid", "PvE Raid Attackers", f"All {n_types} Types · eDPS/TDO", "/pokemon-go/tier-list/", pve_top[0], f'{pve_top[0].get("score", pve_top[0].get("edps", ""))}'),
    ]
    league_bar_html = "".join(
        f'<a class="pgo-league-card is-{cls}" href="{href}">'
        f'<div class="pgo-league-top"><span class="pgo-league-pill">{name}</span><span class="pgo-league-sub">{sub}</span></div>'
        f'<div class="pgo-league-champ">{icon_img(champ["icon"], 42, "pgo-champ-ic")}'
        f'<div><small>#1 Ranked</small><strong>{escape(champ["name"])}</strong></div>'
        f'<span class="pgo-league-arrow" aria-hidden="true">→</span></div></a>'
        for cls, name, sub, href, champ, _sc in league_cards
    )

    task_cards = [
        ("/pokemon-go/master-league-tier-list/", "/assets/pokemon-go/icons/p-382.webp", "Master League Tier List", "Open, Mega Edition & Premier rankings + 3 teams", "master"),
        ("/pokemon-go/tier-list/", "/assets/pokemon-go/icons/p-384.webp", "Overall & Raid Tier List", f"All {n_types} PvE Raid types (eDPS/TDO) + PvP split", "raid"),
        ("/pokemon-go/great-league-tier-list/", "/assets/pokemon-go/icons/p-809.webp", "Great League Tier List", "1,500 CP Open, Mega Edition & Fighting Cup", "great"),
        ("/pokemon-go/ultra-league-tier-list/", "/assets/pokemon-go/icons/p-959.webp", "Ultra League Tier List", "2,500 CP Open & Mega Edition + XL filter", "ultra"),
        ("/pokemon-go/#schedule", "/assets/pokemon-go/icons/p-484.webp", "Daydream GBL Schedule", f"{n_weeks}-week rotation & 4x Stardust dates", "schedule"),
        ("/pokemon-go/#move-changes", "/assets/pokemon-go/icons/p-36.webp", "Dec 2026 Move Changes", "Buffs, nerfs & new move pool winners", "moves"),
        (
            "/pokemon-go/games-like-pokemon-go/",
            "/assets/pokemon-go/similar/monster-hunter-now.webp",
            f"{n_sim_active} Fun Games Like Pokémon GO (2026)",
            f"Filter {n_sim_active} active GPS, step-counter & offline alternatives + {n_sim_dead} shut-down apps to skip",
            "similar",
        ),
    ]
    tasks_html = "".join(
        f'<a class="pgo-tool-card is-{tag}" href="{href}">'
        f'<img src="{img}" width="44" height="44" alt="" loading="eager">'
        f'<div><strong>{escape(title)}</strong><p>{escape(sub)}</p></div></a>'
        for href, img, title, sub, tag in task_cards
    )

    def snap_items(rows, n=5, score_fmt=lambda r: f'{r["score"]:.1f}'):
        return "".join(
            f'<li>{icon_img(r["icon"], 28, "pkm-icon-sm")}<span>#{r["rank"]} {escape(r["name"])} ({score_fmt(r)})</span></li>'
            for r in rows[:n]
        )

    sched_rows = []
    for w in data["schedule"]:
        st = w.get("status", "")
        badge = ""
        if st == "active":
            badge = ' <span class="tag tag-buff">Active Now</span>'
        elif st == "next":
            badge = ' <span class="tag tag-mega">Next Up</span>'
        dust = '<span class="tag tag-buff">4× Win Stardust</span>' if w["stardust_4x"] else "Standard"
        sched_rows.append(
            f'<tr><td><strong>{escape(w["dates"])}</strong>{badge}</td>'
            f'<td>{escape(" · ".join(w["leagues"]))}</td>'
            f'<td>{dust}</td></tr>'
        )

    mc_rows = []
    for mc in data["move_changes"]:
        d = mc["direction"]
        cls = "tag-buff" if d in ("Buff", "Move Pool") else ("tag-nerf" if d == "Nerf" else "tag-rework")
        mc_rows.append(
            f'<tr><td><strong>{escape(mc["move"])}</strong></td>'
            f'<td><span class="tag {cls}">{escape(d)}</span></td>'
            f'<td>{escape(mc["change"])}</td>'
            f'<td>{escape(mc["impact"])}</td></tr>'
        )

    faqs = [
        (
            "When does Master League: Mega Edition start in Daydream Destinations?",
            "Master League: Mega Edition ran December 22–29 and is live now alongside Great and Ultra Mega Editions from December 29, 2026 to January 5, 2027 (starting 1:00 p.m. PST) with 4x Stardust win rewards.",
        ),
        (
            "What is the best Pokémon in Pokémon GO Master League right now?",
            f"In Open Master League, {ml_open[0]['name']} ({ml_open[0]['score']:.1f}) and {ml_open[1]['name']} ({ml_open[1]['score']:.1f}) hold the top two spots. In Master League: Mega Edition, {ml_mega[0]['name']} ({ml_mega[0]['score']:.1f}) ranks #1 ahead of {ml_mega[1]['name']} and {ml_mega[2]['name']}.",
        ),
        (
            "What are the best PvE Raid Attackers overall in Pokémon GO?",
            f"By overall raid performance score, {pve_top[0]['name']}, {pve_top[1]['name']}, and {pve_top[2]['name']} lead the chart, while {data['pve']['by_type']['Dragon'][0]['name']} (Dragon), {data['pve']['by_type']['Steel'][0]['name']} (Steel), and {data['pve']['by_type']['Ground'][0]['name']} (Ground) top their individual types.",
        ),
        (
            "How many Mega-Evolved Pokémon can you use on a Mega Edition GBL team?",
            "You can bring only one Mega-Evolved or Primal Pokémon per three-Pokémon battle party in Great, Ultra, or Master League: Mega Edition, paired with two non-Mega anchors.",
        ),
        (
            "Which Pokémon gained the most from the December 2026 Daydream Destinations move update?",
            "Clefable gained Mystical Fire and jumped into the top 4 of Great League: Mega Edition and top 2 of Ultra League: Mega Edition. Alolan Muk also rose to #4 Ultra Mega following the Brutal Swing buff from 55 to 60 power.",
        ),
        (
            "Are these Pokémon GO rankings official?",
            "No. Megabonk.org is an unofficial fan guide. PvP scores are compiled from PvPoke open-source simulations (29 Dec 2026), PvE eDPS/TDO numbers come from the Pokémon GO Hub database (19 Dec 2026), and schedule rules come directly from the official Daydream Destinations announcement.",
        ),
        (
            "What are the best active games like Pokémon GO in 2026?",
            f"Our {n_sim_active}-game filterable directory highlights Monster Hunter Now for action combat, Pikmin Bloom for cozy daily walks, Soundmap for GPS music collecting, Jurassic World Alive for dinosaurs, Orna for deep GPS RPG play, and Coromon or Hero of Aethric for no-walking play, while flagging {n_sim_dead} shut-down titles including Peridot and Pocket Mortys.",
        ),
    ]

    lookup_json = safe_json_ld(data["quick_lookup"])
    frame_html = fig(
        "/assets/pokemon-go/frames/mega-master-garchomp-lugia.webp",
        "Pokémon GO Master League: Mega Edition battle featuring Mega Garchomp facing Lugia during Daydream Destinations",
    )

    main_html = f'''<main id="main">
  <section class="hub-hero">
    <div class="wrap hub-hero-grid">
      <div>
        <p class="hub-kicker"><span class="pgo-season-pill">{escape(meta["season"])}</span><span>UNOFFICIAL FAN GUIDE · UPDATED 30 DEC 2026</span></p>
        <h1>Pokémon GO Guide &amp; Tier Lists</h1>
        <p class="hub-sub">Filterable GO Battle League tier lists (Master, Great, Ultra &amp; Mega Editions), all {n_types}-type PvE Raid attacker rankings, and verified Daydream Destinations rotations.</p>
        <div class="status-strip">
          <span>iOS &amp; Android · Free</span>
          <span>4 Leagues · {n_types} Raid Types</span>
          <span>{n_weeks}-Week GBL Schedule</span>
        </div>
        <div class="hero-ctas">
          <a class="cta-primary" href="/pokemon-go/master-league-tier-list/">Master League Tier List</a>
          <a class="cta-secondary" href="/pokemon-go/tier-list/">PvE Raid Tier List</a>
        </div>
      </div>
      <div class="hero-art">
        <span class="pgo-arena-badge">DAYDREAM DESTINATIONS · GBL &amp; RAIDS</span>
        <img src="/assets/pokemon-go/promo/hero-daydream-800.webp" srcset="/assets/pokemon-go/promo/hero-daydream-800.webp 800w, /assets/pokemon-go/promo/hero-daydream-1280.webp 1280w" sizes="(max-width: 960px) 100vw, 480px" width="{hero_w}" height="{hero_h}" loading="eager" alt="Pokémon GO Daydream Destinations seasonal key art showing Mega Drampa and Mega Froslass">
      </div>
    </div>
  </section>

  <div class="pgo-league-wrap">
    <div class="wrap">
      <div class="pgo-league-strip" aria-label="4 League #1 Champions">{league_bar_html}</div>
    </div>
  </div>

  <div class="wrap">
    <section class="pgo-hub-nav" data-hub-entries aria-label="Primary Pokémon GO tools">
      <div class="pgo-tools-grid">{tasks_html}</div>
    </section>

    <section id="meta-snapshot" class="section-block">
      <h2>Current Meta Snapshot (Daydream Destinations)</h2>
      <p>Top 5 community-reported rankings across all four major formats as of December 30, 2026. Great, Ultra, and Master League: Mega Editions are live December 29–January 5 with 4× Stardust win rewards, followed by Great League: Mega Edition and Fighting Cup on January 5–12.</p>
      <div class="snapshot-grid">
        <article class="snap-card">
          <h3>Master League: Mega</h3>
          <ol class="snap-list">{snap_items(ml_mega)}</ol>
          <a class="snap-more" href="/pokemon-go/master-league-tier-list/?mode=mega">Full Mega &amp; Open ML list →</a>
        </article>
        <article class="snap-card">
          <h3>PvE Raid Attackers</h3>
          <ol class="snap-list">{snap_items(pve_top, 5, lambda r: r["tier"])}</ol>
          <a class="snap-more" href="/pokemon-go/tier-list/">All {n_types} Raid types →</a>
        </article>
        <article class="snap-card">
          <h3>Great League (1,500)</h3>
          <ol class="snap-list">{snap_items(gl_open)}</ol>
          <a class="snap-more" href="/pokemon-go/great-league-tier-list/">Great &amp; Fighting Cup →</a>
        </article>
        <article class="snap-card">
          <h3>Ultra League (2,500)</h3>
          <ol class="snap-list">{snap_items(ul_open)}</ol>
          <a class="snap-more" href="/pokemon-go/ultra-league-tier-list/">Ultra &amp; Mega Edition →</a>
        </article>
      </div>
    </section>

    <section id="quick-lookup" class="section-block">
      <h2>Cross-Mode Pokémon Rank Lookup</h2>
      <p>Search {n_lookup} top-ranked Pokémon across Open Master League, Master League: Mega Edition, Great League, Ultra League, and PvE Raids at once.</p>
      <div class="tool-panel" data-hub-lookup>
        <div class="filter-bar">
          <label>Search Pokémon name<input type="search" data-lookup-input placeholder="Type Kyogre, Zacian, Clefable, Tinkaton, Eternatus..."></label>
        </div>
        <div class="lookup-chips" aria-label="Quick searches">
          <button type="button" class="lookup-chip" data-q="Kyogre">Kyogre</button>
          <button type="button" class="lookup-chip" data-q="Zacian">Zacian</button>
          <button type="button" class="lookup-chip" data-q="Palkia">Palkia</button>
          <button type="button" class="lookup-chip" data-q="Clefable">Clefable</button>
          <button type="button" class="lookup-chip" data-q="Tinkaton">Tinkaton</button>
          <button type="button" class="lookup-chip" data-q="Metagross">Metagross</button>
        </div>
        <p class="filter-status-row"><span data-lookup-status aria-live="polite">Showing top 6 featured Pokémon out of {n_lookup} indexed across GBL &amp; Raids.</span></p>
        <div class="lookup-results" data-lookup-results></div>
        <script id="pgo-lookup-data" type="application/json">{lookup_json}</script>
      </div>
    </section>

    <section id="latest-updates" class="section-block">
      <h2>Latest Updates</h2>
      <ul class="updates-list">
        <li><time datetime="2026-12-30">30 Dec 2026</time>Synced <a href="/pokemon-go/great-league-tier-list/">Fighting Cup: Great League Edition</a> (Jan 5–12, 1,500 CP Fighting-only with Flying/Psychic/Ghost &amp; Mega banned) to PvPoke commit 6dff1dbd (29 Dec 2026)—Shadow Machamp (#1), Throh (#2), and Hakamo-o (#3) lead the cup—and advanced the active GBL schedule to the Dec 29–Jan 5 All-Mega 4× Stardust week. Open/Mega/Ultra/Master rankings and Dec move balance are unchanged.</li>
        <li><time datetime="2026-12-25">25 Dec 2026</time>Synced <a href="/pokemon-go/great-league-tier-list/">Holiday Cup: Great League Edition</a> to PvPoke commit 2b9adddd (24 Dec 2026) after temporary Holiday Cup bans on Morpeko, Mimikyu, Cramorant, and Minior—Annihilape (#1), Shadow Sableye (#2), and Lopunny (#3) now lead the cup, with an updated Holiday Cup team. Open/Mega/Ultra/Master rankings and Dec move balance are unchanged.</li>
        <li><time datetime="2026-12-23">23 Dec 2026</time>Synced <a href="/pokemon-go/master-league-tier-list/?mode=mega">Master</a>, <a href="/pokemon-go/great-league-tier-list/">Great</a> &amp; <a href="/pokemon-go/ultra-league-tier-list/">Ultra Mega Edition</a> rankings to PvPoke commit 0af1aa78 (Mega Metagross #12 ML Mega, Mega Mewtwo X #14, Florges #5 UL Mega) and switched the active Dec 22–29 GBL rotation.</li>
        <li><time datetime="{escape(similar["updated"])}">{escape(similar["updated_display"])}</time><a href="/pokemon-go/games-like-pokemon-go/">{n_sim_active} Fun Games Like Pokémon GO</a> added with filterable GPS, step-counter, and offline rankings plus a {n_sim_dead}-app shutdown tracker (including Peridot and Pocket Mortys).</li>
        <li><time datetime="2026-12-19">19 Dec 2026</time><a href="/pokemon-go/master-league-tier-list/">Master League Tier List</a> synced for Dec 22 Mega Edition (Primal Kyogre #1, Origin Palkia #2, Mega Gyarados #3) and Master Premier.</li>
        <li><time datetime="2026-12-19">19 Dec 2026</time><a href="/pokemon-go/tier-list/">Overall &amp; PvE Raid Tier List</a> updated with all {n_types} elemental types ({sum(len(v) for v in data['pve']['by_type'].values())} attacker entries) and Super Mega moves.</li>
        <li><time datetime="2026-12-19">19 Dec 2026</time><a href="/pokemon-go/great-league-tier-list/">Great League</a> &amp; <a href="/pokemon-go/ultra-league-tier-list/">Ultra League</a> synced with Dec 1 Mystical Fire Clefable, Brutal Swing buff, and Holiday Cup.</li>
      </ul>
    </section>

    <section id="schedule" class="section-block">
      <h2>GO Battle League: Daydream Destinations Schedule ({n_weeks} Weeks)</h2>
      <p>All weekly rotations switch on Tuesdays at 1:00 p.m. PST (GMT −8). Thursdays feature GO Battle Thursday with up to 10 daily sets (50 battles) and up to 4× win Stardust outside Pokémon GO Tour: Global week. Full official rules are published in the {ext(meta["official_announcement"], "Daydream Destinations GBL announcement")}.</p>
      <div class="table-scroll"><table class="data-table">
        <thead><tr><th>Week (1:00 p.m. PST)</th><th>Active Leagues &amp; Cups</th><th>Win Reward Bonus</th></tr></thead>
        <tbody>{"".join(sched_rows)}</tbody>
      </table></div>
      {frame_html}
    </section>

    <section id="move-changes" class="section-block">
      <h2>December 2026 Move Balance &amp; Pool Winners</h2>
      <p>Daydream Destinations introduced 13 Trainer Battle attack adjustments and move pool additions across 28 species. These changes explain why Clefable, Alolan Muk, Lopunny, and Abomasnow climbed sharply across December rankings.</p>
      <div class="table-scroll"><table class="data-table">
        <thead><tr><th>Move / Pokémon</th><th>Type</th><th>Adjustment</th><th>Meta Impact</th></tr></thead>
        <tbody>{"".join(mc_rows)}</tbody>
      </table></div>
    </section>

    {faq_section(faqs)}
  </div>
</main>'''

    html = shell(
        BASE,
        "Pokémon GO Tier Lists & GBL Guide (Daydream Destinations)",
        "Pokémon GO tier lists for Daydream Destinations: Master, Great, and Ultra League (Open & Mega Editions), 18-type PvE Raid attackers, teams, and schedule.",
        main_html,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        fmt="hub",
        home=True,
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_master_league(data):
    ml = data["master_league"]
    open_rows = ml["open"]
    mega_rows = ml["mega"]
    prem_rows = ml["premier"]

    faqs = [
        (
            "Who is #1 in Pokémon GO Master League right now?",
            f"In Open Master League, {open_rows[0]['name']} ({open_rows[0]['score']:.1f}) ranks #1 ahead of {open_rows[1]['name']} ({open_rows[1]['score']:.1f}) and {open_rows[2]['name']} ({open_rows[2]['score']:.1f}). In Master League: Mega Edition, {mega_rows[0]['name']} ({mega_rows[0]['score']:.1f}) takes #1 overall.",
        ),
        (
            "What is the difference between Open Master League and Master League: Mega Edition?",
            "Both formats have no CP cap, but Master League: Mega Edition allows one Mega-Evolved or Primal Pokémon per three-Pokémon team. That single slot elevates Primal Kyogre, Mega Gyarados, Mega Garchomp, and Mega Dragonite to the top of the meta.",
        ),
        (
            "Can you compete in Master League without Level 50 Legendaries?",
            f"In Open Master League, under-leveled Legendaries lose mirror CMP ties and bulk breakpoints. Players without Legendary XL Candy should invest in Master Premier staples that also scale into Open play, led by {prem_rows[0]['name']}, {prem_rows[2]['name']}, {prem_rows[3]['name']}, and {prem_rows[4]['name']}.",
        ),
        (
            "Why did Metagross climb to #4 in Open Master League?",
            "Running Shadow Claw alongside Meteor Mash and Earthquake gives Metagross much faster energy generation and strong neutral play against Psychic, Ghost, Fairy, and Steel cores.",
        ),
    ]

    goals_rows = [
        ("Best Overall Mega Slot", "Primal Kyogre · Mega Gyarados · Mega Garchomp", "Primal Kyogre (#1 Mega, 99.5) dominates neutral and Steel matchups with Waterfall + Avalanche/Thunder; Mega Gyarados (#3) and Mega Garchomp (#4) are easier to max.", "Only one Mega/Primal is allowed per team."),
        ("Best Open Master Anchors", "Origin Palkia · Crowned Sword Zacian · White Kyurem", "Top three Open Master scores (98.3 / 97.1 / 93.9) with elite Dragon, Fairy/Steel, and Ice/Fire coverage.", "Requires Level 50 Legendary Candy XL and signature moves."),
        ("Best Non-Legendary / Premier", "Shadow Metagross · Metagross · Florges · Primarina", "Top four Master Premier picks (94.8–98.0); Metagross also ranks #4 in Open Master League.", "Struggles against Primal Kyogre or Mega Garchomp without a Dragon/Water partner."),
        ("Best Safe Switches", "Origin Palkia · Complete Zygarde · Origin Dialga", "High neutral damage and bulk keep switch advantage when you lose the lead.", "Zygarde Complete requires a long Zygarde Cell grind."),
    ]
    goals_html = "".join(
        f'<tr><td><strong>{escape(g)}</strong></td><td>{escape(p)}</td><td>{escape(w)}</td><td>{escape(tr)}</td></tr>'
        for g, p, w, tr in goals_rows
    )

    modes = [
        {"key": "open", "label": "Open Master League", "rows": open_rows},
        {"key": "mega", "label": "Master League: Mega Edition", "rows": mega_rows},
        {"key": "premier", "label": "Master Premier (No Legendaries)", "rows": prem_rows},
    ]

    ml_mega_weeks = [w for w in data["schedule"] if "Master League: Mega Edition" in w["leagues"]]
    ml_mega_dust = sum(1 for w in ml_mega_weeks if w["stardust_4x"])
    dust_phrase = (
        f"all {ml_mega_dust} of those weeks"
        if ml_mega_dust == len(ml_mega_weeks)
        else f"{ml_mega_dust} of those {len(ml_mega_weeks)} weeks"
    )

    frame_html = fig(
        "/assets/pokemon-go/frames/mega-master-primal-kyogre.webp",
        "Pokémon GO Master League: Mega Edition match showing Primal Kyogre paired with Crowned Sword Zacian and Origin Dialga",
    )

    main_html = f'''<main class="wrap" id="main">
  <nav class="breadcrumbs" aria-label="Breadcrumb"></nav>
  <header class="article-head">
    <p class="eyebrow">GO Battle League · No CP Cap</p>
    <h1>Pokémon GO Master League Tier List (Open, Mega &amp; Premier)</h1>
    <p class="byline">Megabonk.org · Updated 30 Dec 2026 · Daydream Destinations Season</p>
    <p class="lead">Compare all three Master League formats in one place. <strong>Origin Palkia</strong> (#1 Open, 98.3) and <strong>Crowned Sword Zacian</strong> (#2 Open, 97.1) lead standard play, while <strong>Primal Kyogre</strong> (#1 Mega, 99.5) headlines Master League: Mega Edition live December 29, 2026–January 5, 2027.</p>
  </header>

  <p class="meta-strip"><strong>Daydream Destinations · Community-Reported Rankings</strong> · Ranked for GO Battle League Open Master ({len(open_rows)} Pokémon), Mega Edition ({len(mega_rows)} Pokémon), and Master Premier ({len(prem_rows)} Pokémon) using PvPoke open-source simulations (verified 29 Dec 2026). Click any Pokémon chip below to jump straight to its full moveset and checks.</p>

  {render_pvp_tier_grid(open_rows, "open")}

  <nav class="toc" aria-label="On this page">
    <a href="#rankings">Full Interactive Rankings</a>
    <a href="#goal-picks">Best Picks by Goal</a>
    <a href="#teams">Recommended 3-Pokémon Teams</a>
    <a href="#mega-shift">Mega Edition &amp; Dec 2026 Shifts</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="rankings" class="section-block">
    <h2>Interactive Master League Rankings (Open, Mega &amp; Premier)</h2>
    <p>Switch between <strong>Open Master League</strong>, <strong>Master League: Mega Edition</strong> (live Dec 29–Jan 5 with 4× win Stardust), and <strong>Master Premier</strong>. Use the sort menu to compare Overall, Lead, Switch, and Closer scores, or filter out Legendaries to find accessible builds.</p>
    {render_pvp_tool(modes, include_roles=True)}
  </section>

  <section id="goal-picks" class="section-block">
    <h2>Best Master League Picks by Goal</h2>
    <div class="table-scroll"><table class="data-table">
      <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
      <tbody>{goals_html}</tbody>
    </table></div>
  </section>

  <section id="teams" class="section-block">
    <h2>Recommended Master League Teams (Daydream Destinations)</h2>
    <p>Each lineup balances a high-pressure lead, a neutral safe swap, and a shields-down closer. In Mega Edition, keep strictly one Mega or Primal Pokémon per party.</p>
    {render_teams(ml["teams"])}
    {frame_html}
  </section>

  <section id="mega-shift" class="section-block prose">
    <h2>Master League: Mega Edition &amp; December 2026 Meta Shifts</h2>
    <p>Unlike traditional seasons where Mega Master appeared only briefly, {ext(data["meta"]["official_announcement"], "Daydream Destinations")} schedules <strong>Master League: Mega Edition</strong> {len(ml_mega_weeks)} separate weeks from December 2026 through March 2, 2027 (with 4× win Stardust on {dust_phrase}). Prioritizing one Level 50 Mega or Primal anchor pays off all season.</p>
    <ul>
      <li><strong>Primal Kyogre (#1 Mega, 99.5):</strong> Beats Steels, Grounds, and Fires while threatening Dragons with Avalanche and mirror Waters with Thunder.</li>
      <li><strong>Super Mega Entries (#6 Mega Dragonite, #10 Mega Mewtwo Y, #14 Mega Mewtwo X):</strong> Enhanced "+" moves such as Outrage+, Future Sight+, and Dynamic Punch+ push Super Mega evolutions straight into top-15 contention, though the December 1 <strong>Psystrike</strong> energy increase slightly slows Mewtwo's first charged attack.</li>
      <li><strong>Therian Landorus &amp; Genies Buffed:</strong> Sandsear Storm, Wildbolt Storm, and Bleakwind Storm all climbed from 60 to 70 Trainer Battle power on December 1, improving Ground and Electric closing power against Steel cores.</li>
      <li><strong>Budget Bridge into Open ML:</strong> Maxing <strong>Metagross</strong> (Shadow Claw / Meteor Mash + Earthquake, #4 Open and #2 Premier) and <strong>Mega Gyarados</strong> (#3 Mega Edition) gives a realistic path to Legend without spending hundreds of Raid Passes on Legendary XL Candy.</li>
    </ul>
  </section>

  {faq_section(faqs)}
  <section class="related-guides"></section>
</main>'''

    html = shell(
        BASE + "master-league-tier-list/",
        "Pokémon GO Master League Tier List (Open, Mega & Premier)",
        "Daydream Destinations Pokémon GO Master League tier list: compare Open Master, Dec 22 Mega Edition, and Master Premier with Lead/Switch/Closer scores, movesets, and teams.",
        main_html,
        "/assets/pokemon-go/frames/mega-master-primal-kyogre.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_overall_tier_list(data):
    pve_overall = data["pve"]["overall"]
    pve_by_type = data["pve"]["by_type"]
    ml_open = data["master_league"]["open"]
    gl_open = data["great_league"]["open"]
    ul_open = data["ultra_league"]["open"]
    n_types = len(pve_by_type)
    n_type_entries = sum(len(v) for v in pve_by_type.values())

    # First-screen Tier Grid for Overall Raid Attackers (SS/S/A/B)
    buckets = {"SS": [], "S": [], "A": [], "B": []}
    for r in pve_overall:
        t = r["tier"]
        if t in buckets and len(buckets[t]) < 8:
            buckets[t].append(r)

    grid_rows = []
    for t in ("SS", "S", "A", "B"):
        if not buckets[t]:
            continue
        bcls = "tier-s" if t in ("SS", "S") else ("tier-a" if t == "A" else "tier-b")
        chips = "".join(
            f'<a class="pkm-chip" href="#overall-{escape(r["speciesId"])}">'
            f'{icon_img(r["icon"], 32)}<span>#{r["rank"]} {escape(r["name"])}</span></a>'
            for r in buckets[t]
        )
        grid_rows.append(
            f'<div class="tier-row"><div class="tier-badge {bcls}">{escape(t)}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    tier_grid_html = f'<div class="tier-grid">{"".join(grid_rows)}</div>'

    # 18-type #1 summary grid
    best_by_type_rows = []
    for tname in ALL_TYPES:
        top = pve_by_type[tname][0]
        alt_non_mega = next((x for x in pve_by_type[tname] if not x["mega"]), pve_by_type[tname][1])
        best_by_type_rows.append(
            f'<tr><td><a href="#by-type" data-jump-type="{escape(tname)}"><strong>{escape(tname)}</strong></a></td>'
            f'<td><span class="pkm-cell">{icon_img(top["icon"], 28, "pkm-icon-sm")}<span>{escape(top["name"])}</span></span></td>'
            f'<td>{escape(top["fast"])} / {escape(top["charged"])}</td>'
            f'<td><strong>{top["edps"]:.2f}</strong></td>'
            f'<td>{top["tdo"]:.2f}</td>'
            f'<td><span class="pkm-cell">{icon_img(alt_non_mega["icon"], 28, "pkm-icon-sm")}<span>{escape(alt_non_mega["name"])}</span></span></td></tr>'
        )

    # Full 180-entry interactive PvE table
    type_opts = '<option value="ALL">All 18 Types (180 entries)</option>' + "".join(
        f'<option value="{t}"{" selected" if t == "Dragon" else ""}>{t}</option>' for t in ALL_TYPES
    )
    all_pve_rows = []
    for tname in ALL_TYPES:
        for r in pve_by_type[tname]:
            all_pve_rows.append(
                f'<tr data-type="{escape(tname)}" data-rank="{r["rank"]}" data-edps="{r["edps"]}" '
                f'data-tdo="{r["tdo"]}" data-mega="{1 if r["mega"] else 0}" data-shadow="{1 if r["shadow"] else 0}"'
                f'{" hidden" if tname != "Dragon" else ""}>'
                f'<td><span class="tier-pill {tier_pill_cls(r["tier"])}">{escape(r["tier"])}</span></td>'
                f'<td>{escape(tname)} #{r["rank"]}</td>'
                f'<td><span class="pkm-cell">{icon_img(r["icon"], 28, "pkm-icon-sm")}<span>{escape(r["name"])}{tags_html(r)}</span></span></td>'
                f'<td>{escape(r["fast"])}</td>'
                f'<td>{escape(r["charged"])}</td>'
                f'<td><strong>{r["edps"]:.2f}</strong></td>'
                f'<td>{r["dps"]:.2f}</td>'
                f'<td>{r["tdo"]:.2f}</td></tr>'
            )

    # Overall Top 30 Raid table
    overall_rows_html = "".join(
        f'<tr id="overall-{escape(r["speciesId"])}">'
        f'<td><span class="tier-pill {tier_pill_cls(r["tier"])}">{escape(r["tier"])}</span></td>'
        f'<td>#{r["rank"]}</td>'
        f'<td><span class="pkm-cell">{icon_img(r["icon"], 28, "pkm-icon-sm")}<span>{escape(r["name"])}{tags_html(r)}</span></span></td>'
        f'<td><strong>{r["score"]:,}</strong></td>'
        f'<td>{r["num1_counters"]}</td>'
        f'<td>{escape(r["top10_pct"])}</td></tr>'
        for r in pve_overall
    )

    pvp_split_rows = [
        ("Master League (No CP Cap)", f"#{1} {ml_open[0]['name']} · #{2} {ml_open[1]['name']} · #{3} {ml_open[2]['name']}", "Best for maxed Level 50 Legendaries, Primals & Megas.", "/pokemon-go/master-league-tier-list/", "Open Master League Tier List"),
        ("Great League (1,500 CP)", f"#{1} {gl_open[0]['name']} · #{2} {gl_open[1]['name']} · #{3} {gl_open[2]['name']}", "Most accessible PvP league; favors bulky low-Attack spreads.", "/pokemon-go/great-league-tier-list/", "Open Great League Tier List"),
        ("Ultra League (2,500 CP)", f"#{1} {ul_open[0]['name']} · #{2} {ul_open[1]['name']} · #{3} {ul_open[2]['name']}", "Mid-tier league dominated by Fairy/Steel and bulky XL picks.", "/pokemon-go/ultra-league-tier-list/", "Open Ultra League Tier List"),
    ]
    pvp_split_html = "".join(
        f'<tr><td><strong>{escape(lg)}</strong></td><td>{escape(top3)}</td><td>{escape(note)}</td>'
        f'<td><a href="{href}">{escape(lbl)} →</a></td></tr>'
        for lg, top3, note, href, lbl in pvp_split_rows
    )

    faqs = [
        (
            "What is the #1 strongest Pokémon in Pokémon GO overall?",
            f"For PvE Raids, {pve_overall[0]['name']} (Score {pve_overall[0]['score']:,}) and {pve_overall[1]['name']} ({pve_overall[1]['score']:,}) top overall raid output, while {pve_overall[2]['name']} leads Flying eDPS at {pve_by_type['Flying'][0]['edps']:.2f}. For PvP, {ml_open[0]['name']} leads Open Master League and Primal Kyogre leads Master League: Mega Edition.",
        ),
        (
            "Should I invest in Shadow Pokémon or Mega Pokémon first for Raids?",
            "Build one strong Mega or Primal per raid type first because a single Mega boosts every teammate's matching-type attacks and awards bonus catch candy. Fill the remaining five raid slots with Shadow attackers or top non-Mega Legendaries like Eternatus, Dawn Wings Necrozma, and Crowned Sword Zacian.",
        ),
        (
            "Why are PvE Raid rankings and PvP Tier Lists completely different?",
            "Raids reward raw damage per second (eDPS) with 15/15/15 Attack-heavy builds, whereas Great and Ultra League cap CP at 1,500 and 2,500, rewarding high Defense/HP stat products and fast-charging PvP moves.",
        ),
        (
            "What are the best non-Mega Raid Attackers to power up?",
            "Top non-Mega investments across multiple raid bosses include Eternatus (Dragon #1, 33.32 eDPS), Crowned Sword Zacian (Steel #1, 32.95 eDPS), White Kyurem (Ice #1, 30.77 eDPS), Dawn Wings Necrozma (Ghost #1, 29.14 eDPS), and Shadow Zekrom (Electric #1, 26.26 eDPS).",
        ),
    ]

    main_html = f'''<main class="wrap" id="main">
  <nav class="breadcrumbs" aria-label="Breadcrumb"></nav>
  <header class="article-head">
    <p class="eyebrow">Overall PvE &amp; PvP Tier List · December 2026</p>
    <h1>Pokémon GO Tier List: Best Raid Attackers &amp; PvP Meta</h1>
    <p class="byline">Megabonk.org · Updated 23 Dec 2026 · Daydream Destinations Season</p>
    <p class="lead">Pokémon GO uses two separate metas: <strong>PvE Raid Attackers</strong> (ranked by eDPS &amp; TDO across all {n_types} types) and <strong>GO Battle League PvP</strong> (split by CP cap). Start with the SS/S Raid grid below, filter all {n_type_entries} elemental attackers, or jump straight to your PvP league.</p>
  </header>

  <p class="meta-strip"><strong>Daydream Destinations · Community-Reported Rankings</strong> · PvE Raid rankings cover top {len(pve_overall)} overall attackers and all {n_types} elemental types ({n_type_entries} entries, Pokémon GO Hub eDPS/TDO snapshot 19 Dec 2026). PvP links use PvPoke simulations (23 Dec 2026).</p>

  {tier_grid_html}

  <nav class="toc" aria-label="On this page">
    <a href="#best-per-type">Best #1 Attacker per Type</a>
    <a href="#by-type">Interactive 18-Type Filter</a>
    <a href="#overall-raids">Overall Top {len(pve_overall)} Raid Table</a>
    <a href="#pvp-split">PvP League Tier Lists</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="best-per-type" class="section-block">
    <h2>Best #1 Raid Attacker for Every Type (All {n_types} Types)</h2>
    <p>Click any type name in the first column to open its full Top 10 interactive ranking table below, including Mega, Shadow, and non-Mega budget picks.</p>
    <div class="table-scroll"><table class="data-table">
      <thead><tr><th>Type</th><th>#1 Attacker</th><th>Best Moveset</th><th>eDPS</th><th>TDO</th><th>Best Non-Mega Option</th></tr></thead>
      <tbody>{"".join(best_by_type_rows)}</tbody>
    </table></div>
  </section>

  <section id="by-type" class="section-block">
    <h2>Interactive Raid Attackers by Type ({n_type_entries} Entries)</h2>
    <p>Filter by elemental type, switch to <strong>Non-Mega / Non-Shadow Budget</strong> to fill slots 2–6 of your raid party, or sort by <strong>TDO</strong> when you want fewer relobbies in short-man raids.</p>
    <div class="tool-panel" data-pve-tool>
      <div class="filter-bar">
        <label>Elemental type<select data-pve-type>{type_opts}</select></label>
        <label>Search Pokémon or move<input type="search" data-pve-search placeholder="e.g. Eternatus, Zacian, Rayquaza"></label>
        <label>Form / budget<select data-pve-form>
          <option value="">All forms</option>
          <option value="mega">Mega &amp; Primal only</option>
          <option value="shadow">Shadow only</option>
          <option value="budget">Non-Mega &amp; Non-Shadow</option>
        </select></label>
        <label>Sort by<select data-pve-sort>
          <option value="edps">eDPS (Highest first)</option>
          <option value="tdo">TDO (Highest first)</option>
        </select></label>
      </div>
      <div class="filter-status-row"><span data-pve-status aria-live="polite">Showing 10 raid attackers (Dragon-type).</span>
        <button type="button" class="btn-reset" data-pve-reset>Show all {n_type_entries}</button></div>
      <div class="table-scroll"><table class="data-table">
        <thead><tr><th>Tier</th><th>Type Rank</th><th>Pokémon</th><th>Fast Attack</th><th>Charged Attack</th><th>eDPS</th><th>DPS</th><th>TDO</th></tr></thead>
        <tbody data-pve-body>{"".join(all_pve_rows)}
        <tr class="empty-row" hidden><td colspan="8">No raid attackers matched your filters. Reset filters or switch to All 18 Types.</td></tr>
        </tbody>
      </table></div>
    </div>
  </section>

  <section id="overall-raids" class="section-block">
    <h2>Overall Top {len(pve_overall)} PvE Raid Attackers</h2>
    <p>Overall raid score weighs how often a Pokémon finishes #1 or Top 10 across Tier 5, Mega, and Super Mega raid bosses. Remember that you can only run one active Mega or Primal at a time, so pair your Mega lead with five Shadow or Legendary specialists.</p>
    <div class="table-scroll"><table class="data-table">
      <thead><tr><th>Tier</th><th>#</th><th>Pokémon</th><th>Raid Score</th><th>#1 Counter Matchups</th><th>Top 10 Raid Share</th></tr></thead>
      <tbody>{overall_rows_html}</tbody>
    </table></div>
  </section>

  <section id="pvp-split" class="section-block">
    <h2>PvP Tier Lists by GO Battle League Format</h2>
    <p>Looking for Trainer Battles instead of Raids? Open the dedicated league guide for full Open vs. Mega Edition rankings, Lead/Switch/Closer scores, and 3-Pokémon teams.</p>
    <div class="table-scroll"><table class="data-table">
      <thead><tr><th>League</th><th>Current Top 3 (Open)</th><th>Best For</th><th>Full Guide</th></tr></thead>
      <tbody>{pvp_split_html}</tbody>
    </table></div>
  </section>

  {faq_section(faqs)}
  <section class="related-guides"></section>
</main>'''

    html = shell(
        BASE + "tier-list/",
        "Pokémon GO Tier List: Best Raid Attackers & PvP Meta",
        "Complete Pokémon GO tier list for December 2026: SS/S Raid Attackers across all 18 types with eDPS/TDO filters, non-Mega alternatives, and links to Master, Great, and Ultra PvP.",
        main_html,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_great_league(data):
    gl = data["great_league"]
    open_rows = gl["open"]
    mega_rows = gl["mega"]
    fight_rows = gl["fighting"]

    faqs = [
        (
            "What is the best Pokémon in Pokémon GO Great League right now?",
            f"In Open Great League, {open_rows[0]['name']} ({open_rows[0]['score']:.1f}), {open_rows[1]['name']} ({open_rows[1]['score']:.1f}), and {open_rows[2]['name']} ({open_rows[2]['score']:.1f}) lead the rankings. In Great League: Mega Edition, {mega_rows[0]['name']} ({mega_rows[0]['score']:.1f}) holds #1 overall.",
        ),
        (
            "Why is Clefable suddenly top 10 in Great League?",
            "The December 1, 2026 Daydream Destinations move update gave Clefable Mystical Fire, letting it threaten Steel switch-ins while lowering enemy Attack and keeping Moonblast for Dragons and Dark types.",
        ),
        (
            "What are the best Pokémon for Fighting Cup: Great League Edition (Jan 5–12)?",
            f"Fighting Cup restricts entries to Fighting-type Pokémon at 1,500 CP or lower while banning Flying, Psychic, Ghost, and Mega Pokémon. Top PvPoke picks are {fight_rows[0]['name']} ({fight_rows[0]['score']:.1f}), {fight_rows[1]['name']} ({fight_rows[1]['score']:.1f}), {fight_rows[2]['name']} ({fight_rows[2]['score']:.1f}), {fight_rows[3]['name']}, and {fight_rows[4]['name']}.",
        ),
        (
            "Why does Mimikyu (Busted) have an asterisk in the table?",
            "Mimikyu debuted in Pokémon GO in 2026 and appears in Daydream Destinations GBL reward encounters. PvPoke models its Busted combat form separately in Open/Mega simulation data; double-check in-game eligibility and moves before investing Stardust.",
        ),
    ]

    goals_rows = [
        ("Best Open Great League Core", "Melmetal · Cramorant · Quagsire", "Melmetal (#1, 94.1) pairs fast Double Iron Bash pressure with Cramorant (#3) and Quagsire (#5) for balanced coverage.", "Needs Mystery Box Meltan farming for Melmetal."),
        ("Best Mega Edition Slot", "Mega Sableye", "Ranks #1 in Great League: Mega Edition (94.2) with rare Ghost/Dark bulk under 1,500 CP.", "Uses your single Mega slot and requires Mega Energy."),
        ("Best Dec 2026 Buffed Risers", "Clefable · Lopunny · Abomasnow", "Clefable gained Mystical Fire (#4 Mega / #7 Open); Lopunny (#9 Open) benefits from cheaper Triple Axel; Abomasnow gained Chilling Water.", "Clefable still wants a Water or Ground partner for Fire leads."),
        ("Best Fighting Cup Picks (Jan 5–12)", f"{fight_rows[0]['name']} · {fight_rows[1]['name']} · {fight_rows[2]['name']} · {fight_rows[4]['name']}", "Lead the 1,500 CP Fighting Cup meta where only Fighting types enter and Flying, Psychic, Ghost, and Mega Pokémon are banned.", "Shadow Machamp is glassy; pair it with a safe swap like Hisuian Decidueye or Throh."),
    ]
    goals_html = "".join(
        f'<tr><td><strong>{escape(g)}</strong></td><td>{escape(p)}</td><td>{escape(w)}</td><td>{escape(tr)}</td></tr>'
        for g, p, w, tr in goals_rows
    )

    modes = [
        {"key": "open", "label": "Open Great League", "rows": open_rows},
        {"key": "mega", "label": "Great League: Mega Edition", "rows": mega_rows},
        {"key": "fighting", "label": "Fighting Cup (Jan 5–12)", "rows": fight_rows},
    ]

    main_html = f'''<main class="wrap" id="main">
  <nav class="breadcrumbs" aria-label="Breadcrumb"></nav>
  <header class="article-head">
    <p class="eyebrow">GO Battle League · 1,500 CP Cap</p>
    <h1>Pokémon GO Great League Tier List (Open, Mega &amp; Fighting Cup)</h1>
    <p class="byline">Megabonk.org · Updated 30 Dec 2026 · Daydream Destinations Season</p>
    <p class="lead"><strong>Melmetal</strong> (#1 Open, 94.1), <strong>Cramorant</strong> (#3 Open), <strong>Quagsire</strong> (#4–5), and newly buffed <strong>Mystical Fire Clefable</strong> (#7 Open, #4 Mega) shape Great League in Daydream Destinations, with <strong>Mega Sableye</strong> leading Great League: Mega Edition (94.2, live Dec 29–Jan 5) and <strong>{escape(fight_rows[0]['name'])}</strong> (#1, {fight_rows[0]['score']:.1f}) leading Fighting Cup (Jan 5–12).</p>
  </header>

  <p class="meta-strip"><strong>Daydream Destinations · Community-Reported Rankings</strong> · Covers Open Great League ({len(open_rows)} Pokémon), active Great League: Mega Edition ({len(mega_rows)} Pokémon), and upcoming Fighting Cup ({len(fight_rows)} Pokémon, Fighting-only with Flying/Psychic/Ghost &amp; Mega banned) from PvPoke simulations (commit 6dff1dbd, 29 Dec 2026). Entries marked with * reflect PvPoke combat-form modeling.</p>

  {render_pvp_tier_grid(open_rows, "open")}

  <nav class="toc" aria-label="On this page">
    <a href="#rankings">Full Interactive Rankings</a>
    <a href="#goal-picks">Best Picks by Goal</a>
    <a href="#teams">Recommended 3-Pokémon Teams</a>
    <a href="#meta-shifts">Dec 2026 Great League Shifts</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="rankings" class="section-block">
    <h2>Interactive Great League Rankings (Open, Mega &amp; Fighting Cup)</h2>
    <p>Toggle between <strong>Open Great League</strong>, <strong>Great League: Mega Edition</strong> (live Dec 29–Jan 5 with 4× win Stardust), and <strong>Fighting Cup: Great League Edition</strong> (next up Jan 5–12). Use the Roster filter to isolate <strong>No XL Candy</strong> options for low-cost builds.</p>
    {render_pvp_tool(modes, include_roles=True)}
  </section>

  <section id="goal-picks" class="section-block">
    <h2>Best Great League Picks by Goal</h2>
    <div class="table-scroll"><table class="data-table">
      <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
      <tbody>{goals_html}</tbody>
    </table></div>
  </section>

  <section id="teams" class="section-block">
    <h2>Recommended Great League Teams</h2>
    <p>Choose the Open balanced core for standard sets, the Mega Sableye lineup during Mega Edition weeks (live Dec 29–Jan 12), or the Fighting Cup trio ready for January 5–12.</p>
    {render_teams(gl["teams"])}
  </section>

  <section id="meta-shifts" class="section-block prose">
    <h2>December 2026 Great League &amp; Fighting Cup Shifts</h2>
    <ul>
      <li><strong>Fighting Cup rotation (Jan 5–12):</strong> Following the end of Holiday Cup on December 29, Fighting Cup returns at 1,500 CP restricted to Fighting types with Flying, Psychic, Ghost, and Mega Pokémon banned. <strong>{escape(fight_rows[0]['name'])}</strong> (#1, {fight_rows[0]['score']:.1f}), <strong>{escape(fight_rows[1]['name'])}</strong> (#2, {fight_rows[1]['score']:.1f}), and <strong>{escape(fight_rows[2]['name'])}</strong> (#3, {fight_rows[2]['score']:.1f}) top the PvPoke meta alongside Aerial Ace switch <strong>{escape(fight_rows[4]['name'])}</strong> (#5).</li>
      <li><strong>Clefable gains Mystical Fire:</strong> Previously walled by Steel types, Clefable now punishes Melmetal, Corviknight, and Tinkaton while debuffing enemy Attack.</li>
      <li><strong>Triple Axel energy cut:</strong> Propels <strong>Lopunny</strong> (#9 Open Great League, Low Kick / Triple Axel + Thunder Punch) into serious meta viability alongside Starmie and Flamigo.</li>
      <li><strong>Chilling Water distribution:</strong> Abomasnow, Avalugg, and Palossand all gained Chilling Water on December 1, giving Ice and Ground cores consistent Attack-debuff shield pressure in Open and Mega Great League.</li>
      <li><strong>Mega Edition rotation:</strong> Great League: Mega Edition is live December 29–January 5 with 4× win Stardust and stays active January 5–12 alongside Fighting Cup.</li>
    </ul>
  </section>

  {faq_section(faqs)}
  <section class="related-guides"></section>
</main>'''

    html = shell(
        BASE + "great-league-tier-list/",
        "Pokémon GO Great League Tier List (Open, Mega & Fighting)",
        "Pokémon GO Great League tier list (1,500 CP): Open, Mega Edition & Fighting Cup rankings with Lead/Switch/Closer scores, No-XL filters & teams.",
        main_html,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_ultra_league(data):
    ul = data["ultra_league"]
    open_rows = ul["open"]
    mega_rows = ul["mega"]

    faqs = [
        (
            "What is the best Pokémon in Pokémon GO Ultra League right now?",
            f"{open_rows[0]['name']} ranks #1 in both Open Ultra League ({open_rows[0]['score']:.1f}) and Ultra League: Mega Edition ({mega_rows[0]['score']:.1f}), followed closely by {open_rows[1]['name']} and Mystical Fire {open_rows[2]['name']}.",
        ),
        (
            "Is Ultra League: Mega Edition active right now?",
            "Yes. Ultra League: Mega Edition is live December 29, 2026–January 5, 2027 (with 4x win Stardust), then rotates back January 12–19, January 26–February 2, February 9–16, and February 23–March 2.",
        ),
        (
            "Which Ultra League Pokémon do not need XL Candy?",
            "Strong No-XL Ultra League picks include Florges (#6 Open, 92.7), Virizion (#7, 92.3), Shadow and regular Feraligatr (#8 and #11), Alolan Muk (#10 Open, #4 Mega), Altered Giratina (#12), and Empoleon (#13).",
        ),
        (
            "Why did Alolan Muk jump to #4 in Ultra League: Mega Edition?",
            "The December 1, 2026 Daydream Destinations patch buffed Brutal Swing from 55 to 60 power, sharpening Alolan Muk's matchups against Ghost, Psychic, and Fairy/Steel switch-ins.",
        ),
    ]

    goals_rows = [
        ("Best Overall Anchors", "Tinkaton · Corviknight · Clefable", "Fairy/Steel and Flying/Steel typings dominate neutral 2,500 CP matchups; Clefable's Mystical Fire breaks opposing Steels.", "Tinkaton and Corviknight require Candy XL investment."),
        ("Best No-XL Budget Core", "Florges · Alolan Muk · Shadow Feraligatr · Empoleon", "All rank top 13 in Open Ultra League without Level 50 XL grinding.", "Slightly less raw bulk than maxed Zygarde Complete or Tinkaton."),
        ("Best Dec 2026 Buffed Picks", "Clefable (+Mystical Fire) · Alolan Muk (Brutal Swing 60)", "Clefable climbed to #2 Ultra Mega (93.7); Alolan Muk jumped to #4 Ultra Mega (93.1).", "Watch out for Ground closers like Zygarde Complete and Seismitoad."),
        ("Best Legendary Tank", "Complete Forme Zygarde · Virizion · Altered Giratina", "Zygarde (#4 Open, 93.2) absorbs huge damage; Virizion (#7) checks Water, Dark, and Steel.", "Zygarde Complete requires extensive Route Cell farming."),
    ]
    goals_html = "".join(
        f'<tr><td><strong>{escape(g)}</strong></td><td>{escape(p)}</td><td>{escape(w)}</td><td>{escape(tr)}</td></tr>'
        for g, p, w, tr in goals_rows
    )

    modes = [
        {"key": "open", "label": "Open Ultra League", "rows": open_rows},
        {"key": "mega", "label": "Ultra League: Mega Edition", "rows": mega_rows},
    ]

    main_html = f'''<main class="wrap" id="main">
  <nav class="breadcrumbs" aria-label="Breadcrumb"></nav>
  <header class="article-head">
    <p class="eyebrow">GO Battle League · 2,500 CP Cap</p>
    <h1>Pokémon GO Ultra League Tier List (Open &amp; Mega Edition)</h1>
    <p class="byline">Megabonk.org · Updated 30 Dec 2026 · Daydream Destinations Season</p>
    <p class="lead"><strong>Tinkaton</strong> (#1 Open 94.9, #1 Mega 95.6), <strong>Corviknight</strong> (#2 Open), and <strong>Mystical Fire Clefable</strong> (#3 Open, #2 Mega) lead the December 2026 Ultra League meta, while buffed <strong>Alolan Muk</strong> rises to #4 in Ultra League: Mega Edition.</p>
  </header>

  <p class="meta-strip"><strong>Daydream Destinations · Community-Reported Rankings</strong> · Covers Open Ultra League ({len(open_rows)} Pokémon) and active Ultra League: Mega Edition ({len(mega_rows)} Pokémon) using PvPoke simulations (verified 29 Dec 2026). Use the Roster filter below to hide XL Candy builds.</p>

  {render_pvp_tier_grid(open_rows, "open")}

  <nav class="toc" aria-label="On this page">
    <a href="#rankings">Full Interactive Rankings</a>
    <a href="#goal-picks">Best Picks by Goal</a>
    <a href="#teams">Recommended 3-Pokémon Teams</a>
    <a href="#xl-guide">XL vs. Budget Ultra League Guide</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="rankings" class="section-block">
    <h2>Interactive Ultra League Rankings (Open &amp; Mega Edition)</h2>
    <p>Ultra League: Mega Edition is live December 29–January 5 (4× win Stardust) and rotates in every two weeks through March 2, 2027. Switch formats below, sort by Lead/Switch/Closer score, or pick <strong>No XL Candy required</strong> to build a fast budget team.</p>
    {render_pvp_tool(modes, include_roles=True)}
  </section>

  <section id="goal-picks" class="section-block">
    <h2>Best Ultra League Picks by Goal</h2>
    <div class="table-scroll"><table class="data-table">
      <thead><tr><th>Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
      <tbody>{goals_html}</tbody>
    </table></div>
  </section>

  <section id="teams" class="section-block">
    <h2>Recommended Ultra League Teams</h2>
    <p>Pair Tinkaton with Water and Fire-coverage teammates to stop Ground and Steel answers, or run the No-XL budget trio built around Florges, Alolan Muk, and Empoleon.</p>
    {render_teams(ul["teams"])}
  </section>

  <section id="xl-guide" class="section-block prose">
    <h2>XL Candy vs. Budget Investing in Ultra League</h2>
    <p>Ultra League sits in the middle of GO Battle League's investment curve. Unlike Master League—where almost every top pick requires Level 50 Legendary XL Candy—Ultra League has a deep pool of top-15 performers that cap near Level 25–40:</p>
    <ul>
      <li><strong>Top Non-XL Staples:</strong> Florges (Fairy Wind / Chilling Water + Moonblast), Shadow or Regular Feraligatr (Shadow Claw / Hydro Cannon + Ice Beam), Alolan Muk (Poison Jab / Brutal Swing + Ice Punch), Empoleon (Metal Sound / Hydro Cannon + Drill Peck), and Virizion.</li>
      <li><strong>Worth the XL Grind:</strong> If you commit to one XL build for Daydream Destinations, prioritize <strong>Tinkaton</strong> (#1 in both Open and Mega Ultra) or <strong>Corviknight</strong> (#2 Open, #3 Mega) before niche spicy picks.</li>
      <li><strong>Mega Edition Note:</strong> Because Ultra League enforces the 2,500 CP ceiling, non-Mega powerhouses like Tinkaton, Clefable, Corviknight, and Alolan Muk still occupy the top four spots even when Megas are eligible—so you do not need to burn Mega Energy every set to climb.</li>
    </ul>
  </section>

  {faq_section(faqs)}
  <section class="related-guides"></section>
</main>'''

    html = shell(
        BASE + "ultra-league-tier-list/",
        "Pokémon GO Ultra League Tier List (Open & Mega Edition)",
        "Daydream Destinations Pokémon GO Ultra League tier list (2,500 CP): Tinkaton, Clefable, Corviknight & Alolan Muk rankings, Open vs. Mega Edition filters, No-XL options, and teams.",
        main_html,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_similar_games(similar):
    games = list(similar["active_games"])
    dead = list(similar["shutdown_games"])
    picks = list(similar["quick_picks"])
    split_rows = list(similar["scopely_split"])
    hubs = list(similar["site_pokemon_hubs"])
    by_slug = {g["slug"]: g for g in games}

    n_all = len(games)
    n_dead = len(dead)
    n_gps = sum(1 for g in games if "gps" in g["playstyle"])
    n_steps = sum(1 for g in games if "steps" in g["playstyle"])
    n_none = sum(1 for g in games if "none" in g["playstyle"])
    n_rpg = sum(1 for g in games if "rpg" in g["playstyle"] or "combat" in g["playstyle"])
    n_cozy = sum(1 for g in games if "cozy" in g["playstyle"] or "kids" in g["playstyle"])

    tabs = [
        ("all", f"All Active ({n_all})"),
        ("gps", f"Active GPS & AR ({n_gps})"),
        ("steps", f"Step Counter ({n_steps})"),
        ("none", f"No Walking / Offline ({n_none})"),
        ("rpg", f"RPG & Combat ({n_rpg})"),
        ("cozy", f"Cozy & Kids ({n_cozy})"),
    ]
    tabs_html = "".join(
        f'<button type="button" class="mode-tab{" is-active" if i == 0 else ""}" '
        f'data-sim-mode="{escape(k)}" aria-pressed="{"true" if i == 0 else "false"}">{escape(lbl)}</button>'
        for i, (k, lbl) in enumerate(tabs)
    )

    def plat_tokens(g):
        toks = set()
        for p in g["platforms"]:
            pl = p.lower()
            if pl == "ios":
                toks.add("ios")
            elif pl == "android":
                toks.add("android")
            elif "steam" in pl or "pc" in pl:
                toks.add("pc")
            elif "switch" in pl or "console" in pl:
                toks.add("console")
        return ",".join(sorted(toks))

    def fmt_count(cnt):
        if cnt is None:
            return ""
        if cnt >= 1000:
            return f"{cnt / 1000:.1f}K"
        return str(cnt)

    rows_html = []
    for g in games:
        tags = set(g["playstyle"])
        if "combat" in tags:
            tags.add("rpg")
        if "kids" in tags:
            tags.add("cozy")
        rating_val = "" if g.get("rating") is None else f'{g["rating"]:.2f}'
        reviews_val = "" if g.get("rating_count") is None else str(g["rating_count"])
        if g.get("rating") is not None:
            rating_cell = (
                f'<strong>{g["rating"]:.2f} ★</strong>'
                f'<div class="sim-note">{escape(fmt_count(g.get("rating_count")))} · {escape(g["rating_note"])}</div>'
            )
        else:
            rating_cell = f'<strong>—</strong><div class="sim-note">{escape(g["rating_note"])}</div>'

        st = g["status"]
        if st == "Active":
            st_badge = '<span class="tag tag-buff">Active</span>'
        elif st == "Beta":
            st_badge = '<span class="tag tag-mega">Beta</span>'
        else:
            st_badge = f'<span class="tag tag-rework">{escape(st)}</span>'

        rows_html.append(
            f'<tr id="game-{escape(g["slug"])}" data-slug="{escape(g["slug"])}" '
            f'data-order="{g["rank_order"]}" data-tags="{escape(",".join(sorted(tags)))}" '
            f'data-platforms="{escape(plat_tokens(g))}" data-rating="{rating_val}" '
            f'data-reviews="{reviews_val}" data-updated="{escape(g["last_updated"])}">'
            f'<td><div class="pkm-cell">{icon_img(g["icon"], 36, "sim-icon")}'
            f'<div class="sim-name-wrap"><span>{escape(g["name"])} {st_badge}</span>'
            f'<span class="sim-pub">{escape(g["publisher"])}</span></div></div></td>'
            f'<td><strong>{escape(g["movement_label"])}</strong><div class="sim-note">{escape(g["region_note"])}</div></td>'
            f'<td>{escape(g["platform_label"])}<div class="sim-note">{escape(g["price"])}</div></td>'
            f'<td>{rating_cell}</td>'
            f'<td>{escape(g["last_updated"])}</td>'
            f'<td><strong>{escape(g["best_for"])}</strong><div class="sim-note">{escape(g["vs_pogo"])}</div></td>'
            f'</tr>'
        )

    pick_cards = []
    for pk in picks:
        g = by_slug.get(pk["slug"])
        if not g:
            continue
        pick_cards.append(
            f'<article class="pick-card">'
            f'<div class="pick-head">{icon_img(g["icon"], 36, "sim-icon")}'
            f'<div><span class="pick-need">{escape(pk["need"])}</span>'
            f'<a href="#game-{escape(g["slug"])}">{escape(g["name"])}</a></div></div>'
            f'<p>{escape(pk["reason"])}</p></article>'
        )

    dead_rows = []
    for d in dead:
        rep_slug = d["try_instead_slug"]
        rep_html = (
            f'<a href="#game-{escape(rep_slug)}">{escape(d["try_instead_name"])}</a>'
            if rep_slug in by_slug else escape(d["try_instead_name"])
        )
        dead_rows.append(
            f'<tr><td><strong>{escape(d["name"])}</strong><div class="sim-note">{escape(d["publisher"])}</div></td>'
            f'<td><span class="tag tag-nerf">{escape(d["shutdown_date"])}</span></td>'
            f'<td>{escape(d["status_detail"])}</td>'
            f'<td>{rep_html}</td></tr>'
        )

    split_html = "".join(
        f'<tr><td><strong>{escape(r["title"])}</strong></td>'
        f'<td>{escape(r["owner_2026"])}</td>'
        f'<td><span class="tag {"tag-buff" if r["status"] == "Active" else "tag-nerf"}">{escape(r["status"])}</span></td>'
        f'<td>{escape(r["note"])}</td></tr>'
        for r in split_rows
    )

    hub_cards = "".join(
        f'<article class="hub-cross-card">'
        f'<span class="pick-need">{escape(h["tag"])}</span>'
        f'<a class="hub-cross-title" href="{escape(h["href"])}">{escape(h["name"])} →</a>'
        f'<p>{escape(h["desc"])}</p></article>'
        for h in hubs
    )

    faqs = [
        (
            "What is the closest active game to Pokémon GO in 2026?",
            f"Monster Hunter Now is the closest active GPS combat alternative (operated by Scopely Explore alongside Capcom), while Pikmin Bloom is the closest relaxed walking companion. All {n_all} games in our main database are currently active or in public testing, whereas {n_dead} older AR titles on outdated lists have shut down.",
        ),
        (
            "Are there fun games like Pokémon GO without walking or offline?",
            "Yes. Hero of Aethric gives you Orna's exact fantasy RPG depth on a classic overworld with zero GPS walking, while Coromon and Cassette Beasts offer full offline monster-taming campaigns on iOS, Android, PC (Steam), and consoles. For indoor treadmill steps without staring at a map, try Monster Walk, Walkr, or WalkScape.",
        ),
        (
            "What happened to Peridot, Pocket Mortys, and Harry Potter: Wizards Unite?",
            "All three mobile games have shut down. Niantic Spatial delisted Peridot on May 14, 2026 and closed its mobile servers on August 31, 2026; Adult Swim Games shut down Rick and Morty: Pocket Mortys on April 13, 2026; and Harry Potter: Wizards Unite closed on January 31, 2022.",
        ),
        (
            "What are games like Pokémon GO called?",
            "Games that use real-world GPS maps and cameras are called location-based games or geolocation AR games. Titles that convert background health-app step counts into RPG progress without an outdoor map are called pedometer RPGs or step-counter games.",
        ),
        (
            "Which game like Pokémon GO is best for rural players?",
            "Orna: The GPS RPG is the strongest outdoor option for rural areas because monsters, bosses, and player-built town shops do not rely solely on dense urban landmarks. Step-counter apps like Monster Walk, Walkr, Fantasy Hike, and WalkScape also work identically in rural neighborhoods or indoors.",
        ),
        (
            "Can you play Dragon Quest Walk or WalkScape right now?",
            "Dragon Quest Walk is active and regularly updated, but remains locked to Japanese app stores and Japan map spawns. WalkScape is in Closed Beta with an Android Early Access build on Google Play (December 2026) and iOS tester access; note that its developers plan a full progress wipe when transitioning to Open Beta.",
        ),
    ]

    pgo_ref = similar["pokemon_go_ref"]
    title = f"{n_all} Fun Games Like Pokémon GO (2026 Active List)"
    desc = (
        f"Compare {n_all} active games like Pokémon GO in December 2026 by GPS, step counter, "
        f"offline play, platform, and rating—plus {n_dead} shut-down apps to skip."
    )

    main_html = f'''<main class="wrap" id="main">
  <header class="article-head">
    <p class="eyebrow">Pokémon GO Alternatives · Active 2026 Directory</p>
    <h1>{n_all} Fun Games Like Pokémon GO (2026 Active Guide)</h1>
    <p class="byline">Megabonk.org · Updated {escape(similar["updated_display"])}</p>
    <p class="lead"><strong>Best picks right now:</strong> Pick <strong>Monster Hunter Now</strong> for GPS combat, <strong>Pikmin Bloom</strong> for cozy walks, <strong>Soundmap</strong> for music drops, <strong>Orna</strong> for GPS RPGs, or <strong>Coromon / Hero of Aethric</strong> without walking. Filter all <strong>{n_all} active alternatives</strong> and skip <strong>{n_dead} shut-down apps</strong>.</p>
  </header>

  <nav class="toc" aria-label="On this page">
    <a href="#active-database">All {n_all} Active Games</a>
    <a href="#quick-picks">Quick Picks by Playstyle</a>
    <a href="#shutdown-tracker">{n_dead} Shut-Down Apps</a>
    <a href="#scopely-niantic">Niantic vs. Scopely Split</a>
    <a href="#pokemon-hubs">More Pokémon Guides</a>
    <a href="#faq">FAQ</a>
  </nav>

  <section id="active-database" class="section-block">
    <h2>Active Games Like Pokémon GO ({n_all} Live Titles)</h2>
    <p class="meta-strip">Baseline reference: {ext(pgo_ref["official_url"], "Pokémon GO official site")} ({escape(pgo_ref["publisher"])}, {pgo_ref["rating"]:.2f}★ from {pgo_ref["rating_count"]:,} US App Store ratings, updated {escape(pgo_ref["last_updated"])}). Filter the {n_all} live alternatives by movement type, platform, or store rating below; WalkScape is currently in public testing via {ext("https://walkscape.app/", "WalkScape official site")}.</p>
    <div class="tool-panel" data-similar-tool>
      <div class="mode-tabs" role="group" aria-label="Playstyle filter">{tabs_html}</div>
      <div class="filter-bar">
        <label>Search game, genre, or studio<input type="search" data-sim-search placeholder="e.g. dinosaur, offline, rural, RPG, music"></label>
        <label>Platform<select data-sim-platform>
          <option value="">All platforms</option>
          <option value="ios">iOS (iPhone / iPad)</option>
          <option value="android">Android</option>
          <option value="pc">PC / Steam</option>
          <option value="console">Switch / Console</option>
        </select></label>
        <label>Sort by<select data-sim-sort>
          <option value="pick">Editors' Pick</option>
          <option value="rating">Highest App Store Rating</option>
          <option value="reviews">Most Store Ratings</option>
          <option value="updated">Most Recently Updated</option>
        </select></label>
      </div>
      <div class="filter-status-row">
        <span data-sim-status aria-live="polite">Showing {n_all} of {n_all} active games like Pokémon GO.</span>
        <button type="button" class="btn-reset" data-sim-reset>Reset filters</button>
      </div>
      <div class="table-scroll"><table class="data-table">
        <thead><tr>
          <th>Game &amp; Status</th>
          <th>Movement Style</th>
          <th>Platforms &amp; Price</th>
          <th>Store Rating</th>
          <th>Last Update</th>
          <th>Best For &amp; Difference vs. Pokémon GO</th>
        </tr></thead>
        <tbody data-sim-body>{"".join(rows_html)}
          <tr class="empty-row" hidden><td colspan="6">No active games matched your filters. Clear search or reset filters to view all {n_all} titles.</td></tr>
        </tbody>
      </table></div>
    </div>
  </section>

  <section id="quick-picks" class="section-block">
    <h2>Quick Picks by Playstyle</h2>
    <p>Jump straight to the single best active match for what you enjoy most—click any title to highlight its full specs in the table above.</p>
    <div class="pick-grid">{"".join(pick_cards)}</div>
  </section>

  <section id="shutdown-tracker" class="section-block">
    <h2>Shut-Down Games Like Pokémon GO to Skip ({n_dead} Titles)</h2>
    <p>Many older lists still recommend discontinued AR apps—including <strong>Peridot</strong> and <strong>Pocket Mortys</strong>, both of which shut down during 2026. Skip these {n_dead} titles and use the active replacements on the right.</p>
    <div class="table-scroll"><table class="data-table">
      <thead><tr>
        <th>Discontinued Game</th>
        <th>Shutdown / Status Date</th>
        <th>What Happened</th>
        <th>Active Replacement</th>
      </tr></thead>
      <tbody>{"".join(dead_rows)}</tbody>
    </table></div>
  </section>

  <section id="scopely-niantic" class="section-block">
    <h2>Niantic vs. Scopely Ownership Split (2025–2026)</h2>
    <p>If you search for “Niantic games like Pokémon GO,” note that Scopely completed its $3.5 billion acquisition of Niantic's core gaming portfolio on May 29, 2025. Here is who runs each title today:</p>
    <div class="table-scroll"><table class="data-table">
      <thead><tr>
        <th>Game</th>
        <th>Operator (Dec 2026)</th>
        <th>Status</th>
        <th>Details</th>
      </tr></thead>
      <tbody>{split_html}</tbody>
    </table></div>
  </section>

  <section id="pokemon-hubs" class="section-block">
    <h2>More Pokémon Guides on Megabonk.org</h2>
    <p>Staying inside Pokémon GO? Jump back to our <a href="{BASE}master-league-tier-list/">Master League Tier List</a> or <a href="{BASE}tier-list/">18-Type PvE Raid Attackers</a>. Looking for non-GPS Pokémon games and fan favorites covered on this site? Explore these active hubs:</p>
    <div class="hub-cross-grid">{hub_cards}</div>
  </section>

  {faq_section(faqs)}
</main>'''

    html = shell(
        BASE + "games-like-pokemon-go/",
        title,
        desc,
        main_html,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        fmt="database",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_trust_and_404(data, email, similar):
    meta = data["meta"]
    about_main = f'''<main class="wrap" id="main">
  <header class="article-head">
    <p class="eyebrow">Pokémon GO Section · Editorial Scope</p>
    <h1>About This Pokémon GO Guide</h1>
    <p class="byline">Megabonk.org · Updated 30 Dec 2026</p>
  </header>
  <article class="prose">
    <section class="section-block">
      <h2>Unofficial Fan Guide Identity</h2>
      <p>This Pokémon GO section on Megabonk.org is an independent, unofficial fan reference. It is not affiliated with, endorsed by, or sponsored by Scopely, The Pokémon Company, Nintendo, Creatures, or GAME FREAK. All Pokémon names, artwork, and game trademarks belong to their respective owners.</p>
    </section>
    <section class="section-block">
      <h2>How Rankings and Data Are Compiled</h2>
      <ul>
        <li><strong>GO Battle League PvP Rankings:</strong> Compiled from {escape(meta["pvp_data_source"])}, covering Open Master, Master Mega Edition, Master Premier, Open Great, Great Mega Edition, Fighting Cup, Open Ultra, and Ultra Mega Edition.</li>
        <li><strong>PvE Raid Attackers:</strong> Compiled from {escape(meta["pve_data_source"])} across all 18 elemental types (180 attacker rows) plus overall top 30 raid score rankings.</li>
        <li><strong>Season Rules &amp; Move Changes:</strong> Verified directly against the official {ext(meta["official_announcement"], "GO Battle League: Daydream Destinations announcement")} (GBL season window {escape(meta["gbl_season_dates"])}; overall Daydream Destinations Season runs {escape(meta["game_season_dates"])}).</li>
        <li><strong>Scope Boundary:</strong> Rankings represent simulated and database-modeled performance rather than live personal leaderboard win-rate testing. Team recommendations focus on type synergy, shield pressure, and accessible alternatives.</li>
      </ul>
    </section>
    <section class="section-block">
      <h2>What This Section Covers</h2>
      <p>The Pokémon GO section focuses on filterable tier lists, battle preparation tools, and live alternative directories: <a href="{BASE}master-league-tier-list/">Master League</a>, <a href="{BASE}tier-list/">Overall &amp; 18-Type Raid Attackers</a>, <a href="{BASE}great-league-tier-list/">Great League</a>, <a href="{BASE}ultra-league-tier-list/">Ultra League</a>, and our <a href="{BASE}games-like-pokemon-go/">{len(similar["active_games"])} Fun Games Like Pokémon GO</a> database. To report outdated movesets, shutdowns, or seasonal changes, use our <a href="{BASE}contact/">Contact page</a>.</p>
    </section>
  </article>
</main>'''

    contact_main = f'''<main class="wrap" id="main">
  <header class="article-head">
    <p class="eyebrow">Pokémon GO Section · Corrections</p>
    <h1>Contact &amp; Corrections for Pokémon GO Guides</h1>
    <p class="byline">Megabonk.org · Updated 19 Dec 2026</p>
  </header>
  <article class="prose">
    <section class="section-block">
      <h2>Editorial Email</h2>
      <p>Report moved GBL rotation dates, mid-season attack updates, moveset errors, or broken filters at <a href="mailto:{escape(email)}">{escape(email)}</a>.</p>
    </section>
    <section class="section-block">
      <h2>Helpful Details to Include</h2>
      <ul>
        <li>The exact Megabonk.org page URL and league or raid type affected.</li>
        <li>The Pokémon name, moveset change, or official announcement date showing the update.</li>
        <li>For Pokémon GO account, purchase, ban, or in-game bug support, contact official Pokémon GO Support directly rather than this fan site.</li>
      </ul>
    </section>
  </article>
</main>'''

    e404_main = f'''<main class="wrap" id="main">
  <header class="article-head">
    <p class="eyebrow">404 · Pokémon GO Section</p>
    <h1>Page Not Found</h1>
  </header>
  <article class="prose">
    <p>That Pokémon GO guide URL does not exist. Start from the <a href="{BASE}">Pokémon GO Tier Lists Hub</a>, open the <a href="{BASE}master-league-tier-list/">Master League Tier List</a>, or filter <a href="{BASE}tier-list/">all 18 PvE Raid Attacker types</a>.</p>
  </article>
</main>'''

    about_html = shell(
        BASE + "about/",
        "About This Pokémon GO Guide | Megabonk.org",
        "About Megabonk.org's unofficial Pokémon GO tier list section, PvPoke and Raid data sources, Daydream Destinations verification scope, and corrections.",
        about_main,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        trust=True,
    )
    contact_html = shell(
        BASE + "contact/",
        "Contact & Corrections — Pokémon GO Guides",
        "Contact Megabonk.org to report Pokémon GO move updates, GBL schedule changes, or tier list corrections.",
        contact_main,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
        trust=True,
    )
    e404_html = shell(
        BASE + "404",
        "Page Not Found | Pokémon GO Guide",
        "The requested Pokémon GO guide page could not be found.",
        e404_main,
        "/assets/pokemon-go/promo/hero-daydream-800.webp",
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
        '<h2 id="pokemon-go">Pokémon GO tier lists and local filters</h2>'
        '<p>Updated 23 December 2026. The Pokémon GO cross-mode rank lookup, GBL league filters, 18-type Raid attacker tables, and Games Like Pokémon GO filters run locally in your browser. '
        'They do not store personal data, transmit input, connect to Niantic/Scopely accounts, or access Pokémon GO game data. '
        'Ordinary Pokémon GO guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; '
        'section About, Contact, and 404 pages carry no advertising. External links to pokemongo.com or third-party game sites open external websites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="pokemon-go">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(s):
        new_s = pat.sub(block, s, count=1)
    else:
        marker = "</main>" if "</main>" in s else "</body>"
        new_s = s.replace(marker, block + "\n" + marker, 1)
    if new_s != s:
        # Preserve original EOL
        new_bytes = new_s.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
        f.write_bytes(new_bytes)


def sync_integrations_tools_script():
    """Keep config/integrations.json's pokemon-go-tools src synced with exact content hash."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash("assets/pokemon-go/tools.js")
    tools_src = f"/assets/pokemon-go/tools.js?v={tools_v}"
    tools_pages = [
        "pokemon-go/index.html",
        "pokemon-go/master-league-tier-list/index.html",
        "pokemon-go/tier-list/index.html",
        "pokemon-go/great-league-tier-list/index.html",
        "pokemon-go/ultra-league-tier-list/index.html",
        "pokemon-go/games-like-pokemon-go/index.html",
    ]
    entry = {
        "id": "pokemon-go-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-23 Pokémon GO /yanjiu local cross-mode lookup, GBL league filters, 18-type Raid attacker filters, and Games Like Pokémon GO filters; no network or storage.",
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
        if sv.get("id") == "pokemon-go-tools":
            if sv != entry:
                svcs[i] = entry
                changed = True
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
        changed = True
    cur_ref = str(cfg.get("change_reference", ""))
    if changed and (not cur_ref or cur_ref[:10] < "2026-12-23"):
        cfg["change_reference"] = "2026-12-23 Pokémon GO (/yanjiu): add /pokemon-go/games-like-pokemon-go/ to AdSense & local tools.js."
    new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    new_bytes = new_text.replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        cfg_path.write_bytes(new_bytes)


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / "pokemon-go").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_go.py (2026-12-19)."
                if qs else "No FAQPage schema applied on this page (2026-12-19)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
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
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'pokemon-go').rglob('*.html')) "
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
        f"{SITE}{BASE}master-league-tier-list/",
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}great-league-tier-list/",
        f"{SITE}{BASE}ultra-league-tier-list/",
        f"{SITE}{BASE}games-like-pokemon-go/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    existing = {line.strip() for line in pl_text.splitlines() if line.strip()}
    missing = [u for u in want_urls if u not in existing]
    if missing:
        prefix = b"" if raw_pl.endswith(pl_eol) else pl_eol
        add_bytes = prefix + pl_eol.join(u.encode("utf-8") for u in missing) + pl_eol
        pl.write_bytes(raw_pl + add_bytes)


def build():
    data = load_data()
    similar = load_similar_data()
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data, similar)
    ml_html, ml_qs = build_master_league(data)
    tl_html, tl_qs = build_overall_tier_list(data)
    gl_html, gl_qs = build_great_league(data)
    ul_html, ul_qs = build_ultra_league(data)
    sim_html, sim_qs = build_similar_games(similar)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, similar)

    outputs = [
        ("pokemon-go/index.html", home_html, home_qs),
        ("pokemon-go/master-league-tier-list/index.html", ml_html, ml_qs),
        ("pokemon-go/tier-list/index.html", tl_html, tl_qs),
        ("pokemon-go/great-league-tier-list/index.html", gl_html, gl_qs),
        ("pokemon-go/ultra-league-tier-list/index.html", ul_html, ul_qs),
        ("pokemon-go/games-like-pokemon-go/index.html", sim_html, sim_qs),
        ("pokemon-go/about/index.html", about_html, []),
        ("pokemon-go/contact/index.html", contact_html, []),
        ("pokemon-go/404.html", e404_html, []),
    ]
    import game_seo
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    seo_eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo_cfg = json.loads(raw_seo.decode("utf-8"))
    for rel, html, qs in outputs:
        cands = list(game_seo.candidates(html))
        seo_cfg["pages"][rel] = {
            "questions": [q for q in qs if q in cands],
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_go.py (2026-12-19)."
                if qs else "No FAQPage schema applied on this page (2026-12-19)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    seo_file.write_bytes((json.dumps(seo_cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", seo_eol).encode("utf-8"))
    game_seo.settings.cache_clear()

    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "pokemon-go", "--sync-dates"],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, "pokemon-go")
    f404 = ROOT / "pokemon-go/404.html"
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
    print(f"Built {len(outputs)} Pokémon GO pages and synced manifest/SEO/pages_list/integrations.")


def _check_similar_counts(sim_html, home_html, about_html, n_active, n_dead, label):
    meta_m = re.search(r'<meta name="description" content="([^"]+)"', sim_html)
    if not meta_m or f"Compare {n_active} active games" not in meta_m.group(1) or f"plus {n_dead} shut-down apps" not in meta_m.group(1):
        raise RuntimeError(f"[{label}] <meta description> count mismatch for active={n_active}, dead={n_dead}")
    lead_m = re.search(r'<p class="lead">(.*?)</p>', sim_html, re.S)
    if not lead_m or f"{n_active} active alternatives" not in lead_m.group(1) or f"{n_dead} shut-down apps" not in lead_m.group(1):
        raise RuntimeError(f"[{label}] .lead first-answer count mismatch for active={n_active}, dead={n_dead}")
    status_m = re.search(r'data-sim-status[^>]*>(.*?)</span>', sim_html, re.S)
    if not status_m or f"Showing {n_active} of {n_active} active games" not in status_m.group(1):
        raise RuntimeError(f"[{label}] filter status count mismatch for active={n_active}")
    tbody_m = re.search(r'<tbody data-sim-body>(.*?)</tbody>', sim_html, re.S)
    row_count = len(re.findall(r'<tr id="game-', tbody_m.group(1))) if tbody_m else 0
    if row_count != n_active:
        raise RuntimeError(f"[{label}] table row count {row_count} != active={n_active}")
    faq_m = re.search(r'<section id="faq".*?</section>', sim_html, re.S)
    if not faq_m or f"All {n_active} games" not in faq_m.group(0) or f"whereas {n_dead} older AR titles" not in faq_m.group(0):
        raise RuntimeError(f"[{label}] #faq count mismatch for active={n_active}, dead={n_dead}")
    if f"{n_active} Fun Games Like Pokémon GO" not in home_html or f"{n_dead} shut-down" not in home_html:
        raise RuntimeError(f"[{label}] hub home count mismatch for active={n_active}, dead={n_dead}")
    if f"{n_active} Fun Games Like Pokémon GO" not in about_html:
        raise RuntimeError(f"[{label}] about page count mismatch for active={n_active}")


def run_self_test():
    import copy
    data = load_data()
    similar = load_similar_data()
    email = load_contact_email()
    n_a = len(similar["active_games"])
    n_d = len(similar["shutdown_games"])

    # 1. Baseline section assertions
    sim_html, _ = build_similar_games(similar)
    home_html, _ = build_home(data, similar)
    about_html, _, _ = build_trust_and_404(data, email, similar)
    _check_similar_counts(sim_html, home_html, about_html, n_a, n_d, "baseline")

    # Verify all icon files exist on disk and 100% row icon coverage
    for g in similar["active_games"]:
        ic = ROOT / g["icon"].lstrip("/")
        if not ic.exists():
            raise RuntimeError(f"Missing similar game icon: {g['icon']}")

    # 2. Mutation test: remove 1 active game & 1 shutdown game in memory (00 §0.2 #5)
    mut = copy.deepcopy(similar)
    mut["active_games"].pop()
    mut["shutdown_games"].pop()
    mut_sim, _ = build_similar_games(mut)
    mut_home, _ = build_home(data, mut)
    mut_about, _, _ = build_trust_and_404(data, email, mut)
    _check_similar_counts(mut_sim, mut_home, mut_about, n_a - 1, n_d - 1, "mutated")
    if f"{n_a} Fun Games" in mut_sim or f"Showing {n_a} of {n_a}" in mut_sim:
        raise RuntimeError(f"[mutated] Stale hardcoded count {n_a} remained after popping 1 record")

    print(f"build_pokemon_go.py --self-test PASS (active={n_a}->{n_a-1}, shutdown={n_d}->{n_d-1}).")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        run_self_test()
    else:
        build()
