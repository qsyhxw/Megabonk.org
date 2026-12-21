"""December 21, 2026 PokeBonk completion: /pokebonk/cheats/ (Training Grounds sandbox & Anticheat 2.0) + v0.11.41 updates."""
from html import escape as e
import re

DATE = 'December 21, 2026'
VERSION = 'v0.11.41'


def _portrait_strip(items):
    """Render a compact horizontal strip of real 96x96 game portraits (no upscaling)."""
    cards = []
    for pid, name, note, alt in items:
        cards.append(
            '<div style="display:flex;align-items:center;gap:10px;padding:8px 12px;border:1px solid rgba(24,45,66,.16);border-radius:10px;background:#fff">'
            f'<img src="/assets/pokebonk/portraits/{pid:03d}.png" width="64" height="64" style="width:64px;height:64px;object-fit:contain;flex:0 0 64px" loading="lazy" alt="{e(alt)}">'
            f'<div><strong>{e(name)}</strong><br><small>{e(note)}</small></div></div>'
        )
    return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:14px 0">' + ''.join(cards) + '</div>'


def _set_format(html, fmt):
    if 'data-format=' in html:
        return re.sub(r'data-format="[^"]*"', f'data-format="{fmt}"', html, count=1)
    return html.replace('<body ', f'<body data-format="{fmt}" ', 1)


def _prepend_section(pages, P, section, slug, anchor, heading, body_html):
    page = pages[P + slug + '/']
    if f'id="{anchor}"' in page['html']:
        return
    block = section(anchor, heading, body_html)
    page['html'] = re.sub(r'(<article\b[^>]*>)', lambda m: m[1] + block, page['html'], count=1)
    page['html'] = page['html'].replace(
        '<strong>On this page</strong>',
        f'<strong>On this page</strong><a href="#{anchor}">{e(heading)}</a>',
        1,
    )


def apply_cheats_and_updates(ctx):
    P, pages, article, table, section, ext = (
        ctx['P'], ctx['PAGES'], ctx['article'], ctx['table'], ctx['section'], ctx['ext']
    )
    old_date, old_ver = ctx['DATE'], ctx['VERSION']
    ctx['DATE'], ctx['VERSION'] = DATE, VERSION

    # =========================================================================
    # 1. CREATE /pokebonk/cheats/
    # =========================================================================
    verdict_table = table(
        ['Option', 'Status (v0.11.41)', 'Safe to use?', 'Counts for Stardust / Leaderboards?'],
        [
            ('Cheat codes / promo codes', 'None in client', 'Avoid fake generator sites', 'No redeem box exists'),
            ('Cheat Engine / scripts / bots / MOD APKs', 'Prohibited by rules', 'No — triggers Anticheat 2.0', 'Removed from rankings; account can be suspended'),
            ('Builds → Training Grounds (official sandbox)', 'Built into v0.11.41', 'Yes — official feature', 'No ("Test builds · does not count")'),
            ('PBB1 Build Codes, Rental & Free Classic Glyphs', 'Built into v0.11.41', 'Yes — official features', 'PBB1/Rental count normally; runs with Glyphs do not count on leaderboards'),
        ]
    )

    sandbox_table = table(
        ['Training Grounds tab / toggle', 'What you can customize (v0.11.41)', 'Practical use'],
        [
            ('Pokémon', 'Switch evolution forms, drag Level slider (Lv 1–60), load your Build Plan or paste any PBB1… code, and save up to 5 local presets', 'Test late-game evolutions and level-24/44 Maturity breakpoints instantly'),
            ('Moves', 'Equip any moves or Bill’s Machine fusions, set upgrade levels/stars (up to Lv 10 / ★6 with TM Case)', 'Compare fusion DPS without waiting for level-up RNG'),
            ('Items', 'Add individual copies, hit Max all, or load My Plan’s items in one click', 'Check copy caps and item synergy interactions immediately'),
            ('Vitamins', 'Equip all 5 Vitamins at any chosen rarity (even before unlocking all Lab Vitamin slots)', 'Preview full-slot Vitamin scaling before spending Stardust'),
            ('Relics', 'Toggle up to 3 Relics from the full roster and track their damage in the meter', 'Test Legendary Relic pairs against bosses'),
            ('Rivals', 'Spawn an Immortal or custom-HP Dummy (up to 1,000,000,000,000 HP), Group ×10 / ×30, Elite (×4.5 HP), Alpha (×22 HP), Boss (×70 HP + Endure), or continuous Horde (25/60/120); choose Zone 1–3, Minute 0–10, species type and whether enemies attack', 'Benchmark single-target vs AoE damage under exact Classic scaling'),
            ('Options', 'Toggle Invulnerable (on by default; if off, fainting revives you at full HP), Ultimate always charged, Forms: full charges (Mega/Max), Game speed (×0.5 / ×1 / ×2 / ×4), Weather and Reset meter', 'Run god-mode tests at 4× speed while keeping DPS calculations accurate'),
        ]
    )

    shortcuts_table = table(
        ['Goal players want from "cheats"', 'Fastest legitimate route (v0.11.41)', 'Where to set it up'],
        [
            ('God mode / max items / free spawns', 'Open Builds → Training Grounds and press I (or B) in-arena to open the sandbox panel', 'In-game Builds menu'),
            ('Instant top-tier build', 'Copy a top leaderboard loadout via Builds → Rental or import a PBB1 code', '<a href="/pokebonk/build-codes/">PBB1 Build Codes &amp; Rental →</a>'),
            ('Faster Stardust & 4th Move', 'Combine Classic clears, Daily Rewards, active Pass tiers, Clan Raids and publishing Rental builds for weekly Stardust', '<a href="/pokebonk/lab/#stardust-farm">Stardust farming &amp; Lab order →</a>'),
            ('Faster Friendship & Mega/Max', 'Leave partners in Season 5 Pokémon Day Care for offline Friendship and feed favorite-flavor Poffins (+40% for 6 h)', '<a href="/pokebonk/season-5/#day-care">Day Care &amp; Poffins guide →</a>'),
            ('Faster missing Pokémon unlocks', 'Invest in Lab Wanted Pokémon (3 levels) and toggleable White Flute (+12% enemies, +10% XP, +5 Luck/level)', '<a href="/pokebonk/lab/#affinity-wanted-flute">Lab Affinity, Wanted &amp; Flute →</a>'),
        ]
    )

    cheats_strip = _portrait_strip([
        (137, 'Porygon', 'Paste PBB1 codes straight into Training Grounds', 'Porygon icon for PBB1 build testing in Training Grounds'),
        (150, 'Mewtwo', 'Benchmark Boss & Alpha burst on an Immortal Dummy', 'Mewtwo icon for high-damage boss testing'),
        (249, 'Lugia', 'Compare Rift Relics and 5-slot Vitamins safely', 'Lugia icon for Relic and Vitamin sandbox setups'),
        (251, 'Celebi', 'Copy proven S-tier Rental builds instead of hacks', 'Celebi icon for top legitimate S-tier builds'),
    ])

    faq_items = [
        (
            'Are there any working cheat codes or promo codes in PokeBonk?',
            'No. PokeBonk has no cheat-code console, coupon box or free Stardust redeem menu in v0.11.41. The only built-in codes are PBB1 build-sharing strings under Builds → Import code and private multiplayer room codes.',
        ),
        (
            'Does PokeBonk have an official sandbox or god mode?',
            'Yes. Open Builds → Training Grounds in the official game to test any League partner with Invulnerable mode, unlimited Ultimates, full Mega/Max charges, Lv 1–60 sliders, maxed items, all 5 Vitamins, 3 Relics, custom boss or immortal dummy spawns and up to 4× speed. Training Grounds runs do not count toward Stardust, unlocks or leaderboards.',
        ),
        (
            'Can you get banned for using Cheat Engine, scripts or bots in PokeBonk?',
            'Yes. The project rules prohibit modifying the client, automating runs or tampering with server communication. Flagged runs are removed from leaderboards and clan records, and accounts can be suspended from ranked play, Rental publishing or full access.',
        ),
    ]
    faq_html = ''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in faq_items)

    article(
        'cheats',
        'PokeBonk Cheats: Anti-Cheat Rules & Training Grounds',
        'PokeBonk Cheats, Anti-Cheat Rules & Training Grounds',
        'Are there cheats or cheat codes in PokeBonk? See v0.11.41 anti-cheat rules, ban risks, and the official Training Grounds sandbox mode.',
        'PokeBonk has no official cheat codes, promo codes or authorized trainers, and modifying the client or using scripts violates the project rules and can remove runs or suspend your account. If you want an invulnerable sandbox with maxed items, full Ultimates and custom bosses, use the official Training Grounds inside Builds → Training Grounds (marked "Test builds · does not count").',
        [
            ('quick-verdict', 'Cheat codes, trainers vs. official sandbox (v0.11.41)',
             verdict_table + cheats_strip +
             '<p>Most players searching for PokeBonk cheats want one of three things: a free redeem code, an unrestricted sandbox to test maxed builds, or a faster way to grind Stardust and League unlocks. Third-party "MOD APKs", Cheat Engine tables and auto-farm scripts put online accounts at risk, whereas v0.11.41 already ships a built-in sandbox—<strong>Training Grounds</strong>—plus legitimate progression accelerators.</p>'),
            ('training-grounds', 'Official sandbox mode: Builds → Training Grounds',
             '<p>Open ' + ext('https://pokebonk.com/?lang=en', 'pokebonk.com') +
             ', go to <strong>Builds</strong>, and click <strong>Training Grounds</strong> (labeled <em>Test builds · does not count</em>). Pick any unlocked partner from your League and choose a map. Once inside the arena, press <code>I</code> (or <code>B</code>) at any time to open the 7-tab sandbox panel while a live HUD tracks total DPS, single-target DPS and kills per second.</p>'
             + sandbox_table +
             '<p class="note"><strong>Sandbox boundary:</strong> Training Grounds is strictly for testing and fun—it does not award Stardust, complete League challenges, count toward achievements or submit leaderboard scores. If you want extra run modifiers inside solo Classic, v0.11.30 also added <strong>Unown Glyphs</strong> in Free Classic, though the game warns that runs with Glyphs do not count on leaderboards either.</p>'),
            ('anti-cheat-rules', 'Anticheat 2.0, Ranked gates and ban penalties',
             '<p>Because PokeBonk runs server-backed accounts, Clans, Versus matches and public leaderboards, the project enforces automated anti-cheat checks (<strong>Anticheat 2.0</strong>) alongside moderator review by accounts wearing the <strong>PokéBonk Staff</strong> badge:</p>'
             '<ul>'
             '<li><strong>Strictly prohibited actions:</strong> Modifying the game client, automating runs with bots or synthetic input tools, using unauthorized wrappers, or manipulating server communications.</li>'
             '<li><strong>Account and leaderboard penalties:</strong> Suspicious runs are stripped from public leaderboards and Clan records. Confirmed violations can suspend your account from Ranked play, block publishing builds in Builds → Rental, or suspend the account outright (official patch notes have documented waves such as 31 accounts suspended in a single leaderboard cleanup).</li>'
             '<li><strong>Ranked anti-smurf gate:</strong> Ranked play unlocks only after an account is at least <strong>3 days old</strong> and has <strong>20 finished runs</strong>, designed to block throwaway cheat accounts.</li>'
             '<li><strong>False-positive tuning &amp; appeals:</strong> Official updates have adjusted Anticheat 2.0 so legitimate high-speed Choice Scarf builds, heavy White Flute + Cursed Incense setups, autosave resumes and co-op duplicate Relics are not falsely flagged. Runs flagged as unusual are reviewed afterward, and any suspension can be appealed via the contact address listed in the ' + ext('https://pokebonk.com/legal', 'official PokeBonk legal notice') + '.</li>'
             '</ul>'),
            ('patched-exploits', 'Patched exploits and why old glitches stop working',
             '<p>If you found an older video showing a PokeBonk invulnerability glitch or map safe-spot, expect it to be patched in Season 5:</p>'
             '<ul>'
             '<li><strong>Endless invulnerability exploits closed:</strong> Repeatedly opening and closing the slot machine in co-op, chaining automatic Ultimates for permanent invulnerability, and pausing for invulnerability in co-op were all patched out.</li>'
             '<li><strong>Map safe-spot exploits closed:</strong> The Moomoo Farm barn roof safe-spot and the Route 119 Weather Institute roof gap were patched so players cannot hide out of reach, and v0.11.37–v0.11.39 fixed encounters and items spawning inside buildings on Sootopolis City, Route 119 and Moomoo Farm.</li>'
             '</ul>'),
            ('legit-shortcuts', 'Fastest legitimate progression instead of cheats',
             '<p>To reach overpowered runs quickly without risking a suspension, stack PokeBonk’s built-in Season 5 speed-up systems:</p>'
             + shortcuts_table),
            ('faq', 'PokeBonk Cheats FAQ', faq_html),
        ],
        [],
        [
            ('build-codes/', 'Promo codes vs. PBB1 Build Codes & Rental'),
            ('builds/', '48 copyable S & A tier builds'),
            ('lab/#stardust-farm', 'Fastest Stardust farming & Lab order'),
            ('troubleshooting/#password-and-lag', 'Password recovery & lag fixes'),
        ],
    )
    p_ch = pages[P + 'cheats/']
    p_ch['html'] = re.sub(r'<figure>.*?</figure>', '', p_ch['html'], count=1, flags=re.S)
    p_ch['html'] = p_ch['html'].replace('https://megabonk.org/assets/pokebonk/forest-1280.webp', 'https://megabonk.org/assets/pokebonk/portraits/137.png')
    p_ch['html'] = _set_format(p_ch['html'], 'other')

    # =========================================================================
    # 2. UPDATE /pokebonk/updates/ — add v0.11.27–v0.11.41 Mid-Season highlights
    # =========================================================================
    _prepend_section(
        pages, P, section, 'updates', 'mid-season-v1141',
        'Mid-Season patch & latest fixes (v0.11.27 – v0.11.41)',
        '<p>Checked December 21, 2026: the live client is on <strong>v0.11.41</strong> (15 patches past v0.11.26). Key additions from the December 16 <strong>Mid-Season Patch (v0.11.30)</strong> through v0.11.41:</p>'
        '<ul>'
        '<li><strong>13 new Free Classic systems (v0.11.30):</strong> Solo Free Classic now lets you try 13 experimental systems including <strong>Unown Glyphs</strong>, <strong>Route Paths</strong>, <strong>Path Encounters</strong>, <strong>Type Resonance</strong>, <strong>Orbs</strong> and <strong>Terastal</strong> (Ranked stays unchanged; runs with Glyphs do not count on leaderboards).</li>'
        '<li><strong>Day Care: Beyond the valley (v0.11.27–v0.11.41):</strong> Adds Kanto/Johto <strong>Expeditions</strong> with guardians and treasures, the <strong>Treasure Museum</strong>, the <strong>Day Care Lab</strong>, <strong>Neighbors</strong> (up to 60 friends and clanmates), weekly <strong>Great Fair</strong> rewards (including guest claims), mixed-flavor oven baking, oven stop-and-refund and Fertilize All.</li>'
        '<li><strong>Training Grounds sandbox &amp; QOL:</strong> Built-in <strong>Builds → Training Grounds</strong> sandbox (<a href="/pokebonk/cheats/#training-grounds">full sandbox controls →</a>), <strong>Nicknames</strong> at Friendship 10, <strong>1-in-8,192 Shiny Runs</strong>, fixed level-up card ordering, Eevee evolution plan targets, and Pokédex search by name or number.</li>'
        '<li><strong>Stability &amp; combat fixes (v0.11.35–v0.11.41):</strong> Continue Run reconnect recovery (v0.11.41), unfinished Duel auto-close after 30 minutes (v0.11.41), Safari Day Care memory reduction (v0.11.39), Orbs on mobile/controller/keyboard, projectile crit scaling, Lapras PokéDefense upgrade path fix, and Shell Smash / booster stacking fixes.</li>'
        '</ul>'
        '<p>For the full Season 5 guide (Hoenn 386, Day Care, Ranked Mega vs Max and Versus), see <a href="/pokebonk/season-5/">PokeBonk Season 5 guide →</a>.</p>'
    )

    # =========================================================================
    # 3. UPDATE /pokebonk/season-5/ — add Mid-Season v0.11.30–v0.11.41 section
    # =========================================================================
    _prepend_section(
        pages, P, section, 'season-5', 'mid-season-v1130',
        'Mid-Season update (v0.11.30 – v0.11.41): Free Classic systems & Beyond the valley',
        '<p>The December 16 <strong>Mid-Season Patch (v0.11.30)</strong> and follow-up fixes through <strong>v0.11.41</strong> expanded Season 5 in three major ways:</p>'
        '<ul>'
        '<li><strong>Free Classic 13 experimental systems:</strong> Try <strong>Unown Glyphs</strong>, <strong>Route Paths</strong>, <strong>Path Encounters</strong>, <strong>Type Resonance</strong>, <strong>Orbs</strong> and <strong>Terastal</strong> in solo Free Classic. Ranked rules stay untouched until Season 6, and runs using Glyphs are excluded from leaderboards.</li>'
        '<li><strong>Day Care: Beyond the valley:</strong> Send teams on Kanto/Johto <strong>Expeditions</strong>, fill the <strong>Treasure Museum</strong>, upgrade the <strong>Day Care Lab</strong>, visit up to 60 <strong>Neighbors</strong>, and contribute to the weekly <strong>Great Fair</strong>. Ovens now support mixed Poffin flavors, a Max fill button and stopping a batch for berry refunds.</li>'
        '<li><strong>Sandbox testing &amp; shiny milestones:</strong> Test any build risk-free in <a href="/pokebonk/cheats/#training-grounds">Builds → Training Grounds</a>, unlock custom <strong>Nicknames</strong> at Friendship 10, and watch for the <strong>1-in-8,192 Shiny Run</strong> where every wild spawn shines.</li>'
        '</ul>'
    )

    # =========================================================================
    # 4. UPDATE /pokebonk/troubleshooting/ — Forgot password & Lag / Firefox fixes
    # =========================================================================
    pw_lag_table = table(
        ['Symptom', 'Current rule / likely cause (v0.11.41)', 'Best fix'],
        [
            ('Forgot password (still signed in on one device)', 'v0.11.x adds a one-time reset without entering the old password', 'Open Settings → Account and set a new password (allowed once per account if never changed before; signs out other devices)'),
            ('Forgot password (signed out everywhere)', 'PokeBonk does not collect an email address', 'Lost passwords cannot be recovered via email; check browser password managers or another signed-in device before creating a new account'),
            ('Lag, stuttering or slow FPS in late waves', 'Heavy WebGL particles, hardware acceleration off, or mobile Safari/low-RAM pressure', 'Enable browser hardware acceleration, lower graphics quality/effects in Settings, close background tabs and update GPU drivers (v0.11.28 fixed slow-phone autosave freezes; v0.11.39 cut Day Care graphics memory on Safari)'),
            ('Not working or black screen on Firefox', 'WebGL context blocked, strict tracking/canvas protection, or stale cache', 'Check WebGL support and disable canvas-fingerprinting blockers for pokebonk.com, test in a clean Chromium/Edge/Chrome profile without clearing your Guest profile first'),
            ('Run missing from leaderboard or account suspended', 'Anticheat 2.0 check or Glyphs/Training mode restriction', 'Runs with Unown Glyphs or in Training Grounds do not rank; review <a href="/pokebonk/cheats/#anti-cheat-rules">anti-cheat &amp; appeal rules →</a>'),
        ]
    )
    _prepend_section(
        pages, P, section, 'troubleshooting', 'password-and-lag',
        'Forgot password recovery, lag fixes & Firefox checks',
        '<p><strong>Forgot your PokeBonk password?</strong> PokeBonk does not ask for an email address, so a forgotten password cannot be reset by email once you are logged out on every device. However, <strong>if you are still signed in on any browser or phone</strong>, open <strong>Settings → Account</strong> to change your password without typing the old one—each account gets this reset <strong>once</strong> (as long as it has never changed its password before), and changing it signs out all other devices.</p>'
        + pw_lag_table
        + '<p>For connection drops mid-run, v0.11.41 improves <strong>Continue run</strong> so a reload or brief drop while resuming offers to take you back into the run instead of discarding it, and unfinished Duels now close cleanly after 30 minutes rather than locking new matches.</p>'
    )

    # =========================================================================
    # 5. UPDATE /pokebonk/lab/ — Stardust farming & fast 4th Move guide
    # =========================================================================
    stardust_table = table(
        ['Stardust source (v0.11.41)', 'How it pays out', 'Best for'],
        [
            ('Classic & Survival runs', 'Stardust awarded at run end based on progress, bosses and clears', 'Steady baseline farming while clearing League unlocks'),
            ('Daily Rewards & Pass tracks', 'Claimable from any screen (v0.11.8+); pairs with Season Pass and Delibird’s Christmas 50-level free Pass', 'Fast low-effort Stardust bursts every day'),
            ('Builds → Rental (v0.11.15+)', 'Publish a build with goal/style tags; earn Stardust up to the weekly cap whenever other trainers win with it', 'Passive weekly Stardust for registered accounts (<a href="/pokebonk/build-codes/">Rental guide →</a>)'),
            ('Clan Raids, Hoenn Treasures & Day Care goals', 'Clan contribution prizes, seasonal treasure wheels and Day Care milestone claims', 'Bonus Stardust alongside Friendship and cosmetic grinds'),
        ]
    )
    _prepend_section(
        pages, P, section, 'lab', 'stardust-farm',
        'How to farm Stardust fast & unlock the 4th Move (1,275)',
        '<p>If you want to unlock your <strong>4th Move slot (1,275 Stardust)</strong> as quickly as possible without falling for fake Stardust generator sites (see <a href="/pokebonk/cheats/">PokeBonk cheats &amp; anti-cheat rules</a>), follow this order:</p>'
        '<ol><li><strong>Skip small stat upgrades at first:</strong> Save your first <strong>1,275 Stardust</strong> directly for <strong>4th Move</strong>—an extra attack and fusion slot accelerates clears far more than +4% Training damage.</li><li><strong>Stack daily &amp; event payouts:</strong> Claim your Daily Reward, active Pass milestones (<a href="/pokebonk/pokedefense/">Delibird’s Christmas</a>) and Day Care goals alongside short Classic clears.</li><li><strong>Publish a Rental build once registered:</strong> After unlocking a strong Classic setup, publish it in <strong>Builds → Rental</strong> so other players’ wins pay weekly Stardust automatically.</li><li><strong>Next Lab targets after 4th Move:</strong> Save <strong>2,550</strong> for <strong>Fourth Option</strong> (4 level-up cards), <strong>510</strong> for <strong>Archive Lv 1</strong>, then invest in <strong>White Flute</strong> (extra enemies/XP/Luck) and <strong>Affinity</strong>.</li></ol>'
        + stardust_table
    )

    # =========================================================================
    # 6. UPDATE /pokebonk/build-codes/ — refresh v0.11.41 & cross-link /cheats/
    # =========================================================================
    p_bc = pages[P + 'build-codes/']
    p_bc['html'] = p_bc['html'].replace(
        'No promo or gift codes exist in v0.11.11. Use PBB1 Build Codes via Builds → Import code, or copy top setups in Builds → Rental.',
        'No promo, gift or cheat codes exist in v0.11.41. Use PBB1 Build Codes via Builds → Import code, copy top setups in Builds → Rental, or paste PBB1 strings straight into the official Training Grounds sandbox.',
        1,
    )
    p_bc['html'] = p_bc['html'].replace('Status (v0.11.11)', 'Status (v0.11.41)', 1)
    p_bc['html'] = p_bc['html'].replace(
        'there is no coupon or gift-code redemption menu in the v0.11.26 client.',
        'there is no coupon, promo-code or cheat-code redemption menu in the v0.11.41 client (for anti-cheat rules and the official <strong>Builds → Training Grounds</strong> sandbox where you can paste <code>PBB1…</code> codes with invulnerability and maxed items, see our <a href="/pokebonk/cheats/">PokeBonk cheats &amp; Training Grounds guide</a>).',
        1,
    )

    # =========================================================================
    # 7. UPDATE /pokebonk/beginners-guide/#cheats & MERGE /pokebonk/evolution/
    # =========================================================================
    p_bg = pages[P + 'beginners-guide/']
    p_bg['html'] = re.sub(
        r'<section id="cheats">.*?</section>',
        '<section id="cheats"><h2>Cheats, trainers and account rules</h2>'
        '<p>PokeBonk has no official cheat codes or authorized trainers, and modifying the client, using bots or manipulating server communications can strip leaderboard runs or suspend your account under Anticheat 2.0. '
        'If you want an invulnerable sandbox with maxed items, Lv 1–60 sliders and custom bosses, use the official <strong>Builds → Training Grounds</strong> mode (marked <em>does not count</em>). '
        'Read our full <a href="/pokebonk/cheats/">PokeBonk cheats, anti-cheat rules &amp; Training Grounds guide →</a></p></section>',
        p_bg['html'],
        count=1,
        flags=re.S,
    )

    _prepend_section(
        pages, P, section, 'evolution', 'mega-max-note',
        'Mega Evolution and Max Forms (Season 5)',
        '<p>Standard level-based evolutions during a run use the League thresholds in the searchable table below. <strong>Mega Evolutions</strong> (including the 22 Season 5 additions and Primal Kyogre/Groudon) and <strong>Max Forms</strong> are a separate progression system unlocked through <strong>Friendship</strong> (accelerated offline in the Day Care) and activated mid-run by pressing <code>F</code> once charged (2 Mega Evolutions or 4 Max forms per run). See the complete rules in our <a href="/pokebonk/season-5/#ranked-mega-max">Season 5 Mega vs. Max guide →</a>.</p>'
    )

    ctx['DATE'], ctx['VERSION'] = old_date, old_ver
