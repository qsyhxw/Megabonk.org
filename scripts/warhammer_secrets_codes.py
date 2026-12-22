"""Data-driven builder for /warhammer-survivors/secrets/ (F1 codes format).

Reads single source of truth from data/warhammer-codes.json, preserves existing
TDK/H1/canonical (SOP 00 §5A), supports --as-of / --as-of-updated dual-clock
filtering (SOP 00 §0.2 #8), and computes LF-normalized asset hashes.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
from html import escape
import json
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "warhammer-codes.json"
CSS_REL = "/assets/warhammer-survivors/secrets-codes.css"
JS_REL = "/assets/warhammer-survivors/secrets-codes.js"
SECRETS_HTML = ROOT / "warhammer-survivors" / "secrets" / "index.html"


def asset_hash(rel_path: str) -> str:
    target = ROOT / rel_path.lstrip("/")
    if not target.exists():
        raise FileNotFoundError(f"Missing asset referenced by secrets builder: {target}")
    raw = target.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:10]


def parse_as_of(as_of: str | None, data_updated: str) -> datetime:
    if not as_of:
        return datetime.now(timezone.utc)
    if len(as_of) == 10:
        d = date.fromisoformat(as_of)
        return datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=timezone.utc)
    dt = datetime.fromisoformat(as_of.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def filter_codes(data: dict, as_of_dt: datetime) -> tuple[list[dict], bool]:
    active: list[dict] = []
    as_of_date = as_of_dt.date()
    for row in data["codes"]:
        added = date.fromisoformat(row["added"])
        if added > as_of_date:
            continue
        exp = row.get("expires_at")
        if exp:
            exp_dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            if exp_dt <= as_of_dt:
                continue
        active.append(row)
    review_by = date.fromisoformat(data["review_by"])
    needs_review = as_of_date > review_by
    return active, needs_review


def universe_badge(universe: str) -> str:
    if universe == "40K":
        return '<span class="wh-badge wh-b-40k">40K</span>'
    if universe == "AoS":
        return '<span class="wh-badge wh-b-aos">Age of Sigmar</span>'
    return '<span class="wh-badge wh-b-uni">Universal</span>'


def compute_stats(active: list[dict], riddles: list[dict]) -> dict[str, int]:
    return {
        "total": len(active),
        "unique": len({r["code"] for r in active}),
        "c40k": sum(1 for r in active if r["universe"] == "40K"),
        "caos": sum(1 for r in active if r["universe"] == "AoS"),
        "cuni": sum(1 for r in active if r["universe"] == "Universal"),
        "cfu1": sum(1 for r in active if r.get("update_tag") == "Free Update 1"),
        "r40k": sum(1 for r in riddles if r["universe"] == "40K"),
        "raos": sum(1 for r in riddles if r["universe"] == "AoS"),
        "rtotal": len(riddles),
    }


def build_faq(stats: dict[str, int], data: dict) -> list[tuple[str, str]]:
    fu1_note = (
        f"Free Update 1 (9 December 2026) added {stats['cfu1']} incantation codes: "
        "primehelix (Apothecary Gallan Vesparin), eyeofnight (Inquisitor Katarinya Greyfax) "
        "and terrancrusade (Celestine & Inquisitor Greyfax duo skins) for Warhammer 40,000, "
        "plus barazakdum (Lugash) and bloodstalker (Kyrae) for Age of Sigmar."
        if stats["cfu1"]
        else "No Free Update 1 codes are active for this snapshot date."
    )
    return [
        (
            "Are there promo or redeem codes for Warhammer Survivors?",
            f"No. Warhammer Survivors does not use external promo or gift redeem codes. "
            f"Instead, it includes {stats['total']} permanent in-game Secrets incantation codes "
            f"({stats['c40k']} for Warhammer 40,000, {stats['caos']} for Age of Sigmar and {stats['cuni']} universal Paint Pot codes) "
            f"entered through each universe's Secrets menu.",
        ),
        (
            "Which new incantation codes arrived in Free Update 1?",
            fu1_note,
        ),
        (
            "Why does arsenal not work in the Warhammer 40,000 Secrets menu?",
            "Because arsenal is an Age of Sigmar incantation. In Warhammer 40,000, use wargear for all standard weapons and passives, "
            "apocalypse for all evolved weapons and crusade for Limitless Mode. In Age of Sigmar, the matching codes are arsenal, stormvault and pathtoglory.",
        ),
        (
            "Do Warhammer Survivors incantation codes disable achievements or trophies?",
            "Using incantation codes to instantly unlock champions or items can bypass or block their Steam, Xbox or PlayStation achievement triggers. "
            "Finish natural rescues and collection achievements first—or test codes on a separate save—if you are aiming for 100% completion.",
        ),
    ]


def render_secrets_main(data: dict, active: list[dict], needs_review: bool) -> str:
    riddles = data["riddles"]
    stats = compute_stats(active, riddles)
    categories = sorted({r["category"] for r in active})
    cat_options = "".join(f'<option value="{escape(c)}">{escape(c)}</option>' for c in categories)

    rows_html = []
    for r in active:
        code = escape(r["code"])
        reward = escape(r["reward"])
        uni = r["universe"]
        cat = escape(r["category"])
        upd = r.get("update_tag", "Launch")
        fu1_pill = '<span class="wh-badge wh-b-fu1">Update 1</span>' if upd == "Free Update 1" else ""
        note_html = f'<span class="wh-codes-note">{escape(r["note"])}</span>' if r.get("note") else ""
        rows_html.append(
            f'<tr data-code="{code}" data-universe="{escape(uni)}" data-category="{cat}" data-update="{escape(upd)}">'
            f'<td><code class="wh-code-val">{code}</code>{fu1_pill}</td>'
            f'<td><button type="button" class="wh-copy-btn" data-copy="{code}" aria-label="Copy code {code}">Copy</button></td>'
            f'<td><strong>{reward}</strong>{note_html}</td>'
            f'<td>{universe_badge(uni)}</td>'
            f'<td>{cat}</td>'
            f"</tr>"
        )

    if not rows_html:
        rows_html.append(
            '<tr class="wh-empty-row"><td colspan="5">No active incantation codes are available for this date snapshot.</td></tr>'
        )
    else:
        rows_html.append(
            '<tr id="codes-empty-row" class="wh-empty-row" hidden>'
            '<td colspan="5">No matching incantation codes. '
            '<button type="button" id="codes-empty-reset" class="wh-empty-reset-btn">Reset filters</button></td></tr>'
        )

    r40_rows = "".join(
        f'<tr><td><em>{escape(x["riddle"])}</em></td><td>{escape(x["condition"])}</td>'
        f'<td><strong>{escape(x["reward"])}</strong></td><td>{escape(x["needs_first"])}</td></tr>'
        for x in riddles
        if x["universe"] == "40K"
    )
    raos_rows = "".join(
        f'<tr><td><em>{escape(x["riddle"])}</em></td><td>{escape(x["condition"])}</td>'
        f'<td><strong>{escape(x["reward"])}</strong></td><td>{escape(x["needs_first"])}</td></tr>'
        for x in riddles
        if x["universe"] == "AoS"
    )

    faq_items = build_faq(stats, data)
    faq_html = "".join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faq_items
    )

    review_banner = (
        f' · <strong>Review pending after {escape(data["review_by"])}</strong>'
        if needs_review
        else ""
    )

    answer_lead = (
        f"<strong>Warhammer Survivors has no external promo or redeem codes—all {stats['total']} codes are permanent in-game Secrets incantations</strong> "
        f"({stats['c40k']} Warhammer 40,000, {stats['caos']} Age of Sigmar and {stats['cuni']} universal Paint Pots, including {stats['cfu1']} from Free Update 1). "
        "Unlock Secrets via the Book of Tzeentch (40K) or Eye of Tzeentch (AoS), then copy any code below in lowercase with no spaces."
        if stats["total"] > 0
        else "<strong>Warhammer Survivors has 0 active incantation codes in this date snapshot.</strong> Check the latest patch notes for newly added Secrets incantations."
    )

    status_line = (
        f"<strong>{stats['total']} active incantation codes</strong> "
        f"({stats['c40k']} 40K · {stats['caos']} Age of Sigmar · {stats['cuni']} Paint Pots · {stats['cfu1']} Free Update 1) · "
        f"Updated {escape(data['updated_display'])} · {escape(data['version'])}{review_banner}"
    )

    return (
        '<header class="article-head" id="guide">'
        '<p>WARHAMMER SURVIVORS · ALL INCANTATION CODES</p>'
        '<h1>Warhammer Survivors Secrets menu</h1>'
        f'<div class="answer"><p>{answer_lead}</p></div>'
        f'<p class="byline">Megabonk.org editors · Updated {escape(data["updated_display"])} · {escape(data["version"])}</p>'
        '</header>'
        '<div id="all-codes" class="wh-codes-lead">'
        f'<p class="wh-codes-status">{status_line}</p>'
        '<form id="codes-filter" class="wh-codes-tool" aria-label="Filter Warhammer Survivors incantation codes">'
        '<div class="wh-codes-tabs" role="group" aria-label="Filter by universe">'
        f'<button type="button" class="wh-codes-tab" data-scope="all" aria-pressed="true">All ({stats["total"]})</button>'
        f'<button type="button" class="wh-codes-tab" data-scope="40K" aria-pressed="false">Warhammer 40,000 ({stats["c40k"]})</button>'
        f'<button type="button" class="wh-codes-tab" data-scope="AoS" aria-pressed="false">Age of Sigmar ({stats["caos"]})</button>'
        f'<button type="button" class="wh-codes-tab" data-scope="Universal" aria-pressed="false">Paint Pots ({stats["cuni"]})</button>'
        f'<button type="button" class="wh-codes-tab" data-scope="fu1" aria-pressed="false">Free Update 1 ({stats["cfu1"]})</button>'
        '</div>'
        '<div class="wh-codes-controls">'
        '<div class="wh-codes-field"><label for="codes-query">Search code, champion, relic, stage or paint</label>'
        '<input id="codes-query" type="search" placeholder="Try primehelix, wargear, arsenal, Titus or Catachan"></div>'
        '<div class="wh-codes-field"><label for="codes-category">Category</label>'
        f'<select id="codes-category"><option value="all">All categories</option>{cat_options}</select></div>'
        '<button type="button" id="codes-reset" class="wh-codes-reset">Reset</button>'
        '</div>'
        f'<p id="codes-count" class="wh-codes-count" role="status" aria-live="polite">Showing all {stats["total"]} incantation codes.</p>'
        '</form>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="All Warhammer Survivors incantation codes, scroll horizontally">'
        '<table id="codes-table" class="wh-codes-table">'
        '<thead><tr><th>Incantation code</th><th>Copy</th><th>Unlocks</th><th>Universe</th><th>Category</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        '</table></div>'
        '<noscript><p>All incantation codes above are visible without JavaScript; copy any lowercase word directly into the matching universe menu.</p></noscript>'
        '</div>'
        '<nav class="toc" aria-label="On this page">'
        '<a href="#all-codes">All codes</a>'
        '<a href="#access">How to unlock &amp; enter</a>'
        '<a href="#riddles-40k">40K riddles</a>'
        '<a href="#riddles-aos">Age of Sigmar riddles</a>'
        '<a href="#faq">Codes FAQ</a>'
        '<a href="#normal-route">Normal unlocks</a>'
        '</nav>'
        '<div class="article-layout"><article class="prose">'
        '<section id="access"><h2>How to unlock and enter incantation codes</h2>'
        '<p>Warhammer 40,000 and Age of Sigmar have <strong>separate Secrets menus</strong>. '
        'Unlock the relic for the universe you want before entering codes:</p>'
        '<ol>'
        '<li><strong>Warhammer 40,000 (The Book of Tzeentch):</strong> Pick up the <strong>Auspex</strong> relic on Desert Wasteland, then start a run on <strong>Death World Invasion</strong> and collect <strong>The Book of Tzeentch</strong>.</li>'
        '<li><strong>Age of Sigmar (Eye of Tzeentch):</strong> Pick up the <strong>Arcanoscope</strong> relic on Gnarlwood, then return to <strong>Gnarlwood</strong> to track down and collect the <strong>Eye of Tzeentch</strong>.</li>'
        '<li><strong>Open Secrets → Incantation Entry:</strong> Switch to the matching universe, open the Secrets menu from the main menu, and type the code in <strong>all lowercase with no spaces</strong> (keep the hyphen in <code>r-vr</code>).</li>'
        '<li><strong>Match universe-specific system codes:</strong> Use <code>wargear</code>, <code>apocalypse</code> and <code>crusade</code> in 40K, and <code>arsenal</code>, <code>stormvault</code> and <code>pathtoglory</code> in Age of Sigmar. All 16 Paint Pot codes (plus <code>feelnopain</code> and <code>ongoingreserves</code>) work in either menu.</li>'
        '</ol>'
        '<div class="wh-warning-box"><p><strong>Achievement &amp; trophy warning:</strong> Entering unlock incantations can bypass Steam, Xbox or PlayStation achievement triggers for rescued champions and items. Complete natural unlocks first on your main save if you want 100% completion—see the <a href="/warhammer-survivors/achievements/">51 achievements &amp; trophy guide</a>.</p></div>'
        '<figure style="max-width:112px;margin:24px auto"><img src="/assets/warhammer-survivors/book-tzeentch.webp" alt="The Book of Tzeentch in-game relic icon" width="112" height="112" loading="lazy" style="max-width:100%;height:auto;image-rendering:pixelated"></figure>'
        '<p>Need the stage unlocks for Desert Wasteland or Gnarlwood? Check <a href="/warhammer-survivors/maps/">all maps &amp; stage unlocks</a> or <a href="/warhammer-survivors/items/#relics">relic locations</a>. For official patch announcements and future code-bearing updates, check the <a href="https://store.steampowered.com/app/3669620/Warhammer_Survivors/" target="_blank" rel="noopener noreferrer">Warhammer Survivors Steam page</a>.</p>'
        '</section>'
        f'<section id="riddles-40k"><h2>Warhammer 40,000 secret riddles ({stats["r40k"]})</h2>'
        '<p>Complete these 40K Secrets log riddles through normal gameplay if you want to unlock every secret without using cheat codes:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer 40,000 secret riddles, scroll horizontally"><table><thead><tr><th>Riddle</th><th>How to solve</th><th>Reward</th><th>Needs first</th></tr></thead><tbody>{r40_rows}</tbody></table></div>'
        '</section>'
        f'<section id="riddles-aos"><h2>Age of Sigmar secret riddles ({stats["raos"]})</h2>'
        '<p>These nine Age of Sigmar riddles unlock champions, duo skins and the Oathstone relic without entering incantations:</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Age of Sigmar secret riddles, scroll horizontally"><table><thead><tr><th>Riddle</th><th>How to solve</th><th>Reward</th><th>Needs first</th></tr></thead><tbody>{raos_rows}</tbody></table></div>'
        '</section>'
        '<section id="faq"><h2>Warhammer Survivors codes FAQ</h2>'
        f'<div class="wh-faq-list">{faq_html}</div>'
        '</section>'
        '<section id="normal-route"><h2>Continue through regular unlock objectives</h2>'
        '<p>Prefer natural progression for achievements? Follow <a href="/warhammer-survivors/legend-of-catachan/">Legend of Catachan rescue</a>, '
        '<a href="/warhammer-survivors/characters/">all champions &amp; unlocks</a>, '
        '<a href="/warhammer-survivors/followers/">two and five followers</a> or '
        '<a href="/warhammer-survivors/dice-cube/">Dice Cube</a>. '
        'Remember that Warhammer 40,000 and Age of Sigmar track Objectives separately.</p>'
        '</section>'
        '<p><a href="#guide">Back to top ↑</a></p>'
        '</article></div>'
    )


PRESERVED_TITLE = "Warhammer Survivors Secrets Menu and Incantations"
PRESERVED_DESC = (
    "Find the relic that opens Secrets in each universe, distinguish incantations "
    "from riddles, and check selected reported launch unlock codes."
)
PRESERVED_CANONICAL = "https://megabonk.org/warhammer-survivors/secrets/"
PRESERVED_OG_IMAGE = "https://megabonk.org/assets/warhammer-survivors/squad-1280.webp"


def build(as_of: str | None = None, as_of_updated: bool = False) -> dict[str, int]:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    effective_as_of = data["updated"] if as_of_updated else as_of
    as_of_dt = parse_as_of(effective_as_of, data["updated"])
    active, needs_review = filter_codes(data, as_of_dt)

    # Derive clean section shell from tips/index.html so full rebuilds are 100% deterministic
    template = (ROOT / "warhammer-survivors" / "tips" / "index.html").read_text(encoding="utf-8")
    head, rest = template.split('<main id="main"', 1)
    footer = "<footer" + rest.split("<footer", 1)[1]

    # Restore exact preserved TDK / OG / canonical (SOP 00 §5A)
    head = re.sub(r"<title>.*?</title>", f"<title>{PRESERVED_TITLE}</title>", head, count=1, flags=re.S)
    head = re.sub(
        r'(<meta name="description" content=")[^"]*',
        lambda m: m.group(1) + PRESERVED_DESC,
        head,
        count=1,
    )
    for prop, val in (
        ("title", PRESERVED_TITLE),
        ("description", PRESERVED_DESC),
        ("url", PRESERVED_CANONICAL),
        ("image", PRESERVED_OG_IMAGE),
    ):
        head = re.sub(
            rf'(<meta property="og:{prop}" content=")[^"]*',
            lambda m, v=val: m.group(1) + v,
            head,
            count=1,
        )
    head = re.sub(
        r'(<link rel="canonical" href=")[^"]*',
        lambda m: m.group(1) + PRESERVED_CANONICAL,
        head,
        count=1,
    )
    # Strip template-specific JSON-LD, yt-embed and duplicate secrets assets
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", head, flags=re.S)
    head = re.sub(r'<script defer src="/assets/yt-embed\.js(?:\?[^"]*)?"></script>', "", head)
    head = re.sub(r'<link rel="stylesheet" href="/assets/yt-embed\.css(?:\?[^"]*)?">', "", head)
    head = re.sub(r'<link rel="stylesheet" href="/assets/warhammer-survivors/secrets-codes\.css(?:\?[^"]*)?">', "", head)
    head = re.sub(r'<script defer src="/assets/warhammer-survivors/secrets-codes\.js(?:\?[^"]*)?"></script>', "", head)

    css_href = f"{CSS_REL}?v={asset_hash(CSS_REL)}"
    inject_head = f'<link rel="stylesheet" href="{css_href}"><script defer src="{JS_REL}"></script>'
    if "</head>" not in head:
        raise RuntimeError("Malformed template: missing </head>")
    head = head.replace("</head>", inject_head + "</head>", 1)

    # Set body data-format="codes" and keep v320/v321 flags
    head = re.sub(
        r"<body[^>]*>",
        '<body data-v321="1" data-format="codes" data-v320="1" class="guide-layout wh-theme wh-guide">',
        head,
        count=1,
    )

    new_main_inner = render_secrets_main(data, active, needs_review)
    html = head + '<main id="main" class="wrap">' + new_main_inner + "</main>" + footer
    html = "\n".join(line.rstrip() for line in html.splitlines())
    SECRETS_HTML.parent.mkdir(parents=True, exist_ok=True)
    write_html(SECRETS_HTML, html, encoding="utf-8")
    return compute_stats(active, data["riddles"])


def main():
    parser = argparse.ArgumentParser(description="Build /warhammer-survivors/secrets/ from data/warhammer-codes.json")
    parser.add_argument("--as-of", default=None, help="ISO date/datetime for deterministic filtering")
    parser.add_argument("--as-of-updated", action="store_true", help="Anchor clock to data/warhammer-codes.json updated date")
    args = parser.parse_args()
    stats = build(as_of=args.as_of, as_of_updated=args.as_of_updated)
    print(f"Built /warhammer-survivors/secrets/: {stats['total']} codes ({stats['c40k']} 40K, {stats['caos']} AoS, {stats['cuni']} Paint Pots, {stats['cfu1']} Free Update 1), {stats['rtotal']} riddles")


if __name__ == "__main__":
    main()
