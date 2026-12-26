#!/usr/bin/env python3
"""Deterministic generator for Megabonk Tier List Maker (/tier-lists/maker/).

Single source of truth:
- Reads data/entity-catalog.json for all v1.0.69 characters, weapons, tomes, and items.
- Reads the four existing editorial tier lists on Megabonk.org to export
  data/megabonk-tier-maker-presets.json without inventing unrated placements.
- Computes LF-normalized asset hashes (?v=<8hex>) for tier-list-maker.css and .js.
- Renders tier-lists/maker/index.html with pre-rendered .tier-grid and all 21 character icons.

Zero third-party dependencies. Supports --self-test (mutation + 3-pass idempotency check).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPDATED_DATE = "2026-12-26"
UPDATED_HUMAN = "December 26, 2026"
PAGE_URL = "https://megabonk.org/tier-lists/maker/"
CANONICAL_REL = "tier-lists/maker/index.html"
CSS_REL = "assets/megabonk/tier-list-maker.css"
JS_REL = "assets/megabonk/tier-list-maker.js"
PRESETS_REL = "data/megabonk-tier-maker-presets.json"


def norm_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text).lower())


def asset_hash(root: Path, rel_path: str) -> str:
    fp = root / rel_path
    if not fp.exists():
        raise FileNotFoundError(f"Missing static asset: {fp}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def extract_presets(root: Path, catalog: dict) -> dict:
    ents = catalog["entities"]

    # 1. Characters from ItemList JSON-LD
    c_html = (root / "guides/characters/character-tier-list/index.html").read_text(encoding="utf-8")
    m_ld = re.search(
        r'<script type="application/ld\+json">\s*(\{.*?"@type":\s*"ItemList".*?\})\s*</script>',
        c_html,
        re.S,
    )
    if not m_ld:
        raise RuntimeError("Could not locate Character Tier List ItemList JSON-LD")
    c_ld = json.loads(m_ld.group(1))
    char_by_name = {}
    for entry in c_ld["itemListElement"]:
        name = entry["item"]["name"]
        tm = re.search(r"\b([SABCD])\s+Tier", entry["item"]["description"])
        if tm:
            char_by_name[norm_key(name)] = tm.group(1)
    char_presets = {}
    for e in ents["characters"]:
        tier = char_by_name.get(norm_key(e["name"]))
        if not tier:
            raise RuntimeError(f"Missing character editorial tier for {e['id']}")
        char_presets[e["id"]] = tier

    # 2. Weapons from data-weapon + data-tier
    w_html = (root / "tier-lists/weapons/index.html").read_text(encoding="utf-8")
    w_pairs = dict(re.findall(r'data-weapon="([^"]+)"\s+data-tier="([a-zA-Z]+)"', w_html))
    w_norm = {norm_key(k): v.upper() for k, v in w_pairs.items()}
    weapon_presets = {}
    for e in ents["weapons"]:
        tier = w_norm.get(norm_key(e["id"])) or w_norm.get(norm_key(e["name"]))
        if not tier:
            raise RuntimeError(f"Missing weapon editorial tier for {e['id']}")
        weapon_presets[e["id"]] = tier

    # 3. Tomes from section #s-tier/#a-tier/#b-tier/#c-tier links
    t_html = (root / "tier-lists/tomes/index.html").read_text(encoding="utf-8")
    t_map = {}
    for sec_m in re.finditer(r'id="(s|a|b|c|d)-tier".*?(?=<section|$)', t_html, re.S | re.I):
        tier = sec_m.group(1).upper()
        for slug in re.findall(r'/database/tomes/([a-z0-9-]+)', sec_m.group(0)):
            t_map[norm_key(slug)] = tier
    tome_presets = {}
    for e in ents["tomes"]:
        slug = norm_key(e["page"].rstrip("/").split("/")[-1]) if e.get("page") else norm_key(e["id"])
        tier = t_map.get(slug)
        if not tier:
            raise RuntimeError(f"Missing tome editorial tier for {e['id']}")
        tome_presets[e["id"]] = tier

    # 4. Items from featured S/A/B table in tier-lists/items/index.html (unrated items remain in pool)
    i_html = (root / "tier-lists/items/index.html").read_text(encoding="utf-8")
    i_rows = re.findall(
        r'<span class="tier-badge tier-([sabu])">[^<]+</span></td><td><a[^>]+href="/database/items/([^"]+)"',
        i_html,
        re.I,
    )
    i_map = {norm_key(slug): tier.upper() for tier, slug in i_rows if tier.lower() in ("s", "a", "b")}
    item_presets = {}
    for e in ents["items"]:
        slug = norm_key(e["page"].rstrip("/").split("/")[-1]) if e.get("page") else norm_key(e["id"])
        if slug in i_map:
            item_presets[e["id"]] = i_map[slug]

    return {
        "schemaVersion": 1,
        "patchVersion": catalog.get("reviewedItemVersion", "v1.0.69"),
        "updated": UPDATED_DATE,
        "counts": {
            "characters": len(ents["characters"]),
            "weapons": len(ents["weapons"]),
            "tomes": len(ents["tomes"]),
            "items": len(ents["items"]),
            "total": sum(len(ents[k]) for k in ("characters", "weapons", "tomes", "items")),
        },
        "presets": {
            "characters": char_presets,
            "weapons": weapon_presets,
            "tomes": tome_presets,
            "items": item_presets,
        },
    }


def json_ld_script(obj: dict) -> str:
    raw = json.dumps(obj, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    return f'<script type="application/ld+json">\n{raw}\n</script>'


def render_html(catalog: dict, presets_data: dict, css_v: str, js_v: str) -> str:
    ents = catalog["entities"]
    patch = catalog.get("reviewedItemVersion", "v1.0.69")
    c_n = len(ents["characters"])
    w_n = len(ents["weapons"])
    t_n = len(ents["tomes"])
    i_n = len(ents["items"])
    total_n = c_n + w_n + t_n + i_n
    item_preset_n = len(presets_data["presets"]["items"])

    title = "Megabonk Tier List Maker – Rank All 159 Icons (v1.0.69)"
    if total_n != 159:
        title = f"Megabonk Tier List Maker – Rank All {total_n} Icons ({patch})"
    desc = (
        f"Free Megabonk tier list maker for {patch}: rank all {c_n} characters, {w_n} weapons, "
        f"{t_n} tomes, and {i_n} items, load presets, export PNGs, or share links."
    )

    faq_items = [
        (
            "What can I rank in this Megabonk Tier List Maker?",
            f"You can switch between four complete {patch} pools inside one tool: all {c_n} playable characters, {w_n} weapons, {t_n} tomes, and {i_n} items ({total_n} local game icons total). Every icon links back to its full detail guide on Megabonk.org.",
        ),
        (
            "Do I need an account to save or download my tier list?",
            "No login is required. Click Download PNG to render a clean 1280px image locally in your browser with no account wall, or click Copy Share Link to encode your exact rows and placements into a shareable URL.",
        ),
        (
            "What does Load Editorial Preset do?",
            f"Loading the preset places every character ({c_n}/{c_n}), weapon ({w_n}/{w_n}), and tome ({t_n}/{t_n}) into Megabonk.org's current {patch} editorial tier so you can tweak it instead of starting from scratch. For items, it places the {item_preset_n} featured S/A/B picks and leaves the remaining {i_n - item_preset_n} items in the pool for your own ranking.",
        ),
        (
            "How does this tier list maker work on mobile phones?",
            "Instead of forcing touch drag-and-drop on small screens, tap any icon to open the quick-assign bar at the bottom of your screen, then tap S, A, B, C, D, or any custom tier button to move it immediately.",
        ),
    ]

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "@id": f"{PAGE_URL}#app",
                "name": f"Megabonk Tier List Maker ({patch})",
                "url": PAGE_URL,
                "applicationCategory": "GameApplication",
                "operatingSystem": "Any",
                "description": desc,
                "datePublished": UPDATED_DATE,
                "dateModified": UPDATED_DATE,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@type": "Organization", "name": "Megabonk.org", "url": "https://megabonk.org/"},
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faq_items
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://megabonk.org/"},
                    {"@type": "ListItem", "position": 2, "name": "Tier Lists", "item": "https://megabonk.org/tier-lists/"},
                    {"@type": "ListItem", "position": 3, "name": "Tier List Maker", "item": PAGE_URL},
                ],
            },
        ],
    }

    default_rows = [
        ("S", "#ff5f6d"),
        ("A", "#ffa94d"),
        ("B", "#ffd43b"),
        ("C", "#69db7c"),
        ("D", "#74c0fc"),
    ]
    rows_html = []
    for idx, (lbl, col) in enumerate(default_rows):
        rows_html.append(
            f'          <div class="tier-row" data-row-index="{idx}">\n'
            f'            <div class="tier-label-cell" style="--row-color:{col}">\n'
            f'              <input class="tier-label-input" type="text" value="{lbl}" maxlength="12" aria-label="Edit tier row {idx + 1} label">\n'
            f'              <button type="button" class="tier-color-btn" aria-label="Cycle color for tier {lbl}">Color</button>\n'
            f'            </div>\n'
            f'            <div class="tier-dropzone" aria-label="{lbl} tier drop zone"><span class="tier-empty-hint">Drag icons here or tap an icon below to place in {lbl}</span></div>\n'
            f'            <div class="tier-row-controls">\n'
            f'              <button type="button" class="row-ctrl-btn" aria-label="Move {lbl} row up"{ " disabled" if idx == 0 else "" }>Up</button>\n'
            f'              <button type="button" class="row-ctrl-btn" aria-label="Move {lbl} row down"{ " disabled" if idx == len(default_rows) - 1 else "" }>Dn</button>\n'
            f'              <button type="button" class="row-ctrl-btn" aria-label="Clear {lbl} row">Clr</button>\n'
            f'              <button type="button" class="row-ctrl-btn danger" aria-label="Delete {lbl} row">Del</button>\n'
            f'            </div>\n'
            f'          </div>'
        )

    char_tokens = []
    for e in sorted(ents["characters"], key=lambda x: x["name"].lower()):
        ename = html.escape(e["name"])
        eid = html.escape(e["id"])
        eimg = html.escape(e["image"])
        char_tokens.append(
            f'          <button type="button" class="tlm-token" draggable="true" data-entity-id="{eid}" aria-pressed="false" title="{ename} — click to assign tier or drag">'
            f'<img src="{eimg}" alt="{ename} — Megabonk character icon" width="52" height="52" decoding="async">'
            f'<span class="tlm-token-name">{ename}</span></button>'
        )

    faq_html = "\n".join(
        f'        <details>\n          <summary>{html.escape(q)}</summary>\n          <p>{html.escape(a)}</p>\n        </details>'
        for q, a in faq_items
    )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{PAGE_URL}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{PAGE_URL}">
  <meta property="og:image" content="https://megabonk.org/images/megabonk.jpg">
  <meta property="og:site_name" content="Megabonk.org">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(desc)}">
  <meta name="twitter:image" content="https://megabonk.org/images/megabonk.jpg">
  {json_ld_script(schema)}
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-V5X87M8JFL"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','G-V5X87M8JFL');</script>
  <script defer src="https://stats.megabonk.org/script.js" data-website-id="be597e21-a994-45fc-8c3c-5893c6cece58"></script>
  <link rel="preload" href="/assets/fonts/barlow-condensed-800-italic.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/assets/nav.css">
  <link rel="stylesheet" href="/{CSS_REL}?v={css_v}">
  <script data-cfasync="false">window.nitroAds=window.nitroAds||{{createAd:function(){{return new Promise(e=>{{window.nitroAds.queue.push(["createAd",arguments,e])}})}},addUserToken:function(){{window.nitroAds.queue.push(["addUserToken",arguments])}},queue:[]}};</script>
  <script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>
  <script defer src="/assets/nitropay-units.js?v=20261223"></script>
</head>
<body class="mb-tier-maker" data-format="tier">
  <a class="skip" href="#main">Skip to Megabonk Tier List Maker</a>
  <header class="mb-hdr">
    <div class="mb-hdr-main">
      <a class="mb-logo" href="/">Megabonk<span>.org</span></a>
      <nav class="mb-nav" aria-label="Main navigation">
        <a href="/guides/">Guides</a>
        <a href="/guides/builds/">Builds</a>
        <a href="/guides/characters/">Characters</a>
        <a href="/database/">Database</a>
        <a href="/tier-lists/">Tier Lists</a>
        <a href="/leaderboard/">Leaderboard</a>
      </nav>
    </div>
    <nav class="mb-sub" aria-label="More sections">
      <a href="/database/weapons/">Weapons</a>
      <a href="/database/tomes/">Tomes</a>
      <a href="/guides/bosses/">Bosses</a>
      <a href="/guides/achievements/">Achievements</a>
      <a href="/mods/">Mods</a>
      <a href="/guides/patch-notes/">Patch Notes</a>
    </nav>
  </header>

  <section class="tlm-hero" aria-label="Megabonk Tier List Maker overview">
    <div class="tlm-hero-in">
      <nav class="tlm-crumb" aria-label="Breadcrumb">
        <a href="/">Home</a> / <a href="/tier-lists/">Tier Lists</a> / <span>Tier List Maker</span>
      </nav>
      <h1>Megabonk Tier List Maker ({html.escape(patch)})</h1>
      <p class="tlm-lead">Build and export custom Megabonk rankings across all <strong>{total_n}</strong> {html.escape(patch)} icons ({c_n} characters, {w_n} weapons, {t_n} tomes, and {i_n} items). Drag on desktop, tap to place on mobile, load Megabonk.org presets, download a clean PNG, or copy a share link.</p>
      <div class="tlm-meta">
        <span>Megabonk.org · Updated {UPDATED_HUMAN} · Patch {html.escape(patch)}</span>
        <span>{total_n} Local Game Icons</span>
        <span>No Login · Clean PNG Export</span>
      </div>
    </div>
  </section>

  <main id="main" class="tlm-main">
    <div class="tlm-workspace" id="tier-maker-app">
      <div class="tlm-top-bar">
        <div class="tlm-tabs" role="tablist" aria-label="Megabonk entity categories">
          <button type="button" class="tlm-tab" role="tab" data-category="characters" aria-selected="true">Characters <span class="tlm-count">{c_n}</span></button>
          <button type="button" class="tlm-tab" role="tab" data-category="weapons" aria-selected="false">Weapons <span class="tlm-count">{w_n}</span></button>
          <button type="button" class="tlm-tab" role="tab" data-category="tomes" aria-selected="false">Tomes <span class="tlm-count">{t_n}</span></button>
          <button type="button" class="tlm-tab" role="tab" data-category="items" aria-selected="false">Items <span class="tlm-count">{i_n}</span></button>
        </div>
        <div class="tlm-actions tlm-quick-actions">
          <button type="button" id="tlm-preset-btn" class="tlm-btn tlm-btn-accent">Load Editorial Preset</button>
          <button type="button" id="tlm-export-btn" class="tlm-btn tlm-btn-primary">Download PNG</button>
        </div>
      </div>

      <div class="tlm-status-bar">
        <span id="tlm-status-msg" class="tlm-status-msg">Drag icons into S–D rows, tap any icon to quick-assign, or load the Megabonk.org preset.</span>
        <span id="tlm-placed-count">0 / {c_n} ranked</span>
      </div>

      <div id="tlm-board" class="tier-grid" aria-label="Custom Megabonk tier list board">
{chr(10).join(rows_html)}
      </div>

      <div class="tlm-board-toolbar">
        <input id="tlm-title-input" class="tlm-title-input" type="text" value="My Megabonk Character Tier List ({html.escape(patch)})" maxlength="80" aria-label="Custom tier list title">
        <div class="tlm-actions">
          <button type="button" id="tlm-usage-btn" class="tlm-btn" aria-pressed="false">Top 100 Usage</button>
          <button type="button" id="tlm-add-row-btn" class="tlm-btn">Add Row</button>
          <button type="button" id="tlm-clear-btn" class="tlm-btn">Clear</button>
          <button type="button" id="tlm-share-btn" class="tlm-btn">Copy Share Link</button>
        </div>
      </div>

      <div id="tlm-share-fallback" class="tlm-share-fallback" hidden>
        <label for="tlm-share-url">Copy manually:</label>
        <input id="tlm-share-url" type="text" readonly value="{PAGE_URL}">
      </div>

      <div id="tlm-assign-bar" class="tlm-assign-bar" hidden aria-live="polite">
        <div class="tlm-assign-info">
          <img id="tlm-assign-img" src="/images/guides/characters/Dicehead.png" alt="Selected Megabonk icon" width="44" height="44">
          <div class="tlm-assign-text">
            <div class="tlm-assign-name"><span id="tlm-assign-name">Dicehead</span> <a id="tlm-assign-link" href="/guides/characters/dicehead-guide">View Guide</a></div>
            <div id="tlm-assign-sub" class="tlm-assign-sub">Tap a tier button to place this icon.</div>
          </div>
        </div>
        <div id="tlm-assign-btns" class="tlm-assign-btns"></div>
      </div>

      <div class="tlm-pool-panel">
        <div class="tlm-pool-head">
          <span class="tlm-pool-title">Unranked Pool</span>
          <div class="tlm-pool-filters">
            <input id="tlm-search" class="tlm-search-input" type="search" placeholder="Filter icons by name or effect..." aria-label="Filter unranked icons">
            <select id="tlm-rarity" class="tlm-select" aria-label="Filter items by rarity" hidden>
              <option value="all">All rarities</option>
              <option value="Common">Common</option>
              <option value="Rare">Rare</option>
              <option value="Epic">Epic</option>
              <option value="Legendary">Legendary</option>
            </select>
            <select id="tlm-sort" class="tlm-select" aria-label="Sort unranked pool">
              <option value="alpha">Sort: A–Z</option>
              <option value="usage">Sort: Top 100 Usage</option>
            </select>
          </div>
        </div>
        <div id="tlm-pool" class="tlm-pool-grid" aria-label="Unranked Megabonk icons">
{chr(10).join(char_tokens)}
        </div>
      </div>
    </div>

    <section id="coverage" class="tlm-section">
      <h2>What Is Included in the {html.escape(patch)} Megabonk Tier List Maker</h2>
      <p>Every pool pulls directly from Megabonk.org's {html.escape(patch)} entity catalog ({total_n} total icons) so you never have to hunt for separate community templates for characters, weapons, tomes, or items.</p>
      <div class="tlm-table-wrap" tabindex="0" aria-label="Megabonk tier list maker pool summary">
        <table class="tlm-table">
          <thead>
            <tr>
              <th>Category</th>
              <th>Icons Included</th>
              <th>Editorial Preset Coverage</th>
              <th>Reference Guide</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Characters</strong></td>
              <td>{c_n} playable characters</td>
              <td>Full {c_n}/{c_n} editorial S–C placements</td>
              <td><a href="/guides/characters/character-tier-list/">Character Tier List</a> · <a href="/guides/characters/">All Guides</a></td>
            </tr>
            <tr>
              <td><strong>Weapons</strong></td>
              <td>{w_n} weapons</td>
              <td>Full {w_n}/{w_n} editorial S–C placements</td>
              <td><a href="/tier-lists/weapons/">Weapon Tier List</a> · <a href="/database/weapons/">Weapon Database</a></td>
            </tr>
            <tr>
              <td><strong>Tomes</strong></td>
              <td>{t_n} tomes</td>
              <td>Full {t_n}/{t_n} editorial S–C placements</td>
              <td><a href="/tier-lists/tomes/">Tome Tier List</a> · <a href="/database/tomes/">Tome Database</a></td>
            </tr>
            <tr>
              <td><strong>Items</strong></td>
              <td>{i_n} items (rarity filterable)</td>
              <td>{item_preset_n} featured S/A/B picks; {i_n - item_preset_n} open in pool</td>
              <td><a href="/tier-lists/items/">Item Tier List</a> · <a href="/database/items/">Item Database</a></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="how-to-use" class="tlm-section">
      <h2>How to Build, Customize, and Export Your Ranking</h2>
      <ol class="tlm-steps">
        <li><strong>Pick a category or load a baseline:</strong> Switch between Characters, Weapons, Tomes, and Items above. Click <strong>Load Editorial Preset</strong> if you prefer adjusting Megabonk.org's {html.escape(patch)} baseline instead of placing every icon from zero.</li>
        <li><strong>Place icons on desktop or mobile:</strong> Drag icons directly into any tier row or between existing icons on desktop. On phones or keyboards, tap any icon to open the quick-assign bar and move it with one tap.</li>
        <li><strong>Compare against Top 100 usage:</strong> Toggle <strong>Top 100 Usage</strong> or sort the unranked pool by Leaderboard.gg usage rate (v1.0.65 ranked-run sample) to see which picks appear most often in submitted runs.</li>
        <li><strong>Customize rows and share:</strong> Rename tier labels, cycle row colors, add up to 10 rows, click <strong>Download PNG</strong> for a clean 1280px image, or click <strong>Copy Share Link</strong> so friends can open and remix your exact board.</li>
      </ol>
    </section>

    <section id="faq" class="tlm-section tlm-faq">
      <h2>Megabonk Tier List Maker FAQ</h2>
{faq_html}
    </section>

    <section class="tlm-section">
      <h2>Related Megabonk Tier Lists &amp; Guides</h2>
      <div class="tlm-related-grid">
        <a class="tlm-related-card" href="/tier-lists/">
          <strong>Megabonk Tier List Hub</strong>
          <span>Compare all four editorial rankings and live Top 100 leaderboard signals.</span>
        </a>
        <a class="tlm-related-card" href="/guides/characters/character-tier-list/">
          <strong>Character Tier List ({c_n})</strong>
          <span>Mode-by-mode rankings for beginners, standard clears, and leaderboard pushes.</span>
        </a>
        <a class="tlm-related-card" href="/tier-lists/weapons/">
          <strong>Weapon Tier List ({w_n})</strong>
          <span>All {w_n} weapons ranked with unlock routes and build pairings.</span>
        </a>
        <a class="tlm-related-card" href="/tier-lists/tomes/">
          <strong>Tome Tier List ({t_n})</strong>
          <span>Stat scaling paths and opportunity-cost tradeoffs across all {t_n} tomes.</span>
        </a>
        <a class="tlm-related-card" href="/tier-lists/items/">
          <strong>Item Tier List ({i_n})</strong>
          <span>Run-defining picks, build synergies, and legendary item priorities.</span>
        </a>
        <a class="tlm-related-card" href="/guides/builds/builder/">
          <strong>Megabonk Build Planner</strong>
          <span>Assemble {c_n} characters, {w_n} weapons, {t_n} tomes, and {i_n} items into a shareable loadout.</span>
        </a>
      </div>
    </section>
  </main>

  <footer class="tlm-footer">
    <div class="tlm-footer-links">
      <a href="/">Home</a>
      <a href="/tier-lists/">Tier Lists</a>
      <a href="/guides/builds/">Builds</a>
      <a href="/database/">Database</a>
      <a href="/about/">About</a>
      <a href="/contact/">Contact</a>
      <a href="/privacy-policy">Privacy</a>
    </div>
    <p>&copy; <span data-current-year>2026</span> Megabonk.org. Independent fan guide and tier list maker for Megabonk ({html.escape(patch)}).</p>
  </footer>
  <script src="/js/current-year.js?v=20260728" defer></script>
  <script src="/{JS_REL}?v={js_v}" defer></script>
</body>
</html>
"""
    # Strip trailing spaces on each line to guarantee clean git diff --check
    cleaned = "\n".join(line.rstrip() for line in page.splitlines()) + "\n"
    return cleaned


def build(root: Path = ROOT) -> tuple[str, str]:
    catalog = json.loads((root / "data/entity-catalog.json").read_text(encoding="utf-8"))
    presets = extract_presets(root, catalog)
    presets_json = json.dumps(presets, ensure_ascii=False, indent=2) + "\n"
    (root / PRESETS_REL).write_bytes(presets_json.encode("utf-8"))

    css_v = asset_hash(root, CSS_REL)
    js_v = asset_hash(root, JS_REL)
    out_html = render_html(catalog, presets, css_v, js_v)
    out_path = root / CANONICAL_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_html.encode("utf-8"))
    return css_v, js_v


def run_self_test(root: Path = ROOT) -> None:
    catalog = json.loads((root / "data/entity-catalog.json").read_text(encoding="utf-8"))
    presets = extract_presets(root, catalog)
    css_v = asset_hash(root, CSS_REL)
    js_v = asset_hash(root, JS_REL)

    # 1. Verify full preset coverage for Characters, Weapons, Tomes
    for cat_key in ("characters", "weapons", "tomes"):
        expected = len(catalog["entities"][cat_key])
        actual = len(presets["presets"][cat_key])
        if actual != expected:
            raise RuntimeError(f"Preset count mismatch for {cat_key}: {actual} != {expected}")
    if len(presets["presets"]["items"]) < 15:
        raise RuntimeError(f"Unexpectedly few item presets: {len(presets['presets']['items'])}")

    # 2. Verify rendered HTML section assertions
    html_full = render_html(catalog, presets, css_v, js_v)
    total_n = presets["counts"]["total"]
    c_n = presets["counts"]["characters"]
    meta_desc = re.search(r'<meta name="description" content="([^"]+)"', html_full)
    if not meta_desc or f"{c_n} characters" not in meta_desc.group(1):
        raise RuntimeError("Meta description missing dynamic character count")
    if f"<strong>{total_n}</strong>" not in html_full:
        raise RuntimeError("Hero lead missing dynamic total icon count")
    if f"0 / {c_n} ranked" not in html_full:
        raise RuntimeError("Status bar missing dynamic character pool total")
    faq_sec = re.search(r'(?is)<section id="faq"[^>]*>(.*?)</section>', html_full)
    if not faq_sec or f"{total_n} local game icons total" not in faq_sec.group(1):
        raise RuntimeError("FAQ section missing dynamic total icon count")
    first_h2 = re.split(r"(?i)<h2\b", html_full, maxsplit=1)[0]
    if "tier-grid" not in first_h2:
        raise RuntimeError("Missing .tier-grid before first H2")

    # 3. Minus-1 mutation test in memory (single source of truth check)
    mut_cat = copy.deepcopy(catalog)
    removed = mut_cat["entities"]["characters"].pop()
    mut_presets = copy.deepcopy(presets)
    mut_presets["presets"]["characters"].pop(removed["id"], None)
    mut_presets["counts"]["characters"] -= 1
    mut_presets["counts"]["total"] -= 1
    html_mut = render_html(mut_cat, mut_presets, css_v, js_v)
    if f"{c_n - 1} characters" not in html_mut or f"<strong>{total_n - 1}</strong>" not in html_mut:
        raise RuntimeError("Minus-1 mutation failed to update dynamic counts")
    if f'data-entity-id="{removed["id"]}"' in html_mut:
        raise RuntimeError("Minus-1 mutation still rendered removed character token")

    # 4. Three-pass idempotency check
    h_vals = []
    for _ in range(3):
        build(root)
        h_page = hashlib.sha256((root / CANONICAL_REL).read_bytes()).hexdigest()
        h_pres = hashlib.sha256((root / PRESETS_REL).read_bytes()).hexdigest()
        h_vals.append((h_page, h_pres))
    if len(set(h_vals)) != 1:
        raise RuntimeError(f"Non-idempotent build hashes: {h_vals}")

    print(
        f"SELF_TEST_PASS | total={total_n} (chars={c_n}, weapons={presets['counts']['weapons']}, "
        f"tomes={presets['counts']['tomes']}, items={presets['counts']['items']}, "
        f"item_presets={len(presets['presets']['items'])}) | css_v={css_v} | js_v={js_v} | sha256={h_vals[0][0][:16]}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Megabonk Tier List Maker page and presets.")
    parser.add_argument("--self-test", action="store_true", help="Run mutation and 3-pass idempotency self-tests.")
    args = parser.parse_args()
    if args.self_test:
        run_self_test(ROOT)
    else:
        css_v, js_v = build(ROOT)
        print(f"BUILT {CANONICAL_REL} & {PRESETS_REL} (css?v={css_v}, js?v={js_v})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
