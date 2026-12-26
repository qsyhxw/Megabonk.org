/* Zero-dependency read-only table filter & sort for /monster-games-like-pokemon/.
   No network requests, no localStorage/cookies, safe option matching against URL params. */
(function () {
  "use strict";

  function norm(s) {
    return (s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function rowText(tr) {
    var parts = [];
    var cells = tr.querySelectorAll("td");
    for (var i = 0; i < cells.length; i++) {
      parts.push((cells[i].textContent || "").trim());
    }
    if (tr.dataset.tags) parts.push(tr.dataset.tags);
    if (tr.dataset.slug) parts.push(tr.dataset.slug);
    return norm(parts.join(" "));
  }

  function hasSelectOption(selectEl, val) {
    if (!selectEl || !val) return false;
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === val) return true;
    }
    return false;
  }

  function initWidget(root) {
    var table = root.querySelector("table.atlas-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchInput = root.querySelector("[data-role='search']");
    var sortSelect = root.querySelector("[data-role='sort']");
    var resetBtn = root.querySelector("[data-role='reset']");
    var chips = Array.prototype.slice.call(root.querySelectorAll(".filter-chip[data-filter]"));
    var statusEl = root.querySelector("[data-role='status']");
    var emptyRow = tbody.querySelector("tr.empty-row");
    var noun = root.dataset.noun || "verified entries";
    var totalCount = rows.length;
    var defaultSort = sortSelect ? (sortSelect.dataset.defaultSort || sortSelect.value || "rating-desc") : "rating-desc";

    var state = {
      filter: "all",
      query: "",
      sort: defaultSort,
      exactSlug: ""
    };

    function hasChip(val) {
      for (var i = 0; i < chips.length; i++) {
        if (chips[i].dataset.filter === val) return true;
      }
      return false;
    }

    function matchesFilter(tr, filterKey) {
      if (!filterKey || filterKey === "all") return true;
      var tags = (tr.dataset.tags || "").split(/\s+/).filter(Boolean);
      return tags.indexOf(filterKey) !== -1;
    }

    function compareRows(a, b, mode) {
      var ra = parseFloat(a.dataset.rating || "0") || 0;
      var rb = parseFloat(b.dataset.rating || "0") || 0;
      var va = parseInt(a.dataset.reviews || "0", 10) || 0;
      var vb = parseInt(b.dataset.reviews || "0", 10) || 0;
      var ca = parseFloat(a.dataset.price || "0") || 0;
      var cb = parseFloat(b.dataset.price || "0") || 0;
      var ya = parseInt(a.dataset.year || "0", 10) || 0;
      var yb = parseInt(b.dataset.year || "0", 10) || 0;
      var na = (a.dataset.name || "").toLowerCase();
      var nb = (b.dataset.name || "").toLowerCase();

      if (mode === "price-asc") return ca - cb || rb - ra || na.localeCompare(nb);
      if (mode === "reviews-desc") return vb - va || rb - ra || na.localeCompare(nb);
      if (mode === "year-desc") return yb - ya || rb - ra || vb - va || na.localeCompare(nb);
      if (mode === "name-asc") return na.localeCompare(nb);
      return rb - ra || vb - va || na.localeCompare(nb);
    }

    function syncChips() {
      for (var i = 0; i < chips.length; i++) {
        var active = chips[i].dataset.filter === state.filter;
        chips[i].setAttribute("aria-pressed", active ? "true" : "false");
      }
    }

    function apply() {
      rows.sort(function (a, b) {
        return compareRows(a, b, state.sort);
      });
      var shown = 0;
      var q = norm(state.query);
      for (var i = 0; i < rows.length; i++) {
        var tr = rows[i];
        tbody.appendChild(tr);
        var ok = matchesFilter(tr, state.filter);
        if (ok && state.exactSlug) {
          ok = tr.dataset.slug === state.exactSlug;
        } else if (ok && q) {
          ok = rowText(tr).indexOf(q) !== -1;
        }
        tr.hidden = !ok;
        if (ok) shown += 1;
      }
      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        var extra = state.exactSlug ? " (linked game view)" : "";
        statusEl.textContent = "Showing " + shown + " of " + totalCount + " " + noun + extra + ".";
      }
      syncChips();
    }

    function resetAll() {
      state.filter = "all";
      state.query = "";
      state.exactSlug = "";
      state.sort = defaultSort;
      if (searchInput) searchInput.value = "";
      if (sortSelect && hasSelectOption(sortSelect, defaultSort)) {
        sortSelect.value = defaultSort;
      }
      apply();
    }

    function revealAnchorTarget(hash) {
      if (!hash || hash.length < 2) return;
      var id;
      try {
        id = decodeURIComponent(hash.slice(1));
      } catch (e) {
        return;
      }
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        resetAll();
      }
      for (var i = 0; i < rows.length; i++) {
        rows[i].classList.remove("row-highlight");
      }
      target.classList.add("row-highlight");
      if (typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: "auto", block: "center" });
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.exactSlug = "";
        state.query = searchInput.value || "";
        apply();
      });
    }

    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        state.sort = hasSelectOption(sortSelect, sortSelect.value) ? sortSelect.value : defaultSort;
        apply();
      });
    }

    for (var i = 0; i < chips.length; i++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var nextFilter = btn.dataset.filter || "all";
          state.filter = hasChip(nextFilter) ? nextFilter : "all";
          if (state.exactSlug) {
            var matched = false;
            for (var j = 0; j < rows.length; j++) {
              if (rows[j].dataset.slug === state.exactSlug && matchesFilter(rows[j], state.filter)) {
                matched = true;
                break;
              }
            }
            if (!matched) state.exactSlug = "";
          }
          apply();
        });
      })(chips[i]);
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }

    // Apply safe URL query parameters (?filter=, ?sort=, ?game=)
    try {
      var params = new URLSearchParams(window.location.search);
      var pf = params.get("filter");
      if (pf && hasChip(pf)) {
        state.filter = pf;
      }
      var ps = params.get("sort");
      if (ps && sortSelect && hasSelectOption(sortSelect, ps)) {
        sortSelect.value = ps;
        state.sort = ps;
      }
      var pg = params.get("game");
      if (pg) {
        var foundSlug = false;
        for (var k = 0; k < rows.length; k++) {
          if (rows[k].dataset.slug === pg) {
            foundSlug = true;
            break;
          }
        }
        if (foundSlug) {
          state.exactSlug = pg;
        }
      }
    } catch (e) {
      // Ignore malformed query string
    }

    apply();

    if (window.location.hash) {
      revealAnchorTarget(window.location.hash);
    }
    window.addEventListener("hashchange", function () {
      revealAnchorTarget(window.location.hash);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var widgets = document.querySelectorAll("[data-atlas-catalog]");
    for (var i = 0; i < widgets.length; i++) {
      initWidget(widgets[i]);
    }
  });
})();
