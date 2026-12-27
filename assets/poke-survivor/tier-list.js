/* Local-only Tier List filter, sort and chip-anchor unlock for /poke-survivor/tier-list/ (no network, no storage). */
(function () {
  var q = document.getElementById('ps-tier-q');
  var tierSel = document.getElementById('ps-tier-filter');
  var catSel = document.getElementById('ps-tier-cat');
  var sideSel = document.getElementById('ps-tier-side');
  var sortSel = document.getElementById('ps-tier-sort');
  var resetBtn = document.getElementById('ps-tier-reset');
  var out = document.getElementById('ps-tier-count');
  var tbody = document.querySelector('#ps-tier-table tbody');
  if (!q || !tbody) return;

  var emptyRow = tbody.querySelector('tr[data-empty-row]');
  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-slug]'));
  if (!rows.length) return;

  var activeSlug = '';

  function selectOption(sel, val) {
    if (!sel || !val) return;
    var target = val.toLowerCase();
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value.toLowerCase() === target) {
        sel.value = sel.options[i].value;
        return;
      }
    }
  }

  function applyParams() {
    var params = new URLSearchParams(window.location.search);
    var slugParam = (params.get('pokemon') || params.get('entity') || '').trim().toLowerCase();
    var qParam = (params.get('q') || '').trim();
    var tParam = (params.get('tier') || '').trim();
    var cParam = (params.get('cat') || '').trim();
    var sParam = (params.get('side') || '').trim();
    if (slugParam) {
      var matched = rows.some(function (r) { return r.dataset.slug === slugParam; });
      if (matched) {
        activeSlug = slugParam;
      } else {
        q.value = slugParam;
      }
    } else if (qParam) {
      q.value = qParam;
    }
    selectOption(tierSel, tParam);
    selectOption(catSel, cParam);
    selectOption(sideSel, sParam);
  }

  function applySort() {
    var mode = sortSel ? sortSel.value : 'default';
    rows.sort(function (a, b) {
      if (mode === 'sa') return Number(b.dataset.sa) - Number(a.dataset.sa) || Number(a.dataset.idx) - Number(b.dataset.idx);
      if (mode === 'pa') return Number(b.dataset.pa) - Number(a.dataset.pa) || Number(a.dataset.idx) - Number(b.dataset.idx);
      if (mode === 'bst') return Number(b.dataset.bst) - Number(a.dataset.bst) || Number(a.dataset.idx) - Number(b.dataset.idx);
      if (mode === 'spd') return Number(b.dataset.spd) - Number(a.dataset.spd) || Number(a.dataset.idx) - Number(b.dataset.idx);
      if (mode === 'name') return a.dataset.name.localeCompare(b.dataset.name);
      return Number(a.dataset.idx) - Number(b.dataset.idx);
    });
    var frag = document.createDocumentFragment();
    for (var i = 0; i < rows.length; i++) frag.appendChild(rows[i]);
    if (emptyRow) frag.appendChild(emptyRow);
    tbody.appendChild(frag);
  }

  function rowText(r) {
    var cells = r.querySelectorAll('td');
    var parts = [];
    for (var i = 0; i < cells.length; i++) parts.push((cells[i].textContent || '').trim());
    return (parts.join(' ') + ' ' + (r.dataset.search || '')).toLowerCase();
  }

  function run() {
    var qv = q.value.trim().toLowerCase();
    var tv = tierSel ? tierSel.value : '';
    var cv = catSel ? catSel.value : '';
    var sv = sideSel ? sideSel.value : '';
    var shown = 0;
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var okSlug = !activeSlug || r.dataset.slug === activeSlug;
      var okTier = !tv || r.dataset.tier === tv;
      var okCat = !cv || r.dataset.cat === cv || (cv === 'mega' && r.dataset.mega === '1');
      var okSide = !sv || r.dataset.side === sv;
      var okQ = !qv || rowText(r).indexOf(qv) !== -1;
      var ok = okSlug && okTier && okCat && okSide && okQ;
      r.hidden = !ok;
      if (ok) shown++;
    }
    if (emptyRow) emptyRow.hidden = shown > 0;
    if (out) out.textContent = 'Showing ' + shown + ' of ' + rows.length + ' ranked Pokémon';
  }

  function resetAll() {
    activeSlug = '';
    q.value = '';
    if (tierSel) tierSel.value = '';
    if (catSel) catSel.value = '';
    if (sideSel) sideSel.value = '';
    if (sortSel) sortSel.value = 'default';
    applySort();
    run();
  }

  function unlockAndFocusHash(hashStr) {
    if (!hashStr || hashStr.indexOf('#mon-') !== 0) return;
    var targetId = hashStr.slice(1);
    var targetRow = document.getElementById(targetId);
    if (!targetRow || !tbody.contains(targetRow)) return;
    if (targetRow.hidden) {
      resetAll();
    }
    for (var i = 0; i < rows.length; i++) rows[i].classList.remove('ps-row-highlight');
    targetRow.classList.add('ps-row-highlight');
    if (typeof targetRow.scrollIntoView === 'function') {
      targetRow.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  // Listen to tier-grid chip clicks so hidden target rows unlock automatically (SOP 03 §8)
  var chips = document.querySelectorAll('.tier-grid a[href^="#mon-"]');
  for (var c = 0; c < chips.length; c++) {
    chips[c].addEventListener('click', function (ev) {
      var href = this.getAttribute('href') || '';
      if (href.indexOf('#mon-') === 0) {
        var targetEl = document.getElementById(href.slice(1));
        if (targetEl && targetEl.hidden) {
          resetAll();
        }
        setTimeout(function () { unlockAndFocusHash(href); }, 0);
      }
    });
  }

  window.addEventListener('hashchange', function () {
    unlockAndFocusHash(window.location.hash);
  });

  q.addEventListener('input', function () { activeSlug = ''; run(); });
  if (tierSel) tierSel.addEventListener('change', run);
  if (catSel) catSel.addEventListener('change', run);
  if (sideSel) sideSel.addEventListener('change', run);
  if (sortSel) sortSel.addEventListener('change', function () { applySort(); run(); });
  if (resetBtn) resetBtn.addEventListener('click', resetAll);

  applyParams();
  applySort();
  run();
  if (window.location.hash) {
    unlockAndFocusHash(window.location.hash);
  }
})();
