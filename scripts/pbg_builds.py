"""Pokémon Battlegrounds Team Builder (F5) & High-Demand Single-Entity Builds (F2).

Generates:
- /pokemon-battlegrounds/team-builder/ (URL-shareable 3v3/6v6 Team Builder + 6 Master Ball+ presets)
- /pokemon-battlegrounds/builds/armarouge/ (#1 Master & All 3v3 usage ranged core)
- /pokemon-battlegrounds/builds/magearna/ (Solo S-Tier 62.6% WR Mega Magearna build)
- /pokemon-battlegrounds/builds/zapdos/ (580-BST gimmick-free #1 6v6 / #2 3v3 core)

Single source of truth: data/pokemon-battlegrounds-tier-data.json (pure stdlib only).
"""
from html import escape
from pathlib import Path
import json

from pbg_pages import (
    BASE,
    GAME,
    SITE,
    TIER_UPDATED_LABEL,
    asset_hash,
    ext,
    faq_block,
    image_dims,
    inner_shell,
    load_tier_data,
    shot,
    table,
)
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]

BUILD_LINKS = {
    "armarouge": f"{BASE}builds/armarouge/",
    "magearna": f"{BASE}builds/magearna/",
    "zapdosRG": f"{BASE}builds/zapdos/",
}

# Verified base stats from pbranked.com/roster.json (checked 2026-12-30)
ENTITY_STATS = {
    "armarouge": {"hp": 85, "atk": 60, "def": 100, "spa": 125, "spd": 80, "spe": 75, "ability": "Flash Fire"},
    "magearna": {"hp": 80, "atk": 95, "def": 115, "spa": 130, "spd": 115, "spe": 65, "ability": "Soul-Heart"},
    "zapdosRG": {"hp": 90, "atk": 90, "def": 85, "spa": 125, "spd": 90, "spe": 100, "ability": "Pressure"},
}

TEAM_PRESETS = {
    "armarouge-zapdos-magearna": {
        "name": "Top Master Ball+ 3v3 Core",
        "format": "3v3",
        "team": ["armarouge", "zapdosRG", "magearna"],
        "gimmick": "magearna",
        "items": {"armarouge": "Sitrus Berry"},
        "summary": "Pairs #1 All-Player / #2 Master 3v3 ranged core (Armarouge) and gimmick-free 580-BST pivot (Zapdos) with S-tier Mega Magearna (100% Master Mega rate). Armarouge holds the team's single 3v3 item while Mega Magearna takes the gimmick slot.",
    },
    "zapdos-garchomp-golisopod": {
        "name": "Mega Golisopod Physical Blitz 3v3",
        "format": "3v3",
        "team": ["zapdosRG", "garchomp", "golisopodJJ"],
        "gimmick": "golisopodJJ",
        "items": {"zapdosRG": "Sitrus Berry"},
        "summary": "Uses Zapdos (580 BST, gimmick-free) and non-Mega Garchomp (600 BST non-legendary) to leave the Mega slot wide open for #1 early-January Master 3v3 pick Mega Golisopod (92.3% Mega rate, 31.5% usage).",
    },
    "armarouge-golisopod-ursaluna": {
        "name": "Armarouge + Golisopod Bruiser 3v3",
        "format": "3v3",
        "team": ["armarouge", "golisopodJJ", "ursaluna"],
        "gimmick": "golisopodJJ",
        "items": {"armarouge": "Expert Belt"},
        "summary": "Matches Armarouge's #1 and #2 most frequent Master 3v3 partners (Golisopod 34%, Ursaluna 26%) for heavy mixed burst and bulky frontline pressure.",
    },
    "beginner-auto-3v3": {
        "name": "Beginner / Mobile Auto-Friendly 3v3",
        "format": "3v3",
        "team": ["zapdosRG", "garchomp", "gardevoir"],
        "gimmick": "gardevoir",
        "items": {"zapdosRG": "Sitrus Berry"},
        "summary": "Built for Hybrid Touch or Auto mode while learning Manual Dodge and Guard timing: reliable AoE pressure, Roost sustain on Zapdos, and forgiving bulk on Garchomp.",
    },
    "master-6v6-core": {
        "name": "Master Ball+ 6v6 Meta Six",
        "format": "6v6",
        "team": ["zapdosRG", "armarouge", "garchomp", "kingambitJJ", "golisopodJJ", "magearna"],
        "gimmick": "magearna",
        "items": {"armarouge": "Expert Belt", "zapdosRG": "Sitrus Berry"},
        "summary": "Top-6 synergy core in Master Ball+ 6v6: #1 Zapdos (65.4% Master / 27.5% All usage) and #2 Armarouge (42.3% Master / 24.7% All) carry the 2 allowed 6v6 held items while Mega Magearna anchors the single gimmick slot.",
    },
    "anti-trap-3v3": {
        "name": "Master-Viable Mega Charizard 3v3",
        "format": "3v3",
        "team": ["charizard", "zapdosRG", "armarouge"],
        "gimmick": "charizard",
        "gimmick_kind": "mega",
        "items": {"zapdosRG": "Sitrus Berry"},
        "summary": "Turns S-tier Mega Charizard (98.7% Mega rate in Master Ball+ 3v3; 77.2% across All Players 3v3) into a balanced ladder squad backed by Zapdos and Armarouge.",
    },
}

TEAM_BUILDER_QA = [
    (
        "What is the best 3v3 team in Pokémon Battlegrounds (PB Ranked)?",
        "In 14-day early-January Master Ball+ 3v3 data, Armarouge + Zapdos + Mega Magearna remains a premier special-pressure core: Armarouge ranks #1 in All-Player 3v3 (17.5%) and #2 in Master Ball+ (20.5%), Zapdos adds 580-BST coverage without using the gimmick slot (76.1% early Master WR), and Magearna sits in S-tier at 100% Mega rate (75.0% early Master WR). For a physical Mega core without a 600-BST legendary, swap Magearna for #1 Master 3v3 pick Mega Golisopod (31.5% usage) + Garchomp."
    ),
    (
        "How do PB Ranked team codes work, and are there gift codes?",
        "PB Ranked does not have promotional gift codes. Instead, it has Team Codes directly under Your team in the client: click Copy team code to export your current 3v3 or 6v6 squad as a short string, or Paste a team code to import a squad across formats or devices."
    ),
    (
        "Why can't I pair Mega Charizard or Mega Golisopod with Magearna?",
        "Each team gets exactly one gimmick slot per battle. Any legendary or mythical Pokémon with 600+ BST (such as Magearna, Marshadow, Mewtwo, Deoxys or Zeraora) automatically occupies that slot—except Regigigas—so it cannot share a team with a Mega Evolution, Gigantamax or a second 600+ BST legendary."
    ),
    (
        "How many held items can a team use in 3v3 vs 6v6?",
        "Standard 3v3 allows 1 held item total across your three fighters, and 6v6 allows up to 2 held items across six fighters. No duplicate items are allowed, and whichever fighter is set to Mega Evolve cannot hold an item."
    ),
]

ARMAROUGE_QA = [
    (
        "What is the best moveset for Armarouge in PB Ranked?",
        "Master Ball+ 3v3 players overwhelmingly run Meteor Beam (97% usage), Expanding Force (76%), Armor Cannon (75%) and Aura Sphere (64%). This four-attack kit gives Armarouge long-range burst, Rock/Fighting coverage against Fire resists, and strong AoE pressure in both 3v3 and 6v6."
    ),
    (
        "What is the best held item for Armarouge in 3v3 and 6v6?",
        "Sitrus Berry (14% in Master 3v3) and Expert Belt (13% in Master 3v3, rising to 16% in Master 6v6) are Armarouge's top two items. Pick Sitrus Berry when Armarouge leads and trades blows early; pick Expert Belt when Zapdos or Garchomp takes the berry and you want extra super-effective KOs."
    ),
    (
        "Does Armarouge use the team's Gimmick slot in PB Ranked?",
        "No. Armarouge is a standard 525-BST fighter with no Mega Evolution or Gigantamax form, so it leaves your single team gimmick slot completely free for Mega Magearna, Mega Golisopod, Mega Garchomp or Marshadow."
    ),
]

MAGEARNA_QA = [
    (
        "Why does Magearna have a 99.1% Mega rate and 0% held item usage?",
        "Magearna is a 600-BST mythical fighter, so it automatically occupies your team's single gimmick slot whether you Mega Evolve it or not. Because PB Ranked forbids Mega-set fighters from holding an item, 99.1% of Master Ball+ 3v3 players take the free Mega stat upgrade on Magearna and assign the team's single held item to Armarouge or Garchomp."
    ),
    (
        "What are Magearna's best teammates in PB Ranked 3v3?",
        "Armarouge (33% teammate rate), non-Mega Garchomp (31%) and gimmick-free Zapdos (14%) are Magearna's top Master Ball+ 3v3 partners. Armarouge answers Steel and Fire threats, Garchomp covers Ground/Electric matchups without needing Mega, and Zapdos provides Flying/Fire pressure at 580 BST."
    ),
    (
        "Why is Magearna the only S-Tier fighter in Master Ball+ 3v3?",
        "Magearna consistently holds S-tier in Master Ball+ 3v3 (14.2% usage and 75.0% WR in the early-January snapshot; 68.2% across All Players 3v3 and 65.8% in All Players 6v6), driven by Steel/Fairy defensive typing, Soul-Heart snowballing and Calm Mind + Flash Cannon / Fleur Cannon scaling."
    ),
]

ZAPDOS_QA = [
    (
        "Why does Zapdos not take up the Gimmick slot in PB Ranked?",
        "PB Ranked's gimmick-slot rule applies only to legendary or mythical Pokémon with 600+ BST (except Regigigas). Zapdos sits at 580 BST, making it the highest-usage gimmick-free legendary in the game so you can freely pair it with Mega Golisopod, Mega Garchomp, Mega Charizard or Mega Magearna."
    ),
    (
        "What is the best Zapdos moveset in Master Ball+ 3v3 and 6v6?",
        "Heat Wave (89%), Roost (87%), Hurricane (84%) and Thunderbolt (54%) form the standard Master Ball+ 3v3 kit, with Roost rising to 89% in 6v6. Heat Wave punishes Steel types like Kingambit and Magearna while Roost uses PB Ranked's 30% max HP heal cap (2 uses per battle) to win attrition wars."
    ),
    (
        "Why is Zapdos #1 in Master Ball+ 6v6 usage?",
        "In 6v6's 7-minute clock with 2 held items per team, Zapdos hits 44.4% Master Ball+ usage (#1 overall) because it checks Ground bruisers, sustains twice with Roost + Sitrus Berry (15% usage), leaves your Mega slot open, and covers Steel/Grass/Water/Fighting threats in one slot."
    ),
]

BUILDS_FAQS = {
    "pokemon-battlegrounds/team-builder/index.html": [q for q, _ in TEAM_BUILDER_QA],
    "pokemon-battlegrounds/builds/armarouge/index.html": [q for q, _ in ARMAROUGE_QA],
    "pokemon-battlegrounds/builds/magearna/index.html": [q for q, _ in MAGEARNA_QA],
    "pokemon-battlegrounds/builds/zapdos/index.html": [q for q, _ in ZAPDOS_QA],
}


def action_bar(links, aria_label="Quick actions"):
    items = "".join(f'<a href="{escape(href, quote=True)}">{label}</a>' for label, href in links)
    return f'<nav class="pbg-action-bar filter-bar" aria-label="{escape(aria_label, quote=True)}">{items}</nav>'


def media_card(src_800, src_hi, alt, heading, body):
    w, h = image_dims(src_hi if src_hi else src_800)
    w8, _ = image_dims(src_800)
    srcset = f' srcset="{escape(src_800, quote=True)} {w8}w, {escape(src_hi, quote=True)} {w}w" sizes="(max-width: 760px) calc(100vw - 32px), 520px"' if src_hi else ""
    return (
        f'<div class="pbg-media-card">'
        f'<img src="{escape(src_800, quote=True)}"{srcset} width="{w}" height="{h}" loading="lazy" alt="{escape(alt, quote=True)}">'
        f'<h3>{escape(heading)}</h3>'
        f'<p>{body}</p>'
        f'</div>'
    )


def stat_bars_html(key, bst):
    st = ENTITY_STATS[key]
    order = [("HP", st["hp"]), ("Atk", st["atk"]), ("Def", st["def"]), ("SpA", st["spa"]), ("SpD", st["spd"]), ("Spe", st["spe"])]
    rows = []
    for lbl, val in order:
        pct = min(100, round(val / 150 * 100))
        rows.append(
            f'<div class="pbg-stat-row"><span>{lbl}</span>'
            f'<div class="pbg-stat-track"><div class="pbg-stat-fill" style="width:{pct}%"></div></div>'
            f'<strong>{val}</strong></div>'
        )
    return (
        f'<div class="pbg-stat-box">'
        f'<div class="pbg-stat-head"><strong>Base Stats (BST {bst})</strong><span>Ability: {escape(st["ability"])}</span></div>'
        f'<div class="pbg-stat-bars">{"".join(rows)}</div>'
        f'</div>'
    )


def build_team_builder():
    data = load_tier_data()
    route = f"{BASE}team-builder/"
    m3_by = {r["key"]: r for r in data["modes"]["master_3v3"]["list"]}
    m6_by = {r["key"]: r for r in data["modes"]["master_6v6"]["list"]}
    a3_by = {r["key"]: r for r in data["modes"]["all_3v3"]["list"]}

    # Compact fighter index embedded in page (zero external API fetch, pure client-side)
    compact_fighters = []
    seen = set()
    for bucket in (data["modes"]["master_3v3"]["list"], data["modes"]["all_3v3"]["list"], data["modes"]["master_6v6"]["list"]):
        for r in bucket:
            k = r["key"]
            if k in seen:
                continue
            seen.add(k)
            r3 = m3_by.get(k)
            r6 = m6_by.get(k)
            compact_fighters.append({
                "k": k,
                "n": r["name"],
                "ic": r["icon"],
                "t": r["types"],
                "bst": r["bst"],
                "mg": bool(r["mega"]),
                "gx": bool(r["gmax"]),
                "bd": bool(r["bond"]),
                "lg": bool(r["legendary"]),
                "fg": bool(r["fills_gimmick"]),
                "m3": {
                    "u": round(r3["usage"], 2),
                    "wr": r3["win_rate"],
                    "tr": r3["tier"],
                    "mv": [m["name"] for m in (r3.get("moves") or [])[:4]],
                } if r3 else None,
                "m6": {
                    "u": round(r6["usage"], 2),
                    "wr": r6["win_rate"],
                    "tr": r6["tier"],
                    "mv": [m["name"] for m in (r6.get("moves") or [])[:4]],
                } if r6 else None,
            })

    items_list = [it["name"] for it in data["modes"]["master_3v3"]["items"]]
    payload = {
        "fighters": compact_fighters,
        "items": items_list,
        "presets": TEAM_PRESETS,
        "build_links": BUILD_LINKS,
    }
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    preset_btns = "".join(
        f'<button type="button" class="pbg-preset-btn" data-tb-preset="{escape(pid, quote=True)}">'
        f'<strong>{escape(p["name"])}</strong><span>{escape(p["format"].upper())}</span></button>'
        for pid, p in TEAM_PRESETS.items()
    )

    # Preset breakdown cards for no-JS / direct SEO readability
    preset_cards = []
    for pid, p in TEAM_PRESETS.items():
        lookup = m6_by if p["format"] == "6v6" else m3_by
        mode_q = "master_6v6" if p["format"] == "6v6" else "master_3v3"
        members = []
        for k in p["team"]:
            r = lookup.get(k) or m3_by.get(k) or a3_by.get(k)
            if not r:
                continue
            wr = f"{r['win_rate']:.1f}% WR" if r["win_rate"] is not None else "—"
            href = BUILD_LINKS.get(k, f"{BASE}tier-list/?mode={mode_q}&amp;q={escape(r['name'], quote=True)}#all-fighters")
            members.append(
                f'<a class="pbg-chip" href="{href}">'
                f'<img class="pbg-icon" src="{escape(r["icon"], quote=True)}" width="30" height="30" alt="" loading="lazy">'
                f'<span>{escape(r["name"])} <small>{wr}</small></span></a>'
            )
        gim_label = lookup[p["gimmick"]]["name"] if p.get("gimmick") in lookup else "None"
        item_label = ", ".join(f"{lookup[k]['name']}: {it}" for k, it in p.get("items", {}).items() if k in lookup) or "None"
        preset_cards.append(
            f'<div class="pbg-detail-card">'
            f'<div class="pbg-detail-head"><div>'
            f'<h3>{escape(p["name"])} <span class="pbg-utag u-OU">{escape(p["format"].upper())}</span></h3>'
            f'<p class="pbg-detail-stats">Gimmick: {escape(gim_label)} · Held Items: {escape(item_label)}</p>'
            f'</div></div>'
            f'<div class="tier-chips" style="padding:4px 0 8px;">{"".join(members)}</div>'
            f'<p>{escape(p["summary"])}</p>'
            f'<p><a class="pbg-inline-cta" href="{route}?preset={escape(pid, quote=True)}">Load this preset in Team Builder →</a></p>'
            f'</div>'
        )

    faq_html, faq_qs = faq_block(TEAM_BUILDER_QA)
    tb_js_v = asset_hash("assets/pokemon-battlegrounds/team-builder.js")

    main_html = f'''<header class="article-head" id="guide">
<p class="eyebrow">Pokémon Battlegrounds · Interactive Planner</p>
<h1>PB Ranked Best Teams &amp; 3v3 / 6v6 Team Builder</h1>
<p class="byline">Megabonk.org · Updated {TIER_UPDATED_LABEL} · Live Rules &amp; 14-Day Master Ball+ Data ({len(compact_fighters)} Fighters · 15 Held Items)</p>
<p class="article-deck"><strong>Build, validate and share legal 3v3 and 6v6 PB Ranked squads in seconds.</strong> Pick a Master Ball+ preset or customize from {len(compact_fighters)} fighters with live 600-BST gimmick checks, held-item caps, 18-type coverage and teams saved directly in the share link.</p>
</header>

<section class="pbg-section pbg-tb-app" id="builder" data-pbg-team-builder>
<h2>Interactive 3v3 &amp; 6v6 Team Planner</h2>
<div class="pbg-tb-topbar">
  <div class="pbg-mode-tabs" role="group" aria-label="Team format">
    <button type="button" class="pbg-mode-tab is-active" data-tb-format="3v3" aria-pressed="true">3v3 · 1 Item · 1 Gimmick</button>
    <button type="button" class="pbg-mode-tab" data-tb-format="6v6" aria-pressed="false">6v6 · 2 Items · 1 Gimmick</button>
  </div>
  <div class="pbg-tb-actions">
    <button type="button" class="button" data-tb-copy>Copy Share Link</button>
    <button type="button" class="button secondary" data-tb-clear>Clear Slots</button>
    <span class="pbg-copy-msg" data-tb-copy-msg aria-live="polite"></span>
  </div>
</div>

<div class="pbg-preset-strip" aria-label="Master Ball+ team presets">{preset_btns}</div>
<div class="pbg-tb-banner is-ok" data-tb-validation aria-live="polite">Loading team validation…</div>
<div class="pbg-tb-stats" data-tb-stats></div>
<div class="pbg-tb-slots" data-tb-slots></div>

{action_bar([
    ("Armarouge Build", f"{BASE}builds/armarouge/"),
    ("Mega Magearna Build", f"{BASE}builds/magearna/"),
    ("Zapdos 580-BST Build", f"{BASE}builds/zapdos/"),
    ("Filter Gimmick-Free Legends", f"{BASE}tier-list/?filter=free-legend&sort=usage#all-fighters"),
    (f"Full {len(compact_fighters)}-Fighter Tier List", f"{BASE}tier-list/?mode=master_3v3&sort=winrate#all-fighters"),
    ("Ranks &amp; Gimmick Rules", f"{BASE}ranks/#gimmicks"),
], "Team builder quick routes")}

<div class="pbg-tb-subhead">
  <h2>18-Type Defensive Coverage</h2>
  <p class="byline">Format: weaknesses (−) / resistances &amp; immunities (+) across your active team slots.</p>
</div>
<div class="pbg-tb-coverage" data-tb-coverage></div>

<div class="pbg-tb-subhead">
  <h2>Add Fighters ({len(compact_fighters)} Roster)</h2>
</div>
<div class="pbg-tb-picker-bar">
  <input type="search" data-tb-search placeholder="Search fighter, type or move (e.g. Garchomp, Fire, Roost)…" aria-label="Search roster to add to team">
  <select data-tb-filter aria-label="Filter roster pool">
    <option value="ou">OU Staples (≥4.5% usage)</option>
    <option value="all">All {len(compact_fighters)} Fighters</option>
    <option value="free-legend">Gimmick-Free Legends (&lt;600 BST / Regigigas)</option>
    <option value="mega">Has Mega Evolution</option>
    <option value="gmax">Has Gigantamax</option>
  </select>
</div>
<div class="pbg-tb-picker" data-tb-picker></div>
<script id="pbg-tb-data" type="application/json">{payload_json}</script>
</section>

<section class="pbg-section" id="best-teams">
<h2>Best Master Ball+ 3v3 &amp; 6v6 Teams (Ready Presets)</h2>
<p class="pbg-prose">Every preset below reflects real 14-day Master Ball+ teammate synergies ({data["modes"]["master_3v3"]["teams"]:,} 3v3 teams and {data["modes"]["master_6v6"]["teams"]:,} 6v6 teams). Click any preset link to load it directly into the planner above and share your modified URL.</p>
<div class="pbg-detail-grid">{"".join(preset_cards)}</div>
{shot("/assets/pokemon-battlegrounds/images/usage-master-6v6-800.webp", "PB Ranked official Usage page for 6v6 Master Ball+ Last 14 Days showing Zapdos #1 at 44.5% usage, Armarouge #2 at 38.8%, Garchomp #3 at 30.2%, Kingambit #4 and Golisopod #5", "/assets/pokemon-battlegrounds/images/usage-master-6v6-1020.webp")}
</section>

<section class="pbg-section" id="team-codes">
<h2>How PB Ranked Team Codes Work (No Gift Codes)</h2>
<p class="pbg-prose">Players searching for <strong>PB Ranked codes</strong> or <strong>PB Ranked team codes</strong> should note that the game has <strong>no promotional gift codes</strong>—every fighter is unlocked through gameplay or Star Road. Instead, PB Ranked includes built-in <strong>Team Codes</strong> directly underneath <em>Your team</em> on {ext(GAME, "pbranked.com")}:</p>
<ol class="pbg-prose">
  <li>Build and verify your 3v3 or 6v6 squad in the interactive planner above (making sure your 600-BST gimmick and held-item caps pass with a green banner).</li>
  <li>Inside pbranked.com, enter those exact fighters, moves, Mega/Gimmick toggle and held items under <strong>Your team</strong>.</li>
  <li>Click <strong>Copy team code</strong> to export a compact string you can paste on your phone, PC or share with friends using <strong>Paste a team code</strong>.</li>
</ol>
{shot("/assets/pokemon-battlegrounds/images/usage-held-items-800.webp", "PB Ranked official Held Items usage table for Master Ball+ 3v3 showing Sitrus Berry #1 at 31.8%, Expert Belt #2 at 14.6%, Assault Vest #3 at 7.6% and all 15 held items", "/assets/pokemon-battlegrounds/images/usage-held-items-1020.webp")}
</section>

{faq_html}
<p><a href="#guide">Back to top ↑</a></p>'''

    extra_head = f'<script defer src="/assets/pokemon-battlegrounds/team-builder.js?v={tb_js_v}"></script>'
    html = inner_shell(
        route,
        "PB Ranked Best Teams & 3v3 / 6v6 Team Builder",
        f"Build and share legal PB Ranked 3v3 & 6v6 teams with 600-BST gimmick rules, held item caps, 18-type coverage and 6 Master Ball+ presets ({len(compact_fighters)} fighters).",
        "/assets/pokemon-battlegrounds/images/usage-master-6v6-1020.webp",
        "database",
        main_html,
        extra_head=extra_head,
    )
    out = ROOT / "pokemon-battlegrounds/team-builder/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_html(out, html, encoding="utf-8")
    return {"route": route, "rel": "pokemon-battlegrounds/team-builder/index.html", "questions": faq_qs, "tb_hash": tb_js_v}


def _mode_table(data, key):
    labels = [
        ("master_3v3", "3v3 · Master Ball+"),
        ("all_3v3", "3v3 · All Players"),
        ("master_6v6", "6v6 · Master Ball+"),
        ("all_6v6", "6v6 · All Players"),
    ]
    rows = []
    for mk, lbl in labels:
        r = next((x for x in data["modes"][mk]["list"] if x["key"] == key), None)
        if not r:
            continue
        wr = f"{r['win_rate']:.1f}%" if r["win_rate"] is not None else "—"
        mv = ", ".join(f"{escape(m['name'])} ({m['pct']}%)" for m in (r.get("moves") or [])[:4]) or "—"
        mt = ", ".join(f"{escape(m['name'])} ({m['pct']}%)" for m in (r.get("mates") or [])[:3]) or "—"
        rows.append([
            f"<strong>{lbl}</strong>",
            f"#{r['rank']} ({r['tier']})",
            f"{r['usage']:.2f}% ({r['uses']:,})",
            wr,
            f"{r['lead']:.1f}%",
            mv,
            mt,
        ])
    return table("Cross-ladder performance across all four PB Ranked modes", ["Mode", "Rank & Tier", "Usage (Teams)", "Win Rate", "Lead %", "Top 4 Moves", "Top 3 Teammates"], rows)


def _render_entity_build(spec):
    data = load_tier_data()
    key = spec["key"]
    slug = spec["slug"]
    route = f"{BASE}builds/{slug}/"
    r3 = next(x for x in data["modes"]["master_3v3"]["list"] if x["key"] == key)
    r6 = next(x for x in data["modes"]["master_6v6"]["list"] if x["key"] == key)
    a3 = next(x for x in data["modes"]["all_3v3"]["list"] if x["key"] == key)

    moves_top4 = " / ".join(f"{m['name']} ({m['pct']}%)" for m in r3["moves"][:4])
    mates_top3 = ", ".join(f"{m['name']} ({m['pct']}%)" for m in r3["mates"][:3])
    preset_url = f"{BASE}team-builder/?preset={spec['preset']}"
    tier_url = f"{BASE}tier-list/?mode=master_3v3&q={escape(r3['name'], quote=True)}#all-fighters"

    slots_html = "".join(
        f'<div class="pbg-loadout-slot">'
        f'<img class="pbg-icon-lg" src="{escape(s["icon"], quote=True)}" width="38" height="38" alt="" loading="eager">'
        f'<div><div class="slot-k">{escape(s["k"])}</div><div class="slot-v">{escape(s["v"])}</div><div class="slot-n">{escape(s["n"])}</div></div>'
        f'</div>'
        for s in spec["slots"](r3, r6, a3)
    )

    media_html = "".join(media_card(*mc) for mc in spec["media_cards"](r3, r6))
    faq_html, faq_qs = faq_block(spec["qa"])

    main_html = f'''<header class="article-head" id="guide">
<p class="eyebrow">Pokémon Battlegrounds · Single-Fighter Build</p>
<h1>{escape(spec["h1"])}</h1>
<p class="byline">Megabonk.org · Updated {TIER_UPDATED_LABEL} · Verified against 14-Day Master Ball+ Ladder ({data["modes"]["master_3v3"]["teams"]:,} 3v3 / {data["modes"]["master_6v6"]["teams"]:,} 6v6 teams)</p>
<p class="article-deck">{spec["deck"](r3, r6, a3)}</p>
</header>

<section class="pbg-loadout" aria-label="Recommended PB Ranked build">
  <div class="pbg-loadout-head">
    <span class="pbg-loadout-title">{escape(spec["loadout_title"])}</span>
    <span class="pbg-budget-pill">{escape(spec["pill"](r3, r6))}</span>
  </div>
  <div class="pbg-loadout-grid">{slots_html}</div>
  <p class="pbg-loadout-summary"><strong>Core moves (Master 3v3):</strong> {escape(moves_top4)}. <strong>Top partners:</strong> {escape(mates_top3)}. <a class="pbg-inline-cta" href="{preset_url}">Load this exact squad in the Team Builder →</a></p>
  {action_bar(spec["action_links"](r3, preset_url, tier_url), f"{r3['name']} next build actions")}
</section>

<nav class="pbg-toc" aria-label="On this page">
  <a href="#setup">Moves &amp; Official Data</a>
  <a href="#stats">Base Stats &amp; 4-Mode Split</a>
  <a href="#gameplay">Real-Time Combat Plan</a>
  <a href="#alternatives">Item &amp; Teammate Swaps</a>
  <a href="#mistakes">Common Mistakes</a>
  <a href="#faq">FAQ</a>
</nav>

<section class="pbg-section" id="setup">
<h2>Core Setup, Moveset &amp; Live Ladder Evidence</h2>
<p class="pbg-prose">{spec["setup_intro"](r3, r6, a3)}</p>
<div class="pbg-media-grid">{media_html}</div>
</section>

<section class="pbg-section" id="stats">
<h2>Base Stats &amp; 4-Mode Performance Breakdown</h2>
<p class="pbg-prose">{spec["stats_intro"](r3, r6, a3)}</p>
{stat_bars_html(key, r3["bst"])}
{_mode_table(data, key)}
</section>

<section class="pbg-section" id="gameplay">
<h2>Real-Time Battle Plan (3v3 &amp; 6v6 Execution)</h2>
<ol class="pbg-prose pbg-steps">{"".join(f"<li>{step}</li>" for step in spec["steps"])}</ol>
</section>

<section class="pbg-section" id="alternatives">
<h2>Held Item, Move &amp; Teammate Alternatives</h2>
{table(f"{r3['name']} build swaps and trade-offs", ["Situation / Matchup", "Recommended Swap", "Why It Works"], spec["swaps"])}
</section>

<section class="pbg-section" id="mistakes">
<h2>Common Mistakes to Avoid</h2>
<ul class="pbg-prose">{"".join(f"<li>{m}</li>" for m in spec["mistakes"])}</ul>
</section>

{faq_html}
<p><a href="#guide">Back to top ↑</a></p>'''

    html = inner_shell(
        route,
        spec["title"],
        spec["description"],
        spec["og_image"],
        "build",
        main_html,
    )
    out = ROOT / f"pokemon-battlegrounds/builds/{slug}/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_html(out, html, encoding="utf-8")
    return {"route": route, "rel": f"pokemon-battlegrounds/builds/{slug}/index.html", "questions": faq_qs}


def build_armarouge():
    return _render_entity_build({
        "key": "armarouge",
        "slug": "armarouge",
        "preset": "armarouge-zapdos-magearna",
        "title": "Best Armarouge Build in PB Ranked (3v3 & 6v6)",
        "description": "Best Armarouge build in PB Ranked: Meteor Beam, Expanding Force, Armor Cannon, Aura Sphere, Sitrus Berry vs Expert Belt, and top 3v3 & 6v6 teammates.",
        "h1": "Best Armarouge Build in Pokémon Battlegrounds",
        "og_image": "/assets/pokemon-battlegrounds/images/usage-armarouge-1020.webp",
        "loadout_title": "Ranged Burst Core · Armarouge (525 BST)",
        "pill": lambda r3, r6: f"#{r3['rank']} Master 3v3 ({r3['usage']:.1f}%) · Gimmick-Free",
        "deck": lambda r3, r6, a3: (
            f"<strong>Armarouge is the #1 most-used fighter in PB Ranked All-Player 3v3 ({a3['usage']:.1f}% usage, {a3['win_rate']:.1f}% WR)</strong> "
            f"and #{r3['rank']} in Master Ball+ 3v3 ({r3['usage']:.1f}% usage, {r3['uses']:,} teams, {r3['win_rate']:.1f}% early-January WR), "
            f"plus #{r6['rank']} in Master Ball+ 6v6 ({r6['usage']:.1f}%). "
            f"At 525 BST with no Mega form, it delivers high-burst ranged pressure while leaving your team's Gimmick slot completely open."
        ),
        "slots": lambda r3, r6, a3: [
            {"icon": r3["icon"], "k": "Fighter & Role", "v": "Armarouge · Fire / Psychic", "n": "125 SpA ranged wallbreaker; Flash Fire immunity"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0145.webp", "k": "Best Partner #1", "v": "Zapdos (27% 3v3 / 57% 6v6)", "n": "580 BST gimmick-free pivot covering Water & Ground"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0801s.webp", "k": "Gimmick Finisher", "v": "Mega Magearna or Golisopod", "n": "Armarouge frees your single team Gimmick slot"},
            {"icon": r3["icon"], "k": "Held Item", "v": "Sitrus Berry (14%) / Expert Belt (13%)", "n": "Sitrus for 3v3 lead trades; Expert Belt in 6v6 (16%)"},
        ],
        "action_links": lambda r3, preset_url, tier_url: [
            ("Edit Armarouge 3v3 Core", preset_url),
            ("Armarouge + Golisopod Team", f"{BASE}team-builder/?preset=armarouge-golisopod-ursaluna"),
            ("Inspect Armarouge in Tier List", tier_url),
            ("Filter All Fire Fighters", f"{BASE}tier-list/?mode=master_3v3&type=Fire&sort=winrate#all-fighters"),
            ("Mega Magearna Build", f"{BASE}builds/magearna/"),
            ("Zapdos 580-BST Build", f"{BASE}builds/zapdos/"),
        ],
        "setup_intro": lambda r3, r6, a3: (
            "Armarouge dominates PB Ranked's real-time arena because all four of its core moves threaten from mid-to-long range without forcing it into melee trades. "
            "<strong>Meteor Beam (97%)</strong> punishes Flying and Fire switch-ins while threatening Zapdos and Charizard, <strong>Expanding Force (76%)</strong> pressures clustered targets, "
            "<strong>Armor Cannon (75%)</strong> deletes Steel walls like Magearna and Kingambit, and <strong>Aura Sphere (64%)</strong> removes Dark and Rock checks reliably."
        ),
        "media_cards": lambda r3, r6: [
            ("/assets/pokemon-battlegrounds/images/usage-armarouge-800.webp", "/assets/pokemon-battlegrounds/images/usage-armarouge-1020.webp",
             "PB Ranked official Master Ball+ 3v3 Usage breakdown for Armarouge showing Meteor Beam 97%, Expanding Force 76%, Armor Cannon 75%, Aura Sphere 65% and top teammates Zapdos, Golisopod and Ursaluna",
             "Official Master Ball+ moves & teammates",
             "Meteor Beam (97%) is nearly universal; Calm Mind (31%) appears as a fifth-slot swap over Aura Sphere in bulky 3v3 matchups."),
            ("/assets/pokemon-battlegrounds/images/battle-hud-800.webp", "/assets/pokemon-battlegrounds/images/battle-hud-960.webp",
             "PB Ranked real-time 3v3 battle HUD showing active move bar 1 to 4, bench switching on Z/X/C and WASD manual steering",
             "Manual spacing & move-bar cycling",
             "Keep Armarouge at mid-range using WASD or arena drag so Meteor Beam and Armor Cannon land before melee bruisers close the gap."),
            ("/assets/pokemon-battlegrounds/images/ranged-ko-800.webp", "/assets/pokemon-battlegrounds/images/ranged-ko-960.webp",
             "PB Ranked real-time arena ranged beam knockout demonstrating projectile positioning",
             "Punishing predictable approaches",
             "Hold Armor Cannon until the opponent burns their 1.5 s Dodge dash or commits to a linear lunge, then chain Expanding Force."),
            ("/assets/pokemon-battlegrounds/images/usage-held-items-800.webp", "/assets/pokemon-battlegrounds/images/usage-held-items-1020.webp",
             "PB Ranked official Master Ball+ Held Items chart showing Sitrus Berry #1 and Expert Belt #2",
             "Sitrus Berry vs Expert Belt priority",
             "Because 3v3 allows only 1 held item per team, give Sitrus Berry to Armarouge when leading (34.3% lead rate) or Expert Belt when sweeping."),
        ],
        "stats_intro": lambda r3, r6, a3: (
            "With <strong>125 Special Attack</strong>, <strong>100 Defense</strong> and <strong>Flash Fire</strong>, Armarouge wins ranged firefights and absorbs opposing Fire moves from Charizard or Heat Wave Zapdos. "
            "Its 75 Speed keeps passive dodge rate moderate (~29%), so active Guard timing (<kbd>Shift</kbd>/<kbd>G</kbd>) against Ground and Dark bursts is what separates Master Ball+ climbers from lower-rank players."
        ),
        "steps": [
            "<strong>Lead or pivot cleanly (34.3% lead rate in Master 3v3):</strong> Open with Armarouge against Steel, Ice or Fire-weak leads. Fire Meteor Beam first to force an early Dodge, then follow with Armor Cannon.",
            "<strong>Respect the 10 s bench cooldown:</strong> If you lead into Garchomp or Swampert, stay active only until the 4 s minimum field timer clears, brace one hit with Guard (65% damage cut), and switch straight into Zapdos.",
            "<strong>Pair with a Mega or 600-BST closer:</strong> Let Armarouge chip bulky cores down to half HP, then bring in Mega Magearna (which pairs with Armarouge on 33% of Magearna teams) or Mega Golisopod (18% of Armarouge teams) to clean up during Sudden Death.",
            "<strong>In 6v6 (38.7% Master usage):</strong> Drop lead rate to ~12% and bring Armarouge in mid-match with Expert Belt (16% item share) to break Steel/Grass cores once faster threats are chipped.",
        ],
        "swaps": [
            ["<strong>Facing heavy Calm Mind / stall teams</strong>", "Swap Aura Sphere → Calm Mind (31% Master 3v3)", "Boosts Special Attack and Special Defense up to twice per switch-in (+1.5× / +2×) before unleashing Armor Cannon."],
            ["<strong>Team already uses Sitrus Berry on Zapdos</strong>", "Run Expert Belt (13% 3v3 / 16% 6v6) or Assault Vest (5% / 8%)", "Expert Belt rewards Armarouge's 4-type super-effective coverage; Assault Vest helps survive Special mirrors when skipping Calm Mind."],
            ["<strong>Need a physical Mega closer instead of Magearna</strong>", "Pair Armarouge + Zapdos + Mega Golisopod", "Golisopod (18% partner rate) punishes Dark and Psychic counters with Leech Life and First Impression."],
        ],
        "mistakes": [
            "<strong>Dumping Armor Cannon on cooldown while the enemy has Dodge ready:</strong> Wait for a 1.5 s Dodge burn or beam lock before firing your highest-impact move.",
            "<strong>Running Assault Vest alongside Calm Mind:</strong> Assault Vest restricts status moves—pair Assault Vest only with the 4-attack Meteor Beam / Expanding Force / Armor Cannon / Aura Sphere kit.",
            "<strong>Leaving Ground weakness uncovered:</strong> Pairing Armarouge with two Ground-weak Steel/Fire teammates hands Garchomp and Ursaluna free sweeps—always include a Flying or Water/Bug check like Zapdos or Golisopod.",
        ],
        "qa": ARMAROUGE_QA,
    })


def build_magearna():
    return _render_entity_build({
        "key": "magearna",
        "slug": "magearna",
        "preset": "armarouge-zapdos-magearna",
        "title": "Best Magearna Build in PB Ranked (Solo S-Tier Mega)",
        "description": "Solo S-Tier Magearna build in PB Ranked (62.6% WR): why 99.1% run Mega Magearna with no item, Flash Cannon + Calm Mind moveset and best partners.",
        "h1": "Best Magearna Build in Pokémon Battlegrounds (S-Tier Mega)",
        "og_image": "/assets/pokemon-battlegrounds/images/usage-magearna-1020.webp",
        "loadout_title": "S-Tier Finisher · Mega Magearna (600 BST)",
        "pill": lambda r3, r6: f"S-Tier · {r3['win_rate']:.1f}% Master WR · {r3['mega_rate']:.0f}% Mega",
        "deck": lambda r3, r6, a3: (
            f"<strong>Magearna anchors S-Tier in Master Ball+ 3v3</strong>, combining OU usage ({r3['usage']:.1f}%, {r3['uses']:,} teams) "
            f"with a <strong>{r3['win_rate']:.1f}% early-January Master win rate</strong> ({a3['win_rate']:.1f}% in All Players 3v3 and 65.8% in All Players 6v6). "
            f"Because its 600 BST already fills your team's single Gimmick slot, <strong>{r3['mega_rate']:.0f}% of Master Ball+ players Mega Evolve Magearna</strong> and put their held item on Armarouge or Garchomp."
        ),
        "slots": lambda r3, r6, a3: [
            {"icon": r3["icon"], "k": "Fighter & Gimmick", "v": "Mega Magearna · Steel / Fairy", "n": "99.1% Mega rate; 600 BST occupies team Gimmick slot"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0936.webp", "k": "Best Partner #1", "v": "Armarouge (33% 3v3 / 60% 6v6)", "n": "Answers opposing Steel/Fire and carries Sitrus/Belt"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0445.webp", "k": "Best Partner #2", "v": "Non-Mega Garchomp (31% 3v3)", "n": "600 BST non-legendary; zero gimmick conflict"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0145.webp", "k": "Best Partner #3", "v": "Zapdos (14% 3v3 / 57% 6v6)", "n": "580 BST gimmick-free legend covering Ground/Fire"},
        ],
        "action_links": lambda r3, preset_url, tier_url: [
            ("Load Mega Magearna 3v3 Core", preset_url),
            ("Load Master 6v6 Magearna Core", f"{BASE}team-builder/?preset=master-6v6-core"),
            ("Inspect Magearna in Tier List", tier_url),
            ("Filter All Steel Fighters", f"{BASE}tier-list/?mode=master_3v3&type=Steel&sort=winrate#all-fighters"),
            ("Armarouge Build", f"{BASE}builds/armarouge/"),
            ("600-BST Gimmick Rules", f"{BASE}ranks/#gimmicks"),
        ],
        "setup_intro": lambda r3, r6, a3: (
            "Magearna's build decision is unique in PB Ranked: <strong>never waste a held item on non-Mega Magearna</strong>. "
            "Since any 600+ BST mythical automatically consumes your team's single gimmick slot, toggling Mega Evolution (<kbd>M</kbd> in battle) costs zero extra team-slot budget while massively boosting bulk and offense. "
            "Its Master Ball+ 3v3 kit centers on <strong>Flash Cannon (92%)</strong>, <strong>Calm Mind (72%)</strong>, <strong>Fleur Cannon (63%)</strong> and <strong>Charge Beam (42%)</strong>."
        ),
        "media_cards": lambda r3, r6: [
            ("/assets/pokemon-battlegrounds/images/usage-magearna-800.webp", "/assets/pokemon-battlegrounds/images/usage-magearna-1020.webp",
             "PB Ranked official Master Ball+ 3v3 Usage breakdown for Magearna showing 63% win rate, 99% Mega Evolve rate, Flash Cannon 93%, Calm Mind 72%, Fleur Cannon 62% and top teammates Armarouge and Garchomp",
             "Official Master Ball+ 99% Mega breakdown",
             "99.1% Mega rate in 3v3 and 99.7% in 6v6 prove that Mega Magearna is strictly superior to held-item Magearna."),
            ("/assets/pokemon-battlegrounds/images/mega-evolve-800.webp", "/assets/pokemon-battlegrounds/images/mega-evolve-960.webp",
             "PB Ranked real-time Mega Evolution activation aura with MEGA EVOLVED confirmation bar",
             "Triggering Mega (M) at the right moment",
             "Press M as soon as Magearna enters on a favorable Dragon, Fairy or Psychic matchup so Soul-Heart and Calm Mind snowball immediately."),
            ("/assets/pokemon-battlegrounds/images/usage-master-6v6-800.webp", "/assets/pokemon-battlegrounds/images/usage-master-6v6-1020.webp",
             "PB Ranked official Master Ball+ 6v6 Usage ladder showing Zapdos, Armarouge, Garchomp, Kingambit and Golisopod",
             "6v6 late-game win condition",
             "In 6v6, Magearna leads only 8.3% of the time—save it for mid-to-late game while Armarouge (60%) and Zapdos (57%) wear down Fire checks."),
            ("/assets/pokemon-battlegrounds/images/battle-hud-800.webp", "/assets/pokemon-battlegrounds/images/battle-hud-960.webp",
             "PB Ranked real-time battle HUD showing moves 1 to 4, Guard and Mega Evolve button",
             "Playing around the 2-boost cap",
             "PB Ranked caps stat-raising moves like Calm Mind at 2 uses per stay on the field—stack twice behind Guard, then sweep with Flash Cannon."),
        ],
        "stats_intro": lambda r3, r6, a3: (
            "Even before Mega Evolving, Magearna's base <strong>80 HP / 115 Def / 115 SpD / 130 SpA</strong> and <strong>Steel/Fairy</strong> typing resist nine types (plus Dragon and Poison immunities) with only two weaknesses: Fire and Ground. "
            "Low base Speed (65) means you should rely on <strong>Guard (65% damage cut)</strong> rather than outrunning opponents, then punish missed Fire/Ground cooldowns with Fleur Cannon."
        ),
        "steps": [
            "<strong>Keep Magearna in the back (20.6% lead in 3v3, 8.3% in 6v6):</strong> Let Garchomp (49.2% lead) or Armarouge (34.3% lead) scout the opponent's Fire or Ground threat first.",
            "<strong>Mega Evolve immediately on entry (<kbd>M</kbd>):</strong> Activate Mega Evolution once you switch into a resisted Dragon, Fairy, Ice or Psychic attacker.",
            "<strong>Use both Calm Mind charges cleanly:</strong> Remember PB Ranked's limited-move rule—stat boosts work twice per switch-in (+1 = 1.5×, +2 = 2×). Brace incoming burst with Guard (<kbd>Shift</kbd>/<kbd>G</kbd>) between casts.",
            "<strong>Close out with Flash Cannon + Fleur Cannon:</strong> Use Flash Cannon (92% pick) for steady chip and Fleur Cannon (63%) to secure KOs that trigger Soul-Heart.",
        ],
        "swaps": [
            ["<strong>Facing Steel-heavy lobbies (Kingambit / Lucario)</strong>", "Swap Charge Beam → Aura Sphere (31% Master 3v3)", "Gives guaranteed Fighting coverage against Kingambit, Ursaluna and opposing Steel walls."],
            ["<strong>Want wider Fairy AoE without Fleur recoil</strong>", "Swap Charge Beam → Dazzling Gleam (26% Master 3v3)", "Safer consistent Fairy pressure alongside Flash Cannon when you already have Zapdos for Electric coverage."],
            ["<strong>Need to check Fire + Ground leads safely</strong>", "Pair Magearna with Armarouge (Sitrus Berry) + Garchomp or Zapdos", "Covers both of Magearna's only weaknesses without touching your single Gimmick slot."],
        ],
        "mistakes": [
            "<strong>Trying to pair Magearna with Mega Golisopod or Mega Charizard:</strong> Magearna's 600 BST locks the team's gimmick slot—always pair it with non-Mega/sub-600 teammates.",
            "<strong>Forgetting to toggle Mega Evolution in the team builder:</strong> Non-Mega Magearna still eats your gimmick slot while leaving massive stats on the table.",
            "<strong>Leading Magearna blind into Armarouge or Garchomp:</strong> Fire and Ground are the two most common offensive types in Master Ball+; scout them with Zapdos or Armarouge first.",
        ],
        "qa": MAGEARNA_QA,
    })


def build_zapdos():
    return _render_entity_build({
        "key": "zapdosRG",
        "slug": "zapdos",
        "preset": "zapdos-garchomp-golisopod",
        "title": "Best Zapdos Build in PB Ranked (580-BST Core)",
        "description": "Best Zapdos build in PB Ranked (#1 Master 6v6, #2 3v3): Heat Wave, Roost, Hurricane, Thunderbolt, Sitrus Berry and gimmick-free Mega partners.",
        "h1": "Best Zapdos Build in Pokémon Battlegrounds (580-BST Core)",
        "og_image": "/assets/pokemon-battlegrounds/images/usage-zapdos-1020.webp",
        "loadout_title": "Gimmick-Free Legend Pivot · Zapdos (580 BST)",
        "pill": lambda r3, r6: f"#{r6['rank']} Master 6v6 ({r6['usage']:.1f}%) · #{r3['rank']} 3v3 · Gimmick-Free",
        "deck": lambda r3, r6, a3: (
            f"<strong>Zapdos is the #1 fighter in Master Ball+ 6v6 ({r6['usage']:.1f}% usage) and an S-tier staple in Master Ball+ 3v3 (#{r3['rank']} at {r3['usage']:.1f}%, {r3['win_rate']:.1f}% early-January WR; #2 All-Player 3v3 at {a3['usage']:.1f}%, {a3['win_rate']:.1f}% WR).</strong> "
            f"Its secret weapon is PB Ranked's 600-BST gimmick threshold: at exactly <strong>580 BST</strong>, Zapdos delivers legendary stats while leaving your team's Mega Evolution or Gigantamax slot completely open."
        ),
        "slots": lambda r3, r6, a3: [
            {"icon": r3["icon"], "k": "Fighter & Rule Edge", "v": "Zapdos · Electric / Flying", "n": "580 BST legendary — does NOT fill Gimmick slot"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0936.webp", "k": "Best Partner #1", "v": "Armarouge (41% 3v3 / 49% 6v6)", "n": "Forms the #1 ranged special duo in Master Ball+"},
            {"icon": "/assets/pokemon-battlegrounds/portraits/0768.webp", "k": "Best Mega Partner", "v": "Mega Golisopod (21% 3v3)", "n": "Uses the Mega slot Zapdos leaves open"},
            {"icon": r3["icon"], "k": "Held Item", "v": "Sitrus Berry (16%) / Expert Belt (8%)", "n": "Stacks with 2× Roost heals (30% HP each)"},
        ],
        "action_links": lambda r3, preset_url, tier_url: [
            ("Load Zapdos + Mega Golisopod 3v3", preset_url),
            ("Load Zapdos + Armarouge + Magearna", f"{BASE}team-builder/?preset=armarouge-zapdos-magearna"),
            ("Inspect Zapdos in Tier List", tier_url),
            ("Browse All Gimmick-Free Legends", f"{BASE}tier-list/?filter=free-legend&sort=usage#all-fighters"),
            ("Armarouge Build", f"{BASE}builds/armarouge/"),
            ("Mega Magearna Build", f"{BASE}builds/magearna/"),
        ],
        "setup_intro": lambda r3, r6, a3: (
            "Zapdos is the ultimate glue fighter in PB Ranked because its movepool solves every top Master Ball+ matchup at once: "
            "<strong>Heat Wave (89%)</strong> melts Steel threats like Magearna, Kingambit and Lucario, <strong>Roost (87% 3v3 / 89% 6v6)</strong> restores 30% max HP twice per match, "
            "<strong>Hurricane (84%)</strong> hits Grass/Fighting/Bug bruisers hard, and <strong>Thunderbolt (54% 3v3 / 71% All 3v3)</strong> punishes Water and Flying opponents."
        ),
        "media_cards": lambda r3, r6: [
            ("/assets/pokemon-battlegrounds/images/usage-zapdos-800.webp", "/assets/pokemon-battlegrounds/images/usage-zapdos-1020.webp",
             "PB Ranked official Master Ball+ 3v3 Usage breakdown for Zapdos showing Heat Wave 89%, Roost 87%, Hurricane 84%, Thunderbolt 55% and top teammates Armarouge 41%, Golisopod 21% and Garchomp 10%",
             "Official Master Ball+ moves & synergy",
             "Heat Wave (89%) and Roost (87%) are non-negotiable; 41% of Master 3v3 Zapdos teams also run Armarouge."),
            ("/assets/pokemon-battlegrounds/images/usage-master-6v6-800.webp", "/assets/pokemon-battlegrounds/images/usage-master-6v6-1020.webp",
             "PB Ranked official Master Ball+ 6v6 Usage leaderboard showing Zapdos ranked #1 at 44.5% usage",
             "#1 most-picked fighter in Master 6v6",
             "At 44.4% usage in 6v6, Zapdos anchors almost half of all Master Ball+ teams alongside Armarouge (49%) and Garchomp (36%)."),
            ("/assets/pokemon-battlegrounds/images/arena-clash-800.webp", "/assets/pokemon-battlegrounds/images/arena-clash-960.webp",
             "PB Ranked real-time arena skirmish demonstrating spacing and mobility around melee threats",
             "Kiting melee bruisers with 100 Speed",
             "100 base Speed (~38% passive dodge rate) lets Zapdos kite Golisopod, Ursaluna and Garchomp while tagging them with Heat Wave and Hurricane."),
            ("/assets/pokemon-battlegrounds/images/battle-hud-800.webp", "/assets/pokemon-battlegrounds/images/battle-hud-960.webp",
             "PB Ranked real-time battle HUD showing 4-minute clock, move cooldowns and Mega button",
             "Timing both Roost heals before Sudden Death",
             "Each fighter can only heal twice per battle (30% max HP each)—use Roost safely after forcing an enemy switch or before Sudden Death hits 4× damage."),
        ],
        "stats_intro": lambda r3, r6, a3: (
            "Zapdos brings an all-around <strong>90 HP / 85 Def / 125 SpA / 90 SpD / 100 Spe (580 BST)</strong> profile with zero 4× weaknesses (only Ice and Rock hit for 2×) and a Ground immunity that shuts down Earthquake Garchomp and Ursaluna. "
            "Unlike 600-BST legendaries, it never blocks your team's Mega slot—check all other <a href=\"/pokemon-battlegrounds/tier-list/?filter=free-legend#all-fighters\">gimmick-free legendaries in the Tier List</a>."
        ),
        "steps": [
            "<strong>Lead comfortably in 3v3 (34.0% lead rate):</strong> Zapdos has very few losing leads—pressure Ground/Fighting leads with Hurricane and Steel leads with Heat Wave.",
            "<strong>Save Roost for ~55–65% HP:</strong> Because PB Ranked caps healing moves at 2 uses per match (30% max HP each), casting Roost too early wastes healing while waiting until Sudden Death risks getting burst down.",
            "<strong>Give Zapdos Sitrus Berry (16% Master 3v3 / 15% 6v6):</strong> Sitrus Berry + two Roost casts turns Zapdos into the hardest-to-KO pivot in the meta, letting your Mega Golisopod or Mega Garchomp clean up.",
            "<strong>Watch for Armarouge Meteor Beam:</strong> Rock is one of Zapdos's only two weaknesses—use Guard (<kbd>Shift</kbd>/<kbd>G</kbd>) when Armarouge starts charging Meteor Beam, then pivot to Garchomp or Golisopod.",
        ],
        "swaps": [
            ["<strong>Want guaranteed accuracy against fast dodgers</strong>", "Swap Thunderbolt → Shock Wave (23% Master 3v3)", "Useful in high-Speed lobbies where missed beams cost tempo, while keeping Heat Wave + Roost + Hurricane intact."],
            ["<strong>Facing bulky Special walls (Assault Vest / Calm Mind)</strong>", "Swap Thunderbolt → Drill Peck (21% Master 3v3)", "Taps Zapdos's 90 Attack to chip Special walls like Magearna or Gardevoir."],
            ["<strong>Playing mobile Auto / Hybrid Touch mode</strong>", "Use Zapdos + Garchomp + Mega Gardevoir preset", "Load our Beginner Auto 3v3 preset in Team Builder for forgiving bulk, automatic dodging and easy Roost sustain."],
        ],
        "mistakes": [
            "<strong>Burning both Roost charges in the first minute:</strong> You only get 2 heals per fighter per battle—save the second Roost for mid-game trades before Sudden Death.",
            "<strong>Dropping Heat Wave for double Electric attacks:</strong> Without Heat Wave (89% pick), Steel walls like Magearna and Kingambit wall Zapdos effortlessly.",
            "<strong>Ignoring Meteor Beam leads:</strong> Armarouge (35.4% usage) carries Meteor Beam on 97% of sets—always respect the Rock burst with Guard or a clean switch.",
        ],
        "qa": ZAPDOS_QA,
    })


def build_all():
    return [
        build_team_builder(),
        build_armarouge(),
        build_magearna(),
        build_zapdos(),
    ]
