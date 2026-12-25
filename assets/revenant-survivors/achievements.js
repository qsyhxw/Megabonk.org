/* Revenant Survivors — Read-only Achievements Filter & Sort (zero network, zero storage). */
(function () {
  'use strict';
  var form = document.getElementById('ach-filter-form');
  var tbody = document.getElementById('ach-tbody');
  if (!form || !tbody) return;

  var qInput = document.getElementById('ach-search');
  var catSelect = document.getElementById('ach-cat');
  var visSelect = document.getElementById('ach-vis');
  var sortSelect = document.getElementById('ach-sort');
  var countEl = document.getElementById('ach-count');
  var resetBtn = document.getElementById('ach-reset');
  var emptyRow = document.getElementById('ach-empty');

  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-slug]'));
  var total = rows.length;
  var exactSlug = '';

  function selectValueIfValid(sel, val) {
    if (!sel || !val) return false;
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value === val) {
        sel.value = val;
        return true;
      }
    }
    return false;
  }

  function rowText(tr) {
    var cells = tr.querySelectorAll('td');
    var parts = [];
    for (var i = 0; i < cells.length; i++) {
      var t = (cells[i].textContent || '').replace(/\s+/g, ' ').trim();
      if (t) parts.push(t);
    }
    var slug = tr.getAttribute('data-slug') || '';
    if (slug) parts.push(slug);
    return parts.join(' ').toLowerCase();
  }

  var meta = rows.map(function (tr, idx) {
    return {
      el: tr,
      idx: idx,
      slug: (tr.getAttribute('data-slug') || '').toLowerCase(),
      name: (tr.getAttribute('data-name') || '').toLowerCase(),
      cat: tr.getAttribute('data-cat') || '',
      hidden: tr.getAttribute('data-hidden') === '1',
      pct: parseFloat(tr.getAttribute('data-pct') || '0') || 0,
      text: rowText(tr)
    };
  });

  function sortItems(mode) {
    meta.sort(function (a, b) {
      if (mode === 'pct-desc') return (b.pct - a.pct) || (a.idx - b.idx);
      if (mode === 'pct-asc') return (a.pct - b.pct) || (a.idx - b.idx);
      if (mode === 'name-asc') return a.name.localeCompare(b.name) || (a.idx - b.idx);
      return a.idx - b.idx;
    });
    for (var i = 0; i < meta.length; i++) {
      tbody.appendChild(meta[i].el);
    }
    if (emptyRow) tbody.appendChild(emptyRow);
  }

  function apply() {
    var q = (qInput ? qInput.value : '').trim().toLowerCase();
    var cat = catSelect ? catSelect.value : 'all';
    var vis = visSelect ? visSelect.value : 'all';
    var sortMode = sortSelect ? sortSelect.value : 'pct-desc';

    sortItems(sortMode);

    var shown = 0;
    for (var i = 0; i < meta.length; i++) {
      var m = meta[i];
      var matchCat = (cat === 'all') || (m.cat === cat);
      var matchVis = (vis === 'all') || (vis === 'hidden' && m.hidden) || (vis === 'visible' && !m.hidden);
      var matchQ = !q || m.text.indexOf(q) !== -1;
      var matchSlug = !exactSlug || m.slug === exactSlug;
      var ok = matchCat && matchVis && matchQ && matchSlug;
      m.el.hidden = !ok;
      if (ok) shown++;
    }

    if (emptyRow) emptyRow.hidden = shown > 0;
    if (countEl) {
      countEl.textContent = 'Showing ' + shown + ' of ' + total + ' achievements';
    }
  }

  function resetAll() {
    exactSlug = '';
    if (qInput) qInput.value = '';
    if (catSelect) catSelect.value = 'all';
    if (visSelect) visSelect.value = 'all';
    if (sortSelect) sortSelect.value = 'pct-desc';
    apply();
  }

  function revealHashTarget(hash) {
    if (!hash || hash.charAt(0) !== '#') return;
    var id = hash.slice(1);
    if (!id) return;
    var target = document.getElementById(id);
    if (!target || !tbody.contains(target)) return;
    if (target.hidden) {
      resetAll();
    }
    if (typeof target.scrollIntoView === 'function') {
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  // Initialize from allowlisted enum / known-slug URL parameters only (no free-text ?q= in URL; no CSS selector interpolation).
  try {
    var params = new URLSearchParams(window.location.search);
    var pCat = params.get('cat');
    var pVis = params.get('vis');
    var pSort = params.get('sort');
    var pAch = params.get('ach');
    if (pCat) selectValueIfValid(catSelect, pCat);
    if (pVis) selectValueIfValid(visSelect, pVis);
    if (pSort) selectValueIfValid(sortSelect, pSort);
    if (pAch) {
      var norm = pAch.trim().toLowerCase();
      for (var j = 0; j < meta.length; j++) {
        if (meta[j].slug === norm) {
          exactSlug = norm;
          break;
        }
      }
    }
  } catch (e) {
    // Ignore malformed query string
  }

  if (qInput) {
    qInput.addEventListener('input', function () {
      exactSlug = '';
      apply();
    });
  }
  if (catSelect) catSelect.addEventListener('change', apply);
  if (visSelect) visSelect.addEventListener('change', apply);
  if (sortSelect) sortSelect.addEventListener('change', apply);
  if (resetBtn) {
    resetBtn.addEventListener('click', function (ev) {
      ev.preventDefault();
      resetAll();
    });
  }
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    apply();
  });

  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (href.indexOf('#ach-') === 0) {
      revealHashTarget(href);
    }
  });
  window.addEventListener('hashchange', function () {
    revealHashTarget(window.location.hash);
  });

  apply();
  if (window.location.hash && window.location.hash.indexOf('#ach-') === 0) {
    revealHashTarget(window.location.hash);
  }
})();
