"""Editorial task answers, single-entity deep guides, and parametrized tool links.
Recipe facts live in ball_x_pit_data; gameplay frames live in /assets/ball-x-pit/frames/."""
from html import escape as e
from urllib.parse import quote

P = '/ball-x-pit/'

def link(slug, label):
    return f'<a href="{P}{slug}/">{label} →</a>'

def evo_url(target, set_name=None, carried=None):
    parts = [f'target={quote(target)}']
    if set_name:
        parts.append(f'set={quote(set_name)}')
    if carried:
        parts.append(f'carried={quote(",".join(carried))}')
    return f'{P}evolutions/?' + '&'.join(parts)

def passive_url(target):
    return f'{P}passive-evolutions/?target={quote(target)}'

def new_evo_url(set_name=None, target=None):
    parts = []
    if set_name:
        parts.append(f'set={quote(set_name)}')
    if target:
        parts.append(f'target={quote(target)}')
    return f'{P}new-evolutions/' + ('?' + '&'.join(parts) if parts else '')

def char_url(release=None, character=None, q=None):
    parts = []
    if release:
        parts.append(f'release={quote(release)}')
    if character:
        parts.append(f'character={quote(character)}')
    if q:
        parts.append(f'q={quote(q)}')
    return f'{P}characters/' + ('?' + '&'.join(parts) if parts else '')

def build_url(role=None, hero=None):
    parts = []
    if role:
        parts.append(f'role={quote(role)}')
    if hero:
        parts.append(f'hero={quote(hero)}')
    return f'{P}builds/' + ('?' + '&'.join(parts) if parts else '')

def combo_url(goal=None, hero=None, anchor=''):
    parts = []
    if goal:
        parts.append(f'goal={quote(goal)}')
    if hero:
        parts.append(f'hero={quote(hero)}')
    return f'{P}best-character-combinations/' + ('?' + '&'.join(parts) if parts else '') + (f'#{anchor}' if anchor else '')

def layout_url(preset=None):
    return f'{P}base-layout/' + (f'?preset={quote(preset)}' if preset else '')

def paras(*texts):
    return ''.join('<p>' + s + '</p>' for s in texts)

def items(*texts):
    return '<ol>' + ''.join('<li>' + s + '</li>' for s in texts) + '</ol>'

def bullets(*texts):
    return '<ul>' + ''.join('<li>' + s + '</li>' for s in texts) + '</ul>'

def table(head, rows):
    return ('<div class="table-wrap"><table><thead><tr>'
            + ''.join('<th scope="col">' + x + '</th>' for x in head)
            + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join('<td>' + x + '</td>' for x in row) + '</tr>' for row in rows)
            + '</tbody></table></div>')

FRAME_DIMS = {
    'boss-sabertooth': (800, 447),
}

def frame_img(stem, alt, eager=False):
    w, h = FRAME_DIMS.get(stem, (800, 450))
    load = ' fetchpriority="high"' if eager else ' loading="lazy"'
    return f'<img src="/assets/ball-x-pit/frames/{stem}.webp" width="{w}" height="{h}" alt="{e(alt, quote=True)}" decoding="async"{load}>'

def media_grid(cards):
    out = []
    for stem, alt, heading, body in cards:
        out.append(
            f'<div class="media-card">{frame_img(stem, alt)}'
            f'<div class="card-body"><h3>{e(heading)}</h3><p>{body}</p></div></div>'
        )
    return '<div class="media-grid">' + ''.join(out) + '</div>'

def loadout_card(title, pill, slots, summary_html, actions=None):
    slot_html = ''.join(
        f'<div class="loadout-slot">{frame_img(img, "", eager=True)}<div>'
        f'<div class="slot-k">{e(k)}</div><div class="slot-v">{e(v)}</div>'
        f'<div class="slot-n">{e(n)}</div></div></div>'
        for img, k, v, n in slots
    )
    act_html = action_strip(actions) if actions else ''
    return (
        f'<section class="loadout" aria-label="{e(title, quote=True)}">'
        f'<div class="loadout-head"><span class="loadout-title">{e(title)}</span>'
        f'<span class="budget-pill">{e(pill)}</span></div>'
        f'<div class="loadout-grid">{slot_html}</div>'
        f'<p class="loadout-summary">{summary_html}</p>{act_html}</section>'
    )

def action_strip(links):
    chips = []
    for idx, (href, label) in enumerate(links):
        cls = ' class="primary-chip"' if idx == 0 else ''
        chips.append(f'<a{cls} href="{e(href, quote=True)}">{e(label)}</a>')
    return '<nav class="action-strip" aria-label="Next actions">' + ''.join(chips) + '</nav>'

def faq_block(qa_pairs):
    return '<div class="faq-list">' + ''.join(
        f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>'
        for q, a in qa_pairs
    ) + '</div>'

def spec(slug, title, desc, h1, answer, parts, related, actions=None, lead_html='', og_frame=None, faq_items=None):
    return dict(
        slug=slug, title=title, desc=desc, h1=h1, answer=answer, parts=parts,
        related=related, actions=actions or [], lead_html=lead_html,
        og_frame=og_frame, faq_items=faq_items or []
    )

def pages():
    cohab_faq = [
        ('What is The Cohabitants starting ball in Ball x Pit?',
         'The Cohabitants start every run with Brood Mother, making Maggot (Brood Mother + Cell) and Mosquito King (Vampire + Brood Mother) the fastest opening evolution branches.'),
        ('Why do The Cohabitants deal half damage per ball?',
         'Every shot fired by The Cohabitants is mirrored horizontally across the vertical center—aiming front-right fires the twin volley front-left—doubling projectile count on screen while halving per-ball base damage so hit-volume and status builds outperform raw single-hit setups.'),
        ('Who is the best Matchmaker partner for The Cohabitants?',
         'The Flagellant is the safest all-round partner for sustained baby-ball bounce pressure, while The Itchy Finger maximizes fire rate and The Repentant scales bounce damage to offset the half-damage penalty.'),
        ('Can The Cohabitants pair with The Empty Nester?',
         'Avoid pairing The Cohabitants with The Empty Nester if you are building around Brood Mother and Maggot, because Empty Nester disables default baby-ball generation.')
    ]

    sisyphus_faq = [
        ('Why does Makeshift Sisyphus deal zero direct hit damage?',
         'The Makeshift Sisyphus trades away direct ball impact damage in exchange for 4x Area of Effect and status effect damage, turning Burn, Earthquake, Radiation, and AoE explosions into primary room clearers.'),
        ('Why pair Makeshift Sisyphus with The Empty Nester?',
         'Both heroes remove default baby balls and push all power into high-impact special balls: Empty Nester fires multiple copies of your special balls rapidly while Sisyphus multiplies every AoE and status tick by 4x.'),
        ('Which evolution should Sisyphus + Empty Nester build first?',
         'Finish Magma (Burn + Earthquake) or Bomb (Burn + Iron) before the first boss, then extend Bomb + Poison into Nuclear Bomb or combine Landslide + Water into Mudslide on Risen Ballbylon stages.'),
        ('Who replaces Empty Nester if I have not unlocked Single Family Home yet?',
         'Pair Makeshift Sisyphus with The Physicist for rapid AoE bounce cycles, or pair Empty Nester with The Sentinel in Risen Ballbylon for 360-degree special-ball targeting.')
    ]

    bosses_faq = [
        ('How many bosses are in Ball x Pit including Risen Ballbylon?',
         'Ball x Pit has 12 main stage bosses in total: 8 base-game pit bosses ending with The Moon in Vast x Void, plus 4 Risen Ballbylon sky-layer bosses ending with The Eight Greats in The Outstretched x Spire.'),
        ('Why are my balls bouncing off Skeleton King without dealing damage?',
         'Skeleton King only takes health damage on its crown weak point while the lower skeletal arms and ribcage reflect projectiles; bank side-wall shots above the arms or use piercing lines to clip the crown directly.'),
        ('What are the best boss-killer evolutions for NG+ and Fast 9?',
         'Hemorrhage (Bleed + Iron) paired with high-hit catalysts like Maggot, plus Nuclear Bomb (Bomb + Poison) and Radiation Beam (Poison + Laser), scale reliably against high-HP NG+ and Fast 9 bosses.'),
        ('How do I unlock the 4 Risen Ballbylon sky bosses?',
         'Own the Risen Ballbylon expansion and complete the base-game campaign through Vast x Void first; the town lift then ascends into The Flooded x Sewers, Shadowed x Alleys, Castle x Ramparts, and Outstretched x Spire.')
    ]

    combo_faq = [
        ('What is the best character combination in Ball x Pit?',
         'For Fast 9 and NG+ clears, Makeshift Sisyphus + Empty Nester is the strongest 4x AoE nuke pair, while The Cohabitants + The Flagellant dominates mirrored baby-ball swarm and sustain runs. For Risen Ballbylon sky stages, pair The Sentinel + The Shade for 360-degree backstab crits.'),
        ('Who is the best partner for The Ballbearer in Ball x Pit?',
         'The Spendthrift is the strongest Matchmaker partner for The Ballbearer because it fires your entire doubled ball lineup in one burst. The Embedded is the safest alternative for universal piercing, while Makeshift Sisyphus scales AoE damage without needing passives.'),
        ('How do you play two characters at once in Ball x Pit?',
         'Unlock and finish constructing the Matchmaker building in town via Harvest. Once built, character select lets you pair any two unlocked heroes, combining their starting balls and passive perks while crediting stage clears to both characters.'),
        ('What is the easiest character combination for consistent clears?',
         'The Physicist + The Repentant is the most forgiving all-round combination: high bounce velocity feeds compounding wall-bounce damage without requiring rare multi-step evolutions.'),
        ('Which character combinations should you avoid?',
         'Never pair The Ballbearer with The Hoary Hoarder (Ballbearer removes all passive slots, wasting Hoarder’s 8-passive kit) and avoid pairing The Cohabitants with The Empty Nester if you plan to scale Brood Mother and Maggot baby balls.')
    ]

    new_evo_faq = [
        ('How many new evolutions are in the Risen Ballbylon DLC?',
         'Risen Ballbylon adds 20 new ball evolutions built around four new base balls—Beast, Force, Water, and Wood—bringing the game to 89 ball evolutions total, plus 2 new passive evolutions (Mystic Dipper and Eyeless Spyglass).'),
        ('How do you make Mudslide in Risen Ballbylon?',
         'Combine Level 3 Landslide (Stone + Earthquake) with Level 3 Water at a fusion core, or use the alternate route Sandstorm (Earthquake + Wind) plus Water.'),
        ('Why are some Risen Ballbylon passives not appearing in my runs?',
         'Several expansion passives, including components for Eyeless Spyglass and Mystic Dipper, only enter the level-up pool when running specific characters. Rotate active heroes and avoid The Ballbearer, who disables passive slots completely.'),
        ('How many ball evolutions did the free updates add before Risen Ballbylon?',
         'The three free content updates added 27 ball evolutions in total: Regal added 7 (Stone lines), Shadow added 10 (Time and multi-step chains like Reaper and X Ray), and Naturalist added 10 (Flesh lines and four-input Elemental).')
    ]

    base_layout_faq = [
        ('What is the optimal base layout in Ball x Pit?',
         'Cluster 7 Gold Mines in a 3-3-1 inverted U directly outside the lift for Harvest gold bursts, center Veteran’s Hut inside a compact character-house ring for the +30% XP aura, group infinite buildings like Capitolium and Grand Museum beside stat buffers, and line outer cliffs with tight production mazes instead of open space.'),
        ('How do you reset Harvest gold-farming costs in Ball x Pit?',
         'When extra Harvest fees climb too high, enter any pit stage and let your character die immediately. Returning to town resets Harvest timing and base costs so you can repeat the Gold Mine horseshoe loop without overpaying.'),
        ('Where should I place Veteran’s Hut in my town layout?',
         'Place Veteran’s Hut at the center of your residential district so every character house fits inside its +30% XP aura radius, leaving a nearby gap if you still need to slot in the 8 Risen Ballbylon DLC houses.'),
        ('How do you stop Crystal Monoliths from breaking in Risen Ballbylon?',
         'Place every Crystal Monolith within 4 tiles of Sentinel’s Guard House so harvesting never shatters them, then add Unwalled Garden (+45% regrowth) and Chiseled Dwelling (auto-harvest every 10 minutes) in the same block.')
    ]

    return [
        # --- NEW SINGLE-ENTITY PAGE 4: BEST CHARACTER COMBINATIONS & BALLBEARER PARTNERS (F2/F4) ---
        spec(
            'best-character-combinations',
            'Ball x Pit Best Character Combinations & Matchmaker Duos',
            'Best Ball x Pit character combinations for Matchmaker runs: top base & Risen Ballbylon duos, best Ballbearer partners, anti-synergies, and filter.',
            'Best Character Combinations in Ball x Pit',
            'After building the Matchmaker in town, the strongest Ball x Pit character combinations align two complementary rules: Makeshift Sisyphus + Empty Nester for 4x AoE Fast 9 clears, The Cohabitants + The Flagellant for mirrored baby-ball swarms, The Sentinel + The Shade for Risen Ballbylon backstab crits, and The Ballbearer + The Spendthrift (or Embedded) to unload doubled ball slots without passive items.',
            [
                ('duo-finder', 'Filter all 10 top Matchmaker character combinations', '@duo-finder'),
                ('combo-table', 'All 10 best character combinations by goal',
                 media_grid([
                     ('sisyphus-en-roster', 'The Empty Nester and Makeshift Sisyphus paired together in the level-up HUD in Ball x Pit',
                      'S-Tier Fast 9: Sisyphus + Empty Nester', f'Strips baby balls to cycle 4x AoE Nuclear Bomb and Magma volleys—see the <a href="{P}sisyphus-empty-nester-build/">full Sisyphus + Empty Nester build →</a>.'),
                     ('cohabitants-mirror', 'The Cohabitants and Flagellant firing twin mirrored volleys down the desert stage',
                      'S-Tier Swarm: Cohabitants + Flagellant', f'Doubles hit count via horizontal mirroring and endless bounces—see the <a href="{P}cohabitants-build/">full Cohabitants build →</a>.'),
                     ('boss-shield-knight', 'Shield Knight sky boss arena in The Castle x Ramparts during a Risen Ballbylon run',
                      'DLC Backstab: Sentinel + Shade', f'360-degree Sentinel aim plus Shade rear crits bypass frontal shields with <a href="{evo_url("Misfortune", set_name="Risen Ballbylon")}">Misfortune →</a>.'),
                     ('fusion-core-action', 'Fusion Core evolution interface combining three Level 3 balls in Ball x Pit',
                      'Ballbearer + Spendthrift Volley', 'Doubled ball slots turn Spendthrift’s full-arsenal volley into an instant multi-evolution screen wipe.')
                 ]) + table(['Tier & Goal', 'Character combination', 'Core evolutions (click to plan)', 'Why the pairing works'], [
                     ['S-Tier · Fast 9 & NG+', f'<a href="{P}sisyphus-empty-nester-build/"><strong>Makeshift Sisyphus + Empty Nester</strong></a>',
                      f'<a href="{evo_url("Magma", carried=["Earthquake"])}">Magma</a>, <a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a>, <a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide</a>',
                      'Removes baby balls and funnels multi-copy special volleys into 4x AoE and status scaling'],
                     ['S-Tier · Swarm & Sustain', f'<a href="{P}cohabitants-build/"><strong>The Cohabitants + The Flagellant</strong></a>',
                      f'<a href="{evo_url("Maggot", carried=["Brood Mother"])}">Maggot</a>, <a href="{evo_url("Soul Sucker")}">Soul Sucker</a>, <a href="{evo_url("Hemorrhage")}">Hemorrhage</a>',
                      'Mirrored twin volleys plus extended bounce loops flood the arena with baby-ball and Bleed procs'],
                     ['A-Tier · Risen DLC Crit', '<strong>The Sentinel + The Shade</strong>',
                      f'<a href="{evo_url("Misfortune", set_name="Risen Ballbylon")}">Misfortune</a>, <a href="{evo_url("Assassin")}">Assassin</a>, <a href="{evo_url("Sniper", set_name="Shadow")}">Sniper</a>',
                      'Sentinel aims 360° while Shade triggers rear critical hits, bypassing frontal guards on sky bosses'],
                     ['A-Tier · Ballbearer #1', '<a href="#ballbearer-partners"><strong>The Ballbearer + The Spendthrift</strong></a>',
                      f'<a href="{evo_url("Vampire Lord")}">Vampire Lord</a>, <a href="{evo_url("Nosferatu")}">Nosferatu</a>, <a href="{evo_url("Satan")}">Satan</a>',
                      'Spendthrift fires Ballbearer’s doubled ball arsenal in one massive simultaneous screen-clearing volley'],
                     ['A-Tier · Ballbearer #2', '<a href="#ballbearer-partners"><strong>The Ballbearer + The Embedded</strong></a>',
                      f'<a href="{evo_url("Noxious", carried=["Poison"])}">Noxious</a>, <a href="{evo_url("Soul Sucker")}">Soul Sucker</a>, <a href="{evo_url("Radiation Beam")}">Radiation Beam</a>',
                      'Built-in enemy piercing fixes crowd bottlenecks when Ballbearer cannot equip Ghostly Corset'],
                     ['A-Tier · Piercing Crit', '<strong>The Embedded + The Shade</strong>',
                      f'<a href="{evo_url("Noxious", carried=["Poison"])}">Noxious</a>, <a href="{evo_url("Radiation Beam")}">Radiation Beam</a>',
                      'Embedded pierces straight through front lines so Shade’s critical hits land across the full pit'],
                     ['A-Tier · Easy Clear', '<strong>The Physicist + The Repentant</strong>',
                      f'<a href="{evo_url("Bomb")}">Bomb</a>, <a href="{evo_url("Magma")}">Magma</a>, <a href="{evo_url("Glacier")}">Glacier</a>',
                      'High bounce frequency compounds Repentant’s wall-bounce damage bonus for reliable low-RNG clears'],
                     ['A-Tier · Rapid Bounce', '<strong>The Itchy Finger + The Shieldbearer</strong>',
                      f'<a href="{evo_url("Hemorrhage")}">Hemorrhage</a>, <a href="{evo_url("Storm")}">Storm</a>',
                      'Maximum fire rate feeds Shieldbearer’s bounce-catch amplification for aggressive board control'],
                     ['A-Tier · Early 4x AoE', '<strong>Makeshift Sisyphus + The Juggler</strong>',
                      f'<a href="{evo_url("Overgrowth", carried=["Earthquake"])}">Overgrowth</a>, <a href="{evo_url("Flash")}">Flash</a>, <a href="{evo_url("Magma")}">Magma</a>',
                      'Earthquake + Lightning starters scale immediately off 4x AoE before you unlock Single Family Home'],
                     ['A-Tier · Endless Safe', '<strong>The Shieldbearer + The Tunneler</strong>',
                      f'<a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a>, <a href="{evo_url("Nosferatu")}">Nosferatu</a>',
                      'High HP pool, built-in magnet pickup, and steady bounce scaling hold up in long Endless loops']
                 ])),
                ('ballbearer-partners', 'Best Ballbearer partners (twice as many balls, zero passives)',
                 paras(
                     f'Unlocked via Ball House from the Naturalist update, <strong>The Ballbearer</strong> carries a strict trade-off: <strong>twice as many ball slots, but zero passive slots</strong>. You cannot equip passive healing (Everflowing Goblet, Soul Reaver), passive piercing (Ghostly Corset), or passive crit buffs—so your Matchmaker partner must supply firing throughput, piercing, or innate damage scaling directly.'
                 ) + table(['Rank', 'Best Ballbearer partner', 'How it solves Ballbearer’s 0-passive limit', 'Priority evolutions to fill extra slots'], [
                     ['1st (Highest burst)', '<strong>The Spendthrift</strong>',
                      'Unleashes your entire doubled ball roster in a single synchronized volley instead of waiting on slow sequential cycles',
                      f'<a href="{evo_url("Vampire Lord")}">Vampire Lord</a> + <a href="{evo_url("Nosferatu")}">Nosferatu</a> + <a href="{evo_url("Satan")}">Satan</a> + <a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a>'],
                     ['2nd (Safest utility)', '<strong>The Embedded</strong>',
                      'Grants built-in piercing to every ball in your oversized inventory, replacing the missing Ghostly Corset passive',
                      f'<a href="{evo_url("Noxious", carried=["Poison"])}">Noxious</a> + <a href="{evo_url("Soul Sucker")}">Soul Sucker</a> + <a href="{evo_url("Radiation Beam")}">Radiation Beam</a>'],
                     ['3rd (Raw AoE scaling)', '<strong>The Makeshift Sisyphus</strong>',
                      'Replaces missing passive damage multipliers with 4x AoE and status scaling across every explosion and DoT cloud',
                      f'<a href="{evo_url("Magma", carried=["Earthquake"])}">Magma</a> + <a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a> + <a href="{evo_url("Sun")}">Sun</a> + <a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide</a>'],
                     ['4th (Backline crit)', '<strong>The Shade</strong>',
                      'Adds built-in critical chance from the rear to make up for having zero crit passives on long multi-chain runs',
                      f'<a href="{evo_url("Assassin")}">Assassin</a> + <a href="{evo_url("Soul Sucker")}">Soul Sucker</a> + <a href="{evo_url("Hemorrhage")}">Hemorrhage</a>']
                 ]) + bullets(
                     f'<strong>Mandatory ball sustain:</strong> With zero passive slots, always build at least one healing ball early—<a href="{evo_url("Vampire Lord")}">Vampire Lord</a>, <a href="{evo_url("Soul Sucker")}">Soul Sucker</a>, or the 3-evolution <a href="{evo_url("Nosferatu")}">Nosferatu</a>.',
                     f'<strong>Fill extra slots with autonomous engines:</strong> Multi-step evolutions like <a href="{evo_url("Satan")}">Satan</a>, <a href="{evo_url("Elemental", set_name="Naturalist")}">Elemental</a>, and <a href="{evo_url("Nosferatu")}">Nosferatu</a> shine on Ballbearer because you have spare capacity to hold intermediate components without stalling.',
                     '<strong>Never pair with The Hoary Hoarder:</strong> Ballbearer strips all passive slots, completely nullifying Hoary Hoarder’s 8-passive kit.'
                 )),
                ('anti-synergies', 'Character combinations to avoid (anti-synergies)',
                 table(['Combination to avoid', 'Why the rules conflict', 'Better partner swap'], [
                     ['<strong>The Ballbearer + The Hoary Hoarder</strong>', 'Ballbearer disables passive slots entirely while Hoary Hoarder relies on 8 passive slots and only 2 ball slots', 'Pair Ballbearer with Spendthrift or Embedded; pair Hoary Hoarder with Flagellant'],
                     ['<strong>The Cohabitants + The Empty Nester</strong>', 'Empty Nester disables default baby-ball generation, directly undercutting Cohabitants’ Brood Mother and Maggot swarm engine', 'Pair Cohabitants with Flagellant or Repentant; pair Empty Nester with Sisyphus'],
                     ['<strong>Makeshift Sisyphus + raw direct-hit builds</strong>', 'Sisyphus deals zero direct impact damage, so physical single-target lines barely scratch bosses', 'Commit strictly to Burn, Earthquake, Poison, Radiation, and AoE explosions'],
                     ['<strong>The Ballbearer during Ghostly Shield / passive hunts</strong>', 'Zero passive slots lock out Effigy prerequisites and all passive evolutions', f'Switch to <a href="{build_url(hero="hoary-hoarder")}">Hoary Hoarder</a> when hunting <a href="{P}ghostly-shield/">Ghostly Shield</a> or <a href="{P}passive-evolutions/">Passive Evolutions</a>']
                 ])),
                ('faq', 'Frequently asked questions', faq_block(combo_faq))
            ],
            ['builds', 'cohabitants-build', 'sisyphus-empty-nester-build'],
            actions=[
                ('#duo-finder', 'Filter 10 Top Duos'),
                (combo_url(hero='ballbearer', anchor='ballbearer-partners'), 'Best Ballbearer Partners'),
                ('#anti-synergies', 'Anti-Synergies to Avoid'),
                (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester'),
                (f'{P}cohabitants-build/', 'Cohabitants Build'),
                (f'{P}builds/', 'Builds Hub')
            ],
            lead_html=loadout_card(
                'Top Matchmaker Character Combinations (Base + Risen Ballbylon)',
                'F2/F4 Duo Matrix · 30-Hero Roster',
                [
                    ('sisyphus-aoe-wipe', 'Fast 9 / NG+ Best', 'Sisyphus + Empty Nester', 'Zero baby balls · 4x AoE Nuclear Bomb & Mudslide'),
                    ('cohabitants-mirror', 'Swarm & Sustain', 'Cohabitants + Flagellant', 'Horizontal mirror · Maggot + Cornucopia loop'),
                    ('boss-shield-knight', 'Risen DLC Backstab', 'Sentinel + Shade', '360° aim + rear crits · Misfortune & Assassin'),
                    ('fusion-core-action', 'Ballbearer Best Duo', 'Ballbearer + Spendthrift', 'Double ball slots fired in one full volley')
                ],
                f'Build the <strong>Matchmaker</strong> in town to combine two heroes and credit both for stage trophies and NG+ gears. Need a specific hero’s best match? Use the shareable <a class="loadout-cta" href="#duo-finder">Matchmaker Duo Finder below →</a>'
            ),
            og_frame='sisyphus-en-roster',
            faq_items=combo_faq
        ),

        # --- NEW SINGLE-ENTITY PAGE 1: THE COHABITANTS BUILD (F2) ---
        spec(
            'cohabitants-build',
            'Ball x Pit: Best Cohabitants Build, Evolutions & Partners',
            'Best Cohabitants build in Ball x Pit: Brood Mother into Maggot & Soul Sucker, Cornucopia passives, top Matchmaker partners, and Fast 9 tips.',
            'Best Cohabitants Build in Ball x Pit',
            'The Cohabitants mirror every shot horizontally across the vertical center (aiming front-right fires the twin volley front-left) at half base damage per ball and start with Brood Mother. Convert that doubled hit volume into Maggot (Brood Mother + Cell), Soul Sucker (Vampire + Ghost), and Cornucopia (Baby Rattle + War Horn), then pair with The Flagellant or The Repentant via the Matchmaker.',
            [
                ('core-setup', 'Core setup and in-game execution',
                 media_grid([
                     ('cohabitants-mirror', 'The Cohabitants and Flagellant firing twin left-right mirrored volleys down the desert corridor',
                      'Horizontal left-right mirrored lanes', 'Aiming front-right launches the mirrored volley front-left. Stay near central lanes so both streams rebound off opposite side walls into advancing brick rows.'),
                     ('cohabitants-swarm', 'Dense baby-ball swarm and status orbs bouncing across the upper wave in Ball x Pit',
                      'Maggot + baby-ball snowball', 'Because base hit damage is halved, multiplying baby-ball procs with Maggot and Cornucopia scales far faster than raw single-ball hits.'),
                     ('boss-sabertooth', 'The Cohabitants battling the Sabertooth boss with status lasers and bounce coverage',
                      'Boss sustain and status ticks', 'Add Soul Sucker or Hemorrhage before mid-game bosses so mirrored hits keep health topped up while status damage melts boss armor.'),
                     ('fusion-core-action', 'Fusion Core screen showing three Level 3 balls ready to evolve in Ball x Pit',
                      'Prioritize Brood Mother + Cell first', 'Lock in Maggot at your earliest fusion core before branching into Soul Sucker or Nosferatu so early wave clear never stalls.')
                 ]) + paras(
                     'Do not build The Cohabitants like a raw single-target striker. Their passive halves each individual hit to double forward projectile volume in a V-shaped horizontal mirror, which means on-hit triggers, baby-ball spawns, Bleed/Poison stacks, and lifesteal procs gain full value from both streams.'
                 )),
                ('upgrade-order', 'Evolution and passive priority order',
                 table(['Priority', 'Target evolution / passive', 'Recipe & direct planner link', 'Role in the run'], [
                     ['1st (Opening)', '<strong>Maggot</strong>',
                      f'Brood Mother + Cell · <a href="{evo_url("Maggot", carried=["Brood Mother"])}">Plan in finder →</a>',
                      'Infests targets so kills burst into baby balls; turns your starter into a screen-wide multiplier'],
                     ['2nd (Sustain)', '<strong>Soul Sucker</strong>',
                      f'Vampire + Ghost · <a href="{evo_url("Soul Sucker")}">Plan in finder →</a>',
                      'Protects the wider twin hitbox with consistent lifesteal through dense Fast 9 bullet patterns'],
                     ['3rd (Boss DPS)', '<strong>Hemorrhage</strong>',
                      f'Bleed + Iron · <a href="{evo_url("Hemorrhage")}">Plan in finder →</a>',
                      'High-frequency mirrored hits stack Bleed quickly on high-HP bosses and Endless elites'],
                     ['4th (Passive)', '<strong>Cornucopia</strong>',
                      f'Baby Rattle + War Horn · <a href="{passive_url("Cornucopia")}">Plan passive →</a>',
                      'Compounds baby-ball generation from Brood Mother and Maggot across every wave'],
                     ['5th (Endgame)', '<strong>Nosferatu</strong>',
                      f'Vampire Lord + Spider Queen + Mosquito King · <a href="{evo_url("Nosferatu", carried=["Brood Mother"])}">Plan full tree →</a>',
                      'Long-run immortal sustain goal once you have extra rerolls and open ball slots']
                 ])),
                ('phases', 'Early, mid, and Fast 9 / NG+ rotation',
                 items(
                     '<strong>Early waves (Stages 1–2):</strong> Keep Brood Mother leveling while hunting Cell for Maggot. Use central lane angles so your mirrored shot clips side walls instead of firing harmlessly into empty corners.',
                     '<strong>Mid-game (Stages 3–5):</strong> Lock in Cornucopia (leave two passive slots open for Baby Rattle and War Horn) and finish Soul Sucker or Hemorrhage before facing Twisted Serpent, Shroom Swarm, and Sabertooth.',
                     '<strong>Late-game, Fast 9 &amp; Risen Ballbylon:</strong> Pair with Flagellant or Repentant through the Matchmaker, add Radiation Beam or Spider Queen for debuff amplification, and pivot extra cores into Nosferatu for Endless survival.'
                 )),
                ('alternatives', 'Best Matchmaker partners and roll alternatives',
                 table(['Situation / Partner', 'Recommended swap', 'Why it works & trade-off'], [
                     ['Best all-round partner', '<strong>The Flagellant</strong>', 'Keeps balls circulating on screen longer for nonstop baby-ball and status uptime'],
                     ['Offset half-damage penalty', '<strong>The Repentant</strong>', 'Compounding +5% damage per wall bounce rewards mirrored ricochets in narrow corridors'],
                     ['Maximum fire rate', '<strong>The Itchy Finger</strong>', 'Floods the arena with rapid mirrored volleys; requires extra care dodging dense boss shots'],
                     ['No Cell offered early', f'Pivot to <strong>Spider Queen</strong> (<a href="{evo_url("Spider Queen", carried=["Brood Mother"])}">plan →</a>) or <strong>Mosquito King</strong> (<a href="{evo_url("Mosquito King", carried=["Brood Mother"])}">plan →</a>)', 'Still uses your Brood Mother starter and feeds straight into the Nosferatu endgame tree'],
                     ['Hunting passives instead', f'Pair with <strong>The Hoary Hoarder</strong> (<a href="{build_url(hero="hoary-hoarder")}">see build →</a>)', 'Trades ball slots for 8 passive slots to stack Cornucopia, Ardent Tire, and sustain items']
                 ])),
                ('mistakes', 'Common Cohabitants mistakes to avoid',
                 bullets(
                     '<strong>Pairing with The Empty Nester:</strong> Empty Nester suppresses default baby-ball generation, directly undercutting Brood Mother and Maggot.',
                     '<strong>Chasing raw single-hit damage balls:</strong> Half base damage punishes low-hit-count setups; always favor status stacks (Bleed, Poison, Radiation) or baby-ball catalysts.',
                     '<strong>Aiming straight up when fighting wide waves:</strong> Shooting straight vertical overlaps both mirrored streams; tilt your aim front-right so the twin volley fans front-left across both sides of the arena.',
                     '<strong>Filling all passive slots before Cornucopia:</strong> Keep two slots open for Baby Rattle + War Horn, or save a slot for Soul Reaver if sustain runs thin.'
                 )),
                ('faq', 'Frequently asked questions', faq_block(cohab_faq))
            ],
            ['builds', 'evolutions', 'sisyphus-empty-nester-build'],
            actions=[
                (evo_url('Maggot', carried=['Brood Mother']), 'Plan Maggot Route'),
                (evo_url('Nosferatu', carried=['Brood Mother']), 'Plan Nosferatu Tree'),
                (passive_url('Cornucopia'), 'Plan Cornucopia Passive'),
                (char_url(character='the-cohabitants'), 'Cohabitants Unlock Info'),
                (f'{P}bosses/', 'All 12 Boss Counters')
            ],
            lead_html=loadout_card(
                'Mirrored Brood Swarm (Cohabitants + Flagellant)',
                'F2 Single-Hero Build · Base + Risen',
                [
                    ('cohabitants-portrait', 'Character', 'The Cohabitants', 'Cozy Home · Horizontal mirror (0.5x dmg)'),
                    ('evolution-result-card', 'Core Catalyst', 'Maggot / Egg Sac Loop', 'Multi-hit baby-ball & egg-sac burst scaling'),
                    ('upgrade-loadout-ui', 'Key Passives', 'Cornucopia + Soul Reaver', 'Baby Rattle + War Horn · Sustain loop'),
                    ('boss-shroom-swarm', 'Best Partner', 'Flagellant / Repentant', 'Sustained bounces or +5% bounce scaling')
                ],
                f'Start with Brood Mother, evolve <strong>Maggot</strong> first, layer <strong>Soul Sucker</strong> + <strong>Hemorrhage</strong>, and let horizontally mirrored volleys flood the pit with status procs. <a class="loadout-cta" href="{evo_url("Maggot", carried=["Brood Mother"])}">Open Maggot route in the Evolution Finder →</a>'
            ),
            og_frame='cohabitants-mirror',
            faq_items=cohab_faq
        ),

        # --- NEW SINGLE-ENTITY PAGE 2: SISYPHUS + EMPTY NESTER BUILD (F2) ---
        spec(
            'sisyphus-empty-nester-build',
            'Ball x Pit: Sisyphus + Empty Nester Build (4x AoE Nuke)',
            'Complete Makeshift Sisyphus + Empty Nester build in Ball x Pit: 4x AoE scaling, Nuclear Bomb, Magma, Sun, Mudslide routes, and NG+ Fast 9 tips.',
            'Sisyphus + Empty Nester Build in Ball x Pit',
            'Pairing The Makeshift Sisyphus (Earthquake starter, 4x AoE and status damage, zero direct hit damage) with The Empty Nester (Ghost starter, removes baby balls, rapid multi-copy special shots) creates Ball x Pit’s strongest Fast 9 and NG+ screen-clear engine. Prioritize Magma, Nuclear Bomb, Sun, and—in Risen Ballbylon—Mudslide or Tsunami.',
            [
                ('core-setup', 'Why Sisyphus + Empty Nester breaks Fast 9',
                 media_grid([
                     ('sisyphus-en-boss', 'Empty Nester and Makeshift Sisyphus beaming piercing laser volleys into Skeleton King',
                      'Rapid special-ball volleys', 'Empty Nester launches multiple copies of your evolved special balls in tight bursts, turning slow heavy AoE orbs into continuous boss pressure.'),
                     ('boss-dragon-prince', 'High-speed Fast 9 NG+ combat against Dragon Prince in The Smoldering x Depths',
                      '4x AoE melts armored phases', 'Sisyphus removes direct impact damage but quadruples AoE blasts and Burn/Poison/Radiation ticks—making Magma and Nuclear Bomb melt full waves and bosses alike.'),
                     ('boss-whale', 'Sky-layer boss fight in The Flooded x Sewers during a Risen Ballbylon run',
                      'Scales cleanly into Risen sky stages', 'Pivot Earthquake straight into Mudslide or Tsunami in Risen Ballbylon to sweep floating waves and bulky sky bosses.'),
                     ('upgrade-loadout-ui', 'Character upgrade panel with Level 3 balls and passive slots ready for rerolls in Ball x Pit',
                      'Keep ball slots lean', 'Focus rerolls on AoE size, cooldown, and status amplification instead of diluting Empty Nester’s volley with raw direct-hit fillers.')
                 ]) + paras(
                     'Standard characters lose firing uptime to low-damage baby balls. Together, Sisyphus and Empty Nester eliminate that clutter and concentrate every volley into 4x-scaled AoE detonations and status clouds.'
                 )),
                ('upgrade-order', 'Priority evolution order (base game + Risen Ballbylon)',
                 table(['Stage / Priority', 'Target evolution', 'Recipe & direct planner link', 'Why it spikes this pair'], [
                     ['1st (Starter spike)', '<strong>Magma</strong>',
                      f'Burn + Earthquake · <a href="{evo_url("Magma", carried=["Earthquake"])}">Plan in finder →</a>',
                      'Uses Sisyphus’s Earthquake starter immediately for 4x-boosted lava AoE and Burn ticks'],
                     ['2nd (Wave & boss clear)', '<strong>Nuclear Bomb</strong>',
                      f'Bomb (Burn + Iron) + Poison · <a href="{evo_url("Nuclear Bomb", carried=["Burn"])}">Plan in finder →</a>',
                      'Massive screen-wide blast plus Radiation amplification that scales cleanly against both waves and Fast 9 bosses'],
                     ['3rd (Status aura)', '<strong>Sun</strong>',
                      f'Burn + Light · <a href="{evo_url("Sun")}">Plan in finder →</a>',
                      'Continuous AoE aura and blind/burn coverage across every column without relying on direct hits'],
                     ['4th (Elite & wave delete)', '<strong>Black Hole</strong>',
                      f'Dark + Sun · <a href="{evo_url("Black Hole")}">Plan in finder →</a>',
                      'Instantly deletes the first non-boss enemy it hits before destroying itself; use for dense non-boss elites while Nuclear Bomb and Magma handle bosses'],
                     ['DLC (Risen sky)', '<strong>Mudslide</strong> or <strong>Tsunami</strong>',
                      f'Landslide + Water (<a href="{evo_url("Mudslide", set_name="Risen Ballbylon", carried=["Earthquake"])}">plan →</a>) · Water + Earthquake (<a href="{evo_url("Tsunami", set_name="Risen Ballbylon", carried=["Earthquake"])}">plan →</a>)',
                      'Both branch straight from Sisyphus’s Earthquake starter for massive sky-stage area control']
                 ])),
                ('phases', 'Stage-by-stage combat rotation',
                 items(
                     '<strong>Opening waves (Level 1–8):</strong> Do not dilute your ball slots with random direct-damage balls. Grab Burn immediately to turn Earthquake into Magma, and keep Ghost leveling as a secondary piercing utility or pivot into Phantom/Wraith only if needed.',
                     '<strong>Mid-run (Before Boss 2–3):</strong> Build Bomb (Burn + Iron) and hold Poison to upgrade into Nuclear Bomb at the next fusion core. Prioritize AoE size, cooldown reduction, and status amplification passives.',
                     '<strong>Fast 9, NG+ &amp; Sky Stages:</strong> Once Nuclear Bomb and Magma (or Tsunami/Mudslide in Risen Ballbylon) are online, weave Sun or Radiation Beam so bosses take stacked percentage-amplified damage while waves evaporate on spawn.'
                 )),
                ('alternatives', 'Partner swaps and fallback routes',
                 table(['Missing piece / Goal', 'Swap to', 'Trade-off'], [
                     ['Missing Empty Nester', '<strong>Makeshift Sisyphus + The Physicist</strong>', 'Fast bounce cycling with Overgrowth (Earthquake + Cell) + Sun; less multi-copy spam than Empty Nester'],
                     ['Risen Ballbylon sky clears', '<strong>Empty Nester + The Sentinel</strong>', 'Adds 360-degree aiming for angled sky bosses while keeping Empty Nester special-ball bursts'],
                     ['Need boss lifesteal', f'Add <strong>Soul Reaver</strong> passive (<a href="{passive_url("Soul Reaver")}">plan →</a>) or <strong>Swamp</strong> (<a href="{evo_url("Swamp", carried=["Earthquake"])}">plan →</a>)', 'Swamp slows advancing crowds and keeps Sisyphus safe while AoE ticks finish waves'],
                     ['Short on Burn rolls', f'Build <strong>Overgrowth</strong> (<a href="{evo_url("Overgrowth", carried=["Earthquake"])}">plan →</a>) or <strong>Glacier</strong> (<a href="{evo_url("Glacier", carried=["Earthquake"])}">plan →</a>)', 'Both use Earthquake directly and still benefit fully from Sisyphus’s 4x AoE/status rule']
                 ])),
                ('mistakes', 'Common Sisyphus + Empty Nester mistakes',
                 bullets(
                     '<strong>Taking Brood Mother, Egg Sac, or Maggot:</strong> Both heroes strip default baby balls, so baby-ball passives like Baby Rattle waste slots.',
                     '<strong>Building pure single-target physical balls:</strong> Sisyphus deals zero direct impact damage—Iron or Shotgun alone will tickle enemies until evolved into AoE/status lines.',
                     '<strong>Over-filling ball slots before Nuclear Bomb:</strong> Keep your ball inventory lean so Empty Nester cycles your top AoE evolutions rapidly instead of stalling behind un-evolved fillers.',
                     '<strong>Expecting Black Hole to one-shot bosses:</strong> Black Hole’s instant-kill only applies to the first non-boss enemy it hits and deletes itself on impact; rely on Nuclear Bomb, Magma, and Sun for bosses.'
                 )),
                ('faq', 'Frequently asked questions', faq_block(sisyphus_faq))
            ],
            ['builds', 'bosses', 'evolutions'],
            actions=[
                (evo_url('Nuclear Bomb', carried=['Burn', 'Earthquake']), 'Plan Nuclear Bomb'),
                (evo_url('Magma', carried=['Earthquake']), 'Plan Magma Opener'),
                (evo_url('Mudslide', set_name='Risen Ballbylon', carried=['Earthquake']), 'Plan Mudslide (DLC)'),
                (f'{P}cohabitants-build/', 'Cohabitants Swarm Build'),
                (f'{P}bosses/', 'All 12 Bosses Guide')
            ],
            lead_html=loadout_card(
                '4x AoE Nuke Pair (Makeshift Sisyphus + Empty Nester)',
                'F2 Dual-Hero Build · Fast 9 & NG+',
                [
                    ('sisyphus-en-roster', 'Hero Pair', 'Sisyphus + Empty Nester', 'Rocky Hill + Single Family Home'),
                    ('sisyphus-aoe-wipe', 'Opening Line', 'Magma (Burn + Earthquake)', 'Instant 4x AoE from Sisyphus starter'),
                    ('fusion-core-action', 'Main Payoff', 'Nuclear Bomb + Sun', 'Screen-wide radiation & burn clears'),
                    ('boss-shield-knight', 'Risen Sky Upgrade', 'Mudslide / Tsunami', 'Sky-layer AoE bypasses frontal guards')
                ],
                f'Zero baby balls, 4x AoE and status scaling, and multi-copy special volleys. Lock in <strong>Magma</strong> early, scale into <strong>Nuclear Bomb</strong> and <strong>Sun</strong>, and sweep Fast 9 or sky bosses. <a class="loadout-cta" href="{evo_url("Nuclear Bomb", carried=["Burn", "Earthquake"])}">Open Nuclear Bomb route in the Evolution Finder →</a>'
            ),
            og_frame='sisyphus-aoe-wipe',
            faq_items=sisyphus_faq
        ),

        # --- NEW SINGLE-ENTITY PAGE 3: ALL 12 BOSSES GUIDE (F5) ---
        spec(
            'bosses',
            'Ball x Pit All 12 Bosses Guide: Weak Points & Counters',
            'Beat every Ball x Pit boss across 8 base stages and 4 Risen Ballbylon sky layers: weak points, attack patterns, gameplay shots, and top counter balls.',
            'Ball x Pit All 12 Bosses: Weak Points & Counter Builds',
            'Ball x Pit features 12 main stage bosses: 8 base-game pit bosses (Skeleton King through The Moon) plus 4 Risen Ballbylon sky bosses (Whale through The Eight Greats). Finish at least one short two-ball evolution (Magma or Bomb) before Boss 1, then shift into status DoT and AoE lines like Hemorrhage, Nuclear Bomb, and Sun for late-game, NG+, and sky bosses.',
            [
                ('boss-table', 'All 12 bosses quick reference (weak points & counters)',
                 table(['#', 'Stage', 'Boss', 'Core mechanic / hazard', 'Best counter evolution (planner link)'], [
                     ['1', 'The Bone x Yard', '<strong>Skeleton King</strong>', 'Only the crown takes HP damage; bony arms reflect direct front shots',
                      f'<a href="{evo_url("Magma")}">Magma</a> or <a href="{evo_url("Bomb")}">Bomb</a>'],
                     ['2', 'The Snowy x Shores', '<strong>Icebound Queen</strong>', 'Slippery ice boosts move speed; front shield blocks head-on hits; ice barrages',
                      f'<a href="{evo_url("Sun")}">Sun</a> or <a href="{evo_url("Magma")}">Magma</a>'],
                     ['3', 'The Liminal x Desert', '<strong>Twisted Serpent</strong>', 'Coiled body leaves dodge gaps; enemy projectiles can be intercepted by balls',
                      f'<a href="{evo_url("Radiation Beam")}">Radiation Beam</a> or <a href="{evo_url("Glacier")}">Glacier</a>'],
                     ['4', 'The Fungal x Forest', '<strong>Shroom Swarm</strong>', 'Multi-target spore cloud and dense fungal minion clutter',
                      f'<a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a> or <a href="{evo_url("Maggot")}">Maggot</a>'],
                     ['5', 'The Gory x Grasslands', '<strong>Sabertooth</strong>', 'Aggressive forward lane rushes and tight arena pressure',
                      f'<a href="{evo_url("Hemorrhage")}">Hemorrhage</a> or <a href="{evo_url("Swamp")}">Swamp</a>'],
                     ['6', 'The Smoldering x Depths', '<strong>Dragon Prince</strong>', 'Heavy flame waves and armored high-HP phases',
                      f'<a href="{evo_url("Blizzard")}">Blizzard</a> or <a href="{evo_url("Hemorrhage")}">Hemorrhage</a>'],
                     ['7', 'The Heavenly x Gates', '<strong>Lord of Owls</strong>', 'Wide sweeping projectile fans and aerial repositioning',
                      f'<a href="{evo_url("Holy Laser")}">Holy Laser</a> or <a href="{evo_url("X Ray")}">X Ray</a>'],
                     ['8', 'The Vast x Void', '<strong>The Moon</strong>', 'Final base boss; endurance bullet-hell and colossal HP bar',
                      f'<a href="{evo_url("Nosferatu")}">Nosferatu</a> + <a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a>'],
                     ['9', 'The Flooded x Sewers (DLC)', '<strong>Whale</strong>', 'Massive arena-filling body with dense wave spawns',
                      f'<a href="{evo_url("Kaiju", set_name="Risen Ballbylon")}">Kaiju</a> or <a href="{evo_url("Hemorrhage")}">Hemorrhage</a>'],
                     ['10', 'The Shadowed x Alleys (DLC)', '<strong>Merciless Quartet</strong>', 'Four coordinated targets creating overlapping bullet curtains',
                      f'<a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a> or <a href="{evo_url("Tsunami", set_name="Risen Ballbylon")}">Tsunami</a>'],
                     ['11', 'The Castle x Ramparts (DLC)', '<strong>Shield Knight</strong>', 'Heavy directional frontal guard requiring flanking ricochets and AoE',
                      f'<a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide</a> or <a href="{evo_url("Sun")}">Sun</a>'],
                     ['12', 'The Outstretched x Spire (DLC)', '<strong>The Eight Greats</strong>', 'Final Risen Ballbylon multi-lane gauntlet and endurance check',
                      f'<a href="{evo_url("Nosferatu")}">Nosferatu</a> + <a href="{evo_url("Stalagmite", set_name="Risen Ballbylon")}">Stalagmite</a>']
                 ])),
                ('base-early', 'Base-game bosses 1–5 (early to mid pit)',
                 media_grid([
                     ('boss-icebound-queen', 'Icebound Queen boss fight on The Snowy x Shores with frontal ice shields and frost projectiles',
                      '2. Icebound Queen (Snowy x Shores)', 'Use the ice floor speed boost to circle wide, slip into her frontal safe pocket between barrages, and bounce AoE shots around her shield.'),
                     ('boss-twisted-serpent', 'Twisted Serpent coiled at the top of The Liminal x Desert while a piercing laser strikes it',
                      '3. Twisted Serpent (Liminal x Desert)', 'Watch the rhythmic coil gaps to dodge sweeps; high-damage piercing balls and lasers can intercept incoming serpent shots mid-flight.'),
                     ('boss-shroom-swarm', 'Shroom Swarm firing dense green spore volleys across The Fungal x Forest',
                      '4. Shroom Swarm (Fungal x Forest)', 'Bring splash clears like Bomb, Nuclear Bomb, or Maggot swarms so spore clutter never traps you at the bottom wall.'),
                     ('boss-sabertooth', 'Sabertooth charging down the central lane of The Gory x Grasslands',
                      '5. Sabertooth (Gory x Grasslands)', 'Stay clear of telegraphed charge lanes and stack Bleed/Hemorrhage or Swamp slows so every lunge drains its health bar.')
                 ]) + paras(
                     '<strong>1. Skeleton King (The Bone x Yard):</strong> Aim side-wall bank shots high past the two reflective skeletal arms so balls clip the crown weak point directly. Un-evolved starter balls struggle here—finish Magma or Bomb before the boss timer hits zero.'
                 )),
                ('base-late', 'Base-game bosses 6–8 (Dragon Prince, Lord of Owls & The Moon)',
                 media_grid([
                     ('boss-dragon-prince', 'Dragon Prince boss encounter in The Smoldering x Depths with lava hazard waves in Ball x Pit',
                      '6. Dragon Prince (Smoldering x Depths)', 'Straight physical damage starts falling off here. Stack Hemorrhage (Bleed + Iron), Radiation Beam, or Burn/Freeze fusions so DoT ticks while dodging flame lanes.'),
                     ('boss-lord-of-owls', 'Lord of Owls winged boss spreading golden arrow fans across the checkerboard arena of The Heavenly x Gates',
                      '7. Lord of Owls (Heavenly x Gates)', 'Wide golden arrow volleys punish static positioning. Bring fast-cycling laser or screen-wide status lines (Holy Laser, X Ray, Sun) and movement passives like Wings of the Anointed.'),
                     ('boss-the-moon', 'The Moon final base-game boss surrounded by orbiting orbs and dense bullet waves in The Vast x Void',
                      '8. The Moon (The Vast x Void)', 'Upgrade permanent town buildings first, then pair one high-scaling line (Nuclear Bomb, Hemorrhage, or Overgrowth + Radiation Beam) with lifesteal sustain (Soul Sucker, Soul Reaver, or Nosferatu).')
                 ]) + paras(
                     'Clearing The Moon with four unique Matchmaker pairs (8 heroes total) unlocks the full ' + link('new-game-plus', 'New Game Plus & Fast Mode ladder') + ' and opens the lift to Risen Ballbylon.'
                 )),
                ('rewards', 'Stage prerequisites and boss clear rewards',
                 table(['Milestone / Boss tier', 'Prerequisite & exact gear gate', 'First-clear & progression rewards'], [
                     ['Stages 1–7 (Skeleton King → Lord of Owls)', 'Meet each lift gear gate with unique-character clears on unlocked stages (rising up to 8 gears by Stage 7; Matchmaker pairs earn 2 gears per clear)', 'Unlocks the next pit layer, drops character house & town blueprints, and builds stage totem progress'],
                     ['Stage 8 (The Moon — Vast x Void)', 'Collect 8 unique-character gears on Heavenly x Gates (Stage 7) to unlock Vast x Void', 'Completes the base campaign; earning 8 unique-character clears (8 gears) on Vast x Void unlocks New Game Plus (NG+) and the Risen Ballbylon sky lift'],
                     ['Stages 9–11 (Whale → Shield Knight, DLC)', 'Own Risen Ballbylon ($6.99) + beat base campaign; earn 8 gears on Flooded x Sewers to unlock Shadowed x Alleys, and 8 gears on Shadowed x Alleys to unlock Castle x Ramparts', 'Unlocks sky-layer blueprints (Chiseled Dwelling, Guard House, Circus Tent) and Crystal Monolith farming zones'],
                     ['Stage 12 (The Eight Greats — Spire, DLC)', 'Collect 8 unique-character gears on Castle x Ramparts (Stage 11) to open The Outstretched x Spire', 'Completes the DLC campaign (Ballbylon Falls Again) and advances the twelve 30-character Dominated achievements']
                 ]) + paras('Every unique-character clear earns 1 gear on that stage. Use Matchmaker dual-character runs (four distinct pairs = 8 gears) to clear every 8-gear gate in half the runs while advancing NG+ and ' + link('trophy-guide', 'Dominated trophies') + '.')),
                ('risen-bosses', 'Risen Ballbylon DLC sky bosses 9–12',
                 media_grid([
                     ('boss-whale', 'Whale boss encounter in The Flooded x Sewers from Ball x Pit Risen Ballbylon DLC',
                      '9. Whale (The Flooded x Sewers)', 'The opening sky boss fills the upper lane with adds and bulky HP; multi-hit status stacks and Kaiju (Beast + Earthquake) chew through it rapidly.'),
                     ('boss-merciless-quartet', 'Merciless Quartet multi-boss arena fight in The Shadowed x Alleys',
                      '10. Merciless Quartet (Shadowed x Alleys)', 'Four targets mean single-target builds get overwhelmed. Bring Nuclear Bomb, Tsunami, or Cohabitants mirrored swarms to hit all four simultaneously.'),
                     ('boss-shield-knight', 'Shield Knight guarding the upper bridge in The Castle x Ramparts',
                      '11. Shield Knight (Castle x Ramparts)', 'Do not fire straight into the front shield—use wall-warp heroes like Stonewaller, 360-degree aiming on Sentinel, or AoE clouds (Sun, Mudslide) to bypass frontal blocks.'),
                     ('boss-eight-greats', 'The Eight Greats final Risen Ballbylon boss arena in The Outstretched x Spire',
                      '12. The Eight Greats (Outstretched x Spire)', 'The DLC finale combines dense bullet lanes with massive health pools. Bring a Fast-9-tested pair like Sisyphus + Empty Nester or Cohabitants + Flagellant with sustain.')
                 ]) + paras(
                     'Need the unlock steps, Crystal Monolith buildings, or all 20 DLC evolutions before climbing the sky layers? Open the ' + link('risen-ballbylon', 'Risen Ballbylon DLC guide') + '.'
                 )),
                ('boss-killers', 'Best boss-killer builds and NG+ Fast 9 prep',
                 bullets(
                     f'<strong>Fastest AoE wipe:</strong> <a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester (4x AoE Nuke)</a> — melts multi-target bosses like Shroom Swarm, Merciless Quartet, and The Eight Greats.',
                     f'<strong>Safest sustain swarm:</strong> <a href="{P}cohabitants-build/">The Cohabitants + Flagellant</a> — stacks Bleed/Hemorrhage and Soul Sucker/Nosferatu healing through bullet-hell patterns.',
                     f'<strong>Mandatory Endless / NG+ status core:</strong> Combine <a href="{evo_url("Hemorrhage")}">Hemorrhage (Bleed + Iron)</a> with <a href="{evo_url("Radiation Beam")}">Radiation Beam</a> so every tick multiplies boss damage taken.'
                 )),
                ('faq', 'Frequently asked questions', faq_block(bosses_faq))
            ],
            ['sisyphus-empty-nester-build', 'risen-ballbylon', 'new-game-plus'],
            actions=[
                ('#boss-table', 'Jump to 12-Boss Table'),
                ('#risen-bosses', '4 Risen Sky Bosses'),
                (evo_url('Hemorrhage'), 'Plan Hemorrhage Boss Killer'),
                (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester Build'),
                (f'{P}cohabitants-build/', 'Cohabitants Build'),
                (f'{P}new-game-plus/', 'NG+ & Fast 9 Guide')
            ],
            lead_html='<img class="boss-lead-shot" src="/assets/ball-x-pit/frames/boss-skeleton-king.webp" width="800" height="450" alt="Skeleton King boss fight in The Bone x Yard showing the crown weak point, reflective bone arms, and purple projectile arc" decoding="async" fetchpriority="high">',
            og_frame='boss-skeleton-king',
            faq_items=bosses_faq
        ),

        # --- EXISTING PAGES (PRESERVED TDK + PARAMETRIZED DEEP LINKS + ACTION STRIPS + GAMEPLAY FRAMES) ---
        spec('evolutions', 'Ball x Pit Evolutions: Recipes & Prerequisite Finder',
             'Find Ball x Pit evolution recipes, expand prerequisite chains and account for balls you already carry. Includes base-game and free-update combinations.',
             'Ball x Pit evolution recipes & prerequisite finder',
             'Evolution creates a named ball from a fixed recipe; ordinary Fusion only combines effects. Pick a target below—or click any recipe button in the table—to expand every intermediate branch, mark carried balls, and copy a shareable route URL across all 89 base, free-update, and Risen Ballbylon evolutions.',
             [
                 ('finder', 'Find a recipe route', '@ball-tool'),
                 ('steps', 'Make the recipe, then choose Evolution',
                  media_grid([
                      ('fusion-core-action', 'Fusion Core screen showing three Level 3 balls converging above the Fuse button in Ball x Pit',
                       'Level 3 + Fusion Core', 'Carry every listed component in the same run, upgrade each piece to Level 3, and pick the named Evolution option at a fusion core.'),
                      ('evolution-result-card', 'In-game evolved ball tooltip card displaying hit damage, passive burst effect, and cooldown in Ball x Pit',
                       'Verify the named evolution card', 'A true evolution shows its unique title and stat card. If only a generic blended name appears, double-check exact ingredients and Level 3 status.')
                  ]) + paras(
                      'The finder maps ingredient chains, not drop odds or unlock status. If an evolution does not appear at the core, check three things before spending more rerolls: exact ball names, Level 3 status on both components, and whether you selected Evolution instead of Fusion.'
                  )),
                 ('recipes', 'Recipe chart: base game, free updates, and Risen Ballbylon', '@ball-table'),
                 ('cell', 'What Cell contributes', paras(
                     f'Cell is a base ingredient, not an alternate name for Maggot. Brood Mother + Cell makes <a href="{evo_url("Maggot", carried=["Cell"])}">Maggot</a>; Earthquake + Cell makes <a href="{evo_url("Overgrowth", carried=["Cell"])}">Overgrowth</a>; Egg Sac + Cell makes <a href="{evo_url("Voluptuous Egg Sac", carried=["Cell"])}">Voluptuous Egg Sac</a>; Wood + Cell makes <a href="{evo_url("Fruit", set_name="Risen Ballbylon", carried=["Cell"])}">Fruit</a> in Risen Ballbylon.'
                 )),
                 ('maggot', 'Maggot: recipe versus a build', paras(
                     f'Combine Brood Mother + Cell to evolve <a href="{evo_url("Maggot", carried=["Brood Mother"])}">Maggot</a>. It acts as a baby-ball catalyst that multiplies payload hits when paired with strong AoE or status balls. Follow the ' + link('cohabitants-build', 'Cohabitants build guide') + ' or the ' + link('builds', 'builds hub') + ' for pairings that capitalize on Maggot without stalling on bosses.'
                 )),
                 ('satan', 'Satan: keep both branches available',
                  items('Charm + Dark → Incubus.', 'Charm + Vampire → Succubus.', 'Incubus + Succubus → Satan.')
                  + paras(f'Charm appears on both branches. <a href="{evo_url("Satan")}">Load Satan in the workbench above</a>, build Incubus or Succubus first, then mark it as carried to see only what remains.')),
                 ('nosferatu', 'Nosferatu: three evolved ingredients',
                  items('Vampire + Bleed → Vampire Lord (Vampire + Dark is an alternate route).', 'Brood Mother + Egg Sac → Spider Queen.', 'Vampire + Brood Mother → Mosquito King.', 'Hold all three evolved balls at max level, then pick Nosferatu at a fusion core.')
                  + paras(f'You need those exact three evolutions, not any three vampire-themed balls. <a href="{evo_url("Nosferatu")}">Load the full Nosferatu tree in the finder</a> to track every base ball as you pick them up.')),
                 ('method', 'Names, sets, and scope', paras(
                     'This ingredient graph covers 89 ball evolutions across the base game, Regal, Shadow, Naturalist, and the Risen Ballbylon expansion (Beast, Force, Water, and Wood lines). Older names such as Fire, Ice, Darkness, and Egg Sack map to Burn, Freeze, Dark, and Egg Sac here. Offspring and Petrify correspond to Embryo and Medusa in some community charts.',
                     'Each carried item removes one branch from the remaining-ingredients list. For DLC-only rules and the 20 Risen Ballbylon balls, see ' + link('risen-ballbylon', 'Risen Ballbylon DLC guide') + '.'
                 ))
             ],
             ['passive-evolutions', 'new-evolutions', 'builds'],
             actions=[
                 (evo_url('Nosferatu'), 'Load Nosferatu Tree'),
                 (evo_url('Satan'), 'Load Satan Tree'),
                 (evo_url('Nuclear Bomb'), 'Load Nuclear Bomb'),
                 (evo_url('Mudslide', set_name='Risen Ballbylon'), 'Load Mudslide (DLC)'),
                 (f'{P}passive-evolutions/', 'Passive Evolutions'),
                 (f'{P}builds/', 'Best Builds & Combos')
             ]),

        spec('passive-evolutions', 'Ball x Pit Passive Evolutions: Recipes & Slot Checks',
             'Plan Ball x Pit passive evolutions with ingredient chains, capacity checks and a clear core-selection process. Includes recipes from the free updates.',
             'Ball x Pit passive evolutions & ingredient checks',
             'Carry every compatible passive in the same run, upgrade each piece to Level 3, then pick Evolution at a fusion core. Unlike ball evolutions, passive evolutions consume their base items on creation, and several Risen Ballbylon passives (such as Bent Spyglass and Ancient Ladle routes) require specific heroes to enter the drop pool.',
             [
                 ('finder', 'Plan a passive recipe', '@passive-tool'),
                 ('process', 'Three checks before spending rerolls',
                  media_grid([
                      ('sisyphus-en-roster', 'Passive upgrade selection showing Hand Mirror description, Banish count, and Reroll button in Ball x Pit',
                       'Check passive slots & Banish', 'Leave open passive slots early—especially when chasing 4-piece Deadeye’s Cross or 2-piece Soul Reaver and Arrow of Fate.'),
                      ('upgrade-loadout-ui', 'Character upgrade panel showing Level 3 balls and four passive slots in Ball x Pit',
                       'Level 3 required in-run', 'Encyclopedia unlocks only enable drops; every component passive must reach Level 3 during your active run before Evolution appears.')
                  ]) + items(
                      'Match exact item names—a similarly named ball cannot substitute for a passive.',
                      'Upgrade every ingredient to Level 3 in the current run. Encyclopedia ownership does not count as carrying the item.',
                      'Choose Evolution at the fusion core (for example, Level 3 Lover’s Quiver + Hand Mirror → Arrow of Fate); items do not auto-evolve on pickup.'
                  ) + paras(
                      f'If a Risen Ballbylon passive such as Bent Spyglass (<a href="{passive_url("Eyeless Spyglass")}">Eyeless Spyglass</a>) or Ancient Ladle (<a href="{passive_url("Mystic Dipper")}">Mystic Dipper</a>) never shows up across multiple rerolls, rotate your active hero: several expansion passives only enter the level-up pool when running specific characters.'
                  )),
                 ('recipes', 'Passive recipe table', '@passive-table'),
                 ('slots', 'Capacity and irreversible choices', paras(
                     f'Deadeye’s Cross needs four distinct dagger passives at the same time (Ruby, Diamond, Sapphire, and Emerald Hilted Daggers). <a href="{passive_url("Deadeye’s Cross")}">Load Deadeye’s Cross in the planner above</a> and leave passive slots open early instead of filling every slot with unrelated bonuses.',
                     f'Match your character to the recipe goal: The Ballbearer gives up passive items completely, while <a href="{build_url(hero="hoary-hoarder")}">The Hoary Hoarder</a> gains 8 passive slots at the cost of only two ball slots.'
                 )),
                 ('soul-reaver', 'Soul Reaver is a passive, not Soul Sucker', paras(
                     f'<a href="{passive_url("Soul Reaver")}">Soul Reaver</a> evolves from Vampiric Sword + Everflowing Goblet. <a href="{evo_url("Soul Sucker")}">Soul Sucker</a> is a ball evolution (Vampire + Ghost). Reserve passive slots for Soul Reaver rather than chasing ghost balls.'
                 )),
                 ('hidden', 'Missing passives with appearance conditions', paras(
                     'Ghostly Shield and Traitor’s Cowl do not come from passive fusion recipes—they require taking a stone-ally passive such as an Effigy during the run before entering the offer pool. Follow the ' + link('ghostly-shield', 'Ghostly Shield & Traitor’s Cowl guide') + ' for the exact unlock steps.'
                 ))
             ],
             ['evolutions', 'ghostly-shield', 'risen-ballbylon'],
             actions=[
                 (passive_url('Soul Reaver'), 'Plan Soul Reaver'),
                 (passive_url('Cornucopia'), 'Plan Cornucopia'),
                 (passive_url('Eyeless Spyglass'), 'Plan Eyeless Spyglass (DLC)'),
                 (passive_url('Mystic Dipper'), 'Plan Mystic Dipper (DLC)'),
                 (f'{P}ghostly-shield/', 'Ghostly Shield & Cowl'),
                 (f'{P}evolutions/', '89 Ball Evolutions')
             ]),

        spec('builds', 'Ball x Pit Builds: Choose Combos by Progression',
             'Choose Ball x Pit builds for your unlocked roster and goal. Compare short evolution routes, dual-character pairings and reported late-run synergies.',
             'Ball x Pit builds: choose for the run you can play',
             'For early clears, finish one short evolution first (Bomb or Magma) before chasing long chains. Once you unlock the Matchmaker for two-character runs, pair heroes whose firing rules reinforce the same engine—such as Sisyphus + Empty Nester for 4x AoE clears, Cohabitants + Flagellant for mirrored swarms, or Embedded + Shade for piercing crits.',
             [
                 ('featured-builds', 'Filterable meta builds & single-hero guides', '@build-filter'),
                 ('choose', 'Choose a starting plan',
                  media_grid([
                      ('cohabitants-mirror', 'The Cohabitants and Flagellant firing mirrored volleys in Ball x Pit',
                       'Swarm & status builds', f'Mirrored volleys and baby-ball catalysts dominate mid-to-late runs. Read the full <a href="{P}cohabitants-build/">Cohabitants build guide →</a>.'),
                      ('sisyphus-aoe-wipe', 'Makeshift Sisyphus clearing waves with 4x AoE explosions in Ball x Pit',
                       'Zero-baby-ball 4x AoE nukes', f'Sisyphus + Empty Nester bypasses baby-ball clutter for Fast 9 and sky clears. Open the <a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester guide →</a>.')
                  ]) + table(['Your situation', 'Best starting setup', 'What to avoid'], [
                      ['Early clears / small roster', f'<a href="{evo_url("Bomb")}">Bomb</a> → <a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a>, or <a href="{evo_url("Magma")}">Magma</a>', 'Chasing Satan or Nosferatu while key base balls are still locked'],
                      ['Baby-ball & multi-hit scaling', f'<a href="{evo_url("Maggot", carried=["Brood Mother"])}">Maggot</a> + <a href="{P}cohabitants-build/">Cohabitants</a>', 'Pairing with The Empty Nester, whose rule removes baby balls'],
                      ['Dual-character AoE clear', f'<a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester</a> (Magma / Nuclear Bomb / Sun)', 'Mixing baby-ball generators into a no-baby-ball pairing'],
                      ['Piercing crit DPS', f'<strong>The Embedded + The Shade</strong> (<a href="{evo_url("Noxious", carried=["Poison"])}">Noxious</a> + <a href="{evo_url("Radiation Beam", carried=["Poison"])}">Radiation Beam</a>)', 'Skipping Ghostly Corset or Silver Bullet crit/pierce scaling'],
                      ['Encyclopedia / recipe hunting', '<strong>Ballbearer</strong> (deep ball chains) or <strong>Hoary Hoarder</strong> (8 passive slots)', 'Running Ballbearer when hunting passive evolutions or Ghostly Shield']
                  ]) + paras(
                      'Start every run by checking your first two offers against the ' + link('evolutions', 'evolution finder') + ' so you lock into one reachable Tier 1–2 evolution before the first boss.'
                  )),
                 ('top-balls', 'Top evolutions by role',
                  table(['Role', 'Standout evolutions (click to plan)', 'Why they work'], [
                      ['Screen clear & status', f'<a href="{evo_url("Sun")}">Sun</a>, <a href="{evo_url("Black Hole")}">Black Hole</a>, <a href="{evo_url("Nuclear Bomb")}">Nuclear Bomb</a>', 'High AoE coverage and radiation/status amplification across dense waves and NG+ rooms'],
                      ['Catalyst / multiplier', f'<a href="{evo_url("Maggot")}">Maggot</a>, <a href="{evo_url("Overgrowth")}">Overgrowth</a>, <a href="{evo_url("Voluptuous Egg Sac")}">Voluptuous Egg Sac</a>', 'Multiplies hit volume and spreads effects when paired with heavy AoE payoffs'],
                      ['Boss melter (Endless/NG+)', f'<a href="{evo_url("Hemorrhage")}">Hemorrhage</a>, <a href="{evo_url("Radiation Beam")}">Radiation Beam</a>, <a href="{evo_url("Holy Laser")}">Holy Laser</a>', 'Percentage DoT and damage-amplifying beams bypass late-game boss armor scaling'],
                      ['Early-to-mid carry', f'<a href="{evo_url("Bomb")}">Bomb</a>, <a href="{evo_url("Magma")}">Magma</a>, <a href="{evo_url("Swamp")}">Swamp</a>, <a href="{evo_url("Glacier")}">Glacier</a>', 'Short two-ball recipes that come online fast without stalling early damage'],
                      ['Sustain & long runs', f'<a href="{evo_url("Nosferatu")}">Nosferatu</a>, <a href="{evo_url("Satan")}">Satan</a>, <a href="{evo_url("Soul Sucker")}">Soul Sucker</a>', 'Heavy life-sustain for Endless and high Fast tiers; pair with single-target damage for bosses'],
                      ['Risen Ballbylon payoffs', f'<a href="{evo_url("Kaiju", set_name="Risen Ballbylon")}">Kaiju</a>, <a href="{evo_url("Waterfall", set_name="Risen Ballbylon")}">Waterfall</a>, <a href="{evo_url("Tsunami", set_name="Risen Ballbylon")}">Tsunami</a>, <a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide</a>', 'Strong area control, knock-up, and sky-stage coverage across the four floating layers']
                  ]) + paras('Black Hole deletes itself on impact, so use it as a deliberate room-clearing burst alongside a steady primary ball.')),
                 ('pairs', 'Dual-character pairings by progression',
                  table(['Pair', 'Best use case', 'Constraint to check'], [
                      [f'<a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester</a>', '4x AoE special-ball nuke clears (Fast 9 & NG+)', 'Removes baby balls; skip Maggot/Brood Mother plans'],
                      [f'<a href="{P}cohabitants-build/">Flagellant + Cohabitants</a>', 'Mirrored baby-ball swarm and status uptime', 'Avoid Empty Nester; keep passive slots open for Cornucopia'],
                      [f'<a href="{combo_url(hero="sentinel")}">Sentinel + Shade</a>', 'Risen Ballbylon 360° backstab & Misfortune crit DPS', 'Best on sky stages and frontal-shield bosses like Shield Knight'],
                      [f'<a href="{combo_url(hero="ballbearer", anchor="ballbearer-partners")}">Ballbearer + Spendthrift / Embedded</a>', 'Doubled ball slots fired in one full volley (Spendthrift) or full pierce (Embedded)', 'Ballbearer disables passives completely; rely on Vampire Lord / Soul Sucker / Nosferatu for healing'],
                      ['Embedded + Shade', 'Piercing Poison/Noxious critical burst', 'Build Silver Bullet and Ghostly Corset for piercing ticks'],
                      ['Physicist + Repentant', 'Forgiving bounce-scaling clears across base stages', 'Steady wall-bounce scaling without rare multi-step evolution luck'],
                      ['Itchy Finger + Shieldbearer', 'High fire-rate bounce-catch board control', 'Keep aggressive movement to catch amplified volleys'],
                      ['Hoary Hoarder + Flagellant', '8-passive-slot army (Cornucopia + Ardent Tire + sustain)', 'Only 2 ball slots; commit to Maggot or Inferno/Storm early; never pair with Ballbearer'],
                      ['Sisyphus + Juggler', 'Early 4x AoE alternative (Earthquake + Lightning)', 'Strong substitute before unlocking Empty Nester’s Single Family Home'],
                      ['Spendthrift + Shade / Falconer', 'Economy-backed rapid level-up chaos', 'Requires steady gold income; pair with fast wave clear rather than slow stall']
                  ]) + paras(f'Unlock the Matchmaker in town first to run two characters together; dual-character clears also credit both heroes for stage trophies and NG+ gears. For the full filterable 10-duo ranking, Ballbearer partner breakdown, and anti-synergies, open <a href="{P}best-character-combinations/">Best Character Combinations →</a>.')),
                 ('baby-balls', 'Baby-ball and late-run synergies', paras(
                     f'Combine <a href="{evo_url("Maggot")}">Maggot</a> (Brood Mother + Cell) with heavy AoE or status-spreading evolutions so spawned hits multiply across the screen. In Shadow and later runs, <a href="{evo_url("Reaper")}">Reaper</a> (Soul Sucker + Heart Swallower) pairs well with multi-hit setups once you have enough slots to survive the buildup.',
                     'For Risen Ballbylon sky stages, boss weak points, and NG+ Fast 9 clears, see ' + link('bosses', 'All 12 Bosses guide') + ', ' + link('new-game-plus', 'New Game Plus & Fast Mode') + ', and ' + link('risen-ballbylon', 'Risen Ballbylon DLC guide') + '.'
                 ))
             ],
             ['best-character-combinations', 'cohabitants-build', 'sisyphus-empty-nester-build'],
             actions=[
                 (f'{P}best-character-combinations/', 'Best Character Combinations'),
                 (combo_url(hero='ballbearer', anchor='ballbearer-partners'), 'Best Ballbearer Partners'),
                 (f'{P}cohabitants-build/', 'Cohabitants Deep Build'),
                 (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester'),
                 (f'{P}bosses/', 'All 12 Boss Counters'),
                 (evo_url('Nuclear Bomb'), 'Plan Nuclear Bomb')
             ]),

        spec('character-tier-list', 'Ball x Pit Character Tier List: Conditional Picks',
             'Choose Ball x Pit characters by progression, controls and partner compatibility. Compare published rankings, player disagreements and slot trade-offs.',
             'Ball x Pit character tier list: picks with conditions',
             'Pick your character by job: Warrior to learn the loop, Itchy Finger / Embedded / Repentant for high-DPS standard clears, Cohabitants + Flagellant for mirrored swarms, Sisyphus + Empty Nester for 4x AoE Fast 9 nukes, Ballbearer or Hoary Hoarder for recipe hunting, and Sentinel or Right Hand Man for Risen Ballbylon sky scaling.',
             [
                 ('picks', 'Which character should you choose?',
                  table(['Use case', 'Recommended picks', 'Key trade-off & next step'], [
                      ['Learning the run loop', 'Warrior, then Itchy Finger or Embedded', f'Conventional firing rules with no slot penalties · <a href="{char_url(release="Base")}">Base heroes →</a>'],
                      ['Mirrored swarm & status', f'<a href="{P}cohabitants-build/">The Cohabitants</a>, Flagellant, Tunneler', 'Half base damage per ball; rewards Maggot, Cornucopia, and active angles'],
                      ['4x AoE Fast 9 & NG+ nukes', f'<a href="{P}sisyphus-empty-nester-build/">Makeshift Sisyphus + Empty Nester</a>', 'Zero baby balls; focus purely on Magma, Nuclear Bomb, Sun, and Mudslide'],
                      ['Piercing crit DPS', f'Embedded, Shade, Repentant (<a href="{build_url(hero="embedded")}">see build →</a>)', 'High ceiling with Poison/Noxious and crit passives'],
                      ['Collecting ball evolutions', f'Ballbearer (<a href="{build_url(hero="ballbearer")}">see build →</a>)', 'Extra ball slots, but cannot equip passive items'],
                      ['Collecting passive evolutions', f'Hoary Hoarder (<a href="{build_url(hero="hoary-hoarder")}">see build →</a>)', '8 passive slots, but limited to two ball slots'],
                      ['Risen Ballbylon sky stages', f'Sentinel, Stonewaller, Right Hand Man, Recollector (<a href="{char_url(release="Risen Ballbylon")}">DLC roster →</a>)', 'Sentinel aims 360°; Stonewaller warps balls across walls; Right Hand Man deals 2× off right walls (0.5× left)']
                  ]) + paras('Filter unlock houses and Crystal costs for all 30 characters in the ' + link('characters', 'character unlock database') + '.')),
                 ('disagreement', 'Why rankings differ across playstyles', paras(
                     'Standard shooter lists rank Itchy Finger, Embedded, and Repentant at the top because they perform consistently across any biome and difficulty. High-skill Matchmaker lists rate Sisyphus + Empty Nester and Cohabitants + Flagellant higher because their specialized rules scale harder into Fast 9 and Endless.',
                     'Pick for your current goal—first clear, boss kill, Fast 9 totem farming, encyclopedia completion, or a 30-character Dominated achievement—rather than forcing one hero into every task.'
                 )),
                 ('partners', 'When you can bring two characters', paras(
                     'Build the Matchmaker in town to run two characters simultaneously. Never pair a character whose rule breaks your build: Ballbearer blocks all passive recipes (pair with Spendthrift or Embedded instead of Hoary Hoarder), and Empty Nester disables baby-ball synergies. See ' + link('best-character-combinations', 'Best Character Combinations') + ' and ' + link('builds', 'dual-character builds') + ' for tested pairings.'
                 )),
                 ('unlock', 'If a recommended character is missing', paras(
                     'Check the ' + link('characters', '30-character filterable table') + ' to see which blueprint and building unlocks them, verify that construction is finished via Harvest in town, and—for the eight Risen Ballbylon heroes—confirm you have completed the base game and gathered enough Crystals.'
                 )),
                 ('faq', 'Frequently asked questions', faq_block([
                     ('Which character should you choose first in Ball x Pit?',
                      'Start with The Warrior to learn movement and fusion cores, then move to Itchy Finger, Embedded, or Repentant for straightforward DPS, Cohabitants + Flagellant for mirrored swarms, or Makeshift Sisyphus + Empty Nester for Fast 9 AoE clears.'),
                     ('Who are the strongest Risen Ballbylon DLC characters?',
                      'The Sentinel (360-degree aiming plus indestructible nearby Crystal Monoliths), The Stonewaller (wall-warping balls), and The Right Hand Man (2x right-wall damage and an extra revive) stand out across the four sky stages.')
                 ]))
             ],
             ['best-character-combinations', 'builds', 'characters'],
             actions=[
                 (f'{P}best-character-combinations/', 'Best Character Combinations'),
                 (f'{P}cohabitants-build/', 'Cohabitants Build'),
                 (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester'),
                 (char_url(), 'Filter All 30 Characters'),
                 (char_url(release='Risen Ballbylon'), '8 Risen DLC Heroes')
             ]),

        spec('beginners-guide', 'Ball x Pit Beginner Guide: First Runs & Upgrades',
             'Start Ball x Pit with a clear run-to-town loop: choose a short recipe, collect resources, finish construction and understand Fusion versus Evolution.',
             'Ball x Pit beginner guide: your first runs & upgrades',
             'Start with Warrior, lock into one short two-ball evolution (Bomb or Magma) during your run, then return to town to place blueprints tightly outside the lift and finish construction with Harvest. Evolution creates a named recipe ball; Fusion only blends effects.',
             [
                 ('start', 'Your first run-to-town loop',
                  media_grid([
                      ('fusion-core-action', 'Fusion Core screen with three leveled balls ready to combine in Ball x Pit',
                       'Finish one short evolution first', f'Lock into <a href="{evo_url("Bomb")}">Bomb (Burn + Iron)</a> or <a href="{evo_url("Magma")}">Magma (Burn + Earthquake)</a> before Boss 1 so your damage spikes early.'),
                      ('base-horseshoe-gold', 'Compact New Ballbylon town layout with clustered mines and buildings outside the lift',
                       'Keep town buildings compact', f'Place new blueprints right outside the lift so Harvest bounces finish construction rapidly—see <a href="{P}base-layout/">Base layout →</a>.')
                  ]) + items(
                      'Start with Warrior to learn movement, wall rebounds, and XP pickup timing.',
                      f'Pick one reachable two-ball recipe from your opening offers—<a href="{evo_url("Bomb")}">Bomb (Burn + Iron)</a> or <a href="{evo_url("Magma")}">Magma (Burn + Earthquake)</a>—and level both balls to Level 3.',
                      'At a fusion core, check exact component names and choose Evolution instead of a generic Fusion.',
                      'Collect blueprints, gold, wheat, wood, and stone, then spend them in town between runs.'
                  ) + paras(
                      'Keep your first evolution short so your damage spikes before Skeleton King. Expand into multi-stage chains like Nuclear Bomb, Satan, or Nosferatu once your town upgrades are built.'
                  )),
                 ('town', 'Finish a building, not just its placement',
                  items(
                      'Confirm you have the blueprint and enough materials to place the foundation.',
                      'Place buildings tightly near the lift so your Harvest bounces hit them repeatedly.',
                      'Run Harvest and bounce characters into the unfinished site until the construction meter fills.',
                      'Check the character select or upgrade menu afterward to confirm the unlock is active.'
                  ) + paras('Buildings can be repositioned freely. For gold-mine horseshoe layouts, worker rotation, and Crystal Monolith placement, see the ' + link('base-layout', 'base layout guide') + '.')),
                 ('controls', 'Controls and clear feedback', paras(
                     'Follow the on-screen prompts for your platform (PC, Switch/Switch 2, PlayStation, Xbox, or mobile). Use side walls to bank shots into dense rows while leaving space to dodge incoming hazards. Always verify whether a fusion core prompt is offering a level-up, an Evolution, or a generic Fusion before confirming.',
                     'Ball x Pit is a single-player game without official cross-save between platforms; each platform uses its own cloud saves.'
                 )),
                 ('choices', 'Three common early detours',
                  table(['Detour', 'Better next action'], [
                      ['Chasing Nosferatu or Satan in early runs', f'Finish <a href="{evo_url("Bomb")}">Bomb</a>, <a href="{evo_url("Magma")}">Magma</a>, <a href="{evo_url("Swamp")}">Swamp</a>, or <a href="{evo_url("Glacier")}">Glacier</a> first'],
                      ['Filling passive slots randomly', f'Leave open slots when targeting <a href="{passive_url("Soul Reaver")}">Soul Reaver</a> or <a href="{passive_url("Cornucopia")}">Cornucopia</a>'],
                      ['Sprawling buildings across the whole map', f'Cluster gold mines and active construction sites right outside the lift (<a href="{P}base-layout/">layout guide</a>)']
                  ]) + paras('Use the UI highlight colors in town: blue indicates an affordable upgrade, while red means you are short on materials.')),
                 ('next', 'Choose your next task', paras(
                     'Plan recipes in ' + link('evolutions', 'Evolutions') + ', optimize your town in ' + link('base-layout', 'Base layout') + ', check all 12 boss patterns in ' + link('bosses', 'Bosses') + ', unlock two-character runs in ' + link('characters', 'Characters') + ', and move on to ' + link('new-game-plus', 'New Game Plus & Fast Mode') + ' or the ' + link('risen-ballbylon', 'Risen Ballbylon DLC') + '.'
                 ))
             ],
             ['base-layout', 'evolutions', 'bosses'],
             actions=[
                 (evo_url('Bomb'), 'Plan Bomb (Starter)'),
                 (evo_url('Magma'), 'Plan Magma (Starter)'),
                 (f'{P}base-layout/', 'Base & Gold Farm Layout'),
                 (f'{P}bosses/', 'All 12 Bosses Guide'),
                 (char_url(release='Base'), 'Base Character Unlocks')
             ]),

        spec('ghostly-shield', 'Ball x Pit Ghostly Shield: Unlock & Missing Item Checks',
             'Get Ghostly Shield into Ball x Pit’s item pool by meeting the stone-ally condition. Separate eligibility, random offers and encyclopedia registration.',
             'Ghostly Shield: why it is missing & what to check',
             'Both Ghostly Shield and Traitor’s Cowl require carrying a stone-ally passive (such as an Effigy) during your current run before they can appear in the random passive pool. Once offered, you must pick the item in that run to register it in the encyclopedia.',
             [
                 ('steps', 'Three-stage unlock check',
                  items(
                      'During a run, take a stone-ally passive such as an Effigy—merely unlocking it on your save is not enough.',
                      'Keep passive slots open and watch subsequent level-up offers; eligibility adds Ghostly Shield and Traitor’s Cowl to the random pool rather than guaranteeing them on the next level.',
                      'Select Ghostly Shield (or Traitor’s Cowl) when offered so the encyclopedia entry registers.'
                  ) + paras('Both items follow the same stone-ally prerequisite and are appearance-gated passives, not passive evolutions.')),
                 ('symptoms', 'Match the symptom to the next action',
                  table(['What you see', 'What it means', 'Next check'], [
                      ['Entry stays “???” despite high overall progress', 'The run-specific stone-ally prerequisite has not been met', 'Pick an Effigy or stone-ally passive during the run'],
                      ['You took an Effigy but have not seen the shield yet', 'It is now in the random offer pool, not a guaranteed next drop', 'Keep passive slots free and check later level-ups or rerolls'],
                      ['You saw the offer but skipped it', 'Viewing an offer does not register the encyclopedia entry', 'Pick the item during a run to record it'],
                      ['Looking for a two-item fusion recipe', 'Ghostly Shield is not a passive evolution', f'Use this check; use <a href="{P}passive-evolutions/">Passive Evolutions</a> for recipe items']
                  ])),
                 ('related-item', 'Traitor’s Cowl and character-gated passives', paras(
                     'Traitor’s Cowl shares the exact same stone-ally prerequisite as Ghostly Shield (older posts sometimes call them Ghost Shield and Traitor’s Hood).',
                     'If you are missing other passives in Risen Ballbylon, check your active hero as well: several expansion passives only appear in the level-up pool when playing specific characters. Also avoid The Ballbearer when hunting any passive, since Ballbearer disables passive items completely.'
                 )),
                 ('still-missing', 'Fastest way to finish the entry', paras(
                     f'Run <a href="{build_url(hero="hoary-hoarder")}">Hoary Hoarder</a> (8 passive slots) or a standard hero with open passive slots, pick an Effigy early, and save rerolls for passive offers later in the run. See ' + link('passive-evolutions', 'Passive evolutions') + ' for recipe-based encyclopedia entries and ' + link('trophy-guide', 'Trophy guide') + ' for encyclopedia completion milestones.'
                 ))
             ],
             ['passive-evolutions', 'characters', 'trophy-guide'],
             actions=[
                 (f'{P}passive-evolutions/', 'Passive Evolutions Planner'),
                 (build_url(hero='hoary-hoarder'), 'Hoary Hoarder 8-Slot Build'),
                 (char_url(character='the-hoary-hoarder'), 'Unlock Hoary Hoarder'),
                 (f'{P}trophy-guide/', 'Encyclopedia & Trophies')
             ]),

        spec('new-evolutions', 'Ball x Pit New Evolutions: Risen Ballbylon & Updates',
             'All 47 post-launch Ball x Pit evolutions, including all 20 Risen Ballbylon DLC recipes (Beast, Force, Water, Wood), passives, and shareable routes.',
             'Risen Ballbylon & New Evolutions',
             'Risen Ballbylon adds 20 ball evolutions (Beast, Force, Water, Wood) plus Mystic Dipper and Eyeless Spyglass. Filter all 47 post-launch recipes below and copy shareable route URLs.',
             [
                 ('lookup', 'Look up a Risen Ballbylon or update recipe', '@new-tool'),
                 ('risen', 'All 20 Risen Ballbylon evolutions (Beast, Force, Water, Wood)',
                  media_grid([
                      ('evolution-result-card', 'Risen Ballbylon evolved ball stat card showing damage scaling and secondary explosion effect',
                       'Risen Ballbylon 20 new balls', f'Beast, Force, Water, and Wood expand the chart to 89 evolutions—jump straight to <a href="{evo_url("Kaiju", set_name="Risen Ballbylon")}">Kaiju</a>, <a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide</a>, or <a href="{evo_url("Tsunami", set_name="Risen Ballbylon")}">Tsunami</a>.'),
                      ('fusion-core-action', 'Fusion Core evolution interface combining three leveled components in Ball x Pit',
                       'Multi-step post-launch chains', f'Plan <a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide</a> (Landslide + Water), <a href="{evo_url("Reaper")}">Reaper</a>, <a href="{evo_url("X Ray")}">X Ray</a>, and 4-input <a href="{evo_url("Elemental")}">Elemental</a> with carried slots checked.')
                  ]) + paras(
                      f'The Risen Ballbylon expansion ($6.99, launched 12 November 2026) adds 24 new balls—4 base types (<strong>Beast</strong>, <strong>Force</strong>, <strong>Water</strong>, <strong>Wood</strong>) plus the 20 evolutions below—and 2 passive evolutions (<a href="{passive_url("Mystic Dipper")}">Mystic Dipper</a> and <a href="{passive_url("Eyeless Spyglass")}">Eyeless Spyglass</a>). Level both ingredients to Level 3 in-run, then select Evolution at a Fusion Core. Click any <strong>Plan</strong> button below to load its full chain into the workbench above.'
                  ) + '@risen-ball-table' + paras(
                      'For all 4 sky stages, 4 sky bosses, 8 new characters, and Crystal Monolith buildings, open the ' + link('risen-ballbylon', 'Risen Ballbylon DLC guide') + '.'
                  )),
                 ('naturalist', 'Naturalist: Flesh and four-input Elemental', paras(
                     f'The 6 August 2026 free update added Flesh-based routes plus the four-ingredient <a href="{evo_url("Elemental", set_name="Naturalist")}">Elemental</a> (Burn + Freeze + Earthquake + Wind). Check your ball capacity before chasing Elemental. In English charts, Flesh + Cell is named Offspring (sometimes called Embryo) and Flesh + Stone is named Petrify (sometimes called Medusa).',
                     f'<span id="elemental"></span>Naturalist also added <a href="{combo_url(hero="ballbearer", anchor="ballbearer-partners")}">The Ballbearer</a> (double ball slots, no passives) and The Hoary Hoarder (8 passive slots, two ball slots), making it easier to dedicate a run to either ball or item recipes.'
                 )),
                 ('shadow', 'Shadow: Time and longer chains', paras(
                     f'The 27 April 2026 free update introduced Time-based evolutions, <a href="{evo_url("Reaper", set_name="Shadow")}">Reaper</a> (Soul Sucker + Heart Swallower), and <a href="{evo_url("X Ray", set_name="Shadow")}">X Ray</a> (Holy Laser + Laser Beam). Expand Reaper or X Ray in the workbench above before committing so you see every base ingredient needed.'
                 )),
                 ('regal', 'Regal: start with Stone', paras(
                     f'The 26 January 2026 free update added Stone-based recipes. Iron + Stone makes <a href="{evo_url("Steel", set_name="Regal")}">Steel</a>, and Steel + a base Horizontal or Vertical Laser makes <a href="{evo_url("Laser Cutter", set_name="Regal")}">Laser Cutter</a> (Laser Beam does not substitute for the base laser).'
                 )),
                 ('added-passives', 'Added passive recipes (11 post-launch passives)', '@new-passive-table'),
                 ('chart', 'All 47 post-launch ball recipes', '@new-ball-table'),
                 ('faq', 'Frequently asked questions', faq_block(new_evo_faq))
             ],
             ['risen-ballbylon', 'evolutions', 'passive-evolutions'],
             actions=[
                 ('#risen', 'All 20 Risen Ballbylon Recipes'),
                 (new_evo_url(set_name='Risen Ballbylon'), 'Filter Risen in Workbench'),
                 (new_evo_url(set_name='Naturalist'), 'Filter Naturalist (10)'),
                 (new_evo_url(set_name='Shadow'), 'Filter Shadow (10)'),
                 (new_evo_url(set_name='Regal'), 'Filter Regal (7)'),
                 (f'{P}risen-ballbylon/', 'Risen Ballbylon DLC')
             ],
             faq_items=new_evo_faq),

        spec('characters', 'Ball x Pit Characters: Houses & Blueprint Unlock Checks',
             'Find the house associated with each Ball x Pit character and check blueprint discovery, materials and construction before expecting a roster unlock.',
             'Ball x Pit characters: houses & unlock checks',
             'Ball x Pit has 30 playable characters: 16 base-game heroes, 6 free-update heroes (Regal, Shadow, Naturalist), and 8 Risen Ballbylon expansion heroes. Filter the roster by release set or house below, find their blueprint in runs, place the house near the lift, and finish construction with Harvest.',
             [
                 ('houses', 'All 30 characters and their houses', '@character-table'),
                 ('checks', 'Find out which unlock step is missing',
                  media_grid([
                      ('cohabitants-portrait', 'The Cohabitants character portrait and Cozy Home level-up bonus dialog in Ball x Pit',
                       'Houses unlock heroes & town perks', f'Finishing construction via Harvest unlocks the character and upgrades town perks—see <a href="{P}cohabitants-build/">The Cohabitants build →</a>.'),
                      ('sisyphus-en-roster', 'The Empty Nester and Makeshift Sisyphus paired together in the level-up HUD',
                       'Matchmaker dual-hero synergy', f'Once you build Matchmaker, pair complementary rules like <a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester →</a>.')
                  ]) + items(
                      'Look up the character’s house in the filterable 30-character table above.',
                      'Check the stage-selection blueprint indicator to see if a stage still has uncollected blueprints.',
                      'Return to town, verify you have the required Wood, Stone, Gold, or Crystals, and place the house where Harvest bounces can reach it.',
                      'Run Harvest until the construction meter completes, then re-open character selection.'
                  ) + paras(
                      'Risen Ballbylon characters require owning the expansion, completing the base game to ascend into the four sky battlefields, and spending Crystals mined from Crystal Monoliths and Crystal Caverns.'
                  )),
                 ('new-hunters', 'Which post-launch characters am I looking for?',
                  table(['Release', 'Characters', 'Key unlock & role note'], [
                      [f'<a href="{char_url(release="Regal")}">Regal (Free)</a>', 'The Falconer, The Carouser', 'Build Falconry Hut and Party House'],
                      [f'<a href="{char_url(release="Shadow")}">Shadow (Free)</a>', 'The Tunneler, The Tiptoer', 'Build Stone Domain and Hidden Temple'],
                      [f'<a href="{char_url(release="Naturalist")}">Naturalist (Free)</a>', 'The Ballbearer, The Hoary Hoarder', f'Ball House (extra balls, no passives) / Unstable Tower (8 passives, 2 balls) · <a href="{build_url(hero="hoary-hoarder")}">Builds →</a>'],
                      [f'<a href="{char_url(release="Risen Ballbylon")}">Risen Ballbylon (DLC)</a>', 'Sentinel, Right Hand Man, Wallbreaker, Recollector, Scandalmonger, Scrupulous Scoundrel, Conduit, Stonewaller', 'Sky-biome blueprints + Crystals (Guard House 50 Wood + 100 Crystal; Circus Tent 5,000 Gold + 600 Crystal)']
                  ]) + paras(
                      'Each Risen Ballbylon house also adds a town or combat bonus—such as Guard House protecting nearby Crystal Monoliths from breaking, or Circus Tent granting an extra battle revive at 75% HP. See ' + link('risen-ballbylon', 'Risen Ballbylon guide') + ' for all eight building bonuses.'
                  )),
                 ('construction', 'The blueprint is not the finished house', paras(
                     'If you already found a blueprint but the character is still locked, inspect your town for an unfinished foundation. Placing a house only starts construction—you must bounce Harvest workers into it until the meter fills. Use ' + link('base-layout', 'tight Harvest layouts') + ' to finish expensive buildings faster.'
                 )),
                 ('choose', 'Once the character appears', paras(
                     'Use ' + link('character-tier-list', 'Character tier list') + ' or our deep single-hero guides (' + link('cohabitants-build', 'Cohabitants') + ' · ' + link('sisyphus-empty-nester-build', 'Sisyphus + Empty Nester') + ') to plan your run, and track stage clears in the ' + link('trophy-guide', 'Trophy guide') + '.'
                 )),
                 ('faq', 'Frequently asked questions', faq_block([
                     ('How many playable characters are in Ball x Pit?',
                      'Ball x Pit has 30 playable characters in total: 16 base-game heroes, 6 free-update heroes across Regal, Shadow, and Naturalist, and 8 expansion heroes in Risen Ballbylon.'),
                     ('Why is a character still locked after I found their blueprint?',
                      'Placing a house blueprint only starts construction; you must bounce Harvest workers into the unfinished foundation in town until the construction meter reaches 100 percent.')
                 ]))
             ],
             ['cohabitants-build', 'character-tier-list', 'risen-ballbylon'],
             actions=[
                 (char_url(release='Risen Ballbylon'), 'Filter 8 Risen DLC Heroes'),
                 (char_url(release='Naturalist'), 'Filter Naturalist Heroes'),
                 (f'{P}cohabitants-build/', 'Cohabitants Build'),
                 (f'{P}sisyphus-empty-nester-build/', 'Sisyphus + Empty Nester'),
                 (f'{P}base-layout/', 'Crystal & Harvest Layout')
             ]),

        spec('trophy-guide', 'Ball x Pit Trophy Guide: Route & Clear Checklist',
             'Plan Ball x Pit’s base-game trophies with a character-by-stage clear checklist, Matchmaker pairing checks and links to missing evolution requirements.',
             'Ball x Pit trophy guide: route & clear checklist',
             'Build permanent town upgrades and the Matchmaker first so every two-character clear counts for both heroes at once. Use Fast Mode (clearing Fast 9 auto-credits Fast 1–8) to farm totem bonuses quickly, track the 16 original heroes below for the base platinum, and use the Risen Ballbylon list for the 19 expansion achievements.',
             [
                 ('route', 'Fastest route that avoids repeat clears',
                  media_grid([
                      ('boss-the-moon', 'The Moon final base-game boss fight in The Vast x Void during a Fast 9 clear in Ball x Pit',
                       '8 unique Moon clears unlock NG+', f'Pair two uncredited heroes via Matchmaker so four clears of <a href="{P}bosses/#base-late">The Moon</a> unlock New Game Plus and Risen Ballbylon.'),
                      ('boss-eight-greats', 'The Eight Greats final Risen Ballbylon boss fight in The Outstretched x Spire',
                       '30-character Dominated clears', f'Risen Ballbylon adds twelve 30-character Dominated achievements—pair fast wave-clear heroes like <a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester</a> with weaker partners.')
                  ]) + items(
                      'Push through all eight base stages while collecting blueprints and finishing town construction—prioritize the Matchmaker so you can bring two characters per run.',
                      'Pair two characters who both still need the same stage, cutting total clear runs in half.',
                      'Once Fast tiers are available, jump straight to the highest Fast tier you can beat: clearing a higher Fast tier automatically credits all lower Fast tiers for that character and rapidly levels your stage totems.',
                      f'Handle encyclopedia stragglers in dedicated runs—use the evolution finder for <a href="{evo_url("Satan")}">Satan</a> and <a href="{evo_url("Nosferatu")}">Nosferatu</a>, and an Effigy run for <a href="{P}ghostly-shield/">Ghostly Shield &amp; Traitor’s Cowl</a>.'
                  ) + paras('See ' + link('new-game-plus', 'New Game Plus & Fast Mode') + ' for how Fast Mode downward credit and NG+ gears work.')),
                 ('checklist', 'Base-game character × stage clear checklist', '@trophy-tool'),
                 ('risen-trophies', 'Risen Ballbylon DLC: 19 new achievements',
                  table(['Achievement group', 'Requirement', 'Count'], [
                      ['Sky stage clears', f'Complete FLOODEDxSEWERS, SHADOWEDxALLEYS, CASTLExRAMPARTS, and OUTSTRETCHEDxSPIRE (<a href="{P}bosses/#risen-bosses">boss tips →</a>)', '4'],
                      ['Sky stage Dominated', 'Complete each of the 4 Risen Ballbylon stages with all 30 characters', '4'],
                      ['Base stage Dominated', 'Complete each of the 8 original stages with all 30 characters', '8'],
                      ['Crystalline', f'Collect 1,000 Crystals in total (<a href="{P}base-layout/#crystal-setup">Crystal Monolith setup →</a>)', '1'],
                      ['Risen Scholar', f'Unlock every Risen Ballbylon entry in the Encyclopedia (<a href="{new_evo_url(set_name="Risen Ballbylon")}">20 DLC balls →</a>)', '1'],
                      ['Ballbylon Falls Again', 'Complete the Risen Ballbylon DLC', '1']
                  ]) + paras('Because the Dominated achievements require all 30 characters (16 base + 6 free updates + 8 DLC), always run two-character Matchmaker pairs to halve the clear count. Full DLC stage and crystal farming tips are in the ' + link('risen-ballbylon', 'Risen Ballbylon guide') + '.')),
                 ('collect', 'Separate the collection tasks',
                  table(['What is missing', 'Use this task', 'Common mistake'], [
                      ['Satan or Nosferatu', f'Expand <a href="{evo_url("Satan")}">Satan</a> or <a href="{evo_url("Nosferatu")}">Nosferatu</a> in Evolutions', 'Assuming a generic fused ball counts as the named evolution'],
                      ['Ghostly Shield / Traitor’s Cowl', f'Follow the <a href="{P}ghostly-shield/">stone-ally Effigy check</a>', 'Assuming unlocking all characters auto-fills every passive'],
                      ['Passive evolutions', f'Check <a href="{P}passive-evolutions/">Passive Evolutions</a> with open slots', 'Confusing encyclopedia ownership with carrying ingredients in the run'],
                      ['30-character Dominated clears', f'Filter all 30 heroes in <a href="{char_url()}">Characters</a>, then pair via Matchmaker', 'Tracking only the original 16 heroes for DLC Dominated achievements']
                  ]) + paras('Dedicated collection runs with Ballbearer (balls) or Hoary Hoarder (passives) save hours over trying to force long chains during hard clears.')),
                 ('time', 'How long does completion take?', paras(
                     'Expect roughly 25–30 hours for the base-game platinum/100% trophy route once you use Matchmaker dual-clears and Fast Mode shortcuts. Completing all 19 Risen Ballbylon achievements—especially the twelve 30-character Dominated clears and Risen Scholar—adds substantial endgame time on top of the base list.'
                 )),
                 ('scope', 'Checklist storage and scope', paras(
                     'The interactive matrix above tracks the 16 original characters across the 8 base stages for the base-game platinum. Ticks are saved locally in this browser only and do not sync to Steam or console saves. Use Reset to clear local ticks; the table remains readable without JavaScript.'
                 )),
                 ('faq', 'Frequently asked questions', faq_block([
                     ('How long does the Ball x Pit platinum or 100% trophy route take?',
                      'Expect roughly 25 to 30 hours for the base-game platinum when pairing uncredited characters via the Matchmaker and using Fast 9 downward auto-completion; the 19 Risen Ballbylon achievements add twelve 30-character Dominated clears on top.'),
                     ('Do Matchmaker dual-character clears count for both heroes?',
                      'Yes. Clearing a stage with two characters via the Matchmaker credits both heroes at once for stage trophies, NG+ gears, and 30-character Dominated achievements.')
                 ]))
             ],
             ['new-game-plus', 'bosses', 'characters'],
             actions=[
                 ('#checklist', 'Jump to Clear Checklist'),
                 (evo_url('Nosferatu'), 'Plan Nosferatu'),
                 (evo_url('Satan'), 'Plan Satan'),
                 (f'{P}ghostly-shield/', 'Ghostly Shield Unlock'),
                 (f'{P}bosses/', 'All 12 Bosses'),
                 (f'{P}new-game-plus/', 'Fast 9 & NG+ Guide')
             ]),

        spec('risen-ballbylon', 'Ball x Pit: Risen Ballbylon DLC Guide — Stages, Characters & Evolutions',
             'Complete Risen Ballbylon DLC guide for Ball x Pit: how to access the expansion, all 4 sky stages, 8 new characters and Crystal buildings, 20 ball evolutions, and 19 achievements.',
             'Ball x Pit: Risen Ballbylon DLC guide',
             'Risen Ballbylon ($6.99, launched 12 November 2026) unlocks once you complete the base game. Instead of descending, the lift ascends into 4 sky battlefields with 4 new bosses, 8 new characters, 24 new balls (including 20 evolutions across Beast, Force, Water, and Wood), 45 new passives, 20 buildings, Crystals, and 19 achievements.',
             [
                 ('access', 'How to access Risen Ballbylon',
                  media_grid([
                      ('boss-whale', 'Whale sky boss fight inside The Flooded x Sewers in Risen Ballbylon DLC',
                       '4 sky layers & 4 sky bosses', f'Clear the base campaign first, then ascend through Whale, Merciless Quartet, Shield Knight, and The Eight Greats (<a href="{P}bosses/#risen-bosses">boss tips →</a>).'),
                      ('evolution-result-card', 'Risen Ballbylon evolved ball stat card displaying high damage and explosion triggers',
                       '20 new ball evolutions', f'Click any Risen evolution below to open its full multi-step tree pre-filtered in the <a href="{new_evo_url(set_name="Risen Ballbylon")}">Evolution Finder →</a>.')
                  ]) + items(
                      'Own the Risen Ballbylon expansion ($6.99 on Steam and consoles/mobile storefronts).',
                      'Complete the base-game campaign first—the expansion cannot be entered on a fresh save before clearing the pit.',
                      'Use the lift to ascend into the sky layers, starting with The Flooded x Sewers.'
                  ) + paras(
                      'If you want to verify regional pricing or store availability, check the <a href="https://store.steampowered.com/app/4008250/BALL_x_PIT_Risen_Ballbylon/" target="_blank" rel="noopener noreferrer">Steam Risen Ballbylon store page ↗</a>.'
                  )),
                 ('stages', 'All 4 new sky battlefields and bosses',
                  table(['Order', 'Battlefield', 'Stage boss', 'What it unlocks / notable drops'], [
                      ['1', 'The Flooded x Sewers', f'<a href="{P}bosses/#risen-bosses">Whale</a>', 'Opening sky layer; drops blueprints including Chiseled Dwelling (Scrupulous Scoundrel)'],
                      ['2', 'The Shadowed x Alleys', f'<a href="{P}bosses/#risen-bosses">Merciless Quartet</a>', 'Second floating city tier with denser enemy waves and sky blueprints'],
                      ['3', 'The Castle x Ramparts', f'<a href="{P}bosses/#risen-bosses">Shield Knight</a>', 'Clearing unlocks Guard House (Sentinel) and Circus Tent (Right Hand Man) progression'],
                      ['4', 'The Outstretched x Spire', f'<a href="{P}bosses/#risen-bosses">The Eight Greats</a>', 'Final sky layer; completing it finishes the DLC campaign (Ballbylon Falls Again)']
                  ]) + paras('The expansion adds over 40 new enemy types and four new stage bosses across these layers.')),
                 ('crystals', 'Crystals and the 8 new character buildings',
                  table(['Character', 'House / building', 'Town or combat bonus'], [
                      ['The Sentinel', 'Guard House (50 Wood, 100 Crystal)', '360° aiming in combat; Crystal Monoliths within 4 tiles become indestructible from harvesting'],
                      ['The Right Hand Man', 'Circus Tent (5,000 Gold, 600 Crystal)', 'Balls deal 2× damage off the right wall (0.5× left); grants an extra battle revive at 75% HP'],
                      ['The Wallbreaker', 'Unwalled Garden', 'Nearby Crystal Monoliths regrow 45% faster'],
                      ['The Recollector', 'Disheveled Studio', 'Time starter; balls return to you after reaching your cursor; +10% Crystal yield overall'],
                      ['The Scandalmonger', 'Glass House', 'Grants +30 Crystals whenever a nearby Crystal Monolith is destroyed'],
                      ['The Scrupulous Scoundrel', 'Chiseled Dwelling', 'Automatically harvests nearby Crystal Monoliths every 10 minutes'],
                      ['The Conduit', 'Copper Cottage', 'Bouncing grants a 10% chance to trigger supplementary bonuses'],
                      ['The Stonewaller', 'Sky-biome house blueprint', 'Balls warp to the opposite side of the screen the first time they hit a wall']
                  ]) + paras('Crystals are mined from Crystal Monoliths (which break when fully harvested unless protected by Sentinel’s Guard House) and Crystal Caverns (50% chance per bounce to mine a Crystal, up to 100 times per cavern). Place Guard House, Unwalled Garden, and Chiseled Dwelling together—see ' + link('base-layout', 'Base layout & Crystal Monolith guide') + '.')),
                 ('evolutions', 'All 20 Risen Ballbylon ball evolutions',
                  table(['Line', 'Evolution (open in finder)', 'Ingredients'], [
                      ['Beast', f'<a href="{evo_url("Hedgehog", set_name="Risen Ballbylon")}">Hedgehog →</a>', 'Beast + Bleed'],
                      ['Beast', f'<a href="{evo_url("Kaiju", set_name="Risen Ballbylon")}">Kaiju →</a>', 'Beast + Earthquake'],
                      ['Beast', f'<a href="{evo_url("Thunderbird", set_name="Risen Ballbylon")}">Thunderbird →</a>', 'Beast + Lightning'],
                      ['Beast', f'<a href="{evo_url("Werewolf", set_name="Risen Ballbylon")}">Werewolf →</a>', 'Beast + Vampire'],
                      ['Beast', f'<a href="{evo_url("Wolfpack", set_name="Risen Ballbylon")}">Wolfpack →</a>', 'Beast + Brood Mother'],
                      ['Force', f'<a href="{evo_url("Bullet", set_name="Risen Ballbylon")}">Bullet →</a>', 'Force + Iron'],
                      ['Force', f'<a href="{evo_url("Gale", set_name="Risen Ballbylon")}">Gale →</a>', 'Force + Wind'],
                      ['Force', f'<a href="{evo_url("Misfortune", set_name="Risen Ballbylon")}">Misfortune →</a>', 'Force + Dark'],
                      ['Force', f'<a href="{evo_url("Stalagmite", set_name="Risen Ballbylon")}">Stalagmite →</a>', 'Force + Earthquake'],
                      ['Force', f'<a href="{evo_url("Waterfall", set_name="Risen Ballbylon")}">Waterfall →</a>', 'Force + Water'],
                      ['Water', f'<a href="{evo_url("Rot", set_name="Risen Ballbylon")}">Rot →</a>', 'Water + Wood'],
                      ['Water', f'<a href="{evo_url("Siren", set_name="Risen Ballbylon")}">Siren →</a>', 'Water + Charm'],
                      ['Water', f'<a href="{evo_url("Steam", set_name="Risen Ballbylon")}">Steam →</a>', 'Water + Burn'],
                      ['Water', f'<a href="{evo_url("Tsunami", set_name="Risen Ballbylon")}">Tsunami →</a>', 'Water + Earthquake'],
                      ['Water', f'<a href="{evo_url("Water Bug", set_name="Risen Ballbylon")}">Water Bug →</a>', 'Water + Brood Mother'],
                      ['Water', f'<a href="{evo_url("Mudslide", set_name="Risen Ballbylon")}">Mudslide →</a>', 'Landslide + Water (or Sandstorm + Water)'],
                      ['Wood', f'<a href="{evo_url("Ash", set_name="Risen Ballbylon")}">Ash →</a>', 'Wood + Burn'],
                      ['Wood', f'<a href="{evo_url("Fruit", set_name="Risen Ballbylon")}">Fruit →</a>', 'Wood + Cell'],
                      ['Wood', f'<a href="{evo_url("Ironwood", set_name="Risen Ballbylon")}">Ironwood →</a>', 'Wood + Iron'],
                      ['Wood', f'<a href="{evo_url("Ivy", set_name="Risen Ballbylon")}">Ivy →</a>', 'Wood + Poison']
                  ]) + paras(f'Every evolution link above opens pre-selected in the <a href="{new_evo_url(set_name="Risen Ballbylon")}">Risen Ballbylon recipe finder</a> so you can expand multi-step chains like Mudslide immediately.')),
                 ('passives', 'New passives and passive evolutions', paras(
                     f'Risen Ballbylon adds 45 new passives—including Lucky Coin, Eldritch Gauntlet, Vampire’s Kiss, Volatile Explosive, and Relentless Whip—plus new passive evolutions <a href="{passive_url("Mystic Dipper")}">Mystic Dipper</a> (Ancient Ladle + Magic Staff) and <a href="{passive_url("Eyeless Spyglass")}">Eyeless Spyglass</a> (Bent Spyglass + Silver Blindfold).',
                     'Several expansion passives are tied to specific characters in your active loadout. If a DLC passive never appears despite rerolls, rotate through your unlocked roster and check ' + link('passive-evolutions', 'Passive evolutions') + '.'
                 )),
                 ('achievements', 'Risen Ballbylon achievements overview', paras(
                     'The DLC adds 19 achievements: clearing all 4 sky stages (4), clearing all 4 sky stages and 8 base stages with all 30 characters (12 Dominated achievements), collecting 1,000 Crystals (Crystalline), finishing the DLC encyclopedia (Risen Scholar), and completing the expansion (Ballbylon Falls Again). Track your clears in the ' + link('trophy-guide', 'Trophy guide') + '.'
                 ))
             ],
             ['bosses', 'evolutions', 'base-layout'],
             actions=[
                 (new_evo_url(set_name='Risen Ballbylon'), 'Filter 20 Risen Evolutions'),
                 (f'{P}bosses/#risen-bosses', '4 Sky Bosses Guide'),
                 (f'{P}base-layout/#crystal-setup', 'Crystal Monolith Layout'),
                 (char_url(release='Risen Ballbylon'), '8 Risen DLC Heroes'),
                 (passive_url('Eyeless Spyglass'), 'Plan Eyeless Spyglass'),
                 (passive_url('Mystic Dipper'), 'Plan Mystic Dipper')
             ]),

        spec('base-layout', 'Ball x Pit Base Layout Guide: Gold Farm, Harvest & Buildings',
             'Optimize your Ball x Pit base layout for fast Harvest gold farming, stone balance, character stat auras, and Risen Ballbylon Crystal Monoliths.',
             'Ball x Pit base layout: gold farm, harvest & crystal zones',
             'The optimal Ball x Pit base layout eliminates empty bounce tiles across four zones: a 3-3-1 inverted-U Gold Mine pocket right outside the lift (reset Harvest fees via quick pit deaths), Veteran’s Hut centered inside your character-house ring (+30% XP), infinite-growth buildings (Capitolium, Grand Museum) beside stat buffers, and Risen Ballbylon Crystal Monoliths within 4 tiles of Guard House, Unwalled Garden, and Chiseled Dwelling.',
             [
                 ('layout-planner', 'Optimal base layout blueprints (switch by stage)', '@layout-switcher'),
                 ('gold-farm', 'The Gold Mine horseshoe & Harvest reset loop',
                  media_grid([
                      ('base-horseshoe-gold', 'Compact New Ballbylon town base layout with clustered buildings, mines, and 71,716 gold in Ball x Pit',
                       'Tight compact blocks beat sprawl', 'Use mines, guilds, and character houses as your own walls so Harvest ricochets stay trapped inside high-value resource pockets.'),
                      ('upgrade-loadout-ui', 'Town and run resource summary showing Wood, Stone, Gold, and upgrade choices in Ball x Pit',
                       'Convert excess gold via Market', 'Run dedicated Gold Mine Harvest bursts, reset costs in a quick run, and swap excess Gold or Wheat through the Market whenever Stone or Wood stalls construction.')
                  ]) + items(
                      'Place 3 Gold Mines on the left, 3 on the right, and 1 across the back directly in front of the lift exit, leaving a narrow central bounce pocket.',
                      'Before a dedicated gold-farming Harvest, temporarily unassign workers from non-essential nodes and stack them into your clustered Gold Mines.',
                      'Launch Harvest straight into the pocket so characters ping-pong inside the enclosed box, buying extra harvests while fees stay low.',
                      '<strong>Harvest fee reset loop:</strong> Once extra Harvest costs spike, start any pit run and let your character die immediately to reset Harvest time and fees back to base values, then repeat.',
                      'Reassign workers back to Stone, Wood, and Wheat once your gold target is met, and use the Market to convert surplus Wheat or Gold into bottleneck materials.'
                  ) + paras('Never scatter Gold Mines across the map—empty space wastes bounce momentum and cuts gold per Harvest dramatically.')),
                 ('endgame-grid', 'Endgame zero-waste district layout (Veteran’s Hut & infinite buildings)',
                  table(['Town zone', 'Core buildings to place', 'Exact spatial rule & payoff'], [
                      ['Center: XP Housing Ring', '<strong>Veteran’s Hut</strong> surrounded by all character houses', 'Keeps every resident inside Veteran’s Hut’s +30% XP aura; leave an expansion edge for the 8 Risen Ballbylon houses'],
                      ['Output Core: Infinite Builders', '<strong>Capitolium</strong>, <strong>Grand Museum</strong>, Hospital, Wagon Factory, Warrior’s/Marksman’s Guilds', 'Cluster infinite-growth resource sinks beside stat buffers (Iron Fortress, Captain’s Quarters, Abbey) and match production node ratios to their ongoing costs'],
                      ['Outer Perimeter: Bounce Walls', '<strong>Stone Quarries</strong>, Lumbermills, Wheat Farms & passive houses', 'Line the outer cliffs with functional production rows and narrow Harvester aisles instead of empty gaps so workers never waste air time']
                  ]) + paras(
                      'Passive resource structures that produce without assigned workers belong inside your main Harvest sweep zone, while active workers rotate onto whichever material bottlenecks your next Capitolium or house upgrade.'
                  )),
                 ('crystal-setup', 'Risen Ballbylon Crystal Monolith layout rules',
                  table(['Crystal Monolith strategy', 'Buildings to group together', 'Exact effect & best use'], [
                      ['Indestructible passive farm (Recommended)', '<strong>Guard House</strong> (Sentinel) + <strong>Chiseled Dwelling</strong> (Scrupulous Scoundrel) + <strong>Unwalled Garden</strong> (Wallbreaker)', 'Monoliths within 4 tiles of Guard House never break; Chiseled Dwelling auto-harvests every 10 min; Unwalled Garden speeds regrowth +45%'],
                      ['Intentional break burst farm', '<strong>Glass House</strong> (Scandalmonger) + <strong>Unwalled Garden</strong> (Wallbreaker)', 'Grants +30 Crystals every time a nearby Crystal Monolith breaks, then regrows it 45% faster'],
                      ['Global Crystal multiplier', '<strong>Disheveled Studio</strong> (Recollector) + Crystal Caverns', '+10% global Crystal yield across town; Caverns have a 50% chance per bounce to mine Crystals (up to 100 hits per cavern)']
                  ]) + paras(
                      f'Crystal Monoliths normally shatter once fully harvested, slowing down expensive unlocks like Circus Tent (600 Crystal). Check all 8 sky hero building costs in <a href="{char_url(release="Risen Ballbylon")}">Risen Ballbylon Characters →</a> or the full ' + link('risen-ballbylon', 'Risen Ballbylon guide') + '.'
                  )),
                 ('zones', 'Base zones by progression stage',
                  table(['Stage', 'Priority layout goal', 'Key buildings to group'], [
                      ['Early game', 'Narrow funnel directly outside the lift', 'Active construction sites, Wheat Farms, Lumberyards, and first Gold Mines'],
                      ['Mid game', 'Solve the Stone bottleneck', 'Tight Stone Quarry maze with Wheat Fields woven into aisles + Workers Guild upgrades'],
                      ['Late game', 'Zero-waste aura and infinite-builder grid', 'Veteran’s Hut housing ring + Capitolium/Grand Museum core + Iron Fortress/Captain’s Quarters buffers'],
                      ['Risen Ballbylon', 'Automated Crystal Monolith district', 'Crystal Monoliths + Guard House + Unwalled Garden + Chiseled Dwelling']
                  ]) + paras('Use functional buildings (mines, guilds, market stalls) as physical perimeter walls rather than leaving gaps against the outer cliffs.')),
                 ('tips', 'Quick Harvest and upgrade checklist',
                  items(
                      'Watch building highlight colors: blue means you can afford the upgrade now; red means you are short on resources.',
                      'Reposition unfinished character houses directly in front of the lift until their construction meter fills, then move them into your Veteran’s Hut XP ring.',
                      'Upgrade economy and Workers Guild capacity before building empty cosmetic sprawl.'
                  ) + paras('Still missing a character’s house blueprint? Filter the ' + link('characters', '30-character unlock database') + ', pick top pairings in ' + link('best-character-combinations', 'Best Character Combinations') + ', or start with the ' + link('beginners-guide', 'Beginner’s guide') + '.')),
                 ('faq', 'Frequently asked questions', faq_block(base_layout_faq))
             ],
             ['risen-ballbylon', 'characters', 'beginners-guide'],
             actions=[
                 ('#layout-planner', 'Switch 4 Layout Blueprints'),
                 ('#gold-farm', 'Gold Mine U-Shape & Reset'),
                 ('#endgame-grid', 'Endgame Zero-Waste Grid'),
                 ('#crystal-setup', 'Crystal Monolith 4-Tile Rule'),
                 (char_url(release='Risen Ballbylon'), '8 Crystal Hero Houses'),
                 (f'{P}risen-ballbylon/', 'Risen Ballbylon DLC')
             ],
             faq_items=base_layout_faq),

        spec('new-game-plus', 'Ball x Pit New Game Plus & Fast Mode Guide: Unlock & Gears',
             'How to unlock New Game Plus (NG+) in Ball x Pit, how Fast Mode auto-credits lower tiers, and how to earn NG+ gears without getting stuck.',
             'Ball x Pit New Game Plus & Fast Mode guide',
             'Unlock New Game Plus (NG+) by clearing the final base stage (VASTxVOID) with 8 different characters, then use the arrows on the map selection screen to switch into NG+. In both Normal and NG+, beating a higher Fast tier (such as Fast 9) automatically credits every lower Fast tier for that character.',
             [
                 ('unlock', 'How to unlock and enter New Game Plus',
                  media_grid([
                      ('boss-dragon-prince', 'Dragon Prince high-speed NG+ Fast 9 battle in The Smoldering x Depths',
                       'Fast 9 auto-credits Fast 1–8', 'Jump directly to your highest clearable Fast tier to credit all lower tiers at once and level stage totems rapidly.'),
                      ('sisyphus-en-boss', 'Makeshift Sisyphus and Empty Nester clearing a Fast 9 boss encounter with piercing lasers',
                       'Matchmaker halves gear runs', f'Dual-hero clears credit both heroes simultaneously—try <a href="{P}sisyphus-empty-nester-build/">Sisyphus + Empty Nester</a> or <a href="{P}cohabitants-build/">Cohabitants</a>.')
                  ]) + items(
                      f'Clear the final base-game stage (VASTxVOID / <a href="{P}bosses/#base-late">The Moon</a>) with 8 different characters.',
                      'Open the stage/map selection screen and look for the directional arrows or top mode toggle.',
                      'Switch the map state from standard progression over to New Game+ before starting your run.'
                  ) + paras('Remember that Matchmaker dual-character clears count for both heroes at once, so four unique pairs are enough to reach 8 distinct clears.')),
                 ('fast-mode', 'How Fast Mode downward auto-completion works', paras(
                     'You do not need to grind Fast 1, Fast 2, Fast 3, and so on one by one. Completing a stage on a higher Fast tier—such as Fast 9—automatically clears and awards credit for every lower Fast tier (Fast 1 through Fast 8) for that character.',
                     'Those retroactive clears rapidly level your stage totems and statues, whose passive power bonuses outscale standard character leveling and early town upgrades. The same Fast-tier shortcut applies inside NG+.'
                 )),
                 ('gears', 'How to get gears in NG+ (and why gears stop dropping)',
                  table(['Rule / symptom', 'How it actually works', 'What to do'], [
                      ['Core gear rule', 'You earn 1 gear per stage for the first clear with each unique character', 'Pick a character who does not yet have a checkmark on that stage'],
                      ['Lift asks for 8 gears in NG+', 'NG+ tracks gears separately from base-game clears', 'Clear your highest unlocked NG+ stage with 8 different characters'],
                      ['No gears dropping after winning', 'Most common cause: running Normal/Fast instead of toggling to NG+, or repeating a character', 'Check the NG+ toggle on map select and switch to an uncredited pair']
                  ]) + paras('Standard base-game clears and NG+ clears are completely separate progression ladders—beating an NG+ stage does not backfill missing base-game stage clears.')),
                 ('compare', 'Normal vs Fast vs Endless vs New Game+',
                  table(['Mode', 'How to access', 'Best reason to play'], [
                      ['Normal', 'Default from the start', 'Learning enemy patterns, unlocking early blueprints, and first clears'],
                      ['Fast (Fast 1–9)', 'Speed modifier on stage select', 'Jump straight to your highest beatable Fast tier to auto-clear lower speeds and power-level totems'],
                      ['Endless', 'Added in the Regal free update', f'Stress-testing long-chain evolutions and sustain builds (<a href="{evo_url("Nosferatu")}">Nosferatu</a>, <a href="{evo_url("Satan")}">Satan</a>)'],
                      ['New Game+ (NG+)', 'Clear final stage with 8 different characters', 'Higher difficulty ladder, separate gear progression, and maximum totem scaling']
                  ]) + paras('For builds that hold up in Fast 9 and NG+, run ' + link('sisyphus-empty-nester-build', 'Sisyphus + Empty Nester') + ' or ' + link('cohabitants-build', 'The Cohabitants') + ', review ' + link('bosses', 'All 12 Bosses') + ', and track clears in the ' + link('trophy-guide', 'Trophy guide') + '.'))
             ],
             ['trophy-guide', 'bosses', 'sisyphus-empty-nester-build'],
             actions=[
                 (f'{P}sisyphus-empty-nester-build/', 'Fast 9 Nuke Build'),
                 (f'{P}cohabitants-build/', 'Cohabitants Swarm Build'),
                 (f'{P}bosses/', 'All 12 Bosses'),
                 (evo_url('Hemorrhage'), 'Plan Hemorrhage (NG+)'),
                 (f'{P}trophy-guide/', 'Trophy Clear Checklist')
             ]),
    ]
