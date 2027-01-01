"""Vampire Survivors 2026-12-30 high-intent single-entity guides (Sammy & Queen Sigma) + shared quick-action bar."""
from html import escape
from pathlib import Path
from game_sections import navigation

ROOT = Path(__file__).resolve().parents[1]
AD = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){'
    'return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def quick_bar(title, links):
    """Render a compact 4-6 slot first-screen next-step action bar with ?param= deep links."""
    items = ''.join(
        f'<a class="vs-quick-link" href="{escape(href, quote=True)}">'
        f'<strong>{escape(label)}</strong><span>{escape(sub)}</span></a>'
        for href, label, sub in links
    )
    return (
        f'<nav class="vs-quick-bar" aria-label="{escape(title, quote=True)}">'
        f'<p class="vs-quick-bar-title">{escape(title)}</p>{items}</nav>'
    )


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


def entity_shell(route, fmt, eyebrow, title, desc, h1, answer, lead_block, parts, faq_items, og_img, with_tools=False, updated_label='30 December 2026'):
    nav = navigation(route)
    toc_links = ''.join(f'<a href="#{i}">{escape(h)}</a>' for i, h, _ in parts)
    if faq_items:
        toc_links += '<a href="#faq">Quick answers</a>'
    body = ''.join(f'<section id="{i}"><h2>{escape(h)}</h2>{content}</section>' for i, h, content in parts)
    faq_html = faq_block(faq_items) if faq_items else ''
    tools = '<script defer src="/assets/vampire-survivors/otc-tools.js"></script>' if with_tools else ''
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
        f'<body data-v320="1" class="guide-layout vs-theme vs-guide" data-format="{fmt}">'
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
        f'<p class="byline">Megabonk.org · Updated {escape(updated_label)} · Patch 1.17.127</p>'
        f'</header>'
        f'{lead_block}'
        f'<div class="article-layout">'
        f'<nav class="toc" aria-label="On this page"><strong>On this page</strong>{toc_links}</nav>'
        f'<article class="prose">{body}{faq_html}</article>'
        f'</div></main>'
        f'<footer class="footer"></footer>'
        f'</body></html>'
    )


def sammy_page(table):
    route = '/vampire-survivors/sammy/'
    answer = (
        '<p><strong>Unlock Sammy in the Tides of the Foscari DLC by defeating 6,000 Sammy the Caterpillar enemies inside the hidden northeast grove of Lake Foscari, then buy him for 50,000 Gold (base cost) — or cast <code class="spell-code">happybirthday</code> in Secrets.</strong> '
        'Because Sammy starts with evolved <strong>Vicious Hunger</strong> and gains XP from every Gold Coin and Coin Bag, a 1-weapon <strong>Limit Break + Disco of Gold + Wicked Season</strong> setup turns Sammy into the fastest zero-egg and endgame Gold farmer in Vampire Survivors.</p>'
    )
    cards = (
        '<div class="vs-entity-grid">'
        '<div class="vs-entity-card"><span>DLC &amp; Unlock</span><strong>6,000 Sammies (Lake Foscari)</strong><small>Tides of the Foscari DLC · Achievement: Happy Birthday</small></div>'
        '<div class="vs-entity-card"><span>Spell Shortcut</span><strong>happybirthday</strong><small>50,000 Gold base cost (scales with owned characters)</small></div>'
        '<div class="vs-entity-card"><span>Starting Weapon</span><strong>Vicious Hunger</strong><small>Evolved Gatti Amari · Converts foes &amp; pickups to Gold</small></div>'
        '<div class="vs-entity-card"><span>Core Passive &amp; Stats</span><strong>Gold Grants XP</strong><small>100 HP · +2.0 Recovery · -60% initial Might (recovers)</small></div>'
        '</div>'
    )
    qbar = quick_bar(
        'Direct tool jumps for Sammy',
        [
            ('/vampire-survivors/codes/?pack=Tides+of+the+Foscari&q=Sammy#all-spells', 'Copy happybirthday Spell →', 'Pre-filtered Tides of the Foscari code'),
            ('/vampire-survivors/arcanas/?q=Disco+of+Gold#all-cards', 'XV — Disco of Gold →', 'Filter Gold Fever & healing Arcana'),
            ('/vampire-survivors/arcanas/?q=Wicked+Season#all-cards', 'XIII — Wicked Season →', 'Filter Greed/Growth scaling card'),
            ('/vampire-survivors/powerups/?q=Fever#all-powerups', 'Greed & 1.17 Fever →', 'Check Gold Fever PowerUp ranks'),
            ('/vampire-survivors/stages/?q=Foscari#all-stages', 'Lake Foscari & Moongolow →', 'Stage modifiers & Hyper rules'),
        ],
    )
    hero = fig(
        '/assets/vampire-survivors/frames/sammy-lake-foscari-room.webp',
        'Player farming dense waves of Sammy the Caterpillar inside the hidden northeast grove of Lake Foscari',
        eager=True,
    )

    parts = [
        (
            'location',
            'Exact Lake Foscari hidden room location (6,000 kills fast)',
            cards
            + hero
            + '<p>Normal spawns of Sammy the Caterpillar across Lake Foscari are too sparse to finish 6,000 kills quickly. Use the secret walled clearing in the northeast forest instead—every enemy inside that pocket is a Sammy:</p>'
            '<ol>'
            '<li><strong>Own Tides of the Foscari and enter Lake Foscari.</strong> Bring a wide area-clearing character (such as Queen Sigma, Sigma\'s Victory Sword, or a strong Garlic/King Bible starter) and turn <strong>Hyper Mode</strong> on so you cross the map faster. Keep <strong>Hurry Mode off</strong> so you get the full 30 minutes of spawns.</li>'
            '<li><strong>Grab the Lake Foscari Map if needed, then head east and north.</strong> Walk right from the starting village across the bridge into the forest maze, keeping east until you reach the upper-right wooded edge past the clover/pickup zone.</li>'
            '<li><strong>Slip through the hidden northern tree gap.</strong> Look for the narrow dark passable gap along the top edge of the enclosed tree ring on the northeast side (just north of the hedge wall). Walk straight through the foliage into the hidden pocket.</li>'
            '<li><strong>Stay inside the pocket to stack Sammy kills (progress carries across runs).</strong> Inside this grove, Sammy caterpillars spawn continuously and drop healing pie pickups. Your 6,000-kill total is cumulative across runs, so even partial runs count.</li>'
            '<li><strong>Finish or quit the run to register the achievement, then buy Sammy.</strong> The <em>Happy Birthday</em> unlock registers when you exit back to the menu after reaching 6,000 total kills; purchase Sammy in Character Selection for 50,000 Gold base cost.</li>'
            '</ol>'
            + fig(
                '/assets/vampire-survivors/frames/sammy-lake-foscari-path.webp',
                'Lake Foscari run level-up and stats sidebar showing Clover, Gold Ring, and dense forest spawns',
            )
            + '<p>Check our <a href="/vampire-survivors/stages/?q=Lake+Foscari#all-stages">Lake Foscari stage card</a> for the Lake Foscari Map relic and Seal of the Lake unlock, or jump straight to <a href="/vampire-survivors/codes/?pack=Tides+of+the+Foscari&q=Sammy#all-spells">the Cast Spell code <code>happybirthday</code></a> if you want to skip the 6,000-kill grind.</p>'
        ),
        (
            'stats',
            'Sammy stats, Vicious Hunger & Gold-to-XP feedback loop',
            '<p>Sammy\'s starting numbers look fragile on paper because of the temporary -60% Might penalty, yet his passive turns every coin into XP and every level into stronger Vicious Hunger bursts:</p>'
            + table(
                ['Property', 'Verified Value', 'Gameplay Impact'],
                [
                    ('DLC / Release', 'Tides of the Foscari (Patch 1.4.0)', 'Requires the Tides of the Foscari DLC installed on your storefront.'),
                    ('Purchase Cost', '50,000 Gold base', 'Scales upward with each character you have already purchased.'),
                    ('Starting Weapon', 'Vicious Hunger (evolved Gatti Amari)', 'Turns enemies, gems, and light drops into Gold coins right from 00:00.'),
                    ('Max Health & Recovery', '100 HP · +2.00 Recovery', 'Early sustain until Disco of Gold heals you on every coin pickup.'),
                    ('Starting Might', '-60% initial Might', 'Temporary early penalty; disappears fast once Limit Break and levels kick in.'),
                    ('Unique Passive', 'Gains XP from Gold Coins & Coin Bags', 'Creates a self-sustaining Gold → XP → Limit Break → More Gold loop.'),
                ],
            )
        ),
        (
            'gold-farm',
            'Best Sammy Gold Farm build (0 Eggs to high Eggs in Patch 1.17)',
            '<p>To maximize Gold per minute without crashing your frame rate, lock Sammy to <strong>1 weapon slot</strong> and change only two toggles as your Golden Egg count rises:</p>'
            + table(
                ['Setup Slot', '0–5,000 Golden Eggs (Starter Farm)', 'High Golden Eggs (Lag-Free Farm)'],
                [
                    ('Stage & Modifiers', 'Moongolow or The Bone Zone · Hyper + Inverse + Limit Break ON (Hurry OFF)', 'Moongolow (fastest Eggman access) · Hyper + Inverse + Endless · Limit Break OFF'),
                    ('Max Weapons', '1 weapon only (Vicious Hunger)', '1 weapon only (Vicious Hunger) to minimize particle lag'),
                    ('Opening Arcana (00:00)', 'XV — Disco of Gold (Gold Fever + coin healing)', 'XIII — Wicked Season (doubles Greed/Growth/Curse every cycle)'),
                    ('2nd Arcana (Inverse Merchant)', 'XIII — Wicked Season (buy immediately for 20,000 Gold)', 'XV — Disco of Gold or XIV — Jaws of a Golden Sky (1.17 Darkana)'),
                    ('Core Passives', 'Stone Mask, Crown, Attractorb, Torrona\'s Box, Skull O\'Maniac, Clover/Empty Tome', 'Banish or Seal unneeded items; focus pure Greed/Growth scaling'),
                    ('Patch 1.17 PowerUp Boost', 'Max Greed + Max Fever (+25% Gold Fever duration via Antipyretic relic)', 'Max Greed + Max Fever; turn off Charm/Curse only if FPS drops'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/frames/sammy-gold-farm-run.webp',
                'Dense endgame Gold coin waves and high-speed beam bursts filling the screen during a late-game farming run',
            )
            + '<p><strong>Why Moongolow beats The Bone Zone once you reach 5,000+ Eggs:</strong> Moongolow starts with all 16 base passives on the floor, lets you buy a second Arcana immediately from the Inverse Merchant, and spawns the bulk <strong>Eggman vendor</strong> directly north of spawn once you own 5,000 Golden Eggs and 1,000,000 Gold (plus the south Healer to remove excess Move Speed eggs).</p>'
            '<p>Need the Patch 1.17 <strong>Fever</strong> PowerUp (+25% Gold Fever duration) or <strong>Darkana XIV — Jaws of a Golden Sky</strong>? Open our filtered <a href="/vampire-survivors/powerups/?q=Fever#all-powerups">PowerUps table</a>, <a href="/vampire-survivors/arcanas/?patch=1.17#all-cards">Update 1.17 Darkanas list</a>, or <a href="/vampire-survivors/biggus-discus/">Biggus Discus 1.17 guide</a>.</p>'
        ),
        (
            'alternatives',
            'Gold farming without Sammy or DLC (Big Trouser & Queen Sigma)',
            '<p>If you do not own the <em>Tides of the Foscari</em> DLC yet, two base-game characters cover both early and endgame Gold farming:</p>'
            + table(
                ['No-DLC Character', 'Unlock Condition', 'Best Gold Farm Plan'],
                [
                    ('Queen Sigma', 'Complete Collection 1.0 (or cast allatonce)', 'Zero eggs required; huge base stats + 5 Arcana picks make her the strongest early Bone Zone / Moongolow farmer. See our <a href="/vampire-survivors/queen-sigma/">Queen Sigma build guide</a>.'),
                    ('Big Trouser', 'Collect all 16 base passive items in Moongolow and max them', 'Gains +1% Greed per level with no cap and starts with Candybox (pick Greatest Jubilee or Vicious Hunger via Gatti Amari). Best base-game infinite Egg scaler.'),
                ],
            )
            + '<p>Compare every expansion before buying in our <a href="/vampire-survivors/dlc/">Vampire Survivors DLC guide</a>.</p>'
        ),
    ]

    faqs = [
        (
            'Where is the secret Sammy room in Vampire Survivors?',
            'It is inside the Lake Foscari stage (Tides of the Foscari DLC), not Abyss Foscari. Walk east past the village into the forest maze, then head northeast to slip through the hidden tree gap at the top of the enclosed wooded pocket where only Sammy caterpillars spawn.'
        ),
        (
            'What is the spell code to unlock Sammy?',
            'Enter happybirthday in the Secrets menu (Cast Spell) while you own the Tides of the Foscari DLC. You still buy Sammy from Character Selection for 50,000 Gold base cost.'
        ),
        (
            'Why does Sammy lag during high-egg Gold farms, and how do I fix it?',
            'Vicious Hunger spawns massive coin and level-up queues when Limit Break is enabled at high Egg counts. Lock Max Weapons to 1, disable Limit Break once your base Gold income explodes, and Seal unnecessary passives so level-ups finish cleanly.'
        ),
        (
            'Which Arcanas work best on Sammy in Patch 1.17?',
            'Pair XV — Disco of Gold (for constant Gold Fever and coin healing) with XIII — Wicked Season (for scaling Greed and Growth). In Patch 1.17, add the Fever PowerUp from Biggus Discus and Darkana XIV — Jaws of a Golden Sky for extra coin conversion.'
        ),
    ]

    return (
        route,
        entity_shell(
            route=route,
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · CHARACTER & GOLD FARM GUIDE',
            title='Vampire Survivors Sammy: Unlock Location & Gold Farm Guide',
            desc='Unlock Sammy in Lake Foscari (6,000 kills hidden room or happybirthday code) and run the best 1-weapon Vicious Hunger Gold Farm build in Patch 1.17.',
            h1='Vampire Survivors Sammy: Unlock Location, Code & Gold Farm Build',
            answer=answer,
            lead_block=qbar,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/sammy-lake-foscari-room.webp',
        ),
    )


def queen_sigma_page(table):
    route = '/vampire-survivors/queen-sigma/'
    answer = (
        '<p><strong>Unlock Queen Sigma for 0 Gold by completing the base-game Collection 1.0 (five endgame items are exempt), or cast <code class="spell-code">allatonce</code> in Secrets.</strong> '
        'She starts with <strong>Victory Sword</strong> (max Level 12), receives <strong>5 free pick-any Arcana drafts at Levels 1, 2, 3, 77, and 108</strong>, evolves Victory Sword + max <strong>Torrona\'s Box (Lv9)</strong> into the slot-free Gift <strong>Sole Solution</strong>, and permanently ignores Golden Eggs.</p>'
    )
    cards = (
        '<div class="vs-entity-grid">'
        '<div class="vs-entity-card"><span>Unlock &amp; Cost</span><strong>Collection 1.0 · Free (0 Gold)</strong><small>Spell: allatonce · 5 endgame items excluded</small></div>'
        '<div class="vs-entity-card"><span>Signature Weapon</span><strong>Victory Sword (Lv 12)</strong><small>Unlocks for all characters at 100,000 kills in 1 run</small></div>'
        '<div class="vs-entity-card"><span>Gift Evolution</span><strong>+ Torrona\'s Box (Lv 9)</strong><small>Grants Sole Solution without replacing Victory Sword</small></div>'
        '<div class="vs-entity-card"><span>Arcanas &amp; Eggs</span><strong>5 Free Picks · No Eggs</strong><small>Pick any unlocked card at Lv 1, 2, 3, 77, 108 · Kicks Eggs away</small></div>'
        '</div>'
    )
    qbar = quick_bar(
        'Direct tool jumps for Queen Sigma',
        [
            ('/vampire-survivors/codes/?q=allatonce#all-spells', 'Copy allatonce Spell →', 'Pre-filtered Queen Sigma spell code'),
            ('/vampire-survivors/evolutions/?q=Victory+Sword#chart', 'Victory Sword → Sole Solution →', 'Pre-filtered Gift evolution row'),
            ('/vampire-survivors/arcanas/?deck=Arcana#all-cards', 'Plan 5 Arcana Picks →', 'Filter all 22 Arcanas & 15 Darkanas'),
            ('/vampire-survivors/collection-1-0/', 'Collection 1.0 Checklist →', 'Fix missing entries & Gemini slots'),
            ('/vampire-survivors/sammy/', 'Need Infinite Eggs? →', 'Switch to Sammy Gold Farm guide'),
        ],
    )
    hero = fig(
        '/assets/vampire-survivors/frames/queen-sigma-sole-solution.webp',
        'Queen Sigma at Level 293 (98,347 kills) unleashing wide Victory Sword slashes across a dense wave in Vampire Survivors',
        eager=True,
    )

    parts = [
        (
            'unlock',
            'How to unlock Queen Sigma (and why she stays locked)',
            cards
            + hero
            + '<p>Queen Sigma is a base-game character with a <strong>0 Gold</strong> purchase price once unlocked. You do <em>not</em> need any DLC items, and five base-game entries are officially exempt from her requirement: <strong>Super Candybox II Turbo, Victory Sword, Sole Solution, Flames of Misspell, and Ashes of Muspell</strong>.</p>'
            '<ol>'
            '<li><strong>Open Collection and filter By Version → Version 1.0.</strong> Every required base weapon, passive, evolution, union, relic, and Arcana up to 1.0 must be <em>acquired in a run</em>, not merely unlocked in the Unlocks menu.</li>'
            '<li><strong>Grab easily missed Gemini counterparts.</strong> Start a run with Arcana <strong>I — Gemini</strong> and pick up Peachone, Ebony Wings, Phiera Der Tuphello, Eight The Sparrow, and Gatti Amari so their twin weapons register in Collection.</li>'
            '<li><strong>Start and immediately quit one run if she stays locked.</strong> Once Collection 1.0 is complete, entering and exiting a stage forces the unlock check to register.</li>'
            '<li><strong>Shortcut option:</strong> Enter <code class="spell-code">allatonce</code> in Secrets (see our <a href="/vampire-survivors/codes/?q=allatonce#all-spells">filtered spell codes table</a>).</li>'
            '</ol>'
            '<p>Still staring at mystery question marks in Collection 1.0? Use our dedicated <a href="/vampire-survivors/collection-1-0/#checklist">Collection 1.0 missing-entry troubleshooter</a>.</p>'
        ),
        (
            'stats',
            'Queen Sigma full base stats & Golden Egg rule',
            '<p>Queen Sigma cannot collect Golden Eggs—she physically kicks dropped eggs away—because her starting stats and uncapped +1% Might / +1% Growth per level already match a heavily egged character:</p>'
            + table(
                ['Stat Category', 'Starting Value', 'Notes'],
                [
                    ('Survivability', '333 Max HP · 3.00 Recovery · +3 Armor · +1 Revival', 'Survives early Curse spikes effortlessly without defensive passives.'),
                    ('Offense & Mobility', '+50% Might · +50% Move Speed · +50% Duration · -25% Cooldown · +1 Amount', 'Victory Sword scales with Might, Cooldown, Area, and Amount (ignores Speed & Duration).'),
                    ('Utility & Economy', '+100% Magnet · +50% Luck · +10% Curse · +108 Reroll / Skip / Banish', '108 Rerolls, Skips, and Banishes let you force any exact build on run one.'),
                    ('Per-Level Scaling', '+1% Might & +1% Growth every level (uncapped)', 'Pairs naturally with Wicked Season and Limit Break for exponential damage.'),
                    ('Golden Eggs', 'Completely immune (0 Eggs)', 'Egg bonuses never apply; use <a href="/vampire-survivors/sammy/">Sammy</a> or Big Trouser if you want Egg-stacking runs.'),
                ],
            )
            + fig(
                '/assets/vampire-survivors/frames/arcanas-darkasso-select.webp',
                'Vampire Survivors Arcana and Darkana card selection menu showing free card drafting interface used by Queen Sigma',
            )
        ),
        (
            'victory-sword',
            'Victory Sword (100k kills unlock) & Sole Solution Gift evolution',
            '<p>Victory Sword starts exclusively on Queen Sigma. To unlock Victory Sword for <strong>all other characters</strong> (and earn the Victory Sword achievement/trophy), defeat <strong>100,000 enemies in a single run</strong> while playing as Queen Sigma.</p>'
            + table(
                ['Component', 'Required Level', 'Key Rule'],
                [
                    ('Victory Sword', 'Level 12 (Max)', 'Unlike normal Lv8 weapons, Victory Sword levels to 12 (crits & combo finisher unlock at Lv8).'),
                    ('Torrona\'s Box', 'Level 9 (Max)', 'Level 9 adds +100% Curse—wait until Victory Sword is strong before taking the final rank, or embrace Curse for faster 100k kills.'),
                    ('Sole Solution (Gift)', 'Evolution Chest after 12 + 9', 'Does NOT replace Victory Sword and uses zero weapon or passive slots. Triggers a 10-second invincible galaxy phase every 20 seconds.'),
                ],
            )
            + '<p><strong>High-density 100,000-kill route for Victory Sword:</strong> Pick <strong>Inlaid Library</strong> or <strong>The Bone Zone</strong> with <strong>Hyper + Inverse ON</strong> and <strong>Hurry Mode OFF</strong> (Hurry cuts total spawns in half). Limit Max Weapons to <strong>1–2</strong> with <strong>Limit Break ON</strong>, take <strong>Wicked Season (XIII)</strong> + <strong>Silent Old Sanctuary (XX)</strong> + <strong>Divine Bloodline (IX)</strong> or <strong>Slash (XVI)</strong>, and stack Curse via Torrona\'s Box and Skull O\'Maniac to push spawn rates steadily toward 100,000 kills in a single run.</p>'
            '<p><strong>Watch the Sole Solution pickup pause:</strong> While the 10-second galaxy phase is active, you are completely invincible—even against tough bosses—but you cannot collect floor chests, relics, or pickups until the animation ends. If you want to collect stage pickups quickly, hold Torrona\'s Box at Level 8 (or Banish Level 9) until you finish looting.</p>'
            + fig(
                '/assets/vampire-survivors/frames/queen-sigma-100k-build.webp',
                'Queen Sigma clearing massive enemy waves with Victory Sword and Torrona\'s Box during a 100,000-kill run',
            )
        ),
        (
            'arcanas-build',
            'Best 5 Arcana order (Levels 1, 2, 3, 77 & 108)',
            '<p>Queen Sigma drafts any unlocked Arcana or Darkana at <strong>Levels 1, 2, 3, 77, and 108</strong>—without random 4-card chest RNG. Use this 5-pick order for effortless 100k clears, Red Death kills, or early Gold farming:</p>'
            + table(
                ['Milestone Level', 'Recommended Card', 'Why Pick It Here', 'Filter Card'],
                [
                    ('Level 1', 'XIII — Wicked Season', 'Doubles Growth, Luck, Greed, and Curse on a cycle and adds +1% to all four every 2 levels.', '<a href="/vampire-survivors/arcanas/?q=Wicked+Season#all-cards">Open in Arcanas →</a>'),
                    ('Level 2', 'XX — Silent Old Sanctuary', 'If running 1–2 weapons: +20% Might and -8% Cooldown per empty weapon slot + 3 extra Rerolls.', '<a href="/vampire-survivors/arcanas/?q=Silent+Old+Sanctuary#all-cards">Open in Arcanas →</a>'),
                    ('Level 3', 'XVI — Slash (or VI — Moonlight Bolero)', 'Slash enables critical hits and doubles crit damage for Victory Sword; Moonlight Bolero spawns bonus boss chests.', '<a href="/vampire-survivors/arcanas/?q=Slash#all-cards">Open in Arcanas →</a>'),
                    ('Level 77', 'XV — Disco of Gold', 'Turns coin bags into Gold Fever and heals HP on every coin collected.', '<a href="/vampire-survivors/arcanas/?q=Disco+of+Gold#all-cards">Open in Arcanas →</a>'),
                    ('Level 108', 'IX — Divine Bloodline (or VIII — Mad Groove)', 'Divine Bloodline scales retaliation/HP on Victory Sword; Mad Groove vacuums every stage item and chest to you.', '<a href="/vampire-survivors/arcanas/?q=Divine+Bloodline#all-cards">Open in Arcanas →</a>'),
                ],
            )
            + '<p>Check all 22 Arcanas and 15 Darkanas (including Update 1.17 cards) in our <a href="/vampire-survivors/arcanas/">searchable Arcanas &amp; Darkanas database</a>, or test how Victory Sword fits alongside other base evolutions in the <a href="/vampire-survivors/evolutions/">filterable evolutions chart</a>.</p>'
        ),
    ]

    faqs = [
        (
            'Why did Queen Sigma not unlock after I finished Collection 1.0?',
            'Check two things: first, filter Collection by Version 1.0 and look for missing Gemini counterpart weapons (Peachone, Ebony Wings, Phiera, Eight The Sparrow, Gatti Amari) or unlocked items you never picked up during a run; second, start any run and quit to the menu to trigger the unlock check.'
        ),
        (
            'What level do Victory Sword and Torrona\'s Box need to evolve into Sole Solution?',
            'Victory Sword must reach Level 12 (not Level 8) and Torrona\'s Box must reach Level 9 (max level), followed by an evolution-capable treasure chest. Sole Solution is granted as a bonus Gift without replacing Victory Sword or taking an inventory slot.'
        ),
        (
            'Can Queen Sigma use Golden Eggs?',
            'No. Queen Sigma is permanently unaffected by Golden Eggs and physically kicks them away if you walk near them. Her high starting stats, 5 free Arcana picks, and uncapped +1% Might/Growth per level replace Egg scaling.'
        ),
        (
            'What is the easiest way to get 100,000 kills as Queen Sigma for Victory Sword?',
            'Play Inlaid Library or The Bone Zone with Hyper + Inverse ON, Hurry Mode OFF, Max Weapons set to 1 or 2, and Limit Break ON. Pick Wicked Season (XIII) + Silent Old Sanctuary (XX) + Slash (XVI) and max Torrona\'s Box for Curse spawns.'
        ),
    ]

    return (
        route,
        entity_shell(
            route=route,
            fmt='location',
            eyebrow='VAMPIRE SURVIVORS · CHARACTER & EVOLUTION GUIDE',
            title='Vampire Survivors Queen Sigma: Unlock, Victory Sword & Build',
            desc='Unlock Queen Sigma (Collection 1.0 or allatonce code), evolve Victory Sword Lv12 + Torrona\'s Box Lv9 into Sole Solution, and plan her 5 Arcana picks.',
            h1='Vampire Survivors Queen Sigma: Unlock, Victory Sword & 5-Arcana Build',
            answer=answer,
            lead_block=qbar,
            parts=parts,
            faq_items=faqs,
            og_img='/assets/vampire-survivors/frames/queen-sigma-sole-solution.webp',
        ),
    )


def pages(shell, ext, table):
    return [
        sammy_page(table),
        queen_sigma_page(table),
    ]
