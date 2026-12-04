/* Local-only move table filter for /poke-survivor/moves/ (no network, no storage). */
(function () {
  var q = document.getElementById('ps-move-q');
  var t = document.getElementById('ps-move-type');
  var c = document.getElementById('ps-move-cat');
  var e = document.getElementById('ps-move-evo');
  var out = document.getElementById('ps-move-count');
  var rows = document.querySelectorAll('#ps-moves-table tbody tr');
  if (!q || !rows.length) return;

  function run() {
    var qv = q.value.trim().toLowerCase();
    var tv = t.value;
    var cv = c.value;
    var ev = e.checked;
    var shown = 0;
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var ok = (!tv || r.dataset.type === tv)
        && (!cv || r.dataset.cat === cv)
        && (!ev || r.dataset.evo === '1')
        && (!qv || r.dataset.search.indexOf(qv) !== -1);
      r.hidden = !ok;
      if (ok) shown++;
    }
    if (out) out.textContent = 'Showing ' + shown + ' of ' + rows.length + ' moves';
  }

  q.addEventListener('input', run);
  t.addEventListener('change', run);
  c.addEventListener('change', run);
  e.addEventListener('change', run);
  run();
})();
