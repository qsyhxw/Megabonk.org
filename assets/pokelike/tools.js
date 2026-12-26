(function () {
  "use strict";

  function safeSelectOption(selectEl, value) {
    if (!selectEl || !value) return false;
    var target = String(value).toLowerCase();
    for (var i = 0; i < selectEl.options.length; i++) {
      if (String(selectEl.options[i].value).toLowerCase() === target) {
        selectEl.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function initRoot(root) {
    var qInput = root.querySelector("[data-filter-q]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
    var sortSel = root.querySelector("select[data-filter-sort]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var countEl = root.querySelector("[data-filter-count]");
    var tbody = root.querySelector("tbody");
    var rows = Array.prototype.slice.call(root.querySelectorAll("tbody tr[data-filter-item]"));
    if (!tbody || !rows.length) return;

    var emptyRow = document.createElement("tr");
    emptyRow.className = "empty-row";
    emptyRow.hidden = true;
    var emptyCell = document.createElement("td");
    var colCount = (root.querySelectorAll("thead th").length || 5);
    emptyCell.colSpan = colCount;
    emptyCell.textContent = "No matching entries found. Clear or adjust your filters.";
    emptyRow.appendChild(emptyCell);
    tbody.appendChild(emptyRow);

    var activeSlug = "";

    function applySort() {
      if (!sortSel) return;
      var mode = sortSel.value || "";
      var sorted = rows.slice().sort(function (a, b) {
        if (mode === "name") {
          return String(a.getAttribute("data-name") || "").localeCompare(String(b.getAttribute("data-name") || ""));
        }
        var va = parseFloat(a.getAttribute("data-" + mode) || "0");
        var vb = parseFloat(b.getAttribute("data-" + mode) || "0");
        if (vb !== va) return vb - va;
        return String(a.getAttribute("data-name") || "").localeCompare(String(b.getAttribute("data-name") || ""));
      });
      for (var i = 0; i < sorted.length; i++) {
        tbody.insertBefore(sorted[i], emptyRow);
      }
    }

    function applyFilters() {
      var q = qInput ? qInput.value.trim().toLowerCase() : "";
      var shown = 0;
      for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        var ok = true;

        if (activeSlug) {
          if (String(row.getAttribute("data-slug") || "").toLowerCase() !== activeSlug) {
            ok = false;
          }
        }

        if (ok && q) {
          var hay = String(row.getAttribute("data-search") || "").toLowerCase();
          if (!hay) {
            var cells = row.querySelectorAll("td");
            var parts = [];
            for (var c = 0; c < cells.length; c++) parts.push(cells[c].textContent || "");
            hay = parts.join(" ").toLowerCase();
          }
          if (hay.indexOf(q) === -1) ok = false;
        }

        if (ok) {
          for (var s = 0; s < selects.length; s++) {
            var sel = selects[s];
            var val = sel.value;
            if (!val) continue;
            var key = sel.getAttribute("data-filter-key");
            var attr = String(row.getAttribute("data-" + key) || "");
            var tokens = attr.split("|").map(function (t) { return t.trim().toLowerCase(); });
            if (tokens.indexOf(val.toLowerCase()) === -1) {
              ok = false;
              break;
            }
          }
        }

        row.hidden = !ok;
        if (ok) shown++;
      }

      emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = shown + " / " + rows.length;
      }
    }

    // Apply URL query parameters safely (never interpolate into CSS selectors)
    try {
      var params = new URLSearchParams(window.location.search);
      var slugParam = params.get("entity") || params.get("trait") || params.get("mega") || params.get("item") || "";
      if (slugParam) {
        var sLow = slugParam.trim().toLowerCase();
        var matchedSlug = rows.some(function (r) {
          return String(r.getAttribute("data-slug") || "").toLowerCase() === sLow;
        });
        if (matchedSlug) activeSlug = sLow;
      }
      var qParam = params.get("q");
      if (qParam && qInput) qInput.value = qParam;
      for (var s = 0; s < selects.length; s++) {
        var key = selects[s].getAttribute("data-filter-key");
        var pv = params.get(key);
        if (pv) safeSelectOption(selects[s], pv);
      }
      var sortParam = params.get("sort");
      if (sortParam && sortSel) safeSelectOption(sortSel, sortParam);
    } catch (e) {
      // Ignore malformed query string
    }

    if (qInput) {
      qInput.addEventListener("input", function () {
        activeSlug = "";
        applyFilters();
      });
    }
    for (var s = 0; s < selects.length; s++) {
      selects[s].addEventListener("change", function () {
        applyFilters();
      });
    }
    if (sortSel) {
      sortSel.addEventListener("change", function () {
        applySort();
        applyFilters();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeSlug = "";
        if (qInput) qInput.value = "";
        for (var j = 0; j < selects.length; j++) selects[j].selectedIndex = 0;
        if (sortSel) sortSel.selectedIndex = 0;
        applySort();
        applyFilters();
      });
    }

    // Unlock hidden filtered row when an in-page hash anchor targets it
    function unlockHashTarget() {
      var h = (window.location.hash || "").replace(/^#/, "");
      if (!h) return;
      var target = document.getElementById(h);
      if (target && target.hasAttribute("data-filter-item") && target.hidden) {
        activeSlug = "";
        if (qInput) qInput.value = "";
        for (var j = 0; j < selects.length; j++) selects[j].selectedIndex = 0;
        applyFilters();
        target.scrollIntoView();
      }
    }
    window.addEventListener("hashchange", unlockHashTarget);

    applySort();
    applyFilters();
    unlockHashTarget();
  }

  document.addEventListener("DOMContentLoaded", function () {
    var roots = document.querySelectorAll("[data-filter-root]");
    for (var i = 0; i < roots.length; i++) initRoot(roots[i]);
  });
})();
