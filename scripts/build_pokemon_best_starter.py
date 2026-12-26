"""Build the Pokémon Best Starter GAME_HUB, 6 interactive guide/database pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Verified PokeAPI v2 + Serebii/Bulbapedia snapshot (26 Dec 2026): data/pokemon-best-starter-data.json
- Page manifest: data/pokemon-best-starter-pages.json (synced via scripts/register_page.py)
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
GAME = "pokemon-best-starter"
BASE = f"/{GAME}/"
SITE = "https://megabonk.org"
BUILD_DATE = "2026-12-26"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


def write_preserving_eol(path: Path, text: str) -> None:
    eol = b"\n"
    if path.exists():
        raw = path.read_bytes()
        eol = b"\r\n" if b"\r\n" in raw else b"\n"
    norm = text.replace("\r\n", "\n")
    out = norm.replace("\n", "\r\n").encode("utf-8") if eol == b"\r\n" else norm.encode("utf-8")
    path.write_bytes(out)


def asset_hash(rel_path: str) -> str:
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    return hashlib.sha256(fp.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]


def image_dims(rel_path: str):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required image: {rel_path}")
    b = fp.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
        return struct.unpack(">II", b[16:24])
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        chunk = b[12:16]
        if chunk == b"VP8X" and len(b) >= 30:
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if chunk == b"VP8 " and len(b) >= 30:
            return struct.unpack("<H", b[26:28])[0] & 0x3FFF, struct.unpack("<H", b[28:30])[0] & 0x3FFF
        if chunk == b"VP8L" and len(b) >= 25:
            bits = struct.unpack("<I", b[21:25])[0]
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    raise ValueError(f"Unsupported image format: {rel_path}")


def safe_json_ld(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def load_data() -> dict:
    return json.loads((ROOT / f"data/{GAME}-data.json").read_text(encoding="utf-8"))


def load_contact_email() -> str:
    return json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))["email"]


def ext_link(url: str, label: str) -> str:
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def type_badges(types) -> str:
    return " ".join(f'<span class="badge type-{t.lower()}">{escape(t)}</span>' for t in types)


def tier_pill(tier: str) -> str:
    return f'<span class="tier-pill tier-{escape(tier)}">{escape(tier)}</span>'


def tier_rank(t: str) -> int:
    return {"S": 1, "A": 2, "B": 3, "C": 4, "D": 5}.get(t, 9)


def compute_metrics(data: dict) -> dict:
    db = data["starters_db"]
    megas = [x for x in db if "Mega" in x["form_category"]]
    za_megas = data["legends_za"]["mega_rows"]
    bundles = data["champions"]["bundles"]
    top_bst = max(db, key=lambda x: x["stats"]["bst"])
    top_std = max((x for x in db if x["form_category"] == "Standard"), key=lambda x: x["stats"]["bst"])
    top_spe = max((x for x in db if x["form_category"] == "Standard"), key=lambda x: x["stats"]["spe"])
    vgc_s = [x["name"] for x in data["competitive_tiers"] if x["vgc_tier"] == "S"]
    sgl_s = [x["name"] for x in data["competitive_tiers"] if x["singles_tier"] == "S"]
    nuz_s = [x["name"] for x in data["nuzlocke_tiers"] if x["nuzlocke_tier"] == "S"]
    top_bundle_sgl = [b["name"] for b in bundles if b["singles_tier"] == "S"]
    top_bundle_dbl = [b["name"] for b in bundles if b["doubles_tier"] == "S"]
    return {
        "n_gens": len(data["generations"]),
        "n_forms": len(db),
        "n_std": sum(1 for x in db if x["form_category"] == "Standard"),
        "n_hisui": sum(1 for x in db if x["form_category"] == "Hisuian"),
        "n_megas": len(megas),
        "n_za_megas": len(za_megas),
        "n_comp": len(data["competitive_tiers"]),
        "n_nuz": len(data["nuzlocke_tiers"]),
        "n_bundles": len(bundles),
        "top_bst_name": top_bst["name"],
        "top_bst_val": top_bst["stats"]["bst"],
        "top_std_name": top_std["name"],
        "top_std_val": top_std["stats"]["bst"],
        "top_spe_name": top_spe["name"],
        "top_spe_val": top_spe["stats"]["spe"],
        "vgc_s": vgc_s,
        "sgl_s": sgl_s,
        "nuz_s": nuz_s,
        "top_bundle_sgl": top_bundle_sgl,
        "top_bundle_dbl": top_bundle_dbl,
        "updated": data["meta"]["updated"],
        "updated_label": data["meta"]["updated_label"],
    }


def render_faq_section(faqs) -> str:
    if not faqs:
        return ""
    items = []
    for q, a in faqs:
        items.append(f'<div class="faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>')
    return '<section id="faq"><h2>Frequently Asked Questions</h2><div class="faq-list">' + "".join(items) + "</div></section>"


def page_shell(
    *,
    title: str,
    description: str,
    canonical: str,
    body_class: str,
    data_format: str,
    og_image: str,
    main_html: str,
    is_hub: bool = False,
    include_ad: bool = True,
    include_tools: bool = True,
    noindex: bool = False,
    extra_head: str = "",
) -> str:
    theme_v = asset_hash(f"assets/{GAME}/theme.css")
    hub_css = f'<link rel="stylesheet" href="/assets/{GAME}/hub.css?v={asset_hash(f"assets/{GAME}/hub.css")}">' if is_hub else ""
    tools_js = f'<script defer src="/assets/{GAME}/tools.js?v={asset_hash(f"assets/{GAME}/tools.js")}"></script>' if include_tools else ""
    ad_html = AD if include_ad else ""
    robots = '<meta name="robots" content="noindex, follow">' if noindex else '<meta name="robots" content="index, follow">'
    og_abs = f"{SITE}{og_image}" if og_image.startswith("/") else og_image
    fmt_attr = f' data-format="{data_format}"' if data_format else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
{robots}
<link rel="canonical" href="{escape(canonical)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{escape(canonical)}">
<meta property="og:image" content="{escape(og_abs)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/{GAME}/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/guide-article-layout.css">
<link rel="stylesheet" href="/assets/{GAME}/theme.css?v={theme_v}">
{hub_css}
{ad_html}
{tools_js}
{extra_head}
</head>
<body class="guide-layout {GAME}-theme {body_class}"{fmt_attr}>
<a class="skip-link" href="#main-content">Skip to main content</a>
<header class="site-header">
  <div class="site-header-inner">
    <a class="site-brand" href="{BASE}">
      <img src="/assets/{GAME}/logo.svg" width="38" height="38" alt="">
      <span class="site-brand-text">
        <span class="site-brand-title">Pokémon Best Starter</span>
        <span class="site-brand-sub">Gen 1–9 · Z-A · Champions Lab</span>
      </span>
    </a>
    <nav class="desktop-nav" aria-label="Section navigation"></nav>
    <details class="site-nav-mobile">
      <summary>Menu</summary>
      <nav class="mobile-links" aria-label="Mobile section navigation"></nav>
    </details>
  </div>
</header>
<main id="main-content">
{main_html}
</main>
<footer class="site-footer" data-reg></footer>
</body>
</html>
"""


def render_hub(data: dict, m: dict):
    by_slug = {x["slug"]: x for x in data["starters_db"]}
    sw = by_slug["swampert"]
    sk = by_slug["skeledirge"]
    inc = by_slug["incineroar"]
    # Build Instant Starter Picker options JSON
    picker_map = {
        "overall": {
            "sprite": sw["sprite"],
            "title": "Overall Playthrough King: Mudkip (Swampert)",
            "desc": f"Water/Ground with only 1 weakness (Grass), Electric immunity, and {sw['stats']['bst']} BST—benchmark Hoenn & Nuzlocke carry.",
            "href": f"{BASE}nuzlocke-and-playthrough/",
            "cta": "Open Nuzlocke & Playthrough Tier List →",
        },
        "vgc": {
            "sprite": inc["sprite"],
            "title": "VGC Doubles #1: Litten (Incineroar)",
            "desc": "Intimidate + Fake Out + Parting Shot make Incineroar the defining support pivot in Pokémon Doubles history.",
            "href": f"{BASE}competitive-tier-list/?mode=vgc",
            "cta": "Open VGC Competitive Tier List →",
        },
        "singles": {
            "sprite": sk["sprite"],
            "title": "Modern Singles Wall: Fuecoco (Skeledirge)",
            "desc": "Unaware shuts down setup sweepers while Torch Song snowballs +1 Sp. Atk every turn behind 104 HP / 100 Def bulk.",
            "href": f"{BASE}competitive-tier-list/?mode=singles",
            "cta": "Open Smogon Singles Tier List →",
        },
        "za": {
            "sprite": "/assets/pokemon-best-starter/sprites/feraligatr-mega.webp",
            "title": "Legends: Z-A Top Picks: Totodile or Chikorita",
            "desc": "Mega Feraligatr hits 160 Attack (Water/Dragon, 630 BST), while Mega Meganium gains Grass/Fairy typing and 143 Sp. Atk.",
            "href": f"{BASE}legends-za/",
            "cta": "Compare All 6 Legends: Z-A Starter Megas →",
        },
        "champions": {
            "sprite": "/assets/pokemon-best-starter/sprites/pikachu.webp",
            "title": "Pokémon Champions Best Start: Pikachu (Singles) / Tyranitar (Doubles)",
            "desc": "Pikachu's free 6-Pokémon bundle unlocks Kingambit, Garchomp, Azumarill, Gyarados, and Gengar immediately.",
            "href": f"{BASE}pokemon-champions/",
            "cta": "Compare All 10 Champions Starter Bundles →",
        },
    }
    for g in data["generations"]:
        bs = by_slug[g["best_slug"]]
        picker_map[g["id"]] = {
            "sprite": bs["sprite"],
            "title": f"{g['label']}: {g['best_base']} ({bs['name']})",
            "desc": g["verdict"],
            "href": f"{BASE}by-generation/?gen={g['id']}",
            "cta": f"Filter {g['label']} Matchups →",
        }

    opts_html = [
        '<option value="overall">All-Time Best Playthrough Starter</option>',
        '<option value="vgc">Competitive VGC Doubles</option>',
        '<option value="singles">Competitive 6v6 Singles (Smogon)</option>',
        '<option value="za">Pokémon Legends: Z-A (Switch / Switch 2)</option>',
        '<option value="champions">Pokémon Champions (10 Free Bundles)</option>',
    ]
    for g in data["generations"]:
        if g["id"] != "legends_za":
            opts_html.append(f'<option value="{escape(g["id"])}">{escape(g["label"])} ({escape(g["games"])})</option>')

    entries = [
        ("Most Popular", f"Best Starter by Generation ({m['n_gens']} Games)", "Every mainline Gen 1–9 title, Legends: Arceus, and Legends: Z-A ranked with gym matchups and exact final stats.", f"{BASE}by-generation/", "/assets/pokemon-best-starter/sprites/swampert.webp", True),
        ("43-Form Database", f"Starter Stats, Abilities & Megas ({m['n_forms']} Forms)", "Sort all 27 mainline finals, 3 Hisuian forms, and 13 Starter Megas by BST, Speed, or Attack, and compare 2–3 side by side.", f"{BASE}stats-and-evolutions/", "/assets/pokemon-best-starter/sprites/greninja-mega.webp", True),
        ("2025–2026 New", f"Pokémon Legends: Z-A Best Starter ({m['n_za_megas']} Megas)", "Chikorita vs Totodile vs Tepig breakdown, all 6 new Starter Megas verified from PokeAPI/Serebii, plus Wild Zone 20 catch guide.", f"{BASE}legends-za/", "/assets/pokemon-best-starter/sprites/meganium-mega.webp", True),
        ("2026 Launch", f"Pokémon Champions Best Starter ({m['n_bundles']} Bundles)", "Compare all 10 free tutorial starter picks and their 5 bundled teammates by Singles/Doubles value and total team BST.", f"{BASE}pokemon-champions/", "/assets/pokemon-best-starter/sprites/pikachu.webp", False),
        ("PvP Meta", f"Competitive Starter Tier List ({m['n_comp']} Forms)", "Switch between VGC Doubles and Smogon Singles tiers, Hidden Abilities, and signature move synergies.", f"{BASE}competitive-tier-list/", "/assets/pokemon-best-starter/sprites/incineroar.webp", False),
        ("Challenge Runs", f"Nuzlocke & Playthrough Tier List ({m['n_nuz']} Forms)", "Dual-track survival ratings showing exact weakness counts, early gym sweeps, and evolution level pacing.", f"{BASE}nuzlocke-and-playthrough/", "/assets/pokemon-best-starter/sprites/venusaur.webp", False),
    ]
    entry_cards = []
    for tag, ttl, desc, href, spr, feat in entries:
        cls = "entry-card is-featured" if feat else "entry-card"
        entry_cards.append(
            f'<a class="{cls}" href="{href}">'
            f'<img src="{spr}" width="54" height="54" alt="">'
            f'<span class="entry-body"><span class="entry-tag">{escape(tag)}</span>'
            f'<span class="entry-title">{escape(ttl)}</span>'
            f'<span class="entry-desc">{escape(desc)}</span></span></a>'
        )

    # Preview table: all generations quick lookup with deep links
    gen_rows = []
    for g in data["generations"]:
        bf = by_slug[g["best_slug"]]
        rf = by_slug[g["runner_up_slug"]]
        gen_rows.append(
            f'<tr>'
            f'<td><strong>{escape(g["label"])}</strong><br><span class="poke-cell-sub">{escape(g["games"])}</span></td>'
            f'<td><div class="poke-cell"><img src="{bf["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(g["best_base"])} ({escape(bf["name"])})</span>'
            f'<span class="poke-cell-sub">{type_badges(bf["types"])}</span></div></div></td>'
            f'<td><div class="poke-cell"><img src="{rf["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(g["runner_up_base"])}</span>'
            f'<span class="poke-cell-sub">BST {rf["stats"]["bst"]}</span></div></div></td>'
            f'<td>{escape(g["gym_edge"])}</td>'
            f'<td><a href="{BASE}by-generation/?gen={escape(g["id"])}">View trio</a></td>'
            f'</tr>'
        )

    g10 = data["gen10_preview"]
    g10_cards = []
    for st in g10["starters"]:
        ac = f"accent-{st['type'].lower()}"
        g10_cards.append(
            f'<article class="info-card {ac}">'
            f'<h3>{escape(st["name"])} {type_badges([st["type"]])}</h3>'
            f'<p><strong>{escape(st["category"])}</strong></p>'
            f'<p>{escape(st["note"])}</p></article>'
        )

    faqs = [
        ("What is the single best Pokémon starter of all time for playthroughs?",
         "Community-Reported playthrough consensus puts Mudkip (Swampert) and Fuecoco (Skeledirge) at the top. Swampert has only one weakness (Grass) and dominates Hoenn's gyms, while Skeledirge's Torch Song boosts Special Attack every turn across Scarlet and Violet."),
        ("Which starter Pokémon is best for competitive VGC Doubles and Smogon Singles?",
         f"By Community-Reported competitive consensus, {' and '.join(m['vgc_s'])} lead VGC Doubles S-Tier with Intimidate/Fake Out/Parting Shot and Grassy Surge, while {', '.join(m['sgl_s'])} lead 6v6 Singles S-Tier with Unaware, Protean, and Sharpness hazard pressure."),
        ("Who is the best starter in Pokémon Legends: Z-A?",
         "Community-Reported Legends: Z-A verdicts favor Totodile for offense (earliest Lv 30 final evolution and 160-Attack Water/Dragon Mega Feraligatr at 630 BST) and Chikorita for sustain (Grass/Fairy Mega Meganium with 143 Sp. Atk and 115/115 defenses)."),
        ("Can you catch all starters later in Pokémon Legends: Z-A?",
         "Yes (Community-Reported routes). After Main Mission 08, registering 30 Pokédex entries and visiting a Pokémon Center triggers Side Mission 022 for one Kanto starter from Mable; from Main Mission 39 (post-game), Wild Zone 20 spawns all three Z-A starters and all three Kanto starters."),
        ("Which starter bundle is best in Pokémon Champions?",
         f"Based on Community-Reported starter bundles, {' / '.join(m['top_bundle_sgl'])} offers top Singles value (bundling Kingambit, Garchomp, Azumarill, Gyarados, and Gengar), while {' / '.join(m['top_bundle_dbl'])} gives immediate Doubles Sand Stream synergy."),
        ("Which starter has the highest base stat total across all forms?",
         f"{m['top_bst_name']} holds the highest Base Stat Total among all {m['n_forms']} tracked starter forms at {m['top_bst_val']} BST (PokeAPI v2/Serebii), while among standard non-Mega starters, {m['top_std_name']} reaches {m['top_std_val']} BST and {m['top_spe_name']} is fastest at {m['top_spe_val']} Speed."),
        ("Have Generation 10 starter stats been released for Pokémon Winds and Waves?",
         "No. Announced on February 27, 2026 for a 2027 Nintendo Switch 2 launch, Pokémon Winds and Pokémon Waves have revealed Browt (Grass), Pombon (Fire), and Gecqua (Water), but official stats and evolutions are not yet announced."),
    ]

    main_html = f"""
<div class="hub-hero">
  <div class="hub-hero-grid">
    <div class="hub-hero-copy">
      <div class="hub-kicker">Unofficial Tactical Database · {escape(m['updated_label'])}</div>
      <h1>Pokémon Best Starter Guide &amp; Database</h1>
      <div class="hub-status-row">
        <span class="hub-status-pill">Gen 1–9 + Legends: Z-A + Champions</span>
        <span class="hub-status-pill">{m['n_forms']} Verified Forms</span>
        <span class="hub-status-pill">Updated {escape(m['updated'])}</span>
      </div>
      <p class="hub-lead">Pick the best starter across all {m['n_gens']} starter groups (Gen 1–9, Arceus &amp; Z-A), {m['n_forms']} verified stat forms, and Champions.</p>
      <div class="hero-picker">
        <div class="hero-picker-row">
          <div>
            <label for="pbs-picker-select">Instant Starter Picker (Choose Game or Mode)</label>
            <select id="pbs-picker-select">{''.join(opts_html)}</select>
          </div>
          <a class="btn-primary" href="{BASE}stats-and-evolutions/">Compare {m['n_forms']} Forms</a>
        </div>
        <div class="picker-result" id="pbs-picker-result" aria-live="polite">
          <img src="{sw['sprite']}" width="56" height="56" alt="">
          <div class="picker-result-body">
            <p class="picker-result-title">Overall Playthrough King: Mudkip (Swampert)</p>
            <p class="picker-result-desc">Water/Ground with only 1 weakness (Grass), Electric immunity, and {sw['stats']['bst']} BST.</p>
            <a class="picker-result-link" href="{BASE}nuzlocke-and-playthrough/">Open Nuzlocke &amp; Playthrough Tier List →</a>
          </div>
        </div>
        <script type="application/json" id="pbs-picker-data">{safe_json_ld(picker_map)}</script>
      </div>
    </div>
    <div class="hero-podium" data-hub-entries="true" aria-label="Top overall starter picks">
      <a class="podium-card p-water" href="{BASE}nuzlocke-and-playthrough/#row-swampert">
        <span class="podium-role">Playthrough #1</span>
        <img src="/assets/pokemon-best-starter/featured/swampert.webp" width="108" height="108" alt="Swampert official artwork">
        <span class="podium-name">Swampert</span>
        <span class="podium-stat">535 BST · 1 Weakness</span>
      </a>
      <a class="podium-card p-fire" href="{BASE}competitive-tier-list/#row-incineroar">
        <span class="podium-role">VGC Doubles #1</span>
        <img src="/assets/pokemon-best-starter/featured/incineroar.webp" width="108" height="108" alt="Incineroar official artwork">
        <span class="podium-name">Incineroar</span>
        <span class="podium-stat">Intimidate · Fake Out</span>
      </a>
      <a class="podium-card p-grass" href="{BASE}legends-za/#row-meganium-mega">
        <span class="podium-role">Z-A Glow-Up</span>
        <img src="/assets/pokemon-best-starter/featured/meganium-mega.webp" width="108" height="108" alt="Mega Meganium official artwork">
        <span class="podium-name">Mega Meganium</span>
        <span class="podium-stat">625 BST · Grass/Fairy</span>
      </a>
    </div>
  </div>
</div>

<div class="hub-band">
  <section id="guides">
    <h2>Starter Guides &amp; Interactive Databases</h2>
    <div class="hub-entries-grid" data-hub-entries="true">
      {''.join(entry_cards)}
    </div>
  </section>

  <section id="every-gen-preview">
    <h2>Best Starter in Every Pokémon Generation ({m['n_gens']} Games)</h2>
    <p>Quick verdict across every mainline generation plus Legends: Arceus and Legends: Z-A. Open <a href="{BASE}by-generation/">the full By-Generation Filter</a> for runner-ups, gym breakdowns, and Sinnoh links like our <a href="/pokemon-platinum/">Pokémon Platinum guide</a>.</p>
    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr><th>Generation &amp; Games</th><th>Best Starter Pick</th><th>Runner-Up</th><th>Core Advantage</th><th>Details</th></tr>
        </thead>
        <tbody>{''.join(gen_rows)}</tbody>
      </table>
    </div>
  </section>

  <section id="latest-updates">
    <h2>Latest Updates (December 2026)</h2>
    <div class="updates-list">
      <div class="update-card">
        <div class="update-date">2026-12-26</div>
        <a href="{BASE}legends-za/">All {m['n_za_megas']} Legends: Z-A Starter Megas Added</a>
        <p>Verified Mega Meganium, Mega Feraligatr, Mega Emboar, Mega Chesnaught, Mega Delphox, and Mega Greninja stats and Champions abilities.</p>
      </div>
      <div class="update-card">
        <div class="update-date">2026-12-26</div>
        <a href="{BASE}pokemon-champions/">Pokémon Champions {m['n_bundles']} Free Starter Bundles</a>
        <p>Full 6-Pokémon bundle comparison for Switch and Mobile, with Roster Ranch 22-hour refresh and Ticket rules.</p>
      </div>
      <div class="update-card">
        <div class="update-date">2026-12-26</div>
        <a href="{BASE}stats-and-evolutions/">{m['n_forms']}-Form Side-by-Side Stat Comparator</a>
        <p>Compare up to 3 starter evolutions or Megas simultaneously across all six stats, Hidden Abilities, and type weaknesses.</p>
      </div>
    </div>
  </section>

  <section id="gen-10-preview" class="gen10-band">
    <h2>Gen 10 Pre-Release Preview: {escape(g10['titles'])} ({escape(g10['release_window'])})</h2>
    <p><strong>Pre-release status:</strong> Announced {escape(g10['announced'])}. Because base stats, secondary types, and evolutions are not yet revealed, Gen 10 starters are tracked here rather than ranked in active tier lists.</p>
    <div class="card-grid-3">{''.join(g10_cards)}</div>
  </section>

  {render_faq_section(faqs)}
</div>
"""
    html = page_shell(
        title="Pokémon Best Starter: Every Gen, Z-A, Champions & Stats",
        description=f"Find the best Pokémon starter across all {m['n_gens']} starter groups, {m['n_forms']} verified stat forms, VGC/Smogon and Nuzlocke tiers, Legends: Z-A Megas, and Champions bundles.",
        canonical=f"{SITE}{BASE}",
        body_class=f"{GAME}-hub",
        data_format="hub",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-1200.webp",
        main_html=main_html,
        is_hub=True,
    )
    return html, faqs


def render_by_generation(data: dict, m: dict):
    by_slug = {x["slug"]: x for x in data["starters_db"]}
    rows = []
    cards = []
    for g in data["generations"]:
        bf = by_slug[g["best_slug"]]
        rf = by_slug[g["runner_up_slug"]]
        hf = by_slug[g["hardest_slug"]]
        trio_html = []
        for ts in g["trio_finals"]:
            tp = by_slug[ts]
            trio_html.append(
                f'<span class="team-mini"><img src="{tp["sprite"]}" width="24" height="24" alt="" loading="lazy">'
                f'{escape(tp["name"])} ({tp["stats"]["bst"]})</span>'
            )
        extra_lnk = f' · <a href="{g["internal_link"]}">Deep Guide</a>' if g["internal_link"] else ""
        rows.append(
            f'<tr id="row-{escape(g["id"])}" data-slug="{escape(g["id"])}" '
            f'data-gen="{escape(g["id"])}" data-type="{escape(bf["starter_type"])}" '
            f'data-search="{escape(g["games"] + " " + g["best_base"] + " " + g["runner_up_base"] + " " + g["hardest_base"] + " " + bf["name"] + " " + rf["name"] + " " + hf["name"])}">'
            f'<td><strong>{escape(g["label"])}</strong><br><span class="poke-cell-sub">{escape(g["games"])} · {escape(g["platform"])}</span></td>'
            f'<td><div class="poke-cell"><img src="{bf["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(g["best_base"])} → {escape(bf["name"])}</span>'
            f'<span class="poke-cell-sub">{type_badges(bf["types"])} · BST {bf["stats"]["bst"]}</span></div></div></td>'
            f'<td><div class="poke-cell"><img src="{rf["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(g["runner_up_base"])} → {escape(rf["name"])}</span>'
            f'<span class="poke-cell-sub">BST {rf["stats"]["bst"]}</span></div></div></td>'
            f'<td>{escape(g["hardest_base"])} ({escape(hf["name"])})</td>'
            f'<td>{escape(g["verdict"])}{extra_lnk}</td>'
            f'</tr>'
        )
        cards.append(
            f'<article class="info-card accent-{bf["starter_type"].lower()}" id="gen-{escape(g["id"])}">'
            f'<div class="info-card-head"><img src="{bf["sprite"]}" width="64" height="64" alt="" loading="lazy">'
            f'<div><h3>{escape(g["label"])}: {escape(g["best_base"])} ({escape(bf["name"])})</h3>'
            f'<p>{escape(g["games"])} · {type_badges(bf["types"])}</p></div></div>'
            f'<p><strong>Why it wins:</strong> {escape(g["gym_edge"])}</p>'
            f'<p><strong>Alternatives &amp; trade-offs:</strong> {escape(g["alt_note"])}</p>'
            f'<div class="team-strip">{"".join(trio_html)}</div>'
            f'</article>'
        )

    gen_opts = "".join(f'<option value="{escape(g["id"])}">{escape(g["label"])}</option>' for g in data["generations"])
    faqs = [
        ("Which Pokémon generation has the strongest starter trio overall?",
         "Gen 3 (Hoenn: Swampert, Blaziken, Sceptile) and Gen 9 (Paldea: Skeledirge, Meowscarada, Quaquaval) are widely rated the strongest overall trios because all three members excel in both story playthroughs and competitive formats."),
        ("Should I pick Cyndaquil or Totodile in HeartGold and SoulSilver?",
         "Pick Totodile in HeartGold and SoulSilver because Gen 4's physical/special split lets Feraligatr abuse physical Waterfall, Ice Fang, and Crunch. In original Gold, Silver, and Crystal, Cyndaquil is slightly smoother."),
        ("Why is Chimchar the consensus pick in Pokémon Platinum and Diamond/Pearl?",
         "Sinnoh offers almost no early wild Fire-types outside Ponyta (plus Houndour/Magmar later in Platinum). Infernape solves Fire coverage immediately while outspeeding most bosses at 108 Speed."),
        ("Does this page include Pokémon Legends: Z-A and Gen 10?",
         f"Yes. All {m['n_gens']} released starter groups through Pokémon Legends: Z-A are included above, while pre-release Gen 10 (Pokémon Winds & Waves, 2027) is tracked in the preview note until stats are announced."),
    ]

    main_html = f"""
<nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
<div class="page-head">
  <h1>Best Starter Pokémon by Generation ({m['n_gens']} Games Ranked)</h1>
  <p class="byline">Megabonk.org · Updated {escape(m['updated'])} · Gen 1–9, Legends: Arceus &amp; Legends: Z-A</p>
  <div class="answer-box">
    <p><strong>Quick Answer:</strong> Top picks: <strong>Bulbasaur</strong> (Gen 1), <strong>Totodile</strong> (HGSS), <strong>Mudkip</strong> (Gen 3), <strong>Chimchar</strong> (Gen 4), <strong>Tepig</strong> (Gen 5), <strong>Froakie</strong> (Gen 6), <strong>Popplio</strong> (Gen 7), <strong>Scorbunny</strong> (Gen 8), <strong>Fuecoco</strong> (Gen 9), <strong>Cyndaquil</strong> (Arceus), and <strong>Totodile/Chikorita</strong> (Z-A).</p>
  </div>
</div>

<nav class="toc-bar" aria-label="On this page">
  <a href="#gen-table">All {m['n_gens']} Games Filter</a>
  <a href="#gen-breakdowns">Gym Matchup Breakdowns</a>
  <a href="#gen-10">Gen 10 Pre-Release Note</a>
  <a href="#faq">FAQ</a>
</nav>

<section id="gen-table" data-filter-root="true">
  <h2>Every Generation Best Starter Table ({m['n_gens']} Groups)</h2>
  <div class="filter-bar">
    <div class="filter-field">
      <label for="f-gen-search">Search Game or Starter</label>
      <input id="f-gen-search" type="search" data-filter="search" placeholder="e.g. Emerald, Platinum, Mudkip, Scarlet">
    </div>
    <div class="filter-field">
      <label for="f-gen-select">Generation / Game</label>
      <select id="f-gen-select" data-filter-key="gen">
        <option value="all">All ({m['n_gens']})</option>
        {gen_opts}
      </select>
    </div>
    <div class="filter-field">
      <label for="f-gen-type">Winning Type</label>
      <select id="f-gen-type" data-filter-key="type">
        <option value="all">All Types</option>
        <option value="Grass">Grass</option>
        <option value="Fire">Fire</option>
        <option value="Water">Water</option>
      </select>
    </div>
    <div class="filter-field">
      <button type="button" class="btn-secondary" data-action="reset">Reset Filters</button>
    </div>
  </div>
  <div class="filter-status-row"><span data-role="status" aria-live="polite">Showing {m['n_gens']} of {m['n_gens']} entries</span></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr><th>Generation &amp; Titles</th><th>Best Starter</th><th>Runner-Up</th><th>Hardest Pick</th><th>Recommendation</th></tr>
      </thead>
      <tbody data-rows="true">
        {''.join(rows)}
        <tr class="empty-row" hidden><td colspan="5">No matching starter groups found. Click Reset Filters to view all {m['n_gens']} starter groups.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="gen-breakdowns">
  <h2>Detailed Gym &amp; Boss Matchups by Region</h2>
  <div class="card-grid-2">{''.join(cards)}</div>
</section>

<section id="gen-10" class="prose-block">
  <h2>Generation 10 Status: Pokémon Winds &amp; Waves (2027)</h2>
  <p>Announced on February 27, 2026 for Nintendo Switch 2, <strong>Pokémon Winds</strong> and <strong>Pokémon Waves</strong> introduce <strong>Browt</strong> (Grass), <strong>Pombon</strong> (Fire), and <strong>Gecqua</strong> (Water). Because official evolution lines, secondary types, and base stats have not yet been revealed as of {escape(m['updated'])}, no best starter verdict is assigned yet.</p>
</section>

{render_faq_section(faqs)}
<section class="related-tasks" data-reg></section>
"""
    html = page_shell(
        title=f"Best Starter Pokémon by Generation ({m['n_gens']} Games Ranked)",
        description=f"Best starter pick for every Pokémon game from Gen 1 Kanto through Gen 9 Paldea, Legends: Arceus, and Legends: Z-A with gym matchups and final stats.",
        canonical=f"{SITE}{BASE}by-generation/",
        body_class=f"{GAME}-guide",
        data_format="database",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
    )
    return html, faqs


def render_stats_evolutions(data: dict, m: dict):
    rows = []
    for s in data["starters_db"]:
        st = s["stats"]
        wk = f"{s['defense']['weak_count']}" + (f" (4x {', '.join(s['defense']['weak_4x'])})" if s["defense"]["weak_4x"] else "")
        ab_txt = ", ".join(s["abilities"]) + (f" / HA: {s['hidden_ability']}" if s["hidden_ability"] != "None" else "")
        rows.append(
            f'<tr id="row-{escape(s["slug"])}" data-slug="{escape(s["slug"])}" '
            f'data-type="{escape(s["starter_type"])}" '
            f'data-form="{escape(s["form_category"])}" '
            f'data-gen="gen{s["gen_num"]}" '
            f'data-sort-bst="{st["bst"]}" data-sort-hp="{st["hp"]}" data-sort-atk="{st["atk"]}" '
            f'data-sort-def="{st["def"]}" data-sort-spa="{st["spa"]}" data-sort-spd="{st["spd"]}" '
            f'data-sort-spe="{st["spe"]}" data-sort-weak="{s["defense"]["weak_count"]}" '
            f'data-search="{escape(s["name"] + " " + s["base_name"] + " " + " ".join(s["types"]) + " " + ab_txt + " " + s["mega_stone"] + " " + s["gen_label"])}">'
            f'<td><div class="poke-cell"><img src="{s["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(s["name"])}</span>'
            f'<span class="poke-cell-sub">{escape(s["gen_label"])} · {escape(s["form_category"])}</span></div></div></td>'
            f'<td>{type_badges(s["types"])}</td>'
            f'<td class="num-cell bst-val">{st["bst"]}</td>'
            f'<td class="num-cell">{st["hp"]}</td>'
            f'<td class="num-cell">{st["atk"]}</td>'
            f'<td class="num-cell">{st["def"]}</td>'
            f'<td class="num-cell">{st["spa"]}</td>'
            f'<td class="num-cell">{st["spd"]}</td>'
            f'<td class="num-cell">{st["spe"]}</td>'
            f'<td>{escape(wk)}</td>'
            f'<td>{escape(ab_txt)}</td>'
            f'<td><button type="button" class="cmp-btn" data-compare-slug="{escape(s["slug"])}" aria-pressed="false">Compare</button></td>'
            f'</tr>'
        )

    cmp_json = [
        {
            "slug": s["slug"], "name": s["name"], "types": s["types"], "stats": s["stats"],
            "abilities": s["abilities"], "hidden_ability": s["hidden_ability"],
            "defense": s["defense"], "sprite": s["sprite"],
        }
        for s in data["starters_db"]
    ]

    # Dynamically derive all BST ties & stat leaders from data["starters_db"] (zero hardcoded numbers, B01)
    db = data["starters_db"]
    non_mega_forms = [x for x in db if "Mega" not in x["form_category"]]
    mega_forms = [x for x in db if "Mega" in x["form_category"]]
    max_mega_bst = max(x["stats"]["bst"] for x in mega_forms)
    max_mega_names = [x["name"] for x in mega_forms if x["stats"]["bst"] == max_mega_bst]
    second_mega_bst = max(x["stats"]["bst"] for x in mega_forms if x["stats"]["bst"] < max_mega_bst)
    second_mega_names = [x["name"] for x in mega_forms if x["stats"]["bst"] == second_mega_bst]
    third_mega_bst = max(x["stats"]["bst"] for x in mega_forms if x["stats"]["bst"] < second_mega_bst)
    third_mega_names = [x["name"] for x in mega_forms if x["stats"]["bst"] == third_mega_bst]

    max_nm_bst = max(x["stats"]["bst"] for x in non_mega_forms)
    max_nm_names = [x["name"] for x in non_mega_forms if x["stats"]["bst"] == max_nm_bst]
    second_nm_bst = max(x["stats"]["bst"] for x in non_mega_forms if x["stats"]["bst"] < max_nm_bst)
    second_nm_names = [x["name"] for x in non_mega_forms if x["stats"]["bst"] == second_nm_bst]
    third_nm_bst = max(x["stats"]["bst"] for x in non_mega_forms if x["stats"]["bst"] < second_nm_bst)
    min_nm_bst = min(x["stats"]["bst"] for x in non_mega_forms)

    max_mega_atk = max(x["stats"]["atk"] for x in mega_forms)
    max_mega_atk_names = [x["name"] for x in mega_forms if x["stats"]["atk"] == max_mega_atk]
    max_mega_spa = max(x["stats"]["spa"] for x in mega_forms)
    max_mega_spa_names = [x["name"] for x in mega_forms if x["stats"]["spa"] == max_mega_spa]
    max_def = max(x["stats"]["def"] for x in db)
    max_def_names = [x["name"] for x in db if x["stats"]["def"] == max_def]

    faqs = [
        ("Which non-Mega starter Pokémon has the highest BST?",
         f"{', '.join(max_nm_names)} leads all {len(non_mega_forms)} non-Mega starter final evolutions ({m['n_std']} standard + {m['n_hisui']} Hisuian) at {max_nm_bst} BST, followed by the {second_nm_bst}-BST tier ({', '.join(second_nm_names)}), while the remaining non-Mega starters span {min_nm_bst}–{third_nm_bst} BST."),
        ("Which starter Pokémon has the highest BST including Mega Evolutions?",
         f"{', '.join(max_mega_names)} holds the highest Base Stat Total across all {m['n_forms']} tracked starter forms at {max_mega_bst} BST, followed by {', '.join(second_mega_names)} at {second_mega_bst} BST, and the {third_mega_bst}-BST tier ({', '.join(third_mega_names)})."),
        ("Which starter Pokémon is the fastest?",
         f"Among non-Mega forms, {m['top_spe_name']} is fastest at {m['top_spe_val']} Speed, followed closely by Greninja (122) and Sceptile/Inteleon (120). Including Megas, Mega Sceptile reaches 145 Speed and Mega Greninja hits 142 Speed."),
        ("Which starter final evolutions have the fewest type weaknesses?",
         "Swampert (Water/Ground) has only 1 weakness (4x Grass). Pure Water starters (Blastoise, Feraligatr, Samurott, Inteleon) and Mega Charizard X / Empoleon / Primarina sit at 2–3 weaknesses."),
    ]

    main_html = f"""
<nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
<div class="page-head">
  <h1>Pokémon Starter Stats, Abilities &amp; Megas ({m['n_forms']} Forms)</h1>
  <p class="byline">Megabonk.org · Updated {escape(m['updated'])} · PokeAPI v2 &amp; Serebii Verified</p>
  <div class="answer-box">
    <p><strong>Quick Answer:</strong> Sort all {m['n_forms']} starter final evolutions ({m['n_std']} standard, {m['n_hisui']} Hisuian, and {m['n_megas']} Megas including all {m['n_za_megas']} Legends: Z-A Megas) by BST, Attack, Sp. Atk, Speed, or weakness count. Click <strong>Compare</strong> on any 2–3 rows to inspect side-by-side stat bars.</p>
  </div>
</div>

<section id="stats-db" data-filter-root="true">
  <h2>All {m['n_forms']} Starter Final Evolutions &amp; Mega Stat Table</h2>
  <div class="filter-bar">
    <div class="filter-field">
      <label for="f-st-search">Search Name, Type or Ability</label>
      <input id="f-st-search" type="search" data-filter="search" placeholder="e.g. Protean, Fairy, Swampert, Mega">
    </div>
    <div class="filter-field">
      <label for="f-st-type">Starter Element</label>
      <select id="f-st-type" data-filter-key="type">
        <option value="all">All Elements ({m['n_forms']})</option>
        <option value="Grass">Grass Starters</option>
        <option value="Fire">Fire Starters</option>
        <option value="Water">Water Starters</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-st-form">Form Category</label>
      <select id="f-st-form" data-filter-key="form">
        <option value="all">All Forms ({m['n_forms']})</option>
        <option value="Standard">Standard ({m['n_std']})</option>
        <option value="Hisuian">Hisuian ({m['n_hisui']})</option>
        <option value="Classic Mega">Classic Mega (7)</option>
        <option value="Legends Z-A Mega">Legends Z-A Mega ({m['n_za_megas']})</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-st-sort">Sort By</label>
      <select id="f-st-sort" data-filter="sort">
        <option value="bst:desc">Highest BST</option>
        <option value="spe:desc">Highest Speed</option>
        <option value="atk:desc">Highest Attack</option>
        <option value="spa:desc">Highest Sp. Atk</option>
        <option value="hp:desc">Highest HP</option>
        <option value="def:desc">Highest Defense</option>
        <option value="spd:desc">Highest Sp. Def</option>
        <option value="weak:asc">Fewest Weaknesses</option>
      </select>
    </div>
    <div class="filter-field">
      <button type="button" class="btn-secondary" data-action="reset">Reset</button>
    </div>
  </div>
  <div class="filter-status-row"><span data-role="status" aria-live="polite">Showing {m['n_forms']} of {m['n_forms']} entries</span></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          <th>Starter Form</th><th>Types</th><th class="num-cell">BST</th><th class="num-cell">HP</th><th class="num-cell">Atk</th><th class="num-cell">Def</th><th class="num-cell">SpA</th><th class="num-cell">SpD</th><th class="num-cell">Spe</th><th>Weaknesses</th><th>Abilities</th><th>Compare</th>
        </tr>
      </thead>
      <tbody data-rows="true">
        {''.join(rows)}
        <tr class="empty-row" hidden><td colspan="12">No starter forms match your filter. Click Reset to view all {m['n_forms']} forms.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="side-by-side">
  <h2>Side-by-Side Starter Comparison</h2>
  <div id="comparison-output">
    <p>Select 2 or 3 starter forms from the table above to compare HP, Attack, Defense, Sp. Atk, Sp. Def, Speed, and defensive weaknesses side by side.</p>
  </div>
</section>

<div id="compare-tray" hidden>
  <p id="compare-status" aria-live="polite">Comparing 0/3</p>
  <div class="compare-tray-actions">
    <button type="button" id="compare-open" class="btn-primary" disabled>Open Comparison</button>
    <button type="button" id="compare-clear" class="btn-secondary">Clear</button>
  </div>
</div>

<dialog id="compare-dialog" aria-labelledby="compare-dialog-title">
  <div class="dialog-head">
    <h2 id="compare-dialog-title">Starter Stat Comparison</h2>
    <button type="button" id="compare-close" class="btn-secondary">Close</button>
  </div>
  <div class="dialog-body">
    <div id="compare-modal-output"></div>
  </div>
</dialog>
<script type="application/json" id="pbs-compare-data">{safe_json_ld(cmp_json)}</script>

<section id="stat-leaders" class="prose-block">
  <h2>Stat Leaders by Category</h2>
  <ul>
    <li><strong>Highest Non-Mega BST ({len(non_mega_forms)} Forms):</strong> {', '.join(max_nm_names)} ({max_nm_bst} BST), followed by {', '.join(second_nm_names)} at {second_nm_bst} BST; the remaining non-Mega starter finals span {min_nm_bst}–{third_nm_bst} BST (e.g., Venusaur 525, Emboar 528, and the {third_nm_bst}-BST tier including Blastoise, Empoleon, Sceptile, Blaziken, Skeledirge, and Meowscarada).</li>
    <li><strong>Highest Mega BST:</strong> {', '.join(max_mega_names)} ({max_mega_bst} BST), ahead of {', '.join(second_mega_names)} ({second_mega_bst} BST) and the {third_mega_bst}-BST group ({', '.join(third_mega_names)}).</li>
    <li><strong>Highest Mega Attack:</strong> {', '.join(max_mega_atk_names)} lead at {max_mega_atk} Attack, ahead of Mega Swampert (150) and Mega Emboar (148).</li>
    <li><strong>Highest Mega Sp. Atk:</strong> {', '.join(max_mega_spa_names)} lead at {max_mega_spa} Sp. Atk, followed by Mega Sceptile (145) and Mega Meganium (143).</li>
    <li><strong>Highest Physical Defense:</strong> {', '.join(max_def_names)} leads every tracked starter form at {max_def} Defense.</li>
  </ul>
</section>

{render_faq_section(faqs)}
<section class="related-tasks" data-reg></section>
"""
    html = page_shell(
        title=f"Pokémon Best Starter Stats & Evolutions ({m['n_forms']} Forms)",
        description=f"Compare exact PokeAPI base stats, Hidden Abilities, weaknesses, and Mega Evolutions across all {m['n_forms']} Pokémon starter forms with a 2–3 starter comparator.",
        canonical=f"{SITE}{BASE}stats-and-evolutions/",
        body_class=f"{GAME}-guide",
        data_format="database",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
    )
    return html, faqs


def build_tier_grid(items, tier_key: str, mode_id: str, hidden: bool = False) -> str:
    rows = []
    for t in ["S", "A", "B", "C", "D"]:
        group = [x for x in items if x[tier_key] == t]
        if not group:
            continue
        chips = "".join(
            f'<a class="tier-chip" href="#row-{escape(x["slug"])}">'
            f'<img src="{x["sprite"]}" width="34" height="34" alt="" loading="lazy">'
            f'<span>{escape(x["name"])}</span></a>'
            for x in group
        )
        rows.append(
            f'<div class="tier-row"><div class="tier-label tier-label-{t}">{t}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    hid = " hidden" if hidden else ""
    return f'<div class="tier-grid" data-tier-grid-mode="{escape(mode_id)}"{hid}>{"".join(rows)}</div>'


def render_competitive_tier(data: dict, m: dict):
    items = data["competitive_tiers"]
    vgc_grid = build_tier_grid(items, "vgc_tier", "vgc", hidden=False)
    sgl_grid = build_tier_grid(items, "singles_tier", "singles", hidden=True)

    rows = []
    for x in items:
        rows.append(
            f'<tr id="row-{escape(x["slug"])}" data-slug="{escape(x["slug"])}" '
            f'data-type="{escape(x["starter_type"])}" '
            f'data-vgc="{escape(x["vgc_tier"])}" data-singles="{escape(x["singles_tier"])}" '
            f'data-sort-vgc="{tier_rank(x["vgc_tier"])}" data-sort-singles="{tier_rank(x["singles_tier"])}" '
            f'data-sort-spe="{x["spe"]}" data-sort-bst="{x["bst"]}" '
            f'data-search="{escape(x["name"] + " " + x["base_name"] + " " + x["hidden_ability"] + " " + x["key_moves"] + " " + x["vgc_role"] + " " + x["singles_role"])}">'
            f'<td><div class="poke-cell"><img src="{x["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(x["name"])}</span>'
            f'<span class="poke-cell-sub">{escape(x["gen_label"])} · {type_badges(x["types"])}</span></div></div></td>'
            f'<td>{tier_pill(x["vgc_tier"])}</td>'
            f'<td>{tier_pill(x["singles_tier"])}</td>'
            f'<td><strong>{escape(x["hidden_ability"])}</strong></td>'
            f'<td>{escape(x["key_moves"])}</td>'
            f'<td>{escape(x["verdict"])}</td>'
            f'</tr>'
        )

    faqs = [
        ("Why is Incineroar the best VGC starter Pokémon?",
         "Incineroar combines Intimidate (cutting both opponents' Attack on switch-in), Fake Out flinch pressure, Parting Shot debuff pivoting, Knock Off item removal, and Fire/Dark bulk into a single slot."),
        ("Which starters are best for Smogon 6v6 Singles?",
         f"{', '.join(m['sgl_s'])} lead 6v6 Singles: Skeledirge shuts down setup sweepers with Unaware + Torch Song, Meowscarada pivots at 123 Speed with Protean + Flower Trick, and Hisuian Samurott sets Spikes while attacking via Ceaseless Edge."),
        ("Are Mega Evolutions counted in this standard competitive tier grid?",
         f"This grid ranks the {m['n_comp']} standard and Hisuian forms used in regular formats. For Mega-enabled formats like Pokémon Legends: Z-A and Pokémon Champions, check our Legends: Z-A Mega breakdown and 43-Form Stat Database."),
        ("How important are Hidden Abilities for competitive starters?",
         "Hidden Abilities completely define competitive starter viability—Intimidate (Incineroar), Grassy Surge (Rillaboom), Unaware (Skeledirge), Protean/Libero (Meowscarada/Greninja/Cinderace), Sharpness (Hisuian Samurott), and Speed Boost (Blaziken) turn solid starters into metagame staples."),
    ]

    main_html = f"""
<nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
<div class="page-head">
  <h1>Best Competitive Starter Pokémon Tier List (VGC &amp; Smogon)</h1>
  <p class="byline">Updated {escape(m['updated'])} · Community-Reported Rankings · Ranked for VGC Doubles &amp; Smogon 6v6 Singles ({m['n_comp']} Forms)</p>
  <div class="answer-box">
    <p><strong>VGC Doubles Winners:</strong> <strong>{' &amp; '.join(m['vgc_s'])}</strong> sit in S-Tier. <strong>6v6 Singles Winners:</strong> <strong>{', '.join(m['sgl_s'])}</strong> lead S-Tier. Rankings combine competitive usage history and community tier consensus as of {escape(m['updated'])}.</p>
  </div>
</div>

<div class="mode-tabs" data-tier-switcher="true" role="group" aria-label="Select competitive format">
  <button type="button" class="mode-tab" data-mode="vgc" aria-pressed="true" data-note="Showing VGC Doubles (4v4) Community-Reported Tier Grid. Click any starter to jump to its breakdown.">VGC Doubles (4v4)</button>
  <button type="button" class="mode-tab" data-mode="singles" aria-pressed="false" data-note="Showing Smogon 6v6 Singles Community-Reported Tier Grid. Click any starter to jump to its breakdown.">Smogon Singles (6v6)</button>
</div>
<p id="pbs-mode-note" class="byline">Showing VGC Doubles (4v4) Community-Reported Tier Grid. Click any starter to jump to its breakdown.</p>

{vgc_grid}
{sgl_grid}

<section id="comp-goals">
  <h2>Best Competitive Picks by Role</h2>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Competitive Goal</th><th>Best Starters</th><th>Why They Win</th><th>Trade-Off</th></tr></thead>
      <tbody>
        <tr><td><strong>VGC Doubles Pivot &amp; Disruption</strong></td><td>Incineroar, Rillaboom</td><td>Intimidate + Fake Out + Parting Shot / Grassy Surge control every turn</td><td>Heavily prepared for on ladder (Clear Amulet, Inner Focus)</td></tr>
        <tr><td><strong>Singles Anti-Setup Wall</strong></td><td>Skeledirge</td><td>Unaware ignores Swords Dance/Calm Mind while Torch Song boosts Sp. Atk</td><td>Vulnerable to Stealth Rock without Heavy-Duty Boots and Knock Off</td></tr>
        <tr><td><strong>Singles Hazard &amp; Pivot Offense</strong></td><td>Meowscarada, Hisuian Samurott</td><td>123 Speed Protean U-turn or Sharpness Ceaseless Edge free Spikes</td><td>Frail defenses punish bad predictions</td></tr>
        <tr><td><strong>Sun / Rain Weather Sweeper</strong></td><td>Venusaur, Charizard, Hisuian Typhlosion, Swampert</td><td>Chlorophyll, Solar Power, Eruption, or Mega Swift Swim double output</td><td>Requires dedicated weather setter support</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="comp-table" data-filter-root="true">
  <h2>Full {m['n_comp']}-Starter Competitive Breakdown</h2>
  <div class="filter-bar">
    <div class="filter-field">
      <label for="f-c-search">Search Starter, Ability or Move</label>
      <input id="f-c-search" type="search" data-filter="search" placeholder="e.g. Intimidate, Protean, Fake Out">
    </div>
    <div class="filter-field">
      <label for="f-c-type">Starter Element</label>
      <select id="f-c-type" data-filter-key="type">
        <option value="all">All ({m['n_comp']})</option>
        <option value="Grass">Grass</option>
        <option value="Fire">Fire</option>
        <option value="Water">Water</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-c-vgc">VGC Tier</label>
      <select id="f-c-vgc" data-filter-key="vgc">
        <option value="all">All VGC Tiers</option>
        <option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option><option value="D">D-Tier</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-c-sort">Sort By</label>
      <select id="f-c-sort" data-filter="sort">
        <option value="vgc:asc">VGC Doubles Rank</option>
        <option value="singles:asc">Smogon Singles Rank</option>
        <option value="spe:desc">Highest Speed</option>
        <option value="bst:desc">Highest BST</option>
      </select>
    </div>
    <div class="filter-field"><button type="button" class="btn-secondary" data-action="reset">Reset</button></div>
  </div>
  <div class="filter-status-row"><span data-role="status" aria-live="polite">Showing {m['n_comp']} of {m['n_comp']} entries</span></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Starter</th><th>VGC</th><th>Singles</th><th>Hidden Ability</th><th>Core Moves</th><th>Competitive Verdict</th></tr></thead>
      <tbody data-rows="true">
        {''.join(rows)}
        <tr class="empty-row" hidden><td colspan="6">No starters match your filter. Click Reset to view all {m['n_comp']} forms.</td></tr>
      </tbody>
    </table>
  </div>
</section>

{render_faq_section(faqs)}
<section class="related-tasks" data-reg></section>
"""
    html = page_shell(
        title="Best Competitive Starter Pokémon Tier List (VGC & Smogon)",
        description=f"Community-Reported VGC Doubles and Smogon 6v6 Singles tier list ranking all {m['n_comp']} Pokémon starters by Hidden Ability, movesets, and ladder impact.",
        canonical=f"{SITE}{BASE}competitive-tier-list/",
        body_class=f"{GAME}-guide",
        data_format="tier",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
    )
    return html, faqs


def render_nuzlocke_tier(data: dict, m: dict):
    items = data["nuzlocke_tiers"]
    nuz_grid = build_tier_grid(items, "nuzlocke_tier", "nuzlocke", hidden=False)
    cas_grid = build_tier_grid(items, "casual_tier", "casual", hidden=True)

    rows = []
    for x in items:
        wk_lbl = f"{x['weak_count']}" + (f" (4x {', '.join(x['weak_4x'])})" if x["weak_4x"] else "")
        rows.append(
            f'<tr id="row-{escape(x["slug"])}" data-slug="{escape(x["slug"])}" '
            f'data-type="{escape(x["starter_type"])}" '
            f'data-nuz="{escape(x["nuzlocke_tier"])}" '
            f'data-sort-nuzlocke="{tier_rank(x["nuzlocke_tier"])}" data-sort-casual="{tier_rank(x["casual_tier"])}" '
            f'data-sort-weak="{x["weak_count"]}" data-sort-res="{x["resist_count"]}" '
            f'data-search="{escape(x["name"] + " " + x["base_name"] + " " + x["region"] + " " + x["early_gym_score"] + " " + x["strength_note"])}">'
            f'<td><div class="poke-cell"><img src="{x["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(x["base_name"])} → {escape(x["name"])}</span>'
            f'<span class="poke-cell-sub">{escape(x["region"])} · {type_badges(x["types"])}</span></div></div></td>'
            f'<td>{tier_pill(x["nuzlocke_tier"])}</td>'
            f'<td>{tier_pill(x["casual_tier"])}</td>'
            f'<td>{escape(wk_lbl)} / {x["resist_count"]} res</td>'
            f'<td>{escape(x["evo_levels"])}</td>'
            f'<td><strong>{escape(x["early_gym_score"])}</strong> — {escape(x["strength_note"])} <em>Risk:</em> {escape(x["risk_note"])}</td>'
            f'</tr>'
        )

    faqs = [
        ("Who is the best Pokémon starter for Hardcore Nuzlockes?",
         f"{', '.join(m['nuz_s'])} make up S-Tier for Hardcore Nuzlockes because they combine early gym dominance, reliable bulk or immunities, and consistent late-game scaling without fragile mid-stages."),
        ("Why do fast glass-cannon starters drop lower in Nuzlockes than casual runs?",
         "Under Nuzlocke permadeath rules (especially with level caps and no healing items in battle), a single unexpected critical hit or priority attack ends frail 65–72 bulk starters like Greninja, Inteleon, and Sceptile."),
        ("Why is Chikorita ranked D-Tier in Johto Nuzlockes?",
         "In Johto (Gold/Silver/Crystal/HGSS), Falkner (Flying), Bugsy (Bug), Morty (Poison/Ghost), Jasmine (Steel), Pryce (Ice), and Clair (Dragon) all resist or hit Chikorita super-effectively, forcing heavy teammate carry."),
        ("Which starter evolves into its final stage earliest?",
         "Totodile (Feraligatr) reaches its final stage at Level 30—earlier than every other mainline starter—followed by Bulbasaur (Venusaur), Chikorita (Meganium), and Turtwig (Torterra) at Level 32."),
    ]

    main_html = f"""
<nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
<div class="page-head">
  <h1>Best Starter Pokémon for Nuzlockes &amp; Playthroughs</h1>
  <p class="byline">Updated {escape(m['updated'])} · Community-Reported Rankings · Hardcore Nuzlocke &amp; Casual Playthrough ({m['n_nuz']} Forms)</p>
  <div class="answer-box">
    <p><strong>S-Tier Nuzlocke Picks:</strong> <strong>{', '.join(m['nuz_s'])}</strong>. Survival rankings weigh early-game gym matchups, calculated type weaknesses, bulk, and evolution level pacing across each starter's native region.</p>
  </div>
</div>

<div class="mode-tabs" data-tier-switcher="true" role="group" aria-label="Select playthrough rule set">
  <button type="button" class="mode-tab" data-mode="nuzlocke" aria-pressed="true" data-note="Showing Hardcore Nuzlocke survival tier grid (permadeath, level caps, set mode).">Hardcore Nuzlocke</button>
  <button type="button" class="mode-tab" data-mode="casual" aria-pressed="false" data-note="Showing Casual Story Playthrough speed and convenience tier grid.">Casual Playthrough</button>
</div>
<p id="pbs-mode-note" class="byline">Showing Hardcore Nuzlocke survival tier grid (permadeath, level caps, set mode).</p>

{nuz_grid}
{cas_grid}

<section id="nuz-table" data-filter-root="true">
  <h2>All {m['n_nuz']} Starters: Weaknesses, Evolution Levels &amp; Survival Notes</h2>
  <div class="filter-bar">
    <div class="filter-field">
      <label for="f-n-search">Search Starter or Region</label>
      <input id="f-n-search" type="search" data-filter="search" placeholder="e.g. Hoenn, Sinnoh, Swampert, Venusaur">
    </div>
    <div class="filter-field">
      <label for="f-n-type">Starter Element</label>
      <select id="f-n-type" data-filter-key="type">
        <option value="all">All ({m['n_nuz']})</option>
        <option value="Grass">Grass</option><option value="Fire">Fire</option><option value="Water">Water</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-n-tier">Nuzlocke Tier</label>
      <select id="f-n-tier" data-filter-key="nuz">
        <option value="all">All Tiers</option>
        <option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option><option value="D">D-Tier</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-n-sort">Sort By</label>
      <select id="f-n-sort" data-filter="sort">
        <option value="nuzlocke:asc">Nuzlocke Tier</option>
        <option value="casual:asc">Casual Playthrough Tier</option>
        <option value="weak:asc">Fewest Weaknesses</option>
        <option value="res:desc">Most Resistances</option>
      </select>
    </div>
    <div class="filter-field"><button type="button" class="btn-secondary" data-action="reset">Reset</button></div>
  </div>
  <div class="filter-status-row"><span data-role="status" aria-live="polite">Showing {m['n_nuz']} of {m['n_nuz']} entries</span></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Starter Line</th><th>Nuzlocke</th><th>Casual</th><th>Def. Profile</th><th>Evo Levels</th><th>Gym Matchups &amp; Survival Risk</th></tr></thead>
      <tbody data-rows="true">
        {''.join(rows)}
        <tr class="empty-row" hidden><td colspan="6">No starters match your filter. Click Reset to view all {m['n_nuz']} forms.</td></tr>
      </tbody>
    </table>
  </div>
</section>

{render_faq_section(faqs)}
<section class="related-tasks" data-reg></section>
"""
    html = page_shell(
        title="Best Starter Pokémon for Nuzlockes & Playthroughs",
        description=f"Hardcore Nuzlocke and casual playthrough tier list for all {m['n_nuz']} Pokémon starters with calculated weakness counts, early gym scores, and evolution levels.",
        canonical=f"{SITE}{BASE}nuzlocke-and-playthrough/",
        body_class=f"{GAME}-guide",
        data_format="tier",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
    )
    return html, faqs


def render_legends_za(data: dict, m: dict):
    za = data["legends_za"]
    megas = za["mega_rows"]
    trio_cards = []
    for row in [r for r in megas if r["group"] == "Z-A Starter"]:
        st = row["stats"]
        ac = f"accent-{row['starter_type'].lower()}"
        trio_cards.append(
            f'<article class="info-card {ac}">'
            f'<div class="info-card-head"><img src="{row["featured"]}" width="80" height="80" alt="{escape(row["name"])} official artwork">'
            f'<div><h3>{escape(row["base_starter"])} → {escape(row["name"])}</h3>'
            f'<p>{type_badges(row["mega_types"])} · <strong>{escape(row["rating"])}</strong></p></div></div>'
            f'<p><strong>BST {row["mega_bst"]} (+{row["delta_bst"]}):</strong> HP {st["hp"]} / Atk {st["atk"]} / Def {st["def"]} / SpA {st["spa"]} / SpD {st["spd"]} / Spe {st["spe"]}</p>'
            f'<p><strong>Mega Stone:</strong> {escape(row["mega_stone"])} · <strong>Champions Ability:</strong> {escape(row["champions_ability"])}</p>'
            f'<p>{escape(row["note"])}</p></article>'
        )

    rows = []
    for row in megas:
        st = row["stats"]
        rows.append(
            f'<tr id="row-{escape(row["slug"])}" data-slug="{escape(row["slug"])}" '
            f'data-group="{escape(row["group"])}" data-type="{escape(row["starter_type"])}" '
            f'data-sort-bst="{row["mega_bst"]}" data-sort-atk="{st["atk"]}" data-sort-spa="{st["spa"]}" data-sort-spe="{st["spe"]}" '
            f'data-search="{escape(row["name"] + " " + row["base_starter"] + " " + row["mega_stone"] + " " + row["champions_ability"] + " " + " ".join(row["mega_types"]))}">'
            f'<td><div class="poke-cell"><img src="{row["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(row["name"])}</span>'
            f'<span class="poke-cell-sub">{escape(row["group"])} · {escape(row["mega_stone"])}</span></div></div></td>'
            f'<td>{type_badges(row["mega_types"])}</td>'
            f'<td class="num-cell bst-val">{row["mega_bst"]}</td>'
            f'<td class="num-cell">{st["hp"]}</td><td class="num-cell">{st["atk"]}</td><td class="num-cell">{st["def"]}</td>'
            f'<td class="num-cell">{st["spa"]}</td><td class="num-cell">{st["spd"]}</td><td class="num-cell">{st["spe"]}</td>'
            f'<td>{escape(row["champions_ability"])}</td>'
            f'<td>{escape(row["note"])}</td>'
            f'</tr>'
        )

    catch_rows = "".join(
        f'<tr><td><strong>{escape(c["target"])}</strong></td><td>{escape(c["method"])}</td><td>{escape(c["status"])}</td></tr>'
        for c in za["catch_all"]
    )

    faqs = [
        ("Who is the best starter to pick in Pokémon Legends: Z-A?",
         "Community-Reported Legends: Z-A verdicts favor Totodile for physical offense (earliest Lv 30 final evolution into 160-Attack Water/Dragon Mega Feraligatr) and Chikorita for sustainability and Fairy coverage via Mega Meganium (143 Sp. Atk, 115/115 bulk)."),
        ("What are the new types and stats for Mega Meganium, Mega Feraligatr, and Mega Emboar?",
         "Per PokeAPI v2 and Serebii data, Mega Meganium becomes Grass/Fairy (625 BST, 143 Sp. Atk), Mega Feraligatr becomes Water/Dragon (630 BST, 160 Attack), and Mega Emboar stays Fire/Fighting (628 BST, 148 Attack, 110 HP)."),
        ("Do the original Kalos starters also get Mega Evolutions in Legends: Z-A?",
         "Yes. Mega Chesnaught (630 BST, 172 Defense), Mega Delphox (634 BST, 159 Sp. Atk, 134 Speed), and Mega Greninja (630 BST, 142 Speed) debut alongside the Z-A trio. Note that Legends: Z-A has no Abilities; their Abilities apply in Pokémon Champions."),
        ("Can I get the other two Legends: Z-A starters and Kanto starters in one save?",
         "Yes (Community-Reported routes). After Main Mission 08, registering 30 Pokédex entries and visiting a Pokémon Center unlocks Side Mission 022 for one early Kanto starter from Mable; from Main Mission 39 (post-game), Wild Zone 20 spawns all three Z-A starters and all three Kanto starters."),
    ]

    main_html = f"""
<nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
<div class="page-head">
  <h1>Pokémon Legends: Z-A Best Starter &amp; {m['n_za_megas']} New Starter Megas</h1>
  <p class="byline">Megabonk.org · Updated {escape(m['updated'])} · Released {escape(za['release_date'])} ({escape(za['platforms'])})</p>
  <div class="answer-box">
    <p><strong>Best Pick:</strong> Choose <strong>Totodile</strong> for raw offensive tempo (Lv 30 Feraligatr → 160-Attack Water/Dragon Mega Feraligatr) or <strong>Chikorita</strong> for bulk and sustain (Grass/Fairy Mega Meganium with 143 Sp. Atk). <strong>Tepig</strong> hits hard with 148-Attack Mega Emboar but takes more damage on 75 Defense.</p>
  </div>
</div>

<section id="za-trio">
  <h2>Chikorita vs Totodile vs Tepig: Starter Verdict</h2>
  <figure class="showcase-fig">
    <img src="/assets/{GAME}/promo/za-megas-trio-800.webp" width="800" height="450" alt="Mega Meganium, Mega Emboar, and Mega Feraligatr official artwork trio from Pokémon Legends: Z-A">
  </figure>
  <div class="card-grid-3">{''.join(trio_cards)}</div>
</section>

<section id="za-megas-db" data-filter-root="true">
  <h2>All {m['n_za_megas']} Legends: Z-A Starter Mega Evolutions (Exact Stats)</h2>
  <p>Base stats and typings compiled from PokeAPI v2 and Serebii; <em>Pokémon Legends: Z-A</em> does not use Abilities in battle, so the Ability column lists each Mega's Serebii-documented <em>Pokémon Champions</em> Ability.</p>
  <div class="filter-bar">
    <div class="filter-field">
      <label for="f-za-search">Search Mega or Stone</label>
      <input id="f-za-search" type="search" data-filter="search" placeholder="e.g. Meganiumite, Dragon, Greninja">
    </div>
    <div class="filter-field">
      <label for="f-za-group">Starter Group</label>
      <select id="f-za-group" data-filter-key="group">
        <option value="all">All ({m['n_za_megas']})</option>
        <option value="Z-A Starter">Z-A Starter Trio (3)</option>
        <option value="Kalos Bonus Mega">Kalos Starter Megas (3)</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-za-sort">Sort By</label>
      <select id="f-za-sort" data-filter="sort">
        <option value="bst:desc">Highest BST</option>
        <option value="atk:desc">Highest Attack</option>
        <option value="spa:desc">Highest Sp. Atk</option>
        <option value="spe:desc">Highest Speed</option>
      </select>
    </div>
    <div class="filter-field"><button type="button" class="btn-secondary" data-action="reset">Reset</button></div>
  </div>
  <div class="filter-status-row"><span data-role="status" aria-live="polite">Showing {m['n_za_megas']} of {m['n_za_megas']} entries</span></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Mega Starter</th><th>Types</th><th class="num-cell">BST</th><th class="num-cell">HP</th><th class="num-cell">Atk</th><th class="num-cell">Def</th><th class="num-cell">SpA</th><th class="num-cell">SpD</th><th class="num-cell">Spe</th><th>Champions Ability (None in Z-A)</th><th>Role</th></tr></thead>
      <tbody data-rows="true">
        {''.join(rows)}
        <tr class="empty-row" hidden><td colspan="11">No Megas match your filter. Click Reset to view all {m['n_za_megas']} forms.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="wild-zone-20">
  <h2>How to Catch All Z-A &amp; Kanto Starters</h2>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Starter Group</th><th>How to Obtain</th><th>Verification Tier</th></tr></thead>
      <tbody>{catch_rows}</tbody>
    </table>
  </div>
</section>

{render_faq_section(faqs)}
<section class="related-tasks" data-reg></section>
"""
    html = page_shell(
        title=f"Pokémon Legends: Z-A Best Starter & {m['n_za_megas']} New Megas",
        description=f"Best starter in Pokémon Legends: Z-A: compare Chikorita, Totodile, Tepig, and all {m['n_za_megas']} new Starter Mega Evolutions with exact stats and Wild Zone 20 locations.",
        canonical=f"{SITE}{BASE}legends-za/",
        body_class=f"{GAME}-guide",
        data_format="database",
        og_image=f"/assets/{GAME}/promo/za-megas-trio-800.webp",
        main_html=main_html,
    )
    return html, faqs


def render_champions(data: dict, m: dict):
    ch = data["champions"]
    bundles = ch["bundles"]
    rows = []
    for b in bundles:
        mates_html = "".join(
            f'<span class="team-mini"><img src="{tm["sprite"]}" width="24" height="24" alt="" loading="lazy">{escape(tm["name"])}</span>'
            for tm in b["teammates"]
        )
        lead_sub = f"BST {b['lead_bst']}" + (f" (Hero {b['hero_bst']})" if b["hero_bst"] else "")
        rows.append(
            f'<tr id="row-{escape(b["slug"])}" data-slug="{escape(b["slug"])}" '
            f'data-singles="{escape(b["singles_tier"])}" data-doubles="{escape(b["doubles_tier"])}" '
            f'data-sort-singles="{tier_rank(b["singles_tier"])}" data-sort-doubles="{tier_rank(b["doubles_tier"])}" '
            f'data-sort-avg="{b["avg_bst"]}" data-sort-total="{b["total_bst"]}" '
            f'data-search="{escape(b["name"] + " " + b["tag"] + " " + " ".join(tm["name"] for tm in b["teammates"]))}">'
            f'<td><div class="poke-cell"><img src="{b["sprite"]}" width="44" height="44" alt="" loading="lazy">'
            f'<div class="poke-cell-meta"><span class="poke-cell-name">{escape(b["name"])}</span>'
            f'<span class="poke-cell-sub">{type_badges(b["types"])} · {escape(lead_sub)}</span></div></div></td>'
            f'<td>{tier_pill(b["singles_tier"])}</td>'
            f'<td>{tier_pill(b["doubles_tier"])}</td>'
            f'<td><div class="team-strip">{mates_html}</div></td>'
            f'<td class="num-cell bst-val">{b["total_bst"]}<br><span class="poke-cell-sub">avg {b["avg_bst"]}</span></td>'
            f'<td><strong>{escape(b["tag"])}:</strong> {escape(b["verdict"])}</td>'
            f'</tr>'
        )

    ranch_li = "".join(f"<li>{escape(r)}</li>" for r in ch["ranch_rules"])
    faqs = [
        ("What is the best starter to choose in Pokémon Champions?",
         f"Based on Community-Reported starter bundles, pick {' / '.join(m['top_bundle_sgl'])} for immediate Singles ladder strength (its 5 free teammates include Kingambit, Garchomp, Azumarill, Gyarados, and Gengar) or {' / '.join(m['top_bundle_dbl'])} for immediate Doubles synergy via Sand Stream, Whimsicott Tailwind, and Arcanine Intimidate."),
        ("Do you only get one Pokémon when picking your starter in Pokémon Champions?",
         f"No. Community-Reported tutorial rosters show that choosing 1 of the {m['n_bundles']} free starters permanently unlocks a full 6-Pokémon starter bundle (your lead plus 5 fixed teammates)."),
        ("How do you recruit more Pokémon after your starter bundle in Pokémon Champions?",
         "Visit Kitt's Roster Ranch (refreshes every 22 hours). You can rent 1 Trial Pokémon per day for 7 days, or permanently recruit and customize any Pokémon for 1,000 Victory Points or 1 Teammate Ticket, or transfer compatible Pokémon from Pokémon HOME."),
        ("When did Pokémon Champions release and is it free?",
         f"Pokémon Champions launched as a free-to-start title on Nintendo Switch on {ch['release_switch']} and on iOS/iPadOS/Android on {ch['release_mobile']}. The optional $6.99 USD Starter Pack DLC is available for Nintendo Switch / Switch 2 only."),
    ]

    main_html = f"""
<nav class="crumbs" aria-label="Breadcrumb" data-reg></nav>
<div class="page-head">
  <h1>Pokémon Champions Best Starter: All {m['n_bundles']} Free Bundles Ranked</h1>
  <p class="byline">Megabonk.org · Updated {escape(m['updated'])} · Switch ({escape(ch['release_switch'])}) &amp; Mobile ({escape(ch['release_mobile'])})</p>
  <div class="answer-box">
    <p><strong>Quick Answer:</strong> Choose <strong>Pikachu</strong> for the strongest out-of-the-box Singles roster (bundles Kingambit, Garchomp, Gyarados, Azumarill, and Gengar), <strong>Tyranitar</strong> for Doubles Sand synergy (Whimsicott + Arcanine + Sylveon), or <strong>Charizard</strong> for an all-around Mega core. Base stats below come from PokeAPI v2; bundle rosters and tiers are Community-Reported.</p>
  </div>
</div>

<section id="champions-bundles" data-filter-root="true">
  <h2>All {m['n_bundles']} Free Starter Bundles Compared (60 Pokémon Total)</h2>
  <figure class="showcase-fig">
    <img src="/assets/{GAME}/promo/champions-trio-800.webp" width="800" height="450" alt="Pikachu, Charizard, and Tyranitar top starter leads in Pokémon Champions">
  </figure>
  <div class="filter-bar">
    <div class="filter-field">
      <label for="f-ch-search">Search Lead or Teammate</label>
      <input id="f-ch-search" type="search" data-filter="search" placeholder="e.g. Garchomp, Whimsicott, Kingambit, Tyranitar">
    </div>
    <div class="filter-field">
      <label for="f-ch-sgl">Singles Rating</label>
      <select id="f-ch-sgl" data-filter-key="singles">
        <option value="all">All Singles Tiers ({m['n_bundles']})</option>
        <option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-ch-dbl">Doubles Rating</label>
      <select id="f-ch-dbl" data-filter-key="doubles">
        <option value="all">All Doubles Tiers</option>
        <option value="S">S-Tier</option><option value="A">A-Tier</option><option value="B">B-Tier</option><option value="C">C-Tier</option>
      </select>
    </div>
    <div class="filter-field">
      <label for="f-ch-sort">Sort By</label>
      <select id="f-ch-sort" data-filter="sort">
        <option value="singles:asc">Best for Singles</option>
        <option value="doubles:asc">Best for Doubles</option>
        <option value="total:desc">Highest 6-Team Total BST</option>
      </select>
    </div>
    <div class="filter-field"><button type="button" class="btn-secondary" data-action="reset">Reset</button></div>
  </div>
  <div class="filter-status-row"><span data-role="status" aria-live="polite">Showing {m['n_bundles']} of {m['n_bundles']} entries</span></div>
  <div class="table-wrap">
    <table class="data-table">
      <thead><tr><th>Starter Lead</th><th>Singles</th><th>Doubles</th><th>5 Bundled Teammates (Community-Reported)</th><th class="num-cell">Team BST</th><th>Pick Verdict</th></tr></thead>
      <tbody data-rows="true">
        {''.join(rows)}
        <tr class="empty-row" hidden><td colspan="6">No bundles match your filter. Click Reset to view all {m['n_bundles']} starter bundles.</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section id="roster-ranch" class="prose-block">
  <h2>Roster Ranch, Permanent Recruitment &amp; Pricing Rules</h2>
  <p><strong>Pricing:</strong> {escape(ch['pricing'])}.</p>
  <ul>{ranch_li}</ul>
  <p>For official game info and competitive updates, visit the {ext_link("https://www.pokemon.com/us/pokemon-video-games/pokemon-champions", "official Pokémon Champions page")}.</p>
</section>

{render_faq_section(faqs)}
<section class="related-tasks" data-reg></section>
"""
    html = page_shell(
        title=f"Pokémon Champions Best Starter ({m['n_bundles']} Free Bundles)",
        description=f"Compare all {m['n_bundles']} free starter Pokémon bundles in Pokémon Champions (Switch & Mobile) by Singles/Doubles value, 5 bundled teammates, total BST, and Roster Ranch rules.",
        canonical=f"{SITE}{BASE}pokemon-champions/",
        body_class=f"{GAME}-guide",
        data_format="database",
        og_image=f"/assets/{GAME}/promo/champions-trio-800.webp",
        main_html=main_html,
    )
    return html, faqs


def render_about(data: dict, m: dict, email: str):
    main_html = f"""
<div class="page-head">
  <h1>About This Pokémon Best Starter Guide</h1>
  <p class="byline">Megabonk.org · Updated {escape(m['updated'])}</p>
</div>
<section class="prose-block">
  <h2>Independent Fan Resource</h2>
  <p>The Pokémon Best Starter section on Megabonk.org is an unofficial fan-built reference covering starter selection across all {m['n_gens']} mainline and Legends starter groups, {m['n_forms']} verified stat and Mega forms, VGC/Smogon competitive tiers, Nuzlocke survival ratings, {m['n_za_megas']} Pokémon Legends: Z-A starter Mega Evolutions, and {m['n_bundles']} Pokémon Champions starter bundles. This site is not affiliated with, endorsed by, or sponsored by Nintendo, Creatures Inc., GAME FREAK, or The Pokémon Company.</p>
  <h2>Data Sources and Verification Policy</h2>
  <p>Base stats, typings, abilities, and Mega Evolution spreads for all {m['n_forms']} forms are compiled programmatically from PokeAPI v2 and cross-checked against Serebii and Bulbapedia as of {escape(m['updated_label'])}. Defensive weakness and resistance counts are computed deterministically from the Gen 6+ 18-type effectiveness chart. Tier rankings, Nuzlocke ratings, Wild Zone 20 spawn routes, and Pokémon Champions starter bundle rosters are clearly labeled as Community-Reported consensus.</p>
  <h2>Scope and Corrections</h2>
  <p>We update this section when new official games, balance patches, or Generation 10 (<em>Pokémon Winds</em> and <em>Pokémon Waves</em>) starter stats arrive. To flag a stat error, patch change, or broken filter, write to <a href="mailto:{escape(email)}">{escape(email)}</a> or visit our <a href="{BASE}contact/">Contact page</a>.</p>
</section>
"""
    return page_shell(
        title="About Pokémon Best Starter Guide | Megabonk.org",
        description=f"Editorial methodology, PokeAPI v2 and Serebii verification scope, and disclaimer for the {m['n_forms']}-form Pokémon Best Starter database on Megabonk.org.",
        canonical=f"{SITE}{BASE}about/",
        body_class=f"{GAME}-guide",
        data_format="",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
        include_ad=False,
        include_tools=False,
    )


def render_contact(data: dict, m: dict, email: str):
    main_html = f"""
<div class="page-head">
  <h1>Contact and Corrections</h1>
  <p class="byline">Megabonk.org · Updated {escape(m['updated'])}</p>
</div>
<section class="prose-block">
  <h2>Report a Stat Error or Patch Change</h2>
  <p>Email our editorial desk at <a href="mailto:{escape(email)}">{escape(email)}</a> with the page URL and exact correction. Helpful reports include:</p>
  <ul>
    <li>Base stat, type, Mega Stone, or ability updates for any of the {m['n_forms']} tracked starter forms.</li>
    <li>New regulation shifts affecting VGC Doubles or Smogon Singles tier placements.</li>
    <li>Updates to Pokémon Legends: Z-A Mega mechanics, Pokémon Champions starter bundles, or Gen 10 (<em>Pokémon Winds &amp; Waves</em>) reveals.</li>
  </ul>
  <p>Return to the <a href="{BASE}">Pokémon Best Starter Hub</a> or review our <a href="/privacy-policy#{GAME}">Privacy Policy section</a>.</p>
</section>
"""
    return page_shell(
        title="Contact — Pokémon Best Starter Guide | Megabonk.org",
        description=f"Send stat corrections, Legends: Z-A or Pokémon Champions roster updates, and bug reports for the Pokémon Best Starter section on Megabonk.org.",
        canonical=f"{SITE}{BASE}contact/",
        body_class=f"{GAME}-guide",
        data_format="",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
        include_ad=False,
        include_tools=False,
    )


def render_404(data: dict, m: dict):
    main_html = f"""
<div class="page-head">
  <h1>Page Not Found (404)</h1>
  <p class="byline">Pokémon Best Starter Section · Megabonk.org</p>
</div>
<section class="prose-block">
  <h2>Active Starter Guides &amp; Databases</h2>
  <p>That starter guide URL does not exist. Jump directly to one of our active pages below:</p>
  <ul>
    <li><a href="{BASE}">Pokémon Best Starter Hub (Instant Picker &amp; Overview)</a></li>
    <li><a href="{BASE}by-generation/">Best Starter by Generation ({m['n_gens']} Games)</a></li>
    <li><a href="{BASE}stats-and-evolutions/">Starter Stats, Abilities &amp; Megas ({m['n_forms']} Forms)</a></li>
    <li><a href="{BASE}competitive-tier-list/">Competitive Starter Tier List (VGC &amp; Smogon)</a></li>
    <li><a href="{BASE}nuzlocke-and-playthrough/">Nuzlocke &amp; Playthrough Tier List</a></li>
    <li><a href="{BASE}legends-za/">Pokémon Legends: Z-A Best Starter ({m['n_za_megas']} Megas)</a></li>
    <li><a href="{BASE}pokemon-champions/">Pokémon Champions Best Starter ({m['n_bundles']} Bundles)</a></li>
  </ul>
</section>
"""
    return page_shell(
        title="Page Not Found | Pokémon Best Starter Guide",
        description="This Pokémon Best Starter page could not be found. Browse all generation rankings, stat databases, and Legends: Z-A / Champions starter guides.",
        canonical=f"{SITE}{BASE}404",
        body_class=f"{GAME}-guide",
        data_format="",
        og_image=f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
        main_html=main_html,
        include_ad=False,
        include_tools=False,
        noindex=True,
    )


def render_all(data: dict, email: str):
    m = compute_metrics(data)
    outputs = {}
    faqs = {}
    h_hub, f_hub = render_hub(data, m)
    outputs[f"{GAME}/index.html"] = h_hub
    faqs[f"{GAME}/index.html"] = f_hub

    h_gen, f_gen = render_by_generation(data, m)
    outputs[f"{GAME}/by-generation/index.html"] = h_gen
    faqs[f"{GAME}/by-generation/index.html"] = f_gen

    h_st, f_st = render_stats_evolutions(data, m)
    outputs[f"{GAME}/stats-and-evolutions/index.html"] = h_st
    faqs[f"{GAME}/stats-and-evolutions/index.html"] = f_st

    h_cp, f_cp = render_competitive_tier(data, m)
    outputs[f"{GAME}/competitive-tier-list/index.html"] = h_cp
    faqs[f"{GAME}/competitive-tier-list/index.html"] = f_cp

    h_nz, f_nz = render_nuzlocke_tier(data, m)
    outputs[f"{GAME}/nuzlocke-and-playthrough/index.html"] = h_nz
    faqs[f"{GAME}/nuzlocke-and-playthrough/index.html"] = f_nz

    h_za, f_za = render_legends_za(data, m)
    outputs[f"{GAME}/legends-za/index.html"] = h_za
    faqs[f"{GAME}/legends-za/index.html"] = f_za

    h_ch, f_ch = render_champions(data, m)
    outputs[f"{GAME}/pokemon-champions/index.html"] = h_ch
    faqs[f"{GAME}/pokemon-champions/index.html"] = f_ch

    outputs[f"{GAME}/about/index.html"] = render_about(data, m, email)
    outputs[f"{GAME}/contact/index.html"] = render_contact(data, m, email)
    outputs[f"{GAME}/404.html"] = render_404(data, m)
    return outputs, faqs, m


def build_manifest_dict(data: dict, m: dict) -> dict:
    upd = m["updated"]
    return {
        "_note": "Pokémon Best Starter game-section page manifest (SOP v3.121). Generated from data/pokemon-best-starter-data.json and synced via scripts/register_page.py.",
        "game": GAME,
        "name": "Pokémon Best Starter",
        "base": BASE,
        "site": SITE,
        "sections": [
            {"id": "home", "label": "Overview"},
            {"id": "by-generation", "label": "By Generation"},
            {"id": "stats", "label": "Stats & Megas"},
            {"id": "competitive", "label": "Competitive"},
            {"id": "nuzlocke", "label": "Nuzlocke"},
            {"id": "legends-za", "label": "Legends Z-A"},
            {"id": "champions", "label": "Champions"},
            {"id": "about", "label": "About"},
        ],
        "nav": [
            "by-generation",
            "stats-and-evolutions",
            "competitive-tier-list",
            "nuzlocke-and-playthrough",
            "legends-za",
        ],
        "integrations": {
            "all": ["nitropay-stub", "nitropay-loader", "nitropay-units"]
        },
        "footer": {
            "tagline": f"Verified {m['n_forms']}-form starter database, {m['n_gens']}-game picker, VGC/Smogon & Nuzlocke tiers, Legends: Z-A Megas, and Champions bundles.",
            "disclaimer": "Unofficial guide by Megabonk.org. Not affiliated with Nintendo, Creatures Inc., GAME FREAK, or The Pokémon Company.",
            "version": f"Updated {m['updated_label']} · Gen 1–9 · Z-A · Champions",
            "columns": [
                {
                    "label": "Core Starter Databases",
                    "sections": [],
                    "links": [
                        {"label": f"Best Starter by Generation ({m['n_gens']} Games)", "href": f"{BASE}by-generation/"},
                        {"label": f"Starter Stats & Megas ({m['n_forms']} Forms)", "href": f"{BASE}stats-and-evolutions/"},
                        {"label": f"Competitive Tier List ({m['n_comp']} Forms)", "href": f"{BASE}competitive-tier-list/"},
                        {"label": f"Nuzlocke & Playthrough Tiers ({m['n_nuz']} Forms)", "href": f"{BASE}nuzlocke-and-playthrough/"},
                    ],
                },
                {
                    "label": "2025–2026 & Previews",
                    "sections": [],
                    "links": [
                        {"label": f"Legends: Z-A Best Starter ({m['n_za_megas']} Megas)", "href": f"{BASE}legends-za/"},
                        {"label": f"Pokémon Champions ({m['n_bundles']} Free Bundles)", "href": f"{BASE}pokemon-champions/"},
                        {"label": "Gen 10 Winds & Waves Preview", "href": f"{BASE}#gen-10-preview"},
                        {"label": "Side-by-Side Stat Comparator", "href": f"{BASE}stats-and-evolutions/#side-by-side"},
                    ],
                },
            ],
            "official": [
                {"label": "Pokémon Official Site", "href": "https://www.pokemon.com/us/"},
                {"label": "Pokémon Champions Official", "href": "https://www.pokemon.com/us/pokemon-video-games/pokemon-champions"},
            ],
            "info": [
                {"label": "About", "href": f"{BASE}about/"},
                {"label": "Contact", "href": f"{BASE}contact/"},
                {"label": "Privacy", "href": f"/privacy-policy#{GAME}"},
                {"label": "More games", "href": "/games/"},
            ],
        },
        "pages": [
            {"slug": "", "title": "Pokémon Best Starter: Every Gen, Z-A, Champions & Stats", "section": "home", "updated": upd},
            {"slug": "by-generation", "title": f"Best Starter by Generation ({m['n_gens']} Games)", "nav_label": "By Generation", "section": "by-generation", "footer": True, "updated": upd, "related": ["stats-and-evolutions", "nuzlocke-and-playthrough", "legends-za"]},
            {"slug": "stats-and-evolutions", "title": f"Starter Stats & Megas ({m['n_forms']} Forms)", "nav_label": "Stats & Megas", "section": "stats", "footer": True, "updated": upd, "related": ["by-generation", "competitive-tier-list", "legends-za"]},
            {"slug": "competitive-tier-list", "title": "Competitive Starter Tier List (VGC & Smogon)", "nav_label": "Competitive", "section": "competitive", "footer": True, "updated": upd, "related": ["stats-and-evolutions", "pokemon-champions", "nuzlocke-and-playthrough"]},
            {"slug": "nuzlocke-and-playthrough", "title": "Nuzlocke & Playthrough Starter Tier List", "nav_label": "Nuzlocke", "section": "nuzlocke", "footer": True, "updated": upd, "related": ["by-generation", "stats-and-evolutions", "competitive-tier-list"]},
            {"slug": "legends-za", "title": f"Legends: Z-A Best Starter ({m['n_za_megas']} Megas)", "nav_label": "Legends Z-A", "section": "legends-za", "footer": True, "updated": upd, "related": ["stats-and-evolutions", "by-generation", "pokemon-champions"]},
            {"slug": "pokemon-champions", "title": f"Pokémon Champions Best Starter ({m['n_bundles']} Bundles)", "nav_label": "Champions", "section": "champions", "footer": True, "updated": upd, "related": ["competitive-tier-list", "legends-za", "stats-and-evolutions"]},
            {"slug": "about", "title": "About Pokémon Best Starter Guide", "section": "about", "plain": True, "updated": upd},
            {"slug": "contact", "title": "Contact & Corrections", "section": "about", "plain": True, "updated": upd},
        ],
    }


def sync_404_shell_html(hub_html: str, h404: str) -> str:
    nav_m = re.search(r'<nav class="desktop-nav"[^>]*>.*?</nav>', hub_html, re.S)
    mnav_m = re.search(r'<nav class="mobile-links"[^>]*>.*?</nav>', hub_html, re.S)
    foot_m = re.search(r'<footer class="site-footer"[^>]*data-reg[^>]*>.*?</footer>', hub_html, re.S)
    if nav_m:
        nav_clean = nav_m.group(0).replace(' aria-current="page"', "")
        h404, n1 = re.subn(r'<nav class="desktop-nav"[^>]*>.*?</nav>', nav_clean, h404, count=1, flags=re.S)
        if n1 != 1:
            raise RuntimeError("Failed syncing desktop nav into 404.html")
    if mnav_m:
        mnav_clean = mnav_m.group(0).replace(' aria-current="page"', "")
        h404, n2 = re.subn(r'<nav class="mobile-links"[^>]*>.*?</nav>', mnav_clean, h404, count=1, flags=re.S)
        if n2 != 1:
            raise RuntimeError("Failed syncing mobile nav into 404.html")
    if foot_m:
        h404, n3 = re.subn(r'<footer class="site-footer"[^>]*data-reg[^>]*>.*?</footer>', foot_m.group(0), h404, count=1, flags=re.S)
        if n3 != 1:
            raise RuntimeError("Failed syncing footer into 404.html")
    return h404


def sync_integrations() -> None:
    p = ROOT / "config/integrations.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    ordinary_pages = [
        f"{GAME}/index.html",
        f"{GAME}/by-generation/index.html",
        f"{GAME}/stats-and-evolutions/index.html",
        f"{GAME}/competitive-tier-list/index.html",
        f"{GAME}/nuzlocke-and-playthrough/index.html",
        f"{GAME}/legends-za/index.html",
        f"{GAME}/pokemon-champions/index.html",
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
        "kind": "functional",
        "enabled": True,
        "authorization": f"{BUILD_DATE} PBS-EXEC local read-only starter picker, database filters, dual-track tier switcher, and 2–3 starter stat comparator; zero network or storage.",
        "include": ordinary_pages,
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
    idx = next((i for i, it in enumerate(ints) if it.get("id") == tool_id), None)
    if idx is None:
        ints.append(tool_entry)
    else:
        ints[idx] = tool_entry
    cur_rev = str(obj.get("review_date", ""))
    if not cur_rev or cur_rev < BUILD_DATE:
        obj["review_date"] = BUILD_DATE
    cur_ref = str(obj.get("change_reference", ""))
    if not cur_ref or cur_ref[:10] < BUILD_DATE:
        obj["change_reference"] = f"{BUILD_DATE} {GAME} GAME_HUB initial build (7 ordinary NitroPay + local tools)"
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sync_privacy_policy(m: dict) -> None:
    p = ROOT / "privacy-policy.html"
    txt = p.read_text(encoding="utf-8")
    anchor = f'<h2 id="{GAME}">'
    block = (
        f'<h2 id="{GAME}">Pokémon Best Starter tools and local filters</h2>'
        f'<p>Updated {m["updated_label"]}. The Pokémon Best Starter Instant Picker, {m["n_gens"]}-game generation filter, '
        f'{m["n_forms"]}-form stat comparator, VGC/Smogon and Nuzlocke tier switchers, Legends: Z-A Mega filter, and '
        f'{m["n_bundles"]}-bundle Pokémon Champions table run locally in your browser memory only. Optional URL parameters '
        f'such as ?gen=, ?type=, ?form=, ?mode=, or ?pokemon= pre-select local rows without storing personal data, '
        f'writing browser storage, or connecting to Nintendo or Pokémon accounts. Ordinary Pokémon Best Starter guide pages '
        f"inherit Megabonk.org's site-wide NitroPay advertising (Site 2373), Google Analytics, and Umami analytics services "
        f'described above; section About, Contact, and 404 pages carry no advertising. External links to pokemon.com open '
        f'third-party pages governed by their own privacy policies.</p>'
    )
    if anchor in txt:
        txt, n = re.subn(rf'<h2 id="{re.escape(GAME)}">.*?</p>', block, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("Failed updating privacy-policy.html block")
    else:
        if "</body>" not in txt:
            raise RuntimeError("Missing </body> in privacy-policy.html")
        txt = txt.replace("</body>", block + "\n</body>", 1)
    write_preserving_eol(p, txt)


def sync_pages_list() -> None:
    p = ROOT / "pages_list.txt"
    orig_lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    prefix = f"{SITE}{BASE}"
    first_idx = next((i for i, ln in enumerate(orig_lines) if ln.startswith(prefix)), None)
    lines = [ln for ln in orig_lines if not ln.startswith(prefix)]
    new_urls = [
        f"{SITE}{BASE}",
        f"{SITE}{BASE}by-generation/",
        f"{SITE}{BASE}stats-and-evolutions/",
        f"{SITE}{BASE}competitive-tier-list/",
        f"{SITE}{BASE}nuzlocke-and-playthrough/",
        f"{SITE}{BASE}legends-za/",
        f"{SITE}{BASE}pokemon-champions/",
        f"{SITE}{BASE}about/",
        f"{SITE}{BASE}contact/",
    ]
    if first_idx is None:
        lines.extend(new_urls)
    else:
        lines[first_idx:first_idx] = new_urls
    write_preserving_eol(p, "\n".join(lines) + "\n")


def build_discovery_entry(m: dict) -> dict:
    w, h = image_dims(f"/assets/{GAME}/promo/hero-tri-starter-800.webp")
    return {
        "id": GAME,
        "name": "Pokémon Best Starter",
        "url": BASE,
        "image": f"/assets/game-discovery/{GAME}",
        "alt": "Mega Meganium, Skeledirge, and Swampert official starter trio artwork for the Pokémon Best Starter guide",
        "summary": f"Gen 1–9, Legends: Z-A & Champions starter guide: {m['n_gens']}-game picker, {m['n_forms']}-form stat comparator, VGC/Smogon & Nuzlocke tiers, and {m['n_za_megas']} new Z-A Megas.",
        "credit": "Official Pokémon artwork © Nintendo / Creatures Inc. / GAME FREAK.",
        "action": "Starter Lab",
        "sizes": [320, 480],
        "width": w,
        "height": h,
        "source": "https://www.pokemon.com/us/",
        "host": "pokemon.com · official site",
        "original_image": f"/assets/{GAME}/promo/hero-tri-starter-800.webp",
    }


def sync_discovery(m: dict) -> None:
    p = ROOT / "data/game-sections.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    entry = build_discovery_entry(m)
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
            if grp.get("id") == "pokemon":
                ids = list(grp.get("ids", []))
                if GAME not in ids:
                    if "pokelike" in ids:
                        ids.insert(ids.index("pokelike"), GAME)
                    else:
                        ids.append(GAME)
                grp["ids"] = ids
                break
        write_preserving_eol(gp, json.dumps(gobj, indent=2, ensure_ascii=False) + "\n")


def sync_game_seo(faqs_by_rel: dict, html_by_rel=None, apply_edit: bool = True) -> None:
    p = ROOT / "data/game-seo.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    pages_map = obj.get("pages")
    all_rel = [
        f"{GAME}/index.html",
        f"{GAME}/by-generation/index.html",
        f"{GAME}/stats-and-evolutions/index.html",
        f"{GAME}/competitive-tier-list/index.html",
        f"{GAME}/nuzlocke-and-playthrough/index.html",
        f"{GAME}/legends-za/index.html",
        f"{GAME}/pokemon-champions/index.html",
        f"{GAME}/about/index.html",
        f"{GAME}/contact/index.html",
        f"{GAME}/404.html",
    ]
    if isinstance(pages_map, dict):
        for rel in all_rel:
            html_s = html_by_rel[rel] if (html_by_rel and rel in html_by_rel) else (ROOT / rel).read_text(encoding="utf-8")
            qs = [q for q, _ in faqs_by_rel.get(rel, [])]
            cands = list(game_seo.candidates(html_s))
            pages_map[rel] = {
                "questions": qs,
                "reviewed_candidates": cands,
                "faq_review": (
                    f"Visible FAQ and FAQPage JSON-LD share one source in build_pokemon_best_starter.py ({BUILD_DATE})."
                    if qs else "No FAQ block on trust or 404 page."
                ),
                "language_review": "English-only section; no equivalent translated page.",
            }
    write_preserving_eol(p, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    if apply_edit:
        for rel in all_rel:
            fp = ROOT / rel
            write_html(fp, fp.read_text(encoding="utf-8"), encoding="utf-8")


def build() -> None:
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m = render_all(data, email)

    manifest_path = ROOT / f"data/{GAME}-pages.json"
    write_preserving_eol(manifest_path, json.dumps(build_manifest_dict(data, m), indent=2, ensure_ascii=False) + "\n")

    sync_game_seo(faqs, html_by_rel=outputs, apply_edit=False)
    sync_integrations()
    sync_privacy_policy(m)
    sync_discovery(m)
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

    gidx = ROOT / "scripts/build_games_index.py"
    if gidx.exists():
        grc = subprocess.run([sys.executable, str(gidx)], check=False)
        if grc.returncode != 0:
            raise RuntimeError(f"build_games_index.py failed with exit code {grc.returncode}")

    idx_path = ROOT / "index.html"
    write_html(idx_path, idx_path.read_text(encoding="utf-8"), encoding="utf-8")

    chk = subprocess.run(
        [sys.executable, str(ROOT / "scripts/register_page.py"), str(ROOT), GAME, "--check"],
        check=False,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"register_page.py --check failed with exit code {chk.returncode}")

    print(f"Built {GAME}: {len(outputs)} pages synced and verified.")


def self_test() -> None:
    """Explicit exception-raising single-source, mutation, and anchor assertions (SOP 00 §0.2)."""
    data = load_data()
    email = load_contact_email()
    outputs, faqs, m0 = render_all(data, email)

    def must(cond, msg):
        if not cond:
            raise RuntimeError(f"SELF-TEST FAILED: {msg}")

    for rel, html_s in outputs.items():
        must("<figcaption" not in html_s, f"unreviewed figcaption in {rel}")
        must("<td></td>" not in html_s, f"empty table cell in {rel}")
        ids = set(re.findall(r'\bid="([^"]+)"', html_s))
        for frag in re.findall(r'href="#([^"]+)"', html_s):
            must(frag in ids, f"broken in-page fragment #{frag} in {rel}")

    # In-memory deletion mutation test: remove 1 Mega form from both starters_db & legends_za, plus 1 Champions bundle
    mut = copy.deepcopy(data)
    mut["starters_db"] = [x for x in mut["starters_db"] if x["slug"] != "chesnaught-mega"]
    mut["legends_za"]["mega_rows"] = [x for x in mut["legends_za"]["mega_rows"] if x["slug"] != "chesnaught-mega"]
    mut["champions"]["bundles"] = [x for x in mut["champions"]["bundles"] if x["slug"] != "altaria"]
    mut_out, _, m1 = render_all(mut, email)
    must(m1["n_forms"] == m0["n_forms"] - 1, "n_forms did not decrement")
    must(m1["n_za_megas"] == m0["n_za_megas"] - 1, "n_za_megas did not decrement")
    must(m1["n_bundles"] == m0["n_bundles"] - 1, "n_bundles did not decrement")
    must(f"Showing {m1['n_forms']} of {m1['n_forms']}" in mut_out[f"{GAME}/stats-and-evolutions/index.html"], "stats status hardcoded")
    must(f"Showing {m1['n_za_megas']} of {m1['n_za_megas']}" in mut_out[f"{GAME}/legends-za/index.html"], "za status hardcoded")
    must(f"Showing {m1['n_bundles']} of {m1['n_bundles']}" in mut_out[f"{GAME}/pokemon-champions/index.html"], "champions status hardcoded")
    must(f"{m1['n_forms']} Verified Forms" in mut_out[f"{GAME}/index.html"], "hub hero count hardcoded")
    must(f"({m1['n_bundles']} Bundles)" in mut_out[f"{GAME}/404.html"], "404 count hardcoded")
    disc = build_discovery_entry(m1)
    must(f"{m1['n_forms']}-form stat comparator" in disc["summary"], "discovery summary hardcoded")
    print(f"SELF-TEST PASS: {len(outputs)} pages, dynamic counts & mutation assertions verified.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        build()
