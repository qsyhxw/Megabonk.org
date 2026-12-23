/* Pokémon Survivors interactive table filter, sort & deep-link helper (local only, zero network/storage). */
(function () {
  "use strict";

  function norm(s) {
    return (s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function initWidget(root) {
    var table = root.querySelector("table[data-filter-table]");
    if (!table || !table.tBodies || !table.tBodies[0]) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-row]"));
    var searchInput = root.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
    var sortSelect = root.querySelector("select[data-filter-sort]");
    var countEl = root.querySelector("[data-filter-count]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var emptyRow = tbody.querySelector("tr[data-empty-row]");
    var paramName = root.getAttribute("data-deeplink-param") || "";
    var activeSlug = "";

    // Build cell-spaced searchable text once per row so adjacent columns never stick together
    rows.forEach(function (tr) {
      var cells = Array.prototype.slice.call(tr.querySelectorAll("th, td"));
      var joined = cells.map(function (c) { return c.textContent || ""; }).join(" ");
      var extra = tr.getAttribute("data-search-extra") || "";
      tr._searchText = norm(joined + " " + extra);
    });

    function sortRows() {
      if (!sortSelect) return;
      var spec = sortSelect.value || "";
      var parts = spec.split(":");
      var key = parts[0];
      var dir = parts[1] === "asc" ? 1 : -1;
      if (!key) return;
      rows.sort(function (a, b) {
        var av = a.getAttribute("data-sort-" + key) || "";
        var bv = b.getAttribute("data-sort-" + key) || "";
        var an = parseFloat(av);
        var bn = parseFloat(bv);
        if (!isNaN(an) && !isNaN(bn) && an !== bn) {
          return (an - bn) * dir;
        }
        return av.localeCompare(bv) * dir;
      });
      var frag = document.createDocumentFragment();
      rows.forEach(function (tr) { frag.appendChild(tr); });
      if (emptyRow) frag.appendChild(emptyRow);
      tbody.appendChild(frag);
    }

    function applyFilter() {
      var q = searchInput ? norm(searchInput.value) : "";
      var visible = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (activeSlug) {
          var rowSlug = (tr.getAttribute("data-slug") || "").toLowerCase();
          if (rowSlug !== activeSlug) ok = false;
        }
        if (ok && q) {
          if (tr._searchText.indexOf(q) === -1) ok = false;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var sel = selects[i];
            var val = sel.value;
            if (!val || val === "all") continue;
            var fk = sel.getAttribute("data-filter-key");
            var rv = (tr.getAttribute("data-" + fk) || "").toLowerCase();
            var tokens = rv.split("|");
            if (tokens.indexOf(val.toLowerCase()) === -1) {
              ok = false;
              break;
            }
          }
        }
        tr.hidden = !ok;
        if (ok) visible++;
      });
      if (emptyRow) {
        emptyRow.hidden = visible > 0;
      }
      if (countEl) {
        var unit = root.getAttribute("data-count-unit") || "entries";
        countEl.textContent = "Showing " + visible + " of " + rows.length + " " + unit;
      }
    }

    function resetFilters(clearSlug) {
      if (searchInput) searchInput.value = "";
      selects.forEach(function (sel) { sel.value = "all"; });
      if (clearSlug) activeSlug = "";
      applyFilter();
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        activeSlug = "";
        applyFilter();
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener("change", function () {
        // Keep activeSlug if it still matches; if zero matches, fall back gracefully without hiding everything silently
        applyFilter();
      });
    });
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        sortRows();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        resetFilters(true);
      });
    }

    // Apply URL query parameters (?pokemon=, ?tier=, ?type=, ?item=, ?group=)
    try {
      var params = new URLSearchParams(window.location.search);
      if (paramName && params.get(paramName)) {
        var wanted = norm(params.get(paramName));
        var exact = rows.some(function (tr) {
          return (tr.getAttribute("data-slug") || "").toLowerCase() === wanted;
        });
        if (exact) {
          activeSlug = wanted;
        } else if (searchInput) {
          searchInput.value = params.get(paramName);
        }
      }
      selects.forEach(function (sel) {
        var fk = sel.getAttribute("data-filter-key");
        var pv = params.get(fk);
        if (pv) {
          for (var j = 0; j < sel.options.length; j++) {
            if (sel.options[j].value.toLowerCase() === pv.toLowerCase()) {
              sel.value = sel.options[j].value;
              break;
            }
          }
        }
      });
    } catch (e) {
      // Ignore malformed URLs
    }

    // Auto-unlock hidden rows when clicking out-of-table anchor links (SOP 03 §8)
    function unlockAnchorTarget(hash) {
      if (!hash || hash.length < 2) return;
      var id = decodeURIComponent(hash.slice(1));
      var target = document.getElementById(id);
      if (!target || !table.contains(target)) return;
      if (target.hidden) {
        resetFilters(true);
      }
      rows.forEach(function (tr) { tr.classList.remove("is-highlighted"); });
      target.classList.add("is-highlighted");
      try { target.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (e) {}
    }

    document.addEventListener("click", function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest("a[href^='#']") : null;
      if (!link) return;
      var href = link.getAttribute("href");
      if (href && href.length > 1) {
        unlockAnchorTarget(href);
      }
    });
    window.addEventListener("hashchange", function () {
      unlockAnchorTarget(window.location.hash);
    });

    sortRows();
    applyFilter();
    if (window.location.hash) {
      unlockAnchorTarget(window.location.hash);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var widgets = document.querySelectorAll("[data-filter-widget]");
    for (var i = 0; i < widgets.length; i++) {
      initWidget(widgets[i]);
    }
  });
})();
