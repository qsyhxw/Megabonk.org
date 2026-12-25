/* Local read-only table search & filter for Hordes of Azeroth guides (zero network, zero storage). */
(function () {
  "use strict";

  function norm(str) {
    return (str || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function setSelectSafely(select, rawVal) {
    if (!select || rawVal == null) return false;
    var target = String(rawVal);
    for (var i = 0; i < select.options.length; i++) {
      if (select.options[i].value === target) {
        select.selectedIndex = i;
        return true;
      }
    }
    select.selectedIndex = 0;
    return false;
  }

  function rowSearchText(tr) {
    var cells = tr.querySelectorAll("td, th");
    var parts = [];
    for (var i = 0; i < cells.length; i++) {
      parts.push(cells[i].textContent || "");
    }
    return norm(parts.join(" "));
  }

  function initWidget(root) {
    var table = root.querySelector("table");
    if (!table || !table.tBodies || !table.tBodies[0]) return null;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-row]"));
    if (!rows.length) return null;

    var searchInput = root.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
    var sortSelect = root.querySelector("select[data-filter-sort]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var countEl = root.querySelector("[data-filter-count]");
    var emptyRow = tbody.querySelector("tr.empty-row");
    var unit = root.getAttribute("data-unit") || "entries";

    var cached = rows.map(function (tr, idx) {
      var attrs = {};
      for (var i = 0; i < selects.length; i++) {
        var k = selects[i].getAttribute("data-filter-key");
        attrs[k] = norm(tr.getAttribute("data-" + k) || "");
      }
      return {
        el: tr,
        order: idx,
        id: tr.id || "",
        slug: norm(tr.getAttribute("data-slug") || ""),
        sortName: norm(tr.getAttribute("data-sort-name") || (tr.cells[0] ? tr.cells[0].textContent : "")),
        sortRank: parseFloat(tr.getAttribute("data-sort-rank") || "0") || 0,
        text: rowSearchText(tr),
        attrs: attrs
      };
    });

    // Apply URL query parameters safely (no selector interpolation)
    try {
      var params = new URLSearchParams(window.location.search);
      for (var s = 0; s < selects.length; s++) {
        var paramName = selects[s].getAttribute("data-query-param");
        if (paramName && params.has(paramName)) {
          setSelectSafely(selects[s], params.get(paramName));
        }
      }
      if (sortSelect && params.has("sort")) {
        setSelectSafely(sortSelect, params.get("sort"));
      }
      var qParam = root.getAttribute("data-query-search");
      if (qParam && searchInput && params.has(qParam)) {
        searchInput.value = params.get(qParam) || "";
      }
    } catch (e) {
      // Ignore malformed query string
    }

    function applySort() {
      if (!sortSelect) return;
      var mode = sortSelect.value || "default";
      var ordered = cached.slice();
      if (mode === "name-asc") {
        ordered.sort(function (a, b) { return a.sortName.localeCompare(b.sortName); });
      } else if (mode === "name-desc") {
        ordered.sort(function (a, b) { return b.sortName.localeCompare(a.sortName); });
      } else if (mode === "rank-desc") {
        ordered.sort(function (a, b) { return (b.sortRank - a.sortRank) || (a.order - b.order); });
      } else {
        ordered.sort(function (a, b) { return a.order - b.order; });
      }
      for (var i = 0; i < ordered.length; i++) {
        tbody.appendChild(ordered[i].el);
      }
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      applySort();
      var q = searchInput ? norm(searchInput.value) : "";
      var activeFilters = [];
      for (var i = 0; i < selects.length; i++) {
        var key = selects[i].getAttribute("data-filter-key");
        var val = norm(selects[i].value);
        if (val && val !== "all") {
          activeFilters.push([key, val]);
        }
      }

      var shown = 0;
      for (var r = 0; r < cached.length; r++) {
        var item = cached[r];
        var ok = true;
        if (q && item.text.indexOf(q) === -1 && item.slug !== q) {
          ok = false;
        }
        if (ok) {
          for (var f = 0; f < activeFilters.length; f++) {
            var fk = activeFilters[f][0];
            var fv = activeFilters[f][1];
            if (item.attrs[fk] !== fv) {
              ok = false;
              break;
            }
          }
        }
        item.el.hidden = !ok;
        if (ok) shown++;
      }

      if (emptyRow) {
        emptyRow.hidden = shown > 0;
      }
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + cached.length + " " + unit;
      }
    }

    function resetAll() {
      if (searchInput) searchInput.value = "";
      for (var i = 0; i < selects.length; i++) {
        selects[i].selectedIndex = 0;
      }
      if (sortSelect) sortSelect.selectedIndex = 0;
      applyFilter();
    }

    if (searchInput) {
      searchInput.addEventListener("input", applyFilter);
    }
    for (var i = 0; i < selects.length; i++) {
      selects[i].addEventListener("change", applyFilter);
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", applyFilter);
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }

    // Dynamic cascade: if a class select and tree select coexist, narrow tree options to the selected class
    var classSel = root.querySelector('select[data-filter-key="class"]');
    var treeSel = root.querySelector('select[data-filter-key="tree"]');
    if (classSel && treeSel) {
      var allTreeOptions = Array.prototype.slice.call(treeSel.options).map(function (opt) {
        return { value: opt.value, label: opt.textContent, owner: norm(opt.getAttribute("data-owner") || "") };
      });
      classSel.addEventListener("change", function () {
        var chosenClass = norm(classSel.value);
        var prev = treeSel.value;
        while (treeSel.options.length > 0) treeSel.remove(0);
        for (var j = 0; j < allTreeOptions.length; j++) {
          var o = allTreeOptions[j];
          if (!o.owner || !chosenClass || chosenClass === "all" || o.owner === chosenClass) {
            var optEl = document.createElement("option");
            optEl.value = o.value;
            optEl.textContent = o.label;
            if (o.owner) optEl.setAttribute("data-owner", o.owner);
            treeSel.appendChild(optEl);
          }
        }
        setSelectSafely(treeSel, prev);
        applyFilter();
      });
    }

    applyFilter();
    return { root: root, resetAll: resetAll, applyFilter: applyFilter };
  }

  function unlockTargetHash(widgets, hash) {
    if (!hash || hash.length < 2) return;
    var id = decodeURIComponent(hash.slice(1));
    var target = document.getElementById(id);
    if (!target) return;
    for (var i = 0; i < widgets.length; i++) {
      if (widgets[i].root.contains(target) && target.hidden) {
        widgets[i].resetAll();
      }
    }
    if (target.tagName === "DETAILS") {
      target.open = true;
    }
  }

  function boot() {
    var nodes = document.querySelectorAll("[data-filter-widget]");
    var widgets = [];
    for (var i = 0; i < nodes.length; i++) {
      var w = initWidget(nodes[i]);
      if (w) widgets.push(w);
    }

    // Class quick-jump links can pre-select class filter on spell/mastery tables
    var jumpers = document.querySelectorAll("[data-pick-class]");
    for (var j = 0; j < jumpers.length; j++) {
      jumpers[j].addEventListener("click", function (ev) {
        var cls = ev.currentTarget.getAttribute("data-pick-class");
        var targetId = ev.currentTarget.getAttribute("data-pick-target");
        var box = targetId ? document.getElementById(targetId) : null;
        if (!box) return;
        var sel = box.querySelector('select[data-filter-key="class"]');
        if (sel && setSelectSafely(sel, cls)) {
          sel.dispatchEvent(new Event("change"));
        }
      });
    }

    if (window.location.hash) {
      unlockTargetHash(widgets, window.location.hash);
    }
    window.addEventListener("hashchange", function () {
      unlockTargetHash(widgets, window.location.hash);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
