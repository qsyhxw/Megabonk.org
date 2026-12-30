"""Spires of Azeroth 专区首页组件与信任页（SOP v3.25-3.106，02 §4 / §5.1 / 08 F9）。

任务卡、最新更新、分组入口、FAQ 都读 data/spires-of-azeroth-pages.json；9 职业预览读 data/spires-game-data.json；
导航、面包屑、页脚与登记由 register_page.py 在 build_spires_of_azeroth.py 最后一步生成。信任页零广告。"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/spires-of-azeroth/'
GAME = 'https://thewowdb.com/spiresofazeroth/'
REPO = 'https://github.com/Chrisl252/spiresofazeroth'
BUILD = '20261126a'
DESKTOP_VER = 'v1.0.6'
UPDATED = '30 December 2026'


def manifest():
    return json.loads((ROOT / 'data/spires-of-azeroth-pages.json').read_text(encoding='utf8'))


def game_data():
    return json.loads((ROOT / 'data/spires-game-data.json').read_text(encoding='utf8'))


def href(h):
    """清单里的相对写法：'#x' 与 'sub/#y' 归到专区路径，绝对路径原样。"""
    return h if h.startswith('/') else P + h


def _hub(m=None):
    from hub_components import Hub
    return Hub(m or manifest(), P, 'saz', '/assets/spires-of-azeroth/')


def hero(figure_ref=''):
    d = game_data()
    status = [
        'Browser · Windows · Mac · Linux · Android · iOS',
        f'Browser build {d["build"]} · App {d["desktop_release"]}',
        f'Updated {UPDATED}',
        f'{len(d["classes"])} classes · {len(d["cards"])} cards · {len(d["zones"])} zones · 4 Raid Bosses',
    ]
    return _hub({}).hero(
        kicker='A Classic WoW roguelike deckbuilder', title='Spires of Azeroth', sub='Guide &amp; Wiki',
        deck='Draft iconic Classic spells, read enemy intents and climb 40 Azeroth zones solo or in 2-player Co-op. '
             f'Play the original in a window below or jump straight to builds, the 51-pt talent calculator and boss counters.{figure_ref}',
        status=status, actions=[
            ('Play now ↓', '#play', False),
            ('51-Pt Talent Calculator →', f'{P}talent-calculator/', True),
            ('Best builds →', f'{P}builds/', True),
        ])


def cards(m):
    return _hub(m).cards().replace('<section class="saz-tasks" id="guides"', '<section class="saz-tasks" id="guides" data-hub-entries', 1)


def class_preview():
    """F9 真实数据预览块：从 data/spires-game-data.json 动态渲染 9 职业速览与直达各自 Build 页。"""
    d = game_data()
    items = []
    for cl in d['classes']:
        trees = ' / '.join(t['name'] for t in cl['trees'])
        items.append(
            f'<a class="saz-class-link" href="{P}builds/{cl["id"]}/">'
            f'<img class="saz-icon" src="/assets/spires-of-azeroth/icons/{cl["icon"]}.webp" width="32" height="32" alt="" loading="lazy">'
            f'<div><strong>{escape(cl["name"])}</strong>'
            f'<span>{cl["startingHp"]} HP · {cl["cardCount"]} cards · {escape(trees)}</span></div></a>'
        )
    return (
        f'<section class="saz-band" id="class-preview" data-play-background>'
        f'<h2>Pick a class build ({len(d["classes"])} Classic classes)</h2>'
        f'<p>Every class starts with 10 deck cards, 99 Gold and three Classic talent trees (324 talents total across the roster). '
        f'Compare rankings in the <a href="{P}tier-list/">Class Tier List</a> or browse all {len(d["cards"])} entries in the '
        f'<a href="{P}cards/">Cards Database</a>.</p>'
        f'<div class="saz-class-strip">{"".join(items)}</div></section>'
    )


def cheat():
    d = game_data()
    k = lambda s: f'<kbd>{s}</kbd>'
    rows = [
        ('Play a card', f'Drag it onto an enemy, or click the card and then the target. Keys {k("1")}–{k("9")} pick a card.'),
        ('Energy', 'The red orb refills every turn, so spend it before ending your turn.'),
        ('Potions', f'Press a potion in the belt and drag the arrow onto an enemy. {k("Esc")} cancels.'),
        ('Intents', 'The icon above an enemy shows its next action; a sword with a number is incoming attack damage.'),
        ('Shortcuts', f'{k("Space")} or {k("E")} ends your turn, {k("1")}–{k("3")} picks map lanes, {k("Esc")} opens Settings, {k("F")} toggles fullscreen.'),
        ('Scale & Unlocks', f'{len(d["classes"])} classes, {len(d["cards"])} total cards, {len(d["zones"])} zones, {len(d["bosses"])} final raid bosses, and 51-point talent trees.'),
    ]
    return _hub({}).cheat('Combat & progression cheat sheet', f'Verified against browser build {d["build"]} ({UPDATED}).', rows)


def updates(m):
    return _hub(m).updates()


def groups(m):
    return _hub(m).groups()


def faq(m):
    return _hub(m).faq()


def faq_questions(m):
    return _hub(m).faq_questions()


# ---------- 信任页（02 §5.1）----------
def email():
    return json.loads((ROOT / 'config/site-contact.json').read_text(encoding='utf8'))['email']


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def about():
    d = game_data()
    return f'''<article class="legal" id="guide"><header class="article-head"><span class="tag">Spires of Azeroth · About</span><h1>About the Spires of Azeroth guide</h1>
<p class="byline">Megabonk.org · Updated {UPDATED} · Browser build {d["build"]}</p></header>
<section id="who"><h2>Who runs this section</h2><p>This is an unofficial fan guide published by the editors of Megabonk.org. We are not Chrisl252, who develops Spires of Azeroth, we do not operate TheWoWDB where the browser version is hosted, and we are not Blizzard Entertainment. Warcraft names, spell icons and artwork belong to their respective owners.</p><p>Spires of Azeroth is an open-source, turn-based roguelike deckbuilder inspired by Classic World of Warcraft. It is separate from Blizzard’s MMO and separate from the real-time survival game Azeroth Survivors.</p></section>
<section id="covers"><h2>What this section covers</h2><p>The <a href="{P}">guide home</a> lets you launch the original browser game in a click-loaded window and jump to every major system: our interactive <a href="{P}talent-calculator/">51-Point Talent Calculator</a>, <a href="{P}beginners-guide/">Beginner’s Guide</a>, <a href="{P}tier-list/">Class Tier List</a>, <a href="{P}races/">10 Races &amp; Racials</a>, <a href="{P}builds/">9 class build pages</a>, dedicated Act 6 Raid Boss guides (<a href="{P}bosses/ragnaros/">Ragnaros</a>, <a href="{P}bosses/nefarian/">Nefarian</a>, <a href="{P}bosses/cthun/">C’Thun</a>, <a href="{P}bosses/kelthuzad/">Kel’Thuzad</a>), searchable databases for all {len(d["cards"])} <a href="{P}cards/">cards</a>, {len(d["relics"])} <a href="{P}relics-gear/">relics &amp; Tier 1 sets</a>, {sum(len(t["talents"]) for c in d["classes"] for t in c["trees"])} <a href="{P}talents-unlocks/">talents</a>, {len(d["zones"])} <a href="{P}bosses-zones/">zones</a>, plus <a href="{P}co-op/">2-player Co-op</a>, <a href="{P}updates/">Updates &amp; Codes Status</a>, <a href="{P}download-platforms/">Download &amp; Platforms</a> and <a href="{P}troubleshooting/">Troubleshooting</a>.</p></section>
<section id="sources"><h2>Where the data comes from</h2><ul>
<li><strong>Game data files (build {d["build"]}):</strong> class stats, card texts, upgrades, talent hook formulas, Tier 1 sets, jewellery relics, potions, unlock thresholds, 40 zones, 4 final raid bosses and co-op rules are extracted directly from the live browser build at {ext(GAME, 'thewowdb.com')}.</li>
<li><strong>Author repository:</strong> desktop, Android and unsigned iOS release packages, local Node dev-server setup and issue fixes come from {ext(REPO, 'Chrisl252/spiresofazeroth')}.</li>
<li><strong>In-game captures:</strong> interface screenshots and spell icons are captured from the public browser build to match exact menus and cards.</li></ul></section>
<section id="updates"><h2>How pages stay current</h2><p>Every content page displays its update date and build baseline. The version line on the download page and footer tracks the author’s browser build ({d["build"]}) and latest GitHub release ({d["desktop_release"]}). When a new build changes cards, talent trees or platform packages, the structured data file and generated pages are rebuilt together.</p></section>
<section id="corrections"><h2>Found something wrong?</h2><p>Send the page URL, the host you used (the original site, our game window or an app package), the build or release version shown and what you saw through our <a href="{P}contact/">contact page</a>.</p></section></article>'''


def contact():
    mail = email()
    return f'''<article class="legal" id="guide"><header class="article-head"><span class="tag">Spires of Azeroth · Contact</span><h1>Contact the Spires of Azeroth guide editors</h1>
<p class="byline">Updated {UPDATED}</p></header>
<section id="write"><h2>Email</h2><p>Write to <a href="mailto:{mail}?subject=%5BSpires%20of%20Azeroth%5D%20Guide%20feedback">{mail}</a>. Useful reports for this section:</p><ul>
<li>A card value, talent rank, boss move or unlock threshold that changed in a newer build;</li>
<li>A download package, iOS sideloading note or version label that needs updating;</li>
<li>A co-op rule or troubleshooting fix that changed after a patch;</li>
<li>A broken link, icon, filter or layout issue on any Spires of Azeroth page.</li></ul>
<p>Include the page URL, the host (original site, our game window or an app package), the build or release version shown and your browser or operating system.</p></section>
<section id="cannot"><h2>What we cannot help with</h2><p>We are not the game’s developer or official support, so we cannot recover a lost local save, access storage on another website or modify the game client. For game bugs and releases, use the project’s own {ext(REPO, 'GitHub repository')} and follow our <a href="{P}download-platforms/#saves">save backup steps</a>.</p></section></article>'''


def build_trust(shell, write_html):
    pages = {
        'about': ('About the Spires of Azeroth Guide | Megabonk.org',
                  'Who writes the unofficial Spires of Azeroth guide on Megabonk.org, where the build 20261126a card and talent data comes from, and how pages stay updated.', about()),
        'contact': ('Contact the Spires of Azeroth Guide Editors | Megabonk.org',
                    'Report an outdated card value, talent path, download route or layout issue in the Spires of Azeroth guide on Megabonk.org.', contact()),
    }
    for slug, (title, desc, body) in pages.items():
        p = ROOT / 'spires-of-azeroth' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, shell(f'{P}{slug}/', title, desc, body, trust=True), encoding='utf8')
