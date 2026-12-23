"""Reproducible Survivor Ace hub and task pages; never hosts game code."""
from site_analytics import write_html
from pathlib import Path
from html import escape
from guide_images import decorate
from build_pokebonk import ext, table, section

ROOT = Path(__file__).resolve().parents[1]
P = '/survivor-ace/'
BASE = 'https://megabonk.org'
ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
UPDATED = '2026-12-21'
PATHS = {
    'en': P + 'codes/',
    'zh-Hant': P + 'zh-hant/codes/',
    'ja': P + 'ja/codes/',
}
LANG_GROUPS = [
    PATHS,
    {'zh-Hant': P + 'zh-hant/beginners-guide/', 'ja': P + 'ja/beginners-guide/'},
    {'zh-Hant': P + 'zh-hant/weapons-equipment/', 'ja': P + 'ja/weapons-equipment/'},
]

import register_page as RP
MANIFEST = RP.load(ROOT, 'survivor-ace')  # data/survivor-ace-pages.json: nav, footer, hub cards (02 §2.6)


def kind_of(path):
    if path == P:
        return 'hub'
    if path in (P + 'about/', P + 'contact/', P + '404'):
        return 'trust'
    return 'guide'


def shell(path, title, desc, body, lang='en', content=False, image='', error=False, fmt=''):
    kind = kind_of(path)
    if not fmt and kind == 'hub':
        fmt = 'hub'
    fmtattr = f' data-format="{fmt}"' if fmt else ''
    nav = RP.nav_html(MANIFEST, '')
    alts = ''.join(
        f'<link rel="alternate" hreflang="{l}" href="{BASE + u}">'
        for group in LANG_GROUPS
        if path in group.values()
        for l, u in group.items()
    )
    hubcss = '<link rel="stylesheet" href="/assets/survivor-ace/hub.css">' if kind == 'hub' else ''
    main = f'<main id="main">{body}</main>' if kind == 'hub' else f'<main class="wrap" id="main">{body}</main>'
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc, quote=True)}"><link rel="canonical" href="{BASE + path}">{alts}
{ADS if content else ''}{'<meta name="robots" content="noindex,follow">' if error else ''}<link rel="icon" href="/favicon.ico">
<meta property="og:type" content="article"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{BASE + path}">
{f'<meta property="og:image" content="{BASE + image}">' if image else ''}<link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/survivor-ace/theme.css">{hubcss}</head><body{fmtattr} data-v320="1" class="sa-theme sa-{kind} guide-layout"><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="{P}"><img src="/assets/survivor-ace/logo.svg" width="44" height="44" alt=""><span>Survivor: Ace<small>Guides &amp; codes</small></span></a><nav class="desktop-nav" aria-label="Main navigation">{nav}</nav><details class="mobile-nav"><summary>Menu ☰</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details></div></header>
{main}{RP.footer_html(MANIFEST)}</body></html>'''


ACTIVE_CODES = [
    ('ACETW66', 'TW', 'Elite Key ×2 (or Chip Key ×2 in some TW lists), Stamina ×10, Random Gear Blueprint ×100', '精英密鑰×2（部分台服清單標為晶片密鑰×2）、體力×10、隨機裝備藍圖×100', 'エリートキー×2（一部TW記事ではチップキー×2）、スタミナ×10、ランダム装備設計図×100'),
    ('ACETW88', 'TW', 'Chip Key ×2, Stamina ×10, Gold ×5,000', '晶片密鑰×2、體力×10、金幣×5,000', 'チップキー×2、スタミナ×10、ゴールド×5,000'),
    ('ACETW99', 'TW', 'Gems ×100, Random Research Blueprint ×50, Random Gear Blueprint ×100', '寶石×100、隨機科研圖紙×50、隨機裝備藍圖×100', 'ダイヤ×100、ランダム研究設計図×50、ランダム装備設計図×100'),
    ('ACEJP000', 'JP', 'Elite Key ×2, Random Gear Blueprint ×100, Gold ×10,000', '精英密鑰×2、隨機裝備藍圖×100、金幣×10,000', 'エリートキー×2、ランダム装備設計図×100、ゴールド×10,000'),
    ('ACEJP888', 'JP', 'Gems ×100, Random Research Blueprint ×50, Stamina ×10, Gold ×10,000', '寶石×100、隨機科研圖紙×50、體力×10、金幣×10,000', 'ダイヤ×100、ランダム研究設計図×50、スタミナ×10、ゴールド×10,000'),
    ('KRGIFT00', 'KR', 'Elite Key ×2, Random Gear Blueprint ×100, Gold ×10,000', '精英密鑰×2、隨機裝備藍圖×100、金幣×10,000', 'エリートキー×2、ランダム装備設計図×100、ゴールド×10,000'),
    ('KRGIFT55', 'KR', 'Gems ×100, Random Research Blueprint ×50, Stamina ×10', '寶石×100、隨機科研圖紙×50、體力×10', 'ダイヤ×100、ランダム研究設計図×50、スタミナ×10'),
    ('KRGIFT66', 'KR', 'Chip Key ×2, Random Research Blueprint ×50, Gold ×5,000', '晶片密鑰×2、隨機科研圖紙×50、金幣×5,000', 'チップキー×2、ランダム研究設計図×50、ゴールド×5,000'),
    ('KRGIFT88', 'KR', 'Gems ×100, Random Gear Blueprint ×100, Stamina ×10', '寶石×100、隨機裝備藍圖×100、體力×10', 'ダイヤ×100、ランダム装備設計図×100、スタミナ×10'),
    ('ACEWIN26', 'Global', 'Gems ×100, Quantum Key ×1, Stamina ×10, Gold ×10,000', '寶石×100、量子密鑰×1、體力×10、金幣×10,000', 'ダイヤ×100、量子キー×1、スタミナ×10、ゴールド×10,000'),
    ('GOODACE', 'Global', 'Gems ×100, Random Gear Blueprint ×100, Stamina ×10', '寶石×100、隨機裝備藍圖×100、體力×10', 'ダイヤ×100、ランダム装備設計図×100、スタミナ×10'),
    ('ACE666', 'Global', 'Gems ×300, Gold ×3,000–5,000', '寶石×300、金幣×3,000–5,000', 'ダイヤ×300、ゴールド×3,000〜5,000'),
]

EXPIRED_CODES = [
    ('FLY185', '2026-11-20 23:59 (UTC+8)'),
    ('BLESSU', '2026-11-13 23:59 (UTC+8)'),
    ('ACEWIN', '2026-11-08 00:00 (UTC+8)'),
    ('TRICKY', '2026-11-06 23:59 (UTC+8)'),
    ('DAY777', '2026-10-23 18:00'),
    ('ACE777', '2026-10-22'),
    ('GIFT777', '2026-10-15 23:59'),
    ('HAPPY', '2026-10-07 23:59'),
    ('SKY777', '2026-09-27 23:59'),
    ('LUCKY', '2026-09-13 23:59'),
]


def codes(lang):
    if lang == 'en':
        h1 = 'Survivor: Ace Gift Codes & How to Redeem'
        title = 'Survivor: Ace Codes (Dec 2026) — Gift Codes & How to Redeem'
        desc = 'Active and expired Survivor: Ace gift codes checked Dec 4, 2026, plus the official Discord Takeoff Pack and step-by-step redemption instructions.'
        answer = 'Twelve general and region-tagged Survivor: Ace codes (including ACETW66, ACEJP000, KRGIFT00, ACEWIN26, GOODACE and ACE666) have no listed expiry date as of Dec 21, 2026 (checked alongside the v1.7.0 Snow Expedition release). Open the top-left menu, tap Settings → Gift Code, paste the uppercase code, and claim rewards from your in-game mailbox. November limited codes (FLY185, BLESSU, ACEWIN, TRICKY) have passed their deadlines.'
        rows = [[f'<code>{c}</code>', tag, en_r, 'No listed expiry'] for c, tag, en_r, _, _ in ACTIVE_CODES]
        active_html = '<p>Enter codes in uppercase with no trailing spaces. TW, JP and KR prefixes mark the regional campaign tag; depending on your server, cross-region codes may still work or return an invalid message. If a code includes Stamina, you can redeem it now and leave the mail unclaimed until you need energy. No separate universal gift code was published in the v1.7.0 store release notes (Android Dec 13 / iOS Dec 21, 2026); check in-game Snow Expedition notices and official Discord for limited event drops.</p>'
        active_html += table(['Code', 'Tag', 'Listed rewards', 'Status'], rows)
        discord_html = '<p>Beyond universal text codes, Gorilla Studio distributes single-use personal codes through the official Discord server (linked from the official website below). The <strong>Takeoff Pack</strong> gives <strong>Classic Keys ×5</strong> and <strong>Random Equipment Blueprints ×100</strong> via the server’s <code>#giftcode</code> channel.</p>'
        steps = [
            'Open Survivor: Ace and finish the opening tutorial so the main lobby unlocks.',
            'Tap the top-left menu icon (three lines or profile icon).',
            'Select <strong>Settings</strong>, then tap <strong>Gift Code</strong>.',
            'Paste the exact uppercase code with no extra spaces and confirm.',
            'Open your <strong>in-game mailbox</strong> to collect the items.',
        ]
        redeem_html = '<ol>' + ''.join(f'<li>{s}</li>' for s in steps) + '</ol><p>Elite Keys unlock use at the Elite Gear Box after clearing Stage 2.</p>'
        exp_rows = [[f'<code>{c}</code>', d] for c, d in EXPIRED_CODES]
        exp_html = '<p>These limited-time codes have passed their posted UTC+8 or announcement deadlines as of Dec 21, 2026 and are kept here so you do not waste time retyping them:</p>' + table(['Expired code', 'Posted deadline'], exp_rows)
        diff_html = '<p>Some published lists disagree on whether <code>ACETW66</code> drops Elite Keys ×2 or Chip Keys ×2, and whether <code>ACE666</code> grants 3,000 or 5,000 Gold. Check your mailbox item icon after redeeming—Chip Keys and Elite Keys open different chests.</p><ul><li><strong>Already claimed:</strong> Each code works once per account; check your mailbox history.</li><li><strong>Invalid code:</strong> Verify uppercase spelling, remove trailing spaces, and check whether the code is in the expired table above.</li><li><strong>Missing menu or reward:</strong> Confirm your app version and contact support via the Google Play listing.</li></ul>'
        which_html = f'<p>Survivor: Ace (<code>com.survivor.ace</code>, Gorilla Studio) is a separate aerial shooter from Survivor.io (<code>com.dxx.firenow</code>). Survivor.io seasonal winter codes (such as <code>majorsnow26</code> or <code>minorsnow26</code>), web redemption pages and player-ID codes do not work here.</p><p>{ext("https://www.survivor-ace.com/", "Survivor: Ace official website")} · {ext("https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace", "Google Play · App support")}</p>'
        parts = [
            ('codes', 'Active Survivor: Ace gift codes', active_html),
            ('discord', 'Official Discord Takeoff Pack', discord_html),
            ('redeem', 'How to redeem gift codes', redeem_html),
            ('expiry', 'Expired codes (Nov–Oct 2026)', exp_html),
            ('help', 'Reward notes & troubleshooting', diff_html),
            ('which-game', 'Not Survivor.io — check the game first', which_html),
        ]
        lang_links = f'<p><a href="{PATHS["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a> · <a href="{PATHS["ja"]}" lang="ja">日本語ギフトコード →</a></p>'
        toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        body = (
            f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Gift Codes</nav>'
            f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Codes</span><h1>{h1}</h1>'
            f'<p class="answer">{answer}</p>'
            f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>{lang_links}</header>'
            f'<div class="article-layout"><article class="prose">'
            + ''.join(section(*part) for part in parts)
            + f'<section class="related"><h2>Next guides</h2><a href="{P}#start">First-run checklist →</a><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁中武器與裝備推薦 →</a><a href="{P}ja/weapons-equipment/" lang="ja">日本語：最強武器・装備 →</a><a href="{P}#guides">All Survivor: Ace guides →</a></section></article>{toc}</div>'
        )
        return PATHS['en'], shell(PATHS['en'], title, desc, body, 'en', True, fmt='codes')

    zh = lang == 'zh-Hant'
    h1 = '噠噠戰機禮包碼與輸入方法' if zh else 'ダダエースのコードと入力方法'
    title = '噠噠戰機禮包碼與輸入方法｜來源核對' if zh else 'ダダエースのギフトコード・入力方法と期限'
    desc = '整理噠噠戰機已報道禮包碼、輸入位置及來源期限，標出獎勵衝突與未實兌限制，避免混用噠噠特攻代碼。' if zh else 'ダダエースの掲載コード、入力手順、期限を整理。報酬の食い違いと未検証の範囲を示し、ダダサバイバーとの取り違えを防ぎます。'
    if zh:
        answer = '截至 2026-12-21（配合 v1.7.0「雪境探險」更新複核），未標註截止日的《噠噠戰機》（又常搜尋為達達戰機）禮包碼／兌換碼共有 12 組，包含 ACETW66、ACETW88、ACETW99、ACEJP000、ACEWIN26、GOODACE、ACE666 等。於主畫面左上選單 → 設定 → 禮包碼輸入大寫代碼，獎勵會寄到信箱。11 月限時碼 FLY185、BLESSU、ACEWIN、TRICKY 均已超過截止日。'
        rows = [[f'<code>{c}</code>', tag, zh_r, '未標期限'] for c, tag, _, zh_r, _ in ACTIVE_CODES]
        body_codes = '<p>建議直接複製大寫序號並確認前後沒有空白。TW／JP／KR 為活動標記，實際是否跨服通用以帳號所屬伺服器為準。含體力的獎勵兌換後可先留在信箱，需要推圖時再領取。v1.7.0 雙商店更新日誌（Android 12/13、iOS 12/21）未另行附帶新的全服通用序號，活動限時碼仍以遊戲內公告與官方 Discord 為準。</p>'
        body_codes += table(['禮包碼／序號', '區域標記', '對應獎勵參考', '狀態'], rows)
        discord_body = '<p>除了通用序號，官方 Discord 伺服器的 <code>#giftcode</code> 頻道會發放一次性個人專屬序號（如啟航禮包 Takeoff Pack：經典密鑰×5、隨機裝備藍圖×100），可透過下方官網連結進入官方社群查詢最新公告。</p>'
        exp_rows = [[f'<code>{c}</code>', d, '已過期'] for c, d in EXPIRED_CODES]
        expired = '<p>以下限時序號皆已超過公告截止時間（2026-12-21 複核），整理在此避免重複嘗試：</p>' + table(['已過期代碼', '公告截止時間', '狀態'], exp_rows)
        steps = [
            '完成新手教學進入遊戲大廳，點選左上方三橫線選單（或頭像）。',
            '開啟「設定」，點選「禮包碼」（Gift Code）。',
            '貼上完整大寫代碼、去掉前後空白並按確認。',
            '回到遊戲內「信箱」領取獎勵（精英密鑰需通關第 2 章開啟精英裝備箱後使用）。',
        ]
        redeem = '<ol>' + ''.join(f'<li>{x}</li>' for x in steps) + '</ol>'
        conflict = table(
            ['代碼', '獎勵說法差異', '建議處理'],
            [
                ['<code>ACETW66</code>', '部分台服攻略標為「晶片密鑰×2」，日文清單標為「精英密鑰×2」', '領取後依信箱實際道具圖示為準，晶片與裝備箱用途不同'],
                ['<code>ACE666</code>', '金幣數量各清單介於 3,000 至 5,000', '鑽石×300 一致，以實際入帳為準'],
            ],
        )
        helptext = '<ul><li><strong>提示已領取：</strong>同一組序號每帳號限用一次，請先查信箱紀錄。</li><li><strong>提示無效：</strong>先確認大寫拼寫與空白，並比對上方已過期清單或伺服器限制。</li><li><strong>找不到入口或未收到獎勵：</strong>截圖留存版本號，透過 Google Play 開發者支援聯繫客服。</li></ul>'
        identity = f'<p>本頁對象為 Gorilla Studio 推出的空戰射擊手遊 <strong>《噠噠戰機》（Survivor: Ace，套件 <code>com.survivor.ace</code>）</strong>，與《噠噠特攻》（Survivor.io）不同，請勿混用《噠噠特攻》冬季序號（例如 <code>majorsnow26</code>、<code>minorsnow26</code>）或網頁兌換入口。</p><p>{ext("https://www.survivor-ace.com/", "噠噠戰機官方網站")} · {ext("https://forum.gamer.com.tw/B.php?bsn=86353", "巴哈姆特噠噠戰機板")}</p>'
        parts = [
            ('codes', '最新未過期禮包碼一覽', body_codes),
            ('discord', '官方 Discord 專屬禮包', discord_body),
            ('redeem', '禮包碼在哪裡輸入？', redeem),
            ('expiry', '已過期禮包碼紀錄（11 月–10 月）', expired),
            ('differences', '獎勵說法不同時怎麼判斷？', conflict),
            ('help', '輸入失敗或沒收到？', helptext),
            ('which-game', '先確認不是噠噠特攻與官方入口', identity),
        ]
        lang_links = f'<p><a href="{PATHS["en"]}" lang="en">English codes →</a> · <a href="{PATHS["ja"]}" lang="ja">日本語のコード一覧 →</a></p>'
        toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        related = f'<section class="related"><h2>站內相關攻略</h2><a href="{P}zh-hant/weapons-equipment/">噠噠戰機武器、裝備與僚機推薦 →</a><a href="{P}zh-hant/beginners-guide/">繁中新手攻略 →</a><a href="{P}codes/" lang="en">English Gift Codes →</a><a href="{P}ja/codes/" lang="ja">日本語ギフトコード →</a></section>'
        crumb = '禮包碼'
    else:
        answer = '2026年12月21日時点（Ver 1.7.0「雪原探検」配信にあわせ再確認）で期限記載のないダダエース（サバイバーエース）のギフトコードは ACETW66・ACEJP000・KRGIFT00・ACEWIN26・GOODACE・ACE666 など全12種です。ホーム左上三本線 → 設定 → ギフトコード（コード引き換え）から大文字で入力し、メールで受け取ります。11月の期間限定コード（FLY185・BLESSU・ACEWIN・TRICKY）は期限切れです。'
        rows = [[f'<code>{c}</code>', tag, ja_r, '期限記載なし'] for c, tag, _, _, ja_r in ACTIVE_CODES]
        body_codes = '<p>大文字・小文字を区別するため、そのままコピーして前後の空白を除いて入力してください。TW・JP・KR は配布地域の目印で、サーバー条件により使えない場合があります。スタミナ付きコードは交換後にメールへ残しておくと消費タイミングを調整できます。Ver 1.7.0 のストア更新履歴（Google Play 12/13・App Store 12/21）には新しい共通コードの記載はなく、期間限定配布はゲーム内お知らせと公式 Discord を確認してください。</p>'
        body_codes += table(['ギフトコード', '地域目印', '報酬内容', '状態'], rows)
        discord_body = '<p>共通コード以外に、公式 Discord の <code>#giftcode</code> チャンネルで個人用1回限定コード（Takeoff Pack：クラシックキー×5、ランダム装備設計図×100 など）が配布されることがあります。最新告知は公式サイト記載の公式SNS・Discordで確認してください。</p>'
        exp_rows = [[f'<code>{c}</code>', d, '期限切れ'] for c, d in EXPIRED_CODES]
        expired = '<p>以下の期間限定コードは2026年12月21日時点で期限を過ぎています（再入力の手間を省くため記録しています）：</p>' + table(['期限切れコード', '掲載期限', '状態'], exp_rows)
        steps = [
            'チュートリアルを進めてメイン画面（キャンペーン）を開く。',
            '左上の三本線メニュー（プロフィール下）をタップする。',
            '「設定」から「ギフトコード」（または「コード引き換え」）を選ぶ。',
            'コード全文を大文字で入力し、空白を除いて確定（OK）を押す。',
            'ゲーム内メールボックスから報酬を受け取る（エリートキーはチャプター2解放後のエリート装備ボックスで使用）。',
        ]
        redeem = '<ol>' + ''.join(f'<li>{x}</li>' for x in steps) + '</ol>'
        conflict = table(
            ['コード', '報酬表記の相違', '確認ポイント'],
            [
                ['<code>ACETW66</code>', '日本語一覧は「エリートキー×2」、一部台湾記事では「チップキー×2」', 'メールで届いた実際のキー種類を確認し、対応ボックスで使用'],
                ['<code>ACE666</code>', 'ゴールドは3,000〜5,000と表記差あり', 'ダイヤ×300は共通、実際の受取数をメールで確認'],
            ],
        )
        helptext = '<ul><li><strong>受取済みと出る：</strong>原則1アカウント1回限りです。メール履歴を確認してください。</li><li><strong>無効と出る：</strong>大文字・空白の誤り、または上記期限切れ・地域制限の可能性があります。</li><li><strong>メールが届かない：</strong>アプリを再起動し、解消しない場合はストア記載の公式サポートへ問い合わせてください。</li></ul>'
        identity = f'<p>対象は Gorilla Studio の空戦シューティング <strong>『ダダエース（Survivor: Ace / <code>com.survivor.ace</code>）』</strong> です。別作品『ダダサバイバー（Survivor.io）』の冬季コード（<code>majorsnow26</code>・<code>minorsnow26</code> など）やWeb交換ページは使えません。</p><p>{ext("https://www.survivor-ace.com/", "ダダエース公式サイト")} · {ext("https://play.google.com/store/apps/details?hl=ja&id=com.survivor.ace", "Google Play · サポート")}</p>'
        parts = [
            ('codes', '現在使える可能性のあるギフトコード一覧', body_codes),
            ('discord', '公式 Discord 限定パック', discord_body),
            ('redeem', 'ギフトコードの入力方法', redeem),
            ('expiry', '期限切れコード一覧（11月〜10月）', expired),
            ('differences', '報酬表記の違いと注意点', conflict),
            ('help', '入力できない・届かないときの対処', helptext),
            ('which-game', 'ダダサバイバーとの違いと公式リンク', identity),
        ]
        lang_links = f'<p><a href="{PATHS["en"]}" lang="en">English codes →</a> · <a href="{PATHS["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a></p>'
        toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        related = f'<section class="related"><h2>関連ガイド</h2><a href="{P}ja/weapons-equipment/">ダダエース最強武器・最強装備・解放条件 →</a><a href="{P}ja/beginners-guide/">日本語・序盤攻略 →</a><a href="{P}codes/" lang="en">English Gift Codes →</a><a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼 →</a></section>'
        crumb = 'コード'

    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / {crumb}</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Codes</span><h1>{h1}</h1>'
        f'<p class="answer">{answer}</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>{lang_links}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*part) for part in parts)
        + f'{related}</article>{toc}</div>'
    )
    return PATHS[lang], shell(PATHS[lang], title, desc, body, lang, True, fmt='codes')


def build():
    pages = [codes(l) for l in PATHS]
    from survivor_ace_hub import make_pages as make_hub_pages
    pages += make_hub_pages(shell)
    from survivor_ace_zh import make_pages as make_zh_pages
    pages += make_zh_pages(shell)

    def crumb(label):
        return f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> <span aria-hidden="true">›</span> <span aria-current="page">{label}</span></nav>'

    gp = ext('https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace', 'Google Play · Survivor: Ace App support')
    about = (
        '<section><h2>Who these guides are for</h2><p>These are independent, unofficial guides to Survivor: Ace, the mobile aerial roguelike listed under Gorilla Studio on Google Play and the App Store. We are not Gorilla Studio, its publisher or its game support, and we cannot access or restore accounts.</p></section>'
        '<section><h2>Where the information comes from</h2><p>The game’s identity, platforms and price model come from its official website and store listing. Weapon evolutions, equipment tiers, unlock milestones and gift code deadlines are cross-checked across Japanese, Traditional Chinese and English guides and community wikis. When lists disagree on a reward or edition detail, the page notes the difference directly.</p></section>'
        f'<section><h2>What was checked, and when</h2><p>Store listings (v1.7.0 on Google Play Dec 13, 2026 and App Store Dec 21, 2026), gift code deadlines, weapon/equipment tables and unlock milestones were last reviewed on December 21, 2026.</p></section>'
        f'<section><h2>What this section covers</h2><ul><li><a href="{P}">Survivor: Ace hub</a>: overview, first-run loop and quick links.</li><li><a href="{P}codes/">English gift codes</a>, <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> and <a href="{P}ja/codes/" lang="ja">日本語・コード</a>: active and expired codes with redemption steps.</li><li><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁中武器、裝備與僚機推薦</a> and <a href="{P}ja/weapons-equipment/" lang="ja">日本語・最強武器・装備</a>: weapon evolutions, S-tier gear and unlock milestones.</li><li><a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁中新手攻略</a> and <a href="{P}ja/beginners-guide/" lang="ja">日本語・序盤攻略</a>: beginner routing and progression basics.</li></ul></section>'
        f'<section><h2>Corrections</h2><p>Found an expired code, a weapon detail that changed in a new patch or a translation mistake? Tell us on the <a href="{P}contact/">contact page</a> and include the page URL and your region.</p></section>'
    )
    contact = (
        '<section><h2>What to report</h2><p>Email <a href="mailto:contact@megabonk.org?subject=%5BMegabonk.org%5D%20Website%20feedback">contact@megabonk.org</a> about expired or mistyped codes, weapon or equipment notes that need updating, wrong translations or broken links in these Survivor: Ace guides. Include the page URL, your region and the date. Do not send passwords or account credentials.</p></section>'
        f'<section><h2>What we cannot help with</h2><p>Redemption failures, purchases, missing rewards and account recovery are handled by the game’s support, not by us: {gp}. We cannot credit rewards or recover accounts.</p></section>'
        f'<section><h2>Where to look first</h2><p><a href="{P}codes/">English Gift Codes</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> · <a href="{P}ja/codes/" lang="ja">日本語・コード</a> · <a href="{P}#guides">All Survivor: Ace guides</a></p></section>'
    )
    for slug, title, label, text in [
        ('about/', 'About the Survivor Ace guides', 'About these guides', about),
        ('contact/', 'Contact the guide editors', 'Contact', contact),
    ]:
        path = P + slug
        pages.append((path, shell(path, title + ' | Megabonk.org', 'Publisher, source-review method and contact for the independent Survivor Ace task guides.', f'{crumb(label)}<article class="legal" id="guide"><h1>{title}</h1><p class="meta">Updated {UPDATED}</p>{text}</article>')))
    pages.append((P + '404.html', shell(P + '404', 'Page not found | Survivor: Ace Guides', 'This guide page could not be found.', f'<article class="legal"><h1>Page not found</h1><p>Find the current guides and code pages from the <a href="{P}">Survivor: Ace guide index</a>.</p></article>', error=True)))

    final = []
    for path, html in pages:
        slug = path[len(P):].strip('/')
        if slug in MANIFEST['by']:
            html = RP.apply_page(html, MANIFEST, slug)
        final.append((path, html))
    pages = final
    for path, html in pages:
        f = ROOT / path.lstrip('/') if path.endswith('.html') else ROOT / path.lstrip('/') / 'index.html'
        f.parent.mkdir(parents=True, exist_ok=True)
        write_html(f, decorate(path, html), encoding='utf-8')
    print('Built ' + str(len(pages)) + ' pages; 8 content pages inherit AdSense once; trust/404 excluded.')


if __name__ == '__main__':
    build()
