"""Pokémon Battlegrounds 专区 About / Contact（SOP v3.46，02 §5.1）。

由 build_pokemon_battlegrounds.py 调用，导航与页脚由随后运行的 register_page.py 填充。信任页不放广告。
事实来自本专区已核实的官方客户端、pbranked.com/usage、ranks.js、wiki.js 与公开隐私/条款页。Privacy 使用站级页的 #pokemon-battlegrounds 一节。"""
import json
from html import escape
from pathlib import Path

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
P = '/pokemon-battlegrounds/'
REVIEWED = '3 January 2027'
CONTACT_REVIEWED = '30 December 2026'
GAME = 'https://pbranked.com/'
USAGE = 'https://pbranked.com/usage'
CHANNEL = 'https://pokemonbattlegrounds.com/'


def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    return f'''<main class="wrap" id="main"><article class="legal"><header class="article-head" id="guide"><p class="eyebrow">Pokémon Battlegrounds · About</p><h1>About the Pokémon Battlegrounds guide</h1>
<p class="byline">Megabonk.org editors · Facts reviewed {REVIEWED} · Original client flow checked 5 November 2026</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by the editors of Megabonk.org. We do not make PB Ranked, we do not run the Pokémon Battlegrounds channel, and nothing here is endorsed by either. Pokémon names and artwork belong to their owners.</p><p>PB Ranked is a free fan game; its own privacy page names its maker. The guide points you to the game, summarizes its public ladder usage and rules, and explains what you meet before your first match. It does not host the game, your sign-in or any progress.</p></section>
<section id="covers"><h2>What it covers</h2><p>The <a href="{P}">guide home</a> gives the game’s <a href="{P}#address">current address</a>, the <a href="{P}#start">first-battle path</a> from sign-in to Tutorial or Easy practice, <a href="{P}#controls">Auto, called-move and Manual choices</a>, <a href="{P}#account">account storage boundaries</a> and a table for <a href="{P}#which-game">telling PB Ranked apart</a> from separate fan games. Dedicated guides cover the <a href="{P}tier-list/">3v3 &amp; 6v6 Tier List</a> (474 main fighters—886 playable with pre-evolutions—and 15 held items), the interactive <a href="{P}team-builder/">3v3 &amp; 6v6 Team Builder</a>, single-fighter builds for <a href="{P}builds/armarouge/">Armarouge</a>, <a href="{P}builds/magearna/">Magearna</a> and <a href="{P}builds/zapdos/">Zapdos</a>, <a href="{P}mobile/">Mobile &amp; Download setup</a>, and <a href="{P}ranks/">Ranks, Elo, Stars &amp; Battle Rules</a>.</p></section>
<figure class="pbg-shot"><img src="/assets/pokemon-battlegrounds/images/usage-ladder-800.webp" srcset="/assets/pokemon-battlegrounds/images/usage-ladder-800.webp 800w, /assets/pokemon-battlegrounds/images/usage-ladder-1280.webp 1280w" sizes="(max-width: 800px) calc(100vw - 32px), 760px" width="1280" height="820" loading="lazy" alt="PB Ranked public 14-day Usage leaderboard at pbranked.com/usage used as the primary ladder data reference for this guide"></figure>
<section id="sources"><h2>Where the answers come from</h2><ul>
<li><strong>The original client &amp; public data:</strong> pbranked.com client menus, in-game help, Controls modal, Guide rules, roster/held-item tables and the 14-day public {ext(USAGE, 'Usage stats')} snapshot, reviewed {REVIEWED}. Sign-in and an Easy practice battle were walked through on 5 November 2026.</li>
<li><strong>The game’s published pages:</strong> {ext(GAME + 'privacy', 'privacy')}, {ext(GAME + 'terms', 'terms')} (both updated 1 November 2026, rechecked {REVIEWED}) and {ext(GAME + 'credits', 'credits')} supply what the game stores, how seasons work and sprite attribution.</li>
<li><strong>The creator’s announcement:</strong> the {ext('https://www.youtube.com/watch?v=23gz_hdNsrc', 'channel video')} of 30 October 2026 identifies the ranked game.</li>
<li><strong>Images:</strong> screenshots and pixel portraits come from the game’s own public screens, official trailer footage and portrait assets, and the “which game” thumbnail is from the channel website.</li></ul></section>
<section id="updates"><h2>How the page stays current</h2><p>Each guide shows its last updated date. When PB Ranked changes its address, modes, balance rules or ladder meta, the affected pages are refreshed from the current public client and usage snapshot.</p></section>
<section id="identity"><h2>Which game this guide is about</h2><p>It covers PB Ranked at {ext(GAME, 'pbranked.com')}, the real-time browser game from the Pokémon Battlegrounds animation channel. The channel website, Pokémon Apex Arena and Poké Arena 2D are different projects and are marked as such on the home page.</p></section>
<section id="corrections"><h2>Send a correction</h2><p>Send the page URL and what you saw through the <a href="{P}contact/">contact page</a>. A screenshot of the game screen helps us confirm the fix quickly.</p></section>
</article></main>'''


def contact():
    mail = email()
    return f'''<main class="wrap" id="main"><article class="legal"><header class="article-head" id="guide"><p class="eyebrow">Pokémon Battlegrounds · Contact</p><h1>Contact the Pokémon Battlegrounds guide editors</h1>
<p class="byline">Reviewed {CONTACT_REVIEWED}</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BPokemon%20Battlegrounds%5D%20Guide%20feedback">{mail}</a>. Useful reports for this section:</p><ul>
<li>A game address, sign-in option or practice mode that no longer matches the home page;</li>
<li>A control key, fighter stat or in-game help line that reads differently in the current client;</li>
<li>A wrong link, screenshot or project name in the “which game” table.</li></ul>
<p>Include the page URL, the device and browser you used and what the game showed. Do not send passwords or sign-in codes.</p></section>
<figure class="pbg-shot"><img src="/assets/pokemon-battlegrounds/images/help-modal-800.webp" srcset="/assets/pokemon-battlegrounds/images/help-modal-800.webp 800w, /assets/pokemon-battlegrounds/images/help-modal-1280.webp 1280w" sizes="(max-width: 800px) calc(100vw - 32px), 760px" width="1280" height="820" loading="lazy" alt="PB Ranked in-game help screen showing where players check current battle rules and report client bugs"></figure>
<section id="cannot"><h2>What we cannot help with</h2><p>We do not run PB Ranked, so we cannot recover an account, restore a team or change a rating. Use <strong>Report a problem</strong> inside the original client, or the developer contact on its {ext(GAME + 'privacy', 'privacy page')}.</p></section>
</article></main>'''


def build(shell):
    pages = {
        'about': ({'title': 'About the Pokémon Battlegrounds Guide | Megabonk.org',
                   'description': 'Who writes the unofficial Pokémon Battlegrounds guide on Megabonk.org, where the PB Ranked address, tier list, team builder, builds, mobile setup and battle rule answers come from, and how they are rechecked.'}, about()),
        'contact': ({'title': 'Contact the Pokémon Battlegrounds Guide Editors | Megabonk.org',
                     'description': 'Report an outdated PB Ranked address, sign-in step or control key, with what to include and what we cannot help with.'}, contact()),
    }
    for slug, (page, main) in pages.items():
        route = f'{P}{slug}/'
        html = shell(route, page, 'pbg-guide', '', main, 'article')
        p = ROOT / 'pokemon-battlegrounds' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, html, encoding='utf-8')
