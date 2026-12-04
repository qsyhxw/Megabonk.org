(function(){
  document.querySelectorAll('[data-db-filter]').forEach(function(bar){
    var tableId = bar.getAttribute('data-db-filter');
    var tbody = document.getElementById(tableId);
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr'));
    var qInput = bar.querySelector('input[type="search"]');
    var selects = Array.prototype.slice.call(bar.querySelectorAll('select[data-col]'));
    var countEl = bar.querySelector('[data-db-count]');
    function apply(){
      var q = (qInput ? qInput.value : '').trim().toLowerCase();
      var shown = 0;
      rows.forEach(function(tr){
        var ok = true;
        if (q) {
          var hay = (tr.getAttribute('data-search') || tr.textContent || '').toLowerCase();
          if (hay.indexOf(q) === -1) ok = false;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var val = selects[i].value;
            if (!val) continue;
            var col = selects[i].getAttribute('data-col');
            var cell = (tr.getAttribute('data-' + col) || '').toLowerCase();
            if (cell.indexOf(val.toLowerCase()) === -1) { ok = false; break; }
          }
        }
        tr.hidden = !ok;
        if (ok) shown++;
      });
      if (countEl) countEl.textContent = shown + ' / ' + rows.length + ' shown';
    }
    if (qInput) qInput.addEventListener('input', apply);
    selects.forEach(function(sel){ sel.addEventListener('change', apply); });
    apply();
  });
})();
