/* Local memory-only interactive tools for /hyrule-survivors/ (no network, no storage) */
(function () {
  'use strict';

  /* 1. Hub Chronicle Quick Finder tabs */
  var tabButtons = document.querySelectorAll('[data-hs-tab]');
  var tabPanels = document.querySelectorAll('[data-hs-panel]');
  if (tabButtons.length && tabPanels.length) {
    function activateTab(key) {
      tabButtons.forEach(function (btn) {
        var active = btn.getAttribute('data-hs-tab') === key;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      tabPanels.forEach(function (panel) {
        panel.hidden = panel.getAttribute('data-hs-panel') !== key;
      });
    }
    tabButtons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        activateTab(btn.getAttribute('data-hs-tab'));
      });
    });
  }

  /* 2. Install Page: Setup Path Selector */
  var setupSelect = document.getElementById('hs-setup-select');
  var setupOut = document.getElementById('hs-setup-output');
  var setupRows = document.querySelectorAll('tr[data-setup-id]');
  if (setupSelect && setupOut && setupRows.length) {
    function renderSetup(id) {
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
    }
    setupSelect.addEventListener('change', function () {
      renderSetup(setupSelect.value);
    });
    renderSetup(setupSelect.value);
  }

  /* 3. Generic Filterable Table with URL preselect & hash auto-unlock */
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
    var emptyRow = tbody.querySelector('tr[data-empty-row]');

    function rowSearchText(tr) {
      var cells = tr.querySelectorAll('td');
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || '').trim());
      }
      return parts.join(' ').toLowerCase();
    }

    function applyFilter() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : '';
      var valA = selectA ? selectA.value : 'all';
      var valB = selectB ? selectB.value : 'all';
      var shown = 0;
      rows.forEach(function (tr) {
        var okA = valA === 'all' || (tr.getAttribute('data-filter-a') || '') === valA;
        var okB = valB === 'all' || (tr.getAttribute('data-filter-b') || '') === valB;
        var okQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        var visible = okA && okB && okQ;
        tr.hidden = !visible;
        if (visible) shown++;
      });
      if (emptyRow) emptyRow.hidden = shown > 0;
      if (statusEl) {
        statusEl.textContent = 'Showing ' + shown + ' of ' + rows.length + ' ' + cfg.label;
      }
    }

    function resetAll() {
      if (searchInput) searchInput.value = '';
      if (selectA) selectA.value = 'all';
      if (selectB) selectB.value = 'all';
      applyFilter();
    }

    /* URL query preselection */
    try {
      var params = new URLSearchParams(window.location.search);
      if (cfg.paramA && selectA && params.has(cfg.paramA)) {
        var wantedA = params.get(cfg.paramA);
        for (var i = 0; i < selectA.options.length; i++) {
          if (selectA.options[i].value === wantedA) {
            selectA.value = wantedA;
            break;
          }
        }
      }
      if (cfg.paramB && selectB && params.has(cfg.paramB)) {
        var wantedB = params.get(cfg.paramB);
        for (var j = 0; j < selectB.options.length; j++) {
          if (selectB.options[j].value === wantedB) {
            selectB.value = wantedB;
            break;
          }
        }
      }
    } catch (e) {}

    if (searchInput) searchInput.addEventListener('input', applyFilter);
    if (selectA) selectA.addEventListener('change', applyFilter);
    if (selectB) selectB.addEventListener('change', applyFilter);
    if (resetBtn) resetBtn.addEventListener('click', resetAll);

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

    applyFilter();
    if (window.location.hash) unlockHashTarget(window.location.hash);
  }

  initTableFilter({
    tableId: 'bp-table',
    searchId: 'bp-search',
    selectAId: 'bp-site',
    selectBId: 'bp-age',
    statusId: 'bp-status',
    resetId: 'bp-reset',
    paramA: 'site',
    paramB: 'age',
    label: 'blueprints'
  });

  initTableFilter({
    tableId: 'temple-table',
    searchId: 'temple-search',
    selectAId: 'temple-floor',
    statusId: 'temple-status',
    resetId: 'temple-reset',
    paramA: 'floor',
    label: 'Temple of Light floors'
  });

  initTableFilter({
    tableId: 'dl-arena-table',
    searchId: 'dl-search',
    statusId: 'dl-status',
    resetId: 'dl-reset',
    label: 'Dusklight arenas'
  });

  /* 4. Dusklight Survivors Score & Difficulty Multiplier Calculator */
  var calcForm = document.getElementById('dl-score-calc');
  if (calcForm) {
    var ids = ['calc-enemy-hp', 'calc-boss-hp', 'calc-dmg', 'calc-spd', 'calc-horde', 'calc-secs', 'calc-kills', 'calc-elites', 'calc-extra', 'calc-level', 'calc-win'];
    function valNum(id, fallback) {
      var el = document.getElementById(id);
      if (!el) return fallback;
      var v = parseFloat(el.value);
      return isNaN(v) ? fallback : v;
    }
    function updateCalc() {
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

      /* Exact integer/rational math (0.5-step multipliers doubled to integers) to avoid IEEE-754 floor-off-by-1 */
      var e2 = Math.round(eHp * 2);
      var b2 = Math.round(bHp * 2);
      var d2 = Math.round(dmg * 2);
      var s2 = Math.round(spd * 2);
      var h2 = Math.max(2, Math.round(horde * 2));
      var multSum2 = e2 + b2 + d2 + s2 + h2; /* exact multiplier = multSum2 / 10 */
      var mult = multSum2 / 10;

      var fixedPts = (secs * 2) + (elites * 500) + (extra * 250) + (Math.max(0, lvl - 1) * 50) + (won ? 3000 : 0);
      var baseNum = (BigInt(fixedPts) * BigInt(h2)) + (BigInt(kills) * 20n);
      var baseDen = BigInt(h2);
      var baseFloor = Number(baseNum / baseDen);
      var total = Number((baseNum * BigInt(multSum2)) / (baseDen * 10n));

      /* Meta levels from 0 XP: Lv2=2000, Lv3=2500, Lv4=3000... */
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
    }
    ids.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) {
        el.addEventListener('input', updateCalc);
        el.addEventListener('change', updateCalc);
      }
    });
    updateCalc();
  }
})();
