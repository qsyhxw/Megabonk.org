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
UPDATED = '2026-12-25'
PATHS = {
    'en': P + 'codes/',
    'zh-Hant': P + 'zh-hant/codes/',
    'ja': P + 'ja/codes/',
    'ko': P + 'ko/codes/',
}
LANG_GROUPS = [
    PATHS,
    {'en': P + 'beginners-guide/', 'zh-Hant': P + 'zh-hant/beginners-guide/', 'ja': P + 'ja/beginners-guide/'},
    {'zh-Hant': P + 'zh-hant/weapons-equipment/', 'ja': P + 'ja/weapons-equipment/'},
    {'zh-Hant': P + 'zh-hant/pilots-fighters/', 'ja': P + 'ja/pilots-fighters/'},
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


LIMITED_ACTIVE_CODES = [
    (
        'WS1222',
        'Winter Solstice',
        'Ace Key ×1, Elite Key ×2, Random Gear Blueprint ×50, Random Parts Blueprint ×100',
        '王牌密鑰×1、精英密鑰×2、隨機裝備藍圖×50、隨機部件圖紙×100',
        'エースキー×1、エリートキー×2、ランダム装備設計図×50、ランダムパーツ設計図×100',
        '에이스 열쇠×1, 엘리트 열쇠×2, 랜덤 장비 설계도×50, 랜덤 파츠 설계도×100',
        '2026-12-27 23:59 (posted local time)',
    ),
    (
        'XMASGIFT',
        'Christmas',
        'Holiday gift pack (listed Dec 18, 2026)',
        '聖誕限定禮包（12/18 發布）',
        'クリスマス限定ギフト（12/18掲載）',
        '크리스마스 한정 선물(12/18 공개)',
        '2026-12-25 23:59 (UTC+8)',
    ),
]

ACTIVE_CODES = [
    ('ACETW66', 'TW', 'Elite Key ×2 (or Chip Key ×2 in some TW lists), Stamina ×10, Random Gear Blueprint ×100', '精英密鑰×2（部分台服清單標為晶片密鑰×2）、體力×10、隨機裝備藍圖×100', 'エリートキー×2（一部TW記事ではチップキー×2）、スタミナ×10、ランダム装備設計図×100', '엘리트 열쇠×2(일부 목록 칩 열쇠×2), 스태미나×10, 랜덤 장비 설계도×100'),
    ('ACETW88', 'TW', 'Chip Key ×2, Stamina ×10, Gold ×5,000', '晶片密鑰×2、體力×10、金幣×5,000', 'チップキー×2、スタミナ×10、ゴールド×5,000', '칩 열쇠×2, 스태미나×10, 골드×5,000'),
    ('ACETW99', 'TW', 'Gems ×100, Random Research Blueprint ×50, Random Gear Blueprint ×100', '寶石×100、隨機科研圖紙×50、隨機裝備藍圖×100', 'ダイヤ×100、ランダム研究設計図×50、ランダム装備設計図×100', '보석×100, 랜덤 연구 설계도×50, 랜덤 장비 설계도×100'),
    ('ACEJP000', 'JP', 'Elite Key ×2, Random Gear Blueprint ×100, Gold ×10,000', '精英密鑰×2、隨機裝備藍圖×100、金幣×10,000', 'エリートキー×2、ランダム装備設計図×100、ゴールド×10,000', '엘리트 열쇠×2, 랜덤 장비 설계도×100, 골드×10,000'),
    ('ACEJP888', 'JP', 'Gems ×100, Random Research Blueprint ×50, Stamina ×10, Gold ×10,000', '寶石×100、隨機科研圖紙×50、體力×10、金幣×10,000', 'ダイヤ×100、ランダム研究設計図×50、スタミナ×10、ゴールド×10,000', '보석×100, 랜덤 연구 설계도×50, 스태미나×10, 골드×10,000'),
    ('KRGIFT00', 'KR', 'Elite Key ×2, Random Gear Blueprint ×100, Gold ×10,000', '精英密鑰×2、隨機裝備藍圖×100、金幣×10,000', 'エリートキー×2、ランダム装備設計図×100、ゴールド×10,000', '엘리트 열쇠×2, 랜덤 장비 설계도×100, 골드×10,000'),
    ('KRGIFT55', 'KR', 'Gems ×100, Random Research Blueprint ×50, Stamina ×10', '寶石×100、隨機科研圖紙×50、體力×10', 'ダイヤ×100、ランダム研究設計図×50、スタミナ×10', '보석×100, 랜덤 연구 설계도×50, 스태미나×10'),
    ('KRGIFT66', 'KR', 'Chip Key ×2, Random Research Blueprint ×50, Gold ×5,000', '晶片密鑰×2、隨機科研圖紙×50、金幣×5,000', 'チップキー×2、ランダム研究設計図×50、ゴールド×5,000', '칩 열쇠×2, 랜덤 연구 설계도×50, 골드×5,000'),
    ('KRGIFT88', 'KR', 'Gems ×100, Random Gear Blueprint ×100, Stamina ×10', '寶石×100、隨機裝備藍圖×100、體力×10', 'ダイヤ×100、ランダム装備設計図×100、スタミナ×10', '보석×100, 랜덤 장비 설계도×100, 스태미나×10'),
    ('ACEWIN26', 'Global', 'Gems ×100, Quantum Key ×1, Stamina ×10, Gold ×10,000', '寶石×100、量子密鑰×1、體力×10、金幣×10,000', 'ダイヤ×100、量子キー×1、スタミナ×10、ゴールド×10,000', '보석×100, 양자 열쇠×1, 스태미나×10, 골드×10,000'),
    ('GOODACE', 'Global', 'Gems ×100, Random Gear Blueprint ×100, Stamina ×10', '寶石×100、隨機裝備藍圖×100、體力×10', 'ダイヤ×100、ランダム装備設計図×100、スタミナ×10', '보석×100, 랜덤 장비 설계도×100, 스태미나×10'),
    ('ACE666', 'Global', 'Gems ×300, Gold ×3,000–5,000', '寶石×300、金幣×3,000–5,000', 'ダイヤ×300、ゴールド×3,000〜5,000', '보석×300, 골드×3,000–5,000'),
]

EXPIRED_CODES = [
    ('JINGLE', '2026-12-18 23:59 (UTC+8)'),
    ('SNOWY', '2026-12-04 event window ended'),
    ('THANKS', '2026-11-27 event window ended'),
    ('TURK15', '2026-11-20 event window ended'),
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
        answer = 'Fourteen Survivor: Ace gift codes are listed as of Dec 25, 2026: two limited holiday codes — WS1222 (Ace Key ×1, Elite Key ×2, blueprints; posted deadline Dec 27, 2026 23:59) and XMASGIFT (expires Dec 25, 2026 23:59 UTC+8) — plus twelve undated regional/general codes (ACETW66, ACEJP000, KRGIFT00, ACEWIN26, GOODACE, ACE666 and more; cross-region availability depends on your server). Open the top-left menu, tap Settings → Gift Code, paste the uppercase code, and claim rewards in your mailbox.'
        lim_rows = [[f'<code>{c}</code>', tag, en_r, f'Expires {dl}'] for c, tag, en_r, _, _, _, dl in LIMITED_ACTIVE_CODES]
        rows = [[f'<code>{c}</code>', tag, en_r, 'No listed expiry'] for c, tag, en_r, _, _, _ in ACTIVE_CODES]
        active_html = '<p>Enter codes in uppercase with no trailing spaces. Redeem <code>WS1222</code> and <code>XMASGIFT</code> first before their December UTC+8 deadlines expire. TW, JP and KR prefixes mark regional campaign tags; depending on your server, cross-region codes may still work or return an invalid message. If a code includes Stamina, leave the mail unclaimed until you need energy.</p>'
        active_html += table(['Code', 'Tag', 'Listed rewards', 'Status / deadline'], lim_rows + rows)
        discord_html = '<p>Beyond universal text codes, Gorilla Studio posts weekly Friday reward drops and single-use personal codes in the official Discord server (linked from the official website below). The <strong>Takeoff Pack</strong> gives <strong>Classic Keys ×5</strong> and <strong>Random Equipment Blueprints ×100</strong> via the server’s <code>#giftcode</code> channel.</p>'
        steps = [
            'Open Survivor: Ace and finish the opening tutorial so the main lobby unlocks.',
            'Tap the top-left menu icon (three lines or profile icon).',
            'Select <strong>Settings</strong>, then tap <strong>Gift Code</strong>.',
            'Paste the exact uppercase code with no extra spaces and confirm.',
            'Open your <strong>in-game mailbox</strong> to collect the items.',
        ]
        redeem_html = '<ol>' + ''.join(f'<li>{s}</li>' for s in steps) + '</ol><p>Elite Keys unlock use at the Elite Gear Box after clearing Stage 2.</p>'
        exp_rows = [[f'<code>{c}</code>', d] for c, d in EXPIRED_CODES]
        exp_html = '<p>These limited-time codes (including December <code>JINGLE</code> and <code>SNOWY</code> plus November drops) have passed their posted UTC+8 or event deadlines as of Dec 25, 2026 and are kept here so you do not waste time retyping them:</p>' + table(['Expired code', 'Posted deadline'], exp_rows)
        diff_html = '<p>Some published lists disagree on whether <code>ACETW66</code> drops Elite Keys ×2 or Chip Keys ×2, and whether <code>ACE666</code> grants 3,000 or 5,000 Gold. Check your mailbox item icon after redeeming—Chip Keys and Elite Keys open different chests.</p><ul><li><strong>Already claimed:</strong> Each code works once per account; check your mailbox history.</li><li><strong>Invalid code:</strong> Verify uppercase spelling, remove trailing spaces, and check whether the code is in the expired table above.</li><li><strong>Missing menu or reward:</strong> Confirm your app version (v1.7.0) and contact support via the Google Play listing.</li></ul>'
        which_html = f'<p>Survivor: Ace (<code>com.survivor.ace</code>, Gorilla Studio) is a separate aerial shooter from Survivor.io (<code>com.dxx.firenow</code>). Survivor.io seasonal winter codes (such as <code>majorsnow26</code> or <code>minorsnow26</code>), web redemption pages and player-ID codes do not work here.</p><p>{ext("https://www.survivor-ace.com/", "Survivor: Ace official website")} · {ext("https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace", "Google Play · App support")}</p>'
        parts = [
            ('codes', 'Listed Survivor: Ace gift codes (14 listed)', active_html),
            ('discord', 'Official Discord Friday drops & Takeoff Pack', discord_html),
            ('redeem', 'How to redeem gift codes', redeem_html),
            ('expiry', 'Expired codes (Dec–Sep 2026)', exp_html),
            ('help', 'Reward notes & troubleshooting', diff_html),
            ('which-game', 'Not Survivor.io — check the game first', which_html),
        ]
        lang_links = f'<p><a href="{PATHS["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a> · <a href="{PATHS["ja"]}" lang="ja">日本語ギフトコード →</a> · <a href="{PATHS["ko"]}" lang="ko">한국어 쿠폰 →</a></p>'
        toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        body = (
            f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Gift Codes</nav>'
            f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Codes</span><h1>{h1}</h1>'
            f'<p class="answer">{answer}</p>'
            f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>{lang_links}</header>'
            f'<div class="article-layout"><article class="prose">'
            + ''.join(section(*part) for part in parts)
            + f'<section class="related"><h2>Next guides</h2><a href="{P}tier-list/">Tier List: Weapons, Fighters &amp; Drones →</a><a href="{P}beginners-guide/">Beginner’s Guide (EN) →</a><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁中武器與裝備推薦 →</a><a href="{P}ja/drones/" lang="ja">日本語：ドローン最強 →</a></section></article>{toc}</div>'
        )
        return PATHS['en'], shell(PATHS['en'], title, desc, body, 'en', True, fmt='codes')

    zh = lang == 'zh-Hant'
    h1 = '噠噠戰機禮包碼與輸入方法' if zh else 'ダダエースのコードと入力方法'
    title = '噠噠戰機禮包碼與輸入方法｜來源核對' if zh else 'ダダエースのギフトコード・入力方法と期限'
    desc = '整理噠噠戰機已報道禮包碼、輸入位置及來源期限，標出獎勵衝突與未實兌限制，避免混用噠噠特攻代碼。' if zh else 'ダダエースの掲載コード、入力手順、期限を整理。報酬の食い違いと未検証の範囲を示し、ダダサバイバーとの取り違えを防ぎます。'
    if zh:
        answer = '截至 2026-12-25，《噠噠戰機》（達達戰機）收錄禮包碼共有 14 組：包含 12/22 官方冬至限定碼 WS1222（王牌密鑰×1、精英密鑰×2、藍圖與部件圖紙，12/27 23:59 止）、聖誕限定碼 XMASGIFT（12/25 23:59 UTC+8 止），以及 ACETW66、ACETW88、ACETW99、ACEJP000、ACEWIN26、GOODACE、ACE666 等 12 組未標期限碼（實際是否跨服通用以帳號所屬伺服器為準）。於主畫面左上選單 → 設定 → 禮包碼輸入大寫代碼即可至信箱領取。'
        lim_rows = [[f'<code>{c}</code>', tag, zh_r, f'至 {dl}'] for c, tag, _, zh_r, _, _, dl in LIMITED_ACTIVE_CODES]
        rows = [[f'<code>{c}</code>', tag, zh_r, '未標期限'] for c, tag, _, zh_r, _, _ in ACTIVE_CODES]
        body_codes = '<p>請優先兌換有截止時間的 <code>WS1222</code>（12/27 止）與 <code>XMASGIFT</code>（12/25 止）。建議直接複製大寫序號並確認前後沒有空白。TW／JP／KR 為活動標記，實際是否跨服通用以帳號所屬伺服器為準。含體力的獎勵兌換後可先留在信箱，需要推圖時再領取。</p>'
        body_codes += table(['禮包碼／序號', '區域標記', '對應獎勵參考', '狀態／期限'], lim_rows + rows)
        discord_body = '<p>官方帳號已確認<strong>每週五</strong>會在官方 Discord 伺服器發放額外福利，且 <code>#giftcode</code> 頻道提供一次性個人專屬序號（如啟航禮包 Takeoff Pack：經典密鑰×5、隨機裝備藍圖×100），可透過下方官網連結進入官方社群。</p>'
        exp_rows = [[f'<code>{c}</code>', d, '已過期'] for c, d in EXPIRED_CODES]
        expired = '<p>以下限時序號（含 12 月中旬 JINGLE／SNOWY 與 11 月碼）皆已超過公告截止時間（2026-12-25 複核），整理在此避免重複嘗試：</p>' + table(['已過期代碼', '公告截止時間', '狀態'], exp_rows)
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
        helptext = '<ul><li><strong>提示已領取：</strong>同一組序號每帳號限用一次，請先查信箱紀錄。</li><li><strong>提示無效：</strong>先確認大寫拼寫與空白，並比對上方已過期清單或伺服器限制。</li><li><strong>找不到入口或未收到獎勵：</strong>截圖留存版本號（v1.7.0），透過 Google Play 開發者支援聯繫客服。</li></ul>'
        identity = f'<p>本頁對象為 Gorilla Studio 推出的空戰射擊手遊 <strong>《噠噠戰機》（Survivor: Ace，套件 <code>com.survivor.ace</code>）</strong>，與《噠噠特攻》（Survivor.io）不同，請勿混用《噠噠特攻》冬季序號（例如 <code>majorsnow26</code>、<code>minorsnow26</code>）或網頁兌換入口。</p><p>{ext("https://www.survivor-ace.com/", "噠噠戰機官方網站")} · {ext("https://forum.gamer.com.tw/B.php?bsn=86353", "巴哈姆特噠噠戰機板")}</p>'
        parts = [
            ('codes', '最新未過期禮包碼一覽（14 組）', body_codes),
            ('discord', '官方 Discord 每週五福利與專屬禮包', discord_body),
            ('redeem', '禮包碼在哪裡輸入？', redeem),
            ('expiry', '已過期禮包碼紀錄（12 月–9 月）', expired),
            ('differences', '獎勵說法不同時怎麼判斷？', conflict),
            ('help', '輸入失敗或沒收到？', helptext),
            ('which-game', '先確認不是噠噠特攻與官方入口', identity),
        ]
        lang_links = f'<p><a href="{PATHS["en"]}" lang="en">English codes →</a> · <a href="{PATHS["ja"]}" lang="ja">日本語のコード一覧 →</a> · <a href="{PATHS["ko"]}" lang="ko">한국어 쿠폰 →</a></p>'
        toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        faqs = [
            ('噠噠戰機最新限時禮包碼有哪些？', '截至 2026-12-25，收錄的限時碼包含冬至碼 WS1222（王牌密鑰×1、精英密鑰×2、藍圖與部件圖紙，公告至 12/27 23:59 止）與聖誕碼 XMASGIFT（至 12/25 23:59 UTC+8 止），另含 12 組未標期限的區域與通用序號。'),
            ('噠噠戰機禮包碼在哪裡輸入？', '完成新手教學進入大廳後，點擊左上角三橫線選單或頭像 → 設定 → 禮包碼，輸入全大寫代碼確認後即可於信箱領取獎勵。'),
            ('為什麼禮包碼輸入顯示無效？', '請先檢查大寫與前後空白，確認該序號不在已過期清單（如 JINGLE、SNOWY、FLY185、ACEWIN），且未混用《噠噠特攻》（Survivor.io）的序號。'),
        ]
        faq_html = '<section id="faq"><h2>常見問題（禮包碼）</h2>' + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs) + '</section>'
        related = faq_html + f'<section class="related"><h2>站內相關攻略</h2><a href="{P}zh-hant/weapons-equipment/">噠噠戰機武器、裝備與商店兌換 →</a><a href="{P}zh-hant/pilots-fighters/">戰機推薦、駕駛員與全 7 僚機 →</a><a href="{P}zh-hant/beginners-guide/">繁中新手攻略 →</a><a href="{P}codes/" lang="en">English Gift Codes →</a></section>'
        crumb = '禮包碼'
    else:
        answer = '2026年12月25日時点で掲載しているダダエース（サバイバーエース）のギフトコードは全14種です。期間限定の冬至コード WS1222（エースキー×1・エリートキー×2・設計図／告知期限12月27日 23:59）およびクリスマスコード XMASGIFT（12月25日 23:59 UTC+8まで）に加え、ACETW66・ACEJP000・KRGIFT00・ACEWIN26・GOODACE・ACE666 など期限記載なし12種をまとめています（地域目印コードはサーバー条件により適用可否が異なります）。左上三本線 → 設定 → ギフトコードから大文字で入力し、メールで受け取ります。'
        lim_rows = [[f'<code>{c}</code>', tag, ja_r, f'{dl} まで'] for c, tag, _, _, ja_r, _, dl in LIMITED_ACTIVE_CODES]
        rows = [[f'<code>{c}</code>', tag, ja_r, '期限記載なし'] for c, tag, _, _, ja_r, _ in ACTIVE_CODES]
        body_codes = '<p>期限が迫っている <code>WS1222</code>（12/27まで）と <code>XMASGIFT</code>（12/25まで）から先に交換してください。大文字・小文字を区別するため、そのままコピーして前後の空白を除いて入力します。TW・JP・KR は配布地域の目印で、サーバー条件により使えない場合があります。スタミナ付きコードは交換後にメールへ残しておくと消費タイミングを調整できます。</p>'
        body_codes += table(['ギフトコード', '地域目印', '報酬内容', '状態／期限'], lim_rows + rows)
        discord_body = '<p>共通コード以外に、公式 Discord では<strong>毎週金曜</strong>の特典告知や <code>#giftcode</code> チャンネルの個人用1回限定コード（Takeoff Pack：クラシックキー×5、ランダム装備設計図×100 など）が配布されています。</p>'
        exp_rows = [[f'<code>{c}</code>', d, '期限切れ'] for c, d in EXPIRED_CODES]
        expired = '<p>以下の期間限定コード（12月中旬の JINGLE・SNOWY および 11月分を含む）は2026年12月25日時点で期限を過ぎています：</p>' + table(['期限切れコード', '掲載期限', '状態'], exp_rows)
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
            ('codes', '現在使える可能性のあるギフトコード一覧（14種）', body_codes),
            ('discord', '公式 Discord 金曜配布・限定パック', discord_body),
            ('redeem', 'ギフトコードの入力方法', redeem),
            ('expiry', '期限切れコード一覧（12月〜9月）', expired),
            ('differences', '報酬表記の違いと注意点', conflict),
            ('help', '入力できない・届かないときの対処', helptext),
            ('which-game', 'ダダサバイバーとの違いと公式リンク', identity),
        ]
        lang_links = f'<p><a href="{PATHS["en"]}" lang="en">English codes →</a> · <a href="{PATHS["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a> · <a href="{PATHS["ko"]}" lang="ko">한국어 쿠폰 →</a></p>'
        toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        related = f'<section class="related"><h2>関連ガイド</h2><a href="{P}ja/drones/">ドローン解放条件・最強ランキング →</a><a href="{P}ja/pilots-fighters/">最強パイロット・ファイター一覧 →</a><a href="{P}ja/weapons-equipment/">ダダエース最強武器・最強装備 →</a><a href="{P}ja/guild-account-guide/">ギルド・引き継ぎ・リセマラ →</a></section>'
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
    pages = [codes(l) for l in ('en', 'zh-Hant', 'ja')]
    from survivor_ace_hub import make_pages as make_hub_pages
    pages += make_hub_pages(shell)
    from survivor_ace_zh import make_pages as make_zh_pages
    pages += make_zh_pages(shell)
    from survivor_ace_expansion import make_expansion_pages
    pages += make_expansion_pages(shell, LIMITED_ACTIVE_CODES, ACTIVE_CODES, EXPIRED_CODES, PATHS)

    def crumb(label):
        return f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> <span aria-hidden="true">›</span> <span aria-current="page">{label}</span></nav>'

    gp = ext('https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace', 'Google Play · Survivor: Ace App support')
    about = (
        '<section><h2>Who these guides are for</h2><p>These are independent, unofficial guides to Survivor: Ace, the mobile aerial roguelike listed under Gorilla Studio on Google Play and the App Store. We are not Gorilla Studio, its publisher or its game support, and we cannot access or restore accounts.</p></section>'
        '<section><h2>Where the information comes from</h2><p>The game’s identity, platforms and price model come from its official website, official support portal and store listings. Weapon evolutions, fighter/pilot skills, drone inheritance rates, equipment tiers, unlock milestones and gift code deadlines are cross-checked across English, Japanese, Traditional Chinese and Korean guides and official announcements. When lists disagree on a reward or edition detail, the page notes the difference directly.</p></section>'
        '<section><h2>What was checked, and when</h2><p>Store listings (v1.7.0 on Google Play Dec 13, 2026 and App Store Dec 21, 2026), December holiday gift codes (WS1222 / XMASGIFT), Cozy Winter Wish event rules, fighter/pilot/drone tables and unlock milestones were last reviewed on December 25, 2026.</p></section>'
        f'<section><h2>What this section covers</h2><ul>'
        f'<li><a href="{P}">Survivor: Ace hub</a>: overview, first-run loop and quick links.</li>'
        f'<li><a href="{P}codes/">English gift codes</a>, <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a>, <a href="{P}ja/codes/" lang="ja">日本語・コード</a> and <a href="{P}ko/codes/" lang="ko">한국어 쿠폰</a>: active and expired codes with redemption steps.</li>'
        f'<li><a href="{P}tier-list/">English Tier List</a> and <a href="{P}beginners-guide/">English Beginner’s Guide</a>: 11 base weapons, 10 fighters, 7 drones, 5 chip sets and unlock roadmap.</li>'
        f'<li><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁中武器、裝備與商店</a>, <a href="{P}zh-hant/pilots-fighters/" lang="zh-Hant">繁中戰機、駕駛員與僚機</a> and <a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁中新手攻略</a>.</li>'
        f'<li><a href="{P}ja/drones/" lang="ja">日本語・ドローン攻略</a>, <a href="{P}ja/pilots-fighters/" lang="ja">日本語・最強パイロット＆ファイター</a>, <a href="{P}ja/weapons-equipment/" lang="ja">日本語・最強武器・装備</a>, <a href="{P}ja/guild-account-guide/" lang="ja">日本語・ギルド＆引き継ぎ</a> and <a href="{P}ja/beginners-guide/" lang="ja">日本語・序盤攻略</a>.</li>'
        f'</ul></section>'
        f'<section><h2>Corrections</h2><p>Found an expired code, a weapon detail that changed in a new patch or a translation mistake? Tell us on the <a href="{P}contact/">contact page</a> and include the page URL and your region.</p></section>'
    )
    contact = (
        '<section><h2>What to report</h2><p>Email <a href="mailto:contact@megabonk.org?subject=%5BMegabonk.org%5D%20Website%20feedback">contact@megabonk.org</a> about expired or mistyped codes, weapon or equipment notes that need updating, wrong translations or broken links in these Survivor: Ace guides. Include the page URL, your region and the date. Do not send passwords or account credentials.</p></section>'
        f'<section><h2>What we cannot help with</h2><p>Redemption failures, purchases, missing rewards and account recovery are handled by the game’s support, not by us: {gp}. We cannot credit rewards or recover accounts.</p></section>'
        f'<section><h2>Where to look first</h2><p><a href="{P}codes/">English Gift Codes</a> · <a href="{P}tier-list/">Tier List</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> · <a href="{P}ja/codes/" lang="ja">日本語・コード</a> · <a href="{P}ko/codes/" lang="ko">한국어 쿠폰</a> · <a href="{P}#guides">All Survivor: Ace guides</a></p></section>'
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
    print('Built ' + str(len(pages)) + ' pages; 15 content pages inherit NitroPay once; trust/404 excluded.')


if __name__ == '__main__':
    build()
