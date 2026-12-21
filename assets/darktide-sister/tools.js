/* Darktide Sister Novitiate — Local interactive tools (no network, no storage).
   Handles:
   1. Hub 6-Act Faith Altar selector
   2. Best Builds role/keystone filter (+ URL ?role= pre-selection)
   3. Weapons Tier List & Database search/filter (+ URL ?slot= pre-selection & chip hash unlock)
   4. Acts of Faith table filter + Dual-Slot Faith Economy calculator
*/
(function () {
  'use strict';

  function initHubAltar() {
    var altar = document.querySelector('[data-faith-altar]');
    if (!altar) return;
    var pills = Array.prototype.slice.call(altar.querySelectorAll('.faith-pill'));
    var readout = altar.querySelector('[data-altar-readout]');
    if (!pills.length || !readout) return;

    function selectPill(btn) {
      pills.forEach(function (p) {
        p.setAttribute('aria-pressed', p === btn ? 'true' : 'false');
      });
      var name = btn.getAttribute('data-name') || '';
      var cost = btn.getAttribute('data-cost') || '';
      var role = btn.getAttribute('data-role') || '';
      var summary = btn.getAttribute('data-summary') || '';
      var best = btn.getAttribute('data-best') || '';

      readout.textContent = '';
      var titleEl = document.createElement('strong');
      titleEl.textContent = name + ' (' + cost + ' Faith · ' + role + '): ';
      readout.appendChild(titleEl);
      readout.appendChild(document.createTextNode(summary + ' Best with: ' + best + '.'));
    }

    pills.forEach(function (btn) {
      btn.addEventListener('click', function () {
        selectPill(btn);
      });
    });
  }

  function initBuildFilter() {
    var form = document.querySelector('[data-build-filter]');
    if (!form) return;
    var roleSel = form.querySelector('#build-role');
    var ksSel = form.querySelector('#build-keystone');
    var resetBtn = form.querySelector('[data-build-reset]');
    var countEl = document.querySelector('[data-build-count]');
    var emptyEl = document.querySelector('[data-build-empty]');
    var cards = Array.prototype.slice.call(document.querySelectorAll('.build-card-item'));
    if (!cards.length) return;

    function apply() {
      var role = roleSel ? roleSel.value : 'all';
      var ks = ksSel ? ksSel.value : 'all';
      var visible = 0;
      cards.forEach(function (card) {
        var r = card.getAttribute('data-role') || '';
        var k = card.getAttribute('data-keystone') || '';
        var ok = (role === 'all' || r === role) && (ks === 'all' || k === ks);
        card.hidden = !ok;
        if (ok) visible++;
      });
      if (countEl) {
        countEl.textContent = 'Showing ' + visible + ' of ' + cards.length + ' verified builds';
      }
      if (emptyEl) {
        emptyEl.hidden = visible > 0;
      }
    }

    var params = new URLSearchParams(window.location.search);
    var pRole = params.get('role');
    if (pRole && roleSel) {
      Array.prototype.slice.call(roleSel.options).forEach(function (o) {
        if (o.value.toLowerCase() === pRole.toLowerCase()) roleSel.value = o.value;
      });
    }

    if (roleSel) roleSel.addEventListener('change', apply);
    if (ksSel) ksSel.addEventListener('change', apply);
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        if (roleSel) roleSel.value = 'all';
        if (ksSel) ksSel.value = 'all';
        apply();
      });
    }
    apply();
  }

  function initTableFilter(rootAttr, rowSelector, countAttr, emptyAttr) {
    var bar = document.querySelector('[' + rootAttr + ']');
    if (!bar) return null;
    var searchInput = bar.querySelector('input[type="search"]');
    var selects = Array.prototype.slice.call(bar.querySelectorAll('select[data-filter-key]'));
    var sortSelect = bar.querySelector('select[data-sort-select]');
    var resetBtn = bar.querySelector('[data-filter-reset]');
    var countEl = document.querySelector('[' + countAttr + ']');
    var emptyRow = document.querySelector('[' + emptyAttr + ']');
    var rows = Array.prototype.slice.call(document.querySelectorAll(rowSelector));
    if (!rows.length) return null;

    function applySort() {
      if (!sortSelect) return;
      var tbody = rows[0].parentNode;
      if (!tbody) return;
      var mode = sortSelect.value;
      var sorted = rows.slice().sort(function (a, b) {
        if (mode === 'cost-asc') return Number(a.getAttribute('data-cost') || 0) - Number(b.getAttribute('data-cost') || 0);
        if (mode === 'cost-desc') return Number(b.getAttribute('data-cost') || 0) - Number(a.getAttribute('data-cost') || 0);
        var na = (a.getAttribute('data-name') || '').toLowerCase();
        var nb = (b.getAttribute('data-name') || '').toLowerCase();
        return na < nb ? -1 : (na > nb ? 1 : 0);
      });
      sorted.forEach(function (tr) {
        tbody.insertBefore(tr, emptyRow || null);
      });
    }

    function rowText(tr) {
      var cells = Array.prototype.slice.call(tr.querySelectorAll('td, th'));
      return cells.map(function (c) { return (c.textContent || '').trim(); }).join(' ').toLowerCase();
    }

    function apply() {
      applySort();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : '';
      var visible = 0;
      rows.forEach(function (row) {
        var ok = true;
        if (q && rowText(row).indexOf(q) === -1) ok = false;
        selects.forEach(function (sel) {
          var key = sel.getAttribute('data-filter-key');
          var val = sel.value;
          if (val !== 'all' && key) {
            var rv = (row.getAttribute('data-' + key) || '').toLowerCase();
            if (rv !== val.toLowerCase()) ok = false;
          }
        });
        row.hidden = !ok;
        if (ok) visible++;
      });
      if (countEl) {
        countEl.textContent = 'Showing ' + visible + ' of ' + rows.length + ' entries';
      }
      if (emptyRow) {
        emptyRow.hidden = visible > 0;
      }
    }

    function resetAll() {
      if (searchInput) searchInput.value = '';
      selects.forEach(function (sel) { sel.value = 'all'; });
      if (sortSelect) sortSelect.value = 'cost-asc';
      apply();
    }

    // Apply URL query params (?slot=Melee, ?tier=S, etc.)
    var params = new URLSearchParams(window.location.search);
    selects.forEach(function (sel) {
      var key = sel.getAttribute('data-filter-key');
      if (key && params.get(key)) {
        var targetVal = params.get(key).toLowerCase();
        Array.prototype.slice.call(sel.options).forEach(function (opt) {
          if (opt.value.toLowerCase() === targetVal) sel.value = opt.value;
        });
      }
    });

    if (searchInput) searchInput.addEventListener('input', apply);
    selects.forEach(function (sel) { sel.addEventListener('change', apply); });
    if (sortSelect) sortSelect.addEventListener('change', apply);
    if (resetBtn) resetBtn.addEventListener('click', resetAll);

    // Anchor auto-unlock for tier chips / fragment links targeting filtered rows
    function unlockAnchor(hash) {
      if (!hash || hash.length < 2) return;
      var id = hash.slice(1);
      var target = document.getElementById(id);
      if (target && target.hidden) {
        resetAll();
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }

    document.addEventListener('click', function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!link) return;
      var h = link.getAttribute('href');
      if (!h || h.length < 2) return;
      var target = document.getElementById(h.slice(1));
      if (target && target.hidden) {
        resetAll();
      }
    });
    window.addEventListener('hashchange', function () {
      unlockAnchor(window.location.hash);
    });

    apply();
    if (window.location.hash) unlockAnchor(window.location.hash);
    return { reset: resetAll, apply: apply };
  }

  function fmtFaith(val) {
    var rounded = Math.round(val * 100) / 100;
    return Number.isInteger(rounded) ? String(rounded) : String(rounded);
  }

  function initFaithCalculator() {
    var calc = document.querySelector('[data-faith-calc]');
    if (!calc) return;
    var pSel = calc.querySelector('#faith-primary');
    var sSel = calc.querySelector('#faith-secondary');
    var poolChk = calc.querySelector('#faith-pool-boost');
    var costChk = calc.querySelector('#faith-cost-cut');
    var out = calc.querySelector('[data-faith-output]');
    if (!pSel || !sSel || !out) return;

    function update() {
      var pOpt = pSel.options[pSel.selectedIndex];
      var sOpt = sSel.options[sSel.selectedIndex];
      var pVal = pOpt.value;
      var sVal = sOpt.value;
      var pName = pOpt.getAttribute('data-name') || pOpt.textContent;
      var sName = sOpt.getAttribute('data-name') || sOpt.textContent;
      var pBase = parseFloat(pOpt.getAttribute('data-cost') || '0');
      var sBase = parseFloat(sOpt.getAttribute('data-cost') || '0');
      var hasPoolBoost = Boolean(poolChk && poolChk.checked);
      var hasCostCut = Boolean(costChk && costChk.checked);
      var maxFaith = hasPoolBoost ? 150 : 100;
      var mult = hasCostCut ? 0.85 : 1.0;

      // Keep exact arithmetic until final display formatting
      var pExact = pBase * mult;
      var sExact = sBase * mult;
      var totalExact = (pBase + sBase) * mult;
      var remainExact = maxFaith - totalExact;
      var shortExact = totalExact - maxFaith;
      var regenSec = Math.ceil(totalExact - 1e-9);

      out.textContent = '';

      if (pVal !== 'none' && pVal === sVal) {
        var warn = document.createElement('div');
        var bw = document.createElement('strong');
        bw.textContent = 'Duplicate selection: ';
        warn.appendChild(bw);
        warn.appendChild(document.createTextNode('You can equip 0, 1, or 2 distinct Acts of Faith, not the same Act twice. Choose a different Act or set one slot to None.'));
        out.appendChild(warn);
        return;
      }

      var line1 = document.createElement('div');
      var b1 = document.createElement('strong');
      if (pVal === 'none' && sVal === 'none') {
        b1.textContent = '0 Acts Equipped (0 / ' + maxFaith + ' Faith): ';
        line1.appendChild(b1);
        line1.appendChild(document.createTextNode('Saves talent points and preserves your entire Faith pool for Auto-Chastise mitigation or Faith-powered weapon specials.'));
        out.appendChild(line1);
        return;
      }

      var slotDesc = (pVal === 'none' ? 'Empty (0)' : fmtFaith(pExact) + ' (' + pName + ')') +
        ' + ' + (sVal === 'none' ? 'Empty (0)' : fmtFaith(sExact) + ' (' + sName + ')');
      b1.textContent = 'Exact Cost: ' + slotDesc + ' = ' + fmtFaith(totalExact) + ' / ' + maxFaith + ' Faith. ';
      line1.appendChild(b1);

      var activeCount = (pVal !== 'none' ? 1 : 0) + (sVal !== 'none' ? 1 : 0);
      var verdict;
      if (totalExact <= maxFaith + 1e-9) {
        if (activeCount === 1) {
          var singleName = pVal !== 'none' ? pName : sName;
          verdict = 'Can cast ' + singleName + ' cleanly from full Faith (' + fmtFaith(Math.max(0, remainExact)) + ' Faith left).';
        } else {
          verdict = 'Can cast both back-to-back from full Faith (' + fmtFaith(Math.max(0, remainExact)) + ' Faith left).';
        }
      } else {
        var baseSum = pBase + sBase;
        var poolOnlyFits = !hasPoolBoost && (baseSum * mult <= 150 + 1e-9);
        var costOnlyFits = !hasCostCut && (baseSum * 0.85 <= maxFaith + 1e-9);
        var bothFit = !hasPoolBoost && !hasCostCut && (baseSum * 0.85 <= 150 + 1e-9);
        var rec;
        if (poolOnlyFits && costOnlyFits) {
          rec = 'add Path of the Reliquarius (+50 Max Faith) or Miraculous Resilience (-15% Cost)';
        } else if (poolOnlyFits) {
          rec = 'add Path of the Reliquarius (+50 Max Faith)';
        } else if (costOnlyFits) {
          rec = 'add Miraculous Resilience (-15% Cost)';
        } else if (bothFit) {
          rec = 'requires both Path of the Reliquarius (+50 Max Faith) and Miraculous Resilience (-15% Cost)';
        } else {
          rec = 'weave Apostate Execution, God Emperor\'s Beacon, or Unshakable Faith between casts';
        }
        verdict = 'Cannot double-cast from ' + maxFaith + ' max Faith (short by ' + fmtFaith(shortExact) + ' Faith — ' + rec + ').';
      }
      line1.appendChild(document.createTextNode(verdict));

      var line2 = document.createElement('div');
      line2.style.marginTop = '6px';
      var stanceTxt = '';
      if (pVal !== 'none' && sVal !== 'none') {
        stanceTxt = ' With Sainted Reliquae: ' + pName + ' triggers Attack Mode (+10% Strength); ' + sName + ' triggers Defence Mode (+20% Stamina Regen & +15% Toughness DR).';
      } else if (pVal !== 'none') {
        stanceTxt = ' With Sainted Reliquae: Primary slot (' + pName + ') triggers Attack Mode (+10% Strength).';
      } else {
        stanceTxt = ' With Sainted Reliquae: Secondary slot (' + sName + ') triggers Defence Mode (+20% Stamina Regen & +15% Toughness DR).';
      }
      line2.textContent = 'Base passive refill (1 Faith/s): ' + regenSec + 's total.' + stanceTxt;

      out.appendChild(line1);
      out.appendChild(line2);
    }

    pSel.addEventListener('change', update);
    sSel.addEventListener('change', update);
    if (poolChk) poolChk.addEventListener('change', update);
    if (costChk) costChk.addEventListener('change', update);
    update();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initHubAltar();
    initBuildFilter();
    initTableFilter('data-weapon-filter', '.weapon-row', 'data-weapon-count', 'data-weapon-empty');
    initTableFilter('data-act-filter', '.act-row', 'data-act-count', 'data-act-empty');
    initFaithCalculator();
  });
})();
