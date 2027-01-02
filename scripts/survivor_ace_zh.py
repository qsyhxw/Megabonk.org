"""Traditional Chinese beginner guide and weapons/equipment/wingman guide."""
from build_pokebonk import ext, section, table
from survivor_ace_tools import DATA, PATCH, UPDATED, action_strip, fig, media_gallery

P = '/survivor-ace/'
ZP = P + 'zh-hant/beginners-guide/'
ZW = P + 'zh-hant/weapons-equipment/'
ZPF = P + 'zh-hant/pilots-fighters/'
JP = P + 'ja/beginners-guide/'
JW = P + 'ja/weapons-equipment/'


def beginner_zh(shell):
    n_act = len(DATA['codes']['active'])
    parts = []
    start = (
        '<p><strong>《噠噠戰機》（又常被搜尋為達達戰機／Survivor: Ace）</strong>是直式空戰 Roguelike 手遊，戰機會自動開火，手指滑動即可全畫面閃避彈幕。開局照以下三步最容易穩住節奏：</p>'
        '<ol>'
        '<li><strong>先盯戰機周圍彈幕：</strong>自動射擊不需按鍵，保持在畫面中下方預判上方雷射與彈道。</li>'
        '<li><strong>局內集中主練 1～2 把武器：</strong>與《噠噠特攻》不同，本作<strong>不需綁定被動技能</strong>，重複選取同一把武器就能直接觸發「極限突破」二選一分歧進化。</li>'
        '<li><strong>選技前先看關卡敵人屬性：</strong>點擊右上角或升級視窗底部「查看關卡敵人」，打中弱點屬性 <strong>+30% 增傷</strong>，誤用抗性屬性則會被削減 <strong>-60%</strong>。此外，官方已確認局內<strong>爆擊模塊對物理、火焰、冰凍、雷電、能量與腐蝕全屬性皆有效</strong>。</li>'
        '</ol>'
        + media_gallery([
            ('sa-weapon-upgrade-ui.webp', '噠噠戰機局內武器升級三選一畫面：展示速射機砲、能量光劍與底部查看關卡敵人按鈕', True),
            ('sa-multi-boss-stages.webp', '噠噠戰機多章節首領與彈幕編隊官方宣傳拼圖', False),
        ])
    )
    parts.append(('start', '剛開始先做這三件事', start))

    weapons = table(
        ['常見開荒武器', '攻擊特性與定位', '適合情境', '配裝試算'],
        [
            ['能量光劍', '近中距揮砍，突破「逆刃」可斬碎敵方子彈並大量回血', '彈幕密集的高難度關卡，兼顧輸出與續航', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=energy-blade">帶入計算器 →</a>'],
            ['磁暴槍', '電系大範圍扇形清怪，命中時有機率觸發回血', '前期拓荒與大量小怪包夾關卡', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=magstorm-cannon">帶入計算器 →</a>'],
            ['冰凍鋸盤', '無冷卻常駐多段切割，升星後高壓版本可機率擋彈', '需要貼身防線與穩定控場', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=frost-sawblade">帶入計算器 →</a>'],
            ['速射機砲', '前方長射程連射，後續強化提升彈道與集中火力', '拉開安全距離穩定打王（Boss）', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=rapid-autocannon">帶入計算器 →</a>'],
            ['高能激光／灼熱射線', '直線貫穿或短距鎖定灼燒', '對付縱列敵機或對應弱點屬性關卡', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=high-energy-laser">帶入計算器 →</a>'],
        ],
    ) + f'<p>想看完整武器強度、S 級裝備推薦與商店兌換，請直接查看 <a href="{ZW}">噠噠戰機武器、裝備與商店攻略</a>；想看全戰機 3 技能混搭、駕駛員與全 7 台僚機比較請看 <a href="{ZPF}">戰機、駕駛員與全 7 僚機攻略</a>。</p>'
    parts.append(('weapons', '局內武器怎麼選？先看突破與屬性相剋', weapons))

    draft = table(
        ['這次遇到的情況', '優先調整方向', '避免踩坑'],
        [
            ['攻擊一直落空', '補一把追蹤或大範圍武器（磁暴槍、冰凍飛刃等）', '只堆帳面傷害卻打不中移動目標'],
            ['能命中但敵人越積越多', '集中升級同一把主力武器衝極限突破', '每種新武器都點 1 級導致全部沒突破'],
            ['還沒見王就先見底', '優先拿具消彈／回血突破的武器（如能量光劍逆刃）與「縮小！」輔助模塊', '只挑純輸出或維修強化忽略閃避續航'],
            ['打王明顯刮痧', '檢查關卡敵人抗性，避開 -60% 抗性屬性', '不看屬性硬打抗性王'],
        ],
    )
    parts.append(('draft', '局內升級：新增武器，還是強化主力？', draft))

    growth = table(
        ['養成入口', '解鎖／定位', '前期資源建議'],
        [
            ['局外裝備（5 部位）', '通關第 1 章解鎖，第 2 章開啟裝備寶箱', '全裝備支援 100% 無損降級退還藍圖與墊材，拿到紫／金裝可放心先升滿推圖'],
            ['科技研究／天賦', '使用金幣提升全帳號基礎攻擊與生命', '推圖卡關時優先點滿可升級的基礎節點'],
            ['科研與晶片', '第 5 章科研強化武器線；第 12 章解鎖晶片', '科研只投資常用主力武器，不平均分散'],
            ['部件與僚機（無人機）', '部件第 20 章解鎖；僚機第 24 章第 10 波（或通關第 24 章）解鎖 2 槽', '僚機同樣支援 100% 免費重置退還全部材料，詳見戰機與僚機專頁'],
            ['暖冬星願（耶誕活動）', '2026/12/22 08:00 – 2027/1/5（開服第 8 天＋第 21 章）', '倒數收尾！獎勵含戰機「幻影」、駕駛員麋鹿牛牛／驚喜兔兔／大師卡皮與 3 款武器造型'],
            ['雪境／雪地探險（v1.7.0 月度活動）', '伺服器開啟滿 31 天且通關主線第 20 章', '參與雪地簽到與冰原探寶，取得新戰機「夢魘」、武器外觀與新駕駛員等獎勵'],
            ['賽區互通（跨服公會／聊天）', '伺服器開服滿 32 天自動解鎖', '可申請加入同賽區其他伺服器公會並跨服交流，原服既有活動不受影響'],
        ],
    ) + fig('sa-gear-chest-rates.webp', '噠噠戰機裝備寶箱實機詳情：展示 S 級王牌飛行與 4 套常規裝備全 25 部位圖示') + f'<p>詳細 S 裝搭配、紅裝合成與鑽石／星幣商店位置及兌換優先順序見 <a href="{ZW}#equipment">裝備與商店兌換指南</a>。</p>'
    parts.append(('growth', '局外養成：裝備、科技研究與科研別搞混', growth))

    retry = '<ol><li>記下卡關章節、主武器，以及失敗主因是「清不掉小怪」還是「被彈幕集火」。</li><li>先核對該關敵人弱點與抗性，換掉被減傷 60% 的屬性武器，並把已滿級的輔助模塊洗出轉盤池以提高武器突破機率。</li><li>完成新服七日嘉年華活躍度任務（活躍度 200 領王牌鑰匙×5、500 領傑出裝備箱、700 領隨機 S 級裝備箱），無需刷首抽（1 輪約 15 分鐘僅 4 抽：王牌箱 2 抽＋精英箱 2 抽，其中王牌箱最高品階單抽 0.05%、兩抽合計約 0.1%）。</li></ol>'
    parts.append(('retry', '卡關後的 3 步排查順序', retry))

    rewards = f'<p>最新 {n_act} 組有效序號（附一鍵複製與設定介面實圖；12 月限時碼 <code>WS1222</code> 與 <code>XMASGIFT</code> 已過期）、過期清單與官方 Discord 每週五福利，已整理在 <a href="{P}zh-hant/codes/">噠噠戰機禮包碼與輸入位置</a>。</p><h3>v1.7.0 與暖冬星願倒數提醒（2027 年 1 月）</h3><p>雙平台現行版本為 <strong>v1.7.0</strong>，耶誕限時活動<strong>「暖冬星願」</strong>將於 <strong>2027/1/5</strong> 結算，請留意各類活動代幣（如魚券、紅石寶珠）於活動結束時會到期清除，務必於期限前換完。</p><p>換機前記得於遊戲內「設定 → Survivor: Ace ID」綁定信箱；帳號、儲值或獎勵未到帳問題請透過 {ext("https://play.google.com/store/apps/details?hl=zh_TW&id=com.survivor.ace", "Google Play · 噠噠戰機應用程式支援")} 聯繫客服。</p>'
    parts.append(('rewards', '禮包碼與帳號問題，分別到哪裡處理？', rewards))

    strip = action_strip([
        (f'{P}build-planner/?preset=f2p-starter', '無課開荒配裝計算器', '直接試算屬性相剋與裝備', True),
        (f'{P}zh-hant/codes/', f'最新 {n_act} 組禮包碼', '一鍵複製＋兌換介面實圖', False),
        (f'{ZW}', '武器、裝備與商店攻略', 'T0 突破與 S 裝無損降級', False),
        (f'{ZPF}', '戰機、駕駛員與 7 僚機', '3 技能混搭與 150% 繼承', False),
        (f'{P}weapons-equipment/?set=ace-flight#equipment', '裝備 25 部件詞條表', '按部位篩選紅/混沌效果', False),
    ], aria_label='新手快速入口')

    toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    faqs_zh = [
        ('噠噠戰機需要刷首抽嗎？', '不需要刷首抽。11 種主戰武器隨主線推進逐步解鎖，解鎖寶箱一輪約 15 分鐘共 4 抽（王牌箱 2 抽＋精英箱 2 抽），其中王牌箱最高品階單抽僅 0.05%（兩抽合計約 0.1%），直接領取禮包碼與七日嘉年華推圖效率更高。'),
        ('噠噠戰機局內升級要拿新武器還是強化主力？', '優先集中強化 1～2 把主力武器衝出「極限突破」二選一進化，避免平均分散升級導致中後期清怪不足。'),
    ]
    faq_html = '<section id="faq"><h2>新手常見問題</h2>' + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs_zh) + '</section>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 繁中新手攻略</nav>'
        f'<header class="article-head" id="guide"><span class="tag">噠噠戰機 · 新手攻略</span><h1>噠噠戰機新手攻略：武器選擇與養成順序</h1>'
        f'<p class="answer">《噠噠戰機》（達達戰機）局內不需綁定被動即可單技能突破進化，開局集中主練 1～2 把主力武器（如能量光劍、磁暴槍、速射機砲），並善用關卡屬性相剋（弱點 +30%／抗性 -60%）；局外裝備與僚機皆支援 100% 無損降級或重置，無需刷首抽直接推圖即可。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{ZW}">武器、裝備與商店 →</a> · <a href="{ZPF}">戰機、駕駛員與全 7 僚機 →</a> · <a href="{P}beginners-guide/" lang="en">English Beginner’s Guide →</a> · <a href="{JP}" lang="ja">日本語の序盤攻略 →</a></p>{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_html
        + f'<section class="related"><h2>接著查看</h2><a href="{P}build-planner/?preset=f2p-starter">互動配裝計算器（無課預設） →</a><a href="{ZW}">噠噠戰機武器、裝備與商店兌換 →</a><a href="{ZPF}">戰機推薦、駕駛員與全 7 僚機 →</a><a href="{P}zh-hant/codes/">最新 {n_act} 組禮包碼 →</a></section></article>{toc}</div>'
    )
    return ZP, shell(ZP, '噠噠戰機新手攻略｜武器選擇與養成順序', '噠噠戰機繁中新手指南：比較武器攻擊方式、局內升級與局外裝備、科技研究和科研，整理卡關後的調整順序，附來源與版本限制。', body, lang='zh-Hant', content=True, fmt='other')


def weapons_zh(shell):
    n_act = len(DATA['codes']['active'])
    parts = []
    w_rows = [
        ['T0 生存核心', '能量光劍', '能量', '突破選「逆刃」可斬碎敵方子彈並大量回血，彈幕越密集回血越快', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=energy-blade">試算 →</a>'],
        ['T0 拓荒清怪', '磁暴槍', '電磁', '大範圍扇形清怪，擊中敵人機率回血，前期推圖極穩', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=magstorm-cannon">試算 →</a>'],
        ['T0 控場防線', '冰凍鋸盤', '冰', '無冷卻常駐多段切割，高星解鎖高壓版本有機率擋下敵方彈幕', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=frost-sawblade">試算 →</a>'],
        ['S 遠程打王', '速射機砲', '物理', '長射程安全輸出，進化路線（加特林／幽靈機砲）對王集中火力強', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=rapid-autocannon">試算 →</a>'],
        ['S 遠程爆發', '爆燃飛彈', '炎', '拉開距離也能靠範圍爆炸清怪，適合走位空間大的關卡', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=he-missile">試算 →</a>'],
        ['S 後期秒王', '酸液槍（第 16 章）', '腐蝕', '突破「巨型酸液彈」配浣熊特工與毒蠍戰機，中後期衝關輸出頂尖', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=acid-launcher">試算 →</a>'],
        ['A 貫穿／範圍', '高能激光／酸性黑洞', '能量／腐蝕', '高能激光適合縱列敵機；酸性黑洞（24 章解鎖）提供持續聚怪控場', f'<a class="sa-inline-cta" href="{P}build-planner/?weapon=corrosive-black-hole">試算 →</a>'],
    ]
    w_html = (
        '<p>本作武器進化<strong>不需要綁定特定被動模塊</strong>：局內重複選取同一把武器 2 次，第 3 次即可觸發「極限突破」（二選一分歧進化）。建議每局集中練 <strong>1～2 把主力武器</strong>，並於升級介面查看關卡敵人屬性——命中弱點 <strong>+30% 增傷</strong>，命中抗性會被削減 <strong>-60%</strong>。</p>'
        f'<p><strong>v1.7.0 版本說明（2027-01-02 核對）：</strong>雙商店 v1.7.0 公告新增武器與駕駛員，但官方尚未公開新武器完整突破分支，下表維持已核對的 11 把核心武器基線。需要按屬性即時篩選全 11 把武器每一條升級詞條，可直接查看 <a href="{P}weapons-equipment/">英文武器＆裝備互動資料庫 →</a>。</p>'
        + table(['定位', '武器名稱', '屬性', '突破亮點與推薦原因', '計算器'], w_rows)
        + media_gallery([
            ('sa-weapon-upgrade-ui.webp', '噠噠戰機局內武器升級三選一與底部關卡敵人屬性查看介面', True),
            ('sa-weapons-firepower.webp', '噠噠戰機高能激光與多彈道齊射實戰畫面', False),
        ])
    )
    parts.append(('weapons', 'T0 武器推薦與單技能突破機制', w_html))

    pilot_rows = [
        ['木乃伊阿喵', '物理系傷害 +10%、暴擊傷害 +10%', '崩壞彈頭', f'<a class="sa-inline-cta" href="{P}build-planner/?pilot=mummy-meow">配裝 →</a>'],
        ['法老阿烈', '火焰系傷害 +10%、暴擊傷害 +10%', '日冕齊射', f'<a class="sa-inline-cta" href="{P}build-planner/?pilot=pharaoh-blaze">配裝 →</a>'],
        ['賞金獵人', '能量系傷害 +10%、暴擊傷害 +10%', '光束聚焦', f'<a class="sa-inline-cta" href="{P}build-planner/?pilot=bounty-hunter">配裝 →</a>'],
    ]
    pilot_html = f'<p>配合 v1.7.0 推出的月度活動<strong>「雪境／雪地探險」</strong>（解鎖條件：<strong>伺服器開啟滿 31 天且通關主線第 20 章</strong>），推出全新戰機<strong>「夢魘」</strong>與三位新駕駛員（官方同批另預告酸系「浪漫大亨」）；完整常駐駕駛員（大師卡皮、王牌保鑣、吸血鬼伯爵、雪炮、浣熊特工）與全 10 架戰機 3 技能混搭攻略已獨立整理至 <a href="{ZPF}">噠噠戰機戰機與駕駛員完整專頁 →</a>：</p>' + table(['新駕駛員', '基礎屬性', '解鎖技能', '計算器'], pilot_rows)
    parts.append(('pilots-v170', 'v1.7.0 雪境探險新駕駛員與戰機速覽', pilot_html))

    eq_rows = [
        ['頭盔（S 級王牌飛行）', '核心優先', '修理包掉落率 +15%，每 40 秒獲得狂暴補給；紅品階狂暴結束觸發全畫面衝擊波'],
        ['戰甲（S 級王牌飛行）', '核心優先', 'HP 高於 50% 時減傷 +20%，受擊觸發防彈巨盾；黃品階擋彈 3 發增傷 +60%'],
        ['戰靴（S 級王牌飛行）', '核心優先', '提升修理包回血與暴擊回血，首次致命傷害回復 20% 血量並獲得 2 秒無敵'],
        ['項鍊（S 級王牌飛行員）', '進階輸出', '前 3 波全武器冷卻 -30%，低血量最高增傷 35%；黃品階受擊重置全武器冷卻'],
        ['手套（S 級王牌飛行）', '輸出補強', '對低血量敵人增傷 +30%，每 6 次攻擊大幅強化下一擊'],
    ]
    eq_html = (
        '<p>中後期彈幕密集、很難全程無傷，<strong>S 級生存向裝備（頭盔＋戰甲＋戰靴）</strong>的實用度遠高於純堆戰力。品質路線為<strong>白 → 綠 → 藍 → 紫（卓越）→ 金（史詩）→ 紅（傳說，S 裝可再升混沌）</strong>，所有裝備皆支援<strong>「100% 無損降級」</strong>隨時退還藍圖與墊材，且目前同系列穿滿沒有額外套裝加成，先集中升最強部位（金／紅裝）效益最高。</p>'
        + table(['裝備部位（S 級優先）', '推薦度', '核心效果整理'], eq_rows)
        + media_gallery([
            ('sa-gear-chest-rates.webp', '噠噠戰機裝備寶箱 5 套裝 25 部位實機總覽（S 級王牌飛行、遠程戰術、先鋒、過載能量、渦輪增壓）', False),
            ('sa-gear-sets-compare.webp', '全 5 套裝備手套與戰甲各品階詞條數值並排對照圖', False),
            ('sa-turbo-combat-panel.webp', '渦輪增壓頭盔實戰與冷卻縮減數值面板', False),
            ('sa-vanguard-combat-panel.webp', '先鋒頭盔實戰與限時護盾空投數值面板', False),
        ])
        + '<h3>S 裝未湊齊前的過渡選擇</h3><ul><li><strong>渦輪增壓（冷卻流）：</strong>主打技能回轉，手套具冷卻重置效果，速充項鍊降主力武器冷卻 -20%。</li><li><strong>過載能量（擊殺成長）：</strong>戰靴每擊殺 50 隻提升最大血量（上限 +25%）。</li><li><strong>先鋒（續航防禦）：</strong>戰靴每波結束回復 2.5% 血量，前期容錯高。</li><li><strong>遠程戰術（遠距增傷）：</strong>搭配速射機砲／飛彈，手套最高提供遠程增傷 +30%。</li></ul>'
    )
    parts.append(('equipment', '裝備推薦：S 級生存核心、紅裝無損降級與過渡搭配', eq_html))

    wing_rows = [
        ['雷霆之翼（Thunderwing／史詩）', '150% 屬性繼承（10星）', '向上展開能量力場，4 星減速、10 星追擊精英與首領，全僚機長期首選'],
        ['火焰加農（Cannon／史詩）', '150% 屬性繼承（10星）', '直線貫穿回旋重拳，7 星撞牆反彈、10 星烈焰拳暴擊點燃'],
        ['極速守衛／防禦環繞定位', '貼身攔截防線', '前期拓荒、容易被小怪包夾或想提高走位容錯時使用'],
        ['量子磁流炮／光束貫穿定位', '直線能量貫穿', '面對精英怪、首領或縱列編隊，想拉開距離集火時使用'],
    ]
    wing_html = (
        f'<p><strong>僚機怎麼解鎖與重置？</strong>主線推進至<strong>第 24 章第 10 波（或通關第 24 章）</strong>解鎖最多 2 個僚機槽位（裝備第 1 章、寶箱第 2 章、晶片第 12 章、部件第 20 章）。僚機支援<strong>隨時 100% 免費重置</strong>並退還所有升星與等級材料，全 7 台僚機星級技能表請看 <a href="{ZPF}#drones">全 7 台僚機詳細比較 →</a>。</p>'
        + table(['主流僚機', '定位／繼承上限', '戰鬥特性與適用情境'], wing_rows)
        + fig('sa-blitz-drones-combat.webp', '噠噠戰機實戰中左右雙僚機協助清理彈幕與酸液怪群')
    )
    parts.append(('wingman', '僚機解鎖條件與搭配選擇', wing_html))

    shop_rows = [
        ['鑽石', '優先留給每週特惠鑰匙包（2,100 鑽買 10 把，相當於 7 折）或高報酬活動（換 S 裝、戰機、星核）', '避免直接原價 3,000 鑽十連常駐箱'],
        ['星幣商店（位於商店／活動分頁）', '優先換完限購「星核」、開服 7 日「毒蠍」戰機與每週限定鑰匙，次選收藏品', '不要浪費在容易刷到的普通材料'],
        ['公會商店', '優先兌換隕石票、王牌鑰匙與晶片鑰匙（公會升至 Lv.7 另可領獵鷹號）', '每日穩定累積公會活躍度；退會後約有 4 小時冷卻（以遊戲內顯示為準）'],
        ['限時活動商店（釣魚／探寶）', '優先換取史詩僚機（雷霆之翼）、限定駕駛員與量子鑰匙', '活動代幣（魚券、紅石寶珠等）到期會清空，務必當期換完'],
    ]
    parts.append(('shop', '無課／小課資源與星幣商店兌換順序', table(['商店／貨幣', '優先兌換項目', '避坑提醒'], shop_rows)))

    strip = action_strip([
        (f'{P}build-planner/?preset=energy-blade-dodge', '光劍逆刃配裝計算器', '一鍵載入防彈幕續航配裝', True),
        (f'{P}weapons-equipment/?set=ace-flight#equipment', 'S 級王牌裝備詞條篩選', '查全部 25 晶片紅/混沌效果', False),
        (f'{ZPF}', '戰機、駕駛員與 7 僚機', '3 技能混搭與 150% 繼承', False),
        (f'{P}zh-hant/codes/', f'最新 {n_act} 組禮包碼', '一鍵複製＋兌換介面實圖', False),
        (f'{ZP}', '繁中新手開荒攻略', '章節解鎖與推圖排查', False),
    ], aria_label='武器與裝備快速行動')

    toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '</aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 繁中武器與裝備推薦</nav>'
        f'<header class="article-head" id="guide"><span class="tag">噠噠戰機 · 武器裝備</span><h1>噠噠戰機武器推薦、裝備搭配與僚機解鎖攻略</h1>'
        f'<p class="answer">局內集中主練 1～2 把武器衝單技能突破（推薦能量光劍「逆刃」、磁暴槍、冰凍鋸盤、速射機砲），並避開敵人抗性屬性；局外裝備以 S 級頭盔、戰甲、戰靴建立生存核心（支援 100% 無損降級）；僚機第 24 章解鎖且支援 100% 免費重置。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch {PATCH}</p>'
        f'<p><a href="{P}weapons-equipment/" lang="en">English Weapons &amp; Gear DB →</a> · <a href="{ZPF}">戰機、駕駛員與全 7 僚機 →</a> · <a href="{JW}" lang="ja">日本語：最強武器・最強装備 →</a></p>{strip}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + f'<section class="related"><h2>相關攻略</h2><a href="{P}build-planner/">互動配裝與屬性計算器（EN） →</a><a href="{ZPF}">戰機推薦、駕駛員與全 7 僚機 →</a><a href="{ZP}">噠噠戰機新手攻略 →</a><a href="{P}zh-hant/codes/">最新 {n_act} 組禮包碼 →</a></section></article>{toc}</div>'
    )
    return ZW, shell(ZW, '噠噠戰機武器與裝備推薦｜僚機解鎖與商店兌換攻略', '整理噠噠戰機（達達戰機）T0 開荒武器突破推薦、屬性相剋規則、S 級裝備與過渡搭配、僚機解鎖（極速守衛／量子磁流炮）與鑽石星幣兌換優先度。', body, lang='zh-Hant', content=True, fmt='other')


def make_pages(shell):
    return [beginner_zh(shell), weapons_zh(shell)]
