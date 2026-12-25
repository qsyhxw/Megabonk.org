"""Hordes of Azeroth About / Contact trust pages (SOP v3.25, 02 §5.1)."""
import json
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
P = '/hordes-of-azeroth/'
CHECKED = '25 December 2026'
REPO = 'https://github.com/jonhaldors/hordes-of-azeroth'
RELEASE = REPO + '/releases'


def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    return f'''<article class="legal"><header class="article-head"><p>Hordes of Azeroth · About</p><h1>About the Hordes of Azeroth guide</h1>
<p class="byline">Megabonk.org editors · Updated {CHECKED}</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by the editors of Megabonk.org, an independent site for survivors-style games. We are not jonhaldors, who makes Hordes of Azeroth, and we are not Blizzard Entertainment, which owns World of Warcraft; nothing here is an official announcement.</p></section>
<section id="covers"><h2>What it covers</h2><p>The section covers installation, gameplay systems, and full v0.6.4 databases: <a href="{P}">client files and platform setup</a>, <a href="{P}tier-list/">v0.6.4 class tier list</a>, <a href="{P}classes-and-builds/">all 9 classes, 9 builds and 315 searchable spells</a>, <a href="{P}talents-and-mastery/">27 Inn Upgrades, 24 Sayge Talents and 650 Mastery nodes</a>, <a href="{P}darkmoon-cards-and-glyphs/">46 Darkmoon Cards, 32 Glyphs and keywords</a>, <a href="{P}hidden-bosses-and-secrets/">Westfall hidden bosses (Hogger &amp; Old Murk-Eye)</a>, <a href="{P}addons-and-hd-packs/">addons, HD model packs and save sync</a>, <a href="{P}co-op-and-hardcore/">co-op hosting, Hardcore Mode and leaderboards</a>, <a href="{P}zones-and-transmog/">all 32 zones, Mythic progression and Tabard transmog</a>, <a href="{P}vs-azeroth-survivors/">the comparison with Azeroth Survivors</a>, <a href="{P}install-troubleshooting/">troubleshooting</a>, and a <a href="{P}zh/getting-started/" lang="zh-Hans">中文入门指南</a>.</p></section>
<section id="sources"><h2>Where the answers come from</h2><ul>
<li><strong>Official repository &amp; game data:</strong> the {ext(REPO, 'GitHub repository')}, {ext(RELEASE, 'releases and changelog')}, and v0.6.4 server SQL &amp; localization exports supply all class spells, 650 mastery nodes, Inn upgrades, Sayge talents, hidden encounters, cards, glyphs, zones, platforms, and co-op/Hardcore rules.</li>
<li><strong>Public issue tracker &amp; gameplay footage:</strong> GitHub issues supply known bug workarounds and installation error checks; screenshots come from official launcher captures and public gameplay footage.</li></ul></section>
<section id="updates"><h2>How pages stay current</h2><p>Each guide shows the date and patch it reflects, currently {CHECKED} for version 0.6.4. When a new release changes spells, requirements, or rules, the affected tables and guides are rechecked and updated.</p></section>
<section id="identity"><h2>Which game is this?</h2><p>Searches for the name also return similarly named websites and Azeroth Survivors. This guide follows jonhaldors's repository only; the author states that the hordes-of-azeroth.com website is not run by him.</p></section>
<section id="corrections"><h2>Found something wrong?</h2><p>Send the page URL, your operating system, the launcher version and what you saw through the <a href="{P}contact/">contact page</a>.</p></section></article>'''


def contact():
    mail = email()
    return f'''<article class="legal"><header class="article-head"><p>Hordes of Azeroth · Contact</p><h1>Contact the Hordes of Azeroth guide editors</h1>
<p class="byline">Updated {CHECKED}</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BHordes%20of%20Azeroth%5D%20Guide%20feedback">{mail}</a>. Useful reports for this section:</p><ul>
<li>A spell, mastery node, upgrade cost, card, glyph, or platform rule that changed in a newer release;</li>
<li>An installation message or fix that no longer matches the launcher;</li>
<li>A wrong project identification, link, or screenshot on a Hordes of Azeroth page;</li>
<li>A Chinese start-page step that needs updating.</li></ul>
<p>Include the page URL, your operating system, the launcher version and what happened.</p></section>
<section id="cannot"><h2>What we cannot help with</h2><p>We are not the author or the project's support, so we cannot repair an installation, recover a save or change how the game works. Use the launcher's Report a bug option or the author's {ext(REPO, 'GitHub repository')} for those.</p></section></article>'''


def build():
    from build_hordes_of_azeroth import shell
    pages = {
        'about': ('About the Hordes of Azeroth Guide | Megabonk.org',
                  'Who writes the unofficial Hordes of Azeroth guides on Megabonk.org, where the answers come from and how pages are rechecked after new releases.', about()),
        'contact': ('Contact the Hordes of Azeroth Guide Editors | Megabonk.org',
                    'Report an outdated Hordes of Azeroth client requirement, platform, installation or gameplay answer, with what to include and what we cannot help with.', contact()),
    }
    for slug, (title, desc, body) in pages.items():
        p = ROOT / 'hordes-of-azeroth' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, shell(f'{P}{slug}/', title, desc, body, trust=True), encoding='utf8')
