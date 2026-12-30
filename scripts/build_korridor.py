"""Build the KORRIDOR game hub, 9 core/entity guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Gameplay data: data/korridor-data.json (Winter Patch 24 Dec 2026 + 25 Dec Hotfix)
- Shop items data: data/korridor-items.json (89 regular shop items across 6 shops)
- Achievements data: data/korridor-achievements.json (105 Steam achievements + live 25 Dec %)
- Page manifest: data/korridor-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
"""
from collections import Counter
import hashlib
from html import escape
from pathlib import Path
import json
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/korridor/"
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};'
    '</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)
TOOLS_JS_URL = "/assets/korridor/tools.js?v=20261230"
TOOLS_JS = f'<script defer src="{TOOLS_JS_URL}"></script>'

# Shop items surfaced as selectable weight offsets in the Weight Calculator (exact values read from data/korridor-items.json)
CALC_OFFSET_IDS = [
    ("glass-nail", -50),
    ("von-abegescheidenheit", -20),
    ("drums", -10),
    ("flute", -10),
    ("regula-non-bullata", -10),
    ("ivory-die", -10),
    ("bust-of-saint-louis", -5),
    ("heart-of-saint-luke", -5),
    ("ale", -5),
    ("escutcheon", 5),
]

# Real in-game icons extracted from verified KORRIDOR gameplay captures (/assets/korridor/icons/)
RUNE_ICONS = {
    "focus": "/assets/korridor/icons/rune-focus.webp",
    "holy-bullet": "/assets/korridor/icons/rune-holy-white.webp",
    "scar": "/assets/korridor/icons/rune-crimson-scar.webp",
    "damocles": "/assets/korridor/icons/icon-armor.webp",
    "echo": "/assets/korridor/icons/rune-echo.webp",
    "haste": "/assets/korridor/icons/rune-gold-tri.webp",
    "spread": "/assets/korridor/icons/rune-spread.webp",
    "goliath": "/assets/korridor/icons/icon-teeth.webp",
    "silver-bullet": "/assets/korridor/icons/gem-white.webp",
    "holy-fervor": "/assets/korridor/icons/rune-holy-white.webp",
    "holy-bash": "/assets/korridor/icons/icon-armor.webp",
    "bloodlust": "/assets/korridor/icons/gem-red.webp",
    "fire": "/assets/korridor/icons/gem-orange.webp",
    "bloodbile": "/assets/korridor/icons/gem-green.webp",
    "bloodbat": "/assets/korridor/icons/rune-crimson-scar.webp",
    "holy-cleanse": "/assets/korridor/icons/rune-holy-white.webp",
    "holy-collapse": "/assets/korridor/icons/rune-holy-white.webp",
    "aura": "/assets/korridor/icons/rune-purple-rare.webp",
    "portals": "/assets/korridor/icons/rune-portals.webp",
    "shadow": "/assets/korridor/icons/rune-shadow.webp",
    "strength": "/assets/korridor/icons/rune-gold-tri.webp",
    "pierce": "/assets/korridor/icons/rune-indigo-tri.webp",
    "radius": "/assets/korridor/icons/rune-radius.webp",
    "burst": "/assets/korridor/icons/rune-blue-tri.webp",
    "lightning": "/assets/korridor/icons/rune-cyan-tri.webp",
    "holy-laser": "/assets/korridor/icons/rune-holy-white.webp",
    "hystery": "/assets/korridor/icons/rune-crimson-scar.webp",
    "bloodshots": "/assets/korridor/icons/rune-crimson-scar.webp",
    "plague": "/assets/korridor/icons/gem-green.webp",
    "noise": "/assets/korridor/icons/rune-radius.webp",
    "revenge": "/assets/korridor/icons/rune-crimson-scar.webp",
    "avenge": "/assets/korridor/icons/rune-crimson-scar.webp",
    "passion": "/assets/korridor/icons/gem-red.webp",
    "destroyer": "/assets/korridor/icons/rune-indigo-tri.webp",
    "onde": "/assets/korridor/icons/rune-purple-rare.webp",
}

SHOP_GEM_ICON = {
    "Rome": "/assets/korridor/icons/gem-white.webp",
    "Lyon": "/assets/korridor/icons/rune-spread.webp",
    "Carcassonne": "/assets/korridor/icons/gem-orange.webp",
    "Lisbon": "/assets/korridor/icons/gem-green.webp",
    "Naples": "/assets/korridor/icons/rune-echo.webp",
    "Paris": "/assets/korridor/icons/gem-red.webp",
    "Constantinople": "/assets/korridor/icons/rune-portals.webp",
}

ITEM_CAT_ICON = {
    "Armor": "/assets/korridor/icons/icon-armor.webp",
    "Blood": "/assets/korridor/icons/rune-crimson-scar.webp",
    "Holy": "/assets/korridor/icons/rune-holy-white.webp",
    "Fire Rate": "/assets/korridor/icons/rune-gold-tri.webp",
    "Damage": "/assets/korridor/icons/gem-red.webp",
    "Health": "/assets/korridor/icons/gem-green.webp",
    "Economy": "/assets/korridor/icons/icon-gold.webp",
    "Utility": "/assets/korridor/icons/rune-radius.webp",
}

ACH_CAT_ICON = {
    "Bosses & Endings": "/assets/korridor/icons/rune-echo.webp",
    "Routes & Unlocks": "/assets/korridor/icons/rune-portals.webp",
    "Combat Challenges": "/assets/korridor/icons/rune-crimson-scar.webp",
    "Rune & Stat Feats": "/assets/korridor/icons/rune-focus.webp",
    "Shops & Economy": "/assets/korridor/icons/icon-gold.webp",
    "Bestiary & Kills": "/assets/korridor/icons/icon-teeth.webp",
    "Picture Book": "/assets/korridor/icons/rune-holy-white.webp",
}


def load_data():
    return json.loads((ROOT / "data/korridor-data.json").read_text(encoding="utf-8"))


def load_items_data():
    return json.loads((ROOT / "data/korridor-items.json").read_text(encoding="utf-8"))


def load_achievements_data():
    return json.loads((ROOT / "data/korridor-achievements.json").read_text(encoding="utf-8"))


def load_page_dates():
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    manifest = json.loads((ROOT / "data/korridor-pages.json").read_text(encoding="utf-8"))
    out = {}
    for p in manifest.get("pages", []):
        iso = p.get("updated", "")
        if len(iso) == 10 and iso[4] == "-" and iso[7] == "-":
            y, m, d = iso.split("-")
            out[p["slug"]] = f"{int(d)} {months[int(m) - 1]} {y}"
    return out


def load_contact_email():
    cfg = json.loads((ROOT / "config/site-contact.json").read_text(encoding="utf-8"))
    return cfg["email"]


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def icon_img(src, alt="", size=28):
    return f'<img class="rune-icon" src="{src}" width="{size}" height="{size}" alt="{escape(alt, quote=True)}" loading="lazy">'


def fig(src, alt, w=960, h=494, eager=False, caption=""):
    ld = "eager" if eager else "lazy"
    cap = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    return f'<figure class="shot"><img src="{src}" width="{w}" height="{h}" loading="{ld}" alt="{escape(alt, quote=True)}">{cap}</figure>'


def lf_hash8(rel_path):
    raw = (ROOT / rel_path.lstrip("/")).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def next_actions_strip(links, aria_label="Next KORRIDOR actions"):
    items = []
    for href, label, primary in links:
        cls = ' class="primary-action"' if primary else ""
        items.append(f'<a{cls} href="{escape(href, quote=True)}">{escape(label)}</a>')
    return f'<div class="next-actions-strip" aria-label="{escape(aria_label, quote=True)}">{"".join(items)}</div>'


def faq_block(items):
    cards = "".join(
        f'<div class="faq-item"><h3>{escape(q)}</h3><p>{a}</p></div>'
        for q, a in items
    )
    return f'<section id="faq"><h2>Frequently Asked Questions</h2><div class="faq-list">{cards}</div></section>'


def shell(route, title, desc, main_html, og_image, fmt="other", home=False, trust=False, error=False, tools=False):
    og_type = "website" if home else "article"
    cls = "korridor-theme guide-layout " + ("korridor-hub" if home else "korridor-guide")
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if (fmt and not trust and not error) else ""
    robots = '<meta name="robots" content="noindex,follow">' if error else ""
    ads = "" if (trust or error) else AD
    theme_v = lf_hash8("/assets/korridor/theme.css")
    hub_v = lf_hash8("/assets/korridor/hub.css")
    extra_css = f'<link rel="stylesheet" href="/assets/korridor/hub.css?v={hub_v}">' if home else ""
    extra_js = TOOLS_JS if tools else ""
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'{robots}'
        f'<meta property="og:type" content="{og_type}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org{og_image}">'
        f'<link rel="icon" href="/assets/korridor/favicon.ico">'
        f'<link rel="icon" type="image/svg+xml" href="/assets/korridor/favicon.svg">'
        f'<link rel="apple-touch-icon" href="/assets/korridor/apple-touch-icon.png">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/korridor/theme.css?v={theme_v}">{extra_css}'
        f'{ads}{extra_js}</head>'
        f'<body class="{cls}"{fmt_attr}>'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="{BASE}">'
        f'<img src="/assets/korridor/logo.svg" width="38" height="38" alt="">'
        f'<span><span class="brand-title">KORRIDOR</span><small>Builds, Runes &amp; Catacombs</small></span></a>'
        f'<nav class="desktop-nav" aria-label="KORRIDOR guides"></nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="KORRIDOR guides"></nav></details>'
        f'</div></header>'
        f'{main_html}'
        f'<footer class="site-footer"></footer></body></html>'
    )


def build_home(data, items_data, ach_data, page_dates):
    g = data["game"]
    home_updated = page_dates.get("", g["updated_display"])
    n_runes = len(data["runes"])
    n_items = len(items_data["items"])
    n_achs = len(ach_data["achievements"])
    n_bosses = len(data["bosses"])
    n_rooms = len(data["catacomb_rooms"])
    n_builds = len(data["builds"])
    s_runes = [r for r in data["runes"] if r["tier"] == "S"]

    cards = [
        ("/korridor/builds/", "/assets/korridor/icons/rune-spread.webp", "Best Builds & Weight", f"{n_builds} current setups, Weight & Bullet Noise math, Avenge vs Revenge, and interactive Weight calculator."),
        ("/korridor/runes-tier-list/", "/assets/korridor/icons/rune-focus.webp", f"All {n_runes} Runes & Tier List", f"S/A/B rankings and filterable {n_runes}-rune database calibrated to the Winter Patch + 25 Dec Hotfix."),
        ("/korridor/items/", "/assets/korridor/icons/icon-gold.webp", f"All {n_items} Shop Items, Nails & Busts", "Filter all 89 relics, Nails, Busts, Scales, Eyes, and Sketches across 6 shops with 24 Dec reworks."),
        ("/korridor/catacombs-map/", "/assets/korridor/icons/icon-dice.webp", "Catacombs Map & Keys", f"6-step key chain (Paris Key, Fireball, Ladder, Pipe), {n_rooms} rooms, 4 reroll bowls, and Start vs Descent vs Sleep."),
        ("/korridor/bosses-scrolls-ending/", "/assets/korridor/icons/rune-echo.webp", f"{n_bosses} Bosses & 5 Scrolls", "Sleep Mode historical 5-scroll route, Forgive vs Slay rules, Naples bookshelf ending, and Sloth Endless."),
        ("/korridor/achievements/", "/assets/korridor/icons/rune-holy-white.webp", f"All {n_achs} Achievements & Bestiary", "Live 25 Dec Steam global rates, both hidden route unlocks, challenge setups, and 25 Dec Marseille fix."),
        ("/korridor/runes-tier-list/#unique-gems", "/assets/korridor/icons/gem-orange.webp", f"All {n_runes} Unique Gems & 7 Shops", "Every rune gem across all 7 catacomb shops with updated 2,500g Shadow and Aura prices."),
        ("/korridor/#platforms-roadmap", "/assets/korridor/icons/icon-teeth.webp", "Platforms, Controls & 2027 Roadmap", "Steam PC, Steam Deck Playable status, Jan 2027 ports announcement, controls, and OST release."),
    ]
    lead_href, lead_ic, lead_t, lead_p = cards[0]
    rest_cards_html = "".join(
        f'<a class="kr-ledger-row" href="{href}">'
        f'<span class="kr-ledger-num">{idx:02d}</span>'
        f'<span class="kr-gem-slot"><img src="{ic}" width="40" height="40" alt="" loading="eager"></span>'
        f'<div class="kr-ledger-body"><h3>{escape(t)}</h3><p>{escape(p)}</p></div>'
        f'<span class="kr-ledger-go" aria-hidden="true">→</span></a>'
        for idx, (href, ic, t, p) in enumerate(cards[1:], start=2)
    )

    s_chips = "".join(
        f'<a class="kr-altar-chip" href="/korridor/runes-tier-list/#rune-{r["id"]}">'
        f'<span class="kr-gem-slot kr-gem-slot-sm">{icon_img(RUNE_ICONS[r["id"]], "", 26)}</span>'
        f'<span><strong>{escape(r["name"])}</strong><small>S-Tier</small></span></a>'
        for r in s_runes
    )

    control_rows = "".join(
        f'<tr><td><strong>{escape(c["action"])}</strong></td><td>{escape(c["kbm"])}</td><td>{escape(c["controller"])}</td><td>{escape(c["notes"])}</td></tr>'
        for c in data["controls"]
    )

    roadmap_rows = "".join(
        f'<tr><td><strong>{escape(x["window"])}</strong></td><td>{escape(x["update"])}</td><td>{escape(x["details"])}</td></tr>'
        for x in data["roadmap_2027"]
    )

    faqs = [
        ("What does Weight do in KORRIDOR?", "Weight slows both your movement speed and your fire rate. Heavy runes such as Destroyer (+180 card weight), Pierce (+80), and Burst (+80) require Haste or shop speed items to avoid bogging down your dodge speed in Cluny and Sorbonne. Duplicate copies of a positive-weight item apply 50% weight, and since the 24 Dec Winter Patch, negative weight adds to fire-rate bonuses instead of multiplying them."),
        ("What is Bullet Noise in KORRIDOR?", "Bullet Noise increases random shot spread across the corridor. The Noise rune adds +2 bullet noise and +80% fire rate for wave clearing, while Focus (-1 noise) and the Radius Gem (-1 noise) tighten shots back onto bosses."),
        ("How do you get the Ladder in KORRIDOR?", "Beat Marseille to grab the Paris Key in Naples, open Paris from Clermont to take the Fireball on the left hanging ring, use the Fireball on Lyon's left floor hatch to enter Avignon, and pick up the Ladder in the lower right beside the hanging skulls."),
        ("Should you Forgive or Slay bosses for the secret ending?", "Start from Malta's bed (Sleep Mode), follow the 5-boss historical route (Cluny → Inab → Toulouse → Anagni → Marseille), choose Forgive on all 5 bosses, click each dropped Scroll to pick it up manually, and place all 5 on the bookshelf behind the Naples merchant before entering The Sorbonne."),
        ("Is KORRIDOR on Mobile, Switch, PS5, or Xbox?", "No. As of 25 December 2026, KORRIDOR is Windows PC only on Steam ($7.99, with a free Demo) and rated Playable on Steam Deck. TinyToad plans to announce platform ports in January 2027."),
        ("How many permanent rerolls and Grunt Teeth can you keep?", "You can unlock 4 permanent starting reroll dice bowls across Rome, Clermont, Avignon, and Antioch (the 4th bowl was added 29 Nov) and carry up to 30 Grunt Teeth (+300 bonus starting max HP) between runs."),
        ("Does KORRIDOR have mods, Steam Workshop, or cheat codes?", "No. As of 25 December 2026, KORRIDOR has no official mod tools, Steam Workshop support, or built-in cheat menu on Steam. Third-party trainers and Cheat Engine tables exist unofficially, but modifying runs risks corrupting Steam Cloud saves or failing the stricter Leaderboard score checks introduced in the 16 Dec Pre-Winter Patch."),
        ("Where can you listen to the KORRIDOR soundtrack (OST)?", "The 45-minute electro-metal OST was remastered in the 24 Dec Winter Patch with a new Endless+1 track and faster Endless+2+ Sorbonne track (and Endless music timing beyond Level 8 fixed on 25 Dec). The official Steam soundtrack album is pending store approval, and TinyToad plans YouTube and Spotify streaming starting January 2027."),
        ("Does KORRIDOR use AI-generated art or music?", "No. According to KORRIDOR's official Steam store page, the game uses 100% human-made art and audio with no generative AI."),
    ]

    main = f'''<section class="hero-band">
  <div class="wrap hero-grid">
    <div>
      <p class="hero-kicker"><span class="kr-kicker-tag">STEAM ROGUELIKE FPS</span><span>{escape(g["current_patch"])} · Updated {escape(home_updated)}</span></p>
      <h1>KORRIDOR Guide &amp; Wiki</h1>
      <p class="hero-sub">Jump straight to Winter Patch + 25 Dec Hotfix builds, all {n_runes} runes, {n_items} shop items, the catacombs key chain, 5-scroll ending, and all {n_achs} achievements.</p>
      <div class="status-strip">
        <span class="status-pill">Windows PC · {escape(g["price_usd"])}</span>
        <span class="status-pill">Steam Deck: {escape(g["steam_deck"])}</span>
        <span class="status-pill">{n_runes} Runes · {n_items} Shop Items · {n_achs} Achievements</span>
      </div>
      <div class="hero-actions">
        <a class="btn" href="/korridor/builds/">Best Builds &amp; Calculator</a>
        <a class="btn btn-outline" href="/korridor/items/">All {n_items} Shop Items</a>
        <a class="btn btn-outline" href="/korridor/achievements/">All {n_achs} Achievements</a>
      </div>
    </div>
    <div class="hero-media">
      <div class="kr-gate-bar"><span>CATACOMB GATE // WEIGHT &amp; NOISE META</span><span>CAP: {escape(g["fire_rate_cap"])}</span></div>
      <img src="/assets/korridor/promo/hero-gate-800.webp" srcset="/assets/korridor/promo/hero-gate-800.webp 800w, /assets/korridor/promo/hero-gate-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 24px), 480px" width="1280" height="720" loading="eager" alt="KORRIDOR corridor gate choice between blue Spread and gold Radius runes while fighting red imps">
    </div>
  </div>
</section>
<div class="kr-altar-wrap">
  <div class="wrap">
    <div class="kr-altar-bar" aria-label="S-Tier Core Runes">
      <div class="kr-altar-head">
        <strong>S-Tier Rune Altar ({len(s_runes)})</strong>
        <a href="/korridor/runes-tier-list/">All {n_runes} runes →</a>
      </div>
      <div class="kr-altar-rail">{s_chips}</div>
    </div>
  </div>
</div>
<main class="wrap" id="main">
  <section class="hub-section hub-cards" id="start" data-hub-entries aria-label="Core KORRIDOR guides">
    <div class="kr-dossier-spread">
      <a class="kr-lead-card" href="{lead_href}">
        <div class="kr-lead-shot">
          <img src="/assets/korridor/frames/sorbonne-fire-burst.webp" width="960" height="494" loading="eager" alt="KORRIDOR Sorbonne corridor fire burst build clearing enemy waves">
          <span class="kr-lead-badge">01 · INTERACTIVE CALCULATOR</span>
        </div>
        <div class="kr-lead-body">
          <div class="kr-lead-title">
            <span class="kr-gem-slot"><img src="{lead_ic}" width="36" height="36" alt="" loading="eager"></span>
            <h3>{escape(lead_t)}</h3>
          </div>
          <p>{escape(lead_p)}</p>
          <span class="task-go">Launch Weight Calculator &amp; Builds →</span>
        </div>
      </a>
      <div class="kr-ledger-list">{rest_cards_html}</div>
    </div>
  </section>

  <section class="hub-section" id="deep-dives">
    <h2>Deep-Dive Build &amp; Final Boss Guides</h2>
    <p>Jump straight into full stage-by-stage setups calibrated to the 24 Dec Winter Patch + 25 Dec Hotfix, each linked directly to our shareable Weight calculator and shop filters:</p>
    <div class="entity-spotlight-grid">
      <article class="entity-card">
        <a class="entity-card-shot" href="/korridor/damocles-build/">
          <img src="/assets/korridor/frames/goliath-plague-build.webp" width="960" height="494" loading="lazy" alt="KORRIDOR Goliath and Damocles armor tank build clearing corridor waves">
          <span class="entity-card-tag">Build Deep Dive</span>
        </a>
        <div class="entity-card-body">
          <h3><a href="/korridor/damocles-build/">Damocles Armor Tank Build</a></h3>
          <p>24 Dec Damocles (+20 armor, +40% mult), flat armor subtraction math, Inab detour, Iron Nail + Venecian Scales, and the 6,000-damage <em>Damoclès</em> feat.</p>
          <div class="entity-card-links">
            <a href="/korridor/damocles-build/">Full guide →</a>
            <a href="/korridor/builds/?preset=damocles-armor-tank#weight-calc-sec">Load calculator preset</a>
          </div>
        </div>
      </article>
      <article class="entity-card">
        <a class="entity-card-shot" href="/korridor/echo-focus-build/">
          <img src="/assets/korridor/frames/sorbonne-fire-burst.webp" width="960" height="494" loading="lazy" alt="KORRIDOR Echo and Focus boss shredder firing high-multiplier Sorbonne barrages">
          <span class="entity-card-tag">Build Deep Dive</span>
        </a>
        <div class="entity-card-body">
          <h3><a href="/korridor/echo-focus-build/">Echo + Focus + Scar Boss Build</a></h3>
          <p>Sorbonne altar unlock order, Echo delay (0.875s → 0.4375s boss → 0.21875s Gem), Scar 5× proc engine, 4-pair spread sweet spot, and Silver Bullet variant.</p>
          <div class="entity-card-links">
            <a href="/korridor/echo-focus-build/">Full guide →</a>
            <a href="/korridor/builds/?preset=focus-echo-boss#weight-calc-sec">Load calculator preset</a>
          </div>
        </div>
      </article>
      <article class="entity-card">
        <a class="entity-card-shot" href="/korridor/sloth-sorbonne-boss/">
          <img src="/assets/korridor/frames/sorbonne-sloth-endless.webp" width="960" height="494" loading="lazy" alt="KORRIDOR final boss Sloth inside The Sorbonne during Endless barrage">
          <span class="entity-card-tag">Final Boss Deep Dive</span>
        </a>
        <div class="entity-card-body">
          <h3><a href="/korridor/sloth-sorbonne-boss/">Sloth Final Boss &amp; The Sorbonne</a></h3>
          <p>5-stage Sorbonne trigger &amp; scroll-wipe prevention, pendulum phase, Memory Trolls &amp; Sorcerers, 24 Dec Sloth Endless HP nerf, and Bust counters.</p>
          <div class="entity-card-links">
            <a href="/korridor/sloth-sorbonne-boss/">Full guide →</a>
            <a href="/korridor/items/?shop=Lisbon&amp;q=Bust#items-filter-box">Lisbon anti-Sloth Busts</a>
          </div>
        </div>
      </article>
    </div>
  </section>

  <section class="hub-section" id="meta-preview">
    <h2>Current Meta Snapshot (Winter Patch + 25 Dec Hotfix)</h2>
    <div class="preview-grid">
      <div class="preview-card">
        <strong>24–25 Dec Rune Buffs, Busts &amp; Hotfix</strong>
        <p><strong>Bloodlust</strong> (240% fire rate), <strong>Bloodbile</strong> (20% slow), <strong>Bloodshots</strong> (15 weight), <strong>Goliath</strong> (700 HP/stage), and <strong>Damocles</strong> (20 armor, +40% armor multiplier) were adjusted. <strong>Bust of Saint Francis</strong> blocks Boss Strikes, Arrows, and Lances; <strong>Bust of Saint Elizabeth</strong> blocks Magic, Fire, and Plague plus regen. The 25 Dec hotfix finalized the Marseille Wheelbarrow Fleas book feat and Endless music timing beyond Level 8.</p>
      </div>
      <div class="preview-card">
        <strong>Additive Negative Weight &amp; Sloth Endless</strong>
        <p><strong>Negative weight</strong> now stacks additively with Haste/Radius instead of multiplying fire rate (tempering early Glass Nail scaling), <strong>Sloth's Endless HP</strong> was nerfed to compensate, and bullet size is capped smaller. See <a href="/korridor/items/">all {n_items} shop items</a> and <a href="/korridor/achievements/">all {n_achs} achievements</a>.</p>
      </div>
    </div>
  </section>

  <section class="hub-section" id="controls-basics">
    <h2>Controls, Currencies &amp; First-Run Quick Start</h2>
    <p>Every 15 seconds you pass a rune gate; between combat stages you navigate 12 catacomb rooms to spend <strong>Gold</strong> (dropped by enemies, bosses at 300g, and sold Common Gems at 100g) or <strong>Seals</strong> (dropped by Lead Imps; each Seal adds +10 max HP and opens Carcassonne sketches/shops). <strong>Epiphanies</strong> accelerate tick rates (Fire, Plague, Echo, Bloodbile) and boost regeneration during high-intensity waves. Hold all 30 <strong>Grunt Teeth</strong> (+300 starting HP) until you urgently need shop gold.</p>
    <div class="table-wrap" tabindex="0" role="region" aria-label="KORRIDOR controls reference">
      <table>
        <thead><tr><th>Action</th><th>Keyboard &amp; Mouse</th><th>Controller / Steam Deck</th><th>Combat Tip</th></tr></thead>
        <tbody>{control_rows}</tbody>
      </table>
    </div>
  </section>

  <section class="hub-section" id="updates">
    <h2>Latest Updates &amp; Guide Highlights</h2>
    <ul class="updates-list">
      <li><span class="u-date">30 Dec 2026</span><br><strong>Deep-Dive Entity Guides &amp; Shareable Tools:</strong> Published full <a href="/korridor/damocles-build/">Damocles Armor Tank</a>, <a href="/korridor/echo-focus-build/">Echo + Focus + Scar Boss Shredder</a>, and <a href="/korridor/sloth-sorbonne-boss/">Sloth Final Boss &amp; Sorbonne</a> guides, plus URL-shareable calculator presets (with negative-weight shop offsets) and cross-page <code>?param=</code> filter links.</li>
      <li><span class="u-date">25 Dec 2026</span><br><strong>Hotfix + New Databases:</strong> Synced the 25 Dec Hotfix (Marseille Wheelbarrow Fleas feat finally fixed; Endless music timing fixed past Level 8), published <a href="/korridor/items/">All {n_items} Shop Items</a> and <a href="/korridor/achievements/">All {n_achs} Achievements</a>, and updated the <a href="/korridor/bosses-scrolls-ending/#secret-ending">Sleep Mode 5-scroll route</a>.</li>
      <li><span class="u-date">24 Dec 2026</span><br><strong>Winter Patch:</strong> Remastered OST (Endless+1 &amp; faster Endless+2+ Sorbonne tracks), 5 rune buffs, additive negative-weight fire rate, Sloth Endless HP nerf, Bust of Saint Francis/Elizabeth reworks, smaller bullet-size cap, and achievement fixes. See <a href="/korridor/runes-tier-list/#dec11-changes">Patch notes</a> and <a href="/korridor/builds/#weight-noise">Weight rules</a>.</li>
      <li><span class="u-date">16 Dec 2026</span><br><strong>Pre-Winter Patch:</strong> Fixed Destroyer Gem reducing bullets to nothing on fire, Marseille drawing, Bestiary/Explorer/Boss Kills achievements, 300g Boss drops tip, and Leaderboard score checking.</li>
    </ul>
  </section>

  <section class="hub-section" id="platforms-roadmap">
    <h2>Platforms, Steam Deck &amp; 2027 Official Roadmap</h2>
    <div class="table-wrap" tabindex="0" role="region" aria-label="KORRIDOR platform availability">
      <table>
        <thead><tr><th>Platform</th><th>Status ({escape(home_updated)})</th><th>Price / Access</th><th>Key Notes</th></tr></thead>
        <tbody>
          <tr><td><strong>Windows PC (Steam)</strong></td><td>Released (18 Nov 2026)</td><td>{escape(g["price_usd"])} + Free Demo</td><td>Windows 10 21H1, 500 MB RAM, 700 MB disk. Full controller support, Steam Cloud &amp; {n_achs} achievements.</td></tr>
          <tr><td><strong>Steam Deck</strong></td><td>Playable</td><td>Via Steam</td><td>Steam Deck Playable: small UI text and manual gamepad toggle on first boot; the 11 Dec patch fixed Sorbonne crashes.</td></tr>
          <tr><td><strong>PS5 / Xbox / Switch</strong></td><td>Not released yet</td><td>TBD</td><td>TinyToad scheduled a platform ports announcement for <strong>January 2027</strong>.</td></tr>
          <tr><td><strong>Android / iOS Mobile</strong></td><td>No mobile version</td><td>N/A</td><td>Inspired by vertical mobile gate ads, but built exclusively as a PC game so far.</td></tr>
        </tbody>
      </table>
    </div>
    <h3>Official 2026–2027 Update Roadmap (Announced 9 Dec 2026)</h3>
    <div class="table-wrap" tabindex="0" role="region" aria-label="KORRIDOR official roadmap">
      <table>
        <thead><tr><th>Window</th><th>Planned Update</th><th>Confirmed Contents</th></tr></thead>
        <tbody>{roadmap_rows}</tbody>
      </table>
    </div>
    <p>Join developer updates on the {ext(g["discord_url"], "official KORRIDOR Discord")} or check patch notes and the free Demo on {ext(g["steam_url"], "Steam")}.</p>
  </section>

  {faq_block(faqs)}
</main>'''

    html = shell(
        BASE,
        "KORRIDOR Guide & Wiki: Builds, Runes, Map & Scrolls",
        "KORRIDOR guide calibrated to the 24 Dec Winter Patch: best builds, Weight & Bullet Noise calculator, all 35 runes and gems, catacombs key map, and 5-scroll ending.",
        main,
        "/assets/korridor/promo/hero-gate-1280.webp",
        fmt="hub",
        home=True,
    )
    return html, [q for q, _ in faqs]


def build_builds(data, items_data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("builds", g["updated_display"])
    runes_by_name = {r["name"]: r for r in data["runes"]}
    items_by_id = {it["id"]: it for it in items_data["items"]}
    weighted_runes = [r for r in data["runes"] if r["weight"] is not None]

    build_deep_links = {
        "focus-echo-boss": ("/korridor/echo-focus-build/", "Full Echo + Focus Guide →"),
        "scar-silver-rapid": ("/korridor/echo-focus-build/#variants", "Compare Rapid Variants →"),
        "damocles-armor-tank": ("/korridor/damocles-build/", "Full Damocles Tank Guide →"),
        "holy-bullet-opener": ("/korridor/sloth-sorbonne-boss/", "Sloth Boss Counter Guide →"),
    }

    def calc_build_weight(build_obj):
        core_runes = build_obj["core_runes"]
        known = [(rn, runes_by_name[rn]["weight"]) for rn in core_runes if runes_by_name[rn]["weight"] is not None]
        unlisted = [rn for rn in core_runes if runes_by_name[rn]["weight"] is None]
        core_total = sum(w for _, w in known)
        gem_weights = build_obj.get("gem_weights") or {}
        gem_total = sum(int(v) for v in gem_weights.values())
        full_total = core_total + gem_total
        if not known and gem_total == 0:
            badge = f"No published weight ({len(unlisted)} unlisted)"
        elif gem_total > 0:
            gem_names = " + ".join(gem_weights.keys())
            extra = f" ({len(unlisted)} unlisted)" if unlisted else ""
            badge = f"Core: {core_total} · With {gem_names}: {full_total}{extra}"
        elif unlisted:
            badge = f"{core_total} published weight ({len(unlisted)} unlisted)"
        else:
            badge = f"{core_total} published weight"
        return core_total, full_total, known, unlisted, badge

    loadout_cards = []
    first_total, _, first_known, first_unlisted, _ = calc_build_weight(data["builds"][0])
    first_breakdown = ", ".join(f"{rn} +{w}" for rn, w in first_known)
    for b in data["builds"]:
        b_core, b_full, _, _, b_badge = calc_build_weight(b)
        rune_chips = "".join(
            f'<span class="icon-badge">{icon_img(RUNE_ICONS[runes_by_name[rn]["id"]], "", 26)}<span>{escape(rn)}</span></span>'
            for rn in b["core_runes"]
        )
        gem_list = " · ".join(escape(x) for x in b["key_gems"])
        deep_href, deep_lbl = build_deep_links.get(b["id"], ("/korridor/runes-tier-list/", "Inspect Runes →"))
        preset_href = f'/korridor/builds/?preset={b["id"]}#weight-calc-sec'
        loadout_cards.append(
            f'<div class="loadout" id="build-{b["id"]}" data-published-weight="{b_core}" data-published-weight-with-gems="{b_full}">'
            f'<div class="loadout-head"><h3>{escape(b["name"])}</h3><span class="pill">{escape(b_badge)}</span></div>'
            f'<p><strong>Goal:</strong> {escape(b["goal"])}</p>'
            f'<div class="slot-row">{rune_chips}</div>'
            f'<p>{escape(b["summary"])}</p>'
            f'<p><strong>Key Gems:</strong> {gem_list}</p>'
            f'<div class="loadout-actions">'
            f'<a class="action-primary" href="{preset_href}" data-load-preset="{b["id"]}">Load in Weight Calculator</a>'
            f'<a href="{deep_href}">{escape(deep_lbl)}</a>'
            f'</div></div>'
        )

    calc_boxes = "".join(
        f'<label class="calc-item"><input type="checkbox" data-kind="rune" data-id="{escape(r["id"], quote=True)}" data-weight="{r["weight"]}" data-name="{escape(r["name"], quote=True)}">'
        f'{icon_img(RUNE_ICONS[r["id"]], "", 24)}<span>{escape(r["name"])} (+{r["weight"]})</span></label>'
        for r in weighted_runes
    )
    calc_boxes += (
        '<label class="calc-item"><input type="checkbox" data-kind="rune" data-id="silver-gem" data-weight="20" data-name="Silver Gem">'
        f'{icon_img("/assets/korridor/icons/gem-white.webp", "", 24)}<span>Silver Gem (+20)</span></label>'
    )

    offset_boxes_list = []
    for oid, expected_w in CALC_OFFSET_IDS:
        it = items_by_id[oid]
        sign = "+" if expected_w > 0 else ""
        if f"{sign}{expected_w} weight" not in it["effect"].lower():
            raise RuntimeError(f"Weight drift in korridor-items.json for {oid}: {it['effect']}")
        ic = ITEM_CAT_ICON.get(it["category"], "/assets/korridor/icons/icon-gold.webp")
        offset_boxes_list.append(
            f'<label class="calc-item"><input type="checkbox" data-kind="offset" data-id="{escape(oid, quote=True)}" data-weight="{expected_w}" data-name="{escape(it["name"], quote=True)}">'
            f'{icon_img(ic, "", 24)}<span>{escape(it["name"])} ({sign}{expected_w})</span></label>'
        )
    offset_boxes = "".join(offset_boxes_list)

    builds_strip = next_actions_strip([
        ("/korridor/builds/?preset=focus-echo-boss#weight-calc-sec", "Open Echo+Focus Calculator", True),
        ("/korridor/damocles-build/", "Damocles Armor Tank Guide", False),
        ("/korridor/echo-focus-build/", "Echo + Focus + Scar Guide", False),
        ("/korridor/sloth-sorbonne-boss/", "Sloth Final Boss Guide", False),
        ("/korridor/items/?q=weight#items-filter-box", "Filter Negative-Weight Gear", False),
    ], "Next build actions")

    detail_sections = []
    for b in data["builds"]:
        steps = "".join(f"<li>{escape(s)}</li>" for s in b["order"])
        errs = "".join(f"<li>{escape(m)}</li>" for m in b["mistakes"])
        detail_sections.append(
            f'<h3>{escape(b["name"])} — Route Order</h3><ol>{steps}</ol>'
            f'<p><strong>Common mistakes:</strong></p><ul>{errs}</ul>'
        )

    faqs = [
        ("What does Weight do in KORRIDOR?", "Weight reduces both your character movement speed and weapon fire rate. Keep total published rune weight under 60 during early runs unless you already have Haste or negative-weight shop items. Repeat copies of the same positive-weight item apply 50% weight, and since the 24 Dec Winter Patch, negative weight adds to Haste/Radius fire-rate bonuses instead of multiplying them."),
        ("How do you counter Bullet Noise?", "Pair Noise (+2 bullet noise) with Focus (-1 noise, -10% spread) or the Radius Gem (-1 noise from Constantinople). High-fire-rate spread increases are capped to prevent runs from becoming uncontrollable."),
        ("Should you pick Avenge or Revenge in KORRIDOR?", "Pick Revenge (+30% regen, range 8, hits all nearby enemies) for wave clearing when running raw HP/regen, or Avenge (+40% regen, range 16, focuses a tough enemy) for boss reflection. Avoid both in heavy Armor builds—damage completely absorbed by Armor does not trigger either rune."),
        ("Does Laser + Portals still give double fire rate?", "No. The 11 December Week +3 Patch explicitly removed the 2× fire-rate bonus on Laser + Portals, and 1–2 stacks of Holy Laser slow firing speed during Holy Fervor (3× slower at 1 stack, 1.5× slower at 2 stacks)."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR BUILDS &amp; MECHANICS</p>
    <h1>Best KORRIDOR Builds, Weight &amp; Bullet Noise Guide</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g.get("balance_patch", g["current_patch"]))}</p>
    <div class="answer">
      <p><strong>Best all-round setup (Winter Patch + 25 Dec Hotfix): Focus + Spread + Scar + Echo</strong> with Echo Gem, Spread Gem, and Scar Gem. Its published rune weight subtotal is <strong>{first_total}</strong> ({escape(first_breakdown)}; {len(first_unlisted)} runes have no published weight card), keeping known movement and fire-rate drag low. Pick one of the {len(data["builds"])} ready loadouts below, load a preset into the shareable calculator, or open a deep-dive build guide.</p>
      {builds_strip}
    </div>
  </header>

  <div class="loadout-grid">{loadout_cards[0]}</div>

  <article class="prose">
    <section id="more-builds">
      <h2>More Patch-Current Loadouts (Winter Patch)</h2>
      <nav class="toc" aria-label="On this page">
        <strong>On this page</strong>
        <a href="#more-builds">More Loadouts</a>
        <a href="#weight-calc-sec">Weight Calculator</a>
        <a href="#weight-noise">Weight &amp; Bullet Noise</a>
        <a href="#advanced-math">Hidden Math &amp; Avenge vs Revenge</a>
        <a href="#build-routes">Stage-by-Stage Orders</a>
        <a href="#alternatives">Substitutions</a>
        <a href="#faq">FAQ</a>
      </nav>
      <div class="loadout-grid">{"".join(loadout_cards[1:])}</div>
    </section>

    <section id="weight-calc-sec">
      <h2>Interactive Rune Weight &amp; Shop Offset Calculator</h2>
      <p>Load one of the 5 build presets or tick weighted runes and negative-weight shop items to calculate your <strong>net published Weight</strong> before grabbing heavy gates like Pierce (+80), Burst (+80), or Destroyer (+180 card / 160 code). Runes without a published weight card are excluded from this subtotal—do not assume unlisted runes have zero hidden weight. Duplicate copies of the same positive-weight item apply <strong>half weight (0.5×)</strong> after the first copy, while negative weight applies in full and stacks additively with fire-rate buffs since the 24 Dec Winter Patch.</p>
      <div class="tool-box" id="weight-calc">
        <div class="preset-bar" role="group" aria-label="Load build presets">
          <span class="preset-label">Presets:</span>
          <button type="button" class="preset-btn" data-preset="focus-echo-boss" aria-pressed="false">Focus + Echo</button>
          <button type="button" class="preset-btn" data-preset="scar-silver-rapid" aria-pressed="false">Silver + Scar</button>
          <button type="button" class="preset-btn" data-preset="damocles-armor-tank" aria-pressed="false">Damocles Tank</button>
          <button type="button" class="preset-btn" data-preset="holy-bullet-opener" aria-pressed="false">Holy Burst</button>
          <button type="button" class="preset-btn" data-preset="heavy-pierce-destroyer" aria-pressed="false">Heavy Destroyer Offset</button>
        </div>
        <p class="preset-note" id="wc-preset-note" hidden></p>
        <p class="calc-group-title">Weighted Runes &amp; Silver Gem (+Weight)</p>
        <div class="calc-grid">{calc_boxes}</div>
        <p class="calc-group-title">Shop Gear Weight Offsets (−Weight / Escutcheon +5)</p>
        <div class="calc-grid">{offset_boxes}</div>
        <div class="calc-tray" role="status" aria-live="polite">
          <div>Net Published Weight: <strong id="wc-total">0</strong> (<span id="wc-breakdown">Runes/Gems: +0 · Shop Gear: 0</span>) · <span id="wc-status">No weighted items selected — unlisted runes are excluded from this subtotal</span><br><small>Selected: <span id="wc-picked">None selected</span></small></div>
          <div class="calc-tray-actions">
            <button type="button" class="btn" id="wc-share">Copy Share Link</button>
            <button type="button" class="btn btn-secondary" id="wc-clear">Clear</button>
            <span class="share-status" id="wc-share-status" aria-live="polite"></span>
          </div>
        </div>
        <noscript><p>Enable JavaScript to sum selections interactively, or add the published weights from the table below.</p></noscript>
      </div>
    </section>

    <section id="weight-noise">
      <h2>Weight &amp; Bullet Noise Mechanics Explained</h2>
      {fig("/assets/korridor/frames/goliath-plague-build.webp", "KORRIDOR gameplay showing a giant Goliath armor build firing flaming plague barrages with 30 max Grunt Teeth and 275 armor", 960, 494, eager=False)}
      <p>Two core stats decide whether a high-DPS build actually survives Cluny, Marseille, and The Sorbonne:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Weight and Bullet Noise stat rules">
        <table>
          <thead><tr><th>Stat</th><th>Exact Effect</th><th>Biggest Sources</th><th>How to Counter / Control</th></tr></thead>
          <tbody>
            <tr><td><strong>Weight</strong></td><td>Slows movement speed and weapon fire rate. Repeat copies of the same positive-weight item add <strong>0.5× weight</strong>; negative weight applies in full. Since 24 Dec, <strong>negative weight</strong> adds to Haste/Radius fire-rate bonuses instead of multiplying them (curbing Glass Nail spikes).</td><td>Destroyer (+180 card / +160 code), Pierce (+80), Burst (+80), Silver Bullet (+40), Aura (+33), Spread (+25), Strength (+20), Lightning (+20), Silver Gem (+20), Bloodshots (+15 since 24 Dec), Scar (+5).</td><td>Buy negative-weight shop gear (<a href="/korridor/items/">Von abegescheidenheit, Glass Nail, Drums, Flute</a>) or <strong>Bust of Saint Antonio</strong> (removes movement slowdown, though Weight still slows reload).</td></tr>
            <tr><td><strong>Bullet Noise</strong></td><td>Adds random pitch and yaw deviation to every fired bullet, widening wave coverage at the cost of boss accuracy.</td><td>Noise rune (+2 bullet noise, +80% fire rate); extreme fire rates also raise spread up to a hard cap.</td><td>Take <strong>Focus</strong> (-1 noise, -10% spread), buy <strong>Radius Gem</strong> (-1 noise in Constantinople), or buy <strong>Spread Gem</strong> (-25% side-cannon spread in Lyon).</td></tr>
            <tr><td><strong>Fire Rate &amp; Bullet Caps</strong></td><td>Fire rate is hard-capped at <strong>10,000 bullets/sec</strong> with automatic bullet packing (above 400/s shots pack into higher-damage consolidated rounds); 24 Dec capped <strong>bullet size</strong> smaller.</td><td>Haste, Bloodlust (+240%), Holy Fervor (+300%), Hystery (×1.5 multiplier), Portals (multiplier), Genoan Scales.</td><td>In late Endless, scale multiplicative damage (Echo, Focus, Scar, Passion, Scales) and pair with <a href="/korridor/items/">Naples Scales &amp; Paris Nails</a>.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="advanced-math">
      <h2>Hidden Combat Math: Armor, Holy Laser Trap &amp; Avenge vs Revenge</h2>
      <p>Community code inspections of KORRIDOR's stat pipeline highlight five mechanics that separate comfortable Endless runs from stalled clears:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Advanced KORRIDOR combat math">
        <table>
          <thead><tr><th>Mechanic</th><th>How It Actually Calculates</th><th>Build Decision</th></tr></thead>
          <tbody>
            <tr><td><strong>Armor (Flat Subtraction)</strong></td><td><code>HP Loss = Incoming Damage − Armor</code>. Armor is flat damage reduction, not percentage mitigation; hits reduced to ≤0 deal zero HP damage.</td><td>Stack <strong>Damocles</strong> (+20 armor, +40% mult), <strong>Holy Bash</strong> (+30, +30%), <strong>Venecian Scales</strong>, and <strong>Iron Nail</strong> (+50% armor) to negate corridor chip damage completely.</td></tr>
            <tr><td><strong>Holy Proc Engine</strong></td><td><strong>Holy Bash</strong>, <strong>Holy Cleanse (Hammer)</strong>, and <strong>Holy Collapse</strong> each apply <strong>+16 Scar stacks</strong> (instant default Scar trigger), <strong>+6 Fire ticks</strong>, <strong>+6 Plague ticks</strong>, and Chain Lightning per hit.</td><td>Pair Holy Bash or Holy Cleanse with <strong>Scar + Scar Gem</strong>, <strong>Fire + Fire Gem</strong>, and <strong>Plague + Plague Gem</strong> for self-fueling Endless boss damage.</td></tr>
            <tr><td><strong>Holy Laser Reload Trap</strong></td><td>During Holy Fervor, reload time multiplies by <code>3 / Holy Laser stacks</code>: <strong>1 stack fires 3× slower</strong>, 2 stacks fires 1.5× slower, 3 stacks breaks even, and 4+ stacks speeds up.</td><td>Never grab a lone Holy Laser copy on a high-fire-rate Scar/Echo build unless you plan to stack it to 3+ copies.</td></tr>
            <tr><td><strong>Avenge vs Revenge</strong></td><td>Both reflect 40% of <em>unblocked</em> HP loss (range becomes 20 during boss fights). <strong>Revenge</strong> (+30% regen, base range 8) hits all nearby enemies; <strong>Avenge</strong> (+40% regen, base range 16) targets a tough enemy.</td><td>Pick Revenge for wave-clear reflect or the <em>Call it ugly</em> Troll achievement; skip both whenever running heavy Armor because absorbed hits never trigger reflection.</td></tr>
            <tr><td><strong>Side Cannon Spread Cliff</strong></td><td>Side cannon spread stays tight up to 4 cannon pairs, then widens noticeably starting at 5+ pairs; <strong>gold-to-damage</strong> and <strong>HolyDamage</strong> bonuses add after <code>DamageMultiplier</code>.</td><td>Stop adding raw Spread copies once you hit 3–4 pairs with Spread Gem, and prioritize multiplicative runes (<strong>Hystery</strong>, <strong>Passion</strong>, <strong>Portals</strong>, <strong>Echo</strong>).</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="build-routes">
      <h2>Stage-by-Stage Build Orders &amp; Mistakes</h2>
      {fig("/assets/korridor/frames/anagni-corridor.webp", "KORRIDOR Anagni crimson stone corridor combat with auto-firing minigun clearing approaching red imp waves", 960, 405, eager=False)}
      {"".join(detail_sections)}
    </section>

    <section id="alternatives">
      <h2>Missing a Core Rune? Best Substitutions</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Rune substitution table">
        <table>
          <thead><tr><th>Missing Piece</th><th>Swap In</th><th>Trade-Off</th></tr></thead>
          <tbody>
            <tr><td><strong>Focus</strong> (Anagni)</td><td>Strength (+16 dmg) or Haste (+70% fire rate)</td><td>Less single-target centerline scaling until you reach Toulouse/Sorbonne.</td></tr>
            <tr><td><strong>Echo</strong> (Sorbonne locked)</td><td>Silver Bullet (+3 pierce) + Fire</td><td>Lower late Endless ceiling, but stronger Stage 1–4 wave clear before Sorbonne.</td></tr>
            <tr><td><strong>Damocles</strong> (skipped Inab)</td><td>Holy Bash + Goliath + Bloodbat</td><td>Strong armor and healing, but loses the 40% blocked-damage boss counter-strike.</td></tr>
            <tr><td><strong>Spread Gem</strong> (missed Lyon)</td><td>Focus + Pierce or Radius</td><td>Narrower beam; rely on pierce rather than side-cannon convergence.</td></tr>
          </tbody>
        </table>
      </div>
      <p>Pair these builds with top shop buys in our <a href="/korridor/items/">All 89 Shop Items &amp; Nails database</a>, check every rune's area pool in <a href="/korridor/runes-tier-list/">All {len(data["runes"])} Runes &amp; Gems</a>, or hunt combat feats in our <a href="/korridor/achievements/">105 Achievements Guide</a>.</p>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "builds/",
        "Best KORRIDOR Builds, Weight & Bullet Noise Guide",
        "4 best KORRIDOR builds updated for the 24 Dec Winter Patch, interactive Rune Weight calculator, Bullet Noise rules, stage order, and key shop gems.",
        main,
        "/assets/korridor/frames/goliath-plague-build.webp",
        fmt="build",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_runes_tier(data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("runes-tier-list", g["updated_display"])
    runes = data["runes"]
    n_runes = len(runes)
    tiers = {"S": [], "A": [], "B": []}
    for r in runes:
        tiers[r["tier"]].append(r)

    def tier_row_html(t, label_cls):
        chips = "".join(
            f'<a class="tier-chip" href="#rune-{r["id"]}">'
            f'{icon_img(RUNE_ICONS[r["id"]], "", 26)}<span>{escape(r["name"])}</span></a>'
            for r in tiers[t]
        )
        return f'<div class="tier-row {label_cls}"><div class="tier-label">{t}</div><div class="tier-items">{chips}</div></div>'

    tier_grid_top = '<div class="tier-grid">' + tier_row_html("S", "tier-s") + '</div>'
    tier_grid_rest = '<div class="tier-grid">' + tier_row_html("A", "tier-a") + tier_row_html("B", "tier-b") + '</div>'

    rune_rows = []
    for r in runes:
        w_str = str(r["weight"]) if r["weight"] is not None else "—"
        w_num = r["weight"] if r["weight"] is not None else -1
        rare_badge = ' <span class="pill pill-rare">Rare</span>' if r["rare"] else ""
        t_cls = f'pill-{r["tier"].lower()}'
        rune_rows.append(
            f'<tr id="rune-{r["id"]}" data-name="{escape(r["name"].lower(), quote=True)}" data-area="{escape(r["area"], quote=True)}" data-tier="{r["tier"]}" data-weight="{w_num}">'
            f'<td><span class="cell-name">{icon_img(RUNE_ICONS[r["id"]], "", 26)}{escape(r["name"])}</span>{rare_badge}</td>'
            f'<td>{escape(r["area"])}</td>'
            f'<td><span class="pill {t_cls}">{r["tier"]}</span></td>'
            f'<td>{w_str}</td>'
            f'<td>{escape(r["effect"])}<br><small>{escape(r["patch_note"])}</small></td>'
            f'<td><strong>{escape(r["gem"])}</strong> ({escape(r["gem_shop"])})</td></tr>'
        )

    gem_rows = []
    for r in runes:
        g_icon = SHOP_GEM_ICON.get(r["gem_shop"], "/assets/korridor/icons/gem-white.webp")
        gem_rows.append(
            f'<tr data-shop="{escape(r["gem_shop"], quote=True)}">'
            f'<td><span class="cell-name">{icon_img(g_icon, "", 24)}{escape(r["gem"])}</span></td>'
            f'<td>{escape(r["name"])}</td>'
            f'<td>{escape(r["gem_shop"])}</td>'
            f'<td>{escape(r["gem_price"])}</td>'
            f'<td>{escape(r["gem_effect"])}</td></tr>'
        )

    patch_dec25_bullets = "".join(f"<li>{escape(p)}</li>" for p in data.get("patch_dec25", []))
    patch_dec24_bullets = "".join(f"<li>{escape(p)}</li>" for p in data.get("patch_dec24", []))
    patch_bullets = "".join(f"<li>{escape(p)}</li>" for p in data["patch_dec11"])
    patch_dec16_bullets = "".join(f"<li>{escape(p)}</li>" for p in data.get("patch_dec16", []))

    area_counts = Counter(r["area"] for r in runes)
    shop_counts = Counter(r["gem_shop"] for r in runes)
    area_options = "".join(
        f'<option value="{a}">{a}{" Rare" if a == "Sorbonne" else ""} ({area_counts[a]})</option>'
        for a in ("Anagni", "Cluny", "Toulouse", "Marseille", "Inab", "Sorbonne")
    )
    shop_labels = [
        ("Rome", "Rome – Coffins"),
        ("Lyon", "Lyon – Tavern"),
        ("Carcassonne", "Carcassonne – Imps"),
        ("Lisbon", "Lisbon – Painter"),
        ("Naples", "Naples – Bookshelf"),
        ("Paris", "Paris – Nails"),
        ("Constantinople", "Constantinople – Merchant"),
    ]
    shop_options = "".join(
        f'<option value="{k}">{lbl} ({shop_counts[k]})</option>'
        for k, lbl in shop_labels
    )

    faqs = [
        ("How many runes and unique gems are in KORRIDOR?", f"KORRIDOR has {n_runes} runes split across 6 combat areas (Anagni 10, Cluny 5, Toulouse 5, Marseille 5, Inab 5, Sorbonne 5 Rare) and {n_runes} matching unique gems sold across 7 catacomb shops."),
        ("How do you unlock the 5 Rare Sorbonne runes?", "Visit The Sorbonne corridor altar across multiple runs. It unlocks one Rare rune per visit in a fixed order: 1. Echo, 2. Onde, 3. Aura, 4. Portals, and 5. Shadow."),
    ]

    runes_strip = next_actions_strip([
        ("/korridor/builds/?preset=focus-echo-boss#weight-calc-sec", "Test S-Tier Weight in Calculator", True),
        ("/korridor/damocles-build/", "Damocles Tank Deep Dive", False),
        ("/korridor/echo-focus-build/", "Echo + Focus Deep Dive", False),
        ("/korridor/runes-tier-list/?area=Sorbonne#all-runes", "Filter Sorbonne Rare Runes", False),
        ("/korridor/runes-tier-list/?gshop=Naples#unique-gems", "Filter Naples Gems", False),
    ], "Next rune and gem actions")

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR DATABASE · {n_runes} RUNES &amp; {n_runes} UNIQUE GEMS</p>
    <h1>KORRIDOR Rune Tier List &amp; All {n_runes} Runes</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])} · Community-Reported Rankings for full clears &amp; Endless</p>
    <div class="answer">
      <p><strong>S-Tier picks (Winter Patch + 25 Dec Hotfix): Focus, Holy Bullet, Scar, Damocles, and Echo.</strong> Rankings combine current patch balance, published Weight cost, and boss scaling across all {n_runes} runes. Click any rune below to jump to its stats and matching Unique Gem.</p>
      {runes_strip}
    </div>
  </header>

  {tier_grid_top}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#ab-tiers">A &amp; B Tiers</a>
    <a href="#all-runes">All {n_runes} Runes Table</a>
    <a href="#dec11-changes">Dec 11–25 Patch Shifts</a>
    <a href="#unique-gems">All {n_runes} Unique Gems &amp; 7 Shops</a>
    <a href="#common-gems">5 Common Drop Gems</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="ab-tiers">
      <h2>A-Tier &amp; B-Tier Rune Rankings</h2>
      {tier_grid_rest}
    </section>

    <section id="all-runes">
      <h2>All {n_runes} Runes — Filterable &amp; Sortable Table</h2>
      <p>Each combat area draws from its own rune pool—for example, Damocles, Holy Cleanse, and Destroyer only appear if you detour to <strong>Wastes of Inab</strong> via Lisbon. A dash (—) means no Weight penalty is listed on the rune card.</p>
      <div class="tool-box">
        <div class="filter-bar">
          <label>Search rune or effect<input type="search" id="rune-search" placeholder="e.g. pierce, armor, weight"></label>
          <label>Area pool<select id="rune-area">
            <option value="all">All {len(area_counts)} areas</option>
            {area_options}
          </select></label>
          <label>Tier<select id="rune-tier">
            <option value="all">All tiers</option>
            <option value="S">S-Tier ({len(tiers["S"])})</option>
            <option value="A">A-Tier ({len(tiers["A"])})</option>
            <option value="B">B-Tier ({len(tiers["B"])})</option>
          </select></label>
          <label>Sort by<select id="rune-sort">
            <option value="tier">Tier (S → B)</option>
            <option value="name">Name (A → Z)</option>
            <option value="area">Area Pool</option>
            <option value="weight">Published Weight (High → Low)</option>
          </select></label>
          <button type="button" class="btn btn-secondary" id="rune-reset">Reset</button>
          <button type="button" class="btn" id="rune-share">Copy Filter Link</button>
        </div>
        <p id="rune-count" role="status" aria-live="polite">Showing {n_runes} of {n_runes} runes</p>
        <span class="share-status" id="rune-share-status" aria-live="polite"></span>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 35 KORRIDOR runes">
        <table id="runes-table">
          <thead><tr><th>Rune</th><th>Area Pool</th><th>Tier</th><th>Weight</th><th>Current Effect (Winter Patch)</th><th>Matching Gem</th></tr></thead>
          <tbody>{"".join(rune_rows)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/sorbonne-fire-burst.webp", "KORRIDOR Sorbonne run firing dense yellow and purple projectile barrages for over 617,000 damage at x60 multiplier", 960, 494, eager=False)}
    </section>

    <section id="dec11-changes">
      <h2>December Patch Shifts (11–25 Dec 2026)</h2>
      <h3>25 Dec Hotfix — Marseille Fleas &amp; Endless+3 Music</h3>
      <ul>{patch_dec25_bullets}</ul>
      <h3>Winter Patch (24 Dec 2026) — Rune Buffs, Weight Rework &amp; Busts</h3>
      <ul>{patch_dec24_bullets}</ul>
      <h3>Pre-Winter Patch (16 Dec 2026) — Bugfix Notes</h3>
      <ul>{patch_dec16_bullets}</ul>
      <h3>Week +3 Patch (11 Dec 2026) — Prior Balance Shifts</h3>
      <ul>{patch_bullets}</ul>
      <p><strong>Key meta takeaway:</strong> On 24 Dec, Blood builds received three direct buffs (Bloodlust 240% fire rate, Bloodbile 20% slow, Bloodshots 15 weight), Goliath jumped to +700 HP/stage, and Damocles shifted to +20 flat armor / +40% armor multiplier. Because negative weight now stacks additively with fire-rate buffs instead of multiplying them, prioritize multiplicative damage runes (Echo, Focus, Scar) in our <a href="/korridor/builds/">updated KORRIDOR Builds</a> and check the reworked Busts &amp; Nails in <a href="/korridor/items/">All 89 Shop Items</a>.</p>
    </section>

    <section id="unique-gems">
      <h2>All {n_runes} Unique Gems &amp; 7 Catacomb Shop Locations</h2>
      <p>Every rune has one matching Unique Gem sold in a fixed catacomb shop. Almost all cost <strong>2,500 Gold</strong> (Shadow Gem moved from 45 Seals to 2,500g on 30 Nov; Aura Gem moved from 1,750g to 2,500g on 1 Dec). Only <strong>Focus Gem</strong> remains 1,750 Gold. First buys to prioritize: <strong>Echo Gem, Damocles Gem, Scar Gem, Spread Gem, and Fire Gem</strong>. Looking for regular relics, Nails, Busts, and Scales? Open our <a href="/korridor/items/">All 89 Shop Items list</a>.</p>
      <div class="tool-box">
        <div class="filter-bar">
          <label>Search gem or rune<input type="search" id="gem-search" placeholder="e.g. Echo, Damocles, Naples"></label>
          <label>Catacomb shop<select id="gem-shop">
            <option value="all">All {len(shop_counts)} shops</option>
            {shop_options}
          </select></label>
          <button type="button" class="btn btn-secondary" id="gem-reset">Reset</button>
          <button type="button" class="btn" id="gem-share">Copy Gems Link</button>
        </div>
        <p id="gem-count" role="status" aria-live="polite">Showing {n_runes} of {n_runes} unique gems</p>
        <span class="share-status" id="gem-share-status" aria-live="polite"></span>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 35 KORRIDOR unique gems">
        <table id="gems-table">
          <thead><tr><th>Unique Gem</th><th>Rune</th><th>Shop Location</th><th>Price</th><th>Gem Effect</th></tr></thead>
          <tbody>{"".join(gem_rows)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/glass-cannon-sloth.webp", "KORRIDOR Endless glass-cannon build at 1 HP and 1188 armor fighting Sloth with a massive gold beam barrage at x55", 960, 494, eager=False)}
    </section>

    <section id="common-gems">
      <h2>5 Common Combat Gems (Priest Drops)</h2>
      <p>Priests drop common gems on death; each sells in catacomb shops for <strong>100 Gold</strong> (unaffected by Gold Multiplier):</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Common gems table">
        <table>
          <thead><tr><th>Common Gem</th><th>Stat Bonus</th><th>Sell Value</th></tr></thead>
          <tbody>
            <tr><td><span class="cell-name">{icon_img("/assets/korridor/icons/gem-red.webp", "", 22)}Damage Gem</span></td><td>+1 base damage</td><td>100 Gold</td></tr>
            <tr><td><span class="cell-name">{icon_img("/assets/korridor/icons/gem-orange.webp", "", 22)}Reload Gem</span></td><td>+5% fire rate</td><td>100 Gold</td></tr>
            <tr><td><span class="cell-name">{icon_img("/assets/korridor/icons/gem-green.webp", "", 22)}Regen Gem</span></td><td>+6 regen</td><td>100 Gold</td></tr>
            <tr><td><span class="cell-name">{icon_img("/assets/korridor/icons/gem-white.webp", "", 22)}Armor Gem</span></td><td>+10 armor</td><td>100 Gold</td></tr>
            <tr><td><span class="cell-name">{icon_img("/assets/korridor/icons/rune-holy-white.webp", "", 22)}Holy Gem</span></td><td>-3% Holy cooldown</td><td>100 Gold</td></tr>
          </tbody>
        </table>
      </div>
      <p>Need help unlocking Paris, Avignon, or Constantinople to reach these shops? Follow the <a href="/korridor/catacombs-map/">Catacombs Map &amp; Key Chain</a>.</p>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "runes-tier-list/",
        f"KORRIDOR Rune Tier List & All {n_runes} Runes + Gems",
        f"KORRIDOR tier list and filterable database for all {n_runes} runes and {n_runes} unique gems across 7 shops, updated for the 24 Dec Winter Patch.",
        main,
        "/assets/korridor/frames/sorbonne-fire-burst.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_items(data, items_data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("items", g["updated_display"])
    items = items_data["items"]
    n_items = len(items)
    n_gems = len(data["runes"])
    n_total = n_items + n_gems
    if items_data.get("total_regular_items") != n_items or items_data.get("total_unique_gems") != n_gems or items_data.get("total_shop_entries") != n_total:
        raise RuntimeError(f"korridor-items.json count drift: items={n_items}, gems={n_gems}, total={n_total}")

    shop_order = ["Rome", "Lisbon", "Naples", "Lyon", "Carcassonne", "Paris"]
    shop_counts = {}
    for s in shop_order:
        shop_counts[s] = sum(1 for it in items if s.lower() in it["shop"].lower())
    cat_counts = Counter(it["category"] for it in items)

    shop_options = "".join(
        f'<option value="{s}">{s} ({shop_counts[s]})</option>'
        for s in shop_order
    )
    cat_options = "".join(
        f'<option value="{c}">{c} ({cat_counts[c]})</option>'
        for c in ("Armor", "Damage", "Fire Rate", "Health", "Holy", "Blood", "Economy", "Utility")
    )

    item_rows = []
    for idx, it in enumerate(items, start=1):
        ic = ITEM_CAT_ICON.get(it["category"], "/assets/korridor/icons/icon-gold.webp")
        note_html = f'<br><small>{escape(it["note"])}</small>' if it["note"] else ""
        item_rows.append(
            f'<tr id="item-{it["id"]}" data-order="{idx}" data-name="{escape(it["name"].lower(), quote=True)}" '
            f'data-shop="{escape(it["shop"], quote=True)}" data-cat="{escape(it["category"], quote=True)}" '
            f'data-currency="{escape(it["currency"], quote=True)}" data-price="{it["price_num"]}">'
            f'<td><span class="cell-name">{icon_img(ic, "", 24)}{escape(it["name"])}</span></td>'
            f'<td>{escape(it["shop"])}</td>'
            f'<td><span class="pill">{escape(it["category"])}</span></td>'
            f'<td>{escape(it["price_label"])}</td>'
            f'<td>{escape(it["effect"])}{note_html}</td>'
            f'<td>{escape(it["unlock"])}</td></tr>'
        )

    faqs = [
        ("How many shop items are in KORRIDOR?", f"KORRIDOR's shop pool contains {n_total} entries: {n_items} regular items (relics, Busts, Nails, Scales, Eyes, Paint, Dice, food, and Carcassonne Sketches) listed on this page plus {n_gems} Unique Gems listed on the Runes & Gems page. The 4 door-opening key items are separate."),
        ("How did the 24 Dec Winter Patch change Busts and Glass Nail?", "Bust of Saint Francis now protects only against Boss Strikes, Arrows, and Lances, while Bust of Saint Elizabeth now protects against Magic, Fire, and Plague plus small regen (replacing its old armor/regen trade-off). Glass Nail's -50 weight now adds to fire-rate bonuses instead of multiplying them."),
        ("Can you sell Paris Nails or keep shop items after death?", "No. The 11 Dec patch locked all 8 Paris Nails from being sold once taken. Regular shop items and Unique Gems reset on death, while unlocked item pools, door keys, reroll dice bowls, and up to 30 Grunt Teeth persist permanently."),
    ]

    items_strip = next_actions_strip([
        ("/korridor/items/?shop=Lisbon&q=Bust#items-filter-box", "Lisbon Reworked Busts", True),
        ("/korridor/items/?shop=Paris#items-filter-box", "All 8 Paris Nails", False),
        ("/korridor/items/?shop=Naples&q=Scales#items-filter-box", "Naples Endless Scales", False),
        ("/korridor/builds/?runes=destroyer,pierce&offset=glass-nail,von-abegescheidenheit#weight-calc-sec", "Test Negative-Weight Offsets", False),
        ("/korridor/damocles-build/", "Damocles Armor Tank Guide", False),
    ], "Next shop item actions")

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR DATABASE · {n_items} SHOP ITEMS &amp; {n_gems} UNIQUE GEMS</p>
    <h1>KORRIDOR Shop Items List: All {n_items} Relics, Nails &amp; Busts</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])}</p>
    <div class="answer">
      <p><strong>Complete shop catalog ({n_total} community-cataloged entries; Steam lists 100+):</strong> This filterable table covers all <strong>{n_items} regular shop items</strong> across 6 catacomb shops (Rome, Lisbon, Naples, Lyon, Carcassonne, and Paris), calibrated to the 24 Dec Winter Patch Bust &amp; Glass Nail reworks and 3,300g Scales prices (the other {n_gems} Unique Gems live on our Runes &amp; Gems page).</p>
      {items_strip}
    </div>
  </header>

  <div class="tool-box" id="items-filter-box">
    <div class="filter-bar">
      <label>Search item or effect<input type="search" id="item-search" placeholder="e.g. Bust, Nail, Scales"></label>
      <label>Catacomb shop<select id="item-shop">
        <option value="all">All 6 shops ({n_items})</option>
        {shop_options}
      </select></label>
      <label>Effect type<select id="item-cat">
        <option value="all">All categories</option>
        {cat_options}
      </select></label>
      <label>Sort by<select id="item-sort">
        <option value="shop">Shop order (Default)</option>
        <option value="name">Name (A → Z)</option>
        <option value="price-asc">Price (Gold → Seals → HP, Low → High)</option>
        <option value="price-desc">Price (Gold → Seals → HP, High → Low)</option>
      </select></label>
      <button type="button" class="btn btn-secondary" id="item-reset">Reset</button>
      <button type="button" class="btn" id="item-share">Copy Filter Link</button>
    </div>
    <p id="item-count" role="status" aria-live="polite">Showing {n_items} of {n_items} shop items</p>
    <span class="share-status" id="item-share-status" aria-live="polite"></span>
  </div>

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#all-shop-items">All {n_items} Shop Items</a>
    <a href="#winter-reworks">24 Dec Bust &amp; Nail Reworks</a>
    <a href="#buy-priorities">Best Buys &amp; Gold Economy</a>
    <a href="#shop-rules">Seals, Rerolls &amp; Unlock Rules</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="all-shop-items">
      <h2>All {n_items} Regular Shop Items (6 Catacomb Shops)</h2>
      <p>Items below exclude the <a href="/korridor/runes-tier-list/#unique-gems">35 Unique Gems</a> so nothing is double-counted. Carcassonne Sketches cost <strong>Seals</strong>; Paris Nails cost <strong>max HP</strong> and cannot be sold. Shop stock unlocks tied to an area (such as <em>Marseille Stockades</em> for Scales or <em>Anagni Dungeon</em> for Eyes) come from completing that stage's Picture Book memories.</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 89 KORRIDOR shop items">
        <table id="items-table">
          <thead><tr><th>Item</th><th>Shop</th><th>Type</th><th>Price</th><th>Effect (24 Dec Winter Patch)</th><th>Unlock Pool</th></tr></thead>
          <tbody>{"".join(item_rows)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/sorbonne-gold-hud.webp", "KORRIDOR purple stone corridor gameplay showing 16,456 Gold, 30 Grunt Teeth, 60 Armor, and x21 HUD counters against a large blue enemy", 960, 540, eager=False)}
    </section>

    <section id="winter-reworks">
      <h2>24 Dec Winter Patch: Reworked Busts &amp; Paris Nails</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Reworked KORRIDOR Busts and Nails">
        <table>
          <thead><tr><th>Item (Shop)</th><th>Current 24 Dec Effect</th><th>What Changed / Build Impact</th></tr></thead>
          <tbody>
            <tr><td><strong>Bust of Saint Francis</strong> (Lisbon · 2,750g)</td><td>Protects against <strong>Boss Strikes, Arrows, and Lances</strong> only.</td><td>Older guides still claim it blocks Fire, Plague, and Magic—those protections moved to Saint Elizabeth on 24 Dec.</td></tr>
            <tr><td><strong>Bust of Saint Elizabeth</strong> (Lisbon · 2,750g)</td><td>Protects against <strong>Magic, Fire, and Plague</strong> + small passive regen.</td><td>Replaced its old +100 armor / -60 regen trade-off. Essential against Toulouse fire trails and Sorbonne sorcery.</td></tr>
            <tr><td><strong>Glass Nail</strong> (Paris · -20% max HP)</td><td><strong>-50 weight</strong>; cannot be sold.</td><td>Negative weight now stacks <strong>additively</strong> with Haste/Radius instead of multiplying fire rate—still great for removing heavy Pierce/Destroyer drag, but no longer breaks early fire rate solo.</td></tr>
            <tr><td><strong>Lead Nail</strong> (Paris · -20% max HP)</td><td><strong>Executes low-health enemies</strong>; cannot be sold.</td><td>Fixed in 11 Dec patch so executes trigger reliably; pair with high-tick Fire/Plague builds for fast wave clears.</td></tr>
            <tr><td><strong>Iron &amp; Bloody Nails</strong> (Paris · unsellable)</td><td>Iron: <strong>+50% armor</strong> (-20% HP); Bloody: <strong>+1 Bloodlust stack</strong> (-10% HP).</td><td>Top post-Winter Patch Nails—Bloody Nail synergizes with the 24 Dec Bloodlust buff (240% fire rate), and Iron Nail scales Damocles.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="buy-priorities">
      <h2>Best Shop Buys &amp; Gold Economy Priority</h2>
      <ol>
        <li><strong>Rosary (1,000g · Rome, Lisbon, Naples, Lyon):</strong> Cheapest revive safety net in the game—grab one before pushing Cluny or Sorbonne.</li>
        <li><strong>Loaded Die (2,000g · Rome):</strong> +2 reroll dice per level lets you fish for S-tier rune gates (Focus, Scar, Damocles, Echo) and complete the <em>Dice Player</em> achievement.</li>
        <li><strong>Naples Scales (3,300g each · reduced from 5,000g):</strong> <strong>Venecian Scales</strong> (+10 armor / 1,000g) and <strong>Genoan Scales</strong> (+2% fire rate / 1,000g) are the backbone of Endless scaling; pair with <strong>Depiction of Greed</strong> (120 Seals, Carcassonne) to snowball Gold.</li>
        <li><strong>Rome Armor &amp; Eyes:</strong> <strong>Escutcheon</strong> (+80 armor, 2,250g) anchors early Damocles tanks; the 5 <strong>Eye</strong> items (3,200g, Anagni unlock) double Priest gem drops for <em>Jewel Knight</em> (20 of each gem).</li>
        <li><strong>Lisbon Utility Busts &amp; Paint:</strong> <strong>Bust of Saint Louis</strong> (-5 weight + Stun/Slow immunity) stops Sorbonne Sorcerer stuns; <strong>Bust of Saint Antonio</strong> removes Weight movement drag (reload drag still applies); <strong>Céruse Paint</strong> turns Holy Gems into 50g bonuses.</li>
      </ol>
      {fig("/assets/korridor/frames/goliath-plague-build.webp", "KORRIDOR Goliath high-armor setup with 275 armor and 30 Grunt Teeth clearing waves with Plague and Fire", 960, 494, eager=False)}
    </section>

    <section id="shop-rules">
      <h2>Shop Economy, Seals &amp; Hoarder Achievement Rules</h2>
      <ul>
        <li><strong>Selling at 1 HP is safe:</strong> If a merchant requires a Seal to open, giving a Seal at 1 HP will not kill you—open the shop first, then sell excess Common Gems (100g flat; Gold Multiplier does not affect gem sale prices).</li>
        <li><strong>Reroll skips owned stock:</strong> Shop rerolls never re-offer items you already bought in that run, and empty shops cannot be rerolled (keep stock available if hunting <em>Dice Player</em>).</li>
        <li><strong>Hoarder &amp; Cathar achievements:</strong> Buying every item from a merchant tracks across runs toward the 6 <em>Hoarder</em> badges and <em>Traveling Merchant</em> (fixed in the 24 Dec Winter Patch). If going for the <strong>Cathar</strong> achievement, skip all Lyon meats (Ham, Mutton, Sausages, Black Sausages) and all saint body-part relics (Hands, Ribcages, Hearts, Livers, Femurs, Tongues). See our <a href="/korridor/achievements/">All 105 Achievements Guide</a> and <a href="/korridor/catacombs-map/">Catacombs Map</a> for shop routes.</li>
      </ul>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "items/",
        f"KORRIDOR Shop Items List: All {n_items} Relics, Nails & Busts",
        f"Filter all {n_items} KORRIDOR shop items across 6 catacomb shops with 24 Dec Winter Patch Bust and Glass Nail reworks, Scales prices, and buy priorities.",
        main,
        "/assets/korridor/frames/sorbonne-gold-hud.webp",
        fmt="database",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_catacombs(data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("catacombs-map", g["updated_display"])
    keys = data["catacomb_keys"]
    rooms = data["catacomb_rooms"]
    unlocks = data["permanent_unlocks"]
    modes = data["start_modes"]

    key_steps = "".join(
        f'<li><strong>{escape(k["item"])}:</strong> Find in <em>{escape(k["where"])}</em> → opens {escape(k["opens"])}</li>'
        for k in keys
    )
    item_shops = {"Rome", "Lisbon", "Naples", "Lyon", "Carcassonne", "Paris"}
    gem_shops = {"Rome", "Lisbon", "Naples", "Lyon", "Carcassonne", "Paris", "Constantinople"}
    room_row_list = []
    for r in rooms:
        rm = r["room"]
        param_links = []
        if rm in item_shops:
            param_links.append(f'<a href="/korridor/items/?shop={escape(rm, quote=True)}#items-filter-box">{escape(rm)} items</a>')
        if rm in gem_shops:
            param_links.append(f'<a href="/korridor/runes-tier-list/?gshop={escape(rm, quote=True)}#unique-gems">{escape(rm)} gems</a>')
        shop_links_html = f'<br><span class="inline-param-link">{" · ".join(param_links)}</span>' if param_links else ""
        room_row_list.append(
            f'<tr><td><strong>{escape(rm)}</strong></td><td>{escape(r["after"])}</td>'
            f'<td>{escape(r["shop"])}{shop_links_html}</td><td>{escape(r["exits"])}</td><td>{escape(r["secrets"])}</td></tr>'
        )
    room_rows = "".join(room_row_list)

    catacombs_strip = next_actions_strip([
        ("/korridor/sloth-sorbonne-boss/", "Sloth Final Boss & Sorbonne", True),
        ("/korridor/items/?shop=Naples#items-filter-box", "Naples Shop & Scales", False),
        ("/korridor/items/?shop=Paris#items-filter-box", "Paris Unsellable Nails", False),
        ("/korridor/runes-tier-list/?gshop=Constantinople#unique-gems", "Constantinople 12 Gems", False),
        ("/korridor/achievements/?vis=hidden#ach-filter-box", "2 Hidden Route Achievements", False),
    ], "Next catacombs actions")
    unlock_rows = "".join(
        f'<tr><td><strong>{escape(u["name"])}</strong></td><td>{escape(u["how"])}</td><td>{escape(u["benefit"])}</td></tr>'
        for u in unlocks
    )
    mode_rows = "".join(
        f'<tr><td><strong>{escape(m["mode"])}</strong></td><td>{escape(m["unlock"])}</td><td>{escape(m["start_room"])}</td><td>{escape(m["key_rules"])}</td><td>{escape(m["best_for"])}</td></tr>'
        for m in modes
    )

    faqs = [
        ("Do keys and unlocked catacomb shortcuts reset when you die?", "No. All 4 key items (Paris Key, Fireball, Ladder, Pipe), pulled levers, Descent Mode, Sleep Mode, 4 reroll bowls, and up to 30 Grunt Teeth persist permanently across runs."),
        ("Where is the 4th permanent reroll dice bowl?", "Added in the 29 November patch, the 4th reroll bowl is in Antioch (after beating Inab): click the hanging skull with dice to the right of the Naples door."),
        ("What is the difference between Start, Descent Mode, and Sleep Mode?", "Standard Start begins at Anagni (Stage 1); Descent Mode (main menu hatch) starts at Moat of Toulouse with an extra starting rune and denser waves; Sleep Mode (Malta bed) starts in Bologna's Ban Room before Cluny, restores rerolls on restart, and is required for the 5-scroll historical ending route."),
        ("Why does a staircase or passage not open when clicked?", "If you already hold the required key item, click the locked barrier once to open it, then click the open passage again to enter. Some open stairs are one-way exits from another room."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR PROGRESSION &amp; SECRETS</p>
    <h1>KORRIDOR Catacombs Map, Ladder &amp; Key Chain</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g.get("balance_patch", g["current_patch"]))}</p>
    <div class="answer">
      <p><strong>6-step permanent unlock order:</strong> Beat Marseille → <strong>Paris Key</strong> (Naples) → <strong>Fireball</strong> (Paris left ring) → Avignon hatch (Lyon) → <strong>Ladder</strong> (Avignon) → Constantinople hatch (Antioch) → <strong>Pipe</strong> → Malta waterfall (Lisbon). All keys and levers persist after death.</p>
      {catacombs_strip}
    </div>
  </header>

  {fig("/assets/korridor/frames/anagni-corridor.webp", "KORRIDOR Anagni starting corridor before entering Rome and the 12-room catacombs network", 960, 405, eager=True)}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#key-chain">Key Chain</a>
    <a href="#room-map">{len(rooms)} Rooms</a>
    <a href="#start-modes">Start Modes</a>
    <a href="#permanent-unlocks">Unlocks</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="key-chain">
      <h2>6-Step Key Chain &amp; Shortcut Order</h2>
      <p>KORRIDOR connects <strong>6 combat stages</strong> and <strong>{len(rooms)} catacomb stops</strong> (18 rooms total). Follow this sequence once to permanently open the entire map, unlock both hidden route achievements (<em>Southern Road</em> and <em>Island Stop</em>), and access all 7 Unique Gem shops:</p>
      <ol>{key_steps}</ol>
      <div class="callout">
        <strong>Sorbonne stage-count rule:</strong> Clearing <strong>5 combat stages</strong> in a single run forces the next combat exit straight into The Sorbonne regardless of which door you pick. If you are banking <a href="/korridor/bosses-scrolls-ending/#secret-ending">5 Forgive Scrolls in Naples</a>, use Sleep Mode from Malta's bed so you hit all 5 distinct historical bosses cleanly.
      </div>
    </section>

    <section id="room-map">
      <h2>All {len(rooms)} Catacomb Rooms, Door Directions &amp; Shops</h2>
      <p>Directions below match what you see on screen when standing inside each room. For every non-gem relic sold in these shops, check our <a href="/korridor/items/">All 89 Shop Items list</a>:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 12 KORRIDOR catacomb rooms">
        <table>
          <thead><tr><th>Room</th><th>Reached After</th><th>Shop / Function</th><th>Door Directions</th><th>Keys, Levers &amp; Secrets</th></tr></thead>
          <tbody>{room_rows}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/cluny-hugh-walls.webp", "KORRIDOR Cluny Undercroft boss corridor with closing walls and x33 multiplier on the path to Clermont and Paris", 960, 494, eager=False)}
    </section>

    <section id="start-modes">
      <h2>Start vs Descent Mode vs Sleep Mode (Malta Bed)</h2>
      <p>Once you unlock the main menu hatch (Toulouse wheel) and the Malta bed, you can choose between three starting modes depending on whether you are farming shops, hunting the 5-scroll ending, or pushing Endless:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="KORRIDOR Start vs Descent Mode vs Sleep Mode comparison">
        <table>
          <thead><tr><th>Start Mode</th><th>How to Unlock</th><th>Starting Room</th><th>Key Differences</th><th>Best Used For</th></tr></thead>
          <tbody>{mode_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="permanent-unlocks">
      <h2>Permanent Meta Progression: 4 Rerolls, Grunt Teeth, Descent &amp; Sleep</h2>
      <p>Unlike runes, common/unique gems, shop items, and Seals (which reset on death), these five meta unlocks carry over permanently:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Permanent meta progression unlocks">
        <table>
          <thead><tr><th>Permanent Unlock</th><th>How to Unlock</th><th>Effect on Future Runs</th></tr></thead>
          <tbody>{unlock_rows}</tbody>
        </table>
      </div>
      <div class="callout callout-danger">
        <strong>Do not blindly sell Grunt Teeth early:</strong> Holding 30/30 Grunt Teeth gives +300 starting max HP every run. Once capped at 30, Grunts drop 5 gold normally—only sell Teeth in a shop if you urgently need 300 gold to buy a run-defining <a href="/korridor/runes-tier-list/#unique-gems">Unique Gem</a> or <a href="/korridor/items/">Naples Scales</a>. Tracking room visits for <em>Explorer</em>? See <a href="/korridor/achievements/">All 105 Achievements</a>.
      </div>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "catacombs-map/",
        "KORRIDOR Catacombs Map, Ladder, Keys & Unlocks",
        "Complete KORRIDOR catacombs door map: exact 6-step key chain for Paris Key, Fireball, Ladder, and Pipe, plus all 4 reroll bowls, Descent, and Sleep Mode.",
        main,
        "/assets/korridor/frames/anagni-corridor.webp",
        fmt="location",
    )
    return html, [q for q, _ in faqs]


def build_bosses(data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("bosses-scrolls-ending", g["updated_display"])
    bosses = data["bosses"]
    boss_row_list = []
    for b in bosses:
        name_html = (
            f'<strong><a href="/korridor/sloth-sorbonne-boss/">{escape(b["name"])}</a></strong>'
            if b["name"] == "Sloth"
            else f'<strong>{escape(b["name"])}</strong>'
        )
        boss_row_list.append(
            f'<tr><td>{name_html}</td><td>{escape(b["area"])}</td><td>{escape(b["stage_role"])}</td>'
            f'<td>{escape(b["forgive_scroll"])}</td><td>{escape(b["mechanics"])}<br><strong>Tip:</strong> {escape(b["tip"])}</td></tr>'
        )
    boss_rows = "".join(boss_row_list)

    bosses_strip = next_actions_strip([
        ("/korridor/sloth-sorbonne-boss/", "Sloth Final Boss Deep Dive", True),
        ("/korridor/damocles-build/", "Damocles Tank (Safe 5-Scroll)", False),
        ("/korridor/echo-focus-build/", "Echo + Focus Boss Shredder", False),
        ("/korridor/builds/?preset=damocles-armor-tank#weight-calc-sec", "Test Tank Weight in Calculator", False),
        ("/korridor/achievements/?cat=Bosses%20%26%20Endings#ach-filter-box", "Boss & Ending Achievements", False),
    ], "Next boss and scroll actions")

    faqs = [
        ("What is the exact 5-scroll route for the Secret Ending?", "Start from Malta's bed (Sleep Mode) and follow the 5-stage historical loop: 1. Cluny → Paris → Lisbon → 2. Inab → Antioch (Ladder) → Constantinople → Rome → Lyon → 3. Toulouse → Carcassonne (Lisbon stairs) → Lisbon (Pipe) → Malta → 4. Anagni → Rome → Lyon (Fireball hatch) → Avignon → 5. Marseille → Naples bookshelf."),
        ("What happens if I enter The Sorbonne while carrying Scrolls?", "Entering The Sorbonne wipes any Scrolls still in your inventory and locks you out of the Secret Ending for that run. After Marseille (your 5th historical boss), place all 5 Scrolls on the bookshelf behind the Naples merchant and click the shelf once more for \"Knowledge preserved!\" before taking the next combat exit into The Sorbonne."),
        ("Why did I not get a Scroll after choosing Forgive?", "Choosing Forgive drops a physical Scroll on the floor—it does not auto-collect. You must manually click the Scroll to pick it up before leaving the room."),
        ("How do you unlock Endless Mode in KORRIDOR?", "Clear 5 combat stages to enter The Sorbonne and defeat the final boss, Sloth. Winning opens Endless scaling (hard-capped at 10,000 bullets/sec, with Endless music timing beyond Level 8 fixed in the 25 Dec Hotfix) and leaderboard runs."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR BOSSES &amp; SECRET ENDING</p>
    <h1>KORRIDOR Bosses, 5 Scrolls &amp; Secret Ending</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])}</p>
    <div class="answer">
      <p><strong>Secret Ending rule:</strong> Start from <strong>Malta's bed (Sleep Mode)</strong>, beat all 5 historical bosses in one loop (<strong>Cluny → Inab → Toulouse → Anagni → Marseille</strong>), pick <strong>Forgive</strong> and click each Scroll on the floor, then place all 5 on the <strong>Naples bookshelf</strong> and click once more for <em>"Knowledge preserved!"</em> before The Sorbonne.</p>
      {bosses_strip}
    </div>
  </header>

  {fig("/assets/korridor/frames/sorbonne-sloth-endless.webp", "KORRIDOR final boss Sloth in The Sorbonne under heavy x88 Endless barrage with automatic Holy timer active", 960, 494, eager=True)}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#secret-ending">5-Scroll Route</a>
    <a href="#all-bosses">All {len(bosses)} Bosses</a>
    <a href="#endless-mode">Sloth &amp; Endless</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="secret-ending">
      <h2>Forgive vs Slay &amp; Exact 5-Scroll Historical Route</h2>
      <p>After defeating any of the first five regional bosses, you pick between two rewards:</p>
      <ul>
        <li><strong>Slay:</strong> Instant <strong>100 Gold</strong> for catacomb shop upgrades—useful on standard Endless/build-farming runs.</li>
        <li><strong>Forgive:</strong> Spawns a physical <strong>Scroll</strong> on the floor required for <em>Baby steps</em> and the <em>Secret Ending</em>.</li>
      </ul>
      <p><strong>Prerequisites:</strong> Unlock the full <a href="/korridor/catacombs-map/">Catacombs Key Chain</a> (Paris Key, Fireball, Ladder, Pipe, Lisbon shortcut lever, and Malta bed / Sleep Mode). Then start from the <strong>Malta bed (Sleep Mode)</strong> and run this exact 5-boss loop without repeating stages:</p>
      <ol>
        <li><strong>Stage 1 — Cluny (Hugh of Semur):</strong> Sleep Mode starts in Bologna's Ban Room and leads straight into Cluny. Choose <strong>Forgive</strong>, click the Scroll on the ground, then go <strong>Clermont → left red doors to Paris → Lisbon → wooden door to Inab</strong>.</li>
        <li><strong>Stage 2 — Wastes of Inab (Bernard of Clairvaux):</strong> Choose <strong>Forgive</strong>, click Scroll #2, then go <strong>Antioch → upper-right Ladder hatch to Constantinople → Rome → Lyon → green right grate to Moat of Toulouse</strong>.</li>
        <li><strong>Stage 3 — Moat of Toulouse (Simon and Amaury):</strong> Choose <strong>Forgive</strong>, click Scroll #3, then go <strong>Carcassonne → left Lisbon stairs → Lisbon right Pipe waterfall to Malta → center door to Anagni</strong>.</li>
        <li><strong>Stage 4 — Anagni Dungeon (Philip the Fair):</strong> Choose <strong>Forgive</strong>, click Scroll #4, then go <strong>Rome → left shortcut to Lyon → left Fireball floor hatch to Avignon → green right grate to Marseille</strong>.</li>
        <li><strong>Stage 5 — Marseille Stockades (Philip and Joan) → Naples Bookshelf:</strong> Choose <strong>Forgive</strong> and click Scroll #5 (unlocks <em>Baby steps</em>). You exit directly into <strong>Naples</strong>: click the <strong>bookshelf behind the shopkeeper</strong> 5 times to place every Scroll, then click it <strong>one more time</strong> until <em>"Knowledge preserved!"</em> appears—before stepping through the next combat door into The Sorbonne.</li>
      </ol>
      <div class="callout callout-danger">
        <strong>Warning — Sorbonne wipes carried Scrolls:</strong> After clearing 5 combat stages in one run, the next combat exit forces you into The Sorbonne and deletes any unbanked Scrolls in your inventory. Because the Sleep Mode route ends Stage 5 at Marseille → Naples, you naturally bank all 5 Scrolls before triggering The Sorbonne.
      </div>
    </section>

    <section id="all-bosses">
      <h2>All {len(bosses)} KORRIDOR Bosses &amp; Counter Tactics</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 6 KORRIDOR bosses">
        <table>
          <thead><tr><th>Boss</th><th>Combat Area</th><th>Route Role</th><th>Forgive Scroll</th><th>Mechanics &amp; Patch Tips</th></tr></thead>
          <tbody>{boss_rows}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/cluny-hugh-walls.webp", "KORRIDOR Cluny boss fight against Hugh of Semur demonstrating tight wall-corridor dodging", 960, 494, eager=False)}
    </section>

    <section id="endless-mode">
      <h2>Beating Sloth &amp; Endless Mode Rules (Winter Patch + 25 Dec Hotfix)</h2>
      <ul>
        <li><strong>24–25 Dec Winter Patch &amp; Hotfix Endless updates:</strong> <strong>Sloth's HP in Endless was nerfed</strong> to compensate for negative weight switching from multiplicative to additive fire-rate scaling. <strong>Bust of Saint Francis</strong> protects only against Boss Strikes, Arrows, and Lances; <strong>Bust of Saint Elizabeth</strong> protects against Magic, Fire, and Plague plus small regen. Bullet size is capped smaller, the remastered OST adds an Endless+1 track plus a faster Endless+2+ Sorbonne track, and the <strong>25 Dec Hotfix</strong> fixed Endless music timing breaking beyond Level 8.</li>
        <li><strong>Pendulum phase &amp; Damocles:</strong> If you carry <strong>Damocles</strong> (+20 armor, +40% armor multiplier since 24 Dec), its sword strikes Sloth once right before the pendulum phase begins (and clears automatically on boss death).</li>
        <li><strong>Memory Trolls &amp; Sorcerers:</strong> Memory Trolls detonate twice—step clear after the first blast. Dodge Sorcerer casts or buy <strong>Bust of Saint Louis</strong> in Lisbon to avoid stun-locks (key for the <em>Wide Awake</em> achievement).</li>
        <li><strong>Sleep Mode ending &amp; Endless access:</strong> Since the 2 Dec hotfix, defeating Sloth on the Sleep historical route lets you enter Endless Mode even if you skipped the Scrolls.</li>
        <li><strong>11 Dec Endless stability limits:</strong> Fire rate is hard-capped at <strong>10,000 bullets/sec</strong> with automatic bullet packing, bosses can be looted at most 20 times per second, and leaderboards were reset on 11 Dec. Need phase-by-phase counters for Sloth's pendulum, Memory Trolls, and Sorcerers? Open our dedicated <a href="/korridor/sloth-sorbonne-boss/">Sloth Final Boss &amp; The Sorbonne Guide</a>, pair it with <a href="/korridor/damocles-build/">Damocles Armor Tank</a> or <a href="/korridor/echo-focus-build/">Echo + Focus Boss Shredder</a>, and track <em>Truly Damned</em> and <em>The End?</em> in <a href="/korridor/achievements/?cat=Bosses%20%26%20Endings#ach-filter-box">Boss &amp; Ending Achievements</a>.</li>
      </ul>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "bosses-scrolls-ending/",
        "KORRIDOR Bosses, 5 Scrolls & Secret Ending Guide",
        "Beat all 6 KORRIDOR bosses, choose Forgive vs Slay, bank all 5 Scrolls on the Naples bookshelf before The Sorbonne, and prep for Endless Mode.",
        main,
        "/assets/korridor/frames/sorbonne-sloth-endless.webp",
        fmt="location",
    )
    return html, [q for q, _ in faqs]


def build_achievements(data, ach_data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("achievements", g["updated_display"])
    achs = ach_data["achievements"]
    n_total = len(achs)
    n_vis = ach_data["visible_count"]
    n_hid = ach_data["hidden_count"]

    cat_order = [
        "Bosses & Endings",
        "Routes & Unlocks",
        "Combat Challenges",
        "Rune & Stat Feats",
        "Shops & Economy",
        "Bestiary & Kills",
        "Picture Book",
    ]
    cat_counts = Counter(a["category"] for a in achs)
    cat_options = "".join(
        f'<option value="{c}">{c} ({cat_counts[c]})</option>'
        for c in cat_order
    )

    rows_html = []
    for a in achs:
        ic = ACH_CAT_ICON.get(a["category"], "/assets/korridor/icons/rune-holy-white.webp")
        hid_badge = ' <span class="pill pill-rare">Hidden</span>' if a["hidden"] else ""
        vis_val = "hidden" if a["hidden"] else "visible"
        fix_html = f'<br><small><strong>Patch fix:</strong> {escape(a["patch_fix"])}</small>' if a["patch_fix"] else ""
        tip_text = a["tip"] if a["tip"] != a["description"] else a["description"]
        rows_html.append(
            f'<tr data-name="{escape(a["name"].lower(), quote=True)}" data-cat="{escape(a["category"], quote=True)}" '
            f'data-vis="{vis_val}" data-pct="{a["percent"]:.1f}">'
            f'<td><span class="cell-name">{icon_img(ic, "", 24)}{escape(a["name"])}</span>{hid_badge}</td>'
            f'<td><span class="pill">{escape(a["category"])}</span></td>'
            f'<td><strong>{a["percent"]:.1f}%</strong></td>'
            f'<td>{escape(a["description"])}</td>'
            f'<td>{escape(tip_text)}{fix_html}</td></tr>'
        )

    hidden_rows = "".join(
        f'<tr><td><strong>{escape(a["name"])}</strong></td><td>{a["percent"]:.1f}%</td><td>{escape(a["description"])}</td><td>{escape(a["tip"])}</td></tr>'
        for a in achs if a["hidden"]
    )

    challenge_setups = [
        ("Immaculate", "Clear a stage without taking a hit", "Play Stage 1 Anagni with fast early wave-clear (Focus, Haste, Spread); stay mobile and clear Priests before they cast."),
        ("Facetank", "Finish a boss with melee", "Stack Damocles + Holy Bash armor, shoot any boss down to a sliver of HP, then walk straight into melee range for the final hit."),
        ("Wide Awake", "Beat Sloth without taking a spell hit", "Prioritize killing Sorbonne Sorcerers immediately and buy Bust of Saint Louis (Lisbon) if stun immunity helps positioning."),
        ("Lamb & Clericide", "Kill 0 Priests (Lamb) vs kill ALL Priests (Clericide)", "For Lamb, run early Anagni without piercing/AoE and dodge Priests completely. For Clericide, use Spread + Pierce—if even one Priest crosses the corridor end line alive, retry."),
        ("Too easy", "Stand still for 2 full minutes in a combat stage", "Build high armor (Damocles + Holy Bash + Venecian Scales + Escutcheon) and let auto-fire clear waves while leaving movement untouched."),
        ("Cathar", "Beat Sloth without buying meat or body parts", "Skip all Lyon meats (Ham, Mutton, Sausages, Black Sausages) and all Rome/Naples saint body-part relics (Hands, Ribcages, Hearts, Livers, Femurs, Tongues). Gems, Books, Busts, Scales, and Dice are safe."),
        ("Secret Fire", "Clear a stage with zero base-damage bonuses", "Avoid Strength, Destroyer, Passion, Pierce, Burst, and any shop item carrying a flat damage secondary stat; rely on fire rate, Scar, or Holy procs."),
        ("Saint Servule", "Finish a stage at exactly 1 HP", "Lower HP safely in early Anagni or with Paris Nails/glass builds, and account for passive regen ticks right before landing the killing blow on the boss."),
        ("Flamethrower / Bullet Hell / Cistercian", "Specific rune-combination feats", "Flamethrower: Fire + Aura + Noise. Bullet Hell: beat a boss with Shadow + Portals. Cistercian: beat a boss holding 3 distinct Blood runes + 3 distinct Holy runes. Use Loaded Die + 4 reroll bowls to fish gates."),
        ("Gatling & Damoclès", "666 bullets/sec & 6,000 stored Damocles damage", "For Gatling, stack Haste + Bloodlust (240%) + Holy Fervor (300%) + Hystery + Portals + Genoan Scales (+2%/1,000g). For Damoclès, stack 500+ Armor and let a tanky enemy/boss hit you."),
        ("Happy to see me? & Defying the law", "Secret triggers", "Happy to see me?: approach the caged Abelard altar (in Anagni, between rune gates 2 and 3) below 10% max HP. Defying the law: launch KORRIDOR on a Sunday."),
    ]
    challenge_rows = "".join(
        f'<tr><td><strong>{escape(n)}</strong></td><td>{escape(cond)}</td><td>{escape(how)}</td></tr>'
        for n, cond, how in challenge_setups
    )

    faqs = [
        ("How many Steam achievements does KORRIDOR have?", f"KORRIDOR has {n_total} Steam achievements: {n_vis} visible on the public list and {n_hid} hidden route unlocks (Southern Road and Island Stop). Older guides citing 102 achievements reflect an earlier build."),
        ("Are any KORRIDOR achievements permanently missable or still bugged?", "No achievement is permanently missable because runs repeat and door keys persist. TinyToad shipped fixes across the 16 Dec, 24 Dec Winter Patch, and 25 Dec Hotfix targeting Bestiary, Explorer, Boss Kills, Sorbonne/Marseille book completion, Hoarder shop sets, and the Marseille Wheelbarrow Fleas gold feat."),
        ("What are the two hidden achievements in KORRIDOR?", "Southern Road (open the Lyon floor hatch to Avignon using the Paris Fireball) and Island Stop (open the Lisbon right waterfall to Malta using the Constantinople Pipe)."),
    ]

    ach_strip = next_actions_strip([
        ("/korridor/achievements/?vis=hidden#ach-filter-box", "Filter 2 Hidden Unlocks", True),
        ("/korridor/achievements/?q=Sloth#ach-filter-box", "Sloth & Ending Feats", False),
        ("/korridor/damocles-build/#achievements", "Damoclès & Armor Tank Feats", False),
        ("/korridor/echo-focus-build/#achievements", "Gatling & DPS Feats", False),
        ("/korridor/sloth-sorbonne-boss/", "Sloth Final Boss Guide", False),
    ], "Next achievement actions")

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR 100% TRACKER · {n_total} STEAM ACHIEVEMENTS</p>
    <h1>KORRIDOR Achievements Guide: All {n_total} &amp; Hidden Unlocks</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])} · Live Steam rates sampled 25 Dec 2026</p>
    <div class="answer">
      <p><strong>All {n_total} Steam achievements ({n_vis} visible + {n_hid} hidden)</strong> are tracked below following the 16–25 Dec patch wave targeting Bestiary, Explorer, shop Hoarder sets, and the Marseille Wheelbarrow Fleas book page. The 2 hidden achievements are <strong>Southern Road</strong> (Avignon hatch, 33.8%) and <strong>Island Stop</strong> (Malta waterfall, 22.3%). Filter and sort all {n_total} achievements below.</p>
      {ach_strip}
    </div>
  </header>

  <div class="tool-box" id="ach-filter-box">
    <div class="filter-bar">
      <label>Search achievement or unlock<input type="search" id="ach-search" placeholder="e.g. Cathar, Purged, Scroll"></label>
      <label>Category<select id="ach-cat">
        <option value="all">All 7 categories ({n_total})</option>
        {cat_options}
      </select></label>
      <label>Visibility<select id="ach-vis">
        <option value="all">All ({n_total})</option>
        <option value="visible">Visible ({n_vis})</option>
        <option value="hidden">Hidden ({n_hid})</option>
      </select></label>
      <label>Sort by<select id="ach-sort">
        <option value="pct-desc">Steam % (Most Common → Rarest)</option>
        <option value="pct-asc">Steam % (Rarest → Most Common)</option>
        <option value="name">Name (A → Z)</option>
      </select></label>
      <button type="button" class="btn btn-secondary" id="ach-reset">Reset</button>
      <button type="button" class="btn" id="ach-share">Copy Filter Link</button>
    </div>
    <p id="ach-count" role="status" aria-live="polite">Showing {n_total} of {n_total} achievements</p>
    <span class="share-status" id="ach-share-status" aria-live="polite"></span>
  </div>

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#all-achievements">All {n_total} Achievements Table</a>
    <a href="#hidden-fixes">2 Hidden Unlocks &amp; Dec 16–25 Fixes</a>
    <a href="#challenge-setups">Hardest Challenge Setups</a>
    <a href="#picture-book">Picture Book &amp; Bestiary 100%</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="all-achievements">
      <h2>All {n_total} KORRIDOR Steam Achievements (Live 25 Dec Global %)</h2>
      <p>Global completion percentages come directly from Steam's public achievement statistics for AppID 3739580 on <strong>25 December 2026</strong>. None of the {n_total} achievements are permanently missable—all single-run challenges can be retried cleanly.</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 105 KORRIDOR Steam achievements">
        <table id="achievements-table">
          <thead><tr><th>Achievement</th><th>Category</th><th>Steam %</th><th>Official Condition</th><th>Unlock Route &amp; Patch Tip</th></tr></thead>
          <tbody>{"".join(rows_html)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/cluny-boss-barrage.webp", "KORRIDOR orange corridor combat showing dense white projectiles, x4 HUD counter, and 3,096 HP", 960, 405, eager=False)}
    </section>

    <section id="hidden-fixes">
      <h2>Both Hidden Achievements &amp; Dec 16–25 Bugfix Status</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Both hidden KORRIDOR achievements">
        <table>
          <thead><tr><th>Hidden Achievement</th><th>Steam %</th><th>Official Condition</th><th>Exact Unlock Step</th></tr></thead>
          <tbody>{hidden_rows}</tbody>
        </table>
      </div>
      <div class="callout">
        <strong>Previously unobtainable achievements now fixed (16–25 Dec):</strong> The 16 Dec Pre-Winter Patch fixed <em>Bestiary</em>, <em>Explorer</em>, and <em>Boss Kills</em>; the 24 Dec Winter Patch fixed Sorbonne/Marseille book completion, all 6 merchant <em>Hoarder</em> / <em>Traveling Merchant</em> achievements, and visiting all rooms; and the <strong>25 Dec Hotfix</strong> definitively fixed the <em>Marseille Gold from Wheelbarrow Fleas</em> Picture Book feat. If <em>Explorer</em> still does not pop on an older save, re-enter The Sorbonne and step into any unvisited catacomb rooms.
      </div>
    </section>

    <section id="challenge-setups">
      <h2>Hardest Combat &amp; Rune Challenge Setups</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Hardest KORRIDOR challenge achievement setups">
        <table>
          <thead><tr><th>Achievement</th><th>Condition</th><th>Fastest Reliable Setup</th></tr></thead>
          <tbody>{challenge_rows}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/endless-one-hp-run.webp", "KORRIDOR purple corridor combat at 1 HP and 28,861 armor with dense white projectiles filling the lane", 960, 540, eager=False)}
    </section>

    <section id="picture-book">
      <h2>Picture Book, Paintings &amp; Bestiary 100% Checklist</h2>
      <ul>
        <li><strong>6 Chronicler achievements + Archivist &amp; Codex Complete:</strong> Unlock every memory on each stage's Picture Book page (Anagni, Cluny, Toulouse, Inab, Marseille, Sorbonne) and inspect hidden catacomb alcoves. Completing stage memories also unlocks Eyes (Anagni), Horses (Inab), and Scales (Marseille) in our <a href="/korridor/items/">Shop Items database</a>.</li>
        <li><strong>6 Illuminator / Philosopher Painting achievements:</strong> Complete the drawing page challenges for each stage (including the newly fixed Marseille Wheelbarrow Fleas feat from the 25 Dec Hotfix), then click to reveal the painting's title on the drawing page.</li>
        <li><strong>6 Purged Bestiary achievements + Taxonomist:</strong> Meet every enemy's kill counter on each stage's Bestiary page. Use <strong>Descent Mode</strong> (menu hatch) to repeat Toulouse quickly and <strong>Sleep Mode</strong> (Malta bed) for Cluny/Inab loops; see our <a href="/korridor/catacombs-map/#start-modes">Start vs Descent vs Sleep comparison</a> and <a href="/korridor/bosses-scrolls-ending/#secret-ending">5-Scroll route</a> for <em>Baby steps</em>, <em>The End?</em>, and <em>Secret Ending</em>.</li>
      </ul>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "achievements/",
        f"KORRIDOR Achievements Guide: All {n_total} & Hidden Unlocks",
        f"Complete KORRIDOR {n_total} Steam achievements tracker with 25 Dec live completion rates, both hidden route unlocks, challenge setups, and Bestiary tips.",
        main,
        "/assets/korridor/frames/cluny-boss-barrage.webp",
        fmt="database",
        tools=True,
    )
    return html, [q for q, _ in faqs]


def build_damocles_page(data, items_data, ach_data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("damocles-build", g["updated_display"])
    runes_by_id = {r["id"]: r for r in data["runes"]}
    items_by_id = {it["id"]: it for it in items_data["items"]}
    ach_by_name = {a["name"]: a for a in ach_data["achievements"]}

    dam = runes_by_id["damocles"]
    core_ids = ["damocles", "holy-bash", "goliath", "bloodbat"]
    core_chips = "".join(
        f'<span class="icon-badge">{icon_img(RUNE_ICONS[rid], "", 26)}<span>{escape(runes_by_id[rid]["name"])}</span></span>'
        for rid in core_ids
    )

    strip = next_actions_strip([
        ("/korridor/builds/?preset=damocles-armor-tank#weight-calc-sec", "Load Damocles in Weight Calculator", True),
        ("/korridor/runes-tier-list/?area=Inab#all-runes", "Inab Rune Pool (Damocles)", False),
        ("/korridor/items/?cat=Armor#items-filter-box", "Filter All Armor Shop Items", False),
        ("/korridor/achievements/?q=Damocl#ach-filter-box", "Damoclès 6,000-Damage Feat", False),
        ("/korridor/sloth-sorbonne-boss/", "Sloth Final Boss Guide", False),
    ], "Next Damocles build actions")

    shop_pick_ids = [
        ("escutcheon", "Core Stage 1 armor anchor (+80 armor, +5 weight) — pair with Bust of Saint Louis (-5 weight) to stay weight-neutral."),
        ("iron-nail", "Best Paris Nail for Damocles (+50% total armor, unsellable) — hold 30 Grunt Teeth first to cushion the -20% max HP cost."),
        ("venecian-scales", "Endless armor scaler (+10 armor per 1,000 Gold held; 3,300g after Marseille Picture Book unlock)."),
        ("bust-of-saint-francis", "24 Dec rework: blocks Boss Strikes, Arrows, and Lances only — essential in Cluny, Marseille, and Sorbonne."),
        ("bust-of-saint-elizabeth", "24 Dec rework: blocks Magic, Fire, and Plague plus passive regen — stops Toulouse fire trails and Sorbonne casts."),
        ("bust-of-saint-louis", "Immunity to Stun and Slow plus -5 weight — stops Sorbonne Sorcerers from freezing your dodge timing."),
        ("gray-mare", "Affordable Lisbon armor + move speed (+60 armor, +6% speed) after Wastes of Inab unlock."),
        ("rosary", "1,000g single-use revive insurance across Rome, Lisbon, Naples, and Lyon."),
    ]
    shop_rows = []
    for iid, why in shop_pick_ids:
        it = items_by_id[iid]
        primary_shop = it["shop"].split("/")[0].strip()
        ic = ITEM_CAT_ICON.get(it["category"], "/assets/korridor/icons/icon-armor.webp")
        shop_rows.append(
            f'<tr><td><span class="cell-name">{icon_img(ic, "", 24)}{escape(it["name"])}</span></td>'
            f'<td><a href="/korridor/items/?shop={escape(primary_shop, quote=True)}#items-filter-box">{escape(it["shop"])}</a></td>'
            f'<td>{escape(it["price_label"])}</td>'
            f'<td>{escape(it["effect"])}</td>'
            f'<td>{escape(why)}</td></tr>'
        )

    feat_list = [
        ("Damoclès", "Stack 500+ Armor (Damocles + Holy Bash + Escutcheon + Iron Nail + Venecian Scales), walk into heavy boss or elite hits so Damocles stores 40% of blocked damage up to 6,000 before letting the sword trigger."),
        ("Plate Armor", "Once total Armor exceeds 800 in late Marseille or The Sorbonne Endless, any high-damage boss slam or elite swing absorbed cleanly unlocks this automatically."),
        ("Too easy", "With 250+ flat Armor negating corridor chip hits to zero, stand completely still for 2 minutes in Anagni or Cluny while auto-fire and Damocles clear the lane."),
        ("Facetank", "Shoot any regional boss down to a sliver of HP behind your Armor pool, then step into melee contact for the finishing blow."),
        ("Cathar", "Clear Sloth using Damocles, Holy Bash, Gems, Busts, Scales, and Nails while skipping all Lyon meats and Rome/Naples saint body-part relics."),
    ]
    feat_rows = "".join(
        f'<tr><td><strong>{escape(nm)}</strong></td><td><strong>{ach_by_name[nm]["percent"]:.1f}%</strong></td>'
        f'<td>{escape(ach_by_name[nm]["description"])}</td><td>{escape(tip)}</td></tr>'
        for nm, tip in feat_list
    )

    faqs = [
        ("How did the 24 Dec Winter Patch change Damocles in KORRIDOR?", "The 24 December Winter Patch changed Damocles from +30 flat armor and +30% armor multiplier to +20 flat armor and +40% armor multiplier. That slightly lowers solo flat armor early, but scales noticeably higher once you add Holy Bash (+30 armor / +30% armor), Escutcheon (+80), Iron Nail (+50% armor), and Venecian Scales."),
        ("Where do you find the Damocles rune and Damocles Gem?", "Damocles only rolls in the Wastes of Inab rune pool—enter Inab through the wooden door left of center in Lisbon (reached from Paris or the Carcassonne sun-symbol stairs). Damocles Gem (2,500 Gold) is sold in Naples and lets Damocles counter-strikes execute enemies."),
        ("Why should you never combine Damocles with Avenge or Revenge?", "Armor in KORRIDOR works as flat subtraction (HP Loss = Incoming Damage minus Armor). Hits reduced to zero deal no HP damage, and both Avenge and Revenge only reflect unblocked HP loss—so high Armor shuts down their triggers."),
        ("Does Damocles hit Sloth during The Sorbonne final boss fight?", "Yes. If you hold Damocles entering The Sorbonne, the stored sword strikes Sloth once automatically right before the pendulum phase begins and clears cleanly on boss death."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR BUILD DEEP DIVE · INAB ARMOR TANK</p>
    <h1>KORRIDOR Damocles Build: Armor Tank &amp; Counter-Strike Guide</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])}</p>
    <div class="answer">
      <p><strong>Best Damocles Tank Setup (Winter Patch + 25 Dec Hotfix): Damocles + Holy Bash + Goliath + Bloodbat</strong> with <strong>Damocles Gem</strong> (Naples), <strong>Shadow Gem</strong> (Constantinople), <strong>Escutcheon</strong> (Rome), and <strong>Iron Nail</strong> (Paris). Because all four core runes carry no published Weight card, adding Escutcheon (+5) and Bust of Saint Louis (-5) keeps your net published Weight at <strong>0</strong> for zero-death 5-scroll routes and comfortable Sloth clears.</p>
      {strip}
    </div>
  </header>

  <div class="loadout-grid">
    <div class="loadout" id="damocles-loadout">
      <div class="loadout-head">
        <h3>Damocles + Holy Bash Armor Tank (Net Weight 0)</h3>
        <span class="pill pill-s">S-Tier Survival &amp; 5-Scroll</span>
      </div>
      <p><strong>Core Runes:</strong> No published weight on core 4 · Detour to Wastes of Inab via Lisbon for Damocles</p>
      <div class="slot-row">{core_chips}</div>
      <p><strong>Key Gems:</strong> Damocles Gem (Naples · 2,500g) · Shadow Gem (Constantinople · 2,500g) · Giant Gem (Carcassonne · 2,500g) · Bash Gem (Lisbon · 2,500g)</p>
      <p><strong>Core Shop Gear:</strong> Escutcheon (+80 armor) · Iron Nail (+50% armor) · Venecian Scales (+10 armor / 1,000g) · Busts of Saint Francis, Elizabeth &amp; Louis</p>
      <div class="loadout-actions">
        <a class="action-primary" href="/korridor/builds/?preset=damocles-armor-tank#weight-calc-sec">Load Damocles Preset in Calculator →</a>
        <a href="/korridor/items/?cat=Armor#items-filter-box">Filter All Armor Relics →</a>
      </div>
    </div>
  </div>

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#damocles-math">24 Dec Math</a>
    <a href="#stage-route">Stage Route</a>
    <a href="#shop-gear">Best Gear &amp; Gems</a>
    <a href="#mistakes">Avenge/Revenge Trap</a>
    <a href="#achievements">Easy Feats</a>
    <a href="#substitutions">Substitutions</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="damocles-math">
      <h2>How Damocles Works After the 24 Dec Winter Patch</h2>
      <p>{escape(dam["effect"])} The 24 December Winter Patch shifted Damocles from +30 flat / +30% multiplier to <strong>+20 flat armor and +40% armor multiplier</strong>, turning it into a true multiplicative armor engine whenever paired with Holy Bash (+30 flat, +30% multiplier), Escutcheon (+80), and Iron Nail (+50% total armor).</p>
      {fig("/assets/korridor/frames/goliath-plague-build.webp", "KORRIDOR Goliath and armor tank setup holding 275 armor and 30 Grunt Teeth while clearing corridor waves", 960, 494, eager=True)}
      <div class="table-wrap" tabindex="0" role="region" aria-label="Damocles armor and counter-strike calculation rules">
        <table>
          <thead><tr><th>Mechanic</th><th>Exact Rule (Winter Patch)</th><th>Why It Wins Runs</th></tr></thead>
          <tbody>
            <tr><td><strong>Flat Armor Subtraction</strong></td><td><code>HP Loss = Incoming Damage − Armor</code> (hits ≤ 0 deal zero HP damage).</td><td>Once Armor passes enemy base hit values, fodder waves deal zero damage and let you focus purely on boss telegraphs.</td></tr>
            <tr><td><strong>40% Stored Counter-Strike</strong></td><td>Damocles banks <strong>40% of all armor-blocked damage</strong> on tough enemies and drops the sword on proximity or lethal threshold.</td><td>Every hit your armor negates turns into massive burst damage against elites and bosses without sacrificing survivability.</td></tr>
            <tr><td><strong>Damocles Gem Execution</strong></td><td>Sold in <a href="/korridor/runes-tier-list/?gshop=Naples#unique-gems">Naples (2,500g)</a>; enables Damocles strikes to execute targets cleanly.</td><td>Removes awkward boss cleanup phases and accelerates Endless room clear speed.</td></tr>
            <tr><td><strong>Sloth Pendulum Interaction</strong></td><td>Damocles strikes Sloth once automatically right before the pendulum phase begins.</td><td>Gives free phase damage in <a href="/korridor/sloth-sorbonne-boss/">The Sorbonne</a> while your armor absorbs Memory Troll chip hits.</td></tr>
            <tr><td><strong>Shadow Gem Contact Scaling</strong></td><td>Sold in <a href="/korridor/runes-tier-list/?gshop=Constantinople#unique-gems">Constantinople (2,500g)</a>; mirror deals contact damage equal to current Armor without spending armor.</td><td>Turns 1,000+ late-game Venecian Scales armor into continuous passive corridor DPS.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="stage-route">
      <h2>Stage-by-Stage Route Order (Getting to Wastes of Inab)</h2>
      <p>Because Damocles belongs exclusively to the <a href="/korridor/runes-tier-list/?area=Inab#all-runes">Wastes of Inab rune pool</a>, plan your catacomb path around reaching Lisbon early—either via Paris (Standard/Sleep Mode) or Carcassonne's sun-symbol stairs (Descent Mode or unlocked shortcut lever):</p>
      <ol>
        <li><strong>Pre-Run Preparation:</strong> Keep all <strong>30 Grunt Teeth</strong> (+300 starting max HP) banked. Extra base HP gives you safe headroom to take Paris Nails later without falling into one-shot range.</li>
        <li><strong>Anagni → Rome:</strong> Pick <strong>Goliath</strong> (+700 max HP/stage since 24 Dec) or Focus/Haste if Goliath misses. In <a href="/korridor/items/?shop=Rome#items-filter-box">Rome</a>, buy <strong>Escutcheon</strong> (+80 armor, 2,250g) and a <strong>Rosary</strong> (1,000g) if you want safety insurance.</li>
        <li><strong>Cluny → Clermont → Paris:</strong> Take <strong>Holy Bash</strong> (+30 armor and +30% armor passively, plus +16 Scar / +6 Fire / +6 Plague procs on activation). If you have the <a href="/korridor/catacombs-map/#key-chain">Paris Key</a>, pass through <a href="/korridor/items/?shop=Paris#items-filter-box">Paris</a> to take <strong>Iron Nail</strong> (+50% armor for -20% max HP; unsellable).</li>
        <li><strong>Lisbon → Wastes of Inab:</strong> In <a href="/korridor/items/?shop=Lisbon#items-filter-box">Lisbon</a>, grab <strong>Bust of Saint Louis</strong> (-5 weight + Stun/Slow immunity) and <strong>Bust of Saint Francis / Saint Elizabeth</strong> as gold allows, then enter the wooden door left of center into <strong>Wastes of Inab</strong> and roll your reroll dice for <strong>Damocles</strong> (and optional Holy Cleanse).</li>
        <li><strong>Marseille → Naples:</strong> Pick up <strong>Bloodbat</strong> in Marseille (stacks on bosses for constant HP recovery). In <a href="/korridor/items/?shop=Naples#items-filter-box">Naples</a>, prioritize <strong>Damocles Gem</strong> (2,500g) and <strong>Venecian Scales</strong> (+10 armor per 1,000g held, 3,300g).</li>
        <li><strong>Constantinople &amp; The Sorbonne:</strong> On Endless or looped runs, visit <a href="/korridor/runes-tier-list/?gshop=Constantinople#unique-gems">Constantinople</a> for <strong>Shadow Gem</strong> (pair with Shadow from the Sorbonne altar) so your mirrored double converts your entire Armor stat into contact damage.</li>
      </ol>
    </section>

    <section id="shop-gear">
      <h2>Best Shop Items, Reworked Busts &amp; Gems for Damocles</h2>
      <p>The 24 December Winter Patch split damage protections between Saint Francis and Saint Elizabeth—buying the wrong Bust leaves you exposed to Sorbonne sorcery or Toulouse fire trails:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Best shop items for Damocles armor builds">
        <table>
          <thead><tr><th>Item</th><th>Shop</th><th>Price</th><th>Current Effect (24 Dec)</th><th>Role in Damocles Build</th></tr></thead>
          <tbody>{"".join(shop_rows)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/endless-one-hp-run.webp", "KORRIDOR late Endless armor build surviving at 1 HP with 28,861 armor in a dense corridor barrage", 960, 540, eager=False)}
    </section>

    <section id="mistakes">
      <h2>Avenge vs Revenge Trap &amp; Common Damocles Mistakes</h2>
      <ul>
        <li><strong>Never pair Damocles with Avenge or Revenge:</strong> Both Marseille reflection runes only reflect 40% of <em>unblocked</em> HP damage taken. When your flat Armor reduces incoming damage to 0, neither Avenge nor Revenge fires. Save Avenge/Revenge for raw-HP regen runs, not Armor tanks.</li>
        <li><strong>Do not sell 30 Grunt Teeth in Rome:</strong> Selling all 30 Teeth yields only 300 Gold while stripping +300 starting HP—a bad trade if you plan to grab Iron Nail (-20% max HP) in Paris.</li>
        <li><strong>Do not rely on Bust of Saint Francis for Fire/Magic:</strong> Since 24 Dec, Francis protects only against Boss Strikes, Arrows, and Lances. Buy <strong>Bust of Saint Elizabeth</strong> for Magic, Fire, and Plague immunity.</li>
        <li><strong>Add offensive scaling before Endless+2:</strong> Armor keeps you immortal through Stage 5 and Sloth, but late Endless needs either <strong>Shadow + Shadow Gem</strong>, <strong>Scar + Scar Gem</strong> (fed by Holy Bash's +16 Scar proc), or <strong>Echo</strong> so fights finish quickly.</li>
      </ul>
    </section>

    <section id="achievements">
      <h2>Achievements You Can Clear Effortlessly With Damocles</h2>
      <p>Because Damocles negates chip damage and scales into thousands of Armor in Endless, it is the single easiest archetype for five otherwise punishing <a href="/korridor/achievements/">Steam achievements</a> (global rates sampled 25 Dec 2026):</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Damocles compatible achievements">
        <table>
          <thead><tr><th>Achievement</th><th>Steam %</th><th>Official Condition</th><th>How Damocles Clears It</th></tr></thead>
          <tbody>{feat_rows}</tbody>
        </table>
      </div>
    </section>

    <section id="substitutions">
      <h2>Missing a Core Piece? Best Substitutions</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Damocles build substitutions">
        <table>
          <thead><tr><th>Missing Piece</th><th>Best Swap</th><th>Adjustment</th></tr></thead>
          <tbody>
            <tr><td><strong>Damocles</strong> (missed Inab)</td><td>Holy Bash + Goliath + Bloodbat + Scar</td><td>Still reaches 300+ armor with Escutcheon and Venecian Scales; Holy Bash triggers +16 Scar on bosses.</td></tr>
            <tr><td><strong>Iron Nail</strong> (skipped Paris)</td><td>Escutcheon + Gray Mare + Venecian Scales</td><td>Lower peak percentage scaling, but preserves 100% of your max HP for Goliath/Holy Collapse synergy.</td></tr>
            <tr><td><strong>Shadow Gem</strong> (locked Sorbonne)</td><td>Scar + Scar Gem + Fire + Fire Gem</td><td>Let Holy Bash apply +16 Scar and +6 Fire ticks on every activation for fast boss clears.</td></tr>
            <tr><td><strong>Want Pure Boss Speed Instead?</strong></td><td>Switch to <a href="/korridor/echo-focus-build/">Echo + Focus + Scar</a></td><td>Trades passive invulnerability for the fastest Sloth and Endless kill times in the game.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "damocles-build/",
        "KORRIDOR Damocles Build: Armor Tank, Gems & 6,000 Damage",
        "KORRIDOR Damocles armor tank build for the 24 Dec Winter Patch (+20 armor, +40% mult): Inab detour, Iron Nail, reworked Busts, and Damoclès feat.",
        main,
        "/assets/korridor/frames/goliath-plague-build.webp",
        fmt="build",
    )
    return html, [q for q, _ in faqs]


def build_echo_focus_page(data, items_data, ach_data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("echo-focus-build", g["updated_display"])
    runes_by_id = {r["id"]: r for r in data["runes"]}
    items_by_id = {it["id"]: it for it in items_data["items"]}
    ach_by_name = {a["name"]: a for a in ach_data["achievements"]}

    core_ids = ["focus", "spread", "scar", "echo"]
    core_chips = "".join(
        f'<span class="icon-badge">{icon_img(RUNE_ICONS[rid], "", 26)}<span>{escape(runes_by_id[rid]["name"])}</span></span>'
        for rid in core_ids
    )

    strip = next_actions_strip([
        ("/korridor/builds/?preset=focus-echo-boss#weight-calc-sec", "Load Echo+Focus in Weight Calculator", True),
        ("/korridor/runes-tier-list/?area=Sorbonne#all-runes", "Sorbonne Rare Unlocks", False),
        ("/korridor/runes-tier-list/?gshop=Naples#unique-gems", "Naples Echo & Scar Gems", False),
        ("/korridor/items/?shop=Naples#items-filter-box", "Naples Scales & Relics", False),
        ("/korridor/sloth-sorbonne-boss/", "Sloth Endless Guide", False),
    ], "Next Echo and Focus build actions")

    sorb_order = [
        ("1st Visit", "Echo", "S", "Repeats 50% of all damage dealt after 0.875s (0.4375s vs bosses/Epiphany; halved again with Echo Gem).", "Top priority — unlocks the core engine of this build on your very first Sorbonne altar visit."),
        ("2nd Visit", "Onde", "B", "+110% base fire rate oscillating +20% to +200% every ~6.28s (nerfed 120% → 110% on 11 Dec).", "Solid filler fire-rate multiplier once unlocked, though Haste and Genoan Scales are more consistent."),
        ("3rd Visit", "Aura", "A", "Wide piercing waves (+3 pierce, +33 weight since 11 Dec).", "Great lane clear, but watch the +33 weight penalty before stacking speed offsets."),
        ("4th Visit", "Portals", "A", "6-lane portal shots with +45% fire-rate multiplier (no published weight; Laser+Portal 2× removed 11 Dec).", "Best late-game Endless partner for Focus + Echo + Scar once your screen damage scales up."),
        ("5th Visit", "Shadow", "A", "Mirrored double fires at 30% damage (Shadow Gem turns Armor into contact damage).", "Top endgame addition once you also stack Venecian Scales or pair with Damocles."),
    ]
    sorb_rows = "".join(
        f'<tr><td><strong>{escape(v)}</strong></td>'
        f'<td><span class="cell-name">{icon_img(RUNE_ICONS[rn.lower()], "", 24)}<a href="/korridor/runes-tier-list/#rune-{rn.lower()}">{escape(rn)}</a></span></td>'
        f'<td><span class="pill pill-{t.lower()}">{t}</span></td><td>{escape(eff)}</td><td>{escape(role)}</td></tr>'
        for v, rn, t, eff, role in sorb_order
    )

    shop_ids = ["loaded-die", "genoan-scales", "milaneses-scales", "bust-of-saint-louis", "von-abegescheidenheit", "glass-nail"]
    shop_rows = []
    for iid in shop_ids:
        it = items_by_id[iid]
        primary_shop = it["shop"].split("/")[0].strip()
        ic = ITEM_CAT_ICON.get(it["category"], "/assets/korridor/icons/icon-gold.webp")
        shop_rows.append(
            f'<tr><td><span class="cell-name">{icon_img(ic, "", 24)}{escape(it["name"])}</span></td>'
            f'<td><a href="/korridor/items/?shop={escape(primary_shop, quote=True)}#items-filter-box">{escape(it["shop"])}</a></td>'
            f'<td>{escape(it["price_label"])}</td><td>{escape(it["effect"])}</td></tr>'
        )

    feat_list = [
        ("Gatling", "Combine Haste, Bloodlust (+240%), Holy Fervor (+300%), Portals (+45% mult), and Genoan Scales (+2% fire rate per 1,000g) to cross 666 bullets/sec cleanly."),
        ("Mighty Blow", "Echo + Scar Gem (5× Scar burst) or Focus + Holy Bullet (800 base damage) easily clears 1,000+ single-hit damage by Cluny or Toulouse."),
        ("Bullet Hell", "On runs after unlocking all 5 Sorbonne Rare runes, beat any boss while holding both Shadow and Portals alongside your Focus core."),
        ("Truly Damned", "Use Focus + Echo + Scar + Genoan/Venecian Scales to push cleanly past Endless loop 2 even after the 24 Dec negative-weight fire-rate change."),
    ]
    feat_rows = "".join(
        f'<tr><td><strong>{escape(nm)}</strong></td><td><strong>{ach_by_name[nm]["percent"]:.1f}%</strong></td>'
        f'<td>{escape(ach_by_name[nm]["description"])}</td><td>{escape(tip)}</td></tr>'
        for nm, tip in feat_list
    )

    faqs = [
        ("How do you unlock Echo in KORRIDOR?", "Reach The Sorbonne (automatically triggered after clearing 5 combat stages) and interact with the corridor altar. Echo is always the 1st Rare rune unlocked by the Sorbonne altar, ahead of Onde, Aura, Portals, and Shadow."),
        ("Does Focus damage apply to Echo, Scar, and side cannons?", "Yes. Focus adds +15 bonus damage to the enemy directly ahead across all damage sources—so side-cannon hits converged by Spread Gem, Scar bursts, and Echo repeats all benefit while Focus also removes -1 bullet noise and -10% spread."),
        ("How fast does Echo trigger with Echo Gem during boss fights?", "Baseline Echo repeats 50% of all damage after 0.875s, dropping to 0.4375s during boss fights or Epiphanies. Buying Echo Gem in Naples (2,500g) adds +100% trigger speed, halving delay again to 0.4375s normal and 0.21875s on bosses."),
        ("How many Spread copies should you stack before spread gets worse?", "Keep Spread at 3 to 4 cannon pairs with Spread Gem (-25% spread from Lyon). Side-cannon spread stays tight up to 4 pairs and widens sharply starting at 5+ pairs—invest extra gates into Echo, Scar, Haste, or Portals instead."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR BUILD DEEP DIVE · BOSS SHREDDER &amp; ENDLESS</p>
    <h1>KORRIDOR Echo &amp; Focus Build: Scar Boss Shredder Guide</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])}</p>
    <div class="answer">
      <p><strong>Best DPS Setup (Winter Patch + 25 Dec Hotfix): Focus + Spread + Scar + Echo</strong> paired with <strong>Echo Gem</strong> (Naples), <strong>Scar Gem</strong> (Naples), <strong>Spread Gem</strong> (Lyon), and <strong>Focus Gem</strong> (Constantinople). Its core published Weight is only <strong>+30</strong> (Spread +25, Scar +5; Focus and Echo unlisted), staying nimble through Cluny walls and shredding Sloth well into Endless.</p>
      {strip}
    </div>
  </header>

  <div class="loadout-grid">
    <div class="loadout" id="echo-focus-loadout">
      <div class="loadout-head">
        <h3>Focus + Echo + Scar Boss Shredder (Core Weight +30)</h3>
        <span class="pill pill-s">S-Tier Boss DPS &amp; Endless</span>
      </div>
      <p><strong>Core Runes:</strong> Spread (+25) + Scar (+5); Focus &amp; Echo unlisted · Add Bust of Saint Louis (-5) for +25 net</p>
      <div class="slot-row">{core_chips}</div>
      <p><strong>Key Gems:</strong> Echo Gem (Naples · 2,500g) · Scar Gem (Naples · 2,500g) · Spread Gem (Lyon · 2,500g) · Focus Gem (Constantinople · 1,750g)</p>
      <p><strong>Core Shop Gear:</strong> Loaded Die (Rome · 2,000g) · Genoan &amp; Milaneses Scales (Naples · 3,300g) · Bust of Saint Louis (Lisbon · 2,250g)</p>
      <div class="loadout-actions">
        <a class="action-primary" href="/korridor/builds/?preset=focus-echo-boss#weight-calc-sec">Load Echo+Focus in Calculator →</a>
        <a href="/korridor/builds/?preset=scar-silver-rapid#weight-calc-sec">Load Pre-Echo Silver Bullet Variant →</a>
      </div>
    </div>
  </div>

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#scaling-math">Echo &amp; Scar Math</a>
    <a href="#sorbonne-unlock">Unlocking Echo</a>
    <a href="#stage-route">Stage &amp; Shop Route</a>
    <a href="#noise-weight">Noise, Spread &amp; 24 Dec Weight</a>
    <a href="#variants">3 DPS Variants</a>
    <a href="#achievements">DPS Feats</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="scaling-math">
      <h2>Why Focus + Echo + Scar Outscales Raw Flat Damage</h2>
      <p>Most early runs stall in Marseille or The Sorbonne because flat damage runes like Strength (+16) or heavy Pierce/Burst (+80 weight) slow your strafe speed without multiplying late-game procs. This trio solves both problems at once:</p>
      {fig("/assets/korridor/frames/sorbonne-fire-burst.webp", "KORRIDOR Sorbonne run firing dense yellow and purple projectile barrages for over 617,000 damage at x60 multiplier", 960, 494, eager=True)}
      <div class="table-wrap" tabindex="0" role="region" aria-label="Focus Echo and Scar damage formulas">
        <table>
          <thead><tr><th>Core Piece</th><th>Exact Mechanic (Winter Patch)</th><th>Multiplicative Payoff</th></tr></thead>
          <tbody>
            <tr><td><strong>Focus</strong> (Anagni · S-Tier)</td><td>+15 bonus damage to the enemy directly ahead (all damage sources), +30% fire rate, -10% spread, -1 bullet noise.</td><td>Tightens Spread cannons onto boss hitboxes and adds +15 to every bullet, side shot, and proc tick.</td></tr>
            <tr><td><strong>Echo + Echo Gem</strong> (Sorbonne · S-Tier)</td><td>Repeats 50% of all damage after 0.875s (0.4375s vs bosses/Epiphany); <strong>Echo Gem</strong> halves delay again to <strong>0.21875s</strong> on bosses.</td><td>Acts as a true final multiplier on top of Focus, Scar bursts, Fire ticks, and Scales damage.</td></tr>
            <tr><td><strong>Scar + Scar Gem</strong> (Toulouse · S-Tier)</td><td>Baseline triggers +60 burst every 16 points (4 main hits, +5 weight); <strong>Scar Gem</strong> raises threshold to 32 pts for <strong>5× burst (+400%)</strong>.</td><td>High hit volume from Spread + Haste triggers continuous 5× explosions that Echo repeats 0.22s later.</td></tr>
            <tr><td><strong>Holy +16 Scar Bonus Engine</strong></td><td>Holy Bash, Holy Cleanse, and Holy Collapse each apply <strong>+16 Scar stacks</strong> (+6 Fire, +6 Plague) per hit.</td><td>Adding a single Holy Bash or Holy Cleanse instantly accelerates Scar Gem bursts during boss phases.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="sorbonne-unlock">
      <h2>How to Unlock Echo First (Sorbonne Rare Altar Order)</h2>
      <p>Echo is locked until you reach <a href="/korridor/sloth-sorbonne-boss/">The Sorbonne</a> (after clearing 5 combat stages) and click the corridor altar. Good news: Echo is always the <strong>1st Rare rune unlocked</strong>, so one completed 5-stage reach adds it permanently to your future rune pools:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Sorbonne altar unlock order">
        <table>
          <thead><tr><th>Altar Visit</th><th>Unlocked Rune</th><th>Tier</th><th>Current Effect</th><th>Role in Endless DPS</th></tr></thead>
          <tbody>{sorb_rows}</tbody>
        </table>
      </div>
      <p><strong>Before unlocking Echo:</strong> Run the <a href="/korridor/builds/?preset=scar-silver-rapid#weight-calc-sec">Silver Bullet + Scar Rapid-Hit variant</a> (Anagni Haste + Silver Bullet with post-11 Dec +3 pierce, Rome Silver Gem, Toulouse Scar + Fire) to clear your first 5 stages cleanly and unlock Echo on the altar.</p>
    </section>

    <section id="stage-route">
      <h2>Stage-by-Stage Build Order &amp; Shop Priorities</h2>
      <ol>
        <li><strong>Anagni (Stage 1):</strong> Reroll for <strong>Focus</strong> first, then take <strong>Spread</strong> (+25 weight) or <strong>Haste</strong>. Avoid early Destroyer (+180) or Burst (+80) unless you already own speed offsets.</li>
        <li><strong>Rome Shop:</strong> Buy <strong>Loaded Die</strong> (2,000g, +2 rerolls per level) so you can consistently hit Scar in Toulouse and Echo/Portals later.</li>
        <li><strong>Lyon Shop:</strong> Buy <strong>Spread Gem</strong> (2,500g, -25% side-cannon spread) immediately so your side cannons converge onto single-target bosses instead of spraying the walls.</li>
        <li><strong>Toulouse:</strong> Grab <strong>Scar</strong> (+5 weight) and optional <strong>Fire</strong> (infinitely stacking DoT that pairs with Focus/Echo).</li>
        <li><strong>Naples Shop:</strong> The biggest power spike in the run — buy <strong>Echo Gem</strong> (2,500g) and <strong>Scar Gem</strong> (2,500g) from the <a href="/korridor/runes-tier-list/?gshop=Naples#unique-gems">Naples gem shelf</a>, then grab <strong>Genoan Scales</strong> and <strong>Milaneses Scales</strong> (3,300g each) once unlocked via Marseille Picture Book.</li>
        <li><strong>Constantinople &amp; Lisbon:</strong> Buy <strong>Focus Gem</strong> (1,750g — the cheapest Unique Gem in KORRIDOR, granting +10% bullet speed and +10% fire rate) and <strong>Bust of Saint Louis</strong> (-5 weight + Stun/Slow immunity) before facing Sloth.</li>
      </ol>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Priority shop items for Echo and Focus builds">
        <table>
          <thead><tr><th>Shop Item</th><th>Location</th><th>Price</th><th>Effect (Winter Patch)</th></tr></thead>
          <tbody>{"".join(shop_rows)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/sorbonne-gold-hud.webp", "KORRIDOR Sorbonne run holding 16,456 Gold and 30 Grunt Teeth to fuel Naples Scales fire-rate and damage scaling", 960, 540, eager=False)}
    </section>

    <section id="noise-weight">
      <h2>Controlling Bullet Noise, 4-Cannon Spread &amp; 24 Dec Weight Math</h2>
      <ul>
        <li><strong>Stop Spread at 3–4 cannon pairs:</strong> Side-cannon spread stays tight up to 4 pairs, then widens abruptly at 5+ pairs. After 3–4 Spread copies plus Spread Gem, put further gates into <strong>Echo</strong>, <strong>Scar</strong>, <strong>Portals</strong>, or <strong>Hystery</strong>.</li>
        <li><strong>Countering Bullet Noise:</strong> Taking <strong>Noise</strong> (+80% fire rate, +2 bullet noise) works well for wave clearing only if you offset its deviation with <strong>Focus</strong> (-1 noise, -10% spread) and/or <strong>Radius Gem</strong> (-1 noise in <a href="/korridor/runes-tier-list/?gshop=Constantinople#unique-gems">Constantinople</a>).</li>
        <li><strong>24 Dec Negative-Weight Rework:</strong> Negative weight from <strong>Glass Nail</strong> (-50) and <strong>Von abegescheidenheit</strong> (-20) now stacks <em>additively</em> with Haste/Radius instead of multiplying fire rate. Use negative weight to zero out Spread/Silver Bullet drag rather than chasing extreme negative totals, and lean on multiplicative scalers (Echo, Portals, Hystery, Passion, Genoan Scales).</li>
        <li><strong>Avoid the 1–2 Stack Holy Laser Trap:</strong> During Holy Fervor, 1 stack of Holy Laser slows reload 3× and 2 stacks slows reload 1.5×. Never pick a lone Holy Laser copy on a Scar/Echo rapid-hit run.</li>
        <li><strong>Endless Fire-Rate &amp; Size Caps:</strong> Fire rate hard-caps at <strong>10,000 bullets/sec</strong> with automatic bullet packing at extreme fire rates, and the 24 Dec patch capped bullet size smaller so late Endless corridors stay readable.</li>
      </ul>
    </section>

    <section id="variants">
      <h2>3 High-DPS Variants Compared (With Calculator Presets)</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Echo Focus and Scar build variants">
        <table>
          <thead><tr><th>Variant</th><th>Core Runes</th><th>Best For</th><th>Published Weight</th><th>Calculator Link</th></tr></thead>
          <tbody>
            <tr><td><strong>Focus + Echo Boss Shredder</strong></td><td>Focus, Spread, Scar, Echo</td><td>All-round Sloth clears &amp; Endless</td><td>+30 core (+25 w/ St. Louis)</td><td><a href="/korridor/builds/?preset=focus-echo-boss#weight-calc-sec">Load preset →</a></td></tr>
            <tr><td><strong>Silver Bullet + Scar Rapid</strong></td><td>Haste, Silver Bullet, Scar, Fire</td><td>Pre-Echo clears &amp; post-11 Dec +3 pierce waves</td><td>+65 w/ Silver Gem (+45 w/ Von ab.)</td><td><a href="/korridor/builds/?preset=scar-silver-rapid#weight-calc-sec">Load preset →</a></td></tr>
            <tr><td><strong>Portal Bullet-Hose (Endless+)</strong></td><td>Focus, Portals, Echo, Shadow/Scar</td><td>Deep Endless+2 loops &amp; <em>Bullet Hell</em></td><td>+5 core (Scar only)</td><td><a href="/korridor/builds/?runes=scar&amp;offset=bust-of-saint-louis,flute#weight-calc-sec">Load custom →</a></td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="achievements">
      <h2>High-DPS Achievements Unlocked With Echo &amp; Focus</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Echo and Focus compatible achievements">
        <table>
          <thead><tr><th>Achievement</th><th>Steam %</th><th>Official Condition</th><th>Fastest Way to Pop It</th></tr></thead>
          <tbody>{feat_rows}</tbody>
        </table>
      </div>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "echo-focus-build/",
        "KORRIDOR Echo & Focus Build: Scar Boss Shredder & Endless",
        "KORRIDOR Echo, Focus, and Scar build for the 24 Dec Winter Patch: Sorbonne altar unlock order, Echo Gem math, 4-pair spread sweet spot, and Endless DPS.",
        main,
        "/assets/korridor/frames/sorbonne-fire-burst.webp",
        fmt="build",
    )
    return html, [q for q, _ in faqs]


def build_sloth_boss_page(data, items_data, ach_data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("sloth-sorbonne-boss", g["updated_display"])
    items_by_id = {it["id"]: it for it in items_data["items"]}
    ach_by_name = {a["name"]: a for a in ach_data["achievements"]}

    strip = next_actions_strip([
        ("/korridor/damocles-build/", "Damocles Tank (Safest Sloth Clear)", True),
        ("/korridor/echo-focus-build/", "Echo + Focus (Fastest Sloth Kill)", False),
        ("/korridor/items/?shop=Lisbon&q=Bust#items-filter-box", "Lisbon Anti-Sloth Busts", False),
        ("/korridor/achievements/?q=Sloth#ach-filter-box", "Sloth & Ending Achievements", False),
        ("/korridor/bosses-scrolls-ending/#secret-ending", "5-Scroll Sleep Mode Route", False),
    ], "Next Sloth boss actions")

    bust_ids = ["bust-of-saint-louis", "bust-of-saint-francis", "bust-of-saint-elizabeth", "rosary"]
    bust_rows = []
    for iid in bust_ids:
        it = items_by_id[iid]
        primary_shop = it["shop"].split("/")[0].strip()
        ic = ITEM_CAT_ICON.get(it["category"], "/assets/korridor/icons/icon-armor.webp")
        why_map = {
            "bust-of-saint-louis": "Stops Sorbonne Sorcerers from stun-locking you during pendulum dodges; key for the Wide Awake feat (-5 weight bonus).",
            "bust-of-saint-francis": "24 Dec rework: blocks Boss Strikes, Arrows, and Lances only — directly mitigates Sloth's physical boss impacts.",
            "bust-of-saint-elizabeth": "24 Dec rework: blocks Magic, Fire, and Plague plus passive regen — shields you from Sorcerer spells and corridor hazards.",
            "rosary": "1,000g insurance revive in case a double Memory Troll blast clips you right before Sloth falls.",
        }
        bust_rows.append(
            f'<tr><td><span class="cell-name">{icon_img(ic, "", 24)}{escape(it["name"])}</span></td>'
            f'<td><a href="/korridor/items/?shop={escape(primary_shop, quote=True)}#items-filter-box">{escape(it["shop"])}</a></td>'
            f'<td>{escape(it["price_label"])}</td><td>{escape(it["effect"])}</td><td>{escape(why_map[iid])}</td></tr>'
        )

    sloth_feats = [
        ("The Enemy", "Clear 5 combat stages to reach The Sorbonne and defeat Sloth on any start mode."),
        ("Wide Awake", "Kill Sorbonne Sorcerers immediately on sight and carry Bust of Saint Louis (Lisbon) + Bust of Saint Elizabeth to stay safe from spell hits."),
        ("Cathar", "Defeat Sloth without buying any Lyon meats (Ham, Mutton, Sausages) or saint body-part relics (Hands, Ribcages, Hearts, Livers, Femurs, Tongues). Gems, Busts, Scales, Books, and Nails are allowed."),
        ("Truly Damned", "Continue into Endless Mode after Sloth falls and repeat the Endless Sorbonne loop twice (aided by the 24 Dec Sloth Endless HP nerf)."),
        ("The End?", "Start from Malta's bed (Sleep Mode) and defeat Sloth at the end of the 5-stage historical loop."),
        ("Secret Ending", "Forgive all 5 historical bosses on Sleep Mode, bank all 5 Scrolls on the Naples bookshelf until 'Knowledge preserved!' appears, then finish The Sorbonne."),
        ("Sorbonne Purged", "Fill every Sorbonne enemy kill requirement in the Bestiary (Memory Trolls, Sorcerers, Summoner Grunts, Sloth)."),
        ("Chronicler of Work", "Complete all Picture Book memories inside The Sorbonne (restored and fixed in the 24 Dec Winter Patch)."),
    ]
    feat_rows = "".join(
        f'<tr><td><strong>{escape(nm)}</strong></td><td><strong>{ach_by_name[nm]["percent"]:.1f}%</strong></td>'
        f'<td>{escape(ach_by_name[nm]["description"])}</td><td>{escape(tip)}</td></tr>'
        for nm, tip in sloth_feats
    )

    faqs = [
        ("How do you reach Sloth and The Sorbonne in KORRIDOR?", "Clear any 5 combat stages in a single run. Regardless of which catacomb combat door you take next, the 6th combat exit automatically sends you into The Sorbonne to fight Sloth."),
        ("Why did my 5 Scrolls disappear when I entered The Sorbonne?", "The Sorbonne automatically wipes any Scrolls still sitting in your inventory. On the Sleep Mode historical route, Stage 5 (Marseille) drops you straight into Naples—click the bookshelf behind the Naples merchant 5 times to place every Scroll, then click once more for 'Knowledge preserved!' before stepping into the next combat door."),
        ("How did the 24–25 Dec Winter Patch change Sloth and Endless Mode?", "The 24 Dec Winter Patch nerfed Sloth's HP in Endless Mode to balance negative weight shifting from multiplicative to additive fire-rate scaling, reworked Bust of Saint Francis and Saint Elizabeth, capped bullet size smaller, and remastered the Endless+1 and Endless+2+ Sorbonne tracks. The 25 Dec Hotfix fixed Endless music timing breaking past Level 8."),
        ("Can you enter Endless Mode on Sleep Mode without collecting Scrolls?", "Yes. Since the 2 December hotfix, defeating Sloth on the Sleep Mode historical route lets you enter Endless Mode even if you chose Slay or skipped the Scrolls."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR FINAL BOSS DEEP DIVE · THE SORBONNE</p>
    <h1>KORRIDOR Sloth Final Boss &amp; The Sorbonne Guide</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g["current_patch"])}</p>
    <div class="answer">
      <p><strong>Sloth Quick Answer (Winter Patch):</strong> Clear <strong>5 combat stages</strong> to enter <strong>The Sorbonne</strong>. Bank all 5 Scrolls on the <strong>Naples bookshelf</strong> first (Sorbonne wipes carried Scrolls), bring <strong>Bust of Saint Louis</strong> against Sorcerer stuns, and run <strong>Damocles Tank</strong> or <strong>Echo + Focus</strong>.</p>
      {strip}
    </div>
  </header>

  {fig("/assets/korridor/frames/sorbonne-sloth-endless.webp", "KORRIDOR final boss Sloth in The Sorbonne under heavy x88 Endless barrage with automatic Holy timer active", 960, 494, eager=True)}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#reach-sorbonne">Trigger &amp; Scrolls</a>
    <a href="#sloth-mechanics">Pendulum &amp; Adds</a>
    <a href="#best-sloth-builds">Best Builds</a>
    <a href="#sloth-achievements">Feats &amp; FAQ</a>
  </nav>

  <article class="prose">
    <section id="reach-sorbonne">
      <h2>How to Reach The Sorbonne Without Losing Your 5 Scrolls</h2>
      <div class="loadout-grid">
        <div class="loadout" id="sloth-prep-card">
          <div class="loadout-head">
            <h3>Sloth Clear &amp; Endless Prep Checklist</h3>
            <span class="pill pill-s">Stage 6 · Final Boss</span>
          </div>
          <p><strong>Entry Trigger:</strong> Automatic after 5 cleared combat stages (Standard, Descent, or Sleep Mode) · <strong>Scroll Safety:</strong> Bank 5 Scrolls in Naples before stepping out</p>
          <p><strong>Top Counters:</strong> Damocles (strikes Sloth once before pendulum phase) · Bust of Saint Louis (Stun/Slow immunity) · Bust of Saint Francis (Boss Strikes) · Bust of Saint Elizabeth (Magic/Fire/Plague)</p>
          <div class="loadout-actions">
            <a class="action-primary" href="/korridor/builds/?preset=damocles-armor-tank#weight-calc-sec">Test Damocles Tank in Calculator →</a>
            <a href="/korridor/builds/?preset=focus-echo-boss#weight-calc-sec">Test Echo Shredder in Calculator →</a>
          </div>
        </div>
      </div>
      <p>Unlike Anagni, Cluny, Toulouse, Marseille, and Inab, The Sorbonne has no fixed catacomb doorway. Instead, KORRIDOR counts your cleared combat stages: once you beat your <strong>5th combat stage</strong>, the next combat door you click transports you directly into The Sorbonne.</p>
      <div class="callout callout-danger">
        <strong>Pre-Sorbonne 5-Scroll Checklist:</strong> Entering The Sorbonne deletes any unbanked Scrolls in your inventory. On the <a href="/korridor/bosses-scrolls-ending/#secret-ending">Sleep Mode historical route</a> (Cluny → Inab → Toulouse → Anagni → Marseille), Stage 5 drops you directly into <strong>Naples</strong>. Click the bookshelf behind the Naples merchant <strong>5 times</strong> to place all Scrolls, then click it <strong>one more time</strong> until <em>"Knowledge preserved!"</em> appears before walking through the next combat door.
      </div>
      <ul>
        <li><strong>Unlock Rare Runes at the Sorbonne Altar:</strong> Each run that reaches The Sorbonne lets you interact with the corridor altar to unlock one Rare rune in fixed order (1. Echo → 2. Onde → 3. Aura → 4. Portals → 5. Shadow).</li>
        <li><strong>Sleep Mode Endless Access:</strong> Since the 2 Dec hotfix, beating Sloth on the Sleep Mode historical route unlocks Endless Mode even if you skipped the 5 Scrolls.</li>
      </ul>
    </section>

    <section id="sloth-mechanics">
      <h2>Sloth Mechanics, Pendulum Phase &amp; Sorbonne Add Threats</h2>
      <p>Most first-time Sorbonne wipes happen to elite adds or sudden stuns rather than Sloth's raw HP bar. Track all four threat types inside the arena:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Sloth boss and Sorbonne enemy counter table">
        <table>
          <thead><tr><th>Threat</th><th>Behavior in The Sorbonne</th><th>Best Counter</th></tr></thead>
          <tbody>
            <tr><td><strong>Sloth — Pendulum Phase</strong></td><td>Swings a giant corridor pendulum across lanes while pressuring movement and sustained DPS.</td><td>Keep published Weight low (&lt;50) or equip <strong>Bust of Saint Antonio</strong> for full strafe speed; <strong>Damocles</strong> triggers one automatic strike right before the pendulum phase starts.</td></tr>
            <tr><td><strong>Memory Trolls</strong></td><td>Detonate <strong>twice</strong> on death — players often step back into the second delayed blast.</td><td>Wait for both explosions to clear before reclaiming the lane, or stack 250+ flat Armor to absorb stray blast damage.</td></tr>
            <tr><td><strong>Sorcerers</strong></td><td>Fire ranged spells that stun-lock your movement and end <em>Wide Awake</em> attempts.</td><td>Focus Sorcerers down immediately and buy <strong>Bust of Saint Louis</strong> (Lisbon · Stun/Slow immunity) + <strong>Bust of Saint Elizabeth</strong> (Magic protection since 24 Dec).</td></tr>
            <tr><td><strong>Summoner Grunts</strong></td><td>Spawn waves that body-block centerline shots intended for Sloth.</td><td>Bring pierce (Silver Bullet +3 pierce, Aura, Holy Bullet) or Spread + Spread Gem so centerline damage keeps reaching Sloth.</td></tr>
          </tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/glass-cannon-sloth.webp", "KORRIDOR fight against final boss Sloth swinging the pendulum in The Sorbonne at x55 multiplier and 1188 armor", 960, 494, eager=False)}
    </section>

    <section id="winter-endless">
      <h2>24–25 Dec Winter Patch Changes to Sloth &amp; Endless Mode</h2>
      <ul>
        <li><strong>Sloth Endless HP Nerfed (24 Dec):</strong> Because negative weight switched from multiplicative to additive fire-rate scaling in the Winter Patch, TinyToad nerfed Sloth's HP in Endless Mode to keep deep loops fair.</li>
        <li><strong>Reworked Anti-Sloth Busts (24 Dec):</strong> <strong>Bust of Saint Francis</strong> now protects only against Boss Strikes, Arrows, and Lances; <strong>Bust of Saint Elizabeth</strong> now protects against Magic, Fire, and Plague plus passive regen.</li>
        <li><strong>Smaller Bullet-Size Cap &amp; 10,000/s Cap:</strong> Fire rate remains hard-capped at <strong>10,000 bullets/sec</strong> with automatic bullet packing at extreme fire rates, boss loots cap at 20/sec, and 24 Dec capped bullet size smaller so Sloth's pendulum stays readable in Endless+2.</li>
        <li><strong>Remastered Endless OST &amp; 25 Dec Hotfix:</strong> The Winter Patch added a new Endless+1 track and faster Endless+2+ Sorbonne track, and the 25 Dec Hotfix resolved Endless music timing breaking past Level 8.</li>
      </ul>
    </section>

    <section id="best-sloth-builds">
      <h2>Two Best Builds to Beat Sloth &amp; Push Endless</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Best builds for Sloth and Endless">
        <table>
          <thead><tr><th>Build Archetype</th><th>Core Runes</th><th>Why It Beats Sloth</th><th>Deep Guide &amp; Calculator</th></tr></thead>
          <tbody>
            <tr><td><strong>Damocles Armor Tank</strong></td><td>Damocles, Holy Bash, Goliath, Bloodbat</td><td>Negates Sorbonne chip hits via flat armor subtraction, strikes Sloth automatically before pendulum phase, and makes <em>Wide Awake</em> / 5-scroll clears forgiving.</td><td><a href="/korridor/damocles-build/">Damocles Guide</a> · <a href="/korridor/builds/?preset=damocles-armor-tank#weight-calc-sec">Load Preset</a></td></tr>
            <tr><td><strong>Echo + Focus + Scar Shredder</strong></td><td>Focus, Spread, Scar, Echo</td><td>Melts Sloth and Endless+2 HP bars with 0.22s Echo Gem repeats and 5× Scar Gem bursts while keeping core Weight at +30.</td><td><a href="/korridor/echo-focus-build/">Echo + Focus Guide</a> · <a href="/korridor/builds/?preset=focus-echo-boss#weight-calc-sec">Load Preset</a></td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="anti-sloth-gear">
      <h2>Best Anti-Sloth Shop Busts &amp; Survival Relics</h2>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Best shop items for Sloth boss fight">
        <table>
          <thead><tr><th>Item</th><th>Shop</th><th>Price</th><th>Current Effect (24 Dec)</th><th>Why Buy Before Sorbonne</th></tr></thead>
          <tbody>{"".join(bust_rows)}</tbody>
        </table>
      </div>
    </section>

    <section id="sloth-achievements">
      <h2>Sloth, Ending &amp; Sorbonne Achievements Checklist</h2>
      <p>Track all 8 final-boss and Sorbonne feats (live Steam rates sampled 25 Dec 2026) or filter the full <a href="/korridor/achievements/?q=Sloth#ach-filter-box">105 Achievements database</a>:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Sloth and Sorbonne Steam achievements">
        <table>
          <thead><tr><th>Achievement</th><th>Steam %</th><th>Official Condition</th><th>Reliable Clear Method</th></tr></thead>
          <tbody>{feat_rows}</tbody>
        </table>
      </div>
    </section>

    {faq_block(faqs)}
  </article>
</main>'''

    html = shell(
        BASE + "sloth-sorbonne-boss/",
        "KORRIDOR Sloth Boss Guide: The Sorbonne, Pendulum & Endless",
        "Beat Sloth in The Sorbonne in KORRIDOR: 5-stage trigger, 5-scroll wipe fix, pendulum & Memory Troll counters, 24 Dec Endless HP nerf, and best builds.",
        main,
        "/assets/korridor/frames/sorbonne-sloth-endless.webp",
        fmt="location",
    )
    return html, [q for q, _ in faqs]


def build_trust_and_404(data, items_data, ach_data, email, page_dates):
    g = data["game"]
    n_runes = len(data["runes"])
    n_items = len(items_data["items"])
    n_achs = len(ach_data["achievements"])
    n_bosses = len(data["bosses"])
    n_rooms = len(data["catacomb_rooms"])
    about_updated = page_dates.get("about", g["updated_display"])
    contact_updated = page_dates.get("contact", g["updated_display"])

    about_main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">ABOUT THIS SECTION · MEGABONK.ORG</p>
    <h1>About This KORRIDOR Guide</h1>
    <p class="byline">Updated {escape(about_updated)} · Calibrated to {escape(g["current_patch"])}</p>
  </header>
  <article class="prose">
    <section id="affiliation">
      <h2>Independent Fan Guide</h2>
      <p>This KORRIDOR section is published independently by Megabonk.org. It is not affiliated with, endorsed by, or sponsored by <strong>TinyToad</strong> or <strong>TARK</strong>. All KORRIDOR names, artwork, screenshots, and game assets remain the property of their respective owners.</p>
    </section>
    <section id="scope">
      <h2>What This Section Covers</h2>
      <ul>
        <li><a href="/korridor/builds/">Builds &amp; Mechanics</a>: 4 patch-current loadouts, a URL-shareable Rune Weight &amp; Shop Offset calculator with 5 presets, Bullet Noise rules, Armor/Holy Laser math, and Avenge vs Revenge.</li>
        <li><a href="/korridor/damocles-build/">Damocles Armor Tank Build</a>: Inab detour route, 24 Dec Damocles (+20 armor, +40% mult) scaling, Iron Nail + Venecian Scales, Avenge/Revenge conflict, and <em>Damoclès</em> achievement setup.</li>
        <li><a href="/korridor/echo-focus-build/">Echo + Focus + Scar Boss Build</a>: Sorbonne altar unlock order, Echo Gem 0.21875s trigger math, 4-cannon spread cap, and Endless DPS variants.</li>
        <li><a href="/korridor/sloth-sorbonne-boss/">Sloth Final Boss &amp; The Sorbonne</a>: 5-stage trigger &amp; scroll-wipe prevention, pendulum phase, Memory Trolls &amp; Sorcerers, 24–25 Dec Endless changes, and Sloth achievements.</li>
        <li><a href="/korridor/runes-tier-list/">Runes &amp; Unique Gems</a>: S/A/B tier rankings, all {n_runes} runes with area pools, and all {n_runes} unique gems across 7 shops with shareable <code>?param=</code> filters.</li>
        <li><a href="/korridor/items/">Shop Items</a>: All {n_items} regular relics, Nails, Busts, Scales, Eyes, Paint, food, and Sketches across 6 shops calibrated to the 24 Dec Winter Patch.</li>
        <li><a href="/korridor/catacombs-map/">Catacombs Map</a>: 6-step key chain, {n_rooms} room directions linked directly to shop filters, 4 permanent reroll bowls, Grunt Teeth, and Start vs Descent vs Sleep modes.</li>
        <li><a href="/korridor/bosses-scrolls-ending/">Bosses &amp; Scrolls</a>: All {n_bosses} bosses, Sleep Mode 5-scroll historical route, Naples bookshelf secret ending, and Endless limits.</li>
        <li><a href="/korridor/achievements/">Achievements</a>: All {n_achs} Steam achievements with live 25 Dec global percentages, both hidden unlocks, challenge setups, and Picture Book/Bestiary checklists.</li>
      </ul>
    </section>
    <section id="methodology">
      <h2>How Facts &amp; Patch Numbers Are Verified</h2>
      <p>Game facts, pricing, platform details, live achievement rates, and balance changes are verified against official Steam store APIs (AppID 3739580), TinyToad's Steam patch notes (including the 25 December 2026 Hotfix, 24 December 2026 Winter Patch, 16 December 2026 Pre-Winter Patch, 11 December 2026 Week +3 Patch, and 9 December 2026 roadmap), and cross-checked Steam Community gameplay and code-analysis guides. Published values are updated when official patches alter rune stats, shop items, or mechanics.</p>
      <p><strong>Visual assets:</strong> The hub hero image comes from the official Steam Store page for KORRIDOR (AppID 3739580). Inner-page gameplay screenshots and 64×64 HUD icons are cropped from public Steam Community gameplay captures of KORRIDOR and are used strictly for visual reference; category HUD icons are shared across related rune, shop item, gem, and achievement rows where individual unique art is not separately isolated.</p>
    </section>
    <section id="disambiguation">
      <h2>Which KORRIDOR This Guide Covers</h2>
      <p>These guides cover <strong>KORRIDOR</strong> (Steam AppID 3739580, released 18 November 2026 by TinyToad / TARK)—the 3D roguelike gates-shooter set in medieval catacombs. It is unrelated to the abstract board game <em>Quoridor</em>, the 2020 puzzle game <em>THE CORRIDOR</em>, or the transport logistics company Korridor.</p>
    </section>
  </article>
</main>'''

    contact_main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">CONTACT &amp; CORRECTIONS · MEGABONK.ORG</p>
    <h1>Contact &amp; Corrections for KORRIDOR Guides</h1>
    <p class="byline">Updated {escape(contact_updated)}</p>
  </header>
  <article class="prose">
    <section id="email">
      <h2>Report Patch Changes or Corrections</h2>
      <p>Send corrections, new patch numbers, updated shop prices, or broken-link reports for the KORRIDOR section to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>
      <ul>
        <li>Include the page URL, the affected rune, item, gem, achievement, room, or boss name, and the game version or patch date where you saw the change.</li>
        <li>For game bugs, crash logs, or Steam purchase issues, contact TinyToad directly via the Steam Community Hub or official Discord rather than this fan site.</li>
      </ul>
    </section>
  </article>
</main>'''

    e404_main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">404 · KORRIDOR SECTION</p>
    <h1>Page Not Found</h1>
  </header>
  <article class="prose">
    <p>That KORRIDOR guide URL does not exist. Start from the <a href="{BASE}">KORRIDOR Guide Home</a>, browse <a href="{BASE}builds/">Best Builds &amp; Weight</a>, open <a href="{BASE}items/">All {n_items} Shop Items</a>, or check <a href="{BASE}achievements/">All {n_achs} Achievements</a>.</p>
  </article>
</main>'''

    about_html = shell(BASE + "about/", "About This KORRIDOR Guide | Megabonk.org", "About Megabonk.org's unofficial KORRIDOR guide section, patch verification method, scope, and disambiguation.", about_main, "/assets/korridor/frames/anagni-corridor.webp", trust=True)
    contact_html = shell(BASE + "contact/", "Contact & Corrections — KORRIDOR Guides", "Contact Megabonk.org to report patch updates, rune or gem stat changes, and corrections for our KORRIDOR guides.", contact_main, "/assets/korridor/frames/anagni-corridor.webp", trust=True)
    e404_html = shell(BASE + "404", "Page Not Found | KORRIDOR Guide", "The requested KORRIDOR guide page could not be found.", e404_main, "/assets/korridor/frames/anagni-corridor.webp", trust=True, error=True)
    return about_html, contact_html, e404_html


def sync_korridor_tools_integration():
    """Keep config/integrations.json korridor-tools synced in place preserving EOL & key order."""
    ip = ROOT / "config/integrations.json"
    raw = ip.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    cfg = json.loads(raw.decode("utf-8"))
    want_pages = [
        "korridor/builds/index.html",
        "korridor/runes-tier-list/index.html",
        "korridor/items/index.html",
        "korridor/achievements/index.html",
    ]
    changed = False
    for item in cfg.get("integrations", []):
        if item.get("id") == "korridor-tools":
            for chk in item.get("checks", []):
                attrs = chk.get("attrs", {})
                if attrs.get("src") != TOOLS_JS_URL:
                    attrs["src"] = TOOLS_JS_URL
                    changed = True
            inc = item.get("include", [])
            for p in want_pages:
                if p not in inc:
                    inc.append(p)
                    changed = True
            item["include"] = inc
    if changed:
        new_text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
        ip.write_bytes(new_text.replace("\n", eol).encode("utf-8"))


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates
    seo_file = ROOT / "data/game-seo.json"
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
    seo = json.loads(raw_seo.decode("utf-8"))

    all_htmls = sorted((ROOT / "korridor").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_korridor.py (2026-12-30)."
                if qs else "No FAQPage schema applied on this page (2026-12-30)."
            ),
            "language_review": "English-only section; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    new_seo = json.dumps(seo, ensure_ascii=False, indent=2) + "\n"
    new_seo_bytes = new_seo.replace("\n", eol).encode("utf-8")
    if raw_seo != new_seo_bytes:
        seo_file.write_bytes(new_seo_bytes)

    # Apply SEO editor in a fresh subprocess so game_seo reloads updated data/game-seo.json
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, 'scripts'); from pathlib import Path; from game_seo import edit; "
            "root = Path('.').resolve(); "
            "[fp.write_text(n, encoding='utf-8', newline='\\n') for fp in sorted((root/'korridor').rglob('*.html')) "
            "if (n := edit(fp, fp.read_text(encoding='utf-8'))) != fp.read_text(encoding='utf-8')]",
        ],
        cwd=ROOT,
        check=True,
    )

    # Append indexable URLs (excluding 404.html) to pages_list.txt preserving original line endings
    pl = ROOT / "pages_list.txt"
    raw_pl = pl.read_bytes()
    eol_b = b"\r\n" if b"\r\n" in raw_pl else b"\n"
    pl_text = raw_pl.decode("utf-8")
    want_urls = [
        "https://megabonk.org/korridor/",
        "https://megabonk.org/korridor/builds/",
        "https://megabonk.org/korridor/damocles-build/",
        "https://megabonk.org/korridor/echo-focus-build/",
        "https://megabonk.org/korridor/sloth-sorbonne-boss/",
        "https://megabonk.org/korridor/runes-tier-list/",
        "https://megabonk.org/korridor/items/",
        "https://megabonk.org/korridor/catacombs-map/",
        "https://megabonk.org/korridor/bosses-scrolls-ending/",
        "https://megabonk.org/korridor/achievements/",
        "https://megabonk.org/korridor/about/",
        "https://megabonk.org/korridor/contact/",
    ]
    missing = [u for u in want_urls if u not in pl_text]
    if missing:
        prefix = b"" if raw_pl.endswith(eol_b) else eol_b
        add_bytes = prefix + eol_b.join(u.encode("utf-8") for u in missing) + eol_b
        pl.write_bytes(raw_pl + add_bytes)


def build():
    data = load_data()
    items_data = load_items_data()
    ach_data = load_achievements_data()
    page_dates = load_page_dates()
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data, items_data, ach_data, page_dates)
    builds_html, builds_qs = build_builds(data, items_data, page_dates)
    damocles_html, damocles_qs = build_damocles_page(data, items_data, ach_data, page_dates)
    echo_html, echo_qs = build_echo_focus_page(data, items_data, ach_data, page_dates)
    sloth_html, sloth_qs = build_sloth_boss_page(data, items_data, ach_data, page_dates)
    runes_html, runes_qs = build_runes_tier(data, page_dates)
    items_html, items_qs = build_items(data, items_data, page_dates)
    map_html, map_qs = build_catacombs(data, page_dates)
    boss_html, boss_qs = build_bosses(data, page_dates)
    ach_html, ach_qs = build_achievements(data, ach_data, page_dates)
    about_html, contact_html, e404_html = build_trust_and_404(data, items_data, ach_data, email, page_dates)

    outputs = [
        ("korridor/index.html", home_html, home_qs),
        ("korridor/builds/index.html", builds_html, builds_qs),
        ("korridor/damocles-build/index.html", damocles_html, damocles_qs),
        ("korridor/echo-focus-build/index.html", echo_html, echo_qs),
        ("korridor/sloth-sorbonne-boss/index.html", sloth_html, sloth_qs),
        ("korridor/runes-tier-list/index.html", runes_html, runes_qs),
        ("korridor/items/index.html", items_html, items_qs),
        ("korridor/catacombs-map/index.html", map_html, map_qs),
        ("korridor/bosses-scrolls-ending/index.html", boss_html, boss_qs),
        ("korridor/achievements/index.html", ach_html, ach_qs),
        ("korridor/about/index.html", about_html, []),
        ("korridor/contact/index.html", contact_html, []),
        ("korridor/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    # Sync nav, breadcrumbs, related guides, footer, sitemap, content-dates, NitroPay integrations via register_page.py
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "korridor", "--sync-dates"],
        check=True,
    )
    sync_korridor_tools_integration()

    # Also apply register_page footer & nav to scoped 404.html so its shell matches the section
    import register_page as rp
    m = rp.load(ROOT, "korridor")
    f404 = ROOT / "korridor/404.html"
    t404 = f404.read_text(encoding="utf-8")
    t404 = rp.re.sub(
        r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)',
        lambda x: x[1] + rp.nav_html(m, "") + x[2],
        t404,
        flags=rp.re.S,
    )
    t404 = rp.re.sub(r"<footer\b[^>]*>.*?</footer>", rp.footer_html(m), t404, flags=rp.re.S)
    f404.write_text(t404, encoding="utf-8", newline="\n")

    register_seo_and_pages_list(faq_map)
    print(f"Built {len(outputs)} KORRIDOR pages and synced manifest/SEO/pages_list/integrations.")


if __name__ == "__main__":
    build()
