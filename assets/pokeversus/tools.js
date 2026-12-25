/* PokéVersus local read-only filters, sorters, deep-link & anchor unlock (SOP 08 F4 / 03 §8).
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

    // Precompute cell text joined by spaces to prevent cross-column concatenation false matches.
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

    // Read URL query params safely without interpolating into CSS selectors.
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

    // Unlock hidden target row when clicking in-page chips or navigating via hash.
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

  function init() {
    var widgets = document.querySelectorAll('[data-pv-tool]');
    for (var i = 0; i < widgets.length; i++) {
      initTableTool(widgets[i]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
