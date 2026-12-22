"""Warhammer Survivors buquan batch (2026-12-22, Steam Hotfix v3.0.2 & Dec 17 Holiday Post).

Creates 2 new guides driven by material query pack + fresh GSC / autocomplete gaps:
- /warhammer-survivors/updates/       (Live update status for "update today", Hotfix v3.0.2,
                                       Free Update 1 full roster/weapons, patch timeline & 2027 roadmap)
- /warhammer-survivors/majoris-boss/  (All 15:00 Majoris bosses + step-by-step Level <=20 build
                                       to unlock XIV - The Young Warrior)

Updates 11 existing pages in place (strictly preserving existing title, description, H1, canonical):
- /warhammer-survivors/evolutions/         (38 -> 43 searchable recipes with Free Update 1 companion passives)
- /warhammer-survivors/characters/         (Exact unlocks for 4 Free Update 1 champions + all 16 Paint Pots)
- /warhammer-survivors/maps/               (Free Update 1 rescues + Imperial Shipyard Lv60/anomalies + v3.0.2)
- /warhammer-survivors/bosses/             (Necropolis/Nagash 3-phase guide + v3.0.2 HP nerfs + link /majoris-boss/)
- /warhammer-survivors/tier-list/          (Free Update 1 weapons/champions + v3.0.2 Chainsword & Max Mahon)
- /warhammer-survivors/items/              (Free Update 1 evolution pairings + Warpstone Talisman & Oathstone)
- /warhammer-survivors/enhancements/       (Dec 17 2027 meta-progression/cost rebalance note + cross-links)
- /warhammer-survivors/achievements/       (v3.0.2 sync + cross-link /majoris-boss/)
- /warhammer-survivors/cross-save/         (January 2027 cross-save window + cross-link /updates/)
- /warhammer-survivors/zh/beginners-guide/ (Free Update 1 4 champions + 5 evolutions + v3.0.2 sync)
- /warhammer-survivors/                    (Hub 43-recipe count, Dec 17 balance targets, v3.0.2 status)
"""
from html import escape
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
A = '/assets/warhammer-survivors/'
UPDATED = '22 December 2026'
VERSION = 'Hotfix v3.0.2 (Steam)'
STEAM_NEWS = 'https://store.steampowered.com/news/app/3669620'

EXTRA_CSS = (
    '<style>'
    '.wh-callout{background:var(--plate,#17191c);border-left:3px solid var(--brass,#c99a45);padding:14px 16px;margin:16px 0}'
    '.wh-callout strong{color:var(--parch,#f2e8d5)}'
    '.wh-tag{display:inline-block;font-size:11px;letter-spacing:.08em;padding:2px 6px;border:1px solid;margin-left:6px;vertical-align:middle}'
    '.wh-40k{color:#e07a6a;border-color:#7b2b22}.wh-aos{color:#8ec5e0;border-color:#2c5a70}.wh-both{color:#d8c48a;border-color:#7d6938}'
    '</style>'
)


def ext(url, label):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def utag(u):
    if u == '40K':
        return '<span class="wh-tag wh-40k">40K</span>'
    if u == 'AoS':
        return '<span class="wh-tag wh-aos">AoS</span>'
    return '<span class="wh-tag wh-both">Both</span>'


# ---------------------------------------------------------------------------
# New Page 1: /warhammer-survivors/updates/
# ---------------------------------------------------------------------------
PATCH_TIMELINE = [
    ('17 Dec 2026', 'Holiday Dev Post', 'Steam / All',
     'Auroch Digital confirmed the team is winding down for the holiday break and outlined four 2027 balance priorities: meta-game enhancement costs/gold/chests, stage/wave/Extremis/weapon feel, Mortarion boss fight rebalance & bug fixes, plus Bloodwind Spoil difficulty and K9 Mechanical Bite changes.'),
    ('15 Dec 2026', 'Hotfix v3.0.2', 'Steam (console/mobile post-cert)',
     'Added Gallowdark enemy events, pause-menu map panning & character descriptions, dedicated rescue map icon, Paint Pot progress bars, self-destructing miniboss chests, Chainsword fixed left/right targeting, Beast of Nurgle & Malevolent Moon HP nerfs, Imperial Shipyard early miniboss HP increase, mobile tap-and-release level-ups, and fixes for Max Mahon, Marneus Calgar, Valius Paint Pot count, Bale Eye crash, out-of-bounds chests and Perils of the Warp 30-min softlock.'),
    ('9 Dec 2026', 'Free Update 1 (v3.0)', 'All platforms',
     'First major free content update: 4 new playable champions (Brother Vesparin, Inquisitor Greyfax, Kyrae, Lugash), 10 new weapons (5 base + 5 evolutions including Battle Horn -> Banner of Apotheosis) and 5 new Secrets incantation codes.'),
    ('1 Dec 2026', 'Hotfix v2.1.9', 'Steam (console/mobile post-cert)',
     'Fixed Skarbrand pathing, restored Ardcoat drops on the 40K Hobby Table, and resolved crashes on Under-Empire, The Twin-Tailed City, Purple Sun of Shyish and The Necroquake.'),
    ('25 Nov 2026', 'Hotfix v2.1.8', 'Steam (console/mobile post-cert)',
     'Widened Gallowdark corridors, buffed Boltgun (aim-assist), Meltagun, Emperor\'s Wrath, Assault Cannon, Strength and Reload; fixed green chests failing to evolve weapons; lowered early Death Guard/Tyranid/Ork enemy HP.'),
    ('11 Nov 2026', 'Hotfix v2.1.6', 'Steam',
     'Post-launch stability, localization and progression fixes immediately after the 10 November 2026 multi-platform release.'),
]

FU1_SUMMARY = [
    ('Brother Vesparin', '40K', 'Narthecium', 'Hourglass', 'Vivispectrum', 'Rescue on Desert Wasteland (40K)'),
    ('Inquisitor Greyfax', '40K', 'Condemnor', 'Magnet', 'Vortex Grenade', '8 Paint Pots (incl. Khorne Red & Thousand Sons Blue) + 3,000 coins'),
    ('Kyrae', 'AoS', 'Heartseeker Bow', 'Lightning Bolt', 'Blood Arrows', '8 Paint Pots (incl. Mechanicus Standard Grey & Coelia Greenshade) + 3,000 coins'),
    ('Lugash', 'AoS', 'War-Iron', 'Hourglass', 'Runic Power', 'Rescue on Gnarlwood (AoS)'),
    ('Universal AoS weapon', 'AoS', 'Battle Horn', "Bugman's Tankard", 'Banner of Apotheosis', 'Buy Barak-Nar Contract from Brokk Grungsson, then buy Battle Horn'),
]

ROADMAP_ROWS = [
    ('December 2026 (Live)', 'Free Update 1 & Hotfix v3.0.2', 'Live on Steam; console/mobile hotfix rolls out after platform certification. Team on holiday break from 17 December.'),
    ('January 2027', 'QoL, Cross-Save & Balance Wave', 'Scheduled cross-save rollout window alongside the first 2027 balance hotfixes (enhancement economy, Mortarion, Bloodwind Spoil, K9).'),
    ('Q1 2027', 'Free Content Drop', 'Next scheduled free content batch announced on the official post-launch roadmap.'),
    ('Q2 2027+', 'Major Expansion / DLC', 'Larger post-launch expansion planned after Q1 free updates and balance iterations.'),
]


def updates_body():
    patch_rows = ''.join(
        f'<tr><td><strong>{escape(dt)}</strong></td><td><strong>{escape(ver)}</strong></td><td>{escape(plat)}</td><td>{escape(note)}</td></tr>'
        for dt, ver, plat, note in PATCH_TIMELINE
    )
    fu1_rows = ''.join(
        f'<tr><td><strong>{escape(ch)}</strong>{utag(u)}</td><td>{escape(base)}</td><td>{escape(pas)}</td><td><strong>{escape(evo)}</strong></td><td>{escape(unl)}</td></tr>'
        for ch, u, base, pas, evo, unl in FU1_SUMMARY
    )
    rm_rows = ''.join(
        f'<tr><td><strong>{escape(win)}</strong></td><td><strong>{escape(item)}</strong></td><td>{escape(det)}</td></tr>'
        for win, item, det in ROADMAP_ROWS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · PATCH NOTES &amp; UPDATES</p>
<h1>Warhammer Survivors updates, patch notes &amp; 2027 roadmap</h1>
<div class="answer"><p><strong>Latest live build (checked {UPDATED}): Steam Hotfix v3.0.2 (15 December 2026) following Free Update 1 (9 December 2026).</strong> There is no new patch today—Auroch Digital announced on 17 December 2026 that the team is on holiday break and will return in January 2027 with cross-save, enhancement economy adjustments and Mortarion/Bloodwind Spoil balance updates.</p></div>
<p class="byline">Megabonk.org editors · Updated {UPDATED} · {VERSION}</p></header>
<nav class="toc" aria-label="On this page"><a href="#latest">Hotfix v3.0.2 notes</a><a href="#free-update-1">Free Update 1 content</a><a href="#roadmap-2027">2027 roadmap &amp; balance</a><a href="#history">Full patch history</a><a href="#faq">Update FAQ</a></nav>
<div class="article-layout"><article class="prose">
<section id="latest"><h2>Latest patch: Hotfix v3.0.2 (15 December 2026)</h2>
<p>Hotfix v3.0.2 shipped on Steam on 15 December 2026; PlayStation 5, Xbox, Nintendo Switch and mobile builds receive the same fixes once platform certification clears. Check the {ext(STEAM_NEWS, 'official Steam news hub')} for real-time hotfix drops.</p>
<ul>
<li><strong>Stage &amp; combat balance:</strong> <strong>Chainsword</strong> now always strikes both left and right of your champion regardless of facing direction; <strong>Gallowdark</strong> gained new enemy event moments; <strong>Beast of Nurgle</strong> and <strong>Malevolent Moon</strong> maximum HP was reduced; early miniboss HP on <strong>Imperial Shipyard</strong> increased slightly.</li>
<li><strong>Quality of life:</strong> Pause menu now lets you pan across the map and inspect your current champion description; captive rescues use a dedicated rescue icon instead of the older green <strong>?</strong>; Paint Pot objectives show progress bars; self-destructing minibosses now reliably drop chests.</li>
<li><strong>Mobile controls:</strong> Level-up selection switched to tap-and-release (or drag across cards before releasing) to prevent accidental upgrade picks on touchscreens.</li>
<li><strong>Bug fixes:</strong> Fixed <strong>Max Mahon’s</strong> +1% Strength/level scaling, <strong>Marneus Calgar</strong> spawning with an extra Chainsword, <strong>Valius’s</strong> Paint Pot count, <strong>Bale Eye</strong> weapon crashes, chests spawning out of bounds and the 30-minute <strong>Perils of the Warp</strong> softlock.</li>
</ul>
<figure><img src="{A}updates/free-update-1-greyfax-vortex.webp" width="960" height="540" alt="Inquisitor Greyfax firing the Vortex Grenade evolution inside Imperial Shipyard corridors in Warhammer Survivors Free Update 1" loading="eager" decoding="async"></figure>
</section>
<section id="free-update-1"><h2>Free Update 1: 4 champions &amp; 10 new weapons (9 December 2026)</h2>
<p>Free Update 1 is free across all platforms and raised the roster to <strong>44 champions</strong> and <strong>43 weapon evolutions</strong>. Use the table below to plan your unlocks, or search every pairing in our <a href="/warhammer-survivors/evolutions/">all 43 weapon evolutions list</a> and <a href="/warhammer-survivors/characters/">all champions &amp; Paint Pots guide</a>.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Free Update 1 champions, weapons and evolution recipes, scroll horizontally"><table><thead><tr><th>Champion / Source</th><th>Base weapon</th><th>Companion passive</th><th>Evolution</th><th>How to unlock</th></tr></thead><tbody>{fu1_rows}</tbody></table></div>
<figure><img src="{A}updates/free-update-1-lugash-runic.webp" width="960" height="540" alt="Lugash casting Runic Power vertical rune strikes against Chaos enemies in Age of Sigmar" loading="lazy" decoding="async"></figure>
<p>Free Update 1 also added five new incantations (<code>primehelix</code>, <code>eyeofnight</code>, <code>terrancrusade</code>, <code>barazakdum</code>, <code>bloodstalker</code>) to the <a href="/warhammer-survivors/secrets/">137-code Secrets menu tool</a>.</p>
</section>
<section id="roadmap-2027"><h2>2027 roadmap &amp; confirmed balance targets</h2>
<p>In the 17 December 2026 <em>Happy holidays!</em> developer update, Auroch Digital confirmed four concrete gameplay areas targeted for 2027 patches:</p>
<ol>
<li><strong>Meta-game economy:</strong> Reviewing <a href="/warhammer-survivors/enhancements/">Enhancement costs</a>, gold acquisition rates and treasure chest rewards.</li>
<li><strong>Stages, waves &amp; weapons:</strong> Re-evaluating every stage, enemy wave, <a href="/warhammer-survivors/bosses/">Extremis boss</a> and underperforming weapon to smooth out progression spikes.</li>
<li><strong>Mortarion boss fight:</strong> Rebalancing and bug-fixing the 40K final encounter on Perils of the Warp.</li>
<li><strong>Specific pain points:</strong> Adjusting <strong>Bloodwind Spoil</strong> difficulty and revisiting <strong>K9 Mastiff’s Mechanical Bite</strong> mechanics.</li>
</ol>
<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer Survivors 2026 to 2027 roadmap milestones, scroll horizontally"><table><thead><tr><th>Window</th><th>Milestone</th><th>Current status</th></tr></thead><tbody>{rm_rows}</tbody></table></div>
<p>Waiting to move your save across PC, console or mobile? Track platform transfer status on our <a href="/warhammer-survivors/cross-save/">cross-save guide</a>.</p>
</section>
<section id="history"><h2>Full patch history (Launch to Hotfix v3.0.2)</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Chronological Warhammer Survivors patch notes history, scroll horizontally"><table><thead><tr><th>Date</th><th>Patch</th><th>Platforms</th><th>Key changes</th></tr></thead><tbody>{patch_rows}</tbody></table></div>
</section>
<section id="faq"><h2>Update FAQ</h2>
<details class="help-item faq-item"><summary>Is there a Warhammer Survivors update today?</summary><p class="help-body">As of {UPDATED}, the latest live patch is Steam Hotfix v3.0.2 (released 15 December 2026) after Free Update 1 (9 December 2026). The developers announced their holiday break on 17 December 2026, with the next updates resuming in January 2027.</p></details>
<details class="help-item faq-item"><summary>Why is my console or mobile version behind Steam v3.0.2?</summary><p class="help-body">Free Update 1 launched across platforms on 9 December 2026, while smaller Steam hotfixes such as v3.0.2 arrive on PS5, Xbox, Nintendo Switch and iOS/Android after each storefront finishes certification.</p></details>
<details class="help-item faq-item"><summary>Is Free Update 1 paid DLC?</summary><p class="help-body">No. Free Update 1 (4 champions and 10 weapons) is included free for all owners. A larger expansion is scheduled later in Q2 2027+.</p></details>
</section>
<p><a href="#guide">Back to top ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# New Page 2: /warhammer-survivors/majoris-boss/
# ---------------------------------------------------------------------------
MAJORIS_LIST = [
    ('Carnifex', '40K', 'Imperial Bastion (easiest for Level <=20)', '15:00',
     'Best target for XIV - The Young Warrior. Wide corridors and containers let you kite and zone it with Nuln Oil while dodging XP gems.'),
    ('Typhus', '40K', 'Gallowdark', '15:00',
     'Tighter hallways make dodging XP gems harder than Imperial Bastion; defeat to progress Gallowdark stage milestones.'),
    ('Grukk Face-Rippa', '40K', 'Ork Stronghold', '15:00',
     'Ork Warboss mid-run encounter; faster enemy waves than Imperial Bastion.'),
    ('Plague Furnace', 'AoS', 'The Twin-Tailed City (and related AoS stages)', '15:00',
     'Required kill for the Runelord Brass Paint Pot (defeat a Plague Furnace as Gotrek Gurnisson) and AoS stage progression.'),
]


def majoris_body():
    m_rows = ''.join(
        f'<tr><td><strong>{escape(boss)}</strong>{utag(u)}</td><td>{escape(stage)}</td><td>{escape(ts)}</td><td>{escape(note)}</td></tr>'
        for boss, u, stage, ts, note in MAJORIS_LIST
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · BOSS &amp; OBJECTIVE GUIDE</p>
<h1>Warhammer Survivors Majoris boss guide (Level 20)</h1>
<div class="answer"><p><strong>Majoris bosses spawn at 15:00 (Carnifex on Imperial Bastion, Plague Furnace in AoS) and scale HP with your level.</strong> To beat one at <strong>Level 20 or lower</strong> for <em>XIV — The Young Warrior</em>, refund <strong>Aura, Veterancy, Bait and Corruption</strong>, run <strong>Imperial Bastion</strong> (Normal), level <strong>Nuln Oil</strong>, stop collecting XP around Level 8–15, and melt the 15:00 Carnifex.</p></div>
<p class="byline">Megabonk.org editors · Updated {UPDATED} · {VERSION}</p></header>
<nav class="toc" aria-label="On this page"><a href="#what-is-majoris">What is a Majoris boss?</a><a href="#level-20-setup">Level 20 or lower setup</a><a href="#step-by-step">0:00 to 15:00 route</a><a href="#mistakes">Common traps</a><a href="#faq">Majoris FAQ</a></nav>
<div class="article-layout"><article class="prose">
<section id="what-is-majoris"><h2>What is a Majoris boss? (15:00 vs 25:00 Extremis)</h2>
<p>Do not confuse <strong>Majoris bosses</strong> with the 25:00 <a href="/warhammer-survivors/bosses/">Extremis bosses</a>:</p>
<ul>
<li><strong>Majoris bosses (15:00):</strong> Heavy mid-run bosses that take damage from <em>any</em> weapon and scale their maximum health directly with your current character level. Beating a stage’s Majoris boss unlocks <strong>\'Eavy Metal</strong> mode for that stage, and defeating any Majoris boss at <strong>Level 20 or lower</strong> unlocks the 40K Emperor’s Tarot card <strong>XIV — The Young Warrior</strong>.</li>
<li><strong>Extremis bosses (25:00):</strong> End-of-stage bosses (Norn Emissary, Great Unclean One, Ghazghkull, Vizzik Skour, Skarbrand, Trugg) that only take damage from one specific evolved counter weapon.</li>
</ul>
<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer Survivors 15-minute Majoris bosses table, scroll horizontally"><table><thead><tr><th>Majoris boss</th><th>Stage</th><th>Spawn time</th><th>Strategy &amp; milestone notes</th></tr></thead><tbody>{m_rows}</tbody></table></div>
</section>
<section id="level-20-setup"><h2>Best setup to defeat a Majoris boss at Level 20 or lower</h2>
<p>Because Majoris boss HP scales down with your level, staying at Level 8–15 makes the 15:00 Carnifex die in seconds—even with a single high-DPS weapon. Use free <strong>Refund All</strong> in <a href="/warhammer-survivors/enhancements/">Enhancements</a> before the run:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Enhancement and loadout checklist for Level 20 Majoris kill, scroll horizontally"><table><thead><tr><th>Setting</th><th>What to choose</th><th>Why it matters</th></tr></thead><tbody>
<tr><td><strong>Turn OFF / Refund</strong></td><td><strong>Aura</strong>, <strong>Veterancy</strong>, <strong>Bait</strong>, <strong>Corruption</strong></td><td>Shrinks XP pickup radius, removes bonus XP gain and keeps enemy density low so stray gems do not force accidental level-ups.</td></tr>
<tr><td><strong>Keep MAXED</strong></td><td><strong>Attacks</strong>, <strong>Strength</strong>, <strong>Save</strong>, <strong>Reload</strong>, <strong>Redeployment</strong></td><td>Gives huge raw weapon damage and survivability at Level 1 without needing in-run XP levels.</td></tr>
<tr><td><strong>Stage &amp; Mode</strong></td><td><strong>Imperial Bastion</strong> (40K) · Normal mode</td><td>Turn off <strong>\'Eavy Metal</strong> and Fast Attack. Wide container lanes let you kite around XP piles cleanly.</td></tr>
<tr><td><strong>Carry weapon</strong></td><td><strong>Nuln Oil</strong> (or high-DPS starter + <strong>Seals</strong>)</td><td>Nuln Oil pools melt approaching Tyranids and the 15:00 Carnifex while you stay stationary or circle near a container away from gem drops.</td></tr>
<tr><td><strong>Bit Box Seals</strong></td><td>Blacklist Magnet &amp; filler weapons</td><td>Use unlocked <a href="/warhammer-survivors/items/#armoury-seal">Seal ranks</a> so your first 8–12 level-ups land straight into Nuln Oil / main damage.</td></tr>
</tbody></table></div>
</section>
<section id="step-by-step"><h2>Step-by-step route (0:00 to 15:00 on Imperial Bastion)</h2>
<ol>
<li><strong>0:00–3:00 (Reach Level 8–12 early):</strong> Grab only enough early XP gems to pick up <strong>Nuln Oil</strong> (or your single carry weapon) and invest a few ranks plus <strong>Gauntlet</strong> or <strong>Hourglass</strong>. Stop sweeping the floor as soon as you can comfortably clear basic waves.</li>
<li><strong>3:00–14:30 (Starve XP near cover):</strong> Hold position near Imperial Bastion’s shipping containers so enemies funnel into your Nuln Oil pools at a distance while their XP gems pile up outside your shrunk pickup radius. You can also pair this run with a <a href="/warhammer-survivors/tips/#tricky-objectives">single-weapon Purity Seal</a> attempt if you skip extra weapons.</li>
<li><strong>Never touch floor Magnets:</strong> Walk wide around any magnet pickup—one magnet at minute 12 will pull every gem on the map and rocket you straight past Level 20.</li>
<li><strong>15:00 (Burst Carnifex):</strong> When the Majoris Carnifex spawns at 15:00, kite it through overlapping Nuln Oil pools. At Level 8–15 its scaled HP pool melts quickly, unlocking <strong>XIV — The Young Warrior</strong> immediately on death.</li>
</ol>
<figure><img src="{A}bosses/majoris-level8-nuln-oil.webp" width="960" height="540" alt="Warhammer Survivors gameplay at 13:50 staying at Level 8 on Imperial Bastion using Nuln Oil near shipping containers before the 15:00 Majoris boss" loading="eager" decoding="async"></figure>
<figure><img src="{A}objectives.webp" width="839" height="472" alt="Warhammer Survivors Objectives menu where milestone unlocks such as XIV The Young Warrior are tracked" loading="lazy" decoding="async"></figure>
</section>
<section id="mistakes"><h2>Four traps that ruin Level 20 Majoris runs</h2>
<ul>
<li><strong>Leaving Aura or Veterancy active:</strong> Even a moderate Aura rank sucks nearby XP crystals through containers while you dodge elites.</li>
<li><strong>Equipping XP-pulling Tarot cards or champions:</strong> Check your active Tarot cards and champion passive before starting; skip anything that vacuums drops or grants automatic level-ups.</li>
<li><strong>Opening every chest recklessly:</strong> Boss/elite chests upgrade weapons without always forcing a level-up, which is useful—just do not walk through a dense gem pile to reach a distant chest when you are already Level 17+.</li>
<li><strong>Chasing evolutions when raw stats are enough:</strong> You do not need an evolved weapon to kill a Level 10–15 Carnifex; maxed meta <strong>Attacks + Strength + Save</strong> plus rank 5–8 Nuln Oil is plenty.</li>
</ul>
<p>Looking for all 51 achievements and the <strong>20 Secondary Strikes</strong> trick? Open our <a href="/warhammer-survivors/achievements/">achievements &amp; trophy guide →</a></p>
</section>
<section id="faq"><h2>Majoris boss FAQ</h2>
<details class="help-item faq-item"><summary>What time do Majoris bosses spawn in Warhammer Survivors?</summary><p class="help-body">Majoris stage bosses spawn at the 15:00 mark on standard stages (10 minutes before the 25:00 Extremis boss).</p></details>
<details class="help-item faq-item"><summary>Does a Majoris boss require a specific evolution weapon to damage?</summary><p class="help-body">No. Only 25:00 Extremis bosses require a specific counter evolution. Majoris bosses take damage from all normal and evolved weapons.</p></details>
<details class="help-item faq-item"><summary>What does defeating a Majoris boss at Level 20 or lower unlock?</summary><p class="help-body">It completes the objective that unlocks Emperor’s Tarot card XIV — The Young Warrior in Warhammer 40,000.</p></details>
</section>
<p><a href="#guide">Back to top ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# Updates to existing pages (strictly preserving title, description, H1, canonical)
# ---------------------------------------------------------------------------
FU1_RECIPE_ROWS = [
    ('narthecium', 'Narthecium', 'Hourglass', 'Vivispectrum', 'Warhammer 40,000'),
    ('condemnor', 'Condemnor (Condemnor Boltgun)', 'Magnet', 'Vortex Grenade', 'Warhammer 40,000'),
    ('heartseeker-bow', 'Heartseeker Bow', 'Lightning Bolt', 'Blood Arrows', 'Age of Sigmar'),
    ('war-iron', 'War-Iron', 'Hourglass', 'Runic Power', 'Age of Sigmar'),
    ('battle-horn', 'Battle Horn', "Bugman's Tankard", 'Banner of Apotheosis', 'Age of Sigmar'),
]


def update_evolutions():
    path = ROOT / 'warhammer-survivors/evolutions/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="narthecium"' in html:
        return

    new_rows = ''.join(
        f'<tr id="{rid}"><td>{escape(w)}</td><td>{escape(p)}</td><td>{escape(e)}</td><td>{escape(u)}</td></tr>'
        for rid, w, p, e, u in FU1_RECIPE_ROWS
    )
    html = html.replace('</tbody></table></div><noscript>', new_rows + '</tbody></table></div><noscript>', 1)
    html = html.replace('all 38 weapon + companion pairs', 'all 43 weapon + companion pairs (38 launch + 5 Free Update 1)')
    html = html.replace('38 recipes</p>', '43 recipes</p>')
    html = html.replace('Release version (10 November 2026).', 'Updated for Free Update 1 &amp; Hotfix v3.0.2 (43 recipes across both universes).')

    new_fu1 = (
        '<section id="free-update-1-weapons"><h2>Free Update 1: 5 new base weapons &amp; 5 evolutions (9 December 2026)</h2>'
        '<p>All five Free Update 1 evolutions are now included in the searchable 43-recipe table above and follow the standard max-weapon + companion passive + post-10:00 chest rule:</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Free Update 1 weapons, companion passives and evolutions"><table><thead><tr><th>Base weapon</th><th>Companion passive</th><th>Evolution</th><th>Champion / Unlock notes</th></tr></thead><tbody>'
        '<tr><td><strong>Narthecium</strong></td><td>Hourglass</td><td><strong>Vivispectrum</strong></td><td>Brother Vesparin (40K, rescue on Desert Wasteland) — heals, tags enemies and adds survivability</td></tr>'
        '<tr><td><strong>Condemnor</strong></td><td>Magnet</td><td><strong>Vortex Grenade</strong></td><td>Inquisitor Greyfax (40K, 8 Paint Pots) — pulls swarms into vortex AoE zones</td></tr>'
        '<tr><td><strong>Heartseeker Bow</strong></td><td>Lightning Bolt</td><td><strong>Blood Arrows</strong></td><td>Kyrae (AoS, 8 Paint Pots) — charges while stationary; evolved arrows rain down and inflict Bleeding/Crits</td></tr>'
        '<tr><td><strong>War-Iron</strong></td><td>Hourglass</td><td><strong>Runic Power</strong></td><td>Lugash (AoS, rescue on Gnarlwood) — wide vertical rune strikes above and below</td></tr>'
        '<tr><td><strong>Battle Horn</strong></td><td>Bugman\'s Tankard</td><td><strong>Banner of Apotheosis</strong></td><td>Age of Sigmar support weapon (buy Barak-Nar Contract from Brokk Grungsson, then buy Battle Horn) — heals, protects from debuffs and applies Vulnerable</td></tr>'
        '</tbody></table></div>'
        '<p>See every change in <a href="/warhammer-survivors/updates/">Free Update 1 &amp; Hotfix v3.0.2 patch notes →</a></p></section>'
    )
    html = re.sub(r'<section id="free-update-1-weapons">.*?</section>', new_fu1, html, count=1, flags=re.S)
    html = html.replace('<a href="#recipes">All 38 recipes</a>', '<a href="#recipes">All 43 recipes</a>')
    if '#recipe-query,#recipe-universe' not in html:
        html = html.replace('</head>', '<style>#recipe-query,#recipe-universe{border:1px solid #9e8858}</style></head>', 1)
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_characters():
    path = ROOT / 'warhammer-survivors/characters/index.html'
    html = path.read_text(encoding='utf8')
    if 'Khorne Red' in html:
        return

    new_fu1 = (
        '<section id="free-update-1"><h2>Free Update 1: 4 new playable champions (9 December 2026)</h2>'
        '<p>Free Update 1 raised the full roster to <strong>44 champions</strong> (23 in Warhammer 40,000 and 21 in Age of Sigmar). Two unlock via stage rescues and two via Paint Pot collections:</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Free Update 1 champions and exact unlock conditions, scroll horizontally"><table><thead><tr><th>Champion</th><th>Universe</th><th>How to unlock</th><th>Signature weapon &amp; evolution</th></tr></thead><tbody>'
        '<tr><td><strong>Brother Vesparin</strong> (Apothecary Gallan Vesparin)</td><td>Warhammer 40,000</td><td><strong>Rescue on Desert Wasteland:</strong> clear elites around the rescue icon on the pause map, walk up to rescue him and finish the run.</td><td><strong>Narthecium</strong> + Hourglass → <strong>Vivispectrum</strong></td></tr>'
        '<tr><td><strong>Inquisitor Katarinya Greyfax</strong></td><td>Warhammer 40,000</td><td><strong>Paint Pots (8 required):</strong> collect 6 core Paint Pots plus <strong>Khorne Red</strong> and <strong>Thousand Sons Blue</strong>, then buy for 3,000 coins in Character Select.</td><td><strong>Condemnor</strong> + Magnet → <strong>Vortex Grenade</strong></td></tr>'
        '<tr><td><strong>Kyrae</strong></td><td>Age of Sigmar</td><td><strong>Paint Pots (8 required):</strong> collect 6 core Paint Pots plus <strong>Mechanicus Standard Grey</strong> and <strong>Coelia Greenshade</strong>, then buy for 3,000 coins in Character Select.</td><td><strong>Heartseeker Bow</strong> + Lightning Bolt → <strong>Blood Arrows</strong></td></tr>'
        '<tr><td><strong>Lugash</strong></td><td>Age of Sigmar</td><td><strong>Rescue on Gnarlwood:</strong> clear elites around his rescue icon on the pause map, reach him and finish the run (base 1,000 coins if prompted at Character Select).</td><td><strong>War-Iron</strong> + Hourglass → <strong>Runic Power</strong></td></tr>'
        '</tbody></table></div>'
        f'<figure><img src="{A}updates/free-update-1-vesparin-narthecium.webp" width="960" height="540" alt="Brother Vesparin Apothecary Biologis surrounded by Tyranids in Warhammer Survivors Free Update 1" loading="lazy" decoding="async"></figure>'
        '<p>Check all 5 new recipes in our <a href="/warhammer-survivors/evolutions/#free-update-1-weapons">43 weapon evolutions list</a> or view the full <a href="/warhammer-survivors/updates/">Free Update 1 &amp; Hotfix v3.0.2 patch notes</a>.</p></section>'
    )
    html = re.sub(r'<section id="free-update-1">.*?</section>', new_fu1, html, count=1, flags=re.S)

    extra_pots = (
        '<tr><td><strong>Carroburg Crimson</strong></td><td>Inflict the Bleeding status effect on 20,000 enemies</td></tr>'
        '<tr><td><strong>Coelia Greenshade</strong></td><td>Defeat 10,000 Daemon enemies across runs (required for Kyrae)</td></tr>'
        '<tr><td><strong>Khorne Red</strong></td><td>Defeat 10,000 enemies on Bloodwind Spoil (required for Inquisitor Greyfax)</td></tr>'
        '<tr><td><strong>Thousand Sons Blue</strong></td><td>Inflict 15,000 Warp damage across runs (required for Inquisitor Greyfax)</td></tr>'
    )
    html = html.replace(
        '<tr><td><strong>Runelord Brass</strong></td><td>Defeat a Plague Furnace as Gotrek Gurnisson</td></tr>',
        '<tr><td><strong>Runelord Brass</strong></td><td>Defeat a Plague Furnace as Gotrek Gurnisson</td></tr>' + extra_pots,
        1,
    )
    html = html.replace('All 38 weapon evolutions', 'All 43 weapon evolutions')
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_maps():
    path = ROOT / 'warhammer-survivors/maps/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="imperial-shipyard"' in html:
        return

    # Update Free Update 1 rescues on Desert Wasteland & Gnarlwood (escape() renders ' as &#x27;)
    old_dw = '<td><strong>Desert Wasteland</strong></td><td>Unlock &#x27;Eavy Metal mode on any stage</td><td>Norn Emissary</td><td>—</td><td>Auspex</td>'
    new_dw = '<td><strong>Desert Wasteland</strong></td><td>Unlock &#x27;Eavy Metal mode on any stage</td><td>Norn Emissary</td><td>Brother Vesparin (Free Update 1)</td><td>Auspex</td>'
    if old_dw not in html:
        raise RuntimeError('maps: Desert Wasteland row not matched')
    html = html.replace(old_dw, new_dw, 1)

    old_gn = '<td><strong>Gnarlwood</strong></td><td>Unlock &#x27;Eavy Metal mode on any stage</td><td>Trugg the Troggoth King</td><td>—</td><td>Arcanoscope, Eye of Tzeentch, Amberbone, Glimmering</td>'
    new_gn = '<td><strong>Gnarlwood</strong></td><td>Unlock &#x27;Eavy Metal mode on any stage</td><td>Trugg the Troggoth King</td><td>Lugash (Free Update 1)</td><td>Arcanoscope, Eye of Tzeentch, Amberbone, Glimmering</td>'
    if old_gn not in html:
        raise RuntimeError('maps: Gnarlwood row not matched')
    html = html.replace(old_gn, new_gn, 1)

    shipyard_sec = (
        '<section id="imperial-shipyard"><h2>Imperial Shipyard map guide: how to survive &amp; hit Level 60</h2>'
        '<p><strong>Imperial Shipyard</strong> is the steepest mid-game wall in Warhammer 40,000 (and Hotfix v3.0.2 slightly raised its early miniboss HP). Remember that you only need to reach <strong>Level 60</strong> once on this stage to unlock <strong>Death World Invasion</strong>—even if you die afterward.</p>'
        '<ul>'
        '<li><strong>Best champions &amp; evolutions:</strong> <strong>Saint Celestine</strong> (Ardent Blade + maxed Tactical Rock → Weapon of the Matriarch, which also counters Great Unclean One at 25:00), <strong>Knight-Commander Pask</strong> or <strong>Chief Librarian Mephiston</strong> for tight-corridor crowd control.</li>'
        '<li><strong>Use teleporters and elevators as emergency escapes only:</strong> The Shipyard’s north-east teleporter leads to <strong>Saint Celestine’s</strong> rescue, and elevators let you escape corner traps—but spamming teleporters can stall boss pathing and reduce elite chest drops.</li>'
        '<li><strong>Avoid hidden scaling traps:</strong> Skip Tarot cards that ramp <strong>Corruption</strong> aggressively when you are only pushing Level 60, and avoid burning/speed-boosting combinations that rush Death Guard and Beasts of Nurgle into your kiting lanes.</li>'
        '<li><strong>Stage checklist:</strong> Grab <strong>The Emperor’s Tarot</strong>, <strong>Maelstrom Key</strong>, <strong>Astropathic Relay</strong> and hidden <strong>Tactical Rock</strong> (reveal with Auspex) while hugging unpathable walls to funnel waves into piercing AoE fire.</li>'
        '</ul>'
        f'<figure><img src="{A}updates/free-update-1-greyfax-vortex.webp" width="960" height="540" alt="Combat inside the narrow metal corridors of Imperial Shipyard in Warhammer Survivors" loading="lazy" decoding="async"></figure>'
        '<p><strong>v3.0.2 &amp; 2027 stage notes:</strong> Steam Hotfix v3.0.2 added new enemy event moments in <strong>Gallowdark</strong>, pause-map panning and a dedicated rescue icon; Auroch Digital also confirmed <strong>Bloodwind Spoil</strong> difficulty is scheduled for tuning in 2027 (<a href="/warhammer-survivors/updates/">full patch notes →</a>).</p>'
        '</section>'
    )
    html = html.replace('<p><a href="#guide">Back to top', shipyard_sec + '<p><a href="#guide">Back to top', 1)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#k40">40K stages</a><a href="#aos">AoS stages</a><a href="#tips">Unlock tips</a><a href="#eavy-metal">\'Eavy Metal</a><a href="#locations">Map locations</a><a href="#imperial-shipyard">Imperial Shipyard</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_bosses():
    path = ROOT / 'warhammer-survivors/bosses/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="necropolis"' in html:
        return

    necropolis_sec = (
        '<section id="necropolis"><h2>How to beat Necropolis &amp; Nagash (3-phase Age of Sigmar finale)</h2>'
        '<p><strong>Necropolis</strong> unlocks after defeating all three Age of Sigmar Extremis bosses (Vizzik Skour, Trugg, Skarbrand). Bring the <strong>Arcanoscope</strong> to collect the <strong>Warpstone Talisman</strong> relic on this stage (unlocks <strong>Grim Darkness Mode</strong>).</p>'
        '<ol>'
        '<li><strong>Phase 1 — Level up before pushing the boss bar:</strong> Walk right down the upper hallway to trigger Nagash’s dialogue. Nagash spawns skeletal waves and skulls that drop XP—fill and upgrade your weapon and passive slots (such as <strong>Lord-Commander Bastian Carthalos</strong> with evolved Stormcharged Warhammer) before pushing him to Phase 2, because XP generation slows sharply later in the encounter.</li>'
        '<li><strong>Phase 2 — Skeletal hands &amp; hazard weaves:</strong> Stay moving through safe corridors while dodging sweeping skeletal hands and dice/arena hazards; let persistent AoE weapons and passives chip Nagash down steadily.</li>'
        '<li><strong>Phase 3 — Scripted death ray &amp; Stormcast reinforcement:</strong> Near the end of the fight Nagash fires a scripted death-ray beam that knocks you down regardless of Redeployments. Do not quit—Stormcast Eternals reinforcements immediately revive you to finish him off.</li>'
        '</ol>'
        '<p><strong>Rewards:</strong> Defeating Nagash awards the <strong>Oathstone</strong> (unlocks <strong>Purity Mode</strong>), unlocks the <strong>Null Pendant</strong> passive progression and completes the <em>Bringing Order to Horror</em> achievement.</p>'
        '<p><strong>v3.0.2 &amp; 2027 boss notes:</strong> Hotfix v3.0.2 lowered max HP on <strong>Beast of Nurgle</strong> and <strong>Malevolent Moon</strong> and fixed the 30-minute <strong>Perils of the Warp</strong> softlock; Auroch Digital also confirmed a dedicated <strong>Mortarion rebalance &amp; bug-fix pass</strong> for 2027 (<a href="/warhammer-survivors/updates/">patch notes →</a>).</p>'
        '</section>'
    )
    html = html.replace('<section id="majoris">', necropolis_sec + '<section id="majoris">', 1)
    html = html.replace(
        'burst the 15:00 boss before leveling past 20.</li></ul></section>',
        'burst the 15:00 boss before leveling past 20.</li></ul><p><a href="/warhammer-survivors/majoris-boss/">Full Majoris boss list &amp; Level 20 or lower walkthrough →</a></p></section>',
        1,
    )
    html = html.replace('all 38 evolutions', 'all 43 evolutions')
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#list">All 6 Extremis</a><a href="#how">How fights work</a><a href="#tips">Boss tips</a><a href="#special">Mortarion</a><a href="#necropolis">Necropolis (Nagash)</a><a href="#majoris">Majoris bosses</a><a href="#gloomspite">Gloomspite Gitz</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_tier_list():
    path = ROOT / 'warhammer-survivors/tier-list/index.html'
    html = path.read_text(encoding='utf8')
    if 'Vivispectrum' in html:
        return

    # Update Chainsword row for v3.0.2
    html = html.replace(
        'Easiest early evolution for new saves; Tape Measure unlocks after surviving 1 minute.',
        'Easiest early evolution for new saves; Hotfix v3.0.2 updated Chainsword to always strike both left and right regardless of facing direction.',
        1,
    )
    # Add Free Update 1 weapons to 40K & AoS tables
    fu1_40k = (
        '<tr><td><span class="tier-badge t-a">A</span></td><td><strong>Condemnor</strong></td><td>Vortex Grenade</td><td>Magnet</td>'
        '<td>Free Update 1 (Inquisitor Greyfax): pulls dense swarms into damaging AoE vortexes while Magnet speeds up leveling.</td></tr>'
        '<tr><td><span class="tier-badge t-a">A</span></td><td><strong>Narthecium</strong></td><td>Vivispectrum</td><td>Hourglass</td>'
        '<td>Free Update 1 (Brother Vesparin): high-survivability healing and protection weapon that stabilizes risky high-Corruption runs.</td></tr>'
    )
    fu1_aos = (
        '<tr><td><span class="tier-badge t-a">A</span></td><td><strong>Heartseeker Bow</strong></td><td>Blood Arrows</td><td>Lightning Bolt</td>'
        '<td>Free Update 1 (Kyrae): charges rapidly while stationary and rains Bleeding critical arrows across the screen once evolved.</td></tr>'
        '<tr><td><span class="tier-badge t-a">A</span></td><td><strong>War-Iron</strong></td><td>Runic Power</td><td>Hourglass</td>'
        '<td>Free Update 1 (Lugash): massive vertical rune area coverage above and below your champion.</td></tr>'
        '<tr><td><span class="tier-badge t-a">A</span></td><td><strong>Battle Horn</strong></td><td>Banner of Apotheosis</td><td>Bugman\'s Tankard</td>'
        '<td>Free Update 1 (Brokk Grungsson): strong utility slot that heals, blocks debuffs and inflicts Vulnerable on waves.</td></tr>'
    )
    html = html.replace(
        '<tr><td><span class="tier-badge t-d">D</span></td><td><strong>Storm Eagle Rocket</strong>',
        fu1_40k + '<tr><td><span class="tier-badge t-d">D</span></td><td><strong>Storm Eagle Rocket</strong>',
        1,
    )
    html = html.replace(
        '<tr><td><span class="tier-badge t-d">D</span></td><td><strong>Mystical Ward</strong>',
        fu1_aos + '<tr><td><span class="tier-badge t-d">D</span></td><td><strong>Mystical Ward</strong>',
        1,
    )
    fu1_ch = (
        '<tr><td><strong>Brother Vesparin &amp; Inquisitor Greyfax</strong><span class="u-tag u40k">40K</span></td>'
        '<td>Free Update 1 sustain / crowd control</td>'
        '<td>Vesparin anchors safe survival runs with Narthecium healing; Greyfax controls packed waves with Vortex Grenade (Max Mahon also gained his fixed +1% Strength/level scaling in v3.0.2).</td></tr>'
        '<tr><td><strong>Kyrae &amp; Lugash</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>Free Update 1 burst / vertical clear</td>'
        '<td>Kyrae rewards stationary burst setups with Blood Arrows; Lugash controls top/bottom lanes cleanly with Runic Power.</td></tr>'
    )
    html = html.replace(
        '</tbody></table></div>\n<figure><img src="/assets/warhammer-survivors/catachan/character-select.webp"',
        fu1_ch + '</tbody></table></div>\n<figure><img src="/assets/warhammer-survivors/catachan/character-select.webp"',
        1,
    )
    html = html.replace('all 40 champions', 'all 44 champions')
    html = html.replace('all 38 weapon evolutions', 'all 43 weapon evolutions')
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_items():
    path = ROOT / 'warhammer-survivors/items/index.html'
    html = path.read_text(encoding='utf8')
    if 'Vivispectrum' in html:
        return

    repls = [
        ('Nuln Oil → Mordant Earth (Both)',
         'Nuln Oil → Mordant Earth (Both); Narthecium → Vivispectrum (40K); War-Iron → Runic Power (AoS)'),
        ('Shield of Faith → Emperor&#x27;s Wrath (40K); Nebulous Sea Fog → Aquatic Illusions (AoS)',
         'Shield of Faith → Emperor&#x27;s Wrath (40K); Nebulous Sea Fog → Aquatic Illusions (AoS); Battle Horn → Banner of Apotheosis (AoS)'),
        ('Storm Bolter → Assault Cannon (40K); Crozius Arcanum → Benediction of Fury (40K)',
         'Storm Bolter → Assault Cannon (40K); Crozius Arcanum → Benediction of Fury (40K); Heartseeker Bow → Blood Arrows (AoS)'),
        ('Combat Shotgun → Executioner Shotgun (40K); Cyclone Sword → Voice of God-King (AoS)',
         'Combat Shotgun → Executioner Shotgun (40K); Condemnor → Vortex Grenade (40K); Cyclone Sword → Voice of God-King (AoS)'),
    ]
    for old, new in repls:
        if old in html:
            html = html.replace(old, new, 1)

    extra_relics = (
        '<tr id="relic-warpstone-talisman"><td><strong>Warpstone Talisman</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>Necropolis (with Arcanoscope)</td><td>Unlocks Grim Darkness Mode for Age of Sigmar.</td></tr>'
        '<tr id="relic-oathstone"><td><strong>Oathstone</strong><span class="u-tag uaos">AoS</span></td>'
        '<td>Defeat Nagash on Necropolis</td><td>Unlocks Purity Mode for Age of Sigmar.</td></tr>'
    )
    html = html.replace(
        '<tr id="relic-astropathic-relays">',
        extra_relics + '<tr id="relic-astropathic-relays">',
        1,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_enhancements():
    path = ROOT / 'warhammer-survivors/enhancements/index.html'
    html = path.read_text(encoding='utf8')
    if '2027 meta-progression note' in html:
        return

    note = (
        '<p><strong>2027 meta-progression note:</strong> In the 17 December 2026 developer update, Auroch Digital confirmed that <strong>enhancement costs, gold acquisition and chest rewards</strong> are under active review for 2027 patches (<a href="/warhammer-survivors/updates/#roadmap-2027">see 2027 roadmap →</a>). If you are attempting the <em>XIV — The Young Warrior</em> challenge, refund Aura, Veterancy, Bait and Corruption first—see our <a href="/warhammer-survivors/majoris-boss/">Level 20 Majoris boss guide</a>.</p>'
    )
    html = html.replace('</ul></section><p><a href="#guide">Back to top', '</ul>' + note + '</section><p><a href="#guide">Back to top', 1)
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_achievements():
    path = ROOT / 'warhammer-survivors/achievements/index.html'
    html = path.read_text(encoding='utf8')
    if '/warhammer-survivors/majoris-boss/' in html:
        return

    html = html.replace(
        '<a href="/warhammer-survivors/bosses/#majoris">Majoris &amp; Plague Furnace boss section</a>',
        '<a href="/warhammer-survivors/majoris-boss/">full Majoris boss &amp; Level 20 walkthrough</a>',
        1,
    )
    html = html.replace(
        '<div class="answer"><p><strong>Warhammer Survivors has 51 base achievements/trophies (50 tasks plus the Warhammer Survivor Platinum/mastery trophy), taking roughly 40–50 hours across both 40K and Age of Sigmar.</strong> Do <em>not</em> enter <a href="/warhammer-survivors/secrets/">Secrets incantation codes</a> on a trophy save until you finish natural unlocks—codes can skip rescue triggers or block achievement flags.</p></div>',
        '<div class="answer"><p><strong>51 base achievements/trophies (40–50 hours across 40K and Age of Sigmar).</strong> Avoid Secrets incantation codes until natural unlocks finish—codes can skip rescue triggers or block trophies.</p></div>',
        1,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_cross_save():
    path = ROOT / 'warhammer-survivors/cross-save/index.html'
    html = path.read_text(encoding='utf8')
    if '/warhammer-survivors/updates/' in html:
        return

    html = html.replace(
        'The developer’s 13 November roadmap announcement confirms that cross-save is coming in a later free update.',
        'The official post-launch roadmap schedules broader cross-save and QoL patches for <strong>January 2027</strong> (following December’s Free Update 1 and Hotfix v3.0.2; track release dates on our <a href="/warhammer-survivors/updates/">updates &amp; roadmap page</a>).',
        1,
    )
    html = re.sub(r'Checked [0-9]+ [A-Za-z]+ 2026[^<]*', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_zh_guide():
    path = ROOT / 'warhammer-survivors/zh/beginners-guide/index.html'
    html = path.read_text(encoding='utf8')
    if 'Vivispectrum' in html:
        return

    extra_zh_evo = (
        '<tr><td><strong>Narthecium（医护器 · 免费更新1）</strong></td><td>Hourglass（沙漏）</td><td><strong>Vivispectrum</strong></td><td>40K · 新角色 Brother Vesparin 专属，自带护盾与回复</td></tr>'
        '<tr><td><strong>Condemnor（裁决爆弹枪 · 免费更新1）</strong></td><td>Magnet（磁铁）</td><td><strong>Vortex Grenade</strong></td><td>40K · 新角色 Inquisitor Greyfax 专属，聚怪漩涡</td></tr>'
        '<tr><td><strong>Heartseeker Bow（寻心弓 · 免费更新1）</strong></td><td>Lightning Bolt（闪电）</td><td><strong>Blood Arrows</strong></td><td>AoS · 新角色 Kyrae 专属，站定蓄力并触发箭雨暴击</td></tr>'
        '<tr><td><strong>War-Iron（战铁 · 免费更新1）</strong></td><td>Hourglass（沙漏）</td><td><strong>Runic Power</strong></td><td>AoS · 新角色 Lugash 专属，上下大范围垂直符文攻击</td></tr>'
        '<tr><td><strong>Battle Horn（战号 · 免费更新1）</strong></td><td>Bugman&#x27;s Tankard（酒杯）</td><td><strong>Banner of Apotheosis</strong></td><td>AoS · 商人 Brokk Grungsson 合约解锁，回血+免疫异常+易伤</td></tr>'
    )
    html = html.replace(
        '<tr><td><strong>Nuln Oil（努尔恩油）</strong></td><td>Hourglass（沙漏）</td><td><strong>Mordant Earth</strong></td><td>双宇宙通用 · 生存10分钟解锁沙漏，强力控场</td></tr>',
        '<tr><td><strong>Nuln Oil（努尔恩油）</strong></td><td>Hourglass（沙漏）</td><td><strong>Mordant Earth</strong></td><td>双宇宙通用 · 生存10分钟解锁沙漏，强力控场</td></tr>' + extra_zh_evo,
        1,
    )
    html = html.replace('全 40 名角色', '全 44 名角色（含免费更新 1 四名新角色）')
    html = html.replace('完整 38 组可筛选配方', '完整 43 组可筛选配方')
    html = html.replace('All 38 weapon evolutions', 'All 43 weapon evolutions')
    html = html.replace(
        '15:00 刷新的 Majoris 首领（含 Plague Furnace 瘟疫熔炉）血量随玩家等级成长',
        '15:00 刷新的 Majoris 首领（含 Carnifex 与 Plague Furnace 瘟疫熔炉）血量随玩家等级成长，20 级及以下击杀可解锁 XIV 塔罗牌（详见 <a href="/warhammer-survivors/majoris-boss/">Majoris 压级攻略</a>）',
        1,
    )
    html = html.replace(
        '返回英文总索引：<a href="/warhammer-survivors/">Warhammer Survivors Guide &amp; Wiki →</a>',
        '查看最新补丁与 2027 路线图：<a href="/warhammer-survivors/updates/">Updates &amp; Patch Notes (v3.0.2) →</a> · 返回英文总索引：<a href="/warhammer-survivors/">Warhammer Survivors Guide &amp; Wiki →</a>',
        1,
    )
    html = html.replace('核对日期 2026年12月8日 · Steam v2.1.9', '核对日期 2026年12月22日 · Steam Hotfix v3.0.2（含 Free Update 1）')
    write_html(path, html, encoding='utf8')


def update_hub():
    path = ROOT / 'warhammer-survivors/index.html'
    html = path.read_text(encoding='utf8')

    html = html.replace('<small>Version</small><strong>Free Update 1</strong>', '<small>Version</small><strong>Hotfix v3.0.2</strong>', 1)
    html = html.replace('Six common recipes; the full table has all 38.', 'Six common recipes; the full table has all 43 (incl. Free Update 1).', 1)
    html = html.replace('See all 38 recipes →', 'See all 43 recipes →', 1)
    html = html.replace('Updated 10 December 2026 · Free Update 1', f'Updated {UPDATED} · {VERSION}', 1)
    html = html.replace('Post-launch schedule checked 16 December 2026 (Hotfix v3.0.2 on Steam).',
                        f'Post-launch schedule checked {UPDATED} (Hotfix v3.0.2 live; dev team on holiday break from 17 December).', 1)
    html = html.replace(
        'Beyond December: January 2027 QoL/cross-save patches, a Q1 2027 content drop and a Q2 2027+ expansion.</p>',
        'On 17 December 2026, Auroch Digital confirmed 2027 balance priorities covering enhancement costs/gold/chests, Mortarion boss tuning, Bloodwind Spoil difficulty and K9 Mechanical Bite, alongside January 2027 cross-save, Q1 2027 content and Q2 2027+ expansion. <a href="/warhammer-survivors/updates/">Full patch notes &amp; 2027 roadmap →</a></p>',
        1,
    )
    write_html(path, html, encoding='utf8')


NEW_PAGES = [
    ('updates', 'en',
     'Warhammer Survivors Updates, Patch Notes & 2027 Roadmap',
     'Latest Warhammer Survivors update status (Hotfix v3.0.2 & Free Update 1), full patch notes timeline, 4 new champions, 10 new weapons and 2027 DLC roadmap.',
     'other', 'updates/free-update-1-greyfax-vortex.webp', updates_body),
    ('majoris-boss', 'en',
     'Warhammer Survivors Majoris Boss Guide: Beat at Level 20',
     'How to defeat any Majoris boss at Level 20 or lower in Warhammer Survivors to unlock XIV The Young Warrior, plus all 15:00 Majoris bosses and setup steps.',
     'other', 'bosses/majoris-level8-nuln-oil.webp', majoris_body),
]


def build():
    # 1. Update 11 existing pages
    update_evolutions()
    update_characters()
    update_maps()
    update_bosses()
    update_tier_list()
    update_items()
    update_enhancements()
    update_achievements()
    update_cross_save()
    update_zh_guide()
    update_hub()

    # 2. Build 2 new pages using tips/index.html shell
    template = (ROOT / 'warhammer-survivors/tips/index.html').read_text(encoding='utf8')
    head0, rest = template.split('<main id="main"', 1)
    footer = '<footer' + rest.split('<footer', 1)[1]

    for slug, lang, title, desc, fmt, og_rel, body_fn in NEW_PAGES:
        route = f'/warhammer-survivors/{slug}/'
        head = re.sub(r'<html lang="[^"]+"', f'<html lang="{lang}"', head0, count=1)
        head = re.sub(r'<title>.*?</title>', f'<title>{escape(title)}</title>', head)
        head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + escape(desc, quote=True), head)
        for prop, val in (('title', title), ('description', desc), ('url', 'https://megabonk.org' + route), ('image', 'https://megabonk.org' + A + og_rel)):
            head = re.sub(r'(<meta property="og:' + prop + r'" content=")[^"]*', lambda m: m[1] + escape(val, quote=True), head)
        head = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + 'https://megabonk.org' + route, head)
        head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', '', head, flags=re.S)
        head = re.sub(r'<script defer src="/assets/yt-embed\.js"></script>|<link rel="stylesheet" href="/assets/yt-embed\.css[^"]*">\n?', '', head)
        head = head.replace('</head>', EXTRA_CSS + '</head>', 1)
        head = re.sub(r'<body[^>]*>', f'<body data-v321="1" data-format="{fmt}" class="guide-layout wh-theme wh-guide">', head, count=1)
        path = ROOT / 'warhammer-survivors' / slug / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        write_html(path, head + '<main id="main" class="wrap">' + body_fn() + '</main>' + footer, encoding='utf8')


if __name__ == '__main__':
    build()
