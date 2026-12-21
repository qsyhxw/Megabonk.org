"""Survivor: Ace hub, Japanese beginner guide, and Japanese weapons/equipment guide."""
from build_pokebonk import ext, table, section

P = '/survivor-ace/'
A = '/assets/survivor-ace/'
JP = P + 'ja/beginners-guide/'
JP_W = P + 'ja/weapons-equipment/'
ZH_W = P + 'zh-hant/weapons-equipment/'
UPDATED = '2026-12-21'


def hub(shell):
    intro = f'''<header class="hub-hero" id="guide"><div class="wrap hero-grid"><div class="hero-copy"><span class="tag">Unofficial fan guide</span><h1>Survivor: Ace<br>Guides</h1><p class="lead">Fly, dodge and build your next attempt. Survivor: Ace is Gorilla Studio’s mobile aerial roguelike, also called 噠噠戰機, ダダエース and 탕탕 에이스. It is a separate game from Survivor.io.</p><ul class="status-row" aria-label="Game status"><li>iOS &amp; Android</li><li>Free · ads &amp; purchases</li><li>Gorilla Studio</li><li class="flag">v1.7.0 · Updated Dec 21, 2026</li></ul><div class="actions"><a class="button" href="{P}codes/">Gift codes (Dec 2026) →</a><a class="button secondary" href="#start">First-run checklist ↓</a></div></div><figure class="hero-art"><img src="{A}images/ace-en-800.webp" srcset="{A}images/ace-en-800.webp 800w, {A}images/ace-en-1080.webp 1080w" sizes="(max-width:900px) 100vw, 460px" width="800" height="1731" fetchpriority="high" alt="Survivor: Ace combat screen: a purple fighter with a cowboy-hat cat pilot fires yellow shots at green bird enemies and red gunships"></figure></div></header>'''

    start = f'''<p>Download the mobile client from {ext('https://www.survivor-ace.com/', 'Survivor: Ace official website')}. Confirm the title before following guides written for Survivor.io.</p><ol><li><strong>Move first.</strong> Drag anywhere on screen to dodge enemy fire while your aircraft shoots automatically.</li><li><strong>Focus 1–2 main weapons.</strong> Unlike Survivor.io, weapons trigger a branching breakthrough by picking the same weapon repeatedly rather than pairing a separate passive.</li><li><strong>Check enemy element icons.</strong> Hitting an enemy weakness grants +30% damage, while hitting resistance cuts damage by 60%.</li></ol><figure class="diagram"><img src="{A}flight-loop.svg" width="1200" height="630" alt="Three decisions: dodge, choose an offered upgrade, then prepare the next attempt" loading="lazy"><figcaption>Original editorial diagram of the decision loop. Not game footage.</figcaption></figure><p><a href="{JP}" lang="ja">日本語：序盤の進め方と武器選び →</a> · <a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁中新手攻略 →</a></p>'''

    choices = table(
        ['What happens in your run', 'Recommended adjustment'],
        [
            ['Shots miss fast enemies', 'Prioritize long-range or tracking weapons (Rapid-Fire Cannon, Frost Blade, Magnet Storm) so you can stay low and dodge.'],
            ['Swarms overwhelm the screen', 'Invest level-ups into one main weapon to trigger its breakthrough instead of spreading levels across five weak picks.'],
            ['HP drains before the boss', 'Pick bullet-clearing or sustain breakthroughs (such as Energy Blade or Frost Saw) and equip repair-kit or damage-reduction gear.'],
        ],
    ) + f'<p>For full weapon evolution tables, S-tier Ace Flight gear effects and drone/parts unlock milestones, see our localized deep dives: <a href="{JP_W}" lang="ja">日本語：最強武器・最強装備 →</a> · <a href="{ZH_W}" lang="zh-Hant">繁中：武器、裝備與僚機推薦 →</a></p>'

    prep = table(
        ['Unlock milestone', 'System unlocked', 'What to focus on'],
        [
            ['Clear Chapter 1', 'Equipment & Weapons', 'Equip your highest-rarity pieces; prioritize S-tier Ace Flight Helmet, Suit and Boots when available.'],
            ['Clear Chapter 2', 'Elite & Ace Gear Boxes', 'Spend Elite Keys and Ace Keys earned from gift codes and 7-Day Carnival milestones.'],
            ['Clear Chapter 20', 'Parts', 'Socket stat and weapon-boosting parts once the slot opens.'],
            ['Clear Chapter 24', 'Drones / Wingmen', 'Unlock and equip support drones (defensive orbit vs. piercing beam).'],
            ['Server Day 31 + Ch. 20', 'Snow Expedition (v1.7.0 event)', 'Monthly winter sign-in and treasure hunt featuring new fighter Nightmare and 3 new Pilots.'],
            ['Server Day 32', 'Cross-Region Servers', 'Unlocks cross-server Guild applications and shared region chat while keeping local server events separate.'],
        ],
    )

    zh = f'<div class="flight-note" lang="zh-Hant"><h3>繁中快速入口</h3><p>《噠噠戰機》（達達戰機）局內採用單技能重複突破進化，無需綁定被動，推圖前記得看關卡敵人屬性相剋（弱點 +30%／抗性 -60%）。</p><a href="{P}zh-hant/beginners-guide/">繁中新手攻略 →</a> · <a href="{ZH_W}">武器、裝備與僚機推薦 →</a> · <a href="{P}zh-hant/codes/">最新禮包碼 →</a></div>'

    import json
    from pathlib import Path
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
                'lang': {'繁中': 'zh-Hant', '日本語': 'ja'}.get(r['badge']),
            })
    items.sort(key=lambda x: x['card'])

    def card(x):
        lang = f' lang="{x["lang"]}"' if x.get('lang') else ''
        return f'<li><a class="task-card" href="{x["href"]}"{lang}><span class="lang">{x["badge"]}</span><img src="{A}icons/{x["icon"]}.svg" width="52" height="52" alt=""><h3>{x["title"]}</h3><p>{x["blurb"]}</p><span class="go">Open →</span></a></li>'

    cards = '<div class="wrap"><section class="section-block" id="guides"><h2>Choose your next task</h2><p class="sub">Every guide below is live in English, 繁體中文 and 日本語.</p><ul class="task-grid">' + ''.join(card(x) for x in items) + '</ul></section>'

    preview_rows = [
        ['<code>ACETW66</code>', 'No listed expiry · Elite/Chip Key ×2, Stamina ×10'],
        ['<code>ACEJP000</code>', 'No listed expiry · Elite Key ×2, Gold ×10,000'],
        ['<code>ACEWIN26</code>', 'No listed expiry · Gems ×100, Quantum Key ×1'],
        ['<code>FLY185</code>', 'Expired Nov 20, 2026 (UTC+8)'],
        ['<code>BLESSU</code> / <code>ACEWIN</code>', 'Expired Nov 13 / Nov 8, 2026 (UTC+8)'],
    ]
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    ups = sorted([r for r in M['pages'] if r.get('note')], key=lambda r: r['updated'], reverse=True)[:5]

    def upd(r):
        y, m, d = r['updated'].split('-')
        url = P + (r['slug'] + '/' if r['slug'] else '')
        lang = ' lang="zh-Hant"' if r['slug'].startswith('zh-hant') else ' lang="ja"' if r['slug'].startswith('ja') else ''
        return f'<li><time datetime="{r["updated"]}">{months[int(m) - 1]} {int(d)}, {y}</time><a href="{url}"{lang}>{r["title"]}</a><span>{r["note"]}</span></li>'

    preview = f'<section class="section-block"><div class="preview-grid"><div id="codes-preview"><h2>Latest gift codes (Dec 2026)</h2>' + table(['Code', 'Status & rewards'], preview_rows) + f'<p class="note">Full tables with Discord Takeoff Pack &amp; expired archive: <a href="{P}codes/">English Codes</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> · <a href="{P}ja/codes/" lang="ja">日本語・コード</a>.</p></div><div id="updates"><h2>Latest updates</h2><ul class="update-list">' + ''.join(upd(r) for r in ups) + '</ul></div></div></section></div>'
    cards += preview

    codes_sec = f'<p>Gift codes rotate quickly around monthly events. Check the full active and expired tables before redeeming:</p><p><a href="{P}codes/">Survivor: Ace Codes (English) →</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">噠噠戰機禮包碼 →</a> · <a href="{P}ja/codes/" lang="ja">ダダエースのコード →</a></p>'
    helptext = f'<p>For account recovery, billing or missing-reward issues, contact the developer through {ext("https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace", "Google Play · App support")}. For store links and official Discord announcements, visit {ext("https://www.survivor-ace.com/", "Survivor: Ace official website")}.</p>'

    faqs = [
        ('Is Survivor: Ace the same game as Survivor.io?', 'No. Survivor: Ace is a separate mobile aerial roguelike from Gorilla Studio. Codes, player IDs and redemption steps written for Survivor.io do not carry over, so check the Android package name com.survivor.ace before following an older guide.'),
        ('Is Survivor: Ace free, and which platforms is it on?', 'Yes. Survivor: Ace is free to download on iOS (App Store) and Android (Google Play) with optional ads and in-app purchases.'),
        ('Where do I enter gift codes in Survivor: Ace?', 'Open the main lobby’s top-left menu, tap Settings, select Gift Code, paste the uppercase code, and claim rewards in your in-game mailbox. Full steps are on our <a href="/survivor-ace/codes/">English codes page</a>, <a href="/survivor-ace/zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> and <a href="/survivor-ace/ja/codes/" lang="ja">日本語・コード</a>.'),
        ('Do the listed Survivor: Ace codes still work?', 'Twelve general and regional-tag codes (such as ACETW66, ACEJP000, ACEWIN26, GOODACE and ACE666) have no posted expiry date as of Dec 21, 2026 (checked alongside the v1.7.0 update). Limited-time codes from October and November—including FLY185, BLESSU, ACEWIN, TRICKY, DAY777 and ACE777—have passed their deadlines. Do not confuse Survivor.io winter codes such as majorsnow26 or minorsnow26 with Survivor: Ace.'),
        ('Which weapon should I pick first in Survivor: Ace?', 'Start with long-range or reliable crowd-clear weapons such as Rapid-Fire Cannon, Explosive Missile, Magnet Storm or Energy Blade, and focus upgrades on 1–2 main weapons to trigger their branching breakthroughs early.'),
        ('Should I upgrade my current weapon or take a new attack?', 'Upgrade your main weapon first. Because Survivor: Ace triggers weapon breakthroughs by picking the same weapon repeatedly rather than pairing a separate passive, focusing 1–2 weapons scales much faster than filling every slot with low-level picks.'),
        ('Are in-run upgrades and equipment the same decision?', 'No. In-run drafts only affect the current sortie, while equipment (unlocked after Chapter 1), Parts (Chapter 20) and Drones (Chapter 24) provide permanent stats and passives between runs.'),
        ('Is there a Traditional Chinese or Japanese guide?', 'Yes. We maintain beginner guides, weapon &amp; equipment guides, and code lists in both <a href="/survivor-ace/zh-hant/beginners-guide/" lang="zh-Hant">繁體中文</a> and <a href="/survivor-ace/ja/beginners-guide/" lang="ja">日本語</a>.'),
        ('Does Survivor: Ace have co-op or multiplayer?', 'Survivor: Ace is primarily a single-player stage-clearing mobile game. Servers open for 32+ days unlock Cross-Region features (cross-server Guilds and shared region chat), alongside regular events, rather than real-time co-op campaign stages.'),
    ]
    patch_170 = (
        '<p>Both mobile storefronts list <strong>Survivor: Ace v1.7.0</strong> (Google Play updated Dec 13, 2026; App Store tw/jp/sg/us released Dec 21, 2026). Official store notes and December announcements highlight:</p>'
        '<ul>'
        '<li><strong>Snow Expedition limited-time event:</strong> Monthly winter exploration event (雪境探險 / 雪原探検) unlocked once a server reaches Day 31 and you clear Chapter 20, featuring daily sign-ins, ice-field treasure draws, new fighter <strong>Nightmare</strong> and new Pilots.</li>'
        '<li><strong>New roster additions:</strong> 3 new weapons and 3 new Pilots added (see our <a href="/survivor-ace/zh-hant/weapons-equipment/#pilots-v170" lang="zh-Hant">繁中武器與駕駛員表</a> for the official Traditional Chinese pilot stat &amp; skill breakdown).</li>'
        '<li><strong>Cross-region servers &amp; optimization:</strong> Cross-region Guilds and chat unlock on servers open 32+ days (launched Dec 10, 2026), alongside v1.7.0 battle lag reduction, foldable-phone UI fixes (including iPhone Duo) and general bug fixes.</li>'
        '</ul>'
        '<p>Store changelogs do not list individual names or breakthrough branches for the 3 new weapons yet; our existing weapon evolution tables stay anchored to the previously verified 11-weapon baseline until full weapon data is confirmed.</p>'
    )
    faq = '<section id="faq"><h2>Survivor: Ace FAQ</h2>' + ''.join(f'<details><summary>{q}</summary><p>{x}</p></details>' for q, x in faqs) + '</section>'
    body = intro + cards + '<div class="wrap"><div class="hub-sections prose">' + section('start', 'Start here: one useful first loop', start) + section('patch-170', 'v1.7.0 update highlights (Dec 2026)', patch_170) + zh + section('weapons', 'Weapon & gear priorities', choices) + section('progression', 'Permanent unlock milestones', prep) + section('codes', 'Code guides & redemption', codes_sec) + section('help', 'Official help & community', helptext) + faq + '</div></div>'
    return P, shell(P, 'Survivor: Ace Guides — Getting Started & Codes', 'Start Survivor: Ace with a clear first-run checklist, upgrade decision help, Japanese beginner guidance and source-qualified Chinese and Japanese codes.', body, content=True, image=A + 'flight-loop.png', fmt='hub')


def beginner(shell):
    parts = []
    parts.append(('first-run', '最初の一周で押さえる3つの基本', '<p><strong>ダダエース（サバイバーエース / Survivor: Ace）</strong>は画面ドラッグで自機を動かし、自動射撃で敵を倒す縦スクロール空戦ローグライクです。序盤は以下の3点を意識すると安定します。</p><ol><li><strong>画面下部で回避を優先する：</strong>攻撃は自動なので、敵弾とレーザーの予兆を見て避けることに集中します。</li><li><strong>主力武器を1〜2本に絞る：</strong>同じ武器を重ねて強化し、早めに上位進化（突破）を目指します。</li><li><strong>弱点属性を確認する：</strong>ステージ敵の弱点属性なら与ダメージ+30%、耐性属性だと大幅減衰するため、詰まったら属性を見直します。</li></ol>'))

    weapons = table(
        ['序盤の代表的な武器', '攻撃タイプ', '向いている場面'],
        [
            ['速射キャノン', '前方連射（物理）', '遠距離から安全にボス・雑魚へ集中攻撃したいとき'],
            ['爆燃ミサイル', '遠距離爆発（炎）', '距離を取りつつ範囲火力で敵の群れを削りたいとき'],
            ['高エネルギーレーザー', '前方貫通（エネルギー）', '縦に並んだ敵編隊をまとめて貫きたいとき'],
            ['フロストブレード', '自動追尾（氷）', '回避に集中しながら移動中に敵を削りたいとき'],
            ['灼熱ビーム', '近中距離の継続照射（炎）', '近づいてきた敵を優先的に焼き切りたいとき'],
        ],
    ) + f'<p>全11系統の武器進化表や最強Tier評価は <a href="{JP_W}">ダダエース最強武器・最強装備おすすめ</a> にまとめています。</p>'
    parts.append(('weapons', '初期武器の選び方', weapons))

    draft = table(
        ['詰まった状況', '戦闘中の選び方', '避けたい選び方'],
        [
            ['敵に当たるが倒し切れない', '今持っている主力武器の強化・突破を優先する', '未所持の低レベル武器を次々増やす'],
            ['敵に狙いを合わせにくい', '追尾系（フロストブレード等）や広範囲攻撃を1本足す', '前方直線のみの武器で固める'],
            ['ボス前にHPが尽きる', '弾消し・回復系や耐久寄りの候補を優先する', '火力だけを上げて被弾対策を後回しにする'],
        ],
    )
    parts.append(('draft', '武器を増やす？ 今の武器を強化する？', draft))

    equip = table(
        ['解放タイミング', '解放される機能', '序盤の進め方'],
        [
            ['チャプター1クリア', '装備・武器変更', '「装備」タブ中央から武器変更が可能。まずは手持ちの高レア装備を装着'],
            ['チャプター2プレイ', 'エース／エリート装備ボックス', 'ギフトコードや7日間カーニバルのキーで装備を補強'],
            ['チャプター20クリア', 'パーツ', '火力や耐久を底上げするパーツ枠が解放'],
            ['チャプター24クリア', 'ドローン', '支援ドローンを装備可能になる'],
            ['サーバー31日＋20章クリア', '雪原探検（Ver 1.7.0 期間限定）', '毎日ログイン・探宝イベントで新機体や新パイロット報酬を獲得'],
            ['サーバー32日経過', 'クロスサーバー区画（ギルド／チャット）', '同一エリア内の別サーバーギルド参加や共通チャットが解放（自サーバーイベントは継続）'],
        ],
    ) + f'<p>Sランク「エースフライト」5部位の性能や、揃うまでのエクセレント4シリーズ（ターボチャージ／過負荷パワー／ヴァンガード／ロングレンジタクティカル）比較は <a href="{JP_W}#equipment">最強装備・パーツ・ドローン解放ガイド</a> を参照してください。</p>'
    parts.append(('equipment', '章クリアで解放される育成機能', equip))

    retry = '<ol><li>負けたチャプターと「弾に当たって落ちた／敵が処理しきれなかった」のどちらかを記録する。</li><li>処理不足なら主力武器の集中強化と弱点属性を確認、被弾死ならHP回復・ダメージ軽減装備を見直す。</li><li>7日間カーニバルの活躍度報酬（200でエースキー×5、500でエクセレント装備箱、700でSランク装備箱）を優先回収する。</li></ol>'
    parts.append(('retry', '詰まったときの見直し手順', retry))

    rewards = f'<p>ギフトコードの最新一覧と期限切れリストは <a href="{P}ja/codes/">ダダエースのコード・入力方法</a> で確認できます。</p><h3>Ver 1.7.0 アップデート概要（2026年12月）</h3><p>Google Play（12月13日更新）・App Store（12月21日配信）ともに最新バージョンは <strong>Ver 1.7.0</strong> です。公式ストア更新履歴では、期間限定イベント<strong>「雪原探検」</strong>の開催、<strong>新武器3種・新パイロット3名</strong>の追加に加え、戦闘中のカクつきを軽減するパフォーマンス最適化および iPhone Duo などの折りたたみスマートフォン向け画面表示最適化が案内されています。</p><h3>リクエストコード 10101 / エラーコード -3 が出たとき</h3><ol><li>公式Xやゲーム内お知らせでメンテナンス・通信障害が出ていないか確認する。</li><li>Wi-Fi とモバイルデータ通信を切り替え、VPN・広告ブロックを一時オフにする。</li><li>アプリを完全終了して再起動し、ストアで最新バージョン（Ver 1.7.0 以降）に更新する。</li><li><strong>注意：</strong>アカウント連携・引き継ぎ設定前にアプリを削除・再インストールするとデータが消える恐れがあるため、最後の手段にしてください。</li></ol><p>課金・アカウント復旧は {ext("https://play.google.com/store/apps/details?hl=ja&id=com.survivor.ace", "Google Play · アプリのサポート")} へ問い合わせてください。</p>'
    parts.append(('rewards', 'ギフトコードとエラー対処（10101 / -3）', rewards))

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・序盤攻略</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · 序盤ガイド</span><h1>ダダエース序盤攻略：武器選びと育成の進め方</h1>'
        f'<p class="answer">ダダエース（サバイバーエース）の序盤は、遠距離または追尾の主力武器を1〜2本に絞って集中強化し、チャプター1で装備、チャプター2で装備ボックスを解放して生存力を固めるのが最短ルートです。パーツは20章、ドローンは24章で解放されます。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>'
        f'<p><a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁體中文新手攻略 →</a> · <a href="{JP_W}">最強武器・最強装備一覧 →</a></p></header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + f'<section class="related"><h2>次に見るページ</h2><a href="{JP_W}">ダダエース最強武器・最強装備 →</a><a href="{P}ja/codes/">日本語ギフトコード →</a><a href="{P}#guides">Survivor: Ace ガイド一覧 →</a></section></article>{toc}</div>'
    )
    return JP, shell(JP, 'ダダエース序盤攻略｜武器選びと装備育成', 'ダダエースの初期武器、ランダムな強化候補、戦闘後の装備を分けて比較。日本版と海外の出典の違い、負けた後に確認する項目を整理します。', body, lang='ja', content=True)


def weapons_ja(shell):
    parts = []
    w_rows = [
        ['S', '速射キャノン', '物理', 'ガトリングキャノン', 'ゴーストキャノン', '遠距離から安定した高DPS。ボス戦・周回どちらも優秀'],
        ['S', '爆燃ミサイル', '炎', '花火ミサイル', '—', '距離を保ちつつ範囲爆発で集団を削りやすい'],
        ['A', '酸性ブラックホール', '酸', '大食いブラックホール', '—', '継続範囲ダメージで敵の進行を抑えやすい'],
        ['A', 'マグストームキャノン', '電磁', 'リズムノートガン', '—', '広範囲の扇状攻撃で雑魚処理に強い'],
        ['A', 'アシッドガン', '酸', 'スライムバブルガン', '—', '酸属性弱点のステージで安定したサブ火力'],
        ['A', '高エネルギーレーザー', 'エネルギー', '星輝レーザー', '—', '前方貫通で縦列の敵編隊を一掃しやすい'],
        ['B', 'アークブラスター', '電磁', 'ネオンビートガン', '—', '電磁属性の補助火力'],
        ['B', 'フロストブレード', '氷', '氷蝶ブレード', '—', '自動追尾で回避重視の立ち回りと好相性'],
        ['B', 'エネルギーブレード', 'エネルギー', '星空の剣', '—', '近距離寄りだが弾消し・回復派生で高難度の生存に活躍'],
        ['B', 'フロストソー', '氷', '氷棘ボール', '—', '常駐回転系で接近する雑魚・弾幕対策向け'],
        ['B', '灼熱ビーム', '炎', '花火ビーム', 'パンプキン熱波', '近距離の敵を素早く焼き切る炎属性ビーム'],
    ]
    w_html = '<p>ダダエースの武器評価は<strong>遠距離から安全に火力を出せる武器</strong>が汎用性で優位です。全武器とも基礎スキン効果として対応属性ダメージ+10%・会心ダメージ+10%を持ちます。進化2が空欄の系統は未確認・未実装枠を含みます。</p><p><strong>Ver 1.7.0 追記（2026年12月21日確認）：</strong>Google Play（12/13）・App Store（12/21）配信の Ver 1.7.0 では<strong>新武器3種・新パイロット3名</strong>と期間限定イベント「雪原探検」が追加されました。公式ストア更新履歴に新武器の個別名称・進化分岐は未記載のため、下表は Ver 1.6.0 までに確認済みの既存11系統基準を維持し、ゲーム内データ確認後に順次反映します。</p>'
    w_html += table(['Tier', '初期武器', '属性', '進化1', '進化2', '特徴・使いどころ'], w_rows)
    w_html += '<p><strong>武器の変更方法：</strong>ホーム画面下部の「装備」タブを開き、中央の「武器」アイコンから切り替えられます。</p>'
    parts.append(('weapons', '最強武器ランキング＆全11系統の進化一覧', w_html))

    eq_rows = [
        ['S', 'エースフライトヘルメット', '修理キットドロップ率+15%、40秒ごとに狂暴補給物資。赤品質で狂暴終了時に全画面衝撃波'],
        ['S', 'エースフライトスーツ', 'HP50%超でダメージ軽減+20%、被弾時に敵弾を防ぐ巨大シールド発射。黄品質で弾3発防御ごとに攻撃力+60%'],
        ['S', 'エースパイロットネックレス', '序盤3ウェーブ全武器CT-30%、低HPほど攻撃力最大+35%。黄品質で被弾時に全武器CT即リセット'],
        ['S', 'エースフライトブーツ', '修理キット回復量アップ、会心時回復、初回致命ダメージ時にHP20%回復＋2秒無敵。黄品質で修理キット取得時攻撃+60%'],
        ['A', 'エースフライトグローブ', '攻撃力アップ、低HP敵へダメージ+30%、6回攻撃ごとに次撃大幅強化'],
    ]
    eq_html = '<p>後半ステージほど敵弾を完全に避け切るのが難しくなるため、<strong>HP維持（修理キット・ダメージ軽減・致命傷回避）</strong>ができる Sランク「エースフライト」系が最優先です。同じシリーズで揃えるセットボーナスは確認されていないため、強い部位から品質（エピック+2・黄・赤）を上げて問題ありません。</p>'
    eq_html += table(['評価', 'Sランク装備（部位）', '主な効果（品質解放込み）'], eq_rows)
    eq_html += '<p><strong>生存重視のおすすめ構成：</strong>エースフライトヘルメット ＋ エースフライトスーツ ＋ エースフライトブーツの3部位を軸にすると、回復機会・被ダメ軽減・復活保険が揃い攻略が安定します。</p>'
    parts.append(('equipment', '最強装備ランキング（Sランク・エースフライト5部位）', eq_html))

    ex_rows = [
        ['ターボチャージ', '攻撃の回転率・CT短縮', 'ヘルメット・スーツ・ブーツ（A）、グローブ（CTリセット15%→赤25%）'],
        ['過負荷パワー', '撃破数に応じた強化', 'ヘルメット・スーツ・ブーツ（A／ブーツは50体撃破ごとに最大HP+5%、最大+25%）'],
        ['ヴァンガード', '耐久・ウェーブ回復', 'ヘルメット・ブーツ（A／ブーツはウェーブ終了時HP2.5%回復）'],
        ['ロングレンジタクティカル', '遠距離ダメージ強化', 'ヘルメット・スーツ・ブーツ（A）、グローブ（遠距離ダメージ最大+30%）'],
    ]
    ex_html = '<p>Sランク装備が揃うまでは、以下のエクセレント装備4シリーズをつなぎとして強化します。装備を切り替える際は、レアリティだけでなく<strong>現在の品質で解放済みの効果</strong>を確認してください。</p>'
    ex_html += table(['シリーズ名', '特徴', 'おすすめ部位・代表効果'], ex_rows)
    parts.append(('excellent', '無課金・序盤向けエクセレント装備4シリーズ比較', ex_html))

    ul_rows = [
        ['装備・武器変更', 'チャプター1クリア', 'メイン戦力。まずはエピック以上の部位を揃える'],
        ['装備ボックス（ガチャ）', 'チャプター2プレイ', 'エースキー（エース装備箱）／エリートキー（エリート装備箱）を使用'],
        ['7日間カーニバル', '新サーバー開始〜7日間', '活躍度200：エースキー×5／500：エクセレント装備箱／700：ランダムSランク装備箱'],
        ['パーツ', 'チャプター20クリア', '中盤以降の火力・耐久底上げ枠'],
        ['ドローン', 'チャプター24クリア', '支援ドローンを装備可能（近接防御型／貫通ビーム型）'],
        ['雪原探検（Ver 1.7.0 イベント）', 'サーバー開設31日＋20章クリア', '毎日ログイン・探宝報酬で新機体や新パイロット3名関連アイテムを入手'],
    ]
    parts.append(('unlocks', '装備の入手方法とパーツ・ドローン解放条件', table(['機能・入手先', '解放条件／目安', 'ポイント'], ul_rows)))

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・最強武器＆装備</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · 武器・装備</span><h1>ダダエース最強武器・最強装備おすすめと解放条件</h1>'
        f'<p class="answer">武器は遠距離から安定して火力を出せる「速射キャノン」「爆燃ミサイル」が最優先、装備は生存力を大幅に伸ばすSランク「エースフライトヘルメット・スーツ・ブーツ」の3部位が最有力です。パーツはチャプター20、ドローンはチャプター24クリアで解放されます。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>'
        f'<p><a href="{ZH_W}" lang="zh-Hant">繁體中文：武器、裝備與僚機推薦 →</a></p></header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + f'<section class="related"><h2>関連ガイド</h2><a href="{JP}">ダダエース序盤攻略 →</a><a href="{P}ja/codes/">最新ギフトコード一覧 →</a><a href="{P}#guides">Survivor: Ace ガイド一覧 →</a></section></article>{toc}</div>'
    )
    return JP_W, shell(JP_W, 'ダダエース最強武器・最強装備おすすめ｜パーツ・ドローン解放条件', 'ダダエース（サバイバーエース）の全11武器進化一覧、S級エースフライト最強装備5部位、エクセレント代用装備、パーツ（20章）・ドローン（24章）解放条件をまとめました。', body, lang='ja', content=True)


def make_pages(shell):
    return [hub(shell), beginner(shell), weapons_ja(shell)]
