(function () {
  "use strict";

  var ENTITY_GUIDES = {
    kyogre_primal: "/pokemon-go/primal-kyogre-build/",
    kyogre: "/pokemon-go/primal-kyogre-build/",
    palkia_origin: "/pokemon-go/origin-palkia-build/",
    zacian_crowned_sword: "/pokemon-go/crowned-sword-zacian-build/"
  };

  var ENTITY_NAME_GUIDES = {
    "kyogre (primal)": "/pokemon-go/primal-kyogre-build/",
    "primal kyogre": "/pokemon-go/primal-kyogre-build/",
    "kyogre": "/pokemon-go/primal-kyogre-build/",
    "palkia (origin)": "/pokemon-go/origin-palkia-build/",
    "zacian (crowned sword)": "/pokemon-go/crowned-sword-zacian-build/",
    "crowned sword zacian": "/pokemon-go/crowned-sword-zacian-build/"
  };

  /* Exact Pokémon GO 18x18 Type Effectiveness (Attack -> Defense) */
  var ALL_TYPES = [
    "Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost", "Steel",
    "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon", "Dark", "Fairy"
  ];
  var SE = {
    Normal: [],
    Fighting: ["Normal", "Rock", "Steel", "Ice", "Dark"],
    Flying: ["Fighting", "Bug", "Grass"],
    Poison: ["Grass", "Fairy"],
    Ground: ["Poison", "Rock", "Steel", "Fire", "Electric"],
    Rock: ["Flying", "Bug", "Fire", "Ice"],
    Bug: ["Grass", "Psychic", "Dark"],
    Ghost: ["Ghost", "Psychic"],
    Steel: ["Rock", "Ice", "Fairy"],
    Fire: ["Bug", "Steel", "Grass", "Ice"],
    Water: ["Ground", "Rock", "Fire"],
    Grass: ["Ground", "Rock", "Water"],
    Electric: ["Flying", "Water"],
    Psychic: ["Fighting", "Poison"],
    Ice: ["Flying", "Ground", "Grass", "Dragon"],
    Dragon: ["Dragon"],
    Dark: ["Ghost", "Psychic"],
    Fairy: ["Fighting", "Dragon", "Dark"]
  };
  var NVE = {
    Normal: ["Rock", "Steel"],
    Fighting: ["Flying", "Poison", "Bug", "Psychic", "Fairy"],
    Flying: ["Rock", "Steel", "Electric"],
    Poison: ["Poison", "Ground", "Rock", "Ghost"],
    Ground: ["Bug", "Grass"],
    Rock: ["Fighting", "Ground", "Steel"],
    Bug: ["Fighting", "Flying", "Poison", "Ghost", "Steel", "Fire", "Fairy"],
    Ghost: ["Dark"],
    Steel: ["Steel", "Fire", "Water", "Electric"],
    Fire: ["Rock", "Fire", "Water", "Dragon"],
    Water: ["Water", "Grass", "Dragon"],
    Grass: ["Flying", "Poison", "Bug", "Steel", "Fire", "Grass", "Dragon"],
    Electric: ["Grass", "Electric", "Dragon"],
    Psychic: ["Steel", "Psychic"],
    Ice: ["Steel", "Fire", "Water", "Ice"],
    Dragon: ["Steel"],
    Dark: ["Fighting", "Dark", "Fairy"],
    Fairy: ["Poison", "Steel", "Fire"]
  };
  var IMMUNE = {
    Normal: ["Ghost"],
    Fighting: ["Ghost"],
    Poison: ["Steel"],
    Ground: ["Flying"],
    Ghost: ["Normal"],
    Electric: ["Ground"],
    Psychic: ["Dark"],
    Dragon: ["Fairy"]
  };

  function typeMult(atkType, defTypes) {
    var m = 1.0;
    var se = SE[atkType] || [];
    var nve = NVE[atkType] || [];
    var imm = IMMUNE[atkType] || [];
    (defTypes || []).forEach(function (dt) {
      if (se.indexOf(dt) !== -1) m *= 1.6;
      else if (imm.indexOf(dt) !== -1) m *= 0.390625;
      else if (nve.indexOf(dt) !== -1) m *= 0.625;
    });
    return m;
  }

  function hasOwn(obj, key) {
    return Boolean(obj && Object.prototype.hasOwnProperty.call(obj, key));
  }

  function copyShareUrl(btn, url) {
    try {
      history.replaceState(null, "", url);
    } catch (e) {}
    var full = window.location.origin + url;
    var orig = btn.getAttribute("data-orig-label") || btn.textContent;
    btn.setAttribute("data-orig-label", orig);

    function showFeedback(text, ok) {
      btn.textContent = text;
      if (ok) btn.classList.add("is-copied");
      setTimeout(function () {
        btn.textContent = orig;
        btn.classList.remove("is-copied");
      }, 2000);
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(full).then(
        function () { showFeedback("Copied Link!", true); },
        function () { showFeedback("URL Updated (Copy Bar)", false); }
      );
    } else {
      showFeedback("URL Updated (Copy Bar)", false);
    }
  }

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
    var shareBtn = panel.querySelector("[data-filter-share]");
    var statusEl = panel.querySelector("[data-filter-status]");
    var tbody = panel.querySelector("tbody[data-pvp-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-mode]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeMode = (tabs[0] && tabs[0].getAttribute("data-mode")) || "open";

    function buildQueryUrl() {
      var p = new URLSearchParams();
      if (activeMode) p.set("mode", activeMode);
      if (searchInput && searchInput.value.trim()) p.set("q", searchInput.value.trim());
      if (typeSelect && typeSelect.value) p.set("type", typeSelect.value);
      if (tagSelect && tagSelect.value) p.set("filter", tagSelect.value);
      if (sortSelect && sortSelect.value && sortSelect.value !== "rank") p.set("sort", sortSelect.value);
      var qs = p.toString();
      return window.location.pathname + (qs ? "?" + qs : "") + "#rankings";
    }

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
      var sk = params.get("sort");
      if (sk && sortSelect) {
        Array.from(sortSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === sk.toLowerCase()) sortSelect.value = o.value;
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
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyShareUrl(shareBtn, buildQueryUrl());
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
    var shareBtn = panel.querySelector("[data-pve-share]");
    var statusEl = panel.querySelector("[data-pve-status]");
    var tbody = panel.querySelector("tbody[data-pve-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-type]"));
    var emptyRow = tbody.querySelector("tr.empty-row");

    function buildQueryUrl() {
      var p = new URLSearchParams();
      if (typeSelect && typeSelect.value) p.set("type", typeSelect.value);
      if (searchInput && searchInput.value.trim()) p.set("q", searchInput.value.trim());
      if (formSelect && formSelect.value) p.set("filter", formSelect.value);
      if (sortSelect && sortSelect.value && sortSelect.value !== "edps") p.set("sort", sortSelect.value);
      var qs = p.toString();
      return window.location.pathname + (qs ? "?" + qs : "") + "#by-type";
    }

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
      var sk = params.get("sort");
      if (sk && sortSelect) {
        Array.from(sortSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === sk.toLowerCase()) sortSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) {
        searchInput.value = q;
        if (!tp && typeSelect) typeSelect.value = "ALL";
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
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyShareUrl(shareBtn, buildQueryUrl());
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
      ML: { label: "Open Master", base: "/pokemon-go/master-league-tier-list/?mode=open" },
      ML_Mega: { label: "Mega Master", base: "/pokemon-go/master-league-tier-list/?mode=mega" },
      GL: { label: "Great League", base: "/pokemon-go/great-league-tier-list/?mode=open" },
      UL: { label: "Ultra League", base: "/pokemon-go/ultra-league-tier-list/?mode=open" },
      Raid: { label: "PvE Raids", base: "/pokemon-go/tier-list/?type=ALL" }
    };

    function baseQueryName(name) {
      return name.replace(/\s*\([^)]*\)/g, "").replace(/^(Mega|Primal|Shadow|Crowned Sword|Crowned Shield|White|Black|Dawn Wings|Dusk Mane)\s+/i, "").trim();
    }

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
          var qParam = encodeURIComponent(baseQueryName(it.name));
          Object.keys(it.modes).forEach(function (mk) {
            var info = it.modes[mk];
            var meta = modeMeta[mk] || { label: mk, base: "/pokemon-go/tier-list/?type=ALL" };
            var line = document.createElement("div");
            line.className = "lookup-mode-line";
            var link = document.createElement("a");
            link.href = meta.base + "&q=" + qParam;
            link.textContent = meta.label + " #" + info.rank;
            var stat = document.createElement("span");
            stat.textContent = info.stat;
            line.appendChild(link);
            line.appendChild(stat);
            modesDiv.appendChild(line);
          });
          var guideHref = ENTITY_NAME_GUIDES[it.name.toLowerCase()];
          if (guideHref) {
            var gLine = document.createElement("div");
            gLine.className = "lookup-mode-line";
            var gLink = document.createElement("a");
            gLink.href = guideHref;
            gLink.className = "inline-build-link";
            gLink.style.marginLeft = "0";
            gLink.textContent = "Full Build & Counters Guide →";
            gLine.appendChild(gLink);
            modesDiv.appendChild(gLine);
          }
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
        if (pinnedSlug) ok = slug === pinnedSlug;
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

  /* 5. Zero-Storage URL-Shareable GBL Team Builder (/pokemon-go/team-builder/) */
  function initTeamBuilder(panel) {
    var dataEl = document.getElementById("pgo-builder-data");
    if (!dataEl) return;
    var payload;
    try {
      payload = JSON.parse(dataEl.textContent);
    } catch (e) {
      return;
    }

    var leagues = payload.leagues || {};
    var presets = payload.presets || {};
    var tabs = Array.from(panel.querySelectorAll(".mode-tab[data-tb-league]"));
    var presetBtns = Array.from(panel.querySelectorAll(".tb-preset-btn[data-tb-preset]"));
    var selects = [
      panel.querySelector("[data-tb-slot='0']"),
      panel.querySelector("[data-tb-slot='1']"),
      panel.querySelector("[data-tb-slot='2']")
    ];
    var cards = [
      panel.querySelector("[data-tb-card='0']"),
      panel.querySelector("[data-tb-card='1']"),
      panel.querySelector("[data-tb-card='2']")
    ];
    var summaryEl = panel.querySelector("[data-tb-summary]");
    var matrixEl = panel.querySelector("[data-tb-matrix]");
    var warningEl = panel.querySelector("[data-tb-warnings]");
    var shareBtn = panel.querySelector("[data-tb-share]");
    var resetBtn = panel.querySelector("[data-tb-reset]");

    var activeLeague = "master-mega";
    var picks = ["kyogre_primal", "dialga_origin", "zacian_crowned_sword"];

    function getLeagueInfo(lk) {
      return hasOwn(leagues, lk) ? leagues[lk] : leagues["master-mega"];
    }

    function populateSelects() {
      var info = getLeagueInfo(activeLeague);
      var rows = info.rows || [];
      selects.forEach(function (sel, idx) {
        if (!sel) return;
        sel.textContent = "";
        rows.forEach(function (r) {
          var opt = document.createElement("option");
          opt.value = r.speciesId;
          opt.textContent = "#" + r.rank + " " + r.name + " (" + r.score.toFixed(1) + ")";
          sel.appendChild(opt);
        });
        var wanted = picks[idx];
        var exists = rows.some(function (r) { return r.speciesId === wanted; });
        if (!exists && rows[idx]) wanted = rows[idx].speciesId;
        picks[idx] = wanted;
        sel.value = wanted;
      });
    }

    function currentSharePath() {
      var p = new URLSearchParams();
      p.set("league", activeLeague);
      p.set("p1", picks[0] || "");
      p.set("p2", picks[1] || "");
      p.set("p3", picks[2] || "");
      return window.location.pathname + "?" + p.toString();
    }

    function renderSlotCard(cardEl, row, leagueInfo) {
      if (!cardEl || !row) return;
      cardEl.textContent = "";

      var head = document.createElement("div");
      head.className = "tb-card-head";
      var img = document.createElement("img");
      img.src = row.icon;
      img.width = 44;
      img.height = 44;
      img.alt = "";
      var meta = document.createElement("div");
      var nm = document.createElement("strong");
      nm.textContent = "#" + row.rank + " " + row.name;
      var tp = document.createElement("small");
      var badges = [];
      if (row.mega) badges.push("Mega/Primal");
      if (row.shadow) badges.push("Shadow");
      if (row.xl) badges.push("XL");
      tp.textContent = row.types.join(" / ") + (badges.length ? " · " + badges.join(", ") : "");
      meta.appendChild(nm);
      meta.appendChild(tp);
      head.appendChild(img);
      head.appendChild(meta);
      cardEl.appendChild(head);

      var scores = document.createElement("div");
      scores.className = "tb-scores";
      [
        ["Overall", row.score],
        ["Lead", row.lead],
        ["Switch", row.switch],
        ["Closer", row.closer]
      ].forEach(function (pair) {
        var box = document.createElement("div");
        box.className = "tb-score-pill";
        var lb = document.createElement("span");
        lb.textContent = pair[0];
        var val = document.createElement("strong");
        val.textContent = (pair[1] === null || pair[1] === undefined) ? "—" : Number(pair[1]).toFixed(1);
        box.appendChild(lb);
        box.appendChild(val);
        scores.appendChild(box);
      });
      cardEl.appendChild(scores);

      var mv = document.createElement("div");
      mv.className = "tb-moves";
      mv.textContent = row.moves.join(" · ");
      cardEl.appendChild(mv);

      var links = document.createElement("div");
      links.className = "tb-slot-links";
      var tierLink = document.createElement("a");
      var cleanQ = encodeURIComponent(row.name.replace(/\s*\([^)]*\)/g, "").trim());
      tierLink.href = leagueInfo.tier_url + "&q=" + cleanQ;
      tierLink.textContent = "View in Tier List →";
      links.appendChild(tierLink);

      if (hasOwn(ENTITY_GUIDES, row.speciesId)) {
        var bLink = document.createElement("a");
        bLink.href = ENTITY_GUIDES[row.speciesId];
        bLink.className = "inline-build-link";
        bLink.style.marginLeft = "0";
        bLink.textContent = "Full Build Guide →";
        links.appendChild(bLink);
      }
      cardEl.appendChild(links);
    }

    function renderAll() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-tb-league") === activeLeague;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });

      var info = getLeagueInfo(activeLeague);
      var byId = {};
      (info.rows || []).forEach(function (r) { byId[r.speciesId] = r; });

      var team = picks.map(function (id, idx) {
        return hasOwn(byId, id) ? byId[id] : (info.rows && info.rows[idx]);
      }).filter(Boolean);

      team.forEach(function (row, idx) {
        renderSlotCard(cards[idx], row, info);
      });

      /* Legality & Synergy Summary (Enforces Pokémon GO Species Clause via National Dex #) */
      var seenDex = {};
      var distinctTeam = [];
      team.forEach(function (r) {
        var dk = r.dex !== undefined && r.dex !== null ? String(r.dex) : r.speciesId;
        if (!hasOwn(seenDex, dk)) {
          seenDex[dk] = true;
          distinctTeam.push(r);
        }
      });
      var hasDupSpecies = distinctTeam.length < 3;
      var megaCount = distinctTeam.filter(function (r) { return r.mega; }).length;
      var xlCount = distinctTeam.filter(function (r) { return r.xl; }).length;
      var avgScore = distinctTeam.length ? (distinctTeam.reduce(function (s, r) { return s + r.score; }, 0) / distinctTeam.length) : 0;

      var legalityOk = true;
      var legalityText = "Legal 3-Pokémon Party";
      if (hasDupSpecies) {
        legalityOk = false;
        legalityText = "Illegal: Duplicate Species (Species Clause)";
      } else if (info.allow_mega && megaCount > 1) {
        legalityOk = false;
        legalityText = "Illegal: " + megaCount + " Megas (Max 1 allowed)";
      } else if (!info.allow_mega && megaCount > 0) {
        legalityOk = false;
        legalityText = "Megas banned in this format";
      }

      /* 18-Type Defensive Coverage Matrix (uses distinct species only so duplicates never double-count) */
      var dangerTypes = [];
      var safeTypes = [];
      if (matrixEl) matrixEl.textContent = "";

      ALL_TYPES.forEach(function (atk) {
        var weak = 0;
        var res = 0;
        distinctTeam.forEach(function (r) {
          var m = typeMult(atk, r.types);
          if (m > 1.01) weak += 1;
          else if (m < 0.99) res += 1;
        });
        var isDanger = !hasDupSpecies && weak >= 2 && res === 0;
        var isWatch = !hasDupSpecies && weak >= 2 && res > 0;
        var isSafe = !hasDupSpecies && weak === 0 && res >= 1;
        if (isDanger) dangerTypes.push(atk);
        if (isSafe) safeTypes.push(atk);

        if (matrixEl) {
          var cell = document.createElement("div");
          cell.className = "tb-type-cell" + (isDanger ? " is-danger" : (isSafe ? " is-safe" : ""));
          var nm = document.createElement("strong");
          nm.textContent = atk;
          var st = document.createElement("span");
          st.textContent = weak + " weak · " + res + " resist" + (isDanger ? " (Core Breaker)" : (isWatch ? " (Watch)" : ""));
          cell.appendChild(nm);
          cell.appendChild(st);
          matrixEl.appendChild(cell);
        }
      });

      if (summaryEl) {
        summaryEl.textContent = "";
        var metrics = [
          { label: "Format Legality", val: legalityText, cls: legalityOk ? "is-ok" : "is-warn" },
          { label: "Avg PvPoke Score", val: hasDupSpecies ? "Fix duplicate species" : (avgScore.toFixed(1) + " / 100"), cls: hasDupSpecies ? "is-warn" : "" },
          { label: "Shared Core Breakers", val: hasDupSpecies ? "Need 3 distinct species" : (dangerTypes.length ? dangerTypes.join(", ") : "None (0 unresisted 2× weak)"), cls: (hasDupSpecies || dangerTypes.length) ? "is-warn" : "is-ok" },
          { label: "Investment Profile", val: xlCount === 0 ? "Budget (0 XL)" : (xlCount + " XL · " + megaCount + " Mega"), cls: "" }
        ];
        metrics.forEach(function (m) {
          var box = document.createElement("div");
          box.className = "tb-metric " + m.cls;
          var sm = document.createElement("small");
          sm.textContent = m.label;
          var st = document.createElement("strong");
          st.textContent = m.val;
          box.appendChild(sm);
          box.appendChild(st);
          summaryEl.appendChild(box);
        });
      }

      if (warningEl) {
        if (hasDupSpecies) {
          warningEl.textContent = "Species Clause violation: GO Battle League does not allow two Pokémon with the same National Pokédex number (including Mega/Primal + regular or Shadow forms). Pick 3 distinct species to score full coverage.";
        } else if (dangerTypes.length) {
          warningEl.textContent = "Coverage tip: At least two Pokémon on this team are weak to " + dangerTypes.join(" / ") + " with no dedicated resistance. Consider swapping your Safe Switch or Closer to a counter that resists " + dangerTypes[0] + ".";
        } else {
          warningEl.textContent = "Balanced defensive coverage: No unresisted shared weakness across all 18 attacking types (" + safeTypes.length + " fully resisted types).";
        }
      }
    }

    function applyPreset(key) {
      if (!hasOwn(presets, key)) return;
      var pr = presets[key];
      activeLeague = pr.league;
      picks = pr.picks.slice();
      presetBtns.forEach(function (b) {
        b.classList.toggle("is-active", b.getAttribute("data-tb-preset") === key);
      });
      populateSelects();
      renderAll();
    }

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var pr = params.get("preset");
      if (pr && hasOwn(presets, pr)) {
        applyPreset(pr);
        return;
      }
      var lg = params.get("league");
      if (lg && hasOwn(leagues, lg)) {
        activeLeague = lg;
        var defRows = leagues[lg].rows || [];
        picks = (leagues[lg].default_picks || [
          (defRows[0] && defRows[0].speciesId) || "",
          (defRows[1] && defRows[1].speciesId) || "",
          (defRows[2] && defRows[2].speciesId) || ""
        ]).slice();
      }
      ["p1", "p2", "p3"].forEach(function (k, idx) {
        var v = params.get(k);
        if (v) picks[idx] = v;
      });
      populateSelects();
      renderAll();
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeLeague = t.getAttribute("data-tb-league");
        var info = getLeagueInfo(activeLeague);
        picks = (info.default_picks || []).slice();
        presetBtns.forEach(function (b) { b.classList.remove("is-active"); });
        populateSelects();
        renderAll();
      });
    });

    presetBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        applyPreset(b.getAttribute("data-tb-preset"));
      });
    });

    selects.forEach(function (sel, idx) {
      if (!sel) return;
      sel.addEventListener("change", function () {
        picks[idx] = sel.value;
        presetBtns.forEach(function (b) { b.classList.remove("is-active"); });
        renderAll();
      });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyShareUrl(shareBtn, currentSharePath());
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyPreset("ml-mega-kyogre");
      });
    }

    applyParams();
  }

  /* 6. Interactive GBL Schedule Filter (/pokemon-go/gbl-schedule-and-move-changes/) */
  function initScheduleTool(panel) {
    var tabs = Array.from(panel.querySelectorAll(".mode-tab[data-sched-filter]"));
    var searchInput = panel.querySelector("[data-sched-search]");
    var rows = Array.from(panel.querySelectorAll("tbody tr[data-sched-tags]"));
    var statusEl = panel.querySelector("[data-sched-status]");
    var shareBtn = panel.querySelector("[data-sched-share]");
    var active = "all";

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var f = params.get("filter");
      if (f && tabs.some(function (t) { return t.getAttribute("data-sched-filter") === f; })) {
        active = f;
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
    }

    function render() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-sched-filter") === active;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var shown = 0;
      rows.forEach(function (tr) {
        var tags = (tr.getAttribute("data-sched-tags") || "").split(",");
        var txt = tr.textContent.toLowerCase();
        var ok = (active === "all" || tags.indexOf(active) !== -1) && (!q || txt.indexOf(q) !== -1);
        tr.hidden = !ok;
        if (ok) shown += 1;
      });
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + rows.length + " Daydream Destinations GBL weeks.";
      }
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        active = t.getAttribute("data-sched-filter");
        render();
      });
    });
    if (searchInput) searchInput.addEventListener("input", render);
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var p = new URLSearchParams();
        if (active !== "all") p.set("filter", active);
        if (searchInput && searchInput.value.trim()) p.set("q", searchInput.value.trim());
        var qs = p.toString();
        var url = window.location.pathname + (qs ? "?" + qs : "") + "#full-schedule";
        copyShareUrl(shareBtn, url);
      });
    }

    applyParams();
    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-pvp-tool]").forEach(initPvpTool);
    document.querySelectorAll("[data-pve-tool]").forEach(initPveTool);
    document.querySelectorAll("[data-hub-lookup]").forEach(initHubLookup);
    document.querySelectorAll("[data-similar-tool]").forEach(initSimilarTool);
    document.querySelectorAll("[data-team-builder]").forEach(initTeamBuilder);
    document.querySelectorAll("[data-schedule-tool]").forEach(initScheduleTool);
  });
})();
