/* Dead Island 2 local table filters, Slayer build switcher, and anchor auto-unlock. No network or storage. */
(function () {
  "use strict";

  function norm(s) {
    return (s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function rowText(tr) {
    var parts = [];
    var cells = tr.querySelectorAll("td, th");
    for (var i = 0; i < cells.length; i++) {
      parts.push(cells[i].textContent || "");
    }
    if (tr.dataset.search) parts.push(tr.dataset.search);
    return norm(parts.join(" "));
  }

  function initFilterTool(tool) {
    var tableId = tool.getAttribute("data-table");
    var table = document.getElementById(tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;

    var searchInput = tool.querySelector("[data-filter='search']");
    var selects = Array.prototype.slice.call(tool.querySelectorAll("select[data-filter]"));
    var sortSelect = tool.querySelector("select[data-sort]");
    var resetBtn = tool.querySelector("[data-reset]");
    var countEl = tool.querySelector("[data-count]");
    var emptyRow = tbody.querySelector("tr.empty-row");
    var dataRows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-item]"));
    var total = dataRows.length;

    dataRows.forEach(function (tr) {
      tr._searchCache = rowText(tr);
    });

    function numAttr(tr, key) {
      var v = parseFloat(tr.getAttribute("data-" + key) || "0");
      return isNaN(v) ? 0 : v;
    }

    function compareRows(a, b, mode) {
      if (mode === "name") {
        return (a.dataset.name || "").localeCompare(b.dataset.name || "");
      }
      if (mode === "health" || mode === "toughness" || mode === "resilience" || mode === "agility" || mode === "stamina" || mode === "crit") {
        var da = numAttr(a, mode);
        var db = numAttr(b, mode);
        if (db !== da) return db - da;
      }
      if (mode === "order") {
        var oa = parseInt(a.dataset.order || "999", 10);
        var ob = parseInt(b.dataset.order || "999", 10);
        if (oa !== ob) return oa - ob;
      }
      var ra = parseInt(a.dataset.rank || "999", 10);
      var rb = parseInt(b.dataset.rank || "999", 10);
      if (ra !== rb) return ra - rb;
      return (a.dataset.name || "").localeCompare(b.dataset.name || "");
    }

    function applySort() {
      var mode = sortSelect ? sortSelect.value : "rank";
      dataRows.sort(function (a, b) {
        return compareRows(a, b, mode);
      });
      var frag = document.createDocumentFragment();
      dataRows.forEach(function (tr) {
        frag.appendChild(tr);
      });
      if (emptyRow) frag.appendChild(emptyRow);
      tbody.appendChild(frag);
    }

    function applyFilters() {
      var q = searchInput ? norm(searchInput.value) : "";
      var activeFilters = selects
        .map(function (sel) {
          return { key: sel.getAttribute("data-filter"), val: norm(sel.value) };
        })
        .filter(function (f) {
          return f.val !== "";
        });

      var shown = 0;
      dataRows.forEach(function (tr) {
        var ok = true;
        if (q && tr._searchCache.indexOf(q) === -1) ok = false;
        if (ok) {
          for (var i = 0; i < activeFilters.length; i++) {
            var f = activeFilters[i];
            var rawVal = norm(tr.getAttribute("data-" + f.key) || "");
            if (f.key === "role") {
              if (("|" + rawVal + "|").indexOf("|" + f.val + "|") === -1) {
                ok = false;
                break;
              }
            } else if (rawVal !== f.val) {
              ok = false;
              break;
            }
          }
        }
        tr.hidden = !ok;
        if (ok) shown++;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        var noun = countEl.getAttribute("data-noun") || "entries";
        countEl.textContent = "Showing " + shown + " of " + total + " " + noun;
      }
    }

    function resetAll() {
      if (searchInput) searchInput.value = "";
      selects.forEach(function (sel) {
        sel.value = "";
      });
      if (sortSelect) sortSelect.value = sortSelect.getAttribute("data-default") || "rank";
      applySort();
      applyFilters();
    }

    function unlockTargetById(id) {
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !table.contains(target)) return;
      if (target.hidden) resetAll();
      target.classList.remove("is-flash");
      void target.offsetWidth;
      target.classList.add("is-flash");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    var params = new URLSearchParams(window.location.search);
    if (searchInput && params.get("q")) searchInput.value = params.get("q");
    selects.forEach(function (sel) {
      var key = sel.getAttribute("data-filter");
      var pv = params.get(key);
      if (pv) {
        for (var i = 0; i < sel.options.length; i++) {
          if (norm(sel.options[i].value) === norm(pv)) {
            sel.value = sel.options[i].value;
            break;
          }
        }
      }
    });

    if (searchInput) searchInput.addEventListener("input", applyFilters);
    selects.forEach(function (sel) {
      sel.addEventListener("change", applyFilters);
    });
    if (sortSelect) sortSelect.addEventListener("change", applySort);
    if (resetBtn) resetBtn.addEventListener("click", resetAll);

    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest("a[href^='#']") : null;
      if (!a) return;
      var id = (a.getAttribute("href") || "").slice(1);
      if (id && document.getElementById(id) && table.contains(document.getElementById(id))) {
        unlockTargetById(id);
      }
    });

    window.addEventListener("hashchange", function () {
      var id = (window.location.hash || "").slice(1);
      if (id) unlockTargetById(id);
    });

    applySort();
    applyFilters();
    if (window.location.hash) {
      unlockTargetById(window.location.hash.slice(1));
    }
  }

  function initBuildSwitcher() {
    var switcher = document.querySelector("[data-build-switcher]");
    if (!switcher) return;
    var tabs = Array.prototype.slice.call(switcher.querySelectorAll("[data-slayer-tab]"));
    var panels = Array.prototype.slice.call(switcher.querySelectorAll("[data-slayer-panel]"));

    function activate(id) {
      var matched = false;
      tabs.forEach(function (btn) {
        var on = btn.getAttribute("data-slayer-tab") === id;
        btn.setAttribute("aria-pressed", on ? "true" : "false");
        if (on) matched = true;
      });
      if (!matched && tabs.length) {
        id = tabs[0].getAttribute("data-slayer-tab");
        tabs[0].setAttribute("aria-pressed", "true");
      }
      panels.forEach(function (panel) {
        panel.hidden = panel.getAttribute("data-slayer-panel") !== id;
      });
    }

    tabs.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activate(btn.getAttribute("data-slayer-tab"));
      });
    });

    var params = new URLSearchParams(window.location.search);
    var initId = norm(params.get("slayer")) || norm((window.location.hash || "").replace(/^#build-/, ""));
    if (initId) activate(initId);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var tools = document.querySelectorAll("[data-filter-tool]");
    for (var i = 0; i < tools.length; i++) {
      initFilterTool(tools[i]);
    }
    initBuildSwitcher();
  });
})();
