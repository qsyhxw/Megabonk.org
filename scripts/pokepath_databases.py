"""Render 1.8.2 interactive F4 database pages & upgraded data hubs for PokéPath TD.

Pure Python standard library only (00 §0.2 #9). Every count in headings, meta descriptions,
first-screen answers, tab badges, filter status bars, and FAQs is dynamically derived from
the corresponding data/pokepath-*.json array.
"""
from html import escape


def fmt_num(n):
    try:
        v = float(n)
    except (TypeError, ValueError):
        return '—'
    if v <= 0:
        return '—'
    if v.is_integer():
        return f'{int(v):,}'
    return f'{v:,.1f}'


def fmt_price(price, acq):
    p = int(price or 0)
    if acq == 'challenge':
        if p > 0:
            return f'{p} Ribbons'
        return 'Challenge'
    if p <= 0:
        return 'Free / Unlock'
    return f'{p:,}g'


def items_counts(doc):
    arr = doc['items']
    n_items = len(arr)
    n_shop = sum(1 for x in arr if x.get('acquisition') == 'shop')
    n_challenge = sum(1 for x in arr if x.get('acquisition') == 'challenge')
    n_secret = sum(1 for x in arr if x.get('acquisition') not in ('shop', 'challenge'))
    n_mega = sum(1 for x in arr if x.get('tier') == 'mega')
    n_primal_orbs = sum(1 for x in arr if x.get('slug') in ('red-orb', 'blue-orb'))
    n_mega_stones = n_mega - n_primal_orbs
    return n_items, n_shop, n_challenge, n_secret, n_mega, n_mega_stones, n_primal_orbs


def evo_counts(doc):
    arr = doc['entries']
    n_total = len(arr)
    n_mega = sum(1 for x in arr if x.get('group') == 'mega')
    n_primal = sum(1 for x in arr if x.get('group') == 'primal')
    n_item = sum(1 for x in arr if x.get('group') == 'item-unlock')
    n_form = sum(1 for x in arr if x.get('group') == 'special-form')
    return n_total, n_mega, n_primal, n_item, n_form


def boss_counts(doc):
    arr = doc['entries']
    n_total = len(arr)
    n_main = sum(1 for x in arr if not x.get('is_secret'))
    n_secret = sum(1 for x in arr if x.get('is_secret'))
    n_w1_5 = sum(1 for x in arr if 1 <= int(x.get('world') or 0) <= 5)
    n_w6_10 = sum(1 for x in arr if 6 <= int(x.get('world') or 0) <= 10)
    n_w11_12 = sum(1 for x in arr if 11 <= int(x.get('world') or 0) <= 12)
    return n_total, n_main, n_secret, n_w1_5, n_w6_10, n_w11_12


def chal_counts(doc):
    arr = doc['rows']
    n_routes = len(arr)
    n_mega = sum(1 for x in arr if x.get('has_mega_stone'))
    n_w1_6 = sum(1 for x in arr if 1 <= int(x.get('world') or 0) <= 6)
    n_w7_12 = sum(1 for x in arr if 7 <= int(x.get('world') or 0) <= 12)
    return n_routes, n_mega, n_w1_6, n_w7_12


def secret_counts(doc):
    arr = doc['entries']
    n_total = len(arr)
    n_maps = sum(1 for x in arr if x.get('category') == 'secret-map')
    n_hidden = sum(1 for x in arr if x.get('category') == 'hidden-pokemon')
    n_paradox = sum(1 for x in arr if x.get('category') == 'paradox')
    n_hitems = sum(1 for x in arr if x.get('category') == 'hidden-item')
    n_iunlock = sum(1 for x in arr if x.get('category') == 'item-unlock')
    return n_total, n_maps, n_hidden, n_paradox, n_hitems, n_iunlock


def _faq_block(faqs, fmt_vars):
    pairs = []
    html = []
    for item in faqs:
        q = item['q'].format(**fmt_vars)
        a = item['a'].format(**fmt_vars)
        pairs.append((q, a))
        html.append(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>')
    return pairs, f'<section id="faq"><h2>Frequently Asked Questions</h2><div class="pp-faq-list">{"".join(html)}</div></section>'


def render_items_page(doc, tools_v, shell_fn, ads_fn, strip_fn):
    arr = doc['items']
    n_items, n_shop, n_challenge, n_secret, n_mega, n_mega_stones, n_primal_orbs = items_counts(doc)
    by_slug = {x['slug']: x for x in arr}

    tabs = [
        ('all', f'All Items ({n_items})'),
        ('shop', f'Shop ({n_shop})'),
        ('challenge', f'Challenge ({n_challenge})'),
        ('mega', f'Mega & Primal ({n_mega})'),
        ('secret', f'Hidden & Special ({n_secret})'),
    ]
    tabs_html = ''.join(
        f'<button type="button" class="pp-mode-tab{" is-active" if i == 0 else ""}" '
        f'data-db-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(lbl)}</button>'
        for i, (k, lbl) in enumerate(tabs)
    )

    rows_html = []
    for it in arr:
        acq = it.get('acquisition', 'other')
        tier = it.get('tier', 'common')
        tab_tags = [acq]
        if tier == 'mega':
            tab_tags.append('mega')
        if acq not in ('shop', 'challenge'):
            tab_tags.append('secret')
        badge_cls = 'pp-tag-mega' if tier == 'mega' else ('pp-tag-secret' if acq == 'secret' else 'pp-tag-revival')
        is_orb = it.get('slug') in ('red-orb', 'blue-orb')
        badge_txt = 'Primal Orb' if is_orb else ('Mega Stone' if tier == 'mega' else it.get('acquisition_label', 'Item'))
        price_str = fmt_price(it.get('price', 0), acq)
        price_num = int(it.get('price', 0) or 0) if acq == 'shop' else 0
        compat_num = int(it.get('compat_count', 0) or 0)
        eff = it.get('effect') or '—'
        acq_det = it.get('acquisition_detail') or it.get('acquisition_label', '—')
        compat_txt = it.get('compat_sample') or 'All eligible'
        rows_html.append(
            f'<tr id="item-{escape(it["slug"], quote=True)}" data-slug="{escape(it["slug"], quote=True)}" '
            f'data-order="{int(it["rank"])}" data-name="{escape(it["name"], quote=True)}" '
            f'data-tabs="{escape(",".join(tab_tags), quote=True)}" data-filter="{escape(tier, quote=True)}" '
            f'data-num="{price_num}" data-num2="{compat_num}">'
            f'<td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(it["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(it["name"])} <span class="pp-tag {badge_cls}">{escape(badge_txt)}</span></span>'
            f'<span class="pp-sim-meta">{escape(compat_txt)}</span></div></div></td>'
            f'<td><strong>{escape(acq_det)}</strong></td>'
            f'<td class="pp-num"><strong>{escape(price_str)}</strong></td>'
            f'<td class="pp-desc-col">{escape(eff)}</td>'
            f'</tr>'
        )

    pick_cards = []
    for pk in doc.get('key_picks', []):
        it = by_slug.get(pk['slug'])
        if not it:
            continue
        pick_cards.append(
            f'<article class="pp-pick-card"><div class="pp-pick-head">'
            f'<img class="pp-icon-contain" src="{escape(it["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-pick-need">{escape(pk["need"])}</span>'
            f'<a class="pp-pick-title" href="#item-{escape(it["slug"], quote=True)}">{escape(it["name"])}</a></div></div>'
            f'<p>{escape(pk["reason"])}</p></article>'
        )

    fmt_vars = {
        'n_items': n_items,
        'n_shop': n_shop,
        'n_challenge': n_challenge,
        'n_secret': n_secret,
        'n_mega': n_mega,
        'n_mega_stones': n_mega_stones,
        'n_primal_orbs': n_primal_orbs,
    }
    faq_pairs, faq_html = _faq_block(doc['faqs'], fmt_vars)

    title = f'PokéPath TD Items List — All {n_items} Items & Mega Stones'
    desc = (
        f'Search all {n_items} PokéPath TD 1.8.2 items ({n_shop} Shop, {n_challenge} Challenge, '
        f'{n_mega_stones} Mega Stones & {n_primal_orbs} Primal Orbs): prices, effects, and hidden stones.'
    )
    answer = (
        f'Filter all <strong>{n_items} PokéPath TD 1.8.2 items</strong> below across <strong>{n_shop} Shop items</strong>, '
        f'<strong>{n_challenge} Challenge rewards</strong>, <strong>{n_mega_stones} Mega Stones</strong>, and <strong>{n_primal_orbs} Primal Orbs</strong>. '
        f'Prioritize <strong>Silph Scope</strong> for invisible bosses, <strong>Amulet Coin</strong> for farming, and <strong>Segmental’s Bicycle</strong> for the Wave Manager.'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        f'<a href="#items-table">All {n_items} Items</a>'
        '<a href="#key-items">Essential Items</a>'
        '<a href="#hidden-stones">Hidden Mega Stones</a>'
        '<a href="#faq">FAQ</a></nav>'
    )
    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Database</p>'
        f'<h1>PokéPath TD Items &amp; Mega Stones ({n_items} Total)</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p></header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="items-table"><h2>All {n_items} PokéPath TD Items (Build {escape(doc["version"])})</h2>'
        f'<p>Data: official pokepath.gg items database ({escape(doc["version"])}, checked {escape(doc["updated_display"])}). '
        f'Switch tabs to isolate Shop gear, Challenge Ribbons rewards, or all {n_mega_stones} Mega Stones and {n_primal_orbs} Primal Orbs.</p>'
        f'<div class="pp-sim-panel" data-db-tool data-db-noun="PokéPath TD items" data-db-prefix="item-">'
        f'<div class="pp-mode-tabs" role="group" aria-label="Filter items by source">{tabs_html}</div>'
        f'<div class="pp-filter-bar">'
        f'<label class="pp-filter-field">Search item, effect, route, or Pokémon<input type="search" data-db-search placeholder="e.g. Silph, Bicycle, Route 1-3, Burn, crit, Mega"></label>'
        f'<label class="pp-filter-field">Item tier<select data-db-filter>'
        f'<option value="">All tiers</option><option value="common">Standard / Common</option>'
        f'<option value="mega">Mega Stones &amp; Primal Orbs ({n_mega})</option><option value="special">Special / Utility</option></select></label>'
        f'<label class="pp-filter-field">Sort by<select data-db-sort>'
        f'<option value="order">Alphabetical (Default)</option><option value="num-desc">Shop Price (High → Low)</option>'
        f'<option value="num-asc">Shop Price (Low → High)</option><option value="num2-desc">Most Compatible Pokémon</option></select></label>'
        f'</div>'
        f'<div class="pp-filter-status"><span data-db-status aria-live="polite">Showing {n_items} of {n_items} PokéPath TD items.</span>'
        f'<button type="button" class="pp-btn-reset" data-db-reset>Reset filters</button></div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéPath TD items database">'
        f'<table class="pp-db-table"><thead><tr><th scope="col">Item &amp; Compatibility</th>'
        f'<th scope="col">Acquisition</th><th scope="col">Cost / Ribbons</th><th scope="col">Effect</th></tr></thead>'
        f'<tbody data-db-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="4">No items matched those filters. Click Reset filters to show all {n_items} items.</td></tr>'
        f'</tbody></table></div></div></section>'
        f'<section id="key-items"><h2>Essential Items to Prioritize First</h2>'
        f'<p>Click any essential item below to jump straight to its full entry in the table above.</p>'
        f'<div class="pp-pick-grid">{"".join(pick_cards)}</div></section>'
        f'<section id="hidden-stones"><h2>Hidden Mega Stones (Beedrillite &amp; Gengarite)</h2>'
        f'<p>Unlike standard Mega Stones earned from <a href="/pokepath/challenges/">Challenge Mode rewards</a> or the Shop, two Mega Stones are hidden directly in route scenery. Both require normal mode (outside Challenge mode) between waves:</p>'
        f'<ul><li><strong><a href="#item-beedrillite">Beedrillite</a> (Route 9-2):</strong> Click the small stone in the leftmost hay trough at the top of Route 9-2.</li>'
        f'<li><strong><a href="#item-gengarite">Gengarite</a> (Route 3-1):</strong> Click the small purple object just left of the red railway sign by the upper-right tunnel on Route 3-1.</li></ul>'
        f'<p>See the <a href="/pokepath/evolutions/">Mega Evolutions &amp; Forms database</a> to compare Lv100 DPS for every Mega Stone holder, or check <a href="/pokepath/secret-pokemon/">hidden Pokémon unlocks</a> for all secret triggers.</p></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'items', 'title': title, 'description': desc, 'image': 'card-items'}
    extra_js = f'<script defer src="/assets/pokepath/tools.js?v={tools_v}"></script>'
    html = strip_fn(ads_fn(shell_fn('/pokepath/items/', meta, 'pp-guide', '', main, 'article', extra_js=extra_js, data_format='database')))
    return html, [q for q, _ in faq_pairs]


def render_evolutions_page(doc, tools_v, shell_fn, ads_fn, strip_fn):
    arr = doc['entries']
    n_total, n_mega, n_primal, n_item, n_form = evo_counts(doc)

    tabs = [
        ('all', f'All Special ({n_total})'),
        ('mega', f'Mega Evolutions ({n_mega})'),
        ('primal', f'Primal ({n_primal})'),
        ('item-unlock', f'Item Unlocks ({n_item})'),
        ('special-form', f'Special Forms ({n_form})'),
    ]
    tabs_html = ''.join(
        f'<button type="button" class="pp-mode-tab{" is-active" if i == 0 else ""}" '
        f'data-db-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(lbl)}</button>'
        for i, (k, lbl) in enumerate(tabs)
    )

    rows_html = []
    for e in arr:
        grp = e['group']
        bcls = 'pp-tag-mega' if grp in ('mega', 'primal') else ('pp-tag-secret' if grp == 'item-unlock' else 'pp-tag-revival')
        terrains = [t.strip().lower() for t in (e.get('terrain') or '').split(',') if t.strip()]
        dps_val = float(e.get('dps') or 0)
        pow_val = float(e.get('power') or 0)
        stat_line = (
            f'<strong>{fmt_num(dps_val)} DPS</strong>'
            f'<span class="pp-sim-meta">Pwr {fmt_num(pow_val)} · {e["recharge_s"]}s · {e["range_px"]}px · {e["crit_pct"]}% crit</span>'
            if dps_val > 0 else
            f'<strong>Utility / Special</strong><span class="pp-sim-meta">Pwr {fmt_num(pow_val)} · {e["range_px"]}px</span>'
        )
        req_html = escape(e['requirement'])
        if e.get('stone_slug'):
            req_html += f' <a class="pp-sim-guide-link" href="/pokepath/items/?item={escape(e["stone_slug"], quote=True)}">View {escape(e["stone_name"])} →</a>'
        rows_html.append(
            f'<tr id="evo-{escape(e["slug"], quote=True)}" data-slug="{escape(e["slug"], quote=True)}" '
            f'data-order="{int(e["rank"])}" data-name="{escape(e["name"], quote=True)}" '
            f'data-tabs="{escape(grp, quote=True)}" data-filter="{escape(",".join(terrains), quote=True)}" '
            f'data-num="{dps_val}" data-num2="{pow_val}">'
            f'<td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(e["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(e["name"])} <span class="pp-tag {bcls}">{escape(e["group_label"])}</span></span>'
            f'<span class="pp-sim-meta">{escape(e.get("ability") or "Standard")} · {escape(e.get("terrain") or "—")}</span></div></div></td>'
            f'<td class="pp-desc-col">{req_html}</td>'
            f'<td class="pp-stat-col pp-num">{stat_line}</td>'
            f'</tr>'
        )

    fmt_vars = {'n_total': n_total, 'n_mega': n_mega, 'n_primal': n_primal, 'n_item': n_item, 'n_form': n_form}
    faq_pairs, faq_html = _faq_block(doc['faqs'], fmt_vars)

    title = f'PokéPath TD Mega Evolutions & Special Forms ({n_total} List)'
    desc = (
        f'Compare all {n_mega} Mega Evolutions, {n_primal} Primal Reversions, {n_item} item unlocks (Inkay, Gholdengo) '
        f'and {n_form} form switches in PokéPath TD 1.8.2 with Lv100 DPS.'
    )
    answer = (
        f'PokéPath TD 1.8.2 includes <strong>{n_mega} Mega Evolutions</strong>, <strong>{n_primal} Primal Reversions</strong> (Red Orb on Route 12-4, Blue Orb on Route 11-4), '
        f'<strong>{n_item} item unlocks</strong> (including Inkay + Inverter → Malamar), and <strong>{n_form} special forms</strong>. '
        f'Filter all <strong>{n_total} special entries</strong> by category, terrain, or Lv100 base DPS below.'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        f'<a href="#evo-table">All {n_total} Megas &amp; Forms</a>'
        '<a href="#special-rules">Inkay, Lycanroc &amp; Form Rules</a>'
        '<a href="#faq">FAQ</a></nav>'
    )
    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Database</p>'
        f'<h1>PokéPath TD Mega Evolutions, Primals &amp; Special Forms</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p></header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="evo-table"><h2>All {n_total} Mega Evolutions, Primals &amp; Special Forms</h2>'
        f'<p>Data: official pokepath.gg Pokédex ({doc["total_pokedex"]} total entries, {doc["total_standard_evolutions"]} standard level evolutions) &amp; Secrets guide (Build {escape(doc["version"])}, checked {escape(doc["updated_display"])}). Base Lv100 DPS excludes items and support auras.</p>'
        f'<div class="pp-sim-panel" data-db-tool data-db-noun="Mega &amp; special evolutions" data-db-prefix="evo-">'
        f'<div class="pp-mode-tabs" role="group" aria-label="Filter evolutions by type">{tabs_html}</div>'
        f'<div class="pp-filter-bar">'
        f'<label class="pp-filter-field">Search Pokémon, Mega Stone, route, or ability<input type="search" data-db-search placeholder="e.g. Lopunny, Inkay, Lycanroc, Route 12-4, Shedinja"></label>'
        f'<label class="pp-filter-field">Placement terrain<select data-db-filter>'
        f'<option value="">All terrains</option><option value="field">Field</option><option value="grass">Grass</option>'
        f'<option value="water">Water</option><option value="mountain">Mountain</option></select></label>'
        f'<label class="pp-filter-field">Sort by<select data-db-sort>'
        f'<option value="order">Category &amp; Top DPS (Default)</option><option value="num-desc">Lv100 DPS (High → Low)</option>'
        f'<option value="num2-desc">Base Power (High → Low)</option><option value="name">Name (A–Z)</option></select></label>'
        f'</div>'
        f'<div class="pp-filter-status"><span data-db-status aria-live="polite">Showing {n_total} of {n_total} Mega &amp; special evolutions.</span>'
        f'<button type="button" class="pp-btn-reset" data-db-reset>Reset filters</button></div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéPath TD Mega Evolutions and special forms table">'
        f'<table class="pp-db-table"><thead><tr><th scope="col">Pokémon &amp; Terrain</th>'
        f'<th scope="col">Unlock / Mega Stone Requirement</th><th scope="col">Lv100 Base Stats</th></tr></thead>'
        f'<tbody data-db-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="3">No evolutions matched those filters. Click Reset filters to show all {n_total} entries.</td></tr>'
        f'</tbody></table></div></div></section>'
        f'<section id="special-rules"><h2>Non-Standard Evolutions &amp; Form Switching Checklist</h2>'
        f'<ul><li><strong>Form switching (Lycanroc, Aegislash, Armarouge/Ceruledge, Flapple/Appletun, Frillish, Glalie/Froslass, Gardevoir/Gallade, Scyther/Scizor):</strong> Open the unit’s <strong>Unit Data</strong> panel and click the form sprite in the bottom-right corner. The Pokémon must not be deployed or Mega-Evolved.</li>'
        f'<li><strong>Inkay → Malamar:</strong> Buy the <strong>Inverter</strong> in the Shop and level Inkay to 30+ while holding it (or equip Inverter at level 30+).</li>'
        f'<li><strong>Gholdengo &amp; Regional Item Unlocks:</strong> Buy Gimmighoul in the Shop for Gholdengo. Equipping Icy Rock (Sandslash), Strange Idol (Corsola), Ancient Sword (Samurott), or Poison Barb (Weavile) adds the regional form without replacing the holder.</li>'
        f'<li><strong>Primal Groudon &amp; Primal Kyogre:</strong> Earn 5 Challenge Ribbons on Route 12-4 for the Red Orb (Primal Groudon) and 5 Challenge Ribbons on Route 11-4 for the Blue Orb (Primal Kyogre). Track every ribbon reward on the <a href="/pokepath/challenges/">Challenge Mode rewards page</a>.</li></ul>'
        f'<p>Pair these stats with our <a href="/pokepath/best-pokemon/">team role &amp; Lv100 DPS picks</a> or look up every stone’s route in the <a href="/pokepath/items/">full items database</a>.</p></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'evolutions', 'title': title, 'description': desc, 'image': 'card-evo'}
    extra_js = f'<script defer src="/assets/pokepath/tools.js?v={tools_v}"></script>'
    html = strip_fn(ads_fn(shell_fn('/pokepath/evolutions/', meta, 'pp-guide', '', main, 'article', extra_js=extra_js, data_format='database')))
    return html, [q for q, _ in faq_pairs]


def render_challenges_page(doc, tools_v, shell_fn, ads_fn, strip_fn):
    arr = doc['rows']
    n_routes, n_mega, n_w1_6, n_w7_12 = chal_counts(doc)

    tabs = [
        ('all', f'All {n_routes} Routes'),
        ('mega', f'Mega Stone Routes ({n_mega})'),
        ('w1-6', f'Worlds 1–6 ({n_w1_6})'),
        ('w7-12', f'Worlds 7–12 ({n_w7_12})'),
    ]
    tabs_html = ''.join(
        f'<button type="button" class="pp-mode-tab{" is-active" if i == 0 else ""}" '
        f'data-db-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(lbl)}</button>'
        for i, (k, lbl) in enumerate(tabs)
    )

    world_opts = ''.join(f'<option value="w{w}">World {w}</option>' for w in range(1, 13))
    rows_html = []
    for r in arr:
        w = int(r['world'])
        tab_tags = ['w1-6' if w <= 6 else 'w7-12']
        if r.get('has_mega_stone'):
            tab_tags.append('mega')
        item_cell = (
            f'<div class="pp-sim-cell"><img class="pp-icon-contain" src="{escape(r["item_icon"], quote=True)}" width="36" height="36" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(r["item_detail"])}</span>'
            f'<span class="pp-sim-meta">{"Mega Stone / Orb" if r.get("has_mega_stone") else "Challenge Item"}</span></div></div>'
            if r.get('item_icon') else
            f'<span>{escape(r["item_detail"])}</span>'
        )
        rows_html.append(
            f'<tr id="chal-{escape(r["slug"], quote=True)}" data-slug="{escape(r["slug"], quote=True)}" '
            f'data-order="{int(r["rank"])}" data-name="{escape(r["route_name"], quote=True)}" '
            f'data-tabs="{escape(",".join(tab_tags), quote=True)}" data-filter="w{w}" '
            f'data-num="{int(r["stars"])}" data-num2="{w}">'
            f'<td><strong>{escape(r["route_name"])}</strong>'
            f'<span class="pp-sim-meta">World {w} · {int(r["stars"]):,} stars · Boss: {escape(r["boss_name"])}</span></td>'
            f'<td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(r["pokemon_icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(r["pokemon_name"])}</span>'
            f'<span class="pp-sim-meta">3 Challenge Ribbons</span></div></div></td>'
            f'<td class="pp-desc-col">{item_cell}</td>'
            f'</tr>'
        )

    fmt_vars = {'n_routes': n_routes, 'n_mega': n_mega, 'n_w1_6': n_w1_6, 'n_w7_12': n_w7_12}
    faq_pairs, faq_html = _faq_block(doc['faqs'], fmt_vars)

    title = f'PokéPath TD Challenge Mode — All {n_routes} Route Rewards'
    desc = (
        f'Unlock Challenge Mode (540 stars, 30 Pokémon, boss clear) and look up all {n_routes} PokéPath TD 1.8.2 '
        f'route Pokémon rewards plus {n_mega} Mega Stone routes.'
    )
    answer = (
        f'Challenge Mode unlocks after earning <strong>540 stars</strong>, owning <strong>30+ Pokémon</strong>, and beating the <strong>Wave-100 boss</strong> on that route. '
        f'Earn <strong>3 Ribbons</strong> to claim each route’s Pokémon across all <strong>{n_routes} routes</strong>, and <strong>5 Ribbons</strong> for Mega Stones or Primal Orbs on <strong>{n_mega} routes</strong>.'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        f'<a href="#challenge-table">All {n_routes} Route Rewards</a>'
        '<a href="#unlock-rules">Unlock &amp; Draft Rules</a>'
        '<a href="#faq">FAQ</a></nav>'
    )
    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Database</p>'
        f'<h1>PokéPath TD Challenge Mode &amp; Route Rewards</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p></header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="challenge-table"><h2>All {n_routes} Route Challenge Rewards (Worlds 1–12)</h2>'
        f'<p>Data: official pokepath.gg Secrets &amp; Unlocks and Items databases (Build {escape(doc["version"])}, checked {escape(doc["updated_display"])}). '
        f'Ribbons are an unlock threshold, not a spent currency—you do not need to stack multiple challenges simultaneously.</p>'
        f'<div class="pp-sim-panel" data-db-tool data-db-noun="route challenge tables" data-db-prefix="chal-">'
        f'<div class="pp-mode-tabs" role="group" aria-label="Filter challenges by world or reward">{tabs_html}</div>'
        f'<div class="pp-filter-bar">'
        f'<label class="pp-filter-field">Search route, Pokémon, Mega Stone, or boss<input type="search" data-db-search placeholder="e.g. Abra, Dratini, Absolite, Route 1-3, Red Orb"></label>'
        f'<label class="pp-filter-field">Filter by World<select data-db-filter><option value="">All Worlds (1–12)</option>{world_opts}</select></label>'
        f'<label class="pp-filter-field">Sort by<select data-db-sort>'
        f'<option value="order">Route Order (1-1 → 12-4)</option><option value="num-asc">Stars Required (Low → High)</option>'
        f'<option value="num-desc">Stars Required (High → Low)</option><option value="name">Route Name</option></select></label>'
        f'</div>'
        f'<div class="pp-filter-status"><span data-db-status aria-live="polite">Showing {n_routes} of {n_routes} route challenge tables.</span>'
        f'<button type="button" class="pp-btn-reset" data-db-reset>Reset filters</button></div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéPath TD Challenge Mode rewards table">'
        f'<table class="pp-db-table"><thead><tr><th scope="col">Route &amp; Boss</th>'
        f'<th scope="col">3-Ribbon Pokémon Reward</th><th scope="col">Challenge Item / Mega Stone Reward</th></tr></thead>'
        f'<tbody data-db-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="3">No routes matched those filters. Click Reset filters to show all {n_routes} routes.</td></tr>'
        f'</tbody></table></div></div></section>'
        f'<section id="unlock-rules"><h2>Unlock Prerequisites &amp; Patch 1.8.2 Draft Challenge Update</h2>'
        f'<ol><li><strong>540 total stars</strong> across your unlocked routes.</li>'
        f'<li><strong>30 or more Pokémon</strong> in your box.</li>'
        f'<li><strong>Wave-100 boss defeated</strong> on the specific route you want to challenge.</li></ol>'
        f'<p>You can complete individual challenges one at a time to accumulate ribbons. In <strong>Patch 1.8.2</strong> (13 December 2026), Draft Challenge was updated so <strong>Lunala, Unown, and Spectrier</strong> can now appear as Frisk Pokémon picks.</p>'
        f'<p>Need boss recruitment rules before attempting challenges? Check our <a href="/pokepath/route-bosses/">Worlds 1–12 route bosses guide</a>, <a href="/pokepath/route-1-3/">Route 1-3 Lunala checks</a>, or <a href="/pokepath/items/">full items database</a>.</p></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'challenges', 'title': title, 'description': desc, 'image': 'card-challenges'}
    extra_js = f'<script defer src="/assets/pokepath/tools.js?v={tools_v}"></script>'
    html = strip_fn(ads_fn(shell_fn('/pokepath/challenges/', meta, 'pp-guide', '', main, 'article', extra_js=extra_js, data_format='database')))
    return html, [q for q, _ in faq_pairs]


def render_secrets_page(doc, tools_v, shell_fn, ads_fn, strip_fn, figure_fn=None):
    """Upgrade /pokepath/secret-pokemon/ to full 1.8.2 interactive database while PROTECTING TDK/H1/URL/canonical (00 §5A)."""
    arr = doc['entries']
    n_total, n_maps, n_hidden, n_paradox, n_hitems, n_iunlock = secret_counts(doc)

    tabs = [
        ('all', f'All Secrets ({n_total})'),
        ('secret-map', f'Secret Maps ({n_maps})'),
        ('hidden-pokemon', f'Hidden Pokémon ({n_hidden})'),
        ('paradox', f'Paradox Puzzles ({n_paradox})'),
        ('hidden-item', f'Hidden Items ({n_hitems})'),
        ('item-unlock', f'Item Unlocks ({n_iunlock})'),
    ]
    tabs_html = ''.join(
        f'<button type="button" class="pp-mode-tab{" is-active" if i == 0 else ""}" '
        f'data-db-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(lbl)}</button>'
        for i, (k, lbl) in enumerate(tabs)
    )

    rows_html = []
    for e in arr:
        cat = e['category']
        bcls = 'pp-tag-mega' if cat == 'paradox' else ('pp-tag-secret' if cat in ('secret-map', 'hidden-item') else 'pp-tag-revival')
        rows_html.append(
            f'<tr id="sec-{escape(e["slug"], quote=True)}" data-slug="{escape(e["slug"], quote=True)}" '
            f'data-order="{int(e["rank"])}" data-name="{escape(e["name"], quote=True)}" '
            f'data-tabs="{escape(cat, quote=True)}" data-filter="{escape(cat, quote=True)}" data-num="{int(e["rank"])}">'
            f'<td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(e["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(e["name"])} <span class="pp-tag {bcls}">{escape(e["category_label"])}</span></span>'
            f'<span class="pp-sim-meta">{escape(e["location"])}</span></div></div></td>'
            f'<td class="pp-desc-col">{escape(e["how_to"])}</td>'
            f'</tr>'
        )

    fmt_vars = {'n_total': n_total, 'n_maps': n_maps, 'n_hidden': n_hidden, 'n_paradox': n_paradox, 'n_hitems': n_hitems, 'n_iunlock': n_iunlock}
    faq_pairs, faq_html = _faq_block(doc['faqs'], fmt_vars)

    # PROTECTED TDK & H1 (00 §5A): exact original strings retained!
    title = 'PokéPath TD Secret Pokémon — Hidden Triggers and Unlock Checks'
    desc = 'Find hidden Pokémon by route, settings and reward type. Check normal mode, wave repeat, map victory and save-linked codes before retrying.'
    answer = (
        f'For scenery secrets and hidden Mega Stones, leave Challenge mode and wait between waves. For secret maps, turn Wave Repeat off and close the victory screen after winning. '
        f'Filter all <strong>{n_total} PokéPath TD 1.8.2 secrets</strong> below ({n_maps} secret maps, {n_hidden} hidden Pokémon, {n_paradox} Paradox puzzles, {n_hitems} hidden items, and {n_iunlock} item unlocks).'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        f'<a href="#scenery">All {n_total} Secrets &amp; Puzzles</a>'
        '<a href="#menus">Paradox &amp; Menu Triggers</a>'
        '<a href="#shiny">Shiny Odds (Smeargle)</a>'
        '<a href="#missing">Missing Reward Checks</a>'
        '<a href="#faq">FAQ</a></nav>'
    )
    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Secrets</p>'
        f'<h1>Where to find hidden Pokémon in PokéPath TD</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p></header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="scenery"><h2>All {n_total} Secret Maps, Hidden Pokémon, Paradox Puzzles &amp; Items</h2>'
        f'<p>Data: official pokepath.gg Secrets &amp; Unlocks guide (Build {escape(doc["version"])}, checked {escape(doc["updated_display"])}). '
        f'Scenery clicks, Chatot’s audio settings, Luvdisc’s badges, Klefki’s escape, and hidden Mega Stones all require playing outside Challenge mode.</p>'
        f'<div class="pp-sim-panel" data-db-tool data-db-noun="PokéPath TD secrets" data-db-prefix="sec-">'
        f'<div class="pp-mode-tabs" role="group" aria-label="Filter secrets by type">{tabs_html}</div>'
        f'<div class="pp-filter-bar">'
        f'<label class="pp-filter-field">Search Pokémon, route, or trigger<input type="search" data-db-search placeholder="e.g. Iron Bundle, Bronzor, Mew, Gimmighoul, Route 7-3, Unown"></label>'
        f'<label class="pp-filter-field">Category<select data-db-filter>'
        f'<option value="">All categories</option><option value="secret-map">Secret Maps ({n_maps})</option>'
        f'<option value="hidden-pokemon">Hidden Pokémon ({n_hidden})</option><option value="paradox">Paradox Puzzles ({n_paradox})</option>'
        f'<option value="hidden-item">Hidden Items ({n_hitems})</option><option value="item-unlock">Item Unlocks ({n_iunlock})</option></select></label>'
        f'<label class="pp-filter-field">Sort by<select data-db-sort>'
        f'<option value="order">Category Order (Default)</option><option value="name">Name (A–Z)</option></select></label>'
        f'</div>'
        f'<div class="pp-filter-status"><span data-db-status aria-live="polite">Showing {n_total} of {n_total} PokéPath TD secrets.</span>'
        f'<button type="button" class="pp-btn-reset" data-db-reset>Reset filters</button></div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéPath TD secrets and hidden unlocks table">'
        f'<table class="pp-db-table"><thead><tr><th scope="col">Secret &amp; Location</th><th scope="col">Exact Unlock Condition (Build 1.8.2)</th></tr></thead>'
        f'<tbody data-db-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="2">No secrets matched that search. Click Reset filters to show all {n_total} secrets.</td></tr>'
        f'</tbody></table></div></div></section>'
        f'<section id="menus"><h2>Paradox Puzzles &amp; Menu Secrets Quick Reference</h2>'
        f'<ul><li><strong>Paradox Pokémon (Flutter Mane, Iron Bundle, Iron Thorns, Sandy Shocks):</strong> Open the Pokémon’s page in the official pokepath.gg Pokédex and click its artwork to start its mini-game (Light, Ice, Energy, or Magnetic puzzle). Clear the tutorial and challenge, then redeem the reward code in <strong>Menu → Data</strong>.</li>'
        f'<li><strong>Chatot:</strong> Outside Challenge mode, set Master 0, Music 4, Interface 4, Effects 1.</li>'
        f'<li><strong>Unown:</strong> Switch Options to the Unown font, open Unown under Towers, and enter in the search bar (press Enter each step): your game-language word for “yes”, your player name, <code>28</code>, any letter, then its English meaning (e.g. <code>P</code> → <code>Perform</code>).</li>'
        f'<li><strong>Bronzor (Route 7-3):</strong> At wave 50 outside Challenge mode, ring the bell in groups of <code>1-3-1-2-1-4-2-4-1</code> clicks (≤0.45s within a group, 0.5–3s between groups).</li></ul>'
        f'{figure_fn("route-1-3") if figure_fn else ""}</section>'
        f'<section id="shiny"><h2>If you are looking for a shiny instead</h2>'
        f'<p>Deploy <strong>Smeargle</strong> and let it hit enemies. Each hit can convert any final-evolution Pokémon you own (deployed or in the box) into a shiny. Official FAQ odds are <strong>0.011% (1 in 9,000)</strong> base and <strong>0.033% (1 in 3,000)</strong> with the <a href="/pokepath/items/?item=shiny-charm">Shiny Charm</a>. Shinies are cosmetic only, with one official exception: <strong>shiny Clefable gains +1 damage</strong>.</p></section>'
        f'<section id="missing"><h2>If a reward is missing</h2>'
        f'<p>If scenery clicks do nothing, confirm you are on the exact route, outside Challenge mode, and between waves. If a secret map clear gave no Pokémon, turn <strong>Wave Repeat off</strong> and dismiss the victory screen. For code-based rewards (including <code>WELCOME_GIFT_25</code>, <code>CHRISTMAS_2026</code>, <code>HALLOWEEN_2026</code>, <code>BOOPKABOO</code>, and MissingNo.), check the <a href="/pokepath/codes/">redemption guide</a>. For wave-100 boss recruitment conditions across Worlds 1–12, see <a href="/pokepath/route-bosses/">route bosses</a> or <a href="/pokepath/challenges/">Challenge Mode rewards</a>.</p></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'secret-pokemon', 'title': title, 'description': desc, 'image': 'route-1-3'}
    extra_js = f'<script defer src="/assets/pokepath/tools.js?v={tools_v}"></script>'
    html = strip_fn(ads_fn(shell_fn('/pokepath/secret-pokemon/', meta, 'pp-guide', '', main, 'article', extra_js=extra_js, data_format='database')))
    return html, [q for q, _ in faq_pairs]


def render_bosses_page(doc, tools_v, shell_fn, ads_fn, strip_fn):
    """Upgrade /pokepath/route-bosses/ to Worlds 1–12 (all 48 main + 8 secret = 56 bosses) while PROTECTING TDK/H1/URL/canonical (00 §5A) & legacy #early/#mid/#late/#challenge anchors."""
    arr = doc['entries']
    n_total, n_main, n_secret, n_w1_5, n_w6_10, n_w11_12 = boss_counts(doc)

    tabs = [
        ('all', f'All Bosses ({n_total})'),
        ('w1-5', f'Worlds 1–5 ({n_w1_5})'),
        ('w6-10', f'Worlds 6–10 ({n_w6_10})'),
        ('w11-12', f'Worlds 11–12 ({n_w11_12})'),
        ('secret', f'Secret Maps ({n_secret})'),
    ]
    tabs_html = ''.join(
        f'<button type="button" class="pp-mode-tab{" is-active" if i == 0 else ""}" '
        f'data-db-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(lbl)}</button>'
        for i, (k, lbl) in enumerate(tabs)
    )
    world_opts = ''.join(f'<option value="w{w}">World {w}</option>' for w in range(1, 13)) + '<option value="secret">Secret Maps</option>'

    route_detail_links = {
        '1-1': '/pokepath/route-1-1/',
        '1-2': '/pokepath/bosses/celebi/',
        '1-3': '/pokepath/route-1-3/',
        '1-4': '/pokepath/bosses/zapdos/',
        '2-1': '/pokepath/bosses/moltres/',
        '3-3': '/pokepath/route-3-3/',
        '5-1': '/pokepath/route-5-1/',
    }
    rows_html = []
    for e in arr:
        w = int(e.get('world') or 0)
        if e.get('is_secret'):
            tab_tag = 'secret'
            flt_tag = 'secret'
            bcls = 'pp-tag-secret'
        else:
            tab_tag = 'w1-5' if w <= 5 else ('w6-10' if w <= 10 else 'w11-12')
            flt_tag = f'w{w}'
            bcls = 'pp-tag-mega' if w >= 11 else 'pp-tag-revival'
        detail_a = (
            f'<a class="pp-sim-guide-link" href="{route_detail_links[e["route_code"]]}">Full route guide →</a>'
            if e.get('route_code') in route_detail_links else ''
        )
        stat_bits = [f'HP {fmt_num(e["hp"])}']
        if e.get('armor', 0) > 0:
            stat_bits.append(f'Armor {fmt_num(e["armor"])}')
        if e.get('regen', 0) > 0:
            stat_bits.append(f'Regen {fmt_num(e["regen"])}/s')
        imm_txt = e.get('immunities') or 'None listed'
        stars_txt = f'{int(e["stars"]):,} stars' if not e.get('is_secret') else 'Secret'
        rows_html.append(
            f'<tr id="boss-{escape(e["slug"], quote=True)}" data-slug="{escape(e["slug"], quote=True)}" '
            f'data-order="{int(e["rank"])}" data-name="{escape(e["boss_name"], quote=True)}" '
            f'data-tabs="{tab_tag}" data-filter="{flt_tag}" '
            f'data-num="{int(e.get("hp") or 0)}" data-num2="{int(e.get("stars") or 0)}">'
            f'<td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(e["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(e["boss_name"])} <span class="pp-tag {bcls}">{escape(e["route_name"])}</span></span>'
            f'<span class="pp-sim-meta">{escape(e["world_label"])} · {stars_txt} · {escape(e.get("terrain") or "—")}</span>'
            f'{detail_a}</div></div></td>'
            f'<td class="pp-stat-col pp-num"><strong>{" · ".join(stat_bits)}</strong>'
            f'<span class="pp-sim-meta">Immune: {escape(imm_txt)}</span></td>'
            f'<td class="pp-desc-col">{escape(e["recruit"])}</td>'
            f'</tr>'
        )

    fmt_vars = {'n_total': n_total, 'n_main': n_main, 'n_secret': n_secret, 'n_w1_5': n_w1_5, 'n_w6_10': n_w6_10, 'n_w11_12': n_w11_12}
    faq_pairs, faq_html = _faq_block(doc['faqs'], fmt_vars)

    # PROTECTED TDK & H1 (00 §5A): exact original strings retained!
    title = 'PokéPath TD Route Bosses — Clear and Recruitment Conditions'
    desc = 'Compare wave-100 boss defenses with their recruitment conditions across Worlds 1–5. Choose terrain, damage and status effects for the reward you want.'
    answer = (
        f'Pick your goal before equipping the team—a setup that wins wave 100 often misses the recruitment reward. '
        f'Filter all <strong>{n_main} main-route bosses across Worlds 1–12</strong> (including Routes 11–12) plus <strong>{n_secret} secret map bosses</strong> below.'
    )
    toc = (
        '<nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        f'<a href="#early">All {n_total} Bosses (Worlds 1–12)</a>'
        '<a href="#mid">Regi &amp; Sword of Justice Rules</a>'
        '<a href="#late">Worlds 11–12 New Bosses</a>'
        '<a href="#challenge">Challenge Selector</a>'
        '<a href="#faq">FAQ</a></nav>'
    )
    main = (
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide"><p class="eyebrow">PokéPath TD · Build {escape(doc["version"])} Boss Database</p>'
        f'<h1>Route boss counters and recruitment conditions</h1>'
        f'<div class="answer"><p>{answer}</p></div>'
        f'<p class="byline">Megabonk.org editors · Build {escape(doc["version"])} · Updated {escape(doc["updated_display"])}</p></header>'
        f'<div class="article-layout">{toc}<article class="prose">'
        f'<section id="early"><h2>All {n_total} Route &amp; Secret Map Bosses (Worlds 1–12)</h2>'
        f'<p>Data: official pokepath.gg Maps, Bestiary, and Secrets &amp; Unlocks databases (Build {escape(doc["version"])}, checked {escape(doc["updated_display"])}). '
        f'Attacker restrictions do not prevent support Pokémon from buffing; recruitment rewards do not trigger on custom maps.</p>'
        f'<div class="pp-sim-panel" data-db-tool data-db-noun="route &amp; secret bosses" data-db-prefix="boss-">'
        f'<div class="pp-mode-tabs" role="group" aria-label="Filter bosses by world group">{tabs_html}</div>'
        f'<div class="pp-filter-bar">'
        f'<label class="pp-filter-field">Search boss, route, immunity, or condition<input type="search" data-db-search placeholder="e.g. Moltres, Regigigas, Route 11-1, Invisible, Justified"></label>'
        f'<label class="pp-filter-field">Filter by World<select data-db-filter><option value="">All Worlds (1–12 + Secret)</option>{world_opts}</select></label>'
        f'<label class="pp-filter-field">Sort by<select data-db-sort>'
        f'<option value="order">Route Order (1-1 → 12-4)</option><option value="num-desc">Boss HP (High → Low)</option>'
        f'<option value="num2-asc">Stars Required (Low → High)</option><option value="name">Boss Name (A–Z)</option></select></label>'
        f'</div>'
        f'<div class="pp-filter-status"><span data-db-status aria-live="polite">Showing {n_total} of {n_total} route &amp; secret bosses.</span>'
        f'<button type="button" class="pp-btn-reset" data-db-reset>Reset filters</button></div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="PokéPath TD Worlds 1-12 route bosses table">'
        f'<table class="pp-db-table"><thead><tr><th scope="col">Boss, Route &amp; Terrain</th>'
        f'<th scope="col">HP, Armor &amp; Immunities</th><th scope="col">Recruitment / Unlock Condition</th></tr></thead>'
        f'<tbody data-db-body>{"".join(rows_html)}'
        f'<tr class="empty-row" hidden><td colspan="3">No bosses matched those filters. Click Reset filters to show all {n_total} bosses.</td></tr>'
        f'</tbody></table></div></div></section>'
        f'<section id="mid"><h2>Key Recruitment Mechanics (Regis, Swords of Justice &amp; Deep Guides)</h2>'
        f'<ul><li><strong>Dedicated wave-100 walkthroughs:</strong> <a href="/pokepath/route-1-1/">Route 1-1 (Shaymin &amp; Bicycle)</a>, <a href="/pokepath/route-1-3/">Route 1-3 (Lunala 4-second shield)</a>, <a href="/pokepath/route-3-3/">Route 3-3 (Regigigas +50% Tough Enemies)</a>, and <a href="/pokepath/route-5-1/">Route 5-1 (Tapu Koko stun cap)</a>.</li>'
        f'<li><strong>Justified rule (Keldeo 5-4, Cobalion 7-1, Terrakion 7-4, Virizion 9-3):</strong> Avoid Burn, Poison, Stun, and Slow so Justified stays inactive. Curse and Nightmare are the only listed exceptions.</li>'
        f'<li><strong>Regi checks:</strong> Regirock (2-2) forbids DoT statuses; Registeel (3-1) caps single hits at ≤500; Regice (3-2) requires blocking ≥50 crits; Regigigas (3-3) requires +50% Tough Enemies; Regidrago (10-2) and Regieleki (10-3) check late-world high HP/speed thresholds.</li></ul></section>'
        f'<section id="late"><h2>Worlds 11–12 Bosses Added in Patch 1.8.0</h2>'
        f'<p>Patch 1.8.0 added Routes 11-1 through 12-4 (3,800 to 4,500 stars) and made every boss obtainable: <strong>Suicune</strong> (11-1, Invisible/Slow immune), <strong>Lugia</strong> (11-2), <strong>Kartana</strong> (11-3), <strong>Xerneas</strong> (11-4, Blue Orb challenge route), <strong>Blacephalon</strong> (12-1), <strong>Entei</strong> (12-2), <strong>Zekrom</strong> (12-3), and <strong>Yveltal</strong> (12-4, Red Orb challenge route). Use the Worlds 11–12 tab above to check exact HP, armor, and tile layouts.</p></section>'
        f'<section id="challenge"><h2>When the challenge selector is locked</h2>'
        f'<p>You need three prerequisites: <strong>540 total stars</strong>, <strong>30+ Pokémon</strong> in your box, and a <strong>wave-100 clear on that specific map</strong>. Once unlocked, see the <a href="/pokepath/challenges/">Challenge Mode rewards directory</a> for all 48 route Pokémon and Mega Stone rewards.</p></section>'
        f'{faq_html}<p><a href="#guide">Back to top ↑</a></p></article></div></main>'
    )
    meta = {'slug': 'route-bosses', 'title': title, 'description': desc, 'image': 'route-3-3'}
    extra_js = f'<script defer src="/assets/pokepath/tools.js?v={tools_v}"></script>'
    html = strip_fn(ads_fn(shell_fn('/pokepath/route-bosses/', meta, 'pp-guide', '', main, 'article', extra_js=extra_js, data_format='database')))
    return html, [q for q, _ in faq_pairs]


def render_best_pokemon_tables(top_doc):
    """Build upgraded Lv100 role + Top DPS HTML blocks for /pokepath/best-pokemon/."""
    role_rows = []
    for u in top_doc['role_units']:
        role_rows.append(
            f'<tr><td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(u["icon"], quote=True)}" width="40" height="40" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(u["name"])}</span>'
            f'<span class="pp-sim-meta">{escape(u["terrain"])}</span></div></div></td>'
            f'<td><strong>{escape(u["role"])}</strong></td>'
            f'<td class="pp-num">{fmt_num(u["dps"])} DPS<span class="pp-sim-meta">Pwr {fmt_num(u["power"])} · {u["recharge_s"]}s</span></td>'
            f'<td class="pp-desc-col">{escape(u["note"])}</td></tr>'
        )
    role_table = (
        '<div class="table-wrap" tabindex="0" role="region" aria-label="PokéPath TD role picks with Build 1.8.2 Lv100 stats">'
        '<table class="pp-db-table"><thead><tr><th>Pokémon &amp; Terrain</th><th>Team Job</th><th>Lv100 Base</th><th>Why &amp; Placement</th></tr></thead>'
        f'<tbody>{"".join(role_rows)}</tbody></table></div>'
    )

    std_rows = []
    for u in top_doc['top_standard_dps']:
        std_rows.append(
            f'<tr><td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(u["icon"], quote=True)}" width="36" height="36" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(u["name"])}</span>'
            f'<span class="pp-sim-meta">{escape(u["acquisition"])} · {escape(u["terrain"])}</span></div></div></td>'
            f'<td class="pp-num"><strong>{fmt_num(u["dps"])}</strong></td>'
            f'<td class="pp-num">{fmt_num(u["power"])} · {u["recharge_s"]}s · {u["range_px"]}px</td>'
            f'<td>{escape(u["ability"] or "Standard")}</td></tr>'
        )
    mega_rows = []
    for u in top_doc['top_mega_dps']:
        mega_rows.append(
            f'<tr><td><div class="pp-sim-cell">'
            f'<img class="pp-icon-contain" src="{escape(u["icon"], quote=True)}" width="36" height="36" alt="" loading="lazy">'
            f'<div><span class="pp-sim-name">{escape(u["name"])}</span>'
            f'<span class="pp-sim-meta">{escape(u["terrain"])}</span></div></div></td>'
            f'<td class="pp-num"><strong>{fmt_num(u["dps"])}</strong></td>'
            f'<td class="pp-num">{fmt_num(u["power"])} · {u["recharge_s"]}s · {u["range_px"]}px</td>'
            f'<td>{escape(u["ability"] or "Standard")}</td></tr>'
        )
    dps_block = (
        '<p>There is no official global tier list because tile rules, boss immunities, and Challenge restrictions change which unit carries a route. '
        'Below are the highest base Lv100 DPS units directly from the official Build 1.8.2 Pokédex (without items or support auras) to anchor your damage core:</p>'
        '<h3>Top 12 Standard Lv100 Base DPS Units</h3>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Top 12 standard Lv100 base DPS Pokémon">'
        '<table class="pp-db-table"><thead><tr><th>Pokémon &amp; Source</th><th>Lv100 DPS</th><th>Power · Recharge · Range</th><th>Ability</th></tr></thead>'
        f'<tbody>{"".join(std_rows)}</tbody></table></div>'
        '<h3>Top 8 Mega Evolution Lv100 Base DPS Units</h3>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Top 8 Mega Evolution Lv100 base DPS Pokémon">'
        '<table class="pp-db-table"><thead><tr><th>Mega Pokémon &amp; Terrain</th><th>Lv100 DPS</th><th>Power · Recharge · Range</th><th>Ability</th></tr></thead>'
        f'<tbody>{"".join(mega_rows)}</tbody></table></div>'
        '<p>Compare every Mega Evolution, Primal Reversion, and Mega Stone route on the <a href="/pokepath/evolutions/">Mega Evolutions &amp; Forms database</a>, '
        'or check the <a href="/pokepath/items/">full items database</a> for Amulet Coin, Silph Scope, and Focus Band synergies.</p>'
    )
    return role_table, dps_block
