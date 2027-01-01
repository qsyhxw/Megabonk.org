/* Local memory-only interactive tools for /hyrule-survivors/ (zero network, zero browser storage; URL query params & clipboard share only) */
(function () {
  'use strict';

  function safeParams() {
    try {
      return new URLSearchParams(window.location.search);
    } catch (e) {
      return new URLSearchParams();
    }
  }

  function replaceUrlParams(params, hashStr) {
    try {
      var qs = params.toString();
      var next = window.location.pathname + (qs ? '?' + qs : '') + (hashStr || window.location.hash || '');
      if (window.history && typeof window.history.replaceState === 'function') {
        window.history.replaceState(null, '', next);
      }
      return window.location.origin + next;
    } catch (e) {
      return window.location.href;
    }
  }

  function copyTextToClipboard(text, statusEl, okMsg) {
    function done(ok) {
      if (!statusEl) return;
      statusEl.textContent = ok ? okMsg : ('Share URL ready in address bar: ' + text);
    }
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(text).then(function () {
        done(true);
      }, function () {
        fallbackCopy();
      });
    } else {
      fallbackCopy();
    }
    function fallbackCopy() {
      try {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand('copy');
        document.body.removeChild(ta);
        done(!!ok);
      } catch (e) {
        done(false);
      }
    }
  }

  /* 1. Hub Chronicle Quick Finder tabs (?tab=main|blueprints|temple|setup|v452) */
  var tabButtons = document.querySelectorAll('[data-hs-tab]');
  var tabPanels = document.querySelectorAll('[data-hs-panel]');
  if (tabButtons.length && tabPanels.length) {
    var validTabs = {};
    tabButtons.forEach(function (btn) {
      validTabs[btn.getAttribute('data-hs-tab')] = true;
    });
    function activateTab(key, syncUrl) {
      if (!validTabs[key]) return;
      tabButtons.forEach(function (btn) {
        var active = btn.getAttribute('data-hs-tab') === key;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      tabPanels.forEach(function (panel) {
        panel.hidden = panel.getAttribute('data-hs-panel') !== key;
      });
      if (syncUrl) {
        var p = safeParams();
        if (key === 'main') p.delete('tab');
        else p.set('tab', key);
        replaceUrlParams(p, '#chronicle-finder');
      }
    }
    var initTab = safeParams().get('tab');
    if (initTab && validTabs[initTab]) {
      activateTab(initTab, false);
    }
    tabButtons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        activateTab(btn.getAttribute('data-hs-tab'), true);
      });
    });
  }

  /* 2. Install Page: Setup Path Selector (?platform=lsmod-split|win-python|win-exe|linux-appimage|mac-app) */
  var setupSelect = document.getElementById('hs-setup-select');
  var setupOut = document.getElementById('hs-setup-output');
  var setupRows = document.querySelectorAll('tr[data-setup-id]');
  if (setupSelect && setupOut && setupRows.length) {
    var setupShareBtn = document.getElementById('hs-setup-share');
    var setupShareStatus = document.getElementById('hs-setup-share-status');

    function renderSetup(id, syncUrl) {
      var target = null;
      setupRows.forEach(function (tr) {
        var match = tr.getAttribute('data-setup-id') === id;
        tr.classList.toggle('hs-highlight', match);
        if (match) target = tr;
      });
      if (!target) return;
      setupOut.textContent = '';
      var title = document.createElement('strong');
      title.textContent = target.getAttribute('data-setup-platform') + ' — ' + target.getAttribute('data-setup-file');
      var cmd = document.createElement('p');
      cmd.textContent = 'Command / Steps: ' + target.getAttribute('data-setup-cmd');
      var note = document.createElement('p');
      note.textContent = 'Requirement & Notes: ' + target.getAttribute('data-setup-notes');
      setupOut.appendChild(title);
      setupOut.appendChild(cmd);
      setupOut.appendChild(note);
      if (syncUrl) {
        var p = safeParams();
        p.set('platform', id);
        replaceUrlParams(p, '#setup-picker');
      }
    }

    var initPlat = safeParams().get('platform') || safeParams().get('loader');
    if (initPlat) {
      for (var pi = 0; pi < setupSelect.options.length; pi++) {
        if (setupSelect.options[pi].value.toLowerCase() === initPlat.toLowerCase()) {
          setupSelect.value = setupSelect.options[pi].value;
          break;
        }
      }
    }

    setupSelect.addEventListener('change', function () {
      renderSetup(setupSelect.value, true);
      if (setupShareStatus) setupShareStatus.textContent = '';
    });

    if (setupShareBtn) {
      setupShareBtn.addEventListener('click', function () {
        var p = safeParams();
        p.set('platform', setupSelect.value);
        var url = replaceUrlParams(p, '#setup-picker');
        copyTextToClipboard(url, setupShareStatus, 'Copied direct link for ' + setupSelect.options[setupSelect.selectedIndex].text + '.');
      });
    }

    renderSetup(setupSelect.value, false);
  }

  /* 3. Generic Filterable Table with URL preselect (?paramA, ?paramB, ?q, ?entity), Share Link & hash auto-unlock */
  function initTableFilter(cfg) {
    var table = document.getElementById(cfg.tableId);
    if (!table) return;
    var tbody = table.querySelector('tbody');
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-item-row]'));
    var searchInput = cfg.searchId ? document.getElementById(cfg.searchId) : null;
    var selectA = cfg.selectAId ? document.getElementById(cfg.selectAId) : null;
    var selectB = cfg.selectBId ? document.getElementById(cfg.selectBId) : null;
    var statusEl = cfg.statusId ? document.getElementById(cfg.statusId) : null;
    var resetBtn = cfg.resetId ? document.getElementById(cfg.resetId) : null;
    var shareBtn = cfg.shareId ? document.getElementById(cfg.shareId) : null;
    var shareStatus = cfg.shareStatusId ? document.getElementById(cfg.shareStatusId) : null;
    var emptyRow = tbody.querySelector('tr[data-empty-row]');
    var activeEntityId = null;

    function rowSearchText(tr) {
      var cells = tr.querySelectorAll('td');
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || '').trim());
      }
      return parts.join(' ').toLowerCase();
    }

    function buildFilterUrl() {
      var p = safeParams();
      if (cfg.paramA && selectA) {
        if (selectA.value && selectA.value !== 'all') p.set(cfg.paramA, selectA.value);
        else p.delete(cfg.paramA);
      }
      if (cfg.paramB && selectB) {
        if (selectB.value && selectB.value !== 'all') p.set(cfg.paramB, selectB.value);
        else p.delete(cfg.paramB);
      }
      if (searchInput) {
        var qv = searchInput.value.trim();
        if (qv) p.set(cfg.paramQ || 'q', qv);
        else p.delete(cfg.paramQ || 'q');
      }
      if (cfg.paramEntity) {
        if (activeEntityId) p.set(cfg.paramEntity, activeEntityId);
        else p.delete(cfg.paramEntity);
      }
      return replaceUrlParams(p, cfg.sectionHash || window.location.hash || '');
    }

    function applyFilter(syncUrl) {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : '';
      var valA = selectA ? selectA.value : 'all';
      var valB = selectB ? selectB.value : 'all';
      var shown = 0;
      rows.forEach(function (tr) {
        var okE = !activeEntityId || (tr.id || '').toLowerCase() === activeEntityId.toLowerCase() || (tr.getAttribute('data-entity') || '').toLowerCase() === activeEntityId.toLowerCase();
        var okA = valA === 'all' || (tr.getAttribute('data-filter-a') || '').toLowerCase() === valA.toLowerCase();
        var okB = valB === 'all' || (tr.getAttribute('data-filter-b') || '').toLowerCase() === valB.toLowerCase();
        var okQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        var visible = okE && okA && okB && okQ;
        tr.hidden = !visible;
        tr.classList.toggle('hs-highlight', !!(activeEntityId && visible));
        if (visible) shown++;
      });
      if (emptyRow) emptyRow.hidden = shown > 0;
      if (statusEl) {
        statusEl.textContent = 'Showing ' + shown + ' of ' + rows.length + ' ' + cfg.label;
      }
      if (syncUrl) buildFilterUrl();
    }

    function resetAll() {
      activeEntityId = null;
      if (searchInput) searchInput.value = '';
      if (selectA) selectA.value = 'all';
      if (selectB) selectB.value = 'all';
      rows.forEach(function (tr) { tr.classList.remove('hs-highlight'); });
      if (shareStatus) shareStatus.textContent = '';
      applyFilter(true);
    }

    /* Safe URL query preselection (strict option matching, zero selector interpolation) */
    var params = safeParams();
    if (cfg.paramA && selectA && params.has(cfg.paramA)) {
      var wantedA = (params.get(cfg.paramA) || '').toLowerCase();
      for (var i = 0; i < selectA.options.length; i++) {
        if (selectA.options[i].value.toLowerCase() === wantedA) {
          selectA.value = selectA.options[i].value;
          break;
        }
      }
    }
    if (cfg.paramB && selectB && params.has(cfg.paramB)) {
      var wantedB = (params.get(cfg.paramB) || '').toLowerCase();
      for (var j = 0; j < selectB.options.length; j++) {
        if (selectB.options[j].value.toLowerCase() === wantedB) {
          selectB.value = selectB.options[j].value;
          break;
        }
      }
    }
    if (searchInput && params.has(cfg.paramQ || 'q')) {
      searchInput.value = params.get(cfg.paramQ || 'q') || '';
    }
    if (cfg.paramEntity && params.has(cfg.paramEntity)) {
      var wantedE = (params.get(cfg.paramEntity) || '').trim();
      var matchedE = false;
      rows.forEach(function (tr) {
        if ((tr.id || '').toLowerCase() === wantedE.toLowerCase() || (tr.getAttribute('data-entity') || '').toLowerCase() === wantedE.toLowerCase()) {
          matchedE = true;
        }
      });
      if (matchedE) activeEntityId = wantedE;
    }

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        activeEntityId = null;
        applyFilter(true);
      });
    }
    if (selectA) {
      selectA.addEventListener('change', function () {
        activeEntityId = null;
        applyFilter(true);
      });
    }
    if (selectB) {
      selectB.addEventListener('change', function () {
        activeEntityId = null;
        applyFilter(true);
      });
    }
    if (resetBtn) resetBtn.addEventListener('click', resetAll);
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        var url = buildFilterUrl();
        copyTextToClipboard(url, shareStatus, 'Copied filtered view link.');
      });
    }

    /* Hash auto-unlock for deep links / chips pointing to filtered rows */
    function unlockHashTarget(hashStr) {
      if (!hashStr || hashStr.length < 2) return;
      var id = hashStr.slice(1);
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) resetAll();
      rows.forEach(function (tr) {
        tr.classList.toggle('hs-highlight', tr === target);
      });
      if (typeof target.scrollIntoView === 'function') {
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }

    document.querySelectorAll('a[href^="#"]').forEach(function (lnk) {
      lnk.addEventListener('click', function () {
        unlockHashTarget(lnk.getAttribute('href'));
      });
    });
    window.addEventListener('hashchange', function () {
      unlockHashTarget(window.location.hash);
    });

    applyFilter(false);
    if (window.location.hash) unlockHashTarget(window.location.hash);
  }

  initTableFilter({
    tableId: 'bp-table',
    searchId: 'bp-search',
    selectAId: 'bp-site',
    selectBId: 'bp-age',
    statusId: 'bp-status',
    resetId: 'bp-reset',
    shareId: 'bp-share',
    shareStatusId: 'bp-share-status',
    paramA: 'site',
    paramB: 'age',
    paramQ: 'q',
    sectionHash: '#bp-database',
    label: 'blueprints'
  });

  initTableFilter({
    tableId: 'temple-table',
    searchId: 'temple-search',
    selectAId: 'temple-floor',
    statusId: 'temple-status',
    resetId: 'temple-reset',
    shareId: 'temple-share',
    shareStatusId: 'temple-share-status',
    paramA: 'floor',
    paramQ: 'q',
    sectionHash: '#false-memories',
    label: 'Temple of Light floors'
  });

  initTableFilter({
    tableId: 'dl-arena-table',
    searchId: 'dl-search',
    statusId: 'dl-status',
    resetId: 'dl-reset',
    shareId: 'dl-share',
    shareStatusId: 'dl-share-status',
    paramEntity: 'arena',
    paramQ: 'q',
    sectionHash: '#arenas',
    label: 'Dusklight arenas'
  });

  initTableFilter({
    tableId: 'dp-treasure-table',
    searchId: 'dp-search',
    selectAId: 'dp-peak',
    selectBId: 'dp-ice',
    statusId: 'dp-status',
    resetId: 'dp-reset',
    shareId: 'dp-share',
    shareStatusId: 'dp-share-status',
    paramA: 'peak',
    paramB: 'ice',
    paramQ: 'q',
    sectionHash: '#duality-chests',
    label: 'Duality Peak caches'
  });

  initTableFilter({
    tableId: 'sail-table',
    searchId: 'sail-search',
    selectAId: 'sail-source',
    statusId: 'sail-status',
    resetId: 'sail-reset',
    shareId: 'sail-share',
    shareStatusId: 'sail-share-status',
    paramA: 'source',
    paramEntity: 'sail',
    paramQ: 'q',
    sectionHash: '#all-sails',
    label: 'custom boat sails'
  });

  initTableFilter({
    tableId: 'dusk-stage-table',
    searchId: 'dusk-search',
    selectAId: 'dusk-zone',
    statusId: 'dusk-status',
    resetId: 'dusk-reset',
    paramA: 'zone',
    paramQ: 'dq',
    sectionHash: '#dusk-gauntlet',
    label: 'Dusk Island encounters'
  });

  /* 4. Dusklight Survivors Score & Difficulty Multiplier Calculator (?preset= + full URL share) */
  var calcForm = document.getElementById('dl-score-calc');
  if (calcForm) {
    var DL_PRESETS = {
      'darknut-1x': { ehp: '1.0', bhp: '1.0', dmg: '1.0', spd: '1.0', horde: '1.0', secs: 1200, kills: 350, elites: 4, extra: 0, lvl: 18, win: 'yes' },
      'field-2x': { ehp: '2.0', bhp: '2.0', dmg: '2.0', spd: '1.5', horde: '2.5', secs: 1200, kills: 750, elites: 4, extra: 2, lvl: 26, win: 'yes' },
      'desert-25x': { ehp: '2.5', bhp: '2.5', dmg: '2.5', spd: '2.0', horde: '3.0', secs: 1200, kills: 950, elites: 4, extra: 3, lvl: 30, win: 'yes' },
      'palace-3x': { ehp: '3.0', bhp: '3.0', dmg: '3.0', spd: '2.5', horde: '3.5', secs: 1200, kills: 1100, elites: 4, extra: 4, lvl: 34, win: 'yes' },
      'castle-5x': { ehp: '5.0', bhp: '5.0', dmg: '5.0', spd: '5.0', horde: '5.0', secs: 1200, kills: 1500, elites: 4, extra: 6, lvl: 40, win: 'yes' }
    };
    var fieldMap = [
      ['calc-enemy-hp', 'ehp'],
      ['calc-boss-hp', 'bhp'],
      ['calc-dmg', 'dmg'],
      ['calc-spd', 'spd'],
      ['calc-horde', 'horde'],
      ['calc-secs', 'secs'],
      ['calc-kills', 'kills'],
      ['calc-elites', 'elites'],
      ['calc-extra', 'extra'],
      ['calc-level', 'lvl'],
      ['calc-win', 'win']
    ];
    var presetBtns = calcForm.querySelectorAll('[data-dl-preset]');
    var calcShareBtn = document.getElementById('dl-calc-share');
    var calcResetBtn = document.getElementById('dl-calc-reset');
    var calcShareStatus = document.getElementById('dl-calc-share-status');
    var activePreset = '';

    function valNum(id, fallback) {
      var el = document.getElementById(id);
      if (!el) return fallback;
      var v = parseFloat(el.value);
      return isNaN(v) ? fallback : v;
    }

    function setSelectIfValid(el, rawVal) {
      if (!el || rawVal === null || rawVal === undefined) return;
      var want = String(rawVal);
      for (var i = 0; i < el.options.length; i++) {
        if (el.options[i].value === want || parseFloat(el.options[i].value) === parseFloat(want)) {
          el.value = el.options[i].value;
          return;
        }
      }
    }

    function syncCalcUrl() {
      var p = safeParams();
      if (activePreset) p.set('preset', activePreset);
      else p.delete('preset');
      fieldMap.forEach(function (pair) {
        var el = document.getElementById(pair[0]);
        if (el) p.set(pair[1], el.value);
      });
      return replaceUrlParams(p, '#score-calc');
    }

    function updateCalc(syncUrl) {
      var eHp = valNum('calc-enemy-hp', 1);
      var bHp = valNum('calc-boss-hp', 1);
      var dmg = valNum('calc-dmg', 1);
      var spd = valNum('calc-spd', 1);
      var horde = Math.max(1, valNum('calc-horde', 1));
      var secs = Math.max(0, Math.min(1200, Math.floor(valNum('calc-secs', 1200))));
      var kills = Math.max(0, Math.floor(valNum('calc-kills', 400)));
      var elites = Math.max(0, Math.min(4, Math.floor(valNum('calc-elites', 4))));
      var extra = Math.max(0, Math.floor(valNum('calc-extra', 0)));
      var lvl = Math.max(1, Math.floor(valNum('calc-level', 20)));
      var winEl = document.getElementById('calc-win');
      var won = winEl && winEl.value === 'yes';

      /* Exact integer/rational math (0.5-step multipliers doubled to integers) */
      var e2 = Math.round(eHp * 2);
      var b2 = Math.round(bHp * 2);
      var d2 = Math.round(dmg * 2);
      var s2 = Math.round(spd * 2);
      var h2 = Math.max(2, Math.round(horde * 2));
      var multSum2 = e2 + b2 + d2 + s2 + h2;
      var mult = multSum2 / 10;

      var fixedPts = (secs * 2) + (elites * 500) + (extra * 250) + (Math.max(0, lvl - 1) * 50) + (won ? 3000 : 0);
      var baseNum = (BigInt(fixedPts) * BigInt(h2)) + (BigInt(kills) * 20n);
      var baseDen = BigInt(h2);
      var baseFloor = Number(baseNum / baseDen);
      var total = Number((baseNum * BigInt(multSum2)) / (baseDen * 10n));

      var rem = total;
      var metaUps = 0;
      var cost = 2000;
      while (rem >= cost) {
        rem -= cost;
        metaUps++;
        cost += 500;
      }

      var outMult = document.getElementById('out-mult');
      var outBase = document.getElementById('out-base');
      var outTotal = document.getElementById('out-total');
      var outMeta = document.getElementById('out-meta');
      if (outMult) outMult.textContent = mult.toFixed(2) + 'x';
      if (outBase) outBase.textContent = baseFloor.toLocaleString('en-US');
      if (outTotal) outTotal.textContent = total.toLocaleString('en-US') + ' pts';
      if (outMeta) outMeta.textContent = '+' + metaUps + ' Unlock Pts (fresh save)';
      if (syncUrl) syncCalcUrl();
    }

    function applyDlPreset(key, syncUrl) {
      var pr = DL_PRESETS[key];
      if (!pr) return;
      activePreset = key;
      fieldMap.forEach(function (pair) {
        var el = document.getElementById(pair[0]);
        if (!el) return;
        if (el.tagName === 'SELECT') setSelectIfValid(el, pr[pair[1]]);
        else el.value = String(pr[pair[1]]);
      });
      presetBtns.forEach(function (b) {
        var on = b.getAttribute('data-dl-preset') === key;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      updateCalc(syncUrl);
    }

    /* Read URL preset & individual overrides on load */
    var cp = safeParams();
    var initPreset = cp.get('preset');
    if (initPreset && DL_PRESETS[initPreset]) {
      applyDlPreset(initPreset, false);
    }
    fieldMap.forEach(function (pair) {
      if (!cp.has(pair[1])) return;
      var el = document.getElementById(pair[0]);
      if (!el) return;
      var raw = cp.get(pair[1]);
      if (el.tagName === 'SELECT') setSelectIfValid(el, raw);
      else if (/^\d+$/.test(raw || '')) el.value = raw;
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyDlPreset(btn.getAttribute('data-dl-preset'), true);
        if (calcShareStatus) calcShareStatus.textContent = '';
      });
    });

    fieldMap.forEach(function (pair) {
      var el = document.getElementById(pair[0]);
      if (el) {
        el.addEventListener('input', function () {
          activePreset = '';
          presetBtns.forEach(function (b) { b.classList.remove('is-active'); b.setAttribute('aria-pressed', 'false'); });
          updateCalc(true);
        });
        el.addEventListener('change', function () {
          activePreset = '';
          presetBtns.forEach(function (b) { b.classList.remove('is-active'); b.setAttribute('aria-pressed', 'false'); });
          updateCalc(true);
        });
      }
    });

    if (calcResetBtn) {
      calcResetBtn.addEventListener('click', function () {
        applyDlPreset('darknut-1x', false);
        activePreset = '';
        presetBtns.forEach(function (b) { b.classList.remove('is-active'); b.setAttribute('aria-pressed', 'false'); });
        var p = safeParams();
        p.delete('preset');
        fieldMap.forEach(function (pair) { p.delete(pair[1]); });
        replaceUrlParams(p, '#score-calc');
        if (calcShareStatus) calcShareStatus.textContent = '';
      });
    }

    if (calcShareBtn) {
      calcShareBtn.addEventListener('click', function () {
        var url = syncCalcUrl();
        copyTextToClipboard(url, calcShareStatus, 'Copied shareable Dusklight score link.');
      });
    }

    updateCalc(false);
  }

  /* 5. Duality Peak: Goron Bowl Roll 64-Point Score Calculator (?preset= + ?white=&blue=&time=) */
  var bowlForm = document.getElementById('dp-bowl-calc');
  if (bowlForm) {
    var BOWL_PRESETS = {
      'safe-64': { white: 14, blue: 12, time: 14 },
      'blue-rush': { white: 8, blue: 15, time: 15 },
      'full-clear': { white: 27, blue: 16, time: 12 }
    };
    var inW = document.getElementById('bowl-white');
    var inB = document.getElementById('bowl-blue');
    var inT = document.getElementById('bowl-time');
    var outPins = document.getElementById('bowl-out-pins');
    var outBonus = document.getElementById('bowl-out-bonus');
    var outTotal = document.getElementById('bowl-out-total');
    var outStatus = document.getElementById('bowl-out-status');
    var bowlBtns = bowlForm.querySelectorAll('[data-bowl-preset]');
    var bowlShareBtn = document.getElementById('bowl-share');
    var bowlShareStatus = document.getElementById('bowl-share-status');

    function clampInt(el, min, max, fb) {
      var n = parseInt(el ? el.value : '', 10);
      if (isNaN(n)) n = fb;
      return Math.max(min, Math.min(max, n));
    }

    function syncBowlUrl() {
      var p = safeParams();
      p.set('white', String(clampInt(inW, 0, 27, 14)));
      p.set('blue', String(clampInt(inB, 0, 16, 12)));
      p.set('time', String(clampInt(inT, 0, 60, 14)));
      return replaceUrlParams(p, '#goron-bowl-calc');
    }

    function updateBowl(syncUrl) {
      var w = clampInt(inW, 0, 27, 14);
      var b = clampInt(inB, 0, 16, 12);
      var t = clampInt(inT, 0, 60, 14);
      var pinPts = w + (b * 3);
      var total = pinPts + t;
      var pass = total >= 64 && t > 0;
      if (outPins) outPins.textContent = pinPts + ' / 75 pts';
      if (outBonus) outBonus.textContent = '+' + t + ' pts';
      if (outTotal) outTotal.textContent = total + ' pts';
      if (outStatus) {
        if (t === 0) {
          outStatus.textContent = 'Time Up (finish before 60s)';
        } else if (pass) {
          outStatus.textContent = "PASS (>=64): Peak's Breeze / 50 Rupees";
        } else {
          outStatus.textContent = 'Need ' + (64 - total) + ' more pts to win';
        }
      }
      if (syncUrl) syncBowlUrl();
    }

    function applyBowlPreset(key, syncUrl) {
      var pr = BOWL_PRESETS[key];
      if (!pr) return;
      if (inW) inW.value = String(pr.white);
      if (inB) inB.value = String(pr.blue);
      if (inT) inT.value = String(pr.time);
      bowlBtns.forEach(function (btn) {
        var on = btn.getAttribute('data-bowl-preset') === key;
        btn.classList.toggle('is-active', on);
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      updateBowl(syncUrl);
    }

    var bp = safeParams();
    var initBP = bp.get('preset');
    if (initBP && BOWL_PRESETS[initBP]) applyBowlPreset(initBP, false);
    if (bp.has('white') && /^\d+$/.test(bp.get('white') || '') && inW) inW.value = String(Math.min(27, parseInt(bp.get('white'), 10)));
    if (bp.has('blue') && /^\d+$/.test(bp.get('blue') || '') && inB) inB.value = String(Math.min(16, parseInt(bp.get('blue'), 10)));
    if (bp.has('time') && /^\d+$/.test(bp.get('time') || '') && inT) inT.value = String(Math.min(60, parseInt(bp.get('time'), 10)));

    bowlBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyBowlPreset(btn.getAttribute('data-bowl-preset'), true);
        if (bowlShareStatus) bowlShareStatus.textContent = '';
      });
    });
    [inW, inB, inT].forEach(function (el) {
      if (el) {
        el.addEventListener('input', function () {
          bowlBtns.forEach(function (b) { b.classList.remove('is-active'); b.setAttribute('aria-pressed', 'false'); });
          updateBowl(true);
        });
      }
    });
    if (bowlShareBtn) {
      bowlShareBtn.addEventListener('click', function () {
        var url = syncBowlUrl();
        copyTextToClipboard(url, bowlShareStatus, 'Copied Goron Bowl Roll score link.');
      });
    }
    updateBowl(false);
  }

  /* 6. Dusk Island & Sails: Zero-storage URL Sail Collection Checklist (?owned=Default,Wind,...) */
  var sailChecks = document.querySelectorAll('input[data-sail-check]');
  if (sailChecks.length) {
    var sailProg = document.getElementById('sail-owned-status');
    var sailCheckShare = document.getElementById('sail-owned-share');
    var sailCheckShareStatus = document.getElementById('sail-owned-share-status');

    function updateSailProgress(syncUrl) {
      var owned = [];
      sailChecks.forEach(function (cb) {
        if (cb.checked) owned.push(cb.getAttribute('data-sail-check'));
      });
      if (sailProg) {
        sailProg.textContent = 'Collected: ' + owned.length + ' / ' + sailChecks.length + ' sails' + (owned.length === sailChecks.length ? ' (Complete Fleet!)' : '');
      }
      if (syncUrl) {
        var p = safeParams();
        if (owned.length) p.set('owned', owned.join(','));
        else p.delete('owned');
        return replaceUrlParams(p, '#all-sails');
      }
      return window.location.href;
    }

    var op = safeParams().get('owned');
    if (op) {
      var wanted = op.split(',').map(function (s) { return s.trim().toLowerCase(); });
      sailChecks.forEach(function (cb) {
        var id = (cb.getAttribute('data-sail-check') || '').toLowerCase();
        cb.checked = wanted.indexOf(id) !== -1;
      });
    }

    sailChecks.forEach(function (cb) {
      cb.addEventListener('change', function () {
        updateSailProgress(true);
        if (sailCheckShareStatus) sailCheckShareStatus.textContent = '';
      });
    });

    if (sailCheckShare) {
      sailCheckShare.addEventListener('click', function () {
        var url = updateSailProgress(true);
        copyTextToClipboard(url, sailCheckShareStatus, 'Copied your sail checklist URL (zero storage used).');
      });
    }

    updateSailProgress(false);
  }
})();
