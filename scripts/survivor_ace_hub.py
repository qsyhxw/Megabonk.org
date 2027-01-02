"""Survivor: Ace hub, Japanese beginner guide, and Japanese weapons/equipment guide."""
import json
from pathlib import Path

from build_pokebonk import ext, section, table
from survivor_ace_tools import (
    DATA,
    PATCH,
    UPDATED,
    action_strip,
    copy_code_table,
    fig,
    media_gallery,
)

P = '/survivor-ace/'
A = '/assets/survivor-ace/'
JP = P + 'ja/beginners-guide/'
JP_W = P + 'ja/weapons-equipment/'
JP_D = P + 'ja/drones/'
JP_PF = P + 'ja/pilots-fighters/'
JP_GA = P + 'ja/guild-account-guide/'
ZH_W = P + 'zh-hant/weapons-equipment/'
ZH_PF = P + 'zh-hant/pilots-fighters/'


def hub(shell):
    n_act = len(DATA['codes']['active'])
    n_exp = len(DATA['codes']['expired'])
    intro = f'''<header class="hub-hero" id="guide"><div class="wrap hero-grid"><div class="hero-copy"><span class="tag">Unofficial fan guide</span><h1>Survivor: Ace<br>Guides</h1><p class="lead">Fly, dodge and build your next attempt. Survivor: Ace is Gorilla Studio’s mobile aerial roguelike, also called 噠噠戰機, ダダエース and 탕탕 에이스. It is a separate game from Survivor.io.</p><ul class="status-row" aria-label="Game status"><li>iOS &amp; Android</li><li>Free · ads &amp; purchases</li><li>Gorilla Studio</li><li class="flag">{PATCH} · Updated Jan 2, 2027</li></ul><div class="actions"><a class="button" href="{P}build-planner/">Build Planner →</a><a class="button secondary" href="{P}codes/">Gift codes ({n_act} active) →</a><a class="button secondary" href="{P}tier-list/">Tier list &amp; filters →</a></div></div><figure class="hero-art"><img src="{A}images/ace-en-800.webp" srcset="{A}images/ace-en-800.webp 800w, {A}images/ace-en-1080.webp 1080w" sizes="(max-width:900px) 100vw, 460px" width="800" height="1731" fetchpriority="high" alt="Survivor: Ace combat screen: a purple fighter with a cowboy-hat cat pilot fires yellow shots at green bird enemies and red gunships"></figure></div></header>'''

    launchpad = (
        '<div class="launchpad">'
        '<h3>Quick Launch: Jump Straight to Filtered Weapons or Build Presets</h3>'
        '<p class="meta">Click any preset or stage element to pre-load the interactive Build Planner or filter the 11-weapon &amp; 25-chip databases directly.</p>'
        '<div class="launchpad-chips">'
        f'<a class="is-hot" href="{P}build-planner/?preset=autocannon-boss">Autocannon Boss Preset →</a>'
        f'<a class="is-hot" href="{P}build-planner/?preset=he-missile-wave">HE Missile Nuke Preset →</a>'
        f'<a href="{P}build-planner/?preset=energy-blade-dodge">Energy Blade Sustain →</a>'
        f'<a href="{P}build-planner/?preset=f2p-starter">F2P Starter Loadout →</a>'
        f'<a href="{P}weapons-equipment/?set=ace-flight#equipment">Filter Ace Flight (S) →</a>'
        f'<a href="{P}weapons-equipment/?elem=fire#weapons">Fire Weapons →</a>'
        f'<a href="{P}weapons-equipment/?elem=lightning#weapons">Lightning Weapons →</a>'
        f'<a href="{P}drones/?rarity=epic#roster">150% Epic Drones →</a>'
        '</div></div>'
    )

    start = (
        f'<p>Download the mobile client from {ext("https://www.survivor-ace.com/", "Survivor: Ace official website")}. Confirm the title before following guides written for Survivor.io.</p>'
        '<ol>'
        '<li><strong>Move first.</strong> Drag anywhere on screen to dodge enemy fire while your aircraft shoots automatically.</li>'
        '<li><strong>Focus 1–2 main weapons.</strong> Unlike Survivor.io, weapons trigger a branching breakthrough by picking the same weapon repeatedly rather than pairing a separate passive.</li>'
        '<li><strong>Check enemy element icons.</strong> Hitting an enemy weakness grants +30% damage, while hitting resistance cuts damage by 60%.</li>'
        '</ol>'
        f'<figure class="diagram"><img src="{A}flight-loop.svg" width="1200" height="630" alt="Three decisions: dodge, choose an offered upgrade, then prepare the next attempt" loading="lazy"><figcaption>Original editorial diagram of the decision loop. Not game footage.</figcaption></figure>'
        + media_gallery([
            ('sa-weapon-upgrade-ui.webp', 'In-game Weapon Upgrade three-card selection showing Rapid Autocannon, Energy Blade and View Stage Enemies', False),
            ('sa-gear-chest-rates.webp', 'In-game Gear Chest Rate Details showing all 5 chip sets across Helmet, Gloves, Suit, Necklace and Boots', False),
        ])
        + f'<p><a href="{P}beginners-guide/">English Beginner’s Guide →</a> · <a href="{P}build-planner/">Build &amp; Synergy Planner →</a> · <a href="{JP}" lang="ja">日本語：序盤の進め方と武器選び →</a> · <a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁中新手攻略 →</a></p>'
    )

    choices = table(
        ['What happens in your run', 'Recommended adjustment', 'Open preset / filter'],
        [
            ['Shots miss fast enemies', 'Prioritize long-range or tracking weapons (Rapid Autocannon, HE Missile, Frost Blades) so you can stay low and dodge.', f'<a class="sa-inline-cta" href="{P}build-planner/?preset=he-missile-wave">Load HE Missile →</a>'],
            ['Swarms overwhelm the screen', 'Invest level-ups into one main weapon to trigger its breakthrough instead of spreading levels across five weak picks.', f'<a class="sa-inline-cta" href="{P}weapons-equipment/?tier=S#weapons">Filter S Weapons →</a>'],
            ['HP drains before the boss', 'Pick bullet-clearing or sustain breakthroughs (Energy Blade Counterflow or Arc Blaster) and equip Ace Flight Helmet, Suit and Boots.', f'<a class="sa-inline-cta" href="{P}build-planner/?preset=energy-blade-dodge">Load Sustain Build →</a>'],
        ],
    ) + f'<p>See full rankings and filterable databases across every language: <a href="{P}weapons-equipment/">English Weapons &amp; Gear DB →</a> · <a href="{P}tier-list/">English Tier List →</a> · <a href="{P}drones/">All 7 Drones →</a> · <a href="{P}pilots-fighters/">10 Fighters &amp; 24 Pilots →</a> · <a href="{JP_W}" lang="ja">日本語：最強武器・最強装備 →</a> · <a href="{ZH_W}" lang="zh-Hant">繁中：武器、裝備與商店 →</a></p>'

    prep = table(
        ['Unlock milestone', 'System unlocked', 'What to focus on'],
        [
            ['Clear Chapter 1', 'Equipment & Pilot Swap', 'Equip highest-rarity chips; prioritize Ace Flight Helmet, Suit and Boots when available.'],
            ['Clear Chapter 2', 'Elite & Ace Gear Boxes', 'Spend Elite Keys and Ace Keys earned from gift codes and 7-Day Carnival milestones.'],
            ['Clear Chapter 12', 'Chips System', 'Fill higher-rarity chip slots as player level climbs.'],
            ['Clear Chapter 20', 'Parts', 'Farm Parts chests in Extreme Survival once the slot opens.'],
            ['Chapter 21 + Day 8', 'Cozy Winter Wish (Dec 22–Jan 5)', 'Holiday event featuring Phantom fighter, seasonal pilots and weapon skins (ends Jan 5, 2027).'],
            ['Chapter 24 Wave 10', 'Drones (2 Slots)', 'Deploy up to 2 wingman drones; Thunderwing & Cannon inherit 150% fighter stats at 10-star.'],
            ['Server Day 31 + Ch. 20', 'Snow Expedition (v1.7.0 event)', 'Monthly winter sign-in and treasure hunt featuring Nightmare fighter and 3 new Pilots.'],
            ['Server Day 32', 'Cross-Region Servers', 'Unlocks cross-server Guild applications and shared region chat while keeping local server events separate.'],
        ],
    )

    zh = f'<div class="flight-note" lang="zh-Hant"><h3>繁中快速入口</h3><p>《噠噠戰機》（達達戰機）局內採用單技能重複突破進化，無需綁定被動，推圖前記得看關卡敵人屬性相剋（弱點 +30%／抗性 -60%）。最新 {n_act} 組有效碼附一鍵複製，亦可直接開啟 <a href="{P}build-planner/?preset=autocannon-boss">互動配裝計算器</a> 試算屬性與僚機繼承。</p><a href="{P}zh-hant/beginners-guide/">繁中新手攻略 →</a> · <a href="{ZH_W}">武器、裝備與商店 →</a> · <a href="{ZH_PF}">戰機、駕駛員與全 7 僚機 →</a> · <a href="{P}zh-hant/codes/">最新 {n_act} 組禮包碼 →</a></div>'

    M = json.loads((Path(__file__).resolve().parents[1] / 'data/survivor-ace-pages.json').read_text(encoding='utf-8'))
    items = [dict(x) for x in M['anchor_cards']]
    for r in M['pages']:
        if r.get('card'):
            items.append({
                'card': r['card'],
                'href': P + r['slug'] + '/',
                'title': r['title'],
                'blurb': r['blurb'],
                'icon': r['icon'],
                'badge': r['badge'],
                'lang': {'繁中': 'zh-Hant', '日本語': 'ja', '한국어': 'ko'}.get(r['badge']),
            })
    items.sort(key=lambda x: x['card'])

    def card(x):
        lang = f' lang="{x["lang"]}"' if x.get('lang') else ''
        return f'<li><a class="task-card" href="{x["href"]}"{lang}><span class="lang">{x["badge"]}</span><img src="{A}icons/{x["icon"]}.svg" width="52" height="52" alt=""><h3>{x["title"]}</h3><p>{x["blurb"]}</p><span class="go">Open →</span></a></li>'

    all_dir = (
        '<div class="flight-note"><h3>Complete guide &amp; tool directory by language (19 live pages)</h3><ul>'
        f'<li><strong>English (7):</strong> <a href="{P}build-planner/">Build Planner &amp; Calculator</a> · <a href="{P}weapons-equipment/">Weapons &amp; Gear Database</a> · <a href="{P}tier-list/">Tier List</a> · <a href="{P}pilots-fighters/">10 Fighters &amp; 24 Pilots</a> · <a href="{P}drones/">All 7 Drones</a> · <a href="{P}codes/">Gift Codes ({n_act} active)</a> · <a href="{P}beginners-guide/">Beginner’s Guide</a></li>'
        f'<li lang="zh-Hant"><strong>繁體中文 (4)：</strong> <a href="{P}zh-hant/codes/">最新 {n_act} 組禮包碼</a> · <a href="{ZH_W}">武器、裝備與商店兌換</a> · <a href="{ZH_PF}">戰機、駕駛員與全 7 僚機</a> · <a href="{P}zh-hant/beginners-guide/">新手開荒攻略</a></li>'
        f'<li lang="ja"><strong>日本語 (6)：</strong> <a href="{P}ja/codes/">最新{n_act}ギフトコード</a> · <a href="{JP_D}">ドローン解放＆最強</a> · <a href="{JP_PF}">最強パイロット・ファイター</a> · <a href="{JP_W}">最強武器・最強装備</a> · <a href="{JP_GA}">ギルド・引き継ぎ・リセマラ</a> · <a href="{JP}">序盤攻略</a></li>'
        f'<li lang="ko"><strong>한국어 (1)：</strong> <a href="{P}ko/codes/">탕탕 에이스 최신 쿠폰 코드 ({n_act}종)</a></li>'
        '</ul></div>'
    )

    cards = '<div class="wrap"><section class="section-block" id="guides" data-hub-entries><h2>Choose your next task</h2><p class="sub">Interactive Build Planner, filterable databases and localized Survivor: Ace guides in English, 繁體中文, 日本語 and 한국어.</p><ul class="task-grid">' + ''.join(card(x) for x in items) + '</ul>' + launchpad + all_dir + '</section>'

    preview_codes = [c for c in DATA['codes']['active'] if c['code'] in ('ACE2027', 'ACEWIN26', 'GOODACE', 'ACE666', 'ACETW66')]
    preview_rows = [(c['code'], [f'<code>{c["code"]}</code>', f'{c["tag"]} · {c["en"]}']) for c in preview_codes]
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    ups = sorted([r for r in M['pages'] if r.get('note')], key=lambda r: (r['updated'], r.get('card', 99)), reverse=True)[:5]

    def upd(r):
        y, m, d = r['updated'].split('-')
        url = P + (r['slug'] + '/' if r['slug'] else '')
        lang = ' lang="zh-Hant"' if r['slug'].startswith('zh-hant') else ' lang="ja"' if r['slug'].startswith('ja') else ' lang="ko"' if r['slug'].startswith('ko') else ''
        return f'<li><time datetime="{r["updated"]}">{months[int(m) - 1]} {int(d)}, {y}</time><a href="{url}"{lang}>{r["title"]}</a><span>{r["note"]}</span></li>'

    preview = (
        f'<section class="section-block"><div class="preview-grid"><div id="codes-preview"><h2>Active gift codes (Jan 2, 2027)</h2>'
        + copy_code_table(['Code', 'Tag & listed rewards'], preview_rows, 'Copy', 'Copied', 'Copy manually')
        + f'<p class="note">Full {n_act}-code tables + {n_exp} expired archive (WS1222/XMASGIFT expired): <a href="{P}codes/">English Codes</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> · <a href="{P}ja/codes/" lang="ja">日本語・コード</a> · <a href="{P}ko/codes/" lang="ko">한국어 쿠폰</a>.</p></div>'
        f'<div id="updates"><h2>Latest updates</h2><ul class="update-list">' + ''.join(upd(r) for r in ups) + '</ul></div></div></section></div>'
    )
    cards += preview

    codes_sec = f'<p>Gift codes rotate quickly around monthly and holiday events. Check the full active and expired tables (with one-click copy and Settings UI screenshot) before redeeming:</p><p><a href="{P}codes/">Survivor: Ace Codes (English) →</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">噠噠戰機禮包碼 →</a> · <a href="{P}ja/codes/" lang="ja">ダダエースのコード →</a> · <a href="{P}ko/codes/" lang="ko">탕탕 에이스 쿠폰 →</a></p>'
    helptext = f'<p>For account recovery, Survivor: Ace ID transfers, billing or missing-reward issues, contact the developer through {ext("https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace", "Google Play · App support")}. For store links and official Discord announcements, visit {ext("https://www.survivor-ace.com/", "Survivor: Ace official website")}.</p>'

    faqs = [
        ('Is Survivor: Ace the same game as Survivor.io?', 'No. Survivor: Ace is a separate mobile aerial roguelike from Gorilla Studio. Codes, player IDs and redemption steps written for Survivor.io do not carry over, so check the Android package name com.survivor.ace before following an older guide.'),
        ('Is Survivor: Ace free, and which platforms is it on?', 'Yes. Survivor: Ace is free to download on iOS (App Store) and Android (Google Play, with Windows listing on Google Play) with optional ads and in-app purchases.'),
        ('Where do I enter gift codes in Survivor: Ace?', 'Open the main lobby’s top-left menu, tap Settings, select Gift Code, paste the uppercase code, and claim rewards in your in-game mailbox. Full steps and UI capture are on our <a href="/survivor-ace/codes/">English codes page</a>, <a href="/survivor-ace/zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a>, <a href="/survivor-ace/ja/codes/" lang="ja">日本語・コード</a> and <a href="/survivor-ace/ko/codes/" lang="ko">한국어 쿠폰</a>.'),
        ('Do the listed Survivor: Ace codes still work?', f'As of Jan 2, 2027, {n_act} codes are listed: 1 community-reported New Year code ACE2027 (reported valid until Jan 8, 2027 23:59 UTC+8; not live-redeemed) plus 12 undated regional and general codes (ACETW66, ACETW88, ACETW99, ACEJP000, ACEJP888, KRGIFT00–88, ACEWIN26, GOODACE, ACE666; cross-region acceptance depends on your server). Late-December holiday codes WS1222 (Dec 27) and XMASGIFT/XMASGFT (Dec 25) have expired alongside JINGLE and SNOWY. Do not confuse Survivor.io winter codes such as majorsnow26 or minorsnow26 with Survivor: Ace.'),
        ('Which weapon should I pick first in Survivor: Ace?', 'Start with reliable all-round weapons such as Rapid Autocannon, HE Missile, Arc Blaster or Energy Blade, and focus upgrades on 1–2 main weapons to trigger their branching breakthroughs early. Compare all 11 weapons in our <a href="/survivor-ace/weapons-equipment/">Weapons &amp; Gear database</a> or test combos in the <a href="/survivor-ace/build-planner/">Build Planner</a>.'),
        ('Should I upgrade my current weapon or take a new attack?', 'Upgrade your main weapon first. Because Survivor: Ace triggers weapon breakthroughs by picking the same weapon repeatedly rather than pairing a separate passive, focusing 1–2 weapons scales much faster than filling every slot with low-level picks.'),
        ('Are in-run upgrades and equipment the same decision?', 'No. In-run drafts only affect the current sortie, while equipment (unlocked after Chapter 1), Chips (Chapter 12), Parts (Chapter 20) and Drones (Chapter 24 Wave 10) provide permanent stats and passives between runs.'),
        ('Is there a Traditional Chinese or Japanese guide?', 'Yes. We maintain full guides in English, <a href="/survivor-ace/zh-hant/beginners-guide/" lang="zh-Hant">繁體中文</a>, <a href="/survivor-ace/ja/beginners-guide/" lang="ja">日本語</a> and <a href="/survivor-ace/ko/codes/" lang="ko">한국어</a>.'),
        ('Does Survivor: Ace have co-op or multiplayer?', 'Survivor: Ace is primarily a single-player stage-clearing mobile game. Servers open for 32+ days unlock Cross-Region features (cross-server Guilds and shared region chat), alongside regular events, rather than real-time co-op campaign stages.'),
    ]
    patch_170 = (
        '<p>Both mobile storefronts list <strong>Survivor: Ace v1.7.0</strong> (Google Play updated Dec 13, 2026; App Store released Dec 21, 2026). Current early-January highlights:</p>'
        '<ul>'
        '<li><strong>Cozy Winter Wish final days (Dec 22, 2026 – Jan 5, 2027):</strong> 14-day winter event (暖冬星願 / 冬灯りの願い星) unlocked on Server Day 8 at Chapter 21, featuring fighter <strong>Phantom</strong>, seasonal pilots and three weapon skins. Spend event tokens before Jan 5 expiry.</li>'
        '<li><strong>Snow Expedition monthly event:</strong> Unlocked once a server reaches Day 31 and you clear Chapter 20, featuring daily sign-ins, ice-field treasure draws, fighter <strong>Nightmare</strong> and 3 new Pilots.</li>'
        f'<li><strong>Cross-Region servers &amp; Jan 2027 codes:</strong> Cross-Region Guilds and chat unlock on servers open 32+ days; December holiday codes <code>WS1222</code> and <code>XMASGIFT</code>/<code>XMASGFT</code> have expired, while community-reported New Year code <code>ACE2027</code> (until Jan 8) joins 12 undated codes ({n_act} total listed for Jan 2027).</li>'
        '</ul>'
        '<p>Store changelogs do not list individual names or breakthrough branches for the newly teased weapons yet; our <a href="/survivor-ace/weapons-equipment/">Weapons &amp; Gear database</a> and <a href="/survivor-ace/build-planner/">Build Planner</a> remain anchored to the verified 11-weapon baseline.</p>'
    )
    faq = '<section id="faq"><h2>Survivor: Ace FAQ</h2>' + ''.join(f'<details><summary>{q}</summary><p>{x}</p></details>' for q, x in faqs) + '</section>'
    body = intro + cards + '<div class="wrap"><div class="hub-sections prose">' + section('start', 'Start here: one useful first loop', start) + section('patch-170', 'v1.7.0 & early-Jan 2027 event highlights', patch_170) + zh + section('weapons', 'Weapon & gear priorities', choices) + section('progression', 'Permanent unlock milestones', prep) + section('codes', 'Code guides & redemption', codes_sec) + section('help', 'Official help & community', helptext) + faq + '</div></div>'
    return P, shell(P, 'Survivor: Ace Guides — Getting Started & Codes', 'Start Survivor: Ace with a clear first-run checklist, upgrade decision help, Japanese beginner guidance and source-qualified Chinese and Japanese codes.', body, content=True, image=A + 'flight-loop.png', fmt='hub', tools=True)


def beginner(shell):
    parts = []
    parts.append(('first-run', '最初の一周で押さえる3つの基本', '<p><strong>ダダエース（サバイバーエース / Survivor: Ace）</strong>は画面ドラッグで自機を動かし、自動射撃で敵を倒す縦スクロール空戦ローグライクです。序盤は以下の3点を意識すると安定します。</p><ol><li><strong>画面下部で回避を優先する：</strong>攻撃は自動なので、敵弾とレーザーの予兆を見て避けることに集中します。</li><li><strong>主力武器を1〜2本に絞る：</strong>同じ武器を重ねて強化し、早めに上位進化（突破）を目指します。</li><li><strong>弱点属性を確認する：</strong>ステージ敵の弱点属性なら与ダメージ+30%、耐性属性だと-60%減衰するため、詰まったら属性を見直します。</li></ol>' + media_gallery([
        ('sa-weapon-upgrade-ui.webp', 'ダダエースの戦闘中武器強化画面（速射キャノン・エネルギーブレードと敵属性確認ボタン）', True),
        ('sa-multi-boss-stages.webp', 'ダダエースの複数チャプターボス編隊をまとめた公式プロモーションコラージュ', False),
    ])))

    weapons = table(
        ['序盤の代表的な武器', '攻撃タイプ', '向いている場面', '計算機で試算'],
        [
            ['速射キャノン', '前方連射（物理）', '遠距離から安全にボス・雑魚へ集中攻撃したいとき', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=rapid-autocannon">試算 →</a>'],
            ['爆燃ミサイル', '遠距離爆発（炎）', '距離を取りつつ範囲火力で敵の群れを削りたいとき', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=he-missile">試算 →</a>'],
            ['高エネルギーレーザー', '前方貫通（エネルギー）', '縦に並んだ敵編隊をまとめて貫きたいとき', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=high-energy-laser">試算 →</a>'],
            ['フロストブレード', '自動追尾（氷）', '回避に集中しながら移動中に敵を削りたいとき', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=frost-blades">試算 →</a>'],
            ['灼熱ビーム', '近中距離の継続照射（炎）', '近づいてきた敵を優先的に焼き切りたいとき', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=scorch-ray">試算 →</a>'],
        ],
    ) + f'<p>全11系統の武器進化表や最強Tier評価は <a href="{JP_W}">ダダエース最強武器・最強装備おすすめ</a>、パイロットとファイターの組み合わせは <a href="{JP_PF}">最強パイロット・ファイター一覧</a> にまとめています。</p>'
    parts.append(('weapons', '初期武器の選び方', weapons))

    draft = table(
        ['詰まった状況', '戦闘中の選び方', '避けたい選び方'],
        [
            ['敵に当たるが倒し切れない', '今持っている主力武器の強化・突破を優先する', '未所持の低レベル武器を次々増やす'],
            ['敵に狙いを合わせにくい', '追尾系（フロストブレード等）や広範囲攻撃を1本足す', '前方直線のみの武器で固める'],
            ['ボス前にHPが尽きる', '弾消し・回復系や「縮小！」・耐久寄りの候補を優先する', '火力だけを上げて被弾対策を後回しにする'],
        ],
    )
    parts.append(('draft', '武器を増やす？ 今の武器を強化する？', draft))

    equip = table(
        ['解放タイミング', '解放される機能', '序盤の進め方'],
        [
            ['チャプター1クリア', '装備・武器・パイロット変更', '「装備」タブ中央から変更可能。装備は後から100%無損降格できるため高レアから強化'],
            ['チャプター2プレイ', 'エース／エリート装備ボックス', 'ギフトコードや7日間カーニバルのキーで装備を補強（リセマラは非推奨）'],
            ['チャプター12到達', 'チップ', 'プレイヤーレベルに応じて装着枠が増加。レア度の高いチップから優先装備'],
            ['チャプター20クリア', 'パーツ', '極限サバイバルの報酬でパーツ宝箱を集めて火力・耐久を底上げ'],
            ['チャプター21＋開服8日', '冬灯りの願い星（12/22〜1/5）', 'クリスマスイベント（1月5日終了）。ファントムや限定パイロット・武器スキンを回収'],
            ['チャプター24ウェーブ10', 'ドローン（最大2機）', 'サンダーウィング／ファイアキャノン最優先。育成素材は100%無料リセット可能'],
            ['サーバー31日＋20章クリア', '雪原探検（Ver 1.7.0 期間限定）', '毎日ログイン・探宝イベントで新機体ナイトメアや新パイロット報酬を獲得'],
            ['サーバー32日経過', 'クロスサーバー区画（ギルド／チャット）', '同一エリア内の別サーバーギルド参加や共通チャットが解放（自サーバーイベントは継続）'],
        ],
    ) + fig('sa-gear-chest-rates.webp', 'ダダエースの装備ボックス排出詳細画面：S級エースフライトと通常4シリーズの全25部位アイコン') + f'<p>Sランク装備の比較は <a href="{JP_W}#equipment">最強装備ガイド</a>、ドローン全7種は <a href="{JP_D}">ドローン解放条件・最強ランキング</a>、ギルド運用やデータ引き継ぎ（Survivor: Ace ID）は <a href="{JP_GA}">ギルド・引き継ぎ・リセマラ解説</a> を参照してください。</p>'
    parts.append(('equipment', '章クリアで解放される育成機能', equip))

    retry = '<ol><li>負けたチャプターと「弾に当たって落ちた／敵が処理しきれなかった」のどちらかを記録する。</li><li>処理不足なら主力武器の集中強化と弱点属性を確認、被弾死ならHP回復・ダメージ軽減装備や縮小チップを見直す。</li><li>7日間カーニバルの活躍度報酬（200でエースキー×5、500でエクセレント装備箱、700でSランク装備箱）を優先回収する。</li></ol>'
    parts.append(('retry', '詰まったときの見直し手順', retry))

    n_act = len(DATA['codes']['active'])
    rewards = f'<p>最新{n_act}種のギフトコード一覧（ワンタップコピー付）と期限切れリスト（WS1222・XMASGIFT は12月末で終了）は <a href="{P}ja/codes/">ダダエースのコード・入力方法</a> で確認できます。</p><h3>Ver 1.7.0 ＆ 冬イベント概要（2027年1月確認）</h3><p>最新バージョンは <strong>Ver. 1.7.0</strong> です。クリスマスイベント<strong>「冬灯りの願い星」</strong>は <strong>2027年1月5日 9:00</strong> まで開催中のため、イベント専用通貨は期限内に使い切ってください。</p><h3>リクエストコード 10101 / エラーコード -3 が出たとき</h3><ol><li>公式Xやゲーム内お知らせでメンテナンス・通信障害が出ていないか確認する。</li><li>Wi-Fi とモバイルデータ通信を切り替え、VPN・広告ブロックを一時オフにする。</li><li>アプリを完全終了して再起動し、ストアで最新バージョン（Ver. 1.7.0 以降）に更新する。</li><li><strong>注意：</strong>設定の「Survivor: Ace ID」でメール連携する前にアプリを削除するとデータが消える恐れがあるため、再インストールは最後の手段にしてください（手順は <a href="{JP_GA}#transfer">データ引き継ぎガイド</a>）。</li></ol><p>課金・アカウント復旧は {ext("https://play.google.com/store/apps/details?hl=ja&id=com.survivor.ace", "Google Play · アプリのサポート")} へ問い合わせてください。</p>'
    parts.append(('rewards', 'ギフトコードとエラー対処（10101 / -3）', rewards))

    strip = action_strip([
        (f'{P}build-planner/?preset=f2p-starter', '無課金ビルド計算機', '1〜24章の最適編成を試算', True),
        (f'{P}ja/codes/', f'最新コード（{n_act}種）', 'コピーボタン＋入力画面図', False),
        (f'{JP_W}', '最強武器＆S級装備', '全11武器進化と無損降格', False),
        (f'{JP_D}', 'ドローン24章解放＆最強', '150%継承と無料リセット', False),
        (f'{JP_GA}', 'ギルド＆引き継ぎ手順', 'Gorilla ID・リセマラ解説', False),
    ], aria_label='序盤のクイックナビ')

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    faqs_ja = [
        ('ダダエースの序盤は武器を増やすべきですか？', '新しい低レベル武器を増やすより、主力武器を1〜2本に絞って同じ武器を重ね、早めに極限突破（進化）させる方が安定します。'),
        ('ドローンやパーツはいつ解放されますか？', '装備は1章、チップは12章、パーツは20章、ドローンは24章ウェーブ10（または24章クリア）で解放されます。'),
    ]
    faq_html = '<section id="faq"><h2>序盤のよくある質問</h2>' + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs_ja) + '</section>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・序盤攻略</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · 序盤ガイド</span><h1>ダダエース序盤攻略：武器選びと育成の進め方</h1>'
        f'<p class="answer">ダダエース（サバイバーエース）の序盤は、遠距離または追尾の主力武器を1〜2本に絞って集中強化し、チャプター1で装備、チャプター2で装備ボックスを解放して生存力を固めるのが最短ルートです。チップは12章、パーツは20章、ドローンは24章ウェーブ10で解放されます。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{P}beginners-guide/" lang="en">English Beginner’s Guide →</a> · <a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁體中文新手攻略 →</a> · <a href="{JP_D}">ドローン解放＆最強 →</a></p>{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_html
        + f'<section class="related"><h2>次に見るページ</h2><a href="{P}build-planner/?preset=f2p-starter">無課金ビルド計算機（EN） →</a><a href="{JP_D}">ドローン解放条件・最強ランキング →</a><a href="{JP_PF}">最強パイロット・ファイター一覧 →</a><a href="{JP_W}">最強武器・最強装備おすすめ →</a></section></article>{toc}</div>'
    )
    return JP, shell(JP, 'ダダエース序盤攻略｜武器選びと装備育成', 'ダダエースの初期武器、ランダムな強化候補、戦闘後の装備を分けて比較。日本版と海外の出典の違い、負けた後に確認する項目を整理します。', body, lang='ja', content=True, fmt='other')


def weapons_ja(shell):
    parts = []
    w_rows = [
        ['S', '速射キャノン', '物理', 'ガトリングキャノン', 'ゴーストキャノン', '遠距離から安定した高DPS。ボス戦・周回どちらも優秀', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=rapid-autocannon">計算機 →</a>'],
        ['S', '爆燃ミサイル', '炎', '花火ミサイル', '—', '距離を保ちつつ範囲爆発で集団を削りやすい', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=he-missile">計算機 →</a>'],
        ['A', '酸性ブラックホール', '酸', '大食いブラックホール', '—', '継続範囲ダメージで敵の進行を抑えやすい', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=corrosive-black-hole">計算機 →</a>'],
        ['A', 'マグストームキャノン', '電磁', 'リズムノートガン', '—', '広範囲の扇状攻撃で雑魚処理に強い', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=magstorm-cannon">計算機 →</a>'],
        ['A', 'アシッドガン', '酸', 'スライムバブルガン', '—', '酸属性弱点のステージで安定したサブ火力', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=acid-launcher">計算機 →</a>'],
        ['A', '高エネルギーレーザー', 'エネルギー', '星輝レーザー', '—', '前方貫通で縦列の敵編隊を一掃しやすい', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=high-energy-laser">計算機 →</a>'],
        ['B', 'アークブラスター', '電磁', 'ネオンビートガン', '—', '電磁属性の補助火力・弾消し', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=arc-blaster">計算機 →</a>'],
        ['B', 'フロストブレード', '氷', '氷蝶ブレード', '—', '自動追尾で回避重視の立ち回りと好相性', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=frost-blades">計算機 →</a>'],
        ['B', 'エネルギーブレード', 'エネルギー', '星空の剣', '—', '近距離寄りだが弾消し・回復派生で高難度の生存に活躍', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=energy-blade">計算機 →</a>'],
        ['B', 'フロストソー', '氷', '氷棘ボール', '—', '常駐回転系で接近する雑魚・弾幕対策向け', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=frost-sawblade">計算機 →</a>'],
        ['B', '灼熱ビーム', '炎', '花火ビーム', 'パンプキン熱波', '近距離の敵を素早く焼き切る炎属性ビーム', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=scorch-ray">計算機 →</a>'],
    ]
    w_html = (
        '<p>ダダエースの武器評価は<strong>遠距離から安全に火力を出せる武器</strong>が汎用性で優位です。全武器とも基礎スキン効果として対応属性ダメージ+10%・会心ダメージ+10%を持ちます。進化2が空欄の系統は未確認・未実装枠を含みます。</p>'
        '<p><strong>Ver 1.7.0 追記（2027年1月2日確認）：</strong>Ver 1.7.0 のストア告知に新武器・新パイロットの追加記載がありますが、新武器の個別名称・進化分岐は未公開のため、下表は確認済みの既存11系統基準を維持しています。全11武器の詳細な強化プールは <a href="' + P + 'weapons-equipment/">英語武器＆装備データベース（フィルター付）</a>、パイロット・ファイターは <a href="' + JP_PF + '">最強パイロット・ファイター一覧</a> も活用してください。</p>'
        + table(['Tier', '初期武器', '属性', '進化1', '進化2', '特徴・使いどころ', '試算'], w_rows)
        + media_gallery([
            ('sa-weapon-draft-ja.webp', 'ダダエース日本語版の初期武器選択画面（エネルギーブレード・速射キャノン・マグストームキャノン）', True),
            ('sa-weapons-firepower.webp', 'ダダエースの戦闘画面：中央の縦貫通ビームと大量の弾幕による殲滅シーン', False),
        ])
        + '<p><strong>武器の変更方法：</strong>ホーム画面下部の「装備」タブを開き、中央の「武器」アイコンから切り替えられます。</p>'
    )
    parts.append(('weapons', '最強武器ランキング＆全11系統の進化一覧', w_html))

    eq_rows = [
        ['S', 'エースフライトヘルメット', '修理キットドロップ率+15%、40秒ごとに狂暴補給物資。赤品質で狂暴終了時に全画面衝撃波'],
        ['S', 'エースフライトスーツ', 'HP50%超でダメージ軽減+20%、被弾時に敵弾を防ぐ巨大シールド発射。黄品質で弾3発防御ごとに攻撃力+60%'],
        ['S', 'エースパイロットネックレス', '序盤3ウェーブ全武器CT-30%、低HPほど攻撃力最大+35%。黄品質で被弾時に全武器CT即リセット'],
        ['S', 'エースフライトブーツ', '修理キット回復量アップ、会心時回復、初回致命ダメージ時にHP20%回復＋2秒無敵。黄品質で修理キット取得時攻撃+60%'],
        ['A', 'エースフライトグローブ', '攻撃力アップ、低HP敵へダメージ+30%、6回攻撃ごとに次撃大幅強化'],
    ]
    eq_html = (
        '<p>後半ステージほど敵弾を完全に避け切るのが難しくなるため、<strong>HP維持（修理キット・ダメージ軽減・致命傷回避）</strong>ができる Sランク「エースフライト」系が最優先です。同じシリーズで揃えるセットボーナスは確認されていないため、強い部位から品質（エピック+2・黄・赤・頂点／カオス）を上げて問題ありません。<strong>装備はいつでも100%無損で降格（設計図・素材返還）</strong>できるため、S装備が揃う前に繋ぎ装備を強化しても無駄になりません。</p>'
        + table(['評価', 'Sランク装備（部位）', '主な効果（品質解放込み）'], eq_rows)
        + media_gallery([
            ('sa-gear-chest-rates.webp', '装備ボックス内の全5シリーズ（S級エースフライト＋通常4シリーズ）25部位の実機一覧', False),
            ('sa-gear-sets-compare.webp', '全5シリーズのグローブ・スーツ効果を横に並べた比較チャート', False),
        ])
        + f'<p><strong>生存重視のおすすめ構成：</strong>エースフライトヘルメット ＋ エースフライトスーツ ＋ エースフライトブーツの3部位を軸にすると、回復機会・被ダメ軽減・復活保険が揃い攻略が安定します（<a href="{P}build-planner/?gear=ace-flight">計算機でエースフライト構成を試す →</a>）。</p>'
    )
    parts.append(('equipment', '最強装備ランキング（Sランク・エースフライト5部位）', eq_html))

    ex_rows = [
        ['ターボチャージ', '攻撃の回転率・CT短縮', 'ヘルメット・スーツ・ブーツ（A）、グローブ（CTリセット15%→赤25%）', f'<a class="sa-inline-cta" href="{P}weapons-equipment/?set=turbo-charge#equipment">詳細 →</a>'],
        ['過負荷パワー', '撃破数に応じた強化', 'ヘルメット・スーツ・ブーツ（A／ブーツは50体撃破ごとに最大HP+5%、最大+25%）', f'<a class="sa-inline-cta" href="{P}weapons-equipment/?set=overload-power#equipment">詳細 →</a>'],
        ['ヴァンガード', '耐久・ウェーブ回復', 'ヘルメット・ブーツ（A／ブーツはウェーブ終了時HP2.5%回復）', f'<a class="sa-inline-cta" href="{P}weapons-equipment/?set=vanguard#equipment">詳細 →</a>'],
        ['ロングレンジタクティカル', '遠距離ダメージ強化', 'ヘルメット・スーツ・ブーツ（A）、グローブ（遠距離ダメージ最大+30%）', f'<a class="sa-inline-cta" href="{P}weapons-equipment/?set=long-range-tactical#equipment">詳細 →</a>'],
    ]
    ex_html = (
        '<p>Sランク装備が揃うまでは、以下のエクセレント装備4シリーズをつなぎとして強化します。同じ部位・同じレアリティを合成して品質を上げ、切り替え時は<strong>現在の品質で解放済みの効果</strong>を確認してください。</p>'
        + table(['シリーズ名', '特徴', 'おすすめ部位・代表効果', '部位一覧'], ex_rows)
        + media_gallery([
            ('sa-turbo-combat-panel.webp', 'ターボチャージヘルメットの効果一覧とドローン2機を連れた戦闘実機画面', False),
            ('sa-vanguard-combat-panel.webp', 'ヴァンガードヘルメットのシールド効果一覧と実戦画面', False),
        ])
    )
    parts.append(('excellent', '無課金・序盤向けエクセレント装備4シリーズ比較', ex_html))

    ul_rows = [
        ['装備・武器変更', 'チャプター1クリア', 'メイン戦力。まずはエピック以上の部位を揃え、100%無損降格を活用'],
        ['装備ボックス（ガチャ）', 'チャプター2プレイ', 'エースキー（エース装備箱）／エリートキー（エリート装備箱）を使用'],
        ['7日間カーニバル', '新サーバー開始〜7日間', '活躍度200：エースキー×5／500：エクセレント装備箱／700：ランダムSランク装備箱'],
        ['チップ', 'チャプター12到達', 'プレイヤーレベルに応じて装着枠が拡大'],
        ['パーツ', 'チャプター20クリア', '極限サバイバルの生存時間報酬でパーツ宝箱を収集'],
        ['ドローン（最大2機）', 'チャプター24ウェーブ10', 'サンダーウィング・ファイアキャノン最優先（詳細は専用ドローンページへ）'],
        ['冬灯りの願い星（クリスマス）', '開服8日＋21章（〜2027/1/5）', '機体ファントム・限定パイロット3名・武器スキン報酬'],
        ['雪原探検（Ver 1.7.0 イベント）', 'サーバー開設31日＋20章クリア', '毎日ログイン・探宝報酬で新機体ナイトメアや新パイロット3名を獲得'],
    ]
    parts.append(('unlocks', '装備の入手方法とパーツ・ドローン解放条件', table(['機能・入手先', '解放条件／目安', 'ポイント'], ul_rows) + f'<p>ドローン全7種の星スキル・150%継承・無料リセットの詳細は <a href="{JP_D}">ダダエース ドローン解放条件＆最強ランキング</a>、ギルド・ジェム・スターコインの優先度は <a href="{JP_GA}">ギルド・引き継ぎ・ジェム使い道</a> をご覧ください。</p>'))

    strip = action_strip([
        (f'{P}build-planner/?preset=autocannon-boss', 'ビルド計算機を開く', '武器＋装備＋属性倍率を即試算', True),
        (f'{P}weapons-equipment/?set=ace-flight#equipment', 'エースフライト全5部位', '赤・カオス品質の全効果（EN）', False),
        (f'{JP_D}', 'ドローン24章解放＆最強', '150%継承と無料リセット', False),
        (f'{JP_PF}', '最強パイロット＆機体', 'ナイトメア／ファントム対応', False),
        (f'{P}ja/codes/', '最新ギフトコード一覧', 'コピーボタン付（13種）', False),
    ], aria_label='武器・装備クイック行動')

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・最強武器＆装備</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · 武器・装備</span><h1>ダダエース最強武器・最強装備おすすめと解放条件</h1>'
        f'<p class="answer">武器は遠距離から安定して火力を出せる「速射キャノン」「爆燃ミサイル」が最優先、装備は生存力を大幅に伸ばすSランク「エースフライトヘルメット・スーツ・ブーツ」の3部位が最有力です。パーツは20章、ドローンは24章ウェーブ10で解放されます。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{P}weapons-equipment/" lang="en">English Weapons &amp; Gear DB →</a> · <a href="{ZH_W}" lang="zh-Hant">繁體中文：武器、裝備與商店 →</a> · <a href="{JP_D}">ドローン最強ランキング →</a></p>{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + f'<section class="related"><h2>関連ガイド</h2><a href="{P}build-planner/">ビルド＆属性計算機（EN） →</a><a href="{JP_D}">ドローン解放条件・最強ランキング →</a><a href="{JP_PF}">最強パイロット・ファイター一覧 →</a><a href="{JP}">ダダエース序盤攻略 →</a></section></article>{toc}</div>'
    )
    return JP_W, shell(JP_W, 'ダダエース最強武器・最強装備おすすめ｜パーツ・ドローン解放条件', 'ダダエース（サバイバーエース）の全11武器進化一覧、S級エースフライト最強装備5部位、エクセレント代用装備、パーツ（20章）・ドローン（24章）解放条件をまとめました。', body, lang='ja', content=True, fmt='other')


def make_pages(shell):
    return [hub(shell), beginner(shell), weapons_ja(shell)]
