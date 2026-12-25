"""Hordes of Azeroth hub, install/comparison/troubleshooting/zh guides, and v0.6.4 gameplay databases."""
import re
from html import escape
from pathlib import Path

from guide_images import decorate
from hordes_guides import all_pages as new_guide_pages
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
P = '/hordes-of-azeroth/'
REPO = 'https://github.com/jonhaldors/hordes-of-azeroth'
RELEASE = REPO + '/releases'
CSS_VER = '20261225'
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def shell(route, title, description, content, zh=False, error=False, home=False, trust=False, fmt='', extra_js=None):
    nav = (
        f'<a href="{P}">Install</a>'
        f'<a href="{P}classes-and-builds/">Classes &amp; Builds</a>'
        f'<a href="{P}tier-list/">Tier List</a>'
        f'<a href="{P}talents-and-mastery/">Talents &amp; Mastery</a>'
        f'<a href="{P}install-troubleshooting/">Install help</a>'
    )
    fmt_attr = f' data-format="{escape(fmt, quote=True)}"' if fmt else ''
    js_tags = ''.join(f'<script defer src="{escape(src, quote=True)}"></script>' for src in (extra_js or []))
    return (
        f'''<!doctype html><html lang="{'zh-Hans' if zh else 'en'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(description, quote=True)}"><link rel="canonical" href="https://megabonk.org{route}"><meta property="og:title" content="{escape(title, quote=True)}"><meta property="og:description" content="{escape(description, quote=True)}"><meta property="og:url" content="https://megabonk.org{route}"><meta property="og:type" content="article"><meta property="og:image" content="https://megabonk.org/assets/hordes-of-azeroth/run-choice-1280.webp"><link rel="icon" href="/assets/hordes-of-azeroth/favicon.ico"><link rel="icon" type="image/svg+xml" href="/assets/hordes-of-azeroth/logo.svg"><link rel="apple-touch-icon" href="/assets/hordes-of-azeroth/apple-touch-icon.png"><link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/hordes-of-azeroth/theme.css?v={CSS_VER}">{'<link rel="stylesheet" href="/assets/hordes-of-azeroth/hub.css?v=' + CSS_VER + '">' if home else ''}{'<meta name="robots" content="noindex,follow">' if error else ('' if trust else AD)}{js_tags}</head><body class="hordes-theme guide-layout hordes-guide{' hz-hub' if home else ''}" data-v320="1"{fmt_attr}><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="{P}"><img src="/assets/hordes-of-azeroth/logo.svg" alt="" width="42" height="42"><span>Hordes of Azeroth<small>Install &amp; gameplay guide</small></span></a><nav class="desktop-nav" aria-label="Main navigation">{nav}</nav><details class="mobile-nav"><summary>Menu ☰</summary><nav class="mobile-links" aria-label="Mobile navigation">{nav}</nav></details></div></header><main class="wrap" id="main">{content}</main><footer class="footer"><div class="wrap footer-grid"><div><strong>Choose the right project. Keep the right progress.</strong><p>Unofficial fan guide by Megabonk.org. Hordes of Azeroth is a fan project by jonhaldors. Game artwork belongs to Blizzard Entertainment and its respective owners.</p><a href="/#more-games">More games &amp; guides →</a></div><nav aria-label="Site information"><a href="{P}about/">About</a><a href="{P}contact/">Contact</a><a href="/privacy-policy#hordes-of-azeroth">Privacy</a></nav></div></footer></body></html>'''
    )


def heading(title, answer, toc, zh=False, kicker='', updated=None):
    links = ''.join(f'<a href="#{ident}">{text}</a>' for ident, text in toc)
    if updated is None:
        updated = '2026年12月25日' if zh else '25 Dec 2026'
    meta = f'Megabonk.org · 更新于 {updated} · v0.6.4' if zh else f'Megabonk.org · Updated {updated} · v0.6.4'
    return f'<header class="article-head" id="guide"><p>{"Hordes of Azeroth · 中文入门" if zh else "Hordes of Azeroth · " + kicker}</p><h1>{title}</h1><div class="answer"><p>{answer}</p></div><p class="meta">{meta}</p></header><div class="article-layout"><aside class="toc"><strong>{"本页目录" if zh else "On this page"}</strong>{links}</aside><article class="prose">'


def table(headers, rows):
    return '<div class="table-wrap" tabindex="0" role="region" aria-label="' + escape(headers[0], quote=True) + '"><table><thead><tr>' + ''.join('<th>' + h + '</th>' for h in headers) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td data-label="{escape(headers[i], quote=True)}">' + cell + '</td>' for i, cell in enumerate(row)) + '</tr>' for row in rows) + '</tbody></table></div>'


def home():
    body = f'''<header class="hero" id="guide"><div><p class="eyebrow">LOCAL SURVIVORS-LIKE · UNOFFICIAL GUIDE</p><h1>Hordes of Azeroth</h1><p>Survive a Warcraft-inspired horde, choose upgrades and return to the Inn. Start with <strong>jonhaldors's project on GitHub</strong> and your own compatible WoW client files. The game runs on a server on your PC.</p><a class="launch" href="{RELEASE}" target="_blank" rel="noopener noreferrer">GitHub · author releases ↗</a><small>Windows 10/11 64-bit · Linux / Steam Deck beta<br>v0.6.4 · Solo &amp; up to 4-player co-op · Updated 25 Dec 2026</small></div><img src="/assets/hordes-of-azeroth/combat-1280.webp" srcset="/assets/hordes-of-azeroth/combat-800.webp 800w, /assets/hordes-of-azeroth/combat-1280.webp 1280w" sizes="(max-width:900px) calc(100vw - 36px), 560px" width="1280" height="720" alt="Hordes of Azeroth gameplay showing a hero using automatic spells against a crowd"></header><p class="meta">Early v0.1 gameplay frame.</p>
<div class="route-grid" id="start"><a class="route-card" href="#requirements"><h2>Prepare the right files</h2><p>Check the client build, language and separate folder before installing the launcher.</p></a><a class="route-card" id="choose" href="{P}vs-azeroth-survivors/"><h2>Choose between games</h2><p>Local installation or a browser session? Compare the setup, party and save decisions.</p></a><a class="route-card" id="help" href="{P}install-troubleshooting/"><h2>Find the failing stage</h2><p>Fix database startup, stopped updates, Fedora libraries and Mac / Wine issues.</p></a></div>
<div class="article-layout"><aside class="toc"><strong>On this page</strong><a href="#requirements">Requirements</a><a href="#install">Install</a><a href="#platforms">Platforms</a><a href="#co-op">Co-op</a><a href="#language">中文</a></aside><article class="prose">
<section id="requirements"><h2>Check the client before choosing a download</h2><p>You need your own <strong>World of Warcraft 1.12.1, build 5875, English enUS</strong> files in a copy dedicated to Hordes, plus about 3 GB of free disk space next to the game and current graphics drivers.</p><p>The launcher and the original WoW client are separate items. Hordes of Azeroth supplies its own open-source code and reads game assets from the 1.12.1 files you provide. Modern Classic or 1.14.2 installations do not replace build 5875.</p><p class="notice"><strong>Official download &amp; safety rule:</strong> <strong>hordes-of-azeroth.com is unaffiliated</strong> with jonhaldors. Download only from the official open-source {ext(RELEASE, 'GitHub Releases page')} and verify <code>HoALauncher.exe</code> with <code>Get-FileHash</code>—Windows SmartScreen flags new unsigned open-source binaries, so never download third-party repacks or "Android APK" bundles.</p></section>
<section id="install"><h2>From a dedicated folder to the launcher</h2><ol><li>Keep a separate copy of your compatible 1.12.1 client folder so existing servers and saves stay untouched.</li><li>Open {ext(RELEASE, 'GitHub Releases')} and download <strong>HoALauncher.exe</strong> (Windows) or <strong>HoALauncher-linux.tar.gz</strong> (Linux / Steam Deck).</li><li>Place the launcher beside <code>WoW.exe</code> in that dedicated folder (unpack the Linux archive there).</li><li>Start the launcher and press <strong>Install</strong>. If Windows SmartScreen appears, click <strong>More info → Run anyway</strong> after checking the GitHub SHA-256 hash.</li><li>Always launch via <strong>Play</strong> in the launcher thereafter. On Steam Deck, add <code>HoALauncher</code> to Steam as a non-Steam game.</li></ol><p>Monster paths download ready-made by default; if that fails, the launcher builds them locally using your chosen CPU core split. For database errors, stopped updates, or Vulkan crashes, use the <a href="{P}install-troubleshooting/">installation troubleshooting guide</a>. Want custom addons or HD models? See <a href="{P}addons-and-hd-packs/">Addons &amp; HD packs</a>.</p></section>
<section id="platforms"><h2>Choose the route your device actually has</h2>{table(['Device or goal','Supported route','Next step'],[['Windows 10/11 64-bit','Windows launcher + your own 1.12.1 enUS files','Follow the dedicated-folder steps above.'],['Linux / Steam Deck','Linux launcher (official beta)','Unpack beside <code>WoW.exe</code>; on Fedora 44 check the <code>libcrypt.so.1</code> note in <a href="'+P+'install-troubleshooting/#stage">Install help</a>.'],['Mac','Not officially supported','Check the <a href="'+P+'install-troubleshooting/#mac-wine">Mac / Wine notes</a> before attempting a workaround.'],['Android / iOS / browser','No official APK, mobile or browser build','Avoid unofficial APKs; try <a href="/azeroth-survivors/mobile/">Azeroth Survivors in a browser</a> instead (separate game and saves).']])}</section>
<section id="co-op"><h2>Solo, 4-player co-op &amp; Hardcore Mode</h2><p>Regular characters support <strong>solo play offline</strong> (once installed) and <strong>1–4 player self-hosted co-op</strong> from the character screen via the game browser or join code. Your character, gold, gear, and mastery travel with you and return home after the run.</p><p>In v0.6.4, <strong>Hardcore characters cannot join co-op yet</strong>. For router port forwarding (TCP 3725), ZeroTier/Tailscale setup, Hardcore death rules, and seasonal Mythic 40+ leaderboards, read the full <a href="{P}co-op-and-hardcore/">Co-op &amp; Hardcore guide</a>. Ready to pick a class or plan upgrades? Jump to the <a href="{P}tier-list/">v0.6.4 Tier List</a>, <a href="{P}classes-and-builds/">all 9 Class Builds</a>, or <a href="{P}talents-and-mastery/">Inn Upgrades &amp; 650 Mastery Nodes</a>.</p></section>
<section id="language"><h2>中文名称与入门</h2><p>游戏内已内置完整简体中文界面（v0.6.3+ 可在设置或输入 <code>.bonk lang zhCN</code> 切换），但底层客户端文件仍需 <strong>WoW 1.12.1 build 5875 enUS</strong>。请认准作者 <strong>jonhaldors</strong> 与仓库 <strong>hordes-of-azeroth</strong>，官方无安卓 APK 或网页版。<a href="{P}zh/getting-started/" lang="zh-Hans">查看中文入门、客户端要求与报错分流 →</a></p></section>
</article></div>'''
    return shell(P, 'Hordes of Azeroth Guide: Install, Platforms & Co-op', 'Find Hordes of Azeroth author downloads, check the WoW client requirement, choose a platform and compare games or troubleshoot installation errors.', body, home=True, fmt='platform')


def comparison():
    answer = 'Choose <strong>Azeroth Survivors</strong> for instant browser play or a standalone Windows download with no WoW files required. Choose <strong>Hordes of Azeroth</strong> if you already have a WoW 1.12.1 enUS client and want a local-server experience with all 9 classes, 32 Azeroth zones, Transmog, Hardcore Mode, and 1–4 player self-hosted co-op.'
    body = heading('Hordes of Azeroth vs Azeroth Survivors', answer, [('choose','Choose by session'),('setup','Installation'),('friends','Co-op & modes'),('saves','Saves & builds')], kicker='Compare')
    body += f'''<section id="choose"><h2>Start with the session you want</h2>{table(['Your situation','Best fit','Why'],[['You want instant browser play','<a href="/azeroth-survivors/play/">Azeroth Survivors</a>','Runs in WebGPU browsers with no external WoW client files required.'],['You already have WoW 1.12.1 enUS files','<a href="'+P+'#requirements">Hordes of Azeroth</a>','Full local 3D WoW client with 9 classes, 27 mastery trees, 32 zones, and raid Challenges.'],['You want 1–4 player self-hosted co-op','<a href="'+P+'co-op-and-hardcore/">Hordes of Azeroth (regular characters)</a>','Host directly on your PC via browser or join code; v0.6.4 Hardcore stays solo-only.'],['You heard about Azeroth Survivors Reborn','<a href="/azreborn/">Azeroth Survivors Reborn</a>','Separate community fork with its own 12-class browser build; not jonhaldors\'s WoW 1.12.1 launcher.'],['You are playing on a phone','<a href="/azeroth-survivors/mobile/">Azeroth Survivors</a>','Hordes of Azeroth has no native mobile APK or browser release.']])}</section>
<section id="setup"><h2>Separate the two installation jobs &amp; safety checks</h2><p><strong>Hordes of Azeroth</strong> uses jonhaldors's open-source launcher alongside your own enUS 1.12.1 build 5875 files. The launcher manages the local MariaDB database, server, custom <em>benilla</em> client, and updates. Windows 10/11 64-bit is supported; Linux and Steam Deck are in beta; Mac is unsupported. Always download directly from jonhaldors's GitHub Releases (not third-party mirrors) and verify the SHA-256 checksum if Windows SmartScreen warns on an unsigned binary.</p><p><strong>Azeroth Survivors</strong> runs directly at {ext('https://wow.aethus.pl/','wow.aethus.pl')} with a browser client and a standalone Windows archive. Use <a href="/azeroth-survivors/download-platforms/">its download and platform guide</a> for browser/WebGPU checks and Steam Deck setup.</p><p>The interface below shows Hordes of Azeroth's local run selector inside the Inn—verify which project you are playing before following any build or save tutorial.</p></section>
<section id="friends"><h2>Compare co-op, Hardcore &amp; content depth (v0.6.4)</h2><p><strong>Hordes of Azeroth v0.6.4</strong> supports up to 4 players in self-hosted co-op with individual loot-bag rarity rolls and shared Enchanter access, plus solo Hardcore/Ironman modes, 32 zones (including Molten Core, Zul'Gurub, and Ruins of Ahn'Qiraj), 2 Westfall hidden bosses (<a href="{P}hidden-bosses-and-secrets/">Hogger &amp; Old Murk-Eye</a>), and account-wide Transmog. See the <a href="{P}tier-list/">v0.6.4 Tier List</a>, <a href="{P}classes-and-builds/">Classes &amp; Builds</a>, and <a href="{P}talents-and-mastery/">Talents &amp; 650 Mastery Nodes</a> for full lists.</p><p><strong>Azeroth Survivors</strong> maintains its own separate <a href="/azeroth-survivors/co-op/">co-op lobby system</a>, classes, and progression. Characters, lobbies, and saves do not transfer between Hordes of Azeroth, Azeroth Survivors, or Azeroth Survivors Reborn.</p></section>
<section id="saves"><h2>Keep game progress and build plans with their project</h2><ol><li><strong>Keep dedicated folders:</strong> Hordes stores characters in a local database inside its game folder and saves automatic pre-update backups in <code>HordesOfAzeroth\\backups</code> (retaining the 3 newest). See <a href="{P}addons-and-hd-packs/#saves">Addons &amp; Save Sync</a> before moving PCs.</li><li><strong>Use Azeroth Survivors's export route separately:</strong> Follow <a href="/azeroth-survivors/save-backup/">the Azeroth Survivors backup guide</a> for browser/local exports.</li><li><strong>Match build tools to the right game:</strong> Talents, Darkmoon Cards, and Glyphs in Hordes of Azeroth follow their own ruleset—use our <a href="{P}darkmoon-cards-and-glyphs/">Hordes Cards &amp; Glyphs database</a> rather than Azeroth Survivors planners.</li></ol></section>
</article></div>'''
    return shell(P+'vs-azeroth-survivors/', 'Hordes of Azeroth vs Azeroth Survivors: Which to Choose?', 'Compare Hordes of Azeroth and Azeroth Survivors by browser or local setup, client requirements, co-op, devices and separate game saves.', body, fmt='entry')


def troubleshooting():
    answer = 'Match the <strong>exact failing stage</strong> first and back up <code>HordesOfAzeroth\\backups</code> before changing files. For Windows database failures, restart Windows and verify your 1.12.1 enUS folder; on Fedora 44 Linux, install <code>libcrypt.so.1</code>; if Vulkan hangs on launch, let v0.6.4 auto-switch to DirectX 12.'
    body = heading('Hordes of Azeroth installation troubleshooting', answer, [('stage','Find the stage'),('database','Database & Linux'),('updates','Updates & Vulkan'),('mac-wine','Mac / Wine'),('known-bugs','Known v0.6.4 bugs'),('report','Send a bug report')], kicker='Install help', updated='4 Dec 2026')
    body += f'''<section id="stage"><h2>Match the error before changing files</h2>{table(['Message or symptom','Immediate check','Next step'],[['Missing or wrong client files','Confirm <strong>WoW 1.12.1 build 5875 enUS</strong> in a dedicated folder','Check <a href="'+P+'#requirements">client requirements</a>; 1.14.2 / Classic will not work.'],['Windows SmartScreen / antivirus warning','Unsigned new launcher binary','Click <strong>More info → Run anyway</strong>; verify SHA-256 via <code>Get-FileHash HoALauncher.exe</code> against the release page.'],['Database could not start / MariaDB error','Close launcher &amp; tray icon, restart Windows','Follow the <a href="#database">Database checks</a> below and keep your backups intact.'],['Fedora 44 Linux: <code>libcrypt.so.1</code> missing','<code>mariadbd</code> needs legacy libcrypt','Install <code>libxcrypt-compat</code> via your package manager so MariaDB can initialize.'],['Game hangs on launch (Vulkan)','Wait up to 60 seconds on v0.6.4','The v0.6.4 launcher automatically restarts the game on <strong>DirectX 12</strong> and saves that setting.'],['Slow or stalled download','Do not force-close mid-extract','v0.6.4 automatically retries stalled downloads, resumes where it left off, and switches to the download mirror.'],['Mac / Wine DLL or MariaDB error','Mac is officially unsupported','Review the <a href="#mac-wine">Mac / Wine limitations</a> below.']])}</section>
<section id="database"><h2>Fix database startup &amp; Linux library errors</h2><ol><li><strong>Preserve your data first:</strong> Close the game and launcher (including the system tray icon) and copy <code>HordesOfAzeroth\\backups</code> to a safe folder before making changes.</li><li><strong>Restart Windows after a failed install or power cut:</strong> A clean restart clears stale database locks and lingering MariaDB processes. Version 0.6.4 also fixed a common issue where the server failed to start after an unexpected PC shutdown mid-game.</li><li><strong>Verify free disk space:</strong> Keep at least <strong>3 GB free</strong> next to the game folder. Earlier builds misreported a full disk as a connection error (fixed in v0.6.4).</li><li><strong>Check folder path &amp; drive:</strong> Ensure you are using a dedicated 1.12.1 enUS folder without restricted permissions. Moving the folder to another drive has helped in some cases when permissions or path locks interfered, though it is not a universal fix.</li><li><strong>Fedora 44 / modern Linux distros:</strong> If Linux install fails because <code>mariadbd</code> cannot find <code>libcrypt.so.1</code>, install your distro's compatibility package (for example <code>sudo dnf install libxcrypt-compat</code> on Fedora) and re-run Install.</li></ol></section>
<section id="updates"><h2>Stalled updates, Vulkan fallback &amp; older fixes</h2><ul><li><strong>Automatic retry &amp; mirror switch (v0.6.4):</strong> If a patch download stalls, the launcher retries automatically, resumes from where it stopped even after closing, and falls back to the download mirror.</li><li><strong>Vulkan to DirectX 12 fallback:</strong> If the client fails to open within one minute on Vulkan, v0.6.4 restarts it using DirectX 12 and remembers that choice for future launches.</li><li><strong>Already fixed in v0.6.2+:</strong> Character-creation errors from v0.6.0 and the Chinese Run Master font crash were fixed in v0.6.2 / v0.6.2 Hotfix 1—update through the launcher to v0.6.4 before troubleshooting old symptoms.</li><li><strong>Moving or syncing saves across PCs:</strong> Always close the launcher completely before copying or syncing your game folder so MariaDB files do not corrupt. See <a href="{P}addons-and-hd-packs/#saves">Saves &amp; sync</a>.</li></ul></section>
<section id="mac-wine"><h2>Mac / Wine current status</h2><p><strong>macOS is not officially supported</strong> by Hordes of Azeroth. Attempts to run the Windows build under Wine on Apple Silicon commonly hit three distinct roadblocks: MariaDB failing to read setup stdin, missing ICU DLLs preventing the database from starting, and InnoDB failing to create temporary files while the launcher rewrites its config.</p><p>If you want to play on a Mac without maintaining a custom Wine/MariaDB setup, use Windows/Linux/Steam Deck for Hordes or try <a href="/azeroth-survivors/play/">Azeroth Survivors in a browser</a>.</p></section>
<section id="known-bugs"><h2>Known v0.6.4 gameplay bugs to work around</h2><ul><li><strong>Co-op Boss Glyph drops:</strong> Only the run host can pick up Glyphs dropped by bosses; guest players see the drop but cannot interact with it. Let the host loot boss Glyphs.</li><li><strong>Arcane Mage Blink:</strong> Casting Blink as an Arcane Mage can clip through terrain into the void on certain maps—avoid Blink in tight terrain until patched.</li><li><strong>Paladin Exorcism crit reset:</strong> Exorcism (and its evolutions) currently fails to reset cooldown on critical strikes in v0.6.4.</li><li><strong>Mythic 1 stage 2–3 crashes / GetBillingPlan / 590D4D6E:</strong> Export your launcher logs immediately after a crash and attach the ZIP to an issue report so the developer can trace the build state.</li></ul></section>
<section id="report"><h2>How to send a useful bug report</h2><ol><li>Note your launcher version (v0.6.4), operating system, and whether the issue happened on first install, update, or mid-run.</li><li>In the launcher, click <strong>Report a bug</strong> or <strong>··· → Save logs to the desktop</strong> to generate a diagnostic ZIP.</li><li>Attach the ZIP on {ext(REPO+'/issues','GitHub Issues')} or post it in <code>#bug-reports</code> on the {ext('https://discord.gg/zpYfsqh6Dn','official Discord')}.</li></ol></section>
</article></div>'''
    return shell(P+'install-troubleshooting/', 'Hordes of Azeroth Install Errors: Checks & Reported Fixes', 'Find Hordes of Azeroth installation checks for database startup, stopped updates and Mac Wine reports, with version limits and the right log-report route.', body, fmt='other')


def chinese():
    answer = '认准作者 <strong>jonhaldors</strong> 与仓库 <strong>hordes-of-azeroth</strong>，准备一份专用的 <strong>WoW 1.12.1（build 5875）英文 enUS 客户端</strong>，从作者 GitHub Releases 下载启动器放到 <code>WoW.exe</code> 旁点击 Install。游戏自 v0.6.3 起已<strong>内置完整简体中文界面</strong>，进游戏后在设置或聊天框输入 <code>.bonk lang zhCN</code> 即可切换。'
    body = heading('Hordes of Azeroth 中文入门与客户端选择', answer, [('identity','先认游戏'),('client','客户端与中文设置'),('install','安装顺序'),('gameplay','职业与玩法指南'),('help','报错与求助')], True)
    body += f'''<section id="identity"><h2>先用作者与仓库辨认游戏</h2><p>中文玩家常称之为“艾泽拉斯之潮”或“魔兽幸存者”。请认准作者 <strong>jonhaldors</strong> 的开源仓库 <strong>hordes-of-azeroth</strong>：它是在本机运行客户端与本地服务器的魔兽 1.12.1 幸存者同人游戏，支持 9 大职业、27 棵专精树、自动施法进化、1–4 人自建主机联机与硬核模式。</p><p class="notice"><strong>防踩坑提示：</strong>作者明确声明 <strong>hordes-of-azeroth.com 与其无关</strong>，目前官方最新版本为 <strong>v0.6.4</strong>，且<strong>没有官方安卓 APK 或网页版</strong>。启动器请仅从 {ext(RELEASE,'GitHub 官方 Releases 页面')} 下载并核对 SHA-256，不要下载来路不明的第三方整合包。</p><p>如果你想直接在浏览器开玩另一款魔兽幸存者，可查看 <a href="{P}vs-azeroth-survivors/">Hordes of Azeroth 与 Azeroth Survivors 对比</a>。</p></section>
<section id="client"><h2>底层客户端要求 vs 游戏内简体中文</h2>{table(['检查项','当前要求 (v0.6.4)','操作说明'],[['客户端版本','WoW 1.12.1，build 5875','不能用 1.14.2 或现代怀旧服客户端替代。'],['客户端数据语言','English（enUS）','底层文件必须用英文 enUS；不要直接拿其他地区客户端硬装。'],['游戏内中文界面','<strong>官方内置简体中文 (zhCN)</strong>','v0.6.3 Hotfix 1 起已实装全量中文。在 Options 选项切换，或聊天框输入 <code>.bonk lang zhCN</code> 即时生效，无需重登。'],['独立文件夹','单独复制一份专用目录','启动器会在目录内写入本地服务器、插件与补丁，切勿与其他私服混用。'],['操作系统','Windows 10/11 64位；Linux / Steam Deck (beta)','暂不支持 macOS、Android 或 iOS。']])}</section>
<section id="install"><h2>五步完成安装与启动</h2><ol><li>准备好专用的 <strong>WoW 1.12.1 (5875) enUS</strong> 文件夹，确保旁边留有至少 <strong>3 GB</strong> 可用硬盘空间。</li><li>前往 {ext(RELEASE,'GitHub 官方 Releases')}，Windows 下载 <strong>HoALauncher.exe</strong>，Linux / Steam Deck 下载 <strong>HoALauncher-linux.tar.gz</strong>。</li><li>把启动器放到 <code>WoW.exe</code> 同一目录下（Linux 版先解压到该目录）。</li><li>运行启动器点击 <strong>Install</strong>。如弹出 Windows SmartScreen 拦截，点<strong>更多信息 → 仍要运行</strong>（可用 <code>Get-FileHash HoALauncher.exe</code> 核对官方 SHA-256）。</li><li>以后每次都通过启动器点 <strong>Play</strong> 启动游戏。Steam Deck 玩家按说明将 <code>HoALauncher</code> 添加为非 Steam 游戏即可。</li></ol><p>单人模式安装完成后支持离线游玩；常规角色支持最多 4 人自建主机联机，但 v0.6.4 的硬核（Hardcore）角色暂不支持联机。</p></section>
<section id="gameplay"><h2>进游戏后的实用玩法指南</h2><ul><li><a href="{P}tier-list/">v0.6.4 全 9 职业强度排行（Tier List）</a>：单人开荒、大秘境冲层、硬核保命与 4 人联机分梯队推荐。</li><li><a href="{P}classes-and-builds/">全 9 职业完整构筑与 315 技能筛选库</a>：覆盖圣骑士、术士、战士、猎人、法师、牧师、萨满、盗贼、德鲁伊开荒方案。</li><li><a href="{P}talents-and-mastery/">27 项旅店金币升级、24 项赛格暗月天赋与 650 专精节点库</a>：查清额外技能槽（Mythic 5）、被动槽（Mythic 10）与 +140% 金币暗月挑战。</li><li><a href="{P}hidden-bosses-and-secrets/">西部荒野隐藏 Boss 攻略（霍格与老瞎眼）</a>：15% 刷新率、可疑灌木丛/篝火触发方式与 5 暗月奖券任务。</li><li><a href="{P}darkmoon-cards-and-glyphs/">46 张暗月卡牌、32 个雕文（含 5 个负面效果）与 15 词条筛选库</a>。</li><li><a href="{P}addons-and-hd-packs/">插件与高清模型包安装路径</a>：插件必须放 <code>benilla-config\\AddOns</code>（不是 <code>Interface\\AddOns</code>）。</li><li><a href="{P}co-op-and-hardcore/">联机开房（TCP 3725 / ZeroTier）、硬核模式与排行榜规则</a>。</li><li><a href="{P}zones-and-transmog/">32 张地图/团本、大秘境小号解锁与 7 件战袍幻化掉落</a>。</li></ul></section>
<section id="help"><h2>常见报错与求助方式</h2><p>遇到数据库启动失败、下载卡住、Vulkan 启动黑屏或 Fedora 缺少 <code>libcrypt.so.1</code>，请先查阅 <a href="{P}install-troubleshooting/">安装故障排查指南</a>。修改任何文件前，先备份 <code>HordesOfAzeroth\\backups</code> 目录。</p><p>提交 Bug 时，请点击启动器的 <strong>Report a bug</strong> 或 <strong>··· → Save logs to the desktop</strong> 导出日志压缩包，附上系统与版本号提交至 {ext(REPO+'/issues','GitHub 问题区')}。</p></section>
</article></div>'''
    return shell(P+'zh/getting-started/', 'Hordes of Azeroth 中文入门与客户端下载选择', '核对 Hordes of Azeroth 作者入口、WoW 1.12.1 enUS 客户端条件、Windows 与 Linux 启动器、安装顺序、合作限制和常见报错求助路径。', body, zh=True, fmt='platform')


def build():
    pages = [
        (P, home()),
        (P + 'vs-azeroth-survivors/', comparison()),
        (P + 'install-troubleshooting/', troubleshooting()),
        (P + 'zh/getting-started/', chinese()),
    ] + new_guide_pages(shell)
    for route, html in pages:
        file = ROOT / route.lstrip('/') / 'index.html'
        file.parent.mkdir(parents=True, exist_ok=True)
        html = decorate(route, html)
        if route == P:
            from hordes_design import adapt
            html = adapt(html)
        write_html(file, html, encoding='utf8')
    write_html(
        ROOT / 'hordes-of-azeroth/404.html',
        shell(
            P + '404',
            'Page not found | Hordes of Azeroth',
            'Find the Hordes installation guide and help.',
            f'<article class="legal" id="guide"><h1>Page not found</h1><p><a href="{P}">Return to Hordes of Azeroth</a> or <a href="{P}install-troubleshooting/">find installation help</a>.</p></article>',
            error=True,
            trust=True,
        ),
        encoding='utf8',
    )
    file = ROOT / 'privacy-policy.html'
    raw_bytes = file.read_bytes()
    eol = '\r\n' if b'\r\n' in raw_bytes else '\n'
    html = raw_bytes.decode('utf8')
    notice = (
        '<h2 id="hordes-of-azeroth">Hordes of Azeroth guides</h2>'
        '<p>Updated 25 December 2026. These guides use local screenshots, read-only in-browser table filters '
        '(zero network calls or browser storage), and link externally to GitHub and the author-linked Discord. '
        'Opening a link connects you to that destination and its services. The guides do not load or install '
        'the game, receive player logs or host game saves. Ordinary guide pages inherit this site\'s current '
        'NitroPay advertising and site-wide Umami analytics services described above. Cloudflare provides '
        'hosting and may automatically add Web Analytics or performance measurement to pages, including error responses.</p>'
    )
    pat = re.compile(r'<h2 id="hordes-of-azeroth">Hordes of Azeroth guides</h2><p>.*?</p>', re.S)
    if pat.search(html):
        new_html, n = pat.subn(notice, html, count=1)
        if n != 1:
            raise RuntimeError('Failed to update #hordes-of-azeroth notice in privacy-policy.html')
        if new_html != html:
            file.write_bytes(new_html.replace('\r\n', '\n').replace('\n', eol).encode('utf8'))
    else:
        marker = '</main>' if '</main>' in html else '</body>'
        if marker not in html:
            raise RuntimeError('Missing closing marker in privacy-policy.html')
        new_html = html.replace(marker, notice + marker, 1)
        file.write_bytes(new_html.replace('\r\n', '\n').replace('\n', eol).encode('utf8'))
    print(f'Built {len(pages)} Hordes content pages and scoped404.')
    finish()


def finish():
    """Trust pages, then nav / breadcrumbs / related / footer / registries from the page manifest (02 §2.6)."""
    import subprocess
    import sys
    from hordes_trust import build as build_trust
    build_trust()
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'hordes-of-azeroth', '--sync-dates'], check=True)
    from game_seo import edit as seo_edit
    for fp in (ROOT / 'hordes-of-azeroth').rglob('index.html'):
        t = fp.read_text(encoding='utf8')
        n = seo_edit(fp, t)
        if n != t:
            fp.write_text(n, encoding='utf8', newline='\n')


if __name__ == '__main__':
    build()
