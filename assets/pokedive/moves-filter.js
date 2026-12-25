/* PokéDive Moves & Mastery Evolution filter + sort (SOP 08 F4 + 03 §8). Zero dependencies. */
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

  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-slug]'));
  var total = rows.length;

  var DMG_RANK = { 'very high': 4, 'high': 3, 'medium': 2, 'low': 1, 'no damage': 0 };
  var CD_RANK = { 'no wait': 0, 'short': 1, 'medium': 2, 'long': 3 };

  function setSelectSafe(sel, val) {
    if (!sel || !val) return false;
    var target = String(val).toLowerCase();
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value.toLowerCase() === target) {
        sel.selectedIndex = i;
        return true;
      }
    }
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

  function applyFilters() {
    sortRows();
    var q = (qInput ? qInput.value : '').trim().toLowerCase();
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
  }

  function resetAll() {
    if (qInput) qInput.value = '';
    if (typeSel) typeSel.selectedIndex = 0;
    if (shapeSel) shapeSel.selectedIndex = 0;
    if (statusSel) statusSel.selectedIndex = 0;
    if (sortSel) sortSel.selectedIndex = 0;
    applyFilters();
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

  try {
    var params = new URLSearchParams(window.location.search || '');
    setSelectSafe(typeSel, params.get('type'));
    setSelectSafe(shapeSel, params.get('shape'));
    setSelectSafe(statusSel, params.get('status'));
    setSelectSafe(sortSel, params.get('sort'));
    var qParam = params.get('q');
    if (qParam && qInput) qInput.value = qParam.slice(0, 80);
  } catch (e) {}

  if (qInput) qInput.addEventListener('input', applyFilters);
  if (typeSel) typeSel.addEventListener('change', applyFilters);
  if (shapeSel) shapeSel.addEventListener('change', applyFilters);
  if (statusSel) statusSel.addEventListener('change', applyFilters);
  if (sortSel) sortSel.addEventListener('change', applyFilters);
  if (resetBtn) resetBtn.addEventListener('click', resetAll);
  window.addEventListener('hashchange', unlockHashTarget);

  applyFilters();
  unlockHashTarget();
})();
