/* Local-only ability table filter & sort for /poke-survivor/abilities/ (no network, no storage). */
(function () {
  var q = document.getElementById('ps-ab-q');
  var c = document.getElementById('ps-ab-cat');
  var sortSel = document.getElementById('ps-ab-sort');
  var customOnly = document.getElementById('ps-ab-custom');
  var out = document.getElementById('ps-ab-count');
  var tbody = document.querySelector('#ps-abilities-table tbody');
  if (!q || !tbody) return;
  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr'));
  if (!rows.length) return;

  function applyParams() {
    var params = new URLSearchParams(window.location.search);
    var pq = params.get('q') || params.get('ability') || '';
    var pc = params.get('cat') || '';
    var pu = params.get('custom');
    if (pq) q.value = pq;
    if (pc && c) {
      for (var i = 0; i < c.options.length; i++) {
        if (c.options[i].value.toLowerCase() === pc.toLowerCase()) {
          c.value = c.options[i].value;
          break;
        }
      }
    }
    if (pu === '1' && customOnly) customOnly.checked = true;
  }

  function applySort() {
    if (!sortSel) return;
    var mode = sortSel.value;
    rows.sort(function (a, b) {
      if (mode === 'name') return a.dataset.name.localeCompare(b.dataset.name);
      if (mode === 'pokes') return (Number(b.dataset.pokes) - Number(a.dataset.pokes)) || a.dataset.name.localeCompare(b.dataset.name);
      return Number(a.dataset.idx) - Number(b.dataset.idx);
    });
    var frag = document.createDocumentFragment();
    for (var i = 0; i < rows.length; i++) frag.appendChild(rows[i]);
    tbody.appendChild(frag);
  }

  function run() {
    var qv = q.value.trim().toLowerCase();
    var cv = c ? c.value : '';
    var uv = customOnly ? customOnly.checked : false;
    var shown = 0;
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var ok = (!cv || r.dataset.cat === cv)
        && (!uv || r.dataset.custom === '1')
        && (!qv || r.dataset.search.indexOf(qv) !== -1);
      r.hidden = !ok;
      if (ok) shown++;
    }
    if (out) out.textContent = 'Showing ' + shown + ' of ' + rows.length + ' abilities';
  }

  applyParams();
  q.addEventListener('input', run);
  if (c) c.addEventListener('change', run);
  if (customOnly) customOnly.addEventListener('change', run);
  if (sortSel) sortSel.addEventListener('change', function () { applySort(); run(); });
  run();
})();
