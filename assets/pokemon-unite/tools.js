/* Pokémon UNITE local interactive filters & lookup (zero network, zero storage). */
(function () {
  "use strict";

  function norm(s) {
    return String(s || "").toLowerCase().trim();
  }

  function qsParam(key) {
    try {
      return new URLSearchParams(window.location.search).get(key) || "";
    } catch (_) {
      return "";
    }
  }

  /* 1. Hub 103-Pokemon Live Roster Lookup */
  function initHubLookup() {
    var box = document.querySelector("[data-unite-hub-lookup]");
    if (!box) return;
    var input = box.querySelector("[data-lookup-q]");
    var roleBtns = Array.prototype.slice.call(box.querySelectorAll("[data-lookup-role]"));
    var statusEl = box.querySelector("[data-lookup-count]");
    var grid = box.querySelector("[data-lookup-results]");
    var dataEl = document.getElementById("unite-roster-json");
    if (!input || !grid || !dataEl) return;

    var roster = [];
    try {
      roster = JSON.parse(dataEl.textContent || "[]");
    } catch (_) {
      return;
    }

    var activeRole = "All";

    function render() {
      var q = norm(input.value);
      var matches = roster.filter(function (p) {
        if (activeRole !== "All" && p.role !== activeRole) return false;
        if (!q) return true;
        var hay = [p.name, p.slug, p.role, p.damage, p.solo, p.comp, p.moves, p.items].join(" ").toLowerCase();
        return hay.indexOf(q) !== -1;
      });

      var limit = q ? 24 : 12;
      var shown = matches.slice(0, limit);
      grid.textContent = "";

      if (shown.length === 0) {
        var empty = document.createElement("p");
        empty.className = "build-note";
        empty.textContent = "No Pokémon matched that filter. Try clearing the search box or switching role.";
        grid.appendChild(empty);
      } else {
        shown.forEach(function (p) {
          var card = document.createElement("article");
          card.className = "lookup-card";

          var top = document.createElement("div");
          top.className = "lookup-card-top";
          var img = document.createElement("img");
          img.src = p.icon;
          img.width = 44;
          img.height = 44;
          img.alt = "";
          img.loading = "lazy";
          top.appendChild(img);

          var info = document.createElement("div");
          var nm = document.createElement("span");
          nm.className = "lookup-card-name";
          nm.textContent = p.name;
          var sub = document.createElement("span");
          sub.className = "lookup-card-sub";
          sub.textContent = p.role + " · " + p.damage + " · SoloQ " + p.solo + " / 5-Stack " + p.comp;
          info.appendChild(nm);
          info.appendChild(sub);
          top.appendChild(info);
          card.appendChild(top);

          var detail = document.createElement("div");
          detail.className = "lookup-card-sub";
          detail.textContent = p.moves + " | " + p.items;
          card.appendChild(detail);

          var links = document.createElement("div");
          links.className = "lookup-card-links";
          var a1 = document.createElement("a");
          a1.href = "/pokemon-unite/builds/?pokemon=" + encodeURIComponent(p.slug) + "#build-" + p.slug;
          a1.textContent = "Full build";
          var a2 = document.createElement("a");
          a2.href = "/pokemon-unite/tier-list/#unit-" + p.slug;
          a2.textContent = "Tier rank";
          var a3 = document.createElement("a");
          a3.href = "/pokemon-unite/emblems/?pokemon=" + encodeURIComponent(p.slug) + "#emblem-" + p.slug;
          a3.textContent = "Emblems";
          links.appendChild(a1);
          links.appendChild(a2);
          links.appendChild(a3);
          card.appendChild(links);

          grid.appendChild(card);
        });
      }

      if (statusEl) {
        statusEl.textContent =
          "Showing " + shown.length + " of " + matches.length + " matching Pokémon (" + roster.length + " total in Patch 1.25.1.2).";
      }
    }

    input.addEventListener("input", render);
    roleBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeRole = btn.getAttribute("data-lookup-role") || "All";
        roleBtns.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        render();
      });
    });

    render();
  }

  /* 2. Tier List Dual-Mode Switcher + Filter (table + grid synced) + Anchor Unlock */
  function initTierList() {
    var root = document.querySelector("[data-unite-tier-tool]");
    if (!root) return;

    var modeBtns = Array.prototype.slice.call(root.querySelectorAll("[data-tier-mode]"));
    var gridSolo = document.getElementById("tier-grid-solo");
    var gridComp = document.getElementById("tier-grid-comp");
    var qInput = root.querySelector("[data-filter-q]");
    var roleSel = root.querySelector("[data-filter-role]");
    var dmgSel = root.querySelector("[data-filter-dmg]");
    var patchSel = root.querySelector("[data-filter-patch]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var countEl = root.querySelector("[data-filter-count]");
    var rows = Array.prototype.slice.call(document.querySelectorAll("#roster-table tbody tr[data-slug]"));
    var emptyRow = document.querySelector("#roster-table tbody tr.empty-row");
    var chips = Array.prototype.slice.call(document.querySelectorAll(".tier-grid .unit-chip"));
    var tierRows = Array.prototype.slice.call(document.querySelectorAll(".tier-grid .tier-row"));

    var currentMode = qsParam("mode") === "comp" ? "comp" : "solo";

    function setMode(mode) {
      currentMode = mode === "comp" ? "comp" : "solo";
      if (gridSolo) gridSolo.hidden = currentMode !== "solo";
      if (gridComp) gridComp.hidden = currentMode !== "comp";
      modeBtns.forEach(function (btn) {
        var on = btn.getAttribute("data-tier-mode") === currentMode;
        btn.classList.toggle("is-active", on);
        btn.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    function applyFilters() {
      var q = norm(qInput ? qInput.value : "");
      var role = roleSel ? roleSel.value : "All";
      var dmg = dmgSel ? dmgSel.value : "All";
      var patch = patchSel ? patchSel.value : "All";

      var visible = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (role !== "All" && tr.getAttribute("data-role") !== role) ok = false;
        if (dmg !== "All" && tr.getAttribute("data-dmg") !== dmg) ok = false;
        if (patch === "changed" && !tr.getAttribute("data-patch")) ok = false;
        if (patch === "tbd" && tr.getAttribute("data-solo") !== "TBD" && tr.getAttribute("data-comp") !== "TBD") ok = false;
        if (ok && q) {
          var slug = tr.getAttribute("data-slug") || "";
          var text = (slug + " " + Array.prototype.map.call(tr.cells, function (c) { return c.textContent; }).join(" ")).toLowerCase();
          if (text.indexOf(q) === -1) ok = false;
        }
        tr.hidden = !ok;
        if (ok) visible++;
      });

      chips.forEach(function (chip) {
        var ok = true;
        if (role !== "All" && chip.getAttribute("data-role") !== role) ok = false;
        if (dmg !== "All" && chip.getAttribute("data-dmg") !== dmg) ok = false;
        if (patch === "changed" && !chip.getAttribute("data-patch")) ok = false;
        if (patch === "tbd" && chip.getAttribute("data-solo") !== "TBD" && chip.getAttribute("data-comp") !== "TBD") ok = false;
        if (ok && q) {
          var cslug = chip.getAttribute("data-slug") || "";
          if ((cslug + " " + norm(chip.textContent)).indexOf(q) === -1) ok = false;
        }
        chip.hidden = !ok;
      });

      tierRows.forEach(function (row) {
        var anyVis = Array.prototype.some.call(row.querySelectorAll(".unit-chip"), function (c) { return !c.hidden; });
        row.hidden = !anyVis;
      });

      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " Pokémon.";
      }
    }

    function resetAll() {
      if (qInput) qInput.value = "";
      if (roleSel) roleSel.value = "All";
      if (dmgSel) dmgSel.value = "All";
      if (patchSel) patchSel.value = "All";
      applyFilters();
    }

    function unlockHashTarget() {
      var hash = window.location.hash;
      if (!hash || hash.length < 2) return;
      var target = document.getElementById(hash.slice(1));
      if (target && target.hidden) {
        resetAll();
        if (typeof target.scrollIntoView === "function") {
          target.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }
    }

    modeBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        setMode(btn.getAttribute("data-tier-mode"));
      });
    });

    if (qInput) qInput.addEventListener("input", applyFilters);
    if (roleSel) roleSel.addEventListener("change", applyFilters);
    if (dmgSel) dmgSel.addEventListener("change", applyFilters);
    if (patchSel) patchSel.addEventListener("change", applyFilters);
    if (resetBtn) resetBtn.addEventListener("click", resetAll);

    var urlRole = qsParam("role");
    if (urlRole && roleSel) {
      Array.prototype.forEach.call(roleSel.options, function (opt) {
        if (opt.value.toLowerCase() === urlRole.toLowerCase()) roleSel.value = opt.value;
      });
    }
    var urlPatch = qsParam("patch");
    if (urlPatch && patchSel) patchSel.value = urlPatch;

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var href = chip.getAttribute("href") || "";
        if (href.charAt(0) === "#") {
          var t = document.getElementById(href.slice(1));
          if (t && t.hidden) resetAll();
        }
      });
    });

    window.addEventListener("hashchange", unlockHashTarget);
    setMode(currentMode);
    applyFilters();
    unlockHashTarget();
  }

  /* 3. Generic Filterable Cards or Table Tool (Builds, Held Items, Emblems) */
  function initGenericFilters() {
    var tools = Array.prototype.slice.call(document.querySelectorAll("[data-unite-filter-tool]"));
    tools.forEach(function (tool) {
      var targetSel = tool.getAttribute("data-target-selector");
      var qInput = tool.querySelector("[data-filter-q]");
      var selects = Array.prototype.slice.call(tool.querySelectorAll("select[data-filter-attr]"));
      var resetBtn = tool.querySelector("[data-filter-reset]");
      var countEl = tool.querySelector("[data-filter-count]");
      var emptySel = tool.getAttribute("data-empty-selector");
      var emptyEl = emptySel ? document.querySelector(emptySel) : null;
      var items = Array.prototype.slice.call(document.querySelectorAll(targetSel));
      var exactSlugFilter = "";

      function apply() {
        var q = norm(qInput ? qInput.value : "");
        var shown = 0;
        items.forEach(function (el) {
          var ok = true;
          selects.forEach(function (sel) {
            var val = sel.value;
            if (val === "All") return;
            var attr = sel.getAttribute("data-filter-attr");
            if (el.getAttribute(attr) !== val) ok = false;
          });
          if (ok && exactSlugFilter) {
            if (norm(el.getAttribute("data-slug")) !== exactSlugFilter) ok = false;
          } else if (ok && q) {
            var slug = el.getAttribute("data-slug") || "";
            var name = el.getAttribute("data-name") || "";
            var txt = el.tagName === "TR"
              ? (slug + " " + name + " " + Array.prototype.map.call(el.cells, function (c) { return c.textContent; }).join(" ")).toLowerCase()
              : (slug + " " + name + " " + (el.textContent || "")).toLowerCase();
            if (txt.indexOf(q) === -1) ok = false;
          }
          el.hidden = !ok;
          if (ok) shown++;
        });
        if (emptyEl) emptyEl.hidden = shown > 0;
        if (countEl) {
          countEl.textContent = "Showing " + shown + " of " + items.length + " entries.";
        }
      }

      function resetAll() {
        exactSlugFilter = "";
        if (qInput) qInput.value = "";
        selects.forEach(function (s) { s.value = "All"; });
        apply();
      }

      function unlockHashTarget() {
        var hash = window.location.hash;
        if (!hash || hash.length < 2) return;
        var target = document.getElementById(hash.slice(1));
        if (target && target.hidden) {
          resetAll();
          if (typeof target.scrollIntoView === "function") {
            target.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }
      }

      if (qInput) {
        qInput.addEventListener("input", function () {
          exactSlugFilter = "";
          apply();
        });
      }
      selects.forEach(function (s) {
        s.addEventListener("change", function () {
          apply();
        });
      });
      if (resetBtn) resetBtn.addEventListener("click", resetAll);

      // Exact slug pre-fill for ?pokemon=<slug> (handles Ho-Oh, Mr. Mime, Sirfetch'd cleanly)
      var urlPkm = norm(qsParam("pokemon"));
      if (urlPkm && qInput) {
        var matchedEl = null;
        for (var i = 0; i < items.length; i++) {
          if (norm(items[i].getAttribute("data-slug")) === urlPkm) {
            matchedEl = items[i];
            break;
          }
        }
        if (matchedEl) {
          exactSlugFilter = urlPkm;
          qInput.value = matchedEl.getAttribute("data-name") || urlPkm;
        } else {
          qInput.value = urlPkm.replace(/-/g, " ");
        }
      }

      selects.forEach(function (sel) {
        var key = sel.getAttribute("data-url-param");
        if (!key) return;
        var v = qsParam(key);
        if (v) {
          Array.prototype.forEach.call(sel.options, function (opt) {
            if (opt.value.toLowerCase() === v.toLowerCase()) sel.value = opt.value;
          });
        }
      });

      var anchorLinks = Array.prototype.slice.call(document.querySelectorAll(".tier-grid .unit-chip"));
      anchorLinks.forEach(function (a) {
        a.addEventListener("click", function () {
          var href = a.getAttribute("href") || "";
          if (href.charAt(0) === "#") {
            var t = document.getElementById(href.slice(1));
            if (t && t.hidden) resetAll();
          }
        });
      });

      window.addEventListener("hashchange", unlockHashTarget);
      apply();
      unlockHashTarget();
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initHubLookup();
    initTierList();
    initGenericFilters();
  });
})();
