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

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-similar-tool]").forEach(initSimilarTool);
  });
})();
