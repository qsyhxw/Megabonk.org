"""Traditional Chinese beginner guide and weapons/equipment/wingman guide."""
from build_pokebonk import ext, section, table

P = '/survivor-ace/'
ZP = P + 'zh-hant/beginners-guide/'
ZW = P + 'zh-hant/weapons-equipment/'
JP = P + 'ja/beginners-guide/'
JW = P + 'ja/weapons-equipment/'
UPDATED = '2026-12-21'


def beginner_zh(shell):
    parts = []
    start = '<p><strong>《噠噠戰機》（又常被搜尋為達達戰機／Survivor: Ace）</strong>是直式空戰 Roguelike 手遊，戰機會自動開火，手指滑動即可全畫面閃避彈幕。開局照以下三步最容易穩住節奏：</p><ol><li><strong>先盯戰機周圍彈幕：</strong>自動射擊不需按鍵，保持在畫面中下方預判上方雷射與彈道。</li><li><strong>局內集中主練 1～2 把武器：</strong>與《噠噠特攻》不同，本作<strong>不需綁定被動技能</strong>，重複選取同一把武器就能直接觸發「極限突破」二選一分歧進化。</li><li><strong>選技前先看關卡敵人屬性：</strong>點擊右上角「查看關卡敵人」，打中弱點屬性 <strong>+30% 增傷</strong>，誤用抗性屬性則會被削減 <strong>-60%</strong>。</li></ol>'
    parts.append(('start', '剛開始先做這三件事', start))

    weapons = table(
        ['常見開荒武器', '攻擊特性與定位', '適合情境'],
        [
            ['能量光劍', '近中距揮砍，突破「逆刃」可斬碎敵方子彈並大量回血', '彈幕密集的高難度關卡，兼顧輸出與續航'],
            ['磁暴槍', '電系大範圍扇形清怪，命中時有機率觸發回血', '前期拓荒與大量小怪包夾關卡'],
            ['冰凍鋸盤', '無冷卻常駐多段切割，升星後高壓版本可機率擋彈', '需要貼身防線與穩定控場'],
            ['速射機砲', '前方長射程連射，後續強化提升彈道與集中火力', '拉開安全距離穩定打王（Boss）'],
            ['高能激光／灼熱射線', '直線貫穿或短距鎖定灼燒', '對付縱列敵機或對應弱點屬性關卡'],
        ],
    ) + f'<p>想看完整武器強度、S 級裝備推薦與僚機解鎖搭配，請直接查看 <a href="{ZW}">噠噠戰機武器、裝備與僚機推薦攻略</a>。</p>'
    parts.append(('weapons', '局內武器怎麼選？先看突破與屬性相剋', weapons))

    draft = table(
        ['這次遇到的情況', '優先調整方向', '避免踩坑'],
        [
            ['攻擊一直落空', '補一把追蹤或大範圍武器（磁暴槍、冰凍飛刃等）', '只堆帳面傷害卻打不中移動目標'],
            ['能命中但敵人越積越多', '集中升級同一把主力武器衝極限突破', '每種新武器都點 1 級導致全部沒突破'],
            ['還沒見王就先見底', '優先拿具消彈／回血突破的武器（如能量光劍逆刃）', '只挑純輸出忽略續航'],
            ['打王明顯刮痧', '檢查右上角關卡敵人抗性，避開 -60% 抗性屬性', '不看屬性硬打抗性王'],
        ],
    )
    parts.append(('draft', '局內升級：新增武器，還是強化主力？', draft))

    growth = table(
        ['養成入口', '解鎖／定位', '前期資源建議'],
        [
            ['局外裝備（5 部位）', '通關第 1 章解鎖，第 2 章開啟裝備寶箱', '優先穿高品階與 S 級裝備，先集中強化主戰部位'],
            ['科技研究／天賦', '使用金幣提升全帳號基礎攻擊與生命', '推圖卡關時優先點滿可升級的基礎節點'],
            ['科研', '消耗特定武器藍圖強化對應武器線', '只投資自己常用的主力武器，不要平均分散'],
            ['部件與僚機（無人機）', '推圖進度解鎖（部件約第 20 章、無人機／僚機約第 24 章；活動商店亦可換碎片）', '解鎖後依需求選防禦型或貫穿型僚機'],
            ['雪境／雪地探險（v1.7.0 月度活動）', '伺服器開啟滿 31 天且通關主線第 20 章', '參與雪地簽到與冰原探寶，取得新戰機「夢魘」、武器外觀與新駕駛員等獎勵'],
            ['賽區互通（跨服公會／聊天）', '伺服器開服滿 32 天自動解鎖（2026-12-10 上線）', '可申請加入同賽區其他伺服器公會並跨服交流，原服既有活動不受影響'],
        ],
    ) + f'<p>詳細 S 裝搭配、僚機比較與鑽石／星幣商店兌換優先順序見 <a href="{ZW}#equipment">裝備與商店兌換指南</a>。</p>'
    parts.append(('growth', '局外養成：裝備、科技研究與科研別搞混', growth))

    retry = '<ol><li>記下卡關章節、主武器，以及失敗主因是「清不掉小怪」還是「被彈幕集火」。</li><li>先核對該關敵人弱點與抗性，換掉被減傷 60% 的屬性武器。</li><li>完成新服七日嘉年華活躍度任務（活躍度 200 領王牌鑰匙×5、500 領傑出裝備箱、700 領隨機 S 級裝備箱）拉高戰力後再挑戰。</li></ol>'
    parts.append(('retry', '卡關後的 3 步排查順序', retry))

    rewards = f'<p>最新未過期序號、11 月過期清單與 Discord 啟航禮包領取方式，已整理在 <a href="{P}zh-hant/codes/">噠噠戰機禮包碼與輸入位置</a>。</p><h3>v1.7.0 版本更新重點（2026 年 12 月）</h3><p>Google Play（12/13 更新）與 App Store（12/21 上線）雙平台均已推送 <strong>v1.7.0</strong>。依官方 App Store 更新日誌，本次新增限時活動<strong>「雪境探險」</strong>、<strong>3 種全新武器</strong>與<strong>3 名駕駛員</strong>，並進行戰鬥效能最佳化以緩解局內卡頓、強化 iPhone Duo 等摺疊螢幕手機介面適配，以及修復已知問題。若遊玩時遇見卡頓或版面偏移，建議先更新至 v1.7.0。</p><p>帳號、儲值或獎勵未到帳問題，請透過 {ext("https://play.google.com/store/apps/details?hl=zh_TW&id=com.survivor.ace", "Google Play · 噠噠戰機應用程式支援")} 聯繫開發者客服。</p>'
    parts.append(('rewards', '禮包碼與帳號問題，分別到哪裡處理？', rewards))

    toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 繁中新手攻略</nav>'
        f'<header class="article-head" id="guide"><span class="tag">噠噠戰機 · 新手攻略</span><h1>噠噠戰機新手攻略：武器選擇與養成順序</h1>'
        f'<p class="answer">《噠噠戰機》（達達戰機）局內不需綁定被動即可單技能突破進化，開局集中主練 1～2 把主力武器（如能量光劍、磁暴槍、速射機砲），並善用關卡屬性相剋（弱點 +30%／抗性 -60%）；局外依序推圖解鎖裝備、寶箱、科研與僚機系統。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>'
        f'<p><a href="{ZW}">武器、裝備與僚機推薦 →</a> · <a href="{JP}" lang="ja">日本語の序盤攻略 →</a></p></header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + f'<section class="related"><h2>接著查看</h2><a href="{ZW}">噠噠戰機武器、裝備與僚機推薦 →</a><a href="{P}zh-hant/codes/">繁中禮包碼與兌換教學 →</a><a href="{P}#guides">Survivor: Ace 攻略總覽 →</a></section></article>{toc}</div>'
    )
    return ZP, shell(ZP, '噠噠戰機新手攻略｜武器選擇與養成順序', '噠噠戰機繁中新手指南：比較武器攻擊方式、局內升級與局外裝備、科技研究和科研，整理卡關後的調整順序，附來源與版本限制。', body, lang='zh-Hant', content=True)


def weapons_zh(shell):
    parts = []
    w_rows = [
        ['T0 生存核心', '能量光劍', '能量', '突破選「逆刃」可斬碎敵方子彈並大量回血，彈幕越密集回血越快'],
        ['T0 拓荒清怪', '磁暴槍', '電磁', '大範圍扇形清怪，擊中敵人機率回血，前期推圖極穩'],
        ['T0 控場防線', '冰凍鋸盤', '冰', '無冷卻常駐多段切割，高星解鎖高壓版本有機率擋下敵方彈幕'],
        ['S 遠程打王', '速射機砲', '物理', '長射程安全輸出，進化路線（加特林／幽靈機砲）對王集中火力強'],
        ['S 遠程爆發', '爆燃飛彈', '炎', '拉開距離也能靠範圍爆炸清怪，適合走位空間大的關卡'],
        ['A 貫穿／範圍', '高能激光／酸性黑洞', '能量／酸', '高能激光適合縱列敵機；酸性黑洞提供持續控場傷害'],
    ]
    w_html = '<p>本作武器進化<strong>不需要綁定特定被動模塊</strong>：局內重複選取同一把武器 2 次，第 3 次即可觸發「極限突破」（二選一分歧進化）。建議每局集中練 <strong>1～2 把主力武器</strong>，並於升級介面右上角查看關卡敵人屬性——命中弱點 <strong>+30% 增傷</strong>，命中抗性會被削減 <strong>-60%</strong>。</p><p><strong>v1.7.0 版本說明（2026-12-21 核對）：</strong>雙商店上線的 v1.7.0（Google Play 12/13、App Store 12/21）已公告新增 <strong>3 種全新武器</strong>與 <strong>3 名駕駛員</strong>，並開啟限時活動「雪境探險」。因商店更新日誌尚未逐一公布 3 把新武器的名稱與突破分支，下表先維持已核對的既有主力清單，待完整實測數據確認後再補入新武器評級。</p>'
    w_html += table(['定位', '武器名稱', '屬性', '突破亮點與推薦原因'], w_rows)
    parts.append(('weapons', 'T0 武器推薦與單技能突破機制', w_html))

    pilot_rows = [
        ['木乃伊阿喵', '物理系傷害 +10%、暴擊傷害 +10%', '崩壞彈頭'],
        ['法老阿烈', '火焰系傷害 +10%、暴擊傷害 +10%', '日冕齊射'],
        ['賞金獵人', '能量系傷害 +10%、暴擊傷害 +10%', '光束聚焦'],
    ]
    pilot_html = '<p>配合 v1.7.0 推出的月度活動<strong>「雪境／雪地探險」</strong>（解鎖條件：<strong>伺服器開啟滿 31 天且通關主線第 20 章</strong>），包含雪地簽到與冰原探寶，同步推出全新戰機<strong>「夢魘」</strong>、武器外觀「這傢伙不是飛劍」，以及三位登場新駕駛員（官方同批另預告酸系駕駛員「浪漫大亨」，基礎為酸系傷害 +10%、暴擊傷害 +10%，解鎖技能為腐蝕引力）：</p>' + table(['新駕駛員', '基礎屬性', '解鎖技能'], pilot_rows)
    parts.append(('pilots-v170', 'v1.7.0 雪境探險新駕駛員與戰機速覽', pilot_html))

    eq_rows = [
        ['頭盔（S 級王牌飛行）', '核心優先', '修理包掉落率 +15%，每 40 秒獲得狂暴補給；紅品階狂暴結束觸發全畫面衝擊波'],
        ['戰甲（S 級王牌飛行）', '核心優先', 'HP 高於 50% 時減傷 +20%，受擊觸發防彈巨盾；黃品階擋彈 3 發增傷 +60%'],
        ['戰靴（S 級王牌飛行）', '核心優先', '提升修理包回血與暴擊回血，首次致命傷害回復 20% 血量並獲得 2 秒無敵'],
        ['項鍊（S 級王牌飛行員）', '進階輸出', '前 3 波全武器冷卻 -30%，低血量最高增傷 35%；黃品階受擊重置全武器冷卻'],
        ['手套（S 級王牌飛行）', '輸出補強', '對低血量敵人增傷 +30%，每 6 次攻擊大幅強化下一擊'],
    ]
    eq_html = '<p>中後期彈幕密集、很難全程無傷，<strong>S 級生存向裝備（頭盔＋戰甲＋戰靴）</strong>的實用度遠高於純堆戰力。目前同系列穿滿沒有額外套裝加成，因此先集中提升最強部位的品階（紫+2、金、紅）效益更高。</p>'
    eq_html += table(['裝備部位（S 級優先）', '推薦度', '核心效果整理'], eq_rows)
    eq_html += '<h3>S 裝未湊齊前的過渡選擇</h3><ul><li><strong>渦輪增壓（冷卻流）：</strong>主打技能回轉，手套具冷卻重置效果。</li><li><strong>過載能量（擊殺成長）：</strong>戰靴每擊殺 50 隻提升最大血量（上限 +25%）。</li><li><strong>先鋒（續航防禦）：</strong>戰靴每波結束回復 2.5% 血量，前期容錯高。</li><li><strong>遠程戰術（遠距增傷）：</strong>搭配速射機砲／飛彈，手套最高提供遠程增傷 +30%。</li></ul>'
    parts.append(('equipment', '裝備推薦：S 級生存核心與過渡搭配', eq_html))

    wing_rows = [
        ['極速守衛', '防禦／貼身環繞', '環繞機身攔截並清除貼近的小怪與威脅', '前期拓荒、容易被小怪包夾或想提高走位容錯時'],
        ['量子磁流炮', '進攻／直線貫穿', '發射中遠距離直線能量射線，具貫穿集火能力', '面對精英怪、首領（Boss）或縱列編隊，想拉開距離輸出時'],
    ]
    wing_html = '<p><strong>僚機怎麼解鎖與取得？</strong>系統隨主線進度逐步解鎖（裝備第 1 章、寶箱第 2 章、部件第 20 章、無人機／僚機槽位約第 24 章），此外也可透過活動商店（水晶祈願、彈珠檯活動、公會商店）使用活動代幣或僚機鑰匙兌換僚機碎片與解鎖道具。</p>'
    wing_html += table(['主流僚機', '類型', '戰鬥特性', '適用情境'], wing_rows)
    parts.append(('wingman', '僚機解鎖條件與搭配選擇', wing_html))

    shop_rows = [
        ['鑽石', '優先留給活動商店折扣鑰匙（5～6 折）或每週高報酬活動（換 S 裝、角色、星核）', '避免直接原價單抽常駐箱'],
        ['星幣商店', '優先換完限購「星核」與每週限定鑰匙，次選收藏品', '不要浪費在容易刷到的普通材料'],
        ['公會商店', '優先兌換隕石票、王牌鑰匙與晶片鑰匙', '每日穩定累積公會活躍度'],
    ]
    parts.append(('shop', '無課／小課資源與商店兌換順序', table(['商店／貨幣', '優先兌換項目', '避坑提醒'], shop_rows)))

    toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 繁中武器與裝備推薦</nav>'
        f'<header class="article-head" id="guide"><span class="tag">噠噠戰機 · 武器裝備</span><h1>噠噠戰機武器推薦、裝備搭配與僚機解鎖攻略</h1>'
        f'<p class="answer">局內集中主練 1～2 把武器衝單技能突破（推薦能量光劍「逆刃」、磁暴槍、冰凍鋸盤、速射機砲），並避開敵人抗性屬性；局外裝備以 S 級頭盔、戰甲、戰靴建立生存核心；僚機依拓荒或打王需求選擇極速守衛或量子磁流炮。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED}</p>'
        f'<p><a href="{JW}" lang="ja">日本語：最強武器・最強装備・解放条件 →</a></p></header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + f'<section class="related"><h2>相關攻略</h2><a href="{ZP}">噠噠戰機新手攻略 →</a><a href="{P}zh-hant/codes/">最新禮包碼與輸入教學 →</a><a href="{P}#guides">Survivor: Ace 攻略總覽 →</a></section></article>{toc}</div>'
    )
    return ZW, shell(ZW, '噠噠戰機武器與裝備推薦｜僚機解鎖與商店兌換攻略', '整理噠噠戰機（達達戰機）T0 開荒武器突破推薦、屬性相剋規則、S 級裝備與過渡搭配、僚機解鎖（極速守衛／量子磁流炮）與鑽石星幣兌換優先度。', body, lang='zh-Hant', content=True)


def make_pages(shell):
    return [beginner_zh(shell), weapons_zh(shell)]
