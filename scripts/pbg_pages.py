"""Pokémon Battlegrounds inner guide pages: Tier List (F3), Mobile & Download (F7), Ranks & Rules (F4/Entry).

Single source of truth:
- Ladder usage, 474 main fighters (886 playable with pre-evos), 15 held items & 9 playable G-Max data: data/pokemon-battlegrounds-tier-data.json
- Pure Python stdlib only (CI zero third-party deps, SOP v3.46).
"""
from html import escape
from pathlib import Path
import hashlib
import json
import struct

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://megabonk.org"
BASE = "/pokemon-battlegrounds/"
GAME = "https://pbranked.com/"
USAGE_URL = "https://pbranked.com/usage"
ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
UPDATED = "2027-01-03"
UPDATED_LABEL = "3 January 2027"
MOBILE_UPDATED_LABEL = "3 January 2027"
TIER_UPDATED_LABEL = "3 January 2027"

BUILD_GUIDES = {
    "armarouge": ("/pokemon-battlegrounds/builds/armarouge/", "armarouge-zapdos-magearna"),
    "magearna": ("/pokemon-battlegrounds/builds/magearna/", "armarouge-zapdos-magearna"),
    "zapdosRG": ("/pokemon-battlegrounds/builds/zapdos/", "zapdos-garchomp-golisopod"),
}

ALL_TYPES = [
    "Normal", "Fire", "Water", "Grass", "Electric", "Ice", "Fighting", "Poison", "Ground",
    "Flying", "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy",
]


def asset_hash(rel_path):
    fp = ROOT / rel_path.lstrip("/")
    if not fp.exists():
        raise FileNotFoundError(f"Missing required asset: {rel_path}")
    return hashlib.sha256(fp.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]


def image_dims(rel_path):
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


def safe_json_ld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def clean_html(text):
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def load_tier_data():
    return json.loads((ROOT / "data/pokemon-battlegrounds-tier-data.json").read_text(encoding="utf-8"))


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def table(label, headers, rows):
    th = "".join(f'<th scope="col">{h}</th>' for h in headers)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def shot(src_800, alt, src_1280="", eager=False):
    w, h = image_dims(src_800)
    if src_1280:
        w12, h12 = image_dims(src_1280)
        srcset = f' srcset="{escape(src_800, quote=True)} {w}w, {escape(src_1280, quote=True)} {w12}w" sizes="(max-width: 800px) calc(100vw - 32px), 800px"'
        dw, dh = w12, h12
    else:
        srcset = ""
        dw, dh = w, h
    ld = "eager" if eager else "lazy"
    return (
        f'<figure class="pbg-shot"><img src="{escape(src_800, quote=True)}"{srcset}'
        f' width="{dw}" height="{dh}" loading="{ld}" alt="{escape(alt, quote=True)}"></figure>'
    )


def faq_block(qa_pairs):
    cards = "".join(
        f'<div class="pbg-faq-item"><h3>{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in qa_pairs
    )
    html = f'<section class="pbg-section" id="faq"><h2>Frequently Asked Questions</h2><div class="pbg-faq-list">{cards}</div></section>'
    return html, [q for q, _ in qa_pairs]


TIER_QA = [
    (
        "How are the Pokémon Battlegrounds tiers calculated?",
        "Tiers combine 14-day official Master Ball+ 3v3 ladder usage (15,641 teams from 28 early-January climbers after the monthly reset) with win rates from pbranked.com/usage. Because early-season Master win rates run elevated (~71% average), S-tier requires high-usage OU (10.0% or higher) and at least a 74.0% win rate; A-tier covers remaining OU picks plus proven UU standouts (100+ teams, 76.0%+ WR); B-tier covers remaining UU picks at 62.0%+ WR; C-tier covers lower-WR UU picks and high-WR RU specialists."
    ),
    (
        "Why is Zapdos #1 in Master Ball+ 3v3?",
        "Zapdos sits at 580 base stat total—just below PB Ranked's 600-BST gimmick threshold—so a team can pair Zapdos with a Mega Evolution, Gigantamax or Battle Bond without losing its gimmick slot. In the early-January 14-day snapshot, Zapdos holds #1 in Master Ball+ 6v6 (65.4% usage, 75.4% WR), #2 in All Players 3v3 (13.8% usage, 66.1% WR) and S-tier in Master Ball+ 3v3 (#4 at 15.1% usage, 76.1% WR) alongside Golisopod, Alolan Ninetales, Magearna, Raging Bolt and Charizard."
    ),
    (
        "How many held items can a team bring in PB Ranked?",
        "A 3v3 team can equip 1 held item total, and a 6v6 team can equip up to 2 held items. No duplicate items are allowed on the same team, and a Pokémon set to Mega Evolve cannot hold an item."
    ),
]

MOBILE_QA = [
    (
        "Is there an official Pokémon Battlegrounds or PB Ranked APK?",
        "No. PB Ranked has no official Android APK, Google Play listing, or Apple App Store app. Avoid third-party APK downloads and open pbranked.com directly in your mobile browser."
    ),
    (
        "How do I play PB Ranked in full screen on iPhone?",
        "Because iOS Safari does not support the web full-screen API, open pbranked.com in Safari, tap the Share button, choose Add to Home Screen, and launch PB Ranked from that Home Screen icon to play without browser bars."
    ),
    (
        "Why does PB Ranked lag on my phone, and can I play offline?",
        "Open your Trainer icon (top right) → Settings, switch Graphics to Light (smoother on weak phones), keep Battle view on 2D, and turn on Calm camera. PB Ranked cannot be played offline because even Solo modes run on its server."
    ),
    (
        "Is Pokémon Battlegrounds (PB Ranked) on Roblox, Steam or itch.io?",
        "No. Pokémon Battlegrounds (PB Ranked) is a standalone browser game at pbranked.com, not a Roblox experience or Steam/itch.io download. You do not need the Roblox app or any installer—open pbranked.com directly in Chrome, Safari, Edge or Firefox on PC or mobile."
    ),
]

RANKS_QA = [
    (
        "Can you drop out of Master Ball or Great Ball in PB Ranked?",
        "No. Losses can lower your division inside a tier (for example from Great Ball 2 back to Great Ball 3), but you never drop out of a tier once reached. In Master Ball, Elo cannot fall below 1000 for the rest of the monthly season."
    ),
    (
        "How does Mega Evolution interact with legendary Pokémon?",
        "Each team gets one gimmick slot per battle. Any legendary or mythical Pokémon with a base stat total (BST) of 600 or higher automatically fills that gimmick slot, blocking Mega Evolution or Gigantamax—with Regigigas as the sole gimmick-free exception. Legendaries below 600 BST (such as Zapdos at 580) leave your Mega slot open."
    ),
    (
        "How do you earn Challenge Stars and Win Stars in PB Ranked?",
        "Daily challenges grant 1 star each (resetting 00:00 UTC) and weekly challenges grant 3 stars (resetting Monday) for cosmetic Star Road rewards and titles up to Legend at 600 stars. Per-fighter Win Stars unlock at 100, 500 and 1,000 wins in any non-practice mode."
    ),
]

INNER_FAQS = {
    "pokemon-battlegrounds/tier-list/index.html": [q for q, _ in TIER_QA],
    "pokemon-battlegrounds/mobile/index.html": [q for q, _ in MOBILE_QA],
    "pokemon-battlegrounds/ranks/index.html": [q for q, _ in RANKS_QA],
}


def inner_shell(route, title, desc, og_image, fmt, main_html, extra_head="", faq_script=""):
    theme_v = asset_hash("assets/pokemon-battlegrounds/theme.css")
    layout_v = asset_hash("assets/guide-article-layout.css")
    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="{SITE}{route}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="{SITE}{route}">'
        f'<meta property="og:image" content="{SITE}{og_image}">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css?v={layout_v}">'
        f'<link rel="stylesheet" href="/assets/pokemon-battlegrounds/theme.css?v={theme_v}">'
        f'{ADS}{extra_head}{faq_script}</head>'
        f'<body class="guide-layout pbg-theme pbg-guide" data-format="{escape(fmt, quote=True)}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}"><span>Pokémon Battlegrounds<small>Unofficial PB Ranked guide</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Pokémon Battlegrounds tasks"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Pokémon Battlegrounds tasks"></nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main"><article>{main_html}</article></main>'
        f'<footer class="footer"></footer></body></html>'
    )
    return clean_html(html)


def build_tier_list():
    data = load_tier_data()
    route = f"{BASE}tier-list/"
    m3 = data["modes"]["master_3v3"]
    a3 = data["modes"]["all_3v3"]
    m6 = data["modes"]["master_6v6"]
    a6 = data["modes"]["all_6v6"]

    m3_by = {r["key"]: r for r in m3["list"]}
    a3_by = {r["key"]: r for r in a3["list"]}
    m6_by = {r["key"]: r for r in m6["list"]}
    a6_by = {r["key"]: r for r in a6["list"]}

    # Build S/A/B/C grid (08 F3: .tier-grid before first H2)
    tier_rows_html = []
    for t_label in ("S", "A", "B", "C"):
        keys = data["tiers_3v3_master"][t_label]
        chips = []
        for k in keys:
            r = m3_by.get(k)
            if not r:
                continue
            wr_txt = f"{r['win_rate']:.1f}% WR" if r["win_rate"] is not None else "—"
            chips.append(
                f'<a class="pbg-chip" href="#fighter-{escape(k, quote=True)}">'
                f'<img class="pbg-icon" src="{escape(r["icon"], quote=True)}" width="30" height="30" alt="" loading="eager">'
                f'<span>{escape(r["name"])} <small>{r["usage"]:.1f}% · {wr_txt}</small></span></a>'
            )
        tier_rows_html.append(
            f'<div class="tier-row"><div class="tier-label tier-{t_label}">{t_label}</div>'
            f'<div class="tier-chips">{"".join(chips)}</div></div>'
        )

    # Top picks by goal table
    goal_rows = [
        [
            "<strong>Master Ball+ 3v3 S-Tier Core</strong>",
            "Golisopod, Alolan Ninetales, Zapdos, Magearna, Raging Bolt, Charizard",
            "Early-January Master Ball+ climbers favor Mega Golisopod (31.5% usage, 74.8% WR), Aurora Veil Alolan Ninetales (20.2%, 74.2% WR), 580-BST Zapdos (15.1%, 76.1% WR), Mega Magearna (14.2%, 75.0% WR), Raging Bolt (13.5%, 75.3% WR) and Mega Charizard (10.9%, 74.6% WR), with Armarouge #2 in Master usage (20.5%) and #1 across All Players 3v3 (17.5%).",
            "Magearna (600 BST) occupies your team's single gimmick slot, locking out a second Mega or 600+ BST legendary."
        ],
        [
            "<strong>Best Beginner / Auto-Friendly</strong>",
            "Armarouge, Zapdos, Garchomp, Gardevoir, Ursaluna",
            "Reliable ranged pressure (Armarouge 66.0% All-Player 3v3 WR), Roost sustain (Zapdos 66.1% WR) and bulky brawlers (Garchomp 65.4% WR) stay consistent while learning Manual dodging and Guard timing.",
            "Ursaluna and Gardevoir still need team coverage against fast burst leads; practice switching on its 10 s cooldown."
        ],
        [
            "<strong>6v6 Ladder Staples</strong>",
            "Zapdos, Armarouge, Garchomp, Ursaluna, Kingambit",
            "6v6 allows 2 held items per team and 7-minute clocks—Zapdos (#1 at 65.4% Master / 27.5% All 6v6 usage) and Armarouge (#2 at 42.3% Master / 24.7% All) anchor almost half of all ladder teams.",
            "Longer matches mean healing moves (2 uses per fighter) must be saved for key matchups."
        ],
        [
            "<strong>High-Win-Rate Specialists (UU / RU)</strong>",
            "Gyarados, Ninetales, Crobat, Great Tusk, Golurk",
            "Proven Master Ball+ 3v3 UU standouts Gyarados (82.5% WR, 885 teams), Ninetales (81.2% WR), Crobat (77.5% WR) and Great Tusk (77.3% WR) clear the A-tier UU bar, while RU sleeper Golurk hits 78.0% WR.",
            "Smaller early-season sample sizes and stricter matchup positioning than plug-and-play OU picks."
        ],
        [
            "<strong>Popularity Traps to Build Around</strong>",
            "Greninja, Dragonite, Charizard (unbuilt)",
            "Popular across All Players 3v3 (Charizard 13.7% usage / 56.8% WR, Greninja 7.8% / 54.3% WR, Dragonite 4.8% / 53.4% WR), yet Greninja drops to 37.8% WR in Master Ball+ 3v3 when teams fail to support its frail defensive profile.",
            "Mega Charizard thrives in Master Ball+ (74.6% WR) when paired with proper support and Swords Dance / Dragon Rush sets, but casual all-special kits underperform."
        ],
    ]

    # Detailed cards for S-tier & top A-tier fighters
    def detail_cards(keys, tier_tag):
        cards = []
        for k in keys:
            r = m3_by.get(k)
            if not r:
                continue
            a_r = a3_by.get(k)
            m6_r = m6_by.get(k)
            moves_txt = ", ".join(f"{escape(x['name'])} ({x['pct']}%)" for x in r["moves"][:4]) or "—"
            mates_txt = ", ".join(f"{escape(x['name'])} ({x['pct']}%)" for x in r["mates"][:3]) or "—"
            items_txt = ", ".join(f"{escape(x['name'])} ({x['pct']}%)" for x in r["items"][:2]) or "Mega / None"
            flags = []
            if r["mega"]:
                flags.append(f"Mega {r['mega_rate']:.0f}%" if r["mega_rate"] is not None else "Has Mega")
            if r["bond"]:
                flags.append("Battle Bond")
            if r["gmax"]:
                flags.append("Has G-Max")
            if r["fills_gimmick"]:
                flags.append("Uses Gimmick slot (600+ BST Legend)")
            elif r["legendary"]:
                flags.append("Gimmick-free Legend")
            badge_str = " · ".join(flags) if flags else f"BST {r['bst']}"
            all_wr = f"{a_r['win_rate']:.1f}%" if (a_r and a_r["win_rate"] is not None) else "—"
            m6_wr = f"{m6_r['win_rate']:.1f}%" if (m6_r and m6_r["win_rate"] is not None) else "—"
            build_ctas = []
            if k in BUILD_GUIDES:
                b_href, b_preset = BUILD_GUIDES[k]
                build_ctas.append(f'<a class="pbg-inline-cta" href="{b_href}">Full {escape(r["name"])} Build →</a>')
                build_ctas.append(f'<a href="/pokemon-battlegrounds/team-builder/?preset={b_preset}">Load in Team Builder →</a>')
            else:
                build_ctas.append(f'<a href="/pokemon-battlegrounds/team-builder/?team={escape(k, quote=True)},armarouge,zapdosRG">Test in Team Builder →</a>')
            cards.append(
                f'<div class="pbg-detail-card">'
                f'<div class="pbg-detail-head">'
                f'<img class="pbg-icon-lg" src="{escape(r["icon"], quote=True)}" width="38" height="38" alt="" loading="lazy">'
                f'<div><h3>{escape(r["name"])} <span class="pbg-utag u-{r["tier"]}">{tier_tag} · {r["tier"]}</span></h3>'
                f'<p class="pbg-detail-stats">Master 3v3: {r["usage"]:.1f}% usage · {r["win_rate"]:.1f}% WR ({r["uses"]:,} teams) · {escape(badge_str)}</p></div></div>'
                f'<p><strong>Top moves:</strong> {moves_txt}</p>'
                f'<p><strong>Best teammates:</strong> {mates_txt} · <strong>Items:</strong> {items_txt}</p>'
                f'<p><strong>Cross-ladder:</strong> All-Player 3v3 WR {all_wr} · Master Ball+ 6v6 WR {m6_wr} · Lead rate {r["lead"]:.0f}%</p>'
                f'<p>{" · ".join(build_ctas)}</p>'
                f'</div>'
            )
        return f'<div class="pbg-detail-grid">{"".join(cards)}</div>'

    # Full 319-fighter interactive table rows (unified across all 319 keys)
    all_keys = []
    seen_k = set()
    for bucket in (m3["list"], a3["list"], m6["list"], a6["list"]):
        for r in bucket:
            if r["key"] not in seen_k:
                seen_k.add(r["key"])
                all_keys.append(r["key"])

    def pack_metric(row):
        if not row:
            return ""
        wr = "" if row["win_rate"] is None else f"{row['win_rate']:.1f}"
        return f"{row['rank']}|{row['tier']}|{row['usage']:.2f}|{wr}|{row['uses']}"

    def pack_moves(row):
        if not row:
            return ""
        return ", ".join(x["name"] for x in (row.get("moves") or [])[:3])

    table_rows = []
    for k in all_keys:
        base = m3_by.get(k) or a3_by.get(k) or m6_by.get(k) or a6_by.get(k)
        cur = m3_by.get(k)
        rank_s = str(cur["rank"]) if cur else "—"
        tier_s = cur["tier"] if cur else "—"
        tier_cls = f"u-{tier_s}" if cur else "u-NU"
        usage_s = f"{cur['usage']:.2f}%" if cur else "No sample"
        wr_s = f"{cur['win_rate']:.1f}%" if (cur and cur["win_rate"] is not None) else "—"
        uses_s = f"{cur['uses']:,}" if cur else "0"
        moves_s = pack_moves(cur) or "No sample in this mode"
        types_s = " / ".join(base["types"])
        badges = []
        if base["mega"]:
            badges.append('<span class="pbg-badge">Mega</span>')
        if base["gmax"]:
            badges.append('<span class="pbg-badge">G-Max</span>')
        if base["fills_gimmick"]:
            badges.append('<span class="pbg-badge gimmick">Gimmick</span>')
        elif base["legendary"]:
            badges.append('<span class="pbg-badge">Legend</span>')
        table_rows.append(
            f'<tr id="fighter-{escape(k, quote=True)}" data-fighter="{escape(k, quote=True)}"'
            f' data-name="{escape(base["name"], quote=True)}" data-bst="{base["bst"]}"'
            f' data-types="{escape(",".join(base["types"]), quote=True)}"'
            f' data-mega="{"1" if base["mega"] else "0"}" data-gmax="{"1" if base["gmax"] else "0"}"'
            f' data-legend="{"1" if base["legendary"] else "0"}" data-gimmick="{"1" if base["fills_gimmick"] else "0"}"'
            f' data-m3="{pack_metric(m3_by.get(k))}" data-a3="{pack_metric(a3_by.get(k))}"'
            f' data-m6="{pack_metric(m6_by.get(k))}" data-a6="{pack_metric(a6_by.get(k))}"'
            f' data-m3-moves="{escape(pack_moves(m3_by.get(k)), quote=True)}" data-a3-moves="{escape(pack_moves(a3_by.get(k)), quote=True)}"'
            f' data-m6-moves="{escape(pack_moves(m6_by.get(k)), quote=True)}" data-a6-moves="{escape(pack_moves(a6_by.get(k)), quote=True)}">'
            f'<td data-col="rank">{rank_s}</td>'
            f'<td><div class="pbg-fighter-cell">'
            f'<img class="pbg-icon" src="{escape(base["icon"], quote=True)}" width="30" height="30" alt="" loading="lazy">'
            f'<div><strong>{escape(base["name"])}</strong>{"".join(badges)}</div></div></td>'
            f'<td><span data-col="tier" class="pbg-utag {tier_cls}">{tier_s}</span></td>'
            f'<td data-col="usage">{usage_s}</td>'
            f'<td data-col="wr">{wr_s}</td>'
            f'<td data-col="uses">{uses_s}</td>'
            f'<td>{escape(types_s)}</td>'
            f'<td>{base["bst"]}</td>'
            f'<td data-col="moves">{escape(moves_s)}</td>'
            f'</tr>'
        )
    table_rows.append('<tr class="empty-row" hidden><td colspan="9">No fighters matched your current filters. Click Reset to show all fighters.</td></tr>')

    # Held items table (15 items from Master Ball+ 3v3 & All 3v3)
    all_items_by = {it["name"]: it for it in a3["items"]}
    item_rows = []
    for it in m3["items"]:
        ait = all_items_by.get(it["name"], {})
        holders = ", ".join(f"{escape(h['name'])} ({h['pct']}%)" for h in it["top_holders"][:3]) or "—"
        item_rows.append([
            f'<strong>{escape(it["name"])}</strong>',
            f'{it["usage"]:.1f}%',
            f'{it["win_rate"]:.1f}%' if it["win_rate"] is not None else "—",
            f'{ait.get("usage", 0):.1f}%' if ait else "—",
            holders,
            escape(it["effect"]),
        ])

    type_opts = "".join(f'<option value="{t}">{t}</option>' for t in ALL_TYPES)
    tool_js_v = asset_hash("assets/pokemon-battlegrounds/tier-list.js")

    faq_html, faq_qs = faq_block(TIER_QA)

    main_html = f'''<header class="article-head" id="guide">
<p class="eyebrow">Pokémon Battlegrounds · Meta &amp; Usage</p>
<h1>Pokémon Battlegrounds Tier List (PB Ranked Meta)</h1>
<p class="byline">Megabonk.org · Updated {TIER_UPDATED_LABEL} · 14-day Official Ladder Data (3v3: Master Ball+ {m3["teams"]:,} / All {a3["teams"]:,} teams · 6v6: Master Ball+ {m6["teams"]:,} / All {a6["teams"]:,} teams)</p>
<p class="article-deck"><strong>Golisopod, Alolan Ninetales, Zapdos, Magearna, Raging Bolt and Charizard lead S-tier in the early-January Master Ball+ 3v3 snapshot</strong> (with Armarouge #1 across All Players 3v3 at 17.5% usage and #2 in Master Ball+ 3v3 at 20.5%). Following PB Ranked's massive 2 January 2027 roster expansion (+562 forms), the table below tracks all <strong>{len(all_keys)} main-roster fighters</strong> (467 standard + 7 earned Star Road legendaries—including new headline additions Deoxys, Zeraora, Silvally, Smeargle, Baxcalibur and 5 new Megas—while 412 additional pre-evolution stages are selectable inside pbranked.com via each card's <strong>⇄</strong> switcher for 886 playable forms total). Click any fighter chip to jump straight to its full stats row.</p>
</header>
<nav class="pbg-toc filter-bar" aria-label="On this page"><a href="#by-goal">Best Picks by Goal</a><a href="#s-tier">S-Tier</a><a href="#a-tier">A-Tier</a><a href="#all-fighters">All {len(all_keys)} Fighters</a><a href="#held-items">Held Items (15)</a><a href="#faq">FAQ</a></nav>
<section class="pbg-tier-hero" id="tier-grid" aria-label="3v3 Master Ball+ Tier List">
<div class="tier-grid">{"".join(tier_rows_html)}</div>
<p class="byline">Early-January reset note: PB Ranked resets ladders monthly, so the current Master Ball+ 3v3 pool reflects 28 early climbers ({m3["teams"]:,} teams) with elevated win rates; compare with the All-Players 3v3 tab ({a3["players"]:,} players, {a3["teams"]:,} teams) for broad-ladder baselines. Tier rules: <strong>S</strong> = OU (≥10.0% usage) + ≥74.0% WR · <strong>A</strong> = remaining OU or proven UU (≥100 teams, ≥76.0% WR) · <strong>B</strong> = remaining UU ≥62.0% WR · <strong>C</strong> = lower-WR UU &amp; high-WR RU specialists. Live stats source: {ext(USAGE_URL, "pbranked.com/usage")}.</p>
<nav class="pbg-action-bar" aria-label="Quick filters and team tools">
  <a href="/pokemon-battlegrounds/team-builder/?preset=armarouge-zapdos-magearna">Build Best 3v3 Team →</a>
  <a href="/pokemon-battlegrounds/tier-list/?mode=master_3v3&amp;sort=winrate#all-fighters">Sort 3v3 by Win Rate</a>
  <a href="/pokemon-battlegrounds/tier-list/?mode=master_6v6#all-fighters">Master Ball+ 6v6 Meta</a>
  <a href="/pokemon-battlegrounds/tier-list/?filter=free-legend&amp;sort=usage#all-fighters">Gimmick-Free Legends</a>
  <a href="/pokemon-battlegrounds/tier-list/?filter=mega&amp;sort=winrate#all-fighters">All Mega Fighters</a>
  <a href="/pokemon-battlegrounds/builds/magearna/">Solo S-Tier Magearna Build</a>
</nav>
</section>

<section class="pbg-section" id="by-goal">
<h2>Best Picks by Goal</h2>
<p class="pbg-prose">Usage alone can mislead new trainers: popular All-Player 3v3 picks like Greninja (7.8% usage, 54.3% WR) drop to 37.8% WR in Master Ball+, while disciplined ranged cores and Mega/Aurora Veil builds dominate high-Elo lobbies. Pick your core based on your ladder goal, or test combinations live in the <a href="/pokemon-battlegrounds/team-builder/">3v3 &amp; 6v6 Team Builder</a>:</p>
{table("PB Ranked best picks by goal", ["Goal", "Best Picks", "Why They Win", "Trade-Off"], goal_rows)}
{shot("/assets/pokemon-battlegrounds/images/battle-hud-800.webp", "PB Ranked real-time 3v3 battle HUD showing active moves 1 to 4, Z/X/C bench slots, Mega Evolve toggle and 4-minute match timer", "/assets/pokemon-battlegrounds/images/battle-hud-960.webp")}
</section>

<section class="pbg-section" id="s-tier">
<h2>S-Tier Breakdown (Master Ball+ 3v3)</h2>
<p class="pbg-prose">In the early-January Master Ball+ 3v3 snapshot ({m3["players"]} early climbers, {m3["teams"]:,} teams), six high-usage OU cores clear both S-tier marks (≥10.0% usage and ≥74.0% win rate): <strong>Golisopod</strong>, <strong>Alolan Ninetales</strong>, <strong>Zapdos</strong>, <strong>Magearna</strong>, <strong>Raging Bolt</strong> and <strong>Charizard</strong>. Remember that 600-BST Magearna fills your team's single gimmick slot automatically, while 580-BST Zapdos leaves it free (see <a href="/pokemon-battlegrounds/ranks/#gimmicks">Gimmick &amp; Mega rules</a>).</p>
{detail_cards(data["tiers_3v3_master"]["S"], "S")}
</section>

<section class="pbg-section" id="a-tier">
<h2>A-Tier Breakdown (Core Threats &amp; High-Win UU)</h2>
<p class="pbg-prose">A-tier covers the remaining 12 Master Ball+ 3v3 OU staples (Armarouge, Ursaluna, Garchomp, Clefable, Gengar, Kingambit, Swampert, Pikachu, Slowbro, Dracovish, Marshadow and Rhyperior) plus four proven UU standouts with 100+ teams and ≥76.0% early-season win rate: Gyarados (82.5% WR), Ninetales (81.2% WR), Crobat (77.5% WR) and Great Tusk (77.3% WR).</p>
{detail_cards(data["tiers_3v3_master"]["A"], "A")}
</section>

<section class="pbg-section" id="all-fighters" data-pbg-tier-tool>
<h2>All {len(all_keys)} Fighters: Interactive 3v3 &amp; 6v6 Data Table</h2>
<p class="pbg-prose">Switch between <strong>Master Ball+</strong> and <strong>All Players</strong> across <strong>3v3</strong> and <strong>6v6</strong> across all {len(all_keys)} main-roster fighters (467 standard + 7 earned Star Road legendaries; 412 pre-evolution stages are also selectable in-client via each fighter card's <strong>⇄</strong> switcher for 886 playable forms total). Official usage tiers update automatically for each mode (OU ≥4.5%, UU ≥1.5%, RU ≥0.5%, NU below 0.5%). Filter by gimmick-free legendaries to find high-stat picks—including newly added 570-BST <strong>Silvally</strong>—that still leave room for a Mega Evolution.</p>
<div class="pbg-mode-tabs" role="group" aria-label="Ladder format and rank">
  <button type="button" class="pbg-mode-tab is-active" data-mode="master_3v3" aria-pressed="true" data-sample="3v3 · Master Ball+: {m3['players']:,} players, {m3['teams']:,} teams (last 14 days)">3v3 · Master Ball+</button>
  <button type="button" class="pbg-mode-tab" data-mode="all_3v3" aria-pressed="false" data-sample="3v3 · All Players: {a3['players']:,} players, {a3['teams']:,} teams (last 14 days)">3v3 · All Players</button>
  <button type="button" class="pbg-mode-tab" data-mode="master_6v6" aria-pressed="false" data-sample="6v6 · Master Ball+: {m6['players']:,} players, {m6['teams']:,} teams (last 14 days)">6v6 · Master Ball+</button>
  <button type="button" class="pbg-mode-tab" data-mode="all_6v6" aria-pressed="false" data-sample="6v6 · All Players: {a6['players']:,} players, {a6['teams']:,} teams (last 14 days)">6v6 · All Players</button>
</div>
<div class="pbg-toolbar">
  <input type="search" data-pbg-search placeholder="Search fighter, type or move…" aria-label="Search fighters by name, type or move">
  <select data-pbg-tier aria-label="Filter by usage tier">
    <option value="">All usage tiers</option>
    <option value="OU">OU (≥4.5%)</option>
    <option value="UU">UU (≥1.5%)</option>
    <option value="RU">RU (≥0.5%)</option>
    <option value="NU">NU (&lt;0.5%)</option>
  </select>
  <select data-pbg-type aria-label="Filter by Pokémon type">
    <option value="">All 18 types</option>
    {type_opts}
  </select>
  <select data-pbg-tag aria-label="Filter by trait">
    <option value="">All traits</option>
    <option value="mega">Has Mega Evolution</option>
    <option value="gmax">Has Gigantamax</option>
    <option value="legend">Legendary / Mythical</option>
    <option value="free-legend">Gimmick-free Legend (&lt;600 BST / Regigigas)</option>
  </select>
  <select data-pbg-sort aria-label="Sort fighters">
    <option value="usage">Sort: Usage %</option>
    <option value="winrate">Sort: Win rate %</option>
    <option value="bst">Sort: Base stat total</option>
    <option value="name">Sort: Name (A–Z)</option>
  </select>
  <button type="button" data-pbg-reset>Reset</button>
  <button type="button" data-pbg-copy-url>Copy Filter Link</button>
</div>
<div class="pbg-status-bar">
  <span data-pbg-status aria-live="polite">Showing {len(all_keys)} of {len(all_keys)} fighters in 3v3 · Master Ball+.</span>
  <span class="pbg-copy-msg" data-pbg-copy-feedback aria-live="polite"></span>
  <span data-pbg-sample>3v3 · Master Ball+: {m3["players"]:,} players, {m3["teams"]:,} teams (last 14 days)</span>
</div>
<div class="table-wrap" tabindex="0" role="region" aria-label="All PB Ranked fighters usage and win rates">
<table>
  <thead><tr><th scope="col">#</th><th scope="col">Fighter</th><th scope="col">Tier</th><th scope="col">Usage</th><th scope="col">Win Rate</th><th scope="col">Teams</th><th scope="col">Type</th><th scope="col">BST</th><th scope="col">Common Moves</th></tr></thead>
  <tbody data-pbg-body>{"".join(table_rows)}</tbody>
</table>
</div>
{shot("/assets/pokemon-battlegrounds/images/usage-ladder-800.webp", "PB Ranked official Usage page showing 3v3 All Players Last 14 Days OU leaderboard with Charizard, Zapdos, Greninja, Garchomp, Gengar and Armarouge usage bars and win rates", "/assets/pokemon-battlegrounds/images/usage-ladder-1280.webp")}
</section>

<section class="pbg-section" id="held-items">
<h2>Held Items Tier &amp; Usage (All 15 Items)</h2>
<p class="pbg-prose">Standard 3v3 teams allow <strong>1 held item</strong>; 6v6 teams allow <strong>2 held items</strong>. Each item can appear only once per team, and a Pokémon using Mega Evolution cannot hold an item. Eviolite works only on unevolved Pokémon, and Booster Energy works only on Paradox fighters with Protosynthesis or Quark Drive.</p>
{table("PB Ranked held items usage and effects", ["Item", "Master 3v3 Usage", "Master 3v3 WR", "All 3v3 Usage", "Top Holders (Master 3v3)", "Exact Effect"], item_rows)}
{shot("/assets/pokemon-battlegrounds/images/usage-held-items-800.webp", "PB Ranked official Master Ball+ Held Items usage ranking showing Sitrus Berry, Expert Belt, Assault Vest and all 15 competitive held items", "/assets/pokemon-battlegrounds/images/usage-held-items-1020.webp")}
<p class="pbg-prose">Ready to build and climb? Test item and gimmick caps live in our <a href="/pokemon-battlegrounds/team-builder/?preset=armarouge-zapdos-magearna">3v3 &amp; 6v6 Team Builder</a>, read dedicated builds for <a href="/pokemon-battlegrounds/builds/armarouge/">Armarouge</a>, <a href="/pokemon-battlegrounds/builds/magearna/">Magearna</a> and <a href="/pokemon-battlegrounds/builds/zapdos/">Zapdos</a>, or check the exact <a href="/pokemon-battlegrounds/ranks/">Beginner-to-Champion rank points &amp; Elo thresholds</a>.</p>
</section>

{faq_html}
<p><a href="#guide">Back to top ↑</a></p>'''

    extra_head = f'<script defer src="/assets/pokemon-battlegrounds/tier-list.js?v={tool_js_v}"></script>'
    html = inner_shell(
        route,
        "Pokémon Battlegrounds Tier List (PB Ranked 3v3 & 6v6 Meta)",
        f"PB Ranked tier list built from 14-day official ladder data: Master Ball+ S-to-C rankings, all {len(all_keys)} fighters with win rates and moves, plus all 15 held items.",
        "/assets/pokemon-battlegrounds/images/usage-ladder-1280.webp",
        "tier",
        main_html,
        extra_head=extra_head,
    )
    out = ROOT / "pokemon-battlegrounds/tier-list/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_html(out, html, encoding="utf-8")
    return {"route": route, "rel": "pokemon-battlegrounds/tier-list/index.html", "questions": faq_qs, "tool_hash": tool_js_v}


def build_mobile():
    route = f"{BASE}mobile/"
    platform_rows = [
        ["<strong>Android</strong> (Chrome / Edge)", "Yes (Browser + PWA)", "Free", "No APK or Play Store listing on official pages — open pbranked.com or use Chrome menu → Add to Home screen / Install app", "Tap Full screen button or enable <em>Full screen battles</em> (requests full screen &amp; landscape lock where supported)"],
        ["<strong>iPhone / iPad</strong> (Safari)", "Yes (Browser + PWA)", "Free", "No App Store listing on official pages — open pbranked.com or tap Share → Add to Home Screen", "Open from the Home Screen icon (Safari has no in-tab full-screen API)"],
        ["<strong>Windows / Mac / Chromebook</strong>", "Yes (Browser)", "Free", "No desktop installer — open pbranked.com directly", "Click ⛶ Full screen in battle or enable <em>Full screen battles</em>"],
        ["<strong>Nintendo Switch / PS5 / Xbox</strong>", "No native app", "—", "Not listed on console stores", "Plug Xbox, PlayStation or Switch Pro controller into PC/phone to play"],
        ["<strong>Roblox / Steam / itch.io</strong>", "No (Standalone web game)", "—", "Not hosted on Roblox, Steam or itch.io; skip unofficial Roblox lookalikes", "Open pbranked.com directly in any PC or mobile browser"],
        ["<strong>Offline Play</strong>", "No", "—", "All current client modes connect to the game's server", "Online and Solo modes (Hollen Adventure, Battle Tower, Tutorial, Dojo, Practice) require internet"],
    ]

    settings_rows = [
        ["<strong>Graphics</strong>", "Light (smoother on weak phones)", "Cuts visual load on older Android/iPhone devices; reload applies it from your next battle."],
        ["<strong>Battle view</strong>", "2D", "Keep 2D on mid-range or older phones instead of 3D (beta) for steadier frame timing."],
        ["<strong>Full screen battles</strong>", "On (Android / Desktop)", "Requests full screen and attempts landscape orientation lock when a match begins (behavior depends on browser support)."],
        ["<strong>Battle layout</strong>", "Auto (or Vertical / Landscape)", "Choose Auto (fits the screen), force Vertical (phone upright) or lock Landscape; saved locally and applied from your next battle."],
        ["<strong>Phone buttons</strong>", "Move and resize", "Shown on touchscreens under Trainer → Settings (open from the main menu outside a battle) to drag and resize the stick, Dodge, Guard, Moves, Team and Mega controls; saved locally per orientation and Auto/Manual mode."],
        ["<strong>Language</strong>", "English / 中文（简体）", "Switches client UI text between English and Simplified Chinese (auto-detects Chinese browsers or saves your manual choice locally and reloads)."],
        ["<strong>Calm camera</strong>", "On", "Removes screen shake and battle zoom-ins; helps keep touch targets steady on smaller screens."],
        ["<strong>Auto attacks for me</strong>", "Off (hybrid touch)", "Lets Auto handle movement and dodging while you tap moves 1–4 yourself—easiest mobile control mode."],
        ["<strong>Start every battle in Manual</strong>", "Off at first", "Enable only after you are comfortable using the landscape left-side stick or arena drag."],
    ]

    faq_html, faq_qs = faq_block(MOBILE_QA)

    main_html = f'''<header class="article-head" id="guide">
<p class="eyebrow">Pokémon Battlegrounds · Platforms &amp; Setup</p>
<h1>Pokémon Battlegrounds Mobile, PC &amp; Download Guide</h1>
<p class="byline">Megabonk.org · Updated {MOBILE_UPDATED_LABEL} · PB Ranked Browser Client (pbranked.com)</p>
<p class="article-deck"><strong>Yes, you can play Pokémon Battlegrounds (PB Ranked) free on Android, iPhone, iPad and PC directly in your browser with no download.</strong> Official pages distribute only the web client at pbranked.com (no APK or store app). Android and desktop browsers support in-tab full screen, while iPhone players add it to the Home Screen to hide Safari bars.</p>
</header>

{table("PB Ranked platform support and install methods", ["Platform", "Available", "Price", "Download / Install", "Full-Screen Method"], platform_rows)}

<div class="pbg-callout warn"><strong>No official APK or store app listed:</strong> PB Ranked’s official channels link only to the browser client at {ext(GAME, "pbranked.com")}—not Google Play, the Apple App Store, Steam, Roblox or itch.io. Avoid third-party APK files claiming to be PB Ranked.</div>

<nav class="pbg-action-bar" aria-label="Mobile quick actions">
  <a href="/pokemon-battlegrounds/team-builder/?preset=beginner-auto-3v3">Load Mobile Auto-Friendly 3v3 Team →</a>
  <a href="/pokemon-battlegrounds/tier-list/?mode=all_3v3&amp;sort=winrate#all-fighters">All-Player 3v3 Top Win Rates</a>
  <a href="/pokemon-battlegrounds/ranks/#controls-table">Touch &amp; Controller Keybinds</a>
  <a href="/pokemon-battlegrounds/builds/zapdos/">Best Mobile Pivot: Zapdos Build</a>
</nav>

<nav class="pbg-toc" aria-label="On this page"><a href="#iphone">iPhone &amp; iPad Full Screen</a><a href="#android">Android Setup</a><a href="#settings">Best Mobile Settings</a><a href="#controls">Touch &amp; Controller Controls</a><a href="#faq">FAQ</a></nav>

<section class="pbg-section" id="iphone">
<h2>How to Install &amp; Play Full Screen on iPhone / iPad</h2>
<p class="pbg-prose">iPhone Safari does not allow normal web tabs to hide the address bar. PB Ranked ships a built-in web app manifest (<code>display: fullscreen</code>) specifically so iOS players can launch it like a native app:</p>
<ol class="pbg-prose">
  <li>Open {ext(GAME, "pbranked.com")} in <strong>Safari</strong> (not inside an in-app browser from TikTok, YouTube or Discord).</li>
  <li>Tap the <strong>Share</strong> icon at the bottom of Safari.</li>
  <li>Scroll down and tap <strong>Add to Home Screen</strong>, then confirm the name <strong>PB Ranked</strong>.</li>
  <li>Return to your Home Screen and launch <strong>PB Ranked</strong> from the new icon. Sign in with the same Discord or Google account you use on desktop.</li>
  <li>Turn your phone sideways (landscape) once a battle begins for the widest arena view.</li>
</ol>
{shot("/assets/pokemon-battlegrounds/images/mobile-entry-800.webp", "PB Ranked sign-in screen in a mobile browser showing the PB Ranked header, Discord and Google sign-in buttons, and trainer name prompt", "", eager=True)}
</section>

<section class="pbg-section" id="android">
<h2>How to Play &amp; Add to Home Screen on Android</h2>
<p class="pbg-prose">On Android, Chrome and Edge support both direct in-tab full screen and Home Screen installation:</p>
<ol class="pbg-prose">
  <li>Open <strong>pbranked.com</strong> in Chrome or Edge and sign in with Discord or Google.</li>
  <li>Optional app shortcut: tap the browser menu (⋮) and choose <strong>Add to Home screen</strong> or <strong>Install app</strong> so PB Ranked opens without browser chrome.</li>
  <li>Inside the client, tap your <strong>Trainer portrait</strong> (top right) → <strong>Settings</strong> and toggle <strong>Full screen battles</strong> on. Where the browser allows it, the client requests full screen with hidden navigation UI and attempts landscape orientation lock when a match starts.</li>
</ol>
<p class="pbg-prose"><strong>PC, Mac &amp; Chromebook:</strong> No download is needed—open pbranked.com in Chrome, Firefox, Edge or Safari. If you see a "You are playing in another tab or on another device" notice after switching between phone and PC, tap <strong>Play here</strong> so your active session moves cleanly to your current device.</p>
</section>

<section class="pbg-section" id="settings">
<h2>Best Phone Settings for Smooth Battles (Fix Mobile Lag)</h2>
<p class="pbg-prose">PB Ranked includes dedicated mobile performance switches under your <strong>Trainer icon (top right) → Settings</strong>. If your phone drops frames or overheats during particle-heavy moves, apply these exact settings:</p>
{table("Recommended mobile settings in PB Ranked", ["Setting", "Recommended Value", "What It Changes"], settings_rows)}
{shot("/assets/pokemon-battlegrounds/images/mobile-usage-800.webp", "PB Ranked Usage leaderboard in mobile landscape view showing 3v3, 6v6, Doubles, Tag Team, Pick 4, Monotype, rank and period tabs")}
</section>

<section class="pbg-section" id="controls">
<h2>Mobile Touch Controls &amp; Bluetooth Controllers</h2>
<ul class="pbg-prose">
  <li><strong>Landscape fixed stick (Manual):</strong> When you rotate your phone sideways and switch to Manual, PB Ranked displays a fixed movement stick in the space to the left of the arena so your thumb does not block your Pokémon.</li>
  <li><strong>Arena drag (Manual):</strong> You can also steer by dragging directly on the battle arena and tapping the <strong>Dodge</strong> (1.5 s cooldown) and <strong>Guard</strong> (0.5 s brace, 65% damage cut) buttons.</li>
  <li><strong>Custom button layout &amp; orientation (touchscreens):</strong> Under Trainer → Settings you can switch <strong>Battle layout</strong> between <em>Auto</em>, <em>Vertical (phone upright)</em> and <em>Landscape</em>, or tap <strong>Phone buttons → Move and resize</strong> from the main menu (outside a battle) to drag and resize the stick, Dodge, Guard, Moves, Team and Mega controls; changes save locally on that phone per orientation and Auto/Manual mode.</li>
  <li><strong>Hybrid touch mode (recommended for phones):</strong> Leave Auto on, then open Trainer Settings and uncheck <strong>Auto attacks for me</strong>. Your fighter automatically dodges and repositions while you focus on calling moves 1–4, bench switches and Mega Evolution.</li>
  <li><strong>Bluetooth controllers:</strong> Pair an Xbox, PlayStation or Switch Pro controller to your phone or PC and press any button in-game to switch prompts automatically. See every default button in our <a href="/pokemon-battlegrounds/ranks/#controls-table">Full Controls &amp; Rules Guide</a>, load a phone-friendly squad in our <a href="/pokemon-battlegrounds/team-builder/?preset=beginner-auto-3v3">3v3 Team Builder</a>, and check live win rates on the <a href="/pokemon-battlegrounds/tier-list/?mode=all_3v3#all-fighters">Pokémon Battlegrounds Tier List</a>.</li>
</ul>
{shot("/assets/pokemon-battlegrounds/images/battle-hud-800.webp", "PB Ranked real-time battle HUD illustrating move buttons 1 to 4, bench switching slots, Mega Evolve trigger and Auto/Manual toggle", "/assets/pokemon-battlegrounds/images/battle-hud-960.webp")}
</section>

{faq_html}
<p><a href="#guide">Back to top ↑</a></p>'''

    html = inner_shell(
        route,
        "Pokémon Battlegrounds Mobile, PC & Download Guide (PB Ranked)",
        "Play Pokémon Battlegrounds (PB Ranked) on Android, iPhone, iPad and PC with no APK. Get the iPhone Home Screen full-screen fix, Light graphics settings and touch controls.",
        "/assets/pokemon-battlegrounds/images/mobile-entry-800.webp",
        "platform",
        main_html,
    )
    out = ROOT / "pokemon-battlegrounds/mobile/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_html(out, html, encoding="utf-8")
    return {"route": route, "rel": "pokemon-battlegrounds/mobile/index.html", "questions": faq_qs}


def build_ranks():
    data = load_tier_data()
    route = f"{BASE}ranks/"

    rank_rows = [
        ["<strong>Beginner</strong>", "0 pts", "4: 0 · 3: 15 · 2: 35 · 1: 60", "Free (0 pts)"],
        ["<strong>Poké Ball</strong>", "90 pts", "4: 90 · 3: 120 · 2: 150 · 1: 185", "−5 pts"],
        ["<strong>Great Ball</strong>", "220 pts", "4: 220 · 3: 260 · 2: 300 · 1: 345", "−5 pts"],
        ["<strong>Ultra Ball</strong>", "390 pts", "4: 390 · 3: 440 · 2: 490 · 1: 545", "−7 pts"],
        ["<strong>Master Ball</strong>", "600 pts", "Converts to Elo 1000+ (floor stays at 1000)", "Elo (−2 to −20)"],
        ["<strong>Champion</strong>", "Top Master Ball", "Top 5% of the format's Master Ball players by Elo (minimum 3 players while at least 3 are in Master Ball)", "Elo"],
    ]

    mastery_rows = [
        ["Bronze", "5", "1", "Bronze card frame"],
        ["Silver", "15", "8", "Silver card frame"],
        ["Gold", "40", "25", "Gold card frame"],
        ["Platinum", "100", "60", "Platinum card frame"],
        ["Master", "250", "150", "Master purple frame (+ custom send-out shout with 3 Win Stars)"],
    ]

    star_trainers = [
        ["Mustard", "10 ★", "Challenge Stars (Star Road)"],
        ["N", "45 ★", "Challenge Stars (Star Road)"],
        ["Giovanni", "80 ★", "Challenge Stars (Star Road)"],
        ["Steven", "140 ★", "Challenge Stars (Star Road)"],
        ["Ghetsis", "250 ★", "Challenge Stars (Star Road)"],
        ["AZ", "500 ★", "Challenge Stars (Star Road)"],
        ["Lance", "Ultra Ball", "Seasonal Rank Tier"],
        ["Diantha", "Master Ball", "Seasonal Rank Tier"],
        ["Cynthia &amp; Leon", "Champion", "Seasonal Rank Tier"],
    ]

    gmax_rows = [[f"<strong>{escape(g['name'])}</strong>", escape(g["move"])] for g in data["gmax_fighters"]]

    status_rows = [
        ["<strong>Flinch</strong>", "Brief stagger (only if target is not mid-move)", "0.4 s"],
        ["<strong>Sleep</strong>", "Cannot move or attack", "2.5–5 s"],
        ["<strong>Freeze</strong>", "Cannot act; Ice types and statused targets are immune", "1.7 s (3 s no-refreeze immunity after)"],
        ["<strong>Paralysis</strong>", "Moves at 55% speed; 22% of moves fail (0.67 s lockup)", "Until cured"],
        ["<strong>Confusion</strong>", "1 in 3 attacks hurt the user instead", "2.5–5 s"],
        ["<strong>Burn</strong>", "Loses 1/16 max HP every 3 s; halves physical damage", "Wears off after 25% HP lost"],
        ["<strong>Poison / Toxic</strong>", "Loses 1/10 max HP every 3 s (Toxic ramps 1/16, 2/16, 3/16)", "Wears off after 50% HP lost"],
    ]

    control_rows = [
        ["Call Moves 1–4", "1, 2, 3, 4", "A, B, X, Y (Xbox) · ✕, ○, □, △ (PS) · B, A, Y, X (Switch)"],
        ["Doubles: 2nd Fighter Moves", "5, 6, 7, 8", "Remappable under Controls"],
        ["Guard (Auto &amp; Manual)", "Shift or G", "L3"],
        ["Dodge (Manual)", "Space", "RT / R2 / ZR"],
        ["Steer (Manual)", "W A S D or Arrow keys", "Left Stick or D-Pad"],
        ["Toggle Auto / Manual", "T", "View / Share / −"],
        ["Switch to Bench Fighter 1–6", "Z, X, C, V, B, N", "LB/RB cycle bench · LT/L2/ZL confirm switch"],
        ["Mega Evolve / Battle Bond", "M", "Menu / Options / +"],
        ["Deoxys: Attack / Defense / Speed Forme", "I, O, P (or M cycles)", "Remappable under Controls"],
        ["Hollen: Throw Poké Ball (wild)", "F", "Remappable under Controls"],
        ["Doubles: Switch Active Control", "Q", "R3"],
        ["Doubles / Tag: Change Target", "E", "Remappable under Controls"],
    ]

    faq_html, faq_qs = faq_block(RANKS_QA)

    main_html = f'''<header class="article-head" id="guide">
<p class="eyebrow">Pokémon Battlegrounds · Official Mechanics</p>
<h1>PB Ranked Ranks, Elo, Stars &amp; Battle Rules</h1>
<p class="byline">Megabonk.org · Updated {UPDATED_LABEL} · Verified against PB Ranked Client Rules (pbranked.com)</p>
<p class="article-deck"><strong>Every PB Ranked format runs its own monthly ladder from Beginner 4 (0 pts) to Master Ball (600 pts → Elo 1000+) and Champion.</strong> Below are the exact division thresholds, Master Ball Elo decay math, Mastery and Star unlocks, Mega/G-Max gimmick limits, status durations and full keyboard/controller binds.</p>
</header>

{table("PB Ranked rank tiers and point thresholds", ["Tier", "Starts At", "Division Thresholds", "Loss Penalty"], rank_rows)}

<nav class="pbg-action-bar" aria-label="PB Ranked quick tools">
  <a href="/pokemon-battlegrounds/team-builder/?preset=armarouge-zapdos-magearna">Validate 3v3 / 6v6 Team →</a>
  <a href="/pokemon-battlegrounds/tier-list/?mode=master_3v3&amp;sort=winrate#all-fighters">Master Ball+ Tier List ({data["roster_total"]} Fighters)</a>
  <a href="/pokemon-battlegrounds/tier-list/?filter=free-legend&amp;sort=usage#all-fighters">Filter Gimmick-Free Legends</a>
  <a href="/pokemon-battlegrounds/tier-list/?filter=mega&amp;sort=winrate#all-fighters">Filter All Mega Fighters</a>
  <a href="/pokemon-battlegrounds/tier-list/?filter=gmax#all-fighters">Filter All G-Max Fighters</a>
</nav>

<nav class="pbg-toc" aria-label="On this page"><a href="#elo">Points, Streaks &amp; Elo Decay</a><a href="#stars-mastery">Mastery &amp; Stars</a><a href="#gimmicks">Mega, G-Max &amp; Gimmick Rules</a><a href="#combat-status">Combat Math &amp; Status</a><a href="#controls-table">Full Keybinds &amp; Controller</a><a href="#faq">FAQ</a></nav>

<section class="pbg-section" id="elo">
<h2>Rank Points, Win Streaks &amp; Master Ball Elo Decay</h2>
<ul class="pbg-prose">
  <li><strong>Seasons reset monthly:</strong> Each calendar month starts every player back at Beginner 4, tracked separately per format (3v3, 6v6, Doubles, Tag Team, Pick 4, Monotype).</li>
  <li><strong>Below Master Ball (0–599 pts):</strong> Beating a human awards <strong>+10 pts</strong> plus win-streak bonuses (<strong>+3</strong> for 2nd win, <strong>+6</strong> for 3rd, <strong>+9</strong> for 4th, <strong>+12</strong> from 5th onward). Beating a bot grants <strong>+5 pts</strong> with no streak bonus. Losses never demote you below a tier floor (0, 90, 220, 390).</li>
  <li><strong>Master Ball Elo (600+ pts):</strong> Crossing 600 points converts your rating to <strong>Elo 1000</strong>. Wins add <strong>+5 to +30</strong> and losses subtract <strong>2 to 20</strong> based on the Elo gap, with no streak bonus and 0 points for bots. Your Elo never drops below 1000 during the season.</li>
  <li><strong>Elo Decay (above 1400 Elo):</strong> Checked every 3 days at <strong>09:00 UTC</strong> based on your Master Ball matches over that 3-day window: <strong>16+ games</strong> = 0 decay; <strong>1–15 games</strong> = −3 Elo per 100 above 1500; <strong>0 games</strong> = −3 Elo per 50 above 1400.</li>
  <li><strong>Matchmaking:</strong> Hidden Glicko-2 pairs fair opponents across tiers. Master Ball queues only face Master Ball (no bots), expanding to Ultra Ball (counted as Elo 1000) only after 3 minutes in queue.</li>
</ul>
<p class="pbg-prose">Looking for the strongest squads to climb through Ultra Ball and Master Ball? See our <a href="/pokemon-battlegrounds/tier-list/">3v3 &amp; 6v6 Tier List</a>.</p>
</section>

<section class="pbg-section" id="stars-mastery">
<h2>Mastery Tiers, Challenge Stars, Tickets &amp; Shiny Unlocks</h2>
<p class="pbg-prose">Every non-practice battle builds per-Pokémon <strong>Mastery</strong> (both Battles and K.O.s are required for each tier) and <strong>Win Stars</strong> (★ at 100 wins, ★★ at 500 wins, ★★★ at 1,000 wins). Daily challenges (00:00 UTC) award 1 Star and weekly challenges (Monday) award 3 Stars toward cosmetic Star Road titles: <strong>Rookie (5★)</strong>, <strong>Challenger (25★)</strong>, <strong>Ace Trainer (75★)</strong>, <strong>Veteran (150★)</strong>, <strong>Elite (300★)</strong> and <strong>Legend (600★)</strong>.</p>
<p class="pbg-prose"><strong>Tickets &amp; Shiny Pokémon:</strong> Battles award <strong>Tickets</strong> (1 Ticket = 1 roll for Shards or a Shiny). Duplicate or extra Shinies trade into <strong>Shards</strong> that buy any unowned Shiny in the <strong>Shiny Shop</strong> (including Legendaries). You can also unlock a fighter’s Shiny directly for free by reaching <strong>Master Mastery + 3 Win Stars</strong> on that Pokémon (counts in Ranked and Tournaments; Battle Tower, Practice and Friendly matches do not count).</p>
{table("PB Ranked fighter Mastery requirements", ["Mastery Tier", "Battles Required", "Knockouts Required", "Reward"], mastery_rows)}
{table("PB Ranked unlockable trainers", ["Trainer", "Requirement", "Unlock Path"], star_trainers)}
</section>

<section class="pbg-section" id="gimmicks">
<h2>Mega Evolution, Gigantamax &amp; 600-BST Gimmick Rules</h2>
<div class="pbg-callout"><strong>One Gimmick per team:</strong> Pick your Mega Evolution, Gigantamax or Greninja Battle Bond in the team builder (activate once per battle with <kbd>M</kbd> while that fighter is active). Any legendary or mythical Pokémon with <strong>600+ BST</strong> automatically occupies your team's gimmick slot—including <strong>Magearna</strong>, <strong>Marshadow</strong>, <strong>Mewtwo</strong> (newly equipped with <strong>Mega Mewtwo Y</strong>), <strong>Volcanion</strong>, <strong>Deoxys</strong> and <strong>Zeraora</strong> (Mega-capable)—meaning you cannot bring two 600+ BST legendaries or pair one with a Mega (a 600+ BST legendary with its own Mega may Mega Evolve itself). <strong>Regigigas</strong> is the sole 600+ BST legendary exempt from the gimmick slot, while all sub-600 legendaries like <strong>Zapdos (580 BST)</strong>, <strong>Silvally (570 BST)</strong> and <strong>Ogerpon (550 BST)</strong> leave the Mega slot free.</div>
<p class="pbg-prose"><strong>Special fighter mechanics &amp; new Megas:</strong> <strong>Deoxys</strong> changes forme mid-battle (<kbd>I</kbd> Attack for 6 s, <kbd>O</kbd> Defense for 8 s with <strong>80% Guard reduction</strong>, <kbd>P</kbd> Speed for 8 s with <strong>+25% walk speed</strong> and <strong>20% faster move cooldowns</strong>; 18 s cooldown per forme, 14 s for Speed). <strong>Smeargle</strong> learns moves permanently in <strong>Smeargle’s sketchbook</strong> by using Sketch in real or bot battles (stores up to 8 moves, equip up to 4 in the team builder; delete a stored move when full to learn another). The January 2027 expansion also brought the Mega roster to <strong>52 Mega-capable fighters</strong> (+11 new Megas: <strong>Mega Mewtwo Y, Banette, Chimecho, Dragalge, Drampa, Hawlucha, Kangaskhan, Sableye, Scrafty, Slowbro and Zeraora</strong>) plus 412 pre-evolution forms via the in-client <strong>⇄</strong> card switcher.</p>
<p class="pbg-prose"><strong>{len(data["gmax_fighters"])} playable fighters</strong> currently have <strong>Gigantamax</strong> forms in the active roster (3 G-Max attacks per trigger; a tenth, Centiskorch with G-Max Centiferno, is defined in client files but not yet in the active roster). A Pokémon set to Mega Evolve cannot hold an item, and you can share or copy builds across formats using the <strong>Team code</strong> copy/paste tools directly under Your team. Test gimmick conflicts live in the <a href="/pokemon-battlegrounds/team-builder/?preset=armarouge-zapdos-magearna">3v3 &amp; 6v6 Team Builder</a>, browse <a href="/pokemon-battlegrounds/tier-list/?filter=free-legend#all-fighters">all gimmick-free legendaries</a> or <a href="/pokemon-battlegrounds/tier-list/?filter=gmax#all-fighters">all Gigantamax fighters</a>, and read our <a href="/pokemon-battlegrounds/builds/magearna/">Mega Magearna</a> and <a href="/pokemon-battlegrounds/builds/zapdos/">Zapdos 580-BST</a> build guides.</p>
{shot("/assets/pokemon-battlegrounds/images/mega-evolve-800.webp", "PB Ranked real-time Mega Evolution activation aura showing the MEGA EVOLVED status indicator and bench slots during a 3v3 match", "/assets/pokemon-battlegrounds/images/mega-evolve-960.webp")}
{table("PB Ranked Gigantamax fighters and signature moves", ["Fighter", "G-Max Move"], gmax_rows)}
</section>

<section class="pbg-section" id="combat-status">
<h2>Real-Time Combat Numbers &amp; Status Durations</h2>
<ul class="pbg-prose">
  <li><strong>Match clocks &amp; sudden death:</strong> 4 minutes for 3v3, 7 minutes for 6v6, 5 minutes for 4-player Free-for-all. The final 25% of the clock triggers <strong>Sudden Death</strong>, scaling all damage up to <strong>4×</strong>; if time expires, the team with more remaining HP wins.</li>
  <li><strong>Switching &amp; pivots:</strong> Standard bench switching has a <strong>10 s cooldown</strong> and a fighter must stay on the field at least <strong>4 s</strong> (U-turn and Flip Turn open the bench immediately).</li>
  <li><strong>Guard &amp; Dodge:</strong> Guard (<kbd>Shift</kbd>/<kbd>G</kbd>) braces for <strong>0.5 s</strong>, cutting incoming hit damage by <strong>65%</strong> and knockback for the full attack (resets immediately on a Manual catch, 3 s cooldown on miss or Auto). Dodge (<kbd>Space</kbd>) dashes every <strong>1.5 s</strong> in Manual.</li>
  <li><strong>Speed &amp; Clashes:</strong> Speed increases arena movement speed and passive dodge chance (~<strong>Speed ÷ 260</strong>, roughly 50% at 130 Speed), not move cooldowns. Opposing beams clash in mid-air (higher power pushes forward) while head-on close-range lunges bounce both fighters back.</li>
  <li><strong>Limited moves:</strong> Healing moves restore <strong>30% max HP</strong> (max 2 uses per fighter per match); stat boosts (+1 = 1.5×, +2 = 2×) work twice per switch-in; Protect starts at 7 s and adds +3 s per consecutive use until switching out.</li>
</ul>
{table("PB Ranked status effects and exact durations", ["Status / Stun", "Battle Effect", "Duration / Cap"], status_rows)}
{shot("/assets/pokemon-battlegrounds/images/battle-hud-800.webp", "PB Ranked 3v3 real-time combat HUD showing the 4-minute match timer, move cooldown buttons 1 to 4, Z/X/C bench switching and WASD manual movement", "/assets/pokemon-battlegrounds/images/battle-hud-960.webp")}
{shot("/assets/pokemon-battlegrounds/images/help-modal-800.webp", "PB Ranked in-game How battles work modal detailing real-time move calling, bench switching, Manual controls, limited moves, Guard 65% damage reduction, Mega Evolve and 4-minute/7-minute time limits", "/assets/pokemon-battlegrounds/images/help-modal-1280.webp")}
</section>

<section class="pbg-section" id="controls-table">
<h2>Full Keyboard &amp; Controller Bindings</h2>
<p class="pbg-prose">Click the controller icon in the top bar of {ext(GAME, "pbranked.com")} to rebind any key or button (<kbd>Backspace</kbd> clears, <kbd>Esc</kbd> cancels). Plugging in an Xbox, PlayStation or Switch Pro controller switches prompts automatically once you press a button. Playing on a phone? Check our <a href="/pokemon-battlegrounds/mobile/#controls">Mobile Touch &amp; Bluetooth Controller setup</a>.</p>
{table("PB Ranked default keyboard and controller bindings", ["Action", "Keyboard Default", "Controller Default"], control_rows)}
{shot("/assets/pokemon-battlegrounds/images/controls-modal-800.webp", "PB Ranked Controls rebinding dialog showing default Keyboard and Controller mappings for Moves 1 to 4, Guard on Shift/G/L3, Doubles moves 5 to 8 and bench switching", "/assets/pokemon-battlegrounds/images/controls-modal-1280.webp", eager=True)}
</section>

{faq_html}
<p><a href="#guide">Back to top ↑</a></p>'''

    html = inner_shell(
        route,
        "PB Ranked Ranks, Elo, Stars & Battle Rules (Pokémon Battlegrounds)",
        "Exact PB Ranked rank point thresholds (Beginner to Champion), Master Ball Elo decay, Mastery & Star unlocks, Mega/G-Max 600-BST rules, status durations and full keybinds.",
        "/assets/pokemon-battlegrounds/images/controls-modal-1280.webp",
        "entry",
        main_html,
    )
    out = ROOT / "pokemon-battlegrounds/ranks/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_html(out, html, encoding="utf-8")
    return {"route": route, "rel": "pokemon-battlegrounds/ranks/index.html", "questions": faq_qs}


def build_all():
    return [build_tier_list(), build_mobile(), build_ranks()]
