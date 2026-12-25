"""Revenant Survivors 专区 About / Contact（SOP v3.26–3.108，02 §5.1）。

由 build_revenant_survivors.py 调用，导航与页脚由随后运行的 register_page.py 填充。信任页不放广告。
事实全部来自本专区已有页面及其引用的官方资料与 Steam Web API。Privacy 使用站级页的 #revenant-survivors 一节。"""
import json
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
P = '/revenant-survivors/'
REVIEWED = '25 December 2026'
PATCH = '0.6.5'
STORE = 'https://store.steampowered.com/app/4617500/Revenant_Survivors/?l=english'
DEMO = 'https://store.steampowered.com/app/4693240/'
HUB = 'https://steamcommunity.com/app/4617500'


def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    ach_data = json.loads((ROOT / 'data/revenant-achievements.json').read_text(encoding='utf8'))
    ach_total = len(ach_data['items'])
    return f'''<main class="wrap" id="main"><article class="legal"><header class="article-head" id="guide"><p class="eyebrow">Revenant Survivors · About</p><h1>About the Revenant Survivors guide</h1>
<p class="byline">Megabonk.org · Updated {REVIEWED} · Patch {PATCH}</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by Megabonk.org, an independent site for survivors-style games. We are not Mongma Studio, who makes Revenant Survivors, and nothing here is endorsed by the studio.</p></section>
<section id="covers"><h2>What it covers</h2><p>The <a href="{P}">guide home</a> links to every task guide in the section: the <a href="{P}beginners-guide/">beginners guide</a>, <a href="{P}characters/">characters and 6 Specializations</a>, <a href="{P}worlds-bosses/">all 7 worlds and bosses</a>, the <a href="{P}achievements/">filterable {ach_total}-achievement database</a>, <a href="{P}platforms-steam-deck/">platforms and Steam Deck performance</a>, <a href="{P}permanent-progression/">permanent gear and Mythic Forge</a>, <a href="{P}hard-mode/">Hard Mode 0–10</a>, <a href="{P}demo-save-transfer/">Demo save transfer</a>, <a href="{P}controller-auto-attack/">controller and auto-attack settings</a>, and <a href="{P}stuck-after-run/">post-run freeze fixes</a>.</p></section>
<section id="sources"><h2>Where the answers come from</h2><ul>
<li><strong>Developer patch notes and replies:</strong> Official update announcements and studio responses on the {ext(HUB, 'Steam Community hub')} supply world unlocks, balance updates, Forge rules, Steam Deck tests, and bug fixes.</li>
<li><strong>Steam Store &amp; Web API data:</strong> The {ext(STORE, 'full Early Access listing')}, the {ext(DEMO, 'free Demo listing')}, and Steam’s public achievement schema supply pricing, hardware specs, language support, and all {ach_total} achievement names, icons, and global unlock rates.</li>
<li><strong>Gameplay footage and store captures:</strong> Page visuals combine Early Access gameplay captures, English Steam store panels, official update showcase frames, and official Steam achievement icons.</li></ul></section>
<section id="updates"><h2>How pages stay current</h2><p>Every guide displays its last review date and patch label. This section was reviewed on {REVIEWED} against Early Access Patch {PATCH}. When Mongma Studio releases a new patch, affected unlock tables, rewards, and troubleshooting steps are rechecked and updated.</p></section>
<section id="identity"><h2>Which game this guide is about</h2><p>These pages cover Revenant Survivors by Mongma Studio (Steam app 4617500) across both Early Access and its separate free Demo (Steam app 4693240).</p></section>
<section id="corrections"><h2>Send a correction</h2><p>Send the page URL, your edition, and what changed through the <a href="{P}contact/">contact page</a>. Reports backed by a screenshot or an official announcement are reviewed first.</p></section>
</article></main>'''


def contact():
    mail = email()
    return f'''<main class="wrap" id="main"><article class="legal"><header class="article-head" id="guide"><p class="eyebrow">Revenant Survivors · Contact</p><h1>Contact the Revenant Survivors guide editors</h1>
<p class="byline">Updated {REVIEWED}</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BRevenant%20Survivors%5D%20Guide%20feedback">{mail}</a>. Useful reports for this section:</p><ul>
<li>An unlock rule, Hard Mode reward, world order, or Mythic set changed in a newer patch;</li>
<li>An achievement description or hidden condition that differs in the live game;</li>
<li>A Demo save, Steam Deck, or controller behaviour that changed after Patch {PATCH};</li>
<li>A broken link, wrong image, or inaccurate stat on a Revenant Survivors page.</li></ul>
<p>Include the page URL, your edition (Demo or Early Access), your patch number, and what you saw. A screenshot helps us verify the update quickly.</p></section>
<section id="cannot"><h2>What we cannot help with</h2><p>We are not the developer or the game’s support team, so we cannot restore a save, fix a Steam purchase, or patch the game. Use the {ext(HUB, 'Steam Community hub')} to reach Mongma Studio directly.</p></section>
</article></main>'''


def build(shell):
    pages = {
        'about': ({'title': 'About the Revenant Survivors Guide | Megabonk.org',
                   'description': 'Who writes the unofficial Revenant Survivors guides on Megabonk.org, where Patch 0.6.5 answers and Steam API data come from, and how pages stay updated.'}, about()),
        'contact': ({'title': 'Contact the Revenant Survivors Guide Editors | Megabonk.org',
                     'description': 'Report an outdated Revenant Survivors unlock, achievement, save, or controller answer, with what to include and what we cannot help with.'}, contact()),
    }
    for slug, (page, main) in pages.items():
        route = f'{P}{slug}/'
        html = shell(route, page, 'rv-guide', '', main, data_format=None)
        p = ROOT / 'revenant-survivors' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, html, encoding='utf-8')
