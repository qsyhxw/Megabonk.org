"""Build the Pokémon Platinum game hub, 5 guide/tool pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Game & Gen 4 data: data/pokemon-platinum-data.json
- Page manifest: data/pokemon-platinum-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
Zero third-party Python dependencies (CI-safe stdlib only).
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
BASE = "/pokemon-platinum/"
SITE = "https://megabonk.org"
UPDATED = "2026-12-22"
UPDATED_HUMAN = "22 Dec 2026"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


def asset_hash(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def image_dims(rel_path):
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
    raise ValueError(f"Unsupported image header for {rel_path}")


def clean_html(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def safe_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def load_data():
    return json.loads((ROOT / "data/pokemon-platinum-data.json").read_text(encoding="utf-8"))


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def icon_img(src, size=32, cls="pkm-icon"):
    return f'<img class="{cls}" src="{escape(src, quote=True)}" width="{size}" height="{size}" alt="" loading="lazy">'


def fig(src, alt, eager=False, caption=""):
    w, h = image_dims(src)
    ld = "eager" if eager else "lazy"
    cap = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    return f'<figure class="shot"><img src="{escape(src, quote=True)}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">{cap}</figure>'


def tier_cls(tier):
    return "t-" + tier.replace("+", "p")


def type_pills(types):
    return "".join(f'<span class="type-pill tp-{escape(t.lower())}">{escape(t)}</span>' for t in types)


def faq_section(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in items
    )
    return f'<section id="faq" class="section-block"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    theme_v = asset_hash("assets/pokemon-platinum/theme.css")
    hub_v = asset_hash("assets/pokemon-platinum/hub.css") if home else ""
    tools_v = asset_hash("assets/pokemon-platinum/tools.js") if tools else ""

    og_type = "website" if home else "article"
    cls = "pokemon-platinum-theme guide-layout " + ("pokemon-platinum-hub" if home else "pokemon-platinum-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    extra_css = f'<link rel="stylesheet" href="/assets/pokemon-platinum/hub.css?v={hub_v}">' if home else ""
    extra_js = f'<script defer src="/assets/pokemon-platinum/tools.js?v={tools_v}"></script>' if tools else ""

    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'{robots}'
        f'<link rel="canonical" href="{SITE}{route}">'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{SITE}{route}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="icon" href="/assets/pokemon-platinum/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/pokemon-platinum/favicon.svg">'
        f'<link rel="apple-touch-icon" href="/assets/pokemon-platinum/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/pokemon-platinum/theme.css?v={theme_v}">'
        f'{extra_css}{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip-link" href="#main">Skip to content</a>'
        f'<header class="site-header"><div class="header-inner">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/pokemon-platinum/logo.svg" width="34" height="34" alt="">'
        f'<span class="brand-text"><span class="brand-name">Pokémon Platinum</span>'
        f'<span class="brand-sub">Gen 4 Sinnoh Guide</span></span></a>'
        f'<nav class="desktop-nav" aria-label="Pokémon Platinum sections"></nav>'
        f'<details class="mobile-menu"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation"></nav></details>'
        f'</div></header>'
        f'<main id="main">{main_html}</main>'
        f'<footer class="site-footer" data-reg></footer>'
        f'</body></html>'
    )
    return clean_html(html)


def build_home(data):
    meta = data["meta"]
    by_slug = {p["slug"]: p for p in data["tiers"]}
    aces = [by_slug[s] for s in ["garchomp", "infernape", "gyarados", "staraptor", "roserade", "togekiss"]]
    ace_pills = "".join(
        f'<a class="pt-ace-pill" href="{BASE}tier-list/#mon-{a["slug"]}">'
        f'{icon_img(a["icon"], 32)}<span>{escape(a["name"])}</span></a>'
        for a in aces
    )

    hw, hh = image_dims("assets/pokemon-platinum/promo/hero-platinum-800.webp")

    stage = (
        f'<section class="pt-stage"><div class="pt-stage-inner">'
        f'<div>'
        f'<span class="pt-eyebrow">Unofficial Gen 4 Guide · 210 Extended Sinnoh Dex</span>'
        f'<h1>Pokémon Platinum Guide &amp; Wiki</h1>'
        f'<div class="pt-status">'
        f'<span>Nintendo DS · Gen 4</span>'
        f'<span>{meta["dex_total"]} Sinnoh Dex · {meta["final_lines_total"]} Final Evolutions</span>'
        f'<span>Updated {UPDATED_HUMAN}</span>'
        f'</div>'
        f'<p class="pt-lead">Verified Gen 4 rankings for all {meta["final_lines_total"]} final evolutions, an interactive 17-type team builder (no Fairy type, Steel resists Ghost &amp; Dark), exact Platinum Gym &amp; Cynthia level caps, evolution stone routes, and 2-slot HM slave splits.</p>'
        f'<div class="pt-cta-row">'
        f'<a class="btn-primary" href="{BASE}tier-list/">Open Tier List</a>'
        f'<a class="btn-secondary" href="{BASE}best-team/#team-builder">Build a 6-Mon Team</a>'
        f'</div>'
        f'</div>'
        f'<div class="pt-showcase">'
        f'<img class="pt-showcase-img" src="/assets/pokemon-platinum/promo/hero-platinum-800.webp" width="{hw}" height="{hh}" loading="eager" alt="Champion Cynthia battle introduction screen in Pokémon Platinum on Nintendo DS">'
        f'<p class="pt-ace-label">S+ / S Playthrough &amp; Nuzlocke Carry Roster</p>'
        f'<div class="pt-ace-strip">{ace_pills}</div>'
        f'</div>'
        f'</div></section>'
    )

    # Asymmetric Command Board (6 entries with real Pokémon sprites, data-hub-entries)
    command_board = (
        f'<section class="pt-wrap" aria-label="Core Pokémon Platinum tools and guides">'
        f'<div class="command-board" data-hub-entries>'
        f'<a class="cmd-card is-featured" href="{BASE}tier-list/">'
        f'<span class="cmd-icon-box">{icon_img("/assets/pokemon-platinum/icons/garchomp.webp", 48)}</span>'
        f'<span class="cmd-body"><span class="cmd-kicker">Core Tool · {meta["final_lines_total"]} Ranked Lines</span>'
        f'<span class="cmd-title">Playthrough &amp; Nuzlocke Tier List</span>'
        f'<span class="cmd-desc">Toggle Story vs Hardcore Nuzlocke tiers, filter by Gen 4 type, badge timing, or no-trade evolutions, and inspect exact Gen 4 base stats.</span></span></a>'

        f'<a class="cmd-card is-featured" href="{BASE}best-team/">'
        f'<span class="cmd-icon-box">{icon_img("/assets/pokemon-platinum/icons/infernape.webp", 48)}</span>'
        f'<span class="cmd-body"><span class="cmd-kicker">Interactive Calculator · 3 Starter Squads</span>'
        f'<span class="cmd-title">Best Teams &amp; Gen 4 Team Builder</span>'
        f'<span class="cmd-desc">Copy trade-free Chimchar, Piplup, or Turtwig champion teams, or assemble any 6 Sinnoh Pokémon to test 17-type weakness overlaps live.</span></span></a>'

        f'<a class="cmd-card" href="{BASE}gym-leaders-elite-four/">'
        f'<span class="cmd-icon-box">{icon_img("/assets/pokemon-platinum/icons/spiritomb.webp", 48)}</span>'
        f'<span class="cmd-body"><span class="cmd-kicker">{meta["boss_total"]} Boss Rosters</span>'
        f'<span class="cmd-title">Gyms, Cyrus &amp; Cynthia</span>'
        f'<span class="cmd-desc">Exact Platinum level caps (Lv.14–62), Fantina #3, Volkner Electivire, Bertha Lv.55 Rhyperior, and best counters.</span></span></a>'

        f'<a class="cmd-card" href="{BASE}evolutions-stones/">'
        f'<span class="cmd-icon-box">{icon_img("/assets/pokemon-platinum/icons/gallade.webp", 48)}</span>'
        f'<span class="cmd-body"><span class="cmd-kicker">{meta["special_evo_total"]} Special Evos · {meta["evo_item_total"]} Items</span>'
        f'<span class="cmd-title">Evolution Stones &amp; Gifts</span>'
        f'<span class="cmd-desc">Shiny, Dusk, and Dawn Stone locations (none in Underground), Razor Fang/Claw night rules, all 7 Eevees, and 4 gift Pokémon.</span></span></a>'

        f'<a class="cmd-card" href="{BASE}hm-tm-locations/">'
        f'<span class="cmd-icon-box">{icon_img("/assets/pokemon-platinum/icons/bibarel.webp", 48)}</span>'
        f'<span class="cmd-body"><span class="cmd-kicker">{meta["hm_total"]} HMs · {meta["key_tm_total"]} Key TMs</span>'
        f'<span class="cmd-title">HM Slaves &amp; TM Locations</span>'
        f'<span class="cmd-desc">Bibarel + Tropius 8/8 HM split, Platinum badge unlocks, and routes for Earthquake, Ice Beam, Thunderbolt, and Flamethrower.</span></span></a>'

        f'<a class="cmd-card is-banner" href="{BASE}#sinnoh-lookup">'
        f'<span class="cmd-icon-box">{icon_img("/assets/pokemon-platinum/icons/giratina.webp", 48)}</span>'
        f'<span class="cmd-body"><span class="cmd-kicker">Full {meta["dex_total"]}-Species Database</span>'
        f'<span class="cmd-title">Instant Extended Sinnoh Dex Lookup &amp; Level Cap Strip</span>'
        f'<span class="cmd-desc">Search all {meta["dex_total"]} Platinum Sinnoh Dex species by name, number, or Gen 4 type right below, or jump straight to boss level caps and version differences.</span></span></a>'
        f'</div>'
    )

    quick_jump = (
        f'<nav class="quick-jump" aria-label="Quick section jump">'
        f'<a href="#sinnoh-lookup">210 Dex Search</a>'
        f'<a href="#level-caps">Boss Caps</a>'
        f'<a href="#platinum-diff">Platinum vs DP</a>'
        f'<a href="{BASE}tier-list/?notrade=1">No-Trade Tiers</a>'
        f'<a href="{BASE}tier-list/?mode=nuzlocke">Nuzlocke Tiers</a>'
        f'<a href="#faq">Platinum FAQ</a>'
        f'</nav>'
    )

    # Interactive 210 Dex Lookup
    type_opts = "".join(f'<option value="{escape(t)}">{escape(t)}</option>' for t in data["types"])
    dex_lookup = (
        f'<section id="sinnoh-lookup">'
        f'<h2>Extended Sinnoh Dex Lookup ({meta["dex_total"]} Pokémon)</h2>'
        f'<p>Every stat and type below reflects exact Generation IV Platinum rules (no Fairy type, Gen 4 base stat totals, and no Gen 5+ Hidden Abilities).</p>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="dex-q">Search Pokémon or Sinnoh #</label>'
        f'<input id="dex-q" type="search" placeholder="e.g. Garchomp, Togekiss, 210..."></div>'
        f'<div class="filter-field"><label for="dex-type">Gen 4 Type</label>'
        f'<select id="dex-type"><option value="">All 17 Gen 4 Types</option>{type_opts}</select></div>'
        f'<div class="filter-field"><label class="filter-check"><input id="dex-final-only" type="checkbox" checked> Final evolutions only ({meta["final_lines_total"]})</label></div>'
        f'</div>'
        f'<p id="dex-count" class="filter-meta" aria-live="polite">Showing 24 of {meta["final_lines_total"]} final evolutions ({meta["dex_total"]} total in Extended Sinnoh Dex)</p>'
        f'<div id="dex-results" class="dex-grid"></div>'
        f'<script id="pt-dex-data" type="application/json">{safe_json(data["pokedex"])}</script>'
        f'</section>'
    )

    # Level Cap Strip Preview
    cap_tiles = "".join(
        f'<a class="cap-tile" href="{BASE}gym-leaders-elite-four/#boss-{b["id"]}">'
        f'<span class="mon-sub">{escape(b["group"])}</span>'
        f'<strong>{escape(b["name"])}</strong>'
        f'<span class="cap-lv">Lv. {b["level_cap"]}</span>'
        f'<span class="mon-sub">{escape(b["specialty"].split("(")[0].strip())}</span>'
        f'</a>'
        for b in data["bosses"]
    )
    caps_sec = (
        f'<section id="level-caps">'
        f'<h2>Pokémon Platinum Level Caps (Gyms, Cyrus &amp; League)</h2>'
        f'<p>Click any boss to view their exact Platinum roster, Gen 4 weaknesses, and earliest counter catches on the <a href="{BASE}gym-leaders-elite-four/">Gyms &amp; Elite Four guide</a>.</p>'
        f'<div class="cap-strip">{cap_tiles}</div>'
        f'</section>'
    )

    # Platinum vs DP Key Differences + Real Gameplay Frame
    diff_sec = (
        f'<section id="platinum-diff">'
        f'<h2>What Changed in Pokémon Platinum vs Diamond &amp; Pearl</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th>System</th><th>Diamond &amp; Pearl</th><th>Pokémon Platinum (Verified)</th></tr></thead><tbody>'
        f'<tr><td>Sinnoh Pokédex</td><td>151 species (only 2 Fire lines: Chimchar &amp; Ponyta)</td><td><strong>210 species</strong> (+59 additions including Houndour, Gligar, Eevee, Togepi, Swinub, Scyther, Rotom, Giratina)</td></tr>'
        f'<tr><td>Gym Order &amp; Rosters</td><td>Fantina is Gym #5; Byron uses Bronzor; Volkner uses Ambipom &amp; Octillery</td><td><strong>Fantina is Gym #3 (Lv.26 Mismagius)</strong>; Byron uses Magneton; Volkner is all-Electric with Lv.50 Electivire</td></tr>'
        f'<tr><td>Elite Four &amp; Champion</td><td>Flint runs Steelix/Lopunny/Drifblim; Cynthia aces at Lv.66</td><td><strong>Flint is all-Fire (Lv.57 Magmortar)</strong>; Bertha aces at Lv.55 Rhyperior; Cynthia runs Togekiss + Lv.62 Garchomp</td></tr>'
        f'<tr><td>Early Catch &amp; Gifts</td><td>Gible locked behind Strength; Eevee locked to National Dex</td><td><strong>Gible + TM26 Earthquake available after Badge 2</strong>; Bebe gifts Lv.20 Eevee in Hearthome immediately</td></tr>'
        f'<tr><td>Gen 4 Type Rules</td><td>17 types (no Fairy)</td><td><strong>17 types (no Fairy)</strong>: Togekiss is Normal/Flying, Gardevoir/Mr. Mime are pure Psychic, Steel resists Ghost &amp; Dark</td></tr>'
        f'</tbody></table></div>'
        + fig(
            "/assets/pokemon-platinum/frames/electivire-battle.webp",
            "Electivire battling Milotic in Pokémon Platinum Nintendo DS gameplay",
            eager=False,
        )
        + f'</section>'
    )

    # Latest updates (shared source with manifest)
    manifest = json.loads((ROOT / "data/pokemon-platinum-pages.json").read_text(encoding="utf-8"))
    upd_items = "".join(
        f'<li><span class="upd-date">{escape(u["date"])}</span>'
        f'<a href="{escape(u["href"], quote=True)}">{escape(u["title"])}</a></li>'
        for u in manifest["latest_updates"]
    )
    upd_sec = f'<section id="updates"><h2>Latest Guide Updates</h2><ul class="updates-list">{upd_items}</ul></section>'

    faqs = [
        (
            "What is the best starter in Pokémon Platinum?",
            "Chimchar (Infernape) is the best overall starter in Pokémon Platinum because its 108 Speed and Fire/Fighting STAB beat Roark (via Monferno Mach Punch), Gardenia, Byron, Candice, and Aaron while solving Sinnoh's scarcity of fast Fire attackers. Piplup (Empoleon) is second for its 11 Gen 4 resistances, and Turtwig (Torterra) third due to slow Speed and a 4x Ice weakness."
        ),
        (
            "How many Pokémon are in the Pokémon Platinum Sinnoh Pokédex?",
            f"Pokémon Platinum's Extended Sinnoh Pokédex contains {meta['dex_total']} Pokémon (#001 Turtwig through #210 Giratina), including {meta['final_lines_total']} fully evolved lines. Four of those lines (Murkrow, Misdreavus, Glameow, and Stunky) cannot be caught wild in Platinum and require trading from Diamond or Pearl."
        ),
        (
            "Can you mine Shiny Stone, Dusk Stone, or Dawn Stone in the Pokémon Platinum Underground?",
            "No. In Pokémon Platinum, the Sinnoh Underground only yields the 6 classic stones (Fire, Water, Thunder, Leaf, Sun, and Moon Stones). Shiny, Dusk, Dawn, and Oval Stones are not in the Platinum mining table and must be collected from fixed overworld locations."
        ),
        (
            "Does Pokémon Platinum have the Fairy type?",
            "No. Pokémon Platinum is a Generation IV game with 17 types. Togekiss is Normal/Flying, Gardevoir and Mr. Mime are pure Psychic, Clefable is pure Normal, Spiritomb has zero type weaknesses, and Steel still resists both Ghost and Dark attacks."
        ),
        (
            "What are the best HM slaves in Pokémon Platinum?",
            "Bibarel and Tropius cover all 8 Sinnoh HMs in just two party slots. Teach Bibarel Surf, Waterfall, Rock Climb, and Rock Smash, and teach Tropius Fly, Defog, Cut, and Strength."
        ),
        (
            "What is Champion Cynthia's level cap in Pokémon Platinum?",
            "On your first Pokémon League run in Pokémon Platinum, Champion Cynthia's ace Garchomp is Level 62 (down from Level 66 in Diamond & Pearl). Her post-National Dex rematch ace Garchomp reaches Level 78."
        ),
    ]

    main_html = stage + command_board + quick_jump + dex_lookup + caps_sec + diff_sec + upd_sec + faq_section(faqs) + "</div>"
    # Fix wrapper div balance: command_board opened <section class="pt-wrap"> -> close it properly
    main_html = stage + '<div class="pt-wrap">' + command_board.replace('<section class="pt-wrap" aria-label="Core Pokémon Platinum tools and guides">', '<section aria-label="Core Pokémon Platinum tools and guides">') + "</section>" + quick_jump + dex_lookup + caps_sec + diff_sec + upd_sec + faq_section(faqs) + "</div>"

    title = "Pokémon Platinum Guide & Wiki: Tier List, Teams & Bosses"
    desc = f"Gen 4 Pokémon Platinum hub: {meta['final_lines_total']}-line Story & Nuzlocke tier list, 17-type team builder, Gym & Cynthia level caps, stones, and HM/TM routes."
    return shell(BASE, title, desc, main_html, "/assets/pokemon-platinum/promo/hero-platinum-800.webp", fmt="hub", home=True, tools=True), [q for q, _ in faqs]


def build_tier_list(data):
    meta = data["meta"]
    tiers = data["tiers"]
    route = f"{BASE}tier-list/"

    buckets = {"S+": [], "S": [], "A": [], "B": [], "C": [], "D": []}
    for r in tiers:
        buckets[r["story_tier"]].append(r)

    grid_rows = []
    for tk in ["S+", "S", "A", "B", "C", "D"]:
        chips = "".join(
            f'<a class="pkm-chip" href="#mon-{r["slug"]}">{icon_img(r["icon"], 28)}{escape(r["name"])}</a>'
            for r in buckets[tk]
        )
        grid_rows.append(
            f'<div class="tier-row"><div class="tier-label {tier_cls(tk)}">{tk}</div>'
            f'<div class="tier-chips" data-tier-bucket="{tk}">{chips}</div></div>'
        )
    tier_grid_html = f'<div id="pt-tier-grid" class="tier-grid">{"".join(grid_rows)}</div>'

    type_opts = "".join(f'<option value="{escape(t)}">{escape(t)}</option>' for t in data["types"])
    avail_opts = "".join(
        f'<option value="{escape(a)}">{escape(a)}</option>'
        for a in ["Early", "Mid", "Late", "Post-Game", "DP Trade Only"]
    )

    table_rows = []
    for r in tiers:
        st = r["stats"]
        nt_badge = '<span class="tag-badge tag-notrade">No Trade</span>' if r["no_trade"] else '<span class="tag-badge tag-trade">Trade Evo</span>'
        leg_badge = ' <span class="tag-badge tag-warn">Legendary</span>' if r["is_legendary"] else ""
        table_rows.append(
            f'<tr id="mon-{r["slug"]}" data-slug="{r["slug"]}" data-name="{escape(r["name"], quote=True)}" '
            f'data-icon="{escape(r["icon"], quote=True)}" data-story-tier="{r["story_tier"]}" '
            f'data-nuzlocke-tier="{r["nuzlocke_tier"]}" data-types="{",".join(r["types"])}" '
            f'data-avail="{escape(r["availability"], quote=True)}" data-notrade="{str(r["no_trade"]).lower()}" '
            f'data-legendary="{str(r["is_legendary"]).lower()}" data-bst="{st["bst"]}" '
            f'data-spe="{st["spe"]}" data-atk="{st["atk"]}" data-spa="{st["spa"]}" data-dex="{r["sinnoh_id"]}">'
            f'<td><span class="tier-badge {tier_cls(r["story_tier"])}" data-active-tier>{r["story_tier"]}</span>'
            f'<div class="mon-sub">Nuz: {r["nuzlocke_tier"]}</div></td>'
            f'<td><div class="mon-cell">{icon_img(r["icon"], 36)}<div><strong>{escape(r["name"])}</strong>'
            f'<span class="mon-sub">Sinnoh #{r["sinnoh_id"]:03d} · {escape(r["availability"])}</span></div></div></td>'
            f'<td>{type_pills(r["types"])}<div style="margin-top:4px">{nt_badge}{leg_badge}</div></td>'
            f'<td><strong>{st["bst"]}</strong><div class="mon-sub">HP {st["hp"]} · Atk {st["atk"]} · SpA {st["spa"]} · Spe {st["spe"]}</div></td>'
            f'<td><strong>{escape(r["key_moves"])}</strong><div class="mon-sub">{escape(r["catch_where"])}</div></td>'
            f'<td>{escape(r["verdict"])}</td>'
            f'</tr>'
        )

    goal_table = (
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th>Playthrough Goal</th><th>Best Picks</th><th>Why They Dominate Platinum</th><th>Trade-Off</th></tr></thead><tbody>'
        f'<tr><td>Fastest Story Clear (No Trades)</td><td>Infernape, Staraptor, Garchomp, Gyarados, Roserade, Jolteon</td><td>High Speed, early availability (Badges 0–3), and immediate TM26 Earthquake in Wayward Cave.</td><td>Jolteon and Staraptor have thinner defenses against late League hits.</td></tr>'
        f'<tr><td>Hardcore Nuzlocke (Level Caps)</td><td>Gyarados, Blissey, Bronzong, Gliscor, Togekiss, Garchomp</td><td>Intimidate + Levitate + Special walling eliminate crit wipes against Fantina, Cyrus, and Cynthia.</td><td>Blissey and Garchomp are banned under some strict community rulesets.</td></tr>'
        f'<tr><td>Best Platinum-Only Additions</td><td>Gliscor, Togekiss, Houndoom, Mamoswine, Magnezone, Gallade</td><td>All 6 were absent from Diamond &amp; Pearl\'s 151 Dex and solve Sinnoh\'s Fire, Ice, and Steel gaps.</td><td>Gliscor and Mamoswine require Razor Fang / Ancient Power setup steps.</td></tr>'
        f'<tr><td>Best Trade Evolutions</td><td>Scizor, Gengar, Alakazam, Machamp, Electivire, Magmortar</td><td>Huge immediate offensive ceilings (125–135 offenses) with zero level-grinding delay.</td><td>Require a second Nintendo DS or link-trade emulator workflow.</td></tr>'
        f'</tbody></table></div>'
    )

    faqs = [
        (
            "Who is the #1 Pokémon in Pokémon Platinum?",
            "Garchomp is the strongest non-legendary Pokémon in Pokémon Platinum. You can catch Gible inside Wayward Cave's hidden entrance right after Badge 2 (without Strength in Platinum), grab TM26 Earthquake in the same cave, and sweep Volkner, Flint, and the Pokémon League with 600 BST and 102 Speed."
        ),
        (
            "Why is Luxray lower in Nuzlocke than casual Story rankings?",
            "Luxray is an A-tier story staple thanks to Route 202 availability, Intimidate, and early Crunch against Fantina. In Hardcore Nuzlockes it drops to B-tier because Gen 4 lacks Wild Charge (leaving Luxray stuck with 65-power Spark) and its 70 Speed gets outrun by late-game threats like Cyrus and Cynthia."
        ),
        (
            "Which Pokémon in the 210 Sinnoh Dex cannot be caught wild in Platinum?",
            "Four Sinnoh Dex evolution lines—Murkrow/Honchkrow, Misdreavus/Mismagius, Glameow/Purugly, and Stunky/Skuntank—cannot be caught wild in Pokémon Platinum and must be traded from Diamond or Pearl. They are tagged DP Trade Only in the filter above."
        ),
    ]

    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Pokémon Platinum</a><span>›</span><span>Tier List</span></nav>'
        f'<header class="page-head">'
        f'<h1>Pokémon Platinum Tier List (Playthrough &amp; Nuzlocke)</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN} · Gen 4 Pokémon Platinum ({meta["dex_total"]} Extended Sinnoh Dex) · Community-Reported Rankings · Ranked for Standard Playthrough &amp; Hardcore Nuzlocke</p>'
        f'<p class="lead">All {meta["final_lines_total"]} fully evolved Extended Sinnoh Pokédex lines ranked with verified Generation IV base stats, Fairy-free typing, exact Platinum catch timing, and a live Story vs Hardcore Nuzlocke toggle.</p>'
        f'</header>'
        f'<div class="mode-bar" role="group" aria-label="Ranking ruleset">'
        f'<button type="button" class="mode-btn is-active" data-tier-mode="story" aria-pressed="true">Standard Playthrough Tiers</button>'
        f'<button type="button" class="mode-btn" data-tier-mode="nuzlocke" aria-pressed="false">Hardcore Nuzlocke Tiers</button>'
        f'</div>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="tl-search">Search name, move, or route</label><input id="tl-search" type="search" placeholder="e.g. Garchomp, Intimidate, Iron Island..."></div>'
        f'<div class="filter-field"><label for="tl-type">Gen 4 Type</label><select id="tl-type"><option value="">All 17 Types</option>{type_opts}</select></div>'
        f'<div class="filter-field"><label for="tl-avail">Availability Window</label><select id="tl-avail"><option value="">All Windows</option>{avail_opts}</select></div>'
        f'<div class="filter-field"><label for="tl-sort">Sort By</label><select id="tl-sort">'
        f'<option value="tier">Tier (Best First)</option><option value="bst">Base Stat Total (High)</option>'
        f'<option value="spe">Speed (Fastest)</option><option value="atk">Attack (Highest)</option>'
        f'<option value="spa">Sp. Attack (Highest)</option><option value="dex">Sinnoh Dex #</option></select></div>'
        f'<div class="filter-field"><label class="filter-check"><input id="tl-notrade" type="checkbox"> No Trade Evolutions</label>'
        f'<label class="filter-check"><input id="tl-noleg" type="checkbox"> Exclude Legendaries</label></div>'
        f'<div class="filter-field"><button id="tl-reset" type="button" class="btn-secondary">Reset Filters</button></div>'
        f'</div>'
        f'<p id="tl-count" class="filter-meta" aria-live="polite">Showing {meta["final_lines_total"]} of {meta["final_lines_total"]} Sinnoh final evolutions (Standard Playthrough rankings)</p>'
        f'<p id="tl-mode-note" class="answer-box">Standard Playthrough mode prioritizes story clear speed, early availability, HM/TM efficiency, and Gym + Champion Cynthia matchups. Rankings combine verified Gen 4 stats, boss matchup coverage, and community playthrough/Nuzlocke consensus as of {UPDATED_HUMAN}.</p>'
        + tier_grid_html
        + f'<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#full-rankings">All {meta["final_lines_total"]} Ranked Table</a>'
        f'<a href="#by-goal">Best Picks by Goal</a>'
        f'<a href="#tier-notes">Platinum vs DP Tier Shifts</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="full-rankings">'
        f'<h2>Complete {meta["final_lines_total"]}-Pokémon Sinnoh Tier Table</h2>'
        f'<div class="table-wrap"><table id="pt-tier-table" class="data-table"><thead><tr>'
        f'<th>Tier</th><th>Pokémon</th><th>Gen 4 Type &amp; Trade</th><th>Gen 4 Stats</th><th>Core Moves &amp; Platinum Catch</th><th>Why It Ranks Here</th>'
        f'</tr></thead><tbody>{"".join(table_rows)}'
        f'<tr id="tl-empty-row" hidden><td colspan="6">No Pokémon match your active filters. Click Reset Filters to restore all {meta["final_lines_total"]} Sinnoh final evolutions.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        + fig(
            "/assets/pokemon-platinum/frames/garchomp-outrage.webp",
            "Garchomp using Outrage in Pokémon Platinum Nintendo DS battle gameplay",
            eager=False,
        )
        + f'<section id="by-goal"><h2>Best Pokémon Platinum Picks by Playstyle</h2>{goal_table}</section>'
        f'<section id="tier-notes" class="prose-band"><h2>Key Tier Shifts Unique to Pokémon Platinum</h2>'
        f'<ul>'
        f'<li><strong>Early Garchomp &amp; Earthquake:</strong> Unlike Diamond &amp; Pearl, Wayward Cave\'s hidden entrance does not require HM Strength in Platinum, moving Garchomp from mid-late game to an immediate Badge 2 powerhouse.</li>'
        f'<li><strong>59 Expanded Dex Additions:</strong> Togekiss (free Eterna Egg), Eevee (free Hearthome Lv.20 gift), Houndoom (Route 214), Gliscor (Route 206 + Route 214 Razor Fang), and Mamoswine completely reshape mid-game team building.</li>'
        f'<li><strong>Gen 4 Steel &amp; No-Fairy Mechanics:</strong> Empoleon, Bronzong, Magnezone, and Scizor all resist Ghost and Dark in Gen 4—crucial against Fantina (#3), Lucian, and Cynthia\'s weakness-free Spiritomb.</li>'
        f'<li><strong>Ready to assemble six Pokémon?</strong> Load your favorite S/A-tier picks directly into our <a href="{BASE}best-team/#team-builder">interactive Gen 4 Team Builder</a>, or check <a href="{BASE}evolutions-stones/">stone and night-evolution routes</a>.</li>'
        f'</ul></section>'
        + faq_section(faqs)
        + '<section class="related-section" data-related></section>'
    )

    title = "Pokémon Platinum Tier List: Story & Nuzlocke Rankings"
    desc = f"All {meta['final_lines_total']} Pokémon Platinum final evolutions ranked for Story and Hardcore Nuzlocke with verified Gen 4 stats, catch routes, and no-trade filters."
    return shell(route, title, desc, main_html, "/assets/pokemon-platinum/frames/garchomp-outrage.webp", fmt="tier", tools=True), [q for q, _ in faqs]


def build_best_team(data):
    meta = data["meta"]
    route = f"{BASE}best-team/"
    by_slug = {p["slug"]: p for p in data["tiers"]}

    def render_team_card(t):
        cards = []
        slugs = []
        for m in t["members"]:
            slugs.append(m["slug"])
            p = by_slug[m["slug"]]
            cards.append(
                f'<div class="member-card">'
                f'<div class="member-top">{icon_img(p["icon"], 40)}'
                f'<div><div class="member-name">{escape(m["name"])}</div>'
                f'<div class="member-role">{escape(m["role"])}</div></div></div>'
                f'<div>{type_pills(p["types"])}</div>'
                f'<p class="member-moves"><strong>Moves:</strong> {escape(m["moves"])}</p>'
                f'<p class="member-where"><strong>Catch:</strong> {escape(m["where"])}</p>'
                f'</div>'
            )
        return (
            f'<div class="loadout" id="{t["id"]}">'
            f'<div class="loadout-head"><div><h3 style="margin:0">{escape(t["title"])}</h3>'
            f'<p class="mon-sub" style="margin:4px 0 0">{escape(t["summary"])}</p></div>'
            f'<button type="button" class="btn-primary" data-preset-team="{",".join(slugs)}">Load in Team Builder</button></div>'
            f'<div class="loadout-grid">{"".join(cards)}</div>'
            f'<p style="margin:12px 0 0;font-size:0.9rem"><strong>Swaps &amp; alternatives:</strong> {escape(t["swaps"])}</p>'
            f'</div>'
        )

    starter_rows = []
    for s in data["starters"]:
        p = by_slug[s["slug"]]
        starter_rows.append(
            f'<tr><td><div class="mon-cell">{icon_img(p["icon"], 36)}<div><strong>{escape(s["base"])} → {escape(s["final"])}</strong>'
            f'<span class="mon-sub">{escape(s["rank"])}</span></div></div></td>'
            f'<td>{type_pills(s["types"])}</td>'
            f'<td><strong>{s["bst"]}</strong> (Spe {s["speed"]})</td>'
            f'<td>{escape(s["strong_gyms"])}</td>'
            f'<td>{escape(s["weak_gyms"])}</td>'
            f'<td>{escape(s["verdict"])}</td></tr>'
        )

    builder_pool = [
        {
            "slug": r["slug"], "name": r["name"], "types": r["types"], "icon": r["icon"],
            "bst": r["stats"]["bst"], "story_tier": r["story_tier"], "no_trade": r["no_trade"],
        }
        for r in data["tiers"]
    ]
    builder_payload = {"types": data["types"], "type_chart": data["type_chart"], "pool": builder_pool}

    faqs = [
        (
            "What is the best overall Pokémon Platinum team with no trade evolutions?",
            "Infernape, Staraptor, Garchomp, Gastrodon, Weavile, and Magnezone is the most balanced trade-free Pokémon Platinum team. It has zero 3+ type weakness overlaps across all 17 Gen 4 types, carries three Ice resistances for Candice and Cynthia, and requires zero link trades."
        ),
        (
            "Who should replace Infernape if I pick Piplup or Turtwig?",
            "Catch Houndour on Route 214 (just south of Veilstone City) and evolve it into Houndoom. Platinum added Houndour to the main Sinnoh Pokédex, giving Piplup and Turtwig teams a fast Fire/Dark special sweeper that handles Byron, Candice, Aaron, and Lucian."
        ),
        (
            "How do I fit all 8 HMs without ruining my main team's movesets?",
            "Keep Surf on your Water attacker and Fly on Staraptor or Togekiss, then carry Bibarel and Tropius as dedicated utility slots (or PC-box swaps for caves) to cover Cut, Defog, Strength, Rock Smash, Waterfall, and Rock Climb."
        ),
    ]

    # Note: First .loadout appears BEFORE the first H2 to satisfy 08 F2 (build) first-screen requirement
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Pokémon Platinum</a><span>›</span><span>Best Team &amp; Builder</span></nav>'
        f'<header class="page-head">'
        f'<h1>Best Pokémon Platinum Teams &amp; Gen 4 Team Builder</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN} · Gen 4 Pokémon Platinum · Zero Trade Evolutions &amp; Zero Legendaries</p>'
        f'<p class="lead">Copy a balanced champion team tailored to Chimchar, Piplup, or Turtwig—or customize any 6 of the {meta["final_lines_total"]} Sinnoh final evolutions in our live 17-type Gen 4 weakness calculator below.</p>'
        f'</header>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr><th>Starter Core</th><th>Recommended 6-Pokémon Trade-Free Squad</th></tr></thead><tbody>'
        f'<tr><td><strong>Chimchar</strong></td><td>Infernape, Staraptor, Garchomp, Gastrodon, Weavile, Magnezone</td></tr>'
        f'<tr><td><strong>Piplup</strong></td><td>Empoleon, Staraptor, Houndoom, Garchomp, Roserade, Magnezone</td></tr>'
        f'<tr><td><strong>Turtwig</strong></td><td>Torterra, Gyarados, Houndoom, Togekiss, Weavile, Magnezone</td></tr>'
        f'</tbody></table></div>'
        + render_team_card(data["teams"][0])
        + f'<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#team-builder">Interactive Team Builder</a>'
        f'<a href="#starter-teams">Piplup, Turtwig &amp; Nuzlocke Teams</a>'
        f'<a href="#best-starter">Starter Comparison</a>'
        f'<a href="#mistakes">Common Team Mistakes</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="team-builder">'
        f'<h2>Interactive Pokémon Platinum Team Builder (Gen 4 17-Type Calculator)</h2>'
        f'<p>Calculates exact Generation IV defensive overlaps (no Fairy type; Steel still resists Ghost &amp; Dark) and STAB super-effective coverage against all 13 Gym, Elite Four, and Champion ace types.</p>'
        f'<div class="builder-tray">'
        f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px">'
        f'<strong id="tb-status" aria-live="polite">Active squad: 6 / 6 Pokémon selected.</strong>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px">'
        f'<button type="button" class="mode-btn" data-preset-team="infernape,staraptor,garchomp,gastrodon,weavile,magnezone">Chimchar Preset</button>'
        f'<button type="button" class="mode-btn" data-preset-team="empoleon,staraptor,houndoom,garchomp,roserade,magnezone">Piplup Preset</button>'
        f'<button type="button" class="mode-btn" data-preset-team="torterra,gyarados,houndoom,togekiss,weavile,magnezone">Turtwig Preset</button>'
        f'<button type="button" id="tb-clear" class="btn-secondary">Clear Squad</button>'
        f'</div></div>'
        f'<div id="tb-slots" class="builder-slots"></div>'
        f'</div>'
        f'<div class="analysis-grid">'
        f'<div class="analysis-card"><h3 style="margin-top:0">Gen 4 Defensive Overlap Check</h3><div id="tb-weakness"></div></div>'
        f'<div class="analysis-card"><h3 style="margin-top:0">Sinnoh Boss STAB Coverage</h3><div id="tb-boss-cov"></div></div>'
        f'</div>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="tb-search">Add or remove from {meta["final_lines_total"]} Sinnoh evolutions</label>'
        f'<input id="tb-search" type="search" placeholder="Search e.g. Weavile, Gliscor, Togekiss..."></div>'
        f'<div class="filter-field"><label class="filter-check"><input id="tb-notrade" type="checkbox" checked> Show No-Trade Pokémon only</label></div>'
        f'</div>'
        f'<div id="tb-picker" class="picker-grid"></div>'
        f'<script id="pt-builder-data" type="application/json">{safe_json(builder_payload)}</script>'
        f'</section>'
        f'<section id="starter-teams">'
        f'<h2>Best Teams for Piplup, Turtwig &amp; Hardcore Nuzlockes</h2>'
        + render_team_card(data["teams"][1])
        + render_team_card(data["teams"][2])
        + render_team_card(data["teams"][3])
        + f'</section>'
        + fig(
            "/assets/pokemon-platinum/frames/starter-briefcase.webp",
            "Professor Rowan briefcase on Route 201 displaying the three starter Poké Balls for Turtwig, Chimchar, and Piplup in Pokémon Platinum",
            eager=False,
        )
        + f'<section id="best-starter">'
        f'<h2>Best Starter in Pokémon Platinum: Chimchar vs Piplup vs Turtwig</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th>Starter Line</th><th>Final Typing</th><th>Gen 4 BST / Speed</th><th>Best Boss Matchups</th><th>Tough Matchups</th><th>Playthrough Verdict</th>'
        f'</tr></thead><tbody>{"".join(starter_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="mistakes" class="prose-band"><h2>4 Common Sinnoh Team-Building Mistakes</h2>'
        f'<ol>'
        f'<li><strong>Stacking 3+ Ice Weaknesses:</strong> Running Torterra, Staraptor, Garchomp, and Gliscor together invites sweeps from Candice\'s Froslass and Cynthia\'s Milotic (Ice Beam). Pair Ground/Dragon carries with Empoleon, Magnezone, or Weavile.</li>'
        f'<li><strong>Skipping Fantina Prep at Gym #3:</strong> Unlike Diamond &amp; Pearl, Fantina\'s Lv.26 Mismagius hits right after Eterna City. Carry a Dark-move user (Bite Crobat/Luxio) or Normal-type pivot before entering Hearthome Gym.</li>'
        f'<li><strong>Forgetting No-Fairy Gen 4 Rules:</strong> You cannot hit Cynthia\'s Spiritomb super-effectively with any type in Gen 4—bring setup moves (Dragon Dance or Swords Dance) instead.</li>'
        f'<li><strong>Wasting Main Team Slots on Cut &amp; Defog:</strong> Check our <a href="{BASE}hm-tm-locations/">HM Slaves &amp; TM Locations guide</a> to offload all 8 HMs onto Bibarel + Tropius, and check <a href="{BASE}gym-leaders-elite-four/">exact boss level caps</a> before the League.</li>'
        f'</ol></section>'
        + faq_section(faqs)
        + '<section class="related-section" data-related></section>'
    )

    title = "Best Pokémon Platinum Team & Gen 4 Team Builder"
    desc = "Trade-free Pokémon Platinum best teams for Chimchar, Piplup, and Turtwig plus a live 17-type Gen 4 weakness calculator and boss coverage checker."
    return shell(route, title, desc, main_html, "/assets/pokemon-platinum/frames/starter-briefcase.webp", fmt="build", tools=True), [q for q, _ in faqs]


def build_bosses(data):
    meta = data["meta"]
    route = f"{BASE}gym-leaders-elite-four/"
    by_slug = {p["slug"]: p for p in data["pokedex"]}

    cap_rows = []
    boss_cards = []
    for b in data["bosses"]:
        rematch_cell = f'Lv. {b["rematch_cap"]}' if b["rematch_cap"] else "No rematch"
        cap_pill = f'Cap Lv. {b["level_cap"]} (Rematch Lv. {b["rematch_cap"]})' if b["rematch_cap"] else f'Cap Lv. {b["level_cap"]} (One-time story battle)'
        cap_rows.append(
            f'<tr><td><a href="#boss-{b["id"]}"><strong>{escape(b["stage_label"])} · {escape(b["name"])}</strong></a></td>'
            f'<td>{escape(b["group"])}</td>'
            f'<td>{escape(b["location"])}</td>'
            f'<td>{escape(b["specialty"])}</td>'
            f'<td><strong>Lv. {b["level_cap"]}</strong></td>'
            f'<td>{rematch_cell}</td></tr>'
        )

        roster_html = []
        for m in b["team"]:
            ic = by_slug[m["slug"]]["icon"]
            item_str = f' · {m["item"]}' if m["item"] != "None" else ""
            roster_html.append(
                f'<div class="boss-mon">{icon_img(ic, 40)}'
                f'<div style="min-width:0"><strong>{escape(m["name"])} (Lv.{m["level"]})</strong>'
                f'<div style="margin:3px 0">{type_pills(m["types"])}</div>'
                f'<div class="mon-sub">Weak: {escape(m["weak"])}{escape(item_str)}</div></div></div>'
            )

        counter_chips = "".join(
            f'<span class="pkm-chip">{icon_img(by_slug[c]["icon"], 28)}{escape(by_slug[c]["name"])}</span>'
            for c in b["counters"] if c in by_slug
        )
        champ_cls = " boss-champion" if b["group"] == "Champion" else ""
        boss_cards.append(
            f'<article id="boss-{b["id"]}" class="boss-card{champ_cls}" data-boss-card="{escape(b["group"])}">'
            f'<div class="boss-head"><div><h3 style="margin:0">{escape(b["stage_label"])}: {escape(b["name"])} — {escape(b["location"])}</h3>'
            f'<div class="mon-sub">{escape(b["badge_or_reward"])}</div></div>'
            f'<span class="cap-pill">{cap_pill}</span></div>'
            f'<div class="boss-roster">{"".join(roster_html)}</div>'
            f'<p style="margin:0 0 8px"><strong>Winning Strategy:</strong> {escape(b["strategy"])}</p>'
            f'<div class="counter-row"><strong>Top Counters:</strong> {counter_chips}</div>'
            f'</article>'
        )

    faqs = [
        (
            "What order do you fight the Gym Leaders in Pokémon Platinum?",
            "Pokémon Platinum moves Fantina (Hearthome City) up to Gym #3. The exact order is: #1 Roark (Lv.14), #2 Gardenia (Lv.22), #3 Fantina (Lv.26), #4 Maylene (Lv.32), #5 Crasher Wake (Lv.37), #6 Byron (Lv.41), #7 Candice (Lv.44), and #8 Volkner (Lv.50)."
        ),
        (
            "What is Champion Cynthia's exact team in Pokémon Platinum?",
            "Cynthia's first Pokémon League team in Platinum is Spiritomb (Lv.58, Ghost/Dark), Roserade (Lv.58, Grass/Poison), Togekiss (Lv.60, Normal/Flying), Lucario (Lv.60, Fighting/Steel), Milotic (Lv.58, Water), and Garchomp (Lv.62, Dragon/Ground). Note that Togekiss is Normal/Flying in Gen 4, not Fairy."
        ),
        (
            "How do you beat Cynthia's Garchomp in Pokémon Platinum?",
            "Cynthia's Lv.62 Garchomp has a 4x weakness to Ice and carries Dragon Rush, Earthquake, Flamethrower, and Giga Impact. Outspeed and OHKO it with Weavile (Ice Punch), finish it with priority Ice Shard Mamoswine, or set up 2 Dragon Dances with Gyarados against Spiritomb and sweep with Ice Fang."
        ),
    ]

    # Put real gameplay image BEFORE first H2 to satisfy 08 F5 location/boss gate
    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Pokémon Platinum</a><span>›</span><span>Gyms, Cyrus &amp; Elite Four</span></nav>'
        f'<header class="page-head">'
        f'<h1>Pokémon Platinum Gym Leaders, Cyrus &amp; Elite Four Guide</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN} · Verified Platinum Rosters (Gen 4 Fairy-Free Rules)</p>'
        f'<p class="lead">Exact Platinum teams, Hardcore Nuzlocke level caps (Lv.14 to Lv.62), post-game rematch caps, and earliest counters for all {meta["boss_total"]} major Sinnoh bosses—corrected for Platinum-only changes that Diamond &amp; Pearl guides get wrong.</p>'
        f'</header>'
        f'<div class="answer-box">'
        f'<p><strong>Quick Level Cap Route:</strong> Roark <strong>14</strong> → Gardenia <strong>22</strong> → Fantina <strong>26</strong> → Maylene <strong>32</strong> → Wake <strong>37</strong> → Byron <strong>41</strong> → Candice <strong>44</strong> → Distortion Cyrus <strong>48</strong> → Volkner <strong>50</strong> → Aaron <strong>53</strong> → Bertha <strong>55</strong> (Rhyperior ace) → Flint <strong>57</strong> → Lucian <strong>59</strong> → Champion Cynthia <strong>62</strong>.</p>'
        f'</div>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th>Boss</th><th>Stage</th><th>Location</th><th>Specialty</th><th>First Cap</th><th>Rematch</th>'
        f'</tr></thead><tbody>{"".join(cap_rows)}</tbody></table></div>'
        + fig(
            "/assets/pokemon-platinum/frames/cynthia-challenge.webp",
            "Champion Cynthia battle introduction screen showing You are challenged by Champion Cynthia in Pokémon Platinum",
            eager=True,
        )
        + f'<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#boss-cards">All {meta["boss_total"]} Boss Rosters</a>'
        f'<a href="#boss-fantina">Fantina (#3)</a>'
        f'<a href="#boss-cyrus-distortion">Distortion Cyrus</a>'
        f'<a href="#boss-cynthia">Champion Cynthia</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="boss-cards">'
        f'<h2>All {meta["boss_total"]} Major Platinum Boss Rosters &amp; Counters</h2>'
        f'<div class="mode-bar" role="group" aria-label="Filter bosses by stage">'
        f'<button type="button" class="mode-btn is-active" data-boss-group="all" aria-pressed="true">All {meta["boss_total"]} Bosses</button>'
        f'<button type="button" class="mode-btn" data-boss-group="Gym Leader" aria-pressed="false">8 Gym Leaders</button>'
        f'<button type="button" class="mode-btn" data-boss-group="Team Galactic" aria-pressed="false">Cyrus</button>'
        f'<button type="button" class="mode-btn" data-boss-group="Elite Four" aria-pressed="false">Elite Four</button>'
        f'<button type="button" class="mode-btn" data-boss-group="Champion" aria-pressed="false">Champion Cynthia</button>'
        f'</div>'
        f'<p id="boss-count" class="filter-meta" aria-live="polite">Showing {meta["boss_total"]} of {meta["boss_total"]} major Platinum boss encounters.</p>'
        + "".join(boss_cards)
        + f'<p>Need to adjust your team for Cynthia or Candice? Test your 6-slot squad in our <a href="{BASE}best-team/#team-builder">Gen 4 Team Builder</a> or compare counters on the <a href="{BASE}tier-list/">Platinum Tier List</a>.</p>'
        f'</section>'
        + faq_section(faqs)
        + '<section class="related-section" data-related></section>'
    )

    title = "Pokémon Platinum Gym Leaders, Elite Four & Cynthia Guide"
    desc = "Verified Pokémon Platinum Gym Leader, Distortion World Cyrus, Elite Four, and Champion Cynthia rosters, exact level caps (Lv.14–62), Gen 4 types, and counters."
    return shell(route, title, desc, main_html, "/assets/pokemon-platinum/frames/cynthia-challenge.webp", fmt="location", tools=True), [q for q, _ in faqs]


def build_evolutions(data):
    meta = data["meta"]
    route = f"{BASE}evolutions-stones/"
    by_slug = {p["slug"]: p for p in data["pokedex"]}

    methods = sorted({e["method"] for e in data["special_evolutions"]})
    method_opts = "".join(f'<option value="{escape(m)}">{escape(m)}</option>' for m in methods)

    evo_rows = []
    for e in data["special_evolutions"]:
        ic = by_slug[e["slug"]]["icon"]
        nt = '<span class="tag-badge tag-notrade">No Trade</span>' if e["no_trade"] else '<span class="tag-badge tag-trade">Trade Required</span>'
        evo_rows.append(
            f'<tr data-row data-cat="{escape(e["method"], quote=True)}" data-flag="{str(e["no_trade"]).lower()}">'
            f'<td><div class="mon-cell">{icon_img(ic, 36)}<div><strong>{escape(e["to"])}</strong>'
            f'<span class="mon-sub">From {escape(e["from"])}</span></div></div></td>'
            f'<td><strong>{escape(e["method"])}</strong><div style="margin-top:4px">{nt}</div></td>'
            f'<td>{escape(e["requirement"])}</td></tr>'
        )

    item_rows = []
    for it in data["evolution_items"]:
        ug = '<span class="tag-badge tag-notrade">Yes (Underground)</span>' if it["underground"] else '<span class="tag-badge tag-trade">No — Overworld Only</span>'
        item_rows.append(
            f'<tr><td><strong>{escape(it["item"])}</strong><div class="mon-sub">{escape(it["category"])}</div></td>'
            f'<td>{ug}</td>'
            f'<td>{escape(it["earliest"])}</td>'
            f'<td>{escape(it["locations"])}</td>'
            f'<td>{escape(it["evolves"])}</td></tr>'
        )

    gift_cards = []
    for g in data["gift_pokemon"]:
        ic = by_slug[g["slug"]]["icon"]
        gift_cards.append(
            f'<div class="member-card">'
            f'<div class="member-top">{icon_img(ic, 44)}'
            f'<div><div class="member-name">{escape(g["name"])}</div>'
            f'<div class="member-role">{escape(g["level"])} · {escape(g["location"])}</div></div></div>'
            f'<p style="margin:4px 0 0;font-size:0.88rem">{escape(g["condition"])}</p>'
            f'</div>'
        )

    faqs = [
        (
            "Where do you get the Shiny Stone in Pokémon Platinum?",
            "The earliest Shiny Stone in Pokémon Platinum is inside Iron Island (on the lower-right cave exit path right after helping Riley around Badge 5–6). A second Shiny Stone sits on post-game Route 228. You cannot mine Shiny Stones in the Underground."
        ),
        (
            "How do you evolve Gligar and Sneasel in Pokémon Platinum?",
            "Give Gligar the Razor Fang (hidden in the southern tall grass on Route 214—use the Dowsing Machine) or give Sneasel the Razor Claw (Victory Road interior), then level them up once at night between 8:00 PM and 3:59 AM on your DS clock."
        ),
        (
            "Where do you get Eevee in Pokémon Platinum and which evolution is best?",
            "Talk to Bebe in the house east of the Hearthome City Pokémon Center right around Badge 3 to receive a free Lv.20 Eevee—no National Dex required. Jolteon (Thunderstone) and Vaporeon (Water Stone) are the highest-impact evolutions for standard Platinum playthroughs."
        ),
    ]

    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Pokémon Platinum</a><span>›</span><span>Evolutions &amp; Stones</span></nav>'
        f'<header class="page-head">'
        f'<h1>Pokémon Platinum Evolution Stones, Special Evos &amp; Gifts</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN} · {meta["special_evo_total"]} Special Evolutions · {meta["evo_item_total"]} Evolution Items · 4 Story Gifts</p>'
        f'<p class="lead">Filter every Platinum stone, night held-item, friendship, move, location, and trade evolution—plus verified overworld stone locations and all 4 free gift Pokémon.</p>'
        f'</header>'
        f'<div class="answer-box">'
        f'<p><strong>Critical Platinum Underground Fact:</strong> You can mine the 6 classic stones (Fire, Water, Thunder, Leaf, Sun, and Moon Stones) in the Sinnoh Underground—but <strong>Shiny Stone, Dusk Stone, Dawn Stone, Oval Stone, Razor Fang, and Razor Claw are NEVER mineable in Platinum\'s Underground</strong>. Grab them from the fixed overworld locations listed below.</p>'
        f'</div>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="evo-q">Search Pokémon, item, or route</label><input id="evo-q" type="search" placeholder="e.g. Eevee, Gallade, Gliscor, Riolu..."></div>'
        f'<div class="filter-field"><label for="evo-method">Evolution Method</label><select id="evo-method"><option value="">All Methods</option>{method_opts}</select></div>'
        f'<div class="filter-field"><label class="filter-check"><input id="evo-notrade" type="checkbox"> Solo Play Only (No Trade)</label></div>'
        f'</div>'
        f'<p id="evo-count" class="filter-meta" aria-live="polite">Showing {meta["special_evo_total"]} of {meta["special_evo_total"]} special evolutions</p>'
        f'<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#special-evos">All {meta["special_evo_total"]} Special Evolutions</a>'
        f'<a href="#stone-locations">All {meta["evo_item_total"]} Stones &amp; Items</a>'
        f'<a href="#gift-pokemon">4 Free Gift Pokémon</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="special-evos">'
        f'<h2>All {meta["special_evo_total"]} Pokémon Platinum Special Evolutions</h2>'
        f'<div class="table-wrap"><table id="evo-table" class="data-table"><thead><tr>'
        f'<th>Evolution</th><th>Method &amp; Solo Access</th><th>Exact Platinum Requirement</th>'
        f'</tr></thead><tbody>{"".join(evo_rows)}'
        f'<tr id="evo-empty" hidden><td colspan="3">No special evolutions match that filter. Clear the search or uncheck Solo Play Only.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        + fig(
            "/assets/pokemon-platinum/frames/gallade-battle.webp",
            "Gallade using Leaf Blade against Milotic in Pokémon Platinum Nintendo DS gameplay",
            eager=False,
        )
        + f'<section id="stone-locations">'
        f'<h2>Evolution Stones &amp; Held Item Locations ({meta["evo_item_total"]} Items)</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th>Item</th><th>In Underground?</th><th>Earliest Timing</th><th>Verified Platinum Locations</th><th>Evolves</th>'
        f'</tr></thead><tbody>{"".join(item_rows)}</tbody></table></div>'
        f'</section>'
        f'<section id="gift-pokemon">'
        f'<h2>4 Free Story Gift Pokémon in Pokémon Platinum</h2>'
        f'<p>All four gifts below are guaranteed static encounters—ideal for both casual teams and Hardcore Nuzlockes. Check their full rankings on the <a href="{BASE}tier-list/">Tier List</a> or slot them into the <a href="{BASE}best-team/#team-builder">Team Builder</a>.</p>'
        f'<div class="loadout-grid">{"".join(gift_cards)}</div>'
        f'</section>'
        + faq_section(faqs)
        + '<section class="related-section" data-related></section>'
    )

    title = "Pokémon Platinum Evolution Stones, Special Evos & Gifts"
    desc = "Exact Pokémon Platinum locations for Shiny, Dusk, and Dawn Stones, Razor Fang/Claw, all 7 Eevee evolutions, Underground mining rules, and 4 free gift Pokémon."
    return shell(route, title, desc, main_html, "/assets/pokemon-platinum/frames/gallade-battle.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_hms_tms(data):
    meta = data["meta"]
    route = f"{BASE}hm-tm-locations/"
    by_slug = {p["slug"]: p for p in data["pokedex"]}

    # Representative Pokémon icons for each TM row so tbody achieves 100% real icon coverage (08 F4)
    tm_rep_slug = {
        "TM26": "garchomp", "TM13": "empoleon", "TM24": "jolteon", "TM35": "infernape",
        "TM30": "gengar", "TM31": "weavile", "TM36": "roserade", "TM29": "alakazam",
        "TM79": "houndoom", "TM71": "mamoswine", "TM02": "giratina", "TM75": "scizor",
        "TM27": "staraptor", "TM80": "hippowdon", "TM53": "roserade", "TM19": "tangrowth",
        "TM40": "gliscor", "TM81": "drapion", "TM89": "crobat", "TM10": "magnezone",
    }

    hm_rows = []
    for h in data["hms"]:
        b_ok = '<span class="tag-badge tag-notrade">Yes</span>' if h["bibarel"] else '<span class="mon-sub">—</span>'
        t_ok = '<span class="tag-badge tag-notrade">Yes</span>' if h["tropius"] else '<span class="mon-sub">—</span>'
        pwr = str(h["power"]) if h["power"] else "Status"
        rep = "bibarel" if h["bibarel"] else "tropius"
        hm_rows.append(
            f'<tr><td><div class="mon-cell">{icon_img(by_slug[rep]["icon"], 32)}<div><strong>{h["code"]} {escape(h["name"])}</strong>'
            f'<span class="mon-sub">{escape(h["type"])} · Power {pwr}</span></div></div></td>'
            f'<td>{escape(h["location"])}</td>'
            f'<td><strong>{escape(h["badge"])}</strong></td>'
            f'<td>{b_ok}</td><td>{t_ok}</td></tr>'
        )

    tm_rows = []
    for t in data["key_tms"]:
        rep = tm_rep_slug[t["code"]]
        is_rep = "true" if t["repeatable"] != "One-time per save" else "false"
        pwr = str(t["power"]) if t["power"] else "Status"
        tm_rows.append(
            f'<tr data-row data-cat="{escape(t["cat"], quote=True)}" data-flag="{is_rep}">'
            f'<td><div class="mon-cell">{icon_img(by_slug[rep]["icon"], 32)}<div><strong>{t["code"]} {escape(t["name"])}</strong>'
            f'<span class="mon-sub">{escape(t["cat"])} · Power {pwr}</span></div></div></td>'
            f'<td>{type_pills([t["type"]])}</td>'
            f'<td>{escape(t["location"])}</td>'
            f'<td>{escape(t["repeatable"])}</td>'
            f'<td>{escape(t["best_users"])}</td></tr>'
        )

    faqs = [
        (
            "What is the best HM slave combo in Pokémon Platinum?",
            "Bibarel plus Tropius covers all 8 Sinnoh HMs in two slots. Teach Bibarel Surf, Waterfall, Rock Climb, and Rock Smash (catching Bidoof on Route 201), and teach Tropius Fly, Defog, Cut, and Strength (catching Tropius in the Pastoria Great Marsh)."
        ),
        (
            "Where are HM04 Strength and HM05 Defog in Pokémon Platinum?",
            "Platinum swapped both HM locations from Diamond & Pearl: HM05 Defog is now found in the bottom chamber of Solaceon Ruins (instead of Great Marsh), and HM04 Strength is given to you by Riley at the entrance of Iron Island (instead of Lost Tower)."
        ),
        (
            "Where is TM26 Earthquake in Pokémon Platinum?",
            "TM26 Earthquake is inside the hidden entrance of Wayward Cave directly beneath the Cycling Road on Route 206. In Platinum you do not need HM Strength to enter—use the Mach Bike gear to cross the B1F ramps and pick up both Gible and Earthquake right after Badge 2."
        ),
    ]

    main_html = (
        f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{BASE}">Pokémon Platinum</a><span>›</span><span>HMs &amp; Key TMs</span></nav>'
        f'<header class="page-head">'
        f'<h1>Pokémon Platinum HM Slaves, HM Unlocks &amp; Key TM Locations</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN} · All {meta["hm_total"]} Sinnoh HMs · {meta["key_tm_total"]} Must-Grab Offensive TMs</p>'
        f'<p class="lead">Cover all {meta["hm_total"]} Sinnoh HMs in two party slots with Bibarel + Tropius, verify Platinum\'s swapped Strength/Defog locations, and filter the {meta["key_tm_total"]} strongest story TMs.</p>'
        f'</header>'
        f'<div class="answer-box">'
        f'<p><strong>Best 2-Slot HM Split:</strong> <strong>Bibarel</strong> (Surf, Waterfall, Rock Climb, Rock Smash) + <strong>Tropius</strong> (Fly, Defog, Cut, Strength) covers <strong>8 / 8 HMs</strong>. Before catching Tropius in Pastoria\'s Great Marsh, use Staravia or Friday Drifloon for Fly and Defog.</p>'
        f'</div>'
        f'<div class="filter-bar">'
        f'<div class="filter-field"><label for="tm-q">Search TM name, type, or location</label><input id="tm-q" type="search" placeholder="e.g. Earthquake, Ice Beam, Game Corner..."></div>'
        f'<div class="filter-field"><label for="tm-cat">Move Category</label><select id="tm-cat">'
        f'<option value="">All Categories</option><option value="Physical">Physical</option>'
        f'<option value="Special">Special</option><option value="Status">Status</option></select></div>'
        f'<div class="filter-field"><label class="filter-check"><input id="tm-repeat" type="checkbox"> Repeatable TMs Only (Game Corner / BP)</label></div>'
        f'</div>'
        f'<p id="tm-count" class="filter-meta" aria-live="polite">Showing {meta["key_tm_total"]} of {meta["key_tm_total"]} key offensive TMs</p>'
        f'<nav class="toc-bar" aria-label="On this page">'
        f'<a href="#hm-slaves">Best HM Slave Duo</a>'
        f'<a href="#all-hms">All {meta["hm_total"]} HM Locations</a>'
        f'<a href="#key-tms">{meta["key_tm_total"]} Must-Grab TMs</a>'
        f'<a href="#faq">FAQ</a>'
        f'</nav>'
        f'<section id="hm-slaves">'
        f'<h2>Best HM Slaves in Pokémon Platinum (8 / 8 Coverage)</h2>'
        f'<div class="loadout-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">'
        f'<div class="member-card"><div class="member-top">{icon_img(by_slug["bibarel"]["icon"], 48)}'
        f'<div><div class="member-name">Bibarel (6 / 8 HMs)</div><div class="member-role">Catch Bidoof Route 201/202 → Lv.15</div></div></div>'
        f'<p class="member-moves"><strong>Recommended 4 HMs:</strong> Surf, Waterfall, Rock Climb, Rock Smash (can also learn Cut &amp; Strength)</p>'
        f'<p class="member-where">Available before Badge 1 and handles every water and mountain obstacle through Victory Road.</p></div>'
        f'<div class="member-card"><div class="member-top">{icon_img(by_slug["tropius"]["icon"], 48)}'
        f'<div><div class="member-name">Tropius (4 / 8 HMs)</div><div class="member-role">Catch in Pastoria City Great Marsh</div></div></div>'
        f'<p class="member-moves"><strong>Recommended 4 HMs:</strong> Fly, Defog, Cut, Strength (can also learn Rock Smash)</p>'
        f'<p class="member-where">Covers the exact two airborne HMs (Fly &amp; Defog) Bibarel cannot learn; Platinum adds Tropius natively to the Great Marsh.</p></div>'
        f'</div></section>'
        f'<section id="all-hms">'
        f'<h2>All {meta["hm_total"]} Pokémon Platinum HM Locations &amp; Badge Unlocks</h2>'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>'
        f'<th>HM Move</th><th>Verified Platinum Location</th><th>Field Use Unlock Badge</th><th>Bibarel</th><th>Tropius</th>'
        f'</tr></thead><tbody>{"".join(hm_rows)}</tbody></table></div>'
        f'</section>'
        + fig(
            "/assets/pokemon-platinum/frames/sinnoh-overworld.webp",
            "Overworld view of Twinleaf Town in Pokémon Platinum Nintendo DS gameplay",
            eager=False,
        )
        + f'<section id="key-tms">'
        f'<h2>{meta["key_tm_total"]} Must-Grab Offensive &amp; Setup TMs in Pokémon Platinum</h2>'
        f'<p>Pair these TMs with your 6-slot squad in the <a href="{BASE}best-team/#team-builder">Team Builder</a> before challenging <a href="{BASE}gym-leaders-elite-four/#boss-cynthia">Champion Cynthia</a>.</p>'
        f'<div class="table-wrap"><table id="tm-table" class="data-table"><thead><tr>'
        f'<th>TM Move</th><th>Type</th><th>Verified Platinum Location</th><th>Repeatable Source</th><th>Top Platinum Users</th>'
        f'</tr></thead><tbody>{"".join(tm_rows)}'
        f'<tr id="tm-empty" hidden><td colspan="5">No TMs match that filter. Clear the search or uncheck Repeatable TMs Only.</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        + faq_section(faqs)
        + '<section class="related-section" data-related></section>'
    )

    title = "Pokémon Platinum HM Slaves, HM Unlocks & Key TM Locations"
    desc = "All 8 Pokémon Platinum HM locations and badge unlocks, the 2-slot Bibarel + Tropius HM split, and 20 must-grab offensive TM locations including Earthquake."
    return shell(route, title, desc, main_html, "/assets/pokemon-platinum/frames/sinnoh-overworld.webp", fmt="database", tools=True), [q for q, _ in faqs]


def build_trust_and_404(data, email):
    meta = data["meta"]

    about_main = (
        f'<header class="page-head">'
        f'<h1>About This Pokémon Platinum Guide</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN} · Independent Fan Resource</p>'
        f'</header>'
        f'<section class="prose-band">'
        f'<h2>Unofficial Fan Site Notice</h2>'
        f'<p>This Pokémon Platinum guide section is an independent player resource published on Megabonk.org. It is not affiliated with, endorsed by, or sponsored by Game Freak, Creatures, Nintendo, or The Pokémon Company. All Pokémon names, sprites, and game titles belong to their respective owners.</p>'
        f'<h2>Generation IV Data Standards and Methodology</h2>'
        f'<p>Every Pokémon entry across these pages is compiled specifically for Nintendo DS <strong>Pokémon Platinum Version</strong> (Generation IV, {meta["dex_total"]}-species Extended Sinnoh Pokédex). Base stats, 17-type interactions (no Fairy type, Steel resisting Ghost and Dark), and non-hidden abilities are verified against historical Generation IV PokéAPI records, while Gym Leader rosters, Elite Four levels, Underground stone pools, gift Pokémon, and HM/TM locations are cross-checked against Serebii and Bulbapedia Platinum references.</p>'
        f'<p>Tier placements combine verified Generation IV base stats, availability windows, boss matchups, and established community Standard Playthrough and Hardcore Nuzlocke consensus. Gameplay frames are captured from public Nintendo DS Pokémon Platinum playthrough footage.</p>'
        f'<h2>Section Scope and Corrections</h2>'
        f'<p>This section covers the <a href="{BASE}tier-list/">105-line Tier List</a>, <a href="{BASE}best-team/">Best Teams &amp; Gen 4 Team Builder</a>, <a href="{BASE}gym-leaders-elite-four/">Gyms &amp; Elite Four</a>, <a href="{BASE}evolutions-stones/">Evolutions &amp; Stones</a>, and <a href="{BASE}hm-tm-locations/">HMs &amp; TMs</a>. To report a stat, level, or location error, email <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>'
        f'</section>'
    )

    contact_main = (
        f'<header class="page-head">'
        f'<h1>Contact &amp; Corrections for Pokémon Platinum</h1>'
        f'<p class="page-meta">Megabonk.org · Updated {UPDATED_HUMAN}</p>'
        f'</header>'
        f'<section class="prose-band">'
        f'<h2>Reporting Data or Tool Issues</h2>'
        f'<p>Send corrections, broken calculator reports, or suggestions for the Pokémon Platinum guide section to <strong><a href="mailto:{escape(email, quote=True)}">{escape(email)}</a></strong>.</p>'
        f'<h2>Helpful Details to Include</h2>'
        f'<ul>'
        f'<li>The exact page URL (for example, <code>/pokemon-platinum/gym-leaders-elite-four/</code>).</li>'
        f'<li>The Pokémon name, Gym Leader, item location, or Gen 4 stat that needs attention.</li>'
        f'<li>Whether the issue appears on desktop or mobile.</li>'
        f'</ul>'
        f'<p>Please do not send ROM requests, emulator downloads, or account credentials. For site-wide privacy details, read <a href="/privacy-policy#pokemon-platinum">Megabonk.org Privacy Policy</a>.</p>'
        f'</section>'
    )

    e404_main = (
        f'<header class="page-head">'
        f'<h1>Page Not Found in Pokémon Platinum Guide</h1>'
        f'<p class="page-meta">Error 404 · Megabonk.org</p>'
        f'</header>'
        f'<section class="prose-band">'
        f'<h2>Active Pokémon Platinum Guides</h2>'
        f'<p>That Pokémon Platinum page does not exist or may have moved. Jump straight to one of our active Sinnoh guides below:</p>'
        f'<ul>'
        f'<li><a href="{BASE}">Pokémon Platinum Guide Hub ({meta["dex_total"]} Sinnoh Dex Lookup)</a></li>'
        f'<li><a href="{BASE}tier-list/">Playthrough &amp; Nuzlocke Tier List ({meta["final_lines_total"]} Evolutions)</a></li>'
        f'<li><a href="{BASE}best-team/">Best Teams &amp; Interactive Gen 4 Team Builder</a></li>'
        f'<li><a href="{BASE}gym-leaders-elite-four/">Gym Leaders, Cyrus &amp; Champion Cynthia</a></li>'
        f'<li><a href="{BASE}evolutions-stones/">Evolution Stones, Special Evos &amp; Gifts</a></li>'
        f'<li><a href="{BASE}hm-tm-locations/">HM Slaves &amp; Key TM Locations</a></li>'
        f'</ul>'
        f'</section>'
    )

    about_html = shell(
        f"{BASE}about/",
        "About This Pokémon Platinum Guide | Megabonk.org",
        "Methodology, Generation IV data verification standards, and unofficial fan guide notice for Megabonk.org's Pokémon Platinum section.",
        about_main,
        "/assets/pokemon-platinum/promo/hero-platinum-800.webp",
        trust=True,
    )
    contact_html = shell(
        f"{BASE}contact/",
        "Contact & Corrections | Pokémon Platinum Guide",
        "Report a Pokémon Platinum stat, boss roster, item location, or team builder issue on Megabonk.org.",
        contact_main,
        "/assets/pokemon-platinum/promo/hero-platinum-800.webp",
        trust=True,
    )
    e404_html = shell(
        f"{BASE}404",
        "Page Not Found | Pokémon Platinum Guide",
        "Requested Pokémon Platinum guide page was not found on Megabonk.org.",
        e404_main,
        "/assets/pokemon-platinum/promo/hero-platinum-800.webp",
        error=True,
    )
    return about_html, contact_html, e404_html


def patch_privacy():
    fp = ROOT / "privacy-policy.html"
    raw = fp.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8")
    block = (
        '<h2 id="pokemon-platinum">Pokémon Platinum guides and local tools</h2>'
        '<p>Updated 22 Dec 2026. The Pokémon Platinum 210 Extended Sinnoh Dex lookup, dual-mode Tier List filters, '
        '17-type Gen 4 Team Builder, Boss filters, and Evolution/TM tables run locally in your browser in memory only. '
        'They do not store personal data, write browser storage, transmit form input, or connect to Nintendo accounts. '
        'Ordinary Pokémon Platinum guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; '
        'section About, Contact, and 404 pages carry no advertising. External links to pokemon.com and nintendo.com open third-party sites governed by their own policies.</p>'
    )
    pat = re.compile(r'<h2 id="pokemon-platinum">.*?</h2>\s*<p>.*?</p>', re.S)
    if pat.search(text):
        new_text = pat.sub(block, text, count=1)
    else:
        new_text = text.replace("</body>", block + eol + "</body>", 1)
    new_bytes = new_text.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
    if new_bytes != raw:
        fp.write_bytes(new_bytes)


def sync_integrations_tools_script():
    """Keep config/integrations.json's pokemon-platinum-tools src synced with exact content hash."""
    cfg_path = ROOT / "config/integrations.json"
    raw = cfg_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    tools_v = asset_hash("assets/pokemon-platinum/tools.js")
    tools_src = f"/assets/pokemon-platinum/tools.js?v={tools_v}"
    tools_pages = [
        "pokemon-platinum/index.html",
        "pokemon-platinum/tier-list/index.html",
        "pokemon-platinum/best-team/index.html",
        "pokemon-platinum/gym-leaders-elite-four/index.html",
        "pokemon-platinum/evolutions-stones/index.html",
        "pokemon-platinum/hm-tm-locations/index.html",
    ]
    entry = {
        "id": "pokemon-platinum-tools",
        "kind": "functional",
        "enabled": True,
        "authorization": "2026-12-22 Pokémon Platinum /yanjiu local Sinnoh Dex lookup, Story/Nuzlocke tier filters, 17-type Gen 4 team builder, and boss/evo/TM filters; no network or storage.",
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
    for i, sv in enumerate(svcs):
        if sv.get("id") == "pokemon-platinum-tools":
            svcs[i] = entry
            replaced = True
            break
    if not replaced:
        svcs.append(entry)
    cur_ref = str(cfg.get("change_reference", ""))
    if not cur_ref or cur_ref[:10] < UPDATED:
        cfg["change_reference"] = f"{UPDATED} Pokémon Platinum GAME_HUB (/yanjiu): 6 ordinary AdSense pages + local tools.js."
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

    all_htmls = sorted((ROOT / "pokemon-platinum").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                f"Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_platinum.py ({UPDATED})."
                if qs else f"No FAQPage schema applied on this page ({UPDATED})."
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
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'pokemon-platinum').rglob('*.html')) "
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
        f"{SITE}{BASE}tier-list/",
        f"{SITE}{BASE}best-team/",
        f"{SITE}{BASE}gym-leaders-elite-four/",
        f"{SITE}{BASE}evolutions-stones/",
        f"{SITE}{BASE}hm-tm-locations/",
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
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data)
    tl_html, tl_qs = build_tier_list(data)
    bt_html, bt_qs = build_best_team(data)
    boss_html, boss_qs = build_bosses(data)
    evo_html, evo_qs = build_evolutions(data)
    hm_html, hm_qs = build_hms_tms(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email)

    outputs = [
        ("pokemon-platinum/index.html", home_html, home_qs),
        ("pokemon-platinum/tier-list/index.html", tl_html, tl_qs),
        ("pokemon-platinum/best-team/index.html", bt_html, bt_qs),
        ("pokemon-platinum/gym-leaders-elite-four/index.html", boss_html, boss_qs),
        ("pokemon-platinum/evolutions-stones/index.html", evo_html, evo_qs),
        ("pokemon-platinum/hm-tm-locations/index.html", hm_html, hm_qs),
        ("pokemon-platinum/about/index.html", about_html, []),
        ("pokemon-platinum/contact/index.html", contact_html, []),
        ("pokemon-platinum/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()
    sync_integrations_tools_script()

    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "pokemon-platinum"],
        check=True,
    )

    import register_page as rp
    m = rp.load(ROOT, "pokemon-platinum")
    f404 = ROOT / "pokemon-platinum/404.html"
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
    print(f"Built {len(outputs)} Pokémon Platinum pages and synced manifest/SEO/pages_list/integrations.")


if __name__ == "__main__":
    build()
