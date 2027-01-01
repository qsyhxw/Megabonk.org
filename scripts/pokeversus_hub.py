"""PokéVersus 专区首页组件与信任页（SOP v3.25-v3.107，02 §4 / §5.1 / 08 F9）。

任务卡、最新更新、FAQ 读 data/pokeversus-pages.json；客户端版本与实统计数读 data/pokeversus-v36.json；
导航、页脚与登记由 register_page.py 在 build_pokeversus.py 最后一步生成。信任页只写本游戏的真实内容，不放广告。"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/pokeversus/'
GAME = 'https://pokeversus.com/'
NEWS = GAME + 'js/news.js'


def manifest():
    return json.loads((ROOT / 'data/pokeversus-pages.json').read_text(encoding='utf8'))


def v36_data():
    return json.loads((ROOT / 'data/pokeversus-v36.json').read_text(encoding='utf8'))


def _hub(m=None):
    from hub_components import Hub
    return Hub(m or {}, P, 'pv', '/assets/pokeversus/')


def hero():
    d = v36_data()
    ver = d['_meta']['client_version']
    c = d['counts']
    status = [
        'Free in your browser',
        f'{c["families"]} Pokémon families · {c["mega_forms_total"]} Megas',
        f'{c["modes_active"]} active modes (incl. 5v5)',
        f'Client v{ver}',
        'Updated 1 Jan 2027',
    ]
    return _hub().hero(
        kicker=f'Pokémon browser brawler · v{ver}',
        title='PokéVersus',
        sub='',
        deck=(
            f'Free 3v3 & 5v5 Pokémon browser brawler by Fl3xix with {c["families"]} playable families, '
            f'{c["abilities"]} abilities, {c["held_items"]} held items, Ranked tiers, Toxic Fog Trios and Rotom\'s 5 forms. '
            'Play the original client below or open a single-entity build, tier list or shareable Team Builder.'
        ),
        status=status,
        actions=[('Play now ↓', '#play', False), ('Team Builder →', '/pokeversus/team-builder/', True)],
    )


def cards(m):
    return _hub(m).cards(heading='Pick your task')


def cheat():
    d = v36_data()
    ver = d['_meta']['client_version']
    active = [m for m in d['modes'] if m['active_in_v36']]
    rotated = [m for m in d['modes'] if not m['active_in_v36']]
    key_ids = ['showdown', 'trio', 'bigball', 'bigzone', 'bigko', 'heist', 'ball', 'raid']
    by_id = {m['id']: m for m in active}
    rows = [(by_id[k]['name'], by_id[k]['desc']) for k in key_ids if k in by_id]
    rot_names = ', '.join(m['name'] for m in rotated)
    return _hub().cheat(
        f'Active mode quick sheet (v{ver})',
        f'{len(active)} active modes in client v{ver}; rotated out in this patch: {rot_names}. '
        'See the full <a href="/pokeversus/modes/">Modes, Ranked &amp; 34-Week Mega Raid guide</a> for rotation rules and schedules.',
        rows,
    )


def updates(m):
    return _hub(m).updates()


def faq(m):
    return _hub(m).faq(heading='Quick answers')


def faq_questions(m):
    return _hub(m).faq_questions()


# ---------- 信任页（02 §5.1）----------
def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    d = v36_data()
    ver = d['_meta']['client_version']
    c = d['counts']
    return f'''<article class="legal" id="guide"><header class="article-head"><span class="tag">PokéVersus · About</span><h1>About the PokéVersus guide</h1>
<p class="byline">Megabonk.org · Updated 1 January 2027 · Client v{ver}</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by the editors of Megabonk.org. We are not Fl3xix (Chacoon Studio), who develops PokéVersus, and we do not operate pokeversus.com. Pokémon names and artwork belong to Nintendo, Creatures Inc., GAME FREAK and The Pokémon Company, and this guide is unaffiliated with any of them.</p></section>
<section id="covers"><h2>What it covers</h2><p>The <a href="{P}">main play page</a> loads the original browser client on click and links to the zero-storage <a href="{P}team-builder/">Team &amp; Loadout Builder</a>, single-entity guides for <a href="{P}builds/mewtwo/">Mewtwo</a>, <a href="{P}builds/rayquaza/">Rayquaza &amp; Mega-Rayquaza Raid</a> and <a href="{P}builds/darkrai/">Darkrai</a>, plus <a href="{P}starters/">all {c["starters"]} starters</a>, the <a href="{P}tier-list/">v{ver} role tier list</a>, the <a href="{P}pokemon/">{c["families"]}-family Pokémon database</a>, <a href="{P}held-items/">all {c["held_items"]} held items</a>, <a href="{P}modes/">modes, 5v5, Ranked tiers and the {c["raid_bosses"]}-week Mega Raid calendar</a>, <a href="{P}mobile-and-platforms/">Android, iOS, PC and PS4 access</a>, and the <a href="{P}es/">Spanish playable guide</a>.</p></section>
<section id="methodology"><h2>How data is checked</h2><ul>
<li><strong>Public client files:</strong> species stats, {c["abilities"]} abilities, {c["held_items"]} held item levels and upgrade costs, mode switches, Ranked LP rules, {c["raid_bosses"]} weekend raid bosses and capture ball rates are extracted directly from the public {ext(GAME, 'pokeversus.com')} v{ver} client scripts and {ext(NEWS, 'news.js')}.</li>
<li><strong>Editorial screenshots &amp; asset policy:</strong> screenshots are captured directly from the live browser client. In-game character sprites use PMD SpriteCollab (CC BY-NC 4.0), so standalone sprite sheets are not redistributed on this ad-supported site.</li>
<li><strong>Scope boundaries:</strong> role rankings combine client stat distributions, range, speed, abilities and Mega eligibility rather than private match win-rate telemetry.</li></ul>
<figure class="game-image"><a href="/assets/pokeversus/v53-lobby-1280.webp" aria-label="Open full screenshot"><img src="/assets/pokeversus/v53-lobby-800.webp" srcset="/assets/pokeversus/v53-lobby-800.webp 800w, /assets/pokeversus/v53-lobby-1280.webp 1280w" sizes="(max-width: 800px) calc(100vw - 32px), 760px" width="1280" height="800" loading="lazy" alt="PokéVersus v5.3 live browser lobby verified for this guide section"></a></figure>
</section>
<section id="updates"><h2>How the section stays current</h2><p>PokéVersus ships frequent patches. Every guide shows the client version and update date at the top, and structured counts derive from one shared data snapshot so numbers stay consistent across pages.</p></section>
<section id="corrections"><h2>Corrections</h2><p>Send the page URL, the client version shown in the footer of pokeversus.com, and what changed through the <a href="{P}contact/">contact page</a>. Confirmed changes are updated across the data snapshot and pages.</p></section></article>'''


def contact():
    mail = email()
    return f'''<article class="legal" id="guide"><header class="article-head"><span class="tag">PokéVersus · Contact</span><h1>Contact the PokéVersus guide editors</h1>
<p class="byline">Megabonk.org · Updated 1 January 2027</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BPok%C3%A9Versus%5D%20Guide%20feedback">{mail}</a>. Helpful reports for this section:</p><ul>
<li>A Pokémon stat, ability, Mega form or held item upgrade cost that changed in a newer client patch;</li>
<li>A mode moved into or out of rotation, or a change to Ranked LP, Trading or weekend Mega Raid schedules;</li>
<li>A mobile PWA, controller or mirror-safety detail that no longer matches the current client;</li>
<li>A broken link, filter bug, image or layout issue on any PokéVersus guide page.</li></ul>
<p>Include the page URL, the version number shown in the client footer, and your browser or device so we can verify and update the guide quickly.</p>
<figure class="game-image"><a href="/assets/pokeversus/v53-modes-1280.webp" aria-label="Open full screenshot"><img src="/assets/pokeversus/v53-modes-800.webp" srcset="/assets/pokeversus/v53-modes-800.webp 800w, /assets/pokeversus/v53-modes-1280.webp 1280w" sizes="(max-width: 800px) calc(100vw - 32px), 760px" width="1280" height="800" loading="lazy" alt="PokéVersus v5.3 Game Modes screen used to check active rotations and Mega Raid weekends"></a></figure>
</section>
<section id="cannot"><h2>What we cannot help with</h2><p>We are not the game developer or support team, so we cannot recover a lost account or guest browser save, inspect external website storage, reverse bans, or process donations. Use the official links inside pokeversus.com for account or support requests.</p></section></article>'''


def build_trust(shell, write_html):
    pages = {
        'about': (
            'About the PokéVersus Guide | Megabonk.org',
            'Who writes the unofficial PokéVersus guide on Megabonk.org, how v5.3 client data is checked, asset licensing policy, and how corrections are handled.',
            about(),
        ),
        'contact': (
            'Contact the PokéVersus Guide Editors | Megabonk.org',
            'Report an outdated PokéVersus v5.3 stat, mode rotation, held item cost or broken link to the Megabonk.org guide editors.',
            contact(),
        ),
    }
    for slug, (title, desc, body) in pages.items():
        p = ROOT / 'pokeversus' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, shell(f'{P}{slug}/', title, desc, body, trust=True), encoding='utf8')
