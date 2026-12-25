/* PokéSolaire interactive database filters, sorting, URL preselect & hash unlock (SOP v3.41-v3.106). */
(function () {
  'use strict';

  function norm(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function setSelectSafe(selectEl, rawVal) {
    if (!selectEl || rawVal == null) return false;
    var target = String(rawVal);
    var opts = selectEl.options;
    for (var i = 0; i < opts.length; i++) {
      if (opts[i].value === target) {
        selectEl.value = target;
        return true;
      }
    }
    selectEl.value = '';
    return false;
  }

  function initWidget(root) {
    var table = root.querySelector('table');
    if (!table || !table.tBodies || !table.tBodies.length) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-row]'));
    if (!rows.length) return;

    var searchInput = root.querySelector('[data-filter-search]');
    var selects = Array.prototype.slice.call(root.querySelectorAll('select[data-filter-key]'));
    var sortSelect = root.querySelector('select[data-sort-select]');
    var resetBtn = root.querySelector('[data-filter-reset]');
    var countEl = root.querySelector('[data-filter-count]');
    var emptyRow = tbody.querySelector('tr[data-empty-row]');
    var noun = root.getAttribute('data-noun') || 'entries';
    var exactSlug = '';

    rows.forEach(function (tr) {
      var cells = Array.prototype.slice.call(tr.cells);
      var joined = cells.map(function (c) { return norm(c.textContent); }).join(' ');
      tr._searchText = joined + ' ' + norm(tr.getAttribute('data-slug') || '');
    });

    function sortRows() {
      if (!sortSelect) return;
      var val = sortSelect.value || sortSelect.getAttribute('data-default-sort') || '';
      if (!val) return;
      var parts = val.split(':');
      var key = parts[0];
      var dir = parts[1] === 'desc' ? -1 : 1;
      var isNum = parts[2] === 'num';
      rows.sort(function (a, b) {
        var av = a.getAttribute('data-' + key) || '';
        var bv = b.getAttribute('data-' + key) || '';
        if (isNum) {
          var an = parseFloat(av);
          var bn = parseFloat(bv);
          if (isNaN(an)) an = 0;
          if (isNaN(bn)) bn = 0;
          if (an !== bn) return (an - bn) * dir;
        } else {
          var cmp = av.localeCompare(bv, undefined, { numeric: true, sensitivity: 'base' });
          if (cmp !== 0) return cmp * dir;
        }
        return (a.getAttribute('data-name') || '').localeCompare(b.getAttribute('data-name') || '');
      });
      rows.forEach(function (tr) { tbody.appendChild(tr); });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      var q = searchInput ? norm(searchInput.value) : '';
      var activeFilters = selects.map(function (sel) {
        return { key: sel.getAttribute('data-filter-key'), val: sel.value };
      }).filter(function (f) { return f.val !== ''; });

      var shown = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (exactSlug) {
          if ((tr.getAttribute('data-slug') || '') !== exactSlug) ok = false;
        } else if (q) {
          if (tr._searchText.indexOf(q) === -1) ok = false;
        }
        if (ok) {
          for (var i = 0; i < activeFilters.length; i++) {
            var f = activeFilters[i];
            var rv = tr.getAttribute('data-' + f.key) || '';
            if (rv !== f.val) { ok = false; break; }
          }
        }
        tr.hidden = !ok;
        if (ok) shown++;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + shown + ' of ' + rows.length + ' ' + noun;
      }
    }

    function resetAll() {
      exactSlug = '';
      if (searchInput) searchInput.value = '';
      selects.forEach(function (sel) { sel.value = ''; });
      applyFilter();
    }

    function unlockHashTarget(hashStr) {
      var id = (hashStr || '').replace(/^#/, '');
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        resetAll();
      }
      target.classList.add('is-highlighted');
      try { target.scrollIntoView({ block: 'center' }); } catch (e) {}
      setTimeout(function () { target.classList.remove('is-highlighted'); }, 2200);
    }

    // Read URL query params safely without CSS selector interpolation
    try {
      var params = new URLSearchParams(window.location.search || '');
      var slugParam = params.get('entity') || params.get('rune') || params.get('pokemon') || params.get('item');
      if (slugParam) {
        var cleaned = norm(slugParam);
        var hasMatch = rows.some(function (tr) { return (tr.getAttribute('data-slug') || '') === cleaned; });
        if (hasMatch) {
          exactSlug = cleaned;
          if (searchInput) searchInput.value = slugParam;
        }
      } else if (params.get('q') && searchInput) {
        searchInput.value = params.get('q');
      }
      selects.forEach(function (sel) {
        var key = sel.getAttribute('data-filter-key');
        var pv = params.get(key);
        if (pv !== null) setSelectSafe(sel, pv);
      });
      if (sortSelect && params.get('sort')) {
        setSelectSafe(sortSelect, params.get('sort'));
      }
    } catch (e) {}

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        exactSlug = '';
        applyFilter();
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener('change', function () {
        applyFilter();
      });
    });
    if (sortSelect) {
      sortSelect.addEventListener('change', function () {
        sortRows();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', resetAll);
    }

    document.addEventListener('click', function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var href = a.getAttribute('href') || '';
      if (href.length > 1) {
        setTimeout(function () { unlockHashTarget(href); }, 0);
      }
    });
    window.addEventListener('hashchange', function () {
      unlockHashTarget(window.location.hash);
    });

    sortRows();
    applyFilter();
    if (window.location.hash) unlockHashTarget(window.location.hash);
  }

  document.addEventListener('DOMContentLoaded', function () {
    var widgets = document.querySelectorAll('[data-psol-table]');
    for (var i = 0; i < widgets.length; i++) {
      initWidget(widgets[i]);
    }
  });
})();
