/* Local-only Pokédex table filter & sort for /poke-survivor/pokedex/ (no network, no storage). */
(function () {
  var q = document.getElementById('ps-dex-q');
  var g = document.getElementById('ps-dex-gen');
  var t = document.getElementById('ps-dex-type');
  var role = document.getElementById('ps-dex-role');
  var sortSel = document.getElementById('ps-dex-sort');
  var out = document.getElementById('ps-dex-count');
  var tbody = document.querySelector('#ps-pokedex-table tbody');
  if (!q || !tbody) return;
  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr'));
  if (!rows.length) return;

  function applyParams() {
    var params = new URLSearchParams(window.location.search);
    var pq = params.get('pokemon') || params.get('q') || '';
    var pg = params.get('gen') || '';
    var pt = params.get('type') || '';
    var pr = params.get('role') || (params.get('legendary') === '1' ? 'legendary' : '');
    if (pq) q.value = pq;
    if (pg && g) {
      for (var i = 0; i < g.options.length; i++) {
        if (g.options[i].value.toLowerCase() === pg.toLowerCase()) {
          g.value = g.options[i].value;
          break;
        }
      }
    }
    if (pt && t) {
      for (var j = 0; j < t.options.length; j++) {
        if (t.options[j].value.toLowerCase() === pt.toLowerCase()) {
          t.value = t.options[j].value;
          break;
        }
      }
    }
    if (pr && role) {
      for (var k = 0; k < role.options.length; k++) {
        if (role.options[k].value === pr.toLowerCase()) {
          role.value = role.options[k].value;
          break;
        }
      }
    }
  }

  function applySort() {
    if (!sortSel) return;
    var mode = sortSel.value;
    rows.sort(function (a, b) {
      if (mode === 'name') return a.dataset.name.localeCompare(b.dataset.name);
      return Number(a.dataset.idx) - Number(b.dataset.idx);
    });
    var frag = document.createDocumentFragment();
    for (var i = 0; i < rows.length; i++) frag.appendChild(rows[i]);
    tbody.appendChild(frag);
  }

  function run() {
    var qv = q.value.trim().toLowerCase();
    var gv = g ? g.value : '';
    var tv = t ? t.value : '';
    var rv = role ? role.value : '';
    var shown = 0;
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var types = r.dataset.types ? r.dataset.types.split('|') : [];
      var okType = !tv || types.indexOf(tv) !== -1;
      var okRole = !rv
        || (rv === 'starter' && r.dataset.starter === '1')
        || (rv === 'legendary' && r.dataset.legendary === '1')
        || (rv === 'regional' && r.dataset.regional === '1');
      var ok = (!gv || r.dataset.region === gv)
        && okType
        && okRole
        && (!qv || r.dataset.search.indexOf(qv) !== -1);
      r.hidden = !ok;
      if (ok) shown++;
    }
    if (out) out.textContent = 'Showing ' + shown + ' of ' + rows.length + ' Pokémon forms';
  }

  applyParams();
  q.addEventListener('input', run);
  if (g) g.addEventListener('change', run);
  if (t) t.addEventListener('change', run);
  if (role) role.addEventListener('change', run);
  if (sortSel) sortSel.addEventListener('change', function () { applySort(); run(); });
  run();
})();
