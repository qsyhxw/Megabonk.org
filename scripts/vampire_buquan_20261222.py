"""Update 1.17.127 (Biggus Discus) & Baron Husker guides for Vampire Survivors (SOP v3.55, F5 location)."""
from html import escape
import json
from pathlib import Path
from game_sections import navigation
from vampire_entities_20261230 import quick_bar

ROOT = Path(__file__).resolve().parents[1]
BUQUAN_DATA = ROOT / 'data' / 'vampire-survivors-buquan-data.json'
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
TOOLS_JS = '<script defer src="/assets/vampire-survivors/otc-tools.js"></script>'
STEAM_117 = 'https://store.steampowered.com/news/app/1794680/'


def load_buquan_data():
    return json.loads(BUQUAN_DATA.read_text(encoding='utf-8'))


def fig(src, alt, eager=False, caption=''):
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    cap = f'<figcaption>{escape(caption)}</figcaption>' if caption else ''
    return (
        f'<figure class="game-image">'
        f'<img src="{src}" width="960" height="540" {load} alt="{escape(alt, quote=True)}">'
        f'{cap}</figure>'
    )


def faq_block(items):
    rows = ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in items
    )
    return f'<section id="faq"><h2>Quick answers</h2><div class="vh-faq">{rows}</div></section>'


def location_shell(route, title, desc, h1, answer, hero_fig, parts, faq_items, og_img, ext_link=None, with_tools=False):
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
        f'<body class="guide-layout vs-theme vs-guide" data-format="location">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/vampire-survivors/"><span>Vampire Survivors<small>Independent player guides</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide">'
        f'<p class="eyebrow">VAMPIRE SURVIVORS · UPDATE 1.17.127 SECRET</p>'
        f'<h1>{escape(h1)}</h1>'
        f'<div class="answer">{answer}</div>'
        f'<p class="byline">Megabonk.org · Updated 28 December 2026 · Patch 1.17.127</p>'
        f'</header>'
        f'{hero_fig}'
        f'<div class="article-layout">'
        f'<nav class="toc" aria-label="On this page"><strong>On this page</strong>{toc_links}</nav>'
        f'<article class="prose">{body}{faq_html}</article>'
        f'</div></main>'
        f'<footer class="footer"></footer>'
        f'</body></html>'
    )


def baron_husker_page(table):
    route = '/vampire-survivors/baron-husker/'
    hero = quick_bar(
        'Direct tool jumps for Baron Husker',
        [
            ('/vampire-survivors/codes/?q=lostinthemaize#all-spells', 'Copy lostinthemaize Spell →', 'Pre-filtered Baron Husker spell code'),
            ('/vampire-survivors/powerups/?q=Magnet#all-powerups', 'Toggle Off Magnet →', 'Disable Magnet without full refund'),
            ('/vampire-survivors/stages/?q=Coop#all-stages', 'Unlock The Coop →', '500 Floor Chickens stage rule'),
            ('/vampire-survivors/biggus-discus/#checklist', 'All 12 Patch 1.17 Unlocks →', 'Biggus Discus achievements & Darkanas'),
        ],
    )
    hero_img = fig(
        '/assets/vampire-survivors/frames/baron-husker-feed-corn.webp',
        'Exdash standing on the western grass of The Coop while Ebony Wings flies toward the circle of corn pickups',
        eager=True,
    )
    answer = (
        '<p><strong>Turn off Magnet, enter The Coop with Ebony Wings (Exdash starts with it), walk straight west to the ring of six corn pickups, and let the crow eat all six without touching them yourself.</strong> '
        'Quit after the unlock chime and buy Baron Husker for 500 Gold—or enter the spell <code class="spell-code">lostinthemaize</code> in the Secrets menu.</p>'
    )
    parts = [
        (
            'prereqs',
            'Prerequisites and setup before starting',
            hero_img + '<p>Complete two unlocks and adjust your pickup range before entering the stage. A large Magnet radius pulls the corn directly into your character and blocks the secret. If your Magnet PowerUp is maxed, you can toggle it off individually on the <a href="/vampire-survivors/powerups/#toggle-tips">PowerUp Selection screen</a> without refunding your whole grid.</p>'
            + table(
                ['Requirement', 'How to prepare', 'Why it matters'],
                [
                    ('The Coop stage', 'Pick up 500 Floor Chickens across your lifetime runs.', 'The secret corn circle only spawns on the western edge of The Coop.'),
                    ('Ebony Wings', 'Level Peachone to 7 in a run, or select Exdash Exiviiq.', 'Holding Ebony Wings opens the hidden western area and provides the crow that eats the corn.'),
                    ('Magnet disabled', 'Toggle off or refund the permanent Magnet PowerUp, and skip Attractorb.', 'Your character must not vacuum up the corn before the crow reaches it.'),
                    ('Max Weapons: 1 (optional)', 'Limit your run to one weapon slot when starting as Exdash.', 'Prevents extra weapons or level-up distractions while you walk west.'),
                ]
            )
            + fig(
                '/assets/vampire-survivors/frames/baron-husker-secrets-hint.webp',
                'Vampire Survivors Secrets menu highlighting the Feed corn to the crows hint above the Biggus Discus entries',
                caption='The Secrets menu lists the hint as "Feed corn to the crows" after Update 1.17.127.'
            )
            + '<p>You do not have to play as Exdash Exiviiq specifically: any character who holds Ebony Wings can complete the route. Exdash simply removes RNG because Ebony Wings is already in slot one and his low movement speed makes it easier to stop outside the corn circle. If you still need the Secrets menu itself, follow our <a href="/vampire-survivors/secret-characters/#menu">Forbidden Scrolls of Morbane route</a> or check all <a href="/vampire-survivors/codes/">Vampire Survivors spell codes</a>.</p>'
        ),
        (
            'route',
            'Step-by-step route in The Coop',
            '<ol>'
            '<li><strong>Turn off Magnet in PowerUps.</strong> Open the PowerUps screen from the main menu and disable Magnet (or refund it) so your pickup radius stays minimal.</li>'
            '<li><strong>Select Exdash Exiviiq and The Coop.</strong> Setting Max Weapons to 1 keeps the HUD uncluttered. If you prefer another character, enter The Coop and pick up Ebony Wings first.</li>'
            '<li><strong>Walk straight west immediately.</strong> In The Coop, the stage timer stays at 00:00 until you start the wave, so you can cross the vertical dirt path and walk left safely before enemies swarm.</li>'
            '<li><strong>Stop at the western clearing with six corn pickups.</strong> Having Ebony Wings opens the path to the far west grass near the outer dirt border, where six pieces of corn sit in a ring.</li>'
            '<li><strong>Let the crow eat all six pieces.</strong> Position your character just to the right of the corn so Ebony Wings orbits over the ring and consumes each piece. Keep moving slightly back if you drift too close.</li>'
            '<li><strong>Quit and buy Baron Husker.</strong> After the sixth piece is eaten and the secret unlock chime triggers, exit the run and purchase Baron Husker in Character Selection for 500 Gold (base cost, before character scaling).</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/baron-husker-coop-start.webp',
                'Exdash starting on The Coop at 00:00 with only Ebony Wings equipped and walking west across the dirt path',
                caption='You can walk west across the dirt path right at 00:00 in The Coop before triggering enemy waves.'
            )
        ),
        (
            'stats',
            'Baron Husker stats, spell code, and corn mechanic',
            '<p>Baron Husker is a scarecrow-themed secret character added in the free <a href="/vampire-survivors/biggus-discus/">Update 1.17.127 (Biggus Discus)</a> patch.</p>'
            + table(
                ['Property', 'Details'],
                [
                    ('Unlock cost', '500 Gold base cost in Character Selection'),
                    ('Spell code shortcut', '<code class="spell-code">lostinthemaize</code> (enter in Secrets → Cast Spell)'),
                    ('Starting stats', '120 Max Health, +1 Armor'),
                    ('Weapon setup', 'No standard primary starting weapon slot; uses hidden Ebony Wings and Pako Battiliar mechanics'),
                    ('Passive gimmick', 'Defeated enemies and broken light sources have a Luck-based chance to drop Corn, which grants random stat boosts and extra pickup effects'),
                ]
            )
        ),
        (
            'troubleshoot',
            'Why Feed corn to the crows fails to trigger',
            table(
                ['What went wrong', 'Likely cause', 'How to fix it'],
                [
                    ('Your character picked up a corn piece', 'Magnet PowerUp or Attractorb pulled it in, or you walked into the ring.', 'Disable Magnet in PowerUps, avoid Attractorb, restart The Coop, and stay farther to the right while the crow orbits.'),
                    ('The western path is blocked or empty', 'Ebony Wings is not currently equipped in your weapon bar.', 'Start with Exdash Exiviiq or equip Ebony Wings before walking to the far west border.'),
                    ('The Coop does not appear in Stage Selection', 'You have not collected 500 lifetime Floor Chickens yet.', 'Farm light sources in stages like Mad Forest or Inlaid Library until The Coop unlocks, or cast coopwhen in Secrets.'),
                    ('The chime played but Baron Husker is missing', 'You have not ended the run or purchased him in Character Selection.', 'Quit the run cleanly through the pause menu, then scroll to the secret characters section and buy him for 500 Gold.'),
                ]
            )
            + '<p>Working through the rest of the December 2026 patch? Jump to the full <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 unlocks &amp; 12 achievements guide</a>, browse <a href="/vampire-survivors/codes/">all spell codes</a>, check other <a href="/vampire-survivors/secret-characters/">secret character routes</a>, or review <a href="/vampire-survivors/evolutions/">weapon evolutions</a>.</p>'
        ),
    ]
    faqs = [
        (
            'Do I have to use Exdash to feed corn to the crows?',
            'No. Any character carrying Ebony Wings can open the western path in The Coop and let the crow eat the six pieces of corn. Exdash Exiviiq is recommended simply because he starts with Ebony Wings at 00:00.'
        ),
        (
            'Why did the secret fail when I walked over the corn?',
            'Your character cannot collect the corn directly; the Ebony Wings crow must eat all six pieces. Disable your permanent Magnet PowerUp before the run and stand just outside your pickup radius.'
        ),
        (
            'What is the spell code to unlock Baron Husker?',
            'Enter lostinthemaize inside the Secrets menu (Cast Spell) to unlock Baron Husker immediately without running The Coop.'
        ),
        (
            'How do I unlock The Coop stage for Baron Husker?',
            'Collect a cumulative total of 500 Floor Chickens across your runs by breaking torches and light sources. Once unlocked, The Coop appears in Stage Selection.'
        ),
    ]
    return (
        route,
        location_shell(
            route=route,
            title='Vampire Survivors Baron Husker: Feed Corn to the Crows',
            desc='Solve the Feed corn to the crows secret in Vampire Survivors to unlock Baron Husker in The Coop with Ebony Wings, Magnet off, and step-by-step checks.',
            h1='Vampire Survivors Baron Husker: Feed Corn to the Crows',
            answer=answer,
            hero_fig=hero,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/baron-husker-feed-corn.webp',
            with_tools=False,
        ),
    )


def biggus_discus_page(table, ext):
    route = '/vampire-survivors/biggus-discus/'
    bdata = load_buquan_data()
    achs = bdata['biggus_achievements']
    zones = bdata['biggus_zones']
    ach_cats = sorted({a['category'] for a in achs})

    hero = quick_bar(
        'Direct tool jumps for Update 1.17 Biggus Discus',
        [
            ('/vampire-survivors/codes/?pack=Base+Game&q=Biggus#all-spells', 'Copy 1.17 Spell Codes →', 'ihaveaverygreatfriend & all 9 spells'),
            ('/vampire-survivors/arcanas/?patch=1.17#all-cards', 'Filter 3 New Darkanas →', 'VII, XIV & XV unlock routes'),
            ('/vampire-survivors/relics/?patch=1.17#all-relics', 'Filter 4 New Relics →', 'Antipyretic, Chaos Jet & Green Eyes'),
            ('/vampire-survivors/evolutions/?patch=1.17#chart', 'Filter 1.17 Evolutions →', 'Hammer-Dah & Carnagon Heart'),
            ('/vampire-survivors/baron-husker/', 'Baron Husker Route →', 'Feed corn to the crows secret'),
        ],
    )
    hero_img = fig(
        '/assets/vampire-survivors/frames/biggus-discus-unlocks-menu.webp',
        'Vampire Survivors Update 1.17.127 Unlocks EXTRA menu listing Biggus Discus objectives for Amberborne, Mart-Hello, Amimic, Antipyretic, MP Shout, Garneton, and Darkana XV',
        eager=True,
    )
    answer = (
        f'<p><strong>Collect 40 Gilded Clovers across your runs (or cast <code class="spell-code">ihaveaverygreatfriend</code>) to unlock Biggus Discus and all {len(achs)} EXTRA achievements in Update 1.17.127.</strong> '
        f'The free patch adds {len(zones)} stage zones, 4 characters (Amberborne, Cannone Ladonna, Real Trio, Baron Husker), Mart-Hello and Garneton evolutions, Amimic, 4 relics, and 3 Darkanas.</p>'
    )

    ach_rows = []
    for a in achs:
        sp = a['spell']
        sp_html = f'<code class="spell-code">{escape(sp)}</code>' if sp != 'None (N/A)' else 'Gameplay only'
        copy_html = (
            f'<button type="button" class="copy-btn" data-copy="{escape(sp, quote=True)}">Copy</button>'
            if sp != 'None (N/A)' else '—'
        )
        ach_rows.append(
            f'<tr data-row data-order="{a["order"]}" data-name="{escape(a["name"], quote=True)}" '
            f'data-group="{escape(a["category"], quote=True)}" data-category="{escape(a["category"], quote=True)}">'
            f'<td><strong>{escape(a["name"])}</strong></td>'
            f'<td>{escape(a["category"])}</td>'
            f'<td>{escape(a["requirement"])}</td>'
            f'<td>{escape(a["tip"])}</td>'
            f'<td>{sp_html}</td>'
            f'<td>{copy_html}</td>'
            f'</tr>'
        )

    ach_toolbar = (
        '<div class="otc-toolbar" data-otc-filter data-table="bd-achievements-table">'
        '<div class="filter-field"><label for="bd-search">Search achievement, weapon or Darkana</label>'
        '<input id="bd-search" type="search" data-search placeholder="e.g. Antipyretic, Garneton, Colorful Wall, Amberborne"></div>'
        '<div class="filter-field"><label for="bd-cat">Unlock type</label>'
        '<select id="bd-cat" data-filter="category" data-param="category"><option value="">All 12 EXTRA achievements</option>'
        + ''.join(f'<option value="{escape(c, quote=True)}">{escape(c)}</option>' for c in ach_cats)
        + '</select></div>'
        '<div class="filter-field"><label for="bd-sort">Sort order</label>'
        '<select id="bd-sort" data-sort>'
        '<option value="default">Recommended clear order (1–12)</option>'
        '<option value="name-asc">Achievement name (A-Z)</option>'
        '<option value="group-asc">Type (A-Z)</option>'
        '</select></div>'
        '<div class="filter-actions">'
        f'<p class="filter-count" data-count aria-live="polite">Showing {len(achs)} of {len(achs)} entries</p>'
        '<button type="button" class="otc-reset" data-reset>Reset filters</button>'
        '</div></div>'
    )

    ach_table = (
        '<div class="table-wrap" role="region" aria-label="All 12 Biggus Discus EXTRA achievements and spells" tabindex="0">'
        '<table id="bd-achievements-table"><thead><tr>'
        '<th scope="col">Achievement</th><th scope="col">Type</th><th scope="col">Requirement</th>'
        '<th scope="col">Fastest Route</th><th scope="col">Spell</th><th scope="col">Copy</th>'
        '</tr></thead><tbody>'
        + ''.join(ach_rows)
        + '<tr class="otc-empty" data-empty hidden><td colspan="6">No matching Biggus Discus achievement found. Clear your search or reset filters.</td></tr>'
        '</tbody></table></div>'
    )

    parts = [
        (
            'checklist',
            f'All {len(achs)} Biggus Discus EXTRA achievements & spells',
            hero_img + f'<p>Update 1.17.127 (released 15 December 2026 as a free base-game patch) adds exactly {len(achs)} EXTRA achievements (60 Gamerscore on Xbox / trophies on PlayStation) plus three secret unlocks (Real Trio, Chaos Jet, and Baron Husker). Veterans who already collected 40+ lifetime Gilded Clovers can enter and quit any stage to pop the Biggus Discus stage unlock immediately.</p>'
            + ach_toolbar
            + ach_table
        ),
        (
            'zones',
            f'All {len(zones)} Biggus Discus zones, pickups & Bouncy toggle',
            '<p>Biggus Discus is a 20:00 Bonus stage (Hyper Mode unlocked immediately with +80% Gold, +10% Luck, +65% Move Speed). On your first runs, a Skelebean hits you with Mart-Hello at spawn and turns your character <strong>Bouncy</strong>, causing you to slide off walls, fans, and enemies. Once you obtain the <strong>Antipyretic</strong> relic from the Wall of Greed, forced Bouncy movement ends permanently and two yellow buttons appear beside the central Shopping District tent whenever you want to turn Bouncy mode back on.</p>'
            + table(
                ['Zone', 'Map Position', 'Items & Relics', 'Key Mechanic'],
                [(z['zone'], z['location'], z['items'], z['mechanic']) for z in zones]
            )
            + '<p><strong>Vendor tip while Bouncy:</strong> If sliding makes it hard to stand on the northwest or northeast Shopping District kiosk plates to buy <strong>Biggus Discus Map</strong> (1,000 Gold) or <strong>MP Shout</strong> (1,000 Gold), pick up an <strong>Orologion</strong> to freeze enemies long enough to hold position. After buying both relics, those two kiosks switch to selling <strong>Spinach</strong> and <strong>Wings</strong>. Update 1.17.127 also adds an <em>Open Grimoire</em> button directly below level-up choices and a <em>Reduce Huge Projectiles</em> option.</p>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-arena-grimoire.webp',
                'Biggus Discus arena level-up screen with the Open Grimoire button visible at the bottom of the panel',
                caption='Update 1.17.127 adds the Open Grimoire button right on the level-up menu.'
            )
        ),
        (
            'weapons',
            'New weapons, evolutions, and Amimic',
            '<p>Update 1.17.127 introduces two primary weapon evolution lines plus the Amimic Gift passive:</p>'
            '<ul>'
            '<li><strong>Mart-Hello → Hammer-Dah:</strong> Pick up Mart-Hello directly south of spawn in Shopping District and raise it to Level 7 to unlock it for normal runs. Grab <strong>Parm Aegis</strong> from the closest Yeetene Plaza (left island between Shopping District and Lucky Fountain) to evolve Mart-Hello into Hammer-Dah, boosting Luck-based bounce, volley, and crit triggers during invulnerability windows.</li>'
            '<li><strong>Garneton → Carnagon Heart:</strong> Unlock Garneton by defeating 1,999 self-destructing enemies—the fastest farm is killing Sig.ra Rossi, Blu, and Giallo in the Biggus Discus <strong>Danger Zone</strong> islands before they explode. Combine Garneton with <strong>Spinach</strong> (sold in Shopping District after buying the stage map) to evolve into Carnagon Heart and unlock Cannone Ladonna.</li>'
            '<li><strong>Amimic (Gift passive):</strong> Press the north spawner button inside Battle Area and defeat <strong>Chest\'Ello</strong> to obtain an Amimic (or cast <code class="spell-code">treasurefound</code>).</li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-weapons-cannon.webp',
                'Combat inside a Biggus Discus corridor with Garneton and Mart-Hello equipped in the top-left weapon slots',
                caption='Garneton and Mart-Hello equipped during a Biggus Discus corridor fight.'
            )
            + '<p>For base-game recipes and chest troubleshooting when an evolution will not drop, use our <a href="/vampire-survivors/evolutions/">weapon evolutions chart</a>.</p>'
        ),
        (
            'characters',
            'All 4 new characters, Real Trio race & Chaos Jet prerequisites',
            '<p>Two characters unlock through the 12 EXTRA achievements, while two more are hidden in Secrets alongside the Chaos Jet relic:</p>'
            '<ul>'
            '<li><strong>Amberborne (500 Gold):</strong> Survive 20 minutes in Biggus Discus (Hurry Mode cuts this to 10 real minutes; spell <code class="spell-code">ambranata</code>). She is permanently bouncy and has a Luck-based chance to retrigger her latest invulnerability window.</li>'
            '<li><strong>Cannone Ladonna (5,000 Gold):</strong> Evolve Garneton with Spinach into Carnagon Heart (gameplay unlock only; no spell code).</li>'
            '<li><strong>Real Trio (Secret · 5,000 Gold · spell <code class="spell-code">thortretteste</code>):</strong> Defeat <strong>Sir Tristevere</strong> in Battle Area to watch Cicova the black cat run off, then head to the flag-marked <strong>Race</strong> track beside Lucky Fountain and beat Cicova to the southern finish tent within 45 seconds to spawn their coffin. <em>Tip:</em> Cutting straight across the center <strong>Danger Zone</strong> island is a legal shortcut while Cicova stays on the outer track, but straying too far out of bounds forfeits the race. Defeating Chest\'Ello is optional for Real Trio (though required for Amimic).</li>'
            '<li><strong>Chaos Jet relic (Secret · gameplay only):</strong> You must own <strong>both Real Trio and the Green Eyes Vizard relic</strong> (purchased for 60,000 Gold from Big Troubler in The Lycaeum, or spell <code class="spell-code">greeneyesbatdragon</code>) before the <strong>Bat Dragon</strong> will spawn in the closest Battle Arena to the right of spawn in Biggus Discus. Defeating Bat Dragon drops Chaos Jet, enabling Real Trio to morph into <strong>Sefi Rotto</strong> at Level 80 and evolve Vergamena into <strong>One Disserting Angel</strong>.</li>'
            '<li><strong>Baron Husker (Secret · 500 Gold · spell <code class="spell-code">lostinthemaize</code>):</strong> Solve "Feed corn to the crows" in The Coop using Ebony Wings with Magnet disabled. Follow our <a href="/vampire-survivors/baron-husker/">step-by-step Baron Husker route</a>.</li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-bat-dragon.webp',
                'Player fighting the large dark Bat Dragon boss inside the crimson zone of Biggus Discus',
                caption='Defeating the Bat Dragon in Biggus Discus (requires Real Trio + Green Eyes Vizard) drops Chaos Jet.'
            )
        ),
        (
            'darkanas',
            'How to unlock the 3 new Darkanas',
            '<p>After unlocking Amberborne and Cannone Ladonna, clear the three new Update 1.17 Darkana achievements (full 37-card filter on our <a href="/vampire-survivors/arcanas/">Arcanas &amp; Darkanas guide</a>):</p>'
            + table(
                ['Darkana', 'Unlock condition', 'Key effect', 'Spell'],
                [
                    ('XIV - Jaws of a Golden Sky', 'Stay invulnerable for 30 seconds as Amberborne.', 'Touching enemies while invulnerable or killing them with light-themed weapons can turn them into gold coins; Might scales with Fever.', '<code class="spell-code">aznarepmeTaL</code>'),
                    ('VII - Colorful Wall', 'Deal 1,000,000 total damage with Cannone Ladonna\'s timed explosions.', 'Bouncy projectiles gain extra bounce/Duration, can duplicate on bounce, and can make hit enemies bouncy.', '<code class="spell-code">orracli</code>'),
                    ('XV - Everything to Lose', 'Own all 4 base Chaos morph relics (Chaos Malachite, Rosalia, Lazulia, Altemanna), enter the portal east of spawn in Inverse Moongolow to reach the Haunted Treasury, and collect 1,000,000 total gold.', 'Halts gold gain; coins turn into exploding gold-scaled projectiles and kills raise your end-of-run gold multiplier.', '<code class="spell-code">olovaiDlI</code>'),
                ]
            )
            + '<p>Need earlier stages, relics, PowerUps, or spell codes? Continue with our <a href="/vampire-survivors/relics/">all 52 relics guide</a>, <a href="/vampire-survivors/powerups/">PowerUps buy order (incl. Fever)</a>, <a href="/vampire-survivors/codes/">full spell codes list</a>, or <a href="/vampire-survivors/unlocks/">Unlocks roadmap</a>.</p>'
        ),
    ]
    faqs = [
        (
            'How do I unlock the Biggus Discus stage in Vampire Survivors?',
            'Collect 40 Gilded Clovers across your runs by breaking torches and light sources, or enter ihaveaverygreatfriend in Secrets. Biggus Discus is a free base-game update (Patch 1.17.127) and does not require paid DLC.'
        ),
        (
            'How do I turn off Bouncy mode in Biggus Discus?',
            'Defeat Sir Tristevere or Chest\'Ello in Battle Area, head north, and deal heavy damage to the Wall of Greed to claim the Antipyretic relic. Afterward, you no longer spawn Bouncy automatically, and two yellow buttons beside the Shopping District tent let you toggle Bouncy mode manually.'
        ),
        (
            'How do I unlock the Chaos Jet relic in Biggus Discus?',
            'Own both Real Trio and the Green Eyes Vizard relic (bought for 60,000 Gold from Big Troubler in The Lycaeum), then defeat the Bat Dragon boss that spawns in the nearest Battle Arena to the right of spawn in Biggus Discus.'
        ),
        (
            'What evolves Mart-Hello and Garneton in Update 1.17?',
            'Mart-Hello evolves into Hammer-Dah with Parm Aegis (found in Yeetene Plaza), and Garneton evolves into Carnagon Heart with Spinach (sold in Shopping District after buying the stage map). Evolving Garneton also unlocks Cannone Ladonna.'
        ),
    ]
    return (
        route,
        location_shell(
            route=route,
            title='Vampire Survivors Biggus Discus: 1.17 Unlocks & Secrets',
            desc='Unlock Biggus Discus in Vampire Survivors 1.17.127: 40 Gilded Clovers, all 4 new characters, Mart-Hello and Garneton evolutions, relics, and 3 Darkanas.',
            h1='Vampire Survivors Biggus Discus: 1.17 Unlocks & Secrets',
            answer=answer,
            hero_fig=hero,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/biggus-discus-unlocks-menu.webp',
            with_tools=True,
        ),
    )


def pages(shell, ext, table):
    return [
        baron_husker_page(table),
        biggus_discus_page(table, ext),
    ]
