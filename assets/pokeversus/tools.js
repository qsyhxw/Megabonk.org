/* PokéVersus local read-only filters, sorters, deep-link, anchor unlock & zero-storage Team Builder (SOP 08 F4 / 03 §8).
   Zero network requests, zero storage writes. */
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

  function initTableTool(root) {
    var table = root.querySelector('table[data-filter-table]');
    if (!table || !table.tBodies.length) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-row]'));
    var search = root.querySelector('[data-filter-search]');
    var selects = Array.prototype.slice.call(root.querySelectorAll('select[data-filter-key]'));
    var sortSel = root.querySelector('select[data-sort-select]');
    var resetBtn = root.querySelector('[data-filter-reset]');
    var countEl = root.querySelector('[data-filter-count]');
    var emptyRow = tbody.querySelector('tr[data-empty-row]');
    var deepParam = root.getAttribute('data-deep-param') || '';
    var lockedSlug = '';

    rows.forEach(function (tr) {
      var cells = Array.prototype.slice.call(tr.cells).map(function (td) {
        return td.textContent || '';
      });
      tr._searchText = norm(cells.join(' ') + ' ' + (tr.getAttribute('data-slug') || '') + ' ' + (tr.getAttribute('data-extra') || ''));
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
      if (!sortSel || !sortSel.value) return;
      var parts = sortSel.value.split(':');
      var key = parts[0];
      var dir = parts[1] || 'asc';
      rows.sort(function (a, b) {
        var primary = compareRows(a, b, key, dir);
        if (primary !== 0) return primary;
        return compareRows(a, b, 'name', 'asc');
      });
      var frag = document.createDocumentFragment();
      rows.forEach(function (tr) { frag.appendChild(tr); });
      if (emptyRow) frag.appendChild(emptyRow);
      tbody.appendChild(frag);
    }

    function applyFilter() {
      var q = search ? norm(search.value) : '';
      var shown = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (lockedSlug) {
          if ((tr.getAttribute('data-slug') || '').toLowerCase() !== lockedSlug) {
            ok = false;
          }
        }
        if (ok && q) {
          if (tr._searchText.indexOf(q) === -1) ok = false;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var sel = selects[i];
            var val = sel.value;
            if (!val) continue;
            var key = sel.getAttribute('data-filter-key');
            var attr = (tr.getAttribute('data-' + key) || '').toLowerCase();
            if (key === 'type') {
              var toks = attr.split(',');
              if (toks.indexOf(val.toLowerCase()) === -1) { ok = false; break; }
            } else if (attr !== val.toLowerCase()) {
              ok = false; break;
            }
          }
        }
        tr.hidden = !ok;
        if (ok) shown++;
      });
      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        var unit = root.getAttribute('data-count-unit') || 'entries';
        countEl.textContent = 'Showing ' + shown + ' of ' + rows.length + ' ' + unit;
      }
    }

    function resetAll(clearLock) {
      if (clearLock !== false) lockedSlug = '';
      if (search) search.value = '';
      selects.forEach(function (sel) { sel.selectedIndex = 0; });
      applyFilter();
    }

    function safeDecodeFrag(raw) {
      if (!raw) return '';
      try {
        return decodeURIComponent(raw);
      } catch (e) {
        return raw;
      }
    }

    function revealTarget(rawId) {
      var id = safeDecodeFrag(rawId);
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        resetAll(true);
      }
      target.classList.remove('pv-flash');
      void target.offsetWidth;
      target.classList.add('pv-flash');
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    try {
      var params = new URLSearchParams(window.location.search);
      selects.forEach(function (sel) {
        var key = sel.getAttribute('data-filter-key');
        if (params.has(key)) setSelectSafe(sel, params.get(key));
      });
      if (sortSel && params.has('sort')) {
        setSelectSafe(sortSel, params.get('sort'));
      }
      if (deepParam && params.has(deepParam)) {
        var rawSlug = norm(params.get(deepParam));
        var matched = rows.some(function (tr) {
          return (tr.getAttribute('data-slug') || '').toLowerCase() === rawSlug;
        });
        if (matched) {
          lockedSlug = rawSlug;
        } else if (search) {
          search.value = params.get(deepParam) || '';
        }
      } else if (search && params.has('q')) {
        search.value = params.get('q') || '';
      }
    } catch (e) {
      // Ignore malformed query strings gracefully.
    }

    if (search) {
      search.addEventListener('input', function () {
        lockedSlug = '';
        applyFilter();
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener('change', function () {
        applyFilter();
      });
    });
    if (sortSel) {
      sortSel.addEventListener('change', function () {
        applySort();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        resetAll(true);
      });
    }

    document.addEventListener('click', function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var frag = safeDecodeFrag((a.getAttribute('href') || '').slice(1));
      if (frag) {
        var el = document.getElementById(frag);
        if (el && tbody.contains(el) && el.hidden) {
          resetAll(true);
        }
      }
    });
    window.addEventListener('hashchange', function () {
      var frag = (window.location.hash || '').slice(1);
      if (frag) revealTarget(frag);
    });

    applySort();
    applyFilter();

    if (window.location.hash && window.location.hash.length > 1) {
      revealTarget(window.location.hash.slice(1));
    }
  }

  /* ---- Zero-Storage URL-Shareable Team & Loadout Builder (03 §8 v3.89 / v3.142) ---- */
  function initTeamBuilder(root) {
    var dataEl = document.getElementById('pv-tb-data');
    if (!dataEl) return;
    var payload;
    try {
      payload = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
      return;
    }
    var fams = payload.families || [];
    var items = payload.items || [];
    var eff = payload.type_chart || {};
    var presets = payload.presets || {};
    var famBySlug = Object.create(null);
    fams.forEach(function (f) { famBySlug[f.s] = f; });
    var itemById = Object.create(null);
    items.forEach(function (it) { itemById[it.id] = it; });

    var modeSel = root.querySelector('[data-tb-mode]');
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll('[data-tb-preset]'));
    var slotEls = Array.prototype.slice.call(root.querySelectorAll('[data-tb-slot]'));
    var warnEl = root.querySelector('[data-tb-warn]');
    var kpiAvgHp = root.querySelector('[data-tb-hp]');
    var kpiAvgSpd = root.querySelector('[data-tb-spd]');
    var kpiRoles = root.querySelector('[data-tb-roles]');
    var kpiGrade = root.querySelector('[data-tb-grade]');
    var covEl = root.querySelector('[data-tb-coverage]');
    var shareInput = root.querySelector('[data-tb-share-url]');
    var copyBtn = root.querySelector('[data-tb-copy]');
    var statusEl = root.querySelector('[data-tb-status]');
    var resetBtn = root.querySelector('[data-tb-reset]');

    // Populate selects cleanly using DOM APIs
    slotEls.forEach(function (slot) {
      var monSel = slot.querySelector('[data-tb-mon]');
      var itSel = slot.querySelector('[data-tb-item]');
      if (monSel && monSel.options.length === 0) {
        var frag = document.createDocumentFragment();
        fams.forEach(function (f) {
          var opt = document.createElement('option');
          opt.value = f.s;
          opt.textContent = f.fn + ' (' + f.r + ' · ' + f.t.join('/') + ')';
          frag.appendChild(opt);
        });
        monSel.appendChild(frag);
      }
      if (itSel && itSel.options.length === 0) {
        var ifrag = document.createDocumentFragment();
        items.forEach(function (it) {
          var opt = document.createElement('option');
          opt.value = it.id;
          opt.textContent = it.n + ' (' + it.tier + ')';
          ifrag.appendChild(opt);
        });
        itSel.appendChild(ifrag);
      }
    });

    function getState() {
      var picks = slotEls.map(function (slot) {
        var m = slot.querySelector('[data-tb-mon]');
        var it = slot.querySelector('[data-tb-item]');
        return {
          mon: m ? m.value : '',
          item: it ? it.value : ''
        };
      });
      return {
        mode: modeSel ? modeSel.value : 'ranked3v3',
        picks: picks
      };
    }

    function applyPreset(key) {
      if (!Object.prototype.hasOwnProperty.call(presets, key)) return false;
      var p = presets[key];
      if (!p || !Array.isArray(p.slots)) return false;
      if (modeSel && p.mode) setSelectSafe(modeSel, p.mode);
      slotEls.forEach(function (slot, idx) {
        var spec = p.slots[idx];
        if (!spec) return;
        setSelectSafe(slot.querySelector('[data-tb-mon]'), spec[0]);
        setSelectSafe(slot.querySelector('[data-tb-item]'), spec[1]);
      });
      presetBtns.forEach(function (btn) {
        btn.classList.toggle('is-active', btn.getAttribute('data-tb-preset') === key);
      });
      return true;
    }

    function buildShareUrl(st) {
      var u = new URL(window.location.href);
      var qp = new URLSearchParams();
      qp.set('mode', st.mode);
      st.picks.forEach(function (p, i) {
        qp.set('s' + (i + 1), p.mon);
        qp.set('i' + (i + 1), p.item);
      });
      u.search = '?' + qp.toString();
      u.hash = '';
      return u.toString();
    }

    function render(updateUrl) {
      var st = getState();
      var seen = Object.create(null);
      var dupNames = [];
      var uniqueMons = [];
      var roleSet = Object.create(null);
      var superTypes = Object.create(null);
      var weakCounts = Object.create(null);
      var totalHp = 0;
      var totalSpd = 0;
      var megaCount = 0;
      var unlockPts = 0;
      var legCount = 0;

      slotEls.forEach(function (slot, idx) {
        var pick = st.picks[idx];
        var mon = famBySlug[pick.mon] || fams[0];
        var item = itemById[pick.item] || items[0];
        var box = slot.querySelector('[data-tb-slot-stats]');
        if (mon && box) {
          var megaLbl = mon.m ? 'Mega: ' + mon.m : 'No Mega form';
          var costLbl = mon.pts != null ? (mon.pts + ' pts') : 'Gacha / Capture';
          box.textContent =
            mon.r + ' · ' + mon.hp + ' HP · ' + mon.sp + ' Spd · ' + mon.rg + ' Rng · ' +
            megaLbl + ' · ' + costLbl + ' | Item: ' + (item ? (item.n + ' — ' + item.lv5) : 'None');
        }
        if (mon) {
          if (seen[mon.s]) {
            if (dupNames.indexOf(mon.fn) === -1) dupNames.push(mon.fn);
          } else {
            seen[mon.s] = true;
            uniqueMons.push(mon);
            roleSet[mon.r] = true;
            totalHp += mon.hp;
            totalSpd += mon.sp;
            if (mon.m) megaCount++;
            if (mon.pts != null) unlockPts += mon.pts;
            else legCount++;

            // Offensive super-effective coverage
            mon.t.forEach(function (atkType) {
              var chart = eff[atkType] || {};
              Object.keys(chart).forEach(function (defType) {
                if (chart[defType] > 1) superTypes[defType] = true;
              });
            });
            // Defensive weaknesses
            Object.keys(eff).forEach(function (atkType) {
              var mult = 1;
              mon.t.forEach(function (defType) {
                var row = eff[atkType];
                if (row && typeof row[defType] === 'number') mult *= row[defType];
              });
              if (mult > 1) weakCounts[atkType] = (weakCounts[atkType] || 0) + 1;
            });
          }
        }
      });

      var n = uniqueMons.length || 1;
      var avgHp = Math.round(totalHp / n);
      var avgSpd = Math.round(totalSpd / n);
      var distinctRoles = Object.keys(roleSet).length;
      var seCount = Object.keys(superTypes).length;
      var sharedWeaks = Object.keys(weakCounts).filter(function (t) { return weakCounts[t] >= 2; }).sort();

      // Strict duplicate-slot guard (03 §8 v3.89): never double-count or award S-tier to duplicate slots
      var hasDup = dupNames.length > 0;
      if (warnEl) {
        if (hasDup) {
          warnEl.hidden = false;
          warnEl.textContent = 'Duplicate Pokémon blocked (' + dupNames.join(', ') + '): Ranked and standard 3v3/5v5 teams require unique Pokémon. Duplicate slots are deduplicated and capped below S-Tier until replaced.';
        } else {
          warnEl.hidden = true;
          warnEl.textContent = '';
        }
      }

      var grade = 'B';
      if (!hasDup) {
        if (distinctRoles === 3 && seCount >= 6 && sharedWeaks.length <= 2 && megaCount >= 2) {
          grade = 'S';
        } else if (distinctRoles >= 2 && seCount >= 4 && sharedWeaks.length <= 3) {
          grade = 'A';
        }
      } else {
        grade = 'C (Duplicate)';
      }

      if (kpiAvgHp) kpiAvgHp.textContent = String(avgHp);
      if (kpiAvgSpd) kpiAvgSpd.textContent = String(avgSpd);
      if (kpiRoles) kpiRoles.textContent = distinctRoles + ' / 3 distinct';
      if (kpiGrade) kpiGrade.textContent = grade;

      if (covEl) {
        var seList = Object.keys(superTypes).sort();
        var weakTxt = sharedWeaks.length ? sharedWeaks.join(', ') : 'None (zero shared 2+ type weaknesses)';
        var costTxt = unlockPts.toLocaleString() + ' Pokémon Points' + (legCount ? (' + ' + legCount + ' Legendary capture/gacha') : '');
        covEl.textContent =
          'Base-type coverage heuristic (excludes alternate forms & custom move types; ' + seList.length + '/18 types): ' + (seList.join(', ') || 'None') +
          ' | Shared weaknesses (2+ members): ' + weakTxt +
          ' | Megas: ' + megaCount + '/' + uniqueMons.length +
          ' | Unlock budget: ' + costTxt + '.';
      }

      var shareUrl = buildShareUrl(st);
      if (shareInput) shareInput.value = shareUrl;
      if (updateUrl && window.history && typeof window.history.replaceState === 'function') {
        try {
          window.history.replaceState(null, '', shareUrl);
        } catch (e) {
          // Ignore security restrictions on file:// origins.
        }
      }
    }

    // Initialize from URL query params safely without CSS selector interpolation
    var initialized = false;
    try {
      var params = new URLSearchParams(window.location.search);
      if (params.has('preset')) {
        initialized = applyPreset(norm(params.get('preset')));
      }
      if (!initialized && (params.has('s1') || params.has('s2') || params.has('s3'))) {
        if (modeSel && params.has('mode')) setSelectSafe(modeSel, params.get('mode'));
        slotEls.forEach(function (slot, idx) {
          var sKey = 's' + (idx + 1);
          var iKey = 'i' + (idx + 1);
          if (params.has(sKey)) setSelectSafe(slot.querySelector('[data-tb-mon]'), params.get(sKey));
          if (params.has(iKey)) setSelectSafe(slot.querySelector('[data-tb-item]'), params.get(iKey));
        });
        initialized = true;
      }
    } catch (e) {
      // Fallback to default preset
    }
    if (!initialized) {
      applyPreset('mewtwo-ranked');
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyPreset(btn.getAttribute('data-tb-preset'));
        if (statusEl) statusEl.textContent = '';
        render(true);
      });
    });

    if (modeSel) {
      modeSel.addEventListener('change', function () {
        presetBtns.forEach(function (b) { b.classList.remove('is-active'); });
        if (statusEl) statusEl.textContent = '';
        render(true);
      });
    }

    slotEls.forEach(function (slot) {
      var monSel = slot.querySelector('[data-tb-mon]');
      var itSel = slot.querySelector('[data-tb-item]');
      if (monSel) {
        monSel.addEventListener('change', function () {
          presetBtns.forEach(function (b) { b.classList.remove('is-active'); });
          if (statusEl) statusEl.textContent = '';
          render(true);
        });
      }
      if (itSel) {
        itSel.addEventListener('change', function () {
          presetBtns.forEach(function (b) { b.classList.remove('is-active'); });
          if (statusEl) statusEl.textContent = '';
          render(true);
        });
      }
    });

    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        applyPreset('mewtwo-ranked');
        if (statusEl) statusEl.textContent = 'Reset to default Ranked trio.';
        render(true);
      });
    }

    if (copyBtn && shareInput) {
      copyBtn.addEventListener('click', function () {
        var text = shareInput.value || window.location.href;
        function fallbackCopy() {
          try {
            shareInput.focus();
            shareInput.select();
            var ok = document.execCommand && document.execCommand('copy') === true;
            if (statusEl) statusEl.textContent = ok ? 'Share link copied.' : 'Copy manually from the box.';
          } catch (e) {
            if (statusEl) statusEl.textContent = 'Copy manually from the box.';
          }
        }
        if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
          try {
            var p = navigator.clipboard.writeText(text);
            if (p && typeof p.then === 'function') {
              p.then(function () {
                if (statusEl) statusEl.textContent = 'Share link copied.';
              }, fallbackCopy);
            } else {
              fallbackCopy();
            }
          } catch (e) {
            fallbackCopy();
          }
        } else {
          fallbackCopy();
        }
      });
    }

    render(false);
  }

  function init() {
    var widgets = document.querySelectorAll('[data-pv-tool]');
    for (var i = 0; i < widgets.length; i++) {
      initTableTool(widgets[i]);
    }
    var builders = document.querySelectorAll('[data-pv-team-builder]');
    for (var j = 0; j < builders.length; j++) {
      initTeamBuilder(builders[j]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
