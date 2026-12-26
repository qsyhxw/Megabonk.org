/* Pokémon Best Starter — Zero-dependency client filters, Instant Picker, Tier toggles, and 2–3 Starter Comparator.
 * No network calls, no storage writes, strict textContent rendering, safe URL param matching.
 */
(function () {
  "use strict";

  function setSelectSafe(selectEl, value) {
    if (!selectEl || !value) return false;
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === value) {
        selectEl.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  /* 1. Hub Instant Starter Picker */
  function initHubPicker() {
    var sel = document.getElementById("pbs-picker-select");
    var out = document.getElementById("pbs-picker-result");
    var dataEl = document.getElementById("pbs-picker-data");
    if (!sel || !out || !dataEl) return;
    var map;
    try {
      map = JSON.parse(dataEl.textContent || "{}");
    } catch (_) {
      return;
    }

    function renderPick() {
      var item = map[sel.value];
      if (!item) return;
      var img = out.querySelector("img");
      var title = out.querySelector(".picker-result-title");
      var desc = out.querySelector(".picker-result-desc");
      var link = out.querySelector(".picker-result-link");
      if (img) {
        img.src = item.sprite;
        img.alt = "";
      }
      if (title) title.textContent = item.title;
      if (desc) desc.textContent = item.desc;
      if (link) {
        link.href = item.href;
        link.textContent = item.cta;
      }
    }
    sel.addEventListener("change", renderPick);
    renderPick();
  }

  /* 2. Generic Filterable & Sortable F4 Tables */
  function initFilterTables() {
    var sections = document.querySelectorAll("[data-filter-root]");
    if (!sections.length) return;
    var params = new URLSearchParams(window.location.search);

    sections.forEach(function (root) {
      var tbody = root.querySelector("tbody[data-rows]");
      var statusEl = root.querySelector("[data-role='status']");
      var searchInput = root.querySelector("[data-filter='search']");
      var resetBtn = root.querySelector("[data-action='reset']");
      var sortSelect = root.querySelector("[data-filter='sort']");
      var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
      if (!tbody) return;

      var allRows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
      var emptyRow = tbody.querySelector("tr.empty-row");
      var pinnedSlug = params.get("pokemon") || params.get("entity") || "";

      // Safe URL query pre-selection (iterating select.options, never CSS attribute selector)
      selects.forEach(function (sel) {
        var key = sel.getAttribute("data-filter-key");
        var paramVal = params.get(key);
        if (paramVal) setSelectSafe(sel, paramVal);
      });
      if (sortSelect && params.get("sort")) {
        setSelectSafe(sortSelect, params.get("sort"));
      }
      if (searchInput && params.get("q")) {
        searchInput.value = params.get("q");
      }

      function sortRows(rows) {
        if (!sortSelect) return rows;
        var val = sortSelect.value;
        var parts = val.split(":");
        var key = parts[0];
        var dir = parts[1] === "asc" ? 1 : -1;
        return rows.slice().sort(function (a, b) {
          var av = a.getAttribute("data-sort-" + key) || "";
          var bv = b.getAttribute("data-sort-" + key) || "";
          var an = parseFloat(av);
          var bn = parseFloat(bv);
          if (!isNaN(an) && !isNaN(bn)) {
            if (an !== bn) return (an - bn) * dir;
          } else {
            var cmp = av.localeCompare(bv);
            if (cmp !== 0) return cmp * dir;
          }
          return (a.getAttribute("data-slug") || "").localeCompare(b.getAttribute("data-slug") || "");
        });
      }

      function applyFilters() {
        var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
        var ordered = sortRows(allRows);
        var visible = 0;

        ordered.forEach(function (tr) {
          var ok = true;
          if (pinnedSlug) {
            if (tr.getAttribute("data-slug") !== pinnedSlug) ok = false;
          }
          if (ok && q) {
            var cells = Array.prototype.slice.call(tr.querySelectorAll("td")).map(function (td) {
              return (td.textContent || "").trim();
            }).join(" ").toLowerCase();
            var extra = (tr.getAttribute("data-search") || "").toLowerCase();
            if ((cells + " " + extra).indexOf(q) === -1) ok = false;
          }
          if (ok) {
            for (var i = 0; i < selects.length; i++) {
              var s = selects[i];
              var fval = s.value;
              if (!fval || fval === "all") continue;
              var fkey = s.getAttribute("data-filter-key");
              var rowAttr = tr.getAttribute("data-" + fkey) || "";
              var tokens = rowAttr.split("|");
              if (tokens.indexOf(fval) === -1) {
                ok = false;
                break;
              }
            }
          }
          tr.hidden = !ok;
          if (ok) visible++;
          tbody.appendChild(tr);
        });

        if (emptyRow) {
          emptyRow.hidden = visible > 0;
          tbody.appendChild(emptyRow);
        }
        if (statusEl) {
          var msg = "Showing " + visible + " of " + allRows.length + " entries";
          if (pinnedSlug) msg += " (locked to exact entry: " + pinnedSlug + " — click Reset to show all)";
          statusEl.textContent = msg;
        }
      }

      function resetAll() {
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        selects.forEach(function (s) { s.selectedIndex = 0; });
        if (sortSelect) sortSelect.selectedIndex = 0;
        applyFilters();
      }

      if (searchInput) {
        searchInput.addEventListener("input", function () {
          pinnedSlug = "";
          applyFilters();
        });
      }
      selects.forEach(function (s) {
        s.addEventListener("change", applyFilters);
      });
      if (sortSelect) {
        sortSelect.addEventListener("change", applyFilters);
      }
      if (resetBtn) {
        resetBtn.addEventListener("click", resetAll);
      }

      // Auto-unlock hidden target row when clicking tier chips / in-page anchors
      root._resetAndHighlight = function (rowId) {
        var target = document.getElementById(rowId);
        if (!target) return;
        if (target.hidden) resetAll();
        allRows.forEach(function (r) { r.classList.remove("is-highlighted"); });
        target.classList.add("is-highlighted");
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      };

      applyFilters();
    });

    // Global chip anchor unlock listener
    document.querySelectorAll("a.tier-chip[href^='#row-']").forEach(function (chip) {
      chip.addEventListener("click", function (ev) {
        var rowId = chip.getAttribute("href").slice(1);
        var target = document.getElementById(rowId);
        if (!target) return;
        var root = target.closest("[data-filter-root]");
        if (root && typeof root._resetAndHighlight === "function") {
          ev.preventDefault();
          root._resetAndHighlight(rowId);
          if (window.history && window.history.replaceState) {
            window.history.replaceState(null, "", "#" + rowId);
          }
        }
      });
    });
  }

  /* 3. Dual-Track Tier List Mode Switcher (VGC vs Singles / Nuzlocke vs Casual) */
  function initModeSwitches() {
    var switchers = document.querySelectorAll("[data-tier-switcher]");
    if (!switchers.length) return;
    var params = new URLSearchParams(window.location.search);

    switchers.forEach(function (wrap) {
      var btns = Array.prototype.slice.call(wrap.querySelectorAll("button.mode-tab[data-mode]"));
      var grids = Array.prototype.slice.call(document.querySelectorAll("[data-tier-grid-mode]"));
      var sortSelect = document.querySelector("[data-filter='sort']");
      var noteEl = document.getElementById("pbs-mode-note");

      function setMode(mode) {
        btns.forEach(function (b) {
          var active = b.getAttribute("data-mode") === mode;
          b.setAttribute("aria-pressed", active ? "true" : "false");
          if (active && noteEl && b.getAttribute("data-note")) {
            noteEl.textContent = b.getAttribute("data-note");
          }
        });
        grids.forEach(function (g) {
          g.hidden = g.getAttribute("data-tier-grid-mode") !== mode;
        });
        if (sortSelect) {
          if (setSelectSafe(sortSelect, mode + ":asc")) {
            sortSelect.dispatchEvent(new Event("change"));
          }
        }
      }

      btns.forEach(function (b) {
        b.addEventListener("click", function () {
          setMode(b.getAttribute("data-mode"));
        });
      });

      var initMode = params.get("mode");
      if (initMode && btns.some(function (b) { return b.getAttribute("data-mode") === initMode; })) {
        setMode(initMode);
      }
    });
  }

  /* 4. Side-by-Side 2–3 Starter Stat Comparator (stats-and-evolutions page) */
  function initComparator() {
    var tray = document.getElementById("compare-tray");
    var openBtn = document.getElementById("compare-open");
    var clearBtn = document.getElementById("compare-clear");
    var statusEl = document.getElementById("compare-status");
    var dialog = document.getElementById("compare-dialog");
    var modalOut = document.getElementById("compare-modal-output");
    var inlineOut = document.getElementById("comparison-output");
    var closeBtn = document.getElementById("compare-close");
    var dataEl = document.getElementById("pbs-compare-data");
    if (!tray || !openBtn || !dialog || !modalOut || !inlineOut || !dataEl) return;

    var dbList;
    try {
      dbList = JSON.parse(dataEl.textContent || "[]");
    } catch (_) {
      return;
    }
    var bySlug = {};
    dbList.forEach(function (item) { bySlug[item.slug] = item; });

    var selected = [];
    var MAX_SEL = 3;
    var notice = "";

    function renderComparisonCards(container) {
      container.textContent = "";
      if (!selected.length) {
        var p = document.createElement("p");
        p.textContent = "Select 2 or 3 starter forms from the table above to compare HP, Attack, Defense, Sp. Atk, Sp. Def, Speed, and defensive weaknesses side by side.";
        container.appendChild(p);
        return;
      }
      var items = selected.map(function (s) { return bySlug[s]; }).filter(Boolean);
      var statKeys = [
        ["hp", "HP"], ["atk", "Atk"], ["def", "Def"],
        ["spa", "SpA"], ["spd", "SpD"], ["spe", "Spe"]
      ];
      var maxByKey = {};
      statKeys.forEach(function (sk) {
        maxByKey[sk[0]] = Math.max.apply(null, items.map(function (it) { return it.stats[sk[0]]; }));
      });

      if (items.length === 1) {
        var hint = document.createElement("p");
        hint.className = "byline";
        hint.textContent = "Single-starter preview: select 1 more starter above to open side-by-side comparison.";
        container.appendChild(hint);
      }

      var grid = document.createElement("div");
      grid.className = "cmp-grid";
      items.forEach(function (it) {
        var col = document.createElement("div");
        col.className = "cmp-col";

        var head = document.createElement("div");
        head.className = "info-card-head";
        var img = document.createElement("img");
        img.src = it.sprite;
        img.alt = "";
        img.width = 56;
        img.height = 56;
        var hWrap = document.createElement("div");
        var h3 = document.createElement("h3");
        h3.textContent = it.name;
        var sub = document.createElement("p");
        sub.textContent = it.types.join(" / ") + " · BST " + it.stats.bst;
        hWrap.appendChild(h3);
        hWrap.appendChild(sub);
        head.appendChild(img);
        head.appendChild(hWrap);
        col.appendChild(head);

        statKeys.forEach(function (sk) {
          var row = document.createElement("div");
          row.className = "stat-row";
          var lbl = document.createElement("span");
          lbl.textContent = sk[1];
          var track = document.createElement("div");
          track.className = "stat-bar-track";
          var fill = document.createElement("div");
          var val = it.stats[sk[0]];
          fill.className = "stat-bar-fill" + (items.length > 1 && val === maxByKey[sk[0]] ? " is-top" : "");
          fill.style.width = Math.min(100, Math.round((val / 180) * 100)) + "%";
          track.appendChild(fill);
          var num = document.createElement("strong");
          num.textContent = String(val);
          row.appendChild(lbl);
          row.appendChild(track);
          row.appendChild(num);
          col.appendChild(row);
        });

        var meta = document.createElement("p");
        meta.style.marginTop = "10px";
        meta.style.fontSize = "0.84rem";
        meta.textContent = "Ability: " + (it.hidden_ability !== "None" ? it.hidden_ability + " (HA)" : it.abilities.join(", ")) +
          " · Weaknesses: " + it.defense.weak_count + (it.defense.weak_4x.length ? " (4x: " + it.defense.weak_4x.join(", ") + ")" : "");
        col.appendChild(meta);

        grid.appendChild(col);
      });
      container.appendChild(grid);
    }

    function syncUI() {
      var names = selected.map(function (s) { return bySlug[s] ? bySlug[s].name : s; });
      document.querySelectorAll("button.cmp-btn[data-compare-slug]").forEach(function (btn) {
        var slug = btn.getAttribute("data-compare-slug");
        var on = selected.indexOf(slug) !== -1;
        btn.setAttribute("aria-pressed", on ? "true" : "false");
        btn.textContent = on ? "Selected" : "Compare";
      });
      tray.hidden = selected.length === 0;
      if (statusEl) {
        var base = "Comparing " + selected.length + "/" + MAX_SEL + ": " + names.join(", ");
        statusEl.textContent = notice ? base + " — " + notice : base;
      }
      openBtn.disabled = selected.length < 2;
      renderComparisonCards(inlineOut);
      if (dialog.open) renderComparisonCards(modalOut);
    }

    document.querySelectorAll("button.cmp-btn[data-compare-slug]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var slug = btn.getAttribute("data-compare-slug");
        notice = "";
        var idx = selected.indexOf(slug);
        if (idx !== -1) {
          selected.splice(idx, 1);
        } else if (selected.length >= MAX_SEL) {
          notice = "Limit reached (max 3 starters). Remove one first.";
        } else {
          selected.push(slug);
        }
        syncUI();
      });
    });

    openBtn.addEventListener("click", function () {
      if (selected.length < 2) return;
      renderComparisonCards(modalOut);
      if (typeof dialog.showModal === "function") {
        dialog.showModal();
      } else {
        dialog.setAttribute("open", "open");
      }
    });

    function closeDialog() {
      if (typeof dialog.close === "function" && dialog.open) {
        dialog.close();
      } else {
        dialog.removeAttribute("open");
      }
      openBtn.focus();
    }

    if (closeBtn) closeBtn.addEventListener("click", closeDialog);
    dialog.addEventListener("cancel", function (ev) {
      ev.preventDefault();
      closeDialog();
    });
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        selected = [];
        notice = "";
        if (dialog.open) closeDialog();
        syncUI();
      });
    }

    syncUI();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initHubPicker();
    initFilterTables();
    initModeSwitches();
    initComparator();
  });
})();
