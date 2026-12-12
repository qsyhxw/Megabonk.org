"""Midgard Survivors section About / Contact (SOP v3.25, 02 §5.1).

Runs in build_midgard_survivors.py before register_page.py, which fills nav and the footer. Trust pages carry no
ads; Umami is site-wide (write_html adds it). Privacy stays on the site-level page (#midgard-survivors)."""
import json
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
P = '/midgard-survivors/'
CHECKED = '12 December 2026'
ITCH = 'https://nearq.itch.io/midgard-survivors'
OFFICIAL = 'https://midgardsurvivors.com/'


def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    return f'''<article class="legal"><header class="article-head"><p>Midgard Survivors · About</p><h1>About the Midgard Survivors guide</h1>
<p class="byline">Megabonk.org · Updated {CHECKED} · Patch 0.3.6.1</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by the editors of Megabonk.org, an independent site for survivors-like games. We are not nearQ or Pawgres Studios, who make Midgard Survivors, and we are not Gravity Co., Ltd., which owns Ragnarok Online.</p></section>
<section id="covers"><h2>What it covers</h2><p>The section covers downloads and first-run setup on the <a href="{P}">start page</a>, class paths and skill setups in the <a href="{P}builds/">builds &amp; classes guide</a>, legendary set drop maps, Altair Star Potential and cards in the <a href="{P}equipment/">equipment guide</a>, unlock rules and Satan Morroc rematches in the <a href="{P}endless-tower/">Endless Tower guide</a>, plus <a href="{P}android/">Android &amp; iOS</a>, <a href="{P}mac/">Mac</a> and <a href="{P}co-op/">co-op &amp; cloud saves</a>.</p></section>
<section id="sources"><h2>Where the numbers come from</h2><ul>
<li><strong>Developer pages &amp; patch notes:</strong> the {ext(OFFICIAL, 'Midgard Survivors website')}, its {ext(OFFICIAL + 'news/', 'official patch notes')} and the {ext(ITCH, 'nearQ itch.io listing')} supply platform downloads, the iOS/browser play link, balance changes, antivirus notes and controls.</li>
<li><strong>Public update manifest:</strong> client version numbers, balance formulas, legendary set drop maps and patch changes are checked against the developer’s public update manifest on GitHub.</li></ul>
<p>Screenshots are developer-released gameplay captures downloaded and checked for clarity. Because patches arrive frequently, balance numbers show the patch version checked at the top of each guide.</p></section>
<section id="updates"><h2>How pages stay current</h2><p>Each guide displays the patch and date it was last checked, currently Patch 0.3.6.1 ({CHECKED}). When the update manifest or official patch notes ship new classes, modes, set tables or platform changes, the affected guides are updated to match.</p></section>
<section id="identity"><h2>Which game is this?</h2><p>Midgard Survivors was originally developed as Ragnarok Survivors before renaming in October 2026. Searches can also surface Tastygraph’s Norse-themed game or RO Classic+’s Midgard Survival; this section covers nearQ’s game only.</p></section>
<section id="corrections"><h2>Found something outdated?</h2><p>Send the page URL, your platform and client version through the <a href="{P}contact/">contact page</a> so we can verify and update the guide.</p></section></article>'''


def contact():
    mail = email()
    return f'''<article class="legal"><header class="article-head"><p>Midgard Survivors · Contact</p><h1>Contact the Midgard Survivors guide editors</h1>
<p class="byline">Updated {CHECKED}</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BMidgard%20Survivors%5D%20Guide%20feedback">{mail}</a>. Useful reports for this section:</p><ul>
<li>A class skill, set drop map, Altair cost or Endless Tower rule that changed in a newer patch;</li>
<li>A download, Android, iOS browser, Mac or co-op step that no longer matches the current client;</li>
<li>A broken link, missing image or wrong game reference on any Midgard Survivors page.</li></ul>
<p>Include the page URL, your device or operating system, the client version shown in the launcher and what happened.</p></section>
<section id="cannot"><h2>What we cannot help with</h2><p>We are not the developer or game support, so we cannot recover a lost cloud save, unban an account or fix in-game bugs. For account recovery or bug reports, use the developer’s Discord or support channels linked from the {ext(ITCH, 'itch.io listing')}.</p></section></article>'''


def build():
    from build_midgard_survivors import shell
    pages = {
        'about': ('About the Midgard Survivors Guide | Megabonk.org',
                  'Who writes the unofficial Midgard Survivors guides on Megabonk.org, where the answers come from and how pages are rechecked after new client versions.', about()),
        'contact': ('Contact the Midgard Survivors Guide Editors | Megabonk.org',
                    'Report an outdated Midgard Survivors download, Android, Mac, equipment or co-op answer, with what to include and what we cannot help with.', contact()),
    }
    for slug, (title, desc, body) in pages.items():
        p = ROOT / 'midgard-survivors' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, shell(f'{P}{slug}/', title, desc, body, trust=True), encoding='utf8')
