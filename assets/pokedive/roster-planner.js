/* PokéDive 65/35 Build Calculator + 63 Apex Roster Filter (zero storage, URL-shareable). Zero dependencies. */
(function () {
  var calcForm = document.getElementById('pd-calc-form');
  var filterForm = document.getElementById('pd-apex-filter');
  var apexBody = document.getElementById('pd-apex-body');
  var apexCount = document.getElementById('pd-apex-count');
  var apexEmpty = document.getElementById('pd-apex-empty');
  if (!calcForm && !filterForm) return;

  var PRESETS = {
    'garchomp':       { name: 'Garchomp', types: 'Dragon / Ground', hp: 108, atk: 130, def: 95, spa: 80, spd: 85, spe: 102, guide: '/pokedive/garchomp/', moves: '/pokedive/moves/?type=Dragon', routes: 'Golden Canyon, Gloom Marsh, Forgotten Ruins, Ember Crater, Sunken Reef, Storm Plant', note: 'Apex #445 · Gible F9 → Gabite F26 → Garchomp F94+' },
    'arceus':         { name: 'Arceus', types: 'Normal (Legendary)', hp: 120, atk: 120, def: 120, spa: 120, spd: 120, spe: 120, guide: '/pokedive/arceus/', moves: '/pokedive/moves/?type=Normal', routes: 'All 9 Routes (9 Plates → Azure Flute Hall of Origin)', note: 'Legendary #493 · Awakens Lv 20 & Lv 40 · Swift + Judgment' },
    'deoxys-attack':  { name: 'Deoxys (Attack)', types: 'Psychic (Legendary)', hp: 50, atk: 180, def: 20, spa: 180, spd: 20, spe: 150, guide: '/pokedive/deoxys/', moves: '/pokedive/moves/?type=Psychic', routes: 'Timed 10p Raids, Gloom Marsh, Fungal Grove', note: 'Highest 65/35 attack (180.0) · Pair with Safety Goggles & Revive' },
    'deoxys-speed':   { name: 'Deoxys (Speed)', types: 'Psychic (Legendary)', hp: 50, atk: 95, def: 90, spa: 95, spd: 90, spe: 180, guide: '/pokedive/deoxys/', moves: '/pokedive/moves/?type=Psychic', routes: 'Fast Floor Farming, Haunted Mansion, Kiting Bosses', note: '180 Speed mobility + shorter cooldowns via Town Meteorite' },
    'deoxys-defense': { name: 'Deoxys (Defense)', types: 'Psychic (Legendary)', hp: 50, atk: 70, def: 160, spa: 70, spd: 160, spe: 90, guide: '/pokedive/deoxys/', moves: '/pokedive/moves/?type=Psychic', routes: 'Master Coliseum One-Life, High-Hazard Deep Layers', note: '160 Avg Defense tank forme · Magic Coat + Psychic' },
    'deoxys-normal':  { name: 'Deoxys (Normal)', types: 'Psychic (Legendary)', hp: 50, atk: 150, def: 50, spa: 150, spd: 50, spe: 150, guide: '/pokedive/deoxys/', moves: '/pokedive/moves/?type=Psychic', routes: 'Gloom Marsh, Fungal Grove, Forgotten Ruins', note: 'Balanced 150 offense/speed baseline from Orbital Raid' },
    'charizard':      { name: 'Charizard', types: 'Fire / Flying', hp: 78, atk: 84, def: 78, spa: 109, spd: 85, spe: 100, guide: '/pokedive/best-pokemon/#starters', moves: '/pokedive/moves/?type=Fire', routes: 'Mossy Woods, Golden Canyon, Gloom Marsh, Forgotten Ruins, Ember Crater, Fungal Grove, Storm Plant', note: 'Apex starter · Ember Burned Primer + Blast Burn / Roost' },
    'swampert':       { name: 'Swampert', types: 'Water / Ground', hp: 100, atk: 110, def: 90, spa: 85, spd: 90, spe: 60, guide: '/pokedive/best-pokemon/#starters', moves: '/pokedive/moves/?type=Water', routes: 'Golden Canyon, Forgotten Ruins, Ember Crater, Frost Grotto, Sunken Reef, Storm Plant', note: 'Apex starter · Only 1 weakness (Grass) · Bubble Soaked Primer' },
    'infernape':      { name: 'Infernape', types: 'Fire / Fighting', hp: 76, atk: 104, def: 71, spa: 104, spd: 71, spe: 108, guide: '/pokedive/best-pokemon/#starters', moves: '/pokedive/moves/?type=Fighting', routes: '8 of 9 Routes (all except Sunken Reef)', note: 'Apex starter · True 104/104 mixed offense + 108 Speed' }
  };

  var presetSel = document.getElementById('pd-calc-preset');
  var dojoSel = document.getElementById('pd-calc-dojo');
  var natureSel = document.getElementById('pd-calc-nature');
  var proteinSel = document.getElementById('pd-calc-protein');
  var curryCb = document.getElementById('pd-calc-curry');
  var milkCb = document.getElementById('pd-calc-milk');
  var outBlend = document.getElementById('pd-out-blend');
  var outDmg = document.getElementById('pd-out-dmg');
  var outDef = document.getElementById('pd-out-def');
  var outHp = document.getElementById('pd-out-hp');
  var outSummary = document.getElementById('pd-out-summary');
  var outLinks = document.getElementById('pd-out-links');
  var shareBtn = document.getElementById('pd-calc-share');
  var shareNote = document.getElementById('pd-calc-share-note');

  var routeSel = document.getElementById('pd-apex-route');
  var typeSel = document.getElementById('pd-apex-type');
  var qInput = document.getElementById('pd-apex-search');
  var resetBtn = document.getElementById('pd-apex-reset');
  var rows = apexBody ? Array.prototype.slice.call(apexBody.querySelectorAll('tr[data-slug]')) : [];
  var totalRows = rows.length;

  function setSelectSafe(sel, val) {
    if (!sel) return false;
    if (!val) {
      sel.selectedIndex = 0;
      return true;
    }
    var target = String(val).trim().toLowerCase();
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value.toLowerCase() === target) {
        sel.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function buildUrl() {
    var params = new URLSearchParams();
    if (presetSel && presetSel.value && presetSel.value !== 'garchomp') params.set('preset', presetSel.value);
    if (dojoSel && dojoSel.value && dojoSel.value !== '8') params.set('dojo', dojoSel.value);
    if (natureSel && natureSel.value && natureSel.value !== '1.1') params.set('nature', natureSel.value);
    if (proteinSel && proteinSel.value && proteinSel.value !== '1') params.set('protein', proteinSel.value);
    if (curryCb && !curryCb.checked) params.set('curry', '0');
    if (milkCb && milkCb.checked) params.set('milk', '1');
    if (routeSel && routeSel.value) params.set('route', routeSel.value);
    if (typeSel && typeSel.value) params.set('type', typeSel.value);
    if (qInput && qInput.value.trim()) params.set('q', qInput.value.trim().slice(0, 80));
    var qs = params.toString();
    return window.location.origin + window.location.pathname + (qs ? '?' + qs : '') + (window.location.hash || '');
  }

  function syncUrl() {
    try {
      var full = buildUrl();
      var rel = full.slice(window.location.origin.length);
      if (window.history && typeof window.history.replaceState === 'function') {
        window.history.replaceState(null, '', rel);
      }
    } catch (e) {}
  }

  function computeCalc() {
    if (!presetSel) return;
    var key = Object.prototype.hasOwnProperty.call(PRESETS, presetSel.value) ? presetSel.value : 'garchomp';
    var p = PRESETS[key];
    var hi = Math.max(p.atk, p.spa);
    var lo = Math.min(p.atk, p.spa);
    var blendExact = 0.65 * hi + 0.35 * lo;
    var blend = +blendExact.toFixed(1);
    var dojoSessions = Math.max(0, Math.min(8, parseInt(dojoSel ? dojoSel.value : '8', 10) || 0));
    var dojoMult = 1 + dojoSessions * 0.04;
    var natMult = parseFloat(natureSel ? natureSel.value : '1.1');
    if (isNaN(natMult) || natMult < 0.8 || natMult > 1.2) natMult = 1.0;
    var protStacks = Math.max(0, Math.min(3, parseInt(proteinSel ? proteinSel.value : '1', 10) || 0));
    var protMult = 1 + protStacks * 0.15;
    var curryMult = (curryCb && curryCb.checked) ? 1.12 : 1.0;
    var milkBonus = (milkCb && milkCb.checked) ? 25 : 0;

    var dmgIndex = +(blendExact * dojoMult * natMult * protMult * curryMult).toFixed(1);
    var avgDef = +((p.def + p.spd) / 2).toFixed(1);
    var hpIndex = +(p.hp * dojoMult + milkBonus).toFixed(1);

    if (outBlend) outBlend.textContent = blend.toFixed(1);
    if (outDmg) outDmg.textContent = dmgIndex.toFixed(1);
    if (outDef) outDef.textContent = avgDef.toFixed(1);
    if (outHp) outHp.textContent = hpIndex.toFixed(1);

    if (outSummary) {
      outSummary.textContent = p.name + ' (' + p.types + '): 65/35 base blend ' + blend.toFixed(1) +
        ' (Atk ' + p.atk + ' / Sp.A ' + p.spa + ') → ' + dmgIndex.toFixed(1) + ' with Dojo +' + (dojoSessions * 4) +
        '% (' + dojoSessions + '/8), ' + Math.round((natMult - 1) * 100) + '% nature, Protein ×' + protStacks +
        (curryMult > 1 ? ' + Spicy Curry.' : '.') + ' ' + p.note + '. Best routes: ' + p.routes + '.';
    }
    if (outLinks) {
      outLinks.innerHTML =
        '<a href="' + p.guide + '">Open ' + p.name + ' guide →</a>' +
        '<a href="' + p.moves + '">Filter ' + p.types.split(' ')[0] + ' mastery moves →</a>';
    }
  }

  function applyApexFilter(shouldSync) {
    if (!apexBody || !apexCount) return;
    var rt = routeSel ? routeSel.value.toLowerCase() : '';
    var tp = typeSel ? typeSel.value.toLowerCase() : '';
    var q = qInput ? qInput.value.trim().slice(0, 80).toLowerCase() : '';
    var shown = 0;

    for (var i = 0; i < rows.length; i++) {
      var tr = rows[i];
      var ok = true;
      if (rt) {
        var biomes = (tr.getAttribute('data-biomes') || '').toLowerCase().split('|');
        if (biomes.indexOf(rt) === -1) ok = false;
      }
      if (ok && tp) {
        var types = (tr.getAttribute('data-types') || '').toLowerCase().split('|');
        if (types.indexOf(tp) === -1) ok = false;
      }
      if (ok && q) {
        var hay = (tr.getAttribute('data-search') || '').toLowerCase();
        if (hay.indexOf(q) === -1) ok = false;
      }
      tr.hidden = !ok;
      if (ok) shown++;
    }

    if (apexEmpty) apexEmpty.hidden = shown > 0;
    var label = 'Showing ' + shown + ' of ' + totalRows + ' official Apex Pokémon';
    if (rt && routeSel) label += ' in ' + routeSel.value;
    if (tp && typeSel) label += ' (' + typeSel.value + ' type)';
    apexCount.textContent = label;
    if (shouldSync) syncUrl();
  }

  function resetApex() {
    if (routeSel) routeSel.selectedIndex = 0;
    if (typeSel) typeSel.selectedIndex = 0;
    if (qInput) qInput.value = '';
    if (shareNote) shareNote.textContent = '';
    applyApexFilter(true);
  }

  function handleShare() {
    var url = buildUrl();
    syncUrl();
    var show = function (msg) { if (shareNote) shareNote.textContent = msg; };
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(url).then(function () {
        show('Copied share link with current calculator & filter state.');
      }, function () {
        show('Copy blocked — copy the link from your address bar.');
      });
    } else {
      show('Share URL updated in address bar — copy it directly.');
    }
  }

  try {
    var params = new URLSearchParams(window.location.search || '');
    var presetParam = (params.get('preset') || '').trim().toLowerCase();
    if (presetParam && Object.prototype.hasOwnProperty.call(PRESETS, presetParam)) {
      setSelectSafe(presetSel, presetParam);
    }
    if (params.get('dojo')) setSelectSafe(dojoSel, params.get('dojo'));
    if (params.get('nature')) setSelectSafe(natureSel, params.get('nature'));
    if (params.get('protein')) setSelectSafe(proteinSel, params.get('protein'));
    if (curryCb && params.get('curry') === '0') curryCb.checked = false;
    if (milkCb && params.get('milk') === '1') milkCb.checked = true;
    if (params.get('route')) setSelectSafe(routeSel, params.get('route'));
    if (params.get('type')) setSelectSafe(typeSel, params.get('type'));
    var qp = params.get('q');
    if (qp && qInput) qInput.value = String(qp).slice(0, 80);
  } catch (e) {}

  var calcInputs = [presetSel, dojoSel, natureSel, proteinSel, curryCb, milkCb];
  for (var c = 0; c < calcInputs.length; c++) {
    if (calcInputs[c]) {
      calcInputs[c].addEventListener('change', function () {
        computeCalc();
        syncUrl();
      });
    }
  }

  if (routeSel) routeSel.addEventListener('change', function () { applyApexFilter(true); });
  if (typeSel) typeSel.addEventListener('change', function () { applyApexFilter(true); });
  if (qInput) qInput.addEventListener('input', function () { applyApexFilter(true); });
  if (resetBtn) resetBtn.addEventListener('click', resetApex);
  if (shareBtn) shareBtn.addEventListener('click', handleShare);

  computeCalc();
  applyApexFilter(false);
})();
