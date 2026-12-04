"""Page-scoped editorial presentation; retain raw evidence in source modules."""
from pathlib import Path
from html import escape
import json,re
ROOT=Path(__file__).resolve().parents[1]
REF=re.compile(r'<sup class="ref"><a href="#source-(\d+)"[^>]*>.*?</a></sup>')
NATURAL={'','beginners-guide','play','ru/play','de/play','zh-hant/play'}

NOVEMBER_UPDATES = {
 'zones-bosses': ('Onyxia’s Lair, Scholomance and encounter timers',
  '<p>Onyxia’s Lair (subtitled <em>The Broodmother’s Den</em>) is a separate raid encounter added in v0.147.0 and carried into v0.148.0. It does not use the twelve-zone class unlock ladder and has no Hyper Mode. Runs open with a prelude phase before Onyxia wakes, alongside Onyxian Whelps, Onyxian Warders, Blackscale Pursuers, Cinder Warders, Brood Marshals and Blackscale Executioners. When Onyxia flies for Deep Breath, hide behind the lair’s Lava Rock cover to survive.</p><p>Standard zones still include Scholomance (<em>The Great Ossuary</em>, Darkmaster Gandling) beyond the earlier twelve-zone table below. For standard zones, clearing Heroic V unlocks Hyper Mode: bosses arrive in half the time, guardians return twice as fast, mobs scale twice as fast and rewards stay the same. Check the selected mode before relying on the earlier standard-mode Elwynn clock.</p>'),
 'heroic-difficulty': ('Onyxia’s Lair: Heroic I–IX and Oblivion',
  '<p>Standard zones stop at Heroic V (which also governs class gear star caps and Hyper Mode), whereas the Onyxia’s Lair raid uses a separate ladder: Normal, Heroic I through Heroic IX, and Oblivion. Onyxia’s Lair has no Hyper Mode.</p><ul><li><strong>Account-wide tier unlocks:</strong> beating a raid tier with any class opens the next tier for your entire account.</li><li><strong>Heroic I–IX scaling:</strong> no Heroic level shortens Onyxia’s warnings or timers. Higher tiers thicken the brood swarms (+8%, +16%, +24% and +32%, with +25% enemy movement speed—never attack speed—at the top brood step) and add bonus stats to Onyxia herself (+20% health / +8% damage, then +40% health / +18% damage).</li><li><strong>Oblivion:</strong> a single-attempt gauntlet of five minutes of whelps, then Emberstrife, Judgment of the Black Flight and Onyxia at her fiercest. Every telegraphed attack executes, and no one is revived.</li><li><strong>Co-op gate:</strong> every player in a party—including the host—must already have the chosen Heroic tier unlocked on their account before the run can start.</li></ul>'),
 'armory': ('Raid Reliquary, Shroud cloak and Tier 0.5 checks',
  '<p>Armory now includes the <strong>Raid Reliquary</strong>, visited between runs to spend <strong>Echoes of the Vanquished</strong> earned from every victory over Onyxia (higher raid tiers pay more). Everything in the Reliquary is account-wide across every hero and class.</p><ul><li><strong>Shroud of the Fallen Broodmother:</strong> your first Normal victory over Onyxia awards this account-wide cloak at Rank 0. Higher raid clears unlock Ranks 1 through 10 to buy with Echoes. Wear or remove it in the Raid Reliquary; its bonuses apply on every run while worn, and each rank’s stats represent the full bonus rather than stacking with earlier ranks.</li><li><strong>Shroud passives:</strong> <em>Broodfire</em> splashes fire onto nearby enemies on critical hits; <em>Blackscale Heart</em> wraps you in a shield after a blow takes a fifth or more of your health; <em>Tyrant’s Brand</em> brands enemies to take more of your damage; and <em>Sovereign of the Black Brood</em> makes a sustained brand erupt for stored damage.</li><li><strong>Reliquary cosmetics (looks only, one per slot):</strong> Companions (Mini Ragnaros, Mini Hakkar, Mini Kel’Thuzad, Mini Ouro, Mini Thaddius—follow only; they never fight or fetch), Headpieces (Helm of Endless Rage, Mish’undare, Glacial Headdress, Foror’s Eyepatch), Cloaks (Cloak of Consumption, Cloak of Firemaw, Elementium Threaded Cloak, Cloak of the Golden Hive, Cloak of the Necropolis—keep the stats of your worn cloak, including the Shroud), and Weapon Illusions (listed as Coming Soon).</li></ul><p>For standard Armory gear, Tier 0.5 zone drops remain class-specific with one piece possible per boss and missing-piece priority until both are collected, while Darkmaster Gandling’s weapons drop together. Inspect Drop Tables for your class before farming a missing slot.</p>'),
 'achievements-rewards': ('Onyxia’s Lair raids, Scholomance and The Insane',
  '<p>Achievements now include a dedicated <strong>Raid</strong> section led by <strong>Onyxia’s Lair</strong>, grouped into Difficulty Victories (Heroic I–IX and Oblivion), Shroud Milestones (Normal Rank 0 plus Ranks 1–10), Solo Challenges (solo Heroic III/V/IX clears, solo Oblivion, 15-minute Emberstrife and 2-minute Last Stand), Party Challenges (no-death 2–4 player clears, 5-player tower and Double Extinction circle splits) and Special Challenges (Deep Breath behind cover, DoT killing blow, 10,000 whelps in one Heroic III–IX attempt, Black Whelpling companion clear, Shattered Earth and 20-wave Dance of the Broodmother no-hit clears). Molten Core, Zul’Gurub, Blackwing Lair and Naxxramas appear as raid filters without separate raid achievements yet; Naxxramas zone victories remain under Zones.</p><p>Keep reward followers separate from raid cosmetics: the basic Rewards companion fetches coins and XP wisps, while Raid Reliquary mini-boss companions are pure looks that never fight or fetch.</p><ul><li><strong>Scholomance collection:</strong> eight Tier 0.5 armour pieces plus the full fixed Gandling weapon reward for each of nine classes.</li><li><strong>Yes, I am prepared!:</strong> solo Scholomance Heroic V with all nine classes using Tier 0.5 set bonuses and matching specialization talents.</li><li><strong>The Insane:</strong> at least 40 minutes in Naxxramas Heroic V with at least two other players and no deaths (revives do not remove a death); tied to the Unholy weapon glow.</li><li><strong>Notable co-op &amp; modifier challenges:</strong> <em>Jurassic Pack</em> requires clearing Un’Goro Crater in co-op with 5 Hunters; <em>Against All Odds</em> (any zone) and <em>The Old Gods Have No Friends</em> (C’Thun) require a co-op win with all four enemy difficulty modifiers at maximum.</li></ul>'),
 'co-op': ('Raid unlock checks, host loss and late joins',
  '<p>Before launching a Heroic zone or Onyxia’s Lair raid in co-op, the client checks every party member’s account unlock state. If either the host or any teammate has not opened that Heroic tier for the selected zone, the run refuses to start and names who is missing the unlock.</p><ul><li><strong>Host disconnect in raids:</strong> if an Onyxia’s Lair attempt is lost with its host, the run grants no rewards.</li><li><strong>Oblivion revive rule:</strong> on Onyxia’s Lair Oblivion, every telegraphed attack executes and no one is revived—do not rely on standard co-op revives.</li><li><strong>Late joins and card timers:</strong> a hero that takes too long to enter sits out the current run and joins the next one, and a card is selected automatically if a player takes too long to pick. Read party chat before retrying or assuming lost progress.</li></ul>'),
 'patch-notes': ('Returning-player checks for v0.148.0',
  '<p>Original client v0.147.0 / v0.148.0 introduced the Onyxia’s Lair raid, Heroic I–IX and Oblivion tiers, and the Armory Raid Reliquary. Start with the guide that affects your next run:</p><ul><li><a href="/azeroth-survivors/zones-bosses/#november-review">Onyxia’s Lair and timers</a> — prelude, Lava Rock Deep Breath cover, no Hyper Mode, plus Scholomance and standard-zone Hyper Mode rules.</li><li><a href="/azeroth-survivors/heroic-difficulty/#november-review">Raid Heroic I–IX and Oblivion</a> — account-wide tier unlocks, swarm/Onyxia scaling, fixed boss timers and Oblivion’s no-revive execution rules.</li><li><a href="/azeroth-survivors/armory/#november-review">Raid Reliquary and Shroud cloak</a> — Echoes of the Vanquished, Rank 0–10 Shroud of the Fallen Broodmother, four Shroud passives and pure cosmetics.</li><li><a href="/azeroth-survivors/achievements-rewards/#november-review">Raid achievements and companions</a> — Onyxia’s Lair categories, non-fetching Reliquary companions, Scholomance and The Insane.</li><li><a href="/azeroth-survivors/co-op/#november-review">Co-op raid gates and host loss</a> — account unlock checks for every party member, no rewards on host loss and Oblivion’s no-revive rule.</li></ul><p>Class ability names, racial values and core talent tooltips did not change between v0.145.2 and v0.148.0; individual class build pages keep their recorded review scope.</p>'),
}

def editorial(path,text):
 records=json.loads((ROOT/'data/azeroth-editorial.json').read_text(encoding='utf8'))
 key=path.lstrip('/')+'index.html'
 if key not in records:return text
 slug=path.removeprefix('/azeroth-survivors/').strip('/')
 record=records[key]
 section=re.search(r'<section[^>]*id="sources"[^>]*>.*?</section>',text,re.S)
 assert section,path
 entries={x['id']:x for x in record['sources']}
 links={};items=[]
 for n,body in re.findall(r'<li[^>]*id="source-(\d+)"[^>]*>(.*?)</li>',section[0],re.S):
  link=re.search(r'<a\b.*?</a>',body,re.S)[0];url=re.search(r'href="([^"]+)"',link)[1]
  e=entries[n];assert e['url']==url,(path,n,url)
  links[n]=link
  if slug!='' or int(n)<4:
   items.append(f'<li id="source-{n}">{link} · {escape(e["summary"])}</li>')
 heading={'ru/play':'Источники','ru/builds':'Источники','de/play':'Quellen','zh-hant/play':'檢查依據'}.get(slug,'Sources &amp; checks')
 tag='ul' if slug in NATURAL else 'ol'
 # Keep the existing copyright attribution, without the repeated acquisition log.
 credit='<p class="icon-credit">Warcraft artwork © Blizzard Entertainment.</p>' if 'class="icon-credit"'in section[0] else ''
 source=f'<section class="sources" id="sources"><h2>{heading}</h2>{credit}<{tag}>'+''.join(items)+f'</{tag}></section>'
 text=text[:section.start()]+source+text[section.end():]
 if slug in NATURAL:
  # Home entity comparisons need their specific source; basic entry facts already
  # have an explicit original-host action link. Keep distinct evidence adjacent.
  linked=set()
  def natural(m):
   n=m[1]
   if slug=='' and int(n)>=4:
    anchor='' if n in linked else f' id="source-{n}"'
    linked.add(n)
    return f' <span class="source-link"{anchor}>('+links[n]+')</span>'
   return ''
  text=REF.sub(natural,text)
 else:
  def paragraph(m):
   seen=set()
   def once(ref):
    if ref[1]in seen:return ''
    seen.add(ref[1]);return ref[0]
   return REF.sub(once,m[0])
  text=re.sub(r'<p\b[^>]*>.*?</p>',paragraph,text,flags=re.S)
 text=text.replace('These links open the original host; the top Play entry uses the separately labelled third-party provider.', 'These links and the top Play guide lead to Aethus’s original game. Keep a backup before changing hosts.')
 text=text.replace('The screenshot below records an earlier original-client menu, with its version and capture date.', 'The screenshot shows the original v0.130.0 menu captured on 30 October 2026.')
 if slug in NOVEMBER_UPDATES:
  title,body=NOVEMBER_UPDATES[slug]
  addition=f'<section id="november-review"><h2>{title}</h2>{body}</section>'
  text=re.sub(r'<p class="meta">.*?</p>','<p class="meta">Megabonk.org · Updated 4 December 2026 · Patch 0.148.0</p>',text,count=1,flags=re.S)
  text=text.replace('<strong>On this page</strong>','<strong>On this page</strong><a href="#november-review">'+title+'</a>',1)
  text=re.sub(r'(<article class="prose">.*?)(<section\b)',lambda m:m[1]+addition+m[2],text,count=1,flags=re.S)
  if slug=='zones-bosses':
   text=text.replace('Original-game progression route','Earlier standard-mode progression route (30 October)')
   text=text.replace('these twelve original zones','this earlier twelve-zone capture')
 return text
