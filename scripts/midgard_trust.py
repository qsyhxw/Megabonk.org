"""Midgard Survivors section About / Contact (SOP v3.25, 02 §5.1).

Runs in build_midgard_survivors.py before register_page.py, which fills nav and the footer. Trust pages carry no
ads; Umami is site-wide (write_html adds it). Privacy stays on the site-level page (#midgard-survivors)."""
import json
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
P = '/midgard-survivors/'
CHECKED = '31 December 2026'
ITCH = 'https://nearq.itch.io/midgard-survivors'
OFFICIAL = 'https://midgardsurvivors.com/'


def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    return f'''<article class="legal"><header class="article-head"><p>Midgard Survivors · About</p><h1>About the Midgard Survivors guide</h1>
<p class="byline">Megabonk.org · Updated {CHECKED} · Closed 15 Dec 2026 (guides archived at Patch 0.3.7.3)</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by the editors of Megabonk.org, an independent site for survivors-like games. We are not nearQ or Pawgres Studios, who made Midgard Survivors, and we are not Gravity Co., Ltd., which owns Ragnarok Online.</p></section>
<section id="covers"><h2>What it covers</h2><p>Midgard Survivors closed on <strong>15 December 2026</strong> at the request of the copyright holder; development has ended and the game is no longer distributed. This section serves as a closure status reference and Patch 0.3.7.3 archive covering the <a href="{P}">closure notice &amp; start page</a>, <a href="{P}build-planner/">interactive Build Planner</a>, <a href="{P}builds/">all 12 classes &amp; builds</a>, <a href="{P}high-wizard-build/">High Wizard build guide</a>, <a href="{P}super-novice-build/">Super Novice build guide</a>, <a href="{P}equipment/">equipment &amp; 16 legendary sets</a>, <a href="{P}mvp-bosses/">Satan Morroc &amp; 24 MVP bosses directory</a>, <a href="{P}endless-tower/">Endless Tower</a>, <a href="{P}android/">Android &amp; iOS</a>, <a href="{P}mac/">Mac</a> and <a href="{P}co-op/">co-op &amp; cloud saves</a>.</p></section>
<section id="sources"><h2>Where the numbers and visuals come from</h2><ul>
<li><strong>Official closure notice:</strong> checked at the {ext(OFFICIAL, 'Midgard Survivors website')}, where <code>/news/</code>, <code>/play/</code> and <code>/build/</code> all redirect to the developer’s closure statement (contact: <code>contact@midgardsurvivors.com</code>).</li>
<li><strong>Archived developer notes &amp; community database:</strong> class rules, Patch 0.3.7.3 passives, EX evolution inheritance, 16 legendary sets and 24 MVP arena mechanics were cross-checked against the developer’s archived patch manifest (through Patch 0.3.7.3; final manifest entry 0.3.7.5) and public community references.</li>
<li><strong>Zero-storage interactive tools:</strong> the Build Planner and filter tables compute locally in your browser using URL query parameters (<code>?preset=</code>, <code>?class=</code>, <code>?set=</code>, <code>?boss=</code>) with zero accounts, zero cookies, zero localStorage and zero API calls.</li></ul>
<p>Gameplay captures and class/MVP pixel sprites are archived developer screenshots, gameplay video captures and community-extracted game assets converted locally for editorial identification and guide illustration. Because the project is closed, we do not host or redistribute game files and advise against downloading unofficial copies from third-party sites.</p></section>
<section id="updates"><h2>How pages stay current</h2><p>Automatic version syncing was retired after the 15 December 2026 closure. A lightweight host sentinel continues checking <code>midgardsurvivors.com</code> so this section can be updated if the developer publishes any further announcement.</p></section>
<section id="identity"><h2>Which game is this?</h2><p>Midgard Survivors was originally developed as Ragnarok Survivors before renaming in October 2026. Searches can also surface Tastygraph’s Norse-themed game or RO Classic+’s Midgard Survival; this section covers nearQ’s game only.</p></section>
<section id="corrections"><h2>Found something outdated?</h2><p>Send the page URL and what changed through the <a href="{P}contact/">contact page</a> so we can verify and update the archive.</p></section></article>'''


def contact():
    mail = email()
    return f'''<article class="legal"><header class="article-head"><p>Midgard Survivors · Contact</p><h1>Contact the Midgard Survivors guide editors</h1>
<p class="byline">Updated {CHECKED}</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BMidgard%20Survivors%5D%20Guide%20feedback">{mail}</a>. Useful reports for this section:</p><ul>
<li>Any new official statement or status change on <code>midgardsurvivors.com</code>;</li>
<li>An archived Patch 0.3.7.3 class, Build Planner formula, legendary set, MVP boss or Endless Tower detail that needs a correction;</li>
<li>A broken link, missing image or wrong game reference on any Midgard Survivors page.</li></ul>
<p>Include the page URL, what looks wrong and any official source link we can verify.</p></section>
<section id="cannot"><h2>What we cannot help with</h2><p>We are not the developer or game support, and we do not host, mirror or send copies of the closed game. For direct inquiries to the creator, the official closure notice on {ext(OFFICIAL, 'midgardsurvivors.com')} lists <code>contact@midgardsurvivors.com</code>.</p></section></article>'''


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
