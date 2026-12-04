(function () {
  document.querySelectorAll('[data-filter-root]').forEach(function (root) {
    var q = root.querySelector('[data-filter-q]');
    var selects = Array.prototype.slice.call(root.querySelectorAll('[data-filter-key]'));
    var items = Array.prototype.slice.call(root.querySelectorAll('[data-filter-item]'));
    var countEl = root.querySelector('[data-filter-count]');
    var total = items.length;
    function apply() {
      var term = q ? q.value.trim().toLowerCase() : '';
      var active = selects.map(function (s) { return [s.getAttribute('data-filter-key'), s.value.toLowerCase()]; });
      var shown = 0;
      items.forEach(function (el) {
        var text = (el.getAttribute('data-search') || el.textContent || '').toLowerCase();
        var ok = !term || text.indexOf(term) !== -1;
        if (ok) {
          for (var i = 0; i < active.length; i++) {
            var k = active[i][0], v = active[i][1];
            if (v) {
              var ev = (el.getAttribute('data-' + k) || '').toLowerCase();
              if (ev.split('|').indexOf(v) === -1) { ok = false; break; }
            }
          }
        }
        el.hidden = !ok;
        if (ok) shown++;
      });
      if (countEl) countEl.textContent = shown + ' / ' + total;
    }
    if (q) q.addEventListener('input', apply);
    selects.forEach(function (s) { s.addEventListener('change', apply); });
    apply();
  });
})();
