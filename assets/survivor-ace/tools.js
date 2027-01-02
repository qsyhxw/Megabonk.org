/* Survivor: Ace read-only filters, safe code copy & zero-storage URL-shareable Build Planner.
   Zero network requests, zero localStorage/cookie writes (SOP 08 F1/F4 & 03 §8). */
(function () {
  'use strict';

  function norm(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function setSelectSafe(sel, rawVal) {
    if (!sel || rawVal == null) return false;
    var want = String(rawVal).toLowerCase();
    for (var i = 0; i < sel.options.length; i++) {
      if (String(sel.options[i].value).toLowerCase() === want) {
        sel.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function safeCopyText(text, onResult) {
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      var ok = false;
      try {
        ok = document.execCommand('copy') === true;
      } catch (e) {
        ok = false;
      }
      document.body.removeChild(ta);
      onResult(ok);
    }

    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        var res = navigator.clipboard.writeText(text);
        if (res && typeof res.then === 'function') {
          res.then(function () { onResult(true); }, function () { fallback(); });
        } else {
          onResult(true);
        }
      } catch (e) {
        fallback();
      }
    } else {
      fallback();
    }
  }

  /* ---- 1. Safe Gift Code Copy Buttons (SOP 08 F1) ---- */
  function initCodeCopy() {
    var btns = document.querySelectorAll('[data-copy-code]');
    if (!btns.length) return;
    btns.forEach(function (btn) {
      var defaultLabel = btn.textContent || 'Copy';
      btn.addEventListener('click', function () {
        var code = btn.getAttribute('data-copy-code') || '';
        if (!code) return;
        safeCopyText(code, function (ok) {
          if (ok) {
            btn.textContent = btn.getAttribute('data-copied-label') || 'Copied';
            btn.classList.add('is-copied');
            window.setTimeout(function () {
              btn.textContent = defaultLabel;
              btn.classList.remove('is-copied');
            }, 1800);
          } else {
            btn.textContent = btn.getAttribute('data-fail-label') || 'Copy manually';
            var row = btn.closest('tr');
            var codeEl = row ? row.querySelector('code') : null;
            if (codeEl && window.getSelection && document.createRange) {
              try {
                var range = document.createRange();
                range.selectNodeContents(codeEl);
                var sel = window.getSelection();
                sel.removeAllRanges();
                sel.addRange(range);
              } catch (e) { /* ignore */ }
            }
          }
        });
      });
    });
  }

  /* ---- 2. Filterable / Sortable Entity Tables with ?param= Deep Links & Hash Unlock ---- */
  function initFilterTable(root) {
    var table = root.querySelector('table[data-filter-table]');
    if (!table || !table.tBodies.length) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-slug]'));
    var searchEl = root.querySelector('[data-filter-search]');
    var selects = Array.prototype.slice.call(root.querySelectorAll('select[data-filter-key]'));
    var sortEl = root.querySelector('select[data-sort-select]');
    var resetBtn = root.querySelector('[data-filter-reset]');
    var countEl = root.querySelector('[data-filter-count]');
    var emptyRow = tbody.querySelector('tr[data-empty-row]');
    var deepParams = (root.getAttribute('data-deep-params') || 'entity').split(',').map(norm).filter(Boolean);
    var unitLabel = root.getAttribute('data-count-unit') || 'entries';
    var lockedSlug = '';

    rows.forEach(function (tr) {
      var cells = Array.prototype.map.call(tr.cells, function (td) {
        return td.textContent || '';
      });
      tr._searchText = norm(
        cells.join(' ') + ' ' +
        (tr.getAttribute('data-slug') || '') + ' ' +
        (tr.getAttribute('data-extra') || '')
      );
    });

    function compareRows(a, b, key, dir) {
      var av = a.getAttribute('data-' + key) || '';
      var bv = b.getAttribute('data-' + key) || '';
      var an = Number(av);
      var bn = Number(bv);
      var cmp;
      if (av !== '' && bv !== '' && !isNaN(an) && !isNaN(bn)) {
        cmp = an - bn;
      } else {
        cmp = av.localeCompare(bv, undefined, { numeric: true, sensitivity: 'base' });
      }
      return dir === 'desc' ? -cmp : cmp;
    }

    function applySort() {
      if (!sortEl || !sortEl.value) return;
      var parts = sortEl.value.split(':');
      var key = parts[0];
      var dir = parts[1] || 'asc';
      rows.sort(function (a, b) {
        var c = compareRows(a, b, key, dir);
        if (c !== 0) return c;
        return compareRows(a, b, 'name', 'asc');
      });
      var frag = document.createDocumentFragment();
      rows.forEach(function (tr) { frag.appendChild(tr); });
      if (emptyRow) frag.appendChild(emptyRow);
      tbody.appendChild(frag);
    }

    function applyFilter() {
      var q = searchEl ? norm(searchEl.value) : '';
      var shown = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (lockedSlug) {
          if ((tr.getAttribute('data-slug') || '').toLowerCase() !== lockedSlug) {
            ok = false;
          }
        }
        if (ok && q && tr._searchText.indexOf(q) === -1) {
          ok = false;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var sel = selects[i];
            var val = sel.value;
            if (!val || val === 'all') continue;
            var key = sel.getAttribute('data-filter-key');
            var rv = (tr.getAttribute('data-' + key) || '').toLowerCase();
            if (rv !== val.toLowerCase()) {
              ok = false;
              break;
            }
          }
        }
        tr.hidden = !ok;
        if (ok) shown += 1;
      });
      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + shown + ' of ' + rows.length + ' ' + unitLabel;
      }
    }

    function resetAll(clearLock) {
      if (clearLock !== false) lockedSlug = '';
      if (searchEl) searchEl.value = '';
      selects.forEach(function (sel) { sel.selectedIndex = 0; });
      applyFilter();
    }

    function safeDecode(raw) {
      if (!raw) return '';
      try { return decodeURIComponent(raw); } catch (e) { return raw; }
    }

    function revealHash(rawId) {
      var id = safeDecode(rawId);
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) resetAll(true);
      target.classList.remove('sa-flash');
      void target.offsetWidth;
      target.classList.add('sa-flash');
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    try {
      var params = new URLSearchParams(window.location.search);
      selects.forEach(function (sel) {
        var key = sel.getAttribute('data-filter-key');
        if (params.has(key)) setSelectSafe(sel, params.get(key));
        if (key === 'elem' && !params.has('elem') && params.has('element')) {
          setSelectSafe(sel, params.get('element'));
        }
      });
      if (sortEl && params.has('sort')) {
        setSelectSafe(sortEl, params.get('sort'));
      }
      var slugFound = '';
      for (var d = 0; d < deepParams.length; d++) {
        var pk = deepParams[d];
        if (params.has(pk) && params.get(pk)) {
          slugFound = norm(params.get(pk));
          break;
        }
      }
      if (slugFound) {
        var matched = rows.some(function (tr) {
          return (tr.getAttribute('data-slug') || '').toLowerCase() === slugFound;
        });
        if (matched) {
          lockedSlug = slugFound;
        } else if (searchEl) {
          searchEl.value = slugFound;
        }
      } else if (searchEl && params.has('q')) {
        searchEl.value = params.get('q') || '';
      }
    } catch (e) { /* malformed query ignored */ }

    if (searchEl) {
      searchEl.addEventListener('input', function () {
        lockedSlug = '';
        applyFilter();
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener('change', applyFilter);
    });
    if (sortEl) {
      sortEl.addEventListener('change', function () {
        applySort();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', function () { resetAll(true); });
    }

    document.addEventListener('click', function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var frag = safeDecode((a.getAttribute('href') || '').slice(1));
      if (frag) {
        var el = document.getElementById(frag);
        if (el && tbody.contains(el) && el.hidden) resetAll(true);
      }
    });
    window.addEventListener('hashchange', function () {
      var frag = (window.location.hash || '').slice(1);
      if (frag) revealHash(frag);
    });

    applySort();
    applyFilter();
    if (window.location.hash && window.location.hash.length > 1) {
      revealHash(window.location.hash.slice(1));
    }
  }

  /* ---- 3. Zero-Storage URL-Shareable Build & Synergy Calculator ---- */
  function initBuildPlanner() {
    var root = document.getElementById('sa-build-planner');
    var dataEl = document.getElementById('sa-planner-data');
    if (!root || !dataEl) return;
    var DATA;
    try {
      DATA = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
      return;
    }

    function bySlug(list) {
      var m = Object.create(null);
      (list || []).forEach(function (x) { m[x.slug] = x; });
      return m;
    }

    var WEAPONS = bySlug(DATA.weapons);
    var FIGHTERS = bySlug(DATA.fighters);
    var PILOTS = bySlug(DATA.pilots);
    var DRONES = bySlug(DATA.drones);
    var GEARS = bySlug(DATA.gear_sets);
    var PRESETS = Object.create(null);
    if (DATA.presets && typeof DATA.presets === 'object') {
      Object.keys(DATA.presets).forEach(function (k) {
        if (Object.prototype.hasOwnProperty.call(DATA.presets, k)) {
          PRESETS[k] = DATA.presets[k];
        }
      });
    }

    var selW1 = document.getElementById('bp-w1');
    var selW2 = document.getElementById('bp-w2');
    var selPilot = document.getElementById('bp-pilot');
    var selPStars = document.getElementById('bp-pstars');
    var selF1 = document.getElementById('bp-f1');
    var selF2 = document.getElementById('bp-f2');
    var selF3 = document.getElementById('bp-f3');
    var selD1 = document.getElementById('bp-d1');
    var selD2 = document.getElementById('bp-d2');
    var selGearSet = document.getElementById('bp-gear-set');
    var selGH = document.getElementById('bp-gh');
    var selGG = document.getElementById('bp-gg');
    var selGS = document.getElementById('bp-gs');
    var selGN = document.getElementById('bp-gn');
    var selGB = document.getElementById('bp-gb');
    var selWeak = document.getElementById('bp-weak');
    var selRes = document.getElementById('bp-res');

    var kpiMult = document.getElementById('bp-kpi-mult');
    var kpiPilot = document.getElementById('bp-kpi-pilot');
    var kpiDrone = document.getElementById('bp-kpi-drone');
    var kpiGrade = document.getElementById('bp-kpi-grade');
    var elKv = document.getElementById('bp-kv');
    var elAlerts = document.getElementById('bp-alerts');
    var elShareUrl = document.getElementById('bp-share-url');
    var elStatus = document.getElementById('bp-status');
    var btnShare = document.getElementById('bp-copy-link');
    var btnCopyText = document.getElementById('bp-copy-text');
    var btnReset = document.getElementById('bp-reset');
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll('[data-sa-preset]'));

    function elemMult(elem, weak, res) {
      if (!elem) return 1.0;
      if (res && res !== 'none' && elem === res) return 0.4;
      if (weak && weak !== 'none' && elem === weak) return 1.3;
      return 1.0;
    }

    function compute() {
      var w1 = WEAPONS[selW1.value] || DATA.weapons[0];
      var w2 = WEAPONS[selW2.value] || DATA.weapons[1];
      var pilot = PILOTS[selPilot.value] || DATA.pilots[0];
      var pstars = Math.max(1, Math.min(5, parseInt(selPStars.value, 10) || 5));
      var f1 = FIGHTERS[selF1.value] || DATA.fighters[0];
      var f2 = FIGHTERS[selF2.value] || DATA.fighters[1];
      var f3 = FIGHTERS[selF3.value] || DATA.fighters[2];
      var d1 = DRONES[selD1.value] || DATA.drones[0];
      var d2 = DRONES[selD2.value] || DATA.drones[1];
      var weak = selWeak.value || 'none';
      var res = selRes.value || 'none';
      var gearSlots = {
        helmet: selGH.value,
        gloves: selGG.value,
        suit: selGS.value,
        necklace: selGN.value,
        boots: selGB.value
      };

      var errors = [];
      var warnings = [];

      // 1. Weapon duplicate guard
      var dupWeapon = w1.slug === w2.slug;
      if (dupWeapon) {
        errors.push('Duplicate weapon slot (' + w1.name + '): pick two distinct weapons for Primary and Secondary slots.');
      }

      // 2. Fighter 3-skill passive deduplication guard (03 §8 v3.89)
      var fighterPicks = [f1, f2, f3];
      var seenFighters = Object.create(null);
      var dupFighters = [];
      var activeFighterSkills = [];
      fighterPicks.forEach(function (f) {
        if (seenFighters[f.slug]) {
          if (dupFighters.indexOf(f.name) === -1) dupFighters.push(f.name);
        } else {
          seenFighters[f.slug] = true;
          if (f.has_skill) activeFighterSkills.push(f);
        }
      });
      if (dupFighters.length) {
        errors.push('Duplicate fighter passive blocked (' + dupFighters.join(', ') + '): the 3 fighter passive slots must be distinct planes.');
      }
      if (!f1.has_skill) {
        warnings.push(f1.name + ' has no plane skill (flat +' + f1.atk5 + ' ATK only). Swap to a skill fighter such as Nightmare, Phantom, Scorpion or Falcon.');
      }

      // 3. Drone 2-slot deduplication & inheritance math
      var dupDrone = d1.slug === d2.slug;
      var uniqueDrones = dupDrone ? [d1] : [d1, d2];
      var totalInherit = uniqueDrones.reduce(function (sum, d) { return sum + d.inherit10; }, 0);
      var totalDroneAtk = uniqueDrones.reduce(function (sum, d) { return sum + d.atk10; }, 0);
      var totalDroneHp = uniqueDrones.reduce(function (sum, d) { return sum + d.hp10; }, 0);
      if (dupDrone) {
        errors.push('Duplicate drone blocked (' + d1.name + '): you can only deploy 1 copy of each drone across your 2 slots. Duplicate stats are deduplicated.');
      }

      // 4. Stage element multiplier (+30% weakness / -60% resistance)
      if (weak !== 'none' && weak === res) {
        warnings.push('Stage weakness and resistance are set to the same element (' + weak + '). Resistance (-60%) overrides weakness in this calculator.');
      }
      var m1 = elemMult(w1.element, weak, res);
      var m2 = elemMult(w2.element, weak, res);
      if (m1 < 1) {
        errors.push('Element trap (-60%): Primary weapon ' + w1.name + ' (' + w1.element + ') hits stage resistance (0.40x). Swap weapon or stage element.');
      }
      if (m2 < 1 && !dupWeapon) {
        warnings.push('Secondary weapon ' + w2.name + ' (' + w2.element + ') hits stage resistance (0.40x). Loadout Grade caps at C for duplicate slots or Primary resistance, while Secondary resistance flags this warning.');
      }

      // 5. Pilot synergy math
      var pilotBonusLabel = '';
      var pilotMatchPrimary = pilot.element === w1.element;
      var pilotExactSig = pilot.weapon_slug === w1.slug || pilot.weapon_slug === w2.slug;
      if (pilot.bonus_type === 'starter') {
        pilotBonusLabel = 'Starter (0% star bonus)';
        warnings.push('Meow is the starter pilot with no star scaling or exclusive skill.');
      } else if (pilot.bonus_type === 'flat_atk') {
        pilotBonusLabel = '+' + (pstars * 100) + ' flat ATK';
        warnings.push('Cowboy Meow adds flat ATK only (+' + (pstars * 100) + ') with no exclusive weapon skill.');
      } else {
        var pct = pstars * 10;
        pilotBonusLabel = '+' + pct + '% ' + pilot.element + ' / +' + pct + '% Crit DMG';
        if (!pilotMatchPrimary) {
          warnings.push('Element mismatch: ' + pilot.name + ' boosts ' + pilot.element + ' (+' + pct + '%), while primary weapon ' + w1.name + ' deals ' + w1.element + ' damage.');
        }
        if (!pilotExactSig) {
          warnings.push('Exclusive skill inactive: ' + pilot.name + ' (' + pilot.exclusive + ') requires ' + pilot.weapon + ' in Slot 1 or Slot 2.');
        }
      }

      // 6. Gear chips stat & survival core check
      var aceCoreCount = ['helmet', 'suit', 'boots'].filter(function (s) { return gearSlots[s] === 'ace-flight'; }).length;
      var gearAtk = 0;
      var gearHp = 0;
      ['helmet', 'suit', 'boots'].forEach(function (s) {
        gearHp += (gearSlots[s] === 'ace-flight') ? 12000 : 4200;
      });
      ['gloves', 'necklace'].forEach(function (s) {
        gearAtk += (gearSlots[s] === 'ace-flight') ? 2000 : 700;
      });
      if (aceCoreCount < 3) {
        warnings.push('Survival tip: Ace Flight Helmet, Suit and Boots (' + aceCoreCount + '/3 equipped) provide the strongest late-chapter shield + lethal revive core.');
      }

      // 7. Overall Grade (strictly capped below S when any duplicate or resistance error exists)
      var hasDup = dupWeapon || dupFighters.length > 0 || dupDrone;
      var grade = 'B';
      if (hasDup) {
        grade = 'C (Duplicate)';
      } else if (m1 < 1) {
        grade = 'C (Resisted)';
      } else {
        var score = 0;
        if (w1.tier === 'S') score += 3; else if (w1.tier === 'A') score += 2; else score += 1;
        if (w2.tier === 'S') score += 2; else if (w2.tier === 'A') score += 1;
        if (pilotMatchPrimary && pilotExactSig && pstars >= 4) score += 3;
        else if (pilotMatchPrimary) score += 1;
        if (activeFighterSkills.length === 3 && (f1.tier === 'S' || f2.tier === 'S' || f3.tier === 'S')) score += 3;
        else if (activeFighterSkills.length >= 2) score += 1;
        if (totalInherit >= 300) score += 3; else if (totalInherit >= 250) score += 2; else score += 1;
        if (aceCoreCount === 3) score += 2;
        if (m1 > 1) score += 1;
        if (score >= 13) grade = 'S';
        else if (score >= 9) grade = 'A';
        else grade = 'B';
      }

      return {
        w1: w1, w2: w2, pilot: pilot, pstars: pstars,
        f1: f1, f2: f2, f3: f3, activeFighterSkills: activeFighterSkills,
        d1: d1, d2: d2, totalInherit: totalInherit, totalDroneAtk: totalDroneAtk, totalDroneHp: totalDroneHp,
        gearSlots: gearSlots, gearAtk: gearAtk, gearHp: gearHp, aceCoreCount: aceCoreCount,
        weak: weak, res: res, m1: m1, m2: m2,
        pilotBonusLabel: pilotBonusLabel, grade: grade,
        errors: errors, warnings: warnings
      };
    }

    function buildShareUrl() {
      var q = new URLSearchParams();
      q.set('w1', selW1.value);
      q.set('w2', selW2.value);
      q.set('pilot', selPilot.value);
      q.set('pstars', selPStars.value);
      q.set('f1', selF1.value);
      q.set('f2', selF2.value);
      q.set('f3', selF3.value);
      q.set('d1', selD1.value);
      q.set('d2', selD2.value);
      q.set('gh', selGH.value);
      q.set('gg', selGG.value);
      q.set('gs', selGS.value);
      q.set('gn', selGN.value);
      q.set('gb', selGB.value);
      q.set('weak', selWeak.value || 'none');
      if (selRes.value && selRes.value !== 'none') q.set('res', selRes.value);
      var base = (window.location.origin && window.location.origin !== 'null')
        ? (window.location.origin + window.location.pathname)
        : 'https://megabonk.org/survivor-ace/build-planner/';
      return base + '?' + q.toString();
    }

    function render(syncUrl) {
      var st = compute();
      var multTag = st.m1 > 1 ? '1.30x (+30% Weak)' : (st.m1 < 1 ? '0.40x (-60% Res)' : '1.00x Neutral');
      if (kpiMult) {
        kpiMult.textContent = multTag;
        kpiMult.className = 'bp-kpi-val ' + (st.m1 > 1 ? 'is-good' : (st.m1 < 1 ? 'is-bad' : ''));
      }
      if (kpiPilot) kpiPilot.textContent = st.pilotBonusLabel;
      if (kpiDrone) kpiDrone.textContent = st.totalInherit + '% (ATK +' + st.totalDroneAtk + ')';
      if (kpiGrade) {
        kpiGrade.textContent = st.grade;
        kpiGrade.className = 'bp-kpi-val ' + (st.grade === 'S' ? 'is-good' : (st.grade.indexOf('C') === 0 ? 'is-bad' : ''));
      }

      if (elKv) {
        elKv.textContent = '';
        var kvRows = [
          ['Primary Weapon', st.w1.name + ' (' + st.w1.element + ', Tier ' + st.w1.tier + ') — ' + st.w1.key_breakthroughs.slice(0, 2).join(' / ')],
          ['Secondary Weapon', st.w2.name + ' (' + st.w2.element + ', ' + st.m2.toFixed(2) + 'x vs stage)'],
          ['Pilot (' + st.pstars + '★)', st.pilot.name + ' · ' + st.pilot.exclusive],
          ['Fighter Frame + 3 Passives', st.f1.name + ' (+' + st.f1.atk5 + ' ATK) | Skills: ' + st.activeFighterSkills.map(function (f) { return f.skill; }).join(' + ')],
          ['Drones (2 Slots, 10★)', st.d1.name + ' (' + st.d1.inherit10 + '%) + ' + st.d2.name + ' (' + st.d2.inherit10 + '%) · HP +' + st.totalDroneHp.toLocaleString()],
          ['Gear Chips (Max Cap)', 'ATK +' + st.gearAtk.toLocaleString() + ' / Max HP +' + st.gearHp.toLocaleString() + ' · Ace Survival Core ' + st.aceCoreCount + '/3']
        ];
        kvRows.forEach(function (pair) {
          var row = document.createElement('div');
          var k = document.createElement('span');
          var v = document.createElement('strong');
          k.textContent = pair[0];
          v.textContent = pair[1];
          row.appendChild(k);
          row.appendChild(v);
          elKv.appendChild(row);
        });
      }

      if (elAlerts) {
        elAlerts.textContent = '';
        if (!st.errors.length && !st.warnings.length) {
          var ok = document.createElement('li');
          ok.className = 'bp-alert-ok';
          ok.textContent = 'Clean synergy: distinct slots, matching pilot element, Ace Flight survival core and safe elemental matchup.';
          elAlerts.appendChild(ok);
        }
        st.errors.forEach(function (m) {
          var li = document.createElement('li');
          li.className = 'bp-alert-err';
          li.textContent = m;
          elAlerts.appendChild(li);
        });
        st.warnings.forEach(function (m) {
          var li = document.createElement('li');
          li.className = 'bp-alert-warn';
          li.textContent = m;
          elAlerts.appendChild(li);
        });
      }

      var share = buildShareUrl();
      if (elShareUrl) elShareUrl.value = share;
      if (syncUrl && window.history && typeof window.history.replaceState === 'function') {
        try {
          var u = new URL(share, window.location.href);
          window.history.replaceState(null, '', u.pathname + u.search);
        } catch (e) { /* ignore */ }
      }
    }

    function setAllGear(setSlug) {
      if (!GEARS[setSlug]) return;
      [selGH, selGG, selGS, selGN, selGB].forEach(function (s) { setSelectSafe(s, setSlug); });
      setSelectSafe(selGearSet, setSlug);
    }

    function applyPreset(key) {
      var p = PRESETS[key];
      if (!p) return false;
      setSelectSafe(selW1, p.w1);
      setSelectSafe(selW2, p.w2);
      setSelectSafe(selPilot, p.pilot);
      setSelectSafe(selPStars, String(p.pstars || 5));
      setSelectSafe(selF1, p.f1);
      setSelectSafe(selF2, p.f2);
      setSelectSafe(selF3, p.f3);
      setSelectSafe(selD1, p.d1);
      setSelectSafe(selD2, p.d2);
      setAllGear(p.gear || 'ace-flight');
      setSelectSafe(selWeak, p.weak || 'none');
      setSelectSafe(selRes, p.res || 'none');
      presetBtns.forEach(function (b) {
        b.classList.toggle('is-active', b.getAttribute('data-sa-preset') === key);
      });
      return true;
    }

    function applyUrlParams() {
      var params;
      try {
        params = new URLSearchParams(window.location.search);
      } catch (e) {
        applyPreset('autocannon-boss');
        return;
      }

      // 1. Start from preset or element default
      var presetKey = params.get('preset');
      var elemKey = norm(params.get('elem') || params.get('element') || '');
      var elemPresetMap = {
        physical: 'autocannon-boss',
        fire: 'he-missile-wave',
        lightning: 'arc-blaster-sustain',
        energy: 'energy-blade-dodge',
        poison: 'acid-boss-melt',
        ice: 'f2p-starter'
      };
      if (presetKey && Object.prototype.hasOwnProperty.call(PRESETS, presetKey)) {
        applyPreset(presetKey);
      } else if (elemKey && Object.prototype.hasOwnProperty.call(elemPresetMap, elemKey)) {
        applyPreset(elemPresetMap[elemKey]);
        if (elemKey === 'ice') {
          setSelectSafe(selW1, 'frost-sawblade');
          setSelectSafe(selW2, 'frost-blades');
          setSelectSafe(selPilot, 'ace-bodyguard');
          setSelectSafe(selWeak, 'ice');
        }
      } else {
        applyPreset('autocannon-boss');
      }

      // 2. Apply single-entity overrides (?weapon=, ?fighter=, ?pilot=, ?drone=, ?gear=, or full share params)
      var w1Param = params.get('w1') || params.get('weapon');
      if (w1Param && WEAPONS[norm(w1Param)]) {
        var wObj = WEAPONS[norm(w1Param)];
        setSelectSafe(selW1, wObj.slug);
        if (selW2.value === wObj.slug) {
          var fallbackW2 = wObj.slug === 'rapid-autocannon' ? 'he-missile' : 'rapid-autocannon';
          setSelectSafe(selW2, fallbackW2);
        }
        // Auto-pair best matching signature pilot if pilot not explicitly provided
        if (!params.get('pilot') && wObj.pilots && wObj.pilots.length) {
          setSelectSafe(selPilot, wObj.pilots[0]);
        }
        if (!params.has('weak')) {
          setSelectSafe(selWeak, wObj.element);
        }
      }
      if (params.get('w2') && WEAPONS[norm(params.get('w2'))]) setSelectSafe(selW2, norm(params.get('w2')));

      var pilotParam = params.get('pilot');
      if (pilotParam && PILOTS[norm(pilotParam)]) {
        var pObj = PILOTS[norm(pilotParam)];
        setSelectSafe(selPilot, pObj.slug);
        if (!w1Param) {
          setSelectSafe(selW1, pObj.weapon_slug);
          if (selW2.value === pObj.weapon_slug) {
            setSelectSafe(selW2, pObj.weapon_slug === 'rapid-autocannon' ? 'he-missile' : 'rapid-autocannon');
          }
          if (!params.has('weak')) setSelectSafe(selWeak, pObj.element);
        }
      }
      if (params.get('pstars')) setSelectSafe(selPStars, params.get('pstars'));

      var f1Param = params.get('f1') || params.get('fighter');
      if (f1Param && FIGHTERS[norm(f1Param)]) {
        var fSlug = norm(f1Param);
        setSelectSafe(selF1, fSlug);
        if (selF2.value === fSlug) setSelectSafe(selF2, fSlug === 'phantom' ? 'nightmare' : 'phantom');
        if (selF3.value === fSlug || selF3.value === selF2.value) {
          var pool = ['black-knight', 'scorpion', 'falcon', 'nightmare'];
          for (var i = 0; i < pool.length; i++) {
            if (pool[i] !== selF1.value && pool[i] !== selF2.value) {
              setSelectSafe(selF3, pool[i]);
              break;
            }
          }
        }
      }
      if (params.get('f2') && FIGHTERS[norm(params.get('f2'))]) setSelectSafe(selF2, norm(params.get('f2')));
      if (params.get('f3') && FIGHTERS[norm(params.get('f3'))]) setSelectSafe(selF3, norm(params.get('f3')));

      var d1Param = params.get('d1') || params.get('drone');
      if (d1Param && DRONES[norm(d1Param)]) {
        var dSlug = norm(d1Param);
        setSelectSafe(selD1, dSlug);
        if (selD2.value === dSlug) setSelectSafe(selD2, dSlug === 'thunderwing' ? 'cannon' : 'thunderwing');
      }
      if (params.get('d2') && DRONES[norm(params.get('d2'))]) setSelectSafe(selD2, norm(params.get('d2')));

      var gearParam = params.get('gear') || params.get('set');
      if (gearParam && GEARS[norm(gearParam)]) setAllGear(norm(gearParam));
      if (params.get('gh') && GEARS[norm(params.get('gh'))]) setSelectSafe(selGH, norm(params.get('gh')));
      if (params.get('gg') && GEARS[norm(params.get('gg'))]) setSelectSafe(selGG, norm(params.get('gg')));
      if (params.get('gs') && GEARS[norm(params.get('gs'))]) setSelectSafe(selGS, norm(params.get('gs')));
      if (params.get('gn') && GEARS[norm(params.get('gn'))]) setSelectSafe(selGN, norm(params.get('gn')));
      if (params.get('gb') && GEARS[norm(params.get('gb'))]) setSelectSafe(selGB, norm(params.get('gb')));

      if (params.get('weak')) setSelectSafe(selWeak, norm(params.get('weak')));
      if (params.get('res')) setSelectSafe(selRes, norm(params.get('res')));
    }

    [selW1, selW2, selPilot, selPStars, selF1, selF2, selF3, selD1, selD2, selGH, selGG, selGS, selGN, selGB, selWeak, selRes].forEach(function (el) {
      if (el) el.addEventListener('change', function () {
        presetBtns.forEach(function (b) { b.classList.remove('is-active'); });
        render(true);
      });
    });

    if (selGearSet) {
      selGearSet.addEventListener('change', function () {
        if (selGearSet.value && selGearSet.value !== 'custom') {
          setAllGear(selGearSet.value);
          render(true);
        }
      });
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (applyPreset(btn.getAttribute('data-sa-preset'))) {
          render(true);
          if (elStatus) elStatus.textContent = 'Loaded preset: ' + btn.textContent.trim();
        }
      });
    });

    if (btnShare) {
      btnShare.addEventListener('click', function () {
        var url = buildShareUrl();
        render(true);
        safeCopyText(url, function (ok) {
          if (elStatus) {
            elStatus.textContent = ok
              ? 'Shareable build link copied to clipboard.'
              : ('Copy link manually: ' + url);
          }
        });
      });
    }

    if (btnCopyText) {
      btnCopyText.addEventListener('click', function () {
        var st = compute();
        var summary = [
          'Survivor: Ace Loadout (' + st.grade + ')',
          'Weapons: ' + st.w1.name + ' (' + st.w1.element + ') + ' + st.w2.name + ' (' + st.w2.element + ')',
          'Pilot: ' + st.pilot.name + ' ' + st.pstars + '★ (' + st.pilotBonusLabel + ')',
          'Fighters (3 passives): ' + st.f1.name + ' / ' + st.f2.name + ' / ' + st.f3.name,
          'Drones: ' + st.d1.name + ' (' + st.d1.inherit10 + '%) + ' + st.d2.name + ' (' + st.d2.inherit10 + '%)',
          'Gear: H=' + st.gearSlots.helmet + ', G=' + st.gearSlots.gloves + ', S=' + st.gearSlots.suit + ', N=' + st.gearSlots.necklace + ', B=' + st.gearSlots.boots,
          'Share URL: ' + buildShareUrl()
        ].join('\n');
        safeCopyText(summary, function (ok) {
          if (elStatus) {
            elStatus.textContent = ok
              ? 'Build summary copied to clipboard.'
              : 'Copy manually from the URL field above.';
          }
        });
      });
    }

    if (btnReset) {
      btnReset.addEventListener('click', function () {
        applyPreset('autocannon-boss');
        render(true);
        if (elStatus) elStatus.textContent = 'Reset to Autocannon Boss Shredder baseline.';
      });
    }

    applyUrlParams();
    render(false);
  }

  document.addEventListener('DOMContentLoaded', function () {
    initCodeCopy();
    document.querySelectorAll('[data-sa-filter]').forEach(initFilterTable);
    initBuildPlanner();
  });
})();
