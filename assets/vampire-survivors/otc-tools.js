/* Lightweight filter, sort, and copy tools for Ode to Castlevania guides (no network, no storage). */
(function () {
  'use strict';

  function initFilterTable(box) {
    var tableId = box.getAttribute('data-table');
    var table = tableId ? document.getElementById(tableId) : null;
    if (!table || !table.tBodies || !table.tBodies[0]) return;

    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-row]'));
    var searchInput = box.querySelector('[data-search]');
    var selects = Array.prototype.slice.call(box.querySelectorAll('select[data-filter]'));
    var sortSelect = box.querySelector('select[data-sort]');
    var resetBtn = box.querySelector('[data-reset]');
    var countEl = box.querySelector('[data-count]');
    var emptyRow = tbody.querySelector('tr[data-empty]');

    // Preselect query params safely without CSS selector interpolation (08 F4).
    var params = new URLSearchParams(window.location.search);
    selects.forEach(function (sel) {
      var paramName = sel.getAttribute('data-param');
      if (!paramName) return;
      var wanted = params.get(paramName);
      if (!wanted) return;
      for (var i = 0; i < sel.options.length; i++) {
        if (sel.options[i].value === wanted) {
          sel.value = wanted;
          break;
        }
      }
    });
    if (searchInput) {
      var qParam = params.get('q');
      if (qParam) searchInput.value = qParam;
    }

    function rowText(tr) {
      var cells = tr.querySelectorAll('td, th');
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        var t = (cells[i].textContent || '').trim();
        if (t) parts.push(t);
      }
      return parts.join(' ').toLowerCase();
    }

    var rowMeta = rows.map(function (tr, idx) {
      return {
        el: tr,
        orig: idx,
        text: rowText(tr),
        name: (tr.getAttribute('data-name') || '').toLowerCase(),
        group: (tr.getAttribute('data-group') || '').toLowerCase(),
        order: Number(tr.getAttribute('data-order') || idx)
      };
    });

    function applySort() {
      if (!sortSelect) return;
      var mode = sortSelect.value || 'default';
      var sorted = rowMeta.slice();
      if (mode === 'name-asc') {
        sorted.sort(function (a, b) { return a.name.localeCompare(b.name); });
      } else if (mode === 'name-desc') {
        sorted.sort(function (a, b) { return b.name.localeCompare(a.name); });
      } else if (mode === 'group-asc') {
        sorted.sort(function (a, b) { return a.group.localeCompare(b.group) || a.orig - b.orig; });
      } else {
        sorted.sort(function (a, b) { return a.order - b.order; });
      }
      sorted.forEach(function (item) {
        tbody.appendChild(item.el);
      });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : '';
      var activeFilters = selects.map(function (sel) {
        return {
          attr: sel.getAttribute('data-filter'),
          val: sel.value
        };
      });
      var shown = 0;
      rowMeta.forEach(function (item) {
        var ok = true;
        if (q && item.text.indexOf(q) === -1) ok = false;
        if (ok) {
          for (var i = 0; i < activeFilters.length; i++) {
            var f = activeFilters[i];
            if (f.val && item.el.getAttribute('data-' + f.attr) !== f.val) {
              ok = false;
              break;
            }
          }
        }
        item.el.hidden = !ok;
        if (ok) shown++;
      });
      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + shown + ' of ' + rowMeta.length + ' entries';
      }
    }

    if (searchInput) searchInput.addEventListener('input', applyFilter);
    selects.forEach(function (sel) {
      sel.addEventListener('change', applyFilter);
    });
    if (sortSelect) {
      sortSelect.addEventListener('change', function () {
        applySort();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        if (searchInput) searchInput.value = '';
        selects.forEach(function (sel) { sel.selectedIndex = 0; });
        if (sortSelect) sortSelect.selectedIndex = 0;
        applySort();
        applyFilter();
      });
    }

    applySort();
    applyFilter();
  }

  function selectCodeText(btn) {
    var row = btn.closest('tr');
    var codeEl = row ? row.querySelector('code') : null;
    if (!codeEl || !window.getSelection) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(codeEl);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_) {}
  }

  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-9999px';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand('copy') === true;
    } catch (_) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function setBtnLabel(btn, label) {
    btn.textContent = label;
    if (btn._copyTimer) clearTimeout(btn._copyTimer);
    btn._copyTimer = setTimeout(function () {
      btn.textContent = 'Copy';
    }, 1800);
  }

  function handleCopyClick(btn) {
    var text = btn.getAttribute('data-copy') || '';
    if (!text) return;
    function onFail() {
      var ok = fallbackCopy(text);
      if (ok) {
        setBtnLabel(btn, 'Copied');
      } else {
        selectCodeText(btn);
        setBtnLabel(btn, 'Copy manually');
      }
    }
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === 'function') {
          p.then(function () { setBtnLabel(btn, 'Copied'); }, onFail);
        } else {
          setBtnLabel(btn, 'Copied');
        }
      } catch (_) {
        onFail();
      }
    } else {
      onFail();
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    var boxes = document.querySelectorAll('[data-otc-filter]');
    for (var i = 0; i < boxes.length; i++) initFilterTable(boxes[i]);

    document.addEventListener('click', function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest('button[data-copy]') : null;
      if (!btn) return;
      handleCopyClick(btn);
    });
  });
})();
