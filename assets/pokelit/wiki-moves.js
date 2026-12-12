(async function () {
  const root = document.getElementById('wiki-moves');
  if (!root) return;
  const search = root.querySelector('input');
  const [type, variant, order] = root.querySelectorAll('select');
  const [prev, next] = root.querySelectorAll('button');
  const body = root.querySelector('tbody');
  const status = root.querySelector('[role=status]');
  try {
    const response = await fetch('/assets/pokelit/moves-20261212.json');
    if (!response.ok) throw Error('Missing index');
    const rows = await response.json();
    const limit = 20;
    let start = 0;
    function render() {
      const q = search.value.trim().toLowerCase();
      const hits = rows.filter(([name, t, cd, shiny, evo]) =>
        (!type.value || t === type.value) &&
        (!variant.value || shiny === (variant.value === 'Shiny')) &&
        (name + ' ' + evo).toLowerCase().includes(q));
      if (order.selectedIndex) hits.sort((a, b) => a[2] - b[2]);
      body.replaceChildren();
      for (const [name, t, cd, shiny, evo] of hits.slice(start, start + limit)) {
        const tr = body.insertRow();
        for (const value of [name, t, cd + ' s', shiny ? 'Shiny' : 'Standard', evo]) tr.insertCell().textContent = value;
      }
      prev.disabled = start === 0;
      next.disabled = start + limit >= hits.length;
      status.textContent = hits.length ? (start + 1) + '–' + Math.min(start + limit, hits.length) + ' of ' + hits.length : 'No matches. Clear the search or choose All variants.';
    }
    for (const el of [search, type, variant, order]) el.oninput = () => { start = 0; render(); };
    prev.onclick = () => { start -= limit; render(); root.scrollIntoView({block: 'start'}); };
    next.onclick = () => { start += limit; render(); root.scrollIntoView({block: 'start'}); };
    render();
  } catch {
    status.textContent = 'The index could not load. Open the live wiki above to look up a move.';
  }
})();
