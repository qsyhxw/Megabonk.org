"""Warhammer Survivors buquan batch (2026-12-24, GSC stealth query pack).

Creates 2 localized high-impression / 0-click guides (plus DE Secrets built in warhammer_secrets_codes.py):
- /warhammer-survivors/ru/extremis-bosses/      (Russian Extremis bosses guide, reciprocal hreflang <-> /bosses/)
- /warhammer-survivors/de/legende-von-catachan/ (German Legend of Catachan unlock, reciprocal hreflang <-> /legend-of-catachan/)

Updates 6 existing English guides in place (strictly preserving existing TDK/H1/canonical, SOP 00 §5A,
with explicit match assertions per SOP 00 §0.2 #10):
- /warhammer-survivors/items/               (Amberbone / Amber Bone relic & morph + Quicksilver Draught + Standard of Emperor Ascendant)
- /warhammer-survivors/maps/                (Quicksilver Draught not showing up fix + Amberbone landmark + fix bare TOC link)
- /warhammer-survivors/enhancements/        (Bait enhancement row + #bait-corruption toggle & cross-universe unlock fix)
- /warhammer-survivors/co-op/               (Refresh Nov 11 v2.1 -> Dec 24 v3.0.2, couch co-op, 2027 roadmap outlook & 4 visible FAQs)
- /warhammer-survivors/bosses/              (Add natural Russian version link)
- /warhammer-survivors/legend-of-catachan/  (Add natural German version link)
"""
from html import escape
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
A = '/assets/warhammer-survivors/'
UPDATED = '24 December 2026'
VERSION = 'Hotfix v3.0.2 (Steam)'
STEAM_URL = 'https://store.steampowered.com/app/3669620/Warhammer_Survivors/'
FAQ_URL = 'https://aurochdigital.com/warhammer-survivors-faq'

EXTRA_CSS = (
    '<style>'
    '.wh-callout{background:var(--plate,#17191c);border-left:3px solid var(--brass,#c99a45);padding:14px 16px;margin:16px 0}'
    '.wh-callout strong{color:var(--parch,#f2e8d5)}'
    '.wh-tag{display:inline-block;font-size:11px;letter-spacing:.08em;padding:2px 6px;border:1px solid;margin-left:6px;vertical-align:middle}'
    '.wh-40k{color:#e07a6a;border-color:#7b2b22}.wh-aos{color:#8ec5e0;border-color:#2c5a70}'
    '.wh-faq-list details{border:1px solid var(--edge,#2c2e33);background:var(--plate,#17191c);padding:12px 16px;margin:10px 0}'
    '.wh-faq-list summary{cursor:pointer;font-weight:700;color:var(--parch,#f2e8d5)}'
    '.wh-faq-list p{margin:10px 0 0}'
    '</style>'
)


def must_replace(html: str, old: str, new: str, label: str) -> str:
    if old not in html:
        raise RuntimeError(f'warhammer_buquan_20261224: target not found for {label}')
    return html.replace(old, new, 1)


def must_sub(pattern: str, repl: str, html: str, label: str, flags: int = 0) -> str:
    out, n = re.subn(pattern, repl, html, count=1, flags=flags)
    if n < 1:
        raise RuntimeError(f'warhammer_buquan_20261224: regex not matched for {label}')
    return out


# ---------------------------------------------------------------------------
# Existing Page Updates (strictly preserving title, description, H1, canonical)
# ---------------------------------------------------------------------------
def update_items():
    path = ROOT / 'warhammer-survivors/items/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="amberbone-quicksilver"' in html:
        return

    old_ab_row = (
        '<tr id="amberbone"><td><strong>Amberbone</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>Age of Sigmar stage relic/passive boost</td>'
        '<td>Found on Gnarlwood (AoS) / AoS milestone</td>'
        '<td>Fusil-Cannon → Long-Fusil (AoS)</td></tr>'
    )
    new_ab_row = (
        '<tr id="amberbone"><td><strong>Amberbone (Amber Bone)</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>Triggers Juntar Bernskyn → Major Docheval morph &amp; Long-Fusil evolution</td>'
        '<td>Pick up at the eastern <strong>?</strong> marker on <strong>Gnarlwood</strong> (requires \'Eavy Metal mode)</td>'
        '<td>Fusil-Cannon → Long-Fusil (AoS character morph)</td></tr>'
    )
    html = must_replace(html, old_ab_row, new_ab_row, 'items: amberbone passive row')

    extra_relics = (
        '<tr id="relic-amberbone"><td><strong>Amberbone (Amber Bone)</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>Gnarlwood (eastern ?)</td>'
        '<td>Age of Sigmar realmstone relic that morphs Juntar Bernskyn (carrying Fusil-Cannon) into Major Docheval and evolves Fusil-Cannon into Long-Fusil.</td></tr>'
        '<tr id="relic-quicksilver-draught"><td><strong>Quicksilver Draught</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>The Twin-Tailed City (through northern portal)</td>'
        '<td>Permanently unlocks <strong>Fast Attack Mode</strong> for Age of Sigmar (2× stage clock and faster veterancy). Grab Arcanoscope on Gnarlwood first if it is not showing up (<a href="/warhammer-survivors/maps/#quicksilver-draught">location fix →</a>).</td></tr>'
        '<tr id="relic-standard-emperor"><td><strong>Standard of the Emperor Ascendant</strong><span class="u-tag u40k">40K</span></td>'
        '<td>Defeat Mortarion on Perils of the Warp</td>'
        '<td>Unlocks <strong>Purity Mode</strong> for Warhammer 40,000 (prevents picking up extra ground weapons/passives once your 6+6 slots are full).</td></tr>'
    )
    html = must_replace(
        html,
        '<tr id="relic-warpstone-talisman">',
        extra_relics + '<tr id="relic-warpstone-talisman">',
        'items: extra relics insertion',
    )

    ab_section = (
        '<section id="amberbone-quicksilver"><h2>Amberbone (Amber Bone) &amp; Quicksilver Draught guide</h2>'
        '<h3>Where to find Amberbone (Amber Bone) &amp; how the Long-Fusil morph works</h3>'
        '<ol>'
        '<li><strong>Unlock Gnarlwood:</strong> Clear a stage’s 15:00 Majoris boss to unlock <strong>\'Eavy Metal</strong> mode, then activate \'Eavy Metal once to open the <strong>Gnarlwood</strong> Age of Sigmar stage.</li>'
        '<li><strong>Collect Amberbone to the east:</strong> Load into Gnarlwood (ideally after picking up the <strong>Arcanoscope</strong> on the same stage) and follow the eastern <strong>?</strong> marker from spawn to pick up the <strong>Amberbone</strong> relic.</li>'
        '<li><strong>Unlock Major Docheval &amp; Long-Fusil:</strong> Play as <strong>Juntar Bernskyn</strong> (Freeguild Fusilier, reach Level 10 to unlock Fusil-Cannon). With Amberbone active, keep leveling Juntar during a run to morph him into <strong>Major Docheval</strong> and evolve <strong>Fusil-Cannon</strong> into <strong>Long-Fusil</strong>—do not wait for a normal evolution chest, because this upgrade is driven by the Amberbone morph chain.</li>'
        '</ol>'
        '<p><strong>Secrets shortcut:</strong> In the Age of Sigmar <a href="/warhammer-survivors/secrets/">Secrets menu</a>, <code>beastmode</code> unlocks Amberbone and <code>greywaterfastness</code> unlocks Major Docheval (avoid codes on a trophy save until natural unlocks are finished).</p>'
        '<h3>Quicksilver Draught not showing up on The Twin-Tailed City</h3>'
        '<p>Quicksilver Draught unlocks <strong>Fast Attack Mode</strong> in Age of Sigmar, but sits behind a split-map portal rather than on your starting side. Grab the <strong>Arcanoscope</strong> on Gnarlwood first, then head to the very top edge of <strong>The Twin-Tailed City</strong> and step through the northern warp portal—see the <a href="/warhammer-survivors/maps/#quicksilver-draught">Quicksilver Draught location &amp; fix steps →</a>.</p>'
        '</section>'
    )
    html = must_replace(
        html,
        '<section id="rules">',
        ab_section + '<section id="rules">',
        'items: amberbone section insertion',
    )
    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#passives">All passive items</a><a href="#relics">Key relics</a><a href="#amberbone-quicksilver">Amberbone &amp; Quicksilver</a><a href="#rules">Unlock &amp; Bit Box rules</a><a href="#armoury-seal">Armoury &amp; Seal</a><a href="#pickups">Gravetide &amp; Corruption</a></nav>',
        html,
        'items: toc update',
        flags=re.S,
    )
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'items: byline date')
    write_html(path, html, encoding='utf8')


def update_maps():
    path = ROOT / 'warhammer-survivors/maps/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="quicksilver-draught"' in html:
        return

    # Fix broken bare TOC text "Map locations" + add Quicksilver Draught anchor
    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#k40">40K stages</a><a href="#aos">AoS stages</a><a href="#tips">Unlock tips</a><a href="#eavy-metal">\'Eavy Metal</a><a href="#landmarks">Map locations</a><a href="#quicksilver-draught">Quicksilver Draught</a><a href="#imperial-shipyard">Imperial Shipyard</a></nav>',
        html,
        'maps: toc fix & update',
        flags=re.S,
    )

    # Add Amberbone landmark in #landmarks
    old_landmark = '<li><strong>All relics &amp; hidden passives:</strong> See exact effects for Auspex, Arcanoscope and all six Astropathic Relays on the <a href="/warhammer-survivors/items/#relics">items &amp; relics guide</a>.</li>'
    new_landmark = (
        '<li><strong>Amberbone / Amber Bone (Gnarlwood, AoS):</strong> Open Gnarlwood via \'Eavy Metal mode and travel <strong>east from spawn</strong> toward the <strong>?</strong> marker to collect Amberbone (needed for the Juntar Bernskyn → Major Docheval morph and Fusil-Cannon → Long-Fusil evolution; <a href="/warhammer-survivors/items/#amberbone-quicksilver">full Amberbone guide</a>).</li>'
        + old_landmark
    )
    html = must_replace(html, old_landmark, new_landmark, 'maps: amberbone landmark')

    # Add dedicated #quicksilver-draught troubleshooting section
    qs_sec = (
        '<section id="quicksilver-draught"><h2>Quicksilver Draught not showing up: exact location &amp; fix</h2>'
        '<p>If the <strong>Quicksilver Draught</strong> relic appears missing on <strong>The Twin-Tailed City</strong> (Age of Sigmar), it is rarely a bug—two map rules hide it from normal pause-map scanning:</p>'
        '<ol>'
        '<li><strong>Collect the Arcanoscope first:</strong> Unlock and pick up the <strong>Arcanoscope</strong> relic on <strong>Gnarlwood</strong> before hunting relics on later Age of Sigmar maps; without it, hidden relic indicators fail to appear reliably.</li>'
        '<li><strong>Head to the top edge of The Twin-Tailed City and use the northern portal:</strong> Quicksilver Draught is not a standard floor pickup on the starting half of the map. Travel straight <strong>north to the top boundary</strong> of the stage, locate the <strong>portal / warp point</strong> built into the upper layout, and step through it to cross into the separated section where Quicksilver Draught waits.</li>'
        '<li><strong>Verify your unlock reward:</strong> Picking up Quicksilver Draught permanently unlocks <strong>Fast Attack Mode</strong> for Age of Sigmar (doubles mission speed and boosts veterancy). If you only want Fast Attack on a non-trophy save, the Age of Sigmar Secrets code is <code>lightninginabottle</code> (<a href="/warhammer-survivors/secrets/">all 137 codes</a>).</li>'
        '</ol>'
        '<p>Checking other Age of Sigmar relics like <strong>Amberbone</strong>, <strong>Warpstone Talisman</strong> or <strong>Oathstone</strong>? See our <a href="/warhammer-survivors/items/#relics">complete items &amp; relics table</a>.</p>'
        '</section>'
    )
    html = must_replace(
        html,
        '<section id="imperial-shipyard">',
        qs_sec + '<section id="imperial-shipyard">',
        'maps: quicksilver section insertion',
    )
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'maps: byline date')
    write_html(path, html, encoding='utf8')


def update_enhancements():
    path = ROOT / 'warhammer-survivors/enhancements/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="bait-corruption"' in html:
        return

    bait_rows = (
        '<tr id="bait"><td><span class="tier-badge t-a">A (Late farm)</span></td><td><strong>Bait</strong></td><td>6 (5 base + 1 bonus)</td><td>10,000 coins (base)</td><td>+20 enemy spawn quantity per rank (+100 base / +120 with Bonus Rank)</td><td>Unlocks after buying the <strong>Hunting Trap</strong> relic from the merchant (Balphamus Vaulk / Drekki Flynt). Multiplies enemy waves for gold farming and Level 60 pushes—refund it for Level 20 Majoris runs.</td></tr>'
        '<tr id="corruption"><td><span class="tier-badge t-a">A (Late farm)</span></td><td><strong>Corruption</strong></td><td>10 (9 base + 1 bonus)</td><td>Late tier</td><td>+5% enemy speed, HP, quantity &amp; spawn rate per rank</td><td>Stacks with Bait for coin and XP density once your evolutions easily clear the screen; turn off when pushing hard stages or low-level challenges.</td></tr>'
    )
    html = must_replace(
        html,
        '<td>Helps hit level 50–60 map unlock thresholds reliably before the 25-minute boss.</td></tr></tbody>',
        '<td>Helps hit level 50–60 map unlock thresholds reliably before the 25-minute boss.</td></tr>' + bait_rows + '</tbody>',
        'enhancements: bait & corruption table rows',
    )

    bait_sec = (
        '<section id="bait-corruption"><h2>Bait enhancement: unlock, stats &amp; when to turn it off</h2>'
        '<p><strong>Bait</strong> is an unlockable Enhancement that raises enemy spawn count by <strong>+20 per rank</strong> (5 regular ranks for +100 plus 1 cross-universe Bonus Rank, starting at <strong>10,000 coins</strong>). Unlike Corruption, Bait adds more enemies without directly boosting enemy movement speed or base health—making it safer early on while still speeding up XP and coin flow.</p>'
        '<ul>'
        '<li><strong>How to unlock Bait:</strong> Purchase the <strong>Hunting Trap</strong> relic from the in-run merchant (<strong>Balphamus Vaulk</strong> in Warhammer 40,000 or <strong>Drekki Flynt</strong> in Age of Sigmar). Alternative Secrets code (non-trophy saves): <code>ongoingreserves</code>.</li>'
        '<li><strong>When to turn Bait ON:</strong> Level 50–60 stage unlock pushes (such as Imperial Shipyard or Under-Empire), kill-count Objectives (100,000 Gloomspite Gitz for Banish) and AFK gold farming.</li>'
        '<li><strong>When to refund Bait OFF:</strong> Low-level challenges like <a href="/warhammer-survivors/majoris-boss/">defeating a Majoris boss at Level 20 or lower</a> (fewer spawns prevent accidental XP over-leveling) and first-time Extremis boss clears where tight dodging matters.</li>'
        '<li><strong>Bait not appearing across both universes?</strong> If you bought Hunting Trap in one universe and Bait or its Bonus Rank does not refresh in the other, start and immediately quit a quick run in the opposite universe so the post-run tally syncs your unlock flags.</li>'
        '</ul>'
        '</section>'
    )
    html = must_replace(
        html,
        '<section id="gold-farm">',
        bait_sec + '<section id="gold-farm">',
        'enhancements: bait section insertion',
    )
    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#order">Best upgrade order</a><a href="#bonus-ranks">Bonus Ranks</a><a href="#table">All core enhancements</a><a href="#bait-corruption">Bait &amp; Corruption</a><a href="#gold-farm">Gold Farm routes</a></nav>',
        html,
        'enhancements: toc update',
        flags=re.S,
    )
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'enhancements: byline date')
    write_html(path, html, encoding='utf8')


def update_coop():
    path = ROOT / 'warhammer-survivors/co-op/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="couch-coop"' in html:
        return

    # Strictly preserve <title>, <meta description>, <h1>, <link canonical> (SOP 00 §5A)
    old_answer = (
        '<div class="answer"><p><strong>No launch co-op has been announced: Warhammer Survivors is single-player.</strong> '
        'Its squad followers are not a multiplayer mode. If playing with friends is the deciding factor, compare the local and online alternatives below before buying extra copies.</p></div>'
    )
    new_answer = (
        '<div class="answer"><p><strong>No — Warhammer Survivors is single-player only, with no online multiplayer, no couch/local co-op, and no multiplayer mode on the 2026–2027 roadmap.</strong> '
        'Checked against Hotfix v3.0.2 (24 December 2026): extra fighters on screen are AI squad followers, not a second human player.</p></div>'
    )
    html = must_replace(html, old_answer, new_answer, 'co-op: answer box refresh')
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'co-op: byline date')
    html = must_replace(html, '<p>WARHAMMER SURVIVORS · LAUNCH GUIDE</p>', '<p>WARHAMMER SURVIVORS · MULTIPLAYER &amp; CO-OP STATUS</p>', 'co-op: kicker')

    # Update status section to reflect post-launch Dec 2026 status
    new_status = (
        '<section id="status"><h2>Current co-op &amp; multiplayer status (Hotfix v3.0.2)</h2>'
        f'<p><strong>Warhammer Survivors remains strictly single-player across PC, PlayStation 5, Xbox, Switch and mobile.</strong> '
        f'Both Auroch Digital’s <a href="{FAQ_URL}" target="_blank" rel="noopener noreferrer">official FAQ ↗</a> and the '
        f'<a href="{STEAM_URL}" target="_blank" rel="noopener noreferrer">Steam store page ↗</a> list only <strong>Single-player</strong>—even after the 10 November 2026 launch, '
        '9 December Free Update 1 and 15 December Hotfix v3.0.2.</p>'
        '<p>Do not buy two copies or a console online subscription expecting to invite a friend: there is no join button, no online lobby and no two-player mode in the game.</p></section>'
        '<section id="couch-coop"><h2>Does Warhammer Survivors have couch co-op or local split-screen?</h2>'
        '<p><strong>No.</strong> Connecting a second controller on PC, PS5, Xbox or Switch does not add a second player on the same screen, and <strong>Steam Remote Play Together</strong> is not supported.</p>'
        '<ul>'
        '<li><strong>Two controllers on one PC/console:</strong> Only one champion is controllable per run; additional fighters are AI-controlled squad followers tied to weapon keywords.</li>'
        '<li><strong>Want couch co-op right now?</strong> Play <em>Vampire Survivors</em> (2–4 players on one screen with separate controllers) or take turns passing the controller between 25-minute Warhammer runs.</li>'
        '</ul></section>'
        '<section id="roadmap-multiplayer"><h2>Will Warhammer Survivors be multiplayer in 2027?</h2>'
        '<p><strong>Not announced.</strong> Auroch Digital’s official 2026–2027 post-launch roadmap covers four confirmed milestones—none of which list online multiplayer or local co-op:</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer Survivors 2026-2027 roadmap multiplayer check, scroll horizontally">'
        '<table><thead><tr><th>Roadmap window</th><th>Confirmed focus</th><th>Multiplayer / co-op status</th></tr></thead><tbody>'
        '<tr><td><strong>Dec 2026 (Live)</strong></td><td>Free Update 1 (4 champions, 10 weapons) + Hotfix v3.0.2</td><td>Single-player only</td></tr>'
        '<tr><td><strong>January 2027</strong></td><td>Cross-save rollout, QoL &amp; balance wave (enhancements, Mortarion, Bloodwind Spoil, K9)</td><td>No multiplayer announced</td></tr>'
        '<tr><td><strong>Q1 2027</strong></td><td>Free content update</td><td>No multiplayer announced</td></tr>'
        '<tr><td><strong>Q2 2027+</strong></td><td>Major expansion (<code>[REDACTED]</code>)</td><td>Unannounced; treat as solo unless Auroch confirms otherwise</td></tr>'
        '</tbody></table></div>'
        '<p>Although Vampire Survivors added local and online co-op after launch, poncle’s engine partnership does not automatically bring co-op to Warhammer Survivors. '
        'There is also <strong>no official multiplayer mod</strong>—skip unofficial download claims promising online co-op patches. Track official patch drops on our <a href="/warhammer-survivors/updates/">updates &amp; 2027 roadmap page</a>.</p></section>'
    )
    html = must_sub(r'<section id="status">.*?</section>', lambda _: new_status, html, 'co-op: status & couch/roadmap sections', flags=re.S)

    # Clean up stale Oct demo paragraph in #save & remove excess poncle/repeat external links (SOP 00 §4: 0-2 external links)
    html = re.sub(
        r'<a href="https://poncle\.games/[^"]*"[^>]*>(.*?)\s*↗(?:<span[^>]*>[^<]*</span>)?</a>',
        r'\1',
        html,
    )
    html = re.sub(
        r'Recheck the <a href="https://aurochdigital\.com/warhammer-survivors-faq"[^>]*>(.*?)\s*↗(?:<span[^>]*>[^<]*</span>)?</a>',
        r'Recheck the \1',
        html,
    )
    html = html.replace(' We have not tested a full run or a multiplayer workaround.', '')
    new_save_p = (
        '<p>Demo progress does not carry into the full game, and full cross-platform save syncing is currently scheduled for the <strong>January 2027</strong> patch window '
        '(see <a href="/warhammer-survivors/cross-save/">cross-save &amp; Xbox Play Anywhere status</a>). Moving a save across devices still plays one solo champion at a time.</p>'
    )
    html = must_sub(r'<p>Auroch\'s .*?Use the demo to judge whether you enjoy the solo loop instead\.</p>', lambda _: new_save_p, html, 'co-op: refresh save section', flags=re.S)

    # Add visible FAQ section (synced with data/game-seo.json)
    faq_sec = (
        '<section id="faq"><h2>Warhammer Survivors multiplayer &amp; co-op FAQ</h2><div class="wh-faq-list">'
        '<details><summary>Does Warhammer Survivors have couch co-op or local multiplayer?</summary><p>No. Warhammer Survivors has no couch co-op, split-screen, or second-controller join option on PC, PS5, Xbox, Switch or mobile. Every run is strictly single-player.</p></details>'
        '<details><summary>Will Warhammer Survivors be multiplayer in a future update?</summary><p>Auroch Digital has not confirmed multiplayer on the 2026–2027 roadmap (which currently schedules January 2027 cross-save and balance patches, a Q1 2027 free update and a Q2 2027+ expansion). The official FAQ says the studio will tell the community if multiplayer is ever added.</p></details>'
        '<details><summary>Why do I see multiple soldiers fighting alongside me in trailers?</summary><p>Those extra units are AI squad followers summoned automatically when you equip weapons outside your main champion’s keyword kit. They upgrade your solo loadout and cannot be controlled by a second person.</p></details>'
        '<details><summary>Is there a working Warhammer Survivors multiplayer mod?</summary><p>No official multiplayer mod exists. Avoid third-party executables claiming to patch online co-op into the game; if you need immediate local or online co-op in a survivors game, use Vampire Survivors instead.</p></details>'
        '</div></section>'
    )
    html = must_replace(
        html,
        '<p><a href="#guide">Back to top',
        faq_sec + '<p><a href="#guide">Back to top',
        'co-op: faq insertion',
    )
    if '.wh-faq-list details' not in html:
        html = must_replace(
            html,
            '</head>',
            '<style>.wh-faq-list details{border:1px solid var(--edge,#2c2e33);background:var(--plate,#17191c);padding:12px 16px;margin:10px 0}.wh-faq-list summary{cursor:pointer;font-weight:700;color:var(--parch,#f2e8d5)}.wh-faq-list p{margin:10px 0 0}</style></head>',
            'co-op: faq css',
        )
    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#status">Multiplayer status</a><a href="#couch-coop">Couch co-op</a><a href="#roadmap-multiplayer">2027 roadmap</a><a href="#squad">Squads vs players</a><a href="#friends">Play with friends</a><a href="#save">Save transfer</a><a href="#faq">Multiplayer FAQ</a></nav>',
        html,
        'co-op: toc update',
        flags=re.S,
    )
    write_html(path, html, encoding='utf8')


def update_bosses_ru_link():
    path = ROOT / 'warhammer-survivors/bosses/index.html'
    html = path.read_text(encoding='utf8')
    if '/warhammer-survivors/ru/extremis-bosses/' in html:
        return
    old = 'The counter weapons belong to specific champions: <a href="/warhammer-survivors/characters/">how to unlock them</a>.</p>'
    new = (
        'The counter weapons belong to specific champions: <a href="/warhammer-survivors/characters/">how to unlock them</a>. '
        '<a href="/warhammer-survivors/ru/extremis-bosses/">Русский: все 6 Экстремис-боссов и контр-эволюции →</a></p>'
    )
    html = must_replace(html, old, new, 'bosses: russian language link')
    write_html(path, html, encoding='utf8')


def update_catachan_de_link():
    path = ROOT / 'warhammer-survivors/legend-of-catachan/index.html'
    html = path.read_text(encoding='utf8')
    if '/warhammer-survivors/de/legende-von-catachan/' in html:
        return
    old = '(the <code>catachandevil</code> incantation is an alternative unlock).</p>'
    new = (
        '(the <code>catachandevil</code> incantation is an alternative unlock). '
        '<a href="/warhammer-survivors/de/legende-von-catachan/">Deutsch: Die Legende von Catachan freischalten →</a></p>'
    )
    html = must_replace(html, old, new, 'legend-of-catachan: german language link')
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# New Page 1: /warhammer-survivors/ru/extremis-bosses/
# ---------------------------------------------------------------------------
RU_EXTREMIS_ROWS = [
    ('Norn Emissary', 'Норн-эмиссар', '40K', 'Imperial Bastion, Death World Invasion, Desert Wasteland',
     'Gauntlets of Ultramar', 'Power Fist + Codex Astartes (уровень 1)', 'Уровень × 500 (мин. 10 000)'),
    ('Great Unclean One', 'Великий Нечистый', '40K', 'Gallowdark, Imperial Shipyard',
     'Weapon of the Matriarch', 'Ardent Blade + Tactical Rock (МАКС. уровень)', 'Уровень × 700 (мин. 10 000)'),
    ('Ghazghkull Thraka', 'Газгкулл Трака', '40K', 'Ork Stronghold',
     'Bale Eye', 'Power Klaw + Da Lucky Stikk (МАКС. уровень)', 'Уровень × 500 (мин. 10 000)'),
    ('Vizzik Skour', 'Вицзик Скур', 'AoS', 'The Great Parch, Under-Empire, The Twin-Tailed City',
     'Anti-Wizard Flintlock', 'Flintlock Pistols + Ardcoat (уровень 1)', 'Уровень × 650 (мин. 10 000)'),
    ('Skarbrand', 'Скарбранд', 'AoS', 'Bloodwind Spoil, The Twin-Tailed City',
     'Uskavar the Sunderer', 'Stormcharged Warhammer + Tactical Rock (МАКС. уровень)', 'Уровень × 300 (мин. 10 000)'),
    ('Trugg the Troggoth King', 'Тругг, Король Трогготов', 'AoS', 'Skrappa Spill, Gnarlwood',
     'Zangrom-Thaz', 'Fyrestorm Greataxe + Kragg Blackhammer\'s Master Rune (уровень 1)', 'Уровень × 230 (мин. 10 000)'),
]


def ru_extremis_body():
    rows = ''.join(
        f'<tr><td><strong>{escape(en)}</strong><br><small>{escape(ru)}</small>'
        f'<span class="wh-tag {"wh-40k" if u == "40K" else "wh-aos"}">{u}</span></td>'
        f'<td>{escape(st)}</td>'
        f'<td><strong>{escape(evo)}</strong><br><small>{escape(rec)}</small></td>'
        f'<td>{escape(hp)}</td></tr>'
        for en, ru, u, st, evo, rec, hp in RU_EXTREMIS_ROWS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · ГАЙД ПО БОССАМ (РУССКИЙ)</p>
<h1>Экстремис-боссы в Warhammer Survivors: все 6 боссов и контр-эволюции</h1>
<div class="answer"><p><strong>Каждый Экстремис-босс появляется на 25:00 и получает урон только от одной строго определённой эволюции оружия.</strong> Без неё шкала HP не падает — соберите контр-оружие ниже и отключите Endless War и Fast Attack.</p></div>
<p class="byline">Megabonk.org · Обновлено 24 декабря 2026 · Hotfix v3.0.2 (Steam)</p></header>
<nav class="toc" aria-label="Содержание страницы"><a href="#table">Все 6 Экстремис-боссов</a><a href="#rules">Как победить на 25:00</a><a href="#tactics">Советы по каждому боссу</a><a href="#finale">Мортарион и Нагаш</a><a href="#majoris">Отличие от Majoris (15:00)</a><a href="#faq">Вопросы и ответы</a></nav>
<div class="article-layout"><article class="prose">
<section id="table"><h2>Таблица всех 6 Экстремис-боссов и нужных эволюций</h2>
<p>В таблице указаны оригинальные английские названия карт, оружия и пассивок для сверки в игре (все 43 рецепта: <a href="/warhammer-survivors/evolutions/">список эволюций</a> · <a href="/warhammer-survivors/bosses/">English bosses guide</a>).</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Все 6 Экстремис-боссов Warhammer Survivors, прокрутите по горизонтали"><table><thead><tr><th>Экстремис-босс</th><th>Карты появления</th><th>Обязательная контр-эволюция</th><th>Формула здоровья</th></tr></thead><tbody>{rows}</tbody></table></div>
<figure><img src="{A}bosses/norn-emissary-fight.webp" width="1001" height="626" alt="Бой с Экстремис-боссом Norn Emissary на 25:30 в Warhammer Survivors со шкалой здоровья внизу экрана" loading="eager" decoding="async"></figure>
</section>
<section id="rules"><h2>Как работает бой с Экстремис-боссом (4 шага)</h2>
<ol>
<li><strong>Выберите чемпиона с базовым контр-оружием:</strong> например, <em>Hanniver Toll</em> для Flintlock Pistols (Vizzik Skour), <em>Commissar Yarrick</em> для Power Klaw (Ghazghkull Thraka) или <em>Gotrek Gurnisson</em> для Fyrestorm Greataxe (Trugg). Все способы открытия героев: <a href="/warhammer-survivors/characters/">разблокировка всех 44 чемпионов</a>.</li>
<li><strong>Соберите эволюцию до 25:00:</strong> прокачайте базовое оружие до максимума, возьмите парную пассивку (для <strong>Tactical Rock</strong> и <strong>Da Lucky Stikk</strong> обязателен максимальный уровень!) и откройте сундук с элитного врага или мини-босса.</li>
<li><strong>Выключите ловушки режимов:</strong> <strong>Endless War</strong> убирает финального босса, а <strong>Fast Attack</strong> ускоряет таймер вдвое и сокращает время на сборку. Отключите оба модификатора перед охотой на Экстремис-боссов.</li>
<li><strong>Награда за победу:</strong> 500 монет за каждого босса. Победа над всеми тремя Экстремис-боссами одной вселенной открывает её секретную финальную карту — <strong>Perils of the Warp</strong> (40K) или <strong>Necropolis</strong> (Age of Sigmar).</li>
</ol>
</section>
<section id="tactics"><h2>Тактика против каждого Экстремис-босса</h2>
<ul>
<li><strong>Norn Emissary (Норн-эмиссар):</strong> иммунитет к оглушению, Vulnerable и мгновенному убийству. Быстро сокращает дистанцию — кайтите широкими кругами вдали от стен. Пассивку <em>Codex Astartes</em> найдите на Death World Invasion с реликвией <em>Auspex</em>.</li>
<li><strong>Great Unclean One (Великий Нечистый):</strong> максимальный запас HP среди всех шести боссов (уровень × 700). Обязательно докачайте <em>Tactical Rock</em> до предела до 25-й минуты.</li>
<li><strong>Ghazghkull Thraka (Газгкулл Трака):</strong> спасите <em>Commissar Yarrick</em> на Ork Stronghold, а пассивку <em>Da Lucky Stikk</em> откройте через Макари на Ork Stronghold с Auspex.</li>
<li><strong>Vizzik Skour (Вицзик Скур):</strong> иммунитет к оглушению и Instant Kill. Для <em>Flintlock Pistols</em> спасите <em>Hanniver Toll</em> на The Great Parch (3 клетки вправо, 5 вверх от старта).</li>
<li><strong>Skarbrand (Скарбранд):</strong> иммунитет к горению, яду и оглушению, но уязвим к Frost, Null и Holy урону. Базовое оружие <em>Stormcharged Warhammer</em> принадлежит <em>Rostus Oxenhammer</em>.</li>
<li><strong>Trugg the Troggoth King (Тругг):</strong> меньше всего здоровья (уровень × 230), но удар дубиной бьёт по широкой зоне с отбрасыванием — выходите из телеграфированного круга.</li>
</ul>
</section>
<section id="finale"><h2>Секретные финальные боссы: Мортарион и Нагаш</h2>
<ul>
<li><strong>Мортарион (Perils of the Warp, 40K):</strong> открывается после победы над всеми 3 Экстремис-боссами 40K. Главная ловушка — <strong>эволюции оружия отключены</strong>, а шкала босса включается на 20-м уровне. Берите <em>Saint Celestine</em>, базовое оружие для кайта (<em>Flamer, Lasgun, Chainsword, Nuln Oil</em>) и <em>Sabaton</em>, затем бегите строго по вертикали. Награда: реликвия <strong>Standard of the Emperor Ascendant</strong> (открывает Purity Mode). В обновлении 2027 года разработчики запланировали дополнительный ребаланс Мортариона.</li>
<li><strong>Нагаш (Necropolis, Age of Sigmar):</strong> 3 фазы после победы над всеми 3 Экстремис-боссами AoS. В 1-й фазе максимально прокачайте слоты на волнах скелетов, во 2-й уклоняйтесь от костяных рук, а в 3-й <strong>не выходите из боя после скриптового луча смерти</strong> — подкрепление Stormcast мгновенно воскресит вас для добивания. Награда: <strong>Oathstone</strong> (Purity Mode) и пассивка <strong>Null Pendant</strong>.</li>
</ul>
<p>Свежие изменения баланса (в Hotfix v3.0.2 снижено HP у Beast of Nurgle и Malevolent Moon и исправлен софтлок на 30-й минуте Perils of the Warp) доступны на странице <a href="/warhammer-survivors/updates/">патчноутов и дорожной карты 2027</a> и в <a href="{STEAM_URL}" target="_blank" rel="noopener noreferrer">официальном разделе Steam ↗</a>.</p>
</section>
<section id="majoris"><h2>Не путайте с боссами Majoris (15:00)</h2>
<p><strong>Majoris-боссы</strong> (например, <em>Carnifex</em> и <em>Plague Furnace</em>) выходят на <strong>15:00</strong>, НЕ требуют специальной контр-эволюции и открывают режим <em>'Eavy Metal</em>. Для открытия карты Таро <em>XIV — The Young Warrior</em> нужно убить любого Majoris-босса на 20-м уровне или ниже — подробный билд в <a href="/warhammer-survivors/majoris-boss/">гайде по Majoris-боссам (20 уровень)</a>.</p>
</section>
<section id="faq"><h2>Частые вопросы об Экстремис-боссах</h2>
<div class="wh-faq-list">
<details><summary>Почему Экстремис-босс на 25:00 не получает урон?</summary><p>Каждый из шести Экстремис-боссов уязвим только к одной конкретной эволюции оружия (например, Gauntlets of Ultramar против Norn Emissary или Bale Eye против Ghazghkull Thraka). Любое другое оружие не снимает его полосу здоровья.</p></details>
<details><summary>Какие пассивки нужно прокачать до максимума для контр-эволюции?</summary><p>Большинству эволюций достаточно 1-го уровня пассивки, но Tactical Rock (для Weapon of the Matriarch и Uskavar the Sunderer) и Da Lucky Stikk (для Bale Eye) обязаны быть на максимальном уровне до открытия сундука эволюции.</p></details>
<details><summary>Что открывается после победы над всеми тремя Экстремис-боссами?</summary><p>Победа над 3 Экстремис-боссами в Warhammer 40,000 открывает финальную карту Perils of the Warp с боссом Мортарионом, а в Age of Sigmar — карту Necropolis с трёхфазным боем против Нагаша.</p></details>
</div></section>
<p><a href="#guide">Наверх ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# New Page 2: /warhammer-survivors/de/legende-von-catachan/
# ---------------------------------------------------------------------------
def de_catachan_body():
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · CHARAKTER-GUIDE (DEUTSCH)</p>
<h1>Die Legende von Catachan in Warhammer Survivors freischalten</h1>
<div class="answer"><p><strong>Hole zuerst das Relikt Signum Array auf Ork Stronghold, rette Die Legende von Catachan oben rechts auf Imperial Bastion und kaufe ihn anschließend für 1.020 Münzen.</strong> Alle drei Schritte finden im Warhammer-40,000-Universum statt.</p></div>
<p class="byline">Megabonk.org · Aktualisiert 24. Dezember 2026 · Hotfix v3.0.2 (Steam)</p></header>
<nav class="toc" aria-label="Auf dieser Seite"><a href="#route">Freischalt-Route (4 Schritte)</a><a href="#werte">Werte &amp; Waffen-Evolution</a><a href="#tipps">Hinweise &amp; Geheimcode</a><a href="#faq">Häufige Fragen</a></nav>
<div class="article-layout"><article class="prose">
<section id="route"><h2>Schritt-für-Schritt-Route für Die Legende von Catachan</h2>
<p>Folge diesen vier Schritten im Warhammer-40,000-Modus (<a href="/warhammer-survivors/legend-of-catachan/">English Legend of Catachan guide</a>):</p>
<ol>
<li><strong>Ork Stronghold freischalten:</strong> Erreiche in Warhammer 40,000 mindestens <strong>Stufe 20 auf Imperial Bastion</strong> (öffnet Gallowdark) und danach <strong>Stufe 40 auf Gallowdark</strong>, um <strong>Ork Stronghold</strong> freizuschalten (alle Kartenstufen: <a href="/warhammer-survivors/maps/">Karten-Übersicht</a>).</li>
<li><strong>Signum Array auf Ork Stronghold einsammeln:</strong> Starte eine Runde auf <strong>Ork Stronghold</strong> mit einem beliebigen Champion, öffne die Pausen-Karte und laufe zum grünen <strong>?</strong> ganz unten rechts. Das <strong>Signum Array</strong> deckt ab sofort alle versteckten Rettungsziele auf jeder 40K-Karte auf.</li>
</ol>
<figure><img src="{A}catachan/signum-array-map.webp" width="1080" height="565" alt="Pausenkarte von Ork Stronghold mit dem Fragezeichen für das Signum Array unten rechts" loading="eager" decoding="async"></figure>
<ol start="3">
<li><strong>Rettung auf Imperial Bastion (oben rechts):</strong> Starte erneut <strong>Imperial Bastion</strong>. Mit dem Signum Array erscheint nun ein neues Rettungs-Symbol (seit Hotfix v3.0.2 ein eigenes Rettungs-Icon, vorher ein grünes <strong>?</strong>) im <strong>Nordosten (oben rechts)</strong> der Karte. Besiege die Tyraniden-Wachen rund um den Dschungelkämpfer und laufe direkt zu ihm, damit er deinem Trupp beitritt.</li>
</ol>
<figure><img src="{A}catachan/imperial-bastion-map.webp" width="800" height="377" alt="Pausenkarte von Imperial Bastion mit der Markierung für Die Legende von Catachan oben rechts" loading="lazy" decoding="async"></figure>
<ol start="4">
<li><strong>Runde beenden und für 1.020 Münzen kaufen:</strong> Nach dem Ende der Runde ist das Ziel <em>„Find and rescue the character on Imperial Bastion“</em> erfüllt. Kaufe <strong>The Legend of Catachan</strong> anschließend in der Charakterauswahl für <strong>1.020 Münzen</strong>.</li>
</ol>
</section>
<section id="werte"><h2>Startwerte, Passiv &amp; Waffen-Evolution (Frag Grenade)</h2>
<figure><img src="{A}catachan/character-select.webp" width="975" height="485" alt="Charakterauswahl für The Legend of Catachan mit 108 Wounds, +20% Strength, +20% Sustain und +25% Tithe" loading="lazy" decoding="async"></figure>
<div class="table-wrap" tabindex="0" role="region" aria-label="Werte von Die Legende von Catachan, horizontal scrollbar"><table><thead><tr><th>Eigenschaft</th><th>Wert / Effekt</th></tr></thead><tbody>
<tr><td><strong>Startwaffe</strong></td><td><strong>Frag Grenade</strong> (entwickelt sich mit <strong>Bandolier</strong> zur <strong>Ripper Pistol</strong>)</td></tr>
<tr><td><strong>Basiswerte</strong></td><td>108 Wounds · +20% Strength · +20% Sustain · +25% Tithe · +16% Move · +4 Skip</td></tr>
<tr><td><strong>Passiv-Fähigkeit</strong></td><td>Belegt nahe Feinde bei kritisch niedrigen Wounds mit <em>Battleshocked</em> und findet häufiger Sprengstoff-Pickups</td></tr>
<tr><td><strong>Kaufpreis nach Rettung</strong></td><td><strong>1.020 Münzen</strong> in der 40K-Charakterauswahl</td></tr>
</tbody></table></div>
<p>Die vollständige Rezept-Übersicht findest du bei <a href="/warhammer-survivors/evolutions/">allen 43 Waffen-Evolutionen</a>, und alle weiteren Champions im <a href="/warhammer-survivors/characters/">44-Champions-Guide</a>.</p>
</section>
<section id="tipps"><h2>Wichtige Hinweise: Demo-Spielstand &amp; Geheimcode</h2>
<ul>
<li><strong>Demo-Fortschritt zählt nicht:</strong> Falls du Die Legende von Catachan bereits in der Oktober-Demo gespielt hast, musst du ihn in der Vollversion erneut über das Signum Array retten.</li>
<li><strong>Schneller hinlaufen:</strong> Auf Imperial Bastion verkürzt ein Champion mit hohem Bewegungstempo oder die Passiv-Verbesserung <em>Sabaton</em> den Marsch in die Nordost-Ecke deutlich.</li>
<li><strong>Alternativer Geheimcode (mit Warnung):</strong> Im 40K-Geheimnisse-Menü schaltet die Inkantation <code>catachandevil</code> ihn sofort frei – allerdings können Codes Steam-, Xbox- und PS5-Erfolge blockieren. Alle Codes findest du im <a href="/warhammer-survivors/de/geheimnisse/">deutschen Geheimnisse-Guide (137 Codes)</a>; aktuelle Hotfixes stehen auf der <a href="{STEAM_URL}" target="_blank" rel="noopener noreferrer">Steam-Seite ↗</a>.</li>
</ul>
</section>
<section id="faq"><h2>Häufige Fragen zu Die Legende von Catachan</h2>
<div class="wh-faq-list">
<details><summary>Warum sehe ich die Markierung auf Imperial Bastion nicht?</summary><p>Ohne das Relikt Signum Array von Ork Stronghold (unten rechts auf der Pausenkarte) werden versteckte Rettungsziele auf 40K-Karten nicht markiert. Sammle zuerst das Signum Array ein und starte Imperial Bastion neu.</p></details>
<details><summary>Wie viel kostet Die Legende von Catachan nach der Rettung?</summary><p>Nachdem du ihn oben rechts auf Imperial Bastion gerettet und den Lauf abgeschlossen hast, kostet er einmalig 1.020 Münzen in der Charakterauswahl von Warhammer 40,000.</p></details>
<details><summary>Welche Evolution gehört zur Startwaffe Frag Grenade?</summary><p>Maximiere die Frag Grenade, halte die Begleit-Passiv Bandolier (Stufe 1 genügt) und öffne eine Elite- oder Boss-Truhe, um die Waffe zur Ripper Pistol zu entwickeln.</p></details>
</div></section>
<p><a href="#guide">Nach oben ↑</a></p></article></div>'''


NEW_PAGES = [
    (
        'ru/extremis-bosses',
        'ru',
        'Warhammer Survivors: Экстремис-боссы и контр-эволюции',
        'Все 6 Экстремис-боссов в Warhammer Survivors на 25:00, обязательные контр-эволюции оружия, формулы здоровья, гайд на Мортариона и Нагаша и отличие от Majoris.',
        'database',
        'bosses/norn-emissary-fight.webp',
        ru_extremis_body,
    ),
    (
        'de/legende-von-catachan',
        'de',
        'Warhammer Survivors: Die Legende von Catachan freischalten',
        'So schaltest du Die Legende von Catachan in Warhammer Survivors frei: Signum Array auf Ork Stronghold holen, Rettung oben rechts auf Imperial Bastion und 1.020 Münzen.',
        'location',
        'catachan/imperial-bastion-map.webp',
        de_catachan_body,
    ),
]


def build():
    # 1. Update 6 existing English guides (protecting existing TDK/H1/canonical)
    update_items()
    update_maps()
    update_enhancements()
    update_coop()
    update_bosses_ru_link()
    update_catachan_de_link()

    # 2. Build 2 localized pages using clean tips/index.html shell
    template = (ROOT / 'warhammer-survivors/tips/index.html').read_text(encoding='utf8')
    head0, rest = template.split('<main id="main"', 1)
    footer = '<footer' + rest.split('<footer', 1)[1]

    for slug, lang, title, desc, fmt, og_rel, body_fn in NEW_PAGES:
        route = f'/warhammer-survivors/{slug}/'
        head = re.sub(r'<html lang="[^"]+"', f'<html lang="{lang}"', head0, count=1)
        head = re.sub(r'<title>.*?</title>', f'<title>{escape(title)}</title>', head, count=1)
        head = re.sub(
            r'(<meta name="description" content=")[^"]*',
            lambda m: m[1] + escape(desc, quote=True),
            head,
            count=1,
        )
        for prop, val in (
            ('title', title),
            ('description', desc),
            ('url', 'https://megabonk.org' + route),
            ('image', 'https://megabonk.org' + A + og_rel),
        ):
            head = re.sub(
                r'(<meta property="og:' + prop + r'" content=")[^"]*',
                lambda m, v=val: m[1] + escape(v, quote=True),
                head,
                count=1,
            )
        head = re.sub(
            r'(<link rel="canonical" href=")[^"]*',
            lambda m: m[1] + 'https://megabonk.org' + route,
            head,
            count=1,
        )
        head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', '', head, flags=re.S)
        head = re.sub(
            r'<script defer src="/assets/yt-embed\.js(?:\?[^"]*)?"></script>|<link rel="stylesheet" href="/assets/yt-embed\.css[^"]*">\n?',
            '',
            head,
        )
        head = must_replace(head, '</head>', EXTRA_CSS + '</head>', f'{slug}: extra css')
        head = re.sub(
            r'<body[^>]*>',
            f'<body data-v321="1" data-format="{fmt}" class="guide-layout wh-theme wh-guide">',
            head,
            count=1,
        )
        path = ROOT / 'warhammer-survivors' / slug / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        out = head + '<main id="main" class="wrap">' + body_fn() + '</main>' + footer
        out = '\n'.join(line.rstrip() for line in out.splitlines())
        write_html(path, out, encoding='utf8')


if __name__ == '__main__':
    build()
