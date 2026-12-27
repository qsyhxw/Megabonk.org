"""Builders for the 6 Mythic Survivors expansion guides on Megabonk.org.

Single source of truth (zero third-party dependencies, Python stdlib only):
- data/mythic-survivors-data.json (classes, 32 weapons, 7 armor sets, stat caps)
- data/mythic-survivors-skills.json (37 base abilities, 34 ultimates, 4x22 base talents,
  Reaver & Druid 23-node talent trees, 13-rank merging table, 14-rank slot upgrade table)
"""
from html import escape
import json

BASE = "/mythic-survivors/"

# Verified 36-point Talent Tree presets (sums strictly asserted in unit tests)
REAVER_PRESETS = {
    "campaign": {
        "label": "Campaign Horde Control (36 pts)",
        "summary": "Maximizes 3.9m Iron Whirl + Wild Frenzy root, Executioner wave wipes, Four-Way Harpoon 6-hook bind, Warden's Verdict +40% slam, and 60% HP Shackle Burst sustain.",
        "points": {
            "iron-whirl": 5,
            "wide-orbit": 1,
            "wild-frenzy": 1,
            "deathmark-dash": 5,
            "more-marks": 1,
            "executioner": 1,
            "grasping-chain": 5,
            "triple-fan": 1,
            "four-way-harpoon": 1,
            "chain-prison": 5,
            "wider-prison": 1,
            "warden-s-verdict": 1,
            "shackle-burst": 5,
            "iron-resolve": 1,
            "earthbound-chains": 2,
        },
    },
    "boss": {
        "label": "Boss Battle & Arena Burst (36 pts)",
        "summary": "Drops non-boss Grasping Chain pins and mob-only Executioner to keep 5/5 Deathmark Dash (1,440% mark burst), Warden's Verdict (+40% boss slam), Wild Frenzy, Mass Grave, Magnetic Markers (0.3s rings), and 3/5 Shackle Burst sustain.",
        "points": {
            "deathmark-dash": 5,
            "chain-prison": 5,
            "wider-prison": 1,
            "warden-s-verdict": 1,
            "iron-whirl": 5,
            "wide-orbit": 1,
            "wild-frenzy": 1,
            "gravebreaker": 5,
            "heavy-slam": 1,
            "mass-grave": 1,
            "chain-dance": 5,
            "reckless-dance": 1,
            "magnetic-markers": 1,
            "shackle-burst": 3,
        },
    },
}

DRUID_PRESETS = {
    "survival": {
        "label": "High-Chapter Survival & Wave Clear (36 pts)",
        "summary": "Pairs Fairy Ward + Second Wind (3s invulnerability + 50% heal below 40% HP) with Soul Pack Death Howl (8-mob execute), Twin Maw 140% boss burn, Brood Nest root, and 8-way Shark Frenzy pushback.",
        "points": {
            "soul-pack": 5,
            "spirit-trail": 1,
            "death-howl": 1,
            "fairy-ward": 5,
            "second-wind": 1,
            "dragon-s-maw": 5,
            "inferno": 1,
            "twin-maw": 1,
            "web-sentry": 5,
            "venom": 1,
            "brood-nest": 1,
            "tidal-spring": 5,
            "riptide": 1,
            "shark-frenzy": 1,
            "wyrm-shadow": 2,
        },
    },
    "boss": {
        "label": "Boss Battle & Arena Melt (36 pts)",
        "summary": "Stacks direct-hit overlapping boss damage (Twin Maw 140%, Brood Nest +33% webs, Wyrm Shadow Phoenix Fall +40%, Primal Fists Thousand Hands) while retaining Fairy Ward + Second Wind.",
        "points": {
            "dragon-s-maw": 5,
            "inferno": 1,
            "twin-maw": 1,
            "web-sentry": 5,
            "venom": 1,
            "brood-nest": 1,
            "wyrm-shadow": 5,
            "second-pass": 1,
            "phoenix-fall": 1,
            "primal-fists": 5,
            "flurry": 1,
            "thousand-hands": 1,
            "fairy-ward": 5,
            "second-wind": 1,
            "soul-pack": 2,
        },
    },
}


def _skill_index(skills):
    idx = {}
    for k in ("normal_abilities", "class_abilities", "passive_abilities", "ultimates"):
        for item in skills[k]:
            idx[item["id"]] = item
    return idx


def _weapon_rows(weapons, h):
    rows = []
    for w in weapons:
        rows.append(
            f'<tr><td><div class="item-cell">{h["img_tag"](w["icon"], "", cls="item-icon")}<div><strong>{escape(w["name"])}</strong><div class="muted-note">{escape(w["grade"])} &middot; {escape(w["source"])}</div></div></div></td>'
            f'<td>{h["tier_badge"](w["tier"])}</td>'
            f'<td>{escape(w["legendary"])}</td>'
            f'<td>{escape(w["exalted_divine"])}</td></tr>'
        )
    return "".join(rows)


def _skill_pick_cards(skill_ids, sidx, notes, h):
    cards = []
    for sid in skill_ids:
        s = sidx[sid]
        eff = s.get("effect") or s.get("star_5") or s.get("summary")
        evo_line = ""
        if s.get("evolves_to"):
            evo_line = f'<strong>Evolves into:</strong> {escape(s["evolves_to"])}<br>'
        elif s.get("evolves_from"):
            evo_line = f'<strong>Evolves from:</strong> {escape(s["evolves_from"])}<br>'
        cards.append(
            f'<div class="info-card"><div class="compare-head">{h["img_tag"](s["icon"], "", cls="item-icon")}<div>'
            f'<h3>{escape(s["name"])} {h["tier_badge"](s["tier"])}</h3>'
            f'<div class="muted-note">{escape(s["category"])} &middot; {escape(s["unlock"])}</div></div></div>'
            f'<p>{evo_line}<strong>Max Effect:</strong> {escape(eff)}</p>'
            f'<p class="muted-note">{escape(notes.get(sid, s["tier_note"]))}</p></div>'
        )
    return "".join(cards)


def _base_talent_rows(talents, h):
    rows = []
    for t in talents:
        badge = ' <span class="badge badge-splus">Hyper</span>' if t["hyper"] else ""
        rows.append(
            f'<tr><td><strong>Lv.{escape(t["level"])}</strong></td>'
            f'<td><div class="item-cell">{h["img_tag"](t["icon"], "", cls="item-icon")}<div><strong>{escape(t["name"])}</strong>{badge}</div></div></td>'
            f'<td>{escape(t["effect"])}</td></tr>'
        )
    return "".join(rows)


def build_archer_build(data, skills, h):
    sidx = _skill_index(skills)
    bows = [w for w in data["weapons"] if w["class"] == "Ranger"]
    bows_ordered = list(reversed(bows))  # Best (Ascended S+) to Basic (C)
    talents = skills["base_talents"]["ranger"]
    r_cls = next(c for c in data["classes"] if c["id"] == "ranger")

    core_skills = [
        "volatile-salvo",
        "crit-chance-buff",
        "max-hp-buff",
        "wind-slasher",
        "nightfall-flip",
        "eclipse-pyre",
    ]
    skill_notes = {
        "volatile-salvo": "Core Campaign AoE arrow that chains through 8 targets and evolves into Cataclysm Arrow (400% crater blast every 4 attacks).",
        "crit-chance-buff": "Mandatory passive pick: does not consume an active slot and unlocks Ranger-exclusive +1 Extra Target at 5 stars.",
        "max-hp-buff": "Mandatory passive pick: doubles survivability and unlocks Ranger-exclusive +1 Extra Ricochet at 5 stars.",
        "wind-slasher": "Unlocks Chapter 5; evolves into Galeforce (600% knockback every 5.5s) to keep fast mobs off ranged Rangers.",
        "nightfall-flip": "Strong early-to-mid kiting tool; evolves into Toxic Scatter (bouncing 420% poison daggers in all directions).",
        "eclipse-pyre": "Best survival safety net in Campaign: evolves into Tempest Avatar for 6s full invulnerability every 17s.",
    }

    loadout_html = (
        '<div class="loadout" aria-label="Recommended Mythic Survivors Archer (Ranger) Loadouts">'
        '<strong>Recommended Archer / Ranger Loadouts (v1.1.6)</strong>'
        '<div class="loadout-grid">'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/framebreak-bow.webp", "", cls="item-icon", eager=True)}<strong>Endgame &amp; Ascension</strong></div>'
        '<span>Framebreak Bow (or Wyrmfrost Bow) &middot; Arcane Seeker / Everfrost 5pc &middot; Crit Chance + Max HP passive evolutions (+1 Target / +1 Ricochet)</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/wyrmfrost-bow.webp", "", cls="item-icon", eager=True)}<strong>Boss Battle &amp; Arena (S-Tier)</strong></div>'
        '<span>Wyrmfrost Bow or Red Whistle &middot; Arcane Seeker 5pc &middot; Damage + Crit Damage + Attack Speed runes (stop at 2.5&times; AS soft cap)</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/elven-bow.webp", "", cls="item-icon", eager=True)}<strong>Early F2P (Ch.1-15)</strong></div>'
        '<span>Elven Bow or Enhanced Bow &middot; Steelbreaker 3pc + Imperial 2pc &middot; Volatile Salvo + Nightfall Flip + Elemental Orbit</span></div>'
        '</div></div>'
    )

    faqs = [
        (
            "Which class is the Archer in Mythic Survivors?",
            "Archer is the Ranger class. Equipping any Bow (Basic Bow, Enhanced Bow, Elven Bow, Arcane Bow, Red Whistle, Wyrmfrost Bow, or Framebreak Bow) immediately switches your hero into the Ranger class and grants Ranger Class XP.",
            f"{BASE}best-class/",
            "Compare all 6 classes",
        ),
        (
            "What is the best bow for an Archer build in v1.1.6?",
            "Framebreak Bow (Ascended S+) is the strongest overall bow, firing portal-leaping arrows up to 6 times at Exalted Divine. Among standard S-Tier bows, Wyrmfrost Bow (twin frost dragons + 200% nova) is the #1 choice for Campaign and Boss Battle, followed by Red Whistle for homing single-target chains.",
            f"{BASE}tier-list/?class=Ranger#weapon-table",
            "Filter all 7 Ranger bows",
        ),
        (
            "Why are Crit Chance Buff and Max HP Buff mandatory for Archer builds?",
            "Unlike melee classes, Ranger unlocks two passive-driven Ultimates in Campaign: maxing Crit Chance Buff to 5 stars unlocks +1 Extra Target, and maxing Max HP Buff to 5 stars unlocks +1 Extra Ricochet—neither passive uses one of your 5 active ability slots.",
            f"{BASE}skills-tier-list/?class=Ranger",
            "Inspect all Ranger skills & ultimates",
        ),
        (
            "Is Archer (Ranger) better than Warlord or Druid?",
            "Ranger shines in Boss Battle thanks to its +8% Boss/Elite Lv.100 Mastery and safe ranged crit uptime, and leads in Arena PvP because Pixery disables melee's 30% damage reduction in Arena and Guild Wars (melee still keeps 30% DR in Campaign and Boss Battle). For Chapters 1-35 Campaign, Warlord is more forgiving while Ranger rewards active kiting.",
            f"{BASE}druid-build/",
            "Compare with Druid 36-point build",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Archer / Ranger Build</p>\n'
        '    <h1>Mythic Survivors Archer Build (Ranger Bow Guide v1.1.6)</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        f'  <div class="answer"><p><strong>Archer = Ranger (Bow):</strong> Equip any Bow to play Ranger. Build around <strong>Framebreak Bow</strong> or <strong>Wyrmfrost Bow</strong>, <strong>5pc Arcane Seeker / Everfrost</strong>, and the two ranged-only passive evolutions (<strong>Crit Chance &rarr; +1 Extra Target</strong> and <strong>Max HP &rarr; +1 Extra Ricochet</strong>). Ranger reaches S-Tier in Boss Battle (+8% Boss/Elite Mastery) and Arena PvP (where melee loses its 30% damage reduction).</p></div>\n'
        f'  {loadout_html}\n'
        f'  {h["toc_bar"]([("bows", f"All {len(bows_ordered)} Bows Ranked"), ("skills", "Best Archer Skills & Evolutions"), ("gear-runes", "Armor Sets, Runes & Caps"), ("talents", f"All {len(talents)} Ranger Talents & Hypers"), ("playstyle", "Stage Playstyle & Mistakes"), ("faq", "FAQ")])}\n'
        '  <section id="bows">\n'
        f'    <h2>Best Archer Weapons: All {len(bows_ordered)} Bows Ranked</h2>\n'
        '    <div class="prose-col"><p>Weapon upgrades stick to your weapon slot, so level your Bow slot freely and swap upward the moment you pull a higher-tier Bow. After Ascension (v1.1.6), both <strong>Wyrmfrost Bow</strong> and <strong>Framebreak Bow</strong> can ascend at Exalted Divine for 30,000 Starshards (+50% base Damage, HP, and Armor).</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Bow &amp; Source</th><th>Tier</th><th>Legendary Effect</th><th>Exalted Divine Peak</th></tr></thead>'
        f'<tbody>{_weapon_rows(bows_ordered, h)}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="skills">\n'
        '    <h2>Best In-Run Skills &amp; Ultimate Evolutions for Archer</h2>\n'
        '    <div class="prose-col"><p>In Campaign runs, prioritize the two ranged passive evolutions first (they do not occupy active slots and stack past the +3 gear/talent/rune cap), then lock <strong>Volatile Salvo &rarr; Cataclysm Arrow</strong> for clear speed and <strong>Eclipse Pyre &rarr; Tempest Avatar</strong> or <strong>Wind Slasher &rarr; Galeforce</strong> for safety. In Boss Battle (2-star cap, no Ultimates), prioritize direct-hit skills (<strong>Red Whistle [Ranger class skill]</strong>, <strong>Kratos</strong>, <strong>Quantum Barrage</strong>) plus <strong>Damage Buff</strong> and <strong>Attack Speed Buff</strong>.</p></div>\n'
        f'    <div class="card-grid-2">{_skill_pick_cards(core_skills, sidx, skill_notes, h)}</div>\n'
        "  </section>\n"
        '  <section id="gear-runes">\n'
        '    <h2>Best Armor Sets, Runes &amp; Stat Caps for Ranger</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>Armor Set Priority</h3><ul>'
        '<li><strong>Best Overall (5pc): Arcane Seeker or Everfrost</strong> (+8% Max HP, +5% Damage, +8% Crit Chance). Direct damage and crit scaling maximize every ricochet arrow without wasting Attack Speed past the 2.5&times; soft cap.</li>'
        '<li><strong>Speed &amp; Survival Alternative (5pc): Shadowstalker or Paradox</strong> (+2% Dodge, +15% Attack Speed, +25% Max HP). Strong before Lv.50 Keen Eye 2 or if you lack Crit runes.</li>'
        '<li><strong>Early Mix (Ch.1-15):</strong> Steelbreaker 3pc (+6% AS, +8% HP) + Imperial 2pc (+4% Damage).</li></ul></div>\n'
        '      <div class="info-card"><h3>Rune Sockets &amp; Stat Caps</h3><ul>'
        '<li><strong>Core 8+1 Sockets (max 3 per type):</strong> 3&times; Damage Rune, 3&times; Critical Damage Rune, 2&times; Critical Chance or Attack Speed Rune, 1&times; Max HP or Life Steal Rune.</li>'
        '<li><strong>Watch Attack Speed &amp; Projectile Caps:</strong> Gear/talent/rune Attack Speed caps at +300%, counting fully up to 2.5&times; then at 25% up to the 5&times; ceiling (attack-counting skills plateau near 2&times;-2.5&times;). Extra Target and Extra Ricochet cap at <strong>+3 each</strong> from gear, talents, and runes—in-run evolutions and <em>Predator Overdrive</em> add on top of that +3 cap.</li>'
        '<li><strong>Account Mastery Order:</strong> Max Ranger to Lv.100 (+8% Boss/Elite damage), then pair with Reaver Lv.100 (+15% Crit Damage) and Warlord Lv.100 (+20% execute under 25% HP).</li></ul></div>\n'
        '    </div>\n'
        "  </section>\n"
        '  <section id="talents">\n'
        f'    <h2>Complete Ranger Talent Progression (All {len(talents)} Special &amp; Hyper Talents)</h2>\n'
        f'    <div class="prose-col"><p>Ranger rotates basic stat talents every level through <strong>{escape(r_cls["base_stat_source"])}</strong>. Major power spikes land at <strong>Lv.16 Deflective Shots</strong>, <strong>Lv.40 Scattershot 2 (+2 targets)</strong>, <strong>Lv.60 Deflective Shots 2</strong>, and both Lv.100 Hyper Talents (<strong>Predator Overdrive</strong> for +150% lifesteal burst and <strong>Venom Shadow</strong> for projectile-clearing 450% rear arrows).</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Level</th><th>Talent</th><th>Official v1.1.6 Effect</th></tr></thead>'
        f'<tbody>{_base_talent_rows(talents, h)}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="playstyle">\n'
        '    <h2>Stage-by-Stage Playstyle &amp; Common Archer Mistakes</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>How to Play Each Stage</h3><ul>'
        '<li><strong>Early Chapters (Ch.1-15):</strong> Kite in wide circles around waves so Giant Quill destroys incoming bullets while Scattershot + Deflective Shots bounce through stacked packs.</li>'
        '<li><strong>Mid Game (Ch.16-35):</strong> Push Ranger to Lv.65 (Lethal Precision +20% Crit Damage), merge your Bow to Divine first, and swap to Wyrmfrost Bow for chilling wave control.</li>'
        '<li><strong>Boss Battle &amp; Arena:</strong> Time Predator Overdrive&rsquo;s 3s +250% AS / +150% lifesteal burst to trade through boss patterns; avoid DoT-heavy picks since bosses take only 5% DoT damage.</li></ul></div>\n'
        '      <div class="info-card"><h3>4 Mistakes That Kill Archer Runs</h3><ul>'
        '<li><strong>Skipping Max HP Buff in Campaign:</strong> Skipping Max HP denies +1 Extra Ricochet (which stacks above the +3 gear/talent cap), significantly lowering multi-target wave clear.</li>'
        '<li><strong>Over-stacking Attack Speed runes past 2.5&times;:</strong> Diminishing returns (25% value) waste socket slots better spent on Damage and Crit Damage.</li>'
        '<li><strong>Face-tanking like Warlord:</strong> Ranger has 0% innate melee DR; keep moving and pick Elemental Orbit or Wind Slasher in projectile chapters.</li>'
        '<li><strong>Using DoT skills on Bosses:</strong> Poison/burn ticks deal only 5% damage to bosses (35% to Paragons); scale direct bow crits instead.</li></ul></div>\n'
        '    </div>\n'
        f'    <p class="prose-col">Compare ranged spellcasting in our <a href="{BASE}mage-build/">Mage (Arcanist) Build guide</a>, inspect all 71 skills in the <a href="{BASE}skills-tier-list/">Skill Tier List</a>, or plan Exalted sockets in <a href="{BASE}runes-forge/">Runes &amp; Forge</a>.</p>\n'
        "  </section>\n"
        f'  {h["faq_section"](faqs)}\n'
        "</article></div>\n"
    )

    title = "Mythic Survivors Archer Build (Ranger Bow Guide v1.1.6)"
    desc = (
        f"Best Mythic Survivors Archer build (Ranger bow) for v{data['wiki_version']}: Framebreak & Wyrmfrost Bow "
        f"loadouts, all {len(talents)} Ranger talents, Hyper Talents, skills, and sets."
    )
    html = h["shell"](
        f"{BASE}archer-build/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        fmt="build",
    )
    return html, [q for q, _, _, _ in faqs]


def build_mage_build(data, skills, h):
    sidx = _skill_index(skills)
    staves = [w for w in data["weapons"] if w["class"] == "Arcanist"]
    staves_ordered = list(reversed(staves))
    talents = skills["base_talents"]["arcanist"]
    a_cls = next(c for c in data["classes"] if c["id"] == "arcanist")

    core_skills = [
        "elemental-wave",
        "elemental-orbit",
        "astral-halo",
        "crit-chance-buff",
        "max-hp-buff",
        "elemental-aura",
    ]
    skill_notes = {
        "elemental-wave": "Arcanist signature 1s-cooldown AoE at 5 stars; evolves into Blizzard (650% freeze storm) or Arcane Volley (650% missiles).",
        "elemental-orbit": "Evolves into Arcanist-exclusive Elemental Orrery (5 expanding projectile-blocking spheres with 1.8s respawn).",
        "astral-halo": "Sweeping beams that evolve into Prism Core (5 orbiting 120% beams around you for nonstop crowd control).",
        "crit-chance-buff": "Mandatory passive pick: unlocks Arcanist-exclusive +1 Extra Target at 5 stars without taking an active slot.",
        "max-hp-buff": "Mandatory passive pick: unlocks Arcanist-exclusive +1 Extra Ricochet at 5 stars and pairs with Arcane Dominion's 40% HP trigger.",
        "elemental-aura": "Evolves into Arcanist/Druid-only Time Barrier (slowing shield + 350% AoE burst) for safe wave kiting.",
    }

    loadout_html = (
        '<div class="loadout" aria-label="Recommended Mythic Survivors Mage (Arcanist) Loadouts">'
        '<strong>Recommended Mage / Arcanist Loadouts (v1.1.6)</strong>'
        '<div class="loadout-grid">'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/riftgate-staff.webp", "", cls="item-icon", eager=True)}<strong>Endgame AoE &amp; Boss</strong></div>'
        '<span>Riftgate Staff (S+) &middot; Arcane Seeker / Everfrost 5pc &middot; Blizzard + Elemental Orrery + +1 Target / +1 Ricochet</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/voidcall-staff.webp", "", cls="item-icon", eager=True)}<strong>S-Tier Campaign Clear</strong></div>'
        '<span>Voidcall Staff or Meteorfall Staff &middot; Arcane Seeker 5pc &middot; Thunder Cataclysm Hyper clears enemy bullets every 2 attacks</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/obsidian-staff.webp", "", cls="item-icon", eager=True)}<strong>Early F2P (Ch.1-15)</strong></div>'
        '<span>Obsidian Staff (+1 Target &amp; +1 Ricochet) &middot; Mistweaver 2pc + Arcane Seeker 3pc &middot; Elemental Wave + Astral Halo + Telekinesis</span></div>'
        '</div></div>'
    )

    faqs = [
        (
            "Which class is the Mage in Mythic Survivors?",
            "Mage is the Arcanist base class, activated immediately when you equip any Staff. Once Class Trail unlocks after Chapter 10, Druid (Talismans) acts as the advanced ranged caster upgrade and inherits Arcanist's base stat rotation.",
            f"{BASE}druid-build/",
            "See the advanced Druid 36-point build",
        ),
        (
            "What is the best staff for a Mage (Arcanist) build?",
            "Riftgate Staff (Ascended S+) leads all staves because bosses too large to drag take 5 tentacle crushes plus every train pass. Among standard S-Tier staves, Voidcall Staff (up to 6 orbiting 450% void orbs) and Meteorfall Staff (800% meteor AoE) are the top picks, and Voidcall Staff can ascend to Ascended Divine for 30,000 Starshards.",
            f"{BASE}tier-list/?class=Arcanist#weapon-table",
            "Filter all 7 Arcanist staves",
        ),
        (
            "Does Mage (Arcanist) need Dodge gear to survive high chapters?",
            "Arcanist gains Dodge from base stats, Phantom Reflex (+6%), and Lv.100 Mastery (+5%), but Dodge hard-caps at 50% globally. Rely on Lv.65 Ethereal Barrier / Arcane Dominion (7s invulnerability at 40% HP) and Thunder Cataclysm's projectile-clearing orbs instead of over-capping Dodge.",
            f"{BASE}runes-forge/",
            "Check stat caps and rune rolls",
        ),
        (
            "Should I stay on Arcanist or switch to Druid later?",
            "Use Arcanist if you already own a high-rank Riftgate or Voidcall Staff or love Thunder Cataclysm bullet-clearing. Switch to Druid once you hit 45,000 Class Trail points for its free-reset 36-point Talent Tree, Twin Maw boss damage, and Fairy Ward healing net.",
            f"{BASE}best-class/#reaver-vs-druid",
            "Compare all classes & Class Trail order",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Mage / Arcanist Build</p>\n'
        '    <h1>Mythic Survivors Mage Build (Arcanist Staff Guide)</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Mage = Arcanist (Staff):</strong> Equip any Staff to play Arcanist (with <strong>Druid</strong> as the Chapter 10+ advanced ranged caster). Build around <strong>Riftgate Staff</strong> or <strong>Voidcall Staff</strong>, <strong>5pc Arcane Seeker / Everfrost</strong>, <strong>Elemental Wave &rarr; Blizzard</strong>, and <strong>Elemental Orbit &rarr; Elemental Orrery</strong>. At Lv.100, <strong>Thunder Cataclysm</strong> destroys enemy projectiles every 2 attacks.</p></div>\n'
        f'  {loadout_html}\n'
        f'  {h["toc_bar"]([("staves", f"All {len(staves_ordered)} Staves Ranked"), ("skills", "Best Mage Skills & Evolutions"), ("gear-runes", "Armor Sets, Runes & 50% Dodge Cap"), ("talents", f"All {len(talents)} Arcanist Talents & Hypers"), ("playstyle", "Stage Playstyle & Mistakes"), ("faq", "FAQ")])}\n'
        '  <section id="staves">\n'
        f'    <h2>Best Mage Weapons: All {len(staves_ordered)} Staves Ranked</h2>\n'
        '    <div class="prose-col"><p>For F2P progression, <strong>Obsidian Staff</strong> is unusually strong at Legendary/Celestial because it grants both +1 Extra Target and +1 Extra Ricochet natively before you drop an S-Tier Staff. Late game, push <strong>Voidcall Staff</strong> or <strong>Riftgate Staff</strong> to Exalted Divine and ascend for 30,000 Starshards (+50% base stats).</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Staff &amp; Source</th><th>Tier</th><th>Legendary Effect</th><th>Exalted Divine Peak</th></tr></thead>'
        f'<tbody>{_weapon_rows(staves_ordered, h)}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="skills">\n'
        '    <h2>Best In-Run Skills &amp; Ultimate Evolutions for Mage</h2>\n'
        '    <div class="prose-col"><p>Arcanist owns the largest suite of exclusive defensive and AoE evolutions: <strong>Elemental Orrery</strong> (Arcanist-only projectile shield), <strong>Blizzard</strong> / <strong>Arcane Volley</strong>, <strong>Prism Core</strong>, <strong>Time Barrier</strong>, plus the ranged passive evolutions <strong>+1 Extra Target</strong> and <strong>+1 Extra Ricochet</strong>. In dense Chapter 5+ waves, <strong>Telekinesis</strong> also instantly deletes up to 12 ordinary mobs every 3.5s.</p></div>\n'
        f'    <div class="card-grid-2">{_skill_pick_cards(core_skills, sidx, skill_notes, h)}</div>\n'
        "  </section>\n"
        '  <section id="gear-runes">\n'
        '    <h2>Best Armor Sets, Runes &amp; Stat Caps for Arcanist</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>Armor Set Priority</h3><ul>'
        '<li><strong>Best Overall (5pc): Arcane Seeker or Everfrost</strong> (+8% Max HP, +5% Damage, +8% Crit Chance). Arcanist has native Crit Damage scaling (Lv.60 Lethal Precision +20%) but zero native Crit Chance, making Arcane Seeker&rsquo;s 5pc +8% Crit Chance huge.</li>'
        '<li><strong>Early Dodge Hybrid:</strong> Mistweaver 2pc (+3% Dodge) + Arcane Seeker 3pc (+8% HP, +5% Damage) until you hit Divine 5-piece sets.</li>'
        '<li><strong>Do Not Over-Cap Dodge:</strong> Dodge hard-caps at <strong>50%</strong> across armor, Mastery (+5%), Phantom Reflex (+6%), and runes. Swap Mistweaver out once you approach the cap.</li></ul></div>\n'
        '      <div class="info-card"><h3>Rune Sockets &amp; Mastery Order</h3><ul>'
        '<li><strong>Core 8+1 Sockets (max 3 per type):</strong> 3&times; Damage Rune, 3&times; Critical Chance / Critical Damage Rune, 2&times; Talent Damage or Ability Damage Rune (Elemental Orbit / Dreadgaze), 1&times; Ability Cooldown Rune.</li>'
        '<li><strong>Element Runes Caveat:</strong> Fire, Frost, Poison, Lightning, and Shadow runes boost <strong>direct skill hits only</strong> (not DoT ticks).</li>'
        '<li><strong>Mastery Priority:</strong> Arcanist&rsquo;s Lv.100 Mastery (+5% Dodge) is utility-first; pair it with Ranger Lv.100 (+8% Boss/Elite) and Reaver Lv.100 (+15% Crit Damage) for raw DPS.</li></ul></div>\n'
        '    </div>\n'
        "  </section>\n"
        '  <section id="talents">\n'
        f'    <h2>Complete Arcanist Talent Progression (All {len(talents)} Special &amp; Hyper Talents)</h2>\n'
        f'    <div class="prose-col"><p>Arcanist rotates basic stat talents every level through <strong>{escape(a_cls["base_stat_source"])}</strong>. Your biggest survival jump arrives at <strong>Lv.65 Ethereal Barrier 2</strong> (7s invulnerability at 40% HP), and Lv.100 unlocks <strong>Thunder Cataclysm</strong> (6 piercing 450% projectile-destroying lightning orbs every 2 attacks) and <strong>Arcane Dominion</strong>.</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Level</th><th>Talent</th><th>Official v1.1.6 Effect</th></tr></thead>'
        f'<tbody>{_base_talent_rows(talents, h)}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="playstyle">\n'
        '    <h2>Stage-by-Stage Playstyle &amp; Common Mage Mistakes</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>How to Play Each Stage</h3><ul>'
        '<li><strong>Early Chapters (Ch.1-15):</strong> Abuse Lv.8 Scattershot + Lv.28 Deflective Shots with Obsidian Staff to clear packs from max screen range while keeping Elemental Orbit up against shooters.</li>'
        '<li><strong>Mid Game (Ch.16-35):</strong> Survive spiky waves by pairing Lv.16/65 Ethereal Barrier with Elemental Wave &rarr; Blizzard freeze windows and Telekinesis instant mob clears.</li>'
        '<li><strong>Endgame &amp; Bullet Hell:</strong> Once Lv.100 Thunder Cataclysm is online, stay aligned with projectile lines so your 6 lightning orbs erase incoming barrages every 2 casts.</li></ul></div>\n'
        '      <div class="info-card"><h3>4 Mistakes That Slow Down Mage Builds</h3><ul>'
        '<li><strong>Stacking Mistweaver past 50% Dodge:</strong> Excess Dodge gives zero mitigation; swap to 5pc Arcane Seeker / Everfrost for real DPS.</li>'
        '<li><strong>Ignoring Crit Chance:</strong> Arcanist&rsquo;s base rotation gives Crit Damage but no Crit Chance; without Crit Chance Buff / Arcane Seeker, your Crit Damage stats underperform.</li>'
        '<li><strong>Expecting Telekinesis to work on Bosses:</strong> Telekinesis excels on waves but does not kill bosses; take Kratos or direct-hit Meteorfall/Riftgate procs for Boss Battle.</li>'
        '<li><strong>Forgetting the Ch.6 4-Slot Cap:</strong> Starting Campaign with 5+ active class talent skills caps runs at Lv.20 and 4 active slots—lock your 2 core evolutions early.</li></ul></div>\n'
        '    </div>\n'
        f'    <p class="prose-col">Want the Chapter 10+ advanced caster tree? Jump to our <a href="{BASE}druid-build/">Druid 36-Point Build</a>, or compare physical ranged play in the <a href="{BASE}archer-build/">Archer (Ranger) Build</a>.</p>\n'
        "  </section>\n"
        f'  {h["faq_section"](faqs)}\n'
        "</article></div>\n"
    )

    title = "Mythic Survivors Mage Build (Arcanist Staff Guide)"
    desc = (
        f"Best Mythic Survivors Mage build (Arcanist staff) for v{data['wiki_version']}: Riftgate & Voidcall Staff "
        f"loadouts, all {len(talents)} Arcanist talents, Hyper Talents, and AoE skills."
    )
    html = h["shell"](
        f"{BASE}mage-build/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/mode-tower-960.webp",
        fmt="build",
    )
    return html, [q for q, _, _, _ in faqs]


def _render_talent_tree_section(cls_key, cls_name, nodes, presets, default_key, h):
    preset_keys = list(presets.keys())
    buttons = []
    for i, pk in enumerate(preset_keys):
        active = " is-active" if pk == default_key else ""
        pressed = "true" if pk == default_key else "false"
        buttons.append(
            f'<button type="button" class="chip-btn{active}" data-ms-tree-preset="{escape(pk)}" aria-pressed="{pressed}">{escape(presets[pk]["label"])}</button>'
        )

    def_pts = presets[default_key]["points"]
    rows = []
    for n in nodes:
        pt_attrs = " ".join(
            f'data-pts-{pk}="{presets[pk]["points"].get(n["id"], 0)}"'
            for pk in preset_keys
        )
        cur_p = def_pts.get(n["id"], 0)
        p_badge = (
            f'<span class="badge badge-s">{cur_p}/{n["max_ranks"]}</span>'
            if cur_p > 0
            else f'<span class="badge badge-c">0/{n["max_ranks"]}</span>'
        )
        kind_badge = (
            '<span class="badge badge-splus">Keystone</span>'
            if n["kind"] == "Keystone"
            else (f'<span class="badge badge-a">{escape(n["kind"])}</span>' if n["kind"] == "New skill" else '<span class="badge badge-b">Upgrade</span>')
        )
        needs_txt = n["needs"] if n["needs"] else "Root skill"
        rows.append(
            f'<tr {pt_attrs} data-max-ranks="{n["max_ranks"]}" class="{"is-picked" if cur_p > 0 else "is-skipped"}">'
            f'<td><strong>{escape(n["tier"])}</strong></td>'
            f'<td><div class="item-cell">{h["img_tag"](n["icon"], "", cls="item-icon")}<div><strong>{escape(n["name"])}</strong><div class="muted-note">{kind_badge} &middot; Needs: {escape(needs_txt)}</div></div></div></td>'
            f'<td class="tree-pts-cell">{p_badge}</td>'
            f'<td>{escape(n["effect"])}</td></tr>'
        )

    presets_json = json.dumps(presets, ensure_ascii=False).replace("<", "\\u003c")
    return (
        '  <section id="talent-tree">\n'
        f'    <h2>{escape(cls_name)} 36-Point Talent Tree Planner (All {len(nodes)} Nodes)</h2>\n'
        '    <div class="prose-col"><p>Advanced classes earn <strong>36 talent points</strong> by Level 100, support <strong>5 saved builds</strong>, and offer <strong>free resets</strong> at any time. Both presets below total 36/36 points and satisfy every explicit prerequisite listed on Pixery&rsquo;s Wiki (exact per-tier cumulative point thresholds are not published on the Wiki, so use free resets to adjust transition points while unlocking lower tiers):</p></div>\n'
        '    <div class="tool-panel" data-ms-tree-box>\n'
        f'      <div class="chip-row" role="group" aria-label="{escape(cls_name)} 36-point presets">{"".join(buttons)}</div>\n'
        f'      <p id="tree-preset-summary" class="muted-note" aria-live="polite"><strong>{escape(presets[default_key]["label"])} (36/36 pts):</strong> {escape(presets[default_key]["summary"])}</p>\n'
        '      <div class="table-wrap"><table id="tree-nodes-table"><thead><tr><th>Tier</th><th>Node &amp; Prerequisite</th><th>Points</th><th>Max-Rank Effect (v1.1.6)</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>\n'
        f'      <script type="application/json" id="ms-tree-presets-json">{presets_json}</script>\n'
        '    </div>\n'
        '  </section>\n'
    )


def build_reaver_build(data, skills, h):
    sidx = _skill_index(skills)
    chains = list(reversed([w for w in data["weapons"] if w["class"] == "Reaver"]))
    nodes = skills["talent_trees"]["reaver"]

    core_skills = ["hela-s-wrath", "kratos", "twin-flow", "elemental-surge", "eclipse-pyre", "damage-buff"]
    skill_notes = {
        "hela-s-wrath": "Reaver & Warlord exclusive homing blades (3x200% every 1s); combine with Kratos for the Gilgamesh ultimate.",
        "kratos": "500% random heavy strike and required second half of the dual-ingredient Gilgamesh blade rain.",
        "twin-flow": "Reaver & Vanguard exclusive twin axes; evolves into Yin Yang (600% tearing twin axes).",
        "elemental-surge": "Reaver & Ranger mobility blast (+40% move speed, 540% blast); evolves into Pulse Grenade (700% AoE).",
        "eclipse-pyre": "Evolves into Tempest Avatar (6s invulnerability + 1200% burst) for chaining through Ch.40+ packs.",
        "damage-buff": "+100% final damage at 5 stars without consuming an active slot; amplifies Iron Whirl & Warden's Verdict.",
    }

    loadout_html = (
        '<div class="loadout" aria-label="Recommended Mythic Survivors Reaver 36-Point Loadouts">'
        '<strong>Recommended Reaver Loadouts (36 Talent Points &middot; v1.1.6)</strong>'
        '<div class="loadout-grid">'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/glitch-chain.webp", "", cls="item-icon", eager=True)}<strong>Campaign Horde Control (36 pts)</strong></div>'
        '<span>Glitch Chain or Dusk Chain &middot; Arcane Seeker 5pc &middot; Wild Frenzy + Executioner + Four-Way Harpoon + Warden&rsquo;s Verdict + Shackle Burst</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/dusk-chain.webp", "", cls="item-icon", eager=True)}<strong>Boss Battle &amp; Arena (36 pts)</strong></div>'
        '<span>Glitch Chain / Dusk Chain &middot; Shadowstalker 3pc + Steelbreaker 2pc (or Arcane Seeker 5pc) &middot; 5/5 Deathmark Dash + Warden&rsquo;s Verdict + Wild Frenzy + Mass Grave + Magnetic Markers</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/skills/GuidedWeapons.webp", "", cls="item-icon", eager=True)}<strong>Core Campaign Skills</strong></div>'
        '<span>Hela&rsquo;s Wrath + Kratos (&rarr; Gilgamesh) &middot; Twin Flow (&rarr; Yin Yang) &middot; Eclipse Pyre (&rarr; Tempest Avatar) &middot; Damage + Attack Speed Buff</span></div>'
        '</div></div>'
    )

    faqs = [
        (
            "How do you unlock Reaver in Mythic Survivors?",
            "Clear Chapter 10 to open Class Trail (a 28-day dice board) and reach 45,000 points on the Reaver Trail to claim a Celestial Dusk Chain, which immediately unlocks Reaver.",
            f"{BASE}beginners-guide/#class-trail",
            "See all Class Trail point milestones",
        ),
        (
            "What are the best Reaver Keystones to take with 36 talent points?",
            "Anchor every build with Iron Whirl -> Wild Frenzy (7 pts), 5/5 Deathmark Dash (1,440% mark burst), and Chain Prison -> Warden's Verdict (7 pts, +40% slam burst on bosses included). For Campaign waves, add More Marks + Executioner (executes surviving normal/strong mobs), Four-Way Harpoon, and Shackle Burst; for Boss Battle, skip mob-only Executioner and spend those points on Mass Grave, Magnetic Markers, and 3/5 Shackle Burst.",
            "",
            "",
        ),
        (
            "Is Glitch Chain better than Dusk Chain for Reaver?",
            "Yes. Glitch Chain (Ascended S+) leaps for up to 5 dives at 600% damage plus a 150% ground-tear burst at Exalted Divine. Dusk Chain (free Celestial from Class Trail) remains S-Tier and can also ascend to Ascended Divine for 30,000 Starshards.",
            f"{BASE}tier-list/?class=Reaver#weapon-table",
            "Compare both Reaver chain weapons",
        ),
        (
            "Can you transfer base class levels to Reaver?",
            "No. Transfer Class only swaps levels between the four base classes (Warlord, Vanguard, Ranger, Arcanist). You must level Reaver separately by equipping a Chain weapon, and hitting Lv.100 unlocks +15% global Critical Damage Mastery for every class.",
            f"{BASE}best-class/#transfer-class",
            "Read Transfer Class rules",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Advanced Class Build</p>\n'
        '    <h1>Mythic Survivors Reaver Build: 36-Point Talent Tree</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Best Reaver setup:</strong> Pair <strong>Glitch Chain</strong> (or Class Trail <strong>Dusk Chain</strong>) with <strong>5pc Arcane Seeker / Everfrost</strong>, lock <strong>Wild Frenzy</strong>, <strong>5/5 Deathmark Dash</strong> (1,440% mark burst), and <strong>Warden&rsquo;s Verdict</strong> (+40% slam including bosses), then add <strong>Executioner + Four-Way Harpoon</strong> for Campaign waves or <strong>Mass Grave + Magnetic Markers</strong> for Boss/Arena. Resets are free.</p></div>\n'
        f'  {loadout_html}\n'
        f'  {h["toc_bar"]([("talent-tree", "36-Point Talent Tree"), ("weapons", "Glitch vs Dusk Chain"), ("skills", "Best Reaver In-Run Skills"), ("gear-pvp", "Armor, Runes & Arena Rules"), ("faq", "FAQ")])}\n'
        f'{_render_talent_tree_section("reaver", "Reaver", nodes, REAVER_PRESETS, "campaign", h)}'
        '  <section id="weapons">\n'
        '    <h2>Reaver Chain Weapons: Glitch Chain vs Dusk Chain</h2>\n'
        '    <div class="prose-col"><p>Reaver inherits <strong>Vanguard&rsquo;s basic stat rotation</strong> (Damage, Attack Speed, Armor, Max HP, HP Regen) and keeps the <strong>30% innate melee damage reduction</strong> everywhere outside Arena and Guild Wars. Both Reaver weapons can ascend to Ascended Divine for 30,000 Starshards (+50% base stats).</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Weapon &amp; Source</th><th>Tier</th><th>Legendary Effect</th><th>Exalted Divine Peak</th></tr></thead>'
        f'<tbody>{_weapon_rows(chains, h)}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="skills">\n'
        '    <h2>Best In-Run Abilities &amp; Evolutions for Reaver</h2>\n'
        '    <div class="prose-col"><p>From Chapter 6 onward, starting a Campaign run with <strong>5 or more active talent skills</strong> lowers the run cap from Lv.25 (5 active slots) to <strong>Lv.20 / 4 active slots</strong>. Both 36-point presets above allocate 6 active skills, so focus tightly on <strong>Hela&rsquo;s Wrath + Kratos (&rarr; Gilgamesh)</strong>, <strong>Twin Flow (&rarr; Yin Yang)</strong>, and <strong>Eclipse Pyre (&rarr; Tempest Avatar)</strong> to finish evolutions before Lv.20 (entering with 4 or fewer active talent skills keeps the 5-slot / Lv.25 cap).</p></div>\n'
        f'    <div class="card-grid-2">{_skill_pick_cards(core_skills, sidx, skill_notes, h)}</div>\n'
        "  </section>\n"
        '  <section id="gear-pvp">\n'
        '    <h2>Armor Sets, Runes &amp; Arena PvP Adjustments</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>Armor &amp; Rune Sockets</h3><ul>'
        '<li><strong>Best DPS Set:</strong> Arcane Seeker or Everfrost 5pc (+8% HP, +5% Damage, +8% Crit Chance) to trigger Reaver&rsquo;s +15% Crit Damage Lv.100 Mastery consistently.</li>'
        '<li><strong>Bruiser Mix:</strong> Shadowstalker 3pc (+15% Attack Speed, +2% Dodge) + Steelbreaker 2pc (+6% Attack Speed) if your Crit Chance is already high from runes.</li>'
        '<li><strong>Priority Runes:</strong> 3&times; Damage Rune, 3&times; Critical Chance / Critical Damage Rune, 2&times; Talent Damage Rune (scales every Talent Tree skill), 1&times; Life Steal or Max HP Rune.</li></ul></div>\n'
        '      <div class="info-card"><h3>Arena &amp; Guild War Adjustment</h3><ul>'
        '<li><strong>No 30% Melee DR in PvP:</strong> Pixery disables melee&rsquo;s 30% reduction in Arena and Guild War duels, so rely on <strong>Chain Prison + Warden&rsquo;s Verdict</strong> and <strong>Deathmark Dash</strong> burst rather than slow face-tanking.</li>'
        '<li><strong>Save a Dedicated Mode Preset:</strong> Use Reaver&rsquo;s 5 free build slots to keep one Campaign CC tree and one Boss/Arena Burst tree ready before Sunday Guild War Showdown (03:00 UTC gear lock).</li></ul></div>\n'
        '    </div>\n'
        f'    <p class="prose-col">Deciding between advanced classes? Compare with our <a href="{BASE}druid-build/">Druid 36-Point Build</a> or revisit the <a href="{BASE}best-class/#reaver-vs-druid">Reaver vs Druid comparison</a>.</p>\n'
        "  </section>\n"
        f'  {h["faq_section"](faqs)}\n'
        "</article></div>\n"
    )

    title = "Mythic Survivors Reaver Build: 36-Point Talent Tree"
    desc = (
        f"Best Mythic Survivors Reaver build (v{data['wiki_version']}): two 36-point Talent Tree setups "
        "(Campaign CC & Boss burst), Glitch & Dusk Chain weapons, skills, and sets."
    )
    html = h["shell"](
        f"{BASE}reaver-build/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/cta-battle-1280.webp",
        fmt="build",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_druid_build(data, skills, h):
    sidx = _skill_index(skills)
    talismans = list(reversed([w for w in data["weapons"] if w["class"] == "Druid"]))
    nodes = skills["talent_trees"]["druid"]

    core_skills = ["elemental-wave", "wind-slasher", "astral-halo", "elemental-aura", "eclipse-pyre", "damage-buff"]
    skill_notes = {
        "elemental-wave": "Druid & Arcanist signature 1s-CD AoE; evolves into Blizzard (650% frost freeze) or Arcane Volley (650% missiles).",
        "wind-slasher": "Druid & Ranger knockback gust (Ch.5+); evolves into Galeforce (600% every 5.5s) to protect ranged positioning.",
        "astral-halo": "Druid & Arcanist rotating beams; evolves into Prism Core for 5 orbiting beams during close-range Mastery procs.",
        "elemental-aura": "Evolves into Time Barrier (slowing shield + 350% AoE) to pair safely with Druid's 3m swarm Mastery.",
        "eclipse-pyre": "Evolves into Tempest Avatar (6s invulnerability + 1200% guardian burst) to double up with Fairy Ward.",
        "damage-buff": "+100% final damage at 5 stars (no active slot used); directly scales Twin Maw and Brood Nest hits.",
    }

    loadout_html = (
        '<div class="loadout" aria-label="Recommended Mythic Survivors Druid 36-Point Loadouts">'
        '<strong>Recommended Druid Loadouts (36 Talent Points &middot; v1.1.6)</strong>'
        '<div class="loadout-grid">'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/inkbeast-talismans.webp", "", cls="item-icon", eager=True)}<strong>High-Chapter Survival (36 pts)</strong></div>'
        '<span>Inkbeast or Soul Talismans &middot; Arcane Seeker / Everfrost 5pc &middot; Death Howl + Fairy Ward + Twin Maw + Brood Nest + Shark Frenzy</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/weapons/soul-talismans.webp", "", cls="item-icon", eager=True)}<strong>Boss Battle &amp; Arena Melt (36 pts)</strong></div>'
        '<span>Inkbeast or Soul Talismans &middot; Arcane Seeker / Everfrost 5pc &middot; Twin Maw + Brood Nest + Phoenix Fall + Thousand Hands + Fairy Ward</span></div>'
        f'<div class="loadout-pick"><div class="item-cell">{h["img_tag"]("/assets/mythic-survivors/skills/Blizzard.webp", "", cls="item-icon", eager=True)}<strong>Core Campaign Skills</strong></div>'
        '<span>Elemental Wave (&rarr; Blizzard) &middot; Wind Slasher (&rarr; Galeforce) &middot; Astral Halo (&rarr; Prism Core) &middot; Damage + Crit Chance Buff</span></div>'
        '</div></div>'
    )

    faqs = [
        (
            "How do you unlock Druid in Mythic Survivors?",
            "Clear Chapter 10 to unlock Class Trail and reach 45,000 points on the Druid Trail to earn Celestial Soul Talismans, immediately unlocking the Druid class and its 36-point Talent Tree.",
            f"{BASE}beginners-guide/#class-trail",
            "Check Class Trail rewards & dice tips",
        ),
        (
            "Why is Twin Maw + Fairy Ward the core of every Druid build?",
            "Twin Maw summons a second dragon on your opposite side so overlapping breaths deal 140% direct damage to bosses and crowds, while Fairy Ward + Second Wind gives 3s invulnerability, a 50% heal, and a moving heal circle below 40% HP to cover Druid's lack of 30% melee damage reduction.",
            "",
            "",
        ),
        (
            "Why should Druid skip Bog Choir for Boss Battle?",
            "Pixery's battle rules reduce Damage Over Time (DoT) to only 5% on bosses (35% on Paragons). Bog Choir relies heavily on poison bog ticks, whereas Twin Maw, Phoenix Fall, Brood Nest direct hits, and Thousand Hands deal full direct damage to bosses.",
            f"{BASE}tier-list/#mode-shifts",
            "Review DoT & mode combat rules",
        ),
        (
            "Does Druid get +1 Extra Target or +1 Extra Ricochet evolutions?",
            "No. In Pixery's official v1.1.6 ability table, +1 Extra Target and +1 Extra Ricochet are restricted to Ranger and Arcanist. Druid instead relies on its 36-point Talent Tree skills plus Blizzard, Arcane Volley, Prism Core, Galeforce, and Time Barrier.",
            f"{BASE}skills-tier-list/?class=Druid",
            "Filter every Druid-eligible skill",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Advanced Class Build</p>\n'
        '    <h1>Mythic Survivors Druid Build: 36-Point Talent Tree</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>Best Druid setup:</strong> Equip <strong>Inkbeast Talismans</strong> (or Class Trail <strong>Soul Talismans</strong>) with <strong>5pc Arcane Seeker / Everfrost</strong>, lock <strong>Twin Maw</strong> (140% dual-dragon overlap), <strong>Brood Nest</strong> (boss poison + 1s root), and <strong>Fairy Ward + Second Wind</strong> (20 pts), then choose <strong>Death Howl + Shark Frenzy</strong> for high chapters or <strong>Phoenix Fall + Thousand Hands</strong> for Boss Battle.</p></div>\n'
        f'  {loadout_html}\n'
        f'  {h["toc_bar"]([("talent-tree", "36-Point Talent Tree"), ("weapons", "Inkbeast vs Soul Talismans"), ("skills", "Best Druid In-Run Skills"), ("gear-rules", "Armor, Runes & 5% Boss DoT Rule"), ("faq", "FAQ")])}\n'
        f'{_render_talent_tree_section("druid", "Druid", nodes, DRUID_PRESETS, "survival", h)}'
        '  <section id="weapons">\n'
        '    <h2>Druid Talisman Weapons: Inkbeast vs Soul Talismans</h2>\n'
        '    <div class="prose-col"><p>Druid inherits <strong>Arcanist&rsquo;s basic stat rotation</strong> (Damage, Attack Speed, Crit Damage, Dodge, Max HP) and plays as a ranged caster—meaning zero melee penalty in Arena and Guild Wars. Both Soul Talismans and Inkbeast Talismans can ascend to Ascended Divine for 30,000 Starshards (+50% base stats).</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Weapon &amp; Source</th><th>Tier</th><th>Legendary Effect</th><th>Exalted Divine Peak</th></tr></thead>'
        f'<tbody>{_weapon_rows(talismans, h)}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="skills">\n'
        '    <h2>Best In-Run Abilities &amp; Evolutions for Druid</h2>\n'
        '    <div class="prose-col"><p>From Chapter 6 onward, entering a Campaign run with <strong>5 or more active talent skills</strong> applies the <strong>Lv.20 / 4-active-slot cap</strong> (both 36-point presets above take 6 active skills; builds using 4 or fewer keep 5 slots / Lv.25). Lock <strong>Elemental Wave (&rarr; Blizzard)</strong> and <strong>Wind Slasher (&rarr; Galeforce)</strong> first so waves stay frozen or knocked back while Soul Pack and Twin Maw shred them.</p></div>\n'
        f'    <div class="card-grid-2">{_skill_pick_cards(core_skills, sidx, skill_notes, h)}</div>\n'
        "  </section>\n"
        '  <section id="gear-rules">\n'
        '    <h2>Armor Sets, Runes &amp; Key Druid Combat Rules</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>Armor &amp; Rune Sockets</h3><ul>'
        '<li><strong>Best 5pc Set:</strong> Arcane Seeker or Everfrost (+8% Max HP, +5% Damage, +8% Crit Chance) to supply Crit Chance for Arcanist&rsquo;s native Crit Damage rotation.</li>'
        '<li><strong>Priority Runes:</strong> 3&times; Damage Rune, 3&times; Talent Damage Rune (amplifies all 8 Druid tree skills), 2&times; Critical Chance / Critical Damage Rune, 1&times; Max HP Rune.</li>'
        '<li><strong>Watch the 50% Dodge Cap:</strong> Druid inherits Arcanist Dodge talents; avoid wasting sockets on Dodge once you near 50%.</li></ul></div>\n'
        '      <div class="info-card"><h3>Boss 5% DoT Cap &amp; Mastery Distance</h3><ul>'
        '<li><strong>Boss DoT Cap (5%):</strong> Bosses take only 5% damage from DoT ticks (35% on Paragons). That is why the Boss preset drops Bog Choir for direct-hit Twin Maw, Phoenix Fall, and Thousand Hands.</li>'
        '<li><strong>Lv.100 Mastery (+8% with 15+ foes in 3m):</strong> Use Fairy Ward + Time Barrier / Blizzard to hover right at the 3m edge of dense waves during late-chapter farming.</li></ul></div>\n'
        '    </div>\n'
        f'    <p class="prose-col">Compare with the melee advanced class in our <a href="{BASE}reaver-build/">Reaver 36-Point Build</a> or base caster play in the <a href="{BASE}mage-build/">Mage (Arcanist) Build</a>.</p>\n'
        "  </section>\n"
        f'  {h["faq_section"](faqs)}\n'
        "</article></div>\n"
    )

    title = "Mythic Survivors Druid Build: 36-Point Talent Tree"
    desc = (
        f"Best Mythic Survivors Druid build (v{data['wiki_version']}): two 36-point Talent Tree setups "
        "(High-Chapter Fairy Ward & Boss Twin Maw), Inkbeast & Soul Talismans, and sets."
    )
    html = h["shell"](
        f"{BASE}druid-build/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/mode-boss-960.webp",
        fmt="build",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_skills_tier_list(data, skills, h):
    normal = skills["normal_abilities"]
    cls_ab = skills["class_abilities"]
    passive = skills["passive_abilities"]
    ults = skills["ultimates"]
    base_all = normal + cls_ab + passive
    all_entries = base_all + ults

    n_base = len(base_all)
    n_ult = len(ults)
    n_total = len(all_entries)

    splus_ults = [u for u in ults if u["tier"] == "S+"]
    s_normal = [a for a in normal if a["tier"] == "S"]
    s_class = [a for a in cls_ab if a["tier"] == "S"]

    def chip_link(item):
        return (
            f'<a class="item-cell tier-chip-link" href="#skill-{escape(item["id"])}" data-ms-jump="skill-{escape(item["id"])}">'
            f'{h["img_tag"](item["icon"], "", cls="item-icon", eager=True)}<span>{escape(item["name"])}</span></a>'
        )

    tier_grid_html = (
        '<div class="tier-grid" aria-label="v1.1.6 Skill & Ultimate Tier Snapshot">'
        '<div class="tier-slot"><strong>S+ Ultimates (Campaign Priority)</strong><div class="tier-slot-icons">'
        + "".join(chip_link(x) for x in splus_ults)
        + '</div></div>'
        '<div class="tier-slot"><strong>S-Tier Universal Abilities</strong><div class="tier-slot-icons">'
        + "".join(chip_link(x) for x in s_normal)
        + '</div></div>'
        '<div class="tier-slot"><strong>S-Tier Class-Exclusive Skills</strong><div class="tier-slot-icons">'
        + "".join(chip_link(x) for x in s_class)
        + '</div></div></div>'
    )

    rows = []
    for item in all_entries:
        cls_list = item["classes"]
        cls_attr = "|".join(cls_list)
        cls_label = "All Classes" if cls_list == ["All"] else ", ".join(cls_list)
        if item["category"] == "Ultimate":
            evo_col = f'From: <strong>{escape(item["evolves_from"])}</strong>'
            val_col = escape(item["effect"])
        else:
            evo_col = f'Into: <strong>{escape(item["evolves_to"])}</strong>' if item.get("evolves_to") else "No evolution"
            val_col = f'<strong>1-star:</strong> {escape(item["star_1"])}<br><strong>5-star:</strong> {escape(item["star_5"])}'
        rows.append(
            f'<tr id="skill-{escape(item["id"])}" data-slug="{escape(item["id"])}" '
            f'data-category="{escape(item["category"])}" data-classes="{escape(cls_attr)}" data-tier="{escape(item["tier"])}">'
            f'<td><div class="item-cell">{h["img_tag"](item["icon"], "", cls="item-icon")}<div><strong>{escape(item["name"])}</strong><div class="muted-note">{escape(item["category"])} &middot; {escape(item["unlock"])}</div></div></div></td>'
            f'<td>{h["tier_badge"](item["tier"])}</td>'
            f'<td>{escape(cls_label)}</td>'
            f'<td>{evo_col}</td>'
            f'<td>{val_col}<div class="muted-note">{escape(item["tier_note"])}</div></td></tr>'
        )

    faqs = [
        (
            "What are the best skills to pick in Mythic Survivors Campaign?",
            "For universal Campaign clears, Eclipse Pyre (-> Tempest Avatar for 6s invulnerability), Phantom Shuriken (-> Nightwheel), Elemental Orbit (projectile block), Kratos, and Dreadgaze (Ch.10+) lead S-Tier. Always take Damage Buff, Attack Speed Buff, and—if playing Ranger or Arcanist—Crit Chance Buff and Max HP Buff to unlock +1 Extra Target and +1 Extra Ricochet.",
            f"{BASE}evolution/",
            "Check ultimate evolution troubleshooting",
        ),
        (
            "Which skills are best for Boss Battle (2-star cap)?",
            "Because Boss Battle caps abilities at 2 stars and disables Ultimates, skip evolution-dependent skills and DoT effects (bosses resist 95% of DoT). Prioritize Damage Buff, Attack Speed Buff, Crit Chance Buff, Kratos, Hela's Wrath (Warlord/Reaver), Red Whistle (Ranger class skill), and Elemental Wave (Arcanist/Druid).",
            f"{BASE}best-class/",
            "Compare best Boss Battle classes",
        ),
        (
            "Do passive stat abilities take up one of my 5 active skill slots?",
            "No. Damage Buff, Attack Speed Buff, Crit Chance Buff, and Max HP Buff never use an active skill slot, and in Campaign three of them evolve into class Ultimates (+1 Extra Target, +1 Extra Ricochet, and Slasher).",
            "",
            "",
        ),
        (
            "Why did my active skill slots drop from 5 to 4 after Chapter 6?",
            "Starting from Chapter 6, entering a Campaign run with 5 or more active class talent skills caps the run at Level 20 instead of Level 25 and gives 4 active ability slots instead of 5. Lock your top 2-3 evolution lines early.",
            f"{BASE}evolution/#mode",
            "Read the full Chapter 6 mode cap rule",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Skills &amp; Ultimates Database</p>\n'
        f'    <h1>Mythic Survivors Skill Tier List: {n_base} Abilities &amp; {n_ult} Ults</h1>\n'
        f'    <p class="byline">Patch v{escape(data["wiki_version"])} &middot; Community-Reported Rankings &middot; Ranked for Campaign, Boss Battle &amp; High-Chapter Survival &middot; Updated {escape(data["updated"])}</p>\n'
        "  </header>\n"
        f'  <div class="answer"><p><strong>Top skill priorities (v{escape(data["wiki_version"])}):</strong> Lock <strong>Eclipse Pyre &rarr; Tempest Avatar</strong> (6s invulnerability), <strong>Phantom Shuriken &rarr; Nightwheel</strong> (1800% burst), <strong>Elemental Orbit</strong> (bullet shield), and your class passive evolutions (<strong>+1 Extra Target</strong> &amp; <strong>+1 Extra Ricochet</strong> for Archer/Mage; <strong>Slasher</strong> for Warlord/Vanguard). Filter all <strong>{n_base} abilities</strong> and <strong>{n_ult} ultimates</strong> below.</p></div>\n'
        f'  {tier_grid_html}\n'
        f'  {h["toc_bar"]([("skill-database", f"All {n_total} Skills & Ultimates"), ("mode-picks", "Best Skills by Mode"), ("passive-evos", "Passive Evolutions"), ("faq", "FAQ")])}\n'
        '  <section id="skill-database">\n'
        f'    <h2>Filterable Skill &amp; Ultimate Database (All {n_base} Abilities + {n_ult} Ultimates)</h2>\n'
        '    <div class="tool-panel">\n'
        '      <div class="filter-controls">\n'
        '        <label>Class <select id="filter-skill-class">'
        '<option value="all">All Classes (Universal + Exclusive)</option>'
        '<option value="Warlord">Warlord</option>'
        '<option value="Vanguard">Vanguard</option>'
        '<option value="Ranger">Ranger (Archer)</option>'
        '<option value="Arcanist">Arcanist (Mage)</option>'
        '<option value="Reaver">Reaver</option>'
        '<option value="Druid">Druid</option>'
        '</select></label>\n'
        f'        <label>Category <select id="filter-skill-cat">'
        f'<option value="all">All Categories ({n_total})</option>'
        f'<option value="Normal">Normal Abilities ({len(normal)})</option>'
        f'<option value="Class">Class-Exclusive ({len(cls_ab)})</option>'
        f'<option value="Passive">Passive Buffs ({len(passive)})</option>'
        f'<option value="Ultimate">Ultimate Evolutions ({n_ult})</option>'
        '</select></label>\n'
        '        <label>Search Skill / Evolution <input type="search" id="filter-skill-search" placeholder="e.g. Tempest Avatar, Kratos, ricochet..."></label>\n'
        '      </div>\n'
        f'      <p id="skill-filter-count" class="muted-note" aria-live="polite">Showing {n_total} of {n_total} abilities &amp; ultimates</p>\n'
        '      <div class="table-wrap"><table id="skill-tier-table"><thead><tr><th>Ability / Ultimate</th><th>Tier</th><th>Eligible Classes</th><th>Evolution Link</th><th>1-Star to 5-Star Scaling &amp; Verdict</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>\n'
        '      <p id="skill-empty-msg" class="notice-box" hidden>No skills match your current filters. Clear search text or select All Classes / All Categories.</p>\n'
        '    </div>\n'
        "  </section>\n"
        '  <section id="mode-picks">\n'
        '    <h2>Best Skills by Game Mode (Respecting Star Caps)</h2>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Mode</th><th>Star Cap &amp; Rule</th><th>Top Skill Picks</th><th>Avoid / Trade-Off</th></tr></thead><tbody>\n'
        '      <tr><td><strong>Campaign (Ch.1-45+)</strong></td><td>5 stars &middot; Ultimates active (4 slots / Lv.20 from Ch.6 w/ 5+ talent skills)</td><td>Eclipse Pyre (&rarr; Tempest Avatar), Phantom Shuriken (&rarr; Nightwheel), Oblivion Void (&rarr; Void Moon), class Ultimates</td><td>Magnetic Pull wastes a slot once you have 4-slot cap; Reaper Spiral has no evolution</td></tr>\n'
        '      <tr><td><strong>Boss Battle</strong></td><td>2-star cap &middot; No Ultimates &middot; Bosses take only 5% DoT (melee keeps 30% DR)</td><td>Damage Buff, Attack Speed Buff, Crit Chance Buff, Kratos, Hela&rsquo;s Wrath, Red Whistle (Ranger class skill), Elemental Wave</td><td>Avoid Eternal Fire, Eclipse Pyre, Dreadgaze (cannot execute bosses) and pure DoT picks</td></tr>\n'
        '      <tr><td><strong>Eternal Tower / Raid / Maze</strong></td><td>3-star cap &middot; No Ultimates</td><td>Elemental Orbit (projectile block), Kratos, Prism Fan, Dreadgaze (mob waves), Damage &amp; Crit Buffs</td><td>Do not pick weak 1-star abilities just for their Campaign ultimate; Ultimates cannot roll here</td></tr>\n'
        '      <tr><td><strong>Arena &amp; Guild War</strong></td><td>PvP rules &middot; Melee loses 30% DR &middot; Executes deal damage only</td><td>Direct burst &amp; defensive passives (Damage, Crit Chance, Max HP) plus class Talent Trees</td><td>Eclipse Pyre and Dreadgaze do not execute Arena opponents (damage only)</td></tr>\n'
        '    </tbody></table></div>\n'
        "  </section>\n"
        '  <section id="passive-evos">\n'
        '    <h2>Passive Buff Evolutions (Zero Active Slots Used)</h2>\n'
        '    <div class="prose-col"><p>All four passive stat buffs sit outside your 4-5 active ability slots, and three evolve into permanent stat Ultimates once maxed to 5 stars in Campaign:</p>\n'
        '    <ul><li><strong>Crit Chance Buff (5-star: +80% Crit) &rarr; +1 Extra Target</strong> (Ranger / Archer &amp; Arcanist / Mage only)</li>'
        '    <li><strong>Max HP Buff (5-star: +100% Max HP) &rarr; +1 Extra Ricochet</strong> (Ranger / Archer &amp; Arcanist / Mage only)</li>'
        '    <li><strong>Damage Buff (5-star: +100% Final Damage) &rarr; Slasher</strong> (+200% slash size &amp; reach; Warlord &amp; Vanguard only)</li>'
        '    <li><strong>Attack Speed Buff (5-star: +75% Final AS)</strong> — no evolution; stop stacking once total Attack Speed exceeds the 2.5&times; soft cap (25% effectiveness past 2.5&times;).</li></ul>\n'
        f'    <p>Missing an evolution during a Campaign run? Check our <a href="{BASE}evolution/">Ultimate Evolution troubleshooting checklist</a> or build around these skills in our <a href="{BASE}archer-build/">Archer</a> and <a href="{BASE}mage-build/">Mage</a> guides.</p></div>\n'
        "  </section>\n"
        f'  {h["faq_section"](faqs)}\n'
        "</article></div>\n"
    )

    title = f"Mythic Survivors Skill Tier List: {n_base} Abilities & {n_ult} Ults"
    desc = (
        f"Mythic Survivors v{data['wiki_version']} skill tier list & database: filter all {n_base} active/passive "
        f"abilities and {n_ult} ultimate evolutions by class, chapter, and 5-star scaling."
    )
    html = h["shell"](
        f"{BASE}skills-tier-list/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/cta-battle-1280.webp",
        fmt="tier",
        tools=True,
    )
    return html, [q for q, _, _, _ in faqs]


def build_beginners_guide(data, skills, h):
    merging = skills["merging_table"]
    slots = skills["slot_upgrades"]
    n_merge = len(merging)
    n_slots = len(slots)

    merge_rows = "".join(
        f'<tr><td><strong>{escape(r["from"])} &rarr; {escape(r["to"])}</strong></td>'
        f'<td>{escape(r["same"])}</td><td>{escape(r["filler"])}</td><td>{escape(r["materials"])}</td></tr>'
        for r in merging
    )
    slot_rows = "".join(
        f'<tr><td><strong>{escape(r["rank"])}</strong></td><td>{escape(r["levels"])}</td>'
        f'<td>{escape(r["gold"])}</td><td>{escape(r["scrolls"])}</td><td>{escape(r["total_gold"])}</td></tr>'
        for r in slots
    )

    faqs = [
        (
            "What is the difference between Quick Merge and Advanced Merge?",
            "Both buttons at the Blacksmith perform multiple merges in one tap. Above Epic rank, Quick Merge upgrades locked/equipped items first, while items saved inside any mode loadout set cannot be salvaged or consumed as merge fillers until you remove them from that mode set.",
            "",
            "",
        ),
        (
            "Do I lose gold and upgrade scrolls when I swap to a better weapon or armor piece?",
            "No. Equipment upgrades belong permanently to the 8 gear slots (weapon, shield, head, chest, legs, hands, feet, back), not individual items. Equipping a higher-rank item immediately inherits your slot level up to that rank's level cap.",
            f"{BASE}tier-list/",
            "Check best S-Tier & Ascended gear",
        ),
        (
            "Why did my chapter replay gold and gems drop after 5 runs?",
            "From Chapter 8 onward, Replays and Quick Hunts share 5 daily Bonus Runs paying 1.5x gold and gems (runs 6-10 pay 1.2x; runs 11-15 pay 1.0x). Equipment drop rates are never reduced.",
            "",
            "",
        ),
        (
            "How do you farm Starshards after unlocking Ascension (v1.1.6)?",
            "Run your up to 3 daily Ascension quests (80 Starshards each) using Auto Skill—never Quick Hunt or Full Auto—so you walk into blue star and purple Starshard beacons. Add one manual Eternal Tower clear from Floor 161-164+ with x2 Rewards (120 Starshards) and your daily World League run (up to 100 Starshards).",
            f"{BASE}runes-forge/",
            "Check Ch.40-45 Exalted Rune prerequisites",
        ),
    ]

    main_html = (
        '<div class="ms-wrap ms-guide"><article class="ms-article">\n'
        '  <header class="article-head">\n'
        '    <p class="article-kicker">Mythic Survivors &middot; Beginner, Merging &amp; Daily Routine</p>\n'
        '    <h1>Mythic Survivors Beginner Guide, Merging &amp; Daily Routine</h1>\n'
        f'    <p class="byline">Megabonk.org &middot; Updated {escape(data["updated"])} &middot; Store &amp; Wiki v{escape(data["wiki_version"])}</p>\n'
        "  </header>\n"
        '  <div class="answer"><p><strong>First 30 minutes &amp; core progression rules (v1.1.6):</strong></p>'
        '<ol><li><strong>Push Campaign chapters first</strong>—almost every system unlocks between Chapters 2 and 10, and Chapter 15+ scales gold (+4%) and gems (+2%) per chapter.</li>'
        '<li><strong>Keep Eternal Tower right behind Campaign</strong>—from Chapter 3 onward, each new chapter requires clearing its paired Eternal Tower floor set.</li>'
        '<li><strong>Upgrade slots freely &amp; merge gear to Divine first</strong>—slot upgrades transfer automatically when swapping items, and Divine rank is the biggest stat spike.</li>'
        '<li><strong>Start Forge upgrades at Chapter 9</strong>—keep one upgrade timer running nonstop so crafts feed merges and late-game Exalted Runes.</li>'
        '<li><strong>Main one class to Lv.100 first</strong> (Warlord for Ch.1-35 safety), then level a second class to Lv.100 for permanent account-wide Class Mastery.</li>'
        '<li><strong>Add friends &amp; join a guild at Ch.8</strong>—Friend Gifts pay up to 100 free gems/day (5 &times; 20), and Guild Research bonuses apply to every member.</li></ol></div>\n'
        f'  {h["toc_bar"]([("merging", f"Merging & Advanced Merge ({n_merge} Steps)"), ("slot-costs", "Slot Upgrade Costs (Lv.1-600)"), ("daily-routine", "10/30/50-Min Daily Routine"), ("class-trail", "Class Trail 45,000-Pt Plan"), ("ascension", "v1.1.6 Ascension & Starshards"), ("faq", "FAQ")])}\n'
        '  <section id="merging">\n'
        f'    <h2>Equipment Merging &amp; Advanced Merge Table (All {n_merge} Rank Steps)</h2>\n'
        f'    {h["shot_figure"]("/assets/mythic-survivors/promo/hero-main-1280.webp", "Mythic Survivors hero preparing at the golden rune portal for campaign and forge progression", eager=True)}\n'
        '    <div class="prose-col"><p>At the Blacksmith, <strong>Quick Merge</strong> and <strong>Advanced Merge</strong> batch multiple sequential merges automatically. Keep spare items of each slot as merge fillers before salvaging for Embers—an Epic or Legendary filler is worth far more than its raw salvage Embers. Items locked in Mode Sets cannot be used as fillers or salvaged until removed, and Quick Merge prioritizes locked items above Epic.</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Rank Upgrade</th><th>Same Item Copies</th><th>Any Same-Slot Filler</th><th>Or Slot Materials Instead</th></tr></thead>'
        f'<tbody>{merge_rows}</tbody></table></div>\n'
        '    <p class="muted-note">Exalted Divine is the top Blacksmith merge rank. After Ascension (v1.1.6), S-Tier signature weapons (Wyrmfrost Bow, Dreadwyrm Greatsword, Chordbreaker Axe, Voidcall Staff, Dusk Chain, Soul Talismans) and Ascended S weapons can ascend one rank higher to <strong>Ascended Divine</strong> for <strong>30,000 Starshards</strong> (+50% base Damage, HP, and Armor; armor and shields cannot ascend).</p>\n'
        "  </section>\n"
        '  <section id="slot-costs">\n'
        f'    <h2>Equipment Slot Upgrade Costs (All {n_slots} Rank Caps + Divine Scrolls)</h2>\n'
        '    <div class="prose-col"><p>You wear <strong>8 equipment pieces</strong> (weapon, shield, head, chest, legs, hands, feet, back). Upgrading with gold and scrolls levels the <strong>slot</strong>, never the individual item—so swapping in a newly merged S-Tier piece instantly uses your slot level up to that item&rsquo;s rank cap. Past <strong>Lv.560</strong> (Exalted Divine), <strong>Divine Scrolls</strong> (up to 3/day from Chapter 40+ bosses and the Guild Shop) push slots from <strong>Lv.560 to Lv.600</strong> for up to +25% bonus Damage, HP, and Armor.</p></div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Rank Cap</th><th>Slot Levels</th><th>Step Gold</th><th>Upgrade Scrolls</th><th>Cumulative Gold (from Lv.1)</th></tr></thead>'
        f'<tbody>{slot_rows}</tbody></table></div>\n'
        "  </section>\n"
        '  <section id="daily-routine">\n'
        '    <h2>Daily Routine &amp; Reset Schedule (00:00 UTC)</h2>\n'
        '    <div class="prose-col"><p>Daily tasks, Bonus Runs, shop stock, Arena tickets, and Guild Tasks reset at <strong>00:00 UTC</strong>; weekly quests, Arena season, Maze Shop, and Guild War reset <strong>Monday 00:00 UTC</strong>. Always attempt your next Campaign chapter and Eternal Tower floor first (a defeat still pays and does not consume Bonus Runs), then run the daily plan that fits your time:</p></div>\n'
        '    <div class="card-grid-3">\n'
        '      <div class="info-card"><h3>Fastest Plan (~10 min)</h3><ul>'
        '<li>Claim Login, Hunt (caps at 24h), Daily Gift (10 gems), free Ad Shop, free chests, 5 Friend Gifts (100 gems), and free Guild Donation.</li>'
        '<li>Win today&rsquo;s rotating modes with <strong>&times;2 Rewards</strong> (first daily win pays 3 Sweep Tickets).</li>'
        '<li>Spend Sweep Tickets on Tower attempts 1-12 (1-4 pay &times;2; 5-8 pay &times;1.2; 9-12 pay &times;0.8; stop past 12).</li>'
        '<li>Run 5 Quick Hunts (&times;1.5 Bonus Runs), spend Arena tickets (top-up only refills <em>to</em> 5, never stacks), and claim Guild Tasks before 00:00 UTC.</li></ul></div>\n'
        '      <div class="info-card"><h3>Mid Plan (~30 min)</h3><ul>'
        '<li>Everything in the 10-minute plan, plus play Eternal Tower manually from <strong>Floor 137+</strong> as Replays.</li>'
        '<li>Use <strong>&times;2 Rewards &amp; XP</strong> on Tower wins (doubles key bundles too; first 4 Replay/Sweep wins count toward key bundles).</li>'
        '<li>Sweep remaining attempts with Sweep Tickets after &times;2 charges run out.</li></ul></div>\n'
        '      <div class="info-card"><h3>Long Plan (~50 min+)</h3><ul>'
        '<li>Play your 5 &times;1.5 Bonus Runs manually on your fastest cleared chapter (Ch.35+ all replay at the same rate; Ch.40+ bosses drop up to 3 Divine Scrolls/day) using &times;2 speed + Auto Play for gear drops &amp; Class XP.</li>'
        '<li>Keep a Forge upgrade running and clear missed 3-star chapter bonuses for one-time gems.</li></ul></div>\n'
        '    </div>\n'
        "  </section>\n"
        '  <section id="class-trail">\n'
        '    <h2>Class Trail Roadmap (45,000 Points for Reaver &amp; Druid)</h2>\n'
        '    <div class="prose-col"><p>Class Trail appears after Chapter 5 and opens after <strong>Chapter 10</strong> as a 28-day dice board (starting with 10 free dice; free Event Pass grants 3 dice/day and 5 on days 7/14/21/28, plus Daily Gift &amp; Watch &amp; Win). Points past 45,000 carry over to the second class trail, and after both unlock the board becomes the seasonal Treasure Trail.</p></div>\n'
        '    <div class="card-grid-2">\n'
        f'      <div class="info-card"><div class="compare-head">{h["img_tag"]("/assets/mythic-survivors/classes/reaver.webp", "", cls="class-icon-sm")}{h["img_tag"]("/assets/mythic-survivors/weapons/dusk-chain.webp", "", cls="item-icon")}<div><h3>Reaver Trail (45,000 pts)</h3><div class="muted-note">Unlocks Celestial Dusk Chain &amp; 36-pt Melee Tree</div></div></div><p>Best first pick for safer high-chapter farming with 30% melee damage reduction and +15% Crit Damage Lv.100 Mastery. <a href="{BASE}reaver-build/">See 36-point Reaver builds</a>.</p></div>\n'
        f'      <div class="info-card"><div class="compare-head">{h["img_tag"]("/assets/mythic-survivors/classes/druid.webp", "", cls="class-icon-sm")}{h["img_tag"]("/assets/mythic-survivors/weapons/soul-talismans.webp", "", cls="item-icon")}<div><h3>Druid Trail (45,000 pts)</h3><div class="muted-note">Unlocks Celestial Soul Talismans &amp; 36-pt Ranged Tree</div></div></div><p>Best first pick for Boss Battle &amp; Arena PvP with Twin Maw dual-dragon burst and Fairy Ward invulnerability. <a href="{BASE}druid-build/">See 36-point Druid builds</a>.</p></div>\n'
        '    </div>\n'
        '    <div class="table-wrap"><table><thead><tr><th>Point Milestone</th><th>Reward (Scales with Chapter)</th><th>Notes</th></tr></thead><tbody>\n'
        '      <tr><td><strong>3,000 pts</strong></td><td>500 Gems</td><td>Early gem boost</td></tr>\n'
        '      <tr><td><strong>8,000 pts</strong></td><td>2 Legendary Chest Keys</td><td>Save for S-Tier banners</td></tr>\n'
        '      <tr><td><strong>15,000 pts</strong></td><td>5 Legendary Chest Keys</td><td>Mid-season spike</td></tr>\n'
        '      <tr><td><strong>22,500 pts</strong></td><td>5 Legendary Chest Keys</td><td>Seasonal skin override if eligible in Oct-Nov</td></tr>\n'
        '      <tr><td><strong>32,000 pts</strong></td><td>3,000 Gems</td><td>Major F2P gem payout</td></tr>\n'
        '      <tr><td><strong>45,000 pts</strong></td><td>Celestial Dusk Chain (Reaver) or Soul Talismans (Druid)</td><td>Immediately unlocks the chosen advanced class</td></tr>\n'
        '    </tbody></table></div>\n'
        "  </section>\n"
        '  <section id="ascension">\n'
        '    <h2>v1.1.6 Ascension &amp; Starshards Farming Loop</h2>\n'
        '    <div class="card-grid-2">\n'
        '      <div class="info-card"><h3>3 Daily Starshard Sources</h3><ul>'
        '<li><strong>Ascension Quests (80 each &times; up to 3 daily; 400 each weekly):</strong> Replay the named chapter with <strong>Auto Skill</strong> (not Quick Hunt or Full Auto—both skip beacons) and walk into the blue star and purple Starshard beacons.</li>'
        '<li><strong>Eternal Tower Floor 161-164+ (120 Starshards):</strong> Win one tower set manually and take it with &times;2 Rewards &amp; XP.</li>'
        '<li><strong>World League (up to 100 Starshards/day):</strong> Your longest daily survival run pays Starshards directly.</li></ul></div>\n'
        '      <div class="info-card"><h3>5 Common Beginner Mistakes to Avoid</h3><ul>'
        '<li><strong>Hoarding 5+ Arena tickets:</strong> Daily refill only tops up <em>to</em> 5; spend tickets daily or lose free entries.</li>'
        '<li><strong>Sweeping Tower past attempt 12:</strong> Attempts 13+ pay almost nothing—save Sweep Tickets for tomorrow.</li>'
        '<li><strong>Salvaging Divine gear too early:</strong> Keep Divine pieces for merges until your equipped set is finished.</li>'
        '<li><strong>Splitting Class XP across 4 classes early:</strong> Secondary classes level slower while your main is high—push one main to Lv.100 first.</li>'
        '<li><strong>Missing 00:00 UTC Guild Task claims:</strong> Completed Guild Tasks vanish at daily reset if left unclaimed.</li></ul></div>\n'
        '    </div>\n'
        f'    <p class="prose-col">Ready to optimize your build? Check our <a href="{BASE}best-class/">Best Class guide</a>, jump straight into <a href="{BASE}archer-build/">Archer</a> / <a href="{BASE}mage-build/">Mage</a> loadouts, or claim freebies on <a href="{BASE}codes/">Gift Codes</a>.</p>\n'
        "  </section>\n"
        f'  {h["faq_section"](faqs)}\n'
        "</article></div>\n"
    )

    title = "Mythic Survivors Beginner Guide, Merging & Daily Routine"
    desc = (
        f"Mythic Survivors v{data['wiki_version']} beginner tips, {n_merge}-rank equipment merging & Advanced Merge "
        "table, slot upgrade costs, 10-min daily routine, Class Trail & Ascension."
    )
    html = h["shell"](
        f"{BASE}beginners-guide/",
        title,
        desc,
        main_html,
        "/assets/mythic-survivors/promo/hero-main-800.webp",
        fmt="beginner",
    )
    return html, [q for q, _, _, _ in faqs]
