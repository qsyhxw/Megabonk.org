/* PokéDive Moves & Mastery Evolution filter + sort + zero-storage URL share (SOP 08 F4 + 03 §8). Zero dependencies. */
(function () {
  var form = document.getElementById('pd-moves-filter');
  var tbody = document.getElementById('pd-mastery-body');
  var countEl = document.getElementById('pd-moves-count');
  var emptyRow = document.getElementById('pd-moves-empty');
  if (!form || !tbody || !countEl) return;

  var qInput = document.getElementById('pd-move-search');
  var typeSel = document.getElementById('pd-move-type');
  var shapeSel = document.getElementById('pd-move-shape');
  var statusSel = document.getElementById('pd-move-status');
  var sortSel = document.getElementById('pd-move-sort');
  var resetBtn = document.getElementById('pd-move-reset');
  var shareBtn = document.getElementById('pd-move-share');
  var shareNote = document.getElementById('pd-move-share-note');

  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-slug]'));
  var total = rows.length;

  var DMG_RANK = { 'very high': 4, 'high': 3, 'medium': 2, 'low': 1, 'no damage': 0 };
  var CD_RANK = { 'no wait': 0, 'short': 1, 'medium': 2, 'long': 3 };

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
    sel.selectedIndex = 0;
    return false;
  }

  function rowSearchText(tr) {
    if (tr._pdSearchText !== undefined) return tr._pdSearchText;
    var parts = [];
    for (var i = 0; i < tr.cells.length; i++) {
      parts.push((tr.cells[i].textContent || '').trim());
    }
    tr._pdSearchText = parts.join(' ').replace(/\s+/g, ' ').toLowerCase();
    return tr._pdSearchText;
  }

  function buildShareUrl() {
    var params = new URLSearchParams();
    var q = (qInput ? qInput.value : '').trim();
    var tp = typeSel ? typeSel.value : '';
    var sh = shapeSel ? shapeSel.value : '';
    var st = statusSel ? statusSel.value : '';
    var so = sortSel ? sortSel.value : 'type';
    if (tp) params.set('type', tp);
    if (sh) params.set('shape', sh);
    if (st) params.set('status', st);
    if (so && so !== 'type') params.set('sort', so);
    if (q) params.set('q', q.slice(0, 80));
    var qs = params.toString();
    var base = window.location.origin + window.location.pathname;
    return base + (qs ? '?' + qs : '') + (window.location.hash || '');
  }

  function syncUrl() {
    try {
      var params = new URLSearchParams();
      var q = (qInput ? qInput.value : '').trim();
      var tp = typeSel ? typeSel.value : '';
      var sh = shapeSel ? shapeSel.value : '';
      var st = statusSel ? statusSel.value : '';
      var so = sortSel ? sortSel.value : 'type';
      if (tp) params.set('type', tp);
      if (sh) params.set('shape', sh);
      if (st) params.set('status', st);
      if (so && so !== 'type') params.set('sort', so);
      if (q) params.set('q', q.slice(0, 80));
      var qs = params.toString();
      var next = window.location.pathname + (qs ? '?' + qs : '') + (window.location.hash || '');
      if (window.history && typeof window.history.replaceState === 'function') {
        window.history.replaceState(null, '', next);
      }
    } catch (e) {}
  }

  function sortRows() {
    var mode = sortSel ? sortSel.value : 'type';
    rows.sort(function (a, b) {
      var an = (a.getAttribute('data-name') || '').toLowerCase();
      var bn = (b.getAttribute('data-name') || '').toLowerCase();
      var at = (a.getAttribute('data-type') || '').toLowerCase();
      var bt = (b.getAttribute('data-type') || '').toLowerCase();
      if (mode === 'name') {
        return an < bn ? -1 : an > bn ? 1 : 0;
      }
      if (mode === 'damage') {
        var ad = DMG_RANK[(a.getAttribute('data-damage') || '').toLowerCase()] || 0;
        var bd = DMG_RANK[(b.getAttribute('data-damage') || '').toLowerCase()] || 0;
        if (bd !== ad) return bd - ad;
        return an < bn ? -1 : an > bn ? 1 : 0;
      }
      if (mode === 'cooldown') {
        var ac = CD_RANK[(a.getAttribute('data-cooldown') || '').toLowerCase()];
        var bc = CD_RANK[(b.getAttribute('data-cooldown') || '').toLowerCase()];
        if (ac === undefined) ac = 9;
        if (bc === undefined) bc = 9;
        if (ac !== bc) return ac - bc;
        return an < bn ? -1 : an > bn ? 1 : 0;
      }
      if (at !== bt) return at < bt ? -1 : 1;
      return an < bn ? -1 : an > bn ? 1 : 0;
    });
    for (var i = 0; i < rows.length; i++) {
      tbody.appendChild(rows[i]);
    }
    if (emptyRow) tbody.appendChild(emptyRow);
  }

  function applyFilters(shouldSync) {
    sortRows();
    var q = (qInput ? qInput.value : '').trim().slice(0, 80).toLowerCase();
    var tp = typeSel ? typeSel.value.toLowerCase() : '';
    var sh = shapeSel ? shapeSel.value.toLowerCase() : '';
    var st = statusSel ? statusSel.value.toLowerCase() : '';
    var shown = 0;

    for (var i = 0; i < rows.length; i++) {
      var tr = rows[i];
      var ok = true;
      if (tp && (tr.getAttribute('data-type') || '').toLowerCase() !== tp) ok = false;
      if (ok && sh && (tr.getAttribute('data-shape') || '').toLowerCase() !== sh) ok = false;
      if (ok && st && (tr.getAttribute('data-status') || '').toLowerCase() !== st) ok = false;
      if (ok && q && rowSearchText(tr).indexOf(q) === -1) ok = false;
      tr.hidden = !ok;
      if (ok) shown++;
    }

    if (emptyRow) emptyRow.hidden = shown > 0;
    countEl.textContent = 'Showing ' + shown + ' of ' + total + ' mastery evolution chains';
    if (shouldSync) syncUrl();
  }

  function resetAll() {
    if (qInput) qInput.value = '';
    if (typeSel) typeSel.selectedIndex = 0;
    if (shapeSel) shapeSel.selectedIndex = 0;
    if (statusSel) statusSel.selectedIndex = 0;
    if (sortSel) sortSel.selectedIndex = 0;
    if (shareNote) shareNote.textContent = '';
    applyFilters(true);
  }

  function unlockHashTarget() {
    var h = (window.location.hash || '').replace(/^#/, '');
    if (!h) return;
    var el = document.getElementById(h);
    if (el && el.tagName === 'TR' && el.hidden) {
      resetAll();
      if (typeof el.scrollIntoView === 'function') {
        el.scrollIntoView({ block: 'center' });
      }
    }
  }

  function handleShare() {
    var url = buildShareUrl();
    syncUrl();
    var showMsg = function (msg) {
      if (shareNote) shareNote.textContent = msg;
    };
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(url).then(function () {
        showMsg('Copied share link to clipboard.');
      }, function () {
        showMsg('Copy blocked — copy the link from your address bar.');
      });
    } else {
      showMsg('Share URL updated in address bar — copy it directly.');
    }
  }

  try {
    var params = new URLSearchParams(window.location.search || '');
    setSelectSafe(typeSel, params.get('type'));
    setSelectSafe(shapeSel, params.get('shape'));
    setSelectSafe(statusSel, params.get('status'));
    setSelectSafe(sortSel, params.get('sort'));
    var qParam = params.get('q');
    if (qParam && qInput) qInput.value = String(qParam).slice(0, 80);
  } catch (e) {}

  var presetLinks = document.querySelectorAll('[data-move-preset]');
  for (var p = 0; p < presetLinks.length; p++) {
    presetLinks[p].addEventListener('click', function (ev) {
      var raw = this.getAttribute('data-move-preset') || '';
      if (!raw) return;
      ev.preventDefault();
      try {
        var sp = new URLSearchParams(raw);
        if (qInput) qInput.value = (sp.get('q') || '').slice(0, 80);
        setSelectSafe(typeSel, sp.get('type'));
        setSelectSafe(shapeSel, sp.get('shape'));
        setSelectSafe(statusSel, sp.get('status'));
        setSelectSafe(sortSel, sp.get('sort') || 'type');
        applyFilters(true);
        form.scrollIntoView({ block: 'nearest' });
      } catch (e) {}
    });
  }

  if (qInput) qInput.addEventListener('input', function () { applyFilters(true); });
  if (typeSel) typeSel.addEventListener('change', function () { applyFilters(true); });
  if (shapeSel) shapeSel.addEventListener('change', function () { applyFilters(true); });
  if (statusSel) statusSel.addEventListener('change', function () { applyFilters(true); });
  if (sortSel) sortSel.addEventListener('change', function () { applyFilters(true); });
  if (resetBtn) resetBtn.addEventListener('click', resetAll);
  if (shareBtn) shareBtn.addEventListener('click', handleShare);
  window.addEventListener('hashchange', unlockHashTarget);

  applyFilters(false);
  unlockHashTarget();
})();
