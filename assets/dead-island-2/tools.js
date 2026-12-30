/* Dead Island 2 local table filters, Slayer build planner, shareable URL checklists, and anchor auto-unlock.
 * Zero network requests, zero cookies, zero localStorage (state syncs strictly via URL query params).
 */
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

  function updateQueryParams(updates) {
    try {
      var url = new URL(window.location.href);
      Object.keys(updates).forEach(function (k) {
        var v = updates[k];
        if (v === null || v === undefined || v === "") {
          url.searchParams.delete(k);
        } else {
          url.searchParams.set(k, v);
        }
      });
      var qs = url.searchParams.toString();
      var next = url.pathname + (qs ? "?" + qs : "") + url.hash;
      if (next !== window.location.pathname + window.location.search + window.location.hash) {
        window.history.replaceState(null, "", next);
      }
    } catch (_) {
      /* ignore history errors in restricted environments */
    }
  }

  function copyShareUrl(statusEl, hashOverride) {
    var url = new URL(window.location.href);
    if (hashOverride) url.hash = hashOverride;
    var text = url.toString();
    function show(msg) {
      if (statusEl) statusEl.textContent = msg;
    }
    show("Share URL ready: " + url.pathname + url.search + url.hash);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () {
          show("Share link copied: " + url.pathname + url.search + url.hash);
        },
        function () {}
      );
    }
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
    var shareBtn = tool.querySelector("[data-share-link]");
    var statusEl = tool.querySelector("[data-share-status]");
    var countEl = tool.querySelector("[data-count]");
    var emptyRow = tbody.querySelector("tr.empty-row");
    var dataRows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-item]"));
    var total = dataRows.length;
    var defaultSort = sortSelect ? sortSelect.getAttribute("data-default") || "rank" : "rank";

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
      if (
        mode === "health" ||
        mode === "toughness" ||
        mode === "resilience" ||
        mode === "agility" ||
        mode === "stamina" ||
        mode === "crit"
      ) {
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

    function syncUrl() {
      var updates = {};
      if (searchInput) updates.q = searchInput.value.trim();
      selects.forEach(function (sel) {
        var key = sel.getAttribute("data-filter");
        if (key) updates[key] = sel.value;
      });
      if (sortSelect) {
        updates.sort = sortSelect.value && sortSelect.value !== defaultSort ? sortSelect.value : "";
      }
      updateQueryParams(updates);
    }

    function applySort(shouldSync) {
      var mode = sortSelect ? sortSelect.value : defaultSort;
      dataRows.sort(function (a, b) {
        return compareRows(a, b, mode);
      });
      var frag = document.createDocumentFragment();
      dataRows.forEach(function (tr) {
        frag.appendChild(tr);
      });
      if (emptyRow) frag.appendChild(emptyRow);
      tbody.appendChild(frag);
      if (shouldSync) syncUrl();
    }

    function applyFilters(shouldSync) {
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
      if (shouldSync) syncUrl();
    }

    function resetAll() {
      if (searchInput) searchInput.value = "";
      selects.forEach(function (sel) {
        sel.value = "";
      });
      if (sortSelect) sortSelect.value = defaultSort;
      applySort(false);
      applyFilters(true);
      if (statusEl) statusEl.textContent = "";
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
    if (sortSelect && params.get("sort")) {
      var sv = norm(params.get("sort"));
      for (var j = 0; j < sortSelect.options.length; j++) {
        if (norm(sortSelect.options[j].value) === sv) {
          sortSelect.value = sortSelect.options[j].value;
          break;
        }
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        applyFilters(true);
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener("change", function () {
        applyFilters(true);
      });
    });
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        applySort(true);
      });
    }
    if (resetBtn) resetBtn.addEventListener("click", resetAll);
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        syncUrl();
        copyShareUrl(statusEl, "#" + tableId);
      });
    }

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

    applySort(false);
    applyFilters(false);
    if (window.location.hash) {
      unlockTargetById(window.location.hash.slice(1));
    }
  }

  function initBuildSwitcher() {
    var switcher = document.querySelector("[data-build-switcher]");
    if (!switcher) return;
    var tabs = Array.prototype.slice.call(switcher.querySelectorAll("[data-slayer-tab]"));
    var panels = Array.prototype.slice.call(switcher.querySelectorAll("[data-slayer-panel]"));
    var modeBtns = Array.prototype.slice.call(switcher.querySelectorAll("[data-build-mode]"));
    var shareBtn = switcher.querySelector("[data-share-link]");
    var statusEl = switcher.querySelector("[data-share-status]");
    var slotMeter = switcher.querySelector("[data-slot-meter]");

    var currentSlayer = tabs.length ? tabs[0].getAttribute("data-slayer-tab") : "";
    var currentMode = "ngplus";

    function applyState(shouldSync) {
      var matched = false;
      tabs.forEach(function (btn) {
        var on = btn.getAttribute("data-slayer-tab") === currentSlayer;
        btn.setAttribute("aria-pressed", on ? "true" : "false");
        if (on) matched = true;
      });
      if (!matched && tabs.length) {
        currentSlayer = tabs[0].getAttribute("data-slayer-tab");
        tabs[0].setAttribute("aria-pressed", "true");
      }
      panels.forEach(function (panel) {
        var isCurrent = panel.getAttribute("data-slayer-panel") === currentSlayer;
        panel.hidden = !isCurrent;
        panel.setAttribute("data-active-mode", currentMode);
        var ngItems = panel.querySelectorAll("[data-ngplus-item]");
        for (var i = 0; i < ngItems.length; i++) {
          ngItems[i].hidden = currentMode === "base";
        }
        var baseNotes = panel.querySelectorAll("[data-base-note]");
        for (var j = 0; j < baseNotes.length; j++) {
          baseNotes[j].hidden = currentMode !== "base";
        }
      });
      modeBtns.forEach(function (btn) {
        btn.setAttribute("aria-pressed", btn.getAttribute("data-build-mode") === currentMode ? "true" : "false");
      });
      if (slotMeter) {
        slotMeter.textContent =
          currentMode === "base"
            ? "Base Campaign Deck: 15 Active Cards (5 Abilities · 4 Survivor · 4 Slayer · 2 Numen)"
            : "Patch 6 NG+ Deck: 18 Active Cards (Base 15 + Lv31 Survivor · Lv33 Slayer · Lv35 Numen)";
      }
      if (shouldSync) {
        updateQueryParams({
          slayer: currentSlayer,
          mode: currentMode === "base" ? "base" : "ngplus"
        });
      }
    }

    tabs.forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentSlayer = btn.getAttribute("data-slayer-tab");
        applyState(true);
      });
    });

    modeBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentMode = btn.getAttribute("data-build-mode") === "base" ? "base" : "ngplus";
        applyState(true);
      });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        applyState(true);
        copyShareUrl(statusEl, "#build-" + currentSlayer);
      });
    }

    var params = new URLSearchParams(window.location.search);
    var initId = norm(params.get("slayer")) || norm((window.location.hash || "").replace(/^#build-/, ""));
    if (initId) currentSlayer = initId;
    var initMode = norm(params.get("mode"));
    if (initMode === "base" || initMode === "ngplus") currentMode = initMode;
    applyState(false);
  }

  function initChecklistTracker(box) {
    var paramName = box.getAttribute("data-param") || "done";
    var noun = box.getAttribute("data-noun") || "Completed";
    var milestoneLabel = box.getAttribute("data-milestone") || "All objectives complete";
    var checks = Array.prototype.slice.call(box.querySelectorAll("input[type='checkbox'][data-check-id]"));
    var meterEl = box.querySelector("[data-check-count]");
    var barEl = box.querySelector("[data-check-bar]");
    var statusEl = box.querySelector("[data-share-status]");
    var shareBtn = box.querySelector("[data-share-link]");
    var resetBtn = box.querySelector("[data-check-reset]");
    var total = checks.length;
    if (!total) return;

    function selectedIds() {
      return checks
        .filter(function (cb) {
          return cb.checked;
        })
        .map(function (cb) {
          return cb.getAttribute("data-check-id");
        });
    }

    function render(shouldSync) {
      var ids = selectedIds();
      var done = ids.length;
      var pct = Math.round((done / total) * 100);
      if (meterEl) {
        meterEl.textContent =
          done === total
            ? done + " / " + total + " " + noun + " (100% — " + milestoneLabel + ")"
            : done + " / " + total + " " + noun + " (" + (total - done) + " remaining)";
      }
      if (barEl) {
        barEl.style.width = pct + "%";
      }
      checks.forEach(function (cb) {
        var row = cb.closest(".check-pill");
        if (row) row.classList.toggle("is-checked", cb.checked);
      });
      if (shouldSync) {
        var updates = {};
        updates[paramName] = ids.join(",");
        updateQueryParams(updates);
      }
    }

    var params = new URLSearchParams(window.location.search);
    var raw = params.get(paramName) || "";
    if (raw) {
      var allowed = {};
      raw.split(",").forEach(function (token) {
        var clean = token.trim();
        if (clean) allowed[clean] = true;
      });
      checks.forEach(function (cb) {
        if (allowed[cb.getAttribute("data-check-id")]) {
          cb.checked = true;
        }
      });
    }

    checks.forEach(function (cb) {
      cb.addEventListener("change", function () {
        render(true);
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        checks.forEach(function (cb) {
          cb.checked = false;
        });
        render(true);
        if (statusEl) statusEl.textContent = "";
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        render(true);
        copyShareUrl(statusEl, box.id ? "#" + box.id : "");
      });
    }

    render(false);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var tools = document.querySelectorAll("[data-filter-tool]");
    for (var i = 0; i < tools.length; i++) {
      initFilterTool(tools[i]);
    }
    initBuildSwitcher();
    var checklists = document.querySelectorAll("[data-checklist-tracker]");
    for (var j = 0; j < checklists.length; j++) {
      initChecklistTracker(checklists[j]);
    }
  });
})();
