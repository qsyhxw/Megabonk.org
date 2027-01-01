"""Reviewed lightweight tasks and Vampire Survivors hub/entity builders."""
from pathlib import Path
from html import escape
import re
from guide_images import decorate
from site_analytics import write_html
from game_sections import navigation
from play_recommendations import recommendations, stylesheet
from vampire_entities_20261230 import quick_bar, fig, faq_block

ROOT = Path(__file__).resolve().parents[1]
DEMO = 'https://poncle.itch.io/vampire-survivors'
ONLINE = 'https://poncle.games/vs-online-faq'
LOCAL = 'https://poncle.games/coop-faq'
STEAM = 'https://store.steampowered.com/app/1794680/Vampire_Survivors/'
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗<span class="sr-only"> (external website)</span></a>'


def ref(n):
    return f'<sup class="ref"><a href="#source-{n}" aria-label="Source {n}">[{n}]</a></sup>'


def table(head, rows):
    return (
        '<div class="table-wrap" role="region" aria-label="Comparison; scroll horizontally on small screens" tabindex="0">'
        '<table><thead><tr>'
        + ''.join('<th scope="col">' + h + '</th>' for h in head)
        + '</tr></thead><tbody>'
        + ''.join('<tr>' + ''.join('<td>' + c + '</td>' for c in row) + '</tr>' for row in rows)
        + '</tbody></table></div>'
    )


def shell(route, title, desc, h1, answer, parts, sources, script=False, recs=False):
    nav = navigation(route)
    body = ''.join(f'<section id="{i}"><h2>{h}</h2>{text}</section>' for i, h, text in parts)
    source = (
        '<section class="sources" id="sources"><h2>Sources &amp; verification</h2><ol>'
        + ''.join(f'<li id="source-{i}">{ext(u, l)} — {d}</li>' for i, (u, l, d) in enumerate(sources, 1))
        + '</ol><a class="back" href="#guide">Back to guide ↑</a></section>'
    )
    related = (
        '<section><h2>Related choices</h2><div class="related">'
        '<a href="/vampire-survivors/">Official browser demo</a>'
        '<a href="/vampire-survivors/co-op/">Co-op compatibility</a>'
        '<a href="/games-like-vampire-survivors/">Choose a browser survivor</a>'
        '</div></section>'
    )
    html = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title><meta name="description" content="{escape(desc, quote=True)}">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:type" content="article"><meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(desc, quote=True)}"><meta property="og:url" content="https://megabonk.org{route}">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/pokebonk/site.css">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/vampire-survivors/site.css">{AD}'
        f'{"<script defer src=\"/assets/vampire-survivors/compatibility.js\"></script>" if script else ""}'
        f'</head><body class="guide-layout vs-guide">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap"><a class="brand" href="/"><span>Megabonk.org<small>Independent games &amp; guides</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main"><header class="article-head" id="guide">'
        f'<p class="eyebrow">INDEPENDENT PLAYER GUIDE · VAMPIRE SURVIVORS</p><h1>{h1}</h1>'
        f'<div class="answer">{answer}</div>'
        f'<p class="byline">By Megabonk.org · original checks 5 November 2026; progression links updated 9 November · Vampire Survivors is by poncle.</p></header>'
        f'<div class="article-layout"><nav class="toc" aria-label="On this page"><strong>On this page</strong>'
        + ''.join(f'<a href="#{i}">{h}</a>' for i, h, _ in parts)
        + f'</nav><article class="prose">{body}{source}{related}</article></div>'
        + (recommendations('vampire-survivors') if recs else '')
        + '</main><footer class="footer"><div class="wrap footer-grid"><div><strong>A guide for your next run.</strong>'
        '<p>Independent editorial. Not affiliated with poncle or the creators of the games linked here.</p>'
        '<a href="/#wiki-start">More games &amp; guides →</a></div>'
        '<nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a>'
        '<a href="/privacy-policy#vampire-survivors">Privacy</a></nav></div></footer></body></html>'
    )
    if route.startswith('/vampire-survivors/'):
        html = re.sub(r'<link rel="stylesheet" href="/assets/pokebonk/site\.css(?:\?v=[0-9a-f]+)?">\n?', '', html)
        html = html.replace('/assets/vampire-survivors/site.css', '/assets/vampire-survivors/theme.css')
        html = html.replace('class="guide-layout vs-guide"', 'class="guide-layout vs-theme vs-guide"')
    html = decorate(route, html)
    if route.startswith('/vampire-survivors/'):
        html = html.replace(
            '<a class="brand" href="/"><span>Megabonk.org<small>Independent games &amp; guides</small></span></a>',
            '<a class="brand" href="/vampire-survivors/"><span>Vampire Survivors<small>Independent player guides</small></span></a>',
        )
    if route == '/vampire-survivors/':
        from vampire_home import redesign
        html = redesign(html)
    return stylesheet(html) if recs else html


def demo_page():
    answer = (
        f'<p><strong>Yes: poncle still hosts a free browser demo on itch.io.</strong> It is the old <strong>v0.2.4 Demo</strong>, '
        f'not the current commercial game or its online co-op edition. Open it on the author\'s site; this guide explains the first steps and what will not carry over.</p>'
        f'<p>{ext(DEMO, "poncle on itch.io · open the original demo")}</p>'
    )
    parts = [
        (
            'demo',
            'Open the original demo',
            f'<p>Use <strong>poncle.itch.io/vampire-survivors</strong>, then select <strong>Run game</strong>. You are leaving Megabonk.org to play on the author\'s page. We do not embed this page: its response policy allows framing only within its own itch.io context. No game is loaded by reading this guide.</p>'
            '<p>The client runs <strong>v0.2.4 - Demo</strong>: click Run game → title → Start → Antonio → Confirm → Start → active battlefield. Use arrow keys or WASD to move while weapons fire automatically.</p>',
        ),
        (
            'start',
            'Start your first run',
            '<ol><li>After <strong>Run game</strong>, click inside the game if it is still showing the title artwork. The main menu has a blue <strong>Start</strong> button.</li>'
            '<li>Choose <strong>Start</strong>. On a fresh profile Antonio is available; the other visible starting portraits unlock with Gold.</li>'
            '<li>Choose Antonio, select <strong>Confirm</strong>, then <strong>Start</strong> to enter Mad Forest directly.</li>'
            '<li>Use the arrow keys to move away from approaching waves while attacks fire automatically.</li></ol>'
            '<p>Concentrate upgrades into two or three offensive weapons instead of spreading levels thinly across six unupgraded slots. Experience gems and floor pickups stay on the map, so loop back when swarms open up. For the modern full game, jump straight to our <a href="/vampire-survivors/beginners-guide/">Commercial Beginner\'s Guide</a>.</p>',
        ),
        (
            'editions',
            'Demo or current full game?',
            table(
                ['You want', 'Choose', 'Important difference'],
                [
                    ('A free original browser sample', ext(DEMO, 'poncle · itch.io demo'), 'Old v0.2.4 demo with 7 characters, 22 weapons, 12 power-ups and 1 stage.'),
                    ('Current content and paid DLC', ext(STEAM, 'Steam · current commercial edition'), 'Full Patch 1.17.127 game with Arcanas, Darkanas, Biggus Discus, and DLC expansions.'),
                    ('Play online with a friend', '<a href="/vampire-survivors/co-op/">Check both devices and stores first</a>', 'Commercial edition only; native online compatibility depends on both storefronts.'),
                    ('A different browser survivor', '<a href="/games-like-vampire-survivors/">Choose by setup and play style</a>', 'Separate browser survivor games with independent saves and controls.'),
                ],
            ),
        ),
        (
            'guides',
            'Full-game progression guides',
            '<p>Choose the task you are working on in the commercial game.</p><ul>'
            '<li><a href="/vampire-survivors/evolutions/">Weapon evolutions and combo checks</a> — searchable 33-recipe chart plus chest checks.</li>'
            '<li><a href="/vampire-survivors/sammy/">Sammy unlock &amp; Gold Farm build</a> — Lake Foscari hidden room and Vicious Hunger setup.</li>'
            '<li><a href="/vampire-survivors/queen-sigma/">Queen Sigma &amp; Victory Sword</a> — Collection 1.0, 5 Arcanas, and Sole Solution.</li>'
            '<li><a href="/vampire-survivors/infinite-corridor/">Infinite Corridor</a> — Yellow Sign, both rings, and 7/9/9 level checks.</li>'
            '</ul>',
        ),
        (
            'game-facts',
            'Full game: genre, dates and Switch 2',
            f'<p><strong>Vampire Survivors is a time-survival action roguelite:</strong> move through enemy crowds while weapons attack automatically, then choose upgrades as you gain levels. Steam lists <strong>17 December 2021</strong> for Early Access and <strong>20 October 2022</strong> for full release.</p>'
            f'<p><strong>Nintendo Switch 2 compatibility:</strong> Nintendo lists the Nintendo Switch edition as supported on Switch 2 with behavior consistent with Switch. For multiplayer across devices, use the <a href="/vampire-survivors/co-op/">Co-op Storefront Compatibility Checker</a>.</p>',
        ),
        (
            'save',
            'Keep demo progress separate',
            '<p>The itch.io web demo save does not transfer to Steam or console versions. Use the same browser profile when returning to the demo, and switch to the full edition when starting long-term Unlocks, Arcanas, or Collection 1.0 runs.</p>',
        ),
        (
            'play-together',
            'Looking for multiplayer?',
            '<p>The modern commercial game supports up to 4-player local and native online co-op, while the old browser demo is solo-only. Test both players\' storefronts directly in our <a href="/vampire-survivors/co-op/?p1=ms&p2=xbox#check">Co-op Compatibility Checker</a>.</p>',
        ),
        (
            'alternatives',
            'Want more browser choices?',
            '<p>For a 3D Pokémon survivor, start with <a href="/pokebonk/play/">PokeBonk</a>. For Warcraft-inspired survival, use <a href="/azeroth-survivors/play/">Azeroth Survivors</a>. For Diablo-style play, check <a href="/d2-survivors/setup/">D2 Survivors setup</a>. <a href="/games-like-vampire-survivors/">Compare all browser survivor routes</a>.</p>',
        ),
    ]
    return shell(
        '/vampire-survivors/',
        'Vampire Survivors Browser Demo: Original & Start Guide',
        'Open poncle’s original Vampire Survivors browser demo, follow the first-run steps, and check its content, save limits and full-game differences.',
        'Vampire Survivors browser demo',
        answer,
        parts,
        [
            (DEMO, 'poncle · original itch.io demo', 'Original v0.2.4 browser demo and save FAQ.'),
            (STEAM, 'Steam · Vampire Survivors', 'Commercial full edition and Patch 1.17.127 updates.'),
            (ONLINE, 'poncle · online FAQ', 'Native online co-op storefront ecosystem rules.'),
        ],
        recs=True,
    )


def coop_page():
    route = '/vampire-survivors/co-op/'
    nav = navigation(route)
    opts = [
        ('steam', 'Steam on PC'),
        ('ms', 'Microsoft Store / Game Pass on PC'),
        ('xbox', 'Xbox Series X|S'),
        ('ps4', 'PlayStation 4'),
        ('ps5', 'PlayStation 5'),
        ('switch', 'Nintendo Switch'),
        ('mobile', 'Android / iOS'),
        ('demo', 'Old itch.io browser demo'),
        ('epic', 'Epic Games Store'),
        ('other', 'Another / unspecified edition'),
    ]
    options = '<option value="">Choose a copy…</option>' + ''.join(f'<option value="{v}">{l}</option>' for v, l in opts)
    qbar = quick_bar(
        'Test common co-op storefront pairs immediately',
        [
            ('/vampire-survivors/co-op/?p1=ms&p2=xbox#check', 'Game Pass PC ↔ Xbox →', 'Supported Xbox ecosystem crossplay'),
            ('/vampire-survivors/co-op/?p1=ps4&p2=ps5#check', 'PS4 ↔ PS5 →', 'Supported PlayStation cross-gen'),
            ('/vampire-survivors/co-op/?p1=steam&p2=xbox#check', 'Steam ↔ Xbox →', 'Check cross-ecosystem block'),
            ('/vampire-survivors/co-op/?p1=steam&p2=steam#check', 'Steam ↔ Steam →', 'Same-storefront online + DLC check'),
            ('/vampire-survivors/dlc/', 'Shared DLC Rules →', 'Compare expansions before hosting'),
        ],
    )
    tool = (
        f'<form class="tool" id="pair-form"><div class="tool-grid">'
        f'<label>Player 1: device and store<select name="player1" required>{options}</select></label>'
        f'<label>Player 2: device and store<select name="player2" required>{options}</select></label>'
        f'</div><button type="submit">Check our copies</button><button type="reset">Clear choices</button>'
        f'<p id="pair-status" role="status" aria-live="polite">Choose two copies to check a documented route.</p>'
        f'<div id="pair-result" class="result" hidden><h3 id="pair-title" tabindex="-1"></h3><p id="pair-text"></p>'
        f'<p>Next: <a href="#start">start a compatible online session</a> or <a href="#local">check shared-screen options</a>. '
        f'{ext(ONLINE, "poncle · current online FAQ")}</p></div>'
        f'<noscript><p>The interactive check needs JavaScript. Use the compatibility table below for the same documented pairs.</p></noscript></form>'
    )
    parts = [
        (
            'check',
            'Check your two copies (shareable link)',
            '<p>Select both players\' devices and storefronts to check <strong>native online co-op</strong> rules. Share any checked pair with <strong>Copy share link</strong>—selections live only in the URL with zero cookies or storage.</p>'
            + tool,
        ),
        (
            'pairs',
            'Documented platform pairs at a glance',
            table(
                ['Two copies', 'Native online result', 'Before you start'],
                [
                    ('Steam ↔ Steam', 'Supported within the same edition', 'Current commercial game, one device and copy each.'),
                    ('Microsoft Store/Game Pass PC ↔ Xbox Series X|S', 'Supported within the Xbox ecosystem', 'PC must run the Microsoft Store edition; Steam PC is a separate ecosystem.'),
                    ('PS4 ↔ PS5', 'Supported within PlayStation', 'Each player needs their own copy, console, and PlayStation online access.'),
                    ('Switch ↔ Switch', 'Same-platform online route', 'Use the current console build and Nintendo Switch Online.'),
                    ('Steam ↔ console; Xbox ↔ PlayStation; Switch ↔ other ecosystems', 'Not supported natively', 'Room codes do not bridge separate console/PC storefronts.'),
                    ('Epic ↔ Steam or unlisted storefront pair', 'Unconfirmed', 'Verify directly in poncle\'s online FAQ before buying a second copy.'),
                    ('Android/iOS ↔ remote players', 'Mobile excluded from native online launch', 'Use local mobile co-op with Bluetooth controllers instead.'),
                    ('Old itch.io demo ↔ current game', 'No online mode', 'The v0.2.4 browser demo is solo-only.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/coop-controls-1087.webp',
                'Vampire Survivors local co-op options menu showing Assign Controller to Player 1 toggle for shared-screen setups',
                eager=True,
                width=1087,
                height=728,
            ),
        ),
        (
            'crossplay',
            'Is Vampire Survivors crossplay?',
            '<p><strong>Only within the same platform ecosystem.</strong> Microsoft Store / Game Pass PC pairs with Xbox Series X|S, and PS4 pairs with PS5. Steam cannot natively join Xbox, PlayStation, or Switch rooms via room codes. Use the preset buttons above or the interactive checker to confirm your exact copies.</p>',
        ),
        (
            'start',
            'Start a compatible online session',
            '<ol>'
            '<li><strong>Verify both storefronts match an allowed pair above.</strong></li>'
            '<li><strong>Confirm DLC ownership before hosting.</strong> Everyone in the room must own a paid expansion (such as <a href="/vampire-survivors/ode-to-castlevania/">Ode to Castlevania</a> or <a href="/vampire-survivors/sammy/">Tides of the Foscari</a>) to launch shared DLC stages.</li>'
            '<li><strong>Open Online from the main menu.</strong> One player hosts and shares the room code (Xbox also supports platform invites); there is no public random matchmaking.</li>'
            '<li><strong>Pick from your own unlocked characters.</strong> The host\'s save determines available stages and pickups.</li>'
            '<li><strong>Choose whether to apply run progress afterward.</strong> At run end, each player selects whether to merge the group\'s unlocks into their own save.</li>'
            '</ol>',
        ),
        (
            'local',
            'Same room (couch co-op) or Steam Remote Play?',
            '<p><strong>Local co-op shares one screen; native online lets up to 4 players roam independently.</strong> You cannot mix couch co-op and native online players in the same session. On local PC, assign one input device per player—if one player uses keyboard and another uses a controller, disable <strong>Assign Controller to Player 1</strong> in Options.</p>'
            '<p>On mobile, local co-op uses landscape orientation with extra Bluetooth controllers. On Steam, <strong>Remote Play Together</strong> streams one host\'s local shared-screen session rather than opening independent online cameras.</p>'
            + fig(
                '/assets/vampire-survivors/frames/baron-husker-coop-start.webp',
                'Vampire Survivors stage setup screen ready to start a run with chosen character and weapon loadout',
            ),
        ),
        (
            'room-help',
            'When a room code does not work',
            '<ol>'
            '<li><strong>Verify exact storefronts, not just Windows vs Console.</strong> Steam PC and Microsoft Store PC cannot join each other\'s room codes.</li>'
            '<li><strong>Confirm the run has not already started.</strong> Disconnected clients cannot rejoin a run already in progress.</li>'
            '<li><strong>Check host stability.</strong> If the host disconnects, the session ends; if a client drops, remaining players continue.</li>'
            '<li><strong>Confirm identical game patch and DLC selection.</strong> Update all devices to Patch 1.17.127 before retrying.</li>'
            '</ol>',
        ),
    ]
    faqs = [
        ('Can Steam PC play Vampire Survivors online with Xbox Game Pass PC?', 'No. Steam PC is a separate ecosystem from Microsoft Store / Xbox Game Pass PC. Game Pass PC crossplays with Xbox Series X|S, while Steam pairs with Steam.'),
        ('Can PS4 and PS5 play Vampire Survivors together online?', 'Yes. PS4 and PS5 share the PlayStation online ecosystem; each player needs their own console, copy, and required online subscription.'),
        ('Does everyone need to own the DLC for online co-op?', 'Yes. The base game is enough for base stages, but every player in an online room must own any DLC pack you want to play together.'),
        ('Can two couch co-op players join an online co-op room?', 'No. Local shared-screen co-op and native online co-op cannot be combined inside the same session.'),
    ]
    toc_links = ''.join(f'<a href="#{i}">{escape(h)}</a>' for i, h, _ in parts) + '<a href="#faq">Quick answers</a>'
    body = ''.join(f'<section id="{i}"><h2>{escape(h)}</h2>{content}</section>' for i, h, content in parts)
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>Vampire Survivors Co-op: Crossplay &amp; Storefront Check</title>'
        f'<meta name="description" content="Check Vampire Survivors co-op by device and storefront. Compare native online, local play, DLC requirements, room codes and individual progress.">'
        f'<link rel="canonical" href="https://megabonk.org{route}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="Vampire Survivors Co-op: Crossplay &amp; Storefront Check">'
        f'<meta property="og:description" content="Check Vampire Survivors co-op by device and storefront. Compare native online, local play, DLC requirements, room codes and individual progress.">'
        f'<meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org/assets/vampire-survivors/coop-controls-1087.webp">'
        f'<link rel="icon" href="/favicon.ico">'
        f'<link rel="stylesheet" href="/assets/guide-article-layout.css">'
        f'<link rel="stylesheet" href="/assets/vampire-survivors/theme.css">'
        f'{AD}<script defer src="/assets/vampire-survivors/compatibility.js"></script></head>'
        f'<body data-v320="1" class="guide-layout vs-theme vs-guide" data-format="entry">'
        f'<a class="skip" href="#main">Skip to content</a>'
        f'<header class="top"><div class="wrap">'
        f'<a class="brand" href="/vampire-survivors/"><span>Vampire Survivors<small>Independent player guides</small></span></a>'
        f'<nav class="desktop-nav" aria-label="Main navigation">{nav}</nav>'
        f'<details class="mobile-nav"><summary>Menu</summary>'
        f'<nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details>'
        f'</div></header>'
        f'<main class="wrap" id="main">'
        f'<header class="article-head" id="guide">'
        f'<p class="eyebrow">VAMPIRE SURVIVORS · CO-OP &amp; CROSSPLAY CHECKER</p>'
        f'<h1>Vampire Survivors co-op: can you play together?</h1>'
        f'<div class="answer"><p><strong>Online co-op supports up to four players, but stores and ecosystems matter.</strong> Microsoft Store/Game Pass PC pairs with Xbox Series X|S, and PS4 pairs with PS5. Steam-to-console and Xbox-to-PlayStation are not supported natively. Check both copies below or click a preset pair.</p></div>'
        f'<p class="byline">Megabonk.org · Updated 30 December 2026 · Patch 1.17.127</p>'
        f'</header>{qbar}'
        f'<div class="article-layout"><nav class="toc" aria-label="On this page"><strong>On this page</strong>{toc_links}</nav>'
        f'<article class="prose">{body}{faq_block(faqs)}</article></div></main>'
        f'<footer class="footer"></footer></body></html>'
    )


def compare_page():
    answer = '<p><strong>Choose by setup first.</strong> Try the original Vampire Survivors demo for a small no-purchase sample, PokeBonk for a 3D Pokémon survivor, Aethus’s Azeroth Survivors for Warcraft-style classes, or D2 Survivors if you want Diablo-style progression and understand the edition’s file requirements. These are separate games, not interchangeable builds or shared saves.</p>'
    parts = [
        (
            'choose',
            'Choose a browser survivor',
            table(
                ['Your priority', 'Start here', 'Setup and limits'],
                [
                    ('Original Vampire Survivors, no purchase', '<a href="/vampire-survivors/">Official itch.io demo guide</a>', 'Old v0.2.4, one-stage demo. It is not the modern DLC or online edition. ' + ref(1)),
                    ('3D movement and Pokémon-themed upgrades', '<a href="/pokebonk/play/">PokeBonk browser entry</a>', 'Our Play page identifies its selected third-party host and captured version. Do not assume that host shares the original account or save. ' + ref(2)),
                    ('Warcraft-style class choices', '<a href="/azeroth-survivors/play/">Azeroth Survivors original launch</a>', 'Open Aethus’s original site in a new tab. Check WebGPU support and keep saves with their original host. ' + ref(3)),
                    ('Diablo-style classes and loot', '<a href="/d2-survivors/setup/">D2 Survivors edition/setup guide</a>', 'The original route requires your own compatible Diablo game files; a hosted edition can differ. Check which route you are opening. ' + ref(4)),
                ],
            )
            + '<p>This is a setup and play-style comparison, not a tested performance ranking. Earlier game captures retain their dates; every game is not re-tested for a full run today.</p>',
        ),
        (
            'original-demo',
            'Try the original first',
            f'<p>If you want to know whether the automatic-attack loop suits you, the author\'s old <a href="/vampire-survivors/">Vampire Survivors browser demo</a> is the most direct sample. Its title displayed v0.2.4 Demo during the short startup check on 5 November 2026. Expect a small older sample, not the present commercial game. The author says its save does not transfer to Steam. {ref(1)}</p><p>{ext(DEMO, "poncle · open original demo in a new tab")}</p><p>If your actual goal is multiplayer with a friend, first use the <a href="/vampire-survivors/co-op/">commercial edition’s compatibility check</a>. A browser demo and an online multiplayer mode answer different questions.</p>',
        ),
        (
            'pokemon',
            'Pick the Pokémon survivor you mean',
            f'<p><a href="/pokebonk/">PokeBonk</a> is the 3D survivor choice in this comparison: movement, automatic attacks and run upgrades in a Pokémon-themed setting. Our <a href="/pokebonk/play/">Play entry</a> labels the selected host and its version, so check that label before following an original-game guide. {ref(2)}</p><p><a href="/poke-survivor/">PokéSurvivor</a> is another survivor project with its own host and progress. “Pokémon Vampire Survivors” does not uniquely identify either game. PokéVersus and Poké Arena 2D are competitive arena games; Spires of Azeroth is turn-based card play. Their presence in our wider game recommendations does not make them automatic-attack survivor substitutes.</p><p>Choose by the game shown and the host domain, then keep its own save instructions. Shared character names do not imply account or save compatibility.</p>',
        ),
        (
            'warcraft',
            'Choose Aethus’s game for Warcraft classes',
            f'<p><a href="/azeroth-survivors/">Azeroth Survivors</a> uses Warcraft-inspired class and upgrade choices. The original is <strong>wow.aethus.pl</strong>; use our <a href="/azeroth-survivors/play/">original launch guide</a> to check the host, first-load requirements and browser support. It opens the original in a new tab, not a copied client. {ref(3)}</p><p>{ext("https://wow.aethus.pl/", "Aethus · original game")}</p><p>Choose this when classes are the draw and you have a usable WebGPU browser/device. Follow the <a href="/azeroth-survivors/beginners-guide/">first-run guide</a> rather than importing expectations from World of Warcraft or an unrelated fan project. Keep existing saves with the host that created them.</p>',
        ),
        (
            'diablo',
            'Read the D2 setup before pressing Play',
            f'<p><a href="/d2-survivors/">D2 Survivors</a> is the Diablo II-inspired option. Its original route uses compatible files supplied from your own game installation. Our <a href="/d2-survivors/setup/">setup guide</a> distinguishes the original route from the selected hosted edition, whose file and save behavior can differ. Do not download game-data archives from an unknown third party just to follow a “free browser” headline. {ref(4)}</p><p>{ext("https://d2survivors.lol/", "D2 Survivors · original project")}</p><p>Choose it for the class-and-loot setting if that setup suits you; choose the original Vampire Survivors demo instead if you only want a small browser sample without supplying Diablo files. The same host/browser precaution applies when continuing a run.</p>',
        ),
        (
            'megabonk',
            'Want a 3D commercial alternative?',
            f'<p>For a downloaded 3D survivor rather than browser play, read our existing <a href="/faq/is-megabonk-worth-it#comparison">Megabonk comparison</a>. It covers the movement and gameplay differences without creating another overlapping comparison page. Buy/no-buy decisions and browser availability are separate tasks. Vampire Survivors already has modern co-op; check the <a href="/vampire-survivors/co-op/">mode and storefront rules</a> rather than assuming the entire genre is single-player. {ref(5)}</p>',
        ),
    ]
    return shell(
        '/games-like-vampire-survivors/',
        'Browser Games Like Vampire Survivors: Choose Your Route',
        'Choose browser games like Vampire Survivors by play style and setup. Compare the original demo, PokeBonk, Azeroth Survivors and D2 file requirements.',
        'Browser games like Vampire Survivors',
        answer,
        parts,
        [
            (DEMO, 'poncle · original Vampire Survivors demo', 'Author description, content and save-transfer boundary; v0.2.4 opening checked 5 November 2026.'),
            ('https://pokebonk.com/', 'PokeBonk · original game', 'Original-game identity; our linked Play page separately identifies its selected third-party edition, v0.8.27 captured 26 October 2026. No cross-host migration claim.'),
            ('https://wow.aethus.pl/', 'Aethus · original Azeroth Survivors', 'Original browser route and WebGPU/startup boundaries; linked site guides preserve individual version/capture dates. No current full-run benchmark.'),
            ('https://d2survivors.lol/', 'D2 Survivors · original project', 'Original route and own-game-file boundary; our setup/Play pages distinguish hosted editions and their separate saves.'),
            (ONLINE, 'poncle · online FAQ', 'Modern Vampire Survivors online co-op exists; platform and mode restrictions checked 5 November 2026.'),
        ],
    )


def build():
    from vampire_progression import pages
    from vampire_batch import pages as batch_pages
    from vampire_buquan_20261222 import pages as buquan_pages
    from vampire_otc_20261226 import pages as otc_pages
    from vampire_buquan_20261228 import pages as buquan28_pages
    from vampire_entities_20261230 import pages as entity30_pages
    from vampire_entities_20270101 import pages as entity01_pages

    tasks = (
        [
            ('/vampire-survivors/', demo_page()),
            ('/vampire-survivors/co-op/', coop_page()),
            ('/games-like-vampire-survivors/', compare_page()),
        ]
        + pages(shell, ext, table)
        + batch_pages(shell, ext, table)
        + buquan_pages(shell, ext, table)
        + otc_pages(shell, ext, table)
        + buquan28_pages(shell, ext, table)
        + entity30_pages(shell, ext, table)
        + entity01_pages(shell, ext, table)
    )
    for route, html in tasks:
        f = ROOT / route.strip('/') / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        write_html(f, html, encoding='utf-8')
    f = ROOT / 'faq/is-megabonk-worth-it.html'
    orig = f.read_text(encoding='utf-8')
    s = orig
    s = s.replace(
        '<section>\n          <h2>How Does It Compare to Vampire Survivors &amp; Other Survivors?</h2>',
        '<section id="comparison">\n          <h2>How Does It Compare to Vampire Survivors &amp; Other Survivors?</h2>',
    )
    s = s.replace(
        '<li>It’s all <strong>single-player only</strong> for now.</li>',
        '<li>The solo survivor loop is a useful comparison, but Vampire Survivors also has local and online co-op. <a href="/vampire-survivors/co-op/">Check its mode and storefront requirements</a> before planning a session with friends. <a href="https://poncle.games/vs-online-faq" target="_blank" rel="noopener noreferrer">poncle · online FAQ ↗</a> (checked 5 November 2026).</li>',
    )
    if s != orig:
        write_html(f, s, encoding='utf-8')
    f = ROOT / 'index.html'
    orig = f.read_text(encoding='utf-8')
    s = orig
    if 'id="vampire-survivors-entry"' not in s:
        s = s.replace(
            '<div class="route-grid">',
            '<div class="route-grid"><a class="route-card" id="vampire-survivors-entry" href="/vampire-survivors/"><h3>Vampire Survivors</h3><p>Open the original browser demo, check edition limits and follow the first-run steps.</p><span class="route-link">Original demo &amp; start guide →</span></a><a class="route-card" id="vs-coop-entry" href="/vampire-survivors/co-op/"><h3>Can you play together?</h3><p>Check Vampire Survivors co-op by both players’ devices and storefronts.</p><span class="route-link">Check co-op copies →</span></a><a class="route-card" id="vs-alternatives-entry" href="/games-like-vampire-survivors/"><h3>Choose a browser survivor</h3><p>Compare the original demo, Pokémon, Warcraft and Diablo-inspired routes by setup.</p><span class="route-link">Compare browser choices →</span></a>',
            1,
        )
    if s != orig:
        write_html(f, s, encoding='utf-8')
    f = ROOT / 'privacy-policy.html'
    orig = f.read_text(encoding='utf-8')
    s = orig
    if 'id="vampire-survivors"' not in s:
        s = s.replace(
            '</body>',
            '<h2 id="vampire-survivors">Vampire Survivors guides and compatibility check</h2><p>Updated 5 November 2026. The compatibility check reads the two selections locally in the page; it does not store them, upload them, connect to a game lobby or access your saves. Original-game and support links open external destinations only when followed; no Vampire Survivors game is embedded. Existing page analytics and advertising remain as described above. The external publisher operates any game storage, account or connection features on its own site.</p></body>',
            1,
        )
    if s != orig:
        write_html(f, s, encoding='utf-8')
    from vampire_trust import build as build_trust
    build_trust()
    import subprocess
    import sys
    subprocess.run([sys.executable, str(ROOT / 'scripts/register_page.py'), str(ROOT), 'vampire-survivors'], check=True)
    from game_seo import edit as seo_edit
    for fp in (ROOT / 'vampire-survivors').rglob('index.html'):
        t = fp.read_text(encoding='utf-8')
        n = seo_edit(fp, t)
        if n != t:
            fp.write_text(n, encoding='utf-8', newline='\n')
    print(f'Built {len(tasks)} Vampire Survivors and comparison tasks, plus reproducible site patches.')


if __name__ == '__main__':
    build()
