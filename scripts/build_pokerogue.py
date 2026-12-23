"""PokeRogue original-host play hub and researched decision guides. 专区主题/页面清单/页脚见 SOP v3.26（sheji，2026-11-22；buquan，2026-12-04）。"""
from pathlib import Path
from html import escape
import json
import subprocess, sys
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
BASE = '/pokerogue/'
SOURCE = 'https://github.com/pagefaultgames/pokerogue/blob/v1.12.2.4/src/data/mystery-encounters/encounters/'
RELEASE = 'https://github.com/pagefaultgames/pokerogue/blob/v1.12.2.8/src/'
HEAD_CSS = '<link rel="icon" href="/assets/pokerogue/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/pokerogue/theme.css?v=20261204">'
AD = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
SHELL_TOP = '<a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="/pokerogue/"><img src="/assets/pokerogue/logo.svg" width="36" height="36" alt="">PokeRogue</a><nav class="desktop-nav" aria-label="PokeRogue tasks"></nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="PokeRogue tasks"></nav></details></div></header>'


def link(url, label):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'


def section(id, title, body):
    return f'<section id="{id}"><h2>{title}</h2>{body}</section>'


def table(head, rows, label='Reference table'):
    return (
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label)}"><table><thead><tr>'
        + ''.join('<th>' + x + '</th>' for x in head)
        + '</tr></thead><tbody>'
        + ''.join('<tr>' + ''.join('<td>' + x + '</td>' for x in row) + '</tr>' for row in rows)
        + '</tbody></table></div>'
    )


def ref_data():
    return json.loads((ROOT / 'data/pokerogue-reference.json').read_text(encoding='utf8'))


def shell(route, page, body_cls, extra_css, main, og_type='article'):
    """分页/首页/信任页共用外壳；导航与页脚由 register_page.py 最后填充。"""
    t = escape(page['title'])
    d = escape(page['description'], quote=True)
    img = page.get('image', 'original-menu.png')
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{t}</title>'
        f'<meta name="description" content="{d}"><link rel="canonical" href="https://megabonk.org{route}"><meta property="og:title" content="{t}">'
        f'<meta property="og:description" content="{d}"><meta property="og:type" content="{og_type}"><meta property="og:url" content="https://megabonk.org{route}">'
        f'<meta property="og:image" content="https://megabonk.org/assets/pokerogue/{img}">{HEAD_CSS}{extra_css}</head>'
        f'<body class="guide-layout pr-theme {body_cls}">{SHELL_TOP}{main}<footer class="footer"></footer></body></html>'
    )


def render(slug, title, desc, h1, lead, parts, img, alt, caption, *, size=None, checked='4 December 2026', patch=None):
    toc = ''.join(f'<a href="#{i}">{t}</a>' for i, t, b in parts)
    body = ''.join(section(*p) for p in parts)
    w, h = (1280, 720) if slug == 'mobile' else (419, 261) if slug == 'trash-to-treasure' else (44, 74)
    w, h = size or (w, h)
    credit = f'<figcaption>{caption}</figcaption>' if caption else ''
    fig = f'<figure class="game-image"><img src="/assets/pokerogue/{img}" alt="{alt}" width="{w}" height="{h}" loading="eager">{credit}</figure>'
    main = (
        f'<main class="wrap" id="main"><header class="article-head" id="guide"><p class="eyebrow">PokéRogue · Independent guide</p><h1>{h1}</h1>'
        f'<p class="answer">{lead}</p><p class="byline">Megabonk.org · Updated {checked}{(" · Patch " + patch) if patch else ""}</p></header>'
        f'<div class="article-layout"><nav class="toc" aria-label="On this page">{toc}</nav><article class="prose">{fig}{body}<p><a href="#guide">Back to top</a></p></article></div></main>'
    )
    return shell(BASE + slug + '/', {'title': title, 'description': desc, 'image': img}, 'pr-guide', '', main)


def eternatus():
    parts = [
        ('waves', 'Plan the last twenty waves',
         '<p>The Elite Four fight on waves <strong>182, 184, 186 and 188</strong>, followed by the Champion on <strong>190</strong>. Once you identify the first member, use that region to narrow down the remaining opponents. Heal before the next trainer if a key teammate is down.</p>'
         '<p>Keep a healthy counter ready for the rival’s Mega Rayquaza on <strong>195</strong>. It belongs to a trainer, so save your balls for wild encounters. At wave <strong>200</strong> the battle changes to Eternatus. For the full 1–200 schedule, see the <a href="/pokerogue/classic-guide/">Classic Mode wave guide</a>.</p>'),
        ('moveset', 'Eternatus moveset and weaknesses',
         '<p>Eternatus is <strong>Poison / Dragon</strong> in both phases. It takes <strong>2× damage from Ground, Psychic, Ice and Dragon</strong>, and resists Grass, Bug, Poison, Fighting, Water, Electric and Fire. Its moveset changes when it transforms into Eternamax at the start of Phase 2:</p>'
         + table(['Phase', 'Moveset (v1.12.2.8)', 'Key threat'], [
             ('Phase 1 · Eternatus (Single battle)', 'Eternabeam, Sludge Bomb, Flamethrower, Cosmic Power', 'Cosmic Power stacks Defense and Sp. Def; Eternabeam forces a recharge turn you can exploit.'),
             ('Phase 2 · Eternamax Eternatus (Double battle)', 'Dynamax Cannon, Cross Poison, Flamethrower, Recover (1 PP)', 'Mini Black Hole steals one held item per turn; Recover heals once before running out of PP.'),
         ], 'Eternatus wave 200 moveset')),
        ('counters', 'Counters and Destiny Bond rules',
         '<p><strong>Does Destiny Bond or Perish Song work on Eternatus? No.</strong> Boss Pokémon are immune to both Destiny Bond and Perish Song in release v1.12.2.8. Do not waste a team slot trying to trade KO it.</p>'
         + table(['Strategy', 'Reliable moves / roles', 'Why it works on Wave 200'], [
             ('Damage over time (Phase 2)', 'Leech Seed, Salt Cure, Ghost-type Curse, Soak + Toxic', 'Ignores Cosmic Power defense boosts and drains boss HP shields every turn. Apply or reapply after the Phase 2 transformation.'),
             ('Lower Sp. Atk or reset boosts', 'Snarl, Eerie Impulse, Mystical Fire, Haze, Clear Smog', 'Shuts down Flamethrower and Dynamax Cannon damage and wipes Phase 1 Cosmic Power boosts.'),
             ('Steel + Fairy pivot core', 'Tinkaton, Dachsbun (Well-Baked Body), Excadrill, Gardevoir', 'Fairy blocks Dragon moves while Steel blocks Poison moves; watch out for Flamethrower on Steel-types and Cross Poison on Fairies.'),
             ('Item protection', 'Move Reviver Seeds and Leftovers off frail leads', 'Phase 2 Mini Black Hole steals a held item each turn—giving Eternamax a Reviver Seed or Multi-Lens can stall your clear.'),
         ], 'Eternatus counters')),
        ('catch', 'Check whether a ball can work', table(['What you see', 'What to do'], [
            ('Other starters still locked', 'Play to defeat Eternatus. Even a Master Ball cannot bypass the starter requirement. Check your starter selection for missing species, including egg exclusives.'),
            ('Every other starter unlocked, ordinary Classic', 'A Master Ball can skip the shield check. For other balls, reach the final HP segment of the second form first. Leave it alive for the throw.'),
            ('An active challenge', 'A Master Ball does not skip the final boss shield check. Full Fresh Start blocks this capture entirely.'),
            ('Paradox Pokémon in the End before wave 200', 'In ordinary Classic you must already have that species registered as caught or hatched. Hatch the missing species first. If two opponents are on the field, reduce the battle to one target.'),
            ('Endless Eternatus or a trainer’s Pokémon', 'Keep your ball. These encounters block capture regardless of its strength.')], 'Eternatus capture rules')),
        ('fight', 'Prepare for the change to Eternamax',
         '<p>When Phase 1 reaches its final HP bar it transforms into Eternamax Eternatus and refills its health for a double battle. Bring a second battle-ready Pokémon so both slots contribute. Stat changes carry over, while volatile effects like Leech Seed are cleared on transformation—save or reapply your DoT move in Phase 2.</p>'
         '<p><strong>Release v1.12.3.0 learnset note:</strong> Player-caught Eternatus now learns Sludge Wave at Level 64, and Cosmic Power moved to Level 72 alongside Recover. Wave 200 capture rules and Destiny Bond / Perish Song immunity are unchanged.</p>'
         '<p>For official mode rules, see the ' + link('https://wiki.pokerogue.net/gameplay:modes:classic', 'Classic mode wiki') + '.</p>'),
    ]
    return render(
        'eternatus',
        'PokeRogue Eternatus: Wave 200 Fight and Catch Requirements',
        'Prepare for the Elite Four, rival Rayquaza and Eternatus. Check your mode, starters and boss shields before using a ball.',
        'How to fight and catch Eternatus in PokeRogue',
        '<strong>At wave 200 of ordinary Classic, fight for the clear unless every other starter is unlocked.</strong> Eternatus is Poison/Dragon (weak to Ground, Psychic, Ice and Dragon) and is immune to Destiny Bond and Perish Song.',
        parts, '890.png', 'Eternatus in its first form', '', size=(97, 66), checked='14 December 2026', patch='v1.12.3.0',
    )


def gimmighoul():
    parts = [
        ('count', 'Count the rewards you picked', table(['Reward', 'Evolution points'], [
            ('Nugget', '1'), ('Big Nugget', '2'), ('Relic Gold', '3'), ('Golden Punch on Gimmighoul', '1'), ('Amulet Coin', '1'), ('Golden Poké Ball', '1')], 'Gimmighoul points') +
         '<p>Two Relic Gold rewards and two Big Nuggets give 3 + 3 + 2 + 2 = 10. One of each gives six points: 1 + 2 + 3. Cash earned from winning a battle does not turn into points just because your wallet grows.</p>'),
        ('check', 'If it still has not evolved', '<ol><li>Check when Gimmighoul joined. Nuggets collected before it entered your party did not add to its tracker.</li><li>Check the holder of Golden Punch. A teammate earning money with it does not give Gimmighoul that held-item point.</li><li>Read the number on the evolution tracker when available. It combines treasure reward progress and eligible persistent items. Let Gimmighoul gain a level after reaching ten.</li></ol>'),
        ('sources', 'Evolution rules', '<p>The ' + link('https://wiki.pokerogue.net/pokedex:1000', 'Gholdengo evolution entry') + ' lists values for both Chest and Roaming forms. The ' + link(RELEASE + 'modifier/modifier.ts', 'game’s treasure tracker') + ' updates the Pokémon present when a money reward is collected.</p>'),
    ]
    return render('gimmighoul', 'PokeRogue Gimmighoul Evolution: Count 10 Treasure Points', 'Calculate which rewards count toward Gholdengo, check the tracker and level up Gimmighoul after reaching ten points.', 'How to evolve Gimmighoul into Gholdengo', '<strong>Keep Gimmighoul in your party while collecting treasure, reach ten points, then level it up.</strong> Track the reward items themselves. You can spend your shop money normally.', parts, '999.png', 'Chest Form Gimmighoul', '', size=(39, 53), checked='25 November 2026', patch='v1.12.2.8')


def forms():
    rd = ref_data()
    gmax = rd['gmax_species']
    gmax_rows = []
    for i in range(0, len(gmax), 3):
        chunk = gmax[i:i + 3]
        while len(chunk) < 3:
            chunk.append('')
        gmax_rows.append(tuple(chunk))
    mega_rows = [(m['species'], m['item']) for m in rd['mega_species']]
    parts = [
        ('items', 'Match the unlock to the Pokémon', table(['Goal', 'First reward (Rogue tier)', 'Then look for'], [
            ('Gigantamax forms (33 species)', 'Dynamax Band', 'Max Mushrooms for an eligible species in your party. Boosts base stats permanently until deactivated.'),
            ('Mega Evolutions & Primal forms (98 triggers)', 'Mega Bracelet', 'The matching Mega Stone (or Red/Blue Orb for Groudon/Kyogre). Rayquaza uses Rayquazite in PokéRogue rather than Dragon Ascent alone.'),
            ('Mega Magearna', 'Mega Bracelet', 'Magearnite works for both standard and Original Color Magearna.'),
        ], 'Form unlock steps')
         + '<p><strong>What does Gigantamax / Max Mushrooms do in PokéRogue?</strong> Unlike mainline games, Max Mushrooms do not last only three turns. Once applied to an eligible species, the Gigantamax form stays active across waves and switches, raising its base stats (especially HP). You can toggle any Mega Stone or Max Mushrooms off and back on inside <strong>Check Team</strong>.</p>'
         + '<p><strong>Release v1.12.3.0–v1.12.3.1 form &amp; evolution item changes:</strong> Since v1.12.3.0, Evolution Items do not appear before Wave 11 in Classic and scale faster afterward—Great Tier rises by 2 every 10 waves (max 10) and Ultra Tier rises by 4 every 10 waves (max 40). Hotfix v1.12.3.1 fixed mode-adjusted wave scaling across all modes so Dynamax Band, Mega Bracelet, Form Change Items and Evolution Items scale properly everywhere, and Evolution Items no longer have 0 weight during the first 10 waves of a Daily Run. Mega Heatran uses Water Compaction, Mega Tatsugiri uses Special Order, and Gigantamax Kingler, Snorlax, Centiskorch, Hatterene, Grimmsnarl and Alcremie received stat adjustments.</p>'),
        ('gmax-list', f'All {len(gmax)} Pokémon that can Gigantamax (Max Mushrooms)',
         '<p>Every species below can use <strong>Max Mushrooms</strong> once you hold the Dynamax Band (v1.12.2.8). Note that Eternatus transforms into Eternamax as the Wave 200 boss and uses its special form trigger; all other species below are standard player Gigantamax forms:</p>'
         + table(['Eligible species (1)', 'Eligible species (2)', 'Eligible species (3)'], gmax_rows, 'All Gigantamax Pokémon in PokeRogue')),
        ('mega-list', f'All {len(mega_rows)} Mega Stones and Primal Orbs',
         '<p>Hold the <strong>Mega Bracelet</strong> first so the matching stone can appear in shop rewards (Rogue tier). Release v1.12.2.8 includes both classic Mega Stones and Legends: Z-A additions:</p>'
         + table(['Pokémon', 'Required form item'], mega_rows, 'All Mega Stones in PokeRogue')),
        ('activate', 'If the Band or Bracelet did nothing', '<ol><li>Check the species in your party against the tables above. Picking the Band or Bracelet only unlocks future rewards for eligible Pokémon.</li><li>Watch later shop waves for Max Mushrooms or the specific Mega Stone. Higher <a href="/pokerogue/shiny-luck-eggs/">party Luck</a> increases Rogue-tier upgrades.</li><li>In <strong>Check Team</strong>, select the Pokémon to deactivate or reactivate its form item at any time.</li></ol>'),
        ('choose', 'Decide before spending a reroll', '<p>If your target is a Mega Evolution and you already have the Bracelet, skip the Dynamax Band unless another teammate needs Max Mushrooms. Facing the Trash to Treasure boss instead? See <a href="/pokerogue/trash-to-treasure/#battle">Garbodor’s opening moves and reward choices</a>. For detailed stat changes per form, check the ' + link('https://wiki.pokerogue.net/gameplay:forms', 'PokéRogue forms wiki') + '.</p>'),
    ]
    return render(
        'form-items',
        'PokeRogue Dynamax Band, Max Mushrooms and Mega Stones',
        'Match the Dynamax Band or Mega Bracelet to the next reward for Garbodor, Rayquaza or Magearna, then activate or reverse the form.',
        'How to use the Dynamax Band and Mega Bracelet',
        f'<strong>The Dynamax Band unlocks Max Mushrooms for {len(gmax)} eligible species; the Mega Bracelet unlocks {len(mega_rows)} Mega Stone and Primal Orb triggers.</strong> Both routes require the band/bracelet first and keep the form active until you toggle it off.',
        parts, '569-gigantamax.png', 'Animation frames of Gigantamax Garbodor', 'Gigantamax Garbodor animation frames.', size=(419, 261), checked='19 December 2026', patch='v1.12.3.1',
    )


def dark():
    parts = [
        ('choose', 'Choose by what this run can afford to lose', table(['Your situation', 'Recommendation', 'Reason'], [
            ('You depend on one carry or a hard-to-replace support', 'Refuse if losing that member would end your plan.', 'You do not choose the donor. Keeping a weak bench member does not guarantee that it will be selected.'),
            ('Your goal is collecting starters and the remaining team can handle a boss', 'Consider accepting.', 'You gain a catch opportunity, but must handle the encounter with one fewer original team member.'),
            ('You mainly want five Rogue Balls', 'Do not treat this as a free ball pickup.', 'The team change happens before the fight. The balls are payment for a real risk.'),
            ('You have fainted party members', 'Do not assume they are protected or guaranteed donors.', 'The release code permits fainted members in the random selection, while protecting the last battle-able member.')])
         + '<p>Each Rogue Ball has a 3× catch multiplier against an eligible target, compared with 2× for an Ultra Ball. See the <a href="/pokerogue/eternatus/#catch">boss capture checklist</a> and the <a href="/pokerogue/mystery-encounters/">full 31 Mystery Encounters list</a>.</p><p>Before accepting, identify the jobs your team needs for the next boss: damage, survival, status control or catching. If losing any one of those jobs breaks the plan, refusing preserves the team you already built.</p>'),
        ('sequence', 'What accepting actually does', '<ol><li>A random party member is removed. This is not a screen where you nominate a sacrifice.</li><li>You receive five Rogue Balls and a new boss encounter is generated.</li><li>The removed member’s non-form-changing held items are carried into the opponent configuration. A well-equipped donor can therefore leave you facing an equipped opponent.</li><li>Fight and attempt to catch the new Pokémon if that is your goal. A catchable encounter is not a guaranteed catch or a free replacement already added to your party.</li></ol><p>Do not plan on getting the original member back by refusing the battle afterward. Refusing the initial offer is the choice that leaves your team intact, with no reward or encounter EXP.</p>'),
        ('pool', 'Read the odds as cost bands, not catch chances', '<p>The checked release rolls <strong>35% for cost 6, 50% for cost 7, 10% for cost 8 and 5% for cost 9–10</strong>. Those are selection bands in the source, not the probability of catching the result or a guarantee of a particular species.</p><p>The selection tries to match the removed member’s typing. A Mono-Type Challenge supplies its required type instead. If the requested combination has no eligible result, the selection helper can fall back; do not promise yourself one legendary from a type alone. The exclusion list includes Mythicals, Ultra Beasts, Paradox Pokémon, Eternatus, certain special forms and—since <strong>Hotfix v1.12.3.1</strong>—the exact species you traded away (so Dark Deal no longer returns the same species, though another stage in the same evolution line remains eligible if it fits the cost band).</p><p>Older articles list different percentages, and the Wiki summarizes the highest band as 9. This guide uses the explicit 9–10 band checked in release v1.12.3.1. Offline copies on older game files may differ.</p>'),
        ('availability', 'When the encounter is eligible', '<p>Dark Deal starts at wave 30 within the Mystery Encounter window ending at 180, requires at least two party members, and is disabled for Hardcore and Mono-Generation Challenges in the checked release. Eligibility does not mean it must appear. Mystery Encounters belong to Classic and Challenge runs, not Daily or Endless.</p>'),
        ('sources', 'Version reference', '<p>Rules checked against ' + link('https://github.com/pagefaultgames/pokerogue/blob/v1.12.3.1/src/data/mystery-encounters/encounters/dark-deal-encounter.ts', 'Pagefault Games · encounter code') + ' and the ' + link('https://wiki.pokerogue.net/gameplay:mysteryencounters#dark_deal', 'PokéRogue Wiki · Dark Deal') + '.</p>'),
    ]
    return render('dark-deal', 'PokeRogue Dark Deal: Accept or Refuse?', 'Decide whether to accept PokeRogue’s Dark Deal: random party loss, held items, boss capture and current cost bands explained before you commit.', 'PokeRogue Dark Deal: accept or refuse?', '<strong>Refuse if your run cannot survive losing an essential team member.</strong> Accepting removes a randomly selected Pokémon and opens a catchable boss fight. You get five Rogue Balls, not a guaranteed safe upgrade.', parts, 'dark_deal_scientist.png', 'The scientist sprite used by PokeRogue’s Dark Deal encounter', 'Original encounter sprite from the assets revision linked to v1.12.2.4; identification art, not a playthrough screenshot.', checked='19 December 2026', patch='v1.12.3.1')


def trash():
    parts = [
        ('choice', 'Compare the two costs', table(['Choice', 'Immediate result', 'Cost to your run'], [
            ('Dig for Valuables', 'One Leftovers and one Shell Bell, subject to item application limits.', 'Black Sludge raises shop item and reroll costs to 2.5 times their normal price for the rest of the run.'),
            ('Investigate Further', 'A boss battle against Gigantamax Garbodor.', 'The fight starts with Toxic and Stockpile effects, and the boss has an extra health segment. You must survive before choosing a reward.')])
         + '<p><strong>Favor investigating when your team can handle the battle and still needs its money for later healing or rerolls.</strong> Favor digging only when avoiding that immediate fight is worth the permanent price penalty and the healing items materially help your plan. See also the <a href="/pokerogue/mystery-encounters/">all 31 Mystery Encounters guide</a>.</p>'),
        ('budget', 'Estimate the price penalty before digging', '<p>Use the prices currently shown in your run as a baseline. A future purchase that would cost 1,000 would cost about 2,500 under a 2.5× multiplier: 1,500 extra. For a planned set of purchases with normal total cost B, the extra burden is about 1.5 × B, before other price modifiers or rounding.</p><p>The penalty lasts for the remaining run. Do not take the healing items expecting a biome change to reset shop prices. Leftovers stacks up to four on one holder. Each copy restores about one sixteenth of its maximum HP at turn end while injured. If your intended holder already has four, another copy brings it no additional healing. Also check who can receive the items: the release code checks held-item limits, so a full stack should not be treated as another guaranteed useful copy.</p>'),
        ('battle', 'Prepare for Garbodor’s opening', '<p>Investigating reveals Gigantamax Garbodor. In the checked release it opens with <strong>Toxic against your side and Stockpile on itself</strong> before normal move choices. Its move set is Gunk Shot, Stomping Tantrum, Hammer Arm and Payback; it has one additional boss health segment.</p><p>Before choosing, consider whether your available team can take that opening and finish a shielded fight. Do not judge the route only by Poison typing: its listed attacks also cover Ground, Fighting and Dark.</p><p>After victory, the reward selection includes Leftovers plus Rogue-, Ultra- and Great-tier options. <strong>These are choices on a reward screen, not four items automatically awarded together.</strong> The fight route therefore does not promise the same immediate Shell Bell as digging.</p>'),
        ('recognize', 'Recognize this encounter and its limits', '<p>Trash to Treasure is eligible from wave 100 within the Mystery Encounter window ending at 180, needs at least three party members and appears at most once per run. The checked code exposes investigation and digging; it does not offer a standard free “leave” option. Do not confuse Black Sludge’s encounter penalty with an ordinary held-item recommendation from another Pokémon game.</p>'),
        ('sources', 'Version reference', '<p>Checked against ' + link(SOURCE + 'trash-to-treasure-encounter.ts', 'Pagefault Games · encounter code') + ' and ' + link('https://wiki.pokerogue.net/gameplay:mysteryencounters#trash_to_treasure', 'PokéRogue Wiki · Trash to Treasure') + '.</p>'),
    ]
    return render('trash-to-treasure', 'PokeRogue Trash to Treasure: Dig or Investigate?', 'Compare PokeRogue Trash to Treasure choices: healing items with a lasting shop penalty, or a Garbodor fight with reward options. Plan the trade-off.', 'Trash to Treasure: dig or investigate?', '<strong>Digging avoids the fight but makes shop items and rerolls cost 2.5× for the rest of the run.</strong> Investigating risks a Garbodor boss battle and lets you choose a reward afterward. Decide which cost your current team can afford.', parts, '569-gigantamax.png', 'Original PokeRogue Gigantamax Garbodor animation sheet, showing the encounter Pokémon', 'Original game animation sheet, linked assets revision for v1.12.2.4. Game artwork remains with its respective owners.', checked='25 November 2026', patch='v1.12.2.4')


def mobile():
    parts = [
        ('version', 'Choose the version before installing anything', table(['Route', 'Use it for', 'Keep in mind'], [
            ('pokerogue.net in your browser', 'Starting with the original online game.', 'Opens a login/account screen; Megabonk.org does not operate accounts or host your run.'),
            ('Home-screen web app or shortcut', 'Opening that same site with less browser chrome on Android or iPhone.', 'Adding a shortcut does not create an offline copy of the game or remove its account requirements.'),
            ('Admiral Billy’s community app', 'A separate desktop or Android wrapper with an offline mode option.', 'Community project; there is no official iOS App Store release. Follow its own GitHub instructions rather than random APK mirrors.')])
         + '<p>Start with the browser route unless you specifically need offline play. Changing how a site opens is different from changing which game files and save system you use.</p>'),
        ('open', 'Open the original game', '<p>' + link('https://pokerogue.net/', 'Open PokéRogue on pokerogue.net') + '</p><ol><li>Check the address is <strong>pokerogue.net</strong>. Look-alike domains often host unrelated mini-games.</li><li>Let the initial game files load, then sign in or register an account. Returning players keep their cloud progress on pokerogue.net.</li><li>If you only want a full-screen icon on your phone, use your browser’s Add to Home Screen feature below.</li></ol>'),
        ('shortcut', 'Add a home-screen entry (Android & iPhone)', '<ul><li><strong>Android / Chrome:</strong> open pokerogue.net, tap the three-dot menu and select <strong>Install app</strong> or <strong>Add to Home screen</strong>.</li><li><strong>iPhone / iPad (Safari):</strong> open pokerogue.net in Safari, tap the <strong>Share</strong> icon and choose <strong>Add to Home Screen</strong>. Because Apple restricts third-party APK-style wrappers, Safari + Home Screen is the standard iOS route.</li></ul>'),
        ('controls', 'How to open the menu and basic controls',
         table(['Action', 'Keyboard default', 'Mobile touch / controller'], [
             ('Open Menu (Settings, Egg Gacha, Save & Quit)', 'M or Esc', 'Tap the on-screen Menu button (or Start/Options on controller)'),
             ('Confirm / Advance', 'Z, Space or Enter', 'Tap A button'),
             ('Cancel / Go back', 'X or Backspace', 'Tap B button'),
             ('Move / Select options', 'Arrow keys or WASD', 'On-screen D-pad'),
             ('Cycle stats / speed toggle', 'C / V', 'Adjust Game Speed in Menu → Game Settings'),
         ], 'PokeRogue controls')
         + '<p>Full keybindings and remapping options are listed on the ' + link('https://wiki.pokerogue.net/gameplay:controls', 'PokéRogue Wiki controls page') + '.</p>'),
        ('offline', 'Keep offline progress separate', '<p>Admiral Billy’s community wrapper supports downloading game files for offline desktop and Android play. Data can transfer <strong>from online to offline, but not back from offline to online</strong>. Treat an offline run as a separate commitment and export a backup before updating or switching builds.</p>'),
        ('troubleshooting', 'Fix mobile browser crashes and lag',
         '<ol><li><strong>Turn off Move Animations:</strong> Open Menu → Game Settings and disable Move Animations and Battle Scene extras to cut mobile RAM usage dramatically.</li><li><strong>Enable “On-Demand BGM Loading” for memory crashes (v1.12.3.1):</strong> Open Menu → Audio Settings and toggle <strong>On-Demand BGM Loading</strong> On. Hotfix v1.12.3.1 defaults this setting to Off (reverting v1.12.3.0’s automatic music memory savings), so turning it On restores lower audio memory usage on supported browsers; the hotfix also fixed a progression freeze when streaming audio was disabled.</li><li><strong>Switch to landscape and close background tabs:</strong> iOS Safari and mobile Chrome reload heavy canvas tabs when memory runs low.</li><li><strong>Never clear site data without verifying your cloud login:</strong> Online progress lives on your pokerogue.net account, while offline/local settings are stored in browser storage.</li><li><strong>Check server status before reinstalling:</strong> If login hangs across devices, check the project Discord or try again later rather than installing an unofficial APK.</li></ol>'),
    ]
    return render('mobile', 'PokeRogue Mobile: Browser, Home Screen or App?', 'Choose the original PokeRogue mobile browser game, a home-screen shortcut or a community app. Check account and offline-save boundaries before switching.', 'PokeRogue on mobile: choose the right version', '<strong>Start at pokerogue.net in your browser.</strong> Use Add to Home Screen on Android or iPhone Safari for full-screen play, press M/Esc (or the on-screen Menu button) to open settings, and disable move animations if mobile Safari crashes.', parts, 'original-menu.png', 'PokeRogue original client account screen in Chinese, with username, password and external sign-in choices', 'Original-site account screen captured 6 November 2026; interface inspection only.', checked='19 December 2026', patch='v1.12.3.1')


# ---------- 7 NEW GUIDES (2026-12-04 BUQUAN) ----------

def classic_guide():
    waves = [
        ('Wave 5', 'Youngster / Lass', 'First trainer check in Town; quick level-up before Rival 1.'),
        ('Wave 8', 'Rival (Battle 1)', 'Starter + regional early route Pokémon; heal if your lead is low.'),
        ('Wave 20 or 30', 'Gym Leader 1', 'First Gym appears on 20 or 30, then every 30 waves (50/60, 80/90, 110/120, 140/150, 170).'),
        ('Wave 25', 'Rival (Battle 2)', 'Guaranteed Ultra + 2 Great shop rewards afterward.'),
        ('Wave 35', 'Evil Team Grunt 1', 'Locks in which Evil Team (Rocket, Magma, Aqua, Galactic, Plasma, Flare, Aether, Skull, Macro, Star) you face this run.'),
        ('Wave 55', 'Rival (Battle 3)', 'Adds a stronger team core; guaranteed 2 Ultra + 2 Great shop rewards.'),
        ('Waves 62, 64, 66', 'Evil Team Grunts & Admin 1', 'Three-wave gauntlet ending in an Admin fight on 66.'),
        ('Wave 95', 'Rival (Battle 4)', 'Mid-game power spike; bring coverage for your Rival’s starter and Flyer.'),
        ('Waves 112, 114, 115', 'Evil Team Grunt, Admin 2 & Boss 1', 'First Evil Team Boss fight on 115; prepare healing and X Items beforehand.'),
        ('Wave 145', 'Rival (Battle 5)', 'Rival brings Shiny Rayquaza—carry an Ice, Fairy or Rock answer.'),
        ('Waves 164, 165', 'Evil Team Admin 3 & Boss 2', 'Final Evil Team Boss fight with a full high-level team.'),
        ('Waves 182, 184, 186, 188', 'Elite Four', 'Four trainers from one region; identify the region on 182 to plan switches.'),
        ('Wave 190', 'Champion', 'Same region as the Elite Four; heal up before 195.'),
        ('Wave 195', 'Rival (Battle 6)', 'Features Mega Rayquaza plus a full 6-Pokémon team; stack X Speed / X Sp. Def in waves 191–194.'),
        ('Wave 200', 'Eternatus → Eternamax', 'Two-phase final boss; see the <a href="/pokerogue/eternatus/">Wave 200 Eternatus guide</a> for moveset and counters.'),
    ]
    parts = [
        ('schedule', 'Classic Mode 1–200 fixed battle schedule',
         '<p>Every Classic run shares the same fixed trainer and boss milestones (v1.12.2.8). Check the table below so you buy X Items and heal 2–4 waves before major spikes like <strong>145, 165, 195 and 200</strong>:</p>'
         + table(['Wave', 'Opponent', 'How to prepare'], waves, 'Classic mode fixed battles')),
        ('team', 'How to build a reliable 10-point starter team',
         '<p>Classic gives you <strong>10 starter points</strong>. A balanced clear team does not need a 9-cost legendary—it needs three clear jobs:</p>'
         + table(['Slot role', 'Recommended picks', 'Job during the 200 waves'], [
             ('1. Primary Carry (3–6 pts)', 'Fuecoco (Skeledirge), Mudkip, Bulbasaur, Sprigatito, Flamigo or a 6–7 pt Legendary', 'Sweeps waves 1–180 so you do not burn cash on healing every wave.'),
             ('2. Utility / Pickup / Pokérus (1–3 pts)', 'Zigzagoon (Pickup), Meowth, or any daily purple-border Pokérus starter', 'Pickup steals free berries and Lucky Eggs; Pokérus grants <strong>1.5× EXP</strong> and spreads to teammates.'),
             ('3. Wave 195 & 200 Answer (2–4 pts)', 'Nacli (Salt Cure), Tinkaton (Fairy/Steel), Excadrill, Magnezone or Bulbasaur (Leech Seed)', 'Handles Rival Mega Rayquaza (195) and drains Eternamax Eternatus (200) through Cosmic Power boosts.'),
         ], 'Classic starter team roles')
         + '<p><strong>Daily Pokérus tip:</strong> Every day at midnight UTC, <strong>5 random starters</strong> get a purple border (Pokérus) on starter select. Bringing even one cheap 1–2 point Pokérus starter keeps your entire party at the level cap without buying Rare Candies.</p>'),
        ('tips', 'Shop, X Items and Biome routing priorities',
         '<ol><li><strong>Grab the Map early:</strong> The Map (Great tier) lets you steer into favorable <a href="/pokerogue/biomes/">Biomes</a> instead of getting stuck in water or ground loops that counter your carry.</li><li><strong>Stack X Items before 145, 195 and 200:</strong> X Speed, X Attack/Sp. Atk and X Sp. Def last 5 waves—buying them on waves 191–194 makes Rival 195 far safer than rerolling for rare items.</li><li><strong>Manage Mystery Encounters carefully:</strong> Events occur between waves 10 and 180; check the <a href="/pokerogue/mystery-encounters/">all 31 Mystery Encounters guide</a> before taking blind risks like Dark Deal or Trash to Treasure.</li><li><strong>After your first clear:</strong> Beating Wave 200 unlocks <a href="/pokerogue/endless-guide/">Endless Mode</a> and awards Egg Vouchers plus Classic Ribbons for every Pokémon on your winning team.</li></ol>'),
    ]
    return render(
        'classic-guide',
        'PokeRogue Classic Mode Guide: 1–200 Fixed Waves & Starter Teams',
        'Beat Classic Mode in PokeRogue with the complete 1–200 fixed battle wave table, 10-point starter team formula, Pokérus rules and X Item timing.',
        'PokeRogue Classic Mode guide: waves 1–200',
        '<strong>Plan around five major spikes: Rival 55, Evil Boss 115, Rival 145 (Rayquaza), Rival 195 (Mega Rayquaza) and Wave 200 (Eternatus).</strong> Spend your 10 starter points on one main carry, one Pickup or purple-border Pokérus utility slot, and a Fairy/Steel or DoT counter for wave 200.',
        parts, '384-mega.png', 'Mega Rayquaza sprite from PokeRogue', '', size=(96, 96), checked='4 December 2026', patch='v1.12.2.8',
    )


def biomes():
    rd = ref_data()
    rows = [(b['biome'], ', '.join(b['exits']) if b['exits'] else 'End of run / loop') for b in rd['biomes']]
    parts = [
        ('map', f'All {len(rows)} Biome connections and exit odds',
         '<p>Every 10 waves in Classic (or 1–4 waves in Endless), your run moves to a connected biome. Holding the <strong>Map</strong> item lets you pick among available exits; exits marked under 100% only appear on that percentage of rolls (v1.12.2.8):</p>'
         + table(['Current Biome', 'Next Biomes (appearance chance)'], rows, 'All 35 PokeRogue biomes and exits')),
        ('loops', 'Best biome loops for hunting specific types',
         table(['Target goal', 'Recommended biome loop', 'Why run this loop'], [
             ('Water / Ice / Dragon / Fairy', 'Town → Lake → Beach → Sea → Seabed → Cave → Lake (or Abyss → Space)', 'High access to Water starters, Dragon/Ice bosses in Ice Cave/Abyss and rare Space spawns.'),
             ('Steel / Electric / Ground', 'Town → Metropolis → Slum → Swamp → Graveyard → Abyss (or Factory → Power Plant / Laboratory)', 'Strong source of Steel-types (Tinkaton/Excadrill/Magnezone) for Wave 200 Eternatus.'),
             ('Grass / Bug / Fairy', 'Town → Plains → Grassy / Tall Grass → Forest → Meadow → Fairy Cave', 'Fastest route to Fairy-types and Leech Seed users early in Classic.'),
             ('Hunting Rare / Space / Wasteland', 'Abyss → Space (50%) or Wasteland (50%); Badlands → Mountain → Volcano', 'Space and Wasteland hold high-cost Dragon, Psychic and Legendary boss tables.'),
         ], 'Popular biome loops')),
        ('rules', 'How the Map item works',
         '<ul><li><strong>Map rarity:</strong> Great-tier shop reward in Classic. Once picked, it stays active for the entire run.</li><li><strong>Optional exits:</strong> A 33% or 50% exit may not be offered even when you hold the Map—plan a backup route back to the loop.</li><li><strong>Wave 191–200:</strong> Classic always forces the transition into <strong>End</strong> at wave 191 regardless of your current biome, leading to <a href="/pokerogue/eternatus/">Wave 200 Eternatus</a>.</li><li>For individual wild spawn tables per biome, see the ' + link('https://wiki.pokerogue.net/biomes:biomes', 'PokéRogue Biomes wiki') + '.</li></ul>'),
    ]
    return render(
        'biomes',
        'PokeRogue Biome Map: All 35 Connections & Transition Odds',
        'Complete PokeRogue biome map for v1.12.2.8: all 35 biome exits, exact transition percentages, Map item rules and best loops for hunting types.',
        'PokeRogue Biome Map: all 35 connections',
        '<strong>Pick the Map item early to choose your next biome every 10 waves in Classic.</strong> Exits listed at 100% are always offered when you hold the Map, while 33% and 50% exits roll randomly at the biome boundary.',
        parts, 'space_bg.png', 'Space biome arena background in PokeRogue', '', size=(320, 180), checked='4 December 2026', patch='v1.12.2.8',
    )


def mystery_encounters():
    rd = ref_data()
    rows = []
    for m in rd['mystery_encounters']:
        name = m['title']
        if m['slug'] == 'dark-deal':
            name = '<a href="/pokerogue/dark-deal/">Dark Deal (full guide →)</a>'
        elif m['slug'] == 'trash-to-treasure':
            name = '<a href="/pokerogue/trash-to-treasure/">Trash to Treasure (full guide →)</a>'
        rows.append((name, m['waves'], m['tier']))
    parts = [
        ('list', f'All {len(rows)} Mystery Encounters and wave ranges',
         '<p>Mystery Encounters appear only in <strong>Classic and Challenge modes</strong> (waves 10–180) and never in Daily or Endless runs. Each encounter has a fixed wave window and rarity tier in v1.12.2.8:</p>'
         + table(['Mystery Encounter', 'Eligible waves', 'Rarity tier'], rows, 'All 31 PokeRogue Mystery Encounters')),
        ('high-stakes', 'High-stakes encounters to watch out for',
         table(['Encounter', 'Main trap or risk', 'Safe default decision'], [
             ('<a href="/pokerogue/dark-deal/">Dark Deal</a>', 'Removes a random party member before giving 5 Rogue Balls and a boss fight.', 'Refuse if losing your carry or wave 200 counter breaks the run.'),
             ('<a href="/pokerogue/trash-to-treasure/">Trash to Treasure</a>', 'Digging applies a permanent 2.5× shop price penalty for the rest of the run.', 'Fight Gigantamax Garbodor if your team can survive Toxic + Stockpile.'),
             ('Weird Dream', 'Replaces your entire party with randomized higher-BST Pokémon and new movesets.', 'Only accept if you want to unlock rare starters/achievements and do not mind losing your planned Wave 200 team.'),
             ('Bug-Type Superfan', 'Offers the Golden Bug Net or a trainer battle; requires careful type matchup check.', 'Take the battle only if you have Fire, Flying or Rock coverage ready.'),
             ('The Winstrate Challenge', 'Back-to-back multi-trainer gauntlet in exchange for Macho Brace.', 'Accept when your carry is healthy and can sweep—Macho Brace accelerates <a href="/pokerogue/candy-passives/">friendship and candy gains</a>.'),
         ], 'High-stakes encounters')),
        ('rules', 'How Mystery Encounter spawning works',
         '<ul><li><strong>Wave window:</strong> Standard Classic runs roll Mystery Encounters between waves 10 and 180, never on fixed trainer/boss waves (like Rival, Gym or Evil Team waves).</li><li><strong>Party checks:</strong> Some events require a minimum party size (2+ for Dark Deal, 3+ for Trash to Treasure) or specific held items/types.</li><li>For full dialogue trees and minor event outcomes, see the ' + link('https://wiki.pokerogue.net/gameplay:mysteryencounters', 'PokéRogue Mystery Encounters wiki') + '.</li></ul>'),
    ]
    return render(
        'mystery-encounters',
        'PokeRogue Mystery Encounters Guide: All 31 Events & Wave Ranges',
        'Check all 31 PokeRogue Mystery Encounters from v1.12.2.8: eligible waves, rarity tiers, high-stakes traps like Dark Deal, Weird Dream and Trash to Treasure.',
        'PokeRogue Mystery Encounters: all 31 events',
        '<strong>Mystery Encounters trigger between waves 10 and 180 in Classic and Challenge runs.</strong> Check the wave window and tier table below before committing to irreversible events like Dark Deal, Trash to Treasure or Weird Dream.',
        parts, 'delibirdy.png', 'Delibird sprite from PokeRogue', '', size=(47, 46), checked='4 December 2026', patch='v1.12.2.8',
    )


def shiny_luck_eggs():
    luck_rows = []
    labels = ['D', 'C', 'C+', 'B-', 'B', 'B+', 'A-', 'A', 'A+', 'A++', 'S', 'S+', 'SS', 'SS+', 'SSS']
    for lv, lbl in enumerate(labels):
        odds = int(128 // ((lv + 4) / 4))
        pct = 4.0 / odds * 100.0
        luck_rows.append((lbl, str(lv), f'4 / {odds}', f'{pct:.2f}%'))
    parts = [
        ('gacha', 'Egg Gacha machine rates and best pick',
         '<p><strong>New players: pull on Shiny UP! first</strong> to raise party Luck for better shop items, or switch to <strong>Legendary UP!</strong> only on days featuring a top carry you want (such as Zacian, Miraidon, Kyogre or Groudon). Exact v1.12.2.8 rates:</p>'
         + table(['Egg Gacha Machine', 'Shiny rate', 'Legendary Egg rate', 'Rare Egg Move rate (Common→Legend)'], [
             ('Move UP!', '1 / 128', '1 / 256 (0.39%)', '1/12, 1/8, 1/6, 1/4 (boosted)'),
             ('Legendary UP!', '1 / 128', '2 / 256 (0.78%)', '1/36, 1/24, 1/12, 1/6'),
             ('Shiny UP!', '1 / 64 (doubled)', '1 / 256 (0.39%)', '1/36, 1/24, 1/12, 1/6'),
         ], 'Egg Gacha comparison')),
        ('eggs', 'Egg tiers, hatch waves and pity thresholds',
         table(['Egg Tier', 'Base pull rate', 'Waves to hatch', 'Pity guarantee (pulls without tier)'], [
             ('Common', '204 / 256 (79.69%)', '10 waves', '—'),
             ('Rare', '44 / 256 (17.19%)', '25 waves', '9 pulls'),
             ('Epic', '7 / 256 (2.73%)', '50 waves', '59 pulls'),
             ('Manaphy', '~1 / 204 eggs', '50 waves (1/8 Manaphy, 7/8 Phione)', '—'),
             ('Legendary', '1 / 256 (2/256 on Legendary UP!)', '100 waves', '412 pulls'),
         ], 'Egg tiers and pity')
         + '<p><strong>Same-Species Candy Eggs:</strong> Buying a starter’s egg with <a href="/pokerogue/candy-passives/">Starter Candies</a> has a <strong>1/12 shiny rate</strong> (1/8 Hidden Ability), increases after 15 hatches, guarantees a shiny by hatch 21, and guarantees a missing shiny variant by the 11th shiny egg.</p>'),
        ('shinies', 'Shiny tiers and wild shiny odds',
         '<p>Wild base shiny rate is <strong>1 / 1024</strong> (64/65536), and shiny Pokémon have a <strong>2× catch rate multiplier</strong>. Whenever a shiny spawns or hatches, its variant tier rolls as:</p>'
         + table(['Shiny Tier', 'Star color', 'Share of shinies', 'Party Luck points'], [
             ('Tier 1 · Common Shiny', 'Yellow star', '60%', '+1 Luck'),
             ('Tier 2 · Rare Shiny', 'Blue star', '30%', '+2 Luck'),
             ('Tier 3 · Epic Shiny', 'Red star', '10%', '+3 Luck'),
         ], 'Shiny tiers and luck')),
        ('luck', 'Party Luck ranks (D to SSS) and shop upgrade odds',
         '<p>Your active party’s shiny Luck points add together up to a cap of <strong>14 (SSS)</strong> (fused Pokémon add both components’ Luck). Each shop item rolls to upgrade one tier at the rate below, and can chain multiple upgrades in a row:</p>'
         + table(['Luck Rank', 'Total Luck points', 'Upgrade roll', 'Per-step upgrade chance'], luck_rows, 'Luck ranks and shop upgrade rates')),
    ]
    return render(
        'shiny-luck-eggs',
        'PokeRogue Shiny, Luck & Egg Gacha Guide: Rates, Pity & Shop Upgrades',
        'Exact v1.12.2.8 PokeRogue Egg Gacha rates, hatch waves, pity counters (9/59/412), Shiny tiers (60%/30%/10%) and D–SSS party Luck shop upgrade odds.',
        'PokeRogue Shiny, Luck & Egg Gacha guide',
        '<strong>Pull Shiny UP! (1/64 shiny) first to build party Luck toward SSS (14 points, 14.29% shop upgrade rate), or switch to Legendary UP! (2/256) on featured carry days.</strong> Egg pity guarantees Rare at 9, Epic at 59 and Legendary at 412 pulls.',
        parts, 'shiny_charm.png', 'Shiny Charm item icon from PokeRogue', '', size=(32, 32), checked='4 December 2026', patch='v1.12.2.8',
    )


def dna_splicers():
    parts = [
        ('rules', 'DNA Splicers inheritance table (First vs Second Pokémon)',
         '<p><strong>DNA Splicers</strong> (Master-tier shop item) permanently merge two party Pokémon into one slot, freeing a team slot and combining Luck. Always check which Pokémon you pick <strong>first (Base)</strong> versus <strong>second (Sacrifice)</strong>:</p>'
         + table(['Attribute', 'Kept from 1st Pokémon (Base)', 'Taken from 2nd Pokémon (Sacrifice)', 'Combined / Averaged'], [
             ('Typing', 'Primary type (Type 1)', 'Secondary type (or primary if mono-type)', 'Single type if both match'),
             ('Ability & Passive', 'Passive ability (if unlocked)', 'Regular Ability (replaces 1st’s ability)', 'Both active at once'),
             ('Base Stats', '—', '—', 'Average of both species’ base stats'),
             ('Level, IVs & Nature', 'Level, IVs and Nature', 'Discarded', '—'),
             ('Moveset & TMs', 'Keeps moves and learnset', 'Adds moves and learnset', 'Access to both move pools'),
             ('Shiny & Luck', '—', '—', 'Both Luck values add together (up to 14 cap)'),
             ('Held Items', 'Keeps held items', 'Transfers held items to fusion', 'Subject to normal stack caps'),
             ('Unsplicing', 'Returns to party alone', '<strong>Permanently lost</strong>', 'Cannot recover 2nd Pokémon'),
         ], 'DNA Splicers inheritance rules')),
        ('templates', 'Best practical DNA Splicer fusions',
         table(['Mode / Goal', '1st Pokémon (Base)', '2nd Pokémon (Sacrifice)', 'Result'], [
             ('Endless Late-Game', 'High-HP Metal Burst / Protect user (e.g., Blissey / Archaludon / Wobbuffet)', 'Sturdy ability holder (e.g., Garganacl / Aggron)', 'Sturdy + Metal Burst + high HP survives hits and reflects lethal damage.'),
             ('Classic Sweeper', 'Fast physical attacker with strong Passive', 'Huge Power / Pure Power (Azumarill / Medicham)', 'Doubles physical Attack while keeping Base speed/Passive.'),
             ('Wave 200 Wall', 'Fairy-type Base (e.g., Tinkaton / Gardevoir)', 'Steel-type or Well-Baked Body (Dachsbun)', 'Immunity to Dragon + Poison or Dragon + Fire against <a href="/pokerogue/eternatus/">Wave 200 Eternatus</a>.'),
             ('Luck Compression', 'Any Shiny support / Pickup user', 'Another Shiny bench Pokémon', 'Combines two shinies into one slot so you keep <a href="/pokerogue/shiny-luck-eggs/">party Luck</a> while freeing space.'),
         ], 'Practical fusion templates')),
        ('warnings', 'Mistakes to avoid before splicing',
         '<ul><li><strong>Unsplicing deletes the second Pokémon:</strong> You can unsplice from Check Team to free the base Pokémon, but the second Pokémon disappears for the rest of the run.</li><li><strong>Do not fuse a weak-stat Pokémon onto your main carry:</strong> Averaging base stats lowers a 150-Attack carry if paired with a low-stat utility Pokémon.</li><li><strong>Evolution pause:</strong> If either component had evolutions paused, the fusion inherits the pause flag—check evolution settings after splicing.</li></ul>'),
    ]
    return render(
        'dna-splicers',
        'PokeRogue DNA Splicers Guide: Fusion Rules, Abilities & Stats',
        'Learn how PokeRogue DNA Splicers work: exact type, ability, passive, base stat, IV, Luck and unsplicing rules plus best Classic and Endless fusions.',
        'PokeRogue DNA Splicers fusion guide',
        '<strong>The 1st Pokémon keeps its Primary Type, Passive, Level, IVs and Nature; the 2nd Pokémon provides the Secondary Type and main Ability; base stats average and Luck values add together.</strong> Unsplicing permanently deletes the 2nd Pokémon.',
        parts, 'dna_splicers.png', 'DNA Splicers item icon from PokeRogue', '', size=(32, 32), checked='4 December 2026', patch='v1.12.2.8',
    )


def candy_passives():
    costs = [
        ('1 pt', '25', '40', '25', '60', '20'),
        ('2 pts', '50', '40', '25', '60', '20'),
        ('3 pts', '75', '35', '20', '50', '15'),
        ('4 pts', '100', '30', '15', '40', '12'),
        ('5 pts', '150', '25', '12', '35', '10'),
        ('6 pts', '200', '20', '10', '30', '8'),
        ('7 pts', '300', '15', '8', '20', '7'),
        ('8 pts', '450', '10', '5', '15', '6'),
        ('9 pts', '450', '10', '5', '15', '6'),
        ('10 pts', '600', '10', '5', '15', '5'),
    ]
    parts = [
        ('table', 'Friendship thresholds and Candy costs by starter cost (1–10)',
         '<p>Every time a starter fills its friendship bar, it earns <strong>1 Starter Candy</strong> and resets the bar. Cheaper starters need less friendship per candy, while expensive legendaries need fewer candies to unlock their Passive and Cost Reductions (v1.12.2.8):</p>'
         + table(['Base starter cost', 'Friendship per Candy', 'Unlock Passive', 'Cost Reduction 1', 'Cost Reduction 2', 'Buy Same-Species Egg'], costs, 'Starter candy and friendship costs')),
        ('farm', 'Fastest way to farm Candies (Classic 3× multiplier)',
         '<p><strong>Farm Starter Candies in Classic Mode, not Endless.</strong> Release v1.12.2.8 applies a <strong>3× candy friendship multiplier in Classic</strong>:</p>'
         + table(['Action', 'Base friendship (Endless)', 'Classic Mode (3× candy gain)'], [
             ('Participate in a battle', '+3', '+9 per battle (18 in double battles with Lures)'),
             ('Feed a Rare Candy', '+6', '+18 per Rare Candy'),
             ('Fainting in battle', '−5', '−5 (avoid letting your candy target faint)'),
             ('Soothe Bell (held item)', '+50% per stack', 'Stacks up to 3× Soothe Bells for massive per-wave candy gains'),
         ], 'Friendship gain rates')
         + '<ol><li>Start a <a href="/pokerogue/classic-guide/">Classic run</a> with your target starter as the lead carry (or paired in double battles).</li><li>Pick <strong>Lures</strong> whenever offered so double battles grant double friendship per wave.</li><li>Stack <strong>Soothe Bells</strong> on the target Pokémon and feed it every Rare Candy you see.</li><li>Hatching or catching duplicates of that species also awards bonus candies directly (with extra candies for shinies and bosses).</li></ol>'),
        ('priority', 'What to unlock first with Starter Candies',
         '<ul><li><strong>1st priority — Passive Ability:</strong> Often transforms a starter’s viability (e.g., Beast Boost, Huge Power, Prankster or Sturdy) for both Classic and Endless.</li><li><strong>2nd priority — Cost Reduction 1:</strong> Lets you fit a carry plus utility/shinies into the 10-point Classic budget.</li><li><strong>3rd priority — Same-Species Eggs:</strong> Best way to hunt a specific starter’s Rare Egg Move and <a href="/pokerogue/shiny-luck-eggs/">1/12 shiny variants</a> once Passive and Cost Reduction are done.</li></ul>'
         '<p><strong>Release v1.12.3.0–v1.12.3.1 balance note:</strong> 20 starters received Egg Move adjustments and 24 species/forms had their Passives updated in v1.12.3.0; Hotfix v1.12.3.1 further corrected Snover and base Abomasnow’s Passive to <strong>Ice Body</strong> (Mega Abomasnow keeps Grassy Surge) and adjusted Egg Moves for Ho-Oh (Beak Blast → Drill Peck), Fletchling (Bulk Up / High Jump Kick → Swords Dance / Close Combat) and Nihilego (Giga Drain → Muddy Water). Verify your target starter’s current Passive in-game before spending candies; the candy and friendship thresholds above are unchanged.</p>'),
    ]
    return render(
        'candy-passives',
        'PokeRogue Candy & Friendship Guide: Passive Costs & Fast Farming',
        'Complete v1.12.2.8 PokeRogue Starter Candy & Friendship table: exact points per candy, Passive unlock and cost reduction prices, plus 3× Classic farming.',
        'PokeRogue Candies, Friendship & Passives guide',
        '<strong>Farm Starter Candies in Classic Mode (3× candy friendship multiplier) using Lures for double battles, Rare Candies (+18 in Classic) and Soothe Bells.</strong> Unlock the Passive Ability first before Cost Reductions or Same-Species Eggs.',
        parts, 'soothe_bell.png', 'Soothe Bell item icon from PokeRogue', '', size=(32, 32), checked='19 December 2026', patch='v1.12.3.1',
    )


def endless_guide():
    parts = [
        ('unlock', 'How to unlock Endless Mode and key differences',
         '<p><strong>Unlock requirement:</strong> Beat Wave 200 in <a href="/pokerogue/classic-guide/">Classic Mode</a> once. Endless removes trainers, Gym Leaders and Mystery Encounters so you can farm shiny encounters, Hidden Abilities, Legendary bosses and Egg Vouchers at high speed:</p>'
         + table(['Feature', 'Classic Mode', 'Endless Mode'], [
             ('Trainers & Mystery Encounters', 'Yes (waves 5–195)', 'None (wild battles and bosses only)'),
             ('Fixed boss milestones', '182–190 E4/Champ, 195 Rival, 200 Eternatus', 'Every 50 waves: Paradox Boss · Every 250 waves: Eternatus / Eternamax (uncatchable)'),
             ('Biome length', '10 waves per biome', '1–4 waves per biome (no Map item)'),
             ('Candy friendship multiplier', '3× candy gain', '1× (farm candies in Classic instead)'),
             ('Enemy Token scaling', 'None', 'Enemies gain stacking Damage, Damage Reduction, Endure, Status and Recovery Tokens'),
         ], 'Classic vs Endless')),
        ('phases', 'Two-phase Endless strategy (Waves 1–5850)',
         '<p>Because enemy Damage Reduction and Damage Tokens stack endlessly, even a level-capped Legendary carry stops one-shotting bosses around waves <strong>2,000–3,000</strong>. Plan your run in two stages:</p>'
         + table(['Stage', 'Waves', 'Team setup', 'Goal'], [
             ('Phase 1 · Hyper Carry', '1 – 2,500', '1 high-BST Carry (Zacian, Miraidon, Kyogre, Groudon, Reshiram) + Pickup + Honey Gather + Shinies for SSS Luck', 'Reach 4× Shiny Charms, 4× Ability Charms, Lock Capsule, Healing Charms and build your late-game fusion.'),
             ('Phase 2 · Late-Game Pivot', '2,500 – 5,850', 'Sturdy + Metal Burst (via <a href="/pokerogue/dna-splicers/">DNA Splicers</a>) or DoT (Leech Seed + Salt Cure + Soak + Curse) + Run Away utility', 'Ignore enemy Defense/Damage Reduction tokens via fixed/percentage damage; use Run Away on non-shiny wild waves.'),
         ], 'Endless two-phase plan')),
        ('items', 'Must-pick Endless shop items',
         '<ol><li><strong>Lock Capsule (Rogue tier):</strong> Essential once you have high <a href="/pokerogue/shiny-luck-eggs/">party Luck</a>—locks reward rarity while rerolling for Shiny Charms and DNA Splicers.</li><li><strong>Shiny Charms (up to 4) & Ability Charms (up to 4):</strong> Primary reason to play Endless; stack early while shop costs are low.</li><li><strong>Candy Jars + Rare Candies:</strong> Over-level your Phase 1 carry far past the wave cap to extend how long raw damage works.</li><li><strong>Grip Claws, Multi-Lens & King’s Rocks:</strong> Steal berries/items and stack flinch checks during Phase 1; remove Multi-Lens before switching to Metal Burst.</li></ol>'),
    ]
    return render(
        'endless-guide',
        'PokeRogue Endless Mode Guide: Unlock, Tokens & Late-Game Strategy',
        'Unlock PokeRogue Endless Mode, understand 50/250 boss waves and enemy Tokens, and transition from a Phase 1 carry to Sturdy Metal Burst or DoT.',
        'PokeRogue Endless Mode guide',
        '<strong>Beat Classic Mode once to unlock Endless, use one over-leveled Legendary carry plus Shinies for waves 1–2,500, then transition to Sturdy + Metal Burst or DoT (Salt Cure / Leech Seed / Curse) once enemy Tokens outscale direct damage.</strong>',
        parts, '890-eternamax.png', 'Eternamax Eternatus sprite from PokeRogue', '', size=(95, 95), checked='4 December 2026', patch='v1.12.2.8',
    )


def manifest():
    m = json.loads((ROOT / 'data/pokerogue-pages.json').read_text(encoding='utf8'))
    m['by'] = {p['slug']: p for p in m['pages']}
    return m


HOME = {
    'title': 'PokeRogue: Play Online & Encounter Guides',
    'description': 'Load the original PokeRogue browser game, sign in to start a run, and find guides for mobile versions, Dark Deal and Trash to Treasure encounter choices.',
    'image': 'original-menu.png',
}
CHEAT = [
    ('Dark Deal appears', 'From wave 30 in the Mystery Encounter window, with at least two party members. <a href="/pokerogue/dark-deal/#availability">Eligibility details →</a>'),
    ('Dark Deal costs', 'A random party member is removed. You get five Rogue Balls and a catchable boss. <a href="/pokerogue/dark-deal/#choose">Accept or refuse →</a>'),
    ('Trash to Treasure appears', 'From wave 100 with at least three party members, at most once per run. <a href="/pokerogue/trash-to-treasure/#recognize">Limits →</a>'),
    ('Dig for Valuables', 'Leftovers and Shell Bell, but shop items and rerolls cost 2.5× for the rest of the run. <a href="/pokerogue/trash-to-treasure/#budget">Price penalty →</a>'),
    ('Investigate Further', 'A Garbodor boss fight that opens with Toxic and Stockpile, then a reward choice. <a href="/pokerogue/trash-to-treasure/#battle">Prepare →</a>'),
]


def homepage():
    from hub_components import Hub
    m = manifest()
    h = Hub(m, BASE, 'pr', '/assets/pokerogue', thumb_dir='')
    bg = ''
    hero = h.hero(
        kicker='Turn-based Pokémon roguelite · Independent guides', title='PokeRogue ', sub='play online &amp; encounter guides',
        deck='Build a team, battle through Classic or Endless runs, and weigh the choices you cannot take back. Open the original browser game in its own tab; a game account is required.',
        status=['Browser game · Account required', 'Release v1.12.3.1 checked', 'Updated 19 Dec 2026', 'Unofficial fan guide'],
        actions=[('Play on pokerogue.net ↓', '#play', False), ('Pick a guide', '#guides', True)], bg_attr=bg)
    cards = h.cards(heading='Pick the job you have right now', bg_attr=bg)
    cheat = h.cheat(m['preview']['title'], m['preview']['intro'], CHEAT, bg_attr=bg)
    play = (
        '<section class="pr-band pr-start" id="play"><div class="pr-start-grid"><div><h2>Play on pokerogue.net</h2>'
        '<p>Open the original game in its own tab to sign in, register and continue your run.</p>'
        '<p><a class="button" href="https://pokerogue.net/" target="_blank" rel="noopener noreferrer">Play on pokerogue.net ↗</a></p>'
        '<p class="pr-entry-note">Sign-in, registration and saves are managed by the original game. Keep this guide open in a separate tab.</p></div>'
        '<figure class="game-image"><img src="/assets/pokerogue/original-menu.png" width="1280" height="720" alt="Original PokeRogue account screen" loading="lazy"></figure></div></section>'
    )
    start = (
        '<section class="pr-band" id="start"><h2>Start with the original game</h2><ol><li>Choose Play on pokerogue.net above. The original game opens in a new tab.</li>'
        '<li>Use your PokeRogue account or choose the original game’s registration option. This is an account-based game, not a guest-play demo.</li>'
        '<li>Follow the original game’s menus to begin or continue your run. Keep this guide tab open to check encounter choices, wave milestones and biome exits.</li></ol>'
        '<p>On a small screen, use touch controls and landscape view. For browser shortcuts, controls, crash fixes and community offline-app differences, use the '
        '<a href="/pokerogue/mobile/">mobile guide</a>. Do not assume a community app shares the web game’s account or saves.</p></section>'
    )
    about = (
        '<section class="pr-band" id="about-game"><h2>About this game entry</h2><p>PokéRogue is a fan-made, turn-based Pokémon roguelite by the Pagefault Games project. '
        'This independent page links to the original ' + link('https://pokerogue.net/', 'pokerogue.net') + ' game; Megabonk.org does not operate the game, accounts or saves. '
        'It is a different game from <strong>Pokémon Emerald Rogue</strong> (a GBA ROM hack) and from <strong>PokeBonk</strong> (a real-time survivors-like fan game).</p>'
        '<p>Checked 19 December 2026 against release v1.12.3.1 and the '
        + link('https://github.com/pagefaultgames/pokerogue', 'project repository') + '. Pokémon names and artwork belong to their respective owners.</p></section>'
    )
    first_run = (
        '<section class="pr-band" id="first-run"><h2>Choose your first run</h2>'
        '<p><strong>Classic (200 waves):</strong> Pick one main carry, add a Pickup or daily purple-border Pokérus starter (5 random starters each day grant 1.5× EXP), and bring a Fairy/Steel or DoT counter for Wave 200. See the full <a href="/pokerogue/classic-guide/">Classic Mode 1–200 guide</a>.</p>'
        '<p><strong>Daily Run (50 waves):</strong> Everyone starts with the same seeded team across five biomes. The seed resets at midnight UTC, and a run saved before rollover can still be finished.</p>'
        '<p><strong>Biomes &amp; Endless:</strong> Grab the Map item in Classic to steer through all <a href="/pokerogue/biomes/">35 biome connections</a>. Beat Wave 200 once to unlock <a href="/pokerogue/endless-guide/">Endless Mode</a>.</p>'
        '<p><strong>Menu &amp; Eggs:</strong> Press M or Esc to open the menu, or X/Backspace to cancel. Spend vouchers in Egg Gacha—see exact pull rates, pity and D–SSS Luck in the <a href="/pokerogue/shiny-luck-eggs/">Shiny, Luck &amp; Eggs guide</a>.</p></section>'
    )
    resources = (
        '<section class="pr-band" id="community"><h2>Updates and community help</h2><p>For game changes, check the '
        + link('https://github.com/pagefaultgames/pokerogue/releases', 'project release notes')
        + '. Check the ' + link('https://discord.gg/pokerogue', 'project Discord')
        + ' for announcements and account support.</p></section>'
    )
    body = hero + cards + cheat + play + start + first_run + h.updates(bg_attr=bg) + h.groups(bg_attr=bg) + about + resources + h.faq(bg_attr=bg)
    return f'<main class="wrap" id="main">{body}</main>', h.faq_questions()


def ads(html):
    return html.replace('</head>', AD + '</head>', 1)


GUIDE_BUILDERS = [
    ('mobile', mobile),
    ('dark-deal', dark),
    ('trash-to-treasure', trash),
    ('eternatus', eternatus),
    ('gimmighoul', gimmighoul),
    ('form-items', forms),
    ('classic-guide', classic_guide),
    ('endless-guide', endless_guide),
    ('biomes', biomes),
    ('mystery-encounters', mystery_encounters),
    ('shiny-luck-eggs', shiny_luck_eggs),
    ('dna-splicers', dna_splicers),
    ('candy-passives', candy_passives),
]


def build():
    main, questions = homepage()
    register_seo(questions)
    html = ads(shell(BASE, HOME, 'pr-hub', '<link rel="stylesheet" href="/assets/pokerogue/hub.css?v=20261122">', main, 'website'))
    write_html(ROOT / 'pokerogue/index.html', html, encoding='utf8')
    for slug, fn in GUIDE_BUILDERS:
        p = ROOT / 'pokerogue' / slug / 'index.html'
        p.parent.mkdir(parents=True, exist_ok=True)
        write_html(p, ads(fn()), encoding='utf8')
    from pokerogue_trust import build as build_trust
    build_trust(shell)
    privacy()
    # 导航、面包屑、相关任务、页脚与登记来自 data/pokerogue-pages.json（02 §2.6、§5.2）
    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'register_page.py'), str(ROOT), 'pokerogue'], check=True, stdout=subprocess.DEVNULL)
    from game_seo import edit as seo_edit  # register_page 追加头部标记后，保持 SEO 编辑器幂等
    for fp in (ROOT / 'pokerogue').rglob('index.html'):
        t0 = fp.read_text(encoding='utf8')
        n0 = seo_edit(fp, t0)
        if n0 != t0:
            fp.write_text(n0, encoding='utf8', newline='\n')
    print(f'Built PokeRogue home, {len(GUIDE_BUILDERS)} guides and About/Contact')


def register_seo(questions):
    """首页 FAQ 登记到 data/game-seo.json（可见问答与 FAQPage 同源），新页补进 pages_list.txt（只追加）。"""
    f = ROOT / 'data/game-seo.json'
    d = json.loads(f.read_text(encoding='utf8'))
    d['pages']['pokerogue/index.html'] = {
        'questions': list(questions),
        'faq_review': 'Hub FAQ from data/pokerogue-pages.json (v3.26 F9); visible answers and FAQPage share one source (2026-12-04).',
        'language_review': 'No equivalent language page identified; do not map unrelated topics.',
        'reviewed_candidates': list(questions),
    }
    new = json.dumps(d, ensure_ascii=False, indent=2) + '\n'
    if f.read_text(encoding='utf8') != new:
        f.write_text(new, encoding='utf8')
    pl = ROOT / 'pages_list.txt'
    text = open(pl, encoding='utf8', newline='').read()
    all_slugs = (
        'about', 'contact', 'eternatus', 'gimmighoul', 'form-items',
        'classic-guide', 'endless-guide', 'biomes', 'mystery-encounters',
        'shiny-luck-eggs', 'dna-splicers', 'candy-passives',
    )
    add = ''.join(f'https://megabonk.org{BASE}{s}/\r\n' for s in all_slugs if f'{BASE}{s}/' not in text)
    if add:
        with open(pl, 'a', encoding='utf8', newline='') as out:
            out.write(add)


def privacy():
    """站级隐私页为本专区保留一节（02 §5.1），已有则不重复。"""
    f = ROOT / 'privacy-policy.html'
    s = open(f, encoding='utf8', newline='').read()
    if 'id="pokerogue"' in s:
        return
    section_html = (
        '<h2 id="pokerogue">PokeRogue guides</h2><p>Reviewed 22 November 2026. These pages host no game client, account or save and embed no third-party game window. '
        'The Play button and the source links open pokerogue.net, GitHub or the community wiki in a new tab only when you click them, and that site then applies its own privacy practices; '
        'sign-in and saves are handled entirely by the original game. Ordinary guide pages inherit this site’s existing AdSense loader and site-wide Umami analytics described here; '
        'About and Contact carry no advertising. Cloudflare hosting and possible performance measurement are described above.</p>'
    )
    marker = '<h2 id="midgard-survivors">'
    if marker not in s:
        raise SystemExit('privacy-policy.html: marker section not found')
    with open(f, 'w', encoding='utf8', newline='') as out:  # 保持原换行，不经 write_html 重排
        out.write(s.replace(marker, section_html + marker, 1))


if __name__ == '__main__':
    build()
