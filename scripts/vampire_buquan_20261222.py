"""Update 1.17.127 (Biggus Discus) & Baron Husker guides for Vampire Survivors (SOP v3.55, F5 location)."""
from html import escape
from game_sections import navigation

AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
STEAM_117 = 'https://store.steampowered.com/news/app/1794680/'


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


def location_shell(route, title, desc, h1, answer, hero_fig, parts, faq_items, og_img, ext_link=None):
    nav = navigation(route)
    toc_links = ''.join(f'<a href="#{i}">{escape(h)}</a>' for i, h, _ in parts)
    if faq_items:
        toc_links += '<a href="#faq">Quick answers</a>'
    body = ''.join(f'<section id="{i}"><h2>{escape(h)}</h2>{content}</section>' for i, h, content in parts)
    faq_html = faq_block(faq_items) if faq_items else ''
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
        f'{AD}</head>'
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
        f'<p class="byline">Megabonk.org · Updated 22 December 2026 · Patch 1.17.127</p>'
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
    hero = fig(
        '/assets/vampire-survivors/frames/baron-husker-feed-corn.webp',
        'Exdash standing on the western grass of The Coop while Ebony Wings flies toward the circle of corn pickups',
        eager=True,
    )
    answer = (
        '<p><strong>Turn off Magnet, enter The Coop with Ebony Wings (Exdash starts with it), walk straight west to the ring of six corn pickups, and let the crow eat all six without touching them yourself.</strong> '
        'Quit after the unlock chime and buy Baron Husker for 500 Gold.</p>'
    )
    parts = [
        (
            'prereqs',
            'Prerequisites and setup before starting',
            '<p>Complete two unlocks and adjust your pickup range before entering the stage. A large Magnet radius pulls the corn directly into your character and blocks the secret.</p>'
            + table(
                ['Requirement', 'How to prepare', 'Why it matters'],
                [
                    ('The Coop stage', 'Pick up 500 Floor Chickens across your lifetime runs.', 'The secret corn circle only spawns on the western edge of The Coop.'),
                    ('Ebony Wings', 'Level Peachone to 7 in a run, or select Exdash Exiviiq.', 'Holding Ebony Wings opens the hidden western area and provides the crow that eats the corn.'),
                    ('Magnet disabled', 'Refund or turn off the permanent Magnet PowerUp, and skip Attractorb.', 'Your character must not vacuum up the corn before the crow reaches it.'),
                    ('Max Weapons: 1 (optional)', 'Limit your run to one weapon slot when starting as Exdash.', 'Prevents extra weapons or level-up distractions while you walk west.'),
                ]
            )
            + fig(
                '/assets/vampire-survivors/frames/baron-husker-secrets-hint.webp',
                'Vampire Survivors Secrets menu highlighting the Feed corn to the crows hint above the Biggus Discus entries',
                caption='The Secrets menu lists the hint as "Feed corn to the crows" after Update 1.17.127.'
            )
            + '<p>You do not have to play as Exdash Exiviiq specifically: any character who holds Ebony Wings can complete the route. Exdash simply removes RNG because Ebony Wings is already in slot one and his low movement speed makes it easier to stop outside the corn circle. If you still need the Secrets menu itself, follow our <a href="/vampire-survivors/secret-characters/#menu">Forbidden Scrolls of Morbane route</a>.</p>'
        ),
        (
            'route',
            'Step-by-step route in The Coop',
            '<ol>'
            '<li><strong>Turn off Magnet in PowerUps.</strong> Open the PowerUps screen from the main menu and remove points from Magnet (or disable it) so your pickup radius stays minimal.</li>'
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
            'Baron Husker stats and corn mechanic',
            '<p>Baron Husker is a scarecrow-themed secret character added in the free <a href="/vampire-survivors/biggus-discus/">Update 1.17.127 (Biggus Discus)</a> patch.</p>'
            + table(
                ['Property', 'Details'],
                [
                    ('Unlock cost', '500 Gold base cost in Character Selection'),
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
                    ('The Coop does not appear in Stage Selection', 'You have not collected 500 lifetime Floor Chickens yet.', 'Farm light sources in stages like Mad Forest or Inlaid Library until The Coop unlocks.'),
                    ('The chime played but Baron Husker is missing', 'You have not ended the run or purchased him in Character Selection.', 'Quit the run cleanly through the pause menu, then scroll to the secret characters section and buy him for 500 Gold.'),
                ]
            )
            + '<p>Working through the rest of the December 2026 patch? Jump to the full <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 unlocks guide</a>, check other <a href="/vampire-survivors/secret-characters/">secret character routes</a>, or review <a href="/vampire-survivors/evolutions/">weapon evolutions</a>.</p>'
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
        ),
    )


def biggus_discus_page(table, ext):
    route = '/vampire-survivors/biggus-discus/'
    hero = fig(
        '/assets/vampire-survivors/frames/biggus-discus-unlocks-menu.webp',
        'Vampire Survivors Update 1.17.127 Unlocks EXTRA menu listing Biggus Discus objectives for Amberborne, Mart-Hello, Amimic, Antipyretic, MP Shout, Garneton, and Darkana XV',
        eager=True,
    )
    answer = (
        '<p><strong>Collect 40 Gilded Clovers across your runs to unlock Biggus Discus in Update 1.17.127.</strong> '
        'The free patch adds 4 characters (Amberborne, Cannone Ladonna, Real Trio, Baron Husker), Mart-Hello and Garneton evolutions, Amimic, new relics, and 3 Darkanas.</p>'
    )
    parts = [
        (
            'checklist',
            'Update 1.17.127 complete unlock checklist',
            '<p>Use this table to plan your 1.17 runs in order. Everything below is part of the free Update 1.17.127 base-game patch released on 15 December 2026 ('
            + ext(STEAM_117, 'Steam · Vampire Survivors patch news')
            + ').</p>'
            + table(
                ['Category', 'Unlock', 'Requirement'],
                [
                    ('Stage', 'Biggus Discus', 'Collect 40 Gilded Clovers from light sources across runs.'),
                    ('Relics', 'Stage Map & MP Shout', 'Buy both directly at the start of Biggus Discus (MP Shout enables the Announcer from your next run).'),
                    ('Relic', 'Antipyretic', 'Deal heavy damage to the Wall of Greed north of the Biggus Discus arenas (unlocks the Fever PowerUp).'),
                    ('Relic (Secret)', 'Chaos Jet', 'Defeat the Bat Dragon in Biggus Discus (enables the level-80 morph for Real Trio).'),
                    ('Weapon', 'Mart-Hello', 'Find Mart-Hello in Biggus Discus and level it to Level 7.'),
                    ('Evolution', 'Hammer-Dah', 'Evolve Mart-Hello with Parm Aegis.'),
                    ('Weapon', 'Garneton', 'Defeat 1,999 self-destructing enemies.'),
                    ('Evolution', 'Carnagon Heart', 'Evolve Garneton with Spinach.'),
                    ('Passive', 'Amimic', 'Defeat a special boss in Biggus Discus to find an Amimic Gift.'),
                    ('Character', 'Amberborne', 'Survive 20 minutes in Biggus Discus (500 Gold).'),
                    ('Character', 'Cannone Ladonna', 'Evolve Garneton with Spinach into Carnagon Heart (5,000 Gold).'),
                    ('Character (Secret)', 'Real Trio', 'Beat Sir Tristevere, Chest\'Ello, and Cicova at the Biggus Discus games.'),
                    ('Character (Secret)', 'Baron Husker', 'Solve "Feed corn to the crows" in The Coop with Ebony Wings.'),
                    ('Darkana', 'XIV - Jaws of a Golden Sky', 'Stay invulnerable for 30 seconds as Amberborne.'),
                    ('Darkana', 'VII - Colorful Wall', 'Deal 1,000,000 total damage with Cannone Ladonna\'s explosions.'),
                    ('Darkana', 'XV - Everything to Lose', 'Collect 1,000,000 total gold in the Haunted Treasury in Inverse Moongolow (Moongoright).'),
                ]
            )
        ),
        (
            'stage',
            'Unlocking Biggus Discus, relics, and QoL changes',
            '<ol>'
            '<li><strong>Farm 40 Gilded Clovers.</strong> Break torches and light sources across stages with high Luck to speed up Gilded Clover drops until the Biggus Discus stage unlocks.</li>'
            '<li><strong>Buy Stage Map and MP Shout immediately.</strong> Both relics are sold right at the beginning of Biggus Discus. MP Shout enables the announcer voice on subsequent runs.</li>'
            '<li><strong>Head north for Antipyretic.</strong> Push north through the corridors past the Battle Arenas to find the Wall of Greed. Dealing heavy damage to the wall awards the Antipyretic relic, unlocking the Fever PowerUp (extends Gold Fever and Gold Finger duration by up to 25%).</li>'
            '<li><strong>Use the new level-up Grimoire button.</strong> Update 1.17.127 adds an <em>Open Grimoire</em> button directly below your level-up choices and a <em>Reduce Huge Projectiles</em> setting in options.</li>'
            '</ol>'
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
            '<li><strong>Mart-Hello → Hammer-Dah:</strong> Pick up Mart-Hello on the Biggus Discus stage and raise it to Level 7 to unlock it for normal runs. Combine it with <strong>Parm Aegis</strong> to evolve into Hammer-Dah, which boosts Luck-based bounce, volley, and crit triggers—especially during invulnerability windows.</li>'
            '<li><strong>Garneton → Carnagon Heart:</strong> Unlock Garneton by defeating 1,999 self-destructing enemies (such as red exploder waves in Inlaid Library or Biggus Discus danger zones). Combine Garneton with <strong>Spinach</strong> to evolve into Carnagon Heart and unlock Cannone Ladonna.</li>'
            '<li><strong>Amimic (Gift passive):</strong> Defeat one of the special bosses inside Biggus Discus to obtain an Amimic. Each Amimic acts as a Gift providing distinct bonus effects during the run.</li>'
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
            'All 4 new characters and Biggus Discus secrets',
            '<p>Two characters unlock through the normal Unlocks menu, while two more are hidden in Secrets alongside the Chaos Jet relic:</p>'
            '<ul>'
            '<li><strong>Amberborne:</strong> Survive 20 minutes in Biggus Discus, then buy her for 500 Gold. She is always bouncy, turns enemies bouncy on contact, and has a Luck-based chance to retrigger her latest invulnerability window (damage i-frames, Floor Chicken, or Gold Finger).</li>'
            '<li><strong>Cannone Ladonna:</strong> Evolve Garneton with Spinach into Carnagon Heart, then purchase her for 5,000 Gold.</li>'
            '<li><strong>Real Trio (Secret):</strong> Complete the Biggus Discus games—beat Sir Tristevere and Chest\'Ello in the arenas and win the race against Cicova the cat to open their coffin.</li>'
            '<li><strong>Baron Husker (Secret):</strong> Solve the "Feed corn to the crows" secret in The Coop using Ebony Wings with Magnet disabled. Follow our <a href="/vampire-survivors/baron-husker/">step-by-step Baron Husker route</a>.</li>'
            '<li><strong>Chaos Jet relic (Secret):</strong> Locate and defeat the Bat Dragon boss inside Biggus Discus. Holding Chaos Jet enables Real Trio\'s level-80 transformation on later runs.</li>'
            '</ul>'
            + fig(
                '/assets/vampire-survivors/frames/biggus-discus-bat-dragon.webp',
                'Player fighting the large dark Bat Dragon boss inside the crimson zone of Biggus Discus',
                caption='Defeating the Bat Dragon in Biggus Discus completes the secret for the Chaos Jet relic.'
            )
        ),
        (
            'darkanas',
            'How to unlock the 3 new Darkanas',
            '<p>After finishing Amberborne and Cannone Ladonna, clear the three new Darkana milestones:</p>'
            + table(
                ['Darkana', 'Unlock condition', 'Key effect'],
                [
                    ('XIV - Jaws of a Golden Sky', 'Stay invulnerable for 30 seconds as Amberborne.', 'Touching enemies while invulnerable or killing them with light-themed weapons can turn them into gold coins; Might scales with Fever.'),
                    ('VII - Colorful Wall', 'Deal 1,000,000 total damage with Cannone Ladonna\'s explosions.', 'Unlocked in a single high-scaling Cannone Ladonna run or across multiple runs.'),
                    ('XV - Everything to Lose', 'Collect 1,000,000 total gold in the Haunted Treasury in Inverse Moongolow (Moongoright).', 'Enable Inverse mode on Moongolow to reach the Haunted Treasury and raid it for 1,000,000 coins.'),
                ]
            )
            + '<p>Need to unlock earlier stages, relics, or Secrets first? Return to the <a href="/vampire-survivors/unlocks/">Unlocks progression roadmap</a> or our <a href="/vampire-survivors/secret-characters/">secret characters guide</a>.</p>'
        ),
    ]
    faqs = [
        (
            'How do I unlock the Biggus Discus stage in Vampire Survivors?',
            'Collect 40 Gilded Clovers across your runs by breaking torches and light sources. Biggus Discus is part of the free Update 1.17.127 patch and does not require paid DLC.'
        ),
        (
            'What evolves Mart-Hello and Garneton in Update 1.17?',
            'Mart-Hello evolves into Hammer-Dah with Parm Aegis, and Garneton evolves into Carnagon Heart with Spinach. Evolving Garneton also unlocks Cannone Ladonna.'
        ),
        (
            'How do I unlock the Chaos Jet relic in Biggus Discus?',
            'Defeat the Bat Dragon boss inside the Biggus Discus stage to complete its Secrets entry and obtain Chaos Jet.'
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
        ),
    )


def pages(shell, ext, table):
    return [
        baron_husker_page(table),
        biggus_discus_page(table, ext),
    ]
