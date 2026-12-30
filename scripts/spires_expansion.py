"""Spires of Azeroth 2026-12-30 benchmark expansion (SOP v3.144, stdlib only).

Adds 7 high-intent pages aligned with the calamityroblox.org benchmark:
  1. /spires-of-azeroth/talent-calculator/ (zero-storage URL-shareable 51-pt planner + Hardened Foes math)
  2. /spires-of-azeroth/bosses/ragnaros/
  3. /spires-of-azeroth/bosses/nefarian/
  4. /spires-of-azeroth/bosses/cthun/
  5. /spires-of-azeroth/bosses/kelthuzad/
  6. /spires-of-azeroth/races/ (all 10 races & exact 0-cost racial cards tier list + class/boss pairings)
  7. /spires-of-azeroth/updates/ (v1.0.0-v1.0.6 + 20261126a changelog & verified zero-code Codes Status)
"""
import json
from html import escape
from pathlib import Path

P = '/spires-of-azeroth/'
GAME = 'https://thewowdb.com/spiresofazeroth/'
RELEASE = 'https://github.com/Chrisl252/spiresofazeroth/releases/latest'
REPO = 'https://github.com/Chrisl252/spiresofazeroth'
BUILD = '20261126a'
DESKTOP_VER = 'v1.0.6'
UPDATED = '30 December 2026'

# Official TBC Classic race x class matrix verified from engine/character.js (build 20261126a)
RACE_CLASS_MATRIX = {
    'human': ['warrior', 'paladin', 'rogue', 'priest', 'mage', 'warlock'],
    'dwarf': ['warrior', 'paladin', 'hunter', 'rogue', 'priest'],
    'nightelf': ['warrior', 'hunter', 'rogue', 'priest', 'druid'],
    'gnome': ['warrior', 'rogue', 'mage', 'warlock'],
    'draenei': ['warrior', 'paladin', 'hunter', 'priest', 'shaman', 'mage'],
    'orc': ['warrior', 'hunter', 'rogue', 'shaman', 'warlock'],
    'undead': ['warrior', 'rogue', 'priest', 'mage', 'warlock'],
    'tauren': ['warrior', 'hunter', 'shaman', 'druid'],
    'troll': ['warrior', 'hunter', 'rogue', 'priest', 'shaman', 'mage'],
    'bloodelf': ['paladin', 'hunter', 'rogue', 'priest', 'mage', 'warlock'],
}

# Exact 10-race mapping verified from engine/racials.js & engine/character.js (build 20261126a)
RACE_CATALOG = [
    {
        'race': 'draenei', 'raceName': 'Draenei', 'faction': 'Alliance', 'cardId': 'racial-gift-of-the-naaru',
        'tier': 'S', 'drawback': 'None (zero penalty, exhausts after use)',
        'bestFor': 'Shaman, Mage, Priest, Paladin, Warrior, Hunter (first clears)',
        'bestClasses': ['shaman', 'mage', 'priest'],
        'bossEdge': 'Smooths Act 5–6 chip damage across Ragnaros and C\'Thun without hurting your turn.',
    },
    {
        'race': 'undead', 'raceName': 'Undead', 'faction': 'Horde', 'cardId': 'racial-will-of-the-forsaken',
        'tier': 'S', 'drawback': 'Situational cleanse (still grants 4 Block for 0 Energy)',
        'bestFor': 'Warlock, Priest, Rogue, Mage, Warrior (Nefarian & C\'Thun clears)',
        'bestClasses': ['warlock', 'priest', 'rogue'],
        'bossEdge': 'Cleanses Nefarian Bellowing Roar (Fear) and C\'Thun Madness while adding 4 free Block.',
    },
    {
        'race': 'bloodelf', 'raceName': 'Blood Elf', 'faction': 'Horde', 'cardId': 'racial-arcane-torrent',
        'tier': 'S', 'drawback': 'Lose 3 HP',
        'bestFor': 'Paladin, Warlock, Mage, Priest, Hunter, Rogue (extra 0-cost interrupt)',
        'bestClasses': ['paladin', 'warlock', 'mage'],
        'bossEdge': 'Free 0-Energy cast interrupt against Nefarian Shadow Flame, Kel\'Thuzad Detonate Mana and Ragnaros Magma Blast.',
    },
    {
        'race': 'human', 'raceName': 'Human', 'faction': 'Alliance', 'cardId': 'racial-perception',
        'tier': 'A', 'drawback': 'Veiled removal is situational, but Scry 3 + Draw 1 is always deck-neutral',
        'bestFor': 'Warrior, Paladin, Mage, Rogue, Priest, Warlock (combo consistency)',
        'bestClasses': ['warrior', 'paladin', 'mage'],
        'bossEdge': 'Digs 3 cards deep for Shield Wall, Ice Block or an interrupt before lethal raid boss turns.',
    },
    {
        'race': 'gnome', 'raceName': 'Gnome', 'faction': 'Alliance', 'cardId': 'racial-escape-artist',
        'tier': 'A', 'drawback': 'Cleanse is situational, though 3 Block + Draw 1 cycles cleanly for 0 Energy',
        'bestFor': 'Mage, Warlock, Warrior, Rogue (Kel\'Thuzad & Ragnaros runs)',
        'bestClasses': ['mage', 'warlock'],
        'bossEdge': 'Clears Kel\'Thuzad Frozen, Ragnaros Stun (Hand of Ragnaros) and Nefarian Fear/Tail Lash Stun in one 0-cost cycle.',
    },
    {
        'race': 'troll', 'raceName': 'Troll', 'faction': 'Horde', 'cardId': 'racial-berserking',
        'tier': 'A', 'drawback': 'Gain 1 Vulnerable (+50% damage taken that turn)',
        'bestFor': 'Hunter, Rogue, Shaman, Mage, Warrior, Priest (explosive burst turns)',
        'bestClasses': ['hunter', 'rogue', 'shaman'],
        'bossEdge': 'When your hero drops below 50% HP, Berserking adds +2 Energy and +1 Draw for lethal burst turns; play on stunned or non-attack turns.',
    },
    {
        'race': 'dwarf', 'raceName': 'Dwarf', 'faction': 'Alliance', 'cardId': 'racial-stoneform',
        'tier': 'A', 'drawback': 'Gain 2 Weak (reduces your attack damage)',
        'bestFor': 'Warrior, Paladin, Priest, Hunter, Rogue (defensive spell/Block turns)',
        'bestClasses': ['warrior', 'paladin', 'priest'],
        'bossEdge': 'Cleanses Poison/Bleed/Disease (including C\'Thun Swallow Whole Disease) plus 8 free Block.',
    },
    {
        'race': 'orc', 'raceName': 'Orc', 'faction': 'Horde', 'cardId': 'racial-blood-fury',
        'tier': 'B', 'drawback': 'Gain 2 Disease (50% reduced healing)',
        'bestFor': 'Warrior, Hunter, Rogue, Shaman, Warlock (multi-hit Attack decks)',
        'bestClasses': ['warrior', 'hunter', 'rogue'],
        'bossEdge': '+2 permanent Strength scales Whirlwind, Volley and Blade Flurry rapidly if your deck relies on Block over healing.',
    },
    {
        'race': 'nightelf', 'raceName': 'Night Elf', 'faction': 'Alliance', 'cardId': 'racial-shadowmeld',
        'tier': 'B', 'drawback': 'Ends your turn immediately',
        'bestFor': 'Druid, Hunter, Rogue, Warrior, Priest (dodging single-target 50–60 dmg strikes)',
        'bestClasses': ['druid', 'hunter', 'rogue'],
        'bossEdge': 'Play as your final card of the turn to completely dodge Ragnaros Sulfuras Smash (60 dmg) or C\'Thun Swallow Whole (50 dmg).',
    },
    {
        'race': 'tauren', 'raceName': 'Tauren', 'faction': 'Horde', 'cardId': 'racial-war-stomp',
        'tier': 'B', 'drawback': 'Lose 4 HP and -1 Energy next turn',
        'bestFor': 'Druid, Warrior, Shaman, Hunter (emergency AoE stun vs summons)',
        'bestClasses': ['druid', 'warrior', 'shaman'],
        'bossEdge': 'Stuns an entire room of Sons of Flame, Tentacles or Guardians of Icecrown to buy one critical recovery turn.',
    },
]

# Best default race per class (strictly verified against RACE_CLASS_MATRIX)
BEST_RACE_BY_CLASS = {
    'warrior': ('human', 'Perception (Scry 3 + Draw 1 finds Shield Wall/Shield Slam on boss turns) or Dwarf Stoneform for 8 free Block and Bleed/Disease cleanse.'),
    'paladin': ('bloodelf', 'Arcane Torrent adds a 0-cost interrupt that Paladin lacks in its base deck, while Dwarf Stoneform pairs cleanly with Holy Shield Block turns.'),
    'hunter': ('troll', 'Berserking fuels massive Rapid Fire + Aimed Shot burst turns while your Guardian Pet absorbs hits; Night Elf Shadowmeld dodges single-target boss nukes.'),
    'rogue': ('undead', 'Will of the Forsaken clears Fear and Silence before Stealth combo turns while adding 4 free Block; Troll Berserking is the top speed-burst option.'),
    'priest': ('undead', 'Will of the Forsaken cleanses Nefarian Fear and C\'Thun Madness after they land; Draenei Gift of the Naaru adds effortless zero-downside Regen.'),
    'shaman': ('draenei', 'Gift of the Naaru patches Shaman\'s low 66 base HP with zero downside; Troll Berserking unlocks explosive Chain Lightning turns when low on HP.'),
    'mage': ('gnome', 'Escape Artist cycles for 0 Energy with 3 Block + Draw 1 and cleanses Frozen/Stun; Draenei Gift of the Naaru is the safest first-clear pick.'),
    'warlock': ('undead', 'Will of the Forsaken gives 4 free Block and cleanses Fear, Madness and Silence while Life Tap keeps your hand full; Blood Elf Arcane Torrent covers interrupts.'),
    'druid': ('nightelf', 'Shadowmeld played at end-of-turn dodges lethal single-target boss swings when Cat Form gets caught out; Tauren War Stomp buys AoE stun turns.'),
}

# Verified exact 51-point (31/20 or 30/21) talent presets across all 9 classes.
# Each entry maps class_id -> {label, race, trees: [[12 ints], [12 ints], [12 ints]]}
# Strictly validated at build time against data/spires-game-data.json (tier unlock & max rank & sum == 51).
PRESET_ALLOCATIONS = {
    'warrior': {
        'label': 'Protection 31 / Arms 20 (Shield Slam Bruiser)',
        'race': 'human',
        'trees': [
            [3, 5, 0, 2, 5, 0, 4, 1, 0, 0, 0, 0],  # Arms: 20 pts
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Fury: 0 pts
            [5, 5, 5, 2, 1, 1, 5, 1, 1, 2, 2, 1],  # Protection: 31 pts
        ],
    },
    'paladin': {
        'label': 'Protection 31 / Retribution 20 (Lawbringer Seal Tank)',
        'race': 'bloodelf',
        'trees': [
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Holy: 0 pts
            [5, 5, 5, 2, 1, 3, 2, 2, 2, 1, 2, 1],  # Protection: 31 pts
            [5, 5, 2, 3, 4, 0, 0, 1, 0, 0, 0, 0],  # Retribution: 20 pts
        ],
    },
    'hunter': {
        'label': 'Marksmanship 31 / Beast Mastery 20 (Guardian Pet Marksman)',
        'race': 'troll',
        'trees': [
            [5, 5, 3, 0, 5, 0, 0, 2, 0, 0, 0, 0],  # Beast Mastery: 20 pts
            [5, 5, 3, 1, 5, 0, 3, 1, 3, 3, 1, 1],  # Marksmanship: 31 pts
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Survival: 0 pts
        ],
    },
    'rogue': {
        'label': 'Combat 31 / Assassination 20 (Blade Flurry Finisher)',
        'race': 'undead',
        'trees': [
            [5, 0, 3, 2, 3, 2, 5, 0, 0, 0, 0, 0],  # Assassination: 20 pts
            [2, 5, 3, 5, 2, 1, 1, 4, 2, 3, 2, 1],  # Combat: 31 pts
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Subtlety: 0 pts
        ],
    },
    'priest': {
        'label': 'Shadow 31 / Discipline 20 (Shadowform Shield Weaver)',
        'race': 'undead',
        'trees': [
            [5, 0, 3, 3, 1, 3, 5, 0, 0, 0, 0, 0],  # Discipline: 20 pts
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Holy: 0 pts
            [5, 3, 2, 5, 5, 1, 4, 1, 2, 1, 1, 1],  # Shadow: 31 pts
        ],
    },
    'shaman': {
        'label': 'Elemental 30 / Restoration 21 (Chain Lightning Storm)',
        'race': 'draenei',
        'trees': [
            [5, 5, 2, 2, 1, 5, 2, 3, 1, 1, 2, 1],  # Elemental: 30 pts (full tree max)
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Enhancement: 0 pts
            [3, 3, 2, 3, 3, 1, 2, 3, 0, 1, 0, 0],  # Restoration: 21 pts (unlocks Mana Tide Totem)
        ],
    },
    'mage': {
        'label': 'Frost 31 / Fire 20 (Frost Shatter & Ignite Control)',
        'race': 'gnome',
        'trees': [
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Arcane: 0 pts
            [5, 5, 5, 0, 2, 3, 0, 0, 0, 0, 0, 0],  # Fire: 20 pts
            [2, 5, 3, 5, 3, 2, 2, 3, 1, 1, 3, 1],  # Frost: 31 pts
        ],
    },
    'warlock': {
        'label': 'Affliction 31 / Destruction 20 (Life Tap Soul Engine)',
        'race': 'undead',
        'trees': [
            [5, 5, 3, 2, 2, 3, 3, 0, 2, 3, 2, 1],  # Affliction: 31 pts
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Demonology: 0 pts
            [5, 5, 5, 0, 4, 1, 0, 0, 0, 0, 0, 0],  # Destruction: 20 pts
        ],
    },
    'druid': {
        'label': 'Feral Combat 31 / Restoration 20 (Bear/Cat Bleed & Regen)',
        'race': 'nightelf',
        'trees': [
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # Balance: 0 pts
            [5, 5, 5, 0, 5, 0, 3, 2, 2, 1, 2, 1],  # Feral Combat: 31 pts
            [5, 5, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0],  # Restoration: 20 pts
        ],
    },
}


def validate_presets(data):
    """Hard build-time assertion verifying every class preset is 51/51, obeys 5-pt/row unlocks and official race-class matrix."""
    by_id = {c['id']: c for c in data['classes']}
    for rc in RACE_CATALOG:
        allowed = set(RACE_CLASS_MATRIX.get(rc['race'], []))
        for bc in rc['bestClasses']:
            if bc not in allowed:
                raise RuntimeError(f'Invalid RACE_CATALOG pairing: {rc["race"]} cannot be {bc}')
    for cid, (rid, _note) in BEST_RACE_BY_CLASS.items():
        if cid not in RACE_CLASS_MATRIX.get(rid, []):
            raise RuntimeError(f'Invalid BEST_RACE_BY_CLASS pairing: {rid} cannot be {cid}')
    for cid, preset in PRESET_ALLOCATIONS.items():
        if cid not in by_id:
            raise RuntimeError(f'Unknown preset class id: {cid}')
        if cid not in RACE_CLASS_MATRIX.get(preset['race'], []):
            raise RuntimeError(f'Invalid preset race {preset["race"]} for class {cid}')
        cl = by_id[cid]
        total = 0
        for ti, tr in enumerate(cl['trees']):
            pts = preset['trees'][ti]
            if len(pts) != len(tr['talents']):
                raise RuntimeError(f'Preset {cid} tree {ti} length mismatch')
            for ni, (p, node) in enumerate(zip(pts, tr['talents'])):
                if p < 0 or p > node['max']:
                    raise RuntimeError(f'Preset {cid} {node["id"]} rank {p} exceeds max {node["max"]}')
                if p > 0:
                    prior = sum(pts[j] for j, n2 in enumerate(tr['talents']) if n2['tier'] < node['tier'])
                    req = (node['tier'] - 1) * 5
                    if prior < req:
                        raise RuntimeError(f'Preset {cid} {node["id"]} violates row unlock ({prior} < {req})')
                total += p
        if total != 51:
            raise RuntimeError(f'Preset {cid} sums to {total}, expected 51')


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


ROOT = Path(__file__).resolve().parents[1]


def icon_img(icon_id, cls='saz-icon', size=32, alt=''):
    ic_path = ROOT / 'assets/spires-of-azeroth/icons' / f'{icon_id}.webp'
    if not ic_path.is_file():
        raise FileNotFoundError(f'Missing Spires icon asset: {ic_path}')
    return (
        f'<img class="{cls}" src="/assets/spires-of-azeroth/icons/{escape(icon_id)}.webp" '
        f'width="{size}" height="{size}" alt="{escape(alt, quote=True)}" loading="lazy">'
    )


def fig_img(stem, w, h, alt, eager=False):
    loading = 'eager' if eager else 'lazy'
    return (
        f'<figure class="game-image">'
        f'<a href="{stem}-1280.webp" aria-label="Open full-size screenshot">'
        f'<img src="{stem}-800.webp" srcset="{stem}-800.webp 800w, {stem}-1280.webp 1280w" '
        f'sizes="(max-width: 800px) calc(100vw - 36px), 1000px" '
        f'width="{w}" height="{h}" loading="{loading}" alt="{escape(alt, quote=True)}">'
        f'</a></figure>'
    )


def next_action_bar(items, label='Next step'):
    """Benchmark hero next-action strip (4-6 links) to keep PV/UV climbing."""
    links = []
    for idx, (lbl, href) in enumerate(items):
        cls = ' class="is-primary"' if idx == 0 else ''
        links.append(f'<a{cls} href="{escape(href, quote=True)}">{escape(lbl)}</a>')
    return (
        f'<nav class="saz-next-bar" aria-label="Quick next steps">'
        f'<span class="saz-next-label">{escape(label)}</span>'
        f'{"".join(links)}</nav>'
    )


def faq_section(faqs, heading='Frequently asked questions'):
    items = ''.join(
        f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faqs
    )
    return f'<section id="faq"><h2>{escape(heading)}</h2><div class="saz-faq">{items}</div></section>'


def _page_head(tag, h1, answer_html, next_items=None, extra_before_h2=''):
    meta_line = f'Megabonk.org · Updated {UPDATED} · Browser build {BUILD}'
    bar = next_action_bar(next_items) if next_items else ''
    extra = f'<section class="saz-first-answer" aria-label="Quick answer">{extra_before_h2}</section>' if extra_before_h2 else ''
    return (
        f'<header class="article-head" id="guide">'
        f'<span class="tag">{escape(tag)}</span>'
        f'<h1>{escape(h1)}</h1>'
        f'<p class="meta">{escape(meta_line)}</p>'
        f'<div class="answer">{answer_html}</div>'
        f'{bar}'
        f'</header>{extra}'
    )


def _toc(links):
    if len(links) < 4:
        return ''
    anchors = ''.join(f'<a href="#{aid}">{escape(lbl)}</a>' for aid, lbl in links)
    return f'<aside class="toc"><strong>On this page</strong>{anchors}</aside>'


def _safe_json_script(script_id, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    raw = raw.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return f'<script id="{script_id}" type="application/json">{raw}</script>'


def _format_effect(effs):
    parts = []
    for e in effs or []:
        op = e.get('op', '')
        if op == 'damage':
            amt = e.get('amount', 0)
            times = e.get('times', 1)
            sch = e.get('school')
            hit = f'{amt}×{times}' if times and times > 1 else f'{amt}'
            parts.append(f'{hit} {sch} dmg' if sch else f'{hit} dmg')
        elif op == 'apply':
            tgt = ' (self)' if e.get('target') == 'self' else ''
            parts.append(f'apply {e.get("stacks", 1)} {str(e.get("status", "")).replace("_", " ").title()}{tgt}')
        elif op == 'summon':
            parts.append(f'summon {e.get("count", 1)} {str(e.get("unit", "")).replace("-", " ").title()}')
        elif op == 'add_card':
            dest_map = {'hand': 'to hand', 'draw': 'to draw pile', 'discard': 'to discard'}
            dest = dest_map.get(e.get('to'), f'to {e.get("to")}' if e.get('to') else '')
            tail = f' {dest}' if dest else ''
            parts.append(f'add {e.get("count", 1)} {str(e.get("card", "")).replace("-", " ").title()}{tail}')
        elif op == 'energy_next_turn':
            amt = int(e.get('amount', 0))
            sign = '+' if amt > 0 else ''
            parts.append(f'{sign}{amt} Energy next turn')
        elif op == 'block':
            parts.append(f'gain {e.get("amount", 0)} Block')
        elif op == 'heal':
            parts.append(f'heal {e.get("amount", 0)} HP')
        elif op == 'discard':
            cnt = int(e.get('count', 1))
            parts.append(f'discard {cnt} {"card" if cnt == 1 else "cards"}')
    return '; '.join(parts) if parts else 'Special boss action'


def build_talent_calculator(data):
    """Interactive 51-Point Talent Calculator & URL Build Sharer (zero storage)."""
    validate_presets(data)
    cards_by_id = {c['id']: c for c in data['cards']}

    planner_classes = []
    for cl in data['classes']:
        nv = cl.get('novice') or {}
        allowed_races = [rc['race'] for rc in RACE_CATALOG if cl['id'] in RACE_CLASS_MATRIX.get(rc['race'], [])]
        planner_classes.append({
            'id': cl['id'],
            'name': cl['name'],
            'icon': cl['icon'],
            'startingHp': cl['startingHp'],
            'noviceHp': nv.get('hp', 0),
            'cardCount': cl['cardCount'],
            't1Set': (cl.get('set') or {}).get('name', 'Tier 1 Set'),
            'allowedRaces': allowed_races,
            'trees': [
                {
                    'name': tr['name'],
                    'talents': [
                        {
                            'id': t['id'],
                            'name': t['name'],
                            'icon': t['icon'],
                            'tier': t['tier'],
                            'max': t['max'],
                            'desc_r1': t.get('desc_r1', ''),
                            'desc_max': t.get('desc_max', ''),
                        }
                        for t in tr['talents']
                    ],
                }
                for tr in cl['trees']
            ],
        })

    planner_racials = []
    for rc in RACE_CATALOG:
        c = cards_by_id.get(rc['cardId']) or {}
        planner_racials.append({
            'race': rc['race'],
            'raceName': rc['raceName'],
            'faction': rc['faction'],
            'cardName': c.get('name', rc['cardId']),
            'icon': c.get('icon', 'inv_misc_questionmark'),
            'text': c.get('text', ''),
        })

    payload = {
        'build': BUILD,
        'cap': 51,
        'mid_pressure': 0.035,
        'classes': planner_classes,
        'racials': planner_racials,
        'bosses': [{'id': b['id'], 'name': b['name'], 'hp': b['hp']} for b in data['bosses']],
        'presets': PRESET_ALLOCATIONS,
    }

    preset_rows = []
    for cl in data['classes']:
        pr = PRESET_ALLOCATIONS[cl['id']]
        split_str = ' / '.join(f'{cl["trees"][i]["name"]} {sum(pr["trees"][i])}' for i in range(3) if sum(pr['trees'][i]) > 0)
        race_obj = next(r for r in RACE_CATALOG if r['race'] == pr['race'])
        preset_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(cl["icon"])}<a href="{P}talent-calculator/?preset={cl["id"]}">{escape(cl["name"])}</a></span></td>'
            f'<td>{escape(split_str)}</td>'
            f'<td>{escape(race_obj["raceName"])}</td>'
            f'<td><a href="{P}talent-calculator/?preset={cl["id"]}">Load 51/51 Preset</a> · <a href="{P}builds/{cl["id"]}/">Deck Guide</a></td></tr>'
        )

    faqs = [
        ('How are talent points earned and capped in Spires of Azeroth?',
         'You earn 1 talent point per 5 floors cleared, +1 per act cleared and +5 for defeating an Act 6 Raid Boss, up to 51 total points per class. Points carry over permanently to future runs for that class.'),
        ('Does this talent calculator save my build using cookies or browser storage?',
         'No. Every class, race, tree allocation and Hardened Foes setting is encoded directly into the page URL. Click Copy Share Link to bookmark or share your exact 51-point build with friends.'),
        ('Why does spending talent points mid-run make enemies stronger?',
         'Each point learned during an active run triggers Hardened Foes (+3.5% enemy HP per mid-run point for the rest of that run) and cannot be unlearned mid-run. Spending points between runs carries zero enemy HP penalty.'),
        ('How do talent row unlocks work across the 3 class trees?',
         'Every 5 points invested in a single tree unlocks the next row down (Row 2 needs 5 points, Row 3 needs 10, Row 4 needs 15, Row 5 needs 20 and Row 6 capstones require 25 points in that tree).'),
    ]

    head = _page_head(
        f'INTERACTIVE TOOL · 51-PT PLANNER · BUILD {BUILD}',
        'Spires of Azeroth Talent Calculator & Build Planner',
        '<p>Plan and share exact <strong>51-point talent builds</strong> across all 9 Classic classes and 324 talents from build 20261126a. Pick a class preset, pair your 0-cost racial card, check <strong>Hardened Foes (+3.5%/pt)</strong> mid-run scaling, and copy a zero-storage shareable URL.</p>',
        next_items=[
            ('All 9 Class Builds', f'{P}builds/'),
            ('324 Talents & Unlocks Table', f'{P}talents-unlocks/'),
            ('10 Races & Racials', f'{P}races/'),
            ('429 Cards Database', f'{P}cards/'),
            ('Raid Boss Counters', f'{P}bosses-zones/'),
        ],
    )

    body = f'''{head}<div class="saz-wide">
<section id="planner-app" aria-label="Interactive 51-point talent calculator">
<div id="pl-class-tabs" class="saz-pl-tabs" role="group" aria-label="Choose class"></div>
<div class="saz-pl-bar loadout">
  <div><div class="saz-pl-stat-big" id="pl-spent">51 / 51</div><div class="saz-pl-stat-sub" id="pl-left">0 remaining</div></div>
  <div><div class="saz-pl-stat-big" id="pl-split">Arms 20 / Fury 0 / Protection 31</div><div class="saz-pl-stat-sub" id="pl-class-meta">Warrior · 80 Base HP (+20 Novice) · T1: Battlegear of Might</div></div>
  <div style="display:flex;flex-direction:column;gap:4px;justify-content:center">
    <a id="pl-build-link" href="{P}builds/warrior/" style="color:var(--saz-gold-hi);font-weight:700">Warrior Full Build Guide →</a>
    <a id="pl-cards-link" href="{P}cards/?class=warrior" style="color:#d6c396;font-weight:700">All 42 Warrior Cards →</a>
  </div>
</div>
<div class="saz-pl-actions">
  <button type="button" class="is-primary" id="pl-share">Copy Share Link</button>
  <button type="button" id="pl-copy-text">Copy Build Summary</button>
  <button type="button" id="pl-load-preset">Load Recommended 51/51 Preset</button>
  <button type="button" id="pl-reset">Reset 0/51</button>
</div>
<p class="saz-pl-status" id="pl-status" role="status" aria-live="polite"></p>
<div class="saz-pl-extras">
  <div class="saz-pl-box">
    <label for="pl-race">Race &amp; 0-Cost Racial Card</label>
    <select id="pl-race"></select>
    <div class="saz-pl-race-preview" id="pl-race-preview"></div>
  </div>
  <div class="saz-pl-box">
    <label for="pl-midrun">Mid-Run Points Spent (Hardened Foes +3.5% Enemy HP / pt)</label>
    <div style="display:grid;grid-template-columns:1fr;gap:6px;margin-bottom:4px">
      <select id="pl-boss" aria-label="Target Act 6 Raid Boss for Hardened Foes HP preview"></select>
    </div>
    <input id="pl-midrun" type="range" min="0" max="20" step="1" value="0">
    <p id="pl-midrun-out" style="margin:6px 0 0;font-size:13px;line-height:1.45;color:var(--saz-wood)">0 mid-run pts = +0% enemy HP (allocate between runs for zero Hardened Foes penalty; Ragnaros stays 820–900 HP).</p>
  </div>
</div>
<div id="pl-trees" class="saz-pl-trees"></div>
<noscript><p class="answer">JavaScript is disabled. Use the 9 verified 51-point preset splits in the table below or browse all 324 talents on our <a href="{P}talents-unlocks/">Talents &amp; Unlocks Reference</a>.</p></noscript>
<div class="saz-pl-box" style="margin-bottom:22px">
  <h2 style="margin:0 0 8px;font-size:1.15rem">Active Talent Breakdown</h2>
  <ul id="pl-active-list" class="saz-pl-active-list"></ul>
</div>
{_safe_json_script('saz-planner-data', payload)}
</section>

<article class="prose">
<section id="presets"><h2>All 9 Verified 51-Point Class Presets (Quick Load)</h2>
<p>Every preset below respects the 5-point-per-row unlock rule and allocates all 51 points toward Act 6 Raid Boss survival and damage scaling:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="All 9 class 51-point talent presets"><table><thead><tr><th>Class</th><th>Recommended Split</th><th>Paired Race</th><th>Quick Links</th></tr></thead><tbody>{''.join(preset_rows)}</tbody></table></div>
{fig_img('/assets/spires-of-azeroth/images/saz-talents', 1280, 688, 'Spires of Azeroth in-game Talents panel showing the 3 classic specialization trees, 51-point cap and Level 2 to 4 card unlocks')}
</section>
{faq_section(faqs)}
</article></div>'''

    return (
        'Spires of Azeroth Talent Calculator (51-Pt) | Megabonk',
        f'Interactive Spires of Azeroth 51-point talent calculator ({BUILD}): 9 classes, 324 real icons, Hardened Foes math, 10 racials and URL sharing.',
        body, 'build', False, True
    )


BOSS_GUIDES_META = {
    'ragnaros': {
        'slug': 'ragnaros',
        'title': 'How to Beat Ragnaros in Spires of Azeroth (Boss Guide)',
        'seo_title': 'Spires of Azeroth Ragnaros Boss Guide | Megabonk',
        'desc': 'Beat Ragnaros in Spires of Azeroth (20261126a): 820–900 HP phases, 50% Sons of Flame, 25% Sulfuras Smash, interrupts and best class counters.',
        'zone_hint': 'Molten Core / Act 6 Final Raid Boss',
        'summary': 'Interrupt <strong>Elemental Fire</strong> (20 fire dmg + 6 Burn + Ember) and <strong>Magma Blast</strong> (26 fire dmg), bring AoE to wipe four 60–70 HP <strong>Sons of Flame</strong> at 50% HP, and hold a major defensive save for <strong>Sulfuras Smash (60 dmg + 8 Burn)</strong> below 25% HP.',
        'best_classes': [('warrior', 'Shield Wall + Whirlwind + Pummel'), ('mage', 'Frost Shatter + Blizzard + Ice Block (Fire Resist punishes pure Fire)'), ('paladin', 'Divine Shield + Consecration + Holy Shield'), ('shaman', 'Earth Shock interrupt + Chain Lightning + Grounding Totem')],
        'best_races': [('nightelf', 'Shadowmeld at end-of-turn completely dodges 60-dmg Sulfuras Smash.'), ('gnome', 'Escape Artist clears Hand of Ragnaros Stun and cycles for 0 Energy.'), ('bloodelf', 'Arcane Torrent interrupts Elemental Fire or Magma Blast for 0 Energy.')],
        'key_interrupts': ['Elemental Fire (20 fire dmg + 6 Burn + Ember of Ragnaros)', 'Magma Blast (26 fire dmg + 3 Burn)'],
        'summon_ids': ['son-of-flame'],
        'curse_ids': ['wrath-ember'],
        'tips': [
            'Ragnaros carries <strong>resist:fire</strong>—Mage and Warlock decks should lean into Frost or Shadow damage instead of Fireball/Immolate.',
            '<strong>Wrath of Ragnaros</strong> hits for 34 damage and discards your entire hand (10 random cards), so never rely on Retain setups without Block already active.',
            'At <strong>50% HP (Sons of Ragnaros)</strong>, entering Phase 2 immediately summons four Sons of Flame (60–70 HP each, fire-resistant), and Ragnaros’s Phase 2 rotation then cycles <strong>Submerge</strong> (40 Block) with Wrath of Ragnaros. Save one AoE card (Whirlwind, Blizzard, Volley, Blade Flurry, Chain Lightning) before crossing 50%.',
            'At <strong>25% HP (Lava Burst)</strong>, Ragnaros gains Enrage and cycles Lava Burst (16×4 = 64 multi-hit) into Sulfuras Smash (60 dmg + 8 Burn). Hold Shield Wall, Ice Block, Divine Shield, Barkskin or Shadowmeld to survive the finish.',
        ],
        'faqs': [
            ('What are Ragnaros\'s HP and phase thresholds in Spires of Azeroth?',
             'Ragnaros spawns at Level 63 with 820–900 HP. Phase 2 (Sons of Ragnaros) triggers below 50% HP and summons four Sons of Flame; Phase 3 (Lava Burst) triggers below 25% HP with self-Enrage, 16×4 Lava Burst and 60-damage Sulfuras Smash.'),
            ('Which Ragnaros moves can be interrupted?',
             'Only Elemental Fire (20 fire damage + 6 Burn + Ember of Ragnaros) and Magma Blast (26 fire damage + 3 Burn) are interruptible casts. Wrath of Ragnaros, Hand of Ragnaros, Lava Burst and Sulfuras Smash cannot be interrupted.'),
            ('Why does Fire damage feel weak against Ragnaros?',
             'Ragnaros and his Sons of Flame both have the resist:fire trait in build 20261126a. Frost Mage, Protection/Arms Warrior, Shadow Priest and Marksmanship Hunter bypass his fire resistance cleanly.'),
        ],
    },
    'nefarian': {
        'slug': 'nefarian',
        'title': 'How to Beat Nefarian in Spires of Azeroth (Boss Guide)',
        'seo_title': 'Spires of Azeroth Nefarian Boss Guide | Megabonk',
        'desc': 'Beat Nefarian in Spires of Azeroth (20261126a): 780–860 HP phases, 66% Skeletal Champions, 33% Class Call Screech and Shadow Flame interrupts.',
        'zone_hint': 'Blackwing Lair / Act 6 Final Raid Boss',
        'summary': 'Interrupt <strong>Shadow Flame</strong> (30 shadow dmg + random discard), answer <strong>Bellowing Roar</strong> Fear with Undead Will of the Forsaken or Fear Ward, clear three reviving <strong>Skeletal Champions</strong> at 66% HP, and burst through <strong>33% Enrage + Class Call: Screech</strong> before curses choke your draws.',
        'best_classes': [('priest', 'Silence + Fear Ward + Shadowform sustain'), ('rogue', 'Kick/Kidney Shot interrupts + Blade Flurry for Skeletal Champions'), ('warrior', 'Shield Wall + Whirlwind + Pummel'), ('shaman', 'Earth Shock interrupt + Chain Lightning + Tremor/Cleansing utility')],
        'best_races': [('undead', 'Will of the Forsaken wipes Bellowing Roar Fear AND Class Call: Screech Silence for 0 Energy.'), ('gnome', 'Escape Artist removes both Bellowing Roar Fear and Tail Lash Stun while drawing 1.'), ('bloodelf', 'Arcane Torrent guarantees an extra 0-cost Shadow Flame interrupt.')],
        'key_interrupts': ['Shadow Flame (30 shadow dmg + discard 1 random card)'],
        'summon_ids': ['bronze-drakonid', 'skeletal-champion'],
        'curse_ids': ['nefarian-class-call'],
        'tips': [
            '<strong>Shadow Flame</strong> is Nefarian\'s only interruptible cast and appears in all three phases. Cancelling 30 shadow damage plus a random discard swings the entire fight.',
            'At <strong>66% HP (Raise Skeletal Champions)</strong>, entering Phase 2 immediately summons three Skeletal Champions (55–65 HP with the <em>revive</em> trait), and Nefarian’s Phase 2 rotation then mixes in <strong>Class Call</strong> (adding 2 unplayable Ethereal cards to your discard) alongside Shadow Flame.',
            'At <strong>33% HP (Class Call: Screech)</strong>, Nefarian gains Enrage, adds 2 Class Calls directly to your <strong>draw pile</strong>, Silences you for 1 turn, and mixes in Dragon Rend (18×3 = 54 dmg).',
            'Carry at least one draw engine (Arcane Brilliance, Life Tap, Battle Shout, Perception) so Ethereal Class Call clogs do not leave you with 2-card hands in Phase 3.',
        ],
        'faqs': [
            ('What are Nefarian\'s phase thresholds in Spires of Azeroth?',
             'Nefarian has 780–860 HP. Entering Phase 2 below 66% HP immediately summons three reviving Skeletal Champions and unlocks Class Call in his rotation; entering Phase 3 below 33% HP grants self-Enrage and adds Class Call: Screech (Silence + 2 clogs to draw pile) and 18×3 Dragon Rend.'),
            ('How do you counter Nefarian\'s Bellowing Roar Fear and Silence?',
             'Undead Will of the Forsaken cleanses both Fear and Silence for 0 Energy plus 4 Block. Priest Fear Ward and Gnome Escape Artist (for Fear/Stun) are the strongest alternatives.'),
            ('Which Nefarian attack should you always interrupt?',
             'Shadow Flame (30 shadow damage plus 1 random discard) is Nefarian\'s sole interruptible cast and repeats across all three phases—hold Kick, Earth Shock, Silence, Pummel or Arcane Torrent for it.'),
        ],
    },
    'cthun': {
        'slug': 'cthun',
        'title': 'How to Beat C’Thun in Spires of Azeroth (Boss Guide)',
        'seo_title': 'Spires of Azeroth C\'Thun Boss Guide | Megabonk',
        'desc': 'Beat C\'Thun in Spires of Azeroth (20261126a): 850–900 HP phases, 5 tentacle summons, Digestive Acid Madness cleanse and Eye Beam/Mind Rend interrupts.',
        'zone_hint': 'Temple of Ahn\'Qiraj / Act 6 Final Raid Boss',
        'summary': 'Interrupt <strong>Eye Beam</strong> (12×3 arcane), <strong>Dark Glare</strong> (26 shadow + 1 Marked) and Phase 2 <strong>Mind Rend</strong> (34 shadow + -1 Energy next turn), cleave down <strong>5 tentacle summon types</strong>, and play <strong>Digestive Acid</strong> (5 nature dmg, Exhaust) in Phase 3 to purge Madness stacks.',
        'best_classes': [('mage', 'Blizzard + Cone of Cold freeze/clear tentacles while Ice Block survives Swallow Whole'), ('hunter', 'Volley + Multi-Shot clear tentacles cleanly; Guardian Pet soaks 50-dmg Swallow Whole'), ('warlock', 'Rain of Fire + Hellfire AoE with Siphon Life healing back Digestive Acid damage'), ('warrior', 'Whirlwind + Sweeping Strikes + high Block mitigates multi-tentacle turns')],
        'best_races': [('undead', 'Will of the Forsaken cleanses Madness stacks directly without taking Digestive Acid damage.'), ('dwarf', 'Stoneform cleanses the 4 Disease from Swallow Whole plus 8 free Block.'), ('nightelf', 'Shadowmeld at end-of-turn dodges 50-dmg Swallow Whole completely.')],
        'key_interrupts': ['Mind Rend (34 shadow dmg + -1 Energy next turn, Phase 2)', 'Eye Beam (12×3 = 36 arcane dmg)', 'Dark Glare (26 shadow dmg + 1 Marked)'],
        'summon_ids': ['eye-tentacle', 'claw-tentacle', 'giant-claw-tentacle', 'giant-eye-tentacle', 'flesh-tentacle'],
        'curse_ids': ['whisper-of-cthun', 'digestive-acid'],
        'tips': [
            'C\'Thun has the largest boss HP pool in build 20261126a (<strong>850–900 HP</strong>) and floods the board across all three phases with Eye/Claw Tentacles (45–65 HP), Giant Tentacles (100–125 HP entering Phase 2 below 66% HP) and two Flesh Tentacles (60–70 HP entering Phase 3 below 33% HP).',
            'All three of C\'Thun\'s cast abilities are interruptible: <strong>Eye Beam (12×3 arcane)</strong>, <strong>Dark Glare (26 shadow + 1 Marked)</strong> and Phase 2 <strong>Mind Rend (34 shadow + -1 Energy next turn)</strong>. Prioritizing Mind Rend and Eye Beam stops huge tempo losses.',
            'In Phase 3 (below 33% HP), C\'Thun rotates <strong>Digestive Acid</strong> (22 dmg + 4 Madness + adds 1 Digestive Acid card to your hand) and <strong>Swallow Whole</strong> (50 dmg + 4 Disease). Spend 5 HP to play Digestive Acid whenever Madness stacks threaten your hand.',
            'Prioritize Giant Eye Tentacles (100–115 HP, caster) and Giant Claw Tentacles (110–125 HP) as soon as Phase 2 starts—leaving them alive alongside C\'Thun deals fatal combined damage.',
        ],
        'faqs': [
            ('How does Digestive Acid work against C\'Thun?',
             'In Phase 3 (below 33% HP), C\'Thun\'s Digestive Acid move deals 22 damage, applies 4 Madness and adds 1 Digestive Acid Exhaust card to your hand. Playing that card deals 5 nature damage to you and removes 1 stack of Madness; Undead Will of the Forsaken can also cleanse Madness without self-damage.'),
            ('What are C\'Thun\'s phase thresholds and tentacle HP values?',
             'Entering Phase 2 below 66% HP immediately summons a Giant Claw Tentacle (110–125 HP) while unlocking Giant Eye Tentacles (100–115 HP). Entering Phase 3 below 33% HP immediately spawns two Flesh Tentacles (60–70 HP) and unlocks Digestive Acid and 50-damage Swallow Whole.'),
            ('Which C\'Thun moves can be interrupted?',
             'Three C\'Thun casts are interruptible: Eye Beam (12×3 arcane damage), Dark Glare (26 shadow damage + 1 Marked) and Phase 2 Mind Rend (34 shadow damage + -1 Energy next turn). Swallow Whole, Digestive Acid and tentacle summons cannot be interrupted.'),
        ],
    },
    'kelthuzad': {
        'slug': 'kelthuzad',
        'title': 'How to Beat Kel’Thuzad in Spires of Azeroth (Boss Guide)',
        'seo_title': 'Spires of Azeroth Kel\'Thuzad Boss Guide | Megabonk',
        'desc': 'Beat Kel\'Thuzad in Spires of Azeroth (20261126a): 760–840 HP phases, 45% Guardians, 20% Enrage, Detonate Mana interrupt and Frost Blast tips.',
        'zone_hint': 'Naxxramas / Act 6 Final Raid Boss',
        'summary': 'Interrupt <strong>Detonate Mana</strong> (-2 Energy next turn), <strong>Shadow Fissure</strong> (36 shadow dmg) and <strong>Frost Blast</strong> (20 frost + Frozen), clear 3 <strong>Guardians of Icecrown</strong> at 45% HP, and burst through <strong>20% Mind Control + Shadow Fissure Barrage (18×3)</strong>.',
        'best_classes': [('rogue', 'Multiple interrupts (Kick/Kidney Shot/Gouge) shut down 5 interruptible Kel\'Thuzad casts'), ('shaman', 'Earth Shock + Grounding Totem neutralize Frost Bolt, Shadow Fissure and Detonate Mana'), ('priest', 'Silence + Power Word: Shield + Holy Nova handle both caster nukes and undead waves'), ('paladin', 'Cleanse + Exorcism/Holy Wrath vs Undead + Divine Shield for Frost Blast Nova')],
        'best_races': [('gnome', 'Escape Artist removes Frozen from Frost Blast / Frost Blast Nova without losing 4 HP to Frost Blast Shard.'), ('bloodelf', 'Arcane Torrent provides a clutch 0-cost interrupt for Detonate Mana or 54-dmg Shadow Fissure Barrage.'), ('draenei', 'Gift of the Naaru offsets chip damage from Frost Blast Shards and multi-summon turns.')],
        'key_interrupts': ['Shadow Fissure Barrage (18×3 = 54 shadow dmg, Phase 3)', 'Shadow Fissure (36 shadow dmg)', 'Detonate Mana (10 arcane + -2 Energy next turn)', 'Frost Blast (20 frost + Frozen + Frost Blast Shard)', 'Frost Bolt (26 frost + 3 Weak)'],
        'summon_ids': ['soldier-of-the-frozen-wastes', 'unstoppable-abomination', 'soul-weaver', 'guardian-of-icecrown'],
        'curse_ids': ['chains-of-kelthuzad', 'frost-blast-shard'],
        'tips': [
            'Kel\'Thuzad has the lowest base HP of the four Raid Bosses (<strong>760–840 HP</strong>) but the highest cast density—<strong>five of his 12 moves are interruptible casts</strong>. Bringing two interrupts trivializes half his kit.',
            'Always prioritize interrupting <strong>Detonate Mana</strong> (-2 Energy next turn) and Phase 3 <strong>Shadow Fissure Barrage (18×3 = 54 dmg)</strong> over regular Frost Bolt.',
            'At <strong>45% HP (Guardians of Icecrown)</strong>, three Guardians (90–105 HP each) spawn immediately alongside Frost Blast Nova (14×3 + Frozen). Hold AoE or defensive cooldowns before pushing past 45%.',
            'When Frozen by Frost Blast, play <strong>Frost Blast Shard</strong> (4 frost dmg, Exhaust) early in your turn—or cleanse Frozen cleanly with Gnome Escape Artist—so you do not skip key plays.',
        ],
        'faqs': [
            ('How many Kel\'Thuzad abilities can be interrupted?',
             'Five of Kel\'Thuzad\'s 12 moves are interruptible casts: Frost Bolt (26 frost + 3 Weak), Frost Blast (20 frost + Frozen), Shadow Fissure (36 shadow), Detonate Mana (10 arcane + -2 Energy next turn) and Phase 3 Shadow Fissure Barrage (18×3 shadow).'),
            ('What happens at 45% and 20% HP against Kel\'Thuzad?',
             'Below 45% HP, Kel\'Thuzad enters Guardians of Icecrown and immediately summons three 90–105 HP Guardians while unlocking Frost Blast Nova (14×3 + Frozen). Below 20% HP, he gains Enrage and cycles Mind Control (5 Curse) with Shadow Fissure Barrage (18×3).'),
            ('How should you handle Frost Blast Shard and Chains of Kel\'Thuzad?',
             'Chains of Kel\'Thuzad is Unplayable + Ethereal so it burns away at end-of-turn (bring extra card draw to offset it). Frost Blast Shard is an Exhaust card that costs 4 frost damage to remove Frozen—play it when Frozen blocks a lethal or defensive turn.'),
        ],
    },
}


def build_boss_page(data, bid):
    """Single-entity Act 6 Raid Boss Guide matching calamityroblox.org boss entity pages."""
    b = next(x for x in data['bosses'] if x['id'] == bid)
    meta = BOSS_GUIDES_META[bid]
    summons_by_id = {s['id']: s for s in data.get('boss_summons', [])}
    cards_by_id = {c['id']: c for c in data.get('boss_cards', [])}
    classes_by_id = {c['id']: c for c in data['classes']}
    moves_by_id = {m['id']: m for m in b['moves']}
    racials_by_id = {c['id']: c for c in data['cards'] if c['class'] == 'racial'}

    # Hero quick-kill loadout card (benchmark parity with calamityroblox.org)
    int_chips = ''.join(
        f'<div class="loadout-chip">{icon_img(b["icon"], "saz-icon", 32, "")}<div><strong>Interrupt Priority</strong><span>{escape(lbl)}</span></div></div>'
        for lbl in meta['key_interrupts'][:4]
    )
    phase_pills = ''.join(
        f'<span class="loadout-pill">{escape(ph["name"])} (≤{ph["hpBelowPct"]}%)</span>'
        for ph in b.get('phases', [])
    )
    boss_card = (
        f'<div class="loadout">'
        f'<div class="loadout-head">{icon_img(b["icon"], "saz-icon saz-icon--lg", 44, "")}'
        f'<div><h2 class="loadout-title">{escape(b["name"])} · Level {b["level"][0]} Raid Boss ({b["hp"][0]}–{b["hp"][1]} HP)</h2>'
        f'<div class="loadout-meta">'
        f'<span class="loadout-pill">{escape(meta["zone_hint"])}</span>'
        f'<span class="loadout-pill">Traits: {escape(", ".join(b["traits"]))}</span>'
        f'{phase_pills}'
        f'</div></div></div>'
        f'<p class="loadout-why">{meta["summary"]}</p>'
        f'<div class="loadout-cards">{int_chips}</div>'
        f'<div class="loadout-cta-row">'
        f'<a class="loadout-cta" href="{P}talent-calculator/?preset={meta["best_classes"][0][0]}&amp;boss={bid}">Plan a 51-Pt Counter Build →</a>'
        f'<span class="loadout-cta-note">Pre-selects {escape(b["name"])} ({b["hp"][0]}–{b["hp"][1]} base HP) to test Hardened Foes (+3.5%/pt) scaling.</span>'
        f'</div></div>'
    )

    other_bosses = [(x['name'] + ' Guide', f'{P}bosses/{x["id"]}/') for x in data['bosses'] if x['id'] != bid]
    head = _page_head(
        f'RAID BOSS GUIDE · ACT 6 · BUILD {BUILD}',
        meta['title'],
        f'<p>{meta["summary"]}</p>',
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('All 40 Zones & Bosses', f'{P}bosses-zones/'),
            ('Best Class Builds', f'{P}builds/'),
            ('10 Races & Counters', f'{P}races/'),
            other_bosses[0],
        ],
        extra_before_h2=boss_card,
    )

    # 3-Phase timeline cards
    phase_cards = []
    for idx, ph in enumerate(b.get('phases', []), 1):
        pat_names = ', '.join(moves_by_id[mid]['name'] for mid in ph.get('pattern', []) if mid in moves_by_id)
        on_enter = _format_effect(ph.get('onEnter')) if ph.get('onEnter') else 'No immediate phase-transition trigger.'
        phase_cards.append(
            f'<div class="saz-phase-card">'
            f'<h3>Phase {idx}: {escape(ph["name"])} (≤{ph["hpBelowPct"]}% HP)</h3>'
            f'<p><strong>On enter:</strong> {escape(on_enter)}</p>'
            f'<p><strong>Move rotation:</strong> {escape(pat_names)}</p>'
            f'</div>'
        )

    # All moves table
    move_rows = []
    for m in b['moves']:
        flag = '<strong>Interruptible</strong>' if m.get('interruptible') else 'Uninterruptible'
        cd = f'CD {m["cooldown"]}' if m.get('cooldown') else 'No CD'
        move_rows.append(
            f'<tr><td><strong>{escape(m["name"])}</strong></td>'
            f'<td>{escape(str(m.get("intent", "")).replace("_", " ").title())}</td>'
            f'<td>{flag} · {escape(cd)}</td>'
            f'<td>{escape(_format_effect(m.get("effects")))}</td></tr>'
        )

    # Summons table
    sum_rows = []
    for sid in meta['summon_ids']:
        sm = summons_by_id.get(sid)
        if not sm:
            continue
        tr_txt = ', '.join(sm.get('traits') or []) or 'Standard add'
        sum_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(sm["icon"])}{escape(sm["name"])}</span></td>'
            f'<td>{sm["hp"][0]}–{sm["hp"][1]} HP</td>'
            f'<td>{escape(tr_txt)}</td></tr>'
        )

    # Boss curse / status cards
    curse_rows = []
    for cid in meta['curse_ids']:
        cc = cards_by_id.get(cid)
        if not cc:
            continue
        curse_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(cc["icon"])}{escape(cc["name"])}</span></td>'
            f'<td>{escape(cc["type"].title())}</td>'
            f'<td>{escape(cc["text"])}</td></tr>'
        )

    # Best class counters
    class_cards = []
    for cl_id, note in meta['best_classes']:
        cl = classes_by_id[cl_id]
        class_cards.append(
            f'<div class="saz-info-card">'
            f'<div class="saz-info-card-head">{icon_img(cl["icon"], "saz-icon saz-icon--lg", 44, "")}'
            f'<div><h3>{escape(cl["name"])}</h3><span class="meta">{cl["startingHp"]} Base HP · T1: {escape((cl.get("set") or {}).get("name",""))}</span></div></div>'
            f'<p>{escape(note)}</p>'
            f'<a class="saz-card-cta" href="{P}builds/{cl_id}/">{escape(cl["name"])} build &amp; 51-pt talents →</a></div>'
        )

    # Best race counters
    race_rows = []
    for r_id, r_note in meta['best_races']:
        rc = next(x for x in RACE_CATALOG if x['race'] == r_id)
        rcard = racials_by_id.get(rc['cardId']) or {}
        race_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(rcard.get("icon","inv_misc_questionmark"))}{escape(rc["raceName"])} ({escape(rcard.get("name",""))})</span></td>'
            f'<td>{escape(r_note)}</td></tr>'
        )

    tip_lis = ''.join(f'<li>{t}</li>' for t in meta['tips'])
    other_links = ''.join(f'<a href="{href}">{escape(lbl)}</a>' for lbl, href in other_bosses)

    toc = _toc([
        ('phases', '3-Phase Breakdown'),
        ('moves', f'All {len(b["moves"])} Moves'),
        ('summons-curses', 'Summons & Curse Cards'),
        ('counters', 'Best Classes & Races'),
        ('strategy', 'Winning Strategy'),
        ('faq', 'FAQ'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="phases"><h2>{escape(b["name"])} 3-Phase Fight Breakdown</h2>
<p>Every Act 6 Raid Boss shifts patterns at exact HP thresholds. Plan your AoE clear and defensive cooldowns before pushing {escape(b["name"])} past each transition below:</p>
<div class="saz-phase-grid">{"".join(phase_cards)}</div>
</section>

<section id="moves"><h2>All {len(b["moves"])} {escape(b["name"])} Moves &amp; Interrupt Windows</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(b["name"])} full moves table"><table><thead><tr><th>Ability</th><th>Intent</th><th>Interrupt / CD</th><th>Exact Effect (Build {BUILD})</th></tr></thead><tbody>{''.join(move_rows)}</tbody></table></div>
{fig_img('/assets/spires-of-azeroth/game', 1280, 764, f'Spires of Azeroth combat encounter showing enemy intent telegraph icons, red Energy orb and defensive card planning against {b["name"]}')}
</section>

<section id="summons-curses"><h2>Summoned Adds &amp; Boss Curse Cards</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(b["name"])} summoned units"><table><thead><tr><th>Summoned Unit</th><th>HP Pool</th><th>Traits</th></tr></thead><tbody>{''.join(sum_rows)}</tbody></table></div>
<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(b["name"])} curse cards"><table><thead><tr><th>Boss Card Added to Deck</th><th>Type</th><th>Effect</th></tr></thead><tbody>{''.join(curse_rows)}</tbody></table></div>
</section>

<section id="counters"><h2>Best Classes &amp; Races vs {escape(b["name"])}</h2>
<div class="saz-card-grid">{"".join(class_cards)}</div>
<div class="table-wrap" tabindex="0" role="region" aria-label="Best racial cards against {escape(b["name"])}"><table><thead><tr><th>Race &amp; 0-Cost Racial</th><th>Why It Wins This Encounter</th></tr></thead><tbody>{''.join(race_rows)}</tbody></table></div>
</section>

<section id="strategy"><h2>Four Rules to Consistently Clear {escape(b["name"])}</h2>
<ul>{tip_lis}</ul>
<h3>Other Act 6 Raid Boss Guides</h3>
<div class="related-links">{other_links}<a href="{P}bosses-zones/">All 40 Classic Zones &amp; Bosses</a></div>
</section>
{faq_section(meta['faqs'])}
</article></div>'''

    return (meta['seo_title'], meta['desc'], body, 'location', False, False)


def build_races_page(data):
    """F3/F4 All 10 Races & Racial Cards Tier List + 9-Class Pairings."""
    cards_by_id = {c['id']: c for c in data['cards']}
    classes_by_id = {c['id']: c for c in data['classes']}

    tiers = {'S': [], 'A': [], 'B': []}
    for rc in RACE_CATALOG:
        c = cards_by_id.get(rc['cardId']) or {}
        tiers[rc['tier']].append((rc, c))

    labels = {'S': 'Best Overall', 'A': 'Strong Utility', 'B': 'Situational / High Risk'}
    tier_rows = []
    for tk in ('S', 'A', 'B'):
        chips = ''.join(
            f'<a class="tier-chip" href="#race-{rc["race"]}">'
            f'{icon_img(c.get("icon", "inv_misc_questionmark"), "saz-icon", 32, "")}'
            f'<div>{escape(rc["raceName"])}<span>{escape(c.get("name", ""))} · {escape(rc["faction"])}</span></div></a>'
            for rc, c in tiers[tk]
        )
        tier_rows.append(
            f'<div class="tier-row">'
            f'<div class="tier-badge tier-badge--{tk.lower()}">{tk}<small>{labels[tk]}</small></div>'
            f'<div class="tier-items">{chips}</div></div>'
        )
    tier_grid = (
        f'<div class="tier-grid"><div class="tier-grid-head"><h2>Patch {BUILD} Races &amp; Racial Cards Tier Grid</h2>'
        f'<p class="meta">All 10 playable races ranked by 0-cost Exhaust card value, drawback safety and Act 6 Raid Boss utility</p></div>'
        f'{"".join(tier_rows)}</div>'
    )

    all_rows = []
    for rc in RACE_CATALOG:
        c = cards_by_id.get(rc['cardId']) or {}
        all_rows.append(
            f'<tr id="race-{rc["race"]}">'
            f'<td><span class="saz-cell-item">{icon_img(c.get("icon","inv_misc_questionmark"))}<strong>{escape(rc["raceName"])}</strong></span></td>'
            f'<td>{escape(rc["faction"])} · {rc["tier"]}-Tier</td>'
            f'<td><strong>{escape(c.get("name",""))}</strong> (0 Energy)</td>'
            f'<td>{escape(c.get("text",""))}</td>'
            f'<td>{escape(rc["drawback"])}</td></tr>'
        )

    pairing_rows = []
    for cl in data['classes']:
        best_r, reason = BEST_RACE_BY_CLASS[cl['id']]
        rc = next(x for x in RACE_CATALOG if x['race'] == best_r)
        rcard = cards_by_id.get(rc['cardId']) or {}
        pairing_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(cl["icon"])}<a href="{P}builds/{cl["id"]}/">{escape(cl["name"])}</a></span></td>'
            f'<td><span class="saz-cell-item">{icon_img(rcard.get("icon","inv_misc_questionmark"))}{escape(rc["raceName"])} ({escape(rcard.get("name",""))})</span></td>'
            f'<td>{escape(reason)}</td>'
            f'<td><a href="{P}talent-calculator/?preset={cl["id"]}">Load in Calculator →</a></td></tr>'
        )

    boss_race_rows = [
        ('Ragnaros', f'{P}bosses/ragnaros/', 'Night Elf (Shadowmeld) / Gnome (Escape Artist)', 'Dodges 60-dmg Sulfuras Smash or cleanses Hand of Ragnaros Stun with a free card draw.'),
        ('Nefarian', f'{P}bosses/nefarian/', 'Undead (Will of the Forsaken) / Blood Elf (Arcane Torrent)', 'Cleanses Bellowing Roar Fear & Phase 3 Silence, or interrupts 30-dmg Shadow Flame for 0 Energy.'),
        ("C'Thun", f'{P}bosses/cthun/', 'Undead (Will of the Forsaken) / Dwarf (Stoneform)', 'Removes Madness without Digestive Acid self-damage, or clears Swallow Whole Disease + 8 Block.'),
        ("Kel'Thuzad", f'{P}bosses/kelthuzad/', 'Gnome (Escape Artist) / Blood Elf (Arcane Torrent)', 'Breaks Frozen cleanly without Frost Blast Shard self-damage, or cancels Detonate Mana (-2 Energy).'),
    ]
    br_html = ''.join(
        f'<tr><td><a href="{href}"><strong>{escape(bn)}</strong></a></td><td>{escape(picks)}</td><td>{escape(why)}</td></tr>'
        for bn, href, picks, why in boss_race_rows
    )

    faqs = [
        ('Does race matter in Spires of Azeroth?',
         'Yes. Every one of the 10 races adds a unique 0-cost Exhaust racial card directly into your 10-card starter deck at run start. Racials are token cards and never appear in combat rewards or shops.'),
        ('What is the best race for beginners in Spires of Azeroth?',
         'Draenei (Gift of the Naaru: Gain 3 Regen, Exhaust) is the easiest all-purpose pick because it carries zero drawback. Undead (Will of the Forsaken) and Human (Perception) are close runners-up for Act 6 bosses.'),
        ('Can any race play any class in Spires of Azeroth?',
         'No—character creation follows Classic/TBC faction and race-class rules, and you choose your Alliance or Horde race right before picking a compatible class. Check the 10-race table above to match your target class.'),
        ('Can you upgrade or draft extra copies of racial cards?',
         'Racial cards are flagged as token starter cards in build 20261126a so they never dilute reward pools or shops; each hero starts with exactly one copy in their deck.'),
    ]

    head = _page_head(
        f'RACES & RACIAL CARDS · BUILD {BUILD}',
        'Spires of Azeroth Best Races & All 10 Racial Cards',
        '<p>Every playable race adds one <strong>0-cost Exhaust racial card</strong> to your starter deck. <strong>Draenei</strong> (zero-drawback 3 Regen), <strong>Undead</strong> (Fear/Silence/Madness cleanse + 4 Block) and <strong>Blood Elf</strong> (0-cost cast interrupt) lead S-Tier for Act 6 Raid Bosses.</p>',
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('Class Tier List', f'{P}tier-list/'),
            ('All 9 Class Builds', f'{P}builds/'),
            ('429 Cards Database', f'{P}cards/?class=racial'),
            ('Raid Boss Guides', f'{P}bosses-zones/'),
        ],
        extra_before_h2=tier_grid,
    )

    # Official 10-race x 9-class availability matrix table
    matrix_rows = []
    for rc in RACE_CATALOG:
        allowed_list = RACE_CLASS_MATRIX.get(rc['race'], [])
        cls_names = ', '.join(classes_by_id[c]['name'] for c in allowed_list if c in classes_by_id)
        matrix_rows.append(
            f'<tr><td><strong>{escape(rc["raceName"])}</strong> ({escape(rc["faction"])})</td>'
            f'<td>{len(allowed_list)} classes</td><td>{escape(cls_names)}</td></tr>'
        )

    toc = _toc([
        ('all-races', 'All 10 Races Table'),
        ('race-class-matrix', 'Allowed Class Matrix'),
        ('best-by-class', 'Best Race per Class'),
        ('boss-counters', 'Raid Boss Counters'),
        ('faq', 'FAQ'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="all-races"><h2>All 10 Playable Races &amp; Exact Racial Cards</h2>
<p>Unlike passive stat bonuses in WoW, Spires of Azeroth implements racials as 0-Energy Exhaust cards injected into your starter deck by the run engine. Every card except Draenei’s Gift of the Naaru carries either a situational condition or a deliberate trade-off:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="All 10 races and exact racial card effects"><table><thead><tr><th>Race</th><th>Faction &amp; Tier</th><th>Racial Card</th><th>Exact Effect (Build {BUILD})</th><th>Drawback / Trade-off</th></tr></thead><tbody>{''.join(all_rows)}</tbody></table></div>
{fig_img('/assets/spires-of-azeroth/images/saz-class-select', 1280, 720, 'Spires of Azeroth Create a Character menu showing all 5 Alliance races, 5 Horde races and 9 Classic classes', eager=True)}
</section>

<section id="race-class-matrix"><h2>Official Race × Class Availability Matrix</h2>
<p>Character creation enforces the TBC Classic race-class rules from <code>engine/character.js</code> (for example, Undead cannot play Shaman and Blood Elves cannot play Warrior). Our <a href="{P}talent-calculator/">51-Point Talent Calculator</a> automatically filters races to match this table:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Official race and class availability matrix"><table><thead><tr><th>Race</th><th>Count</th><th>Playable Classes (Build {BUILD})</th></tr></thead><tbody>{''.join(matrix_rows)}</tbody></table></div>
</section>

<section id="best-by-class"><h2>Best Race for Every Class (All 9 Pairings)</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Best race pairing for each of the 9 classes"><table><thead><tr><th>Class</th><th>Top Race &amp; Card</th><th>Synergy &amp; Alternative</th><th>Planner</th></tr></thead><tbody>{''.join(pairing_rows)}</tbody></table></div>
</section>

<section id="boss-counters"><h2>Best Racials Against Each Act 6 Raid Boss</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Best racial counters per Act 6 raid boss"><table><thead><tr><th>Raid Boss</th><th>Top Racial Picks</th><th>Counter Value</th></tr></thead><tbody>{br_html}</tbody></table></div>
</section>
{faq_section(faqs)}
</article></div>'''

    return (
        'Spires of Azeroth Best Races & Racials Tier List | Megabonk',
        f'All 10 Spires of Azeroth races ranked ({BUILD}): Alliance & Horde 0-cost racial cards, drawbacks, best race for all 9 classes and Raid Boss counters.',
        body, 'tier', False, False
    )


def build_updates_page(data):
    """F4 Patch Notes, Version History & Verified Zero-Code Codes Status (Benchmark Rule #10)."""
    versions_rows = [
        ('Browser 20261126a', 'Nov 26, 2026 (Current Live)', 'Live thewowdb.com browser build', 'Current authoritative browser data baseline: 9 classes, 429 total database cards (81 XP-unlockable), 324 talents, 73 jewellery relics, 43 potions, 40 zones, 4 Level-63 Raid Bosses and 2-player online Co-op.'),
        ('GitHub Release v1.0.6', 'Nov 8, 2026 (Latest Package)', 'Windows, Mac, Linux, Android APK, iOS IPA', 'Public GitHub release (commit 422207c9): added native Android remote-asset interceptor so 3D models, spell art and sounds load reliably from thewowdb.com.'),
        ('GitHub Release v1.0.5', 'Nov 5, 2026 (Public Package)', 'Desktop + Android + iOS', 'Public GitHub release (commit acbfd625): refreshed bundled client to build 20261104b and added the unsigned iOS (.ipa) sideload build workflow (AltStore, Sideloadly, TrollStore).'),
        ('Repo Milestone 20261031a', 'Nov 1, 2026 (Git Commit 36a3478e)', 'Merged into v1.0.5 / v1.0.6 packages', 'Repository commit bumping bundled game to build 20261031a (10 racial starter cards, mid-run talent spending with +3.5% Hardened Foes rule, Mend Pet updates, armor cap and FX pass); not published as a separate GitHub Release tag.'),
        ('GitHub Release v1.0.2', 'Oct 29, 2026 (Public Package)', 'Desktop + Android', 'Public GitHub release (commits ab1a8db3 & 68932e11): bundled core 3D models (11 MB) and sw.js CORS fetch to resolve early v1.0.0–v1.0.1 Android black-screen issues.'),
    ]
    v_html = ''.join(
        f'<tr><td><strong>{escape(v)}</strong></td><td>{escape(dt)}</td><td>{escape(plat)}</td><td>{escape(notes)}</td></tr>'
        for v, dt, plat, notes in versions_rows
    )

    codes_box = (
        f'<div class="loadout" id="codes-status">'
        f'<div class="loadout-head">{icon_img("inv_misc_book_09", "saz-icon saz-icon--lg", 44, "")}'
        f'<div><h2 class="loadout-title">Spires of Azeroth Codes Status: 0 Active Codes (100% Free Open-Source)</h2>'
        f'<div class="loadout-meta">'
        f'<span class="loadout-pill">Build {BUILD} / App {DESKTOP_VER}</span>'
        f'<span class="loadout-pill">No Redeem Box · No Microtransactions</span>'
        f'<span class="loadout-pill">100% Free Unlock Progression</span>'
        f'</div></div></div>'
        f'<p class="loadout-why">Spires of Azeroth has <strong>no promo code or coupon redemption box</strong>. It is a free, open-source project with zero paid currency or locked paywalls—all 81 unlockable class cards, 51 talent points and 9 Tier 1 armor sets unlock purely by playing runs.</p>'
        f'<div class="loadout-cards">'
        f'<div class="loadout-chip">{icon_img("spell_holy_blessingofstrength", "saz-icon", 32, "")}<div><strong>81 Unlockable Cards</strong><span>Unlock via Class XP: 30 / 80 / 160 XP (Tiers 1–3)</span></div></div>'
        f'<div class="loadout-chip">{icon_img("ability_warrior_shieldbash", "saz-icon", 32, "")}<div><strong>51 Talent Points</strong><span>1 pt / 5 floors · +1/Act · +5/Victory</span></div></div>'
        f'<div class="loadout-chip">{icon_img("inv_chest_plate03", "saz-icon", 32, "")}<div><strong>9 Tier 1 Sets &amp; Weapons</strong><span>Fixed-order drop on every Act 6 clear</span></div></div>'
        f'<div class="loadout-chip">{icon_img("inv_misc_book_07", "saz-icon", 32, "")}<div><strong>Co-op Room Codes</strong><span>6-letter session codes (not gift codes)</span></div></div>'
        f'</div></div>'
    )

    faqs = [
        ('Are there any working promo codes for Spires of Azeroth?',
         'No. As of 30 December 2026 (browser build 20261126a and app release v1.0.6), Spires of Azeroth has no promo code system, no login store and no microtransactions. Sites listing gift codes are mistaken or confusing 6-letter Co-op lobby codes with promo codes.'),
        ('What is the difference between browser build 20261126a and GitHub release v1.0.6?',
         'The live browser version hosted at thewowdb.com receives card, balance and data updates first (currently 20261126a), while packaged Windows/Mac/Linux/Android/iOS installers on GitHub are published periodically (public releases: v1.0.0, v1.0.1, v1.0.2, v1.0.5 and v1.0.6).'),
        ('How do I unlock all class cards and gear without codes?',
         'Out of 429 total database cards, 81 class cards unlock through Class XP thresholds at 30 XP (Unlock Tier 1), 80 XP (Tier 2) and 160 XP (Tier 3)—9 per class—while the remaining starter, reward, neutral and racial cards are already in-game. Earn up to 51 talent points and collect your class weapon and 8-piece Tier 1 set by clearing Act 6 Raid Bosses.'),
        ('Where do official Spires of Azeroth updates get published?',
         'Live browser builds deploy directly to thewowdb.com/spiresofazeroth/, while standalone desktop and mobile packages are published on the Chrisl252/spiresofazeroth GitHub releases page.'),
    ]

    quick_status_table = f'''<div class="table-wrap" tabindex="0" role="region" aria-label="Spires of Azeroth version and codes status"><table><thead><tr><th>Track</th><th>Current Status</th><th>Details</th></tr></thead><tbody>
<tr><td>Live Browser Build</td><td><strong>{BUILD}</strong></td><td>Hosted at thewowdb.com: 9 classes, 429 database cards (81 XP-unlockable), 324 talents, 40 zones, 4 Raid Bosses</td></tr>
<tr><td>Desktop &amp; Mobile App</td><td><strong>{DESKTOP_VER}</strong></td><td>Public GitHub releases (v1.0.0, v1.0.1, v1.0.2, v1.0.5, v1.0.6) for Windows, macOS, Linux, Android &amp; iOS</td></tr>
<tr><td>Promo / Gift Codes</td><td><strong>0 Active Codes</strong></td><td>Free open-source game with no redeem box—unlocks use Class XP (30/80/160) &amp; Act 6 wins</td></tr>
</tbody></table></div>'''

    head = _page_head(
        f'PATCH NOTES & CODES STATUS · {BUILD}',
        'Spires of Azeroth Updates, Patch Notes & Codes Status',
        f'<p>Live browser build <strong>{BUILD}</strong> and GitHub desktop/mobile package <strong>{DESKTOP_VER}</strong> are the latest official releases. There are <strong>zero promo codes</strong>—all 81 XP-unlockable class cards (out of 429 total cards in the database), 51 talent points per class and 9 Tier 1 sets unlock free through normal runs.</p>',
        next_items=[
            ('Download & Platforms', f'{P}download-platforms/'),
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('Co-op 6-Letter Codes', f'{P}co-op/'),
            ('Talents & XP Unlocks', f'{P}talents-unlocks/'),
            ('Troubleshooting Fixes', f'{P}troubleshooting/'),
        ],
        extra_before_h2=quick_status_table + codes_box,
    )

    toc = _toc([
        ('version-history', 'Patch & Release Timeline'),
        ('free-unlocks', 'How Unlocks Work (No Codes)'),
        ('coop-vs-promo', 'Co-op Room Codes vs Promo Codes'),
        ('faq', 'FAQ'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="version-history"><h2>Official Build &amp; Release Timeline</h2>
<p>Track both the live browser build at {ext(GAME, 'TheWoWDB')} and packaged desktop/mobile releases on {ext(RELEASE, 'GitHub Releases')} below:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Spires of Azeroth version history and patch notes"><table><thead><tr><th>Version</th><th>Date</th><th>Platforms</th><th>Key Changes</th></tr></thead><tbody>{v_html}</tbody></table></div>
{fig_img('/assets/spires-of-azeroth/images/saz-title-2026', 1280, 688, 'Spires of Azeroth title menu showing Play, Co-op, Codex, Talents, Settings and version controls', eager=True)}
</section>

<section id="free-unlocks"><h2>Fastest Way to Unlock Cards, Talents &amp; Gear (Without Codes)</h2>
<ol>
<li><strong>Farm Class XP to 160 XP (Unlock Tier 3):</strong> every cleared act adds +10 XP and a full victory adds +40 XP on top of floor XP. Crossing the three engine thresholds (<strong>30 / 80 / 160 XP</strong>, returned by <code>classLevel()</code> as levels 1 / 2 / 3) unlocks 3 cards per tier—all 9 extra cards for that class (81 across all 9 classes, while the remaining cards in the 429-card database are already available as starter, reward, neutral or racial cards). Check every ladder in <a href="{P}talents-unlocks/#unlock-ladder">Talents &amp; Unlocks</a>.</li>
<li><strong>Stack 51 Permanent Talent Points:</strong> clear 5 floors for 1 point, complete acts for +1 and beat an Act 6 Raid Boss for +5. Allocate points <em>between runs</em> via our <a href="{P}talent-calculator/">51-Point Talent Calculator</a> to avoid the +3.5% mid-run Hardened Foes enemy HP penalty.</li>
<li><strong>Collect All 9 Tier 1 Set Drops:</strong> every Act 6 victory drops your class’s next piece in fixed order (weapon → chest → legs → head → shoulders → hands → feet → waist → wrists)—inspect all 9 sets in <a href="{P}relics-gear/#tier-sets">Relics &amp; Gear</a>.</li>
</ol>
</section>

<section id="coop-vs-promo"><h2>Co-op 6-Letter Room Codes vs. Promo Codes</h2>
<p>If you saw a <strong>CODE</strong> input box inside Spires of Azeroth, it is the <strong>2-player online Co-op lobby</strong>—not a reward code box. One player clicks <em>Host a game</em> to generate a temporary 6-letter room code and shares it with their partner. Follow our <a href="{P}co-op/">Co-op Multiplayer Guide</a> for hosting, turn order and resuming shared runs.</p>
</section>
{faq_section(faqs)}
</article></div>'''

    return (
        'Spires of Azeroth Updates, Patch Notes & Codes | Megabonk',
        f'Spires of Azeroth patch notes ({BUILD} / {DESKTOP_VER}), GitHub releases and Codes Status (0 promo codes—how to unlock all cards, talents and gear).',
        body, 'platform', False, False
    )


def expansion_pages(data):
    """Return list of (route, title, desc, body, fmt, use_db, use_planner) for all 7 new pages."""
    pages = [
        (P + 'talent-calculator/', *build_talent_calculator(data)),
        (P + 'races/', *build_races_page(data)),
        (P + 'updates/', *build_updates_page(data)),
    ]
    for bid in ('ragnaros', 'nefarian', 'cthun', 'kelthuzad'):
        pages.append((f'{P}bosses/{bid}/', *build_boss_page(data, bid)))
    return pages
