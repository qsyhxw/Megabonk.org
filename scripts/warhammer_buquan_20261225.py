"""Warhammer Survivors buquan batch (2026-12-25, GSC stealth query pack).

Creates 1 localized Spanish guide (F+C+E, reciprocal 3-way hreflang with EN /bosses/ & RU /ru/extremis-bosses/):
- /warhammer-survivors/es/jefes-extremis/

Updates 4 existing guides in place (strictly preserving existing TDK/H1/canonical, SOP 00 §5A,
with explicit match assertions per SOP 00 §0.2 #10):
- /warhammer-survivors/bosses/            (#weaknesses 8-boss weakness/immunity/combo matrix, Codex Astartes MAX fix, ES link, 4 FAQs)
- /warhammer-survivors/evolutions/        (Codex Astartes MAX fix across 5 max-level recipes, #combos quick reference, 3 FAQs)
- /warhammer-survivors/co-op/             (#multiplayer-mod PC WS Tools 4P Local Coop vs no online netplay mod, Nexus link <=2 ext, FAQ refresh)
- /warhammer-survivors/ru/extremis-bosses/ (Fix Codex Astartes MAX level requirement + add ES reciprocal link)
"""
from html import escape
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
A = '/assets/warhammer-survivors/'
UPDATED = '25 December 2026'
VERSION = 'Hotfix v3.0.2 (Steam)'
STEAM_URL = 'https://store.steampowered.com/app/3669620/Warhammer_Survivors/'
NEXUS_URL = 'https://www.nexusmods.com/warhammersurvivors/mods/'

FAQ_CSS = (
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
        raise RuntimeError(f'warhammer_buquan_20261225: target not found for {label}')
    return html.replace(old, new, 1)


def must_sub(pattern: str, repl, html: str, label: str, flags: int = 0) -> str:
    out, n = re.subn(pattern, repl, html, count=1, flags=flags)
    if n < 1:
        raise RuntimeError(f'warhammer_buquan_20261225: regex not matched for {label}')
    return out


# ---------------------------------------------------------------------------
# 1. UPDATE /warhammer-survivors/bosses/ (preserve TDK/H1/canonical)
# ---------------------------------------------------------------------------
def update_bosses():
    path = ROOT / 'warhammer-survivors/bosses/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="weaknesses"' in html:
        return

    # Fix Codex Astartes max-level requirement in #list table
    html = must_replace(
        html,
        '<small>Power Fist + Codex Astartes</small>',
        '<small>Power Fist + Codex Astartes (max level)</small>',
        'bosses: codex astartes max level',
    )

    # Add Spanish reciprocal link next to Russian link
    html = must_replace(
        html,
        '<a href="/warhammer-survivors/ru/extremis-bosses/">Русский: все 6 Экстремис-боссов и контр-эволюции →</a></p>',
        '<a href="/warhammer-survivors/ru/extremis-bosses/">Русский: все 6 Экстремис-боссов и контр-эволюции →</a> · '
        '<a href="/warhammer-survivors/es/jefes-extremis/">Español: los 6 Jefes Extremis, debilidades y combinaciones →</a></p>',
        'bosses: spanish language link',
    )

    # Insert #weaknesses section right after #list
    weakness_sec = (
        '<section id="weaknesses"><h2>Boss weaknesses, immunities &amp; counter combos</h2>'
        '<p><strong>Every 25:00 Extremis boss has one hard weakness: its designated counter evolution combo.</strong> '
        'Without that exact evolved weapon, regular DPS cannot drain its health bar. Beyond the required counter combo, '
        '<em>Warhammer Survivors</em> uses nine damage types (Default, Fire, Frost, Holy, Instant Kill, Null, Poison, Shock and Warp): '
        'Warhammer 40,000 enemies generally have no direct elemental damage weakness, whereas high-tier bosses carry strict status immunities '
        'and <strong>Skarbrand</strong> specifically takes extra damage from Frost, Null and Holy attacks.</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer Survivors boss weaknesses, immunities and counter combos, scroll horizontally">'
        '<table><thead><tr><th>Boss</th><th>Required counter combo</th><th>Champion / base unlock</th><th>Weaknesses, immunities &amp; fight trap</th></tr></thead><tbody>'
        '<tr><td><strong>Norn Emissary</strong><span class="uni u40k">40K</span></td><td><strong>Gauntlets of Ultramar</strong><br><small>Power Fist (Lv8) + Codex Astartes (MAX Lv6)</small></td><td>Marneus Calgar (rescue on Death World Invasion)</td><td>Immune to <strong>Stun, Vulnerable &amp; Instant Kill</strong>; no 40K elemental weakness — bring the counter combo and kite wide</td></tr>'
        '<tr><td><strong>Great Unclean One</strong><span class="uni u40k">40K</span></td><td><strong>Weapon of the Matriarch</strong><br><small>Ardent Blade (Lv8) + Tactical Rock (MAX)</small></td><td>Saint Celestine (rescue on Imperial Shipyard)</td><td>Highest HP pool (level × 700) with heavy sustain pressure; max <strong>Tactical Rock</strong> before 25:00</td></tr>'
        '<tr><td><strong>Ghazghkull Thraka</strong><span class="uni u40k">40K</span></td><td><strong>Bale Eye</strong><br><small>Power Klaw (Lv8) + Da Lucky Stikk (MAX)</small></td><td>Commissar Yarrick (rescue on Ork Stronghold)</td><td>High durability; requires <strong>Da Lucky Stikk</strong> at max level (unlock via Makari on Ork Stronghold with Auspex)</td></tr>'
        '<tr><td><strong>Vizzik Skour</strong><span class="uni uaos">AoS</span></td><td><strong>Anti-Wizard Flintlock</strong><br><small>Flintlock Pistols (Lv8) + Ardcoat (Lv1+)</small></td><td>Hanniver Toll (rescue on The Great Parch)</td><td>Immune to <strong>Stun &amp; Instant Kill</strong>; safe to evolve with Ardcoat at level 1</td></tr>'
        '<tr><td><strong>Skarbrand</strong><span class="uni uaos">AoS</span></td><td><strong>Uskavar the Sunderer</strong><br><small>Stormcharged Warhammer (Lv8) + Tactical Rock (MAX)</small></td><td>Rostus Oxenhammer (rescue on Bloodwind Spoil)</td><td><strong>Weak to Frost, Null &amp; Holy</strong>; immune to <strong>Burning, Poison &amp; Stun</strong> — drop fire/poison DoT builds</td></tr>'
        '<tr><td><strong>Trugg the Troggoth King</strong><span class="uni uaos">AoS</span></td><td><strong>Zangrom-Thaz</strong><br><small>Fyrestorm Greataxe (Lv8) + Kragg Blackhammer&#x27;s Master Rune (Lv1+)</small></td><td>Gotrek Gurnisson (rescue on Skrappa Spill)</td><td>Lowest Extremis HP (level × 230), but wide knockback club slam — step outside the telegraphed circle</td></tr>'
        '<tr><td><strong>Mortarion</strong><span class="uni u40k">40K</span></td><td><strong>No evolutions allowed</strong><br><small>Base kite kit: Flamer, Lasgun, Chainsword, Nuln Oil + Sabaton</small></td><td>Perils of the Warp (beat all 3 40K Extremis)</td><td>Immune to <strong>Stun &amp; Instant Kill</strong>; evolutions disabled and boss bar triggers at Level 20</td></tr>'
        '<tr><td><strong>Nagash</strong><span class="uni uaos">AoS</span></td><td><strong>Evolved AoS carry</strong><br><small>e.g. Uskavar the Sunderer / Ghal Maraz</small></td><td>Necropolis (beat all 3 AoS Extremis)</td><td>Immune to <strong>Stun &amp; Instant Kill</strong>; 3 phases — never quit during Phase 3 scripted death beam (Stormcast revives you)</td></tr>'
        '</tbody></table></div>'
        '<p>Need every weapon + passive recipe beyond boss counters? Open the <a href="/warhammer-survivors/evolutions/#combos">all 43 weapon combos &amp; evolutions list →</a>.</p>'
        '</section>'
    )
    html = must_replace(html, '<section id="how">', weakness_sec + '<section id="how">', 'bosses: weaknesses section')

    # Add visible FAQ section
    faq_sec = (
        '<section id="faq"><h2>Warhammer Survivors boss weaknesses &amp; combos FAQ</h2><div class="wh-faq-list">'
        '<details><summary>Do bosses in Warhammer Survivors have elemental weaknesses?</summary><p>Only selectively. Warhammer 40,000 enemies generally lack standard elemental damage weaknesses, while Skarbrand in Age of Sigmar is weak to Frost, Null and Holy damage and immune to Burning, Poison and Stun. For every 25:00 Extremis boss, the primary weakness is its mandatory counter evolution weapon.</p></details>'
        '<details><summary>Which boss counter combos require a max-level passive?</summary><p>Four of the six Extremis boss counter combos require a maxed passive before the evolution chest will trigger: Codex Astartes (Gauntlets of Ultramar), Tactical Rock (Weapon of the Matriarch and Uskavar the Sunderer) and Da Lucky Stikk (Bale Eye). Ardcoat and Kragg Blackhammer&#x27;s Master Rune work at Level 1.</p></details>'
        '<details><summary>Why is an Extremis boss taking zero damage at 25:00?</summary><p>Each Extremis boss ignores normal damage until you hit it with its matching evolved counter weapon. Check that both the base weapon and required passive met their level thresholds and that you opened an elite or boss chest to finish the evolution before 25:00.</p></details>'
        '<details><summary>Can you use weapon evolutions against Mortarion on Perils of the Warp?</summary><p>No. Weapon evolutions are disabled during Mortarion&#x27;s encounter on Perils of the Warp. Build high-mobility base weapons such as Flamer, Lasgun, Chainsword and Nuln Oil with Sabaton and kite vertically.</p></details>'
        '</div></section>'
    )
    html = must_replace(html, '<p><a href="#guide">Back to top', faq_sec + '<p><a href="#guide">Back to top', 'bosses: faq section')

    if '.wh-faq-list details' not in html:
        html = must_replace(html, '</head>', FAQ_CSS + '</head>', 'bosses: faq css')

    # Update TOC & byline date
    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#list">All 6 Extremis</a><a href="#weaknesses">Weaknesses &amp; combos</a><a href="#how">How fights work</a><a href="#tips">Boss tips</a><a href="#special">Mortarion</a><a href="#necropolis">Necropolis (Nagash)</a><a href="#majoris">Majoris bosses</a><a href="#faq">Boss FAQ</a></nav>',
        html,
        'bosses: toc update',
        flags=re.S,
    )
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'bosses: byline date')
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# 2. UPDATE /warhammer-survivors/evolutions/ (preserve TDK/H1/canonical)
# ---------------------------------------------------------------------------
def update_evolutions():
    path = ROOT / 'warhammer-survivors/evolutions/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="combos"' in html:
        return

    # Fix Codex Astartes max level in table & sequence step 2
    html = must_replace(
        html,
        '<tr id="power-fist"><td>Power Fist</td><td>Codex Astartes</td><td>Gauntlets of Ultramar</td><td>Warhammer 40,000</td></tr>',
        '<tr id="power-fist"><td>Power Fist</td><td>Codex Astartes (max level)</td><td>Gauntlets of Ultramar</td><td>Warhammer 40,000</td></tr>',
        'evolutions: codex astartes max level row',
    )
    html = must_replace(
        html,
        'except four recipes marked “max level” in the table (Bale Eye, Weapon of the Matriarch, Uskavar the Sunderer and Ghal Maraz).',
        'except five recipes marked “max level” in the table (Gauntlets of Ultramar, Bale Eye, Weapon of the Matriarch, Uskavar the Sunderer and Ghal Maraz).',
        'evolutions: five max-level passives text',
    )

    # Add #combos structured quick reference right after #recipes
    combos_sec = (
        '<section id="combos"><h2>Warhammer Survivors combos list: boss counters, max-level &amp; multi-use pairings</h2>'
        '<p>Players searching for a <strong>Warhammer Survivors combos list</strong> usually need three practical groups out of the 43 evolution pairings above: '
        'which combos require a <strong>max-level passive</strong>, which 6 combos unlock <strong>Extremis boss kills</strong>, and which single passive evolves <strong>two or more weapons</strong> in one run.</p>'
        '<h3>5 combos that require a max-level passive</h3>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Five weapon combos requiring max-level passives, scroll horizontally">'
        '<table><thead><tr><th>Base weapon (max)</th><th>Required passive (MAX)</th><th>Evolved combo</th><th>Role</th></tr></thead><tbody>'
        '<tr><td><strong>Power Fist</strong></td><td>Codex Astartes (Lv6 MAX)</td><td><strong>Gauntlets of Ultramar</strong></td><td>40K counter for Norn Emissary</td></tr>'
        '<tr><td><strong>Ardent Blade</strong></td><td>Tactical Rock (MAX)</td><td><strong>Weapon of the Matriarch</strong></td><td>40K counter for Great Unclean One</td></tr>'
        '<tr><td><strong>Power Klaw</strong></td><td>Da Lucky Stikk (MAX)</td><td><strong>Bale Eye</strong></td><td>40K counter for Ghazghkull Thraka</td></tr>'
        '<tr><td><strong>Stormcharged Warhammer</strong></td><td>Tactical Rock (MAX)</td><td><strong>Uskavar the Sunderer</strong></td><td>AoS counter for Skarbrand (stage 1)</td></tr>'
        '<tr><td><strong>Uskavar the Sunderer</strong></td><td>Null Pendant (MAX)</td><td><strong>Ghal Maraz</strong></td><td>AoS 2-stage super-evolution (stage 2)</td></tr>'
        '</tbody></table></div>'
        '<h3>Multi-use passive combos &amp; Gift pairings</h3>'
        '<ul>'
        '<li><strong>Double-duty passives (2+ evolutions from 1 passive slot):</strong> Hold <strong>Hourglass</strong> for Nuln Oil + Narthecium (40K) or War-Iron (AoS); <strong>Magnet</strong> for Combat Shotgun + Condemnor (40K); <strong>Lightning Bolt</strong> for Storm Bolter + Crozius Arcanum (40K); <strong>Bugman&#x27;s Tankard</strong> for Nebulous Sea Fog + Battle Horn (AoS); and <strong>Tape Measure</strong> for Chainsword (40K) or Grandblade (AoS).</li>'
        '<li><strong>6 Extremis Boss Combos:</strong> Gauntlets of Ultramar (Norn Emissary), Weapon of the Matriarch (Great Unclean One), Bale Eye (Ghazghkull Thraka), Anti-Wizard Flintlock (Vizzik Skour), Uskavar the Sunderer (Skarbrand) and Zangrom-Thaz (Trugg). See exact immunities and champion unlocks on the <a href="/warhammer-survivors/bosses/#weaknesses">boss weaknesses &amp; combos guide →</a>.</li>'
        '<li><strong>Gift &amp; morph exceptions:</strong> <em>Frag Grenade + Bandolier → Ripper Pistol</em> behaves as a Gift pairing alongside your loadout, while <em>Fusil-Cannon → Long-Fusil</em> uses the <strong>Amberbone</strong> morph chain on Juntar Bernskyn (<a href="/warhammer-survivors/items/#amberbone-quicksilver">Amberbone steps →</a>).</li>'
        '</ul></section>'
    )
    html = must_replace(html, '<section id="sequence">', combos_sec + '<section id="sequence">', 'evolutions: combos section')

    # Add visible FAQ section
    faq_sec = (
        '<section id="faq"><h2>Weapon combos &amp; evolutions FAQ</h2><div class="wh-faq-list">'
        '<details><summary>How many weapon combos are in Warhammer Survivors?</summary><p>As of Free Update 1 and Hotfix v3.0.2, there are 43 weapon + passive evolution combos across Warhammer 40,000 and Age of Sigmar (38 launch recipes plus 5 Free Update 1 evolutions).</p></details>'
        '<details><summary>Which weapon combos need the passive item at max level?</summary><p>Five combos require a maxed companion passive: Gauntlets of Ultramar (Codex Astartes), Weapon of the Matriarch (Tactical Rock), Bale Eye (Da Lucky Stikk), Uskavar the Sunderer (Tactical Rock) and Ghal Maraz (Null Pendant). All other standard recipes only need Level 1 of the passive.</p></details>'
        '<details><summary>Can one passive evolve multiple weapons in the same run?</summary><p>Yes. Keeping a shared passive such as Hourglass, Magnet, Lightning Bolt or Bugman&#x27;s Tankard lets you satisfy the companion requirement for two different max-level weapons while saving passive slots.</p></details>'
        '</div></section>'
    )
    html = must_replace(html, '<p><a href="#guide">Back to top', faq_sec + '<p><a href="#guide">Back to top', 'evolutions: faq section')

    if '.wh-faq-list details' not in html:
        html = must_replace(html, '</head>', FAQ_CSS + '</head>', 'evolutions: faq css')

    # Update TOC & byline date
    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#recipes">All 43 recipes</a><a href="#combos">Combos list</a><a href="#sequence">How to evolve</a><a href="#version">Old demo changes</a><a href="#weapon-checks">Unlock checks</a><a href="#special-evolutions">Special triggers</a><a href="#free-update-1-weapons">Free Update 1</a><a href="#faq">Combos FAQ</a></nav>',
        html,
        'evolutions: toc update',
        flags=re.S,
    )
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'evolutions: byline date')
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# 3. UPDATE /warhammer-survivors/co-op/ (preserve TDK/H1/canonical, <=2 ext links)
# ---------------------------------------------------------------------------
def update_coop():
    path = ROOT / 'warhammer-survivors/co-op/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="multiplayer-mod"' in html:
        return

    # Refresh answer box to mention PC local co-op mod status accurately
    old_ans = (
        'Checked against Hotfix v3.0.2 (24 December 2026): extra fighters on screen are AI squad followers, not a second human player.</p></div>'
    )
    new_ans = (
        'Checked against Hotfix v3.0.2 (25 December 2026): extra fighters on screen are AI squad followers, not a second human player. '
        'On PC (Steam), an unofficial community mod (<strong>WS Tools</strong>) adds up to 4-player local gamepad co-op, though no native online multiplayer mod exists.</p></div>'
    )
    html = must_replace(html, old_ans, new_ans, 'co-op: answer box mod nuance')

    # Convert official FAQ external link to plain text so total external links stay <=2 (Steam + Nexus Mods)
    html = must_replace(
        html,
        '<a href="https://aurochdigital.com/warhammer-survivors-faq" target="_blank" rel="noopener noreferrer">official FAQ ↗</a>',
        'official FAQ',
        'co-op: keep external links within 2',
    )

    # Update roadmap paragraph so it links smoothly to #multiplayer-mod instead of contradicting PC local mod
    html = must_replace(
        html,
        'There is also <strong>no official multiplayer mod</strong>—skip unofficial download claims promising online co-op patches.',
        'There is <strong>no official multiplayer or online netplay mod</strong>—for the PC local co-op mod breakdown and safety checks, see <a href="#multiplayer-mod">multiplayer &amp; co-op mod status below</a>.',
        'co-op: roadmap mod cross-ref',
    )

    # Add #multiplayer-mod dedicated section
    mod_sec = (
        '<section id="multiplayer-mod"><h2>Warhammer Survivors multiplayer mod &amp; co-op mod status (PC / Steam)</h2>'
        '<p><strong>There is no native online multiplayer mod for Warhammer Survivors, but PC (Steam) players have one active community local co-op mod: <em>WS Tools - 4P Local Coop</em> by <code>sofyand</code>.</strong> '
        'Console (PS5, Xbox, Switch) and mobile versions cannot install mods and remain strictly solo.</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Warhammer Survivors multiplayer and co-op mod comparison, scroll horizontally">'
        '<table><thead><tr><th>Option</th><th>Players &amp; mode</th><th>Platforms</th><th>Requirements &amp; limits</th></tr></thead><tbody>'
        '<tr><td><strong>Official game (Hotfix v3.0.2)</strong></td><td>1 player (solo + AI squad followers)</td><td>PC, PS5, Xbox, Switch, Mobile</td><td>No online lobby, no couch co-op, no Steam Remote Play Together support</td></tr>'
        '<tr><td><strong>WS Tools - 4P Local Coop</strong> (by sofyand)</td><td>Up to 4 players, <strong>local couch co-op</strong> (gamepads, per-player picks &amp; pause tracking)</td><td><strong>PC (Steam) only</strong></td><td>Unofficial community mod built on <strong>BepInEx 6 (Unity IL2CPP x64)</strong>; also includes QoL tools (minimap, opacity, F1 menu)</td></tr>'
        '<tr><td><strong>Online multiplayer / netplay mod</strong></td><td>None available</td><td>All platforms</td><td>No working native netplay mod exists. Skip random standalone <code>.exe</code> “multiplayer patch” downloads.</td></tr>'
        '</tbody></table></div>'
        '<h3>How PC players install the local co-op mod safely</h3>'
        '<ol>'
        '<li><strong>Back up your Steam save first:</strong> Community BepInEx mods are unofficial and can break after game hotfixes or the January 2027 update.</li>'
        f'<li><strong>Use only verified mod pages:</strong> Download <em>WS Tools - 4P Local Coop</em> from the <a href="{NEXUS_URL}" target="_blank" rel="noopener noreferrer">Warhammer Survivors Nexus Mods page ↗</a> (or the creator&#x27;s linked GitHub release).</li>'
        '<li><strong>Install BepInEx 6 (Unity IL2CPP x64):</strong> Extract the standalone BepInEx + WS Tools archive (or BepInEx 6 IL2CPP followed by the plugin) into your <code>Steam\\steamapps\\common\\Warhammer Survivors</code> folder, connect separate controllers, and launch the game to access the pause-menu <strong>MODS</strong> tab / <code>F1</code> panel.</li>'
        '<li><strong>Playing remotely with friends?</strong> Because WS Tools only adds <em>local</em> gamepad co-op, remote PC friends must stream the host&#x27;s screen and controller input via a third-party desktop streaming tool (such as Parsec) rather than an in-game online lobby.</li>'
        '</ol>'
        '</section>'
    )
    html = must_replace(html, '<section id="squad">', mod_sec + '<section id="squad">', 'co-op: multiplayer-mod section')

    # Update #next last sentence and FAQ #4 so the whole page is 100% consistent
    html = must_replace(
        html,
        'We do not provide an unofficial network patch or claim a working co-op mod.',
        'For true native online co-op without local-mod workarounds or third-party screen streaming, choose Vampire Survivors instead.',
        'co-op: next section consistency',
    )
    html = must_replace(
        html,
        '<details><summary>Is there a working Warhammer Survivors multiplayer mod?</summary><p>No official multiplayer mod exists. Avoid third-party executables claiming to patch online co-op into the game; if you need immediate local or online co-op in a survivors game, use Vampire Survivors instead.</p></details>',
        '<details><summary>Is there a working Warhammer Survivors multiplayer mod?</summary><p>There is no official multiplayer mod and no native online netplay mod. On PC (Steam) only, the community mod WS Tools - 4P Local Coop (by sofyand, using BepInEx 6 IL2CPP x64) adds up to 4-player local gamepad co-op; console and mobile cannot use mods, and you should avoid unverified standalone online-patch executables.</p></details>',
        'co-op: faq #4 update',
    )

    html = must_sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#status">Multiplayer status</a><a href="#couch-coop">Couch co-op</a><a href="#roadmap-multiplayer">2027 roadmap</a><a href="#multiplayer-mod">Multiplayer mod</a><a href="#squad">Squads vs players</a><a href="#friends">Play with friends</a><a href="#save">Save transfer</a><a href="#faq">Multiplayer FAQ</a></nav>',
        html,
        'co-op: toc update',
        flags=re.S,
    )
    html = must_sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, 'co-op: byline date')
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# 4. UPDATE /warhammer-survivors/ru/extremis-bosses/ (Codex Astartes MAX + ES link)
# ---------------------------------------------------------------------------
def update_ru_extremis():
    path = ROOT / 'warhammer-survivors/ru/extremis-bosses/index.html'
    html = path.read_text(encoding='utf8')
    if '/warhammer-survivors/es/jefes-extremis/' in html:
        return

    html = must_replace(
        html,
        'Power Fist + Codex Astartes (уровень 1)',
        'Power Fist + Codex Astartes (МАКС. уровень)',
        'ru/extremis-bosses: codex astartes max level',
    )
    html = must_replace(
        html,
        'для <strong>Tactical Rock</strong> и <strong>Da Lucky Stikk</strong> обязателен максимальный уровень!',
        'для <strong>Codex Astartes</strong>, <strong>Tactical Rock</strong> и <strong>Da Lucky Stikk</strong> обязателен максимальный уровень!',
        'ru/extremis-bosses: rules max passive fix',
    )
    html = must_replace(
        html,
        'но Tactical Rock (для Weapon of the Matriarch и Uskavar the Sunderer) и Da Lucky Stikk (для Bale Eye) обязаны быть на максимальном уровне до открытия сундука эволюции.',
        'но Codex Astartes (для Gauntlets of Ultramar), Tactical Rock (для Weapon of the Matriarch и Uskavar the Sunderer) и Da Lucky Stikk (для Bale Eye) обязаны быть на максимальном уровне до открытия сундука эволюции.',
        'ru/extremis-bosses: faq max passive fix',
    )
    html = must_replace(
        html,
        '<a href="/warhammer-survivors/bosses/">English bosses guide</a>).</p>',
        '<a href="/warhammer-survivors/bosses/">English bosses guide</a> · <a href="/warhammer-survivors/es/jefes-extremis/">Español: Jefes Extremis</a>).</p>',
        'ru/extremis-bosses: spanish link',
    )
    html = must_replace(html, 'Обновлено 24 декабря 2026', 'Обновлено 25 декабря 2026', 'ru/extremis-bosses: byline date')
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# 5. CREATE /warhammer-survivors/es/jefes-extremis/ (Native Spanish F+C+E)
# ---------------------------------------------------------------------------
ES_EXTREMIS_ROWS = [
    ('Norn Emissary', 'Emisario Norn', '40K', 'Imperial Bastion, Death World Invasion, Desert Wasteland',
     'Gauntlets of Ultramar', 'Power Fist (Nv. 8) + Codex Astartes (Nv. MÁX. 6)', 'Nivel × 500 (mín. 10.000)'),
    ('Great Unclean One', 'Gran Inmundo', '40K', 'Gallowdark, Imperial Shipyard',
     'Weapon of the Matriarch', 'Ardent Blade (Nv. 8) + Tactical Rock (Nv. MÁX.)', 'Nivel × 700 (mín. 10.000)'),
    ('Ghazghkull Thraka', 'Ghazghkull Thraka', '40K', 'Ork Stronghold',
     'Bale Eye', 'Power Klaw (Nv. 8) + Da Lucky Stikk (Nv. MÁX.)', 'Nivel × 500 (mín. 10.000)'),
    ('Vizzik Skour', 'Vizzik Skour, Profeta de la Rata Cornuda', 'AoS', 'The Great Parch, Under-Empire, The Twin-Tailed City',
     'Anti-Wizard Flintlock', 'Flintlock Pistols (Nv. 8) + Ardcoat (Nv. 1+)', 'Nivel × 650 (mín. 10.000)'),
    ('Skarbrand', 'Skarbrand', 'AoS', 'Bloodwind Spoil, The Twin-Tailed City',
     'Uskavar the Sunderer', 'Stormcharged Warhammer (Nv. 8) + Tactical Rock (Nv. MÁX.)', 'Nivel × 300 (mín. 10.000)'),
    ('Trugg the Troggoth King', 'Trugg, el Rey Troggoth', 'AoS', 'Skrappa Spill, Gnarlwood',
     'Zangrom-Thaz', 'Fyrestorm Greataxe (Nv. 8) + Kragg Blackhammer\'s Master Rune (Nv. 1+)', 'Nivel × 230 (mín. 10.000)'),
]


def es_extremis_body():
    rows = ''.join(
        f'<tr><td><strong>{escape(en)}</strong><br><small>{escape(es)}</small>'
        f'<span class="wh-tag {"wh-40k" if u == "40K" else "wh-aos"}">{u}</span></td>'
        f'<td>{escape(st)}</td>'
        f'<td><strong>{escape(evo)}</strong><br><small>{escape(rec)}</small></td>'
        f'<td>{escape(hp)}</td></tr>'
        for en, es, u, st, evo, rec, hp in ES_EXTREMIS_ROWS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · GUÍA DE JEFES (ESPAÑOL)</p>
<h1>Jefes Extremis en Warhammer Survivors: los 6 jefes, debilidades y combinaciones</h1>
<div class="answer"><p><strong>Cada Jefe Extremis aparece en el minuto 25:00 y solo recibe daño de una evolución de arma concreta (su debilidad obligatoria).</strong> Sin esa combinación exacta su barra de vida no baja: prepara el arma counter de la tabla y desactiva Endless War y Fast Attack antes de entrar.</p></div>
<p class="byline">Megabonk.org · Actualizado 25 de diciembre de 2026 · Hotfix v3.0.2 (Steam)</p></header>
<nav class="toc" aria-label="En esta página"><a href="#tabla">Los 6 Jefes Extremis</a><a href="#debilidades">Debilidades y pasos</a><a href="#tacticas">Táctica por jefe</a><a href="#finales">Mortarion y Nagash</a><a href="#majoris">Diferencia con Majoris</a><a href="#faq">Preguntas frecuentes</a></nav>
<div class="article-layout"><article class="prose">
<section id="tabla"><h2>Tabla de los 6 Jefes Extremis y sus combinaciones obligatorias</h2>
<p>Mantenemos los nombres originales en inglés de mapas, armas y pasivos para que coincidan con el menú del juego (las 43 recetas: <a href="/warhammer-survivors/evolutions/#combos">lista completa de combinaciones y evoluciones</a> · <a href="/warhammer-survivors/bosses/">English bosses guide</a> · <a href="/warhammer-survivors/ru/extremis-bosses/">Русский гайд</a>).</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Los 6 Jefes Extremis de Warhammer Survivors, desplaza horizontalmente"><table><thead><tr><th>Jefe Extremis</th><th>Mapas de aparición</th><th>Combinación counter obligatoria</th><th>Fórmula de vida</th></tr></thead><tbody>{rows}</tbody></table></div>
<figure><img src="{A}bosses/norn-emissary-fight.webp" width="1001" height="626" alt="Combate contra el Jefe Extremis Norn Emissary en el minuto 25:30 en Warhammer Survivors con su barra de vida en la parte inferior" loading="eager" decoding="async"></figure>
</section>
<section id="debilidades"><h2>Debilidades, inmunidades y cómo derrotarlos en 4 pasos</h2>
<p>En <em>Warhammer Survivors</em>, los enemigos de <strong>Warhammer 40,000</strong> no suelen tener debilidades elementales directas: la verdadera debilidad de cada Jefe Extremis es llevar su <strong>arma evolucionada counter</strong>. En <strong>Age of Sigmar</strong>, <strong>Skarbrand</strong> además es <strong>débil al daño Frost, Null y Holy</strong> e inmune a quemaduras, veneno y aturdimiento.</p>
<ol>
<li><strong>Desbloquea al campeón del arma base:</strong> rescata a <em>Marneus Calgar</em> (Power Fist), <em>Saint Celestine</em> (Ardent Blade), <em>Commissar Yarrick</em> (Power Klaw), <em>Hanniver Toll</em> (Flintlock Pistols), <em>Rostus Oxenhammer</em> (Stormcharged Warhammer) o <em>Gotrek Gurnisson</em> (Fyrestorm Greataxe). Lista completa: <a href="/warhammer-survivors/characters/">cómo desbloquear los 44 campeones</a>.</li>
<li><strong>Completa la evolución antes del minuto 25:00:</strong> sube el arma base al nivel máximo, lleva el pasivo correspondiente (<strong>Codex Astartes</strong>, <strong>Tactical Rock</strong> y <strong>Da Lucky Stikk</strong> deben estar al <strong>nivel máximo</strong> antes de abrir el cofre; <em>Ardcoat</em> y <em>Kragg Blackhammer&#x27;s Master Rune</em> bastan a nivel 1) y abre un cofre de élite o mini-jefe.</li>
<li><strong>Desactiva los modificadores trampa:</strong> <strong>Endless War</strong> elimina al jefe final y <strong>Fast Attack</strong> duplica el reloj de partida y te deja menos tiempo para evolucionar.</li>
<li><strong>Recompensa por victoria:</strong> 500 monedas por jefe. Derrotar a los 3 Jefes Extremis de un universo desbloquea su fase final secreta: <strong>Perils of the Warp</strong> (40K) o <strong>Necropolis</strong> (Age of Sigmar).</li>
</ol>
</section>
<section id="tacticas"><h2>Táctica y desbloqueos para cada Jefe Extremis</h2>
<ul>
<li><strong>Norn Emissary (Emisario Norn):</strong> inmune a <em>Stun</em>, <em>Vulnerable</em> y muerte instantánea. Recoge el pasivo <em>Codex Astartes</em> en <em>Death World Invasion</em> con la reliquia <em>Auspex</em> y súbelo al nivel 6 antes del 25:00; muévete en círculos amplios lejos de las paredes.</li>
<li><strong>Great Unclean One (Gran Inmundo):</strong> la mayor reserva de vida de los seis (nivel × 700). Prioriza maximizar <em>Tactical Rock</em> cuanto antes para no quedarte sin DPS frente a su aguante.</li>
<li><strong>Ghazghkull Thraka:</strong> rescata a <em>Commissar Yarrick</em> en <em>Ork Stronghold</em> y desbloquea <em>Da Lucky Stikk</em> mediante Makari en el mismo mapa con <em>Auspex</em>; lleva el pasivo al máximo.</li>
<li><strong>Vizzik Skour:</strong> inmune a <em>Stun</em> y muerte instantánea. Rescata a <em>Hanniver Toll</em> en <em>The Great Parch</em>; <em>Ardcoat</em> funciona a nivel 1 para obtener <em>Anti-Wizard Flintlock</em>.</li>
<li><strong>Skarbrand:</strong> inmune a <em>Burning</em>, <em>Poison</em> y <em>Stun</em>, pero <strong>débil a Frost, Null y Holy</strong>. Evita configuraciones basadas en fuego o veneno y lleva <em>Tactical Rock</em> al máximo para evolucionar <em>Uskavar the Sunderer</em>.</li>
<li><strong>Trugg the Troggoth King:</strong> la vida más baja (nivel × 230), pero su golpe de garrote barre una zona amplia con empuje: sal del círculo telegrafiado antes del impacto.</li>
</ul>
</section>
<section id="finales"><h2>Jefes finales secretos: Mortarion y Nagash</h2>
<ul>
<li><strong>Mortarion (Perils of the Warp, 40K):</strong> se desbloquea al vencer a los 3 Jefes Extremis de 40K. Regla clave: <strong>las evoluciones de armas están desactivadas</strong> y la barra del jefe empieza al nivel 20. Usa a <em>Saint Celestine</em> con armas base para kitear (<em>Flamer, Lasgun, Chainsword, Nuln Oil</em>) más <em>Sabaton</em>, y corre en línea vertical. Recompensa: <strong>Standard of the Emperor Ascendant</strong> (desbloquea <em>Purity Mode</em>).</li>
<li><strong>Nagash (Necropolis, Age of Sigmar):</strong> combate en 3 fases tras derrotar a los 3 Jefes Extremis de AoS. En la fase 1 sube tus armas con las oleadas de esqueletos; en la fase 2 esquiva las manos óseas; en la fase 3 <strong>no abandones la partida tras el rayo mortal guionizado</strong> porque los refuerzos Stormcast te reviven al instante para rematarlo. Recompensa: <strong>Oathstone</strong> (<em>Purity Mode</em>) y el pasivo <strong>Null Pendant</strong>.</li>
</ul>
<p>Consulta los ajustes recientes del parche v3.0.2 (reducción de vida a Beast of Nurgle y Malevolent Moon, y corrección del bloqueo en el minuto 30 de Perils of the Warp) en <a href="/warhammer-survivors/updates/">notas de parche y hoja de ruta 2027</a> o en la <a href="{STEAM_URL}" target="_blank" rel="noopener noreferrer">página oficial de Steam ↗</a>.</p>
</section>
<section id="majoris"><h2>No los confundas con los jefes Majoris (minuto 15:00)</h2>
<p>Los <strong>jefes Majoris</strong> (como <em>Carnifex</em> en 40K o <em>Plague Furnace</em> en Age of Sigmar) aparecen en el <strong>minuto 15:00</strong>, NO exigen arma counter obligatoria y desbloquean el modo <em>&#x27;Eavy Metal</em>. Si buscas el logro/carta de Tarot <em>XIV — The Young Warrior</em> (vencer a un Majoris a nivel 20 o inferior), sigue la <a href="/warhammer-survivors/majoris-boss/">guía completa de jefes Majoris (nivel 20)</a>.</p>
</section>
<section id="faq"><h2>Preguntas frecuentes sobre los Jefes Extremis</h2>
<div class="wh-faq-list">
<details><summary>¿Por qué el Jefe Extremis del minuto 25 no recibe daño?</summary><p>Cada uno de los seis Jefes Extremis solo puede ser dañado por su evolución counter específica (por ejemplo, Gauntlets of Ultramar contra Norn Emissary o Bale Eye contra Ghazghkull Thraka). El resto de armas no reduce su barra de vida.</p></details>
<details><summary>¿Qué pasivos deben estar al nivel máximo para vencer a los Jefes Extremis?</summary><p>Cuatro combinaciones counter exigen el pasivo al nivel máximo antes de abrir el cofre de evolución: Codex Astartes (Gauntlets of Ultramar), Tactical Rock (Weapon of the Matriarch y Uskavar the Sunderer) y Da Lucky Stikk (Bale Eye). Ardcoat y Kragg Blackhammer&#x27;s Master Rune funcionan a nivel 1.</p></details>
<details><summary>¿Tienen debilidades elementales los jefes de Warhammer Survivors?</summary><p>En Warhammer 40,000 los jefes carecen de debilidades elementales directas y dependen del arma counter. En Age of Sigmar, Skarbrand es débil al daño Frost, Null y Holy, pero inmune a Burning, Poison y Stun.</p></details>
<details><summary>¿Qué se desbloquea al derrotar a los tres Jefes Extremis de un universo?</summary><p>Vencer a los 3 Jefes Extremis de Warhammer 40,000 abre el mapa final Perils of the Warp contra Mortarion; vencer a los 3 de Age of Sigmar desbloquea Necropolis y el combate de tres fases contra Nagash.</p></details>
</div></section>
<p><a href="#guide">Volver arriba ↑</a></p></article></div>'''


def build_es_extremis():
    template = (ROOT / 'warhammer-survivors/tips/index.html').read_text(encoding='utf8')
    head0, rest = template.split('<main id="main"', 1)
    footer = '<footer' + rest.split('<footer', 1)[1]

    slug = 'es/jefes-extremis'
    route = f'/warhammer-survivors/{slug}/'
    title = 'Warhammer Survivors: Jefes Extremis, Debilidades y Combos'
    desc = 'Todos los 6 Jefes Extremis de Warhammer Survivors al minuto 25: debilidades, combos de evolución obligatorios, fórmulas de vida, Mortarion y Nagash.'
    og_rel = 'bosses/norn-emissary-fight.webp'

    head = re.sub(r'<html lang="[^"]+"', '<html lang="es"', head0, count=1)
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
    head = must_replace(head, '</head>', FAQ_CSS + '</head>', 'es/jefes-extremis: extra css')
    head = re.sub(
        r'<body[^>]*>',
        '<body data-v321="1" data-format="database" class="guide-layout wh-theme wh-guide">',
        head,
        count=1,
    )
    path = ROOT / 'warhammer-survivors' / slug / 'index.html'
    path.parent.mkdir(parents=True, exist_ok=True)
    out = head + '<main id="main" class="wrap">' + es_extremis_body() + '</main>' + footer
    out = '\n'.join(line.rstrip() for line in out.splitlines())
    write_html(path, out, encoding='utf8')


def build():
    update_bosses()
    update_evolutions()
    update_coop()
    update_ru_extremis()
    build_es_extremis()


if __name__ == '__main__':
    build()
