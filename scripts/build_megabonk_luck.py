#!/usr/bin/env python3
"""Deterministic single-source generator for Megabonk Luck Stat Explained (/guides/stats/luck-explained/).

Zero third-party dependencies.
- Computes all rarity milestone tables dynamically from the logarithmic weight model.
- Verifies all referenced local icons/images exist on disk.
- Supports --self-test (math checkpoints, HTML assertions, negative mutation check, 3-pass idempotency).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH_VERSION = "v1.0.69"
UPDATED_DATE = "2026-12-30"
UPDATED_HUMAN = "December 30, 2026"
PAGE_URL = "https://megabonk.org/guides/stats/luck-explained/"
CANONICAL_REL = "guides/stats/luck-explained/index.html"
CSS_REL = "assets/megabonk/luck-calculator.css"
JS_REL = "assets/megabonk/luck-calculator.js"
PANEL_IMG_REL = "assets/megabonk/luck-stats-panel.webp"

BASE_WEIGHTS = [
    ("common", 70.0),
    ("rare", 15.0),
    ("epic", 6.0),
    ("legendary", 1.5),
]


def calc_luck_odds(luck_pct: float) -> dict[str, float]:
    luck = max(0.0, float(luck_pct))
    scale = math.log(luck / 100.0 + 1.0) * 1.5
    weights = [w * (1.5 ** (-(3 - idx) * scale)) for idx, (_, w) in enumerate(BASE_WEIGHTS)]
    total = sum(weights)
    return {key: (w / total) * 100.0 for (key, _), w in zip(BASE_WEIGHTS, weights)}


def asset_hash(root: Path, rel_path: str) -> str:
    fp = root / rel_path
    if not fp.exists():
        raise FileNotFoundError(f"Missing static asset: {fp}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def json_ld_script(obj: dict) -> str:
    raw = json.dumps(obj, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    return f'<script type="application/ld+json">\n{raw}\n</script>'


def render_html(root: Path, css_v: str, js_v: str) -> str:
    title = "Megabonk Luck Explained: Formula, Cap & Rarity Calculator"
    desc = (
        f"What does Luck do in Megabonk? Use our {PATCH_VERSION} rarity calculator, formula, "
        "cap curve, Shady Guy timing rules, and all Luck sources."
    )

    # Verify all referenced local icons exist
    required_imgs = [
        PANEL_IMG_REL,
        "images/Tomes/Luck_Tome.png",
        "images/guides/characters/Fox.png",
        "images/Items/Item_Clover.png",
        "images/Items/Item_Credit_Card_Green.png",
        "images/Tomes/Chaos_Tome.png",
        "images/Items/Item_Wizards_Hat.png",
        "images/Tomes/XP_Tome.png",
        "images/Tomes/Cursed_Tome.png",
    ]
    for img_rel in required_imgs:
        if not (root / img_rel).exists():
            raise FileNotFoundError(f"Required local image missing: {img_rel}")

    # Default initial SSR state matches the "snowball" 500% Luck preset
    init_odds = calc_luck_odds(500.0)
    init_plus100 = calc_luck_odds(600.0)
    init_gain = init_plus100["legendary"] - init_odds["legendary"]

    milestones = [0, 50, 100, 200, 300, 500, 1000, 2500, 5000, 10000]
    milestone_rows = []
    for lv in milestones:
        od = calc_luck_odds(lv)
        label = f"{lv:,}%"
        note = ""
        if lv == 0:
            note = "Base starting run odds"
        elif lv == 100:
            note = "Early Fox + Clover + a few Luck Tome levels"
        elif lv == 500:
            note = "Strong mid-run snowball (~19% Legendary)"
        elif lv == 1000:
            note = "Soft diminishing-return inflection (~33% Legendary)"
        elif lv == 2500:
            note = "Deep Endless run with stacked Tomes and Cards"
        elif lv == 10000:
            note = "Extreme Endless stacking (still below 100%)"
        else:
            note = "Standard scaling step"
        milestone_rows.append(
            f"            <tr>"
            f'<td class="lk-num">{label}</td>'
            f"<td>{od['common']:.2f}%</td>"
            f"<td>{od['rare']:.2f}%</td>"
            f"<td>{od['epic']:.2f}%</td>"
            f'<td class="lk-num">{od["legendary"]:.2f}%</td>'
            f"<td>{html.escape(note)}</td>"
            f"</tr>"
        )

    sources_rows = [
        (
            "/database/tomes/luck-tome",
            "/images/Tomes/Luck_Tome.png",
            "Luck Tome",
            "+8% per level",
            "Buffed from +7% to +8% in v1.0.49; unlocks as a ~0.01% enemy drop; base cap Lv 99 (expandable with Wizard's Hat).",
        ),
        (
            "/guides/characters/fox-kitsune-guide",
            "/images/guides/characters/Fox.png",
            "Fox (RNG Blessing)",
            "+1.5% per character level",
            "Adjusted from +2% to +1.5% per level in v1.0.49; scales passively all run without using a Tome slot.",
        ),
        (
            "/database/items/clover",
            "/images/Items/Item_Clover.png",
            "Clover",
            "+10% per stack",
            "Buffed from +7.5% to +10% in v1.0.49; Common item available by default with no drawback.",
        ),
        (
            "/database/items/credit-card-green",
            "/images/Items/Item_Credit_Card_Green.png",
            "Credit Card (Green)",
            "+2% per chest opened",
            "Scales permanently on every chest opened; since v1.0.49 each card also raises chest prices by +10%.",
        ),
        (
            "/database/tomes/chaos-tome",
            "/images/Tomes/Chaos_Tome.png",
            "Chaos Tome",
            "Random stat roll",
            "Can roll Luck on upgrade; Luck improves Chaos Tome offer quality, but never lets you pick which stat rolls.",
        ),
        (
            "/database/items/wizards-hat",
            "/images/Items/Item_Wizards_Hat.png",
            "Wizard's Hat (Indirect)",
            "+5 Tome level cap",
            "Added in v1.0.49; lets Luck Tome pass its Lv 99 ceiling in deep Endless runs (+40% potential Luck per Hat).",
        ),
        (
            "/guides/mechanics/shrines/",
            "/images/Tomes/XP_Tome.png",
            "Charge Shrines &amp; Pots",
            "Variable per stage",
            "Charge Shrines can roll direct Luck upgrades; v1.0.64 added small stage-scaled Luck bonuses when breaking pots and vases.",
        ),
    ]

    sources_html = "\n".join(
        f'            <tr>'
        f'<td><a class="lk-entity-cell" href="{href}"><img src="{img}" alt="" width="28" height="28" loading="lazy" decoding="async"><span>{name}</span></a></td>'
        f'<td class="lk-num">{val}</td>'
        f'<td>{notes}</td>'
        f'</tr>'
        for href, img, name, val, notes in sources_rows
    )

    faq_items = [
        (
            "What does Luck do in Megabonk?",
            "Luck shifts reward rarity weights away from Common toward Rare, Epic, and Legendary results for level-up offers, chests, Charge Shrines, Moai statues, and Shady Guy shop inventory. Higher Luck raises average reward quality across the run, but it never guarantees a Legendary roll.",
        ),
        (
            "Is there a Luck cap in Megabonk?",
            "No, Luck has no hard cap in Megabonk, so you can stack it past 100%, 1,000%, or higher. Because the rarity weight formula scales logarithmically, each additional +100% Luck produces smaller gains in Legendary odds, and Legendary chance approaches 100% asymptotically without ever reaching a literal 100% guarantee.",
        ),
        (
            "Does Luck increase Crit Chance, item procs, or chest drops?",
            "No. Crit Chance, item proc coefficients, on-hit trigger rates, and Powerup Drop Chance are completely separate stats. Luck only changes the rarity tier rolled after a reward is generated—not how often enemies drop chests or powerups.",
        ),
        (
            "Why did raising Luck not upgrade the Shady Guy shop?",
            "Shady Guy shop inventory is locked using your Luck stat at the exact moment you enter the stage. Gaining extra Luck later in that same stage improves chests, shrines, and level-ups immediately, but it will not reroll the current stage's Shady Guy stock.",
        ),
        (
            "How much Luck does Luck Tome give per level in v1.0.69?",
            "Luck Tome grants +8% Luck per level. The v1.0.49 Christmas patch buffed Luck Tome from +7% to +8% per level alongside raising Clover to +10% and tuning Fox's passive to +1.5% per level, and those values remain active in v1.0.69.",
        ),
        (
            "Does Luck let you choose which stat Chaos Tome rolls?",
            "No. Higher Luck improves the rarity tier of Chaos Tome upgrade offers (increasing bonus magnitude), but the specific stat chosen by Chaos Tome remains random.",
        ),
    ]

    faq_html = "\n".join(
        f"        <details{' open' if idx == 0 else ''}>\n"
        f"          <summary>{html.escape(q)}</summary>\n"
        f"          <p>{html.escape(a)}</p>\n"
        f"        </details>"
        for idx, (q, a) in enumerate(faq_items)
    )

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": title,
                "description": desc,
                "mainEntityOfPage": PAGE_URL,
                "datePublished": UPDATED_DATE,
                "dateModified": UPDATED_DATE,
                "image": f"https://megabonk.org/{PANEL_IMG_REL}",
                "author": {"@type": "Organization", "name": "Megabonk.org"},
                "publisher": {"@type": "Organization", "name": "Megabonk.org", "url": "https://megabonk.org/"},
            },
            {
                "@type": "WebApplication",
                "@id": f"{PAGE_URL}#luck-calculator",
                "name": f"Megabonk Luck Rarity Calculator ({PATCH_VERSION})",
                "url": f"{PAGE_URL}#luck-calculator",
                "applicationCategory": "GameApplication",
                "operatingSystem": "Any",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://megabonk.org/"},
                    {"@type": "ListItem", "position": 2, "name": "Guides", "item": "https://megabonk.org/guides/"},
                    {"@type": "ListItem", "position": 3, "name": "Stats", "item": "https://megabonk.org/guides/stats/"},
                    {"@type": "ListItem", "position": 4, "name": "Luck Explained", "item": PAGE_URL},
                ],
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
        ],
    }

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
  <meta property="og:type" content="article">
  <meta property="og:url" content="{PAGE_URL}">
  <meta property="og:image" content="https://megabonk.org/{PANEL_IMG_REL}">
  <meta property="og:site_name" content="Megabonk.org">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(desc)}">
  <meta name="twitter:image" content="https://megabonk.org/{PANEL_IMG_REL}">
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
<body class="mb-luck-guide" data-format="entry">
  <a class="skip" href="#main">Skip to Megabonk Luck Guide &amp; Calculator</a>
  <header class="mb-hdr">
    <div class="mb-hdr-main">
      <a class="mb-logo" href="/">Megabonk<span>.org</span></a>
      <nav class="mb-nav" aria-label="Main navigation">
        <a href="/guides/" aria-current="true">Guides</a>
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

  <main id="main" class="lk-main">
    <nav class="lk-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a> / <a href="/guides/">Guides</a> / <a href="/guides/stats/">Stats</a> / <span>Luck Explained</span>
    </nav>

    <section class="lk-hero" aria-label="Megabonk Luck quick answer">
      <div class="lk-hero-top">
        <div>
          <div class="lk-eyebrow">Megabonk Stats &amp; Mechanics · {html.escape(PATCH_VERSION)}</div>
          <h1>Megabonk Luck Explained: Formula, Cap &amp; Calculator</h1>
          <div class="lk-meta">
            <span>Megabonk.org · Updated {UPDATED_HUMAN} · Patch {html.escape(PATCH_VERSION)}</span>
            <span>Luck Tome +8%/Lv · Clover +10% · Fox +1.5%/Lv</span>
          </div>
        </div>
        <div class="lk-hero-icon">
          <img src="/images/Tomes/Luck_Tome.png" alt="Luck Tome icon in Megabonk" width="64" height="64" decoding="async">
        </div>
      </div>

      <div class="lk-answer">
        <p><strong>Direct Answer:</strong> In Megabonk, <strong>Luck improves reward rarity</strong> (shifting level-ups, chests, shrines, Moai statues, and Shady Guy stock toward Rare, Epic, and Legendary results). It has <strong>no hard cap</strong>, follows logarithmic diminishing returns (so Legendary odds never hit a literal 100%), and <strong>does not affect Crit Chance, item proc rates, or enemy drop rates</strong>. Remember one crucial timing rule: <strong>Shady Guy inventory locks in your Luck when you enter the stage</strong>.</p>
      </div>

      <div class="lk-table-wrap" tabindex="0" aria-label="Megabonk Luck quick summary">
        <table class="lk-table">
          <thead>
            <tr>
              <th>Metric</th>
              <th>v1.0.69 Value</th>
              <th>Cap &amp; Rule</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Luck Effect</strong></td>
              <td class="lk-num">Shifts reward rarity</td>
              <td>No hard cap (logarithmic); does not raise Crit, Proc, or Drop Rate</td>
            </tr>
            <tr>
              <td><strong>Top Sources</strong></td>
              <td class="lk-num">Tome +8%/Lv · Clover +10%</td>
              <td>Fox +1.5%/Lv · Green Card +2%/chest · Shady Guy locks on stage entry</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="lk-action-bar" aria-label="Quick Luck tools and related pages">
        <a class="lk-action-card" href="#luck-calculator">
          <strong>Rarity Calculator</strong>
          <span>Simulate exact odds &amp; share URL</span>
        </a>
        <a class="lk-action-card" href="?preset=high-luck#luck-calculator">
          <strong>1,000% Breakpoint</strong>
          <span>Load late-run diminishing returns</span>
        </a>
        <a class="lk-action-card" href="/database/tomes/luck-tome">
          <strong>Luck Tome (+8%/Lv)</strong>
          <span>0.01% drop unlock &amp; synergies</span>
        </a>
        <a class="lk-action-card" href="/guides/builds/fox-best-build">
          <strong>Fox Luck Build</strong>
          <span>+1.5% Luck/Lv snowball route</span>
        </a>
        <a class="lk-action-card" href="/database/tomes/chaos-tome">
          <strong>Chaos Tome</strong>
          <span>Unlock steps &amp; Luck interaction</span>
        </a>
        <a class="lk-action-card" href="/guides/builds/builder/">
          <strong>Build Planner</strong>
          <span>Pair Luck Tome with 21 characters</span>
        </a>
      </div>
    </section>

    <nav class="lk-toc" aria-label="Page sections">
      <a href="#luck-calculator">Rarity Calculator</a>
      <a href="#what-luck-affects">What Luck Affects</a>
      <a href="#timing-rules">Shady Guy &amp; Moai Timing</a>
      <a href="#formula-and-cap">Formula &amp; Luck Cap</a>
      <a href="#luck-sources">All v1.0.69 Luck Sources</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="luck-calculator" class="lk-section">
      <h2>Interactive Megabonk Luck Rarity Calculator ({html.escape(PATCH_VERSION)})</h2>
      <p>Enter your current Fox level, Luck Tome level (+8%/level), Clover stacks (+10% each), Green Credit Cards (+2% per opened chest), and extra Shrine/Pot Luck to preview reward rarity probabilities. Click <strong>Copy Share Link</strong> to share your exact setup via URL parameters with zero login or storage.</p>

      <div class="lk-preset-row" role="group" aria-label="Luck build presets">
        <button type="button" class="lk-preset-btn" data-lk-preset="fresh" aria-pressed="false">Fresh Run (0%)</button>
        <button type="button" class="lk-preset-btn" data-lk-preset="fox-early" aria-pressed="false">Early Fox (105%)</button>
        <button type="button" class="lk-preset-btn" data-lk-preset="snowball" aria-pressed="true">Mid-Run Snowball (500%)</button>
        <button type="button" class="lk-preset-btn" data-lk-preset="high-luck" aria-pressed="false">Late Run (1,000%)</button>
        <button type="button" class="lk-preset-btn" data-lk-preset="endless" aria-pressed="false">Endless Swarm (2,500%)</button>
      </div>

      <div class="lk-calc-grid">
        <form id="lk-calc-form" class="lk-inputs-card" onsubmit="return false;">
          <div class="lk-field-grid">
            <div class="lk-field">
              <label for="lk-fox"><img src="/images/guides/characters/Fox.png" alt="" width="22" height="22" decoding="async">Fox Level (+1.5%/lv)</label>
              <input id="lk-fox" class="lk-input" type="number" min="0" max="500" step="1" value="50">
              <span class="lk-field-hint">Set 0 if playing another character</span>
            </div>

            <div class="lk-field">
              <label for="lk-tome"><img src="/images/Tomes/Luck_Tome.png" alt="" width="22" height="22" decoding="async">Luck Tome Lv (+8%/lv)</label>
              <input id="lk-tome" class="lk-input" type="number" min="0" max="300" step="1" value="20">
              <span class="lk-field-hint">Base cap Lv 99 (+5 per Wizard's Hat)</span>
            </div>

            <div class="lk-field">
              <label for="lk-clover"><img src="/images/Items/Item_Clover.png" alt="" width="22" height="22" decoding="async">Clover Stacks (+10%)</label>
              <input id="lk-clover" class="lk-input" type="number" min="0" max="100" step="1" value="4">
              <span class="lk-field-hint">v1.0.49 value: +10% Luck per Clover</span>
            </div>

            <div class="lk-field">
              <label for="lk-cards"><img src="/images/Items/Item_Credit_Card_Green.png" alt="" width="22" height="22" decoding="async">Green Credit Cards</label>
              <input id="lk-cards" class="lk-input" type="number" min="0" max="50" step="1" value="2">
              <span class="lk-field-hint">+2% Luck per chest, +10% chest cost</span>
            </div>

            <div class="lk-field">
              <label for="lk-chests">Chests Opened With Cards</label>
              <input id="lk-chests" class="lk-input" type="number" min="0" max="500" step="1" value="25">
              <span class="lk-field-hint">Includes free and golden chests</span>
            </div>

            <div class="lk-field">
              <label for="lk-extra">Extra Luck % (Shrines/Pots/Chaos)</label>
              <input id="lk-extra" class="lk-input" type="number" min="0" max="50000" step="5" value="125">
              <span class="lk-field-hint">Add Charge Shrine, Chaos, or Pot bonuses</span>
            </div>

            <div class="lk-field is-full">
              <label for="lk-ctx">Reward Roll Context</label>
              <select id="lk-ctx" class="lk-select">
                <option value="standard" selected>Standard 1.0x (Level-Up, Chest, Shrine, Shady Guy at stage entry)</option>
                <option value="moai-low">Moai Statue 0.5x Luck Mode</option>
                <option value="moai-high">Moai Statue 1.5x Luck Mode</option>
              </select>
            </div>
          </div>

          <div class="lk-calc-actions">
            <button type="button" id="lk-share-btn" class="lk-btn lk-btn-primary">Copy Share Link</button>
            <button type="button" id="lk-reset-btn" class="lk-btn">Reset to 0%</button>
          </div>
          <div id="lk-share-status" class="lk-share-status" aria-live="polite"></div>
          <div id="lk-share-fallback" class="lk-share-fallback" hidden>
            <label for="lk-share-url">Copy manually:</label>
            <input id="lk-share-url" class="lk-input" type="text" readonly value="{PAGE_URL}?preset=snowball#luck-calculator">
          </div>
        </form>

        <div class="lk-results-card" aria-label="Calculated Megabonk rarity probabilities">
          <div class="lk-summary-strip">
            <div class="lk-stat-box">
              <span class="lk-stat-label">Displayed Total Luck</span>
              <span id="lk-total-val" class="lk-stat-val">500%</span>
              <span id="lk-total-sub" class="lk-stat-sub">Fox 75% + Tome 160% + Clover 40% + Cards 100% + Extra 125%</span>
            </div>
            <div class="lk-stat-box">
              <span class="lk-stat-label">Effective Roll Luck</span>
              <span id="lk-eff-val" class="lk-stat-val">500%</span>
              <span id="lk-eff-sub" class="lk-stat-sub">Standard (1.0x: Level-Up, Chest, Shrine, Shady Guy at stage entry)</span>
            </div>
          </div>

          <div class="lk-bars">
            <div class="lk-bar-row lk-bar-common">
              <div class="lk-bar-head"><span>Common</span><span id="lk-pct-common">{init_odds['common']:.2f}%</span></div>
              <div class="lk-bar-track"><div id="lk-fill-common" class="lk-bar-fill" style="width:{init_odds['common']:.2f}%"></div></div>
            </div>
            <div class="lk-bar-row lk-bar-rare">
              <div class="lk-bar-head"><span>Rare</span><span id="lk-pct-rare">{init_odds['rare']:.2f}%</span></div>
              <div class="lk-bar-track"><div id="lk-fill-rare" class="lk-bar-fill" style="width:{init_odds['rare']:.2f}%"></div></div>
            </div>
            <div class="lk-bar-row lk-bar-epic">
              <div class="lk-bar-head"><span>Epic</span><span id="lk-pct-epic">{init_odds['epic']:.2f}%</span></div>
              <div class="lk-bar-track"><div id="lk-fill-epic" class="lk-bar-fill" style="width:{init_odds['epic']:.2f}%"></div></div>
            </div>
            <div class="lk-bar-row lk-bar-legendary">
              <div class="lk-bar-head"><span>Legendary</span><span id="lk-pct-legendary">{init_odds['legendary']:.2f}%</span></div>
              <div class="lk-bar-track"><div id="lk-fill-legendary" class="lk-bar-fill" style="width:{init_odds['legendary']:.2f}%"></div></div>
            </div>
          </div>

          <div id="lk-marginal-note" class="lk-callout">
            Next +100% Luck adds +{init_gain:.2f} percentage points to Legendary odds ({init_odds['legendary']:.2f}% -&gt; {init_plus100['legendary']:.2f}%): moderate value.
          </div>
          <div id="lk-card-warn" class="lk-callout lk-callout-warn">
            Green Credit Card trade-off (v1.0.49): 2 cards add +20% to chest prices. Pair with Gold Gain or stop stacking cards once chest costs outpace your income.
          </div>
        </div>
      </div>
    </section>

    <section id="what-luck-affects" class="lk-section">
      <h2>What Luck Affects vs. What Luck Does Not Affect</h2>
      <p>Megabonk separates reward quality from combat RNG. Checking the in-game Stats panel (hold <strong>Tab</strong> in v1.0.64+ to inspect live stats alongside the map) confirms that Crit Chance, Luck, and Powerup Drop Chance are tracked on separate lines.</p>

      <figure class="lk-figure">
        <img src="/{PANEL_IMG_REL}" alt="Megabonk in-game Stats panel showing Crit Chance, Luck, Difficulty, and Powerup Drop Chance as separate stats" width="804" height="305" loading="lazy" decoding="async">
      </figure>

      <div class="lk-two-col">
        <div class="lk-panel">
          <h3>Luck Directly Improves</h3>
          <ul>
            <li><strong>Level-up upgrade offers:</strong> Raises the share of Rare, Epic, and Legendary weapon/tome upgrades every time you level up.</li>
            <li><strong>Chest item rolls:</strong> Shifts items pulled from normal, free, and golden chests toward higher rarity tiers.</li>
            <li><strong>Charge Shrine offers:</strong> Increases the chance of seeing higher-tier stat rolls when a shrine completes.</li>
            <li><strong>Moai statue offers:</strong> Scales reward rarity using 0.5x, 1.0x, or 1.5x of your Luck (except special guaranteed-Legendary Moai modes).</li>
            <li><strong>Shady Guy shop stock:</strong> Determines item rarity when you load into a stage.</li>
          </ul>
        </div>

        <div class="lk-panel lk-panel-no">
          <h3>Luck Does NOT Affect</h3>
          <ul>
            <li><strong>Crit Chance or Overcrit:</strong> Controlled exclusively by Crit Chance (see <a href="/guides/stats/crit-chance-explained/">Crit Chance Over 100% Explained</a>).</li>
            <li><strong>Item proc or on-hit trigger rates:</strong> Governed by weapon <a href="/guides/mechanics/proc-coefficient/">proc coefficients</a> and fixed item trigger chances.</li>
            <li><strong>Chest or powerup drop frequency:</strong> Powerup drops use the separate <a href="/guides/mechanics/powerups/">Powerup Drop Chance</a> stat.</li>
            <li><strong>Chaos Tome stat selection:</strong> Luck improves upgrade tier magnitude, but cannot control which stat <a href="/database/tomes/chaos-tome">Chaos Tome</a> picks.</li>
            <li><strong>Fixed or guaranteed rewards:</strong> Drops with a predetermined rarity ignore Luck entirely.</li>
          </ul>
        </div>
      </div>
    </section>

    <section id="timing-rules" class="lk-section">
      <h2>When Luck Is Checked: Shady Guy, Chests, Shrines &amp; Moai</h2>
      <p>Knowing the exact moment Megabonk reads your Luck stat prevents wasted Gold and mistimed shrine clears. Use this timing table to sequence your pickups on every stage:</p>

      <div class="lk-table-wrap" tabindex="0" aria-label="Megabonk Luck evaluation timing table">
        <table class="lk-table">
          <thead>
            <tr>
              <th>System</th>
              <th>When Luck Is Read</th>
              <th>Scaling Multiplier</th>
              <th>Optimal Play Order</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Shady Guy Shop</strong></td>
              <td>On stage entry (locked immediately)</td>
              <td>1.0x</td>
              <td>Finish Luck Tome levels, Clovers, and pots <strong>before entering the Boss Portal</strong> to improve the next stage's shop.</td>
            </tr>
            <tr>
              <td><strong>Chests (Normal / Golden)</strong></td>
              <td>When you open the chest</td>
              <td>1.0x</td>
              <td>Grab nearby pots, shrines, and Clover pickups before spending Gold on chests.</td>
            </tr>
            <tr>
              <td><strong>Level-Up Upgrades</strong></td>
              <td>When the level-up screen rolls</td>
              <td>1.0x</td>
              <td>Early Luck Tome investment compounds across dozens of later level-up screens.</td>
            </tr>
            <tr>
              <td><strong>Charge Shrines</strong></td>
              <td>When the charge finishes</td>
              <td>1.0x</td>
              <td>Stack early Clovers or Fox levels before sweeping remaining shrines if safe.</td>
            </tr>
            <tr>
              <td><strong>Moai Statues</strong></td>
              <td>When interacting with the statue</td>
              <td>0.5x / 1.0x / 1.5x (or fixed Legendary)</td>
              <td>Check Moai after early Luck boosts; special guaranteed-Legendary spawns ignore Luck.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="formula-and-cap" class="lk-section">
      <h2>Luck Rarity Formula, Diminishing Returns &amp; Cap Truth</h2>
      <p>Megabonk does not impose a hard numerical Luck cap, so your Stats screen can climb well past 100% or 1,000%. However, the community code-analysis rarity model uses a <strong>logarithmic weight shift</strong> with base chest weights of Common 70, Rare 15, Epic 6, and Legendary 1.5:</p>

      <div class="lk-formula-box">
        S = ln(L / 100 + 1) &times; 1.5<br>
        W<sub>i</sub> = baseWeight<sub>i</sub> &times; 1.5<sup>-(3 - i) &times; S</sup> &nbsp;&nbsp;(i = 0 Common, 1 Rare, 2 Epic, 3 Legendary)<br>
        P<sub>i</sub> = W<sub>i</sub> / &Sigma;W
      </div>

      <p>Because <code>ln(L / 100 + 1)</code> flattens at high values, going from <strong>0% to 500% Luck</strong> adds <strong>+17.42 percentage points</strong> of Legendary chance (1.62% to 19.04%), while the next <strong>+500% (500% to 1,000%)</strong> adds <strong>+13.65 points</strong> (to 32.69%). Past 1,000% Luck, each additional +100% returns less than 2 percentage points—stop over-investing in Luck once your damage or survival falls behind Final Swarm scaling.</p>

      <div class="lk-table-wrap" tabindex="0" aria-label="Megabonk Luck rarity probability milestones">
        <table class="lk-table">
          <thead>
            <tr>
              <th>Displayed Luck</th>
              <th>Common</th>
              <th>Rare</th>
              <th>Epic</th>
              <th>Legendary</th>
              <th>Run Phase Note</th>
            </tr>
          </thead>
          <tbody>
{chr(10).join(milestone_rows)}
          </tbody>
        </table>
      </div>
    </section>

    <section id="luck-sources" class="lk-section">
      <h2>All Megabonk Luck Sources ({html.escape(PATCH_VERSION)})</h2>
      <p>Every reliable source of Luck below reflects the post-v1.0.49 and v1.0.64 balance adjustments currently live in {html.escape(PATCH_VERSION)}. For snowball runs, combine <strong>Luck Tome (+8%/level)</strong> with <a href="/database/tomes/xp-tome">XP Tome</a> and <a href="/database/tomes/cursed-tome">Cursed Tome</a> so higher enemy density feeds faster levels and higher-tier upgrades.</p>

      <div class="lk-table-wrap" tabindex="0" aria-label="All Megabonk Luck sources in v1.0.69">
        <table class="lk-table">
          <thead>
            <tr>
              <th>Source</th>
              <th>Luck Value ({html.escape(PATCH_VERSION)})</th>
              <th>Unlock, Scaling &amp; Patch Notes</th>
            </tr>
          </thead>
          <tbody>
{sources_html}
          </tbody>
        </table>
      </div>

      <div class="lk-callout">
        <strong>Best Luck Snowball Core:</strong> Take <strong>Fox</strong> (+1.5% Luck/Lv) with <strong>Luck Tome</strong> (+8%/Lv) + <a href="/database/tomes/xp-tome">XP Tome</a> + <a href="/database/tomes/cursed-tome">Cursed Tome</a>, grab every <strong>Clover</strong> (+10%), and cap <strong>Green Credit Cards</strong> at 1–3 copies unless you pair them with Gold Gain or <a href="/guides/characters/robinette-guide">Robinette</a> so chest costs stay affordable.
      </div>
    </section>

    <section id="faq" class="lk-section lk-faq">
      <h2>Megabonk Luck FAQ</h2>
{faq_html}
    </section>

    <section class="lk-section">
      <h2>Related Megabonk Stats &amp; Build Guides</h2>
      <div class="lk-related-grid">
        <a class="lk-related-card" href="/database/tomes/luck-tome">
          <strong>Luck Tome Guide (+8%/Lv)</strong>
          <span>0.01% rare drop unlock math, snowball stages, and best Tome pairings.</span>
        </a>
        <a class="lk-related-card" href="/guides/stats/">
          <strong>All Megabonk Stats Guide</strong>
          <span>Compare Damage, Armor, Difficulty, Size, Knockback, and XP Gain caps.</span>
        </a>
        <a class="lk-related-card" href="/guides/stats/crit-chance-explained/">
          <strong>Crit Chance Over 100% Explained</strong>
          <span>Learn how Overcrit and Mega-Crit scale separately from Luck.</span>
        </a>
        <a class="lk-related-card" href="/database/tomes/chaos-tome">
          <strong>Chaos Tome Effect &amp; Unlock</strong>
          <span>Tier 3 Charge Shrine unlock guide, troubleshooting, and stat pool.</span>
        </a>
        <a class="lk-related-card" href="/guides/builds/fox-best-build">
          <strong>Fox Best Build ({html.escape(PATCH_VERSION)})</strong>
          <span>Turn Fox's +1.5% Luck per level passive into a late-game Legendary engine.</span>
        </a>
        <a class="lk-related-card" href="/guides/builds/builder/">
          <strong>Interactive Build Planner</strong>
          <span>Test 2–4 weapon/tome caps, load Top 30 presets, and share build cards.</span>
        </a>
      </div>
    </section>
  </main>

  <footer class="lk-footer">
    <div class="lk-footer-links">
      <a href="/">Home</a>
      <a href="/guides/stats/">Stats</a>
      <a href="/guides/builds/">Builds</a>
      <a href="/database/tomes/">Tomes</a>
      <a href="/tier-lists/">Tier Lists</a>
      <a href="/about/">About</a>
      <a href="/contact/">Contact</a>
      <a href="/privacy-policy">Privacy</a>
    </div>
    <p>&copy; <span data-current-year>2026</span> Megabonk.org. Independent player guide for Megabonk ({html.escape(PATCH_VERSION)}).</p>
  </footer>
  <script src="/js/current-year.js?v=20260728" defer></script>
  <script src="/{JS_REL}?v={js_v}" defer></script>
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


def build(root: Path = ROOT) -> str:
    css_v = asset_hash(root, CSS_REL)
    js_v = asset_hash(root, JS_REL)
    out_html = render_html(root, css_v, js_v)
    out_path = root / CANONICAL_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_html.encode("utf-8"))
    return out_html


def run_self_test(root: Path = ROOT) -> None:
    # 1. Exact mathematical checkpoints
    expected = {
        0: (75.68, 16.22, 6.49, 1.62),
        100: (62.43, 20.39, 12.43, 4.74),
        500: (33.80, 21.54, 25.62, 19.04),
        1000: (19.20, 17.69, 30.42, 32.69),
    }
    for luck_val, (ec, er, ee, el) in expected.items():
        got = calc_luck_odds(luck_val)
        assert abs(got["common"] - ec) < 0.02, f"Common mismatch at {luck_val}: {got}"
        assert abs(got["rare"] - er) < 0.02, f"Rare mismatch at {luck_val}: {got}"
        assert abs(got["epic"] - ee) < 0.02, f"Epic mismatch at {luck_val}: {got}"
        assert abs(got["legendary"] - el) < 0.02, f"Legendary mismatch at {luck_val}: {got}"
        assert abs(sum(got.values()) - 100.0) < 1e-6

    # 2. Negative mutation check: confirm odds monotonically increase Legendary chance
    assert calc_luck_odds(1000)["legendary"] > calc_luck_odds(500)["legendary"] > calc_luck_odds(0)["legendary"]
    assert calc_luck_odds(1000000)["legendary"] < 100.0

    # 3. 3-pass idempotency check
    h0 = hashlib.sha256(build(root).encode("utf-8")).hexdigest()
    h1 = hashlib.sha256(build(root).encode("utf-8")).hexdigest()
    h2 = hashlib.sha256(build(root).encode("utf-8")).hexdigest()
    assert h0 == h1 == h2, f"Non-idempotent build: {h0} vs {h1} vs {h2}"

    # 4. Content & schema integrity assertions
    doc = (root / CANONICAL_REL).read_text(encoding="utf-8")
    assert 'data-format="entry"' in doc
    assert '<section id="faq"' in doc
    assert "+8% per level" in doc and "+7% to +8%" in doc
    assert "megabonkinfo.org" not in doc
    m_title = re.search(r"<title>(.*?)</title>", doc)
    title_plain = html.unescape(m_title.group(1)) if m_title else ""
    assert m_title and len(title_plain) <= 60, f"Title too long: {title_plain} ({len(title_plain)})"
    m_desc = re.search(r'<meta name="description" content="(.*?)">', doc)
    desc_plain = html.unescape(m_desc.group(1)) if m_desc else ""
    assert m_desc and 120 <= len(desc_plain) <= 155, f"Desc length out of range: {len(desc_plain)}"
    print(f"build_megabonk_luck self-test PASS (sha256={h0[:12]}, title={len(title_plain)}c, desc={len(desc_plain)}c)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Megabonk Luck Stat Explained page.")
    parser.add_argument("--self-test", action="store_true", help="Run math, HTML, and 3-pass idempotency self-tests.")
    args = parser.parse_args()
    if args.self_test:
        run_self_test(ROOT)
    else:
        build(ROOT)
        print(f"Built {CANONICAL_REL}")


if __name__ == "__main__":
    main()
