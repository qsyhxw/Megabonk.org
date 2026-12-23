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

  /* 1. PvP League Interactive Tier Table (Master / Great / Ultra) */
  function initPvpTool(panel) {
    var tabs = Array.from(panel.querySelectorAll(".mode-tab[data-mode]"));
    var searchInput = panel.querySelector("[data-filter-search]");
    var typeSelect = panel.querySelector("[data-filter-type]");
    var tagSelect = panel.querySelector("[data-filter-tag]");
    var sortSelect = panel.querySelector("[data-filter-sort]");
    var resetBtn = panel.querySelector("[data-filter-reset]");
    var statusEl = panel.querySelector("[data-filter-status]");
    var tbody = panel.querySelector("tbody[data-pvp-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-mode]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeMode = (tabs[0] && tabs[0].getAttribute("data-mode")) || "open";

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var m = params.get("mode");
      if (m && tabs.some(function (t) { return t.getAttribute("data-mode") === m; })) {
        activeMode = m;
      }
      var tp = params.get("type");
      if (tp && typeSelect) {
        Array.from(typeSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === tp.toLowerCase()) typeSelect.value = o.value;
        });
      }
      var tg = params.get("filter");
      if (tg && tagSelect) {
        Array.from(tagSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === tg.toLowerCase()) tagSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-mode") === activeMode;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
    }

    function render() {
      syncTabs();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var tp = typeSelect ? typeSelect.value.toLowerCase() : "";
      var tg = tagSelect ? tagSelect.value : "";
      var sortKey = sortSelect ? sortSelect.value : "rank";

      var modeRows = allRows.filter(function (tr) {
        return tr.getAttribute("data-mode") === activeMode;
      });

      modeRows.sort(function (a, b) {
        if (sortKey === "rank") {
          return Number(a.getAttribute("data-rank")) - Number(b.getAttribute("data-rank"));
        }
        var va = parseFloat(a.getAttribute("data-" + sortKey));
        var vb = parseFloat(b.getAttribute("data-" + sortKey));
        if (isNaN(va)) va = -1;
        if (isNaN(vb)) vb = -1;
        if (vb !== va) return vb - va;
        return Number(a.getAttribute("data-rank")) - Number(b.getAttribute("data-rank"));
      });

      var shown = 0;
      allRows.forEach(function (tr) { tr.hidden = true; });

      modeRows.forEach(function (tr) {
        tbody.appendChild(tr);
        var hay = Array.from(tr.cells).map(function (c) { return c.textContent.trim(); }).join(" ").toLowerCase();
        var rowTypes = (tr.getAttribute("data-types") || "").toLowerCase();
        var isMega = tr.getAttribute("data-mega") === "1";
        var isShadow = tr.getAttribute("data-shadow") === "1";
        var isLegend = tr.getAttribute("data-legendary") === "1";
        var isXl = tr.getAttribute("data-xl") === "1";

        var ok = true;
        if (q && hay.indexOf(q) === -1) ok = false;
        if (tp && rowTypes.split(",").indexOf(tp) === -1) ok = false;
        if (tg === "mega" && !isMega) ok = false;
        if (tg === "shadow" && !isShadow) ok = false;
        if (tg === "non-legend" && isLegend) ok = false;
        if (tg === "no-xl" && isXl) ok = false;

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + modeRows.length + " ranked Pokémon in this format.";
      }
    }

    function unlockAnchor(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !tbody.contains(target)) return;
      var targetMode = target.getAttribute("data-mode");
      if (targetMode && targetMode !== activeMode) {
        activeMode = targetMode;
      }
      if (target.hidden) {
        if (searchInput) searchInput.value = "";
        if (typeSelect) typeSelect.value = "";
        if (tagSelect) tagSelect.value = "";
      }
      render();
      highlightAndScroll(target, tbody);
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeMode = t.getAttribute("data-mode");
        render();
      });
    });
    if (searchInput) searchInput.addEventListener("input", render);
    if (typeSelect) typeSelect.addEventListener("change", render);
    if (tagSelect) tagSelect.addEventListener("change", render);
    if (sortSelect) sortSelect.addEventListener("change", render);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        if (searchInput) searchInput.value = "";
        if (typeSelect) typeSelect.value = "";
        if (tagSelect) tagSelect.value = "";
        if (sortSelect) sortSelect.value = "rank";
        render();
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#row-"]');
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
      if (id.indexOf("row-") === 0) unlockAnchor(id);
    });

    applyParams();
    render();
    if (window.location.hash && window.location.hash.indexOf("#row-") === 0) {
      unlockAnchor(window.location.hash.slice(1));
    }
  }

  /* 2. PvE 18-Type Raid Attackers Tool (/pokemon-go/tier-list/) */
  function initPveTool(panel) {
    var typeSelect = panel.querySelector("[data-pve-type]");
    var searchInput = panel.querySelector("[data-pve-search]");
    var formSelect = panel.querySelector("[data-pve-form]");
    var sortSelect = panel.querySelector("[data-pve-sort]");
    var resetBtn = panel.querySelector("[data-pve-reset]");
    var statusEl = panel.querySelector("[data-pve-status]");
    var tbody = panel.querySelector("tbody[data-pve-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-type]"));
    var emptyRow = tbody.querySelector("tr.empty-row");

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var tp = params.get("type");
      if (tp && typeSelect) {
        Array.from(typeSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === tp.toLowerCase()) typeSelect.value = o.value;
        });
      }
      var f = params.get("filter");
      if (f && formSelect) {
        Array.from(formSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === f.toLowerCase()) formSelect.value = o.value;
        });
      }
    }

    function render() {
      var tp = typeSelect ? typeSelect.value : "Dragon";
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var fm = formSelect ? formSelect.value : "";
      var sk = sortSelect ? sortSelect.value : "edps";

      var matching = allRows.filter(function (tr) {
        var rType = tr.getAttribute("data-type");
        if (tp !== "ALL" && rType !== tp) return false;
        var hay = Array.from(tr.cells).map(function (c) { return c.textContent.trim(); }).join(" ").toLowerCase();
        if (q && hay.indexOf(q) === -1) return false;
        var isMega = tr.getAttribute("data-mega") === "1";
        var isShadow = tr.getAttribute("data-shadow") === "1";
        if (fm === "mega" && !isMega) return false;
        if (fm === "shadow" && !isShadow) return false;
        if (fm === "budget" && (isMega || isShadow)) return false;
        return true;
      });

      matching.sort(function (a, b) {
        var va = parseFloat(a.getAttribute("data-" + sk)) || 0;
        var vb = parseFloat(b.getAttribute("data-" + sk)) || 0;
        if (vb !== va) return vb - va;
        return Number(a.getAttribute("data-rank")) - Number(b.getAttribute("data-rank"));
      });

      allRows.forEach(function (tr) { tr.hidden = true; });
      matching.forEach(function (tr) {
        tr.hidden = false;
        tbody.appendChild(tr);
      });
      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = matching.length > 0;
      }
      if (statusEl) {
        var scopeLabel = tp === "ALL" ? "all 18 types" : tp + "-type";
        statusEl.textContent = "Showing " + matching.length + " raid attackers (" + scopeLabel + ").";
      }
    }

    if (typeSelect) typeSelect.addEventListener("change", render);
    if (searchInput) searchInput.addEventListener("input", render);
    if (formSelect) formSelect.addEventListener("change", render);
    if (sortSelect) sortSelect.addEventListener("change", render);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        if (typeSelect) typeSelect.value = "ALL";
        if (searchInput) searchInput.value = "";
        if (formSelect) formSelect.value = "";
        if (sortSelect) sortSelect.value = "edps";
        render();
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest("a[data-jump-type]");
      if (!a || !typeSelect) return;
      ev.preventDefault();
      typeSelect.value = a.getAttribute("data-jump-type");
      if (searchInput) searchInput.value = "";
      if (formSelect) formSelect.value = "";
      render();
      panel.scrollIntoView({ behavior: "smooth", block: "start" });
    });

    applyParams();
    render();
  }

  /* 3. Hub Cross-Mode Quick Lookup (/pokemon-go/) */
  function initHubLookup(panel) {
    var dataEl = document.getElementById("pgo-lookup-data");
    var input = panel.querySelector("[data-lookup-input]");
    var resultsEl = panel.querySelector("[data-lookup-results]");
    var statusEl = panel.querySelector("[data-lookup-status]");
    if (!dataEl || !input || !resultsEl) return;

    var items = [];
    try {
      items = JSON.parse(dataEl.textContent);
    } catch (e) {
      return;
    }

    var modeMeta = {
      ML: { label: "Open Master", href: "/pokemon-go/master-league-tier-list/?mode=open" },
      ML_Mega: { label: "Mega Master", href: "/pokemon-go/master-league-tier-list/?mode=mega" },
      GL: { label: "Great League", href: "/pokemon-go/great-league-tier-list/?mode=open" },
      UL: { label: "Ultra League", href: "/pokemon-go/ultra-league-tier-list/?mode=open" },
      Raid: { label: "PvE Raids", href: "/pokemon-go/tier-list/#overall-raids" }
    };

    function render() {
      var q = input.value.trim().toLowerCase();
      var list = q
        ? items.filter(function (it) { return it.name.toLowerCase().indexOf(q) !== -1; }).slice(0, 12)
        : items.slice(0, 6);

      resultsEl.textContent = "";
      if (list.length === 0) {
        var empty = document.createElement("p");
        empty.textContent = 'No top-ranked Pokémon matched "' + input.value.trim() + '". Try Kyogre, Zacian, Palkia, Clefable, Tinkaton, or Eternatus.';
        resultsEl.appendChild(empty);
      } else {
        list.forEach(function (it) {
          var card = document.createElement("article");
          card.className = "lookup-card";

          var head = document.createElement("div");
          head.className = "lookup-head";
          var img = document.createElement("img");
          img.src = it.icon;
          img.width = 36;
          img.height = 36;
          img.alt = "";
          img.className = "pkm-icon";
          var title = document.createElement("strong");
          title.textContent = it.name;
          head.appendChild(img);
          head.appendChild(title);
          card.appendChild(head);

          var modesDiv = document.createElement("div");
          modesDiv.className = "lookup-modes";
          Object.keys(it.modes).forEach(function (mk) {
            var info = it.modes[mk];
            var meta = modeMeta[mk] || { label: mk, href: "/pokemon-go/tier-list/" };
            var line = document.createElement("div");
            line.className = "lookup-mode-line";
            var link = document.createElement("a");
            link.href = meta.href;
            link.textContent = meta.label + " #" + info.rank;
            var stat = document.createElement("span");
            stat.textContent = info.stat;
            line.appendChild(link);
            line.appendChild(stat);
            modesDiv.appendChild(line);
          });
          card.appendChild(modesDiv);
          resultsEl.appendChild(card);
        });
      }

      if (statusEl) {
        statusEl.textContent = q
          ? "Showing " + list.length + " matching Pokémon across all 5 tracked formats."
          : "Showing top 6 featured Pokémon out of " + items.length + " indexed across GBL & Raids.";
      }
    }

    input.addEventListener("input", render);
    panel.querySelectorAll(".lookup-chip[data-q]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        input.value = btn.getAttribute("data-q");
        render();
      });
    });
    render();
  }

  /* 4. Similar Games Filterable Database (/pokemon-go/games-like-pokemon-go/) */
  function initSimilarTool(panel) {
    var tabs = Array.from(panel.querySelectorAll(".mode-tab[data-sim-mode]"));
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
      if (sortKey === "rating") {
        var sa = a.getAttribute("data-rating");
        var sb = b.getAttribute("data-rating");
        var na = sa === "" ? -1 : parseFloat(sa);
        var nb = sb === "" ? -1 : parseFloat(sb);
        if (nb !== na) return nb - na;
        return ra - rb;
      }
      if (sortKey === "reviews") {
        var ca = a.getAttribute("data-reviews");
        var cb = b.getAttribute("data-reviews");
        var ia = ca === "" ? -1 : parseInt(ca, 10);
        var ib = cb === "" ? -1 : parseInt(cb, 10);
        if (ib !== ia) return ib - ia;
        return ra - rb;
      }
      if (sortKey === "updated") {
        var da = a.getAttribute("data-updated") || "";
        var db = b.getAttribute("data-updated") || "";
        if (db !== da) return db.localeCompare(da);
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
        var hay = Array.from(tr.cells).map(function (c) { return c.textContent.trim(); }).join(" ").toLowerCase();

        var ok = true;
        if (pinnedSlug) {
          ok = slug === pinnedSlug;
        }
        if (ok && activeMode !== "all" && tags.indexOf(activeMode) === -1) ok = false;
        if (ok && pf && plats.indexOf(pf) === -1) ok = false;
        if (ok && q && hay.indexOf(q) === -1) ok = false;

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + allRows.length + " active games like Pokémon GO.";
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
    document.querySelectorAll("[data-pvp-tool]").forEach(initPvpTool);
    document.querySelectorAll("[data-pve-tool]").forEach(initPveTool);
    document.querySelectorAll("[data-hub-lookup]").forEach(initHubLookup);
    document.querySelectorAll("[data-similar-tool]").forEach(initSimilarTool);
  });
})();
