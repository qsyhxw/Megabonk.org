#!/usr/bin/env python3
"""Deterministic generator for Megabonk Build Planner (/guides/builds/builder/).

Single source of truth:
- data/entity-catalog.json (v1.0.69 characters, weapons, tomes, items & icons)
- database/weapons/index.html & database/tomes/index.html (effects, unlocks, best-for)
- data/character-build-signals.json (all 21 characters' Top 30 ranked presets; maps astronat -> spaceman)
- data/leaderboard-meta.json (overall Top 100 weapon/tome/item usage rates)
- data/megabonk-tier-maker-presets.json (v1.0.69 editorial tier badges)

Zero third-party dependencies. Supports --self-test (coverage + section assertions + minus-1 mutation + 3-pass idempotency).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPDATED_DATE = "2026-12-27"
UPDATED_HUMAN = "December 27, 2026"
PAGE_URL = "https://megabonk.org/guides/builds/builder/"
CANONICAL_REL = "guides/builds/builder/index.html"
CSS_REL = "assets/megabonk/build-planner.css"
JS_REL = "assets/megabonk/build-planner.js"
DATA_REL = "data/megabonk-builder-data.json"

SIGNAL_CHAR_ALIAS = {
    "astronat": "spaceman",
}


def norm_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text).lower())


def clean_html(fragment: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip())


def asset_hash(root: Path, rel_path: str) -> str:
    fp = root / rel_path
    if not fp.exists():
        raise FileNotFoundError(f"Missing static asset: {fp}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def parse_db_table(root: Path, rel_path: str) -> dict[str, dict[str, str]]:
    txt = (root / rel_path).read_text(encoding="utf-8")
    tb = re.search(r"<tbody.*?</tbody>", txt, re.S)
    if not tb:
        raise RuntimeError(f"Could not find <tbody> in {rel_path}")
    rows = re.findall(r"<tr.*?</tr>", tb.group(0), re.S)
    parsed: dict[str, dict[str, str]] = {}
    for row in rows:
        tds = re.findall(r"<td.*?>(.*?)</td>", row, re.S)
        if len(tds) < 4:
            continue
        href_m = re.search(r'href="([^"]+)"', tds[0])
        href = href_m.group(1) if href_m else ""
        slug = norm_key(href.rstrip("/").split("/")[-1])
        name = clean_html(tds[0])
        info = {
            "effect": clean_html(tds[1]),
            "unlock": clean_html(tds[2]),
            "bestFor": clean_html(tds[3]),
        }
        if slug:
            parsed[slug] = info
        if name:
            parsed[norm_key(name)] = info
    return parsed


def build_dataset(root: Path, catalog: dict) -> dict:
    ents = catalog["entities"]
    weapons_meta = parse_db_table(root, "database/weapons/index.html")
    tomes_meta = parse_db_table(root, "database/tomes/index.html")
    signals_doc = json.loads((root / "data/character-build-signals.json").read_text(encoding="utf-8"))
    lb_meta = json.loads((root / "data/leaderboard-meta.json").read_text(encoding="utf-8"))
    tier_presets = json.loads((root / "data/megabonk-tier-maker-presets.json").read_text(encoding="utf-8"))["presets"]

    # Map Top 100 usage rates
    overall = lb_meta.get("overall", {})
    top100_w = {norm_key(x["id"]): round(float(x["usageRate"]), 4) for x in overall.get("topWeapons", [])}
    top100_t = {norm_key(x["id"]): round(float(x["usageRate"]), 4) for x in overall.get("topTomes", [])}
    top100_i = {norm_key(x["id"]): round(float(x["usageRate"]), 4) for x in overall.get("topItems", [])}

    # Lookup map for weapons/tomes/items by normalized key
    weapon_id_lookup: dict[str, str] = {}
    weapons_out = []
    for w in sorted(ents["weapons"], key=lambda x: x["name"].lower()):
        k_slug = norm_key(w["page"].rstrip("/").split("/")[-1])
        info = weapons_meta.get(k_slug) or weapons_meta.get(norm_key(w["id"])) or weapons_meta.get(norm_key(w["name"]))
        if not info:
            raise RuntimeError(f"Missing weapon database table info for {w['id']} ({w['name']})")
        weapon_id_lookup[norm_key(w["id"])] = w["id"]
        weapon_id_lookup[norm_key(w["name"])] = w["id"]
        weapon_id_lookup[k_slug] = w["id"]
        weapons_out.append(
            {
                "id": w["id"],
                "name": w["name"],
                "image": w["image"],
                "page": w["page"],
                "tier": tier_presets.get("weapons", {}).get(w["id"], ""),
                "effect": info["effect"],
                "unlock": info["unlock"],
                "bestFor": info["bestFor"],
                "top100Rate": top100_w.get(norm_key(w["id"]), 0.0),
            }
        )

    tome_id_lookup: dict[str, str] = {}
    tomes_out = []
    for t in sorted(ents["tomes"], key=lambda x: x["name"].lower()):
        k_slug = norm_key(t["page"].rstrip("/").split("/")[-1])
        info = tomes_meta.get(k_slug) or tomes_meta.get(norm_key(t["id"])) or tomes_meta.get(norm_key(t["name"]))
        if not info:
            raise RuntimeError(f"Missing tome database table info for {t['id']} ({t['name']})")
        tome_id_lookup[norm_key(t["id"])] = t["id"]
        tome_id_lookup[norm_key(t["name"])] = t["id"]
        tome_id_lookup[k_slug] = t["id"]
        tomes_out.append(
            {
                "id": t["id"],
                "name": t["name"],
                "image": t["image"],
                "page": t["page"],
                "tier": tier_presets.get("tomes", {}).get(t["id"], ""),
                "effect": info["effect"],
                "unlock": info["unlock"],
                "bestFor": info["bestFor"],
                "top100Rate": top100_t.get(norm_key(t["id"]), 0.0),
            }
        )

    item_id_lookup: dict[str, str] = {}
    items_out = []
    for it in sorted(ents["items"], key=lambda x: x["name"].lower()):
        k_slug = norm_key(it["page"].rstrip("/").split("/")[-1])
        item_id_lookup[norm_key(it["id"])] = it["id"]
        item_id_lookup[norm_key(it["name"])] = it["id"]
        item_id_lookup[k_slug] = it["id"]
        items_out.append(
            {
                "id": it["id"],
                "name": it["name"],
                "image": it["image"],
                "page": it["page"],
                "rarity": it.get("rarity", "Common"),
                "tier": tier_presets.get("items", {}).get(it["id"], ""),
                "effect": it.get("effect", ""),
                "unlock": it.get("unlock", "Default"),
                "top100Rate": top100_i.get(norm_key(it["id"]), 0.0),
            }
        )

    # Index character-build-signals by canonical character id
    signals_by_char: dict[str, dict] = {}
    for cs in signals_doc.get("characterSignals", []):
        cid = SIGNAL_CHAR_ALIAS.get(cs["character"], cs["character"])
        pl = cs.get("popularLoadouts", [])
        top_l = pl[0] if pl else None
        if not top_l:
            continue
        mapped_w = []
        for wid in top_l.get("weapons", []):
            resolved = weapon_id_lookup.get(norm_key(wid))
            if resolved and resolved not in mapped_w:
                mapped_w.append(resolved)
        mapped_t = []
        for tid in top_l.get("tomes", []):
            resolved = tome_id_lookup.get(norm_key(tid))
            if resolved and resolved not in mapped_t:
                mapped_t.append(resolved)
        mapped_i = []
        for item_obj in cs.get("topItems", []):
            resolved = item_id_lookup.get(norm_key(item_obj["id"]))
            if resolved and resolved not in mapped_i:
                mapped_i.append(resolved)
        signals_by_char[cid] = {
            "weapons": mapped_w,
            "tomes": mapped_t,
            "items": mapped_i[:8],
            "runs": int(top_l.get("runs", 0)),
            "sampleSize": int(cs.get("sampleSize", 0)),
            "topScore": int(top_l.get("topScore", 0)),
        }

    characters_out = []
    for ch in sorted(ents["characters"], key=lambda x: x["name"].lower()):
        sw = ch.get("startingWeapon") or {}
        sw_slug = norm_key(str(sw.get("page", "")).rstrip("/").split("/")[-1])
        sw_id = weapon_id_lookup.get(sw_slug) or weapon_id_lookup.get(norm_key(sw.get("name", "")))
        if not sw_id:
            raise RuntimeError(f"Could not resolve startingWeapon for character {ch['id']}: {sw}")
        preset = signals_by_char.get(ch["id"])
        if not preset:
            raise RuntimeError(f"Missing Top 30 ranked preset for character {ch['id']}")
        characters_out.append(
            {
                "id": ch["id"],
                "name": ch["name"],
                "image": ch["image"],
                "page": ch["page"],
                "buildPage": ch["buildPage"],
                "difficulty": ch.get("difficulty", "intermediate"),
                "role": ch.get("role", ""),
                "unlock": ch.get("unlock", ""),
                "passive": ch.get("passive", ""),
                "startingWeaponId": sw_id,
                "tier": tier_presets.get("characters", {}).get(ch["id"], ""),
                "rankedPreset": preset,
            }
        )

    return {
        "schemaVersion": 1,
        "patchVersion": catalog.get("reviewedItemVersion", "v1.0.69"),
        "leaderboardVersion": str(signals_doc.get("activeVersion", "1.0.65")),
        "leaderboardRuns": int(signals_doc.get("availableRuns", 0)),
        "updated": UPDATED_DATE,
        "counts": {
            "characters": len(characters_out),
            "weapons": len(weapons_out),
            "tomes": len(tomes_out),
            "items": len(items_out),
            "total": len(characters_out) + len(weapons_out) + len(tomes_out) + len(items_out),
        },
        "characters": characters_out,
        "weapons": weapons_out,
        "tomes": tomes_out,
        "items": items_out,
    }


def json_ld_script(obj: dict) -> str:
    raw = json.dumps(obj, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    return f'<script type="application/ld+json">\n{raw}\n</script>'


def render_html(dataset: dict, css_v: str, js_v: str) -> str:
    patch = dataset["patchVersion"]
    lb_ver = dataset["leaderboardVersion"]
    counts = dataset["counts"]
    c_n = counts["characters"]
    w_n = counts["weapons"]
    t_n = counts["tomes"]
    i_n = counts["items"]
    total_n = counts["total"]

    title = f"Megabonk Build Planner & Builder – All {total_n} Icons ({patch})"
    desc = (
        f"Free Megabonk build planner for {patch}: pair all {c_n} characters with {w_n} weapons, "
        f"{t_n} tomes, and {i_n} items, load Top 30 presets, export PNGs, or share links."
    )

    by_w = {w["id"]: w for w in dataset["weapons"]}
    by_t = {t["id"]: t for t in dataset["tomes"]}
    by_i = {it["id"]: it for it in dataset["items"]}
    default_char = next((c for c in dataset["characters"] if c["id"] == "dicehead"), dataset["characters"][0])
    def_preset = default_char["rankedPreset"]

    # Initial pre-rendered loadout for zero-JS / first-paint completeness
    def_weapons = [default_char["startingWeaponId"]] + [
        wid for wid in def_preset["weapons"] if wid != default_char["startingWeaponId"]
    ]
    def_weapons = def_weapons[:4]
    def_tomes = def_preset["tomes"][:4]
    def_items = def_preset["items"][:8]

    faq_items = [
        (
            "How many weapon and tome slots can I use in Megabonk?",
            "Every Megabonk run starts with 2 weapon slots (Slot 1 locked to your character's starting weapon) and 2 tome slots. You can expand up to 4 weapon slots (25 Quests / 50 Silver and 45 Quests / 125 Silver) and 4 tome slots (35 Quests / 35 Silver and 55 Quests) in the Shop, and toggle 2, 3, or 4 slots directly inside this planner.",
        ),
        (
            "What does Load Top 30 Preset pull from?",
            f"Loading a preset fills your character's most repeated weapon, tome, and late-run item setup from Megabonk.org's synchronized Leaderboard.gg Top 30 character sample (v{lb_ver}, {dataset['leaderboardRuns']} ranked runs across all {c_n} characters). Because ranked runs can trail the {patch} balance patch, treat presets as proven starting points rather than mandatory locks.",
        ),
        (
            "What is included in this Megabonk build planner?",
            f"The builder covers all {total_n} {patch} entities with local icons: {c_n} playable characters (with passives and locked starter weapons), {w_n} weapons, {t_n} tomes with per-level stat previews, and {i_n} rarity-filtered items, plus an automatic unlock checklist for every non-default pick.",
        ),
        (
            "Can I save or share my Megabonk loadout without creating an account?",
            "Yes. Click Copy Share Link to encode your character, slot caps, weapons, tome levels, and core item stacks directly into the URL hash, or click Download PNG to generate a clean 1280px build card locally in your browser with no login required.",
        ),
    ]

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "@id": f"{PAGE_URL}#app",
                "name": f"Megabonk Build Planner & Builder ({patch})",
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
                    {"@type": "ListItem", "position": 2, "name": "Guides", "item": "https://megabonk.org/guides/"},
                    {"@type": "ListItem", "position": 3, "name": "Builds", "item": "https://megabonk.org/guides/builds/"},
                    {"@type": "ListItem", "position": 4, "name": "Build Planner", "item": PAGE_URL},
                ],
            },
        ],
    }

    roster_btns = []
    for ch in dataset["characters"]:
        pressed = "true" if ch["id"] == default_char["id"] else "false"
        roster_btns.append(
            f'          <button type="button" class="bp-char-btn" data-char-id="{html.escape(ch["id"])}" aria-pressed="{pressed}">'
            f'<img src="{html.escape(ch["image"])}" alt="" width="30" height="30" decoding="async">'
            f'<span>{html.escape(ch["name"])}</span></button>'
        )

    weapon_slot_cards = []
    for idx in range(4):
        if idx < len(def_weapons):
            w = by_w[def_weapons[idx]]
            locked = idx == 0
            tag = '<span class="bp-slot-tag">Starter</span>' if locked else ""
            rm_btn = "" if locked else f'<button type="button" class="bp-slot-rm" data-rm-weapon="{html.escape(w["id"])}" aria-label="Remove {html.escape(w["name"])}">&times;</button>'
            weapon_slot_cards.append(
                f'            <div class="bp-slot{" is-locked" if locked else ""}" data-slot-weapon="{html.escape(w["id"])}">'
                f'<img src="{html.escape(w["image"])}" alt="" width="42" height="42" decoding="async">'
                f'<div class="bp-slot-body"><div class="bp-slot-name">{tag}{html.escape(w["name"])}</div>'
                f'<div class="bp-slot-sub">{html.escape(w["tier"] + " Tier · " if w["tier"] else "")}{html.escape(w["effect"])}</div></div>'
                f'{rm_btn}</div>'
            )
        else:
            weapon_slot_cards.append(
                f'            <button type="button" class="bp-slot is-empty" data-focus-tab="weapons">'
                f'<div class="bp-slot-body"><div class="bp-slot-name">Weapon Slot {idx + 1} (Empty)</div>'
                f'<div class="bp-slot-sub">Click a weapon in the picker to equip</div></div></button>'
            )

    tome_slot_cards = []
    for idx in range(4):
        if idx < len(def_tomes):
            t = by_t[def_tomes[idx]]
            tome_slot_cards.append(
                f'            <div class="bp-slot" data-slot-tome="{html.escape(t["id"])}">'
                f'<img src="{html.escape(t["image"])}" alt="" width="42" height="42" decoding="async">'
                f'<div class="bp-slot-body"><div class="bp-slot-name">{html.escape(t["name"])}</div>'
                f'<div class="bp-slot-sub">{html.escape(t["effect"])} (Lv 5)</div>'
                f'<div class="bp-lv-ctrl">'
                f'<button type="button" class="bp-lv-btn" data-tome-step="{html.escape(t["id"])}" data-delta="-1" aria-label="Decrease {html.escape(t["name"])} level">-</button>'
                f'<span class="bp-lv-val">Lv 5</span>'
                f'<button type="button" class="bp-lv-btn" data-tome-step="{html.escape(t["id"])}" data-delta="1" aria-label="Increase {html.escape(t["name"])} level">+</button>'
                f'</div></div>'
                f'<button type="button" class="bp-slot-rm" data-rm-tome="{html.escape(t["id"])}" aria-label="Remove {html.escape(t["name"])}">&times;</button></div>'
            )
        else:
            tome_slot_cards.append(
                f'            <button type="button" class="bp-slot is-empty" data-focus-tab="tomes">'
                f'<div class="bp-slot-body"><div class="bp-slot-name">Tome Slot {idx + 1} (Empty)</div>'
                f'<div class="bp-slot-sub">Click a tome in the picker to equip</div></div></button>'
            )

    item_chips = []
    for iid in def_items:
        it = by_i[iid]
        rc = "rarity-" + it["rarity"].lower()
        item_chips.append(
            f'            <span class="bp-item-chip {html.escape(rc)}" title="{html.escape(it["effect"])}">'
            f'<img src="{html.escape(it["image"])}" alt="" width="28" height="28" decoding="async">'
            f'<span>{html.escape(it["name"])} &times;1</span></span>'
        )

    picker_initial = []
    for w in sorted(dataset["weapons"], key=lambda x: (-x["top100Rate"], x["name"].lower()))[:12]:
        eq = w["id"] in def_weapons
        badge = '<span class="bp-badge-eq">Equipped</span>' if eq else ""
        meta = " · ".join(
            bit for bit in [
                f'{w["tier"]} Tier' if w["tier"] else "",
                f'Top 100: {round(w["top100Rate"] * 100)}%' if w["top100Rate"] > 0 else "",
            ] if bit
        )
        picker_initial.append(
            f'            <button type="button" class="bp-pick{" is-equipped" if eq else ""}" data-pick-type="weapons" data-pick-id="{html.escape(w["id"])}">'
            f'<img src="{html.escape(w["image"])}" alt="" width="36" height="36" loading="lazy" decoding="async">'
            f'<div class="bp-pick-body"><div class="bp-pick-name">{html.escape(w["name"])}{badge}</div>'
            f'<div class="bp-pick-desc">{html.escape(w["effect"])}</div>'
            f'<div class="bp-pick-meta">{html.escape(meta)}</div></div></button>'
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
<body class="mb-build-planner" data-format="build">
  <a class="skip" href="#main">Skip to Megabonk Build Planner</a>
  <header class="mb-hdr">
    <div class="mb-hdr-main">
      <a class="mb-logo" href="/">Megabonk<span>.org</span></a>
      <nav class="mb-nav" aria-label="Main navigation">
        <a href="/guides/">Guides</a>
        <a href="/guides/builds/" aria-current="true">Builds</a>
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

  <section class="bp-hero" aria-label="Megabonk Build Planner overview">
    <div class="bp-hero-in">
      <nav class="bp-crumb" aria-label="Breadcrumb">
        <a href="/">Home</a> / <a href="/guides/">Guides</a> / <a href="/guides/builds/">Builds</a> / <span>Build Planner</span>
      </nav>
      <h1>Megabonk Build Planner &amp; Builder ({html.escape(patch)})</h1>
      <p class="bp-lead">Assemble and test custom Megabonk loadouts across all <strong>{total_n}</strong> {html.escape(patch)} entities ({c_n} characters, {w_n} weapons, {t_n} tomes, and {i_n} items). Toggle 2–4 slot caps, load Top 30 ranked presets, inspect unlock steps, export a clean PNG build card, or copy a share link.</p>
      <div class="bp-meta">
        <span>Megabonk.org · Updated {UPDATED_HUMAN} · Patch {html.escape(patch)}</span>
        <span>{c_n}/{c_n} Character Presets (Leaderboard v{html.escape(lb_ver)})</span>
        <span>No Login · Clean PNG &amp; URL Share</span>
      </div>
    </div>
  </section>

  <main id="main" class="bp-main">
    <div class="bp-roster-bar" aria-label="Select Megabonk character">
      <div class="bp-roster-head">
        <span class="bp-roster-title">1. Choose Character ({c_n} Playable)</span>
        <div class="bp-roster-controls">
          <input id="bp-char-search" class="bp-input" type="search" placeholder="Filter characters..." aria-label="Filter Megabonk characters">
        </div>
      </div>
      <div id="bp-roster-grid" class="bp-roster-grid">
{chr(10).join(roster_btns)}
      </div>
    </div>

    <div class="bp-grid" id="builder-workspace">
      <section class="loadout" aria-label="Active Megabonk build loadout">
        <div class="bp-char-summary">
          <img id="bp-char-portrait" class="bp-char-portrait" src="{html.escape(default_char["image"])}" alt="{html.escape(default_char["name"])} playable character portrait in Megabonk" width="72" height="72" decoding="async">
          <div class="bp-char-info">
            <div class="bp-char-top">
              <span id="bp-char-name" class="bp-char-name">{html.escape(default_char["name"])}</span>
              <span id="bp-char-tier" class="bp-pill bp-pill-tier-{html.escape((default_char["tier"] or "b").lower())}">{html.escape(default_char["tier"] or "B")} Tier</span>
              <span id="bp-char-diff" class="bp-pill">{html.escape(default_char["difficulty"].capitalize())}</span>
            </div>
            <p id="bp-char-passive" class="bp-char-passive">{html.escape(default_char["passive"])}</p>
            <div class="bp-char-links">
              <a id="bp-char-build-link" href="{html.escape(default_char["buildPage"])}">{html.escape(default_char["name"])} Best Build</a>
              <a id="bp-char-guide-link" href="{html.escape(default_char["page"])}">{html.escape(default_char["name"])} Character Guide</a>
            </div>
          </div>
        </div>

        <div class="bp-preset-bar">
          <div class="bp-btn-group">
            <button type="button" id="bp-preset-btn" class="bp-btn bp-btn-accent">Load {html.escape(default_char["name"])} Top 30 Preset ({def_preset["runs"]}/{def_preset["sampleSize"]})</button>
            <button type="button" id="bp-clear-btn" class="bp-btn">Clear Extra Slots</button>
          </div>
        </div>

        <div id="bp-status-line" class="bp-status-line" aria-live="polite">Loaded {html.escape(default_char["name"])} Top 30 ranked preset (v{html.escape(lb_ver)}). Pick weapons, tomes, or items on the right to customize.</div>

        <div class="bp-block">
          <div class="bp-block-head">
            <span class="bp-block-title">Weapons (<span id="bp-weapon-count">{len(def_weapons)} / 4</span>)</span>
            <div class="bp-cap-switch" role="group" aria-label="Weapon slot cap">
              <span>Cap:</span>
              <button type="button" class="bp-cap-btn" data-wcap="2" aria-pressed="false">2</button>
              <button type="button" class="bp-cap-btn" data-wcap="3" aria-pressed="false">3</button>
              <button type="button" class="bp-cap-btn" data-wcap="4" aria-pressed="true">4</button>
            </div>
          </div>
          <p id="bp-wcap-note" class="bp-cap-note">4th weapon slot — unlock at 45 lifetime Quests (125 Silver in Shop).</p>
          <div id="bp-weapon-slots" class="bp-slot-grid">
{chr(10).join(weapon_slot_cards)}
          </div>
        </div>

        <div class="bp-block">
          <div class="bp-block-head">
            <span class="bp-block-title">Tomes (<span id="bp-tome-count">{len(def_tomes)} / 4</span>)</span>
            <div class="bp-cap-switch" role="group" aria-label="Tome slot cap">
              <span>Cap:</span>
              <button type="button" class="bp-cap-btn" data-tcap="2" aria-pressed="false">2</button>
              <button type="button" class="bp-cap-btn" data-tcap="3" aria-pressed="false">3</button>
              <button type="button" class="bp-cap-btn" data-tcap="4" aria-pressed="true">4</button>
            </div>
          </div>
          <p id="bp-tcap-note" class="bp-cap-note">4th tome slot — unlock at 55 lifetime Quests (Shop upgrade).</p>
          <div id="bp-tome-slots" class="bp-slot-grid">
{chr(10).join(tome_slot_cards)}
          </div>
        </div>

        <div class="bp-block">
          <div class="bp-block-head">
            <span class="bp-block-title">Core Items (<span id="bp-items-count">{len(def_items)} / 16</span>)</span>
          </div>
          <div id="bp-items-bag" class="bp-items-bag">
{chr(10).join(item_chips)}
          </div>
        </div>

        <div class="bp-export-bar">
          <div class="bp-title-field">
            <input id="bp-title-input" class="bp-input" type="text" value="{html.escape(default_char["name"])} {html.escape(patch)} Build" maxlength="70" aria-label="Custom build title">
          </div>
          <button type="button" id="bp-export-btn" class="bp-btn bp-btn-primary">Download PNG</button>
          <button type="button" id="bp-share-btn" class="bp-btn">Copy Share Link</button>
        </div>

        <div id="bp-share-fallback" class="bp-share-fallback" hidden>
          <label for="bp-share-url">Copy manually:</label>
          <input id="bp-share-url" class="bp-input" type="text" readonly value="{PAGE_URL}">
        </div>
      </section>

      <div class="bp-side">
        <div class="bp-card" aria-label="Megabonk weapons, tomes, and items picker">
          <div class="bp-tabs" role="tablist" aria-label="Loadout component pools">
            <button type="button" class="bp-tab" role="tab" data-picker-tab="weapons" aria-selected="true">Weapons <span class="bp-cnt">{w_n}</span></button>
            <button type="button" class="bp-tab" role="tab" data-picker-tab="tomes" aria-selected="false">Tomes <span class="bp-cnt">{t_n}</span></button>
            <button type="button" class="bp-tab" role="tab" data-picker-tab="items" aria-selected="false">Items <span class="bp-cnt">{i_n}</span></button>
          </div>
          <div class="bp-filters">
            <div class="bp-filter-field">
              <input id="bp-picker-search" class="bp-input" type="search" placeholder="Filter by name or effect..." aria-label="Filter weapons, tomes, or items">
            </div>
            <div id="bp-rarity-wrap" class="bp-filter-field" hidden>
              <select id="bp-rarity-select" class="bp-select" aria-label="Filter items by rarity">
                <option value="all">All rarities</option>
                <option value="Common">Common</option>
                <option value="Rare">Rare</option>
                <option value="Epic">Epic</option>
                <option value="Legendary">Legendary</option>
              </select>
            </div>
            <div class="bp-filter-field">
              <select id="bp-sort-select" class="bp-select" aria-label="Sort component pool">
                <option value="usage">Sort: Top 100 Usage</option>
                <option value="tier">Sort: Editorial Tier</option>
                <option value="alpha">Sort: A–Z</option>
              </select>
            </div>
          </div>
          <div id="bp-picker-list" class="bp-picker-list">
{chr(10).join(picker_initial)}
          </div>
        </div>

        <div id="builder-diagnostics" class="bp-card" aria-label="Build diagnostics and unlock checklist">
          <div class="bp-diag-title">Build Diagnostics &amp; Tome Scaling</div>
          <ul id="bp-diag-list" class="bp-diag-list">
            <li class="bp-diag-item is-good">Focused weapon pool (2 weapons): level-up offers concentrate heavily on your starter and secondary weapon.</li>
          </ul>
          <div id="bp-tome-summary" class="bp-tome-summary">
            <span class="bp-stat-pill"><strong>Tomes:</strong> Adjust Lv 1–20 on equipped tomes to preview scaling totals.</span>
          </div>
          <div class="bp-diag-title">Unlock Checklist for This Build</div>
          <ul id="bp-unlock-list" class="bp-unlock-list">
            <li><strong>{html.escape(default_char["name"])}:</strong> {html.escape(default_char["unlock"])}</li>
          </ul>
        </div>
      </div>
    </div>

    <section id="slot-rules" class="bp-section">
      <h2>Megabonk Slot Caps &amp; Shop Unlock Milestones</h2>
      <p>Your available weapon and tome slots control how aggressively your upgrade pool scales. Early accounts start at 2 weapons and 2 tomes; even after unlocking all 4 weapon slots, many high-kill leaderboard runs intentionally run 2–3 weapons so level-up offers funnel into their primary carry.</p>
      <div class="bp-table-wrap" tabindex="0" aria-label="Megabonk weapon and tome slot milestones">
        <table class="bp-table">
          <thead>
            <tr>
              <th>Slot Track</th>
              <th>2 Slots (Starter)</th>
              <th>3 Slots (Mid Progression)</th>
              <th>4 Slots (Max Cap)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Weapon Slots</strong></td>
              <td>Unlocked by default (Slot 1 locked to character's starting weapon)</td>
              <td>25 lifetime Quests + 50 Silver in Shop</td>
              <td>45 lifetime Quests + 125 Silver in Shop</td>
            </tr>
            <tr>
              <td><strong>Tome Slots</strong></td>
              <td>Unlocked by default</td>
              <td>35 lifetime Quests + 35 Silver in Shop</td>
              <td>55 lifetime Quests + Shop upgrade</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="coverage" class="bp-section">
      <h2>What Is Included in the {html.escape(patch)} Megabonk Build Planner</h2>
      <p>Every character, weapon, tome, and item pulls directly from Megabonk.org's {html.escape(patch)} catalog ({total_n} local icons) paired with live Top 30 ranked presets across all {c_n} characters (Leaderboard v{html.escape(lb_ver)}).</p>
      <div class="bp-table-wrap" tabindex="0" aria-label="Megabonk build planner entity coverage">
        <table class="bp-table">
          <thead>
            <tr>
              <th>Pool</th>
              <th>{html.escape(patch)} Entities</th>
              <th>Builder Capabilities</th>
              <th>Reference Guide</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Characters</strong></td>
              <td>{c_n} playable characters</td>
              <td>Auto-locks Slot 1 starter weapon, displays passive &amp; unlock, loads Top 30 preset</td>
              <td><a href="/guides/characters/">Character Guides</a> · <a href="/guides/builds/">Best Builds</a></td>
            </tr>
            <tr>
              <td><strong>Weapons</strong></td>
              <td>{w_n} weapons</td>
              <td>2–4 slot cap switcher, duplicate prevention, dilution diagnostic &amp; unlock list</td>
              <td><a href="/database/weapons/">Weapon Database</a> · <a href="/tier-lists/weapons/">Weapon Tier List</a></td>
            </tr>
            <tr>
              <td><strong>Tomes</strong></td>
              <td>{t_n} tomes</td>
              <td>2–4 slot cap switcher, Lv 1–20 stat preview, duplicate prevention &amp; unlock list</td>
              <td><a href="/database/tomes/">Tome Database</a> · <a href="/tier-lists/tomes/">Tome Tier List</a></td>
            </tr>
            <tr>
              <td><strong>Items</strong></td>
              <td>{i_n} items</td>
              <td>Rarity filter (Common–Legendary), stack counter (&times;1–&times;99), Top 100 usage sort</td>
              <td><a href="/database/items/">Item Database</a> · <a href="/tier-lists/items/">Item Tier List</a></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="how-to-use" class="bp-section">
      <h2>How to Plan, Test, and Share a Megabonk Loadout</h2>
      <ol class="bp-steps">
        <li><strong>Pick your character first:</strong> Select any of the {c_n} characters in the top roster bar. Slot 1 automatically locks to that character's real starting weapon so every build matches in-game rules.</li>
        <li><strong>Match your real Shop slot caps:</strong> Set Weapon Cap (2, 3, or 4) and Tome Cap (2, 3, or 4) to match your current Quest progress — or cap weapons at 2–3 deliberately to prevent upgrade dilution.</li>
        <li><strong>Customize or load a ranked baseline:</strong> Click <strong>Load Top 30 Preset</strong> to inspect the most repeated Leaderboard.gg loadout for that character, then swap weapons, adjust tome levels (Lv 1–20), and stack late-run core items.</li>
        <li><strong>Check unlocks and export:</strong> Review the automatic <strong>Unlock Checklist</strong> before launching a run, click <strong>Download PNG</strong> for a 1280px build card, or click <strong>Copy Share Link</strong> to send the exact setup to friends.</li>
      </ol>
    </section>

    <section id="faq" class="bp-section bp-faq">
      <h2>Megabonk Build Planner FAQ</h2>
{faq_html}
    </section>

    <section class="bp-section">
      <h2>Related Megabonk Build Guides &amp; Tools</h2>
      <div class="bp-related-grid">
        <a class="bp-related-card" href="/guides/builds/">
          <strong>Best Megabonk Builds ({c_n})</strong>
          <span>Compare editorial character builds, playstyle routes, and ranked signals.</span>
        </a>
        <a class="bp-related-card" href="/leaderboard/builds">
          <strong>Leaderboard Ranked Builds</strong>
          <span>Inspect full submitted Top 100 runs and highest-kill weapon/tome sets.</span>
        </a>
        <a class="bp-related-card" href="/tier-lists/maker/">
          <strong>Megabonk Tier List Maker</strong>
          <span>Drag and rank all {total_n} icons across characters, weapons, tomes, and items.</span>
        </a>
        <a class="bp-related-card" href="/database/weapons/">
          <strong>Weapon Database ({w_n})</strong>
          <span>Full unlock requirements, mechanics, and scaling paths for every weapon.</span>
        </a>
        <a class="bp-related-card" href="/database/tomes/">
          <strong>Tome Database ({t_n})</strong>
          <span>Per-level stat gains, unlock quests, and opportunity costs for all {t_n} tomes.</span>
        </a>
        <a class="bp-related-card" href="/database/items/">
          <strong>Item Database ({i_n})</strong>
          <span>Browse Common through Legendary items, effects, and stack synergies.</span>
        </a>
      </div>
    </section>
  </main>

  <footer class="bp-footer">
    <div class="bp-footer-links">
      <a href="/">Home</a>
      <a href="/guides/builds/">Builds</a>
      <a href="/tier-lists/">Tier Lists</a>
      <a href="/database/">Database</a>
      <a href="/about/">About</a>
      <a href="/contact/">Contact</a>
      <a href="/privacy-policy">Privacy</a>
    </div>
    <p>&copy; <span data-current-year>2026</span> Megabonk.org. Independent fan guide and build planner for Megabonk ({html.escape(patch)}).</p>
  </footer>
  <script src="/js/current-year.js?v=20260728" defer></script>
  <script src="/{JS_REL}?v={js_v}" defer></script>
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


def build(root: Path = ROOT) -> tuple[str, str]:
    catalog = json.loads((root / "data/entity-catalog.json").read_text(encoding="utf-8"))
    dataset = build_dataset(root, catalog)
    data_json = json.dumps(dataset, ensure_ascii=False, indent=2) + "\n"
    (root / DATA_REL).write_bytes(data_json.encode("utf-8"))

    css_v = asset_hash(root, CSS_REL)
    js_v = asset_hash(root, JS_REL)
    out_html = render_html(dataset, css_v, js_v)
    out_path = root / CANONICAL_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_html.encode("utf-8"))
    return css_v, js_v


def run_self_test(root: Path = ROOT) -> None:
    catalog = json.loads((root / "data/entity-catalog.json").read_text(encoding="utf-8"))
    dataset = build_dataset(root, catalog)
    css_v = asset_hash(root, CSS_REL)
    js_v = asset_hash(root, JS_REL)

    # 1. Coverage assertions
    for key in ("characters", "weapons", "tomes", "items"):
        exp = len(catalog["entities"][key])
        act = len(dataset[key])
        if act != exp:
            raise RuntimeError(f"Count mismatch for {key}: {act} != {exp}")
    if any(not ch.get("rankedPreset") for ch in dataset["characters"]):
        raise RuntimeError("One or more characters missing rankedPreset")

    # 2. Section-level HTML assertions
    html_full = render_html(dataset, css_v, js_v)
    c_n = dataset["counts"]["characters"]
    total_n = dataset["counts"]["total"]
    meta_m = re.search(r'<meta name="description" content="([^"]+)"', html_full)
    if not meta_m or f"all {c_n} characters" not in meta_m.group(1):
        raise RuntimeError("Meta description missing dynamic character count")
    if f"<strong>{total_n}</strong>" not in html_full:
        raise RuntimeError("Hero lead missing dynamic total entity count")
    faq_sec = re.search(r'(?is)<section id="faq"[^>]*>(.*?)</section>', html_full)
    if not faq_sec or f"all {total_n} " not in faq_sec.group(1):
        raise RuntimeError("FAQ section missing dynamic total entity count")
    first_h2 = re.split(r"(?i)<h2\b", html_full, maxsplit=1)[0]
    if 'class="loadout"' not in first_h2:
        raise RuntimeError("Missing .loadout card before first H2")

    # 3. Minus-1 mutation check in memory
    mut_cat = copy.deepcopy(catalog)
    removed = mut_cat["entities"]["characters"].pop()
    mut_ds = build_dataset(root, mut_cat)
    html_mut = render_html(mut_ds, css_v, js_v)
    if f"all {c_n - 1} characters" not in html_mut or f"<strong>{total_n - 1}</strong>" not in html_mut:
        raise RuntimeError("Minus-1 mutation failed to update dynamic counts")
    if f'data-char-id="{removed["id"]}"' in html_mut:
        raise RuntimeError("Minus-1 mutation still rendered removed character button")

    # 4. Three-pass idempotency check
    hashes = []
    for _ in range(3):
        build(root)
        h_html = hashlib.sha256((root / CANONICAL_REL).read_bytes()).hexdigest()
        h_data = hashlib.sha256((root / DATA_REL).read_bytes()).hexdigest()
        hashes.append((h_html, h_data))
    if len(set(hashes)) != 1:
        raise RuntimeError(f"Non-idempotent build output: {hashes}")

    print(
        f"SELF_TEST_PASS | total={total_n} (chars={c_n}, weapons={dataset['counts']['weapons']}, "
        f"tomes={dataset['counts']['tomes']}, items={dataset['counts']['items']}) | "
        f"css_v={css_v} | js_v={js_v} | sha256={hashes[0][0][:16]}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Megabonk Build Planner page and dataset.")
    parser.add_argument("--self-test", action="store_true", help="Run coverage, mutation, and 3-pass idempotency self-tests.")
    args = parser.parse_args()
    if args.self_test:
        run_self_test(ROOT)
    else:
        css_v, js_v = build(ROOT)
        print(f"BUILT {CANONICAL_REL} & {DATA_REL} (css?v={css_v}, js?v={js_v})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
