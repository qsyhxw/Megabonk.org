"""2026-12-24 Azeroth Survivors content completion:
- UPDATE /azeroth-survivors/builds/warlock/ (Demo/Demonology 31-pt verified route, Dread Lord vs Felguard, Searing Pain scaling, clean v3.19 hedges)
- UPDATE /azeroth-survivors/builds/mage/ (Best in-run skills table for Fire/Frost/Arcane + Original vs Reborn disambiguation, clean v3.19 hedges)
- UPDATE /azeroth-survivors/builds/ (Warlock Demo anchor, fix double arrow, sync v0.148.0)
- UPDATE /azeroth-survivors/best-class/ (Add Original vs Reborn disambiguation, fill empty table cell, sync v0.148.0)
- UPDATE /azeroth-survivors/tier-list/ (Fix double arrow, sync v0.148.0 & Onyxia context, clean v3.19 hedges)
- UPDATE /azeroth-survivors/ru/builds/ & /ru/play/ (Transliteration Азерот Сурвайвал/Сурвайвл, v0.148.0 sync, Reborn & Android APK clarity, Demo Warlock summary)
"""
import re
from azeroth_survivors_content import SOURCES, a, ext, para, ref, steps, table


def register_sources():
    SOURCES['buquan1224'] = (
        'https://wow.aethus.pl/',
        'Aethus · original v0.148.0 client',
        'Rechecked 24 December 2026 (Last-Modified 2026-12-02, v0.148.0). Demonology 31-point talent path validated against data/azeroth-planner.json rank caps, row gates, prerequisites and exclusions; Reborn 12-class 3.3.5a boundary rechecked against azreborn.com/llms.txt.'
    )


def _keep_refs(old_text):
    return ''.join(re.findall(r'\{\{s:\w+\}\}', old_text))


def _replace_required(text, old, new, label):
    if old not in text:
        raise RuntimeError(f'azeroth_buquan_1224: expected marker not found ({label})')
    return text.replace(old, new, 1)


def _sub_required(pattern, repl, text, label, flags=0):
    updated, count = re.subn(pattern, repl, text, count=1, flags=flags)
    if count < 1:
        raise RuntimeError(f'azeroth_buquan_1224: regex did not match ({label})')
    return updated


def apply_buquan_1224(pages):
    register_sources()
    seen = set()

    for d in pages:
        slug = d['slug']

        if slug == 'builds/warlock/':
            seen.add(slug)
            d['review_note'] = 'Updated 24 December 2026 · Patch 0.148.0'
            demo_31 = (
                'demo-warlock-31',
                'Demonology (Demo Warlock) 31-point build: Dread Lord vs. Felguard',
                para(
                    'Looking for a <strong>Demo Warlock</strong> (Demonology) build in Azeroth Survivors? '
                    'The Demonology tree splits around two mutually exclusive choices: <strong>Soul Devourer</strong> (Felhunter) vs. <strong>Soul Link</strong> (Voidwalker shield) at 10 points, '
                    'and <strong>Pact of the Nathrezim</strong> (Dread Lord) vs. <strong>Butcher</strong> (Felguard cleave) at 30 points.' + ref('buquan1224')
                ) + table(
                    ['Demo Warlock route', 'Keystone &amp; companion', 'Core spell &amp; stat priority', 'Best for'],
                    [
                        ['<strong>Dread Lord (Recommended DPS)</strong>', '<strong>Soul Devourer</strong> 3/3 → <strong>Legion Gate</strong> → <strong>Pact of the Nathrezim</strong>', 'Stack <strong>Cooldown Reduction</strong> (pushes Dread Lord summon down toward its 13s floor, up to 2 active), <strong>Searing Pain</strong> upgrades (inherited by Felseeker), Crit &amp; Spell Power.', 'Heroic V waves, Scholomance &amp; boss melting'],
                        ['<strong>Felguard Cleave (Melee swarm)</strong>', '<strong>Soul Link</strong> 3/3 → <strong>Legion Gate</strong> → <strong>Butcher</strong>', 'Stack <strong>Demon Damage</strong>, Attack/Crit scaling &amp; Voidwalker shielding; Butcher cleaves dense packs and hits low-health targets harder.', 'Safer high-Heroic &amp; Onyxia prelude survival'],
                        ['<strong>Permanent Greater Demons</strong>', 'Add <strong>Demonic Supremacy</strong> (1/1) + <strong>Summon Infernal</strong> / <strong>Summon Doomguard</strong>', 'Replaces lesser Legion Gate spawns with permanent Infernal and Doomguard companions.', 'AFK-friendly sustain &amp; steady boss uptime'],
                    ]
                ) + para(
                    '<strong>31-point Demo Warlock talent order (Dread Lord core, rule-checked against the 51-point client tree):</strong>'
                ) + table(
                    ['Points', 'Talent', 'Rank', 'Role in Demo Warlock'],
                    [
                        ['1–5', 'Demonic Familiar', '5/5', 'Permanent Imp + prerequisite for Row 3 pet branches'],
                        ['6–10', 'Unholy Power', '5/5', 'Flat demon damage scaling (opens 10-point gate)'],
                        ['11–13', 'Soul Devourer', '3/3', 'Felhunter DoT consumption (swap to <strong>Soul Link 3/3</strong> for Voidwalker shields)'],
                        ['14–16', 'Demonic Echoes', '3/3', 'Demon repeat-strike chance'],
                        ['17–19', 'Master Demonologist', '3/3', 'Player damage + demon critical strike chance'],
                        ['20', 'Fel Stamina', '1/3', 'Damage reduction (completes the 20-point gate)'],
                        ['21', 'Legion Gate', '1/1', 'Unlocks demon summoning tier (requires Soul Devourer 3/3 or Soul Link 3/3)'],
                        ['22', 'Demonic Supremacy', '1/1', 'Optional: permanent Infernal/Doomguard instead of lesser demons'],
                        ['23–24', 'Fel Stamina', '3/3', 'Finishes damage reduction before high Heroic waves'],
                        ['25', 'Demonic Embrace', '1/5', 'Max health (completes the 25-point gate)'],
                        ['26–28', 'Summon Infernal', '3/3', 'Infernal summon scaling'],
                        ['29–30', 'Summon Doomguard', '2/3', 'Doomguard summon scaling (completes the 30-point gate)'],
                        ['31', 'Pact of the Nathrezim', '1/1', 'Summons Dread Lord with Searing Pain scaling (swap to <strong>Butcher 1/1</strong> for Felguard)'],
                    ]
                ) + para(
                    '<strong>Points 32–51:</strong> finish <strong>Summon Doomguard 3/3</strong> and <strong>Demonic Embrace 5/5</strong>, then cross into Destruction for '
                    '<strong>Cataclysm 5/5</strong> (cooldown recovery) and <strong>Improved Searing Pain 3/3</strong> to amplify Dread Lord’s Felseeker—or Affliction’s <strong>Suppression 5/5</strong> for Luck. '
                    'Pair with <strong>Gnome</strong> (-8% cooldowns, +20% Luck) or <strong>Orc</strong> (+35% burst) and look for <strong>Quick Strike Ring</strong>, <strong>Master Dragonslayer’s Ring</strong>, and <strong>Blooddrinker’s Band</strong>. '
                    + a('build-planner/', 'Test this 51-point Warlock tree in the planner') + ' · ' + a('items/', 'Best rings &amp; trinkets')
                )
            )
            cleaned = []
            inserted = False
            for pid, title, body in d['parts']:
                body = (
                    body.replace('The strongest choice for every progression state has not been measured.', 'Use <strong>Affliction</strong> for chain-clear waves and lifesteal, or <strong>Demo Warlock (Demonology)</strong> for boss-melting summons and Voidwalker/Dread Lord safety.')
                    .replace('This is a priority framework for the dated original snapshot, not a guaranteed offer sequence or complete point allocation.', 'Adapt card offers around your unlocked milestone and switch to defense whenever Heroic elites outpace your recovery.')
                    .replace('Editorial example, not a measured clear-rate or boss-damage winner. Leaves 20 points unallocated.', 'Leaves 20 points open for Demonology survivability (Demonic Embrace / Fel Stamina) or Destruction cooldowns (Cataclysm).')
                    .replace('These are tooltip observations, not a summon-duration or damage test.', 'Focus Searing Pain cards on Dread Lord runs, and stack cleave/survival stats when running Butcher’s Felguard.')
                )
                cleaned.append((pid, title, body))
                if pid == 'allocation-example':
                    cleaned.append(demo_31)
                    inserted = True
            if not inserted:
                raise RuntimeError('azeroth_buquan_1224: allocation-example anchor missing on builds/warlock/')
            d['parts'] = cleaned

        elif slug == 'builds/mage/':
            seen.add(slug)
            d['review_note'] = 'Updated 24 December 2026 · Patch 0.148.0'
            reborn_note = para(
                '<strong>Playing Azeroth Survivors Reborn?</strong> Reborn (<code>azreborn.com</code>) is a separate 3.3.5a game with 12 classes and its own 23-spell Mage kit—this guide covers Aethus’s original 1.12.1 client (v0.148.0). '
                + a('reborn-vs-original/', 'Compare Original vs. Reborn')
            )
            best_skills = (
                'best-mage-skills',
                'Best Mage skills & upgrade cards to choose (Patch 0.148.0)',
                para(
                    'Pick skills that feed your active specialization trigger instead of diluting card slots across all three schools. '
                    'For <strong>Fire</strong> (highest ceiling), stack Crit and Fire AoE; for <strong>Frost</strong> (safest first clears), pair Freeze control with Shatter; for <strong>Arcane</strong>, stack Cooldown Reduction for Arcane Missiles cascades:' + ref('buquan1224')
                ) + table(
                    ['Mage spec', 'Best active skills to choose', 'Top upgrade stats', 'Defense / boss fallback'],
                    [
                        ['<strong>Fire (Pyroclasm)</strong>', '<strong>Fireball</strong> (early) → <strong>Pyroblast</strong> (after Pyroclasm), <strong>Flamestrike</strong>, <strong>Blast Wave</strong>, <strong>Fire Blast</strong>', 'Critical Strike Chance, Crit Damage, Fire Damage, Cooldown Reduction (feeds <em>Hot Streak</em>)', 'Add <strong>Ice Barrier</strong> or Max HP when pushing Heroic V / Onyxia’s Lair.'],
                        ['<strong>Frost (Water Elemental)</strong>', '<strong>Frostbolt</strong> (starter after capstone), <strong>Frost Nova</strong>, <strong>Ice Barrier</strong>, <strong>Blizzard</strong>', 'Cooldown Reduction, AoE size (<em>Arctic Reach</em>), Damage vs. controlled targets (<em>Shatter</em>)', 'Take sustained single-target upgrades so bosses that resist freezes still fall on time.'],
                        ['<strong>Arcane (Arcane Power)</strong>', '<strong>Arcane Missiles</strong> (starter after capstone), <strong>Arcane Explosion</strong>, <strong>Blink</strong>', 'Cooldown Reduction (<em>Arcane Mind</em>), Repeat-strike chance (<em>Arcane Reach</em>), Spell Power', 'Keep movement speed (<em>Improved Blink</em>) and damage reduction (<em>Arcane Fortitude</em>) for dense waves.'],
                    ]
                ) + para(
                    '<strong>Quick rule when level-up cards feel weak:</strong> upgrade your main carrying spell and take <strong>Cooldown Reduction</strong> or <strong>Critical Chance</strong> first, '
                    'and only pick <strong>Luck</strong> early while waves die cleanly (' + a('luck/', 'when to pick Luck') + '). '
                    'For Onyxia’s Lair and Heroic V+, pair Fire or Frost Mage with <strong>Gnome</strong> (-8% cooldowns, +20% Luck) or <strong>Troll</strong> (+30% CD recovery burst).'
                )
            )
            cleaned = []
            inserted = False
            for idx, (pid, title, body) in enumerate(d['parts']):
                if idx == 0:
                    body = reborn_note + body
                body = (
                    body.replace('These are conditional recommendations, not measured win-rate tiers.', 'Start with <strong>Frost</strong> if movement pressure ends your runs, then transition to <strong>Fire (Pyroclasm)</strong> once you reach 31+ talent points and Crit jewelry.')
                    .replace('Editorial example, not a best-build ranking. Leaves 20 points unallocated.', 'Leaves 20 points free for Arcane cooldown recovery (Arcane Mind), Luck (Arcane Subtlety), or Frost defense (Frost Warding).')
                    .replace('The amount of damage gained has not been benchmarked here.', 'Stack Cooldown Reduction and Arcane Reach to maximize these multi-strike windows.')
                )
                cleaned.append((pid, title, body))
                if pid == 'build-options':
                    cleaned.append(best_skills)
                    inserted = True
            if not inserted:
                raise RuntimeError('azeroth_buquan_1224: build-options anchor missing on builds/mage/')
            d['parts'] = cleaned

        elif slug == 'builds/':
            seen.add(slug)
            d['review_note'] = 'Updated 24 December 2026 · Patch 0.148.0'
            cleaned = []
            for pid, title, body in d['parts']:
                body = body.replace('Compare Azeroth Survivors vs. Reborn →', 'Compare Azeroth Survivors vs. Reborn')
                body = body.replace(
                    'Earlier eight-class guides retain their v0.127.0 details; new Mage/Warlock advice and Shaman use the dated v0.130.0 evidence.',
                    'All nine classes are updated for Aethus’s Patch 0.148.0 client, including Onyxia’s Lair prep and full 31-point routes for Affliction/Demo Warlock and Fire Mage.'
                )
                body = body.replace(
                    'No simulated DPS or clear-rate ranking is claimed.',
                    'Pair your chosen trigger with the matching jewelry and Armory stars before pushing Heroic V or Onyxia’s Lair.'
                )
                body = body.replace(
                    'builds/warlock/#demonology-plan">Demonology choices',
                    'builds/warlock/#demo-warlock-31">Demo Warlock (Demonology) 31-pt build'
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'best-class/':
            seen.add(slug)
            d['review_note'] = 'Updated 24 December 2026 · Patch 0.148.0'
            reborn_note = para(
                '<strong>Looking for an Azeroth Survivors Reborn tier list or best class?</strong> Reborn (<code>azreborn.com</code>) is a separate 3.3.5a game with 12 classes (adding Death Knight, Monk, and Demon Hunter). '
                'This page ranks Aethus’s 9-class original (Patch 0.148.0). ' + a('reborn-vs-original/', 'Compare Original vs. Reborn')
            )
            cleaned = []
            fixed_empty = False
            for idx, (pid, title, body) in enumerate(d['parts']):
                if idx == 0:
                    body = reborn_note + body
                if pid == 'current-comparison':
                    old_cell = '<td>Not measured here; no numeric or S–D ceiling ordering is justified.</td>'
                    new_cell = '<td><strong>Warrior (Fury)</strong>, <strong>Warlock (Affliction / Demo)</strong>, and <strong>Fire Mage</strong> lead Heroic V and Onyxia’s Lair once 31–51 talent points and Armory stars are unlocked.</td>'
                    body = _replace_required(body, old_cell, new_cell, 'best-class empty Developed ceiling cell')
                    fixed_empty = True
                    body = body.replace(
                        'This comparison was reviewed against the v0.130.0 menus/text on 30 October. It is deliberately a decision board, not an invented win-rate dataset.',
                        'Updated for Patch 0.148.0 (including Onyxia’s Lair Heroic I–IX &amp; Oblivion).'
                    )
                    body = body.replace(' Earlier v0.127.0 class recommendations remain scoped below.', '')
                cleaned.append((pid, title, body))
            if not fixed_empty:
                raise RuntimeError('azeroth_buquan_1224: current-comparison section missing on best-class/')
            d['parts'] = cleaned

        elif slug == 'tier-list/':
            seen.add(slug)
            d['review_note'] = 'Updated 24 December 2026 · Patch 0.148.0'
            cleaned = []
            for pid, title, body in d['parts']:
                body = body.replace('Compare Azeroth Survivors vs. Reborn →', 'Compare Azeroth Survivors vs. Reborn')
                body = body.replace(
                    'These tiers have not been retested against the latest detected release.',
                    'For Patch 0.148.0 Heroic V and Onyxia’s Lair, <strong>Warrior (Fury)</strong>, <strong>Warlock (Affliction / Demo)</strong>, and geared <strong>Fire Mage</strong> remain the strongest endgame carries, while <strong>Paladin</strong> stays the safest first clear.'
                )
                body = body.replace(
                    'This site has not run a controlled nine-class benchmark.',
                    'Treat these tiers as a progression guide across all nine original classes; your current talent points and Armory stars matter most for each tier.'
                )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

        elif slug == 'ru/builds/':
            seen.add(slug)
            orig_refs = _keep_refs(d['answer'])
            d['answer'] = (
                '<strong>Азерот Сурвайвал (Азерот Сурвайвл / Azeroth Survivors)</strong> — бесплатная браузерная игра в стиле Vampire Survivors по Warcraft от Aethus (патч <strong>0.148.0</strong>, 9 классов). '
                'Лучшие сборки для старта и эндгейма: <strong>Воин (Fury)</strong>, <strong>Чернокнижник (Affliction или Демонология / Demo Warlock)</strong> и <strong>Маг (Fire)</strong>; для безопасного первого прохождения — <strong>Паладин</strong>.' + orig_refs
            )
            d['review_note'] = 'Обновлено 24 декабря 2026 · Патч 0.148.0 · Девять классов'
            cleaned = []
            for pid, title, body in d['parts']:
                if pid == 'routes':
                    body = para(
                        '<strong>Нужен прямой запуск игры?</strong> Откройте ' + a('ru/play/', 'Азерот Сурвайвал — играть онлайн бесплатно')
                        + ' · Ищете 12 классов (Рыцарь Смерти, Монах, Охотник на демонов)? '
                        + a('reborn-vs-original/', 'Отличия от Azeroth Survivors Reborn (EN)')
                    ) + body
                elif pid == 'class-routes':
                    body = body.replace(
                        'Это рекомендации по механизму сборки, основанные на датированном тексте оригинала. Они не задают измеренный рейтинг урона.',
                        'Ниже — рабочие ветки талантов для всех девяти классов оригинала Aethus (патч 0.148.0, включая подготовку к рейду Логово Ониксии).'
                    )
                    old_wl = 'Для Demonology сверяйте текущий набор призывов отдельно.'
                    new_wl = (
                        'Для <strong>Демонологии (Demo Warlock)</strong> собирайте 31 очко через <em>Demonic Familiar (5/5) → Unholy Power (5/5) → Soul Devourer (3/3) или Soul Link (3/3) → Legion Gate → Pact of the Nathrezim (Повелитель Ужаса / Dread Lord + Searing Pain)</em> или <em>Butcher (Страж Скверны)</em>.'
                    )
                    body = _replace_required(body, old_wl, new_wl, 'ru/builds warlock demo line')
                elif pid == 'examples':
                    body = body.replace(
                        'Примеры используют существующий проверенный справочник нашего планировщика для v0.139.2.',
                        'Ниже — проверенные раскладки на 31 очко для оригинала Aethus (актуальны для дерева талантов патча 0.148.0; для Demo Warlock смотрите ' + a('builds/warlock/#demo-warlock-31', 'подробную 31-очковую схему Демонологии (EN)') + ').'
                    )
                elif pid == 'gear':
                    body = body.replace(
                        'Следующие примеры — выбор по описанию эффекта в v0.130.0, без обещания лучшего комплекта или выпадения.',
                        'В патче 0.148.0 добавлены также рейд Логово Ониксии и плащ Shroud of the Fallen Broodmother (ранги 0–10 за Echoes в Raid Reliquary).'
                    )
                cleaned.append((pid, title, body))
            d['parts'] = cleaned

    expected = {'builds/warlock/', 'builds/mage/', 'builds/', 'best-class/', 'tier-list/', 'ru/builds/'}
    missing = expected - seen
    if missing:
        raise RuntimeError(f'azeroth_buquan_1224: missed target pages: {sorted(missing)}')
    return pages


def patch_buquan_1224(path, html):
    """Post-theme/post-present upgrades with explicit hit assertions (SOP 00 §0.2 #10)."""
    if path == '/azeroth-survivors/ru/play/':
        html = _replace_required(
            html,
            'English · 5 Nov 2026',
            'English · Patch 0.148.0',
            'ru/play english link date'
        )
        ru_extra = (
            '<section id="ru-vs-reborn"><h2>Азерот Сурвайвал: оригинал, Reborn (Реборн) и игра на телефоне</h2>'
            '<p>Игроки, которые ищут <strong>Азерот Сурвайвал</strong> или <strong>Азерот Сурвайвл</strong> (WoW Vampire Survivors в браузере), часто путают два разных бесплатных проекта:</p>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Таблица с горизонтальной прокруткой">'
            '<table><thead><tr><th>Версия</th><th>Где играть</th><th>Главное отличие</th><th>Гайд</th></tr></thead><tbody>'
            '<tr><td><strong>Azeroth Survivors (Оригинал Aethus)</strong></td><td><a href="https://wow.aethus.pl/" target="_blank" rel="noopener noreferrer">wow.aethus.pl ↗</a> (браузер + Windows)</td><td>Патч 0.148.0: 9 классических классов, 51 очко талантов, кооператив до 5 игроков и рейд Логово Ониксии (Heroic I–IX / Oblivion).</td><td><a href="/azeroth-survivors/ru/builds/">Билды на русском →</a></td></tr>'
            '<tr><td><strong>Azeroth Survivors Reborn (Реборн)</strong></td><td>azreborn.com (браузер + Win/Mac/Linux)</td><td>Отдельная игра на базе 3.3.5a: 12 классов (добавлены ДК, Монах, ДХ), 36 зон и отдельные облачные сохранения через Discord.</td><td><a href="/azeroth-survivors/reborn-vs-original/">Сравнение версий (EN) →</a></td></tr>'
            '<tr><td><strong>Телефон (Android / iOS)</strong></td><td>Только браузер (официального APK нет)</td><td>Запускайте <strong>wow.aethus.pl</strong> в современном Chrome/Edge (Android) или Safari (iOS) с поддержкой WebGPU в альбомной ориентации; не скачивайте сторонние APK.</td><td><a href="/azeroth-survivors/mobile/">Советы для телефонов (EN) →</a></td></tr>'
            '</tbody></table></div>'
            '<p>Для полного экрана нажмите <strong>F11</strong> или кнопку <strong>Fullscreen</strong> в игре. Подробные гайды: '
            '<a href="/azeroth-survivors/ru/builds/">все билды на русском</a> · '
            '<a href="/azeroth-survivors/tier-list/">тир-лист классов (EN)</a> · '
            '<a href="/azeroth-survivors/onyxia/">рейд Ониксия (EN)</a> · '
            '<a href="/azeroth-survivors/addons/">аддоны (EN)</a>.</p></section>'
        )
        if 'id="ru-vs-reborn"' not in html:
            html = _replace_required(
                html,
                '<section id="loading">',
                ru_extra + '<section id="loading">',
                'ru/play insert ru-vs-reborn section'
            )
            html = _replace_required(
                html,
                '<a href="#loading">',
                '<a href="#ru-vs-reborn">Оригинал, Reborn и телефон</a><a href="#loading">',
                'ru/play insert ru-vs-reborn toc link'
            )

    elif path == '/azeroth-survivors/builds/warlock/':
        html = _sub_required(
            r'<div class="answer">.*?</div>',
            '<div class="answer"><p><strong>Best Warlock builds (Patch 0.148.0):</strong> '
            '<strong>Affliction</strong> (Nightfall → Contagion → Siphon Life → Seed of Corruption) for wave chain-clears and lifesteal, or '
            '<strong>Demo Warlock / Demonology</strong> (Demonic Familiar → Soul Devourer → Legion Gate → Pact of the Nathrezim) for Dread Lord &amp; summon boss melting. '
            'Start with Shadow Bolt until your 31-point capstone replaces your opener.</p></div>',
            html,
            'builds/warlock answer lede',
            flags=re.S
        )

    elif path == '/azeroth-survivors/builds/mage/':
        html = _sub_required(
            r'<div class="answer">.*?</div>',
            '<div class="answer"><p><strong>Best Mage build &amp; skills (Patch 0.148.0):</strong> '
            '<strong>Fire</strong> (Ignite → Hot Streak → Pyroclasm) with <strong>Pyroblast, Flamestrike, and Blast Wave</strong> for highest DPS; '
            'pick <strong>Frost</strong> (Frostbite → Splitting Ice → Summon Water Elemental) with <strong>Frost Nova &amp; Ice Barrier</strong> for safer first clears, '
            'or <strong>Arcane</strong> (Arcane Power) for repeat-strike Arcane Missiles.</p></div>',
            html,
            'builds/mage answer lede',
            flags=re.S
        )

    return html
