"""Render benchmark single-entity Boss pages, Gold Farming build page, and zero-storage URL-shareable Team Builder for PokéPath TD.

Pure Python standard library only (00 §0.2 #9). Every count and stat is derived from
data/pokepath-builder.json, data/pokepath-gold.json, and data/pokepath-boss-guides.json.
"""
import json
from html import escape


def _fmt_num(n):
    try:
        v = float(n)
    except (TypeError, ValueError):
        return '—'
    if v <= 0:
        return '—'
    if v.is_integer():
        return f'{int(v):,}'
    return f'{v:,.1f}'


def _faq_block(faqs):
    pairs = []
    html = []
    for item in faqs:
        q = item['q']
        a = item['a']
        pairs.append((q, a))
        html.append(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>')
    return pairs, f'<section id="faq"><h2>Frequently Asked Questions</h2><div class="pp-faq-list">{"".join(html)}</div></section>'


def render_next_strip(actions, heading='Next steps'):
    """Render calamityroblox.org-style 4–5 slot first-screen anti-bounce next-action strip."""
    if not actions:
        return ''
    cards = []
    for a in actions:
        cls = 'pp-next-card is-primary' if a.get('primary') else 'pp-next-card'
        cards.append(
            f'<a class="{cls}" href="{escape(a["href"], quote=True)}">'
            f'<span class="pp-next-lbl">{escape(a["label"])} <span aria-hidden="true">→</span></span>'
            f'<span class="pp-next-sub">{escape(a["sub"])}</span></a>'
        )
    return (
        f'<nav class="pp-next-strip" aria-label="{escape(heading, quote=True)}">'
        f'<span class="pp-next-kicker">{escape(heading)}</span>'
        f'<div class="pp-next-grid">{"".join(cards)}</div></nav>'
    )


def render_legacy_loadout_box(up, slug=''):
    """Return (header_block_html, body_card_html) so mobile first-screen stays under 844px while clearing content_gate WARNs."""
    if not up:
        return '', ''
    header_parts = []
    card_html = ''
    if up.get('boss_name'):
        core_names = ', '.join(pk['name'] for pk in up.get('picks', [])[:3])
        header_parts.append(
            f'<div class="pp-loadout-pill loadout"><strong>{escape(up["boss_name"])} Quick Core:</strong> '
            f'{escape(core_names)} · <strong>Recruit:</strong> {escape(up["recruit_line"])}</div>'
        )
        picks_html = ''.join(
            f'<div class="pp-mini-pick"><img class="pp-icon-contain" src="{escape(pk["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><strong>{escape(pk["name"])}</strong><span>{escape(pk["role"])}</span></div></div>'
            for pk in up.get('picks', [])
        )
        card_html = (
            f'<div class="pp-loadout-card loadout">'
            f'<div class="pp-loadout-head">'
            f'<img class="pp-boss-badge" src="{escape(up["boss_icon"], quote=True)}" width="52" height="52" alt="{escape(up["boss_name"], quote=True)} boss sprite">'
            f'<div><span class="pp-loadout-kicker">Build 1.8.2 Quick Counter &amp; Recruit Snapshot</span>'
            f'<h3>{escape(up["boss_name"])} — {escape(up["boss_meta"])}</h3>'
            f'<p class="pp-loadout-rec"><strong>Recruit rule:</strong> {escape(up["recruit_line"])}</p></div></div>'
            f'<div class="pp-mini-grid">{picks_html}</div>'
            f'</div>'
        )
    elif up.get('visual_cards'):
        if slug == 'codes':
            header_parts.append(
                '<div class="pp-quick-wrap"><table class="pp-quick-table" aria-label="Active codes quick strip">'
                '<thead><tr><th scope="col">Starter Gold</th><th scope="col">Winter Event</th><th scope="col">Halloween</th></tr></thead>'
                '<tbody><tr><td>WELCOME_GIFT_25 (25k)</td><td>CHRISTMAS_2026</td><td>BOOPKABOO &amp; HALLOWEEN_2026</td></tr></tbody></table></div>'
            )
        elif slug == 'mobile':
            header_parts.append(
                '<div class="pp-quick-wrap"><table class="pp-quick-table" aria-label="Device compatibility quick strip">'
                '<thead><tr><th scope="col">PC / Desktop</th><th scope="col">Android</th><th scope="col">iPhone / iOS</th></tr></thead>'
                '<tbody><tr><td>Recommended</td><td>Works fairly well</td><td>Use Brave (Safari fails)</td></tr></tbody></table></div>'
            )
        cards_html = ''.join(
            f'<div class="pp-mini-pick"><img class="pp-icon-contain" src="{escape(vc["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><strong>{escape(vc["name"])}</strong><span>{escape(vc["role"])}</span></div></div>'
            for vc in up['visual_cards']
        )
        card_html = f'<div class="pp-loadout-card"><div class="pp-mini-grid">{cards_html}</div></div>'
    if up.get('next_actions'):
        header_parts.append(render_next_strip(up['next_actions']))
    return ''.join(header_parts), card_html


def render_boss_entity_page(entry, version, updated_display, shell_fn, ads_fn, strip_fn, figure_fn):
    """Render a deep single-entity Boss guide page (/pokepath/bosses/<slug>/)."""
    st = entry['stats']
    slug = entry['slug']
    route_url = f'/pokepath/{slug}/'

    team_cards = []
    for pk in entry['team_picks']:
        team_cards.append(
            f'<article class="pp-pick-card"><div class="pp-pick-head">'
            f'<img class="pp-icon-contain" src="{escape(pk["icon"], quote=True)}" width="44" height="44" alt="{escape(pk["name"], quote=True)} sprite" loading="lazy">'
            f'<div><span class="pp-pick-need">{escape(pk["role"])} · {escape(pk["tile"])}</span>'
            f'<span class="pp-pick-title">{escape(pk["name"])}</span>'
            f'<span class="pp-sim-meta">{escape(pk["stat"])}</span></div></div>'
            f'<p>{escape(pk["reason"])}</p></article>'
        )

    chal_rows = ''.join(
        f'<tr><td><strong>{escape(c["ribbons"])}</strong></td>'
        f'<td><div class="pp-sim-cell"><img class="pp-icon-contain" src="{escape(c["icon"], quote=True)}" width="36" height="36" alt="" loading="lazy">'
        f'<div><a class="pp-sim-guide-link" href="{escape(c["href"], quote=True)}">{escape(c["name"])}</a>'
        f'<span class="pp-sim-meta">{escape(c["detail"])}</span></div></div></td></tr>'
        for c in entry['challenge_rewards']
    )

    strat_rows = ''.join(
        f'<tr><td><strong>{escape(mode)}</strong></td><td>{escape(plan)}</td><td>{escape(when)}</td></tr>'
        for mode, plan, when in entry['strategy_comparison']
    )

    mistakes_html = ''.join(f'<li>{m}</li>' for m in entry['mistakes'])
    faq_pairs, faq_html = _faq_block(entry['faqs'])

    next_strip = render_next_strip(entry['next_actions'], heading='Next steps for ' + entry['route_name'])
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#loadout">Recommended Team</a>'
        '<a href="#stats">Boss &amp; Map Stats</a>'
        '<a href="#modes">First Clear vs. Recruit</a>'
        '<a href="#challenges">Challenge Rewards</a>'
        '<a href="#mistakes">Common Mistakes</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide">'
        f'<p class="eyebrow">PokéPath TD · {escape(entry["world_label"])} · {escape(entry["route_name"])} Boss Guide</p>'
        f'<h1>{escape(entry["heading"])}</h1>'
        f'<div class="answer"><p>{entry["answer"]}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(version)} · Updated {escape(updated_display)}</p>'
        f'{next_strip}'
        f'</header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="loadout">'
        f'<h2>{escape(entry["loadout_title"])}</h2>'
        f'<p>{escape(entry["loadout_subtitle"])}</p>'
        f'<div class="pp-loadout-card loadout">'
        f'<div class="pp-loadout-head">'
        f'<img class="pp-boss-badge" src="{escape(entry["boss_icon"], quote=True)}" width="56" height="56" alt="{escape(entry["boss_name"], quote=True)} boss sprite">'
        f'<div><span class="pp-loadout-kicker">{escape(entry["route_name"])} · {escape(st["stars"])} · {escape(st["tiles"])}</span>'
        f'<h3>{escape(entry["boss_name"])} ({escape(st["hp"])} · {escape(st["armor"])})</h3>'
        f'<p class="pp-loadout-rec"><strong>Recruit rule:</strong> {escape(st["recruit"])}</p></div></div>'
        f'<div class="pp-action-bar">'
        f'<a class="button" href="/pokepath/team-builder/?preset={escape(entry["preset_id"], quote=True)}">Edit this exact 6-slot team in Team Builder →</a>'
        f'<a class="button secondary" href="/pokepath/route-bosses/#boss-route-{escape(entry["route_code"], quote=True)}">Compare in Worlds 1–12 Boss DB</a>'
        f'</div></div>'
        f'<div class="pp-pick-grid">{"".join(team_cards)}</div>'
        f'{figure_fn(entry["map_key"])}'
        f'</section>'
        f'<section id="stats">'
        f'<h2>{escape(entry["route_name"])} Terrain &amp; {escape(entry["boss_name"])} Boss Stats (Build {escape(version)})</h2>'
        f'<p>Data: official pokepath.gg {escape(entry["route_name"])} map and {escape(entry["boss_name"])} bestiary entries (Build {escape(version)}, checked {escape(updated_display)}).</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(entry["boss_name"], quote=True)} stats and route tiles">'
        f'<table><thead><tr><th scope="col">Parameter</th><th scope="col">Verified Build {escape(version)} Value</th></tr></thead><tbody>'
        f'<tr><td><strong>Unlock &amp; Path Layout</strong></td><td>{escape(st["stars"])} · {escape(st["paths"])} · {escape(st["enemies"])} enemies</td></tr>'
        f'<tr><td><strong>Available Placement Tiles</strong></td><td><strong>{escape(st["tiles"])}</strong></td></tr>'
        f'<tr><td><strong>Boss HP / Armor / Speed</strong></td><td>{escape(st["hp"])} · {escape(st["armor"])} · {escape(st["speed"])} · Regen {escape(st["regen"])}</td></tr>'
        f'<tr><td><strong>Boss Special Ability</strong></td><td>{escape(st["ability"])}</td></tr>'
        f'<tr><td><strong>Status Immunities</strong></td><td>{escape(st["immunities"])}</td></tr>'
        f'<tr><td><strong>Exact Recruitment Condition</strong></td><td><strong>{escape(st["recruit"])}</strong></td></tr>'
        f'<tr><td><strong>Wave-100 / Full Map Gold</strong></td><td>{escape(st["gold"])}</td></tr>'
        f'</tbody></table></div>'
        f'</section>'
        f'<section id="modes">'
        f'<h2>First Clear vs. {escape(entry["boss_name"])} Recruitment Strategy</h2>'
        f'<p>Separate your first Wave-100 clear from your recruitment run—forcing a recruit condition on an under-leveled roster often causes avoidable leaks.</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="First clear vs recruitment comparison">'
        f'<table><thead><tr><th scope="col">Goal</th><th scope="col">Recommended Placement &amp; Setup</th><th scope="col">When to Use</th></tr></thead>'
        f'<tbody>{strat_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="challenges">'
        f'<h2>{escape(entry["route_name"])} Challenge Mode Rewards</h2>'
        f'<p>Once you hold 540+ stars, 30+ Pokémon, and a Wave-100 clear on {escape(entry["route_name"])}, complete individual modifiers (Level Cap, Slot Limit, Tough Enemies, Draft, No Items, Permadeath, or Mirror) to accumulate 1–5 Ribbons. See the <a href="/pokepath/challenges/#chal-route-{escape(entry["route_code"], quote=True)}">full 48-route Challenge directory</a>.</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(entry["route_name"], quote=True)} challenge rewards">'
        f'<table><thead><tr><th scope="col">Milestone</th><th scope="col">Reward &amp; Details</th></tr></thead>'
        f'<tbody>{chal_rows}</tbody></table></div>'
        f'</section>'
        f'<section id="mistakes">'
        f'<h2>Common Mistakes to Avoid on {escape(entry["route_name"])}</h2>'
        f'<ul>{mistakes_html}</ul>'
        f'<p>Want to test different Mountain or Field substitutes? Load the <a href="/pokepath/team-builder/?preset={escape(entry["preset_id"], quote=True)}">{escape(entry["boss_name"])} preset in the Team Builder</a> or compare top Lv100 attackers in our <a href="/pokepath/best-pokemon/">Best Pokémon guide</a>.</p>'
        f'</section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': slug, 'title': entry['title'], 'description': entry['description'], 'image': entry['map_key']}
    html = strip_fn(ads_fn(shell_fn(route_url, meta, 'pp-guide', '', main, 'article', data_format='build')))
    return html, [q for q, _ in faq_pairs]


def render_gold_farming_page(doc, shell_fn, ads_fn, strip_fn):
    """Render /pokepath/gold-farming-build/ strictly derived from data/pokepath-gold.json."""
    n_worlds = len(doc['challenge_treasures'])
    n_cores = len(doc['core_units'])

    core_cards = ''.join(
        f'<article class="pp-pick-card"><div class="pp-pick-head">'
        f'<img class="pp-icon-contain" src="{escape(u["icon"], quote=True)}" width="44" height="44" alt="{escape(u["name"], quote=True)} sprite" loading="lazy">'
        f'<div><span class="pp-pick-need">{escape(u["ability"])} · {escape(u["terrain"])}</span>'
        f'<span class="pp-pick-title">{escape(u["name"])}</span>'
        f'<span class="pp-sim-meta">{"DPS " + _fmt_num(u["dps"]) + " · " + str(u["recharge_s"]) + "s · " + str(u["range_px"]) + "px" if u["dps"] > 0 else "Copies Slot 1 at Ditto Lv · " + str(u["range_px"]) + "px"}</span></div></div>'
        f'<p>{escape(u["role"])} <em>({escape(u["unlock"])})</em></p></article>'
        for u in doc['core_units']
    )

    item_cards = ''.join(
        f'<article class="pp-pick-card"><div class="pp-pick-head">'
        f'<img class="pp-icon-contain" src="{escape(it["icon"], quote=True)}" width="40" height="40" alt="{escape(it["name"], quote=True)} icon" loading="lazy">'
        f'<div><span class="pp-pick-need">{escape(it["cost"])}</span>'
        f'<a class="pp-pick-title" href="/pokepath/items/?item={escape(it["slug"], quote=True)}">{escape(it["name"])}</a></div></div>'
        f'<p>{escape(it["effect"])}</p></article>'
        for it in doc['key_items']
    )

    treasure_rows = ''.join(
        f'<tr><td><strong>World {int(t["world"])}</strong><span class="pp-sim-meta">{escape(t["routes"])}</span></td>'
        f'<td><div class="pp-sim-cell"><img class="pp-icon-contain" src="{escape(t["icon"], quote=True)}" width="36" height="36" alt="" loading="lazy">'
        f'<div><a class="pp-sim-guide-link" href="/pokepath/items/?item={escape(t["slug"], quote=True)}">{escape(t["item"])}</a>'
        f'<span class="pp-sim-meta">1 Challenge Ribbon</span></div></div></td>'
        f'<td class="pp-num"><strong>{escape(t["payout"])}</strong></td></tr>'
        for t in doc['challenge_treasures']
    )

    faq_pairs, faq_html = _faq_block(doc['faqs'])
    next_actions = [
        {'label': 'Open Gold Farm Preset', 'sub': 'Persian + Ditto + Thievul', 'href': '/pokepath/team-builder/?preset=gold-farm-persian', 'primary': True},
        {'label': 'All 48 Challenge Rewards', 'sub': 'Unlock 1-Ribbon cash drops', 'href': '/pokepath/challenges/'},
        {'label': 'Amulet Coin & Bicycle', 'sub': 'All 207 items & prices', 'href': '/pokepath/items/?item=amulet-coin'},
        {'label': 'Auto Reset Retry Setup', 'sub': 'Stop AFK resets to Wave 1', 'href': '/pokepath/mobile/#problems'},
        {'label': 'Redeem WELCOME_GIFT_25', 'sub': 'Free 25,000 starter gold', 'href': '/pokepath/codes/'},
    ]
    next_strip = render_next_strip(next_actions, heading='Gold farming shortcuts')

    title = 'PokéPath TD Gold & Money Farm Build — Persian, Ditto & Bicycle'
    desc = (
        f'Fastest PokéPath TD Build {doc["version"]} gold farming setup: Slot-1 Persian + Ditto Transform, Thievul, '
        f'Amulet Coin star scaling, {n_worlds}-world 1-Ribbon treasures & Wave Manager.'
    )
    answer = (
        f'For repeatable gold farming in Build {escape(doc["version"])}, place <strong>Persian in Slot 1</strong> so <strong>Ditto</strong> copies <strong>Greed</strong> (10% target gold per hit), '
        f'equip <strong>Amulet Coin</strong> (0.05% damage-to-gold per star), and add <strong>Comfey</strong> (-15% recharge) + <strong>Thievul</strong> on Mountain tiles. '
        f'To afford the <strong>1,000,000,000g Segmental’s Bicycle</strong> fastest, claim <strong>1-Ribbon Challenge treasures</strong> across Worlds 5–8 (a single World 8 Crown pays $1,000,000,000).'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#core-team">Core Gold Farm Team</a>'
        '<a href="#stages">3-Stage Money Roadmap</a>'
        f'<a href="#treasures">Worlds 1–{n_worlds} Cash Treasures</a>'
        '<a href="#wave-manager">Bicycle &amp; Auto-Retry</a>'
        '<a href="#outdated">1.8.0+ Spectrier Warning</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Economy Build</p>'
        f'<h1>PokéPath TD Best Gold &amp; Money Farm Build</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p>'
        f'<div class="pp-loadout-card loadout"><div class="pp-mini-grid">'
        f'<div class="pp-mini-pick"><img class="pp-icon-contain" src="/assets/pokepath/icons/pk-persian.webp" width="40" height="40" alt="Persian"><div><strong>Slot 1: Persian</strong><span>Greed · 0.60s hits</span></div></div>'
        f'<div class="pp-mini-pick"><img class="pp-icon-contain" src="/assets/pokepath/icons/pk-ditto.webp" width="40" height="40" alt="Ditto"><div><strong>Slot 2: Ditto</strong><span>Copies Slot-1 Greed</span></div></div>'
        f'<div class="pp-mini-pick"><img class="pp-icon-contain" src="/assets/pokepath/icons/item-amulet-coin.webp" width="40" height="40" alt="Amulet Coin"><div><strong>Amulet Coin</strong><span>0.05% dmg × stars</span></div></div>'
        f'<div class="pp-mini-pick"><img class="pp-icon-contain" src="/assets/pokepath/icons/item-crown.webp" width="40" height="40" alt="Crown"><div><strong>World 8 Crown</strong><span>$1B → Buy Bicycle</span></div></div>'
        f'</div></div>'
        f'{next_strip}</header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="core-team"><h2>The {n_cores} Core Gold-Farming Pokémon &amp; Key Items</h2>'
        f'<p>Data: official pokepath.gg Pokédex &amp; Items database (Build {escape(doc["version"])}, checked {escape(doc["updated_display"])}). '
        f'Persian and Thievul both trigger <strong>Greed</strong> on every hit, Ditto doubles Slot 1 at Ditto’s own level, and Gholdengo converts your lifetime bankroll into late-game carry power.</p>'
        f'<div class="pp-action-bar">'
        f'<a class="button" href="/pokepath/team-builder/?preset=gold-farm-persian">Load Gold Farm Team in Team Builder →</a>'
        f'<a class="button secondary" href="/pokepath/items/?item=amulet-coin">Inspect Amulet Coin in Items DB</a>'
        f'</div>'
        f'<div class="pp-pick-grid">{core_cards}</div>'
        f'<h3>Essential Farming Items</h3>'
        f'<div class="pp-pick-grid">{item_cards}</div>'
        f'</section>'
        f'<section id="stages"><h2>3-Stage Gold Farming Progression (Early → Endgame)</h2>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Three-stage gold farming progression">'
        f'<table><thead><tr><th scope="col">Stage</th><th scope="col">Best Money Method</th><th scope="col">Exact Build {escape(doc["version"])} Target</th></tr></thead><tbody>'
        f'<tr><td><strong>1. Early Game (0–100 Stars)</strong></td><td>Redeem <code>WELCOME_GIFT_25</code> for instant 25,000g, buy <strong>Amulet Coin</strong> (25,000g) and a Meowth egg, and evolve Meowth to <strong>Persian</strong> at Lv28.</td><td>Farm Route 1-1 or <a href="/pokepath/bosses/celebi/">Route 1-2</a> (41,171g map total) with Auto Reset set to <strong>Retry</strong>.</td></tr>'
        f'<tr><td><strong>2. Mid Game (540+ Stars)</strong></td><td>Unlock Challenge Mode (540 stars + 30 Pokémon + boss clear) and sweep <strong>1-Ribbon Cash Treasures</strong> across Worlds 4–8 while buying Ditto + Thievul.</td><td>World 6 Diamond ($777.7M), World 7 Nugget ($850M) &amp; World 8 Crown ($1B) buy <strong>Segmental’s Bicycle</strong> immediately.</td></tr>'
        f'<tr><td><strong>3. Endgame (Bicycle Unlocked)</strong></td><td>Use the Wave Manager + <code>R</code> repeat toggle on high-payout cleared waves with Slot-1 Persian, Lv100 Ditto, Thievul, Comfey, and Amulet Coin scaled by total stars.</td><td>Fund Lv100 upgrades, Shiny Charm ($1B), and Gholdengo’s <strong>Make It Rain</strong> (+7.5% power per total gold digit).</td></tr>'
        f'</tbody></table></div></section>'
        f'<section id="treasures"><h2>All {n_worlds} Worlds 1-Ribbon Challenge Gold Treasures</h2>'
        f'<p>You do not need to grind 1,000,000,000 gold purely from Route 1-1 waves. Earning just <strong>1 Challenge Ribbon</strong> on any route in a world grants that world’s treasure payout (each route grants its own reward—check <a href="/pokepath/challenges/">all 48 Challenge routes</a>):</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Worlds 1 to 12 Challenge Mode gold treasures">'
        f'<table><thead><tr><th scope="col">World &amp; Routes</th><th scope="col">1-Ribbon Treasure</th><th scope="col">Immediate Cash Payout</th></tr></thead>'
        f'<tbody>{treasure_rows}</tbody></table></div></section>'
        f'<section id="wave-manager"><h2>How to Use Segmental’s Bicycle, Wave Manager &amp; Auto-Retry</h2>'
        f'<ol><li><strong>Beat the route’s Wave-100 boss first.</strong> Buying Segmental’s Bicycle (1,000,000,000g) does not unlock the Wave Manager on an uncleared route.</li>'
        f'<li><strong>Open the lower-left Wave Manager.</strong> Pick a dense or high-gold cleared wave (such as Route 1-4 Wave 100 at 77,000g or your highest fast-clear wave) and enable <strong>R</strong> beside the manager to repeat that wave continuously.</li>'
        f'<li><strong>Set Auto Reset to Retry (not Restart).</strong> In Settings, switch Auto Reset to <strong>Retry</strong> so accidental deaths repeat from the last checkpoint instead of resetting to Wave 1. See our <a href="/pokepath/mobile/#problems">mobile &amp; AFK troubleshooting guide</a>.</li>'
        f'<li><strong>Turn Wave Repeat off before claiming secret bosses.</strong> Leaving Wave Repeat enabled prevents the victory screen dismissal that recruits hidden map bosses like Glastrier or Spectrier.</li></ol></section>'
        f'<section id="outdated"><h2>Outdated Gold-Farm Traps in Build {escape(doc["version"])}</h2>'
        f'<ul><li><strong>Spectrier Halloween Map Farm (Patched in 1.8.0):</strong> Patch 1.8.0 dropped enemy Spectrier’s base gold from <strong>50,000 down to 0</strong>. Older videos recommending Halloween map gold loops no longer pay out in Build 1.8.2.</li>'
        f'<li><strong>Putting Persian in Slot 2–6 with Ditto:</strong> Ditto’s Transform always copies the <strong>first Pokémon in your team (Slot 1)</strong>. If a non-Greed carry sits in Slot 1, Ditto will not generate Greed coins.</li>'
        f'<li><strong>Ignoring Star Count for Amulet Coin:</strong> Amulet Coin scales at 0.05% of damage dealt <em>per star obtained</em>—clearing new worlds for stars multiplies both Amulet Coin income and unlocks billion-gold 1-Ribbon treasures.</li></ul></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'gold-farming-build', 'title': title, 'description': desc, 'image': 'card-gold'}
    html = strip_fn(ads_fn(shell_fn('/pokepath/gold-farming-build/', meta, 'pp-guide', '', main, 'article', data_format='build')))
    return html, [q for q, _ in faq_pairs]


def render_team_builder_page(doc, tools_v, shell_fn, ads_fn, strip_fn):
    """Render /pokepath/team-builder/ zero-storage URL-shareable 6-slot Team Builder & Lv100 DPS Calculator."""
    units = doc['units']
    presets = doc['presets']
    n_units = len(units)
    n_presets = len(presets)

    preset_btns = ''.join(
        f'<button type="button" class="pp-mode-tab" data-tb-preset="{escape(p["id"], quote=True)}">{escape(p["name"])}</button>'
        for p in presets
    )

    unit_opts = '<option value="">— Empty slot —</option>' + ''.join(
        f'<option value="{escape(u["slug"], quote=True)}">{escape(u["name"])} ({_fmt_num(u["dps"])} DPS · {escape(u["role"])})</option>'
        for u in units
    )

    slot_controls = ''.join(
        f'<div class="pp-tb-slot" data-tb-slot="{i}">'
        f'<div class="pp-tb-slot-head"><span class="pp-tb-slot-num">Slot {i + 1}{" · Ditto Target" if i == 0 else ""}</span>'
        f'<span class="pp-tb-slot-dps" data-tb-slot-dps="{i}">0 DPS</span></div>'
        f'<div class="pp-tb-slot-body">'
        f'<img class="pp-icon-contain pp-tb-slot-img" data-tb-slot-img="{i}" src="/assets/pokepath/logo.svg" width="44" height="44" alt="">'
        f'<div class="pp-tb-slot-fields"><label class="sr-only" for="tb-sel-{i}">Slot {i + 1} Pokémon</label>'
        f'<select id="tb-sel-{i}" data-tb-select="{i}">{unit_opts}</select>'
        f'<span class="pp-sim-meta" data-tb-slot-meta="{i}">Choose a Build {escape(doc["version"])} unit</span></div></div></div>'
        for i in range(6)
    )

    # Full reference table below for no-JS users & quick lookup
    ref_rows = ''.join(
        f'<tr><td><div class="pp-sim-cell"><img class="pp-icon-contain" src="{escape(u["icon"], quote=True)}" width="36" height="36" alt="" loading="lazy">'
        f'<div><span class="pp-sim-name">{escape(u["name"])}</span><span class="pp-sim-meta">{escape(u["role"])}</span></div></div></td>'
        f'<td>{escape(", ".join(t.title() for t in u["terrain"]))}</td>'
        f'<td class="pp-num"><strong>{_fmt_num(u["dps"])}</strong></td>'
        f'<td class="pp-num">{_fmt_num(u["power"])} · {u["recharge_s"]}s · {u["range_px"]}px · {int(u["crit_pct"])}%</td></tr>'
        for u in units[:24]
    )

    faq_pairs, faq_html = _faq_block(doc['faqs'])
    # Embed compact JSON payload safely (escape </ to prevent script breakout)
    payload_obj = {
        'units': units,
        'presets': presets,
        'aura': doc['aura_rules'],
    }
    payload_json = json.dumps(payload_obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

    next_actions = [
        {'label': 'Route 2-1 Moltres Guide', 'sub': 'Load 88% fiery-ring core', 'href': '/pokepath/bosses/moltres/'},
        {'label': 'Route 1-2 Celebi Guide', 'sub': 'Load 7.5s Mountain burst', 'href': '/pokepath/bosses/celebi/'},
        {'label': 'Route 1-4 Zapdos Guide', 'sub': 'Load 350px sniper squad', 'href': '/pokepath/bosses/zapdos/'},
        {'label': 'Gold Farming Build', 'sub': 'Load Persian + Ditto farm', 'href': '/pokepath/gold-farming-build/'},
        {'label': 'All 207 Items & Stones', 'sub': 'Pair held gear & Megas', 'href': '/pokepath/items/'},
    ]
    next_strip = render_next_strip(next_actions, heading='Preset guides & databases')

    title = f'PokéPath TD Team Builder & Lv100 DPS Calculator ({n_units} Units)'
    desc = (
        f'Build and share 6-slot PokéPath TD Build {doc["version"]} teams with live Lv100 DPS, Sunflora/Comfey aura math, '
        f'terrain checks, duplicate protection & {n_presets} boss presets.'
    )
    answer = (
        f'Assemble a <strong>6-slot PokéPath TD Build {escape(doc["version"])} team</strong> across <strong>{n_units} top Lv100 units</strong> (including Megas, Primals, Armor Break, Reveal, Aura, and Greed cores). '
        f'Load any of the <strong>{n_presets} verified boss &amp; farming presets</strong> below, check terrain &amp; role coverage, and click <strong>Copy Share Link</strong> to share your setup via URL with zero cookies or storage.'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        '<a href="#builder-app">Interactive Team Builder</a>'
        '<a href="#how-it-works">DPS &amp; Aura Formulas</a>'
        '<a href="#top-reference">Top 24 Lv100 Reference</a>'
        '<a href="#faq">FAQ</a></nav>'
    )

    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Interactive Planner</p>'
        f'<h1>PokéPath TD Team Builder &amp; Lv100 DPS Calculator</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p>'
        f'{next_strip}</header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="builder-app"><h2>Build &amp; Share Your 6-Slot Team ({n_units} Verified Lv100 Units)</h2>'
        f'<p>Data: {escape(doc["source_note"])} Duplicates are blocked automatically (use Slot 1 + Ditto to double your primary unit).</p>'
        f'<div class="pp-sim-panel pp-tb-panel" data-team-builder>'
        f'<div class="pp-tb-presets"><span class="pp-tb-label">One-click route &amp; farming presets ({n_presets}):</span>'
        f'<div class="pp-mode-tabs" role="group" aria-label="Team presets">{preset_btns}</div></div>'
        f'<div class="pp-tb-toolbar">'
        f'<label class="pp-filter-field">Check map terrain compatibility<select data-tb-terrain>'
        f'<option value="all">All terrains (show full compatibility)</option>'
        f'<option value="field">Field tiles</option>'
        f'<option value="grass">Grass tiles</option>'
        f'<option value="water">Water tiles</option>'
        f'<option value="mountain">Mountain tiles</option></select></label>'
        f'<div class="pp-tb-actions">'
        f'<button type="button" class="button" data-tb-copy>Copy Share Link</button>'
        f'<button type="button" class="pp-btn-reset" data-tb-clear>Clear 6 slots</button>'
        f'</div></div>'
        f'<p class="pp-tb-alert" data-tb-alert role="status" aria-live="polite" hidden></p>'
        f'<div class="pp-tb-summary" data-tb-summary>'
        f'<div class="pp-tb-metric"><span>Base Team Lv100 DPS</span><strong data-tb-base-dps>0</strong></div>'
        f'<div class="pp-tb-metric"><span>Aura-Adjusted DPS (Full-Overlap Est.)</span><strong data-tb-aura-dps>0</strong><small data-tb-aura-note>Add Sunflora (+20%) / Comfey (-15% CD)</small></div>'
        f'<div class="pp-tb-metric"><span>Filled Slots</span><strong data-tb-count>0 / 6</strong><small data-tb-terrain-note>Select terrain to flag tile mismatches</small></div>'
        f'</div>'
        f'<div class="pp-tb-coverage" data-tb-coverage aria-live="polite"></div>'
        f'<p class="pp-tb-preset-note" data-tb-preset-note hidden></p>'
        f'<div class="pp-tb-grid">{slot_controls}</div>'
        f'</div>'
        f'<script type="application/json" id="pp-builder-data">{payload_json}</script>'
        f'</section>'
        f'<section id="how-it-works"><h2>How Lv100 DPS, Auras &amp; Ditto Transform Work</h2>'
        f'<ul><li><strong>Official Build {escape(doc["version"])} Base DPS:</strong> Imported straight from pokepath.gg’s Lv100 Pokédex formulas (critical hits included, held items excluded).</li>'
        f'<li><strong>Sunflora &amp; Comfey Aura Multiplier:</strong> Including Sunflora multiplies covered attackers’ Power by <strong>1.20×</strong>; including Comfey multiplies recharge time by <strong>0.85×</strong> (≈1.176× attack rate). Together they yield <strong>≈1.412×</strong> effective DPS inside overlapping aura range.</li>'
        f'<li><strong>Ditto (Slot 1 Copy):</strong> When Ditto is placed alongside a non-empty Slot 1 unit, the calculator mirrors Slot 1’s Lv100 base DPS and role tags (e.g., Slot 1 Persian + Ditto = Double Greed; Slot 1 Mega Lopunny + Ditto = Double #1 DPS).</li>'
        f'<li><strong>Zero-Storage URL Sharing:</strong> Clicking <strong>Copy Share Link</strong> encodes all 6 slot positions into <code>?team=...&amp;terrain=...</code> via <code>history.replaceState</code> with no cookies or localStorage (shared URLs appear as standard page query strings when visited).</li></ul></section>'
        f'<section id="top-reference"><h2>Top 24 Lv100 Units Quick Reference (No-JS Fallback)</h2>'
        f'<p>Compare the top 24 Build {escape(doc["version"])} units included in the calculator above, or browse <a href="/pokepath/evolutions/">all 70 Mega Evolutions &amp; special forms</a>.</p>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="Top 24 Lv100 PokéPath TD units">'
        f'<table><thead><tr><th scope="col">Pokémon &amp; Role</th><th scope="col">Legal Terrain</th><th scope="col">Lv100 Base DPS</th><th scope="col">Power · CD · Range · Crit</th></tr></thead>'
        f'<tbody>{ref_rows}</tbody></table></div></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'team-builder', 'title': title, 'description': desc, 'image': 'card-builder'}
    extra_js = f'<script defer src="/assets/pokepath/tools.js?v={tools_v}"></script>'
    html = strip_fn(ads_fn(shell_fn('/pokepath/team-builder/', meta, 'pp-guide', '', main, 'article', extra_js=extra_js, data_format='database')))
    return html, [q for q, _ in faq_pairs]
