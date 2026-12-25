(async function () {
  const root = document.getElementById('wiki-pokedex');
  if (!root) return;
  const search = root.querySelector('[data-dex-q]');
  const selType = root.querySelector('[data-dex-type]');
  const selRarity = root.querySelector('[data-dex-rarity]');
  const selRegion = root.querySelector('[data-dex-region]');
  const selFlag = root.querySelector('[data-dex-flag]');
  const selSort = root.querySelector('[data-dex-sort]');
  const resetBtn = root.querySelector('[data-dex-reset]');
  const prev = root.querySelector('[data-dex-prev]');
  const next = root.querySelector('[data-dex-next]');
  const body = root.querySelector('tbody');
  const status = root.querySelector('[role=status]');

  const RARITY_LABEL = {1: '1★ Common', 2: '2★ Uncommon', 3: '3★ Rare', 4: '4★ Epic', 5: '5★ Legendary', 6: '6★ Primordial'};

  function setSelectSafe(sel, rawVal) {
    if (!sel || rawVal === null || rawVal === undefined) return;
    const wanted = String(rawVal).trim().toLowerCase();
    if (!wanted) return;
    for (let i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value.toLowerCase() === wanted) {
        sel.selectedIndex = i;
        return;
      }
    }
  }

  function applyQueryParams() {
    const params = new URLSearchParams(window.location.search);
    if (search && params.has('q')) search.value = params.get('q') || '';
    setSelectSafe(selType, params.get('type'));
    setSelectSafe(selRarity, params.get('rarity'));
    setSelectSafe(selRegion, params.get('region'));
    setSelectSafe(selFlag, params.get('flag'));
    setSelectSafe(selSort, params.get('sort'));
  }

  try {
    const response = await fetch('/assets/pokelit/pokedex-20261226.json');
    if (!response.ok) throw Error('Missing pokedex');
    const rows = await response.json();
    const limit = 25;
    let start = 0;

    function render() {
      const q = (search ? search.value : '').trim().toLowerCase();
      const tVal = selType ? selType.value.toLowerCase() : '';
      const rVal = selRarity ? selRarity.value : '';
      const gVal = selRegion ? selRegion.value.toLowerCase() : '';
      const fVal = selFlag ? selFlag.value.toLowerCase() : '';
      const sVal = selSort ? selSort.value : 'at';

      const hits = rows.filter((row) => {
        const [id, name, types, rarity, region, hp, sp, at, bst, flags, pName, pDesc, mega] = row;
        if (tVal && types.toLowerCase().split('/').indexOf(tVal) === -1) return false;
        if (rVal && String(rarity) !== rVal) return false;
        if (gVal && region.toLowerCase() !== gVal) return false;
        if (fVal && flags.toLowerCase().split(' ').indexOf(fVal) === -1) return false;
        if (q) {
          const hay = ('#' + id + ' ' + name + ' ' + types + ' ' + region + ' ' + pName + ' ' + pDesc + ' ' + mega).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });

      if (sVal === 'at') hits.sort((a, b) => (b[7] - a[7]) || (b[8] - a[8]) || (a[0] - b[0]));
      else if (sVal === 'bst') hits.sort((a, b) => (b[8] - a[8]) || (b[7] - a[7]) || (a[0] - b[0]));
      else if (sVal === 'hp') hits.sort((a, b) => (b[5] - a[5]) || (b[8] - a[8]) || (a[0] - b[0]));
      else if (sVal === 'sp') hits.sort((a, b) => (b[6] - a[6]) || (b[8] - a[8]) || (a[0] - b[0]));
      else hits.sort((a, b) => a[0] - b[0]);

      body.replaceChildren();
      if (!hits.length) {
        const tr = body.insertRow();
        const td = tr.insertCell();
        td.colSpan = 7;
        td.textContent = 'No Pokémon match these filters. Click Reset filters to show all ' + rows.length + ' entries.';
      } else {
        for (const row of hits.slice(start, start + limit)) {
          const [id, name, types, rarity, region, hp, sp, at, bst, , pName, pDesc, mega] = row;
          const tr = body.insertRow();
          const c0 = tr.insertCell();
          const strong = document.createElement('strong');
          strong.textContent = '#' + id + ' ' + name;
          c0.appendChild(strong);
          if (mega) {
            const sub = document.createElement('span');
            sub.className = 'dex-sub';
            sub.textContent = ' · ' + mega;
            c0.appendChild(sub);
          }
          tr.insertCell().textContent = types;
          tr.insertCell().textContent = RARITY_LABEL[rarity] || (rarity + '★');
          tr.insertCell().textContent = at.toFixed(2) + '×';
          tr.insertCell().textContent = hp + ' / ' + sp;
          tr.insertCell().textContent = String(bst);
          tr.insertCell().textContent = pName + ': ' + pDesc;
        }
      }

      if (prev) prev.disabled = start === 0;
      if (next) next.disabled = start + limit >= hits.length;
      if (status) {
        status.textContent = hits.length
          ? 'Showing ' + (start + 1) + '–' + Math.min(start + limit, hits.length) + ' of ' + hits.length + ' Pokémon (out of ' + rows.length + ')'
          : '0 of ' + rows.length + ' Pokémon matched.';
      }
    }

    applyQueryParams();
    for (const el of [search, selType, selRarity, selRegion, selFlag, selSort]) {
      if (!el) continue;
      el.addEventListener(el === search ? 'input' : 'change', () => {
        start = 0;
        render();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        if (search) search.value = '';
        for (const s of [selType, selRarity, selRegion, selFlag]) if (s) s.selectedIndex = 0;
        if (selSort) selSort.selectedIndex = 0;
        start = 0;
        render();
      });
    }
    if (prev) prev.addEventListener('click', () => { start = Math.max(0, start - limit); render(); root.scrollIntoView({block: 'start'}); });
    if (next) next.addEventListener('click', () => { start += limit; render(); root.scrollIntoView({block: 'start'}); });
    render();
  } catch {
    if (status) status.textContent = 'Pokédex data could not load. Reload or check the live PokéLit wiki.';
  }
})();
