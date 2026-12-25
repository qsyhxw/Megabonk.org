"""2026-12-25 Azeroth Survivors content completion:
- UPDATE /azeroth-survivors/mobile/ (Dedicated iOS/iPhone/iPad Safari WebGPU guide: iOS 26 default vs iOS 17-18 feature flags, WebKit note, landscape/Home Screen/controller setup, anti-reload graphics preset; rewrite Android/Winlator comparison cleanly without Reddit username attribution or v3.19 evidence-limit boilerplate)
- UPDATE /azeroth-survivors/zh-hant/play/ (Patch 0.148.0 sync, natural Traditional Chinese aliases 魔獸世界倖存者 / 艾澤拉斯倖存者網頁, Original vs Reborn & mobile/iOS comparison table, starter class & guide shortcuts, remove Nov 5 hedges)
"""
import re
from azeroth_survivors_content import a, ext, para, steps, table


def _keep_refs(old_text):
    return ''.join(re.findall(r'\{\{s:\w+\}\}', old_text))


def _replace_required(text, old, new, label):
    if old not in text:
        raise RuntimeError(f'azeroth_buquan_1225: expected marker not found ({label})')
    return text.replace(old, new, 1)


def apply_buquan_1225(pages):
    seen = set()

    for d in pages:
        slug = d['slug']

        if slug == 'mobile/':
            seen.add(slug)
            orig_answer_refs = _keep_refs(d['answer'])
            d['answer'] = (
                '<strong>There is no official iOS App Store app or Android APK for Azeroth Survivors.</strong> '
                'On iPhone and iPad, open <strong>wow.aethus.pl</strong> directly in Safari (WebGPU is enabled by default in <strong>iOS 26 / Safari 26</strong>; '
                'earlier iOS 17–18 builds require enabling Safari’s WebGPU feature flag). '
                'On Android, use updated Chrome or Edge in landscape mode, and export your <code>.sav</code> file before switching devices.'
                + orig_answer_refs
            )
            d['review_note'] = 'Updated 25 December 2026 · Patch 0.148.0'

            # Preserve existing per-section ref markers so data/azeroth-editorial.json source ordering stays intact.
            refs_by_pid = {pid: _keep_refs(body) for pid, _, body in d['parts']}

            mobile_matrix = (
                'mobile-matrix',
                'iOS, Android & handheld support at a glance (Patch 0.148.0)',
                table(
                    ['Device / platform', 'Official app / APK?', 'Best way to play', 'Key requirement'],
                    [
                        [
                            '<strong>iPhone &amp; iPad (iOS / iPadOS)</strong>',
                            'No App Store app',
                            'Open <strong>wow.aethus.pl</strong> in Safari, rotate to landscape, and tap <strong>Fullscreen</strong> (or Share → Add to Home Screen).',
                            '<strong>iOS 26 / Safari 26</strong> enables WebGPU by default; on iOS 17–18 enable Safari Feature Flags → WebGPU. Lower-RAM devices need reduced graphics.'
                        ],
                        [
                            '<strong>Android phone / tablet</strong>',
                            'No official APK (avoid third-party APKs)',
                            'Open <strong>wow.aethus.pl</strong> directly in updated Chrome or Edge, rotate to landscape, and tap <strong>Fullscreen</strong>.',
                            'Hardware WebGPU adapter + enough free RAM for initial world data.'
                        ],
                        [
                            '<strong>Steam Deck / Linux handheld</strong>',
                            'Uses Windows archive via Proton',
                            'Extract Aethus’s Windows archive in Desktop Mode, add as non-Steam game with Proton Experimental; set <code>WGPU_BACKEND=vulkan %command%</code> if it crashes on launch.',
                            a('download-platforms/#deck', 'Full Steam Deck setup')
                        ],
                        [
                            '<strong>Cross-device saves</strong>',
                            'No automatic cloud sync',
                            'Use <strong>Options → Saves → Export Save</strong> before switching devices; importing replaces progress on the destination.',
                            a('save-backup/', 'Save backup guide')
                        ],
                    ]
                ) + para(
                    '<strong>Low FPS or browser reloads on phone/tablet?</strong> Open <strong>Options → Graphics</strong>, set <strong>Main Menu Background</strong> to <em>Black</em>, '
                    'enable <strong>No Spell Effects</strong>, and lower <strong>Render Scale</strong> below 100%.'
                ) + refs_by_pid.get('mobile-matrix', '')
            )

            ios_section = (
                'ios-iphone-ipad',
                'How to play Azeroth Survivors on iOS (iPhone & iPad)',
                para(
                    'Aethus does not publish an iOS App Store app or TestFlight build for Azeroth Survivors—skip lookalike store listings and play directly at <strong>wow.aethus.pl</strong> in Safari.'
                ) + steps([
                    '<strong>Check your iOS / Safari WebGPU status:</strong> Apple’s <strong>iOS 26 / iPadOS 26 (Safari 26)</strong> turns WebGPU on by default. If you are on <strong>iOS 17 or iOS 18</strong>, open <strong>Settings → Apps → Safari → Advanced → Feature Flags</strong> (or <em>Settings → Safari → Advanced → Feature Flags</em>), turn on <strong>WebGPU</strong>, and fully relaunch Safari.',
                    '<strong>Use Safari instead of chasing other iOS browsers:</strong> Outside the EU, Chrome, Edge, and Firefox on iOS use Apple’s WebKit engine underneath, so updating iOS and Safari fixes WebGPU errors more reliably than switching browsers.',
                    '<strong>Launch in landscape with maximum screen space:</strong> Open ' + ext('https://wow.aethus.pl/', 'wow.aethus.pl') + ', wait for the initial world-data download counter to finish without refreshing repeatedly, rotate horizontally, and tap the in-game <strong>Fullscreen</strong> toggle (or Safari’s <strong>Share → Add to Home Screen</strong> to trim browser bars).',
                    '<strong>Pair a controller or keyboard for harder tiers:</strong> Because the client is built around desktop movement and gamepad menus rather than a native mobile thumbstick, connecting a Bluetooth controller (Xbox, DualSense, or MFi gamepad) and tuning <strong>Options → Gamepad</strong>—or using an iPad keyboard—gives much tighter dodging on Heroic waves and Onyxia’s Lair.',
                    '<strong>Stop Safari memory reloads:</strong> Close heavy background apps, then set <strong>Options → Graphics → Main Menu Background: Black</strong>, turn on <strong>No Spell Effects</strong>, and drop <strong>Render Scale</strong> to 70%–80% before starting dense zones.'
                ]) + para(
                    'If Safari still shows <code>This browser has no WebGPU</code> after updating, your device or OS build does not expose a compatible WebGPU adapter—keep your progress on PC or check ' + a('troubleshooting/', 'WebGPU loading fixes')
                )
            )

            android_routes = (
                'route',
                'Android routes: mobile browser vs. Winlator',
                para(
                    'Start with the browser version first—it needs zero setup and keeps you on the latest Patch 0.148.0 client. Only test a Windows compatibility layer such as Winlator if your Android browser lacks WebGPU or stalls on heavy waves:'
                ) + table(
                    ['Android route', 'How it runs', 'Best use & trade-off'],
                    [
                        [
                            '<strong>Chrome / Edge browser (Recommended first)</strong>',
                            'Runs the official WebGPU web build at <strong>wow.aethus.pl</strong>.',
                            'Fastest start, automatic patch updates, no sideloading risk; relies on your phone’s WebGPU driver and free RAM.'
                        ],
                        [
                            '<strong>Windows build via Winlator (Advanced fallback)</strong>',
                            'Runs Aethus’s Windows archive inside a local Android compatibility container.',
                            'Requires manual container/driver tuning and touch overlay mapping; container settings vary heavily by Snapdragon/Adreno vs. Mali GPU.'
                        ],
                    ]
                ) + refs_by_pid.get('route', '')
            )

            triage_section = (
                'winlator-triage',
                'Fix common mobile & Winlator startup issues',
                para(
                    'Match your exact failure symptom before changing graphics drivers or clearing browser storage:'
                ) + table(
                    ['Symptom', 'Likely cause', 'What to do next'],
                    [
                        [
                            '<strong>Browser says “no WebGPU”</strong>',
                            'Outdated OS/browser or disabled WebGPU adapter.',
                            'Update iOS/Safari (or Chrome/Edge on Android); on iOS 17–18 enable Safari’s WebGPU feature flag. Desktop-only Chrome flags do not apply to phones.'
                        ],
                        [
                            '<strong>Safari or Chrome reloads mid-run</strong>',
                            'Mobile tab hit memory limit during dense waves.',
                            'Enable <strong>No Spell Effects</strong>, set <strong>Main Menu Background</strong> to <em>Black</em>, lower <strong>Render Scale</strong>, and close background tabs/apps.'
                        ],
                        [
                            '<strong>Menu loads, but movement does not respond</strong>',
                            'Touch input or container overlay not bound to movement keys.',
                            'Pair a Bluetooth controller and check <strong>Options → Gamepad</strong>, or map WASD onto your Winlator touch overlay separately.'
                        ],
                        [
                            '<strong>Winlator closes on launch or characters stay invisible</strong>',
                            'Container graphics driver mismatch with your phone GPU.',
                            'Export your save first, note your exact Winlator build and GPU, and test switching container graphics driver (such as Turnip vs. Vortek) one change at a time.'
                        ],
                    ]
                ) + para(
                    'Always back up an existing save before testing a new browser or container. '
                    + a('save-backup/#export', 'Export order') + ' · ' + a('troubleshooting/', 'Full WebGPU &amp; loading fixes')
                ) + refs_by_pid.get('winlator-triage', '')
            )

            checks_section = (
                'checks',
                'Mobile launch checklist, in order',
                steps([
                    'Open <strong>wow.aethus.pl</strong> directly in its own browser tab—never inside a third-party mirror frame or unofficial store wrapper.',
                    'Wait for the initial world-data download counter to finish before refreshing; a slow first download is separate from a WebGPU error or a temporary server capacity message.',
                    'Rotate to landscape and check movement, card selection, and pause controls in an early Elwynn Forest wave before importing a main save.',
                    'Lower <strong>Render Scale</strong> and turn on <strong>No Spell Effects</strong> under <strong>Options → Graphics</strong> if frame rate drops on later waves.',
                    'Keep your PC <code>.sav</code> backup untouched until your mobile browser finishes a full run and retains progress after reloading the tab.'
                ]) + refs_by_pid.get('checks', '')
            )

            saves_section = (
                'saves',
                'Moving saves between PC, iPhone & Android',
                para(
                    'Azeroth Survivors stores progress locally per browser and device—there is <strong>no automatic cloud sync</strong> between Windows, iOS Safari, and Android Chrome. '
                    'Open <strong>Options → Saves → Export Save</strong> on the device that holds your progress, transfer the <code>.sav</code> file to your other device, and export any existing save on the destination first because <strong>Import Save replaces progress instead of merging</strong>. '
                    'Browser addons are also stored separately per device and must be reinstalled individually.'
                ) + para(
                    a('save-backup/', 'Follow the full backup &amp; transfer steps')
                ) + refs_by_pid.get('saves', '')
            )

            d['parts'] = [
                mobile_matrix,
                ios_section,
                android_routes,
                triage_section,
                checks_section,
                saves_section,
            ]

    expected = {'mobile/'}
    missing = expected - seen
    if missing:
        raise RuntimeError(f'azeroth_buquan_1225: missed target pages: {sorted(missing)}')
    return pages


def patch_buquan_1225(path, html):
    """Post-theme/post-present Traditional Chinese play upgrades with explicit hit assertions (SOP 00 §0.2 #10)."""
    if path == '/azeroth-survivors/zh-hant/play/':
        html = _replace_required(
            html,
            'English · 5 Nov 2026',
            'English · Patch 0.148.0',
            'zh-hant/play english link date'
        )
        zh_compare = (
            '<section id="zh-web-compare"><h2>魔獸世界倖存者網頁版：原版、重生版（Reborn）與手機版對照</h2>'
            '<p>搜尋<strong>魔獸世界倖存者</strong>、<strong>艾澤拉斯倖存者網頁</strong>或<strong>網頁版</strong>時，常見兩種不同的免費同人專案，進入前請先確認網址與裝置方式：</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="可橫向捲動表格">'
            '<table><thead><tr><th scope="col">版本／裝置</th><th scope="col">遊玩入口</th><th scope="col">主要特色與差異（Patch 0.148.0）</th><th scope="col">延伸閱讀</th></tr></thead><tbody>'
            '<tr><td><strong>艾澤拉斯倖存者（Aethus 原版網頁）</strong></td><td><a href="https://wow.aethus.pl/" target="_blank" rel="noopener noreferrer">wow.aethus.pl ↗</a>（瀏覽器＋Windows）</td><td>經典 1.12.1 風格：9 大職業、51 點天賦樹、最多 5 人連線 Co-op、通靈學院與奧妮克希亞的巢穴團隊副本；免帳號即開即玩。</td><td><a href="/azeroth-survivors/builds/">全 9 職業流派（EN） →</a></td></tr>'
            '<tr><td><strong>艾澤拉斯倖存者重生（Reborn）</strong></td><td>azreborn.com（瀏覽器＋Win／Mac／Linux）</td><td>獨立的 3.3.5a 同人遊戲：共 12 職業（新增死亡騎士、武僧、惡魔獵人）、36 張地圖與 Discord 雲端存檔，與原版存檔不互通。</td><td><a href="/azeroth-survivors/reborn-vs-original/">原版 vs 重生版對比（EN） →</a></td></tr>'
            '<tr><td><strong>手機／平板（iOS iPhone／Android）</strong></td><td>僅限瀏覽器（無官方 App／APK）</td><td>直接以支援 WebGPU 的手機瀏覽器橫向開啟 <strong>wow.aethus.pl</strong>（iOS 26 Safari 26 預設支援 WebGPU；iOS 17–18 需開啟 Safari 功能旗標；Android 建議新版 Chrome／Edge），切勿下載來路不明的 APK 或山寨 App。</td><td><a href="/azeroth-survivors/mobile/">iOS 與 Android 手機設定（EN） →</a></td></tr>'
            '</tbody></table></div>'
            '<p><strong>全螢幕與畫面小技巧：</strong>網頁版按 <strong>F11</strong> 或點擊遊戲內 <strong>Fullscreen</strong> 按鈕即可全螢幕；想把鏡頭拉得更遠，進入 <strong>Options → Controls</strong> 調高 <strong>Max Camera Distance</strong>。若手機或低配電腦卡頓，可在 <strong>Options → Graphics</strong> 開啟 <em>No Spell Effects</em> 並調低 <em>Render Scale</em>。</p></section>'
        )
        zh_guides = (
            '<section id="zh-quick-guides"><h2>新手職業推薦與熱門攻略速查（Patch 0.148.0）</h2>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="可橫向捲動表格">'
            '<table><thead><tr><th scope="col">你的目標</th><th scope="col">推薦職業與路線</th><th scope="col">詳細攻略（英文）</th></tr></thead><tbody>'
            '<tr><td><strong>第一次通關最穩</strong></td><td><strong>聖騎士（Paladin）</strong>防護盾流，或 <strong>戰士（Warrior）</strong>近戰清怪</td><td><a href="/azeroth-survivors/best-class/">新手職業選擇指南 →</a></td></tr>'
            '<tr><td><strong>高難度英雄與奧妮克希亞主力</strong></td><td><strong>狂暴戰士（Fury）</strong>、<strong>術士（痛苦／惡魔 31 點天賦）</strong>、<strong>火焰法師（Fire）</strong></td><td><a href="/azeroth-survivors/tier-list/">9 職業強度梯隊榜 →</a></td></tr>'
            '<tr><td><strong>術士天賦與法師技能選擇</strong></td><td>惡魔術士（Demo Warlock）31 點加點與火／冰／奧法升級卡優先序</td><td><a href="/azeroth-survivors/builds/warlock/">術士流派 →</a> · <a href="/azeroth-survivors/builds/mage/">法師流派 →</a></td></tr>'
            '<tr><td><strong>奧妮克希亞的巢穴與副本披風</strong></td><td>深呼吸岩柱掩體、5 人分塔機制與黑龍披風 0–10 階升級</td><td><a href="/azeroth-survivors/onyxia/">奧妮克希亞副本攻略 →</a></td></tr>'
            '</tbody></table></div>'
            '<p>其他常用工具與攻略：<a href="/azeroth-survivors/build-planner/">51 點天賦模擬器</a> · '
            '<a href="/azeroth-survivors/co-op/">5 人連線組隊教學</a> · '
            '<a href="/azeroth-survivors/addons/">插件與傷害統計安裝</a> · '
            '<a href="/azeroth-survivors/patch-notes/">v0.148.0 更新紀錄</a>。</p></section>'
        )
        if 'id="zh-web-compare"' not in html:
            html = _replace_required(
                html,
                '<section id="loading">',
                zh_compare + '<section id="loading">',
                'zh-hant/play insert zh-web-compare section'
            )
            html = _replace_required(
                html,
                '<section id="edition">',
                zh_guides + '<section id="edition">',
                'zh-hant/play insert zh-quick-guides section'
            )
            html = _replace_required(
                html,
                '<a href="#loading">',
                '<a href="#zh-web-compare">原版、重生版與手機對照</a><a href="#loading">',
                'zh-hant/play insert zh-web-compare toc link'
            )
            html = _replace_required(
                html,
                '<a href="#edition">',
                '<a href="#zh-quick-guides">職業推薦與攻略速查</a><a href="#edition">',
                'zh-hant/play insert zh-quick-guides toc link'
            )

    return html
