(function () {
  "use strict";

  function clearHighlight(container) {
    container.querySelectorAll(".is-highlight").forEach(function (el) {
      el.classList.remove("is-highlight");
    });
  }

  function highlightAndScroll(el, container) {
    if (!el) return;
    clearHighlight(container || document);
    el.classList.add("is-highlight");
    el.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function initSimilarTool(panel) {
    var tabs = Array.from(panel.querySelectorAll(".pp-mode-tab[data-sim-mode]"));
    var searchInput = panel.querySelector("[data-sim-search]");
    var platformSelect = panel.querySelector("[data-sim-platform]");
    var sortSelect = panel.querySelector("[data-sim-sort]");
    var resetBtn = panel.querySelector("[data-sim-reset]");
    var statusEl = panel.querySelector("[data-sim-status]");
    var tbody = panel.querySelector("tbody[data-sim-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeMode = (tabs[0] && tabs[0].getAttribute("data-sim-mode")) || "all";
    var pinnedSlug = "";

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var m = params.get("mode");
      if (m && tabs.some(function (t) { return t.getAttribute("data-sim-mode") === m; })) {
        activeMode = m;
      }
      var pf = params.get("platform");
      if (pf && platformSelect) {
        Array.from(platformSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === pf.toLowerCase()) platformSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
      var ent = params.get("game");
      if (ent && allRows.some(function (r) { return r.getAttribute("data-slug") === ent; })) {
        pinnedSlug = ent;
      }
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-sim-mode") === activeMode;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
    }

    function compareRows(a, b, sortKey) {
      var ra = Number(a.getAttribute("data-order")) || 999;
      var rb = Number(b.getAttribute("data-order")) || 999;
      if (sortKey === "pick") return ra - rb;
      if (sortKey === "td-first") {
        var ta = a.getAttribute("data-category") === "tower-defense" ? 0 : 1;
        var tb = b.getAttribute("data-category") === "tower-defense" ? 0 : 1;
        if (ta !== tb) return ta - tb;
        return ra - rb;
      }
      if (sortKey === "guide-first") {
        var ga = a.getAttribute("data-has-guide") === "1" ? 0 : 1;
        var gb = b.getAttribute("data-has-guide") === "1" ? 0 : 1;
        if (ga !== gb) return ga - gb;
        return ra - rb;
      }
      if (sortKey === "name") {
        var na = (a.getAttribute("data-name") || "").toLowerCase();
        var nb = (b.getAttribute("data-name") || "").toLowerCase();
        if (na !== nb) return na.localeCompare(nb);
        return ra - rb;
      }
      return ra - rb;
    }

    function render() {
      syncTabs();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var pf = platformSelect ? platformSelect.value.toLowerCase() : "";
      var sk = sortSelect ? sortSelect.value : "pick";

      var sorted = allRows.slice().sort(function (a, b) {
        return compareRows(a, b, sk);
      });

      var shown = 0;
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
        var slug = tr.getAttribute("data-slug") || "";
        var tags = (tr.getAttribute("data-tags") || "").split(",");
        var plats = (tr.getAttribute("data-platforms") || "").toLowerCase().split(",");
        var hasGuide = tr.getAttribute("data-has-guide") === "1";
        var hay = Array.from(tr.cells)
          .map(function (c) { return c.textContent.trim(); })
          .join(" ")
          .toLowerCase();

        var ok = true;
        if (pinnedSlug) {
          ok = slug === pinnedSlug;
        }
        if (ok && activeMode !== "all" && tags.indexOf(activeMode) === -1) ok = false;
        if (ok && pf) {
          if (pf === "has-guide") {
            if (!hasGuide) ok = false;
          } else if (pf === "coop" || pf === "open-source") {
            if (tags.indexOf(pf) === -1) ok = false;
          } else if (plats.indexOf(pf) === -1) {
            ok = false;
          }
        }
        if (ok && q && hay.indexOf(q) === -1) ok = false;

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + allRows.length + " active Pokémon fan games like PokéPath TD.";
      }
    }

    function unlockAnchor(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        activeMode = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (platformSelect) platformSelect.value = "";
        render();
      }
      highlightAndScroll(target, tbody);
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeMode = t.getAttribute("data-sim-mode");
        render();
      });
    });
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        render();
      });
    }
    if (platformSelect) platformSelect.addEventListener("change", render);
    if (sortSelect) sortSelect.addEventListener("change", render);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeMode = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (platformSelect) platformSelect.value = "";
        if (sortSelect) sortSelect.value = "pick";
        render();
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#game-"]');
      if (!a) return;
      var id = a.getAttribute("href").slice(1);
      if (document.getElementById(id)) {
        ev.preventDefault();
        history.replaceState(null, "", "#" + id);
        unlockAnchor(id);
      }
    });

    window.addEventListener("hashchange", function () {
      var id = window.location.hash.replace(/^#/, "");
      if (id.indexOf("game-") === 0) unlockAnchor(id);
    });

    applyParams();
    render();
    if (window.location.hash && window.location.hash.indexOf("#game-") === 0) {
      unlockAnchor(window.location.hash.slice(1));
    }
  }

  function initDbTool(panel) {
    var noun = panel.getAttribute("data-db-noun") || "entries";
    var idPrefix = panel.getAttribute("data-db-prefix") || "row-";
    var tabs = Array.from(panel.querySelectorAll(".pp-mode-tab[data-db-tab]"));
    var searchInput = panel.querySelector("[data-db-search]");
    var filterSelect = panel.querySelector("[data-db-filter]");
    var sortSelect = panel.querySelector("[data-db-sort]");
    var resetBtn = panel.querySelector("[data-db-reset]");
    var statusEl = panel.querySelector("[data-db-status]");
    var tbody = panel.querySelector("tbody[data-db-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeTab = (tabs[0] && tabs[0].getAttribute("data-db-tab")) || "all";
    var defaultSort = (sortSelect && sortSelect.value) || "order";
    var pinnedSlug = "";

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var t = params.get("tab") || params.get("group") || params.get("category");
      if (t && tabs.some(function (b) { return b.getAttribute("data-db-tab") === t; })) {
        activeTab = t;
      }
      var f = params.get("filter") || params.get("world") || params.get("terrain");
      if (f && filterSelect) {
        Array.from(filterSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === f.toLowerCase()) filterSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
      var ent = params.get("entity") || params.get("item") || params.get("pokemon") || params.get("route");
      if (ent && allRows.some(function (r) { return r.getAttribute("data-slug") === ent; })) {
        pinnedSlug = ent;
      }
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-db-tab") === activeTab;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
    }

    function compareRows(a, b, sortKey) {
      var ra = Number(a.getAttribute("data-order")) || 9999;
      var rb = Number(b.getAttribute("data-order")) || 9999;
      if (sortKey === "order") return ra - rb;
      if (sortKey === "name") {
        var na = (a.getAttribute("data-name") || "").toLowerCase();
        var nb = (b.getAttribute("data-name") || "").toLowerCase();
        if (na !== nb) return na.localeCompare(nb);
        return ra - rb;
      }
      if (sortKey === "num-desc" || sortKey === "num-asc") {
        var va = Number(a.getAttribute("data-num")) || 0;
        var vb = Number(b.getAttribute("data-num")) || 0;
        if (va !== vb) return sortKey === "num-desc" ? vb - va : va - vb;
        return ra - rb;
      }
      if (sortKey === "num2-desc" || sortKey === "num2-asc") {
        var wa = Number(a.getAttribute("data-num2")) || 0;
        var wb = Number(b.getAttribute("data-num2")) || 0;
        if (wa !== wb) return sortKey === "num2-desc" ? wb - wa : wa - wb;
        return ra - rb;
      }
      return ra - rb;
    }

    function render() {
      syncTabs();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var fv = filterSelect ? filterSelect.value.toLowerCase() : "";
      var sk = sortSelect ? sortSelect.value : defaultSort;

      var sorted = allRows.slice().sort(function (a, b) {
        return compareRows(a, b, sk);
      });

      var shown = 0;
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
        var slug = tr.getAttribute("data-slug") || "";
        var tabTags = (tr.getAttribute("data-tabs") || "").toLowerCase().split(",");
        var filterTags = (tr.getAttribute("data-filter") || "").toLowerCase().split(",");
        var hay = Array.from(tr.cells)
          .map(function (c) { return c.textContent.trim(); })
          .join(" ")
          .toLowerCase();

        var ok = true;
        if (pinnedSlug) {
          ok = slug === pinnedSlug;
        }
        if (ok && activeTab !== "all" && tabTags.indexOf(activeTab.toLowerCase()) === -1) {
          ok = false;
        }
        if (ok && fv && filterTags.indexOf(fv) === -1) {
          ok = false;
        }
        if (ok && q && hay.indexOf(q) === -1) {
          ok = false;
        }

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + allRows.length + " " + noun + ".";
      }
    }

    function unlockAnchor(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        activeTab = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (filterSelect) filterSelect.value = "";
        render();
      }
      highlightAndScroll(target, tbody);
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeTab = t.getAttribute("data-db-tab");
        render();
      });
    });
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        render();
      });
    }
    if (filterSelect) filterSelect.addEventListener("change", render);
    if (sortSelect) sortSelect.addEventListener("change", render);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeTab = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (filterSelect) filterSelect.value = "";
        if (sortSelect) sortSelect.value = defaultSort;
        render();
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#' + idPrefix + '"]');
      if (!a) return;
      var id = a.getAttribute("href").slice(1);
      if (document.getElementById(id)) {
        ev.preventDefault();
        history.replaceState(null, "", "#" + id);
        unlockAnchor(id);
      }
    });

    window.addEventListener("hashchange", function () {
      var id = window.location.hash.replace(/^#/, "");
      if (id.indexOf(idPrefix) === 0) unlockAnchor(id);
    });

    applyParams();
    render();
    if (window.location.hash && window.location.hash.indexOf("#" + idPrefix) === 0) {
      unlockAnchor(window.location.hash.slice(1));
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-similar-tool]").forEach(initSimilarTool);
    document.querySelectorAll("[data-db-tool]").forEach(initDbTool);
  });
})();
