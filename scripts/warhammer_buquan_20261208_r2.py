"""Warhammer Survivors buquan batch R2 (2026-12-08).

Creates 2 new guides driven by rising Trends queries:
- /warhammer-survivors/achievements/        (51 achievements / PS5 trophy guide, Secondary Strikes, low-level Majoris)
- /warhammer-survivors/zh/beginners-guide/  (Simplified Chinese full beginner & progression guide)

Updates 5 existing pages (preserving existing title, description, H1, canonical):
- /warhammer-survivors/bosses/              (Mortarion strategy, 15:00 Majoris & Plague Furnace, Gloomspite Gitz faction)
- /warhammer-survivors/items/               (Armoury vs Bit Box Seal exclusion, Suffocating Gravetide & Corruption)
- /warhammer-survivors/evolutions/          (Fusil-Cannon Juntar Bernskyn Lv60 trigger, Whirlwind Battery & Secondary Strikes)
- /warhammer-survivors/enhancements/        (40K & AoS Gold Farm routes, Seal & Corruption meta upgrades)
- /warhammer-survivors/                     (Updates/DLC roadmap 2026-2027, Nexus Mods, cheats/Mod APK boundary, ZH entry)
"""
from html import escape
from pathlib import Path
import re

from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
A = '/assets/warhammer-survivors/'
UPDATED = '8 December 2026'
VERSION = 'Steam v2.1.9'

EXTRA_CSS = (
    '<style>'
    '.wh-callout{background:var(--plate,#17191c);border-left:3px solid var(--brass,#c99a45);padding:14px 16px;margin:16px 0}'
    '.wh-callout strong{color:var(--parch,#f2e8d5)}'
    '.wh-tag{display:inline-block;font-size:11px;letter-spacing:.08em;padding:2px 6px;border:1px solid;margin-left:6px;vertical-align:middle}'
    '.wh-40k{color:#e07a6a;border-color:#7b2b22}.wh-aos{color:#8ec5e0;border-color:#2c5a70}.wh-both{color:#d8c48a;border-color:#7d6938}'
    '</style>'
)


def ext(url, label):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


# ---------------------------------------------------------------------------
# New Page 1: /warhammer-survivors/achievements/
# ---------------------------------------------------------------------------
TROPHY_ROWS = [
    ('Warhammer Survivor', 'Both', 'Platinum / 100% completion',
     'Unlock all 50 other base-game achievements/trophies across Warhammer 40,000 and Age of Sigmar. Do not use Secrets incantation codes before finishing natural unlocks.'),
    ('Glorious Pixel Vomit', 'Both', 'Hold 6 evolved weapons at once',
     'Fill all 6 weapon slots with evolvable weapons and matching companion passives, max them, and open post-10:00 elite/boss chests until all 6 are evolved simultaneously.'),
    ('Parade Ready (Paint Pots)', 'Both', 'Collect Paint Pot milestones',
     'Rotate champions early. Several Paint Pots (such as Abaddon Black, Leadbelcher and Mephiston Red) require 10,000 kills with specific classes, weapons or status effects.'),
    ('Da Beast of Armour-Geddem', '40K', 'Defeat Ghazghkull Thraka',
     'Survive to 25:00 on Ork Stronghold with Bale Eye (Power Klaw + max Da Lucky Stikk). Unlock Da Lucky Stikk by bringing Auspex to Ork Stronghold to find Makari.'),
    ('Lord Magnate / Captain of the Aelsling', 'AoS', 'Buy trade agreements on stages',
     'Establish merchant trade agreements with Brokk Grungsson and Drekki Flynt across stages; these also double as your best Age of Sigmar gold-farming multiplier.'),
    ('Spear of the Faithful (20 Secondary Strikes)', '40K', 'In-game weapon unlock objective',
     'Play Celestian Sacresant Aveline Aboyé and alternate opposite vertical movement keys (Up/Down) right as the spear thrust animation begins to chain 20 secondary strikes in one run.'),
    ('Low-Level Majoris Boss Kill (≤ Lv 20)', 'Both', 'Tarot XIV — The Young Warrior',
     'Defeat a 15:00 Majoris stage boss (such as Carnifex or Plague Furnace) at level 20 or lower. Boss HP scales with your level—turn off Corruption/Bait, avoid stray XP gems and scale one high-DPS weapon like Nuln Oil.'),
    ('Single-Weapon Purity Seals (5–25 min)', 'Both', 'Unlocks Seal enhancement ranks',
     'Survive 5, 10, 15, 20 and 25 minutes holding strictly one weapon (passives and evolving that single weapon are safe; picking up any second weapon voids the attempt).'),
    ('Have 5 Distinct Followers', 'Both', 'Unlocks Figure Case passive',
     'Hold 5 separate weapons that each display a character portrait icon on the level-up screen in one run. Extra Cadian guardsmen from leveling Lasgun do not count.'),
]


def achievements_body():
    rows = ''.join(
        f'<tr><td><strong>{escape(name)}</strong></td><td>{escape(uni)}</td><td>{escape(req)}</td><td>{escape(tip)}</td></tr>'
        for name, uni, req, tip in TROPHY_ROWS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · ACHIEVEMENTS &amp; TROPHIES</p>
<h1>Warhammer Survivors achievements &amp; trophy guide: 51 trophies and hard objectives</h1>
<div class="answer"><p><strong>Warhammer Survivors has 51 base achievements/trophies (50 tasks plus the Warhammer Survivor Platinum/mastery trophy), taking roughly 40–50 hours across both 40K and Age of Sigmar.</strong> Do <em>not</em> enter <a href="/warhammer-survivors/secrets/">Secrets incantation codes</a> on a trophy save until you finish natural unlocks—codes can skip rescue triggers or block achievement flags.</p></div>
<p class="byline">Megabonk.org editors · Updated {UPDATED} · {VERSION}</p></header>
<nav class="toc" aria-label="On this page"><a href="#roadmap">4-phase roadmap</a><a href="#hard-trophies">Hard trophies &amp; objectives</a><a href="#secondary-strikes">Secondary Strikes &amp; Majoris</a><a href="#warnings">Missable &amp; bug warnings</a></nav>
<div class="article-layout"><article class="prose">
<section id="roadmap"><h2>4-phase Platinum &amp; 100% achievement roadmap</h2>
<ol>
<li><strong>Phase 1 — Unlock maps, rescues and scanners (Hours 1–10):</strong> Push stage level thresholds (20 → 40 → 50 → 60) in both universes, grab the <strong>Signum Array</strong> (Ork Stronghold), <strong>Auspex</strong> (Desert Wasteland) and <strong>Arcanoscope</strong> (Gnarlwood), and rescue trapped champions marked with <strong>?</strong> on the pause map. Check <a href="/warhammer-survivors/maps/">all maps &amp; stage unlocks</a>.</li>
<li><strong>Phase 2 — Build meta stats and cross-universe Bonus Ranks (Hours 10–20):</strong> Spend coins in <a href="/warhammer-survivors/enhancements/">Enhancements</a> (Attacks, Save, Strength, Aura, Tithe) across both 40K and Age of Sigmar to unlock Bonus Ranks, and complete single-weapon runs to unlock <strong>Seal</strong> ranks.</li>
<li><strong>Phase 3 — Extremis bosses, Mortarion and Nagash (Hours 20–35):</strong> Bring each boss’s required counter evolution to 25:00 (<a href="/warhammer-survivors/bosses/">all 6 Extremis bosses</a>), then clear <strong>Perils of the Warp</strong> (Mortarion) and <strong>Necropolis</strong> (Nagash).</li>
<li><strong>Phase 4 — Cleanup (Hours 35–50):</strong> Finish <strong>Glorious Pixel Vomit</strong> (6 evolved weapons at once), remaining 10,000-kill <strong>Paint Pot</strong> milestones (<a href="/warhammer-survivors/characters/#paint">Paint Pot list</a>), and trade agreement runs.</li>
</ol>
<figure style="max-width:839px;margin:20px auto"><img src="{A}objectives.webp" width="839" height="472" alt="Warhammer Survivors Objectives screen tracking unlocked weapons, passives and milestones" loading="lazy" decoding="async"></figure>
</section>
<section id="hard-trophies"><h2>Notable trophies &amp; tricky unlock objectives</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Hard achievements and tricky objectives table, scroll horizontally"><table><thead><tr><th>Trophy / Objective</th><th>Universe</th><th>Requirement</th><th>Fastest reliable method</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>
<section id="secondary-strikes"><h2>Two most-searched mechanics: Secondary Strikes &amp; Low-Level Majoris</h2>
<h3>How to perform 20 Secondary Strikes (Spear of the Faithful)</h3>
<p>To unlock <strong>Spear of the Faithful</strong> in Warhammer 40,000, play as <strong>Celestian Sacresant Aveline Aboyé</strong> and land <strong>20 secondary strikes in a single run</strong>. Right as the spear begins its thrust animation, tap the <strong>opposite vertical direction</strong> (alternate Up and Down inputs cleanly). Chaining opposite vertical taps triggers rapid follow-up thrusts and finishes the 20-strike objective within the first few minutes.</p>
<h3>How to defeat a Majoris boss at Level 20 or lower</h3>
<p><strong>Majoris bosses</strong> are the heavy stage bosses that arrive at the <strong>15:00 mark</strong> (such as Carnifex on 40K stages or Plague Furnace on Age of Sigmar stages). Because Majoris boss HP scales directly with your character level, reaching level 40 makes the fight harder rather than easier. To unlock <em>XIV — The Young Warrior</em> cleanly:</p>
<ul>
<li>Turn off <strong>Corruption</strong> and <strong>Bait</strong> modifiers before starting so enemy density stays manageable.</li>
<li>Dodge around XP gems once your primary weapon (such as <strong>Nuln Oil</strong> or an early high-DPS starter) hits enough damage to clear elites, staying strictly at <strong>level 20 or below</strong> until 15:00.</li>
<li>See the <a href="/warhammer-survivors/bosses/#majoris">Majoris &amp; Plague Furnace boss section</a> for spawn maps and timing.</li>
</ul>
</section>
<section id="warnings"><h2>Missable &amp; achievement bug warnings</h2>
<div class="wh-callout"><p><strong>Do not use Secrets incantation codes on your trophy save.</strong> Community reports confirm that using unlock codes in the <a href="/warhammer-survivors/secrets/">Secrets menu</a> can flag a profile or bypass rescue/unlock achievement triggers on Steam, Xbox and PS5, forcing a fresh save to recover missing trophies.</p></div>
<ul>
<li><strong>Bit Box registration rule:</strong> Finishing an Objective unlocks an item into the drop pool, but collection milestones require picking it up once during a run (<a href="/warhammer-survivors/items/#armoury-seal">Armoury &amp; Bit Box rules</a>).</li>
<li><strong>5 Followers Lasgun trap:</strong> Leveling Lasgun spawns extra Cadian troopers that do not count as distinct followers; follow our <a href="/warhammer-survivors/followers/">5 followers Figure Case checklist</a>.</li>
<li><strong>No cross-save trophies yet:</strong> Demo saves do not transfer, and only Xbox Play Anywhere shares progress across Xbox and Microsoft PC (<a href="/warhammer-survivors/cross-save/">cross-save guide</a>).</li>
</ul>
<p>Looking for a Chinese overview? Read our <a href="/warhammer-survivors/zh/beginners-guide/">简体中文完整入门攻略 →</a></p>
</section>
<p><a href="#guide">Back to top ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# New Page 2: /warhammer-survivors/zh/beginners-guide/
# ---------------------------------------------------------------------------
ZH_EVO_ROWS = [
    ('Chainsword（链锯剑）', 'Tape Measure（卷尺）', 'Eviscerator Chainsword', '40K · 新手最容易成型，生存1分钟解锁卷尺'),
    ('Boltgun（爆弹枪）', 'Dice Cube（骰子块）', 'Heavy Bolter', '40K · v2.1.8加入辅助瞄准，中后期远程主力'),
    ('Lasgun（激光枪）', 'Gauntlet（护手，默认解锁）', 'Meltagun', '40K · 高爆发打首领激光，同时算1名随从'),
    ('Shield of Faith（信仰之盾）', "Bugman's Tankard（酒杯）", "Emperor's Wrath", '40K · 最强防御光环，2名随从解锁酒杯'),
    ('Whirlwind Battery（旋风炮台）', 'Liquid Green Stuff（绿补土）', 'Orbital Bombardment', '40K · 后期全屏轰炸，需Tor Garadon生存10分钟解锁'),
    ('Tempest Axes（暴风战斧）', 'Sabaton（战靴）', 'Whirlwind Axes', 'AoS · 初始角色Neave自带，第一局即可进化'),
    ('Grandblade（巨剑）', 'Tape Measure（卷尺）', 'Celestial Greatsword', 'AoS · 西格玛时代清怪天花板'),
    ('Nuln Oil（努尔恩油）', 'Hourglass（沙漏）', 'Mordant Earth', '双宇宙通用 · 生存10分钟解锁沙漏，强力控场'),
]


def zh_guide_body():
    rows = ''.join(
        f'<tr><td><strong>{escape(w)}</strong></td><td>{escape(p)}</td><td><strong>{escape(e)}</strong></td><td>{escape(n)}</td></tr>'
        for w, p, e, n in ZH_EVO_ROWS
    )
    return f'''<header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · 简体中文攻略</p>
<h1>《战锤幸存者》Warhammer Survivors 完整中文入门与进阶攻略</h1>
<div class="answer"><p><strong>上手第一小时只需记住三件事：40K 与西格玛时代（AoS）进度分开计算；第一笔金币优先点满强化里的 Attacks（+1 投射物）与 Save（减伤）；武器满级 + 持有对应被动 + 开启 10 分钟后的精英/首领宝箱即可进化。</strong>下文汇总中英对照进化表、最强开荒角色、强化升级顺序与隐藏遗物路线，方便你直接对照英文菜单操作。</p></div>
<p class="byline">Megabonk.org 编辑部 · 核对日期 2026年12月8日 · Steam v2.1.9</p></header>
<nav class="toc" aria-label="本页目录"><a href="#universes">双宇宙机制</a><a href="#start">首小时开荒与角色</a><a href="#evolutions">中英对照进化速查</a><a href="#enhancements">强化顺序与跨宇宙奖励</a><a href="#bosses-relics">首领、遗物与地图</a><a href="#platforms">联机、存档与平台</a></nav>
<div class="article-layout"><article class="prose">
<section id="universes"><h2>一、双宇宙机制：40K 与 Age of Sigmar 分开解锁</h2>
<p>游戏包含 <strong>Warhammer 40,000（战锤40K）</strong> 与 <strong>Age of Sigmar（西格玛时代，简称 AoS）</strong> 两个独立宇宙。角色、地图、目标任务（Objectives）、秘密菜单（Secrets）以及多数被动道具的解锁条件均<strong>各自独立</strong>，不能跨宇宙混用角色。</p>
<ul>
<li><strong>地图解锁靠等级，不靠通关时间：</strong>在当前地图达到指定角色等级（依次为 20 → 40 → 50 → 60 级）即可解锁下一张图，即便之后阵亡也算完成。完整地图表见 <a href="/warhammer-survivors/maps/">Maps &amp; stage unlocks（英文全图表）</a>。</li>
<li><strong>先拿地图扫描遗物：</strong>40K 的 <strong>Auspex</strong>（Desert Wasteland）与 AoS 的 <strong>Arcanoscope</strong>（Gnarlwood）能在暂停地图上标出全部隐藏被动与遗物位置，务必尽早拿取。</li>
</ul>
</section>
<section id="start"><h2>二、首小时开荒路线与最强起步角色</h2>
<ol>
<li><strong>40K 首推：Sister Superior Amalia Novena（400 金币）</strong>——每升 10 级增加 10% 攻击范围，并解锁顶级防御武器 Shield of Faith，配合链锯剑（Chainsword）+ 卷尺（Tape Measure）极易清屏。预算只有 200 金币时选 <strong>Brother Luca Amasius</strong>（爆弹枪在 v2.1.8 新增辅助瞄准，开荒手感极佳）。</li>
<li><strong>AoS 首推：Neave Blacktalon（默认解锁）</strong>——开局自带暴风战斧（Tempest Axes），搭配生存 1 分钟即解锁的战靴（Sabaton）就能在第一局直接进化 Whirlwind Axes。</li>
<li><strong>避坑提示（10 分钟宝箱规则）：</strong>10 分钟之前掉落在地上的精英宝箱通常无法触发武器进化；武器满级后，请开启 <strong>10:00 之后新掉落的精英/首领宝箱</strong>。</li>
</ol>
<figure style="max-width:556px;margin:20px auto"><img src="{A}evo/chest-evolution.webp" width="556" height="488" alt="战锤幸存者开启首领宝箱触发武器进化界面截图" loading="lazy" decoding="async"></figure>
<p>查看全 40 名角色解锁条件：<a href="/warhammer-survivors/characters/">All champions &amp; unlocks</a>；查看完整武器/角色强度排行：<a href="/warhammer-survivors/tier-list/">Weapon &amp; champion tier list</a>。</p>
</section>
<section id="evolutions"><h2>三、高频武器进化中英对照速查表</h2>
<p>大多数武器只需<strong>武器满级 + 被动 1 级</strong>即可进化，仅有少数后期强力武器（如 Tactical Rock、Da Lucky Stikk、Null Pendant 对应配方）要求被动也升至满级。完整 38 组可筛选配方请直接打开 <a href="/warhammer-survivors/evolutions/">All 38 weapon evolutions</a>。</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="中英对照武器进化速查表，可横向滚动"><table><thead><tr><th>基础武器</th><th>配对被动</th><th>进化形态</th><th>宇宙与上手提示</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>
<section id="enhancements"><h2>四、永久强化（Enhancements）升级顺序与 Bonus Ranks</h2>
<p>大厅中的 <strong>Enhancements</strong> 支持随时 <strong>免费 100% 退款（Refund All）</strong>，建议按以下三阶段加点：</p>
<ul>
<li><strong>第一阶段（破开 5 分钟尸潮墙）：</strong>先点 <strong>Save</strong>（低价固定减伤）并攒金币买 <strong>Attacks</strong>（+1 投射物，1级即让前期输出翻倍）。</li>
<li><strong>第二阶段（拉高发育与金币收益）：</strong>主升 <strong>Strength</strong>（伤害）、<strong>Aura</strong>（拾取范围，前期比直接点经验加成升级更快）与 <strong>Tithe</strong>（金币加成）。</li>
<li><strong>第三阶段（挑战 25 分钟首领）：</strong>补满 <strong>Redeployment</strong>（复活次数）、<strong>Reroll</strong>（重随防卡进化）、<strong>Reload</strong>（攻速）与 <strong>Seal</strong>（单武器生存 5–25 分钟解锁，可在 Bit Box 屏蔽最多 5 个不需要的武器/被动）。</li>
</ul>
<div class="wh-callout"><p><strong>跨宇宙 Bonus Ranks 技巧：</strong>当你在 40K 点满某项强化的全部常规等级时，AoS 侧的同一属性会自动解锁额外的 <strong>Bonus Rank（奖励等级）</strong>，反之亦然！交替推进两个宇宙可突破单边属性上限。详见 <a href="/warhammer-survivors/enhancements/">Enhancements &amp; Gold Farm 指南</a>。</p></div>
</section>
<section id="bosses-relics"><h2>五、25 分钟 Extremis 首领、莫塔里安与秘密代码</h2>
<ul>
<li><strong>25 分钟 Extremis 首领机制：</strong>6 名 Extremis 首领（如 Norn Emissary、Great Unclean One、Ghazghkull Thraka）在 25:00 登场，且<strong>只吃各自对应的唯一克制进化武器伤害</strong>。进图前务必先查 <a href="/warhammer-survivors/bosses/">Extremis &amp; Mortarion 首领攻略</a>。</li>
<li><strong>15 分钟 Majoris 首领与莫塔里安：</strong>15:00 刷新的 Majoris 首领（含 Plague Furnace 瘟疫熔炉）血量随玩家等级成长；最终 40K 首领 <strong>Mortarion（莫塔里安）</strong>在 20 级触发血条且禁用武器进化，推荐用带追踪/后向输出武器向下直线放风筝。</li>
<li><strong>秘密咒语（Secrets）与成就警告：</strong>在 40K 拿 The Book of Tzeentch、在 AoS 拿 Eye of Tzeentch 后可开启 Secrets 菜单输入咒语（详见 <a href="/warhammer-survivors/secrets/">完整咒语代码表</a>）。<strong>警告：</strong>想拿 Steam/PS5 白金奖杯的玩家切勿提前用咒语解锁角色，否则可能锁成就（详见 <a href="/warhammer-survivors/achievements/">51 项成就与奖杯攻略</a>）。</li>
</ul>
</section>
<section id="platforms"><h2>六、联机、跨平台存档与全平台现状</h2>
<ul>
<li><strong>是否支持联机/合作：</strong>目前为<strong>纯单人游戏</strong>，屏幕上跟随你的士兵属于 Squad Followers（随从系统），不是双人联机（详见 <a href="/warhammer-survivors/co-op/">Co-op 说明</a>）。</li>
<li><strong>存档互通：</strong>试玩版（Demo）存档<strong>不继承</strong>至正式版；目前仅 Xbox Play Anywhere（Xbox 主机 ↔ 微软商店 PC）支持跨端同步，官方路线图计划在 2027 年 1 月补丁中上线更广泛的跨平台存档（详见 <a href="/warhammer-survivors/cross-save/">Cross-save 指南</a>）。</li>
<li><strong>平台与价格：</strong>Steam / Xbox（含 Game Pass）/ PS5 / Switch 1 &amp; 2 / iOS / Google Play 均已覆盖或排期，PC 定价 $7.99。请勿下载来路不明的第三方修改版 Mod APK，以免账号或设备受损。返回英文总索引：<a href="/warhammer-survivors/">Warhammer Survivors Guide &amp; Wiki →</a></li>
</ul>
</section>
<p><a href="#guide">返回顶部 ↑</a></p></article></div>'''


# ---------------------------------------------------------------------------
# Updates to 5 existing pages (preserving title, description, H1, canonical)
# ---------------------------------------------------------------------------
def update_bosses():
    path = ROOT / 'warhammer-survivors/bosses/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="majoris"' in html:
        return

    new_special = (
        '<section id="special"><h2>How to beat Mortarion (Perils of the Warp) &amp; Nagash</h2>'
        '<p>Defeating all three 40K Extremis bosses opens <strong>Perils of the Warp</strong> (<strong>Mortarion</strong>, 30-minute stage). '
        'Defeating all three Age of Sigmar Extremis bosses opens <strong>Necropolis</strong> (<strong>Nagash</strong>; beating him unlocks the <a href="/warhammer-survivors/items/#null-pendant">Null Pendant</a> passive). Both bosses are immune to stun and Instant Kill.</p>'
        '<h3>How to beat Mortarion</h3>'
        '<ul>'
        '<li><strong>Core trap — evolutions are disabled &amp; boss bar starts at level 20:</strong> Unlike regular stages, you cannot evolve weapons during Mortarion’s phase, and his scythe (<em>Silence</em>) can rapidly strip your Redeployments. Build around strong base weapons and survival passives rather than waiting for an evolution spike.</li>'
        '<li><strong>Best champions:</strong> <strong>Saint Celestine</strong> (mobility plus built-in extra Redeployments), <strong>Balphamus</strong> or <strong>Guardsman</strong> setups that reach level 20 safely.</li>'
        '<li><strong>Best kiting weapons &amp; passives:</strong> Pick weapons that hit behind you or auto-track while running—<strong>Flamer</strong>, <strong>Lasgun</strong>, <strong>Chainsword</strong> and <strong>Nuln Oil</strong>. Stack <strong>Sabaton</strong> (movement speed) and use <strong>Seal</strong> to trim filler passives.</li>'
        '<li><strong>Movement rule:</strong> Kite in a steady vertical line (running straight down the screen avoids his scythe hitbox far more reliably than zig-zagging left and right). Never pause to chase XP gems when Mortarion is close—treat the fight as a patient endurance kite.</li>'
        '</ul></section>'
        '<section id="majoris"><h2>Majoris bosses &amp; Plague Furnace (15:00 spawns)</h2>'
        '<p><strong>Majoris bosses</strong> are the heavy mid-run stage bosses that spawn at the <strong>15:00 mark</strong>—such as <strong>Carnifex</strong> on 40K maps and <strong>Plague Furnace</strong> on Age of Sigmar stages like <strong>The Twin-Tailed City</strong>. Defeating a stage’s 15:00 Majoris boss is the standard milestone that unlocks that map’s <strong>\'Eavy Metal</strong> mode (and several champion objectives require killing Plague Furnace).</p>'
        '<ul>'
        '<li><strong>Why players search "Majoris boss":</strong> Unlocking Tarot card <em>XIV — The Young Warrior</em> requires defeating a Majoris boss at <strong>Level 20 or lower</strong>. Because Majoris HP scales with your character level, turn off Corruption and Bait, avoid picking up extra XP gems once your single carry weapon (such as Nuln Oil) is online, and burst the 15:00 boss before leveling past 20.</li>'
        '</ul></section>'
        '<section id="gloomspite"><h2>Gloomspite Gitz enemy faction (Age of Sigmar)</h2>'
        '<p><strong>Gloomspite Gitz</strong> are a core Age of Sigmar enemy faction—comprising <strong>Grots, Squigs and Troggoths</strong>—featured heavily on <strong>Skrappa Spill</strong> and <strong>Gnarlwood</strong>, culminating in the Extremis boss <strong>Trugg the Troggoth King</strong> at 25:00.</p>'
        '<ul>'
        '<li><strong>Key progression milestones:</strong> Defeating <strong>100,000 Gloomspite Gitz</strong> total is a milestone unlock for the <strong>Banish</strong> enhancement, and several AoS champions/Paint Pots require Gloomspite kills. Run Skrappa Spill or Gnarlwood with sweeping AoE evolutions (Celestial Greatsword, Whirlwind Axes) to farm kills quickly.</li>'
        '</ul></section>'
    )
    html = re.sub(r'<section id="special">.*?</section>', new_special, html, count=1, flags=re.S)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#list">All 6 Extremis bosses</a><a href="#how">How fights work</a><a href="#tips">Boss tips</a><a href="#special">Mortarion &amp; Nagash</a><a href="#majoris">Majoris &amp; Plague Furnace</a><a href="#gloomspite">Gloomspite Gitz</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', f'Updated {UPDATED} · {VERSION}', html, count=1)
    write_html(path, html, encoding='utf8')


def update_items():
    path = ROOT / 'warhammer-survivors/items/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="armoury-seal"' in html:
        return

    extra = (
        '<section id="armoury-seal"><h2>Armoury guide, Bit Box &amp; Seal exclusion mechanic</h2>'
        '<p>Two menus manage your item collection in Warhammer Survivors:</p>'
        '<ul>'
        '<li><strong>Armoury:</strong> Tracks every unlocked weapon, passive item and weapon evolution recipe across 40K and Age of Sigmar so you can check missing slots before starting a run.</li>'
        '<li><strong>Bit Box &amp; Seal mechanic:</strong> Once you unlock <strong>Seal</strong> ranks in Enhancements, open the <strong>Bit Box</strong> to blacklist up to <strong>5 unwanted weapons or passive items</strong> so they stop clogging your level-up choices.</li>'
        '<li><strong>How to unlock Seal ranks:</strong> Survive <strong>5 minutes</strong> in a mission using strictly a single weapon (your starting weapon; passives are allowed) to unlock the first Seal rank, then hit <strong>10, 15, 20 and 25 minutes</strong> single-weapon milestones for additional ranks. See <a href="/warhammer-survivors/tips/#tricky-objectives">Purity Seal single-weapon tips</a>.</li>'
        '</ul>'
        '<p><strong>Quick check on high-search passives:</strong> <strong>Da Lucky Stikk</strong> requires bringing the <strong>Auspex</strong> relic into <strong>Ork Stronghold</strong> to locate <strong>Makari</strong>; <strong>Null Pendant</strong> unlocks by defeating <strong>Nagash</strong> on Necropolis; <strong>Tactical Rock</strong> is hidden on Imperial Shipyard (40K with Auspex) and Bloodwind Spoil (AoS with Arcanoscope); <strong>Gauntlet</strong> is unlocked by default in both universes.</p>'
        '</section>'
        '<section id="pickups"><h2>Notable pickups &amp; mechanics: Suffocating Gravetide &amp; Corruption</h2>'
        '<ul>'
        '<li><strong>Suffocating Gravetide (AoS Endless Spell pickup):</strong> Appears as a glowing green skull pickup during Age of Sigmar runs once unlocked through account milestones (such as dying 30 times / related Endless Spell progression). Picking it up unleashes a rolling wave of spectral dead from the top of the screen that inflicts <strong>Stunned</strong> and <strong>Battle Shocked</strong>, freezing enemies and forcing them to flee.</li>'
        '<li><strong>Corruption mechanic:</strong> An Enhancement and run-time modifier that increases enemy speed, health, quantity and spawn frequency (+5% per Enhancement rank, up to +50%, plus Tarot/stage effects). While it makes waves more dangerous, higher enemy density feeds faster XP and coin scaling—turn it <strong>on</strong> for <a href="/warhammer-survivors/enhancements/#gold-farm">gold farming</a> and <strong>off</strong> when attempting low-level Majoris kills.</li>'
        '</ul></section>'
    )
    html = html.replace('<p><a href="#guide">Back to top', extra + '<p><a href="#guide">Back to top', 1)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#passives">All passive items</a><a href="#relics">Key relics</a><a href="#rules">Unlock &amp; Bit Box rules</a><a href="#armoury-seal">Armoury &amp; Seal</a><a href="#pickups">Gravetide &amp; Corruption</a></nav>',
        html, count=1, flags=re.S,
    )
    write_html(path, html, encoding='utf8')


def update_evolutions():
    path = ROOT / 'warhammer-survivors/evolutions/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="special-evolutions"' in html:
        return

    extra = (
        '<section id="special-evolutions"><h2>Special evolution triggers &amp; weapon unlocks</h2>'
        '<p>Most recipes follow the standard max-weapon + companion + post-10:00 chest rule, but three high-search weapons have extra prerequisites:</p>'
        '<ul>'
        '<li><strong>Fusil-Cannon → Long-Fusil (Age of Sigmar):</strong> Unlock the <strong>Amberbone</strong> relic on Gnarlwood/Gloomwald, play as <strong>Juntar Bernskyn</strong> (who starts with Fusil-Cannon), hold <strong>Tactical Rock</strong> during the run, and reach <strong>Level 60</strong> with Juntar Bernskyn to trigger the transformation into the sniper Long-Fusil.</li>'
        '<li><strong>Whirlwind Battery → Orbital Bombardment (40K):</strong> First unlock <strong>Captain Tor Garadon</strong> by defeating <strong>10,000 total enemies</strong>, then survive <strong>10 minutes</strong> with Tor Garadon to add Whirlwind Battery to your general weapon pool. Evolve it at rank 8 with <strong>Liquid Green Stuff</strong> (the old demo used Tape Measure; full release uses Liquid Green Stuff).</li>'
        '<li><strong>Spear of the Faithful → Thorn of the White Rose (40K):</strong> To unlock Spear of the Faithful first, play <strong>Celestian Sacresant Aveline Aboyé</strong> and perform <strong>20 Secondary Strikes</strong> in one run by alternating Up/Down movement inputs right as the spear thrust begins. Full details on our <a href="/warhammer-survivors/achievements/#secondary-strikes">achievements &amp; Secondary Strikes guide</a>.</li>'
        '</ul></section>'
        '<section id="free-update-1-weapons"><h2>Free Update 1: 5 new base weapons &amp; 5 evolutions (9 December 2026)</h2>'
        '<p>Free Update 1 added 10 weapons (5 standard + 5 evolutions) alongside 4 new champions. Hover each weapon on the level-up screen to confirm its exact companion passive in game:</p>'
        '<div class="table-wrap" tabindex="0" role="region" aria-label="Free Update 1 weapons and evolutions"><table><thead><tr><th>Base weapon</th><th>Evolution</th><th>Champion / Notes</th></tr></thead><tbody>'
        '<tr><td><strong>Condemnor</strong></td><td><strong>Vortex Grenade</strong></td><td>Inquisitor Greyfax (40K)</td></tr>'
        '<tr><td><strong>Narthecium</strong></td><td><strong>Vivispectrum</strong></td><td>Brother Vesparin (40K) — protects from damage and heals</td></tr>'
        '<tr><td><strong>War-Iron</strong></td><td><strong>Runic Power</strong></td><td>Lugash (AoS) — vertical strikes above and below</td></tr>'
        '<tr><td><strong>Heartseeker Bow</strong></td><td><strong>Blood Arrows</strong></td><td>Kyrae (AoS) — charges while stationary</td></tr>'
        '<tr><td><strong>Battle Horn</strong></td><td><strong>Banner of Apotheosis</strong></td><td>Musical support weapon added in Free Update 1</td></tr>'
        '</tbody></table></div></section>'
    )
    html = html.replace('<section id="next">', extra + '<section id="next">', 1)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#recipes">All 38 recipes</a><a href="#sequence">How to evolve</a><a href="#version">Old demo changes</a><a href="#weapon-checks">Unlock checks</a><a href="#special-evolutions">Special triggers</a><a href="#free-update-1-weapons">Free Update 1</a><a href="#next">Next task</a></nav>',
        html, count=1, flags=re.S,
    )
    html = re.sub(r'Updated [0-9]+ [A-Za-z]+ 2026 · [^<]+', 'Updated 10 December 2026 · Free Update 1', html, count=1)
    write_html(path, html, encoding='utf8')


def update_enhancements():
    path = ROOT / 'warhammer-survivors/enhancements/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="gold-farm"' in html:
        return

    extra = (
        '<section id="gold-farm"><h2>Best Gold Farm routes (40K &amp; Age of Sigmar)</h2>'
        '<p>Maxing late Enhancements and Bonus Ranks takes tens of thousands of coins. Once you have unlocked <strong>Tithe</strong> and <strong>Golden Demon</strong>, use these proven farming setups:</p>'
        '<ul>'
        '<li><strong>Warhammer 40,000 AFK / corner farm:</strong> Pick <strong>Technoarcheologist Daedalosus</strong> (his trait converts XP drops into coin drops) on <strong>Gallowdark</strong> or <strong>Hobby Table</strong>. Pair high-density screen wipes (<em>Mordant Earth</em>, <em>Sustained Fire Dice</em>, <em>Benediction of Fury</em>) with spawn-boosting Tarot cards (<em>The Fool</em>, <em>Tides of the Warp</em>) and <strong>Corruption</strong> ranks, then hold a corner once your build is online.</li>'
        '<li><strong>Age of Sigmar trade-agreement farm:</strong> Pick <strong>Drekki Flynt</strong> (economy scaling) or <strong>Celestant-Prime</strong> (safer survival) on dense stages like <strong>The Great Parch</strong>. Purchase merchant <strong>Trade Agreements</strong> early and stack spawn modifiers such as <em>Glimmerlust</em> and <em>Collectathon</em> while evolving fast clear weapons (<em>Celestial Greatsword</em>, <em>Whirlwind Axes</em>).</li>'
        '<li><strong>Seal &amp; Corruption tip:</strong> Unlock <strong>Seal</strong> ranks (via <a href="/warhammer-survivors/tips/#tricky-objectives">single-weapon runs</a>) to blacklist low-value items in your Bit Box, and toggle <strong>Corruption</strong> (+5% enemy speed/HP/quantity per rank) on during farm runs to multiply drop density.</li>'
        '</ul></section>'
    )
    html = html.replace('<p><a href="#guide">Back to top', extra + '<p><a href="#guide">Back to top', 1)
    html = re.sub(
        r'<nav class="toc"[^>]*>.*?</nav>',
        '<nav class="toc" aria-label="On this page"><a href="#order">Best upgrade order</a><a href="#bonus-ranks">Bonus Ranks</a><a href="#table">All core enhancements</a><a href="#gold-farm">Gold Farm routes</a></nav>',
        html, count=1, flags=re.S,
    )
    write_html(path, html, encoding='utf8')


def update_hub():
    path = ROOT / 'warhammer-survivors/index.html'
    html = path.read_text(encoding='utf8')
    if 'id="updates-mods"' in html:
        return

    extra = (
        '<section class="band" id="updates-mods"><div class="band-head"><h2>Updates, DLC roadmap, mods &amp; cheats</h2>'
        '<p>Post-launch schedule checked 16 December 2026 (Hotfix v3.0.2 on Steam).</p></div>'
        '<div class="realms">'
        '<div class="realm k40"><h3>Free Update 1, Hotfix v3.0.2 &amp; DLC roadmap</h3>'
        '<p><strong>Free Update 1 launched on 9 December 2026</strong> across platforms with 4 new champions (Brother Vesparin, Inquisitor Greyfax, Kyrae, Lugash) and 10 new weapons (5 base + 5 evolutions). <strong>Hotfix v3.0.2 went live on Steam on 15 December 2026</strong> (console and mobile follow after platform certification), adding Gallowdark enemy events, pause-menu map panning and character descriptions, a new rescue icon replacing the map ?, Paint Pot progress bars, self-destructing miniboss chests, left/right Chainsword targeting, and fixes for Max Mahon’s +1% Strength/level, Marneus Calgar’s extra Chainsword, Valius’s Paint Pot count, Bale Eye crashes, out-of-bounds chests, the 30-minute Perils of the Warp softlock, and mobile tap-and-release level-ups. Beyond December: January 2027 QoL/cross-save patches, a Q1 2027 content drop and a Q2 2027+ expansion.</p>'
        '<p>Looking for Chinese? Read our <a href="/warhammer-survivors/zh/beginners-guide/">简体中文完整入门攻略 →</a></p></div>'
        '<div class="realm aos"><h3>Mods, cheats &amp; Mod APK safety</h3>'
        '<p>PC players can browse community utility mods (such as in-game mod option menus) on Nexus Mods; verify version compatibility after each hotfix. '
        'For built-in unlock shortcuts, use the official <a href="/warhammer-survivors/secrets/">Secrets incantation codes</a> instead of third-party trainers—note that codes can disable <a href="/warhammer-survivors/achievements/">achievements/trophies</a>. '
        'On Android, install only via official Google Play; third-party "Mod APK" downloads carry malware and save-loss risks.</p></div>'
        '</div></section>'
    )
    html = html.replace('<section class="band help-section" id="faq">', extra + '<section class="band help-section" id="faq">', 1)
    html = html.replace('Updated 7 December 2026', f'Updated {UPDATED}', 1)
    write_html(path, html, encoding='utf8')


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
NEW_PAGES = [
    ('achievements', 'en',
     'Warhammer Survivors Achievements & Trophy Guide (51 Trophies)',
     'Complete Warhammer Survivors achievements and PS5 trophy guide: 4-phase roadmap, Secondary Strikes trick, low-level Majoris boss kill, Glorious Pixel Vomit and incantation warning.',
     'other', achievements_body),
    ('zh/beginners-guide', 'zh-Hans',
     'Warhammer Survivors 中文攻略：新手入门、武器进化与强化顺序',
     '《战锤幸存者》Warhammer Survivors 完整简体中文攻略：40K与西格玛时代双宇宙区别、首小时最强角色、中英对照武器进化表、强化加点顺序与首领打法。',
     'other', zh_guide_body),
]


def build():
    # 1. Update 5 existing pages
    update_bosses()
    update_items()
    update_evolutions()
    update_enhancements()
    update_hub()

    # 2. Build 2 new pages using tips/index.html shell
    template = (ROOT / 'warhammer-survivors/tips/index.html').read_text(encoding='utf8')
    head0, rest = template.split('<main id="main"', 1)
    footer = '<footer' + rest.split('<footer', 1)[1]

    for slug, lang, title, desc, fmt, body_fn in NEW_PAGES:
        route = f'/warhammer-survivors/{slug}/'
        head = re.sub(r'<html lang="[^"]+"', f'<html lang="{lang}"', head0, count=1)
        head = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', head)
        head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + desc, head)
        for prop, val in (('title', title), ('description', desc), ('url', 'https://megabonk.org' + route)):
            head = re.sub(r'(<meta property="og:' + prop + r'" content=")[^"]*', lambda m: m[1] + val, head)
        head = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + 'https://megabonk.org' + route, head)
        head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', '', head, flags=re.S)
        head = re.sub(r'<script defer src="/assets/yt-embed\.js"></script>|<link rel="stylesheet" href="/assets/yt-embed\.css[^"]*">\n?', '', head)
        head = head.replace('</head>', EXTRA_CSS + '</head>', 1)
        head = re.sub(r'<body[^>]*>', f'<body data-v321="1" data-format="{fmt}" class="guide-layout wh-theme wh-guide">', head, count=1)
        path = ROOT / 'warhammer-survivors' / slug / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        write_html(path, head + '<main id="main" class="wrap">' + body_fn() + '</main>' + footer, encoding='utf8')


if __name__ == '__main__':
    build()
