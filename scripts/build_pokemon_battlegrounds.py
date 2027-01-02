"""PB Ranked original-host entry & Pokémon Battlegrounds hub + inner guides builder.

Never embed the publisher's DENY-protected client.
专区主题（theme.css/hub.css）、首页组件、清单驱动的导航与页脚见 SOP v3.46。
首页任务卡/更新/分组/FAQ 读 data/pokemon-battlegrounds-pages.json；
实时 Meta 预览与内页 Tier List 读 data/pokemon-battlegrounds-tier-data.json；
导航、面包屑、相关任务、页脚与登记由 register_page.py 最后一步生成。"""
from pathlib import Path
import json
import re
import subprocess
import sys
from html import escape, unescape
from guide_images import decorate
from play_recommendations import recommendations, stylesheet
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/pokemon-battlegrounds/'
GAME = 'https://pbranked.com/'
OLD_HOST = 'ranked.pokemonbattlegrounds.com'
CHANNEL = 'https://pokemonbattlegrounds.com/'
CHECKED = '5 November 2026'
ADDRESS_CHECKED = '22 November 2026'
MODES_CHECKED = '3 January 2027'
ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


def manifest():
    return json.loads((ROOT / 'data/pokemon-battlegrounds-pages.json').read_text(encoding='utf-8'))


def tier_data():
    return json.loads((ROOT / 'data/pokemon-battlegrounds-tier-data.json').read_text(encoding='utf-8'))


def hub(m):
    from hub_components import Hub
    return Hub(m, ROUTE, 'pbg', '/assets/pokemon-battlegrounds/')


def shell(route, page, body_cls, extra_css, main, og_type='article', fmt=''):
    """首页与信任页共用外壳：只加载本专区 theme.css（首页另加 hub.css），导航/页脚留空由 register_page.py 填充。"""
    t, d = escape(page['title']), escape(page['description'], quote=True)
    fmt_attr = f' data-format="{fmt}"' if fmt else ''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{t}</title><meta name="description" content="{d}">
<link rel="canonical" href="https://megabonk.org{route}"><meta property="og:type" content="{og_type}"><meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="https://megabonk.org{route}"><meta property="og:image" content="https://megabonk.org/assets/pokemon-battlegrounds/login-panel-640.webp">
<link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/pokemon-battlegrounds/theme.css">{extra_css}</head>
<body class="guide-layout pbg-theme {body_cls}"{fmt_attr}><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="{ROUTE}"><span>Pokémon Battlegrounds<small>Unofficial PB Ranked guide</small></span></a><nav class="desktop-nav" aria-label="Pokémon Battlegrounds tasks"></nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Pokémon Battlegrounds tasks"></nav></details></div></header>
{main}<footer class="footer"></footer></body></html>'''


def table(label, head, rows):
    th = ''.join(f'<th scope="col">{h}</th>' for h in head)
    tr = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<div class="table-wrap" tabindex="0" role="region" aria-label="{label}"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def ext(url, label):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def hero():
    status = ['Browser · free · real-time', 'Sign-in: Discord or Google', f'Updated {MODES_CHECKED}', 'Unofficial fan guide']
    sts = ''.join(f'<li>{s}</li>' for s in status)
    return f'''<header class="pbg-hero" id="guide" data-play-background><div><p class="pbg-kicker eyebrow">PB Ranked · Independent start guide</p>
<h1>Pokémon Battlegrounds<span class="pbg-h1-sub">Guide &amp; Wiki</span></h1>
<p class="pbg-deck">The playable game from the Pokémon Battlegrounds animation channel is <strong>PB Ranked</strong>: real-time battles in your browser. It now lives at <strong>pbranked.com</strong> and asks you to <strong>sign in with Discord or Google</strong> before your first match.</p>
<ul class="pbg-status" aria-label="Game status">{sts}</ul>
<div id="play"><div class="hero-actions"><a class="button" href="{GAME}" target="_blank" rel="noopener noreferrer">Open PB Ranked ↗<span class="sr-only"> (opens in a new tab)</span></a><a class="button secondary" href="/pokemon-battlegrounds/tier-list/">3v3 Tier List →</a></div>
<p class="pbg-dest">Destination: pbranked.com. The publisher blocks embedding, so the game opens in its own tab. By Megabonk.org · Unofficial guide.</p></div></div><!--PB_ENTRY_FIGURE--></header>'''


def meta_preview():
    """F9 首页真实数据预览块 + 3 个高频单实体深度 Build 专页与 ?param= 快捷直达条。"""
    td = tier_data()
    m3 = td['modes']['master_3v3']
    m6_by = {r['key']: r for r in td['modes']['master_6v6']['list']}
    m3_by = {r['key']: r for r in m3['list']}
    top5 = m3['list'][:5]
    items = []
    build_routes = {
        'armarouge': '/pokemon-battlegrounds/builds/armarouge/',
        'magearna': '/pokemon-battlegrounds/builds/magearna/',
        'zapdosRG': '/pokemon-battlegrounds/builds/zapdos/',
    }
    for r in top5:
        wr = f"{r['win_rate']:.1f}% WR" if r['win_rate'] is not None else '—'
        href = build_routes.get(r['key'], f'/pokemon-battlegrounds/tier-list/#fighter-{escape(r["key"], quote=True)}')
        items.append(
            f'<li><a href="{href}">'
            f'<img class="pbg-icon" src="{escape(r["icon"], quote=True)}" width="30" height="30" alt="" loading="lazy">'
            f'<div><strong>#{r["rank"]} {escape(r["name"])}</strong><span>{r["usage"]:.1f}% · {wr}</span></div></a></li>'
        )
    arm, mag, zap = m3_by['armarouge'], m3_by['magearna'], m3_by['zapdosRG']
    arm_all = {r['key']: r for r in td['modes']['all_3v3']['list']}['armarouge']
    zap6 = m6_by['zapdosRG']
    mag_mega = f"{mag['mega_rate']:.0f}%" if mag.get('mega_rate') is not None else '99%'
    featured_builds = (
        f'<div class="pbg-builds-strip" aria-label="Featured fighter build guides">'
        f'<a class="pbg-build-mini" href="/pokemon-battlegrounds/builds/armarouge/">'
        f'<div class="pbg-build-mini-top"><img class="pbg-icon" src="{escape(arm["icon"], quote=True)}" width="30" height="30" alt="" loading="lazy"><strong>Armarouge Build</strong></div>'
        f'<span>#1 All-Player 3v3 ({arm_all["usage"]:.1f}%) &amp; #{arm["rank"]} Master ({arm["usage"]:.1f}%) · Meteor Beam + Armor Cannon core.</span>'
        f'<em>Open Armarouge Build →</em></a>'
        f'<a class="pbg-build-mini" href="/pokemon-battlegrounds/builds/magearna/">'
        f'<div class="pbg-build-mini-top"><img class="pbg-icon" src="{escape(mag["icon"], quote=True)}" width="30" height="30" alt="" loading="lazy"><strong>Mega Magearna Build</strong></div>'
        f'<span>S-tier ({mag["win_rate"]:.1f}% early Master WR, {mag_mega} Mega) · Calm Mind + Flash Cannon + gimmick-free partners.</span>'
        f'<em>Open Magearna Build →</em></a>'
        f'<a class="pbg-build-mini" href="/pokemon-battlegrounds/builds/zapdos/">'
        f'<div class="pbg-build-mini-top"><img class="pbg-icon" src="{escape(zap["icon"], quote=True)}" width="30" height="30" alt="" loading="lazy"><strong>Zapdos 580-BST Build</strong></div>'
        f'<span>#1 Master 6v6 ({zap6["usage"]:.1f}%) &amp; #{zap["rank"]} Master 3v3 ({zap["usage"]:.1f}%) · leaves your Mega slot open.</span>'
        f'<em>Open Zapdos Build →</em></a>'
        f'</div>'
    )
    total = td['roster_total']
    playable_total = td.get('roster_playable_total', total)
    return (
        f'<section class="pbg-meta-preview" id="meta-snapshot" data-play-background>'
        f'<div class="pbg-meta-head"><h2>Current 3v3 Master Ball+ Meta &amp; Top Builds</h2>'
        f'<p>14-day early-January ladder snapshot ({m3["teams"]:,} teams · {total} main fighters / {playable_total} playable with pre-evos)</p></div>'
        f'<ul class="pbg-meta-strip">{"".join(items)}</ul>'
        f'{featured_builds}'
        f'<div class="pbg-meta-foot">'
        f'<a class="button secondary" href="/pokemon-battlegrounds/team-builder/?preset=armarouge-zapdos-magearna">Open 3v3 Team Builder →</a>'
        f'<a href="/pokemon-battlegrounds/tier-list/?mode=master_3v3&amp;sort=winrate#all-fighters">Sort {total} fighters by Win Rate</a>'
        f'<a href="/pokemon-battlegrounds/tier-list/?filter=free-legend&amp;sort=usage#all-fighters">Gimmick-free legends</a>'
        f'<a href="/pokemon-battlegrounds/tier-list/?mode=master_6v6#all-fighters">6v6 Master Meta</a>'
        f'<a href="/pokemon-battlegrounds/ranks/">Ranks &amp; Elo rules</a>'
        f'</div></section>'
    )


def cheat():
    k = lambda s: f'<kbd>{s}</kbd>'
    rows = [('Move', f'{k("W")} {k("A")} {k("S")} {k("D")} in Manual.'),
            ('Call a move', f'{k("1")}–{k("4")}, in Auto or Manual.'),
            ('Dodge · Guard', f'{k("Space")} dodge; {k("Shift")} / {k("G")} guard.'),
            ('Bench · Mega', f'{k("Z")} {k("X")} {k("C")} switch; {k("M")} Mega Evolves.')]
    dl = ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in rows)
    return (f'<section class="pbg-cheat" id="cheat" data-play-background><h2>Default keys</h2><p>Open the controller icon in the game to rebind keys or plug in an Xbox, PlayStation or Switch Pro controller. <a href="/pokemon-battlegrounds/ranks/#controls-table">Full keyboard &amp; controller table →</a></p><dl>{dl}</dl></section>')


def sections():
    sec = lambda sid, body: f'<section class="pbg-sec" id="{sid}" data-play-background>{body}</section>'
    out = []
    out.append(sec('address', f'''<h2>Use the new address: pbranked.com</h2>
<p class="pbg-notice"><strong>PB Ranked has a new address.</strong> The old {OLD_HOST} address forwards to pbranked.com and brings your account, rank, teams and settings with it. Use {ext(GAME, 'pbranked.com')} directly.</p><p><strong>Where to play:</strong> in a web browser at pbranked.com on PC, Android or iPhone. It is a standalone browser game—not a Roblox experience, Steam app or itch.io download—with no official APK, store app or offline mode (even Solo modes run on the server). See the <a href="/pokemon-battlegrounds/mobile/">Mobile, PC &amp; Download Guide</a> for iPhone Home Screen full-screen setup and Light graphics settings.</p>
<p>If you see a gallery of animated battles or a Masters Eight ballot, you are on the channel website, not the PB Ranked client. The channel site is a different destination; see <a href="#which-game">the table below</a>.</p>'''))
    out.append(sec('start', '''<h2>Start with the right account and mode</h2><p><strong>Choose Solo play → Tutorial for a guided 5-minute battle covering every mechanic (nothing counts), Dojo to rehearse a single move, or Practice vs bot for a full match without rating risk.</strong> You will need to sign in before choosing your Pokémon and entering practice.</p><ol><li><strong>Open the game.</strong> Use the button at the top of this page; it opens pbranked.com in a new tab.</li><li><strong>Check whether you are returning.</strong> Existing players should sign in with the same Discord or Google account. New players are prompted to pick a trainer name of 2–16 characters and a trainer before signing in. Some trainers unlock through Star Road challenge stars or seasonal rank tiers; see <a href="/pokemon-battlegrounds/ranks/#stars-mastery">all trainer unlocks</a>.</li><li><strong>Read the help before queuing.</strong> The top-bar <strong>?</strong> opens How battles work even on the sign-in screen (with a direct link to <em>Play the tutorial</em> at the bottom). Use the controller icon to inspect current key bindings.</li><li><strong>After sign-in, build your team, then try Tutorial or Practice vs bot → Easy.</strong> For 3v3, Your team shows three slots plus one Gimmick slot (with <strong>Filters</strong> by Generation, Usage tier, Type, Mega and G-Max, a <strong>⇄</strong> stage switcher on fighter cards to pick any of the 412 pre-evolution forms, and copy/paste <strong>team codes</strong> right under Your team). Check the <a href="/pokemon-battlegrounds/tier-list/">3v3 &amp; 6v6 Tier List</a> for top-performing picks and held items, then use <strong>Find battle</strong> when you are ready for live matches.</li></ol><p>If you cannot reach the team screen, use the original client’s help or choose <a href="#more-games">another browser game</a>. PB Ranked requires Discord or Google sign-in with no guest login.</p>'''))
    out.append(sec('ranked', '<h2>Solo play, Online modes &amp; rating</h2>'
                   '<p>PB Ranked splits its modes into <strong>Solo play</strong> and <strong>Online play</strong> right on the start screen (both require an internet connection):</p>'
                   + table('PB Ranked Solo and Online modes', ['Category', 'Modes', 'What to expect'], [
                       ['Solo play', 'Hollen Adventure', 'Opened to all players after the channel reached 250 YouTube members (find it under Solo play → Hollen Adventure; progress saves to your account). Explore a full region, catch Pokémon, challenge Gyms and optionally run Nuzlocke rules.'],
                       ['Solo play', 'Hollen Speedruns', 'Open the leaderboard from Solo play or Community, and start an Any% run from the Speedrun card on Hollen’s title screen. Server-kept in-game time pauses during loads, title screens and time away, records splits at all 8 gym badges and the Champion, uses the same seed for everyone, bans trading/PvP/other-save transfers (dialogue skips allowed) and replay-verifies top-20 boss battles (WR holders earn a profile WR badge).'],
                       ['Solo play', 'Battle Tower', 'Draft a team and climb floor by floor under one-run, one-life survival rules.'],
                       ['Solo play', 'Tutorial', 'A guided battle (~5 minutes) that walks through every mechanic one step at a time; nothing counts.'],
                       ['Solo play', 'Dojo', 'Choose a stationary dummy to check range, loop one move to practice a dodge, then let the dummy fight back. Results do not count or get sent.'],
                       ['Solo play', 'Practice vs bot · PB Grid', 'Test your Online play team (or a random team) against Easy–Hardest bots with no rating at stake, or solve the daily PB Grid Pokémon puzzle.'],
                       ['Online play', 'Ranked · Friendly · Tournaments', 'Climb each format’s monthly ladder from Beginner 4 (0 pts) to Master Ball (600 pts → Elo 1000+) and Champion, or join private Friendly rooms and Tournaments (Single/Double elimination or Round robin across 3v3, 6v6, Doubles, Tag Team or Free-for-all for up to 64 players, including Anything goes, Catch &amp; Evolve [3–6 rounds, 1–5 min team time, Bo1/Bo3] and custom Entry rules such as Monotype, No Paradox, No Megas, No legendaries, BST caps, type limits and banned fighters) with no rating change.'],
                   ])
                   + '<p>The time limit is 4 minutes for 3v3 and 7 minutes for 6v6, turning into sudden death in the last quarter (up to 4× damage), and ends with the team that has more HP left. The main menu also houses <strong>Smeargle’s sketchbook</strong> (use Sketch in real or bot battles to store up to 8 enemy moves and pick up to 4 in the team builder), <strong>Tickets &amp; Shiny Pokémon</strong> (earn Tickets from battles, roll 1 Ticket for Shards or a Shiny, trade duplicate Shinies for Shards in the Shiny Shop to buy any unowned Shiny including Legendaries, or unlock a fighter’s Shiny free via Master Mastery + 3 Win Stars in Ranked/Tournaments), Community (Friends, Leaderboard, Hollen speedruns, daily 24-hour Vote next fighter, Move visuals tier list) and Stats (Recent battles with 24-hour replays and 9:16/16:9 Share video export, My fighters, Trophy room and Usage stats), while Battle Royale is currently unavailable. See the full <a href="/pokemon-battlegrounds/ranks/">Ranks, Elo, Stars &amp; Battle Rules guide</a> for exact division thresholds, Elo decay, Shiny unlocks and status durations.</p>'))
    out.append(sec('controls', '<h2>Choose Auto, called moves or full Manual control</h2><p>PB Ranked’s in-game help describes three control options. Try Auto first, then take over attacks or movement when you are ready.</p>' + table('PB Ranked control choices', ['Your choice', 'What the client says it does', 'What to do next'], [
        ['Auto', 'Your Pokémon moves, dodges and chooses attacks itself. You can still call one of its four moves.', 'Watch cooldown and range. A glowing move button means ready and in range; a called move waits for the current attack to finish.'],
        ['Auto movement, your attacks', 'Turning off <strong>Auto attacks for me</strong> keeps automatic movement and dodging, but attacks only when you call a move.', 'Look under your trainer settings after sign-in. Best hybrid option for phone touchscreens.'],
        ['Manual', 'Press Auto to switch to Manual. You steer (keys, arena drag or the landscape touch stick), call attacks and trigger Dodge yourself (a quick dash once every 1.5 s).', 'Default keys use WASD movement, 1–4 moves and Space dodge. Enable <em>Start every battle in Manual</em> under trainer settings once comfortable.']]) + '<p><strong>Guard (Auto &amp; Manual):</strong> press Guard (<kbd>Shift</kbd>/<kbd>G</kbd>) to brace for 0.5 seconds; catching a hit in that window cuts damage by 65% and reduces knockback for as long as that attack keeps hitting (such as a whole Hyper Beam). Guard cannot start once you are already being hit. On Manual a caught hit resets Guard immediately while a miss waits 3 seconds; on Auto it waits 3 seconds either way.</p><p><strong>Limited moves:</strong> a healing move restores 30% of max HP and each fighter can heal twice per battle; stat-raising moves (such as Swords Dance or Curse) work twice per stay on the field (switch out and back in to reset); Protect waits 3 seconds longer after each use, resetting to 7 seconds on a switch.</p><p><strong>Deoxys mid-battle Forme switching:</strong> Deoxys can shift in real time into Attack Forme (6 s), Defense Forme (8 s; Guard cuts 80% damage) or Speed Forme (8 s; +25% walk speed and 20% faster move cooldowns) via <kbd>I</kbd>/<kbd>O</kbd>/<kbd>P</kbd> (or cycling with <kbd>M</kbd>), followed by an 18 s cooldown per forme (14 s for Speed).</p><p><strong>Trainer settings:</strong> under your trainer (top right) you can toggle <em>Auto attacks for me</em>, <em>Auto guard for me</em>, <em>Don’t queue presses</em>, <em>Start every battle in Manual</em>, <em>Quick phrases</em>, <em>Calm camera</em> (no screen shake or zoom), <em>Full screen battles</em>, <em>Language</em> (<strong>English</strong> or <strong>中文（简体）</strong>), <em>Graphics</em> (Auto / Light for weak phones / Full), <em>Battle layout</em> (Auto / Vertical / Landscape), touchscreen <em>Phone buttons</em> (Move and resize), <em>Battle view</em> (<strong>2D</strong> or <strong>3D (beta)</strong> with behind-Pokémon or side camera) and custom trainer portraits. See our <a href="/pokemon-battlegrounds/mobile/#settings">Mobile Settings Guide</a> for weak-phone tuning.</p><p>Controllers (Xbox, PlayStation, Switch Pro) work automatically when plugged in or paired; Z/X/C switch bench slots and M triggers Mega Evolution, Gigantamax or Greninja’s Battle Bond. See every binding in the <a href="/pokemon-battlegrounds/ranks/#controls-table">Controls table</a>.</p><p><strong>Leaving the tab is not a pause.</strong> Your team keeps fighting if you leave a match, and you lose if you are absent when it ends.</p>'))
    out.append(sec('account', f'''<h2>Account safety &amp; progress boundaries</h2><p><strong>Is PB Ranked safe to log in?</strong> The project’s privacy notice (updated 1 November 2026) explains that Discord or Google sign-in shares only an account ID rather than your password. PB Ranked keeps your trainer, rating, win/loss record, Hollen save and match history on its server, while settings, teams and a sign-in code stay in your browser’s local storage. Always verify you are on <strong>pbranked.com</strong> and never download third-party APKs.</p><p>Return using the same sign-in provider and account. PB Ranked, Poké Arena 2D, Apex Arena and PokeBonk do not share trainers, teams, saves or ratings. Ratings reset at the start of each monthly season.</p><p><strong>One active session at a time:</strong> if the client displays “You are playing in another tab or on another device,” click <em>Play here</em> to take over on your current tab so matches and local settings do not conflict.</p><p>For account bans or game issues, use <strong>Report a problem</strong> in the original client, or email <a href="mailto:stinsonoscar@gmail.com">PB Ranked developer email ↗</a> with your trainer name. Do not send passwords or sign-in codes. Megabonk.org cannot recover an original-game account.</p>'''))
    out.append(sec('which-game', '<h2>Tell PB Ranked apart from other Pokémon battle projects</h2>' + table('Identify Pokémon Battlegrounds and separate fan games', ['Project', 'Recognize the destination', 'Use this route'], [
        ['PB Ranked', 'pbranked.com; real-time browser battles from the animation channel.', '<a href="#play">Original-game launch above</a>'],
        ['Pokémon Battlegrounds channel', 'pokemonbattlegrounds.com; animated match gallery and voting, rather than the ranked client.', ext(CHANNEL, 'Pokémon Battlegrounds · channel website')],
        ['Pokémon Apex Arena', 'pokemonapexarena.com; its creator explicitly describes a separate fan project inspired by the Battlegrounds videos.', ext('https://pokemonapexarena.com/', 'Pokémon Apex Arena · separate project')],
        ['Poké Arena 2D', 'pokearena2d.com; a separate arena game with its own Training setup, controls and progress.', '<a href="/pokearena-2d/">Original game &amp; Training guide</a>'],
        ['PokeBonk / PokéSurvivor', 'Pokémon-themed survival games with hordes and run progression, rather than this ranked client.', '<a href="/pokebonk/play/">PokeBonk</a> · <a href="/poke-survivor/play/">PokéSurvivor</a>']]) + '<p>Apex Arena’s creator identifies it as a separate project inspired by the channel. PB Ranked is also not hosted on Roblox—any Roblox experience using a similar name is unrelated; open the real-time browser client at pbranked.com instead.</p>'))
    return out


def client_checks():
    return f'''<section class="pbg-sec" id="sources" data-play-background><h2>Check the client before playing</h2>
<p>At pbranked.com, look for Solo play and Online play after signing in. For guided practice or training without a recorded result, choose Tutorial or Dojo. If you see Play here, check for an active session on your other device before switching.</p>
<p>Updated {MODES_CHECKED} from the current pbranked.com client, public usage stats and in-game Guide. Official pages do not publish a formal full-release date.</p></section>'''


def homepage(m):
    h = hub(m)
    s = sections()
    body = hero() + h.cards() + meta_preview() + cheat() + ''.join(s) + h.updates() + h.groups() + h.faq() + client_checks() + recommendations('pokemon-battlegrounds')
    return f'<main class="wrap" id="main">{body}</main>', h.faq_questions()


def accessible_links(html):
    """外链文字补上无障碍说明（不触发 content_gate 禁用句式）。"""
    def fix(match):
        tag, text = match.groups()
        if 'target="_blank"' not in tag or 'aria-label=' in tag or 'sr-only' in text:
            return match[0]
        label = escape(unescape(text).strip() + ' — external link', quote=True)
        return tag[:-1] + f' aria-label="{label}">' + text + '</a>'
    return re.sub(r'(<a\b[^>]*>)([^<]*(?:<span[^>]*>.*?</span>)?)</a>', fix, html)


def sync_sitemap_dates(m):
    """同步本专区实质更新页的 sitemap.xml lastmod 与 data/content-dates.json，保留原文件行尾与其他专区日期。"""
    sp = ROOT / 'sitemap.xml'
    if sp.exists():
        raw = open(sp, encoding='utf-8', newline='').read()
        new = raw
        for p in m['pages']:
            if not p.get('updated'):
                continue
            loc = m['site'] + ROUTE + (p['slug'] + '/' if p['slug'] else '')
            pat = rf'(<loc>{re.escape(loc)}</loc>\s*<lastmod>)([^<]*)(</lastmod>)'
            new = re.sub(pat, rf'\g<1>{p["updated"]}\g<3>', new)
        if new != raw:
            with open(sp, 'w', encoding='utf-8', newline='') as f:
                f.write(new)

    cp = ROOT / 'data/content-dates.json'
    if cp.exists():
        raw = open(cp, encoding='utf-8', newline='').read()
        eol = '\r\n' if '\r\n' in raw else '\n'
        d = json.loads(raw)
        changed = False
        for p in m['pages']:
            if not p.get('updated'):
                continue
            k = m['site'] + ROUTE + (p['slug'] + '/' if p['slug'] else '')
            if d.get(k) != p['updated']:
                d[k] = p['updated']
                changed = True
        if changed:
            text = (json.dumps(d, ensure_ascii=False, indent=2) + '\n').replace('\n', eol)
            with open(cp, 'w', encoding='utf-8', newline='') as f:
                f.write(text)


def sync_integrations_tools(tool_hash, tb_hash):
    """确保 config/integrations.json 中 pbg-tier-tools 与 pbg-team-builder 的哈希与当前本地脚本保持同步。"""
    ip = ROOT / 'config/integrations.json'
    raw = open(ip, encoding='utf-8', newline='').read()
    eol = '\r\n' if '\r\n' in raw else '\n'
    d = json.loads(raw)

    specs = [
        (
            'pbg-tier-tools',
            '2026-12-21 PB Ranked /buquan local 4-mode tier list filter, sort, URL sync and anchor unlock script; no network or storage.',
            'pokemon-battlegrounds/tier-list/index.html',
            f'/assets/pokemon-battlegrounds/tier-list.js?v={tool_hash}',
        ),
        (
            'pbg-team-builder',
            '2026-12-30 PB Ranked /buquan local 3v3/6v6 Team Builder, 600-BST gimmick/item validator and URL share script; zero storage or network.',
            'pokemon-battlegrounds/team-builder/index.html',
            f'/assets/pokemon-battlegrounds/team-builder.js?v={tb_hash}',
        ),
    ]
    for entry_id, auth, inc, want_src in specs:
        entry = next((it for it in d['integrations'] if it['id'] == entry_id), None)
        if entry is None:
            entry = {
                'id': entry_id,
                'kind': 'functional',
                'enabled': True,
                'authorization': auth,
                'include': [inc],
                'exclude': [],
                'checks': [{
                    'tag': 'script',
                    'attrs': {'src': want_src},
                    'boolean_attrs': ['defer'],
                    'location': 'head',
                    'count': 1,
                }],
            }
            d['integrations'].append(entry)
        else:
            entry['include'] = [inc]
            entry['checks'][0]['attrs']['src'] = want_src
    text = (json.dumps(d, ensure_ascii=False, indent=2) + '\n').replace('\n', eol)
    if text != raw:
        with open(ip, 'w', encoding='utf-8', newline='') as f:
            f.write(text)


def build():
    m = manifest()
    from pbg_pages import build_all as build_inner, INNER_FAQS
    from pbg_builds import build_all as build_extra, BUILDS_FAQS
    import game_seo

    all_faqs = dict(INNER_FAQS)
    all_faqs.update(BUILDS_FAQS)

    # Keep protected homepage TDK/H1/canonical untouched (00 §5A)
    page = {'title': 'Pokémon Battlegrounds: Original Game & Start Guide', 'description': 'Find PB Ranked, the Pokémon Battlegrounds browser game, at its new address. Check its sign-in requirement, Auto and Manual controls, and the correct original-game link.'}
    main, questions = homepage(m)

    # Sync data/game-seo.json & pages_list.txt BEFORE write_html so game_seo.edit uses up-to-date FAQ questions
    register_seo(questions, [{'rel': k, 'questions': v} for k, v in all_faqs.items()], m)
    game_seo.settings.cache_clear()

    html = shell(ROUTE, page, 'pbg-hub', '<link rel="stylesheet" href="/assets/pokemon-battlegrounds/hub.css">', main, 'website', fmt='hub')
    html = html.replace('</head>', ADS + '</head>', 1)
    html = decorate(ROUTE, stylesheet(html))
    figure = re.search(r'<figure class="game-image.*?</figure>', html, re.S)
    if not figure:
        raise RuntimeError('PB Ranked requires its reviewed login figure')
    html = html[:figure.start()] + html[figure.end():]
    html = html.replace('<!--PB_ENTRY_FIGURE-->', figure[0], 1)
    html = accessible_links(html)
    target = ROOT / 'pokemon-battlegrounds/index.html'
    target.parent.mkdir(exist_ok=True)
    write_html(target, html, encoding='utf-8')

    # Build 3 core guides (tier-list, mobile, ranks) + Team Builder & 3 single-entity builds
    inner_meta = build_inner() + build_extra()

    # Build trust pages (about, contact)
    from pbg_trust import build as build_trust
    build_trust(shell)
    for slug in ('about', 'contact'):
        fp = ROOT / 'pokemon-battlegrounds' / slug / 'index.html'
        fp.write_text(accessible_links(fp.read_text(encoding='utf-8')), encoding='utf-8', newline='\n')

    root_entry()
    privacy()

    # Sync nav, breadcrumbs, related tasks, footer, sitemap, integrations via register_page.py
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'pokemon-battlegrounds'], check=True, stdout=subprocess.DEVNULL)
    sync_sitemap_dates(m)
    tool_hash = next(x['tool_hash'] for x in inner_meta if 'tool_hash' in x)
    tb_hash = next(x['tb_hash'] for x in inner_meta if 'tb_hash' in x)
    sync_integrations_tools(tool_hash, tb_hash)
    register_seo(questions, inner_meta, m)
    game_seo.settings.cache_clear()

    for fp in (ROOT / 'pokemon-battlegrounds').rglob('index.html'):
        t0 = fp.read_text(encoding='utf-8')
        n0 = game_seo.edit(fp, t0)
        if n0 != t0:
            fp.write_text(n0, encoding='utf-8', newline='\n')
    print('Built PB Ranked home, 7 inner guides (tier-list, team-builder, 3 fighter builds, mobile, ranks) and About/Contact; registries synced.')


def root_entry():
    target = ROOT / 'index.html'
    html = target.read_text(encoding='utf-8')
    if 'id="pokemon-battlegrounds-game-entry"' not in html and '<div class="route-grid">' in html:
        new = html.replace('<div class="route-grid">', '<div class="route-grid"><a class="route-card" id="pokemon-battlegrounds-game-entry" href="/pokemon-battlegrounds/"><h3>Pokémon Battlegrounds</h3><p>Find PB Ranked at its new address. Check the sign-in requirement, Auto/Manual choices and separate fan-game identities.</p><span class="route-link">Original game &amp; start guide →</span></a>', 1)
        if new != html:
            write_html(target, new, encoding='utf-8')


def register_seo(questions, inner_meta, m):
    """首页与内页 FAQ 登记到 data/game-seo.json，全部本专区 URL 补进 pages_list.txt（保持原行尾）。"""
    f = ROOT / 'data/game-seo.json'
    raw = open(f, encoding='utf-8', newline='').read()
    eol = '\r\n' if '\r\n' in raw else '\n'
    d = json.loads(raw)
    d['pages']['pokemon-battlegrounds/index.html'] = {
        'questions': list(questions),
        'faq_review': 'Hub FAQ from data/pokemon-battlegrounds-pages.json (v3.46 F9); visible answers and FAQPage share one source (2026-12-21).',
        'language_review': 'No equivalent language page identified; do not map unrelated topics.',
        'reviewed_candidates': list(questions),
    }
    for item in inner_meta:
        d['pages'][item['rel']] = {
            'questions': list(item['questions']),
            'faq_review': 'Inner guide FAQ from scripts/pbg_pages.py (v3.46); visible answers and FAQPage share one source (2026-12-21).',
            'language_review': 'No equivalent language page identified; do not map unrelated topics.',
            'reviewed_candidates': list(item['questions']),
        }
    new = (json.dumps(d, ensure_ascii=False, indent=2) + '\n').replace('\n', eol)
    if raw != new:
        with open(f, 'w', encoding='utf-8', newline='') as out:
            out.write(new)

    pl = ROOT / 'pages_list.txt'
    text = open(pl, encoding='utf-8', newline='').read()
    pl_eol = '\r\n' if '\r\n' in text else '\n'
    want_urls = [m['site'] + ROUTE + (p['slug'] + '/' if p['slug'] else '') for p in m['pages']]
    add = ''.join(f'{u}{pl_eol}' for u in want_urls if u not in text)
    if add:
        with open(pl, 'a', encoding='utf-8', newline='') as out:
            out.write(add)


def privacy():
    """站级隐私页本专区一节：保持原行尾，不经 write_html 重排。"""
    f = ROOT / 'privacy-policy.html'
    s = open(f, encoding='utf-8', newline='').read()
    section = ('<h2 id="pokemon-battlegrounds">Pokémon Battlegrounds external game links</h2><p>Updated 22 November 2026. Our guide opens pbranked.com in a new tab. The publisher prohibits remote embedding; this guide does not load its game client, handle its sign-in, or provide an account/save service. '
               'Following the link connects you to the original project and any login provider you choose there, under their own policies. Screenshots on this guide are local files. '
               'The guide inherits the site’s existing AdSense and site-wide Umami integrations described above; its About and Contact pages carry no advertising.</p>')
    m = re.search(r'<h2 id="pokemon-battlegrounds">.*?</p>', s, re.S)
    if m:
        new = s[:m.start()] + section + s[m.end():]
    else:
        new = s.replace('</body>', section + '</body>', 1)
    if new != s:
        with open(f, 'w', encoding='utf-8', newline='') as out:
            out.write(new)


if __name__ == '__main__':
    build()
