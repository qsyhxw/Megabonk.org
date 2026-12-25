"""Revenant Survivors task pages content and dynamic database builders (Patch 0.6.5, checked 2026-12-25).

Zero third-party dependencies (stdlib only). All counts and image dimensions are derived
from data/revenant-achievements.json and data/revenant-media.json.
"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = '/revenant-survivors/'
STORE = 'https://store.steampowered.com/app/4617500/Revenant_Survivors/?l=english'
DEMO = 'https://store.steampowered.com/app/4693240/'
HUB = 'https://steamcommunity.com/app/4617500'
DISCUSSIONS = 'https://steamcommunity.com/app/4617500/discussions/'


def ext_link(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def load_achievements():
    return json.loads((ROOT / 'data/revenant-achievements.json').read_text(encoding='utf-8'))


def load_media():
    return json.loads((ROOT / 'data/revenant-media.json').read_text(encoding='utf-8'))


def frame_img(media, key, alt, *, eager=False, compact=False):
    """Render a self-explanatory in-game frame without a redundant <figcaption>."""
    info = media[key]
    w, h = info['dimensions']
    if key in ('boss', 'forge', 'tree', 'controls', 'battle'):
        src = f'/assets/revenant-survivors/{key}-960.webp'
        href = f'/assets/revenant-survivors/{key}-1920.webp'
    else:
        src = f'/assets/revenant-survivors/frames/{key}.webp'
        href = src
    loading = 'eager' if eager else 'lazy'
    cls = 'game-image rv-compact-fig' if compact else 'game-image'
    return (
        f'<figure class="{cls}">'
        f'<a href="{href}"><img src="{src}" width="{w}" height="{h}" loading="{loading}" alt="{escape(alt, quote=True)}"></a>'
        f'</figure>'
    )


def ach_icon_html(api_name):
    slug = api_name.lower()
    return f'<img class="rv-ach-icon" src="/assets/revenant-survivors/icons/ach/{slug}.webp" width="40" height="40" loading="lazy" alt="">'


def _achievements_page(ach_data):
    items = ach_data['items']
    total = len(items)
    hidden_items = [x for x in items if x['hidden']]
    hidden_count = len(hidden_items)
    cat_labels = {c['id']: c['label'] for c in ach_data['categories']}
    rarest = min(items, key=lambda x: x['percent'])
    most_common = max(items, key=lambda x: x['percent'])

    cat_options = '<option value="all">All categories (' + str(total) + ')</option>'
    for c in ach_data['categories']:
        cnt = sum(1 for x in items if x['category'] == c['id'])
        cat_options += f'<option value="{c["id"]}">{escape(c["label"])} ({cnt})</option>'

    rows_html = []
    for a in sorted(items, key=lambda x: (-x['percent'], x['name'])):
        badge = '<span class="rv-badge rv-badge-hidden">Hidden</span>' if a['hidden'] else ''
        note_html = f'<br><small>{escape(a["note"])}</small>' if a['note'] else ''
        rows_html.append(
            f'<tr id="ach-{escape(a["slug"])}" data-slug="{escape(a["slug"])}" '
            f'data-name="{escape(a["name"], quote=True)}" data-cat="{escape(a["category"])}" '
            f'data-hidden="{"1" if a["hidden"] else "0"}" data-pct="{a["percent"]:.1f}">'
            f'<td><div class="rv-ach-cell">{ach_icon_html(a["api_name"])}'
            f'<div><strong>{escape(a["name"])}</strong>{badge}</div></div></td>'
            f'<td><span class="rv-badge rv-badge-cat">{escape(cat_labels[a["category"]])}</span></td>'
            f'<td>{escape(a["description"])}{note_html}</td>'
            f'<td>{a["percent"]:.1f}%</td>'
            f'</tr>'
        )

    empty_row = (
        '<tr id="ach-empty" hidden><td colspan="4">'
        'No achievements match the current search or filters. Clear the search box or click Reset.'
        '</td></tr>'
    )

    first_screen = (
        f'<form id="ach-filter-form" class="rv-filter-bar" role="search" aria-label="Filter Steam achievements">'
        f'<div class="rv-filter-field"><label for="ach-search">Search name or unlock</label>'
        f'<input id="ach-search" type="search" placeholder="e.g. Hard Mode, Kalibra, Unarmored"></div>'
        f'<div class="rv-filter-field"><label for="ach-cat">Category</label>'
        f'<select id="ach-cat">{cat_options}</select></div>'
        f'<div class="rv-filter-field"><label for="ach-vis">Visibility</label>'
        f'<select id="ach-vis"><option value="all">All ({total})</option>'
        f'<option value="hidden">Hidden only ({hidden_count})</option>'
        f'<option value="visible">Visible only ({total - hidden_count})</option></select></div>'
        f'<div class="rv-filter-field"><label for="ach-sort">Sort by</label>'
        f'<select id="ach-sort"><option value="pct-desc">Most unlocked</option>'
        f'<option value="pct-asc">Rarest first</option>'
        f'<option value="name-asc">Name (A–Z)</option></select></div>'
        f'<button id="ach-reset" type="button">Reset</button>'
        f'</form>'
        f'<div class="rv-filter-meta">'
        f'<span id="ach-count" aria-live="polite">Showing {total} of {total} achievements</span>'
        f'<span>Data: Steam Web API (Patch {escape(ach_data["patch"])} · Checked {escape(ach_data["updated"])})</span>'
        f'</div>'
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="All {total} Revenant Survivors Steam achievements">'
        f'<table><thead><tr><th scope="col">Achievement</th><th scope="col">Category</th>'
        f'<th scope="col">Unlock condition &amp; patch note</th><th scope="col">Global %</th></tr></thead>'
        f'<tbody id="ach-tbody">{"".join(rows_html)}{empty_row}</tbody></table></div>'
    )

    hidden_list = ''.join(
        f'<li><a href="#ach-{escape(a["slug"])}"><strong>{escape(a["name"])}</strong></a> — '
        f'{escape(a["description"])} ({a["percent"]:.1f}% global)</li>'
        for a in sorted(hidden_items, key=lambda x: (-x['percent'], x['name']))
    )

    by_api = {x['api_name']: x for x in items}
    def pct_of(api):
        return f"{by_api[api]['percent']:.1f}%" if api in by_api else 'N/A'

    return {
        'slug': 'achievements',
        'format': 'database',
        'checked': '25 December 2026',
        'patch': ach_data['patch'],
        'label': 'Achievements',
        'title': f'Revenant Survivors Achievements: All {total} & Hidden',
        'description': (
            f'Filter all {total} Revenant Survivors Steam achievements and {hidden_count} hidden unlocks '
            f'by category or global unlock rate, updated for Patch 0.6.4 and 0.6.5 worlds.'
        ),
        'answer': (
            f'Revenant Survivors has {total} Steam achievements, including {hidden_count} hidden unlocks. '
            f'Use the search and category filters below to locate any world clear, boss defeat, or challenge '
            f'(most common: {most_common["name"]} at {most_common["percent"]:.1f}%; rarest: {rarest["name"]} at {rarest["percent"]:.1f}%).'
        ),
        'image': 'player-skill-tree-ui',
        'first_screen_html': first_screen,
        'extra_js': 'achievements.js',
        'sections': [
            (
                'hidden-list',
                f'All {hidden_count} hidden achievements at a glance',
                f'<p>Most hidden achievements unlock naturally as you clear Worlds 3–7, defeat Nemera and Kalibra, '
                f'and complete runs as the Banshee and Witch of the West. Four require specific combat triggers '
                f'(<em>Curse Collector</em>, <em>Overreach</em>, <em>Last Breath</em>, and <em>Quiet Start</em>).</p>'
                f'<ul>{hidden_list}</ul>'
            ),
            (
                'patch-changes',
                'How Patch 0.6.4 and 0.6.5 changed tier achievements',
                '<p>Before update 0.6.4, achievements such as <strong>Deeper Dark</strong>, <strong>Beyond the Trial</strong>, '
                '<strong>Conqueror of Despair</strong>, and <strong>Lord of Two Lands</strong> referenced Tiers 2–4. '
                'Update 0.6.4 removed Tiers and mapped those achievements to sequential world progression across '
                '<a href="/revenant-survivors/worlds-bosses/">all 7 worlds</a>, while update 0.6.5 corrected the text on '
                '<em>Lord of Two Lands</em> and world-clear quests to match their live requirements.</p>'
                '<p>To unlock Hard Mode achievements (<em>The Usurper</em>, <em>Endless Threat</em>, <em>Curse Collector</em>, '
                'and the three character Hard clears), first clear World 7 (Sanctum of the End) to open Hard 0 across every world. '
                'See the <a href="/revenant-survivors/hard-mode/">Hard Mode guide</a> for full Hard 0–10 reward rules.</p>'
            ),
            (
                'tricky',
                'Hardest and easiest-to-miss achievements',
                '<ul>'
                f'<li><strong>Shadow Step ({pct_of("ACH_DODGE_500")}):</strong> Trigger Evasion 500 times cumulatively. Prioritize Evasion rolls on retained gear, Skill Trees, and Soul Engraving rather than trying to finish it in one run.</li>'
                f'<li><strong>Unarmored ({pct_of("ACH_NO_EQUIP_CLEAR")}):</strong> Unequip every item in your Bag in town, keep your permanent Skill Trees and Soul Engraving active, and run World 1 Normal.</li>'
                f'<li><strong>Last Breath ({pct_of("ACH_H_LAST_BREATH")}) &amp; By a Hair ({pct_of("ACH_LOW_HP_CLEAR")}):</strong> Defeating the final boss at 5% HP or lower clears both in a single run. Watch the 5-minute boss timer and avoid picking up stray Healing Orbs before the killing blow.</li>'
                f'<li><strong>Overreach ({pct_of("ACH_H_SUMMON_BLOCKED")}):</strong> Summon a Mini-Boss at one Seal, leave it alive, then touch another Mini-Boss Seal on the same map.</li>'
                '<li><strong>Soul Monument vs. Steam Achievements:</strong> The village Soul Monument tracks 65 in-game objectives (Character, Challenge, and Collection) that pay Gold and Mini-Boss Souls; Steam tracks the '
                f'{total} achievements listed above. Check the {ext_link(STORE, "Steam store page")} for live Steam profile tracking.</li>'
                '</ul>'
            ),
        ],
    }


def _platforms_page(media, ach_data):
    ach_total = len(ach_data['items'])
    first_table = (
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Revenant Survivors platform and edition summary">'
        '<table><thead><tr><th scope="col">Platform / Edition</th><th scope="col">Status</th>'
        '<th scope="col">Base Price (USD)</th><th scope="col">Co-op / Online</th><th scope="col">Notes</th></tr></thead>'
        '<tbody>'
        f'<tr><td><strong>PC (Steam Early Access)</strong></td><td>Available (Nov 9, 2026)</td><td>$11.99</td><td>Single-player only</td><td>Steam Cloud, {ach_total} Achievements, Full Controller Support, Family Sharing</td></tr>'
        '<tr><td><strong>PC (Steam Free Demo)</strong></td><td>Available (Sep 4, 2026)</td><td>Free</td><td>Single-player only</td><td>Separate Steam listing; <a href="/revenant-survivors/demo-save-transfer/">save carries into Early Access</a></td></tr>'
        '<tr><td><strong>Steam Deck (SteamOS)</strong></td><td>Developer-tested playable (build 0.2.9)</td><td>Included with Steam</td><td>Single-player only</td><td>Nov 2, 2026 dev test (LCD 512 GB, 60 Hz, FSR off): 60 FPS typical, 38–49 FPS crowded; no Valve badge yet</td></tr>'
        '<tr><td><strong>PS5 / Xbox / Switch</strong></td><td>Not announced as of Dec 25, 2026</td><td>N/A</td><td>N/A</td><td>No console release date or store page confirmed by Mongma Studio</td></tr>'
        '<tr><td><strong>Multiplayer / Online Co-op</strong></td><td>Not supported</td><td>N/A</td><td>None</td><td>Strictly single-player horde-survival roguelite</td></tr>'
        '</tbody></table></div>'
    )
    return {
        'slug': 'platforms-steam-deck',
        'format': 'platform',
        'checked': '25 December 2026',
        'patch': '0.6.5',
        'label': 'Platforms & Steam Deck',
        'title': 'Revenant Survivors Platforms, Steam Deck & Specs',
        'description': (
            'Check Revenant Survivors platforms, Steam Deck 0.2.9 dev test settings, PC specs, '
            'single-player co-op status, PS5 availability, Demo and DLC editions.'
        ),
        'answer': (
            'Revenant Survivors is a single-player PC game in Steam Early Access ($11.99 USD base price) with a separate free Steam Demo, and no PS5, Xbox, or Switch version announced as of 25 December 2026. '
            'In Mongma Studio’s 2 November 2026 Steam Deck LCD test (pre-launch Early Access build 0.2.9, 60 Hz, FSR off), combat ran at 60 FPS in typical scenes and 38–49 FPS in crowded encounters with no crashes; later updates (0.3.2–0.6.3) added further Deck optimizations.'
        ),
        'image': 'steam-pc-specs-en',
        'first_screen_html': first_table,
        'sections': [
            (
                'download',
                'How to download the free Demo or full game',
                '<p>Mongma Studio maintains two separate Steam store listings. Install the right listing for your goal, because Demo saves only transfer after you launch the full game on the PC holding the Demo data.</p>'
                '<ol>'
                f'<li><strong>Try for free first:</strong> Install the {ext_link(DEMO, "Revenant Survivors Free Demo on Steam")} to test combat, skill trees, and performance on your PC or Steam Deck.</li>'
                f'<li><strong>Buy Early Access:</strong> Purchase the {ext_link(STORE, "Revenant Survivors Early Access release on Steam")} ($11.99 USD base price; promotional discounts apply during Steam sales).</li>'
                '<li><strong>Moving from Demo to full game:</strong> Launch Early Access on the same PC before switching devices so local progress imports and uploads to Steam Cloud. Follow the <a href="/revenant-survivors/demo-save-transfer/">Demo save transfer guide</a>.</li>'
                '</ol>'
                + frame_img(media, 'steam-features-en', 'Steam English store feature list showing Single-player, Steam Achievements, Steam Cloud, Family Sharing and Full Controller Support', eager=True, compact=True)
            ),
            (
                'steam-deck',
                'Steam Deck developer test and recommended settings',
                '<p><strong>Valve verification status:</strong> Revenant Survivors has not yet received an official Steam Deck compatibility rating from Valve. '
                '<strong>Developer test scope:</strong> On 2 November 2026, Mongma Studio published hands-on measurements on a <strong>Steam Deck LCD (512 GB)</strong> running <strong>Early Access build 0.2.9</strong> (SteamOS 3.8.28, Proton 11.0-2, 60 FPS cap, 60 Hz display, FSR off):</p>'
                '<ul>'
                '<li><strong>Typical combat (build 0.2.9 test):</strong> 60 FPS.</li>'
                '<li><strong>Crowded encounters (build 0.2.9 test):</strong> 38–49 FPS, with no crashes or freezes observed during the tested sessions (developer note: scene sample, not a full-game guarantee).</li>'
                '<li><strong>In-game frame caps:</strong> 30, 40, 48, and 60 FPS; the Steam Deck build defaults to <strong>48 FPS</strong> (added in Update 0.2.9).</li>'
                '<li><strong>Subsequent Deck patches (0.3.2–0.6.3):</strong> Fixed UI clipping, white-block VFX, popup A-button misfires, and reduced shadow distance and off-screen hit effects on Deck.</li>'
                '</ul>'
                '<p><strong>Suggested Deck setup:</strong> Keep the in-game cap at <strong>40 FPS or 48 FPS</strong> for steadier frame pacing during late-world Omens, enable reduced damage numbers, and check the <a href="/revenant-survivors/controller-auto-attack/">controller and auto-attack guide</a> for gamepad bindings.</p>'
            ),
            (
                'pc-specs',
                'PC system requirements (Minimum vs. Recommended)',
                '<div class="table-wrap" tabindex="0" role="region" aria-label="Revenant Survivors PC system requirements">'
                '<table><thead><tr><th scope="col">Component</th><th scope="col">Minimum (30 FPS target)</th><th scope="col">Recommended (60 FPS target)</th></tr></thead>'
                '<tbody>'
                '<tr><td><strong>OS</strong></td><td>Windows 10 (64-bit)</td><td>Windows 10 / 11 (64-bit)</td></tr>'
                '<tr><td><strong>CPU</strong></td><td>AMD Ryzen 3 3100 / Intel Core i5-8400 (4+ cores)</td><td>AMD Ryzen 5 3600 / Intel Core i5-10400 (6+ cores)</td></tr>'
                '<tr><td><strong>Memory</strong></td><td>12 GB RAM</td><td>16 GB RAM</td></tr>'
                '<tr><td><strong>GPU</strong></td><td>NVIDIA GTX 1050 Ti (4 GB) / AMD RX 560 (4 GB)</td><td>NVIDIA GTX 1060 (6 GB) / AMD RX 580 (8 GB)</td></tr>'
                '<tr><td><strong>DirectX</strong></td><td>Version 11</td><td>Version 12</td></tr>'
                '<tr><td><strong>Storage</strong></td><td>8 GB available space</td><td>8 GB available space (SSD recommended for faster map loading)</td></tr>'
                '</tbody></table></div>'
                + frame_img(media, 'steam-pc-specs-en', 'Steam English store system requirements panel listing Minimum 30 FPS and Recommended 60 FPS hardware specs and Steam Deck FPS caps')
            ),
            (
                'editions',
                'Editions, Supporter Pack and bundles',
                '<p>All gameplay systems—all 3 characters, 7 worlds, Hard 0–10, and Mythic gear—are included in the base game. Optional DLC adds only cosmetics or music, and Steam bundles deduct items you already own:</p>'
                '<div class="table-wrap" tabindex="0" role="region" aria-label="Revenant Survivors editions and DLC">'
                '<table><thead><tr><th scope="col">Package</th><th scope="col">Base Price (USD)</th><th scope="col">What is included</th></tr></thead>'
                '<tbody>'
                '<tr><td><strong>Revenant Survivors (Base Game)</strong></td><td>$11.99</td><td>Full Early Access game (3 characters, 7 worlds — 35 map terrains in launch preview, 196 gear items)</td></tr>'
                '<tr><td><strong>Supporter Pack DLC</strong></td><td>$2.99</td><td>6 purely cosmetic character skins (2 per character); zero stat or progression bonuses</td></tr>'
                '<tr><td><strong>Official Soundtrack</strong></td><td>$2.99</td><td>15 tracks in MP3 and lossless FLAC</td></tr>'
                '<tr><td><strong>Game + Soundtrack / Complete Edition</strong></td><td>Bundle discount</td><td>Base game plus Soundtrack (or Soundtrack + Supporter Pack); skips already-owned items</td></tr>'
                '</tbody></table></div>'
                '<p>Supported interface languages (16 total): English, French, Italian, German, Spanish (Spain &amp; Latin America), Japanese, Korean, Polish, Russian, Simplified &amp; Traditional Chinese, Portuguese (Brazil), Thai, Turkish, and Ukrainian.</p>'
            ),
        ],
    }


def _beginners_page(media):
    first_steps = (
        '<ol class="rv-first-steps">'
        '<li><strong>Start in World 1 (Land of Forgotten Faith) with Dark Knight</strong> and turn on Auto-Attack in Settings so Basic Attack runs automatically while you focus on dodging red attack telegraphs.</li>'
        '<li><strong>Commit to 1–2 Specializations early:</strong> match your Basic Attack, Strike, and level-up cards to the same Specialization to trigger 10-, 20-, and 40-point milestones.</li>'
        '<li><strong>Summon Mini-Bosses on the field</strong> to claim and upgrade your Relic Weapon; clear them fast for higher time-attack reward grades.</li>'
        '<li><strong>Spend Wave Tokens (100 per visit) at Token Exchanges</strong> to force Specialization, Dominion, or Relic upgrades instead of holding tokens unused.</li>'
        '<li><strong>Unlock Dominions during runs</strong> through Journey of Evolution cards (every 5 levels starting at Lv. 5) and use Lock, Reroll, and Card Ban (Patch 0.6.5) to trim dead branches.</li>'
        '<li><strong>After every run, spend Gold and Souls in town</strong>—equip retained loot, upgrade in the Forge, invest Character &amp; Player Skill Tree nodes, and claim Soul Monument rewards before entering the next world.</li>'
        '</ol>'
    )
    return {
        'slug': 'beginners-guide',
        'format': 'beginner',
        'checked': '25 December 2026',
        'patch': '0.6.5',
        'label': 'Beginners guide',
        'title': 'Revenant Survivors Beginners Guide: Loop & Builds',
        'description': (
            'Start Revenant Survivors Patch 0.6.5 right: first 30 minutes, 6 Specializations, '
            '10/20/40 milestones, Token Exchange, and Journey of Evolution Card Ban.'
        ),
        'answer': (
            'Every run lasts 15 minutes on a large survival field followed by a 5-minute final boss fight. '
            'Follow the six steps below to stack one Specialization toward 40 points, claim a Relic Weapon from Mini-Bosses, and turn every run into permanent power.'
        ),
        'image': 'village-hub-yt',
        'first_screen_html': first_steps,
        'sections': [
            (
                'loop',
                'How a 15-minute run and 5-minute boss fight work',
                '<p>Revenant Survivors combines a 15-minute open-map survival phase with a dedicated final boss arena. '
                'Open the Full Map with <strong>Tab</strong> (or <strong>View</strong> on controller) to route between Mini-Boss summoning Seals, Token Exchanges, Stat Altars, Dominion Altars, and chests.</p>'
                '<ul>'
                '<li><strong>Omen waves:</strong> The HUD timer counts down to each Omen. Enemies turn red, grow larger, and gain permanent Health and Attack steps once an Omen finishes.</li>'
                '<li><strong>Mini-Boss Seals:</strong> Each map holds up to 8 knight Mini-Boss Seals summoned in ascending strength order. Defeating them awards Relic Weapons and upgrades, graded by kill speed.</li>'
                '<li><strong>Final boss 5-minute timer:</strong> Summoning the world’s final boss resets the clock to 5 minutes; normal enemies stop spawning, and running out of time counts as a defeat.</li>'
                '<li><strong>Level cap &amp; Lv. 11–30 scaling:</strong> Player level caps at 150 in Early Access. Since Patch 0.6.4, attacks, Dominions, and passives past Lv. 10 keep receiving smaller upgrades up to Lv. 30.</li>'
                '</ul>'
                + frame_img(media, 'village-hub-yt', 'Revenant Survivors village hub gameplay showing the glowing Skill Tree marker and central campfire between runs', eager=True)
                + frame_img(media, 'dark-knight-combat-hud', 'Dark Knight combat HUD showing the Omen countdown, Auto-Attack ON status, Dominion slots and Strike cooldown')
            ),
            (
                'specializations',
                'Stacking the 6 Specializations and building synergy',
                '<p>All Basic Attacks, Strikes, and Dominions belong to one of six color-coded Specializations: '
                '<strong>Wrath</strong>, <strong>Ruin</strong>, <strong>Obsession</strong>, <strong>Frenzy</strong>, <strong>Erosion</strong>, and <strong>Malice</strong>. '
                'Specialization Point bonuses trigger at <strong>10, 20, and 40 points</strong> rather than per single point, so spreading points evenly across four trees weakens your mid-run damage.</p>'
                '<ul>'
                '<li><strong>Check the Armory first:</strong> Since Patch 0.6.4, picking a Specialization in the Armory equips both its Basic Attack and Strike together, and both start at Lv. 1.</li>'
                '<li><strong>Check "Applies To" on cards:</strong> Passive and Evolution cards list up to 8 skills they actually affect. Skip cards that only buff a skill you do not own.</li>'
                '<li><strong>Card grades matter:</strong> Common (60%), Rare (85%), Epic (100%), and Legendary (150%) scale upgrade values directly, and Luck improves card grade odds.</li>'
                '</ul>'
                '<p>See the <a href="/revenant-survivors/characters/">Characters &amp; Specializations guide</a> for a full breakdown of all three heroes and Armory rules.</p>'
                + frame_img(media, 'armory-loadout-ui', 'Armory loadout screen displaying Basic Attack, Strike and four Dominion slots with Specialization stats')
            ),
            (
                'evolution-tokens',
                'Journey of Evolution, Card Ban and Token Exchange',
                '<p>Strong runs come from controlling your card pool rather than accepting random picks:</p>'
                '<ul>'
                '<li><strong>Journey of Evolution:</strong> Appears every 5 levels starting at Lv. 5 (plus bonus picks from the Tablet of Evolution at 1,000 and 5,000 cumulative kills). This is where you unlock and immediately equip new Dominions (Patch 0.6.4) and pick Lv. 5 / Lv. 10 Evolution upgrades.</li>'
                '<li><strong>Card Ban (Patch 0.6.5):</strong> You can ban unwanted cards directly inside Journey of Evolution (the final remaining upgrade branch for a Basic Attack or Strike cannot be banned). Banning a locked card refunds the Lock charge.</li>'
                '<li><strong>Token Exchange:</strong> Spend <strong>100 Wave Tokens</strong> on the field to buy a targeted Specialization, Dominion, or owned Relic upgrade. You can reroll its offers for 1 Mini-Boss Soul.</li>'
                '<li><strong>Max-level fallback:</strong> Once all choices in a pool run out, Alternate Rewards let you pick 1,000 Gold or 15% max-HP healing.</li>'
                '</ul>'
                + frame_img(media, 'relic-omen-combat', 'Combat scene with a Relic Weapon strike, active Omen timer and minimap markers showing object distances in meters')
            ),
            (
                'mistakes',
                'Five beginner mistakes to avoid',
                '<ol>'
                '<li><strong>Ignoring the minimap:</strong> Standing in one corner skips Mini-Boss Relics, Token Exchanges, and Stat Altars. Use Tab / View early and rotate clockwise across objectives.</li>'
                '<li><strong>Mixing unrelated Specializations:</strong> Pick one primary Specialization for your Armory loadout and feed it to 40 points before splashing secondary Dominions.</li>'
                '<li><strong>Forgetting town upgrades between worlds:</strong> Retained loot, the Forge, Character Skill Trees (84 nodes), Player Skill Tree (25 nodes), and Soul Monument rewards carry across runs. See <a href="/revenant-survivors/permanent-progression/">Permanent Progression</a>.</li>'
                '<li><strong>Dismantling good rolls by accident:</strong> Right-click keeper items to Lock them before using Dismantle All or Sell All in your Bag.</li>'
                '<li><strong>Farming World 1 forever:</strong> Since Patch 0.6.4, clear Worlds 1–7 in order to unlock Hard 0 everywhere, where Mythic gear and Mythic Essence actually drop. Check <a href="/revenant-survivors/worlds-bosses/">All 7 Worlds &amp; Bosses</a> and the '
                f'{ext_link(HUB, "official Steam announcements")} for patch updates.</li>'
                '</ol>'
            ),
        ],
    }


def _characters_page(media):
    first_table = (
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Revenant Survivors playable characters comparison">'
        '<table><thead><tr><th scope="col">Character</th><th scope="col">Weapon &amp; Role</th>'
        '<th scope="col">Kit Size</th><th scope="col">Unlock &amp; Boss Tie</th><th scope="col">Patch 0.6.4–0.6.5 Notes</th></tr></thead>'
        '<tbody>'
        f'<tr><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_DARKKNIGHT")}<div><strong>Dark Knight</strong></div></div></td>'
        '<td>Greatsword · Melee bruiser &amp; heavy AoE clears</td><td>6 Basic Attacks · 6 Strikes · 84-node tree</td>'
        '<td>Starter character (tied to Negrion, World 1 boss)</td><td>Base Health &amp; Defense buffed in Patch 0.6.4; safest first clear</td></tr>'
        f'<tr><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_BANSHEE")}<div><strong>Banshee</strong></div></div></td>'
        '<td>Bow · Ranged piercing &amp; fast repositioning</td><td>6 Basic Attacks · 6 Strikes · 84-node tree</td>'
        '<td>Unlocked via world progression &amp; boss usurpation (Nemera)</td><td>Auto-aim improved in 0.6.2; strong single-target boss kiting</td></tr>'
        f'<tr><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_WITCH")}<div><strong>Witch of the West</strong></div></div></td>'
        '<td>Spells · Wide AoE hordes &amp; minion scaling</td><td>6 Basic Attacks · 6 Strikes · 84-node tree</td>'
        '<td>Unlocked via world progression &amp; boss usurpation (Kalibra)</td><td>Obsession Strike minion count scales with Extra Projectiles (fixed in 0.6.3)</td></tr>'
        '</tbody></table></div>'
    )
    return {
        'slug': 'characters',
        'format': 'entry',
        'checked': '25 December 2026',
        'patch': '0.6.5',
        'label': 'Characters',
        'title': 'Revenant Survivors Characters & 6 Specializations',
        'description': (
            'Compare all 3 Revenant Survivors characters (Dark Knight, Banshee, Witch of the West), '
            '6 Specializations, Armory loadouts, Dominions, and Relic Weapons.'
        ),
        'answer': (
            'Revenant Survivors Early Access has 3 playable characters—Dark Knight, Banshee, and Witch of the West—each with 6 Basic Attacks, 6 Strikes, and an 84-node Character Skill Tree. '
            'All three share 20 Dominions, 6 Relic Weapons, 6 Specializations, and a 25-node Player Skill Tree.'
        ),
        'image': 'characters-showcase',
        'first_screen_html': first_table,
        'sections': [
            (
                'which-character',
                'Which character to play first (and how unlocks work)',
                '<p>Revenant Survivors is built around boss usurpation: you start with the Dark Knight, defeat major bosses across the 7 worlds, and claim their bodies and skills to expand your roster. '
                'Update 0.6.5 switched character unlock tooltips to clear <strong>world-based requirements</strong>, and update 0.6.4 increased catch-up XP so newly unlocked characters level faster.</p>'
                '<ul>'
                '<li><strong>Choose Dark Knight for your first Worlds 1–7 climb:</strong> Patch 0.6.4 raised Dark Knight’s base Health and Defense, making melee mistakes far more forgiving while learning boss telegraphs.</li>'
                '<li><strong>Choose Banshee for boss kiting:</strong> Bow attacks let you stay outside red boss circles while maintaining DPS on Mini-Boss time attacks.</li>'
                '<li><strong>Choose Witch of the West for dense swarm clears:</strong> Spell AoE and projectile-scaled minions shine once you have permanent Player Skill Tree and Forge stats behind you.</li>'
                '</ul>'
                '<p>Each character also has two dedicated Steam achievements (Normal clear + Hard Mode clear); filter them in the <a href="/revenant-survivors/achievements/?cat=characters">Achievements database</a>.</p>'
                + frame_img(media, 'characters-showcase', 'Three playable characters in Revenant Survivors combat: Dark Knight with greatsword, Banshee with bow, and Witch of the West casting spells', eager=True)
            ),
            (
                'six-specializations',
                'How the 6 Specializations and Armory work',
                '<p>Every Basic Attack, Strike, and Dominion aligns with one of six combat Specializations introduced in the specialization rework. '
                'The six names matching the current Mythic sets and skill trees are <strong>Wrath</strong>, <strong>Ruin</strong>, <strong>Obsession</strong>, <strong>Frenzy</strong>, <strong>Erosion</strong>, and <strong>Malice</strong>.</p>'
                '<div class="table-wrap" tabindex="0" role="region" aria-label="Six Specializations overview">'
                '<table><thead><tr><th scope="col">Specialization</th><th scope="col">Matching Mythic Set (0.6.3)</th><th scope="col">Confirmed Focus &amp; Notes</th></tr></thead>'
                '<tbody>'
                '<tr><td><strong>Wrath</strong></td><td>Wrath of the Forgotten Faith</td><td>All Damage milestone scaling (+5% / +10% / +20% at 10/20/40 pts); Wrath Relic Weapon buffed in 0.6.4</td></tr>'
                '<tr><td><strong>Ruin</strong></td><td>Ruin of Ashes</td><td>Multi-hit &amp; shockwave/crit-damage scaling (Ruinous Stomp, Rupturing Slash)</td></tr>'
                '<tr><td><strong>Obsession</strong></td><td>Obsession of the Fortress</td><td>Range milestone scaling (+15% / +30% / +60% at 10/20/40 pts); Witch Obsession Strike spawns projectile-scaled minions</td></tr>'
                '<tr><td><strong>Frenzy</strong></td><td>Frenzy of the Maze</td><td>High-tempo spinning &amp; clone attacks (Mad Waltz, Dance of Death)</td></tr>'
                '<tr><td><strong>Erosion</strong></td><td>Erosion of the Mire</td><td>Damage-over-time &amp; frequency scaling (Eroding Field, Eroding Abyss, Shadow Veil)</td></tr>'
                '<tr><td><strong>Malice</strong></td><td>Malice of the Prison</td><td>Projectile &amp; pierce-focused attacks (Storm of Judgment, Bloodstained Fang Relic)</td></tr>'
                '</tbody></table></div>'
                '<p><strong>Armory rule (Patch 0.6.4):</strong> Selecting a Specialization in the Armory automatically equips both its Basic Attack and its Strike. If you have unlocked either half, the Specialization counts as unlocked.</p>'
                + frame_img(media, 'armory-loadout-ui', 'In-game Armory showing Basic Attack, Strike and Dominion slots alongside Specialization damage and cooldown stats')
            ),
            (
                'dominions-relics',
                'Dominions (20) and Relic Weapons (6)',
                '<p>Beyond your Armory Basic Attack and Strike, two additional layers finish every build:</p>'
                '<ul>'
                '<li><strong>20 Dominions (auto-triggered skills):</strong> Since Patch 0.6.4, Dominions are no longer bought in the Armory—instead, you pick Dominion unlock cards inside <em>Journey of Evolution</em> during a run and equip them immediately. Each Dominion has 1 damage upgrade and 2 unique upgrades (plus Lv. 5 / Lv. 10 Evolutions and Lv. 11–30 scaling). Named Dominions in official patch notes include <em>Torrent Shot, Reaper’s Scythe, Sword of Light, Thunderbolt, Gale Spear, Abyssal Release, Shadow Veil, Flame Whirl, Dark Vortex, Blazing Waltz,</em> and <em>Comet</em>.</li>'
                '<li><strong>6 Relic Weapons (Path of Usurpation):</strong> Autonomous weapons earned and upgraded by defeating field Mini-Bosses. Relic level caps were removed in Patch 0.2.6, and choices were standardized into five clear upgrade paths in Patch 0.5.0. Confirmed Relics include <em>Bloodstained Fang</em> (Malice), <em>The Last Witness</em> (piercing tracker), <em>The King’s Wrath</em>, <em>The Unending Night</em>, and <em>The End</em>.</li>'
                '<li><strong>Critical &amp; Extra Trigger math:</strong> Both Dominions and Relic Weapons can critically hit. Extra Trigger Chance and Pierce Chance guarantee one extra activation per 100%, with any remainder rolled separately.</li>'
                '</ul>'
                '<p>For how to pair these kits with 3/6/9-piece Mythic gear and the 84-node Character Skill Trees, continue to <a href="/revenant-survivors/permanent-progression/">Equipment, Forge &amp; Skill Trees</a> or check '
                f'{ext_link(HUB, "Mongma Studio Steam announcements")} for balance changes.</p>'
            ),
        ],
    }


def _worlds_bosses_page(media, ach_data):
    by_api = {x['api_name']: x for x in ach_data['items']}
    def wpct(api):
        return f"{by_api[api]['percent']:.1f}%" if api in by_api else 'N/A'

    first_table = (
        '<div class="table-wrap" tabindex="0" role="region" aria-label="All 7 Revenant Survivors worlds in unlock order">'
        '<table><thead><tr><th scope="col">Order</th><th scope="col">World Name</th><th scope="col">Confirmed Boss / Notes</th>'
        '<th scope="col">Global Clear %</th><th scope="col">Hard Mode Mythic Loot</th></tr></thead>'
        '<tbody>'
        f'<tr><td><strong>World 1</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_FIRST_CLEAR")}<div><strong>Land of Forgotten Faith</strong></div></div></td>'
        f'<td>Final boss: Negrion (Dark Knight) · Mid-boss: Scythe Reaper</td><td>{wpct("ACH_FIRST_CLEAR")}</td><td>Drops its assigned Mythic set (check stage drop preview)</td></tr>'
        f'<tr><td><strong>World 2</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_ASHFIELD")}<div><strong>Ashen Battlefield</strong></div></div></td>'
        f'<td>Final boss: Seraphiel (Angel of Ruin) · Mid-boss: Ashen Charger</td><td>{wpct("ACH_CLEAR_ASHFIELD")}</td><td>Drops its assigned Mythic set</td></tr>'
        f'<tr><td><strong>World 3</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_FORTRESS")}<div><strong>Prison of Eternity</strong></div></div></td>'
        f'<td>Sequential world clear (5-minute final boss arena timer)</td><td>{wpct("ACH_CLEAR_FORTRESS")}</td><td>Drops its assigned Mythic set</td></tr>'
        f'<tr><td><strong>World 4</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_MAZE")}<div><strong>Corridor of Discord</strong></div></div></td>'
        f'<td>Sequential world clear (5-minute final boss arena timer)</td><td>{wpct("ACH_CLEAR_MAZE")}</td><td>Drops its assigned Mythic set</td></tr>'
        f'<tr><td><strong>World 5</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_SWAMP")}<div><strong>Swamp of Corruption</strong></div></div></td>'
        f'<td>Sequential world clear (5-minute final boss arena timer)</td><td>{wpct("ACH_CLEAR_SWAMP")}</td><td>Drops its assigned Mythic set</td></tr>'
        f'<tr><td><strong>World 6</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_PRISON")}<div><strong>Fortress of Bitter Cold</strong></div></div></td>'
        f'<td>World 6 final boss attacks adjusted in Patch 0.6.2 &amp; 0.6.5</td><td>{wpct("ACH_CLEAR_PRISON")}</td><td>Drops its assigned Mythic set</td></tr>'
        f'<tr><td><strong>World 7</strong></td><td><div class="rv-ach-cell">{ach_icon_html("ACH_CLEAR_SANCTUM")}<div><strong>Sanctum of the End</strong></div></div></td>'
        f'<td>Clearing World 7 unlocks <strong>Hard 0</strong> across all 7 worlds</td><td>{wpct("ACH_CLEAR_SANCTUM")}</td><td>Drops <strong>non-set Mythic gear</strong></td></tr>'
        '</tbody></table></div>'
    )
    return {
        'slug': 'worlds-bosses',
        'format': 'entry',
        'checked': '25 December 2026',
        'patch': '0.6.5',
        'label': 'Worlds & Bosses',
        'title': 'Revenant Survivors 7 Worlds, Bosses & Mythic Sets',
        'description': (
            'Full unlock order for all 7 Revenant Survivors worlds, final bosses, 8 Mini-Boss knights, '
            'battlefield events, 5-minute boss timer, and 6 Mythic sets.'
        ),
        'answer': (
            'Revenant Survivors Early Access features 7 sequential worlds (35 map terrains listed in the launch preview), 24 Mini-Bosses, 7 mid-bosses, and 7 final bosses. '
            'Clear Worlds 1 through 7 in order (Patch 0.6.4) to unlock Hard 0 in every world, then farm Worlds 1–6 for the 6 Mythic sets or World 7 for non-set Mythic pieces.'
        ),
        'image': 'worlds-late-game',
        'first_screen_html': first_table,
        'sections': [
            (
                'bosses-minibosses',
                'Final bosses, mid-bosses and the 8 Mini-Boss knights',
                '<p>Every run escalates through three distinct boss tiers:</p>'
                '<ul>'
                '<li><strong>Mini-Boss Seals (8 knight types per map from Patch 0.2.6; 24 Mini-Bosses across Early Access):</strong> Summon knights directly on the field in order from weakest to strongest (each Seal works once). Named knights in Patch 0.2.6 include <em>Vivian, Knight of Silence</em>; <em>Gareth, Knight of Blood</em>; <em>Pellinore, Knight of Twilight</em>; and <em>Gawain, Knight of Iron</em>. Killing a Mini-Boss within 45 seconds earns <em>One Swift Stroke</em>, and killing 6 in one run earns <em>Order Disbanded</em>.</li>'
                '<li><strong>Mid-Bosses (7 total):</strong> Spawn during the 15-minute survival map (including <em>Scythe Reaper</em> in World 1 and <em>Ashen Charger</em> in World 2). Since Patch 0.6.4, every mid-boss guarantees a gear drop and awards Boss Traits.</li>'
                '<li><strong>Final Bosses (7 total):</strong> Entering the boss portal starts a strict <strong>5-minute countdown</strong> with zero normal enemy spawns. Confirmed boss names from official announcements and Steam achievements include <em>Negrion</em> (World 1), <em>Seraphiel, Angel of Ruin</em> (World 2), plus <em>Nemera</em> (<em>Fall of Nemera</em>) and <em>Kalibra</em> (<em>Fall of Kalibra</em>). Patch 0.6.4 lowered Hard Mode final boss HP and Patch 0.6.5 rebalanced Worlds 5–7 elites and final bosses.</li>'
                '</ul>'
                + frame_img(media, 'worlds-late-game', 'Late-game world terrains in Revenant Survivors showing swamp, frozen stone bridge, and stained-glass sanctum arenas', eager=True)
            ),
            (
                'mythic-sets',
                'The 6 Mythic sets and stage drop previews',
                '<p>Major Update 0.6.3 added 86 Mythic items (196 items total) and six named Mythic sets with <strong>3-, 6-, and 9-piece bonuses</strong>:</p>'
                '<ul>'
                '<li><strong>Wrath of the Forgotten Faith</strong></li>'
                '<li><strong>Ruin of Ashes</strong></li>'
                '<li><strong>Obsession of the Fortress</strong></li>'
                '<li><strong>Frenzy of the Maze</strong></li>'
                '<li><strong>Erosion of the Mire</strong></li>'
                '<li><strong>Malice of the Prison</strong></li>'
                '</ul>'
                '<p>Each of Worlds 1–6 drops one dedicated Mythic set, while World 7 (Sanctum of the End) drops Mythic gear outside the six sets. '
                'Because update 0.6.3 removed old per-world equipment-slot weighting and sorted the <strong>stage selection gear-drop preview</strong> by rarity and slot, always verify your target set on the stage screen before launching a Hard Mode farm. '
                'See <a href="/revenant-survivors/hard-mode/#choose">which world to farm in Hard Mode</a> and <a href="/revenant-survivors/permanent-progression/#mythic">Mythic Forge options</a>.</p>'
                + frame_img(media, 'dominion-skills-combat', 'Battlefield combat with multiple active Dominion lightning and AoE skills against armored elites')
            ),
            (
                'field-objects',
                'Battlefield objects, Altars and Pouch of Desire',
                '<p>Exploring the map instead of camping pays off through interactive field events and rare spawns:</p>'
                '<div class="table-wrap" tabindex="0" role="region" aria-label="Battlefield interactive objects and rewards">'
                '<table><thead><tr><th scope="col">Object / Event</th><th scope="col">What happens when activated</th><th scope="col">Reward / Risk</th></tr></thead>'
                '<tbody>'
                '<tr><td><strong>Token Exchange</strong></td><td>Spend 100 Wave Tokens (reroll for 1 Mini-Boss Soul)</td><td>Targeted Specialization, Dominion, or owned Relic upgrade card</td></tr>'
                '<tr><td><strong>Wave of Frenzy</strong></td><td>Enemies glow pink and grow stronger for 30 seconds</td><td><strong>Double equipment drop rate</strong> during the 30s window</td></tr>'
                '<tr><td><strong>Demon’s Remnant</strong></td><td>Summons two purple decoys at your sides for 30 seconds</td><td>Pulls aggro off you so you can clear swarms or heal safely</td></tr>'
                '<tr><td><strong>Failed Negotiation (Necromancer)</strong></td><td>Summons a Necromancer that revives nearby enemies</td><td>Defeating the Necromancer drops level-up XP orbs</td></tr>'
                '<tr><td><strong>Stat &amp; Dominion Altars</strong></td><td>Direct stat boosts, HP sacrifices, or Dominion upgrades</td><td>Fast power spikes; counts toward the <em>Altar Pilgrim</em> achievement</td></tr>'
                '<tr><td><strong>Pouch of Desire</strong></td><td>Rare loot enemy (50% spawn chance per run)</td><td>Drops <strong>3,000 Gold</strong> on defeat</td></tr>'
                '</tbody></table></div>'
                '<p>Check every world and boss clear milestone in the <a href="/revenant-survivors/achievements/?cat=worlds">Achievements tracker</a> or review the '
                f'{ext_link(HUB, "official Steam patch notes")} for balance adjustments.</p>'
            ),
        ],
    }


def _legacy_updated_pages(media):
    """All 5 existing Revenant Survivors pages: TDK/URL/H1 protected (00 §5A), v3.20/v3.21 clean prose, <=2 external links."""
    return [
        {
            'slug': 'hard-mode',
            'format': 'other',
            'checked': '25 December 2026',
            'patch': '0.6.5',
            'label': 'Hard Mode',
            'title': 'Revenant Survivors Hard Mode: unlocks, Hard 0–10 and rewards',
            'description': 'How Hard Mode unlocks after World 7 since update 0.6.4, how Hard 0–10 progress across worlds, what each level drops and which world to farm for Mythic gear.',
            'answer': 'Clear Worlds 1–7 in order; beating World 7 (Sanctum of the End) unlocks Hard 0 in every world. Clearing any Hard level in any world unlocks the next level across all worlds up to Hard 10, raising currency bonuses and Mythic drop odds.',
            'image': 'boss',
            'sections': [
                (
                    'unlock',
                    'How worlds and Hard levels unlock',
                    '<div class="table-wrap" tabindex="0" role="region" aria-label="World and Hard level unlocks">'
                    '<table><thead><tr><th scope="col">You clear</th><th scope="col">You unlock</th></tr></thead>'
                    '<tbody>'
                    '<tr><td>Worlds 1–6 in order</td><td>The next world, rolling a random map terrain each run</td></tr>'
                    '<tr><td>World 7 (Sanctum of the End)</td><td>Hard 0 in every world</td></tr>'
                    '<tr><td>Hard N in any world</td><td>Hard N+1 in all worlds, up to Hard 10</td></tr>'
                    '</tbody></table></div>'
                    '<p>A notification appears in town whenever a new Hard level opens. Saves from before Patch 0.6.4 converted automatically, keeping unlocked worlds and Hard levels intact while mapping old Tier achievements to world clears. '
                    'See <a href="/revenant-survivors/worlds-bosses/">all 7 worlds in order</a> for each world name and boss.</p>'
                    + frame_img(media, 'boss', 'Boss arena fight showing radial red ground attack telegraphs during a high-difficulty encounter', eager=True)
                ),
                (
                    'rewards',
                    'What Hard Mode drops and the 8 Hard curses',
                    '<ul>'
                    '<li><strong>Mythic gear:</strong> The rarity above Legendary. Final bosses roll higher Mythic odds, high Hard levels guarantee a Mythic drop, and Magic Find raises your Mythic chance.</li>'
                    '<li><strong>Mythic Essence:</strong> Dropped by every Hard Mode enemy (with larger drops from final bosses) and spent on Mythic Forge options.</li>'
                    '<li><strong>Guaranteed mid-boss gear &amp; rarity scaling:</strong> Every mid-boss drops equipment, and higher Hard levels shift rarity rolls upward.</li>'
                    '<li><strong>Higher currency bonuses:</strong> Update 0.6.5 increased Hard Mode currency bonuses across the board.</li>'
                    '<li><strong>8 Hard-only curses:</strong> Closing Net, Elite Discipline, Parched Land, March of Despair, Lord’s Pact, Dying Wish, Mini-Boss Raid, and Lord’s Procession. Healing Orbs also restore less HP as Hard level rises, though Hard final bosses have lower HP than before 0.6.4.</li>'
                    '</ul>'
                ),
                (
                    'choose',
                    'Which world to farm',
                    '<ol>'
                    '<li><strong>Still climbing Worlds 1–7?</strong> Push straight to World 7 first—it is the sole gate to Hard 0, and later worlds drop stronger baseline loot.</li>'
                    '<li><strong>Hunting a specific Mythic set?</strong> Worlds 1–6 each drop one of the six Mythic sets (3-, 6-, and 9-piece bonuses); World 7 drops non-set Mythic items. Check the stage-select gear preview, then run that world at the highest Hard level you clear cleanly.</li>'
                    '<li><strong>Maximizing raw currency and Essence?</strong> At the same Hard level, difficulty and reward multipliers match across all 7 worlds, so farm whichever boss arena you clear fastest.</li>'
                    '</ol>'
                ),
                (
                    'history',
                    'Patch 0.6.3–0.6.5 progression changes',
                    '<p>Older guides written before November 16 describe Tiers 1–4 and a Hard Mode clear as the gate to World 5. '
                    'Patch 0.6.3 expanded Hard Mode to 11 levels (Hard 0–10), Patch 0.6.4 deleted Tiers and moved the Hard gate to World 7, and Patch 0.6.5 rebalanced Normal Mode Worlds 1–7 and raised Hard currency bonuses. '
                    'Track Hard Mode achievements in the <a href="/revenant-survivors/achievements/?cat=worlds">Achievements database</a> or check the '
                    f'{ext_link(HUB, "official Steam announcements")} for future Hard Mode updates.</p>'
                ),
            ],
        },
        {
            'slug': 'permanent-progression',
            'format': 'other',
            'checked': '25 December 2026',
            'patch': '0.6.5',
            'label': 'Equipment & progression',
            'title': 'Revenant Survivors permanent loot, upgrades and cosmetics',
            'description': 'Separate retained equipment, Forge and skill progression from appearance changes, and check how the launch Supporter Pack changes older cosmetic answers.',
            'answer': 'Retained equipment, Forge upgrades, 84-node Character Skill Trees, the 25-node Player Skill Tree, Soul Engraving, Armory unlocks, and Soul Monument rewards all carry between runs. Equipped gear does not change character appearance; visual skins come from the separate cosmetic Supporter Pack.',
            'image': 'mythic-gear-063',
            'sections': [
                (
                    'keep',
                    'Five permanent progression systems that carry over',
                    '<div class="table-wrap" tabindex="0" role="region" aria-label="Permanent progression systems in Revenant Survivors">'
                    '<table><thead><tr><th scope="col">System</th><th scope="col">Scope &amp; Cap</th><th scope="col">Currency / Unlock</th></tr></thead>'
                    '<tbody>'
                    '<tr><td><strong>Retained Equipment &amp; Forge</strong></td><td>196 total items (86 Mythic); enhance up to +5, Reroll, Dismantle, Move Option</td><td>Dominator’s Soul Essence, Mini-Boss Souls, Mythic Essence</td></tr>'
                    '<tr><td><strong>Character Skill Trees</strong></td><td>84 nodes per character (14 nodes × 6 Specializations)</td><td>1 Skill Point per character level</td></tr>'
                    '<tr><td><strong>Player Skill Tree</strong></td><td>25 account-wide shared nodes + milestone bar</td><td>Gold (account Skill Point purchases capped at 150)</td></tr>'
                    '<tr><td><strong>Soul Engraving</strong></td><td>7 core stats per character with no upgrade cap</td><td>Exchange 10 Seraphim’s Souls for 1 Engraving Stone</td></tr>'
                    '<tr><td><strong>Soul Monument &amp; Armory</strong></td><td>65 permanent objectives; Specialization Basic + Strike unlocks</td><td>World milestones, Gold &amp; Mini-Boss Soul rewards</td></tr>'
                    '</tbody></table></div>'
                    '<p>Update 0.6.5 switched unlock requirements for the Forge, Soul Engraving, and characters to sequential world-based milestones, so follow the world unlock prompt shown in your village.</p>'
                    + frame_img(media, 'player-skill-tree-ui', 'Shared 25-node Player Skill Tree interface in town showing milestone bonuses and Skill Point Gold purchase', eager=True)
                ),
                (
                    'prepare',
                    'Between-run town upgrade loop',
                    '<ol>'
                    '<li><strong>Sort and lock keeper gear:</strong> Open your Bag, compare affixes against your active Specialization, and right-click strong rolls to <strong>Lock</strong> them before bulk actions.</li>'
                    '<li><strong>Dismantle spares at the Forge:</strong> Dismantling returns Souls, Mythic Essence, and 100% of materials previously spent on enhancement—making early +5 upgrades safe to swap later.</li>'
                    '<li><strong>Spend Skill Points and Engraving Stones:</strong> Max one 14-node Specialization line on your main character tree first (also unlocking the <em>One True Path</em> achievement), then fill shared Player Tree economy and pickup nodes.</li>'
                    '<li><strong>Claim Soul Monument rewards:</strong> Claimable objectives float to the top of the list and inject Gold and Mini-Boss Souls immediately.</li>'
                    '</ol>'
                ),
                (
                    'mythic',
                    'Mythic gear, 6 sets and Forge reroll rules',
                    '<ul>'
                    '<li><strong>196 total gear items:</strong> Patch 0.6.3 added 86 Mythic pieces and 74 Mythic-exclusive options (131 gear options total).</li>'
                    '<li><strong>6 Mythic sets (3-, 6-, and 9-piece bonuses):</strong> <em>Wrath of the Forgotten Faith</em>, <em>Ruin of Ashes</em>, <em>Obsession of the Fortress</em>, <em>Frenzy of the Maze</em>, <em>Erosion of the Mire</em>, and <em>Malice of the Prison</em>. Worlds 1–6 drop one set each; World 7 drops non-set Mythics.</li>'
                    '<li><strong>Forge tabs:</strong> Use <strong>Reroll</strong> (lock preferred lines and reroll the rest—note Patch 0.6.5 makes repeated Mythic rerolls cost more each time), <strong>Dismantle</strong> (full enhancement refund + Souls + Mythic Essence), and <strong>Move Option</strong>.</li>'
                    '<li><strong>Armory &amp; Dominions (0.6.4):</strong> Picking a Specialization in the Armory equips both its Basic Attack and Strike. Dominions now unlock inside runs via Journey of Evolution cards, and past Armory Dominator’s Souls were refunded.</li>'
                    '</ul>'
                    '<p>See <a href="/revenant-survivors/hard-mode/#choose">Hard Mode farming</a> and <a href="/revenant-survivors/worlds-bosses/#mythic-sets">All 7 Worlds</a> to target your set.</p>'
                    + frame_img(media, 'mythic-gear-063', 'Update 0.6.3 Mythic gear showcase featuring greatsword, bow, armor, staff and ring from the 86 new items and 6 sets')
                ),
                (
                    'appearance',
                    'Gear appearance vs. the Supporter Pack',
                    '<p>Equipped weapons and armor change your stats only—they do not alter your character’s visual model. '
                    'To change character appearance, use the optional <strong>Supporter Pack DLC</strong> ($2.99 USD base price), which adds 2 purely cosmetic skins for each of the 3 characters (6 skins total) with zero stat or gameplay impact. '
                    'Switch skins on the character select screen with <strong>L2 / R2</strong> on controller. Check the '
                    f'{ext_link(STORE, "Steam store page")} for bundle pricing or compare editions on our <a href="/revenant-survivors/platforms-steam-deck/#editions">Platforms &amp; Editions page</a>.</p>'
                ),
            ],
        },
        {
            'slug': 'demo-save-transfer',
            'format': 'fix',
            'checked': '25 December 2026',
            'patch': '0.6.5',
            'label': 'Demo save transfer',
            'title': 'Revenant Survivors demo save transfer to Early Access',
            'description': 'Move demo progress into Revenant Survivors Early Access, check the first launch on the original PC, then sync the full-game save to another PC.',
            'answer': 'Demo progress transfers into Early Access automatically when you launch the full game first on the PC that still holds your local Demo save. Confirm the import, close the game, and wait for Steam Cloud to finish syncing before playing on a second PC.',
            'image': 'village-hub-yt',
            'first_screen_html': (
                '<ol class="rv-first-steps">'
                '<li>Install Early Access on the <strong>same PC</strong> where your Demo local save still exists.</li>'
                '<li>Launch the full game there first so it imports the local Demo save automatically.</li>'
                '<li>Verify your Skill Trees, Bag items, and unlocked worlds in town before starting a run.</li>'
                '<li>Close the full game normally and wait for Steam Cloud status to show <strong>Up to date</strong>.</li>'
                '<li>Only then sign into the same Steam account on a second PC or Steam Deck to continue.</li>'
                '</ol>'
            ),
            'sections': [
                (
                    'first-launch',
                    'First launch on your original Demo PC',
                    '<p>The Demo and Early Access use separate Steam app IDs (4693240 vs. 4617500), so Steam Cloud does not bridge them automatically across different machines. '
                    'The full game reads your local Demo progress on its first launch, writes a full-game save, and then uploads that full-game save to Steam Cloud.</p>'
                    '<p>Before closing the game, open your Character Skill Tree or Bag in town to confirm your retained items and levels carried over properly.</p>'
                    + frame_img(media, 'village-hub-yt', 'Revenant Survivors village hub where you can verify imported Skill Tree nodes and retained currency after launching Early Access', eager=True)
                ),
                (
                    'second-pc',
                    'Syncing to a second PC or Steam Deck',
                    '<p>Once the initial local import succeeds and Steam Cloud finishes uploading on the first PC:</p>'
                    '<ol>'
                    '<li>Sign into the same Steam account on your second PC or Steam Deck.</li>'
                    '<li>Confirm Steam Cloud is enabled for Revenant Survivors in Steam Properties on both devices.</li>'
                    '<li>Wait for the cloud sync icon to finish before pressing Play.</li>'
                    '</ol>'
                    '<p>If you plan to play on handheld, see our <a href="/revenant-survivors/platforms-steam-deck/#steam-deck">Steam Deck performance guide</a> for recommended frame caps.</p>'
                ),
                (
                    'missing',
                    'If imported progress is missing',
                    '<ol>'
                    '<li><strong>Check all 3 save profiles:</strong> Patch 0.6.3 added up to 3 independent save profiles. Open the profile selector and make sure you are not viewing an empty slot.</li>'
                    '<li><strong>Return to the original Demo PC:</strong> If you launched Early Access on a new machine first, exit and launch Early Access on the PC that holds the original Demo files.</li>'
                    '<li><strong>Verify Steam Cloud status on both devices:</strong> Resolve any Steam Cloud sync conflict prompt by choosing the newer imported save.</li>'
                    '<li><strong>Report failed imports directly:</strong> If the import still fails, capture a screenshot of your town progress screen, note your installed version and which PC ran first, and post in '
                    f'{ext_link(DISCUSSIONS, "Revenant Survivors Steam Discussions")}. Do not share account passwords in public posts.</li>'
                    '</ol>'
                    '<p>If the game freezes during village transitions rather than losing progress, follow the <a href="/revenant-survivors/stuck-after-run/">Stuck After a Run fixes</a>.</p>'
                ),
            ],
        },
        {
            'slug': 'controller-auto-attack',
            'format': 'fix',
            'checked': '25 December 2026',
            'patch': '0.6.5',
            'label': 'Controller help',
            'title': 'Revenant Survivors controller and auto-attack checks',
            'description': 'Check Basic Attack and Strike automation, distinguish old playtest controller reports from the current release, and report unresolved input symptoms.',
            'answer': 'Open Settings first to check whether Auto-Attack automates Basic Attack plus Strike or Basic Attack alone. Revenant Survivors supports Full Controller Support (Xbox, PlayStation, Switch, and Steam Deck prompts via Steam Input) plus updated 0.6.3 gear and Forge navigation.',
            'image': 'dark-knight-combat-hud',
            'first_screen_html': (
                '<ol class="rv-first-steps">'
                '<li>Open <strong>Settings</strong> and check the Auto-Attack mode: choose Basic Attack + Strike automation, or Basic Attack only with manual Strike.</li>'
                '<li>Confirm your change on the Settings confirmation prompt, then test Basic Attack and Strike separately in combat.</li>'
                '<li>Update to Patch 0.6.3 or later so Forge, Bag, Storage, and level-up card navigation include the latest gamepad fixes.</li>'
                '<li>Verify Steam Input is enabled if controller prompts or triggers fail to register on Xbox, PlayStation, or Steam Deck.</li>'
                '</ol>'
            ),
            'sections': [
                (
                    'mode',
                    'Auto-attack modes and manual aiming',
                    '<p>Two separate Auto-Attack presets control combat automation: one automates both <strong>Basic Attack and Strike</strong>, while the other automates <strong>Basic Attack only</strong> and leaves Strike on manual trigger input. '
                    'If your character fires basic attacks automatically but never triggers Strike, switch presets in Settings.</p>'
                    '<p>Manual aiming with the right stick or mouse overrides the Closest Enemy target for Dominions as well (fixed in Patch 0.2.2), so you can steer burst skills toward elites or bosses without turning Auto-Attack off.</p>'
                    + frame_img(media, 'dark-knight-combat-hud', 'In-game combat HUD displaying the active Auto-Attack ON indicator beside the health orb and skill bar', eager=True)
                    + frame_img(media, 'controls', 'Level-up choice screen displaying three upgrade cards with Reroll, Lock and Ban controls')
                ),
                (
                    'keybinds',
                    'Full controller and keyboard shortcut reference (0.2.9–0.6.5)',
                    '<p>Early Access supports automatic Xbox, PlayStation, Switch, and Steam Deck button icons through Steam Input:</p>'
                    '<div class="table-wrap" tabindex="0" role="region" aria-label="Revenant Survivors controller and keyboard shortcuts">'
                    '<table><thead><tr><th scope="col">Action</th><th scope="col">Controller</th><th scope="col">Keyboard / Mouse</th></tr></thead>'
                    '<tbody>'
                    '<tr><td><strong>Full Map</strong></td><td>View button</td><td>Tab</td></tr>'
                    '<tr><td><strong>Overview / Leaderboard</strong></td><td>Menu / Overview prompt</td><td>Q</td></tr>'
                    '<tr><td><strong>Card / Status Details</strong></td><td>Y (or Triangle)</td><td>Hover tooltip</td></tr>'
                    '<tr><td><strong>Continue on Results Screen</strong></td><td>X (or Square)</td><td>Click Continue</td></tr>'
                    '<tr><td><strong>Quick Menu Selection</strong></td><td>Point with Right Stick, release to confirm</td><td>Click / hotkeys</td></tr>'
                    '<tr><td><strong>Sort Storage / Drop Item</strong></td><td>R3 (sort Storage; drop item in Inventory)</td><td>Right-click menu</td></tr>'
                    '<tr><td><strong>Close Bag Item Menu / Tooltip</strong></td><td>B (closes only the popup since 0.6.3)</td><td>Esc / click outside</td></tr>'
                    '<tr><td><strong>Switch Worlds in Stage Select</strong></td><td>LB / RB</td><td>Click arrows</td></tr>'
                    '<tr><td><strong>Switch Character Skins</strong></td><td>L2 / R2 on Character Select</td><td>Click skin selector</td></tr>'
                    '<tr><td><strong>Field Object Choices</strong></td><td>D-Pad / Stick + A</td><td>Number keys 1–4</td></tr>'
                    '<tr><td><strong>Spend Skill Tree Points Fast</strong></td><td>Hold Learn / Specialization button</td><td>Hold click</td></tr>'
                    '</tbody></table></div>'
                ),
                (
                    'update-063',
                    'Controller fixes added in Updates 0.2.9–0.6.3',
                    '<ul>'
                    '<li><strong>Patch 0.6.3:</strong> Smoother controller navigation in gear menus and the Forge, R3 storage sorting, B closing only the Bag item menu, and 1–4 interaction hotkeys.</li>'
                    '<li><strong>Patch 0.4.0 &amp; 0.3.2:</strong> Fixed Steam Deck A-button double-confirming the first popup card, restored lost focus in empty Inventory/Forge windows, and added independent gamepad vibration vs. Screen Shake toggles.</li>'
                    '<li><strong>Patch 0.2.9:</strong> Added Steam Input support and matching Xbox/PlayStation/Switch/Deck prompts.</li>'
                    '</ul>'
                    '<p>Ignore older August playtest threads describing broken menus or missing portal prompts—those predate the Steam Input and 0.6.3 UI overhauls.</p>'
                ),
                (
                    'report',
                    'Reporting an unresolved controller issue',
                    '<p>If a specific input still fails on the current build, note the exact action that breaks (movement, aiming, Basic Attack, Strike, level-up selection, Forge, or portal interaction), your edition (Demo vs. Early Access), controller model, connection type, and Steam Input state, then submit it on '
                    f'{ext_link(DISCUSSIONS, "Steam Discussions")}. For handheld frame caps and performance, check <a href="/revenant-survivors/platforms-steam-deck/#steam-deck">Steam Deck settings</a>.</p>'
                ),
            ],
        },
        {
            'slug': 'stuck-after-run',
            'format': 'fix',
            'checked': '25 December 2026',
            'patch': '0.6.5',
            'label': 'Stuck after a run',
            'title': 'Revenant Survivors stuck after a run — reported fixes',
            'description': 'Match results-screen freezes and return-to-town crashes to the launch skin-DLC fix, the 0.6.2 hotfix recap and the older Bloodstained Fang Demo crash.',
            'answer': 'Update the edition you launched (Demo or Early Access) first, then match where the freeze occurs in the table below. Most post-run freezes were patched in the launch skin-DLC hotfix, Update 0.6.2, Demo 0.3.2, and Demo 0.3.1.',
            'image': 'horde-arena-combat',
            'first_screen_html': (
                '<ol class="rv-first-steps">'
                '<li>Verify in Steam that your installed edition (Early Access or Demo) is fully updated to the latest patch (0.6.5 for Early Access).</li>'
                '<li>Run <strong>Verify integrity of game files</strong> in Steam Properties if freezes persist across multiple runs.</li>'
                '<li>Note the exact stop point: before results, between results and village, after closing Settings, or during a Statue Altar choice.</li>'
                '<li>Match your stop point to the patched causes below before reporting a new bug with version and Relic details.</li>'
                '</ol>'
            ),
            'sections': [
                (
                    'match',
                    'Match the freeze or crash to a patched fix',
                    '<div class="table-wrap" tabindex="0" role="region" aria-label="Revenant Survivors transition freezes and fixes">'
                    '<table><thead><tr><th scope="col">Symptom &amp; Scope</th><th scope="col">Confirmed Cause / Patch</th><th scope="col">Next Action</th></tr></thead>'
                    '<tbody>'
                    '<tr><td><strong>Freeze on scene change (launch build)</strong></td><td>Linked to Supporter Pack skin-DLC loading; patched roughly one hour after launch.</td><td>Update Early Access to Patch 0.6.5 and retry.</td></tr>'
                    '<tr><td><strong>Loading stuck returning to village</strong></td><td>Fixed in a post-launch hotfix recapped in Update 0.6.2 (Nov 10, 2026).</td><td>Confirm your build is 0.6.2+ and verify files in Steam.</td></tr>'
                    '<tr><td><strong>Black screen starting a second run</strong></td><td>Fixed in Update 0.2.9 (also added loading images and town memory cleanup).</td><td>Update your build; restart Steam if an older Demo binary is cached.</td></tr>'
                    '<tr><td><strong>Frozen screen after closing Settings (audio plays)</strong></td><td>Recovery handling added in Update 0.3.2.</td><td>Update to current build; avoid rapid Esc double-taps on older builds.</td></tr>'
                    '<tr><td><strong>Crash after results with Bloodstained Fang</strong></td><td>Malice Relic crash fixed in Demo Hotfix 0.3.1.</td><td>Confirm Demo 0.3.1+ or switch to Early Access.</td></tr>'
                    '<tr><td><strong>Freeze at Statue Altar during level-up</strong></td><td>Simultaneous level-up + sacrifice popup freeze fixed in Patch 0.2.2.</td><td>Update build; finish level-up choices before interacting with Altars on older installs.</td></tr>'
                    '<tr><td><strong>Windows launch block / SmartScreen error</strong></td><td>OS security prompt or blocked executable on first launch.</td><td>Verify files in Steam and ensure antivirus/SmartScreen allows the Steam install folder.</td></tr>'
                    '</tbody></table></div>'
                    + frame_img(media, 'horde-arena-combat', 'Revenant Survivors arena combat before boss transition and post-run results screen', eager=True)
                ),
                (
                    'retry',
                    'Isolate recurring transition freezes',
                    '<ol>'
                    '<li>Confirm whether you launched the <strong>Demo</strong> (app 4693240) or <strong>Early Access</strong> (app 4617500) and record the version number on the title screen.</li>'
                    '<li>Check whether the stop is a frozen frame with audio still playing, an infinite loading spinner, or a full crash to desktop.</li>'
                    '<li>Note your character, equipped Relic Weapon, and whether Supporter Pack skins were equipped on that run.</li>'
                    '</ol>'
                    '<p>If your run finished normally but your Demo progress did not appear in town, follow the <a href="/revenant-survivors/demo-save-transfer/">Demo save transfer guide</a> instead.</p>'
                ),
                (
                    'persist',
                    'If an updated build still freezes',
                    '<p>Post the game edition, patch number, exact transition step, character, equipped Relics, and any error code in '
                    f'{ext_link(DISCUSSIONS, "Revenant Survivors Steam Discussions")} with a screenshot if available. '
                    'Specific Relic and DLC details let Mongma Studio reproduce transition bugs quickly—as happened with both the Bloodstained Fang crash and the launch skin-DLC freeze.</p>'
                ),
            ],
        },
    ]


def all_pages(ach_data=None, media=None):
    ach_data = ach_data if ach_data is not None else load_achievements()
    media = media if media is not None else load_media()
    return [
        _beginners_page(media),
        _platforms_page(media, ach_data),
        _characters_page(media),
        _worlds_bosses_page(media, ach_data),
        _achievements_page(ach_data),
        *_legacy_updated_pages(media),
    ]
