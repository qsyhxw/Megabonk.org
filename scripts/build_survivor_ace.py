"""Reproducible Survivor Ace hub, interactive tools and task pages; never hosts game code."""
from html import escape
from pathlib import Path

from build_pokebonk import ext, section, table
from guide_images import decorate
from site_analytics import write_html
import register_page as RP
from survivor_ace_tools import (
    DATA,
    IMG,
    UPDATED,
    PATCH,
    action_strip,
    asset_hash,
    copy_code_table,
    fig,
    make_tool_pages,
)

ROOT = Path(__file__).resolve().parents[1]
P = '/survivor-ace/'
BASE = 'https://megabonk.org'
ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'

PATHS = {
    'en': P + 'codes/',
    'zh-Hant': P + 'zh-hant/codes/',
    'ja': P + 'ja/codes/',
    'ko': P + 'ko/codes/',
}
LANG_GROUPS = [
    PATHS,
    {'en': P + 'beginners-guide/', 'zh-Hant': P + 'zh-hant/beginners-guide/', 'ja': P + 'ja/beginners-guide/'},
    {'en': P + 'weapons-equipment/', 'zh-Hant': P + 'zh-hant/weapons-equipment/', 'ja': P + 'ja/weapons-equipment/'},
    {'en': P + 'pilots-fighters/', 'zh-Hant': P + 'zh-hant/pilots-fighters/', 'ja': P + 'ja/pilots-fighters/'},
    {'en': P + 'drones/', 'ja': P + 'ja/drones/'},
]

MANIFEST = RP.load(ROOT, 'survivor-ace')  # data/survivor-ace-pages.json: nav, footer, hub cards (02 §2.6)
THEME_V = asset_hash('assets/survivor-ace/theme.css')
HUB_V = asset_hash('assets/survivor-ace/hub.css')
TOOLS_V = asset_hash('assets/survivor-ace/tools.js')

ACTIVE_CODES = DATA['codes']['active']
EXPIRED_CODES = DATA['codes']['expired']


def kind_of(path):
    if path == P:
        return 'hub'
    if path in (P + 'about/', P + 'contact/', P + '404'):
        return 'trust'
    return 'guide'


def shell(path, title, desc, body, lang='en', content=False, image='', error=False, fmt='', tools=False):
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
    hubcss = f'<link rel="stylesheet" href="/assets/survivor-ace/hub.css?v={HUB_V}">' if kind == 'hub' else ''
    tooljs = f'<script defer src="/assets/survivor-ace/tools.js?v={TOOLS_V}"></script>' if tools else ''
    main = f'<main id="main">{body}</main>' if kind == 'hub' else f'<main class="wrap" id="main">{body}</main>'
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc, quote=True)}"><link rel="canonical" href="{BASE + path}">{alts}
{ADS if content else ''}{'<meta name="robots" content="noindex,follow">' if error else ''}<link rel="icon" href="/favicon.ico">
<meta property="og:type" content="article"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}"><meta property="og:url" content="{BASE + path}">
{f'<meta property="og:image" content="{BASE + image}">' if image else ''}<link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/survivor-ace/theme.css?v={THEME_V}">{hubcss}{tooljs}</head><body{fmtattr} data-v320="1" class="sa-theme sa-{kind} guide-layout"><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="{P}"><img src="/assets/survivor-ace/logo.svg" width="44" height="44" alt=""><span>Survivor: Ace<small>Guides &amp; codes</small></span></a><nav class="desktop-nav" aria-label="Main navigation">{nav}</nav><details class="mobile-nav"><summary>Menu ☰</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details></div></header>
{main}{RP.footer_html(MANIFEST)}</body></html>'''


def codes(lang):
    n_act = len(ACTIVE_CODES)
    n_exp = len(EXPIRED_CODES)
    if lang == 'en':
        h1 = 'Survivor: Ace Gift Codes & How to Redeem'
        title = 'Survivor: Ace Codes (Jan 2027) — Gift Codes & How to Redeem'
        desc = 'Active and expired Survivor: Ace gift codes checked Jan 2, 2027, plus the official Discord Takeoff Pack and step-by-step redemption instructions.'
        answer = (
            f'{n_act} Survivor: Ace gift codes are listed as of Jan 2, 2027: 1 community-reported New Year code (ACE2027, reported valid until Jan 8, 2027 23:59 UTC+8; not live-redeemed in client) plus 12 undated regional/general codes '
            '(ACETW66, ACETW88, ACETW99, ACEJP000, ACEJP888, KRGIFT00–88, ACEWIN26, GOODACE and ACE666; cross-region acceptance depends on your server). '
            'December holiday codes WS1222 (Dec 27, timezone unspecified), XMASGIFT and alternate spelling XMASGFT (Dec 25) have expired and moved to the archive below. '
            'Open the top-left menu, tap Settings → Gift Code, paste the uppercase code, and claim rewards in your mailbox.'
        )
        rows = [(c['code'], [f'<code>{c["code"]}</code>', c['tag'], c['en'], c['added']]) for c in ACTIVE_CODES]
        active_html = (
            f'<p><strong>{n_act} active codes · updated {UPDATED} · Patch {PATCH}.</strong> '
            'Use the Copy button next to each code to avoid trailing spaces. TW, JP and KR tags mark regional campaign series; depending on your server, cross-region codes may work or return an invalid message. Leave Stamina rewards inside your mailbox until you need extra runs.</p>'
            + copy_code_table(['Code', 'Tag', 'Listed rewards', 'Added'], rows, 'Copy', 'Copied', 'Copy manually')
        )
        discord_html = '<p>Beyond universal text codes, Gorilla Studio posts weekly Friday reward drops and single-use personal codes in the official Discord server (linked from the official website below). The <strong>Takeoff Pack</strong> gives <strong>Classic Keys ×5</strong> and <strong>Random Equipment Blueprints ×100</strong> via the server’s <code>#giftcode</code> channel.</p>'
        steps = [
            'Open Survivor: Ace and finish the opening tutorial so the main lobby unlocks.',
            'Tap the top-left menu icon (three lines or profile icon).',
            'Select <strong>Settings</strong>, then tap the blue <strong>Gift Code</strong> button in the lower right.',
            'Paste the exact uppercase code with no extra spaces and tap <strong>Confirm</strong>.',
            'Open your <strong>in-game mailbox</strong> to collect the items.',
        ]
        redeem_html = (
            '<ol>' + ''.join(f'<li>{s}</li>' for s in steps) + '</ol>'
            + '<p>Elite Keys unlock use at the Elite Gear Box after clearing Stage 2.</p>'
            + fig('sa-redeem-settings.webp', 'In-game Settings menu (User ID and server redacted) showing Gorilla ID, Gift Code button and an expired-code dialog (SKY777 notice)', eager=True)
        )
        exp_rows = [[f'<code>{c["code"]}</code>', c['deadline']] for c in EXPIRED_CODES]
        exp_html = (
            f'<p>These {n_exp} limited-time codes (including late-December <code>WS1222</code>, <code>XMASGIFT</code> and alternate spelling <code>XMASGFT</code>) have passed their posted deadlines as of Jan 2, 2027 and are archived here so you do not waste time retyping them:</p>'
            + table(['Expired code', 'Posted deadline'], exp_rows)
        )
        diff_html = '<p>Some published lists disagree on whether <code>ACETW66</code> drops Elite Keys ×2 or Chip Keys ×2, and whether <code>ACE666</code> grants 3,000 or 5,000 Gold. Check your mailbox item icon after redeeming—Chip Keys and Elite Keys open different chests.</p><ul><li><strong>Already claimed:</strong> Each code works once per account; check your mailbox history.</li><li><strong>Invalid code:</strong> Verify uppercase spelling, remove trailing spaces, and check whether the code is in the expired table above.</li><li><strong>Missing menu or reward:</strong> Confirm your app version (v1.7.0) and contact support via the Google Play listing.</li></ul>'
        which_html = f'<p>Survivor: Ace (<code>com.survivor.ace</code>, Gorilla Studio) is a separate aerial shooter from Survivor.io (<code>com.dxx.firenow</code>). Survivor.io seasonal winter codes (such as <code>majorsnow26</code> or <code>minorsnow26</code>), web redemption pages and player-ID codes do not work here.</p><p>{ext("https://www.survivor-ace.com/", "Survivor: Ace official website")} · {ext("https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace", "Google Play · App support")}</p>'
        parts = [
            ('codes', f'Active Survivor: Ace gift codes ({n_act} listed)', active_html),
            ('discord', 'Official Discord Friday drops & Takeoff Pack', discord_html),
            ('redeem', 'How to redeem gift codes (with Settings UI)', redeem_html),
            ('expiry', f'Expired codes ({n_exp} archived)', exp_html),
            ('help', 'Reward notes & troubleshooting', diff_html),
            ('which-game', 'Not Survivor.io — check the game first', which_html),
        ]
        strip = action_strip([
            (f'{P}build-planner/?preset=f2p-starter', 'F2P Starter Build Planner', 'Plan where to spend code keys', True),
            (f'{P}weapons-equipment/?set=ace-flight#equipment', 'Ace Flight Gear Perks', 'Check Elite/Ace Box targets', False),
            (f'{P}tier-list/', 'Tier List (v1.7.0)', 'Best weapons, fighters & drones', False),
            (f'{P}beginners-guide/', 'Beginner’s Guide', 'Ch. 1–24 unlocks & F2P tips', False),
            (f'{P}drones/', 'All 7 Drones (150% Cap)', 'Ch. 24 unlock & free resets', False),
        ])
        lang_links = f'<p><a href="{PATHS["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a> · <a href="{PATHS["ja"]}" lang="ja">日本語ギフトコード →</a> · <a href="{PATHS["ko"]}" lang="ko">한국어 쿠폰 →</a></p>'
        toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        body = (
            f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Gift Codes</nav>'
            f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Codes</span><h1>{h1}</h1>'
            f'<p class="answer">{answer}</p>'
            f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>{lang_links}{strip}</header>'
            f'<div class="article-layout"><article class="prose">'
            + ''.join(section(*part) for part in parts)
            + f'<section class="related"><h2>Next guides</h2><a href="{P}build-planner/">Interactive Build Planner →</a><a href="{P}weapons-equipment/">All 11 Weapons &amp; 5 Chip Sets →</a><a href="{P}tier-list/">Tier List: Weapons, Fighters &amp; Drones →</a><a href="{P}beginners-guide/">Beginner’s Guide (EN) →</a></section></article>{toc}</div>'
        )
        return PATHS['en'], shell(PATHS['en'], title, desc, body, 'en', True, image=IMG + 'ace-7-1200.webp', fmt='codes', tools=True)

    zh = lang == 'zh-Hant'
    h1 = '噠噠戰機禮包碼與輸入方法' if zh else 'ダダエースのコードと入力方法'
    title = '噠噠戰機禮包碼與輸入方法｜來源核對' if zh else 'ダダエースのギフトコード・入力方法と期限'
    desc = '整理噠噠戰機已報道禮包碼、輸入位置及來源期限，標出獎勵衝突與未實兌限制，避免混用噠噠特攻代碼。' if zh else 'ダダエースの掲載コード、入力手順、期限を整理。報酬の食い違いと未検証の範囲を示し、ダダサバイバーとの取り違えを防ぎます。'
    if zh:
        answer = (
            f'截至 2027-01-02，《噠噠戰機》（達達戰機）收錄禮包碼共有 {n_act} 組：包含 1 組社群回報的新年限時碼 ACE2027（報導期限至 2027-01-08 23:59 UTC+8，未實兌）與 12 組未標期限的區域／通用序號'
            '（ACETW66、ACETW88、ACETW99、ACEJP000、ACEJP888、KRGIFT00～88、ACEWIN26、GOODACE、ACE666，實際是否跨服通用以帳號所屬伺服器為準）。'
            '12 月冬至限定碼 WS1222（12/27 止，原帖未註明時區）與聖誕碼 XMASGIFT／XMASGFT（12/25 止）已截止並移至下方過期紀錄。於主畫面左上選單 → 設定 → 禮包碼貼上大寫代碼即可至信箱領取。'
        )
        rows = [(c['code'], [f'<code>{c["code"]}</code>', c['tag'], c['zh'], c['added']]) for c in ACTIVE_CODES]
        body_codes = (
            f'<p><strong>目前收錄 {n_act} 組禮包碼（含 1 組新年限時與 12 組未標期限碼）· 核對日期 {UPDATED} · {PATCH}。</strong>點擊右側「複製」按鈕可直接複製全大寫代碼並避免多餘空白。TW／JP／KR 為活動標記，實際是否跨服通用以帳號所屬伺服器為準。含體力的獎勵兌換後可先留在信箱，需要推圖時再領取。</p>'
            + copy_code_table(['禮包碼／序號', '區域標記', '對應獎勵參考', '收錄日期'], rows, '複製', '已複製', '請手動複製')
        )
        discord_body = '<p>官方帳號已確認<strong>每週五</strong>會在官方 Discord 伺服器發放額外福利，且 <code>#giftcode</code> 頻道提供一次性個人專屬序號（如啟航禮包 Takeoff Pack：經典密鑰×5、隨機裝備藍圖×100），可透過下方官網連結進入官方社群。</p>'
        exp_rows = [[f'<code>{c["code"]}</code>', c['deadline'], '已過期'] for c in EXPIRED_CODES]
        expired = f'<p>以下 {n_exp} 組限時序號（含 12 月底截止的 <code>WS1222</code>、<code>XMASGIFT</code>、<code>XMASGFT</code>、<code>JINGLE</code>、<code>SNOWY</code> 與 11 月碼）皆已超過公告截止時間（2027-01-02 複核），整理在此避免重複嘗試：</p>' + table(['已過期代碼', '公告截止時間', '狀態'], exp_rows)
        steps = [
            '完成新手教學進入遊戲大廳，點選左上方三橫線選單（或頭像）。',
            '開啟「設定」，點選右下方「禮包碼」（Gift Code）按鈕。',
            '貼上完整大寫代碼、去掉前後空白並按確認（Confirm）。',
            '回到遊戲內「信箱」領取獎勵（精英密鑰需通關第 2 章開啟精英裝備箱後使用）。',
        ]
        redeem = (
            '<ol>' + ''.join(f'<li>{x}</li>' for x in steps) + '</ol>'
            + fig('sa-redeem-settings.webp', '噠噠戰機設定選單實機畫面（已遮蔽玩家 ID 與伺服器）：顯示 Gorilla ID、Gift Code 按鈕與過期禮包碼提示視窗（SKY777 範例）', eager=True)
        )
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
            ('codes', f'最新未過期禮包碼一覽（{n_act} 組）', body_codes),
            ('discord', '官方 Discord 每週五福利與專屬禮包', discord_body),
            ('redeem', '禮包碼在哪裡輸入？（附遊戲實圖）', redeem),
            ('expiry', f'已過期禮包碼紀錄（{n_exp} 組）', expired),
            ('differences', '獎勵說法不同時怎麼判斷？', conflict),
            ('help', '輸入失敗或沒收到？', helptext),
            ('which-game', '先確認不是噠噠特攻與官方入口', identity),
        ]
        strip = action_strip([
            (f'{P}build-planner/?preset=f2p-starter', '配裝計算器（無課預設）', '規劃密鑰與武器配搭', True),
            (f'{P}zh-hant/weapons-equipment/', '武器、裝備與商店攻略', 'S 級裝備無損降級', False),
            (f'{P}zh-hant/pilots-fighters/', '戰機、駕駛員與 7 僚機', '3 技能混搭與 150% 繼承', False),
            (f'{P}weapons-equipment/?set=ace-flight#equipment', 'S 級王牌裝備詞條篩選', '查看 5 部位紅/混沌效果', False),
            (f'{P}zh-hant/beginners-guide/', '繁中新手開荒攻略', '單技能突破與屬性相剋', False),
        ], aria_label='快速行動入口')
        lang_links = f'<p><a href="{PATHS["en"]}" lang="en">English codes →</a> · <a href="{PATHS["ja"]}" lang="ja">日本語のコード一覧 →</a> · <a href="{PATHS["ko"]}" lang="ko">한국어 쿠폰 →</a></p>'
        toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        faqs = [
            ('噠噠戰機最新有效禮包碼有哪些？', f'截至 2027-01-02，收錄 {n_act} 組序號：包含 1 組社群回報新年限時碼 ACE2027（報導期限至 1/8 23:59 UTC+8，未實兌）與 12 組未標期限的區域／通用序號（如 ACETW66/88/99、ACEJP000/888、KRGIFT00/55/66/88、ACEWIN26、GOODACE、ACE666）。12 月限時碼 WS1222（12/27 止）與 XMASGIFT／XMASGFT（12/25 止）已截止。'),
            ('噠噠戰機禮包碼在哪裡輸入？', '完成新手教學進入大廳後，點擊左上角三橫線選單或頭像 → 設定 → 禮包碼，輸入全大寫代碼確認後即可於信箱領取獎勵。'),
            ('為什麼禮包碼輸入顯示無效？', '請先檢查大寫與前後空白，確認該序號不在已過期清單（如 WS1222、XMASGIFT、XMASGFT、JINGLE、SNOWY），且未混用《噠噠特攻》（Survivor.io）的序號。'),
        ]
        faq_html = '<section id="faq"><h2>常見問題（禮包碼）</h2>' + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs) + '</section>'
        related = faq_html + f'<section class="related"><h2>站內相關攻略</h2><a href="{P}build-planner/">互動配裝與屬性計算器（EN） →</a><a href="{P}zh-hant/weapons-equipment/">噠噠戰機武器、裝備與商店兌換 →</a><a href="{P}zh-hant/pilots-fighters/">戰機推薦、駕駛員與全 7 僚機 →</a><a href="{P}zh-hant/beginners-guide/">繁中新手攻略 →</a></section>'
        crumb = '禮包碼'
    else:
        answer = (
            f'2027年1月2日時点で掲載しているダダエース（サバイバーエース）のギフトコードは全{n_act}種です：コミュニティ報告の新年限定コード ACE2027（2027-01-08 23:59 UTC+8／JST 1/9 00:59まで・未検証）1種＋期限記載なし12種'
            '（ACETW66・ACETW88・ACETW99・ACEJP000・ACEJP888・KRGIFT00〜88・ACEWIN26・GOODACE・ACE666。地域目印コードはサーバー条件により適用可否が異なります）。'
            '12月限定の WS1222（12/27まで・原投稿タイムゾーン未記載）・XMASGIFT／XMASGFT（12/25まで）は期限切れ一覧へ移動しました。左上三本線 → 設定 → ギフトコードから大文字で入力し、メールで受け取ります。'
        )
        rows = [(c['code'], [f'<code>{c["code"]}</code>', c['tag'], c['ja'], c['added']]) for c in ACTIVE_CODES]
        body_codes = (
            f'<p><strong>掲載コード {n_act}種（新年限定1種＋期限記載なし12種）· 最終確認 {UPDATED} · {PATCH}。</strong>右端の「コピー」ボタンから大文字のまま空白なしでコピーできます。TW・JP・KR は配布地域の目印で、サーバー条件により使えない場合があります。スタミナ付きコードは交換後にメールへ残しておくと消費タイミングを調整できます。</p>'
            + copy_code_table(['ギフトコード', '地域目印', '報酬内容', '掲載日'], rows, 'コピー', 'コピー済', '手動コピー')
        )
        discord_body = '<p>共通コード以外に、公式 Discord では<strong>毎週金曜</strong>の特典告知や <code>#giftcode</code> チャンネルの個人用1回限定コード（Takeoff Pack：クラシックキー×5、ランダム装備設計図×100 など）が配布されています。</p>'
        exp_rows = [[f'<code>{c["code"]}</code>', c['deadline'], '期限切れ'] for c in EXPIRED_CODES]
        expired = f'<p>以下の期間限定コード{n_exp}種（12月末終了の <code>WS1222</code>・<code>XMASGIFT</code>・<code>XMASGFT</code>・<code>JINGLE</code>・<code>SNOWY</code> を含む）は2027年1月2日時点で期限を過ぎています：</p>' + table(['期限切れコード', '掲載期限', '状態'], exp_rows)
        steps = [
            'チュートリアルを進めてメイン画面（キャンペーン）を開く。',
            '左上の三本線メニュー（プロフィール下）をタップする。',
            '「設定」を開き、右下の「ギフトコード」（Gift Code）を選ぶ。',
            'コード全文を大文字で入力し、空白を除いて確定（Confirm）を押す。',
            'ゲーム内メールボックスから報酬を受け取る（エリートキーはチャプター2解放後のエリート装備ボックスで使用）。',
        ]
        redeem = (
            '<ol>' + ''.join(f'<li>{x}</li>' for x in steps) + '</ol>'
            + fig('sa-redeem-settings.webp', 'ダダエースの設定メニュー（User ID・サーバーをマスク済）と期限切れギフトコード表示ダイアログ（SKY777の例）の実機画面', eager=True)
        )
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
            ('codes', f'現在使える可能性のあるギフトコード一覧（{n_act}種）', body_codes),
            ('discord', '公式 Discord 金曜配布・限定パック', discord_body),
            ('redeem', 'ギフトコードの入力方法（設定実機画面付）', redeem),
            ('expiry', f'期限切れコード一覧（{n_exp}種）', expired),
            ('differences', '報酬表記の違いと注意点', conflict),
            ('help', '入力できない・届かないときの対処', helptext),
            ('which-game', 'ダダサバイバーとの違いと公式リンク', identity),
        ]
        strip = action_strip([
            (f'{P}build-planner/?preset=f2p-starter', 'ビルド計算機（無課金編成）', '属性相性＋3機体スキル試算', True),
            (f'{P}ja/drones/', 'ドローン最強＆24章解放', '150%継承と無料リセット', False),
            (f'{P}ja/weapons-equipment/', '最強武器・S級装備一覧', '全11系統＆無損降格', False),
            (f'{P}ja/pilots-fighters/', '最強パイロット＆ファイター', 'ナイトメア／ファントム評価', False),
            (f'{P}ja/guild-account-guide/', 'ギルド＆ID引き継ぎ手順', 'Gorilla ID・リセマラ解説', False),
        ], aria_label='次のアクション')
        lang_links = f'<p><a href="{PATHS["en"]}" lang="en">English codes →</a> · <a href="{PATHS["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a> · <a href="{PATHS["ko"]}" lang="ko">한국어 쿠폰 →</a></p>'
        toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
        related = f'<section class="related"><h2>関連ガイド</h2><a href="{P}build-planner/">ビルド＆属性計算機（EN） →</a><a href="{P}ja/drones/">ドローン解放条件・最強ランキング →</a><a href="{P}ja/pilots-fighters/">最強パイロット・ファイター一覧 →</a><a href="{P}ja/weapons-equipment/">ダダエース最強武器・最強装備 →</a></section>'
        crumb = 'コード'

    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / {crumb}</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Codes</span><h1>{h1}</h1>'
        f'<p class="answer">{answer}</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>{lang_links}{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*part) for part in parts)
        + f'{related}</article>{toc}</div>'
    )
    return PATHS[lang], shell(PATHS[lang], title, desc, body, lang, True, image=IMG + 'ace-7-1200.webp', fmt='codes', tools=True)


def build():
    pages = [codes(l) for l in ('en', 'zh-Hant', 'ja')]
    pages += make_tool_pages(shell)
    from survivor_ace_hub import make_pages as make_hub_pages
    pages += make_hub_pages(shell)
    from survivor_ace_zh import make_pages as make_zh_pages
    pages += make_zh_pages(shell)
    from survivor_ace_expansion import make_expansion_pages
    pages += make_expansion_pages(shell, ACTIVE_CODES, EXPIRED_CODES, PATHS)

    def crumb(label):
        return f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> <span aria-hidden="true">›</span> <span aria-current="page">{label}</span></nav>'

    gp = ext('https://play.google.com/store/apps/details?hl=en&id=com.survivor.ace', 'Google Play · Survivor: Ace App support')
    about = (
        '<section><h2>Who these guides are for</h2><p>These are independent, unofficial guides to Survivor: Ace, the mobile aerial roguelike listed under Gorilla Studio on Google Play and the App Store. We are not Gorilla Studio, its publisher or its game support, and we cannot access or restore accounts.</p></section>'
        '<section><h2>Where the information comes from</h2><p>The game’s identity, platforms and price model come from its official website, official support portal and store listings. Weapon breakthrough trees, fighter/pilot skills, drone inheritance rates, 5-set gear perks, unlock milestones and gift code deadlines are cross-checked across English, Japanese, Traditional Chinese and Korean guides, in-game gameplay footage and official announcements. When lists disagree on a reward or edition detail, the page notes the difference directly.</p></section>'
        '<section><h2>What was checked, and when</h2><p>Store listings (v1.7.0), January 2027 gift code status (13 listed active codes including community-reported New Year code ACE2027 through Jan 8 + 12 undated codes; 17 expired codes including Dec 25 XMASGIFT/XMASGFT and Dec 27 WS1222), Cozy Winter Wish event window (through Jan 5, 2027), 11-weapon baseline breakthrough pools, 25 gear chip perks, 10 fighters, 24 pilots and 7 drones were last reviewed on January 2, 2027.</p></section>'
        f'<section><h2>What this section covers (19 live guides &amp; tools)</h2><ul>'
        f'<li><a href="{P}">Survivor: Ace hub</a> and <a href="{P}build-planner/">Interactive Build Planner</a>: zero-storage URL-shareable synergy calculator and quick-param launchpad.</li>'
        f'<li><a href="{P}weapons-equipment/">Weapons &amp; Gear Database</a>, <a href="{P}tier-list/">Tier List</a>, <a href="{P}pilots-fighters/">10 Fighters &amp; 24 Pilots</a>, <a href="{P}drones/">All 7 Drones</a> and <a href="{P}beginners-guide/">Beginner’s Guide</a> (English).</li>'
        f'<li><a href="{P}codes/">English gift codes</a>, <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a>, <a href="{P}ja/codes/" lang="ja">日本語・コード</a> and <a href="{P}ko/codes/" lang="ko">한국어 쿠폰</a>: active and expired codes with one-click copy buttons and Settings UI capture.</li>'
        f'<li><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁中武器、裝備與商店</a>, <a href="{P}zh-hant/pilots-fighters/" lang="zh-Hant">繁中戰機、駕駛員與僚機</a> and <a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁中新手攻略</a>.</li>'
        f'<li><a href="{P}ja/drones/" lang="ja">日本語・ドローン攻略</a>, <a href="{P}ja/pilots-fighters/" lang="ja">日本語・最強パイロット＆ファイター</a>, <a href="{P}ja/weapons-equipment/" lang="ja">日本語・最強武器・装備</a>, <a href="{P}ja/guild-account-guide/" lang="ja">日本語・ギルド＆引き継ぎ</a> and <a href="{P}ja/beginners-guide/" lang="ja">日本語・序盤攻略</a>.</li>'
        f'</ul></section>'
        f'<section><h2>Corrections</h2><p>Found an expired code, a weapon detail that changed in a new patch or a translation mistake? Tell us on the <a href="{P}contact/">contact page</a> and include the page URL and your region.</p></section>'
    )
    contact = (
        '<section><h2>What to report</h2><p>Email <a href="mailto:contact@megabonk.org?subject=%5BMegabonk.org%5D%20Website%20feedback">contact@megabonk.org</a> about expired or mistyped codes, weapon or equipment notes that need updating, wrong translations or broken links in these Survivor: Ace guides. Include the page URL, your region and the date. Do not send passwords or account credentials.</p></section>'
        f'<section><h2>What we cannot help with</h2><p>Redemption failures, purchases, missing rewards and account recovery are handled by the game’s support, not by us: {gp}. We cannot credit rewards or recover accounts.</p></section>'
        f'<section><h2>Where to look first</h2><p><a href="{P}build-planner/">Build Planner</a> · <a href="{P}codes/">English Gift Codes</a> · <a href="{P}tier-list/">Tier List</a> · <a href="{P}weapons-equipment/">Weapons &amp; Gear</a> · <a href="{P}zh-hant/codes/" lang="zh-Hant">繁中禮包碼</a> · <a href="{P}ja/codes/" lang="ja">日本語・コード</a> · <a href="{P}ko/codes/" lang="ko">한국어 쿠폰</a> · <a href="{P}#guides">All Survivor: Ace guides</a></p></section>'
    )
    for slug, title, label, text in [
        ('about/', 'About the Survivor Ace guides', 'About these guides', about),
        ('contact/', 'Contact the guide editors', 'Contact', contact),
    ]:
        path = P + slug
        pages.append((path, shell(path, title + ' | Megabonk.org', 'Publisher, source-review method and contact for the independent Survivor Ace task guides.', f'{crumb(label)}<article class="legal" id="guide"><h1>{title}</h1><p class="meta">Updated {UPDATED}</p>{text}</article>')))
    pages.append((P + '404.html', shell(P + '404', 'Page not found | Survivor: Ace Guides', 'This guide page could not be found.', f'<article class="legal"><h1>Page not found</h1><p>Find the current guides, Build Planner and code pages from the <a href="{P}">Survivor: Ace guide index</a>.</p></article>', error=True)))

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
    print('Built ' + str(len(pages)) + ' pages; 19 content pages inherit NitroPay once; trust/404 excluded.')


if __name__ == '__main__':
    build()
