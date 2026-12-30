"""Vampire Survivors 2026-12-28 expansion: Codes/Spells, Arcanas & Darkanas, PowerUps, Relics, Stages, and Beginner's Guide."""
from html import escape
import json
from pathlib import Path
from game_sections import navigation
from vampire_entities_20261230 import quick_bar

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / 'data' / 'vampire-survivors-buquan-data.json'
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)
TOOLS_JS = '<script defer src="/assets/vampire-survivors/otc-tools.js"></script>'


def load_data():
    return json.loads(DATA_PATH.read_text(encoding='utf-8'))


def fig(src, alt, eager=False, width=960, height=540):
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        f'<figure class="game-image">'
        f'<img src="{src}" width="{width}" height="{height}" {load} alt="{escape(alt, quote=True)}">'
        f'</figure>'
    )


def faq_block(items):
    rows = ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in items
    )
    return f'<section id="faq"><h2>Quick answers</h2><div class="vh-faq">{rows}</div></section>'


def guide_shell(route, fmt, eyebrow, title, desc, h1, answer, lead_block, parts, faq_items, og_img, with_tools=True):
    nav = navigation(route)
    toc_links = ''.join(f'<a href="#{i}">{escape(h)}</a>' for i, h, _ in parts)
    if faq_items:
        toc_links += '<a href="#faq">Quick answers</a>'
    body = ''.join(f'<section id="{i}"><h2>{escape(h)}</h2>{content}</section>' for i, h, content in parts)
    faq_html = faq_block(faq_items) if faq_items else ''
    tools = TOOLS_JS if with_tools else ''
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org{og_img}">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/vampire-survivors/theme.css">'
        f'{AD}{tools}</head>'
        f'<body class="guide-layout vs-theme vs-guide" data-format="{fmt}">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/vampire-survivors/"><span>Vampire Survivors<small>Independent player guides</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide">'
        f'<p class="eyebrow">{escape(eyebrow)}</p>'
        f'<h1>{escape(h1)}</h1>'
        f'<div class="answer">{answer}</div>'
        f'<p class="byline">Megabonk.org · Updated 28 December 2026 · Patch 1.17.127</p>'
        f'</header>'
        f'{lead_block}'
        f'<div class="article-layout">'
        f'<nav class="toc" aria-label="On this page"><strong>On this page</strong>{toc_links}</nav>'
        f'<article class="prose">{body}{faq_html}</article>'
        f'</div></main>'
        f'<footer class="footer"></footer>'
        f'</body></html>'
    )


def codes_page(data, table):
    route = '/vampire-survivors/codes/'
    spells = data['spells']
    total = len(spells)
    unique_codes = len({s['spell'].lower() for s in spells})
    base_cnt = sum(1 for s in spells if s['pack'] == 'Base Game')
    u117_cnt = sum(1 for s in spells if s['update_117'])
    packs = sorted({s['pack'] for s in spells}, key=lambda x: (0 if x == 'Base Game' else 1, x))
    cats = sorted({s['category'] for s in spells})

    answer = (
        f'<p><strong>Use these {unique_codes} unique Vampire Survivors spell codes ({total} listed unlock entries) inside the Secrets menu (Cast Spell) to unlock base-game characters, Update 1.17 Biggus Discus content, stages, relics, Arcanas, Darkanas, and non-Castlevania DLC entries.</strong> '
        'If you have not unlocked Forbidden Scrolls of Morbane yet, click the 9th relic slot (Yellow Sign, pink background) in Collection seven times to open Secrets for the current session. '
        'Ode to Castlevania DLC spells (113 unique codes) live on their own dedicated page linked below.</p>'
    )

    quick_codes = [
        ('ihaveaverygreatfriend', 'Biggus Discus stage (Update 1.17)', 'Unlocks stage + Hyper toggle'),
        ('ambranata', 'Amberborne (Update 1.17)', 'Purchase for 500 Gold base cost'),
        ('thortretteste', 'Real Trio & Vergamena (Update 1.17)', 'Purchase for 5,000 Gold base cost'),
        ('lostinthemaize', 'Baron Husker (Update 1.17)', 'Skips Feed corn to the crows secret'),
        ('follesfolly', 'Antipyretic relic (Update 1.17)', 'Unlocks Fever PowerUp + Bouncy toggles'),
        ('everything', 'All level-up weapons & passives', 'Excludes Yellow Sign secret items; repeatable'),
        ('everywhere', 'All 5 main stages + Hyper', 'Works after unlocking Inlaid Library'),
        ('allatonce', 'Queen Sigma', 'Skips Collection 1.0 requirement'),
        ('randomazzami', 'Randomazzo + Arcana VI', 'Unlocks Arcana system'),
        ('darkassami', 'Darkasso + Darkana VI', 'Unlocks Darkana system'),
    ]
    quick_rows = ''.join(
        f'<tr><td><code class="spell-code">{escape(code)}</code></td>'
        f'<td><strong>{escape(reward)}</strong></td>'
        f'<td>{escape(note)}</td>'
        f'<td><button type="button" class="copy-btn" data-copy="{escape(code, quote=True)}">Copy</button></td></tr>'
        for code, reward, note in quick_codes
    )
    lead_codes = (
        quick_bar(
            'Jump to filtered spell categories & entity guides',
            [
                ('/vampire-survivors/codes/?pack=Base+Game#all-spells', 'Filter Base Game Codes →', 'Base characters, relics & Update 1.17'),
                ('/vampire-survivors/codes/?pack=Tides+of+the+Foscari&q=Sammy#all-spells', 'Sammy Code (happybirthday) →', 'Plus Lake Foscari 6k unlock guide'),
                ('/vampire-survivors/codes/?q=allatonce#all-spells', 'Queen Sigma (allatonce) →', 'Jump straight to Sigma build'),
                ('/vampire-survivors/ode-to-castlevania-codes/', '113 Castlevania Codes →', 'Dedicated DLC 96-character list'),
                ('/vampire-survivors/secret-characters/', 'Gameplay Routes Instead →', 'Unlock secrets without typing codes'),
            ],
        )
        + f'<p><strong>{unique_codes} unique spell codes ({total} reward rows · {base_cnt} Base Game rows incl. {u117_cnt} Update 1.17 Biggus Discus)</strong> · Patch 1.17.127 · Updated 30 December 2026</p>'
        '<div class="table-wrap" role="region" aria-label="Most requested Vampire Survivors spell codes" tabindex="0">'
        '<table><thead><tr><th scope="col">Spell Code</th><th scope="col">Unlocks</th><th scope="col">Notes</th><th scope="col">Copy</th></tr></thead>'
        f'<tbody>{quick_rows}</tbody></table></div>'
    )

    rows_html = []
    for idx, s in enumerate(spells, 1):
        badge = ' <span class="badge-114">1.17</span>' if s['update_117'] else ''
        note_text = s['note'] if s['note'] else 'Standard Cast Spell unlock'
        rows_html.append(
            f'<tr data-row data-order="{idx}" data-name="{escape(s["name"], quote=True)}" '
            f'data-group="{escape(s["pack"], quote=True)}" data-pack="{escape(s["pack"], quote=True)}" '
            f'data-category="{escape(s["category"], quote=True)}" data-patch="{"1.17" if s["update_117"] else "Other"}">'
            f'<td><strong>{escape(s["name"])}</strong>{badge}</td>'
            f'<td>{escape(s["pack"])}</td>'
            f'<td>{escape(s["category"])}</td>'
            f'<td><code class="spell-code">{escape(s["spell"])}</code></td>'
            f'<td>{escape(note_text)}</td>'
            f'<td><button type="button" class="copy-btn" data-copy="{escape(s["spell"], quote=True)}">Copy</button></td>'
            f'</tr>'
        )

    toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="vs-spells-table">'
        '<div class="filter-field"><label for="spell-search">Search reward, code or pack</label>'
        '<input id="spell-search" type="search" data-search placeholder="e.g. Biggus, Sigma, Sammy, darkassami"></div>'
        '<div class="filter-field"><label for="spell-pack">Game / DLC pack</label>'
        '<select id="spell-pack" data-filter="pack" data-param="pack"><option value="">All packs</option>'
        + ''.join(f'<option value="{escape(p, quote=True)}">{escape(p)}</option>' for p in packs)
        + '</select></div>'
        '<div class="filter-field"><label for="spell-cat">Category</label>'
        '<select id="spell-cat" data-filter="category" data-param="category"><option value="">All categories</option>'
        + ''.join(f'<option value="{escape(c, quote=True)}">{escape(c)}</option>' for c in cats)
        + '</select></div>'
        '<div class="filter-field"><label for="spell-sort">Sort order</label>'
        '<select id="spell-sort" data-sort>'
        '<option value="default">Catalog order</option>'
        '<option value="name-asc">Reward (A-Z)</option>'
        '<option value="group-asc">Pack (A-Z)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {total} of {total} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    spell_table = (
        '<div class="table-wrap" role="region" aria-label="Filterable Vampire Survivors spell codes table" tabindex="0">'
        '<table id="vs-spells-table"><thead><tr>'
        '<th scope="col">Reward</th><th scope="col">Pack</th><th scope="col">Category</th>'
        '<th scope="col">Spell Code</th><th scope="col">Notes</th><th scope="col">Copy</th>'
        '</tr></thead><tbody>'
        + ''.join(rows_html)
        + '<tr class="otc-empty" data-empty hidden><td colspan="6">No matching spell code found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'how-to-redeem',
            'How to enter spell codes on PC, console, and mobile',
            '<ol>'
            '<li><strong>Open the Secrets menu permanently or temporarily.</strong> For permanent access, defeat Sketamari south of start in The Bone Zone to collect the <strong>Forbidden Scrolls of Morbane</strong>. To open Secrets temporarily right away, open Collection and click the 9th relic slot (the pink Yellow Sign tile) seven times until <em>"You are now a magician!"</em> appears.</li>'
            '<li><strong>Select Cast Spell at the bottom of Secrets.</strong> On PC, type directly on your keyboard; on PS5, Xbox, Switch, Steam Deck, and mobile, use the built-in on-screen keyboard inside Cast Spell.</li>'
            '<li><strong>Enter each character within 30 seconds without spaces or quotes.</strong> Spells are case-insensitive in normal entry, though exact lowercase copies from the table avoid typos.</li>'
            '<li><strong>Confirm the unlock chime and buy characters if needed.</strong> Stage, relic, and Arcana spells activate immediately; unlocked characters still appear in Character Selection for Gold purchase.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/baron-husker-secrets-hint.webp',
                'Vampire Survivors Secrets menu displaying unlock hints and spell entry entries after Update 1.17.127',
                eager=True,
            )
            + '<p>Prefer solving secret characters through gameplay instead of typing spells? Use our <a href="/vampire-survivors/secret-characters/">gameplay secret character routes</a> or the <a href="/vampire-survivors/baron-husker/">Baron Husker Feed corn to the crows walkthrough</a>.</p>'
        ),
        (
            'all-spells',
            f'All {unique_codes} unique spell codes ({total} reward rows)',
            f'<p>Filter all {unique_codes} unique spell codes across {total} unlock rows ({base_cnt} Base Game rows, including {u117_cnt} Update 1.17 Biggus Discus codes) and seven expansions: Legacy of the Moonspell, Tides of the Foscari, Emergency Meeting, Operation Guns, Emerald Diorama, Ante Chamber, and Legacy of the Bloodmoon. '
            'Because <code class="spell-code">randomazzami</code> unlocks both Randomazzo and Sarabande of Healing (VI) while <code class="spell-code">darkassami</code> unlocks both Darkasso and Moonlight Bolero (VI), those two codes appear under both Relics and Arcanas/Darkanas. '
            'The 113 Ode to Castlevania spells live on their own dedicated <a href="/vampire-survivors/ode-to-castlevania-codes/">Ode to Castlevania codes &amp; 96 characters page</a> so this table stays fast on mobile.</p>'
            + toolbar
            + spell_table
            + fig(
                '/assets/vampire-survivors/frames/otc-secrets-menu.webp',
                'Vampire Survivors Secrets screen showing character spell code entry alongside gameplay unlock requirements',
            )
        ),
        (
            'spell-only',
            'Spell-only unlocks & items without spells',
            '<p>Most spells are shortcuts for gameplay unlocks, but a small group of items can only be unlocked through Cast Spell (plus two keyboard secrets on controller/mobile platforms):</p>'
            + table(
                ['Entry', 'Spell Code', 'Rule'],
                [
                    ('Room 1665 stage (Darkasso)', '<code class="spell-code">forbiddenbox</code>', 'Spell-only stage; clearing 1,665 enemies inside unlocks Darkanas.'),
                    ('Halloween skins (4 characters)', '<code class="spell-code">spoopyseason</code>', 'Spell-only cosmetic toggle for Mortaccio, Cavallo, Ramba, and O\'Sole.'),
                    ('Chaos Rune weapon', '<code class="spell-code">guinigi</code> / <code class="spell-code">guinigigi</code>', 'Spell-only unlock; exact spelling depends on platform build.'),
                    ('Eleanor weapon skin toggle', '<code class="spell-code">starpupil</code>', 'Tides of the Foscari DLC spell-only option.'),
                    ('Ruler Sword (Castlevania)', '<code class="spell-code">rulersword</code>', 'Ode to Castlevania Update 1.14 spell-only character.'),
                    ('Toastie & Smith IV (no keyboard)', '<code class="spell-code">tramezzini</code> / <code class="spell-code">maybeimastallion</code>', 'Required on pure controller or touch platforms where keyboard triggers are unavailable.'),
                    ('Update 1.17 items with no spell (N/A)', 'No spell assigned', 'Cannone Ladonna, Chaos Jet, MP Shout, and Biggus Discus Map must be unlocked through gameplay—see our <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 guide</a>.'),
                ]
            )
            + '<p>Note that every Darkana spell except <code class="spell-code">darkassami</code> is simply its matching Arcana spell spelled backwards (for example, <code class="spell-code">ilcarro</code> becomes <code class="spell-code">orracli</code>). Browse all 37 cards on our <a href="/vampire-survivors/arcanas/">Arcanas &amp; Darkanas guide</a>.</p>'
        ),
    ]

    faqs = [
        (
            'Do Vampire Survivors spell codes disable achievements or trophies?',
            'No. Cast Spell is a built-in accessibility system unlocked by the Forbidden Scrolls of Morbane and does not lock out achievements, trophies, or normal save progression.'
        ),
        (
            'How do I open the Secrets menu without beating Sketamari first?',
            'Open Collection from the main menu and click the ninth relic tile with a pink background (Yellow Sign) seven times. A "You are now a magician!" message unlocks Secrets for the current session.'
        ),
        (
            'Which Update 1.17 Biggus Discus items have spell codes?',
            'Nine Update 1.17 entries have listed spells: Biggus Discus (ihaveaverygreatfriend), Amberborne (ambranata), Real Trio (thortretteste), Baron Husker (lostinthemaize), Amimic (treasurefound), Antipyretic (follesfolly), Colorful Wall (orracli), Jaws of a Golden Sky (aznarepmeTaL), and Everything to Lose (olovaiDlI). Cannone Ladonna, Chaos Jet, MP Shout, and Biggus Discus Map have no spell codes.'
        ),
        (
            'Why did a DLC spell code not trigger when I typed it?',
            'You must own and have the corresponding DLC installed on your current platform, type each key within 30 seconds of the previous key, and omit spaces or quotation marks.'
        ),
    ]

    return (
        route,
        guide_shell(
            route=route,
            fmt='codes',
            eyebrow='VAMPIRE SURVIVORS · SPELLS & CHEAT CODES',
            title=f'Vampire Survivors Codes & Spells: {unique_codes} Base & DLC Codes',
            desc=f'Copy {unique_codes} unique Vampire Survivors spell codes ({total} unlock rows) for base game, Update 1.17 Biggus Discus, Arcanas, Darkanas, and DLCs.',
            h1='Vampire Survivors Codes & Spells: Full Base, 1.17 & DLC List',
            answer=answer,
            lead_block=lead_codes,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/baron-husker-secrets-hint.webp',
            with_tools=True,
        ),
    )


def arcanas_page(data, table):
    route = '/vampire-survivors/arcanas/'
    cards = data['arcanas']
    total = len(cards)
    reg_cnt = sum(1 for c in cards if c['deck'] == 'Arcana')
    dark_cnt = sum(1 for c in cards if c['deck'] == 'Darkana')

    answer = (
        f'<p><strong>Vampire Survivors has {total} modifier cards in Patch 1.17.127: {reg_cnt} regular Arcanas (0–XXI) unlocked via Randomazzo in Gallo Tower and {dark_cnt} Darkanas unlocked via Darkasso in Room 1665.</strong> '
        'Once you own 23 or more combined cards (at least one Darkana), Arcana Chests expand from 4 to 6 choices and include one free Reroll per chest.</p>'
    )

    lead_summary = (
        quick_bar(
            'Jump to filtered Arcana decks & build guides',
            [
                ('/vampire-survivors/arcanas/?deck=Darkana#all-cards', 'Filter 15 Darkanas →', 'Room 1665 Darkasso & 1.17 cards'),
                ('/vampire-survivors/arcanas/?patch=1.17#all-cards', 'Filter 3 Patch 1.17 Cards →', 'Colorful Wall, Jaws & Everything to Lose'),
                ('/vampire-survivors/queen-sigma/#arcanas-build', 'Queen Sigma 5-Card Order →', 'Free picks at Lv 1, 2, 3, 77 & 108'),
                ('/vampire-survivors/sammy/#gold-farm', 'Sammy Gold Farm Arcanas →', 'Disco of Gold + Wicked Season'),
                ('/vampire-survivors/relics/?q=Randomazzo#all-relics', 'Randomazzo & Darkasso →', 'Check unlock relic locations'),
            ],
        )
        + table(
        ['System Rule', 'How It Works in Patch 1.17.127'],
        [
            ('Unlock Arcanas (22 cards)', 'Collect the Randomazzo relic due north in Gallo Tower (or cast randomazzami). Grants VI — Sarabande of Healing first.'),
            ('Unlock Darkanas (15 cards)', 'Cast forbiddenbox to open Room 1665, defeat 1,665 enemies heading south, and claim Darkasso (or cast darkassami). Grants VI — Moonlight Bolero first.'),
            ('Standard per-run limit', 'Pick 1 card at 00:00, then defeat Arcana bosses at 11:00 and 21:00 (05:00 and 10:00 in Boss Rash, Bat Country, and Tiny Bridge).'),
            ('How to hold 4+ cards in one run', 'Play Queen Sigma (bonus drafts at Lv 1/2/3/77/108), buy extra cards from the Inverse Mode Merchant (20,000 Gold each, refreshed every cycle in Endless), or trigger Darkana VI — Moonlight Bolero boss chests.'),
            ('Update 1.17.127 additions', 'Three new Darkanas: VII — Colorful Wall (Cannone Ladonna), XIV — Jaws of a Golden Sky (Amberborne), and XV — Everything to Lose (Inverse Moongolow).'),
        ]
    ))

    rows_html = []
    for c in cards:
        badge = ' <span class="badge-114">1.17</span>' if c['update_117'] else ''
        label = f'{c["roman"]} — {c["name"]}'
        rows_html.append(
            f'<tr data-row data-order="{c["order"]}" data-name="{escape(c["name"], quote=True)}" '
            f'data-group="{escape(c["deck"], quote=True)}" data-deck="{escape(c["deck"], quote=True)}" '
            f'data-patch="{"1.17" if c["update_117"] else "Earlier"}">'
            f'<td><strong>{escape(label)}</strong>{badge}</td>'
            f'<td>{escape(c["deck"])}</td>'
            f'<td>{escape(c["role"])}</td>'
            f'<td>{escape(c["effect"])}</td>'
            f'<td>{escape(c["unlock"])}</td>'
            f'<td><code class="spell-code">{escape(c["spell"])}</code></td>'
            f'<td><button type="button" class="copy-btn" data-copy="{escape(c["spell"], quote=True)}">Copy</button></td>'
            f'</tr>'
        )

    toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="vs-arcanas-table">'
        '<div class="filter-field"><label for="arc-search">Search card, effect or unlock</label>'
        '<input id="arc-search" type="search" data-search placeholder="e.g. Mad Groove, Moonlight, Colorful Wall, Amberborne"></div>'
        '<div class="filter-field"><label for="arc-deck">Deck</label>'
        '<select id="arc-deck" data-filter="deck" data-param="deck">'
        f'<option value="">All {total} cards</option>'
        f'<option value="Arcana">Arcana ({reg_cnt})</option>'
        f'<option value="Darkana">Darkana ({dark_cnt})</option>'
        '</select></div>'
        '<div class="filter-field"><label for="arc-patch">Release</label>'
        '<select id="arc-patch" data-filter="patch" data-param="patch">'
        '<option value="">All updates</option>'
        '<option value="1.17">Update 1.17 Biggus Discus (3)</option>'
        '<option value="Earlier">Base &amp; 1.11–1.16 (34)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="arc-sort">Sort order</label>'
        '<select id="arc-sort" data-sort>'
        '<option value="default">Deck &amp; Roman numeral</option>'
        '<option value="name-asc">Card name (A-Z)</option>'
        '<option value="group-asc">Deck (Arcana / Darkana)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {total} of {total} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    cards_table = (
        '<div class="table-wrap" role="region" aria-label="All 37 Arcanas and Darkanas in Vampire Survivors" tabindex="0">'
        '<table id="vs-arcanas-table"><thead><tr>'
        '<th scope="col">Card</th><th scope="col">Deck</th><th scope="col">Best Role</th>'
        '<th scope="col">Effect</th><th scope="col">Unlock Condition</th>'
        '<th scope="col">Spell</th><th scope="col">Copy</th>'
        '</tr></thead><tbody>'
        + ''.join(rows_html)
        + '<tr class="otc-empty" data-empty hidden><td colspan="7">No matching Arcana or Darkana found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'best-picks',
            'Best Arcanas & Darkanas by run goal',
            '<p>Darkanas and regular Arcanas share the exact same three starting/chest slots—you can mix both decks freely in a single run. Pick your opening card by your immediate goal:</p>'
            + table(
                ['Run Goal', 'Recommended Cards', 'Why They Outperform'],
                [
                    ('Fast stage clears & low-weapon builds', 'XX — Silent Old Sanctuary + I — Sapphire Mist', 'Silent Old Sanctuary grants +20% Might and -8% Cooldown per empty weapon slot; Sapphire Mist gives every weapon a chance to double-fire.'),
                    ('Grabbing rings, Metaglios & map items', 'VIII — Mad Groove or VIII — Edge of the Earth', 'Mad Groove pulls all stage pickups to you every 2 minutes; Edge of the Earth lets you walk through walls and vacuum chests and weapons.'),
                    ('Gold farming & Fever scaling', 'XV — Disco of Gold + XIII — Wicked Season + XIV — Jaws of a Golden Sky', 'Disco triggers Gold Fever and heals on gold; Wicked Season scales Greed; Update 1.17 Jaws of a Golden Sky converts enemies to coins and scales Might from Fever.'),
                    ('Extra chests, passives & 4+ Arcanas', 'VI — Moonlight Bolero + X — Hail from the Future', 'Moonlight Bolero spawns an extra boss every minute whose chests can drop passives and bonus Arcanas; Hail from the Future grants utility drops on level-up.'),
                    ('Collection 1.0 completion', 'I — Gemini', 'Spawns counterpart weapons required for <a href="/vampire-survivors/collection-1-0/#gemini">Queen Sigma Collection 1.0</a>.'),
                ]
            )
            + fig(
                '/assets/vampire-survivors/frames/arcanas-darkasso-select.webp',
                'Vampire Survivors Darkasso card selection menu displaying Darkana cards, X - Hail from the Future details, and the Arcana deck switch button',
                eager=True,
            )
        ),
        (
            'all-cards',
            f'All {total} Arcanas ({reg_cnt}) and Darkanas ({dark_cnt}) filterable table',
            f'<p>Search all {reg_cnt} regular Arcanas and {dark_cnt} Darkanas below, including unlock milestones and Cast Spell codes. All four "Reach minute 31" Arcanas (VIII, XII, XV, XX) plus 0 — Game Killer can also be unlocked together by typing <code class="spell-code">aintnobodygottimeforthat</code> on the main menu.</p>'
            + toolbar
            + cards_table
            + fig(
                '/assets/vampire-survivors/frames/arcanas-levelup-grimoire.webp',
                'Vampire Survivors Patch 1.17 level-up panel showing Reroll, Skip, Banish charges, character stats sidebar, and the Open Grimoire button',
            )
        ),
        (
            'darkanas-117',
            'Unlocking the 3 Update 1.17 Biggus Discus Darkanas',
            '<ol>'
            '<li><strong>VII — Colorful Wall:</strong> Unlock Cannone Ladonna by evolving Garneton with Spinach into Carnagon Heart, then deal 1,000,000 cumulative damage with her timed explosions (progress carries across runs).</li>'
            '<li><strong>XIV — Jaws of a Golden Sky:</strong> Survive 20 minutes in Biggus Discus to unlock Amberborne, then stay invulnerable for 30 seconds in a run by stacking Luck alongside Laurel, Floor Chickens, or Gold Finger pickups so her passive keeps retriggering i-frames.</li>'
            '<li><strong>XV — Everything to Lose:</strong> First obtain all four base Chaos morph relics (<strong>Chaos Malachite</strong>, <strong>Chaos Rosalia</strong>, <strong>Chaos Lazulia</strong>, and <strong>Chaos Altemanna</strong>) and Gracia\'s Mirror, then enter <strong>Inverse Moongolow</strong>, walk straight east of spawn through the portal into the <strong>Haunted Treasury</strong>, and collect 1,000,000 total gold inside.</li>'
            '</ol>'
            '<p>Follow our full <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 unlocks &amp; achievements checklist</a> for the prerequisite stage, characters, and relics, or check <a href="/vampire-survivors/relics/">all 52 relic locations</a> for Randomazzo and Darkasso.</p>'
        ),
    ]

    faqs = [
        (
            'How do I unlock Darkanas in Vampire Survivors?',
            'Enter the spell forbiddenbox in the Secrets menu to open Room 1665, fight south through the rooms until you defeat 1,665 enemies, and walk into the Darkasso relic (or cast darkassami directly).'
        ),
        (
            'Can you equip both Arcanas and Darkanas in the same run?',
            'Yes. Functionally Darkanas use the exact same draft slots as regular Arcanas; click the blue deck toggle button inside the selection screen to switch between Randomazzo and Darkasso.'
        ),
        (
            'How do you get more than 3 Arcanas in one run?',
            'You can exceed three cards by playing Queen Sigma (extra drafts at levels 1, 2, 3, 77, and 108), buying additional cards for 20,000 Gold from the Merchant in Inverse Mode (which refreshes every cycle in Endless Mode), or opening chests dropped by Darkana VI — Moonlight Bolero bosses.'
        ),
        (
            'Why do my Arcana chests suddenly offer 6 choices and a free Reroll?',
            'Once you have unlocked 23 or more combined Arcanas and Darkanas, every Arcana Chest automatically expands from 4 options to 6 and grants one free Reroll.'
        ),
    ]

    return (
        route,
        guide_shell(
            route=route,
            fmt='entry',
            eyebrow='VAMPIRE SURVIVORS · ARCANAS & DARKANAS',
            title=f'Vampire Survivors Arcanas & Darkanas: All {total} Cards',
            desc=f'Filter all {reg_cnt} Arcanas and {dark_cnt} Darkanas in Vampire Survivors Patch 1.17.127, including 3 Biggus Discus Darkanas, unlock conditions, and spell codes.',
            h1=f'Vampire Survivors Arcanas & Darkanas: All {total} Cards & Unlocks',
            answer=answer,
            lead_block=lead_summary,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/arcanas-darkasso-select.webp',
            with_tools=True,
        ),
    )


def powerups_page(data, table):
    route = '/vampire-survivors/powerups/'
    pus = data['powerups']
    total = len(pus)
    base_sum = sum(p['base_total'] for p in pus)
    total_ranks = sum(p['max_level'] for p in pus)
    tiers = ['Early Core', 'Midgame Power', 'Utility & Control', 'Endgame & Gold', 'Endgame & Control', 'Toggle / Risk-Reward']

    answer = (
        f'<p><strong>Prioritize Might, Growth, Magnet, Cooldown, Amount, and Armor/Recovery first—and ignore old guides claiming buy order saves Gold.</strong> '
        f'Since Update v0.7.2, PowerUp fees are additive rather than percentage-based, so buying order no longer changes total cost across all {total} entries ({total_ranks} total ranks, including Update 1.17 <strong>Fever</strong>). '
        'Refund freely at any time or toggle individual maxed PowerUps off without resetting your whole grid.</p>'
    )

    lead_priority = (
        quick_bar(
            'Jump to filtered PowerUp tiers & farming guides',
            [
                ('/vampire-survivors/powerups/?tier=Early+Core#all-powerups', 'Filter Early Core →', 'First 5,000 Gold buy order'),
                ('/vampire-survivors/powerups/?toggle=Yes#all-powerups', 'Toggleable Stats →', 'Turn off Magnet/Curse at max'),
                ('/vampire-survivors/powerups/?q=Fever#all-powerups', 'Update 1.17 Fever →', '+25% Gold Fever via Antipyretic'),
                ('/vampire-survivors/sammy/#gold-farm', 'Fastest Gold Farm →', 'Sammy Vicious Hunger build'),
                ('/vampire-survivors/beginners-guide/', 'Beginner First 30 Mins →', 'Early character & stage roadmap'),
            ],
        )
        + table(
        ['Stage of Progression', 'Buy First', 'Why'],
        [
            ('First 5,000 Gold (Early Core)', 'Might → Growth → Magnet → Move Speed → Recovery / Armor', 'Cheap ranks let you level faster, vacuum XP gems safely, and survive early Mad Forest & Inlaid Library waves.'),
            ('Midgame Spike', 'Amount (5,000g) → Cooldown → Area → Revival → Greed → Luck', '+1 Projectile (Amount) and -5% Cooldown multiply every weapon; Revival gives safety for 30:00 clears and Red Death runs.'),
            ('Utility & Build Control', 'Reroll → Skip → Banish → Preserve → Defang → Omni', 'Eliminates bad level-up RNG and stabilizes evolution planning; Preserve gives up to 50% chance to keep Reroll/Skip/Banish charges.'),
            ('Endgame & Update 1.17 Gold', 'Fever (Antipyretic relic) → Seal I / II / III / All', 'Fever extends Gold Fever and Gold Finger duration up to +25%; Seals prune unwanted weapons from Collection before a run.'),
            ('Toggle Off When Needed', 'Curse, Charm, Magnet (for Baron Husker)', 'Maxed combat stats can be toggled off individually without clicking Refund PowerUps—essential for turning off Magnet in The Coop.'),
        ]
    ))

    rows_html = []
    for p in pus:
        badge = ' <span class="badge-114">1.17</span>' if p['name'] == 'Fever' else ''
        rows_html.append(
            f'<tr data-row data-order="{p["order"]}" data-name="{escape(p["name"], quote=True)}" '
            f'data-group="{escape(p["tier"], quote=True)}" data-tier="{escape(p["tier"], quote=True)}" '
            f'data-toggle="{escape("Yes" if p["toggleable"].startswith("Yes") else "No", quote=True)}">'
            f'<td><strong>{escape(p["name"])}</strong>{badge}</td>'
            f'<td>{escape(p["tier"])}</td>'
            f'<td>{p["max_level"]}</td>'
            f'<td>{escape(p["per_level"])}</td>'
            f'<td>{escape(p["max_effect"])}</td>'
            f'<td>{p["initial_cost"]:,}</td>'
            f'<td>{p["base_total"]:,}</td>'
            f'<td>{escape(p["unlock_req"])}</td>'
            f'</tr>'
        )

    toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="vs-powerups-table">'
        '<div class="filter-field"><label for="pu-search">Search stat, effect or relic</label>'
        '<input id="pu-search" type="search" data-search placeholder="e.g. Amount, Fever, Seal, Antipyretic"></div>'
        '<div class="filter-field"><label for="pu-tier">Priority group</label>'
        '<select id="pu-tier" data-filter="tier" data-param="tier"><option value="">All priority groups</option>'
        + ''.join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in tiers)
        + '</select></div>'
        '<div class="filter-field"><label for="pu-toggle">Individually toggleable at max</label>'
        '<select id="pu-toggle" data-filter="toggle" data-param="toggle">'
        '<option value="">All PowerUps</option>'
        '<option value="Yes">Toggleable on/off at max</option>'
        '<option value="No">Cannot toggle off (Reroll/Skip/Banish/Seal)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="pu-sort">Sort order</label>'
        '<select id="pu-sort" data-sort>'
        '<option value="default">Menu order (1–28)</option>'
        '<option value="name-asc">Name (A-Z)</option>'
        '<option value="group-asc">Priority group</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {total} of {total} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    pu_table = (
        '<div class="table-wrap" role="region" aria-label="All 28 Vampire Survivors PowerUps with ranks, effects, and base costs" tabindex="0">'
        '<table id="vs-powerups-table"><thead><tr>'
        '<th scope="col">PowerUp</th><th scope="col">Priority</th><th scope="col">Max Lv</th>'
        '<th scope="col">Per Rank</th><th scope="col">True Max Effect</th><th scope="col">1st Rank Gold</th>'
        '<th scope="col">Base Cost Sum</th><th scope="col">Unlock / Notes</th>'
        '</tr></thead><tbody>'
        + ''.join(rows_html)
        + '<tr class="otc-empty" data-empty hidden><td colspan="8">No matching PowerUp found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'buy-order',
            'Does PowerUp buy order still matter? (v0.7.2 formula)',
            f'<p><strong>No—total cost no longer depends on purchase order.</strong> Early versions used a multiplicative fee where buying expensive upgrades first saved thousands of Gold. Since Patch v0.7.2, every rank uses an additive formula:</p>'
            '<p><code>Rank Price = InitialPrice × (1 + BoughtRanksOfThisStat) + floor(20 × 1.1^TotalRanksBought)</code> (with zero fee on your very first purchase).</p>'
            f'<p>Because the exponential fee term depends only on <em>TotalRanksBought</em> across the whole grid, the cumulative cost of maxing all {total} entries ({total_ranks} ranks) is fixed at <strong>42,965,380 Gold</strong> ({base_sum:,} base cost + 39,745,740 cumulative fees). Buy whatever gives the biggest survival and XP boost for your current budget, and click <strong>Refund PowerUps</strong> whenever you want to respec for a specific unlock.</p>'
            + fig(
                '/assets/vampire-survivors/frames/powerups-selection-menu.webp',
                'Vampire Survivors PowerUp Selection grid displaying Refund PowerUps button, Might, Armor, Cooldown, Amount, Magnet, and Luck tiles',
                eager=True,
            )
        ),
        (
            'all-powerups',
            f'All {total} PowerUps table (including Update 1.17 Fever)',
            '<p>Values in the <strong>True Max Effect</strong> column show actual multiplicative/additive totals (for example, Max Health 3 ranks equals +33.1% and Magnet 2 ranks equals +56.25%). Four special PowerUps require collecting specific relics first: <strong>Charm</strong> (Apoplexy in Bat Country), <strong>Defang</strong> (Antidote in Whiteout), <strong>Preserve</strong> (Wax Fetish in Mazerella), and Update 1.17 <strong>Fever</strong> (Antipyretic from Wall of Greed in <a href="/vampire-survivors/biggus-discus/">Biggus Discus</a>).</p>'
            + toolbar
            + pu_table
            + fig(
                '/assets/vampire-survivors/frames/powerups-reroll-levelup.webp',
                'Vampire Survivors level-up interface showing 4 upgrade choices unlocked by Luck alongside active Reroll, Skip, and Banish charges',
            )
        ),
        (
            'toggle-tips',
            'When to disable maxed PowerUps instead of refunding',
            '<ul>'
            '<li><strong>Magnet (Baron Husker secret):</strong> Disable Magnet before entering The Coop so your character does not vacuum up the six corn pickups meant for Ebony Wings—see our <a href="/vampire-survivors/baron-husker/">Baron Husker guide</a>.</li>'
            '<li><strong>Curse &amp; Charm:</strong> Turn both off when attempting tight survival unlocks (such as 20-minute Amberborne in Biggus Discus or early 30-minute stage clears), then re-enable them when farming XP or 100k kill milestones.</li>'
            '<li><strong>Seal I / II / III / All:</strong> Unlike stat PowerUps, Seals cannot be toggled off on the PowerUp screen; toggle individual banned items directly inside the Collection menu.</li>'
            '</ul>'
            '<p>Just starting your save? Follow our <a href="/vampire-survivors/beginners-guide/">Beginner\'s Guide</a> for your first 30 minutes, or check <a href="/vampire-survivors/relics/">all 52 relics</a> to unlock Charm, Defang, Preserve, and Fever.</p>'
        ),
    ]

    faqs = [
        (
            'Do I still need to buy expensive PowerUps first to save Gold?',
            'No. Since Patch v0.7.2, PowerUp fees are additive rather than percentage-based, so the order you buy PowerUps does not change the total Gold required to max the grid.'
        ),
        (
            'How do I unlock the Fever PowerUp in Update 1.17?',
            'Enter Biggus Discus, defeat Sir Tristevere or Chest\'Ello in the Battle Area to open the north gate, and deal heavy damage to the Wall of Greed to obtain the Antipyretic relic, which permanently unlocks Fever (up to +25% Gold Fever and Gold Finger duration).'
        ),
        (
            'Can I turn off Curse or Magnet without refunding all PowerUps?',
            'Yes. Once any standard stat PowerUp is maxed out (yellow background), select it and toggle it off individually. Only Reroll, Skip, Banish, and Seal I–All cannot be toggled off this way.'
        ),
        (
            'How much Gold does it cost to buy every PowerUp rank in Patch 1.17?',
            f'Maxing all {total_ranks} ranks across all {total} PowerUp entries costs 42,965,380 Gold total ({base_sum:,} Gold in base prices plus 39,745,740 Gold in cumulative fees).'
        ),
    ]

    return (
        route,
        guide_shell(
            route=route,
            fmt='entry',
            eyebrow='VAMPIRE SURVIVORS · POWERUPS GUIDE',
            title=f'Vampire Survivors Best PowerUps: Buy Order & {total} Stats',
            desc=f'Prioritize Vampire Survivors PowerUps with early-to-endgame buy order, the v0.7.2 additive fee formula, and all {total} stats including Update 1.17 Fever.',
            h1=f'Vampire Survivors Best PowerUps: Priority Order & All {total} Stats',
            answer=answer,
            lead_block=lead_priority,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/powerups-selection-menu.webp',
            with_tools=True,
        ),
    )


def relics_page(data, table):
    route = '/vampire-survivors/relics/'
    relics = data['relics']
    total = len(relics)
    base_cnt = sum(1 for r in relics if r['group'] == 'Base Game (1.0)')
    extra_cnt = sum(1 for r in relics if r['group'] == 'EXTRA (Free Updates)')
    dlc_cnt = sum(1 for r in relics if r['group'].startswith('DLC'))
    groups = sorted({r['group'] for r in relics}, key=lambda g: (0 if g.startswith('Base') else (1 if g.startswith('EXTRA') else 2), g))

    answer = (
        f'<p><strong>Follow the green directional arrows in each stage to collect all {total} standard Vampire Survivors relics ({base_cnt} Base 1.0, {extra_cnt} EXTRA free updates including 4 in Update 1.17 Biggus Discus, and {dlc_cnt} DLC relics).</strong> '
        'Start with Grim Grimoire (Inlaid Library) and Milky Way Map (Dairy Plant) so every later relic appears clearly on your pause map.</p>'
    )
    hero = quick_bar(
        'Jump to filtered relic groups & unlock routes',
        [
            ('/vampire-survivors/relics/?group=Base+Game+(1.0)#all-relics', 'Filter 13 Base 1.0 Relics →', 'Grimoire, Map, Randomazzo & Yellow Sign'),
            ('/vampire-survivors/relics/?patch=1.17#all-relics', 'Filter 4 Patch 1.17 Relics →', 'Biggus Discus & Chaos Jet'),
            ('/vampire-survivors/infinite-corridor/#yellow-sign', 'Yellow Sign Route →', 'Moongolow -> Holy Forbidden'),
            ('/vampire-survivors/ode-to-castlevania-map/#gates-relics', '11 Castlevania Relics →', 'Dracula\'s Castle Gate Keys'),
            ('/vampire-survivors/stages/', 'All 35 Stages →', 'Find where each relic spawns'),
        ],
    )
    hero_img = fig(
        '/assets/vampire-survivors/frames/relics-grim-grimoire.webp',
        'Vampire Survivors Grim Grimoire pause menu displaying discovered weapon evolutions and unions',
        eager=True,
    )

    rows_html = []
    for r in relics:
        badge = ' <span class="badge-114">1.17</span>' if r['update_117'] else ''
        sp = r['spell']
        sp_cell = f'<code class="spell-code">{escape(sp)}</code>' if sp != 'None (N/A)' else 'Gameplay only'
        rows_html.append(
            f'<tr data-row data-order="{r["order"]}" data-name="{escape(r["name"], quote=True)}" '
            f'data-group="{escape(r["group"], quote=True)}" data-source="{escape(r["group"], quote=True)}" '
            f'data-patch="{"1.17" if r["update_117"] else "Other"}">'
            f'<td><strong>{escape(r["name"])}</strong>{badge}</td>'
            f'<td>{escape(r["group"])}</td>'
            f'<td>{escape(r["location"])}</td>'
            f'<td>{escape(r["effect"])}</td>'
            f'<td>{sp_cell}</td>'
            f'</tr>'
        )

    toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="vs-relics-table">'
        '<div class="filter-field"><label for="rel-search">Search relic, stage or unlock</label>'
        '<input id="rel-search" type="search" data-search placeholder="e.g. Yellow Sign, Darkasso, Green Eyes, Chaos Jet"></div>'
        '<div class="filter-field"><label for="rel-group">Release / Pack</label>'
        '<select id="rel-group" data-filter="source" data-param="group"><option value="">All 52 relics</option>'
        + ''.join(f'<option value="{escape(g, quote=True)}">{escape(g)}</option>' for g in groups)
        + '</select></div>'
        '<div class="filter-field"><label for="rel-patch">Update filter</label>'
        '<select id="rel-patch" data-filter="patch" data-param="patch">'
        '<option value="">All versions</option>'
        '<option value="1.17">Update 1.17 Biggus Discus (4)</option>'
        '<option value="Other">Earlier &amp; DLC (48)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="rel-sort">Sort order</label>'
        '<select id="rel-sort" data-sort>'
        '<option value="default">Collection order</option>'
        '<option value="name-asc">Relic name (A-Z)</option>'
        '<option value="group-asc">Pack (A-Z)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {total} of {total} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    rel_table = (
        '<div class="table-wrap" role="region" aria-label="All 52 Vampire Survivors relics with locations and effects" tabindex="0">'
        '<table id="vs-relics-table"><thead><tr>'
        '<th scope="col">Relic</th><th scope="col">Group</th><th scope="col">Stage &amp; Location</th>'
        '<th scope="col">Permanent Effect</th><th scope="col">Spell</th>'
        '</tr></thead><tbody>'
        + ''.join(rows_html)
        + '<tr class="otc-empty" data-empty hidden><td colspan="5">No matching relic found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'top-10',
            'Top 10 must-have relics in progression order',
            hero_img + '<p>Stages with an uncollected relic display an exclamation mark beside their thumbnail in Stage Selection. Grab these ten core relics first to unlock every major game system:</p>'
            '<ol>'
            '<li><strong>Grim Grimoire (Inlaid Library, west):</strong> Shows discovered weapon evolutions in the pause menu (and level-up screen in Patch 1.17).</li>'
            '<li><strong>Milky Way Map (Dairy Plant, south):</strong> Adds the pause-menu map with green arrows to every stage pickup, coffin, and relic.</li>'
            '<li><strong>Randomazzo (Gallo Tower, north):</strong> Unlocks the 22 regular <a href="/vampire-survivors/arcanas/">Arcanas</a>.</li>'
            '<li><strong>Sorceress\' Tears (Gallo Tower, south):</strong> Unlocks Hurry Mode (2× stage clock speed for faster clears).</li>'
            '<li><strong>Yellow Sign (Holy Forbidden, east):</strong> Reveals Silver Ring, Gold Ring, Metaglio Left/Right, and hidden relics—required for <a href="/vampire-survivors/infinite-corridor/">Infinite Corridor</a> and Red Death.</li>'
            '<li><strong>Forbidden Scrolls of Morbane (The Bone Zone, south Sketamari):</strong> Permanently opens Secrets and Cast Spell.</li>'
            '<li><strong>Great Gospel (Cappella Magna final boss, requires Yellow Sign):</strong> Unlocks Limit Break weapon scaling.</li>'
            '<li><strong>Gracia\'s Mirror &amp; Seventh Trumpet (Eudaimonia Machine):</strong> Unlock Inverse Mode and Endless Mode (pick one, start/quit a run in that mode, then return for the other).</li>'
            '<li><strong>Darkasso (Room 1665, south after 1,665 kills):</strong> Unlocks all 15 Darkanas including Update 1.17 cards.</li>'
            '<li><strong>Green Eyes Vizard (The Lycaeum, 60,000 Gold from Big Troubler):</strong> Enables Bat Dragon spawns in Il Molise, Mad Forest, and Biggus Discus—mandatory prerequisite for Update 1.17 <strong>Chaos Jet</strong>.</li>'
            '</ol>'
        ),
        (
            'all-relics',
            f'All {total} relics searchable location table',
            f'<p>This table covers all {total} listed Collection relics ({base_cnt} Base 1.0, {extra_cnt} EXTRA updates, and {dlc_cnt} DLC relics). Twelve unlisted story fragments (<em>Aspects of The Directer</em>) appear only inside their scripted encounter and do not require stage farming.</p>'
            + toolbar
            + rel_table
        ),
        (
            'relics-117',
            'Update 1.17 Biggus Discus relics & Green Eyes Vizard gate',
            '<ul>'
            '<li><strong>Biggus Discus Map &amp; MP Shout:</strong> Purchased directly at spawn in the Shopping District (northwest and northeast tents, 1,000 Gold each). Grab an Orologion pickup to freeze enemies if Bouncy mode pushes you off the vendor plate.</li>'
            '<li><strong>Antipyretic:</strong> Defeat Sir Tristevere or Chest\'Ello in Battle Area, head north, and deal heavy damage to the Wall of Greed. Unlocks the <a href="/vampire-survivors/powerups/">Fever PowerUp</a> and permanently removes forced Bouncy movement.</li>'
            '<li><strong>Chaos Jet (Secret Relic):</strong> Requires <strong>both Real Trio and Green Eyes Vizard</strong> (purchased for 60,000 Gold in The Lycaeum) before Bat Dragon will appear in the nearest Battle Arena right of spawn in Biggus Discus. Enables Real Trio\'s level-80 morph into Sefi Rotto.</li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-bat-dragon.webp',
                'Player battling the Bat Dragon boss inside Biggus Discus to drop the Chaos Jet secret relic',
            )
            + '<p>See the full <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 map zones &amp; achievements guide</a> or explore <a href="/vampire-survivors/stages/">all 35 stage unlock requirements</a>.</p>'
        ),
    ]

    faqs = [
        (
            'Why is the Bat Dragon not spawning for Chaos Jet in Biggus Discus?',
            'You must already own both Real Trio (unlocked by beating Sir Tristevere and winning the 45-second Cicova race) and the Green Eyes Vizard relic (bought from Big Troubler in The Lycaeum for 60,000 Gold) before Bat Dragon spawns in the nearest right Battle Arena.'
        ),
        (
            'How do I get both Gracia\'s Mirror and Seventh Trumpet from Eudaimonia Machine?',
            'Pick "Too Easy" for Gracia\'s Mirror (Inverse Mode) or "Too Hard" for Seventh Trumpet (Endless Mode), start and quit one run with that mode enabled, then return to Eudaimonia Machine to receive the second relic.'
        ),
        (
            'Why can I not see the Castlevania Map after picking up its relic?',
            'Stage-specific map relics like Castlevania Map require the base-game Milky Way Map relic from Dairy Plant first so the pause-menu map frame is enabled.'
        ),
        (
            'How do I tell which stages still have uncollected relics?',
            'On the Stage Selection screen, any stage containing an uncollected relic shows an exclamation mark icon on the left side of its stage thumbnail.'
        ),
    ]

    return (
        route,
        guide_shell(
            route=route,
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · RELIC LOCATIONS',
            title=f'Vampire Survivors Relics: All {total} Locations & Priority',
            desc=f'Find all {total} Vampire Survivors relics across base stages, EXTRA updates, Biggus Discus 1.17, and DLCs with top-10 unlock order, locations, and codes.',
            h1=f'Vampire Survivors Relics Guide: All {total} Locations & Unlock Order',
            answer=answer,
            lead_block=hero,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/relics-grim-grimoire.webp',
            with_tools=True,
        ),
    )


def stages_page(data, table):
    route = '/vampire-survivors/stages/'
    stages = data['stages']
    total = len(stages)
    base_cnt = sum(1 for s in stages if s['pack'] == 'Base Game')
    dlc_cnt = sum(1 for s in stages if s['pack'] != 'Base Game')
    types = ['Normal', 'Bonus', 'Challenge', 'Hidden', 'Special (???)', 'DLC Stage']

    answer = (
        f'<p><strong>Vampire Survivors features {total} primary stages in Patch 1.17.127 ({base_cnt} base-game stages across Normal, Bonus, Challenge, Hidden, and Special categories plus {dlc_cnt} DLC stages, alongside 47 separate Adventure stages).</strong> '
        'Progress through the five Normal stages first (Lv 20 → 40 → 60 → 80) to unlock Hyper Mode, which in turn opens Il Molise, Green Acres, The Bone Zone, Moongolow, and Boss Rash.</p>'
    )

    lead_modes = (
        quick_bar(
            'Jump to filtered stage categories & entity routes',
            [
                ('/vampire-survivors/stages/?type=Normal#all-stages', 'Filter 5 Normal Stages →', 'Lv20 -> 40 -> 60 -> 80 unlock chain'),
                ('/vampire-survivors/stages/?type=Challenge#all-stages', 'Filter Challenge Stages →', 'Bone Zone, Boss Rash & Astral Stair'),
                ('/vampire-survivors/stages/?scope=DLC#all-stages', 'Filter 10 DLC Stages →', 'Lake Foscari, Castlevania & Free DLC'),
                ('/vampire-survivors/sammy/#location', 'Lake Foscari Sammy Room →', 'Exact northeast 6,000-kill pocket'),
                ('/vampire-survivors/biggus-discus/#zones', 'Biggus Discus 10 Zones →', 'Patch 1.17 bonus stage map'),
            ],
        )
        + table(
        ['Mode Modifier', 'Unlock Requirement', 'Gameplay Effect'],
        [
            ('Hyper Mode', 'Defeat the 25:00 boss on Normal stages and most DLC stages (Bonus/Challenge stages and Hectic Highway unlock Hyper automatically; Abyss Foscari requires defeating Je-Ne-Viv)', 'Raises Move Speed (+90–100%), Gold (+50–100%), and Luck (+10–20%) with faster enemy projectiles. Always worth enabling once unlocked.'),
            ('Hurry Mode', 'Sorceress\' Tears relic (south in Gallo Tower)', 'Doubles the stage clock (a 30:00 stage finishes in 15 real minutes) and adds +25% XP—best for quick character clears and 20-minute unlocks.'),
            ('Inverse Mode', 'Gracia\'s Mirror relic (Eudaimonia Machine)', 'Flips the stage vertically, boosts Enemy HP (+200% + scaling), adds +200% Gold & +20% Luck, lets the Merchant sell extra Arcanas for 20,000 Gold, and unlocks Bat Country/Astral Stair/Mazerella/Tiny Bridge.'),
            ('Endless Mode', 'Seventh Trumpet relic (Eudaimonia Machine)', 'Disables the end-of-stage Reaper and loops enemy waves indefinitely with scaling stats; refreshes the Inverse Merchant every cycle.'),
        ]
    ))

    rows_html = []
    for s in stages:
        badge = ' <span class="badge-114">1.17</span>' if s['name'] == 'Biggus Discus' else ''
        sp = s['spell']
        sp_cell = f'<code class="spell-code">{escape(sp)}</code>' if sp != 'None (N/A)' else 'Gameplay / DLC'
        rows_html.append(
            f'<tr data-row data-order="{s["order"]}" data-name="{escape(s["name"], quote=True)}" '
            f'data-group="{escape(s["type"], quote=True)}" data-type="{escape(s["type"], quote=True)}" '
            f'data-scope="{"Base Game" if s["pack"] == "Base Game" else "DLC"}">'
            f'<td><strong>{escape(s["name"])}</strong>{badge}</td>'
            f'<td>{escape(s["type"])}</td>'
            f'<td>{escape(s["time"])}</td>'
            f'<td>{escape(s["unlock"])}</td>'
            f'<td>{escape(s["hyper_unlock"])}</td>'
            f'<td>{escape(s["modifiers"])}</td>'
            f'<td>{escape(s["highlights"])}</td>'
            f'<td>{sp_cell}</td>'
            f'</tr>'
        )

    toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="vs-stages-table">'
        '<div class="filter-field"><label for="st-search">Search stage, relic, coffin or unlock</label>'
        '<input id="st-search" type="search" data-search placeholder="e.g. Bone Zone, Boss Rash, Biggus, Moongolow"></div>'
        '<div class="filter-field"><label for="st-type">Stage category</label>'
        '<select id="st-type" data-filter="type" data-param="type"><option value="">All 35 stages</option>'
        + ''.join(f'<option value="{escape(t, quote=True)}">{escape(t)}</option>' for t in types)
        + '</select></div>'
        '<div class="filter-field"><label for="st-scope">Base vs DLC</label>'
        '<select id="st-scope" data-filter="scope" data-param="scope">'
        '<option value="">Base (25) + DLC (10)</option>'
        '<option value="Base Game">Base Game only (25)</option>'
        '<option value="DLC">DLC stages only (10)</option>'
        '</select></div>'
        '<div class="filter-field"><label for="st-sort">Sort order</label>'
        '<select id="st-sort" data-sort>'
        '<option value="default">Progression order</option>'
        '<option value="name-asc">Stage name (A-Z)</option>'
        '<option value="group-asc">Category (A-Z)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {total} of {total} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    stages_table = (
        '<div class="table-wrap" role="region" aria-label="All 35 primary Vampire Survivors stages" tabindex="0">'
        '<table id="vs-stages-table"><thead><tr>'
        '<th scope="col">Stage</th><th scope="col">Type</th><th scope="col">Time</th>'
        '<th scope="col">Stage Unlock</th><th scope="col">Hyper Unlock</th><th scope="col">Normal &amp; Hyper Modifiers</th>'
        '<th scope="col">Key Relics, Coffins &amp; Secrets</th><th scope="col">Spell</th>'
        '</tr></thead><tbody>'
        + ''.join(rows_html)
        + '<tr class="otc-empty" data-empty hidden><td colspan="8">No matching stage found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'all-stages',
            f'All {total} Normal, Bonus, Challenge, Hidden & DLC stages',
            f'<p>Filter all {total} primary stages below by category or pack. Using a stage\'s spell code inside <a href="/vampire-survivors/codes/">Cast Spell</a> also unlocks its Hyper Mode toggle automatically.</p>'
            + toolbar
            + stages_table
            + fig(
                '/assets/vampire-survivors/stage-select-1280.webp',
                'Vampire Survivors Stage Selection screen showing Mad Forest, Inlaid Library, Dairy Plant, and Hyper/Hurry mode toggles',
                eager=True,
                width=1280,
                height=800,
            )
        ),
        (
            'special-routes',
            'Key special & challenge stage unlocks explained',
            '<ul>'
            '<li><strong>Moongolow → Holy Forbidden (Yellow Sign):</strong> Unlock Hyper Mode on 4 normal stages to open Moongolow, enter with a standard non-secret character (look for the glowing blood-moon icon), survive the 14:00 eclipse event, and run east through Holy Forbidden for Yellow Sign.</li>'
            '<li><strong>The Bone Zone (Secrets menu):</strong> Unlock Hyper Mode on 3 normal stages. No healing food drops here—bring strong sustain or revival to defeat Sketamari south of start for Forbidden Scrolls of Morbane.</li>'
            '<li><strong>Boss Rash (15:00 arena):</strong> Unlock Hyper Mode on all 5 normal stages. Arcana bosses appear at 05:00 and 10:00 instead of 11:00 and 21:00; Atlas Gate spawns at center at 07:00 once you own Yellow Sign.</li>'
            '<li><strong>Pickup-counter Bonus stages:</strong> Whiteout (20 Orologions), The Lycaeum (50 Vacuums), The Coop (500 Floor Chickens), Biggus Discus (40 Gilded Clovers), and Space 54 (5 Gold Fingers) all unlock cumulatively by breaking light sources across runs.</li>'
            '<li><strong>Inverse Level-80 Challenge stages:</strong> Reach Level 80 with Inverse Mode enabled in Mad Forest (Bat Country), Inlaid Library (Astral Stair), Dairy Plant (Mazerella), and Gallo Tower (Tiny Bridge) to access the four Chaos morph relics.</li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-weapons-cannon.webp',
                'Combat inside Biggus Discus bonus stage with Garneton and Mart-Hello equipped in Patch 1.17.127',
            )
            + '<p>Explore dedicated stage deep-dives: <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 zones &amp; 12 achievements</a> · <a href="/vampire-survivors/ode-to-castlevania-map/">Ode to Castlevania 9 biomes &amp; 6 Gate Keys</a> · <a href="/vampire-survivors/unlocks/">Progression unlock planner</a>.</p>'
        ),
        (
            'hyper-vs-hurry',
            'Hyper vs Hurry Mode: which toggle should you turn on?',
            '<p>Turn on <strong>Hyper Mode</strong> almost every run: the extra Gold (+50% to +100%), Luck, and Move Speed outweigh faster enemy projectiles once you own basic PowerUps. Turn on <strong>Hurry Mode</strong> only when your goal is surviving a stage timer (such as 20:00 Amberborne or 30:00 character clears) rather than hitting high character levels or kill counts—because Hurry cuts real time in half, you spawn fewer total enemies and collect fewer chests than a standard-speed run.</p>'
        ),
    ]

    faqs = [
        (
            'How do I unlock Hyper Mode for a stage in Vampire Survivors?',
            'On the five Normal stages and most DLC stages, defeat the 25:00 boss to unlock Hyper Mode permanently. All Bonus and Challenge stages include Hyper Mode automatically as soon as the stage itself unlocks.'
        ),
        (
            'Should I use Hurry Mode to farm Gold or 100k kills?',
            'No. Hurry Mode doubles the stage clock so the run ends in half the real time, reducing total enemies spawned and chests collected. Keep Hyper Mode on and Hurry Mode off for farming runs.'
        ),
        (
            'How do I unlock Room 1665 for Darkanas?',
            'Room 1665 is a spell-only stage: open the Secrets menu and enter forbiddenbox. Defeating 1,665 enemies while moving south inside grants the Darkasso relic.'
        ),
        (
            'How do I unlock the Biggus Discus stage in Patch 1.17?',
            'Collect 40 cumulative Gilded Clovers from broken light sources across your runs (or enter ihaveaverygreatfriend in Secrets).'
        ),
    ]

    return (
        route,
        guide_shell(
            route=route,
            fmt='entry',
            eyebrow='VAMPIRE SURVIVORS · STAGES & MODES',
            title=f'Vampire Survivors Stages: All {total} Maps, Modes & Unlocks',
            desc=f'Filter all {total} primary Vampire Survivors stages (Normal, Bonus, Challenge, Hidden, and DLC) with unlock rules, Hyper modifiers, and mode breakdowns.',
            h1=f'Vampire Survivors Stages Guide: All {total} Maps, Special Stages & Modes',
            answer=answer,
            lead_block=lead_modes,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/stage-select-1280.webp',
            with_tools=True,
        ),
    )


def beginners_guide_page(data, table):
    route = '/vampire-survivors/beginners-guide/'

    answer = (
        '<p><strong>Survive your first 30 minutes by unlocking Inlaid Library (reach Level 20 in Mad Forest), funneling upgrades into two or three weapon evolutions instead of six unupgraded weapons, and spending your first Gold on Might, Growth, Magnet, and Amount PowerUps.</strong> '
        'This guide covers the current commercial edition (Patch 1.17.127), distinct from the old v0.2.4 browser demo on the Vampire Survivors hub.</p>'
    )

    lead_steps = (
        quick_bar(
            'Direct tool jumps for new players',
            [
                ('/vampire-survivors/evolutions/?type=Base+Evolution#chart', 'Filter 15 Base Evolutions →', 'Match starter weapons & passives'),
                ('/vampire-survivors/powerups/?tier=Early+Core#all-powerups', 'Early Core PowerUps →', 'Best first 5,000 Gold upgrades'),
                ('/vampire-survivors/stages/?type=Normal#all-stages', '5 Normal Stages Chain →', 'Mad Forest -> Inlaid Library -> Gallo'),
                ('/vampire-survivors/relics/?group=Base+Game+(1.0)#all-relics', 'First Relics to Grab →', 'Grim Grimoire & Milky Way Map'),
                ('/vampire-survivors/co-op/?p1=steam&p2=steam#check', 'Playing With Friends? →', 'Check crossplay & storefronts'),
            ],
        )
        + '<ol class="beginner-steps">'
        '<li><strong>Start with Antonio or Imelda, then buy Gennaro ASAP.</strong> Gennaro\'s permanent +1 Projectile applies to every weapon in your loadout and makes early clears far easier.</li>'
        '<li><strong>Reach Level 20 in Mad Forest to unlock Inlaid Library.</strong> Inlaid Library is a flat horizontal corridor with far easier wave control—move there immediately to farm your first 30:00 clear.</li>'
        '<li><strong>Grab Grim Grimoire (west in Library) and Milky Way Map (south in Dairy Plant).</strong> Together they reveal every weapon evolution recipe and put stage items on your pause map.</li>'
        '<li><strong>Focus levels on 2–3 core weapons and match their passives.</strong> A single Level 8 evolved weapon (like King Bible + Spellbinder → Unholy Vespers or Magic Wand + Empty Tome → Holy Wand) clears swarms faster than six Level 2 weapons.</li>'
        '<li><strong>Use the Patch 1.17 Open Grimoire button on level-ups.</strong> Check which passive matches your weapon without leaving the upgrade menu.</li>'
        '<li><strong>Break torches and light sources for Floor Chickens, Gold, and Vacuum gems.</strong> Staying mobile along one horizontal lane keeps pickups clustered without trapping you.</li>'
        '<li><strong>Spend Gold on PowerUps between every run.</strong> Buy Might, Growth, Magnet, Armor/Recovery, Cooldown, and Amount first—you can click Refund PowerUps anytime with zero penalty.</li>'
        '</ol>'
        + fig(
            '/assets/vampire-survivors/frames/beginner-character-select.webp',
            'Vampire Survivors Character Selection highlighting Gennaro Belpaese with his permanent +1 projectile passive',
            eager=True,
        )
    )

    parts = [
        (
            'first-loop',
            'Core run loop & best starter weapon pairs',
            '<p>Every weapon fires automatically on a timer, so your real jobs are positioning, collecting XP gems without walking into walls of enemies, and reserving passive slots for evolutions. Pair these reliable base-game weapons during your first ten runs:</p>'
            + table(
                ['Starting Weapon', 'Matching Passive', 'Evolved Weapon', 'Why Beginners Like It'],
                [
                    ('Magic Wand', 'Empty Tome', 'Holy Wand', 'Auto-targets the closest enemy with continuous knockback; Empty Tome speeds up every other weapon too.'),
                    ('King Bible', 'Spellbinder', 'Unholy Vespers', 'Creates a permanent protective ring that knocks back swarms while you walk through corridors.'),
                    ('Garlic', 'Pummarola', 'Soul Eater', 'Clears weak early bats and skeletons effortlessly while Pummarola adds steady HP recovery.'),
                    ('Santa Water', 'Attractorb', 'La Borra', 'Attractorb widens your XP pickup radius early, and La Borra becomes one of the highest-damage zones late in a run.'),
                    ('Whip', 'Hollow Heart', 'Bloody Tear', 'Built-in life-steal criticals stabilize shaky early runs in Mad Forest and Inlaid Library.'),
                ]
            )
            + fig(
                '/assets/vampire-survivors/frames/beginner-evo-levelup.webp',
                'Vampire Survivors Patch 1.17 level-up screen showing Spinach marked with an evo indicator icon beside the Open Grimoire button',
            )
            + '<p>If a chest does not evolve your Level 8 weapon, check our <a href="/vampire-survivors/evolutions/#chests">evolution chest troubleshooting guide</a>.</p>'
        ),
        (
            'early-powerups',
            'First PowerUps & early stage roadmap',
            '<p>Spend your first Gold in this order: <strong>Might (2–3 ranks) → Growth → Magnet → Move Speed → Armor/Recovery → Cooldown → Amount (5,000 Gold)</strong>. Purchase order no longer changes total cost after Patch v0.7.2, so upgrade whatever keeps you alive longer right now—full math and all 28 stats live in our <a href="/vampire-survivors/powerups/">PowerUps guide</a>.</p>'
            '<p>Follow this stage milestone order for your first few hours:</p>'
            '<ol>'
            '<li><strong>Mad Forest (Lv 20)</strong> → unlocks Inlaid Library.</li>'
            '<li><strong>Inlaid Library (west relic + Lv 40)</strong> → collect Grim Grimoire and unlock Dairy Plant.</li>'
            '<li><strong>Dairy Plant (south relic + Lv 60)</strong> → collect Milky Way Map and unlock Gallo Tower.</li>'
            '<li><strong>Gallo Tower (north &amp; south relics + Lv 80)</strong> → collect Randomazzo (<a href="/vampire-survivors/arcanas/">Arcanas</a>) and Sorceress\' Tears (Hurry Mode), unlocking Cappella Magna.</li>'
            '<li><strong>Defeat 25:00 bosses on Normal stages</strong> → unlocks Hyper Mode (+50–100% Gold) and opens Bonus/Challenge stages like Moongolow and The Bone Zone.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/beginner-library-combat.webp',
                'Gennaro fighting green Medusa waves along the horizontal corridor of Inlaid Library surrounded by blue and red XP gems',
            )
        ),
        (
            'mistakes',
            'Five common beginner mistakes to avoid',
            '<ul>'
            '<li><strong>Picking six unrelated passives before checking evolutions:</strong> Filling all six passive slots with items that do not match your weapons blocks evolutions unless your stage has extra floor passives (like Empty Tome and Stone Mask in Inlaid Library).</li>'
            '<li><strong>Diving into crowds for single XP gems:</strong> Experience gems stay on the ground and eventually consolidate into red gems—keep kiting in one direction and loop back or wait for a Vacuum pickup.</li>'
            '<li><strong>Buying Curse too early:</strong> Curse increases enemy speed, health, and spawn rate. Skip it until your core PowerUps are built, or toggle it off at max rank.</li>'
            '<li><strong>Ignoring stage floor items until after filling 6 passive slots:</strong> Pick up stage passives <em>after</em> your 6 passive slots are full so you exceed the normal 6-passive cap.</li>'
            '<li><strong>Leaving Unlocks unchecked between runs:</strong> The Unlocks menu is your built-in roadmap; pick one or two objectives per run instead of wandering blindly.</li>'
            '</ul>'
            '<p>Ready for the next step? Jump into our <a href="/vampire-survivors/evolutions/">weapon evolutions chart</a>, <a href="/vampire-survivors/relics/">top 10 relics guide</a>, <a href="/vampire-survivors/stages/">all 35 stages breakdown</a>, or <a href="/vampire-survivors/codes/">spell codes list</a>.</p>'
        ),
    ]

    faqs = [
        (
            'Which character is best for Vampire Survivors beginners?',
            'Start with Antonio or Imelda on your first run, then buy Gennaro Belpaese as soon as you can afford him. Gennaro gives +1 Projectile to every weapon, making early evolutions and Inlaid Library clears much faster.'
        ),
        (
            'Should beginners play Mad Forest or Inlaid Library first?',
            'Play Mad Forest only until you reach Level 20 to unlock Inlaid Library, then switch to Inlaid Library. Its horizontal corridor limits enemy approaches to left and right, making your first 30-minute clear much easier.'
        ),
        (
            'Can you carry more than 6 passive items in Vampire Survivors?',
            'Yes. Fill all 6 passive slots from level-ups first, then walk over floor passives (such as Empty Tome and Stone Mask in Inlaid Library) to add extra passives beyond the 6-slot limit.'
        ),
        (
            'What should I unlock after beating Inlaid Library?',
            'Collect Milky Way Map in Dairy Plant, then Randomazzo in Gallo Tower for Arcanas, and defeat 25:00 stage bosses to unlock Hyper Mode, Moongolow, and Yellow Sign.'
        ),
    ]

    return (
        route,
        guide_shell(
            route=route,
            fmt='beginner',
            eyebrow='VAMPIRE SURVIVORS · BEGINNER GUIDE',
            title='Vampire Survivors Beginner Guide: First 30 Minutes',
            desc='Start Vampire Survivors with a 7-step first-run checklist, best starter characters and weapon evolutions, early PowerUps, and key mistakes to avoid.',
            h1='Vampire Survivors Beginner Guide: First 30 Minutes & Early Unlocks',
            answer=answer,
            lead_block=lead_steps,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/beginner-character-select.webp',
            with_tools=False,
        ),
    )


def pages(shell, ext, table):
    data = load_data()
    return [
        codes_page(data, table),
        arcanas_page(data, table),
        powerups_page(data, table),
        relics_page(data, table),
        stages_page(data, table),
        beginners_guide_page(data, table),
    ]
