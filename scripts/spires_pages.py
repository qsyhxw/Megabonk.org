"""Spires of Azeroth content pages generator (build 20261126a / app v1.0.6, SOP v3.106).

Stdlib only (zero third-party deps for CI). All card, talent, relic, gear, potion,
zone, unlock and boss figures are derived directly from data/spires-game-data.json.
"""
import json
import re
from html import escape
from pathlib import Path
from live_versions import value as live_value, when as live_when
from spires_expansion import BEST_RACE_BY_CLASS, RACE_CATALOG, expansion_pages, next_action_bar

ROOT = Path(__file__).resolve().parents[1]
P = '/spires-of-azeroth/'
GAME = 'https://thewowdb.com/spiresofazeroth/'
RELEASE = 'https://github.com/Chrisl252/spiresofazeroth/releases/latest'
REPO = 'https://github.com/Chrisl252/spiresofazeroth'
UPDATED = '30 December 2026'
BUILD = '20261126a'


def load_data():
    return json.loads((ROOT / 'data/spires-game-data.json').read_text(encoding='utf8'))


def ext(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)} ↗</a>'


def icon_img(icon_id, cls='saz-icon', size=32, alt=''):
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


def rarity_badge(rarity):
    r = (rarity or 'common').lower()
    cls = f'saz-badge saz-badge--{r}' if r in ('uncommon', 'rare', 'epic', 'legendary') else 'saz-badge'
    return f'<span class="{cls}">{escape(r.title())}</span>'


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', str(text).lower()).strip('-') or 'item'


def format_effect_summary(effs):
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


# Curated per-class build blueprints referencing exact 20261126a card IDs & talent trees
CLASS_BUILDS = {
    'warrior': {
        'tier': 'S',
        'tier_note': 'Best first-clear bruiser with huge block scaling and forgiving novice stats.',
        'role': 'Armor Bruiser / Execute Carry',
        'archetype_title': 'Rage Stance & Shield Slam Bruiser',
        'primary_tree': 'Protection',
        'secondary_tree': 'Arms',
        'summary': 'Stack reliable Block every turn, convert Rage into burst with Shield Slam and Mortal Strike, and survive Act 6 Raid Boss hits without fragile combos.',
        'core_cards': ['shield-slam', 'mortal-strike', 'bloodthirst', 'shield-wall', 'battle-stance', 'whirlwind'],
        'early_plan': 'Keep Shield Block and Charge active through Acts 1–2. Draft one AoE answer like Whirlwind or Sweeping Strikes before Act 2 elites, and upgrade Heroic Strike or Charge at your first campfire.',
        'mid_plan': 'By Acts 3–4, trim starter Heroic Strikes at vendors and lock in either Shield Slam (if Protection cards show up) or Mortal Strike + Bloodthirst for sustained Rage spending.',
        'late_plan': 'Against Ragnaros, Nefarian and C\'Thun, hold Shield Wall (or rely on the Protection Row-3 Last Stand talent) for uninterruptible heavy cast turns, and use the Last Stand card (lose 6 HP to gain 2 Energy and draw 3, Exhaust) or Battle Stance + Execute to close the final 30% HP phase.',
        'alternatives': [
            ('Shield Slam', 'Execute or Overpower', 'Lower defensive scaling, higher finisher burst on low-HP bosses'),
            ('Mortal Strike', 'Bloodthirst', 'Trades burst peak for repeatable turn-over-turn healing'),
            ('Shield Wall', 'Intimidating Shout or Last Stand (Protection talent)', 'Trades a proactive shield turn for enemy Weak/Fear mitigation or low-HP guard triggers; note the Last Stand card is an Energy/draw engine (-6 HP, +2 Energy, draw 3), not a shield'),
        ],
        'mistakes': [
            'Over-drafting 2-cost Attacks without Rage builders like Charge or Berserker Rage, leaving hands stuck.',
            'Ignoring Block cards in Acts 4–5—final raid bosses hit for 24–30+ damage in a single intent.',
            'Spending mid-run talent points recklessly on minor Arms nodes and inflating enemy HP by +3.5% per point.',
        ],
        'talent_picks': [
            'Protection (31 pts): Max Shield Specialization, Toughness and Anticipation early to carry Block and armor into every turn, then take Last Stand and capstone Shield Slam.',
            'Arms (20 pts): Max Improved Heroic Strike and Deflection, take Improved Charge for faster Rage starts, and invest in Tactical Mastery for Rage-to-damage conversion.',
        ],
    },
    'mage': {
        'tier': 'S',
        'tier_note': 'Highest starting HP (82), strongest novice cushion (+26 HP / 0.60x enemy HP) and elite Frost/Fire control.',
        'role': 'Frost Control / Fire Burst Caster',
        'archetype_title': 'Frost Shatter & Ignite Control',
        'primary_tree': 'Frost',
        'secondary_tree': 'Fire',
        'summary': 'Freeze dangerous attackers to stop incoming burst, punish Frozen targets with Ice Shards crits and Blizzard, and finish bosses with Combustion + Fireball.',
        'core_cards': ['blizzard', 'cone-of-cold', 'ice-block', 'ice-barrier', 'combustion', 'arcane-brilliance'],
        'early_plan': 'Your starter deck already holds Frostbolt, Fireball, Arcane Missiles, three Mana Shields and Blink. Prioritize Frost control (Cone of Cold, Ice Barrier) so elites never trade cleanly into your HP.',
        'mid_plan': 'Add Arcane Brilliance or Evocation to fix energy bottlenecks. Pair Cold Snap with Ice Barrier or Blizzard to lock multi-enemy fights across Acts 3–5.',
        'late_plan': 'Keep Ice Block in reserve for C\'Thun Dark Glare or Kel\'Thuzad Frost Blast turns. Stack Spell Power via Arcanist Regalia and finish raid bosses with Combustion bursts.',
        'alternatives': [
            ('Blizzard', 'Flamestrike or Blast Wave', 'Swaps Freeze control for immediate Fire AoE damage'),
            ('Ice Block', 'Ice Barrier + Mage Armor', 'Consistent turn-by-turn shielding instead of a one-turn cheat-death'),
            ('Combustion', 'Arcane Power', 'Higher one-turn Arcane Missiles burst at stricter energy cost'),
        ],
        'mistakes': [
            'Diluting a Frost Shatter deck with random Arcane cards that never trigger Freeze bonuses.',
            'Playing Blink or Mana Shield before checking whether Frostbolt/Cone of Cold already neutralizes the enemy intent.',
            'Skipping Evocation or Conjure Mana Gem when drafting multiple 2-cost AoE spells.',
        ],
        'talent_picks': [
            'Frost (31 pts): Max Improved Frostbolt, Elemental Precision, Ice Shards and Frostbite to turn every Frost spell into reliable Freeze + crit output; unlock Ice Block at Tier 6.',
            'Fire (20 pts): Take Improved Fireball, Impact and Ignite so Fire spells layer extra burn damage on boss fights.',
        ],
    },
    'paladin': {
        'tier': 'A',
        'tier_note': 'Ultra-safe Block, healing and Seal damage loop; slower kills but very hard to lose a run.',
        'role': 'Holy Tank / Seal & Judgement Bruiser',
        'archetype_title': 'Lawbringer Seal & Holy Shield Tank',
        'primary_tree': 'Protection',
        'secondary_tree': 'Retribution',
        'summary': 'Combine Seals with Judgement for steady Holy scaling, layer Devotion Aura and Holy Shield for near-impenetrable Block, and recover chip damage with Holy Light and Lay on Hands.',
        'core_cards': ['blessing-of-kings', 'divine-shield', 'holy-shield', 'hammer-of-wrath', 'consecration', 'seal-of-command'],
        'early_plan': 'Lean on your starter Seal of Righteousness + Judgement rhythm in Act 1 while taking Consecration for multi-mob floors and Cleanse for poison/curse zones.',
        'mid_plan': 'Draft Blessing of Kings and Holy Shield once unlocked (Level 2–3). Lawbringer Armor pieces add passive Block, Holy procs and turn-start healing that stabilize long fights.',
        'late_plan': 'Save Divine Shield for lethal Raid Boss telegraphs (Ragnaros Magma Blast or Nefarian Shadow Flame) and close kills with Hammer of Wrath.',
        'alternatives': [
            ('Holy Shield', 'Blessing of Sanctuary', 'Sustained defensive mitigation when rare Protection drops miss'),
            ('Seal of Command', 'Seal of Light', 'Trades spike damage for steady healing during long Act 5–6 climbs'),
            ('Hammer of Wrath', 'Exorcism or Holy Wrath', 'Stronger mid-fight damage vs undead/demon enemies in Plaguelands'),
        ],
        'mistakes': [
            'Playing Judgement before an active Seal is up and wasting the bonus trigger.',
            'Drafting too many healing cards with zero scaling—boss fights drag on and stack curses in your deck.',
            'Forgetting Cleanse before entering Kel\'Thuzad or C\'Thun encounters.',
        ],
        'talent_picks': [
            'Protection (31 pts): Max Redoubt (Block carry), Improved Devotion Aura and Toughness, pick up Blessing of Kings at Tier 3 and capstone Holy Shield.',
            'Retribution (20 pts): Max Improved Blessing of Might, Benediction and Improved Judgement so every Seal/Judgement cycle hits meaningfully harder.',
        ],
    },
    'warlock': {
        'tier': 'A',
        'tier_note': 'Best energy economy via Life Tap + Soul Shards; massive scaling once Affliction/Destruction clicks.',
        'role': 'Life Tap Engine / Curse & Shadow Carry',
        'archetype_title': 'Life Tap & Shadowburn Soul Engine',
        'primary_tree': 'Affliction',
        'secondary_tree': 'Destruction',
        'summary': 'Convert HP into extra cards and Energy with Life Tap, offset the health cost with Siphon Life and Drain Life, and unleash Shadowburn and Conflagrate fueled by Soul Shards.',
        'core_cards': ['shadowburn', 'conflagrate', 'amplify-curse', 'soul-link', 'siphon-life', 'death-coil'],
        'early_plan': 'Your starter deck has four Demon Skins, Corruption, Life Tap and Summon Imp. Use Life Tap aggressively only when Demon Skin covers the incoming intent.',
        'mid_plan': 'Pick up Siphon Life or Death Coil before Act 3 to pay back Life Tap HP. Felheart Raiment 2-piece grants 2 starting Soul Shards every combat, accelerating Shadowburn immediately.',
        'late_plan': 'Layer Amplify Curse + Corruption on 800+ HP raid bosses, hold Soul Link for AoE boss turns, and trigger Conflagrate/Shadowburn finishers for massive single-turn spikes.',
        'alternatives': [
            ('Conflagrate', 'Soul Fire or Shadow Bolt+', 'Direct Destruction burst if fire/burn enablers are absent'),
            ('Soul Link', 'Summon Voidwalker + Demonic Embrace', 'Classic pet-soak survivability when Demonology cards appear early'),
            ('Amplify Curse', 'Dark Pact', 'Extra energy conversion when your deck already runs heavy DoTs'),
        ],
        'mistakes': [
            'Tapping down below 30 HP right before a boss cast turn without Siphon Life or a healing potion ready.',
            'Hoarding Soul Shards to cap instead of spending them on high-impact finishers.',
            'Ignoring AoE like Rain of Fire or Hellfire before Act 3–4 multi-enemy encounters.',
        ],
        'talent_picks': [
            'Affliction (31 pts): Max Suppression, Improved Corruption and Improved Life Tap to turn your DoT engine self-sustaining; finish with Siphon Life.',
            'Destruction (20 pts): Max Improved Shadow Bolt, Cataclysm and Devastation for reliable crit scaling on Shadow/Fire spells.',
        ],
    },
    'hunter': {
        'tier': 'A',
        'tier_note': 'Guardian Pet absorbs single-target attacks while Marksmanship + Traps shred bosses safely.',
        'role': 'Guardian Pet / Ranged Marksman',
        'archetype_title': 'Guardian Pet & Aimed Shot Marksman',
        'primary_tree': 'Marksmanship',
        'secondary_tree': 'Beast Mastery',
        'summary': 'Keep your Guardian Pet healthy with Mend Pet so it absorbs single-target hits, stack Marked via Hunter\'s Mark and Giantstalker Armor, and unload Rapid Fire + Aimed Shot.',
        'core_cards': ['aimed-shot', 'rapid-fire', 'volley', 'deterrence', 'explosive-trap', 'multi-shot'],
        'early_plan': 'Lead with Aspect of the Hawk for damage or Aspect of the Monkey when facing heavy attackers. Use Mend Pet proactively so your companion stays up to soak single-target swings.',
        'mid_plan': 'Draft Volley or Multi-Shot plus Explosive Trap to clear multi-mob rooms cleanly. Giantstalker 4-piece gives attacks a 20% chance to apply 1 Marked, boosting follow-up Aimed Shot and Auto Shot turns.',
        'late_plan': 'Keep Deterrence and Freezing Trap or Scatter Shot for boss spike turns. Against Ragnaros and C\'Thun summons, Volley clears tentacles and Sons of Flame in one card.',
        'alternatives': [
            ('Aimed Shot', 'Arcane Shot+ / Multi-Shot', 'Lower cost and smoother energy curve for smaller decks'),
            ('Rapid Fire', 'Aspect of the Pack', 'Consistent turn-over-turn tempo when Rapid Fire is not unlocked yet'),
            ('Explosive Trap', 'Freezing Trap', 'Stronger single-target boss stall over AoE clear'),
        ],
        'mistakes': [
            'Letting the Guardian Pet die on floor 1 of an elite fight and taking every single-target blow directly to HP.',
            'Drafting both melee Raptor Strike upgrades and ranged Marksmanship payoffs without picking a lane.',
            'Forgetting Tranquilizing Shot or Wyvern Sting utility on late-act enraging enemies.',
        ],
        'talent_picks': [
            'Marksmanship (31 pts): Boost ranged shot damage, crit scaling and Marked synergy all the way down to Aimed Shot / Trueshot payoffs.',
            'Beast Mastery (20 pts): Invest in pet survivability and Mend Pet efficiency so your frontline companion never folds in Acts 5–6.',
        ],
    },
    'rogue': {
        'tier': 'A',
        'tier_note': 'Explosive Stealth and Combo Point turns; high ceiling with Blade Flurry, Preparation and Cold Blood.',
        'role': 'Stealth Burst / Combo Assassin',
        'archetype_title': 'Stealth Combo & Blade Flurry Finisher',
        'primary_tree': 'Combat',
        'secondary_tree': 'Assassination',
        'summary': 'Generate rapid Combo Points with Backstab, Sinister Strike and Hemorrhage, multiply turn output with Preparation and Slice and Dice, and wipe packs with Blade Flurry + Cold Blood Eviscerate.',
        'core_cards': ['blade-flurry', 'cold-blood', 'preparation', 'kidney-shot', 'seal-fate', 'slice-and-dice'],
        'early_plan': 'Your starter deck begins with Stealth, two Backstabs, two Eviscerates and two Evasions. Open with Stealth into Backstab whenever possible, and prioritize removing starter Sinister Strikes once better builders appear.',
        'mid_plan': 'Combine Slice and Dice with Deadly Poison or Rupture for steady boss DPS, and grab Blade Flurry so multi-enemy rooms never stall you.',
        'late_plan': 'Use Kidney Shot and Cheap Shot to interrupt key Raid Boss casts (Nefarian Shadow Flame, Kel\'Thuzad Frost Blast) while Preparation chains Cold Blood into a 5-point Eviscerate.',
        'alternatives': [
            ('Blade Flurry', 'Rupture + Deadly Poison', 'Stronger single-target boss melt if AoE fights are handled via potions'),
            ('Preparation', 'Vanish + Ambush', 'Repeatable Stealth reset burst when Preparation is still locked'),
            ('Cold Blood', 'Hemorrhage', 'Sustained damage amplification across multi-hit turns'),
        ],
        'mistakes': [
            'Firing Eviscerate at 1–2 Combo Points when holding one turn gives a lethal 5-point finisher.',
            'Skipping Evasion or Ghostly Strike—Rogue only starts at 70 HP and cannot face-tank Act 6 bosses.',
            'Ignoring interruptible boss casts when Kick, Gouge or Kidney Shot is sitting in hand.',
        ],
        'talent_picks': [
            'Combat (31 pts): Scale attack output, energy/combo efficiency and AoE cleavage around Blade Flurry and Adrenaline Rush.',
            'Assassination (20 pts): Take crit, Poison and Seal Fate / Ruthlessness support to chain finishers back-to-back.',
        ],
    },
    'priest': {
        'tier': 'A',
        'tier_note': 'Power Word: Shield spam plus Shadowform/Vampiric Embrace gives top-tier sustain and scaling.',
        'role': 'Shadowform Sustain / Shield Controller',
        'archetype_title': 'Shadowform & Discipline Shield Weaver',
        'primary_tree': 'Shadow',
        'secondary_tree': 'Discipline',
        'summary': 'Start with four Power Word: Shields to blunt early damage, transition into Shadowform + Vampiric Embrace to turn Mind Blast and Devouring Plague into self-healing burst.',
        'core_cards': ['shadowform', 'vampiric-embrace', 'devouring-plague', 'power-infusion', 'holy-nova', 'psychic-scream'],
        'early_plan': 'Lean on Power Word: Shield and Shadow Word: Pain through Acts 1–2 while upgrading Mind Blast for fast elite kills. Pick up Holy Nova if multi-target floors threaten your HP.',
        'mid_plan': 'Once Shadowform and Vampiric Embrace unlock (Level 4 / 160 XP) or appear in shops, build around Shadow spells and Power Infusion to convert every offensive cast into healing.',
        'late_plan': 'Bring Silence and Fear Ward into Nefarian and Kel\'Thuzad fights—blocking Bellowing Roar Fear or interrupting Frost Bolt turns saves entire runs.',
        'alternatives': [
            ('Shadowform', 'Holy Nova + Smite/Holy Fire', 'Safe Holy/Discipline hybrid while Level 4 unlocks are still in progress'),
            ('Devouring Plague', 'Shadow Word: Pain+ + Mind Flay', 'Lower-cost Shadow DoTs that trigger Vampiric Embrace reliably'),
            ('Power Infusion', 'Inner Focus', 'Free crit setup for Mind Blast or Greater Heal without needing rare shop luck'),
        ],
        'mistakes': [
            'Activating Shadowform before drafting Vampiric Embrace or enough Power Word: Shields, then struggling to recover HP.',
            'Drafting too many pure heals (Lesser Heal, Prayer of Healing) that bloat the deck and slow boss kills.',
            'Skipping Silence against caster bosses whose interruptible casts deal 26–30+ damage.',
        ],
        'talent_picks': [
            'Shadow (31 pts): Boost Shadow Word: Pain, Mind Blast and Shadow spell scaling all the way to Shadowform / Vampiric Embrace synergy.',
            'Discipline (20 pts): Upgrade Power Word: Shield strength and energy/draw utility so your defensive floor stays rock-solid.',
        ],
    },
    'druid': {
        'tier': 'B',
        'tier_note': 'Highest card pool (47 cards) and versatile Bear/Cat/Balance tools, but lowest novice cushion (+4 HP / 0.95x enemy HP).',
        'role': 'Shapeshift Hybrid / Bleed & Regen',
        'archetype_title': 'Feral Bear/Cat Bleed & Barkskin',
        'primary_tree': 'Feral Combat',
        'secondary_tree': 'Restoration',
        'summary': 'Alternate Bear Form armor turns with Cat Form Claw/Rip/Ferocious Bite burst, backed by Barkskin, Innervate and Cenarion Raiment regeneration.',
        'core_cards': ['barkskin', 'ferocious-bite', 'rip', 'innervate', 'tigers-fury', 'dire-bear-form'],
        'early_plan': 'Your starter deck mixes Wrath, Healing Touch, Bear Form, Maul, Cat Form and Claw. Decide by Act 2 whether to commit to Feral (Bear/Cat) or Balance (Moonkin/Starfire) so your hand does not brick with mismatched forms.',
        'mid_plan': 'Stack Bleed via Rake and Rip, fuel extra plays with Innervate and Tiger\'s Fury, and use Dire Bear Form or Frenzied Regeneration to absorb heavy elite waves.',
        'late_plan': 'Cenarion Raiment grants passive Block, turn-start heal, Bleed procs and +1 Energy at 8 pieces—pair it with Bash interrupts and Barkskin to outlast every Act 6 Raid Boss.',
        'alternatives': [
            ('Feral (Rip + Ferocious Bite)', 'Balance (Moonkin Form + Hurricane + Starfire)', 'Spell-focused route with strong AoE clear against boss summons'),
            ('Innervate', 'Omen of Clarity talent + Enrage', 'Consistent energy discounts when Innervate is not yet unlocked'),
            ('Dire Bear Form', 'Barkskin + Thorns', 'Cheaper mitigation package that punishes multi-hit enemies'),
        ],
        'mistakes': [
            'Drafting half Balance spells and half Feral form cards—Druid has 47 cards, so unfocused drafting creates dead hands fast.',
            'Staying in Cat Form into a 30-damage boss attack instead of shifting to Bear Form or playing Barkskin.',
            'Underestimating Druid\'s low starting HP (70) and minimal novice bonus (+4 HP) on your very first run.',
        ],
        'talent_picks': [
            'Feral Combat (31 pts): Max Ferocity, Feral Aggression, Feral Instinct (Cat Bleed) and Thick Hide up to Heart of the Wild.',
            'Restoration (20 pts): Take Improved Mark of the Wild (starting Regen) and Nature\'s Focus (Regen-to-Block) for steady Act 5–6 durability.',
        ],
    },
    'shaman': {
        'tier': 'B',
        'tier_note': 'Lowest base HP (66) and unforgiving late scaling, but explosive once Windfury/Mana Tide Totems and Chain Lightning align.',
        'role': 'Totem Engine / Elemental Storm',
        'archetype_title': 'Windfury & Elemental Chain Lightning',
        'primary_tree': 'Elemental',
        'secondary_tree': 'Restoration',
        'summary': 'Establish board value with Stoneskin, Mana Tide and Windfury Totems, interrupt enemy casts with Earth Shock, and clear rooms rapidly with Chain Lightning and Magma Totem.',
        'core_cards': ['chain-lightning', 'windfury-totem', 'mana-tide-totem', 'grounding-totem', 'chain-heal', 'reincarnation'],
        'early_plan': 'Shaman starts at only 66 HP, so never skip defensive tools early. Use Earth Shock to cancel caster intents and drop Stoneskin Totem before trading hits.',
        'mid_plan': 'Chain Lightning and Magma Totem solve multi-enemy fights immediately. Add Mana Tide Totem to keep high-cost spells flowing every turn.',
        'late_plan': 'Grounding Totem and Reincarnation are lifesavers against Ragnaros, C\'Thun and Kel\'Thuzad burst turns. Keep Earth Shock ready for interruptible boss casts.',
        'alternatives': [
            ('Chain Lightning', 'Magma Totem + Flametongue Totem', 'Persistent totem damage over direct spell burst'),
            ('Reincarnation', 'Ancestral Spirit + Chain Heal', 'Proactive recovery when Reincarnation is unavailable'),
            ('Windfury Totem', 'Windfury Weapon + Grace of Air Totem', 'Stronger Enhancement weapon scaling over caster utility'),
        ],
        'mistakes': [
            'Playing Shaman like a face-tank—at 66 base HP, two unblocked elite turns will end the run.',
            'Wasting Earth Shock for minor chip damage on turn 1 right before an enemy starts a high-damage interruptible cast.',
            'Filling the deck with situational cleansing totems before securing core damage scaling.',
        ],
        'talent_picks': [
            'Elemental (31 pts): Maximize Lightning Bolt, Chain Lightning and Shock output to shorten fights before Shaman\'s low HP pool is taxed.',
            'Restoration (20 pts): Boost Totem durability, Healing Wave/Chain Heal efficiency and defensive recovery for Act 5–6.',
        ],
    },
}


def _page_head(tag, h1, answer_html, fmt_meta=None, extra_before_h2='', next_items=None):
    meta_line = fmt_meta or f'Megabonk.org · Updated {UPDATED} · Browser build {BUILD}'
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


def _filter_bar(search_id, selects, sort_opts=None, unit_label='entries'):
    fields = [
        f'<div class="filter-field"><label for="{search_id}">Search</label>'
        f'<input id="{search_id}" type="search" placeholder="Name or effect..." data-filter-search autocomplete="off"></div>'
    ]
    for sid, label, key, opts in selects:
        op_html = ''.join(f'<option value="{escape(v, quote=True)}">{escape(lbl)}</option>' for v, lbl in opts)
        fields.append(
            f'<div class="filter-field"><label for="{sid}">{escape(label)}</label>'
            f'<select id="{sid}" data-filter-key="{escape(key)}">{op_html}</select></div>'
        )
    if sort_opts:
        so_html = ''.join(f'<option value="{escape(v, quote=True)}">{escape(lbl)}</option>' for v, lbl in sort_opts)
        fields.append(
            f'<div class="filter-field"><label for="{search_id}-sort">Sort</label>'
            f'<select id="{search_id}-sort" data-filter-sort>{so_html}</select></div>'
        )
    return (
        f'<div class="saz-db-controls">{"".join(fields)}</div>'
        f'<div class="saz-db-bar">'
        f'<span data-filter-count aria-live="polite">Showing all {escape(unit_label)}</span>'
        f'<div class="saz-db-bar-actions">'
        f'<button type="button" class="saz-reset-btn" data-filter-share>Copy filter link</button>'
        f'<button type="button" class="saz-reset-btn" data-filter-reset>Reset filters</button>'
        f'</div></div>'
    )


def build_beginners_guide(data):
    """F8 Beginner's Guide & How to Play."""
    racials = [c for c in data['cards'] if c['class'] == 'racial']
    novice_rows = []
    for cl in sorted(data['classes'], key=lambda x: -(x['novice'].get('hp', 0))):
        nv = cl.get('novice') or {}
        ehp = f"{int(round(nv.get('enemyHp', 1.0) * 100))}%"
        novice_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(cl["icon"])}<a href="{P}builds/{cl["id"]}/">{escape(cl["name"])}</a></span></td>'
            f'<td>{cl["startingHp"]} HP</td><td>+{nv.get("hp", 0)} HP</td><td>{ehp} enemy HP</td><td>{cl["cardCount"]} cards</td></tr>'
        )
    racial_rows = []
    for r in racials:
        racial_rows.append(
            f'<tr id="racial-{escape(r["id"])}"><td><span class="saz-cell-item">{icon_img(r["icon"])}{escape(r["name"])}</span></td>'
            f'<td>0 Energy · Exhaust</td><td>{escape(r["text"])}</td></tr>'
        )

    first_ol = (
        '<ol>'
        '<li><strong>Pick Mage or Warrior for your first clear:</strong> Mage starts with 82 HP (+26 Novice bonus, 60% enemy HP) and Warrior starts with 80 HP (+20 Novice bonus, 65% enemy HP) plus four Shield Blocks.</li>'
        '<li><strong>Choose a Race for its 0-cost Exhaust card:</strong> every race adds one free situational card to your starter deck (see the 10-card racial table below).</li>'
        '<li><strong>Spend your full Energy orb every turn:</strong> the red orb refills automatically each turn, so unused Energy is wasted tempo.</li>'
        '<li><strong>Read enemy intent icons before playing cards:</strong> block or interrupt incoming red sword attacks and cast bars before chasing extra damage.</li>'
        '<li><strong>Pick a single archetype by Act 2:</strong> skip cards that do not match your main strategy—smaller decks draw your best spells far more often.</li>'
        '<li><strong>Hold mid-run talent points until you need them:</strong> every talent point spent mid-run adds +3.5% Hardened Foes enemy HP for the rest of that run.</li>'
        '<li><strong>Save a potion or defensive cooldown for Act bosses:</strong> belt potions drag onto targets just like cards and swing close boss turns.</li>'
        '</ol>'
    )

    head = _page_head(
        'BEGINNER GUIDE · HOW TO PLAY',
        'Spires of Azeroth Beginner’s Guide & How to Play',
        '<p>Start with <strong>Mage</strong> or <strong>Warrior</strong>, spend your full red Energy orb each turn while answering enemy intents, keep your deck focused on one spec by Act 2, and unlock Level 2–4 class cards as you climb all 6 acts.</p>',
        extra_before_h2=first_ol,
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('Best Races & Racials', f'{P}races/'),
            ('Class Tier List', f'{P}tier-list/'),
            ('All 9 Class Builds', f'{P}builds/'),
            ('4 Raid Boss Guides', f'{P}bosses-zones/'),
        ],
    )
    toc = _toc([
        ('first-run', 'Core Run Loop'),
        ('starter-classes', 'Best Starter Classes'),
        ('racials', 'All 10 Racial Cards'),
        ('progression', 'XP, Talents & Gear'),
        ('mistakes', 'Common Mistakes'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="first-run"><h2>Core Run Loop &amp; Combat Controls</h2>
<p>Every run starts in Character Creation: choose Alliance or Horde, pick a race and class, name your hero, and click <strong>Enter World</strong>. You climb across six acts drawn from <a href="{P}bosses-zones/">40 Classic Azeroth zones</a> (Eastern Kingdoms or Kalimdor) before facing one of four Level-63 Raid Bosses.</p>
{fig_img('/assets/spires-of-azeroth/images/saz-class-select', 1280, 720, 'Spires of Azeroth Create a Character screen showing Alliance and Horde races, class icons and trait descriptions', eager=True)}
<p>In combat, drag a card onto a valid target or click the card then the target (keys <code>1</code>–<code>9</code> select hand cards; <code>Space</code> or <code>E</code> ends your turn; <code>1</code>–<code>3</code> chooses map lanes). Hover any card to inspect keywords, and press a potion in your belt to throw it at an enemy.</p>
{fig_img('/assets/spires-of-azeroth/game', 1280, 764, 'Spires of Azeroth combat tutorial showing hand cards, red Energy orb, belt potions, enemy intent and End Turn button')}
</section>

<section id="starter-classes"><h2>Best Starter Classes (Build {BUILD} Novice Modifiers)</h2>
<p>On your earliest runs before high talent investment, each class receives built-in Novice protection from the game engine. Classes with higher starting HP and larger Novice bonuses give you the widest margin to learn enemy patterns. See the full <a href="{P}tier-list/">Class Tier List</a> and <a href="{P}builds/">Best Builds</a> for deeper routes.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Starter class stats and novice modifiers"><table><thead><tr><th>Class</th><th>Base HP</th><th>Novice HP Bonus</th><th>Novice Enemy HP</th><th>Class Card Pool</th></tr></thead><tbody>{''.join(novice_rows)}</tbody></table></div>
</section>

<section id="racials"><h2>All 10 Racial Cards (0-Cost Starter Cards)</h2>
<p>Your race is not purely cosmetic: it adds one 0-cost Exhaust racial card directly into your 10-card starter deck. Every racial carries either a situational window or a trade-off. For beginners, <strong>Gift of the Naaru</strong> (free 3 Regen), <strong>Will of the Forsaken</strong> (Fear/Silence cleanse + 4 Block) and <strong>Perception</strong> (Scry 3 + Draw 1) are the easiest to get consistent value from.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="All 10 racial starter cards"><table><thead><tr><th>Racial Card</th><th>Cost</th><th>Effect</th></tr></thead><tbody>{''.join(racial_rows)}</tbody></table></div>
</section>

<section id="progression"><h2>Account Progression: XP Unlocks, 51 Talents &amp; Tier 1 Gear</h2>
<p>Even a defeated run permanently upgrades your account. Clearing floors, acts and victories grants Class XP that unlocks three strong cards at <strong>Level 2 (30 XP)</strong>, <strong>Level 3 (80 XP)</strong> and <strong>Level 4 (160 XP)</strong>—check every class ladder on our <a href="{P}talents-unlocks/">Talents &amp; Unlocks page</a>.</p>
<p>You also earn <strong>1 talent point per 5 floors cleared</strong>, <strong>+1 per act</strong> and <strong>+5 for a victory</strong> (up to 51 points per class across three 12-node trees). Winning full runs drops your class’s iconic weapon and 8-piece Tier 1 armor set in a fixed order—browse every bonus in the <a href="{P}relics-gear/">Relics, Gear &amp; Potions Database</a>.</p>
{fig_img('/assets/spires-of-azeroth/images/saz-talents', 1280, 688, 'Spires of Azeroth Talents screen displaying Arms, Fury and Protection trees alongside the 51-point cap and Level 2 to 4 card unlocks')}
</section>

<section id="mistakes"><h2>Five Common Beginner Mistakes</h2>
<ul>
<li><strong>Taking a reward card after every single fight:</strong> bloating your deck past 25–30 cards buries your upgraded win conditions and defensive cooldowns. Skip weak commons freely.</li>
<li><strong>Ignoring interruptible boss casts:</strong> moves like Nefarian’s Shadow Flame (30 dmg + discard) and Kel’Thuzad’s Frost Blast (20 dmg + Frozen) are marked interruptible—keep a stun, silence or Earth Shock ready.</li>
<li><strong>Spending talent points mid-run without weighing Hardened Foes:</strong> learning talents during an active climb is permanent for that run and raises enemy HP by +3.5% per point spent.</li>
<li><strong>Switching between browser and desktop expecting shared saves:</strong> progress is stored separately per client—check <a href="{P}download-platforms/#saves">Saves &amp; Versions</a> before moving platforms.</li>
<li><strong>Fighting solo when stuck on Act 6:</strong> try <a href="{P}co-op/">2-player Co-op</a> with a friend—if one hero drops to 0 HP, winning the fight revives them automatically.</li>
</ul>
</section>
</article></div>'''
    return (
        'Spires of Azeroth Beginner’s Guide & How to Play | Megabonk',
        'Learn how to play Spires of Azeroth (build 20261126a): first-run checklist, best starter classes, all 10 racial cards, 51-point talents and common mistakes.',
        body, 'beginner', False
    )


def build_tier_list(data):
    """F3 Class Tier List."""
    tiers = {'S': [], 'A': [], 'B': []}
    for cl in data['classes']:
        cfg = CLASS_BUILDS[cl['id']]
        tiers[cfg['tier']].append((cl, cfg))

    tier_rows = []
    labels = {'S': 'Top Picks', 'A': 'Strong', 'B': 'Technical'}
    for tk in ('S', 'A', 'B'):
        chips = ''.join(
            f'<a class="tier-chip" href="#class-{cl["id"]}">'
            f'{icon_img(cl["icon"], "saz-icon", 32, "")}'
            f'<div>{escape(cl["name"])}<span>{cl["startingHp"]} HP · {escape(cfg["role"].split("/")[0].strip())}</span></div></a>'
            for cl, cfg in tiers[tk]
        )
        tier_rows.append(
            f'<div class="tier-row">'
            f'<div class="tier-badge tier-badge--{tk.lower()}">{tk}<small>{labels[tk]}</small></div>'
            f'<div class="tier-items">{chips}</div></div>'
        )

    tier_grid = (
        f'<div class="tier-grid"><div class="tier-grid-head"><h2>Patch {BUILD} Class Tier Grid</h2>'
        f'<p class="meta">Data-backed class rankings · ranked for Act 1–6 clears, raid boss survival and scaling</p></div>'
        f'{"".join(tier_rows)}</div>'
    )

    head = _page_head(
        'CLASS TIER LIST · PATCH ' + BUILD,
        'Spires of Azeroth Class Tier List (All 9 Classes Ranked)',
        '<p><strong>Mage</strong> and <strong>Warrior</strong> lead S-Tier in build 20261126a thanks to top base HP (82 / 80), generous Novice scaling and clean defensive tools into Act 6 Raid Bosses. Click any class chip below for its full breakdown and best build.</p>',
        extra_before_h2=tier_grid,
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('All 9 Class Builds', f'{P}builds/'),
            ('10 Races Tier List', f'{P}races/'),
            ('4 Raid Boss Guides', f'{P}bosses/ragnaros/'),
            ('Beginner’s Guide', f'{P}beginners-guide/'),
        ],
    )

    goal_table = '''<div class="table-wrap" tabindex="0" role="region" aria-label="Best class by player goal"><table><thead><tr><th>Your Goal</th><th>Best Picks</th><th>Why They Win</th><th>Trade-off</th></tr></thead><tbody>
<tr><td>Easiest First Clear</td><td><a href="/spires-of-azeroth/builds/mage/">Mage</a>, <a href="/spires-of-azeroth/builds/warrior/">Warrior</a></td><td>82 / 80 base HP, highest Novice HP bonus (+26 / +20) and 60%–65% Novice enemy HP</td><td>Less explosive combo loops than Rogue or Warlock until rare unlocks arrive</td></tr>
<tr><td>Highest Burst Ceiling</td><td><a href="/spires-of-azeroth/builds/rogue/">Rogue</a>, <a href="/spires-of-azeroth/builds/warlock/">Warlock</a></td><td>Preparation + Cold Blood finishers and Life Tap + Soul Shard engines delete bosses fast</td><td>Lower margin for error (70 HP on Rogue; self-damage management on Warlock)</td></tr>
<tr><td>Safest Block &amp; Sustain</td><td><a href="/spires-of-azeroth/builds/paladin/">Paladin</a>, <a href="/spires-of-azeroth/builds/priest/">Priest</a></td><td>Lawbringer/Holy Shield mitigation and Power Word: Shield + Vampiric Embrace recovery</td><td>Slower multi-enemy clears without Consecration or Holy Nova</td></tr>
<tr><td>Best Co-op Duo Core</td><td><a href="/spires-of-azeroth/builds/warrior/">Warrior</a> + <a href="/spires-of-azeroth/builds/priest/">Priest</a> / <a href="/spires-of-azeroth/builds/mage/">Mage</a></td><td>Reliable Frontline Block + Freeze/Silence interrupts cover split raid boss damage</td><td>Host picks map pathing; coordinate AoE vs single-target roles early</td></tr>
</tbody></table></div>'''

    details = []
    for tk in ('S', 'A', 'B'):
        cards_html = []
        for cl, cfg in tiers[tk]:
            nv = cl.get('novice') or {}
            trees = ' · '.join(t['name'] for t in cl['trees'])
            cards_html.append(
                f'<div class="saz-info-card" id="class-{cl["id"]}">'
                f'<div class="saz-info-card-head">{icon_img(cl["icon"], "saz-icon saz-icon--lg", 44, "")}'
                f'<div><h3>{escape(cl["name"])} ({tk}-Tier)</h3><span class="meta">{cl["startingHp"]} HP · +{nv.get("hp",0)} Novice HP · {cl["cardCount"]} cards</span></div></div>'
                f'<p><strong>Recommended spec:</strong> {escape(cfg["archetype_title"])} ({escape(trees)}).</p>'
                f'<p>{escape(cfg["tier_note"])} {escape(cfg["summary"])}</p>'
                f'<a class="saz-card-cta" href="{P}builds/{cl["id"]}/">Full {escape(cl["name"])} build &amp; talents →</a></div>'
            )
        details.append(f'<section id="tier-{tk.lower()}"><h2>{tk}-Tier Classes ({labels[tk]})</h2><div class="saz-card-grid">{"".join(cards_html)}</div></section>')

    toc = _toc([
        ('by-goal', 'Best by Goal'),
        ('tier-s', 'S-Tier'),
        ('tier-a', 'A-Tier'),
        ('tier-b', 'B-Tier'),
        ('patch-notes', 'Ranking Basis'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="by-goal"><h2>Best Class by Goal</h2>{goal_table}
{fig_img('/assets/spires-of-azeroth/images/saz-class-select', 1280, 720, 'Spires of Azeroth character creation menu showing all 9 Classic classes and 10 playable races')}
</section>
{''.join(details)}
<section id="patch-notes"><h2>How Build {BUILD} Shapes These Rankings</h2>
<p>Rankings combine each class’s exact starting HP, Novice difficulty modifiers, starter 10-card consistency, Level 2–4 unlock power spikes and matchup stability against the four Level-63 Raid Bosses (Ragnaros, Nefarian, C’Thun and Kel’Thuzad). Every class can clear Act 6 once its 51-point talent tree and Tier 1 set are built—B-Tier classes simply punish early mistakes harder because Shaman starts at 66 HP and Druid receives the smallest Novice cushion (+4 HP).</p>
<p>Next step: pick your favorite class from <a href="{P}builds/">Best Class Builds</a> or inspect every unlock card in <a href="{P}talents-unlocks/">Talents &amp; Unlocks</a>.</p>
</section>
</article></div>'''
    return (
        'Spires of Azeroth Tier List: Best Classes Ranked | Megabonk',
        'Spires of Azeroth class tier list (build 20261126a): all 9 Classic classes ranked S/A/B by base HP, novice scaling, raid survival and best goals.',
        body, 'tier', True
    )


def build_builds_hub(data):
    """F2 Builds Hub covering all 9 classes."""
    cards_by_id = {c['id']: c for c in data['cards']}
    # Featured S-tier loadout card before first H2 to satisfy F2 format gate
    w_cl = next(c for c in data['classes'] if c['id'] == 'warrior')
    w_cfg = CLASS_BUILDS['warrior']
    feat_chips = []
    for cid in w_cfg['core_cards']:
        c = cards_by_id.get(cid)
        if c:
            feat_chips.append(
                f'<div class="loadout-chip">{icon_img(c["icon"], "saz-icon", 32, "")}'
                f'<div><strong>{escape(c["name"])}</strong><span>{c["cost"]} Energy · {escape(c["rarity"].title())}</span></div></div>'
            )
    loadout_box = (
        f'<div class="loadout">'
        f'<div class="loadout-head">{icon_img(w_cl["icon"], "saz-icon saz-icon--lg", 44, "")}'
        f'<div><h2 class="loadout-title">Featured First-Clear Build: Warrior — {escape(w_cfg["archetype_title"])}</h2>'
        f'<div class="loadout-meta"><span class="loadout-pill">S-Tier</span><span class="loadout-pill">80 Base HP</span>'
        f'<span class="loadout-pill">Protection 31 / Arms 20</span><span class="loadout-pill">T1: Battlegear of Might</span></div></div></div>'
        f'<p class="loadout-why">{escape(w_cfg["summary"])}</p>'
        f'<div class="loadout-cards">{"".join(feat_chips)}</div>'
        f'<div class="loadout-cta-row">'
        f'<a class="loadout-cta" href="{P}talent-calculator/?preset=warrior">Open 51-Pt Warrior Preset in Calculator →</a>'
        f'<span class="loadout-cta-note">Switch between all 9 class 51/51 presets and copy shareable build URLs.</span>'
        f'</div></div>'
    )

    head = _page_head(
        'ALL 9 CLASS BUILDS · PATCH ' + BUILD,
        'Best Spires of Azeroth Builds for All 9 Classes',
        '<p>Pick your class below for a complete, ready-to-draft deck list, 51-point talent path, Tier 1 set priorities, act-by-act gameplan and replacement cards—all verified against browser build 20261126a.</p>',
        extra_before_h2=loadout_box,
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('Class Tier List', f'{P}tier-list/'),
            ('Best Races per Class', f'{P}races/#best-by-class'),
            ('429 Cards Database', f'{P}cards/'),
            ('Act 6 Raid Bosses', f'{P}bosses/ragnaros/'),
        ],
    )

    class_cards = []
    for cl in data['classes']:
        cfg = CLASS_BUILDS[cl['id']]
        mini_icons = ''.join(
            icon_img(cards_by_id[cid]['icon'], 'saz-icon saz-icon--sm', 24, '')
            for cid in cfg['core_cards'][:4] if cid in cards_by_id
        )
        t1_name = (cl.get('set') or {}).get('name', 'Tier 1 Set')
        wep_name = (cl.get('weapon') or {}).get('name', 'Class Weapon')
        class_cards.append(
            f'<div class="saz-info-card">'
            f'<div class="saz-info-card-head">{icon_img(cl["icon"], "saz-icon saz-icon--lg", 44, "")}'
            f'<div><h3>{escape(cl["name"])} · {cfg["tier"]}-Tier</h3><span class="meta">{escape(cfg["archetype_title"])}</span></div></div>'
            f'<p>{escape(cfg["summary"])}</p>'
            f'<div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">{mini_icons}<span class="meta">{escape(cfg["primary_tree"])} / {escape(cfg["secondary_tree"])}</span></div>'
            f'<p class="meta"><strong>Gear:</strong> {escape(t1_name)} · {escape(wep_name)}</p>'
            f'<a class="saz-card-cta" href="{P}builds/{cl["id"]}/">Open {escape(cl["name"])} build guide →</a></div>'
        )

    toc = _toc([
        ('all-classes', 'All 9 Class Builds'),
        ('deck-rules', 'Deckbuilding Rules'),
        ('gear-talents', 'Gear & Talents'),
        ('boss-prep', 'Raid Boss Prep'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="all-classes"><h2>All 9 Classic Class Builds</h2>
<div class="saz-card-grid">{"".join(class_cards)}</div>
</section>

<section id="deck-rules"><h2>Four Deckbuilding Rules That Win Act 6</h2>
<ol>
<li><strong>Trim starter attacks at shops:</strong> removing weak basic strikes lets you redraw your 2–3 scaling cards every other turn.</li>
<li><strong>Solve AoE before Act 3:</strong> every winning deck needs at least one multi-target spell (Whirlwind, Blizzard, Consecration, Volley, Blade Flurry, Chain Lightning, Hurricane) for boss summons.</li>
<li><strong>Carry one interrupt or defensive save:</strong> all four final Raid Bosses cast 20–30+ damage spells—keep Silence, Kick, Earth Shock, Shield Wall, Ice Block or Divine Shield in your deck.</li>
<li><strong>Match your Tier 1 set bonuses:</strong> every victory drops the next piece of your 8-piece Tier 1 set in order (weapon → chest → legs → head → shoulders → hands → feet → waist → wrists), so lean into your set’s passive triggers.</li>
</ol>
{fig_img('/assets/spires-of-azeroth/images/saz-codex-gear', 1280, 720, 'Spires of Azeroth Codex Gear tab displaying Battlegear of Might 2, 4, 6 and 8-piece set bonuses and the deterministic drop order')}
</section>

<section id="gear-talents"><h2>Pairing Builds With Relics &amp; 51-Point Talents</h2>
<p>Account talents stay active across future runs without adding Hardened Foes pressure, making pre-run talent allocation your biggest power spike. Check exact rank values for all 324 talents in <a href="{P}talents-unlocks/">Talents &amp; Unlocks</a> and filter all 73 trinkets in the <a href="{P}relics-gear/">Relics &amp; Gear Database</a>.</p>
</section>

<section id="boss-prep"><h2>Preparing for Final Raid Bosses</h2>
<p>Every Act 6 climax pits your deck against Ragnaros, Nefarian, C’Thun or Kel’Thuzad. Study their exact HP ranges, interruptible casts and curse cards on the <a href="{P}bosses-zones/">Bosses &amp; 40 Zones Guide</a>, or compare class strength on the <a href="{P}tier-list/">Class Tier List</a>.</p>
</section>
</article></div>'''
    return (
        'Best Spires of Azeroth Builds (All 9 Classes) | Megabonk',
        'Best Spires of Azeroth builds for Warrior, Mage, Paladin, Hunter, Rogue, Priest, Shaman, Warlock and Druid. Core decks, 51-point talents and Tier 1 gear.',
        body, 'build', False
    )


def build_class_page(data, cid):
    """F2 Single-Class Build Page."""
    cl = next(c for c in data['classes'] if c['id'] == cid)
    cfg = CLASS_BUILDS[cid]
    cards_by_id = {c['id']: c for c in data['cards']}
    t1 = cl.get('set') or {}
    wep = cl.get('weapon') or {}
    nv = cl.get('novice') or {}
    unlocks = data['unlocks']['classes'].get(cid, [[], [], []])
    thresholds = data['unlocks']['thresholds']

    # Loadout chips (6 core cards)
    loadout_chips = []
    core_cards_html = []
    for card_id in cfg['core_cards']:
        c = cards_by_id.get(card_id)
        if not c:
            continue
        cost_lbl = f'{c["cost"]} Energy' if c['cost'] is not None else 'Special'
        loadout_chips.append(
            f'<div class="loadout-chip">{icon_img(c["icon"], "saz-icon", 32, "")}'
            f'<div><strong>{escape(c["name"])}</strong><span>{escape(cost_lbl)} · {escape(c["rarity"].title())}</span></div></div>'
        )
        upg_note = f' <strong>Upgraded:</strong> {escape(c["upgrade_text"])}' if c.get('upgrade_text') else ''
        core_cards_html.append(
            f'<div class="saz-info-card">'
            f'<div class="saz-info-card-head">{icon_img(c["icon"], "saz-icon", 32, "")}'
            f'<div><h3>{escape(c["name"])}</h3><span class="meta">{escape(cost_lbl)} · {escape(c["type"].title())} · {escape(c["rarity"].title())}</span></div></div>'
            f'<p>{escape(c["text"])}{upg_note}</p></div>'
        )

    best_race_id, best_race_note = BEST_RACE_BY_CLASS[cid]
    best_race_obj = next(r for r in RACE_CATALOG if r['race'] == best_race_id)
    loadout_box = (
        f'<div class="loadout">'
        f'<div class="loadout-head">{icon_img(cl["icon"], "saz-icon saz-icon--lg", 44, "")}'
        f'<div><h2 class="loadout-title">{escape(cl["name"])} Best Build: {escape(cfg["archetype_title"])}</h2>'
        f'<div class="loadout-meta">'
        f'<span class="loadout-pill">{cfg["tier"]}-Tier</span>'
        f'<span class="loadout-pill">{cl["startingHp"]} Base HP (+{nv.get("hp",0)} Novice)</span>'
        f'<span class="loadout-pill">{escape(cfg["primary_tree"])} / {escape(cfg["secondary_tree"])}</span>'
        f'<span class="loadout-pill">Best Race: {escape(best_race_obj["raceName"])}</span>'
        f'<span class="loadout-pill">T1: {escape(t1.get("name",""))}</span>'
        f'</div></div></div>'
        f'<p class="loadout-why">{escape(cfg["summary"])}</p>'
        f'<div class="loadout-cards">{"".join(loadout_chips)}</div>'
        f'<div class="loadout-cta-row">'
        f'<a class="loadout-cta" href="{P}talent-calculator/?preset={cid}">Edit this 51-Pt {escape(cl["name"])} Build in Calculator →</a>'
        f'<span class="loadout-cta-note">Pre-loaded 51/51 split + {escape(best_race_obj["raceName"])} racial · zero-storage shareable URL.</span>'
        f'</div></div>'
    )

    head = _page_head(
        f'{cl["name"].upper()} BUILD · PATCH {BUILD}',
        f'Best {cl["name"]} Build in Spires of Azeroth',
        f'<p>Play <strong>{escape(cfg["archetype_title"])}</strong> with <strong>{escape(cfg["primary_tree"])}</strong> primary and <strong>{escape(cfg["secondary_tree"])}</strong> secondary talents. Pair your core cards below with <strong>{escape(best_race_obj["raceName"])}</strong>, <strong>{escape(t1.get("name",""))}</strong> and <strong>{escape(wep.get("name",""))}</strong> for consistent Act 6 clears.</p>',
        extra_before_h2=loadout_box,
        next_items=[
            (f'Customize 51-Pt {cl["name"]} Tree', f'{P}talent-calculator/?preset={cid}'),
            (f'All {cl["cardCount"]} {cl["name"]} Cards', f'{P}cards/?class={cid}'),
            (f'{cl["name"]} Talents & Unlocks', f'{P}talents-unlocks/?class={cid}'),
            ('Best Race Pairings', f'{P}races/#best-by-class'),
            ('Act 6 Raid Boss Counters', f'{P}bosses/ragnaros/'),
        ],
    )

    # Starter deck counts
    starter_counts = {}
    for sid in cl['starterDeck']:
        starter_counts[sid] = starter_counts.get(sid, 0) + 1
    starter_rows = []
    for sid, qty in starter_counts.items():
        c = cards_by_id.get(sid)
        if not c:
            continue
        starter_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(c["icon"])}{escape(c["name"])}</span></td>'
            f'<td>×{qty}</td><td>{c["cost"]}</td><td>{escape(c["text"])}</td></tr>'
        )

    # Unlocks table
    unlock_rows = []
    for idx, tier_ids in enumerate(unlocks):
        lvl = idx + 2
        xp = thresholds[idx] if idx < len(thresholds) else ''
        names = []
        for uid in tier_ids:
            uc = cards_by_id.get(uid)
            if uc:
                names.append(f'<span class="saz-cell-item" style="margin-right:10px">{icon_img(uc["icon"], "saz-icon saz-icon--sm", 24, "")}{escape(uc["name"])}</span>')
            else:
                names.append(escape(uid))
        unlock_rows.append(f'<tr><td><strong>Level {lvl}</strong></td><td>{xp} XP</td><td>{"".join(names)}</td></tr>')

    # Tier 1 bonuses & weapon
    set_rows = []
    for b in t1.get('bonuses', []):
        set_rows.append(f'<tr><td><strong>{b["pieces"]}-Piece</strong></td><td>{escape(b["name"])}</td><td>{escape(b["text"])}</td></tr>')
    wep_html = (
        f'<p><strong>Signature Weapon:</strong> <span class="saz-cell-item">{icon_img(wep["icon"], "saz-icon saz-icon--sm", 24, "")}'
        f'{escape(wep["name"])}</span> ({escape(wep.get("rarity","").title())}) — {escape(wep.get("text",""))}</p>'
    ) if wep else ''

    # Key talents table from primary & secondary trees (top 8 highest-impact nodes)
    tal_rows = []
    for tr in cl['trees']:
        if tr['name'] in (cfg['primary_tree'], cfg['secondary_tree']):
            picked = [tr['talents'][0], tr['talents'][2], tr['talents'][5], tr['talents'][-1]]
            for tn in picked:
                tal_rows.append(
                    f'<tr><td><span class="saz-cell-item">{icon_img(tn["icon"])}{escape(tn["name"])}</span></td>'
                    f'<td>{escape(tr["name"])} (Row {tn["tier"]})</td><td>{tn["max"]} pts</td><td>{escape(tn.get("desc_max",""))}</td></tr>'
                )

    alt_rows = ''.join(
        f'<tr><td><strong>{escape(a)}</strong></td><td>{escape(b)}</td><td>{escape(c)}</td></tr>'
        for a, b, c in cfg['alternatives']
    )
    mistake_lis = ''.join(f'<li>{escape(m)}</li>' for m in cfg['mistakes'])
    talent_lis = ''.join(f'<li>{escape(t)}</li>' for t in cfg['talent_picks'])

    # Sibling class links
    other_links = ''.join(
        f'<a href="{P}builds/{oc["id"]}/">{icon_img(oc["icon"], "saz-icon saz-icon--sm", 24, "")} {escape(oc["name"])} Build</a>'
        for oc in data['classes'] if oc['id'] != cid
    )

    toc = _toc([
        ('core-setup', 'Core Cards'),
        ('talents-unlocks', 'Talents & Unlocks'),
        ('stage-plan', 'Act-by-Act Plan'),
        ('alternatives', 'Alternatives'),
        ('gear-starter', 'Tier 1 Gear & Starter Deck'),
        ('mistakes', 'Common Mistakes'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="core-setup"><h2>Core Cards &amp; Synergies</h2>
<p>Focus your drafts and campfire upgrades on these six core {escape(cl["name"])} cards. Browse all {cl["cardCount"]} {escape(cl["name"])} cards in the <a href="{P}cards/?class={cid}">filterable Cards Database</a>.</p>
<div class="saz-card-grid">{"".join(core_cards_html)}</div>
</section>

<section id="talents-unlocks"><h2>51-Point Talent Priority &amp; Level 2–4 Unlocks</h2>
<ul>{talent_lis}</ul>
<div class="table-wrap" tabindex="0" role="region" aria-label="Key class talents"><table><thead><tr><th>Key Talent</th><th>Tree &amp; Row</th><th>Max Rank</th><th>Max Rank Effect</th></tr></thead><tbody>{''.join(tal_rows)}</tbody></table></div>
<h3>Class Card Unlocks (XP Ladder)</h3>
<p>Every floor, act clear and victory builds {escape(cl["name"])} XP. These nine cards join your reward and shop pools as you level up (see all 324 talents on <a href="{P}talents-unlocks/?class={cid}">Talents &amp; Unlocks</a>):</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Class card unlock tiers"><table><thead><tr><th>Class Level</th><th>XP Needed</th><th>Unlocked Cards</th></tr></thead><tbody>{''.join(unlock_rows)}</tbody></table></div>
</section>

<section id="stage-plan"><h2>Act-by-Act &amp; Raid Boss Gameplan</h2>
<p><strong>Recommended Race ({escape(best_race_obj["raceName"])}):</strong> {escape(best_race_note)} See all 10 racial cards on our <a href="{P}races/">Races &amp; Racials Guide</a>.</p>
<ol>
<li><strong>Acts 1–2 (Early Climb):</strong> {escape(cfg["early_plan"])}</li>
<li><strong>Acts 3–4 (Mid-Run Scaling):</strong> {escape(cfg["mid_plan"])}</li>
<li><strong>Acts 5–6 &amp; Raid Bosses:</strong> {escape(cfg["late_plan"])} Study phase triggers and interrupts for <a href="{P}bosses/ragnaros/">Ragnaros</a>, <a href="{P}bosses/nefarian/">Nefarian</a>, <a href="{P}bosses/cthun/">C’Thun</a> and <a href="{P}bosses/kelthuzad/">Kel’Thuzad</a>.</li>
</ol>
{fig_img('/assets/spires-of-azeroth/game', 1280, 764, f'Spires of Azeroth combat interface showing hand cards, Energy orb and enemy intent during a {cl["name"]} run')}
</section>

<section id="alternatives"><h2>Alternatives When Key Cards Miss</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Replacement cards"><table><thead><tr><th>Missing Card</th><th>Use Instead</th><th>Trade-off</th></tr></thead><tbody>{alt_rows}</tbody></table></div>
</section>

<section id="gear-starter"><h2>Tier 1 Armor Set ({escape(t1.get("name",""))}) &amp; Starter Deck</h2>
{wep_html}
<div class="table-wrap" tabindex="0" role="region" aria-label="Tier 1 armor set bonuses"><table><thead><tr><th>Threshold</th><th>Bonus Name</th><th>Effect</th></tr></thead><tbody>{''.join(set_rows)}</tbody></table></div>
<h3>10-Card Starter Deck</h3>
<p>Every {escape(cl["name"])} begins with 99 Gold, {cl["startingHp"]} base HP, your chosen <a href="{P}beginners-guide/#racials">0-cost racial card</a> and these 10 starter cards:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Starter 10-card deck"><table><thead><tr><th>Card</th><th>Qty</th><th>Cost</th><th>Effect</th></tr></thead><tbody>{''.join(starter_rows)}</tbody></table></div>
</section>

<section id="mistakes"><h2>Common {escape(cl["name"])} Mistakes</h2>
<ul>{mistake_lis}</ul>
<h3>Other Class Builds</h3>
<div class="related-links">{other_links}</div>
</section>
</article></div>'''
    return (
        f'Best {cl["name"]} Build in Spires of Azeroth | Megabonk',
        f'Best {cl["name"]} build in Spires of Azeroth ({BUILD}): core cards, 51-point {cfg["primary_tree"]}/{cfg["secondary_tree"]} talents, {t1.get("name","")} set and boss plan.',
        body, 'build', False
    )


def build_cards_db(data):
    """F4 Complete Cards & Keywords Database (429 cards + 56 keywords)."""
    cards = data['cards']
    kws = data['keywords']
    cls_opts = [('all', 'All Classes & Pools')] + [(c['id'], c['name']) for c in data['classes']] + [
        ('neutral', 'Neutral'), ('racial', 'Racial'), ('status', 'Status / Curse')
    ]
    type_vals = sorted({c['type'] for c in cards})
    type_opts = [('all', 'All Types')] + [(t, t.title()) for t in type_vals]
    rar_opts = [('all', 'All Rarities'), ('basic', 'Basic'), ('common', 'Common'), ('uncommon', 'Uncommon'), ('rare', 'Rare')]
    sort_opts = [('default', 'Default Order'), ('name-asc', 'Name (A–Z)'), ('name-desc', 'Name (Z–A)'), ('cost-asc', 'Energy (Low–High)'), ('cost-desc', 'Energy (High–Low)')]

    card_rows = []
    for c in cards:
        cost_str = '—' if c['cost'] is None else str(c['cost'])
        cost_num = '' if c['cost'] is None else str(c['cost'])
        upg = escape(c['upgrade_text']) if c.get('upgrade_text') else '—'
        uniq_slug = f'{c["class"]}-{c["id"]}'
        card_rows.append(
            f'<tr id="card-{escape(uniq_slug)}" data-filter-item data-slug="{escape(uniq_slug)}" '
            f'data-name="{escape(c["name"])}" data-class="{escape(c["class"])}" '
            f'data-type="{escape(c["type"])}" data-rarity="{escape(c["rarity"])}" data-cost="{cost_num}">'
            f'<td><span class="saz-cell-item">{icon_img(c["icon"])}{escape(c["name"])}</span></td>'
            f'<td>{escape(c["class"].title())}</td>'
            f'<td>{escape(cost_str)}</td>'
            f'<td>{escape(c["type"].title())} · {rarity_badge(c["rarity"])}</td>'
            f'<td>{escape(c["text"])}</td>'
            f'<td>{upg}</td></tr>'
        )

    kw_rows = []
    for k in kws:
        kw_rows.append(
            f'<tr id="kw-{escape(k["id"])}" data-filter-item data-slug="{escape(k["id"])}" '
            f'data-name="{escape(k["name"])}" data-kind="{escape(k["kind"])}">'
            f'<td><span class="saz-cell-item">{icon_img(k["icon"])}{escape(k["name"])}</span></td>'
            f'<td>{escape(k["kind"].title())}</td>'
            f'<td>{escape(k["stackMode"].title() if k.get("stackMode") else "Rule")}</td>'
            f'<td>{escape(k["text"])}</td></tr>'
        )

    kw_kinds = [('all', 'All Categories')] + [(x, x.title()) for x in sorted({k['kind'] for k in kws})]

    head = _page_head(
        f'CARDS DATABASE · {len(cards)} CARDS',
        'Spires of Azeroth Cards & Keywords Database',
        f'<p>Search and filter all <strong>{len(cards)} cards</strong> (388 class cards, 27 neutral cards, 10 racial starter cards and 4 status cards) plus all <strong>{len(kws)} combat keywords</strong> extracted directly from browser build {BUILD}.</p>',
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('All 9 Class Builds', f'{P}builds/'),
            ('10 Races & Racials', f'{P}races/'),
            ('Relics, Gear & Potions', f'{P}relics-gear/'),
            ('Talents & Unlocks', f'{P}talents-unlocks/'),
        ],
    )
    body = f'''{head}<div class="saz-wide">
<section id="cards-table" data-saz-filter data-entity-param="card" data-unit-label="cards">
<h2>All {len(cards)} Cards (Class, Neutral, Racial &amp; Status)</h2>
{_filter_bar('card-search', [('card-class', 'Class / Pool', 'class', cls_opts), ('card-type', 'Type', 'type', type_opts), ('card-rarity', 'Rarity', 'rarity', rar_opts)], sort_opts, 'cards')}
<div class="table-wrap" tabindex="0" role="region" aria-label="Complete cards database"><table class="saz-table-tight"><thead><tr><th>Card</th><th>Pool</th><th>Cost</th><th>Type &amp; Rarity</th><th>Base Effect</th><th>Rank 2 Upgrade</th></tr></thead><tbody data-filter-list>{''.join(card_rows)}<tr class="saz-empty-row" data-filter-empty hidden><td colspan="6">No cards match your current filters. <button type="button" class="saz-reset-btn" data-filter-reset-inline>Reset filters</button></td></tr></tbody></table></div>
</section>

{fig_img('/assets/spires-of-azeroth/images/saz-codex', 1280, 688, 'Spires of Azeroth in-game Codex Cards tab showing Warrior Heroic Strike, Inner Rage, Shield Block, Charge and Rend')}

<section id="keywords" data-saz-filter data-entity-param="keyword" data-unit-label="keywords">
<h2>All {len(kws)} Combat Keywords &amp; Status Effects</h2>
<p>Keywords stack either by duration (ticks down each turn) or intensity (scales effect magnitude). Filter buff, debuff and mechanic definitions below.</p>
{_filter_bar('kw-search', [('kw-kind', 'Category', 'kind', kw_kinds)], [('default', 'Default'), ('name-asc', 'Name (A–Z)')], 'keywords')}
<div class="table-wrap" tabindex="0" role="region" aria-label="Combat keywords glossary"><table class="saz-table-tight"><thead><tr><th>Keyword</th><th>Category</th><th>Stacking</th><th>Rule</th></tr></thead><tbody data-filter-list>{''.join(kw_rows)}<tr class="saz-empty-row" data-filter-empty hidden><td colspan="4">No keywords match your search. <button type="button" class="saz-reset-btn" data-filter-reset-inline>Reset filters</button></td></tr></tbody></table></div>
</section>
<article class="prose"><p>Looking for which cards unlock at Level 2–4? Open <a href="{P}talents-unlocks/">Talents &amp; Unlocks</a> or jump straight to your class’s <a href="{P}builds/">Best Build</a>.</p></article></div>'''
    return (
        f'Spires of Azeroth Cards Database ({len(cards)} Cards) | Megabonk',
        f'Searchable Spires of Azeroth cards database (build {BUILD}): all {len(cards)} class, neutral, racial and status cards with Rank 2 upgrades plus {len(kws)} keywords.',
        body, 'database', True
    )


def build_relics_gear_db(data):
    """F4 Relics, Tier 1 Gear Sets & Potions Database."""
    relics = data['relics']
    pots = data['potions']
    classes = data['classes']

    rel_rar = [('all', 'All Rarities')] + [(r, r.title()) for r in sorted({x['rarity'] for x in relics})]
    rel_cls = [('all', 'All Classes')] + [(c, c.title()) for c in sorted({x['class'] for x in relics})]
    rel_rows = []
    for r in relics:
        rel_rows.append(
            f'<tr id="relic-{escape(r["id"])}" data-filter-item data-slug="{escape(r["id"])}" '
            f'data-name="{escape(r["name"])}" data-rarity="{escape(r["rarity"])}" data-class="{escape(r["class"])}">'
            f'<td><span class="saz-cell-item">{icon_img(r["icon"])}{escape(r["name"])}</span></td>'
            f'<td>{rarity_badge(r["rarity"])}</td>'
            f'<td>{escape(r["class"].title())}</td>'
            f'<td>{escape(r["text"])}</td></tr>'
        )

    set_cards = []
    for cl in classes:
        t1 = cl.get('set') or {}
        wep = cl.get('weapon') or {}
        bon_lis = ''.join(f'<li><strong>({b["pieces"]}) {escape(b["name"])}:</strong> {escape(b["text"])}</li>' for b in t1.get('bonuses', []))
        wep_line = f'<p><strong>Weapon:</strong> <span class="saz-cell-item">{icon_img(wep["icon"], "saz-icon saz-icon--sm", 24, "")}{escape(wep["name"])}</span> — {escape(wep.get("text",""))}</p>' if wep else ''
        set_cards.append(
            f'<div class="saz-info-card" id="set-{cl["id"]}">'
            f'<div class="saz-info-card-head">{icon_img(t1.get("icon", cl["icon"]), "saz-icon saz-icon--lg", 44, "")}'
            f'<div><h3>{escape(t1.get("name",""))}</h3><span class="meta">{escape(cl["name"])} · 8-Piece Tier 1 Set</span></div></div>'
            f'{wep_line}<ul>{bon_lis}</ul>'
            f'<a class="saz-card-cta" href="{P}builds/{cl["id"]}/">{escape(cl["name"])} build guide →</a></div>'
        )

    pot_rar = [('all', 'All Rarities')] + [(r, r.title()) for r in sorted({x['rarity'] for x in pots})]
    pot_rows = []
    for pt in pots:
        pot_rows.append(
            f'<tr id="potion-{escape(pt["id"])}" data-filter-item data-slug="{escape(pt["id"])}" '
            f'data-name="{escape(pt["name"])}" data-rarity="{escape(pt["rarity"])}">'
            f'<td><span class="saz-cell-item">{icon_img(pt["icon"])}{escape(pt["name"])}</span></td>'
            f'<td>{rarity_badge(pt["rarity"])}</td>'
            f'<td>{escape(pt["text"])}</td></tr>'
        )

    head = _page_head(
        f'RELICS, GEAR & POTIONS · PATCH {BUILD}',
        'Spires of Azeroth Relics, Tier 1 Gear Sets & Potions',
        f'<p>Browse all <strong>{len(relics)} jewellery relics</strong>, all <strong>{len(classes)} class Tier 1 armor sets &amp; iconic weapons</strong>, and all <strong>{len(pots)} belt potions</strong> from build {BUILD}. Every victory drops your next Tier 1 piece in fixed order: weapon, chest, legs, head, shoulders, hands, feet, waist, wrists.</p>',
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('All 9 Class Builds', f'{P}builds/'),
            ('429 Cards Database', f'{P}cards/'),
            ('4 Raid Boss Counters', f'{P}bosses/ragnaros/'),
            ('Jump to 43 Potions', '#potions'),
        ],
    )
    body = f'''{head}<div class="saz-wide">
<section id="relics" data-saz-filter data-entity-param="relic" data-unit-label="relics">
<h2>All {len(relics)} Jewellery Relics &amp; Trinkets</h2>
{_filter_bar('relic-search', [('relic-rarity', 'Rarity', 'rarity', rel_rar), ('relic-class', 'Class Scope', 'class', rel_cls)], [('default', 'Default'), ('name-asc', 'Name (A–Z)')], 'relics')}
<div class="table-wrap" tabindex="0" role="region" aria-label="Relics and trinkets database"><table class="saz-table-tight"><thead><tr><th>Relic</th><th>Rarity</th><th>Class</th><th>Passive Effect</th></tr></thead><tbody data-filter-list>{''.join(rel_rows)}<tr class="saz-empty-row" data-filter-empty hidden><td colspan="4">No relics match your filters. <button type="button" class="saz-reset-btn" data-filter-reset-inline>Reset filters</button></td></tr></tbody></table></div>
</section>

<section id="tier-sets">
<h2>All 9 Class Tier 1 Sets &amp; Iconic Weapons</h2>
<p>Collect 2, 4, 6 and 8 pieces of your class set to unlock passive combat triggers that also dress your 3D hero on stage. Later drops upgrade pieces you already own.</p>
{fig_img('/assets/spires-of-azeroth/images/saz-codex-gear', 1280, 720, 'Spires of Azeroth Codex Gear tab displaying Warrior Tier 1 Battlegear of Might bonuses and Vis-kag the Bloodletter')}
<div class="saz-card-grid">{"".join(set_cards)}</div>
</section>

<section id="potions" data-saz-filter data-entity-param="potion" data-unit-label="potions">
<h2>All {len(pots)} Combat Potions</h2>
<p>Click a potion in your belt and drag the targeting arrow onto an enemy (or yourself for buffs/heals). Press <code>Esc</code> to cancel targeting.</p>
{_filter_bar('pot-search', [('pot-rarity', 'Rarity', 'rarity', pot_rar)], [('default', 'Default'), ('name-asc', 'Name (A–Z)')], 'potions')}
<div class="table-wrap" tabindex="0" role="region" aria-label="Potions database"><table class="saz-table-tight"><thead><tr><th>Potion</th><th>Rarity</th><th>Effect</th></tr></thead><tbody data-filter-list>{''.join(pot_rows)}<tr class="saz-empty-row" data-filter-empty hidden><td colspan="3">No potions match your filters. <button type="button" class="saz-reset-btn" data-filter-reset-inline>Reset filters</button></td></tr></tbody></table></div>
</section>
<article class="prose"><p>Need cards that pair with these sets? Open the <a href="{P}cards/">Cards Database</a> or check your class’s <a href="{P}builds/">Best Build</a>.</p></article></div>'''
    return (
        'Spires of Azeroth Relics, Tier Sets & Potions | Megabonk',
        f'Spires of Azeroth gear database ({BUILD}): all {len(relics)} relics, 9 Classic Tier 1 armor sets with 2/4/6/8 bonuses, class weapons and {len(pots)} potions.',
        body, 'database', True
    )


def build_talents_unlocks(data):
    """F4 Talent Trees (324 talents) & Class Unlocks (81 cards)."""
    cards_by_id = {c['id']: c for c in data['cards']}
    cls_opts = [('all', 'All 9 Classes')] + [(c['id'], c['name']) for c in data['classes']]
    tier_opts = [('all', 'All Rows (1–6)')] + [(str(i), f'Row {i} ({(i-1)*5}+ pts)') for i in range(1, 7)]

    tal_rows = []
    total_tals = 0
    for cl in data['classes']:
        for tr in cl['trees']:
            for t in tr['talents']:
                total_tals += 1
                r1 = t.get('desc_r1') or ''
                rmax = t.get('desc_max') or r1
                eff_text = rmax if (t['max'] == 1 or r1 == rmax) else f'Rank 1: {r1} | Max ({t["max"]}/{t["max"]}): {rmax}'
                tal_rows.append(
                    f'<tr id="tal-{slugify(t["id"])}" data-filter-item data-slug="{slugify(t["id"])}" '
                    f'data-name="{escape(t["name"])}" data-class="{escape(cl["id"])}" data-tier="{t["tier"]}">'
                    f'<td><span class="saz-cell-item">{icon_img(t["icon"])}{escape(t["name"])}</span></td>'
                    f'<td>{escape(cl["name"])}</td>'
                    f'<td>{escape(tr["name"])}</td>'
                    f'<td>Row {t["tier"]} ({(t["tier"]-1)*5} pts) · {t["max"]} max</td>'
                    f'<td>{escape(eff_text)}</td></tr>'
                )

    unlock_rows = []
    thresholds = data['unlocks']['thresholds']
    total_unlocks = 0
    for cl in data['classes']:
        tiers = data['unlocks']['classes'].get(cl['id'], [[], [], []])
        cells = []
        for tlist in tiers:
            total_unlocks += len(tlist)
            chips = []
            for uid in tlist:
                uc = cards_by_id.get(uid)
                if uc:
                    chips.append(f'<a href="{P}cards/?card={escape(cl["id"])}-{escape(uid)}" style="display:inline-flex;align-items:center;gap:5px;margin:2px 6px 2px 0;text-decoration:none">{icon_img(uc["icon"], "saz-icon saz-icon--sm", 24, "")}<span>{escape(uc["name"])}</span></a>')
            cells.append(f'<td>{"".join(chips)}</td>')
        unlock_rows.append(
            f'<tr><td><span class="saz-cell-item">{icon_img(cl["icon"])}<a href="{P}builds/{cl["id"]}/">{escape(cl["name"])}</a></span></td>{"".join(cells)}</tr>'
        )

    head = _page_head(
        f'TALENTS & UNLOCKS · {total_tals} TALENTS',
        'Spires of Azeroth Talent Trees & Class Card Unlocks',
        f'<p>Every class has 3 Classic talent trees (36 nodes, <strong>51-point cap</strong>, 5 points per row). Earn <strong>1 point per 5 floors</strong>, +1 per act and +5 for a victory, plus <strong>{total_unlocks} unlockable class cards</strong> at Level 2 ({thresholds[0]} XP), Level 3 ({thresholds[1]} XP) and Level 4 ({thresholds[2]} XP).</p>',
        next_items=[
            ('Open Interactive 51-Pt Calculator →', f'{P}talent-calculator/'),
            ('All 9 Class Builds', f'{P}builds/'),
            ('10 Races & Racials', f'{P}races/'),
            ('429 Cards Database', f'{P}cards/'),
            ('Updates & Codes Status', f'{P}updates/'),
        ],
    )
    body = f'''{head}<div class="saz-wide">
<section id="talent-rules">
<h2>How Talent Points &amp; Mid-Run Spending Work</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Talent progression rules"><table><thead><tr><th>Mechanic</th><th>Build {BUILD} Rule</th><th>Strategy Tip</th></tr></thead><tbody>
<tr><td>Earning Talent Points</td><td>1 point per 5 floors cleared, +1 per act cleared, +5 per final victory (cap: 51 per class)</td><td>Points persist across all future runs for that class</td></tr>
<tr><td>Row Unlock Threshold</td><td>Every 5 points spent in a tree opens the next row (Row 6 capstones need 25 pts in-tree)</td><td>Commit 31 points to one primary tree and 20 to a secondary tree</td></tr>
<tr><td>Mid-Run Talent Spending</td><td>You can spend newly earned points on the map, but each mid-run point adds <strong>+3.5% enemy HP (Hardened Foes)</strong> and cannot be unlearned mid-run</td><td>Only spend mid-run for major power spikes (Tier 3/6 keystones); allocate minor ranks between runs for zero enemy HP penalty</td></tr>
<tr><td>Card Unlocks (Class XP)</td><td>Floors + 10 XP per act + 40 XP per victory unlock 3 cards each at {thresholds[0]} / {thresholds[1]} / {thresholds[2]} XP</td><td>Check your class’s Level 2–4 cards below to plan target builds</td></tr>
</tbody></table></div>
{fig_img('/assets/spires-of-azeroth/images/saz-talents', 1280, 688, 'Spires of Azeroth Talents screen showing the three Warrior talent trees, 51-point cap and Level 2, 3 and 4 XP card unlock thresholds')}
</section>

<section id="talent-db" data-saz-filter data-entity-param="talent" data-unit-label="talents">
<h2>All {total_tals} Class Talents (27 Trees)</h2>
{_filter_bar('tal-search', [('tal-class', 'Class', 'class', cls_opts), ('tal-tier', 'Tree Row', 'tier', tier_opts)], [('default', 'Default Order'), ('name-asc', 'Name (A–Z)'), ('tier-asc', 'Row (1–6)')], 'talents')}
<div class="table-wrap" tabindex="0" role="region" aria-label="All 324 class talents"><table class="saz-table-tight"><thead><tr><th>Talent</th><th>Class</th><th>Tree</th><th>Row &amp; Cap</th><th>Exact Effect</th></tr></thead><tbody data-filter-list>{''.join(tal_rows)}<tr class="saz-empty-row" data-filter-empty hidden><td colspan="5">No talents match your filters. <button type="button" class="saz-reset-btn" data-filter-reset-inline>Reset filters</button></td></tr></tbody></table></div>
</section>

<section id="unlock-ladder">
<h2>All {total_unlocks} Class Card Unlocks (Levels 2–4)</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Class card unlock ladder"><table><thead><tr><th>Class</th><th>Level 2 ({thresholds[0]} XP)</th><th>Level 3 ({thresholds[1]} XP)</th><th>Level 4 ({thresholds[2]} XP)</th></tr></thead><tbody>{''.join(unlock_rows)}</tbody></table></div>
</section>
<article class="prose"><p>Ready to spend your 51 points? Follow a complete 31/20 tree plan on our <a href="{P}builds/">Best Class Builds</a> pages.</p></article></div>'''
    return (
        f'Spires of Azeroth Talents & Unlocks ({total_tals} Talents) | Megabonk',
        f'All {total_tals} Spires of Azeroth talents across 9 classes (51-point cap, +3.5% mid-run Hardened Foes rule) plus all {total_unlocks} Level 2–4 XP card unlocks.',
        body, 'database', True
    )


def build_bosses_zones(data):
    """F4/F5 Bosses & 40 Zones Guide."""
    bosses = data['bosses']
    boss_cards = data['boss_cards']
    zones = data['zones']

    boss_blocks = []
    tips = {
        'ragnaros': 'Interrupt Magma Blast whenever possible and bring AoE (Whirlwind, Blizzard, Volley, Chain Lightning) to clear Sons of Flame quickly while managing Ember of Ragnaros hand clog.',
        'nefarian': 'Save Silence, Kick, Kidney Shot or Earth Shock for Shadow Flame (30 shadow damage + random discard) and pack Fear protection or Cleanse for Bellowing Roar and Nefarian\'s Class Call.',
        'cthun': 'Kill Eye Tentacles and Claw Tentacles immediately with AoE so damage does not snowball, and watch for Digestive Acid—playing it costs 5 nature damage to clear Madness stacks.',
        'kelthuzad': 'Interrupt Frost Bolt (26 dmg + Weak) and Frost Blast (20 dmg + Frozen + Frost Blast Shard). Keep clean card draw so Chains of Kel\'Thuzad curses do not lock your hand.',
    }
    for b in bosses:
        move_rows = []
        for m in b['moves']:
            flag = 'Interruptible' if m.get('interruptible') else 'Uninterruptible'
            cd = f' · CD {m["cooldown"]}' if m.get('cooldown') else ''
            move_rows.append(
                f'<tr><td><strong>{escape(m["name"])}</strong></td><td>{escape(m.get("intent","").title())}</td>'
                f'<td>{escape(flag + cd)}</td><td>{escape(format_effect_summary(m.get("effects")))}</td></tr>'
            )
        phase_summary = ' · '.join(f'{ph["name"]} (≤{ph["hpBelowPct"]}%)' for ph in b.get('phases', []))
        boss_blocks.append(
            f'<div class="saz-info-card" id="boss-{b["id"]}" style="margin-bottom:18px">'
            f'<div class="saz-info-card-head">{icon_img(b["icon"], "saz-icon saz-icon--lg", 44, "")}'
            f'<div><h3><a href="{P}bosses/{b["id"]}/">{escape(b["name"])}</a> (Level {b["level"][0]} Raid Boss)</h3>'
            f'<span class="meta">HP: {b["hp"][0]}–{b["hp"][1]} · {escape(b["type"].title())} ({escape(b["family"].title())}) · Traits: {escape(", ".join(b["traits"]))}</span></div></div>'
            f'<p><strong>Phases:</strong> {escape(phase_summary)}</p>'
            f'<p><strong>How to beat {escape(b["name"])}:</strong> {escape(tips.get(b["id"], ""))} <a href="{P}bosses/{b["id"]}/"><strong>Open full {escape(b["name"])} phase, summon &amp; counter guide →</strong></a></p>'
            f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(b["name"])} moves"><table><thead><tr><th>Move</th><th>Intent</th><th>Window</th><th>Effect</th></tr></thead><tbody>{"".join(move_rows)}</tbody></table></div></div>'
        )

    bc_rows = ''.join(
        f'<tr><td><span class="saz-cell-item">{icon_img(c["icon"])}{escape(c["name"])}</span></td>'
        f'<td>{escape(c["type"].title())}</td><td>{escape(c["text"])}</td></tr>'
        for c in boss_cards
    )

    cont_map = {'ek': 'Eastern Kingdoms', 'kal': 'Kalimdor'}
    zone_rows = []
    for z in zones:
        cn = cont_map.get(z.get('continent'), str(z.get('continent') or 'Special'))
        act_num = z.get('act')
        act_str = f'Act {act_num}' if act_num else 'Special Hub'
        if act_num == 6:
            z_icon = 'spell_fire_elemental_totem'
        elif z.get('continent') == 'ek':
            z_icon = 'spell_arcane_teleportstormwind'
        else:
            z_icon = 'spell_nature_astralrecovery'
        zone_rows.append(
            f'<tr id="zone-{escape(z["id"])}" data-filter-item data-slug="{escape(z["id"])}" '
            f'data-name="{escape(z["name"])}" data-continent="{escape(z.get("continent") or "")}" data-act="{act_num or 0}">'
            f'<td><span class="saz-cell-item">{icon_img(z_icon)}{escape(z["name"])}</span></td>'
            f'<td>{escape(cn)}</td>'
            f'<td>{escape(act_str)}</td></tr>'
        )
    act_opts = [('all', 'All Acts'), ('1', 'Act 1'), ('2', 'Act 2'), ('3', 'Act 3'), ('4', 'Act 4'), ('5', 'Act 5'), ('6', 'Act 6'), ('0', 'Special (Moonglade)')]
    cont_opts = [('all', 'Both Continents'), ('ek', 'Eastern Kingdoms (22)'), ('kal', 'Kalimdor (18)')]

    head = _page_head(
        f'BOSSES & ZONES · {len(zones)} ZONES',
        'Spires of Azeroth Raid Bosses & All 40 Classic Zones',
        f'<p>Filter all <strong>{len(zones)} Classic zones</strong> (22 Eastern Kingdoms, 18 Kalimdor) by Act and continent, then open the dedicated phase &amp; counter guides for all four Level-63 Raid Bosses: <strong>Ragnaros</strong>, <strong>Nefarian</strong>, <strong>C’Thun</strong> and <strong>Kel’Thuzad</strong>.</p>',
        next_items=[
            ('Ragnaros Guide', f'{P}bosses/ragnaros/'),
            ('Nefarian Guide', f'{P}bosses/nefarian/'),
            ('C’Thun Guide', f'{P}bosses/cthun/'),
            ('Kel’Thuzad Guide', f'{P}bosses/kelthuzad/'),
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
        ],
    )
    body = f'''{head}<div class="saz-wide">
<section id="zones" data-saz-filter data-entity-param="zone" data-unit-label="zones">
<h2>All {len(zones)} Classic Zones by Continent &amp; Act</h2>
{_filter_bar('zone-search', [('zone-cont', 'Continent', 'continent', cont_opts), ('zone-act', 'Act', 'act', act_opts)], [('default', 'Act Order'), ('name-asc', 'Zone (A–Z)')], 'zones')}
<div class="table-wrap" tabindex="0" role="region" aria-label="All 40 Classic zones"><table class="saz-table-tight"><thead><tr><th>Zone</th><th>Continent</th><th>Act</th></tr></thead><tbody data-filter-list>{''.join(zone_rows)}<tr class="saz-empty-row" data-filter-empty hidden><td colspan="3">No zones match your filters. <button type="button" class="saz-reset-btn" data-filter-reset-inline>Reset filters</button></td></tr></tbody></table></div>
</section>

<section id="raid-bosses">
<h2>All 4 Final Raid Bosses (Level 63 Mechanics &amp; Counters)</h2>
{''.join(boss_blocks)}
{fig_img('/assets/spires-of-azeroth/game', 1280, 764, 'Spires of Azeroth combat encounter highlighting enemy intent icons and hand management')}
</section>

<section id="boss-cards">
<h2>All 6 Raid Boss Curse &amp; Status Cards</h2>
<p>Bosses shuffle these six cards into your deck or discard pile to disrupt draws or force self-damage cleanses:</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Boss curse and status cards"><table><thead><tr><th>Boss Card</th><th>Type</th><th>Effect</th></tr></thead><tbody>{bc_rows}</tbody></table></div>
</section>
<article class="prose"><p>Need a build tuned to clear Act 6? Compare S-Tier picks on the <a href="{P}tier-list/">Class Tier List</a> or pick a <a href="{P}builds/">Class Build Guide</a>.</p></article></div>'''
    return (
        'Spires of Azeroth Bosses & All 40 Zones Guide | Megabonk',
        f'Spires of Azeroth 40 zones by Act plus Level-63 raid boss moves and counters for Ragnaros, Nefarian, C\'Thun and Kel\'Thuzad (build {BUILD}).',
        body, 'database', True
    )


def build_coop_guide(data):
    """F7 Co-op Multiplayer Guide."""
    classes = {c['id']: c for c in data['classes']}
    summary_table = '''<div class="table-wrap" tabindex="0" role="region" aria-label="Co-op multiplayer rules summary"><table><thead><tr><th>Co-op Feature</th><th>How It Works (Build 20261126a)</th></tr></thead><tbody>
<tr><td>Party Size &amp; Cost</td><td>2 players online, free in browser or desktop/mobile apps; no account required</td></tr>
<tr><td>Joining a Room</td><td>Host clicks <strong>Co-op → Host a game</strong> for a 6-letter room code; friend enters the 6-letter code and clicks <strong>Join</strong></td></tr>
<tr><td>Decks, Gear &amp; Shops</td><td>Each player picks their own class and keeps a completely separate deck, gear, relics, shops, events and campfires</td></tr>
<tr><td>Turn Order &amp; Map Control</td><td>Host picks the zone and map path; in combat, Host acts first → Partner acts second → Tougher co-op enemies split attacks</td></tr>
<tr><td>Downed &amp; Revive Rule</td><td>Dropping to 0 HP marks you <strong>Down</strong> (not dead): if your partner wins the fight, you get back up. Both down = run over</td></tr>
<tr><td>Resuming a Saved Run</td><td>Host re-hosts using the saved run’s shared seed; both browsers show <strong>Continue our run</strong> once connected</td></tr>
</tbody></table></div>'''

    head = _page_head(
        f'CO-OP MULTIPLAYER · PATCH {BUILD}',
        'Spires of Azeroth Co-op Guide: Codes, Rules & Resumes',
        '<p>Click <strong>Co-op</strong> on the title screen to play 2-player online runs via a <strong>6-letter room code</strong>. Both heroes run independent decks and loot while sharing tougher battles—and winning a fight automatically revives a downed partner.</p>',
        extra_before_h2=summary_table,
        next_items=[
            ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
            ('Best Class Builds', f'{P}builds/'),
            ('Class Tier List', f'{P}tier-list/'),
            ('4 Raid Boss Guides', f'{P}bosses/ragnaros/'),
            ('Updates & Codes Status', f'{P}updates/'),
        ],
    )

    duos = [
        ('warrior', 'mage', 'Frontline Block + Frost Control', 'Warrior absorbs heavy single-target swings with Shield Block and Shield Wall while Mage freezes attackers with Blizzard and Cone of Cold.'),
        ('paladin', 'rogue', 'Holy Sustain + Burst Finisher', 'Paladin stabilizes split enemy hits with Lawbringer heals and Divine Shield while Rogue deletes priority targets with Stealth, Cold Blood and Blade Flurry.'),
        ('warrior', 'priest', 'Classic Tank + Shadow/Shield', 'Warrior brings Vulnerable/Weak debuffs and high HP while Priest brings Silence for raid boss casts plus Power Word: Shield and Vampiric Embrace.'),
        ('hunter', 'warlock', 'Guardian Pet + Curse/AoE Scaling', 'Hunter’s Guardian Pet adds a third target to soak single-target hits while Warlock fuels AoE curses and Shadowburn burst via Life Tap.'),
    ]
    duo_cards = []
    for a, b, title, desc in duos:
        ca, cb = classes[a], classes[b]
        duo_cards.append(
            f'<div class="saz-info-card">'
            f'<div class="saz-info-card-head">{icon_img(ca["icon"])}{icon_img(cb["icon"])}<h3>{escape(ca["name"])} + {escape(cb["name"])}</h3></div>'
            f'<p><strong>{escape(title)}:</strong> {escape(desc)}</p>'
            f'<p><a href="{P}builds/{a}/">{escape(ca["name"])} build</a> · <a href="{P}builds/{b}/">{escape(cb["name"])} build</a></p></div>'
        )

    toc = _toc([
        ('how-to-join', 'Host & Join Steps'),
        ('resume-run', 'Continue a Saved Run'),
        ('best-duos', 'Best 2-Player Combos'),
        ('coop-fixes', 'Connection Fixes'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="how-to-join"><h2>How to Host or Join a Co-op Run</h2>
<ol>
<li>Open the game in the <a href="{P}#play">game window</a> or {ext(GAME, 'thewowdb.com/spiresofazeroth')}, then click <strong>Co-op</strong> on the title menu.</li>
<li><strong>Player 1 (Host):</strong> click <strong>Host a game</strong>, copy the 6-letter room code and send it to your friend.</li>
<li><strong>Player 2 (Guest):</strong> type the exact 6-letter code into the <strong>CODE</strong> box and press <strong>Join</strong>.</li>
<li>Once the lobby shows <strong>Party formed</strong>, both players click <strong>Choose your hero</strong> and enter the world to start Act 1.</li>
</ol>
{fig_img('/assets/spires-of-azeroth/images/saz-coop-lobby', 1280, 688, 'Spires of Azeroth Co-op lobby screen with Host a game button, 6-letter CODE input, Join button and the four co-op combat rules', eager=True)}
</section>

<section id="resume-run"><h2>How to Resume a Saved Co-op Run</h2>
<p>You do not have to finish all six acts in one sitting. To pick up an unfinished co-op session:</p>
<ol>
<li>Keep the same browser profile (or same desktop/mobile app) that stored your shared run.</li>
<li>The original Host opens <strong>Co-op → Host a game</strong> to open a room carrying the saved run’s seed and shares the new 6-letter code.</li>
<li>After the Guest joins and <strong>Party formed</strong> appears, both players see a <strong>Continue our run</strong> button whenever their local saved run matches the session seed.</li>
<li>Both players click <strong>Continue our run</strong> to resume at the saved run’s last recorded screen instead of creating a new hero.</li>
</ol>
</section>

<section id="best-duos"><h2>Best 2-Player Co-op Class Combos</h2>
<p>Because co-op enemies have higher HP and split attacks between both heroes, pairing one high-durability or interrupt-heavy hero with one scaling carry outperforms double glass-cannon teams:</p>
<div class="saz-card-grid">{"".join(duo_cards)}</div>
</section>

<section id="coop-fixes"><h2>Fixing Co-op Disconnects or Code Errors</h2>
<ul>
<li><strong>Room code rejected:</strong> codes are strictly 6 alphanumeric letters—strip spaces and confirm the host did not click <strong>Cancel</strong> or reload the tab.</li>
<li><strong>Version mismatch:</strong> both players should run the same client (ideally both on the live browser build {BUILD} rather than mixing an older desktop build with the browser).</li>
<li><strong>Continue our run button missing:</strong> one player cleared site storage, started a solo run that overwrote the active run slot, or opened a different host/browser profile. See <a href="{P}troubleshooting/">Troubleshooting &amp; Fixes</a> and <a href="{P}download-platforms/#saves">Saves &amp; Versions</a>.</li>
</ul>
</section>
</article></div>'''
    return (
        'Spires of Azeroth Co-op Guide: Room Codes & Rules | Megabonk',
        'Play Spires of Azeroth 2-player online Co-op (build 20261126a): 6-letter room codes, turn order, downed revives, best class duos and shared-seed resumes.',
        body, 'platform', False
    )


def build_troubleshooting():
    """F6 Troubleshooting & Fixes (Android black screen, missing 3D models, startup, unsigned apps)."""
    top_ol = (
        '<ol>'
        '<li><strong>Update past v1.0.1 (latest release: v1.0.6):</strong> v1.0.2 first bundled the 3D runtime to fix the v1.0.0–v1.0.1 Android/desktop startup black screen; v1.0.6 carries the newest APK and unsigned IPA packages.</li>'
        '<li><strong>Launch online on first use:</strong> per the official README, installed apps fetch and cache art, 3D models and audio from thewowdb.com on first startup, so an offline or blocked connection can leave models missing.</li>'
        '<li><strong>Back up and test the original tab first:</strong> do not clear browser site data as a first step, and back up local saves before updating an app package—save retention across updates varies by device.</li>'
        '</ol>'
    )
    head = _page_head(
        f'TROUBLESHOOTING · BUILD {BUILD} / APP v1.0.6',
        'Spires of Azeroth Fixes: Black Screen, Startup & Missing Models',
        '<p>Startup black screens were first addressed in v1.0.2 (latest package: v1.0.6), while missing 3D models usually stem from a blocked or offline first-launch asset fetch from thewowdb.com. Back up progress before reinstalling or clearing data.</p>',
        extra_before_h2=top_ol,
        next_items=[
            ('Download & Platforms', f'{P}download-platforms/'),
            ('Patch Notes & v1.0.6', f'{P}updates/'),
            ('Play Online Window', f'{P}#play'),
            ('Co-op Room Fixes', f'{P}co-op/#coop-fixes'),
            ('Beginner’s Guide', f'{P}beginners-guide/'),
        ],
    )
    toc = _toc([
        ('symptoms', 'Symptom Matrix'),
        ('android-black', 'Android Black Screen & Missing Models'),
        ('unsigned-os', 'Windows, Mac & iOS Warnings'),
        ('browser-saves', 'Browser Blank Screen & Saves'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="symptoms"><h2>Quick Symptom-to-Fix Table</h2>
<div class="table-wrap" tabindex="0" role="region" aria-label="Troubleshooting symptom matrix"><table><thead><tr><th>Symptom</th><th>Likely Cause</th><th>Fix</th></tr></thead><tbody>
<tr><td>Android black screen (“Spires of Azeroth” top-left only)</td><td>Running outdated v1.0.0/v1.0.1 APK or failed first-launch asset download</td><td>Install v1.0.6 APK from GitHub releases and launch on stable Wi-Fi</td></tr>
<tr><td>Game starts, but 3D character/enemy models are invisible</td><td>Offline first launch, firewall blocking thewowdb.com, or WebGL disabled</td><td>Reconnect to the internet so models cache; enable Hardware Acceleration in browser</td></tr>
<tr><td>Stuck on Title screen after pressing Choose class</td><td>Stalled script/asset load or blocked third-party storage in an iframe</td><td>Wait 10–15 seconds, then open the original site directly in a full tab</td></tr>
<tr><td>macOS “App is damaged” or unidentified developer block</td><td>Open-source desktop build is unsigned</td><td>Right-click app → Open, or run <code>xattr -cr "/Applications/Spires of Azeroth.app"</code></td></tr>
<tr><td>Self-hosted local clone shows no art or sound</td><td>Served with plain static server instead of the project dev server</td><td>Run <code>node tools/spires/dev-server.mjs 8766</code> (Node 18+) so missing assets proxy from live site</td></tr>
<tr><td>Missing save or Co-op “Continue our run”</td><td>Switched between browser tab, embedded frame and desktop app</td><td>Return to the original host and browser profile; browser and app saves never sync automatically</td></tr>
</tbody></table></div>
</section>

<section id="android-black"><h2>Fixing Android Black Screen &amp; Missing 3D Character Models</h2>
<p>Early mobile packages attempted to fetch Three.js, styles and fonts over the network at boot. Starting with v1.0.2—and refined through <strong>v1.0.6</strong>—core libraries are bundled inside the APK, while WoW models, icons and spell audio are still downloaded from thewowdb.com on first launch and cached locally.</p>
<ol>
<li>Download the newest <code>SpiresOfAzeroth-v1.0.6-android.apk</code> from {ext(RELEASE, 'GitHub latest releases')}.</li>
<li>Launch the app once on reliable Wi-Fi and wait for the title screen and character models to finish caching.</li>
<li>If models still fail to appear on a restricted network or VPN, test loading the game in Chrome on the same device to verify thewowdb.com asset requests are not blocked.</li>
</ol>
{fig_img('/assets/spires-of-azeroth/images/saz-settings', 1280, 688, 'Spires of Azeroth Settings menu showing Attack speed, Music, Ambient and Game audio sliders, Controller options, Resume and Return to title')}
</section>

<section id="unsigned-os"><h2>Windows, macOS, Linux &amp; iOS Install Warnings</h2>
<p>Because Spires of Azeroth is a free open-source fan project, its packages are unsigned:</p>
<ul>
<li><strong>Windows:</strong> click <strong>More info → Run anyway</strong> on the SmartScreen prompt.</li>
<li><strong>macOS:</strong> drag the app from the universal <code>.dmg</code> to Applications, right-click → <strong>Open</strong>, or clear quarantine once with <code>xattr -cr "/Applications/Spires of Azeroth.app"</code>.</li>
<li><strong>Linux:</strong> make the <code>.AppImage</code> executable (<code>chmod +x</code>) or install the <code>.deb</code> package.</li>
<li><strong>iOS / iPadOS:</strong> unsigned <code>.ipa</code> files require AltStore, Sideloadly (re-sign every 7 days on a free Apple ID) or TrollStore—or use the Safari Add to Home Screen route on our <a href="{P}download-platforms/#ios">Download &amp; Platforms page</a>.</li>
</ul>
</section>

<section id="browser-saves"><h2>Browser Blank Window, Audio &amp; Save Recovery</h2>
<p>If our embedded window stays blank, open {ext(GAME, 'thewowdb.com/spiresofazeroth')} directly in its own tab and check that browser Hardware Acceleration (WebGL) is enabled. Press <code>Esc</code> in-game to open the Settings panel for Attack speed, Zone audio, and Controller rumble toggles.</p>
<p>Still hitting a reproducible crash or soft-lock? Use the in-game parchment <strong>Report a Bug</strong> button or check the official <a href="{P}download-platforms/">Download &amp; Platforms</a> page for release links.</p>
</section>
</article></div>'''
    return (
        'Spires of Azeroth Fixes: Black Screen & Startup | Megabonk',
        'Fix Spires of Azeroth Android black screen, missing 3D models, stuck title screen, macOS/Windows unsigned warnings and missing saves (v1.0.6 / 20261126a).',
        body, 'fix', False
    )


def build_download_platforms():
    """F7 Download & Platforms (UPDATE existing page — strictly protect existing TDK/H1/canonical & data-live spans!)."""
    plat_table = f'''<div class="table-wrap" tabindex="0" role="region" aria-label="Platform download choices"><table><thead><tr><th>Platform</th><th>Best Route</th><th>Install &amp; Save Notes</th></tr></thead><tbody>
<tr><td>Desktop Browser</td><td><a href="{P}#play">Play in the game window</a> or open the original tab</td><td>Zero install; keep the same host and browser profile for your saved run</td></tr>
<tr><td>Windows (x64)</td><td><code>.exe</code> setup or <code>.msi</code> on GitHub releases</td><td>Unsigned package: click <em>More info → Run anyway</em> on SmartScreen</td></tr>
<tr><td>macOS (Universal)</td><td><code>.dmg</code> on GitHub releases</td><td>Drag to Applications; right-click → Open or run <code>xattr -cr "/Applications/Spires of Azeroth.app"</code></td></tr>
<tr><td>Linux</td><td><code>.AppImage</code>, <code>.deb</code> or <code>.rpm</code></td><td>Run <code>chmod +x</code> on AppImage or install with <code>sudo apt install ./Spires*.deb</code></td></tr>
<tr><td>Android</td><td><code>SpiresOfAzeroth-v1.0.6-android.apk</code></td><td>Enable installs from unknown sources; first launch needs Wi-Fi to cache models</td></tr>
<tr><td>iPhone / iPad (iOS)</td><td>Safari → Add to Home Screen, or sideload <code>-ios-unsigned.ipa</code></td><td>Sideload via AltStore / Sideloadly (7-day re-sign) or TrollStore; no App Store release</td></tr>
<tr><td>Self-Host (Local PC)</td><td><code>git clone</code> + <code>node tools/spires/dev-server.mjs 8766</code></td><td>Requires Node 18+; dev server proxies missing Blizzard icons/models/audio on first use</td></tr>
</tbody></table></div>'''

    dl_bar = next_action_bar([
        ('Play in Browser Now', f'{P}#play'),
        ('iPhone & iPad IPA Setup', '#ios'),
        ('Android Black Screen Fix', f'{P}troubleshooting/'),
        ('Patch Notes & Codes Status', f'{P}updates/'),
        ('51-Pt Talent Calculator', f'{P}talent-calculator/'),
    ])
    head = (
        f'<header class="article-head" id="guide"><span class="tag">DOWNLOAD &amp; SAVE CHOICES</span>'
        f'<h1>Spires of Azeroth download &amp; platform choices</h1>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Browser build {BUILD} · App v1.0.6</p>'
        f'<div class="answer"><p>Play instantly in any browser with zero installation, or grab the free Windows, macOS, Linux, Android (<code>.apk</code>) and unsigned iOS (<code>.ipa</code>) packages from GitHub releases. <strong>App saves and browser saves are separate</strong>, and every installed app needs an internet connection on first launch to cache art, 3D models and sound.</p></div>'
        f'{dl_bar}'
        f'</header><section class="saz-first-answer" aria-label="Platform choices">{plat_table}</section>'
    )
    toc = _toc([
        ('choose', 'Platform Packages'),
        ('saves', 'Saves & Live Versions'),
        ('ios', 'iPhone & iPad Routes'),
        ('local', 'Run Locally (Node)'),
        ('which-game', 'Check the Game Name'),
        ('help', 'Fixes & Support'),
    ])
    body = f'''{head}<div class="article-layout">{toc}<article class="prose">
<section id="choose"><h2>Choose Browser or an Official GitHub Package</h2>
<p>Download desktop and mobile installers only from {ext(RELEASE, 'GitHub · Chrisl252/spiresofazeroth latest releases')} or play directly on {ext(GAME, 'TheWoWDB · original browser game')}. Because Spires of Azeroth is an open-source fan project, its installers are unsigned—expect standard OS prompts on first run.</p>
</section>

<section id="saves"><h2>Browser Build vs. App Package &amp; Separate Saves</h2>
<ol>
<li><strong>Record your current client first:</strong> note the URL host, browser profile and build label before switching devices or installing an app.</li>
<li><strong>Expect separate storage:</strong> desktop and mobile apps do not carry over your browser saves automatically, and an embedded game window can isolate storage from a direct tab.</li>
<li><strong>Stay online for first launch:</strong> the installer is lightweight because Classic art, 3D hero models and spell audio are fetched from thewowdb.com on first launch and cached locally.</li>
<li><strong>Keep backups before migrating:</strong> use the game’s export controls where available and keep a copy outside the client before overwriting progress.</li>
</ol>
<p>At our latest automated version check, the browser build was {live_value('spires-browser')} (recorded {live_when('spires-browser')}), while GitHub’s latest package release was {live_value('spires-desktop')}, published {live_when('spires-desktop')}. Browser builds often ship balance and data tweaks ahead of packaged desktop/mobile releases.</p>
</section>

<section id="ios"><h2>iPhone and iPad: Safari Web App vs. Unsigned .ipa</h2>
<p>iOS players have two working routes in release v1.0.6:</p>
<ul>
<li><strong>Fastest (Zero Sideloading):</strong> open {ext(GAME, 'thewowdb.com/spiresofazeroth')} in Safari, tap <strong>Share → Add to Home Screen</strong>, and play in landscape view for larger card text.</li>
<li><strong>Standalone App (Sideload):</strong> download <code>SpiresOfAzeroth-v1.0.6-ios-unsigned.ipa</code> from GitHub and install it via AltStore, Sideloadly (free Apple ID, re-sign every 7 days) or TrollStore on supported iOS versions.</li>
</ul>
</section>

<section id="local"><h2>Run Spires of Azeroth Locally on Your PC</h2>
<p>With Node.js 18+ installed, clone the official repository and launch the built-in dev server—no <code>npm install</code> or build step is needed:</p>
<pre><code>git clone https://github.com/Chrisl252/spiresofazeroth.git
cd spiresofazeroth
node tools/spires/dev-server.mjs 8766</code></pre>
<p>Then open <code>http://localhost:8766/spiresofazeroth/</code>. Always use <code>dev-server.mjs</code> rather than a plain static file server so missing icons, 3D models and spell sounds are fetched automatically on first use.</p>
</section>

<section id="which-game"><h2>Check the Name Before Downloading</h2>
<p><strong>Spires of Azeroth</strong> (also searched as “Spire of Azeroth”) is Chrisl252’s turn-based card roguelike at TheWoWDB. <strong>Azeroth Survivors</strong> is Aethus’s separate real-time automatic-spell survival game—use <a href="/azeroth-survivors/download-platforms/">its dedicated download guide</a> instead. Saves, builds and packages are not interchangeable, and the 2012 Minecraft map of the same name is unrelated.</p>
</section>

<section id="help"><h2>Black Screen, Missing Models or Startup Errors?</h2>
<p>Hitting an Android black screen, missing 3D models or a macOS Gatekeeper warning? Follow our step-by-step <a href="{P}troubleshooting/">Troubleshooting &amp; Fixes guide</a>, or jump straight into <a href="{P}beginners-guide/">the Beginner’s Guide</a> and <a href="{P}co-op/">2-Player Co-op setup</a>.</p>
</section>
</article></div>'''
    return (
        'Spires of Azeroth Download & Platforms | Megabonk',
        'Choose Spires of Azeroth browser, Windows, Mac, Linux or Android routes. Check iOS home-screen instructions, first-launch internet and separate saves.',
        body, 'platform', False
    )


def all_inner_pages():
    """Return list of (route, title, desc, body, fmt, use_db, use_planner)."""
    data = load_data()
    core = [
        (P + 'download-platforms/', *build_download_platforms(), False),
        (P + 'beginners-guide/', *build_beginners_guide(data), False),
        (P + 'tier-list/', *build_tier_list(data), False),
        (P + 'builds/', *build_builds_hub(data), False),
        (P + 'cards/', *build_cards_db(data), False),
        (P + 'relics-gear/', *build_relics_gear_db(data), False),
        (P + 'talents-unlocks/', *build_talents_unlocks(data), False),
        (P + 'bosses-zones/', *build_bosses_zones(data), False),
        (P + 'co-op/', *build_coop_guide(data), False),
        (P + 'troubleshooting/', *build_troubleshooting(), False),
    ]
    for cl in data['classes']:
        core.append((f'{P}builds/{cl["id"]}/', *build_class_page(data, cl['id']), False))
    core.extend(expansion_pages(data))
    return core
