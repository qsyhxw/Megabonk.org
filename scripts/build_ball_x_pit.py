"""Rebuild the independent Ball x Pit hub. No expectation configuration is generated."""
from site_analytics import write_html
from pathlib import Path
from html import escape as e
from urllib.parse import quote
import json, re
from ball_x_pit_data import SOURCES, BALLS, ITEMS, CHARACTERS
from ball_x_pit_content import pages, table, paras, items, action_strip, evo_url, passive_url, new_evo_url, char_url, combo_url, layout_url
from guide_images import decorate

ROOT = Path(__file__).resolve().parents[1]
P = '/ball-x-pit/'
BASE = 'https://megabonk.org'
DATE = '2027-01-02'
HOME_DATE = '2 January 2027'
ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
NAV = [('Start here', 'beginners-guide/'), ('Evolutions', 'evolutions/'), ('Builds', 'builds/'), ('Progress', 'trophy-guide/')]

def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def ext(url, label):
    return f'<a href="{e(url, quote=True)}" target="_blank" rel="noopener noreferrer">{e(label)} ↗</a>'

def shell(path, title, desc, body, ordinary=False, tool=False, error=False, og_image=None):
    """全站外壳：theme.css 全部页面，hub.css 仅首页；导航/页脚由 register_page.py 按页面清单覆盖。"""
    nav = ''.join(f'<a href="{P + u}"' + (' aria-current="page"' if path == P + u else '') + '>' + l + '</a>' for l, u in NAV) + '<a href="/#more-games">More games</a>'
    hub = path == P
    FORMATS = {
        '': 'hub',
        'best-character-combinations/': 'build',
        'cohabitants-build/': 'build',
        'sisyphus-empty-nester-build/': 'build',
        'bosses/': 'location',
        'beginners-guide/': 'other',
        'evolutions/': 'other',
        'new-evolutions/': 'other',
        'passive-evolutions/': 'other',
        'builds/': 'other',
        'character-tier-list/': 'other',
        'characters/': 'other',
        'ghostly-shield/': 'other',
        'trophy-guide/': 'other',
        'risen-ballbylon/': 'other',
        'base-layout/': 'other',
        'new-game-plus/': 'other',
    }
    key = path[len(P):] if path.startswith(P) else ''
    fmt = f' data-format="{FORMATS[key]}"' if (ordinary and key in FORMATS) else ''
    og_tag = f'<meta property="og:image" content="{BASE}{og_image}">' if og_image else ''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc, quote=True)}"><link rel="canonical" href="{BASE + path}">
{ADS if ordinary else ''}{'<meta name="robots" content="noindex,follow">' if error else ''}
<link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/ball-x-pit/theme.css">{'<link rel="stylesheet" href="/assets/ball-x-pit/hub.css">' if hub else ''}
<meta property="og:type" content="{'website' if path == P else 'article'}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc, quote=True)}"><meta property="og:url" content="{BASE + path}">
{og_tag}
{'<script defer src="/assets/ball-x-pit/tool.js"></script>' if tool else ''}</head><body class="bxp-theme guide-layout {'bxp-hub' if hub else 'bxp-guide'}"{fmt} data-v320="1"><a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="{P}"><img src="/assets/ball-x-pit/logo.svg" width="44" height="44" alt=""><span>BALL x PIT<small>Recipes · Builds · Bosses</small></span></a><nav class="desktop-nav" aria-label="Main navigation">{nav}</nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details></div></header>
<main class="wrap" id="main">{body}</main><footer class="site-footer"></footer></body></html>'''

def recipe_table(data, pickable=True):
    rows = []
    for r in data:
        name_cell = f'<strong>{e(r["name"])}</strong>'
        if pickable:
            name_cell += f' <button type="button" class="pick-btn" data-pick-target="{e(r["name"], quote=True)}" data-pick-set="{e(r["version"], quote=True)}">Plan</button>'
        ing = e(' + '.join(r['inputs'])) + (' <small>Also: ' + e(' or '.join(' + '.join(a) for a in r['alternatives'])) + '</small>' if r['alternatives'] else '')
        rows.append([name_cell, ing, e(r['version'])])
    return table(['Evolution', 'Ingredients', 'Set'], rows)

def planner(data, kind, added=False):
    names = sorted({x for r in data for x in [r['name']] + r['inputs']}, key=str.casefold)
    opts = '<option value="">Nothing selected</option>' + ''.join(f'<option>{e(x)}</option>' for x in names)
    targets = '<option value="">Choose an evolution</option>' + ''.join(f'<option>{e(r["name"])}</option>' for r in sorted(data, key=lambda x: x['name']) if not added or r['version'] != 'Base')
    set_opts = '<option>All</option>' + ('' if added else '<option>Base</option>') + '<option>Regal</option><option>Shadow</option><option>Naturalist</option><option>Risen Ballbylon</option>'
    return f'''<div class="tool" data-planner><p class="eyebrow">{kind} recipe workbench · URL shareable</p><div class="tool-fields"><label>Target evolution<select id="target">{targets}</select></label><label>Update set<select id="version">{set_opts}</select></label></div>
<fieldset><legend>Already carrying (optional; one entry per actual item)</legend><div class="owned-fields">{''.join(f'<label>Carried {i}<select class="owned">{opts}</select></label>' for i in range(1, 6))}</div></fieldset>
<div class="tool-actions"><span id="route-selection">Choose a target</span><button type="button" class="button" id="view-route" disabled>Open modal route</button><button type="button" id="share-route" disabled>Copy share link</button><button type="button" id="clear-route">Clear selections</button></div>
<p id="route-status" role="status" aria-live="polite">Choose a target to plan a route.</p><p id="share-status" class="share-status" role="status" aria-live="polite"></p>
<div id="inline-route-output" class="inline-route" hidden></div>
<p class="meta">Uses the first listed recipe, keeps duplicate ingredients, and stops at carried items. Share links encode your selections in the URL with zero account or cloud storage.</p>
<dialog id="route-dialog" aria-labelledby="route-title"><button type="button" id="route-close" autofocus>Close route</button><h2 id="route-title">Ingredient route</h2><div id="route-output"></div></dialog><script type="application/json" id="recipe-data">{json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')}</script><noscript>JavaScript is optional: all recipes are listed in the table below.</noscript></div>'''

def char_filter_table():
    GUIDE_LINK = {
        'The Cohabitants': (f'{P}cohabitants-build/', 'Cohabitants build →'),
        'The Makeshift Sisyphus': (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester →'),
        'The Empty Nester': (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester →'),
        'The Embedded': (f'{P}builds/?hero=embedded', 'Embedded crit build →'),
        'The Hoary Hoarder': (f'{P}builds/?hero=hoary-hoarder', '8-passive build →'),
        'The Ballbearer': (f'{P}builds/?hero=ballbearer', 'Deep ball-chain build →'),
        'The Flagellant': (f'{P}cohabitants-build/', 'Cohabitants + Flagellant →'),
        'The Sentinel': (f'{P}base-layout/#crystal-setup', 'Guard House Crystal setup →'),
    }
    rows = []
    for n, h, v in CHARACTERS:
        s = slug(n)
        g_href, g_label = GUIDE_LINK.get(n, (f'{P}builds/', 'Builds & combos →'))
        rows.append(
            f'<tr data-slug="{s}" data-release="{e(v, quote=True)}">'
            f'<td><strong>{e(n)}</strong></td><td>{e(h)}</td><td>{e(v)}</td>'
            f'<td><a href="{e(g_href, quote=True)}">{e(g_label)}</a></td></tr>'
        )
    empty = '<tr data-empty hidden><td colspan="4">No characters match that filter. Reset filters or try another house or release set.</td></tr>'
    return (
        '<div class="filter-bar" data-char-filter>'
        '<div class="filter-field"><label for="char-search">Search hero or house</label><input id="char-search" type="search" placeholder="e.g. Sentinel, Cozy Home, Crystal"></div>'
        '<div class="filter-field"><label for="char-release">Release set</label><select id="char-release"><option value="All">All (30)</option><option value="Base">Base (16)</option><option value="Regal">Regal (2)</option><option value="Shadow">Shadow (2)</option><option value="Naturalist">Naturalist (2)</option><option value="Risen Ballbylon">Risen Ballbylon (8)</option></select></div>'
        '<button type="button" id="char-share">Copy filter link</button>'
        '<button type="button" id="char-reset">Reset</button>'
        '</div>'
        '<div class="filter-meta"><strong id="char-count" role="status" aria-live="polite">Showing 30 of 30 characters.</strong><span id="char-share-status" class="share-status" role="status" aria-live="polite"></span></div>'
        '<div class="table-wrap"><table id="char-table"><thead><tr><th scope="col">Character</th><th scope="col">House / blueprint</th><th scope="col">Release</th><th scope="col">Build / guide</th></tr></thead><tbody>'
        + ''.join(rows) + empty + '</tbody></table></div>'
    )

def build_filter_cards():
    CARDS = [
        ('The Cohabitants + Flagellant (Mirrored Swarm)', f'{P}cohabitants-build/',
         'aoe,sustain', 'cohabitants,the-cohabitants,flagellant,the-flagellant',
         ['Single-Hero Guide', 'Swarm', 'Sustain'],
         'Doubles projectile volume via mirrored shots. Turn starter Brood Mother into Maggot, add Soul Sucker + Hemorrhage, and stack Cornucopia for relentless screen coverage.',
         [(f'{P}cohabitants-build/', 'Full Cohabitants guide →'), (evo_url('Maggot', carried=['Brood Mother']), 'Plan Maggot →')]),
        ('Makeshift Sisyphus + Empty Nester (4x AoE Nuke)', f'{P}sisyphus-empty-nester-build/',
         'aoe,dlc', 'sisyphus,makeshift-sisyphus,empty-nester,the-empty-nester',
         ['Dual-Hero Guide', '4x AoE', 'Fast 9 / NG+'],
         'Zero baby balls, 4x AoE & status scaling, and rapid special-ball bursts. Open with Magma, scale into Nuclear Bomb + Sun, or pivot into Mudslide/Tsunami in Risen Ballbylon.',
         [(f'{P}sisyphus-empty-nester-build/', 'Full Sisyphus + Empty Nester guide →'), (evo_url('Nuclear Bomb', carried=['Burn', 'Earthquake']), 'Plan Nuclear Bomb →')]),
        ('The Sentinel + The Shade (Risen Backstab Crit)', f'{P}best-character-combinations/?hero=sentinel',
         'aoe,dlc', 'sentinel,the-sentinel,shade,the-shade',
         ['Risen DLC', '360° Aim', 'Backstab Crit'],
         'Sentinel aims 360 degrees to strike behind shields while Shade supplies rear critical hits. Evolve Misfortune (Force + Dark), Assassin, and Sniper for sky bosses.',
         [(evo_url('Misfortune', set_name='Risen Ballbylon'), 'Plan Misfortune →'), (f'{P}best-character-combinations/', 'All 10 duos →')]),
        ('The Ballbearer + Spendthrift / Embedded (Double-Slot Volley)', combo_url(hero='ballbearer', anchor='ballbearer-partners'),
         'farming,aoe', 'ballbearer,the-ballbearer,ball-bearer,spendthrift,the-spendthrift,embedded,sisyphus',
         ['Double Ball Slots', 'No Passives', 'Naturalist'],
         'Ballbearer doubles ball slots with zero passives. Pair with Spendthrift to fire every evolution in one volley, Embedded for universal pierce, or Sisyphus for 4x AoE; bring Vampire Lord or Nosferatu for healing.',
         [(combo_url(hero='ballbearer', anchor='ballbearer-partners'), 'Best Ballbearer partners →'), (evo_url('Nosferatu'), 'Plan Nosferatu →')]),
        ('The Embedded + The Shade (Piercing Crit)', f'{P}builds/#pairs',
         'aoe,early', 'embedded,the-embedded,shade,the-shade',
         ['Piercing', 'High Crit', 'Base Game'],
         'Embedded pierces every enemy with Poison starter while Shade boosts crit rate. Evolve Noxious (Poison + Dark) + Radiation Beam and equip Silver Bullet + Ghostly Corset.',
         [(evo_url('Noxious', carried=['Poison']), 'Plan Noxious →'), (char_url(character='the-embedded'), 'Embedded unlock →')]),
        ('The Physicist + The Repentant (Easy Bounce Clear)', f'{P}best-character-combinations/?hero=physicist',
         'early,aoe', 'physicist,the-physicist,repentant,the-repentant',
         ['Beginner Friendly', 'Bounce Scaling', 'Low RNG'],
         'Combines high bounce speed with Repentant’s compounding wall-bounce damage bonus for steady clears across every base stage without chasing long evolution chains.',
         [(f'{P}best-character-combinations/', 'Compare all duos →'), (evo_url('Magma'), 'Plan Magma →')]),
        ('The Hoary Hoarder + Flagellant (8-Passive Army)', f'{P}builds/#pairs',
         'farming,sustain', 'hoary-hoarder,the-hoary-hoarder,flagellant',
         ['8 Passives', 'Encyclopedia', 'Naturalist'],
         'Only 2 ball slots, so lock in Maggot or Inferno/Storm and turn all 8 passive slots into stacked evolutions (Cornucopia, Soul Reaver, Ardent Tire, Inglorious Hammer). Never pair with Ballbearer.',
         [(passive_url('Cornucopia'), 'Plan Cornucopia →'), (char_url(character='the-hoary-hoarder'), 'Hoary Hoarder unlock →')]),
        ('Early Clear Starter (Warrior · Bomb / Magma)', f'{P}beginners-guide/',
         'early', 'warrior,the-warrior,itchy-finger',
         ['Beginner Friendly', 'Short Recipe'],
         'Finish Bomb (Burn + Iron) or Magma (Burn + Earthquake) before Skeleton King, then extend Bomb + Poison into Nuclear Bomb once you have spare rerolls.',
         [(evo_url('Bomb'), 'Plan Bomb →'), (evo_url('Magma'), 'Plan Magma →')]),
    ]
    total = len(CARDS)
    card_html = []
    for title, href, roles, heroes, pills, desc, links in CARDS:
        pill_html = ''.join(f'<span class="pill">{e(x)}</span>' for x in pills)
        link_html = ''.join(f'<a href="{e(u, quote=True)}">{e(lbl)}</a>' for u, lbl in links)
        card_html.append(
            f'<div class="build-card" data-role="{roles}" data-heroes="{heroes}">'
            f'<div class="card-tags">{pill_html}</div>'
            f'<h3><a href="{e(href, quote=True)}">{e(title)}</a></h3>'
            f'<p>{e(desc)}</p><div class="card-links">{link_html}</div></div>'
        )
    return (
        '<div class="filter-bar" data-build-filter>'
        '<div class="filter-field"><label for="build-search">Filter by hero, ball, or goal</label><input id="build-search" type="search" placeholder="e.g. Ballbearer, Sentinel, Maggot"></div>'
        f'<div class="filter-field"><label for="build-role">Build role</label><select id="build-role"><option value="all">All builds ({total})</option><option value="early">Early clear &amp; starter</option><option value="aoe">AoE &amp; boss clear</option><option value="sustain">Sustain &amp; swarm</option><option value="farming">Recipe / encyclopedia hunting</option><option value="dlc">Risen Ballbylon &amp; Fast 9</option></select></div>'
        '<button type="button" id="build-share">Copy filter link</button>'
        '<button type="button" id="build-reset">Reset</button>'
        '</div>'
        f'<div class="filter-meta"><strong id="build-count" role="status" aria-live="polite">Showing {total} of {total} featured builds.</strong><span id="build-share-status" class="share-status" role="status" aria-live="polite"></span></div>'
        '<div class="build-cards">' + ''.join(card_html) + '</div>'
        f'<p id="build-empty" class="meta" hidden>No featured builds match that filter. Click Reset to view all {total} setups.</p>'
    )

def duo_finder_cards():
    DUOS = [
        ('Makeshift Sisyphus + The Empty Nester', f'{P}sisyphus-empty-nester-build/',
         'fast9,aoe,dlc', 'sisyphus,makeshift-sisyphus,the-makeshift-sisyphus,empty-nester,the-empty-nester',
         ['S-Tier', 'Fast 9 & NG+', '4x AoE'],
         'Zero baby-ball clutter plus 4x AoE and status multipliers. Open with Magma, scale into Nuclear Bomb + Sun, and pivot into Mudslide or Tsunami in Risen Ballbylon.',
         [(f'{P}sisyphus-empty-nester-build/', 'Full duo guide →'), (evo_url('Nuclear Bomb', carried=['Burn', 'Earthquake']), 'Plan Nuclear Bomb →')]),
        ('The Cohabitants + The Flagellant', f'{P}cohabitants-build/',
         'swarm,sustain,fast9', 'cohabitants,the-cohabitants,flagellant,the-flagellant',
         ['S-Tier', 'Swarm', 'Sustain'],
         'Mirrored twin volleys double hit volume while Flagellant extends bounce loops. Build Maggot + Soul Sucker + Hemorrhage and reserve two passive slots for Cornucopia.',
         [(f'{P}cohabitants-build/', 'Full Cohabitants guide →'), (evo_url('Maggot', carried=['Brood Mother']), 'Plan Maggot →')]),
        ('The Sentinel + The Shade', '#combo-table',
         'crit,dlc', 'sentinel,the-sentinel,shade,the-shade',
         ['A-Tier', 'Risen DLC', 'Backstab Crit'],
         'Sentinel’s 360-degree aim lets you fire from behind frontal shields while Shade amplifies rear critical hits. Prioritize Misfortune (Force + Dark), Assassin, and Sniper.',
         [(evo_url('Misfortune', set_name='Risen Ballbylon'), 'Plan Misfortune →'), (char_url(character='the-sentinel'), 'Sentinel unlock →')]),
        ('The Ballbearer + The Spendthrift', '#ballbearer-partners',
         'ballbearer,aoe', 'ballbearer,the-ballbearer,ball-bearer,spendthrift,the-spendthrift',
         ['A-Tier', 'Ballbearer #1', 'Full Volley'],
         'Spendthrift launches Ballbearer’s entire doubled ball arsenal in one simultaneous volley. Add Vampire Lord or Nosferatu early since Ballbearer has zero passive slots.',
         [(evo_url('Nosferatu'), 'Plan Nosferatu →'), (evo_url('Satan'), 'Plan Satan →')]),
        ('The Ballbearer + The Embedded', '#ballbearer-partners',
         'ballbearer,crit', 'ballbearer,the-ballbearer,ball-bearer,embedded,the-embedded',
         ['A-Tier', 'Ballbearer #2', 'Full Pierce'],
         'Embedded’s universal enemy piercing compensates for losing Ghostly Corset on Ballbearer, keeping crowded lanes open while Noxious and Soul Sucker sustain your run.',
         [(evo_url('Noxious', carried=['Poison']), 'Plan Noxious →'), (evo_url('Soul Sucker'), 'Plan Soul Sucker →')]),
        ('The Embedded + The Shade', '#combo-table',
         'crit,easy', 'embedded,the-embedded,shade,the-shade',
         ['A-Tier', 'Piercing Crit', 'Base Game'],
         'Embedded prevents Shade’s rear shots from snagging on front-line enemies. Evolve Noxious + Radiation Beam and stack Silver Bullet + Ghostly Corset.',
         [(evo_url('Noxious', carried=['Poison']), 'Plan Noxious →'), (evo_url('Radiation Beam'), 'Plan Radiation Beam →')]),
        ('The Physicist + The Repentant', '#combo-table',
         'easy', 'physicist,the-physicist,repentant,the-repentant',
         ['A-Tier', 'Easy Clear', 'Low RNG'],
         'High-velocity rebounds continuously stack Repentant’s wall-bounce damage bonus, giving smooth clears across all 8 base stages even with short two-ball evolutions.',
         [(evo_url('Magma'), 'Plan Magma →'), (evo_url('Bomb'), 'Plan Bomb →')]),
        ('The Itchy Finger + The Shieldbearer', '#combo-table',
         'swarm,easy', 'itchy-finger,the-itchy-finger,shieldbearer,the-shieldbearer',
         ['A-Tier', 'Rapid Bounce', 'High Fire Rate'],
         'Itchy Finger floods the pit with fast volleys that Shieldbearer rebounds and amplifies, turning narrow corridors into rapid Bleed and Hemorrhage grinders.',
         [(evo_url('Hemorrhage'), 'Plan Hemorrhage →'), (evo_url('Storm'), 'Plan Storm →')]),
        ('Makeshift Sisyphus + The Juggler', '#combo-table',
         'aoe,easy', 'sisyphus,makeshift-sisyphus,juggler,the-juggler',
         ['A-Tier', '4x AoE Alt', 'Earthquake + Lightning'],
         'The best 4x AoE pairing before unlocking Empty Nester: Earthquake and Lightning starters transition smoothly into Overgrowth, Flash, and Magma.',
         [(evo_url('Overgrowth', carried=['Earthquake']), 'Plan Overgrowth →'), (evo_url('Flash'), 'Plan Flash →')]),
        ('The Shieldbearer + The Tunneler', '#combo-table',
         'sustain,fast9', 'shieldbearer,the-shieldbearer,tunneler,the-tunneler',
         ['A-Tier', 'Endless Safe', 'High HP'],
         'Combines Shieldbearer’s durability, magnet pickup, and catch-amplified damage with Tunneler’s sustained multi-hit pressure for forgiving Endless farming.',
         [(evo_url('Nuclear Bomb'), 'Plan Nuclear Bomb →'), (evo_url('Nosferatu'), 'Plan Nosferatu →')]),
    ]
    total = len(DUOS)
    card_html = []
    for title, href, goals, heroes, pills, desc, links in DUOS:
        pill_html = ''.join(f'<span class="pill">{e(x)}</span>' for x in pills)
        link_html = ''.join(f'<a href="{e(u, quote=True)}">{e(lbl)}</a>' for u, lbl in links)
        card_html.append(
            f'<div class="build-card" data-duo-goals="{goals}" data-heroes="{heroes}">'
            f'<div class="card-tags">{pill_html}</div>'
            f'<h3><a href="{e(href, quote=True)}">{e(title)}</a></h3>'
            f'<p>{e(desc)}</p><div class="card-links">{link_html}</div></div>'
        )
    chips = (
        '<div class="chip-row" aria-label="Quick duo presets">'
        '<button type="button" class="chip-btn" data-duo-chip data-duo-hero="ballbearer" aria-pressed="false">Ballbearer Partners</button>'
        '<button type="button" class="chip-btn" data-duo-chip data-duo-goal="fast9" aria-pressed="false">Fast 9 &amp; NG+</button>'
        '<button type="button" class="chip-btn" data-duo-chip data-duo-goal="dlc" aria-pressed="false">Risen Ballbylon DLC</button>'
        '<button type="button" class="chip-btn" data-duo-chip data-duo-goal="easy" aria-pressed="false">Easy Base Clears</button>'
        '</div>'
    )
    return (
        chips
        + '<div class="filter-bar" data-duo-filter>'
        '<div class="filter-field"><label for="duo-search">Search hero or evolution</label><input id="duo-search" type="search" placeholder="e.g. Ballbearer, Sentinel, Spendthrift"></div>'
        f'<div class="filter-field"><label for="duo-goal">Playstyle / goal</label><select id="duo-goal"><option value="all">All combinations ({total})</option><option value="fast9">Fast 9 &amp; NG+ clears</option><option value="swarm">Swarm &amp; rapid fire</option><option value="sustain">Sustain &amp; Endless</option><option value="crit">Crit &amp; backstab</option><option value="ballbearer">Ballbearer best partners</option><option value="easy">Easy / forgiving clears</option><option value="dlc">Risen Ballbylon DLC</option></select></div>'
        '<button type="button" id="duo-share">Copy filter link</button>'
        '<button type="button" id="duo-reset">Reset</button>'
        '</div>'
        f'<div class="filter-meta"><strong id="duo-count" role="status" aria-live="polite">Showing {total} of {total} character combinations.</strong><span id="duo-share-status" class="share-status" role="status" aria-live="polite"></span></div>'
        '<div class="build-cards">' + ''.join(card_html) + '</div>'
        f'<p id="duo-empty" class="meta" hidden>No character combinations match that filter. Click Reset to see all {total} pairings.</p>'
    )

def risen_ball_table():
    risen = [r for r in BALLS if r['version'] == 'Risen Ballbylon']
    def family_of(r):
        for fam in ('Beast', 'Force', 'Water', 'Wood'):
            if fam in r['inputs']:
                return fam
        return 'Risen'
    rows = []
    for r in risen:
        name_cell = f'<strong>{e(r["name"])}</strong> <button type="button" class="pick-btn" data-pick-target="{e(r["name"], quote=True)}" data-pick-set="Risen Ballbylon">Plan</button>'
        ing = e(' + '.join(r['inputs'])) + (' <small>Also: ' + e(' or '.join(' + '.join(a) for a in r['alternatives'])) + '</small>' if r['alternatives'] else '')
        rows.append([e(family_of(r)), name_cell, ing])
    return table(['Base line', f'Risen Ballbylon evolution ({len(risen)})', 'Ingredients'], rows)

def layout_switcher():
    PRESETS = [
        ('gold', 'Gold Mine Horseshoe', 'Best for rapid Gold bursts & Market swaps',
         'Place 3 Gold Mines left, 3 right, and 1 across the back directly in front of the lift exit to trap Harvest ricochets in a tight U-pocket.',
         [('Lift Exit Pocket', '7 Gold Mines in a 3-3-1 inverted U directly outside the lift; zero empty tiles inside.'),
          ('Worker Assignment', 'Temporarily pull workers off Stone/Wood and stack them into Gold Mines before launching Harvest.'),
          ('Cost Reset Loop', 'When extra Harvest fees spike, enter any pit stage and die immediately to reset costs back to base.')]),
        ('endgame', 'Endgame Zero-Waste Grid', 'Best for maxed town + Capitolium / Grand Museum scaling',
         'Eliminate dead air across the entire grid by pairing a central Veteran’s Hut XP ring with infinite-builder stat clusters and outer production walls.',
         [('Center: XP Housing Ring', 'Center Veteran’s Hut so every character house gets the +30% XP aura; leave an edge gap for DLC houses.'),
          ('Core: Infinite Builders', 'Group Capitolium, Grand Museum, Hospital, Wagon Factory, and Guilds beside Iron Fortress & Captain’s Quarters.'),
          ('Outer Walls: Harvesters', 'Line outer cliffs with Stone Quarries, Lumbermills, and Wheat Farms in tight mazes so workers never waste bounces.')]),
        ('crystal', 'Risen Crystal District', 'Best for automated Risen Ballbylon Crystal farming',
         'Stop Crystal Monoliths from shattering while harvesting automatically every 10 minutes and multiplying total Crystal yield.',
         [('4-Tile Safe Core', 'Place every Crystal Monolith within 4 tiles of Sentinel’s Guard House so harvesting never breaks them.'),
          ('Auto-Harvest & Regrow', 'Cluster Chiseled Dwelling (auto-harvest every 10 min) + Unwalled Garden (+45% regrowth) next to the monoliths.'),
          ('Yield Multiplier', 'Keep Disheveled Studio (+10% global Crystals) active and funnel bounce lanes through Crystal Caverns (50% chance/bounce).')]),
        ('early', 'Early-Game Lift Funnel', 'Best for Stages 1–4 & fast house construction',
         'Prioritize finishing blueprints and solving the early Stone bottleneck instead of building decorative layouts.',
         [('Construction Funnel', 'Drop every unfinished character house directly outside the lift so Harvest bounces fill the build meter fast.'),
          ('Stone & Wheat Maze', 'Weave Wheat Fields into a tight Stone Quarry aisle right behind the funnel to avoid mid-game Stone stalls.'),
          ('Upgrade Signal', 'Focus Workers Guild capacity first; blue outlines mean affordable upgrades, red means short on materials.')]),
    ]
    btns = ''.join(
        f'<button type="button" class="chip-btn" data-layout-preset="{pid}" aria-pressed="{"true" if idx == 0 else "false"}">{e(label)}</button>'
        for idx, (pid, label, _, _, _) in enumerate(PRESETS)
    )
    panels = []
    for idx, (pid, label, sub, summary, zones) in enumerate(PRESETS):
        zhtml = ''.join(f'<div class="zone-box"><strong>{e(zk)}</strong><p>{e(zv)}</p></div>' for zk, zv in zones)
        hid = '' if idx == 0 else ' hidden'
        panels.append(
            f'<div class="layout-panel" data-layout-panel="{pid}"{hid}>'
            f'<p class="eyebrow">{e(sub)}</p><h3>{e(label)}</h3><p>{e(summary)}</p>'
            f'<div class="layout-zones">{zhtml}</div></div>'
        )
    return (
        '<div class="tool" data-layout-switcher>'
        '<p class="eyebrow">Optimal base layout presets · URL shareable</p>'
        f'<div class="chip-row" role="group" aria-label="Base layout presets">{btns}</div>'
        '<div class="tool-actions"><button type="button" id="layout-share">Copy layout link</button>'
        '<span id="layout-share-status" class="share-status" role="status" aria-live="polite"></span></div>'
        + ''.join(panels)
        + '<p class="meta">Share links encode the selected layout preset in the URL with zero storage or account access.</p>'
        '<noscript>JavaScript is optional: all four layout setups are detailed in the sections and tables below.</noscript></div>'
    )

def matrix():
    stages = ['BONExYARD', 'SNOWYxSHORES', 'LIMINALxDESERT', 'GORYxGRASSLANDS', 'FUNGALxFOREST', 'SMOLDERINGxDEPTHS', 'HEAVENLYxGATES', 'VASTxVOID']
    return '<div class="tool" data-checklist><p id="clear-progress" role="status" aria-live="polite">Manual clear record: loading saved ticks…</p><button type="button" id="reset-clears">Reset checklist</button><p class="meta">Saved on this device only. No game-save access. Reset clears only these ticks.</p>' + table(['Original roster'] + stages, [[e(n)] + [f'<label class="tick"><input type="checkbox" data-clear="{i}-{j}" aria-label="{e(n)} — {s}"><span class="sr-only">{e(n)} — {s}</span></label>' for j, s in enumerate(stages)] for i, (n, _, _) in enumerate(CHARACTERS[:16])]) + '</div>'

def article(x, page_dates=None):
    tool = x['slug'] in ['evolutions', 'passive-evolutions', 'new-evolutions', 'trophy-guide', 'characters', 'builds', 'best-character-combinations', 'base-layout']
    blocks = []
    for ident, title, body in x['parts']:
        replacements = {
            '@ball-tool': lambda: planner(BALLS, 'Ball'),
            '@passive-tool': lambda: planner(ITEMS, 'Passive'),
            '@new-tool': lambda: planner(BALLS, 'Added ball', True),
            '@ball-table': lambda: recipe_table(BALLS, True),
            '@passive-table': lambda: recipe_table(ITEMS, True),
            '@new-ball-table': lambda: recipe_table([r for r in BALLS if r['version'] != 'Base'], True),
            '@new-passive-table': lambda: recipe_table([r for r in ITEMS if r['version'] != 'Base'], False),
            '@character-table': char_filter_table,
            '@build-filter': build_filter_cards,
            '@duo-finder': duo_finder_cards,
            '@layout-switcher': layout_switcher,
            '@trophy-tool': matrix,
        }
        if body in replacements:
            body = replacements[body]()
        elif '@risen-ball-table' in body:
            body = body.replace('@risen-ball-table', risen_ball_table())
        blocks.append(f'<section id="{ident}"><h2>{title}</h2>{body}</section>')
    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in x['parts']) + '</aside>'
    act_html = action_strip(x['actions']) if x['actions'] else ''
    page_date = (page_dates or {}).get(x['slug'], DATE)
    head_block = (
        f'<header class="article-head" id="guide"><span class="tag">Ball x Pit guide</span>'
        f'<h1>{e(x["h1"])}</h1>'
        f'<p class="answer">{x["answer"]}</p>{act_html}'
        f'<p class="meta">Megabonk.org · Updated {page_date} · Base game, free updates &amp; Risen Ballbylon</p></header>'
    )
    lead = x.get('lead_html', '')
    og_img = f'/assets/ball-x-pit/frames/{x["og_frame"]}.webp' if x.get('og_frame') else None
    body = head_block + f'<div class="article-layout">{toc}<article class="prose">' + lead + ''.join(blocks) + '</article></div>'
    return shell(P + x['slug'] + '/', x['title'], x['desc'], body, True, tool, og_image=og_img)

def home():
    """F9 专区首页：状态行 → 任务卡 → 数据预览（带参直达计算器）+ 最新更新 → 分组入口 → 简介 → FAQ。"""
    manifest = json.loads((ROOT / 'data/ball-x-pit-pages.json').read_text(encoding='utf-8'))
    cards = sorted((x for x in manifest['pages'] if x.get('card')), key=lambda x: x['card'])
    names = {
        'trophy-guide': 'Trophy guide', 'builds': 'Builds', 'new-evolutions': 'New evolutions', 'evolutions': 'Evolutions',
        'ghostly-shield': 'Ghostly Shield', 'passive-evolutions': 'Passive evolutions', 'beginners-guide': "Beginner's guide",
        'character-tier-list': 'Character tier list', 'characters': 'Characters',
        'risen-ballbylon': 'Risen Ballbylon DLC', 'base-layout': 'Base layout', 'new-game-plus': 'New Game Plus & Fast Mode',
        'best-character-combinations': 'Best Character Combinations',
        'cohabitants-build': 'The Cohabitants Build', 'sisyphus-empty-nester-build': 'Sisyphus + Empty Nester Build',
        'bosses': 'All 12 Bosses Guide',
    }
    card_items = []
    for idx, x in enumerate(cards):
        if x.get('thumb_dir') == 'frames':
            src = f'/assets/ball-x-pit/frames/{x["thumb"]}.webp'
            w, h = 800, 450
        else:
            src = f'/assets/ball-x-pit/images/{x["thumb"]}-480.webp'
            w, h = 480, 270
        loading = 'eager' if idx < 3 else 'lazy'
        card_items.append(
            f'<li class="task-card"><img src="{src}" width="{w}" height="{h}" alt="" loading="{loading}">'
            f'<div class="body"><h3><a href="{P}{x["slug"]}/">{e(names[x["slug"]])}</a></h3>'
            f'<p>{e(x["blurb"])}</p></div></li>'
        )
    task_cards = ''.join(card_items)
    balls = {r['name']: r for r in BALLS}
    def recipe_row(name, set_name=None):
        r = balls[name]
        ing = '<span class="plus">+</span>'.join(e(i) for i in r['inputs'])
        href = evo_url(name, set_name=set_name)
        return f'<tr><th scope="row"><a href="{e(href, quote=True)}">{e(name)} →</a></th><td>{ing}</td></tr>'
    recipes = ''.join([
        recipe_row('Bomb'),
        recipe_row('Magma'),
        recipe_row('Maggot'),
        recipe_row('Nuclear Bomb'),
        recipe_row('Kaiju', 'Risen Ballbylon'),
        recipe_row('Mudslide', 'Risen Ballbylon'),
    ])
    hero = f'''<header class="hero" id="top"><div><span class="eyebrow">Unofficial guide notebook</span><h1>Ball x Pit Guide</h1><p class="subtitle">Evolutions, builds, bosses &amp; unlocks</p><p class="lead">Plan all 89 ball evolutions with shareable route URLs, run single-hero Fast 9 builds, beat all 12 base and Risen Ballbylon bosses, or optimize Crystal Monolith bases.</p><div class="actions"><a class="button" href="{P}evolutions/">Find an evolution →</a><a class="button secondary" href="{P}bosses/">All 12 Bosses</a></div><nav class="quick" aria-label="Most opened guides"><span>Most opened</span><a href="{P}builds/">Builds</a><a href="{P}cohabitants-build/">Cohabitants</a><a href="{P}sisyphus-empty-nester-build/">Sisyphus + EN</a><a href="{P}base-layout/">Base layout</a><a href="{P}trophy-guide/">Trophy guide</a></nav><ul class="status" aria-label="Game status"><li>Platforms<b>PC · Console · Mobile</b></li><li>Price<b>$14.99 on Steam</b></li><li>Latest expansion<b>Risen Ballbylon · $6.99</b></li><li>Roster<b>30 heroes · 89 balls · 12 bosses</b></li><li>Updated<b>{HOME_DATE}</b></li><li class="unofficial">Status<b>Unofficial fan guide</b></li></ul></div><figure class="hero-art"><img src="/assets/ball-x-pit/images/ball-2-1280.webp" srcset="/assets/ball-x-pit/images/ball-2-800.webp 800w, /assets/ball-x-pit/images/ball-2-1280.webp 1280w" sizes="(max-width: 900px) calc(100vw - 32px), 560px" width="1280" height="720" alt="Ball x Pit combat: several balls in flight and the carried loadout at the left edge" fetchpriority="high"></figure></header>'''
    tasks = f'<section class="section" id="guides"><div class="section-head"><h2>Pick your task</h2><p>Every card opens a complete guide, ordered by what players need most.</p></div><ul class="task-grid">{task_cards}</ul></section>'
    updates = [
        ('2 Jan 2027', 'Added Best Character Combinations & Ballbearer partner finder, Risen Ballbylon 20-ball recipe breakdown, and interactive Optimal Base Layout presets.', f'{P}best-character-combinations/', 'Best character combinations'),
        ('30 Dec 2026', 'Added 3 deep single-entity guides (All 12 Bosses, Cohabitants Build, Sisyphus + Empty Nester) plus shareable ?target= recipe URLs.', f'{P}bosses/', 'All 12 Bosses guide'),
        ('12 Nov 2026', 'Risen Ballbylon DLC launched ($6.99): 4 sky battlefields, 4 bosses, 8 characters, 20 ball evolutions, 45 passives, Crystals, and 19 achievements.', f'{P}risen-ballbylon/', 'Risen Ballbylon guide'),
        ('6 Aug 2026', 'Naturalist free update: 10 new ball evolutions, 4 passives, Ballbearer and Hoary Hoarder.', new_evo_url(set_name='Naturalist'), 'Naturalist recipes'),
    ]
    upd = ''.join(f'<li><time>{d}</time><span>{e(t)} <a href="{u}">{e(l)} →</a></span></li>' for d, t, u, l in updates)
    duo = f'<section class="section" id="updates"><div class="duo"><div class="panel"><h2>Quick recipe check</h2><p>Click any target below to open its full ingredient tree pre-loaded in the shareable finder.</p><table class="recipes"><tbody>{recipes}</tbody></table><a class="more" href="{P}evolutions/">Open all 89 recipes in finder →</a></div><div class="panel"><h2>What changed</h2><ul class="updates">{upd}</ul></div></div></section>'
    groups = [
        ('Start & base building', 'First runs, Harvest gold farms, and Crystal Monolith layouts.', [
            ('beginners-guide', "Beginner's guide", 'Short first recipe, town loop'),
            ('base-layout', 'Base layout', 'Gold mine horseshoe, workers & Crystal Monoliths'),
        ]),
        ('Find the missing ingredient', 'All 89 ball recipes and 19 passive evolutions with shareable URLs.', [
            ('evolutions', 'Evolutions', 'Full 89-ball finder (?target= shareable)'),
            ('passive-evolutions', 'Passive evolutions', 'Item recipes, slots & Risen passives'),
            ('new-evolutions', 'New evolutions', 'Regal, Shadow, Naturalist & Risen'),
        ]),
        ('Single-hero builds & roster', 'Deep single-entity loadouts, Matchmaker duos, and filterable 30-hero unlock table.', [
            ('builds', 'Builds hub', 'Filterable combos, Embedded, Hoary Hoarder & Ballbearer'),
            ('best-character-combinations', 'Best character combinations', '10 Matchmaker duos, Ballbearer partners & anti-synergies'),
            ('cohabitants-build', 'The Cohabitants Build', 'Mirrored Brood Mother → Maggot & Flagellant swarm'),
            ('sisyphus-empty-nester-build', 'Sisyphus + Empty Nester Build', '4x AoE zero-baby-ball nuke for Fast 9 & NG+'),
            ('character-tier-list', 'Character tier list', 'Picks by job and control style'),
            ('characters', 'Characters (30)', 'Filterable houses, blueprints & Crystal costs'),
        ]),
        ('Bosses, endgame & DLC', 'All 12 bosses, Risen Ballbylon, NG+, Fast Mode, and trophies.', [
            ('bosses', 'All 12 Bosses', 'Weak points, gameplay shots & counter evolutions'),
            ('risen-ballbylon', 'Risen Ballbylon DLC', '4 sky stages, 8 heroes, 4 bosses & 20 new balls'),
            ('new-game-plus', 'New Game Plus & Fast Mode', 'NG+ unlock, Fast 9 auto-credit & gears'),
            ('ghostly-shield', 'Ghostly Shield', 'Stone-ally unlock for Shield & Cowl'),
            ('trophy-guide', 'Trophy guide', 'Base checklist & 19 DLC achievements'),
        ]),
    ]
    grp = ''.join(f'<div class="hub-group"><h3>{t}</h3><p>{d}</p>' + ''.join(f'<a class="row" href="{P}{s}/">{e(n)} <span>{e(w)}</span></a>' for s, n, w in rows) + '</div>' for t, d, rows in groups)
    allguides = f'<section class="section" id="all-guides"><div class="section-head"><h2>All guides by task</h2></div><div class="groups">{grp}</div></section>'
    about = f'<section class="section" id="platforms"><div class="about-game"><div><h2>About the game</h2><p>Ball x Pit mixes brick-breaking with a survival roguelite and a town you rebuild between runs. It is made by Kenny Sun and Friends and published by Devolver Digital. Steam lists Windows and macOS; the official site also lists Switch, Switch 2, Xbox, PlayStation, App Store and Google Play.</p><p>These guides cover the game itself, not an online ball-pit toy or a Megabonk mode. Prices and platform lists change, so check the store page for your region: {ext(SOURCES["official"][0], "Steam")} · {ext("https://ballxpit.com/", "Official site")}.</p></div><div><h2>How we keep guides current</h2><p>Recipes, character houses, boss encounters, and achievement requirements are cross-checked against official Steam announcements, gameplay footage, and current community references covering the base game, Regal, Shadow, Naturalist, and the Risen Ballbylon expansion.</p></div></div></section>'
    faq = [
        ('Is Ball x Pit still getting free updates?', 'Naturalist (6 Aug 2026) was the final announced free content update after Regal and Shadow. Risen Ballbylon ($6.99, launched 12 Nov 2026) is the paid expansion, and our recipe tools now cover both the free updates and Risen Ballbylon.', f'{P}risen-ballbylon/', 'Risen Ballbylon guide'),
        ('How do I access the Risen Ballbylon DLC?', 'Own the Risen Ballbylon expansion and complete the base-game campaign first. Once the base game is cleared, the lift ascends into the four new sky battlefields starting with The Flooded x Sewers.', f'{P}risen-ballbylon/#access', 'DLC unlock steps'),
        ('How many bosses are in Ball x Pit?', 'Ball x Pit has 12 main stage bosses: 8 base-game pit bosses ending with The Moon in Vast x Void, plus 4 Risen Ballbylon sky bosses ending with The Eight Greats in The Outstretched x Spire.', f'{P}bosses/', 'All 12 Bosses guide'),
        ('How do I make an evolution?', 'Carry the listed ingredients in the same run, upgrade them to Level 3, then choose Evolution at a fusion core. A fused ball with a generic name is not the named evolution.', f'{P}evolutions/', 'Evolution finder'),
        ('Which character should I start with?', 'The Warrior is the starting character and best for learning pickups and the town loop. Later picks depend on your unlocked houses, Matchmaker pairings, and whether you are farming clears or recipes.', f'{P}character-tier-list/', 'Character picks'),
        ('Does Ball x Pit have multiplayer or co-op?', 'No. Ball x Pit is officially a single-player game with no built-in online multiplayer or couch co-op (some PC players use unofficial local co-op mods on Nexus Mods).', f'{P}beginners-guide/', "Beginner's guide"),
        ('Is Ball x Pit on mobile and consoles?', 'Yes. Steam lists Windows and macOS, and the official site lists Switch, Switch 2, Xbox, PlayStation, App Store and Google Play. Official cross-save between platforms is not supported; each platform uses its own cloud saves.', f'{P}beginners-guide/', 'Platform notes'),
        ('Looking for a key or the controls?', "For a purchase key use the official store listing for your platform and check region and edition. For controls, follow your version's on-screen prompts and the beginner notes. This site does not sell keys or host a playable copy.", f'{P}beginners-guide/#controls', 'Controls notes'),
        ('How long is a run through the game?', 'Expect roughly 25–30 hours for the base-game trophy route when using Matchmaker dual-clears and Fast Mode downward auto-completion. Risen Ballbylon adds 19 expansion achievements including 30-character Dominated clears.', f'{P}trophy-guide/', 'Trophy checklist'),
        ('Which game name am I looking for?', '球比伦战记 is the Simplified Chinese name on Steam, and ボールピット appears in Japanese searches. The guides here are in English and use Burn, Freeze, Dark and Egg Sac consistently.', f'{P}evolutions/', 'Recipe names'),
    ]
    faq_html = '<section class="section" id="faq"><div class="section-head"><h2>Common questions</h2></div><div class="faq">' + ''.join(
        f'<details><summary>{e(q)}</summary><p>{e(a)} <a href="{u}">{e(l)} →</a></p></details>' for q, a, u, l in faq
    ) + '</div></section>'
    body = hero + tasks + duo + allguides + about + faq_html
    return shell(P, 'Ball x Pit Guides: Evolutions, Builds & Unlocks', 'Plan Ball x Pit evolutions, choose builds for your roster and check character unlocks. Independent guides, recipe tools and a base-game trophy checklist.', body, True, og_image='/assets/ball-x-pit/images/ball-2-1280.webp')

def build():
    manifest = json.loads((ROOT / 'data/ball-x-pit-pages.json').read_text(encoding='utf-8'))
    page_dates = {p['slug']: p.get('updated', DATE) for p in manifest.get('pages', [])}
    all_pages = pages()
    result = [(P, home())] + [(P + x['slug'] + '/', article(x, page_dates)) for x in all_pages]
    for s, title, body in [
        ('about/', 'About the Ball x Pit guides', paras(
            'This is an unofficial guide section for players of Ball x Pit, written by the Megabonk.org editors. It is not made by Kenny Sun and Friends or Devolver Digital, and it is not game support.',
            'Sources: the Steam store pages and developer announcements (base game and Risen Ballbylon), the official site, gameplay reference footage, and cross-checked community recipe charts and guides. Every guide shows its updated date.',
            'Updated 2 Jan 2027 to cover the base game, Regal, Shadow, Naturalist, the Risen Ballbylon expansion (4 sky stages, 4 sky bosses, 8 new characters, 20 new ball evolutions, Crystals, and 19 achievements), Matchmaker character combinations, Ballbearer partner picks, and optimal base layouts.',
            'Covered here: evolutions and passive evolutions, post-launch and Risen Ballbylon recipes, Risen Ballbylon DLC, all 12 bosses, best character combinations and Ballbearer partners, Cohabitants and Sisyphus + Empty Nester builds, optimal base layout and Crystal Monolith farming, New Game Plus and Fast Mode, all 30 characters, Ghostly Shield, the trophy checklist, and a beginner guide. To suggest a correction, send the page URL and a public source through the <a href="/ball-x-pit/contact/">contact page</a>. Game names belong to their owners.'
        )),
        ('contact/', 'Contact the Ball x Pit guide editors', paras(
            'Found a wrong recipe, an outdated update note or a broken tool? Email <a href="mailto:contact@megabonk.org?subject=%5BMegabonk.org%5D%20Website%20feedback">contact@megabonk.org</a> with the page URL, your platform and game version, and a public source or a short description of what you saw.',
            'Useful reports: a recipe that does not match your game, a character unlock that is described incorrectly, a price or platform change on the store page. Please do not send passwords, purchase keys or game credentials.',
            'We cannot restore saves, issue refunds or give in-game items. For purchase or account problems, use the support link on the store where you bought the game. There is no promised reply time. ' + ext(SOURCES['official'][0], 'Steam · Ball x Pit store and support links')
        ))
    ]:
        result.append((P + s, shell(P + s, title + ' | Ball x Pit', 'Who writes the unofficial Ball x Pit guides, which sources they use and how to report a correction.' if s == 'about/' else 'How to report a wrong recipe, outdated note or broken tool in the Ball x Pit guides.', f'<article class="legal" id="guide"><p class="crumbs"><a href="{P}">Ball x Pit guide</a></p><h1>{title}</h1><p class="meta">Reviewed {HOME_DATE}</p>{body}<p><a href="{P}">Back to the Ball x Pit guide →</a></p></article>')))
    result.append((P + '404.html', shell(P + '404', 'Page not found | Ball x Pit Guides', 'This Ball x Pit guide page could not be found. Return to the guide index to find current recipe, build and unlock help.', f'<article class="legal"><h1>That route ends here.</h1><p>This guide page was not found.</p><a class="button" href="{P}">Back to the Ball x Pit guide</a></article>', error=True)))
    for route, html in result:
        f = ROOT / route.lstrip('/') if route.endswith('.html') else ROOT / route.lstrip('/') / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        write_html(f, decorate(route, html), encoding='utf-8')
    import subprocess, sys
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'ball-x-pit'], check=True)
    # register_page 追加面包屑后，让 SEO 编辑器再跑一遍，使 FAQ/面包屑顺序稳定（pre-push 的 render drift 检查）
    from game_seo import edit as edit_seo
    for route, _ in result:
        f = ROOT / route.lstrip('/') if route.endswith('.html') else ROOT / route.lstrip('/') / 'index.html'
        t0 = f.read_text(encoding='utf-8')
        t1 = edit_seo(f, t0)
        if t1 != t0:
            f.write_text(t1, encoding='utf-8', newline='\n')
    # 404 不在页面清单里：同一套导航与页脚由清单直接生成
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import register_page as rp
    m = rp.load(ROOT, 'ball-x-pit')
    f404 = ROOT / 'ball-x-pit/404.html'
    t = f404.read_text(encoding='utf-8')
    nav = rp.nav_html(m, '__404__')
    t = re.sub(r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)', lambda x: x[1] + nav + x[2], t, flags=re.S)
    t = re.sub(r'<footer class="site-footer"[^>]*>.*?</footer>', lambda x: rp.footer_html(m), t, count=1, flags=re.S)
    write_html(f404, t, encoding='utf-8')
    print(f'Built {len(result)} Ball x Pit pages: {len(result) - 3} ordinary, 2 trust, 1 error; {len(BALLS)} ball outputs and {len(ITEMS)} passive outputs.')

if __name__ == '__main__':
    build()
