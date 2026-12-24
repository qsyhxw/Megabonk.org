(() => {
  const form = document.getElementById('codes-filter');
  const queryInput = document.getElementById('codes-query');
  const categorySelect = document.getElementById('codes-category');
  const resetBtn = document.getElementById('codes-reset');
  const countEl = document.getElementById('codes-count');
  const table = document.getElementById('codes-table');
  if (!form || !table) return;

  const isDe = (document.documentElement.lang || '').toLowerCase().startsWith('de');
  const txt = isDe
    ? {
        empty: n => `0 von ${n} Inkantationen angezeigt. Filter zurücksetzen oder das andere Universum prüfen.`,
        all: n => `Alle ${n} Inkantationen angezeigt.`,
        some: (v, n) => `${v} von ${n} Inkantationen angezeigt.`,
        copy: 'Kopieren',
        copied: 'Kopiert',
        manual: 'Manuell kopieren',
      }
    : {
        empty: n => `Showing 0 of ${n} incantation codes. Clear filters or check the other universe.`,
        all: n => `Showing all ${n} incantation codes.`,
        some: (v, n) => `Showing ${v} of ${n} incantation codes.`,
        copy: 'Copy',
        copied: 'Copied',
        manual: 'Copy manually',
      };

  const tabs = [...form.querySelectorAll('.wh-codes-tab')];
  const rows = [...table.querySelectorAll('tbody tr[data-code]')];
  const emptyRow = document.getElementById('codes-empty-row');
  let activeScope = 'all';

  function rowSearchText(row) {
    if (row._searchCache) return row._searchCache;
    const parts = [];
    for (const cell of row.cells) {
      parts.push((cell.textContent || '').trim());
    }
    if (row.dataset.update) parts.push(row.dataset.update);
    row._searchCache = parts.join(' ').toLowerCase();
    return row._searchCache;
  }

  function applyFilters() {
    const term = (queryInput.value || '').trim().toLowerCase();
    const cat = categorySelect.value;
    let visible = 0;

    for (const row of rows) {
      const uni = row.dataset.universe || '';
      const rowCat = row.dataset.category || '';
      const rowUpd = row.dataset.update || '';

      let scopeOk = true;
      if (activeScope === '40K') scopeOk = uni === '40K';
      else if (activeScope === 'AoS') scopeOk = uni === 'AoS';
      else if (activeScope === 'Universal') scopeOk = uni === 'Universal';
      else if (activeScope === 'fu1') scopeOk = rowUpd === 'Free Update 1';

      const catOk = cat === 'all' || rowCat === cat;
      const textOk = !term || rowSearchText(row).includes(term);

      const show = scopeOk && catOk && textOk;
      row.hidden = !show;
      if (show) visible += 1;
    }

    if (emptyRow) emptyRow.hidden = visible > 0;
    if (countEl) {
      if (visible === 0) {
        countEl.textContent = txt.empty(rows.length);
      } else if (visible === rows.length) {
        countEl.textContent = txt.all(rows.length);
      } else {
        countEl.textContent = txt.some(visible, rows.length);
      }
    }
  }

  function setScope(nextScope) {
    activeScope = nextScope;
    for (const btn of tabs) {
      btn.setAttribute('aria-pressed', btn.dataset.scope === activeScope ? 'true' : 'false');
    }
    applyFilters();
  }

  function selectCodeText(codeEl) {
    if (!codeEl || !window.getSelection || !document.createRange) return;
    try {
      const range = document.createRange();
      range.selectNodeContents(codeEl);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_) {
      // ignore selection error
    }
  }

  function fallbackExecCopy(text) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-9999px';
    ta.style.left = '-9999px';
    document.body.appendChild(ta);
    let ok = false;
    try {
      ta.focus();
      ta.select();
      ta.setSelectionRange(0, text.length);
      ok = document.execCommand('copy') === true;
    } catch (_) {
      ok = false;
    } finally {
      document.body.removeChild(ta);
    }
    return ok;
  }

  function showCopyState(btn, state, label, codeEl) {
    if (btn._timer) clearTimeout(btn._timer);
    btn.dataset.state = state;
    btn.textContent = label;
    if (state === 'manual') selectCodeText(codeEl);
    btn._timer = setTimeout(() => {
      delete btn.dataset.state;
      btn.textContent = txt.copy;
    }, 2200);
  }

  function handleCopy(btn) {
    const code = btn.dataset.copy || '';
    const row = btn.closest('tr');
    const codeEl = row ? row.querySelector('code.wh-code-val') : null;
    if (!code) return;

    const tryFallback = () => {
      if (fallbackExecCopy(code)) {
        showCopyState(btn, 'copied', txt.copied, codeEl);
      } else {
        showCopyState(btn, 'manual', txt.manual, codeEl);
      }
    };

    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        const p = navigator.clipboard.writeText(code);
        if (p && typeof p.then === 'function') {
          p.then(
            () => showCopyState(btn, 'copied', txt.copied, codeEl),
            () => tryFallback()
          );
          return;
        }
      } catch (_) {
        tryFallback();
        return;
      }
    }
    tryFallback();
  }

  form.addEventListener('submit', e => e.preventDefault());
  tabs.forEach(btn => btn.addEventListener('click', () => setScope(btn.dataset.scope || 'all')));
  queryInput.addEventListener('input', applyFilters);
  categorySelect.addEventListener('change', applyFilters);

  const resetAll = () => {
    queryInput.value = '';
    categorySelect.value = 'all';
    setScope('all');
  };
  if (resetBtn) resetBtn.addEventListener('click', resetAll);

  table.addEventListener('click', e => {
    if (e.target.closest('#codes-empty-reset')) {
      resetAll();
      return;
    }
    const copyBtn = e.target.closest('.wh-copy-btn');
    if (copyBtn) {
      handleCopy(copyBtn);
    }
  });

  // Support optional URL query parameters (?u=40K|AoS|Universal|fu1&q=...)
  try {
    const params = new URLSearchParams(window.location.search);
    const u = params.get('u');
    const q = params.get('q');
    const c = params.get('cat');
    if (q) queryInput.value = q;
    if (c && [...categorySelect.options].some(o => o.value === c)) categorySelect.value = c;
    if (u && tabs.some(b => b.dataset.scope === u)) {
      setScope(u);
      return;
    }
  } catch (_) {
    // ignore URL parse issues
  }
  applyFilters();
})();
