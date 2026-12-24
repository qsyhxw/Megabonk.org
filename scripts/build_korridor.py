"""Build the KORRIDOR game hub, 4 core guide pages, trust pages, and 404 on Megabonk.org.

Single source of truth:
- Gameplay data: data/korridor-data.json (balance & OST baseline: Winter Patch 24 Dec 2026)
- Page manifest: data/korridor-pages.json (synced via scripts/register_page.py)
- Public contact: config/site-contact.json
"""
from html import escape
from pathlib import Path
import json
import subprocess
import sys

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = "/korridor/"
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
TOOLS_JS = '<script defer src="/assets/korridor/tools.js?v=20261216"></script>'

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


def load_data():
    return json.loads((ROOT / "data/korridor-data.json").read_text(encoding="utf-8"))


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
    extra_css = '<link rel="stylesheet" href="/assets/korridor/hub.css">' if home else ""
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
        f'<link rel="stylesheet" href="/assets/korridor/theme.css">{extra_css}'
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


def build_home(data, page_dates):
    g = data["game"]
    home_updated = page_dates.get("", g["updated_display"])
    n_runes = len(data["runes"])
    n_bosses = len(data["bosses"])
    n_rooms = len(data["catacomb_rooms"])
    n_builds = len(data["builds"])
    s_runes = [r for r in data["runes"] if r["tier"] == "S"]

    cards = [
        ("/korridor/builds/", "/assets/korridor/icons/rune-spread.webp", "Best Builds & Weight", f"{n_builds} current setups, Weight & Bullet Noise tables, and an interactive Weight calculator."),
        ("/korridor/runes-tier-list/", "/assets/korridor/icons/rune-focus.webp", f"All {n_runes} Runes & Tier List", f"S/A/B rankings and filterable {n_runes}-rune database calibrated to the 24 Dec Winter Patch."),
        ("/korridor/catacombs-map/", "/assets/korridor/icons/icon-dice.webp", "Catacombs Map & Keys", f"6-step key chain (Paris Key, Fireball, Ladder, Pipe), {n_rooms} rooms, and 4 reroll bowls."),
        ("/korridor/bosses-scrolls-ending/", "/assets/korridor/icons/rune-echo.webp", f"{n_bosses} Bosses & 5 Scrolls", "Forgive vs Slay rules, Naples bookshelf secret ending, and Sloth Endless prep."),
        ("/korridor/runes-tier-list/#unique-gems", "/assets/korridor/icons/gem-orange.webp", f"All {n_runes} Unique Gems", "Every rune gem across all 7 catacomb shops with updated 2,500g Shadow and Aura prices."),
        ("/korridor/#platforms-roadmap", "/assets/korridor/icons/icon-teeth.webp", "Platforms & 2027 Roadmap", "Steam PC, Steam Deck Playable status, Jan 2027 platform ports announcement, and free updates."),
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

    roadmap_rows = "".join(
        f'<tr><td><strong>{escape(x["window"])}</strong></td><td>{escape(x["update"])}</td><td>{escape(x["details"])}</td></tr>'
        for x in data["roadmap_2027"]
    )

    faqs = [
        ("What does Weight do in KORRIDOR?", "Weight slows both your movement speed and your fire rate. Heavy runes such as Destroyer (+180 weight), Pierce (+80), and Burst (+80) require Haste or shop speed items to avoid bogging down your dodge speed in Cluny and Sorbonne. Since the 24 Dec Winter Patch, negative weight adds to fire-rate bonuses instead of multiplying them."),
        ("What is Bullet Noise in KORRIDOR?", "Bullet Noise increases random shot spread across the corridor. The Noise rune adds +2 bullet noise and +80% fire rate for wave clearing, while Focus (-1 noise) and the Radius Gem (-1 noise) tighten shots back onto bosses."),
        ("How do you get the Ladder in KORRIDOR?", "Beat Marseille to grab the Paris Key in Naples, open Paris from Clermont to take the Fireball on the left hanging ring, use the Fireball on Lyon's left floor hatch to enter Avignon, and pick up the Ladder in the lower right beside the hanging skulls."),
        ("Should you Forgive or Slay bosses for the secret ending?", "Choose Forgive on all 5 historical bosses (Anagni, Cluny, Toulouse, Marseille, and Inab), click each dropped Scroll to pick it up manually, and place all 5 on the bookshelf behind the Naples merchant before entering The Sorbonne."),
        ("Is KORRIDOR on Mobile, Switch, PS5, or Xbox?", "No. As of 25 December 2026, KORRIDOR is Windows PC only on Steam ($7.99, with a free Demo) and rated Playable on Steam Deck. TinyToad plans to announce platform ports in January 2027."),
        ("How many permanent rerolls and Grunt Teeth can you keep?", "You can unlock 4 permanent starting reroll dice bowls across Rome, Clermont, Avignon, and Antioch (the 4th bowl was added 29 Nov) and carry up to 30 Grunt Teeth (+300 bonus starting max HP) between runs."),
        ("Does KORRIDOR have mods, Steam Workshop, or cheat codes?", "No. As of 21 December 2026, KORRIDOR has no official mod tools, Steam Workshop support, or built-in cheat menu on Steam. Third-party trainers and Cheat Engine tables exist unofficially, but modifying runs risks corrupting Steam Cloud saves or failing the stricter Leaderboard score checks introduced in the 16 Dec Pre-Winter Patch."),
    ]

    main = f'''<section class="hero-band">
  <div class="wrap hero-grid">
    <div>
      <p class="hero-kicker"><span class="kr-kicker-tag">STEAM ROGUELIKE FPS</span><span>{escape(g["current_patch"])} · Updated {escape(home_updated)}</span></p>
      <h1>KORRIDOR Guide &amp; Wiki</h1>
      <p class="hero-sub">Jump straight to 24 Dec Winter Patch builds, all {n_runes} runes and unique gems, the 6-step catacombs key chain, and the 5-scroll secret ending route.</p>
      <div class="status-strip">
        <span class="status-pill">Windows PC · {escape(g["price_usd"])}</span>
        <span class="status-pill">Steam Deck: {escape(g["steam_deck"])}</span>
        <span class="status-pill">{n_runes} Runes &amp; Gems · {n_bosses} Bosses</span>
      </div>
      <div class="hero-actions">
        <a class="btn" href="/korridor/builds/">Best Builds &amp; Calculator</a>
        <a class="btn btn-outline" href="/korridor/runes-tier-list/">All {n_runes} Runes &amp; Gems</a>
        <a class="btn btn-outline" href="{escape(g["steam_url"], quote=True)}" target="_blank" rel="noopener noreferrer">Steam Store &amp; Demo</a>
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
          <img src="/assets/korridor/frames/sorbonne-fire-burst.webp" width="960" height="540" loading="eager" alt="KORRIDOR Sorbonne corridor fire burst build clearing enemy waves">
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

  <section class="hub-section" id="meta-preview">
    <h2>Current Meta Snapshot (Winter Patch · 24 Dec 2026)</h2>
    <div class="preview-grid">
      <div class="preview-card">
        <strong>24 Dec Rune Buffs &amp; Bust Reworks</strong>
        <p><strong>Bloodlust</strong> (240% fire rate), <strong>Bloodbile</strong> (20% slow), <strong>Bloodshots</strong> (15 weight), <strong>Goliath</strong> (700 HP/stage), and <strong>Damocles</strong> (20 armor, +40% armor multiplier) were adjusted. <strong>Bust of Saint Francis</strong> now blocks only Boss Strikes, Arrows, and Lances; <strong>Bust of Saint Elizabeth</strong> now blocks Magic, Fire, and Plague plus regen.</p>
      </div>
      <div class="preview-card">
        <strong>Additive Negative Weight &amp; Sloth Endless</strong>
        <p><strong>Negative weight</strong> now stacks additively with Haste/Radius instead of multiplying fire rate (tempering early Glass Nail scaling), <strong>Sloth's Endless HP</strong> was nerfed to compensate, bullet size is capped smaller, and the remastered OST is live.</p>
      </div>
    </div>
  </section>

  <section class="hub-section" id="updates">
    <h2>Latest Updates &amp; Guide Highlights</h2>
    <ul class="updates-list">
      <li><span class="u-date">25 Dec 2026</span><br><strong>Winter Patch (24 Dec 2026):</strong> Remastered OST (plus new Endless+1 and faster Endless+2+ Sorbonne tracks), 5 rune buffs (Bloodlust 240%, Bloodbile 20% slow, Bloodshots 15 weight, Goliath 700 HP, Damocles 20 armor / +40%), additive negative-weight fire rate, Sloth Endless HP nerf, Bust of Saint Francis/Elizabeth reworks, smaller bullet-size cap, and Marseille Gold / achievement fixes. See <a href="/korridor/runes-tier-list/#dec11-changes">Patch notes</a>, <a href="/korridor/builds/#weight-noise">Weight rules</a>, and <a href="/korridor/bosses-scrolls-ending/#endless-mode">Sloth &amp; Endless</a>.</li>
      <li><span class="u-date">17 Dec 2026</span><br><strong>Pre-Winter Patch (16 Dec 2026):</strong> Fixed Destroyer Gem reducing bullets to nothing on fire, Marseille drawing, Bestiary/Explorer/Boss Kills achievements, 300g Boss drops loading tip, Russian/CJK 100g sell translation, Epiphanies pulsating lights, and Leaderboard score reporting.</li>
      <li><span class="u-date">16 Dec 2026</span><br><a href="/korridor/catacombs-map/">Catacombs Map &amp; Unlocks</a> includes all 6 key steps, Descent/Sleep starts, 30 Grunt Teeth, and the 4th Antioch reroll bowl.</li>
    </ul>
  </section>

  <section class="hub-section" id="platforms-roadmap">
    <h2>Platforms, Steam Deck &amp; 2027 Official Roadmap</h2>
    <div class="table-wrap" tabindex="0" role="region" aria-label="KORRIDOR platform availability">
      <table>
        <thead><tr><th>Platform</th><th>Status ({escape(home_updated)})</th><th>Price / Access</th><th>Key Notes</th></tr></thead>
        <tbody>
          <tr><td><strong>Windows PC (Steam)</strong></td><td>Released (18 Nov 2026)</td><td>{escape(g["price_usd"])} + Free Demo</td><td>Windows 10 21H1, 500 MB RAM, 700 MB disk. Full controller support &amp; Steam Cloud.</td></tr>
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
    <p>Join developer updates on the {ext(g["discord_url"], "official KORRIDOR Discord")} or check patch notes on {ext(g["steam_url"], "Steam")}.</p>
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


def build_builds(data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("builds", g["updated_display"])
    runes_by_name = {r["name"]: r for r in data["runes"]}
    weighted_runes = [r for r in data["runes"] if r["weight"] is not None]

    # First-screen loadout cards (F2 requirement: .loadout before first H2 + >=8 real icons/images)
    # Weight badges are computed dynamically from data["runes"] to keep builds and calculator 100% in sync.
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
        loadout_cards.append(
            f'<div class="loadout" id="build-{b["id"]}" data-published-weight="{b_core}" data-published-weight-with-gems="{b_full}">'
            f'<div class="loadout-head"><h3>{escape(b["name"])}</h3><span class="pill">{escape(b_badge)}</span></div>'
            f'<p><strong>Goal:</strong> {escape(b["goal"])}</p>'
            f'<div class="slot-row">{rune_chips}</div>'
            f'<p>{escape(b["summary"])}</p>'
            f'<p><strong>Key Gems:</strong> {gem_list}</p></div>'
        )

    calc_boxes = "".join(
        f'<label class="calc-item"><input type="checkbox" data-weight="{r["weight"]}" data-name="{escape(r["name"], quote=True)}">'
        f'{icon_img(RUNE_ICONS[r["id"]], "", 24)}<span>{escape(r["name"])} (+{r["weight"]})</span></label>'
        for r in weighted_runes
    )
    calc_boxes += (
        '<label class="calc-item"><input type="checkbox" data-weight="20" data-name="Silver Gem">'
        f'{icon_img("/assets/korridor/icons/gem-white.webp", "", 24)}<span>Silver Gem (+20)</span></label>'
    )

    detail_sections = []
    for b in data["builds"]:
        steps = "".join(f"<li>{escape(s)}</li>" for s in b["order"])
        errs = "".join(f"<li>{escape(m)}</li>" for m in b["mistakes"])
        detail_sections.append(
            f'<h3>{escape(b["name"])} — Route Order</h3><ol>{steps}</ol>'
            f'<p><strong>Common mistakes:</strong></p><ul>{errs}</ul>'
        )

    faqs = [
        ("What does Weight do in KORRIDOR?", "Weight reduces both your character movement speed and weapon fire rate. Keep total published rune weight under 60 during early runs unless you already have Haste or negative-weight shop items. Since the 24 Dec Winter Patch, negative weight adds to Haste/Radius fire-rate bonuses instead of multiplying them, curbing early Glass Nail fire-rate spikes."),
        ("How do you counter Bullet Noise?", "Pair Noise (+2 bullet noise) with Focus (-1 noise, -10% spread) or the Radius Gem (-1 noise from Constantinople). High-fire-rate spread increases are capped to prevent runs from becoming uncontrollable."),
        ("Does Laser + Portals still give double fire rate?", "No. The 11 December Week +3 Patch explicitly removed the 2× fire-rate bonus on Laser + Portals, so Endless builds now favor Echo, Scar, Silver Bullet, and Focus."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR BUILDS &amp; MECHANICS</p>
    <h1>Best KORRIDOR Builds, Weight &amp; Bullet Noise Guide</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g.get("balance_patch", g["current_patch"]))}</p>
    <div class="answer">
      <p><strong>Best all-round setup (24 Dec Winter Patch): Focus + Spread + Scar + Echo</strong> with Echo Gem, Spread Gem, and Scar Gem. Its published rune weight subtotal is <strong>{first_total}</strong> ({escape(first_breakdown)}; {len(first_unlisted)} runes have no published weight card), keeping known movement and fire-rate drag low. Pick one of the {len(data["builds"])} ready loadouts below, then sum your known weighted runes in the calculator.</p>
    </div>
  </header>

  <div class="loadout-grid">{loadout_cards[0]}</div>

  <article class="prose">
    <section id="more-builds">
      <h2>More Patch-Current Loadouts (24 Dec Winter Patch)</h2>
      <nav class="toc" aria-label="On this page">
        <strong>On this page</strong>
        <a href="#more-builds">More Loadouts</a>
        <a href="#weight-calc-sec">Weight Calculator</a>
        <a href="#weight-noise">Weight &amp; Bullet Noise</a>
        <a href="#build-routes">Stage-by-Stage Orders</a>
        <a href="#alternatives">Substitutions</a>
        <a href="#faq">FAQ</a>
      </nav>
      <div class="loadout-grid">{"".join(loadout_cards[1:])}</div>
    </section>

    <section id="weight-calc-sec">
      <h2>Interactive Rune Weight Calculator</h2>
      <p>Tick the weighted runes and Silver Gem in your current run to sum your <strong>published Weight subtotal</strong> before picking up heavy gates like Pierce (+80), Burst (+80), or Destroyer (+180). Runes without a published weight card are excluded from this subtotal—do not assume unlisted runes have zero hidden weight. Lightning uses 20 as its baseline (some early community guides list 25).</p>
      <div class="tool-box" id="weight-calc">
        <div class="calc-grid">{calc_boxes}</div>
        <div class="calc-tray" role="status" aria-live="polite">
          <div>Published Weight Subtotal: <strong id="wc-total">0</strong> · <span id="wc-status">No weighted runes selected — unlisted runes are excluded from this subtotal</span><br><small>Selected: <span id="wc-picked">None selected</span></small></div>
          <button type="button" class="btn btn-secondary" id="wc-clear">Clear selection</button>
        </div>
        <noscript><p>Enable JavaScript to sum selections interactively, or add the published weights from the table below.</p></noscript>
      </div>
    </section>

    <section id="weight-noise">
      <h2>Weight &amp; Bullet Noise Mechanics Explained</h2>
      {fig("/assets/korridor/frames/goliath-plague-build.webp", "KORRIDOR gameplay showing a giant Goliath armor build firing flaming plague barrages with 30 max Grunt Teeth and 275 armor", 960, 494, eager=False)}
      <p>Two hidden stats decide whether a high-DPS build actually survives Cluny, Marseille, and The Sorbonne:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="Weight and Bullet Noise stat rules">
        <table>
          <thead><tr><th>Stat</th><th>Exact Effect</th><th>Biggest Sources</th><th>How to Counter / Control</th></tr></thead>
          <tbody>
            <tr><td><strong>Weight</strong></td><td>Slows movement speed and reduces weapon fire rate. Since the 24 Dec Winter Patch, <strong>negative weight</strong> adds to Haste/Radius fire-rate increases instead of acting as a multiplier (tempering early Glass Nail builds).</td><td>Destroyer (+180), Pierce (+80), Burst (+80), Silver Bullet (+40), Aura (+33), Spread (+25), Strength (+20), Lightning (+20), Silver Gem (+20), Bloodshots (+15, lowered from +20 on 24 Dec), Scar (+5).</td><td>Buy negative-weight shop items to cancel drag, pair with Haste (+70% fire rate, +5% move speed), and scale damage multipliers rather than expecting multiplicative negative-weight fire rate.</td></tr>
            <tr><td><strong>Bullet Noise</strong></td><td>Adds random angular deviation to every fired bullet, widening wave coverage at the cost of boss accuracy.</td><td>Noise rune (+2 bullet noise, +80% fire rate); extreme fire rates also raise spread up to a hard cap.</td><td>Take <strong>Focus</strong> (-1 noise, -10% spread), buy <strong>Radius Gem</strong> (-1 noise in Constantinople), or buy <strong>Spread Gem</strong> (-25% side-cannon spread in Lyon).</td></tr>
            <tr><td><strong>Fire Rate &amp; Bullet Caps</strong></td><td>Fire rate is hard-capped at <strong>10,000 bullets/sec</strong> (since 11 Dec) with bullet packing, and the 24 Dec Winter Patch capped <strong>bullet size</strong> to a smaller value.</td><td>Haste, Bloodlust (+240%), Holy Fervor, Onde, Portals, Hystery, Destroyer (+1 bullet size).</td><td>Once near late Endless speeds, invest in damage multipliers (Echo, Focus, Scar, Passion) instead of extra fire-rate lag.</td></tr>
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
      <p>Need every rune's area pool and shop gem? Check our <a href="/korridor/runes-tier-list/">All {len(data["runes"])} Runes &amp; Unique Gems database</a> or plan your detour through Lisbon with the <a href="/korridor/catacombs-map/">Catacombs Map</a>.</p>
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


def build_runes_tier(data):
    g = data["game"]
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

    patch_dec24_bullets = "".join(f"<li>{escape(p)}</li>" for p in data.get("patch_dec24", []))
    patch_bullets = "".join(f"<li>{escape(p)}</li>" for p in data["patch_dec11"])
    patch_dec16_bullets = "".join(f"<li>{escape(p)}</li>" for p in data.get("patch_dec16", []))

    from collections import Counter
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

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR DATABASE · {n_runes} RUNES &amp; {n_runes} UNIQUE GEMS</p>
    <h1>KORRIDOR Rune Tier List &amp; All {n_runes} Runes</h1>
    <p class="byline">Megabonk.org · Updated {escape(g["updated_display"])} · {escape(g["current_patch"])} · Ranked for full clears &amp; Endless scaling</p>
    <div class="answer">
      <p><strong>S-Tier picks (24 Dec Winter Patch): Focus, Holy Bullet, Scar, Damocles, and Echo.</strong> Rankings combine current patch balance, published Weight cost, and boss scaling across all {n_runes} runes. Click any rune below to jump to its stats and matching Unique Gem.</p>
    </div>
  </header>

  {tier_grid_top}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#ab-tiers">A &amp; B Tiers</a>
    <a href="#all-runes">All {n_runes} Runes Table</a>
    <a href="#dec11-changes">Dec 11–24 Patch Shifts</a>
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
        </div>
        <p id="rune-count" role="status" aria-live="polite">Showing {n_runes} of {n_runes} runes</p>
      </div>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 35 KORRIDOR runes">
        <table id="runes-table">
          <thead><tr><th>Rune</th><th>Area Pool</th><th>Tier</th><th>Weight</th><th>Current Effect (24 Dec Winter Patch)</th><th>Matching Gem</th></tr></thead>
          <tbody>{"".join(rune_rows)}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/sorbonne-fire-burst.webp", "KORRIDOR Sorbonne run firing dense yellow and purple projectile barrages for over 617,000 damage at x60 multiplier", 960, 494, eager=False)}
    </section>

    <section id="dec11-changes">
      <h2>Winter Patch (24 Dec 2026) &amp; Prior December Patches</h2>
      <h3>Winter Patch (24 Dec 2026) — Rune Buffs, Weight Rework &amp; Busts</h3>
      <ul>{patch_dec24_bullets}</ul>
      <h3>Pre-Winter Patch (16 Dec 2026) — Bugfix Notes</h3>
      <ul>{patch_dec16_bullets}</ul>
      <h3>Week +3 Patch (11 Dec 2026) — Prior Balance Shifts</h3>
      <ul>{patch_bullets}</ul>
      <p><strong>Key meta takeaway:</strong> On 24 Dec, Blood builds received three direct buffs (Bloodlust 240% fire rate, Bloodbile 20% slow, Bloodshots 15 weight), Goliath jumped to +700 HP/stage, and Damocles shifted to +20 flat armor / +40% armor multiplier (scaling even better with Holy Bash). Because negative weight now stacks additively with fire-rate buffs instead of multiplying them, prioritize multiplicative damage runes (Echo, Focus, Scar) in our <a href="/korridor/builds/">updated KORRIDOR Builds</a>.</p>
    </section>

    <section id="unique-gems">
      <h2>All {n_runes} Unique Gems &amp; 7 Catacomb Shop Locations</h2>
      <p>Every rune has one matching Unique Gem sold in a fixed catacomb shop. Almost all cost <strong>2,500 Gold</strong> (Shadow Gem moved from 45 Seals to 2,500g on 30 Nov; Aura Gem moved from 1,750g to 2,500g on 1 Dec). Only <strong>Focus Gem</strong> remains 1,750 Gold. First buys to prioritize: <strong>Echo Gem, Damocles Gem, Scar Gem, Spread Gem, and Fire Gem</strong>.</p>
      <div class="tool-box">
        <div class="filter-bar">
          <label>Search gem or rune<input type="search" id="gem-search" placeholder="e.g. Echo, Damocles, Naples"></label>
          <label>Catacomb shop<select id="gem-shop">
            <option value="all">All {len(shop_counts)} shops</option>
            {shop_options}
          </select></label>
          <button type="button" class="btn btn-secondary" id="gem-reset">Reset</button>
        </div>
        <p id="gem-count" role="status" aria-live="polite">Showing {n_runes} of {n_runes} unique gems</p>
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
      <p>Priests drop common gems on death; each sells in catacomb shops for <strong>100 Gold</strong>:</p>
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


def build_catacombs(data, page_dates):
    g = data["game"]
    updated_str = page_dates.get("catacombs-map", g["updated_display"])
    keys = data["catacomb_keys"]
    rooms = data["catacomb_rooms"]
    unlocks = data["permanent_unlocks"]

    key_steps = "".join(
        f'<li><strong>{escape(k["item"])}:</strong> Find in <em>{escape(k["where"])}</em> → opens {escape(k["opens"])}</li>'
        for k in keys
    )
    room_rows = "".join(
        f'<tr><td><strong>{escape(r["room"])}</strong></td><td>{escape(r["after"])}</td><td>{escape(r["shop"])}</td><td>{escape(r["exits"])}</td><td>{escape(r["secrets"])}</td></tr>'
        for r in rooms
    )
    unlock_rows = "".join(
        f'<tr><td><strong>{escape(u["name"])}</strong></td><td>{escape(u["how"])}</td><td>{escape(u["benefit"])}</td></tr>'
        for u in unlocks
    )

    faqs = [
        ("Do keys and unlocked catacomb shortcuts reset when you die?", "No. All 4 key items (Paris Key, Fireball, Ladder, Pipe), pulled levers, Descent Mode, Sleep Mode, 4 reroll bowls, and up to 30 Grunt Teeth persist permanently across runs."),
        ("Where is the 4th permanent reroll dice bowl?", "Added in the 29 November patch, the 4th reroll bowl is in Antioch (after beating Inab): click the hanging skull with dice to the right of the Naples door."),
        ("Why does a staircase or passage not open when clicked?", "If you already hold the required key item, click the locked barrier once to open it, then click the open passage again to enter. Some open stairs are one-way exits from another room."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR PROGRESSION &amp; SECRETS</p>
    <h1>KORRIDOR Catacombs Map, Ladder &amp; Key Chain</h1>
    <p class="byline">Megabonk.org · Updated {escape(updated_str)} · {escape(g.get("balance_patch", g["current_patch"]))}</p>
    <div class="answer">
      <p><strong>Exact 6-step unlock order:</strong> Beat Marseille → take <strong>Paris Key</strong> in Naples → open Paris from Clermont → grab <strong>Fireball</strong> on Paris's left hanging ring → open Lyon's left floor hatch to Avignon → pick up the <strong>Ladder</strong> (lower right) → open Antioch's high hatch after Inab → take <strong>Pipe</strong> in Constantinople → open Lisbon's right waterfall to Malta. Every key item and lever is <strong>permanent even after death</strong>.</p>
    </div>
  </header>

  {fig("/assets/korridor/frames/anagni-corridor.webp", "KORRIDOR Anagni starting corridor before entering Rome and the 12-room catacombs network", 960, 405, eager=True)}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#key-chain">6-Step Key Chain</a>
    <a href="#room-map">{len(rooms)} Catacomb Rooms &amp; Doors</a>
    <a href="#permanent-unlocks">Permanent Unlocks &amp; 4 Rerolls</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="key-chain">
      <h2>6-Step Key Chain &amp; Shortcut Order</h2>
      <p>KORRIDOR connects <strong>6 combat stages</strong> and <strong>{len(rooms)} catacomb stops</strong> (18 rooms total). Follow this sequence once to permanently open the entire map and all 7 Unique Gem shops:</p>
      <ol>{key_steps}</ol>
      <div class="callout">
        <strong>Sorbonne stage-count rule:</strong> Clearing <strong>5 combat stages</strong> in a single run forces the next combat exit straight into The Sorbonne regardless of which door you pick. If you are still hunting keys or banking <a href="/korridor/bosses-scrolls-ending/#secret-ending">Forgive Scrolls in Naples</a>, plan your route before your 5th boss clear.
      </div>
    </section>

    <section id="room-map">
      <h2>All {len(rooms)} Catacomb Rooms, Door Directions &amp; Shops</h2>
      <p>Directions below match what you see on screen when standing inside each room:</p>
      <div class="table-wrap" tabindex="0" role="region" aria-label="All 12 KORRIDOR catacomb rooms">
        <table>
          <thead><tr><th>Room</th><th>Reached After</th><th>Shop / Function</th><th>Door Directions</th><th>Keys, Levers &amp; Secrets</th></tr></thead>
          <tbody>{room_rows}</tbody>
        </table>
      </div>
      {fig("/assets/korridor/frames/cluny-hugh-walls.webp", "KORRIDOR Cluny Undercroft boss corridor with closing walls and x33 multiplier on the path to Clermont and Paris", 960, 494, eager=False)}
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
        <strong>Do not blindly sell Grunt Teeth early:</strong> Holding 30/30 Grunt Teeth gives +300 starting max HP every run. Once capped at 30, Grunts drop 5 gold normally—only sell Teeth in a shop if you urgently need 300 gold to buy a run-defining <a href="/korridor/runes-tier-list/#unique-gems">Unique Gem</a>.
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


def build_bosses(data):
    g = data["game"]
    bosses = data["bosses"]
    boss_rows = "".join(
        f'<tr><td><strong>{escape(b["name"])}</strong></td><td>{escape(b["area"])}</td><td>{escape(b["stage_role"])}</td><td>{escape(b["forgive_scroll"])}</td><td>{escape(b["mechanics"])}<br><strong>Tip:</strong> {escape(b["tip"])}</td></tr>'
        for b in bosses
    )

    faqs = [
        ("What happens if I enter The Sorbonne while carrying Scrolls?", "Entering The Sorbonne wipes any Scrolls still in your inventory and locks you out of the Secret Ending for that run. After defeating your 5th historical boss and picking up the 5th Scroll, stop in Naples to place all 5 Scrolls on the bookshelf and trigger \"Knowledge preserved!\" before taking the next combat exit into The Sorbonne."),
        ("Why did I not get a Scroll after choosing Forgive?", "Choosing Forgive drops a physical Scroll on the floor—it does not auto-collect. You must manually click the Scroll to pick it up before leaving the room."),
        ("How do you unlock Endless Mode in KORRIDOR?", "Clear 5 combat stages to enter The Sorbonne and defeat the final boss, Sloth. Winning opens Endless scaling (hard-capped at 10,000 bullets/sec since the 11 Dec patch) and leaderboard runs."),
    ]

    main = f'''<main class="wrap" id="main">
  <header class="article-head" id="guide">
    <p class="eyebrow">KORRIDOR BOSSES &amp; SECRET ENDING</p>
    <h1>KORRIDOR Bosses, 5 Scrolls &amp; Secret Ending</h1>
    <p class="byline">Megabonk.org · Updated {escape(g["updated_display"])} · {escape(g["current_patch"])}</p>
    <div class="answer">
      <p><strong>Secret Ending rule:</strong> Defeat all <strong>5 historical bosses</strong> (Anagni, Cluny, Toulouse, Marseille, and optional Inab), choose <strong>Forgive</strong> instead of Slay, <strong>manually click each Scroll on the ground</strong>, and place all 5 on the <strong>bookshelf behind the Naples shopkeeper</strong>—then click the shelf once more for <em>"Knowledge preserved!"</em> before entering The Sorbonne.</p>
    </div>
  </header>

  {fig("/assets/korridor/frames/sorbonne-sloth-endless.webp", "KORRIDOR final boss Sloth in The Sorbonne under heavy x88 Endless barrage with automatic Holy timer active", 960, 494, eager=True)}

  <nav class="toc" aria-label="On this page">
    <strong>On this page</strong>
    <a href="#secret-ending">Forgive vs Slay &amp; 5 Scrolls</a>
    <a href="#all-bosses">All {len(bosses)} Bosses Guide</a>
    <a href="#endless-mode">Sloth &amp; Endless Mode</a>
    <a href="#faq">FAQ</a>
  </nav>

  <article class="prose">
    <section id="secret-ending">
      <h2>Forgive vs Slay &amp; The 5-Scroll Secret Ending</h2>
      <p>After defeating any of the first five regional bosses, you pick between two rewards:</p>
      <ul>
        <li><strong>Slay:</strong> Instant <strong>100 Gold</strong> for catacomb shop upgrades—useful on standard Endless/build-farming runs.</li>
        <li><strong>Forgive:</strong> Spawns a physical <strong>Scroll</strong> on the floor required for the Secret Ending.</li>
      </ul>
      <ol>
        <li><strong>Unlock the Lisbon detour first:</strong> You need access to <strong>Wastes of Inab</strong> (Bernard of Clairvaux) through Lisbon to collect all 5 unique Scrolls. Use our <a href="/korridor/catacombs-map/">Catacombs Key Chain</a> if Lisbon is still locked.</li>
        <li><strong>Follow a clean 5-boss route without repeating combat stages:</strong> Clear <strong>Anagni (1) → Cluny (2) → Toulouse (3) → Marseille (4)</strong>, then detour through <strong>Lisbon → Wastes of Inab (5)</strong> (so you reach all 5 distinct historical bosses before Stage 6).</li>
        <li><strong>Pick Forgive and click every dropped Scroll:</strong> Walking past a Scroll leaves it behind—always click it manually on the ground.</li>
        <li><strong>Bank Scrolls in Naples before taking the Sorbonne exit:</strong> After Marseille you can bank your first 4 Scrolls in Naples, or after clearing Inab (5th boss) walk from <strong>Antioch → Naples</strong>, place all 5 Scrolls on the bookshelf behind the shopkeeper, and click the shelf again until <em>"Knowledge preserved!"</em> triggers—<strong>before</strong> stepping through your next combat exit into The Sorbonne. Patches on 30 Nov and 1 Dec enforce placing all Scrolls in the library before the Secret Ending can trigger.</li>
      </ol>
      <div class="callout callout-danger">
        <strong>Warning — Sorbonne wipes carried Scrolls:</strong> After clearing 5 combat stages in one run, the next combat exit forces you into The Sorbonne and deletes any unbanked Scrolls in your inventory. Always finish banking your 5th Scroll in Naples (via Antioch after Inab) and trigger <em>"Knowledge preserved!"</em> before entering another combat door.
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
      <h2>Beating Sloth &amp; Endless Mode Rules (Winter Patch · 24 Dec)</h2>
      <ul>
        <li><strong>24 Dec Winter Patch Endless &amp; Bust updates:</strong> <strong>Sloth's HP in Endless was nerfed</strong> to compensate for negative weight switching from multiplicative to additive fire-rate scaling. <strong>Bust of Saint Francis</strong> now protects only against Boss Strikes, Arrows, and Lances; <strong>Bust of Saint Elizabeth</strong> now protects against Magic, Fire, and Plague and adds small regen (previous effects removed). Bullet size is also capped to a smaller value, and the remastered OST adds a new Endless+1 track plus a faster Sorbonne track for Endless+2+.</li>
        <li><strong>Pendulum phase &amp; Damocles:</strong> If you carry <strong>Damocles</strong> (+20 armor, +40% armor multiplier since 24 Dec), its sword strikes Sloth once right before the pendulum phase begins (and clears automatically on boss death).</li>
        <li><strong>Memory Trolls &amp; Sorcerers:</strong> Memory Trolls detonate twice—step clear after the first blast rather than relying on the old Bust of Saint Francis effect. Dodge Sorcerer casts first to avoid stun-locks.</li>
        <li><strong>Sleep Mode ending fix:</strong> Since the 2 Dec hotfix, you can still defeat Sloth and enter Endless Mode after completing the Sleep historical route even if you skipped the parchments.</li>
        <li><strong>11 Dec Endless stability limits:</strong> Fire rate is hard-capped at <strong>10,000 bullets/sec</strong> with automatic bullet packing, bosses can be looted at most 20 times per second, and leaderboards were reset on 11 Dec for the post-patch meta. See our <a href="/korridor/builds/">Best KORRIDOR Builds</a> for Endless-ready loadouts.</li>
        <li><strong>16–24 Dec achievement &amp; leaderboard fixes:</strong> The 16 Dec patch improved Leaderboard score reporting and fixed Bestiary, Explorer, and Boss Kills achievements; the 24 Dec Winter Patch additionally fixed the <em>Marseille Gold from Wheelbarrow Fleas</em> feat plus previously unobtainable achievements (Sorbonne &amp; Marseille book completion, purchasing all shop items, visiting all rooms, and more).</li>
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


def build_trust_and_404(data, email, page_dates):
    g = data["game"]
    n_runes = len(data["runes"])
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
        <li><a href="/korridor/builds/">Builds &amp; Mechanics</a>: 4 patch-current loadouts, an interactive Rune Weight calculator, and Bullet Noise rules.</li>
        <li><a href="/korridor/runes-tier-list/">Runes &amp; Unique Gems</a>: S/A/B tier rankings, all {n_runes} runes with area pools, and all {n_runes} unique gems across 7 shops.</li>
        <li><a href="/korridor/catacombs-map/">Catacombs Map</a>: 6-step key chain, {n_rooms} room directions, 4 permanent reroll bowls, Grunt Teeth, Descent Mode, and Sleep Mode.</li>
        <li><a href="/korridor/bosses-scrolls-ending/">Bosses &amp; Scrolls</a>: All {n_bosses} bosses, Forgive vs Slay rules, Naples bookshelf secret ending, and Endless limits.</li>
      </ul>
    </section>
    <section id="methodology">
      <h2>How Facts &amp; Patch Numbers Are Verified</h2>
      <p>Game facts, pricing, platform details, and balance changes are verified against official Steam store listings, TinyToad's Steam patch notes (including the 24 December 2026 Winter Patch, 16 December 2026 Pre-Winter Patch, 11 December 2026 Week +3 Patch, and 9 December 2026 roadmap), and cross-checked Steam Community gameplay guides. Published values are updated when official patches alter rune stats, gem prices, or mechanics.</p>
      <p><strong>Visual assets:</strong> The hub hero image comes from the official Steam Store page for KORRIDOR (AppID 3739580). Inner-page gameplay screenshots and 64×64 HUD icons are cropped from public Steam Community gameplay captures of KORRIDOR and are used strictly for visual reference; common category icons are shared across related rune/gem rows where individual unique art is not separately isolated.</p>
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
      <p>Send corrections, new patch numbers, updated gem prices, or broken-link reports for the KORRIDOR section to <a href="mailto:{escape(email, quote=True)}">{escape(email)}</a>.</p>
      <ul>
        <li>Include the page URL, the affected rune, gem, room, or boss name, and the game version or patch date where you saw the change.</li>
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
    <p>That KORRIDOR guide URL does not exist. Start from the <a href="{BASE}">KORRIDOR Guide Home</a>, browse <a href="{BASE}builds/">Best Builds &amp; Weight</a>, or open the <a href="{BASE}runes-tier-list/">All {n_runes} Runes &amp; Gems table</a>.</p>
  </article>
</main>'''

    about_html = shell(BASE + "about/", "About This KORRIDOR Guide | Megabonk.org", "About Megabonk.org's unofficial KORRIDOR guide section, patch verification method, scope, and disambiguation.", about_main, "/assets/korridor/frames/anagni-corridor.webp", trust=True)
    contact_html = shell(BASE + "contact/", "Contact & Corrections — KORRIDOR Guides", "Contact Megabonk.org to report patch updates, rune or gem stat changes, and corrections for our KORRIDOR guides.", contact_main, "/assets/korridor/frames/anagni-corridor.webp", trust=True)
    e404_html = shell(BASE + "404", "Page Not Found | KORRIDOR Guide", "The requested KORRIDOR guide page could not be found.", e404_main, "/assets/korridor/frames/anagni-corridor.webp", trust=True, error=True)
    return about_html, contact_html, e404_html


def patch_privacy():
    f = ROOT / "privacy-policy.html"
    s = f.read_text(encoding="utf-8")
    if 'id="korridor"' not in s:
        block = (
            '<h2 id="korridor">KORRIDOR guides and local tools</h2>'
            '<p>Updated 16 December 2026. The KORRIDOR Rune Weight calculator and rune/gem filter tables run locally in your browser. '
            'They do not store selections, transmit input, connect to Steam, or modify game saves. '
            'Ordinary KORRIDOR guide pages inherit Megabonk.org\'s existing AdSense and site-wide Umami services described above; '
            'section About, Contact, and 404 pages carry no advertising. External links to Steam and Discord connect you to those third-party services when opened.</p>'
        )
        marker = "</main>" if "</main>" in s else "</body>"
        s = s.replace(marker, block + "\n" + marker, 1)
        write_html(f, s, encoding="utf-8")


def register_seo_and_pages_list(faq_map):
    from game_seo import candidates, edit as seo_edit
    seo_file = ROOT / "data/game-seo.json"
    seo = json.loads(seo_file.read_text(encoding="utf-8"))

    all_htmls = sorted((ROOT / "korridor").rglob("*.html"))
    for fp in all_htmls:
        rel = fp.relative_to(ROOT).as_posix()
        txt = fp.read_text(encoding="utf-8")
        cands = list(candidates(txt))
        qs = [q for q in faq_map.get(rel, []) if q in cands]
        seo["pages"][rel] = {
            "questions": qs,
            "faq_review": (
                "Visible FAQ and FAQPage JSON-LD share one source in build_korridor.py (2026-12-16)."
                if qs else "No FAQPage schema applied on this page (2026-12-16)."
            ),
            "language_review": "English-only initial launch; no localized sibling pages mapped yet.",
            "reviewed_candidates": cands,
        }
    raw_seo = seo_file.read_bytes()
    eol = "\r\n" if b"\r\n" in raw_seo else "\n"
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
    eol = b"\r\n" if b"\r\n" in raw_pl else b"\n"
    pl_text = raw_pl.decode("utf-8")
    want_urls = [
        "https://megabonk.org/korridor/",
        "https://megabonk.org/korridor/builds/",
        "https://megabonk.org/korridor/runes-tier-list/",
        "https://megabonk.org/korridor/catacombs-map/",
        "https://megabonk.org/korridor/bosses-scrolls-ending/",
        "https://megabonk.org/korridor/about/",
        "https://megabonk.org/korridor/contact/",
    ]
    missing = [u for u in want_urls if u not in pl_text]
    if missing:
        prefix = b"" if raw_pl.endswith(eol) else eol
        add_bytes = prefix + eol.join(u.encode("utf-8") for u in missing) + eol
        pl.write_bytes(raw_pl + add_bytes)


def build():
    data = load_data()
    page_dates = load_page_dates()
    email = load_contact_email()
    faq_map = {}

    home_html, home_qs = build_home(data, page_dates)
    builds_html, builds_qs = build_builds(data, page_dates)
    runes_html, runes_qs = build_runes_tier(data)
    map_html, map_qs = build_catacombs(data, page_dates)
    boss_html, boss_qs = build_bosses(data)
    about_html, contact_html, e404_html = build_trust_and_404(data, email, page_dates)

    outputs = [
        ("korridor/index.html", home_html, home_qs),
        ("korridor/builds/index.html", builds_html, builds_qs),
        ("korridor/runes-tier-list/index.html", runes_html, runes_qs),
        ("korridor/catacombs-map/index.html", map_html, map_qs),
        ("korridor/bosses-scrolls-ending/index.html", boss_html, boss_qs),
        ("korridor/about/index.html", about_html, []),
        ("korridor/contact/index.html", contact_html, []),
        ("korridor/404.html", e404_html, []),
    ]
    for rel, html, qs in outputs:
        fp = ROOT / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        write_html(fp, html, encoding="utf-8")
        faq_map[rel] = qs

    patch_privacy()

    # Sync nav, breadcrumbs, related guides, footer, sitemap, content-dates, integrations via register_page.py
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "register_page.py"), str(ROOT), "korridor"],
        check=True,
    )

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
    print(f"Built {len(outputs)} KORRIDOR pages and synced manifest/SEO/pages_list.")


if __name__ == "__main__":
    build()
