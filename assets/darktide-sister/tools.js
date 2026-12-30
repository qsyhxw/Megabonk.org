/* Darktide Sister Novitiate — Local interactive tools (zero network, zero storage).
   Handles:
   1. Hub 6-Act Faith Altar selector + dynamic ?primary= Faith Calculator deep-link
   2. Best Builds role/keystone filter (+ ?role= & ?keystone= URL sync & Copy Share Link)
   3. Weapons & Acts table filters (+ ?slot=, ?tier=, ?faith=, ?costband=, ?q=, ?sort= URL sync & Copy Share Link)
   4. Dual-Slot Faith Economy & CAR Calculator (+ ?preset=, ?primary=, ?secondary=, ?pool=, ?cut=, ?car= URL sync & Copy Share Link)
   5. Leveling 1-30 & Mastery Interactive Checklist (+ ?done= URL sync & Copy Progress Link)
*/
(function () {
  'use strict';

  function copyShareUrl(btn, statusEl, urlStr) {
    var msg = 'Copied share link!';
    function show(text) {
      if (statusEl) {
        statusEl.textContent = text;
        statusEl.hidden = false;
      }
      if (btn) {
        var orig = btn.getAttribute('data-orig-label') || btn.textContent;
        if (!btn.getAttribute('data-orig-label')) btn.setAttribute('data-orig-label', orig);
        btn.textContent = text;
        window.setTimeout(function () {
          btn.textContent = orig;
        }, 2000);
      }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(urlStr).then(
        function () { show(msg); },
        function () { show('URL updated in address bar'); }
      );
    } else {
      show('URL updated in address bar');
    }
  }

  function replaceSearch(params, hash) {
    if (!window.history || !window.history.replaceState) return;
    var qs = params.toString();
    var h = hash !== undefined ? hash : window.location.hash;
    var next = window.location.pathname + (qs ? '?' + qs : '') + (h || '');
    try {
      window.history.replaceState(null, '', next);
    } catch (_) {}
  }

  function initHubAltar() {
    var altar = document.querySelector('[data-faith-altar]');
    if (!altar) return;
    var pills = Array.prototype.slice.call(altar.querySelectorAll('.faith-pill'));
    var readout = altar.querySelector('[data-altar-readout]');
    var calcLink = altar.querySelector('[data-altar-calc-link]');
    var buildLink = altar.querySelector('[data-altar-build-link]');
    if (!pills.length || !readout) return;

    function selectPill(btn) {
      pills.forEach(function (p) {
        p.setAttribute('aria-pressed', p === btn ? 'true' : 'false');
      });
      var id = btn.getAttribute('data-id') || '';
      var name = btn.getAttribute('data-name') || '';
      var cost = btn.getAttribute('data-cost') || '';
      var role = btn.getAttribute('data-role') || '';
      var summary = btn.getAttribute('data-summary') || '';
      var best = btn.getAttribute('data-best') || '';
      var recSecondary = btn.getAttribute('data-rec-secondary') || 'sanctification-grenade';
      var recBuildHref = btn.getAttribute('data-rec-build-href') || '/darktide-sister/best-builds/';
      var recBuildLabel = btn.getAttribute('data-rec-build-label') || 'See matching build';

      readout.textContent = '';
      var titleEl = document.createElement('strong');
      titleEl.textContent = name + ' (' + cost + ' Faith · ' + role + '): ';
      readout.appendChild(titleEl);
      readout.appendChild(document.createTextNode(summary + ' Best with: ' + best + '.'));

      if (calcLink && id) {
        calcLink.setAttribute(
          'href',
          '/darktide-sister/acts-of-faith-talents/?primary=' +
            encodeURIComponent(id) +
            '&secondary=' +
            encodeURIComponent(recSecondary) +
            '&cut=1#faith-calculator'
        );
        calcLink.textContent = 'Test ' + name + ' in Faith Calculator →';
      }
      if (buildLink) {
        buildLink.setAttribute('href', recBuildHref);
        buildLink.textContent = recBuildLabel + ' →';
      }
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
    var shareBtn = form.querySelector('[data-build-share]');
    var countEl = document.querySelector('[data-build-count]');
    var emptyEl = document.querySelector('[data-build-empty]');
    var cards = Array.prototype.slice.call(document.querySelectorAll('.build-card-item'));
    if (!cards.length) return;

    function syncUrl() {
      var params = new URLSearchParams();
      if (roleSel && roleSel.value !== 'all') params.set('role', roleSel.value);
      if (ksSel && ksSel.value !== 'all') params.set('keystone', ksSel.value);
      replaceSearch(params, '');
    }

    function apply(shouldSync) {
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
      if (shouldSync) syncUrl();
    }

    var params = new URLSearchParams(window.location.search);
    var pRole = params.get('role');
    if (pRole && roleSel) {
      var rLow = pRole.toLowerCase();
      Array.prototype.slice.call(roleSel.options).forEach(function (o) {
        if (o.value.toLowerCase() === rLow || o.value.toLowerCase().indexOf(rLow) !== -1) {
          roleSel.value = o.value;
        }
      });
    }
    var pKs = params.get('keystone');
    if (pKs && ksSel) {
      var kLow = pKs.toLowerCase().replace(/-/g, ' ');
      Array.prototype.slice.call(ksSel.options).forEach(function (o) {
        var ov = o.value.toLowerCase().replace(/-/g, ' ');
        if (ov === kLow || (kLow.length >= 4 && ov.indexOf(kLow) !== -1)) {
          ksSel.value = o.value;
        }
      });
    }

    if (roleSel) roleSel.addEventListener('change', function () { apply(true); });
    if (ksSel) ksSel.addEventListener('change', function () { apply(true); });
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        if (roleSel) roleSel.value = 'all';
        if (ksSel) ksSel.value = 'all';
        apply(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        syncUrl();
        copyShareUrl(shareBtn, null, window.location.href);
      });
    }
    apply(false);
  }

  function initTableFilter(rootAttr, rowSelector, countAttr, emptyAttr) {
    var bar = document.querySelector('[' + rootAttr + ']');
    if (!bar) return null;
    var searchInput = bar.querySelector('input[type="search"]');
    var selects = Array.prototype.slice.call(bar.querySelectorAll('select[data-filter-key]'));
    var sortSelect = bar.querySelector('select[data-sort-select]');
    var resetBtn = bar.querySelector('[data-filter-reset]');
    var shareBtn = bar.querySelector('[data-filter-share]');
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

    function syncUrl(includeQuery) {
      var params = new URLSearchParams(window.location.search);
      if (searchInput) {
        var qv = searchInput.value.trim();
        if (includeQuery && qv) params.set('q', qv);
        else params.delete('q');
      }
      selects.forEach(function (sel) {
        var key = sel.getAttribute('data-filter-key');
        if (!key) return;
        if (sel.value !== 'all') params.set(key, sel.value);
        else params.delete(key);
      });
      if (sortSelect) {
        if (sortSelect.value !== 'cost-asc') params.set('sort', sortSelect.value);
        else params.delete('sort');
      }
      replaceSearch(params, window.location.hash);
    }

    function apply(shouldSync) {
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
      if (shouldSync) syncUrl(false);
    }

    function resetAll(shouldSync) {
      if (searchInput) searchInput.value = '';
      selects.forEach(function (sel) { sel.value = 'all'; });
      if (sortSelect) sortSelect.value = 'cost-asc';
      apply(Boolean(shouldSync));
    }

    // Apply URL query params (?slot=Melee, ?tier=S, ?faith=yes, ?q=Mace, ?sort=cost-desc)
    var params = new URLSearchParams(window.location.search);
    if (searchInput && params.get('q')) {
      searchInput.value = params.get('q');
    }
    selects.forEach(function (sel) {
      var key = sel.getAttribute('data-filter-key');
      if (key && params.get(key)) {
        var targetVal = params.get(key).toLowerCase();
        Array.prototype.slice.call(sel.options).forEach(function (opt) {
          if (opt.value.toLowerCase() === targetVal) sel.value = opt.value;
        });
      }
    });
    if (sortSelect && params.get('sort')) {
      var sVal = params.get('sort').toLowerCase();
      Array.prototype.slice.call(sortSelect.options).forEach(function (opt) {
        if (opt.value.toLowerCase() === sVal) sortSelect.value = opt.value;
      });
    }

    if (searchInput) searchInput.addEventListener('input', function () { apply(false); });
    selects.forEach(function (sel) { sel.addEventListener('change', function () { apply(true); }); });
    if (sortSelect) sortSelect.addEventListener('change', function () { apply(true); });
    if (resetBtn) resetBtn.addEventListener('click', function () { resetAll(true); });
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        syncUrl(true);
        copyShareUrl(shareBtn, null, window.location.href);
      });
    }

    function unlockAnchor(hash) {
      if (!hash || hash.length < 2) return;
      var id = hash.slice(1);
      var target = document.getElementById(id);
      if (target && target.hidden) {
        resetAll(false);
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
        resetAll(false);
      }
    });
    window.addEventListener('hashchange', function () {
      unlockAnchor(window.location.hash);
    });

    apply(false);
    if (window.location.hash) unlockAnchor(window.location.hash);
    return { reset: resetAll, apply: apply };
  }

  function fmtFaith(val) {
    var rounded = Math.round(val * 100) / 100;
    return Number.isInteger(rounded) ? String(rounded) : String(rounded);
  }

  var FAITH_PRESETS = {
    'holy-knight': { primary: 'shield-of-aversion', secondary: 'icon-of-purity', pool: true, cut: true, car: '12', label: 'Holy Knight Shield Tank' },
    'burning-mace': { primary: 'shield-of-aversion', secondary: 'sanctification-grenade', pool: false, cut: true, car: '12', label: 'Burning Mace Bruiser' },
    'eviscerator-dps': { primary: 'neural-whip', secondary: 'sanctification-grenade', pool: false, cut: true, car: '12', label: 'Penitent Eviscerator Auto-Chastise' },
    'relic-support': { primary: 'icon-of-purity', secondary: 'neural-whip', pool: true, cut: true, car: '12', label: 'Iconic Relic Support' },
    'exactor-leveling': { primary: 'neural-whip', secondary: 'sanctification-grenade', pool: false, cut: false, car: '0', label: 'Lv 1-15 Exactor Starter' }
  };

  function initFaithCalculator() {
    var calc = document.querySelector('[data-faith-calc]');
    if (!calc) return;
    var pSel = calc.querySelector('#faith-primary');
    var sSel = calc.querySelector('#faith-secondary');
    var poolChk = calc.querySelector('#faith-pool-boost');
    var costChk = calc.querySelector('#faith-cost-cut');
    var carSel = calc.querySelector('#faith-car');
    var out = calc.querySelector('[data-faith-output]');
    var shareBtn = calc.querySelector('[data-faith-share]');
    var presetBtns = Array.prototype.slice.call(calc.querySelectorAll('[data-faith-preset]'));
    if (!pSel || !sSel || !out) return;

    function setSelectVal(sel, val) {
      if (!sel || !val) return;
      var low = String(val).toLowerCase();
      Array.prototype.slice.call(sel.options).forEach(function (o) {
        if (o.value.toLowerCase() === low) sel.value = o.value;
      });
    }

    function syncUrl() {
      var params = new URLSearchParams(window.location.search);
      params.delete('preset');
      params.set('primary', pSel.value);
      params.set('secondary', sSel.value);
      params.set('pool', poolChk && poolChk.checked ? '1' : '0');
      params.set('cut', costChk && costChk.checked ? '1' : '0');
      if (carSel) params.set('car', carSel.value);
      replaceSearch(params, '#faith-calculator');
    }

    function markActivePreset(activeId) {
      presetBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-faith-preset') === activeId ? 'true' : 'false');
      });
    }

    function applyPreset(pid, shouldSync) {
      var pre = FAITH_PRESETS[pid];
      if (!pre) return;
      setSelectVal(pSel, pre.primary);
      setSelectVal(sSel, pre.secondary);
      if (poolChk) poolChk.checked = pre.pool;
      if (costChk) costChk.checked = pre.cut;
      if (carSel) setSelectVal(carSel, pre.car);
      markActivePreset(pid);
      update(shouldSync);
    }

    function update(shouldSync) {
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
      var carPct = carSel ? parseFloat(carSel.value || '0') : 0;
      var maxFaith = hasPoolBoost ? 150 : 100;
      var mult = hasCostCut ? 0.85 : 1.0;

      var pExact = pBase * mult;
      var sExact = sBase * mult;
      var totalExact = (pBase + sBase) * mult;
      var remainExact = maxFaith - totalExact;
      var shortExact = totalExact - maxFaith;
      var baseRate = 1.0 + carPct / 100.0;
      var regenSec = Math.round((totalExact / baseRate) * 10) / 10;
      var beaconRate = 1.375 + carPct / 100.0;
      var beaconSec = Math.round((totalExact / beaconRate) * 10) / 10;

      out.textContent = '';

      if (pVal !== 'none' && pVal === sVal) {
        var warn = document.createElement('div');
        var bw = document.createElement('strong');
        bw.textContent = 'Duplicate selection: ';
        warn.appendChild(bw);
        warn.appendChild(document.createTextNode('You can equip 0, 1, or 2 distinct Acts of Faith, not the same Act twice. Choose a different Act or set one slot to None.'));
        out.appendChild(warn);
        if (shouldSync) syncUrl();
        return;
      }

      var line1 = document.createElement('div');
      var b1 = document.createElement('strong');
      if (pVal === 'none' && sVal === 'none') {
        b1.textContent = '0 Acts Equipped (0 / ' + maxFaith + ' Faith): ';
        line1.appendChild(b1);
        line1.appendChild(document.createTextNode('Saves talent points and preserves your entire Faith pool for Auto-Chastise mitigation or Faith-powered weapon specials.'));
        out.appendChild(line1);
        if (shouldSync) syncUrl();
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
      var rateText = carPct > 0
        ? 'Passive refill (' + baseRate.toFixed(2) + ' Faith/s with +' + carPct + '% CAR Curios): ' + regenSec + 's total (' + beaconSec + 's at 25 Beacon stacks).'
        : 'Base passive refill (1.00 Faith/s, 0% CAR Curios): ' + regenSec + 's total (' + beaconSec + 's at 25 Beacon stacks).';
      var stanceTxt = '';
      if (pVal !== 'none' && sVal !== 'none') {
        stanceTxt = ' With Sainted Reliquae: ' + pName + ' triggers Attack Mode (+10% Strength); ' + sName + ' triggers Defence Mode (+20% Stamina Regen & +15% Toughness DR).';
      } else if (pVal !== 'none') {
        stanceTxt = ' With Sainted Reliquae: Primary slot (' + pName + ') triggers Attack Mode (+10% Strength).';
      } else {
        stanceTxt = ' With Sainted Reliquae: Secondary slot (' + sName + ') triggers Defence Mode (+20% Stamina Regen & +15% Toughness DR).';
      }
      line2.textContent = rateText + stanceTxt;

      out.appendChild(line1);
      out.appendChild(line2);
      if (shouldSync) syncUrl();
    }

    // Apply URL query params on load (?preset=..., or ?primary=...&secondary=...&pool=1&cut=1&car=12)
    var params = new URLSearchParams(window.location.search);
    var pPreset = params.get('preset');
    if (pPreset && FAITH_PRESETS[pPreset.toLowerCase()]) {
      applyPreset(pPreset.toLowerCase(), false);
    } else {
      if (params.get('primary')) setSelectVal(pSel, params.get('primary'));
      if (params.get('secondary')) setSelectVal(sSel, params.get('secondary'));
      if (params.has('pool') && poolChk) poolChk.checked = params.get('pool') === '1' || params.get('pool') === 'true';
      if (params.has('cut') && costChk) costChk.checked = params.get('cut') === '1' || params.get('cut') === 'true';
      if (params.get('car') && carSel) setSelectVal(carSel, params.get('car'));
      update(false);
    }

    pSel.addEventListener('change', function () { markActivePreset(''); update(true); });
    sSel.addEventListener('change', function () { markActivePreset(''); update(true); });
    if (poolChk) poolChk.addEventListener('change', function () { markActivePreset(''); update(true); });
    if (costChk) costChk.addEventListener('change', function () { markActivePreset(''); update(true); });
    if (carSel) carSel.addEventListener('change', function () { markActivePreset(''); update(true); });

    presetBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyPreset(btn.getAttribute('data-faith-preset'), true);
      });
    });

    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        syncUrl();
        copyShareUrl(shareBtn, null, window.location.href);
      });
    }
  }

  function initLevelingChecklist() {
    var box = document.querySelector('[data-leveling-checklist]');
    if (!box) return;
    var checks = Array.prototype.slice.call(box.querySelectorAll('input[type="checkbox"][data-step-id]'));
    var progressTxt = box.querySelector('[data-checklist-progress]');
    var barFill = box.querySelector('[data-checklist-fill]');
    var shareBtn = box.querySelector('[data-checklist-share]');
    var resetBtn = box.querySelector('[data-checklist-reset]');
    if (!checks.length) return;

    function syncUrl() {
      var done = checks.filter(function (c) { return c.checked; }).map(function (c) { return c.getAttribute('data-step-id'); });
      var params = new URLSearchParams(window.location.search);
      if (done.length) params.set('done', done.join(','));
      else params.delete('done');
      replaceSearch(params, '#leveling-tracker');
    }

    function render(shouldSync) {
      var doneCount = checks.filter(function (c) { return c.checked; }).length;
      var pct = Math.round((doneCount / checks.length) * 100);
      if (progressTxt) {
        progressTxt.textContent = doneCount + ' / ' + checks.length + ' milestones completed (' + pct + '%)';
      }
      if (barFill) {
        barFill.style.width = pct + '%';
      }
      checks.forEach(function (c) {
        var row = c.closest('.check-row');
        if (row) row.classList.toggle('is-done', c.checked);
      });
      if (shouldSync) syncUrl();
    }

    var params = new URLSearchParams(window.location.search);
    var doneParam = params.get('done');
    if (doneParam) {
      var set = {};
      doneParam.split(',').forEach(function (s) { set[s.trim()] = true; });
      checks.forEach(function (c) {
        if (set[c.getAttribute('data-step-id')]) c.checked = true;
      });
    }

    checks.forEach(function (c) {
      c.addEventListener('change', function () { render(true); });
    });
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        checks.forEach(function (c) { c.checked = false; });
        render(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        syncUrl();
        copyShareUrl(shareBtn, null, window.location.href);
      });
    }
    render(false);
  }

  document.addEventListener('DOMContentLoaded', function () {
    initHubAltar();
    initBuildFilter();
    initTableFilter('data-weapon-filter', '.weapon-row', 'data-weapon-count', 'data-weapon-empty');
    initTableFilter('data-act-filter', '.act-row', 'data-act-count', 'data-act-empty');
    initFaithCalculator();
    initLevelingChecklist();
  });
})();
