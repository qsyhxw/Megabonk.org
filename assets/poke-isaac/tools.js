/* PokéIsaac interactive calculators & clipboard helper (stdlib-free, pure integer/rational math). */
(function () {
  'use strict';

  var TYPE_NAMES = [
    'normal', 'fire', 'water', 'electric', 'grass', 'ice',
    'fighting', 'poison', 'ground', 'flying', 'psychic', 'bug',
    'rock', 'ghost', 'dragon', 'dark', 'steel', 'fairy'
  ];

  var TYPE_LABEL = {
    normal: 'Normal', fire: 'Fire', water: 'Water', electric: 'Electric',
    grass: 'Grass', ice: 'Ice', fighting: 'Fighting', poison: 'Poison',
    ground: 'Ground', flying: 'Flying', psychic: 'Psychic', bug: 'Bug',
    rock: 'Rock', ghost: 'Ghost', dragon: 'Dragon', dark: 'Dark',
    steel: 'Steel', fairy: 'Fairy'
  };

  /* Exact client chart from pokeisaac.js v1.2.0-29ea0a98 (no immunities: 2 -> 1.5x, 0.5 -> 0.67x). */
  var CHART = {
    normal: { rock: 0.5, ghost: 0.5, steel: 0.5 },
    fire: { grass: 2, ice: 2, bug: 2, steel: 2, fire: 0.5, water: 0.5, rock: 0.5, dragon: 0.5 },
    water: { fire: 2, ground: 2, rock: 2, water: 0.5, grass: 0.5, dragon: 0.5 },
    electric: { water: 2, flying: 2, electric: 0.5, grass: 0.5, dragon: 0.5, ground: 0.5 },
    grass: { water: 2, ground: 2, rock: 2, fire: 0.5, grass: 0.5, poison: 0.5, flying: 0.5, bug: 0.5, dragon: 0.5, steel: 0.5 },
    ice: { grass: 2, ground: 2, flying: 2, dragon: 2, fire: 0.5, water: 0.5, ice: 0.5, steel: 0.5 },
    fighting: { normal: 2, ice: 2, rock: 2, dark: 2, steel: 2, poison: 0.5, flying: 0.5, psychic: 0.5, bug: 0.5, ghost: 0.5, fairy: 0.5 },
    poison: { grass: 2, fairy: 2, poison: 0.5, ground: 0.5, rock: 0.5, ghost: 0.5, steel: 0.5 },
    ground: { fire: 2, electric: 2, poison: 2, rock: 2, steel: 2, grass: 0.5, bug: 0.5, flying: 0.5 },
    flying: { grass: 2, fighting: 2, bug: 2, electric: 0.5, rock: 0.5, steel: 0.5 },
    psychic: { fighting: 2, poison: 2, psychic: 0.5, dark: 0.5, steel: 0.5 },
    bug: { grass: 2, psychic: 2, dark: 2, fire: 0.5, fighting: 0.5, poison: 0.5, flying: 0.5, ghost: 0.5, steel: 0.5, fairy: 0.5 },
    rock: { fire: 2, ice: 2, flying: 2, bug: 2, fighting: 0.5, ground: 0.5, steel: 0.5 },
    ghost: { psychic: 2, ghost: 2, dark: 0.5, normal: 0.5 },
    dragon: { dragon: 2, steel: 0.5, fairy: 0.5 },
    dark: { psychic: 2, ghost: 2, fighting: 0.5, dark: 0.5, fairy: 0.5 },
    steel: { ice: 2, rock: 2, fairy: 2, fire: 0.5, water: 0.5, electric: 0.5, steel: 0.5 },
    fairy: { fighting: 2, dragon: 2, dark: 2, fire: 0.5, poison: 0.5, steel: 0.5 }
  };

  var PASSIVES = {
    normal: '+2 Luck (advances item tiers by 4 floors)',
    fire: 'Burn over time (+0.6 DMG)',
    water: 'Knockback shots (+2 HP)',
    electric: 'Chain lightning (faster fire rate)',
    grass: 'Piercing shots (+100 Range)',
    ice: 'Slows enemies on hit',
    fighting: '+10% innate crit (+0.8 DMG, -60 Range)',
    poison: 'Poison over time (+1 Luck)',
    ground: 'Larger knockback shots (+2 HP, +0.3 DMG)',
    flying: 'High movement speed (+0.6 Speed)',
    psychic: 'Homing shots (+1 Shot Speed, +1 Luck)',
    bug: 'Faster fire rate (+0.2 Speed)',
    rock: 'Larger knockback shots (+2 HP, +0.4 DMG)',
    ghost: 'Shots pass through rocks (+0.3 Speed, -2 HP)',
    dragon: 'High base stats (+2 HP, +0.6 DMG)',
    dark: '+10% innate crit (+0.4 DMG, +1 Luck)',
    steel: 'Stun shots (+2 HP, +0.4 DMG)',
    fairy: 'Charm stun (+2 Luck, +1 HP)'
  };

  function clampInt(val, min, max, fallback) {
    var n = parseInt(String(val), 10);
    if (isNaN(n)) return fallback;
    if (n < min) return min;
    if (n > max) return max;
    return n;
  }

  function setSelectSafe(select, val) {
    if (!select || val == null) return false;
    var target = String(val).trim().toLowerCase();
    for (var i = 0; i < select.options.length; i++) {
      if (String(select.options[i].value).toLowerCase() === target) {
        select.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  /* 1. Safe clipboard copy for codes & commands (strict boolean fallback, never fakes Copied). */
  function initCopyButtons() {
    var btns = document.querySelectorAll('[data-copy-text]');
    for (var i = 0; i < btns.length; i++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var text = btn.getAttribute('data-copy-text') || '';
          var orig = btn.getAttribute('data-orig-label') || btn.textContent;
          btn.setAttribute('data-orig-label', orig);
          function ok() {
            btn.textContent = 'Copied';
            setTimeout(function () { btn.textContent = orig; }, 1800);
          }
          function fail() {
            var codeEl = btn.closest('tr') ? btn.closest('tr').querySelector('code') : null;
            if (codeEl && window.getSelection && document.createRange) {
              try {
                var range = document.createRange();
                range.selectNodeContents(codeEl);
                var sel = window.getSelection();
                sel.removeAllRanges();
                sel.addRange(range);
              } catch (e) {}
            }
            btn.textContent = 'Copy manually';
            setTimeout(function () { btn.textContent = orig; }, 2400);
          }
          function legacyCopy() {
            var ta = document.createElement('textarea');
            try {
              ta.value = text;
              ta.setAttribute('readonly', '');
              ta.style.position = 'fixed';
              ta.style.left = '-9999px';
              document.body.appendChild(ta);
              ta.select();
              var copied = document.execCommand && document.execCommand('copy') === true;
              if (copied) ok(); else fail();
            } catch (e) {
              fail();
            } finally {
              if (ta.parentNode) ta.parentNode.removeChild(ta);
            }
          }
          if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
            try {
              var p = navigator.clipboard.writeText(text);
              if (p && typeof p.then === 'function') {
                p.then(ok, legacyCopy);
              } else {
                legacyCopy();
              }
            } catch (e) {
              legacyCopy();
            }
          } else {
            legacyCopy();
          }
        });
      })(btns[i]);
    }
  }

  /* 2. Evolution XP & Level Calculator (exact integer/rational math). */
  function initEvoCalc() {
    var root = document.getElementById('evo-calc');
    if (!root) return;
    var elChain = document.getElementById('evo-chain');
    var elLevel = document.getElementById('evo-level');
    var elFloor = document.getElementById('evo-floor');
    var elMode = document.getElementById('evo-mode');
    var elRole = document.getElementById('evo-role');
    var elAmigo = document.getElementById('evo-amigo');
    var outTarget = document.getElementById('evo-out-target');
    var outXp = document.getElementById('evo-out-xp');
    var outKills = document.getElementById('evo-out-kills');
    var outRate = document.getElementById('evo-out-rate');
    var outStatus = document.getElementById('evo-calc-status');

    function xpNeeded(fromLv, toLv) {
      var total = 0;
      for (var lv = fromLv; lv < toLv; lv++) {
        total += 4 + 2 * lv;
      }
      return total;
    }

    function ligaScaleFloor(stageOneBased) {
      var idx = clampInt(stageOneBased, 1, 13, 1) - 1;
      return idx < 8 ? 2 * idx : (idx - 8 + 16);
    }

    function update() {
      var chain = elChain ? elChain.value : '3stage-1';
      var targetLv = chain === '3stage-2' ? 32 : (chain === '2stage' ? 20 : 14);
      var curLv = clampInt(elLevel ? elLevel.value : 1, 1, 59, 1);
      if (elLevel) elLevel.value = String(curLv);
      var isLiga = elMode && elMode.value === 'liga';
      var maxInput = isLiga ? 13 : 46;
      var floorNum = clampInt(elFloor ? elFloor.value : 1, 1, maxInput, 1);
      if (elFloor) {
        elFloor.max = String(maxInput);
        elFloor.value = String(floorNum);
      }
      var amigoPct = clampInt(elAmigo ? elAmigo.value : 0, 0, 30, 0);
      if (elAmigo) elAmigo.value = String(amigoPct);
      var role = elRole ? elRole.value : 'active';

      var need = curLv >= targetLv ? 0 : xpNeeded(curLv, targetLv);
      /* Exact client scaleFloor() from pokeisaac.js:
         Classic: zero-based scaleFloor = min(45, floorNum - 1) (supports 0..45)
         Indigo League: Liga.effFloor(idx) = idx < 8 ? 2*idx : idx - 8 + 16 (Gym 1..8 -> 0..14, Elite 4 -> 16..19, Champion -> 20)
         floorMult = (1000 + 85 * scaleFloor) / 1000
         modeMult = isLiga ? 18 / 10 : 1
         roleMult = active: 100/100, bench: 35/100, share: 70/100
         amigoMult = (100 + amigoPct) / 100
      */
      var scaleFloor = isLiga ? ligaScaleFloor(floorNum) : Math.min(45, floorNum - 1);
      var floorNumInt = 1000 + 85 * scaleFloor;
      var modeNum = isLiga ? 18 : 10;
      var roleNum = role === 'bench' ? 35 : (role === 'share' ? 70 : 100);
      var amigoNum = 100 + amigoPct;
      var xpNum = floorNumInt * modeNum * roleNum * amigoNum;
      var xpDen = 1000 * 10 * 100 * 100; /* 100,000,000 */

      /* Ceiling kills needed: ceil(need * xpDen / xpNum) */
      var enemyKills = need === 0 ? 0 : Math.floor((need * xpDen + xpNum - 1) / xpNum);
      var bossNum = xpNum * 12;
      var bossKills = need === 0 ? 0 : Math.floor((need * xpDen + bossNum - 1) / bossNum);

      /* Format XP per enemy to 3 decimal places for exactness */
      var xpThousandths = Math.round((xpNum * 1000) / xpDen);
      var xpStr = Math.floor(xpThousandths / 1000) + '.' + String(xpThousandths % 1000).padStart(3, '0');

      var stageLabel = isLiga
        ? (floorNum <= 8 ? 'Gym ' + floorNum + '/8' : (floorNum <= 12 ? 'Elite Four ' + (floorNum - 8) + '/4' : 'Champion')) + ' (scaleFloor ' + scaleFloor + ')'
        : 'Effective floor ' + floorNum + ' (scaleFloor ' + scaleFloor + ')';

      outTarget.textContent = 'Lv ' + targetLv;
      outXp.textContent = need + ' XP';
      outRate.textContent = xpStr + ' XP / enemy';
      outKills.textContent = need === 0
        ? 'Already at or above Lv ' + targetLv
        : enemyKills + ' regular enemies (or ~' + bossKills + ' standard bosses)';
      if (outStatus) {
        outStatus.textContent = need === 0
          ? 'Evolution level already reached at Lv ' + curLv + '.'
          : 'From Lv ' + curLv + ' to Lv ' + targetLv + ' requires ' + need + ' XP at ' + stageLabel + '.';
      }
    }

    [elChain, elLevel, elFloor, elMode, elRole, elAmigo].forEach(function (el) {
      if (el) {
        el.addEventListener('input', update);
        el.addEventListener('change', update);
      }
    });
    update();
  }

  /* 3. Luck & Item Tier Unlock Calculator (exact integer math + Indigo League scaleFloor). */
  function initLuckCalc() {
    var root = document.getElementById('luck-calc');
    if (!root) return;
    var elMode = document.getElementById('luck-mode');
    var elFloor = document.getElementById('luck-floor');
    var elLuck = document.getElementById('luck-stat');
    var elPecha = document.getElementById('luck-pecha');
    var outTier = document.getElementById('luck-out-tier');
    var outEff = document.getElementById('luck-out-eff');
    var outUnlock = document.getElementById('luck-out-unlock');
    var outDrops = document.getElementById('luck-out-drops');
    var outStatus = document.getElementById('luck-calc-status');

    function ligaScaleFloor(stageOneBased) {
      var idx = clampInt(stageOneBased, 1, 13, 1) - 1;
      return idx < 8 ? 2 * idx : (idx - 8 + 16);
    }

    function update() {
      var isLiga = elMode && elMode.value === 'liga';
      var maxFloor = isLiga ? 13 : 46;
      var floorNum = clampInt(elFloor ? elFloor.value : 1, 1, maxFloor, 1);
      if (elFloor) {
        elFloor.max = String(maxFloor);
        elFloor.value = String(floorNum);
      }
      var baseLuck = clampInt(elLuck ? elLuck.value : 0, -5, 15, 0);
      if (elLuck) elLuck.value = String(baseLuck);
      var pecha = elPecha && elPecha.checked ? 1 : 0;
      var totalLuck = baseLuck + pecha;

      /* Client formula in pokeisaac.js:
         scaleFloor = Classic: floorNum - 1 (0-based; special maps may use floorDef.eff)
                    = Indigo League: idx < 8 ? 2*idx : idx - 8 + 16
         t = scaleFloor + 1 + 2 * totalLuck
         TIER_FLOOR = [0, 1, 4, 9, 15]
      */
      var scaleFloor = isLiga ? ligaScaleFloor(floorNum) : (floorNum - 1);
      var eff = scaleFloor + 1 + 2 * totalLuck;
      var maxTier = eff >= 15 ? 4 : (eff >= 9 ? 3 : (eff >= 4 ? 2 : 1));

      var t2Floor = Math.max(1, 4 - 2 * totalLuck);
      var t3Floor = Math.max(1, 9 - 2 * totalLuck);
      var t4Floor = Math.max(1, 15 - 2 * totalLuck);

      /* Economy luck is clamped to [-5, +8]:
         killP = 6.0% + 0.5% * c (integer tenths: 60 + 5*c)
         clearP = 40.0% + 2.0% * c (integer tenths: 400 + 20*c)
      */
      var econLuck = Math.max(-5, Math.min(8, totalLuck));
      var killTenths = 60 + 5 * econLuck;
      var clearTenths = 400 + 20 * econLuck;
      var killStr = Math.floor(killTenths / 10) + '.' + (killTenths % 10) + '%';
      var clearStr = Math.floor(clearTenths / 10) + '.' + (clearTenths % 10) + '%';

      var stageTag = isLiga
        ? (floorNum <= 8 ? 'Gym ' + floorNum : (floorNum <= 12 ? 'Elite Four ' + (floorNum - 8) : 'Champion')) + ' (scaleFloor ' + scaleFloor + ')'
        : 'Classic F' + floorNum + ' (scaleFloor ' + scaleFloor + ')';

      outTier.textContent = 'Tier ' + maxTier + ' max';
      outEff.textContent = 'Tier score ' + eff + ' · ' + stageTag + ' · Luck ' + (totalLuck >= 0 ? '+' + totalLuck : totalLuck);
      outUnlock.textContent = 'Classic effective floor unlocks — T2: F' + t2Floor + ' · T3: F' + t3Floor + ' · T4: F' + t4Floor;
      outDrops.textContent = 'Kill drop: ' + killStr + ' · Room clear: ' + clearStr + (totalLuck > 8 ? ' (econ capped at +8 Luck)' : '');
      if (outStatus) {
        outStatus.textContent = stageTag + ' with Luck ' + totalLuck + ' gives tier score ' + eff + ' (up to Tier ' + maxTier + ').';
      }
    }

    [elMode, elFloor, elLuck, elPecha].forEach(function (el) {
      if (el) {
        el.addEventListener('input', update);
        el.addEventListener('change', update);
      }
    });
    update();
  }

  /* 4. 3-Pokémon Team Type Coverage Checker (deduped slots, exact 1.5x / 0.67x no-immunity math). */
  function initTeamChecker() {
    var root = document.getElementById('team-checker');
    if (!root) return;
    var selects = [
      [document.getElementById('slot1-a'), document.getElementById('slot1-b')],
      [document.getElementById('slot2-a'), document.getElementById('slot2-b')],
      [document.getElementById('slot3-a'), document.getElementById('slot3-b')]
    ];
    var outSummary = document.getElementById('team-out-summary');
    var outWarn = document.getElementById('team-out-warn');
    var outSuper = document.getElementById('team-out-super');
    var outBlind = document.getElementById('team-out-blind');
    var outWeak = document.getElementById('team-out-weak');
    var outPassives = document.getElementById('team-out-passives');

    /* Safe query-param prefill via option traversal (never builds CSS selectors). */
    try {
      var params = new URLSearchParams(window.location.search);
      var qKeys = [['t1', 't1b'], ['t2', 't2b'], ['t3', 't3b']];
      for (var q = 0; q < qKeys.length; q++) {
        if (params.has(qKeys[q][0])) setSelectSafe(selects[q][0], params.get(qKeys[q][0]));
        if (params.has(qKeys[q][1])) setSelectSafe(selects[q][1], params.get(qKeys[q][1]));
      }
    } catch (e) {}

    function mulSingle(atk, def) {
      if (!atk || !def) return 100;
      var v = (CHART[atk] || {})[def];
      return v === 2 ? 150 : (v === 0.5 ? 67 : 100);
    }

    function mulDef(atk, def1, def2) {
      var m1 = mulSingle(atk, def1);
      var m2 = def2 ? mulSingle(atk, def2) : 100;
      if (m1 !== 100 && m2 !== 100 && ((m1 > 100) !== (m2 > 100))) return 100;
      var prod = Math.round((m1 * m2) / 100);
      if (prod < 45) return 45;
      if (prod > 225) return 225;
      return prod;
    }

    function update() {
      var warnings = [];
      var uniqueSlots = [];
      var seenSlotKeys = {};
      var attackTypes = {};
      var passiveLines = [];

      for (var i = 0; i < selects.length; i++) {
        var a = selects[i][0] ? selects[i][0].value : '';
        var b = selects[i][1] ? selects[i][1].value : '';
        if (!a) {
          if (b) {
            warnings.push('Slot ' + (i + 1) + ' has a secondary type (' + TYPE_LABEL[b] + ') without a primary type; choose a primary type to include this slot.');
          }
          continue;
        }
        if (b && b === a) {
          warnings.push('Slot ' + (i + 1) + ': secondary type matched primary (' + TYPE_LABEL[a] + '); treated as pure ' + TYPE_LABEL[a] + ' (+50% passive chance).');
          b = '';
        }
        var pair = b ? [a, b].sort().join('+') : a;
        if (seenSlotKeys[pair]) {
          warnings.push('Slot ' + (i + 1) + ' duplicates ' + (b ? TYPE_LABEL[a] + '/' + TYPE_LABEL[b] : TYPE_LABEL[a]) + '; deduplicated from coverage count so duplicate picks do not inflate coverage.');
          continue;
        }
        seenSlotKeys[pair] = true;
        uniqueSlots.push({ a: a, b: b, slotNum: i + 1 });
        attackTypes[a] = true;
        if (b) attackTypes[b] = true;
        if (b) {
          passiveLines.push('Slot ' + (i + 1) + ' (' + TYPE_LABEL[a] + '/' + TYPE_LABEL[b] + '): alternates ' + TYPE_LABEL[a] + ' & ' + TYPE_LABEL[b] + ' shots — ' + PASSIVES[a] + '; ' + PASSIVES[b]);
        } else {
          passiveLines.push('Slot ' + (i + 1) + ' (Pure ' + TYPE_LABEL[a] + ', +50% passive trigger): ' + PASSIVES[a]);
        }
      }

      var atkList = Object.keys(attackTypes);
      var superDef = [];
      var blindDef = [];
      for (var d = 0; d < TYPE_NAMES.length; d++) {
        var defType = TYPE_NAMES[d];
        var best = 0;
        for (var k = 0; k < atkList.length; k++) {
          var m = mulSingle(atkList[k], defType);
          if (m > best) best = m;
        }
        if (best >= 150) superDef.push(TYPE_LABEL[defType]);
        else if (best > 0 && best < 100) blindDef.push(TYPE_LABEL[defType]);
      }

      var sharedWeak = [];
      for (var aIdx = 0; aIdx < TYPE_NAMES.length; aIdx++) {
        var inc = TYPE_NAMES[aIdx];
        var weakCount = 0;
        for (var s = 0; s < uniqueSlots.length; s++) {
          if (mulDef(inc, uniqueSlots[s].a, uniqueSlots[s].b) > 100) weakCount++;
        }
        if (weakCount >= 2) sharedWeak.push(TYPE_LABEL[inc] + ' (hits ' + weakCount + ' slots)');
      }

      if (uniqueSlots.length === 0) {
        outSummary.textContent = '0 / 18 types covered (select at least one primary type).';
        outSuper.textContent = 'None — choose a primary type in Slot 1–3';
        outBlind.textContent = 'Select at least one primary type to evaluate coverage blind spots';
        outWeak.textContent = 'Select at least one primary type to evaluate shared weaknesses';
      } else {
        outSummary.textContent = superDef.length + ' / 18 types hit for 1.5x Super Effective across ' + uniqueSlots.length + ' unique team slot' + (uniqueSlots.length === 1 ? '' : 's') + '.';
        outSuper.textContent = superDef.length ? superDef.join(', ') : 'None';
        outBlind.textContent = blindDef.length ? blindDef.join(', ') : 'None — every defending type takes at least 1.0x neutral damage';
        outWeak.textContent = sharedWeak.length ? sharedWeak.join(', ') : 'None — no single enemy type hits 2+ unique team slots super effectively';
      }
      if (outWarn) {
        if (warnings.length) {
          outWarn.hidden = false;
          outWarn.textContent = warnings.join(' ');
        } else {
          outWarn.hidden = true;
          outWarn.textContent = '';
        }
      }
      if (outPassives) {
        outPassives.innerHTML = '';
        for (var p = 0; p < passiveLines.length; p++) {
          var li = document.createElement('li');
          li.textContent = passiveLines[p];
          outPassives.appendChild(li);
        }
      }
    }

    selects.forEach(function (pair) {
      pair.forEach(function (sel) {
        if (sel) sel.addEventListener('change', update);
      });
    });

    /* Preset buttons */
    var presets = root.querySelectorAll('[data-team-preset]');
    for (var j = 0; j < presets.length; j++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var parts = (btn.getAttribute('data-team-preset') || '').split(',');
          for (var s = 0; s < 3; s++) {
            var ab = (parts[s] || '').split('/');
            setSelectSafe(selects[s][0], ab[0] || '');
            setSelectSafe(selects[s][1], ab[1] || '');
          }
          update();
        });
      })(presets[j]);
    }

    update();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initCopyButtons();
    initEvoCalc();
    initLuckCalc();
    initTeamChecker();
  });
})();
